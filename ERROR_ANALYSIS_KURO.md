# Error analysis — le 24 discrepanze esatte dei totali ku-ro

**Progetto:** Knossos Algorithm (Lineare A) · **Data:** 2026-12-10
**File di riferimento:** `REPORT_PRECISIONE.md` (§2), `README_FIX.md` (§ "Error analysis ku-ro 2026-12-10")
**Metodo:** `solve_tablet_gaps` con `use_unverified_fractions=True`, senza contesto di facce (salvo il po-to-ku-ro, valutato anche con `link_tablet_faces`).
**Fonti di confronto:** `CROSS_CORPUS_REPORT.md` e `cross_corpus_2026-12-10/alignment.json` (kaphtor, SigLA, Younger); `cross_corpus_2026-12-10/sigla_live/` (SigLA live, 827 documenti); note kaphtor per tavoletta (in `cross_corpus_2026-12-10/kaphtor/corpus.json`); pagina "Linear A Numbers: Reading Minoan Totals Without the Language" (artwaste.land, consultata il 2026-12-10, che cita Hooker 1975, Duhoux 1989, Younger 2023).

## 1. Baseline e una correzione al denominatore

`REPORT_PRECISIONE.md` riporta, sui totali contabili ku-ro analizzati:

| | n | % |
|---|---|---|
| totali analizzati | 42 | 100% |
| esatti | 8 | 19,0% |
| discrepanza_esatta | 24 | 57,1% |
| ricostruiti | 3 | 7,1% |
| sottodeterminati | 4 | 9,5% |
| non risolvibili | 2 | 4,8% |
| incoerente | 1 | 2,4% |

**Correzione al denominatore (stesso errore di mescolamento già corretto per i conteggi di corpus): i 42 record includono 3 fixture sintetiche.** Sul solo corpus reale i totali sono **39**, con **6 esatti (15,4%)** e **23 discrepanze**. Le 3 fixture sono: FIXTURE-HT122B ku-ro (esatto), FIXTURE-HT122B po-to-ku-ro (discrepanza, Δ=32) e FIXTURE-HT24B (esatto). **Le 24 discrepanze analizzate qui sono quindi 23 record reali su 21 tavolette (HT123+124A ×2, HT127B ×2) più 1 fixture.** Tutte le tavolette sono di Haghia Triada (HT) tranne ZA15B (Zakros).

I numeri di `REPORT_PRECISIONE.md` **non sono stati modificati**: 19,0% resta il valore misurato il 2026-12-09 con il codice di allora. I valori nuovi di questo report sono misurati con il codice corretto il 2026-12-10 e vanno citati come tali.

Definizione: un record è `discrepanza_esatta` quando il totale dichiarato T e la somma Σ degli addendi visibili sono entrambi calcolabili esattamente (aritmetica con `Fraction`, nessuna approssimazione) ma T − Σ = Δ ≠ 0, senza lacune numeriche nel segmento. Il Δ è quindi esatto; ciò che non torna è il conto dello scriba — oppure il nostro modello del conto.

## 2. Tabella delle 24 discrepanze

T, Σ e Δ sono frazioni esatte (interi scritti come tali). "Prima" = codice del 2026-12-09; "Dopo" = codice corretto il 2026-12-10 (salvo dove indicato "proposta", non applicata). Cause: (a) frazione non di consenso/ambigua; (b) lacuna / segno ignoto / addendo mancante; (c) legatura o segno composto contato male; (d) lettura diversa in kaphtor/SigLA/Younger; (e) totale dichiarato ambiguo, ricostruito o danneggiato; (f) bug o regola di calcolo mancante nel codice; (g) altra (specificata).

| # | Tavoletta (riga) | Sito | T | Σ prima | Δ prima | Causa | Evidenza | Correzione | Effetto |
|---|---|---|---|---|---|---|---|---|---|
| 1 | HT102 r9 | HT | 1060 | 1070 | −10 | (e) | Note kaphtor: con WI 10 le voci sommano a 1070; il ku-ro mostra 1060, "six tens beside a break with room for a seventh" (GORILA I 169). Danno al totale stesso, non alle voci. | Nessuna (totale danneggiato) | Resta discrepanza |
| 2 | HT109 r5 | HT | 129 | 8 | 121 | (b) | Note kaphtor: righe 3–4 si aprono sul bordo sinistro rotto (]KU-RO 129, ]A-RA-JU 123); l'inizio di entrambe le parole può essere perduto. Somma dell'intera tavoletta 131 (Δ=−2). | Proposta: totale di tutta la tavoletta, non della sezione (Δ=−2, non esatto) | Resta discrepanza |
| 3 | HT110A r3 | HT | 100 | 21 | 79 | (b) | Addendi perduti; somma dell'intera tavoletta 96 (Δ=4). | Proposta: totale di tutta la tavoletta (Δ=4, non esatto) | Resta discrepanza |
| 4 | HT116B r1 | HT | 100 | 0 | 100 | (b) | Segmento vuoto: nessun addendo visibile. Note kaphtor: "Totals of HT 116a. GRA 100[ is broken at the right; the recto's grain sums to 109"; *304 15 combacia; OLE 17 contro 18 del recto. | Proposta: è un totale di HT116a, non di HT116b (da verificare in revisione esterna) | Resta discrepanza; proposta V6: non_risolvibile |
| 5 | HT117A r12 | HT | 10 | 9 | 1 | **(f)** | La voce contiene ma-ka-ri-te, **ki-ro**, u-mi-na-si, u-su e veniva classificata come deficit ki-ro: il suo 1 era escluso dalla somma. | **Applicata (bug): ki-ro conta come operatore solo se è la prima parola della voce** | **Esatto (Σ=10, Δ=0)** |
| 6 | HT118 r9 | HT | 30 | 50 | −20 | (g) KI autonomo | Note kaphtor: "MA-DI 15, QA-QA-RU 6, A-RI-SU 4 and RI-RU-MA 10 sum to 35 against KU-RO 30, five omitted (Younger 2023). The KI values after the first three entries, 10 + 4 + 1, equal the final KI 15. KI abbreviates KI-RO 'owed' (Hooker 1975; Duhoux 1989, 79, cited by Younger 2023)". SigLA classifica le quattro occorrenze AB67/KI come logogrammi. | Proposta: classificare il KI autonomo (AB067) come voce ki-ro: conto nominale 35 contro 30 (Δ=−5), conto KI 15=15 esatto | Resta discrepanza (Σ=39, Δ=−33 dopo il fix n. 4, che somma il deficit ki-ro 1) |
| 7 | HT119 r10 | HT | 160 | 159 | 1 | (g) arrotondamento | Note kaphtor: "The nine entries sum to 159 against KU-RO 160, rounded (Younger 2023)"; quantità concordi (*327 34, VIR 68, KU-RO 160). | Nessuna (arrotondamento dello scriba) | Resta discrepanza |
| 8 | HT11A r4 | HT | 10 | 6 | 4 | (d) | Note kaphtor: il numerale della prima voce è "broken before 3" (GORILA I 23), quindi forse troncato. | Nessuna: serve collazione GORILA | Resta discrepanza |
| 9 | HT122B r8 (po-to-ku-ro) | HT | 97 | 65 | 32 | **(f)** | Il gran totale sommava solo i ku-ro (65 locale + 31 di HT122a = 96). Note kaphtor per HT122b: "Across both faces, KU-RO(a) 31 + KU-DA 1 + KU-RO(b) 65 = PO-TO-KU-RO 97" e "Preserved entries total 15 against KU-RO 65, so entries totaling 50 are lost". | **Applicata (bug): il gran totale somma anche le voci residue dopo l'ultimo ku-ro di ciascuna faccia** | **Esatto con contesto (Σ=97 = 65+31+1, Δ=0)** via `link_tablet_faces`; in `solve_tablet_gaps` senza contesto resta discrepanza Δ=32 |
| 10 | HT123+124A r13 | HT | 187/2 | 2095/24 | 149/24 | **(f)** | La voce "pu VIN OLIV 31 1/2" veniva attribuita a VIN (primo logogramma) e le voci senza logogramma venivano sommate anche in un totale con chiave. GORILA/Younger (via artwaste.land): le consegne OLIV sommano a 93½ esattamente. | **Applicata (bug): chiave-bene = ultimo logogramma; filtro per bene stretto** | **Esatto (Σ=187/2, Δ=0)** |
| 11 | HT123+124A r15 | HT | 401/16 | 2851/24 | −4499/48 | **(f)** | Il segmento del ku-ro senza chiave ri-sommava le voci OLIV e *308 già totalizzate alla r.13 (somma insensata 2851/24 ≈ 118,8). Note kaphtor: due frammenti congiunti, palinsesto; danno centrale sulla terza frazione *308; GORILA legge DA-TU, SigLA KI; A711 (X), A701 (A), A706 (H) mantengono le etichette perché i valori sono incerti o contestati. | **Applicata (bug): il segmento di un totale senza chiave riparte dall'ultimo totale di qualsiasi bene. Σ ora 0 (segmento vuoto, Δ=401/16).** Proposta (non applicata): modello *308 = 33/4+35/4+97/24+17/4 = 607/24, Δ=−11/48, con A=1/24 tentata e danneggiata al centro | Resta discrepanza (somma onesta 0 invece di 118,8); proposta V6: non_risolvibile |
| 12 | HT127B r4 | HT | 156 | 13 | 143 | (b) | Addendi perduti; somma dell'intera tavoletta 149 (Δ=7). | Proposta: totale di tutta la tavoletta (Δ=7, non esatto) | Resta discrepanza |
| 13 | HT127B r10 | HT | 292 | 136 | 156 | **(f)** | Il ku-ro successivo totalizza anche il precedente: 156 + 136 = 292. Note kaphtor per HT127b: "KU-RO 292 sums the section total *307 156, KU 72, VIR+*313c 24, KI+MU 15, *301 11 and the erased KI+MU 14 (278 + 14), so the scribe totalled before erasing (Younger 2023)". | **Applicata (regola di calcolo): totale cumulativo, flag `cumulativo`, Δ riportato 0, Δ grezzo in `delta_senza_totale_precedente`** | **Esatto cumulativo (Σ=136, Δ=0)** |
| 14 | HT13 r8 | HT | 261/2 | 131 | −1/2 | (g) errore scriba | Nota dell'editore del corpus (citata anche da artwaste.land): "KU-RO here records 130.5, but the numbers total 131". | Nessuna (errore dello scriba documentato) | Resta discrepanza |
| 15 | HT25B r3 | HT | 16 | 0 | 16 | (b) | Segmento vuoto: nessun addendo visibile. | Nessuna | Resta discrepanza; proposta V6: non_risolvibile |
| 16 | HT46A r3 | HT | 87/2 | 1 | 85/2 | (b) | Frammento: una sola voce visibile (mu-ru 1) tra lacune; lacune adiacenti al numerale (valore forse troncato). | Nessuna: serve collazione GORILA | Resta discrepanza |
| 17 | HT67 r3 | HT | 420 | 0 | 420 | (b) | Segmento vuoto: solo lacune prima del ku-ro (la r.4, dopo il totale, ha ni\|te 400). | Nessuna | Resta discrepanza; proposta V6: non_risolvibile |
| 18 | HT74 r3 | HT | 20 | 0 | 20 | (b) | Segmento vuoto: solo lacune. | Nessuna | Resta discrepanza; proposta V6: non_risolvibile |
| 19 | HT88 r11 | HT | 6 | 38 | −32 | (g) reset di sezione | Note kaphtor: "KI-RO introduces six one-unit entries and KU-RO 6 gives their exact sum" — le prime tre voci (20, 6, 7) sono un'altra sezione senza totale; le sei voci da 1 dopo ki-ro sommano a 6. | Proposta (non applicata): reset di sezione all'intestazione ki-ro autonoma. Il fix n. 4 somma il deficit ki-ro 1: Σ=39, Δ=−33 | Resta discrepanza |
| 20 | HT94A r6 | HT | 110 | 111 | −1 | (g) errore scriba | Voci 62+20+7+18+4 = 111, tutte visibili, nessuna lacuna nel segmento: errore di ±1 dello scriba (come HT119, HT13). | Nessuna | Resta discrepanza |
| 21 | HT94B r7 | HT | 5 | 4 | 1 | **(f)** | Il deficit ki-ro 1 del segmento veniva escluso dalla somma (i deficit erano solo registrati, mai sommati). | **Applicata (bug): i deficit ki-ro valorizzati del segmento si sommano al totale dovuto** (`deficit_ki_ro_sommato`) | **Esatto (Σ=5, Δ=0)** |
| 22 | HT9A r9 | HT | 127/4 | 31 | 3/4 | (a) | Δ = 3/4 = esattamente una JE. Le quantità concordano in kaphtor (SA-RO VIN, PA-DE 5¾, *306-TU 10, DI-NA-U 4, QE-PU 2, *324-DI-RA 2½, TA-I-AROM 2½, A-RU 4¼, KU-RO 31¾): nessuna lettura diversa spiega il Δ. Differenza di lunghezza kaphtor 37 vs 38 segni. | Nessuna: non si inventa una frazione JE da nessuna parte | Resta discrepanza |
| 23 | ZA15B r3 | ZA | 78 | 3 | 75 | (b) | Una sola voce visibile (ka-di VIN 3) prima del ku-ro VIN 78; tavoletta frammentaria (r.2 glifo sconosciuto "—"). | Nessuna: serve collazione GORILA | Resta discrepanza |
| 24 | FIXTURE-HT122B r5 (po-to-ku-ro) | FI | 97 | 65 | 32 | (f) fixture | Fixture sintetica, senza facce collegate e senza residui: il gran totale non può tornare per costruzione. Non è un record reale. | Nessuna (fixture) | Resta discrepanza |

## 3. Distribuzione delle cause (23 record reali; la fixture è contata a parte)

| Causa | n reali | % sui 23 | Diventano esatti con i fix applicati |
|---|---|---|---|
| (a) frazione non di consenso / ambigua | 1 (HT9A) | 4,3% | 0 |
| (b) lacuna / segno ignoto / addendo mancante | 9 (HT109, HT110A, HT116B, HT127B r4, HT25B r3, HT46A, HT67, HT74, ZA15B) | 39,1% | 0 |
| (c) legatura / segno composto contato male | 0 | 0% | — |
| (d) lettura diversa in kaphtor/SigLA/Younger | 1 (HT11A) | 4,3% | 0 |
| (e) totale dichiarato ambiguo / ricostruito / danneggiato | 1 (HT102) | 4,3% | 0 |
| **(f) bug o regola di calcolo mancante** | **6 (HT117A, HT122B, HT123+124A r13, HT123+124A r15, HT127B r10, HT94B)** | **26,1%** | **5 su 6** (r15: somma corretta ma non esatta) |
| (g) altra (errore scriba, arrotondamento, KI autonomo, reset di sezione) | 5 (HT118, HT119, HT13, HT88, HT94A) | 21,7% | 0 (proposte, non applicate) |
| **Totale reali** | **23** | **100%** | **5** |
| Fixture (FIXTURE-HT122B po-to-ku-ro) | 1 | — | 0 (per costruzione) |

**Lettura:** la causa più frequente è la perdita di dati (b, 39,1%): tavolette frammentarie con addendi perduti, non errori di calcolo. La seconda causa è il codice (f, 26,1%): è l'unica correggibile senza nuove fonti, ed è stata corretta in 5 casi su 6. Nessuna discrepanza è spiegata da una legatura contata male (c, 0 casi). Le letture diverse tra fonti (d) spiegano 1 solo caso: il confronto incrociato conferma le quantità, non le smentisce — le 47 divergenze di lettura kaphtor e le 21 SigLA riguardano quasi sempre segni e lacune, non i numerali dei totali.

## 4. Distribuzione dei Δ (24 record, valori prima dei fix)

- **Segno:** 18 positivi, 6 negativi. Lo scriba sottostima più spesso di quanto sovrastimi (i totali dichiarati sono quasi sempre maggiori delle somme visibili: addendi perduti, non voci in eccesso).
- **Δ = +1 (3 volte):** HT117A, HT119, HT94B. È il Δ più frequente. Due dei tre erano bug (HT117A, HT94B, ora esatti); il terzo è un arrotondamento (HT119).
- **Δ = 32 (2 volte):** HT122B e la fixture — lo stesso gran totale 97 con la stessa struttura; il caso reale è ora esatto con contesto.
- **Δ = −1 (1), Δ = −1/2 (1), Δ = +3/4 (1):** HT94A, HT13, HT9A — piccoli scarti, tutti errori/arrotondamenti dello scriba o frazione mancante, nessuno correggibile dal codice.
- **Δ frazionario (5):** 149/24 (r13, bug), −4499/48 (r15, bug), −1/2 (HT13), 85/2 (HT46A, frammento), 3/4 (HT9A). I due Δ frazionari "strani" (149/24 e −4499/48) erano entrambi bug di HT123+124A: dopo i fix, r13 è esatto e r15 ha Δ intero 401/16.
- **Δ grandi, |Δ| ≥ 75 (7):** 121, 79, 100, 143, 156, 420, 75 — tutti (b) addendi perduti tranne HT127B r10 (156, cumulativo, ora esatto). Un Δ grande non è un errore di calcolo: è una sezione perduta.
- **Δ = intero T (segmento vuoto, 4 reali + 0 fixture):** HT116B (100), HT25B r3 (16), HT67 (420), HT74 (20) — più HT123+124A r15 dopo il fix (401/16). Sono 5 record il cui Δ è banalmente uguale al totale: la "discrepanza esatta" qui non dice nulla sul conto, dice solo che la sezione è perduta (vedi §6, proposta V6).

## 5. Cause sistematiche e quantificazione prima/dopo

Simulazione eseguita in `/tmp/simulate_fixes3.py` (replica del risolutore) e confermata dal diff prima/dopo sul codice reale, record per record (nessun altro record ha cambiato stato; ricostruiti 3, sottodeterminati 4, non risolvibili 2, incoerente 1 invariati).

| Fix (codice) | Record che cambiano | Prima | Dopo |
|---|---|---|---|
| V1 chiave = ultimo logogramma + filtro stretto | HT123+124A r13 | discrepanza, Σ=2095/24, Δ=149/24 | **esatto, Σ=187/2, Δ=0** |
| V2 ki-ro operatore solo se prima parola | HT117A r12 | discrepanza, Σ=9, Δ=1 | **esatto, Σ=10, Δ=0** |
| V3 deficit ki-ro incluso (filtro stretto) | HT94B r7 | discrepanza, Σ=4, Δ=1 | **esatto, Σ=5, Δ=0** |
| V3 (effetto collaterale) | HT88 r11 | discrepanza, Σ=38, Δ=−32 | discrepanza, Σ=39, Δ=−33 |
| V4 po-to-ku-ro con residui (via `link_tablet_faces`) | HT122B r8 | discrepanza, Σ=65, Δ=32 | **esatto, Σ=97, Δ=0** (65+31+1) |
| V5 totale cumulativo | HT127B r10 | discrepanza, Σ=136, Δ=156 | **esatto cumulativo, Δ=0** (156+136=292) |
| Segmento gran totale senza chiave | HT123+124A r15 | discrepanza, Σ=2851/24, Δ=−4499/48 | discrepanza, Σ=0, Δ=401/16 (somma onesta) |

**Ogni fix tocca un solo record** (tranne V3, che tocca anche HT88 in peggio di 1, documentato sopra): non c'è una singola causa sistematica che risolva molte discrepanze in un colpo. I fix sono cinque correzioni indipendenti, ciascuna con evidenza esterna (GORILA/Younger via kaphtor o artwaste.land) e ciascuna con un solo record interessato. Questo è coerente con la distribuzione delle cause: il grosso delle 24 è perdita di dati (b) o errore dello scriba (g), non un errore sistematico del motore.

**Pattern per faccia a/b:** 2 tavolette hanno due record ciascuna (HT123+124A, HT127B) e in entrambi i casi i due record hanno cause diverse (bug+bug, lacuna+cumulativo). Nessun pattern per faccia: le facce a e b non si comportano diversamente. **Pattern per sito:** 23/23 record reali sono HT (Haghia Triada) e 1 è ZA (Zakros): è la composizione del corpus dei totali, non un effetto di sito — le tavolette con totali ku-ro sono quasi tutte di Haghia Triada.

## 6. Proposte non applicate (interpretazione epigrafica, non codice)

Queste correzioni **non sono state applicate** a codice o dati: richiedono una decisione di revisione esterna (Vincenzo) o un modello nuovo da validare. Per ciascuna, l'effetto atteso se accettata:

| Proposta | Record | Effetto se accettata | Certezza | Cosa serve per decidere |
|---|---|---|---|---|
| V6: segmento vuoto → `non_risolvibile` (cambio di tassonomia) | HT116B, HT25B r3, HT67, HT74, HT123+124A r15 | Discrepanza 19 → 14 (solo corpus, plain); 18 → 13 (con contesto). Nessun nuovo esatto. | Alta (è una classificazione, non un'interpretazione) | Decisione di Vincenzo sulla tassonomia |
| Reset di sezione all'intestazione ki-ro autonoma | HT88 r11 | **Esatto (6=6)** sulle sei voci da 1 dopo ki-ro; le prime tre voci (20, 6, 7) restano una sezione senza totale | Alta (note kaphtor) | Modello di segmentazione da validare su altre tavolette con ki-ro autonomo |
| KI autonomo (AB067) come voce ki-ro | HT118 r9 | Conto KI 15=15 **esatto**; conto nominale 35 contro 30 (Δ=−5, resta discrepanza) | Media (note kaphtor + SigLA classifica AB67 come logogramma) | Decisione su cosa sia KI autonomo: logogramma o abbreviazione di KI-RO |
| Totale dell'altra faccia | HT116B r1 | Il record diventa un totale di HT116a (da confrontare con il recto: GRA 109, *304 15, OLE 17 contro 18) | Media (note kaphtor) | Collazione HT116a/b |
| Modello *308 per HT123+124A r15 | HT123+124A r15 | Σ=607/24, Δ=−11/48 (vicino, non esatto) | Bassa (A=1/24 tentata, frazione danneggiata al centro) | Collazione GORILA del palinsesto |
| Totale di tutta la tavoletta | HT109 r5, HT110A r3, HT127B r4 | Δ=−2, +4, +7 (vicini, non esatti) | Bassa (nessuna fonte li conferma come totali globali) | Collazione GORILA |
| Frazione JE mancante | HT9A r9 | Nessun modello onesto: il Δ=3/4 non ha una voce a cui attribuirsi | — | Collazione GORILA (la quantità della prima voce potrebbe essere troncata) |

**Non spiegate** (nessuna ipotesi disponibile con i dati attuali): HT11A (numerale forse troncato, "broken before 3"), HT46A (frammento, una sola voce visibile), ZA15B (frammento, una sola voce visibile), HT102 (totale danneggiato: il Δ=−10 è spiegato come danno, ma il valore originario del totale non è recuperabile). Per tutte e quattro serve la collazione con GORILA cartaceo.

## 7. Stima onesta del nuovo tasso di esatti

Valori **misurati** con il codice corretto il 2026-12-10 (diff prima/dopo record per record; `./check.sh` TUTTO OK):

| Misura | Prima (2026-12-09) | Dopo i fix (2026-12-10) |
|---|---|---|
| Esatti, solo corpus, plain solve (39 record) | 6/39 = 15,4% | **10/39 = 25,6%** (di cui 1 cumulativo) |
| Esatti, solo corpus, con contesto multifaccia (39) | 6/39 = 15,4% | **11/39 = 28,2%** |
| Esatti, con fixture, plain solve (42, come REPORT_PRECISIONE) | 8/42 = 19,0% | **12/42 = 28,6%** |
| Esatti, con fixture, con contesto (42) | 8/42 = 19,0% | **13/42 = 31,0%** |
| Esatti + ricostruiti, solo corpus, con contesto | 9/39 = 23,1% | **14/39 = 35,9%** |
| Discrepanza, solo corpus, plain solve | 23/39 = 59,0% | 19/39 = 48,7% |
| Discrepanza, solo corpus, con contesto | 23/39 = 59,0% | 18/39 = 46,2% |

**Intervallo onesto.** Il valore da citare è **25,6%–28,2% sul solo corpus** (plain vs con contesto), **28,6%–31,0% con fixture**. La differenza tra i due estremi è un solo record (HT122B po-to-ku-ro), che può essere valutato correttamente solo con il contesto multifaccia: il valore con contesto (28,2% / 31,0%) è quello metodologicamente corretto, quello plain (25,6% / 28,6%) è quello confrontabile con REPORT_PRECISIONE.

**Se si accettassero anche le proposte interpretative** (reset di sezione HT88 + conto KI HT118, §6): **12/39 = 30,8%** plain, **13/39 = 33,3%** con contesto, solo corpus. Queste sono stime condizionali, non misure: i due record restano discrepanza finché le proposte non sono accettate e applicate.

**Limite superiore realistico senza nuove fonti.** Delle 19 discrepanze reali rimaste (plain, solo corpus), 9 sono perdita di dati (b), 5 sono errori o arrotondamenti dello scriba (g), 1 è un totale danneggiato (e): **15 su 19 non sono correggibili con nessun fix di codice** — lo scriba ha sbagliato, o la tavoletta è rotta. Restano 10 record con proposte interpretative (§6), di cui al massimo 2 diventerebbero esatti (HT88, certo; HT118, solo per il conto KI, mentre il conto nominale resterebbe discrepante). Il tasso di esatti **non può salire oltre ~33%** su questi 39 record senza collazione GORILA: il 19,0% → 28,6% (o 31,0% con contesto) è quasi tutto il guadagno ottenibile dal codice. Ulteriori guadagni richiedono dati nuovi (collazione), non calcoli nuovi.

## 8. Limiti

- **Denominatore piccolo:** 39 record reali; un record vale 2,6 punti percentuali. Gli intervalli di confidenza sono larghi: 10/39 = 25,6% ha IC95% Wilson [14,6%–41,1%]; 11/39 = 28,2% ha IC95% [16,5%–43,8%]. Il miglioramento da 6 a 10–11 esatti è reale (ogni fix è verificato record per record con evidenza esterna), ma la percentuale va citata con il denominatore.
- **Il po-to-ku-ro è valutato con contesto solo via `link_tablet_faces`:** `solve_tablet_gaps` da solo e `/api/advanced/anomalies` non usano il contesto, quindi vi HT122B po-to-ku-ro resta discrepanza (Δ=32). È una limitazione nota dell'endpoint anomalie, non un errore di conto.
- **Il cumulativo è un modello con un solo caso** (HT127B r10): la regola è confermata da Younger 2023 per quella tavoletta, ma non è stata osservata altrove nel corpus. Se apparissero altri totali cumulativi, la regola li troverebbe; se la regola fosse sbagliata, il danno è limitato a quel record (flag `cumulativo` dichiarato).
- **Il deficit ki-ro è un modello con due casi** (HT94B esatto, HT88 con Δ peggiorato di 1): la regola è confermata dalla letteratura (KI-RO = "owed"), ma HT88 mostra che sommare il deficit non basta quando la sezione va resettata.
- **Le note kaphtor sono un commento secondario**, non GORILA cartaceo: le cause (b), (d), (e) e (g) che si appoggiano a quelle note restano da confermare in revisione esterna.
- **Nessuna tavoletta è stata collazionata con GORILA cartaceo** in questo lavoro: la trascrizione resta quella di lineara.xyz, confermata al 92,0% sui segni noti da kaphtor (`CROSS_CORPUS_REPORT.md`).

## 9. Prossimi passi

1. **Revisione esterna (Vincenzo):** decidere le proposte del §6, in ordine: V6 (tassonomia, costo zero), reset di sezione HT88, KI autonomo HT118, totale HT116B, modello *308 HT123+124A r15.
2. **Collazione GORILA** delle 4 non spiegate (HT11A, HT46A, ZA15B, HT102) e delle 9 con addendi perduti (b): è l'unico passo che può far salire il tasso oltre il ~33%.
3. **Contesto nelle anomalie:** far usare a `detect_duplicates_and_anomalies` il contesto multifaccia per i po-to-ku-ro (oggi HT122B vi resta discrepanza).
4. **Validare il modello cumulativo e il reset di sezione** su altre tavolette con più ku-ro o con ki-ro autonomo, quando il corpus si allargherà (SigLA live ne ha 29 in più).
5. **Aggiornare `REPORT_PRECISIONE.md`** solo dopo che una correzione interpretativa sarà stata accettata e riverificata: i numeri di questo report sono la misura corrente, quelli di REPORT_PRECISIONE restano il misurato del 2026-12-09.

## Appendice — riproducibilità

- Codice: `advanced_algorithms.py` (fix in `_build_entries.close`, `solve_tablet_gaps`, `_leftover_after_last_kuro`, `link_tablet_faces`); test in `advanced_algorithms.py` (5 test sintetici + multiface aggiornato), `database.py` (multiface HT122 aggiornato), `check_all.py` §1b (9 controlli sui record reali).
- Verifica: `./check.sh` TUTTO OK — tokenizer 22, database 38, corpus_tools 27, advanced_algorithms 72, scraper 18, main 50, check_all 33 — **260 controlli, 0 FAIL** (2026-12-10).
- Diff prima/dopo: confronto record per record tra i risultati del codice 2026-12-09 (simulazione in `/tmp/simulate_fixes3.py`, risultati in `/tmp/sim_results.json`) e il codice corretto; cambiano solo i 6 record della tabella §5.
- Dati: `corpus.db` (1.712 tavolette, snapshot SHA-256 `9a14cc30…`) **non modificato**; `corpus_snapshot_2026-12-09/` intatto; nessun dato epigrafico aggiunto o cambiato.
