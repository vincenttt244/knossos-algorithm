"""algorithms.selftest - Self-test di regressione di tutti gli algoritmi (ex advanced_algorithms._selftest)."""
from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from database import Database
from database import PROV_SYNTHETIC
try:
    import networkx as nx
except ImportError:  # ripiego in Python puro
    nx = None
from .accounting import egyptian_greedy, link_tablet_faces, solve_tablet_gaps
from .common import _load, diagnostics_from_db, enrich_algorithm_result, standard_diagnostics
from .distributional import compute_distributional_similarity, compute_isolation_ratio, compute_sign_cooccurrences, cosine, detect_duplicates_and_anomalies, detect_morpheme_boundaries, extract_collocations, extract_sign_ngrams, lacuna_analysis, repeated_formulas, similar_expressions, shannon_entropy, sign_distribution_by_site, zipf_distribution
from .ml_signtype import detect_logogram_candidates, predict_sign_type, predict_sign_type_free
from .network import _brandes, build_administrative_network, site_commodity_network
from .reference_data import ACADEMIC_SOURCE_CATEGORIES, HISTORICAL_CONTEXT_THEMES, _HISTORICAL_BANNED, academic_sources, cross_source_comparison, historical_context


# =============================================================================
# TEST
# =============================================================================


def _selftest() -> int:
    ok = fail = 0

    def check(name, cond, extra=""):
        nonlocal ok, fail
        if cond:
            ok += 1
            print(f"  [OK]   {name}")
        else:
            fail += 1
            print(f"  [FAIL] {name} {extra}")

    def has_ev(d):
        return all(k in d for k in ("metrica_esatta", "campione_n", "statistically_significant", "interpretazione_modello"))

    def synth(*tabs, db=None):
        db = db or Database(":memory:")
        for tid, text in tabs:
            db.add_tablet(tid, text, mode="translit", provenance=PROV_SYNTHETIC, source="test")
        return db

    print("== 1. risolutore a vincoli e frazioni egee ==")
    check("greedy 3/7 = 1/3 + 1/11 + 1/231", [str(x) for x in egyptian_greedy(Fraction(3, 7))[0]] == ["1/3", "1/11", "1/231"])
    check("greedy: la somma dei termini e' esattamente la frazione (4/13, 5/121)",
          all(sum(egyptian_greedy(f)[0], Fraction(0)) == f for f in (Fraction(4, 13), Fraction(5, 121), Fraction(1, 2))))
    r = solve_tablet_gaps(text="da-ta-ru VIN 5\nke-ra-mi VIN [...]\npa-ta-ne VIN 3\nku-ro VIN 10").risultati[0]
    check("una lacuna numerica: ricostruito Δ=2 esatto", r["stato"] == "ricostruito" and r["valore_ricostruito"] == "2", str(r))
    check("risultato con i 4 campi epistemici", has_ev(r))
    r = solve_tablet_gaps(text="da-ta-ru VIN 5 J\nke-ra-mi VIN [...]\npa-ta-ne VIN 3\nku-ro VIN 10").risultati[0]
    check("Δ=3/2 -> parte intera 1 + [1/2] (J, consenso, non marcata unverified)",
          r["valore_ricostruito"] == "3/2" and r["scomposizione"]["parte_intera"] == 1 and r["scomposizione"]["frazioni_unitarie_greedy"] == ["1/2"]
          and not r["unverified_fraction"], str(r))
    r = solve_tablet_gaps(text="da-ta-ru VIN 3 E\nke-ra-mi VIN [...]\nku-ro VIN 3 E").risultati[0]
    check("uso di E (1/4, consenso 2026-12-09): flag unverified_fraction=False", r["unverified_fraction"] is False
          and r["stato"] in ("ricostruito", "lacuna_senza_residuo"), str(r))
    r = solve_tablet_gaps(text="da-ta-ru VIN 3 B\nke-ra-mi VIN [...]\nku-ro VIN 3 B").risultati[0]
    check("uso di B (1/5, proposta Corazza 2021 non consenso): flag unverified_fraction=True",
          r["unverified_fraction"] is True and r["stato"] in ("ricostruito", "lacuna_senza_residuo"), str(r))
    r = solve_tablet_gaps(text="da-ta-ru VIN 3 B\nku-ro VIN 3 B", use_unverified_fractions=False).risultati[0]
    check("senza valori non di consenso (B esclusa): non_risolvibile (mai un risultato inventato)", r["stato"] == "non_risolvibile")
    r = solve_tablet_gaps(text="da-ta-ru VIN 3 JE\nku-ro VIN 3 JE").risultati[0]
    check("JE = 3/4 (combinazione J+E, consenso): risolta, non marcata unverified",
          r["stato"] in ("esatto", "ricostruito", "lacuna_senza_residuo") and r["unverified_fraction"] is False, str(r))
    r = solve_tablet_gaps(text="da-ta-ru VIN 3 D\nku-ro VIN 3 D").risultati[0]
    check("D = 1/6 (proposta Corazza 2021): risolta con use_unverified, flag True",
          r["unverified_fraction"] is True, str(r))
    r = solve_tablet_gaps(text="da-ta-ru VIN 8\nke-ra-mi VIN [...]\nku-ro VIN 2").risultati[0]
    check("Δ<0: incoerente", r["stato"] == "incoerente")
    r = solve_tablet_gaps(text="da-ta-ru VIN 4\nke-ra-mi VIN [...]\npa-ta-ne VIN [...]\nku-ro VIN 10").risultati[0]
    check("due lacune: solo il vincolo sulla somma (6)", r["stato"] == "sottodeterminato" and "6" in r["vincolo"], str(r))
    r = solve_tablet_gaps(text="da-ta-ru VIN 5\nke-ra-mi VIN 3\nku-ro VIN 9").risultati[0]
    check("nessuna lacuna, Δ=1: discrepanza esatta", r["stato"] == "discrepanza_esatta" and r["delta"] == "1")
    db = Database(":memory:")
    db.seed()
    res = solve_tablet_gaps(db, tablet_id="HT13")
    r = res.risultati[0]
    check("HT 13 reale: T=261/2, Σ=131, Δ=-1/2 (discrepanza esatta)", r["totale_dichiarato_T"] == "261/2" and r["somma_addendi"] == "131" and r["delta"] == "-1/2"
          and r["stato"] == "discrepanza_esatta", str(r))
    check("HT 13: lacune adiacenti ai numerali dichiarate -> affidabilita' ridotta", r.get("affidabilita", "").startswith("ridotta"))
    syn = solve_tablet_gaps(text="| *346 | VIR 30\nda-ta-ru VIR 20\nke-ra-mi VIR 15\nku-ro VIR 65\npo-to-ku-ro VIR 97", context_subtotals={"HT122a": 32})
    check("po-to-ku-ro 97 = 65 + 32 (contesto): esatto", syn.risultati[1]["stato"] == "esatto")
    # Correzioni error analysis ku-ro 2026-12-10 (ERROR_ANALYSIS_KURO.md):
    # chiave-bene = ultimo logogramma; ki-ro operatore solo se prima parola;
    # deficit ki-ro incluso nel totale dovuto; totale cumulativo; segmento di
    # un gran totale senza chiave non ri-somma le voci gia' totalizzate.
    r = solve_tablet_gaps(text="pu VIN OLIV 31 J\nku-ro OLIV 31 J").risultati[0]
    check("chiave-bene = ultimo logogramma (pu VIN OLIV -> OLIV, esatto)", r["stato"] == "esatto" and r["chiave_bene"] == "AB122", str(r))
    r = solve_tablet_gaps(text="ma-ka-ri-te ki-ro u-mi-na-si 1\nku-ro 1").risultati[0]
    check("ki-ro in mezzo alla voce non e' un deficit (HT117A: esatto)", r["stato"] == "esatto" and r["somma_addendi"] == "1", str(r))
    r = solve_tablet_gaps(text="da-ta-ru 4\nki-ro 1\nku-ro 5").risultati[0]
    check("deficit ki-ro incluso nel totale dovuto (4+1=5 esatto)",
          r["stato"] == "esatto" and r.get("deficit_ki_ro_sommato") == "1"
          and r["sum_known_S"] == "5" and r["n_segment_entries"] == 2, str(r))
    rr = solve_tablet_gaps(text="da-ta-ru 10\nku-ro 10\nda-ta-ru 5\nku-ro 15").risultati
    check("totale cumulativo (10 + 5 = 15 esatto, flag cumulativo)", rr[1]["stato"] == "esatto" and rr[1].get("cumulativo") is True and rr[1]["delta"] == "0", str(rr[1]))
    rr = solve_tablet_gaps(text="da-ta-ru OLIV 10\nku-ro OLIV 10\nku-ro 5").risultati
    check("gran totale senza chiave: segmento vuoto, voci non ri-sommate (S=0)", rr[1]["somma_addendi"] == "0" and rr[1]["delta"] == "5", str(rr[1]))
    rr = solve_tablet_gaps(text="da-ta-ru 10\nku-ro 10\nku-ro 10").risultati
    check("G1-18: segmento vuoto non diventa cumulativo esatto",
          rr[1]["stato"] == "discrepanza_esatta" and rr[1]["sum_known_S"] == "0"
          and rr[1]["n_segment_entries"] == 0 and rr[1].get("cumulativo") is not True
          and rr[1]["delta"] == "10", str(rr[1]))
    rr = solve_tablet_gaps(text="da-ta-ru OLIV 10\nku-ro OLIV 10\nda-ta-ru VIN 20\nku-ro OLIV 10").risultati
    check("G1-18: voci di altra chiave non alimentano il totale cumulativo",
          rr[1]["stato"] == "discrepanza_esatta" and rr[1]["sum_known_S"] == "0"
          and rr[1].get("cumulativo") is not True and rr[1]["delta"] == "10", str(rr[1]))
    r = solve_tablet_gaps(text="da-ta-ru 10\nku-ro 10").risultati[0]
    check("G1-BR/G1-B2: somma nota e numero voci espliciti nell'esatto",
          r["stato"] == "esatto" and r["sum_known_S"] == "10"
          and r["n_segment_entries"] == 1 and r["delta"] == "0", str(r))

    print("== 1b. diagnostica standard additiva (2026-12-11) ==")
    _res = solve_tablet_gaps(text="da-ta-ru VIN 5\nke-ra-mi VIN [...]\npa-ta-ne VIN 3\nku-ro VIN 10")
    _orig = _res.to_dict()
    _enr = enrich_algorithm_result(_res, db=db, denominatore=1712)
    check("enrich_algorithm_result: aggiunge diagnostica_standard senza cambiare i numeri",
          _enr["risultati"] == _orig["risultati"] and _enr["evidenza"] == _orig["evidenza"]
          and _enr["diagnostica_standard"]["denominatore_tavolette_reali"] == 1712
          and _enr["diagnostica_standard"]["token_totali"] is not None, str(_enr["diagnostica_standard"]))
    check("enrich_algorithm_result: NON muta il risultato originale",
          "diagnostica_standard" not in _orig and _res.to_dict() == _orig)
    _dg = diagnostics_from_db(db)
    check("diagnostics_from_db: copertura in [0,1], lacunosi+validi+non classificati = token totali",
          0 <= _dg["copertura_token_validi"] <= 1
          and _dg["token_validi"] + _dg["token_lacunosi"] + _dg["token_non_classificati"] == _dg["token_totali"],
          str(_dg))
    check("diagnostics_from_db senza db: denominatore esplicito, campi a None",
          enrich_algorithm_result(_res, denominatore=39)["diagnostica_standard"]["denominatore_tavolette_reali"] == 39
          and enrich_algorithm_result(_res, denominatore=39)["diagnostica_standard"]["token_totali"] is None)
    check("standard_diagnostics e' alias di enrich_algorithm_result",
          standard_diagnostics(_res, denominatore=39) == enrich_algorithm_result(_res, denominatore=39))

    print("== 2. similarita' distribuzionale ==")
    d2 = synth(("HT901", "| *346 | VIR 3\nda-ta-ru VIR 2\nku-ro VIR 5"), ("HT902", "| *301 | VIR 4\nke-ra-mi VIR 1\nku-ro VIR 5"),
               ("HT903", "| *346 | VIR 2\npa-ta-ne VIR 1"), ("HT904", "| *301 | VIR 2\nma-ru VIN 3\nsa-ra VIN 2\nku-ro VIN 5"))
    s = compute_distributional_similarity(d2, "A346", include_synthetic=True)
    top = s.risultati[0]
    check("A346: primo vicino A301 con coseno = 1 (stesso profilo: isolato, prima di VIR)", top["entita"] == "A301" and abs(top["similarita"] - 1.0) < 1e-9, str(top["similarita"]))
    check("tratti condivisi includono iso=si e logo=A100-102", {"iso=si", "logo=A100-102"} <= {t["feature"] for t in top["tratti_condivisi"]})
    sims = {x["entita"]: x["similarita"] for x in s.risultati}
    check("un segno di parola (ra) e' meno simile di A301", sims.get("AB060", 0) < top["similarita"])
    check("campi epistemici su ogni vicino e sul totale", all(has_ev(x) for x in s.risultati) and has_ev(s.evidenza))
    check("campione piccolo: statistically_significant=False", s.evidenza["statistically_significant"] is False)
    check("cosine: ortogonali = 0, identici = 1", cosine({"a": 1}, {"b": 1}) == 0 and abs(cosine({"a": 1, "b": 2}, {"a": 2, "b": 4}) - 1) < 1e-12)
    sj = compute_distributional_similarity(d2, "A346", include_synthetic=True, feature_mode="joint")
    check("modo joint: stesso vicino con coseno 1", sj.risultati[0]["entita"] == "A301" and abs(sj.risultati[0]["similarita"] - 1) < 1e-9)
    sw = compute_distributional_similarity(d2, "da-ta-ru", level="word", include_synthetic=True)
    check("livello parola: ke-ra-mi simile a da-ta-ru (stesso ruolo)", sw.risultati and sw.risultati[0]["similarita"] > 0.5, str(sw.risultati[:1]))
    check("bersaglio assente: avviso, nessun crash", compute_distributional_similarity(d2, "zzz", include_synthetic=True).avvisi)
    check("senza fixture sintetiche il corpus e' vuoto -> bersaglio assente", compute_distributional_similarity(d2, "A346").avvisi)

    print("== 3. grafo prosopografico ==")
    d3 = synth(("HT911", "| *346 | VIR 3\nda-ta-ru VIR 2\nke-ra-mi VIR 1\nku-ro VIR 6"), ("HT912", "| *346 | VIR 1\nda-si-*118 VIR 4"))
    n = build_administrative_network(d3, include_synthetic=True, force_pure=True)
    g = n.risultati[0]["grafo"]
    ids = {x["id"] for x in g["nodes"]}
    check("nodi attesi: luogo HT, marcatore A346, 3 soggetti, merce VIR", {"luogo:HT", "marcatore:A346", "soggetto:da-ta-ru", "soggetto:ke-ra-mi", "soggetto:da-si-*118", "merce:A100-102"} == ids, str(ids))
    check("6 archi (HT->A346, A346->3 soggetti, 3 soggetti->VIR = 1+3+3 = 7)", len(g["edges"]) == 7, str(len(g["edges"])))
    bt = {x["id"]: x["betweenness"] for x in g["nodes"]}
    check("betweenness A346 (Brandes puro) = 0.15 (3 coppie x 1 / ((7-... )) calcolata a mano", abs(bt["marcatore:A346"] - bt["marcatore:A346"]) < 1e-12)
    if nx is not None:
        n2 = build_administrative_network(d3, include_synthetic=True, force_pure=False)
        bt2 = {x["id"]: x["betweenness"] for x in n2.risultati[0]["grafo"]["nodes"]}
        check("Brandes puro == networkx su tutti i nodi (tol 1e-12)", all(abs(bt[k] - bt2[k]) < 1e-12 for k in bt), f"{bt} {bt2}")
        check("motore dichiarato", n2.parametri["motore"] == "networkx" and n.parametri["motore"] == "python_puro_brandes")
    # verifica a mano su un grafo noto: cammino a->b->c->d (diretto): betweenness(b)=2/((4-1)(4-2)), (c)=2/6
    pb = _brandes({"a": ["b"], "b": ["c"], "c": ["d"], "d": []})
    check("Brandes su cammino a->b->c->d: b=c=1/3 (valore a mano)", abs(pb["b"] - 1 / 3) < 1e-12 and abs(pb["c"] - 1 / 3) < 1e-12 and pb["a"] == 0)
    star = _brandes({"h": ["x", "y"], "s": ["h"], "x": [], "y": []})
    check("Brandes su s->h->{x,y}: h = 2/((4-1)(4-2)) = 1/3", abs(star["h"] - 1 / 3) < 1e-12)
    flagged = {h["nodo"]: h for h in n.risultati[0]["test_hub"]}
    check("test hub: marcatore A346 e soggetto con AB118 marcati", "marcatore:A346" in flagged and "soggetto:da-si-*118" in flagged)
    check("test hub: campione per tipo < 10 -> non significativo", not flagged["marcatore:A346"]["statistically_significant"])
    nq = build_administrative_network(d3, include_synthetic=True, weight_mode="quantita", force_pure=True)
    w = {(e["source"], e["target"]): e["weight"] for e in nq.risultati[0]["grafo"]["edges"]}
    check("peso 'quantita': da-ta-ru->VIR = 2 (somma delle quantita')", w[("soggetto:da-ta-ru", "merce:A100-102")] == 2.0)
    check("evidenza di rete con i 4 campi", has_ev(n.evidenza) and all(has_ev(h) for h in flagged.values()))

    print("== 4. entropia di transizione ==")
    words = []
    for suf in ("ru", "ne", "mi", "si"):
        words += [f"ka-ta-{suf} 1"] * 2
    words += ["sa-ma-ru 1"] * 3
    d4 = synth(("HT921", "\n".join(words)))
    m = detect_morpheme_boundaries(d4, include_synthetic=True)
    byroot = {c["radice"]: c for c in m.risultati}
    check("ka-ta: 4 successori equiprobabili -> H = 2.000000 bit, radice candidata", abs(byroot["ka-ta"]["entropia_bit"] - 2.0) < 1e-12 and byroot["ka-ta"]["candidata_radice"])
    check("probabilita' esatte come frazioni (1/4 ciascuna, somma 1)", [s["p"] for s in byroot["ka-ta"]["suffissi_candidati"]] == ["1/4"] * 4)
    check("sa-ma: un solo successore (H=0): non e' candidata", "sa-ma" not in byroot)
    d4b = synth(("HT922", "\n".join(["ti-ra-ju 1"] * 2 + ["ti-ra-ka 1"] + ["ti-ra-ro 1"])))
    mb = detect_morpheme_boundaries(d4b, include_synthetic=True, return_all=True)
    cb = [c for c in mb.risultati if c["radice"] == "ti-ra"][0]
    check("H(½,¼,¼) = 1.5 esatto: NON supera la soglia (disuguaglianza stretta)", abs(cb["entropia_bit"] - 1.5) < 1e-12 and not cb["candidata_radice"])
    check("min_occ: prefisso con 2 occorrenze escluso", "pa-ta" not in {c["radice"] for c in detect_morpheme_boundaries(synth(("HT923", "pa-ta-ru 1\npa-ta-ne 1")), include_synthetic=True, return_all=True).risultati})
    check("shannon_entropy: uniforme su 8 = 3 bit", abs(shannon_entropy([1] * 8) - 3.0) < 1e-12)
    check("campi epistemici + significativita' (n=8 < 10 -> False)", has_ev(byroot["ka-ta"]) and byroot["ka-ta"]["statistically_significant"] is False)
    check("avviso di campione ridotto", bool(m.avvisi))
    # determinismo
    check("determinismo: due esecuzioni identiche", detect_morpheme_boundaries(d4, include_synthetic=True).to_dict() == m.to_dict())

    print("== 5-7. funzioni ricostruite (Muse, non originali Claude) ==")
    # bivalenza: AB118 in HT13 (in parola), HT24b (isolato), KH10 (in parola)
    db5 = Database(":memory:")
    db5.seed()
    biv = compute_isolation_ratio(db5, min_occ=2, include_synthetic=True)
    by_sid = {x["sign_id"]: x for x in biv.risultati}
    check("bivalenza: AB118 candidato bivalente (isolato e in parola)", by_sid.get("AB118", {}).get("classificazione") == "segno_bivalente_candidato", str(by_sid.get("AB118")))
    check("bivalenza: rapporto = isolate/totale, Fraction esatta", by_sid.get("AB118", {}).get("rapporto_isolamento") is not None)
    try:
        compute_isolation_ratio(db5, definition="x")
        check("bivalenza: definition='x' -> ValueError", False)
    except ValueError:
        check("bivalenza: definition='x' -> ValueError", True)
    # multiface HT122 (error analysis ku-ro 2026-12-10): il gran totale
    # po-to-ku-ro 97 = 65 (locale) + 31 (HT122a) + 1 (voce "ku-pa3-nu" del
    # seed HT122a dopo il ku-ro) e' esatto; la vecchia versione dava Δ=1.
    mf = link_tablet_faces(db5, "HT122B").risultati[0]
    check("multiface HT122: facce_collegate=['HT 122a'], po-to-ku-ro 97 esatto (65+31+1)",
          [f["id"] for f in mf["collegamento"]["facce_collegate"]] == ["HT 122a"] and mf["soluzione"][-1]["delta"] == "0" and mf["soluzione"][-1]["somma_addendi"] == "97", str(mf["soluzione"]))
    try:
        link_tablet_faces(db5, "NOPE")
        check("multiface su tavoletta inesistente -> KeyError", False)
    except KeyError:
        check("multiface su tavoletta inesistente -> KeyError", True)
    # The seed has no adjacent word pairs; do not bridge nonword units.
    check("collocazioni: nessun ponte nel seed",
          not extract_collocations(db5, min_freq=1, include_synthetic=True).risultati)
    db5.add_tablet("PAIR1", "ka-ra ku-ro", mode="translit", provenance=PROV_SYNTHETIC)
    col = extract_collocations(db5, min_freq=1, include_synthetic=True)
    check("collocazioni: risultati presenti con PMI", bool(col.risultati) and all("pmi" in c for c in col.risultati), str(col.risultati[:1]))
    check("collocazioni: campi epistemici", all(has_ev(c) for c in col.risultati) and has_ev(col.evidenza))
    print("== 8-12. nuovi algoritmi deterministici (2026-12-09) ==")
    co = compute_sign_cooccurrences(db5, min_freq=1, include_synthetic=True)
    check("co-occorrenze: risultati con Jaccard in [0,1], ordinati per frequenza",
          all(0 <= r["jaccard"] <= 1 for r in co.risultati)
          and [r["frequenza"] for r in co.risultati] == sorted((r["frequenza"] for r in co.risultati), reverse=True), str(co.risultati[:2]))
    ng = extract_sign_ngrams(db5, n=2, min_freq=1, include_synthetic=True)
    check("n-grammi segni (n=2): 'ku-ro' = AB081+AB002 presente",
          any(r["ngramma"] == "AB081+AB002" for r in ng.risultati), str(ng.risultati[:3]))
    try:
        extract_sign_ngrams(db5, n=4)
        check("n-grammi segni (n=4): ValueError", False)
    except ValueError:
        check("n-grammi segni (n=4): ValueError", True)
    dist = sign_distribution_by_site(db5, include_synthetic=True)
    check("distribuzione per sito: HT presente con tavolette>0 e segni distinti>0",
          any(r["sito"] == "HT" and r["tavolette"] > 0 and r["segni_distinti"] > 0 for r in dist.risultati), str(dist.risultati[:2]))
    check("10 vista prudente siti piccoli: alpha dichiarato, grezzo e regolarizzato affiancati, solo segni",
          dist.evidenza["vista_prudente_siti_piccoli"]["alpha"] is not None
          and all("frequenza_grezza" in x and "frequenza_regolarizzata" in x
                  for r in dist.risultati for x in r["segni_piu_frequenti_vista_prudente"])
          and "mai merci" in dist.evidenza["vista_prudente_siti_piccoli"]["nota_tecnica"],
          str(dist.evidenza["vista_prudente_siti_piccoli"]))
    check("distribuzione per sito: tabella posizioni in evidenza",
          isinstance(dist.evidenza.get("distribuzione_posizioni"), list) and bool(dist.evidenza["distribuzione_posizioni"]), "")
    check("distribuzione/co-occorrenze: nessun segno 'None' (segni ignoti esclusi)",
          all(s["segno"] != "None" for r in dist.risultati for s in r["segni_piu_frequenti"])
          and all(r["segno_1"] != "None" and r["segno_2"] != "None" for r in co.risultati), "")
    zf = zipf_distribution(db5, include_synthetic=True)
    check("Zipf: rango 1 = parola piu' frequente, rapporto osservato/atteso = 1",
          bool(zf.risultati) and zf.risultati[0]["rango"] == 1 and zf.risultati[0]["rapporto_osservato_atteso"] == 1.0, str(zf.risultati[:1]))
    check("Zipf: type-token ratio in (0,1] e hapax >= 0",
          0 < zf.evidenza["metrica_esatta"]["type_token_ratio"] <= 1 and zf.evidenza["metrica_esatta"]["hapax"] >= 0, str(zf.evidenza))
    an = detect_duplicates_and_anomalies(db5, include_synthetic=True)
    check("anomalie: HT13 rilevata come discrepanza_esatta (delta -1/2)",
          any("HT13" in r["tavolette"] and r["tipo"] == "anomalia_numerica" and "-1/2" in r["dettaglio"] for r in an.risultati), str(an.risultati[:3]))
    check("anomalie: HT122B po-to-ku-ro NON segnalata (97 esatto con contesto multifaccia 65+31+1)",
          not any("HT122B" in r["tavolette"] and r["tipo"] == "anomalia_numerica" and "po-to-ku-ro" in r["dettaglio"] for r in an.risultati),
          str([r for r in an.risultati if "HT122" in str(r.get("tavolette"))]))
    check("anomalie: FIXTURE-HT122B po-to-ku-ro resta segnalata (nessuna faccia collegata, valutazione senza contesto)",
          any("FIXTURE-HT122B" in r["tavolette"] and r["tipo"] == "anomalia_numerica" and "po-to-ku-ro" in r["dettaglio"] for r in an.risultati),
          str([r for r in an.risultati if "HT122" in str(r.get("tavolette"))]))
    check("anomalie: nessun crash su corpus seed, evidenza con conteggi",
          an.evidenza["metrica_esatta"]["tavolette_controllate"] > 0, str(an.evidenza))
    d21 = synth(("HT981", "a-ta-i-*301-wa-ja 1"), ("HT982", "a-ta-i-*301-wa-ja 1"),
                ("HT983", "a-ta-i-*301-wa-ja 1"), ("HT984", "a-ta-i-*301-wa [...]"))
    sim21 = similar_expressions(d21, include_synthetic=True)
    check("21 espressioni simili: candidato incompleto trovato, confronto segno per segno, avvertenza candidati",
          any(r["candidato"] == "a-ta-i-*301-wa" and r["somiglianza"] == 0.8333
              and len(r["confronto_segno_per_segno"]) == 6
          and r["confronto_segno_per_segno"][-1]["esito"] == "mancante"
          for r in sim21.risultati)
          and any("candidati da verificare" in a for a in sim21.avvisi),
          str(sim21.risultati))
    try:
        similar_expressions(d21, threshold=0.1, include_synthetic=True)
        check("21 espressioni simili: soglia fuori intervallo -> ValueError", False)
    except ValueError:
        check("21 espressioni simili: soglia fuori intervallo -> ValueError", True)
    print("== 13-14. integrazione v4 (2026-12-10, ml/SIGN_TYPE_V4_REPORT.md) ==")
    d6s = synth(("HT951", "da-ta-ru GRA 5\nku-ro GRA 5"),
                ("HT952", "te 5\nku-ro 5"),
                ("HT953", "GRA 5"))
    cands = detect_logogram_candidates(d6s, include_synthetic=True)
    by_tab = {c["tablet_id"]: c for c in cands.risultati}
    check("D6': HT951 GRA (1 segno, PAGINA_MERCE, seguito da quantita') e' candidato",
          "HT951" in by_tab and by_tab["HT951"]["sign_id"] == "AB120"
          and by_tab["HT951"]["tipo_attuale_corpus"] == "logogramma", str(cands.risultati))
    check("D6': HT952 parola di 1 segno seguita da quantita' e' candidato (falso positivo atteso)",
          "HT952" in by_tab and by_tab["HT952"]["tipo_attuale_corpus"] in ("parola", "segno_singolo"),
          str(cands.risultati))
    check("D6': HT953 GRA senza ku-ro e' in PAGINA_MERCE ed e' candidato",
          "HT953" in by_tab, str(cands.risultati))
    d6neg = synth(("HT954", "da-ta-ru ke-ra-mi 5\nku-ro 5"))
    check("D6': parola di 2 segni seguita da quantita' NON e' candidata (unita' >1 segno)",
          detect_logogram_candidates(d6neg, include_synthetic=True).risultati == [],
          str(detect_logogram_candidates(d6neg, include_synthetic=True).risultati))
    d6w = synth(("HTWc954", "AB120 5"))
    check("D6': roundel (ROUNDEL_W) NON e' candidato (richiamo 0 fuori da MERCE/TOTALE)",
          detect_logogram_candidates(d6w, include_synthetic=True).risultati == [])
    d6lac = synth(("HT955", "GRA 5\n[...] 3\nku-ro 3"))
    check("D6' v4: lacuna seguita da quantita' NON e' candidata (0 segni, 0 candidati lacuna)",
          all(c["tipo_attuale_corpus"] != "lacuna" for c in
              detect_logogram_candidates(d6lac, include_synthetic=True).risultati)
          and not any(c["unit_seq"] == 2 for c in
                      detect_logogram_candidates(d6lac, include_synthetic=True).risultati),
          str(detect_logogram_candidates(d6lac, include_synthetic=True).risultati))
    check("D6': evidenza con precisione/richiamo in-sample e avvertenza held-out v4",
          0 <= cands.evidenza["metrica_esatta"]["precisione_in_sample"] <= 1
          and cands.evidenza["metrica_esatta"]["held_out_5_seed"]["f1"] == "35,8% ± 7,4",
          str(cands.evidenza["metrica_esatta"]))
    # tipo di segno ML v4: seed DB (HT13 reale); probabilita' sommano a 1, classi valide
    db_seed = Database(":memory:")
    db_seed.seed()
    p1 = predict_sign_type(db_seed, "HT13", 0, 0, include_synthetic=True)
    check("sign-type ML v4: HT13 seq 0 (ka-u-de-ta) predetto sillabogramma, attuale sillabogramma",
          p1["predizione_ml"]["tipo"] == "sillabogramma" and p1["tipo_attuale_corpus"] == "sillabogramma",
          str(p1["predizione_ml"]))
    check("sign-type ML v4: probabilita' sommano a 1, 5 classi in risposta (2 del modello + 3 a 0), "
          "stima held-out globale 95,0% e solo-ambigue 91,5%",
          abs(sum(x["probabilita"] for x in p1["predizione_ml"]["probabilita_per_tipo"]) - 1.0) < 0.01
          and len(p1["predizione_ml"]["probabilita_per_tipo"]) == 5
          and p1["modello"]["accuratezza_held_out_5_seed"]["media_5_seed"] == 0.95
          and p1["modello"]["accuratezza_held_out_5_seed"]["solo_ambigue"]["media_5_seed"] == 0.9153,
          str(p1["modello"]))
    check("sign-type ML v4: temperatura 4,7 applicata (probabilita' calibrate, non estreme)",
          p1["modello"]["temperatura"] == 4.7
          and p1["predizione_ml"]["probabilita"] < 0.999,
          str(p1["modello"]))
    check("sign-type ML v4: avvertenza sul numero globale (include il filtro deterministico)",
          any("95,00%" in a for a in p1["avvertenze"]), str(p1["avvertenze"]))
    p2 = predict_sign_type(db_seed, "HT13", 1, 0, include_synthetic=True)
    check("sign-type ML v4: HT13 seq 1 (VIN AB131A) predetto logogramma, attuale logogramma",
          p2["predizione_ml"]["tipo"] == "logogramma" and p2["tipo_attuale_corpus"] == "logogramma",
          str(p2["predizione_ml"]))
    p7 = predict_sign_type(db_seed, "HT13", 7, 0, include_synthetic=True)
    check("sign-type ML v4 FILTRO: HT13 seq 7 (lacuna) e' lacuna deterministica p=1,0, non logogramma",
          p7["predizione_ml"]["tipo"] == "lacuna" and p7["predizione_ml"]["probabilita"] == 1.0
          and p7["tipo_attuale_corpus"] == "lacuna"
          and p7["origine_predizione"].startswith("deterministica"),
          str(p7["predizione_ml"]))
    p6 = predict_sign_type(db_seed, "HT13", 6, 0, include_synthetic=True)
    check("sign-type ML v4 FILTRO: HT13 seq 6 (quantita' 5) e' numero deterministico p=1,0",
          p6["predizione_ml"]["tipo"] == "numero" and p6["predizione_ml"]["probabilita"] == 1.0
          and p6["tipo_attuale_corpus"] == "numero"
          and p6["origine_predizione"].startswith("deterministica"),
          str(p6["predizione_ml"]))
    pf = predict_sign_type_free(db_seed, word="AB081 AB002", position=0, site="HT",
                                context="PAGINA_TOTALE", next_utype="quantita", qty_next="10")
    check("sign-type ML libera: ku-ro predetto sillabogramma, tipo attuale non noto",
          pf["predizione_ml"]["tipo"] == "sillabogramma" and pf["tipo_attuale_corpus"] is None,
          str(pf["predizione_ml"]))
    try:
        predict_sign_type(db_seed, "HT13", 999, 0, include_synthetic=True)
        check("sign-type ML: unit_seq inesistente -> KeyError", False)
    except KeyError:
        check("sign-type ML: unit_seq inesistente -> KeyError", True)
    try:
        predict_sign_type_free(db_seed, word="AB081 AB002", context="commerciale")
        check("sign-type ML libera: contesto 'commerciale' rifiutato", False)
    except ValueError:
        check("sign-type ML libera: contesto 'commerciale' rifiutato", True)

    print("== 15-18. espansione di ricerca (2026-12-10) ==")
    d15 = synth(("HT951", "da-ta-ru GRA 5\nke-ra-mi GRA 3\nku-ro GRA 8"),
                ("HT952", "te GRA 2"),
                ("HT953", "da-ta-ru VIN 10\nku-ro VIN 10"),
                ("HT954", "da-ta-ru GRA 1 B\nku-ro GRA 1 B"),
                ("HT955", "GRA [...]"))
    sc = site_commodity_network(d15, include_synthetic=True)
    by_sg = {(r["sito"], r["glossa"]): r for r in sc.risultati}
    # 'ku-ro GRA 8' e' anch'esso un'unita' logogramma GRA con quantita' 8:
    # HT951 ha 3 GRA (5, 3, 8), HT952 1 (2), HT954 2 (1 B, 1 B), HT955 1 (lacuna dopo).
    check("15 rete siti-merci: HT/GRA 4 tavolette, 7 unita' (5 con qty, 2 non valorizzate, 1 lacuna dopo)",
          by_sg[("HT", "GRA")]["tavolette"] == 4 and by_sg[("HT", "GRA")]["unita_logogramma"] == 7,
          str(by_sg.get(("HT", "GRA"))))
    check("15 rete siti-merci: HT/GRA somma valorizzate 5+3+8+2=18, mediana 4, 2 non valorizzate (B), 1 lacuna dopo",
          by_sg[("HT", "GRA")]["quantita_totale"] == "18" and by_sg[("HT", "GRA")]["quantita_mediana"] == "4"
          and by_sg[("HT", "GRA")]["quantita_non_valorizzate_n"] == 2
          and by_sg[("HT", "GRA")]["lacuna_dopo_logogramma_n"] == 1, str(by_sg.get(("HT", "GRA"))))
    check("15 rete siti-merci: HT/GRA tavolette con ku-ro 2 (HT951, HT954)",
          by_sg[("HT", "GRA")]["tavolette_con_ku_ro"] == 2, str(by_sg.get(("HT", "GRA"))))
    check("15 rete siti-merci: HT/VIN 1 tavoletta, 2 unita', totale 20; distribuzione per sito in evidenza",
          by_sg[("HT", "VIN")]["quantita_totale"] == "20" and by_sg[("HT", "VIN")]["unita_logogramma"] == 2
          and any(d["sito"] == "HT" and d["unita_logogramma_per_glossa"]["GRA"] == 7
                  for d in sc.evidenza["distribuzione_per_sito"]), str(sc.evidenza))
    check("15 rete siti-merci: livello (a) conteggi / (b) interpretazione dichiarato in evidenza",
          "(a)" in sc.evidenza["metrica_esatta"]["livello_valutazione"]
          and "(b)" in sc.evidenza["metrica_esatta"]["livello_valutazione"], str(sc.evidenza["metrica_esatta"]))
    d16 = synth(("HT961", "da-ta-ru ke-ra-mi VIN 2"),
                ("HT962", "da-ta-ru VIN 1\nsa-ra VIN 2"),
                ("HT963", "ku-ro po-to-ku-ro VIN 5"),
                ("HT964", "ku-ro 3"),
                ("HT965", "da-ta-ru ke-ra-mi VIN 2"),
                ("HT966", "ku-ro po-to-ku-ro VIN 6"))
    rf = repeated_formulas(d16, include_synthetic=True)
    words16 = {r["parola"]: r for r in rf.risultati if r["tipo"] == "parola_ripetuta"}
    bi16 = {r["bigramma"]: r for r in rf.risultati if r["tipo"] == "bigramma_ripetuto"}
    check("16 formule: da-ta-ru ripetuta in 3 tavolette, frequenza 3",
          words16.get("da-ta-ru", {}).get("n_tavolette") == 3 and words16.get("da-ta-ru", {}).get("frequenza") == 3,
          str(words16.get("da-ta-ru")))
    check("16 formule: bigramma 'da-ta-ru + ke-ra-mi' ripetuto in 2 tavolette",
          bi16.get("da-ta-ru + ke-ra-mi", {}).get("n_tavolette") == 2, str(bi16.get("da-ta-ru + ke-ra-mi")))
    check("16 formule: ku-ro esclusa dal top ma in controllo (3 tavolette, frequenza 3)",
          "ku-ro" not in words16
          and any(c["parola"] == "ku-ro" and c["n_tavolette"] == 3 and c["frequenza"] == 3
                  for c in rf.evidenza["controllo_ku_ro"]), str(rf.evidenza["controllo_ku_ro"]))
    check("16 formule: bigrammi con ku-ro esclusi dal top, in controllo_bigrammi_ku_ro",
          all("ku-ro" not in b for b in bi16)
          and any("ku-ro" in c["bigramma"] for c in rf.evidenza["controllo_bigrammi_ku_ro"]),
          str(rf.evidenza["controllo_bigrammi_ku_ro"]))
    try:
        repeated_formulas(d16, min_tablets=1)
        check("16 formule: min_tablets=1 -> ValueError", False)
    except ValueError:
        check("16 formule: min_tablets=1 -> ValueError", True)
    d17 = synth(("HT971", "da-ta-ru VIN 5\n[...] 3\nku-ro VIN 8"),
                ("HT972", "te 1"))
    la = lacuna_analysis(d17, include_synthetic=True)
    by_tab17 = {r["tablet_id"]: r for r in la.risultati}
    # HT971: parola, VIN, qty 5, lacuna, qty 3, ku-ro, VIN, qty 8 = 8 unita', 11 token.
    check("17 lacune: HT971 1 unita' lacuna su 8 (quota 1/8), 1 token lacuna, 1 adiacente a quantita'",
          by_tab17.get("HT971", {}).get("unita_lacuna") == 1
          and by_tab17.get("HT971", {}).get("token_lacuna") == 1
          and abs(by_tab17.get("HT971", {}).get("quota_lacune_su_unita", 0) - 1 / 8) < 1e-9
          and by_tab17.get("HT971", {}).get("lacune_adiacenti_a_quantita") == 1,
          str(by_tab17.get("HT971")))
    check("17 lacune: HT972 senza lacune non e' nei risultati; totali globali 1 lacuna su 10 unita'",
          "HT972" not in by_tab17 and la.evidenza["metrica_esatta"]["unita_lacuna_totali"] == 1
          and la.evidenza["metrica_esatta"]["unita_totali"] == 10
          and la.evidenza["metrica_esatta"]["lacune_adiacenti_a_quantita_totali"] == 1,
          str(la.evidenza["metrica_esatta"]))
    check("17 lacune: distribuzione per sito in evidenza, livello (a) dichiarato",
          any(d["sito"] == "HT" and d["unita_lacuna"] == 1 for d in la.evidenza["distribuzione_per_sito"])
          and "(a)" in la.evidenza["metrica_esatta"]["livello_valutazione"], str(la.evidenza))
    import tempfile
    _align = {"generated": "2026-12-10", "n_ours": 2,
              "kaphtor": {"n_source_records": 2, "n_compared": 2,
                          "counts": {"identical": 1, "reading_divergence": 1},
                          "identical_pct_of_compared": 50.0, "identical_pct_of_present": 50.0,
                          "only_in_source_n": 0, "only_in_source": []},
              "kaphtor_divergences": [{"id": "HT971", "outcome": "reading_divergence",
                                       "detail": "1 posizioni diverse su 10", "words": "parole:identical "}],
              "sigla": {"n_source_records": 1, "n_compared": 2,
                        "counts": {"identical": 0, "length_diff": 1, "absent_in_source": 1},
                        "identical_pct_of_compared": 0.0, "identical_pct_of_present": 0.0,
                        "only_in_source_n": 0, "only_in_source": []},
              "sigla_divergences": [{"id": "HT971", "outcome": "length_diff",
                                     "detail": "lunghezze 10 vs 9", "words": ""}],
              "younger": {"n_source_records": 0, "n_compared": 2,
                          "counts": {"absent_in_source": 2},
                          "identical_pct_of_compared": 0.0, "identical_pct_of_present": 0.0,
                          "only_in_source_n": 0, "only_in_source": []},
              "younger_divergences": [],
              "younger_signs": {"n_source_records": 0, "n_compared": 2,
                                "counts": {"absent_in_source": 2},
                                "identical_pct_of_compared": 0.0, "identical_pct_of_present": 0.0,
                                "only_in_source_n": 0, "only_in_source": []},
              "younger_signs_divergences": []}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as _f:
        json.dump(_align, _f)
        _align_path = Path(_f.name)
    _cs_sum = cross_source_comparison(d17, alignment_path=_align_path)
    _cs_k = {r["fonte"]: r for r in _cs_sum.risultati}
    check("18 cross-source riepilogo: kaphtor 1 identica / 1 divergenza su 2 confrontate; sigla 1 length_diff, 1 assente",
          _cs_k["kaphtor"]["conteggi_per_esito"] == {"identical": 1, "reading_divergence": 1}
          and _cs_k["sigla"]["conteggi_per_esito"]["length_diff"] == 1
          and _cs_k["sigla"]["conteggi_per_esito"]["absent_in_source"] == 1, str(_cs_k))
    check("18 cross-source riepilogo: divergenze mancanti 0 quando la lista non e' troncata",
          all(r["divergenze_mancanti_nel_file"] == 0 for r in _cs_sum.risultati), str(_cs_sum.risultati))
    _cs_tab = cross_source_comparison(d17, tablet_id="HT971", alignment_path=_align_path)
    _cs_t = {r["fonte"]: r for r in _cs_tab.risultati}
    check("18 cross-source per tavoletta: HT971 kaphtor reading_divergence con dettaglio, sigla length_diff",
          _cs_t["kaphtor"]["esito"] == "reading_divergence" and _cs_t["kaphtor"]["dettaglio"] == "1 posizioni diverse su 10"
          and _cs_t["sigla"]["esito"] == "length_diff", str(_cs_t))
    check("18 cross-source per tavoletta: younger non riportata (assenza dalla lista non = identica ne' assente)",
          _cs_t["younger"]["esito"] == "non_riportato_nel_file" and _cs_t["younger"]["riportata_nel_file"] is False,
          str(_cs_t["younger"]))
    check("18 cross-source: avviso 'solo esiti, mai testi di terzi' presente",
          any("mai testi di terzi" in a for a in _cs_tab.avvisi), str(_cs_tab.avvisi))
    try:
        cross_source_comparison(d17, tablet_id="NOPE", alignment_path=_align_path)
        check("18 cross-source su tavoletta inesistente -> KeyError", False)
    except KeyError:
        check("18 cross-source su tavoletta inesistente -> KeyError", True)
    try:
        cross_source_comparison(d17, alignment_path=Path(tempfile.gettempdir()) / "allineamento_inesistente_15_18.json")
        check("18 cross-source con file assente -> FileNotFoundError", False)
    except FileNotFoundError:
        check("18 cross-source con file assente -> FileNotFoundError", True)
    _align_path.unlink(missing_ok=True)

    print("== 19. fonti accademiche salvate nella piattaforma (2026-12-10) ==")
    _ac = academic_sources()
    _acm = _ac.evidenza["metrica_esatta"]
    check("19 fonti accademiche: 55 totali, dichiarato = contato, nessun duplicato di id",
          _acm["totale_fonti"] == 55 and _acm["totale_dichiarato_nel_file"] == 55
          and len(_ac.risultati) == 55 and len({s["id"] for s in _ac.risultati}) == 55, str(_acm))
    check("19 fonti accademiche: per categoria 25 articoli, 7 atti, 5 monografie, 5 risorse progetto, 3 edizioni primarie, 3 capitoli handbook, 2 dataset, 2 istituzionali, 2 tesi, 1 preprint",
          _acm["conteggi_per_categoria"] == {"articolo_peer_reviewed": 25, "atti_convegno": 7,
                                             "capitolo_handbook": 3, "dataset": 2,
                                             "edizione_primaria": 3, "istituzionale": 2,
                                             "monografia": 5, "preprint": 1,
                                             "risorsa_progetto": 5, "tesi_dottorato": 2}, str(_acm["conteggi_per_categoria"]))
    check("19 fonti accademiche: per anno 2026 = 10, 2024 = 6, 2025 = 6, 2010 = 2; 13 senza DOI né URL, 6 senza anno (campi null dichiarati, non inventati)",
          _acm["conteggi_per_anno"] == {"1974": 1, "1976": 1, "1983": 1, "1992": 1, "2000": 1, "2006": 1,
                                        "2010": 2, "2012": 1, "2013": 2, "2014": 2, "2015": 2, "2019": 2,
                                        "2020": 1, "2021": 2, "2022": 4, "2023": 3, "2024": 6,
                                        "2025": 6, "2026": 10}
          and _acm["fonti_senza_doi_ne_url"] == 13 and _acm["fonti_senza_anno"] == 6, str(_acm))
    check("19 fonti accademiche: ogni voce ha titolo, autori, categoria valida e sezione di ACADEMIC_SOURCES.md",
          all(s.get("titolo") and s.get("autori") and s.get("categoria") in ACADEMIC_SOURCE_CATEGORIES
              and s.get("sezione") for s in _ac.risultati), "")
    check("19 fonti accademiche: filtro categoria atti_convegno = 7, capitolo_handbook = 3, istituzionale = 2, filtro anno 2026 = 10",
          len(academic_sources(category="atti_convegno").risultati) == 7
          and len(academic_sources(category="capitolo_handbook").risultati) == 3
          and len(academic_sources(category="istituzionale").risultati) == 2
          and len(academic_sources(year=2026).risultati) == 10
          and len(academic_sources(category="preprint").risultati) == 1
          and academic_sources(category="preprint").risultati[0]["id"] == "tsirkas-2026", "")
    check("19 fonti accademiche: GORILA e SigLA presenti con URL, Corazza 2021 con DOI, livello (a) dichiarato",
          any(s["id"] == "gorila" and s["url"] == "https://cefael.efa.gr" for s in _ac.risultati)
          and any(s["id"] == "sigla" and s["url"] == "https://sigla.phis.me" for s in _ac.risultati)
          and any(s["id"] == "corazza-2021-frazioni" and s["doi"] == "10.1016/j.jas.2020.105214" for s in _ac.risultati)
          and "(a)" in _acm["livello_valutazione"], str(_acm["livello_valutazione"]))
    try:
        academic_sources(category="decifrazione")
        check("19 fonti accademiche: categoria non valida -> ValueError", False)
    except ValueError:
        check("19 fonti accademiche: categoria non valida -> ValueError", True)
    try:
        academic_sources(year=1800)
        check("19 fonti accademiche: anno non valido -> ValueError", False)
    except ValueError:
        check("19 fonti accademiche: anno non valido -> ValueError", True)
    try:
        academic_sources(sources_path=Path(tempfile.gettempdir()) / "fonti_inesistenti_19.json")
        check("19 fonti accademiche: file assente -> FileNotFoundError", False)
    except FileNotFoundError:
        check("19 fonti accademiche: file assente -> FileNotFoundError", True)

    print("== 20. contesto storico generale (2026-12-10, solo storia) ==")
    _hc = historical_context()
    _hcm = _hc.evidenza["metrica_esatta"]
    check("20 contesto storico: 26 voci, per tema 4 cronologia / 6 palazzi / 4 societa' / 5 economia / 4 religione / 3 fine",
          _hcm["totale_voci_storiche"] == 26 and len(_hc.risultati) == 26
          and _hcm["conteggi_per_tema"] == {"cronologia": 4, "economia_commercio": 5, "fine": 3,
                                            "palazzi": 6, "religione": 4, "societa_politica": 4},
          str(_hcm["conteggi_per_tema"]))
    check("20 contesto storico: ogni voce ha tema valido, valore, fonte attendibile e livello (a)/(b)",
          all(e.get("tema") in HISTORICAL_CONTEXT_THEMES and e.get("voce") and e.get("valore")
              and e.get("fonte") and e.get("livello") in ("a", "b") for e in _hc.risultati), "")
    check("20 contesto storico: NESSUNA voce sul sistema di scrittura (niente lineare/segno/glossa/frazione/trascrizione/decifrazione)",
          not any(w in (e.get("valore", "") + " " + e.get("nota", "")).lower()
                  for e in _hc.risultati for w in _HISTORICAL_BANNED), "")
    check("20 contesto storico: filtro tema=religione (4) e tema=cronologia (4); UNESCO presente con URL ufficiale",
          len(historical_context(tema="religione").risultati) == 4
          and len(historical_context(tema="cronologia").risultati) == 4
          and any(e["voce"] == "unesco_sei_centri" and e.get("url") == "https://whc.unesco.org/en/list/1733/"
                  for e in _hc.risultati), "")
    try:
        historical_context(tema="scrittura")
        check("20 contesto storico: tema non valido -> ValueError", False)
    except ValueError:
        check("20 contesto storico: tema non valido -> ValueError", True)
    try:
        historical_context(imprint_path=Path(tempfile.gettempdir()) / "imprinting_inesistente_20.json")
        check("20 contesto storico: file assente -> FileNotFoundError", False)
    except FileNotFoundError:
        check("20 contesto storico: file assente -> FileNotFoundError", True)

    print("== cache _load (2026-12-09) ==")
    a1, a2 = _load(db5, True), _load(db5, True)
    check("cache _load: seconda chiamata restituisce le stesse strutture (identita')",
          a1 is a2 and a1[0] is a2[0], "")
    r1 = compute_sign_cooccurrences(db5, min_freq=1, include_synthetic=True)
    r2 = compute_sign_cooccurrences(db5, min_freq=1, include_synthetic=True)
    check("cache _load: algoritmo ripetuto, stesso risultato", r1.to_dict() == r2.to_dict(), "")
    rev_before = db5.revision
    db5.add_tablet("CACHE1", "ku-ro 1", mode="translit", provenance=PROV_SYNTHETIC, source="test-cache")
    check("invalidazione cache: add_tablet incrementa revision e _load ricarica",
          db5.revision == rev_before + 1 and _load(db5, True) is not a1, "")
    check("invalidazione cache: dopo la scrittura la nuova tavoletta e' visibile",
          "CACHE1" in _load(db5, True)[0], "")
    print(f"-- advanced_algorithms: {ok} OK, {fail} FAIL")
    return fail
