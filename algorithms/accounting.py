"""algorithms.accounting - Algoritmo 1: risolutore contabile ku-ro, frazioni egee, multifaccia."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from knossos_contracts import QuantityObservation

import sqlite3
from fractions import Fraction
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple, TypedDict
from database import Database
from database import PROV_SYNTHETIC
from database import normalize_key
from tokenizer import TokenType
from tokenizer import Tokenizer
from tokenizer import Unit
from tokenizer import UnitType
logger = logging.getLogger(__name__)
from .common import AlgorithmResult, FRACTION_TABLE, _fs, _load, ev


# =============================================================================
# 1. RISOLUTORE A VINCOLI E FRAZIONI EGEE
# =============================================================================


def egyptian_greedy(fr: Fraction, max_terms: int = 12) -> Tuple[List[Fraction], bool]:
    """Scomposizione di Fibonacci-Sylvester: ripetere 1/ceil(den/num). Ritorna (termini, troncata)."""
    if fr < 0 or fr >= 1:
        raise ValueError("serve 0 <= frazione < 1")
    out, x = [], fr
    while x > 0:
        if len(out) >= max_terms:
            return out, True
        d = -(-x.denominator // x.numerator)             # ceil(den/num)
        out.append(Fraction(1, d))
        x -= Fraction(1, d)
    return out, False


def _eval_quantity(u: Unit, table: Dict[str, Tuple[Fraction, str]], use_unverified: bool):
    """(valore|None, flags, frazioni_non_valorizzate)."""
    tot, flags, unval = Fraction(0), set(), []
    for t in u.tokens:
        if t.ttype == TokenType.INTEGER:
            tot += t.value
        elif t.ttype == TokenType.FRACTION:
            letter = t.translit or ""
            item = table.get(letter)
            if item is None or (item[1] != "consensus" and not use_unverified):
                unval.append(letter or t.sign_id)
            else:
                tot += item[0]
                if item[1] != "consensus":
                    flags.add("unverified_fraction")
    return (None if unval else tot), flags, unval


class AccountEntry(TypedDict):
    units: list[Unit]
    op: str | None
    key: str | None
    value: Fraction | None
    unvalued: list[str]
    flags: set[str]
    lost: bool
    line: int
    label: str


def _build_entries(seq: List[Unit], ops: Dict[Tuple[str, ...], str], table, use_unverified) -> List[AccountEntry]:
    entries: List[AccountEntry] = []
    cur: List[Unit] = []

    def close(units: List[Unit], q: Optional[Unit], lost: bool = False):
        word_ids = [tuple(x.sign_ids) for x in units if x.utype == UnitType.WORD]
        op = next((ops[w] for w in word_ids if w in ops), None)
        # ki-ro conta come operatore solo se e' la PRIMA parola della voce:
        # una parola ki-ro in mezzo alla voce (es. HT117A r.12, dove la voce
        # inizia con ma-ka-ri-te) e' un resto di intestazione trascinato nella
        # voce successiva, non un deficit: con la vecchia regola il suo 1
        # veniva escluso dalla somma e il ku-ro 10 risultava discrepante.
        if op == "ki-ro" and (not word_ids or word_ids[0] not in ops or ops[word_ids[0]] != "ki-ro"):
            op = None
        # La chiave-bene e' il logogramma che precede IMMEDIATAMENTE la
        # quantita' (l'ultimo della voce), non il primo: una voce puo'
        # contenere piu' logogrammi (es. HT123+124A r.13: "pu VIN OLIV 31
        # 1/2" e' una consegna di OLIV, non di VIN; con il primo logogramma
        # il ku-ro OLIV 187/2 risultava discrepante).
        logo = next((x.tokens[0].sign_id for x in reversed(units)
                     if x.utype == UnitType.LOGOGRAM and x.tokens and x.tokens[0].sign_id), None)
        val, flags, unval = (None, set(), []) if q is None else _eval_quantity(q, table, use_unverified)
        entries.append({"units": units, "op": op, "key": logo, "value": val, "unvalued": unval,
                        "flags": set(flags), "lost": lost,
                        "line": (q or units[-1]).line,
                        "label": " ".join(x.translit for x in units if x.utype in (UnitType.WORD, UnitType.LOGOGRAM))})

    for i, u in enumerate(seq):
        if u.utype == UnitType.QUANTITY:
            close(cur + [u], u)
            cur = []
        elif u.utype == UnitType.LACUNA:
            prev = seq[i - 1] if i else None
            nxt = seq[i + 1] if i + 1 < len(seq) else None
            if prev is not None and prev.utype == UnitType.QUANTITY and entries:
                entries[-1]["flags"].add("lacuna_dopo_quantita")        # numerale forse troncato: non attribuibile
                continue
            body = any(x.utype in (UnitType.WORD, UnitType.LOGOGRAM, UnitType.SIGLA, UnitType.ISOLATED, UnitType.SINGLE) for x in cur)
            adjacent = (not u.tokens[0].space_before) and prev is not None and prev.utype == UnitType.WORD
            if body and not adjacent and not (nxt is not None and nxt.utype == UnitType.QUANTITY):
                close(cur + [u], None, lost=True)                        # quantita' perduta
                cur = []
            else:
                cur.append(u)                                            # lacuna nel nome o in testa
        else:
            cur.append(u)
    return entries


def solve_tablet_gaps(db: Optional[Database] = None, *, tablet_id: Optional[str] = None, text: Optional[str] = None,
                      mode: str = "auto", context_subtotals: Optional[Dict[str, object]] = None,
                      use_unverified_fractions: bool = True,
                      fraction_overrides: Optional[Dict[str, Tuple[Fraction, str]]] = None,
                      include_synthetic: bool = True) -> AlgorithmResult:
    """Algoritmo 1. Vincolo:  Delta = T - sum(v_i).  Aritmetica con fractions.Fraction (nessun float).
    Bugfix 2026-12-11 (punto 2): prima la funzione NON aveva il parametro
    include_synthetic e leggeva il testo con db.get_tablet() qualunque fosse
    la provenienza, mentre _load() filtra le sintetiche: una tavoletta
    sintetica passata esplicitamente veniva calcolata anche con
    include_synthetic=False. Ora con include_synthetic=False una tavoletta
    di provenienza sintetica e' rifiutata con ValueError (il testo fornito
    direttamente con text= non ha provenienza ed e' sempre ammesso). I
    chiamanti interni (link_tablet_faces, detect_duplicates_and_anomalies)
    passano il flag: i conteggi sul corpus reale restano invariati."""
    if text is None:
        if db is None or tablet_id is None:
            raise ValueError("serve 'text' oppure (db, tablet_id)")
        t = db.get_tablet(tablet_id)
        if not t:
            raise KeyError(f"tavoletta '{tablet_id}' non trovata")
        if not include_synthetic and t.get("provenance") == PROV_SYNTHETIC:
            raise ValueError(f"tavoletta sintetica '{tablet_id}' esclusa (include_synthetic=False)")
        text, mode = t["raw_text"], t["mode"] or "auto"
    policy = AccountingPolicy(use_unverified_fractions, tuple((fraction_overrides or {}).items()))
    parsed = parse_account(text, mode, policy, tablet_id)
    return solve_entries(parsed, context_subtotals).result


@dataclass(frozen=True)
class AccountingPolicy:
    use_unverified_fractions: bool = True
    overrides: tuple[tuple[str, tuple[Fraction, str]], ...] = ()

    def fractions(self):
        return {**FRACTION_TABLE, **dict(self.overrides)}


@dataclass(frozen=True)
class ParsedAccount:
    tablet_id: str | None
    policy: AccountingPolicy
    entries: tuple[AccountEntry, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class AccountingRun:
    result: AlgorithmResult
    # One ordered ledger per total, keyed by that total's entry index.
    contributions: dict[int, list[QuantityObservation]]


def parse_account(text, mode="auto", policy=AccountingPolicy(), tablet_id=None):
    tk = Tokenizer()
    ins = tk.parse(text, mode)
    ops = {tuple(v["ids"]): k for k, v in tk.db.operators.items()}
    seq = [u for u in ins.units if u.utype != UnitType.DIVIDER]
    entries = _build_entries(seq, ops, policy.fractions(), policy.use_unverified_fractions)
    return ParsedAccount(tablet_id, policy, tuple(entries), tuple(ins.warnings))


def _incomplete_total(row, omissions):
    """Preserve the visible delta without claiming complete reconciliation."""
    row.update(stato="incompleto", completo=False, voci_non_valutate=omissions,
               motivo="voci perdute o non valorizzate: somma parziale",
               coincidenza_numerica=row.get("delta") == "0",
               interpretazione_modello="Il delta riguarda solo i valori visibili.")


def _omission(entry, source):
    return {"tablet_id": source, "riga": entry["line"], "operatore": entry["op"],
            "motivo": "lacuna" if entry["lost"] else "non_valorizzata",
            "frazioni": entry["unvalued"]}


def solve_entries(parsed: ParsedAccount, context_subtotals=None) -> AccountingRun:
    tablet_id, entries = parsed.tablet_id, parsed.entries
    table = parsed.policy.fractions()
    use_unverified_fractions = parsed.policy.use_unverified_fractions
    avvisi = list(parsed.warnings)
    ctx = {k: Fraction(str(v)) for k, v in (context_subtotals or {}).items()}
    ledgers = {}
    index = {id(row): i for i, row in enumerate(entries)}

    def observe(row, reason):
        return QuantityObservation(tablet_id, index[id(row)], row["line"], row["op"],
                                   row["key"], row["value"], reason, tuple(sorted(row["flags"])),
                                   tuple(row["unvalued"]))

    results: List[dict] = []
    last_total: Dict[Optional[str], int] = {}
    prev_ku_ro_total: Optional[Fraction] = None  # ultimo ku-ro dichiarato (qualsiasi bene) in questa tavoletta

    for pos, e in enumerate(entries):
        if e["op"] not in ("ku-ro", "po-to-ku-ro"):
            continue
        ledger = ledgers[pos] = [observe(e, "declared")]
        K = e["key"]
        # Segmento: per un totale con chiave-bene, dalla fine dell'ultimo
        # totale dello STESSO bene; per un totale senza chiave (gran totale),
        # dalla fine dell'ultimo totale di QUALSIASI bene: una voce gia'
        # totalizzata non va ri-sommata (HT123+124A r.15 sommava due volte
        # le voci OLIV e *308, ottenendo 2851/24 invece di 0).
        if K is None:
            start = (max(last_total.values()) + 1) if last_total else 0
        else:
            start = last_total.get(K, -1) + 1
        seg = entries[start:pos]
        last_total[K] = pos
        T = e["value"]
        rec = {"operatore": e["op"], "riga": e["line"], "chiave_bene": K, "totale_dichiarato_T": _fs(T)}
        flags: Set[str] = set(e["flags"])
        if T is None:
            if e["lost"]:
                reason = "totale mancante per lacuna"
            elif e["unvalued"]:
                reason = "totale con frazioni non valorizzate: " + ",".join(e["unvalued"])
            else:
                reason = "valore del totale non disponibile"
            rec.update(stato="non_risolvibile", motivo=reason)
            results.append({**rec, **ev({"formula": "Δ = T − Σ vᵢ"}, 0, "nessuna inferenza possibile")})
            continue
        if e["op"] == "po-to-ku-ro":
            parts = [x for x in entries[:pos] if x["op"] == "ku-ro" and (K is None or x["key"] == K) and x["value"] is not None]
            S = sum((x["value"] for x in parts), Fraction(0)) + sum(ctx.values(), Fraction(0))
            for x in parts:
                flags |= x["flags"]
            # Voci residue locali: voci valorizzate non-operatore dopo
            # l'ultimo ku-ro della faccia, non coperte da alcun sub-totale
            # (es. il "ku-da 1" di HT122a r.19, che fa tornare il gran totale
            # 31 + 65 + 1 = 97). I sub-totali di contesto passati da
            # link_tablet_faces includono gia' i residui delle altre facce.
            # I residui contano solo IN AGGIUNTA a sub-totali esistenti: un
            # gran totale senza alcun ku-ro locale ne' di contesto resta non
            # risolvibile (es. HT131B: voci 32 contro 905/2, i totali
            # parziali mancano e le voci grezze non li sostituiscono).
            last_ku = max((i for i, x in enumerate(entries[:pos]) if x["op"] == "ku-ro"), default=-1)
            leftover = [x for x in entries[last_ku + 1:pos]
                        if x["op"] is None and not x["lost"] and x["value"] is not None and (K is None or x["key"] == K)]
            omitted = [x for i, x in enumerate(entries[:pos])
                       if x["value"] is None and (K is None or x["key"] in (None, K))
                       and (x["op"] == "ku-ro" or (i > last_ku and x["op"] is None))]
            ledger.extend(observe(x, "excluded:lost" if x["lost"] else "excluded:unvalued")
                          for x in omitted)
            if omitted:
                rec["voci_non_valutate"] = [_omission(x, tablet_id) for x in omitted]
            ledger.extend(observe(x, "subtotal") for x in parts)
            ledger.extend(QuantityObservation(k, None, None, None, None, v, "context")
                          for k, v in ctx.items())
            if not parts and not ctx:
                ledger.extend(observe(x, "excluded:no-subtotal") for x in leftover)
                rec.update(stato="non_risolvibile", motivo="nessun ku-ro locale ne' sub-totale di contesto")
                results.append({**rec, **ev({"formula": "Δ = T − Σ ku-ro"}, 0, "nessuna inferenza possibile")})
                continue
            ledger.extend(observe(x, "residual") for x in leftover)
            S += sum((x["value"] for x in leftover), Fraction(0))
            n = len(parts) + len(ctx) + len(leftover)
            D = T - S
            rec.update(somma_addendi=_fs(S), delta=_fs(D), stato="esatto" if D == 0 else "discrepanza_esatta",
                       addendi=[f"ku-ro locale {_fs(x['value'])}" for x in parts] + [f"{k} (contesto) {_fs(v)}" for k, v in ctx.items()]
                               + [f"{x['label'] or 'voce'} (dopo ku-ro) {_fs(x['value'])}" for x in leftover])
            results.append({**rec, **ev({"formula": "Δ = T − Σ ku-ro", "T": _fs(T), "somma": _fs(S), "delta": _fs(D)}, n,
                                        "gran totale coerente con la somma dei totali" if D == 0 else
                                        "il gran totale non coincide con la somma dei totali (errore dello scriba, sottomisura non registrata o sub-totale mancante)",
                                        unverified_fraction="unverified_fraction" in flags)})
            if omitted:
                _incomplete_total(results[-1], rec["voci_non_valutate"])
            continue

        # Il totale dichiarato di questo ku-ro diventa il riferimento per un
        # eventuale ku-ro cumulativo successivo (vedi sotto); il confronto
        # cumulativo usa il totale PRECEDENTE, salvato qui prima.
        prev_before = prev_ku_ro_total
        prev_ku_ro_total = T
        items = [x for x in seg if x["op"] is None and not x["lost"] and (K is None or x["key"] == K)]
        deficits = [x for x in seg if x["op"] == "ki-ro" and (K is None or x["key"] == K)]
        missing = [x for x in seg if x["lost"] and (K is None or x["key"] in (K, None))]
        known = [x for x in items if x["value"] is not None]
        unval = [x for x in items if x["value"] is None]
        reasons = {id(x): "addend" for x in known}
        reasons.update({id(x): "excluded:unvalued" for x in unval})
        reasons.update({id(x): "excluded:lost" for x in missing})
        partial = unval or any(x["value"] is None for x in deficits)
        reasons.update({id(x): "excluded:partial" if partial else "deficit" for x in deficits})
        ledger.extend(observe(x, reasons.get(id(x), "excluded:operator-or-commodity")) for x in seg)
        for x in items:
            flags |= x["flags"]
        trunc = [x["label"] or f"r{x['line']}" for x in items if "lacuna_dopo_quantita" in x["flags"]]
        S = sum((x["value"] for x in known), Fraction(0))
        n = len(known)
        rec["addendi"] = [_fs(x["value"]) for x in known]
        rec["somma_addendi"] = _fs(S)
        rec["sum_known_S"] = _fs(S)
        rec["n_segment_entries"] = len(seg)
        if deficits:
            rec["deficit_ki_ro_nel_segmento"] = [_fs(x["value"]) for x in deficits if x["value"] is not None]
        if unval:
            rec.update(stato="non_risolvibile", motivo="addendi con frazioni non valorizzate: " + ",".join(sum((x["unvalued"] for x in unval), [])))
            results.append({**rec, **ev({"formula": "Δ = T − Σ vᵢ", "T": _fs(T), "somma_parziale": _fs(S)}, n, "somma parziale: nessuna inferenza",
                                        unverified_fraction="unverified_fraction" in flags)})
            continue
        # Deficit ki-ro: le voci ki-ro del segmento sono debiti dovuti e
        # contano nel totale dovuto (KI-RO = "owed", Hooker 1975; Duhoux
        # 1989, cit. Younger 2023). Es. HT94B: voci 4 + deficit ki-ro 1 = 5
        # esatto. Un deficit con frazione non valorizzata rende il record
        # non risolvibile, come un addendo non valorizzato.
        kiro_val = [x for x in deficits if x["value"] is not None]
        kiro_unval = [x for x in deficits if x["value"] is None]
        if kiro_unval:
            letters = [letter for x in kiro_unval for letter in x["unvalued"]]
            reasons = ["lacuna"] if any(x["lost"] for x in kiro_unval) else []
            if letters:
                reasons.append("frazioni non valorizzate: " + ",".join(letters))
            rec.update(stato="non_risolvibile", motivo="deficit ki-ro: " + (
                "; ".join(reasons) or "valore non disponibile"))
            results.append({**rec, **ev({"formula": "Δ = T − Σ vᵢ", "T": _fs(T), "somma_parziale": _fs(S)}, n, "somma parziale: nessuna inferenza",
                                        unverified_fraction="unverified_fraction" in flags)})
            continue
        kiro_sum = sum((x["value"] for x in kiro_val), Fraction(0))
        if kiro_sum:
            S = S + kiro_sum
            rec["somma_addendi"] = _fs(S)
            rec["deficit_ki_ro_sommato"] = _fs(kiro_sum)
        rec["sum_known_S"] = _fs(S)
        D = T - S
        metrica = {"formula": "Δ = T − Σ vᵢ", "T": _fs(T), "somma": _fs(S),
                   "sum_known_S": _fs(S), "n_segment_entries": len(seg), "delta": _fs(D)}
        rec["delta"] = _fs(D)
        if trunc:
            avvisi.append(f"r{e['line']}: lacune adiacenti a numerali in {trunc}: i valori visibili potrebbero essere troncati.")
        if len(missing) == 0:
            if D == 0:
                rec["stato"] = "esatto"
                interp = ("somma delle voci + deficit ki-ro = totale dello scriba" if kiro_sum
                          else "somma dei valori visibili = totale dello scriba")
            elif len(items) + len(deficits) + len(missing) > 0 and prev_before is not None and T - (S + prev_before) == 0:
                # Totale cumulativo: il ku-ro successivo totalizza anche il
                # totale ku-ro precedente (es. HT127B r.10: 156 + 136 = 292;
                # Younger 2023, citato nelle note kaphtor per HT127b). Non e'
                # un errore dello scriba ma una convenzione di conto: lo stato
                # e' esatto e il fatto e' dichiarato nel record. Il Δ riportato
                # e' quello cumulativo (0); il Δ grezzo resta registrato.
                rec["stato"] = "esatto"
                prior = next(x for x in reversed(entries[:pos])
                             if x["op"] == "ku-ro" and x["value"] is not None)
                ledger.append(observe(prior, "cumulative"))
                rec["cumulativo"] = True
                rec["totale_precedente_sommato"] = _fs(prev_before)
                rec["delta_senza_totale_precedente"] = _fs(D)
                rec["delta"] = "0"
                metrica["somma_con_totale_precedente"] = _fs(S + prev_before)
                metrica["delta"] = "0"
                metrica["delta_senza_totale_precedente"] = _fs(D)
                interp = "totale cumulativo: somma delle voci + totale ku-ro precedente"
            else:
                rec["stato"] = "discrepanza_esatta"
                interp = ("Δ ≠ 0 senza lacune numeriche: possibile errore dello scriba, sottomisura non registrata"
                          + (" oppure numerali troncati dalle lacune adiacenti" if trunc else "") + ". Il motore non sceglie tra le ipotesi.")
            if trunc:
                rec["affidabilita"] = "ridotta (lacune adiacenti a numerali)"
        elif len(missing) == 1:
            m = missing[0]
            rec["voce_con_lacuna"] = {"riga": m["line"], "etichetta": m["label"]}
            if D > 0:
                ip = D.numerator // D.denominator
                terms, cut = egyptian_greedy(D - ip)
                rec["stato"] = "ricostruito"
                rec["valore_ricostruito"] = _fs(D)
                rec["scomposizione"] = {"parte_intera": ip, "frazioni_unitarie_greedy": [_fs(t) for t in terms], "troncata": cut,
                                        "segni_noti": {_fs(t): [k for k, (v, st) in table.items() if v == t] for t in terms}}
                metrica["valore_ricostruito"] = _fs(D)
                interp = ("l'unico valore perduto che rende l'account esatto e' Δ; la scomposizione in frazioni unitarie e' una "
                          "rappresentazione matematica, non prova di come lo scriba lo scrisse"
                          + ("; " + ("trunc. " if trunc else "") if False else ""))
            elif D == 0:
                rec["stato"] = "lacuna_senza_residuo"
                interp = "Δ = 0: la voce perduta varrebbe 0; la lacuna riguarda altro (es. il nome) o il totale non la include"
            else:
                rec["stato"] = "incoerente"
                interp = "Δ < 0: gli addendi visibili superano gia' il totale; nessun valore non negativo chiude l'account"
        else:
            rec["stato"] = "sottodeterminato"
            rec["vincolo"] = f"somma dei {len(missing)} valori perduti = {_fs(D)}"
            interp = "piu' lacune numeriche: esiste solo il vincolo sulla loro somma, non una soluzione unica"
        results.append({**rec, **ev(metrica, n, interp, unverified_fraction="unverified_fraction" in flags)})

    for row in results:
        delta = row.get("delta")
        row.setdefault("coincidenza_numerica", None if delta is None else delta == "0")
        row.setdefault("completo", row["stato"] in ("esatto", "discrepanza_esatta"))
    n_tot = sum(r["campione_n"] for r in results)
    if any(r.get("unverified_fraction") for r in results):
        avvisi.append("Il risultato dipende da frazioni NON di consenso (unverified_fraction): "
                      "consensus solo J=1/2, E=1/4, F=1/8, JE=3/4 (combinazione J+E); "
                      "B=1/5, D=1/6, K=1/10, L2=1/20, L3=1/30, L4=1/40, L6=1/60 sono la proposta "
                      "Corazza et al. 2021 (non consenso); H=1/16 e A=1/24 sono tentativi dichiarati "
                      "dagli stessi autori. W, X, Y e le altre frazioni restano non valorizzate.")
    ok = sum(1 for r in results if r["stato"] in ("esatto", "ricostruito"))
    result = AlgorithmResult("solve_tablet_gaps", {"tablet_id": tablet_id, "use_unverified_fractions": use_unverified_fractions},
                           ev({"verifiche": len(results), "esatte_o_ricostruite": ok, "aritmetica": "fractions.Fraction (esatta)"},
                              n_tot, "verifica contabile esatta; le cause delle discrepanze restano ipotesi",
                              unverified_fraction=any(r.get("unverified_fraction") for r in results)),
                           results, avvisi)
    return AccountingRun(result, ledgers)


def _leftover_after_last_kuro(db: Database, tablet_id: str, *, use_unverified_fractions: bool = True,
                              include_synthetic: bool = True, omissions=None):
    """Somma (e voci) delle voci valorizzate non-operatore dopo l'ultimo ku-ro
    di una tavoletta: voci non coperte da alcun sub-totale. Nel conto di un
    gran totale po-to-ku-ro vanno incluse: es. il "ku-da 1" di HT122a r.19
    (dopo il ku-ro 31) fa tornare 31 + 65 + 1 = 97 (note kaphtor per HT122b:
    "KU-RO(a) 31 + KU-DA 1 + KU-RO(b) 65 = PO-TO-KU-RO 97").
    Bugfix 2026-12-11 (punto 2): come solve_tablet_gaps, con
    include_synthetic=False una tavoletta sintetica e' rifiutata."""
    t = db.get_tablet(tablet_id)
    if not include_synthetic and t and t.get("provenance") == PROV_SYNTHETIC:
        raise ValueError(f"tavoletta sintetica '{tablet_id}' esclusa (include_synthetic=False)")
    tk = Tokenizer()
    ins = tk.parse(t["raw_text"], t["mode"] or "auto")
    ops = {tuple(v["ids"]): k for k, v in tk.db.operators.items()}
    seq = [u for u in ins.units if u.utype != UnitType.DIVIDER]
    entries = _build_entries(seq, ops, dict(FRACTION_TABLE), use_unverified_fractions)
    last_ku = max((i for i, x in enumerate(entries) if x["op"] == "ku-ro"), default=-1)
    if omissions is not None:
        omissions.extend(_omission(x, tablet_id) for x in entries[last_ku + 1:]
                         if x["op"] is None and x["value"] is None)
    left = [x for x in entries[last_ku + 1:] if x["op"] is None and not x["lost"] and x["value"] is not None]
    return sum((x["value"] for x in left), Fraction(0)), left


def link_tablet_faces(db: Database, tablet_id: str, *, include_synthetic: bool = False,
                      use_unverified_fractions: bool = True) -> AlgorithmResult:
    """Algoritmo 6 (ricostruito). Collega le facce di una stessa tavoletta.

    Definizione: due tavolette sono facce della stessa se, normalizzate con
    database.normalize_key, condividono la stessa base (id senza la lettera
    finale di faccia a/b) e hanno lettere di faccia diverse, e stesso sito
    quando noto. Esempio: HT122A e HT122B -> base HT122.
    Metodo: per ogni altra faccia, il suo totale ku-ro dichiarato (primo
    risultato di solve_tablet_gaps, campo totale_dichiarato_T) diventa un
    sub-totale di contesto per la tavoletta richiesta; poi solve_tablet_gaps
    viene eseguito sulla tavoletta richiesta con quei context_subtotals.
    Al sub-totale si aggiungono le voci residue dell'altra faccia, cioe' le
    voci valorizzate dopo il suo ultimo ku-ro, non coperte da alcun
    sub-totale. La "soluzione" restituita e' la lista dei risultati di
    solve_tablet_gaps (ku-ro, poi po-to-ku-ro). In particolare, per HT122b:
    65 (locale) + 31 (HT122a) + 1 (voce "ku-da" di HT122a dopo il ku-ro)
    = 97 esatto. La vecchia versione sommava solo 65 + 31 = 96 (Δ=1) perche'
    ignorava i residui; il "ku-pa3-nu 1" di HT122a citato nella vecchia
    documentazione e' invece una voce PRIMA del ku-ro (gia' inclusa nel 31).
    """
    # normalizza e verifica esistenza
    from database import normalize_key
    key = normalize_key(tablet_id)
    t = db.get_tablet(key)
    if not t:
        raise KeyError(f"tavoletta '{tablet_id}' non trovata")
    # Bugfix 2026-12-11 (punto 2): con include_synthetic=False la tavoletta
    # richiesta non puo' essere sintetica (le facce candidate arrivano gia'
    # da _load filtrato, ma la tavoletta richiesta arrivava da get_tablet).
    if not include_synthetic and t.get("provenance") == PROV_SYNTHETIC:
        raise ValueError(f"tavoletta sintetica '{tablet_id}' esclusa (include_synthetic=False)")
    # base: togli lettera finale a/b se presente, dopo aver tolto eventuali cifre? Base = id senza ultimo carattere se e' una lettera
    base = key
    if len(base) >= 2 and base[-1] in ("A", "B") and base[-2].isdigit():
        base = base[:-1]
    # elenca altre facce
    tabs, _, _ = _load(db, include_synthetic)
    # _load filtra le sintetiche se include_synthetic=False; per coerenza usa lo stesso filtro
    # ma db.get_tablet deve restare la fonte per l'esistenza. Le facce candidate sono in tabs.
    facce = []
    omissions = []
    ctx: Dict[str, Fraction] = {}
    avvisi: List[str] = []
    for tid in sorted(tabs):
        if tid == key:
            continue
        if not tid.startswith(base):
            continue
        # deve essere stessa base + una lettera di faccia
        resto = tid[len(base):]
        if len(resto) != 1 or resto not in ("A", "B"):
            continue
        # stesso sito, se noto in tabs
        if tabs[tid].get("site") and t.get("site") and tabs[tid]["site"] != t["site"]:
            continue
        # totale ku-ro della faccia collegata
        try:
            res_altro = solve_tablet_gaps(db, tablet_id=tid, use_unverified_fractions=use_unverified_fractions, include_synthetic=include_synthetic)
        except (KeyError, ValueError, TypeError, ZeroDivisionError, AttributeError, sqlite3.Error) as e:
            omissions.append({"tablet_id": tid, "motivo": "errore_subtotale"})
            logger.debug("link_tablet_faces: solve_tablet_gaps su %s non riuscito (%s: %s)", tid, type(e).__name__, e)
            avvisi.append(f"faccia {tid}: solve_tablet_gaps non riuscito ({e}); faccia ignorata nel contesto")
            continue
        ku_ro = None
        for r in res_altro.risultati:
            if r.get("operatore") == "ku-ro" and r.get("totale_dichiarato_T") is not None:
                ku_ro = Fraction(r["totale_dichiarato_T"])
                break
        if ku_ro is None:
            omissions.append({"tablet_id": tid, "motivo": "subtotale_non_disponibile"})
            avvisi.append(f"faccia {tid}: nessun ku-ro dichiarato; faccia elencata ma senza sub-totale")
            display = tabs[tid].get("display_id") or tid
            facce.append({"id": display, "tablet_id": tid, "ku_ro_totale": None})
            continue
        display = tabs[tid].get("display_id") or tid
        facce.append({"id": display, "tablet_id": tid, "ku_ro_totale": _fs(ku_ro)})
        ctx[display] = ku_ro
        # Residui dell'altra faccia (voci dopo il suo ultimo ku-ro): vanno
        # sommati al gran totale po-to-ku-ro, altrimenti il conto resta corto
        # (HT122b: 65 + 31 = 96 contro 97). Chiave separata in ctx, cosi' il
        # residuo resta visibile negli addendi del gran totale.
        try:
            left_sum, _left = _leftover_after_last_kuro(
                db, tid, use_unverified_fractions=use_unverified_fractions,
                include_synthetic=include_synthetic, omissions=omissions)
        except (KeyError, ValueError, TypeError, ZeroDivisionError, AttributeError, sqlite3.Error) as e:
            logger.debug("link_tablet_faces: residui dopo ku-ro su %s non calcolabili (%s: %s)", tid, type(e).__name__, e)
            avvisi.append(f"faccia {tid}: residui dopo ku-ro non calcolabili ({e}); residuo ignorato")
            omissions.append({"tablet_id": tid, "motivo": "errore_residui"})
            left_sum = None
        if left_sum:
            ctx[f"{display} (voci dopo ku-ro)"] = left_sum
    # solve sulla tavoletta richiesta con contesto
    sol = solve_tablet_gaps(db, tablet_id=key, context_subtotals={k: str(v) for k, v in ctx.items()} if ctx else None,
                            use_unverified_fractions=use_unverified_fractions, include_synthetic=include_synthetic)
    for row in sol.risultati:
        if omissions and row["operatore"] == "po-to-ku-ro" and "delta" in row:
            _incomplete_total(row, row.get("voci_non_valutate", []) + omissions)
    avvisi.extend(sol.avvisi)
    if not facce:
        avvisi.append(f"nessuna altra faccia collegata trovata per {t.get('display_id') or key} (base {base})")
    risultato = {
        "tablet_id": key, "display_id": t.get("display_id") or key, "base": base,
        "collegamento": {"facce_collegate": facce, "n_facce_collegate": len(facce)},
        "soluzione": sol.risultati,
        **ev({"formula": "po-to-ku-ro: Δ = T − (Σ ku-ro locali + Σ sub-totali di contesto + Σ residui dopo ku-ro)",
              "facce_collegate": len(facce), "sub_totali_contesto": {k: _fs(v) for k, v in ctx.items()}},
             sum(r["campione_n"] for r in sol.risultati),
             "collegamento per base id + lettera di faccia; il sub-totale di contesto e' il ku-ro dichiarato dell'altra faccia, piu' le sue voci residue dopo l'ultimo ku-ro"),
    }
    return AlgorithmResult(
        "link_tablet_faces",
        {"tablet_id": key, "include_synthetic": include_synthetic,
         "use_unverified_fractions": use_unverified_fractions},
        ev({"formula": "Δ = T − (Σ ku-ro locali + Σ contesto)", "facce_collegate": len(facce)},
           sum(r["campione_n"] for r in sol.risultati),
           "verifica contabile tra facce; il collegamento per id non prova da solo che le facce appartengano allo stesso documento"),
        [risultato], avvisi)
