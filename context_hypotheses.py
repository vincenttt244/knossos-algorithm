#!/usr/bin/env python3
"""Ipotesi sul contesto dei simboli, con cancello dichiarato prima.

Un'ipotesi qui NON e' un significato o una traduzione. E' solo un
pattern osservabile: dove un segno o una parola compare, con cosa,
prima/dopo cosa, in quale sito o tipo di oggetto.

Cancello dichiarato prima dell'enumerazione (2026-12-12):
- segno in parola o segno da solo: almeno 20 occorrenze nel corpus;
- parola completa: almeno 8 occorrenze;
- contesto presente almeno 5 volte con l'entita';
- differenza di quota almeno 15 punti percentuali e rapporto di
  probabilita' (odds ratio) almeno 2, oppure al massimo 0,5;
- q FDR (Benjamini-Hochberg su TUTTI i confronti eleggibili) < 0,05;
- stessa direzione nelle due meta' del corpus divise per tavoletta,
  con differenza almeno 5 punti in ciascuna meta';
- intervallo bootstrap per tavoletta (200 repliche) che esclude 0.
Solo chi supera tutto viene mostrato come ipotesi forte compatibile
livello (b). Il resto e' debole (b) con cautela o (c) non supportato
e resta archiviato nell'esperimento, non nella pagina.

Etichetta descrittiva di stabilita' aggiunta il 2026-12-13, senza
eliminare ipotesi: stabilita' alta solo se la replicazione nelle due
meta' avviene in almeno 190 divisioni deterministiche su 200 e se
nessuna singola tavoletta e nessun sito diverso da HT (escluso il
sito che e' esso stesso il contesto) fa perdere l'effetto pieno
(differenza almeno 15 punti e odds ratio almeno 2 oppure al massimo
0,5). Altrimenti: cautela. Avviso separato di supporto concentrato
se i casi di supporto sono in un solo sito oppure almeno l'80% e'
in un sito. La soglia 190/200 e' stata fissata dopo l'esperimento
di stabilita': descrive, non conferma in modo indipendente.
"""
from __future__ import annotations

import hashlib
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType
import json
import math
import random
import re
from collections import Counter, defaultdict

GATE = {
    "min_sign_occurrences": 20,
    "min_word_occurrences": 8,
    "min_context_with_entity": 5,
    "min_abs_diff": 0.15,
    "min_odds_ratio": 2.0,
    "max_q_fdr": 0.05,
    "split_min_abs_diff": 0.05,
    "bootstrap_replicates": 200,
}

STABILITY_GATE = {
    "split_half_divisions": 200,
    "split_half_min_replications": 190,
    "split_half_min_abs_diff": GATE["split_min_abs_diff"],
    "full_effect_min_abs_diff": GATE["min_abs_diff"],
    "full_effect_min_odds_ratio": GATE["min_odds_ratio"],
    "concentrated_support_min_share": 0.80,
    "data_etichetta": "2026-12-13",
}

GOODS = {"VIN": ("il vino", "wine"), "GRA": ("il grano", "grain"),
         "OLE": ("l'olio", "oil"), "OLIV": ("le olive", "olives"),
         "VIR": ("una persona", "a person")}

CONTEXT_LABELS = {
    "next_quantita": ("subito prima di una quantità", "right before a quantity"),
    "prev_quantita": ("subito dopo una quantità", "right after a quantity"),
    "next_logogramma": ("subito prima di un segno di merce o persona",
                        "right before a goods or person sign"),
    "prev_logogramma": ("subito dopo un segno di merce o persona",
                        "right after a goods or person sign"),
    "next_lacuna": ("subito prima di una parte mancante", "right before a missing part"),
    "prev_lacuna": ("subito dopo una parte mancante", "right after a missing part"),
    "next_parola": ("subito prima di un'altra parola", "right before another word"),
    "prev_parola": ("subito dopo un'altra parola", "right after another word"),
    "line_has_quantita": ("su una riga con una quantità", "on a line with a quantity"),
    "line_has_logogramma": ("su una riga con un segno di merce o persona",
                            "on a line with a goods or person sign"),
    "line_has_lacuna": ("su una riga con una parte mancante",
                        "on a line with a missing part"),
    "line_has_ku-ro": ("su una riga con la parola del totale ku-ro",
                       "on a line with the total word ku-ro"),
    "tablet_has_ku-ro": ("su una tavoletta con un totale ku-ro",
                         "on a tablet with a ku-ro total"),
    "tablet_has_lacuna": ("su una tavoletta con parti mancanti",
                          "on a tablet with missing parts"),
    "header": ("nella parte iniziale della tavoletta", "in the opening part of the tablet"),
    "line_start": ("all'inizio della riga", "at the start of the line"),
    "line_end": ("alla fine della riga", "at the end of the line"),
}
SITE_NAMES = {"HT": "Haghia Triada", "KH": "Khania", "KN": "Knossos",
              "PH": "Phaistos", "ZA": "Zakros", "MA": "Malia"}


def _object_type(tablet_id: str) -> str:
    m = re.search(r"[A-Z]+([A-Z][a-z])", tablet_id or "")
    return m.group(1) if m else "tablet"


def context_label(context: str, lang: str = "it") -> str:
    idx = 0 if lang == "it" else 1
    if context in CONTEXT_LABELS:
        return CONTEXT_LABELS[context][idx]
    unit_names = {"quantita": ("una quantità", "a quantity"),
                  "logogramma": ("un segno di merce o persona", "a goods or person sign"),
                  "lacuna": ("una parte mancante", "a missing part"),
                  "parola": ("un'altra parola", "another word"),
                  "divisore": ("un separatore", "a separator"),
                  "segno_singolo": ("un segno da solo", "a standalone sign"),
                  "segno_isolato": ("un segno da solo", "a standalone sign"),
                  "sigla_acrofonica": ("una sigla", "an abbreviation sign"),
                  "non_classificato": ("una parte non riconosciuta", "an unrecognised part")}
    for prefix, phrase in (("next_", ("subito prima di ", "right before ")),
                           ("prev_", ("subito dopo ", "right after ")),
                           ("line_has_", ("su una riga con ", "on a line with "))):
        if context.startswith(prefix) and context[len(prefix):] in unit_names:
            return phrase[idx] + unit_names[context[len(prefix):]][idx]
    if context.startswith("line_commodity_"):
        gloss = context.rsplit("_", 1)[1]
        name = GOODS.get(gloss, (gloss, gloss))[idx]
        return (f"su una riga con {name}" if lang == "it"
                else f"on a line with {name}")
    if context.startswith("site_"):
        site = context[5:]
        name = SITE_NAMES.get(site, site)
        return f"a {name} ({site})" if lang == "it" else f"at {name} ({site})"
    if context.startswith("object_"):
        code = context[7:]
        if code == "tablet":
            return "su una tavoletta" if lang == "it" else "on a tablet"
        return (f"su un oggetto di tipo {code}" if lang == "it"
                else f"on an object of type {code}")
    if context.startswith("cooccur_word_"):
        word = context[len("cooccur_word_"):]
        return (f"su una riga con la parola {word}" if lang == "it"
                else f"on a line with the word {word}")
    if context.startswith("cooccur_sign_"):
        label = context[len("cooccur_sign_"):]
        return (f"su una riga con il segno letto «{label}»" if lang == "it"
                else f"on a line with the sign read '{label}'")
    return context


def _occurrences(db):
    """Occorrenze confrontabili, solo corpus principale.

    Tre universi separati, mai mescolati: parole complete, segni dentro
    parole, segni da soli. Mescolarli creerebbe pattern finti dovuti
    solo al tipo di oggetto (per esempio rondelle con un segno solo).
    """
    from database import PROV_CORPUS
    con = db.con
    tablets = {r[0]: {"site": r[1]} for r in con.execute(
        "SELECT id, site FROM tablets WHERE provenance=?", (PROV_CORPUS,))}
    units = defaultdict(list)
    for row in con.execute(
            "SELECT u.tablet_id,u.seq,u.line,u.utype,u.glyphs,u.translit,"
            "u.sign_ids,u.left,u.right,u.in_header,u.complete FROM units u "
            "JOIN tablets t ON t.id=u.tablet_id WHERE t.provenance=? "
            "ORDER BY u.tablet_id,u.seq", (PROV_CORPUS,)):
        units[row[0]].append({
            "tablet_id": row[0], "seq": row[1], "line": row[2],
            "utype": row[3], "glyphs": row[4], "translit": row[5],
            "sign_ids": row[6], "left": row[7], "right": row[8],
            "in_header": row[9], "complete": row[10]})
    occ = []
    for tid, us in units.items():
        site = tablets[tid]["site"]
        lines = defaultdict(list)
        for u in us:
            lines[u["line"]].append(u)
        tablet_ctx = set()
        if any(u["translit"] == "ku-ro" for u in us):
            tablet_ctx.add("tablet_has_ku-ro")
        if any(u["utype"] == "lacuna" for u in us):
            tablet_ctx.add("tablet_has_lacuna")
        for i, u in enumerate(us):
            ctx = set(tablet_ctx)
            prev = us[i - 1] if i else None
            nxt = us[i + 1] if i + 1 < len(us) else None
            if prev:
                ctx.add("prev_" + prev["utype"])
            if nxt:
                ctx.add("next_" + nxt["utype"])
            if u["left"] == "line_start":
                ctx.add("line_start")
            if u["right"] == "line_end":
                ctx.add("line_end")
            if u["in_header"]:
                ctx.add("header")
            for v in lines[u["line"]]:
                if v["seq"] == u["seq"]:
                    continue
                ctx.add("line_has_" + v["utype"])
                if v["utype"] == "logogramma" and v["translit"]:
                    ctx.add("line_commodity_" + v["translit"])
                if v["translit"] == "ku-ro":
                    ctx.add("line_has_ku-ro")
                if v["utype"] == "parola" and v["complete"] and v["translit"]:
                    ctx.add("cooccur_word_" + v["translit"])
                if v["utype"] in ("parola", "segno_singolo", "segno_isolato") \
                        and v["sign_ids"]:
                    parts = (v["translit"] or "").split("-")
                    for pos, sid in enumerate(v["sign_ids"].split()):
                        label = parts[pos] if pos < len(parts) else sid
                        ctx.add("cooccur_sign_" + label)
            ctx.add("site_" + str(site))
            ctx.add("object_" + _object_type(tid))
            base = {"tablet_id": tid, "site": site, "line": u["line"],
                    "unit_seq": u["seq"], "contexts": ctx}
            if u["utype"] == "parola" and u["complete"] and u["translit"]:
                occ.append({**base, "kind": "word", "entity": u["translit"],
                            "label": u["translit"], "glyph": u["glyphs"]})
            if u["sign_ids"] and u["utype"] in (
                    "parola", "segno_singolo", "segno_isolato",
                    "sigla_acrofonica"):
                sids = u["sign_ids"].split()
                parts = (u["translit"] or "").split("-")
                glyphs = list(u["glyphs"] or "")
                for pos, sid in enumerate(sids):
                    label = parts[pos] if pos < len(parts) else sid
                    kind = "sign_in_word" if u["utype"] == "parola" \
                        else "isolated_sign"
                    occ.append({**base, "kind": kind, "entity": sid,
                                "label": label,
                                "glyph": glyphs[pos] if pos < len(glyphs)
                                else u["glyphs"]})
    return occ


def _hypergeom_tail(a, b, c, d, greater=True):
    n_pop, successes, draws = a + b + c + d, a + c, a + b
    lgamma = math.lgamma
    # Costanti calcolate una sola volta; ordine delle operazioni invariato,
    # quindi valori p identici alla formulazione precedente.
    lg_successes = lgamma(successes + 1)
    lg_failures = lgamma(n_pop - successes + 1)
    lg_population = lgamma(n_pop + 1)
    lg_draws = lgamma(draws + 1)
    lg_not_drawn = lgamma(n_pop - draws + 1)
    def logp(x):
        return (lg_successes - lgamma(x + 1)
                - lgamma(successes - x + 1)
                + lg_failures
                - lgamma(draws - x + 1)
                - lgamma(n_pop - successes - draws + x + 1)
                - lg_population + lg_draws
                + lg_not_drawn)
    if greater:
        xs = range(a, min(successes, draws) + 1)
    else:
        xs = range(max(0, draws - (n_pop - successes)), a + 1)
    return min(1.0, sum(math.exp(logp(x)) for x in xs))


def _wilson(a, n, z=1.959964):
    if not n:
        return (None, None)
    p = a / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


@lru_cache(maxsize=4096)
def _split_half(tablet_id):
    return hashlib.md5(tablet_id.encode()).digest()[0] % 2


def _diff(occs, entity, context):
    mine_n = mine_context = other_n = other_context = 0
    for o in occs:
        if o["entity"] == entity:
            mine_n += 1
            mine_context += context in o["contexts"]
        else:
            other_n += 1
            other_context += context in o["contexts"]
    if not mine_n or not other_n:
        return None
    return mine_context / mine_n - other_context / other_n


def _bootstrap_ci(occs, entity, context, replicates=500, seed=20261212):
    by_tablet = defaultdict(lambda: [0, 0, 0, 0])  # a,n_entity,c,n_other
    for o in occs:
        row = by_tablet[o["tablet_id"]]
        if o["entity"] == entity:
            row[1] += 1
            row[0] += context in o["contexts"]
        else:
            row[3] += 1
            row[2] += context in o["contexts"]
    # Bootstrap per tavoletta con pesi di Poisson per pattern aggregato:
    # equivalente asintotico al ricampionamento delle tavolette, molto
    # piu' rapido e con seme fisso riproducibile.
    patterns = Counter(tuple(r) for r in by_tablet.values())
    rng = random.Random(seed)
    random_value = rng.random
    gauss = rng.gauss
    # Poisson inline con la stessa sequenza di chiamate RNG e la stessa
    # aritmetica: intervalli bootstrap identici, solo meno overhead.
    prepared = [
        (r, weight, math.exp(-weight) if weight <= 30 else None,
         math.sqrt(weight) if weight > 30 else None)
        for r, weight in patterns.items()
    ]
    diffs = []
    for _ in range(replicates):
        a = n = c = m = 0
        for r, weight, limit, sigma in prepared:
            if weight > 30:
                k = max(0, round(gauss(weight, sigma)))
            else:
                k = 0; prod = 1.0
                while prod > limit:
                    k += 1; prod *= random_value()
                k -= 1
            a += k * r[0]; n += k * r[1]; c += k * r[2]; m += k * r[3]
        if n and m:
            diffs.append(a / n - c / m)
    diffs.sort()
    if not diffs:
        return (None, None)
    return (diffs[int(0.025 * len(diffs))],
            diffs[min(len(diffs) - 1, int(0.975 * len(diffs)))])


def _full_effect(a, n, context_total, universe_n):
    """Effetto pieno: differenza e odds ratio oltre le soglie del cancello."""
    if n <= 0 or universe_n - n <= 0:
        return False
    b, c = n - a, context_total - a
    d = universe_n - n - c
    if min(a, b, c, d) < 0:
        return False
    diff = a / n - c / (universe_n - n)
    odds = ((a + 0.5) * (d + 0.5)) / ((b + 0.5) * (c + 0.5))
    return (abs(diff) >= STABILITY_GATE["full_effect_min_abs_diff"]
            and (odds >= STABILITY_GATE["full_effect_min_odds_ratio"]
                 or odds <= 1 / STABILITY_GATE["full_effect_min_odds_ratio"]))


def _add_stability(chosen, by_kind):
    """Aggiunge etichette di stabilita' alle sole ipotesi forti scelte.

    Calcolo interamente in Python e deterministico: la divisione in
    due meta' per il seme s assegna ogni tavoletta secondo il primo
    byte di SHA-256("s:codice_tavoletta"). Il risultato resta nella
    cache di brute_force_context_hypotheses, la cui chiave contiene
    percorso e revisione del database.
    """
    divisions = STABILITY_GATE["split_half_divisions"]
    all_tablets = sorted({o["tablet_id"] for occs in by_kind.values()
                          for o in occs})
    assignments = [
        {tid: hashlib.sha256(f"{seed}:{tid}".encode()).digest()[0] % 2
         for tid in all_tablets}
        for seed in range(divisions)]

    kind_data = {}
    for kind, occs in by_kind.items():
        tablets = sorted({o["tablet_id"] for o in occs})
        index = {tid: i for i, tid in enumerate(tablets)}
        totals = [0] * len(tablets)
        context_counts = defaultdict(dict)
        site_totals = Counter()
        site_context = defaultdict(Counter)
        for o in occs:
            i = index[o["tablet_id"]]
            totals[i] += 1
            site_totals[o["site"]] += 1
            for context in o["contexts"]:
                counts = context_counts[context]
                counts[i] = counts.get(i, 0) + 1
                site_context[context][o["site"]] += 1
        contexts = {h["context"] for h in chosen if h["kind"] == kind}
        # Bit allineati agli indici di questo universo: somme intere identiche,
        # senza lookup per codice tavoletta in ogni divisione/contesto.
        tablet_bits = [[bits[tid] for tid in tablets] for bits in assignments]
        half_totals = []
        half_context = {context: [] for context in contexts}
        sparse_contexts = {
            context: list(context_counts[context].items())
            for context in contexts
        }
        for bits in tablet_bits:
            half_totals.append(sum(
                total for total, bit in zip(totals, bits) if bit == 0))
            for context in contexts:
                half_context[context].append(sum(
                    count for i, count in sparse_contexts[context]
                    if bits[i] == 0))
        kind_data[kind] = {
            "tablets": tablets, "totals": totals, "index": index,
            "tablet_bits": tablet_bits,
            "context_counts": context_counts,
            "site_totals": site_totals, "site_context": site_context,
            "half_totals": half_totals, "half_context": half_context,
        }

    for h in chosen:
        occs = by_kind[h["kind"]]
        data = kind_data[h["kind"]]
        entity_context_by_tablet = Counter()
        entity_by_tablet = Counter()
        support_by_site = Counter()
        entity_by_site = Counter()
        support_tablets = set()
        for o in occs:
            if o["entity"] != h["entity"]:
                continue
            entity_by_tablet[o["tablet_id"]] += 1
            entity_by_site[o["site"]] += 1
            if h["context"] in o["contexts"]:
                entity_context_by_tablet[o["tablet_id"]] += 1
                support_by_site[o["site"]] += 1
                support_tablets.add(o["tablet_id"])

        entity_context_items = [
            (data["index"][tid], v)
            for tid, v in entity_context_by_tablet.items()
        ]
        entity_items = [
            (data["index"][tid], v) for tid, v in entity_by_tablet.items()
        ]
        replications = 0
        for seed, bits in enumerate(data["tablet_bits"]):
            a0 = sum(v for i, v in entity_context_items if bits[i] == 0)
            n0 = sum(v for i, v in entity_items if bits[i] == 0)
            a1, n1 = h["a"] - a0, h["n"] - n0
            c0 = data["half_context"][h["context"]][seed]
            total0 = data["half_totals"][seed]
            c1 = h["context_total"] - c0
            total1 = h["universe_n"] - total0
            if not n0 or not n1 or total0 - n0 <= 0 or total1 - n1 <= 0:
                continue
            diff0 = a0 / n0 - (c0 - a0) / (total0 - n0)
            diff1 = a1 / n1 - (c1 - a1) / (total1 - n1)
            if (diff0 * h["diff"] > 0 and diff1 * h["diff"] > 0
                    and abs(diff0) >= STABILITY_GATE["split_half_min_abs_diff"]
                    and abs(diff1) >= STABILITY_GATE["split_half_min_abs_diff"]):
                replications += 1

        context_by_tablet = data["context_counts"][h["context"]]
        single_tablet_decisive = any(
            not _full_effect(
                h["a"] - entity_context_by_tablet.get(tid, 0),
                h["n"] - entity_by_tablet.get(tid, 0),
                h["context_total"] - context_by_tablet.get(i, 0),
                h["universe_n"] - data["totals"][i])
            for i, tid in enumerate(data["tablets"]))

        decisive_sites = []
        context_site = (h["context"][5:]
                        if h["context"].startswith("site_") else None)
        for site, site_total in sorted(data["site_totals"].items()):
            if site == "HT" or site == context_site:
                continue
            if not _full_effect(
                    h["a"] - support_by_site.get(site, 0),
                    h["n"] - entity_by_site.get(site, 0),
                    h["context_total"]
                    - data["site_context"][h["context"]].get(site, 0),
                    h["universe_n"] - site_total):
                decisive_sites.append(site)

        support_total = sum(support_by_site.values())
        max_site, max_cases = (max(support_by_site.items(),
                                   key=lambda item: (item[1], item[0]))
                               if support_by_site else (None, 0))
        max_share = max_cases / support_total if support_total else 0.0
        concentrated = (
            len(support_by_site) <= 1
            or max_share >= STABILITY_GATE["concentrated_support_min_share"])
        high = (
            replications >= STABILITY_GATE["split_half_min_replications"]
            and not single_tablet_decisive
            and not decisive_sites)
        h["stabilita"] = {
            "etichetta": "alta" if high else "cautela",
            "split_half_replicazioni": replications,
            "split_half_divisioni": divisions,
            "split_half_soglia": STABILITY_GATE["split_half_min_replications"],
            "singola_tavoletta_decisiva": single_tablet_decisive,
            "sito_non_ht_decisivo": bool(decisive_sites),
            "siti_non_ht_decisivi": decisive_sites,
            "supporto_tavolette": len(support_tablets),
            "supporto_siti": len(support_by_site),
            "quota_massima_sito": round(max_share, 4),
            "sito_quota_massima": max_site,
            "supporto_concentrato": concentrated,
        }
        h["stabilita_etichetta"] = h["stabilita"]["etichetta"]
        h["supporto_concentrato"] = concentrated

    return {
        "criteri": dict(STABILITY_GATE),
        "alta": sum(h["stabilita_etichetta"] == "alta" for h in chosen),
        "cautela": sum(h["stabilita_etichetta"] == "cautela" for h in chosen),
        "supporto_concentrato": sum(h["supporto_concentrato"] for h in chosen),
        "nota": (
            "Etichetta descrittiva di stabilita' interna, non conferma "
            "indipendente e non eliminazione: le ipotesi restano tutte "
            "livello (b). La soglia 190/200 e' stata fissata dopo "
            "l'esperimento del 2026-12-13. Supporto concentrato: un "
            "solo sito oppure almeno l'80% dei casi di supporto in un "
            "sito; puo' coesistere con stabilita' alta."),
    }


def _category(context):
    for prefix in ("next_", "prev_", "line_commodity_", "line_has_",
                   "tablet_has_", "site_", "object_", "cooccur_word_",
                   "cooccur_sign_"):
        if context.startswith(prefix):
            return prefix.rstrip("_")
    return context


_CONTEXT_CODE_VERSION = None


def _context_code_version():
    global _CONTEXT_CODE_VERSION
    if _CONTEXT_CODE_VERSION is None:
        try:
            with open(__file__, "rb") as fh:
                _CONTEXT_CODE_VERSION = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            _CONTEXT_CODE_VERSION = json.dumps(
                {"gate": GATE, "stability": STABILITY_GATE}, sort_keys=True)
    return _CONTEXT_CODE_VERSION


def brute_force_context_hypotheses(db, *, bootstrap=True):
    """Enumerazione completa. Ritorna (ipotesi_forti, tutti_i_test, meta).

    Cache disco revisionata dal contenuto del DB e dall'hash di questo
    file: a corpus/codice invariati evita bootstrap e stabilita' a ogni
    processo; qualunque scrittura nel DB invalida automaticamente.
    """
    return deepcopy(_cached_contexts(db, bootstrap=bootstrap))


def _cached_contexts(db, *, bootstrap):
    """Private cache; never hand its mutable rows to a caller."""
    epoch, cache = db.cache_generation("context_hypotheses")
    cache_key = (epoch, bootstrap)
    hit = cache.get(cache_key)
    if hit is not None:
        return hit
    from database import disk_cache_load, disk_cache_store
    disk_params = {"bootstrap": bool(bootstrap)}
    cached = disk_cache_load(
        db, "context-hypotheses", _context_code_version(), disk_params)
    if db.snapshot_key() != epoch:
        raise RuntimeError("Corpus changed during cache lookup; retry")
    if (isinstance(cached, dict)
            and isinstance(cached.get("chosen"), list)
            and isinstance(cached.get("tests"), list)
            and isinstance(cached.get("meta"), dict)):
        result = (cached["chosen"], cached["tests"], cached["meta"])
        cache.clear()
        cache[cache_key] = result
        return result
    table = OccurrenceTable.read(db)
    chosen, tests, meta = test_contexts(table, bootstrap=bootstrap)
    if db.snapshot_key() != epoch:
        raise RuntimeError("Corpus changed during context analysis; retry")
    result = (chosen, tests, meta)
    disk_cache_store(
        db, "context-hypotheses", _context_code_version(), disk_params,
        {"chosen": chosen, "tests": tests, "meta": meta}, epoch=epoch)
    cache.clear()
    cache[cache_key] = result
    return result


@dataclass(frozen=True)
class OccurrenceTable:
    universes: MappingProxyType

    @classmethod
    def read(cls, db):
        groups = {k: [] for k in ("word", "sign_in_word", "isolated_sign")}
        for o in _occurrences(db):
            # Freeze existing encounter order: stable ties depend on it.
            groups[o["kind"]].append(MappingProxyType({**o, "contexts": tuple(o["contexts"])}))
        return cls(MappingProxyType({k: tuple(v) for k, v in groups.items()}))


@dataclass(frozen=True)
class ContingencyCounts:
    joint: int
    entity: int
    context: int
    universe: int

    def cells(self):
        a = self.joint
        c = self.context - a
        return a, self.entity - a, c, self.universe - self.entity - c


@dataclass(frozen=True)
class ContextGate:
    min_word: int = GATE["min_word_occurrences"]
    min_sign: int = GATE["min_sign_occurrences"]
    min_joint: int = GATE["min_context_with_entity"]
    min_effect: float = GATE["min_abs_diff"]
    min_odds: float = GATE["min_odds_ratio"]
    max_q: float = GATE["max_q_fdr"]
    split_effect: float = GATE["split_min_abs_diff"]
    replicates: int = GATE["bootstrap_replicates"]
    min_context: int = 20
    per_entity: int = 3
    bootstrap_seed: int = 20261212
    digits: int = 4
    odds_digits: int = 3

    def eligible(self, kind, entity, label, context, total, size):
        if not self.min_context <= total <= size - self.min_context:
            return False
        if entity in ("ku-ro", "po-to-ku-ro") and ("quantita" in context or "ku-ro" in context):
            return False
        if kind == "sign_in_word" and label in ("ku", "ro") and "ku-ro" in context:
            return False
        return context != "cooccur_word_" + entity and (
            kind == "word" or context != "cooccur_sign_" + label)

    def passes(self, row):
        return (row["a"] >= self.min_joint and abs(row["diff"]) >= self.min_effect
                and (row["odds_ratio"] >= self.min_odds or row["odds_ratio"] <= 1 / self.min_odds)
                and row["q_fdr"] < self.max_q)

    @staticmethod
    def priority(test):
        return (int(test["context"].startswith(("site_", "object_"))),
                -abs(test["diff"]), test["q_fdr"])


def test_contexts(table: OccurrenceTable, *, bootstrap=True):
    """Pure calculation. Round effects before gating, never p or q."""
    gate = ContextGate()
    by_kind = table.universes
    tests = []
    no_comparator = []
    for kind, occs in by_kind.items():
        n_total = len(occs)
        ent_n = Counter(o["entity"] for o in occs)
        labels = {}
        glyphs = {}
        for o in occs:
            labels.setdefault(o["entity"], o["label"])
            glyphs.setdefault(o["entity"], o["glyph"])
        ctx_n = Counter(c for o in occs for c in o["contexts"])
        joint = Counter((o["entity"], c) for o in occs for c in o["contexts"])
        min_n = gate.min_word if kind == "word" else gate.min_sign
        for entity, n in ent_n.items():
            if n < min_n:
                continue
            if n == n_total:
                no_comparator.append({"kind": kind, "entity": entity, "n": n})
                continue
            for context, total_ctx in ctx_n.items():
                if not gate.eligible(kind, entity, labels[entity], context, total_ctx, n_total):
                    continue
                counts = ContingencyCounts(joint.get((entity, context), 0), n, total_ctx, n_total)
                a, b, c, d = counts.cells()
                p1, p0 = a / n, c / (n_total - n)
                diff = p1 - p0
                one = _hypergeom_tail(a, b, c, d, greater=diff > 0)
                p_value = min(1.0, 2 * one)  # due code, prudente
                odds = ((a + 0.5) * (d + 0.5)) / ((b + 0.5) * (c + 0.5))
                lo, hi = _wilson(a, n)
                tests.append({
                    "kind": kind, "entity": entity,
                    "label": labels.get(entity), "glyph": glyphs.get(entity),
                    "context": context, "a": a, "n": n,
                    "context_total": total_ctx, "universe_n": n_total,
                    "quota": round(p1, gate.digits), "quota_altri": round(p0, gate.digits),
                    "diff": round(diff, gate.digits), "odds_ratio": round(odds, gate.odds_digits),
                    "atteso_caso": round(n * total_ctx / n_total, 2),
                    "p": p_value, "wilson95": [round(lo, gate.digits), round(hi, gate.digits)],
                })
    # FDR Benjamini-Hochberg su tutti i confronti eleggibili.
    tests.sort(key=lambda t: t["p"])
    m = len(tests)
    q = 1.0
    for i in range(m - 1, -1, -1):
        q = min(q, tests[i]["p"] * m / (i + 1))
        tests[i]["q_fdr"] = min(1.0, q)
    # Partizione una sola volta: stessi sottoinsiemi e stesse differenze,
    # senza ricalcolare l'hash di split per ogni candidato.
    halves_by_kind = {
        kind: [[o for o in occs if _split_half(o["tablet_id"]) == half]
               for half in (0, 1)]
        for kind, occs in by_kind.items()
    }
    strong = []
    for t in tests:
        if not gate.passes(t):
            t["livello"] = "(c) non supportato o troppo debole"
            continue
        halves = [
            _diff(sub, t["entity"], t["context"])
            for sub in halves_by_kind[t["kind"]]
        ]
        t["split_diff"] = [None if h is None else round(h, gate.digits) for h in halves]
        replicated = all(h is not None and h * t["diff"] > 0
                         and abs(h) >= gate.split_effect
                         for h in halves)
        if not replicated:
            t["livello"] = "(b) debole, non replicata nelle due metà"
            continue
        t["livello"] = "(b) forte compatibile, non provato"
        strong.append(t)
    # Deduplica: per entita' al massimo 3, una per categoria di contesto,
    # le piu' forti per |diff| poi q. Evita dieci copie dello stesso fatto.
    # Contesti di registro prima di sito/tipo oggetto, a parita' di forza.
    strong.sort(key=gate.priority)
    chosen, per_entity, per_cat = [], Counter(), set()
    for t in strong:
        key = (t["kind"], t["entity"])
        cat = (key, _category(t["context"]))
        if per_entity[key] >= gate.per_entity or cat in per_cat:
            continue
        chosen.append(t)
        per_entity[key] += 1
        per_cat.add(cat)
    if bootstrap:
        kept = []
        for t in chosen:
            lo, hi = _bootstrap_ci(
                by_kind[t["kind"]], t["entity"], t["context"],
                replicates=gate.replicates, seed=gate.bootstrap_seed)
            if lo is None or hi is None:
                t["bootstrap95_diff"] = [None, None]
                t["livello"] = "intervallo bootstrap non disponibile"
                continue
            t["bootstrap95_diff"] = [round(lo, gate.digits), round(hi, gate.digits)]
            if lo <= 0 <= hi:
                t["livello"] = "(b) debole, intervallo bootstrap include 0"
            else:
                kept.append(t)
        chosen = kept
    stability = _add_stability(chosen, by_kind if chosen else {})
    meta = {
        "cancello_dichiarato_prima": dict(GATE),
        "data_cancello": "2026-12-12",
        "provenienza_dati": (
            "Ricalcolato dal corpus principale presente nel database locale "
            "(provenienza corpus_lineara_xyz; lineara.xyz di Robert Hogan, "
            "trascrizioni GORILA di Godart e Olivier via G. Douros). "
            "Nessun elenco di ipotesi hardcoded: cambiando il corpus, "
            "i numeri vengono ricalcolati con lo stesso cancello."),
        "metodo": (
            "Enumerazione completa di parole complete, segni dentro parole "
            "e segni da soli in tre universi separati; contesti di posizione, "
            "vicinanza, riga, tavoletta, sito, tipo di oggetto e "
            "co-occorrenza; FDR Benjamini-Hochberg su tutti i confronti "
            "eleggibili; replicazione nelle due meta' del corpus divise per "
            "tavoletta; " + ("bootstrap per tavoletta con seme fisso." if bootstrap
                            else "bootstrap disattivato.")),
        "bootstrap": bootstrap,
        "senza_comparatore": no_comparator,
        "occorrenze": {k: len(v) for k, v in by_kind.items()},
        "confronti_eleggibili": m,
        "ipotesi_forti_prima_deduplica": len(strong),
        "ipotesi_forti_dopo_deduplica": len(chosen),
        "stabilita": stability,
        "nota": ("Pattern di contesto, non significati. Livello (b) "
                 "compatibile ma non provato; il resto (c) o debole."),
    }
    return chosen, tests, meta


def hypothesis_sentence(h, lang="it"):
    it = lang == "it"
    label = h.get("label") or h.get("entity")
    glyph = h.get("glyph") or ""
    if h["kind"] == "word":
        subject = f"la parola {label}" if it else f"the word {label}"
    elif h["kind"] == "isolated_sign":
        subject = (f"il segno da solo {glyph} (letto «{label}»)" if it
                   else f"the standalone sign {glyph} (read '{label}')")
    else:
        subject = (f"il segno {glyph} letto «{label}» dentro le parole" if it
                   else f"the sign {glyph} read '{label}' inside words")
    ctx = context_label(h["context"], lang)
    pct = lambda x: (f"{100*x:.1f}".replace(".", ",") + "%" if it
                     else f"{100*x:.1f}%")
    stability = h.get("stabilita") or {}
    if stability:
        badge = (("stabilità alta" if stability["etichetta"] == "alta"
                  else "cautela") if it else
                 ("high stability" if stability["etichetta"] == "alta"
                  else "caution"))
        concentrated = ""
        if stability.get("supporto_concentrato"):
            concentrated = ("; supporto concentrato" if it
                            else "; concentrated support")
        stability_text = (
            f" Etichetta di stabilità: {badge}; replicazione "
            f"{stability['split_half_replicazioni']}/"
            f"{stability['split_half_divisioni']} divisioni a metà; "
            f"supporto {stability['supporto_tavolette']} tavolette, "
            f"{stability['supporto_siti']} siti, quota massima "
            f"{pct(stability['quota_massima_sito'])} "
            f"({stability['sito_quota_massima']}){concentrated}."
            if it else
            f" Stability label: {badge}; replication "
            f"{stability['split_half_replicazioni']}/"
            f"{stability['split_half_divisioni']} split-half divisions; "
            f"support {stability['supporto_tavolette']} tablets, "
            f"{stability['supporto_siti']} sites, largest share "
            f"{pct(stability['quota_massima_sito'])} "
            f"({stability['sito_quota_massima']}){concentrated}.")
    else:
        stability_text = ""
    if it:
        return (f"Ipotesi di contesto, livello (b) compatibile ma non provato: "
                f"{subject} compare {ctx} in {h['a']} casi su {h['n']} "
                f"({pct(h['quota'])}), contro {pct(h['quota_altri'])} per gli "
                f"altri casi confrontabili; mescolando a caso ci si "
                f"aspetterebbero circa {h['atteso_caso']:.0f} casi su {h['n']}. "
                f"Potrebbe indicare un ruolo nel registro, ma non sappiamo "
                f"il significato. Da verificare a mano sulle tavolette e "
                f"sul GORILA." + stability_text)
    return (f"Context hypothesis, level (b) compatible but not proven: "
            f"{subject} appears {ctx} in {h['a']} cases out of {h['n']} "
            f"({pct(h['quota'])}), against {pct(h['quota_altri'])} for other "
            f"comparable cases; by chance about {h['atteso_caso']:.0f} cases "
            f"out of {h['n']} would be expected. It may point to a role in "
            f"the record, but we do not know the meaning. Check it by hand "
            f"on the tablets and in GORILA." + stability_text)


def _localized_stability(item, lang):
    stability = item.get("stabilita") or {}
    if lang == "it":
        item["stabilita_badge"] = (
            "stabilità alta" if stability.get("etichetta") == "alta"
            else "cautela")
        item["supporto_concentrato_label"] = (
            "supporto concentrato" if item.get("supporto_concentrato")
            else None)
    else:
        item["stabilita_badge"] = (
            "high stability" if stability.get("etichetta") == "alta"
            else "caution")
        item["supporto_concentrato_label"] = (
            "concentrated support" if item.get("supporto_concentrato")
            else None)
    return item


def hypotheses_for_tablet(db, units, lang="it", limit=8):
    """Ipotesi forti che riguardano segni/parole presenti sulla tavoletta."""
    strong, _tests, meta = _cached_contexts(db, bootstrap=True)
    present_words = {u.get("translit") for u in units
                     if u.get("utype") == "parola" and u.get("complete")}
    present_sign_word, present_isolated = set(), set()
    for u in units:
        if not u.get("sign_ids"):
            continue
        target = present_sign_word if u.get("utype") == "parola" \
            else present_isolated
        target.update(u["sign_ids"].split())
    out = []
    for h in strong:
        present = (
            (h["kind"] == "word" and h["entity"] in present_words)
            or (h["kind"] == "sign_in_word"
                and h["entity"] in present_sign_word)
            or (h["kind"] == "isolated_sign"
                and h["entity"] in present_isolated))
        if present:
            item = deepcopy(h)
            item["frase"] = hypothesis_sentence(h, lang)
            item["contesto_label"] = context_label(h["context"], lang)
            out.append(_localized_stability(item, lang))
        if len(out) >= limit:
            break
    return {"ipotesi": out, "meta": deepcopy(meta),
            "nota": ("Solo ipotesi che superano il cancello dichiarato. "
                     "Pattern di contesto livello (b), mai significati.")}


CATEGORIES = ("next", "prev", "line_commodity", "line_has", "tablet_has",
              "site", "object", "cooccur_word", "cooccur_sign",
              "header", "line_start", "line_end")


def _present_entities(units):
    words = {u.get("translit") for u in units
             if u.get("utype") == "parola" and u.get("complete")}
    sign_word, isolated = set(), set()
    for u in units:
        if not u.get("sign_ids"):
            continue
        target = sign_word if u.get("utype") == "parola" else isolated
        target.update(u["sign_ids"].split())
    return words, sign_word, isolated


def query_context_hypotheses(db, *, tablet_id=None, sign=None, word=None,
                             category=None, lang="it", limit=20):
    """Strumento 22: interroga le sole ipotesi forti livello (b).

    Filtri combinabili: tavoletta (ipotesi su segni/parole presenti),
    segno (lettura come ``ku``/``ni`` oppure codice tecnico come
    ``AB081``), parola completa, categoria di contesto. Le ipotesi
    deboli o (c) non sono mai restituite come funzionalita'.
    """
    if lang not in ("it", "en"):
        raise ValueError("lang deve essere 'it' oppure 'en'")
    if not isinstance(limit, int) or isinstance(limit, bool) \
            or not 1 <= limit <= 200:
        raise ValueError("limit deve essere un intero tra 1 e 200")
    if category is not None and category not in CATEGORIES:
        raise ValueError(
            "category non valida; valori ammessi: " + ", ".join(CATEGORIES))
    strong, _tests, meta = _cached_contexts(db, bootstrap=True)
    present = None
    if tablet_id:
        from database import normalize_key
        key = normalize_key(tablet_id)
        tablet = db.get_tablet(key)
        if tablet is None:
            raise KeyError(f"tavoletta {tablet_id} non trovata")
        units = db.units(key)
        present = _present_entities(units)
    out = []
    for h in strong:
        if present is not None:
            words, sign_word, isolated = present
            if not ((h["kind"] == "word" and h["entity"] in words)
                    or (h["kind"] == "sign_in_word"
                        and h["entity"] in sign_word)
                    or (h["kind"] == "isolated_sign"
                        and h["entity"] in isolated)):
                continue
        if sign and h["kind"] == "word":
            continue
        if sign and sign not in (h.get("label"), h.get("entity")):
            continue
        if word and not (h["kind"] == "word" and h["entity"] == word):
            continue
        if category and _category(h["context"]) != category:
            continue
        item = deepcopy(h)
        item["categoria_contesto"] = _category(h["context"])
        item["contesto_label"] = context_label(h["context"], lang)
        item["frase"] = hypothesis_sentence(h, lang)
        item["livello_valutazione"] = "(b) compatibile ma non provato"
        _localized_stability(item, lang)
        item["verifica_manuale"] = (
            "Controllare le occorrenze sulle tavolette e collazionare sul "
            "GORILA prima di qualunque interpretazione."
            if lang == "it" else
            "Check the occurrences on the tablets and collate against "
            "GORILA before any interpretation.")
        out.append(item)
    total_matching = len(out)
    return {
        "ipotesi": out[:limit],
        "totale_corrispondenti": total_matching,
        "mostrate": min(limit, total_matching),
        "filtri": {"tablet_id": tablet_id, "sign": sign, "word": word,
                   "category": category, "lang": lang, "limit": limit},
        "categorie_disponibili": list(CATEGORIES),
        "meta": deepcopy(meta),
        "avvisi": [
            ("Ipotesi sul contesto dei simboli, livello (b) compatibile "
             "ma non provato: dicono dove un segno compare e con cosa, "
             "mai che cosa significa. Nessuna traduzione inventata."
             if lang == "it" else
             "Context hypotheses for symbols, level (b) compatible but "
             "not proven: they say where a sign appears and with what, "
             "never what it means. No invented translation."),
            ("Solo ipotesi che superano il cancello dichiarato prima; "
             "le deboli e le (c) non supportate restano archiviate "
             "nell'esperimento e non sono una funzionalita'."
             if lang == "it" else
             "Only hypotheses passing the gate declared in advance; "
             "weak and unsupported (c) ones stay archived in the "
             "experiment and are not a feature."),
            ("Verifica epigrafica sul GORILA necessaria prima di "
             "qualunque interpretazione."
             if lang == "it" else
             "Epigraphic checking against GORILA is required before "
             "any interpretation."),
        ],
    }
