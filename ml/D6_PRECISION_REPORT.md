# Knossos Algorithm — Precisione del rilevatore D6' (v5): analisi dei falsi positivi e 12 varianti testate

> **Nota sulla valutazione (2026-12-10):** i verdetti binari GO / NO-GO usati in questo report sono **verdetti storici, sostituiti il 2026-12-10** dal quadro a tre livelli di `ml/EVALUATION_FRAMEWORK.md` (corroborato / compatibile ma non provato / non supportato o inconcludente). I numeri misurati restano invariati. La Lineare A è indecifrata: nessuna misura interna prova che un'analisi sia giusta o sbagliata nel merito linguistico; il riferimento per il merito sono gli studi di esperti e accademici (GORILA, Godart e Olivier, e le edizioni citate in `RESEARCH.md`).

Data: 2026-12-10. Solo locale, solo lettura di `corpus.db`. Tipo ML
stabilito in `ML_PLAN.md` invariato. **Nessuna variante è GO: nulla è
stato integrato** — `detect_logogram_candidates`, endpoint
`/api/advanced/logogram-candidates`, UI e numeri pubblicati restano
quelli v4 (D6'). Regole ML rispettate: split per tavoletta
sito×contesto, soglie/regole scelte SOLO su val (intervalli SOLO dal
train), misurate una sola volta sul test, media su 5 seed
(42, 1, 7, 123, 2026) con deviazione standard, niente dati sintetici,
niente etichette inventate, niente decifrazione, niente glosse
inventate, **mai l'identità del segno target come feature**.

Riferimento D6' (v4, riprodotto esattamente qui): in-sample 434
candidati, TP 124, FP 310, FN 98 (P 28,6%, R 55,9%, F1 37,8%);
held-out **P 26,8% ± 6,7, R 54,7% ± 7,8, F1 35,8% ± 7,4**
(per seed F1: 40,7 / 33,3 / 47,7 / 29,8 / 27,5; n positivi di test
31–35 per seed, 162 in totale). FP: 308 sillabogrammi, 1 numero,
1 frazione, 0 lacune. ~3 falsi allarmi su 4.

Criterio GO pre-registrato (dal task, uguale a v4 combinazioni):
**ΔF1 medio held-out ≥ +2,0 punti E richiamo non in calo di > 10
punti** rispetto a D6'. Script: `ml/d6_precision.py`. Dati:
`ml/d6_precision_results.json`.

## Sintesi delle decisioni

| Variante | F1 held-out | ΔF1 | ΔR | Esito |
|---|---|---|---|---|
| D6' (riferimento) | **35,8% ± 7,4** | — | — | — |
| (a) qty in intervallo per merce (quantili su val) | 36,3% ± 7,0 | +0,5 ± 1,2 | −1,3 ± 1,6 | **NO-GO** |
| (b1) altro logogramma in tavoletta | 28,8% ± 9,4 | −7,0 ± 4,6 | −16,2 ± 6,6 | **NO-GO** |
| (b2) sito con logogrammi in train | 35,8% ± 7,4 | 0,0 | 0,0 | **NO-GO (no-op)** |
| (b3) merce coerente [p10,p90] | 28,8% ± 10,7 | −7,1 ± 5,4 | −21,8 ± 5,9 | **NO-GO** |
| (c) ML soglie per contesto (MERCE vs TOTALE) | 36,0% ± 8,1 | +0,2 ± 0,8 | −1,2 ± 1,5 | **NO-GO** |
| (c) controllo soglia unica | 36,2% ± 8,0 | +0,3 ± 0,7 | −1,2 ± 2,4 | **NO-GO** |
| (d) NON primo in riga | 38,1% ± 7,5 | +2,2 ± 3,1 | **−19,7 ± 4,0** | **NO-GO (richiamo)** |
| (e1) NON primo in riga OR in_header | 37,8% ± 7,5 | +2,0 ± 3,1 | **−19,7 ± 4,0** | **NO-GO (richiamo)** |
| (e2) quantità valorizzata | 36,1% ± 7,7 | +0,3 ± 2,0 | −3,2 ± 3,5 | **NO-GO** |
| (e3) prev≠quantità AND qty valorizzata | 38,4% ± 8,2 | +2,5 ± 4,1 | **−19,1 ± 6,0** | **NO-GO (richiamo)** |
| (e4) NON primo in riga AND qty≥6 | 36,2% ± 5,2 | +0,4 ± 4,4 | −28,3 ± 5,4 | **NO-GO (richiamo)** |
| (e5) prev=parola OR qty≥21 OR in_header | 33,8% ± 6,8 | −2,0 ± 6,2 | −25,9 ± 6,4 | **NO-GO** |

Lettura in una riga: **ogni filtro che alza davvero la precisione
taglia il richiamo di ~20 punti** (i veri positivi e i falsi positivi
si sovrappongono sulle stesse feature strutturali); i filtri che
conservano il richiamo non alzano la precisione. Le tre varianti che
superano la soglia di F1 in media — (d) +2,2, (e1) +2,0, (e3) +2,5 —
la superano solo comprando precisione con richiamo (−19/−20 punti),
quindi **falliscono il secondo ramo del criterio GO e sono NO-GO**.
La variante (e4) è un flag ad alta precisione (P 58,3% ± 9,4, R 26,4%)
paragonabile a D7 (P 55,6% ± 3,8, R 17,1%): è solo un'osservazione,
**non integrata** (vedi §5).

---

## 1. Analisi dei 308 falsi positivi sillabogrammi (in-sample, descrittiva)

Popolazione: 434 candidati D6' (124 TP logogrammi, 310 FP: 308
sillabogrammi, 1 numero, 1 frazione). L'analisi per segno è solo
descrittiva: **nessun filtro usa il sign_id del candidato**.

### 1.1 Quali segni sono (top per frequenza, solo descrizione)

| Segno | Traslitterazione | n FP |
|---|---|---|
| AB030 | ni | 32 |
| A304 | *304 | 17 |
| A303 | *303 | 16 |
| A622 | *622 | 15 |
| A618 | *618 | 14 |
| A610 | *610 | 13 |
| A608 | *608 | 10 |
| A574 | *574 | 9 |
| AB067 | ki | 6 |
| A308 | *308 | 6 |
| A579 | *579 | 6 |

I primi 8 segni coprono 127/310 FP (41,0%). Sono quasi tutti segni
della serie A non decifrati (*304, *303, *622, …) più AB030 (`ni`).
**AB030 è il sillabogramma `ni`, mai logogramma nel nostro corpus**
(vedi `ml/LOGOGRAMS_REPORT.md`: NI/FIC=AB030 non verificata): le sue
32 occorrenze sono falsi positivi per tipo noto del corpus, e questa
analisi **non** lo riabilita come logogramma. I 5 segni logogramma
veri (TP) sono AB120 (GRA, 42), AB131A (VIN, 34), AB122 (OLIV, 21),
A100-102 (VIR, 18), A302 (OLE, 9).

Per tipo di unità i FP sono: **segno_singolo 304**, sigla_acrofonica 4,
quantità 2 (unità quantità di 1 segno seguite da un'altra quantità).
Nessun FP è una parola di 1 segno: i FP sono segni singoli isolati
nella struttura della tavoletta, non parole corte.

### 1.2 Contesto, sito, posizione

- Contesto: FP in PAGINA_MERCE 231, PAGINA_TOTALE 79; TP 102 / 22
  (P 30,6% in MERCE, 21,8% in TOTALE).
- Sito: FP HT 238 (76,8%), KH 30, TY 12, ZA 10, PH 9, ARKH 7, KN 2,
  PE 2; TP HT 87, KH 12, ZA 11, ARKH 7, PH 3, PE 2, PYR 1, TY 1.
  Precisione per sito: ZA 11/21 = 52%, ARKH 7/14 = 50%, PE 2/4 = 50%,
  KN 2/4 = 50%, KH 12/42 = 29%, HT 87/325 = 27%, PH 3/12 = 25%,
  TY 1/13 = 8% — n troppo piccoli per un filtro per sito (vedi b2).
- **Primo in riga: il separatore più forte.** FP primi in riga 204/310
  (65,8%) contro TP 47/124 (37,9%). P tra i non-primi-in-riga: 77/183
  = 42,1%; tra i primi-in-riga: 47/251 = 18,7%. I FP sono per lo più
  segni singoli che aprono una riga e sono seguiti da quantità.
- Posizione nella tavoletta: **non separa**. Quartili di posizione
  relativa TP/FP quasi identici (q1 0,31/0,32, mediana 0,57/0,56,
  q3 0,76/0,78). Riga: TP concentrati nelle righe 1–5 (83/124, 67%)
  contro FP 158/310 (51%) — debole.
- Quantità a fine riga: TP 103/124 (83%) contro FP 266/310 (86%) —
  non separa. Il candidato non è mai ultimo in tavoletta (TP e FP 0%).

### 1.3 Unità precedente (il contesto immediato)

| prev_utype | TP | FP | P nel gruppo |
|---|---|---|---|
| parola | 34 (27,4%) | 29 (9,4%) | 54,0% (= D7) |
| divisore | 17 | 21 | 44,7% |
| tablet_start | 3 | 3 | 50,0% |
| lacuna | 20 | 63 | 24,1% |
| **quantità** | **41 (33,1%)** | **184 (59,4%)** | 18,2% |
| segno_singolo | 8 | 3 | 72,7% (n=11) |
| logogramma | 1 | 6 | 14,3% |

Due fatti: (i) `prev=parola` è il segnale D7, già noto e già NO-GO
come rilevatore; (ii) **`prev=quantità` è anti-indicatore**: il 59,4%
dei FP segue una quantità (è il segno singolo che apre la riga
successiva dopo la quantità di fine riga precedente), contro il 33,1%
dei TP. Escludere `prev=quantità` porta P al 39,7% ma taglia il
richiamo a 37,4% (variante e3, NO-GO per richiamo). Inoltre
`prev=quantità` e primo-in-riga coincidono quasi del tutto:
primi-in-riga con prev≠quantità sono solo 26/251 (TP 6).

### 1.4 Quantità seguente

| Fascia quantità | TP | FP | P nel gruppo |
|---|---|---|---|
| 1–5 | 35 | 139 | 20,1% |
| 6–20 | 34 | 78 | 30,4% |
| 21–100 | 30 | 30 | 50,0% |
| >100 | 10 | 4 | 71,4% |
| solo frazione (<1) | 9 | 22 | 29,0% |
| 0 / non valorizzata | 6 | 37 | 14,0% |

Mediana TP 10 contro FP 3; media 42,6 contro 12,5. Le quantità grandi
separano (qty≥21: P 54,1%, ma R 18,0%) e le quantità 0/non valorizzate
sono quasi tutte FP (37/43). Ma la distribuzione si sovrappone
ovunque nel mezzo: qty 1–5 contiene 35 TP e 139 FP.
Quantità con frazione: TP 20/124 (16,1%), FP 46/310 (14,8%) — non separa.

Quantità per glossa (tutti i logogrammi seguiti da quantità, n=129;
mediana = valore centrale superiore, stessa definizione del brief v4):

| Glossa | n | min | p10 | p25 | mediana | p75 | p90 | max |
|---|---|---|---|---|---|---|---|---|
| GRA | 42 | 0 | 1 | 5 | 16 | 45 | 161 | 976 |
| VIN | 37 | 0 | 0 | 1 | 3 | 9 | 37 | 104 |
| VIR | 18 | 1 | 9 | 11 | 60 | 84 | 140 | 235 |
| OLIV | 22 | 0 | 1 | 1,25 | 3 | 15 | 31 | 93,5 |
| OLE | 10 | 0,5 | 2 | 4 | 10 | 12,5 | 17 | 100 |

Le mediane differiscono (VIR 60 contro VIN/OLIV 3), ma gli intervalli
si sovrappongono quasi tutti: l'unione [min,max] copre 0–976, cioè
**tutte** le quantità dei candidati (variante a1 = no-op, vedi §3).

### 1.5 Merce vicina e altri logogrammi in tavoletta

- Tavoletta con ≥1 altro logogramma: TP 90/124 (72,6%), FP 277/310
  (89,4%). **Il filtro (b1) va nella direzione sbagliata**: P con
  altro logogramma 24,5%, senza altro logogramma 50,7% (34 TP, 33 FP)
  ma R solo 15,3%. Le tavolette di merce con molti logogrammi
  contengono anche molti segni singoli FP.
- Unità dopo la quantità (next2): TP segno_singolo 47, lacuna 33,
  parola 21, tablet_end 12, logogramma 7; FP 120, 59, 63, 22, 36 —
  distribuzioni quasi uguali (next2=logogramma: P 16,3%, anti-indicatore
  debole; escluderlo: P 29,9%, R 52,7%, F1 in-sample 38,2%, dentro il
  rumore).
- In header: TP 39/124 (31,5%) contro FP 41/310 (13,2%) — P 48,8% nel
  gruppo in-header, ma R 17,6%: segnale ad alta precisione e basso
  richiamo, come D7.
- Ha ku-ro (TOTALE): TP 21/22, FP 78/79 — dentro TOTALE non separa.

### 1.6 Cosa NON separa

Posizione relativa nella tavoletta, quantità a fine riga, quantità con
frazione, unità dopo la quantità, presenza di ku-ro, numero di parole
della tavoletta (mediana TP 2, FP 3), numero di unità (mediana TP 21,
FP 27). Il segnale strutturale è saturo a questo livello: i FP sono
segni singoli in posizioni e contesti quasi identici a quelli dei
veri logogrammi.

---

## 2. Metodo

Per ogni riga-segno di `rowsA` (10.461 righe, 222 logogrammi) si
costruisce la maschera D6' (unità di esattamente 1 segno, contesto
PAGINA_MERCE/TOTALE, unità seguente = quantità, tipo ≠ lacuna) e le
feature strutturali della riga (quantità esatta, primo-in-riga,
in_header, prev_utype, altri logogrammi della tavoletta e loro glosse,
sito, contesto). **Mai il sign_id del candidato.** Le glosse degli
ALTRI logogrammi della tavoletta sono usate solo nelle varianti (b1)
e (b3) come contesto (stessa convenzione della feature
`n_logo_other_b` del modello NB v4 integrato, che conta gli altri
logogrammi della tavoletta); l'identità del segno target non entra
in nessuna variante.

Protocollo per seed (42, 1, 7, 123, 2026), split per tavoletta
stratificato per (sito, contesto), identico a v3/v4:

- **(a)** intervalli per glossa dalle quantità dei logogrammi di
  TRAIN seguiti da quantità (qualsiasi contesto; n per glossa in
  train: GRA 23–34, VIN 23–30, VIR 12–16, OLIV 12–17, OLE 5–9 —
  piccolo, specie OLE). Coppia di quantili scelta su val tra
  (min,max), (p10,p90), (p25,p75) a massimo F1 su val (parità:
  intervallo più largo).
- **(b1/b2/b3)** regole fisse (nessun parametro da scegliere):
  (b1) n_logo_other ≥ 1; (b2) sito con ≥1 logogramma in train;
  (b3) esiste un altro logogramma in tavoletta la cui glossa ha
  intervallo [p10,p90] da train contenente la quantità del candidato.
- **(c)** NB alpha 0,1 feat_dist riallenato per seed solo sulle righe
  ambigue di train (stesso modello v4); p(logogramma) grezza
  (temperatura 1,0, come in v4: la temperatura preserva l'argmax ma
  qui si usa la probabilità per sogliarla). Soglie scelte su val a
  massimo F1, griglia 0,5/0,6/0,7/0,8/0,9/0,95/0,99, **separate per
  contesto** (MERCE vs TOTALE; parità: soglia più bassa). Controllo:
  soglia unica con la stessa griglia.
- **(d), (e1)–(e5)** regole fisse dai segnali del §1.

**Avvertenza onesta sul residuo di ottimismo.** La FAMIGLIA di
varianti è stata scelta dopo aver guardato le distribuzioni
in-sample dei falsi positivi su tutto il corpus (§1): resta un
residuo di ottimismo nella scelta della famiglia (come in v3/v4,
dove la regola era scelta sull'intero corpus). I parametri di ogni
variante (intervalli, soglie) sono invece scelti solo su train/val
di ogni seed. I numeri held-out vanno letti con questa cautela; i
numeri in-sample (§4) sono riportati solo come diagnostica e
favoriscono le regole.

---

## 3. Risultati held-out (5 seed)

### 3.1 Tabella principale

F1/R/P = media ± ds su 5 seed; Δ = differenza appaiata per seed
contro D6' (stesso test). n positivi di test per seed: 35 / 31 / 33 /
32 / 31 (totale 162).

| Variante | P | R | F1 | ΔF1 | ΔR | ΔF1>0 |
|---|---|---|---|---|---|---|
| D6' | 26,8% ± 6,7 | 54,7% ± 7,8 | 35,8% ± 7,4 | — | — | — |
| (a) qty intervallo | 27,6% ± 5,9 | 53,4% ± 9,3 | 36,3% ± 7,0 | +0,5 ± 1,2 | −1,3 ± 1,6 | 1/5 |
| (b1) altro logo | 23,3% ± 8,3 | 38,5% ± 11,6 | 28,8% ± 9,4 | −7,0 ± 4,6 | −16,2 ± 6,6 | 0/5 |
| (b2) sito train | 26,8% ± 6,7 | 54,7% ± 7,8 | 35,8% ± 7,4 | 0,0 | 0,0 | 0/5 |
| (b3) merce coerente | 25,6% ± 9,6 | 32,9% ± 12,2 | 28,8% ± 10,7 | −7,1 ± 5,4 | −21,8 ± 5,9 | 1/5 |
| (c) ML per contesto | 27,6% ± 7,9 | 53,5% ± 8,2 | 36,0% ± 8,1 | +0,2 ± 0,8 | −1,2 ± 1,5 | 1/5 |
| (c) soglia unica | 27,8% ± 8,5 | 53,5% ± 6,7 | 36,2% ± 8,0 | +0,3 ± 0,7 | −1,2 ± 2,4 | 1/5 |
| (d) non primo in riga | 41,9% ± 9,0 | 35,0% ± 6,7 | 38,1% ± 7,5 | +2,2 ± 3,1 | −19,7 ± 4,0 | 4/5 |
| (e1) non primo OR header | 41,2% ± 8,7 | 35,0% ± 6,7 | 37,8% ± 7,5 | +2,0 ± 3,1 | −19,7 ± 4,0 | 4/5 |
| (e2) qty valorizzata | 27,9% ± 6,6 | 51,5% ± 8,5 | 36,1% ± 7,7 | +0,3 ± 2,0 | −3,2 ± 3,5 | 3/5 |
| (e3) prev≠qty AND qty val. | 41,9% ± 9,2 | 35,6% ± 7,9 | 38,4% ± 8,2 | +2,5 ± 4,1 | −19,1 ± 6,0 | 4/5 |
| (e4) non primo AND qty≥6 | 58,3% ± 9,4 | 26,4% ± 3,8 | 36,2% ± 5,2 | +0,4 ± 4,4 | −28,3 ± 5,4 | 3/5 |
| (e5) prev=parola OR qty≥21 OR header | 41,0% ± 7,4 | 28,8% ± 6,2 | 33,8% ± 6,8 | −2,0 ± 6,2 | −25,9 ± 6,4 | 2/5 |

### 3.2 Per seed (F1)

| Seed | D6' | (a) | (c) per-ctx | (d) | (e1) | (e3) | (e2) |
|---|---|---|---|---|---|---|---|
| 42 | 40,7 | 40,7 | 40,7 | 45,9 | 45,2 | 45,9 | 42,9 |
| 1 | 33,3 | 33,3 | 33,3 | 31,6 | 31,0 | 28,6 | 30,1 |
| 7 | 47,7 | 47,7 | 49,4 | 48,4 | 48,4 | 50,0 | 47,7 |
| 123 | 29,8 | 29,2 | 29,2 | 30,5 | 30,5 | 32,3 | 30,1 |
| 2026 | 27,5 | 30,4 | 27,5 | 33,9 | 33,9 | 35,1 | 29,8 |

La variabilità tra seed è grande (D6' F1 27,5–47,7): con 31–35
positivi di test per seed, differenze sotto i ~2 punti sono rumore.

### 3.3 Note per variante

- **(a) NO-GO.** La val sceglie (min,max) — cioè nessun filtro — in
  3/5 seed e (p10,p90) in 2/5 (seed 123, 2026). Anche con (p10,p90)
  fissato, l'unione degli intervalli è larga ([0,3–196] circa):
  in-sample toglie 51 FP ma anche 14 TP (F1 37,2% contro 37,8%).
  La quantità "tipica per merce" non separa, come già in v3 (D11).
- **(b1) NO-GO, direzione sbagliata.** Pega in 5/5 seed (ΔF1 −7,0):
  le tavolette con altri logogrammi contengono proporzionalmente
  più FP che TP (§1.5). Richiedere "altra merce" peggiora.
- **(b2) NO-GO, no-op esatto.** In tutti i 5 seed ogni sito dei
  candidati di test ha già logogrammi in train (13 siti: ARG, ARKH,
  HT, HTW, KH, KN, PE, PH, PK, PYR, SY, TH, TY, ZA — SY compare
  solo nel train del seed 123). Il filtro non scarta nulla: Δ 0,0.
  Un filtro per sito avrebbe senso solo con siti senza logogrammi
  attestati, che nel corpus non esistono tra i candidati.
- **(b3) NO-GO.** Peggio di (b1): richiede anche la coerenza di
  quantità, e perde altri TP (ΔR −21,8). La "merce coerente" non
  esiste come segnale: le quantità dei FP cadono negli stessi
  intervalli delle merci presenti in tavoletta.
- **(c) NO-GO.** Le soglie per contesto non battono la soglia unica
  (ΔF1 +0,2 contro +0,3) e non battono D6' (+0,2, dentro il rumore).
  Le soglie scelte su val sono instabili: MERCE 0,9 / 0,8 / 0,99 /
  0,5 / 0,95; TOTALE 0,5 / 0,9 / 0,5 / 0,99 / 0,95. La val di
  TOTALE ha ~3–4 positivi: la soglia TOTALE è scelta su un pugno
  di casi. Conferma v4 (D6' AND ML: ΔF1 +0,3): il ML non distingue
  i candidati D6' perché il loro contesto è quasi identico a quello
  dei veri logogrammi.
- **(d) NO-GO per richiamo.** È il miglior filtro singolo
  (P 41,9% ± 9,0, da 26,8%): ma taglia 47 TP in-sample e il richiamo
  held-out scende a 35,0% (ΔR −19,7 ± 4,0, in 5/5 seed oltre i
  −10 punti). ΔF1 +2,2 supera la soglia, ma il criterio GO richiede
  ENTRAMBI i rami. Come rilevatore generale è un peggioramento:
  trova meno logogrammi di D6'.
- **(e1) NO-GO per richiamo (e F1 sotto soglia di un soffio).**
  ΔF1 +1,98 (sotto +2,0) e ΔR −19,7: identica a (d) nel richiamo
  perché quasi tutti i candidati in-header non-primi-in-riga sono
  già dentro (d); l'OR recupera solo 5 TP in-sample.
- **(e2) NO-GO.** L'unico filtro che conserva quasi tutto il
  richiamo (ΔR −3,2 ± 3,5): toglie solo le quantità 0/non
  valorizzate (in-sample TP 118/124, FP 273/310). Ma la precisione
  sale solo a 27,9%: ΔF1 +0,3, rumore.
- **(e3) NO-GO per richiamo.** ΔF1 +2,5 (il più alto) ma ΔR −19,1
  ± 6,0 e ds del ΔF1 4,1 punti (più grande del guadagno medio):
  fragile, positivo in 4/5 seed ma con un seed negativo pesante
  (seed 1: F1 28,6 contro 33,3 di D6').
- **(e4) NO-GO per richiamo.** P 58,3% ± 9,4 (la più alta), ma R
  26,4% e ΔF1 +0,4: non è un rilevatore migliore. Vedi §5 per il
  ruolo di flag.
- **(e5) NO-GO.** Unione di tre segnali ad alta precisione:
  P 41,0% ma R 28,8%, F1 sotto D6' di 2,0 punti. L'OR non recupera
  abbastanza TP: i tre segnali si sovrappongono sugli stessi TP.

---

## 4. Numeri in-sample (diagnostica, favoriscono le regole)

Parametri da tutto il corpus (intervalli) o regole fisse. Non sono
i numeri da citare come prestazioni.

| Variante | P | R | F1 | TP | FP |
|---|---|---|---|---|---|
| D6' | 28,6% | 55,9% | 37,8% | 124 | 310 |
| (a) [min,max] | 28,6% | 55,9% | 37,8% | 124 | 310 |
| (a) [p10,p90] | 29,8% | 49,5% | 37,2% | 110 | 259 |
| (a) [p25,p75] | 27,5% | 41,9% | 33,2% | 93 | 245 |
| (b1) altro logo | 24,5% | 40,5% | 30,6% | 90 | 277 |
| (b3) merce coerente | 26,2% | 32,0% | 28,8% | 71 | 200 |
| (d) non primo in riga | 42,1% | 34,7% | 38,0% | 77 | 106 |
| (e1) non primo OR header | 42,5% | 36,9% | 39,5% | 82 | 111 |
| (e2) qty valorizzata | 30,2% | 53,2% | 38,5% | 118 | 273 |
| (e3) prev≠qty AND qty val. | 41,0% | 36,9% | 38,9% | 82 | 118 |
| (e4) non primo AND qty≥6 | 57,1% | 25,2% | 35,0% | 56 | 42 |
| (e5) prev=parola OR qty≥21 OR header | 46,5% | 32,4% | 38,2% | 72 | 83 |

Già in-sample nessuna variante supera D6' di +2,0 punti di F1 con
richiamo entro −10 punti: il miglior F1 in-sample con R ≥ 45,9% è
(e2) 38,5% (+0,7). Il controllo held-out conferma: il guadagno
in-sample di (d)/(e1)/(e3) è quasi tutto richiamo perso, non
precisione guadagnata in modo stabile.

---

## 5. Flag ad alta precisione (osservazione, NON integrata)

La variante (e4) — D6' AND non-primo-in-riga AND qty≥6 — ha
P held-out **58,3% ± 9,4** e R 26,4% ± 3,8, contro D7 (P 55,6% ±
3,8, R 17,1% ± 4,2). Ha quindi precisione paragonabile o superiore a
D7 con richiamo superiore, e in-sample P 57,1% (TP 56, FP 42).
**Non è integrata**: (i) è NO-GO come variante del rilevatore
(ΔF1 +0,4, ΔR −28,3); (ii) la sua famiglia è stata scelta dopo
aver guardato i dati in-sample, quindi la P held-out ha residuo di
ottimismo da selezione; (iii) la ds della precisione (9,4 punti) è
grande. Resta un'osservazione per Vincenzo e per la revisione
esterna: se un secondo flag ad alta precisione servisse accanto a
D7, (e4) è il candidato da validare con un protocollo indipendente
(scelta della regola su un sottoinsieme e misura su tavolette mai
usate per la scelta), non un'integrazione di questo lavoro.

---

## 6. Decisioni e non-integrazione

- **Nessuna variante è GO: nulla è stato integrato.**
  `detect_logogram_candidates` in `advanced_algorithms.py`,
  `GET /api/advanced/logogram-candidates` in `main.py`,
  `static/index.html` (sezione `sec-sign-type-ml`, id invariati) e
  i numeri pubblicati restano quelli v4. D7 resta l'unico flag ad
  alta precisione integrato.
- Test aggiunti in `check_all.py` §1c per il **non-cambiamento**:
  D6' invariato (434 candidati, TP 124, FP 310, FN 98); il FP
  primo-in-riga ARKH3A seq 8 (AB131B, seguito da quantità 2) e il FP
  con quantità 0 non valorizzata HT23A seq 2 (A303) sono ancora
  candidati — cioè nessun filtro posizionale o di quantità è stato
  integrato; `ml/d6_precision_results.json` presente con riferimento
  F1 0,3582 e tutte le 12 varianti NO-GO.
- Documentazione aggiornata: `README_FIX.md` (sezione v5),
  `ML_PLAN.md` §9, questo report.
- Verifiche: `./check.sh` TUTTO OK (vedi §7).

## 7. Limiti

- **Dati piccoli.** Test: 31–35 logogrammi per seed (162 totali);
  val: 23–34 positivi (TOTALE ~3–4 per seed) — le soglie per
  contesto (c) e le scelte su val sono instabili. Intervalli per
  glossa da train piccoli (OLE 5–9 quantità per seed).
- **Residuo di ottimismo nella scelta della famiglia** (vedi §2):
  le varianti nascono dall'analisi in-sample dei FP; i numeri
  held-out sono onesti sui parametri, non sulla scelta della
  famiglia.
- **Segnale strutturale saturo.** D6' + D7 + ML (v4) + 12 varianti
  qui: nessun filtro strutturale alza F1 di ≥2 punti senza perdere
  ~20 punti di richiamo. I FP sono segni singoli nelle stesse
  posizioni, con le stesse quantità e gli stessi vicini dei veri
  logogrammi. Ulteriori filtri sullo stesso livello di feature
  (contesto, quantità, posizione, vicini) hanno reso atteso
  prossimo allo zero; servirebbero informazioni nuove (collazione
  GORILA, revisione esterna) o un altro livello di evidenza, non
  un'altra combinazione delle stesse feature.
- **Richiamo 0 fuori da MERCE/TOTALE** per costruzione, invariato.
- **Niente è stato cambiato nel corpus, nei dati di terzi o nelle
  licenze.** Corpus, sito e API invariati salvo documentazione e
  test; `./check.sh` TUTTO OK (vedi sotto).

## Riproducibilità

- `ml/d6_precision.py` → `ml/d6_precision_results.json`
  (analisi FP in-sample, in-sample delle varianti, held-out 5 seed
  con parametri da train/val, decisioni).
- Verifica finale: `./check.sh` **TUTTO OK — 295 controlli, 0 FAIL**
  (tokenizer 22, database 38, corpus_tools 27, advanced_algorithms 91,
  scraper 18, main 50, check_all 49; erano 292 prima della v5, +3
  controlli §1c per il non-cambiamento).
