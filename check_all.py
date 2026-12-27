#!/usr/bin/env python3
"""check_all.py - Controllo unico del progetto Lineare A (solo stdlib + FastAPI).

Esegue, in un solo comando:
  1. regressione sullo snapshot del corpus (SHA-256, 1722 record, conteggi attesi);
  2. TestClient su tutti gli endpoint (vecchi + 5 nuovi + 1 v3/v4 + 5 dell'espansione 15-18 + 2 fonti accademiche 19);
  3. errore 502 generico (nessun leak di dettagli interni);
  4. UI: tutti gli id presenti, senza duplicati, 15 sezioni.
Uso:  python check_all.py            (controlli veloci)
      python check_all.py --coverage (in piu': copertura dei 6 moduli via stdlib trace)
Non tocca la rete (LINEARA_NO_NETWORK=1) e usa solo DB in memoria / temporanei.
Esce con codice 1 se un controllo fallisce.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

os.environ["LINEARA_NO_NETWORK"] = "1"
os.environ["LINEARA_DB"] = ":memory:"
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

def _user_data_dir() -> Path:
    """Cartella dati utente cross-platform (stesse regole di knossos_cli)."""
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "knossos-algorithm"


def _snapshot_path() -> Path:
    """Snapshot locale, oppure copia scaricata da `knossos init`.

    I dati di terzi non sono redistribuiti nella repo pubblica. Ordine:
    KNOSSOS_SNAPSHOT / LINEARA_JS_PATH, snapshot locale storico,
    $KNOSSOS_DATA_DIR/LinearAInscriptions.js, cartella dati utente.
    """
    for env in ("KNOSSOS_SNAPSHOT", "LINEARA_JS_PATH"):
        if os.environ.get(env):
            return Path(os.environ[env]).expanduser()
    local = BASE / "corpus_snapshot_2026-12-09" / "LinearAInscriptions.js"
    if local.is_file():
        return local
    if os.environ.get("KNOSSOS_DATA_DIR"):
        return Path(os.environ["KNOSSOS_DATA_DIR"]).expanduser() / "LinearAInscriptions.js"
    return _user_data_dir() / "LinearAInscriptions.js"


SNAPSHOT = _snapshot_path()
SNAPSHOT_SHA256 = "9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e"
# Valori attesi verificati il 2026-12-09 con import fresco dallo snapshot
# (corpus SOLO, senza seed/fixtures). Attenzione: i valori 8009 unita' / 63 siti
# riportati in un resoconto precedente erano sbagliati: il conteggio corretto
# e' 7984 unita' e 62 siti; con le 3 fixture sintetiche diventano 8013 unita',
# 11070 token e 63 siti (il sito FI e' solo delle fixture).
EXPECTED = {"record": 1722, "importate": 1712, "scartate": 10,
            "tavolette": 1712, "unita": 7984, "token": 11025, "siti": 62}
# Casi critici ku-ro non spiegati (ERROR_ANALYSIS_KURO.md, 2026-12-10):
# servono collazione GORILA / revisione esterna. Valore atteso = stato
# documentato; ogni cambiamento di stato/delta dopo una modifica e' uno
# scarto da isolare subito (classificato 'discrepanza' qui sotto).
CRITICAL_CASES = {"HT11A": ("discrepanza_esatta", "4"),
                  "HT46A": ("discrepanza_esatta", "85/2"),
                  "ZA15B": ("discrepanza_esatta", "75"),
                  "HT102": ("discrepanza_esatta", "-10")}
# Soglia ku-ro (2026-12-10): 10 esatti / 39 record = 25,6%; tetto
# realistico ~33% senza collazione GORILA (stima, non misura verificata).
KURO_EXPECTED = {"esatti": 10, "discrepanze": 19, "record": 39, "tetto_quota": 0.33}


def classify_check(cond: bool, *, unverifiable: bool = False) -> str:
    """Classificazione a tre livelli (2026-12-11), mai booleano secco:
    'confermato' / 'ambiguo_o_non_verificabile' / 'discrepanza'.
    'ambiguo_o_non_verificabile' NON e' un FAIL: e' contato e riportato
    separatamente; 'discrepanza' e' l'unico stato che fa fallire."""
    if cond:
        return "confermato"
    return "ambiguo_o_non_verificabile" if unverifiable else "discrepanza"


def main() -> int:
    ok = fail = 0
    amb = 0
    outcomes: list[str] = []

    def check(name, cond, extra=""):
        nonlocal ok, fail
        if cond:
            ok += 1
            print(f"  [OK]   {name}")
        else:
            fail += 1
            print(f"  [FAIL] {name} {extra}")

    def check3(name, cond, *, unverifiable: bool = False, extra=""):
        """Check a tre livelli: confermato = OK; ambiguo_o_non_verificabile
        = contato e riportato, NON un FAIL; discrepanza = FAIL."""
        nonlocal ok, fail, amb
        stato = classify_check(cond, unverifiable=unverifiable)
        outcomes.append(stato)
        if stato == "confermato":
            ok += 1
            print(f"  [OK]   {name}")
        elif stato == "ambiguo_o_non_verificabile":
            amb += 1
            print(f"  [AMBIGUO] {name} {extra}")
        else:
            fail += 1
            print(f"  [FAIL] {name} {extra}")

    print("== 1. regressione snapshot del corpus ==")
    if not SNAPSHOT.is_file():
        print(f"Snapshot corpus non trovato: {SNAPSHOT}")
        print("Esegui prima `knossos init` (scarica la fonte dichiarata nella cartella dati), poi riesegui python check_all.py.")
        return 2
    body = SNAPSHOT.read_bytes()
    check("snapshot presente, SHA-256 atteso",
          hashlib.sha256(body).hexdigest() == SNAPSHOT_SHA256,
          hashlib.sha256(body).hexdigest())
    check("snapshot: 1.480.827 caratteri", len(body.decode("utf-8")) == 1480827)
    from database import Database
    from scraper import import_records, parse_lineara_js
    recs, warns = parse_lineara_js(body.decode("utf-8"))
    check("parser: 1722 record, 9 avvisi di JSON riparato", len(recs) == 1722 and len(warns) == 9, f"{len(recs)} / {len(warns)}")
    db = Database(":memory:")
    res = import_records(db, recs)
    check("import: 1712 importate, 10 scartate per testo vuoto",
          res["importate"] == 1712 and res["scartate"] == 10, str(res))
    st = db.stats()
    check("conteggi: 1712 tavolette, 7984 unita', 11025 token",
          st["tavolette_reali"] == 1712 and st["unita"] == 7984 and st["token"] == 11025, str(st))
    sites = {r["site"] for r in db.list_tablets(limit=10000)}
    check("siti distinti: 62", len(sites) == 62, str(len(sites)))
    # Smart Query: ogni tavoletta del corpus deve essere raggiungibile
    # da knossos inspect, per codice esatto e per forma leggibile.
    # Regressione 2026-12-12: MARGWA1-26, PEWS, PEZB, PKZB? erano
    # scartate (trattino tolto, cancello cifre, "?" non gestito).
    from smart_query import resolve_query as _resolve_query
    _tabs = db.con.execute(
        "SELECT id, display_id FROM tablets "
        "WHERE provenance='corpus_lineara_xyz' ORDER BY id").fetchall()
    _miss = []
    for _r in _tabs:
        for _q in (_r["id"], _r["display_id"]):
            _ch = _resolve_query(db, _q)["scelto"]
            if not _ch or _ch["tipo"] != "tavoletta" or _ch["id"] != _r["id"]:
                _miss.append((_r["id"], _q))
    check("Smart Query: 1.712/1.712 tavolette raggiungibili per codice e forma leggibile (incl. MARGWA1-26, PEWS, PEZB, PKZB?)",
          len(_tabs) == 1712 and not _miss, str(_miss[:8]))
    check("bug 'None': nessuna unita' con sign_ids contenente 'None'",
          db.con.execute("SELECT COUNT(*) FROM units WHERE sign_ids LIKE '%None%'").fetchone()[0] == 0)
    check("bug 'None': 2254 unita' con sign_ids='' (segno ignoto, lacune)",
          db.con.execute("SELECT COUNT(*) FROM units WHERE sign_ids=''").fetchone()[0] == 2254)

    print("== 1b. error analysis ku-ro (2026-12-10, ERROR_ANALYSIS_KURO.md) ==")
    from advanced_algorithms import link_tablet_faces, solve_tablet_gaps

    def _ku(tid, riga):
        return [x for x in solve_tablet_gaps(db, tablet_id=tid).risultati if x["riga"] == riga][0]

    check("HT117A r.12: ku-ro 10 esatto (ki-ro in mezzo alla voce non e' deficit)",
          _ku("HT117A", 12)["stato"] == "esatto" and _ku("HT117A", 12)["somma_addendi"] == "10", str(_ku("HT117A", 12)))
    check("HT94B r.7: ku-ro 5 esatto (voci 4 + deficit ki-ro 1)",
          _ku("HT94B", 7)["stato"] == "esatto" and _ku("HT94B", 7).get("deficit_ki_ro_sommato") == "1", str(_ku("HT94B", 7)))
    check("HT123+124A r.13: ku-ro OLIV 187/2 esatto (chiave = ultimo logogramma)",
          _ku("HT123+124A", 13)["stato"] == "esatto" and _ku("HT123+124A", 13)["somma_addendi"] == "187/2", str(_ku("HT123+124A", 13)))
    check("HT123+124A r.15: segmento vuoto, somma 0 (voci gia' totalizzate non ri-sommate)",
          _ku("HT123+124A", 15)["somma_addendi"] == "0" and _ku("HT123+124A", 15)["delta"] == "401/16", str(_ku("HT123+124A", 15)))
    check("HT127B r.10: ku-ro 292 esatto cumulativo (156 + 136)",
          _ku("HT127B", 10)["stato"] == "esatto" and _ku("HT127B", 10).get("cumulativo") is True, str(_ku("HT127B", 10)))
    check("HT88 r.11: ancora discrepanza, somma 39 (deficit ki-ro incluso, Δ=-33)",
          _ku("HT88", 11)["stato"] == "discrepanza_esatta" and _ku("HT88", 11)["somma_addendi"] == "39", str(_ku("HT88", 11)))
    check("HT13 r.8: ancora discrepanza -1/2 (errore dello scriba, non bug)",
          _ku("HT13", 8)["stato"] == "discrepanza_esatta" and _ku("HT13", 8)["delta"] == "-1/2", str(_ku("HT13", 8)))
    mf122 = link_tablet_faces(db, "HT122B").risultati[0]
    check("multiface HT122B (corpus): po-to-ku-ro 97 esatto (65 + 31 + 1 ku-da)",
          mf122["soluzione"][-1]["stato"] == "esatto" and mf122["soluzione"][-1]["somma_addendi"] == "97", str(mf122["soluzione"]))
    _cnt = Counter()
    for _r in db.list_tablets(limit=10000):
        for _x in solve_tablet_gaps(db, tablet_id=_r["id"]).risultati:
            _cnt[_x["stato"]] += 1
    check("totali ku-ro corpus solo: 10 esatti / 19 discrepanza su 39 record",
          _cnt["esatto"] == 10 and _cnt["discrepanza_esatta"] == 19 and sum(_cnt.values()) == 39, str(dict(_cnt)))
    from advanced_algorithms import detect_duplicates_and_anomalies
    _an = detect_duplicates_and_anomalies(db)
    _an_num = [x for x in _an.risultati if x["tipo"] == "anomalia_numerica"]
    check("anomalie corpus solo: 19 anomalie numeriche, HT122B po-to-ku-ro non segnalata (97 esatto con contesto)",
          len(_an_num) == 19 and not any("HT122B" in x["tavolette"] and "po-to-ku-ro" in x["dettaglio"] for x in _an_num),
          str([x["dettaglio"] for x in _an_num if "HT122" in str(x["tavolette"])]))

    print("== 1g. totali aggregati, ku-ro e casi critici — classificazione a tre livelli (2026-12-11) ==")
    # Totali ricalcolati dal corpus reale, confrontati con i valori attesi
    # documentati (EXPECTED): il check NON hardcoda la verita', confronta.
    _st2 = db.stats()
    _sites2 = {r["site"] for r in db.list_tablets(limit=10000)}
    check3("totali aggregati ricalcolati: 1.712 tavolette, 7.984 unita', 11.025 token, 62 siti",
           _st2["tavolette_reali"] == EXPECTED["tavolette"] and _st2["unita"] == EXPECTED["unita"]
           and _st2["token"] == EXPECTED["token"] and len(_sites2) == EXPECTED["siti"],
           extra=str(_st2))
    check3("ku-ro: 10 esatti / 19 discrepanza su 39 record (25,6%), sotto il tetto ~33%",
           _cnt["esatto"] == KURO_EXPECTED["esatti"] and _cnt["discrepanza_esatta"] == KURO_EXPECTED["discrepanze"]
           and sum(_cnt.values()) == KURO_EXPECTED["record"]
           and _cnt["esatto"] / sum(_cnt.values()) <= KURO_EXPECTED["tetto_quota"],
           extra=str(dict(_cnt)))
    for _tid, (_stato_atteso, _delta_atteso) in CRITICAL_CASES.items():
        _rr = solve_tablet_gaps(db, tablet_id=_tid).risultati
        _ok_crit = (len(_rr) == 1 and _rr[0]["stato"] == _stato_atteso and _rr[0]["delta"] == _delta_atteso)
        check3(f"caso critico {_tid}: stato e delta invariati rispetto al documentato ({_stato_atteso}, Δ={_delta_atteso})",
               _ok_crit, extra=str(_rr))
    check3("tetto ku-ro ~33% e' una stima realistica, non una misura verificata (livello (b))",
           False, unverifiable=True,
           extra="tetto da ERROR_ANALYSIS_KURO.md: senza collazione GORILA non e' verificabile; resta ambiguo, non FAIL")
    check3("trascrizione contro GORILA cartaceo: precisione NON misurata (0% in REPORT_PRECISIONE.md)",
           False, unverifiable=True,
           extra="nessuna misura di trascrizione contro il cartaceo: ambiguo_o_non_verificabile, non FAIL")

    print("== 1c. integrazione v4 (2026-12-10, ml/SIGN_TYPE_V4_REPORT.md) + chiarimento falsi positivi ==")
    print("     (D6' e' una DIAGNOSTICA SPERIMENTALE, non una funzionalita' del sito:")
    print("      rimossa da UI e API il 2026-12-10, ml/FALSE_POSITIVES_CLARIFICATION.md;")
    print("      i controlli qui sotto verificano che i suoi numeri restino quelli documentati.)")
    from advanced_algorithms import detect_logogram_candidates, predict_sign_type, predict_sign_type_free
    _d6 = detect_logogram_candidates(db)
    _d6m = _d6.evidenza["metrica_esatta"]
    check("D6' v4 senza lacune, corpus solo: 434 candidati, TP 124, FP 310, FN 98 (P 28,6%, R 55,9%, F1 37,8% in-sample)",
          _d6m["n_candidati"] == 434 and _d6m["veri_positivi"] == 124 and _d6m["falsi_positivi"] == 310
          and _d6m["falsi_negativi"] == 98 and _d6m["logogrammi_totali"] == 222
          and abs(_d6m["precisione_in_sample"] - 0.2857) < 0.001
          and abs(_d6m["richiamo_in_sample"] - 0.5586) < 0.001
          and abs(_d6m["f1_in_sample"] - 0.3780) < 0.001, str(_d6m))
    check("D6' v4: 0 candidati lacuna (79 lacune escluse rispetto a D6 v3)",
          all(x["tipo_attuale_corpus"] != "lacuna" for x in _d6.risultati)
          and all(x["sign_id"] is not None for x in _d6.risultati), str(len(_d6.risultati)))
    check("D6': candidato GRA reale (AB120, logogramma) e candidato OLIV reale (AB122, logogramma) presenti",
          any(x["sign_id"] == "AB120" and x["tipo_attuale_corpus"] == "logogramma" for x in _d6.risultati)
          and any(x["sign_id"] == "AB122" and x["tipo_attuale_corpus"] == "logogramma" for x in _d6.risultati),
          str([x for x in _d6.risultati if x["sign_id"] in ("AB120", "AB122")][:2]))
    check("D6': ~3 falsi allarmi su 4 (precisione < 30%) e richiamo > 50%",
          _d6m["precisione_in_sample"] < 0.30 and _d6m["richiamo_in_sample"] > 0.50, str(_d6m))
    check("D6' v5 non-cambiamento: FP primo-in-riga ARKH3A seq 8 (AB131B, qty 2) ancora candidato (nessun filtro posizionale integrato)",
          any(x["tablet_id"] == "ARKH3A" and x["unit_seq"] == 8 and x["sign_id"] == "AB131B"
              and x["tipo_attuale_corpus"] == "segno_singolo" for x in _d6.risultati),
          str([x for x in _d6.risultati if x["tablet_id"] == "ARKH3A"][:3]))
    check("D6' v5 non-cambiamento: FP con quantita' 0 non valorizzata HT23A seq 2 (A303) ancora candidato (nessun filtro di quantita' integrato)",
          any(x["tablet_id"] == "HT23A" and x["unit_seq"] == 2 and x["sign_id"] == "A303"
              and x["tipo_attuale_corpus"] == "segno_singolo" for x in _d6.risultati),
          str([x for x in _d6.risultati if x["tablet_id"] == "HT23A"][:3]))
    _d6v5 = json.loads((BASE / "ml" / "d6_precision_results.json").read_text(encoding="utf-8"))
    check("D6' v5: report ml/d6_precision_results.json presente, riferimento F1 held-out 0,3582 e tutte le 12 varianti NO-GO (niente integrato)",
          abs(_d6v5["multi_seed"]["D6_riferimento"]["f1"]["mean"] - 0.3582) < 0.001
          and len(_d6v5["decision"]) == 12
          and all(v["verdict"] == "NO-GO" for v in _d6v5["decision"].values())
          and (BASE / "ml" / "D6_PRECISION_REPORT.md").exists(),
          str({k: v["verdict"] for k, v in _d6v5["decision"].items()}))
    _st1 = predict_sign_type(db, "HT13", 0, 0)
    check("sign-type ML v4: HT13 seq 0 (ka-u-de-ta) predetto sillabogramma, attuale sillabogramma",
          _st1["predizione_ml"]["tipo"] == "sillabogramma" and _st1["tipo_attuale_corpus"] == "sillabogramma",
          str(_st1["predizione_ml"]))
    _st2 = predict_sign_type(db, "HT13", 1, 0)
    check("sign-type ML v4: HT13 seq 1 (VIN AB131A) predetto logogramma, attuale logogramma",
          _st2["predizione_ml"]["tipo"] == "logogramma" and _st2["tipo_attuale_corpus"] == "logogramma",
          str(_st2["predizione_ml"]))
    _st3 = predict_sign_type(db, "HT13", 6, 0)
    check("sign-type ML v4 FILTRO: HT13 seq 6 (quantita' 5) e' numero deterministico p=1,0",
          _st3["predizione_ml"]["tipo"] == "numero" and _st3["predizione_ml"]["probabilita"] == 1.0
          and _st3["tipo_attuale_corpus"] == "numero"
          and _st3["origine_predizione"].startswith("deterministica"),
          str(_st3["predizione_ml"]))
    _st7 = predict_sign_type(db, "HT13", 7, 0)
    check("sign-type ML v4 FILTRO: HT13 seq 7 (lacuna) e' lacuna deterministica p=1,0, non logogramma",
          _st7["predizione_ml"]["tipo"] == "lacuna" and _st7["predizione_ml"]["probabilita"] == 1.0
          and _st7["tipo_attuale_corpus"] == "lacuna"
          and _st7["origine_predizione"].startswith("deterministica"),
          str(_st7["predizione_ml"]))
    check("sign-type ML v4: probabilita' sommano a 1, 5 classi in risposta, globale held-out 95,0%, solo-ambigue 91,5%, temperatura 4,7",
          abs(sum(x["probabilita"] for x in _st1["predizione_ml"]["probabilita_per_tipo"]) - 1.0) < 0.01
          and len(_st1["predizione_ml"]["probabilita_per_tipo"]) == 5
          and _st1["modello"]["accuratezza_held_out_5_seed"]["media_5_seed"] == 0.95
          and _st1["modello"]["accuratezza_held_out_5_seed"]["solo_ambigue"]["media_5_seed"] == 0.9153
          and _st1["modello"]["temperatura"] == 4.7,
          str(_st1["modello"]))
    check("sign-type ML libera: ku-ro (AB081 AB002) predetto sillabogramma, tipo attuale non noto",
          predict_sign_type_free(db, word="AB081 AB002", position=0, site="HT",
                                 context="PAGINA_TOTALE", next_utype="quantita",
                                 qty_next="10")["predizione_ml"]["tipo"] == "sillabogramma")

    print("== 1d. espansione di ricerca 15-18 (2026-12-10, corpus solo: 1.712 tavolette) ==")
    from advanced_algorithms import (cross_source_comparison, lacuna_analysis,
                                     repeated_formulas, site_commodity_network)
    _sc = site_commodity_network(db)
    _scm = _sc.evidenza["metrica_esatta"]
    check("15 rete siti-merci: 1.712 tavolette, 222 unita' logogramma verificate, 36 coppie (sito, glossa)",
          _scm["tavolette_totali"] == 1712 and _scm["unita_logogramma_verificate"] == 222
          and _scm["coppie_sito_merce"] == 36, str(_scm))
    _sg = {(r["sito"], r["glossa"]): r for r in _sc.risultati}
    check("15 rete siti-merci: HT/GRA 36 tavolette, 46 unita', totale valorizzate 2983, mediana 20, 2 non valorizzate, 8 lacune dopo",
          _sg[("HT", "GRA")]["tavolette"] == 36 and _sg[("HT", "GRA")]["unita_logogramma"] == 46
          and _sg[("HT", "GRA")]["quantita_totale"] == "2983" and _sg[("HT", "GRA")]["quantita_mediana"] == "20"
          and _sg[("HT", "GRA")]["quantita_non_valorizzate_n"] == 2
          and _sg[("HT", "GRA")]["lacuna_dopo_logogramma_n"] == 8, str(_sg[("HT", "GRA")]))
    check("15 rete siti-merci: HT/VIR 21 tavolette, totale 6425/8, mediana 42; KH/VIN totale 3 con 1 sola valorizzata e 4 lacune dopo",
          _sg[("HT", "VIR")]["quantita_totale"] == "6425/8" and _sg[("HT", "VIR")]["quantita_mediana"] == "42"
          and _sg[("KH", "VIN")]["quantita_totale"] == "3" and _sg[("KH", "VIN")]["quantita_valorizzate_n"] == 1
          and _sg[("KH", "VIN")]["lacuna_dopo_logogramma_n"] == 4, str(_sg[("KH", "VIN")]))
    check("15 rete siti-merci: distribuzione per sito, HT 132 unita' logogramma (59,5% di 222)",
          any(d["sito"] == "HT" and d["unita_logogramma_totali"] == 132 for d in _sc.evidenza["distribuzione_per_sito"]),
          str(_sc.evidenza["distribuzione_per_sito"][:2]))
    _rf = repeated_formulas(db)
    _rfm = _rf.evidenza["metrica_esatta"]
    check("16 formule: 886 parole complete, 622 distinte, 107 ripetute in >=2 tavolette; 68 bigrammi distinti, 0 ripetuti",
          _rfm["parole_complete_totali"] == 886 and _rfm["parole_distinte"] == 622
          and _rfm["parole_ripetute_ritenute"] == 107 and _rfm["bigrammi_distinti"] == 68
          and _rfm["bigrammi_ripetuti_ritenuti"] == 0, str(_rfm))
    _rw = {r["parola"]: r for r in _rf.risultati if r["tipo"] == "parola_ripetuta"}
    check("16 formule: sa-ra2 prima (19 occorrenze in 19 tavolette, solo HT); ki-ro 13 occorrenze in 10 tavolette",
          _rw["sa-ra2"]["frequenza"] == 19 and _rw["sa-ra2"]["n_tavolette"] == 19 and _rw["sa-ra2"]["siti"] == ["HT"]
          and _rw["ki-ro"]["frequenza"] == 13 and _rw["ki-ro"]["n_tavolette"] == 10, str(_rw["sa-ra2"]))
    check("16 formule: a-ta-i-*301-wa-ja in 8 tavolette e 5 siti (IO, KO, PK, SY, TL)",
          _rw["a-ta-i-*301-wa-ja"]["n_tavolette"] == 8
          and _rw["a-ta-i-*301-wa-ja"]["siti"] == ["IO", "KO", "PK", "SY", "TL"],
          str(_rw["a-ta-i-*301-wa-ja"]))
    _rc = {c["parola"]: c for c in _rf.evidenza["controllo_ku_ro"]}
    check("16 formule: controllo ku-ro 28 occorrenze in 27 tavolette, po-to-ku-ro 2 in 2; nessun bigramma di controllo",
          _rc["ku-ro"]["frequenza"] == 28 and _rc["ku-ro"]["n_tavolette"] == 27
          and _rc["po-to-ku-ro"]["frequenza"] == 2 and _rc["po-to-ku-ro"]["n_tavolette"] == 2
          and _rf.evidenza["controllo_bigrammi_ku_ro"] == [], str(_rf.evidenza["controllo_ku_ro"]))
    _la = lacuna_analysis(db, top=2000)
    _lam = _la.evidenza["metrica_esatta"]
    check("17 lacune: 519 tavolette con lacune, 2.171 unita' e 2.171 token lacuna su 7.984 unita' / 11.025 token (27,19% / 19,69%)",
          _lam["tavolette_con_lacune"] == 519 and _lam["unita_lacuna_totali"] == 2171
          and _lam["token_lacuna_totali"] == 2171 and _lam["unita_totali"] == 7984 and _lam["token_totali"] == 11025
          and _lam["quota_globale_su_unita"] == 0.2719 and _lam["quota_globale_su_token"] == 0.1969,
          str(_lam))
    check("17 lacune: 600 lacune adiacenti a quantita' (numerale forse troncato)",
          _lam["lacune_adiacenti_a_quantita_totali"] == 600, str(_lam))
    _lt = {r["tablet_id"]: r for r in _la.risultati}
    check("17 lacune: HT13 2 unita' lacuna su 22 (quota 0,0909), 2 adiacenti a quantita'",
          _lt["HT13"]["unita_lacuna"] == 2 and _lt["HT13"]["unita_totali"] == 22
          and _lt["HT13"]["quota_lacune_su_unita"] == 0.0909 and _lt["HT13"]["lacune_adiacenti_a_quantita"] == 2,
          str(_lt["HT13"]))
    check("17 lacune: top assoluto HT62+73 (28 lacune); top quota HT142 (5/5 = 1,0); HT 822 lacune (19,18%), KH 43,46%",
          _la.evidenza["top_per_numero_assoluto"][0]["tablet_id"] == "HT62+73"
          and _la.evidenza["top_per_numero_assoluto"][0]["unita_lacuna"] == 28
          and _la.evidenza["top_per_quota_lacune"][0]["tablet_id"] == "HT142"
          and _la.evidenza["top_per_quota_lacune"][0]["quota_lacune_su_unita"] == 1.0
          and any(d["sito"] == "HT" and d["unita_lacuna"] == 822 and d["quota_lacune_su_unita"] == 0.1918
                  for d in _la.evidenza["distribuzione_per_sito"])
          and any(d["sito"] == "KH" and d["quota_lacune_su_unita"] == 0.4346
                  for d in _la.evidenza["distribuzione_per_sito"]),
          str(_la.evidenza["top_per_numero_assoluto"][:1]))
    _cs = cross_source_comparison(db)
    _csm = {r["fonte"]: r for r in _cs.risultati}
    check("18 cross-source riepilogo: 4 fonti; kaphtor 1.417 identiche / 47 divergenze lettura / 22 assenti su 1.712",
          _csm["kaphtor"]["conteggi_per_esito"] == {"identical": 1417, "length_diff": 218, "reading_divergence": 47,
                                                    "not_comparable": 7, "absent_in_source": 22, "segmentation_only": 1}
          and _csm["kaphtor"]["n_confrontate"] == 1712, str(_csm["kaphtor"]))
    check("18 cross-source riepilogo: SigLA 277 identiche / 967 assenti su 1.712; 400 divergenze elencate su 468 attese (68 mancanti, lista troncata)",
          _csm["sigla"]["conteggi_per_esito"]["identical"] == 277
          and _csm["sigla"]["conteggi_per_esito"]["absent_in_source"] == 967
          and _csm["sigla"]["divergenze_elencate_nel_file"] == 400
          and _csm["sigla"]["divergenze_attese_dai_conteggi"] == 468
          and _csm["sigla"]["divergenze_mancanti_nel_file"] == 68, str(_csm["sigla"]))
    check("18 cross-source riepilogo: younger 54 identiche / 1.301 assenti; younger_signs 131 identiche / 1.301 assenti; altre fonti 0 mancanti",
          _csm["younger"]["conteggi_per_esito"]["identical"] == 54
          and _csm["younger"]["conteggi_per_esito"]["absent_in_source"] == 1301
          and _csm["younger_signs"]["conteggi_per_esito"]["identical"] == 131
          and all(_csm[s]["divergenze_mancanti_nel_file"] == 0 for s in ("kaphtor", "younger", "younger_signs")),
          str({s: _csm[s]["conteggi_per_esito"] for s in ("younger", "younger_signs")}))
    _cs3 = {r["fonte"]: r for r in cross_source_comparison(db, tablet_id="HT3").risultati}
    check("18 cross-source HT3: kaphtor length_diff 'lunghezze 46 vs 44 (+lacune)'; younger reading_divergence 'parole 6 vs 11'",
          _cs3["kaphtor"]["esito"] == "length_diff" and _cs3["kaphtor"]["dettaglio"] == "lunghezze 46 vs 44 (+lacune)"
          and _cs3["younger"]["esito"] == "reading_divergence" and _cs3["younger"]["dettaglio"] == "parole 6 vs 11",
          str(_cs3))
    check("18 cross-source HT13: kaphtor 'non_riportato_nel_file' (il file non distingue identica/assente); sigla length_diff",
          {r["fonte"]: r for r in cross_source_comparison(db, tablet_id="HT13").risultati}["kaphtor"]["esito"] == "non_riportato_nel_file"
          and {r["fonte"]: r for r in cross_source_comparison(db, tablet_id="HT13").risultati}["sigla"]["esito"] == "length_diff",
          "")
    check("18 cross-source: avviso 'solo esiti, mai testi di terzi' e nessun campo con testo di fonte nei risultati",
          any("mai testi di terzi" in a for a in _cs.avvisi)
          and not any(k in ("testo_fonte", "versione_fonte", "trascrizione_fonte")
                      for r in _cs.risultati for k in r),
          str(_cs.avvisi))
    try:
        cross_source_comparison(db, tablet_id="NOPE")
        check("18 cross-source su tavoletta inesistente -> KeyError", False)
    except KeyError:
        check("18 cross-source su tavoletta inesistente -> KeyError", True)

    print("== 1d-bis. strumento 21 + vista prudente siti piccoli (2026-12-11) ==")
    from advanced_algorithms import similar_expressions, sign_distribution_by_site
    _sim = similar_expressions(db)
    _simm = _sim.evidenza["metrica_esatta"]
    check("21 espressioni simili: 1.326 parole, 7 modelli, 33 occorrenze esatte, 13 candidati a soglia 0,75",
          _simm["parole_esaminate"] == 1326 and _simm["espressioni_modello"] == 7
          and _simm["occorrenze_esatte_modelli"] == 33 and _simm["candidati_trovati"] == 13,
          str(_simm))
    check("21 espressioni simili: primi candidati a-ta-i-*301-wa-e PKZA11 e a-ta-i-*301-wa SYZA3, somiglianza 0,8333, confronto segno per segno",
          _sim.risultati[0]["candidato"] == "a-ta-i-*301-wa-e"
          and _sim.risultati[0]["tavoletta_candidato"] == "PKZA11"
          and _sim.risultati[1]["candidato"] == "a-ta-i-*301-wa"
          and _sim.risultati[1]["candidato_completo"] is False
          and all(len(r["confronto_segno_per_segno"]) >= 3 for r in _sim.risultati),
          str(_sim.risultati[:2]))
    check("21 espressioni simili: controllo casuale 200 mescolamenti, 13 veri contro media 2,79, p 0,005; avvertenza candidati prima",
          _sim.evidenza["controllo_casuale"]["media_controllo_casuale"] == 2.79
          and _sim.evidenza["controllo_casuale"]["p_empirico"] == 0.005
          and _sim.evidenza["controllo_casuale"]["soglie_provate"]["0.8"]["candidati_veri"] == 10
          and "candidati da verificare" in _sim.avvisi[0], str(_sim.evidenza["controllo_casuale"]))
    check("21 confronto completo: ultimo segno diverso/mancante visibile, contesto e lettura semplice presenti",
          _sim.risultati[0]["confronto_segno_per_segno"][-1]["esito"] == "diverso"
          and _sim.risultati[1]["confronto_segno_per_segno"][-1]["esito"] == "mancante"
          and all(r["contesto_vicino"] and r["lettura_semplice"] for r in _sim.risultati),
          str(_sim.risultati[:2]))
    _sim80 = similar_expressions(db, threshold=0.8)
    _sim_synth = similar_expressions(db, include_synthetic=True)
    check("21 sensibilità: soglia 0,8 -> 10 candidati più solidi; controllo non applicabile con tavolette di prova",
          _sim80.evidenza["metrica_esatta"]["candidati_trovati"] == 10
          and all(r["forza_candidato"] == "più solido" for r in _sim80.risultati)
          and _sim_synth.evidenza["controllo_casuale"]["applicabile_a_questa_soglia"] is False,
          str(_sim80.evidenza["metrica_esatta"]))
    _dist = sign_distribution_by_site(db)
    _eb = _dist.evidenza["vista_prudente_siti_piccoli"]
    _an = [r for r in _dist.risultati if r["sito"] == "AN"][0]
    check("10 vista prudente: alpha 316,2278, 6.004 segni contati, 294 distinti; AN grezzo 1,0 regolarizzato 0,0289 globale 0,0259",
          _eb["alpha"] == 316.2278 and _eb["segni_contati"] == 6004 and _eb["segni_distinti"] == 294
          and _an["tavolette"] == 1
          and _an["segni_piu_frequenti_vista_prudente"][0]["frequenza_grezza"] == 1.0
          and _an["segni_piu_frequenti_vista_prudente"][0]["frequenza_regolarizzata"] == 0.0289
          and _an["segni_piu_frequenti_vista_prudente"][0]["frequenza_globale"] == 0.0259,
          str(_eb))
    check("10 vista prudente: numeri grezzi esistenti invariati (HT AB081 262 in testa), niente merci EB",
          [r for r in _dist.risultati if r["sito"] == "HT"][0]["segni_piu_frequenti"][0]
          == {"segno": "AB081", "occorrenze": 262}
          and "mai merci" in _eb["nota_tecnica"], "")



    print("== 1d-bis2. strumento 22 ipotesi contesto simboli (2026-12-12) ==")
    from context_hypotheses import query_context_hypotheses
    _hyp = query_context_hypotheses(db, limit=200)
    check("22 ipotesi contesto: 5.684 confronti, 74 forti livello (b), occorrenze 886/3.877/2.127",
          _hyp["meta"]["confronti_eleggibili"] == 5684
          and _hyp["meta"]["ipotesi_forti_dopo_deduplica"] == 74
          and _hyp["totale_corrispondenti"] == 74 and len(_hyp["ipotesi"]) == 74
          and _hyp["meta"]["occorrenze"] == {"word": 886, "sign_in_word": 3877,
                                             "isolated_sign": 2127}
          and all(h["livello_valutazione"].startswith("(b)") for h in _hyp["ipotesi"]),
          str(_hyp["meta"]))
    _hyp_ht13 = query_context_hypotheses(db, tablet_id="HT13")
    _hyp_sa = query_context_hypotheses(db, word="sa-ra2")
    _hyp_ni = query_context_hypotheses(db, sign="ni")
    _hyp_cat = query_context_hypotheses(db, category="line_commodity")
    check("22 filtri: HT13 11 ipotesi, sa-ra2 3, segno ni 3, categoria line_commodity 1 (sa-ra2/grano 7/19)",
          _hyp_ht13["totale_corrispondenti"] == 11
          and _hyp_sa["totale_corrispondenti"] == 3
          and _hyp_ni["totale_corrispondenti"] == 3
          and _hyp_cat["totale_corrispondenti"] == 1
          and _hyp_cat["ipotesi"][0]["a"] == 7
          and _hyp_cat["ipotesi"][0]["n"] == 19
          and "7 casi su 19" in _hyp_cat["ipotesi"][0]["frase"],
          str((_hyp_ht13["totale_corrispondenti"], _hyp_cat["ipotesi"][:1])))
    check("22 avvertenze: livello (b), mai significato, verifica GORILA, provenienza e cancello dichiarati",
          "mai che cosa significa" in _hyp["avvisi"][0]
          and "GORILA" in _hyp["avvisi"][2]
          and _hyp["meta"]["data_cancello"] == "2026-12-12"
          and "hardcoded" in _hyp["meta"]["provenienza_dati"]
          and _hyp["meta"]["cancello_dichiarato_prima"]["max_q_fdr"] == 0.05,
          str(_hyp["avvisi"]))
    _stab = _hyp["meta"]["stabilita"]
    check("22 stabilita': 74 livello (b), 63 alta, 11 cautela, 33 supporto concentrato (>=80%)",
          _stab["alta"] == 63 and _stab["cautela"] == 11
          and _stab["supporto_concentrato"] == 33
          and sum(h["stabilita_etichetta"] == "alta"
                  for h in _hyp["ipotesi"]) == 63
          and sum(h["stabilita_etichetta"] == "cautela"
                  for h in _hyp["ipotesi"]) == 11
          and sum(h["supporto_concentrato"] for h in _hyp["ipotesi"]) == 33
          and _stab["criteri"]["split_half_min_replications"] == 190
          and _stab["criteri"]["concentrated_support_min_share"] == 0.80,
          str(_stab))
    _caution = {(h["label"], h["context"]) for h in _hyp["ipotesi"]
                if h["stabilita_etichetta"] == "cautela"}
    check("22 stabilita' cautela: le 11 ipotesi attese, con replicazioni x/200",
          _caution == {
              ("ki-ro", "tablet_has_ku-ro"), ("*624", "line_has_parola"),
              ("*301", "cooccur_sign_ja"), ("ku", "next_quantita"),
              ("a", "line_has_quantita"), ("ja", "line_start"),
              ("ti", "line_has_divisore"), ("i", "line_has_parola"),
              ("e", "site_ZA"), ("ru", "site_HT"), ("se", "site_ZA")}
          and all(h["stabilita"]["split_half_divisioni"] == 200
                  for h in _hyp["ipotesi"])
          and {(h["label"], h["context"],
                h["stabilita"]["split_half_replicazioni"])
               for h in _hyp["ipotesi"]
               if (h["label"], h["context"]) in {
                   ("e", "site_ZA"), ("ki-ro", "tablet_has_ku-ro"),
                   ("*624", "line_has_parola"), ("se", "site_ZA")}}
              == {("e", "site_ZA", 176), ("ki-ro", "tablet_has_ku-ro", 182),
                  ("*624", "line_has_parola", 182), ("se", "site_ZA", 185)},
          str(sorted(_caution)))
    _ka_conc = [h for h in _hyp["ipotesi"]
                if h["label"] == "ka" and h["context"] == "line_has_quantita"]
    check("22 supporto concentrato: ka esattamente 8/10=80% a HT, quindi incluso",
          len(_ka_conc) == 1 and _ka_conc[0]["a"] == 10
          and _ka_conc[0]["stabilita"]["quota_massima_sito"] == 0.8
          and _ka_conc[0]["stabilita"]["sito_quota_massima"] == "HT"
          and _ka_conc[0]["supporto_concentrato"] is True
          and "supporto concentrato" in _ka_conc[0]["frase"],
          str(_ka_conc))
    _exact_perf = {(h["label"], h["context"]): h for h in _hyp_ht13["ipotesi"]}
    check("22 regressione prestazioni: p/q/bootstrap esatti invariati (ro/header, te/divisore)",
          _exact_perf[("ro", "header")]["p"] == 1.4480677935931998e-07
          and _exact_perf[("ro", "header")]["q_fdr"] == 9.571177140736255e-06
          and _exact_perf[("ro", "header")]["bootstrap95_diff"] == [-0.3824, -0.1727]
          and _exact_perf[("te", "line_has_divisore")]["p"] == 2.224560994925318e-06
          and _exact_perf[("te", "line_has_divisore")]["bootstrap95_diff"] == [0.1489, 0.3583],
          str({k: _exact_perf[k] for k in (("ro", "header"), ("te", "line_has_divisore"))}))
    _hyp_en = query_context_hypotheses(db, word="sa-ra2", lang="en")
    check("22 stabilita' IT/EN: badge, x/200, tavolette/siti e quota massima nella frase",
          all(h["stabilita_badge"] in ("stabilità alta", "cautela")
              and "/200 divisioni a metà" in h["frase"]
              and "supporto " in h["frase"] and "quota massima" in h["frase"]
              for h in _hyp["ipotesi"])
          and all(h["stabilita_badge"] in ("high stability", "caution")
                  and "/200 split-half divisions" in h["frase"]
                  and "largest share" in h["frase"]
                  for h in _hyp_en["ipotesi"]),
          str((_hyp["ipotesi"][:1], _hyp_en["ipotesi"][:1])))
    try:
        query_context_hypotheses(db, category="zzz")
        check("22 categoria non valida -> ValueError", False)
    except ValueError:
        check("22 categoria non valida -> ValueError", True)

    # Cache disco prestazioni: chiave dal contenuto DB, invalidazione a
    # scrittura e derivazione top similar senza ricalcolo/divergenze.
    import tempfile as _tempfile_perf
    from database import Database as _PerfDatabase, disk_cache_load as _disk_load, disk_cache_store as _disk_store
    with _tempfile_perf.TemporaryDirectory() as _perf_td:
        _perf_db = _PerfDatabase(str(Path(_perf_td) / "corpus.db"), bootstrap=False)
        _perf_db.add_tablet("PERF1", "ka-u-de-ta VIN 5", mode="translit",
                            provenance="corpus_lineara_xyz", site="HT")
        _disk_store(_perf_db, "perf-check", "v1", {"x": 1}, {"ok": True})
        _perf_hit = _disk_load(_perf_db, "perf-check", "v1", {"x": 1})
        _perf_db.add_tablet("PERF2", "da-ta-ru VIN 3", mode="translit",
                            provenance="corpus_lineara_xyz", site="HT")
        _perf_after_write = _disk_load(_perf_db, "perf-check", "v1", {"x": 1})
        _perf_db.con.close()
    _sim_top2 = similar_expressions(db, top=2)
    check("prestazioni cache revisionata: hit a DB invariato, miss dopo scrittura, similar top derivato identico",
          _perf_hit == {"ok": True} and _perf_after_write is None
          and _sim_top2.risultati == _sim.risultati[:2]
          and _sim_top2.parametri["top"] == 2
          and _sim_top2.evidenza["metrica_esatta"]["candidati_mostrati"] == 2,
          str((_perf_hit, _perf_after_write, _sim_top2.parametri)))

    print("== 1d-ter. comando import/analyze singola tavoletta (2026-12-11) ==")
    import contextlib, io, tempfile
    import knossos_cli
    from database import Database as _CliDatabase
    with tempfile.TemporaryDirectory() as _td:
        _data = Path(_td) / "data"; _data.mkdir()
        _db = _CliDatabase(str(_data / "corpus.db"), bootstrap=False)
        _db.add_tablet("HT13", "ka-u-de-ta VIN 5\nku-ro VIN 5", mode="translit",
                       provenance="corpus_lineara_xyz", source="corpus di prova check",
                       verification="check", site="HT")
        _db.con.close()
        _file = Path(_td) / "MIA_TAVOLETTA.txt"
        _file.write_text("da-ta-ru VIN 5\nke-ra-mi VIN [...]\npa-ta-ne VIN 3\nku-ro VIN 10\n",
                         encoding="utf-8")
        def _run_cli(argv):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    code = knossos_cli.main(argv)
                except SystemExit as e:  # database assente: uscita pulita codice 2
                    code = e.code
            return code, out.getvalue(), err.getvalue()
        _raw_file = Path(_td) / "snapshot.js"
        _raw_bytes = 'var x = [\r\n["HT1", {"words": ["𐘀"]}]\r\n];\r\n'.encode("utf-8")
        _raw_file.write_bytes(_raw_bytes)
        _snapshot_data = Path(_td) / "snapshot-data"
        _code, _out, _err = _run_cli(["init", "--file", str(_raw_file), "--data-dir", str(_snapshot_data)])
        check("CLI init: checksum e copia dello snapshot conservano i byte CRLF",
              _code == 0 and hashlib.sha256(_raw_bytes).hexdigest() in _out
              and (_snapshot_data / "LinearAInscriptions.js").read_bytes() == _raw_bytes,
              _out + _err)
        _code, _out, _err = _run_cli(["import", str(_file), "--id", "MIA1", "--site", "HT",
                                      "--source", "esempio dichiarato", "--data-dir", str(_data)])
        _db = _CliDatabase(str(_data / "corpus.db"), bootstrap=False)
        _mia = _db.get_tablet("MIA1")
        check("CLI import: tavoletta utente importata separata, provenienza testo_incollato e nota dichiarata",
              _code == 0 and _mia and _mia["provenance"] == "testo_incollato"
              and "esempio dichiarato" in _mia["source"]
              and "non verificata" in _mia["verification"]
              and "SHA-256" in _mia["verification"], _out + _err)
        check("CLI import: corpus locale non mescolato (HT13 resta corpus_lineara_xyz)",
              _db.get_tablet("HT13")["provenance"] == "corpus_lineara_xyz", "")
        _db.con.close()
        _code, _out, _err = _run_cli(["analyze", "MIA1", "--data-dir", str(_data)])
        check("CLI analyze MIA1: avvertenze prima, dati/calcoli/ipotesi separati, totale ricostruito differenza 2",
              _code == 0 and _out.index("Avvertenza:") < _out.index("Dati certi")
              and "totale dichiarato 10, somma voci 8, differenza 2" in _out
              and "Ipotesi:" in _out and "knossos export MIA1" in _out, _out + _err)
        _code, _out, _err = _run_cli(["analyze", "HT13", "--json", "--data-dir", str(_data)])
        _analysis = json.loads(_out) if _code == 0 else {}
        check("CLI analyze HT13 --json: funziona anche sul corpus, sezioni complete",
              _code == 0 and _analysis.get("tavoletta", {}).get("provenance") == "corpus_lineara_xyz"
              and set(_analysis) >= {"avvertenze", "dati_certi", "calcoli", "ipotesi", "export",
                                     "racconto_righe", "confronti_corpus",
                                     "confronti_corpus_frasi", "domande_controllo"},
              _out[:300] + _err)
        _dup_code, _dup_out, _dup_err = _run_cli(
            ["import", str(_file), "--id", "MIA1", "--site", "HT", "--data-dir", str(_data)])
        _corp_code, _corp_out, _corp_err = _run_cli(
            ["import", str(_file), "--id", "HT13", "--site", "HT", "--data-dir", str(_data)])
        check("CLI import: duplicato e sovrascrittura corpus rifiutati senza --force",
              _dup_code == 1 and _corp_code == 1
              and "esiste gia' MIA1" in _dup_err and "esiste gia' HT13" in _corp_err,
              _dup_err + _corp_err)
        _bad = Path(_td) / "grande.txt"; _bad.write_bytes(b"x" * (knossos_cli.MAX_TABLET_FILE_BYTES + 1))
        _bad_code, _bad_out, _bad_err = _run_cli(
            ["import", str(_bad), "--id", "BIG1", "--data-dir", str(_data)])
        _missing_code, _missing_out, _missing_err = _run_cli(
            ["import", str(_file), "--id", "NEW1", "--data-dir", str(Path(_td) / "assente")])
        check("CLI import: file troppo grande rifiutato e database assente spiegato con knossos init",
              _bad_code == 2 and "Limite" in _bad_err
              and _missing_code == 2 and "knossos init" in _missing_err,
              _bad_err + _missing_err)
        _3d_code, _3d_out, _3d_err = _run_cli(
            ["analyze", "MIA1", "--3d", "--no-open", "--data-dir", str(_data)])
        _3d_file = _data / "tablets" / "MIA1-3d.html"
        _3d_html = _3d_file.read_text(encoding="utf-8") if _3d_file.is_file() else ""
        check("CLI analyze MIA1 --3d: pagina locale autonoma, avvertenze prima, ipotesi separate",
              _3d_code == 0 and _3d_file.is_file()
              and "Tavoletta interattiva creata" in _3d_out
              and "Avvertenze, prima di tutto" in _3d_html
              and "non verificata" in _3d_html
              and "Ipotesi separate, non incise sulla tavoletta" in _3d_html
              and "k3d-clay" in _3d_html and "k3d-face-a" in _3d_html,
              _3d_out + _3d_err)
        check("CLI analyze --3d: segni toccabili, rotazione, zoom, vista semplice, banner prova, niente innerHTML",
              all(x in _3d_html for x in (
                  "k3d-sign", "pointerdown", "pinch", "k3d-simple",
                  "Prova tua: ordine modificato da te", "min-height:44px",
                  "prefers-reduced-motion", "Stima del modello, non verita'"))
              and "innerHTML" not in _3d_html
              and "http://" not in _3d_html and "https://" not in _3d_html,
              "")
        _ht_code, _ht_out, _ht_err = _run_cli(
            ["analyze", "HT13", "--3d", "--no-open", "--lang", "en",
             "--output", str(Path(_td) / "HT13.html"), "--data-dir", str(_data)])
        _ht_html = (Path(_td) / "HT13.html").read_text(encoding="utf-8") \
            if (Path(_td) / "HT13.html").is_file() else ""
        check("CLI analyze HT13 --3d --lang en: pagina inglese, totale e provenienza presenti",
              _ht_code == 0 and "Interactive tablet" in _ht_html
              and "Warnings first" in _ht_html
              and "corpus di prova check" in _ht_html,
              _ht_out + _ht_err)
        check("CLI analyze --3d: analisi locale sul momento e frasi umane, codice segno solo nei dati completi chiusi",
              all(x in _3d_html for x in (
                  "Cosa dice questa tavoletta, in parole semplici",
                  "Analisi fatta ora, qui nella pagina",
                  "function analysis()", "function localTotals(units)",
                  "Questo e' un suono: si legge", "Questo segno indica",
                  "Qui manca un pezzo della tavoletta",
                  "Tipo di segno: sillabogramma", "Tipo di segno: logogramma",
                  "Dati completi per i ricercatori",
                  "L'analisi e' rifatta sul tuo ordine di prova"))
              and '<details class="k3d-complete">' in _3d_html
              and '<details class="k3d-complete" open' not in _3d_html
              and _3d_html.count("L.sign_code") == 1
              and "parts.push(L.sign_code" not in _3d_html,
              "")
        check("CLI analyze HT13 --3d --lang en: analisi locale e frasi umane in inglese",
              all(x in _ht_html for x in (
                  "What this tablet says, in plain words",
                  "Analysis made now, here in the page",
                  "This is a sound: it reads", "This sign stands for",
                  "Complete data for researchers")),
              "")
        _rich_code, _rich_out, _rich_err = _run_cli(
            ["analyze", "MIA1", "--data-dir", str(_data)])
        check("CLI analyze ricco: racconto riga per riga, confronti corpus con base, domande controllo",
              _rich_code == 0
              and "Racconto riga per riga" in _rich_out
              and "Riga 4: parola del totale ku-ro, segno: il vino, quantita' 10" in _rich_out
              and "Confronti con tutto il corpus, con la base dei numeri" in _rich_out
              and "Base del confronto:" in _rich_out
              and "Domande utili di controllo:" in _rich_out
              and "non compare nel corpus locale" in _rich_out,
              _rich_out + _rich_err)
        check("CLI analyze --3d ricco: confronti incorporati, domande semplici locali, non lo sappiamo onesto",
              all(x in _3d_html for x in (
                  "Racconto riga per riga", "Confronti con tutto il corpus",
                  "Domande utili di controllo", "Chiedi in parole semplici",
                  "function corpusComparisons()", "function answerQuestion(raw)",
                  "function lineStory()", "Quanto vino, grano o olio",
                  "Non lo sappiamo: leggiamo i suoni delle parole",
                  "vista prudente che non si fida troppo dei siti piccoli",
                  "Solidita': ipotesi compatibile ma non provata"))
              and "innerHTML" not in _3d_html, "")
        check("CLI analyze HT13 --3d --lang en ricco: confronti e domande in inglese",
              all(x in _ht_html for x in (
                  "Line-by-line account", "Comparisons with the whole corpus",
                  "Useful checking questions", "Ask in plain words",
                  "How much wine, grain or oil is here?")), "")
        check("Ipotesi contesto: sezione e pulsante pagina locale, livello (b), mai significato",
              all(x in _3d_html for x in (
                  "Ipotesi sul contesto dei simboli", "k3d-context-button",
                  "function contextHypotheses()",
                  "compatibili ma non provati",
                  "non che cosa significa"))
              and "innerHTML" not in _3d_html, "")
        check("Ipotesi contesto EN: sezione e pulsante in inglese",
              all(x in _ht_html for x in (
                  "Context hypotheses for the symbols",
                  "not what it means")), "")
        check("CLI analyze: ipotesi contesto livello (b) o nessuna sopra cancello, dichiarata",
              "Ipotesi sul contesto dei simboli, livello (b) non provate:" in _rich_out
              and ("livello (b) compatibile ma non provato" in _rich_out
                   or "Nessuna ipotesi di contesto supera il cancello severo" in _rich_out),
              _rich_out + _rich_err)
        _hyp_code, _hyp_out, _hyp_err = _run_cli(
            ["hypotheses", "--tablet", "HT13", "--limit", "2",
             "--data-dir", str(_data)])
        _hypj_code, _hypj_out, _hypj_err = _run_cli(
            ["hypotheses", "--category", "zzz", "--data-dir", str(_data)])
        check("CLI hypotheses strumento 22: comando dedicato, avvertenze e categoria non valida chiara",
              _hyp_code == 0
              and "22. Ipotesi sul contesto dei simboli" in _hyp_out
              and "mai che cosa significa" in _hyp_out
              and "Confronti provati:" in _hyp_out
              and "Etichette di stabilità:" in _hyp_out
              and _hypj_code == 2 and "category non valida" in _hypj_err,
              _hyp_out + _hyp_err + _hypj_err)
        _conf_code, _conf_out, _conf_err = _run_cli(
            ["analyze", "MIA1", "--3d", "--json", "--data-dir", str(_data)])
        check("CLI analyze: --3d e --json insieme rifiutati con spiegazione semplice",
              _conf_code == 2 and "Scegli una sola uscita" in _conf_err,
              _conf_out + _conf_err)
        _src_code, _src_out, _src_err = _run_cli(
            ["sources", "--year", "1900", "--data-dir", str(_data)])
        _exp_code, _exp_out, _exp_err = _run_cli(
            ["export", "ZZZ999", "--format", "json", "--data-dir", str(_data)])
        check("CLI bugfix: sources --year 1900 pulito con --data-dir; export inesistente errore, niente traceback/successo vuoto",
              _src_code == 2 and "nessuna fonte nell'anno 1900" in _src_err
              and "Traceback" not in _src_err
              and _exp_code == 1 and "non trovata" in _exp_err and _exp_out == "",
              _src_out + _src_err + _exp_out + _exp_err)
        _port_code, _port_out, _port_err = _run_cli(
            ["serve", "--port", "99999", "--data-dir", str(_data)])
        _bad_out = _data / "cartella-inesistente" / "export.json"
        _wexp_code, _wexp_out, _wexp_err = _run_cli(
            ["export", "HT13", "--format", "json", "--output", str(_bad_out),
             "--data-dir", str(_data)])
        from database import Database as _Db, db_content_fingerprint as _fp
        _mem1, _mem2 = _Db(":memory:", bootstrap=False), _Db(":memory:", bootstrap=False)
        _cache_ok = (_fp(_mem1) != _fp(_mem2)
                     and ".knossos-cache/" in (BASE / ".gitignore").read_text(encoding="utf-8"))
        _mem1.con.close(); _mem2.con.close()
        _init_dir = _data / "init-preserva"
        _init_dir.mkdir()
        (_init_dir / "corpus.db").write_bytes(b"SENTINEL")
        (_init_dir / "bad.js").write_text("non un corpus", encoding="utf-8")
        _init_code, _init_out, _init_err = _run_cli(
            ["init", "--force", "--file", str(_init_dir / "bad.js"),
             "--data-dir", str(_init_dir)])
        _init_ok = (_init_code == 1
                    and (_init_dir / "corpus.db").read_bytes() == b"SENTINEL"
                    and "non modificato" in _init_err)
        check("Robustezza/cache: porta serve ed export non scrivibile senza traceback; init invalido preserva DB; fingerprint distingue DB memoria; cache derivata ignorata da git",
              _port_code == 2 and "Porta non valida" in _port_err
              and "Traceback" not in _port_err
              and _wexp_code == 1 and "Export non scritto" in _wexp_err
              and "Traceback" not in _wexp_err and not _bad_out.exists()
              and _cache_ok and _init_ok,
              _port_err + _wexp_err + _init_err)

    print("== 1e. fonti accademiche salvate nella piattaforma 19 (2026-12-10, ACADEMIC_SOURCES.md) ==")
    from advanced_algorithms import academic_sources
    _ac = academic_sources()
    _acm = _ac.evidenza["metrica_esatta"]
    _ac_data = json.loads((BASE / "academic_sources.json").read_text(encoding="utf-8"))
    check("19 fonti accademiche: file dati 55 voci, totale dichiarato 55, nessun duplicato di id",
          _ac_data["totale_fonti"] == 55 and len(_ac_data["fonti"]) == 55
          and len({s["id"] for s in _ac_data["fonti"]}) == 55, str(_ac_data["totale_fonti"]))
    check("19 fonti accademiche: per categoria 25 articoli, 7 atti, 5 monografie, 5 risorse progetto, 3 edizioni primarie, 3 capitoli handbook, 2 dataset, 2 istituzionali, 2 tesi, 1 preprint",
          _acm["conteggi_per_categoria"] == {"articolo_peer_reviewed": 25, "atti_convegno": 7,
                                             "capitolo_handbook": 3, "dataset": 2,
                                             "edizione_primaria": 3, "istituzionale": 2,
                                             "monografia": 5, "preprint": 1,
                                             "risorsa_progetto": 5, "tesi_dottorato": 2}, str(_acm["conteggi_per_categoria"]))
    check("19 fonti accademiche: per anno 2026 = 10, 2024 = 6, 2025 = 6, 2010 = 2 (19 anni distinti, 49 voci con anno)",
          _acm["conteggi_per_anno"]["2026"] == 10 and _acm["conteggi_per_anno"]["2024"] == 6
          and _acm["conteggi_per_anno"]["2025"] == 6 and _acm["conteggi_per_anno"]["2010"] == 2
          and len(_acm["conteggi_per_anno"]) == 19
          and _acm["fonti_senza_anno"] == 6, str(_acm["conteggi_per_anno"]))
    check("19 fonti accademiche: ogni voce ha titolo, autori, categoria e sezione; 13 senza DOI ne' URL e 6 senza anno sono campi null dichiarati in 'note', non inventati",
          all(s.get("titolo") and s.get("autori") and s.get("sezione") for s in _ac_data["fonti"])
          and _acm["fonti_senza_doi_ne_url"] == 13
          and all(s.get("note") for s in _ac_data["fonti"] if not s.get("doi") and not s.get("url"))
          and all(s.get("note") for s in _ac_data["fonti"] if s.get("anno") is None),
          str([s["id"] for s in _ac_data["fonti"] if not s.get("doi") and not s.get("url")]))
    check("19 fonti accademiche: filtri categoria=atti_convegno (7), capitolo_handbook (3), istituzionale (2) e anno=2026 (10); preprint = Tsirkas 2026",
          len(academic_sources(category="atti_convegno").risultati) == 7
          and len(academic_sources(category="capitolo_handbook").risultati) == 3
          and len(academic_sources(category="istituzionale").risultati) == 2
          and len(academic_sources(year=2026).risultati) == 10
          and academic_sources(category="preprint").risultati[0]["id"] == "tsirkas-2026", "")
    try:
        academic_sources(category="decifrazione")
        check("19 fonti accademiche: categoria non valida -> ValueError", False)
    except ValueError:
        check("19 fonti accademiche: categoria non valida -> ValueError", True)

    print("== 1f. contesto storico generale 20 (2026-12-10, solo storia) ==")
    from advanced_algorithms import historical_context
    _hc = historical_context()
    _hcm = _hc.evidenza["metrica_esatta"]
    _hc_data = json.loads((BASE / "minoan_imprint.json").read_text(encoding="utf-8"))
    _hc_entries = _hc_data["contesto_storico_generale"]
    check("20 contesto storico: file dati 26 voci, per tema 4 cronologia / 6 palazzi / 4 societa' / 5 economia / 4 religione / 3 fine",
          len(_hc_entries) == 26
          and _hcm["conteggi_per_tema"] == {"cronologia": 4, "economia_commercio": 5, "fine": 3,
                                            "palazzi": 6, "religione": 4, "societa_politica": 4},
          str(_hcm["conteggi_per_tema"]))
    check("20 contesto storico: ogni voce ha tema valido, valore, fonte attendibile e livello (a)/(b)",
          all(e.get("tema") in ("cronologia", "palazzi", "societa_politica",
                                "economia_commercio", "religione", "fine")
              and e.get("voce") and e.get("valore") and e.get("fonte")
              and e.get("livello") in ("a", "b") for e in _hc_entries), "")
    check("20 contesto storico: NESSUNA voce sul sistema di scrittura (niente lineare/segno/glossa/frazione/trascrizione/decifrazione/sillabogramma/logogramma)",
          not any(w in (e.get("valore", "") + " " + e.get("nota", "")).lower()
                  for e in _hc_entries
                  for w in ("lineare", "segno", "glossa", "frazione", "trascri",
                            "decifr", "sillabogramm", "logogramm")), "")
    check("20 contesto storico: UNESCO presente con URL ufficiale (whc.unesco.org/en/list/1733/), 4 voci cronologia e 4 religione",
          any(e["voce"] == "unesco_sei_centri" and e.get("url") == "https://whc.unesco.org/en/list/1733/"
              for e in _hc_entries)
          and len(historical_context(tema="cronologia").risultati) == 4
          and len(historical_context(tema="religione").risultati) == 4, "")
    check("20 contesto storico: la sezione contesto_storico_generale e' aggiunta senza rimuovere le altre chiavi di minoan_imprint.json",
          len(_hc_data) >= 2 and "contesto_storico_generale" in _hc_data, str(sorted(_hc_data.keys())))
    try:
        historical_context(tema="scrittura")
        check("20 contesto storico: tema non valido -> ValueError", False)
    except ValueError:
        check("20 contesto storico: tema non valido -> ValueError", True)

    print("== 2. TestClient: tutti gli endpoint ==")
    from fastapi.testclient import TestClient
    import main as main_mod
    from main import create_app
    c = TestClient(create_app(":memory:"))
    urls = ["/", "/api/health", "/api/stats", "/api/tablets", "/api/tablets?limit=2&offset=1",
            "/api/tablets/HT13", "/api/kwic?sign=ku", "/api/kober", "/api/linearb?word=pa-i-to",
            "/api/linearb/scan", "/api/advanced/similarity?target=AB118", "/api/advanced/network",
            "/api/advanced/entropy", "/api/advanced/bivalence", "/api/advanced/multiface/HT122b",
            "/api/advanced/collocations", "/api/advanced/cooccurrences", "/api/advanced/sign-ngrams",
            "/api/advanced/distribution", "/api/advanced/zipf", "/api/advanced/anomalies",
            "/api/advanced/site-commodity", "/api/advanced/formulas", "/api/advanced/lacunae",
            "/api/advanced/cross-source", "/api/advanced/cross-source?tablet_id=HT13",
            "/api/advanced/cross-source/summary", "/api/advanced/similar-expressions",
            "/api/advanced/context-hypotheses?tablet_id=HT13&limit=2",
            "/api/advanced/academic-sources",
            "/api/advanced/academic-sources?category=preprint", "/api/advanced/academic-sources?year=2026",
            "/api/advanced/academic-sources/summary",
            "/api/advanced/historical-context", "/api/advanced/historical-context?tema=religione",
            "/api/advanced/historical-context/summary",
            "/api/advanced/sign-type?tablet_id=HT13&unit_seq=0&include_synthetic=true",
            "/api/advanced/sign-type?word=AB081+AB002&position=0",
            "/api/export/csv-kwic?sign=ku", "/api/export/csv-units?tablet=HT13",
            "/api/export/json?tablet=HT13", "/api/export/epidoc?tablet=HT13"]
    bad = [(u, c.get(u).status_code) for u in urls if c.get(u).status_code != 200]
    check(f"GET: {len(urls)} controlli HTTP 200", not bad, str(bad))
    r = c.post("/api/advanced/gaps", json={"tablet_id": "HT13"})
    check("POST /api/advanced/gaps HT13: 200", r.status_code == 200, str(r.status_code))
    r = c.post("/api/analyze", json={"tablet_id": "HT13"})
    check("POST /api/analyze HT13: 200, nessuna R4/R5/R6 inventata",
          r.status_code == 200 and r.json()["ipotesi_analitiche_modello"]["regole_applicate"] == [])
    # Regressione 2026-12-13: paste/URL API non devono sovrascrivere il
    # corpus. Copia temporanea del DB corpus completo gia' importato sopra.
    import sqlite3 as _sqlite3
    import tempfile as _tempfile
    import scraper as _scraper_mod
    _api_context_hyp = {}
    with _tempfile.TemporaryDirectory() as _td_api, contextlib.ExitStack() as _api_stack:
        _path_api = str(Path(_td_api) / "corpus.db")
        _dst_api = _sqlite3.connect(_path_api)
        db.con.backup(_dst_api)
        _dst_api.close()
        _cc = _api_stack.enter_context(TestClient(create_app(_path_api)))
        _before = _cc.get("/api/stats").json()
        _r = _cc.post("/api/import/paste", json={
            "tablet_id": "HT13", "text": "ka-u-de-ta VIN 5\nku-ro VIN 5", "force": True})
        _after = _cc.get("/api/stats").json()
        check("API paste HT13: HTTP 409 anche con force, corpus invariato 1.712/7.984/11.025",
              _r.status_code == 409 and "esiste gia' HT13" in _r.json().get("detail", "")
              and "already exists" in _r.json().get("detail", "")
              and _before["tavolette_reali"] == _after["tavolette_reali"] == 1712
              and _before["unita_reali"] == _after["unita_reali"] == 7984
              and _before["token_reali"] == _after["token_reali"] == 11025
              and _cc.get("/api/tablets/HT13").json()["tavoletta"]["provenance"] == "corpus_lineara_xyz",
              f"{_r.status_code} {_r.text[:200]} {_after}")
        _r = _cc.post("/api/import/paste", json={
            "tablet_id": "MIAAPI1", "text": "da-ta-ru VIN 5\nku-ro VIN 5"})
        _stats_new = _cc.get("/api/stats").json()
        _mia_api = _cc.get("/api/tablets/MIAAPI1").json()["tavoletta"]
        check("API paste nuova MIAAPI1: separata/non verificata, denominatori corpus invariati",
              _r.status_code == 200 and _mia_api["provenance"] == "testo_incollato"
              and "non verificata" in _mia_api["verification"]
              and _stats_new["tavolette_reali"] == 1712
              and _stats_new["unita_reali"] == 7984 and _stats_new["token_reali"] == 11025
              and _stats_new["tavolette_per_provenienza"].get("testo_incollato") == 1,
              f"{_r.status_code} {_r.text[:200]} {_stats_new}")
        _dup = _cc.post("/api/import/paste", json={
            "tablet_id": "MIAAPI1", "text": "da-ta-ru VIN 9\nku-ro VIN 9"})
        _force = _cc.post("/api/import/paste", json={
            "tablet_id": "MIAAPI1", "text": "da-ta-ru VIN 9\nku-ro VIN 9", "force": True})
        _stats_dup = _cc.get("/api/stats").json()
        check("API paste duplicato utente: HTTP 409 senza e con force, nessun force API",
              _dup.status_code == 409 and _force.status_code == 409
              and _stats_dup["tavolette_reali"] == 1712
              and _stats_dup["unita_reali"] == 7984 and _stats_dup["token_reali"] == 11025,
              f"{_dup.status_code}/{_force.status_code} {_stats_dup}")
        _saved_http_get = _scraper_mod.http_get
        try:
            _scraper_mod.http_get = lambda url: (
                '["HT13", {"name": "HT13", "words": ["ka-u-de-ta", "VIN", "5"]}]')
            _url_r = _cc.post("/api/import/url", json={
                "url": "https://lineara.xyz/LinearAInscriptions.js", "tablet_id": "HT13",
                "force": True})
        finally:
            _scraper_mod.http_get = _saved_http_get
        _stats_url = _cc.get("/api/stats").json()
        check("API import URL esistente HT13: HTTP 409, nessuna scrittura parziale, corpus invariato",
              _url_r.status_code == 409
              and _stats_url["tavolette_reali"] == 1712
              and _stats_url["unita_reali"] == 7984 and _stats_url["token_reali"] == 11025
              and _cc.get("/api/tablets/HT13").json()["tavoletta"]["provenance"] == "corpus_lineara_xyz",
              f"{_url_r.status_code} {_url_r.text[:200]} {_stats_url}")
        _api_context_hyp = _cc.get(
            "/api/advanced/context-hypotheses?tablet_id=HT13&limit=2").json()
        _big_lines = "\n".join(["ka VIN 1"] * 501)
        _big_bytes = "x" * (256 * 1024 + 1)
        _lim_a = _cc.post("/api/analyze", json={"text": _big_lines})
        _lim_p = _cc.post("/api/import/paste", json={
            "tablet_id": "BIGBUG1", "text": _big_bytes})
        _lim_g = _cc.post("/api/advanced/gaps", json={"text": _big_lines})
        check("API limiti testo: analyze/paste/gaps oltre 256 KB o 500 righe -> 400 IT/EN, paste senza scrittura parziale",
              _lim_a.status_code == _lim_p.status_code == _lim_g.status_code == 400
              and all("Testo troppo lungo" in r.json().get("detail", "")
                      and "Text too long" in r.json().get("detail", "")
                      and "256 KB" in r.json().get("detail", "")
                      and "500" in r.json().get("detail", "")
                      for r in (_lim_a, _lim_p, _lim_g))
              and _cc.get("/api/tablets/BIGBUG1").status_code == 404,
              f"{_lim_a.status_code}/{_lim_p.status_code}/{_lim_g.status_code} {_lim_p.text[:200]}")
        _exp_missing = [_cc.get(f"/api/export/{kind}?tablet=ZZZ999")
                        for kind in ("json", "csv-units", "epidoc")]
        check("API export tavoletta inesistente: JSON/CSV/EpiDoc 404, mai successo vuoto",
              all(r.status_code == 404 and "non trovata" in r.json().get("detail", "")
                  and "not found" in r.json().get("detail", "")
                  for r in _exp_missing),
              str([(r.status_code, r.text[:120]) for r in _exp_missing]))
    t = c.get("/api/tablets").json()
    check("paginazione default: limit=200, offset=0, totale=14 (seed), n=14",
          t["limit"] == 200 and t["offset"] == 0 and t["totale"] == 14 and t["n"] == 14, str(t))
    check("paginazione: limit=2&offset=1 -> n=2, offset=1",
          (lambda d: d["n"] == 2 and d["offset"] == 1)(c.get("/api/tablets?limit=2&offset=1").json()))
    check("validazione: limit=abc -> 422 (FastAPI)", c.get("/api/tablets?limit=abc").status_code == 422)
    check("errore 400 uniforme: level non valido", c.get("/api/advanced/similarity?target=x&level=zzz").status_code == 400)
    check("22 endpoint: filtri e diagnostica standard; categoria non valida -> 400",
          (lambda d: d["algoritmo"].startswith("22.")
           and "diagnostica_standard" in d
           and d["evidenza"]["metrica_esatta"]["confronti_eleggibili"] >= 0
           and d["evidenza"]["metrica_esatta"]["stabilita"]["alta"] == 63
           and d["evidenza"]["metrica_esatta"]["stabilita"]["cautela"] == 11
           and d["evidenza"]["metrica_esatta"]["stabilita"]["supporto_concentrato"] == 33
           and all("stabilita_badge" in r and "/200 divisioni a metà" in r["frase"]
                   for r in d["risultati"])
           and "mai che cosa significa" in d["avvisi"][0])(
              _api_context_hyp)
          and c.get("/api/advanced/context-hypotheses?category=zzz").status_code == 400)
    check("Smart Query API: HT013/*118/ku-ro risolti, GRA ambiguo dichiarato",
          (lambda a, b, d, g: a["risoluzione"]["scelto"]["id"] == "HT13"
           and b["risoluzione"]["scelto"]["id"] == "AB118"
           and d["risoluzione"]["scelto"]["tipo"] == "parola"
           and g["risultato"] is None and g["risoluzione"]["ambiguo"]
           and len(g["risoluzione"]["candidati"]) == 2)(
              c.get("/api/inspect?q=HT013").json(),
              c.get("/api/inspect?q=*118").json(),
              c.get("/api/inspect?q=ku-ro").json(),
              c.get("/api/inspect?q=GRA").json()))
    check("Dossier API HT122B: faccia HT122A collegata e dichiarata; HT13 nessuna faccia inventata",
          (lambda a, b: a["facce"]["facce_collegate"][0]["id"] == "HT122A"
           and "Collegata automaticamente" in a["facce"]["avviso"]
           and b["facce"]["facce_collegate"] == []
           and "nessuna faccia inventata" in b["facce"]["avviso"])(
              c.get("/api/dossier/HT122B").json(),
              c.get("/api/dossier/HT13").json()))
    check("Preset API: similar conservativo soglia 0,80, esplicito vince; mode invalido 400",
          c.get("/api/advanced/similar-expressions?mode=conservativo").json()["profilo"]["parametri"]["similar_threshold"] == 0.80
          and c.get("/api/advanced/similar-expressions?mode=conservativo&threshold=0.9").json()["profilo"]["parametri"]["similar_threshold"] == 0.9
          and c.get("/api/advanced/similar-expressions?mode=zzz").status_code == 400)
    check("errore 404 uniforme: tavoletta inesistente", c.get("/api/tablets/NOPE").status_code == 404)

    print("== 3. errore 502 generico, senza leak ==")
    saved = main_mod.fetch_corpus
    try:
        def _boom(db):
            raise RuntimeError("segreto interno /tmp/xyz password=abc")
        main_mod.fetch_corpus = _boom
        r = c.post("/api/import/corpus")
        check("502 con dettaglio generico, senza dettagli interni nella risposta",
              r.status_code == 502 and r.json().get("detail") == "Errore interno del server"
              and "segreto" not in r.text and "password" not in r.text, r.text[:200])
    finally:
        main_mod.fetch_corpus = saved

    print("== 4. OpenAPI ==")
    r = c.get("/openapi.json")
    paths = sorted(r.json()["paths"])
    check("OpenAPI: 40 percorsi (39 route + /)", len(paths) == 40, str(paths))
    check("OpenAPI: tutti i 5 nuovi endpoint presenti",
          all(p in paths for p in ("/api/advanced/cooccurrences", "/api/advanced/sign-ngrams",
                                   "/api/advanced/distribution", "/api/advanced/zipf", "/api/advanced/anomalies")))
    check("OpenAPI: i 2 endpoint delle fonti accademiche 19 presenti (academic-sources, academic-sources/summary)",
          all(p in paths for p in ("/api/advanced/academic-sources",
                                   "/api/advanced/academic-sources/summary")))
    check("OpenAPI: i 2 endpoint del contesto storico 20 presenti (historical-context, historical-context/summary)",
          all(p in paths for p in ("/api/advanced/historical-context",
                                   "/api/advanced/historical-context/summary")))
    check("OpenAPI: i 5 endpoint dell'espansione 15-18 presenti (site-commodity, formulas, lacunae, cross-source, cross-source/summary)",
          all(p in paths for p in ("/api/advanced/site-commodity", "/api/advanced/formulas",
                                   "/api/advanced/lacunae", "/api/advanced/cross-source",
                                   "/api/advanced/cross-source/summary")))
    check("OpenAPI: endpoint strumento 21 similar-expressions presente",
          "/api/advanced/similar-expressions" in paths)
    check("OpenAPI: endpoint strumento 22 context-hypotheses presente",
          "/api/advanced/context-hypotheses" in paths)
    check("OpenAPI: endpoint Smart Query e dossier presenti",
          "/api/inspect" in paths and "/api/dossier/{tablet_id}" in paths)
    check("OpenAPI: endpoint v3/v4 sign-type presente",
          "/api/advanced/sign-type" in paths)
    check("OpenAPI: /api/advanced/logogram-candidates ASSENTE — endpoint D6' rimosso 2026-12-10 (ml/FALSE_POSITIVES_CLARIFICATION.md)",
          "/api/advanced/logogram-candidates" not in paths)
    check("HTTP 404: /api/advanced/logogram-candidates rimosso (non piu' esposto)",
          c.get("/api/advanced/logogram-candidates").status_code == 404)
    check("OpenAPI: /docs raggiungibile", c.get("/docs").status_code == 200)

    _html_bugfix = (BASE / "static" / "index.html").read_text(encoding="utf-8")
    _purpose_keys = sorted(set(re.findall(r'data-i18n="(purpose_[^"]+)"', _html_bugfix)))
    _purpose_match = re.search(
        r'<script type="application/json" id="purpose-data">(.*?)</script>',
        _html_bugfix, re.S)
    _purpose = json.loads(_purpose_match.group(1)) if _purpose_match else {}
    check("UI purpose: 32 chiavi, 32 testi IT/EN non vuoti, lingua riapplicata dopo fusione dati",
          len(_purpose_keys) == 32
          and sorted("purpose_" + k for k in _purpose) == _purpose_keys
          and all(len(v) == 2 and v[0] and v[1] for v in _purpose.values())
          and 'if(typeof setLang==="function") setLang(LANG);' in _html_bugfix,
          str((len(_purpose_keys), len(_purpose))))
    _nb_src = []
    for _nb_name in ("knossos_algorithm_en.ipynb", "knossos_algorithm_it.ipynb"):
        _nb = json.loads((BASE / "notebooks" / _nb_name).read_text(encoding="utf-8"))
        _nb_src.append("\n".join("".join(cell.get("source", []))
                                 for cell in _nb["cells"]))
    _pyproject = (BASE / "pyproject.toml").read_text(encoding="utf-8")
    check("Notebook 3D EN/IT: IPython opzionale con fallback senza errore; extra notebook dichiarato",
          all("except ImportError:" in src and "def display(obj):" in src
              and 'knossos-algorithm[notebook]' in src for src in _nb_src)
          and '[project.optional-dependencies]' in _pyproject
          and 'notebook = ["ipython>=8"]' in _pyproject, "")
    _workflow = (BASE / ".github" / "workflows" / "check.yml").read_text(encoding="utf-8")
    _ci_pairs = re.findall(r'- os: (\S+)\s+python-version: "([^"]+)"', _workflow)
    check("CI cross-platform ottimizzata: matrice 5 job Ubuntu/Windows Python 3.10-3.12, macOS sospeso, rete manuale su 2 sistemi, cache/timeout/concurrency/permessi minimi, azioni v7",
          sorted(_ci_pairs) == [
              ("ubuntu-latest", "3.10"), ("ubuntu-latest", "3.11"), ("ubuntu-latest", "3.12"),
              ("windows-latest", "3.10"), ("windows-latest", "3.12"),
          ]
          and all(x in _workflow for x in ("ubuntu-latest", "windows-latest",
              '"3.10"', '"3.11"', '"3.12"', "workflow_dispatch", "knossos init",
              "python check_all.py", "PYTHONUTF8", "contents: read",
              "cancel-in-progress: ${{ github.event_name == 'pull_request' }}",
              "fail-fast: false", "timeout-minutes: 15", "timeout-minutes: 25",
              "cache: pip", "cache-dependency-path: pyproject.toml",
              "persist-credentials: false", "actions/checkout@v7",
              "actions/setup-python@v7", "actions/upload-artifact@v7",
              "retention-days: 7"))
          and "macos-latest" not in _workflow
          and _workflow.count("fail-fast: false") == 2
          and "./check.sh" not in _workflow and "shell: bash" not in _workflow
          and "pip install --upgrade pip" not in _workflow, "")
    _strategy = (BASE / "STRATEGY.md").read_text(encoding="utf-8")
    _citation = (BASE / "CITATION.cff").read_text(encoding="utf-8")
    _version_files = ["pyproject.toml", "CITATION.cff", ".zenodo.json", "README.md",
                      "knossos_cli.py", "main.py",
                      "notebooks/knossos_algorithm_en.ipynb",
                      "notebooks/knossos_algorithm_it.ipynb"]
    check("Documenti bugfix: STRATEGY corrente con Vercel escluso; CITATION identifica il progetto; versione 0.1.0 coerente in 8 file",
          "Aggiornato: 2026-12-14" in _strategy
          and "Vercel è escluso proprio" in _strategy
          and "94,0/100" in _strategy
          and 'title: "Knossos Algorithm"' in _citation
          and 'repository-code: "https://github.com/vincenttt244/knossos-algorithm"' in _citation
          and all("0.1.0" in _v and "0.1.0a1" not in _v
                  for _v in ((BASE / _f).read_text(encoding="utf-8")
                             for _f in _version_files)), "")

    print("== 5. UI statica ==")
    html = (BASE / "static" / "index.html").read_text(encoding="utf-8")
    # Definizione uniforme del conteggio id (revisione packaging 2026-12-11):
    # id DOM = attributi id="..." nel markup, incluso l'elemento
    # <script type="application/json" id="purpose-data"> (e' un elemento
    # DOM a tutti gli effetti): 241 occorrenze, 241 unici, 0 duplicati.
    # Conteggio grezzo nel testo del file: 242 occorrenze di attributo id,
    # perche' si aggiunge id='n' con apici singoli dentro una data-URI SVG
    # inline (non un elemento DOM). Inoltre la stringa "purpose-data"
    # compare 2 volte nel file (definizione + getElementById nello script)
    # ma e' 1 solo id DOM: chi conta le occorrenze testuali ottiene 242,
    # chi conta gli id DOM ottiene 241. Vale la definizione DOM qui sotto.
    ids = re.findall(r'id="([^"]+)"', html)
    ids_occorrenze_grezze = ids + re.findall(r"id='([^']+)'", html)
    # 2026-12-11 punto 6: NIENTE conteggio fisso (fragile: aggiungere un
    # pulsante o un'etichetta non deve rompere il test). Restano i controlli
    # strutturali: 0 duplicati DOM, purpose-data esattamente 1 volta come
    # id DOM, occorrenze grezze = id DOM + id='n' della data-URI, e tutti
    # gli id funzionali richiesti presenti (vedi i check per sezione qui
    # sotto). Il numero corrente e' registrato, con soglia larga >= 150.
    check("UI: 0 id duplicati nel DOM (definizione: id=\"...\" nel markup, purpose-data incluso)",
          len(ids) == len(set(ids)) and ids.count("purpose-data") == 1,
          f"{len(ids)} occorrenze DOM, {len(set(ids))} unici, "
          f"purpose-data x{ids.count('purpose-data')}")
    check("UI: occorrenze grezze id nel file = id DOM + id='n' data-URI SVG (264 = 263 + 1 al 2026-12-12)",
          len(ids_occorrenze_grezze) == len(ids) + 1 and "n" in ids_occorrenze_grezze
          and html.count("purpose-data") == 2,
          f"grezze {len(ids_occorrenze_grezze)}, DOM {len(ids)}, "
          f"purpose-data nel testo x{html.count('purpose-data')}")
    check("UI: numero di id DOM in intervallo ragionevole (>= 150; valore corrente registrato, non soglia esatta)",
          len(ids) >= 150, f"{len(ids)} id DOM (atteso >= 150; ultimo valore verificato 263 il 2026-12-12)")
    print(f"    (nota: id DOM correnti = {len(ids)} unici / {len(ids)} occorrenze; "
          f"occorrenze grezze nel file = {len(ids_occorrenze_grezze)})")
    check("UI: 15 sezioni (14 + sec-example-tablets 2026-12-11)", len(re.findall(r'id="(sec-[^"]+)"', html)) == 15)
    new_ids = ["cooc-minfreq", "btn-cooccurrences", "out-cooccurrences", "ngram-n", "btn-ngrams",
               "out-ngrams", "btn-distribution", "out-distribution", "btn-zipf", "out-zipf",
               "btn-anomalies", "out-anomalies"]
    check("UI: id dei 5 nuovi algoritmi presenti", all(i in ids for i in new_ids))
    exp_ids = ["btn-site-commodity", "out-site-commodity", "frm-min-tablets", "frm-top",
               "btn-formulas", "out-formulas", "lac-top", "btn-lacunae", "out-lacunae",
               "cs-tablet", "btn-cross-source", "btn-cross-summary", "out-cross-source", "out-cross-summary"]
    check("UI: id dell'espansione 15-18 presenti (14 id + sezione sec-research-expansion)",
          all(i in ids for i in exp_ids) and "sec-research-expansion" in ids, str([i for i in exp_ids if i not in ids]))
    sim_ids = ["simexpr-threshold", "simexpr-top", "simexpr-synth", "btn-similar",
               "summary-out-similar", "out-similar"]
    check("UI: id strumento 21 espressioni simili presenti (6 id, totale ora 263 con Smart Query)",
          all(i in ids for i in sim_ids) and len(ids) == 263
          and "Espressioni simili, anche danneggiate" in html
          and "Similar expressions, even when damaged" in html
          and "candidati da verificare a mano, non scoperte automatiche" in html,
          str([i for i in sim_ids if i not in ids]))
    ctx_ids = ["ctxhyp-tablet", "ctxhyp-sign", "ctxhyp-word", "ctxhyp-category",
               "ctxhyp-limit", "btn-context-hypotheses",
               "summary-out-context-hypotheses", "out-context-hypotheses"]
    check("UI: id strumento 22 ipotesi contesto presenti (8 id nuovi, totale 263, IT/EN)",
          all(i in ids for i in ctx_ids) and len(ids) == 263
          and "22. Ipotesi sul contesto dei simboli" in html
          and "22. Context hypotheses for symbols" in html
          and "/api/advanced/context-hypotheses" in html
          and "mai che cosa significa" in html
          and "never what it means" in html
          and "63 stabilità alta, 11 cautela, 33 supporto concentrato" in html
          and "63 high stability, 11 caution, 33 concentrated support" in html,
          str([i for i in ctx_ids if i not in ids]))
    smart_ids = ["smart-q", "smart-mode", "btn-inspect", "btn-dossier",
                 "summary-out-inspect", "out-inspect", "simexpr-mode",
                 "ctxhyp-mode"]
    check("UI: campo unico Smart Query, dossier e profili presenti (8 id, totale 263, IT/EN)",
          all(i in ids for i in smart_ids) and len(ids) == 263
          and "Scrivi come ti viene" in html
          and "Write it as it comes" in html
          and "/api/inspect" in html and "/api/dossier/" in html
          and "Conservativo: pochi candidati solidi" in html
          and "Conservative: few solid candidates" in html,
          str([i for i in smart_ids if i not in ids]))
    check("UI: la sezione sec-research-expansion nomina i 4 nuovi algoritmi e il livello (a)/(b)",
          "sec-research-expansion" in html and "Rete siti-merci" in html and "Formule ripetute oltre ku-ro" in html
          and "Analisi delle lacune" in html and "Confronto tra fonti per tavoletta" in html
          and "Livello (a) per i conteggi, (b) per ogni interpretazione" in html)
    v3_ids = ["sec-sign-type-ml", "st-tablet", "st-unit-seq", "st-sign-index", "btn-sign-type",
              "out-sign-type", "st-word", "st-position", "st-context", "btn-sign-type-free",
              "out-sign-type-free"]
    check("UI: id v3/v4 (tipo di segno ML) presenti", all(i in ids for i in v3_ids))
    check("UI: id D6' assenti (lc-top, lc-synth, btn-logogram-candidates, out-logogram-candidates rimossi 2026-12-10)",
          not any(i in ids for i in ("lc-top", "lc-synth", "btn-logogram-candidates", "out-logogram-candidates"))
          and "logogram-candidates" not in html and "h_logogram_candidates" not in html)
    ex_ids = ["sec-example-tablets", "ex-open-ht13", "ex-open-ht121", "ex-open-ht122b", "ex-open-ht62",
              "ex-tablet", "ex-detail", "ex-banner", "ex-restore", "ex-toggle-goods", "ex-toggle-totals",
              "ex-toggle-gaps", "ex-move-left", "ex-move-right", "ex-rotate", "ex-zoom-in", "ex-front",
              "ex-simple", "ex-face-a", "ex-face-b", "summary-ex-result", "ex-result"]
    check("UI: id tavolette di esempio interattive presenti (2026-12-11)",
          all(i in ids for i in ex_ids), str([i for i in ex_ids if i not in ids]))
    check("UI: titoli in linguaggio comune, nessun gergo come titolo principale",
          "Dove compare una parola o un segno" in html and "Ricostruire un numero mancante dai totali" in html
          and "Che tipo di segno è?" in html and "Prova con una tavoletta di esempio" in html
          and "Dati completi per i ricercatori" in html and "summary-out-health" in ids)
    check("GET / serve la pagina con la nuova sezione", "sec-new-algorithms" in c.get("/").text)
    check("GET / serve la pagina con la sezione espansione 15-18", "sec-research-expansion" in c.get("/").text)
    ac_ids = ["sec-academic-sources", "ac-category", "ac-year", "btn-academic-sources",
              "btn-academic-summary", "out-academic-sources", "out-academic-summary"]
    check("UI: id delle fonti accademiche 19 presenti (7 id + sezione sec-academic-sources)",
          all(i in ids for i in ac_ids), str([i for i in ac_ids if i not in ids]))
    check("UI: la sezione sec-academic-sources nomina le 55 fonti, academic_sources.json e le avvertenze (13 senza DOI/URL, preprint Tsirkas)",
          "sec-academic-sources" in html and "55 fonti accademiche" in html
          and "academic_sources.json" in html and "13 voci non hanno DOI" in html
          and "Tsirkas 2026" in html)
    check("GET /api/advanced/academic-sources: 200, 55 fonti; /summary: 200, totale 55; filtri capitolo_handbook/istituzionale",
          c.get("/api/advanced/academic-sources").status_code == 200
          and len(c.get("/api/advanced/academic-sources").json()["risultati"]) == 55
          and c.get("/api/advanced/academic-sources/summary").json()["totale_fonti"] == 55
          and len(c.get("/api/advanced/academic-sources?category=capitolo_handbook").json()["risultati"]) == 3
          and len(c.get("/api/advanced/academic-sources?category=istituzionale").json()["risultati"]) == 2
          and len(c.get("/api/advanced/academic-sources?year=2010").json()["risultati"]) == 2)
    check("GET /api/advanced/academic-sources?category=zzz -> 400 (ValueError)",
          c.get("/api/advanced/academic-sources?category=zzz").status_code == 400)
    hc_ids = ["sec-historical-context", "hc-tema", "btn-historical-context",
              "btn-historical-summary", "out-historical-context", "out-historical-summary"]
    check("UI: id del contesto storico 20 presenti (6 id + sezione sec-historical-context)",
          all(i in ids for i in hc_ids), str([i for i in hc_ids if i not in ids]))
    check("UI: la sezione sec-historical-context nomina le 26 voci, minoan_imprint.json, le avvertenze (alta/bassa, Evans/Schoep) e l'esclusione del sistema di scrittura",
          "sec-historical-context" in html and "26 voci di contesto storico" in html
          and "minoan_imprint.json" in html and "cronologia alta/bassa" in html
          and "Evans contro Schoep" in html and "sistema di scrittura è ESCLUSO" in html)
    check("GET /api/advanced/historical-context: 200, 26 voci; /summary: 200, totale 26; ?tema=religione: 200, 4 voci",
          c.get("/api/advanced/historical-context").status_code == 200
          and len(c.get("/api/advanced/historical-context").json()["risultati"]) == 26
          and c.get("/api/advanced/historical-context/summary").json()["totale_voci_storiche"] == 26
          and len(c.get("/api/advanced/historical-context?tema=religione").json()["risultati"]) == 4)
    check("GET /api/advanced/historical-context?tema=scrittura -> 400 (ValueError)",
          c.get("/api/advanced/historical-context?tema=scrittura").status_code == 400)
    check("GET /api/advanced/cross-source?tablet_id=NOPE -> 404", c.get("/api/advanced/cross-source?tablet_id=NOPE").status_code == 404)
    check("GET /api/advanced/formulas?min_tablets=1 -> 200 (clamp a 2, non 400)",
          c.get("/api/advanced/formulas?min_tablets=1").status_code == 200)

    if "--coverage" in sys.argv:
        print("== 6. copertura (stdlib trace, in-process) ==")
        from trace import Trace
        import tokenizer as _tok
        import database as _dbm
        import corpus_tools as _ct
        import advanced_algorithms as _adv
        import scraper as _scr
        import main as _main

        def _run_all():
            for _m in (_tok, _dbm, _ct, _adv, _scr, _main):
                _m._selftest()
            # smoke TestClient: esercita create_app() e i wrapper delle route
            from fastapi.testclient import TestClient as _TC
            _c = _TC(_main.create_app(":memory:"))
            for _u in ("/", "/api/health", "/api/stats", "/api/tablets",
                       "/api/tablets/HT13", "/api/kwic?sign=ku", "/api/kober",
                       "/api/advanced/cooccurrences", "/api/advanced/zipf",
                       "/api/export/json?tablet=HT13"):
                _c.get(_u)
            _c.post("/api/analyze", json={"tablet_id": "HT13"})
            _c.post("/api/advanced/gaps", json={"tablet_id": "HT13"})

        tracer = Trace(count=1, trace=0, ignoredirs=[sys.prefix, sys.base_prefix])
        tracer.runfunc(_run_all)
        import tempfile as _tempfile_cov
        _coverdir = Path(_tempfile_cov.gettempdir()) / "linearA_cov"
        tracer.results().write_results(show_missing=True, coverdir=str(_coverdir))
        for mod in ("tokenizer", "database", "corpus_tools", "advanced_algorithms", "scraper", "main"):
            cover = _coverdir / f"{mod}.cover"
            if not cover.exists():
                print(f"  [----] {mod}: copertura non misurata")
                continue
            covered = missed = 0
            for line in cover.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith(">>>>>>"):
                    missed += 1
                elif line.split(":", 1)[0].strip().isdigit():
                    covered += 1
            tot = covered + missed
            print(f"  [INFO] {mod}: copertura {100 * covered / tot:.1f}% ({covered}/{tot} righe eseguite)")
            check(f"copertura {mod} >= 50%", tot and 100 * covered / tot >= 50,
                  f"{100 * covered / tot:.1f}%" if tot else "0 righe")

    print("== 6. upgrade tecnico 2026-12-11 (TECHNICAL_UPGRADE_REPORT.md) ==")
    # Punto 1: tracciabilita' non distruttiva
    from tokenizer import Tokenizer, TokenType
    _tk = Tokenizer()
    _ins = _tk.parse("ku-ro [...] | VIR 1", document_id="HT13", site="HT")
    check3("tokenizer: Token.to_dict con raw, integrita' e metadati (lacuna/separatore/logogramma distinti)",
           _ins.tokens[0].to_dict()["integrita"] == "integro"
           and [t for t in _ins.tokens if t.ttype == TokenType.LACUNA][0].integrity == "lacuna"
           and [t for t in _ins.tokens if t.ttype == TokenType.DIVIDER][0].integrity == "separatore"
           and [t for t in _ins.tokens if t.ttype == TokenType.LOGOGRAM][0].integrity == "logogramma"
           and _ins.to_dict()["unita"][0]["token"][0]["documento"] == "HT13")
    # Punto 1: funzioni pure corpus_tools
    from corpus_tools import filter_records, group_records
    _recs = [{"id": "HT13", "display_id": "HT 13", "site": "HT", "provenance": "corpus_lineara_xyz"},
             {"id": "KEWc2", "display_id": "KE Wc 2", "site": "KE", "provenance": "corpus_lineara_xyz"}]
    import copy as _copy
    _recs_copy = _copy.deepcopy(_recs)
    check3("corpus_tools: filter_records/group_records puri, senza mutare l'input",
           [r["id"] for r in filter_records(_recs, site="HT")] == ["HT13"]
           and list(group_records(_recs, by="site")) == ["HT", "KE"] and _recs == _recs_copy)
    # Punto 2: classificazione a tre livelli
    check3("check_all: classify_check restituisce i tre stati e ambiguo non e' FAIL",
           classify_check(True) == "confermato"
           and classify_check(False) == "discrepanza"
           and classify_check(False, unverifiable=True) == "ambiguo_o_non_verificabile"
           and "ambiguo_o_non_verificabile" in outcomes)
    # Punto 3: diagnostica standard + separazione analyzer
    from advanced_algorithms import diagnostics_from_db, enrich_algorithm_result
    from analyzer import Analyzer
    _an = Analyzer(_tk)
    check3("advanced: enrich_algorithm_result aggiunge diagnostica_standard senza cambiare i numeri",
           (lambda _e: _e["diagnostica_standard"]["token_totali"] == 11025
            and _e["risultati"] == solve_tablet_gaps(db, tablet_id="HT13").to_dict()["risultati"])
           (enrich_algorithm_result(solve_tablet_gaps(db, tablet_id="HT13"), db=db)))
    check3("advanced: diagnostics_from_db sul corpus reale (1.712 tavolette, copertura in [0,1])",
           diagnostics_from_db(db)["denominatore_tavolette_reali"] == 1712
           and 0 <= diagnostics_from_db(db)["copertura_token_validi"] <= 1)
    check3("analyzer: compute() = dati puri di analyze(), report() = solo formattazione, nessuna R4/R5/R6",
           _an.compute("ku-ro VIN 10", tablet_id="T") == _an.analyze("ku-ro VIN 10", tablet_id="T").to_dict()
           and "NON disponibili" in _an.analyze("ku-ro VIN 10", tablet_id="T").report()
           and _an.analyze("ku-ro VIN 10", tablet_id="T").to_dict()["ipotesi_analitiche_modello"]["regole_applicate"] == [])
    # Punto 4: pipeline modulare main.py
    import main as _main_mod
    check3("main: run_phase('base') con manifest, SHA snapshot verificato, HT13 discrepante Δ=-1/2",
           (lambda _m: _m["parametri"]["dataset"]["sha256_documentato"] == SNAPSHOT_SHA256
            and _m["parametri"]["dataset"]["snapshot_verificato"] is True
            and _m["risultati"]["base"]["ht13_delta"] == "-1/2" and _m["anomalie"] == [])
           (_main_mod.run_phase("base", db_path=":memory:", seed_user=False)))
    check3("main: h_adv_* con diagnostica_standard (wrapper _adv, endpoint invariati)",
           "diagnostica_standard" in _main_mod.h_adv_site_commodity(_main_mod.State(":memory:", seed_user=False)))
    # Revisione packaging 2026-12-11: denominatori etichettati, convenzione
    # n>=10, conteggio reale co-occorrenze, Zipf 886. DB separato corpus +
    # 3 fixture di seed (il db principale resta corpus solo).
    from advanced_algorithms import compute_sign_cooccurrences, zipf_distribution
    _dbfx = Database(":memory:")
    import_records(_dbfx, recs)
    _dbfx.seed(include_user_seed=False)
    _dg_senza = diagnostics_from_db(_dbfx, include_synthetic=False)
    _dg_con = diagnostics_from_db(_dbfx, include_synthetic=True)
    check3("packaging: diagnostica senza fixture = reali 7.984 unita'/11.025 token; con fixture 8.013/11.070 etichettati",
           _dg_senza["ambito_denominatore"] == "senza_fixture_sintetiche"
           and _dg_senza["unita_totali"] == _dg_senza["unita_reali"] == 7984
           and _dg_senza["token_totali"] == _dg_senza["token_reali"] == 11025
           and _dg_senza["unita_con_fixture"] == 8013 and _dg_senza["token_con_fixture"] == 11070
           and _dg_senza["unita_fixture_sintetiche"] == 29 and _dg_senza["token_fixture_sintetiche"] == 45
           and _dg_con["ambito_denominatore"] == "con_fixture_sintetiche"
           and _dg_con["unita_totali"] == 8013 and _dg_con["token_totali"] == 11070
           and _dg_con["unita_reali"] == 7984 and _dg_con["token_reali"] == 11025,
           extra=f"{_dg_senza} / {_dg_con}")
    check3("packaging: enrich segue include_synthetic dei parametri (denominatore coerente con l'algoritmo)",
           enrich_algorithm_result(compute_sign_cooccurrences(_dbfx, min_freq=2, top=5),
                                   db=_dbfx)["diagnostica_standard"]["token_totali"] == 11025
           and enrich_algorithm_result(
               compute_sign_cooccurrences(_dbfx, min_freq=2, top=5, include_synthetic=True),
               db=_dbfx)["diagnostica_standard"]["token_totali"] == 11070)
    class _StateFx:
        pass
    _sfx = _StateFx()
    _sfx.db = _dbfx
    _stfx = _main_mod.h_stats(_sfx)
    check3("packaging: /api/stats (h_stats) reali 7.984/11.025 vs con fixture 8.013/11.070, campi storici invariati",
           _stfx["tavolette_reali"] == 1712 and _stfx["unita"] == _stfx["unita_con_fixture"] == 8013
           and _stfx["token"] == _stfx["token_con_fixture"] == 11070
           and _stfx["unita_reali"] == 7984 and _stfx["token_reali"] == 11025
           and _stfx["unita_fixture_sintetiche"] == 29 and _stfx["token_fixture_sintetiche"] == 45,
           extra=str(_stfx))
    from database import PROV_CORPUS, PROV_USER_SEED
    from advanced_algorithms import sign_distribution_by_site
    _scope_db = Database(":memory:")
    _scope_db.add_tablet("HT1", "ka", provenance=PROV_CORPUS)
    _scope_db.add_tablet("HT2", "ka-ka-ka", provenance=PROV_USER_SEED)
    _scope_real = enrich_algorithm_result(sign_distribution_by_site(_scope_db), db=_scope_db)
    _scope_all = sign_distribution_by_site(_scope_db, include_synthetic=True).risultati[0]
    check("10 distribuzione: il seed non verificato compare solo su richiesta, diagnostica coerente",
          _scope_real["risultati"][0]["tavolette"] == _scope_real["diagnostica_standard"]["token_totali"] == 1
          and _scope_real["risultati"][0]["segni_piu_frequenti"][0]["occorrenze"] == 1
          and _scope_all["tavolette"] == 2 and _scope_all["segni_piu_frequenti"][0]["occorrenze"] == 4)
    _scope_db.con.close()
    _co50 = compute_sign_cooccurrences(db, min_freq=2, top=50)
    _co_all = compute_sign_cooccurrences(db, min_freq=2, top=100000)
    check3("packaging alg.8: coppie_ritenute reali freq>=2 prima del taglio = 1.807 (mostrate 50 con top=50)",
           _co50.evidenza["metrica_esatta"]["coppie_ritenute"] == 1807
           and _co50.evidenza["metrica_esatta"]["coppie_mostrate"] == 50
           and len(_co50.risultati) == 50
           and _co_all.evidenza["metrica_esatta"]["coppie_ritenute"] == len(_co_all.risultati) == 1807
           and _co50.risultati == _co_all.risultati[:50],
           extra=str(_co50.evidenza["metrica_esatta"]))
    check3("packaging: statistically_significant = convenzione n>=10 dichiarata, non test statistico (campo storico invariato)",
           _co50.evidenza["statistically_significant"] is True
           and "convenzione" in _co50.evidenza["nota_significativita"]
           and "non e' un test statistico" in _co50.evidenza["nota_significativita"]
           and all("nota_significativita" in _r for _r in _co50.risultati))
    check3("packaging Zipf: 886 parole complete (token), 622 tipi (docstring corretta da 888)",
           zipf_distribution(db).evidenza["metrica_esatta"]["token"] == 886
           and zipf_distribution(db).evidenza["metrica_esatta"]["tipi"] == 622
           and "886 parole complete" in zipf_distribution.__doc__
           and "888" not in zipf_distribution.__doc__)
    # Bugfix 2026-12-11 (BUGFIX_ANALYSIS_REPORT.md): 4 punti critici.
    from advanced_algorithms import (_normalize_site, _tablet_context_ml,
                                     _unit_tokens_types, compute_isolation_ratio,
                                     detect_duplicates_and_anomalies,
                                     detect_morpheme_boundaries,
                                     extract_collocations, link_tablet_faces,
                                     predict_sign_type_free, solve_tablet_gaps)
    # Punto 1: _unit_tokens_types una sola chiamata, tipi per-token;
    # logogramma multi-segno: tutti i segni 'logogramma' (prima ['logogramma']
    # singolo -> fallback 'sillabogramma' / IndexError in predict_sign_type).
    # Nel corpus reale 0 differenze su 8.771 token (222 unita' logogramma a
    # 1 segno): modello NB e numeri pubblicati invariati.
    from tokenizer import SignDB
    _cat = {e["sign_id"]: e["category"] for _sec in ("linear_a_signs", "aegean")
            for e in SignDB.default().raw[_sec].values()}
    check3("bugfix1: _unit_tokens_types logogramma multi-segno -> tipi per-token, senza IndexError",
           _unit_tokens_types({"utype": "logogramma", "sign_ids": "AB120 AB131"}, _cat)[1]
           == ["logogramma", "logogramma"]
           and _unit_tokens_types({"utype": "logogramma", "sign_ids": "AB120"}, _cat)[1] == ["logogramma"]
           and _unit_tokens_types({"utype": "quantita", "sign_ids": "AB001 AB002"}, _cat)[1]
           == [_unit_tokens_types({"utype": "quantita", "sign_ids": "AB001 AB002"}, _cat)[1][0],
              _unit_tokens_types({"utype": "quantita", "sign_ids": "AB001 AB002"}, _cat)[1][1]])
    # Punto 2: include_synthetic propagato a solve_tablet_gaps (nuovo
    # parametro, default True): sintetica rifiutata con False, conteggi
    # reali invariati (19 anomalie numeriche, 47 duplicati, 6 non risolvibili).
    _dup = detect_duplicates_and_anomalies(db, include_synthetic=False)
    _dup_ev = _dup.evidenza["metrica_esatta"]
    # Il DB di check_all e' in-memory dal solo snapshot (niente fixture):
    # si crea una tavoletta sintetica di test con provenienza sintetica.
    from database import PROV_SYNTHETIC
    db.add_tablet("TESTSYN1", "ku-ro 1", mode="translit", provenance=PROV_SYNTHETIC, source="test-bugfix2")
    _syn_err = False
    try:
        solve_tablet_gaps(db, tablet_id="TESTSYN1", include_synthetic=False)
    except ValueError:
        _syn_err = True
    check3("bugfix2: solve_tablet_gaps include_synthetic=False rifiuta la sintetica; duplicati/anomalie invariati",
           _syn_err and _dup_ev["gruppi_duplicati"] == 47 and _dup_ev["anomalie"] == 25
           and sum(1 for _x in _dup.risultati if _x["tipo"] == "anomalia_numerica") == 19
           and sum(1 for _x in _dup.risultati if _x["tipo"] == "non_risolvibile") == 6
           and len(solve_tablet_gaps(db, tablet_id="TESTSYN1").risultati) == 1)
    _link_err = False
    try:
        link_tablet_faces(db, tablet_id="TESTSYN1", include_synthetic=False)
    except ValueError:
        _link_err = True
    check3("bugfix2: link_tablet_faces include_synthetic=False rifiuta la sintetica",
           _link_err)
    # Punto 3: campione_n_voce esplicito, uguale a campione_n per-voce e al
    # totale della voce (frequenza / occorrenze_totali); l'evidenza di
    # livello esecuzione resta il denominatore del corpus.
    check3("bugfix3: campione_n_voce = campione_n per-voce (isolation/collocazioni/morfemi)",
           all(_x["campione_n"] == _x["campione_n_voce"] == _x["occorrenze_totali"]
               for _x in compute_isolation_ratio(db, include_synthetic=False).risultati)
           and all(_x["campione_n"] == _x["campione_n_voce"] == _x["frequenza"]
                   for _x in extract_collocations(db, include_synthetic=False, min_freq=1).risultati)
           and all(_x["campione_n"] == _x["campione_n_voce"]
                   for _x in detect_morpheme_boundaries(db, include_synthetic=False).risultati))
    # Punto 4: site None/vuoto non fa crashare _tablet_context_ml ne'
    # predict_sign_type_free (prima AttributeError su site.upper()).
    check3("bugfix4: site None/vuoto normalizzato, mai crash (free -> default HT; _ml_stats -> sconosciuto)",
           _normalize_site(None) == "sconosciuto" and _normalize_site("") == "sconosciuto"
           and _normalize_site("ht") == "HT"
           and _tablet_context_ml("HT13", None, []) == "ALTRO"
           and _tablet_context_ml("ZAZB3", "", []) == "OGGETTO_Z"
           and predict_sign_type_free(db, word="AB120", site=None)["sito"] == "HT"
           and predict_sign_type_free(db, word="AB120", site="")["sito"] == "HT")

    print("== 7. pulizia ingegneristica 2026-12-11 (ENGINEERING_CLEANUP_REPORT.md) ==")
    # Punto 1: cache unificata. _load e _ml_stats condividono Database._cache
    # (nomi "_load" e "_ml_stats"), azzerata quando db.revision aumenta;
    # _ml_stats deriva da _load (stesse tavolette/unita', niente seconda
    # batteria di query) e non muta la cache condivisa.
    from algorithms.common import _load as _load_new
    from algorithms.ml_signtype import _ml_stats as _ml_stats_new
    _cache_names = set(getattr(db, "_cache", {}).keys())
    _ml1 = _ml_stats_new(db, False)
    _ml2 = _ml_stats_new(db, False)
    _tabs_l, _units_l, _toks_l = _load_new(db, False)
    check3("cleanup1: cache unificata Database._cache con _load e _ml_stats; _ml_stats deriva da _load",
           "_load" in _cache_names and "_ml_stats" in _cache_names
           and _ml1 is _ml2 and len(_ml1["tabs"]) == 1712 and len(_ml1["units"]) == 1712
           and set(_ml1["tabs"]) == set(_tabs_l) and len(_units_l) == 1712)
    _rev_before = db.revision
    db.add_tablet("TESTCACHE1", "ku-ro 1", mode="translit", provenance=PROV_SYNTHETIC, source="test-cleanup1")
    check3("cleanup1: scrittura (revision+1) azzera la cache; _load ricarica con la nuova tavoletta",
           db.revision == _rev_before + 1 and "TESTCACHE1" in _load_new(db, True)[0]
           and "TESTCACHE1" not in _load_new(db, False)[0])
    # Punto 2: ciclo database <-> scraper spezzato. corpus_parser e' il
    # modulo indipendente; scraper riesporta i nomi; database non importa
    # scraper a livello top-level (solo import locale di import_records in
    # bootstrap, che dipende da Database).
    import corpus_parser as _cp
    import scraper as _scr2
    _db_src = (BASE / "database.py").read_text(encoding="utf-8")
    _db_top = _db_src.split("class Database")[0]
    check3("cleanup2: corpus_parser indipendente; scraper riesporta; database senza import top-level di scraper",
           _cp.parse_lineara_js is _scr2.parse_lineara_js
           and _cp.DATA_SOURCES is _scr2.DATA_SOURCES
           and "from scraper import" not in _db_top and "import scraper" not in _db_top
           and "from corpus_parser import" in _db_src)
    # Punto 3: package algorithms/. advanced_algorithms.py e' uno shim che
    # riesporta tutto; ogni algoritmo vive nel suo modulo tematico; i numeri
    # restano invariati (spot check: ku-ro HT13 discrepante, sign-type HT13).
    import algorithms as _alg
    import advanced_algorithms as _adv_shim
    check3("cleanup3: package algorithms/ con 6 moduli; shim riesporta tutto; numeri invariati",
           len(_alg.__all__) >= 70
           and _adv_shim.solve_tablet_gaps is _alg.solve_tablet_gaps
           and _adv_shim.predict_sign_type is _alg.predict_sign_type
           and _adv_shim.academic_sources is _alg.academic_sources
           and _adv_shim.historical_context is _alg.historical_context
           and solve_tablet_gaps(db, tablet_id="HT13").risultati[0]["stato"] == "discrepanza_esatta"
           and predict_sign_type(db, "HT13", 7)["predizione_ml"]["tipo"] == "lacuna")
    # Punto 4: SQL parametrizzato. Nessuna interpolazione di valore in query
    # SQL nei moduli di produzione (valori solo con placeholder '?').
    _sql_srcs = {n: (BASE / n).read_text(encoding="utf-8")
                 for n in ("database.py", "corpus_tools.py", "main.py", "algorithms/common.py")}
    check3("cleanup4: nessun valore interpolato in SQL (provenance solo con placeholder '?')",
           all("provenance != '" not in _t and 'provenance = \'' not in _t for _t in _sql_srcs.values())
           and db.corpus_ids() == db.corpus_ids(include_synthetic=False)
           and "TESTCACHE1" not in db.corpus_ids() and "TESTCACHE1" in db.corpus_ids(include_synthetic=True))
    # Punto 5: nessun except Exception: silenzioso (senza log) nei moduli di
    # produzione; i generici rimasti sono intenzionali e loggati (guard HTTP,
    # bootstrap, fallback httpx, sorgenti scraper).
    import re as _re2
    _exc_srcs = {n: (BASE / n).read_text(encoding="utf-8")
                 for n in ("advanced_algorithms.py", "algorithms/common.py", "algorithms/accounting.py",
                           "algorithms/distributional.py", "algorithms/network.py", "algorithms/ml_signtype.py",
                           "algorithms/reference_data.py", "database.py", "corpus_parser.py", "scraper.py",
                           "analyzer.py", "main.py")}
    _silent = [_n for _n, _t in _exc_srcs.items()
               if _re2.search(r"except Exception\s*:\s*\n\s*pass\b", _t)]
    check3("cleanup5: nessun 'except Exception: pass' silenzioso nei moduli di produzione",
           _silent == [], extra=f"moduli con except silenzioso: {_silent}")
    # Punto 6: test DOM non fragile (vedi sezione 5): 0 duplicati, id
    # funzionali presenti, conteggio solo in intervallo largo, mai == 159.
    _sec5 = (BASE / "check_all.py").read_text(encoding="utf-8")
    # La verifica e' sulla sezione 5 (prima di "== 6."): la stringa del
    # vecchio check fisso non deve piu' comparire li' (il check stesso,
    # in sezione 7, la nomina solo nel suo nome, quindi e' escluso).
    _sec5_pre6 = _sec5.split('print("== 6.')[0]
    check3("cleanup6: test UI senza conteggio fisso == 159 (0 duplicati + id funzionali + intervallo >= 150)",
           "159 id" not in _sec5_pre6 and "0 id duplicati nel DOM" in _sec5_pre6)

    print(f"-- check_all: {ok} OK, {amb} AMBIGUI, {fail} FAIL")
    if amb:
        print(f"     (ambigui_o_non_verificabili: {amb} — contati e riportati, NON sono FAIL)")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
