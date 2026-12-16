# Confronto incrociato — Manifesto dell'archivio
## Data di scaricamento: 2026-12-10 — Knossos Algorithm

Archivio delle fonti esterne usate per il confronto incrociato con le
1.712 tavolette di lineara.xyz. **Nessuna di queste fonti sostituisce
il corpus attuale**: `corpus.db` e `corpus_snapshot_2026-12-09/` non
sono stati modificati (verificato: `corpus.db` invariato).

## kaphtor — `kaphtor/`

Progetto di plasma-ai: corpus riconciliato di Lineare A (GORILA,
RILA-S1, SigLA, lineara.xyz) con toolkit di semitistica comparata.

- Repository: https://github.com/plasma-ai/kaphtor (branch `main`)
- `corpus.json` — 2.320.307 byte, 1.719 record
  - SHA-256: `ed0c5ad5d952ec4157006442a2eaaef6324dc845da3e13fa83617f53cd22f0ec`
  - URL: https://raw.githubusercontent.com/plasma-ai/kaphtor/main/data/linear-a/corpus.json
  - **Nota LFS:** l'URL raw restituisce un pointer Git LFS (132 byte).
    Il file reale è stato scaricato da
    https://media.githubusercontent.com/media/plasma-ai/kaphtor/main/data/linear-a/corpus.json
    e l'hash coincide esattamente con l'OID SHA-256 del pointer LFS.
- `sigla_db.json` — 2.3 MB, 802 documenti SigLA decodificati
  - SHA-256: `23c609fc858e0d17fc023aa400f6d0c79861b2521f496ef6c92cdc38a2190182`
  - URL: https://raw.githubusercontent.com/plasma-ai/kaphtor/main/data/linear-a/sigla_db.json
    (stessa nota LFS; hash = OID del pointer)
  - Contenuto: decodifica del `database.js` di SigLA fatta da kaphtor
    (vedi sotto); per documento: metadati, ogni posizione di segno
    con lettura e flag di certezza SigLA, ruolo, parole SigLA.
- `README.md` originale scaricato — SHA-256 `37b7ad5a77b063bffec9b337d9afe56fb92ec07bd4ffa18e2fa882fb034c4597`;
  nel repository sostituito il 2026-12-11 da nota di attribuzione propria
  (packaging pre-lancio), SHA-256 attuale `5c327640b75a54c0cf16668ef74efb201fe2b310e5febd9eb056d9d48bce712b`
- `LICENSE` (Apache 2.0, codice) — SHA-256 `c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c`
- `LICENSE-CC-BY-4.0` (dati originali kaphtor) — SHA-256 `9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411`
- Licenza dichiarata nel README: codice Apache-2.0; dati e scritti
  originali CC BY 4.0; materiale di terzi con le proprie condizioni.
- **Avvertenza d'uso:** kaphtor è anche un progetto di decifrazione
  (tesi semitica, 591 traduzioni proposte nel README). Per il
  confronto incrociato sono state usate **solo le trascrizioni**
  (`transcription`, `parsedInscription`, `words`,
  `transliteratedWords`) e i metadati di riconciliazione. Letture,
  traduzioni e ipotesi di decifrazione **non** sono state usate come
  ground truth e non compaiono nei risultati.

## SigLA — `sigla/`

SigLA — "The signs of Linear A: a paleographical database",
Ester Salgarella e Simon Castellan, https://sigla.phis.me.

- `database.js` (copia live, 2026-12-10) — 2.199.638 byte
  - SHA-256: `128ee367c2e90b174ac538a63ec7fb541d9ad089100b90bdab1de025dd339121`
  - URL: https://sigla.phis.me/database.js
  - Last-Modified del server: Mon, 30 Nov 2026 06:49:57 GMT
  - Formato: file JavaScript con due blob OCaml `Marshal`
    (`var signs`, `var data`), non JSON semplice. **Non decodificato
    in questa fase**: la decodifica del live è un passo futuro.
- `database_kaphtor_copy.js` (copia archiviata da kaphtor) — 2.516.528 byte
  - SHA-256: `cc624f148fd84c94fd2910b0adf92ecace25f52f9175664122bdf8384a8f1b9d`
  - URL: https://media.githubusercontent.com/media/plasma-ai/kaphtor/main/data/linear-a/sigla/database.js
  - L'hash coincide con lo SHA-256 dichiarato da kaphtor in
    `sigla_db.json` (`source.sha256`): è la copia esatta da cui
    kaphtor ha decodificato `sigla_db.json`. Il confronto SigLA in
    questa fase usa quella decodifica, non il live.
- Licenza dichiarata sul sito (about.html, © 2020– Salgarella e
  Castellan): **dataset e disegni CC BY-NC-SA 4.0** (non commerciale,
  condividi allo stesso modo). Archivio qui solo per ricerca e
  confronto; nessuna ridistribuzione come dato del progetto.
- Aggiornamento del sito del 26 giugno 2026 (about.html): aggiunti
  PE 1, PE 2, PK 1, GO2, KE 6, KH 93, KH 101–105, KN 49, KN 54,
  PH 54, THE 7–12 — spiega parte degli ID presenti solo in SigLA.

## Younger — `younger_wayback/`

John Younger, "Linear A Texts in phonetic transcription"
(inaugurato 30 novembre 2000; ultimo aggiornamento 8 aprile 2024).
Il sito originale people.ku.edu è stato rimosso nel febbraio 2024;
l'edizione è ora in docx/PDF (copia su Academia, download senza
login non confermato). Qui si usano gli snapshot Wayback Machine
delle pagine HTML originali, verificati uno per uno con l'API
di disponibilità di archive.org.

- `HTtexts.html` — 453.959 byte
  - SHA-256: `5768f1bddca5b81ee8e8e041bf9fda0af0a5a7be9b5e3ad9a1d3fc8e1b71df92`
  - Snapshot: 2023-07-19 09:06:35 UTC
  - URL: https://web.archive.org/web/20230719090635id_/http://people.ku.edu/~jyounger/LinearA/HTtexts.html
  - Ultimo aggiornamento Younger della pagina: 4 luglio 2023.
- `misctexts.html` — 466.653 byte
  - SHA-256: `aa07209ba7ab2a9c00548df44ebb1e1128fa0ceb973dee65b90891e4ae50340d`
  - Snapshot: 2023-08-05 09:39:00 UTC
  - URL: https://web.archive.org/web/20230805093900id_/http://people.ku.edu/~jyounger/LinearA/misctexts.html
- `religioustexts.html` — 18.838 byte (testi religiosi, non usata
  per l'allineamento per tavoletta; archiviata per completezza)
  - SHA-256: `8fbc9cc744d662512edd8bccbe5abcf856dab7bcd2daeb1921375af3fb743744`
  - Snapshot: 2023-06-09 16:57:08 UTC
  - URL: https://web.archive.org/web/20230609165708id_/http://people.ku.edu/~jyounger/LinearA/religioustexts.html
- Indice principale verificato: snapshot 2023-12-22 20:54:30 UTC
  (http://people.ku.edu/~jyounger/LinearA/), elenca HTtexts,
  misctexts, religioustexts, lexicon, biblio, updates.
- Limite: le pagine sono HTML di trascrizione fonetica con
  convenzioni editoriali (parentesi, alternative con '/', segni
  sottolineati come incerti). Il parser in `align.py` è best-effort:
  prende solo le tabelle di trascrizione, esclude i commenti.
  Nessun download bulk machine-readable di Younger esiste in forma
  confermata (Academia: PDF, download dietro login non confermato).

## Script e risultati — radice di `cross_corpus_2026-12-10/`

- `align.py` — script di allineamento (sola lettura di `corpus.db`)
  - SHA-256: `0420702d2b36392f03253553fc8776758c078c704780a9b39fa8715c5705228b`
- `alignment.json` — tutti i numeri e le divergenze
  - SHA-256: `e0343c93753323b5435233554a9ac78a20d90759826bb1a479947f660d6a324e`

## Fonte di riferimento del confronto

- lineara.xyz: `corpus_snapshot_2026-12-09/LinearAInscriptions.js`,
  SHA-256 `9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e`,
  1.722 record, 1.712 tavolette importate in `corpus.db`
  (provenance `corpus_lineara_xyz`).
