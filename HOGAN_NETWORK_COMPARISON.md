# Confronto: rete di Hogan 2026 contro algoritmo 15 (rete siti-merci)

Data: 2026-12-10. Solo locale, nessuna modifica a `corpus.db`,
`corpus_snapshot_2026-12-09/`, `cross_corpus_2026-12-10/`,
`advanced_algorithms.py`, `main.py`, `static/index.html`,
`check_all.py`, `requirements.txt`, `vercel.json`, licenze, `ml/`.
Nessun deploy, nessuna pubblicazione. I numeri misurati del nostro
algoritmo 15 **non sono stati modificati**; le modifiche proposte
sono solo proposte, con cancello esplicito (§7), non applicate.

## 0. Risultato in una frase

**Il confronto diretto nodo per nodo non è possibile nella forma
in cui era stato proposto, perché le due "reti" non hanno gli
stessi nodi, gli stessi archi né lo stesso oggetto.** Hogan 2026
costruisce un grafo **entità–entità** (nodi = persone/luoghi
nominati + centro amministrativo implicito; archi = singole
"transazioni" ipotizzate, con merce e quantità come attributo
dell'arco). Il nostro algoritmo 15 costruisce un'aggregazione
**sito–merce** (coppie (sito, glossa) con conteggi, somme e mediane
delle quantità). Hogan **non pubblica** nel capitolo alcuna
aggregazione (sito, glossa), alcun totale di nodi/archi, alcuna
metrica di rete numerica (grado, centralità, comunità). Quindi
per le 36 coppie del nostro algoritmo 15 il conteggio di Hogan
è **"non riportato"** in 36 casi su 36 (§5). Ciò che il confronto
può fare — ed è stato fatto — è: (i) ricostruire con precisione
cosa fa Hogan, con pagine e tabelle; (ii) verificare dove i due
lavori si sovrappongono davvero (tavolette classificate, merci
negli esempi di lavoro, assiomi condivisi, frazioni); (iii)
elencare le differenze di definizione, corpus e metodo, e cosa
servirebbe per dirimerle. Questa è la conclusione onesta, non
un fallimento del confronto: i due oggetti sono diversi e vanno
presentati come tali, non come due misure della stessa cosa.

## 1. Fonti verificate

- **Capitolo Hogan 2026** — Robert Hogan, «Creating a network
  graph from the Linear A tablets», in Ester Salgarella e Vassilis
  Petrakis (eds.), *The Wor(l)ds of Linear A*, AURA Supplement 15,
  National and Kapodistrian University of Athens, 2026, **pp. 77–94**,
  open access **CC BY-NC-ND 4.0**. Volume:
  <https://epub.lib.uoa.gr/index.php/aura/article/view/2642>
  (pagina AURA; ISSN digitale 2732-9275, ISBN digitale
  978-618-5740-14-6). Testo integrale del capitolo **letto per
  intero** in questa sessione nel PDF del volume (copia specchio
  <https://blog.homemade.systems/articles/LinearANetworkGraphs.pdf>,
  4.505 righe di testo estratto; capitolo alle pp. 77–94 del
  volume, righe ~692–1872 dell'estratto). Tutte le citazioni di
  pagina sotto si riferiscono alla paginazione del volume.
- **Grafo interattivo Hogan** — <https://lineara.xyz/network/>
  (citato nel capitolo, Abstract p. 77 e § "Constructing a network
  graph", p. 89). Non aperto in questa sessione: il confronto
  riguarda il **capitolo**, come da compito; il grafo live è
  citato come fonte da verificare separatamente (§7, punto 4).
- **Dati del grafo Hogan** — file `transactions.js` nel repository
  `mwenge/lineara.xyz`, percorso `network/transactions.js`
  (citato a p. 92), e notebook di generazione
  `network/transactions/030 - Create Transactions.ipynb`
  (citato a p. 92). Il file live è stato **aperto in lettura** in
  questa sessione (URL raw GitHub, 52.956 righe) solo per
  confermarne l'esistenza e la struttura (voci per tavoletta con
  `transactions` e `words`, come nell'esempio HT121 a pp. 90–92);
  **i totali di nodi/archi non sono stati contati da quel file in
  questo compito** e non sono riportati qui come risultati di
  Hogan — il capitolo non li riporta e il file live può differire
  dalla versione del capitolo per data e contenuto.
- **Nostro algoritmo 15** — funzione
  `advanced_algorithms.site_commodity_network`, report
  `ALGORITHM_EXPANSION_REPORT.md` §15, endpoint
  `GET /api/advanced/site-commodity`. I 36 valori della tabella
  §5 sono stati **ricalcolati in questa sessione** eseguendo la
  funzione sullo stesso `corpus.db` (snapshot 2026-12-09,
  1.712 tavolette reali) e coincidono con i valori del report,
  salvo la correzione di trascrizione segnalata in §6 (HT/VIR).
- **Corpus nostro** — snapshot `corpus_snapshot_2026-12-09/
  LinearAInscriptions.js`, SHA-256 `9a14cc30…`, 1.722 record,
  1.712 tavolette importate, 7.984 unità, 11.025 token, 62 siti.

## 2. Cosa fa Hogan 2026 (con pagine)

### 2.1 Scopo dichiarato

Abstract (p. 77) e Introduzione (pp. 77–78): costruire un grafo
di rete interattivo (<https://lineara.xyz/network/>) basato sulle
tavolette di Lineare A, proponendo una **classificazione delle
tavolette secondo il tipo di "transazione"** che ciascuna
registrerebbe. L'interpretazione si basa su una serie di pattern
sintattici e strutture comuni condivise dalle tavolette tra siti.
Scopo principale dichiarato (p. 78): "demonstrate how certain
assumptions about the nature of the recorded 'transactions' can
be used to construct a graphic representation of this material"
— non dimostrare un'attività economica minoica. Osservazioni
finali (p. 94): "the purpose of this graph is not for me to make
inferences about Minoan economic activity, but to allow the
reader to explore it for themselves". La classificazione è
dichiarata **provvisoria** ("provisional", pp. 77–78, 92–94) e
"a castle built on sand" (p. 94).

### 2.2 Nodi

I nodi sono **entità**: gruppi di segni interpretati come nomi di
persone o luoghi, più il centro amministrativo implicito,
designato nel grafo come "Haghia Triada Magazine" (e analoghi
per gli altri siti; l'esempio HT121 a pp. 90–92 usa
"Haghia Triada Magazine" come mittente). Definizione (p. 89):
vis-network richiede "a database of nodes (entities) with
'transactions' as the edges between the nodes". I nodi sono
colorati per sito (Fig. 4.15, pp. 89–90: Haghia Triada blu,
Zakros giallo, Khania rosa, Tylissos viola, Arkhanes verde,
Petras rosso). **I siti non sono nodi; le merci non sono nodi.**
Un'entità può comparire come nodo in più tavolette e più siti
non sono distinti come nodi: il sito è un attributo/colore del
nodo, non un nodo.

### 2.3 Archi

Un arco = una singola "transazione" tra due nodi, per una
specifica merce e quantità. Definizione (pp. 92–93): "Each
combination of commodityID and transactionID will constitute a
unique edge between the two nodes associated with that
transaction. In the above example there are 5 edges between the
administrative center (the 'Haghia Triada Magazine') and the
entity SA-RA₂." Quindi **una stessa coppia di nodi può avere
più archi paralleli**, uno per merce (HT121, transazione
HT121-2: 5 archi verso SA-RA₂, uno per GRA, OLE, NI, VIN, *23m).
Ogni arco è annotato con merce e valore (p. 92). I termini
"sender"/"recipient" sono dichiarati **convenzionali**: "we are
not presenting a directed graph and do not have a strong
hypothesis on which direction the commodities are flowing"
(p. 92). Il grafo è quindi **non orientato** ai fini
dell'interpretazione, anche se i dati registrano un mittente e
un destinatario. L'idea stessa che le merci si muovano (anziché
essere registrate come giacenza) è dichiarata **ipotesi di
lavoro** (p. 92).

### 2.4 Metodo di classificazione (i tipi di "transazione")

Hogan classifica le tavolette in tipi sintattici, con approccio
simile a Palmer 1995 e Schoep 2001/2002, ma con enfasi su entità
e merci (p. 78). Assioma di lavoro (p. 78): i gruppi di segni
("parole") denotano nomi di persone o luoghi; gli "ideogrammi"
o "logogrammi" (segni isolati seguiti da numerali o frazioni)
rappresentano merci. I tipi, con pagine e conteggi delle liste
(contati in questa sessione dalle liste del capitolo; vedi §3):

| Tipo (nome Hogan) | Pp. | Tavolette elencate |
|---|---:|---:|
| Entity List | 78–79 | 16 |
| Transfer List | 80–81 | 50 |
| Single-Commodity Transfer List | 82–83 | 8 |
| Multiple-Commodity Inter-Entity Transfer List | 84–85 | 23 |
| Single-Commodity Inter-Entity Transfer List (merce non nominata) | 85–86 | 16 |
| Single Named Commodity Inter-Entity Transfer List | 87–88 | 20 |
| Strutture complesse (discusse singolarmente) | 88 | 5 (HT87, HT117a, HT88, HT96a, TY2) |
| Troppo frammentarie per classificare | 88–89 | 54 |

Totale voci nelle liste: 192; **tavolette distinte menzionate:
183**; classificate nei 6 tipi principali: **127 distinte**
(le liste si sovrappongono: HT108, HT125b, HT91, KH7a, HT20,
HT26a, HT117a, HT88 e HT3 compaiono in due liste). Dettaglio:
Entity List 16 (HT 9, PE 1, ZA 6); Transfer List 50 (ARKH 3,
HT 35, KH 5, KNZb 1, TY 2, ZA 5 — il conteggio HT è 35, non
36 come una lettura frettolosa potrebbe dare); Single-Commodity
8 (HT 7, KH 1); Multiple-Commodity Inter-Entity 23 (HT 19,
KH 1, PE 1, ZA 2); Single-Commodity Inter-Entity 16 (tutte HT);
Single Named Commodity Inter-Entity 20 (ARKH 1, HT 15, ZA 4).

Esempi di lavoro (tabelle con letture complete): ZA14
(Entity List, Tab. 4.1, p. 79); HT121 (Transfer List, Tab. 4.2,
p. 80: KI-RI-TA₂ → ole+QE+DI 10; SA-RA₂ → gra 5, NI 2, ole 4,
vin 3, *23m 3); KH11 (Transfer List, Tab. 4.3, pp. 80–81:
tre transfer a A-DU, A-TO-*349-TO-I, A-TA-*350; frazioni
"as suggested by Corazza et al. (2021)"); HT8a
(Single-Commodity, Tab. 4.4, p. 82: ole+KI 10 a JE-DI e ad
altre 6 entità); HT19 (Tab. 4.5, pp. 82–83: vin 30 a
RA-*164-TI, SA-RO 5½, DU-ME-DI 43½); HT114a
(Multiple-Commodity Inter-Entity, Tab. 4.6, p. 84:
KI-RI-TA₂ → SA-RA₂, gra 10, ole 7, NI 1, vin 1, *23m 3);
HT1 (Single-Commodity Inter-Entity, Tab. 4.7, p. 85:
QE-RA₂-U → KI-RO 197, ZU-SU 70, DI-DI-ZA-KE 52,
KU-PA₃-NU 109, A-RA-NA-RE 105 — merce non specificata);
HT13 (Single Named Commodity, Tab. 4.8, pp. 86–87:
KA-U-DE-TA → vin, RE-ZA 5½, TE-TU 56, TE-KI 27½,
KU-ZU-NI 18, DA-SI-*118 19, I-DU-NE-SI 5, KU-RO 130½);
HT115a (Tab. 4.9, p. 87: due transfer di gra *22m; frazioni
"as suggested by Corazza et al. (2020)" — anno 2020 nel
capitolo, contro 2021 dell'articolo in rivista: discrepanza
di citazione, vedi §6); HT88 (complessa, Tab. 4.10, p. 88:
vir+KA 20, RE-ZA 6, NI + KI-KI-NA 7, KI-RO → KU-PA₃-PA₃ 1
e altri, KU-RO 6).

### 2.5 Metriche di rete: nessuna metrica numerica

Nel capitolo **non c'è alcuna metrica di rete quantitativa**:
nessun totale di nodi, nessun totale di archi, nessun grado
medio o massimo, nessuna centralità (degree, betweenness,
closeness, eigenvector), nessuna rilevazione di comunità, nessuna
distribuzione dei gradi, nessun coefficiente di clustering.
Le uniche osservazioni sul grafo (pp. 93–94) sono qualitative:

- il grafo è dominato dai nodi di Haghia Triada (HT);
- più prominenti i trasferimenti tra il centro amministrativo HT
  ("Haghia Triada Magazine") e altre entità;
- "a large tangle of connections" tra nodi HT che non coinvolgono
  il centro amministrativo, basata sulle Inter-Entity Transfer
  List;
- nodi "much more connected than others": **SA-RA₂, KA-RA,
  A-SI-JA-KA, A-DU** — senza alcun numero di grado;
- molti nodi HT hanno più di un arco;
- Fig. 4.16 (p. 94): dettaglio dei nodi che collegano Haghia
  Triada con Tylissos e Khania.

Hogan stesso avverte (p. 93) che l'alta connessione di A-DU
"may also suggest that they are not entities but words with a
specific administrative meaning or function, such as
'transaction' vocabulary. A-DU, for example, has been proposed
as a word meaning 'assessment' (Younger 2024…)". Livello: (b)
per ogni osservazione sul grafo; (c) per qualsiasi inferenza
economica, che Hogan esplicitamente non fa.

### 2.6 Corpus usato da Hogan

Il capitolo **non dichiara** il numero totale di tavolette del
corpus, né la versione/data dei dati, né il numero di tavolette
classificate in totale. Dichiara invece (p. 77): focus sulle
tavolette **page-shaped** (il tipo dominante, soprattutto LM IB,
c. 1500–1450 a.C.). Dichiara due conteggi di sito (p. 79):
Zakros 33 tavolette, Haghia Triada "c. 140" — numeri che si
riferiscono alle tavolette trovate in ciascun sito secondo la
letteratura citata, non al corpus del grafo. Le liste di §2.4
menzionano 183 tavolette distinte (incluse 54 troppo
frammentarie per classificare): questo è un limite inferiore
delle tavolette considerate, non un totale dichiarato. La fonte
dei dati è il dataset lineara.xyz di Hogan stesso (il grafo è
costruito dai file `transactions.js` generati da un programma
Python che "made an informed guess" per ciascuna tavoletta,
p. 92, con revisione e correzione manuale di ogni voce prima
della fusione in `transactions.js`). **Versione/data del dataset
non dichiarata nel capitolo.** Il nostro corpus è invece
dichiarato: snapshot 2026-12-09, 1.712 tavolette, SHA-256
`9a14cc30…`.

### 2.7 Merci usate da Hogan

Hogan usa un inventario di merci **più ampio** del nostro e
con forme composte. Nelle tabelle di lavoro compaiono, tra
altre: GRA, VIN, VIR, OLIV (solo come dato in
`transactions.js`, non in una tabella del capitolo), OLE,
**NI** (fichi, AB030 — che il nostro progetto **non** tratta
come glossa verificata: AB030 = NI non verificata, esclusa
dall'audit logogrammi), **CYP** (cipresso), ***301, *306,
*308, *23m, *22m, *348**, **SU**, e forme **legate/composte**:
ole+KI, ole+QE+DI, vir+KA, *307+*387-GRA+QE (esempio
HT36 in `transactions.js`). Le frazioni sono valorizzate
secondo Corazza et al. 2021 (KH11, Tab. 4.3; HT115a cita
"Corazza et al. (2020)"). Le quantità con frazioni sono
incluse nelle transazioni (es. HT19: 5½, 43½; HT13:
130½). Il nostro algoritmo 15, al contrario, somma solo le
quantità valorizzate ed esclude le frazioni non valorizzate
(§4).

### 2.8 Limiti dichiarati da Hogan

- Classificazione provvisoria (pp. 77–78, 92–94).
- Assiomi di lavoro: parole = nomi di persone/luoghi;
  logogrammi = merci (p. 78); movimento di merci tra entità
  anziché giacenza (p. 92).
- "Transfer List" come trasferimento tra centro amministrativo
  ed entità nominata è un'ipotesi di lavoro (p. 80).
- Inter-Entity Transfer List: la preferenza per il trasferimento
  tra due terzi è dichiarata **soggettiva** ("Our basis for this
  preference is subjective", p. 83).
- Il grafo "cannot reflect the viewpoint of someone who does not
  accept such axioms" (p. 93); l'esercizio è "partial rather
  than impartial" (p. 93).
- Scopo esplorativo, non inferenziale (p. 94).

## 3. Cosa fa il nostro algoritmo 15 (riepilogo verificato)

Funzione `site_commodity_network`, `ALGORITHM_EXPANSION_REPORT.md`
§15, endpoint `GET /api/advanced/site-commodity`.

- **Unità di analisi:** la coppia (sito, glossa) per ogni unità
  logogramma con glossa verificata (GRA, VIN, VIR, OLIV, OLE).
  **36 coppie**, **222 unità** (GRA 66, VIN 65, VIR 38, OLIV 27,
  OLE 26). Distribuzione per sito: HT 132 (59,5%), KH 26, ZA 18,
  KN 9, PH 8, ARKH 9, SY 2, PK 3, PE 6, e altre con 1 unità
  (TH, TY, PYR, CR, HTW, ARG — vedi §5).
- **Quantità:** per ogni logogramma, la quantità immediatamente
  seguente (prima unità non-divisore). Somma e mediana **solo
  sulle quantità valorizzate**; quantità con frazioni non
  valorizzate contate a parte e mai sommate; quantità assenti e
  lacune subito dopo contate a parte. Totali parziali per
  difetto, mai stimati.
- **Cosa non fa:** non classifica le tavolette per tipo di
  transazione; non distingue mittente/destinatario; non crea
  archi tra entità; non usa i nomi (gruppi di segni) come nodi;
  non somma quantità tra tavolette diverse se non per
  (sito, glossa); non interpreta la concentrazione come
  specializzazione (livello (b)).
- **Livello:** (a) per i conteggi, (b) per ogni interpretazione
  funzionale.

## 4. Differenze di definizione, corpus e metodo

| Aspetto | Hogan 2026 | Algoritmo 15 nostro | Tipo di differenza |
|---|---|---|---|
| Nodi | Entità nominate (gruppi di segni) + centro amministrativo implicito ("… Magazine") | Siti (HT, KH, …) e merci (GRA, VIN, …) come due insiemi di un'aggregazione bipartita | **Definizione** |
| Archi | Una "transazione" per merce+quantità tra due entità; archi paralleli possibili (HT121-2: 5 archi verso SA-RA₂) | Nessun arco tra entità; la "rete" è la tabella delle 36 coppie (sito, glossa) con conteggi e somme | **Definizione / metodo** |
| Merci come | Attributo dell'arco (commodityID + quantity per transactionID) | Una dimensione dell'aggregazione (la glossa) | **Definizione** |
| Merci incluse | Inventario ampio: GRA, VIN, VIR, OLIV, OLE, NI, CYP, *301, *306, *308, *23m, *22m, *348, SU, e forme legate (ole+KI, ole+QE+DI, vir+KA, *307+*387-GRA+QE) | Solo 5 glosse verificate: GRA, VIN, VIR, OLIV, OLE; forme legate non contate come glossa nuda | **Definizione** |
| NI (AB030) | Merce (fichi) nelle transazioni (es. HT121 NI 2, HT114a NI 1) | Esclusa: AB030 = NI non verificata come FIC; non è tra le 5 glosse verificate | **Definizione** |
| Quantità e frazioni | Frazioni valorizzate secondo Corazza et al. 2021 e incluse (es. 5½, 130½) | Somma/mediana solo su quantità valorizzate; frazioni non valorizzate escluse e contate a parte | **Metodo** |
| Direzione | Non orientato (sender/recipient convenzionali, p. 92) | Non applicabile (nessun arco) | — |
| Metriche di rete | Nessuna metrica numerica nel capitolo (solo osservazioni qualitative, pp. 93–94) | Nessuna metrica di rete (gradi, centralità) — è un'aggregazione, non un grafo di entità | **Metodo** (entrambi: nessuna metrica) |
| Corpus | Tavolette page-shaped, LM IB; N totale non dichiarato; 183 tavolette distinte menzionate nelle liste (127 classificate + 54 frammentarie + complesse); versione/data del dataset non dichiarata | Tutte le tavolette dello snapshot 2026-12-09: 1.712 tavolette, 62 siti, SHA-256 `9a14cc30…` | **Corpus** |
| Classificazione tavolette | 6 tipi di "transazione" + complesse + frammentarie (§2.4) | Nessuna classificazione per tipo di transazione | **Metodo** |
| Interpretazione | Transazioni ipotizzate tra entità; scopo esplorativo, classificazione provvisoria | Nessuna ipotesi di transazione; conteggi descrittivi | **Metodo** |
| Riproducibilità | Programma Python che "made an informed guess" + revisione manuale di ogni voce (p. 92); file `transactions.js` | Funzione deterministica su `corpus.db`, self-test, `./check.sh` | **Metodo** |

**Conseguenza:** un arco di Hogan (es. "Haghia Triada Magazine →
SA-RA₂, GRA 5, HT121") corrisponde, nel nostro algoritmo 15,
a **un'unità** nella cella HT/GRA (che ne conta 46 su 36
tavolette, totale 2.983). Ma la corrispondenza è solo a livello
di unità: Hogan registra anche chi (mittente/destinatario) e in
quale tipo di transazione, noi registriamo solo dove (sito) e
cosa (glossa) e quanto (quantità valorizzata). Viceversa, una
cella nostra (es. HT/VIR, 25 unità) non corrisponde a un insieme
definito di archi di Hogan, perché Hogan non aggrega per sito
e perché le sue merci includono forme legate (vir+KA) che noi
non contiamo come VIR nudo.

## 5. Tabella di confronto per le 36 coppie (sito, glossa)

Legenda: **Conteggio nostro** = ricalcolato in questa sessione
dalla funzione `site_commodity_network` (tavolette / unità /
totale quantità valorizzate / mediana; "—" = totale nullo:
nessuna quantità valorizzata). **Conteggio Hogan** =
**non riportato** per tutte le 36 coppie: il capitolo non
pubblica alcuna aggregazione (sito, glossa). **Riscontro
indiretto** = la merce compare in una tabella di lavoro del
capitolo su una tavoletta di quel sito (con riferimento di
pagina/tabella); "nessuno" = nessuna tabella di lavoro del
capitolo mostra quella merce su una tavoletta di quel sito
(le liste di classificazione menzionano le tavolette, ma non
le merci). **Esito** = accordo/disaccordo non valutabile in
forma aggregata; si registra solo il riscontro indiretto.

| # | Coppia (sito, glossa) | Nostro: tav. / unità / totale / mediana | Hogan: conteggio (sito, glossa) | Riscontro indiretto nel capitolo | Esito |
|---:|---|---|---|---|---|
| 1 | HT/GRA | 36 / 46 / 2.983 / 20 | non riportato | Sì — HT121, Tab. 4.2, p. 80: gra 5 a SA-RA₂; HT114a, Tab. 4.6, p. 84: gra 10 | non valutabile in aggregato; esempio coerente |
| 2 | HT/VIN | 26 / 32 / 861/4 (= 215¼) / 6 | non riportato | Sì — HT121, Tab. 4.2, p. 80: vin 3; HT19, Tab. 4.5, pp. 82–83: vin 30; HT13, Tab. 4.8, pp. 86–87: vin (quantità per entità, totale ku-ro 130½) | non valutabile in aggregato; esempi coerenti |
| 3 | HT/VIR | 21 / 25 / 6.425/8 (= 803⅛) / 42 | non riportato | Sì, forma legata — HT88, Tab. 4.10, p. 88: vir+KA 20 (non VIR nudo) | non valutabile in aggregato; la forma è legata, noi contiamo solo VIR nudo |
| 4 | HT/OLE | 13 / 13 / 53 / 7 | non riportato | Sì — HT114a, Tab. 4.6, p. 84: ole 7; HT121, Tab. 4.2, p. 80: ole+QE+DI 10 (forma legata) e ole 4 | non valutabile in aggregato; esempi coerenti (uno legato) |
| 5 | HT/OLIV | 11 / 16 / 533/2 (= 266½) / 27/2 (= 13½) | non riportato | Nessuno — nessuna tabella di lavoro del capitolo mostra OLIV; HT123+124a è classificata Transfer List (p. 81) ma la merce non è riportata nel capitolo (OLIV 31 compare solo nel file `transactions.js` live, fuori dal capitolo) | non valutabile |
| 6 | KH/GRA | 6 / 8 / 102 / 1 | non riportato | Nessuno — KH11, Tab. 4.3, pp. 80–81, non contiene GRA | non valutabile |
| 7 | KH/VIN | 6 / 7 / 3 / 3 | non riportato | Sì — KH11, Tab. 4.3, pp. 80–81: vin 3 (due volte, in due transfer) | non valutabile in aggregato; esempio coerente |
| 8 | KH/VIR | 6 / 7 / 210 / 60 | non riportato | Nessuno | non valutabile |
| 9 | PH/VIN | 6 / 6 / 11/2 (= 5½) / 2 | non riportato | Nessuno — nessuna tabella di lavoro del capitolo per PH | non valutabile |
| 10 | ZA/VIN | 6 / 9 / 218 / 35/2 (= 17½) | non riportato | Nessuno — ZA14, Tab. 4.1, p. 79, è una Entity List senza merci | non valutabile |
| 11 | KN/VIN | 4 / 4 / 17 / 17 | non riportato | Nessuno — nessuna tabella di lavoro del capitolo per KN (KNZb35 è solo elencata, p. 81) | non valutabile |
| 12 | ZA/OLIV | 4 / 6 / 113/4 (= 28¼) / 2 | non riportato | Nessuno | non valutabile |
| 13 | ARKH/GRA | 3 / 5 / 60 / 19/2 (= 9½) | non riportato | Nessuno — ARKH3a/3b/5 solo elencate (p. 81), ARKH2 solo elencata (p. 87) | non valutabile |
| 14 | ZA/GRA | 3 / 3 / 47 / 47 | non riportato | Nessuno | non valutabile |
| 15 | KH/OLE | 2 / 4 / 11 / 11 | non riportato | Nessuno | non valutabile |
| 16 | KN/GRA | 2 / 3 / — / — | non riportato | Nessuno | non valutabile |
| 17 | PE/OLE | 2 / 2 / — / — | non riportato | Nessuno — PE1 e PE2 solo elencate (pp. 79, 85) | non valutabile |
| 18 | PE/VIR | 2 / 3 / 122 / 61 | non riportato | Nessuno | non valutabile |
| 19 | PH/VIR | 2 / 2 / 11 / 11 | non riportato | Nessuno | non valutabile |
| 20 | PK/VIN | 2 / 3 / — / — | non riportato | Nessuno — PK3 solo elencata tra le frammentarie (p. 89) | non valutabile |
| 21 | TH/OLE | 2 / 2 / — / — | non riportato | Nessuno — nessuna tabella di lavoro del capitolo per TH | non valutabile |
| 22 | ARG/VIN | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 23 | ARKH/OLE | 1 / 2 / 4 / 4 | non riportato | Nessuno | non valutabile |
| 24 | ARKH/OLIV | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 25 | ARKH/VIN | 1 / 1 / 1 / 1 | non riportato | Nessuno | non valutabile |
| 26 | CR/VIN | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 27 | HTW/OLIV | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 28 | KN/OLE | 1 / 1 / 100 / 100 | non riportato | Nessuno | non valutabile |
| 29 | KN/OLIV | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 30 | PE/GRA | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 31 | PYR/VIN | 1 / 1 / 90 / 90 | non riportato | Nessuno | non valutabile |
| 32 | SY/OLE | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 33 | SY/OLIV | 1 / 1 / 1 / 1 | non riportato | Nessuno | non valutabile |
| 34 | TY/OLE | 1 / 1 / — / — | non riportato | Nessuno — TY3a/3b solo elencate (p. 81), TY2 discussa come complessa (p. 88) senza tabella di merci | non valutabile |
| 35 | TY/OLIV | 1 / 1 / — / — | non riportato | Nessuno | non valutabile |
| 36 | TY/VIR | 1 / 1 / 84 / 84 | non riportato | Nessuno | non valutabile |

**Riepilogo della tabella:** 36 coppie; Hogan "non riportato"
36/36; riscontro indiretto in una tabella di lavoro del
capitolo: 6/36 (HT/GRA, HT/VIN, HT/VIR in forma legata,
HT/OLE, KH/VIN, e — con riserva — HT/OLIV solo via file live,
non via capitolo); nessun disaccordo numerico rilevato, perché
nessun numero aggregato di Hogan esiste con cui discordare.
**Non è un accordo del 6/36 né un disaccordo del 30/36:** è
un'assenza di dato aggregato nel capitolo.

### 5.1 Verifiche incrociate possibili con i dati del capitolo

Tre controlli puntuali, tutti (b) — coerenti ma non probanti,
perché confrontano un esempio con un aggregato:

1. **HT121 (Tab. 4.2, p. 80) contro HT/GRA, HT/VIN, HT/OLE.**
   Hogan: SA-RA₂ riceve gra 5, ole 4, vin 3 (più NI 2 e *23m 3).
   Nostro algoritmo 15: HT121 è una delle 36 tavolette HT/GRA,
   una delle 26 HT/VIN e una delle 13 HT/OLE; le quantità 5, 3
   e 4 rientrano nei totali (HT/GRA 2.983 su 30 valorizzate;
   HT/VIN 861/4 su 19; HT/OLE 53 su 7). Coerente. Non prova
   nulla oltre la presenza della tavoletta in entrambi i
   lavori. Nota: Hogan conta anche NI 2 e *23m 3, che noi non
   contiamo (NI esclusa, *23m fuori dalle 5 glosse).
2. **HT13 (Tab. 4.8, pp. 86–87) contro HT/VIN e i totali ku-ro.**
   Hogan: transfer di vin da KA-U-DE-TA a 6 entità, totale
   ku-ro 130½. Nostro progetto: HT13 è la tavoletta del totale
   dichiarato 261/2, somma 131, Δ −½ (ERROR_ANALYSIS_KURO.md);
   Hogan riporta 130½ come totale della tavoletta, cioè il
   **totale dichiarato**, non la somma ricalcolata. Le due
   letture del totale non sono in disaccordo: Hogan non
   ricalcola la somma. La discrepanza −½ resta una delle 4
   non spiegate? No: HT13 non è tra le 4 non spiegate
   (HT11A, HT46A, ZA15B, HT102); la discrepanza è documentata
   e attribuita a lacuna/addendo mancante. Livello (a) per i
   numeri riportati, (b) per l'attribuzione della causa.
3. **Nodi più connessi di Hogan contro parole ripetute nostre
   (alg. 16).** Hogan (p. 93): SA-RA₂, KA-RA, A-SI-JA-KA, A-DU
   "much more connected". Nostro alg. 16: `sa-ra2` è la parola
   ripetuta più frequente (19 occorrenze in 19 tavolette, solo
   HT). Coerenza qualitativa (b): SA-RA₂ è frequente in
   entrambi i lavori, ma "frequente" (nostro) e "molto connesso"
   (Hogan) sono due misure diverse — Hogan non dà il grado,
   noi non diamo archi. A-DU è un caso di cautela in entrambi:
   Hogan avverte che potrebbe non essere un'entità ma
   vocabolario di transazione ("assessment", Younger 2024);
   noi non trattiamo A-DU come merce né come nodo.

## 6. Discrepanze e correzioni trovate durante il confronto

1. **HT/VIR, totale e numerosità — correzione di trascrizione
   nel nostro report, non nel codice.** `ALGORITHM_EXPANSION_REPORT.md`
   §15 diceva: "HT/VIR: 21 tavolette, totale 6.425 su 8 quantità
   valorizzate, mediana 42". Il ricalcolo in questa sessione
   dalla funzione dà: **totale 6.425/8 (= 803⅛), mediana 42,
   quantità valorizzate n = 11** (non 8). Il "6.425" del report
   era la frazione 6425/8 letta come intero 6.425, e "8" era il
   denominatore, non il conteggio. Il codice era corretto; il
   report no. **Correzione applicata in
   `ALGORITHM_EXPANSION_REPORT.md` §15** (nota di correzione,
   con il valore corretto 6425/8 e n = 11). I numeri misurati
   dell'algoritmo 15 non sono cambiati: è stata corretta la loro
   trascrizione in un report. Verificato con il ricalcolo
   (§5, riga 3).
2. **Hogan, anno di Corazza per le frazioni.** Tab. 4.3 (KH11,
   p. 81): "Fractional values are as suggested by Corazza et
   al. (2021)"; Tab. 4.9 (HT115a, p. 87): "The fractions given
   are as suggested by Corazza et al. (2020)". L'articolo in
   rivista è del 2021 (*Journal of Archaeological Science*
   125, 105214); il 2020 è probabilmente l'anno del preprint
   o un refuso. Differenza di citazione, non di contenuto:
   i valori usati (K = 1/10, L2 = 3/20, A = 1/24?) sono quelli
   di Corazza 2021. Da chiarire sull'esemplare prima di citare.
3. **Hogan, conteggio Entity List per HT.** Testo p. 79: "ten
   examples" da Haghia Triada contro 6 da Zakros. La lista a
   p. 79 ne elenca **9** da HT (HT108, HT146, HT25a, HT29, HT3,
   HT39, HT63, HT98a, HT99b) e 6 da ZA, più PE2. Il "ten" non
   corrisponde alla lista stampata (9 HT). Possibile decimo
   esempio omesso nella lista o conteggio che include un'altra
   tavoletta discussa nel testo. Differenza di **definizione/
   conteggio interno al capitolo**, non tra Hogan e noi:
   registrata, non dirimibile senza il file `transactions.js`
   o l'autore.
4. **Hogan, totale tavolette per sito.** P. 79: Zakros 33,
   Haghia Triada "c. 140". Il nostro corpus (snapshot
   2026-12-09) conta ZA 52 tavolette e HT 1.103 tavolette
   (distribuzione per sito, algoritmo 15). La differenza è di
   **perimetro e di criterio di conteggio** (Hogan: tavolette
   page-shaped / trovate in sito secondo la letteratura citata;
   noi: tutti i documenti dello snapshot lineara.xyz, inclusi
   frammenti, facce e documenti non page-shaped), non un errore
   di uno dei due. Va dichiarata in pubblicazione, non
   "corretta".
5. **HT/VIN, totale.** Per completezza: il ricalcolo dà
   861/4 (= 215¼), mediana 6, n = 19 — coerente con il report
   di espansione, che non riportava questo totale. Nessuna
   correzione necessaria.

## 7. Raccomandazione: cosa va confrontato prima della pubblicazione

**Non modificare l'algoritmo 15 sulla base di questo confronto.**
Il confronto non ha trovato alcun disaccordo numerico, perché
Hogan non pubblica aggregati (sito, glossa). Modificare
l'algoritmo 15 per "allinearlo" a Hogan significherebbe
cambiare oggetto (da sito–merce a entità–entità) senza un
numero di Hogan che lo richieda. Raccomandazione esplicita,
in ordine:

1. **Prima della pubblicazione, fare il confronto che il
   capitolo non consente: aggregare il file `transactions.js`
   di Hogan per (sito, glossa) e confrontarlo con le 36 coppie
   dell'algoritmo 15.** Cancello per una modifica
   dell'algoritmo 15: solo se, sullo **stesso corpus**
   (stesso snapshot, stesse 1.712 tavolette, stesse 5 glosse,
   stesse regole sulle frazioni non valorizzate e sulle
   lacune), una coppia differisce di più di 0 unità e la
   differenza è spiegata da una regola documentata (es.
   forme legate contate come glossa nuda, o NI contata come
   merce), allora si decide esplicitamente, con Vincenzo,
   se cambiare la regola — e si registra entrambe le versioni.
   Senza stesso corpus e stesse regole, il confronto resta
   (b). Questo passo richiede di scaricare e archiviare con
   hash la versione di `transactions.js` usata (il file live
   può cambiare) e di documentare la data.
2. **Confrontare le classificazioni per tavoletta, non le
   aggregazioni.** Hogan classifica 127 tavolette in 6 tipi
   (§2.4). Proposta offline (non integrata): una tabella
   tavoletta-per-tavoletta con tipo Hogan contro presenza
   delle nostre strutture (ku-ro, logogrammi, lacune) per le
   127 tavolette, con accordo/disaccordo per tipo. Cancello:
   nessuna integrazione nel sito finché la tabella non è
   verificata e finché Vincenzo non decide se la
   classificazione per tipo di transazione entra nel progetto
   (è un'ipotesi interpretativa di Hogan, livello (b), non un
   dato).
3. **Decidere esplicitamente le forme legate.** Hogan conta
   ole+KI, ole+QE+DI, vir+KA come merci distinte; noi non le
   contiamo come glossa nuda. È la differenza di definizione
   più consequenziale per i conteggi (es. HT/VIR: vir+KA 20
   in HT88 è un'unità che noi non contiamo come VIR). Proposta
   offline: censire le forme legate nel nostro corpus
   (occorrenze, contesti, quantità) e decidere, con Vincenzo,
   se contarle a parte — mai sommarle alle glosse nude senza
   dichiararlo. Cancello: censimento verificato + decisione
   esplicita; nessun cambio di conteggio senza quella.
4. **Verificare il grafo live, non solo il capitolo.**
   Aprire <https://lineara.xyz/network/> e il file
   `transactions.js` con hash e data, contare nodi e archi
   (nodi distinti, archi per transactionID+commodityID,
   archi per coppia di nodi), e confrontare i totali con le
   liste del capitolo (127 classificate, 183 menzionate).
   Se i totali del file live differiscono dalle liste del
   capitolo, registrare entrambe le versioni con data.
5. **Chiarire le tre discrepanze interne a Hogan (§6, punti
   2–3) e la differenza di perimetro (§6, punto 4)** prima di
   citare Hogan in pubblicazione: anno Corazza 2020/2021,
   "ten examples" HT contro 9 in lista, ZA 33 / HT c. 140
   contro ZA 52 / HT 1.103 del nostro snapshot.
6. **Non citare Hogan 2026 come conferma dei nostri conteggi
   (sito, glossa).** Il capitolo non li riporta. Citarlo per
   ciò che fa: classificazione provvisoria per tipo di
   transazione, grafo entità–entità esplorativo, inventario
   di merci più ampio, osservazioni qualitative sulla
   dominanza HT e sui nodi SA-RA₂, KA-RA, A-SI-JA-KA, A-DU.
   Livello (b) per la classificazione e le osservazioni;
   (a) solo per i numeri delle tabelle di lavoro citate con
   pagina.

## 8. Livelli di valutazione

- (a) **Corroborato:** i conteggi del nostro algoritmo 15
  (§5, ricalcolati); i numeri delle tabelle di lavoro di
  Hogan citate con pagina (HT121, HT13, HT19, HT114a, KH11,
  HT88); l'esistenza e la struttura del file
  `transactions.js` (letta in apertura).
- (b) **Compatibile ma non provato:** la classificazione di
  Hogan per tipo di transazione; le osservazioni qualitative
  sul grafo (dominanza HT, nodi più connessi); ogni
  interpretazione funzionale dei nostri conteggi (sito,
  glossa); i tre controlli puntuali di §5.1.
- (c) **Non supportato / inconcludente:** qualsiasi inferenza
  economica dal grafo di Hogan (che Hogan stesso non fa);
  qualsiasi affermazione che Hogan "confermi" o "smentisca"
  i nostri conteggi (sito, glossa) — il dato aggregato non
  esiste nel capitolo; l'idea che SA-RA₂ o A-DU siano
  "entità" anziché vocabolario amministrativo (Hogan stesso
  avverte, p. 93).

## 9. File modificati

- **Nuovo:** questo report, `HOGAN_NETWORK_COMPARISON.md`.
- **Modificati:**
  - `ALGORITHM_EXPANSION_REPORT.md` §15 — nota di correzione
    HT/VIR (totale 6425/8 = 803⅛, quantità valorizzate n = 11;
    il codice era corretto, la trascrizione nel report no).
  - `ACADEMIC_SOURCES.md` §9.4 — aggiornata con i fatti
    verificati dal capitolo (nodi entità + centro
    amministrativo, archi per transazione/merce, nessuna
    metrica numerica, 127 tavolette classificate in 6 tipi,
    inventario merci più ampio, classificazione provvisoria).
  - `STRATEGY.md` — Fase C: la leva "confronto Hogan 2026 vs
    algoritmo 15" è segnata come **fatta** con rimando a
    questo report e con la raccomandazione di §7 (aggregare
    `transactions.js` per (sito, glossa) prima della
    pubblicazione; nessuna modifica all'algoritmo 15).
  - `RESEARCH.md` — bibliografia: voce Hogan 2026 annotata
    con il rimando a questo report.
- **Non modificati:** `corpus.db`, `corpus_snapshot_2026-12-09/`,
  `cross_corpus_2026-12-10/`, `advanced_algorithms.py`,
  `main.py`, `static/index.html`, `check_all.py`,
  `requirements.txt`, `vercel.json`, licenze, `ml/`. Nessun
  numero misurato dell'algoritmo 15 è stato modificato (solo
  la trascrizione di HT/VIR in un report, §6 punto 1).
  Nessun deploy, nessuna pubblicazione.

## 10. Limiti di verifica

- Il confronto riguarda il **capitolo** (pp. 77–94), non il
  grafo live <https://lineara.xyz/network/> (non aperto in
  questa sessione) né il file `transactions.js` (aperto solo
  per confermarne esistenza e struttura; totali non contati).
- Il PDF letto è la copia specchio del volume
  (blog.homemade.systems); la paginazione coincide con quella
  del volume AURA (pp. 77–94) e i metadati (ISSN, ISBN,
  licenza CC BY-NC-ND 4.0) coincidono con la pagina AURA.
- I conteggi delle liste di Hogan (§2.4) sono **miei**,
  contati dalle liste stampate nel capitolo; Hogan non li
  riporta. Le sovrapposizioni tra liste sono registrate.
- I totali per (sito, glossa) di Hogan sono "non riportato",
  non zero: l'assenza di dato non è un dato.
- La discrepanza HT/VIR (§6 punto 1) è stata trovata
  ricalcolando la funzione; gli altri 35 totali del §5
  coincidono con il report di espansione.
