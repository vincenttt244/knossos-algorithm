"""algorithms.distributional - Similarita' distribuzionale, entropia/morfemi, isolamento, collocazioni, n-grammi, distribuzione segni (con vista prudente per siti piccoli), Zipf, duplicati/anomalie, formule, lacune, espressioni simili anche danneggiate (21)."""
from __future__ import annotations

import copy
import hashlib
import json
import logging

import math
import sqlite3
from collections import Counter
from collections import defaultdict
from itertools import combinations
from fractions import Fraction
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from corpus_tools import CorpusTools
from database import Database, disk_cache_load, disk_cache_store
logger = logging.getLogger(__name__)
from .accounting import link_tablet_faces, solve_tablet_gaps
from knossos_contracts import RunProvenance, EvidenceEnvelope, digest
from .common import analysis_scope, read_view
from .common import AlgorithmResult, ENTROPY_THRESHOLD, _clean_sids, _fs, _load, _pos_bucket, _word_sign_seqs, ev


# =============================================================================
# 2. SIMILARITA' DISTRIBUZIONALE (coseno in Python puro)
# =============================================================================


def cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
    """sim(A,B) = Σ A_k B_k / (√Σ A_k² · √Σ B_k²)"""
    if not a or not b:
        return 0.0
    if len(a) > len(b):
        a, b = b, a
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def _features(prev, nxt, logo, pos, iso, mode) -> List[str]:
    if mode == "joint":
        return ["|".join((prev, nxt, logo, pos, iso))]
    return [f"prev={prev}", f"next={nxt}", f"logo={logo}", f"pos={pos}", f"iso={iso}"]


def compute_distributional_similarity(db: Database, target: str, *, level: str = "sign", top: int = 10, min_n: int = 1,
                                      include_synthetic: bool = False, feature_mode: str = "marginal") -> AlgorithmResult:
    """Algoritmo 2. Feature per occorrenza: (prev_token_type, next_token_type, line_logogram, position_in_line,
    is_isolated_between_dividers). 'marginal' = le 5 dimensioni come feature indipendenti; 'joint' = la n-pla intera."""
    if level not in ("sign", "word") or feature_mode not in ("marginal", "joint"):
        raise ValueError("level in {sign, word}; feature_mode in {marginal, joint}")
    ct = CorpusTools(db)
    tabs, units, toks = _load(db, include_synthetic)
    vec: Dict[str, Counter] = defaultdict(Counter)
    occ: Counter = Counter()
    for tid in tabs:
        us = {u["seq"]: u for u in units.get(tid, [])}
        if level == "sign":
            by_line: Dict[int, List[dict]] = defaultdict(list)
            for t in toks.get(tid, []):
                by_line[t["line"]].append(t)
            for line, ts in by_line.items():
                logo = next((t["sign_id"] for t in ts if t["ttype"] == "logogramma"), "nessuno")
                content = [t for t in ts if t["ttype"] != "divisore"]
                rank = {t["idx"]: r for r, t in enumerate(content)}
                for k, t in enumerate(ts):
                    if t["ttype"] in ("divisore", "lacuna", "non_classificato", "numero_intero_egeo", "frazione_unitaria") or not t["sign_id"]:
                        continue
                    prev = ts[k - 1]["ttype"] if k else "inizio_riga"
                    nxt = ts[k + 1]["ttype"] if k + 1 < len(ts) else "fine_riga"
                    iso = "si" if us.get(t["unit_seq"], {}).get("isolation") == "strict" else "no"
                    f = _features(prev, nxt, logo, _pos_bucket(rank[t["idx"]], len(content)), iso, feature_mode)
                    vec[t["sign_id"]].update(f)
                    occ[t["sign_id"]] += 1
        else:
            by_line_u: Dict[int, List[dict]] = defaultdict(list)
            for u in units.get(tid, []):
                by_line_u[u["line"]].append(u)
            for line, ul in by_line_u.items():
                logo = next((u["sign_ids"] for u in ul if u["utype"] == "logogramma"), "nessuno")
                content = [u for u in ul if u["utype"] != "divisore"]
                rank = {u["seq"]: r for r, u in enumerate(content)}
                for u in content:
                    if u["utype"] not in ("parola", "segno_isolato", "sigla_acrofonica", "segno_singolo") or not u["complete"]:
                        continue
                    f = _features(u["left"], u["right"], logo, _pos_bucket(rank[u["seq"]], len(content)),
                                  "si" if u["isolation"] == "strict" else "no", feature_mode)
                    vec[u["translit"]].update(f)
                    occ[u["translit"]] += 1

    if level == "sign":
        ids, note = ct.resolve_sign(target)
        keys = [i for i in ids if i in vec]
    else:
        note, keys = "parola", ([target.strip().lower()] if target.strip().lower() in vec else [])
    avvisi: List[str] = []
    if not keys:
        avvisi.append(f"bersaglio '{target}' assente dal campione ({note}).")
        return AlgorithmResult("compute_distributional_similarity", {"target": target, "level": level},
                               ev({"formula": "coseno"}, 0, "nessun risultato: bersaglio assente"), [], avvisi)
    A: Counter = Counter()
    for k in keys:
        A.update(vec[k])
    nA = sum(occ[k] for k in keys)
    cands = [(k, cosine(A, vec[k]), occ[k]) for k in vec if k not in keys and occ[k] >= min_n]
    sims = [s for _, s, _ in cands]
    mu = sum(sims) / len(sims) if sims else 0.0
    sd = math.sqrt(sum((s - mu) ** 2 for s in sims) / len(sims)) if sims else 0.0
    cands.sort(key=lambda x: (-x[1], -x[2], x[0]))
    normA = math.sqrt(sum(v * v for v in A.values()))
    out = []
    for k, s, n in cands[:top]:
        shared = sorted(((f, A[f] * vec[k][f]) for f in A if f in vec[k]), key=lambda x: -x[1])[:5]
        nB = math.sqrt(sum(v * v for v in vec[k].values()))
        label = ct.label(k) if level == "sign" else k
        out.append({"entita": k, "lettura": label, "similarita": round(s, 12), "occorrenze": n,
                    "z_score_vs_distribuzione_candidati": round((s - mu) / sd, 4) if sd > 0 and len(sims) >= 5 else None,
                    "tratti_condivisi": [{"feature": f, "contributo_al_coseno": round(c / (normA * nB), 6)} for f, c in shared],
                    **ev({"formula": "Σ AₖBₖ / (√ΣAₖ² · √ΣBₖ²)", "coseno": round(s, 12)}, min(nA, n),
                         "stesso profilo di contesto del bersaglio (ipotesi distribuzionale di Harris): NON implica stessa funzione semantica")})
    return AlgorithmResult("compute_distributional_similarity",
                           {"target": target, "level": level, "feature_mode": feature_mode, "top": top, "min_n": min_n},
                           ev({"formula": "coseno", "candidati_valutati": len(cands), "media_candidati": round(mu, 6),
                               "dev_std_candidati": round(sd, 6), "feature_bersaglio": len(A)}, nA,
                              "i vicini funzionali sono ipotesi di classe distribuzionale; con campione piccolo sono solo indicativi"),
                           out, avvisi)


# =============================================================================
# 4. CONFINI MORFOLOGICI: entropia di transizione di Shannon su Trie
# =============================================================================


class _TrieNode:
    __slots__ = ("children", "count", "end")

    def __init__(self):
        self.children: Dict[str, "_TrieNode"] = {}
        self.count = 0          # occorrenze di parola che passano per questo nodo
        self.end = 0


def shannon_entropy(counts: Iterable[int]) -> float:
    """H = -Σ p log2 p  (bit)."""
    cs = [c for c in counts if c > 0]
    n = sum(cs)
    return -sum((c / n) * math.log2(c / n) for c in cs) if n else 0.0


def detect_morpheme_boundaries(db: Database, *, threshold: float = ENTROPY_THRESHOLD, min_prefix_len: int = 2,
                               min_occ: int = 3, include_synthetic: bool = False, return_all: bool = False) -> AlgorithmResult:
    """Algoritmo 4. H(X|P) = -Σ p(xᵢ|P) log2 p(xᵢ|P) sui segni che seguono il prefisso P (len >= min_prefix_len, >= min_occ
    parole). Candidato radice se H > threshold (disuguaglianza stretta)."""
    ct = CorpusTools(db)
    tabs, units, _ = _load(db, include_synthetic)
    root = _TrieNode()
    n_words = 0
    for tid in tabs:
        for u in units.get(tid, []):
            if u["utype"] != "parola" or not u["complete"] or u["restored"]:
                continue
            seq = u["sign_ids"].split()
            n_words += 1
            node = root
            for s in seq:
                node = node.children.setdefault(s, _TrieNode())
                node.count += 1
            node.end += 1
    cands, evaluated = [], 0

    stack = [(root, ())]
    while stack:
        node, path = stack.pop()
        if len(path) >= min_prefix_len:
            n_cont = sum(c.count for c in node.children.values())
            if n_cont >= min_occ:
                evaluated += 1
                counts = {s: c.count for s, c in node.children.items()}
                H = shannon_entropy(counts.values())
                Hm = math.log2(len(counts)) if len(counts) > 1 else 0.0
                H_eow = shannon_entropy(list(counts.values()) + [node.end])
                if H > threshold or return_all:
                    cands.append({
                        "radice": "-".join(ct.label(s) for s in path), "prefisso_sign_ids": list(path),
                        "entropia_bit": round(H, 6), "entropia_max_bit": round(Hm, 6),
                        "entropia_normalizzata": round(H / Hm, 6) if Hm else 0.0,
                        "entropia_con_fine_parola_bit": round(H_eow, 6), "candidata_radice": H > threshold,
                        "suffissi_candidati": sorted(
                            [{"segno": ct.label(s), "sign_id": s, "occorrenze": c, "p": _fs(Fraction(c, n_cont)), "p_float": round(c / n_cont, 6)}
                             for s, c in counts.items()], key=lambda x: (-x["occorrenze"], x["sign_id"])),
                        "parole_terminanti_qui": node.end,
                        "campione_n_voce": n_cont,
                        **ev({"formula": "H(X|P) = −Σ p(xᵢ|P) log₂ p(xᵢ|P)", "H": round(H, 6), "soglia": threshold, "k_successori": len(counts)}, n_cont,
                             "ipotesi: P e' una radice e i segni successivi sono suffissi flessionali candidati. L'entropia alta compare anche "
                             "dopo liste di nomi propri diversi: serve controllo sul ruolo posizionale (modulo Kober)")})
        for sign, child in reversed(node.children.items()):
            stack.append((child, (*path, sign)))
    cands.sort(key=lambda c: (-c["entropia_bit"], -c["campione_n"], c["radice"]))
    avvisi = []
    if n_words < 100:
        avvisi.append(f"Solo {n_words} occorrenze di parole complete: le entropie sono illustrative, non inferenze.")
    return AlgorithmResult("detect_morpheme_boundaries",
                           {"threshold": threshold, "min_prefix_len": min_prefix_len, "min_occ": min_occ, "include_synthetic": include_synthetic},
                           ev({"parole_complete": n_words, "prefissi_valutati": evaluated,
                               "candidate_radici": sum(1 for c in cands if c["candidata_radice"])}, n_words,
                              "segmentazione distribuzionale senza conoscere la lingua: i confini sono ipotesi falsificabili sul corpus completo"),
                           cands, avvisi)


# =============================================================================
# 5-7. FUNZIONI RICOSTRUITE DA MUSE (2026-12-09) - NON SONO CODICE ORIGINALE DI CLAUDE
# =============================================================================
# Motivo: main.py e database.py importavano queste tre funzioni, ma il file
# advanced_algorithms.py fornito ne conteneva solo 4. Le tre funzioni qui sotto
# sono implementazioni nuove, con formula dichiarata, deterministiche e testate
# contro le attese esplicite nei self-test di main.py e database.py.
# Non pretendono di essere l'implementazione originale perduta.
# =============================================================================


def compute_isolation_ratio(db: Database, *, min_occ: int = 5, definition: str = "strict",
                            sort_by: str = "bivalenza", class_filter: Optional[str] = None,
                            top: int = 50, include_synthetic: bool = False) -> AlgorithmResult:
    """Algoritmo 5 (ricostruito). Rapporto di isolamento per segno.

    Formule:
      totale(s)   = occorrenze del segno s come token (esclusi divisori, lacune,
                    numeri interi e frazioni, e token non classificati)
      isolate(s)  = occorrenze in un'unita' di tipo segno_isolato, con isolation
                    che soddisfa `definition`: "strict" conta solo isolation="strict",
                    "soft" conta isolation in ("strict", "soft")
      rapporto(s) = isolate(s) / totale(s)   (Fraction esatta)
    Classificazione:
      isolate==0          -> "mai_isolato"
      isolate==totale     -> "sempre_isolato"
      0 < isolate < totale -> "segno_bivalente_candidato"
    Ordinamento `sort_by`: "bivalenza" = distanza minima da 0.5 (cioe' max di
    1-|2*rapporto-1|), poi totale desc; "occorrenze" = totale desc;
    "rapporto_isolamento" = rapporto desc. A parita', sign_id crescente.
    """
    if definition not in ("strict", "soft"):
        raise ValueError("definition in {strict, soft}")
    if sort_by not in ("bivalenza", "occorrenze", "rapporto_isolamento"):
        raise ValueError("sort_by in {bivalenza, occorrenze, rapporto_isolamento}")
    if class_filter is not None and class_filter not in ("segno_bivalente_candidato", "sempre_isolato", "mai_isolato"):
        raise ValueError("class_filter in {segno_bivalente_candidato, sempre_isolato, mai_isolato}")
    ct = CorpusTools(db)
    tabs, units, toks = _load(db, include_synthetic)
    total: Counter = Counter()
    isolated: Counter = Counter()
    # mappa unit_seq -> unit, per tavoletta
    unit_by_seq: Dict[Tuple[str, int], dict] = {}
    for tid in tabs:
        for u in units.get(tid, []):
            unit_by_seq[(tid, u["seq"])] = u
    for tid in tabs:
        for t in toks.get(tid, []):
            if t["ttype"] in ("divisore", "lacuna", "non_classificato", "numero_intero_egeo", "frazione_unitaria"):
                continue
            sid = t.get("sign_id")
            if not sid:
                continue
            total[sid] += 1
            u = unit_by_seq.get((tid, t["unit_seq"]))
            if u is None:
                continue
            if u["utype"] != "segno_isolato":
                continue
            iso = u.get("isolation") or "none"
            if definition == "strict" and iso == "strict":
                isolated[sid] += 1
            elif definition == "soft" and iso in ("strict", "soft"):
                isolated[sid] += 1
    out = []
    for sid, tot in total.items():
        if tot < min_occ:
            continue
        iso_n = isolated.get(sid, 0)
        ratio = Fraction(iso_n, tot)
        if iso_n == 0:
            cls = "mai_isolato"
        elif iso_n == tot:
            cls = "sempre_isolato"
        else:
            cls = "segno_bivalente_candidato"
        if class_filter is not None and cls != class_filter:
            continue
        bivalenza = 1 - abs(2 * float(ratio) - 1)
        out.append({
            "sign_id": sid, "lettura": ct.label(sid),
            "occorrenze_totali": tot, "occorrenze_isolate": iso_n,
            "rapporto_isolamento": _fs(ratio), "rapporto_float": round(float(ratio), 6),
            "bivalenza": round(bivalenza, 6), "classificazione": cls,
            "campione_n_voce": tot,
            **ev({"formula": "rapporto = isolate / totale", "rapporto": _fs(ratio),
                  "isolate": iso_n, "totale": tot, "definition": definition}, tot,
                 "segno che compare sia isolato sia dentro parola (ipotesi: possibile uso bivalente); "
                 "con campione piccolo e' solo un'osservazione distribuzionale, non una funzione provata"
                 if cls == "segno_bivalente_candidato" else
                 "segno mai isolato o sempre isolato in questo campione; non implica una regola generale"),
        })
    if sort_by == "bivalenza":
        out.sort(key=lambda x: (-x["bivalenza"], -x["occorrenze_totali"], x["sign_id"]))
    elif sort_by == "occorrenze":
        out.sort(key=lambda x: (-x["occorrenze_totali"], x["sign_id"]))
    else:
        out.sort(key=lambda x: (-x["rapporto_float"], -x["occorrenze_totali"], x["sign_id"]))
    out = out[:top]
    n_tot = sum(x["occorrenze_totali"] for x in out)
    return AlgorithmResult(
        "compute_isolation_ratio",
        {"min_occ": min_occ, "definition": definition, "sort_by": sort_by,
         "class_filter": class_filter, "top": top, "include_synthetic": include_synthetic},
        ev({"formula": "rapporto = isolate / totale", "segni_valutati": len(out),
            "definizione_isolamento": definition}, n_tot,
           "classificazione distribuzionale per segno; la bivalenza e' un'osservazione sul campione, non una prova di funzione"),
        out, [])


def extract_collocations(db: Database, *, min_freq: int = 2, top: int = 50,
                         include_synthetic: bool = False, sort_by: str = "pmi") -> AlgorithmResult:
    """Algoritmo 7 (ricostruito). Collocazioni tra parole adiacenti.

    Formula (PMI, base 2):
      PMI(x,y) = log2( P(x,y) / (P(x) * P(y)) )
      P(x,y) = freq_bigramma(x,y) / N_bigrammi
      P(x)   = freq_parola(x) / N_parole
    Coppie: parole complete (utype=parola, complete=1, restored=0) adiacenti
    nella stessa riga della stessa tavoletta, in ordine di lettura.
    Solo bigrammi con frequenza >= min_freq. Ordinamento `sort_by`:
    "pmi" = PMI desc, poi frequenza desc; "frequenza" = frequenza desc, poi PMI desc.
    """
    if sort_by not in ("pmi", "frequenza"):
        raise ValueError("sort_by in {pmi, frequenza}")
    tabs, units, _ = _load(db, include_synthetic)
    uni: Counter = Counter()
    bi: Counter = Counter()
    n_bi = 0
    for tid in tabs:
        by_line: Dict[int, List[dict]] = defaultdict(list)
        for u in units.get(tid, []):
            if u["utype"] == "parola" and u["complete"] and not u["restored"]:
                by_line[u["line"]].append(u)
        for line, us in by_line.items():
            us_sorted = sorted(us, key=lambda x: x["seq"])
            for u in us_sorted:
                uni[u["translit"]] += 1
            for a, b in zip(us_sorted, us_sorted[1:]):
                if b["seq"] != a["seq"] + 1:
                    continue
                bi[(a["translit"], b["translit"])] += 1
                n_bi += 1
    n_uni = sum(uni.values())
    out = []
    for (x, y), f in bi.items():
        if f < min_freq:
            continue
        if n_uni == 0 or n_bi == 0:
            continue
        pxy = f / n_bi
        px = uni[x] / n_uni
        py = uni[y] / n_uni
        if px <= 0 or py <= 0 or pxy <= 0:
            continue
        pmi = math.log2(pxy / (px * py))
        out.append({
            "collocazione": f"{x} + {y}", "parola_1": x, "parola_2": y,
            "frequenza": f, "frequenza_parola_1": uni[x], "frequenza_parola_2": uni[y],
            "pmi": round(pmi, 6), "campione_n_voce": f,
            **ev({"formula": "PMI = log2(P(x,y)/(P(x)*P(y)))", "pmi": round(pmi, 6),
                  "freq_bigramma": f, "freq_x": uni[x], "freq_y": uni[y]}, f,
                 ("PMI negativo: frequenza inferiore al prodotto delle marginali; " if pmi < 0 else
                  "PMI positivo: frequenza superiore al prodotto delle marginali; " if pmi > 0 else
                  "PMI nullo: frequenza pari al prodotto delle marginali; ") +
                 "con campione piccolo il PMI e' instabile e non prova una locuzione"),
        })
    if sort_by == "pmi":
        out.sort(key=lambda d: (-d["pmi"], -d["frequenza"], d["collocazione"]))
    else:
        out.sort(key=lambda d: (-d["frequenza"], -d["pmi"], d["collocazione"]))
    ritenuti = len(out)
    out = out[:top]
    avvisi = []
    if n_uni < 100:
        avvisi.append(f"Solo {n_uni} occorrenze di parole complete: il PMI e' illustrativo, non un'inferenza.")
    return AlgorithmResult(
        "extract_collocations",
        {"min_freq": min_freq, "top": top, "include_synthetic": include_synthetic, "sort_by": sort_by},
        ev({"formula": "PMI = log2(P(x,y)/(P(x)*P(y)))", "parole_complete": n_uni,
            "bigrammi_totali": n_bi, "bigrammi_ritenuti": ritenuti, "bigrammi_mostrati": len(out)}, n_uni,
           "collocazioni distribuzionali; il PMI alto non prova che le due parole formino un sintagma fisso"),
        out, avvisi)


def compute_sign_cooccurrences(db: Database, *, min_freq: int = 2, top: int = 50,
                               include_synthetic: bool = False) -> AlgorithmResult:
    """Algoritmo 8 (nuovo 2026-12-09). Co-occorrenze di segni nella stessa riga.

    Formula: per ogni coppia non ordinata {A, B} di sign_id distinti presenti
    nella stessa riga di una tavoletta: freq = n. righe che contengono entrambi;
    Jaccard = |righe(A) ∩ righe(B)| / |righe(A) ∪ righe(B)|, con righe(X) =
    insieme delle righe contenenti X. Solo coppie con freq >= min_freq.
    Conteggi in evidenza: 'coppie_ritenute' = coppie reali con
    freq >= min_freq PRIMA del taglio top (corpus reale, min_freq=2:
    1.807); 'coppie_mostrate' = righe restituite dopo il taglio top;
    'coppie_distinte_totali' = coppie distinte osservate a qualsiasi freq.
    Descrittivo: una co-occorrenza alta non prova una relazione funzionale.
    """
    tabs, units, _ = _load(db, include_synthetic)
    lines_with: Dict[str, Set[Tuple[str, int]]] = defaultdict(set)
    pair_lines: Counter = Counter()
    n_lines = 0
    for tid in tabs:
        by_line: Dict[int, Set[str]] = defaultdict(set)
        for u in units.get(tid, []):
            if u["utype"] in ("divisore", "lacuna"):
                continue
            for sid in _clean_sids(u.get("sign_ids")):
                by_line[u["line"]].add(sid)
        for line, sids in by_line.items():
            n_lines += 1
            for s in sids:
                lines_with[s].add((tid, line))
            for a, b in combinations(sorted(sids), 2):
                pair_lines[(a, b)] += 1
    out = []
    for (a, b), f in pair_lines.items():
        if f < min_freq:
            continue
        union = len(lines_with[a] | lines_with[b])
        jac = len(lines_with[a] & lines_with[b]) / union if union else 0.0
        out.append({"segno_1": a, "segno_2": b, "frequenza": f,
                    "jaccard": round(jac, 6),
                    **ev({"formula": "Jaccard = |righe(A) ∩ righe(B)| / |righe(A) ∪ righe(B)|",
                          "righe_con_entrambi": f, "righe_con_A": len(lines_with[a]),
                          "righe_con_B": len(lines_with[b])}, f,
                         "quota di righe condivise sulle righe con almeno un segno della coppia; non prova una relazione funzionale")})
    out.sort(key=lambda d: (-d["frequenza"], -d["jaccard"], d["segno_1"], d["segno_2"]))
    # Conteggio reale PRIMA del taglio top: prima 'coppie_ritenute' era
    # len(out) dopo il taglio (es. 50 con top=50), non le coppie con
    # freq >= min_freq (1.807 sul corpus reale con min_freq=2).
    n_coppie_ritenute = len(out)
    out = out[:top]
    return AlgorithmResult("compute_sign_cooccurrences",
                           {"min_freq": min_freq, "top": top, "include_synthetic": include_synthetic},
                           ev({"formula": "Jaccard sulle righe", "righe_totali": n_lines,
                               "coppie_ritenute": n_coppie_ritenute,
                               "coppie_mostrate": len(out),
                               "coppie_distinte_totali": len(pair_lines)}, n_lines,
                              "co-occorrenze distribuzionali per riga; il Jaccard alto non prova un sintagma fisso"),
                           out, [])


def extract_sign_ngrams(db: Database, *, n: int = 2, min_freq: int = 2, top: int = 50,
                        include_synthetic: bool = False) -> AlgorithmResult:
    """Algoritmo 9 (nuovo 2026-12-09). N-grammi di segni dentro le parole.

    Formula: n-grammi ordinati adiacenti di sign_id dentro ogni unita' parola
    (legature = un elemento). freq = occorrenze nel corpus; solo n-grammi con
    freq >= min_freq. Per n=2 e' la controparte ordinata delle co-occorrenze.
    Descrittivo: un n-gramma frequente e' un candidato morfema/sequenza
    ricorrente, non una parola decifrata.
    """
    if n not in (2, 3):
        raise ValueError("n in {2, 3}")
    tabs, units, _ = _load(db, include_synthetic)
    grams: Counter = Counter()
    n_words = 0
    for tid in tabs:
        for seq in _word_sign_seqs(units.get(tid, [])):
            n_words += 1
            for i in range(len(seq) - n + 1):
                grams[tuple(seq[i:i + n])] += 1
    out = []
    for g, f in grams.items():
        if f < min_freq:
            continue
        out.append({"ngramma": "+".join(g), "segni": list(g), "frequenza": f,
                    **ev({"formula": "conteggio di n-grammi adiacenti dentro le parole",
                          "n": n, "frequenza": f}, f,
                         "sequenza di segni ricorrente; non prova un morfema ne' un significato")})
    out.sort(key=lambda d: (-d["frequenza"], d["ngramma"]))
    ritenuti = len(out)
    out = out[:top]
    return AlgorithmResult("extract_sign_ngrams",
                           {"n": n, "min_freq": min_freq, "top": top, "include_synthetic": include_synthetic},
                           ev({"formula": "n-grammi di segni in parola", "parole_totali": n_words,
                               "ngrammi_distinti": len(grams), "ngrammi_ritenuti": ritenuti, "ngrammi_mostrati": len(out)}, n_words,
                              "n-grammi descrittivi; la frequenza non prova una segmentazione morfologica"),
                           out, [])


def _empirical_bayes_signs(counts_by_site, global_counts):
    """Stima alpha (forza dell'avvicinamento alla media generale) dai dati.

    Stesso metodo della prova offline 2026-12-11: prior globale con
    lisciamento 0,1, alpha scelto su griglia logaritmica massimizzando la
    verosimiglianza marginale Dirichlet-multinomiale dei conteggi per sito.
    Restituisce (alpha, prior); alpha None se non ci sono segni.
    """
    vocab = sorted(global_counts)
    total = sum(global_counts.values())
    if not vocab or not total:
        return None, {}
    prior = {k: (global_counts[k] + 0.1) / (total + 0.1 * len(vocab)) for k in vocab}
    rows = [c for c in counts_by_site if sum(c.values()) > 0]
    if not rows:
        return None, prior

    def dm_loglik(alpha):
        ll = 0.0
        for counts in rows:
            n = sum(counts.values())
            ll += math.lgamma(alpha) - math.lgamma(alpha + n)
            for k, c in counts.items():
                a = alpha * prior[k]
                ll += math.lgamma(a + c) - math.lgamma(a)
        return ll

    grid = [10 ** (x / 4) for x in range(-4, 25)]  # 0,1 .. 1e6, come esperimento
    return max(grid, key=dm_loglik), prior


def sign_distribution_by_site(db: Database, *, include_synthetic: bool = False,
                              top_signs: int = 5) -> AlgorithmResult:
    """Algoritmo 10 (nuovo 2026-12-09). Distribuzione dei segni per sito e per
    posizione nella parola.

    Formula: per sito: tavolette, unita', segni distinti, segni piu' frequenti
    (conteggio di occorrenze di sign_id nei token). Per posizione: per i 20
    segni piu' frequenti del corpus, conteggi per bucket (unico/inizio/mezzo/
    fine, v. _pos_bucket) dentro le parole. Solo conteggi, nessuna inferenza.
    """
    view = read_view(db, analysis_scope(include_synthetic, site=True))
    tabs, units = view.tablets, view.units
    per_site: Dict[str, dict] = {}
    pos_counts: Dict[str, Counter] = defaultdict(Counter)
    global_counts: Counter = Counter()
    # Vista prudente per siti piccoli (Empirical Bayes, integrata
    # 2026-12-11 dopo prova offline): solo segni dentro parole o da soli,
    # come nell'esperimento; mai merci. Il conteggio grezzo sopra resta
    # invariato: la vista regolarizzata e' affiancata, non sostituisce.
    eb_global: Counter = Counter()
    for tid, t in tabs.items():
        site = t.get("site") or "?"
        row = per_site.setdefault(site, {"sito": site, "tavolette": 0, "unita": 0,
                                         "segni": Counter(), "segni_distinti": 0,
                                         "segni_eb": Counter()})
        row["tavolette"] += 1
        row["unita"] += len(units.get(tid, []))
        for u in units.get(tid, []):
            if u["utype"] in ("parola", "segno_isolato", "segno_singolo", "sigla_acrofonica"):
                for sid in _clean_sids(u.get("sign_ids")):
                    row["segni_eb"][sid] += 1
                    eb_global[sid] += 1
            if u["utype"] in ("divisore", "lacuna"):
                continue
            for sid in _clean_sids(u.get("sign_ids")):
                row["segni"][sid] += 1
                global_counts[sid] += 1
        for seq in _word_sign_seqs(units.get(tid, [])):
            for rank, sid in enumerate(seq):
                pos_counts[sid][_pos_bucket(rank, len(seq))] += 1
    eb_alpha, eb_prior = _empirical_bayes_signs(
        [r["segni_eb"] for r in per_site.values()], eb_global)
    out = []
    for site, row in sorted(per_site.items(), key=lambda kv: (-kv[1]["tavolette"], kv[0])):
        top = row["segni"].most_common(top_signs)
        n_eb = sum(row["segni_eb"].values())
        regolarizzati = []
        for sid, c in row["segni_eb"].most_common(top_signs):
            regolarizzati.append({
                "segno": sid, "occorrenze": c,
                "frequenza_grezza": round(c / n_eb, 4) if n_eb else None,
                "frequenza_regolarizzata": (round((c + eb_alpha * eb_prior[sid]) / (n_eb + eb_alpha), 4)
                                            if eb_alpha and n_eb else None),
                "frequenza_globale": round(eb_prior[sid], 4) if sid in eb_prior else None})
        out.append({"sito": site, "tavolette": row["tavolette"], "unita": row["unita"],
                    "segni_distinti": len(row["segni"]),
                    "segni_piu_frequenti": [{"segno": s, "occorrenze": c} for s, c in top],
                    "segni_contati_vista_prudente": n_eb,
                    "segni_piu_frequenti_vista_prudente": regolarizzati,
                    **ev({"formula": "conteggi per sito", "tavolette": row["tavolette"]}, row["tavolette"],
                         "distribuzione geografica dei segni; non prova provenienza o funzione")})
    pos_table = []
    for sid, _ in global_counts.most_common(20):
        c = pos_counts[sid]
        pos_table.append({"segno": sid, "totale": sum(c.values()),
                          "unico": c.get("unico", 0), "inizio": c.get("inizio", 0),
                          "mezzo": c.get("mezzo", 0), "fine": c.get("fine", 0)})
    return AlgorithmResult("sign_distribution_by_site",
                           {"include_synthetic": include_synthetic, "top_signs": top_signs,
                            "exclude_unverified_seed": not include_synthetic},
                           ev({"formula": "conteggi per sito e per posizione in parola",
                               "siti": len(per_site), "segni_distinti_totali": len(global_counts)},
                              sum(global_counts.values()),
                              "distribuzione descrittiva; le differenze tra siti possono riflettere il campione, non una regola",
                              distribuzione_posizioni=pos_table,
                              vista_prudente_siti_piccoli={
                                  "spiegazione_semplice": "I siti con poche tavolette vengono avvicinati "
                                                          "con cautela alla media generale: il dato grezzo "
                                                          "resta sempre visibile accanto a quello regolarizzato.",
                                  "nota_tecnica": "Empirical Bayes Dirichlet-multinomiale, solo segni "
                                                  "in parole o da soli; mai merci (per le merci la media "
                                                  "generale ha vinto nella prova offline).",
                                  "alpha": round(eb_alpha, 4) if eb_alpha else None,
                                  "segni_contati": sum(eb_global.values()),
                                  "segni_distinti": len(eb_global),
                                  "prova_offline": "20 divisioni entro sito: log-verosimiglianza per segno "
                                                   "-4,3742 regolarizzata contro -4,4225 grezza e -4,4425 "
                                                   "media generale (ml/experiments_2026-12-11)",
                                  "livello_valutazione": "(a) stima descrittiva con grezzo affiancato; "
                                                         "(b) profilo del sito"}),
                           out,
                           ["Vista prudente: per i siti con poche tavolette guarda sempre insieme "
                            "frequenza grezza, frequenza regolarizzata e quante tavolette ha il sito. "
                            "La media generale e' dominata da Haghia Triada (HT)."])


def zipf_distribution(db: Database, *, min_freq: int = 1, top: int = 50,
                      include_synthetic: bool = False) -> AlgorithmResult:
    """Algoritmo 11 (nuovo 2026-12-09). Distribuzione di frequenza delle parole
    (Zipf, solo descrittivo).

    Formula: parole complete (utype=parola, complete=1) ordinate per frequenza
    decrescente; rango r, frequenza f(r); atteso Zipf f_attesa(r) = f(1)/r;
    rapporto = f(r)/f_attesa(r). Statistiche: tipi (parole distinte), token,
    hapax (f=1), type-token ratio = tipi/token. NOTA: con 886 parole complete
    il corpus e' troppo piccolo per testare la legge di Zipf: il rapporto e'
    solo una descrizione, non una verifica di legge.
    """
    tabs, units, _ = _load(db, include_synthetic)
    freq: Counter = Counter()
    for tid in tabs:
        for u in units.get(tid, []):
            if u["utype"] == "parola" and u["complete"]:
                freq[u["translit"]] += 1
    ranked = freq.most_common()
    n_types = len(ranked)
    n_tokens = sum(freq.values())
    hapax = sum(1 for _, f in ranked if f == 1)
    f1 = ranked[0][1] if ranked else 0
    out = []
    for i, (w, f) in enumerate(ranked):
        if f < min_freq:
            continue
        r = i + 1
        expected = f1 / r if r else 0
        out.append({"parola": w, "rango": r, "frequenza": f,
                    "frequenza_attesa_zipf": round(expected, 4),
                    "rapporto_osservato_atteso": round(f / expected, 4) if expected else None,
                    **ev({"formula": "f_attesa(r) = f(1)/r", "rango": r, "frequenza": f}, f,
                         "posizione nella distribuzione di frequenza; non una verifica della legge di Zipf")})
        if len(out) >= top:
            break
    return AlgorithmResult("zipf_distribution",
                           {"min_freq": min_freq, "top": top, "include_synthetic": include_synthetic},
                           ev({"formula": "f_attesa(r) = f(1)/r", "tipi": n_types, "token": n_tokens,
                               "hapax": hapax,
                               "type_token_ratio": round(n_types / n_tokens, 4) if n_tokens else None},
                              n_tokens,
                              "distribuzione di frequenza descrittiva; il campione e' troppo piccolo per testare la legge di Zipf"),
                           out, [])


def detect_duplicates_and_anomalies(db: Database, *, include_synthetic: bool = False,
                                    top: int = 200) -> AlgorithmResult:
    """Algoritmo 12 (nuovo 2026-12-09). Duplicati e anomalie numeriche.

    Formula: (a) duplicati = gruppi di tavolette con raw_text identico dopo
    normalizzazione degli spazi (stesso testo, id diversi); (b) anomalie
    contabili = per ogni tavoletta, solve_tablet_gaps: stati
    discrepanza_esatta / incoerente / non_risolvibile / sottodeterminato con
    totale dichiarato e delta; (c) tavolette senza unita' tokenizzate.
    Per i gran totali po-to-ku-ro in discrepanza, la valutazione e'
    rifatta con il contesto multifaccia (link_tablet_faces): un gran
    totale e' il totale di piu' facce, non di una sola (HT122B: 65 + 31
    di HT122a + 1 residuo = 97 esatto). Se non c'e' nessuna faccia
    collegata, resta la valutazione senza contesto (es. la fixture
    FIXTURE-HT122B, che non ha facce collegate e resta discrepanza).
    Aggrega controlli esistenti, non inventa nuove regole.
    """
    tabs, units, _ = _load(db, include_synthetic)
    out: List[dict] = []
    by_text: Dict[str, List[str]] = defaultdict(list)
    for tid in tabs:
        t = db.get_tablet(tid)
        if t:
            by_text[" ".join((t.get("raw_text") or "").split())].append(tid)
    n_dup_groups = 0
    for text, ids in sorted(by_text.items()):
        if len(ids) > 1 and text:
            n_dup_groups += 1
            out.append({"tipo": "testo_duplicato", "tavolette": sorted(ids),
                        "dettaglio": f"{len(ids)} tavolette con testo identico",
                        **ev({"formula": "uguaglianza del testo normalizzato"}, len(ids),
                             "testi identici: possibile doppia registrazione o facce con stesso testo")})
    n_checked = n_anom = 0
    for tid in sorted(tabs):
        if not units.get(tid):
            out.append({"tipo": "senza_unita", "tavolette": [tid], "dettaglio": "nessuna unita' tokenizzata",
                        **ev({"formula": "conteggio unita' = 0"}, 0, "tavoletta vuota o non tokenizzabile")})
            n_anom += 1
            continue
        try:
            res = solve_tablet_gaps(db, tablet_id=tid, include_synthetic=include_synthetic)
        except (KeyError, ValueError, TypeError, ZeroDivisionError, AttributeError, sqlite3.Error) as e:
            # Un errore su una tavoletta non ferma la scansione (comportamento
            # invariato); l'errore e' registrato nel log, non inghiottito.
            logger.warning("detect_duplicates_and_anomalies: solve_tablet_gaps su %s non riuscito (%s: %s)", tid, type(e).__name__, e)
            out.append({"tipo": "errore_calcolo", "tavolette": [tid], "dettaglio": repr(e),
                        **ev({"formula": "solve_tablet_gaps"}, 0, "calcolo non eseguibile su questa tavoletta")})
            n_anom += 1
            continue
        n_checked += 1
        # Contesto multifaccia per i gran totali: il contesto entra solo
        # nel ramo po-to-ku-ro di solve_tablet_gaps, quindi la rivalutazione
        # serve solo se la valutazione piana ne ha trovato uno in discrepanza.
        # Se link_tablet_faces non trova facce collegate (o fallisce), resta
        # la valutazione senza contesto: nessun record cambia stato per
        # ipotesi, solo per i sub-totali verificati dell'altra faccia.
        risultati = res.risultati
        if any(r.get("operatore") == "po-to-ku-ro" and r.get("stato") == "discrepanza_esatta" for r in risultati):
            try:
                lf = link_tablet_faces(db, tablet_id=tid, include_synthetic=include_synthetic)
                if lf.risultati and lf.risultati[0].get("collegamento", {}).get("n_facce_collegate", 0) >= 1:
                    risultati = lf.risultati[0]["soluzione"]
            except (KeyError, ValueError, TypeError, AttributeError, sqlite3.Error) as e:
                # Rivalutazione multifaccia fallita: resta la valutazione
                # piana, nessun record cambia stato. Loggato, non inghiottito.
                logger.debug("detect_duplicates_and_anomalies: link_tablet_faces su %s non riuscito (%s: %s)", tid, type(e).__name__, e)
                pass
        for r in risultati:
            if r.get("stato") in ("discrepanza_esatta", "incoerente"):
                out.append({"tipo": "anomalia_numerica", "tavolette": [tid],
                            "dettaglio": f"{r.get('operatore')} r{r.get('riga')}: T={r.get('totale_dichiarato_T')} "
                                         f"somma={r.get('somma_addendi')} delta={r.get('delta')} stato={r.get('stato')}",
                            **ev({"formula": "Δ = T − Σ vᵢ", "delta": r.get("delta")}, 1,
                                 "i conti dello scriba non tornano: errore, sottomisura non registrata o numerali troncati")})
                n_anom += 1
            elif r.get("stato") in ("non_risolvibile", "sottodeterminato"):
                out.append({"tipo": "non_risolvibile", "tavolette": [tid],
                            "dettaglio": f"{r.get('operatore')} r{r.get('riga')}: {r.get('motivo') or r.get('vincolo')}",
                            **ev({"formula": "Δ = T − Σ vᵢ"}, 0,
                                 "totale non verificabile con i dati disponibili; nessun valore inventato")})
                n_anom += 1
    out = out[:top]
    return AlgorithmResult("detect_duplicates_and_anomalies",
                           {"include_synthetic": include_synthetic, "top": top},
                           ev({"formula": "duplicati per testo identico + solve_tablet_gaps per tavoletta (po-to-ku-ro con contesto multifaccia quando c'e' una faccia collegata)",
                               "tavolette_controllate": n_checked, "gruppi_duplicati": n_dup_groups,
                               "anomalie": n_anom}, n_checked,
                              "anomalie aggregate da controlli esistenti; ogni riga rimanda al calcolo che l'ha prodotta"),
                           out, [])


def repeated_formulas(db: Database, *, min_tablets: int = 2, top: int = 50,
                      include_synthetic: bool = False) -> AlgorithmResult:
    """Algoritmo 16 (nuovo 2026-12-10). Formule ripetute oltre ku-ro.

    Metodo: parole complete (utype=parola, complete=1, restored=0) in ordine
    di lettura per tavoletta. (a) Parole intere ripetute: translit presente
    in >= min_tablets tavolette distinte (frequenza = occorrenze totali).
    (b) Bigrammi di parole ripetuti: coppie di parole complete adiacenti
    nella stessa riga della stessa tavoletta, presenti in >= min_tablets
    tavolette distinte. 'ku-ro' e 'po-to-ku-ro' sono ESCLUSE dal top ma
    riportate separatamente come controllo (sono formule gia' note, con
    funzione contabile dichiarata dall'algoritmo 1): lo stesso vale per i
    bigrammi che le contengono. Livello (a) per i conteggi; livello (b) per
    l'ipotesi che una sequenza ripetuta sia una formula: la ripetizione non
    prova una funzione fissa, puo' essere un nome ricorrente o una
    coincidenza su parole corte.
    """
    if min_tablets < 2:
        raise ValueError("min_tablets >= 2 (una parola in una sola tavoletta non e' una ripetizione)")
    tabs, units, _ = _load(db, include_synthetic)
    word_stats: Dict[str, dict] = defaultdict(lambda: {"frequenza": 0, "tavolette": set(), "siti": set()})
    bi_stats: Dict[Tuple[str, str], dict] = defaultdict(lambda: {"frequenza": 0, "tavolette": set(), "siti": set()})
    # Compatibility diagnostic only: distinct pairs in the filtered word stream.
    # Never use that stream to infer physical adjacency.
    filtered_pairs = set()
    n_words = 0
    for tid, tab in tabs.items():
        site = tab.get("site") or "?"
        by_line: Dict[int, List[dict]] = defaultdict(list)
        for u in sorted(units.get(tid, []), key=lambda x: x["seq"]):
            if u["utype"] == "parola" and u["complete"] and not u["restored"]:
                n_words += 1
                word_stats[u["translit"]]["frequenza"] += 1
                word_stats[u["translit"]]["tavolette"].add(tid)
                word_stats[u["translit"]]["siti"].add(site)
                by_line[u["line"]].append(u)
        for line, us in by_line.items():
            for a, b in zip(us, us[1:]):
                k = (a["translit"], b["translit"])
                filtered_pairs.add(k)
                if b["seq"] != a["seq"] + 1:
                    continue
                bi_stats[k]["frequenza"] += 1
                bi_stats[k]["tavolette"].add(tid)
                bi_stats[k]["siti"].add(site)
    CONTROL = ("ku-ro", "po-to-ku-ro")

    def _word_row(w, s, tipo):
        return {"tipo": tipo, "parola": w, "frequenza": s["frequenza"],
                "n_tavolette": len(s["tavolette"]), "tavolette": sorted(s["tavolette"]),
                "siti": sorted(s["siti"]),
                **ev({"formula": "conteggio di occorrenze in tavolette distinte",
                      "frequenza": s["frequenza"], "n_tavolette": len(s["tavolette"])},
                     s["frequenza"],
                     "parola intera ripetuta in piu' tavolette; la ripetizione non prova "
                     "una funzione formulaica")}

    def _bi_row(k, s):
        return {"tipo": "bigramma_ripetuto", "bigramma": f"{k[0]} + {k[1]}",
                "parola_1": k[0], "parola_2": k[1], "frequenza": s["frequenza"],
                "n_tavolette": len(s["tavolette"]), "tavolette": sorted(s["tavolette"]),
                "siti": sorted(s["siti"]),
                **ev({"formula": "conteggio di bigrammi adiacenti nella stessa riga, in tavolette distinte",
                      "frequenza": s["frequenza"], "n_tavolette": len(s["tavolette"])},
                     s["frequenza"],
                     "coppia di parole adiacenti ripetuta in piu' tavolette; la ripetizione "
                     "non prova un sintagma fisso")}
    controllo = [_word_row(w, word_stats[w], "parola_controllo_ku_ro") for w in CONTROL if w in word_stats]
    controllo_bi = [_bi_row(k, s) for k, s in sorted(bi_stats.items())
                    if len(s["tavolette"]) >= min_tablets and any(w in CONTROL for w in k)]
    words_out = [_word_row(w, s, "parola_ripetuta") for w, s in word_stats.items()
                 if len(s["tavolette"]) >= min_tablets and w not in CONTROL]
    words_out.sort(key=lambda d: (-d["n_tavolette"], -d["frequenza"], d["parola"]))
    bi_out = [_bi_row(k, s) for k, s in bi_stats.items()
              if len(s["tavolette"]) >= min_tablets and not any(w in CONTROL for w in k)]
    bi_out.sort(key=lambda d: (-d["n_tavolette"], -d["frequenza"], d["bigramma"]))
    out = words_out[:top] + bi_out[:top]
    return AlgorithmResult("repeated_formulas",
                           {"min_tablets": min_tablets, "top": top, "include_synthetic": include_synthetic,
                            "escluse_dal_top_come_controllo": list(CONTROL)},
                           ev({"formula": "parole intere e bigrammi di parole in >= min_tablets tavolette",
                               "parole_complete_totali": n_words,
                               "parole_distinte": len(word_stats),
                               "parole_ripetute_ritenute": len(words_out),
                               "bigrammi_distinti": len(filtered_pairs),
                               "base_bigrammi_distinti": "storico: flusso filtrato, anche non adiacenti",
                               "bigrammi_adiacenti_distinti": len(bi_stats),
                               "bigrammi_ripetuti_ritenuti": len(bi_out),
                               "livello_valutazione": "(a) corroborato per i conteggi; "
                                                     "(b) compatibile ma non provato per l'ipotesi 'formula'"},
                              n_words,
                              "sequenze di parole ripetute: i conteggi sono verificabili, "
                              "l'etichetta 'formula' resta un'ipotesi",
                              controllo_ku_ro=controllo, controllo_bigrammi_ku_ro=controllo_bi),
                           out, [])


def lacuna_analysis(db: Database, *, include_synthetic: bool = False,
                    top: int = 100) -> AlgorithmResult:
    """Algoritmo 17 (nuovo 2026-12-10). Analisi delle lacune.

    Metodo: unita' con utype='lacuna' (sign_ids vuoto) e token con
    ttype='lacuna' (sign_id nullo). Per tavoletta: n unita' lacuna, n token
    lacuna, quota lacune su unita' totali e su token totali della tavoletta.
    'Lacuna adiacente a quantita'' = unita' lacuna la cui unita' precedente
    o seguente (in ordine di seq) e' una quantita': il numerale puo' essere
    troncato e il totale della voce non e' calcolabile con certezza
    (algoritmo 1, flag 'lacuna_dopo_quantita'). Per sito: tavolette, unita'
    e token lacuna, quota sulle unita' totali del sito. Livello (a): sono
    conteggi sullo stato di conservazione registrato, non interpretazioni.
    """
    tabs, units, toks = _load(db, include_synthetic)
    per_tab: List[dict] = []
    per_site: Dict[str, dict] = {}
    tot_lac_units = tot_lac_toks = tot_units = tot_toks = 0
    tot_adj = 0
    for tid, tab in tabs.items():
        site = tab.get("site") or "?"
        us = sorted(units.get(tid, []), key=lambda x: x["seq"])
        ts = toks.get(tid, [])
        n_lac_u = sum(1 for u in us if u["utype"] == "lacuna")
        n_lac_t = sum(1 for t in ts if t["ttype"] == "lacuna" and t.get("sign_id") is None)
        n_adj = 0
        for i, u in enumerate(us):
            if u["utype"] != "lacuna":
                continue
            prev_q = i > 0 and us[i - 1]["utype"] == "quantita"
            next_q = i + 1 < len(us) and us[i + 1]["utype"] == "quantita"
            if prev_q or next_q:
                n_adj += 1
        tot_lac_units += n_lac_u
        tot_lac_toks += n_lac_t
        tot_units += len(us)
        tot_toks += len(ts)
        tot_adj += n_adj
        srow = per_site.setdefault(site, {"sito": site, "tavolette": 0, "tavolette_con_lacune": 0,
                                          "unita": 0, "unita_lacuna": 0, "token": 0, "token_lacuna": 0,
                                          "lacune_adiacenti_a_quantita": 0})
        srow["tavolette"] += 1
        srow["unita"] += len(us)
        srow["unita_lacuna"] += n_lac_u
        srow["token"] += len(ts)
        srow["token_lacuna"] += n_lac_t
        srow["lacune_adiacenti_a_quantita"] += n_adj
        if n_lac_u:
            srow["tavolette_con_lacune"] += 1
            per_tab.append({"tablet_id": tid, "display_id": tab.get("display_id") or tid, "sito": site,
                            "unita_totali": len(us), "token_totali": len(ts),
                            "unita_lacuna": n_lac_u, "token_lacuna": n_lac_t,
                            "quota_lacune_su_unita": round(n_lac_u / len(us), 4) if us else None,
                            "quota_lacune_su_token": round(n_lac_t / len(ts), 4) if ts else None,
                            "lacune_adiacenti_a_quantita": n_adj,
                            **ev({"formula": "quota = lacune / totale (unita' o token della tavoletta)",
                                  "unita_lacuna": n_lac_u, "token_lacuna": n_lac_t}, n_lac_u,
                                 "stato di conservazione registrato della tavoletta; "
                                 "una lacuna adiacente a una quantita' puo' troncare il numerale")})
    per_tab.sort(key=lambda d: (-d["unita_lacuna"], -d["quota_lacune_su_unita"], d["tablet_id"]))
    top_quota = sorted((d for d in per_tab if d["unita_totali"] >= 5),
                       key=lambda d: (-d["quota_lacune_su_unita"], -d["unita_lacuna"], d["tablet_id"]))[:10]
    top_abs = per_tab[:10]
    dist_site = []
    for site, srow in sorted(per_site.items(), key=lambda kv: (-kv[1]["tavolette"], kv[0])):
        dist_site.append({"sito": site, "tavolette": srow["tavolette"],
                          "tavolette_con_lacune": srow["tavolette_con_lacune"],
                          "unita_totali": srow["unita"], "unita_lacuna": srow["unita_lacuna"],
                          "quota_lacune_su_unita": round(srow["unita_lacuna"] / srow["unita"], 4) if srow["unita"] else None,
                          "token_totali": srow["token"], "token_lacuna": srow["token_lacuna"],
                          "quota_lacune_su_token": round(srow["token_lacuna"] / srow["token"], 4) if srow["token"] else None,
                          "lacune_adiacenti_a_quantita": srow["lacune_adiacenti_a_quantita"]})
    return AlgorithmResult("lacuna_analysis",
                           {"include_synthetic": include_synthetic, "top": top},
                           ev({"formula": "quota = lacune / totale per tavoletta e per sito",
                               "tavolette_totali": len(tabs),
                               "tavolette_con_lacune": len(per_tab),
                               "unita_lacuna_totali": tot_lac_units,
                               "token_lacuna_totali": tot_lac_toks,
                               "unita_totali": tot_units, "token_totali": tot_toks,
                               "quota_globale_su_unita": round(tot_lac_units / tot_units, 4) if tot_units else None,
                               "quota_globale_su_token": round(tot_lac_toks / tot_toks, 4) if tot_toks else None,
                               "lacune_adiacenti_a_quantita_totali": tot_adj,
                               "livello_valutazione": "(a) corroborato (conteggi sullo stato di conservazione registrato)"},
                              tot_lac_units,
                              "conteggi delle lacune: dove il testo e' perduto, nessun valore e' ricostruito",
                              top_per_quota_lacune=top_quota,
                              top_per_numero_assoluto=top_abs,
                              distribuzione_per_sito=dist_site),
                           per_tab[:top], [])


# =============================================================================
# 21. ESPRESSIONI SIMILI, ANCHE DANNEGGIATE (allineamento con lacune)
# Integrato 2026-12-11 dopo prova offline (ml/experiments_2026-12-11):
# 7 espressioni modello, 13 candidati vicini contro media 2,79 nel controllo
# casuale (200 mescolamenti dei segni, p empirico 0,005; sensibilità soglie
# in ml/experiments_2026-12-11/tool21_sensitivity.py). Cancello: elenco
# di candidati da verificare, mai scoperte automatiche. Il numero 14 resta
# assente (ex D6', rimosso per falsi positivi).
# =============================================================================


def _smith_waterman(a, b):
    """Allineamento locale segno per segno: uguale +2, diverso -1, salto -1.

    Restituisce (punteggio, segni modello allineati, segni candidato
    allineati, inizio/fine nel modello, inizio/fine nel candidato);
    "[...]" marca un salto. Deterministico, ispezionabile. Le posizioni
    servono a mostrare anche i segni fuori dal tratto migliore: senza,
    un ultimo segno diverso o mancante resterebbe nascosto.
    """
    H = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    best = (0, 0, 0)
    for i, x in enumerate(a, 1):
        for j, y in enumerate(b, 1):
            s = 2 if x == y else -1
            H[i][j] = max(0, H[i - 1][j - 1] + s, H[i - 1][j] - 1, H[i][j - 1] - 1)
            if H[i][j] > best[0]:
                best = (H[i][j], i, j)
    return _traceback(a, b, H, best)


def _traceback(a, b, H, best):
    # Ties: diagonal, then up, then left. Keep the first maximum.
    score, i, j = best
    end_a, end_b = i, j
    aa, bb = [], []
    while i > 0 and j > 0 and H[i][j] > 0:
        s = 2 if a[i - 1] == b[j - 1] else -1
        if H[i][j] == H[i - 1][j - 1] + s:
            aa.append(a[i - 1]); bb.append(b[j - 1]); i -= 1; j -= 1
        elif H[i][j] == H[i - 1][j] - 1:
            aa.append(a[i - 1]); bb.append("[...]"); i -= 1
        else:
            aa.append("[...]"); bb.append(b[j - 1]); j -= 1
    return score, list(reversed(aa)), list(reversed(bb)), (i, end_a), (j, end_b)


def _full_alignment_display(tpl, signs, aa, bb, span_a, span_b):
    """Confronto completo: tratto migliore più segni prima/dopo, appaiati.

    Il punteggio resta quello locale; la vista non nasconde differenze
    alle estremità (es. ultimo segno diverso o mancante).
    """
    def pair(left, right):
        out = []
        for k in range(max(len(left), len(right))):
            out.append((left[k] if k < len(left) else "[...]",
                        right[k] if k < len(right) else "[...]"))
        return out
    pairs = pair(tpl[:span_a[0]], signs[:span_b[0]])
    pairs += list(zip(aa, bb))
    pairs += pair(tpl[span_a[1]:], signs[span_b[1]:])
    return pairs


_SIMILAR_CODE_VERSION = None


def _similar_code_version():
    global _SIMILAR_CODE_VERSION
    if _SIMILAR_CODE_VERSION is None:
        try:
            digest = hashlib.sha256()
            from pathlib import Path
            for path in (__file__, Path(__file__).with_name("common.py")):
                with open(path, "rb") as fh:
                    digest.update(fh.read())
            _SIMILAR_CODE_VERSION = digest.hexdigest()
        except OSError:
            _SIMILAR_CODE_VERSION = "similar-expressions-v1"
    return _SIMILAR_CODE_VERSION


def similar_expressions(db: Database, *, threshold: float = 0.75, top: int = 50,
                        include_synthetic: bool = False) -> AlgorithmResult:
    """Wrapper con cache memoria+disco revisionata.

    Calcola una sola forma canonica top=500 per soglia/ambito e deriva
    qualunque top<=500 aggiornando solo parametri e candidati_mostrati:
    candidati, punteggi e ordine restano identici al calcolo diretto.
    """
    if not 0.5 <= float(threshold) <= 1.0:
        raise ValueError("threshold (somiglianza minima) tra 0,5 e 1,0")
    if not 1 <= int(top) <= 500:
        raise ValueError("top (quanti candidati mostrare) tra 1 e 500")
    params = {"threshold": float(threshold),
              "include_synthetic": bool(include_synthetic)}
    mem_key = (float(threshold), bool(include_synthetic),
               getattr(db, "revision", 0))
    epoch, mem = db.cache_generation("_similar_expressions")
    canonical = mem.get(mem_key)
    if canonical is None:
        cached = disk_cache_load(
            db, "similar-expressions", _similar_code_version(), params)
        if (isinstance(cached, dict)
                and cached.get("algoritmo") == "similar_expressions"
                and isinstance(cached.get("risultati"), list)):
            canonical = cached
        else:
            canonical = _similar_expressions_uncached(
                db, threshold=float(threshold), top=500,
                include_synthetic=bool(include_synthetic)).to_dict()
            disk_cache_store(
                db, "similar-expressions", _similar_code_version(), params,
                canonical, epoch=epoch)
        if db.snapshot_key() != epoch:
            raise RuntimeError("Corpus changed during alignment; retry")
        mem.clear()
        mem[mem_key] = canonical
    out = copy.deepcopy(canonical)
    out["parametri"]["top"] = int(top)
    out["risultati"] = out["risultati"][:int(top)]
    metric = out["evidenza"]["metrica_esatta"]
    metric["candidati_mostrati"] = min(metric["candidati_trovati"], int(top))
    return AlgorithmResult(out["algoritmo"], out["parametri"],
                           out["evidenza"], out["risultati"], out["avvisi"])


def extract_expressions(view):
    tabs, units = view.tablets, view.units
    words = []
    for tid, tab in tabs.items():
        us = units.get(tid, [])
        positions = defaultdict(list)
        for token in view.tokens.get(tid, ()):
            positions[token["unit_seq"]].append(token["sign_id"])
        for pos, u in enumerate(us):
            if u["utype"] == "parola":
                sids = tuple(_clean_sids(u.get("sign_ids")))
                if sids:
                    words.append({"tablet_id": tid, "sito": tab.get("site") or "?",
                                  "translit": u["translit"], "signs": sids,
                                  "complete": bool(u["complete"]),
                                  "seq": u["seq"], "provenance": tab["provenance"],
                                  "positions": positions[u["seq"]], "glyphs": u["glyphs"],
                                  "restored": bool(u["restored"]),
                                  "line": u.get("line"),
                                  "contesto_vicino": " ".join(
                                      x["translit"] for x in us[max(0, pos - 2):pos + 3])})
    return words


_MIN_OCCURRENCES = 3
_MIN_LENGTH = 4
_MIN_TABLETS = 3
_MAX_LENGTH_DELTA = 2


def _expression_source(word):
    # Keep the original slots separate from the historical compact scoring key.
    return {key: word[key] for key in (
        "tablet_id", "provenance", "seq", "line", "positions", "glyphs",
        "complete", "restored", "contesto_vicino")}


def _templates(words):
    freq: Counter = Counter(w["signs"] for w in words)
    tablets_of: Dict[tuple, set] = defaultdict(set)
    translit_of: Dict[tuple, str] = {}
    for w in words:
        tablets_of[w["signs"]].add(w["tablet_id"])
        translit_of.setdefault(w["signs"], w["translit"])
    templates = [s for s, c in freq.items()
                 if c >= _MIN_OCCURRENCES and len(s) >= _MIN_LENGTH and len(tablets_of[s]) >= _MIN_TABLETS]
    templates.sort(key=lambda s: (-freq[s], s))
    exact = sum(freq[tpl] for tpl in templates)
    # Raggruppa le occorrenze uguali sulla stessa tavoletta: il candidato
    # resta uno, ma conteggio, righe e contesto non vanno persi.
    grouped: Dict[tuple, dict] = {}
    for w in words:
        key = (w["tablet_id"], w["signs"], w["translit"], w["complete"])
        g = grouped.setdefault(key, {**w, "occorrenze": 0, "righe": [], "fonti": []})
        g["fonti"].append(_expression_source(w))
        g["occorrenze"] += 1
        if w["line"] is not None and w["line"] not in g["righe"]:
            g["righe"].append(w["line"])
    return freq, tablets_of, translit_of, templates, exact, grouped


def _rank_candidates(templates, grouped, threshold, freq, tablets_of, translit_of, incomplete):
    candidates = []
    for tpl in templates:
        for w in grouped.values():
            if w["signs"] == tpl or abs(len(w["signs"]) - len(tpl)) > _MAX_LENGTH_DELTA:
                continue
            score, aa, bb, span_a, span_b = _smith_waterman(tpl, w["signs"])
            normalized = score / (2 * len(tpl))
            if normalized < threshold:
                continue
            pairs = _full_alignment_display(tpl, w["signs"], aa, bb, span_a, span_b)
            confronto = [{"modello": x, "candidato": y,
                          "esito": ("uguale" if x == y else
                                    "mancante" if "[...]" in (x, y) else "diverso")}
                         for x, y in pairs]
            uguali = sum(c["esito"] == "uguale" for c in confronto)
            diversi = sum(c["esito"] == "diverso" for c in confronto)
            mancanti = sum(c["esito"] == "mancante" for c in confronto)
            lettura = (f"{uguali} segni uguali su {len(tpl)} del modello"
                       + (f", {diversi} diverso/i" if diversi else "")
                       + (f", {mancanti} mancante/i o in più" if mancanti else "")
                       + ". Il punteggio premia il tratto uguale più lungo.")
            candidates.append({
                "espressione_modello": translit_of.get(tpl),
                "segni_modello": "-".join(tpl),
                "modello_occorrenze": freq[tpl],
                "modello_incomplete": incomplete[tpl],
                "modello_tavolette": len(tablets_of[tpl]),
                "modello_base_piccola": freq[tpl] <= 3,
                "candidato": w["translit"],
                "segni_candidato": "-".join(w["signs"]),
                "tavoletta_candidato": w["tablet_id"],
                "sito_candidato": w["sito"],
                "riga_candidato": w["line"],
                "righe_candidato": w["righe"],
                "occorrenze_candidato_su_tavoletta": w["occorrenze"],
                "contesto_vicino": w["contesto_vicino"],
                "candidato_completo": w["complete"],
                "fonti_candidato": w["fonti"],
                "punteggio": score,
                "somiglianza": round(normalized, 4),
                "forza_candidato": ("più solido" if normalized >= 0.8
                                    else "da guardare con più cautela"),
                "segni_uguali": uguali, "segni_diversi": diversi,
                "segni_mancanti_o_in_piu": mancanti,
                "lettura_semplice": lettura,
                "allineamento_modello": [x for x, _ in pairs],
                "allineamento_candidato": [y for _, y in pairs],
                "confronto_segno_per_segno": confronto,
                **ev({"formula": "somiglianza = punteggio allineamento / (2 x segni del modello)",
                      "punteggio": score, "somiglianza": round(normalized, 4),
                      "soglia": threshold},
                     freq[tpl],
                     "candidato da verificare a mano: la somiglianza non prova "
                     "che sia la stessa espressione")})
    candidates.sort(key=lambda d: (-d["somiglianza"], d["segni_modello"],
                                   d["tavoletta_candidato"], d["segni_candidato"],
                                   d["candidato"]))
    return candidates


def _historical_control(words, templates, threshold, include_synthetic):
    # Controllo casuale ricalcolato offline per le soglie provate
    # (200 mescolamenti, seme fisso; tool21_sensitivity.py). Vale solo
    # per il corpus reale dichiarato. I conteggi sono solo un controllo
    # di compatibilita': mancano manifest originale e script di replica.
    _controlli = {0.6: (24, 13.09, 0.005), 0.7: (14, 4.22, 0.005),
                  0.75: (13, 2.79, 0.005), 0.8: (10, 0.92, 0.005),
                  0.9: (0, 0.0, 1.0)}
    _dimensioni_compatibili = (not include_synthetic and len(words) == 1326
                          and len(templates) == 7)
    _valori = _controlli.get(float(threshold))
    controllo = {
        "spiegazione_semplice": "Per capire se questi candidati possono nascere per caso, "
                                "nella prova offline i segni delle parole sono stati mescolati "
                                "200 volte per ogni soglia provata.",
        "nota_tecnica": "controllo casuale per permutazione dei segni entro parola, "
                        "modelli reali fissi, seme 20261211, "
                        "ml/experiments_2026-12-11/tool21_sensitivity.py",
        "soglie_provate": {str(k): {"candidati_veri": v[0],
                                    "media_controllo_casuale": v[1],
                                    "p_empirico": v[2]}
                           for k, v in _controlli.items()},
        # Legacy boolean means verified applicability, not a matching size.
        "applicabile_a_questa_soglia": False,
        "applicabilita": ("non_verificata" if _valori and _dimensioni_compatibili
                          else "non_applicabile"),
        "esperimento_ricostruibile": False,
        "origine": "controllo_storico_offline",
    }
    if _valori and _dimensioni_compatibili:
        controllo.update({"candidati_veri_a_questa_soglia": _valori[0],
                          "media_controllo_casuale": _valori[1],
                          "p_empirico": _valori[2]})
        controllo["spiegazione_semplice"] += (
            f" Nella prova storica a questa soglia: {_valori[0]} candidati, "
            f"media casuale {_valori[1]}. Applicabilità ai dati correnti non verificata.")
    else:
        controllo["avviso"] = ("Il controllo casuale dichiarato vale per il corpus "
                               "reale (1.326 parole, 7 modelli, senza tavolette di prova) "
                               "e per le soglie 0,6 / 0,7 / 0,75 / 0,8 / 0,9: "
                               "per questa richiesta non si applica.")
    return controllo


def alignment_evidence(db, *, threshold=0.75, top=50, include_synthetic=False):
    """Audit companion. Historical control eligibility is not proof of replication."""
    view = read_view(db, analysis_scope(include_synthetic))
    words = extract_expressions(view)
    result = _similar_expressions_uncached(db, threshold=threshold, top=top,
                                          include_synthetic=include_synthetic, view=view)
    control = result.evidenza["controllo_casuale"]
    source = [(tid, dict(tab), [dict(u) for u in view.units.get(tid, ())],
               [dict(t) for t in view.tokens.get(tid, ())])
              for tid, tab in view.tablets.items()]
    config = {**result.parametri, "occurrences_sha256": digest(words),
              "template_min_occurrences": _MIN_OCCURRENCES, "min_length": _MIN_LENGTH,
              "min_tablets": _MIN_TABLETS,
              "max_length_difference": _MAX_LENGTH_DELTA, "scores": [2, -1, -1],
              "control_seed": 20261211, "permutations": 200,
              "control_thresholds": list(control["soglie_provate"]),
              "control_sha256": digest(control), "original_control_input_verified": False,
              "result_sha256": digest(result.to_dict())}
    run = RunProvenance("similar_expressions", view.scope, digest(source), config,
                        "1:" + _similar_code_version())
    return EvidenceEnvelope(run, "approximate-candidates", result)


def _similar_expressions_uncached(db: Database, *, threshold: float = 0.75, top: int = 50,
                        include_synthetic: bool = False, view=None) -> AlgorithmResult:
    """Algoritmo 21. Espressioni simili, anche danneggiate.

    In parole semplici: prende le espressioni lunghe che si ripetono
    (almeno 4 segni, almeno 3 volte, in almeno 3 tavolette) e cerca parole
    quasi uguali, anche incomplete o con un segno diverso. Ogni candidato
    mostra il confronto segno per segno. Sono candidati da verificare a
    mano, non scoperte automatiche: la somiglianza non prova che sia la
    stessa espressione. Nota tecnica: allineamento locale Smith-Waterman,
    punteggio normalizzato sul modello; soglia predefinita 0,75, quella
    della prova offline con controllo casuale (13 candidati contro media
    2,79 su 200 mescolamenti, p empirico 0,005). Livello (a) punteggi e conteggi, (b) ipotesi
    che il candidato sia una variante della stessa espressione.
    """
    if not 0.5 <= float(threshold) <= 1.0:
        raise ValueError("threshold (somiglianza minima) tra 0,5 e 1,0")
    if not 1 <= int(top) <= 500:
        raise ValueError("top (quanti candidati mostrare) tra 1 e 500")
    view = view or read_view(db, analysis_scope(include_synthetic))
    words = extract_expressions(view)
    freq, tablets_of, translit_of, templates, exact, grouped = _templates(words)
    contributors = {tpl: [] for tpl in templates}
    for word in words:
        if word["signs"] in contributors:
            contributors[word["signs"]].append(_expression_source(word))
    incomplete = {tpl: sum(not item["complete"] for item in items)
                  for tpl, items in contributors.items()}
    candidates = _rank_candidates(templates, grouped, threshold, freq, tablets_of, translit_of, incomplete)
    controllo = _historical_control(words, templates, threshold, include_synthetic)
    return AlgorithmResult(
        "similar_expressions",
        {"threshold": float(threshold), "top": int(top),
         "include_synthetic": include_synthetic},
        ev({"formula": "somiglianza = punteggio allineamento locale / (2 x segni del modello)",
            "parole_esaminate": len(words),
            "espressioni_modello": len(templates),
            "occorrenze_esatte_modelli": exact,
            "candidati_trovati": len(candidates),
            "candidati_mostrati": min(len(candidates), int(top)),
            "soglia_somiglianza": float(threshold),
            "livello_valutazione": "(a) corroborato per punteggi e conteggi; "
                                   "(b) compatibile ma non provato per l'ipotesi "
                                   "'variante della stessa espressione'"},
           len(words),
           "elenco di candidati simili da verificare a mano, anche danneggiati; "
           "non scoperte automatiche e nessuna lettura nuova",
           espressioni_modello_elenco=[
               {"espressione": translit_of.get(s), "segni": "-".join(s),
                "occorrenze": freq[s], "tavolette": len(tablets_of[s]),
                "incomplete": incomplete[s], "fonti": contributors[s]}
               for s in templates],
           controllo_casuale=controllo),
        candidates[:int(top)],
        ["Attenzione: sono candidati da verificare, non scoperte automatiche. "
         "Una parola simile puo' essere un nome diverso o una coincidenza.",
         "Punteggio sui soli ID noti: le posizioni ignote (null) restano nelle fonti, anche dei modelli.",
         "Il dato 'incompleto' non dice dove manca il pezzo: il confronto gestisce "
         "bene le parole troncate alla fine, non prova lacune interne."])
