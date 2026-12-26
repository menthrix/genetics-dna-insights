# Setup and technical details

Back to the [README](../README.md).

This is a personal project. It has been used on one Ubuntu server, so expect to adapt a few steps. Try the demo first.

## Try the demo

Requirements are Linux and Python 3.11 or newer. From the project directory, create a private temporary directory.

```bash
demo_dir=$(mktemp -d)
printf '%s\n' "$demo_dir"
python3 -m dna.server --demo --vault "$demo_dir/vault" \
  --references "$demo_dir/refs" --socket "$demo_dir/run/engine.sock"
```

In a second terminal, set `demo_dir` to the printed path and start the gateway.

```bash
python3 -m dna.gateway --socket "$demo_dir/run/engine.sock"
```

Open [the local dashboard](http://127.0.0.1:8765), click **Load synthetic sample**, then ask about caffeine. The demo only loads the built-in synthetic dataset and runs without Ollama. Stop both processes with Ctrl+C. Demo files are inside the temporary directory.

## Server installation

Use Ubuntu with Python 3.11+, Docker Engine with Compose, and GnuPG. Use an existing mounted LUKS-backed filesystem such as ext4 or XFS. The app verifies the device-mapper chain through Linux sysfs and requires a private vault directory. Use a host with encrypted swap or disabled swap for personal use. Keep the unlocked vault, browser and SSH access under your own trusted account.

1. Copy the application archive to the server and extract it. The app directory contains no personal data.
2. Copy `infra/settings.example` to `infra/settings.env`. Set `DNA_UID` and `DNA_GID` from `id -u` and `id -g`. Use absolute, distinct paths for the vault, runtime socket, public inputs, snapshots and signatures.
3. Create the private vault subdirectory on the already mounted encrypted filesystem. Run the preflight and build the worker image.

   ```bash
   install -d -m 0700 /mnt/dna-encrypted/vault
   ./infra/start.sh
   ```

4. Start the dashboard gateway. Use the same socket path as in the settings.

   ```bash
   python3 -m dna.gateway --socket /home/REPLACE/.local/run/personal-dna/engine.sock
   ```

The gateway listens at `127.0.0.1:8765`. For a headless server, use a private SSH port forward from a computer you control, then open the same address there.

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:8765 you@your-server
```

Replace the SSH destination with the one that works on your LAN. Use this loopback setup as a single-user workspace. Every process that can reach the dashboard on the same host can make workspace requests. Keep the dashboard away from public reverse proxies. The worker uses a mode-0700 socket directory and Docker's `network_mode: none`. The browser assets ship with the project. The Docker configuration is independent of the media stack.

### Private import of the transferred CSV

Run this section yourself on the server after verifying the deployment. Set `dna_archive` to the encrypted file created by your transfer command and use the exact paths from the settings. The unencrypted staging file exists briefly on your LUKS volume. The worker writes the original bytes and SHA-256 digest in the vault as part of the import transaction. To replace a dataset and clear its conversation history, pass `--replace` to the import command.

```bash
dna_archive="$HOME/dna-import.REPLACE/dna.csv.gpg"
dna_vault="/mnt/dna-encrypted/vault"
dna_socket="/home/REPLACE/.local/run/personal-dna/engine.sock"
(
  set -e
  python3 -m infra.vault_tools check "$dna_vault"
  stage=$(mktemp -d "$dna_vault/.import.XXXXXXXX")
  trap 'rm -rf -- "$stage"' EXIT
  gpg --no-symkey-cache --output "$stage/dna.csv" --decrypt -- "$dna_archive"
  python3 -m dna.local_import --socket "$dna_socket" "$stage/dna.csv"
)
```

The dashboard also accepts CSV, TSV, TXT or a ZIP with one data file. If an assembly or strand is absent from the header, supply it only when verified independently. The importer records the source of each declaration and leaves conflicting metadata unresolved. The import report counts missing, conflicting, malformed, indel and uncertain ploidy calls. A single measured X or Y allele gives limited information about ploidy and coverage.

### Enable the existing Ollama service

Start in deterministic mode. For GPU inference, retain the installed Ollama image, its model volume and CUDA device configuration. Recent Ollama builds document the P40 as compute capability 6.1 and list NVIDIA driver 570 or newer for Pascal. Confirm that the installed build and driver work together on the server. [Ollama GPU support](https://docs.ollama.com/gpu)

Inspect the existing service and GPU before making changes.

```bash
docker inspect --format '{{.HostConfig.NetworkMode}}' YOUR_OLLAMA_CONTAINER
docker exec YOUR_OLLAMA_CONTAINER ollama list
nvidia-smi --query-gpu=name,compute_cap,memory.total,driver_version --format=csv
```

1. On a Compose-managed Ollama install, add `infra/ollama-offline.override.yaml` as a second Compose file for **the existing Ollama project**. Change the override service key if necessary. Review the merged configuration, including mounts, environment, GPU device reservations, and any dependents using its old API port.
2. Set `DNA_USE_OLLAMA=1` in the DNA settings and start the worker again. Recreate only the existing Ollama service using its merged configuration. The override attaches it to the worker's loopback-only network namespace, removes published ports, and disables cloud features, debug logs and Flash Attention. When the worker is recreated, recreate Ollama so it joins the current namespace. This setup changes Ollama access for other callers. Leave deterministic mode active if those callers need its original network setup. [Ollama local settings](https://docs.ollama.com/faq), [Docker network modes](https://docs.docker.com/compose/how-tos/networking/)
3. Use **System Monitor** and `docker exec YOUR_OLLAMA_CONTAINER ollama ps` to verify GPU placement after a synthetic question. Model discovery prefers a fitting installed Qwen4 tag if present, then installed Qwen tags. `DNA_MODEL` chooses an installed tag, `DNA_QUANTIZATION` optionally filters by its reported format, and `DNA_CONTEXT` defaults to 4,096 tokens. The adapter requests an idle unload after 20 minutes. The automatic size threshold is 17 GiB to leave KV-cache and runtime headroom on a 24 GiB GPU. Actual VRAM use depends on the model, quantization and context. [Ollama chat API](https://docs.ollama.com/api/chat)

The engine retrieves data from an indexed SQLite snapshot on the CPU. The model may classify a question and choose from a bounded set of record IDs. The server verifies selections and renders genotypes, classifications and source fields directly from its deterministic result. The model never receives the raw file, genotype fields, evidence text, arbitrary SQL, shell tools, or an external endpoint. Unsupported selections fall back to deterministic results. Answer summaries and follow-up prompts are available in English, Italian and German. Source fields retain their original wording.

### Offline ClamAV

For optional scanning, place current official ClamAV signature files in the configured public signatures directory using a separate installation environment. Set `DNA_CLAMAV=1`, build the image during installation, then start the worker. Use `docker compose --env-file infra/settings.env -f infra/compose.yaml build engine` when changing the build option. The worker calls `clamscan` against those local signatures with bounds on runtime and input size. A scan failure blocks the import.

## Reference data

Only public files belong in `DNA_PUBLIC_INPUTS`. The maintenance container mounts that directory and the public output directory. It has no mount for the vault, its socket, or history. Use the `plan` command to see required download and extracted sizes, index estimates, available storage, and RAM. Use release-specific manifests with official URLs, SHA-256 digests, release dates, provenance and licenses. No profile triggers downloads automatically.

| Profile | Suggested scope |
|---|---|
| Essential | ClinVar SNP summary or VCF, ClinGen gene–disease validity, selected GWAS Catalog associations and metadata |
| Advanced | Essential plus selected public dbSNP and gnomAD files and pharmacogenetics context |
| Research | Advanced plus explicitly selected larger releases or more chromosome partitions |

Each manifest entry includes its own minimum profile. Essential, Advanced and Research select from the same manifest, so you control which large modules are considered. For gnomAD and dbSNP, select public build or chromosome subsets based on the installation scope before looking at personal data. Estimate SQLite index space and include scratch space when selecting the index budget.

Copy `infra/reference-manifest.example.json` into the public input directory as `manifest.json`. Replace the placeholder digest and metadata. For releases providing published checksums, verify the release before pinning the SHA-256. For releases without published SHA-256, obtain the source file via the official channel, record the provenance, and pin a locally computed checksum. Native format support is listed below. Data recipes are not bundled with release-specific checksums.

```bash
compose=(docker compose --env-file infra/settings.env -f infra/compose.yaml)
ref_args=(--manifest /public/manifest.json --inputs /public --output /refs --profile Essential)
"${compose[@]}" run --rm references plan "${ref_args[@]}"
"${compose[@]}" run --rm references fetch "${ref_args[@]}" --accept-estimates
```

Build the snapshot with the offline Compose override.

```bash
docker compose --env-file infra/settings.env -f infra/compose.yaml \
  -f infra/references-offline.override.yaml run --rm references build \
  --manifest /public/manifest.json --inputs /public --output /refs \
  --profile Essential --accept-estimates
```

The previous index remains available for local research comparisons. Review study and evidence changes manually before using new results.

| Source | Implemented input and scope |
|---|---|
| [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/) | `vcf` or `clinvar-summary`. Biallelic SNP germline annotations. The summary additionally retains the submitted count, last evaluation and RCV fields where supplied. VCF preserves INFO and conflict fields. The XML release and individual SCVs require a future adapter. |
| [ClinGen](https://search.clinicalgenome.org/kb/downloads) | `clingen` gene–disease validity CSV or `normalized` gene/condition records. Validity provides gene–disease context. |
| [dbSNP](https://www.ncbi.nlm.nih.gov/snp/) | `vcf` for coordinate and SNP allele lookup. Supported direct lookups use current rsIDs. Historical merges require curator-supplied normalized records. |
| [GWAS Catalog](https://www.ebi.ac.uk/gwas/docs/file-downloads/) | `gwas`, `gwas-studies` and `gwas-ancestry` TSV or single-member ZIP. Preserves reported statistics and cohort metadata. Personal effect matching requires a non-palindromic, independently verified dbSNP locus or a curated normalized allele. |
| [gnomAD](https://gnomad.broadinstitute.org/) | `vcf` for PASS, biallelic SNPs and allele count or frequency fields. Typed frequency is population context. |
| [ClinPGx](https://www.clinpgx.org/), [CPIC](https://github.com/cpicpgx/cpic-data/releases), [PharmVar](https://www.pharmvar.org/download) | `normalized` educational source records. Native release adapters and automated haplotype reconstruction are pending. The app cannot determine diplotypes, metabolizer status or medication decisions. |

Normalized TSV columns are `accession build chrom position rsid ref alts effect gene trait classification`, tab-separated. Additional fields such as `review`, `publication`, `required_variants`, `current_rsid` or cohort metadata are kept in the source record. Use an empty assembly and locus for gene-level context. Locus records must use forward REF/ALT and a verified assembly. Imported source fields remain plain text, and the dashboard displays them without activating links. Any curated tables need manual review of their provenance and terms of use.

Optional datasets in the brief, including VEP, PGS Catalog, HPO, GTEx and RefSeq transcript annotations, are pending utility, feasibility and license evaluation. This release does not calculate polygenic scores.

### Optional data for the other tabs

These files go into the references directory. Each tab says so when its data is missing.

| File | Used for | How to build it |
|---|---|---|
| `gwas.sqlite` | Published studies | `infra/build_gwas.py` |
| `ancestry.sqlite` | Ancestry estimate | `infra/build_1kg.py`, then check it with `infra/validate_ancestry.py` |
| `ytree/isogg_positions_hg19.txt` | Father's line | ISOGG marker positions as published by [Yleaf](https://github.com/genid/Yleaf) (GPL-3.0, not included here) |
| `gene_names.json` | Full gene names (optional) | No script yet. Built from NCBI `gene_info`, in the form `{"meta": {}, "genes": {"SYMBOL": ["full name", "gene type"]}}` |

The estimates are calculated once per person on the host and saved in the vault. This needs `numpy`. Choose the `--region` closest to the person's ancestry (`EUR`, `AFR`, `AMR`, `EAS` or `SAS`).

```bash
python3 -B infra/build_estimates.py fetch --panel impute-1kg.pkl
python3 -B infra/build_estimates.py estimate --panel impute-1kg.pkl --vault VAULT --profile main --region EUR
```

### Passkey sign-in

Start the gateway with `--public-origin https://your-host:port` to require a passkey. Put it behind a private HTTPS address, such as Tailscale Serve, and never on the open internet. `python3 -m dna.passkey --help` lists the commands to open the setup window, lock registration and sign out everywhere.

## Validation before personal use

- Verify the production worker and any attached Ollama process see only `lo`, have no default route, and use the intended filesystem mounts. Test the dashboard with a synthetic file you generate locally. If Ollama is enabled, verify its actual GPU placement. The synthetic runtime test in this distribution uses a Linux syscall filter, which exercises the gateway and worker flow with IP sockets denied inside the worker. It does not certify the Docker setup on your server.
- Review your loaded reference versions and confirm assembly, coordinate, forward allele, condition, release and evidence independently for known synthetic control records. Cross-assembly exact SNP mapping requires unique dbSNP placement and compatible alleles in both assemblies. Ambiguous SNPs, unsupported indels, unresolved mappings and incomplete calls abstain from interpretation.
- Keep host memory and device caches in the privacy model. The vault is encrypted at rest while its LUKS volume is locked. The app's trust boundary includes your OS, Docker administrator, graphical desktop, and any browser extensions. Leave public reference maintenance stopped during normal use.

## Encrypted backup and deletion

The host tool obtains a consistent SQLite snapshot, then encrypts it with GnuPG AES-256. Use a strong backup passphrase. Restore to a new empty directory on the encrypted volume and point the worker to that vault after stopping it.

```bash
python3 -m infra.vault_tools backup /mnt/dna-encrypted/vault /path/to/backup.gpg
python3 -m infra.vault_tools restore /mnt/dna-encrypted/restored-vault /path/to/backup.gpg
```

**Delete local DNA and history** removes the dataset, original file blob, quality report and conversations from the active vault. Encrypted transfer files and backup copies survive until removed separately. Filesystem snapshots or device-level remnants are handled through the underlying storage policy.

## Developer checks

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
PYTHONPATH=. python3 tests/runtime_smoke.py
node --check dna/static/app.js
```

There are no Python or frontend package downloads for the application. The optional scan image adds a system package at build time. The runtime smoke test needs Linux libseccomp and permission for a temporary Unix socket and a localhost listener. Tests and benchmark runs must use invented fixtures exclusively. The worktree Git exclusions cover uploads, local databases, reports, conversation history and backups.

## English / German

The app writes English everywhere. `dna/static/i18n.js` holds the German texts and swaps them in on the page when DE is selected (remembered per device). After changing any text, add its German version there and run `node tests/check_i18n.js`; the test suite also checks this. Names from ClinVar and NCBI and rarer study titles stay in English.
