# Licenze — Knossos Algorithm (Lineare A), piattaforma di epigrafia computazionale

Scelta da Vincenzo il 2026-12-09: **MIT per il codice, CC BY 4.0 per la
documentazione**. Codice e dati hanno titolari diversi e vanno tenuti
separati. Questa nota non è un parere legale.

## Sintesi esplicita

- **Codice: MIT License** (`LICENSE`).
- **Documentazione e testi di ricerca originali: CC BY 4.0.**
- **Esiti derivati `alignment.json`: CC BY 4.0**, senza testi di terzi.
- **Corpus e trascrizioni di terzi: non licenziati da questo progetto
  e non redistribuiti**; citare Robert Hogan / lineara.xyz e GORILA.
- **Materiale con licenze incompatibili o non accertate: escluso.**

## 1. Codice — MIT License

File: `LICENSE`

Copyright (c) 2026 Vincenzo.

Tutto il codice in questa cartella (Python, API, `static/index.html`,
script di generazione) è rilasciato con licenza MIT: chiunque può
usarlo, copiarlo, modificarlo, pubblicarlo e ridistribuirlo, anche
commercialmente, purché mantenga l'avviso di copyright e il testo
della licenza.

Attribuzione del lavoro, da mantenere (vedi `RESEARCH.md` §6):
l'algoritmo e la piattaforma originali sono stati sviluppati con
Claude; 3 funzioni sono ricostruzioni di Muse e 5 algoritmi sono
nuovi di Muse (2026-12-09). La direzione della ricerca, le scelte
e i seed sono di Vincenzo.

## 2. Documentazione e testi di ricerca — CC BY 4.0

`README.md`, `RESEARCH.md`, `STRATEGY.md`,
`corpus_snapshot_2026-12-09/MANIFEST.md` e gli altri testi di
documentazione e ricerca originali presenti in questa repository
sono rilasciati con licenza
**Creative Commons Attribution 4.0 International (CC BY 4.0)**:
https://creativecommons.org/licenses/by/4.0/

Chiunque può condividere e adattare questi testi, anche per fini
commerciali, purché citi l'autore (Vincenzo, Knossos Algorithm — Lineare A, piattaforma
di epigrafia computazionale, 2026) e indichi le modifiche apportate.
Il testo legale completo è quello di Creative Commons, non è
riprodotto qui.

## 3. Dati del corpus — NON coperti dalle licenze sopra

Il corpus **non** è licenziato da questo progetto e non va
presentato come opera di Vincenzo:

- File `corpus_snapshot_2026-12-09/LinearAInscriptions.js`:
  fonte lineara.xyz di **Robert Hogan** (repository
  `mwenge/lineara.xyz`), usato solo per reperire le scritte.
  L'intestazione del file stesso dichiara: "The author disclaims
  copyright to this source code. In place of a legal notice, here
  is a blessing: May you do good and not evil. May you find
  forgiveness for yourself and forgive others. May you share
  freely, never taking more than you give."
- Trascrizioni sottostanti: **GORILA** (Godart e Olivier,
  *Recueil des inscriptions en linéaire A*, 1976–1985),
  via G. Douros / lineara.xyz. Vanno citate come fonte.

Chi riusa il corpus deve citare Hogan / lineara.xyz e GORILA,
e rispettare le condizioni delle fonti originali. Lo snapshot
**non è redistribuito in questa repository pubblica**: restano solo
il manifest con hash SHA-256 e la provenienza (vedi
`corpus_snapshot_2026-12-09/MANIFEST.md`). Materiale di terzi con
licenze incompatibili o non accertate (SigLA e DAMOS CC BY-NC-SA 4.0,
Younger e snapshot lineara.xyz senza licenza di redistribuzione
accertata, file dati kaphtor con materiale di terzi) è escluso.

## 4. Come citare questo progetto

Vedi `CITATION.cff`. In breve: Vincenzo, *Knossos Algorithm — Lineare A, piattaforma
di epigrafia computazionale*, versione di lavoro 2026-12-09,
con menzione del corpus lineara.xyz di Robert Hogan (GORILA).


## Derived comparison outcomes (`alignment.json`)

`cross_corpus_2026-12-10/alignment.json` (172,005 bytes, generated
2026-12-10) is included in the repository and in the installable
package so tool 18, edition comparison, works installed. It contains
only aggregated comparison outcomes, counts, percentages and
divergence lists (tablet id, outcome, length/position detail) derived
by this project from kaphtor, SigLA and Younger transcriptions. It
contains no third-party tablet texts and no redistributed corpus.
The underlying transcriptions keep their own attribution and
conditions: GORILA (Godart and Olivier) via G. Douros / lineara.xyz
by Robert Hogan; SigLA CC BY-NC-SA 4.0; kaphtor original data
CC BY 4.0 with third-party material under its own conditions;
Younger with no verified redistribution licence. This derived file
is documentation/data of this project under CC BY 4.0, without
prejudice to the sources' rights in the underlying transcriptions.
