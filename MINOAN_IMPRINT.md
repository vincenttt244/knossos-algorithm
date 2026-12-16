# Minoan Imprint — "imprinting" minimo e verificato della civiltà minoica

Data: 2026-12-10, aggiornato il 2026-12-10 con ricerca da più fonti.
File dati: `minoan_imprint.json` (57 voci di contenuto, erano 36),
più la sezione `contesto_storico_generale` (26 voci, solo storia,
niente sistema di scrittura — vedi `HISTORICAL_CONTEXT.md`).
Solo locale. Integrazione 2026-12-10: funzione deterministica n. 20
`historical_context`, endpoint e sezione UI per la sola sezione
`contesto_storico_generale`. Nessun deploy, nessuna pubblicazione.

## Cosa è l'"imprinting"

"Imprinting" è tra virgolette perché è una **metafora**: fatti verificati
incisi come riferimento dentro la piattaforma, che l'algoritmo può
consultare. Non è coscienza, non è comprensione, non è decifrazione.
L'algoritmo non ha coscienza della civiltà minoica e resta limitato dalle
fonti storiche: questo file non cambia quel limite, lo rende esplicito.

## Metodo (aggiornato 2026-12-10)

Prima versione: solo fatti già verificati in `ACADEMIC_SOURCES.md` o in
`RESEARCH.md`. Aggiornamento: ricerca da **più fonti**, come chiesto da
Vincenzo — Wikipedia (italiano e inglese, con le sue fonti citate),
Encyclopaedia / World History Encyclopedia, siti di musei e istituti
(Penn Museum, Swedish Institute at Athens), UNESCO, riviste
accademiche. **Wikipedia è punto di partenza, non unica fonte**:
incrociata dove possibile con una seconda fonte, e il suo livello è
**(b)**, non (a). Dove le fonti sono in disaccordo, entrambe le versioni
sono registrate, nessuna scelta fatta qui.

Livelli per ogni voce:

- **(a) corroborato** — coerente con GORILA o con accordo tra fonti
  indipendenti;
- **(b) compatibile ma non provato** — coerente con i dati, senza
  conferma indipendente (tutte le voci da Wikipedia e fonti
  secondarie web sono (b));
- **(c) non supportato / inconcludente** — nessuna voce di questo file
  è di livello (c); le voci (c) restano fuori.

Dove la fonte non dice, il valore è **"non noto"** — 7 occorrenze in
`minoan_imprint.json`, erano 18. Le voci completate sono sotto.

## Voci completate (erano "non noto")

| Voce | Prima | Dopo |
|---|---|---|
| Cronologia Neopalaziale / LM I | "non noto" | Tabella Manning 2012 (radiocarbonio) da Wikipedia "Minoan chronology", aperta il 2026-12-10: EM I 3100–2650, EM II 2650–2200, EM III 2200–2100, MM IA 2100–1925, MM IB 1925–1875 Protopalaziale, MM II 1875–1750, MM III 1750–1700 inizio Neopalaziale, LM IA 1700–1625, LM IB 1625–1470, LM II 1470–1420 Postpalaziale, LM IIIA 1420–1330, LM IIIB 1330–1200, LM IIIC 1200–1075 a.C. Neopalaziale c. 1700–1470 a.C. (MM III–LM IB). Disaccordo registrato: eruzione di Thera, radiocarbonio c. 1600 a.C. contro sincronismo egiziano circa un secolo dopo; Penn Museum: LM I c. 1550–1450 a.C. cronologia bassa, c. 1700–1460 a.C. cronologia alta. Livello (b). |
| KH, nome esteso | "non noto" | Khania (moderna Chania); antica Kydonia, proposta, non certezza. Insediamento urbano, collina di Kastelli, scavi greco-svedesi dal 1964; archivio di Lineare A; distruzione LM IB c. 1480–1425 a.C. Livello (b), Swedish Institute at Athens. |
| PH, nome esteso e tipo | "non noto" | Phaistos (Festos), palazzo, secondo per grandezza a Creta, circa 8.400 m², corte circa 1.100 m², piana di Messara; primo palazzo c. 1900–1700 a.C., secondo distrutto c. 1450 a.C. Findspot del Disco di Festo (1908). Livello (b). |
| ZA, nome esteso e tipo | "non noto" | Kato Zakros, palazzo-città, quarto palazzo minoico, porto commerciale verso est; circa 8.000 m², circa 150 stanze; primo palazzo c. 1900 a.C., ricostruito c. 1600 a.C., distrutto c. 1450 a.C.; 591 documenti in Lineare A (31 tavolette e 560 sigillati, conteggio di documenti, non di tavolette del nostro corpus). Livello (b). |
| HT, tipo di sito | "non noto" | Cittadina con centro amministrativo locale, non un palazzo; Villa Reale e Villaggio; circa 150 tavolette Lineare A, la più grande cache di ogni sito, tutte di LM IB; tre grandi magazzini, indizio di commercio; 3–4 km a ovest di Festo, porto di Kommos vicino; nome antico non noto, "da-wo" proposto. Livello (b), Wikipedia "Hagia Triada" aperta il 2026-12-10. |
| KN, tipo di sito | "non noto" | Palazzo, il più grande sito dell'età del Bronzo a Creta, circa 20.000–22.000 m², circa 1.300 stanze; primo palazzo c. 1900 a.C., ricostruito c. 1700 a.C.; occupazione neolitica da c. 7000 a.C.; tavolette in Lineare A e poi in Lineare B; scavi di Arthur Evans 1900–1931. Livello (b). |
| VIR, segno | "non noto" | *100/102 (AB100/102), U+10647. Fonte: Wikipedia "Linear A", tabella ideogrammi, aperta il 2026-12-10, e Schoep 2002 (recensione, logogrammi di persone AB 100/102 VIR). Resta la cautela rebus di Montecchi 2022. |

## Contenuto (57 voci)

| Sezione | Voci | Cosa contiene |
|---|---|---|
| periodo | 4 | Cronologia Manning 2012 (b); Neopalaziale c. 1700–1470 (b); disaccordo cronologico alta/bassa (b); Lineare A in uso c. 1800–1450 a.C. (b); contesto datato di Cnosso 1700–1450 a.C. (a, scettro, fuori corpus) |
| corpus | 1 | 1.712 tavolette, 7.984 unità, 11.025 token, 62 siti; trascrizioni GORILA via lineara.xyz |
| siti | 7 | HT 1.103, KH 227, PH 66, KN 56, ZA 52; più MA Malia e KO Kommos (tavolette nel nostro corpus "non noto") |
| tipi di oggetto | 5 | Tavoletta, roundel, tavola libatoria in pietra, oggetto iscritto Z, nodulo/sigillatura; definizioni strutturali; funzioni per tipo di oggetto a livello (b), mai per singola tavoletta |
| contesti strutturali | 6 | OGGETTO_Z 198, ROUNDEL_W 1.054, PAGINA_TOTALE 35, PAGINA_MERCE 94, PAGINA_PAROLA 196, ALTRO 135 (conteggi riportati, non ricontati qui) |
| merci | 5 | GRA 66, VIN 65, VIR 38, OLIV 27, OLE 26 unità logogramma (algoritmo 15) |
| altri logogrammi | 6 | OVIS *21, CAP *22, BOS *23, SUS *85, CYP *303, TELA *54 — attestati in Lineare A, conteggio nel nostro corpus non verificato qui |
| frazioni | 13 | Consensus J=1/2, E=1/4, F=1/8, JE=3/4; proposta Corazza B/D/K/L2/L3/L4/L6; tentativo H=1/16, A=1/24 |
| palazzi | 2 | Sei centri palaziali UNESCO 2025 (Knossos, Phaistos, Malia, Zakros, Zominthos, Kydonia); ipotesi del dominio di Cnosso dopo il 1700 a.C. (b) |
| amministrazione | 2 | Economia redistributiva palaziale; scrittura Lineare A (oltre 300 segni, nucleo di circa 90, 4 categorie) |
| commercio | 2 | Rete marittima (Cicladi, Grecia, Cipro, Levante, Egitto, Anatolia); porti Zakros, Kommos, Malia (porto incerto) |
| religione | 3 | Santuari di vetta (Petsofas); tavole libatorie (circa 1.000 in 27 siti, 41 con Lineare A); limite: religione nota solo da archeologia e iconografia, non da testi leggibili |
| fonti usate | 31 | Elenco completo in `minoan_imprint.json` |

Dettagli che contano:

- **Merci:** le glosse sono convenzionali latine da Lineare B, non parole
  decifrate in Lineare A. OLIV = AB122 è confermata da Pierini 2025;
  VIN e VIR portano la cautela di Montecchi 2022 (usi rebus: un
  logogramma isolato può essere uso fonetico, non merce).
- **Frazioni:** D=1/6 è proposta Corazza 2021, contestata da Montecchi
  2013 e Krawiec 2026 (D=1/3): due proposte peer-reviewed contro una,
  il default del progetto è la posizione minoritaria. K=1/10 è
  contestato da Montecchi 2013 (K=1/16).
- **Commercio:** esportazioni olio, vino, ceramica, tessuti, lana, oli
  profumati; importazioni rame da Cipro, stagno, oro, argento, avorio;
  Creta non ha rame né stagno in quantità significativa. Egitto: i
  Cretesi sono i Keftiu dei testi egiziani.
- **Religione:** nessuna affermazione su singole divinità o riti.
  La traduzione proposta di IO Za 2 (Schumann 2026, preprint, via
  stampa secondaria) non è usata: non è peer-reviewed.

## Cosa resta "non noto" (7 occorrenze)

- Nome antico di Haghia Triada: "da-wo" proposto, non confermato.
- Identificazione KH = Kydonia: proposta, non certezza.
- Tavolette nel nostro corpus per MA Malia e KO Kommos: non verificate
  qui.
- Conteggio nel nostro corpus per gli altri logogrammi (OVIS, CAP, BOS,
  SUS, CYP, TELA): non verificato qui.
- Funzioni di singole tavolette, roundels o tavole: non attribuite.
- Legature A518/A587 e logogrammi di spezie: non censiti, solo leva
  futura (Pierini 2025; Salgarella et al. 2025).
- NI / AB030 come merce: non verificata, esclusa.
- Frazioni W, X, Y e altre lettere: non valorizzate.
- Qualsiasi affermazione sulla lingua, sul significato delle parole
  o sulla decifrazione: fuori ambito (`RESEARCH.md` §1).
- Lo scettro di Cnosso (KN Zg 57–58, circa 119 segni): fuori dal
  corpus, citato solo come limite esterno.

## Limiti

- Questo è un riferimento statico, non un modello: nessuna voce viene
  appresa, aggiornata o usata per addestrare nulla. Non è collegato a
  codice, API o UI (nessun altro file è stato modificato).
- Wikipedia e le fonti secondarie web sono (b), non (a): vanno
  incrociate prima di citare in pubblicazione. Le date assolute sono
  contestate (cronologia alta contro bassa): entrambe le versioni sono
  registrate.
- I conteggi dei contesti strutturali (OGGETTO_Z ecc.) sono riportati
  dal riconoscimento contestuale e non ricontati qui; la loro unità di
  misura non è ridefinita in `RESEARCH.md`.
- I conteggi di documenti per sito da Wikipedia e World History
  Encyclopedia (es. Festo 61 oggetti, Zakros 591 documenti) sono
  conteggi di documenti/oggetti, non di tavolette del nostro corpus:
  non vanno confusi con i conteggi del corpus (HT 1.103, KH 227,
  PH 66, KN 56, ZA 52 tavolette).
- Se una fonte citata qui viene corretta o smentita, il file va
  corretto a mano con la nuova fonte: non si auto-aggiorna.

## Come si verifica

Ogni voce di `minoan_imprint.json` ha `fonte` e `livello`. Per
verificarla: aprire la fonte citata (URL in `fonti_usate`) e controllare
che il valore riportato sia quello della fonte. Validità del file JSON:
`python3 -c "import json; json.load(open('minoan_imprint.json'))"`.
