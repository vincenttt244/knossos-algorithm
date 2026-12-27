"""algorithms.ml_signtype - Classificatore Naive Bayes v4 (tipo di segno) e diagnostica D6'."""
from __future__ import annotations

import json
import hashlib
from copy import deepcopy
from functools import lru_cache
from knossos_contracts import decode_quantity, quantity_evidence
import math
import re
from collections import Counter
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from database import Database
from database import PROV_CORPUS
from database import normalize_key
from tokenizer import SignDB
from .common import AlgorithmResult, _clean_sids, _db_cache, _load, ev


# =============================================================================
# 13-14. INTEGRAZIONE v4 (2026-12-10, ml/SIGN_TYPE_V4_REPORT.md; v3 in
#         ml/ALGORITHM_V3_REPORT.md)
# =============================================================================
# 13. Tipo di segno ML (livello A, v4): FILTRO DETERMINISTICO prima del ML
#     (lacuna = 0 segni -> "lacuna"; quantita' -> "frazione"/"numero" dalla
#     categoria del segno in signs_db.json; mai predetti dal modello) +
#     Naive Bayes con feature distribuzionali (n-grammi in parola, alg. 9)
#     allenato SOLO sulle 6.226 righe ambigue (sillabogramma/logogramma,
#     2 classi), alpha=0,1 (argmax accuratezza BILANCIATA su val, 5 seed:
#     86,73%; il criterio accuratezza avrebbe scelto 5,0 ma fa crollare
#     il richiamo logogramma a 36,1%), temperatura 4,7 (mediana su val).
#     Pesi esportati in ml/sign_type_nb.json (script
#     ml/export_sign_type_nb.py, allenato su tutte le righe ambigue).
#     Stime HELD-OUT (5 seed, split per tavoletta sito x contesto):
#     GLOBALE (filtro+NB) 95,00% ± 0,52 — include il filtro (40,5% delle
#     righe a 100% per costruzione) e NON e' l'accuratezza del modello;
#     SOLO-AMBIGUE 91,53% ± 0,93, bilanciata 87,60% ± 3,37;
#     sillabogramma 91,84%, logogramma (richiamo) 83,36% (da 56,71% v3).
#     Calibrazione: ECE 0,0766 -> 0,0416, Brier 0,1603 -> 0,1269
#     (temperatura); Platt NON integrato (ECE 0,0235 ma il suo argmax
#     taglia il richiamo logogramma a ~51%). La glossa (livello B) resta
#     NO-GO, NON VALUTABILE, non integrata. Le predizioni sono
#     etichettate come predizione ML, mai come verita': il tipo di un
#     segno noto resta dato dalla mappa deterministica segno -> tipo.
# 14. Rilevatore deterministico D6' dei logogrammi (v4, senza lacune):
#     unita' con ESATTAMENTE 1 segno, in PAGINA_MERCE/TOTALE, seguita
#     da una quantita'. In-sample: 434 candidati, TP 124, FP 310,
#     FN 98 (P 28,6%, R 55,9%, F1 37,8%; v3 con lacune: 513, P 24,2%,
#     F1 33,7%). Held-out: P 26,8% ± 6,7, R 54,7% ± 7,8, F1 35,8% ± 7,4.
#     E' un CANDIDATO, mai un'identificazione certa: ~3 falsi allarmi
#     su 4. Combinazioni D6'+D7 e D6'+ML (p alta) NO-GO (F1 26,6% e
#     36,1% contro 35,8% di D6': nessun guadagno, richiamo in calo);
#     D7 resta solo flag ad alta precisione (P held-out 55,6%±3,8,
#     R 17,1%). CHIARIMENTO 2026-12-10 (ml/FALSE_POSITIVES_CLARIFICATION.md,
#     su indicazione di Vincenzo): D6' e' una DIAGNOSTICA SPERIMENTALE,
#     NON una funzionalita' del sito — un prototipo con precisione
#     26,8% non va presentato come rilevazione, identificazione o
#     algoritmo di riconoscimento. RIMOSSO da UI e API il 2026-12-10
#     (ex endpoint GET /api/advanced/logogram-candidates, ex algoritmo
#     14). La funzione resta qui solo per la ricerca e la riproducibilita'
#     dei numeri (verificati in check_all.py §1c); non reintegrarla in
#     UI/API senza una precisione held-out che superi il cancello
#     (vedi ml/FALSE_POSITIVES_CLARIFICATION.md §5). Non integrati
#     (NO-GO / non valutabili): aumento dati dal confronto incrociato
#     (Δ +0,42 ± 1,11), livello B glossa, prior di contesto/merce,
#     Transformer, focal loss, combinazioni D6+ML.


SIGN_TYPE_MODEL_PATH = Path(__file__).resolve().parent.parent / "ml" / "sign_type_nb.json"


SIGN_TYPE_CLASSES = ["frazione", "lacuna", "logogramma", "numero", "sillabogramma"]


_SIGN_TYPE_MODEL: Optional[dict] = None


MODEL_SHA256 = "e1523d4aaba6d5c51a961f69ba66fc41fdab33abaecdade553825e04b39a3bc7"
FEATURES_V4 = frozenset("""
    prev_utype next_utype prev_content next_content line_b in_header unit_len_b
    pos_in_unit_b is_first is_last site qty_next_b has_kuro kuro_total_b
    n_logo_other_b n_units_b face context lunga n_words_b cooc_line_n_b
    cooc_line_top cooc_tab_top cooc_tab_n_b ng_prev ng_next ng_pair dist_pos_tab_b
    dist_line_rel_b dist_site_logo_rate_b
""".split())


def validate_model(model):
    """Check the exported categorical NB tables before inference."""
    try:
        classes = ["logogramma", "sillabogramma"]
        meta = model["meta"]
        sizes = model["nclass"]
        priors = model["prior"]
        if (model["classes"] != classes or meta["classi_modello"] != classes
                or set(sizes) != set(classes) or set(priors) != set(classes)
                or any(type(n) is not int or n <= 0 for n in sizes.values())
                or sum(sizes.values()) != meta["n_righe_allenamento"]):
            raise ValueError("invalid training class counts")
        for value in (model["alpha"], model["temperature"], *priors.values()):
            if type(value) not in (float, int) or not math.isfinite(value) or value <= 0:
                raise ValueError("invalid prior, smoothing or temperature")
        if (not math.isclose(sum(priors.values()), 1) or model["alpha"] != meta["alpha"]
                or model["temperature"] != meta["temperatura"] or not meta["corpus"]
                or not meta["fonte"] or not meta["temperatura_scelta"]
                or not meta["accuratezza_held_out"] or not meta["avvertenze"]):
            raise ValueError("invalid v4 metadata")
        if set(model["feat_vals"]) != FEATURES_V4:
            raise ValueError("incompatible feature schema")
        keys = set()
        for feature, values in model["feat_vals"].items():
            if not isinstance(values, list) or not values or len(set(values)) != len(values):
                raise ValueError("invalid feature vocabulary")
            totals = Counter()
            for value in values:
                key = feature + chr(31) + value
                keys.add(key)
                row = model["counts"][key]
                if not isinstance(row, dict) or set(row) - set(classes) or any(
                        type(n) is not int or n < 0 for n in row.values()):
                    raise ValueError("invalid conditional counts")
                totals.update(row)
            if totals != sizes:
                raise ValueError("inconsistent feature totals: " + feature)
        if keys != set(model["counts"]):
            raise ValueError("unexpected feature counts")
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError("invalid sign_type_nb v4 schema") from exc


@lru_cache(maxsize=1)
def _verified_model(raw):
    if hashlib.sha256(raw).hexdigest() != MODEL_SHA256:
        raise ValueError("sign_type_nb.json: digest mismatch; restore bundled v4 artifact")
    model = json.loads(raw)
    validate_model(model)
    return model


def _model():
    return _verified_model(SIGN_TYPE_MODEL_PATH.read_bytes())


def load_sign_type_model() -> dict:
    return deepcopy(_model())


def model_provenance():
    meta = _model()["meta"]
    return {"schema": "feat_dist/v4", "sha256": MODEL_SHA256,
            "features": sorted(FEATURES_V4), "training": meta["corpus"],
            "training_sha256": None, "rows": meta["n_righe_allenamento"],
            "source": meta["fonte"], "temperature": meta["temperatura"],
            "calibration": meta["temperatura_scelta"]}


def _bucket_n_ml(n: int, edges: Tuple[int, ...]) -> str:
    for e in edges:
        if n <= e:
            return f"n<={e}"
    return f"n>{edges[-1]}"


_parse_qty_ml = decode_quantity  # compatibility alias


def _bucket_qty_ml(v: Optional[Fraction]) -> str:
    if v is None:
        return "qty_none"
    if v == 0:
        return "qty_zero_unvalued"
    if v < 1:
        return "qty_frac_only"
    if v <= 5:
        return "qty_1_5"
    if v <= 20:
        return "qty_6_20"
    if v <= 100:
        return "qty_21_100"
    return "qty_gt100"


def _quartile_bucket_ml(frac: float) -> str:
    if frac <= 0.25:
        return "q1"
    if frac <= 0.5:
        return "q2"
    if frac <= 0.75:
        return "q3"
    return "q4"


def _site_rate_bucket_ml(rate: Optional[float]) -> str:
    if rate is None:
        return "site_rate_unknown"
    if rate <= 0.01:
        return "rate<=0.01"
    if rate <= 0.03:
        return "rate<=0.03"
    if rate <= 0.05:
        return "rate<=0.05"
    if rate <= 0.10:
        return "rate<=0.10"
    return "rate>0.10"


def _normalize_site(site) -> str:
    """Sito normalizzato a stringa non vuota, mai None/vuoto (bugfix 2026-12-11,
    punto 4): in _ml_stats i siti del corpus reale sono tutti valorizzati
    (0 None/vuoto su 1.712), ma le funzioni ML devono reggere anche un sito
    assente senza crash. Default "HT" solo nella modalita' libera, dove e'
    gia' il default documentato del parametro; nel corpus il default e'
    "sconosciuto", dichiarato esplicitamente e mai confuso con un sito reale."""
    if isinstance(site, str) and site.strip():
        return site.strip().upper()
    return "sconosciuto"


def _tablet_context_ml(tid: str, site: str, units: List[dict]) -> str:
    """Classe di contesto strutturale (ml/context_recognition.py context_of):
    OGGETTO_Z / ROUNDEL_W / PAGINA_TOTALE / PAGINA_MERCE / PAGINA_PAROLA / ALTRO.
    Criteri solo strutturali (ID, unita' presenti): 'commerciale' e 'religioso'
    NON sono definibili dai dati e non sono usati.
    Bugfix 2026-12-11 (punto 4): site None/vuoto non fa piu' crashare
    tid[len(site):] (TypeError su None) e non produce un resto sbagliato:
    se il sito e' assente o non e' un prefisso dell'id, il resto e' l'id
    intero e la classe e' ricavata solo da forma/unita' (documentato)."""
    site_norm = site if isinstance(site, str) and site.strip() else ""
    rest = tid[len(site_norm):] if site_norm and tid.startswith(site_norm) else tid
    m = re.match(r"^([A-Za-z]+)", rest)
    shape = m.group(1) if m else "PAGE"
    if shape.startswith("Z"):
        return "OGGETTO_Z"
    if shape.startswith("W"):
        return "ROUNDEL_W"
    if any(u["utype"] == "parola" and u["translit"] in ("ku-ro", "po-to-ku-ro") for u in units):
        return "PAGINA_TOTALE"
    if any(u["utype"] == "logogramma" for u in units):
        return "PAGINA_MERCE"
    if any(u["utype"] == "parola" for u in units):
        return "PAGINA_PAROLA"
    return "ALTRO"


def _ml_stats(db: Database, include_synthetic: bool) -> dict:
    """Statistiche di corpus per le feature ML (cache sull'istanza del DB,
    chiave (include_synthetic, db.revision) come _load). Senza
    include_synthetic solo il corpus reale (provenienza corpus_lineara_xyz),
    come nell'allenamento ML; con include_synthetic tutte le tavolette.
    2026-12-11 punto 1: NON riesegue piu' le query SQL su tablets/units:
    deriva tabs/units da _load(db, include_synthetic=True) e filtra in Python
    su provenance. Una sola batteria di query per istanza, una sola cache
    (Database._cache, nomi "_load" e "_ml_stats")."""
    cache = _db_cache(db, "_ml_stats")
    key = (include_synthetic, getattr(db, "revision", 0))
    hit = cache.get(key)
    if hit is not None:
        return hit
    tabs_all, units_all, _toks = _load(db, True)
    # COPIE dei dict tavoletta: _ml_stats normalizza tabs[tid]["site"] in
    # place e non deve mai mutare la cache condivisa di _load.
    if include_synthetic:
        tabs = {tid: dict(t) for tid, t in tabs_all.items()}
        units = units_all
    else:
        tabs = {tid: dict(t) for tid, t in tabs_all.items() if t.get("provenance") == PROV_CORPUS}
        units = {tid: us for tid, us in units_all.items() if tid in tabs}
    freq: Counter = Counter()
    site_units: Counter = Counter()
    site_logos: Counter = Counter()
    for tid, us in units.items():
        site = _normalize_site(tabs[tid].get("site"))
        tabs[tid]["site"] = site
        for u in us:
            site_units[site] += 1
            if u["utype"] == "logogramma":
                site_logos[site] += 1
            if u["utype"] in ("divisore", "lacuna"):
                continue
            for s in _clean_sids(u.get("sign_ids")):
                freq[s] += 1
    site_rate = {s: (site_logos[s] / site_units[s] if site_units[s] else None)
                 for s in site_units}
    ctx = {tid: _tablet_context_ml(tid, tabs[tid]["site"], us) for tid, us in units.items()}
    for tid in tabs:
        ctx.setdefault(tid, "ALTRO")
    lunga = {tid: sum(1 for u in us if u["utype"] == "parola") >= 5
             for tid, us in units.items()}
    kuro: Dict[str, Optional[Fraction]] = {}
    kuro_raw = {}
    for tid, us in units.items():
        for i, u in enumerate(us):
            if u["utype"] == "parola" and u["translit"] == "ku-ro":
                tot = None
                for v in us[i + 1:]:
                    if v["utype"] == "quantita":
                        kuro_raw[tid] = v["translit"]
                        tot, _ = _parse_qty_ml(v["translit"])
                        break
                    if v["utype"] != "divisore":
                        break
                kuro[tid] = tot
                break
    line_signs: Dict[Tuple[str, int], Set[str]] = {}
    tab_signs: Dict[str, Counter] = {}
    tab_max_line: Dict[str, int] = {}
    for tid, us in units.items():
        by_line: Dict[int, Set[str]] = defaultdict(set)
        cnt: Counter = Counter()
        for u in us:
            if u["utype"] in ("divisore", "lacuna"):
                continue
            for s in _clean_sids(u.get("sign_ids")):
                by_line[u["line"]].add(s)
                cnt[s] += 1
        for line, sset in by_line.items():
            line_signs[(tid, line)] = sset
        tab_signs[tid] = cnt
        tab_max_line[tid] = max([u["line"] for u in us], default=1)
    out = {"tabs": tabs, "units": units, "freq": freq, "site_rate": site_rate,
           "ctx": ctx, "lunga": lunga, "kuro": kuro, "kuro_raw": kuro_raw, "line_signs": line_signs,
           "tab_signs": tab_signs, "tab_max_line": tab_max_line}
    cache.clear()
    cache[key] = out
    return out


_TYPEMAP_ML = {"syllabogram": "sillabogramma", "logogram": "logogramma",
               "fraction": "frazione", "integer": "numero"}


def _unit_tokens_types(u: dict, cat_by_id: Dict[str, str]) -> Tuple[List[Optional[str]], List[str]]:
    """(token, tipi) di un'unita', come ml/context_recognition.py riga C.
    Lacuna -> [None]/['lacuna']; quantita' -> tipo per segno da signs_db.json
    (segno ignoto -> 'sillabogramma', mai un crash); logogramma -> un tipo
    'logogramma' PER SEGNO (bugfix 2026-12-11, punto 1: prima restituiva
    ['logogramma'] singolo anche per unita' con piu' segni, cosi' types[j]
    con j>=1 cadeva nel fallback 'sillabogramma' in _sign_type_features e
    in IndexError in predict_sign_type; il tipo e' una proprieta' DELL'UNITA'
    e vale per tutti i suoi segni, non solo per il primo); resto ->
    ['sillabogramma'] * n. Allineamento con l'allenamento: in
    ml/context_recognition.py zip(toks, types) tronca alla lista piu' corta
    e nel corpus reale tutte le 222 unita' logogramma hanno esattamente 1
    segno, quindi nessuna riga di allenamento cambia: il modello NB
    esportato e i suoi numeri pubblicati sono invariati."""
    ut = u["utype"]
    sids = _clean_sids(u.get("sign_ids"))
    if ut == "lacuna":
        return [None], ["lacuna"]
    if ut == "quantita":
        return sids, [_TYPEMAP_ML.get(cat_by_id.get(s, "syllabogram"), "sillabogramma") for s in sids]
    if ut == "logogramma":
        return sids, ["logogramma"] * len(sids)
    return sids, ["sillabogramma"] * len(sids)


def _top_by_freq_ml(signs: Set[str], freq: Counter) -> str:
    best, best_f = "none", -1
    for s in sorted(signs):
        f = freq.get(s, 0)
        if f > best_f:
            best_f, best = f, s
    return best if signs else "none"


def _sign_type_features(stats: dict, tid: str, i: int, u: dict, j: int,
                        toks: List[Optional[str]], cat_by_id: Dict[str, str]) -> dict:
    """Feature feat_dist di una riga-segno, identiche a ml/distributional_features.py
    (feat_ctx + co-occorrenze alg. 8 + n-grammi in parola alg. 9 + sito/posizione
    alg. 10). Niente identita' del segno target: ng_prev/ng_next sono i vicini
    NELLA STESSA PAROLA, non il segno stesso."""
    tabs, units = stats["tabs"], stats["units"]
    us = units[tid]
    site = tabs[tid]["site"]
    n_units = len(us)
    n_logo_tab = sum(1 for x in us if x["utype"] == "logogramma")
    has_kuro = tid in stats["kuro"]
    kuro_b = _bucket_qty_ml(stats["kuro"][tid]) if has_kuro else "kuro_absent"
    ctx = stats["ctx"][tid]
    n_words_tab = sum(1 for x in us if x["utype"] == "parola")
    prev_u = us[i - 1] if i > 0 else None
    next_u = us[i + 1] if i + 1 < len(us) else None
    sids = _clean_sids(u.get("sign_ids"))
    # Bugfix 2026-12-11 (punto 1): UNA sola chiamata a _unit_tokens_types
    # (prima era chiamata due volte per la stessa unita') e riuso di `toks`
    # (gia' calcolato dal chiamante predict_sign_type). typ e' il tipo del
    # segno j-esimo; con la correzione per-token di _unit_tokens_types
    # len(types) == len(toks) per ogni utype, quindi il fallback non scatta
    # piu' per i logogrammi multi-segno; resta solo come difesa per unita'
    # malformate (types vuoto).
    _toks, types = _unit_tokens_types(u, cat_by_id)
    typ = types[j] if j < len(types) else (types[-1] if types else "sillabogramma")
    qnext = None
    if next_u and next_u["utype"] == "quantita":
        qnext, _ = _parse_qty_ml(next_u["translit"])
    feat = {"prev_utype": prev_u["utype"] if prev_u else "tablet_start",
            "next_utype": next_u["utype"] if next_u else "tablet_end",
            "prev_content": u.get("prev_content") or "inizio",
            "next_content": u.get("next_content") or "fine",
            "line_b": _bucket_n_ml(u["line"], (1, 2, 3, 4)),
            "in_header": str(u["in_header"]),
            "unit_len_b": _bucket_n_ml(len(sids) if sids else 0, (1, 2, 3, 5)),
            "pos_in_unit_b": _bucket_n_ml(j, (0, 1, 2)),
            "is_first": str(i == 0), "is_last": str(i == len(us) - 1),
            "site": site,
            "qty_next_b": _bucket_qty_ml(qnext) if next_u and next_u["utype"] == "quantita" else "qty_next_none",
            "has_kuro": str(has_kuro), "kuro_total_b": kuro_b,
            "n_logo_other_b": _bucket_n_ml(n_logo_tab - (1 if typ == "logogramma" else 0), (0, 1, 2, 3)),
            "n_units_b": _bucket_n_ml(n_units, (3, 5, 10, 20)),
            "face": "A" if tid.endswith("A") else ("B" if tid.endswith("B") else "other"),
            "context": ctx, "lunga": str(stats["lunga"].get(tid, False)),
            "n_words_b": _bucket_n_ml(n_words_tab, (0, 1, 2, 5))}
    # distribuzionali (alg. 8/9/10)
    freq = stats["freq"]
    line_signs = stats["line_signs"].get((tid, u["line"]), set()) - set(toks)
    tab_signs = set(stats["tab_signs"][tid]) - set(toks)
    if len(toks) <= 1:
        ng_prev, ng_next = "single", "single"
    else:
        ng_prev = toks[j - 1] if j > 0 else "unit_start"
        ng_next = toks[j + 1] if j + 1 < len(toks) else "unit_end"
    feat.update({
        "cooc_line_n_b": _bucket_n_ml(len(line_signs), (0, 1, 2, 3, 5)),
        "cooc_line_top": _top_by_freq_ml(line_signs, freq),
        "cooc_tab_top": _top_by_freq_ml(tab_signs, freq),
        "cooc_tab_n_b": _bucket_n_ml(len(tab_signs), (3, 5, 10, 20)),
        "ng_prev": ng_prev if ng_prev is not None else "single",
        "ng_next": ng_next if ng_next is not None else "single",
        "ng_pair": f"{ng_prev}|{ng_next}",
        "dist_pos_tab_b": _quartile_bucket_ml((i + 1) / max(1, n_units)),
        "dist_line_rel_b": _quartile_bucket_ml(u["line"] / max(1, stats["tab_max_line"][tid])),
        "dist_site_logo_rate_b": _site_rate_bucket_ml(stats["site_rate"].get(site)),
    })
    return feat


def _nb_predict_proba(model: dict, feat: dict) -> List[Tuple[str, float]]:
    """Stessa formula di ml/context_recognition.py NB._logp/predict_proba:
    log-prior + somma su feature di log((conteggio + alpha) / (n_classe +
    alpha * V)), V = n. valori distinti della feature nel train (1 se la
    feature e' ignota). v4: le log-prob sono divise per la temperatura
    (model['temperature'], mediana su val) prima della softmax: la
    temperatura preserva l'argmax in 2 classi e ricalibra solo le
    probabilita' (ECE 0,0766 -> 0,0416). Ritorna [(tipo, probabilita')]
    ordinate desc."""
    alpha = model["alpha"]
    temp = model.get("temperature", 1.0)
    counts = model["counts"]
    feat_vals = model["feat_vals"]
    lps: Dict[str, float] = {}
    for c in model["classes"]:
        lp = math.log(model["prior"][c])
        nc = model["nclass"][c]
        for f, v in feat.items():
            vv = len(feat_vals.get(f, [v]))
            cnt = counts.get(f"{f}\x1f{v}", {}).get(c, 0)
            lp += math.log((cnt + alpha) / (nc + alpha * vv))
        lps[c] = lp / temp
    m = max(lps.values())
    ex = {c: math.exp(v - m) for c, v in lps.items()}
    s = sum(ex.values())
    return sorted(((p / s, c) for c, p in ex.items()), reverse=True)


def _sign_type_result(model: dict, feat: dict, sign_id: Optional[str],
                      actual_type: Optional[str], *,
                      origine: str = "modello_ml (solo unita' con segni)",
                      proba_override: Optional[Dict[str, float]] = None,
                      **extra) -> dict:
    """Risultato di tipo-segno v4. probabilita_per_tipo copre sempre le
    5 classi (SIGN_TYPE_CLASSES): le classi fuori dal modello (2 classi
    ambigue) valgono 0,0; per le risposte deterministiche la classe nota
    vale 1,0 e le altre 0,0. 'origine_predizione' dice sempre se il tipo
    e' noto per costruzione (deterministica) o predetto dal ML."""
    if proba_override is not None:
        proba = sorted(((p, c) for c, p in proba_override.items()), reverse=True)
    else:
        proba = _nb_predict_proba(model, feat)
    full = {c: 0.0 for c in SIGN_TYPE_CLASSES}
    for p, c in proba:
        full[c] = round(p, 4)
    meta = deepcopy(model["meta"])
    return {"predizione_ml": {"tipo": proba[0][1], "probabilita": round(proba[0][0], 4),
                              "probabilita_per_tipo": [{"tipo": c, "probabilita": full[c]}
                                                       for c, _ in sorted(full.items(), key=lambda kv: -kv[1])]},
            "origine_predizione": origine,
            "sign_id": sign_id, "tipo_attuale_corpus": actual_type,
            "nota_tipo_attuale": ("tipo noto dal corpus (verita' nota, non predetta); "
                                  "serve a verificare la predizione, non e' un input del modello"
                                  if actual_type is not None else
                                  "tipo non noto: modalita' libera, nessun confronto possibile"),
            "modello": {"nome": "Naive Bayes v4, livello A, solo righe ambigue, feature feat_dist (alg. 8/9/10)",
                        "alpha": model["alpha"],
                        "temperatura": model.get("temperature"),
                        "n_righe_allenamento": meta["n_righe_allenamento"],
                        "accuratezza_held_out_5_seed": meta["accuratezza_held_out"],
                        "fonte": meta["fonte"]},
            "avvertenze": meta["avvertenze"],
            "feature_usate": feat, **extra}


def predict_sign_type(db: Database, tablet_id: str, unit_seq: int, sign_index: int = 0,
                      *, include_synthetic: bool = False) -> dict:
    """13. Tipo di un segno di una tavoletta del corpus (v4).
    FILTRO DETERMINISTICO prima del ML: un'unita' lacuna (0 segni) e'
    "lacuna" per costruzione; un'unita' quantita' e' "frazione"/"numero"
    dalla categoria del segno in signs_db.json (la stessa definizione
    usata per costruire le etichette ML): in entrambi i casi il tipo e'
    noto, il modello NON viene consultato e la risposta lo dichiara in
    'origine_predizione'. Solo le unita' con segni (parola,
    segno singolo/isolato, sigla, logogramma, divisore) passano dal
    modello NB a 2 classi (sillabogramma vs logogramma), che non vede
    mai il sign_id target: usa solo contesto, vicini in parola, sito,
    quantita' adiacente. unit_seq = seq dell'unita' nella tavoletta;
    sign_index = posizione del segno dentro l'unita' (0 per le unita'
    di 1 segno)."""
    stats = _ml_stats(db, include_synthetic)
    tid = normalize_key(tablet_id)
    if tid not in stats["tabs"]:
        raise KeyError(f"tavoletta assente: {tablet_id}")
    us = stats["units"].get(tid, [])
    idx = next((k for k, u in enumerate(us) if u["seq"] == int(unit_seq)), None)
    if idx is None:
        raise KeyError(f"unita' seq={unit_seq} assente nella tavoletta {tablet_id}")
    u = us[idx]
    cat_by_id = {e["sign_id"]: e["category"]
                 for sec in ("linear_a_signs", "aegean")
                 for e in SignDB.default().raw[sec].values()}
    toks, types = _unit_tokens_types(u, cat_by_id)
    if not (0 <= int(sign_index) < len(toks)):
        raise ValueError(f"sign_index={sign_index} fuori intervallo per questa unita' "
                         f"({len(toks)} segni)")
    j = int(sign_index)
    model = _model()
    if u["utype"] == "lacuna":
        # 0 segni: il tipo e' noto per assenza, non va predetto (v3
        # prediceva logogramma p=0,999 su HT13 seq 7: errore corretto qui).
        return _sign_type_result(model, {}, None, "lacuna",
                                 origine="deterministica: unita' lacuna (0 segni), "
                                         "tipo noto per costruzione, modello non consultato",
                                 proba_override={"lacuna": 1.0},
                                 tablet_id=tid, unit_seq=int(unit_seq), sign_index=j,
                                 contesto=stats["ctx"][tid], sito=stats["tabs"][tid]["site"],
                                 translit=u.get("translit"), utype=u["utype"])
    if u["utype"] == "quantita":
        # tipo dalla categoria del segno (frazione/numero): noto per
        # costruzione, stessa definizione delle etichette ML.
        known = types[j]
        return _sign_type_result(model, {}, toks[j], known,
                                 origine="deterministica: unita' quantita', tipo "
                                         "dalla categoria del segno, modello non consultato",
                                 proba_override={known: 1.0},
                                 quantity_evidence=quantity_evidence(u.get("translit")),
                                 tablet_id=tid, unit_seq=int(unit_seq), sign_index=j,
                                 contesto=stats["ctx"][tid], sito=stats["tabs"][tid]["site"],
                                 translit=u.get("translit"), utype=u["utype"])
    feat = _sign_type_features(stats, tid, idx, u, j, toks, cat_by_id)
    nxt = us[idx + 1] if idx + 1 < len(us) else None
    raw = nxt["translit"] if nxt and nxt["utype"] == "quantita" else None
    return _sign_type_result(model, feat, toks[j], types[j],
                             qty_next_evidence=quantity_evidence(raw),
                             kuro_evidence=quantity_evidence(stats["kuro_raw"].get(tid)),
                             tablet_id=tid, unit_seq=int(unit_seq), sign_index=j,
                             contesto=stats["ctx"][tid], sito=stats["tabs"][tid]["site"],
                             translit=u.get("translit"), utype=u["utype"])


def predict_sign_type_free(db: Database, *, word: str, position: int = 0, site: str = "HT",
                           context: str = "PAGINA_PAROLA", prev_utype: str = "tablet_start",
                           next_utype: str = "tablet_end", qty_next: Optional[str] = None,
                           line: int = 1, include_synthetic: bool = False) -> dict:
    """13 (modalita' libera). Come predict_sign_type ma su una parola fornita
    dall'utente (sign_id separati da spazi), senza tavoletta nel corpus.
    Le feature di tavoletta (n. unita', altri logogrammi, totale ku-ro) sono
    assenti e valgono i default dichiarati nelle feature restituite; il tipo
    attuale non e' noto e non viene confrontato. Contesto ammesso solo tra
    le 6 classi strutturali; 'commerciale'/'religioso' non sono ammessi."""
    if context not in ("OGGETTO_Z", "ROUNDEL_W", "PAGINA_TOTALE", "PAGINA_MERCE",
                       "PAGINA_PAROLA", "ALTRO"):
        raise ValueError(f"contesto non ammesso: {context} (solo le 6 classi strutturali)")
    # Bugfix 2026-12-11 (punto 4): site None/vuoto faceva crashare site.upper()
    # (AttributeError). Normalizzato al default documentato "HT" della
    # modalita' libera; un sito non stringa e' rifiutato con ValueError.
    if site is None or (isinstance(site, str) and not site.strip()):
        site = "HT"
    if not isinstance(site, str):
        raise ValueError(f"site deve essere una stringa, non {type(site).__name__}")
    site = site.strip().upper()
    sids = word.split() if isinstance(word, str) else []
    registry = SignDB.default().by_id
    for sid in sids:
        if sid not in registry:
            raise ValueError(f"sign_id sconosciuto: {sid}; separare gli ID con spazi")
    if not sids:
        raise ValueError("word vuota o non valida: servono sign_id separati da spazi")
    if not (0 <= int(position) < len(sids)):
        raise ValueError(f"position={position} fuori intervallo per {len(sids)} segni")
    j = int(position)
    stats = _ml_stats(db, include_synthetic)
    freq = stats["freq"]
    qnext, _ = _parse_qty_ml(qty_next) if qty_next else (None, False)
    if len(sids) <= 1:
        ng_prev, ng_next = "single", "single"
    else:
        ng_prev = sids[j - 1] if j > 0 else "unit_start"
        ng_next = sids[j + 1] if j + 1 < len(sids) else "unit_end"
    line_signs = set(sids) - {sids[j]}
    feat = {"prev_utype": prev_utype, "next_utype": next_utype,
            "prev_content": "inizio", "next_content": "fine",
            "line_b": _bucket_n_ml(int(line), (1, 2, 3, 4)), "in_header": "0",
            "unit_len_b": _bucket_n_ml(len(sids), (1, 2, 3, 5)),
            "pos_in_unit_b": _bucket_n_ml(j, (0, 1, 2)),
            "is_first": "True", "is_last": "True", "site": site.upper(),
            "qty_next_b": _bucket_qty_ml(qnext) if next_utype == "quantita" else "qty_next_none",
            "has_kuro": "False", "kuro_total_b": "kuro_absent",
            "n_logo_other_b": "n<=0", "n_units_b": "n<=3", "face": "other",
            "context": context, "lunga": "False", "n_words_b": "n<=1",
            "cooc_line_n_b": _bucket_n_ml(len(line_signs), (0, 1, 2, 3, 5)),
            "cooc_line_top": _top_by_freq_ml(line_signs, freq),
            "cooc_tab_top": _top_by_freq_ml(line_signs, freq),
            "cooc_tab_n_b": _bucket_n_ml(len(line_signs), (3, 5, 10, 20)),
            "ng_prev": ng_prev, "ng_next": ng_next, "ng_pair": f"{ng_prev}|{ng_next}",
            "dist_pos_tab_b": "q4", "dist_line_rel_b": "q4",
            "dist_site_logo_rate_b": _site_rate_bucket_ml(stats["site_rate"].get(site.upper()))}
    model = _model()
    return _sign_type_result(model, feat, sids[j], None,
                             qty_next_evidence=quantity_evidence(qty_next),
                             modalita="libera", parola=sids, position=j, sito=site.upper(),
                             contesto=context)


def detect_logogram_candidates(db: Database, *, include_synthetic: bool = False,
                               top: int = 200, tablet_id: Optional[str] = None) -> AlgorithmResult:
    """14. Rilevatore deterministico D6' dei logogrammi (v4, senza lacune).
    DIAGNOSTICA SPERIMENTALE — NON una funzionalita' del sito: rimossa da
    UI e API il 2026-12-10 (ml/FALSE_POSITIVES_CLARIFICATION.md) per
    precisione held-out 26,8% ± 6,7 (~3 falsi allarmi su 4). La funzione
    resta solo per la ricerca e la riproducibilita' dei numeri.
    Regola: unita' con ESATTAMENTE 1 segno (v3 usava <=1 e includeva le
    lacune, 0 segni: 79 dei 389 falsi positivi erano lacune, che non
    possono essere logogrammi), in tavoletta PAGINA_MERCE o
    PAGINA_TOTALE, seguita da una quantita'. Mai l'identita' del segno.
    Flag alta confidenza D7: in piu' l'unita' precedente e' una parola
    (precisione held-out 55,6% ± 3,8, richiamo 17,1% ± 4,2).
    Ogni candidato porta il tipo attuale del corpus (verita' nota, non
    predetta) per verificarlo. Precisione/richiamo in-sample sul corpus
    caricato: P 28,6% (124/434), R 55,9% (124/222), F1 37,8%; controllo
    held-out (5 seed, senza riselezione): P 26,8% ± 6,7, R 54,7% ± 7,8,
    F1 35,8% ± 7,4 — vantaggio sul NB dentro il rumore, con residuo di
    ottimismo (regola scelta sull'intero corpus). ~3 falsi allarmi su 4:
    il risultato e' un CANDIDATO, mai un'identificazione certa. Richiamo 0
    fuori da PAGINA_MERCE/TOTALE per costruzione. Combinazioni con D7 e
    con il ML (p alta) NO-GO: non migliorano F1 (vedi
    ml/SIGN_TYPE_V4_REPORT.md)."""
    stats = _ml_stats(db, include_synthetic)
    tids = [normalize_key(tablet_id)] if tablet_id else sorted(stats["tabs"])
    out: List[dict] = []
    n_pos = 0
    for tid in tids:
        tid_n = tid
        if tid_n not in stats["tabs"]:
            raise KeyError(f"tavoletta assente: {tablet_id}")
        us = stats["units"].get(tid_n, [])
        for i, u in enumerate(us):
            if u["utype"] == "logogramma":
                n_pos += 1
            if u["utype"] in ("divisore", "non_classificato", "lacuna"):
                continue  # v4: le lacune (0 segni) non sono candidati;
                # come le righe ML (rowsA): divisori e non classificati non sono candidati
            sids = _clean_sids(u.get("sign_ids"))
            if len(sids) != 1:
                continue
            if stats["ctx"][tid_n] not in ("PAGINA_MERCE", "PAGINA_TOTALE"):
                continue
            next_u = us[i + 1] if i + 1 < len(us) else None
            if not (next_u and next_u["utype"] == "quantita"):
                continue
            prev_u = us[i - 1] if i > 0 else None
            out.append({"tablet_id": tid_n, "sito": stats["tabs"][tid_n]["site"],
                        "contesto": stats["ctx"][tid_n], "unit_seq": u["seq"], "riga": u["line"],
                        "sign_id": sids[0] if sids else None,
                        "quantita_seguente": next_u["translit"],
                        "alta_confidenza_D7": bool(prev_u and prev_u["utype"] == "parola"),
                        "tipo_attuale_corpus": u["utype"],
                        "glossa_attuale_corpus": u["translit"] if u["utype"] == "logogramma" else None,
                        "nota_tipo_attuale": "tipo/glossa noti dal corpus (verita' nota, non predetta)",
                        **ev({"regola": "D6' (v4, senza lacune): unita' con esattamente 1 segno "
                                        "AND contesto PAGINA_MERCE/TOTALE "
                                        "AND unita' seguente = quantita'",
                               "unita": f"{tid_n} seq {u['seq']}"}, 1,
                             "candidato logogramma (regola D6'): ~3 falsi allarmi su 4, "
                             "da verificare con la revisione esterna, mai un'identificazione certa")})
    # Conteggi sull'elenco COMPLETO (prima del taglio top): i numeri pubblicati
    # (TP 124, FP 310, FN 98) sono sul corpus intero, non sui primi `top`.
    tp = sum(1 for x in out if x["tipo_attuale_corpus"] == "logogramma")
    fp = len(out) - tp
    fn = n_pos - tp
    prec = tp / len(out) if out else 0.0
    rec = tp / n_pos if n_pos else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    n_candidati_totali = len(out)
    out = out[:top]
    return AlgorithmResult(
        "detect_logogram_candidates",
        {"include_synthetic": include_synthetic, "top": top, "tablet_id": tablet_id},
        ev({"regola": "D6' (v4, senza lacune): unita' con esattamente 1 segno AND contesto "
                      "PAGINA_MERCE/TOTALE AND unita' seguente = quantita'",
            "n_candidati": n_candidati_totali, "veri_positivi": tp, "falsi_positivi": fp,
            "falsi_negativi": fn, "logogrammi_totali": n_pos,
            "precisione_in_sample": round(prec, 4), "richiamo_in_sample": round(rec, 4),
            "f1_in_sample": round(f1, 4),
            "held_out_5_seed": {"precisione": "26,8% ± 6,7", "richiamo": "54,7% ± 7,8",
                                "f1": "35,8% ± 7,4"},
            "riferimento_NB_held_out": {"precisione": "22,1% ± 5,4", "richiamo": "53,0% ± 11,6",
                                        "f1": "30,9% ± 6,8"}},
           n_candidati_totali,
           "candidati logogramma (regola D6', v4 senza lacune): precisione in-sample "
           "28,6% — circa 3 falsi allarmi su 4 — e richiamo in-sample 55,9%; "
           "i numeri in-sample favoriscono la regola (scelta sullo stesso corpus); "
           "il controllo held-out (F1 35,8% ± 7,4) resta sopra il NB di "
           "+4,9 punti, dentro il rumore. Richiamo 0 fuori da PAGINA_MERCE/TOTALE."),
        out,
        ["Ogni candidato e' una proposta strutturale, non un'identificazione: "
         "verificare con la revisione esterna (GORILA) prima di usarlo come dato."])
