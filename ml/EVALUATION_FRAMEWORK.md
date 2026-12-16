# Knossos Algorithm — Quadro di valutazione dei risultati ML
## Sostituisce la classificazione binaria GO / NO-GO — 2026-12-10

## 0. Perché la classificazione binaria è sbagliata

La Lineare A è una lingua indecifrata. Non esiste una verità empirica
assoluta contro cui misurare se una frase, una lettura o un'analisi è
stata "azzeccata" o meno. I numeri misurati in questo progetto —
accuratezze su compiti mascherati, precisioni su insiemi di controllo,
accordi tra fonti — restano validi come **misure interne**: dicono quanto
un metodo è stabile, riproducibile e coerente con i dati che abbiamo.
Non sono una prova che un'analisi sia giusta o sbagliata **nel merito
linguistico**.

Il riferimento per il merito sono gli studi fatti finora da esperti e
accademici. Per questo progetto i riferimenti sono, in ordine:

1. **GORILA** — Godart e Olivier, *Recueil des inscriptions en
   Linéaire A*, le trascrizioni sottostanti del corpus (via G. Douros /
   lineara.xyz). È la fonte delle letture e delle glosse convenzionali.
2. **Corazza et al. 2021**, *Journal of Archaeological Science* 125,
   105214 — valori proposti per le frazioni (B, D, K, L*), con le
   contestazioni documentate (es. Montecchi 2013: D = 1/3, K = 1/16).
3. **SigLA** — Salgarella e Castellan, edizione e dataset
   (CC BY-NC-SA 4.0), decodificato live (827 documenti).
4. **Younger**, "Linear A Texts" — edizione in trascrizione fonetica.
5. **kaphtor** — trascrizioni confrontate (usate solo le trascrizioni,
   mai le traduzioni o le tesi di decifrazione proposte come verità).
6. **Ferrara e Tamburini 2022**, *Lingue e linguaggio* XXI.2,
   239–259, DOI 10.1418/105964 — tassonomia dei tipi di
   decifrazione (0–III) e cornice metodologica: la Lineare A è un
   problema di Tipo II/III, senza lingua nota imparentata né
   bilingue. È la cornice che giustifica la strategia descrittiva
   del progetto.
7. **Salgarella e Petrakis (eds.) 2026**, *The Wor(l)ds of Linear
   A*, AURA Suppl. 15, Univ. di Atene, open access
   (CC BY-NC-ND 4.0) — lo stato dell'arte del campo, dal primo
   convegno internazionale interamente dedicato alla Lineare A.
8. **Pierini 2025**, *Kadmos* 64, 1–2, 1–28, DOI
   10.1515/kadmos-2025-0001 — AB122 = OLIV confermato da analisi
   sistematica; legature A518/A587 come leva futura.
9. **Montecchi 2022**, *Kadmos* 61, DOI 10.1515/kadmos-2022-0004 —
   usi rebus dei logogrammi (AB131a, A100/102, AB122): cautela
   diretta per il sign-type v4 e per i falsi logogrammi.
10. **Luo, Cao e Barzilay 2019**, ACL 2019, arXiv:1906.06718 —
    la decifrazione neurale funziona solo con una lingua imparentata
    nota (67,3% dei cognati in Lineare B → greco): limite di
    applicabilità che conferma il NO-GO del trasferimento LB.
11. **Tamburini 2023**, CAWL 2023, 82–91 — la decifrazione come
    ottimizzazione combinatoria: metodo non provato dal progetto,
    leva futura per i totali ku-ro.
12. **Corazza et al. 2022**, *PLOS ONE* 17(7), e0269544, e
    *LT4HALA 2022*, 84–93 — clustering non supervisionato (su
    immagini di segni cipro-minoici e contestuale): il clustering
    funziona sulla forma del segno, non sulle sequenze di
    trascrizione — coerente con il fallimento del nostro clustering
    (gruppi = classi di lunghezza).
13. **Del Freo e Zurbach 2024**, *Recueil des inscriptions en
    linéaire A. Supplément 1*, Études Crétoises 21.6, École
    française d'Athènes, ISBN 978-2-86958-642-0 — +107 documenti
    e +427 segni (totale 1.534 iscrizioni, 7.574 segni): il
    perimetro del corpus di riferimento cresce; i 107 documenti
    vanno verificati rispetto al nostro corpus prima di
    qualsiasi confronto di perimetro.
14. **Krawiec 2026**, «Linear A fractions. New values, new
    views», *Pasiphae* 20, 353–390 — D = 1/3 (contro D = 1/6 di
    Corazza et al. 2021): il dibattito sulle frazioni è riaperto
    e ora pende verso D = 1/3 (due proposte: Montecchi 2013,
    Krawiec 2026). I totali ku-ro che coinvolgono D vanno letti
    sotto entrambi i sistemi; il valore D = 1/6 usato dal
    progetto resta una proposta, oggi minoritaria in letteratura.
15. **Davis 2026**, *The Undeciphered Aegean Scripts*, Cambridge
    University Press, 529 pp., ISBN 978-1-009-56234-8, e Davis
    2026, «Recent linguistics-based advances in the study of
    Linear A», in Salgarella e Petrakis (eds.) 2026, pp. 43–60 —
    il nuovo metro linguistico: ordine VSO proposto, lingua
    diversa dal greco miceneo, nessuna traduzione stabilita.
    Nessuna analisi del progetto tocca la lingua: restano
    descrittive, coerenti con questo metro.
16. **Braović, Krstinić, Štula e Ivanda 2024**, «A Systematic
    Review of Computational Approaches to Deciphering Bronze Age
    Aegean and Cypriot Scripts», *Computational Linguistics*
    50(2), 725–779, DOI 10.1162/coli_a_00514, CC BY-NC-ND 4.0 —
    citazione ora completa (titolo e rivista erano da verificare):
    15 sfide della decifrazione computazionale; Lineare A come
    problema di Tipo II; workflow in 5 stadi. Ogni futura leva
    ML deve dire quale delle 15 sfide affronta.
17. **Papavassileiou e Kosmopoulos 2024**, «Restoring Mycenaean
    Linear B ‘A&B’ series tablets using supervised and transfer
    learning», *ML4AL 2024*, 115–129,
    DOI 10.18653/v1/2024.ml4al-1.13 — il trasferimento è
    difficile anche dentro la Lineare B decifrata (dalla serie D
    alle serie A&B): corrobora da fonte indipendente il
    risultato negativo del trasferimento LB → LA.
18. **Corazza 2024**, *Computational Methods for Undeciphered
    Scripts*, Bologna University Press,
    DOI 10.30682/9791254774038, CC BY 4.0 — il riferimento
    metodologico unico più completo per ogni futura leva
    computazionale (ottimizzazione combinatoria, clustering su
    immagini di segni); tesi di dottorato 2023,
    DOI 10.48676/unibo/amsdottorato/10975.

Elenco completo e verificato, con livelli di affidabilità e leve
future, in `ACADEMIC_SOURCES.md` (2026-12-10, §9 con 17 nuove
fonti verificate più una correzione di citazione).

Un risultato ML va confrontato con questi studi, non solo con una
soglia numerica. Una soglia superata non rende giusta un'analisi; una
soglia mancata non rende sbagliata un'analisi: rende il risultato
**non supportato dai dati che abbiamo**, e va detto così.

I vecchi verdetti binari GO / NO-GO restano nei report come **verdetti
storici, sostituiti il 2026-12-10**. I numeri misurati non sono stati
modificati in nessun report.

## 1. Il quadro a tre livelli

### (a) Corroborato

**Criteri.** Tutti e tre:
- il risultato è coerente con GORILA o con l'edizione / gli studi
  accademici citati sopra, oppure è confermato dall'accordo tra fonti
  indipendenti (kaphtor, SigLA live, Younger) dove l'indipendenza è
  reale — kaphtor condivide in parte la fonte GORILA con lineara.xyz,
  quindi la sua concordanza non è una verifica del tutto indipendente
  (vedi `CROSS_CORPUS_REPORT.md`);
- è stabile su più seed (almeno 5) e riproducibile con script e dati
  archiviati;
- le numerosità sono sufficienti e gli intervalli non coprono
  l'effetto nullo.

**Cosa si può affermare.** Che la misura è riproducibile e coerente con
la letteratura e con fonti indipendenti. Non che la lettura o
l'interpretazione linguistica sia "giusta" in assoluto: la scrittura
resta indecifrata.

**Cosa si può integrare nel sito.** Solo i risultati di livello (a),
con le avvertenze scritte (numerosità, intervalli, limiti) e con
l'etichetta di ciò che sono (misura, predizione ausiliaria, diagnostica).
Niente di livello (a) diventa una verità linguistica.

### (b) Compatibile ma non provato

**Criteri.** Almeno uno di questi:
- il risultato è coerente con i dati, ma senza conferma indipendente
  (nessun accordo tra fonti, o fonti non indipendenti);
- numerosità piccole o intervalli larghi, con l'effetto dentro il
  rumore da seed;
- un miglioramento misurato ma che non distingue tra due spiegazioni
  (es. un guadagno che può essere un artefatto di una parola
  formulaica, o un confondimento con la lunghezza).

**Cosa si può affermare.** Che l'analisi non è in contrasto con i dati
e che è compatibile con essi, ma che non è provata. Va detto che cosa
mancherebbe per provarla (collazione GORILA, revisione esterna, più
dati, un controllo indipendente).

**Cosa si può integrare nel sito.** Come diagnostica o ipotesi marcata,
mai come funzionalità di riconoscimento o identificazione. Se integrato,
con l'avvertenza esplicita e con i numeri.

### (c) Non supportato / inconcludente

**Criteri.** Almeno uno di questi:
- il risultato è in contrasto con i dati (il metodo sta sotto la
  baseline, o il guadagno è dentro il rumore in tutti i seed);
- è instabile tra seed, tra val e test, o tra varianti equivalenti;
- si basa su leakage o sull'identità del segno (il modello ri-impara
  la mappa deterministica segno → tipo/glossa, che è 100% per
  costruzione e non è un modello);
- non è valutabile onestamente (test troppo piccolo, val e test
  discordi).

**Cosa si può affermare.** Che, con i dati che abbiamo, il metodo non
è supportato. Non che l'idea sia sbagliata in sé: può essere giusta
e non verificabile, o sbagliata, e noi non possiamo distinguerlo.
Va detto esplicitamente quale delle due è possibile e che cosa
servirebbe per distinguerle.

**Cosa si può integrare nel sito.** Niente, come funzionalità. Resta
archiviato nei report, con script, risultati e numeri, come risultato
negativo documentato: non va scartato, perché dice a chi verrà dopo
cosa è stato provato e perché non ha funzionato con questi dati.

## 2. Riclassificazione dei risultati ML principali

I numeri sono quelli misurati nei report citati; non sono stati
modificati. "Livello" è il nuovo quadro; "verdetto storico" è la
classificazione binaria sostituita il 2026-12-10.

| Risultato | Numero misurato (fonte) | Livello | Verdetto storico | Confronto con la letteratura / cosa resta aperto |
|---|---|---|---|---|
| Baseline n-gram bidirezionale pesata (α=0,5, cap=5), MLM parola | Test top-1 19,8% [16,5–23,6], top-5 39,9%, macro 13,7% (seed 42, n=479); media 5 seed 21,2% ± 2,5 (`ML_BALANCING_REPORT.md`, `CONTEXT_RECOGNITION_V2_REPORT.md`) | (a) Corroborato — come misura descrittiva di riferimento | GO (nuovo riferimento) | È una regolarità distribuzionale misurata e stabile, non un'interpretazione linguistica. Non corrobora alcuna lettura: dice solo quanto i segni sono prevedibili dal contesto immediato. Resta il riferimento descrittivo. |
| Baseline n-gram non pesata, riga, tavoletta | Parola 18,6%, riga 20,0%, tavoletta 19,2% (seed 42, n=479) (`ML_REPORT.md`, `ML_ROW_REPORT.md`, `ML_TABLET_REPORT.md`) | (a) Corroborato — come misure | Testate-negative | Le differenze tra le tre scale sono dentro il rumore da seed (top-1 pesato 15,7–27,4% tra seed, `KN_SEED_REPORT.md`). Non provano che il contesto oltre la parola non esista, solo che con questi dati non aggiunge informazione predittiva misurabile. |
| Transformer MLM (2 strati, d=64) | Test top-1 12,3% [9,7–15,6], top-5 30,9%, perplessità 59,9 (seed 42); 13,0% ± 1,9 (5 seed) (`ML_REPORT.md`, `SERIOUS_FIX_REPORT.md`) | (c) Non supportato — come predittore di segni | NO-GO | Sta sotto la baseline in tutti i seed; train 86% contro val ~15% (overfitting). Non prova che un Transformer non possa funzionare in assoluto: prova che con 1.326 parole e 802 hapax su 962 non funziona. |
| Transformer con focal loss | Migliore γ=1,0: test top-1 9,0% (`ML_BALANCING_REPORT.md`) | (c) Non supportato | NO-GO | Peggio del Transformer non pesato. La focal loss non compensa la scarsità dei dati. |
| Trasferimento dalla Lineare B (DAMOS) | Fine-tuned top-1 13,9% ± 2,5 contro baseline 21,2% ± 2,8 (Δ −7,3); zero-shot 2,4% (`SERIOUS_FIX_REPORT.md`) | (c) Non supportato — come trasferimento | NO-GO | Il pretraining impara il greco miceneo (val LB top-1 36,5%), ma i trigrammi del test LA presenti in LB sono 6,5% contro 26,9% nel train LA. Il ponte verificato (54 segni condivisi univoci, da `signs_db.json` campo `lb`) è troppo stretto. Non prova che le due scritture non siano imparentate: prova che il lessico greco non trasferisce alle parole minoiche. |
| Embedding da matrice (SVD k=32) per tipo e glossa | 100,0% su tipo e glossa (`MATRIX_REDESIGN_REPORT.md`) | (c) Non supportato — invalido come prova (leakage) | NON VALUTABILE (leakage) | L'embedding è un'impronta dell'identità del segno; tipo e glossa sono funzioni deterministiche dell'identità. Il 100% è la mappa segno → tipo/glossa, non un modello. Non va citato come accuratezza, mai. |
| Sign-type v4 (filtro deterministico + NB solo-ambigue) | Solo-ambigue 91,53% ± 0,93, bilanciata 87,60% ± 3,37, richiamo logogramma 83,36% ± 6,38, globale 95,00% ± 0,52 (40,5% deterministico per costruzione); validazione indipendente kaphtor 88,33% solo-ambigue, richiamo logo 94,12% (n=102), SigLA live 89,40% (feature degradate) (`SIGN_TYPE_V4_REPORT.md`, `ML_CONTINUATION_REPORT.md`) | (a) Corroborato — come classificatore ausiliario del tipo | GO, integrato | Il tipo è noto per mappa deterministica (GORILA / `signs_db.json`); il modello è corroborato dall'accordo con fonti indipendenti e dalla stabilità su 5–10 seed. Resta un aiuto, non un riconoscimento: non predice glosse, non identifica logogrammi, alpha 0,1 fragile (7/10 seed), n logogrammi di test piccoli (~32/seed). La globale 95,00% non è l'accuratezza del modello e va sempre accompagnata dall'avvertenza. |
| Feature distribuzionali, livello A (tipo) | 76,1% ± 1,9 → 79,8% ± 1,1, Δ +3,68 ± 0,79, 5/5 seed, tutto dagli n-grammi in parola (`ALGORITHM_V3_REPORT.md`) | (b) Compatibile ma non provato — come miglioramento del modello | GO (livello A) | Guadagno stabile internamente, ma su frazione e lacuna, non sui logogrammi (richiamo 60,3% → 56,7%, in calo). Il suo successore v4, con il filtro deterministico, è di livello (a). |
| Livello B (glossa dal contesto) | Test top-1 48,4% [32,0–65,2] ma val 25,0%; con feature distribuzionali 44,9% ± 10,4; con campi voce 32,0% ± 8,9 (`LOGOGRAMS_REPORT.md`, `ALGORITHM_V3_REPORT.md`, `MATRIX_REDESIGN_REPORT.md`) | (c) Non supportato / inconcludente | NON VALUTABILE + NO-GO | Test n=31 per seed, val e test discordi. Le glosse sono convenzionali latine da Lineare B (GORILA), non parole minoiche: il modello non può provarle né smentirle con questi dati. Servirebbero ~100 logogrammi in test per seed. |
| D6 / D6' (rilevatore deterministico logogrammi) | D6' held-out P 26,8% ± 6,7, R 54,7% ± 7,8, F1 35,8% ± 7,4; in-sample P 28,6%, R 55,9% (`SIGN_TYPE_V4_REPORT.md`, `D6_PRECISION_REPORT.md`) | (c) Non supportato — come funzionalità di rilevazione | GO debole (v4), poi rimosso | ~3 falsi allarmi su 4. Rimosso da UI e API il 2026-12-10 (`FALSE_POSITIVES_CLARIFICATION.md`). Come diagnostica resta compatibile con i dati, ma non è una rilevazione. Il cancello per un ritorno è P held-out ≥ 50% e F1 ≥ D6'+2,0 e richiamo non −10, con decisione esplicita di Vincenzo. |
| D6-matrice (quantità più avanti nella stessa voce) | Held-out P 27,5% ± 5,6, R 65,2% ± 7,8, F1 38,5% ± 6,7 (ΔF1 +2,7 ± 3,2, ΔR +10,5) (`MATRIX_REDESIGN_REPORT.md`) | (b) Compatibile ma non provato — come diagnostica | GO debole, non integrata | Recupera 29 logogrammi con quantità non adiacente: è la quantità come campo di chiusura della voce, una struttura reale delle tavolette amministrative (GORILA). Ma la precisione resta ~27%: stessa classe di problema di D6'. Non integrata. |
| Prior di contesto e prior di merce | Beta scelto su val = 0,0 in tutti i 5 seed (contesto) e in 4–5 seed su 5 (merce) (`CONTEXT_RECOGNITION_REPORT.md`, `CONTEXT_RECOGNITION_V2_REPORT.md`) | (c) Non supportato | NO-GO | Il contesto d'uso, come definito da criteri strutturali, non aggiunge informazione predittiva misurabile. Non prova che il contesto non conti in assoluto: prova che, con queste definizioni e questi dati, non aiuta il modello. |
| Aumento dati dal confronto incrociato | Baseline top-1 21,24% → 21,66% (Δ +0,42 ± 1,11) (`ALGORITHM_V3_REPORT.md`) | (c) Non supportato | NO-GO | Solo 7 tavolette solo-in-fonte con sequenze len≥2, 0 segni nuovi. Le fonti (kaphtor, SigLA) confermano le letture, ma non aggiungono dati di training. |
| Rilevatore binario logogrammi (NB) | P 22,1% ± 5,4, R 53,0% ± 11,6, F1 30,9% ± 6,8 (`CONTEXT_RECOGNITION_V2_REPORT.md`) | (c) Non supportato — come modello; (b) come diagnostica | NO-GO come modello, SÌ come diagnostica | ~4 falsi allarmi su 5. Come diagnostica indica dove guardare, non cosa è un logogramma. |
| Nuovo ML: rilevamento anomalie strutturali (kNN k=5) | AUC ku-ro 0,954–0,964, Jaccard top-50 0,66–0,69, ma precisione@20 0,20 (0,10 senza feature qty/totale) contro soglia 0,30 (`NEW_ML_REPORT.md`) | (b) Compatibile ma non provato — come elenco di controllo | NO-GO | L'AUC alta è un confondimento con la lunghezza delle pagine (togliendo qty/totale l'AUC resta 0,909). Top-20: 4 discrepanze note + 16 candidate nuove non verificate (PH11, HT31, HT27B, HT14, TY2, HT40, ARKH3B, HT92, HT62+73, HT93A, MA4A, HT105, HT15, ZAZB3, HT27A, HT21) come elenco di controllo per la revisione esterna, non come risultato. Controllo kaphtor P@20 0,00. |
| Nuovo ML: clustering tavolette (k-means k=5) | ARI bootstrap 0,902, ma gruppi = classi di lunghezza (`NEW_ML_REPORT.md`) | (c) Non supportato — come categorie amministrative | NO-GO | Stabile ma banale: trova la lunghezza, non categorie. Non prova che non esistano categorie amministrative: prova che il clustering su queste feature non le trova. |
| Analisi KN (perché KN è a 0%) | 17 parole KN di test tutte hapax, 0 identiche a parole di train, 0% trigrammi visti; aggregato non-42 9/131 = 6,9% (`KN_ANALYSIS.md`, `KN_SEED_REPORT.md`) | (a) Corroborato — come diagnosi descrittiva | Analisi, non modello | Il meccanismo misurato (parole e contesti tutti nuovi) è un fatto del corpus, stabile su più seed. Non prova una differenza linguistica di Knossos: KN è un sito minuscolo (56 tavolette, 60 parole). |
| Audit logogrammi (glosse convenzionali) | GRA 66, VIN 65, VIR 38, OLIV 27, OLE 26, A120B 0; 222 unità (`LOGOGRAMS_REPORT.md`) | (a) Corroborato — come inventario | Audit | Glosse convenzionali latine da Lineare B (GORILA), non parole decifrate. Conteggi verificati sul corpus; NI/FIC=AB030 non verificata ed esclusa. |
| Riconoscimento contestuale (per contesto) | PAGINA_TOTALE 44,0% ± 9,2 (artefatto ku-ro), senza formula 21,2% ± 8,4 = globale; ROUNDEL_W 8,4% ± 6,1 (`CONTEXT_RECOGNITION_REPORT.md`, `CONTEXT_RECOGNITION_V2_REPORT.md`) | (a) Corroborato — come misura negativa | NO-GO (prior) | Il 44,0% è la parola formulaica `ku-ro` ripetuta, indovinata al 100% in tutti i seed: tolta la formula, il contesto amministrativo non aiuta. "Commerciale" e "religioso" non definibili dai dati. |
| Alpha 0,1 e temperatura per tipo | Alpha scelto in 7/10 seed; temperatura per tipo ECE 0,0443 → 0,0134 ma richiamo logo 83,36% → 10,60% (`ML_CONTINUATION_REPORT.md`) | (b) Compatibile ma non provato (alpha); (c) Non supportato (temperatura per tipo) | NO-GO | Alpha 0,1 confermato ma fragile. La temperatura per tipo è uno spostamento di soglia verso la classe maggioritaria, non una calibrazione: da non integrare. |

## 3. Cosa cambia per il sito

Niente di integrato cambia. Il tipo di segno v4 resta l'unico ML nel
sito (livello (a), con avvertenze). D6' resta rimosso. I risultati di
livello (c) restano archiviati nei report come risultati negativi
documentati — non vanno scartati, perché dicono a chi verrà dopo cosa
è stato provato e perché non ha funzionato con questi dati. I risultati
di livello (b) restano diagnostiche o ipotesi marcate, mai funzionalità
di riconoscimento.

## 4. Regola d'oro, da qui in poi

Nessun risultato ML si presenta come "giusto" o "sbagliato" nel merito
linguistico. Si presenta con: il numero misurato, la numerosità,
l'intervallo, la stabilità su più seed, il confronto con GORILA e con
le fonti indipendenti, e la frase che dice che cosa mancherebbe per
provarlo. La classificazione binaria GO / NO-GO è abbandonata il
2026-12-10, su correzione di Vincenzo.
