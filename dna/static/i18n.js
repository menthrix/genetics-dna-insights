"use strict";

// English/German switch. The app always produces English text; in German mode this layer swaps every
// text on the page for its German version, and back again, without reloading or closing open cards.
// Text without a German version stays in English. Nothing here contains personal data.
(() => {
  // {n} = number, {w} = one word, {t} = short text without a full stop, {u} = study unit, {} = a name that stays as it is.
  // {1}, {2}… in the German text insert the matched parts. Text parts are translated too when possible.
  const DE = {
    __proto__: null,
    // Estimated results
    "Alzheimer's (APOE)": "Alzheimer (APOE)",
    "The strongest common gene for Alzheimer's in later life. It has three types: e2 (protective), e3 (usual) and e4 (higher risk).": "Das stärkste häufige Gen für Alzheimer im Alter. Es hat drei Typen: e2 (schützend), e3 (üblich) und e4 (höheres Risiko).",
    "Probably e2/e3, the protective type": "Wahrscheinlich e2/e3, der schützende Typ",
    "Your inherited Alzheimer's risk is probably somewhat lower than average. It lowers the risk but doesn't remove it.": "Dein erbliches Alzheimer-Risiko ist wahrscheinlich etwas niedriger als im Durchschnitt. Es senkt das Risiko, beseitigt es aber nicht.",
    "If you want certainty, ask for a clinical APOE test, ideally with genetic counselling. Blood pressure, blood sugar, exercise and not smoking matter for everyone. Relatives may share this type, so ask before telling them.": "Sicherheit gibt ein klinischer APOE-Test, am besten mit genetischer Beratung. Blutdruck, Blutzucker, Bewegung und Nichtrauchen sind für alle wichtig. Verwandte können denselben Typ haben, also vor dem Erzählen fragen.",
    "Probably e3/e3, the usual type": "Wahrscheinlich e3/e3, der übliche Typ",
    "The most common type, with average inherited risk.": "Der häufigste Typ mit durchschnittlichem erblichem Risiko.",
    "Probably one e4 copy": "Wahrscheinlich eine e4-Kopie",
    "Raises the Alzheimer's risk about 2 to 3 times in people of European ancestry, and less in people of African ancestry. Most people with one copy never get it.": "Erhöht das Alzheimer-Risiko bei europäischer Herkunft auf etwa das 2- bis 3-Fache, bei afrikanischer Herkunft weniger. Die meisten Menschen mit einer Kopie erkranken nie.",
    "Probably two e4 copies": "Wahrscheinlich zwei e4-Kopien",
    "Raises the Alzheimer's risk clearly, but it isn't certain that someone gets it.": "Erhöht das Alzheimer-Risiko deutlich, aber es ist nicht sicher, dass jemand erkrankt.",
    "Probably e2/e4, a mixed type": "Wahrscheinlich e2/e4, ein gemischter Typ",
    "One protective and one risk copy. The risk is a bit above average.": "Eine schützende und eine Risikokopie. Das Risiko liegt etwas über dem Durchschnitt.",
    "Probably two e2 copies": "Wahrscheinlich zwei e2-Kopien",
    "Low Alzheimer's risk. In a few people this type raises blood fats.": "Niedriges Alzheimer-Risiko. Bei wenigen Menschen erhöht dieser Typ die Blutfette.",
    "HLA-B27 (back, joints and eyes)": "HLA-B27 (Rücken, Gelenke und Augen)",
    "An immune type linked to inflammation of the spine, the joints and the eyes.": "Ein Immuntyp, der mit Entzündungen von Wirbelsäule, Gelenken und Augen zusammenhängt.",
    "Probably no copy": "Wahrscheinlich keine Kopie",
    "This spot doesn't add risk.": "Diese Stelle erhöht das Risiko nicht.",
    "Probably one copy": "Wahrscheinlich eine Kopie",
    "About 95 in 100 carriers never get the spine disease.": "Etwa 95 von 100 Trägern bekommen die Wirbelsäulenkrankheit nie.",
    "See a doctor if back pain began before 45, lasts over 3 months, and is worst in the morning but eases with movement. A painful, red, light-sensitive eye needs a same-day check. A blood test confirms the type.": "Zum Arzt, wenn Rückenschmerzen vor 45 begannen, länger als 3 Monate dauern und morgens am stärksten sind, sich aber durch Bewegung bessern. Ein schmerzendes, rotes, lichtempfindliches Auge am selben Tag untersuchen lassen. Ein Bluttest bestätigt den Typ.",
    "Probably two copies": "Wahrscheinlich zwei Kopien",
    "Psoriasis (HLA-C*06:02)": "Schuppenflechte (HLA-C*06:02)",
    "The strongest known gene for psoriasis, a skin condition with thick, scaly patches.": "Das stärkste bekannte Gen für Schuppenflechte, eine Hautkrankheit mit dicken, schuppigen Stellen.",
    "The chance of psoriasis is several times the average, but most carriers never get it.": "Die Wahrscheinlichkeit für Schuppenflechte ist um ein Mehrfaches höher als im Durchschnitt, aber die meisten Träger bekommen sie nie.",
    "See a doctor about a scaly patch that lasts more than a few weeks, small dents in the nails, or stiff, swollen joints. On dark skin the patches often look purple, grey or brown.": "Zum Arzt bei einer schuppigen Stelle, die länger als ein paar Wochen bleibt, kleinen Dellen in den Nägeln oder steifen, geschwollenen Gelenken. Auf dunkler Haut wirken die Stellen oft violett, grau oder braun.",
    "Two copies raise the chance of psoriasis more than one. Even so, most people with two copies never get it.": "Zwei Kopien erhöhen die Wahrscheinlichkeit für Schuppenflechte stärker als eine. Trotzdem bekommen sie die meisten Menschen mit zwei Kopien nie.",
    "Celiac disease (HLA-DQ2.5)": "Zöliakie (HLA-DQ2.5)",
    "The main immune type behind celiac disease, a reaction to gluten.": "Der wichtigste Immuntyp hinter Zöliakie, einer Reaktion auf Gluten.",
    "Without this type, celiac disease is much less likely.": "Ohne diesen Typ ist Zöliakie viel unwahrscheinlicher.",
    "About 1 in 3 Europeans has this type, and only a few in 100 of them get celiac disease.": "Etwa 1 von 3 Europäern hat diesen Typ, und nur wenige von 100 davon bekommen Zöliakie.",
    "If you have lasting gut trouble, ask for a celiac blood test before you stop eating gluten.": "Bei anhaltenden Darmbeschwerden einen Zöliakie-Bluttest machen lassen, bevor du auf Gluten verzichtest.",
    "Celiac disease, second type (HLA-DQ8)": "Zöliakie, zweiter Typ (HLA-DQ8)",
    "A less common immune type that can also lead to celiac disease and type 1 diabetes.": "Ein selterener Immuntyp, der ebenfalls zu Zöliakie und Typ-1-Diabetes führen kann.",
    "Slightly raised chance. Most carriers get neither disease.": "Leicht erhöhte Wahrscheinlichkeit. Die meisten Träger bekommen keine der beiden Krankheiten.",
    "Multiple sclerosis (HLA-DRB1*15)": "Multiple Sklerose (HLA-DRB1*15)",
    "The strongest known gene for multiple sclerosis (MS), a disease of the nervous system.": "Das stärkste bekannte Gen für Multiple Sklerose (MS), eine Krankheit des Nervensystems.",
    "Roughly triples the chance per copy, but MS stays rare: over 99 in 100 carriers never get it.": "Verdreifacht die Wahrscheinlichkeit pro Kopie ungefähr, aber MS bleibt selten: Über 99 von 100 Trägern bekommen sie nie.",
    "Rheumatoid arthritis (HLA-DRB1*04)": "Rheumatoide Arthritis (HLA-DRB1*04)",
    "The strongest known immune type for rheumatoid arthritis, an inflammation of the joints.": "Der stärkste bekannte Immuntyp für rheumatoide Arthritis, eine Entzündung der Gelenke.",
    "A few times the average chance. Most carriers never get it, and smoking raises the risk further.": "Die Wahrscheinlichkeit ist ein paarmal so hoch wie im Durchschnitt. Die meisten Träger bekommen sie nie, und Rauchen erhöht das Risiko weiter.",
    "See a doctor if finger or toe joints stay swollen and stiff in the morning for weeks.": "Zum Arzt, wenn Finger- oder Zehengelenke wochenlang morgens geschwollen und steif sind.",
    "Behçet's disease (HLA-B*51)": "Morbus Behçet (HLA-B*51)",
    "An immune type linked to Behçet's disease, a rare inflammation of blood vessels.": "Ein Immuntyp, der mit Morbus Behçet zusammenhängt, einer seltenen Entzündung der Blutgefäße.",
    "The disease is so rare that almost no carrier gets it.": "Die Krankheit ist so selten, dass fast kein Träger sie bekommt.",
    "Only worth mentioning if mouth ulcers keep coming back together with eye inflammation.": "Nur erwähnenswert, wenn Geschwüre im Mund zusammen mit Augenentzündungen immer wiederkommen.",
    "Eyes: macular degeneration (ARMS2)": "Augen: Makuladegeneration (ARMS2)",
    "One of the two main genes for age-related macular degeneration, which damages central vision in later life.": "Eines der zwei Hauptgene für altersbedingte Makuladegeneration, die im Alter das zentrale Sehen schädigt.",
    "Raises the risk after about 60, roughly 2 to 3 times in Europeans.": "Erhöht das Risiko ab etwa 60, bei Europäern ungefähr auf das 2- bis 3-Fache.",
    "Don't smoke, and have the retina checked from about 50.": "Nicht rauchen und die Netzhaut ab etwa 50 kontrollieren lassen.",
    "Raises the risk after about 60 clearly, several times in Europeans. Many people with two copies still never get it.": "Erhöht das Risiko ab etwa 60 deutlich, bei Europäern auf ein Mehrfaches. Viele Menschen mit zwei Kopien bekommen sie trotzdem nie.",
    "Iron overload (HFE C282Y)": "Eisenüberladung (HFE C282Y)",
    "The main gene for hereditary iron overload (haemochromatosis).": "Das wichtigste Gen für erbliche Eisenüberladung (Hämochromatose).",
    "One copy rarely causes trouble.": "Eine Kopie macht selten Probleme.",
    "Two copies can slowly build up too much iron.": "Durch zwei Kopien kann sich langsam zu viel Eisen ansammeln.",
    "Ask a doctor for ferritin and transferrin saturation.": "Beim Arzt Ferritin und Transferrinsättigung bestimmen lassen.",
    "Lungs: alpha-1 antitrypsin (Z type)": "Lunge: Alpha-1-Antitrypsin (Z-Typ)",
    "A gene that protects the lungs and liver.": "Ein Gen, das Lunge und Leber schützt.",
    "One copy matters mainly for smokers.": "Eine Kopie ist vor allem für Raucher wichtig.",
    "Don't smoke.": "Nicht rauchen.",
    "Two copies can damage the lungs and liver.": "Zwei Kopien können Lunge und Leber schädigen.",
    "Ask a doctor for an alpha-1 antitrypsin blood test.": "Beim Arzt einen Alpha-1-Antitrypsin-Bluttest machen lassen.",
    "Kidneys (APOL1 G2)": "Nieren (APOL1 G2)",
    "The second kidney risk variant common in West African ancestry. Two APOL1 risk copies in total (G1 or G2) make kidney disease clearly more likely.": "Die zweite Nieren-Risikovariante, die bei westafrikanischer Herkunft häufig ist. Insgesamt zwei APOL1-Risikokopien (G1 oder G2) machen Nierenkrankheiten deutlich wahrscheinlicher.",
    "This variant probably adds nothing. The G1 variant is read separately.": "Diese Variante trägt wahrscheinlich nichts bei. Die Variante G1 wird getrennt gelesen.",
    "With African ancestry, a urine and blood kidney test at check-ups still makes sense. A clinical APOL1 test gives certainty.": "Bei afrikanischer Herkunft bleibt ein Nierentest mit Urin und Blut bei Kontrollen sinnvoll. Ein klinischer APOL1-Test gibt Sicherheit.",
    "One copy alone adds little. Together with a G1 copy the risk is clearly raised.": "Eine Kopie allein trägt wenig bei. Zusammen mit einer G1-Kopie ist das Risiko deutlich erhöht.",
    "Two copies raise the kidney risk several times.": "Zwei Kopien erhöhen das Nierenrisiko auf ein Mehrfaches.",
    "Sickle-cell trait (HbS)": "Sichelzell-Anlage (HbS)",
    "A change in the red blood pigment, most common in people of African ancestry.": "Eine Veränderung des roten Blutfarbstoffs, am häufigsten bei Menschen afrikanischer Herkunft.",
    "Probably not a carrier.": "Wahrscheinlich kein Träger.",
    "Before having children, a simple blood test (haemoglobin electrophoresis) gives certainty.": "Vor einem Kinderwunsch gibt ein einfacher Bluttest (Hämoglobin-Elektrophorese) Sicherheit.",
    "Carriers are healthy. It matters when having children with another carrier.": "Träger sind gesund. Es wird wichtig bei Kindern mit einem anderen Träger.",
    "Two copies cause sickle-cell disease, which would normally be known since childhood.": "Zwei Kopien verursachen die Sichelzellkrankheit, die normalerweise seit der Kindheit bekannt wäre.",
    "Haemoglobin C trait": "Hämoglobin-C-Anlage",
    "A milder relative of sickle-cell trait.": "Eine mildere Verwandte der Sichelzell-Anlage.",
    "Cystic fibrosis carrier (CFTR F508del)": "Träger für Mukoviszidose (CFTR F508del)",
    "The most common cystic fibrosis variant in Europe.": "Die in Europa häufigste Mukoviszidose-Variante.",
    "This doesn't replace a real test when a doctor recommends one.": "Das ersetzt keinen echten Test, wenn ein Arzt ihn empfiehlt.",
    "Before having children, ask for a carrier test for both partners.": "Vor einem Kinderwunsch einen Trägertest für beide Partner machen lassen.",
    "Inherited deafness carrier (GJB2 35delG)": "Träger für erbliche Taubheit (GJB2 35delG)",
    "The most common variant behind inherited deafness in Europe.": "Die in Europa häufigste Variante hinter erblicher Taubheit.",
    "G6PD deficiency (African A− type)": "G6PD-Mangel (afrikanischer A−-Typ)",
    "A lack of an enzyme that protects red blood cells. Some medicines and fava beans can then cause problems.": "Ein Mangel an einem Enzym, das rote Blutkörperchen schützt. Manche Medikamente und Favabohnen können dann Probleme machen.",
    "The common African type is unlikely. Other types can't be ruled out.": "Der häufige afrikanische Typ ist unwahrscheinlich. Andere Typen sind nicht ausgeschlossen.",
    "A man with this copy has the deficiency, usually without symptoms.": "Ein Mann mit dieser Kopie hat den Mangel, meist ohne Beschwerden.",
    "Ask for a G6PD blood test and tell doctors before new medicines.": "Einen G6PD-Bluttest machen lassen und Ärzte vor neuen Medikamenten informieren.",
    "Prostate: strongest African marker (8q24)": "Prostata: stärkster afrikanischer Marker (8q24)",
    "A marker found almost only in people of African ancestry that roughly doubles prostate cancer risk.": "Ein Marker, der fast nur bei Menschen afrikanischer Herkunft vorkommt und das Prostatakrebsrisiko ungefähr verdoppelt.",
    "Good news, but men of African ancestry still have about twice the average risk.": "Gute Nachricht, aber Männer afrikanischer Herkunft haben trotzdem etwa das doppelte Durchschnittsrisiko.",
    "Men of African ancestry should talk to a doctor about a PSA test from about 40 to 45.": "Männer afrikanischer Herkunft sollten ab etwa 40 bis 45 mit einem Arzt über einen PSA-Test sprechen.",
    "Prostate cancer is clearly more likely than average, and it can appear earlier.": "Prostatakrebs ist deutlich wahrscheinlicher als im Durchschnitt und kann früher auftreten.",
    "Liver protection (HSD17B13)": "Leberschutz (HSD17B13)",
    "One version of this gene protects a fatty liver from inflammation and scarring.": "Eine Version dieses Gens schützt eine Fettleber vor Entzündung und Vernarbung.",
    "No extra protection, which is the usual type.": "Kein zusätzlicher Schutz, das ist der übliche Typ.",
    "Good news: some protection against liver scarring.": "Gute Nachricht: etwas Schutz vor Lebervernarbung.",
    "Very low cholesterol (PCSK9 C679X)": "Sehr niedriges Cholesterin (PCSK9 C679X)",
    "A rare helpful variant that lowers LDL cholesterol and protects the heart.": "Eine seltene günstige Variante, die LDL-Cholesterin senkt und das Herz schützt.",
    "The usual type.": "Der übliche Typ.",
    "Good news: clearly lower LDL cholesterol.": "Gute Nachricht: deutlich niedrigeres LDL-Cholesterin.",
    "Blood group (ABO)": "Blutgruppe (AB0)",
    "The gene that decides the main blood group. The + or − part can't be read.": "Das Gen, das die Hauptblutgruppe bestimmt. Der Teil + oder − ist nicht lesbar.",
    "Probably group A": "Wahrscheinlich Gruppe A",
    "Clot risk is slightly higher than for group O.": "Das Thromboserisiko ist etwas höher als bei Gruppe 0.",
    "Never rely on this for a transfusion. Hospitals always test.": "Verlass dich bei einer Transfusion nie darauf. Krankenhäuser testen immer.",
    "Probably group B": "Wahrscheinlich Gruppe B",
    "Probably group AB": "Wahrscheinlich Gruppe AB",
    "Probably group O": "Wahrscheinlich Gruppe 0",
    "Clot risk is slightly lower than for the other groups.": "Das Thromboserisiko ist etwas niedriger als bei den anderen Gruppen.",
    "Norovirus resistance (FUT2)": "Norovirus-Resistenz (FUT2)",
    "People with two broken copies of FUT2 are resistant to the most common norovirus types.": "Menschen mit zwei defekten FUT2-Kopien sind gegen die häufigsten Norovirus-Typen resistent.",
    "No natural resistance, like most people.": "Keine natürliche Resistenz, wie bei den meisten Menschen.",
    "Wash hands with soap, because alcohol gel works poorly against norovirus.": "Hände mit Seife waschen, denn Alkoholgel wirkt schlecht gegen Noroviren.",
    "Good news: probably resistant to the most common norovirus types.": "Gute Nachricht: wahrscheinlich resistent gegen die häufigsten Norovirus-Typen.",
    "HIV resistance (CCR5 delta 32)": "HIV-Resistenz (CCR5 delta 32)",
    "Two copies of this variant block the most common HIV strains.": "Zwei Kopien dieser Variante blockieren die häufigsten HIV-Stämme.",
    "No natural protection, like most people.": "Kein natürlicher Schutz, wie bei den meisten Menschen.",
    "One copy doesn't protect against infection.": "Eine Kopie schützt nicht vor einer Ansteckung.",
    "Strong but not complete protection against HIV infection.": "Starker, aber nicht vollständiger Schutz vor einer HIV-Ansteckung.",
    "Protection is still needed.": "Schutz bleibt nötig.",
    "Severe COVID-19 (chromosome 3)": "Schwerer COVID-19-Verlauf (Chromosom 3)",
    "The strongest known marker for a severe course of COVID-19.": "Der stärkste bekannte Marker für einen schweren COVID-19-Verlauf.",
    "A severe course was up to about twice as likely per copy, mostly before vaccines.": "Ein schwerer Verlauf war pro Kopie bis zu etwa doppelt so wahrscheinlich, vor allem vor den Impfungen.",
    "Keep recommended vaccinations up to date.": "Empfohlene Impfungen aktuell halten.",
    "Red-hair gene (MC1R R151C)": "Rothaar-Gen (MC1R R151C)",
    "A main variant for red hair, freckles and burning easily.": "Eine wichtige Variante für rote Haare, Sommersprossen und schnellen Sonnenbrand.",
    "Can mean freckles and easier burning, and raises the melanoma risk somewhat.": "Kann Sommersprossen und schnelleren Sonnenbrand bedeuten und erhöht das Melanomrisiko etwas.",
    "Use sun protection, and show a doctor any mole that changes.": "Sonnenschutz verwenden und jedes Muttermal, das sich verändert, einem Arzt zeigen.",
    "Red-hair gene (MC1R R160W)": "Rothaar-Gen (MC1R R160W)",
    "Muscle type (ACTN3)": "Muskeltyp (ACTN3)",
    "A gene for fast muscle fibres, used in sprinting and lifting.": "Ein Gen für schnelle Muskelfasern, wichtig beim Sprinten und Heben.",
    "Probably the power type": "Wahrscheinlich der Krafttyp",
    "Just for fun: the effect on normal training is very small.": "Nur zum Spaß: Der Effekt auf normales Training ist sehr klein.",
    "Probably the mixed type": "Wahrscheinlich der Mischtyp",
    "Probably the endurance type": "Wahrscheinlich der Ausdauertyp",
    "Coriander tastes like soap": "Koriander schmeckt nach Seife",
    "A letter near a smell gene that makes some people find coriander soapy.": "Ein Buchstabe neben einem Geruchsgen, durch den Koriander für manche nach Seife schmeckt.",
    "Probably the soapy type": "Wahrscheinlich der Seifentyp",
    "Just for fun: the effect is small.": "Nur zum Spaß: Der Effekt ist klein.",
    "Probably in between": "Wahrscheinlich dazwischen",
    "Probably not the soapy type": "Wahrscheinlich nicht der Seifentyp",
    "Estimated": "Geschätzt",
    "Estimated from nearby markers": "Geschätzt aus Nachbar-Markern",
    "Your chip didn't read these DNA letters. They are worked out from the letters around them, because neighbouring DNA is usually inherited together. Only answers that are at least 50% likely are shown.": "Diese DNA-Buchstaben hat dein Chip nicht gelesen. Sie sind aus den Buchstaben daneben berechnet, weil benachbarte DNA meist zusammen vererbt wird. Gezeigt werden nur Ergebnisse, die mindestens zu 50 % wahrscheinlich sind.",
    "Estimates, not measurements.": "Schätzungen, keine Messungen.",
    "Probably nothing to worry about": "Wahrscheinlich kein Grund zur Sorge",
    "The percentage says how likely it is that you have this type, not how likely you are to get a disease. Confirm anything important with a clinical test.": "Die Prozentzahl sagt, wie wahrscheinlich du diesen Typ hast, nicht wie wahrscheinlich du krank wirst. Lass alles Wichtige mit einem klinischen Test bestätigen.",
    "Worth knowing": "Gut zu wissen",
    "No estimates have been calculated for this file yet.": "Für diese Datei wurden noch keine Schätzungen berechnet.",
    "Hidden until you open it": "Verborgen, bis du es öffnest",
    "Some people prefer not to know this result. Relatives may share it.": "Manche Menschen möchten dieses Ergebnis lieber nicht wissen. Verwandte können es teilen.",
    "Show my result": "Mein Ergebnis zeigen",
    "What it means": "Was es bedeutet",
    "How sure": "Wie sicher",
    "Loading estimates…": "Schätzungen werden geladen…",
    "Left out because no answer reached 50%:": "Weggelassen, weil keine Antwort 50 % erreicht hat:",
    "{n} likely": "{1} wahrscheinlich",
    "Probably nothing to worry about ({n})": "Wahrscheinlich kein Grund zur Sorge ({1})",
    "This answer was right for {n} of {n} reference people in the test.": "Diese Antwort stimmte im Test bei {1} von {2} Referenzpersonen.",
    "It uses {n} markers around the gene.": "Sie nutzt {1} Marker rund um das Gen.",
    "In the reference group, {n} of people have this type.": "In der Referenzgruppe haben {1} der Menschen diesen Typ.",
    // Plain-language report
    "My report": "Mein Bericht",
    "Writing your report…": "Dein Bericht wird erstellt…",
    "Your DNA in plain words": "Deine DNA in einfachen Worten",
    "This file has too few of the letters the report needs.": "Diese Datei enthält zu wenige der Buchstaben, die der Bericht braucht.",
    "This file seems to use the other DNA strand, so a report could be wrong. No report is shown.": "Diese Datei nutzt anscheinend den anderen DNA-Strang, deshalb könnte ein Bericht falsch sein. Es wird kein Bericht gezeigt.",
    "Not a diagnosis.": "Keine Diagnose.",
    "Consumer chips make mistakes, and genes are only part of the picture. Confirm anything important with a clinical test.": "Chips für Privatkunden machen Fehler, und Gene sind nur ein Teil des Bildes. Lass alles Wichtige mit einem klinischen Test bestätigen.",
    "Look at these first": "Das zuerst ansehen",
    "More estimates, nothing to act on ({n})": "Weitere Schätzungen, nichts zu tun ({1})",
    "What your genes say": "Was deine Gene sagen",
    "Estimated from nearby markers, {n} likely.": "Aus Nachbar-Markern geschätzt, {1} wahrscheinlich.",
    "Your ancestry couldn't be estimated, so topics that depend on it are left out.": "Deine Herkunft ließ sich nicht schätzen, deshalb fehlen Themen, die davon abhängen.",
    "Results that need an estimate, such as Alzheimer's (APOE), appear once the estimates for this file are calculated.": "Ergebnisse, die eine Schätzung brauchen, etwa Alzheimer (APOE), erscheinen, sobald die Schätzungen für diese Datei berechnet sind.",
    // Navigation and page frame
    "Skip to content": "Zum Inhalt springen", "Workspace": "Arbeitsbereich", "Sections": "Bereiche", "More sections": "Weitere Bereiche",
    "Language": "Sprache",
    "Overview": "Übersicht", "Ask My DNA": "Frag meine DNA", "Variant Explorer": "Variantensuche", "Genetic Insights": "Genetische Einblicke",
    "Evidence Explorer": "Belegsuche", "Research Discovery": "Neue Forschung", "System Monitor": "Systemstatus",
    "Ask": "Fragen", "Profile": "Profil", "Me": "Ich", "Switching profile…": "Profil wird gewechselt…", "Unknown profile.": "Unbekanntes Profil.", "Profile names need 1 to 40 characters.": "Profilnamen brauchen 1 bis 40 Zeichen.", "Insights": "Einblicke", "Variants": "Varianten", "More": "Mehr", "Passkeys": "Passkeys", "Lock": "Sperren", "Refresh": "Aktualisieren",
    "Connecting": "Verbinden", "Synthetic demo": "Demo mit erfundenen Daten", "Offline worker": "Offline-Analyse",
    "Import quality, measured markers, and reference status.": "Importqualität, gemessene Marker und Stand der Referenzdaten.",
    "Explore your measured markers and trace each finding to its evidence.": "Erkunde deine gemessenen Marker und verfolge jeden Befund bis zu seinen Belegen.",
    "Look up measured genotypes and inspect their call quality.": "Gemessene Genotypen nachschlagen und ihre Messqualität prüfen.",
    "Explore evidence by topic.": "Belege nach Themen erkunden.",
    "Inspect the installed source records and the basis for each match.": "Die installierten Quelleneinträge und die Grundlage jedes Treffers ansehen.",
    "Review additions and changes since the previous reference release.": "Neues und Änderungen seit der letzten Referenzversion.",
    "Check local hardware, model activity, storage, and isolation.": "Lokale Hardware, KI-Modell, Speicher und Abschottung prüfen.",

    // Topics
    "Metabolism": "Stoffwechsel", "Nutrition": "Ernährung", "Sleep": "Schlaf", "Physical traits": "Körperliche Merkmale",
    "Medication research": "Medikamente", "Genetic health": "Genetische Gesundheit", "Population genetics": "Herkunft",
    "★ All trusted": "★ Alles Verlässliche", "Insight topics": "Themen",
    "DNA changes studied for how the body processes substances, including caffeine and sugars.": "DNA-Veränderungen, die damit zusammenhängen, wie der Körper Stoffe wie Koffein und Zucker verarbeitet.",
    "DNA changes studied for how the body uses nutrients, including milk sugars and vitamins.": "DNA-Veränderungen, die damit zusammenhängen, wie der Körper Nährstoffe wie Milchzucker und Vitamine nutzt.",
    "DNA changes studied in connection with sleep and the body clock.": "DNA-Veränderungen, die im Zusammenhang mit Schlaf und innerer Uhr untersucht wurden.",
    "DNA changes studied for physical traits such as hair, eye color, and pigmentation.": "DNA-Veränderungen, die für körperliche Merkmale wie Haare, Augenfarbe und Pigmentierung untersucht wurden.",
    "Research on how DNA changes can affect a response to medication. Ask your prescriber before changing medication.": "Forschung dazu, wie DNA-Veränderungen die Wirkung von Medikamenten beeinflussen können. Sprich mit deiner Ärztin oder deinem Arzt, bevor du Medikamente änderst.",
    "DNA changes with public classifications for health conditions and disease risk.": "DNA-Veränderungen mit öffentlicher Einstufung zu Erkrankungen und Krankheitsrisiken.",
    "Where your DNA comes from: an ancestry estimate compared with reference groups from around the world, and your father's line.": "Woher deine DNA stammt: eine Herkunftsschätzung im Vergleich mit Referenzgruppen aus aller Welt und deine väterliche Linie.",
    "GALT helps your body process galactose, a sugar that is part of the sugar in milk.": "GALT hilft deinem Körper, Galaktose zu verarbeiten, einen Bestandteil des Milchzuckers.",
    "G6PD helps protect red blood cells from damage.": "G6PD hilft, rote Blutkörperchen vor Schäden zu schützen.",
    "CFTR helps control the movement of salt and water in cells.": "CFTR hilft, den Salz- und Wasserhaushalt der Zellen zu steuern.",

    // Progress messages
    "Retrieving local evidence…": "Lokale Belege werden geladen…", "Loading local data…": "Lokale Daten werden geladen…",
    "Refreshing system status…": "Systemstatus wird aktualisiert…", "Filtering local results…": "Lokale Ergebnisse werden gefiltert…",
    "Validating and importing the local file…": "Die lokale Datei wird geprüft und importiert…", "Loading synthetic data…": "Erfundene Daten werden geladen…",
    "Deleting local data…": "Lokale Daten werden gelöscht…", "Retrieving and verifying local evidence…": "Lokale Belege werden geladen und geprüft…",
    "Searching measured genotypes…": "Gemessene Genotypen werden durchsucht…", "Loading calls…": "Messwerte werden geladen…",
    "Searching reference records…": "Referenzeinträge werden durchsucht…", "Connecting to the local workspace…": "Verbindung zum lokalen Arbeitsbereich…",
    "Comparing measured calls locally…": "Messwerte werden lokal verglichen…", "Matching study results locally…": "Studienergebnisse werden lokal abgeglichen…",
    "Collecting trusted results from every topic…": "Verlässliche Ergebnisse aus allen Themen werden gesammelt…",
    "Collecting trusted results: {t}…": "Verlässliche Ergebnisse werden gesammelt: {1}…",

    // Overview
    "Markers in file": "Marker in der Datei", "Usable calls": "Verwertbare Messwerte", "Genome build": "Genomversion", "Strand": "Strang", "ClinVar match set": "ClinVar-Abgleich",
    "{n} unique marker IDs": "{1} verschiedene Marker-IDs", "No file imported": "Keine Datei importiert", "{n} of rows": "{1} der Zeilen",
    "Pending": "Ausstehend", "Unknown": "Unbekannt", "unknown": "unbekannt", "None": "Keine", "Forward": "Vorwärts", "Reverse": "Rückwärts", "forward": "vorwärts", "reverse": "rückwärts",
    "From file header": "Aus dem Dateikopf", "Selected at import": "Beim Import ausgewählt", "Header conflict": "Widerspruch im Dateikopf", "Not detected": "Nicht erkannt",
    "header": "Dateikopf", "user-declared": "beim Import ausgewählt", "conflict": "Widerspruch",
    "{n} of {n} installed modules apply": "{1} von {2} installierten Modulen passen", "{n} modules installed": "{1} Module installiert",
    "Call quality": "Messqualität", "How every row in your file was classified at import.": "So wurde jede Zeile deiner Datei beim Import eingestuft.",
    "Data checks": "Datenprüfung", "What the numbers on this page can and cannot support.": "Was die Zahlen auf dieser Seite aussagen können und was nicht.",
    "Usable": "Verwertbar", "No call": "Kein Messwert", "Insertion / deletion": "Einfügung / Löschung", "Uncertain copy number": "Unklare Kopienzahl",
    "Unexpected single letter": "Unerwarteter Einzelbuchstabe", "Conflicting rows": "Widersprüchliche Zeilen", "Partial call": "Unvollständiger Messwert",
    "Unreadable call": "Unlesbarer Messwert", "Malformed row": "Fehlerhafte Zeile", "Conflicting columns": "Widersprüchliche Spalten",
    "Two clear letters (or one on a single-copy chromosome). Used for matching.": "Zwei klare Buchstaben (oder einer auf einem Chromosom mit nur einer Kopie). Wird für den Abgleich verwendet.",
    "The chip gave no reading here.": "Der Chip lieferte hier keinen Messwert.",
    "Reported as I/D. The app does not interpret these.": "Als I/D angegeben. Die App wertet diese nicht aus.",
    "Two letters on Y, MT or XY. Copy number cannot be confirmed, so these are held back.": "Zwei Buchstaben auf Y, MT oder XY. Die Kopienzahl lässt sich nicht bestätigen, deshalb werden sie zurückgehalten.",
    "{n} rows": "{1} Zeilen", "{n} · {n}": "{1} · {2}", "No data": "Keine Daten",
    "Import a file to see its call quality.": "Importiere eine Datei, um ihre Messqualität zu sehen.",
    "Genome build declared in file": "Genomversion in der Datei angegeben",
    "The header names {w}. Positions are compared against {w} references only.": "Der Dateikopf nennt {1}. Positionen werden nur mit {2}-Referenzen verglichen.",
    "Genome build not from file header": "Genomversion nicht aus dem Dateikopf", "Build {w} came from: {t}.": "Herkunft der Version {1}: {2}.",
    "Strand declared in file": "Strang in der Datei angegeben", "Calls are read on the {w} strand.": "Die Messwerte werden vom Strang „{1}“ gelesen.",
    "Strand not recognised": "Strang nicht erkannt",
    "The importer did not read a strand from the header. A/T and C/G markers cannot be oriented and are skipped during matching, and no match can reach the highest-priority tier.": "Beim Import wurde im Dateikopf kein Strang gefunden. A/T- und C/G-Marker lassen sich nicht ausrichten und werden beim Abgleich übersprungen. Kein Treffer kann die höchste Prioritätsstufe erreichen.",
    "X calls look single-copy": "X-Messwerte sehen nach einer Kopie aus",
    "Only {n} of X calls are mixed, against {n} on other chromosomes.": "Nur {1} der X-Messwerte sind gemischt, gegenüber {2} auf anderen Chromosomen.",
    "The file writes them as two letters, and they are counted as usable two-copy calls.": "Die Datei schreibt sie mit zwei Buchstaben, und sie zählen als verwertbare Messwerte mit zwei Kopien.",
    "Treat X-linked results as one copy.": "Behandle Ergebnisse auf dem X-Chromosom als eine Kopie.",
    "X calls look two-copy": "X-Messwerte sehen nach zwei Kopien aus", "{n} of X calls are mixed (other chromosomes: {n}).": "{1} der X-Messwerte sind gemischt (andere Chromosomen: {2}).",
    "Y chromosome measured but not used": "Y-Chromosom gemessen, aber nicht verwendet",
    "{n} Y rows are in the file.": "Die Datei enthält {1} Y-Zeilen.",
    "None are used for matching because their copy number cannot be confirmed.": "Keine wird für den Abgleich verwendet, weil sich ihre Kopienzahl nicht bestätigen lässt.",
    "{n} installed module not used": "{1} installiertes Modul nicht verwendet", "{n} installed modules not used": "{1} installierte Module nicht verwendet",
    "{t} is for a different build. Without dbSNP installed, no cross-build mapping happens.": "{1} gehört zu einer anderen Genomversion. Ohne dbSNP werden Versionen nicht ineinander umgerechnet.",
    "Original file retained": "Originaldatei aufbewahrt",
    "SHA-256 {w} is stored with the original upload and can be re-checked from any result card.": "SHA-256 {1} ist zusammen mit der Originaldatei gespeichert und lässt sich auf jeder Ergebniskarte erneut prüfen.",
    "Duplicate rows": "Doppelte Zeilen", "{n} duplicate rows were merged.": "{1} doppelte Zeilen wurden zusammengeführt.",
    "{n} to review": "{1} zu prüfen", "All clear": "Alles in Ordnung", "Import a file to run the checks.": "Importiere eine Datei, um die Prüfungen zu starten.",
    "Chromosome coverage": "Abdeckung der Chromosomen", "Held back": "Zurückgehalten",
    "Rows per chromosome in your file. Held-back rows are missing, indel or uncertain-copy calls.": "Zeilen pro Chromosom in deiner Datei. Zurückgehalten werden fehlende Messwerte, Einfügungen/Löschungen und Werte mit unklarer Kopienzahl.",
    "Import a file to see coverage.": "Importiere eine Datei, um die Abdeckung zu sehen.",
    "Chromosome {w}: {n} rows, {n} usable, {n} held back": "Chromosom {1}: {2} Zeilen, {3} verwertbar, {4} zurückgehalten",
    "Import quality report": "Bericht zur Importqualität", "Assembly source": "Quelle der Genomversion", "Strand source": "Quelle des Strangs",
    "rows": "Zeilen", "malformed": "fehlerhaft", "duplicates": "Duplikate", "conflicting build metadata": "widersprüchliche Genomversion", "conflicting strand metadata": "widersprüchlicher Strang",
    "Reference releases": "Referenzversionen", "Public datasets installed in the local snapshot.": "Öffentliche Datensätze im lokalen Datenbestand.",
    "No reference snapshot installed.": "Keine Referenzdaten installiert.", "Used for your file": "Für deine Datei verwendet", "Not used: different build": "Nicht verwendet: andere Genomversion",
    "Version": "Version", "License": "Lizenz", "Purpose": "Zweck", "Official source": "Offizielle Quelle",
    "Germline ClinVar classification, review status, and conflicts for supported human SNPs.": "ClinVar-Einstufung erblicher Varianten, Prüfstatus und Widersprüche für unterstützte menschliche SNPs.",
    "Genotype file": "DNA-Datei", "Choose a consumer SNP export.": "Wähle eine exportierte DNA-Datei.",
    "Load invented markers and evidence to try the workflow.": "Lade erfundene Marker und Belege, um den Ablauf auszuprobieren.",
    "CSV, TSV, TXT or ZIP. The vault retains the original upload and its SHA-256 digest.": "CSV, TSV, TXT oder ZIP. Der Tresor bewahrt die Originaldatei und ihre SHA-256-Prüfsumme auf.",
    "DNA file": "DNA-Datei", "Assembly, if independently known": "Genomversion, falls bekannt", "Strand, if independently known": "Strang, falls bekannt", "From header": "Aus dem Dateikopf",
    "Import DNA": "DNA importieren", "Load synthetic sample": "Erfundene Beispieldaten laden", "Delete local DNA and history": "Lokale DNA und Verlauf löschen",
    "Replace the current DNA dataset and clear its conversation history?": "Den aktuellen DNA-Datensatz ersetzen und den Gesprächsverlauf löschen?",
    "Permanently delete the imported dataset and conversation history from this vault?": "Den importierten Datensatz und den Gesprächsverlauf endgültig aus diesem Tresor löschen?",

    // Ask
    "Question": "Frage", "What has been studied about caffeine metabolism?": "Was ist über den Koffeinstoffwechsel bekannt?", "Reply language": "Antwortsprache",
    "Suggested questions": "Vorschläge", "Recent questions": "Letzte Fragen",
    "This answer was saved before the current evidence checks. Ask the question again to update it.": "Diese Antwort wurde vor den aktuellen Belegprüfungen gespeichert. Stelle die Frage erneut, um sie zu aktualisieren.",
    "Synthetic data and invented evidence.": "Erfundene Daten und erfundene Belege.", "Valid markers": "Gültige Marker", "Unique loci": "Verschiedene Positionen", "Assembly": "Genomversion",
    "The installed evidence and measured markers are insufficient to answer this question.": "Die installierten Daten und gemessenen Marker reichen für diese Frage nicht aus.",
    "Ask about a gene, a variant ID, or a topic such as sleep to narrow the reference search.": "Nenne ein Gen, eine Varianten-ID oder ein Thema wie Schlaf, um die Suche einzugrenzen.",
    "The local reference search reached its time limit. Try a specific gene or variant ID.": "Die lokale Suche hat ihr Zeitlimit erreicht. Gib ein bestimmtes Gen oder eine Varianten-ID ein.",
    "Here is the evidence available in the installed reference snapshot.": "Diese Belege stammen aus den installierten Referenzdaten.",
    "These reference records match markers reported in your consumer DNA file.": "Diese Einträge stimmen mit gemessenen Markern in deiner Datei überein.",
    "This file measures selected markers. An absent marker leaves the corresponding genotype unknown.": "Die Datei erfasst ausgewählte Marker. Bei einem fehlenden Marker bleibt der Genotyp unbekannt.",
    "The available evidence cannot establish a full pharmacogenetic diplotype or metabolizer status.": "Die Daten reichen nicht aus, um einen vollständigen Diplotyp oder den Metabolisierungsstatus zu bestimmen.",
    "Confirm any potentially significant consumer finding with a qualified genetics professional.": "Lass potenziell bedeutsame Befunde durch qualifiziertes genetisches Fachpersonal bestätigen.",
    "Your file reports the {w} allele at {w}.": "Deine Datei meldet das Allel {1} bei {2}.", "A clinical test can confirm the call.": "Ein klinischer Test kann den Messwert bestätigen.",
    "Your file does not report the {w} allele at {w}.": "Deine Datei meldet das Allel {1} bei {2} nicht.", "This describes only that call.": "Das gilt nur für diesen Messwert.",

    // Variants and evidence search
    "Measured genotypes": "Gemessene Genotypen", "Chromosome": "Chromosom", "Genotype": "Genotyp", "Call status": "Messstatus", "All": "Alle", "Valid": "Gültig", "Missing": "Fehlend",
    "Conflicting": "Widersprüchlich", "Indel": "Indel", "1–22, X, Y, MT": "1–22, X, Y, MT", "Filter calls": "Filtern", "Previous": "Zurück", "Next": "Weiter",
    "No measured calls matched.": "Keine passenden Messwerte gefunden.", "Marker": "Marker", "Position": "Position",
    "valid": "gültig", "missing": "fehlend", "indel": "Indel", "partial": "unvollständig", "uncertain ploidy": "unklare Kopienzahl", "unexpected ploidy": "unerwartete Kopienzahl",
    "ambiguous call": "unlesbarer Messwert", "conflicting columns": "widersprüchliche Spalten",
    "Reference records": "Referenzeinträge", "Gene": "Gen", "Condition or trait": "Erkrankung oder Merkmal", "Classification": "Einstufung", "Source": "Quelle", "All sources": "Alle Quellen",
    "Find evidence": "Belege suchen", "No records matched the current filters.": "Keine Einträge passen zu den Filtern.",
    "Changed evidence": "Geänderte Belege", "Compare the current reference snapshot with the previous release for matched markers.": "Vergleicht die aktuellen Referenzdaten mit der vorherigen Version, für deine passenden Marker.",
    "No verified changes were found.": "Keine bestätigten Änderungen gefunden.", "Install two reference snapshots to compare releases.": "Für einen Vergleich müssen zwei Referenzversionen installiert sein.",

    // System
    "Resources and local inference": "Ressourcen und lokale KI", "Worker network": "Netzwerk der Analyse", "CPU threads visible": "Sichtbare CPU-Threads", "Host RAM": "Arbeitsspeicher",
    "Available RAM": "Freier Arbeitsspeicher", "Vault usage": "Belegt im Tresor", "Vault free space": "Frei im Tresor", "Reference snapshots": "Referenzdaten", "Selected model": "Gewähltes Modell",
    "Deterministic mode": "Ohne KI-Modell", "Loaded models": "Geladene Modelle", "Installed local models": "Installierte lokale Modelle", "None visible": "Keine sichtbar",
    "Inference speed": "KI-Geschwindigkeit", "{n} tokens/s": "{1} Tokens/s", "Awaiting inference": "Noch keine Anfrage", "Last prompt context": "Letzter Anfragekontext", "{n} of {n} tokens": "{1} von {2} Tokens",
    "Offline ClamAV": "Offline-Virenscan (ClamAV)", "Enabled": "Aktiv", "Disabled": "Aus", "Compute capability": "Rechenfähigkeit", "Driver": "Treiber", "Utilization": "Auslastung", "Unavailable": "Nicht verfügbar",
    "NVIDIA metrics are unavailable on the gateway host.": "NVIDIA-Messwerte sind auf diesem Rechner nicht verfügbar.",
    "loopback-only worker": "nur lokal, ohne Internet", "fixture": "Demo",
    "disabled": "aus", "isolated": "abgeschottet", "none": "keines",

    // Insight filters and lists
    "Show": "Anzeigen", "My detected variants": "Meine gefundenen Varianten", "Trustworthy results only": "Nur verlässliche Ergebnisse", "Higher-reviewed matches": "Besser geprüfte Treffer",
    "Public records (mostly not in your DNA)": "Öffentliche Einträge (meist nicht in deiner DNA)",
    "What do the codes mean?": "Was bedeuten die Codes?",
    "A gene name such as RET identifies a stretch of DNA that makes one protein.": "Ein Genname wie RET steht für einen DNA-Abschnitt, der ein Protein herstellt.",
    "An rs number identifies one spot in DNA, and letters such as C and T are the DNA letters at that spot.": "Eine rs-Nummer steht für eine bestimmte Stelle in der DNA, und Buchstaben wie C und T sind die DNA-Buchstaben an dieser Stelle.",
    "Each card rates trust three ways: whether the consumer chip read the letter correctly (based on how rare the variant is), how well checked its meaning is (Very weak, Weak, Solid, Strong, Very strong), and how many labs agree.": "Jede Karte bewertet die Verlässlichkeit auf drei Arten: ob der Chip den Buchstaben richtig gelesen hat (je nachdem, wie selten die Variante ist), wie gut ihre Bedeutung geprüft ist (sehr schwach, schwach, solide, stark, sehr stark) und wie viele Labore übereinstimmen.",
    "The first badge sums it up: ✓ Trustworthy, Indication only, Needs a lab test or Not trustworthy.": "Das erste Etikett fasst es zusammen: ✓ Verlässlich, Nur ein Hinweis, Labortest nötig oder Nicht verlässlich.",
    "These are public ClinVar records for this topic, listed whether or not they are in your DNA. Most are not.": "Das sind öffentliche ClinVar-Einträge zu diesem Thema, unabhängig davon, ob sie in deiner DNA vorkommen. Die meisten tun es nicht.",
    "Cards marked \"Not in your DNA\" describe the record only.": "Karten mit dem Hinweis „Nicht in deiner DNA“ beschreiben nur den Eintrag.",
    "To see only what your file contains, choose \"My detected variants\".": "Um nur zu sehen, was deine Datei enthält, wähle „Meine gefundenen Varianten“.",
    "No records for this topic in the installed references.": "Keine Einträge zu diesem Thema in den installierten Referenzdaten.",
    "Import your DNA file from Overview to compare your calls with ClinVar.": "Importiere deine DNA-Datei in der Übersicht, um deine Messwerte mit ClinVar zu vergleichen.",
    "Import your own DNA file to see matches.": "Importiere deine eigene DNA-Datei, um Treffer zu sehen.",
    "The app needs the genome version used by your DNA file. Check the file’s source information before choosing one.": "Die App braucht die Genomversion deiner DNA-Datei. Prüfe die Herkunftsangaben der Datei, bevor du eine auswählst.",
    "ClinVar must be installed for your file’s genome version.": "ClinVar muss für die Genomversion deiner Datei installiert sein.", "The comparison is unavailable.": "Der Vergleich ist nicht verfügbar.",
    "Checked {n} usable readings in your imported file against ClinVar.": "{1} verwertbare Messwerte deiner Datei wurden mit ClinVar verglichen.",
    "Trusted only: the variant is common enough (1% or more) for the chip reading to be reliable, sits outside the X and Y chromosomes, has at least 2 ClinVar review stars, and isn't classified purely as benign.": "Nur Verlässliches: Die Variante ist häufig genug (1 % oder mehr), damit die Chip-Messung zuverlässig ist, liegt nicht auf dem X- oder Y-Chromosom, hat mindestens 2 ClinVar-Prüfsterne und ist nicht rein als harmlos eingestuft.",
    "Confirm anything you act on with a clinical test.": "Lass alles, wonach du handeln willst, durch einen klinischen Test bestätigen.",
    "No matches met the higher-review criteria for this topic.": "Kein Treffer zu diesem Thema erfüllt die strengeren Prüfkriterien.",
    "Nothing in this topic is both reliably read and well reviewed, apart from variants classified as benign.": "Nichts in diesem Thema ist zuverlässig gemessen und gut geprüft, abgesehen von harmlosen Varianten.",
    "No detected matches for this topic in your file and the installed references.": "Keine Treffer zu diesem Thema in deiner Datei und den installierten Referenzdaten.",
    "Some DNA changes may be missing from the test or reference database.": "Manche DNA-Veränderungen können im Test oder in der Referenzdatenbank fehlen.",
    "{t} ({n})": "{1} ({2})",
    "Milk digestion (lactase)": "Milchverdauung (Laktase)", "Pathogenic or likely pathogenic in ClinVar": "In ClinVar als krankheitsverursachend oder wahrscheinlich krankheitsverursachend eingestuft",
    "Reported links to health risk": "Gemeldete Zusammenhänge mit Gesundheitsrisiken", "Medicine response": "Medikamentenwirkung", "Evidence disagrees": "Widersprüchliche Belege",
    "Research associations": "Statistische Zusammenhänge aus der Forschung", "Other reported classifications": "Andere Einstufungen",
    "Showing records {n}–{n} of {n}.": "Einträge {1}–{2} von {3}.",
    "Every topic in one place, showing only results you can rely on: the chip reading is reliable (the variant is in 1% of people or more and isn't on X or Y) and the evidence for what it does is Solid or better (every card here is marked ✓ Trustworthy).": "Alle Themen auf einen Blick, nur mit Ergebnissen, auf die du dich verlassen kannst: Die Chip-Messung ist zuverlässig (die Variante kommt bei mindestens 1 % der Menschen vor und liegt nicht auf X oder Y), und die Belege für ihre Wirkung sind solide oder besser (jede Karte hier trägt ✓ Verlässlich).",
    "A variant listed under more than one topic appears in each.": "Eine Variante, die zu mehreren Themen gehört, erscheint in jedem davon.",
    "Also show reliable harmless results (classified benign). These confirm that a spot in a known gene is fine.": "Auch verlässliche harmlose Ergebnisse zeigen (als gutartig eingestuft). Sie bestätigen, dass eine Stelle in einem bekannten Gen in Ordnung ist.",
    "Hide medicine responses. Leaves out the Medication research topic and every \"Medicine response\" card, so only health, traits and lifestyle results remain.": "Medikamentenwirkungen ausblenden. Lässt das Thema Medikamente und alle Karten „Medikamentenwirkung“ weg, sodass nur Ergebnisse zu Gesundheit, Merkmalen und Lebensstil bleiben.",
    "Import your DNA file and install ClinVar to see trusted results.": "Importiere deine DNA-Datei und installiere ClinVar, um verlässliche Ergebnisse zu sehen.",
    "No trusted results in this topic.": "Keine verlässlichen Ergebnisse in diesem Thema.", "Worth knowing ({n})": "Gut zu wissen ({1})", "Reliable and harmless ({n})": "Verlässlich und harmlos ({1})",

    // Result card
    "Disease-causing": "Krankheitsverursachend", "Risk factor": "Risikofaktor", "Milk digestion": "Milchverdauung", "Association": "Zusammenhang", "Labs disagree": "Labore uneinig", "Other": "Sonstiges", "Harmless": "Harmlos", "Variant": "Variante",
    "Reported in your file": "In deiner Datei gefunden", "Allele absent in your call": "Allel nicht in deinem Messwert", "Spot absent from your file": "Stelle fehlt in deiner Datei", "Match unavailable": "Abgleich nicht möglich",
    "You don't carry it": "Du trägst sie nicht", "Your chip tested this spot and you have the usual letters, not this variant.": "Dein Chip hat diese Stelle getestet, und du hast die üblichen Buchstaben, nicht diese Variante.",
    "Not tested in your DNA": "In deiner DNA nicht getestet", "Your chip never tested this spot, so your file says nothing about it either way.": "Dein Chip hat diese Stelle nie getestet, deine Datei sagt also nichts darüber aus.",
    "No usable reading": "Kein verwertbarer Messwert", "Your file has no reading the app can use at this spot.": "Deine Datei hat an dieser Stelle keinen Messwert, den die App verwenden kann.",
    "Not in your DNA results.": "Nicht in deinen DNA-Ergebnissen.", "This card describes a public record only.": "Diese Karte beschreibt nur einen öffentlichen Eintrag.",
    "⚠ Likely chip error": "⚠ Wahrscheinlich Chip-Fehler", "Reading high": "Messung: hoch", "Reading moderate": "Messung: mittel", "Reading low": "Messung: niedrig",
    "Evidence very weak": "Belege: sehr schwach", "Evidence weak": "Belege: schwach", "Evidence solid": "Belege: solide", "Evidence strong": "Belege: stark", "Evidence very strong": "Belege: sehr stark",
    "Evidence well established": "Belege: gut gesichert", "Evidence moderate": "Belege: mittel",
    "Common": "Häufig", "Uncommon": "Weniger häufig", "Rare": "Selten", "Very rare": "Sehr selten", "common": "häufig", "uncommon": "weniger häufig", "rare": "selten", "very rare": "sehr selten",
    "{t} · {n} of people carry it": "{1} · {2} der Menschen tragen sie", "{t} · 1 in {n} people carry it": "{1} · 1 von {2} Menschen trägt sie", "Rarity unknown": "Häufigkeit unbekannt",
    "Share of people who carry this DNA letter (at least one copy), from the {} population study.": "Anteil der Menschen, die diesen DNA-Buchstaben tragen (mindestens eine Kopie), laut der Bevölkerungsstudie {1}.",
    "Carrying it is not the same as having the condition.": "Sie zu tragen heißt nicht, die Erkrankung zu haben.",
    "ClinVar lists no population frequency for this variant.": "ClinVar nennt für diese Variante keine Häufigkeit in der Bevölkerung.",
    "What it is": "Was es ist", "The change": "Die Veränderung", "Linked conditions": "Verknüpfte Erkrankungen", "No specific condition listed": "Keine bestimmte Erkrankung angegeben", "ClinVar says": "ClinVar sagt",
    "Sits inside the neighbouring MCM6 gene, in a stretch that works as the on/off switch for the LCT gene, which makes lactase (the enzyme that digests milk sugar).": "Liegt im benachbarten Gen MCM6, in einem Abschnitt, der als Ein/Aus-Schalter für das Gen LCT wirkt. LCT stellt Laktase her, das Enzym, das Milchzucker verdaut.",
    "Changes one building block (amino acid) of the protein.": "Verändert einen Baustein (eine Aminosäure) des Proteins.", "The effect ranges from none to serious, depending on where it falls.": "Die Wirkung reicht von keiner bis schwerwiegend, je nachdem, wo sie liegt.",
    "Creates an early stop signal, so the protein is usually cut short and often stops working.": "Erzeugt ein vorzeitiges Stoppsignal. Das Protein wird dadurch meist zu kurz und funktioniert oft nicht mehr.",
    "Removes the protein's stop signal, so the protein comes out longer than normal.": "Entfernt das Stoppsignal des Proteins, das dadurch länger wird als normal.",
    "Damages the signal where the protein starts, which can stop it being made.": "Beschädigt das Startsignal des Proteins, sodass es eventuell nicht mehr hergestellt wird.",
    "Shifts how the gene is read, which usually breaks the protein.": "Verschiebt das Leseraster des Gens, was das Protein meist zerstört.",
    "Swaps a DNA letter without changing the protein.": "Tauscht einen DNA-Buchstaben aus, ohne das Protein zu verändern.", "Usually harmless.": "Meist harmlos.",
    "Sits inside the gene but outside the part that codes for the protein.": "Liegt im Gen, aber außerhalb des Teils, der das Protein beschreibt.", "Usually a small or no effect.": "Meist keine oder nur eine geringe Wirkung.",
    "Sits where the gene's message is cut and re-joined, and can disrupt the protein.": "Liegt dort, wo die Botschaft des Gens geschnitten und neu zusammengefügt wird, und kann das Protein stören.",
    "Sits near where the gene's message is cut and re-joined.": "Liegt nahe der Stelle, an der die Botschaft des Gens geschnitten und neu zusammengefügt wird.", "It may or may not disrupt the protein.": "Kann das Protein stören, muss es aber nicht.",
    "Sits in a control region after the protein-coding part.": "Liegt in einem Steuerbereich hinter dem proteinkodierenden Teil.", "Sits in a control region before the protein-coding part.": "Liegt in einem Steuerbereich vor dem proteinkodierenden Teil.",
    "It can change how much protein is made, not the protein itself.": "Kann beeinflussen, wie viel Protein hergestellt wird, aber nicht das Protein selbst.",
    "Sits in a part of the gene's RNA that does not make protein.": "Liegt in einem Teil der RNA des Gens, der kein Protein herstellt.",
    "Sits just before the gene, possibly in a region that switches it on or off.": "Liegt direkt vor dem Gen, möglicherweise in einem Bereich, der es ein- oder ausschaltet.", "Sits just after the gene.": "Liegt direkt hinter dem Gen.",
    "ClinVar lists no change to the DNA sequence for this record.": "ClinVar nennt für diesen Eintrag keine Veränderung der DNA-Sequenz.",
    "Your result": "Dein Ergebnis", "Your file shows": "Deine Datei zeigt", "How common": "Wie häufig",
    "Two copies of the variant letter {w} ({w}), one from each parent.": "Zwei Kopien des Variantenbuchstabens {1} ({2}), je eine von jedem Elternteil.",
    "One copy of the variant letter {w} ({w}).": "Eine Kopie des Variantenbuchstabens {1} ({2}).", "Your other copy has the usual letter.": "Deine andere Kopie hat den üblichen Buchstaben.",
    "Your consumer DNA file reports the letter {w} here.": "Deine DNA-Datei meldet hier den Buchstaben {1}.", "A clinical test can confirm the reading.": "Ein klinischer Test kann den Messwert bestätigen.",
    "Your file measured this spot and did not show the letter described in this record.": "Deine Datei hat diese Stelle gemessen und zeigt den hier beschriebenen Buchstaben nicht.",
    "Your DNA file has no reading at this spot.": "Deine DNA-Datei hat an dieser Stelle keinen Messwert.", "The app could not confirm a match in your DNA file.": "Die App konnte in deiner DNA-Datei keinen Treffer bestätigen.",
    "No copy of the \"milk-tolerant\" letter {w} ({w}).": "Keine Kopie des „milchtoleranten“ Buchstabens {1} ({2}).",
    "People with this result usually make less lactase after childhood, so lactose intolerance as an adult is likely.": "Menschen mit diesem Ergebnis bilden nach der Kindheit meist weniger Laktase, eine Laktoseintoleranz im Erwachsenenalter ist also wahrscheinlich.",
    "One copy of the \"milk-tolerant\" letter {w} ({w}).": "Eine Kopie des „milchtoleranten“ Buchstabens {1} ({2}).", "One copy is usually enough to keep digesting milk as an adult.": "Eine Kopie reicht meist aus, um auch als Erwachsener Milch zu verdauen.",
    "Two copies of the \"milk-tolerant\" letter {w} ({w}).": "Zwei Kopien des „milchtoleranten“ Buchstabens {1} ({2}).", "You most likely keep digesting milk as an adult.": "Du verdaust Milch sehr wahrscheinlich auch als Erwachsener.",
    "A mixed reading ({w}): one variant letter {w} and one usual letter.": "Ein gemischter Messwert ({1}): ein Variantenbuchstabe {2} und ein üblicher Buchstabe.",
    "Automatic check: this can't be right.": "Automatische Prüfung: Das kann nicht stimmen.",
    "Your X chromosome reads as one copy, and one copy can hold only one letter, not a mix ({w}).": "Dein X-Chromosom liegt laut Messung nur einmal vor, und eine Kopie kann nur einen Buchstaben haben, keine Mischung ({1}).",
    "The chip most likely misread this spot, so treat this variant as not found.": "Der Chip hat diese Stelle sehr wahrscheinlich falsch gelesen. Betrachte diese Variante als nicht gefunden.",
    "This is on the X chromosome.": "Diese Stelle liegt auf dem X-Chromosom.", "A mixed reading ({w}) only makes sense with two X copies.": "Ein gemischter Messwert ({1}) ergibt nur mit zwei X-Kopien Sinn.",
    "If your other X calls look single-copy (see Overview → Data checks), this reading is more likely a chip error.": "Wenn deine anderen X-Messwerte nach einer Kopie aussehen (siehe Übersicht → Datenprüfung), ist dieser Messwert eher ein Chip-Fehler.",
    "If you have one X, the file's two letters stand for a single copy.": "Wenn du ein X hast, stehen die zwei Buchstaben in der Datei für eine einzige Kopie.",
    "No population frequency in ClinVar.": "Keine Häufigkeit in ClinVar.", "Usually this means the variant is rare.": "Das bedeutet meist, dass die Variante selten ist.",
    "{n} of DNA copies in the {} population study have this letter ({t}).": "{1} der DNA-Kopien in der Bevölkerungsstudie {2} haben diesen Buchstaben ({3}).",
    "About {n} of people carry at least one copy.": "Etwa {1} der Menschen tragen mindestens eine Kopie.",
    "About {n} of people carry at least one copy, and about {n} have two copies, like you.": "Etwa {1} der Menschen tragen mindestens eine Kopie, und etwa {2} haben wie du zwei Kopien.",
    "About {n} of people carry at least one copy, and about {n} have one copy, like you.": "Etwa {1} der Menschen tragen mindestens eine Kopie, und etwa {2} haben wie du eine Kopie.",
    "So this is the usual version of this spot, not a rare change.": "Das ist also die übliche Version dieser Stelle, keine seltene Veränderung.",
    "This counts who carries the DNA letter.": "Gezählt wird, wer den DNA-Buchstaben trägt.",
    "For a disease-causing variant this rare, the key question is whether the chip read it correctly: see \"How much to trust it\" below.": "Bei einer so seltenen krankheitsverursachenden Variante ist die entscheidende Frage, ob der Chip richtig gelesen hat: siehe unten „Wie verlässlich ist das?“.",
    "This counts who carries the DNA letter, not who has the condition: carrying it usually just shifts the odds a little, or does nothing at all.": "Gezählt wird, wer den DNA-Buchstaben trägt, nicht, wer die Erkrankung hat: Ihn zu tragen verschiebt die Wahrscheinlichkeit meist nur wenig oder gar nicht.",

    // Trust ratings
    "How solid the public record is": "Wie gut der öffentliche Eintrag belegt ist", "How much to trust it": "Wie verlässlich ist das?",
    "Is the reading right?": "Stimmt die Messung?", "How strong is the evidence?": "Wie stark sind die Belege?", "Do labs agree?": "Sind sich die Labore einig?",
    "High": "Hoch", "Moderate": "Mittel", "Low": "Niedrig", "Likely chip error": "Wahrscheinlich Chip-Fehler",
    "Very weak": "Sehr schwach", "Weak": "Schwach", "Solid": "Solide", "Strong": "Stark", "Very strong": "Sehr stark", "Well established": "Gut gesichert",
    "Overall: {t}.": "Insgesamt: {1}.", "✓ Trustworthy": "✓ Verlässlich", "Trustworthy": "Verlässlich", "Indication only": "Nur ein Hinweis", "Needs a lab test": "Labortest nötig", "Not trustworthy": "Nicht verlässlich",
    "Consumer DNA chips agree with lab sequencing more than 99% of the time for variants this common.": "Bei so häufigen Varianten stimmen DNA-Chips in mehr als 99 % der Fälle mit der Laborsequenzierung überein.",
    "Chip accuracy drops for rarer variants.": "Bei selteneren Varianten sinkt die Genauigkeit des Chips.", "A clinical test should confirm this before you rely on it.": "Ein klinischer Test sollte das bestätigen, bevor du dich darauf verlässt.",
    "For very rare variants, most consumer-chip calls are false.": "Bei sehr seltenen Varianten sind die meisten Chip-Messwerte falsch.",
    "In a large UK Biobank study (Weedon et al., BMJ 2021), only about 1 in 6 such calls was confirmed by sequencing.": "In einer großen Studie mit der UK Biobank (Weedon et al., BMJ 2021) wurde nur etwa 1 von 6 solchen Messwerten durch Sequenzierung bestätigt.",
    "This is on the X chromosome, where your file doesn't show copy number reliably.": "Die Stelle liegt auf dem X-Chromosom, für das deine Datei die Kopienzahl nicht zuverlässig zeigt.",
    "Automatic check: your X chromosome reads as one copy (only {n} of your X readings are mixed, against {n} on other chromosomes).": "Automatische Prüfung: Dein X-Chromosom liegt laut Messung nur einmal vor (nur {1} deiner X-Messwerte sind gemischt, gegenüber {2} auf anderen Chromosomen).",
    "With one copy, a mixed reading like this one can't be real, so the chip most likely misread this spot.": "Bei nur einer Kopie kann ein gemischter Messwert wie dieser nicht echt sein. Der Chip hat diese Stelle also sehr wahrscheinlich falsch gelesen.",
    "{t} (ClinVar {n} of 4 stars).": "{1} (ClinVar: {2} von 4 Sternen).", "Solid or better means several labs or experts checked what this variant does.": "Solide oder besser heißt: Mehrere Labore oder Fachleute haben geprüft, was diese Variante bewirkt.",
    "ClinVar has no formal review for this marker, but its link to adult milk digestion is one of the best-established findings in human genetics.": "ClinVar hat diesen Marker nicht formal geprüft, aber sein Zusammenhang mit der Milchverdauung bei Erwachsenen gehört zu den am besten gesicherten Erkenntnissen der Humangenetik.",
    "Professional practice guideline": "Leitlinie einer Fachgesellschaft", "Reviewed by an expert panel": "Von einem Expertengremium geprüft", "Several labs agree, each with stated criteria": "Mehrere Labore stimmen überein, jeweils mit angegebenen Kriterien",
    "One lab, with stated criteria": "Ein Labor, mit angegebenen Kriterien", "No stated criteria": "Keine Kriterien angegeben",
    "The chip read it correctly and its meaning is well checked.": "Der Chip hat richtig gelesen, und die Bedeutung ist gut geprüft.",
    "The chip read it correctly, but what it does is not well checked.": "Der Chip hat richtig gelesen, aber die Wirkung ist nicht gut geprüft.",
    "What it does is well checked, but the chip often misreads variants like this one.": "Die Wirkung ist gut geprüft, aber der Chip liest Varianten wie diese oft falsch.",
    "Both the chip reading and the meaning are uncertain.": "Sowohl die Chip-Messung als auch die Bedeutung sind unsicher.",
    "{n} of {n} labs say \"{t}\".": "{1} von {2} Laboren sagen „{3}“.", "Full split: {t}.": "Verteilung: {1}.",
    "All {n} submissions agree on the classification.": "Alle {1} Einreichungen stimmen in der Einstufung überein.",
    "One authoritative submission (such as a guideline or expert panel), with no disagreement.": "Eine maßgebliche Einreichung (etwa eine Leitlinie oder ein Expertengremium), ohne Widerspruch.",
    "1 lab": "1 Labor", "{n} submissions, without stated criteria from several labs.": "{1} Einreichungen, ohne angegebene Kriterien mehrerer Labore.",
    "Only one submission, so there's no second opinion.": "Nur eine Einreichung, also keine zweite Meinung.",

    // Meaning and guidance
    "What it means for you": "Was das für dich bedeutet", "Meaning": "Bedeutung", "What to do": "Was tun", "Look it up": "Nachschlagen",
    "{} on the ClinVar website (or search {w}).": "{1} auf der ClinVar-Website (oder suche nach {2}).",
    "This is a published reference entry.": "Das ist ein veröffentlichter Referenzeintrag.", "Its relevance depends on the evidence and the particular DNA change.": "Wie wichtig er ist, hängt von den Belegen und der konkreten DNA-Veränderung ab.",
    "This entry alone gives no reason to change your care.": "Dieser Eintrag allein ist kein Grund, etwas an deiner medizinischen Versorgung zu ändern.",
    "ClinVar reports that this change can contribute to a health condition.": "Laut ClinVar kann diese Veränderung zu einer Erkrankung beitragen.", "The exact condition and how it is inherited require a separate check.": "Die genaue Erkrankung und ihr Erbgang müssen gesondert geprüft werden.",
    "Worth discussing with a doctor or genetic counselor.": "Besprich das mit einer Ärztin, einem Arzt oder einer genetischen Beratung.", "Ask about independent clinical confirmation.": "Frag nach einer unabhängigen klinischen Bestätigung.",
    "Treat this as a preliminary reading.": "Betrachte das als vorläufigen Messwert.", "Ask a clinician to confirm it before using it for health decisions.": "Lass ihn ärztlich bestätigen, bevor du gesundheitliche Entscheidungen darauf stützt.",
    "ClinVar reports a link to a health condition.": "ClinVar meldet einen Zusammenhang mit einer Erkrankung.", "This record leaves your individual chance of developing it unknown.": "Wie wahrscheinlich du persönlich erkrankst, sagt dieser Eintrag nicht.",
    "ClinVar records that this variant can change how your body handles specific medicines, listed under Linked conditions.": "Laut ClinVar kann diese Variante verändern, wie dein Körper bestimmte Medikamente verarbeitet. Sie stehen unter „Verknüpfte Erkrankungen“.",
    "It matters only if you take or are prescribed one of them.": "Das ist nur wichtig, wenn du eines davon nimmst oder verschrieben bekommst.",
    "Mention it to your doctor or pharmacist before starting one of the listed medicines.": "Erwähne es in der Arztpraxis oder Apotheke, bevor du mit einem dieser Medikamente beginnst.", "Don't change current medication on your own.": "Ändere laufende Medikamente nicht auf eigene Faust.",
    "ClinVar submitters disagree about what this DNA change means.": "Die Einreichenden bei ClinVar sind sich nicht einig, was diese DNA-Veränderung bedeutet.",
    "Researchers reported a statistical link.": "Forschende haben einen statistischen Zusammenhang gemeldet.", "This entry leaves your personal risk unknown.": "Über dein persönliches Risiko sagt dieser Eintrag nichts.",
    "The ClinVar summary leaves the direction of risk for this allele unclear.": "Aus der ClinVar-Zusammenfassung geht nicht hervor, ob dieses Allel das Risiko erhöht oder senkt.",
    "ClinVar reports that this change is harmless or likely harmless for the condition reviewed.": "Laut ClinVar ist diese Veränderung für die geprüfte Erkrankung harmlos oder wahrscheinlich harmlos.",
    "There is too little evidence to know whether this change affects health.": "Es gibt zu wenige Belege, um zu wissen, ob diese Veränderung die Gesundheit beeinflusst.",
    "It is carried by about {n} of people, so on its own it says very little about your personal risk.": "Etwa {1} der Menschen tragen sie, für sich genommen sagt sie also sehr wenig über dein persönliches Risiko aus.",
    "If this reading were real, it would mean a change known to cause this condition.": "Wäre dieser Messwert echt, wäre es eine Veränderung, die diese Erkrankung bekanntermaßen verursacht.",
    "But the automatic check above shows the reading is almost certainly a chip error.": "Die automatische Prüfung oben zeigt aber, dass der Messwert mit ziemlicher Sicherheit ein Chip-Fehler ist.",
    "Some conditions need two copies (recessive) and others need only one (dominant).": "Manche Erkrankungen brauchen zwei Kopien (rezessiv), bei anderen reicht eine (dominant).", "ClinVar's summary doesn't say which applies here.": "Was hier zutrifft, steht nicht in der ClinVar-Zusammenfassung.",
    "Nothing urgent.": "Nichts Dringendes.", "If you want certainty, a standard blood or lab test for this gene settles it.": "Wenn du Gewissheit willst, klärt das ein üblicher Blut- oder Labortest für dieses Gen.",
    "If you want certainty, a standard blood or lab test for this gene settles it: ask your doctor for a G6PD enzyme test (\"dosaggio G6PD\").": "Wenn du Gewissheit willst, klärt das ein üblicher Blut- oder Labortest für dieses Gen: Frag in der Arztpraxis nach einem G6PD-Enzymtest (in Italien „dosaggio G6PD“).",
    "This spot next to the LCT gene, the gene for lactase (the enzyme that digests milk sugar), is the main reason some adults can digest milk and others can't.": "Diese Stelle neben dem Gen LCT, dem Gen für Laktase (das Enzym, das Milchzucker verdaut), ist der Hauptgrund, warum manche Erwachsene Milch verdauen können und andere nicht.",
    "In people of non-European ancestry, other nearby variants can also keep lactase working.": "Bei Menschen nichteuropäischer Abstammung können auch andere Varianten in der Nähe die Laktase aktiv halten.",
    "Nothing to do.": "Nichts zu tun.", "Not dangerous.": "Nicht gefährlich.", "If milk gives you bloating or stomach aches, lactose-free milk, yogurt and hard cheese are usually fine.": "Wenn du von Milch Blähungen oder Bauchschmerzen bekommst, sind laktosefreie Milch, Joghurt und Hartkäse meist kein Problem.",
    "A doctor can confirm lactose intolerance with a simple breath test.": "Eine Laktoseintoleranz lässt sich ärztlich mit einem einfachen Atemtest bestätigen.",

    // Web explanation
    "Explain with web search": "Mit Websuche erklären", "Search and explain": "Suchen und erklären", "Sources": "Quellen",
    "Searches MedlinePlus, NCBI Gene and Europe PMC, then the local AI explains what they say.": "Durchsucht MedlinePlus, NCBI Gene und Europe PMC, dann erklärt die lokale KI, was dort steht.",
    "Only {w} and {w} leave the server, never your DNA letters or your file.": "Nur {1} und {2} verlassen den Server, niemals deine DNA-Buchstaben oder deine Datei.",
    "Only {w} leave the server, never your DNA letters or your file.": "Nur {1} verlässt den Server, niemals deine DNA-Buchstaben oder deine Datei.",
    "Searching public sources and writing the explanation.": "Öffentliche Quellen werden durchsucht und die Erklärung wird geschrieben.", "This can take up to a minute…": "Das kann bis zu einer Minute dauern…",
    "AI summary of the sources below.": "KI-Zusammenfassung der Quellen unten.", "It can contain mistakes, so check the sources before relying on it.": "Sie kann Fehler enthalten. Prüfe die Quellen, bevor du dich darauf verlässt.",
    "The local AI is busy or didn't answer.": "Die lokale KI ist beschäftigt oder hat nicht geantwortet.", "Try again in a moment, or read the sources directly.": "Versuch es gleich noch einmal oder lies die Quellen direkt.",
    "The local AI isn't available.": "Die lokale KI ist nicht verfügbar.", "You can read the sources directly.": "Du kannst die Quellen direkt lesen.",
    "The public sources had nothing about this gene or variant.": "Die öffentlichen Quellen enthalten nichts zu diesem Gen oder dieser Variante.", "Couldn't reach: {}.": "Nicht erreichbar: {1}.", "The web search failed.": "Die Websuche ist fehlgeschlagen.",

    // Recheck and technical details
    "Recheck original file": "Originaldatei erneut prüfen", "Reading this marker from your original file locally…": "Dieser Marker wird lokal aus deiner Originaldatei gelesen…",
    "The original file passed its integrity check.": "Die Originaldatei ist unverändert.", "Re-reading this marker reproduced the imported call.": "Beim erneuten Lesen ergab dieser Marker denselben Messwert wie beim Import.",
    "Clinical confirmation is still a separate test.": "Eine klinische Bestätigung bleibt ein eigener Test.", "This marker was absent.": "Dieser Marker war nicht vorhanden.",
    "The original file has conflicting rows for this marker.": "Die Originaldatei enthält widersprüchliche Zeilen für diesen Marker.",
    "The original file and the stored call differ.": "Die Originaldatei und der gespeicherte Messwert unterscheiden sich.", "Review the import before relying on this result.": "Prüfe den Import, bevor du dich auf dieses Ergebnis verlässt.",
    "The stored file failed its integrity check.": "Die gespeicherte Datei wurde verändert oder beschädigt.", "Re-import a trusted copy before relying on any result.": "Importiere eine vertrauenswürdige Kopie neu, bevor du dich auf ein Ergebnis verlässt.",
    "The reference changed since this card was opened.": "Die Referenzdaten haben sich geändert, seit diese Karte geöffnet wurde.", "Refresh the dashboard and try again.": "Aktualisiere die Seite und versuch es noch einmal.",
    "This file check is unavailable.": "Diese Dateiprüfung ist nicht verfügbar.", "Original call: {w}.": "Ursprünglicher Messwert: {1}.", "Refresh this card to see the current import.": "Aktualisiere diese Karte, um den aktuellen Import zu sehen.", "The local file check failed.": "Die lokale Dateiprüfung ist fehlgeschlagen.",
    "Technical details and source fields": "Technische Details und Quellenfelder", "Source fields": "Quellenfelder", "Source record": "Quelleneintrag", "Database release": "Datenbankversion",
    "Conditions listed by the source": "Von der Quelle genannte Erkrankungen", "Clinical review status": "Klinischer Prüfstatus", "Classification scope": "Geltungsbereich der Einstufung", "Reference → alternate": "Referenz → Variante",
    "Exact variant notation": "Genaue Variantenbezeichnung", "Submission IDs": "IDs der Einreichungen", "Reference position": "Referenzposition", "Consumer-file genotype": "Genotyp in deiner Datei", "Observed position": "Gemessene Position",
    "Assembly mapping": "Umrechnung der Genomversion", "Forward-strand call": "Messwert auf dem Vorwärtsstrang", "Matching status": "Status des Abgleichs", "Strand evidence": "Beleg für den Strang",
    "Uniquely inferred from the reference alleles": "Eindeutig aus den Referenzallelen abgeleitet", "ClinVar variant allele": "Variantenallel laut ClinVar", "Effect allele": "Effektallel",
    "Variant allele in your file": "Variantenallel in deiner Datei", "Effect allele in your file": "Effektallel in deiner Datei", "Detected": "Gefunden", "Absent in this call": "Nicht in diesem Messwert", "Limitations": "Einschränkungen",
    "Variant-level classification. Check the separate ClinVar record for the specific condition.": "Einstufung der Variante. Sieh für die konkrete Erkrankung im jeweiligen ClinVar-Eintrag nach.",
    "An independent clinical test is needed to confirm a consumer-file genotype.": "Ein Genotyp aus einem Heimtest muss durch einen unabhängigen klinischen Test bestätigt werden.",
    "Research association. The reference summary supplies no allele-specific direction or estimate of risk.": "Statistischer Zusammenhang. Die Zusammenfassung nennt für dieses Allel weder Richtung noch Höhe des Risikos.",
    "Educational evidence. Phasing, required sites and copy number are unverified.": "Nur zur Information. Phasierung, nötige Stellen und Kopienzahl sind nicht geprüft.",
    "Unique dbSNP placements on both assemblies": "Eindeutige dbSNP-Positionen in beiden Genomversionen",
    "matched": "Treffer", "unmeasured": "nicht gemessen", "context only": "nur Kontext", "assembly unverified": "Genomversion ungeprüft", "coordinate conflict": "widersprüchliche Position",
    "strand metadata conflict": "widersprüchlicher Strang", "identity only": "nur Kennung", "pgx context only": "nur pharmakogenetischer Kontext", "reference conflict": "widersprüchliche Referenz",
    "effect orientation unverified": "Effektrichtung ungeprüft", "reference unverified": "Referenz ungeprüft", "alleles unverified": "Allele ungeprüft", "ploidy unverified": "Kopienzahl ungeprüft",
    "practice guideline": "Leitlinie", "reviewed by expert panel": "von Expertengremium geprüft", "criteria provided, multiple submitters, no conflicts": "Kriterien angegeben, mehrere Einreichende, keine Widersprüche",
    "criteria provided, conflicting classifications": "Kriterien angegeben, widersprüchliche Einstufungen", "criteria provided, single submitter": "Kriterien angegeben, eine einreichende Stelle",
    "no assertion criteria provided": "keine Kriterien angegeben", "no classification provided": "keine Einstufung angegeben", "no classification for the single variant": "keine Einstufung für die einzelne Variante",

    // Population
    "Import your DNA file from Overview first.": "Importiere zuerst in der Übersicht deine DNA-Datei.", "Ancestry estimate": "Herkunftsschätzung",
    "The reference data for this estimate (1000 Genomes Project) is still being prepared on the server. Come back to this tab once it's ready.": "Die Referenzdaten für diese Schätzung (1000 Genomes Project) werden auf dem Server noch vorbereitet. Komm hierher zurück, sobald sie fertig sind.",
    "Too few of your markers overlap the reference data to make an estimate.": "Zu wenige deiner Marker kommen in den Referenzdaten vor, um eine Schätzung zu machen.",
    "Your DNA compared with {n} markers whose letters differ most between world regions.": "Deine DNA im Vergleich anhand von {1} Markern, deren Buchstaben sich zwischen den Weltregionen am stärksten unterscheiden.",
    "Each share is how much of your DNA fits each region's reference group best.": "Jeder Anteil zeigt, wie viel deiner DNA am besten zur Referenzgruppe der jeweiligen Region passt.",
    "Within Europe": "Innerhalb Europas",
    "The European share split across the five European reference groups, using {n} markers chosen to tell them apart.": "Der europäische Anteil, aufgeteilt auf die fünf europäischen Referenzgruppen, anhand von {1} Markern, die sie am besten unterscheiden.",
    "The single group your DNA fits best is {t}.": "Am besten passt deine DNA zu dieser Gruppe: {1}.", "How reliable is this?": "Wie zuverlässig ist das?",
    "Tested on {n} reference people who were left out when building the reference: the top region was right for {n} of {n}, and their true region got a median share of {n}.": "Getestet an {1} Referenzpersonen, die beim Aufbau der Referenz ausgelassen wurden: Die wichtigste Region stimmte bei {2} von {3}, und ihre tatsächliche Region erhielt im Median einen Anteil von {4}.",
    "Within Europe, the closest group was right for {n} of {n} Europeans.": "Innerhalb Europas stimmte die nächstgelegene Gruppe bei {1} von {2} Personen.",
    "Region-level shares (Europe, Africa, East Asia, South Asia, the Americas) are dependable to within a few percent.": "Die Anteile der Weltregionen (Europa, Afrika, Ostasien, Südasien, Amerika) sind auf wenige Prozentpunkte genau.",
    "The split within Europe is much rougher: neighbouring groups share most of their DNA, so read it as \"which direction\" rather than exact figures.": "Die Aufteilung innerhalb Europas ist viel gröber: Benachbarte Gruppen teilen den größten Teil ihrer DNA. Lies sie also als Richtung, nicht als genaue Zahlen.",
    "Shares under about 2% are often noise.": "Anteile unter etwa 2 % sind oft nur Rauschen.",
    "The reference groups are the 1000 Genomes Project samples: Tuscany (Italy), Spain, Britain, Finland and northwestern-European Americans in Utah for Europe, and comparable groups for the other regions.": "Die Referenzgruppen stammen aus dem 1000 Genomes Project: für Europa die Toskana (Italien), Spanien, Großbritannien, Finnland und nordwesteuropäischstämmige Menschen in Utah (USA), für die anderen Regionen vergleichbare Gruppen.",
    "There's no reference group for the Middle East, North Africa or the Balkans, so DNA from there gets spread across the nearest groups, usually southern Europe and South Asia.": "Für den Nahen Osten, Nordafrika und den Balkan gibt es keine Referenzgruppe. DNA von dort verteilt sich deshalb auf die nächstgelegenen Gruppen, meist Südeuropa und Südasien.",
    "Testing companies often use many more reference groups, so their numbers will differ.": "Testfirmen nutzen oft viel mehr Referenzgruppen, deshalb weichen die Zahlen dort ab.",
    "Europe": "Europa", "Africa": "Afrika", "East Asia": "Ostasien", "South Asia": "Südasien", "Indigenous Americas": "Indigenes Amerika",
    "Toscani in Italia": "Toskana (Italien)", "Iberian in Spain": "Spanien (Iberische Halbinsel)", "British in England and Scotland": "England und Schottland", "Northern and Western European ancestry (Utah)": "Nord- und Westeuropa (Utah, USA)", "Finnish in Finland": "Finnland",
    "Father's line (Y chromosome)": "Väterliche Linie (Y-Chromosom)", "Your Y markers don't point clearly to one branch of the tree.": "Deine Y-Marker weisen nicht eindeutig auf einen Zweig des Stammbaums.",
    "Your file has no usable Y chromosome markers.": "Deine Datei enthält keine verwertbaren Y-Marker.", "People with two X chromosomes have no Y, so there's no father's line to read.": "Menschen mit zwei X-Chromosomen haben kein Y, daher lässt sich keine väterliche Linie ablesen.",
    "part of haplogroup {w}": "Teil der Haplogruppe {1}",
    "Your Y chromosome passes from father to son almost unchanged, so it traces one single line: your father, his father, and so on back thousands of years.": "Das Y-Chromosom wird fast unverändert vom Vater an den Sohn weitergegeben. Es verfolgt also eine einzige Linie: deinen Vater, dessen Vater und so weiter, Tausende Jahre zurück.",
    "Each branch of the tree is defined by DNA letters that changed once in one man and were inherited by all his male-line descendants.": "Jeder Zweig des Stammbaums ist durch DNA-Buchstaben definiert, die sich einmal bei einem Mann verändert haben und von allen seinen Nachkommen in männlicher Linie geerbt wurden.",
    "Branches along your line": "Zweige entlang deiner Linie", "Evidence": "Belege", "Defining markers": "Bestimmende Marker", "Limits": "Grenzen", "Reference": "Referenz",
    "{n} of your Y markers confirm this path and {n} contradict it (out of {n} Y markers the chip read).": "{1} deiner Y-Marker bestätigen diesen Weg, und {2} widersprechen ihm (von {3} Y-Markern, die der Chip gelesen hat).",
    "A consumer chip reads only a few thousand Y markers, so this is as deep as it can go.": "Ein solcher Chip liest nur einige Tausend Y-Marker, genauer geht es damit nicht.", "A dedicated Y-DNA test (such as Big Y or a full genome) can split this branch further.": "Ein eigener Y-DNA-Test (etwa Big Y oder ein komplettes Genom) kann diesen Zweig weiter aufteilen.",
    "ISOGG Y-DNA tree markers (via Yleaf, GPL-3.0)": "Marker des ISOGG-Y-DNA-Stammbaums (über Yleaf, GPL-3.0)",
    "Mother's line (mitochondrial DNA)": "Mütterliche Linie (mitochondriale DNA)", "Mitochondrial markers are present but the mother's-line analysis isn't installed yet.": "Mitochondriale Marker sind vorhanden, aber die Analyse der mütterlichen Linie ist noch nicht installiert.",
    "Not possible with this file.": "Mit dieser Datei nicht möglich.", "The mother's line is read from mitochondrial DNA, and your file contains no mitochondrial markers at all (some companies leave them out of the download).": "Die mütterliche Linie wird aus der mitochondrialen DNA gelesen, und deine Datei enthält gar keine mitochondrialen Marker (manche Firmen lassen sie im Download weg).",
    "A test that includes mtDNA, or a full genome, would be needed.": "Nötig wäre ein Test mit mtDNA oder ein komplettes Genom.",
    "A branch of E1b1b (E-M123) found mainly in the Levant, Anatolia and the eastern Mediterranean, and in southern Europe including southern Italy and Sicily. It likely spread with Neolithic farmers and later Bronze Age and classical-era movements across the Mediterranean.": "Ein Zweig von E1b1b (E-M123), der vor allem in der Levante, in Anatolien und im östlichen Mittelmeerraum vorkommt sowie in Südeuropa, einschließlich Süditalien und Sizilien. Er verbreitete sich wahrscheinlich mit jungsteinzeitlichen Bauern und später durch Wanderungen der Bronzezeit und der Antike im Mittelmeerraum.",
    "A branch of E1b1b (E-V13 and relatives) most common in the Balkans, Greece and southern Italy.": "Ein Zweig von E1b1b (E-V13 und Verwandte), am häufigsten auf dem Balkan, in Griechenland und Süditalien.",
    "A branch of E1b1b (E-M81) most common in North Africa, with smaller shares in Iberia and Sicily.": "Ein Zweig von E1b1b (E-M81), am häufigsten in Nordafrika, mit kleineren Anteilen auf der Iberischen Halbinsel und Sizilien.",
    "A Western European branch of R1b (P312 and below), most common in Iberia, France, Britain, Ireland and northern Italy.": "Ein westeuropäischer Zweig von R1b (P312 und darunter), am häufigsten auf der Iberischen Halbinsel, in Frankreich, Großbritannien, Irland und Norditalien.",
    "A branch of R1b (U106) most common in the Netherlands, Germany, England and Scandinavia.": "Ein Zweig von R1b (U106), am häufigsten in den Niederlanden, Deutschland, England und Skandinavien.",
    "The most common father's line in Western Europe. It spread widely with Bronze Age migrations from the Pontic–Caspian steppe, about 4,500–5,000 years ago.": "Die häufigste väterliche Linie in Westeuropa. Sie verbreitete sich vor etwa 4.500–5.000 Jahren mit bronzezeitlichen Wanderungen aus der pontisch-kaspischen Steppe.",
    "Common in Eastern Europe, Scandinavia, Central and South Asia, linked to Bronze Age steppe migrations.": "Häufig in Osteuropa, Skandinavien, Zentral- und Südasien, verbunden mit bronzezeitlichen Wanderungen aus der Steppe.",
    "Common around the Mediterranean, the Near East and the Caucasus. In Italy it is especially frequent in the south and associated with early farming and later Mediterranean movements.": "Häufig im Mittelmeerraum, im Nahen Osten und im Kaukasus. In Italien besonders im Süden verbreitet und mit frühem Ackerbau und späteren Wanderungen im Mittelmeerraum verbunden.",
    "Most common in the Arabian Peninsula, the Levant and the Caucasus, and present at lower levels around the Mediterranean.": "Am häufigsten auf der Arabischen Halbinsel, in der Levante und im Kaukasus, seltener rund um das Mittelmeer.",
    "Frequent in North Africa, the Horn of Africa, the Balkans and southern Europe, including southern Italy, Sicily and Sardinia.": "Häufig in Nordafrika, am Horn von Afrika, auf dem Balkan und in Südeuropa, einschließlich Süditalien, Sizilien und Sardinien.",
    "The most common father's line in West and Central Africa.": "Die häufigste väterliche Linie in West- und Zentralafrika.",
    "Linked to the first farmers who brought agriculture from Anatolia to Europe about 8,000 years ago. Today common in the Caucasus, Sardinia and the Alps.": "Verbunden mit den ersten Bauern, die vor etwa 8.000 Jahren den Ackerbau aus Anatolien nach Europa brachten. Heute häufig im Kaukasus, auf Sardinien und in den Alpen.",
    "One of the oldest European lines, from Ice Age hunter-gatherers. Today common in the Balkans and in Sardinia.": "Eine der ältesten europäischen Linien, von eiszeitlichen Jägern und Sammlern. Heute häufig auf dem Balkan und auf Sardinien.",
    "Most common in Scandinavia and around the North Sea.": "Am häufigsten in Skandinavien und rund um die Nordsee.", "Found at low levels around the Mediterranean, the Near East and East Africa.": "Kommt in geringem Umfang im Mittelmeerraum, im Nahen Osten und in Ostafrika vor.",
    "Common in Finland, the Baltic states and northern Russia, and in Siberia.": "Häufig in Finnland, im Baltikum, in Nordrussland und in Sibirien.", "Common among Indigenous peoples of the Americas and in parts of Siberia and Central Asia.": "Häufig bei indigenen Völkern Amerikas und in Teilen Sibiriens und Zentralasiens.",
    "The most common father's line in East and Southeast Asia.": "Die häufigste väterliche Linie in Ost- und Südostasien.", "Most common in South Asia, with smaller shares in the Middle East and the Alps.": "Am häufigsten in Südasien, mit kleineren Anteilen im Nahen Osten und in den Alpen.",
    "Mostly found in South Asia, with a small share among European Roma.": "Vor allem in Südasien, mit einem kleinen Anteil bei europäischen Roma.", "Widespread at lower levels across Asia, Australia and the Americas.": "In geringem Umfang in Asien, Australien und Amerika weit verbreitet.",

    // Studies
    "Published research studies": "Veröffentlichte Studien",
    "Results from the GWAS Catalog: large studies that compared the DNA of thousands of people to find letters that are slightly more common in people with a trait.": "Ergebnisse aus dem GWAS Catalog: große Studien, die die DNA Tausender Menschen verglichen haben, um Buchstaben zu finden, die bei Menschen mit einem Merkmal etwas häufiger sind.",
    "Only results at the standard bar for genome-wide studies (p below 5 × 10⁻⁸) are kept, and only letters you actually have are shown.": "Aufgenommen sind nur Ergebnisse, die die übliche Schwelle für genomweite Studien erreichen (p unter 5 × 10⁻⁸), und gezeigt werden nur Buchstaben, die du wirklich hast.",
    "Small effects.": "Kleine Effekte.", "Each letter here shifts the average by a tiny amount across a big group.": "Jeder Buchstabe hier verschiebt den Durchschnitt einer großen Gruppe nur minimal.",
    "Most traits depend on thousands of letters plus lifestyle, so one result doesn't say whether you have the trait.": "Die meisten Merkmale hängen von Tausenden Buchstaben und vom Lebensstil ab. Ein einzelnes Ergebnis sagt also nicht, ob du das Merkmal hast.",
    "The GWAS Catalog isn't installed on the server.": "Der GWAS Catalog ist auf dem Server nicht installiert.", "None of your letters match a significant study result in this topic.": "Keiner deiner Buchstaben passt zu einem signifikanten Studienergebnis in diesem Thema.",
    "2 copies": "2 Kopien", "1 copy": "1 Kopie",
    "Two copies of {w} ({w}), the letter the study linked to this trait.": "Zwei Kopien von {1} ({2}), dem Buchstaben, den die Studie mit diesem Merkmal verbindet.",
    "One copy of {w} ({w}), the letter the study linked to this trait.": "Eine Kopie von {1} ({2}), dem Buchstaben, den die Studie mit diesem Merkmal verbindet.",
    "Size of the effect": "Größe des Effekts", "How strong the evidence is": "Wie stark die Belege sind", "Studied group": "Untersuchte Gruppe", "Between genes": "Zwischen Genen",
    "{n} of DNA copies in the studied group had {w}.": "{1} der DNA-Kopien in der untersuchten Gruppe hatten {2}.",
    "{n} of DNA copies in the studied group had {w}, so it's the more common letter there.": "{1} der DNA-Kopien in der untersuchten Gruppe hatten {2}, dort ist es also der häufigere Buchstabe.",
    "Best p-value {w}.": "Bester p-Wert: {1}.", "{} on PubMed": "{1} auf PubMed", "Study": "Studie", "Show more ({n} left)": "Mehr anzeigen (noch {1})",
    "Found in {n} separate studies, with very strong statistics.": "In {1} verschiedenen Studien gefunden, mit sehr starker Statistik.", "Found in {n} separate studies, with strong statistics.": "In {1} verschiedenen Studien gefunden, mit starker Statistik.",
    "Found in {n} study, with strong statistics.": "In {1} Studie gefunden, mit starker Statistik.", "Found in one study at the standard significance level.": "In einer Studie mit dem üblichen Signifikanzniveau gefunden.", "Not yet confirmed by others.": "Noch nicht durch andere bestätigt.",
    "The study didn't report an effect size.": "Die Studie nennt keine Effektgröße.", "The study didn't report a usable effect size.": "Die Studie nennt keine verwertbare Effektgröße.",
    "Each copy is linked to a slightly higher measured value (effect {n} per copy, {u}).": "Jede Kopie hängt mit einem etwas höheren Messwert zusammen (Effekt {1} pro Kopie, {2}).",
    "Each copy is linked to a slightly lower measured value (effect {n} per copy, {u}).": "Jede Kopie hängt mit einem etwas niedrigeren Messwert zusammen (Effekt {1} pro Kopie, {2}).",
    "That is an average across many people, usually a small shift.": "Das ist ein Durchschnitt über viele Menschen, meist eine kleine Verschiebung.",
    "Each copy is linked to about {n} higher odds (odds ratio {n}).": "Jede Kopie hängt mit einer um etwa {1} höheren Chance zusammen (Odds Ratio {2}).", "Each copy is linked to about {n} lower odds (odds ratio {n}).": "Jede Kopie hängt mit einer um etwa {1} niedrigeren Chance zusammen (Odds Ratio {2}).",
    "You have two copies.": "Du hast zwei Kopien.", "You have one copy.": "Du hast eine Kopie.", "Reported effect: {n}.": "Angegebener Effekt: {1}.",

    // Sign-in page
    "Sign in · Personal DNA Intelligence": "Anmelden · Personal DNA Intelligence", "Sign in": "Anmelden", "Checking…": "Wird geprüft…", "Your passkeys": "Deine Passkeys",
    "Sign in with the passkey saved on this device or in your password manager.": "Melde dich mit dem Passkey an, der auf diesem Gerät oder in deinem Passwortmanager gespeichert ist.", "Sign in with passkey": "Mit Passkey anmelden",
    "Cancelled. Try again when you're ready.": "Abgebrochen. Versuch es noch einmal, wenn du so weit bist.", "The request failed.": "Die Anfrage ist fehlgeschlagen.",
    "Open the secure address": "Öffne die sichere Adresse", "This dashboard opens only with a passkey, and passkeys work only on its secure address.": "Diese Seite öffnet sich nur mit einem Passkey, und Passkeys funktionieren nur unter der sicheren Adresse.",
    "You're signed in. Sessions last 12 hours. Passkeys saved in iCloud Keychain sync to your other Apple devices, so one is usually enough.": "Du bist angemeldet. Eine Sitzung dauert 12 Stunden. Passkeys im iCloud-Schlüsselbund werden mit deinen anderen Apple-Geräten synchronisiert, deshalb reicht meist einer.",
    "{}: created {w}, last used {}": "{1}: erstellt {2}, zuletzt benutzt {3}", "{}: created {w}": "{1}: erstellt {2}",
    "Back to the dashboard": "Zurück zur App", "Add another passkey": "Weiteren Passkey hinzufügen",
    "Adding passkeys is locked. Only these passkeys can open the dashboard, and no new one can be added from any browser.": "Das Hinzufügen von Passkeys ist gesperrt. Nur diese Passkeys können die App öffnen, und kein Browser kann einen neuen hinzufügen.",
    "Create your passkey": "Erstelle deinen Passkey", "Create passkey": "Passkey erstellen",
    "No passkey exists yet, and setup is closed. Setup opens from the server for 30 minutes at a time.": "Es gibt noch keinen Passkey, und die Einrichtung ist geschlossen. Sie wird vom Server jeweils für 30 Minuten geöffnet.",
    "Your device makes the passkey and keeps it in iCloud Keychain, so it syncs to your other Apple devices. Confirm with Face ID or Touch ID. There's nothing to type.": "Dein Gerät erstellt den Passkey und bewahrt ihn im iCloud-Schlüsselbund auf, sodass er mit deinen anderen Apple-Geräten synchronisiert wird. Bestätige mit Face ID oder Touch ID. Du musst nichts eintippen.",
    "Sign in with your passkey.": "Melde dich mit deinem Passkey an.", "Adding passkeys is locked.": "Das Hinzufügen von Passkeys ist gesperrt.", "Passkeys work only on the secure address.": "Passkeys funktionieren nur unter der sicheren Adresse.",
    "The passkey answer is malformed.": "Die Antwort des Passkeys ist fehlerhaft.", "The passkey answer doesn't match this site.": "Die Antwort des Passkeys passt nicht zu dieser Seite.", "The passkey belongs to a different site.": "Der Passkey gehört zu einer anderen Seite.",
    "The passkey needs Face ID, Touch ID or your device PIN.": "Der Passkey braucht Face ID, Touch ID oder die Geräte-PIN.", "The passkey didn't return a key.": "Der Passkey hat keinen Schlüssel geliefert.", "The passkey key is malformed.": "Der Schlüssel des Passkeys ist fehlerhaft.",
    "The sign-in request expired. Try again.": "Die Anmeldeanfrage ist abgelaufen. Versuch es noch einmal.", "This passkey type isn't supported.": "Diese Art von Passkey wird nicht unterstützt.", "This passkey is already registered.": "Dieser Passkey ist schon registriert.",
    "This passkey isn't registered here.": "Dieser Passkey ist hier nicht registriert.", "The passkey signature is invalid.": "Die Signatur des Passkeys ist ungültig.", "This passkey looks cloned. Sign-in refused.": "Dieser Passkey sieht kopiert aus. Anmeldung verweigert.",
    "Setup is closed. Ask for it to be reopened on the server.": "Die Einrichtung ist geschlossen. Sie muss auf dem Server wieder geöffnet werden.", "Bad request.": "Ungültige Anfrage.", "Unknown request.": "Unbekannte Anfrage.",

    // Errors
    "The local operation failed.": "Der lokale Vorgang ist fehlgeschlagen.", "The isolated DNA worker is unavailable.": "Die abgeschottete DNA-Analyse ist nicht erreichbar.", "Choose a card with a gene name or an rs number.": "Wähle eine Karte mit einem Gennamen oder einer rs-Nummer.",
    "The web lookup service isn't running.": "Der Dienst für die Websuche läuft nicht.", "The web lookup failed.": "Die Websuche ist fehlgeschlagen.", "Only a gene symbol and an rs number are accepted.": "Nur ein Gensymbol und eine rs-Nummer sind erlaubt.",
    "Offline malware screening did not clear the file.": "Der Offline-Virenscan hat die Datei nicht freigegeben.", "The offline malware scan timed out.": "Der Offline-Virenscan hat zu lange gedauert.", "A search filter is invalid.": "Ein Suchfilter ist ungültig.",
    "Check the file, request fields and selected options.": "Prüfe die Datei, die Eingaben und die gewählten Optionen.", "The local data operation failed or reached its time limit.": "Der lokale Datenvorgang ist fehlgeschlagen oder hat das Zeitlimit erreicht.",
    "The demo only loads the built-in synthetic file.": "Die Demo lädt nur die eingebaute erfundene Datei.", "Choose CSV, TSV, TXT or ZIP.": "Wähle CSV, TSV, TXT oder ZIP.", "Replacing the current DNA dataset and history requires confirmation.": "Das Ersetzen des DNA-Datensatzes und des Verlaufs muss bestätigt werden.",
    "Deletion needs explicit confirmation.": "Das Löschen muss ausdrücklich bestätigt werden.", "The question or language is invalid.": "Die Frage oder die Sprache ist ungültig.", "The upload is empty or exceeds 48 MiB.": "Die Datei ist leer oder größer als 48 MiB.",
    "Invalid ZIP.": "Ungültige ZIP-Datei.", "Invalid or damaged ZIP.": "Ungültige oder beschädigte ZIP-Datei.", "ZIP must contain exactly one plain data file.": "Die ZIP-Datei muss genau eine einfache Datendatei enthalten.", "The ZIP entry failed the file safety checks.": "Der Inhalt der ZIP-Datei hat die Sicherheitsprüfung nicht bestanden.",
    "The data exceeds the text or line limits.": "Die Daten überschreiten die Grenzen für Text oder Zeilen.", "The file must be UTF-8 text.": "Die Datei muss UTF-8-Text sein.", "The file header is too long.": "Der Dateikopf ist zu lang.", "The file has no data header.": "Die Datei hat keinen Datenkopf.",
    "The file has duplicate column names.": "Die Datei hat doppelte Spaltennamen.", "The header must specify rsID, chromosome, position and genotype.": "Der Dateikopf muss rsID, Chromosom, Position und Genotyp nennen.", "The file header is invalid.": "Der Dateikopf ist ungültig.",
    "The file exceeds the 1.2 million row limit.": "Die Datei überschreitet die Grenze von 1,2 Millionen Zeilen.", "The archive is damaged or truncated.": "Das Archiv ist beschädigt oder unvollständig.", "No readable genotype records were found.": "Es wurden keine lesbaren Genotypen gefunden.",
  };

  // ClinVar classification terms. A combined label is translated only when every term is known.
  const TERMS = {
    __proto__: null,
    "pathogenic": "krankheitsverursachend", "likely pathogenic": "wahrscheinlich krankheitsverursachend", "benign": "harmlos", "likely benign": "wahrscheinlich harmlos",
    "uncertain significance": "unklare Bedeutung", "drug response": "Medikamentenwirkung", "risk factor": "Risikofaktor", "association": "statistischer Zusammenhang", "protective": "schützend", "affects": "beeinflusst ein Merkmal",
    "conflicting classifications of pathogenicity": "widersprüchliche Einstufungen", "established risk allele": "gesichertes Risikoallel", "likely risk allele": "wahrscheinliches Risikoallel", "uncertain risk allele": "unklares Risikoallel",
    "pathogenic, low penetrance": "krankheitsverursachend, geringe Penetranz", "likely pathogenic, low penetrance": "wahrscheinlich krankheitsverursachend, geringe Penetranz", "confers sensitivity": "erhöht die Empfindlichkeit", "uncertain function": "Funktion unklar", "decreased function": "verminderte Funktion", "normal function": "normale Funktion", "no function": "keine Funktion", "increased function": "erhöhte Funktion",
    "other": "Sonstiges", "not provided": "nicht angegeben", "association not found": "kein Zusammenhang gefunden", "no classification for the single variant": "keine Einstufung für die einzelne Variante",
  };

  // Frequent study traits (GWAS Catalog). Rarer ones stay in English, as published.
  const TRAITS = {
    __proto__: null,
    "sleep duration": "Schlafdauer", "chronotype": "Chronotyp (Frühaufsteher oder Nachtmensch)", "restless legs syndrome": "Restless-Legs-Syndrom", "insomnia": "Schlaflosigkeit", "morningness": "Morgentyp", "morning person": "Morgenmensch", "snoring": "Schnarchen",
    "type 1 narcolepsy": "Narkolepsie Typ 1", "narcolepsy": "Narkolepsie", "sleep start time": "Einschlafzeit", "sleep duration (short sleep)": "Schlafdauer (Kurzschlaf)", "sleep duration (long sleep)": "Schlafdauer (Langschlaf)", "rem sleep duration": "Dauer des REM-Schlafs", "daytime sleepiness": "Tagesmüdigkeit",
    "insomnia symptoms (never/rarely vs. usually)": "Schlafprobleme (nie/selten gegenüber meistens)", "insomnia complaints (continuous)": "Schlafbeschwerden", "daytime nap": "Mittagsschlaf", "obstructive sleep apnea": "Obstruktive Schlafapnoe", "sleep apnea": "Schlafapnoe",
    "drinks per week": "Alkoholische Getränke pro Woche", "alcohol consumption": "Alkoholkonsum", "alcohol consumption (drinks per week)": "Alkoholkonsum (Getränke pro Woche)", "alcohol consumption (drinks per month)": "Alkoholkonsum (Getränke pro Monat)", "daily alcohol intake": "Täglicher Alkoholkonsum",
    "calcium levels": "Kalziumwerte", "magnesium levels": "Magnesiumwerte", "magnesium": "Magnesium", "vitamin d levels": "Vitamin-D-Werte", "serum 25-hydroxyvitamin d levels": "Vitamin-D-Werte im Blut", "25-hydroxyvitamin d levels": "Vitamin-D-Werte", "serum 25-hydroxyvitamin d levels (conditioned on bmi)": "Vitamin-D-Werte im Blut (BMI berücksichtigt)",
    "serum 25-hydroxyvitamin d levels (summer)": "Vitamin-D-Werte im Blut (Sommer)", "25-hydroxyvitamin d levels (skin colour stratified)": "Vitamin-D-Werte (nach Hautfarbe)", "vitamin b12 levels": "Vitamin-B12-Werte", "folate levels": "Folatwerte", "retinol (vitamin a) levels": "Retinolwerte (Vitamin A)",
    "omega-3 fatty acid levels": "Omega-3-Fettsäuren", "omega-3 fatty acids levels": "Omega-3-Fettsäuren", "omega-3 fatty acids": "Omega-3-Fettsäuren", "total omega-3 fatty acid levels": "Omega-3-Fettsäuren gesamt", "omega-3 fatty acids to total fatty acids percentage": "Anteil der Omega-3-Fettsäuren an allen Fettsäuren",
    "omega-3 fatty acids to polyunsaturated fatty acids percentage": "Anteil der Omega-3- an den mehrfach ungesättigten Fettsäuren", "omega-6 fatty acid levels": "Omega-6-Fettsäuren", "omega-6 fatty acids levels": "Omega-6-Fettsäuren", "polyunsaturated fatty acid levels": "Mehrfach ungesättigte Fettsäuren", "saturated fatty acids levels": "Gesättigte Fettsäuren",
    "monounsaturated fatty acid levels": "Einfach ungesättigte Fettsäuren", "monounsaturated fatty acids to total fatty acids percentage": "Anteil einfach ungesättigter Fettsäuren", "coffee consumption": "Kaffeekonsum", "coffee consumption (cups per day)": "Kaffeekonsum (Tassen pro Tag)", "caffeine consumption from coffee": "Koffein aus Kaffee",
    "caffeine consumption from tea": "Koffein aus Tee", "tea intake": "Teekonsum", "caffeine levels": "Koffeinspiegel", "cereal consumption (bowls per week)": "Müslikonsum (Schalen pro Woche)", "dietary macronutrient intake": "Aufnahme von Makronährstoffen", "iron status biomarkers (iron levels)": "Eisenwerte", "iron status biomarkers (ferritin levels)": "Ferritinwerte", "ferritin in pregnancy": "Ferritin in der Schwangerschaft",
    "body mass index": "Body-Mass-Index", "type 2 diabetes": "Typ-2-Diabetes", "type 1 diabetes": "Typ-1-Diabetes", "triglyceride levels": "Triglyzeridwerte", "triglyceride": "Triglyzeride", "triglycerides": "Triglyzeride", "total triglycerides levels": "Triglyzeride gesamt", "total cholesterol levels": "Gesamtcholesterin", "cholesterol, total": "Gesamtcholesterin", "total cholesterol": "Gesamtcholesterin",
    "low density lipoprotein cholesterol levels": "LDL-Cholesterin", "ldl cholesterol levels": "LDL-Cholesterin", "ldl cholesterol": "LDL-Cholesterin", "high density lipoprotein cholesterol levels": "HDL-Cholesterin", "hdl cholesterol levels": "HDL-Cholesterin", "hdl cholesterol": "HDL-Cholesterin", "high density lipoprotein cholesterol": "HDL-Cholesterin",
    "alanine aminotransferase levels": "Leberwert ALT (GPT)", "serum urate levels": "Harnsäurewerte im Blut", "serum uric acid levels": "Harnsäurewerte im Blut", "urate levels": "Harnsäurewerte", "waist-to-hip ratio adjusted for bmi": "Taille-Hüft-Verhältnis (BMI berücksichtigt)", "waist-hip ratio": "Taille-Hüft-Verhältnis", "waist circumference adjusted for body mass index": "Taillenumfang (BMI berücksichtigt)",
    "sex hormone-binding globulin levels adjusted for bmi": "Sexualhormon-bindendes Globulin (BMI berücksichtigt)", "fasting blood glucose": "Nüchternblutzucker", "glucose levels": "Blutzuckerwerte", "glycated haemoglobin hba1c levels": "Langzeitblutzucker (HbA1c)", "glycated hemoglobin levels": "Langzeitblutzucker (HbA1c)", "apolipoprotein b levels": "Apolipoprotein-B-Werte", "apolipoprotein a1 levels": "Apolipoprotein-A1-Werte",
    "concentration of hdl particles": "Konzentration der HDL-Partikel", "average diameter for vldl particles": "Mittlerer Durchmesser der VLDL-Partikel", "average diameter for hdl particles": "Mittlerer Durchmesser der HDL-Partikel", "total esterified cholesterol levels": "Verestertes Cholesterin gesamt", "remnant cholesterol (non-hdl, non-ldl -cholesterol)": "Remnant-Cholesterin (weder HDL noch LDL)",
    "free cholesterol in large hdl": "Freies Cholesterin in großen HDL", "free cholesterol in medium hdl": "Freies Cholesterin in mittleren HDL", "free cholesterol in very large hdl": "Freies Cholesterin in sehr großen HDL", "free cholesterol in large vldl": "Freies Cholesterin in großen VLDL", "free cholesterol in very large vldl": "Freies Cholesterin in sehr großen VLDL",
    "total lipids in large hdl": "Gesamtlipide in großen HDL", "total lipids in medium hdl": "Gesamtlipide in mittleren HDL", "total lipids in very large hdl": "Gesamtlipide in sehr großen HDL", "total lipids in large vldl": "Gesamtlipide in großen VLDL", "phospholipids in large hdl": "Phospholipide in großen HDL", "phospholipids in very large hdl": "Phospholipide in sehr großen HDL", "triglycerides in small hdl": "Triglyzeride in kleinen HDL", "triglycerides in small vldl": "Triglyzeride in kleinen VLDL",
    "height": "Körpergröße", "standing height": "Körpergröße", "what is your height? (cm, inv-normal transformed)": "Körpergröße", "height in pregnancy": "Körpergröße (Schwangerschaft)", "adult body size": "Körperumfang im Erwachsenenalter", "refractive error": "Fehlsichtigkeit", "spherical equivalent": "Sehstärke (sphärisches Äquivalent)", "refractive error (autorefraction measured)": "Fehlsichtigkeit (gemessen)", "myopia": "Kurzsichtigkeit",
    "facial morphology": "Gesichtsform", "eye color": "Augenfarbe", "blue vs. green eyes": "Blaue oder grüne Augen", "blue vs. brown eyes": "Blaue oder braune Augen", "hair color": "Haarfarbe", "blond vs. brown/black hair color": "Blonde oder braune/schwarze Haare", "red vs. brown/black hair color": "Rote oder braune/schwarze Haare", "brown vs. black hair color": "Braune oder schwarze Haare", "black vs. blond hair color": "Schwarze oder blonde Haare",
    "male-pattern baldness": "Erblich bedingter Haarausfall", "hand grip strength": "Handkraft", "hand grip strength right": "Handkraft rechts", "hand grip strength left": "Handkraft links", "skin phototype score": "Hauttyp", "skin reflectance": "Hauthelligkeit", "skin reflectance (melanin index)": "Hauthelligkeit (Melaninindex)", "skin sensitivity to sun": "Sonnenempfindlichkeit der Haut", "skin pigmentation": "Hautpigmentierung",
    "retinal pigmentation score": "Pigmentierung der Netzhaut", "grade of retinal pigmentation": "Pigmentierung der Netzhaut", "freckling": "Sommersprossen", "orofacial clefts": "Lippen-Kiefer-Gaumen-Spalte", "voice pitch (median)": "Stimmhöhe", "non-melanoma skin cancer": "Weißer Hautkrebs", "melanomas of skin, dx or hx": "Schwarzer Hautkrebs", "visceral adipose tissue volumes (adjusted for bmi and height)": "Bauchfett (BMI und Größe berücksichtigt)",
    "atrial fibrillation": "Vorhofflimmern", "prostate cancer": "Prostatakrebs", "asthma": "Asthma", "schizophrenia": "Schizophrenie", "breast cancer": "Brustkrebs", "hypothyroidism": "Schilddrüsenunterfunktion", "alzheimer's disease": "Alzheimer-Krankheit", "coronary artery disease": "Koronare Herzkrankheit", "colorectal cancer": "Darmkrebs", "rheumatoid arthritis": "Rheumatoide Arthritis",
    "multiple sclerosis": "Multiple Sklerose", "uterine fibroids": "Gebärmuttermyome", "uterine leiomyomata": "Gebärmuttermyome", "systemic lupus erythematosus": "Systemischer Lupus erythematodes", "endometriosis": "Endometriose", "inguinal hernia": "Leistenbruch", "parkinson's disease": "Parkinson-Krankheit", "basal cell carcinoma": "Basalzellkarzinom", "depression": "Depression", "heart failure": "Herzinsuffizienz",
    "primary open angle glaucoma": "Primäres Offenwinkelglaukom", "glaucoma": "Grüner Star (Glaukom)", "glaucoma (primary open-angle)": "Primäres Offenwinkelglaukom", "atopic dermatitis": "Neurodermitis", "eczema": "Ekzem", "venous thromboembolism": "Venöse Thromboembolie", "ulcerative colitis": "Colitis ulcerosa", "migraine": "Migräne", "psoriasis": "Schuppenflechte", "crohn's disease": "Morbus Crohn",
    "parkinson's disease or first degree relation to individual with parkinson's disease": "Parkinson-Krankheit, selbst oder in der nahen Familie", "alzheimer's disease or family history of alzheimer's disease": "Alzheimer-Krankheit, selbst oder in der Familie", "bladder cancer": "Blasenkrebs", "inflammatory bowel disease": "Chronisch-entzündliche Darmerkrankung", "myocardial infarction": "Herzinfarkt", "lung adenocarcinoma": "Adenokarzinom der Lunge",
    "chronic obstructive pulmonary disease": "COPD (chronische Lungenkrankheit)", "gout": "Gicht", "covid-19 (hospitalized covid vs population)": "COVID-19 (Krankenhausbehandlung)", "covid-19 (critical illness vs population)": "COVID-19 (schwerer Verlauf)", "peripheral artery disease": "Periphere arterielle Verschlusskrankheit", "autoimmune thyroid disease": "Autoimmune Schilddrüsenerkrankung", "testicular germ cell tumor": "Keimzelltumor des Hodens", "lung cancer": "Lungenkrebs",
    "acne vulgaris": "Akne", "hypertension": "Bluthochdruck", "varicose veins": "Krampfadern", "osteoarthritis": "Arthrose", "osteoarthritis (hip)": "Hüftarthrose", "osteoarthritis (knee)": "Kniearthrose", "chronic lymphocytic leukemia": "Chronische lymphatische Leukämie", "bipolar disorder": "Bipolare Störung", "age-related macular degeneration": "Altersbedingte Makuladegeneration", "nonalcoholic fatty liver disease": "Nichtalkoholische Fettleber",
    "non-small cell lung cancer": "Nichtkleinzelliger Lungenkrebs", "kidney stone disease": "Nierensteine", "urolithiasis": "Harnsteine", "pancreatic cancer": "Bauchspeicheldrüsenkrebs", "major depressive disorder": "Schwere Depression", "major depressive disorder (broad)": "Schwere Depression (weit gefasst)", "iga nephropathy": "IgA-Nephropathie", "melanoma": "Schwarzer Hautkrebs (Melanom)", "primary biliary cholangitis": "Primär biliäre Cholangitis", "primary sclerosing cholangitis": "Primär sklerosierende Cholangitis",
    "pelvic organ prolapse": "Beckenorganprolaps", "systemic sclerosis": "Systemische Sklerose", "multiple myeloma": "Multiples Myelom", "thyroid cancer": "Schilddrüsenkrebs", "polycystic ovary syndrome": "Polyzystisches Ovarialsyndrom", "hashimoto thyroiditis": "Hashimoto-Thyreoiditis", "cataracts": "Grauer Star", "celiac disease": "Zöliakie", "gallstone disease": "Gallensteine", "stroke": "Schlaganfall", "ischemic stroke": "Ischämischer Schlaganfall", "ovarian cancer": "Eierstockkrebs", "allergic rhinitis": "Heuschnupfen", "vitiligo": "Vitiligo",
  };
  const TRAIT_NOTE = /\s*\((?:MTAG|UKB data field [^()]*|PheCode [^()]*|baseline|standard GWA|multi-?trait analysis|(?:[^()]*, )?inv-norm[^()]*)\)$/i;

  const PEOPLE = { __proto__: null, "european": "europäisch", "native american": "indigen amerikanisch", "british": "britisch", "african": "afrikanisch", "east asian": "ostasiatisch", "south asian": "südasiatisch", "central/south asian": "zentral-/südasiatisch", "british central/south asian": "britisch, zentral-/südasiatisch", "british south asian": "britisch, südasiatisch", "british african": "britisch, afrikanisch", "hispanic or latin american": "lateinamerikanisch", "hispanic": "hispanisch",
    "hispanic/latin american": "lateinamerikanisch", "african american": "afroamerikanisch", "african american or afro-caribbean": "afroamerikanisch oder afrokaribisch", "african american/afro-caribbean": "afroamerikanisch/afrokaribisch", "japanese": "japanisch", "chinese": "chinesisch", "han chinese": "han-chinesisch", "korean": "koreanisch", "finnish": "finnisch", "icelandic": "isländisch",
    "middle eastern": "nahöstlich", "south east asian": "südostasiatisch", "asian": "asiatisch", "indian": "indisch", "german": "deutsch", "italian": "italienisch", "dutch": "niederländisch", "estonian": "estnisch", "danish": "dänisch", "swedish": "schwedisch", "norwegian": "norwegisch", "sardinian": "sardisch", "admixed american": "gemischt amerikanisch", "white": "weiß", "white british": "weiß, britisch", "black": "schwarz" };
  const PERSONS = { individuals: "Personen", cases: "Erkrankte", controls: "Kontrollpersonen", women: "Frauen", men: "Männer", females: "Frauen", males: "Männer",
    "female cases": "erkrankte Frauen", "male cases": "erkrankte Männer", "female controls": "weibliche Kontrollpersonen", "male controls": "männliche Kontrollpersonen" };
  const PERSON = Object.keys(PERSONS).sort((a, b) => b.length - a.length).join("|");
  const GROUP = new RegExp(`^(up to )?([\\d,]+)\\s+(?:(.+?)\\s+)?(${PERSON})$`);

  const PART = { n: "((?:over |under )?(?:\\d[\\d.,]*(?:e[-+]?\\d+)?[%k]?|—))", w: "(\\S+)", t: "([^.!?]+?)", u: "(.+?)", "": "(.+?)" };
  const escapeRegex = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const patterns = [];
  for (const [source, german] of Object.entries(DE)) {
    if (!/\{[nwtu]?\}/.test(source)) continue;
    const kinds = [...source.matchAll(/\{([nwtu]?)\}/g)].map((match) => match[1]);
    const literals = source.split(/\{[nwtu]?\}/);
    const body = literals.map((text, index) => escapeRegex(text) + (index < kinds.length ? PART[kinds[index]] : "")).join("");
    patterns.push({ regex: new RegExp(`^${body}$`), kinds, german, hint: literals.reduce((a, b) => (b.length > a.length ? b : a)) });
  }

  // 1,234.5% → 1.234,5 %
  function germanNumber(text) {
    return text.replace("over ", "über ").replace("under ", "unter ").replace(/\d[\d.,]*/g, (digits) => digits.replace(/[.,]/g, (sign) => (sign === "," ? "." : ",")))
      .replace(/(\d)%/g, "$1\u00a0%").replace(/(\d)k$/, "$1\u00a0Tsd.");
  }

  function terms(text) {
    const parts = text.split(/(\s*[\/;|]\s*)/);
    const german = parts.map((part, index) => (index % 2 ? part : TERMS[part.toLowerCase()]));
    if (german.some((part) => part === undefined)) return undefined;
    const joined = german.join("");
    return /^[A-Z]/.test(text) ? joined[0].toUpperCase() + joined.slice(1) : joined;
  }

  function votes(text) {
    const parts = text.split(/, (?=[A-Z])/).map((part) => part.match(/^(.+) (\d+)$/));
    if (parts.some((part) => !part || !terms(part[1]))) return undefined;
    return parts.map((part) => `${terms(part[1])} ${part[2]}`).join(", ");
  }

  function trait(text) {
    let base = text;
    while (TRAIT_NOTE.test(base) && !TRAITS[base.toLowerCase()]) base = base.replace(TRAIT_NOTE, "");
    return TRAITS[base.toLowerCase()] && TRAITS[base.toLowerCase()] + text.slice(base.length);
  }

  function people(text) {
    if (!/^(?:up to )?\d[\d,]*\s.*(?:individuals|cases|controls|men|males)$/.test(text)) return undefined;
    const parts = text.split(/, (?=(?:up to )?\d)/).map((part) => {
      const match = part.match(GROUP);
      if (!match) return undefined;
      const origins = (match[3] || "").replace(/ ancestry/g, "").split(/, (?:or )?| or (?!Latin|Afro)/).filter(Boolean).map((name) => PEOPLE[name.toLowerCase()]);
      if (origins.includes(undefined)) return undefined;
      return `${match[1] ? "bis zu " : ""}${germanNumber(match[2])} ${PERSONS[match[4]]}${origins.length ? ` (${origins.join(", ")})` : ""}`;
    });
    return parts.includes(undefined) ? undefined : parts.join(", ");
  }

  // "Usable: 12, No call: 3" (screen-reader summary of the quality bar)
  function counts(text) {
    const parts = text.split(/, (?=[A-Z])/).map((part) => part.match(/^([^:]+): ([\d,]+)$/));
    return parts.some((part) => !part || !DE[part[1]]) ? undefined : parts.map((part) => `${DE[part[1]]}: ${germanNumber(part[2])}`).join(", ");
  }

  function whole(text) {
    const exact = DE[text];
    if (exact !== undefined) return exact;
    if (/^(?:over |under )?\d[\d.,]*(?:%|k| [KMG]iB)$/.test(text) || /^\d{1,3}(?:,\d{3})+$/.test(text)) return germanNumber(text);
    for (const { regex, kinds, german, hint } of patterns) {
      if (!text.includes(hint)) continue;
      const match = text.match(regex);
      if (!match) continue;
      return german.replace(/\{(\d)\}/g, (_, position) => {
        const value = match[position], kind = kinds[position - 1];
        if (kind === "n") return germanNumber(value);
        if (kind === "u") return value.replace(/\bunit (?=increase|decrease)/g, "Einheiten, ").replace(/increase/g, "Anstieg").replace(/decrease/g, "Abnahme").replace(/\bunit\b/g, "Einheit").replace(/z score/g, "z-Wert").replace(/\byears?\b/g, "Jahre");
        return kind === "" ? value : cached(value) ?? value;
      });
    }
    return terms(text) ?? trait(text) ?? people(text) ?? votes(text) ?? counts(text);
  }

  const memory = new Map();
  function cached(text) {
    if (!memory.has(text)) {
      if (memory.size > 20000) memory.clear();
      memory.set(text, undefined);
      memory.set(text, whole(text));
    }
    return memory.get(text);
  }

  // Cards often join several sentences in one text. Translate the longest runs of sentences that are known.
  const missing = new Set();
  function german(text) {
    const core = text.trim();
    if (!/[A-Za-z]{2}|\d[,.%]/.test(core)) return text;
    const complete = cached(core);
    if (complete !== undefined) return text.replace(core, () => complete);
    const pieces = core.split(/(?<=[.!?…:;]["”)]?)\s+/);
    const result = [];
    for (let start = 0; start < pieces.length;) {
      let end = pieces.length, found;
      for (; end > start; end -= 1) {
        found = cached(pieces.slice(start, end).join(" "));
        if (found !== undefined) break;
      }
      if (found === undefined) {
        if (/[a-z]{3,} [a-z]{2,}/.test(pieces[start])) missing.add(pieces[start]);
        found = pieces[start];
        end = start + 1;
      }
      result.push(found);
      start = end;
    }
    return text.replace(core, () => result.join(" "));
  }

  // Page layer: remembers the English original of everything it replaces.
  const ATTRIBUTES = ["title", "aria-label", "placeholder"];
  const texts = new WeakMap();
  const labels = new WeakMap();
  let language = "en";
  try { if (localStorage.getItem("dna-language") === "de") language = "de"; } catch { /* private mode: English */ }

  const untouched = (element) => !element || element.closest("pre, script, style, textarea, [translate=no]");

  function applyText(node) {
    const known = texts.get(node);
    if (language === "en") {
      if (known && node.data === known.german) node.data = known.english;
      texts.delete(node);
      return;
    }
    if ((known && node.data === known.german) || !node.data.trim() || untouched(node.parentElement)) return;
    const english = node.data, translated = german(english);
    if (translated === english) return;
    texts.set(node, { english, german: translated });
    node.data = translated;
  }

  function applyLabels(element) {
    if (untouched(element)) return;
    const known = labels.get(element) || {};
    for (const name of ATTRIBUTES) {
      const value = element.getAttribute(name);
      if (value === null) continue;
      if (language === "en") {
        if (known[name] && value === known[name].german) element.setAttribute(name, known[name].english);
        delete known[name];
      } else if (!known[name] || value !== known[name].german) {
        const translated = german(value);
        if (translated === value) continue;
        known[name] = { english: value, german: translated };
        element.setAttribute(name, translated);
      }
    }
    labels.set(element, known);
  }

  function applyTree(root) {
    if (root.nodeType === Node.TEXT_NODE) { applyText(root); return; }
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    applyLabels(root);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) node.nodeType === Node.TEXT_NODE ? applyText(node) : applyLabels(node);
  }

  function applyAll() {
    document.documentElement.lang = language;
    applyTree(document.documentElement);
    for (const button of document.querySelectorAll(".language-switch button")) {
      button.setAttribute("aria-pressed", String(button.dataset.lang === language));
    }
  }

  function setLanguage(next) {
    if (next === language || !["en", "de"].includes(next)) return;
    language = next;
    try { localStorage.setItem("dna-language", next); } catch { /* not remembered in private mode */ }
    applyAll();
    document.dispatchEvent(new Event("dna-language"));
  }

  new MutationObserver((records) => {
    if (language === "en") return;
    for (const record of records) {
      if (record.type === "characterData") applyText(record.target);
      else if (record.type === "attributes") applyLabels(record.target);
      else for (const node of record.addedNodes) applyTree(node);
    }
  }).observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRIBUTES });

  for (const button of document.querySelectorAll(".language-switch button")) button.addEventListener("click", () => setLanguage(button.dataset.lang));
  window.dnaLanguage = {
    get current() { return language; },
    set: setLanguage,
    text: (english) => (language === "de" ? german(english) : english),
    german, missing,
  };
  applyAll();
})();
