# MANIFEST — Decodifica del database.js live di SigLA

Cartella: `cross_corpus_2026-12-10/sigla_live/`
Data di lavoro: 2026-12-10.

## Sorgenti

### database.js live di SigLA (archivio riusato, hash riverificato)

- URL: https://sigla.phis.me/database.js
- Archivio locale: `../sigla/database.js`
  (il file NON è duplicato in questa cartella)
- Byte: 2.199.638
- SHA-256: `128ee367c2e90b174ac538a63ec7fb541d9ad089100b90bdab1de025dd339121`
- Last-Modified (header HTTP): Mon, 30 Nov 2026 06:49:57 GMT
- ETag: `"3077626731"`
- Server: lighttpd/1.4.85
- Scaricato: 2026-12-10 (ore 07:44 CET circa); riverificato il 2026-12-10
  con `curl -I`: header identici (stesso ETag, Last-Modified e
  Content-Length), quindi il file live non è cambiato dopo l'archivio.
- Formato: due blob OCaml Marshal (`var signs`, `var data`), non JSON.

### Decodifica kaphtor di database.js (termine di confronto)

- Archivio locale: `../sigla/database_kaphtor_copy.js`
- Byte: 2.516.528
- SHA-256: `cc624f148fd84c94fd2910b0adf92ecace25f52f9175664122bdf8384a8f1b9d`
  (coincide con `source.sha256` dichiarato da kaphtor in `sigla_db.json`)
- Decodifica JSON kaphtor: `../kaphtor/sigla_db.json`
  (802 documenti, 5.144 posizioni, 1.401 parole)
- Licenza kaphtor: codice Apache-2.0, dati CC BY 4.0 (v. `../kaphtor/`).
  Di kaphtor sono usate SOLO le trascrizioni.

### Nostro corpus (termine di confronto)

- `../../corpus.db` (sola lettura, mai modificato)
- 1.712 tavolette `provenance='corpus_lineara_xyz'`.
- Metodo: stesso di `../align.py`, sezione SigLA
  (v. `CROSS_CORPUS_REPORT.md`).

## Licenza e vincoli

- Dati SigLA (dataset e disegni): **CC BY-NC-SA 4.0**
  (footer di https://sigla.phis.me/about.html, confermata da fonte primaria).
  Citazione: Salgarella, E. & Castellan, S. (2021), "SigLA: The Signs of
  Linear A. A Paleographical Database", Proceedings of the 5th
  International Conference on Digital Access to Textual Cultural Heritage.
- Questa cartella è solo per ricerca e confronto; nessuna ridistribuzione
  dei dati SigLA come dato del progetto Knossos Algorithm.
- Decodificatore originale di questo progetto (`ocaml_marshal.py`,
  `extract_sigla.py`): NON usa il codice del repo Tsirkas
  (https://github.com/ChristosTsirkas/corpus-validation-for-undeciphered-scripts-linear-a),
  consultabile in questo ambiente solo in lettura e non eseguito,
  importato, copiato o spostato (blocco di sicurezza del progetto).
  Licenza del codice Tsirkas (letta, non applicata qui): PolyForm Shield
  1.0.0 con carve-out accademico.

## File prodotti

| File | Contenuto |
|---|---|
| `MANIFEST.md` | questo file |
| `SIGLA_LIVE_REPORT.md` | report completo con metodo, conteggi, tabelle, divergenze, limiti |
| `ocaml_marshal.py` | decodificatore generico OCaml Marshal (scritto dal formato pubblico, OCaml 5.5.1 `runtime/intern.c`) |
| `extract_blobs.py` | estrazione dei blob `signs`/`data` da `database.js` (verifica magic e lunghezze) |
| `extract_sigla.py` v1.0.0 | decodifica dei blob in JSON (schemi old e live, validazione vs kaphtor) |
| `sigla_live.json` | documenti live decodificati (827 documenti, 5.184 posizioni, 1.417 parole) |
| `sigla_live_signs.json` | mappa dei segni live decodificata (490 voci) |
| `sigla_kaphtor_redecoded.json` | copia kaphtor ridecodificata col nostro decodificatore (validazione) |
| `sigla_kaphtor_signs.json` | mappa dei segni kaphtor ridecodificata (376 voci) |
| `compare_live_kaphtor.py` | confronto live vs decodifica kaphtor |
| `comparison_live_vs_kaphtor.json` | esito del confronto live vs kaphtor |
| `compare_live_corpus.py` | confronto live vs nostro corpus (metodo `align.py`) |
| `comparison_live_vs_corpus.json` | esito del confronto live vs corpus |
| `diff_outcomes.py` | diff per-tavoletta degli esiti kaphtor -> live |
| `outcome_diff_kaphtor_vs_live.json` | esito del diff per-tavoletta |

## Riproducibilità

```sh
cd cross_corpus_2026-12-10/sigla_live
# 1. decodifica (live + copia kaphtor) con validazione vs kaphtor
python3 extract_sigla.py ../sigla/database.js \
  --out sigla_live.json --signs-out sigla_live_signs.json \
  --validate ../kaphtor/sigla_db.json
python3 extract_sigla.py ../sigla/database_kaphtor_copy.js \
  --out sigla_kaphtor_redecoded.json --signs-out sigla_kaphtor_signs.json \
  --validate ../kaphtor/sigla_db.json
# 2. confronti
python3 compare_live_kaphtor.py
python3 compare_live_corpus.py
python3 diff_outcomes.py
```

Solo Python 3 stdlib, nessun'altra dipendenza. `corpus.db` è letto in
sola lettura; nessun file fuori da questa cartella viene modificato
(tranne i JSON di output qui elencati).
