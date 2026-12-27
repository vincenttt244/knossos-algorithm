#!/usr/bin/env python3
"""tokenizer.py - Tokenizzazione Unicode della Lineare A (U+10600-U+1077F, U+10100-U+1013F).

Principio epistemico: questo modulo produce SOLO dati epigrafici (identita' del segno,
codepoint, classe, valore numerico, traslitterazione convenzionale). Nessuna interpretazione:
le ipotesi stanno in analyzer.py.

Due ingressi:
  * glifi Unicode        -> Tokenizer.parse("𐙂𐘁 𐙇 𐄇")
  * traslitterazione     -> Tokenizer.parse("ku-ro VIR 1")  (convertita in glifi, poi tokenizzata)
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction
from itertools import pairwise
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DIVIDER_DOT = "\U00010101"
DIVIDER_LINE = "\U00010100"
LACUNA_ALIAS = "\U0001076B"          # NON assegnato in Unicode: alias dello spec (convenzione di lineara.xyz)
UNMAPPED = "\uFFFD"                  # segno della traslitterazione senza glifo: NON si scarta in silenzio (parola resa incompleta)
LA_RANGE = (0x10600, 0x1077F)
AEGEAN_NUM_RANGE = (0x10107, 0x10133)


class TokenType(str, Enum):
    SYLLABOGRAM = "sillabogramma"
    LOGOGRAM = "logogramma"
    LIGATURE = "legatura"
    SPECIAL = "segno_speciale_raro"
    INTEGER = "numero_intero_egeo"
    FRACTION = "frazione_unitaria"
    DIVIDER = "divisore"
    LACUNA = "lacuna"
    UNKNOWN = "non_classificato"


class UnitType(str, Enum):
    WORD = "parola"
    ISOLATED = "segno_isolato"          # 1 segno tra divisori
    SIGLA = "sigla_acrofonica"          # 1 sillabogramma subito dopo un logogramma
    SINGLE = "segno_singolo"            # 1 segno non classificabile come sopra
    LOGOGRAM = "logogramma"
    QUANTITY = "quantita"
    LACUNA = "lacuna"
    DIVIDER = "divisore"
    UNKNOWN = "non_classificato"


_CAT2TYPE = {
    "syllabogram": TokenType.SYLLABOGRAM, "logogram": TokenType.LOGOGRAM,
    "ligature": TokenType.LIGATURE, "special": TokenType.SPECIAL,
    "fraction": TokenType.FRACTION, "integer": TokenType.INTEGER,
    "divider": TokenType.DIVIDER,
}
_WORD_FORMING = (TokenType.SYLLABOGRAM, TokenType.LIGATURE, TokenType.SPECIAL)


# ----------------------------------------------------------------------- dati
@dataclass
class Token:
    glyph: str
    ttype: TokenType
    sign_id: Optional[str] = None
    codepoint: Optional[str] = None
    translit: Optional[str] = None
    lb_value: Optional[str] = None
    value: Optional[Fraction] = None          # numeri e frazioni
    line: int = 1
    index: int = 0
    space_before: bool = False
    restored: bool = False                    # tra [ ] = restituzione editoriale
    components: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    # --- tracciabilita' non distruttiva (2026-12-11, upgrade tecnico) ---
    # raw: token grezzo originale prima della normalizzazione (glifo o
    # stringa di traslitterazione di partenza); integrity: flag di
    # integrita'/lacuna ("integro", "lacuna", "separatore", "legatura",
    # "restituito", "non_mappato", "incerto", "frazione_non_valorizzata").
    # document_id / site / metadata: metadati del documento/sito di
    # provenienza, se noti al momento del parsing (None = non noti, mai
    # inventati). Nessun campo qui e' un'interpretazione linguistica.
    raw: Optional[str] = None
    integrity: str = "integro"
    document_id: Optional[str] = None
    site: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Serializzazione non distruttiva: token normalizzato + grezzo +
        flag di integrita' + metadati. Non scarta informazione epigrafica."""
        return {"glifo": self.glyph, "raw": self.raw if self.raw is not None else self.glyph,
                "tipo": self.ttype.value, "sign_id": self.sign_id,
                "codepoint": self.codepoint, "traslitterazione": self.translit,
                "valore_lb": self.lb_value,
                "valore": str(self.value) if self.value is not None else None,
                "riga": self.line, "indice": self.index, "spazio_prima": self.space_before,
                "restituito": self.restored, "integrita": self.integrity,
                "componenti": list(self.components), "flag": list(self.flags),
                "avvisi": list(self.warnings),
                "documento": self.document_id, "sito": self.site,
                "metadati": dict(self.metadata)}

    @property
    def label(self) -> str:
        """Etichetta leggibile: traslitterazione se nota, altrimenti l'ID del segno."""
        if self.ttype == TokenType.LACUNA:
            return "[...]"
        if self.ttype == TokenType.DIVIDER:
            return "|"
        if self.ttype in (TokenType.INTEGER, TokenType.FRACTION):
            return str(self.value) if self.value is not None else (self.translit or self.sign_id or "?")
        if self.translit:
            return self.translit
        m = re.fullmatch(r"AB(\d{3})", self.sign_id or "")
        if m:                                   # convenzione: *79 per AB079 senza valore noto
            return "*" + str(int(m.group(1)))
        m = re.fullmatch(r"A(\d{3})", self.sign_id or "")
        if m:
            return "*" + m.group(1)
        return self.sign_id or self.glyph


@dataclass
class Unit:
    utype: UnitType
    tokens: List[Token]
    line: int
    left: str = "line_start"       # tipo dell'unita' precedente
    right: str = "line_end"        # tipo dell'unita' successiva
    isolation: Optional[str] = None  # "strict" | "soft" | None

    @property
    def sign_ids(self) -> List[Optional[str]]:
        """ID dei segni dell'unita'; None = segno ignoto / lacuna (in memoria).
        In DB (units.sign_ids) i None NON vengono memorizzati: la stringa
        contiene solo gli ID noti ('' se nessuno), vedi database._store_structure."""
        return [t.sign_id for t in self.tokens]

    @property
    def glyphs(self) -> str:
        return "".join(t.glyph for t in self.tokens)

    @property
    def translit(self) -> str:
        if self.utype == UnitType.QUANTITY:
            v, n = self.quantity()
            return f"{v}" + (f"(+{n} frazioni non valorizzate)" if n else "")
        return "-".join(t.label for t in self.tokens)

    def quantity(self) -> Tuple[Fraction, int]:
        """(somma dei valori noti, numero di frazioni senza valore)."""
        tot, unvalued = Fraction(0), 0
        for t in self.tokens:
            if t.value is None:
                unvalued += 1
            else:
                tot += t.value
        return tot, unvalued

    def to_dict(self, metadata: Optional[Dict[str, Any]] = None) -> dict:
        d = {"tipo": self.utype.value, "linea": self.line, "glifi": self.glyphs,
             "traslitterazione": self.translit, "sign_ids": self.sign_ids,
             "contorno": [self.left, self.right],
             "token": [t.to_dict() for t in self.tokens]}
        if self.isolation:
            d["isolamento"] = self.isolation
        # Metadati del documento/sito: espliciti se passati, altrimenti
        # ereditati dal primo token che li porta (mai inventati).
        md = dict(metadata) if metadata else {}
        if not md and self.tokens:
            t0 = self.tokens[0]
            if t0.document_id or t0.site or t0.metadata:
                md = {"documento": t0.document_id, "sito": t0.site, **t0.metadata}
        if md:
            d["metadati_documento"] = md
        return d


@dataclass
class Inscription:
    tokens: List[Token]
    lines: List[List[Unit]]
    warnings: List[str]
    document_id: Optional[str] = None
    site: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def units(self) -> List[Unit]:
        return [u for ln in self.lines for u in ln]

    def to_dict(self) -> dict:
        return {"documento": self.document_id, "sito": self.site, "metadati": dict(self.metadata),
                "avvisi": list(self.warnings),
                "unita": [u.to_dict() for u in self.units]}


# ------------------------------------------------------------------ SignDB
class SignDB:
    def __init__(self, path: Optional[str] = None):
        p = Path(path) if path else Path(__file__).resolve().parent / "signs_db.json"
        with open(p, encoding="utf-8") as f:
            self.raw = json.load(f)
        self.meta = self.raw["meta"]
        self.by_glyph: Dict[str, dict] = {}
        self.by_id: Dict[str, dict] = {}
        self.by_translit: Dict[str, dict] = {}
        self.by_logogram: Dict[str, dict] = {}
        self.by_fraction_letter: Dict[str, dict] = {}
        self.int_glyph: Dict[int, str] = {}
        for section in ("linear_a_signs", "aegean"):
            for e in self.raw[section].values():
                self.by_glyph[e["glyph"]] = e
                self.by_id.setdefault(e["sign_id"], e)
                if e["category"] == "integer":
                    self.int_glyph[e["value"]] = e["glyph"]
                if e["category"] == "syllabogram" and e.get("translit") and "variant_of" not in e:
                    self.by_translit.setdefault(e["translit"], e)
                if e["category"] == "logogram" and e.get("translit") in {"VIR", "VIN", "GRA", "OLIV", "OLE"}:
                    # preferisci la forma base (prima in ordine di codepoint non-variante)
                    self.by_logogram.setdefault(e["translit"], e)
                if e["category"] == "fraction":
                    self.by_fraction_letter[e["fraction_letter"]] = e
        self.operators = self.raw["operators"]
        self.discrepancies = {d["spec_glyph"]: d for d in self.raw["spec_discrepancies"]}
        self.legacy_aliases = self.raw.get("legacy_glyph_aliases", {})

    _default: Optional["SignDB"] = None

    @classmethod
    def default(cls) -> "SignDB":
        if cls._default is None:
            cls._default = cls()
        return cls._default

    def operator_glyphs(self, name: str) -> str:
        return "".join(self.by_id[i]["glyph"] for i in self.operators[name]["ids"])

    def verify_against_unicode(self) -> List[str]:
        """Confronta ogni voce del DB con il nome Unicode ufficiale. Ritorna gli errori."""
        errs = []
        for sec in ("linear_a_signs", "aegean"):
            for key, e in self.raw[sec].items():
                try:
                    n = unicodedata.name(e["glyph"])
                except ValueError:
                    errs.append(f"{key}: codepoint senza nome Unicode")
                    continue
                if n != e["unicode_name"]:
                    errs.append(f"{key}: nome DB '{e['unicode_name']}' != Unicode '{n}'")
                if f"{ord(e['glyph']):X}" != key:
                    errs.append(f"{key}: chiave non coincide col glifo")
        return errs


# ---------------------------------------------------- traslitterazione -> glifi
_TRANSLIT_RE = re.compile(r"""
  (?P<lig>\[[^\[\]\n]*\+[^\[\]\n]*\])
 |(?P<lac>\[(?:…|\.\.\.|\?)\]|…|\.\.\.)
 |(?P<br>[\[\]])
 |(?P<nl>\n)
 |(?P<ws>[ \t\r]+)
 |(?P<div>[|\U00010100\U00010101])
 |(?P<num>\d+(?:/\d+)?)
 |(?P<lig2>[A-Za-z][A-Za-z0-9]*(?:\+[A-Za-z][A-Za-z0-9]*)+)
 |(?P<sid>\*\d+|AB\d{3}[A-Z]?|A\d{3}[A-Z]?(?:-\d+)?)
 |(?P<logo>[A-Z][A-Z0-9]*)
 |(?P<syl>[a-z][a-z0-9]*)
 |(?P<hy>-)
 |(?P<oth>.)
""", re.X | re.S)


def _sid_normalize(raw: str) -> str:
    if raw.startswith("*"):
        n = int(raw[1:])
        return f"A{n:03d}" if n >= 300 else f"AB{n:03d}"
    return raw


def translit_to_glyphs(text: str, db: Optional[SignDB] = None) -> Tuple[str, List[str]]:
    """Converte la traslitterazione convenzionale in una stringa di glifi. Ritorna (glifi, avvisi)."""
    db = db or SignDB.default()
    out: List[str] = []
    warns: List[str] = []

    def glyph_for_syl(s: str) -> Optional[str]:
        e = db.by_translit.get(s)
        return e["glyph"] if e else None

    for m in _TRANSLIT_RE.finditer(text):
        k, v = m.lastgroup, m.group()
        if k in ("nl", "ws", "div", "br", "lac"):
            out.append(DIVIDER_DOT if k == "div" else v)
        elif k == "hy":
            continue
        elif k in ("lig", "lig2"):
            comps = []
            parts = v[1:-1].split("+") if k == "lig" else v.split("+")
            for c in parts:
                c = c.strip()
                g = glyph_for_syl(c.lower())
                if g is None and c.upper() in db.by_logogram:
                    g = db.by_logogram[c.upper()]["glyph"]
                if g is None and _sid_normalize(c) in db.by_id:
                    g = db.by_id[_sid_normalize(c)]["glyph"]
                if g is None:
                    warns.append(f"legatura: componente '{c}' non risolvibile")
                    g = "?"
                comps.append(g)
            out.append("[" + "+".join(comps) + "]")
        elif k == "num":
            if "/" in v:
                if v == "1/2" and "J" in db.by_fraction_letter:
                    out.append(db.by_fraction_letter["J"]["glyph"])
                else:
                    warns.append(f"frazione ASCII '{v}' senza glifo noto")
                    out.append(UNMAPPED)
            else:
                digits = v.lstrip("0")
                if not digits:
                    warns.append("numero <= 0 ignorato")
                    continue
                if len(digits) > len(str(max(db.int_glyph, default=0))):
                    raise ValueError("Numero fuori dall'intervallo dei glifi numerici / Number outside supported numeral range")
                place = 10 ** (len(digits) - 1)
                for ch in digits:
                    d = int(ch)
                    if d:
                        glyph = db.int_glyph.get(d * place)
                        if glyph is None:
                            raise ValueError("Numero fuori dall'intervallo dei glifi numerici / Number outside supported numeral range")
                        out.append(glyph)
                    place //= 10
        elif k == "sid":
            sid = _sid_normalize(v)
            if sid in db.by_id:
                out.append(db.by_id[sid]["glyph"])
            else:
                warns.append(f"ID segno '{v}' non presente in Unicode/DB")
                out.append(UNMAPPED)
        elif k == "logo":
            if v in db.by_logogram:
                out.append(db.by_logogram[v]["glyph"])
            elif v in db.by_fraction_letter:
                out.append(db.by_fraction_letter[v]["glyph"])
            else:
                warns.append(f"logogramma/lettera '{v}' non mappato")
                out.append(UNMAPPED)
        elif k == "syl":
            g = glyph_for_syl(v)
            if g:
                out.append(g)
            else:
                warns.append(f"sillaba '{v}' senza segno (LB-derivato) nel DB")
                out.append(UNMAPPED)
        else:
            warns.append(f"carattere non riconosciuto in traslitterazione: {v!r}")
    return "".join(out), warns


# ------------------------------------------------------------------ Tokenizer
_GLYPH_RE = re.compile(r"""
  (?P<lig>\[[^\[\]\n]*\+[^\[\]\n]*\])
 |(?P<lac>\[(?:…|\.\.\.|\?)\]|…|\.\.\.|\U0001076B)
 |(?P<lb>\[)
 |(?P<rb>\])
 |(?P<nl>\n)
 |(?P<ws>[ \t\r]+)
 |(?P<ch>.)
""", re.X | re.S)


@dataclass(frozen=True)
class UnitProjection:
    seq: int
    unit: Unit
    previous_content: str
    next_content: str
    in_header: bool
    preservation_complete: bool
    restored: bool

    def storage_row(self, key):
        u = self.unit
        return (key, self.seq, u.line, u.utype.value, u.glyphs, u.translit,
                " ".join(s for s in u.sign_ids if s is not None),
                u.isolation, u.left, u.right, self.previous_content, self.next_content,
                int(self.in_header), int(self.preservation_complete), int(self.restored))


def _content_neighbors(units, indices, boundary):
    # Content spans lines; the separate left/right fields remain line-local.
    neighbors = [boundary] * len(units)
    for i in indices:
        neighbors[i] = boundary
        if units[i].utype != UnitType.DIVIDER:
            boundary = units[i].utype.value
    return neighbors


def project_units(ins: Inscription):
    flat = ins.units
    indices = range(len(flat))
    previous = _content_neighbors(flat, indices, "inizio")
    following = _content_neighbors(flat, reversed(indices), "fine")
    by_idx = {t.index: t for t in ins.tokens}
    header = True
    for seq, u in enumerate(flat):
        if u.utype == UnitType.QUANTITY:
            header = False
        complete = int(u.utype not in (UnitType.UNKNOWN, UnitType.LACUNA))
        first, last = u.tokens[0], u.tokens[-1]
        if u.utype == UnitType.WORD:
            lt, rt = by_idx.get(first.index - 1), by_idx.get(last.index + 1)
            if any(t.ttype == TokenType.UNKNOWN or t.restored for t in u.tokens):
                complete = 0
            if lt is not None and lt.ttype == TokenType.LACUNA and not first.space_before:
                complete = 0
            if rt is not None and rt.ttype == TokenType.LACUNA and not rt.space_before:
                complete = 0
        yield UnitProjection(seq, u, previous[seq], following[seq], header,
                             bool(complete), any(t.restored for t in u.tokens))


class Tokenizer:
    def __init__(self, db: Optional[SignDB] = None, *, legacy_aliases: bool = False,
                 space_separates_words: bool = True,
                 fraction_overrides: Optional[Dict[str, str]] = None):
        self.db = db or SignDB.default()
        self.legacy_aliases = legacy_aliases
        self.space_separates_words = space_separates_words
        self.fraction_overrides = {k: Fraction(v) for k, v in (fraction_overrides or {}).items()}

    # ---- singolo glifo -> Token
    def _token_from_glyph(self, g: str) -> Token:
        e = self.db.by_glyph.get(g)
        if e is None:
            t = Token(g, TokenType.UNKNOWN, codepoint=f"U+{ord(g):05X}" if len(g) == 1 else None,
                      raw=g, integrity="non_mappato")
            t.warnings.append(f"glifo {g!r} non presente nel DB (fuori dai blocchi gestiti o non assegnato)")
            return t
        tt = _CAT2TYPE[e["category"]]
        t = Token(g, tt, sign_id=e["sign_id"], codepoint=e["codepoint"], translit=e.get("translit"),
                  raw=g, integrity="integro")
        if e.get("lb"):
            t.lb_value = e["lb"]["value"]
        if e["category"] == "integer":
            t.value = Fraction(e["value"])
        elif e["category"] == "fraction":
            v = self.fraction_overrides.get(e["sign_id"]) or e.get("value")
            t.value = Fraction(v) if v is not None else None
            if t.value is None:
                t.flags.append("frazione_non_valorizzata")
                t.integrity = "frazione_non_valorizzata"
        if tt == TokenType.LOGOGRAM:
            t.integrity = "logogramma"
        elif tt == TokenType.DIVIDER:
            t.integrity = "separatore"
        # discrepanze note rispetto allo spec
        d = self.db.discrepancies.get(g)
        if d:
            t.warnings.append(
                f"DISCREPANZA SPEC: {d['unicode_fact']} (lo spec indicava: {d['spec_claim']}). {d['action']}")
        al = self.db.legacy_aliases.get(g)
        if al and self.legacy_aliases:
            claimed = self.db.by_id[al["as_sign_id"]]
            t.sign_id, t.ttype, t.translit = claimed["sign_id"], _CAT2TYPE[claimed["category"]], claimed.get("translit")
            t.flags.append(f"alias_forzato:{al['actual_sign_id']}->{al['as_sign_id']}")
        return t

    # ---- testo di glifi -> token
    def tokenize(self, text: str) -> Tuple[List[Token], List[str]]:
        toks: List[Token] = []
        warns: List[str] = []
        line, space, depth = 1, False, 0
        for m in _GLYPH_RE.finditer(text):
            k, v = m.lastgroup, m.group()
            if k == "nl":
                line += 1
                space = False
                if depth:
                    warns.append(f"riga {line - 1}: parentesi [ non chiusa a fine riga")
                    depth = 0
                continue
            if k == "ws":
                space = True
                continue
            if k == "lb":
                depth += 1
                continue
            if k == "rb":
                if depth == 0:
                    warns.append(f"riga {line}: ] senza [ corrispondente")
                else:
                    depth -= 1
                continue
            if k == "ch" and v == "|":      # alias ASCII del divisore
                t = Token(v, TokenType.DIVIDER, sign_id="DIV-DOT", line=line, space_before=space,
                          raw=v, integrity="separatore")
                t.flags.append("alias_ascii_divisore")
                toks.append(t)
                toks[-1].restored = depth > 0
                space = False
                continue
            if k == "lac":
                t = Token(v, TokenType.LACUNA, line=line, space_before=space, restored=False,
                          raw=v, integrity="lacuna")
                if v == LACUNA_ALIAS:
                    t.warnings.append("U+1076B non e' assegnato in Unicode: trattato come lacuna per compatibilita' con lo spec")
                toks.append(t)
            elif k == "lig":
                comps, ids = [], []
                for g in v[1:-1].split("+"):
                    g = g.strip()
                    ct = self._token_from_glyph(g) if len(g) == 1 else None
                    if ct is None or ct.ttype == TokenType.UNKNOWN:
                        warns.append(f"riga {line}: componente di legatura non valido {g!r}")
                        ids.append("?")
                    else:
                        comps.append(ct)
                        ids.append(ct.sign_id)
                t = Token(v, TokenType.LIGATURE, sign_id="+".join(ids), line=line, space_before=space,
                          translit="+".join(c.label for c in comps) if comps else None, components=ids,
                          raw=v, integrity="legatura")
                t.flags.append("legatura_notazione_[A+B]")
                toks.append(t)
            else:  # carattere singolo
                t = self._token_from_glyph(v)
                t.line, t.space_before = line, space
                if t.raw is None:
                    t.raw = v
                toks.append(t)
            toks[-1].restored = depth > 0
            if depth > 0:
                toks[-1].flags.append("restituzione_editoriale")
                if toks[-1].integrity == "integro":
                    toks[-1].integrity = "restituito"
            space = False
        if depth:
            warns.append("parentesi [ non chiusa a fine testo")
        for i, t in enumerate(toks):
            t.index = i
            if t.ttype == TokenType.UNKNOWN and t.integrity == "integro":
                t.integrity = "incerto"
            warns.extend(f"token {i} ({t.glyph}): {w}" for w in t.warnings)
        return toks, warns

    # ---- segmentazione in unita'
    def segment(self, toks: List[Token]) -> List[List[Unit]]:
        by_line: Dict[int, List[Token]] = {}
        for t in toks:
            by_line.setdefault(t.line, []).append(t)
        lines: List[List[Unit]] = []
        for ln in sorted(by_line):
            units: List[Unit] = []
            run: List[Token] = []

            def flush():
                nonlocal run
                if run:
                    units.append(Unit(UnitType.WORD if len(run) > 1 else UnitType.SINGLE, run, ln))
                    run = []

            for t in by_line[ln]:
                if t.ttype in _WORD_FORMING or t.glyph == UNMAPPED:     # il segno non mappato resta dentro la parola
                    if run and t.space_before and self.space_separates_words:
                        flush()
                    run.append(t)
                    continue
                flush()
                if t.ttype == TokenType.DIVIDER:
                    units.append(Unit(UnitType.DIVIDER, [t], ln))
                elif t.ttype == TokenType.LOGOGRAM:
                    units.append(Unit(UnitType.LOGOGRAM, [t], ln))
                elif t.ttype in (TokenType.INTEGER, TokenType.FRACTION):
                    if units and units[-1].utype == UnitType.QUANTITY:
                        units[-1].tokens.append(t)
                    else:
                        units.append(Unit(UnitType.QUANTITY, [t], ln))
                elif t.ttype == TokenType.LACUNA:
                    units.append(Unit(UnitType.LACUNA, [t], ln))
                else:
                    units.append(Unit(UnitType.UNKNOWN, [t], ln))
            flush()
            # contorni + classificazione dei segni singoli
            for i, u in enumerate(units):
                u.left = units[i - 1].utype.value if i > 0 else "line_start"
                u.right = units[i + 1].utype.value if i + 1 < len(units) else "line_end"
                if u.utype == UnitType.SINGLE:
                    tok = u.tokens[0]
                    if u.left == UnitType.LOGOGRAM.value and tok.ttype == TokenType.SYLLABOGRAM:
                        u.utype = UnitType.SIGLA
                    elif u.left == "divisore" and u.right == "divisore":
                        u.utype, u.isolation = UnitType.ISOLATED, "strict"
                    elif (u.left in ("divisore", "line_start")) and (u.right in ("divisore", "line_end")) \
                            and ("divisore" in (u.left, u.right)):
                        u.utype, u.isolation = UnitType.ISOLATED, "soft"
            # The following single may have become a sigla or isolated sign.
            for left, right in pairwise(units):
                left.right = right.utype.value
            lines.append(units)
        return lines

    # ---- API principale
    def parse(self, text: str, mode: str = "auto", *, document_id: Optional[str] = None,
              site: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> Inscription:
        if mode not in ("auto", "translit", "glyph"):
            raise ValueError("mode non valido: usa auto, translit o glyph")
        warns: List[str] = []
        original_text = text
        if mode == "auto":
            has_glyph = any(LA_RANGE[0] <= ord(c) <= LA_RANGE[1] or AEGEAN_NUM_RANGE[0] <= ord(c) <= AEGEAN_NUM_RANGE[1]
                            for c in text)
            mode = "glyph" if has_glyph else "translit"
        if mode == "translit":
            text, w = translit_to_glyphs(text, self.db)
            warns.extend(w)
        toks, w = self.tokenize(text)
        warns.extend(w)
        md = dict(metadata) if metadata else {}
        if mode == "translit":
            # In modalita' traslitterazione il raw del token e' il glifo
            # convertito: il testo di partenza non va perso, resta qui.
            md.setdefault("testo_traslitterazione_originale", original_text)
        for t in toks:
            if document_id is not None:
                t.document_id = document_id
            if site is not None:
                t.site = site
            if md:
                t.metadata = dict(md)
        return Inscription(toks, self.segment(toks), warns,
                           document_id=document_id, site=site, metadata=md)


# ---------------------------------------------------------------- self-test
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

    db = SignDB.default()
    print("== tokenizer: verifica DB vs Unicode ==")
    errs = db.verify_against_unicode()
    check("tutte le voci del DB coincidono con i nomi Unicode ufficiali", not errs, "\n".join(errs[:5]))
    for tr, gl in [("ku-ro", "𐙂𐘁"), ("po-to-ku-ro", "𐘊𐘄𐙂𐘁"), ("ki-ro", "𐘸𐘁")]:
        check(f"operatore {tr} = {gl}", db.operator_glyphs(tr) == gl)
    check("sa = 𐘞 e si = 𐘤", db.by_translit["sa"]["glyph"] == "𐘞" and db.by_translit["si"]["glyph"] == "𐘤")
    check("VIR = 𐙇, VIN = 𐙍, OLIV = 𐙋, GRA = 𐙉, OLE = 𐙖 (correzione 2026-12-09: AB122 e' OLIV, non FIC)",
          [db.by_logogram[n]["glyph"] for n in ("VIR", "VIN", "OLIV", "GRA", "OLE")] == ["𐙇", "𐙍", "𐙋", "𐙉", "𐙖"])
    check("A346 = 𐚆", db.by_id["A346"]["glyph"] == "𐚆")
    check("AB118 = 𐙈 (NON 𐙓)", db.by_id["AB118"]["glyph"] == "𐙈" and db.by_glyph["𐙓"]["sign_id"] == "AB188")

    print("== tokenizer: tokenizzazione ==")
    tk = Tokenizer()
    check("zeri iniziali: 005 conserva il valore 5", tk.parse("ku-ro 005").units[-1].translit == "5")
    try:
        tk.parse("ku-ro 100000")
    except ValueError as exc:
        check("numerale fuori intervallo: errore leggibile", "outside supported numeral range" in str(exc))
    else:
        check("numerale fuori intervallo: errore leggibile", False)
    ins = tk.parse("ku-ro 12")
    check("'ku-ro 12' -> parola + quantita' 12",
          [u.utype for u in ins.units] == [UnitType.WORD, UnitType.QUANTITY] and ins.units[1].quantity()[0] == 12)
    ins = tk.parse("| *346 | VIR 1")
    check("isolato tra divisori riconosciuto (strict)",
          ins.units[1].utype == UnitType.ISOLATED and ins.units[1].isolation == "strict")
    ins = tk.parse("VIN sa 3")
    check("sillaba dopo logogramma = sigla acrofonica", ins.units[1].utype == UnitType.SIGLA)
    ins = tk.parse("da-si-*118 | 5")
    check("AB118 dentro parola resta nella parola", ins.units[0].sign_ids == ["AB001", "AB041", "AB118"] or
          ins.units[0].sign_ids[-1] == "AB118")
    ins = tk.parse("VIN 65")
    check("65 = 𐄕𐄋 = 65", ins.units[1].quantity()[0] == 65)
    ins = tk.parse("𐙓")
    check("𐙓 produce avviso di discrepanza (AB188 != AB118)", any("DISCREPANZA" in w for w in ins.warnings))
    ins = Tokenizer(legacy_aliases=True).parse("𐙓")
    check("legacy_aliases=True forza AB118 con flag", ins.tokens[0].sign_id == "AB118" and
          any(f.startswith("alias_forzato") for f in ins.tokens[0].flags))
    ins = tk.parse("[ku-ro] [...] 𐄇")
    check("restituzione editoriale e lacuna", ins.tokens[0].restored and
          any(t.ttype == TokenType.LACUNA for t in ins.tokens))
    ins = tk.parse("𐄇𐝆")
    check("𐝆 (J) = 1/2 -> quantita' 1 + 1/2", ins.units[0].quantity()[0] == Fraction(3, 2))
    ins = tk.parse("𐝕")
    check("𐝕 (JE) = 3/4 (combinazione J+E, consenso Corazza 2021 + Unicode A732)",
          ins.tokens[0].value == Fraction(3, 4))
    ins = tk.parse("sa-ra2 | MA+RU | 42")
    lig = [t for t in ins.tokens if t.ttype == TokenType.LIGATURE]
    check("ligatura senza parentesi 'MA+RU' = [ma+ru]: un token LEGATURA con componenti AB080+AB026",
          len(lig) == 1 and lig[0].components == ["AB080", "AB026"] and not ins.warnings, str([t.sign_id for t in ins.tokens]))
    check("MA+RU tra divisori e' un segno isolato (strict)", any(u.utype == UnitType.ISOLATED and u.isolation == "strict" for u in ins.units))
    ins = tk.parse("da-we-da 3")
    check("sillaba senza segno LA ('we', AB75 non codificato): NON scartata, resa come segno ignoto e parola incompleta",
          len(ins.units[0].tokens) == 3 and ins.units[0].tokens[1].ttype == TokenType.UNKNOWN and any("'we'" in w for w in ins.warnings), str(ins.units[0].tokens))
    check("percorso di signs_db.json risolto con Path(__file__).resolve()", Path(__file__).resolve().parent.joinpath("signs_db.json").exists())
    print("== tokenizer: tracciabilita' non distruttiva (2026-12-11) ==")
    ins = tk.parse("ku-ro [...] | VIR 1", document_id="HT13", site="HT")
    d0 = ins.tokens[0].to_dict()
    check("Token.to_dict: token normalizzato + raw + integrita' + metadati documento/sito",
          d0["traslitterazione"] == "ku" and d0["raw"] == "𐙂" and d0["integrita"] == "integro"
          and d0["documento"] == "HT13" and d0["sito"] == "HT", str(d0))
    lac = [t for t in ins.tokens if t.ttype == TokenType.LACUNA][0]
    check("lacuna: raw conservato e integrita'='lacuna'", lac.raw == "[...]" and lac.integrity == "lacuna")
    div = [t for t in ins.tokens if t.ttype == TokenType.DIVIDER][0]
    check("divisore: integrita'='separatore'", div.integrity == "separatore")
    logo = [t for t in ins.tokens if t.ttype == TokenType.LOGOGRAM][0]
    check("logogramma: integrita'='logogramma', raw=glifo", logo.integrity == "logogramma" and logo.raw == "𐙇")
    ins2 = tk.parse("da-we-da 3")
    unk = ins2.tokens[1]
    check("segno non mappato ('we'): integrita'='non_mappato', raw conservato, non scartato",
          unk.integrity == "non_mappato" and unk.ttype == TokenType.UNKNOWN)
    check("Inscription.to_dict: unita' con token dettagliati e metadati",
          ins.to_dict()["unita"][0]["token"][0]["documento"] == "HT13"
          and ins.to_dict()["metadati"].get("testo_traslitterazione_originale") == "ku-ro [...] | VIR 1")
    check("Unit.to_dict con metadati espliciti", ins.units[0].to_dict({"sito": "HT"})["metadati_documento"]["sito"] == "HT")
    print(f"-- tokenizer: {ok} OK, {fail} FAIL")
    return fail


if __name__ == "__main__":
    raise SystemExit(1 if _selftest() else 0)
