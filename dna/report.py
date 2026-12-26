"""The plain-language report: what one person's DNA file means, topic by topic.

Everything is worked out locally from fixed rules. Each rule reads a few well-studied letters and picks the
matching text, so the same file always gives the same report and nothing is made up. A rule returns None when
the chip didn't read the letters it needs, or when the research doesn't fit the person's ancestry.
"""

from . import estimates, population

# rsid: (letter that is counted, the other letter), both on the forward strand
MARKERS = {
    "rs2300478": "GT", "rs3923809": "AG", "rs1421085": "CT", "rs855791": "AG", "rs1799945": "GC",
    "rs2282679": "GT", "rs12785878": "GT", "rs10741657": "GA", "rs1801133": "AG", "rs12934922": "TA",
    "rs174546": "TC", "rs762551": "CA", "rs4988235": "AG", "rs1229984": "TC", "rs671": "AG",
    "rs13146355": "GA", "rs8068318": "CT", "rs4072037": "CT", "rs3925584": "CT",
    "rs713598": "GC", "rs1726866": "GA", "rs10246939": "CT", "rs738409": "GC", "rs58542926": "TC", "rs641738": "TC",
    "rs7903146": "TC", "rs10455872": "GA", "rs3798220": "CT", "rs11591147": "TG", "rs6511720": "TG",
    "rs4977574": "GA", "rs6025": "TC", "rs1799963": "AG", "rs1410996": "GA", "rs11200638": "AG",
    "rs4349859": "AG", "rs116488202": "TC", "rs2187668": "TC", "rs2854275": "AC", "rs7454108": "CT", "rs4406273": "AG",
    "rs3135388": "AG", "rs2476601": "AG", "rs16891982": "GC", "rs1426654": "AG", "rs1805007": "TC",
    "rs1805008": "TC", "rs1805009": "CG", "rs12913832": "GA", "rs1160312": "AG", "rs6047844": "TC",
    "rs17822931": "TC", "rs10427255": "CT", "rs492602": "GA", "rs965513": "AG", "rs2814778": "CT",
    "rs887829": "TC", "rs73885319": "GA", "rs1050829": "CT", "rs33930165": "TC", "rs76992529": "AG",
    "rs505922": "CT", "rs8176746": "TG",
}
PAIRS = ({"A", "T"}, {"C", "G"})

SECTIONS = [
    ("health", "Health", "Gesundheit"),
    ("metabolism", "Metabolism", "Stoffwechsel"),
    ("nutrition", "Nutrition", "Ernährung"),
    ("sleep", "Sleep", "Schlaf"),
    ("traits", "Physical traits", "Körperliche Merkmale"),
]
LEVELS = {"act": 0, "note": 1, "ok": 2}
NOTHING = ("Nothing.", "Nichts.")

# Estimated results that belong in the report, and the rule each one replaces
ESTIMATE_SECTION = {"abo": "health", "mc1r_r151c": "traits", "mc1r_r160w": "traits", "actn3": "traits", "coriander": "traits"}
REPLACES = {"hla_b27": "b27", "hla_c06": "psoriasis", "hla_dq25": "celiac", "hla_dq8": "celiac", "hla_drb1_15": "ms", "abo": "blood", "fut2": "norovirus"}
# Below this, an estimate stays in the Estimated tab
SURE = .8


class Person:
    def __init__(self, doses, regions, one_x):
        self.doses = doses
        self.europe = regions.get("Europe", 0)
        self.africa = regions.get("Africa", 0)
        self.known_ancestry = bool(regions)
        self.male = one_x

    def n(self, marker):
        return self.doses.get(marker)

    def total(self, *markers):
        values = [self.doses.get(marker) for marker in markers]
        return None if None in values else sum(values)


def copies(count):
    return (("no copy", "1 copy", "2 copies")[count], ("keine Kopie", "1 Kopie", "2 Kopien")[count])


def first_up(text):
    return text[0].upper() + text[1:]


def item(key, section, level, title, tag, what, genes, means, todo=NOTHING, order=50):
    return {"id": key, "section": section, "level": level, "title": title, "tag": tag, "what": what,
            "genes": genes, "means": means, "todo": todo, "order": order}


# ---------------------------------------------------------------- health

def kidneys(p):
    g1 = p.n("rs73885319")
    if g1 is None or (p.africa < .25 and not g1):
        return None
    what = ("APOL1 strongly affects kidney health in people with West African roots. Two risk copies make kidney disease several times more likely; one copy adds only a little.",
            "APOL1 beeinflusst die Nieren bei Menschen mit westafrikanischen Wurzeln stark. Zwei Risikokopien machen Nierenkrankheiten mehrfach wahrscheinlicher, eine Kopie nur wenig.")
    genes = (f"{first_up(copies(g1)[0])} of the G1 risk variant. The second risk variant, G2, isn't on this chip.",
             f"{first_up(copies(g1)[1])} der Risikovariante G1. Die zweite Risikovariante, G2, ist nicht auf diesem Chip.")
    test = ("Ask for a urine protein test and a blood kidney test at check-ups, and keep blood pressure normal. A clinical APOL1 test settles it.",
            "Lass bei Kontrollen Eiweiß im Urin und die Nierenwerte im Blut prüfen und halte den Blutdruck normal. Ein klinischer APOL1-Test schafft Klarheit.")
    if g1 == 2:
        return item("kidneys", "health", "act", ("Kidneys (APOL1)", "Nieren (APOL1)"), ("Clearly raised", "Deutlich erhöht"), what, genes,
                    ("Two risk copies. The risk of kidney disease is several times the usual, but most people with two copies never get it.",
                     "Zwei Risikokopien. Das Risiko für Nierenkrankheiten ist mehrfach erhöht, aber die meisten Menschen mit zwei Kopien erkranken nie."), test, 5)
    if g1 == 1:
        return item("kidneys", "health", "act", ("Kidneys (APOL1)", "Nieren (APOL1)"), ("Worth checking", "Prüfen lassen"), what, genes,
                    ("With one copy the risk is only a little above normal. It would be higher if the unread G2 variant were there too.",
                     "Mit einer Kopie liegt das Risiko nur wenig über normal. Höher wäre es, wenn auch die nicht gelesene Variante G2 da wäre."), test, 5)
    return item("kidneys", "health", "ok", ("Kidneys (APOL1)", "Nieren (APOL1)"), ("No G1 copy", "Keine G1-Kopie"), what, genes,
                ("The more common of the two risk variants is missing. G2 stays unknown.", "Die häufigere der beiden Risikovarianten fehlt. G2 bleibt offen."),
                ("Normal blood pressure protects the kidneys anyway.", "Ein normaler Blutdruck schützt die Nieren ohnehin."))


def liver(p):
    main, tm6 = p.n("rs738409"), p.n("rs58542926")
    if main is None:
        return None
    small = p.n("rs641738")
    what = ("Fat building up in the liver. It's very common (about 1 in 4 adults), usually silent, and driven by belly weight, sugar and alcohol.",
            "Fett, das sich in der Leber ansammelt. Das ist sehr häufig (etwa 1 von 4 Erwachsenen), meist unbemerkt, und kommt vor allem von Bauchfett, Zucker und Alkohol.")
    genes = [f"{first_up(copies(main)[0])} of the risk letter in PNPLA3, the strongest fatty-liver gene.", f"{first_up(copies(main)[1])} des Risikobuchstabens in PNPLA3, dem stärksten Fettleber-Gen."]
    if tm6 is not None:
        genes = [genes[0] + f" TM6SF2: {copies(tm6)[0]}.", genes[1] + f" TM6SF2: {copies(tm6)[1]}."]
    if small is not None:
        genes = [genes[0] + f" MBOAT7, a weaker one: {copies(small)[0]}.", genes[1] + f" MBOAT7, ein schwächeres: {copies(small)[1]}."]
    title = ("Liver fat", "Leberfett")
    if main == 2 or (main and tm6):
        return item("liver", "health", "act", title, ("Clearly raised", "Deutlich erhöht"), what, tuple(genes),
                    ("Roughly 3 times the usual odds of liver fat, and more risk of scarring over the years. Weight and alcohol decide whether it matters.",
                     "Etwa 3-mal so hohe Chancen für Leberfett wie üblich, und über die Jahre ein höheres Risiko für Vernarbung. Ob es eine Rolle spielt, entscheiden Gewicht und Alkohol."),
                    ("Ask for liver values (ALT) at every routine blood test and mention PNPLA3. Drink little alcohol.",
                     "Lass die Leberwerte (ALT) bei jeder Blutkontrolle prüfen und erwähne PNPLA3. Trinke wenig Alkohol."), 12)
    if main == 1 or tm6:
        return item("liver", "health", "note", title, ("Slightly raised", "Leicht erhöht"), what, tuple(genes),
                    ("Roughly 1.5–2 times the usual odds of liver fat. With a normal weight and little alcohol it may never matter.",
                     "Etwa 1,5- bis 2-mal so hohe Chancen für Leberfett wie üblich. Mit normalem Gewicht und wenig Alkohol spielt es vielleicht nie eine Rolle."),
                    ("Liver values (ALT) in a routine blood test. Keep weight and alcohol in check.", "Leberwerte (ALT) bei der normalen Blutkontrolle. Achte auf Gewicht und Alkohol."), 12)
    return item("liver", "health", "ok", title, ("No main risk letter", "Kein Haupt-Risikobuchstabe"), what, tuple(genes),
                ("No strong inherited tendency.", "Keine starke erbliche Neigung."), ("The usual: normal weight, moderate alcohol.", "Das Übliche: normales Gewicht, wenig Alkohol."))


def eyes(p):
    cfh, arms = p.n("rs1410996"), p.n("rs11200638")
    if cfh is None or p.europe < .5:
        return None
    what = ("Age-related macular degeneration slowly damages the centre of the retina, usually after 60. Reading and recognising faces get harder.",
            "Die altersbedingte Makuladegeneration schädigt langsam die Mitte der Netzhaut, meist nach 60. Lesen und Gesichter erkennen werden schwerer.")
    genes = (f"{first_up(copies(cfh)[0])} of the risk letter in CFH, one of the two main genes. " + ("The other one, ARMS2, isn't on this chip." if arms is None else f"The other region, ARMS2/HTRA1: {copies(arms)[0]}."),
             f"{first_up(copies(cfh)[1])} des Risikobuchstabens in CFH, einem der zwei Hauptgene. " + ("Das andere, ARMS2, ist nicht auf diesem Chip." if arms is None else f"Die andere Region, ARMS2/HTRA1: {copies(arms)[1]}."))
    todo = ("Don't smoke, eat leafy greens and fish, wear sunglasses. From about 50, have the retina checked. If straight lines look wavy or a spot appears in the centre, see an eye doctor straight away.",
            "Nicht rauchen, grünes Blattgemüse und Fisch essen, Sonnenbrille tragen. Ab etwa 50 die Netzhaut prüfen lassen. Wenn gerade Linien wellig wirken oder in der Mitte ein Fleck erscheint, sofort zum Augenarzt.")
    title = ("Eyes: macular degeneration", "Augen: Makuladegeneration")
    if cfh == 2 or arms:
        return item("eyes", "health", "act", title, ("Raised", "Erhöht"), what, genes,
                    ("Up to about twice the average risk after 60. Most people with this result never lose much sight. Smoking roughly doubles the risk again.",
                     "Nach 60 bis etwa doppelt so hohes Risiko wie im Durchschnitt. Die meisten Menschen mit diesem Ergebnis verlieren nie viel Sehkraft. Rauchen verdoppelt das Risiko etwa noch einmal."), todo, 14)
    return item("eyes", "health", "ok", title, ("About average or lower", "Etwa durchschnittlich oder niedriger"), what, genes,
                ("No raised risk from the genes that could be read.", "Kein erhöhtes Risiko durch die lesbaren Gene."),
                ("Not smoking protects the eyes most.", "Nicht zu rauchen schützt die Augen am meisten."))


def b27(p):
    tags = [p.n("rs4349859"), p.n("rs116488202")]
    if None in tags or p.europe < .5:
        return None
    what = ("An immune type linked to inflammation of the lower spine, some joints and the eye.", "Ein Immuntyp, der mit Entzündungen der unteren Wirbelsäule, einiger Gelenke und des Auges zusammenhängt.")
    title = ("HLA-B27 (back, joints and eyes)", "HLA-B27 (Rücken, Gelenke und Augen)")
    if all(tags):
        return item("b27", "health", "act", title, ("Almost certainly positive", "Fast sicher positiv"), what,
                    ("The chip doesn't read HLA-B27 itself, but both letters that travel with it are there.", "Der Chip liest HLA-B27 nicht selbst, aber beide Buchstaben, die mit ihm vererbt werden, sind da."),
                    ("About 95% of people with HLA-B27 never get the spine disease. Knowing it helps, because the disease is often found years late.",
                     "Etwa 95 % der Menschen mit HLA-B27 bekommen die Wirbelsäulenkrankheit nie. Es zu wissen hilft, weil sie oft erst Jahre später erkannt wird."),
                    ("See a doctor about back pain that started before 45, lasts over 3 months and gets better with movement. A red, painful, light-sensitive eye needs a doctor the same day. Mention HLA-B27. Without symptoms there is nothing to treat.",
                     "Geh zum Arzt bei Rückenschmerzen, die vor 45 begonnen haben, länger als 3 Monate dauern und durch Bewegung besser werden. Ein rotes, schmerzendes, lichtempfindliches Auge muss am selben Tag angesehen werden. Erwähne HLA-B27. Ohne Beschwerden gibt es nichts zu behandeln."), 10)
    if not any(tags):
        return item("b27", "health", "ok", title, ("Very likely negative", "Sehr wahrscheinlich negativ"), what,
                    ("Neither of the two letters that travel with it is there.", "Keiner der zwei Buchstaben, die mit ihm vererbt werden, ist da."), ("No raised risk from this type.", "Kein erhöhtes Risiko durch diesen Typ."))
    return None


def psoriasis(p):
    tag = p.n("rs4406273")
    if tag is None or not (p.europe >= .5 or p.africa >= .5):
        return None
    what = ("A skin condition with thick, scaly, sometimes itchy patches, often on elbows, knees or scalp. It can also affect the joints.",
            "Eine Hautkrankheit mit dicken, schuppigen, manchmal juckenden Stellen, oft an Ellbogen, Knien oder Kopfhaut. Sie kann auch die Gelenke betreffen.")
    genes = (f"{first_up(copies(tag)[0])} of a letter that travels with HLA-C*06:02, the strongest psoriasis gene.", f"{first_up(copies(tag)[1])} eines Buchstabens, der mit HLA-C*06:02 vererbt wird, dem stärksten Schuppenflechte-Gen.")
    title = ("Psoriasis (HLA-C*06:02)", "Schuppenflechte (HLA-C*06:02)")
    if not tag:
        return item("psoriasis", "health", "ok", title, ("Main type not found", "Haupttyp nicht gefunden"), what, genes, ("Lower risk than average.", "Niedrigeres Risiko als der Durchschnitt."))
    look = ("See a doctor about a scaly patch that lasts more than a few weeks, small dents in the nails, or stiff, swollen joints.", "Geh zum Arzt bei einer schuppigen Stelle, die länger als ein paar Wochen bleibt, kleinen Dellen in den Nägeln oder steifen, geschwollenen Gelenken.")
    if p.africa >= .5:
        look = (look[0] + " On dark skin the patches often look purple, grey or dark brown, so they can be missed.", look[1] + " Auf dunkler Haut sehen die Stellen oft violett, grau oder dunkelbraun aus und werden leicht übersehen.")
    return item("psoriasis", "health", "act" if tag == 2 else "note", title, (("Clearly raised", "Deutlich erhöht") if tag == 2 else ("Raised", "Erhöht")), what, genes,
                ("The chance is several times the average, but only about 2 in 100 people get psoriasis. Most carriers never do.",
                 "Die Wahrscheinlichkeit ist mehrfach höher als im Durchschnitt, aber nur etwa 2 von 100 Menschen bekommen Schuppenflechte. Die meisten Träger nie."), look, 16)


def celiac(p):
    dq25, dq8 = p.n("rs2187668"), p.n("rs7454108")
    # Two letters mark DQ2.5 equally well. If they disagree, one of them is misleading, so nothing is claimed.
    if dq25 is None or dq25 != p.n("rs2854275"):
        return None
    what = ("A reaction to gluten that damages the gut. Nearly everyone who has it carries the immune type DQ2 or DQ8.", "Eine Reaktion auf Gluten, die den Darm schädigt. Fast alle Betroffenen tragen den Immuntyp DQ2 oder DQ8.")
    title = ("Celiac disease", "Zöliakie")
    if dq25 or dq8:
        found = " + ".join(name for name, value in (("DQ2.5", dq25), ("DQ8", dq8)) if value)
        return item("celiac", "health", "note", title, ("Possible, not likely", "Möglich, nicht wahrscheinlich"), what,
                    (f"Marker for {found}.", f"Marker für {found}."),
                    ("About 1 in 3 Europeans carry one of these types, and only about 3% of them get celiac disease.", "Etwa 1 von 3 Europäern trägt einen dieser Typen, und nur etwa 3 % davon bekommen Zöliakie."),
                    ("With lasting gut trouble, tiredness or anaemia, ask for the celiac blood test before you stop eating gluten. Otherwise the test doesn't work.",
                     "Bei anhaltenden Darmproblemen, Müdigkeit oder Blutarmut bitte um den Zöliakie-Bluttest, bevor du Gluten weglässt. Sonst funktioniert der Test nicht."), 30)
    return item("celiac", "health", "ok", title, ("Very unlikely", "Sehr unwahrscheinlich"), what,
                ("No sign of DQ2.5" + (" or DQ8." if dq8 is not None else ". DQ8 isn't on this chip."), "Kein Hinweis auf DQ2.5" + (" oder DQ8." if dq8 is not None else ". DQ8 ist nicht auf diesem Chip.")),
                ("Without these types celiac disease is rare.", "Ohne diese Typen ist Zöliakie selten."))


def heart(p):
    region = p.n("rs4977574")
    if region is None:
        return None
    lpa = p.total("rs10455872", "rs3798220")
    genes = [f"9p21, the best-known heart-attack region: {copies(region)[0]} of the risk letter.", f"9p21, die bekannteste Herzinfarkt-Region: {copies(region)[1]} des Risikobuchstabens."]
    if lpa is not None:
        genes[0] += " Lipoprotein(a): " + ("a risk letter was found." if lpa else "no risk letter.")
        genes[1] += " Lipoprotein(a): " + ("ein Risikobuchstabe wurde gefunden." if lpa else "kein Risikobuchstabe.")
    what = ("The inherited part of heart-attack risk.", "Der erbliche Teil des Herzinfarkt-Risikos.")
    title = ("Heart", "Herz")
    if lpa:
        return item("heart", "health", "act", title, ("Check lipoprotein(a)", "Lipoprotein(a) prüfen"), what, tuple(genes),
                    ("These letters often go with high lipoprotein(a), a strong inherited heart risk that a normal cholesterol test misses.", "Diese Buchstaben gehen oft mit hohem Lipoprotein(a) einher, einem starken erblichen Herzrisiko, das ein normaler Cholesterintest nicht zeigt."),
                    ("Ask once for a lipoprotein(a) blood test. Keep LDL cholesterol and blood pressure low.", "Bitte einmal um einen Lipoprotein(a)-Bluttest. Halte LDL-Cholesterin und Blutdruck niedrig."), 13)
    if region == 2:
        return item("heart", "health", "note", title, ("Slightly raised", "Leicht erhöht"), what, tuple(genes),
                    ("About 25% above average. Blood pressure, cholesterol and smoking count much more.", "Etwa 25 % über dem Durchschnitt. Blutdruck, Cholesterin und Rauchen zählen viel mehr."),
                    ("Have blood pressure and cholesterol checked regularly.", "Lass Blutdruck und Cholesterin regelmäßig prüfen."), 32)
    return item("heart", "health", "ok", title, ("About average", "Etwa durchschnittlich"), what, tuple(genes),
                ("No strong inherited heart risk from these spots.", "Kein starkes erbliches Herzrisiko durch diese Stellen."), ("Normal blood pressure and cholesterol checks.", "Normale Kontrollen von Blutdruck und Cholesterin."))


def clots(p):
    leiden, two = p.n("rs6025"), p.n("rs1799963")
    if leiden is None or two is None:
        return None
    what = ("Factor V Leiden and prothrombin are the two main clotting genes.", "Faktor V Leiden und Prothrombin sind die zwei wichtigsten Gerinnungsgene.")
    title = ("Blood clots", "Blutgerinnsel")
    genes = (f"Factor V Leiden: {copies(leiden)[0]}. Prothrombin variant: {copies(two)[0]}.", f"Faktor V Leiden: {copies(leiden)[1]}. Prothrombin-Variante: {copies(two)[1]}.")
    if leiden or two:
        return item("clots", "health", "act", title, ("Raised", "Erhöht"), what, genes,
                    ("About 3 to 5 times the usual clot risk with one copy, more with two. The basic risk is low: about 1 in 1,000 people a year.", "Mit einer Kopie etwa 3- bis 5-mal so hohes Risiko wie üblich, mit zwei mehr. Das Grundrisiko ist niedrig: etwa 1 von 1.000 Menschen pro Jahr."),
                    ("Confirm it with a clinical test. Tell doctors before surgery, in pregnancy, and before taking the pill or oestrogen.", "Lass es mit einem klinischen Test bestätigen. Sag es Ärzten vor Operationen, in der Schwangerschaft und vor der Pille oder Östrogen."), 8)
    return item("clots", "health", "ok", title, ("Good news", "Gute Nachricht"), what, genes, ("No strong inherited clotting tendency from these genes.", "Keine starke erbliche Gerinnungsneigung durch diese Gene."),
                ("On long flights, walk around and drink water, like everyone.", "Auf langen Flügen aufstehen und Wasser trinken, wie alle."))


def blood(p):
    o_tag, b_tag = p.n("rs505922"), p.n("rs8176746")
    if o_tag is None or b_tag is None or p.europe < .5:
        return None
    other = o_tag  # copies that are not group O
    group = "O" if not other else "A" if not b_tag else "B" if b_tag >= other else "AB"
    return item("blood", "health", "ok", ("Blood group", "Blutgruppe"), (f"Probably {group}", f"Wahrscheinlich {'0' if group == 'O' else group}"),
                ("The ABO gene decides the main group. The + or − part can't be read.", "Das AB0-Gen bestimmt die Hauptgruppe. Der Teil + oder − lässt sich nicht lesen."),
                ("Worked out from two neighbouring letters.", "Aus zwei Nachbar-Buchstaben abgeleitet."),
                (("Clot risk is slightly lower than for the other groups.", "Das Gerinnselrisiko ist etwas niedriger als bei den anderen Gruppen.") if group == "O" else
                 ("Clot risk is slightly higher than for group O.", "Das Gerinnselrisiko ist etwas höher als bei Gruppe 0.")),
                ("Never rely on this for a transfusion. Hospitals always test.", "Verlass dich bei einer Transfusion nie darauf. Krankenhäuser testen immer."))


def ms(p):
    tag, ptpn = p.n("rs3135388"), p.n("rs2476601")
    if tag is None or ptpn is None or p.europe < .5:
        return None
    genes = (f"Multiple sclerosis marker HLA-DRB1*15:01: {copies(tag)[0]}. PTPN22 (rheumatoid arthritis, type 1 diabetes, thyroid): {copies(ptpn)[0]}.",
             f"Multiple-Sklerose-Marker HLA-DRB1*15:01: {copies(tag)[1]}. PTPN22 (Rheuma, Typ-1-Diabetes, Schilddrüse): {copies(ptpn)[1]}.")
    what = ("Two well-proven markers for diseases where the immune system attacks the body.", "Zwei gut belegte Marker für Krankheiten, bei denen das Immunsystem den Körper angreift.")
    title = ("Autoimmune diseases", "Autoimmunkrankheiten")
    if tag or ptpn:
        return item("ms", "health", "note", title, ("Slightly raised", "Leicht erhöht"), what, genes,
                    ("The odds are about 1.5 to 3 times higher, but these diseases stay uncommon. Most carriers never get one.", "Die Chancen sind etwa 1,5- bis 3-mal so hoch, aber diese Krankheiten bleiben selten. Die meisten Träger bekommen keine."),
                    ("Only act on symptoms: swollen, stiff joints, or numbness or vision trouble that lasts days.", "Nur bei Beschwerden handeln: geschwollene, steife Gelenke oder Taubheit und Sehstörungen, die Tage dauern."), 34)
    return item("ms", "health", "ok", title, ("Good news", "Gute Nachricht"), what, genes, ("These spots don't add risk.", "Diese Stellen erhöhen das Risiko nicht."))


def skin_cancer(p):
    light, red = p.n("rs16891982"), p.total("rs1805008", "rs1805009")
    if light is None or p.europe < .5:
        return None
    red = (red or 0) + (p.n("rs1805007") or 0)
    if light < 2 and not red:
        return None
    return item("skin", "health", "note", ("Skin and sun", "Haut und Sonne"), ("Burns easily", "Verbrennt leicht"),
                ("How much pigment your skin makes decides how easily it burns, and how likely skin cancer is.", "Wie viel Pigment deine Haut bildet, bestimmt, wie leicht sie verbrennt und wie wahrscheinlich Hautkrebs ist."),
                (f"Main European light-skin letter (SLC45A2): {copies(light)[0]}. Red-hair gene (MC1R): " + ("a variant was found." if red else "none of the variants on this chip."),
                 f"Wichtigster europäischer Buchstabe für helle Haut (SLC45A2): {copies(light)[1]}. Rothaar-Gen (MC1R): " + ("eine Variante wurde gefunden." if red else "keine der Varianten auf diesem Chip.")),
                ("Your skin tends to burn, even if you tan. Skin cancers, mostly the common and curable ones, are more likely than average.", "Deine Haut verbrennt eher, auch wenn du braun wirst. Hautkrebs, meist die häufigen und heilbaren Arten, ist wahrscheinlicher als im Durchschnitt."),
                ("Sunscreen and a hat in strong sun. Show a doctor any mole that changes or a sore that doesn't heal. With many moles or bad past burns, see a skin doctor every year or two.",
                 "Sonnencreme und Hut bei starker Sonne. Zeig einem Arzt jeden Leberfleck, der sich verändert, und jede Wunde, die nicht heilt. Bei vielen Leberflecken oder schweren früheren Sonnenbränden alle ein bis zwei Jahre zum Hautarzt."), 20)


def thyroid(p):
    n = p.n("rs965513")
    if not n or p.europe < .5:
        return None
    return item("thyroid", "health", "note", ("Thyroid cancer marker", "Marker für Schilddrüsenkrebs"), ("Small effect", "Kleiner Effekt"),
                ("A common letter linked to thyroid cancer in several studies.", "Ein häufiger Buchstabe, der in mehreren Studien mit Schilddrüsenkrebs zusammenhängt."),
                (f"{first_up(copies(n)[0])} of the risk letter near PTCSC2, about +75% odds per copy.", f"{first_up(copies(n)[1])} des Risikobuchstabens bei PTCSC2, etwa +75 % Chancen pro Kopie."),
                ("The starting risk is very low, so it stays low.", "Das Ausgangsrisiko ist sehr niedrig und bleibt deshalb niedrig."), ("Have a lump in the neck checked. No extra screening needed.", "Lass einen Knoten am Hals prüfen. Keine zusätzliche Vorsorge nötig."), 40)


def prostate(p):
    if not p.male or p.africa < .5:
        return None
    return item("prostate", "health", "note", ("Prostate", "Prostata"), ("Matters through ancestry", "Wichtig wegen der Herkunft"),
                ("Prostate cancer is the most common cancer in men.", "Prostatakrebs ist der häufigste Krebs bei Männern."),
                ("This comes from your ancestry estimate, not from a single letter.", "Das kommt aus deiner Herkunftsschätzung, nicht aus einem einzelnen Buchstaben."),
                ("Men of African ancestry get it about twice as often as average, and earlier.", "Männer mit afrikanischer Herkunft bekommen ihn etwa doppelt so oft wie der Durchschnitt, und früher."),
                ("From about 40–45, talk to a doctor about a PSA blood test.", "Sprich ab etwa 40–45 mit einem Arzt über einen PSA-Bluttest."), 15)


def blood_cells(p):
    if p.africa < .25:
        return None
    hbc, tag = p.n("rs33930165"), p.n("rs1050829")
    genes = [], []
    if hbc is not None:
        genes[0].append(f"Haemoglobin C: {copies(hbc)[0]}."), genes[1].append(f"Hämoglobin C: {copies(hbc)[1]}.")
    if tag is not None:
        genes[0].append("G6PD: " + ("the letter that comes with the African type was found." if tag else "the letter that comes with the common African type is missing, so that type is very unlikely."))
        genes[1].append("G6PD: " + ("der Buchstabe, der mit dem afrikanischen Typ vorkommt, wurde gefunden." if tag else "der Buchstabe, der mit dem häufigen afrikanischen Typ vorkommt, fehlt, also ist dieser Typ sehr unwahrscheinlich."))
    genes[0].append("The sickle-cell letter itself isn't on this chip."), genes[1].append("Der Sichelzell-Buchstabe selbst ist nicht auf diesem Chip.")
    return item("blood_cells", "health", "note", ("Red blood cells", "Rote Blutkörperchen"), ("Test before having children", "Vor Kindern testen"),
                ("Sickle-cell and G6PD variants are common in people with African roots, because they protect against malaria.", "Sichelzell- und G6PD-Varianten sind bei Menschen mit afrikanischen Wurzeln häufig, weil sie vor Malaria schützen."),
                (" ".join(genes[0]), " ".join(genes[1])),
                ("About 1 in 12 people of African ancestry carry one sickle-cell copy. It mostly matters when both parents carry one.", "Etwa 1 von 12 Menschen mit afrikanischer Herkunft trägt eine Sichelzell-Kopie. Wichtig ist das vor allem, wenn beide Eltern eine tragen."),
                ("Before having children, do the simple blood test (haemoglobin electrophoresis). If a medicine needs a G6PD test, take the test.", "Mach vor Kindern den einfachen Bluttest (Hämoglobin-Elektrophorese). Wenn ein Medikament einen G6PD-Test braucht, mach den Test."), 22)


def stiff_heart(p):
    n = p.n("rs76992529")
    if n is None or p.africa < .25:
        return None
    title = ("Heart: the TTR V142I variant", "Herz: die TTR-Variante V142I")
    what = ("About 3–4% of people of African ancestry carry it. It can make the heart stiff after 60 and is often missed.", "Etwa 3–4 % der Menschen mit afrikanischer Herkunft tragen sie. Sie kann das Herz nach 60 steif machen und wird oft übersehen.")
    genes = (f"{first_up(copies(n)[0])}.", f"{first_up(copies(n)[1])}.")
    if n:
        return item("ttr", "health", "act", title, ("Found: confirm it", "Gefunden: bestätigen lassen"), what, genes, ("Many carriers never get ill, but knowing it leads to earlier treatment.", "Viele Träger werden nie krank, aber das Wissen führt zu früherer Behandlung."),
                    ("Ask for a clinical test, and tell a heart doctor. Watch for breathlessness and swollen legs.", "Bitte um einen klinischen Test und sag es einem Herzarzt. Achte auf Atemnot und geschwollene Beine."), 7)
    return item("ttr", "health", "ok", title, ("Not found", "Nicht gefunden"), what, genes, ("One inherited heart risk you don't have.", "Ein erbliches Herzrisiko, das du nicht hast."))


def quirks(p):
    duffy, gilbert = p.n("rs2814778"), p.n("rs887829")
    if duffy is None and gilbert is None:
        return None
    genes = [], []
    if duffy is not None:
        genes[0].append(f"Duffy-null (white cells): {copies(duffy)[0]}."), genes[1].append(f"Duffy-null (weiße Blutkörperchen): {copies(duffy)[1]}.")
    if gilbert is not None:
        genes[0].append(f"Gilbert type (bilirubin): {copies(gilbert)[0]}."), genes[1].append(f"Gilbert-Typ (Bilirubin): {copies(gilbert)[1]}.")
    shifted = [text for found, text in ((duffy == 2, ("a slightly low white count", "etwas niedrige weiße Blutkörperchen")), (gilbert == 2, ("a slightly high bilirubin", "ein etwas hohes Bilirubin"))) if found]
    what = ("Harmless variants that can shift normal blood values.", "Harmlose Varianten, die normale Blutwerte verschieben können.")
    title = ("Blood-test quirks", "Besonderheiten im Blutbild")
    joined = tuple(" ".join(part) for part in genes)
    if shifted:
        return item("quirks", "health", "note", title, ("Good to know", "Gut zu wissen"), what, joined,
                    ("For you, " + " and ".join(t[0] for t in shifted) + " can be normal.", "Bei dir " + ("können " if len(shifted) > 1 or duffy == 2 else "kann ") + " und ".join(t[1] for t in shifted) + " normal sein."),
                    ("Mention it if a blood test flags one of these values.", "Erwähne es, wenn einer dieser Werte auffällt."), 36)
    return item("quirks", "health", "ok", title, ("Not important", "Unwichtig"), what, joined, ("Your blood values shouldn't shift.", "Deine Blutwerte sollten sich nicht verschieben."))


def norovirus(p):
    n = p.n("rs492602")
    if n is None:
        return None
    what = ("Some people have a FUT2 gene that doesn't work, which makes them resistant to the most common norovirus types.", "Manche Menschen haben ein FUT2-Gen, das nicht funktioniert. Das macht sie gegen die häufigsten Noroviren resistent.")
    genes = (f"{first_up(copies(n)[0])} of the broken version.", f"{first_up(copies(n)[1])} der defekten Version.")
    if n == 2:
        return item("norovirus", "health", "ok", ("Norovirus", "Norovirus"), ("Largely resistant", "Weitgehend resistent"), what, genes, ("You rarely catch the most common types.", "Die häufigsten Typen bekommst du selten."))
    return item("norovirus", "health", "ok", ("Norovirus", "Norovirus"), ("No natural resistance", "Keine natürliche Resistenz"), what, genes, ("You can catch it like most people.", "Du kannst es bekommen wie die meisten."),
                ("Wash hands with soap. Alcohol gel works poorly against it.", "Hände mit Seife waschen. Alkoholgel hilft kaum dagegen."))


# ---------------------------------------------------------------- metabolism

def diabetes(p):
    n = p.n("rs7903146")
    if n is None:
        return None
    what = ("Blood sugar that stays too high, usually from middle age. Over the years it harms eyes, kidneys, nerves and heart.", "Blutzucker, der zu hoch bleibt, meist ab der Lebensmitte. Über die Jahre schadet er Augen, Nieren, Nerven und Herz.")
    genes = (f"{first_up(copies(n)[0])} of the risk letter in TCF7L2, the strongest common diabetes gene.", f"{first_up(copies(n)[1])} des Risikobuchstabens in TCF7L2, dem stärksten häufigen Diabetes-Gen.")
    title = ("Type 2 diabetes", "Typ-2-Diabetes")
    if n == 2:
        return item("diabetes", "metabolism", "act", title, ("Raised risk", "Erhöhtes Risiko"), what, genes,
                    ("About twice the risk of someone without the letter: very roughly 1 in 3 over a lifetime instead of 1 in 4 on average. It weakens the insulin release after meals. Weight and exercise count more than this gene.",
                     "Etwa doppelt so hohes Risiko wie ohne den Buchstaben: grob 1 von 3 im Leben statt durchschnittlich 1 von 4. Er schwächt die Insulinabgabe nach dem Essen. Gewicht und Bewegung zählen mehr als dieses Gen."),
                    ("Ask for an HbA1c blood test every year. Keep belly weight down, move daily, especially after meals, and limit sugary drinks and large portions of white pasta, bread and rice. Late signs: strong thirst, passing water often, tiredness, blurry vision.",
                     "Bitte jedes Jahr um einen HbA1c-Bluttest. Halte das Bauchfett niedrig, beweg dich täglich, vor allem nach dem Essen, und iss wenig Zuckergetränke und große Portionen weiße Nudeln, Brot und Reis. Späte Zeichen: starker Durst, häufiges Wasserlassen, Müdigkeit, verschwommenes Sehen."), 1)
    if n == 1:
        return item("diabetes", "metabolism", "note", title, ("Slightly raised", "Leicht erhöht"), what, genes,
                    ("About 40% higher odds than without the letter. Close to half of Europeans carry one.", "Etwa 40 % höhere Chancen als ohne den Buchstaben. Fast die Hälfte der Europäer trägt einen."),
                    ("Ask for an HbA1c blood test every few years. Keep belly weight down and stay active.", "Bitte alle paar Jahre um einen HbA1c-Bluttest. Halte das Bauchfett niedrig und bleib aktiv."), 11)
    extra = p.africa >= .5
    return item("diabetes", "metabolism", "ok", title, ("Nothing added by this gene", "Kein Zusatzrisiko durch dieses Gen"), what, genes,
                ("Your main diabetes gene doesn't add risk. Habits and family history decide.", "Dein wichtigstes Diabetes-Gen erhöht das Risiko nicht. Gewohnheiten und Familie entscheiden."),
                (("Diabetes is more common in people of African ancestry, so an HbA1c test every few years from about 40 is sensible.", "Diabetes ist bei afrikanischer Herkunft häufiger. Ein HbA1c-Test alle paar Jahre ab etwa 40 ist sinnvoll.") if extra else
                 ("Stay active and keep belly weight down.", "Bleib aktiv und halte das Bauchfett niedrig.")))


def weight(p):
    n = p.n("rs1421085")
    if n is None:
        return None
    what = ("Hundreds of genes nudge appetite and weight. FTO is the strongest.", "Hunderte Gene beeinflussen Appetit und Gewicht ein wenig. FTO ist das stärkste.")
    genes = (f"{first_up(copies(n)[0])} of the letter linked to higher weight.", f"{first_up(copies(n)[1])} des Buchstabens, der mit höherem Gewicht zusammenhängt.")
    tag, means = [(("Favourable", "Günstig"), ("At this gene your genetics help you a little.", "Bei diesem Gen hilft dir deine Genetik ein wenig.")),
                  (("Average", "Durchschnitt"), ("About 1.5 kg more on average than with none.", "Im Schnitt etwa 1,5 kg mehr als ohne.")),
                  (("Slightly raised", "Leicht erhöht"), ("About 3 kg more on average than with none. Being active cancels part of it.", "Im Schnitt etwa 3 kg mehr als ohne. Bewegung gleicht einen Teil davon aus."))][n]
    return item("weight", "metabolism", "note" if n == 2 else "ok", ("Weight (FTO)", "Gewicht (FTO)"), tag, what, genes, means, NOTHING if n < 2 else ("Regular exercise and enough sleep.", "Regelmäßige Bewegung und genug Schlaf."), 38)


def cholesterol(p):
    ldlr, pcsk9 = p.n("rs6511720"), p.n("rs11591147")
    if ldlr is None:
        return None
    good = bool(ldlr or pcsk9)
    return item("cholesterol", "metabolism", "ok", ("Cholesterol", "Cholesterin"), (("Slightly favourable", "Etwas günstig") if good else ("No clear signal", "Kein klares Signal")),
                ("LDL is the \"bad\" cholesterol. It's partly inherited.", "LDL ist das „schlechte“ Cholesterin. Es ist zum Teil erblich."),
                (f"Letter linked to lower LDL in LDLR: {copies(ldlr)[0]}." + (f" In PCSK9: {copies(pcsk9)[0]}." if pcsk9 is not None else ""),
                 f"Buchstabe für niedrigeres LDL in LDLR: {copies(ldlr)[1]}." + (f" In PCSK9: {copies(pcsk9)[1]}." if pcsk9 is not None else "")),
                (("These letters lower LDL a little.", "Diese Buchstaben senken LDL ein wenig.") if good else ("This says little on its own. Rare inherited high cholesterol can't be ruled out with this chip.", "Das allein sagt wenig. Seltenes erblich hohes Cholesterin lässt sich mit diesem Chip nicht ausschließen.")),
                ("A normal cholesterol test at check-ups.", "Ein normaler Cholesterintest bei Kontrollen."))


# ---------------------------------------------------------------- nutrition

def vitamin_d(p):
    n = p.total("rs2282679", "rs12785878", "rs10741657")
    if n is None:
        return None
    what = ("Made in the skin from sunlight, and found in oily fish and eggs. It keeps bones strong and helps muscles and the immune system.", "Entsteht in der Haut durch Sonne und steckt in fettem Fisch und Eiern. Es hält Knochen stark und hilft Muskeln und Immunsystem.")
    genes = (f"{n} of 6 letters in the three main vitamin D genes (GC, DHCR7, CYP2R1) point to lower levels. The European average is 2 to 3.", f"{n} von 6 Buchstaben in den drei wichtigsten Vitamin-D-Genen (GC, DHCR7, CYP2R1) deuten auf niedrigere Werte. Der europäische Durchschnitt ist 2 bis 3.")
    title = ("Vitamin D", "Vitamin D")
    dark = p.africa >= .5
    if n >= 4 or dark:
        means = ("Your genes lean towards lower levels.", "Deine Gene neigen zu niedrigeren Werten.") if n >= 4 else ("Your genes are about average here.", "Deine Gene sind hier etwa durchschnittlich.")
        if dark:
            means = (means[0] + " Darker skin also makes much less vitamin D from the same sun, so low levels are likely from October to April in Europe.", means[1] + " Dunklere Haut bildet aus derselben Sonne außerdem viel weniger Vitamin D. In Europa sind niedrige Werte von Oktober bis April wahrscheinlich.")
        return item("vitamin_d", "nutrition", "act" if dark else "note", title, ("Worth testing", "Testen lohnt sich"), what, genes, means,
                    ("Ask for a vitamin D blood test (25-OH), ideally in winter. If it's low, a doctor can suggest a daily dose of vitamin D3.", "Bitte um einen Vitamin-D-Bluttest (25-OH), am besten im Winter. Ist er niedrig, kann ein Arzt eine tägliche Dosis Vitamin D3 vorschlagen."), 18)
    return item("vitamin_d", "nutrition", "ok", title, ("Genes are fine", "Gene sind in Ordnung"), what, genes,
                ("Your genes don't pull it down. From October to April almost everyone in Europe still makes very little.", "Deine Gene drücken den Wert nicht. Von Oktober bis April bildet in Europa trotzdem fast jeder sehr wenig."),
                ("In summer, 15–20 minutes of sun a few times a week. In winter, oily fish or low-dose vitamin D3. Test it if you're often tired or rarely outside.", "Im Sommer ein paar Mal pro Woche 15–20 Minuten Sonne. Im Winter fetter Fisch oder niedrig dosiertes Vitamin D3. Testen lohnt sich, wenn du oft müde oder selten draußen bist."))


def iron(p):
    n, h63 = p.n("rs855791"), p.n("rs1799945")
    if n is None:
        return None
    legs = (p.n("rs2300478") or 0) + (p.n("rs3923809") or 0)
    genes = [f"{first_up(copies(n)[0])} of a letter in TMPRSS6 linked to slightly lower iron.", f"{first_up(copies(n)[1])} eines Buchstabens in TMPRSS6, der mit etwas weniger Eisen zusammenhängt."]
    if h63 is not None:
        genes[0] += f" Iron overload spot H63D: {copies(h63)[0]}."
        genes[1] += f" Eisenüberladung, Stelle H63D: {copies(h63)[1]}."
    what = ("Carries oxygen in the blood. Low iron causes tiredness, breathlessness and pale skin.", "Transportiert Sauerstoff im Blut. Zu wenig Eisen macht müde, kurzatmig und blass.")
    todo = ("Eat iron-rich foods (meat, lentils, beans) with vitamin C. Tea and coffee with meals block it. Don't take iron pills without a blood test. If you're tired, ask for ferritin.",
            "Iss eisenreiche Lebensmittel (Fleisch, Linsen, Bohnen) mit Vitamin C. Tee und Kaffee zum Essen hemmen die Aufnahme. Nimm keine Eisentabletten ohne Bluttest. Wenn du müde bist, bitte um den Ferritin-Wert.")
    if n:
        means = ("A small tilt towards lower iron. It doesn't mean you have too little.", "Eine kleine Neigung zu weniger Eisen. Das heißt nicht, dass du zu wenig hast.")
        if legs:
            means = (means[0] + " It fits with your restless-legs marker: low iron is the first thing to check there.", means[1] + " Das passt zu deinem Marker für unruhige Beine: Eisenmangel ist dort das Erste, was man prüft.")
        return item("iron", "nutrition", "note", ("Iron", "Eisen"), ("Slight tendency to low iron", "Leichte Neigung zu wenig Eisen"), what, tuple(genes), means, todo, 26)
    return item("iron", "nutrition", "ok", ("Iron", "Eisen"), ("Normal", "Normal"), what, tuple(genes), ("No tendency to low iron from this gene.", "Keine Neigung zu wenig Eisen durch dieses Gen."),
                ("Don't take iron pills without a blood test.", "Nimm keine Eisentabletten ohne Bluttest."))


def magnesium(p):
    parts = [p.n(m) for m in ("rs13146355", "rs8068318", "rs4072037", "rs3925584", "rs7903146")]
    known = [value for value in parts if value is not None]
    if len(known) < 4 or p.europe < .5:
        return None
    n, most = sum(known), 2 * len(known)
    low = n >= .6 * most
    return item("magnesium", "nutrition", "note" if low else "ok", ("Magnesium", "Magnesium"), (("Slightly unfavourable genes", "Etwas ungünstige Gene") if low else ("Normal", "Normal")),
                ("Needed for muscles, nerves, sleep and blood sugar. Found in nuts, seeds, whole grains, beans and greens.", "Wichtig für Muskeln, Nerven, Schlaf und Blutzucker. Steckt in Nüssen, Samen, Vollkorn, Bohnen und grünem Gemüse."),
                (f"{n} of {most} magnesium letters point to lower blood levels. Each effect is small.", f"{n} von {most} Magnesium-Buchstaben deuten auf niedrigere Blutwerte. Jeder Effekt ist klein."),
                (("A mild tendency to have a bit less.", "Eine leichte Neigung zu etwas weniger.") if low else ("Nothing unusual.", "Nichts Ungewöhnliches.")),
                (("A handful of nuts or seeds a day, whole grains and beans. A supplement only makes sense if a blood test is low or you often have cramps.", "Täglich eine Handvoll Nüsse oder Samen, Vollkorn und Bohnen. Ein Präparat lohnt sich nur bei niedrigem Bluttest oder häufigen Krämpfen.") if low else NOTHING), 42)


def folate(p):
    n = p.n("rs1801133")
    if n is None:
        return None
    return item("folate", "nutrition", "note" if n == 2 else "ok", ("Folate and MTHFR", "Folsäure und MTHFR"),
                [("Normal", "Normal"), ("One common copy: no special supplements", "Eine häufige Kopie: keine Spezialpräparate"), ("Two copies: eat enough folate", "Zwei Kopien: genug Folsäure essen")][n],
                ("Folate (vitamin B9) comes from greens, beans and citrus. The MTHFR gene helps the body use it.", "Folsäure (Vitamin B9) steckt in grünem Gemüse, Bohnen und Zitrusfrüchten. Das MTHFR-Gen hilft dem Körper, sie zu nutzen."),
                (f"{first_up(copies(n)[0])} of MTHFR C677T.", f"{first_up(copies(n)[1])} von MTHFR C677T."),
                [("Your folate processing is normal.", "Deine Folsäure-Verwertung ist normal."),
                 ("One copy slows the enzyme by about 30%. With normal food this has no proven effect on health.", "Eine Kopie bremst das Enzym um etwa 30 %. Mit normalem Essen hat das keine belegte Wirkung auf die Gesundheit."),
                 ("The enzyme works at about a third of its speed. Homocysteine can rise when folate is low.", "Das Enzym arbeitet mit etwa einem Drittel seiner Geschwindigkeit. Homocystein kann steigen, wenn Folsäure fehlt.")][n],
                [("Normal food covers it.", "Normales Essen reicht."), ("Eat greens and beans regularly. You don't need methylfolate.", "Iss regelmäßig grünes Gemüse und Bohnen. Methylfolat brauchst du nicht."),
                 ("Eat greens and beans daily. A homocysteine blood test shows whether it matters. When planning a pregnancy, ask a doctor about folic acid.", "Iss täglich grünes Gemüse und Bohnen. Ein Homocystein-Bluttest zeigt, ob es eine Rolle spielt. Frag bei Kinderwunsch einen Arzt nach Folsäure.")][n], 28)


def vitamin_a(p):
    n = p.n("rs12934922")
    if n is None:
        return None
    return item("vitamin_a", "nutrition", "ok", ("Vitamin A", "Vitamin A"), (("Slightly slower conversion", "Etwas langsamere Umwandlung") if n else ("Normal conversion", "Normale Umwandlung")),
                ("Needed for eyes, skin and immunity. The body can make it from the beta-carotene in orange and green vegetables.", "Wichtig für Augen, Haut und Abwehr. Der Körper kann es aus dem Beta-Carotin in orangem und grünem Gemüse bilden."),
                (f"{first_up(copies(n)[0])} of a slowing letter in BCO1.", f"{first_up(copies(n)[1])} eines bremsenden Buchstabens in BCO1."),
                (("You turn vegetables into vitamin A a bit less efficiently. With a mixed diet that's no problem.", "Du wandelst Gemüse etwas schlechter in Vitamin A um. Mit gemischter Kost ist das kein Problem.") if n else ("Nothing unusual at this spot.", "Nichts Ungewöhnliches an dieser Stelle.")),
                (("Some eggs, dairy or fish alongside vegetables.", "Etwas Ei, Milchprodukte oder Fisch zum Gemüse.") if n else NOTHING))


def omega(p):
    n = p.n("rs174546")
    if n is None:
        return None
    return item("omega", "nutrition", "ok" if n < 2 else "note", ("Omega-3 and omega-6 fats", "Omega-3- und Omega-6-Fette"),
                [("Efficient converter", "Gute Umwandlung"), ("Medium converter", "Mittlere Umwandlung"), ("Slow converter", "Langsame Umwandlung")][n],
                ("The FADS genes decide how well the body turns plant fats into the long-chain fats that heart and brain use.", "Die FADS-Gene bestimmen, wie gut der Körper Pflanzenfette in die langkettigen Fette umwandelt, die Herz und Gehirn nutzen."),
                (f"{first_up(copies(n)[0])} of the slower letter.", f"{first_up(copies(n)[1])} des langsameren Buchstabens."),
                [("You're good at it, but this works for omega-6 (sunflower oil, processed food) as well as for omega-3.", "Du kannst das gut, aber es gilt für Omega-6 (Sonnenblumenöl, Fertigessen) genauso wie für Omega-3."),
                 ("Ordinary, like close to half of Europeans.", "Normal, wie bei fast der Hälfte der Europäer."), ("Plant omega-3 (flaxseed, walnuts) alone gives you less.", "Pflanzliches Omega-3 (Leinsamen, Walnüsse) allein bringt dir weniger.")][n],
                ("Fish once or twice a week, olive oil as the main fat.", "Ein- bis zweimal pro Woche Fisch, Olivenöl als Hauptfett."), 44)


def caffeine(p):
    n = p.n("rs762551")
    if n is None:
        return None
    return item("caffeine", "nutrition", "ok" if not n else "note", ("Coffee and caffeine", "Kaffee und Koffein"),
                [("Fast: coffee is fine", "Schnell: Kaffee ist in Ordnung"), ("Medium: careful with late coffee", "Mittel: Vorsicht mit spätem Kaffee"), ("Slow: morning only", "Langsam: nur morgens")][n],
                ("How fast the liver (CYP1A2) clears caffeine decides how long a coffee keeps you awake.", "Wie schnell die Leber (CYP1A2) Koffein abbaut, bestimmt, wie lange dich ein Kaffee wach hält."),
                (f"{first_up(copies(n)[0])} of the slower letter.", f"{first_up(copies(n)[1])} des langsameren Buchstabens."),
                [("You clear caffeine quickly.", "Du baust Koffein schnell ab."), ("Caffeine may stay with you a while.", "Koffein bleibt vielleicht eine Weile in deinem Körper."), ("Caffeine probably stays in your body for a long time.", "Koffein bleibt wahrscheinlich lange in deinem Körper.")][n],
                [("2–4 coffees a day are fine. Not with iron-rich meals.", "2–4 Kaffee am Tag sind in Ordnung. Nicht zu eisenreichem Essen."), ("Keep coffee to the morning and early afternoon.", "Trink Kaffee am Vormittag und frühen Nachmittag."), ("1–2 coffees, in the morning.", "1–2 Kaffee, morgens.")][n], 46)


def milk(p):
    n = p.n("rs4988235")
    if n is None:
        return None
    what = ("Many adults stop making lactase, the enzyme that digests milk sugar. Milk can then cause bloating or diarrhoea.", "Viele Erwachsene bilden keine Laktase mehr, das Enzym für Milchzucker. Milch kann dann Blähungen oder Durchfall machen.")
    genes = (f"{first_up(copies(n)[0])} of the European milk-tolerance letter.", f"{first_up(copies(n)[1])} des europäischen Buchstabens für Milchverträglichkeit.")
    title = ("Milk (lactose)", "Milch (Laktose)")
    if n:
        return item("milk", "nutrition", "ok", title, ("You should tolerate milk", "Du solltest Milch vertragen"), what, genes, ("One copy is enough to keep making lactase.", "Eine Kopie reicht, um weiter Laktase zu bilden."))
    help_ = ("If milk bothers you: lactose-free milk, yogurt and aged cheese are usually fine.", "Wenn dir Milch Probleme macht: laktosefreie Milch, Joghurt und gereifter Käse gehen meist gut.")
    if p.europe < .5:
        return item("milk", "nutrition", "ok", title, ("Can't tell from this chip", "Mit diesem Chip nicht zu sagen"), what, genes, ("Other populations have their own tolerance letters, which this chip doesn't test. Your own experience is the best guide.", "Andere Bevölkerungen haben eigene Verträglichkeits-Buchstaben, die dieser Chip nicht testet. Deine eigene Erfahrung sagt mehr."), help_)
    return item("milk", "nutrition", "note", title, ("Probably lactose intolerant", "Wahrscheinlich laktoseintolerant"), what, genes, ("You probably make little lactase. How much milk you tolerate varies: a splash in coffee is often fine.", "Du bildest wahrscheinlich wenig Laktase. Wie viel Milch du verträgst, ist verschieden: ein Schuss im Kaffee geht oft."), help_, 24)


def alcohol(p):
    adh, aldh = p.n("rs1229984"), p.n("rs671")
    if adh is None or aldh is None:
        return None
    what = ("Two genes control how alcohol is broken down. Rare versions make people flush and feel sick.", "Zwei Gene steuern den Alkoholabbau. Seltene Versionen machen rot im Gesicht und lassen einen schlecht fühlen.")
    genes = (f"ADH1B, fast version: {copies(adh)[0]}. ALDH2, broken version: {copies(aldh)[0]}.", f"ADH1B, schnelle Version: {copies(adh)[1]}. ALDH2, defekte Version: {copies(aldh)[1]}.")
    title = ("Alcohol", "Alkohol")
    if aldh:
        return item("alcohol", "nutrition", "act", title, ("Alcohol is more harmful for you", "Alkohol schadet dir mehr"), what, genes, ("A poisonous by-product builds up when you drink. It raises the risk of oesophageal cancer.", "Beim Trinken sammelt sich ein giftiges Abbauprodukt an. Das erhöht das Risiko für Speiseröhrenkrebs."), ("Best avoid alcohol. Don't use pills against the flush.", "Am besten keinen Alkohol. Nimm keine Mittel gegen das Rotwerden."), 9)
    if adh:
        return item("alcohol", "nutrition", "ok", title, ("Some natural protection", "Etwas natürlicher Schutz"), what, genes, ("Alcohol feels unpleasant sooner, which protects against drinking too much.", "Alkohol fühlt sich früher unangenehm an. Das schützt davor, zu viel zu trinken."), ("Keep it moderate.", "Trink mäßig."))
    liver_ = bool(p.n("rs738409"))
    return item("alcohol", "nutrition", "note" if liver_ else "ok", title, ("No natural brake", "Keine natürliche Bremse"), what, genes,
                ("Alcohol doesn't make you feel bad early, so it's easier to drink more." + (" Your liver-fat gene makes your liver a bit more sensitive." if liver_ else ""), "Alkohol macht dir nicht früh Probleme, deshalb trinkt man leichter mehr." + (" Dein Leberfett-Gen macht deine Leber etwas empfindlicher." if liver_ else "")),
                ("Drink little, with alcohol-free days.", "Trink wenig, mit alkoholfreien Tagen."), 48)


def bitter(p):
    values = [p.n(m) for m in ("rs713598", "rs1726866", "rs10246939")]
    if None in values:
        return None
    n = min(values)
    return item("bitter", "nutrition", "ok", ("Bitter taste", "Bitterer Geschmack"), [("Weak taster", "Schmeckt Bitteres schwach"), ("Probably tastes bitterness", "Schmeckt Bitteres wahrscheinlich"), ("Strong taster", "Schmeckt Bitteres stark")][n],
                ("The TAS2R38 gene decides whether broccoli, sprouts, rocket and grapefruit taste bitter.", "Das Gen TAS2R38 bestimmt, ob Brokkoli, Rosenkohl, Rucola und Grapefruit bitter schmecken."),
                (f"{first_up(copies(n)[0])} of the full \"taster\" version.", f"{first_up(copies(n)[1])} der vollständigen „Schmecker“-Version."),
                [("These foods probably taste mild to you.", "Diese Lebensmittel schmecken dir wahrscheinlich mild."), ("You probably notice bitterness in these vegetables.", "Du bemerkst das Bittere in diesem Gemüse wahrscheinlich."), ("You probably find these vegetables more bitter than many people do.", "Du findest dieses Gemüse wahrscheinlich bitterer als viele andere.")][n],
                NOTHING if not n else ("Olive oil, lemon, roasting or cheese takes the bitterness off.", "Olivenöl, Zitrone, Rösten oder Käse nimmt die Bitterkeit."))


# ---------------------------------------------------------------- sleep and traits

def legs(p):
    main, second = p.n("rs2300478"), p.n("rs3923809")
    if main is None and second is None:
        return None
    # The BTBD9 letter is so common that one or two copies are the normal case in Europeans
    raised = bool(main) or (second or 0) > 0 and p.europe < .5
    genes = [], []
    if main is not None:
        genes[0].append(f"MEIS1, the strongest gene for it: {copies(main)[0]} of the risk letter."), genes[1].append(f"MEIS1, das stärkste Gen dafür: {copies(main)[1]} des Risikobuchstabens.")
    if second is not None:
        genes[0].append(f"BTBD9: {copies(second)[0]}."), genes[1].append(f"BTBD9: {copies(second)[1]}.")
    return item("legs", "sleep", "note" if raised else "ok", ("Restless legs", "Unruhige Beine"), (("Slightly raised chance", "Etwas höhere Wahrscheinlichkeit") if raised else ("About average", "Etwa durchschnittlich")),
                ("An uncomfortable urge to move your legs, mostly in the evening or in bed. About 5–10% of adults get it.", "Ein unangenehmer Drang, die Beine zu bewegen, meist abends oder im Bett. Etwa 5–10 % der Erwachsenen haben das."),
                tuple(" ".join(part) for part in genes),
                (("Somewhat more likely than average, but most people with this result never get it. Low iron is the biggest trigger.", "Etwas wahrscheinlicher als im Durchschnitt, aber die meisten Menschen mit diesem Ergebnis bekommen es nie. Eisenmangel ist der größte Auslöser.") if raised else ("Nothing special.", "Nichts Besonderes.")),
                (("Nothing now. If it happens, ask for a ferritin (iron) blood test first.", "Jetzt nichts. Wenn es auftritt, bitte zuerst um einen Ferritin-Bluttest (Eisen).") if raised else NOTHING), 27)


def eye_colour(p):
    n = p.n("rs12913832")
    if n is None or p.europe < .5:
        return None
    return item("eye_colour", "traits", "ok", ("Eye colour", "Augenfarbe"), [("Very likely brown", "Sehr wahrscheinlich braun"), ("Probably brown, green or hazel", "Wahrscheinlich braun, grün oder haselnussbraun"), ("Probably blue or grey", "Wahrscheinlich blau oder grau")][n],
                ("HERC2/OCA2 is the main switch for eye colour.", "HERC2/OCA2 ist der Hauptschalter für die Augenfarbe."), (f"{first_up(copies(n)[0])} of the blue-eye letter.", f"{first_up(copies(n)[1])} des Buchstabens für blaue Augen."),
                [("Blue eyes in your children are unlikely.", "Blaue Augen bei deinen Kindern sind unwahrscheinlich."), ("You can pass blue eyes on to your children.", "Du kannst blaue Augen an deine Kinder weitergeben."), ("You pass on the blue letter to every child.", "Du gibst den blauen Buchstaben an jedes Kind weiter.")][n])


def red_hair(p):
    known = [p.n(m) for m in ("rs1805007", "rs1805008", "rs1805009")]
    if known[1] is None or known[2] is None or p.europe < .5:
        return None
    n = min(2, sum(value or 0 for value in known))
    missing = known[0] is None
    if not n:
        return item("red_hair", "traits", "ok", ("Red-hair gene (MC1R)", "Rothaar-Gen (MC1R)"), ("Nothing found", "Nichts gefunden"), ("The main gene for red hair and freckles.", "Das Hauptgen für rote Haare und Sommersprossen."),
                    ("None of the main variants on this chip." + (" The most common one (R151C) isn't on it." if missing else ""), "Keine der Hauptvarianten auf diesem Chip." + (" Die häufigste (R151C) ist nicht darauf." if missing else "")), ("Red hair is unlikely.", "Rote Haare sind unwahrscheinlich."))
    return item("red_hair", "traits", "note", ("Red-hair gene (MC1R)", "Rothaar-Gen (MC1R)"), (("Probably one copy", "Wahrscheinlich eine Kopie") if n == 1 else ("Probably two copies", "Wahrscheinlich zwei Kopien")), ("The main gene for red hair and freckles.", "Das Hauptgen für rote Haare und Sommersprossen."),
                (f"{first_up(copies(n)[0])} of a main variant. These are uncommon, so a chip error is possible.", f"{first_up(copies(n)[1])} einer Hauptvariante. Diese sind nicht häufig, ein Chipfehler ist also möglich."),
                (("Rarely red hair, but maybe freckles, a reddish beard and quicker sunburn. Melanoma risk is slightly higher.", "Selten rote Haare, aber vielleicht Sommersprossen, ein rötlicher Bart und schneller Sonnenbrand. Das Risiko für schwarzen Hautkrebs ist etwas höher.") if n == 1 else ("Red or reddish hair is likely, and skin that burns fast.", "Rote oder rötliche Haare sind wahrscheinlich, und Haut, die schnell verbrennt.")),
                ("Sun protection, and show a doctor any mole that changes.", "Sonnenschutz, und zeig einem Arzt jeden Leberfleck, der sich verändert."), 45)


def baldness(p):
    n = p.n("rs1160312") if p.n("rs1160312") is not None else p.n("rs6047844")
    if n is None or not p.male or p.europe < .5:
        return None
    return item("baldness", "traits", "ok", ("Male hair loss", "Haarausfall bei Männern"), [("Lower tendency", "Geringere Neigung"), ("Average tendency", "Durchschnittliche Neigung"), ("Clear tendency", "Deutliche Neigung")][n],
                ("Strongly inherited, through many genes.", "Stark erblich, über viele Gene."), (f"{first_up(copies(n)[0])} of the main letter on chromosome 20, about +60% odds each.", f"{first_up(copies(n)[1])} des Hauptbuchstabens auf Chromosom 20, je etwa +60 % Chancen."),
                [("Less likely than average, but other genes count too.", "Weniger wahrscheinlich als im Durchschnitt, aber andere Gene zählen auch."), ("Like most men.", "Wie bei den meisten Männern."), ("Thinning with age is more likely than average.", "Dünner werdendes Haar im Alter ist wahrscheinlicher als im Durchschnitt.")][n],
                NOTHING if n < 2 else ("Only if it bothers you: treatments work best when started early.", "Nur wenn es dich stört: Behandlungen wirken früh am besten."))


def fun(p):
    wax, sneeze = p.n("rs17822931"), p.n("rs10427255")
    if wax is None:
        return None
    dry = wax == 2
    genes = ["Dry earwax." if dry else "Wet earwax.", "Trockenes Ohrenschmalz." if dry else "Feuchtes Ohrenschmalz."]
    if sneeze is not None:
        genes = [genes[0] + f" Sneezing in bright light: {copies(sneeze)[0]} of the letter.", genes[1] + f" Niesen bei hellem Licht: {copies(sneeze)[1]} des Buchstabens."]
    return item("fun", "traits", "ok", ("Fun traits", "Lustige Merkmale"), ("Just for fun", "Nur zum Spaß"), ("Small quirks with known genes.", "Kleine Eigenheiten mit bekannten Genen."), tuple(genes),
                ("The earwax type is almost certain. The sneeze is close to a coin flip.", "Der Ohrenschmalz-Typ ist fast sicher. Das Niesen ist fast ein Münzwurf."))


RULES = [kidneys, liver, eyes, b27, psoriasis, celiac, heart, clots, blood, ms, skin_cancer, thyroid, prostate, blood_cells, stiff_heart, quirks, norovirus,
         diabetes, weight, cholesterol, vitamin_d, iron, magnesium, folate, vitamin_a, omega, caffeine, milk, alcohol, bitter, legs, eye_colour, red_hair, baldness, fun]


# ---------------------------------------------------------------- one person's report

def read_doses(db):
    """Copies of the counted letter per marker. Calls whose letters don't fit the marker are counted as misfits."""
    doses, misfits = {}, 0
    marks = ",".join("?" * len(MARKERS))
    for marker, call in db.execute(f"SELECT marker, call FROM calls WHERE status='valid' AND marker IN ({marks})", list(MARKERS)):
        counted, other = MARKERS[marker]
        if len(call) != 2 or set(call) - {counted, other}:
            misfits += {counted, other} not in PAIRS
            continue
        doses[marker] = call.count(counted)
    return doses, misfits


def has_one_x(db):
    mixed, total = db.execute("SELECT sum(substr(call,1,1)<>substr(call,2,1)), count(*) FROM calls WHERE chrom='X' AND status='valid' AND length(call)=2").fetchone()
    return bool(total) and (mixed or 0) / total < .05


def build(doses, regions, one_x, estimated=(), language="en"):
    pick = 1 if language == "de" else 0
    person = Person(doses, regions, one_x)
    items = [found for rule in RULES if (found := rule(person))]
    for entry in items:
        for key in ("title", "tag", "what", "genes", "means", "todo"):
            entry[key] = entry[key][pick]
        entry["sensitive"] = False
    sure = [entry for entry in estimated if entry["probability"] >= SURE]
    replaced = {REPLACES[entry["id"]] for entry in sure if entry["id"] in REPLACES}
    items = [entry for entry in items if entry["id"] not in replaced]
    for entry in sure:
        items.append({"id": entry["id"], "section": ESTIMATE_SECTION.get(entry["id"], "health"), "level": entry["level"], "title": entry["title"],
                      "tag": entry["verdict"], "what": entry["what"], "genes": None, "means": entry["means"], "todo": entry["todo"],
                      "sensitive": entry["sensitive"], "probability": entry["probability"], "order": 21})
    # A hidden result always comes first in its section, so its place doesn't give it away
    items.sort(key=lambda entry: (not entry["sensitive"], LEVELS[entry["level"]], entry["order"]))
    sections = [{"id": key, "title": (english, german)[pick], "items": [entry for entry in items if entry["section"] == key]} for key, english, german in SECTIONS]
    first = [entry["id"] for entry in sorted(items, key=lambda entry: entry["order"]) if entry["level"] == "act" and not entry["sensitive"]]
    return {"status": "ready", "sections": [section for section in sections if section["items"]], "first": first}


def report(db, state, dataset_sha, language):
    doses, misfits = read_doses(db)
    # Letters that don't fit mean the file uses the other DNA strand, and every rule could be wrong
    if misfits > 2:
        return {"status": "strand"}
    if len(doses) < 15:
        return {"status": "few"}
    ancestry = (population.report(db, state.ref_dir, dataset_sha) or {}).get("ancestry") or {}
    regions = {row["name"]: row["share"] for row in ancestry.get("regions") or []}
    estimated = estimates.results(state.vault_dir, dataset_sha)
    result = build(doses, regions, has_one_x(db), estimated["items"], language)
    result["estimates"] = estimated["status"]
    result["ancestry"] = bool(regions)
    return result
