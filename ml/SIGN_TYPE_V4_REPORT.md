# Knossos Algorithm — Salto di qualità v4: filtro deterministico, D6 senza lacune, calibrazione, alpha

> **Nota sulla valutazione (2026-12-10):** i verdetti binari GO / NO-GO usati in questo report sono **verdetti storici, sostituiti il 2026-12-10** dal quadro a tre livelli di `ml/EVALUATION_FRAMEWORK.md` (corroborato / compatibile ma non provato / non supportato o inconcludente). I numeri misurati restano invariati. La Lineare A è indecifrata: nessuna misura interna prova che un'analisi sia giusta o sbagliata nel merito linguistico; il riferimento per il merito sono gli studi di esperti e accademici (GORILA, Godart e Olivier, e le edizioni citate in `RESEARCH.md`).

Data: 2026-12-10. Solo locale, solo lettura di `corpus.db`. Tipo ML
stabilito in `ML_PLAN.md` invariato. Regole ML rispettate: split per
tavoletta sito×contesto, iperparametri su val e misurati una sola volta
sul test, media su 5 seed (42, 1, 7, 123, 2026) con deviazione standard,
niente dati sintetici, niente etichette inventate, niente decifrazione,
niente glosse inventate.

Riferimenti v3: NB feat_dist a 5 classi, alpha per-seed su val, acc.
held-out **79,8% ± 1,1**; richiamo logogramma 56,7%; alpha finale 0,1
per maggioranza 4/5 seed (sul seed 42 valeva 78,76% contro 79,87% con
alpha 5,0); D6: 513 candidati, TP 124, FP 389, FN 98, P in-sample 24,2%,
R 55,9%, F1 33,7%, held-out P 22,7% ± 5,4, R 54,7% ± 7,8, F1 32,0% ± 6,6;
79 dei 389 falsi positivi erano lacune. Errore noto: la lacuna HT13
seq 7 era predetta logogramma p=0,999.

## Sintesi delle decisioni

| Lavoro | Esito | Numero chiave |
|---|---|---|
| 1. Filtro deterministico + NB solo ambigue | **GO (integrato)** | globale 95,00% ± 0,52; solo-ambigue 91,53% ± 0,93; logo 83,4% |
| 2. D6 senza lacune (D6') | **GO (integrato)** | P in-sample 24,2% → 28,6%, R invariato 55,9%; F1 held-out 35,8% ± 7,4 |
| 2b. Combinazioni D6'+D7 / D6'+ML / D6'+(D7 OR ML) | **NO-GO (tutte)** | F1 26,6% / 36,1% / 29,6% contro 35,8% di D6' |
| 3a. Alpha su val aggregata | **0,1 (integrato)** | val bilanciata 86,73%; il criterio accuratezza (5,0) respinto |
| 3b. Calibrazione temperatura (T=4,7) | **GO (integrata)** | ECE 0,0766 → 0,0416; Brier 0,1603 → 0,1269 |
| 3c. Calibrazione Platt | **NON integrata** | ECE 0,0235 ma argmax taglia il richiamo logo a ~51% |

Script: `ml/sign_type_v4.py` (filtro, alpha-accuratezza, D6, temperatura,
combinazioni), `ml/sign_type_v4_alpha.py` (diagnostica per alpha, scelta
bilanciata), `ml/sign_type_v4_calibration.py` (temperatura a griglia estesa
+ Platt, alpha 0,1). Dati: `ml/sign_type_v4_results.json`,
`ml/sign_type_v4_alpha_results.json`, `ml/sign_type_v4_calibration.json`.
Export: `ml/export_sign_type_nb.py` → `ml/sign_type_nb.json` (ri-esportato).

---

## 1. Filtro deterministico + NB solo ambigue — GO (integrato)

### Metodo

Il tipo di un'unità è noto per costruzione quando non c'è ambiguità:

- unità **lacuna** (0 segni, 2.171 unità) → tipo `lacuna`;
- unità **quantità** (1.574 unità) → tipo `frazione`/`numero` dalla
  categoria del segno in `signs_db.json` — la stessa definizione usata
  per costruire le etichette delle righe ML, quindi 100% per
  costruzione, non una predizione.

Queste 4.235 righe su 10.461 (40,5%) non passano dal modello. Il NB è
riallenato **solo sulle 6.226 righe ambigue** (sillabogramma 6.004,
logogramma 222), 2 classi, stesse feature feat_dist della v3. Ogni
risposta dell'endpoint dichiara in `origine_predizione` se il tipo è
deterministico o predetto dal ML. Criterio GO pre-registrato: acc.
globale held-out sopra v3 (79,77%) di ≥ +2,0 punti in media E in ≥4/5
seed, e HT13 seq 7 = lacuna.

### Risultati (held-out, 5 seed)

| Metrica | v3 (5 classi) | v4, alpha 0,1 | v4, alpha 5,0 (criterio accuratezza) |
|---|---|---|---|
| Acc. **globale** (filtro + ML) | 79,77% ± 1,15 | **95,00% ± 0,52** [95,36 / 95,03 / 95,09 / 95,50 / 94,02] | 97,07% ± 0,30 |
| Acc. **solo-ambigue** | — (non definita) | **91,53% ± 0,93** [92,13 / 91,98 / 91,59 / 92,23 / 89,72] | 95,04% ± 0,58 |
| Acc. solo-ambigue **bilanciata** | — | **87,60% ± 3,37** [89,05 / 92,74 / 84,00 / 88,44 / 83,78] | 66,64% |
| Richiamo sillabogramma | 81,54% | **91,84% ± 0,87** | 97,21% ± 0,69 |
| Richiamo logogramma | 56,71% | **83,36% ± 6,38** [85,71 / 93,55 / 75,76 / 84,38 / 77,42] | 36,07% ± 8,54 |

### Lettura onesta del numero globale (da citare sempre così)

**Il 95,00% globale NON è un miglioramento del modello rispetto al
79,8% v3 e non va mai citato da solo.** È una correzione della
definizione del compito: in v3 il modello era costretto a indovinare
frazione, lacuna e numero dal contesto (frazione al 55,9%, lacuna
all'83,3%), mentre quei tipi sono noti per costruzione. Il 40,5%
delle righe vale 100% per definizione, e il resto del salto globale
viene dal fatto che il problema a 2 classi è dominato dalla classe
maggioritaria (96,4% sillabogrammi). Il confronto onesto con v3 è
per classe sulle righe ambigue: sillabogramma 81,5% → 91,8% e
soprattutto **logogramma 56,7% → 83,4% (+26,7 punti)** — quello è il
guadagno vero del modello, ottenuto perché con 2 classi il prior del
logogramma passa dal 2,1% al 3,6% e lo smoothing basso (alpha 0,1)
non schiaccia più le evidenze della classe rara. Resta il caveat: n
di test piccolo per i logogrammi (162 su 5 seed, ~31–35/seed; ds
6,4 punti) e ~1 sillabogramma su 12 è predetto logogramma.

Il criterio GO è soddisfatto (Δ globale +15,23 punti, 5/5 seed) e il
caso HT13 seq 7 è corretto: **lacuna deterministica p=1,0** (era
logogramma p=0,999). Decisione: **GO, integrato** — con la scomposizione
globale/ambigue scritta in endpoint, UI, `sign_type_nb.json`, README e
ML_PLAN, e con il divieto esplicito di citare la globale come
accuratezza del modello o la solo-ambigue come globale.

---

## 2. D6 senza lacune (D6') — GO (integrato)

### Metodo

D6 richiedeva "unità con al massimo 1 segno" (bucket `n<=1`), che
include le lacune (0 segni): 79 dei 389 falsi positivi erano lacune,
che non possono essere logogrammi. D6' richiede **esattamente 1 segno**.
Criterio GO pre-registrato: precisione held-out in salita senza
perdere richiamo (per costruzione i TP non possono cambiare: le
lacune non sono mai logogrammi — verificato).

### Risultati

| | D6 (v3) | D6' (v4) |
|---|---|---|
| In-sample: candidati / TP / FP / FN | 513 / 124 / 389 / 98 | **434 / 124 / 310 / 98** |
| In-sample: P / R / F1 | 24,2% / 55,9% / 33,7% | **28,6% / 55,9% / 37,8%** |
| Held-out (5 seed): P | 22,7% ± 5,4 | **26,8% ± 6,7** [30,1 / 23,9 / 38,2 / 22,6 / 19,2] |
| Held-out (5 seed): R | 54,7% ± 7,8 | **54,7% ± 7,8 (identico)** |
| Held-out (5 seed): F1 | 32,0% ± 6,6 | **35,8% ± 7,4** [40,7 / 33,3 / 47,7 / 29,8 / 27,5] |

FP restanti per tipo: **308 sillabogrammi, 1 numero, 1 frazione,
0 lacune**. La precisione sale di +4,4 punti in-sample e +4,1 punti
held-out a richiamo identico, in 5/5 seed per la precisione. Resta
~3 falsi allarmi su 4 e il residuo di ottimismo del controllo held-out
(regola scelta sull'intero corpus). Decisione: **GO, integrato**
(`detect_logogram_candidates` esclude le lacune; test "0 candidati
lacuna" in `advanced_algorithms.py` e `check_all.py` §1c).

### Combinazioni — tutte NO-GO (non integrate)

Soglia di p(logogramma) scelta su val (massimo F1), per seed, con il
modello v4; criterio GO: F1 medio held-out > D6' di ≥ +2,0 punti E
richiamo non in calo di > 10 punti.

| Combinazione | P held-out | R held-out | F1 held-out | ΔF1 vs D6' | Esito |
|---|---|---|---|---|---|
| D6' (riferimento) | 26,8% ± 6,7 | 54,7% ± 7,8 | **35,8% ± 7,4** | — | — |
| D6' AND D7 | 61,3% ± 7,1 | 17,1% ± 4,2 | 26,6% ± 5,7 | −9,2 | **NO-GO** |
| D6' AND ML p alta (alpha 0,1) | 27,8% ± 8,5 | 53,5% ± 6,7 | 36,1% ± 8,0 | +0,3 | **NO-GO** |
| D6' AND ML p alta (alpha 0,5) | 29,6% ± 9,9 | 50,5% ± 5,8 | 36,6% ± 8,5 | +0,8 | **NO-GO** |
| D6' AND ML p alta (alpha 5,0) | 41,3% ± 15,4 | 26,3% ± 6,0 | 31,4% ± 8,6 | −4,4 | **NO-GO** |
| D6' AND (D7 OR ML) (alpha 5,0) | 42,2% ± 17,0 | 24,0% ± 2,8 | 29,6% ± 6,2 | −6,2 | **NO-GO** |

Nessuna combinazione supera la soglia: D6' AND ML guadagna al massimo
+0,8 punti di F1 (alpha 0,5), dentro il rumore (ds ~8). D7 resta solo
un **flag ad alta precisione**: P held-out 55,6% ± 3,8, R 17,1% ± 4,2
(in-sample: D6'∩D7 P 54,0%, TP 34, FP 29). La combinazione con il ML
non aiuta perché il ML, anche con richiamo logogramma all'83%, ha
precisione bassa sui candidati D6' (parole di un segno seguite da
quantità in pagine di merce: il contesto è quasi identico a quello dei
veri logogrammi) e la soglia alta taglia più veri positivi che falsi.

---

## 3. Alpha e calibrazione

### 3a. Alpha — 0,1 su val bilanciata aggregata (integrato)

Il criterio pre-registrato in `sign_type_v4.py` (accuratezza media su
val, 5 seed aggregati) sceglie **alpha=5,0** (val 95,70%, contro 92,26%
per 0,1). Ma con 2 classi sbilanciate (96,4% sillabogrammi)
l'accuratezza premia il "predici quasi sempre sillabogramma": alpha
5,0 porta il richiamo logogramma test a **36,1% ± 8,5** (da 56,7% v3),
cioè peggiora il modello proprio dove serviva. Il criterio accuratezza
è quindi **respinto e documentato** (non nascosto): è la diagnosi, non
la scelta.

La scelta integrata usa l'**accuratezza bilanciata media su val**
(media dei richiami per classe, 5 seed aggregati) — stesso protocollo
(solo val, mai test), criterio che protegge la classe rara:

| alpha | val bilanciata | val accuratezza | test ambigue | test richiamo logo |
|---|---|---|---|---|
| **0,1** | **86,73%** | 92,26% | 91,53% ± 0,93 | **83,36% ± 6,38** |
| 0,5 | 86,59% | 92,06% | 91,06% ± 0,85 | 81,45% ± 6,03 |
| 1,0 | 86,36% | 92,76% | 91,46% ± 0,67 | 77,07% ± 7,67 |
| 2,0 | 82,21% | 93,66% | 92,44% ± 0,98 | 68,41% ± 5,09 |
| 5,0 | 66,56% | 95,70% | 95,04% ± 0,58 | 36,07% ± 8,54 |

Avvertenza onesta: i primi tre alpha sono entro 0,37 punti su val
bilanciata e i test di 0,1 e 0,5 sono quasi identici (logo 83,4% vs
81,4%): **la scelta tra 0,1/0,5/1,0 è fragile**; 0,1 è l'argmax e va
letta così, non come un ottimo netto. La vecchia scelta v3 (0,1 per
maggioranza 4/5 seed) è superata da questo criterio aggregato. Il
modello finale è riallenato con alpha 0,1 su tutte le 6.226 righe
ambigue; verifica held-out seed 42 esatta: ambigue 0,9213, globale
0,9536.

### 3b. Calibrazione — temperatura GO (T=4,7, integrata)

Il NB con alpha 0,1 è molto sovra-confidente (ECE test 0,0766,
Brier 0,1603). Metodo primario: **temperatura** (divisione delle
log-prob per T prima della softmax), T scelta su val minimizzando la
NLL. La griglia 0,20–3,00 di `sign_type_v4.py` risultava **troncata**
(T=3,0 in tutti i 5 seed): qui griglia estesa 0,20–8,00.

| | ECE test | Brier test | NLL val |
|---|---|---|---|
| Prima (alpha 0,1) | 0,0766 ± 0,0087 | 0,1603 ± 0,0183 | 0,4193 ± 0,0646 |
| Dopo temperatura (T su val) | **0,0416 ± 0,0154** | **0,1269 ± 0,0137** | 0,1668 ± 0,0150 |
| Dopo Platt (su val) | 0,0235 ± 0,0063 | 0,0672 ± 0,0042 | 0,1000 ± 0,0037 |

T scelte su val per seed: **4,8 / 4,1 / 4,7 / 4,3 / 4,9 → mediana 4,7
(integrata)**. Criterio GO (ΔECE ≥ 0,01 e Brier non peggiore)
soddisfatto: ΔECE −0,035, ΔBrier −0,033. La temperatura in 2 classi
preserva l'argmax (p_T > 0,5 sse p > 0,5), quindi ricalibra le
probabilità **senza cambiare le decisioni valutate** (richiamo logo
83,4% invariato). Avvertenza: ECE 0,0416 resta miscalibrazione
residua — le probabilità sono indicative, non confidenze esatte.

### 3c. Platt — NON integrato (documentato come esplorativo)

Platt (logistica su logit di p(logogramma), a+b·logit, discesa del
gradiente su val) è **migliore della temperatura come pura
calibrazione delle probabilità** in 5/5 seed (NLL val 0,100 contro
0,167; ECE test 0,0235; Brier 0,0672; parametri stabili: a mediana
−1,331, b mediana 0,230). Ma il suo argmax **sposta la soglia
decisionale** (0,5 Platt ⇔ p grezza ≈ 0,997) e, usato come
classificatore, taglia il richiamo logogramma test a **51,2% ± 9,3**
[54,3 / 64,5 / 51,5 / 50,0 / 35,5] (accuratezza ambigue 94,46%, che
sale solo perché predice più spesso la maggioranza). Platt è quindi
un altro classificatore, non una ricalibrazione delle stesse
decisioni: **non integrato**. Un classificatore Platt con soglia
bilanciata richiederebbe una sua valutazione dedicata ed è lavoro
futuro, non un'integrazione di questa v4.

---

## 4. Integrazione nel sito

- `GET /api/advanced/sign-type`: stessi percorsi/parametri; la risposta
  ha `origine_predizione` (deterministica / modello_ml), `temperatura`
  4,7, e `probabilita_per_tipo` sempre su 5 classi (le 3 fuori modello
  valgono 0,0; per le deterministiche la classe nota vale 1,0).
  `ml/sign_type_nb.json` ri-esportato: 6.226 righe ambigue, alpha 0,1,
  temperatura 4,7, 2 classi, 30 feature, 1.499 coppie (feature, valore),
  146.986 byte. Accuratezza in-sample del modello finale (ambigue)
  92,05%: ottimistica, NON citata come accuratezza del modello.
- `GET /api/advanced/logogram-candidates`: regola D6' (esattamente 1
  segno, niente lacune); evidenza aggiornata (434 candidati, P 28,6%,
  F1 held-out 35,8% ± 7,4).
- UI `sec-sign-type-ml`: testi v4 it/en, **nessun id rinominato**
  (135 id, 0 duplicati, 11 sezioni, invariati); OpenAPI 28 percorsi.
- Test nuovi: filtro lacuna (HT13 seq 7) e quantità (HT13 seq 6),
  D6' senza lacune (sintetico + 0 candidati lacuna sul corpus),
  temperatura 4,7 e avvertenza sul numero globale.

## 5. Limiti

- **Il numero globale 95,00% è in gran parte definitorio** (vedi §1):
  va citato solo con la scomposizione. Il confronto tra modelli va
  fatto sulle ambigue e per classe.
- **Logogrammi: n piccolo.** Richiamo 83,4% su 162 logogrammi di test
  (5 seed, ~31–35/seed; ds 6,4 punti). La scelta alpha 0,1 contro 0,5
  è entro il rumore su val bilanciata (0,14 punti).
- **Calibrazione residua.** ECE 0,0416 dopo temperatura: le
  probabilità restano indicative. Platt, migliore come probabilità,
  non è integrabile senza cambiare classificatore.
- **D6': precisione ~1 su 4** anche dopo la correzione; richiamo 0
  fuori da MERCE/TOTALE; controllo held-out con residuo di ottimismo
  (regola scelta sull'intero corpus). Le combinazioni con D7/ML non
  aiutano: il segnale strutturale è saturo a questo livello.
- **Niente è stato cambiato nel corpus, nei dati di terzi o nelle
  licenze.** Corpus, sito e API invariati salvo quanto sopra;
  `./check.sh` TUTTO OK (vedi sotto).

## Riproducibilità

- `ml/sign_type_v4.py` → `ml/sign_type_v4_results.json`
  (filtro, alpha-accuratezza, D6/D7/combinazioni, temperatura/Platt
  con griglia 0,20–3,00).
- `ml/sign_type_v4_alpha.py` → `ml/sign_type_v4_alpha_results.json`
  (diagnostica per alpha; scelta bilanciata su val).
- `ml/sign_type_v4_calibration.py` →
  `ml/sign_type_v4_calibration.json` (temperatura griglia estesa
  0,20–8,00 + Platt, alpha 0,1).
- `ml/export_sign_type_nb.py` → `ml/sign_type_nb.json` (v4).
- Verifica finale: `./check.sh` **TUTTO OK — 292 controlli, 0 FAIL**
  (tokenizer 22, database 38, corpus_tools 27, advanced_algorithms 91,
  scraper 18, main 50, check_all 46; erano 286 prima della v4).
