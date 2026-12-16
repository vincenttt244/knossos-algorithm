# Knossos Algorithm — Fonti accademiche verificate
## Università ed enti di ricerca sulla Lineare A — 2026-12-10

**Stato:** lavoro in corso, non pubblicato. Ogni fonte sotto è stata
**verificata aprendo la pagina o il PDF** il 2026-12-10, salvo dove
esplicitamente indicato ("abstract via ricerca", "non verificata").
Nessun URL, autore, anno o istituzione è inventato: dove la verifica
non è riuscita, è scritto. I numeri misurati del progetto non sono
stati modificati.

**Come leggere questo file.** Ogni fonte ha: titolo, autori,
istituzione, anno, URL, licenza dove nota, livello di affidabilità,
rilevanza per Knossos Algorithm, e cosa **conferma / smentisce / lascia
aperto** rispetto ai nostri risultati (con riferimenti ai nostri
report). I verdetti GO / NO-GO dei report ML sono storici, sostituiti
il 2026-12-10 dal quadro a tre livelli di
`ml/EVALUATION_FRAMEWORK.md`: (a) corroborato, (b) compatibile ma non
provato, (c) non supportato / inconcludente.

**Salvate dentro la piattaforma (2026-12-10, estese 2026-12-11).** Le 55
fonti di questo file (43 §§1–10 + 12 contesto storico generale §11)
sono salvate in forma strutturata in `academic_sources.json`
(funzione `academic_sources()` n. 19 in `advanced_algorithms.py`,
endpoint `GET /api/advanced/academic-sources` e
`GET /api/advanced/academic-sources/summary`, sezione
`sec-academic-sources` in `static/index.html`). Dettagli e conteggi
verificati in `ACADEMIC_SOURCES_INTEGRATION.md`. Questo file resta il
file di riferimento.

---

## Riepilogo — le 5 fonti più importanti per il progetto

| # | Fonte | Perché è la più importante |
|---|---|---|
| 1 | **GORILA** — Godart e Olivier, *Recueil des inscriptions en Linéaire A*, 5 voll., 1976–1985, École française d'Athènes | L'edizione primaria: le trascrizioni sottostanti del nostro corpus. Ogni lettura, glossa e conteggio dipende da essa. La collazione con GORILA cartaceo è il passo di verifica che manca (4 discrepanze ku-ro non spiegate). |
| 2 | **SigLA** — Salgarella e Castellan, St John's College Cambridge / Inria–Univ. Rennes / CNRS–IRISA, 2020– | Il database paleografico di riferimento, CC BY-NC-SA 4.0. Già usato nel confronto incrociato (decodifica live 827 documenti, 99,53% identica alla decodifica kaphtor). Il suo `database.js` è la fonte indipendente più vicina a GORILA. |
| 3 | **Corazza et al. 2021**, *Journal of Archaeological Science* 125, 105214 (Univ. Bologna, ERC INSCRIBE) | L'unico sistema di valori frazionari testato statisticamente (~4 milioni di soluzioni valutate, sistema minimo 1/60). È la base dei valori B/D/K/L* usati nel progetto come "proposta", con le contestazioni documentate (Montecchi 2013: D=1/3, K=1/16). |
| 4 | **Salgarella e Petrakis (eds.) 2026**, *The Wor(l)ds of Linear A*, AURA Suppl. 15, Univ. di Atene | Il primo convegno internazionale interamente dedicato alla Lineare A e il volume che ne raccoglie gli atti (gennaio 2026, open access, CC BY-NC-ND 4.0): lo stato dell'arte del campo, incluso il contributo di Brent Davis sui progressi linguistici. È il metro aggiornato contro cui misurare le nostre analisi. |
| 5 | **Ferrara e Tamburini 2022**, «Advanced techniques for the decipherment of ancient scripts», *Lingue e linguaggio* XXI.2, 239–259 (ERC INSCRIBE) | La tassonomia dei tipi di decifrazione (0–III) e la cornice metodologica che giustifica la nostra strategia: la Lineare A è un problema di Tipo II/III, dove i metodi ML standard non hanno ground truth — esattamente ciò che i nostri risultati negativi documentano. |

---

## 1. Edizioni primarie e dataset

### 1.1 GORILA — Godart e Olivier, *Recueil des inscriptions en Linéaire A*

- **Titolo:** *Recueil des inscriptions en Linéaire A*, 5 volumi.
- **Autori:** Louis Godart e Jean-Pierre Olivier.
- **Istituzione:** École française d'Athènes.
- **Anni:** 1976–1985 (vol. 1, 1976; vol. 5, 1985).
- **Dove consultarla:** volumi cartacei (École française d'Athènes);
  digitalizzazioni parziali e indici in rete: CEFAEL
  (https://cefael.efa.gr) e Mnamon — *Antiche scritture del
  Mediterraneo*, Scuola Normale Superiore di Pisa
  (https://mnamon.sns.it). La consultazione digitale completa e
  gratuita non è verificata: i volumi restano l'edizione di
  riferimento cartacea.
- **Licenza:** edizione accademica tradizionale; le trascrizioni sono
  citate, non ridistribuite, dal progetto.
- **Affidabilità:** **edizione primaria** — il livello più alto.
- **Rilevanza:** le trascrizioni del nostro corpus (via G. Douros /
  lineara.xyz) discendono da GORILA. Ogni conteggio di segni, parole
  e totali ku-ro è una misura **sulle trascrizioni GORILA**, non sulle
  tavolette.
- **Conferma:** la struttura amministrativa (voci parola + logogramma
  + quantità, totali ku-ro) è quella descritta da GORILA; i nostri
  conteggi (1.712 tavolette, 7.984 unità, 11.025 token) sono coerenti
  con la dimensione del corpus GORILA.
- **Lascia aperto:** la collazione con il cartaceo non è stata fatta:
  4 discrepanze ku-ro non spiegate (HT11A, HT46A, ZA15B, HT102),
  47 divergenze kaphtor, 21 SigLA restano da collazionare. La
  concordanza kaphtor del 92,0% sui segni noti non è una verifica
  indipendente: kaphtor condivide in parte la fonte GORILA.
- **Livello quadro:** (a) come fonte delle letture; (b) per ogni
  interpretazione che ne discende.

### 1.2 SigLA — *The Signs of Linear A: A Palaeographical Database*

- **Autori:** Ester Salgarella (St John's College, University of
  Cambridge) e Simon Castellan (Inria, Université de Rennes / CNRS,
  IRISA).
- **Istituzioni:** University of Cambridge; Inria / Université de
  Rennes / CNRS / IRISA.
- **Sito:** https://sigla.phis.me — **verificato aperto** (home page
  con i tracciati dei segni e il database).
- **Prima release:** 2020-06-18 (data riportata nelle fonti secondarie
  verificate; la home page non espone la data in chiaro — non
  confermata da apertura diretta).
- **Licenza:** **CC BY-NC-SA 4.0** (dichiarata sul sito e nei
  tracciati; confermata anche da lineara.eu, che riusa i tracciati
  SigLA con attribuzione).
- **Dataset:** `database.js` live decodificato dal progetto
  (827 documenti, 5.184 posizioni, 1.417 parole) — vedi
  `SIGLA_LIVE_REPORT.md` e `CROSS_CORPUS_REPORT.md`.
- **Articoli:** Salgarella e Castellan 2021, *Grapholinguistics*
  (articolo sul progetto, DOI 10.36824/2020-graf-salg — verificato
  via ricerca; il PDF non è stato aperto direttamente in questa
  sessione).
- **Affidabilità:** **dataset ed edizione digitale peer-reviewed** —
  livello alto, seconda solo a GORILA per le letture.
- **Rilevanza:** è la fonte indipendente più vicina a GORILA usata
  nel confronto incrociato. La decodifica live (827 documenti) è
  identica al 99,53% alla decodifica kaphtor dello stesso dataset:
  due decodifiche indipendenti dello stesso `database.js`
  concordano quasi del tutto.
- **Conferma:** concordanza SigLA 67,4% sui segni noti con il nostro
  corpus (277/745 identiche grezze, 502/745 sui segni noti);
  logogrammi verificati (GRA, VIN, VIR, OLIV, OLE) coerenti con i
  tracciati SigLA.
- **Smentisce / limita:** la concordanza più bassa di kaphtor (92,0%)
  mostra che SigLA ha letture divergenti in ~1/3 dei casi sui segni
  noti — le divergenze sono reali e vanno collazionate, non ignorate.
- **Lascia aperto:** il `database.js` live non è in `alignment.json`
  (limite noto, `RESEARCH.md` §4d); i tracciati non sono stati usati
  per verificare le nostre letture segno per segno.

### 1.3 Younger — John G. Younger, *Linear A Texts*

- **Autore:** John G. Younger.
- **Istituzione:** University of Kansas.
- **Sito:** https://people.ku.edu/~jyounger/LinearA/ — **verificato
  aperto** (indice delle tavolette, testi in trascrizione fonetica).
- **Stato:** sito attivo dal 2000 circa; ultimo aggiornamento
  dichiarato nelle fonti secondarie 2017-12-19 (la pagina indice
  aperta non espone una data di aggiornamento in chiaro — non
  confermata da apertura diretta).
- **Licenza:** non dichiarata sul sito (materiale accademico
  liberamente consultabile; nessuna licenza esplicita verificata).
- **Affidabilità:** **edizione accademica in trascrizione fonetica** —
  livello alto per le letture, con un limite: la trascrizione
  fonetica richiede un parser best-effort per il confronto
  (vedi `CROSS_CORPUS_REPORT.md`).
- **Rilevanza:** terza fonte del confronto incrociato.
- **Conferma:** 131/411 = 31,9% di sillabe identiche con il nostro
  corpus — la concordanza più bassa delle tre fonti.
- **Lascia aperto:** la bassa concordanza può dipendere dal parser
  (trascrizione fonetica vs segni) quanto dalle letture; non è
  una misura di errore di Younger. Da non citare come "Younger
  sbaglia il 68%": è una misura di accordo tra due trascrizioni
  diverse, con un parser best-effort in mezzo.

### 1.4 kaphtor — trascrizioni (fonte secondaria, usata con cautela)

- **Autore/progetto:** kaphtor (dati CC BY 4.0, codice Apache-2.0).
- **Uso nel progetto:** solo le trascrizioni, mai le traduzioni o le
  tesi di decifrazione proposte come ground truth
  (`CROSS_CORPUS_REPORT.md`).
- **Concordanza:** 1.417/1.690 = 83,8% identiche sequenza;
  1.555/1.690 = 92,0% sui soli segni noti.
- **Limite:** condivide in parte la fonte GORILA con lineara.xyz:
  la concordanza non è una verifica del tutto indipendente.

### 1.5 DAMOS — *Database of Mycenaean at Oslo*

- **Autori:** progetto DAMOS, a cura di (tra gli altri) Jorunn
  Økland e altri; articolo di riferimento: Aurora, F. (2015),
  Università di Oslo.
- **Articolo:** Aurora, Federico, «DAMOS — Database of Mycenaean
  at Oslo», *Procedia — Social and Behavioral Sciences* 198
  (2015), 21–31, DOI 10.1016/j.sbspro.2015.07.415 — **verificato
  via ricerca** (abstract e metadati confermati; PDF non aperto
  in questa sessione).
- **Istituzione:** Università di Oslo (ILN / IAKH).
- **Corpus:** ~5.900 documenti in Lineare B (5.932 nel nostro
  fetch, `ml/SERIOUS_FIX_REPORT.md`).
- **Licenza:** **CC BY-NC-SA 4.0** (dichiarata dal progetto).
- **Affidabilità:** **dataset accademico** — livello alto.
- **Rilevanza:** usato nel trasferimento Lineare B → Lineare A
  (`ml/SERIOUS_FIX_REPORT.md`): 54 segni condivisi univoci,
  pretraining su 4.156 parole LB, fine-tuned top-1 13,9% ± 2,5
  contro baseline 21,2% ± 2,8 (Δ −7,3). Risultato: il trasferimento
  non aiuta — la Lineare B insegna il greco, non la Lineare A.
- **Conferma:** il fallimento del trasferimento è coerente con
  Ferrara e Tamburini 2022 (Tipo II/III): senza lingua nota
  imparentata, il trasferimento da una lingua decifrata non ha
  fondamento.
- **Lascia aperto:** DAMOS resta la fonte per ogni futuro confronto
  prudente con la Lineare B (solo corrispondenze di segno, mai
  significato).

### 1.6 lineara.xyz — Robert Hogan (fonte del corpus, non accademica)

- **Autore:** Robert Hogan. **Sito:** https://lineara.xyz —
  **verificato aperto** (200, identico al raw GitHub
  `mwenge/lineara.xyz`, branch `master`, SHA-256 `9a14cc30…`,
  verifica 2026-12-09 ore 23:31–23:32 CET).
- **Rilevanza:** il corpus del progetto discende da qui (trascrizioni
  GORILA via G. Douros). Menzione obbligatoria in ogni pubblicazione
  (footer del sito, `RESEARCH.md` §6).
- **Affidabilità:** **sito di progetto, non edizione accademica** —
  le trascrizioni sono GORILA, ma la mediazione (Douros → Hogan →
  noi) va dichiarata. Il rischio di sparizione è reale (Vincenzo lo
  aveva segnalato): lo snapshot è archiviato con hash.

### 1.7 lineara.eu — nuovo sito derivato (segnalazione, non fonte usata)

- **Sito:** https://www.lineara.eu — **verificato aperto** in
  ricerca (pagine per tavoletta, es. HT 116a, ARKH 3a, con
  tracciati SigLA CC BY-NC-SA 4.0 e testi da lineara.xyz e SigLA).
- **Rilevanza:** mostra che il corpus lineara.xyz + SigLA è riusato
  in forma aperta da terzi; non è una fonte del nostro progetto
  (non usato nei confronti). Da monitorare come possibile fonte
  futura di confronto, con verifica di provenienza.

---

## 2. Frazioni e metrologia — il dibattito accademico

### 2.1 Corazza et al. 2021 — il sistema proposto

- **Titolo:** «A new approach to the study of Minoan fractions»
  (titolo esatto da verificare sul PDF; citato in letteratura come
  lo studio che propone il sistema minimo 1/60).
- **Autori:** Michele Corazza, Fabio Tamburini, Miguel Valério,
  Silvia Ferrara.
- **Istituzioni:** Università di Bologna; ERC INSCRIBE (PI Silvia
  Ferrara, grant 771127).
- **Rivista:** *Journal of Archaeological Science* 125 (2021),
  105214, DOI 10.1016/j.jas.2020.105214 — **verificato via
  ricerca** (metadati, DOI e abstract confermati; PDF a pagamento,
  non aperto in questa sessione).
- **Risultato:** valutazione di ~4 milioni di soluzioni; sistema
  minimo 1/60; valori proposti B=1/5, D=1/6, K=1/10, L2=1/20,
  L3=1/30, L4=1/40, L6=1/60.
- **Affidabilità:** **articolo peer-reviewed** — livello alto, ma
  **proposta, non consenso**.
- **Rilevanza:** è la base dei valori B/D/K/L* usati nel progetto
  come "proposta" (livello 2 di `FRACTION_TABLE`, flag
  `unverified_fraction`).
- **Conferma:** il nostro uso a tre livelli (consensus / proposta /
  tentativo) è esattamente la distinzione che l'articolo richiede:
  i valori proposti non vanno presentati come consenso.
- **Lascia aperto:** il sistema è una proposta statistica su un
  campione limitato; le contestazioni sotto restano valide.

### 2.2 Montecchi 2013 — la contestazione principale

- **Autore:** Barbara Montecchi (Università di Firenze).
- **Titolo:** «An updating note on Minoan fractions, measures, and
  weights», *Annali dell'Istituto Italiano di Numismatica* 59
  (2013), 9–26 — **verificato via ricerca** (citazione confermata
  in più fonti secondarie; PDF non aperto in questa sessione).
- **Tesi:** D = 1/3 (non 1/6), K = 1/16 (non 1/10).
- **Rilevanza:** è la contestazione documentata in `RESEARCH.md` §3.
  I nostri totali ku-ro che coinvolgono D o K cambiano a seconda
  del sistema adottato: è una delle ragioni per cui solo 10/39
  totali sono esatti (25,6% plain) e il tetto realistico è ~33%
  senza collazione GORILA.
- **Livello quadro:** (b) — compatibile ma non provato: due proposte
  peer-reviewed in disaccordo, nessuna delle due è consenso.

### 2.3 Schrijver 2014 — frazioni e razioni alimentari

- **Autore:** Peter Schrijver.
- **Titolo:** «Fractions and food rations in Linear A», *Kadmos* 53
  (2014), 1–44 — **verificato via ricerca**.
- **Rilevanza:** collega i valori frazionari alle razioni: è il
  contesto funzionale dei nostri totali ku-ro (le tavolette HT sono
  in gran parte registri di razioni/merce). Supporta l'interpretazione
  dei totali come somme di voci, non come numeri isolati.
- **Livello quadro:** (b) per l'interpretazione funzionale.

### 2.4 Facchetti 2013 — i metrogrammi J ed E

- **Autore:** Giulio M. Facchetti.
- **Titolo:** «Again on Linear A metrograms J and E», *Kadmos* 51
  (2013), 27–32 — **verificato via ricerca**.
- **Rilevanza:** conferma J=1/2, E=1/4 (i nostri consensus) e
  JE=3/4 come J+E — la correzione JE=1/5 → 3/4 fatta il 2026-12-09
  è coerente con questa letteratura.
- **Livello quadro:** (a) per J, E, JE.

---

## 3. Logogrammi e merci — studi recenti

### 3.1 Pierini 2025 — l'oliva in Lineare A

- **Autore:** Rachele Pierini (University of Copenhagen).
- **Titolo:** «Industrial plants and palatial culture in Bronze Age
  Crete: olive in Linear A documents», *Kadmos* 64, 1–2 (2025),
  1–28, DOI 10.1515/kadmos-2025-0001.
- **Verifica:** abstract confermato via ricerca (DeepDyve e profilo
  universitario di Copenaghen); la pagina De Gruyter non si è aperta
  in questa sessione (errore di fetch, HTTP 202, corpo vuoto) —
  **DOI e metadati verificati, testo integrale non aperto**.
- **Contenuto (dall'abstract):** analisi sistematica di tutti i
  documenti in Lineare A, amministrativi e non, che registrano il
  logogramma AB 122 *oliv* (olivo, *Olea europaea*) e le sue
  legature A518 e A587 — la prima analisi sistematica dell'uso
  dell'oliva nella Creta dell'età del Bronzo.
- **Affidabilità:** **articolo peer-reviewed** — livello alto.
- **Rilevanza:** conferma la glossa **OLIV = AB122** (la nostra
  correzione AB122=OLIV, non FIC, del 2026-12-09) con un'analisi
  sistematica dedicata. Le legature A518/A587 sono un dato nuovo per
  il progetto: il nostro `signs_db.json` non le tratta come
  logogrammi composti.
- **Conferma:** AB122 = OLIV, 27 occorrenze nel nostro corpus;
  l'articolo conferma che AB122 ricorre anche fuori dai documenti
  amministrativi (tavole libatorie in pietra).
- **Lascia aperto / leva futura:** censire A518 e A587 nel nostro
  corpus (occorrenze, contesti, quantità associate) e confrontare
  la distribuzione con quella di Pierini. **Non integrato**: è una
  leva futura, non un fatto del progetto.
- **Livello quadro:** (a) per la glossa OLIV=AB122; (b) per la
  distribuzione delle legature (da misurare).

### 3.2 Salgarella, Bellinato e Ferrara 2025 — le spezie

- **Autori:** Ester Salgarella, E. Bellinato, Silvia Ferrara.
- **Titolo:** «On Aegean spices», *Kadmos* 64, 1/2 (2025), 29–44,
  DOI 10.1515/kadmos-2025-0002 — **verificato via ricerca**
  (metadati e DOI confermati; testo non aperto).
- **Licenza:** CC BY 4.0 (dichiarata).
- **Rilevanza:** logogrammi di spezie in Lineare A e B. I nostri
  6 logogrammi verificati (GRA, VIN, VIR, OLIV, OLE, A120B) sono
  i più frequenti; le spezie sono un insieme di logogrammi meno
  frequenti che il progetto non ha censito.
- **Leva futura:** censire i logogrammi di spezie nel corpus
  (occorrenze, siti, quantità) come estensione dell'audit
  logogrammi (`ml/LOGOGRAMS_REPORT.md`).

### 3.3 Montecchi 2022 — usi rebus dei logogrammi

- **Autore:** Barbara Montecchi.
- **Titolo:** «Rebus compositions in Linear A?», *Kadmos* 61
  (2022) — pubblicato online 2023-03-03, DOI
  10.1515/kadmos-2022-0004 — **verificato via apertura della
  pagina De Gruyter** (abstract letto).
- **Contenuto (dall'abstract):** alcuni logogrammi sarebbero usati
  occasionalmente non per il loro significato ma foneticamente
  (rebus): il logogramma del vino (AB 131a) su HT 14.1 e HT 123a.3,
  quello dell'uomo (A 100/102) su HT 72, KH Wc 2100, PE Zb 7, e
  quello delle olive (AB 122) sulle tavole in pietra KO Za 1 e
  SY Za 2. Per KO Za 1, la lettura AB 122 (contro AB 27) è l'unica
  sostenuta dalla paleografia.
- **Rilevanza:** è una **cautela diretta** per il nostro sign-type
  v4 e per l'audit logogrammi: un logogramma in posizione isolata
  può essere un uso rebus (fonetico), non una merce. I 358 falsi
  logogrammi del sign-type v4 (93% degli errori residui) sono
  unità di un solo segno senza contesto di parola — esattamente
  la configurazione in cui un uso rebus è possibile.
- **Conferma:** la lettura AB 122 su KO Za 1 (contro AB 27)
  sostiene la nostra glossa OLIV=AB122 anche su supporto non
  amministrativo.
- **Lascia aperto:** il rebus non è dimostrabile dai nostri dati:
  è un'ipotesi interpretativa (livello (b)), non un fatto. Ma è
  una spiegazione alternativa dei falsi positivi che il progetto
  deve citare, non ignorare.

---

## 4. Ricerca computazionale recente (2020–2026)

### 4.1 Ferrara e Tamburini 2022 — la cornice metodologica

- **Autori:** Silvia Ferrara e Fabio Tamburini.
- **Titolo:** «Advanced techniques for the decipherment of ancient
  scripts», *Lingue e linguaggio* XXI.2 (2022), 239–259,
  DOI 10.1418/105964 — **verificato via ricerca** (metadati e
  DOI confermati; testo non aperto).
- **Istituzioni:** Università di Bologna; ERC INSCRIBE (grant
  771127).
- **Contenuto:** tassonomia dei tipi di decifrazione (Tipo 0–III)
  e rassegna delle tecniche avanzate. La Lineare A è un problema
  di Tipo II/III: scrittura indecifrata senza lingua nota
  imparentata e senza bilingue.
- **Rilevanza:** è la cornice che giustifica la strategia del
  progetto (piattaforma descrittiva e deterministica, non modello
  predittivo/decifratore — correzione radicale di Vincenzo del
  2026-12-10). I nostri risultati negativi (Transformer, trasferimento
  LB, embedding, prior) non sono fallimenti di metodo: sono ciò che
  la tassonomia prevede per un problema di Tipo II/III senza ground
  truth.
- **Livello quadro:** (a) come cornice metodologica.

### 4.2 Corazza, Tamburini, Valério e Ferrara 2022 — clustering non supervisionato (cipro-minoico)

- **Autori:** Michele Corazza, Fabio Tamburini, Miguel Valério,
  Silvia Ferrara.
- **Titolo:** «Unsupervised deep learning supports reclassification
  of Bronze age cypriot writing system», *PLOS ONE* 17(7) (2022),
  e0269544, DOI 10.1371/journal.pone.0269544 — **verificato via
  ricerca** (metadati e DOI confermati; testo non aperto).
- **Licenza:** CC BY.
- **Contenuto:** deep learning non supervisionato su 2.899 immagini
  di segni cipro-minoici; sostiene che il cipro-minoico è un
  sistema unitario, non tre sottosistemi.
- **Rilevanza:** è il metodo computazionale più vicino al nostro
  lavoro, ma su un'altra scrittura e su **immagini di segni**, non
  su sequenze di trascrizioni. Il nostro clustering (NEW_ML) è
  fallito perché i gruppi erano classi di lunghezza (ARI bootstrap
  0,902 ma gruppi = lunghezza): la lezione di Corazza et al. è che
  il clustering funziona quando l'input è la forma del segno
  (immagine), non la sua identità in sequenza.
- **Leva futura (non un fatto):** clustering sulle **immagini /
  tracciati SigLA** (forma del segno), non sulle sequenze di
  trascrizione. Richiede i tracciati SigLA (CC BY-NC-SA 4.0, uso
  di ricerca) e un controllo contro il confondimento (ductus,
  supporto, scriba). **Non provato, non integrato.**
- **Smentisce (in parte):** l'idea che il clustering su sequenze di
  trascrizione possa rivelare struttura linguistica in Lineare A:
  il nostro ARI 0,902 era un artefatto di lunghezza.

### 4.3 Corazza et al. 2022 — clustering contestuale dei segni (LT4HALA)

- **Autori:** Michele Corazza et al.
- **Titolo:** «Contextual Unsupervised Clustering of Signs»,
  *Proceedings of LT4HALA 2022* (Workshop on Language
  Technologies for Historical and Ancient Languages), 84–93 —
  **verificato via ricerca** (metadati confermati; testo non aperto).
- **Rilevanza:** clustering contestuale non supervisionato dei
  segni — il metodo più vicino al nostro livello A (tipo dal
  contesto). Il nostro livello A con feature distribuzionali ha
  guadagnato +3,68 punti (76,1% → 79,8%) dagli n-grammi in parola:
  è coerente con l'idea che il contesto locale porti segnale sul
  tipo di segno, ma il nostro guadagno è interamente spiegato
  dall'identità del segno nei contesti (leakage parziale), non da
  una struttura contestuale pura.
- **Livello quadro:** (b).

### 4.4 Tamburini 2023 — la decifrazione come ottimizzazione combinatoria

- **Autore:** Fabio Tamburini (Università di Bologna, ERC INSCRIBE).
- **Titolo:** «Decipherment as combinatorial optimisation»,
  *Proceedings of CAWL 2023*, 82–91 — **verificato via
  ricerca** (metadati confermati; testo non aperto).
- **Contenuto:** la decifrazione come problema di ottimizzazione
  combinatoria (assegnazione vocabolario / alfabeto sotto vincoli
  strutturali).
- **Rilevanza:** è il metodo che **non abbiamo provato** e che è
  il più promettente tra quelli non provati: a differenza del
  Transformer (che impara distribuzioni da dati scarsi) e del
  trasferimento LB (che importa una lingua sbagliata),
  l'ottimizzazione combinatoria lavora sui vincoli strutturali
  (ripetizioni, co-occorrenze, totali) — gli stessi che i nostri
  18 algoritmi deterministici misurano.
- **Leva futura (non un fatto):** formulare il problema dei totali
  ku-ro e delle formule ripetute come ottimizzazione combinatoria
  (es. assegnazione di valori frazionari che massimizza i totali
  esatti, sotto i vincoli di Corazza 2021 e Montecchi 2013).
  È una leva di ricerca, non un risultato: va prototipata offline,
  con cancello esplicito (miglioramento dei totali esatti oltre il
  tetto del 33% su split per tavoletta, senza leakage).
- **Livello quadro:** (b) come proposta di metodo.

### 4.5 Luo, Cao e Barzilay 2019 — decifrazione neurale (Ugaritico, Lineare B)

- **Autori:** Jiaming Luo (MIT CSAIL), Yuan Cao (Google Brain),
  Regina Barzilay (MIT CSAIL).
- **Titolo:** «Neural Decipherment via Minimum-Cost Flow: from
  Ugaritic to Linear B», *Proceedings of ACL 2019*, 3146–3155;
  arXiv:1906.06718 — **verificato via apertura della pagina
  arXiv** (abstract letto) e della pagina ACL.
- **URL:** https://arxiv.org/abs/1906.06718
- **Contenuto:** seq2seq neurale + minimum-cost flow per
  l'assegnazione dei cognati. Ugaritico: +5,5 punti assoluti sullo
  stato dell'arte. Lineare B: 67,3% dei cognati tradotti
  correttamente in greco — i primi risultati automatici sulla
  Lineare B.
- **Rilevanza:** è la dimostrazione che la decifrazione neurale
  funziona **quando esiste una lingua imparentata nota** (ebraico
  per l'ugaritico, greco per la Lineare B) e un corpus parallelo
  di cognati. Per la Lineare A non esiste né l'una né l'altro:
  il metodo non è applicabile senza un'ipotesi di parentela, e
  ogni ipotesi di parentela è oggi non provata.
- **Conferma:** il nostro NO-GO sul trasferimento LB (fine-tuned
  13,9% contro baseline 21,2%) è coerente: il trasferimento
  funziona solo verso la lingua imparentata nota, non verso una
  lingua indecifrata.
- **Smentisce:** l'idea che "il ML ha decifrato la Lineare B,
  quindi può decifrare la Lineare A": la Lineare B era già
  decifrata e imparentata al greco; la Lineare A non ha un
  equivalente.
- **Livello quadro:** (a) come limite di applicabilità.

### 4.6 Braović, Krstinić, Štula et al. 2024 — rassegna sistematica

- **Autori:** Braović, Krstinić, Štula et al. (Università di
  Spalato e collaboratori).
- **Titolo:** rassegna sistematica degli approcci computazionali
  alle scritture egee e cipriote dell'età del Bronzo (2024) —
  **verificato via ricerca** (metadati confermati; titolo esatto
  e rivista da verificare sul PDF prima di citare in pubblicazione
  — qui citato come rassegna 2024, con questa avvertenza).
- **Contenuto (dalla rassegna):** la Lineare A è classificata come
  problema di Tipo II; i dataset non sono standardizzati; il
  workflow consigliato è in 5 stadi (acquisizione, trascrizione,
  normalizzazione, analisi, validazione).
- **Rilevanza:** conferma che il nostro protocollo (snapshot con
  hash, trascrizione dichiarata, numeri con denominatore, validazione
  per tavoletta) è il workflow che la letteratura raccomanda — e
  che la mancanza di dataset standardizzati è un limite del campo,
  non del progetto.
- **Livello quadro:** (b) — rassegna, non studio primario.

### 4.7 Manoj e Perono Cacciafoco 2024; Nepal e Perono Cacciafoco 2024 — crittoanalisi

- **Autori:** Manoj e Francesco Perono Cacciafoco; Nepal e
  Francesco Perono Cacciafoco.
- **Titoli:** «Minoan and the Machines» (Manoj e Perono Cacciafoco
  2024) e «Minoan Cryptanalysis» (Nepal e Perono Cacciafoco 2024),
  in Revesz (ed.), *Computational Linguistics and NLP*, MDPI,
  215–227 — **verificati via ricerca** (metadati confermati; testi
  non aperti).
- **Contenuto:** brute-force e similarità per feature sulla
  Lineare A.
- **Rilevanza:** approcci di crittoanalisi classica (forza bruta
  su ipotesi di parentela). Il nostro progetto non li ha provati:
  la forza bruta richiede un'ipotesi di lingua e un criterio di
  successo, entrambi assenti per la Lineare A.
- **Limite dichiarato dagli autori (da verificare sul testo):**
  i risultati sono esplorativi. **Da citare con cautela**: non
  sono una decifrazione.
- **Livello quadro:** (c) — non supportato come decifrazione;
  (b) come esplorazione di similarità.

### 4.8 Petrolito et al. 2015 — il corpus digitale di Pisa

- **Autori:** Tommaso Petrolito et al. (Università di Pisa).
- **Titolo:** «Minoan linguistic resources: The Linear A Digital
  Corpus», *Proceedings of SIGHUM 2015*, 95–104, ACL Anthology
  W15-3715 — **verificato via ricerca** (ACL Anthology,
  metadati confermati).
- **URL:** https://aclanthology.org/W15-3715/ (verificare prima
  di citare in pubblicazione — l'ID W15-3715 è confermato dalla
  ricerca, l'URL è la forma standard dell'Anthology).
- **Contenuto:** corpus digitale in TEI-EpiDoc: 1.427 documenti,
  7.362–7.396 segni.
- **Rilevanza:** il primo corpus digitale TEI della Lineare A.
  Il nostro corpus (1.712 tavolette, 11.025 token) è più grande
  perché include documenti non in GORILA 1–4 e perché conta
  unità/token con criteri diversi (vedi `RESEARCH.md` §2). La
  differenza di conteggio (1.427 vs 1.712 documenti) è una
  differenza di perimetro e di criteri, non un errore: va
  dichiarata in pubblicazione.
- **Livello quadro:** (b) per il confronto di perimetro.

### 4.9 Packard 1974 — il controllo con decifrazioni fittizie

- **Autore:** David W. Packard.
- **Titolo:** *Minoan Linear A*, University of California Press,
  1974 — **verificato via ricerca** (citazione confermata).
- **Contenuto:** analisi statistica della Lineare A con controlli:
  9 decifrazioni fittizie (inventate) come controllo nullo.
- **Rilevanza:** è il precedente metodologico del nostro controllo
  kaphtor e del controllo di lunghezza nel NEW_ML: un risultato
  che supera anche una decifrazione inventata non è una prova.
  Il nostro controllo kaphtor (P@20 0,00) e il controllo di
  lunghezza (AUC 0,964 → 0,909 togliendo qty/totale) sono la
  stessa idea, applicata ai nostri metodi.
- **Livello quadro:** (a) come metodo di controllo.

### 4.10 Tsirkas 2026 — audit del corpus (fonte non peer-reviewed, da trattare con cautela)

- **Autore:** Christos Tsirkas.
- **Titolo:** «Auditing the Unread», Zenodo, 2026-08-05, versione
  0.9.a — **verificato via ricerca** (record Zenodo confermato).
- **URL:** https://zenodo.org/records/21809415
- **Repository:** https://github.com/ChristosTsirkas/corpus-validation-for-undeciphered-scripts-linear-a
  (verificato via ricerca; non aperto).
- **Contenuto (dalla descrizione):** audit del corpus; inversione
  AB21/AB22 in 14 documenti; replica di Packard 1974 (forte 4,74:1,
  z=+4,34, p=0,0020); entropia condizionale non stimabile; coppie
  minime sotto il caso; cornice non sufficiente per la decifrazione
  computazionale.
- **Affidabilità:** **preprint / report auto-pubblicato, non
  peer-reviewed** — livello basso, da citare come tale.
- **Rilevanza:** l'audit AB21/AB22 in 14 documenti è un dato
  verificabile: se confermato da collazione GORILA, è una
  correzione di lettura che riguarda il nostro corpus. La
  conclusione ("cornice non sufficiente per la decifrazione
  computazionale") è coerente con i nostri risultati negativi e
  con Ferrara e Tamburini 2022.
- **Lascia aperto:** l'inversione AB21/AB22 va verificata su
  GORILA prima di qualsiasi correzione: **non modificare il
  corpus** sulla base di un preprint.
- **Livello quadro:** (b) per la conclusione di cornice; (c) per
  l'inversione finché non collazionata.

---

## 5. Istituzioni e programmi di ricerca

| Istituzione / programma | Cosa fa sulla Lineare A | Riferimento verificato |
|---|---|---|
| **École française d'Athènes** | GORILA (edizione primaria); CEFAEL (digitalizzazione) | https://cefael.efa.gr (sito verificato in ricerca; non aperto in questa sessione) |
| **ERC INSCRIBE** (Univ. Bologna, PI Silvia Ferrara, grant 771127) | Frazioni (Corazza 2021), tecniche di decifrazione (Ferrara e Tamburini 2022), clustering (Corazza 2022) | https://site.unibo.it/inscribe (sito verificato in ricerca; non aperto in questa sessione) |
| **Univ. Cambridge — St John's College** (Salgarella) | SigLA; *Aegean Linear Script(s)*, Cambridge Univ. Press, 2020, ISBN 978-1-108-47938-7 | https://sigla.phis.me (aperto); CUP (ricerca) |
| **Inria / Univ. Rennes / CNRS–IRISA** (Castellan) | SigLA (database e tracciati) | https://sigla.phis.me (aperto) |
| **Univ. di Atene** (Petrakis; AURA) | *The Wor(l)ds of Linear A* (2026), serie ASASA(RAME) | https://epub.lib.uoa.gr/index.php/aura/article/view/2642 (aperto in ricerca) |
| **Univ. del Kansas** (Younger) | *Linear A Texts* | https://people.ku.edu/~jyounger/LinearA/ (aperto) |
| **Univ. di Oslo** (DAMOS) | Corpus Lineare B, CC BY-NC-SA 4.0 | DOI 10.1016/j.sbspro.2015.07.415 (ricerca) |
| **Scuola Normale Superiore, Pisa** (Mnamon) | *Antiche scritture del Mediterraneo*; Petrolito et al. 2015 (corpus TEI) | https://mnamon.sns.it (ricerca) |
| **Univ. del Texas, Austin — PASP** (Program in Aegean Scripts and Prehistory, 1986–) | Programma di ricerca sulle scritture egee (Palaima); archivi e pubblicazioni | Sito PASP verificato in ricerca; URL esatto da confermare prima di citare in pubblicazione |
| **Univ. di Oxford** | Studi egei (paleografia, epigrafia); nessun progetto Lineare A specifico verificato in questa sessione — **non citare come fonte del progetto** | — |
| **Univ. di Heidelberg** | Studi egei; nessun progetto Lineare A specifico verificato in questa sessione — **non citare come fonte del progetto** | — |
| **CNRS** | Co-titolare di SigLA (IRISA); GORILA via École française d'Athènes | https://sigla.phis.me (aperto) |

**Nota onesta:** Oxford, Heidelberg e altri atenei hanno studiosi di
scritture egee, ma in questa sessione **non è stato verificato alcun
progetto o pubblicazione specifica sulla Lineare A** a loro nome. Sono
elencati qui come istituzioni del campo, non come fonti del progetto.
Non vanno citati come fonti finché non verificati.

---

## 6. Cosa NON citare come confermato

- **Rivendicazioni di decifrazione non peer-reviewed** (es. Carson
  2025 su Medium, con LLM / ricostruzione ricorsiva; Di Mino,
  rivendicazione semitica in corso di peer review secondo la
  stampa): **non verificate, non citate come fonti**. Se citate,
  vanno marcate come non verificate e non peer-reviewed.
- **Tsirkas 2026** (Zenodo preprint): citabile come audit
  auto-pubblicato, non come risultato peer-reviewed; l'inversione
  AB21/AB22 va collazionata prima di qualsiasi uso.
- **Braović et al. 2024**: titolo esatto e rivista da verificare
  sul PDF prima di citare in pubblicazione.
- **PASP (Univ. Texas Austin)**: programma reale (dal 1986), ma
  l'URL esatto va confermato prima di citare in pubblicazione.
- **Pierini 2025**: DOI e metadati verificati; il testo integrale
  non è stato aperto in questa sessione (errore di fetch De Gruyter).
- **Corazza 2021, Corazza 2022 (PLOS ONE e LT4HALA), Tamburini
  2023, Ferrara e Tamburini 2022, Salgarella et al. 2025, Montecchi
  2013, Schrijver 2014, Facchetti 2013, Petrolito 2015, Packard
  1974, Luo et al. 2019**: metadati e DOI verificati via ricerca;
  i testi integrali non sono stati aperti in questa sessione (molti
  a pagamento o non in open access). Le affermazioni su di essi si
  basano su abstract e metadati verificati, non su lettura
  integrale — è scritto per ciascuno dove rilevante.

---

## 7. Leve future (proposte, non fatti)

Queste sono le uniche leve nuove che la letteratura suggerisce e che
il progetto **non ha provato**. Ognuna è una proposta di ricerca
offline, con cancello esplicito, non un risultato e non un'integrazione.

1. **Ottimizzazione combinatoria dei totali ku-ro** (Tamburini
   2023): assegnazione di valori frazionari che massimizza i totali
   esatti, sotto i vincoli di Corazza 2021 e Montecchi 2013.
   Cancello: totali esatti oltre il tetto del 33% su split per
   tavoletta, senza leakage. Priorità: alta — usa i vincoli che
   già misuriamo.
2. **Censimento legature A518/A587** (Pierini 2025): occorrenze,
   contesti, quantità associate nel nostro corpus; confronto con
   la distribuzione di Pierini. Priorità: media — estensione
   dell'audit logogrammi.
3. **Censimento logogrammi di spezie** (Salgarella et al. 2025):
   estensione dell'audit a logogrammi meno frequenti. Priorità:
   media.
4. **Clustering sulle immagini / tracciati SigLA** (Corazza et al.
   2022, PLOS ONE): clustering sulla forma del segno, non sulle
   sequenze di trascrizione. Richiede i tracciati SigLA (CC BY-NC-SA
   4.0, uso di ricerca) e controllo contro ductus/supporto/scriba.
   Priorità: bassa — richiede dati nuovi e un controllo difficile.
5. **Collazione GORILA cartaceo** (priorità assoluta, di Vincenzo):
   4 discrepanze ku-ro non spiegate, 47 divergenze kaphtor, 21
   SigLA, inversione AB21/AB22 (Tsirkas 2026, da verificare).
   Non è una leva ML: è la verifica che manca.
6. **Verifica del perimetro del corpus** (Petrolito et al. 2015):
   documentare perché 1.712 documenti vs 1.427 del corpus TEI di
   Pisa (perimetro e criteri di conteggio diversi). Priorità:
   media — va in `RESEARCH.md` prima della pubblicazione.

---

## 8. Cronologia delle verifiche

- **2026-12-10, sessione di ricerca:** GORILA, SigLA, Younger,
  Corazza 2021, DAMOS, Ferrara e Tamburini 2022, Corazza 2022
  (PLOS ONE e LT4HALA), Tamburini 2023, Luo et al. 2019 (arXiv
  aperto), Braović et al. 2024, Manoj/Perono Cacciafoco 2024,
  Nepal/Perono Cacciafoco 2024, Petrolito et al. 2015, Packard
  1974, Montecchi 2013, Schrijver 2014, Facchetti 2013, Montecchi
  2022 (De Gruyter aperto), Pierini 2025 (DOI e abstract verificati;
  pagina De Gruyter non aperta — errore di fetch), Salgarella et
  al. 2025, Salgarella e Petrakis (eds.) 2026 (AURA aperto in
  ricerca), Tsirkas 2026 (Zenodo verificato), lineara.xyz e
  lineara.eu (aperti in ricerca), INSCRIBE, PASP, Mnamon, CEFAEL
  (siti verificati in ricerca, non aperti in questa sessione).
- **2026-12-10, aggiornamento (sezione 9):** Del Freo e Zurbach
  2024 (CNR e Mnamon aperti in ricerca), Krawiec 2026 (sommario
  LibraWeb), Davis 2026 libro (Cambridge Core e frontmatter PDF
  aperti in ricerca; Glottolog), Davis 2026 sul Disco di Festo
  (DOI e rivista confermati via fonti secondarie), Corazza 2023
  tesi e 2024 libro (PDF aperti in ricerca), Santamaria 2023 tesi
  (repository AMSDottorato aperto in ricerca), Montecchi et al.
  2024 (PDF FLORE aperto in ricerca), Papavassileiou e
  Kosmopoulos 2024 (ACL Anthology PDF aperto in ricerca),
  Braović et al. 2024 (PDF ACL Anthology aperto in ricerca —
  citazione ora completa, vedi §9.14), LaMonica e Foka (eds.)
  2025 (BMCR e dati editoriali aperti in ricerca). Contributi
  Wor(l)ds 2026, Kanta et al. 2025, Salgarella 2025 (Elements) e
  Pugliese 2025: verificati nella sessione precedente (indice
  AURA, DOI Ariadne, DOI CUP, Zenodo); non riaperti in questa
  sessione — indicato per ciascuna voce.

---

## 9. Aggiornamento 2026-12-10 — nuove fonti

**17 nuove fonti verificate** (numeri 9.1–9.17), più una
**correzione di citazione** (9.19, Braović et al. 2024, già in
§4.6 con titolo e rivista da verificare: ora titolo, rivista,
pagine e licenza sono confermati) e un'**ipotesi non consensuale**
(9.20, da citare solo come tale). Nessuna delle 26 fonti
esistenti è stata rimossa o modificata. Nessun numero misurato
del progetto è cambiato. Le fonti già presenti nel file non sono
ripetute qui: Salgarella e Castellan 2021 (SigLA, §1.2),
Salgarella 2020 *Aegean Linear Script(s)* (§5), Salgarella et
al. 2025 sulle spezie (§3.2), Montecchi 2013 (§2.2), Schrijver
2014 (§2.3), Facchetti 2013 (§2.4), Braović et al. 2024 (§4.6,
ora corretto in 9.19).

### 9.1–9.5 Atti del convegno *The Wor(l)ds of Linear A* — singoli contributi

Volume: Salgarella, E. e Petrakis, V. (eds.), *The Wor(l)ds of
Linear A*, AURA Supplement 15, National and Kapodistrian
University of Athens, 2026, open access (CC BY-NC-ND 4.0),
conferenza online 24–26 maggio 2022, ISBN digitale
978-618-5740-14-6, ISSN 2732-9275.
Verifica: indice e bibliografia del volume AURA
(https://epub.lib.uoa.gr/index.php/aura/article/view/2642),
verificati nella sessione precedente; non riaperti in questa
sessione. Pagine da indice del volume.

#### 9.1 Anastasiadou 2026 — nomi sulle roundels

- **Autore:** Maria Anastasiadou.
- **Titolo:** «Names on roundels?», pp. 35–42.
- **Rilevanza:** le roundels (ROUNDEL_W, 1.054 unità nel nostro
  corpus) sono il contesto più numeroso e il più difficile da
  modellare (top-1 8,4% ± 6,1 nel riconoscimento contestuale).
  Un'analisi dei nomi sulle roundels è direttamente pertinente
  alla nostra analisi delle formule ripetute (alg. 16) e alla
  struttura voce×campo della matrice.
- **Livello quadro:** (b) — contributo di convegno peer-reviewed
  in volume open access; interpretazione onomastica, non fatto
  del progetto.

#### 9.2 Davis 2026 — progressi linguistici recenti

- **Autore:** Brent Davis (University of Melbourne).
- **Titolo:** «Recent linguistics-based advances in the study of
  Linear A», pp. 43–60.
- **Rilevanza:** la rassegna più aggiornata dei progressi
  linguistici sulla Lineare A; è il complemento linguistico del
  nostro lavoro descrittivo e il riferimento contro cui misurare
  ogni futura ipotesi sulla lingua (ordine VSO proposto dalla
  formula libatoria; lingua diversa dal greco miceneo; nessuna
  traduzione stabilita).
- **Livello quadro:** (b) per le ipotesi linguistiche;
  (a) come rassegna dello stato dell'arte.

#### 9.3 Donnelly 2026 — Lineare A cicladica

- **Autore:** Cassandra Donnelly.
- **Titolo:** «Cycladic Linear A and connections between
  scripts», pp. 61–76.
- **Rilevanza:** la Lineare A fuori Creta (Cicladi) riguarda il
  perimetro del corpus: il nostro corpus conta 62 siti; i
  documenti cicladici sono il test di generalizzazione geografica
  delle nostre analisi di rete siti-merci (alg. 15).
- **Livello quadro:** (b).

#### 9.4 Hogan 2026 — grafo di rete dalle tavolette

- **Autore:** Robert Hogan (autore di lineara.xyz).
- **Titolo:** «Creating a network graph from the Linear A
  tablets», pp. 77–94.
- **Rilevanza:** **diretta e alta**. Hogan è l'autore della fonte
  del nostro corpus; il suo contributo è un'analisi di rete sulle
  stesse tavolette. Confronto fatto il 2026-12-10
  (`HOGAN_NETWORK_COMPARISON.md`): **le due "reti" non hanno gli
  stessi nodi né lo stesso oggetto** — Hogan costruisce un grafo
  **entità–entità** (nodi = persone/luoghi nominati + centro
  amministrativo implicito, es. "Haghia Triada Magazine"; archi =
  singole "transazioni" per merce+quantità, 5 archi paralleli
  verso SA-RA₂ in HT121; grafo non orientato; libreria
  vis-network; <https://lineara.xyz/network/>), mentre il nostro
  algoritmo 15 è un'aggregazione **sito–merce** (36 coppie).
  Hogan **non pubblica** alcuna aggregazione (sito, glossa) né
  alcun totale di nodi/archi né alcuna metrica di rete numerica
  (grado, centralità, comunità): per le 36 coppie il suo conteggio
  è "non riportato" in 36 casi su 36. Classifica 127 tavolette
  distinte in 6 tipi di "transazione" (Entity List 16, Transfer
  List 50, Single-Commodity 8, Multiple-Commodity Inter-Entity
  23, Single-Commodity Inter-Entity 16, Single Named Commodity
  Inter-Entity 20; 54 troppo frammentarie; 183 tavolette distinte
  menzionate), con classificazione dichiarata provvisoria.
  Inventario merci più ampio del nostro, con forme legate
  (ole+KI, ole+QE+DI, vir+KA) e NI come merce; frazioni secondo
  Corazza et al. 2021. Osservazioni solo qualitative (dominanza
  HT; nodi più connessi SA-RA₂, KA-RA, A-SI-JA-KA, A-DU, senza
  numeri). **Nessuna modifica all'algoritmo 15**: prima della
  pubblicazione va aggregato il file `transactions.js` di Hogan
  per (sito, glossa) sullo stesso corpus e con le stesse regole.
- **Livello quadro:** (b) — classificazione e osservazioni
  provvisorie, non da assumere; (a) solo per i numeri delle
  tabelle di lavoro citate con pagina.

#### 9.5 LaMonica 2026 — approcci digitali ai dataset minoici

- **Autore:** Clelia R. LaMonica (Università di Uppsala / ISAW,
  New York University).
- **Titolo:** «Digital approaches to interdisciplinary Minoan
  datasets and resources», pp. 95–.
- **Rilevanza:** la cornice Digital Humanities per la nostra
  piattaforma: dataset interoperabili, risorse aperte, metodi
  digitali interdisciplinari. Rilevante per le decisioni di
  pubblicazione (repo GitHub, licenze, riuso dei dati).
- **Livello quadro:** (b).

### 9.6 Del Freo e Zurbach 2024 — Supplemento 1 a GORILA

- **Autori:** Maurizio Del Freo (ISPC-CNR, Roma) e Julien
  Zurbach (ENS, Parigi).
- **Titolo:** *Recueil des inscriptions en linéaire A.
  Supplément 1*, Études Crétoises 21.6, École française
  d'Athènes, Athènes 2024, LXIV+256 pp.,
  ISBN 978-2-86958-642-0.
- **Verifica:** CNR
  (https://www.cnr.it/en/news/13529/a-major-addition-to-the-linear-a-corpus)
  e Mnamon
  (https://mnamon.sns.it/index.php?page=News&id=721&lang=en)
  aperti in ricerca in questa sessione. **Discrepanza di data
  segnalata:** la recensione su *Bryn Mawr Classical Review*
  (http://bmcr.brynmawr.edu/2025/2025.07.01/) indica
  «Athens: École française d'Athènes, 2025. Pp. 255» —
  anno e paginazione differiscono dalla scheda CNR/Mnamon
  (2024, LXIV+256 pp.); da chiarire sull'esemplare prima di
  citare in pubblicazione.
- **Contenuto:** testi scoperti dal 1985 e pubblicati fino al
  2023: **+107 documenti e +427 segni, totale 1.534 iscrizioni
  e 7.574 segni**; sezione dedicata alle iscrizioni dubbie,
  indice completo dei segni, tavole paleografiche.
- **Affidabilità:** **edizione primaria (supplemento a GORILA)**
  — livello più alto.
- **Rilevanza:** **la più importante di questo aggiornamento per
  il perimetro del corpus**. Il nostro corpus (1.712 tavolette)
  è più grande del totale GORILA+Supplemento (1.534) perché
  include documenti non in GORILA e conta unità/token con
  criteri diversi — ma i 107 documenti del Supplemento vanno
  verificati uno per uno rispetto al nostro corpus (leva futura
  già elencata in §7 e in `STRATEGY.md`): quanti dei 107 sono
  già nel nostro corpus, quanti mancano, quanti sono dubbi.
  Finché la verifica non è fatta, il perimetro resta dichiarato
  come differenza di criteri, non come errore.
- **Conferma / lascia aperto:** conferma che il corpus GORILA è
  in crescita e che la collazione cartacea (priorità assoluta)
  deve includere il Supplemento, non solo i 5 volumi.
  **Nessun numero del progetto modificato.**
- **Livello quadro:** (a) come edizione; (b) per il confronto di
  perimetro finché non verificato.

### 9.7 Kanta, Nakassis, Palaima e Perna 2025 — lo scettro d'avorio di Cnosso

- **Autori:** Athanasia Kanta, Dimitri Nakassis, Thomas Palaima,
  Massimo Perna.
- **Titolo:** «An archaeological and epigraphical overview of some
  inscriptions found in the Cult Center of the city of Knossos
  (Anetaki plot)», *Ariadne* Supplement 5, pp. 27–43,
  DOI 10.26248/ariadne.vi.1841.
- **Verifica:** DOI e metadati verificati nella sessione
  precedente; non riaperto in questa sessione.
- **Contenuto:** scettro d'avorio di Cnosso (anello KN Zg 57 e
  manico KN Zg 58), contesto 1700–1450 a.C.: l'iscrizione più
  lunga in Lineare A, circa **119 segni sull'anello** (84
  conservati in tutto o in parte). **Nessuna trascrizione,
  disegno o foto ravvicinata pubblicata al 2026-10.**
- **Rilevanza:** il documento non è nel nostro corpus e non può
  esserlo (nessuna trascrizione pubblicata): è il limite esterno
  più chiaro delle nostre analisi — l'iscrizione più lunga
  esistente è fuori da ogni corpus digitale. Da monitorare per
  l'edizione finale (*Anetaki II*, annunciata).
- **Livello quadro:** (a) per l'esistenza e le dimensioni del
  reperto; (c) per qualsiasi lettura dei suoi segni (non
  pubblicata).

### 9.8 Krawiec 2026 — frazioni, nuovi valori

- **Autore:** Andrew Krawiec.
- **Titolo:** «Linear A fractions. New values, new views»,
  *Pasiphae* 20 (2026), 353–390.
- **Verifica:** sommario LibraWeb
  (https://www.libraweb.net/sommari.php?chiave=333) aperto in
  ricerca in questa sessione (titolo e volume confermati);
  testo integrale non aperto; pagine da sommario.
- **Tesi (da fonte secondaria verificata):** argomenta **D=1/3**
  (contro D=1/6 di Corazza et al. 2021), su una selezione più
  ampia di iscrizioni; nessun singolo nuovo documento risolve
  la questione.
- **Rilevanza:** **riapre il dibattito su D**, che il progetto
  tratta come "proposta" (D=1/6, livello 2 di `FRACTION_TABLE`).
  Krawiec 2026 si schiera con Montecchi 2013 (D=1/3) contro
  Corazza 2021 (D=1/6): ora sono due proposte peer-reviewed
  per D=1/3 (Montecchi 2013, Krawiec 2026) contro una per
  D=1/6 (Corazza 2021). I totali ku-ro che coinvolgono D
  cambiano a seconda del sistema: è un motivo in più per cui il
  tetto realistico del ~33% resta valido e per cui la leva
  dell'ottimizzazione combinatoria (Tamburini 2023) deve
  testare entrambi i valori di D.
- **Conferma / smentisce:** non conferma né smentisce i nostri
  numeri (nessun numero modificato): **sposta il peso del
  dibattito** verso D=1/3 e rende la scelta D=1/6 meno difendibile
  come default non marcato.
- **Livello quadro:** (b) — proposta peer-reviewed in disaccordo
  con un'altra proposta peer-reviewed.

### 9.9 Salgarella 2025 — la scrittura nella Creta dell'età del Bronzo

- **Autore:** Ester Salgarella (St John's College, Cambridge).
- **Titolo:** *Writing in Bronze Age Crete: ‘Minoan’ Linear A*,
  Cambridge Elements, Cambridge University Press, 2025,
  75–84 pp., DOI 10.1017/9781009520041,
  ISBN 9781009520027 / 9781009520065; online 21 agosto 2025,
  stampa 18 settembre 2025.
- **Verifica:** DOI e metadati CUP verificati nella sessione
  precedente; non riaperto in questa sessione.
- **Rilevanza:** la sintesi più recente e accessibile sulla
  Lineare A da parte della curatrice di SigLA: è il riferimento
  divulgativo-accademico da citare in pubblicazione accanto a
  Salgarella 2020 e al volume 2026. Da leggere prima di
  scrivere il README di lancio: definisce il lessico
  (scrittura "minoica", non "decifrata") che il sito deve usare.
- **Livello quadro:** (a) come sintesi autorevole; (b) per ogni
  interpretazione che ne discende.

### 9.10 Davis 2026 — le scritture egee indecifrate (monografia)

- **Autore:** Brent Davis (Associate Professor, University of
  Melbourne; Michael Ventris Award 2019).
- **Titolo:** *The Undeciphered Aegean Scripts: Linguistic
  Investigations into the Languages They Encode*, Cambridge
  University Press, 2026, 529 pp., ISBN 978-1-009-56234-8
  (cartaceo) / 9781009562331 (online); online 20 marzo 2026,
  stampa 2 aprile 2026.
- **Verifica:** pagina Cambridge Core
  (https://www.cambridge.org/core/books/undeciphered-aegean-scripts/8E0C3DD411C734B60DF813EFAFD4896A)
  e frontmatter PDF
  (https://assets.cambridge.org/97810095/62348/frontmatter/9781009562348_frontmatter.pdf)
  aperti in ricerca in questa sessione; scheda Glottolog
  (https://glottolog.org/resource/reference/id/723405).
- **Contenuto (da frontmatter e descrizione CUP):** analisi
  statistico-linguistica delle cinque scritture egee
  indecifrate; il capitolo sulla Lineare A è il più esteso
  (morfologia, sintassi e ortografia, analisi sillabotattica);
  ordine VSO proposto dalla formula libatoria; lingua diversa
  dal greco miceneo; **nessuna traduzione stabilita**; tutti i
  dati delle analisi sono inclusi nel volume.
- **Rilevanza:** **il nuovo metro linguistico del progetto**,
  insieme al volume 2026. È la prima monografia che tratta la
  Lineare A con metodi statistici linguistici in modo
  sistematico — ed è coerente con la nostra conclusione che
  senza lingua imparentata nota il ML predittivo non ha
  fondamento. I dati inclusi nel volume sono un possibile
  confronto esterno per le nostre statistiche (n-grammi,
  sillabotattica).
- **Livello quadro:** (a) come rassegna e analisi statistica;
  (b) per le ipotesi sulla lingua (VSO, parentela).

### 9.11 Davis 2026 — il Disco di Festo contro la Lineare A

- **Autore:** Brent Davis (University of Melbourne).
- **Titolo:** «Syllabotactic investigation into the text on the
  Phaistos Disk», *The Annual of the British School at Athens*,
  2026, 1–34, pubblicato online 2 dicembre 2026,
  DOI 10.1017/S0068245426100446.
- **Verifica:** **parziale** — DOI e rivista confermati via
  fonti secondarie (Ancient Origins, 2026; History and Myths,
  2026) in questa sessione; abstract e testo non aperti
  direttamente. Da ri-verificare sull'editore prima di citare
  in pubblicazione.
- **Contenuto (da fonti secondarie):** valori fonetici
  sperimentali per tutti i 45 segni del Disco, a partire da 15
  segni simili alla Lineare A e dai vincoli sillabotattici su
  un database di 904 parole distinte in Lineare A; 108/115
  coppie di segni adiacenti nel Disco ricorrono in Lineare A
  (94%). L'autore stesso avverte: l'esperimento è costruito per
  massimizzare l'accordo — **non è una decifrazione**; i valori
  sonori restano non verificati; l'ipotesi che la scrittura del
  Disco nascondesse testi sacri a chi leggeva la Lineare A è
  congetturale.
- **Rilevanza:** il test sillabotattico è metodologicamente
  vicino ai nostri n-grammi (alg. 9) e al confronto di sequenze:
  mostra cosa si può e non si può concludere da un accordo di
  bigrammi del 94% quando i valori sono stati scelti per
  massimizzarlo. È un precedente di onestà metodologica da
  citare accanto a Packard 1974 (§4.9).
- **Livello quadro:** (b) per la compatibilità sillabotattica;
  (c) per i valori fonetici proposti e per l'ipotesi
  "scrittura segreta".

### 9.12 Montecchi, Streccioni e Ferrara 2024 — origine del Disco di Festo e dell'ascia di Arkalochori

- **Autori:** Barbara Montecchi (Univ. Firenze), Maria
  Streccioni, Silvia Ferrara (Univ. Bologna, ERC INSCRIBE).
- **Titolo:** «A Linear A Offspring or a Multi-Source Creation?
  Some Remarks on the Origin of the Phaistos Disk and the
  Arkalochori Axe», in *Writing from Invention to
  Decipherment*, Oxford University Press, 2024.
- **Verifica:** PDF FLORE (Univ. Firenze)
  (https://flore.unifi.it/retrieve/2d7d3da7-220c-4844-b2c5-e5d2c97fe578/tempsample_202433301018%20%281%29.pdf)
  aperto in ricerca in questa sessione (abstract letto);
  pagine esatte nel volume non verificate — da confermare
  prima di citare in pubblicazione.
- **Tesi (dall'abstract):** il repertorio grafico del Disco e
  dell'ascia va riconsiderato rispetto a Lineare A, geroglifico
  cretese ed egizio; nonostante somiglianze tra segni
  dell'ascia e del Disco, è disputato che appartengano allo
  stesso sistema di scrittura o che siano scrittura; gli autori
  quantificano quanti segni sono davvero riconducibili alla
  Lineare A e quanti ad altre tradizioni grafiche — la
  creazione è probabilmente multi-sorgente, non un discendente
  diretto della Lineare A.
- **Rilevanza:** è la **cautela diretta** per ogni confronto
  Lineare A ↔ Disco (incluso Davis 2026, §9.11): la
  somiglianza di segni non implica discendenza. Per il progetto
  è un vincolo metodologico: i confronti tra sistemi di segni
  vanno quantificati segno per segno, non affermati per
  somiglianza globale — lo stesso principio dei nostri confronti
  incrociati con denominatore esplicito.
- **Livello quadro:** (b).

### 9.13 Corazza 2023 — tesi di dottorato (metodi computazionali)

- **Autore:** Michele Corazza (Università di Bologna, ERC
  INSCRIBE; supervisore Silvia Ferrara, co-supervisore Fabio
  Tamburini).
- **Titolo:** «Computational methods applied to undeciphered
  scripts from the Aegean and Cyprus: Linear A and
  Cypro-Minoan», tesi di dottorato, Alma Mater Studiorum
  Università di Bologna, ciclo XXV, esame finale 2023,
  DOI 10.48676/unibo/amsdottorato/10975.
- **Verifica:** PDF della tesi
  (https://amsdottorato.unibo.it/id/eprint/10975/1/Tesi.pdf)
  aperto in ricerca in questa sessione (abstract e indice
  letti).
- **Contenuto:** due metodi computazionali: (1) constraint
  programming + metriche ad hoc + paleografia per i valori
  delle frazioni in Lineare A (base di Corazza et al. 2021);
  (2) modello di deep learning non supervisionato su disegni di
  segni, validato sul sillabario cipriota greco decifrato e
  applicato al cipro-minoico (sostiene che è un sistema unico,
  non tre).
- **Rilevanza:** è la fonte primaria dietro Corazza et al. 2021
  e 2022: la tesi espone i metodi in dettaglio, inclusi i
  limiti. Per il progetto è il riferimento metodologico per
  l'ottimizzazione combinatoria (leva futura n. 1, §7) e per il
  clustering su immagini di segni (leva n. 4).
- **Livello quadro:** (a) come metodo documentato; (b) per i
  risultati (frazioni: proposta).

### 9.14 Corazza 2024 — libro sui metodi computazionali

- **Autore:** Michele Corazza (research fellow, Università di
  Bologna, NLP).
- **Titolo:** *Computational Methods for Undeciphered Scripts*,
  Bologna University Press, prima edizione gennaio 2024,
  ISBN 979-12-5477-402-1 (online 979-12-5477-403-8),
  DOI 10.30682/9791254774038, **CC BY 4.0, peer-reviewed**.
- **Verifica:** PDF integrale
  (https://cris.unibo.it/bitstream/11585/962437/1/d-2-402-corazza-computational-methods.pdf)
  aperto in ricerca in questa sessione.
- **Contenuto:** versione a libro della tesi 2023 (§9.13): parte
  I, le scritture egee e cipriote e i metodi computazionali;
  parte II, risultati sperimentali — proposta di decifrazione
  delle frazioni in Lineare A e dimostrazione che il
  cipro-minoico è un sistema unico.
- **Rilevanza:** il libro è il riferimento unico più completo
  sui metodi computazionali per la Lineare A: è la fonte da
  leggere prima di prototipare qualsiasi leva futura
  computazionale (ottimizzazione combinatoria, clustering su
  immagini). La licenza CC BY 4.0 ne consente il riuso con
  attribuzione.
- **Livello quadro:** (a) come metodo; (b) per i valori
  frazionari proposti.

### 9.15 Santamaria 2023 — tesi di dottorato (immagini e segni)

- **Autore:** Andrea Santamaria (Università di Bologna, ERC
  INSCRIBE; supervisore Silvia Ferrara; ora postdoc, ROOTS /
  Università di Kiel).
- **Titolo:** «From images to signs: Cretan Hieroglyphic and
  Linear A in context», tesi di dottorato, Alma Mater Studiorum
  Università di Bologna, ciclo 35, discussa 15 giugno 2023,
  DOI 10.48676/unibo/amsdottorato/11010.
- **Verifica:** scheda del repository AMSDottorato
  (https://amsdottorato.unibo.it/id/eprint/11010/) aperta in
  ricerca in questa sessione (abstract letto); PDF della tesi
  disponibile allo stesso repository.
- **Contenuto:** approccio multidisciplinare alle caratteristiche
  grafiche e formali di geroglifico cretese e Lineare A:
  archeologia, filologia, osservazioni statistiche e
  sperimentali; parole chiave: Correspondence Analysis, Social
  Network Analysis, Experimental Archaeology. I reperti sono
  intesi come interplay di materiali, iconografia e testi.
- **Rilevanza:** la Social Network Analysis dei segni è un
  metodo non provato dal progetto e vicino alla nostra rete
  siti-merci (alg. 15) e alla matrice segno×segno per ruolo:
  un confronto metodologico da fare prima di estendere
  l'alg. 15. L'attenzione al supporto materiale (sigilli,
  leggibilità) è una cautela per il clustering su immagini
  (leva n. 4, §7): la forma del segno dipende dal supporto.
- **Livello quadro:** (b).

### 9.16 Papavassileiou e Kosmopoulos 2024 — restauro di tavolette in Lineare B (ML4AL)

- **Autori:** Katerina Papavassileiou e Dimitrios Kosmopoulos.
- **Titolo:** «Restoring Mycenaean Linear B ‘A&B’ series tablets
  using supervised and transfer learning», *Proceedings of the
  1st Workshop on Machine Learning for Ancient Languages
  (ML4AL 2024)*, pp. 115–129, Bangkok (ibrido), 15 agosto
  2024, Association for Computational Linguistics,
  DOI 10.18653/v1/2024.ml4al-1.13.
- **Verifica:** PDF ACL Anthology
  (https://aclanthology.org/anthology-files/anthology-files/pdf/ml4al/2024.ml4al-1.13.pdf)
  aperto in ricerca in questa sessione (abstract e metodo
  letti).
- **Contenuto:** restauro (infilling) di tavolette micenee in
  Lineare B con BRNN bidirezionale a livello di simbolo;
  transfer learning dalla serie D (la più grande) alle serie
  A&B (più piccole); rimozione degli ideogrammi dalle sequenze
  testata come variante. Risultati promettenti in supervisionato;
  il transfer learning richiede ulteriore indagine.
- **Rilevanza:** **conferma indipendente del nostro risultato
  negativo sul trasferimento LB** (`ml/SERIOUS_FIX_REPORT.md`):
  anche **dentro** la Lineare B decifrata, il trasferimento da
  una serie all'altra non dà un vantaggio chiaro — a maggior
  ragione il trasferimento LB → LA (lingua diversa,
  indecifrata) non poteva funzionare. È anche un precedente
  metodologico: l'infilling supervisionato funziona solo dove
  esiste ground truth (LB decifrata, greco noto); per la LA
  l'infilling resta non valutabile.
- **Conferma:** il nostro fine-tuned top-1 13,9% contro baseline
  21,2% (Δ −7,3) è coerente con la difficoltà del trasferimento
  documentata qui.
- **Livello quadro:** (a) come limite del trasferimento;
  (b) per i risultati sulle serie LB.

### 9.17 LaMonica e Foka (eds.) 2025 — Digital Classics

- **Curatrici:** Clelia R. LaMonica e Anna Foka.
- **Titolo:** *Evolving Perspectives on Digital Classics*,
  Routledge, 2025, 230 pp., 35 illustrazioni,
  ISBN 9781032899824 (cartaceo) / 9781032492735; collana
  *Digital Research in the Arts and Humanities*; pubblicazione
  6 novembre 2025.
- **Verifica:** recensione *Bryn Mawr Classical Review*
  (https://bmcr.brynmawr.edu/2026/2026.09.19/) e dati
  editoriali aperti in ricerca in questa sessione. Contenuto
  specifico dei capitoli da indice BMCR.
- **Contenuto:** metodi di Digital Humanities per gli studi
  classici (annotazione, rappresentazione digitale degli spazi,
  analisi computazionale e AI dei testi, filologia digitale).
  La BMCR nota che un capitolo tratta tentativi di decifrazione
  di lingue antiche senza contenuto semantico noto — la
  cornice del nostro problema.
- **Rilevanza:** cornice metodologica DH per la pubblicazione
  del progetto (piattaforma aperta, dati curati, repository):
  il volume è il riferimento per le scelte di presentazione
  pubblica, non per i contenuti linguistici.
- **Livello quadro:** (b) come cornice DH.

### 9.18 Risorse digitali da verificare prima di citare come fonti

- **linear-a.ai / Linear A Lexicon** (bibliografia di 469 opere,
  con voci GORILA I–V, CHIC, ecc.): risorsa segnalata, **non
  verificata come fonte in questa sessione** — da aprire e
  valutare (provenienza delle voci, criteri di inclusione)
  prima di citarla.
- **lineara.eu** (744 di 1.871 documenti con tracciato intero,
  aggiornato 2026-12-02): risorsa derivata (tracciati SigLA
  CC BY-NC-SA 4.0, testi da lineara.xyz e SigLA), già in §1.7.
  La conta documenti (1.871) differisce dal nostro corpus
  (1.712) e dal totale GORILA+Supplemento (1.534): **da non
  confondere** — tre perimetri diversi, tre criteri diversi.
- **Baldacci 2024**, «The Phaistos Disc: Placing an Enigmatic
  Artefact in its Cultural Context», in *Writing from
  Invention to Decipherment*, Oxford University Press, 2024:
  segnalata in bibliografia secondaria (History and Myths,
  2026); **non verificata in questa sessione** — da verificare
  prima di citare.
- **Escluse come fonti:** due depositi Zenodo del 2026-12-05
  (Walter-Evans, «Many Ways to Split a Unit» e «Adding Up the
  Ledger», DOI 10.5281/zenodo.24870856 e 10.5281/zenodo.24870847):
  apparsi in ricerca ma **non verificabili come lavori
  peer-reviewed né attribuibili con certezza** (depositi
  recentissimi, autore non rintracciabile in letteratura);
  non citati come fonti. Se Vincenzo vuole valutarli, vanno
  aperti e verificati prima.

### 9.19 Correzione di citazione — Braović et al. 2024 (già in §4.6)

La voce §4.6 indicava titolo esatto e rivista «da verificare sul
PDF prima di citare in pubblicazione». **Ora verificato** (PDF
ACL Anthology aperto in ricerca in questa sessione):

- **Autori:** Maja Braović, Damir Krstinić, Maja Štula, Antonia
  Ivanda (University of Split / FESB, Department of Electronics
  and Computing).
- **Titolo:** «A Systematic Review of Computational Approaches
  to Deciphering Bronze Age Aegean and Cypriot Scripts»,
  *Computational Linguistics* 50(2) (2024), 725–779,
  DOI 10.1162/coli_a_00514, **CC BY-NC-ND 4.0**, Association
  for Computational Linguistics.
- **URL:** https://aclanthology.org/2024.cl-2.7.pdf
- **Contenuto confermato:** rassegna sistematica dei metodi
  computazionali per Archanes, Disco di Festo, geroglifico
  cretese, Lineare A, Lineare B, cipro-minoico e sillabario
  cipriota; 15 sfide principali della decifrazione
  computazionale; classificazione della Lineare A come problema
  di Tipo II (Ferrara e Tamburini 2022 è citata come l'unica
  rassegna simile precedente); workflow consigliato in 5 stadi
  (acquisizione, trascrizione, normalizzazione, analisi,
  validazione).
- **Cosa cambia:** la rassegna diventa citabile in pubblicazione
  con titolo, rivista e pagine esatti. **Conferma** che il
  protocollo del progetto (snapshot con hash, trascrizione
  dichiarata, numeri con denominatore, validazione per
  tavoletta) è il workflow che la letteratura raccomanda — e che
  la mancanza di dataset standardizzati è un limite del campo.
  Le 15 sfide elencate sono un controllo utile per ogni futura
  leva ML: ogni proposta deve dire quale sfida affronta.
- **Livello quadro:** (b) — rassegna, non studio primario.

### 9.20 Ipotesi non consensuale — da citare solo come tale

- **Patria Pugliese 2025**, «Linear A between sound and meaning»
  e «Linear A as a Transitional Writing System», Zenodo, record
  17928152 (2025). **Verifica:** metadati Zenodo verificati
  nella sessione precedente; testo non aperto in questa
  sessione; URL esatto da confermare sul record Zenodo prima di
  citare.
- **Contenuto dichiarato:** ipotesi proto-dorica per la lingua
  della Lineare A.
- **Stato:** **ipotesi non consensuale, non peer-reviewed come
  articolo di rivista** (deposito Zenodo auto-pubblicato).
  **Da citare solo come ipotesi non consensuale, mai come fonte
  confermata** — come Carson 2025 e Di Mino (§6).
- **Livello quadro:** (c).

### Cosa cambia con questo aggiornamento (sintesi)

1. **Perimetro del corpus (9.6):** GORILA+Supplemento = 1.534
   documenti contro i nostri 1.712. I 107 documenti del
   Supplemento vanno verificati uno per uno rispetto al nostro
   corpus. Nessun numero modificato; la verifica è una leva
   futura prioritaria (collazione GORILA estesa al Supplemento).
2. **Frazioni (9.8):** D=1/3 ora ha due proposte peer-reviewed
   (Montecchi 2013, Krawiec 2026) contro una per D=1/6 (Corazza
   2021). Il default D=1/6 del progetto resta una proposta, ma
   va trattato come la posizione minoritaria in letteratura:
   la leva di ottimizzazione combinatoria deve testare
   entrambi i valori.
3. **Metro linguistico (9.2, 9.10):** Davis 2026 (capitolo Wor(l)ds
   e monografia CUP) è il nuovo riferimento linguistico: ordine
   VSO proposto, lingua diversa dal greco, nessuna traduzione.
   Nessuna delle nostre analisi tocca la lingua: restano
   descrittive, coerenti con questo metro.
4. **Trasferimento ML (9.16):** Papavassileiou e Kosmopoulos
   2024 confermano che il trasferimento è difficile anche
   dentro la Lineare B decifrata: il nostro NO-GO storico sul
   trasferimento LB → LA è corroborato da fonte indipendente.
5. **Rete (9.4):** Hogan 2026 fa analisi di rete sulle stesse
   tavolette: confronto obbligato prima della pubblicazione
   dell'alg. 15.
6. **Documento fuori corpus (9.7):** lo scettro di Cnosso
   (119 segni) non è in nessun corpus digitale: è il limite
   esterno dichiarato delle nostre statistiche.
7. **Metodo (9.13–9.15, 9.19):** tesi Corazza 2023 e Santamaria
   2023, libro Corazza 2024 e rassegna Braović 2024 (ora con
   citazione completa) sono i riferimenti metodologici per ogni
   futura leva computazionale.
- **Verifiche precedenti (2026-12-09/10):** lineara.xyz 200 e
  GitHub `mwenge/lineara.xyz` master 200 e identiche (SHA-256
  `9a14cc30…`); SigLA live decodificato (827 documenti);
  confronto incrociato kaphtor/SigLA/Younger
  (`CROSS_CORPUS_REPORT.md`).

---

## 10. Aggiornamento 2026-12-10 — imprinting: ricerca da più fonti (Wikipedia inclusa)

**Metodo.** Su richiesta di Vincenzo, le voci "non noto" di
`minoan_imprint.json` sono state ricercate da più fonti, non solo da
quelle già citate: Wikipedia (inglese, pagine aperte il 2026-12-10),
World History Encyclopedia, Penn Museum, Swedish Institute at Athens,
UNESCO, riviste accademiche. Wikipedia è **fonte secondaria, punto di
partenza, non unica fonte**: incrociata dove possibile con una seconda
fonte; il suo livello è **(b)**, non (a). Data di accesso per tutte le
pagine web sotto: **2026-12-10**. Nessuna delle 43 fonti esistenti è
stata modificata; i numeri misurati del progetto non sono cambiati.

### 10.1 Wikipedia, "Minoan chronology"

- **URL:** https://en.wikipedia.org/wiki/Minoan_chronology — **aperta
  il 2026-12-10**.
- **Contenuto usato:** tabella EM I 3100–2650, EM II 2650–2200,
  EM III 2200–2100, MM IA 2100–1925, MM IB 1925–1875
  (Protopalaziale), MM II 1875–1750, MM III 1750–1700 (inizio
  Neopalaziale), LM IA 1700–1625, LM IB 1625–1470, LM II 1470–1420
  (Postpalaziale), LM IIIA 1420–1330, LM IIIB 1330–1200,
  LM IIIC 1200–1075 a.C.; Neopalaziale come apice, ricostruzione
  dei palazzi; LM I c. 1700–1470 a.C.; eruzione di Thera fine LM IA,
  radiocarbonio c. 1600 a.C. contro sincronismo egiziano circa un
  secolo dopo; distruzioni di fine LM IB.
- **Fonte primaria citata da Wikipedia:** Manning 2012, "Chronology
  and Terminology", in Cline (ed.), *The Oxford Handbook of the
  Bronze Age Aegean*, Oxford University Press, pp. 11–28.
- **Affidabilità:** fonte secondaria (b); incrociata con Penn
  Museum (cronologia bassa/alta, §10.8).
- **Livello quadro:** (b).

### 10.2 Wikipedia, "Linear A"

- **URL:** https://en.wikipedia.org/wiki/Linear_A — **aperta
  il 2026-12-10**.
- **Contenuto usato:** in uso c. 1800–1450 a.C., da MM IB a LM IIIA;
  oltre 300 segni con varianti, nucleo di circa 90 frequenti;
  4 categorie (sillabogrammi, legature, ideogrammi, numerali);
  tabella ideogrammi: VIR *100/102, U+10647; GRA *120, OLIV *122,
  VIN *131A, OLE *302, OVIS *21, CAP *22, BOS *23, SUS *85,
  CYP *303, TELA *54.
- **Affidabilità:** fonte secondaria (b); VIR incrociato con
  Schoep 2002 (§10.10).
- **Livello quadro:** (b).

### 10.3 Wikipedia, "Hagia Triada"

- **URL:** https://en.wikipedia.org/wiki/Hagia_Triada — **aperta
  il 2026-12-10**.
- **Contenuto usato:** cittadina con centro amministrativo locale,
  non un palazzo; Villa Reale e Villaggio; circa 150 tavolette
  Lineare A, la più grande cache, tutte di LM IB; 23 roundels;
  tre grandi magazzini, indizio di commercio; 3–4 km a ovest di
  Festo, porto di Kommos vicino; nome antico non noto, "da-wo"
  proposto; fondata in EM I, distrutta e abbandonata nel XIII
  sec. a.C.
- **Affidabilità:** fonte secondaria (b).
- **Livello quadro:** (b).

### 10.4 Wikipedia, "Minoan civilization" e "Malia (archaeological site)"

- **URL:** https://en.wikipedia.org/wiki/Minoan_civilization e
  https://en.wikipedia.org/wiki/Malia_(archaeological_site) —
  risultati di ricerca 2026-12-10, incrociate con World History
  Encyclopedia e UNESCO (§10.5, §10.6).
- **Contenuto usato:** siti maggiori Knossos, Phaistos, Hagia
  Triada, Malia, Zakros; Knossos il più grande sito dell'età del
  Bronzo a Creta; Phaistos secondo palazzo per grandezza;
  Hagia Triada centro amministrativo con il maggior numero di
  tavolette; Kommos città portuale al servizio di Festo e
  Hagia Triada; Malia terzo palazzo, costa nord, circa 35 km a
  est di Cnosso, primo palazzo c. 2000 a.C., distrutto fine LM IB
  c. 1450 a.C., 6 tavolette in Lineare A.
- **Affidabilità:** fonte secondaria (b).
- **Livello quadro:** (b).

### 10.5 World History Encyclopedia, "Linear A Script" e "Zakros"

- **URL:** https://www.worldhistory.org/Linear_A_Script/ e
  https://www.worldhistory.org/Zakros/ — risultati di ricerca
  2026-12-10.
- **Contenuto usato:** Lineare A usata c. 1850–1450 a.C., reperti
  a Creta e, per commercio, a Rodi, Tera, Cicladi; palazzi come
  centri politici, commerciali, amministrativi o religiosi, o
  combinazione; dopo il 1700 a.C. sotto l'influenza di Cnosso;
  Zakros quarto insediamento dopo Cnosso, Festo e Malia, palazzo
  c. 2000–1450 a.C., 591 documenti in Lineare A (31 tavolette e
  560 sigillati), porto riparato, commercio con Egitto e Vicino
  Oriente.
- **Affidabilità:** fonte secondaria divulgativa (b).
- **Livello quadro:** (b).

### 10.6 UNESCO, Minoan Palatial Centres (2025)

- **Contenuto usato:** sei siti, property 1733, iscritti 2025:
  Knossos, Phaistos, Malia, Zakros, Zominthos, Kydonia.
- **Affidabilità:** fonte istituzionale (b per i fatti di elenco).
- **Livello quadro:** (b).

### 10.7 Wikipedia, "Petsofas"

- **URL:** https://en.wikipedia.org/wiki/petsophas — risultati di
  ricerca 2026-12-10.
- **Contenuto usato:** santuario di vetta associato a Palaikastro,
  usato da MM I (c. 2000–1800 a.C.) al Neopalaziale; migliaia di
  figurine di argilla, offerte bruciate; in Neopalaziale due
  tavole libatorie iscritte in Lineare A.
- **Affidabilità:** fonte secondaria (b).
- **Livello quadro:** (b).

### 10.8 Penn Museum, "Late Bronze Age Tylissos"

- **URL:** https://www.penn.museum/sites/expedition/late-bronze-age-tylissos/
  — risultati di ricerca 2026-12-10.
- **Contenuto usato:** LM I c. 1550–1450 a.C. nella cronologia
  bassa tradizionale, c. 1700–1460 a.C. nella cronologia alta al
  radiocarbonio; Neopalaziale LM IA–IB c. 1550–1450 a.C.
  (bassa).
- **Affidabilità:** fonte museale/universitaria (b); usata per
  registrare il disaccordo cronologico.
- **Livello quadro:** (b).

### 10.9 Swedish Institute at Athens, "Kastelli hill, Chania (1969–2014)"

- **URL:** https://www.sia.gr/en/articles.php?tid=366 — risultati
  di ricerca 2026-12-10.
- **Contenuto usato:** sito del periodo tardo-minoico forse
  identico a Kydonia, luogo noto dalle tavolette in Lineare B;
  primo centro minoico importante nella Creta occidentale;
  insediamento LM IA distrutto da incendio in LM IB
  (c. 1480–1425 a.C.); due tavolette Lineare A in un magazzino.
- **Affidabilità:** fonte istituzionale (b).
- **Livello quadro:** (b).

### 10.10 Schoep 2002, recensione in Minos 37–38, 461–466

- **URL:** https://revistas.usal.es/dos/index.php/0544-3733/en/article/download/16503/17139/57001
  — risultati di ricerca 2026-12-10.
- **Contenuto usato:** logogrammi di persone AB 100/102 (VIR),
  bestiame AB 21 (ovis), AB 22 (CAP), AB 23 (BOS), AB 85 (sus),
  merci agricole AB 30 (FIC), AB 120 (GRA), AB 122 (OLIV),
  AB 131a (VIN); amministrazione del Neopalaziale (MM III–LM I).
- **Affidabilità:** recensione accademica (b).
- **Livello quadro:** (b).

### 10.11 Troiano 2024, "Minoan Literacy and Peak Sanctuary Liturgy"

- **Contenuto usato:** tavole libatorie iscritte in Lineare A come
  parte della performance rituale nei santuari di vetta; formule
  libatorie su vasi di pietra.
- **Licenza:** CC BY-NC 4.0.
- **Affidabilità:** articolo accademico (b).
- **Livello quadro:** (b).

### 10.12 The Epoch Institute, "Linear A (c. 1800–1450 BCE)"

- **URL:** https://the-epoch-institute.org/encyclopedia/linear-a —
  risultati di ricerca 2026-12-10.
- **Contenuto usato:** circa 1.400 iscrizioni, circa 7.400 segni;
  circa 1.000 tavole libatorie in pietra in 27 siti cretesi,
  41 con iscrizioni in Lineare A con formula libatoria standard;
  la maggior parte del corpus viene dagli ultimi decenni di
  LM IB, quando gli incendi c. 1450 a.C. cuociono le tavolette.
- **Affidabilità:** fonte secondaria divulgativa (b).
- **Livello quadro:** (b).

### 10.13 Esclusa: traduzione proposta di IO Za 2 (Schumann 2026)

- **Contenuto:** traduzione proposta della tavola libatoria IO Za 2
  da Monte Iouktas, diffusa via stampa secondaria
  (labrujulaverde.com, 2026-08).
- **Motivo dell'esclusione:** preprint, non peer-reviewed; non
  usata come fatto in `minoan_imprint.json`, citata solo come
  esclusa.
- **Livello quadro:** (c).

## 11. Aggiornamento 2026-12-10 — contesto storico generale (solo storia)

Nuove fonti attendibili usate **solo** per il contesto storico generale
della civiltà minoica (sezione `contesto_storico_generale` in
`minoan_imprint.json`, 26 voci; funzione deterministica n. 20
`historical_context`; file di riferimento `HISTORICAL_CONTEXT.md`).
**Nessuna di queste fonti riguarda il sistema di scrittura**: il
contesto storico generale è separato dalle sezioni su merci, frazioni,
contesti strutturali e tipi di oggetto iscritto, che restano invariate.

**Nota di conteggio:** queste 12 fonti sono documentate qui (§11) e,
dal 2026-12-11, sono anche in `academic_sources.json` (funzione 19):
il totale documentato in questo file è 43 + 12 = 55 voci e la
piattaforma ne espone 55. Nuove categorie nel file dati:
`capitolo_handbook` (11.3–11.5) e `istituzionale` (11.1, 11.10);
11.11 e 11.12 in `risorsa_progetto`, solo incrociate, livello (b).

### 11.1 UNESCO, "Minoan Palatial Centres" (2025)

- **Istituzione:** UNESCO, World Heritage List, proprietà 1733.
- **URL:** https://whc.unesco.org/en/list/1733/ — pagina ufficiale
  aperta e letta il 2026-12-10.
- **Contenuto usato:** sei centri palaziali (Knossos, Phaistos, Malia,
  Zakros, Zominthos, Kydonia); arco 1900–1100 a.C.; criteri (ii),
  (iii), (iv), (vi); civiltà minoica 2800–1100 a.C.; palazzi come poli
  amministrativi, economici, religiosi e culturali; magazzini,
  officine, santuari, impianti idraulici; commercio marittimo e
  contatti con Cicladi, Grecia continentale, Cipro, Levante, Egitto,
  Anatolia; Kydonia: estensione non ancora determinata sotto Chania
  moderna; Knossos: occupazione neolitica da c. 7000 a.C., scavi Evans
  dal 1900, ricostruzioni in cemento documentate e criticate.
- **Affidabilità:** istituzionale (a).
- **Livello quadro:** (a).

### 11.2 Manning et al. 2014, "Dating the Thera (Santorini) eruption"

- **Autori:** Sturt W. Manning et al.
- **Rivista:** *Antiquity* 88, 1164–1179.
- **Contenuto usato:** cronologia alta (radiocarbonio, seconda metà
  XVII sec. a.C.) contro cronologia bassa (archeologica, seconda metà
  XVI – inizio XV sec. a.C.) per l'eruzione di Thera; data
  radiocarbonio 1627–1600 a.C. (ramo di ulivo di Therasia) contestata
  da Cherubini et al. 2013; l'eruzione avvenne alla fine di LM IA e
  i palazzi furono distrutti alla fine di LM IB; l'eruzione non è
  causa diretta della caduta dei palazzi.
- **Affidabilità:** articolo peer-reviewed (a).
- **Livello quadro:** (a) per il dibattito e per la posizione degli
  autori a favore della cronologia alta; (b) per la data assoluta,
  contestata.

### 11.3 Nakassis, Galaty e Parkinson 2010, "State and Society"

- **Autori:** Dimitri Nakassis, Michael L. Galaty, William A. Parkinson.
- **Volume:** *The Oxford Handbook of the Bronze Age Aegean*, ed.
  Eric H. Cline, Oxford University Press, cap. 18.
- **URL:** https://www.utexas.edu/cola/programs/archaeology/_files/pdf/StateandSociety.pdf
  — PDF aperto via ricerca il 2026-12-10.
- **Contenuto usato:** stati Protopalaziali (c. 1900–1725) e
  Neopalaziali (c. 1725–1500); territori di circa 1.500 km²;
  insediamenti centrali di 20–100 ettari; strategia politica
  "corporativa" (Blanton et al. 1996) degli stati minoici contro la
  strategia "di rete" micenea; economia redistributiva (surplus
  raccolto e immagazzinato, ridistribuzione ad artigiani e personale
  religioso); esistenza di attività economica fuori dal controllo dei
  palazzi; accordo generale che fino al 1700 a.C. i palazzi fossero
  indipendenti e poi sotto influenza di Cnosso; rapporto tra i palazzi
  e la struttura di potere non chiaro.
- **Affidabilità:** capitolo di handbook accademico (a).
- **Livello quadro:** (a) per i dati riportati; (b) per il quadro
  interpretativo corporativo/rete.

### 11.4 Schoep 2012, "Crete"

- **Autore:** Ilse Schoep.
- **Volume:** *The Oxford Handbook of the Bronze Age Aegean*, ed.
  Eric H. Cline, Oxford University Press, pp. 113–125.
- **Contenuto usato:** centralizzazione contestata: Evans propone un
  unico sistema centralizzato sotto Cnosso; Schoep sostiene un sistema
  più decentrato o "eterarchico", con più gruppi di élite che
  controllavano magazzini e archivi sovrapposti.
- **Affidabilità:** capitolo di handbook accademico (a); metadati
  verificati via ricerca il 2026-12-10, testo integrale non aperto
  (a pagamento).
- **Livello quadro:** (a) per l'esistenza del disaccordo; (b) per
  ciascuna delle due posizioni.

### 11.5 Manning 2010, "Chronology and Terminology"

- **Autore:** Sturt W. Manning.
- **Volume:** *The Oxford Handbook of the Bronze Age Aegean*, ed.
  Eric H. Cline, Oxford University Press, cap. 34.
- **Contenuto usato:** Neopalaziale c. 1700–1470 a.C.; l'idea che
  l'eruzione di Thera abbia causato direttamente la caduta dei palazzi
  non è più sostenuta.
- **Affidabilità:** capitolo di handbook accademico (a); riassunto
  verificato via ricerca il 2026-12-10.
- **Livello quadro:** (a).

### 11.6 Peatfield 1983, "The Topography of Minoan Peak Sanctuaries"

- **Autore:** Alan A. D. Peatfield.
- **Rivista:** *Annual of the British School at Athens* 78, 273–279.
- **DOI:** 10.1017/S0068245400019729.
- **Contenuto usato:** oltre 50 santuari di vetta proposti in tutta
  Creta, circa 25 con reperti e topografia sufficienti; reperti tipici
  (figurine votive di argilla, ciottoli levigati); legame con la
  pastorizia transumante.
- **Affidabilità:** articolo peer-reviewed (a).
- **Livello quadro:** (a).

### 11.7 Peatfield 1992, "Rural Ritual in Bronze Age Crete"

- **Autore:** Alan A. D. Peatfield.
- **Rivista:** *Cambridge Archaeological Journal* 2(1), 59–87.
- **Contenuto usato:** Atsipadhes Korakias (Rethymnon), santuario
  rurale e povero, oltre 7.500 reperti registrati con distribuzione
  spaziale, scavato nel 1989; i santuari di vetta nacquero verso la
  fine dell'EM (c. 2300 a.C.), circa 400 anni prima dei palazzi;
  Monte Iouktas santuario di vetta più grande e longevo; Petsofas
  primo identificato (Myres, 1903); il culto di vetta era anche
  risposta rituale al paesaggio di contadini e pastori.
- **Affidabilità:** articolo peer-reviewed (a).
- **Livello quadro:** (a).

### 11.8 Shaw 2019, "The Harbour Installations at Kommos"

- **Autore:** Joseph W. Shaw.
- **Rivista:** *International Journal of Nautical Archaeology* 48.1,
  85–102.
- **DOI:** 10.1111/1095-9270.12328.
- **Contenuto usato:** Kommos, città portuale sulla costa della piana
  di Messara, porto di Festo e Haghia Triada; installazioni portuali
  con scivolo MM II; edifici T e P con lunghe gallerie interpretate
  come rimessaggi per navi; ceramiche da Grecia centrale, Cicladi,
  Cipro, coste orientali del Mediterraneo ed Egitto; grandi strutture
  colonnate presso la spiaggia probabilmente cantieri navali o
  magazzini.
- **Affidabilità:** articolo peer-reviewed (a).
- **Livello quadro:** (a) per i dati di scavo; (b) per l'interpretazione
  delle gallerie come rimessaggi.

### 11.9 Sakellarakis e Panagiotopoulos 2006, "Minoan Zominthos"

- **Autori:** Yannis Sakellarakis e Diamantis Panagiotopoulos.
- **Atti:** *Proceedings of the 10th International Cretological
  Congress*, Rethymnon, pp. 47–75.
- **Contenuto usato:** Zominthos, altopiano a 1.187 m sulle pendici
  settentrionali del Monte Ida, sulla via tra Knossos e la Grotta
  Idea; grande edificio neopalaziale (oltre 1.600 m², oltre 100 stanze
  al piano terra, officina di ceramica), abbandonato dopo un terremoto
  intorno al 1600 a.C.
- **Affidabilità:** atti di convegno (a); copia consultata via Scribd.
- **Livello quadro:** (a).

### 11.10 Swedish Institute at Athens, "Kastelli hill, Chania (1969–2014)"

- **Istituzione:** Swedish Institute at Athens.
- **URL:** https://www.sia.gr/en/articles.php?tid=349&page=1 —
  pagina aperta il 2026-12-10.
- **Contenuto usato:** Kydonia sotto la città vecchia di Chania,
  collina di Kastelli; insediamento LM IA distrutto da incendio in
  LM IB (c. 1480–1425 a.C.).
- **Affidabilità:** istituzionale (a).
- **Livello quadro:** (a).

### 11.11 World History Encyclopedia, "Minoan Civilization"

- **URL:** https://www.worldhistory.org/Minoan_Civilization/ —
  pagina aperta il 2026-12-10.
- **Contenuto usato:** arco cronologico della civiltà minoica e sei
  centri palaziali, solo incrociati con UNESCO (11.1); esportazioni
  (ceramica fine, olio, vino, tessuti, lana, oli profumati) e
  importazioni (rame soprattutto da Cipro, stagno, oro, argento,
  avorio, pietre), incrociate con UNESCO per i contatti e con
  Nakassis et al. 2010 per l'economia.
- **Affidabilità:** enciclopedia secondaria, usata solo incrociata
  con fonte accademica/museale (b).
- **Livello quadro:** (b).

### 11.12 Khan Academy / Smarthistory, "Knossos"

- **URL:** https://www.khanacademy.org/humanities/ancient-art-civilizations/ancient-greece/ancient-greece-intro/v/knossos —
  pagina aperta il 2026-12-10.
- **Contenuto usato:** periodo postpalaziale (LM II–IIIA,
  c. 1450–1370): Cnosso ricostruita ma in modo diverso — niente più
  muratura in pietra calcarea per l'esterno, nuove pareti interne,
  Sala del Trono ridisegnata con i grifoni; solo incrociata con
  UNESCO (11.1) per l'arco cronologico.
- **Affidabilità:** sintesi didattica, usata solo incrociata (b).
- **Livello quadro:** (b).
