"""algorithms.network - Grafo prosopografico (Brandes), rete siti-merci."""
from __future__ import annotations

from collections import Counter
from collections import defaultdict
from collections import deque
from fractions import Fraction
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from corpus_tools import CorpusTools
from database import Database
from tokenizer import SignDB
try:
    import networkx as nx
except ImportError:  # ripiego in Python puro
    nx = None
from .common import AlgorithmResult, FRACTION_TABLE, _fs, ev
from dataclasses import dataclass
from knossos_contracts import QuantityObservation, decode_quantity, quantity_evidence
from .common import CorpusReadView, analysis_scope, read_view


# =============================================================================
# 3. GRAFO PROSOPOGRAFICO (networkx o ripiego Python puro)
# =============================================================================


def _brandes(adj: Dict[str, List[str]], normalized: bool = True) -> Dict[str, float]:
    """Betweenness centrality (grafo diretto, non pesato) - algoritmo di Brandes. Stessa normalizzazione di networkx."""
    cb = {v: 0.0 for v in adj}
    for s in adj:
        stack, preds = [], {v: [] for v in adj}
        sigma = dict.fromkeys(adj, 0)
        dist = dict.fromkeys(adj, -1)
        sigma[s], dist[s] = 1, 0
        q = deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in adj[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    q.append(w)
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    preds[w].append(v)
        delta = dict.fromkeys(adj, 0.0)
        while stack:
            w = stack.pop()
            for v in preds[w]:
                delta[v] += sigma[v] / sigma[w] * (1 + delta[w])
            if w != s:
                cb[w] += delta[w]
    n = len(adj)
    if normalized and n > 2:
        scale = 1.0 / ((n - 1) * (n - 2))
        cb = {v: x * scale for v, x in cb.items()}
    return cb


def _qval(sd: SignDB, sign_ids: str, table) -> Optional[Fraction]:
    if not sign_ids.strip():
        return None
    tot = Fraction(0)
    for sid in sign_ids.split():
        e = sd.by_id.get(sid)
        if not e:
            return None
        if e["category"] == "integer":
            tot += e["value"]
        elif e["category"] == "fraction":
            item = table.get(e.get("fraction_letter"))
            if item is None:
                return None
            tot += item[0]
        else:
            return None
    return tot


@dataclass(frozen=True)
class GraphProjection:
    nodes: dict[str, dict]
    edges: dict[tuple[str, str], dict]
    unvalued: int


def project_graph(view: CorpusReadView, ct: CorpusTools) -> GraphProjection:
    sd = ct.sd
    tabs, units = view.tablets, view.units
    op_ids = {" ".join(v["ids"]) for v in sd.operators.values()}
    nodes: Dict[str, dict] = {}
    edges: Dict[Tuple[str, str], dict] = {}

    memberships = defaultdict(set)

    def node(nid: str, typ: str, label: str, **flags):
        d = nodes.setdefault(nid, {"id": nid, "type": typ, "label": label, "occurrences": 0, "flags": {}})
        memberships[nid].add(tid)
        d["n_tavolette"] = len(memberships[nid])
        d["occurrences"] += 1
        d["flags"].update({k: True for k, v in flags.items() if v})

    def edge(a, b, unit, *, quantity=None, value=None, marker=None, commodity=None):
        e = edges.setdefault((a, b), {"source": a, "target": b, "freq": 0, "qty": None,
                                      "known_sum": None, "valued": 0, "observations": []})
        e["freq"] += 1
        observation = {"tablet_id": tid, "provenance": tab["provenance"], "seq": unit["seq"],
                       "line": unit["line"], "sign_ids": unit["sign_ids"], "site": site,
                       "marker_seq": marker, "commodity_seq": commodity}
        e["observations"].append(observation)
        if quantity is None:
            e["quantity_status"] = "not_applicable"
            return
        observation.update(quantity_seq=quantity["seq"], amount=_fs(value),
                           reading=quantity_evidence(quantity["translit"]))
        if value is not None:
            e["valued"] += 1
            e["known_sum"] = value if e["known_sum"] is None else e["known_sum"] + value
        complete = e["valued"] == e["freq"]
        e["qty"] = e["known_sum"] if complete else None
        if complete:
            e["quantity_status"] = "known" if e["qty"] else "zero"
        elif e["valued"] or observation["reading"]["status"] == "partial" or e.get("quantity_status") == "partial":
            e["quantity_status"] = "partial"
        else:
            e["quantity_status"] = "unvalued"

    unval_q = 0
    for tid, tab in tabs.items():
        us = [u for u in units.get(tid, []) if u["utype"] != "divisore"]
        site = tab["site"] or "?"
        L = f"luogo:{site}"
        node(L, "luogo", site)
        markers = [u for u in us if u["utype"] == "segno_isolato" and u["isolation"] == "strict" and u["in_header"]]
        mnodes = []
        for m in markers:
            mid = f"marcatore:{m['sign_ids']}"
            node(mid, "marcatore_isolato", m["translit"], contiene_A346=("A346" in m["sign_ids"].split()),
                 contiene_AB118=("AB118" in m["sign_ids"].split()))
            mnodes.append((mid, m["seq"]))
            edge(L, mid, m)
        cur: List[dict] = []
        for u in us:
            cur.append(u)
            if u["utype"] != "quantita":
                continue
            logo = next((x for x in cur if x["utype"] == "logogramma"), None)
            subj = []
            for x in cur:
                if x["utype"] == "logogramma":
                    break
                if x["utype"] == "parola" and x["complete"] and x["sign_ids"] not in op_ids:
                    subj.append(x)
            q = _qval(sd, u["sign_ids"], FRACTION_TABLE)
            if q is None:
                unval_q += 1
            for s in subj:
                sid = f"soggetto:{s['translit']}"
                node(sid, "soggetto", s["translit"], contiene_AB118=("AB118" in s["sign_ids"].split()))
                for src, marker in (mnodes or [(L, None)]):
                    edge(src, sid, s, marker=marker)
                if logo is not None:
                    gid = f"merce:{logo['sign_ids']}"
                    node(gid, "merce", ct.label(logo["sign_ids"].split()[0]))
                    edge(sid, gid, s, quantity=u, value=q, commodity=logo["seq"])
            cur = []

    return GraphProjection(nodes, edges, unval_q)


def build_administrative_network(db: Database, *, weight_mode: str = "frequenza", include_synthetic: bool = False,
                                 top: int = 10, hub_percentile: float = 90.0, force_pure: bool = False,
                                 include_graph: bool = True) -> AlgorithmResult:
    """Algoritmo 3. Archi: luogo -> [marcatore isolato] -> soggetto(destinatario) -> merce. Il marcatore e' il segno
    isolato tra divisori (strict) nell'intestazione. Betweenness NON pesata (i pesi non sono distanze)."""
    if weight_mode not in ("frequenza", "quantita"):
        raise ValueError("weight_mode in {frequenza, quantita}")
    view = read_view(db, analysis_scope(include_synthetic))
    graph = project_graph(view, CorpusTools(db))
    tabs = view.tablets
    nodes, edges, unval_q = graph.nodes, graph.edges, graph.unvalued
    # ---- grafo e metriche
    def uses_amount(e):
        return weight_mode == "quantita" and e["known_sum"] is not None and e["known_sum"] > 0

    def w(e):
        return float(e["known_sum"] if uses_amount(e) else e["freq"])

    adj = {n: [] for n in nodes}
    for (a, b) in edges:
        adj[a].append(b)
    use_nx = nx is not None and not force_pure
    if use_nx:
        G = nx.DiGraph()
        for n, d in nodes.items():
            G.add_node(n, type=d["type"])
        for (a, b), e in edges.items():
            G.add_edge(a, b, weight=w(e), freq=e["freq"], qty=e["qty"])
        btw = nx.betweenness_centrality(G, normalized=True)          # weight=None: archi non pesati
        indeg, outdeg = dict(G.in_degree()), dict(G.out_degree())
    else:
        btw = _brandes(adj, True)
        indeg = {n: 0 for n in nodes}
        outdeg = {n: len(adj[n]) for n in nodes}
        for (a, b) in edges:
            indeg[b] += 1
    in_w, out_w = defaultdict(float), defaultdict(float)
    for (a, b), e in edges.items():
        out_w[a] += w(e)
        in_w[b] += w(e)
    for n, d in nodes.items():
        d.update(in_degree=indeg[n], out_degree=outdeg[n], in_weight=round(in_w[n], 6), out_weight=round(out_w[n], 6),
                 betweenness=round(btw[n], 12))
    # ---- test degli hub per i nodi marcati
    by_type: Dict[str, List[float]] = defaultdict(list)
    for d in nodes.values():
        by_type[d["type"]].append(d["betweenness"])
    hubs = []
    for d in nodes.values():
        if not d["flags"].get("contiene_A346") and not d["flags"].get("contiene_AB118"):
            continue
        vals = by_type[d["type"]]
        less = sum(1 for v in vals if v < d["betweenness"])
        eq = sum(1 for v in vals if v == d["betweenness"])
        pct = 100.0 * (less + 0.5 * eq) / len(vals)
        hubs.append({"nodo": d["id"], "tipo": d["type"], "flags": sorted(d["flags"]), "betweenness": d["betweenness"],
                     "in_degree": d["in_degree"], "out_degree": d["out_degree"], "percentile_betweenness_nel_tipo": round(pct, 2),
                     "hub": pct >= hub_percentile and d["betweenness"] > 0,
                     **ev({"percentile": round(pct, 2), "soglia": hub_percentile, "nodi_stesso_tipo": len(vals)}, len(vals),
                          "ipotesi 'nodo ponte': percentile alto di betweenness tra i nodi dello stesso tipo; il grafo assume che il "
                          "marcatore isolato preceda i destinatari (R4), quindi un hub per costruzione e' possibile")})
    rank = lambda k, reverse=True: [dict(id=d["id"], tipo=d["type"], etichetta=d["label"], valore=d[k]) for d in
                                    sorted(nodes.values(), key=lambda d: (-d[k], d["id"]))[:top]]
    n_nodes, n_edges = len(nodes), len(edges)
    res = {"classifica": {"betweenness": rank("betweenness"), "in_degree": rank("in_degree"), "out_degree": rank("out_degree")},
           "test_hub": hubs}
    if include_graph:
        res["grafo"] = {"nodes": [{**d, "flags": sorted(d["flags"])} for d in nodes.values()],
                        "edges": [{**e, "weight": w(e), "qty": _fs(e["qty"]),
                                   "known_sum": _fs(e["known_sum"]),
                                   "weight_basis": "known_sum" if uses_amount(e) else "frequency"}
                                  for e in edges.values()]}
    avvisi = []
    if unval_q:
        avvisi.append(f"{unval_q} quantita' con frazioni non valorizzate: peso 'quantita' non calcolabile per quegli archi.")
    return AlgorithmResult("build_administrative_network",
                           {"weight_mode": weight_mode, "motore": "networkx" if use_nx else "python_puro_brandes",
                            "include_synthetic": include_synthetic},
                           ev({"nodi": n_nodes, "archi": n_edges, "densita": round(n_edges / (n_nodes * (n_nodes - 1)), 6) if n_nodes > 1 else 0.0,
                               "betweenness": "normalizzata, grafo diretto non pesato"}, len(tabs),
                              "rete relazionale ricostruita dalle regole posizionali (ipotesi); la centralita' misura la struttura del modello, non l'amministrazione reale"),
                           [res], avvisi)


# =============================================================================
# 15-18. ESPANSIONE DI RICERCA (2026-12-10): 4 analisi deterministiche nuove.
# Quadro vincolante (ml/EVALUATION_FRAMEWORK.md): la Lineare A e' indecifrata,
# nessuna verita' assoluta; valutazione a tre livelli (a) corroborato,
# (b) compatibile ma non provato, (c) non supportato/inconcludente; mai
# binario GO/NO-GO per il merito linguistico; mai presentare un risultato
# come verita' o decifrazione; il sito e' una piattaforma descrittiva e
# deterministica. ML predittivo congelato; sign-type v4 resta l'unico ML
# nel sito. Ogni analisi dichiara metodo, numeri, limiti e livello di
# valutazione; i numeri sono sempre sul solo corpus reale (1.712 tavolette,
# fixture escluse) salvo include_synthetic=True esplicito, con denominatore
# dichiarato. Le glosse GRA/VIN/VIR/OLIV/OLE sono convenzionali latine da
# Lineare B (GORILA), non parole minoiche decifrate.
# =============================================================================
# Glosse verificate (classe chiusa, ml/LOGOGRAMS_REPORT.md): 5 logogrammi su
# 6 in corpus, 222 unita' sul solo corpus reale (GRA 66, VIN 65, VIR 38,
# OLIV 27, OLE 26); A120B 0; NI/FIC=AB030 non verificata ed esclusa.


VERIFIED_LOGOGRAM_GLOSSES = ("GRA", "VIN", "VIR", "OLIV", "OLE")


def _median_fraction(vals: List[Fraction]) -> Optional[Fraction]:
    """Mediana esatta di una lista di Fraction (media dei due centrali se pari)."""
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    if n % 2 == 1:
        return s[n // 2]
    return (s[n // 2 - 1] + s[n // 2]) / 2


def _following_quantity(units_sorted: List[dict], idx: int):
    """(quantita' Fraction|None, non_valorizzata, lacuna_dopo) per l'unita'
    in posizione idx: prima unita' non-divisore che segue. Se e' una
    quantita', valore con decode_quantity (testa prima di '('; '(+N frazioni
    non valorizzate)' => non valorizzata, valore parziale non sommabile);
    se e' una lacuna, la quantita' puo' essere perduta o troncata."""
    for v in units_sorted[idx + 1:]:
        if v["utype"] == "divisore":
            continue
        if v["utype"] == "quantita":
            val, unv = decode_quantity(v.get("translit"))
            return val, unv, False
        if v["utype"] == "lacuna":
            return None, False, True
        return None, False, False
    return None, False, False


@dataclass(frozen=True)
class SiteAggregation:
    groups: dict[tuple[str, str], dict]
    sites: dict[str, dict]
    logograms: int
    observations: tuple[QuantityObservation, ...]


def aggregate_sites(view: CorpusReadView) -> SiteAggregation:
    tabs, units = view.tablets, view.units
    agg: Dict[Tuple[str, str], dict] = {}
    per_site: Dict[str, dict] = {}
    observations = []
    n_logo = 0
    for tid, tab in tabs.items():
        site = tab.get("site") or "?"
        us = sorted(units.get(tid, []), key=lambda x: x["seq"])
        has_kuro = any(u["utype"] == "parola" and u["translit"] == "ku-ro" for u in us)
        has_ptkuro = any(u["utype"] == "parola" and u["translit"] == "po-to-ku-ro" for u in us)
        srow = per_site.setdefault(site, {"sito": site, "tavolette": 0, "unita_logogramma": Counter(),
                                          "tavolette_con_logogramma": Counter()})
        srow["tavolette"] += 1
        seen_here: Set[str] = set()
        for i, u in enumerate(us):
            if u["utype"] != "logogramma":
                continue
            gloss = u.get("translit")
            if gloss not in VERIFIED_LOGOGRAM_GLOSSES:
                continue
            n_logo += 1
            srow["unita_logogramma"][gloss] += 1
            if gloss not in seen_here:
                srow["tavolette_con_logogramma"][gloss] += 1
                seen_here.add(gloss)
            row = agg.setdefault((site, gloss), {"sito": site, "glossa": gloss, "tavolette": set(),
                                                 "unita_logogramma": 0, "quantita_valorizzate": [],
                                                 "n_quantita_non_valorizzate": 0, "n_quantita_assente": 0,
                                                 "n_lacuna_dopo_logogramma": 0,
                                                 "tavolette_con_ku_ro": set(), "tavolette_con_po_to_ku_ro": set()})
            row["tavolette"].add(tid)
            row["unita_logogramma"] += 1
            if has_kuro:
                row["tavolette_con_ku_ro"].add(tid)
            if has_ptkuro:
                row["tavolette_con_po_to_ku_ro"].add(tid)
            val, unv, lac = _following_quantity(us, i)
            reason = ("damaged" if lac else "unvalued" if unv else
                      "missing" if val is None else "included")
            head = None if unv and not val else val
            row.setdefault("observations", []).append({
                "tablet_id": tid, "provenance": tab["provenance"], "seq": u["seq"],
                "line": u["line"], "sign_ids": u["sign_ids"], "reason": reason,
                "value": None if unv else _fs(val), "numeric_head": _fs(head)})
            observations.append(QuantityObservation(
                tid, u["seq"], u["line"], None, gloss, None if unv else val, reason,
                ("unvalued_fraction",) if unv else (), numeric_head=head))
            if lac:
                row["n_lacuna_dopo_logogramma"] += 1
            elif unv:
                row["n_quantita_non_valorizzate"] += 1
            elif val is None:
                row["n_quantita_assente"] += 1
            else:
                row["quantita_valorizzate"].append(val)
    return SiteAggregation(agg, per_site, n_logo, tuple(observations))


def site_commodity_network(db: Database, *, include_synthetic: bool = False,
                           top: int = 200) -> AlgorithmResult:
    """Algoritmo 15 (nuovo 2026-12-10). Rete siti-merci.

    Metodo: per ogni unita' logogramma con glossa verificata (GRA/VIN/VIR/
    OLIV/OLE) si registra il sito della tavoletta e la quantita' che segue
    immediatamente il logogramma (prima unita' non-divisore dopo di esso).
    Somma e mediana sono calcolate SOLO sulle quantita' valorizzate (senza
    frazioni non valorizzate, cioe' translit senza '(+N frazioni non
    valorizzate)'); le quantita' con frazioni non valorizzate sono contate
    a parte e mai sommate; le quantita' assenti e le lacune subito dopo il
    logogramma sono contate a parte. 'Tavolette con ku-ro' = tavolette del
    gruppo che contengono almeno un'unita' parola 'ku-ro' (e, separatamente,
    'po-to-ku-ro'). Livello (a) per i conteggi; livello (b) per ogni
    interpretazione funzionale (es. 'sito specializzato in una merce'):
    i conteggi non provano una funzione amministrativa.
    """
    view = read_view(db, analysis_scope(include_synthetic))
    tabs = view.tablets
    summary = aggregate_sites(view)
    agg, per_site, n_logo = summary.groups, summary.sites, summary.logograms
    out = []
    for (site, gloss), row in sorted(agg.items(), key=lambda kv: (-len(kv[1]["tavolette"]), kv[0][0], kv[0][1])):
        vals = row["quantita_valorizzate"]
        tot = sum(vals, Fraction(0)) if vals else None
        out.append({"sito": site, "glossa": gloss, "tavolette": len(row["tavolette"]),
                    "unita_logogramma": row["unita_logogramma"],
                    "quantita_valorizzate_n": len(vals),
                    "quantita_completa": len(vals) == row["unita_logogramma"],
                    "osservazioni": row["observations"],
                    "quantita_totale": _fs(tot), "quantita_mediana": _fs(_median_fraction(vals)),
                    "quantita_minima": _fs(min(vals)) if vals else None,
                    "quantita_massima": _fs(max(vals)) if vals else None,
                    "quantita_non_valorizzate_n": row["n_quantita_non_valorizzate"],
                    "quantita_assente_n": row["n_quantita_assente"],
                    "lacuna_dopo_logogramma_n": row["n_lacuna_dopo_logogramma"],
                    "tavolette_con_ku_ro": len(row["tavolette_con_ku_ro"]),
                    "tavolette_con_po_to_ku_ro": len(row["tavolette_con_po_to_ku_ro"]),
                    **ev({"formula": "conteggi per (sito, glossa); somma/mediana solo su quantita' valorizzate",
                          "tavolette": len(row["tavolette"]), "unita_logogramma": row["unita_logogramma"]},
                         len(row["tavolette"]),
                         "conteggi e somme sul gruppo (sito, merce); la concentrazione di una merce in un sito "
                         "non prova da sola una specializzazione funzionale")})
    out = out[:top]
    dist = []
    for site, srow in sorted(per_site.items(), key=lambda kv: (-kv[1]["tavolette"], kv[0])):
        dist.append({"sito": site, "tavolette": srow["tavolette"],
                     "unita_logogramma_per_glossa": {g: srow["unita_logogramma"].get(g, 0)
                                                     for g in VERIFIED_LOGOGRAM_GLOSSES},
                     "tavolette_con_logogramma_per_glossa": {g: srow["tavolette_con_logogramma"].get(g, 0)
                                                             for g in VERIFIED_LOGOGRAM_GLOSSES},
                     "unita_logogramma_totali": sum(srow["unita_logogramma"].values())})
    avvisi = []
    if any(r["n_quantita_non_valorizzate"] for r in agg.values()):
        avvisi.append("Alcune quantita' hanno frazioni non valorizzate e sono escluse da somma e mediana: "
                      "i totali sono parziali per difetto, mai stimati.")
    return AlgorithmResult("site_commodity_network",
                           {"include_synthetic": include_synthetic, "top": top,
                            "glosse_verificate": list(VERIFIED_LOGOGRAM_GLOSSES)},
                           ev({"formula": "conteggi per (sito, glossa); somma/mediana solo su quantita' valorizzate",
                               "tavolette_totali": len(tabs), "unita_logogramma_verificate": n_logo,
                               "coppie_sito_merce": len(agg),
                               "livello_valutazione": "(a) corroborato per i conteggi; "
                                                     "(b) compatibile ma non provato per ogni interpretazione funzionale"},
                              n_logo,
                              "rete descrittiva siti-merci: i conteggi sono verificabili, "
                              "ogni lettura funzionale resta un'ipotesi",
                              distribuzione_per_sito=dist),
                           out, avvisi)
