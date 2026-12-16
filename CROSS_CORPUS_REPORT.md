# Knossos Algorithm — Report del confronto incrociato
## Data: 2026-12-10 — NESSUNA integrazione nel sito, NESSUNA modifica al corpus

**Domanda:** le trascrizioni del nostro corpus (lineara.xyz, 1.712
tavolette) concordano con quelle di altre fonti indipendenti —
kaphtor, SigLA, Younger — e dove divergono?

**Risposta breve:** con kaphtor, che è una riconciliazione delle
stesse fonti, la concordanza è alta (**83,8% di tavolette identiche,
92,0% sui soli segni noti**). Con SigLA e Younger la concordanza
grezza è più bassa, ma per motivi documentati di copertura e di
convenzioni, non di letture opposte: SigLA omette lacune e numeri e
copre solo 745 delle nostre tavolette; Younger è in trascrizione
fonetica con convenzioni di segmentazione diverse. **Niente è stato
sostituito**: ogni divergenza è registrata con entrambe le versioni.

## 1. Metodo

- **Riferimento:** `corpus.db`, provenance `corpus_lineara_xyz`,
  1.712 tavolette (snapshot `corpus_snapshot_2026-12-09/`,
  SHA-256 `9a14cc30…`). Sola lettura; `corpus.db` invariato.
- **Allineamento per ID**, normalizzato (maiuscole, senza spazi):
  es. `ANZb1` (kaphtor) = `ANZB1` (nostro). Le facce a/b sono
  tavolette separate nel nostro corpus; SigLA le unisce sotto un
  solo `corpus_key` (43 chiavi con facce unite) e Younger le divide
  dalla colonna `side.line` della tabella.
- **Livello primario — sequenza di segni:** glifi Unicode in ordine,
  divisori esclusi, lacune = `?`. kaphtor: il carattere U+1076B
  (non assegnato in Unicode, segnaposto di lacuna in lineara.xyz)
  è trattato come `?`. SigLA: confronto senza numeri egei, perché
  SigLA non li registra come posizioni (usa il segnaposto `N800`,
  saltato).
- **Livello secondario — soli segni noti:** stesse sequenze con le
  lacune rimosse. Misura l'accordo di lettura, non la copertura
  di lacune e numeri.
- **Livello terziario — parole:** traslitterazioni normalizzate
  (maiuscole, cifre pedice -> cifre, `*306` -> `A306`,
  `*118` -> `AB118`, `AB079` -> `AB79`). Per Younger il confronto
  di parole è dominato dalla segmentazione (Younger separa i
  logogrammi *NNN dalle parole, il nostro tokenizer no): per
  Younger il livello primario è quindi la sequenza delle sole
  sillabe (logogrammi, frazioni e lacune esclusi da entrambi i lati;
  le sillabe lette da Younger senza corrispondenza nel nostro DB,
  es. ZU per AB079, diventano `?`, non vengono scartate).
- **Tipi di esito:** `identical` | `reading_divergence` (stessa
  lunghezza, segni diversi) | `segmentation_only` (stesso multiset,
  ordine diverso) | `length_diff` (lunghezze diverse) |
  `not_comparable` (lacune: i segni noti concordano) |
  `absent_in_source` (ID assente nella fonte).
- Script: `cross_corpus_2026-12-10/align.py`; risultati completi
  (ogni divergenza con dettaglio): `alignment.json`.

## 2. Fonti archiviate (dettaglio in `MANIFEST.md`)

| Fonte | Record | Uso qui | Licenza dichiarata |
|---|---|---|---|
| kaphtor `corpus.json` | 1.719 | trascrizioni + metadati di riconciliazione | dati CC BY 4.0, codice Apache-2.0 |
| kaphtor `sigla_db.json` | 802 doc. SigLA | decodifica SigLA fatta da kaphtor | CC BY 4.0 (dati kaphtor) |
| SigLA `database.js` live | — | archiviato, **non decodificato** (blob OCaml Marshal) | dataset CC BY-NC-SA 4.0 |
| SigLA copia kaphtor di `database.js` | — | verifica hash della decodifica (coincide: `cc624f…`) | CC BY-NC-SA 4.0 |
| Younger HTtexts / misctexts (Wayback) | 418 voci parsate | trascrizione fonetica, solo tabelle | © John Younger (uso per ricerca) |

Di kaphtor sono state usate **solo le trascrizioni**. kaphtor è
anche un progetto di decifrazione (tesi semitica, 591 traduzioni
proposte): letture, traduzioni e ipotesi **non** sono state usate
come ground truth e non compaiono nei risultati.

## 3. Risultati — concordanza per tavoletta

### 3.1 kaphtor (riconciliazione GORILA / RILA-S1 / SigLA / lineara.xyz)

- Record fonte: 1.719. Presenti nel nostro corpus: **1.690 / 1.712**.
- **Identiche (sequenza di segni): 1.417 / 1.690 = 83,8%.**
- **Identiche (soli segni noti): 1.555 / 1.690 = 92,0%.**
- Conteggi: identical 1.417, length_diff 218, reading_divergence 47,
  not_comparable 7, segmentation_only 1, absent_in_source 22.
- Solo in kaphtor: 29 ID, tra cui le 10 a testo vuoto scartate dal
  nostro import (KNZG58, MOZB2?, MOZB3?, PETSWC, ZAZB39, KNSCEAU,
  KE6, HTWC3020, HTWC3023, ZOZA1) e tavolette aggiunte dopo
  (THE 7–12, KH97, KNZB27/36/37/38, HTWA1071/1072).
- Assenti in kaphtor ma presenti da noi: 22 ID (es. CR(?)ZF1,
  FOZC1, HTWA1845+1733, KH79, PKZB?, THEFR.1–3, THETAB.4–6).
- **Per sito (kaphtor, sequenza di segni):** le roundels concordano
  quasi perfettamente (HTWA 98,9%, KHWC 90,0%, HTWC 90,9%); le
  tavolette di pagina frammentarie molto meno (HT 54,3%, ZA 50,0%,
  PH 55,6%, KH 65,0%) — il motivo dominante è il conteggio delle
  lacune, non letture opposte: es. HT3 46 segni da noi contro 44
  in kaphtor, con lacune; HT4 22 contro 20.
- Letture veramente diverse: 47 tavolette, quasi sempre 1–5
  posizioni (es. HT10A 10 posizioni su 35; PKZA27 7 su 10;
  ARKH3A 10 su 36). Una sola divergenza di pura segmentazione
  (TROZG1).

### 3.2 SigLA (decodifica kaphtor del `database.js`)

- Documenti fonte: 802, chiavi uniche: 759 (43 chiavi con facce
  unite). Presenti nel nostro corpus: **745 / 1.712**.
- **Identiche (sequenza senza numeri): 277 / 745 = 37,2%.**
- **Identiche (soli segni noti): 502 / 745 = 67,4%.**
- Conteggi: identical 277, length_diff 417, reading_divergence 21,
  not_comparable 30, absent_in_source 967.
- Solo in SigLA: 14 ID (THE 7–12, KE6, KH97, PE6, KNWC<24A/B>,
  KNWC<25>, HTWC3020) — in gran parte documenti aggiunti a SigLA
  il 26 giugno 2026.
- **Perché la concordanza grezza è bassa:** SigLA omette le lacune
  e i numeri e registra per tavoletta molte meno posizioni del
  nostro corpus (es. HT3: 23 posizioni SigLA contro 38 segni
  senza numeri da noi; HT2: 12 contro 18; HT5: 7 contro 14).
  SigLA è un database paleografico per segno, non un'edizione
  completa di ogni tavoletta: la metrica onesta è quella sui segni
  noti (67,4%), non quella grezza.
- **Per sito (SigLA):** roundels quasi perfette (HTWA 96,9%,
  KHWC 58,6% identiche grezze ma con poche divergenze di lettura);
  tavolette di pagina quasi mai identiche per lunghezza (KH 1,0%,
  ZA 2,3%, HT 10,4%) — sempre per lunghezza, non per lettura:
  le divergenze di lettura sono solo 21 su 745.
- Codici SigLA senza corrispondenza nel nostro `signs_db.json`
  (pochi casi, documentati in `alignment.json`): A411B (12),
  AB131C (5), A517 (4), A402 (4), A561/A605/A417/A409/A408 (3
  ciascuno) — segni/varianti non in Unicode 15. Mappati invece:
  AB100 = VIR, AB302 = OLE; N800 = segnaposto di numero, saltato.

### 3.3 Younger (Wayback, parser best-effort sulle tabelle)

- Voci parsate: 418 (309 prima della divisione per faccia).
  Presenti nel nostro corpus: **411 / 1.712**.
- **Parole identiche: 54 / 411 = 13,1%.** (Dominata dalla
  segmentazione: Younger separa i logogrammi dalle parole.)
- **Sillabe identiche: 131 / 411 = 31,9%.** Conteggi: identical
  131, length_diff 220, reading_divergence 55, not_comparable 5.
- Solo in Younger: 7 ID.
- Esempi di divergenze genuine di lettura (non di parser):
  AB079 letto `ZU` da Younger (nostro: `*79`, senza traslitterazione
  in `signs_db.json`); HT13 `KU-ZU-NI` contro nostro `KU-*79-NI`;
  HT3: Younger ha una sillaba in più (`DI` extra) e una parola in
  più rispetto a noi.
- **Limiti del parser (dichiarati):** prende solo le tabelle di
  trascrizione; le alternative separate da `/` tengono solo la
  prima lettura; i segni sottolineati (incerti) non sono marcati
  come tali; `religioustexts.html` archiviata ma non usata per
  l'allineamento; nessun download bulk machine-readable di Younger
  esiste in forma confermata (Academia: PDF, download dietro login
  non confermato).

## 4. Cosa significa per il progetto

1. **La trascrizione di lineara.xyz è sostanzialmente confermata
   da una fonte indipendente che la riconcilia con GORILA:**
   92,0% di accordo sui segni noti con kaphtor. Le 47 letture
   veramente diverse e le 218 differenze di lunghezza (lacune)
   sono l'elenco di lavoro per la revisione esterna di Vincenzo.
2. **SigLA non è una seconda edizione completa:** è un database
   per segno con copertura parziale per tavoletta. Il suo valore
   qui è la conferma delle letture sui segni noti (67,4%) e
   l'elenco delle 21 divergenze di lettura.
3. **Younger conferma la direzione ma non è una metrica pulita:**
   31,9% sulle sillabe, con parser best-effort. Serve per le
   divergenze puntuali (es. ZU per AB079), non per una percentuale
   globale.
4. **Per l'ML (passo 2 del piano):** il confronto incrociato NON
   aggiunge quasi nessun dato nuovo: kaphtor aggiunge 29 record,
   SigLA 14, Younger 7 — quasi tutti tavolette già note o
   aggiunte di recente. Il collo di bottiglia dei dati resta:
   il valore è la misura di concordanza, non un corpus più grande.
   Il Transformer resta NO-GO; la baseline n-gram resta il modello.

## 5. Divergenze — come leggerle

- `alignment.json` contiene le divergenze (kaphtor 273, tutte;
  SigLA 400 di 468 totali — limite di registrazione, 68 omesse;
  Younger parole 357, Younger sillabe 280), con ID, esito e dettaglio.
- Priorità per la revisione esterna: le 47 divergenze di lettura
  kaphtor e le 21 SigLA (poche, puntuali, verificabili su GORILA),
  poi le differenze di lunghezza sulle tavolette HT/ZA/PH
  (conteggio delle lacune).
- Esempi: HT10A (kaphtor, 10 posizioni diverse su 35), PKZA27
  (7 su 10), ARKH3A (10 su 36), HT122A (5 su 71).

## 6. Limiti

- kaphtor e lineara.xyz condividono in parte la fonte (GORILA):
  la concordanza con kaphtor non è una verifica del tutto
  indipendente. SigLA e Younger sono più indipendenti, ma con
  copertura e formati più deboli.
- SigLA usato tramite la decodifica di kaphtor, non dal live:
  il live `database.js` (2026-11-30) è archiviato ma non
  decodificato (blob OCaml Marshal).
- Younger: parser best-effort, snapshot 2023 (non l'edizione
  2024 in docx/PDF).
- Nessuna collazione con GORILA cartaceo in questa fase: resta
  la revisione esterna di Vincenzo.
- Il corpus attuale non è cambiato: nessuna divergenza è stata
  applicata a `corpus.db`.

## 7. Prossimi passi

1. Decodificare il live `database.js` di SigLA e confrontarlo
   con la decodifica kaphtor (stesse tavolette, versione più
   recente).
2. Revisione esterna di Vincenzo sulle 47 + 21 divergenze di
   lettura (GORILA cartaceo).
3. Sequenze a livello di tavoletta intera per l'ML (alternativa
   non testata, da valutare solo dopo il passo 2 — ora fatto).
4. Se il vocabolario cresce con fonti indipendenti, rivalutare
   il Transformer; altrimenti resta la baseline.

---

## Addendum (2026-12-10) — SigLA live decodificato

Il passo 1 dei "Prossimi passi" (§7) è stato eseguito. I numeri di questo
report **non cambiano**: si riferiscono allo snapshot SigLA da 802
documenti (decodifica kaphtor). Il nuovo lavoro è documentato
separatamente in `cross_corpus_2026-12-10/sigla_live/SIGLA_LIVE_REPORT.md`
(manifest: `cross_corpus_2026-12-10/sigla_live/MANIFEST.md`).

Sintesi del live (decodifica originale di questo progetto, formato
OCaml Marshal, `sigla/database.js` SHA-256 `128ee367…`, 827 documenti):

- **Live vs decodifica kaphtor** (798 documenti comuni, 5.135 posizioni):
  5.111 posizioni identiche (**99,53%**). 29 documenti solo nel live,
  4 rinominati/suddivisi (KH 97 → KH 87, MY Zf 2 → MY Zf 2_AB ai,
  `KE Wc 2a/b senza apice). 4 letture cambiate: HT 123a AB67→AB69,
  HT 28a AB72→AB76, KH 61 AB130→AB120, KH Wc 2062 AB21→A566.
- **Live vs nostro corpus** (1.712 tavolette, stesso metodo di questo
  report): 282 identiche grezze (**37,2%** delle 759 presenti),
  508 identiche sui soli segni noti (**66,9%**); kaphtor: 277 (37,2%),
  502 (67,4%). 16 tavolette con esito cambiato, 10 con dettaglio
  cambiato (divisioni di parola: hidden ora in parola, A717/A718
  fuori parola, N800 fuori parola).
- Il limite del §6 ("live archiviato ma non decodificato") è superato;
  restano i limiti del nuovo report (campi non decodificati, ambiguità
  Marshal, facce unite, KH 97 → KH 87 inferita dal contenuto).
- Niente sostituisce il corpus. Le 4 letture cambiate e le 25 divergenze
  di lettura col nostro corpus si aggiungono all'elenco per la
  revisione esterna di Vincenzo.
