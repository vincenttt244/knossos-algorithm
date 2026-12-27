#!/usr/bin/env python3
"""corpus_tools.py - Strumenti di epigrafia computazionale sul corpus SQLite.

  1. kwic()               Concordanze posizionali (Key Word In Context) + statistiche di posizione
  2. kober()              Varianti morfologiche (metodo Kober): alternanze del suffisso finale + cluster Levenshtein
  3. compare_linear_b()   Mappatura sillabica LA->LB e confronto con un lessico LB curato (toponimi)
  4. export_*()           CSV, JSON strutturato, EpiDoc/TEI (non validato contro lo schema)

Rigore: tutti i risultati sono DISTRIBUZIONALI/COMBINATORI. Raggruppare due parole come 'stessa radice'
o trovare una forma LB simile NON dimostra parentela linguistica. Le fixture sintetiche sono escluse
per default (include_synthetic=False). Con corpus piccolo i numeri non sono statisticamente significativi.
"""
from __future__ import annotations

import csv
import io
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from fractions import Fraction
from typing import Dict, Iterable, List, Optional, Tuple

from knossos_contracts import CorpusScope
from database import PROV_SYNTHETIC, Database
from tokenizer import SignDB, Tokenizer, translit_to_glyphs


# ------------------------------------------------- funzioni pure (2026-12-11)
# Filtri/raggruppamenti deterministici su record gia' caricati (liste di
# dict, es. Database.list_tablets() o unita' dict). PURE: non mutano mai
# l'input in place, restituiscono sempre nuove liste/dict (copie). Il
# "tipo di documento" e' il codice derivato dall'ID (es. "Wc", "Zb", "Zg",
# "" per le tavolette senza suffisso): una classificazione di comodo
# dell'ID, non un'interpretazione del contenuto.
def _document_type(record: dict) -> str:
    rid = str(record.get("id") or record.get("display_id") or "").replace(" ", "").replace("+", "")
    site = str(record.get("site") or "")
    if site and rid.startswith(site):
        rest = rid[len(site):]
    else:
        rest = re.sub(r"^[A-Z]{1,3}", "", rid)  # prefisso di sito senza campo 'site'
    m = re.fullmatch(r"([A-Za-z]*)(\d+)[A-Za-z]*", rest)
    # "Wc2" -> "Wc", "Zb3" -> "Zb", "13" / "122B" -> "" (tavoletta, B = faccia).
    return m.group(1) if m else ""


def filter_records(records: List[dict], *, site: Optional[str] = None,
                   provenance: Optional[str] = None, tipo_documento: Optional[str] = None,
                   stato_conservazione: Optional[str] = None) -> List[dict]:
    """Filtra record per sito / provenienza / tipo di documento (codice ID)
    / stato di conservazione (chiave 'stato_conservazione' se presente nel
    record, altrimenti 'non_dichiarato'). Restituisce NUOVE copie."""
    out: List[dict] = []
    for r in records:
        if site is not None and str(r.get("site", "")).upper() != site.upper():
            continue
        if provenance is not None and r.get("provenance") != provenance:
            continue
        if tipo_documento is not None and _document_type(r) != tipo_documento:
            continue
        if stato_conservazione is not None and r.get("stato_conservazione", "non_dichiarato") != stato_conservazione:
            continue
        out.append(dict(r))
    return out


def group_records(records: List[dict], *, by: str = "site") -> Dict[str, List[dict]]:
    """Raggruppa record per chiave ('site', 'provenance', 'tipo_documento').
    Restituisce un NUOVO dict di NUOVE liste di copie; chiavi ordinate."""
    groups: Dict[str, List[dict]] = {}
    for r in records:
        key = _document_type(r) if by == "tipo_documento" else str(r.get(by, ""))
        groups.setdefault(key, []).append(dict(r))
    return {k: groups[k] for k in sorted(groups)}


def filter_units_by_conservation(units: List[dict], *, complete: Optional[bool] = None,
                                 restored: Optional[bool] = None) -> List[dict]:
    """Filtra unita' (dict da Database.units()) per completezza/restauro.
    Pura: restituisce nuove copie, mai mutazioni."""
    out: List[dict] = []
    for u in units:
        if complete is not None and bool(u.get("complete")) != complete:
            continue
        if restored is not None and bool(u.get("restored")) != restored:
            continue
        out.append(dict(u))
    return out


def summarize_records(records: List[dict]) -> dict:
    """Conteggi deterministici sui record, senza mutarli."""
    return {"n_record": len(records),
            "per_sito": {k: len(v) for k, v in group_records(records, by="site").items()},
            "per_provenienza": {k: len(v) for k, v in group_records(records, by="provenance").items()},
            "per_tipo_documento": {k: len(v) for k, v in group_records(records, by="tipo_documento").items()}}


class CorpusTools:
    def __init__(self, db: Database, signdb: Optional[SignDB] = None):
        self.db = db
        self.sd = signdb or SignDB.default()

    # ------------------------------------------------------------ utilita'
    @staticmethod
    def search_scope(include_synthetic):
        return CorpusScope("search", () if include_synthetic else (PROV_SYNTHETIC,))

    def _prov_clause(self, include_synthetic, alias="tb"):
        clause, args = self.search_scope(include_synthetic).predicate(alias)
        return (" AND " + clause if clause else ""), args

    def label(self, sign_id: Optional[str], glyph: str = "") -> str:
        if sign_id is None or sign_id == "None":   # "None" letterale: solo DB legacy, vedi database.repair_legacy_none_sign_ids
            return "[...]" if glyph not in ("|", "\U00010101", "\U00010100") else "|"
        if sign_id.startswith("DIV"):
            return "|"
        e = self.sd.by_id.get(sign_id)
        if e is None:
            return sign_id
        if e["category"] == "integer":
            return str(e["value"])
        if e["category"] == "fraction":
            return e.get("fraction_letter") or sign_id
        if e.get("translit"):
            return e["translit"]
        m = re.fullmatch(r"AB(\d{3})", sign_id)
        return "*" + str(int(m.group(1))) if m else sign_id

    def resolve_sign(self, q: str) -> Tuple[List[str], str]:
        """Accetta glifo, ID (AB118/A346/*118), sillaba (tu) o logogramma (VIR). Ritorna (sign_ids, nota)."""
        q = q.strip()
        if not q:
            return [], "query vuota"
        if len(q) == 1 and q in self.sd.by_glyph:
            e = self.sd.by_glyph[q]
            return [e["sign_id"]], f"glifo {e['codepoint']} = {e['sign_id']}"
        m = re.fullmatch(r"\*(\d+)", q)
        if m:
            n = int(m.group(1))
            q = f"A{n:03d}" if n >= 300 else f"AB{n:03d}"
        if q in self.sd.by_id:
            return [q], f"ID segno {q}"
        if q.lower() in self.sd.by_translit:
            return [self.sd.by_translit[q.lower()]["sign_id"]], f"sillaba '{q.lower()}' (valore LB-derivato)"
        if q.upper() in self.sd.by_logogram:
            e = self.sd.by_logogram[q.upper()]
            ids = [x["sign_id"] for x in self.sd.raw["linear_a_signs"].values()
                   if x["category"] == "logogram" and x.get("translit") == q.upper()]
            return ids, f"logogramma {q.upper()} (varianti: {', '.join(ids)})"
        return [], f"segno '{q}' non riconosciuto"

    # ================================================================ 1. KWIC
    def kwic(self, query: str, *, width: int = 4, include_synthetic: bool = False, limit: int = 1000) -> dict:
        ids, note = self.resolve_sign(query)
        if not ids:
            return self._render_kwic(query, ids, note, (), 0)
        # Serialize writers on this connection. External commits change
        # data_version: discard the whole attempt, including its SQL limit.
        for _ in range(3):
            with self.db._write_lock:
                epoch = self.db.snapshot_key()
                rows = self._matching_tokens(ids, include_synthetic, limit)
                total = len(rows)
                if limit >= 0 and total == limit:
                    clause, args = self._prov_clause(include_synthetic)
                    marks = ",".join("?" * len(ids))
                    total = self.db.con.execute(
                        "SELECT count(*) FROM tokens t "
                        "JOIN units u ON u.tablet_id=t.tablet_id AND u.seq=t.unit_seq "
                        "JOIN tablets tb ON tb.id=t.tablet_id "
                        f"WHERE t.sign_id IN ({marks}) {clause}", ids + args).fetchone()[0]
                contexts = self._contexts(rows, width, epoch)
                result = self._render_kwic(query, ids, note, contexts, total)
                if self.db.snapshot_key() == epoch:
                    return result
        raise RuntimeError("Corpus changed repeatedly during KWIC; retry")

    def _matching_tokens(self, ids, include_synthetic, limit):
        ph = ",".join("?" * len(ids))
        prov_sql, prov_args = self._prov_clause(include_synthetic)
        return self.db.con.execute(
            f"""SELECT t.tablet_id, t.idx, t.line, t.glyph, t.sign_id, t.pos_in_unit, t.unit_len,
                       u.utype, u.isolation, tb.display_id, tb.provenance
                FROM tokens t JOIN units u ON u.tablet_id=t.tablet_id AND u.seq=t.unit_seq
                JOIN tablets tb ON tb.id=t.tablet_id
                WHERE t.sign_id IN ({ph}) {prov_sql}
                ORDER BY t.tablet_id, t.idx LIMIT ?""", ids + prov_args + [limit]).fetchall()

    def _contexts(self, rows, width, epoch):
        # ORDER BY tablet_id, idx makes a single tablet buffer sufficient.
        previous = None
        for r in rows:
            if r["tablet_id"] != previous:
                previous = r["tablet_id"]
                toks = self.db.tokens(previous)
            # Avoid a PRAGMA for every tablet: only check early when the
            # index cannot be read. The final check covers same-size edits.
            if r["idx"] >= len(toks) and self.db.snapshot_key() != epoch:
                return
            yield (r, self._position_class(r), self._ctx(toks, r["idx"], -1, width),
                   self._ctx(toks, r["idx"], +1, width))

    def _render_kwic(self, query, ids, note, contexts, matched):
        occ, cnt = [], Counter()
        for r, cls, left, right in contexts:
            cnt[cls] += 1
            occ.append({"tavoletta": r["display_id"], "tablet_id": r["tablet_id"], "riga": r["line"],
                        "provenienza": r["provenance"],
                        "sinistra": [{"glifo": g, "lettura": l} for g, l in left],
                        "centro": {"glifo": r["glyph"], "sign_id": r["sign_id"], "lettura": self.label(r["sign_id"], r["glyph"])},
                        "destra": [{"glifo": g, "lettura": l} for g, l in right],
                        "posizione": cls})
        total = sum(cnt.values())
        stats = {k: {"n": v, "percentuale": round(100 * v / total, 1)} for k, v in cnt.most_common()}
        warn = None
        if total and total < 30:
            warn = f"Solo {total} occorrenze: le percentuali di posizione non sono statisticamente affidabili."
        if total < matched:
            warn = (f"Statistiche e tavolette sul campione restituito ({total}/{matched}). "
                    + (warn or "")).strip()
        return {"query": query, "sign_ids": ids, "nota": note, "totale": matched, "occorrenze": occ,
                "restituite": total, "troncato": total < matched,
                "base_statistiche": "occorrenze_restituite",
                "statistiche": stats, "avviso": warn,
                "tavolette_coinvolte": len({o["tablet_id"] for o in occ})}

    @staticmethod
    def _position_class(r) -> str:
        if r["utype"] == "segno_isolato":
            return "isolato_tra_divisori" if r["isolation"] == "strict" else "isolato_bordo_riga"
        if r["utype"] == "sigla_acrofonica":
            return "sigla_dopo_logogramma"
        if r["utype"] == "logogramma":
            return "logogramma"
        if r["utype"] == "quantita":
            return "numerale"
        if r["utype"] == "parola" and r["unit_len"] > 1:
            return "iniziale" if r["pos_in_unit"] == 0 else ("finale" if r["pos_in_unit"] == r["unit_len"] - 1 else "centrale")
        return "singolo_non_isolato"

    def _ctx(self, toks: List[dict], i: int, step: int, width: int) -> List[Tuple[str, str]]:
        out: List[Tuple[str, str]] = []
        j = i + step
        prev_line = toks[i]["line"]
        while 0 <= j < len(toks) and len(out) < width:
            t = toks[j]
            if t["line"] != prev_line:
                out.append(("\u23ce", "/"))          # a capo
                if len(out) >= width:
                    break
                prev_line = t["line"]
            out.append((t["glyph"], self.label(t["sign_id"], t["glyph"])))
            j += step
        return out[::-1] if step < 0 else out

    # ============================================================== 2. Kober
    @staticmethod
    def levenshtein(a: Tuple, b: Tuple) -> int:
        if a == b:
            return 0
        prev = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            cur = [i]
            for j, y in enumerate(b, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
            prev = cur
        return prev[-1]

    @staticmethod
    def common_prefix(a: Tuple, b: Tuple) -> int:
        n = 0
        for x, y in zip(a, b):
            if x != y:
                break
            n += 1
        return n

    def _words(self, include_synthetic: bool, only_complete: bool = True) -> Dict[Tuple[str, ...], dict]:
        prov_sql, prov_args = self._prov_clause(include_synthetic)
        sql = f"""SELECT u.tablet_id, u.sign_ids, u.prev_content, u.next_content, u.in_header, tb.display_id
                  FROM units u JOIN tablets tb ON tb.id=u.tablet_id
                  WHERE u.utype='parola' {'AND u.complete=1 AND u.restored=0' if only_complete else ''}
                  {prov_sql} ORDER BY u.tablet_id, u.seq"""
        return self._lexical_forms(self.db.con.execute(sql, prov_args))

    @staticmethod
    def _lexical_forms(rows):
        forms: Dict[Tuple[str, ...], dict] = {}
        for r in rows:
            key = tuple(r["sign_ids"].split())
            f = forms.setdefault(key, {"freq": 0, "tablets": set(), "roles": Counter()})
            f["freq"] += 1
            f["tablets"].add(r["display_id"])
            role = ("intestazione+" if r["in_header"] else "") + {
                "quantita": "→quantità", "logogramma": "→logogramma", "parola": "→parola",
                "fine": "→fine", "segno_isolato": "→segno_isolato", "lacuna": "→lacuna",
                "sigla_acrofonica": "→sigla"}.get(r["next_content"], "→" + str(r["next_content"]))
            f["roles"][role] += 1
        return forms

    def kober(self, *, min_len: int = 3, min_prefix: int = 2, max_dist: int = 2,
              include_synthetic: bool = False, min_freq: int = 1) -> dict:
        forms = {k: v for k, v in self._words(include_synthetic).items() if len(k) >= min_len and v["freq"] >= min_freq}
        lab = lambda k: "-".join(self.label(s) for s in k)

        def member(k):
            f = forms[k]
            return {"forma": lab(k), "sign_ids": list(k), "frequenza": f["freq"], "tavolette": sorted(f["tablets"])[:12],
                    "ruolo_dominante": f["roles"].most_common(1)[0][0], "ruoli": dict(f["roles"])}

        # (a) alternanza del solo segno finale: X-Y-Z vs X-Y-W
        stems: Dict[Tuple, List[Tuple]] = defaultdict(list)
        for k in forms:
            if len(k) >= 3:
                stems[k[:-1]].append(k)
        alt = []
        for stem, ks in stems.items():
            if len({k[-1] for k in ks}) >= 2:
                ms = sorted((member(k) for k in ks), key=lambda m: -m["frequenza"])
                alt.append({"radice": lab(stem), "suffissi": sorted({self.label(k[-1]) for k in ks}),
                            "membri": ms, "n_forme": len(ks),
                            "ruoli_coincidenti": len({m["ruolo_dominante"] for m in ms}) == 1})
        alt.sort(key=lambda g: (-g["n_forme"], g["radice"]))

        # (b) cluster Levenshtein (union-find), confronti solo entro bucket di prefisso comune
        keys = list(forms)
        parent = {k: k for k in keys}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        buckets: Dict[Tuple, List[Tuple]] = defaultdict(list)
        for k in keys:
            if len(k) >= min_prefix:
                buckets[k[:min_prefix]].append(k)
        for ks in buckets.values():
            for i in range(len(ks)):
                for j in range(i + 1, len(ks)):
                    a, b = ks[i], ks[j]
                    if abs(len(a) - len(b)) <= max_dist and self.levenshtein(a, b) <= max_dist:
                        parent[find(a)] = find(b)
        clusters: Dict[Tuple, List[Tuple]] = defaultdict(list)
        for k in keys:
            clusters[find(k)].append(k)
        cl = []
        for ks in clusters.values():
            if len(ks) >= 2:
                pref = ks[0]
                for k in ks[1:]:
                    pref = pref[:self.common_prefix(pref, k)]
                cl.append({"prefisso_comune": lab(pref), "n_forme": len(ks),
                           "membri": sorted((member(k) for k in ks), key=lambda m: -m["frequenza"])})
        cl.sort(key=lambda g: (-g["n_forme"], g["prefisso_comune"]))
        n_words = sum(f["freq"] for f in forms.values())
        return {"parametri": {"min_len": min_len, "min_prefix": min_prefix, "max_dist": max_dist,
                              "include_synthetic": include_synthetic, "solo_parole_complete": True},
                "forme_distinte": len(forms), "occorrenze_parole": n_words,
                "alternanze_suffisso_finale": alt, "cluster_levenshtein": cl,
                "avviso": ("Corpus troppo piccolo: i raggruppamenti sono solo illustrativi. "
                           "Importa il corpus completo (scraper.py corpus)." if n_words < 500 else None),
                "cautela": "Raggruppamento distribuzionale: NON dimostra radice comune ne' morfologia."}

    # ============================================================== 3. LA/LB
    LB_LEXICON = {
        ("pa", "i", "to"): ("Phaistos", "toponimo", "Pa-i-to, attestato in Lineare B (Cnosso)"),
        ("ko", "no", "so"): ("Knossos", "toponimo", "forma LB di Cnosso (lo spec citava 'ka-no-so')"),
        ("ku", "do", "ni", "ja"): ("Kydonia", "toponimo", "attestato in Lineare B"),
        ("a", "mi", "ni", "so"): ("Amnisos", "toponimo", "attestato in Lineare B"),
        ("tu", "ri", "so"): ("Tylissos", "toponimo", "attestato in Lineare B"),
        ("ru", "ki", "to"): ("Lyktos", "toponimo", "attestato in Lineare B"),
        ("su", "ki", "ri", "ta"): ("Sybrita", "toponimo", "attestato in Lineare B"),
    }

    def compare_linear_b(self, word: str, *, extra_lexicon: Optional[Dict[Tuple[str, ...], tuple]] = None) -> dict:
        """`word`: traslitterazione 'pa-i-to' oppure glifi LA."""
        tl_warn: List[str] = []
        if any(0x10600 <= ord(c) <= 0x1077F for c in word):
            glyphs = word
        else:
            glyphs, tl_warn = translit_to_glyphs(word.replace(" ", "-"), self.sd)
        signs = []
        for ch in glyphs:
            e = self.sd.by_glyph.get(ch)
            if not e or e["category"] not in ("syllabogram", "special", "logogram", "ligature"):
                continue
            lb = e.get("lb")
            signs.append({"glifo_LA": ch, "sign_id": e["sign_id"], "valore_LA_convenzionale": e.get("translit"),
                          "glifo_LB": lb["glyph"] if lb else None, "valore_LB": lb["value"] if lb else None,
                          "bennett": lb["bnum"] if lb else None})
        vals = tuple(s["valore_LB"] for s in signs)
        mappable = sum(1 for v in vals if v)
        reading = "-".join(v if v else "?" for v in vals)
        lex = dict(self.LB_LEXICON)
        lex.update(extra_lexicon or {})
        matches, near = [], []
        if all(vals):
            for k, (name, kind, note) in lex.items():
                if k == vals:
                    matches.append({"forma_LB": "-".join(k), "nome": name, "tipo": kind, "nota": note})
                elif len(k) == len(vals) and self.levenshtein(k, vals) == 1:
                    near.append({"forma_LB": "-".join(k), "nome": name, "distanza": 1,
                                 "nota": "differisce di un solo segno: SOLO suggestione grafica"})
        if tl_warn:
            verdict = "mappatura_LB_incompleta"
        elif matches:
            verdict = "corrispondenza_nel_lessico_LB_curato"
        elif near:
            verdict = "somiglianza_di_un_segno_con_lessico_LB_curato"
        elif signs and mappable == len(signs):
            verdict = "nessuna_corrispondenza_nel_lessico_LB_curato"
        else:
            verdict = "mappatura_LB_incompleta"
        return {"ingresso": word, "glifi": glyphs, "segni": signs, "lettura_LB_derivata": reading,
                "segni_mappabili": f"{mappable}/{len(signs)}", "esito": verdict,
                "corrispondenze": matches, "somiglianze": near, "avvisi": tl_warn,
                "nota_spec": ("In Unicode Lineare A non esiste AB052 (no): 'ka-no-so' non e' scrivibile con segni LA di valore "
                              "LB-derivato; in Lineare B Cnosso e' ko-no-so.") if word.lower() == "ka-no-so" else None,
                "cautela": ("La mappatura AB->B e' una convenzione di identita' grafica, non prova di valore fonetico in LA. "
                            "'Nessuna corrispondenza' dipende dal lessico curato (solo toponimi) e NON prova che la parola sia "
                            "esclusiva del substrato minoico.")}

    def lb_scan(self, *, include_synthetic: bool = False) -> List[dict]:
        out = []
        for key, f in self._words(include_synthetic, only_complete=True).items():
            vals = tuple(self.sd.by_id[s].get("lb", {}) and self.sd.by_id[s]["lb"]["value"] if self.sd.by_id[s].get("lb") else None
                         for s in key)
            if all(vals) and vals in self.LB_LEXICON:
                out.append({"parola_LA": "-".join(vals), "frequenza": f["freq"], "tavolette": sorted(f["tablets"]),
                            "lessico_LB": self.LB_LEXICON[vals][0]})
        return out

    # ================================================================ 4. Export
    def _unit_rows(self, tablet_ids: Iterable[str]) -> List[dict]:
        rows = []
        for tid in tablet_ids:
            tb = self.db.get_tablet(tid)
            if not tb:
                raise KeyError(f"tavoletta '{tid}' non trovata / tablet '{tid}' not found")
            for u in self.db.units(tid):
                rows.append({"tavoletta": tb["display_id"], "provenienza": tb["provenance"], "riga": u["line"],
                             "seq": u["seq"], "tipo": u["utype"], "glifi": u["glyphs"], "traslitterazione": u["translit"],
                             "sign_ids": u["sign_ids"], "isolamento": u["isolation"] or "",
                             "completa": u["complete"], "in_intestazione": u["in_header"]})
        return rows

    def export_csv(self, kind: str, *, tablet_ids: Optional[List[str]] = None, query: str = "", width: int = 4,
                   include_synthetic: bool = False) -> str:
        buf = io.StringIO()
        if kind == "kwic":
            # One ordered, epoch-checked read; SQLite LIMIT -1 is unlimited.
            res = self.kwic(query, width=width, include_synthetic=include_synthetic, limit=-1)
            w = csv.writer(buf)
            w.writerow(["tavoletta", "riga", "contesto_sinistro", "segno", "contesto_destro", "posizione", "provenienza", "totale", "troncato"])
            for o in res["occorrenze"]:
                w.writerow([o["tavoletta"], o["riga"], " ".join(x["lettura"] for x in o["sinistra"]),
                            o["centro"]["lettura"] + " " + o["centro"]["glifo"],
                            " ".join(x["lettura"] for x in o["destra"]), o["posizione"], o["provenienza"], res["totale"], res["troncato"]])
        else:
            rows = self._unit_rows(tablet_ids or self.db.corpus_ids(include_synthetic))
            w = csv.DictWriter(buf, fieldnames=list(rows[0]) if rows else ["tavoletta"])
            w.writeheader()
            w.writerows(rows)
        return buf.getvalue()

    def export_json(self, tablet_ids: Optional[List[str]] = None, include_synthetic: bool = False) -> dict:
        tabs = []
        for tid in tablet_ids or self.db.corpus_ids(include_synthetic):
            tb = self.db.get_tablet(tid)
            if not tb:
                raise KeyError(f"tavoletta '{tid}' non trovata / tablet '{tid}' not found")
            lines: Dict[int, List[dict]] = defaultdict(list)
            for u in self.db.units(tid):
                lines[u["line"]].append({"type": u["utype"], "glyphs": u["glyphs"], "translit": u["translit"],
                                         "signs": u["sign_ids"].split(), "complete": bool(u["complete"])})
            tabs.append({"id": tb["display_id"], "provenance": tb["provenance"], "source": tb["source"],
                         "verification": tb["verification"],
                         "edition": [{"n": n, "units": us} for n, us in sorted(lines.items())]})
        return {"standard": "EpiDoc-ready JSON (struttura ispirata a TEI/EpiDoc, non normativa)",
                "script": "Linear A", "tablets": tabs}

    TEI = "http://www.tei-c.org/ns/1.0"

    def export_epidoc(self, tablet_id: str) -> str:
        tb = self.db.get_tablet(tablet_id)
        if not tb:
            raise KeyError(tablet_id)
        ET.register_namespace("", self.TEI)
        q = lambda t: f"{{{self.TEI}}}{t}"
        root = ET.Element(q("TEI"))
        hdr = ET.SubElement(root, q("teiHeader"))
        fd = ET.SubElement(hdr, q("fileDesc"))
        ts = ET.SubElement(fd, q("titleStmt"))
        ET.SubElement(ts, q("title")).text = f"Linear A {tb['display_id']}"
        ps = ET.SubElement(fd, q("publicationStmt"))
        ET.SubElement(ps, q("p")).text = "Esportazione automatica; EpiDoc-ready ma non validata contro lo schema."
        sd = ET.SubElement(fd, q("sourceDesc"))
        ET.SubElement(sd, q("p")).text = f"Provenienza: {tb['provenance']}. Fonte: {tb['source']}. Verifica: {tb['verification']}"
        body = ET.SubElement(ET.SubElement(root, q("text")), q("body"))
        div = ET.SubElement(body, q("div"), {"type": "edition", "{http://www.w3.org/XML/1998/namespace}lang": "x-linear-a"})
        ab = ET.SubElement(div, q("ab"))
        cur = None
        toks_by_unit: Dict[int, List[dict]] = defaultdict(list)
        for t in self.db.tokens(tablet_id):
            toks_by_unit[t["unit_seq"]].append(t)
        for u in self.db.units(tablet_id):
            if u["line"] != cur:
                cur = u["line"]
                ET.SubElement(ab, q("lb"), {"n": str(cur)})
            ts_ = toks_by_unit[u["seq"]]
            ut = u["utype"]
            if ut == "divisore":
                ET.SubElement(ab, q("g"), {"type": "word-divider"}).text = u["glyphs"]
            elif ut == "lacuna":
                ET.SubElement(ab, q("gap"), {"reason": "lost", "extent": "unknown"})
            elif ut == "quantita":
                val = Fraction(0)
                ok = True
                for t in ts_:
                    e = self.sd.by_id.get(t["sign_id"])
                    v = e.get("value") if e else None
                    if v is None:
                        ok = False
                    else:
                        val += Fraction(v)
                attrs = {"value": str(float(val)) if val.denominator != 1 else str(int(val))} if ok else {}
                ET.SubElement(ab, q("num"), attrs).text = u["glyphs"]
            elif ut in ("parola", "segno_isolato", "sigla_acrofonica", "segno_singolo"):
                w = ET.SubElement(ab, q("w"), {"n": u["translit"], "type": ut})
                for t in ts_:
                    ET.SubElement(w, q("g"), {"ref": f"#{t['sign_id']}", "type": t["ttype"]}).text = t["glyph"]
            else:  # logogramma, non classificato
                ET.SubElement(ab, q("g"), {"ref": f"#{u['sign_ids']}", "type": ut}).text = u["glyphs"]
        ET.indent(root)
        return ET.tostring(root, encoding="unicode", xml_declaration=False)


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

    db = Database(":memory:")
    db.seed(include_user_seed=False)                  # test sulla logica degli strumenti: solo HT1/HT13 + fixture
    ct = CorpusTools(db)
    # --- corpus di TEST per Kober (dati interni al test, mai nel DB di produzione)
    db.add_tablet("TESTK1", "ka-ta-ru 3\nka-ta-ne 2\nka-ta-ru 5\nsa-ma-ro VIN 1\nsa-ma-re VIN 2\nku-ro 13",
                  mode="translit", provenance="fixture_sintetica", source="test")
    print("== KWIC ==")
    r = ct.kwic("𐙂")
    check("KWIC su 𐙂 (ku): occorrenze reali trovate (HT1 KU-PA3-NU, HT13 ku-ro/ku-*79-ni)", r["totale"] >= 3, str(r["totale"]))
    check("KWIC: percentuali di posizione sommano a ~100", abs(sum(v["percentuale"] for v in r["statistiche"].values()) - 100) < 0.5)
    check("KWIC: avviso di campione ridotto", r["avviso"] is not None)
    r = ct.kwic("*118")
    check("KWIC AB118: HT13 da-si-*118 in posizione finale", r["totale"] == 1 and r["occorrenze"][0]["posizione"] == "finale")
    check("KWIC AB118 esclude le fixture sintetiche per default", ct.kwic("AB118", include_synthetic=True)["totale"] > 1)
    r = ct.kwic("𐙓")
    check("KWIC risolve 𐙓 come AB188 (non AB118)", r["sign_ids"] == ["AB188"])
    r = ct.kwic("te", width=3)
    check("KWIC 'te': TE isolato tra divisori in HT13", any(o["posizione"] == "isolato_tra_divisori" for o in r["occorrenze"]))
    check("KWIC: query ignota gestita", ct.kwic("zzz")["totale"] == 0)
    print("== Kober ==")
    k = ct.kober(include_synthetic=True, min_prefix=2, max_dist=1)
    alts = {g["radice"]: g for g in k["alternanze_suffisso_finale"]}
    check("Kober: ka-ta-ru/ka-ta-ne = alternanza finale con radice ka-ta", "ka-ta" in alts and set(alts["ka-ta"]["suffissi"]) == {"ru", "ne"})
    check("Kober: ruolo posizionale per variante (→quantità)", "→quantità" in alts["ka-ta"]["membri"][0]["ruolo_dominante"])
    check("Kober: sa-ma-ro / sa-ma-re (→logogramma) raggruppati", "sa-ma" in alts)
    check("Kober: cluster Levenshtein contiene le varianti", any("ka-ta-ru" in [m["forma"] for m in c["membri"]] for c in k["cluster_levenshtein"]))
    check("Kober: senza sintetiche nessun gruppo spurio", ct.kober()["alternanze_suffisso_finale"] == [])
    check("Levenshtein su sequenze", CorpusTools.levenshtein(("a", "b", "c"), ("a", "b", "d")) == 1
          and CorpusTools.levenshtein(("a",), ()) == 1)
    check("Kober: avviso corpus piccolo", k["avviso"] is not None)
    print("== Confronto Lineare B ==")
    r = ct.compare_linear_b("pa-i-to")
    check("pa-i-to = Phaistos nel lessico LB curato", r["esito"] == "corrispondenza_nel_lessico_LB_curato"
          and r["corrispondenze"][0]["nome"] == "Phaistos")
    check("mappa ogni segno su glifo LB (pa -> 𐀞)", r["segni"][0]["glifo_LB"] == "𐀞")
    r = ct.compare_linear_b("ku-ro")
    check("ku-ro: nessuna corrispondenza nel lessico, con cautela esplicita", r["esito"] == "nessuna_corrispondenza_nel_lessico_LB_curato"
          and "NON prova" in r["cautela"])
    r = ct.compare_linear_b("ka-no-so")
    check("ka-no-so: AB052 (no) assente in LA Unicode -> mappatura incompleta + nota sullo spec",
          r["esito"] == "mappatura_LB_incompleta" and r["nota_spec"] and r["avvisi"])
    r = ct.compare_linear_b("ku-*79-ni")
    check("*79 senza equivalente LB -> mappatura incompleta", r["esito"] == "mappatura_LB_incompleta" and r["segni_mappabili"] == "2/3")
    print("== Export ==")
    csv_text = ct.export_csv("units", tablet_ids=["HT1"])
    check("CSV unita' HT1 con intestazione e righe", csv_text.splitlines()[0].startswith("tavoletta") and len(csv_text.splitlines()) > 5)
    check("CSV KWIC", "contesto_sinistro" in ct.export_csv("kwic", query="ku"))
    js = ct.export_json(["HT13"])
    check("JSON strutturato: tavoletta, edizione per righe", js["tablets"][0]["id"] == "HT 13" and js["tablets"][0]["edition"][0]["n"] == 1)
    xml = ct.export_epidoc("HT13")
    ET.fromstring(xml)
    check("EpiDoc: XML ben formato con <lb>, <w>, <num>, <gap>", all(t in xml for t in ("<lb ", "<w ", "<num", "<gap")))
    check("EpiDoc: totale ku-ro 130.5 come @value", 'value="130.5"' in xml, xml[:0])
    print("== con il seed utente (non verificato) ==")
    dbu = Database(":memory:")
    dbu.seed()
    r = CorpusTools(dbu).kwic("*118")
    pos = {o["posizione"] for o in r["occorrenze"]}
    prov = {o["provenienza"] for o in r["occorrenze"]}
    check("KWIC AB118 sul corpus + seed utente: posizioni isolato_tra_divisori (HT24b) e finale (HT13, KH10)", {"isolato_tra_divisori", "finale"} <= pos, str(pos))
    check("ogni occorrenza riporta la provenienza: i dati non verificati restano distinguibili", "seed_utente_non_verificato" in prov and "trascrizione_secondaria" in prov, str(prov))
    print("== funzioni pure: filtri/raggruppamenti (2026-12-11) ==")
    recs = [{"id": "HT13", "display_id": "HT 13", "site": "HT", "provenance": "corpus_lineara_xyz"},
            {"id": "KEWc2", "display_id": "KE Wc 2", "site": "KE", "provenance": "corpus_lineara_xyz"},
            {"id": "SYZb3", "display_id": "SY Zb 3", "site": "SY", "provenance": "seed_utente_non_verificato"}]
    import copy as _copy
    _orig = _copy.deepcopy(recs)
    check("filter_records per sito: solo HT, restituisce copie (non gli stessi oggetti)",
          [r["id"] for r in filter_records(recs, site="HT")] == ["HT13"]
          and filter_records(recs, site="HT")[0] is not recs[0])
    check("filter_records per tipo_documento: 'Wc' = KEWc2, 'Zb' = SYZb3, '' = HT13",
          [r["id"] for r in filter_records(recs, tipo_documento="Wc")] == ["KEWc2"]
          and [r["id"] for r in filter_records(recs, tipo_documento="Zb")] == ["SYZb3"]
          and [r["id"] for r in filter_records(recs, tipo_documento="")] == ["HT13"])
    check("filter_records per provenienza + sito combinati",
          [r["id"] for r in filter_records(recs, provenance="corpus_lineara_xyz", site="KE")] == ["KEWc2"])
    g = group_records(recs, by="site")
    check("group_records per sito: chiavi ordinate, gruppi con copie",
          list(g) == ["HT", "KE", "SY"] and len(g["HT"]) == 1 and g["HT"][0] is not recs[0])
    check("group_records per tipo_documento", sorted(group_records(recs, by="tipo_documento")) == ["", "Wc", "Zb"])
    check("filter_records / group_records NON mutano l'input in place", recs == _orig)
    _mut = filter_records(recs, site="HT")
    _mut[0]["site"] = "XX"
    check("modificare il risultato non tocca l'input (copie profonde dei record)",
          recs[0]["site"] == "HT")
    _units = db.units("HT13")
    check("filter_units_by_conservation: complete=True restituisce solo unita' complete, senza mutare",
          all(u["complete"] for u in filter_units_by_conservation(_units, complete=True))
          and len(filter_units_by_conservation(_units, complete=True)) < len(_units)
          and len(_units) == len(db.units("HT13")))
    check("summarize_records: n e conteggi per sito/provenienza",
          summarize_records(recs)["n_record"] == 3 and summarize_records(recs)["per_sito"]["HT"] == 1)
    print(f"-- corpus_tools: {ok} OK, {fail} FAIL")
    return fail


if __name__ == "__main__":
    raise SystemExit(1 if _selftest() else 0)
