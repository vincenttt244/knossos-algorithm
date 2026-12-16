# SigLA live: decodifica di database.js e confronto con la decodifica kaphtor

Data: 2026-12-10. Progetto: Knossos Algorithm (Lineare A).
Cartella: `cross_corpus_2026-12-10/sigla_live/` (dettagli e hash in `MANIFEST.md`).
I numeri del confronto incrociato già consegnati (`CROSS_CORPUS_REPORT.md`)
si riferiscono allo snapshot SigLA da 802 documenti (decodifica kaphtor)
e NON cambiano: qui si aggiunge il confronto col live da 827 documenti.

## Sintesi

- Il `database.js` live di SigLA è stato decodificato per intero con un
  decodificatore originale di questo progetto: **827 documenti, 5.184
  posizioni (4.789 lette), 1.417 parole, 490 voci nella mappa dei segni**.
- Il decodificatore è validato: ridecodificando la copia kaphtor con lo
  stesso codice si riproduce `sigla_db.json` esattamente (802 documenti,
  5.144 posizioni, 1.401 parole), con 2 sole differenze di URL in 2
  documenti (vedi §3).
- Live vs decodifica kaphtor (798 documenti comuni, 5.135 posizioni):
  **5.111 posizioni identiche (99,53%)**. Le differenze sono 24
  posizioni non identiche (18 con lettura o ruolo cambiati, 1 posizione
  aggiunta, 5 rinumerazioni pure a contenuto invariato), 10 parole con
  divisione cambiata, 29 documenti nuovi, 4 documenti rinominati/
  suddivisi. Nessuna divergenza è stata forzata o inventata.
- Live vs nostro corpus (1.712 tavolette, stesso metodo di
  `CROSS_CORPUS_REPORT.md`): **282 identiche grezze (37,2% delle 759
  presenti), 508 identiche sui soli segni noti (66,9%)**. Rispetto allo
  snapshot kaphtor (277 / 37,2% grezze; 502 / 67,4% sui segni noti) il
  live copre 14 tavolette in più; la concordanza percentuale è
  sostanzialmente invariata (grezza identica, sui segni noti −0,5 punti,
  dentro la variazione da 14 tavolette in più e 4 letture cambiate).
- Niente sostituisce il corpus. Le 4 letture cambiate e le 25 divergenze
  di lettura col nostro corpus sono l'elenco per la revisione esterna.

## 1. Metodo

### 1.1 Sorgenti

| Sorgente | Contenuto |
|---|---|
| Live `https://sigla.phis.me/database.js` | archivio `../sigla/database.js`, 2.199.638 byte, SHA-256 `128ee367…`, Last-Modified 30 Nov 2026, ETag `"3077626731"`, riverificato il 2026-12-10 (header identici) |
| Copia kaphtor di `database.js` | `../sigla/database_kaphtor_copy.js`, SHA-256 `cc624f14…` (= `source.sha256` dichiarato da kaphtor) |
| Decodifica kaphtor | `../kaphtor/sigla_db.json` (802 documenti) |
| Nostro corpus | `../../corpus.db`, sola lettura, 1.712 tavolette |

### 1.2 Decodificatore

Decodificatore originale del progetto, scritto dal formato pubblico
OCaml Marshal (`runtime/intern.c` di OCaml 5.5.1, consultato via web il
2026-12-10). **Non** usa il codice del repo Tsirkas
(`src/extract_sigla.py` + `src/ocaml_marshal.py`), che in questo ambiente
è consultabile solo in lettura e non va eseguito, importato, copiato o
spostato (blocco di sicurezza del progetto). Licenza del codice Tsirkas
letta da `/tmp/tsirkas/LICENSE.md`: PolyForm Shield 1.0.0 con carve-out
accademico; l'output da dati SigLA resta CC BY-NC-SA 4.0.

File: `ocaml_marshal.py` (decodifica generica Marshal), `extract_blobs.py`
(estrazione dei blob `signs`/`data` dal JS, con verifica di magic
`0x8495A6BE` e lunghezze), `extract_sigla.py` v1.0.0 (decodifica dei
documenti e della mappa dei segni, con validazione).

Punti critici del formato, verificati sul sorgente OCaml e non indovinati:

- header di 20 byte (magic piccolo): magic, data_len, num_objects, una
  parola scartata, whsize;
- `CODE_BLOCK32/64`: una parola di header impacchetta tag e dimensione
  come header di blocco heap OCaml (`tag = parola & 0xFF`,
  `size = parola >> 10`), non due campi separati;
- riferimenti condivisi (`CODE_SHARED8/16/32`): distanza all'indietro nel
  contatore degli oggetti (`indice = obj_counter - valore`), non offset
  in byte; gli oggetti sono registrati in ordine di decodifica e prima di
  leggerne i campi; blocchi di size 0 sono atomi non registrati; interi
  piccoli non registrati.

Tutti e quattro i blob (kaphtor signs/data, live signs/data) si decodificano
esattamente, con consumo completo dei byte e conteggio oggetti uguale a
`num_objects` dell'header.

### 1.3 Due schemi (rilevati automaticamente)

Il live ha cambiato il layout dei record rispetto allo snapshot kaphtor.
`extract_sigla.py` rileva lo schema dalla forma dei blocchi.

**Documento, schema old (kaphtor):** valore = `B0[record]`; record a 5
campi `[metadati(12), image 'document/<id>', parole, dims(2), posizioni]`;
posizione a 8 campi `[doc, segni, numero(1-based), ruolo, erased, 0,
hidden, bbox(4)]`; segni = `0/1/B0[(segno, variante), certain]`; record
segno a 9 campi `[prefisso, numero, phon?, rif?, nome?, varianti-lista,
flag6, descrizione?, nota?]`; parola a 4 campi `[doc, lista-posizioni,
flag B0[a,b], indice]`.

**Documento, schema live:** valore = record diretto a 5 campi
`[metadati(12), image '<id>', dims(2), posizioni, parole]`; posizione a
6 campi `[indice(0-based), doc, B0[ruolo, erased, 0], segni, hidden,
bbox(4)]`; segni = `0/1/B0[record-segno(10 campi), certain]`; record segno
a 10 campi `[prefisso, numero, phon?, rif?, nome?, variante?, flag6,
descrizione?, nota?, extra9]`; parola a 4 campi `[indice, doc, flag
B0[a,b], lista-posizioni]`.

**Mappa dei segni, schema old:** radice `B0[mappa, B0['AB', B0['A', 0]]]`;
chiavi intere (numero segno) → record a 9 campi (376 voci).
**Mappa dei segni, schema live:** radice = nodo mappa diretto; chiavi
`B0[numero, variante?]` (tag 0) oppure `B1[nome]` (tag 1); valori record
a 10 campi (490 voci).

### 1.4 Mappature verificate

| Campo blob | Lettura |
|---|---|
| Ruolo `B0[payload, uncertain]` | 0 logogramma, 1 frazione, 2 transaction_sign, 3 unknown, 4 number (solo live); uncertain 0 = role_certain, 1 = dubbio; payload `B0[indice, parola]` = sillabogramma (posizione nella parola) |
| Segni `0 / 1 / B0[...]` | 0 = non letto (sigla_kind 0), 1 = non letto (sigla_kind 1), `B0` = letto (sigla_kind null); certain = secondo campo del `B0` |
| Prefissi live | AAF = frazione (A701–A718), AAP = numero/placeholder (N800, N801, N803), AAZ = composito (A1000, A1001); normalizzati in `code` come A/N/A; `raw_prefix` conserva il prefisso decodificato |
| Phon | valore + pedice se la variante fonetica è una cifra (`ra` + `2` → `ra₂`, come in kaphtor) |
| sign_id (forma kaphtor) | numero a ≥2 cifre, variante lettera in maiuscolo (AB131B), variante cifra con trattino (A709-2) |
| Parole | testo ricostruito come in kaphtor: phon in maiuscolo (o codice se senza phon), non letto `[?]`, incerto = parte + `(?)` (es. `ZA(?)`) |
| Sigilli | metadati[9] = `Some(record [count, cms?, motif?, arachne?])`; 0 o 1 per documento |
| Metadati (12 campi) | supporto, corpus_id, sito, 0, 0, 0, `Some(dimensioni cm, 3 float)`, `Some(periodo)`, `Some(edition_url)`, sigilli, 0, 0 |

## 2. Conteggi della decodifica live

| Misura | Live | Kaphtor (snapshot) |
|---|---|---|
| Documenti | 827 | 802 |
| Posizioni totali | 5.184 | 5.144 |
| Posizioni lette | 4.789 | 4.756 |
| Posizioni non lette | 395 | 388 |
| Parole | 1.417 | 1.401 |
| Voci nella mappa dei segni | 490 | 376 |
| Documenti con 0 posizioni | 17 | 15 |
| Documenti con sigillo | 305 | 305 |

Documenti con 0 posizioni nel live (metadati senza segni): GO Wc 3 latus,
HT 136b, HT 154L, HT Wa 1172, KE 6a, KE 6b, KH 56, KH 66, KH 78, KH 93a,
KH 93b, KN Wc 48b, MA 9, PH 22a, ZA 18b, ZA 30, ZA 33.

## 3. Validazione del decodificatore

Ridecodificando la copia kaphtor con `extract_sigla.py` si riproduce
`sigla_db.json` esattamente: 802 documenti, 5.144 posizioni (4.756 lette),
1.401 parole, 376 segni in mappa; codici, phon (con pedice), nomi,
varianti, sign_id, certain, erased, hidden, sigla_kind, ruoli,
role_certain, testi delle parole, outside_words, sigilli, metadati:
tutti identici. Restano 2 sole differenze, entrambe nel dato sorgente e
non nella decodifica: in 2 documenti (KH Wc 2052 e un secondo) l'URL
CEFAEL nel blob è `detail.php&site_id=...` (senza `?`) mentre kaphtor lo
normalizza in `detail.php?site_id=...`.

## 4. Confronto live vs decodifica kaphtor

Script: `compare_live_kaphtor.py` → `comparison_live_vs_kaphtor.json`.
Allineamento per documento (sigla_id) e, dentro il documento, per indice
di posizione (il live rinumera in modo contiguo; le parole sono confrontate
come partizione delle posizioni, non per numero ordinale).

### 4.1 Quadro generale

| Misura | Valore |
|---|---|
| Documenti comuni | 798 |
| Solo nel live | 29 |
| Solo in kaphtor | 4 (rinominati/suddivisi, v. §4.2) |
| Posizioni comuni confrontate | 5.135 |
| Posizioni identiche | 5.111 (99,53%) |
| Documenti con differenze | 22 |

### 4.2 Documenti solo nel live (29) e solo in kaphtor (4)

Solo nel live: GO Wc 3, GO Wc 3 latus, HT Wc 3024, KE Wc 2a, KE Wc 2b,
KH 87, KH Wc 2059+frr, KH Wc 2063, KH Wc 2074, KH Wc 2079, KH Wc 2088+frr,
KH Wc 2095, KH Wc 2121, KH Wc 2122, KH Wc 2124, KN Wa 50, KN Wa 51,
KN Wc 42a, KN Wc 42b, KN Wc 48a, KN Wc 48b, MY Zf 2_AB ai, PE Wy 5,
PH Wa 52, PK Wy 22, PYR Wc 4a, PYR Wc 4b, SA We 3, SA We 4.
Sono quasi tutti roundels (Wc), nodules (Wa/Wy/We) e le aggiunte di
giugno 2026 già note (PE, PK, GO, KE, KH 93–105, KN, PH, THE); in più
KH 87, HT Wc 3024, PYR Wc 4a/b, SA We 3/4, GO Wc 3. Sequenze in
`comparison_live_vs_kaphtor.json` (`only_in_live`).

Solo in kaphtor (4), tutti spiegati come rinomine/suddivisioni, non
cancellazioni:

| Chiave kaphtor | Corrispondente live | Evidenza |
|---|---|---|
| KH 97 (5 pos.) | KH 87 (5 pos.) | sequenza identica `[non letta, A709-2, A306, A707, AB23M]` |
| MY Zf 2 (1 pos., AB43) | MY Zf 2_AB ai (1 pos., AB43) | stesso segno, stessa posizione |
| \`KE Wc 2a | KE Wc 2a (1 pos., A703) | stessa faccia, apice iniziale tolto |
| \`KE Wc 2b | KE Wc 2b (2 pos., A702, A702) | stessa faccia, apice iniziale tolto |

La ridenominazione KH 97 → KH 87 è inferita dal contenuto identico
(è l'unica spiegazione che allinea le 5 posizioni); va confermata con
SigLA se serve come citazione.

### 4.3 Differenze per posizione (24 posizioni su 5.135)

| Categoria | n | Dettaglio |
|---|---|---|
| Codice segno cambiato | 4 | HT 123a pos. 32 AB67→AB69 (phon ki→tu); HT 28a pos. 15 AB72→AB76 (phon assente→ra₂); KH 61 pos. 7 AB130→AB120 (nome assente→GRA); KH Wc 2062 pos. 1 AB21→A566 (phon qi→assente, nome OVIS→assente) |
| Phon cambiato (stesso codice) | 0 | i 3 casi di phon sono gli stessi 4 cambi di codice (KH 61 non ha phon) |
| Nome cambiato | 2 | i 2 casi sopra (KH 61, KH Wc 2062) |
| Variante ridenominata | 1 | THE 8 pos. 3, A534: `c` → `ter` (la mappa live usa `ter`/`quater` al posto delle lettere; v. §4.5) |
| Ruolo sillabogramma → frazione | 2 | HT 115a pos. 30 (A718), HT 6a pos. 12 (A717): i segni A717/A718 escono dalle parole sillabiche |
| Ruolo sillabogramma → number | 1 | KH 44 pos. 1 (N800): esce dalla parola, ruolo `number` (payload 4, nuovo) |
| Ruolo schema number | 3 | HT 101 pos. 13, HT 102 pos. 12, HT 96b pos. 17 (N800): il live usa il payload 4 `number`, kaphtor (schema old) il payload 3 `unknown`; stesso fatto, codifica cambiata |
| Ruolo hidden | 7 | HT 22 pos. 3, HT 33 pos. 17, HT 89 pos. 11, HT 94a pos. 7, KH Wc 2047/2057/2065 pos. 2: kaphtor mette `unknown` sulle posizioni hidden, il live conserva il ruolo sillabogramma con parola |
| Posizione aggiunta | 1 | PH Wb 36 pos. 1: N803 `thumb-print` (nuovo segnaposto di numero), AB4 slitta in pos. 2 |
| Rinumerazioni | 6 | HT 130: pos. 6→5, 7→6, 8→7, 9→8, 10→9 (chiuso il buco alla pos. 5); PH Wb 36 pos. 1→2 (per l'inserimento) |

### 4.4 Parole, metadati, sigilli

- Parole: 4 parole solo in kaphtor, 10 solo nel live, 2 testi cambiati
  (HT 123a `DA-KI`→`DA-TU`, HT 28a `SA-AB72`→`SA-RA₂`), 1 flag cambiato
  (HT 115a parola [31,32,33], `[2,0]`→`[0,0]`). Le divisioni cambiano
  per tre motivi: A717/A718 diventano frazioni ed escono dalle parole
  (HT 6a, HT 115a); le posizioni hidden ora entrano nelle parole
  (HT 22, HT 33, HT 89, HT 94a, KH Wc 2047/2057/2065: 7 parole nuove
  di 1 posizione); HT 9a divide `A-RU-KU-RO` in `A-RU` + `KU-RO`;
  KH 44 perde la parola `N800(?)` (N800 esce dalle parole).
- Dimensioni: KH Wc 2059 `[7.0, 7.4, 1.3]`→`[6.8, 6.7, 1.5]`,
  KH Wc 2062 `[6.9, 5.5, 1.6]`→`[3.1, 2.9, 1.4]`.
- Sigilli: KH Wc 2059 perde il sigillo (CMS V Supp. 1A no. 176, `woman
  at shrine`, 11); KH Wc 2062 cambia sigillo (da CMS V no. 236 / `2 lion
  couchants`, 9, a CMS V Supp. 1A no. 162 / `lion scratching`, 2).
  KH Wc 2062 è il documento più rieditato del live (dimensioni, sigillo
  e lettura AB21→A566).

### 4.5 Mappa dei segni: 490 voci live vs 376 kaphtor

Comuni: 351. Cambiate: 22 — tutte prefissi (A701–A718: A→AAF; A1000,
A1001: A→AAZ; N800: N→AAP) tranne A534, il cui esempio di riferimento
passa da `HT 39/17` a `GO Wc 3/1` (il nuovo documento GO Wc 3, con la
sola posizione A534 `quater`, diventa l'esempio).

Solo nel live (36 voci): quasi tutte varianti rese esplicite come voci
separate (AB131a/b/c, AB164a/b/c/d, A309a/b/c, A313a/b/c, A411a/b/c,
AB21f/m, AB22f/m, AB23m, AB28b, AB120b, A709-2/3/4/6, A534ter/quater,
A506bis) e segni nuovi (A372, A684, AB43, N801, N802, N803).
Solo in kaphtor (25 voci): A719–A743, numeri di segno segnaposto
dell'old map, rimossi nel live.

## 5. Confronto live vs nostro corpus

Script: `compare_live_corpus.py` → `comparison_live_vs_corpus.json`;
diff per-tavoletta: `diff_outcomes.py` →
`outcome_diff_kaphtor_vs_live.json`. Stesso metodo di
`CROSS_CORPUS_REPORT.md` (align.py, sezione SigLA): sequenza di segni
senza numeri egei (SigLA non registra i numeri come posizioni), soli
segni noti; esiti identical / reading_divergence / segmentation_only /
length_diff / absent_in_source / not_comparable. Join per corpus_key di
kaphtor dove disponibile; per i documenti nuovi, norm_id(sigla_id), con
due eccezioni documentate: `KE Wc 2a/2b` riusano la corpus_key kaphtor
delle facce con apice (`KEWc2`, facce unite); `MY Zf 2_AB ai` riusa la
corpus_key di `MY Zf 2` (stesso contenuto). Segnaposto di numero saltati:
N800 (come in align.py) + N801, N802, N803 (nuovi segnaposto AAP, stessa
classe). Facce unite (merge): 43.

### 5.1 Risultati

| Misura | Live | Kaphtor (snapshot) |
|---|---|---|
| Tavolette confrontate | 1.712 | 1.712 |
| Presenti in SigLA | 759 | 745 |
| Assenti in SigLA | 953 | 967 |
| Identiche (grezze) | 282 (37,2% delle presenti) | 277 (37,2%) |
| Length_diff | 418 | 417 |
| Reading_divergence | 25 | 21 |
| Not_comparable | 34 | 30 |
| Segmentation_only | 0 | 0 |
| Identiche sui soli segni noti | 508 (66,9% delle presenti) | 502 (67,4%) |
| Conteggi sui segni noti | identical 508, segmentation_only 2, length_diff 202, reading_divergence 47 | identical 502, segmentation_only 2, length_diff 198, reading_divergence 43 |
| Solo in SigLA (chiavi) | 25 | 14 |

La concordanza grezza è identica (37,2%); quella sui segni noti scende
di 0,5 punti (67,4% → 66,9%): il live aggiunge 14 tavolette presenti, di
cui 4 con divergenza di lettura e 4 non confrontabili, e corregge 2
letture a nostro favore (HT 28a, KH Wc 2062, v. §5.2). Il motivo dominante
resta lo stesso dello snapshot: SigLA omette lacune e numeri e registra
molte meno posizioni per tavoletta; è un database paleografico per segno,
non un'edizione completa — la metrica onesta resta quella sui segni noti.

Codici SigLA senza corrispondenza in `signs_db.json` (posizioni con `?`):
A411B (12), AB131C (5), A517 (4), A402 (4), AB131 (4), A561 (3), A605 (3),
A417 (3), A411 (3), A409 (3), A408 (3), A597 (2), A599 (2), A534QUATER (1),
A522 (1). Rispetto allo snapshot si aggiungono AB131 (4, era 3),
A597/A599 (2 ciascuno), A534QUATER (1, nuovo documento GO Wc 3) e
A522 (1).

### 5.2 Tavolette con esito cambiato (16)

| Tavoletta | Kaphtor → live | Perché |
|---|---|---|
| HT 28a | not_comparable → identical | lettura corretta AB72→AB76 `ra₂` |
| KH Wc 2062 | reading_divergence → identical | lettura corretta AB21→A566 |
| HT Wc 3024 | absent → identical | nuovo documento, coincide col nostro corpus |
| KH Wc 2074 | absent → identical | nuovo documento, coincide |
| KN Wa 50 | absent → identical | nuovo documento, coincide |
| KH 87 | absent → length_diff | documento rinominato da KH 97 (v. §4.2); 9 segni nostri vs 5 SigLA |
| KH Wc 2063 | absent → reading_divergence | nuovo documento, 1 posizione diversa |
| KH Wc 2095 | absent → reading_divergence | nuovo documento, 1 posizione diversa |
| KH Wc 2124 | absent → reading_divergence | nuovo documento, 1 posizione diversa |
| KN Wa 51 | absent → reading_divergence | nuovo documento, 1 posizione diversa |
| PE Wy 5 | absent → reading_divergence | nuovo documento, 1 posizione diversa su 3 |
| KH Wc 2079 | absent → not_comparable | nuovo documento, segni noti concordano |
| KH Wc 2121 | absent → not_comparable | nuovo documento, segni noti concordano |
| KH Wc 2122 | absent → not_comparable | nuovo documento, segni noti concordano |
| GO Wc 3 | absent → not_comparable | nuovo documento (A534 `quater`), segni noti concordano |
| PH Wa 52 | absent → not_comparable | nuovo documento, segni noti concordano |

Stesso esito ma dettaglio cambiato (10 tavolette, quasi tutte per le
parole): HT 6a, HT 9a, HT 22, HT 33, HT 89, HT 94a, KH 44, KH Wc 2047,
KH Wc 2057, KH Wc 2065 (divisioni di parola cambiate: posizioni hidden
ora in parola, A717/A718 fuori parola, N800 fuori parola; v. §4.4).

### 5.3 Solo in SigLA live (25 chiavi, non nel nostro corpus)

GOWC3LATUS, HTWC3020, KE6, KHWC2059+FRR, KHWC2088+FRR, KNWC42A, KNWC42B,
KNWC48A, KNWC48B, KNWC<24A>, KNWC<24B>, KNWC<25>, PE6, PKWY22, PYRWC4A,
PYRWC4B, SAWE3, SAWE4, THE10, THE11, THE12, THE7A, THE7B, THE8, THE9.
Sono i nuovi roundels/nodules e le tavolette THE 7–12, PE 6, PK Wy 22,
SA We 3/4, PYR Wc 4a/b: documenti che il nostro corpus (lineara.xyz)
non ha, oppure ha con ID diverso. `GO Wc 3 latus` e `KN Wc 48b` hanno 0
posizioni (viste laterali di documenti già presenti).

## 6. Limiti

- **Campi non decodificati.** Metadati[3,4,5,10,11] sempre 0 in entrambi
  gli schemi; posizione[5] (old) e ruolo[2] (live) sempre 0; record
  segno[6] = 1 per i segni A4xx (A401–A418, segni propri di SigLA):
  21 voci nella mappa live (A411 in 3 varianti), 18 nella mappa kaphtor;
  record segno[9] (solo live) presente in 172 voci della mappa dei
  segni: contiene dati di disegno del segno (variante con tag 0–4, con
  riferimento a un record segno e coordinate, es. A372 → riferimento ad
  AB120) e non è decodificato oltre la forma; radice signs old[1] =
  `B0['AB', B0['A', 0]]`, significato ignoto.
- **sigla_kind 0 vs 1** (posizioni non lette): mappatura osservata esatta
  (campo segni 0 → 0, 1 → 1, `B0` → null), ma il significato semantico
  nell'UI SigLA non è ricavabile dal blob.
- **Ambiguità del formato Marshal.** I riferimenti condivisi sono
  risolti per contatore di oggetti, non per offset: la decodifica è
  esatta (verifica su header e conteggi), ma senza il sorgente OCaml
  dell'app SigLA la semantica di alcuni campi resta osservazionale
  (correlazione con kaphtor su 5.144 posizioni, non specifica).
- **Documenti con facce unite.** Le chiavi con `+` (es. `HT 79+83`) e i
  documenti divisi in facce (a/b) sono trattati come in kaphtor
  (concatenazione per corpus_key, 43 merge). La ridenominazione
  KH 97 → KH 87 è inferita dal contenuto identico, non da una chiave
  esplicita.
- **Numeri e lacune.** Come nello snapshot, SigLA non registra i numeri
  egei come posizioni e omette molte lacune: il confronto col nostro
  corpus usa la sequenza senza numeri e la metrica sui segni noti.
- **Licenza.** Dati SigLA CC BY-NC-SA 4.0: archivio solo per ricerca e
  confronto, nessuna ridistribuzione come dato del progetto.

## 7. File e riproducibilità

V. `MANIFEST.md` nella stessa cartella. Comandi:

```sh
cd cross_corpus_2026-12-10/sigla_live
python3 extract_sigla.py ../sigla/database.js \
  --out sigla_live.json --signs-out sigla_live_signs.json \
  --validate ../kaphtor/sigla_db.json
python3 extract_sigla.py ../sigla/database_kaphtor_copy.js \
  --out sigla_kaphtor_redecoded.json --signs-out sigla_kaphtor_signs.json \
  --validate ../kaphtor/sigla_db.json
python3 compare_live_kaphtor.py
python3 compare_live_corpus.py
python3 diff_outcomes.py
```

Solo Python 3 stdlib. `corpus.db` letto in sola lettura; corpus, sito,
API e UI invariati; nessuna integrazione nel sito.
