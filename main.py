#!/usr/bin/env python3
"""main.py - API FastAPI della piattaforma di epigrafia computazionale (Lineare A).

Avvio:   pip install fastapi uvicorn httpx beautifulsoup4
         python database.py --init          # crea corpus.db con le tavolette precaricate
         python scraper.py corpus           # (consigliato) importa l'intero corpus lineara.xyz
         uvicorn main:app --reload          # UI su http://127.0.0.1:8000/

Architettura: la logica sta in funzioni pure `h_*` (testabili senza FastAPI); `create_app()` le espone.
Nessun LLM: ogni risposta deriva dal motore a regole (analyzer.py, versione minima
ricostruita 2026-12-09: solo dati certi + calcoli deterministici, regole R4/R5/R6
non disponibili) o da calcoli sul corpus (corpus_tools.py).
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

from advanced_algorithms import (academic_sources, build_administrative_network, compute_distributional_similarity, compute_isolation_ratio,
                                 compute_sign_cooccurrences, cross_source_comparison, detect_duplicates_and_anomalies,
                                 detect_morpheme_boundaries, enrich_algorithm_result, extract_collocations, extract_sign_ngrams, historical_context, lacuna_analysis,
                                 link_tablet_faces, predict_sign_type, predict_sign_type_free, repeated_formulas,
                                 sign_distribution_by_site, similar_expressions, site_commodity_network, solve_tablet_gaps, zipf_distribution)
from analyzer import Analyzer
from corpus_tools import CorpusTools
from database import Database, PROV_PASTED, PROV_SYNTHETIC, PROV_USER_SEED, TabletExistsError, is_vercel
from scraper import fetch_corpus, fetch_url, import_pasted
from tokenizer import Tokenizer

BASE_DIR = Path(__file__).resolve().parent                  # su Vercel la working directory puo' differire dalla radice
# Riproducibilita' (2026-12-11): hash dello snapshot gia' documentato in
# check_all.py / corpus_snapshot_2026-12-09/MANIFEST.md. MAI inventato.
DATASET_SHA256 = "9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e"
SNAPSHOT_SHA256 = DATASET_SHA256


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
    """Snapshot storico oppure copia scaricata da `knossos init`.

    I dati di terzi non sono redistribuiti nella repo pubblica. Ordine:
    KNOSSOS_SNAPSHOT / LINEARA_JS_PATH, snapshot locale storico,
    $KNOSSOS_DATA_DIR/LinearAInscriptions.js, cartella dati utente.
    """
    for env in ("KNOSSOS_SNAPSHOT", "LINEARA_JS_PATH"):
        if os.environ.get(env):
            return Path(os.environ[env]).expanduser()
    local = BASE_DIR / "corpus_snapshot_2026-12-09" / "LinearAInscriptions.js"
    if local.is_file():
        return local
    if os.environ.get("KNOSSOS_DATA_DIR"):
        return Path(os.environ["KNOSSOS_DATA_DIR"]).expanduser() / "LinearAInscriptions.js"
    return _user_data_dir() / "LinearAInscriptions.js"


SNAPSHOT_PATH = _snapshot_path()
STATIC_DIR = BASE_DIR / "static"
DB_PATH = os.environ.get("LINEARA_DB", "corpus.db")          # su Vercel Database() lo risolve in /tmp (vedi database.resolve_db_path)
logger = logging.getLogger(__name__)
ALLOWED_HOSTS = {"lineara.xyz", "www.lineara.xyz", "raw.githubusercontent.com", "github.com",
                 "mwenge.github.io", "www.people.ku.edu", "people.ku.edu"}
MAX_API_TEXT_BYTES = 256 * 1024  # coerente con knossos import: 256 KB
MAX_API_TEXT_LINES = 500         # coerente con knossos import: 500 righe


def _validate_api_text(text: Any) -> str:
    """Limite unico per testo fornito via API (analyze/paste/gaps).

    Controlla prima di analizzare o scrivere: niente scrittura parziale.
    Messaggio bilingue IT/EN, con limiti espliciti.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Serve un testo non vuoto. / A non-empty text is required.")
    n_bytes = len(text.encode("utf-8"))
    n_lines = len(text.splitlines()) or 1
    if n_bytes > MAX_API_TEXT_BYTES or n_lines > MAX_API_TEXT_LINES:
        raise ValueError(
            f"Testo troppo lungo: {n_bytes} byte e {n_lines} righe; "
            f"limite {MAX_API_TEXT_BYTES} byte (256 KB) e {MAX_API_TEXT_LINES} righe. "
            f"/ Text too long: {n_bytes} bytes and {n_lines} lines; "
            f"limit {MAX_API_TEXT_BYTES} bytes (256 KB) and {MAX_API_TEXT_LINES} lines.")
    return text


class State:
    def __init__(self, path: str = DB_PATH, seed: bool = True, seed_user: Optional[bool] = None):
        # Per i DB su file Database() esegue da solo init_schema/seed/import (auto-bootstrap, anche su Vercel).
        self.db = Database(path)
        if seed and path == ":memory:" and not self.db.list_tablets(limit=1):
            self.db.seed(include_user_seed=seed_user)
        self.tools = CorpusTools(self.db)


# --------------------------------------------------------------- utilita'
def _check_url(url: str) -> None:
    """Anti-SSRF: solo https verso host noti, salvo LINEARA_ALLOW_ANY_URL=1."""
    u = urlparse(url)
    if os.environ.get("LINEARA_ALLOW_ANY_URL") == "1":
        return
    if u.scheme != "https" or (u.hostname or "") not in ALLOWED_HOSTS:
        raise ValueError(f"URL non consentito ({u.hostname}). Host ammessi: {sorted(ALLOWED_HOSTS)}")


# ------------------------------------------------------------------ handler
def h_stats(S: State) -> dict:
    """GET /api/stats. Campi storici invariati (tavolette_reali esclude
    fixture e seed utente; unita/token contano TUTTO il DB), ma ora
    etichettati: unita/token = totali con fixture (con le 3 fixture di
    seed 8.013/11.070); unita_reali/token_reali = corpus reale senza
    fixture, seed utente o testo incollato non verificato (7.984/11.025); in piu'
    senza_fixture e la sola quota fixture. Solo campi additivi."""
    st = dict(S.db.stats())

    def _counts(where: str, args: tuple) -> tuple:
        q = ("SELECT (SELECT COUNT(*) FROM units u JOIN tablets b ON b.id=u.tablet_id {w}),"
             " (SELECT COUNT(*) FROM tokens t JOIN tablets b ON b.id=t.tablet_id {w})").format(w=where)
        row = S.db.con.execute(q, args * 2).fetchone()
        return int(row[0]), int(row[1])

    reali = _counts("WHERE b.provenance NOT IN (?, ?, ?)",
                    (PROV_SYNTHETIC, PROV_USER_SEED, PROV_PASTED))
    senza = _counts("WHERE b.provenance != ?", (PROV_SYNTHETIC,))
    st.update({
        "unita_reali": reali[0], "token_reali": reali[1],
        "unita_senza_fixture": senza[0], "token_senza_fixture": senza[1],
        "unita_con_fixture": int(st["unita"]), "token_con_fixture": int(st["token"]),
        "unita_fixture_sintetiche": int(st["unita"]) - senza[0],
        "token_fixture_sintetiche": int(st["token"]) - senza[1],
        "nota_denominatore": ("unita/token (storici) e unita_con_fixture/token_con_fixture "
                              "includono le fixture sintetiche; unita_reali/token_reali le "
                              "escludono, insieme a seed utente e testo incollato non verificati"),
    })
    return st


def h_health(S: State) -> dict:
    """Diagnostica di deploy: bootstrap e file statici raggiungibili.
    Packaging 2026-12-11: nessun percorso assoluto locale esposto (db_path /
    static_dir rimossi); restano stato, booleani e conteggi."""
    return {"vercel": is_vercel(), "bootstrap": S.db.bootstrap_report,
            "static_index_presente": (STATIC_DIR / "index.html").is_file(),
            "signs_db_presente": (BASE_DIR / "signs_db.json").is_file(), "stats": h_stats(S)}


def h_tablets(S: State, site: Optional[str] = None, q: Optional[str] = None, include_synthetic: bool = True,
              limit: int = 200, offset: int = 0) -> dict:
    """Paginazione opzionale (2026-12-09): limit/offset con default limit=200,
    offset=0 = comportamento storico (la UI non passa parametri e riceve le
    prime 200 tavolette, come prima). 'totale' e' il conteggio con gli stessi
    filtri, senza LIMIT/OFFSET."""
    limit = _clamp(limit, 1, 1000)
    offset = max(0, min(int(offset), 1000000))
    items = S.db.list_tablets(site=site, q=q, include_synthetic=include_synthetic, limit=limit, offset=offset)
    return {"n": len(items), "totale": S.db.count_tablets(site=site, q=q, include_synthetic=include_synthetic),
            "limit": limit, "offset": offset, "tavolette": items}


def h_tablet(S: State, tablet_id: str) -> dict:
    t = S.db.get_tablet(tablet_id)
    if not t:
        raise KeyError(f"tavoletta '{tablet_id}' non trovata")
    t.pop("lineara_json", None)
    return {"tavoletta": t, "unita": S.db.units(tablet_id)}


def h_analyze(S: State, payload: Dict[str, Any]) -> dict:
    text, mode, tid = payload.get("text"), payload.get("mode", "auto"), payload.get("tablet_id") or "input"
    if payload.get("tablet_id") and not text:
        t = S.db.get_tablet(payload["tablet_id"])
        if not t:
            raise KeyError(f"tavoletta '{payload['tablet_id']}' non trovata")
        text, mode, tid = t["raw_text"], t["mode"] or "auto", t["display_id"]
    if not text or not isinstance(text, str) or not text.strip():
        raise ValueError("fornire 'text' oppure 'tablet_id'")
    if payload.get("text"):
        text = _validate_api_text(text)
    ctx = payload.get("context_subtotals") or {}
    if not isinstance(ctx, dict):
        raise ValueError("context_subtotals deve essere un oggetto {etichetta: valore}")
    an = Analyzer(Tokenizer(legacy_aliases=bool(payload.get("legacy_aliases"))))
    res = an.analyze(text, tid, mode=mode, context_subtotals=ctx)
    out = json.loads(res.to_json())
    out["report_testuale"] = res.report()
    return out


def h_kwic(S: State, sign: str, width: int = 4, include_synthetic: bool = False) -> dict:
    return S.tools.kwic(sign, width=max(1, min(width, 12)), include_synthetic=include_synthetic)


def h_kober(S: State, min_len: int = 3, min_prefix: int = 2, max_dist: int = 2,
            include_synthetic: bool = False, min_freq: int = 1) -> dict:
    return S.tools.kober(min_len=_clamp(min_len, 1, 20), min_prefix=_clamp(min_prefix, 1, 20),
                         max_dist=max(0, min(max_dist, 3)),
                         include_synthetic=include_synthetic, min_freq=_clamp(min_freq, 1, 10000))


def h_linearb(S: State, word: str) -> dict:
    return S.tools.compare_linear_b(word)


def h_lb_scan(S: State, include_synthetic: bool = False) -> dict:
    return {"corrispondenze_nel_corpus": S.tools.lb_scan(include_synthetic=include_synthetic)}


# ----------------------------------------------------- algoritmi avanzati (v3.0)
def _adv(db, res) -> dict:
    """AlgorithmResult -> dict JSON-sicuro (stessa struttura epistemica: metrica_esatta / campione_n / ...),
    arricchito ADDITIVAMENTE con la diagnostica standard (copertura, esclusi/lacunosi, parametri,
    denominatore) via enrich_algorithm_result: i numeri dell'algoritmo sono invariati."""
    d = json.loads(json.dumps(res.to_dict(), default=str, ensure_ascii=False))
    return enrich_algorithm_result(d, db=db, parametri=res.parametri if hasattr(res, "parametri") else None)


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(int(v), hi))


def h_adv_gaps(S: State, payload: Dict[str, Any]) -> dict:
    if not (payload.get("text") or payload.get("tablet_id")):
        raise ValueError("fornire 'text' oppure 'tablet_id'")
    if payload.get("text"):
        _validate_api_text(payload["text"])
    ctx = payload.get("context_subtotals") or {}
    if not isinstance(ctx, dict):
        raise ValueError("context_subtotals deve essere un oggetto")
    res = solve_tablet_gaps(S.db, tablet_id=payload.get("tablet_id") if not payload.get("text") else None,
                            text=payload.get("text"), mode=payload.get("mode", "auto"), context_subtotals=ctx,
                            use_unverified_fractions=bool(payload.get("use_unverified_fractions", True)))
    return _adv(S.db, res)


def h_adv_similarity(S: State, target: str, level: str = "sign", top: int = 10, min_n: int = 1,
                     include_synthetic: bool = False, feature_mode: str = "marginal") -> dict:
    return _adv(S.db, compute_distributional_similarity(S.db, target, level=level, top=_clamp(top, 1, 100), min_n=max(1, int(min_n)),
                                                  include_synthetic=include_synthetic, feature_mode=feature_mode))


def h_adv_network(S: State, weight_mode: str = "frequenza", include_synthetic: bool = False, top: int = 10,
                  include_graph: bool = True, mode: Optional[str] = None,
                  hub_percentile: Optional[float] = None) -> dict:
    from smart_query import preset_params
    preset = preset_params(mode or None, network_hub_percentile=hub_percentile)
    res = build_administrative_network(
        S.db, weight_mode=weight_mode, include_synthetic=include_synthetic,
        top=_clamp(top, 1, 100), include_graph=include_graph,
        hub_percentile=preset["parametri"]["network_hub_percentile"])
    out = _adv(S.db, res)
    out["profilo"] = preset
    return out


def h_adv_entropy(S: State, threshold: Optional[float] = None,
                  min_prefix_len: Optional[int] = None, min_occ: int = 3,
                  include_synthetic: bool = False, return_all: bool = False,
                  mode: Optional[str] = None) -> dict:
    from smart_query import preset_params
    preset = preset_params(mode or None, entropy_threshold=threshold,
                           entropy_min_prefix_len=min_prefix_len)
    out = _adv(S.db, detect_morpheme_boundaries(
        S.db, threshold=float(preset["parametri"]["entropy_threshold"]),
        min_prefix_len=_clamp(preset["parametri"]["entropy_min_prefix_len"], 1, 10),
        min_occ=_clamp(min_occ, 2, 1000),
        include_synthetic=include_synthetic, return_all=return_all))
    out["profilo"] = preset
    return out


def h_adv_bivalence(S: State, min_occ: Optional[int] = None, definition: str = "strict", sort_by: str = "bivalenza",
                    class_filter: Optional[str] = None, top: int = 50, include_synthetic: bool = False,
                    mode: Optional[str] = None) -> dict:
    from smart_query import preset_params
    preset = preset_params(mode or None, bivalence_min_occ=min_occ)
    out = _adv(S.db, compute_isolation_ratio(
        S.db, min_occ=_clamp(preset["parametri"]["bivalence_min_occ"], 1, 10000),
        definition=definition, sort_by=sort_by,
        class_filter=class_filter or None, top=_clamp(top, 1, 500),
        include_synthetic=include_synthetic))
    out["profilo"] = preset
    return out


def h_adv_multiface(S: State, tablet_id: str, include_synthetic: bool = False, use_unverified_fractions: bool = True) -> dict:
    return _adv(S.db, link_tablet_faces(S.db, tablet_id, include_synthetic=include_synthetic, use_unverified_fractions=use_unverified_fractions))


def h_adv_collocations(S: State, min_freq: Optional[int] = None, top: int = 50, include_synthetic: bool = False, sort_by: str = "pmi",
                       mode: Optional[str] = None) -> dict:
    from smart_query import preset_params
    preset = preset_params(mode or None, collocations_min_freq=min_freq)
    out = _adv(S.db, extract_collocations(
        S.db, min_freq=_clamp(preset["parametri"]["collocations_min_freq"], 1, 10000),
        top=_clamp(top, 1, 500), include_synthetic=include_synthetic,
        sort_by=sort_by))
    out["profilo"] = preset
    return out


# ---- nuovi algoritmi deterministici (2026-12-09, algoritmi 8-12): backend + UI integrata in static/index.html, sezione sec-new-algorithms
def h_adv_cooccurrences(S: State, min_freq: int = 2, top: int = 50, include_synthetic: bool = False) -> dict:
    return _adv(S.db, compute_sign_cooccurrences(S.db, min_freq=_clamp(min_freq, 1, 10000), top=_clamp(top, 1, 500),
                                           include_synthetic=include_synthetic))


def h_adv_sign_ngrams(S: State, n: int = 2, min_freq: int = 2, top: int = 50, include_synthetic: bool = False) -> dict:
    return _adv(S.db, extract_sign_ngrams(S.db, n=_clamp(n, 2, 3), min_freq=_clamp(min_freq, 1, 10000),
                                    top=_clamp(top, 1, 500), include_synthetic=include_synthetic))


def h_adv_distribution(S: State, include_synthetic: bool = False, top_signs: int = 5) -> dict:
    return _adv(S.db, sign_distribution_by_site(S.db, include_synthetic=include_synthetic, top_signs=_clamp(top_signs, 1, 20)))


def h_adv_zipf(S: State, min_freq: int = 1, top: int = 50, include_synthetic: bool = False) -> dict:
    return _adv(S.db, zipf_distribution(S.db, min_freq=_clamp(min_freq, 1, 10000), top=_clamp(top, 1, 500),
                                  include_synthetic=include_synthetic))


def h_adv_anomalies(S: State, include_synthetic: bool = False, top: int = 200) -> dict:
    return _adv(S.db, detect_duplicates_and_anomalies(S.db, include_synthetic=include_synthetic, top=_clamp(top, 1, 1000)))


# ---- espansione di ricerca (2026-12-10, algoritmi 15-18): solo conteggi
# deterministici sul corpus reale (fixture escluse di default), con livello
# di valutazione (a)/(b)/(c) da ml/EVALUATION_FRAMEWORK.md. Nessun ML nuovo:
# sign-type v4 resta l'unico ML nel sito. L'algoritmo 18 legge solo
# cross_corpus_2026-12-10/alignment.json ed espone esiti di confronto, mai
# il testo delle fonti (SigLA CC BY-NC-SA 4.0: ricerca/confronto, mai
# redistribuzione). Due route per il 18: /cross-source?tablet_id=... (con
# tablet_id = per tavoletta, senza = riepilogo) e /cross-source/summary
# (solo riepilogo, stessa funzione): la forma con parametro opzionale e'
# quella primaria, /summary e' un alias leggibile documentato in README_FIX.md.
def h_adv_site_commodity(S: State, include_synthetic: bool = False, top: int = 200) -> dict:
    return _adv(S.db, site_commodity_network(S.db, include_synthetic=include_synthetic, top=_clamp(top, 1, 1000)))


def h_adv_formulas(S: State, min_tablets: Optional[int] = None, top: int = 50, include_synthetic: bool = False,
                   mode: Optional[str] = None) -> dict:
    from smart_query import preset_params
    preset = preset_params(mode or None, formulas_min_tablets=min_tablets)
    out = _adv(S.db, repeated_formulas(
        S.db, min_tablets=_clamp(preset["parametri"]["formulas_min_tablets"], 2, 10000),
        top=_clamp(top, 1, 500), include_synthetic=include_synthetic))
    out["profilo"] = preset
    return out


def h_adv_lacunae(S: State, include_synthetic: bool = False, top: int = 100) -> dict:
    return _adv(S.db, lacuna_analysis(S.db, include_synthetic=include_synthetic, top=_clamp(top, 1, 2000)))


def h_adv_similar_expressions(S: State, threshold: Optional[float] = None, top: int = 50,
                              include_synthetic: bool = False,
                              mode: Optional[str] = None) -> dict:
    # Strumento 21 (2026-12-11): candidati simili da verificare, mai scoperte
    # automatiche. Soglia limitata a valori sensati; controllo casuale
    # dichiarato nella risposta per la soglia predefinita 0,75.
    # Niente correzione silenziosa: soglia/top fuori intervallo -> 400 chiaro.
    from smart_query import preset_params
    preset = preset_params(mode or None, similar_threshold=threshold)
    out = _adv(S.db, similar_expressions(
        S.db, threshold=float(preset["parametri"]["similar_threshold"]),
        top=int(top), include_synthetic=include_synthetic))
    out["profilo"] = preset
    return out


def _lang(lang: str) -> str:
    if lang not in ("it", "en"):
        raise ValueError("lang non valida: usa it o en")
    return lang


def h_adv_context_hypotheses(S: State, tablet_id: Optional[str] = None,
                             sign: Optional[str] = None,
                             word: Optional[str] = None,
                             category: Optional[str] = None,
                             lang: str = "it", limit: Optional[int] = None,
                             mode: Optional[str] = None) -> dict:
    # Strumento 22 (2026-12-12): ipotesi sul contesto dei simboli.
    # Solo ipotesi forti livello (b) che superano il cancello dichiarato
    # prima in context_hypotheses.py; deboli/(c) mai esposte. Dicono dove
    # un segno compare, mai che cosa significa: nessuna traduzione.
    from context_hypotheses import query_context_hypotheses
    from smart_query import preset_params
    preset = preset_params(mode or None, hypotheses_limit=limit)
    result = query_context_hypotheses(
        S.db, tablet_id=tablet_id or None, sign=sign or None,
        word=word or None, category=category or None,
        lang=_lang(lang), limit=int(preset["parametri"]["hypotheses_limit"]))
    meta = result["meta"]
    payload = {
        "algoritmo": "22. Ipotesi sul contesto dei simboli",
        "parametri": result["filtri"],
        "evidenza": {
            "metrica_esatta": {
                "confronti_eleggibili": meta["confronti_eleggibili"],
                "ipotesi_forti": meta["ipotesi_forti_dopo_deduplica"],
                "ipotesi_forti_prima_deduplica":
                    meta["ipotesi_forti_prima_deduplica"],
                "occorrenze": meta["occorrenze"],
                "totale_corrispondenti": result["totale_corrispondenti"],
                "mostrate": result["mostrate"],
                "cancello_dichiarato_prima":
                    meta["cancello_dichiarato_prima"],
                "data_cancello": meta["data_cancello"],
                "provenienza_dati": meta["provenienza_dati"],
                "metodo": meta["metodo"],
                "categorie_disponibili": result["categorie_disponibili"],
                "stabilita": meta["stabilita"],
            },
            "campione_n": meta["confronti_eleggibili"],
            "statistically_significant": True,
            "nota_significativita": (
                "Qui il controllo statistico e' dichiarato nel cancello: "
                "q FDR Benjamini-Hochberg < 0,05 su tutti i confronti "
                "eleggibili, replicazione nelle due meta' del corpus e "
                "bootstrap per tavoletta. Resta livello (b), non prova."),
            "interpretazione_modello": (
                "Pattern di contesto compatibili ma non provati: dove un "
                "segno compare e con cosa, mai il significato."),
        },
        "risultati": result["ipotesi"],
        "avvisi": result["avvisi"],
    }
    payload["profilo"] = preset
    return enrich_algorithm_result(payload, db=S.db,
                                   parametri=result["filtri"])


def h_inspect(S: State, q: str, mode: Optional[str] = None,
              tipo: Optional[str] = None, lang: str = "it") -> dict:
    """Smart Query (2026-12-12): un unico ingresso per tavoletta,
    segno o parola. Ambiguita' dichiarata con opzioni, mai scelta
    silenziosa tra tipi diversi."""
    from smart_query import inspect_query
    return inspect_query(S.db, q, mode=mode or None,
                         tipo=tipo or None, lang=_lang(lang))


def h_dossier(S: State, tablet_id: str, mode: Optional[str] = None,
              lang: str = "it") -> dict:
    """Dossier tavoletta (2026-12-12): trascrizione, conto, facce
    collegate in automatico, lacune, divergenze, ipotesi, simili,
    fonti e domande, in una sola chiamata."""
    from smart_query import tablet_dossier
    return tablet_dossier(S.db, tablet_id, mode=mode or None, lang=_lang(lang))



def h_adv_cross_source(S: State, tablet_id: Optional[str] = None) -> dict:
    return _adv(S.db, cross_source_comparison(S.db, tablet_id=tablet_id or None))


def h_adv_cross_source_summary(S: State) -> dict:
    return _adv(S.db, cross_source_comparison(S.db, tablet_id=None))


# ---- fonti accademiche salvate nella piattaforma (2026-12-10, n. 19):
# academic_sources.json (55 fonti di ACADEMIC_SOURCES.md) esposto in
# lettura, filtrabile per categoria/anno. /summary e' il riepilogo con
# conteggi per categoria e anno (stessa funzione, senza risultati).
def h_adv_academic_sources(S: State, category: Optional[str] = None, year: Optional[int] = None) -> dict:
    return _adv(S.db, academic_sources(category=category or None, year=year))


def h_adv_academic_sources_summary(S: State) -> dict:
    res = academic_sources()
    return {"algoritmo": res.algoritmo, "parametri": res.parametri, "evidenza": res.evidenza,
            "totale_fonti": res.evidenza["metrica_esatta"]["totale_fonti"],
            "conteggi_per_categoria": res.evidenza["metrica_esatta"]["conteggi_per_categoria"],
            "conteggi_per_anno": res.evidenza["metrica_esatta"]["conteggi_per_anno"],
            "avvisi": res.avvisi}


# ---- contesto storico generale (2026-12-10, n. 20): solo storia, niente
# sistema di scrittura. 26 voci in minoan_imprint.json, sezione
# contesto_storico_generale, filtrabile per tema. /summary e' il riepilogo
# con conteggi per tema e livello (stessa funzione, senza risultati).
def h_adv_historical_context(S: State, tema: Optional[str] = None) -> dict:
    return _adv(S.db, historical_context(tema=tema or None))


def h_adv_historical_context_summary(S: State) -> dict:
    res = historical_context()
    return {"algoritmo": res.algoritmo, "parametri": res.parametri, "evidenza": res.evidenza,
            "totale_voci_storiche": res.evidenza["metrica_esatta"]["totale_voci_storiche"],
            "conteggi_per_tema": res.evidenza["metrica_esatta"]["conteggi_per_tema"],
            "conteggi_per_livello": res.evidenza["metrica_esatta"]["conteggi_per_livello"],
            "avvisi": res.avvisi}


# ---- integrazione v4 (2026-12-10, ml/SIGN_TYPE_V4_REPORT.md): 13. tipo di segno ML (livello A,
# filtro deterministico + NB solo ambigue, alpha 0,1, temperatura 4,7).
# I candidati logogramma D6' (ex algoritmo 14) sono stati RIMOSSI da UI e API il 2026-12-10
# (ml/FALSE_POSITIVES_CLARIFICATION.md): precisione held-out 26,8% ± 6,7, ~3 falsi allarmi su 4 —
# un prototipo a bassa precisione non e' una funzionalita' del sito. La funzione
# detect_logogram_candidates resta in advanced_algorithms.py come diagnostica di ricerca
# (numeri verificati in check_all.py §1c), senza endpoint. Non integrati: aumento dati (NO-GO),
# livello B glossa (NO-GO, NON VALUTABILE), prior di contesto/merce, Transformer, focal loss,
# combinazioni D6+ML (NO-GO), Platt (non integrato: il suo argmax taglia il richiamo logogramma).
def h_adv_sign_type(S: State, tablet_id: Optional[str] = None, unit_seq: Optional[int] = None,
                    sign_index: int = 0, include_synthetic: bool = False, word: Optional[str] = None,
                    position: int = 0, site: str = "HT", context: str = "PAGINA_PAROLA",
                    prev_utype: str = "tablet_start", next_utype: str = "tablet_end",
                    qty_next: Optional[str] = None, line: int = 1) -> dict:
    """Due modalita': tavoletta (tablet_id + unit_seq, feature esatte dal corpus)
    oppure libera (word = sign_id separati da spazi + contesto dichiarato)."""
    if tablet_id:
        if unit_seq is None:
            raise ValueError("con tablet_id serve anche unit_seq (seq dell'unita' nella tavoletta)")
        return predict_sign_type(S.db, tablet_id, int(unit_seq), int(sign_index),
                                 include_synthetic=include_synthetic)
    if word:
        return predict_sign_type_free(S.db, word=word, position=int(position), site=site, context=context,
                                      prev_utype=prev_utype, next_utype=next_utype, qty_next=qty_next,
                                      line=int(line), include_synthetic=include_synthetic)
    raise ValueError("servono tablet_id+unit_seq oppure word")


def _save_flag(payload: Dict[str, Any]) -> bool:
    save = payload.get("save", True)
    if not isinstance(save, bool):
        raise ValueError("'save' deve essere true o false")
    return save


def h_import_url(S: State, payload: Dict[str, Any]) -> dict:
    # Nessun force via API: un codice esistente produce HTTP 409.
    if not isinstance(payload.get("url"), str) or not payload["url"].strip():
        raise ValueError("serve 'url' come stringa")
    _check_url(payload["url"])
    return fetch_url(S.db, payload["url"], payload.get("tablet_id"), save=_save_flag(payload))


def h_import_corpus(S: State) -> dict:
    return fetch_corpus(S.db)


def h_import_paste(S: State, payload: Dict[str, Any]) -> dict:
    # Nessun force via API: un codice esistente produce HTTP 409 e il
    # corpus resta invariato; una tavoletta nuova resta separata/non verificata.
    if not payload.get("text") or not payload.get("tablet_id"):
        raise ValueError("servono 'tablet_id' e 'text'")
    text = _validate_api_text(payload["text"])
    return import_pasted(S.db, text, payload["tablet_id"], save=_save_flag(payload))


def h_export(S: State, kind: str, *, tablet: Optional[str] = None, sign: str = "", width: int = 4,
             include_synthetic: bool = False) -> Tuple[str, str, str]:
    """Ritorna (contenuto, media_type, nome_file)."""
    if tablet and not S.db.get_tablet(tablet):
        raise KeyError(f"tavoletta '{tablet}' non trovata / tablet '{tablet}' not found")
    if kind == "csv-kwic":
        return S.tools.export_csv("kwic", query=sign, width=width, include_synthetic=include_synthetic), "text/csv", f"kwic_{sign}.csv"
    if kind == "csv-units":
        ids = [tablet] if tablet else None
        return S.tools.export_csv("units", tablet_ids=ids, include_synthetic=include_synthetic), "text/csv", "unita.csv"
    if kind == "json":
        ids = [tablet] if tablet else None
        return (json.dumps(S.tools.export_json(ids, include_synthetic), ensure_ascii=False, indent=1),
                "application/json", "corpus_epidoc_ready.json")
    if kind == "epidoc":
        if not tablet:
            raise ValueError("EpiDoc richiede ?tablet=ID")
        return S.tools.export_epidoc(tablet), "application/xml", f"{tablet}.xml"
    raise ValueError(f"export sconosciuto: {kind}")


# ------------------------------------------------- pipeline modulare (2026-12-11)
# Parametri di esecuzione espliciti + log/report strutturato. Le fasi sono
# eseguibili singolarmente (check | base | advanced | all) senza rilanciare
# tutto. Nessun cambiamento all'API FastAPI: create_app() e' invariata.
PHASES = ("check", "base", "advanced", "all")


def build_run_manifest(phase: str, *, db_path: str = ":memory:", seed_user: bool = False,
                       filters: Optional[Dict[str, Any]] = None, results: Optional[Dict[str, Any]] = None,
                       anomalies: Optional[list[Any]] = None) -> dict:
    """Manifest riproducibile di una esecuzione: parametri espliciti
    (fase, DB, seed, filtri, hash del dataset), risultati e anomalie.
    Lo SHA-256 e' quello dello snapshot gia' documentato, mai inventato;
    'snapshot_verificato' e' True solo se il file esiste e l'hash coincide."""
    snapshot_path = _snapshot_path()
    snap_ok = False
    if snapshot_path.is_file():
        import hashlib
        snap_ok = hashlib.sha256(snapshot_path.read_bytes()).hexdigest() == SNAPSHOT_SHA256
    return {"progetto": "Knossos Algorithm (Lineare A)", "fase": phase,
            "parametri": {"db_path": db_path, "seed_user": seed_user,
                          "filtri": dict(filters) if filters else {},
                          "dataset": {"snapshot": str(snapshot_path),
                                      "sha256_documentato": DATASET_SHA256,
                                      "snapshot_verificato": snap_ok}},
            "risultati": results or {}, "anomalie": anomalies or [],
            "nota": "Anomalie = esiti di check_all.py / calcoli non conformi ai valori attesi documentati; "
                    "un'anomalia non e' un'interpretazione linguistica."}


def run_phase(phase: str, *, db_path: str = ":memory:", seed_user: bool = False,
              filters: Optional[Dict[str, Any]] = None,
              output_path: Optional[str] = None) -> dict:
    """Esegue una singola fase e restituisce il manifest. Se output_path e'
    dato, il manifest JSON viene scritto li' (log/report strutturato)."""
    if phase not in PHASES:
        raise ValueError(f"fase non valida: {phase!r}. Fasi: {', '.join(PHASES)}")
    filters = dict(filters) if filters else {}
    results: Dict[str, Any] = {}
    anomalies: list[Any] = []
    if phase in ("check", "all"):
        import check_all as _ca
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = _ca.main()
        out = buf.getvalue()
        m = re.search(r"-- check_all: (\d+) OK, (?:(\d+) AMBIGUI, )?(\d+) FAIL", out)
        results["check"] = {"exit_code": code,
                            "ok": int(m.group(1)) if m else None,
                            "ambigui": int(m.group(2)) if m and m.group(2) else 0,
                            "fail": int(m.group(3)) if m else None,
                            "output": out}
        if code != 0:
            anomalies.append({"fase": "check", "dettaglio": "check_all.py ha restituito FAIL (vedi output)"})
    if phase in ("base", "all"):
        S = State(db_path, seed_user=seed_user)
        st = h_stats(S)
        an = h_analyze(S, {"tablet_id": "HT13"})
        results["base"] = {"stats": st,
                           "ht13_esito": an["calcoli_deterministici"][0]["esito"] if an["calcoli_deterministici"] else None,
                           "ht13_delta": an["calcoli_deterministici"][0]["delta"] if an["calcoli_deterministici"] else None,
                           "avvisi": an["avvisi"]}
        if an["calcoli_deterministici"] and an["calcoli_deterministici"][0]["esito"] != "discrepante":
            anomalies.append({"fase": "base", "dettaglio": "HT13 atteso 'discrepante' (Δ=-1/2), trovato altro esito"})
    if phase in ("advanced", "all"):
        S = State(db_path, seed_user=seed_user)
        sc = h_adv_site_commodity(S)
        rf = h_adv_formulas(S)
        la = h_adv_lacunae(S)
        results["advanced"] = {
            "site_commodity": {"n_coppie": len(sc["risultati"]),
                               "diagnostica_standard": sc.get("diagnostica_standard")},
            "formulas": {"n_risultati": len(rf["risultati"])},
            "lacunae": {"n_tavolette": len(la["risultati"])}}
    manifest = build_run_manifest(phase, db_path=db_path, seed_user=seed_user,
                                  filters=filters, results=results, anomalies=anomalies)
    if output_path:
        Path(output_path).write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


# --------------------------------------------------------------------- app
def create_app(db_path: str = DB_PATH):
    from contextlib import asynccontextmanager

    from fastapi import Body, FastAPI, HTTPException, Query            # import locale: i test non lo richiedono
    from fastapi.responses import FileResponse, JSONResponse, Response
    from fastapi.staticfiles import StaticFiles

    # ASGI import and schema inspection must not open or bootstrap a corpus.
    from threading import Lock

    class LazyState:
        instance = None
        lock = Lock()

        def __getattr__(self, name):
            with self.lock:
                if self.instance is None:
                    self.instance = State(db_path)
                return getattr(self.instance, name)

    S = LazyState()

    @asynccontextmanager
    async def lifespan(_app):
        try:
            yield
        finally:
            if S.instance is not None:
                S.instance.db.con.close()
                S.instance = None

    app = FastAPI(lifespan=lifespan, title="Piattaforma epigrafica Lineare A", version="0.1.0",
                  description="Esplora e verifica ipotesi su 1.712 tavolette in Lineare A: motore deterministico a regole (nessun LLM). Dati, calcoli e ipotesi separati ed etichettati (a)/(b)/(c); nessuna traduzione inventata.")

    def guard(fn, *a, **kw):
        try:
            return JSONResponse(fn(*a, **kw))
        except KeyError as e:
            raise HTTPException(404, str(e).strip("'\""))
        except TabletExistsError as e:
            raise HTTPException(409, str(e))
        except (ValueError, TypeError) as e:
            raise HTTPException(400, str(e))
        except Exception as e:                    # rete, parsing, ecc.: dettaglio generico, senza leak interni;
            logger.exception("errore interno: %s", type(e).__name__)   # il dettaglio va nei log, non nella risposta
            raise HTTPException(502, "Errore interno del server")

    @app.get("/api/stats")
    def stats():
        return guard(h_stats, S)

    @app.get("/api/health")
    def health():
        return guard(h_health, S)

    @app.get("/api/tablets")
    def tablets(site: Optional[str] = None, q: Optional[str] = None, include_synthetic: bool = True,
                limit: int = 200, offset: int = 0):
        return guard(h_tablets, S, site, q, include_synthetic, limit, offset)

    @app.get("/api/tablets/{tablet_id}")
    def tablet(tablet_id: str):
        return guard(h_tablet, S, tablet_id)

    @app.post("/api/analyze")
    def analyze(payload: Dict[str, Any] = Body(...)):
        return guard(h_analyze, S, payload)

    @app.get("/api/kwic")
    def kwic(sign: str, width: int = 4, include_synthetic: bool = False):
        return guard(h_kwic, S, sign, width, include_synthetic)

    @app.get("/api/kober")
    def kober(min_len: int = 3, min_prefix: int = 2, max_dist: int = 2, include_synthetic: bool = False, min_freq: int = 1):
        return guard(h_kober, S, min_len, min_prefix, max_dist, include_synthetic, min_freq)

    @app.get("/api/linearb")
    def linearb(word: str):
        return guard(h_linearb, S, word)

    @app.get("/api/linearb/scan")
    def lbscan(include_synthetic: bool = False):
        return guard(h_lb_scan, S, include_synthetic)

    @app.post("/api/import/url")
    def imp_url(payload: Dict[str, Any] = Body(...)):
        return guard(h_import_url, S, payload)

    @app.post("/api/import/corpus")
    def imp_corpus():
        return guard(h_import_corpus, S)

    @app.post("/api/import/paste")
    def imp_paste(payload: Dict[str, Any] = Body(...)):
        return guard(h_import_paste, S, payload)

    @app.get("/api/export/{kind}")
    def export(kind: str, tablet: Optional[str] = None, sign: str = "", width: int = 4, include_synthetic: bool = False):
        try:
            body, media, name = h_export(S, kind, tablet=tablet, sign=sign, width=width, include_synthetic=include_synthetic)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except Exception as e:                    # uniforme con guard(): dettaglio generico, log interno
            logger.exception("errore interno export: %s", type(e).__name__)
            raise HTTPException(502, "Errore interno del server")
        return Response(body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"'})

    # ---- algoritmi avanzati (v3.0)
    @app.post("/api/advanced/gaps")
    def adv_gaps(payload: Dict[str, Any] = Body(...)):
        return guard(h_adv_gaps, S, payload)

    @app.get("/api/advanced/similarity")
    def adv_similarity(target: str, level: str = "sign", top: int = 10, min_n: int = 1, include_synthetic: bool = False,
                       feature_mode: str = "marginal"):
        return guard(h_adv_similarity, S, target, level, top, min_n, include_synthetic, feature_mode)

    @app.get("/api/advanced/network")
    def adv_network(weight_mode: str = "frequenza", include_synthetic: bool = False, top: int = 10, include_graph: bool = True,
                    mode: Optional[str] = None, hub_percentile: Optional[float] = None):
        return guard(h_adv_network, S, weight_mode, include_synthetic, top, include_graph, mode, hub_percentile)

    @app.get("/api/advanced/entropy")
    def adv_entropy(threshold: Optional[float] = None, min_prefix_len: Optional[int] = None, min_occ: int = 3,
                    include_synthetic: bool = False, return_all: bool = False, mode: Optional[str] = None):
        return guard(h_adv_entropy, S, threshold, min_prefix_len, min_occ, include_synthetic, return_all, mode)

    @app.get("/api/advanced/bivalence")
    def adv_bivalence(min_occ: Optional[int] = None, definition: str = "strict", sort_by: str = "bivalenza",
                      class_filter: Optional[str] = None, top: int = 50, include_synthetic: bool = False,
                      mode: Optional[str] = None):
        return guard(h_adv_bivalence, S, min_occ, definition, sort_by, class_filter, top, include_synthetic, mode)

    @app.get("/api/advanced/multiface/{tablet_id}")
    def adv_multiface(tablet_id: str, include_synthetic: bool = False, use_unverified_fractions: bool = True):
        return guard(h_adv_multiface, S, tablet_id, include_synthetic, use_unverified_fractions)

    @app.get("/api/advanced/collocations")
    def adv_collocations(min_freq: Optional[int] = None, top: int = 50, include_synthetic: bool = False,
                         sort_by: str = "pmi", mode: Optional[str] = None):
        return guard(h_adv_collocations, S, min_freq, top, include_synthetic, sort_by, mode)

    # ---- nuovi algoritmi deterministici (2026-12-09): backend + UI integrata in static/index.html, sezione sec-new-algorithms
    @app.get("/api/advanced/cooccurrences")
    def adv_cooccurrences(min_freq: int = 2, top: int = 50, include_synthetic: bool = False):
        return guard(h_adv_cooccurrences, S, min_freq, top, include_synthetic)

    @app.get("/api/advanced/sign-ngrams")
    def adv_sign_ngrams(n: int = 2, min_freq: int = 2, top: int = 50, include_synthetic: bool = False):
        return guard(h_adv_sign_ngrams, S, n, min_freq, top, include_synthetic)

    @app.get("/api/advanced/distribution")
    def adv_distribution(include_synthetic: bool = False, top_signs: int = 5):
        return guard(h_adv_distribution, S, include_synthetic, top_signs)

    @app.get("/api/advanced/zipf")
    def adv_zipf(min_freq: int = 1, top: int = 50, include_synthetic: bool = False):
        return guard(h_adv_zipf, S, min_freq, top, include_synthetic)

    @app.get("/api/advanced/anomalies")
    def adv_anomalies(include_synthetic: bool = False, top: int = 200):
        return guard(h_adv_anomalies, S, include_synthetic, top)

    # ---- espansione di ricerca (2026-12-10): algoritmi 15-18
    @app.get("/api/advanced/site-commodity")
    def adv_site_commodity(include_synthetic: bool = False, top: int = 200):
        return guard(h_adv_site_commodity, S, include_synthetic, top)

    @app.get("/api/advanced/formulas")
    def adv_formulas(min_tablets: Optional[int] = None, top: int = 50, include_synthetic: bool = False,
                     mode: Optional[str] = None):
        return guard(h_adv_formulas, S, min_tablets, top, include_synthetic, mode)

    @app.get("/api/advanced/lacunae")
    def adv_lacunae(include_synthetic: bool = False, top: int = 100):
        return guard(h_adv_lacunae, S, include_synthetic, top)

    # Strumento 21: espressioni simili, anche danneggiate (candidati da verificare)
    @app.get("/api/advanced/similar-expressions")
    def adv_similar_expressions(threshold: Optional[float] = None, top: int = 50,
                                include_synthetic: bool = False, mode: Optional[str] = None):
        return guard(h_adv_similar_expressions, S, threshold, top, include_synthetic, mode)

    # Strumento 22: ipotesi sul contesto dei simboli (solo livello (b))
    @app.get("/api/advanced/context-hypotheses")
    def adv_context_hypotheses(tablet_id: Optional[str] = None,
                               sign: Optional[str] = None,
                               word: Optional[str] = None,
                               category: Optional[str] = None,
                               lang: str = "it", limit: Optional[int] = None,
                               mode: Optional[str] = None):
        return guard(h_adv_context_hypotheses, S, tablet_id, sign, word,
                     category, lang, limit, mode)

    # Smart Query + dossier (2026-12-12): unico ingresso, ambiguita' dichiarata
    @app.get("/api/inspect")
    def inspect(q: str, mode: Optional[str] = None, tipo: Optional[str] = None,
                lang: str = "it"):
        return guard(h_inspect, S, q, mode, tipo, lang)

    @app.get("/api/dossier/{tablet_id}")
    def dossier(tablet_id: str, mode: Optional[str] = None, lang: str = "it"):
        return guard(h_dossier, S, tablet_id, mode, lang)

    @app.get("/api/advanced/cross-source")
    def adv_cross_source(tablet_id: Optional[str] = None):
        return guard(h_adv_cross_source, S, tablet_id)

    @app.get("/api/advanced/cross-source/summary")
    def adv_cross_source_summary():
        return guard(h_adv_cross_source_summary, S)

    # ---- fonti accademiche nella piattaforma (2026-12-10, n. 19)
    @app.get("/api/advanced/academic-sources")
    def adv_academic_sources(category: Optional[str] = None, year: Optional[int] = None):
        return guard(h_adv_academic_sources, S, category, year)

    @app.get("/api/advanced/academic-sources/summary")
    def adv_academic_sources_summary():
        return guard(h_adv_academic_sources_summary, S)

    # ---- contesto storico generale (2026-12-10, n. 20)
    @app.get("/api/advanced/historical-context")
    def adv_historical_context(tema: Optional[str] = None):
        return guard(h_adv_historical_context, S, tema)

    @app.get("/api/advanced/historical-context/summary")
    def adv_historical_context_summary():
        return guard(h_adv_historical_context_summary, S)

    # ---- integrazione v4 (2026-12-10): 13. tipo di segno ML.
    # L'ex endpoint /api/advanced/logogram-candidates (14. candidati D6') e' stato
    # RIMOSSO il 2026-12-10 (ml/FALSE_POSITIVES_CLARIFICATION.md): P held-out
    # 26,8% ± 6,7, ~3 falsi allarmi su 4 — un prototipo a bassa precisione non
    # e' una funzionalita' del sito.
    @app.get("/api/advanced/sign-type")
    def adv_sign_type(tablet_id: Optional[str] = None, unit_seq: Optional[int] = None,
                      sign_index: int = 0, include_synthetic: bool = False, word: Optional[str] = None,
                      position: int = 0, site: str = "HT", context: str = "PAGINA_PAROLA",
                      prev_utype: str = "tablet_start", next_utype: str = "tablet_end",
                      qty_next: Optional[str] = None, line: int = 1):
        return guard(h_adv_sign_type, S, tablet_id, unit_seq, sign_index, include_synthetic,
                     word, position, site, context, prev_utype, next_utype, qty_next, line)


    static_dir = STATIC_DIR
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

        @app.get("/")
        def index():
            return FileResponse(static_dir / "index.html")

    return app


try:
    app = create_app()
except ImportError:                       # FastAPI non installato: i moduli restano usabili
    app = None


# ----------------------------------------------------------------- self-test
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

    S = State(":memory:", seed_user=False)
    print("== handler (logica dell'API, senza FastAPI) ==")
    check("stats: avviso di corpus ridotto", h_stats(S)["avviso"] is not None)
    check("lista tavolette senza sintetiche", all(t["provenance"] != PROV_SYNTHETIC
                                               for t in h_tablets(S, include_synthetic=False)["tavolette"]))
    check("paginazione: default limit=200, offset=0, 'totale' = conteggio con gli stessi filtri",
          (lambda r: r["limit"] == 200 and r["offset"] == 0 and r["totale"] == len(S.db.list_tablets(limit=10000))
           and r["n"] == min(200, r["totale"]))(h_tablets(S)))
    check("paginazione: limit=2, offset=1 -> 2 tavolette, offset riportato, totale invariato",
          (lambda r: r["n"] == 2 and r["offset"] == 1 and r["totale"] == len(S.db.list_tablets(limit=10000)))(h_tablets(S, limit=2, offset=1)))
    check("paginazione: limit fuori intervallo e offset negativo vengono clampati, non rifiutati",
          (lambda r: r["limit"] == 1000 and r["offset"] == 0)(h_tablets(S, limit=99999, offset=-5)))
    check("tablet HT 13 (id con spazio)", h_tablet(S, "HT 13")["tavoletta"]["display_id"] == "HT 13")
    try:
        h_tablet(S, "NOPE")
        check("tavoletta inesistente -> KeyError", False)
    except KeyError:
        check("tavoletta inesistente -> KeyError", True)
    # The single-tablet analysis does not consume corpus-wide statistics.
    queries: list[str] = []
    S.db.con.set_trace_callback(queries.append)
    try:
        a = h_analyze(S, {"tablet_id": "HT13"})
        tablet_queries = queries[:]
        queries.clear()
        h_analyze(S, {"text": "ku-ro 5", "mode": "translit"})
    finally:
        S.db.con.set_trace_callback(None)
    check("analisi locale: un lookup per tavoletta, nessuna query per testo fornito",
          len(tablet_queries) == 1 and "FROM tablets WHERE id=" in tablet_queries[0]
          and not queries, str((tablet_queries, queries)))
    check("analisi HT13 reale: ku-ro 130½ vs somma 131 -> 'discrepante' (come segnalano le fonti)",
          a["calcoli_deterministici"] and a["calcoli_deterministici"][0]["esito"] == "discrepante"
          and a["calcoli_deterministici"][0]["somma_calcolata"] == "131", str(a["calcoli_deterministici"]))
    check("HT13: avviso lacune (somme non affidabili) presente", any("lacune" in w for w in a["avvisi"]))
    check("HT13: analyzer minimo NON inventa R4 (regole_applicate vuote, nota esplicita)",
          a["ipotesi_analitiche_modello"]["regole_applicate"] == [] and a["ipotesi_analitiche_modello"]["disponibile"] is False)
    check("HT13: ogni calcolo ha spiegazione e residuo (= delta, -1/2)",
          a["calcoli_deterministici"] and all(c.get("spiegazione") for c in a["calcoli_deterministici"])
          and a["calcoli_deterministici"][0].get("residuo") == "-1/2", str(a["calcoli_deterministici"]))
    check("HT13: da-si-*118 resta dato epigrafico certo, nessuna R6 inventata",
          any(u["translit"] == "da-si-*118" for u in a["dati_epigrafici_certi"])
          and a["ipotesi_analitiche_modello"]["regole_applicate"] == [])
    check("output separa certi/calcoli/ipotesi + report", {"dati_epigrafici_certi", "calcoli_deterministici",
                                                          "ipotesi_analitiche_modello", "report_testuale"} <= set(a))
    b = h_analyze(S, {"tablet_id": "FIXTURE-HT122b", "context_subtotals": {"HT122a": 32}})
    check("fixture 122b con sub-totale esterno: po-to-ku-ro verificato",
          [c["esito"] for c in b["calcoli_deterministici"]] == ["verificato", "verificato"])
    check("R5 non disponibile in analyzer minimo: regole_applicate vuote, nota esplicita",
          b["ipotesi_analitiche_modello"]["regole_applicate"] == [] and "R4/R5/R6" in b["ipotesi_analitiche_modello"]["nota"])
    c = h_analyze(S, {"text": "𐄁 𐙓 𐄁 𐄉"})
    check("glifo 𐙓: avviso AB188, nessuna R6", not any(r["rule"] == "R6" for r in c["ipotesi_analitiche_modello"]["regole_applicate"])
          and any("AB188" in w for w in c["avvisi"]))
    c = h_analyze(S, {"text": "𐄁 𐙓 𐄁 𐄉", "legacy_aliases": True})
    check("legacy_aliases=True: nessuna R6 inventata, alias registrato nei dati certi",
          c["ipotesi_analitiche_modello"]["regole_applicate"] == [])
    for bad in ({}, {"text": "  "}, {"text": "ku-ro 1", "context_subtotals": [1]}):
        try:
            h_analyze(S, bad)
            check(f"input non valido {bad} rifiutato", False)
        except ValueError:
            check(f"input non valido {bad} rifiutato", True)
    check("kwic via handler", h_kwic(S, "ku")["totale"] >= 3)
    check("kober via handler (corpus reale piccolo: nessun gruppo, avviso)", h_kober(S)["avviso"] is not None)
    check("linearb via handler", h_linearb(S, "pa-i-to")["esito"] == "corrispondenza_nel_lessico_LB_curato")
    body, mt, name = h_export(S, "epidoc", tablet="HT13")
    check("export EpiDoc", mt == "application/xml" and "TEI" in body[:60] and name == "HT13.xml")
    check("export CSV KWIC", h_export(S, "csv-kwic", sign="ku")[1] == "text/csv")
    for u in ("http://lineara.xyz/x.js", "https://evil.example/x.js", "file:///etc/passwd", "https://169.254.169.254/"):
        try:
            _check_url(u)
            check(f"URL bloccato: {u}", False)
        except ValueError:
            check(f"URL bloccato: {u}", True)
    try:
        _check_url("https://raw.githubusercontent.com/mwenge/lineara.xyz/master/LinearAInscriptions.js")
        check("URL del corpus ammesso", True)
    except ValueError:
        check("URL del corpus ammesso", False)
    try:
        h_export(S, "nope")
        check("export sconosciuto rifiutato", False)
    except ValueError:
        check("export sconosciuto rifiutato", True)
    print("== deploy: percorsi e seed ==")
    check("BASE_DIR/STATIC_DIR assoluti e risolti da __file__ (non dalla cwd)", BASE_DIR.is_absolute() and STATIC_DIR == BASE_DIR / "static" and (STATIC_DIR / "index.html").is_file())
    h = h_health(S)
    check("health: static e signs_db trovati, nessun percorso assoluto esposto", h["static_index_presente"] and h["signs_db_presente"] and h["vercel"] is False and "db_path" not in h and "static_dir" not in h)
    Su = State(":memory:")
    check("State con seed utente: 9 tavolette non verificate segnalate in /api/stats", h_stats(Su)["tavolette_seed_utente_non_verificate"] == 9 and "NON verificate" in h_stats(Su)["avviso"])
    check("analisi di HT 122b via API: A346 isolato resta dato certo, nessuna R5 inventata",
          any(u["translit"] == "*346" for u in h_analyze(Su, {"tablet_id": "HT122b"})["dati_epigrafici_certi"])
          and h_analyze(Su, {"tablet_id": "HT122b"})["ipotesi_analitiche_modello"]["regole_applicate"] == [])
    check("analisi di HT 24b: AB118 isolato resta dato certo, nessuna R6 inventata",
          h_analyze(Su, {"tablet_id": "HT24b"})["ipotesi_analitiche_modello"]["regole_applicate"] == [])
    print("== algoritmi avanzati (handler) ==")
    from database import PROV_SYNTHETIC as _SYN
    for tid, tx in (("HT971a", "da-ta-ru VIR 20\nku-ro VIR 32"),
                    ("HT971b", "| *346 | VIR 30\nda-ta-ru VIR 20\nke-ra-mi VIR 15\nku-ro VIR 65\npo-to-ku-ro VIR 97"),
                    ("HT972", "| *118 | 3\nda-si-*118 VIR 1\nqa-*118 2\nka-ta-ru 1\nka-ta-ne 1\nka-ta-mi 1\nka-ta-si 1")):
        S.db.add_tablet(tid, tx, mode="translit", provenance=_SYN, source="test")
    g = h_adv_gaps(S, {"tablet_id": "HT13"})
    check("API gaps: HT13 Δ=-1/2 e blocco epistemico", g["risultati"][0]["delta"] == "-1/2" and g["evidenza"]["metrica_esatta"]["aritmetica"].startswith("fractions"))
    check("API gaps da testo con lacuna: ricostruito 2",
          h_adv_gaps(S, {"text": "da-ta-ru VIN 5\nke-ra-mi VIN [...]\npa-ta-ne VIN 3\nku-ro VIN 10"})["risultati"][0]["valore_ricostruito"] == "2")
    mf = h_adv_multiface(S, "HT971b", include_synthetic=True)
    check("API multiface: HT971a collegata, po-to-ku-ro 65+32=97 esatto",
          mf["risultati"][0]["collegamento"]["facce_collegate"][0]["id"] == "HT 971a" and mf["risultati"][0]["soluzione"][1]["stato"] == "esatto")
    biv = h_adv_bivalence(S, min_occ=2, include_synthetic=True)
    check("API bivalenza: AB118 candidato bivalente", {x["sign_id"]: x["classificazione"] for x in biv["risultati"]}.get("AB118") == "segno_bivalente_candidato")
    net = h_adv_network(S, include_synthetic=True)
    check("API rete: grafo nodes/edges serializzabile con type/betweenness", net["risultati"][0]["grafo"]["nodes"] and "betweenness" in net["risultati"][0]["grafo"]["nodes"][0]
          and {"source", "target", "weight"} <= set(net["risultati"][0]["grafo"]["edges"][0]))
    check("API rete: include_graph=False omette il grafo", "grafo" not in h_adv_network(S, include_synthetic=True, include_graph=False)["risultati"][0])
    check("API entropia: radice ka-ta con H=2", any(r["radice"] == "ka-ta" and abs(r["entropia_bit"] - 2.0) < 1e-9 for r in h_adv_entropy(S, include_synthetic=True)["risultati"]))
    check("API similarita': AB118 eseguita, nessun crash", "risultati" in h_adv_similarity(S, "AB118", include_synthetic=True))
    check("API collocazioni", "risultati" in h_adv_collocations(S, include_synthetic=True, min_freq=1))
    check("API nuovi algoritmi 8-12 (2026-12-09)",
          all("risultati" in h(S, include_synthetic=True) for h in
              (lambda S, include_synthetic: h_adv_cooccurrences(S, min_freq=1, include_synthetic=include_synthetic),
               lambda S, include_synthetic: h_adv_sign_ngrams(S, min_freq=1, include_synthetic=include_synthetic),
               h_adv_distribution, h_adv_zipf, h_adv_anomalies)))
    print("== espansione di ricerca 15-18 (handler, 2026-12-10) ==")
    sc = h_adv_site_commodity(S, include_synthetic=True)
    check("API rete siti-merci: HT/GRA sintetico (HT971a/b: VIR) e seed reali presenti, con totali e mediane",
          any(r["sito"] == "HT" and r["glossa"] == "VIR" and r["unita_logogramma"] >= 2 for r in sc["risultati"])
          and all("quantita_totale" in r and "quantita_mediana" in r for r in sc["risultati"])
          and "(a)" in sc["evidenza"]["metrica_esatta"]["livello_valutazione"], str(sc["evidenza"]["metrica_esatta"]))
    rf = h_adv_formulas(S, include_synthetic=True)
    check("API formule: ku-ro in controllo, non nel top; risultati con tavolette e siti",
          any(c["parola"] == "ku-ro" for c in rf["evidenza"]["controllo_ku_ro"])
          and all(r.get("parola") != "ku-ro" and r.get("parola") != "po-to-ku-ro" for r in rf["risultati"]
                  if r["tipo"] == "parola_ripetuta")
          and all("tavolette" in r and "siti" in r for r in rf["risultati"]), str(rf["evidenza"]["metrica_esatta"]))
    la = h_adv_lacunae(S, include_synthetic=True)
    check("API lacune: HT13 reale con 2 unita' lacuna su 22 (quota 0,0909), 2 adiacenti a quantita'",
          (lambda d: d is not None and d["unita_lacuna"] == 2 and d["unita_totali"] == 22
           and abs(d["quota_lacune_su_unita"] - 0.0909) < 1e-9 and d["lacune_adiacenti_a_quantita"] == 2)
          (next((r for r in h_adv_lacunae(S, include_synthetic=True, top=2000)["risultati"]
                 if r["tablet_id"] == "HT13"), None)), str(la["evidenza"]["metrica_esatta"]))
    cs = h_adv_cross_source(S)
    check("API cross-source riepilogo: 4 fonti, SigLA 68 divergenze mancanti nel file (400/468)",
          len(cs["risultati"]) == 4
          and {r["fonte"]: r["divergenze_mancanti_nel_file"] for r in cs["risultati"]}["sigla"] == 68
          and {r["fonte"]: r["divergenze_mancanti_nel_file"] for r in cs["risultati"]}["kaphtor"] == 0,
          str(cs["risultati"]))
    cs3 = h_adv_cross_source(S, tablet_id="HT13")
    check("API cross-source HT13: sigla length_diff 'lunghezze 29 vs 27 (+lacune)', 4 fonti",
          len(cs3["risultati"]) == 4
          and next(r for r in cs3["risultati"] if r["fonte"] == "sigla")["esito"] == "length_diff"
          and next(r for r in cs3["risultati"] if r["fonte"] == "sigla")["dettaglio"] == "lunghezze 29 vs 27 (+lacune)",
          str(cs3["risultati"]))
    check("API cross-source HT13: kaphtor 'non_riportato_nel_file' (il file non distingue identica/assente)",
          next(r for r in h_adv_cross_source(S, tablet_id="HT13")["risultati"]
               if r["fonte"] == "kaphtor")["esito"] == "non_riportato_nel_file")
    check("API cross-source summary = riepilogo senza tablet_id",
          h_adv_cross_source_summary(S)["evidenza"] == h_adv_cross_source(S)["evidenza"])
    try:
        h_adv_cross_source(S, tablet_id="NOPE")
        check("cross-source su tavoletta inesistente -> KeyError", False)
    except KeyError:
        check("cross-source su tavoletta inesistente -> KeyError", True)
    check("formule: min_tablets=1 viene clampato a 2 (stesso risultato di min_tablets=2)",
          h_adv_formulas(S, min_tablets=1)["evidenza"] == h_adv_formulas(S, min_tablets=2)["evidenza"])
    print("== fonti accademiche nella piattaforma 19 (handler, 2026-12-10) ==")
    _ac_h = h_adv_academic_sources(S)
    check("API academic-sources: 55 fonti, per categoria 25 articoli / 7 atti / 3 capitoli handbook / 2 istituzionali, per anno 2026 = 10",
          len(_ac_h["risultati"]) == 55
          and _ac_h["evidenza"]["metrica_esatta"]["conteggi_per_categoria"]["articolo_peer_reviewed"] == 25
          and _ac_h["evidenza"]["metrica_esatta"]["conteggi_per_categoria"]["atti_convegno"] == 7
          and _ac_h["evidenza"]["metrica_esatta"]["conteggi_per_categoria"]["capitolo_handbook"] == 3
          and _ac_h["evidenza"]["metrica_esatta"]["conteggi_per_categoria"]["istituzionale"] == 2
          and _ac_h["evidenza"]["metrica_esatta"]["conteggi_per_anno"]["2026"] == 10,
          str(_ac_h["evidenza"]["metrica_esatta"]))
    check("API academic-sources: filtri categoria=preprint (1, Tsirkas 2026) e year=2024 (6)",
          len(h_adv_academic_sources(S, category="preprint")["risultati"]) == 1
          and h_adv_academic_sources(S, category="preprint")["risultati"][0]["id"] == "tsirkas-2026"
          and len(h_adv_academic_sources(S, year=2024)["risultati"]) == 6,
          str(h_adv_academic_sources(S, year=2024)["evidenza"]["metrica_esatta"]))
    check("API academic-sources/summary: totale 55, conteggi per categoria/anno, nessun elenco di fonti",
          h_adv_academic_sources_summary(S)["totale_fonti"] == 55
          and h_adv_academic_sources_summary(S)["conteggi_per_categoria"]["monografia"] == 5
          and "risultati" not in h_adv_academic_sources_summary(S),
          str(h_adv_academic_sources_summary(S)))
    try:
        h_adv_academic_sources(S, category="decifrazione")
        check("API academic-sources categoria non valida -> ValueError", False)
    except ValueError:
        check("API academic-sources categoria non valida -> ValueError", True)
    print("== contesto storico generale 20 (handler, 2026-12-10, solo storia) ==")
    _hc_h = h_adv_historical_context(S)
    check("API historical-context: 26 voci, per tema 6 palazzi / 5 economia / 4 cronologia",
          len(_hc_h["risultati"]) == 26
          and _hc_h["evidenza"]["metrica_esatta"]["conteggi_per_tema"]["palazzi"] == 6
          and _hc_h["evidenza"]["metrica_esatta"]["conteggi_per_tema"]["economia_commercio"] == 5
          and _hc_h["evidenza"]["metrica_esatta"]["conteggi_per_tema"]["cronologia"] == 4,
          str(_hc_h["evidenza"]["metrica_esatta"]))
    check("API historical-context: filtri tema=religione (4) e tema=fine (3); UNESCO presente con URL ufficiale",
          len(h_adv_historical_context(S, tema="religione")["risultati"]) == 4
          and len(h_adv_historical_context(S, tema="fine")["risultati"]) == 3
          and any(r["voce"] == "unesco_sei_centri" and r.get("url") == "https://whc.unesco.org/en/list/1733/"
                  for r in _hc_h["risultati"]))
    check("API historical-context/summary: totale 26, conteggi per tema/livello, nessun elenco di voci",
          h_adv_historical_context_summary(S)["totale_voci_storiche"] == 26
          and h_adv_historical_context_summary(S)["conteggi_per_tema"]["religione"] == 4
          and "risultati" not in h_adv_historical_context_summary(S),
          str(h_adv_historical_context_summary(S)))
    try:
        h_adv_historical_context(S, tema="scrittura")
        check("API historical-context tema non valido -> ValueError", False)
    except ValueError:
        check("API historical-context tema non valido -> ValueError", True)
    for name, out in (("gaps", g), ("multiface", mf), ("bivalenza", biv), ("rete", net)):
        json.dumps(out)
    for bad in (lambda: h_adv_gaps(S, {}), lambda: h_adv_similarity(S, "x", level="zzz"), lambda: h_adv_bivalence(S, definition="x")):
        try:
            bad()
            check("parametro non valido rifiutato", False)
        except ValueError:
            check("parametro non valido rifiutato", True)
    try:
        h_adv_multiface(S, "NOPE")
        check("multiface su tavoletta inesistente -> KeyError", False)
    except KeyError:
        check("multiface su tavoletta inesistente -> KeyError", True)
    print("== pipeline modulare run_phase (2026-12-11) ==")
    _man = build_run_manifest("base", db_path=":memory:", seed_user=False)
    _snap_present = Path(_man["parametri"]["dataset"]["snapshot"]).is_file()
    check("manifest: fase, db_path, seed_user e SHA-256 dello snapshot documentato (mai inventato)",
          _man["fase"] == "base" and _man["parametri"]["db_path"] == ":memory:"
          and _man["parametri"]["dataset"]["sha256_documentato"] == "9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e"
          and _man["parametri"]["dataset"]["snapshot_verificato"] is _snap_present,
          str(_man["parametri"]["dataset"]))
    _rb = run_phase("base", db_path=":memory:", seed_user=False)
    check("run_phase('base'): HT13 discrepante Δ=-1/2, nessuna anomalia",
          _rb["risultati"]["base"]["ht13_esito"] == "discrepante"
          and _rb["risultati"]["base"]["ht13_delta"] == "-1/2" and _rb["anomalie"] == [],
          str(_rb["risultati"]["base"]))
    _ra = run_phase("advanced", db_path=":memory:", seed_user=False)
    check("run_phase('advanced'): site-commodity con diagnostica_standard (copertura token validi)",
          _ra["risultati"]["advanced"]["site_commodity"]["diagnostica_standard"] is not None
          and _ra["risultati"]["advanced"]["site_commodity"]["diagnostica_standard"]["copertura_token_validi"] is not None,
          str(_ra["risultati"]["advanced"]["site_commodity"]))
    check("h_adv_*: ogni risposta avanzata porta diagnostica_standard (wrapper _adv)",
          all("diagnostica_standard" in h(S) for h in
              (lambda S: h_adv_cooccurrences(S, min_freq=1, include_synthetic=True),
               lambda S: h_adv_zipf(S, include_synthetic=True),
               lambda S: h_adv_site_commodity(S, include_synthetic=True))))
    check("diagnostica_standard non cambia i numeri: evidenza site-commodity identica alla funzione diretta",
          h_adv_site_commodity(S, include_synthetic=True)["evidenza"]
          == json.loads(json.dumps(site_commodity_network(S.db, include_synthetic=True).to_dict(), default=str))["evidenza"])
    try:
        run_phase("nope")
        check("run_phase con fase non valida -> ValueError", False)
    except ValueError:
        check("run_phase con fase non valida -> ValueError", True)
    print(f"-- main: {ok} OK, {fail} FAIL  | FastAPI app creata: {app is not None}")
    return fail


if __name__ == "__main__":
    import sys
    if "--test" in sys.argv or app is None:
        raise SystemExit(1 if _selftest() else 0)
    _parser = argparse.ArgumentParser(description="Knossos Algorithm — pipeline modulare (Lineare A)")
    _parser.add_argument("--phase", choices=list(PHASES), default=None,
                         help="esegue una singola fase (check | base | advanced | all) e stampa il manifest JSON; senza --phase avvia il server")
    _parser.add_argument("--db", default=":memory:", help="percorso DB per la fase (default :memory: con seed)")
    _parser.add_argument("--seed-user", action="store_true", help="include il seed utente non verificato")
    _parser.add_argument("--output", default=None, help="file JSON dove salvare il manifest della fase")
    _args = _parser.parse_args()
    if _args.phase:
        _manifest = run_phase(_args.phase, db_path=_args.db, seed_user=_args.seed_user, output_path=_args.output)
        print(json.dumps(_manifest, ensure_ascii=False, indent=1))
        raise SystemExit(1 if _manifest["anomalie"] else 0)
    import uvicorn  # type: ignore
    uvicorn.run(app, host="127.0.0.1", port=8000)
