# Snapshot del corpus — 2026-12-09

Archiviato perché la fonte a monte può sparire: il 2026-12-09 Vincenzo ha
segnalato che il file non era disponibile su GitHub (percorso da lui
controllato). Verifica fatta da Muse lo stesso giorno, ore 23:31–23:32 CET:

- `https://lineara.xyz/LinearAInscriptions.js` — **HTTP 200, presente**
- `https://raw.githubusercontent.com/mwenge/lineara.xyz/master/LinearAInscriptions.js` — **HTTP 200, presente**
- `https://raw.githubusercontent.com/lineara/lineara.github.io/master/LinearAInscriptions.js` — **HTTP 404**
  (questo percorso NON è quello usato dal progetto; il percorso corretto è
  `mwenge/lineara.xyz`, branch `master`, non `main`)
- `https://raw.githubusercontent.com/mwenge/lineara.xyz/main/LinearAInscriptions.js` — **HTTP 404**
  (branch `main` non esiste; il branch è `master`)

Le due copie live sono **identiche byte per byte**.

## File

- `LinearAInscriptions.js` — copia esatta del file scaricato il 2026-12-09
- **SHA-256:** `9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e`
- **Caratteri:** 1.480.827
- **Record:** 1.722 (`transliteratedWords`), di cui 1.712 importabili
  e 10 scartati per testo vuoto (vedi `README_FIX.md` §1)
- **Verifica del parser sullo snapshot:** `parse_lineara_js` restituisce
  1.722 record, con 9 avvisi di "JSON riparato" (KH104, KH105, THEZg15,
  THEZg16, VRYZb2, VRYZb3, KNZg57a, KNZg57b, KNZg58)

## Licenza / diritti (dall'intestazione del file stesso)

> "The author disclaims copyright to this source code. In place of a legal
> notice, here is a blessing: May you do good and not evil. May you find
> forgiveness for yourself and forgive others. May you share freely, never
> taking more than you give."

Questa è la dichiarazione presente nel file archiviato. Non è una licenza
formale scelta da questo progetto: per la pubblicazione va comunque
decisa e dichiarata una licenza per codice e dati (vedi `RESEARCH.md` §8).

## Come ricreare il database da questo snapshot

```bash
python scraper.py file corpus_snapshot_2026-12-09/LinearAInscriptions.js
```

oppure, finché la fonte live resta disponibile:

```bash
python scraper.py corpus
```

Il `corpus.db` generato è un artefatto (escluso da `.gitignore`):
SHA-256 del `corpus.db` con corpus completo + 3 fixture sintetiche
(1.715 tavolette) al 2026-12-09:
`ff923c50f75526721a93a420cd6eff5ab12007fa2f2dd3551a539d10b19c86a3`
