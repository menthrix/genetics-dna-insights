import os
import contextlib
import gzip
import hashlib
import io
import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from dna import analysis, assistant, estimates, gateway, report as plain_report, gwas, importer, passkey, population, references, storage, weblookup
from infra import vault_tools

SAMPLE = b"# build 38\n# plus strand\nRSID,CHROMOSOME,POSITION,RESULT\n"


class VaultFixture(unittest.TestCase):
    def setUp(self):
        handle = tempfile.TemporaryDirectory()
        self.addCleanup(handle.cleanup)
        self.root = Path(handle.name)
        self.vault = self.root / "vault.sqlite"
        storage.initialize(self.vault)
        self.db = storage.connect(self.vault)
        self.addCleanup(self.db.close)


class StoreTest(VaultFixture):
    def test_import_hash_conflict_and_missing(self):
        data = storage.SYNTHETIC_DNA
        report = storage.import_file(self.db, data, ".csv", synthetic=True)
        self.assertEqual(report["build"], "GRCh38")
        self.assertEqual(report["strand"], "forward")
        self.assertEqual(report["statuses"], {"conflict": 1, "missing": 1, "valid": 6})
        self.assertEqual(report["duplicate_rows"], 1)
        self.assertEqual(report["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(self.db.execute("SELECT original FROM dataset").fetchone()[0], data)

    def test_split_tsv_zip_and_headers(self):
        raw = b"# reference: hg19\n# reverse strand\nrsID\tChromosome\tPosition\tAllele 1\tAllele 2\nrs41\tchrX\t17\tG\tA\n"
        compressed = io.BytesIO()
        with zipfile.ZipFile(compressed, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("data.tsv", raw)
        report = storage.import_file(self.db, compressed.getvalue(), ".zip")
        self.assertEqual((report["build"], report["strand"]), ("GRCh37", "reverse"))
        self.assertEqual(analysis.get_calls(self.db, {})[0]["call"], "AG")

    def test_missing_and_contradictory_metadata(self):
        report = storage.import_file(self.db, SAMPLE + b"rs42,1,100,AC\n", ".csv", "GRCh37")
        self.assertEqual(report["build"], "unknown")
        self.assertEqual(report["build_origin"], "conflict")
        report = storage.import_file(self.db, b"RSID,CHROMOSOME,POSITION,RESULT\nrs42,1,100,AC\n", ".csv")
        self.assertEqual(report["build"], "unknown")
        self.assertEqual(report["strand"], "unknown")

    def test_strand_with_parenthesised_sign(self):
        header = (b"##reference=build37\n# The genotype is reported on the forward (+) strand with respect to "
                  b"the human reference build 37.\nRSID,CHROMOSOME,POSITION,RESULT\nrs42,1,100,AC\n")
        report = storage.import_file(self.db, header, ".csv")
        self.assertEqual((report["build"], report["build_origin"]), ("GRCh37", "header"))
        self.assertEqual((report["strand"], report["strand_origin"]), ("forward", "header"))
        report = storage.import_file(self.db, b"# build 37\n# reverse (-) strand\nRSID,CHROMOSOME,POSITION,RESULT\nrs42,1,100,AC\n", ".csv")
        self.assertEqual((report["strand"], report["strand_origin"]), ("reverse", "header"))

    def test_calls_at_disagreeing_coordinates_are_quarantined(self):
        report = storage.import_file(self.db, SAMPLE + b"rs42,1,100,AC\nrs42,1,101,CC\n", ".csv")
        self.assertEqual(report["statuses"], {"conflict": 2})
        self.assertEqual(report["duplicate_rows"], 0)

    def test_ploidy_indels_and_ambiguous_values(self):
        observations = {"rs1": ("A", "unexpected_ploidy"), "rs2": ("G", "valid"),
                        "rs3": ("DD", "indel"), "rs4": ("", "partial"), "rs5": ("", "ambiguous_call"),
                        "rs6": ("GG", "uncertain_ploidy")}
        raw = SAMPLE + b"rs1,1,1,A\nrs2,X,2,G\nrs3,1,3,DD\nrs4,1,4,A/N\nrs5,1,5,GN\nrs6,MT,6,GG\n"
        storage.import_file(self.db, raw, ".csv")
        self.assertEqual({row["marker"]: (row["call"], row["status"]) for row in analysis.get_calls(self.db, {})},
                         observations)

    def test_invalid_uploads_are_bounded_and_preserve_prior_import(self):
        report = storage.import_file(self.db, storage.SYNTHETIC_DNA, ".csv")
        for raw, suffix in [(b"MZ\x00fixture", ".csv"), (b"example", ".sh"), (b"fixture", ".zip")]:
            with self.subTest(suffix=suffix), self.assertRaises(importer.ImportError):
                storage.import_file(self.db, raw, suffix)
        compressed = io.BytesIO()
        with zipfile.ZipFile(compressed, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("sample.csv", b"A" * 300_000)
        with self.assertRaises(importer.ImportError):
            storage.import_file(self.db, compressed.getvalue(), ".zip")
        with patch.object(importer, "MAX_ROWS", 2), self.assertRaises(importer.ImportError):
            storage.import_file(self.db, storage.SYNTHETIC_DNA, ".csv")
        self.assertEqual(storage.current_report(self.db), report)

    def test_backup_schema_and_logical_deletion(self):
        storage.import_file(self.db, storage.SYNTHETIC_DNA, ".csv")
        self.db.execute("INSERT INTO history (question,result) VALUES ('sample','{}')")
        self.db.commit()
        snapshot = self.root / "backup.sqlite"
        storage.backup(self.vault, snapshot)
        vault_tools.validate_backup(snapshot)
        storage.delete(self.db)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM history").fetchone()[0], 0)
        self.assertIsNone(storage.current_report(self.db))
        self.assertEqual(analysis.get_calls(self.db, {}), [])
        with contextlib.closing(storage.connect(snapshot)) as backup:
            self.assertEqual(backup.execute("SELECT original FROM dataset").fetchone()[0], storage.SYNTHETIC_DNA)


class EvidenceTest(VaultFixture):
    def setUp(self):
        super().setUp()
        self.ref = self.root / "current.sqlite"
        references.build_snapshot([references.SYNTHETIC_MODULE], self.root, self.ref, synthetic=True)
        self.report = storage.import_file(self.db, storage.SYNTHETIC_DNA, ".csv", synthetic=True)
        analysis.attach(self.db, self.ref)

    def test_evidence_coordinate_and_allele_agreement(self):
        matches = analysis.select_records(self.db, self.report, topic="metabolism")
        self.assertEqual(matches[0]["observation"]["effect_detected"], True)
        mismatched = storage.import_file(self.db, SAMPLE + b"rs999900001,1,10009,AG\n", ".csv")
        self.assertEqual(analysis.source_record(self.db, 1, mismatched)["observation"]["status"], "coordinate_conflict")
        mismatched = storage.import_file(self.db, SAMPLE + b"rs999900001,1,10001,TC\n", ".csv")
        self.assertEqual(analysis.source_record(self.db, 1, mismatched)["observation"]["status"], "alleles_unverified")
        self.assertEqual(analysis.source_record(self.db, 1, dict(self.report, build="GRCh37"))["observation"]["status"],
                         "assembly_unverified")

    def test_reverse_genotype_and_ambiguous_strand(self):
        self.assertEqual(importer.forward_call("CT", "reverse", "A", ["G"]), "AG")
        self.assertEqual(importer.forward_call("CT", "unknown", "A", ["G"]), "AG")
        self.assertIsNone(importer.forward_call("AT", "unknown", "A", ["T"]))
        self.assertIsNone(importer.forward_call("AC", "unknown", "A", ["C", "T"]))
        self.assertEqual(importer.forward_call("AC", "forward", "A", ["C", "T"]), "AC")

    def test_missing_and_undefined_markers(self):
        self.assertEqual(analysis.source_record(self.db, 4, self.report)["observation"]["status"], "missing")
        storage.delete(self.db)
        no_measurement = analysis.source_record(self.db, 1, self.report)["observation"]
        self.assertEqual(no_measurement, {"status": "unmeasured"})

    def test_incomplete_pgx(self):
        class FixturePGx:
            @staticmethod
            def models(): return []

            @staticmethod
            def choose(models): return ""

        answer = assistant.answer(self.db, self.report, True, "Medication metabolism?", "en", FixturePGx())
        self.assertIn("cannot establish", answer["summary"])
        self.assertNotIn("dose", answer["summary"])

    def test_model_cannot_insert_facts_or_unknown_sources(self):
        class FakeModel:
            def __init__(self, selection):
                self.selection = selection

            @staticmethod
            def models(): return []

            @staticmethod
            def choose(models): return "mock:local"

            def json_message(self, model, instruction, values, fields):
                if "intent" in fields:
                    return {"intent": "personal", "topic": "metabolism"}
                return self.selection

        question = "What has been studied about caffeine metabolism?"
        baseline = assistant.answer(self.db, self.report, True, question, "en", assistant.Ollama())
        for forged in ({"ids": [4400000]}, {"ids": [1], "genotype": "TT"}, {"ids": [True]}, {"ids": [1, 1]}):
            generated = assistant.answer(self.db, self.report, True, question, "en", FakeModel(forged))
            self.assertEqual(generated["evidence"], baseline["evidence"])
            self.assertEqual(generated["summary"], baseline["summary"])
        self.assertEqual(assistant.verified_ids({"ids": [1]}, {1: baseline["evidence"][0]}), [1])

    def test_sql_search_wildcards_are_literals(self):
        self.assertEqual(analysis.select_records(self.db, self.report, trait="%"), [])


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        handle = tempfile.TemporaryDirectory()
        self.addCleanup(handle.cleanup)
        self.root = Path(handle.name)

    def module(self, name, source, filename, data, **extra):
        path = self.root / filename
        path.write_bytes(data)
        return {"id": name, "source": source, "file": filename, "download_bytes": len(data),
                "sha256": references.sha256(path), "expanded_bytes": 1_000_000, "format": "vcf",
                "version": "fixture-1", "release": "2026-01-01", **extra}

    def test_vcf_conflicts_and_atomic_updates(self):
        vcf = (b"##fileformat=VCFv4.2\n##reference=GRCh38\n"
               b"#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
               b"1\t10001\t333\tA\tG\t.\t.\tRS=999900001;CLNSIG=Conflicting_classifications_of_pathogenicity;CLNSIGCONF=Pathogenic(1)|Benign(1);CLNREVSTAT=criteria_provided,_conflicting_classifications\n")
        module = self.module("clinvar", "ClinVar", "test.vcf.gz", gzip.compress(vcf), build="GRCh38")
        snapshot = self.root / "current.sqlite"
        references.build_snapshot([module], self.root, snapshot)
        with contextlib.closing(references.open_snapshot(snapshot)) as db:
            row = db.execute("SELECT * FROM records").fetchone()
            self.assertIn("Conflicting", row["classification"])
            self.assertEqual(json.loads(row["data"])["conflicting_submissions"], "Pathogenic(1)|Benign(1)")
        original = snapshot.read_bytes()
        with self.assertRaises(ValueError):
            references.build_snapshot([module | {"build": "GRCh37"}], self.root, snapshot)
        self.assertEqual(snapshot.read_bytes(), original)
        references.build_snapshot([module | {"version": "fixture-2"}], self.root, snapshot)
        self.assertEqual((self.root / "previous.sqlite").read_bytes(), original)

    def test_conversion_requires_verified_placements_and_alleles(self):
        prefix = b"#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
        hg19 = self.module("snp37", "dbSNP", "ref37.vcf", prefix + b"1\t10000\trs42\tT\tC\t.\tPASS\t.\n",
                           build="GRCh37")
        hg38 = self.module("snp38", "dbSNP", "ref38.vcf", prefix + b"1\t10001\trs42\tA\tG\t.\tPASS\t.\n",
                           build="GRCh38")
        clinvar = self.module("clinvar", "ClinVar", "clinvar.vcf",
                             prefix + b"1\t10001\t333\tA\tG\t.\t.\tRS=42;CLNSIG=Benign\n", build="GRCh38")
        destination = self.root / "current.sqlite"
        references.build_snapshot([hg19, hg38, clinvar], self.root, destination)
        vault = self.root / "vault.sqlite"
        storage.initialize(vault)
        with contextlib.closing(storage.connect(vault)) as db:
            report = storage.import_file(db, SAMPLE.replace(b"38", b"37") + b"rs42,1,10000,TC\n", ".csv")
            analysis.attach(db, destination)
            result = analysis.select_records(db, report, rsid="rs42", source="ClinVar")[0]["observation"]
            self.assertEqual(result["observed_genotype"], "CT")
            self.assertEqual(result["forward_genotype"], "AG")
            self.assertTrue(result["effect_detected"])


class TrustFilterTest(unittest.TestCase):
    def item(self, **changes):
        base = {"classification": "drug_response", "chrom": "12", "rank": 3,
                "record": {"germline_info": {"AF_EXAC": "0.13"}}}
        return base | changes

    def test_drug_response_category(self):
        self.assertEqual(analysis.health_category("drug_response"), "drug_response")
        self.assertEqual(analysis.health_category("Pathogenic|drug_response"), "pathogenic")
        self.assertIsNone(analysis.health_category("Benign"))

    def test_eye_and_skin_disease_names_are_not_pigment_traits(self):
        for name in ("retinitis pigmentosa 12", "xeroderma pigmentosum, group c", "pigmentary retinal dystrophy"):
            self.assertNotIn("pigment", analysis.DISEASE_PIGMENT.sub("", name))
        self.assertIn("pigment", analysis.DISEASE_PIGMENT.sub("", "skin/hair/eye pigmentation 5"))

    def test_trusted_requires_frequency_review_autosome_and_non_benign(self):
        self.assertTrue(analysis.trusted(self.item()))
        self.assertFalse(analysis.trusted(self.item(record={"germline_info": {"AF_EXAC": "0.0004"}})))
        self.assertFalse(analysis.trusted(self.item(record={"germline_info": {}})))
        self.assertFalse(analysis.trusted(self.item(chrom="X")))
        self.assertFalse(analysis.trusted(self.item(rank=1)))
        self.assertFalse(analysis.trusted(self.item(classification="Benign/Likely_benign")))
        self.assertTrue(analysis.trusted(self.item(classification="Benign|risk_factor")))
        self.assertTrue(analysis.trusted(self.item(classification="Benign/Likely_benign"), include_benign=True))


class WebLookupTest(unittest.TestCase):
    def test_only_gene_and_rsid_are_accepted(self):
        self.assertEqual(weblookup.validate({"gene": "G6PD", "rsid": "RS4988235"}), ("G6PD", "rs4988235"))
        self.assertEqual(weblookup.validate({"gene": "", "rsid": "rs1"}), ("", "rs1"))
        for bad in ({"gene": "G6PD", "genotype": "CT"}, {"gene": "G6PD; DROP"}, {"rsid": "rs1x"},
                    {"gene": "", "rsid": ""}, {"gene": "../etc"}, {"gene": 5}):
            with self.assertRaises(ValueError):
                weblookup.validate(bad)

    def test_fetches_stay_on_the_allow_list(self):
        with self.assertRaises(ValueError):
            weblookup.fetch_json("https://example.com/data.json")

    def test_html_is_reduced_to_bounded_text(self):
        self.assertEqual(weblookup.plain("<p>The <i>G6PD</i> gene &amp; more</p>", 100), "The G6PD gene & more")
        self.assertTrue(weblookup.plain("word " * 100, 20).endswith("…"))

    def test_plain_text_explanation_is_split(self):
        reply = assistant.split_explanation("**G6PD** protects red cells.\nIt is common.\n\n- Point one\n* Point two\nstray")
        self.assertEqual(reply, {"summary": "G6PD protects red cells. It is common.", "points": ["Point one", "Point two"]})

    def test_explanation_prompt_has_no_genotype_and_sources_are_checked(self):
        class Fake:
            def __init__(self):
                self.values = None
            def models(self):
                return []
            def choose(self, models):
                return "local-model"
            def explain(self, model, instruction, values):
                self.values = values
                return {"summary": "G6PD protects red blood cells.", "points": ["Common in Italy."]}
        fake = Fake()
        source = {"name": "MedlinePlus", "url": "https://medlineplus.gov/genetics/gene/g6pd/", "text": "G6PD info"}
        result = assistant.web_explanation("G6PD", "rs1", "Anemia", "it", [source], fake)
        self.assertEqual(result["explanation"], "G6PD protects red blood cells.")
        self.assertEqual(set(fake.values), {"gene", "variant", "condition_in_clinvar", "missing_sources", "sources"})
        for bad in ([], [source | {"url": "https://evil.example/"}], [source | {"extra": "x"}]):
            with self.assertRaises(ValueError):
                assistant.web_explanation("G6PD", "rs1", "", "it", bad, fake)


class PopulationTest(unittest.TestCase):
    def test_admixture_fit_recovers_known_mixture(self):
        import random
        rng = random.Random(7)
        genotypes = []
        for _ in range(3000):
            freqs = [rng.uniform(.05, .95), rng.uniform(.05, .95)]
            p = .7 * freqs[0] + .3 * freqs[1]
            genotypes.append((sum(rng.random() < p for _ in range(2)), freqs))
        q = population.fit(genotypes)
        self.assertAlmostEqual(q[0], .7, delta=.06)
        self.assertAlmostEqual(sum(q), 1, places=6)

    def test_alt_dosage_handles_strand_and_rejects_ambiguous(self):
        self.assertEqual(population.alt_dosage("AG", "A", "G"), 1)
        self.assertEqual(population.alt_dosage("TC", "A", "G"), 1)  # reverse strand
        self.assertEqual(population.alt_dosage("GG", "A", "G"), 2)
        self.assertEqual(population.alt_dosage("TT", "A", "T"), 2)  # forward strand, palindromic site
        self.assertIsNone(population.alt_dosage("CC", "A", "T"))  # neither strand matches
        self.assertIsNone(population.alt_dosage("C", "A", "G"))

    def test_y_tree_walk(self):
        self.assertEqual(population.y_path("R1b1a")[:4], ["R1b1a", "R1b1", "R1b", "R1"])
        self.assertIn("P", population.y_path("R1b"))
        self.assertEqual(population.y_path("E1b1b")[-1], "Root")
        markers = {1: [("M343", "R1b", "C", "A")], 2: [("M207", "R", "A", "G")], 3: [("M269", "R1b1a1b", "T", "C")],
                   4: [("M17", "R1a1a", "G", "T")]}
        result = population.y_haplogroup(markers, {1: "AA", 2: "GG", 3: "CC", 4: "GG"})
        self.assertEqual(result["haplogroup"], "R1b1a1b")
        self.assertEqual(result["against_on_path"], 0)


class GwasTest(unittest.TestCase):
    def test_palindromic_and_effect_wording(self):
        self.assertTrue(gwas.palindromic("AT"))
        self.assertFalse(gwas.palindromic("AG"))
        self.assertIn("12% higher odds", gwas.effect_text("1.12", "[1.08-1.16]", 1))
        self.assertIn("lower odds", gwas.effect_text("0.8", "", 2))
        self.assertIn("slightly higher", gwas.effect_text("0.03", "[0.02-0.04] unit increase", 1))
        self.assertIn("didn't report", gwas.effect_text("NR", "", 1))


def cbor(value):
    def head(major, n):
        if n < 24:
            return bytes([major << 5 | n])
        for info, size in ((24, 1), (25, 2), (26, 4), (27, 8)):
            if n < 1 << (8 * size):
                return bytes([major << 5 | info]) + n.to_bytes(size, "big")
    if isinstance(value, int):
        return head(0, value) if value >= 0 else head(1, -1 - value)
    if isinstance(value, bytes):
        return head(2, len(value)) + value
    if isinstance(value, str):
        return head(3, len(value.encode())) + value.encode()
    if isinstance(value, dict):
        return head(5, len(value)) + b"".join(cbor(k) + cbor(v) for k, v in value.items())
    raise TypeError(value)


class FakeAuthenticator:
    def __init__(self, rp_id, origin):
        from cryptography.hazmat.primitives.asymmetric import ec
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.rp_id, self.origin, self.count, self.id = rp_id, origin, 0, os.urandom(16)

    def auth_data(self, flags, extra=b""):
        import hashlib
        self.count += 1
        return hashlib.sha256(self.rp_id.encode()).digest() + bytes([flags]) + self.count.to_bytes(4, "big") + extra

    def create(self, challenge):
        numbers = self.key.public_key().public_numbers()
        cose = cbor({1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, "big"), -3: numbers.y.to_bytes(32, "big")})
        data = self.auth_data(0x45, bytes(16) + len(self.id).to_bytes(2, "big") + self.id + cose)
        client = json.dumps({"type": "webauthn.create", "challenge": challenge, "origin": self.origin}).encode()
        return client, cbor({"fmt": "none", "attStmt": {}, "authData": data})

    def get(self, challenge, origin=None):
        import hashlib
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec
        data = self.auth_data(0x05)
        client = json.dumps({"type": "webauthn.get", "challenge": challenge, "origin": origin or self.origin}).encode()
        signature = self.key.sign(data + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        return passkey.b64u(self.id), client, data, signature


class PasskeyTest(unittest.TestCase):
    origin = "https://home.example.ts.net:9899"

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.store = passkey.PasskeyStore(self.dir.name, self.origin)
        self.device = FakeAuthenticator("home.example.ts.net", self.origin)

    def tearDown(self):
        self.dir.cleanup()

    def register(self):
        self.assertFalse(self.store.setup_open())
        self.store.open_setup_window(30)
        self.assertTrue(self.store.setup_open())
        options = self.store.registration_options()
        self.store.register(*self.device.create(options["challenge"]), "Test")
        self.assertFalse(self.store.setup_open())  # closes once a passkey exists

    def test_register_and_sign_in(self):
        self.assertFalse(self.store.registered())
        self.register()
        self.assertTrue(self.store.registered())
        self.store.login(*self.device.get(self.store.login_options()["challenge"]))
        token = self.store.make_session()
        self.assertTrue(self.store.valid_session(token))
        self.assertFalse(self.store.valid_session(token[:-1] + ("1" if token.endswith("0") else "0")))
        self.store.sign_out_everywhere()
        self.assertFalse(self.store.valid_session(token))

    def test_rejects_other_site_reused_challenge_and_clone(self):
        self.register()
        challenge = self.store.login_options()["challenge"]
        with self.assertRaises(ValueError):
            self.store.login(*self.device.get(challenge, origin="https://evil.example"))
        challenge = self.store.login_options()["challenge"]
        self.store.login(*self.device.get(challenge))
        with self.assertRaises(ValueError):
            self.store.login(*self.device.get(challenge))  # single use
        self.device.count = 0  # a copied key would repeat an old counter
        with self.assertRaises(ValueError):
            self.store.login(*self.device.get(self.store.login_options()["challenge"]))
        stranger = FakeAuthenticator("home.example.ts.net", self.origin)
        with self.assertRaises(ValueError):
            self.store.login(*stranger.get(self.store.login_options()["challenge"]))

    def test_lock_blocks_new_passkeys(self):
        self.register()
        self.store.set_locked(True)
        self.store.open_setup_window(30)
        self.assertFalse(self.store.setup_open())
        with self.assertRaises(ValueError):
            self.store.registration_options()
        other = FakeAuthenticator("home.example.ts.net", self.origin)
        challenge = self.store.new_challenge("register")
        with self.assertRaises(ValueError):
            self.store.register(*other.create(challenge), "Other")
        self.assertEqual(len(self.store.summary()), 1)
        self.store.login(*self.device.get(self.store.login_options()["challenge"]))  # the owner still signs in

    def test_setup_window_expires(self):
        self.store.open_setup_window(30)
        with patch("dna.passkey.time.time", return_value=passkey.time.time() + 31 * 60):
            self.assertFalse(self.store.setup_open())
        self.assertFalse(self.store.setup_open())  # the expired window was removed


class Profiles(unittest.TestCase):
    def test_profiles_are_separate_and_created_only_on_request(self):
        from dna import server
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            state = server.State(vault, vault, True, assistant.Ollama(), False)
            self.assertEqual(state.profile_path("main"), vault / "vault.sqlite")
            for bad in ("anna", "../main", "Anna", "", "a" * 33):
                with self.assertRaises(ValueError):
                    state.profile_path(bad)
            anna = state.profile_path("anna", create=True)
            self.assertEqual(anna, vault / "profiles" / "anna.sqlite")
            state.name_profile("anna", "Anna")
            self.assertEqual(state.profiles(), [{"id": "main", "label": "Me"}, {"id": "anna", "label": "Anna"}])
            with contextlib.closing(storage.connect(anna)) as db:
                storage.import_file(db, SAMPLE + b"rs1,1,100,AG\n", ".csv")
            with contextlib.closing(storage.connect(state.vault)) as db:
                self.assertIsNone(storage.current_report(db))
            self.assertIn("X-Profile", gateway.FORWARDED_HEADERS)
            self.assertNotIn("X-Create-Profile", gateway.FORWARDED_HEADERS)


class PlainReport(unittest.TestCase):
    EUROPE, AFRICA = {"Europe": 1.0}, {"Africa": 1.0}

    def by_id(self, doses, regions, estimated=(), language="en"):
        result = plain_report.build(doses, regions, True, estimated, language)
        return {item["id"]: item for section in result["sections"] for item in section["items"]}, result

    def test_every_rule_works_for_every_count_in_both_languages(self):
        for regions in (self.EUROPE, self.AFRICA, {"Europe": .4, "Africa": .4}, {}):
            for one_x in (True, False):
                for base in (0, 1, 2):
                    for marker in plain_report.MARKERS:
                        for dose in (None, 0, 1, 2):
                            doses = {key: base for key in plain_report.MARKERS} | {marker: dose}
                            person = plain_report.Person({key: value for key, value in doses.items() if value is not None}, regions, one_x)
                            for rule in plain_report.RULES:
                                for key in ("title", "tag", "what", "genes", "means", "todo") if (found := rule(person)) else ():
                                    self.assertEqual(len(found[key]), 2)
                                    self.assertTrue(all(isinstance(text, str) and text.strip() for text in found[key]), (rule.__name__, key))

    def test_unread_letters_leave_the_topic_out(self):
        items, _ = self.by_id({}, self.EUROPE)
        self.assertEqual(items, {})

    def test_european_study_results_are_not_shown_for_other_ancestries(self):
        doses = {key: 2 for key in plain_report.MARKERS}
        europe, _ = self.by_id(doses, self.EUROPE)
        africa, _ = self.by_id(doses, self.AFRICA)
        self.assertTrue({"b27", "eyes", "baldness", "eye_colour"} <= europe.keys())
        self.assertFalse({"b27", "eyes", "baldness", "eye_colour"} & africa.keys())
        self.assertIn("prostate", africa)

    def test_sensitive_results_stay_out_of_the_summary_and_come_first(self):
        apoe = {"id": "apoe", "title": "Alzheimer's (APOE)", "what": "w", "sensitive": True, "verdict": "v", "level": "act", "means": "m", "todo": "t", "probability": .97}
        items, result = self.by_id({"rs7903146": 2, "rs1421085": 1}, self.EUROPE, [apoe])
        self.assertEqual(result["first"], ["diabetes"])
        self.assertEqual(result["sections"][0]["items"][0]["id"], "apoe")
        self.assertNotIn("apoe", self.by_id({}, self.EUROPE, [apoe | {"probability": .6}])[0])

    def test_celiac_needs_two_agreeing_markers_and_the_estimate_wins(self):
        estimate = {"id": "hla_dq25", "title": "t", "what": "w", "sensitive": False, "verdict": "v", "level": "ok", "means": "m", "todo": "t", "probability": .98}
        self.assertEqual(self.by_id({"rs2187668": 1, "rs2854275": 1}, self.EUROPE)[0]["celiac"]["level"], "note")
        self.assertNotIn("celiac", self.by_id({"rs2187668": 0, "rs2854275": 2}, self.EUROPE)[0])
        items, _ = self.by_id({"rs2187668": 1, "rs2854275": 1}, self.EUROPE, [estimate])
        self.assertIn("hla_dq25", items)
        self.assertNotIn("celiac", items)

    def test_people_without_a_lab_type_are_not_counted_as_having_no_copy(self):
        try:
            from infra.build_estimates import lab_copies
        except ImportError as problem:  # numpy is only needed for the one-time calculation
            self.skipTest(str(problem))
        self.assertEqual(lab_copies({"HLA-DQB1 1": "02:01", "HLA-DQB1 2": "05:01"}, "DQB1", ("02:01",)), 1)
        self.assertEqual(lab_copies({"HLA-DQB1 1": "", "HLA-DQB1 2": ""}, "DQB1", ("02:01",)), -1)
        self.assertEqual(lab_copies(None, "DQB1", ("02:01",)), -1)

    def test_wrong_strand_gives_no_report(self):
        from types import SimpleNamespace
        with contextlib.closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE calls(marker TEXT, chrom TEXT, pos INTEGER, call TEXT, status TEXT)")
            flip = str.maketrans("ACGT", "TGCA")
            db.executemany("INSERT INTO calls VALUES(?,'1',1,?,'valid')", [(key, (value[1] * 2).translate(flip)) for key, value in plain_report.MARKERS.items()])
            self.assertEqual(plain_report.report(db, SimpleNamespace(), "x", "en")["status"], "strand")


class EstimatesTest(unittest.TestCase):
    def test_only_likely_answers_for_this_file_are_shown(self):
        def item(answer, probability):
            return {"answer": answer, "probability": probability, "share": .2, "tested": 9, "tested_right": 9, "markers": 50}
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            (vault / "estimates").mkdir()
            (vault / "estimates" / "abc.json").write_text(json.dumps({"region": "EUR", "reference_people": 503, "items": {
                "hbs": item("0/0", .99), "hla_b27": item("0/1", .5), "ccr5": item("0/1", .49),
                "apoe": item("e3/e2", .9), "prostate_8q24": item("0/0", .99), "unknown": item("0/0", .99)}}))
            result = estimates.results(vault, "abc")
            self.assertEqual([entry["id"] for entry in result["items"]], ["hla_b27", "apoe", "hbs"])
            self.assertEqual(result["unsure"], [estimates.CATALOG["ccr5"]["title"]])
            self.assertTrue(result["items"][1]["sensitive"])
            self.assertEqual(estimates.results(vault, "other-file")["status"], "missing")


class GermanVersion(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_every_sentence_has_a_german_text(self):
        # Parts of sentences and CSS class names that never appear on their own are in i18n_allowed.txt.
        result = subprocess.run(["node", str(Path(__file__).parent / "check_i18n.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_language_file_opens_before_sign_in(self):
        self.assertIn("/i18n.js", gateway.LOGIN_FILES)
        self.assertIn("/i18n.js", gateway.OPEN_WITHOUT_SESSION)
        self.assertNotIn("/app.js", gateway.OPEN_WITHOUT_SESSION)


if __name__ == "__main__":
    unittest.main()
