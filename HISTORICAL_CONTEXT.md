# Knossos Algorithm — Contesto storico generale della civiltà minoica

Data: 2026-12-10. Solo locale. Nessun deploy, nessuna pubblicazione.

## Ambito: solo storia, niente sistema di scrittura

Questo file analizza **solo il contesto storico generale** della civiltà
minoica: cronologia, palazzi e centri, società e politica, economia e
commercio, religione e santuari, fine della civiltà palaziale.

**Escluso esplicitamente:** il sistema di scrittura (segni, glosse,
frazioni, trascrizioni, decifrazione), il ML e gli algoritmi di analisi
dei testi. Le sezioni di `minoan_imprint.json` su merci, frazioni,
contesti strutturali e tipi di oggetto iscritto restano invariate e non
sono toccate da questa analisi. La parola "scrittura" non compare in
nessuna voce della nuova sezione `contesto_storico_generale`.

Il file dati è `minoan_imprint.json`, sezione `contesto_storico_generale`:
**26 voci**, 6 temi, ognuna con fonte attendibile e livello. Funzione
deterministica n. 20 `historical_context` in `advanced_algorithms.py`,
endpoint `GET /api/advanced/historical-context` (filtro `?tema=`) e
`GET /api/advanced/historical-context/summary`, sezione UI
`sec-historical-context`.

## Metodo e fonti attendibili

Solo fonti attendibili, verificate aprendo le pagine il 2026-12-10:

- **UNESCO** — Minoan Palatial Centres, proprietà 1733, iscritti 2025,
  criteri (ii), (iii), (iv), (vi): pagina ufficiale
  https://whc.unesco.org/en/list/1733/ **aperta e letta**.
- **Oxford Handbook of the Bronze Age Aegean** (Cline ed., Oxford
  University Press) — Nakassis, Galaty e Parkinson 2010, cap. 18,
  "State and Society" (PDF UT Austin aperto via ricerca); Schoep 2012,
  "Crete", pp. 113-125 (metadati verificati via ricerca; testo a
  pagamento, non aperto integralmente); Manning 2010, cap. 34
  (riassunto verificato).
- **Antiquity** — Manning et al. 2014, "Dating the Thera (Santorini)
  eruption", Antiquity 88, 1164-1179 (testo via Academia.edu).
- **Riviste peer-reviewed** — Peatfield 1983, Annual of the British
  School at Athens 78, 273-279, DOI 10.1017/S0068245400019729;
  Peatfield 1992, Cambridge Archaeological Journal 2(1), 59-87;
  Shaw 2019, International Journal of Nautical Archaeology 48.1,
  85-102, DOI 10.1111/1095-9270.12328.
- **Atti di convegno** — Sakellarakis e Panagiotopoulos 2006, "Minoan
  Zominthos", Rethymnon, pp. 47-75.
- **Istituzioni** — Swedish Institute at Athens, "Kastelli hill,
  Chania (1969-2014)".
- **World History Encyclopedia** — "Minoan Civilization", usata solo
  incrociata con UNESCO per l'arco cronologico e i sei centri; il suo
  livello è (b), non (a).
- **Khan Academy / Smarthistory** — "Knossos", sintesi didattica,
  usata solo per il periodo postpalaziale, incrociata con UNESCO;
  livello (b).

Wikipedia **non** è usata come fonte di nessun fatto in questa sezione:
dove una voce era già in `minoan_imprint.json` da Wikipedia (livello
(b)), qui è stata sostituita o confermata da una fonte attendibile
oppure marcata (b) con la fonte attendibile citata. Ogni voce del file
dati ha `fonte`, `livello` e, dove presente, `url` o `doi`.

Livelli (quadro `ml/EVALUATION_FRAMEWORK.md`):

- **(a) corroborato** — fonte primaria/istituzionale o accordo tra
  fonti indipendenti (UNESCO; Oxford Handbook; riviste peer-reviewed).
- **(b) compatibile ma non provato** — coerente con i dati, senza
  conferma indipendente, o interpretazione di un autore.
- **(c) non supportato / inconcludente** — nessuna voce di questa
  sezione è (c); le voci (c) restano fuori.

## 1. Cronologia (4 voci)

La civiltà minoica fiorisce per circa due millenni, 2800-1100 a.C.
(UNESCO, livello (a)). Evans la divise in Early, Middle e Late Minoan
(EM c. 3100-2100, MM c. 2100-1700, LM c. 1700-1100); lo schema
palaziale (Platon) usa Prepalaziale (prima del 1900), Protopalaziale
(c. 1900-1700), Neopalaziale (c. 1700-1450) e Postpalaziale
(c. 1450-1100). Entrambi sono convenzioni, non date assolute certe.

Il Neopalaziale è datato ca. 1725-1500 a.C. (MM III-LM IB) da Nakassis
et al. 2010 e c. 1700-1470 da Manning 2012: **disaccordo registrato**,
differenza di circa 25-30 anni, nessuna scelta fatta qui.

L'eruzione di Thera, fine di LM IA, è il nodo cronologico più
dibattuto: cronologia "alta" (radiocarbonio) nella seconda metà del
XVII sec. a.C., cronologia "bassa" (archeologica, sincronismi con
l'Egitto) nella seconda metà del XVI - inizio XV sec. a.C. Manning et
al. 2014 sostengono la cronologia alta; il dibattito resta aperto.
La data radiocarbonio più precisa citata, 1627-1600 a.C. (ramo di
ulivo di Therasia), è contestata da Cherubini et al. 2013.

Punto fermo: l'eruzione avvenne alla fine di LM IA e i palazzi furono
distrutti alla fine della fase successiva, LM IB; l'idea che
l'eruzione abbia causato direttamente la caduta dei palazzi **non è
più sostenuta** (Manning 2010, cap. 34). Tra i due eventi passano
circa 50 anni (cronologia bassa) o circa 150 anni (cronologia alta).

## 2. Palazzi e centri (6 voci)

I sei centri palaziali UNESCO 2025 (proprietà 1733, criteri (ii),
(iii), (iv), (vi)): Knossos, Phaistos, Malia, Zakros, Zominthos,
Kydonia; datati 1900-1100 a.C. Erano poli amministrativi, economici,
religiosi e culturali, con corte centrale, magazzini, officine e
santuari; l'architettura (corti, sistemi di stoccaggio, impianti
idraulici) denota organizzazione sociale, politica e amministrativa
avanzata (UNESCO, livello (a)).

Knossos è il più grande; occupazione neolitica da c. 7000 a.C.; primi
palazzi c. 1900 a.C., ricostruiti c. 1700 a.C.; scavi di Arthur Evans
dal 1900, con ricostruzioni in cemento documentate e criticate
(UNESCO, Authenticity). Phaistos, Malia e Zakros: primi palazzi
intorno al 2000-1900 a.C., ricostruiti intorno al 1700 a.C.

Zominthos: altopiano a 1.187 m sulle pendici settentrionali del Monte
Ida, sulla via tra Knossos e la Grotta Idea; grande edificio
neopalaziale (oltre 1.600 m², oltre 100 stanze al piano terra, officina
di ceramica), abbandonato dopo un terremoto intorno al 1600 a.C.
(Sakellarakis e Panagiotopoulos 2006, atti; componente UNESCO 2025).

Kydonia: sotto la città vecchia di Chania, collina di Kastelli;
insediamento LM IA distrutto da incendio in LM IB (c. 1480-1425
a.C.); identificazione con la Kydonia delle fonti proposta, non certa;
l'estensione completa sotto la città moderna non è ancora determinata
(UNESCO, Integrity; Swedish Institute at Athens).

Kommos: città portuale sulla costa della piana di Messara, porto di
Festo e Haghia Triada; installazioni portuali con scivolo MM II e
edifici T e P con lunghe gallerie interpretate come rimessaggi per
navi (Shaw 2019, IJNA, livello (a) per l'articolo; l'interpretazione
come rimessaggi è plausibile, non certa). Scavi di Joseph e Maria
Shaw dal 1976 (University of Toronto).

## 3. Società e politica (4 voci)

Gli stati egei si formano dall'inizio dell'età del Bronzo Medio:
stati Protopalaziali (c. 1900-1725, MM IB-MM II) e Neopalaziali
(c. 1725-1500, MM III-LM IB) a Creta; territori di circa 1.500 km²,
insediamenti centrali di 20-100 ettari (Nakassis et al. 2010,
Oxford Handbook, livello (a) per i dati riportati).

Quanto fosse centralizzato il sistema è **contestato**: Evans propose
un unico sistema centralizzato sotto Cnosso; Schoep (2012) sostiene
un sistema più decentrato o "eterarchico", con più gruppi di élite
che controllavano magazzini e archivi sovrapposti, sulla base della
distribuzione degli archivi e delle diverse mani scribali. Nessuna
delle due posizioni è consenso.

Nakassis et al. 2010 leggono gli stati minoici come strategie
politiche "corporative" e orientate al gruppo — coesione, ideologie
che valorizzano conoscenza e rituale, finanziamento tramite
produzione e ridistribuzione di beni di sussistenza — diversi dagli
stati micenei, a strategia "di rete". È un quadro interpretativo
(Blanton et al. 1996), non un fatto osservato: livello (b).

Il rapporto tra i palazzi e la struttura di potere sull'isola **non
è chiaro** per mancanza di prove. C'è accordo generale che fino al
1700 a.C. i palazzi fossero indipendenti e che dopo siano venuti
sotto l'influenza di Cnosso, per la maggiore uniformità
architettonica: ipotesi con accordo generale, non fatto certo.

## 4. Economia e commercio (5 voci)

Economia redistributiva palaziale: il surplus agricolo (grano, olio
d'oliva, vino, lana) veniva raccolto dai villaggi, immagazzinato
centralmente nei magazzini con grandi pithoi e ridistribuito ad
artigiani, personale religioso e lavoratori. Lo stoccaggio era
esteso sia nei palazzi Protopalaziali sia in quelli Neopalaziali
(Nakassis et al. 2010; UNESCO criterio iv). Esisteva anche attività
economica fuori dal controllo dei palazzi: la ridistribuzione non
era totale.

Agricoltura, allevamento e commercio marittimo sono i sistemi
economici citati da UNESCO (criterio iii). Creta era un polo
centrale delle interazioni mediterranee (UNESCO criterio ii):
partner Cicladi, Grecia continentale, Cipro, Levante, Egitto,
Anatolia. Le esportazioni erano ceramica fine, olio, vino, tessuti,
lana e oli profumati; le importazioni, rame (soprattutto da Cipro)
e stagno, più oro, argento, avorio e pietre: Creta non ha rame né
stagno in quantità significativa. Le rotte esatte dello stagno sono
dibattute e non sono qui affermate.

Kommos era un porto internazionale: ceramiche da Grecia centrale,
Cicladi, Cipro, coste orientali del Mediterraneo ed Egitto; le
grandi strutture colonnate presso la spiaggia erano probabilmente
cantieri navali o magazzini (Shaw 2019; Shaw e Shaw 2006).

## 5. Religione e santuari (4 voci, solo archeologia)

Santuari di vetta: oltre 50 siti proposti in tutta Creta; circa 25
hanno reperti e topografia sufficientemente simili da giustificare
l'identificazione. Reperti tipici: figurine votive di argilla
(umani, animali, arti staccati) e ciottoli levigati dall'acqua;
legame con la pastorizia transumante (Peatfield 1983, BSA,
livello (a)).

Atsipadhes Korakias (Rethymnon): santuario rurale e povero, scavato
da Peatfield nel 1989, oltre 7.500 reperti registrati con
distribuzione spaziale. Controbilancia i santuari di élite legati ai
palazzi: il culto di vetta era anche risposta rituale al paesaggio
sfruttato da contadini e pastori, non pellegrinaggio remoto e arduo.
I santuari di vetta nacquero verso la fine dell'EM (c. 2300 a.C.),
circa 400 anni prima dei palazzi (Peatfield 1992, CAJ, livello (a)).

Monte Iouktas, a sud di Cnosso, è il santuario di vetta più grande,
ricco, costruito e longevo; Petsofas, sopra Palaikastro, fu il primo
identificato (Myres, 1903). Iouktas è atipico. Le grotte sacre
(Kamares sul Monte Ida, Psychro sull'altopiano di Lasithi, Grotta
Idea) ricevettero offerte per secoli; l'identificazione di Psychro
con la Grotta Dittea del mito è tradizionale, non scavata.

Limite (livello (a)): nomi di divinità, riti e credenze non sono
attestati da testi leggibili del periodo; ciò che si sa viene da
santuari, figurine, affreschi e oggetti rituali. Corna di
consacrazione, doppie asce, tori e alberi sacri ricorrono
nell'immaginario, ma il loro significato preciso resta incerto.
Nessuna affermazione su singole divinità o singoli riti è fatta qui.

## 6. Fine della civiltà palaziale (3 voci)

Alla fine di LM IB (c. 1450 a.C.) i palazzi — tranne Cnosso — furono
distrutti e in gran parte abbandonati. La causa resta dibattuta:
conquista micenea, rivolta interna o catastrofe naturale. Cnosso
continuò sotto amministrazione micenea fino a circa il 1375 a.C.
(livello (b)).

Periodo postpalaziale (LM II-IIIA, c. 1450-1370): Cnosso viene
ricostruita ma in modo diverso — niente più muratura in pietra
calcarea per l'esterno, nuove pareti interne, Sala del Trono
ridisegnata con i grifoni (Khan Academy / Smarthistory, incrociata
con UNESCO; livello (b)).

La civiltà palaziale si chiude nel postpalaziale: Cnosso viene
abbandonata come palazzo, la popolazione si ritira in siti rifugio
difendibili, e il crollo generalizzato dell'età del Bronzo intorno
al 1200 a.C. chiude il periodo. Arco complessivo 2800-1100 a.C.
(UNESCO, livello (a) per l'arco; livello (b) per il crollo come
chiusura, le cui cause sono dibattute e non sono qui affermate).

## Disaccordi registrati (entrambi)

1. **Cronologia alta/bassa** (Thera): radiocarbonio, seconda metà
   XVII sec. a.C. (Manning et al. 2014, a favore dell'alta) contro
   sincronismi archeologici/egiziani, seconda metà XVI - inizio XV
   sec. a.C.
2. **Date del Neopalaziale**: ca. 1725-1500 (Nakassis et al. 2010)
   contro c. 1700-1470 (Manning 2012).
3. **Centralizzazione**: Evans (unico sistema centralizzato sotto
   Cnosso) contro Schoep (sistema decentrato/eterarchico).
4. **Causa delle distruzioni LM IB**: conquista micenea, rivolta
   interna, catastrofe naturale — nessuna è consenso.
5. **Rotte dello stagno**: Anatolia, Vicino Oriente o più lontano —
   non affermate qui.

## Cosa resta non noto

- Nome antico di Haghia Triada ("da-wo" proposto, non confermato;
  già in `minoan_imprint.json`).
- Identificazione KH = Kydonia: proposta, non certezza.
- Estensione completa di Kydonia sotto Chania moderna (UNESCO).
- Funzioni di singole tavolette, roundels o tavole: non attribuite
  (fuori ambito di questa sezione, che è solo storia generale).
- Rotte esatte dello stagno; cause delle distruzioni LM IB; cause
  del crollo intorno al 1200 a.C.
- Nomi di divinità e significato preciso dei simboli religiosi.
- Qualsiasi affermazione sul sistema di scrittura: esclusa da
  questa sezione per decisione esplicita di Vincenzo.

## Limiti

- Questa è una sintesi di riferimento statico, non un modello:
  nessuna voce viene appresa o usata per addestrare nulla.
- Le voci (b) da World History Encyclopedia e Khan Academy sono
  incrociate con UNESCO o Oxford Handbook; vanno incrociate prima
  di citare in pubblicazione.
- Schoep 2012: metadati verificati, testo integrale non aperto
  (a pagamento).
- Sakellarakis e Panagiotopoulos 2006: atti di convegno, copia
  consultata via Scribd; le misure di Zominthos sono degli atti,
  non della pagina UNESCO.
- Se una fonte citata qui viene corretta o smentita, il file va
  corretto a mano con la nuova fonte: non si auto-aggiorna.

## Come si verifica

Ogni voce di `minoan_imprint.json`, sezione `contesto_storico_generale`,
ha `tema`, `voce`, `valore`, `fonte`, `livello`, `nota` e, dove presente,
`url` o `doi`. Per verificarla: aprire la fonte citata e controllare
che il valore riportato sia quello della fonte. Validità del file JSON:
`python3 -c "import json; json.load(open('minoan_imprint.json'))"`.
Controllo che la nuova sezione non contenga termini sul sistema di
scrittura: nessuna voce contiene "lineare", "segno", "glossa",
"frazione", "trascrizione" o "decifrazione" (verificato via script in
`check_all.py` §1f).
