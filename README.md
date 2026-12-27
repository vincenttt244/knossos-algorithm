<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9740101cb2dce4b1111645805482767e5d756725b3b280df96e3e9356611603f -->

# Knossos Algorithm — Linear A

**A research platform for studying Linear A tablets from Bronze Age
Crete: verified counts, comparisons and interactive tools, in English
and Italian.**

> Explore the Linear A tablets of Bronze Age Crete: check the
> totals, compare signs, words, goods and editions, and test
> hypotheses on **1,712 real tablets**. Certain data, deterministic
> calculations and hypotheses are always kept separate and labelled.
>
> *Small print:* Linear A remains undeciphered; no invented
> translation is offered. Warnings, provenance and evaluation levels
> (a) corroborated, (b) compatible but not proven, (c) not supported
> stay visible where they matter.

- Version: `0.1.0` (first official release)
- Author: Vincenzo
- Website / deployment: not published yet.
- GitHub topics: `linear-a`, `minoan`, `crete`, `epigraphy`,
  `digital-humanities`, `computational-epigraphy`, `bronze-age`,
  `undeciphered-script`, `fastapi`, `research-software`
- Homepage: not published yet.
- Zenodo DOI: not published yet; no DOI is claimed.

*Versione italiana completa dopo la sezione inglese.*

**WEBSITE COMING SOON. Still under development.**

## What you can do

You do not need to know tablet codes. Start from **ready-made example
tablets** (HT13, HT121, HT122B, HT62+73) and touch them: every sign
and every unit can be examined, goods, totals and missing parts light
up, the tablet can be rotated and zoomed, and units can be dragged
only as **your own test**, with an explicit banner and restore-original
always visible. The original never changes.

Tools have plain-language titles, with the technical term only as a
secondary note. Results are read first in plain language, warnings
first and numbers exactly as calculated; the complete JSON for
researchers stays below.

## Verified numbers

| | |
|---|---|
| Real corpus | 1,712 tablets, 7,984 units, 11,025 tokens, 62 sites |
| Interface | 15 sections, 263 unique DOM ids, 0 duplicates, Italian by default, IT/EN switch |
| API | FastAPI, 40 OpenAPI routes |
| Tools | 21 tools numbered 1–22 (no. 14 removed, never reused) |
| Academic sources in the platform | 55, with stated limits |
| General historical context | 26 entries, history only, each with source and level |
| Tests | [G1–G9 contracts and database refresh](ENGINE_ARCHITECTURE.md); 35 engine tests plus corpus regression checks on the pinned snapshot |

The 3 synthetic test tablets and the 9 unverified seed tablets are
excluded from real-corpus counts and always labelled.

**About `ml/`:** this public repository keeps selected ML evidence
only: the evaluation framework, sign-type v4, false-positive and D6
reports, and the key result files needed by the checks. The complete
ML archive is kept separately and is not deleted. Only
`ml/sign_type_nb.json` is loaded at runtime, by tool 13. Internal or
superseded reports are also archived separately; references to them in
historical notes do not mean those files are part of this public copy.

## The tools, in plain language

1. **Reconstruct a missing number from the totals** — administrative
   `ku-ro` / `po-to-ku-ro` totals with exact fraction arithmetic.
   Current result: 10/39 exact totals (25.6%; 28.2% with multi-face
   context), exact + reconstructed 14/39 (35.9%). Realistic ceiling
   without collation against the printed GORILA: about 33%.
2. **Signs used in similar contexts** · 3. **Who is connected to
   whom, and to which goods** · 4. **Where a part of a word ends** ·
   5. **Signs that stand alone or inside words** ·
   6. **The faces of the same tablet, together** ·
   7. **Words that often appear together**
8. **Signs that often appear in the same line** ·
   9. **Repeated pairs and triples of signs** ·
   10. **Where a sign appears, and in which position** — with a
   careful view for small sites: sites with few tablets are gently
   moved toward the general average, raw figure always beside it
   (technical note: Empirical Bayes, signs only, never goods) ·
   11. **How often words recur** (descriptive, small sample stated) ·
   12. **Totals that do not add up, and duplicated texts**
13. **What type of sign is it?** — the only ML model on the site, an
    auxiliary tool: accuracy on ambiguous units only 91.53% ± 0.93
    (5 seeds); the 95.00% global figure includes a deterministic
    filter and is **not** the model's accuracy. It does not predict
    what a sign means. The former tool 14, low-precision logogram
    candidates, was removed: a prototype with about 3 false alarms
    in 4 is not a site feature.
15. **Goods recorded at each site** · 16. **Expressions that
    repeat** · 17. **Missing or damaged parts** ·
    18. **Do the editions agree on this tablet?** — cross-source
    comparison with outcomes only, never third-party texts;
    divergences listed, nothing silently replaced.
19. **Verified studies and sources** — 55 sources with metadata;
    13 without DOI or URL and 6 without a year, `null` fields stated,
    nothing invented.
20. **Minoan civilisation, in brief** — 26 general historical-context
    entries, history only, contested dates and unknown causes stated.
21. **Similar expressions, even when damaged** — words almost equal
    to repeated expressions, shown sign by sign. They are candidates
    to check by hand, not automatic discoveries: 13 candidates at
    similarity 0.75, against a 2.79 average over 200 sign shuffles
    in the historical control. Its applicability to the current run is unverified.
22. **Context hypotheses for symbols** — where a sign or word appears
    and with what, numbers with their base and chance expectation.
    Only 74 strong patterns over 5,684 eligible comparisons pass the
    strict gate declared in advance; level (b) compatible but not
    proven, never meanings or invented translations. Descriptive
    internal-stability labels: 63 high stability, 11 caution and 33
    concentrated support, each with split-half replication over 200
    divisions, supporting tablets/sites and largest site share.
    Check against
    GORILA before interpreting. API:
    `GET /api/advanced/context-hypotheses?tablet_id=HT13`.

Three-level evaluation, never binary on linguistic merit:
(a) corroborated, (b) compatible but not proven,
(c) not supported / inconclusive. The old predictive ML is frozen and
archived separately, with selected key evidence in `ml/`, not deleted and not presented as decipherment.

## Quickstart for epigraphists

Write it as it comes. One entry point accepts a tablet code in any
usual form, a sign, or a word:

```bash
knossos inspect HT013        # also: HT 13, ht13, HT 122 b
knossos inspect '*118'       # also: AB118, A346, ku, VIN, a glyph
knossos inspect ku-ro        # a word; glyphs work too
knossos dossier HT13         # everything on one tablet, one call
knossos dossier HT122B       # companion face HT122A linked automatically
knossos similar --mode conservativo   # few solid candidates
knossos similar --mode esplorativo    # more candidates to discard by hand
```

If an input is ambiguous (for example `GRA`, two sign variants), the
options are stated and nothing is guessed silently: choose with
`--tipo tavoletta|segno|parola` or the suggested command. Companion
faces link automatically with a notice; if no companion face exists
in the data, the program says so and invents none. Research profiles
state their values and their effect on false positives; explicit
numeric parameters always win over the profile. The statistical gate
for context hypotheses never changes with the profile.

## Installation and local run

Main use: **command and notebook**. Requirements: Python 3.10, 3.11
or 3.12 (all tested).

```bash
pip install knossos-algorithm  # after PyPI publication; not uploaded yet
knossos init        # import the corpus, provenance declared
knossos gaps HT13   # check a tablet's totals
knossos similar     # similar expressions, even damaged (candidates)
knossos hypotheses --tablet HT13 # context hypotheses, level (b)
knossos import MY_TABLET.txt --id MY1 --site HT --source "my reading"
knossos analyze MY1 # analyse one tablet, imported or from the corpus
knossos analyze MY1 --3d --lang en # turn, zoom and touch the tablet
knossos analyze HT13 --3d --no-open # create the local page only
knossos sources     # 55 verified academic sources
knossos export HT13 # EpiDoc-ready XML (also JSON and CSV)
```

Import one tablet of your own from a plain text file. One line of
the file per line of the tablet, either transliteration
(`da-ta-ru VIN 5`, then `ku-ro VIN 10`) or Unicode Linear A glyphs.
It stays separate from the corpus: supplied by you, not verified,
with your provenance note, import date and file hash recorded.
An existing code is never overwritten silently: choose another
`--id`, or use `--force` only to replace your local copy, with a
warning. `knossos analyze` then shows warnings first, then certain
data, calculations and hypotheses kept separate; it also works on
corpus tablets such as `HT13`, and `--json` gives the full data.
With `--3d`, the same analysis becomes a local interactive page:
the page itself analyses the tablet on the spot, with no server and
no network, and says in plain words what it contains, which words can
be read, which goods and quantities are written, where parts are
missing and whether a total adds up. Turn the tablet by dragging the
empty clay, zoom it, and touch each sign for a plain sentence, for
example that a sign is the sound *ka*, stands for wine, is a quantity
or is a missing part; the sign type stays stated, while the technical
sign code lives only in the closed complete-data box. Highlight
goods, totals and missing parts, or use the simple view. Moving a
unit as your own test redoes the analysis on that test order.
Possible reconstructions stay in a separate hypotheses box and are
never carved on the tablet as if certain. The answers are richer:
a line-by-line account, comparisons with the whole corpus (tablet
size, where each word appears, sign distribution with a prudent view
for small sites, site goods totals, other editions SigLA/kaphtor),
useful checking questions and preset plain questions answered locally
from embedded comparison numbers, every percentage with its base.
Context hypotheses for the symbols are shown only when a brute-force
search over 5,684 eligible comparisons passes a strict gate declared
in advance (effect, FDR, split-half replication and tablet bootstrap):
74 deduplicated patterns remain, level (b) compatible but not proven:
63 high stability, 11 caution and 33 concentrated support under the
descriptive internal-stability labels added on 2026-12-13.
They say where a sign appears and with what, never what it means.
`knossos analyze` prints the same richer account in the terminal. `--output` chooses where
the page is saved, `--no-open` creates it without opening a browser,
and `--lang en` gives the English page. The notebooks show the same
interactive tablet inside the cell.

Interactive notebooks, English and Italian, executed with real
outputs: `notebooks/knossos_algorithm_en.ipynb` and
`notebooks/knossos_algorithm_it.ipynb`. They cover installation,
HT13 totals, one tablet in detail, goods by site, repeated
expressions, missing parts, edition comparison, sources, historical
context and export. No Colab link yet: it will be added only when
the public repository exists.

The local web interface is optional, not the main path:
`knossos serve` (http://127.0.0.1:8000/).

From a repository clone, for development:

```bash
python3 -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[notebook]"
knossos init               # download the declared corpus source locally
KNOSSOS_SNAPSHOT=/path/to/LinearAInscriptions.js ./check.sh  # includes corpus tests
```

`corpus.db` is a generated artefact, not a source, and is not
versioned. The corpus snapshot used for reproducibility is documented
with a SHA-256 hash in `corpus_snapshot_2026-12-09/MANIFEST.md`; the
snapshot data file is not redistributed in this repository (see
Licences).

## Repository structure

```text
knossos_cli.py           knossos command: init, serve, gaps, similar, hypotheses, import, analyze, inspect, dossier, sources, export, check
tablet_3d.py             interactive tablet page for command and notebooks
rich_output.py           richer plain answers and corpus comparisons
context_hypotheses.py    brute-force context patterns, strict gate, level (b)
notebooks/               interactive notebooks EN/IT, executed outputs
pyproject.toml           installable package definition
main.py                  FastAPI API and startup
static/index.html        web interface (one file, IT/EN)
algorithms/              algorithms: accounting, distributional,
                         network, ML sign type, reference data
advanced_algorithms.py   compatibility shim to algorithms/
tokenizer.py  database.py  corpus_tools.py  corpus_parser.py
analyzer.py   scraper.py   check_all.py  check.sh
academic_sources.json    55 academic sources (metadata)
minoan_imprint.json      historical context and verified references
signs_db.json            sign database
ml/                      selected ML evidence only (complete archive separate)
RESEARCH.md              protocol, methods, limits, checklist
STRATEGY.md              current strategy and gates
```

## Licences, attribution and third-party data

- **Code: MIT License** (`LICENSE`, Copyright (c) 2026 Vincenzo).
- **Documentation and original research texts: Creative Commons
  Attribution 4.0 International (CC BY 4.0)** (`LICENSING.md`).
- **Derived alignment outcomes
  (`cross_corpus_2026-12-10/alignment.json`): CC BY 4.0**, without
  third-party tablet texts.
- **Third-party material with incompatible or unverified licences:
  excluded from this repository** (see below).
- **Corpus: not licensed by this project** and not presented as the
  author's work. **GORILA** transcriptions (Godart and Olivier,
  *Recueil des inscriptions en linéaire A*, 1976–1985) via G. Douros /
  **lineara.xyz by Robert Hogan** (`mwenge/lineara.xyz`), used only to
  retrieve the inscriptions: credit must be kept in every reuse and
  publication. Anyone reusing the corpus must cite Hogan / lineara.xyz
  and GORILA and respect the original sources' conditions.
- **Not redistributed in this public repository** (they remain a
  local research/comparison archive, with scripts, reports and
  manifests with hashes): **SigLA** data (Salgarella and Castellan),
  dataset and drawings **CC BY-NC-SA 4.0**; **DAMOS** Linear B data,
  **CC BY-NC-SA 4.0**; **Younger** texts and the lineara.xyz snapshot
  file, with no verified redistribution licence; **kaphtor** data
  files (original data CC BY 4.0, but containing third-party material,
  GORILA transcriptions and the SigLA decoding, under their own
  conditions), excluded until inclusion with explicit attribution is
  decided.
- Cross-source comparisons: kaphtor agrees on 92.0% of known signs,
  live SigLA on 66.9%, Younger on 31.9% of syllables. Divergences are
  a work list for external review, not silently applied corrections.
  Details in `CROSS_CORPUS_REPORT.md`.
- `cross_corpus_2026-12-10/alignment.json`, also included in the
  installable package so tool 18 works installed, contains only
  aggregated comparison outcomes and divergence lists derived from
  the sources above, no third-party tablet texts. It is a derived
  research artefact of this project; the underlying transcriptions
  keep their own attribution and conditions.

This section is not legal advice.

## Honest limits

- No certainty beyond the data; no invented translation is offered.
- Transcription accuracy against the printed GORILA: **not measured**.
- 4 unexplained `ku-ro` discrepancies awaiting GORILA collation:
  HT11A, HT46A, ZA15B, HT102. External review is the author's task.
- Fractions: consensus values J=1/2, E=1/4, F=1/8, JE=3/4; other
  proposals are labelled unverified, and D=1/6 versus D=1/3 remains
  contested in the literature.
- Original analyzer with rules R4/R5/R6 not available: it was not
  reconstructed or invented.
- Touch interaction verified with automated tests and syntax checks,
  to be tried on a real phone before any public launch.

## Citation and contributions

How to cite: `CITATION.cff`. Cite the corpus separately:
lineara.xyz by Robert Hogan, GORILA transcriptions.

Contributions are welcome if they respect the project rules: numbers
with denominator and sample size, verifiable sources with DOI or URL,
no invented labels, documented negative results, `./check.sh` green.
Before opening a substantial proposal, read `RESEARCH.md`.

---

# Knossos Algorithm — Lineare A (italiano)

**Piattaforma di ricerca per studiare le tavolette in Lineare A della
Creta dell'età del Bronzo: conteggi verificati, confronti e strumenti
interattivi, in inglese e in italiano.**

> Esplora le tavolette in Lineare A della Creta dell'età del
> Bronzo: verifica i totali, confronta segni, parole, merci ed
> edizioni, e metti alla prova ipotesi su **1.712 tavolette reali**.
> Dati certi, calcoli deterministici e ipotesi sono sempre separati
> ed etichettati.
>
> *In piccolo:* la Lineare A resta indecifrata; nessuna traduzione
> inventata viene offerta. Avvertenze, provenienza e livelli di
> valutazione (a) corroborato, (b) compatibile ma non provato,
> (c) non supportato restano visibili dove contano.

- Versione: `0.1.0` (prima release ufficiale)
- Autore: Vincenzo
- Repository: https://github.com/vincenttt244/knossos-algorithm
- Sito / deploy: non ancora pubblicato.
- Descrizione GitHub (inglese): *Knossos Algorithm is an open-source research platform for the computational study of Linear A inscriptions. It provides deterministic tools to explore tablets, signs, words, goods, totals and editions, keeping certain data, calculations and hypotheses explicitly separate.*
- Topics GitHub: `linear-a`, `minoan`, `crete`, `epigraphy`,
  `digital-humanities`, `computational-epigraphy`, `bronze-age`,
  `undeciphered-script`, `fastapi`, `research-software`
- Homepage: non ancora pubblicata.
- DOI Zenodo: non ancora pubblicato; nessun DOI è dichiarato.

**SITO WEB ANCORA IN SVILUPPO.** Knossos Algorithm è, per ora, un software di ricerca
locale avanzato: prima comando, notebook e libreria Python.
L'analisi gira sul computer del ricercatore, le tavolette interattive
sono generate dal programma, provenienza del corpus e confronti tra
edizioni restano dichiarati, e le ipotesi superano un cancello
esplicito con controlli casuali. Sito e interfaccia locale sono solo
supporto opzionale o vetrina leggera, mai il cuore né la prova di
serietà. Lancio significa GitHub, Zenodo, PyPI, comando e notebook.

## Cosa puoi fare

Non serve conoscere i codici delle tavolette. Puoi partire da
**tavolette di esempio già pronte** (HT13, HT121, HT122B, HT62+73) e
toccarle: ogni segno e ogni unità si può esaminare, merci, totali e
parti mancanti si evidenziano, la tavoletta si può ruotare e
ingrandire, e le unità si possono trascinare solo come **prova tua**,
con banner esplicito e ripristino dell'originale sempre visibile.
L'originale non cambia mai.

Gli strumenti hanno titoli in linguaggio comune, con il termine
tecnico solo come nota secondaria. I risultati si leggono prima in
linguaggio comune, con le avvertenze in testa e i numeri esattamente
come calcolati; sotto resta il JSON completo per i ricercatori.

## Numeri verificati

| | |
|---|---|
| Corpus reale | 1.712 tavolette, 7.984 unità, 11.025 token, 62 siti |
| Interfaccia | 15 sezioni, 263 id DOM unici, 0 duplicati, italiano predefinito, switch IT/EN |
| API | FastAPI, 40 percorsi OpenAPI |
| Strumenti | 21 strumenti numerati 1–22 (n. 14 rimosso, mai riusato) |
| Fonti accademiche nella piattaforma | 55, con limiti dichiarati |
| Contesto storico generale | 26 voci, solo storia, ognuna con fonte e livello |
| Test | [Contratti G1–G9 e ricostruzione del database](ENGINE_ARCHITECTURE.md); 35 test dei motori e controlli del corpus sullo snapshot verificato |

Le 3 tavolette di prova sintetiche e le 9 tavolette seed non
verificate sono escluse dai conteggi del corpus reale e sempre
etichettate.

**Su `ml/`:** questa repository pubblica conserva solo prove ML
selezionate: quadro di valutazione, tipo-segno v4, chiarimento sui
falsi positivi, report D6 e file di risultati chiave necessari ai
controlli. L'archivio ML completo è conservato separatamente e non è
cancellato. Solo `ml/sign_type_nb.json` è caricato a runtime, dallo
strumento 13. Anche i report interni o superati sono archiviati
separatamente; i rimandi storici a quei file non significano che
facciano parte di questa copia pubblica.

## Gli strumenti, in linguaggio comune

1. **Ricostruire un numero mancante dai totali** — totali
   amministrativi `ku-ro` / `po-to-ku-ro` con aritmetica esatta in
   frazioni. Risultato attuale: 10/39 totali esatti (25,6%; 28,2% con
   contesto multifaccia), esatti + ricostruiti 14/39 (35,9%). Tetto
   realistico senza collazione sul GORILA cartaceo: circa 33%.
2. **Segni usati in contesti simili** · 3. **Chi è collegato a chi, e
   a quali merci** · 4. **Dove finisce una parte di parola** ·
   5. **Segni che stanno da soli o dentro le parole** ·
   6. **Le facce della stessa tavoletta, insieme** ·
   7. **Parole che compaiono spesso insieme**
8. **Segni che compaiono spesso nella stessa riga** ·
   9. **Coppie e terne di segni che si ripetono** ·
   10. **Dove compare un segno, e in che posizione** — con una vista
   prudente per i siti piccoli: i siti con poche tavolette vengono
   avvicinati con cautela alla media generale, dato grezzo sempre
   accanto (nota tecnica: Empirical Bayes, solo segni, mai merci) ·
   11. **Quanto spesso ricorrono le parole** (descrittivo, campione
   piccolo dichiarato) · 12. **Totali che non tornano e testi
   duplicati**
13. **Che tipo di segno è?** — unico modello ML nel sito, ausiliario:
    accuratezza sulle sole unità ambigue 91,53% ± 0,93 (5 seed); il
    95,00% globale include un filtro deterministico e **non** è
    l'accuratezza del modello. Non predice cosa significa un segno.
    L'ex strumento 14, candidati logogramma a bassa precisione, è stato
    rimosso: un prototipo con circa 3 falsi allarmi su 4 non è una
    funzionalità del sito.
15. **Merci registrate in ogni sito** · 16. **Espressioni che si
    ripetono** · 17. **Parti mancanti o danneggiate** ·
    18. **Le edizioni concordano su questa tavoletta?** — confronto tra
    fonti con soli esiti, mai testi di terzi; divergenze elencate,
    niente sostituito in silenzio.
19. **Studi e fonti verificate** — 55 fonti con metadati; 13 senza DOI
    né URL e 6 senza anno, campi `null` dichiarati, niente inventato.
20. **La civiltà minoica, in breve** — 26 voci di contesto storico
    generale, solo storia, date contestate e cause non note dichiarate.
21. **Espressioni simili, anche danneggiate** — parole quasi uguali a
    espressioni ripetute, mostrate segno per segno. Sono candidati da
    verificare a mano, non scoperte automatiche: 13 candidati a
    somiglianza 0,75, contro una media di 2,79 su 200 mescolamenti dei segni a
    caso nel controllo storico. L’applicabilità al calcolo corrente non è verificata.
22. **Ipotesi sul contesto dei simboli** — dove un segno o una parola
    compare e con cosa, numeri con base e atteso a caso. Solo 74
    pattern forti su 5.684 confronti eleggibili superano il cancello
    severo dichiarato prima; livello (b) compatibili ma non provati,
    mai significati o traduzioni inventate. Etichette descrittive di
    stabilità interna: 63 stabilità alta, 11 cautela e 33 supporto
    concentrato, ciascuna con replicazione su 200 divisioni a metà,
    tavolette e siti di supporto e quota massima di un sito.
    Verifica sul GORILA prima
    di interpretare. API:
    `GET /api/advanced/context-hypotheses?tablet_id=HT13`.

Valutazione a tre livelli, mai binaria sul merito linguistico:
(a) corroborato, (b) compatibile ma non provato,
(c) non supportato/inconcludente. Il vecchio ML predittivo è congelato
e archiviato separatamente, con prove chiave selezionate in `ml/`, non cancellato.

## Guida rapida per epigrafisti

Scrivi come ti viene. Un unico ingresso accetta un codice tavoletta
in qualsiasi forma abituale, un segno o una parola:

```bash
knossos inspect HT013        # anche: HT 13, ht13, HT 122 b
knossos inspect '*118'       # anche: AB118, A346, ku, VIN, un glifo
knossos inspect ku-ro        # una parola; funzionano anche i glifi
knossos dossier HT13         # tutto su una tavoletta, una sola chiamata
knossos dossier HT122B       # faccia compagna HT122A collegata da sola
knossos similar --mode conservativo   # pochi candidati solidi
knossos similar --mode esplorativo    # più candidati da scartare a mano
```

Se un input è ambiguo (per esempio `GRA`, due varianti di segno), le
opzioni sono dichiarate e nulla viene indovinato in silenzio: scegli
con `--tipo tavoletta|segno|parola` o col comando suggerito. Le facce
compagne si collegano da sole con avviso; se nei dati non c'è nessuna
faccia compagna, il programma lo dice e non ne inventa nessuna. I
profili di ricerca dichiarano valori ed effetto sui falsi positivi; i
parametri numerici espliciti hanno sempre precedenza sul profilo. Il
cancello statistico delle ipotesi di contesto non cambia col profilo.

## Installazione e avvio locale

Uso principale: **comando e notebook**. Requisiti: Python 3.10, 3.11
o 3.12, tutti provati.

```bash
pip install knossos-algorithm  # dopo la pubblicazione PyPI; non ancora caricato
knossos init        # importa il corpus, provenienza dichiarata
knossos gaps HT13   # verifica i totali di una tavoletta
knossos similar     # espressioni simili, anche danneggiate (candidati)
knossos hypotheses --tablet HT13 # ipotesi sul contesto, livello (b)
knossos import MIA_TAVOLETTA.txt --id MIA1 --site HT --source "mia lettura"
knossos analyze MIA1 # analizza una tavoletta, importata o del corpus
knossos analyze MIA1 --3d # gira, ingrandisci e tocca la tavoletta
knossos analyze HT13 --3d --no-open # crea solo la pagina locale
knossos sources     # 55 fonti accademiche verificate
knossos export HT13 # XML pronto per EpiDoc, anche JSON e CSV
```

Importa una tua tavoletta da un file di testo semplice. Una riga
del file per riga della tavoletta, in traslitterazione
(`da-ta-ru VIN 5`, poi `ku-ro VIN 10`) oppure in glifi Unicode
Lineare A. Resta separata dal corpus: fornita da te, non verificata,
con nota di provenienza, data di importazione e hash del file
registrati. Un codice già presente non viene mai sostituito in
silenzio: scegli un altro `--id`, oppure usa `--force` solo per
sostituire la tua copia locale, con avvertenza. `knossos analyze`
mostra poi avvertenze prima, dati certi, calcoli e ipotesi separati;
funziona anche sulle tavolette del corpus come `HT13`, e `--json`
dà i dati completi. Con `--3d`, la stessa analisi diventa una pagina
locale interattiva: la pagina analizza la tavoletta sul momento,
senza server e senza rete, e dice in parole semplici che cosa
contiene, quali parole si leggono, quali merci e quantità sono
scritte, dove mancano pezzi e se un totale torna. Giri la tavoletta
trascinando l'argilla vuota, la ingrandisci e tocchi ogni segno per
una frase semplice, per esempio che un segno è il suono *ka*, indica
il vino, è una quantità o è una parte mancante; il tipo di segno
resta detto, mentre il codice tecnico del segno sta solo nel riquadro
chiuso dei dati completi. Evidenzi merci, totali e parti mancanti,
oppure usi la vista semplice. Spostare un'unità come prova tua rifà
l'analisi su quell'ordine di prova. Le ricostruzioni possibili
restano in un riquadro separato di ipotesi e non vengono mai incise
sulla tavoletta come se fossero certe. Le risposte sono più ricche:
racconto riga per riga, confronti con tutto il corpus (dimensione
della tavoletta, dove compare ogni parola, distribuzione dei segni
con vista prudente per i siti piccoli, totali merce del sito, altre
edizioni SigLA/kaphtor), domande utili di controllo e domande
semplici predefinite con risposta locale dai numeri incorporati, ogni
percentuale con la sua base. Le ipotesi sul contesto dei simboli
compaiono solo quando una ricerca a potenza bruta su 5.684 confronti
eleggibili supera un cancello severo dichiarato prima (effetto, FDR,
replica nelle due metà e bootstrap per tavoletta): restano 74 pattern
deduplicati, livello (b) compatibili ma non provati: 63 stabilità
alta, 11 cautela e 33 supporto concentrato secondo le etichette
descrittive di stabilità interna aggiunte il 2026-12-13.
Dicono dove un
segno compare e con cosa, mai che cosa significa.
`knossos analyze` stampa lo stesso
racconto più ricco nel terminale. `--output` sceglie dove
salvare la pagina, `--no-open` la crea senza aprire il browser e
`--lang en` dà la pagina in inglese. I notebook mostrano la stessa
tavoletta interattiva dentro la cella.

Notebook interattivi, inglese e italiano, eseguiti con output reali:
`notebooks/knossos_algorithm_en.ipynb` e
`notebooks/knossos_algorithm_it.ipynb`. Coprono installazione,
totali HT13, una tavoletta in dettaglio, merci per sito, espressioni
ripetute, espressioni simili anche danneggiate, parti mancanti,
confronto edizioni, fonti, contesto
storico ed export. Nessun link Colab per ora: sarà aggiunto solo
quando la repository pubblica esisterà.

L'interfaccia web locale è opzionale, non la via principale:
`knossos serve` (http://127.0.0.1:8000/).

Da clone della repository, per sviluppo:

```bash
python3 -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[notebook]"
knossos init               # scarica localmente la fonte corpus dichiarata
KNOSSOS_SNAPSHOT=/percorso/LinearAInscriptions.js ./check.sh  # include i test del corpus
```

`corpus.db` è un artefatto generato, non una fonte, e non è versionato.
Lo snapshot del corpus usato per la riproducibilità è documentato con
hash SHA-256 in `corpus_snapshot_2026-12-09/MANIFEST.md`; il file dati
dello snapshot non è redistribuito in questa repository (vedi
Licenze).

## Struttura della repository

```text
knossos_cli.py           comando knossos: init, serve, gaps, similar, hypotheses, import, analyze, inspect, dossier, sources, export, check
tablet_3d.py             tavoletta interattiva per comando e notebook
rich_output.py           risposte semplici più ricche e confronti corpus
context_hypotheses.py    pattern di contesto a potenza bruta, cancello severo, livello (b)
notebooks/               notebook interattivi EN/IT, output eseguiti
pyproject.toml           definizione pacchetto installabile
main.py                  API FastAPI e avvio
static/index.html        interfaccia web (un solo file, IT/EN)
algorithms/              algoritmi: contabilità, distribuzionali, rete,
                         tipo di segno ML, dati di riferimento
advanced_algorithms.py   shim di compatibilità verso algorithms/
tokenizer.py  database.py  corpus_tools.py  corpus_parser.py
analyzer.py   scraper.py   check_all.py  check.sh
academic_sources.json    55 fonti accademiche (metadati)
minoan_imprint.json      contesto storico e riferimenti verificati
signs_db.json            database dei segni
ml/                      solo prove ML selezionate (archivio completo separato)
RESEARCH.md              protocollo, metodi, limiti, checklist
STRATEGY.md              strategia corrente e cancelli
```

## Licenze, attribuzioni e dati di terzi

- **Codice: MIT License** (`LICENSE`, Copyright (c) 2026 Vincenzo).
- **Documentazione e testi di ricerca originali: Creative Commons
  Attribution 4.0 International (CC BY 4.0)** (`LICENSING.md`).
- **Esiti derivati di allineamento
  (`cross_corpus_2026-12-10/alignment.json`): CC BY 4.0**, senza
  testi di tavolette di terzi.
- **Materiale di terzi con licenze incompatibili o non accertate:
  escluso da questa repository** (vedi sotto).
- **Corpus: non licenziato da questo progetto** e non presentato come
  opera dell'autore. Trascrizioni **GORILA** (Godart e Olivier,
  *Recueil des inscriptions en linéaire A*, 1976–1985) via G. Douros /
  **lineara.xyz di Robert Hogan** (`mwenge/lineara.xyz`), usato solo per
  reperire le scritte: menzione da mantenere in ogni riuso e
  pubblicazione. Chi riusa il corpus deve citare Hogan / lineara.xyz e
  GORILA e rispettare le condizioni delle fonti originali.
- **Non redistribuiti in questa repository pubblica** (restano archivio
  locale di ricerca/confronto, con script, report e manifesti con
  hash): dati **SigLA** (Salgarella e Castellan), dataset e disegni
  **CC BY-NC-SA 4.0**; dati **DAMOS** Lineare B, **CC BY-NC-SA 4.0**;
  testi **Younger** e file snapshot lineara.xyz, senza licenza di
  redistribuzione accertata; file dati **kaphtor** (dati originali
  CC BY 4.0, ma con materiale di terzi, trascrizioni GORILA e
  decodifica SigLA, con condizioni proprie), esclusi finché non sarà
  decisa un'inclusione con attribuzione esplicita.
- Confronti tra fonti: kaphtor concorda sul 92,0% dei segni noti,
  SigLA live sul 66,9%, Younger sul 31,9% delle sillabe. Le divergenze
  sono elenco di lavoro per la revisione esterna, non correzioni
  applicate in silenzio. Dettagli in `CROSS_CORPUS_REPORT.md`.
- `cross_corpus_2026-12-10/alignment.json`, incluso anche nel
  pacchetto installabile così lo strumento 18 gira installato,
  contiene solo esiti aggregati di confronto e liste di divergenze
  derivati dalle fonti sopra, nessun testo di tavolette di terzi. È
  un artefatto di ricerca derivato di questo progetto; le
  trascrizioni sottostanti mantengono attribuzione e condizioni
  proprie.

Questa sezione non è un parere legale.

## Limiti onesti

- Nessuna certezza oltre i dati; nessuna traduzione inventata viene
  offerta.
- Precisione della trascrizione contro il GORILA cartaceo: **non
  misurata**.
- 4 discrepanze `ku-ro` non spiegate in attesa di collazione GORILA:
  HT11A, HT46A, ZA15B, HT102. Revisione esterna a carico dell'autore.
- Frazioni: valori di consenso J=1/2, E=1/4, F=1/8, JE=3/4; le altre
  proposte sono etichettate non verificate, e D=1/6 contro D=1/3 resta
  contestato in letteratura.
- Analyzer originale con regole R4/R5/R6 non disponibile: non è stato
  ricostruito né inventato.
- Interazione tattile verificata con test automatici e sintassi, da
  provare su telefono reale prima di un lancio pubblico.

## Citazione e contributi

Come citare: `CITATION.cff`. Cita separatamente il corpus:
lineara.xyz di Robert Hogan, trascrizioni GORILA.

Contributi benvenuti se rispettano le regole del progetto: numeri con
denominatore e numerosità, fonti verificabili con DOI o URL, nessuna
etichetta inventata, risultati negativi documentati, `./check.sh`
verde. Prima di aprire una proposta sostanziale, leggi `RESEARCH.md`.

<!-- /coderabbit-ai-generated:v1 -->
