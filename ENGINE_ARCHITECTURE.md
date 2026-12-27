<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:978fc054945a45b4986afad2544b097243501c9f90190df1538d17bb61ec9f74 -->

# Knossos G1–G9 • implementation guide

Base: vincenttt244/knossos-algorithm, 3472fdc13520f1e64ade5388a6fbb0f4253d3025. Integrated source: Git tree `e2e1df87825e925ea60c166f0acb53d640170a6a` (not a commit), following tree `7ea80419bab90062eb242428da643e572f7420a1`. Technical contracts, not an evaluation of readings. All nine statuses below refer to tested software structures.

## Dependencies and ownership

```mermaid
flowchart TD
    T[G1 Tokenizer and projections] --> DB[(SQLite)]
    T --> A[G2 Parsed account and ledger]
    DB --> S[G3 Search and lexical forms]
    DB --> V[Scoped CorpusReadView]
    V --> A
    V --> D[G4 Distribution]
    V --> E[G5 Expression candidates]
    V --> N[G6 Graph and site observations]
    V --> M[G8 Sign type features]
    DB --> C[G7 Main corpus occurrence table]
    DB --> X[G9 Offline adapters]
    X -. outcomes only .-> R[G9 Artifact reader]
    Q[Persisted quantity decoder] --> N
    Q --> M
    A --> F[DossierView: local and linked sections]
    DB --> F
    F --> U[CLI and smart query]
    C --> U
    E --> U
    R --> U
    S --> U
    U --> API[API dossier]
```

Arrows show data flow. G4 and G5 share a file, not a scoring model. The graph uses search labels, not ML. The offline comparator is a repository tool; the wheel consumes the saved outcomes. No plugin registry or global corpus predicate is required.

## Engine contracts and verification

**G1 — IMPLEMENTED.** `tokenizer.project_units(ins)` yields typed `UnitProjection` objects without SQL. The forward and reverse scans skip dividers and cross lines, while the line-local left/right fields stay independent. The first quantity closes the header. `preservation_complete` maps to SQLite complete, not sign registry membership. Restoration is separate. Keep the underlying Unit unchanged while iterating. `database.Database._store_structure` inserts the projected row and original token positions. Tests: synthetic divider/line boundaries and differential ordered units/tokens for every imported tablet. The neighbor fields use final unit classes. No automatic migration of stored rows.

### Refresh G1 adjacency safely

Use the integrated CLI. Preserve the old database, user imports, local readings and source files. With writers stopped, back up the data directory including SQLite sidecars. Verify the original snapshot SHA-256 against [the manifest](corpus_snapshot_2026-12-09/MANIFEST.md). Use a **new, unused** directory; substitute your paths:

```sh
knossos init --file /path/to/LinearAInscriptions.js --data-dir /path/to/new-knossos
knossos check --data-dir /path/to/new-knossos
```

The importer reconstructs glyph text from each source record’s words, falling back to parsedInscription or transcription. It does not copy old adjacency columns. Expect 1,712 tablets, 7,984 units and 11,025 tokens on the pinned snapshot. Check the saved JS digest and compare IDs and readings. Local edits and extra tablets are not part of this rebuild: retain and reconcile them separately from their original inputs before switching. Do not use --force. After verification, point KNOSSOS_DATA_DIR at the new directory and restart consumers.

**G2 — IMPLEMENTED.** `solve_tablet_gaps` keeps input lookup, exclusions and text/mode handling. `parse_account(text, mode, policy, tablet_id)` returns a ParsedAccount with typed entries, warnings and the policy used. `solve_entries(parsed, context_subtotals)` returns an AccountingRun; .result preserves the response and .contributions indexes ledgers by total position. Entries and lines identify observations, including lost, partial, deficit, unverified and cumulative cases. Fraction values stay exact. Check `completo` separately from `coincidenza_numerica`: an incomplete grand total may have a visible delta of zero. Context labels are caller-supplied, not verified face identities. A ledger traces the calculation, not every ignored sign. Independent Analyzer, browser and graph rules remain separate. Tests: deficit, partial inputs, linked vs local, paired corpus results for both fraction policies and HT122A/B.

**G3 — IMPLEMENTED.** `CorpusTools.kwic` resolves signs, then _matching_tokens orders by tablet and token index with the original SQL limit. _contexts keeps only the current tablet's tokens. _render_kwic owns labels, positional statistics and notices. `totale` counts all matches; `restituite`, `troncato` and `base_statistiche` identify the returned sample. CSV exports all matches. Concurrent changes retry the entire query. _lexical_forms consumes rows independently of SQL. Default search excludes only synthetic records, so pasted and unverified records can appear with provenance. Tests: repeated matches, caps, search scope, CSV and lexical grouping; corpus comparison includes Kober.

**G4 — IMPLEMENTED.** `algorithms.common.read_view(db, analysis_scope(...))` returns ordered immutable mappings with tuple row groups. Default analysis excludes synthetic and pasted records; site distribution additionally excludes unverified seed. Include-all still includes all. The _load adapter preserves unpacking and identity; callers must not mutate rows. Up to three views per database generation trade memory for fewer scans. Local revision, total changes, transaction state and SQLite data_version invalidate memory. Disk cache bypasses active transactions and WAL files; generation checks guard result publication. Concurrent changes during multi-query reads can require a retry. Reopen connections after replacing database files. Physical word pairs require consecutive units on one line. `bigrammi_distinti` retains the historical filtered count (68); `bigrammi_adiacenti_distinti` counts 10. PMI describes the log ratio; Jaccard measures overlap without a null model. Tests: external commit, stale disk write, identity, immutability, scope toggles and six corpus analyses.

**G5 — IMPLEMENTED.** `extract_expressions → _templates → _rank_candidates → _smith_waterman → _traceback`; first maximum, diagonal/up/left tie order. Separate _historical_control; `alignment_evidence(db, threshold=.75)` returns a RunProvenance and result in an EvidenceEnvelope. Serialize the run with dataclasses.asdict. It binds ordered tablet/unit/token projection, occurrence and result hashes, template minima, length window, score settings, top, threshold, code identity, seed 20261211, 200 permutations and control digest. Source hash identifies the selected projection, not raw JS. Template and candidate sources retain unknown positions and incomplete contributors. Scoring uses known IDs. Matching dimensions do not verify historical applicability: original_control_input_verified remains false. Tests: same-size mutation, replay, tied maxima and all five reported thresholds. Approximate candidates are not decipherments.

**G6 — IMPLEMENTED.** `project_graph(view, CorpusTools(db))` builds directed nodes, frequencies, quantities and unknown count. Ranking keeps unweighted directed betweenness; display weights do not define distances. `aggregate_sites(view)` retains distinct document sets, exact values, missing/damaged/unvalued counters and observations keyed by logogram unit seq. A numeric head with an unvalued suffix is not an approved addend. Read nullable `qty` with `quantity_status`, `known_sum` and `weight_basis`. Frequency fallback is not a measured zero. Distinct tablets differ from occurrences. Site totals cover valued observations only; inspect `quantita_completa`. Tests: directed fixture, backend comparison, site quantity and corpus graph outputs under both weight modes.

**G7 — IMPLEMENTED.** `OccurrenceTable.read` freezes the three main-corpus universes separately. `test_contexts` uses ContextGate and ContingencyCounts. Preserve minimum occurrence gates, context margins, exclusions, stable p sort and joint BH family. Effects round to four places and odds to three before gating; split effects use raw values. Register priority, absolute effect, q then encounter order decide selection, at most three per entity and one per category. Fixed bootstrap seed 20261212, 200 replicates; stability uses the original 200 divisions. No usable resamples now yields two null bounds and an unavailable label instead of rounding None. No comparator means no test. Metadata states whether bootstrap ran. No new significance rule. Use PYTHONHASHSEED=0 for cross-process replay of legacy set encounter order. Tests: exclusions, contingency cells, forced unavailable interval and full chosen/rejected comparison.

**G8 — IMPLEMENTED.** `validate_model` verifies v4 class names, training counts, 30 feature vocabularies, conditional totals, priors, positive finite alpha and temperature. Raw bytes must match MODEL_SHA256. One validated model is cached by bytes; public loads return a copy. Missing or inconsistent data raises FileNotFoundError or ValueError without fallback training. `model_provenance()` reports the exported 6,226 ambiguous rows and historical calibration (temperature 4.7, median of five validation choices). The training snapshot digest is unknown. ML defaults to corpus_lineara_xyz only. Free inputs require registered IDs separated by whitespace. Quantity evidence is separate from trained buckets. Predictions are experimental; deterministic paths retain their origin. Tests: malformed model, changed bytes, cache invalidation, HT13 and free prediction. No training, calibration or D6′ activation.

**G9 — IMPLEMENTED.** `cross_corpus_2026-12-10/align.py` exposes AlignmentConfig and run_alignment(config), returning a dict without writes. The CLI requires --database, --registry, --kaphtor, --sigla, --younger (one or more ordered paths), --generated and --output (new file). Local SQLite is read-only. Adapters retain normalized IDs, SigLA face order and number skips, Younger best-effort splitting, and existing reorder labels. New output binds source digests and ordered local projection. The reader checks bundled bytes, legacy edition or v1 schema, comparison counts, percentages and capped divergence lists. Kaphtor collisions raise an error. Empty or wholly unknown sequences are `not_comparable` for insufficient evidence. This rule is implemented and authorized. Absent in a source differs from not listed in an artifact. Tests: import guard, synthetic end-to-end Python/CLI comparison, missing source, gap/reorder, merged faces and shipped cap. Original external inputs are unavailable; no historical regeneration.

## Interoperability and review decisions

`knossos_contracts.py` holds CorpusScope, RunProvenance, EvidenceEnvelope, QuantityObservation and the persisted quantity decoder. Scope is local to each operation. `smart_query.DossierView.read` supplies separately labelled transcription, local accounting and linked sections to CLI and smart queries; other sections keep their existing consumers and error handling. Internal envelopes do not add required API fields. FastAPI state initializes on first use. To add an engine, declare the scope, consume a view or a dedicated reader, record parameters and input identity, and project a compatibility response separately.

Open: G5 historical controls may eventually appear inline with a warning, in a separate panel or outside the main view. No choice has been made. G7 eligible row order varies with the hash seed; selection and tie rules remain unchanged. No new scientific policy was adopted. Software parity cannot resolve GORILA collation, archaeological meaning, statistical dependence or model generalization.

<!-- /coderabbit-ai-generated:v1 -->