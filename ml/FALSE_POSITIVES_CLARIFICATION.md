# Chiarimento sui falsi positivi — prototipi a bassa precisione non sono funzionalità del sito

> **Nota sulla valutazione (2026-12-10):** i verdetti binari GO / NO-GO usati in questo report sono **verdetti storici, sostituiti il 2026-12-10** dal quadro a tre livelli di `ml/EVALUATION_FRAMEWORK.md` (corroborato / compatibile ma non provato / non supportato o inconcludente). I numeri misurati restano invariati. La Lineare A è indecifrata: nessuna misura interna prova che un'analisi sia giusta o sbagliata nel merito linguistico; il riferimento per il merito sono gli studi di esperti e accademici (GORILA, Godart e Olivier, e le edizioni citate in `RESEARCH.md`).
## Knossos Algorithm, 2026-12-10

**Decisione di Vincenzo (2026-12-10):** non servono prototipi pieni di falsi
positivi e ciò deve essere chiarito.

## 1. Principio

**Un prototipo con precisione bassa non è una funzionalità del sito.**
Non va presentato come rilevazione, identificazione o algoritmo di
riconoscimento. Va, al massimo, tenuto come diagnostica sperimentale
chiaramente separata, o rimosso dall'UI.

Conseguenze operative:

- Una funzionalità esposta in UI o API deve avere una precisione (o
  un'accuratezza, o un'esattezza deterministica) misurata e dichiarata, con
  fonte, e deve superare il cancello del suo problema — per un rilevatore
  di logogrammi, la maggioranza dei candidati deve essere vera (vedi §5).
- I risultati negativi restano documentati nei report ML (`ml/*.md`) e nei
  numeri verificati da `check_all.py`, ma non vanno presentati come
  funzionalità: un "no" documentato è ricerca, un "no" in UI è un
  prototipo che sembra un prodotto.
- Nessun numero cambia in questa operazione: cambiano solo esposizione
  (UI/API) ed etichette. Tutti i numeri sotto sono quelli già verificati
  nei report citati.

## 2. Audit di precisione — tutto ciò che è (o era) esposto

Classificazione: **(a)** pronta per il sito · **(b)** diagnostica
sperimentale, da tenere separata e chiaramente etichettata (o solo nei
report) · **(c)** da rimuovere dall'UI (e dall'API se non serve alla
ricerca).

### 2.1 Algoritmi deterministici 1–12 — (a) pronti, con limiti dichiarati

Calcoli esatti per costruzione (formula dichiarata, `Fraction` esatta
dove serve). L'esattezza è del calcolo, non del dato: i limiti sono in
`REPORT_PRECISIONE.md` e in `ERROR_ANALYSIS_KURO.md`.

| # | Algoritmo | Misura | Fonte |
|---|---|---|---|
| 1 | `solve_tablet_gaps` (lacune ku-ro) | Esatto per costruzione; **esito misurato: 10/39 = 25,6% plain, 11/39 = 28,2% con contesto**; tetto realistico ~33% senza collazione GORILA | `ERROR_ANALYSIS_KURO.md` |
| 2 | `compute_distributional_similarity` | Esatto per costruzione (coseno su vettori di contesto) | `README_FIX.md` §2 |
| 3 | `build_administrative_network` | Esatto per costruzione (centralità di Brandes) | `README_FIX.md` §2 |
| 4 | `detect_morpheme_boundaries` | Esatto per costruzione (entropia di Shannon) | `README_FIX.md` §2 |
| 5 | `compute_isolation_ratio` | Esatto per costruzione (isolate / totale) | `README_FIX.md` §2 |
| 6 | `link_tablet_faces` | Esatto per costruzione (facce a/b, subtotale ku-ro) | `ERROR_ANALYSIS_KURO.md` (HT122B 97 esatto) |
| 7 | `extract_collocations` | Esatto per costruzione (PMI); con `min_freq=2` sul corpus completo dà **0 risultati** — corretto, non un bug | `RESEARCH.md` §4 |
| 8 | `compute_sign_cooccurrences` | Esatto per costruzione (frequenza + Jaccard) | `README_FIX.md` |
| 9 | `extract_sign_ngrams` | Esatto per costruzione (n-grammi n=2,3 in parola) | `README_FIX.md` |
| 10 | `sign_distribution_by_site` | Esatto per costruzione (conteggi per sito/posizione) | `README_FIX.md` |
| 11 | `zipf_distribution` | Esatto per costruzione, **solo descrittiva**: campione troppo piccolo per testare la legge (622 tipi) | `RESEARCH.md` §4 |
| 12 | `detect_duplicates_and_anomalies` | Esatto per costruzione (testi identici, Δ numeriche esatte); 19 anomalie numeriche sul solo corpus reale | `ERROR_ANALYSIS_KURO.md` |

Nota sul n. 1: il 25,6% non è la precisione di un rilevatore — è la
frazione di totali ku-ro che tornano esattamente con i dati disponibili.
Il calcolo è esatto; il dato è incompleto (perdita di dati in 9/23
discrepanze). La distinzione resta scritta in UI e in `REPORT_PRECISIONE.md`.

### 2.2 Tipo di segno ML, livello A (13) — (a) pronto, con avvertenza obbligatoria

`GET /api/advanced/sign-type`, sezione `sec-sign-type-ml`. Naive Bayes
con filtro deterministico prima del ML. Fonte: `ml/SIGN_TYPE_V4_REPORT.md`
(5 seed, split per tavoletta sito × contesto).

- **Globale (filtro + ML): 95,00% ± 0,52** — ma il **40,5% delle righe
  (4.235/10.461) è deterministico al 100% per costruzione**; il numero
  globale NON è l'accuratezza del modello e non è confrontabile con il
  79,8% v3 come miglioramento del modello. Avvertenza scritta in
  endpoint, UI e docs.
- **Solo-ambigue (accuratezza del modello): 91,53% ± 0,93**, bilanciata
  87,60% ± 3,37; sillabogramma 91,84% ± 0,87; **logogramma (richiamo)
  83,36% ± 6,38** (da 56,71% v3, +26,7 punti; n di test piccolo, 162
  logogrammi su 5 seed).
- Calibrazione: temperatura T=4,7; ECE 0,0766 → 0,0416, Brier
  0,1603 → 0,1269. Le probabilità vanno lette come indicative.
- Ogni risposta dichiara in `origine_predizione` se il tipo è
  deterministico o predetto dal ML. Il modello NON è un rilevatore di
  logogrammi e non predice glosse.

Resta nel sito perché l'accuratezza sulle unità ambigue (91,5%) e il
richiamo logogramma (83,4%) sono misurati, con intervalli, e perché
l'avvertenza sul 40,5% deterministico impedisce di leggere il 95,0%
come accuratezza del modello.

### 2.3 Candidati logogramma D6' (ex 14) — (c) RIMOSSO da UI e API

`GET /api/advanced/logogram-candidates` (rimosso), sezione
`sec-sign-type-ml` (blocco rimosso). Regola: unità con esattamente 1
segno, in PAGINA_MERCE/TOTALE, seguita da quantità. Fonti:
`ml/SIGN_TYPE_V4_REPORT.md`, `ml/D6_PRECISION_REPORT.md`.

- **Held-out (5 seed): P 26,8% ± 6,7, R 54,7% ± 7,8, F1 35,8% ± 7,4.**
- In-sample (solo corpus, 434 candidati): **TP 124, FP 310, FN 98;
  P 28,6%, R 55,9%, F1 37,8%** (v3 con lacune: 513 candidati, P 24,2%,
  F1 33,7%).
- **~3 falsi allarmi su 4.** Delle 434 proposte, 310 sono sbagliate.
- 12 varianti testate in v5 (filtri su quantità, posizione, vicini,
  contesto, ML): **tutte NO-GO** — ogni filtro che alza davvero la
  precisione taglia ~20 punti di richiamo. Segnale strutturale saturo.

Era già etichettato onestamente in UI ("circa 3 falsi allarmi su 4, un
candidato non è un'identificazione certa"), ma l'etichetta non basta:
presentato come algoritmo 14, accanto a 12 calcoli esatti e a un modello
al 91,5%, veniva letto come una rilevazione. Per il principio del §1 è
stato rimosso, non demosso: una sezione "diagnostiche sperimentali" in
UI lo avrebbe comunque presentato come funzionalità del sito.

### 2.4 D6-matrice (v6) — (b) diagnostica, NON integrata

Rilevatore dalla matrice voci × campi (quantità più avanti nella stessa
voce, non necessariamente adiacente). Fonte: `ml/MATRIX_REDESIGN_REPORT.md`.
**GO debole** ma non integrato, su decisione pendente — e per il principio
del §1 la decisione è ora: **non integrare**.

- Held-out: **P 27,5% ± 5,6, R 65,2% ± 7,8, F1 38,5% ± 6,7** (ΔF1 +2,7
  ± 3,2 su D6', ΔR +10,5 ± 5,4; precisione quasi invariata, 27,5%
  contro 26,8%).
- In-sample: F1 41,8% (TP 153, FP 357, FN 69).
- Recupera 29 logogrammi con quantità non adiacente, ma resta un
  candidato su 4 circa vero: stessa classe di problema di D6'.

### 2.5 Flag ad alta precisione D7 ed e4 — (b) diagnostiche, non esposte

- **D7** (D6' + unità precedente = parola): **P held-out 55,6% ± 3,8,
  R 17,1% ± 4,2** (in-sample P 54,0%, TP 34 FP 29). È l'unico flag sui
  logogrammi sopra il 50% di precisione. Ma è un flag *dentro* i
  risultati D6', non una funzionalità autonoma: con la rimozione di D6'
  sparisce dal sito insieme a esso. Resta documentato in
  `ml/SIGN_TYPE_V4_REPORT.md` e `ml/D6_PRECISION_REPORT.md`.
- **e4** (v5: NON primo in riga AND qty≥6): **P 58,3% ± 9,4, R 26,4%** —
  osservazione **non integrata**: famiglia scelta sui dati in-sample
  (residuo di ottimismo), ds della precisione 9,4 punti. Da validare
  con protocollo indipendente prima di qualsiasi uso. Fonte:
  `ml/D6_PRECISION_REPORT.md`.

### 2.6 Embedding tipo/glossa 100% — NON un modello, NON citabile, NON integrare

Fonte: `ml/MATRIX_REDESIGN_REPORT.md`. L'embedding PPMI+SVD k=32 fa
**100,0% su tipo e glossa per leakage**: tipo e glossa sono funzioni
deterministiche dell'identità del segno, e l'embedding è un'impronta
dell'identità. Non è un modello, non è un'accuratezza, non va citato
come risultato e non va integrato. I logogrammi non si separano
nell'embedding (silhouette 0,091).

### 2.7 Altri prototipi ML — (b)/(c) mai esposti, restano offline

| Prototipo | Misura | Esito | Fonte |
|---|---|---|---|
| Transformer MLM (predizione segno mascherato) | top-1 test 12,3% [9,7–15,6] contro baseline trigramma 18,6% [15,4–22,3] | **NO-GO** | `ml/ML_REPORT.md` |
| Baseline n-gram bidirezionale pesata (riferimento offline) | top-1 test 19,8% [16,5–23,6], top-5 39,9% | Modello di riferimento per i sillabogrammi, **non esposto nel sito** | `ml/ML_BALANCING_REPORT.md` |
| Rilevatore binario logogrammi NB (contesto v2) | P 22,1% ± 5,4, R 53,0% ± 11,6, F1 30,9% ± 6,8 | **NO-GO come modello, SÌ come diagnostica** (~4 falsi allarmi su 5) | `ml/CONTEXT_RECOGNITION_V2_REPORT.md` |
| Livello B (glossa dal contesto) | 43,6% → 44,9%, Δ +1,29 ± 6,53 | **NO-GO, NON VALUTABILE** (test n≈31/seed) | `ml/ALGORITHM_V3_REPORT.md` |
| Prior di contesto / di merce | beta=0 in tutti i seed | **NO-GO** | `ml/CONTEXT_RECOGNITION_REPORT.md` |
| Focal loss (Transformer) | migliore γ=1,0: top-1 test 9,0% | **NO-GO** | `ml/ML_BALANCING_REPORT.md` |
| Tipo/glossa da campi voce (matrice, test onesto) | tipo solo-ambigue 91,71% ± 0,28, richiamo logo 88,79% ± 6,01 | **GO debole**, integrazione non decisa | `ml/MATRIX_REDESIGN_REPORT.md` |

## 3. Decisioni (2026-12-10)

| Funzionalità | Decisione | Motivo (numeri) |
|---|---|---|
| Algoritmi deterministici 1–12 | **(a) Tenuti** | Esatti per costruzione; limiti dichiarati (ku-ro 10/39 = 25,6% plain, 28,2% con contesto) |
| Tipo di segno ML (13) | **(a) Tenuto** | Solo-ambigue 91,53% ± 0,93, richiamo logogramma 83,4% ± 6,4; avvertenza obbligatoria sul 40,5% deterministico |
| Candidati logogramma D6' (ex 14) | **(c) Rimosso da UI e API** | P held-out 26,8% ± 6,7, ~3 falsi allarmi su 4; 12 varianti v5 tutte NO-GO |
| D6-matrice | **(b) Non integrato** | P 27,5% ± 5,6 — stessa classe di problema di D6' nonostante il GO debole |
| Flag D7 | **(b) Diagnostica nei report** | P 55,6% ± 3,8 ma R 17,1% e solo interno a D6'; sparisce dal sito con D6' |
| Flag e4 (v5) | **(b) Diagnostica, non integrata** | P 58,3% ± 9,4 con ds 9,4 e scelta in-sample; da validare |
| Embedding tipo/glossa 100% | **(c) Non citabile, non integrare** | Leakage: impronta dell'identità del segno |
| Transformer, livello B, prior, focal loss, NB binario | **(b)/(c) Offline, non esposti** | Tutti NO-GO documentati nei report ML |

Scelta tra rimozione e demozione di D6': **rimozione**. Una sezione
"Diagnostiche sperimentali — non sono rilevazioni" in UI avrebbe
comunque presentato il prototipo come parte del prodotto, con un
pulsante "Esegui" e un'area di output. La funzione resta in
`advanced_algorithms.py` (`detect_logogram_candidates`) con i suoi
self-test e con i controlli numerici in `check_all.py` §1c, usabile
direttamente da chi fa ricerca: l'endpoint HTTP non serviva alla
ricerca, serviva solo alla UI. Per questo è stato rimosso anche
l'endpoint (`GET /api/advanced/logogram-candidates` → 404).

## 4. Cosa è cambiato (2026-12-10)

- **UI (`static/index.html`):** rimosso il blocco "14. Candidati
  logogramma (regola D6')" dalla sezione `sec-sign-type-ml` (controlli
  `lc-top`, `lc-synth`, pulsante `btn-logogram-candidates`, output
  `out-logogram-candidates`, handler JS, chiavi i18n
  `h_logogram_candidates` / `note_logogram_candidates` IT/EN). La
  sezione ora contiene solo l'algoritmo 13 (tipo di segno ML). Testi
  `status_text` e `note_sign_type_ml` (IT/EN) aggiornati: 13 algoritmi,
  rimozione di D6' dichiarata con i numeri. **131 id, 0 duplicati,
  11 sezioni** (erano 135 id).
- **API (`main.py`):** rimossi handler `h_adv_logogram_candidates`,
  route `GET /api/advanced/logogram-candidates` e import di
  `detect_logogram_candidates`. **OpenAPI: 27 percorsi (26 route + `/`)**
  (erano 28). Commento v4 aggiornato con il principio e il rimando a
  questo documento.
- **Codice (`advanced_algorithms.py`):** `detect_logogram_candidates`
  resta come diagnostica di ricerca; docstring e commento di sezione
  marcano esplicitamente che NON è esposta in UI/API e che non va
  reintegrata senza il cancello del §5. Self-test invariati (91 controlli).
- **Test (`check_all.py`):** §1c mantiene i controlli numerici su D6'
  (434 candidati, TP 124, FP 310, FN 98; P 28,6%, R 55,9%, F1 37,8%;
  non-cambiamenti v5) perché i numeri restano documentati e verificati;
  rimossa la chiamata HTTP all'endpoint; OpenAPI 27 percorsi; controllo
  che l'endpoint risponda 404; UI 131 id; controllo che gli id `lc-*`
  e ogni riferimento a `logogram-candidates` siano assenti dalla pagina.
- **Docs:** `README_FIX.md` (nuova sezione + note datate alle sezioni
  v3/v4 su D6), `RESEARCH.md` (§4, §7, §9), `STRATEGY.md` (§1, §4),
  `ML_PLAN.md` §9, `PROMPT_v0_UI_ESTETICA.md` (id, endpoint, sezioni,
  algoritmi aggiornati: 13 algoritmi, 26 route + `/`, 131 id).
- **Non modificati:** `corpus.db`, `corpus_snapshot_2026-12-09/`,
  `cross_corpus_2026-12-10/`, `requirements.txt`, `vercel.json`,
  licenze, report ML esistenti. Nessun deploy, nessuna pubblicazione.

## 5. Cancello per un eventuale ritorno

Un rilevatore di logogrammi potrà tornare in UI/API solo se, misurato
con lo stesso protocollo (split per tavoletta sito × contesto, 5 seed,
soglie scelte solo su val/train, mai l'identità del segno target come
feature):

1. **precisione held-out ≥ 50%** (la maggioranza dei candidati è vera),
2. **F1 held-out ≥ F1 di D6' + 2,0 punti** (≥ 37,8%, stesso criterio GO
   di v4/v5),
3. **richiamo held-out non in calo di più di 10 punti** rispetto a D6'
   (≥ 44,7%, stesso secondo ramo del criterio v5),

e con decisione esplicita di Vincenzo. D7 (P 55,6%) ed e4 (P 58,3%)
superano il punto 1 da soli ma falliscono 2 e 3 (F1 26,6% e 36,2%,
richiamo 17,1% e 26,4%): da soli non bastano. Informazioni nuove
plausibili: collazione GORILA, revisione esterna — non un'altra
combinazione delle stesse feature (segnale strutturale saturo, v5).

## 6. Verifiche

- `./check.sh`: **TUTTO OK** — tokenizer 22, database 38, corpus_tools 27,
  advanced_algorithms 91, scraper 18, main 50, check_all 52 — **298 controlli, 0 FAIL**.
- `python main.py --test`: 50 OK, 0 FAIL (invariato).
- Conteggi finali: **13 algoritmi** (12 deterministici + 1 ML), **11 sezioni**,
  **131 id UI**, **27 percorsi OpenAPI** (26 route + `/`).
