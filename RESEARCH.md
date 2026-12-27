<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9694bb210d79a3f0a0622965027ca027f0413e536b2d945176035cac55f26896 -->

# Knossos Algorithm — Protocollo di ricerca
## Lineare A, piattaforma di epigrafia computazionale

**Stato:** lavoro in corso, **non pubblicato**. Versione di lavoro: **2026-12-09**
(manutenzioni sicure + integrazione UI dei 5 nuovi algoritmi).
**Lingua di lavoro:** italiano, con UI bilingue IT/EN.
**Scopo dichiarato:** progetto di ricerca serio per le Digital Humanities,
non una demo e non un gioco. La scrittura è **indecifrata**: questo progetto
non decifra la Lineare A, non traduce tavolette e non afferma certezze che
i dati non supportano.

---

## 1. Ambito e domande di ricerca

L'ambito è quello definito dagli strumenti presenti, non da affermazioni
aggiunte dopo. Le domande operative sono:

1. **Contabilità:** i totali dichiarati (`ku-ro`) nelle tavolette
   amministrative corrispondono alle somme delle voci? Dove no, di quanto
   differiscono e con quali frazioni?
2. **Distribuzione dei segni:** come si distribuiscono segni e parole per
   sito, per posizione nella parola e per contesto (isolati, in riga,
   in parola)?
3. **Struttura:** quali segni/parole co-occorrono, quali sequenze si
   ripetono, quali testi sono duplicati?
4. **Confronto prudente con la Lineare B:** quali corrispondenze di segno
   (stesso numero Bennett) esistono, senza inferirne un significato
   linguistico?

**Fuori ambito, esplicitamente:** decifrazione, traduzione, attribuzione
di significato a parole, ricostruzione di una lingua. Ogni risultato che
tocca questi temi va trattato come ipotesi marcata, non come dato — e
oggi l'analyzer minimo non produce alcuna ipotesi (vedi §4).

> Nota per l'autore: le domande qui sopra sono ricavate dagli algoritmi
> presenti. Se la domanda di ricerca è diversa o più specifica, va
> riscritta qui prima della pubblicazione, perché è lei a decidere quali
> analisi contano e quali no.

## 2. Corpus e provenienza

| Voce | Valore verificato |
|---|---|
| Fonte | `https://lineara.xyz/LinearAInscriptions.js`, identico byte per byte al raw GitHub master alla data dell'import (1.480.827 caratteri) |
| Trascrizione sottostante | GORILA, via G. Douros / lineara.xyz (come documentato in `README_FIX.md`) |
| Data dell'import riuscito | 2026-12-09 |
| Record nel file | 1.722 |
| Tavolette importate | **1.712 reali** |
| Scartate per testo vuoto | 10 (HTWc3023, KH101, MOZb2?, MOZb3?, PETSWc, ZAZb39, KNsceau, KE6, ZOZa1, KNZg58) |
| Unità / token | 7.984 unità, 11.025 token (solo corpus; con le 3 fixture: 8.013 unità, 11.070 token) |
| Siti | 62 (HT 1.103, KH 227, PH 66, KN 56, ZA 52, …; 63 con le fixture, il sito FI è solo delle fixture) |
| Parole complete | 886 (622 distinte, 509 hapax) sul solo corpus; 894 (625 distinte, 511 hapax) con le fixture |
| Seed iniziale (senza import) | 2 tavolette reali (HT1, HT13), 9 seed utente non verificate, 3 fixture sintetiche |
| Sorgenti ipotizzate, verificate assenti | `inscriptions.json` e `corpus.js` su lineara.xyz: HTTP 404 il 2026-12-09 |

**Provenienza nel database:** ogni tavoletta importata porta
`corpus_lineara_xyz`; le 9 seed utente portavano
`seed_utente_non_verificato` e sono sostituite dalle versioni del corpus
all'import (comportamento documentato in `database.py`). Le discrepanze
seed vs corpus sono documentate in `README_FIX.md` §1b, non corrette
silenziosamente.

**Lacuna di riproducibilità — RISOLTA il 2026-12-09:**
il file `LinearAInscriptions.js` è archiviato in
`corpus_snapshot_2026-12-09/` con SHA-256
`9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e`
(1.480.827 caratteri, 1.722 record), scaricato da lineara.xyz e verificato
identico alla copia GitHub `mwenge/lineara.xyz` (branch `master`).
Attenzione: il percorso GitHub `lineara/lineara.github.io/master/...`
risponde 404, così come il branch `main` di `mwenge/lineara.xyz` — il
percorso corretto è `mwenge/lineara.xyz`, branch `master`. Vincenzo aveva
segnalato la scomparsa del file su GitHub: la verifica del 2026-12-09
ore 23:31–23:32 CET conferma che la copia `mwenge` è ancora live e
identica, ma il rischio di sparizione resta reale, per questo lo snapshot
è ora archiviato in locale. Il `corpus.db` presente è un artefatto
generato (escluso da `.gitignore`) e si ricrea con
`python scraper.py corpus` oppure da snapshot con
`python scraper.py file corpus_snapshot_2026-12-09/LinearAInscriptions.js`.

## 3. Segni, frazioni e logogrammi — stati epistemici

Tre livelli, mai mescolati (dettagli e fonti in `README_FIX.md` §2):

- **Consensus:** J = 1/2, E = 1/4, F = 1/8, JE = 3/4 (J+E).
  JE era 1/5 in una versione precedente: **errore corretto** il 2026-12-09.
- **Proposta (Corazza et al. 2021, *Journal of Archaeological Science* 125,
  105214):** B = 1/5, D = 1/6, K = 1/10, L2 = 1/20, L3 = 1/30,
  L4 = 1/40, L6 = 1/60. Peer-reviewed ma non consenso; contestazioni
  documentate (es. Montecchi 2013: D = 1/3, K = 1/16).
- **Tentativo:** H = 1/16, A = 1/24. W, X, Y e altre lettere restano
  non valorizzate.

Il flag `unverified_fraction` resta conservativo: vero per ogni valore
non-consensus. In `signs_db.json` sono valorizzati solo i consensus.

Logogrammi (glosse convenzionali latine da Lineare B, **non parole
decifrate**): VIR, VIN, **OLIV = AB122 (corretto: prima era FIC, sbagliato;
FIC non occorre mai nel corpus)**, GRA = AB120 (verificato, 60 occorrenze),
OLE = A302 (22 occorrenze). `SignDB.verify_against_unicode()` = 0 errori
(341 segni, 62 sillabogrammi con traslitterazione).

## 4. Metodi — i 16 algoritmi deterministici + il tipo di segno ML

Separazione epistemica, sempre visibile in UI e in API:

- **(a) Dati epigrafici certi** — tokenizzazione, trascrizione, totali dichiarati.
- **(b) Calcoli deterministici** — i 16 algoritmi sotto.
- **(c) Ipotesi di modello** — oggi **assenti**: `regole_applicate` è sempre
  `[]`. Le regole R4/R5/R6 dell'analyzer originale di Claude sono
  mancanti e **non sono state inventate**.
- **(d) Modello ML integrato (1)** — il tipo di segno, livello A (riga 13
  sotto): predizione etichettata come tale, mai verità, con avvertenza
  obbligatoria sul filtro deterministico (vedi §4b).

> **Principio (2026-12-10, su indicazione di Vincenzo): un prototipo con
> precisione bassa non è una funzionalità del sito.** Non va presentato
> come rilevazione, identificazione o algoritmo di riconoscimento. I
> candidati logogramma D6' (ex algoritmo 14, precisione held-out 26,8%
> ± 6,7, ~3 falsi allarmi su 4) sono stati **rimossi da UI e API** il
> 2026-12-10; restano come diagnostica di ricerca in
> `advanced_algorithms.py` e nei report ML. Dettaglio completo in
> `ml/FALSE_POSITIVES_CLARIFICATION.md`.

| # | Algoritmo | Formula / definizione | Provenienza |
|---|---|---|---|
| 1 | `solve_tablet_gaps` | Ricostruzione lacune da totale dichiarato meno somma voci; frazioni con `Fraction` esatta | Originale Claude |
| 2 | `compute_distributional_similarity` | Similarità del coseno su vettori di contesto | Originale Claude |
| 3 | `build_administrative_network` | Grafo segni/tavolette, centralità di Brandes | Originale Claude |
| 4 | `detect_morpheme_boundaries` | Entropia di Shannon sui confini | Originale Claude |
| 5 | `compute_isolation_ratio` | isolate / totale, strict vs soft | Ricostruzione Muse, 2026-12-09 |
| 6 | `link_tablet_faces` | Facce a/b, stesso sito; subtotale ku-ro dell'altra faccia | Ricostruzione Muse, 2026-12-09 |
| 7 | `extract_collocations` | PMI = log2(P(x,y)/(P(x)·P(y))) su parole adiacenti nella stessa riga | Ricostruzione Muse, 2026-12-09 |
| 8 | `compute_sign_cooccurrences` | Frequenza + Jaccard \|A∩B\|/\|A∪B\|, stessa riga | Nuovo Muse, 2026-12-09 |
| 9 | `extract_sign_ngrams` | N-grammi n=2,3 di segni adiacenti in parola | Nuovo Muse, 2026-12-09 |
| 10 | `sign_distribution_by_site` | Conteggi per sito e per posizione (inizio/mezzo/fine) | Nuovo Muse, 2026-12-09 |
| 11 | `zipf_distribution` | Ranghi, frequenze, TTR, hapax — **solo descrittiva** | Nuovo Muse, 2026-12-09 |
| 12 | `detect_duplicates_and_anomalies` | Testi identici; discrepanze numeriche esatte (Δ) | Nuovo Muse, 2026-12-09 |
| 13 | `predict_sign_type` (ML, livello A) | Naive Bayes sillabogramma/logogramma sulle sole unità ambigue, dopo filtro deterministico (lacuna/quantità = tipo noto per costruzione) | Muse, 2026-12-10 (v3/v4) |
| 15 | `site_commodity_network` | Conteggi per (sito, glossa verificata GRA/VIN/VIR/OLIV/OLE); somma/mediana solo su quantità valorizzate | Nuovo Muse, 2026-12-10 |
| 16 | `repeated_formulas` | Parole intere e bigrammi di parole in ≥2 tavolette; ku-ro/po-to-ku-ro come controllo | Nuovo Muse, 2026-12-10 |
| 17 | `lacuna_analysis` | Quota lacune per tavoletta e per sito (unità e token); lacune adiacenti a quantità | Nuovo Muse, 2026-12-10 |
| 18 | `cross_source_comparison` | Esiti per tavoletta e riepilogo per fonte da `cross_corpus_2026-12-10/alignment.json` (solo esiti, mai testi di terzi) | Nuovo Muse, 2026-12-10 |
| ~~14~~ | ~~`detect_logogram_candidates` (D6')~~ | ~~Unità 1 segno in PAGINA_MERCE/TOTALE + quantità~~ | **RIMOSSO da UI e API 2026-12-10** (P held-out 26,8% ± 6,7, ~3 falsi allarmi su 4; vedi `ml/FALSE_POSITIVES_CLARIFICATION.md`); resta solo come diagnostica di ricerca |

### 4b. Tipo di segno ML (13) — numeri e avvertenza obbligatoria

Fonte: `ml/SIGN_TYPE_V4_REPORT.md` (5 seed, split per tavoletta sito ×
contesto). Globale (filtro + ML) **95,00% ± 0,52** — ma il **40,5%
delle righe (4.235/10.461) è deterministico al 100% per costruzione**:
il numero globale NON è l'accuratezza del modello. Accuratezza del
modello (solo-ambigue): **91,53% ± 0,93**, bilanciata 87,60% ± 3,37;
sillabogramma 91,84%, **logogramma (richiamo) 83,36% ± 6,38**.
Temperatura T=4,7 (ECE 0,0766 → 0,0416). Ogni risposta dichiara se il
tipo è deterministico o predetto dal ML; il modello non è un rilevatore
di logogrammi e non predice glosse (livello B: NO-GO, NON VALUTABILE).

Note di metodo oneste, da non rimuovere:

### 4c. Quadro di valutazione dei risultati ML (2026-12-10)

La classificazione binaria GO / NO-GO dei risultati ML è abbandonata,
su correzione di Vincenzo. La Lineare A è indecifrata: non esiste una
verità empirica assoluta contro cui misurare se una frase, una lettura
o un'analisi è stata "azzeccata" o meno. I numeri misurati (accuratezze
su compiti mascherati, precisioni su insiemi di controllo, accordi tra
fonti) restano validi come misure interne — stabilità, riproducibilità,
coerenza con i dati — ma non provano che un'analisi sia giusta o
sbagliata nel merito linguistico. Il riferimento per il merito sono gli
studi fatti finora da esperti e accademici: **GORILA (Godart e
Olivier)**, Corazza et al. 2021 per le frazioni, SigLA (Salgarella e
Castellan), Younger, kaphtor (solo le trascrizioni). Dal 2026-12-10
il metro è esteso (elenco completo e verificato in
`ACADEMIC_SOURCES.md`): Ferrara e Tamburini 2022 (tassonomia dei
tipi di decifrazione 0–III, cornice metodologica); Salgarella e
Petrakis (eds.) 2026, *The Wor(l)ds of Linear A* (stato dell'arte
del campo); Pierini 2025 (AB122 = OLIV, legature A518/A587);
Montecchi 2022 (usi rebus dei logogrammi, cautela per il sign-type);
Luo, Cao e Barzilay 2019 (decifrazione neurale applicabile solo con
lingua imparentata nota); Tamburini 2023 (decifrazione come
ottimizzazione combinatoria — leva futura non provata); Corazza et
al. 2022 (clustering non supervisionato, PLOS ONE e LT4HALA).
Ogni risultato ML va confrontato con questi studi, non solo con una soglia numerica.

Quadro a tre livelli (dettaglio e riclassificazione completa in
`ml/EVALUATION_FRAMEWORK.md`):
- **(a) Corroborato** — coerente con GORILA o con accordo tra fonti
  indipendenti e stabile su più seed. Nel sito solo (a), con
  avvertenze. Esempi: baseline n-gram come misura descrittiva,
  sign-type v4 come classificatore ausiliario, audit logogrammi.
- **(b) Compatibile ma non provato** — coerente con i dati, senza
  conferma indipendente, n piccoli o intervalli larghi. Solo come
  diagnostica o ipotesi marcata. Esempi: D6-matrice, anomalie
  strutturali come elenco di controllo.
- **(c) Non supportato / inconcludente** — in contrasto con i dati,
  instabile, o basato su leakage / identità del segno. Niente nel
  sito come funzionalità; resta archiviato come risultato negativo
  documentato, non scartato. Esempi: Transformer, trasferimento
  Lineare B, livello B glossa, D6/D6' come rilevazione, embedding
  100% (leakage, invalido come prova).

I verdetti GO / NO-GO nei report ML sono verdetti storici, sostituiti
il 2026-12-10; i numeri misurati non sono stati modificati. Ogni
report ML porta in testa la nota di sostituzione.

- Collocazioni con `min_freq=2` sul corpus completo danno **0 risultati**:
  corretto, non un bug — 10 bigrammi distinti di parole complete adiacenti nella stessa riga. Il conteggio storico di 68 usa il flusso filtrato, anche con unità interposte.
- Zipf: il campione (622 tipi) è troppo piccolo per testare la legge;
  la UI lo dichiara.
- Il DB **memorizzava** `sign_id` None come stringa `"None"` (2.254 unità,
  quasi tutte lacune): corretto alla radice il 2026-12-09
  (`database._store_structure`, migrazione `repair_legacy_none_sign_ids()`,
  2.254 righe riparate nel `corpus.db` locale). `_clean_sids` resta come
  difesa per DB legacy non riparati; nessun conteggio di algoritmo è
  cambiato (verificato prima/dopo, vedi `README_FIX.md`).

### 4d. Espansione di ricerca 15-18 (2026-12-10) — numeri verificati sul solo corpus reale

Tutti i numeri sono sul solo corpus reale (1.712 tavolette, fixture
escluse), con denominatore dichiarato. Livelli da
`ml/EVALUATION_FRAMEWORK.md`: (a) corroborato per i conteggi,
(b) compatibile ma non provato per ogni interpretazione.

- **15. Rete siti-merci** (`site_commodity_network`,
  `GET /api/advanced/site-commodity`): 222 unità logogramma verificate,
  36 coppie (sito, glossa). HT/GRA 36 tavolette, totale valorizzate
  2.983, mediana 20; HT/VIR totale 6.425/8, mediana 42; KH/VIN totale 3
  con 1 sola quantità valorizzata. Le quantità con frazioni non
  valorizzate sono escluse da somma e mediana: i totali sono parziali
  per difetto, mai stimati.
- **16. Formule ripetute oltre ku-ro** (`repeated_formulas`,
  `GET /api/advanced/formulas`): 886 parole complete, 622 distinte,
  107 parole ripetute in ≥2 tavolette; 68 bigrammi distinti nel flusso filtrato, 10 realmente adiacenti, 0 ripetuti
  in ≥2 tavolette. Top: `sa-ra2` 19/19 (solo HT), `ki-ro` 13 in 10
  tavolette, `a-ta-i-*301-wa-ja` 8 in 8 tavolette e 5 siti. Controllo:
  ku-ro 28 in 27 tavolette, po-to-ku-ro 2 in 2.
- **17. Analisi delle lacune** (`lacuna_analysis`,
  `GET /api/advanced/lacunae`): 519 tavolette con lacune, 2.171 unità
  e 2.171 token lacuna su 7.984 unità / 11.025 token (27,19% / 19,69%);
  600 lacune adiacenti a quantità. Top assoluto HT62+73 (28 lacune);
  top quota HT142 (5/5 = 1,0). HT13: 2 lacune su 22 unità (0,0909).
- **18. Confronto tra fonti per tavoletta** (`cross_source_comparison`,
  `GET /api/advanced/cross-source?tablet_id=...` e
  `GET /api/advanced/cross-source/summary`): legge solo
  `cross_corpus_2026-12-10/alignment.json`. Kaphtor 1.417 identiche /
  47 divergenze di lettura / 22 assenti su 1.712; SigLA 277 identiche /
  967 assenti; Younger (parole) 54 identiche / 1.301 assenti; Younger
  (segni) 131 identiche / 1.301 assenti. **Limiti del file**: liste
  delle divergenze troncate a 400 voci — per SigLA 400 su 468 attese,
  68 divergenze assenti dal file; identiche e assenti non elencate per
  id (una tavoletta assente dalle liste è "non riportata nel file", non
  "identica" né "assente"); il file non contiene il testo delle fonti,
  quindi l'endpoint espone solo esiti di confronto, mai testi di terzi
  (SigLA CC BY-NC-SA 4.0: ricerca/confronto, mai redistribuzione). La
  decodifica live di SigLA (827 documenti) non è in `alignment.json`
  e non è esposta.

### 4e. Potenziamenti con beneficio misurato (2026-12-11)

Cinque idee provate offline prima di integrare qualsiasi cosa
(`ml/experiments_2026-12-11/`): solo due hanno mostrato un beneficio
chiaro e sono entrate, con cancello esplicito. Join contabili,
Kneser-Ney come sostituto della baseline e comunità del grafo restano
fuori, archiviati come risultati negativi documentati.

- **21. Espressioni simili, anche danneggiate**
  (`similar_expressions`, `GET /api/advanced/similar-expressions`,
  comando `knossos similar`): espressioni modello lunghe e ripetute
  (almeno 4 segni, 3 volte, 3 tavolette: 7 modelli su 1.326 parole)
  confrontate segno per segno con parole quasi uguali. A somiglianza
  0,75: 13 candidati, contro media 2,79 su 200 mescolamenti dei segni a caso
  (p empirico 0,005; sensibilità soglie 0,6-0,9 in tool21_sensitivity.py). Sono candidati da verificare a mano,
  non scoperte automatiche. Livello (a) punteggi e conteggi,
  (b) ipotesi che sia la stessa espressione. Il numero 14 resta
  assente e non viene riusato.
- **10, vista prudente per i siti piccoli** (dentro
  `sign_distribution_by_site`): i siti con poche tavolette vengono
  avvicinati con cautela alla media generale, dato grezzo sempre
  accanto. Nota tecnica: Empirical Bayes Dirichlet-multinomiale,
  solo segni, mai merci; alpha 316,2278 sul corpus reale. Prova
  offline su dati tenuti fuori: -4,3742 contro -4,4225 grezzo e
  -4,4425 media generale. Esempio AN, 1 tavoletta: grezzo 1,0,
  regolarizzato 0,0289, globale 0,0259. Livello (a) stima descrittiva
  con grezzo affiancato, (b) profilo del sito.

## 5. Riproducibilità

Ambiente verificato il 2026-12-09:

- Python **3.12.3**
- Dipendenze **fissate** in `requirements.txt` (non più `>=`):
  FastAPI 0.166.0, Uvicorn 0.56.0, httpx 0.29.0,
  BeautifulSoup4 4.15.0, NetworkX 3.7 (opzionale)
- `signs_db.json` generato da `hidden_files/build_signs_db.py`
  (riproducibile, verificato contro Unicode)

Comandi di verifica (da questa cartella, in venv):

```bash
pip install -r requirements.txt
./check.sh                 # controllo unico: self-test + main --test + check_all.py
./check.sh --coverage      # in piu': copertura via stdlib trace
python scraper.py corpus   # ricrea corpus.db con il corpus completo
python main.py             # server su http://127.0.0.1:8000/
```

Risultati attesi il 2026-12-09, tutti **0 FAIL**:

| Modulo | OK |
|---|---|
| tokenizer | 22 |
| database | 38 |
| corpus_tools | 27 |
| advanced_algorithms | 67 |
| scraper | 18 |
| main `--test` | 50 |

TestClient (DB in memoria, `LINEARA_NO_NETWORK=1`): 25 GET + 2 POST
HTTP 200 su vecchi endpoint, 5 nuovi endpoint e `/`; più 24 controlli
HTTP 200 sul DB con corpus completo (riportati in `README_FIX.md`).
Controllo unico: `./check.sh` (24 controlli in `check_all.py`, 30 con
`--coverage`; copertura: tokenizer 60,9%, database 71,4%,
corpus_tools 82,6%, advanced_algorithms 86,8%, scraper 66,3%,
main 65,0%).

**Regola:** nessun risultato va citato senza il comando che lo ha
prodotto, la data e la versione del corpus. I numeri in UI dipendono dal
database caricato (seed vs corpus completo): vanno sempre accompagnati
da provenienza e conteggio tavolette, come fa `/api/stats`.

## 6. Attribuzione

- **Corpus e trascrizioni — menzione dovuta:** il progetto di
  **Robert Hogan, lineara.xyz** (repository `mwenge/lineara.xyz`), è
  stato usato **solo per reperire le scritte**, cioè le trascrizioni
  delle iscrizioni. Le trascrizioni sottostanti sono GORILA
  (Godart e Olivier), via G. Douros / lineara.xyz. La menzione di Hogan
  è visibile anche nel footer del sito, in italiano e in inglese, e va
  mantenuta in ogni pubblicazione, presentazione e README di lancio.
  Il corpus non è opera di questo progetto: è una fonte citata, con
  snapshot archiviato e hash (vedi §2).
- **Confronto incrociato (2026-12-10):** fonti esterne archiviate
  in `cross_corpus_2026-12-10/` con hash (`MANIFEST.md`) e
  confrontate in `CROSS_CORPUS_REPORT.md`, senza modificare il
  corpus: kaphtor (dati CC BY 4.0, codice Apache-2.0; usate solo le
  trascrizioni, mai le traduzioni/decifrazioni proposte come ground
  truth), SigLA di Salgarella e Castellan (dataset CC BY-NC-SA 4.0;
  usato tramite la decodifica kaphtor del suo `database.js`),
  Younger, "Linear A Texts" (snapshot Wayback 2023, parser
  best-effort). Concordanza sui segni noti: kaphtor 92,0%,
  SigLA 67,4%, Younger 31,9% sulle sillabe.
- **Ricerca, direzione e seed utente:** Vincenzo.
- **Algoritmo e piattaforma originali:** sviluppati con Claude
  (4 algoritmi originali, tokenizer, database, scraper, API).
- **Ricostruzioni e nuovi algoritmi (2026-12-09):** Muse —
  3 funzioni ricostruite (5–7), 5 nuovi algoritmi (8–12),
  `analyzer.py` minimo, `signs_db.json` minimo verificato.
- **Estetica/UI:** v0 by Vercel (redesign da capo, in corso;
  la UI attuale è funzionale e provvisoria).

Nessuna di queste attribuzioni va rimossa o confusa in pubblicazione.
In particolare: le ricostruzioni di Muse non vanno presentate come
codice originale di Claude, e i valori proposti/tentativi non vanno
presentati come consenso.

## 7. Limiti noti (da dichiarare in pubblicazione, non da nascondere)

1. Analyzer originale (R4/R5/R6) mancante: nessuna ipotesi linguistica.
2. ~~Snapshot del corpus non archiviato con hash (vedi §2).~~ Archiviato
   il 2026-12-09 con SHA-256 (vedi §2).
3. 10 tavolette a testo vuoto scartate all'import; motivo nel file
   sorgente non noto.
4. Frazioni B/D/K/L* proposte, H/A tentative; W/X/Y non valorizzate.
5. ~~KWIC: raggruppamento `"None"` letterale per segni ignoti.~~ Corretto
   alla radice il 2026-12-09 (vedi §4 e `README_FIX.md`).
6. `corpus.db` è un artefatto generato, non una fonte: va ricreato,
   non versionato.
7. EpiDoc/TEI dichiarato non validato contro lo schema TEI.
8. UI v0 non ancora definitiva; la UI attuale è funzionale.
9. Deploy Vercel: `corpus.db` è escluso da `.gitignore`, quindi il
   bootstrap in produzione non trova un DB precompilato e resta il
   seed di 14 tavolette se la rete fallisce (verifica locale:
   avvio a freddo seed 0,05 s, DB precompilato 0,01 s, import da
   snapshot ~0,4 s; vedi `README_FIX.md`).
10. Confronto incrociato 2026-12-10: kaphtor condivide in parte la
    fonte (GORILA) con lineara.xyz, quindi la concordanza del 92,0%
    non è una verifica del tutto indipendente; SigLA è usato tramite
    la decodifica di kaphtor (il live `database.js` non è decodificato);
    Younger è in trascrizione fonetica con parser best-effort su
    snapshot 2023. Nessuna collazione con GORILA cartaceo in questa
    fase.
11. Prototipi a bassa precisione non sono funzionalità del sito
    (principio 2026-12-10, §4): i candidati logogramma D6' (P held-out
    26,8% ± 6,7, ~3 falsi allarmi su 4) sono stati rimossi da UI e API;
    D6-matrice (P 27,5% ± 5,6) non è integrata; l'embedding tipo/glossa
    100% è leakage, non un modello e non va citato come accuratezza.
    Dettaglio in `ml/FALSE_POSITIVES_CLARIFICATION.md`.
12. Valutazione ML non binaria (2026-12-10, §4c): la classificazione
    GO / NO-GO è abbandonata; i risultati ML si valutano in tre
    livelli (corroborato / compatibile ma non provato / non supportato
    o inconcludente) confrontandoli con GORILA e con le fonti
    indipendenti, non solo con una soglia numerica. Dettaglio in
    `ml/EVALUATION_FRAMEWORK.md`.

## 8. Checklist pre-pubblicazione

- [ ] Domande di ricerca (§1) confermate o riscritte dall'autore
- [x] Snapshot corpus archiviato con SHA-256, data e versione (§2) — **fatto 2026-12-09, dopo la segnalazione di Vincenzo sulla scomparsa da GitHub: snapshot in `corpus_snapshot_2026-12-09/` (SHA-256 `9a14cc30…`, 1.722 record); verifica live ore 23:31–23:32 CET: lineara.xyz 200 e `mwenge/lineara.xyz` master 200 e identiche; percorso `lineara/lineara.github.io` 404**
- [ ] `requirements.txt` fissato — **fatto 2026-12-09**
- [ ] Tutti i test verdi con numeri riportati — **fatto 2026-12-09**
- [x] Licenza del codice e dei dati scelta e dichiarata (da decidere:
      codice e dati hanno titolari e condizioni diverse) — **fatto 2026-12-09:
      MIT per il codice (`LICENSE`), CC BY 4.0 per la documentazione,
      corpus escluso con nota separata in `LICENSING.md`**
- [x] File CITATION / come citare, con autori e versione — **fatto 2026-12-09:
      `CITATION.cff` (Vincenzo, versione 2026-12-09, MIT; corpus da citare
      separatamente: lineara.xyz di Robert Hogan, GORILA)**
- [ ] README di lancio separato da `README_FIX.md` (storia delle
      correzioni vs documentazione del progetto)
- [x] Confronto incrociato con SigLA / Younger / kaphtor — **fatto 2026-12-10:
      `CROSS_CORPUS_REPORT.md`, archivio con hash in `cross_corpus_2026-12-10/`;
      concordanza segni noti kaphtor 92,0%, SigLA 67,4%, Younger 31,9% sillabe;
      corpus invariato**
- [ ] UI v0 definitiva verificata (id, endpoint, IT/EN, accessibilità)
- [ ] Verifica su Vercel in produzione (health, static, bootstrap DB)
- [ ] Revisione esterna / peer review prima di presentarlo come
      risultato di ricerca, non solo come strumento

## 9. Cronologia essenziale

- **2026-12-09 (mattina):** analisi dei 7 file Claude: progetto non
  avviabile, 3 funzioni mancanti, `analyzer.py`, `signs_db.json` e
  `static/index.html` assenti.
- **2026-12-09:** correzione Muse, UI completa (9 sezioni), prompt v0
  (redesign da capo).
- **2026-12-09:** manutenzioni sicure — import corpus riuscito
  (1.712 tavolette), frazioni a 3 livelli, correzioni JE=3/4 e
  AB122=OLIV, 5 nuovi algoritmi, test ampliati.
- **2026-12-09:** integrazione UI dei 5 nuovi algoritmi
  (10 sezioni, 12 algoritmi); `requirements.txt` fissato;
  questo protocollo creato.
- **2026-12-10:** chiarimento sui falsi positivi (su indicazione di
  Vincenzo): un prototipo a bassa precisione non è una funzionalità
  del sito — candidati logogramma D6' (P held-out 26,8% ± 6,7, ~3
  falsi allarmi su 4) rimossi da UI e API; D6-matrice non integrata;
  embedding tipo/glossa 100% dichiarato leakage, non citabile.
  Dettaglio in `ml/FALSE_POSITIVES_CLARIFICATION.md`. Sito ora:
  13 algoritmi (12 deterministici + tipo di segno ML), 11 sezioni,
  131 id UI, 27 percorsi OpenAPI; `./check.sh` TUTTO OK, 298 controlli,
  0 FAIL.
- **2026-12-10:** espansione di ricerca 15-18 (rete siti-merci, formule
  ripetute oltre ku-ro, analisi delle lacune, confronto tra fonti per
  tavoletta da `alignment.json`): 17 algoritmi (16 deterministici +
  tipo di segno ML), 12 sezioni, 146 id UI, 32 percorsi OpenAPI;
  `./check.sh` TUTTO OK, 352 controlli, 0 FAIL. Limite noto del file di
  allineamento: liste divergenze troncate a 400 voci (SigLA: 68
  divergenze mancanti); identiche/assenti non elencate per id.
- **2026-12-10:** fonti accademiche salvate dentro la piattaforma (n.
  19): le 43 fonti di `ACADEMIC_SOURCES.md` in `academic_sources.json`,
  funzione `academic_sources()`, endpoint
  `GET /api/advanced/academic-sources` e `/summary`, sezione UI
  `sec-academic-sources`. 18 algoritmi (17 deterministici + tipo di
  segno ML), 13 sezioni, 153 id UI, 34 percorsi OpenAPI;
  `./check.sh` TUTTO OK, 376 controlli, 0 FAIL. Limiti: 8 voci senza
  DOI né URL, 3 senza anno (campi null dichiarati, non inventati);
  Tsirkas 2026 preprint non peer-reviewed. Dettagli in
  `ACADEMIC_SOURCES_INTEGRATION.md`.
- **2026-12-10:** contesto storico generale (n. 20): 26 voci in
  `minoan_imprint.json`, sezione `contesto_storico_generale`
  (cronologia 4, palazzi 6, società/politica 4, economia/commercio 5,
  religione 4, fine 3), ognuna con fonte attendibile e livello
  (a)/(b). Solo storia: nessuna voce sul sistema di scrittura.
  Funzione `historical_context()`, endpoint
  `GET /api/advanced/historical-context` (filtro `?tema=`) e
  `/summary`, sezione UI `sec-historical-context`. 19 algoritmi
  (18 deterministici + tipo di segno ML), 14 sezioni, 159 id UI,
  36 percorsi OpenAPI; `./check.sh` TUTTO OK, 397 controlli, 0 FAIL.
  Fonti: UNESCO (pagina 1733), Oxford Handbook (Nakassis et al.
  2010; Schoep 2012; Manning 2010), Manning et al. 2014, Peatfield
  1983/1992, Shaw 2019, Sakellarakis e Panagiotopoulos 2006,
  Swedish Institute at Athens; World History Encyclopedia e Khan
  Academy solo incrociate, livello (b). Disaccordi registrati:
  cronologia alta/bassa (Thera), centralizzazione (Evans/Schoep),
  cause distruzioni LM IB e crollo c. 1200 a.C. non note. Dettagli
  in `HISTORICAL_CONTEXT.md` e `ACADEMIC_SOURCES.md` §11.
- **2026-12-11:** fonti accademiche estese da 43 a **55** in
  `academic_sources.json` e nella funzione 19 `academic_sources()`
  (`algorithms/reference_data.py`), aggiungendo le 12 fonti di
  contesto storico generale di `ACADEMIC_SOURCES.md` §11. Nuove
  categorie: `capitolo_handbook` (3) e `istituzionale` (2). Per
  categoria: 25 articoli peer-reviewed, 7 atti, 5 monografie,
  5 risorse di progetto, 3 edizioni primarie, 3 capitoli handbook,
  2 dataset, 2 istituzionali, 2 tesi, 1 preprint. Limiti: 13 voci
  senza DOI né URL, 6 senza anno; Schoep 2012 testo non aperto;
  World History Encyclopedia e Khan Academy solo incrociate,
  livello (b).

Dettaglio completo delle correzioni: `README_FIX.md`.

## 10. Bibliografia verificata (2026-12-10)

Elenco completo, con verifica di ogni fonte, in
`ACADEMIC_SOURCES.md` (2026-12-10). Qui le voci principali, con
istituzione, anno, URL e licenza dove nota. Nessuna voce è inventata:
dove la verifica non è riuscita (testo non aperto, metadati via
ricerca) è indicato.

**Edizioni primarie e dataset**

- Godart, L. e Olivier, J.-P., *Recueil des inscriptions en Linéaire
  A*, 5 voll., École française d'Athènes, 1976–1985. Edizione
  primaria; consultabile in cartaceo e in parte via CEFAEL
  (https://cefael.efa.gr) e Mnamon (https://mnamon.sns.it).
- Salgarella, E. e Castellan, S., *SigLA — The Signs of Linear A:
  A Palaeographical Database*, St John's College Cambridge /
  Inria–Univ. Rennes / CNRS–IRISA, 2020–. https://sigla.phis.me,
  CC BY-NC-SA 4.0.
- Younger, J. G., *Linear A Texts*, University of Kansas, dal 2000.
  https://people.ku.edu/~jyounger/LinearA/ (licenza non dichiarata).
- Aurora, F., «DAMOS — Database of Mycenaean at Oslo», *Procedia —
  Social and Behavioral Sciences* 198 (2015), 21–31,
  DOI 10.1016/j.sbspro.2015.07.415, Univ. di Oslo, CC BY-NC-SA 4.0.
- Hogan, R., *lineara.xyz* (fonte del corpus; trascrizioni GORILA
  via G. Douros). https://lineara.xyz.

**Frazioni e metrologia**

- Corazza, M., Tamburini, F., Valério, M. e Ferrara, S., *Journal of
  Archaeological Science* 125 (2021), 105214,
  DOI 10.1016/j.jas.2020.105214, Univ. Bologna / ERC INSCRIBE
  (proposta: B=1/5, D=1/6, K=1/10, L2=1/20, L3=1/30, L4=1/40,
  L6=1/60; ~4 milioni di soluzioni valutate).
- Montecchi, B., «An updating note on Minoan fractions, measures,
  and weights», *AIIN* 59 (2013), 9–26 (contestazione: D=1/3,
  K=1/16).
- Schrijver, P., «Fractions and food rations in Linear A»,
  *Kadmos* 53 (2014), 1–44.
- Facchetti, G. M., «Again on Linear A metrograms J and E»,
  *Kadmos* 51 (2013), 27–32 (J=1/2, E=1/4, JE=3/4).

**Logogrammi e merci**

- Pierini, R., «Industrial plants and palatial culture in Bronze Age
  Crete: olive in Linear A documents», *Kadmos* 64, 1–2 (2025),
  1–28, DOI 10.1515/kadmos-2025-0001, Univ. di Copenaghen
  (AB122=OLIV; legature A518/A587; DOI e abstract verificati, testo
  non aperto — errore di fetch De Gruyter).
- Salgarella, E., Bellinato, E. e Ferrara, S., «On Aegean spices»,
  *Kadmos* 64, 1/2 (2025), 29–44, DOI 10.1515/kadmos-2025-0002,
  CC BY 4.0.
- Montecchi, B., «Rebus compositions in Linear A?», *Kadmos* 61
  (2022), DOI 10.1515/kadmos-2022-0004 (usi rebus di AB131a,
  A100/102, AB122; cautela per il sign-type).

**Ricerca computazionale e stato dell'arte**

- Salgarella, E. e Petrakis, V. (eds.), *The Wor(l)ds of Linear A:
  Interdisciplinary Approaches to Documents and Inscriptions of a
  Cretan Bronze Age Script*, AURA Suppl. 15 / ASASA(RAME) 1,
  National and Kapodistrian University of Athens, 2026 (open
  access, CC BY-NC-ND 4.0).
  https://epub.lib.uoa.gr/index.php/aura/article/view/2642
- Ferrara, S. e Tamburini, F., «Advanced techniques for the
  decipherment of ancient scripts», *Lingue e linguaggio* XXI.2
  (2022), 239–259, DOI 10.1418/105964, ERC INSCRIBE (tipi di
  decifrazione 0–III).
- Corazza, M., Tamburini, F., Valério, M. e Ferrara, S.,
  «Unsupervised deep learning supports reclassification of Bronze
  age cypriot writing system», *PLOS ONE* 17(7) (2022), e0269544,
  DOI 10.1371/journal.pone.0269544, CC BY.
- Corazza, M. et al., «Contextual Unsupervised Clustering of
  Signs», *LT4HALA 2022*, 84–93.
- Tamburini, F., «Decipherment as combinatorial optimisation»,
  *CAWL 2023*, 82–91.
- Luo, J., Cao, Y. e Barzilay, R., «Neural Decipherment via
  Minimum-Cost Flow: from Ugaritic to Linear B», *ACL 2019*,
  3146–3155, arXiv:1906.06718. https://arxiv.org/abs/1906.06718
- Petrolito, T. et al., «Minoan linguistic resources: The Linear A
  Digital Corpus», *SIGHUM 2015*, 95–104, ACL Anthology W15-3715
  (1.427 documenti, 7.362–7.396 segni, TEI-EpiDoc).
- Packard, D. W., *Minoan Linear A*, Univ. of California Press,
  1974 (controlli con 9 decifrazioni fittizie).
- Braović, Krstinić, Štula et al., rassegna sistematica degli
  approcci computazionali alle scritture egee e cipriote (2024 —
  titolo esatto e rivista da verificare sul PDF prima di citare
  in pubblicazione).
- Manoj e Perono Cacciafoco, «Minoan and the Machines», e Nepal e
  Perono Cacciafoco, «Minoan Cryptanalysis», in Revesz (ed.),
  *Computational Linguistics and NLP*, MDPI, 2024, 215–227.
- Tsirkas, C., «Auditing the Unread», Zenodo, 2026-08-05, v. 0.9.a.
  https://zenodo.org/records/21809415 — **preprint non
  peer-reviewed**: citabile come audit auto-pubblicato, non come
  risultato verificato; l'inversione AB21/AB22 in 14 documenti va
  collazionata su GORILA prima di qualsiasi uso.

**Aggiornamento 2026-12-10 — nuove fonti** (dettagli e verifica
in `ACADEMIC_SOURCES.md` §9; nessun numero misurato modificato)

- Del Freo, M. e Zurbach, J., *Recueil des inscriptions en
  linéaire A. Supplément 1*, Études Crétoises 21.6, École
  française d'Athènes, Athènes 2024, LXIV+256 pp.,
  ISBN 978-2-86958-642-0 (+107 documenti, +427 segni; totale
  1.534 iscrizioni, 7.574 segni). Discrepanza di data: la
  recensione BMCR 2025 indica 2025, pp. 255.
- Kanta, A., Nakassis, D., Palaima, T. e Perna, M., «An
  archaeological and epigraphical overview of some inscriptions
  found in the Cult Center of the city of Knossos (Anetaki
  plot)», *Ariadne* Suppl. 5 (2025), 27–43,
  DOI 10.26248/ariadne.vi.1841 (scettro d'avorio di Cnosso,
  KN Zg 57–58, ~119 segni; nessuna trascrizione pubblicata).
- Krawiec, A., «Linear A fractions. New values, new views»,
  *Pasiphae* 20 (2026), 353–390 (D=1/3 contro D=1/6 di Corazza
  2021; pagine da sommario LibraWeb).
- Salgarella, E., *Writing in Bronze Age Crete: ‘Minoan’ Linear
  A*, Cambridge Elements, Cambridge Univ. Press, 2025,
  DOI 10.1017/9781009520041.
- Davis, B., *The Undeciphered Aegean Scripts: Linguistic
  Investigations into the Languages They Encode*, Cambridge
  Univ. Press, 2026, 529 pp., ISBN 978-1-009-56234-8.
- Davis, B., «Syllabotactic investigation into the text on the
  Phaistos Disk», *Annual of the British School at Athens*,
  2026, 1–34, DOI 10.1017/S0068245426100446 (verifica parziale:
  DOI e rivista via fonti secondarie; abstract non aperto).
- Davis, B., «Recent linguistics-based advances in the study of
  Linear A», in Salgarella e Petrakis (eds.) 2026, pp. 43–60.
- Anastasiadou, M., «Names on roundels?», in Salgarella e
  Petrakis (eds.) 2026, pp. 35–42.
- Donnelly, C., «Cycladic Linear A and connections between
  scripts», in Salgarella e Petrakis (eds.) 2026, pp. 61–76.
- Hogan, R., «Creating a network graph from the Linear A
  tablets», in Salgarella e Petrakis (eds.) 2026, pp. 77–94.
  Confronto con l'algoritmo 15 fatto il 2026-12-10 in
  `HOGAN_NETWORK_COMPARISON.md` (grafo entità–entità, nessuna
  aggregazione (sito, glossa) pubblicata, nessuna modifica
  all'algoritmo 15).
- LaMonica, C. R., «Digital approaches to interdisciplinary
  Minoan datasets and resources», in Salgarella e Petrakis
  (eds.) 2026, pp. 95–.
- Montecchi, B., Streccioni, M. e Ferrara, S., «A Linear A
  Offspring or a Multi-Source Creation? Some Remarks on the
  Origin of the Phaistos Disk and the Arkalochori Axe», in
  *Writing from Invention to Decipherment*, Oxford Univ. Press,
  2024 (pagine nel volume non verificate).
- Corazza, M., «Computational methods applied to undeciphered
  scripts from the Aegean and Cyprus: Linear A and
  Cypro-Minoan», tesi di dottorato, Univ. di Bologna, 2023,
  DOI 10.48676/unibo/amsdottorato/10975.
- Corazza, M., *Computational Methods for Undeciphered
  Scripts*, Bologna Univ. Press, 2024,
  DOI 10.30682/9791254774038, CC BY 4.0, peer-reviewed.
- Santamaria, A., «From images to signs: Cretan Hieroglyphic
  and Linear A in context», tesi di dottorato, Univ. di
  Bologna, 2023, DOI 10.48676/unibo/amsdottorato/11010.
- Papavassileiou, K. e Kosmopoulos, D., «Restoring Mycenaean
  Linear B ‘A&B’ series tablets using supervised and transfer
  learning», *ML4AL 2024*, 115–129,
  DOI 10.18653/v1/2024.ml4al-1.13.
- LaMonica, C. R. e Foka, A. (eds.), *Evolving Perspectives on
  Digital Classics*, Routledge, 2025, ISBN 9781032899824.
- Braović, M., Krstinić, D., Štula, M. e Ivanda, A., «A
  Systematic Review of Computational Approaches to Deciphering
  Bronze Age Aegean and Cypriot Scripts», *Computational
  Linguistics* 50(2) (2024), 725–779,
  DOI 10.1162/coli_a_00514, CC BY-NC-ND 4.0 — **citazione ora
  completa** (titolo e rivista erano «da verificare» sopra).

**Non citare come confermate:** rivendicazioni di decifrazione non
peer-reviewed (es. Carson 2025 su Medium; Di Mino, rivendicazione
semitica in corso di peer review secondo la stampa; Patria
Pugliese 2025, ipotesi proto-dorica, Zenodo record 17928152 —
solo come ipotesi non consensuale).

**Fonti salvate nella piattaforma (2026-12-10, estese 2026-12-11).**
Le 55 fonti (43 sopra + 12 contesto storico generale §11) sono
salvate in forma strutturata in `academic_sources.json`
(`ACADEMIC_SOURCES_INTEGRATION.md`): endpoint
`GET /api/advanced/academic-sources` (filtri `?category=` e `?year=`)
e `GET /api/advanced/academic-sources/summary`, sezione UI
`sec-academic-sources`. Per categoria: 25 articoli peer-reviewed,
7 atti, 5 monografie, 5 risorse di progetto, 3 edizioni primarie,
3 capitoli handbook, 2 dataset, 2 istituzionali, 2 tesi, 1 preprint.
Limiti: 13 voci senza DOI né URL, 6 senza anno (campi null dichiarati).

<!-- /coderabbit-ai-generated:v1 -->
