<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5a451a629d16b90e21a4363766be5335f1913df5902b1746d2dc6e356505da08 -->

# Knossos Algorithm — Strategia
## Aggiornato: 2026-12-14 — Stato corrente e piano verso 94,0/100

Stato corrente verificato: software di ricerca avanzato in beta solida,
audit iniziale **84/100 complessivo** e **86/100 nucleo tecnico**;
stima prudente corrente stessa rubrica **88,7/100**, intervallo
**88,4–89,0**, non un voto certificato. Sotto-obiettivo prefissato
**94,0/100** prima di qualsiasi integrazione Approximate Decipherment:
al lancio l'AD non sara' integrata; eventuale classificatore di gruppi
solo dopo soglia raggiunta e cancelli scientifici separati. Corpus reale 1.712
tavolette, 7.984 unità, 11.025 token, 62 siti; **21 strumenti**
numerati 1-22 (14 assente); 55 fonti; API 40 percorsi OpenAPI;
interfaccia HTML solo luogo di test;
Verifica G1–G9: `./check.sh` con snapshot; due ambiguità documentate. **Vercel è escluso proprio**:
vecchia idea abbandonata, non via di lancio e non da condividere su
GitHub. Cuore del progetto: comando `knossos`, notebook EN/IT e
libreria Python. Copia pubblica snella locale,
ML selezionato solo prove chiave e report aggiornati; archivio completo
separato, nessuna cancellazione decisa. Niente pubblicato senza
decisione di Vincenzo.

Le sezioni storiche seguenti restano come traccia delle decisioni,
ma numeri e piani superati vanno letti alla luce di questo stato.

## 1. Dove siamo

Il progetto è un prototipo di ricerca avanzato, verificato
internamente, non validato esternamente. Calcolo preciso e
riproducibile, dati incompleti per natura, nessuna ipotesi
linguistica inventata, nessuna decifrazione affermata.

**Chiuso e verificato:**
- Corpus: 1.712 tavolette da lineara.xyz, snapshot con hash,
  import 99,4%, frequenza attivata.
- Stato storico 2026-12-10: 17 algoritmi, 31 route + `/`, 146 id UI,
  12 sezioni, 352 controlli. Stato corrente: vedi intestazione 2026-12-13.
- Precisione onesta per componente (REPORT_PRECISIONE.md):
  totali ku-ro esatti 10/39 = 25,6% plain, 11/39 = 28,2% con
  contesto, dopo l'analisi errori; tetto realistico ~33% senza
  collazione GORILA.
- Chiarimento falsi positivi 2026-12-10
  (`ml/FALSE_POSITIVES_CLARIFICATION.md`): i candidati logogramma
  D6' (P held-out 26,8% ± 6,7, ~3 falsi allarmi su 4) sono stati
  rimossi da UI e API — un prototipo a bassa precisione non è una
  funzionalità del sito. D6-matrice non integrata; embedding
  tipo/glossa 100% = leakage, non citabile.
- Espansione di ricerca 15-18 (2026-12-10): rete siti-merci, formule
  ripetute oltre ku-ro, analisi delle lacune, confronto tra fonti per
  tavoletta da `alignment.json` (solo esiti, mai testi di terzi; liste
  divergenze troncate a 400 voci, SigLA: 68 mancanti). Livello (a) per
  i conteggi, (b) per ogni interpretazione; ML predittivo congelato,
  sign-type v4 unico ML nel sito.
- Potenziamenti 2026-12-11, provati offline prima di integrare:
  entrano solo espressioni simili anche danneggiate (21, candidati da
  verificare, controllo casuale 13 contro media 3,1) e vista prudente
  per siti piccoli dentro lo strumento 10 (solo segni, grezzo sempre
  accanto). Join contabili, Kneser-Ney come sostituto e comunità del
  grafo restano fuori, archiviati negativi. Regola invariata: nessun
  prototipo con falsi positivi diventa funzionalità.
- Confronto incrociato: kaphtor 92,0% sui segni noti, SigLA live
  decodificato (827 documenti, 99,53% identico alla decodifica
  kaphtor), Younger 31,9% sulle sillabe.
- ML: baseline n-gram bidirezionale resta il modello; Transformer
  non supportato come predittore (test top-1 12,3% contro 18,6%);
  sequenze di riga e di tavoletta testate-negative; capitolo sequenze
  di contesto chiuso con tre no documentati. **Quadro di valutazione
  (2026-12-10): la classificazione binaria GO / NO-GO è abbandonata**
  (`ml/EVALUATION_FRAMEWORK.md`): i risultati ML si valutano in tre
  livelli — corroborato, compatibile ma non provato, non supportato /
  inconcludente — confrontandoli con GORILA e con le fonti
  indipendenti, non solo con una soglia numerica.
- Licenze MIT / CC BY 4.0, CITATION.cff, menzione a Hogan,
  RESEARCH.md, prompt v0 pronto.

**Non ancora fatto:**
- Repo GitHub snella, Zenodo e PyPI: non ancora pubblicati.
- Vercel escluso proprio; HTML solo luogo di test.
- Revisione esterna e collazione GORILA (di Vincenzo).
- Domande di ricerca in RESEARCH.md non confermate da Vincenzo.

## 2. Obiettivo finale

Pubblicare Knossos Algorithm come software di ricerca locale per
Digital Humanities: comando, notebook e libreria Python; GitHub,
Zenodo e PyPI come canali seri. Calcoli riproducibili, fonti citate,
limiti dichiarati, nessuna decifrazione affermata.

## 3. Strategia in tre fasi

### Fase A — Chiudere la ricerca (fatta al 90%)
- Analisi errori: fatta, tetto ~33% dichiarato.
- Confronto incrociato: fatto, con live SigLA.
- ML: chiuso sulle sequenze di contesto; resta la baseline.
- Resta: revisione esterna di Vincenzo e collazione GORILA
  delle 4 non spiegate (HT11A, HT46A, ZA15B, HT102).
- Ancoraggio accademico fatto il 2026-12-10
  (`ACADEMIC_SOURCES.md`): GORILA, SigLA, Younger, Corazza 2021,
  DAMOS, Ferrara e Tamburini 2022 (tipi 0–III), Salgarella e
  Petrakis (eds.) 2026, Pierini 2025, Montecchi 2022, Luo et al.
  2019, Tamburini 2023, Corazza et al. 2022, Petrolito et al. 2015,
  Packard 1974 — tutti verificati aprendo le pagine o i metadati.
  La strategia descrittiva è coerente con la tassonomia di Ferrara
  e Tamburini (Tipo II/III): i risultati negativi ML sono ciò che
  la letteratura prevede, non fallimenti di metodo.
- Regola: nessun numero cambia senza prima/dopo verificato.

### Fase B — Lanciare (prossima)
1. Preparare il repo GitHub: README di lancio separato da
   README_FIX.md, verifica .gitignore (corpus.db escluso),
   checklist RESEARCH.md §8, licenze e citazione già pronte.
   Niente pubblicato finché Vincenzo non decide.
2. Preparare copia pubblica snella circa 62 file: ML selezionato,
   report aggiornati, Vercel escluso, rimandi corretti; riverificare
   controlli, pacchetto e notebook sulla copia.
3. Prove reali fuori dal locale: `knossos init` da rete, browser,
   CI Windows/macOS/Linux preparata in .github/workflows/check.yml (Windows/macOS non verificati finche non gira un runner reale), TestPyPI.
4. Lancio pubblico solo dopo verifiche e decisioni di Vincenzo su
   account, metadati, nome repository e versione.

### Fase C — Dopo il lancio
- Monitorare uso ed errori, senza cambiare i numeri senza
  verifica.
- Eventuali nuovi dati solo da fonti verificate e con hash,
  registrati come il confronto incrociato.
- ML solo se arriva un nuovo segnale: dati indipendenti
  o un test che supera il cancello della baseline. La valutazione
  resta a tre livelli (`ml/EVALUATION_FRAMEWORK.md`), mai binaria.
- Leve future dalla letteratura (proposte, non fatti —
  `ACADEMIC_SOURCES.md` §7): (1) ottimizzazione combinatoria dei
  totali ku-ro (Tamburini 2023), cancello: totali esatti oltre il
  tetto del 33% su split per tavoletta; (2) censimento legature
  A518/A587 (Pierini 2025) e logogrammi di spezie (Salgarella et
  al. 2025); (3) clustering sulle immagini / tracciati SigLA
  (Corazza et al. 2022), mai sulle sequenze di trascrizione;
  (4) verifica del perimetro del corpus contro Petrolito et al.
  2015 (1.427 vs 1.712 documenti: perimetro e criteri diversi, da
  documentare). Confronto Hogan 2026 vs algoritmo 15 **fatto**
  il 2026-12-10 (`HOGAN_NETWORK_COMPARISON.md`): le due reti non
  hanno gli stessi nodi (Hogan: entità–entità; noi: sito–merce),
  Hogan non pubblica aggregati (sito, glossa) né metriche
  numeriche, quindi nessuna modifica all'algoritmo 15; prima
  della pubblicazione va aggregato il suo `transactions.js` per
  (sito, glossa) sullo stesso corpus e con le stesse regole.
  Nessuna leva si integra senza prototipo offline e
  cancello esplicito.

## 4. Principi non negoziabili

1. Niente etichette inventate, niente decifrazione, niente LLM
   generativo come verità.
2. Baseline prima di ogni modello; valutazione in tre livelli, non
   binaria: corroborato, compatibile ma non provato, non supportato /
   inconcludente (`ml/EVALUATION_FRAMEWORK.md`). Nessun risultato ML
   si presenta come "giusto" o "sbagliato" nel merito linguistico:
   si presenta con numero, numerosità, intervallo, stabilità su più
   seed e confronto con GORILA e con le fonti indipendenti.
3. Split per tavoletta; percentuali con numerosità e intervalli.
4. Niente sostituzione silenziosa di fonti; divergenze
   registrate con entrambe le versioni.
5. Attribuzione: Hogan / lineara.xyz e GORILA sempre citati;
   corpus mai presentato come opera del progetto.
6. Revisione esterna di Vincenzo; Muse si occupa dei
   miglioramenti tecnici.
7. **Un prototipo con precisione bassa non è una funzionalità del
   sito** (2026-12-10, su indicazione di Vincenzo): non va presentato
   come rilevazione, identificazione o algoritmo di riconoscimento.
   Al massimo diagnostica sperimentale chiaramente separata, o
   rimozione da UI e API. I risultati negativi restano documentati
   nei report ML, non esposti come funzionalità.

## 5. Decisioni che servono da Vincenzo

- Approvare lista repo snella, account e metadati di pubblicazione.
- Confermare o riscrivere le domande di ricerca in RESEARCH.md.
- Data o condizione per il lancio pubblico.


## Distinzione 2026-12-12

Knossos Algorithm è software di ricerca locale avanzato, non un sito
statico non verificato. Cuore: comando, notebook e libreria Python,
analisi locale verificabile, tavolette interattive generate dal
programma, corpus con provenienza, confronti tra edizioni, ipotesi con
cancello e controllo casuale. Sito e interfaccia locale sono solo
supporto opzionale o vetrina leggera, non cuore del progetto né prova
di serietà. La prova telefono non è un blocco del lancio. Lancio:
GitHub, Zenodo, PyPI, comando e notebook.

<!-- /coderabbit-ai-generated:v1 -->
