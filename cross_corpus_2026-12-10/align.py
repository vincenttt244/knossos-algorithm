#!/usr/bin/env python3
"""Confronto incrociato lineara.xyz / kaphtor / SigLA / Younger.

Sola lettura di corpus.db (non viene modificato). Le fonti esterne sono
già archiviate in cross_corpus_2026-12-10/ con hash in MANIFEST.md.
Usa SOLO le trascrizioni: di kaphtor non vengono mai usate letture,
traduzioni o ipotesi di decifrazione.

Confronto per tavoletta, su due livelli:
  A) sequenza di segni (glifi Unicode, lacune -> '?', divisori esclusi)
  B) parole sillabiche (traslitterazione, maiuscole, trattini)

Tipi di esito per tavoletta:
  identical | reading_divergence | segmentation_only | length_diff |
  absent_in_source | only_in_source | not_comparable (lacune/letture non confrontabili)
"""
import json, re, sqlite3, html, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
XC = BASE / "cross_corpus_2026-12-10"

def norm_id(s: str) -> str:
    """ID normalizzato: maiuscole, senza spazi/punti. Es. 'ANZb1' -> 'ANZB1'."""
    return re.sub(r"[\s.]+", "", s or "").upper()

def is_sign_char(ch: str) -> bool:
    o = ord(ch)
    return (0x10600 <= o <= 0x1077F) or (0x10100 <= o <= 0x1018F)

# U+1076B: carattere non assegnato in Unicode, usato da lineara.xyz
# (e da kaphtor) come segnaposto di lacuna. U+10100/10101: separatori.
LACUNA_CHAR = "\U0001076b"
DIVIDERS = {"\U00010100", "\U00010101"}

_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")

def norm_code(c: str) -> str:
    m = re.match(r"^([A-Z]+)(\d+)([A-Z]?)$", c or "")
    if not m:
        return (c or "").upper()
    return f"{m.group(1)}{int(m.group(2))}{m.group(3)}"

# Insieme dei codici segno noti (per risolvere '*306' -> A306 o AB306):
# '*NNN' è A+NNN se esiste, altrimenti AB+NNN.
_SIGNS_DB = json.loads((BASE / "signs_db.json").read_text(encoding="utf-8"))
_CODE_SET = {norm_code(v["sign_id"])
             for sec in ("linear_a_signs", "aegean")
             for v in _SIGNS_DB[sec].values()}

def norm_word(w: str) -> str:
    """Normalizza una traslitterazione per il confronto tra fonti:
    maiuscole, cifre pedice -> cifre normali, *118 -> AB118,
    *306 -> A306, AB079 -> AB79, parentesi editoriali rimosse."""
    w = (w or "").strip().upper().translate(_SUB)
    w = w.strip("[]≈ ")
    def _star(m):
        n = int(m.group(1))
        return f"A{n}" if f"A{n}" in _CODE_SET else f"AB{n}"
    w = re.sub(r"\*(\d+)", _star, w)
    w = re.sub(r"AB0+(\d+)", lambda m: f"AB{int(m.group(1))}", w)
    return w

def is_syllabic_word(w: str, syllables) -> bool:
    w = norm_word(w)
    if not w or w in ("\n",):
        return False
    if re.fullmatch(r"\d+", w):
        return False
    if "-" in w:
        return True
    if w.startswith("AB") and w[2:].isdigit():
        return True
    return w in syllables

# ---------------------------------------------------------------- ours
con = sqlite3.connect(f"file:{BASE/'corpus.db'}?mode=ro", uri=True)
ours_ids = [r[0] for r in con.execute(
    "SELECT id FROM tablets WHERE provenance='corpus_lineara_xyz'")]
ours_sign_seq, ours_sign_seq_no_num, ours_words = {}, {}, {}
ours_syll_seq = {}
for tid in ours_ids:
    toks = con.execute(
        "SELECT glyph, ttype FROM tokens WHERE tablet_id=? ORDER BY idx",
        (tid,)).fetchall()
    seq, seq_nn = [], []
    for glyph, ttype in toks:
        if ttype == "divisore":
            continue
        if ttype == "lacuna":
            seq.append("?")
            seq_nn.append("?")
        elif is_sign_char(glyph):
            seq.append(glyph)
            if ttype != "numero_intero_egeo":
                seq_nn.append(glyph)
        # altri token (non classificati senza glifo) ignorati
    ours_sign_seq[tid] = seq
    ours_sign_seq_no_num[tid] = seq_nn
    ours_syll_seq[tid] = [g for g, t in toks if t == "sillabogramma"]
    words = [r[0].upper() for r in con.execute(
        "SELECT translit FROM units WHERE tablet_id=? "
        "AND utype IN ('parola','segno_isolato') ORDER BY seq",
        (tid,)).fetchall()]
    ours_words[tid] = words

# sillabogrammi noti (per il parser Younger): valori di traslitterazione
_sdb_tmp = json.loads((BASE / "signs_db.json").read_text(encoding="utf-8"))
SYLLABLES = {v["translit"].upper() for v in _sdb_tmp["linear_a_signs"].values()
             if v.get("translit") and v.get("category") == "syllabogram"}
SYLLABLES |= {"A", "E", "I", "O", "U"}
ours_words = {t: [norm_word(w) for w in ws] for t, ws in ours_words.items()}

# Codici SigLA senza corrispondenza diretta in signs_db (logogrammi
# con codice proprio di SigLA, varianti, segnaposto di numero):
# AB100 = VIR, AB302 = OLE (glifi dal nostro signs_db); N800 =
# segnaposto di numero: la posizione va saltata, non marcata '?',
# perché SigLA non registra i numeri e il confronto usa la nostra
# sequenza senza numeri. Le varianti con lettera finale (AB164A)
# ricadono sul segno base quando esiste.
SIGLA_EXTRA = {"AB100": "𐙇", "AB302": "𐙖"}
SIGLA_SKIP = {"N800"}

def sigla_glyph(code: str):
    code = norm_code(code)
    if code in SIGLA_SKIP:
        return None  # salta la posizione
    g = code2glyph.get(code) or SIGLA_EXTRA.get(code)
    if g:
        return g
    m = re.match(r"^([A-Z]+\d+)[A-Z]$", code)
    if m and m.group(1) in code2glyph:
        return code2glyph[m.group(1)]
    return "?"
sdb = _SIGNS_DB
code2glyph = {}
for sec in ("linear_a_signs", "aegean"):
    for v in sdb[sec].values():
        code2glyph[norm_code(v["sign_id"])] = v["glyph"]
# AEGEAN-n: mappatura numero -> glifo egeo
for v in sdb["aegean"].values():
    code2glyph[norm_code(v["sign_id"])] = v["glyph"]

def classify(a, b):
    """a, b: liste di segni (glifi o '?'). Restituisce (esito, dettaglio)."""
    if a == b:
        return "identical", ""
    if "?" in a or "?" in b:
        # confronto sui soli segni noti in comune di posizione
        n = min(len(a), len(b))
        known_diff = sum(1 for x, y in zip(a[:n], b[:n])
                         if x != "?" and y != "?" and x != y)
        if len(a) == len(b) and known_diff == 0:
            return "not_comparable", "lacune: segni noti concordano"
        if len(a) == len(b):
            return "reading_divergence", f"{known_diff} posizioni note diverse su {n}"
        return "length_diff", f"lunghezze {len(a)} vs {len(b)} (+lacune)"
    if len(a) != len(b):
        # stessa multiset di segni ma ordine/lunghezza diversa?
        if Counter(a) == Counter(b):
            return "segmentation_only", "stesso multiset, ordine diverso"
        return "length_diff", f"lunghezze {len(a)} vs {len(b)}"
    diff = sum(1 for x, y in zip(a, b) if x != y)
    if Counter(a) == Counter(b):
        return "segmentation_only", f"{diff} posizioni diverse, stesso multiset"
    return "reading_divergence", f"{diff} posizioni diverse su {len(a)}"

def compare_words(a, b):
    if a == b:
        return "identical", ""
    if Counter(a) == Counter(b):
        return "segmentation_only", "stesse parole, ordine/divisione diversa"
    return "reading_divergence", f"parole {len(a)} vs {len(b)}"

# ---------------------------------------------------------------- kaphtor
kap = json.loads((XC / "kaphtor" / "corpus.json").read_text(encoding="utf-8"))
kap_by_norm = {norm_id(k): v for k, v in kap.items()}
kap_sign_seq, kap_words = {}, {}
for nk, v in kap_by_norm.items():
    seq = []
    for ch in v.get("transcription", ""):
        if ch in DIVIDERS:
            continue
        if ch == LACUNA_CHAR:
            seq.append("?")
        elif is_sign_char(ch):
            seq.append(ch)
    kap_sign_seq[nk] = seq
    kap_words[nk] = [norm_word(w) for w in v.get("transliteratedWords", [])
                     if is_syllabic_word(w, SYLLABLES)]

def run_comparison(name, src_sign, src_words, src_ids_norm, ours_sign=None):
    ours_sign = ours_sign if ours_sign is not None else ours_sign_seq
    rows, known_rows = [], []
    for tid in ours_ids:
        nk = norm_id(tid)
        if nk not in src_ids_norm:
            rows.append((tid, "absent_in_source", "", ""))
            known_rows.append((tid, "absent_in_source", "", ""))
            continue
        es, det = classify(ours_sign[tid], src_sign[nk])
        ew, detw = compare_words(ours_words[tid], src_words[nk])
        rows.append((tid, es, det, f"parole:{ew} {detw}"))
        # confronto sui soli segni noti (lacune rimosse): misura
        # l'accordo di lettura, non la copertura di lacune/numeri
        a2 = [x for x in ours_sign[tid] if x != "?"]
        b2 = [x for x in src_sign[nk] if x != "?"]
        es2, det2 = classify(a2, b2)
        known_rows.append((tid, es2, det2, ""))
    only = sorted(set(src_ids_norm) - {norm_id(t) for t in ours_ids})
    return rows, known_rows, only

results = {}

# kaphtor
rows, known_rows, only = run_comparison("kaphtor", kap_sign_seq, kap_words,
                                        set(kap_by_norm))
results["kaphtor"] = {"rows": rows, "known_rows": known_rows,
                      "only_in_source": only,
                      "n_source": len(kap_by_norm)}

# ---------------------------------------------------------------- SigLA (via sigla_db.json decodificato da kaphtor)
# SigLA divide alcune tavolette in facce/lati (corpus_match='face'):
# più documenti possono condividere lo stesso corpus_key; le sequenze
# vengono concatenate in ordine di sigla_id. SigLA non registra i
# numeri egei come posizioni: il confronto usa la nostra sequenza
# senza numeri (ours_sign_seq_no_num).
sig = json.loads((XC / "kaphtor" / "sigla_db.json").read_text(encoding="utf-8"))
sig_docs = sig["documents"]
sig_sign, sig_words, sig_ids = {}, {}, {}
unmapped_codes = Counter()
merged_faces = 0
for doc in sorted(sig_docs.values(), key=lambda d: d.get("sigla_id", "")):
    key = norm_id(doc.get("corpus_key") or doc.get("corpus_id") or "")
    if not key:
        continue
    if key in sig_ids:
        merged_faces += 1
    sig_ids[key] = doc.get("sigla_id")
    seq = []
    for p in doc.get("positions", []):
        signs = p.get("signs", [])
        if not p.get("read") or not signs:
            seq.append("?")
        else:
            g = sigla_glyph(signs[0].get("sign_id", ""))
            if g is None:
                continue  # segnaposto di numero: posizione saltata
            if g == "?":
                unmapped_codes[signs[0].get("sign_id", "")] += 1
            seq.append(g)
    sig_sign[key] = sig_sign.get(key, []) + seq
    sig_words[key] = sig_words.get(key, []) + [
        norm_word(w["text"]) for w in doc.get("words", [])]
rows, known_rows, only = run_comparison("sigla", sig_sign, sig_words,
                                        set(sig_ids),
                                        ours_sign=ours_sign_seq_no_num)
results["sigla"] = {"rows": rows, "known_rows": known_rows,
                    "only_in_source": only,
                    "n_source": len(sig_ids),
                    "unmapped_codes": dict(unmapped_codes.most_common(10)),
                    "n_documents": len(sig_docs),
                    "merged_faces": merged_faces}

# ---------------------------------------------------------------- Younger (Wayback, parser best-effort)
SITES = (r"HT|KH|KN|ZA|PH|IO|AR|MA|PE|PK|SY|THE|VRY|AK|AP|CR|MO|SKO|ZO|AN|ARM|KE|KO")
HEAD = re.compile(
    rf"\b({SITES})\s+([A-Za-z]{{1,3}}\s+)?(\d+[a-z]?)\s*,")
LINE = re.compile(r"\.(\d+(?:-\d+)?)\s+")

def younger_text(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    txt = re.sub(r"<[^>]+>", " ", t)
    txt = html.unescape(txt)
    txt = re.sub(r"[ \t\r]+", " ", txt)
    txt = re.sub(r"\n\s*\n+", "\n", txt)
    return txt

def parse_younger(paths):
    """Parser best-effort delle pagine Wayback di Younger.
    Le trascrizioni stanno nelle <TABLE> che seguono l'intestazione
    <DT><B>ID</B> di ogni tavoletta; i commenti sono FUORI dalla
    tabella e vengono esclusi. Colonna 'statement' (2a TD) = parole
    sillabiche; dalla colonna 'logogram' (3a TD) si prendono solo i
    segni sillabici isolati (es. TE). Le alternative separate da '/'
    tengono solo la prima lettura. La colonna 'side.line' divide le
    facce: se il nostro corpus ha l'ID con suffisso di faccia
    (HT10A/HT10B), le parole vengono divise per faccia."""
    ours_set = {norm_id(t) for t in ours_ids}
    entries = {}
    head_re = re.compile(
        rf"<DT><B>({SITES})\s+([A-Za-z]{{1,3}})?\s*(\d+[a-z]?)</B>", re.I)
    for path in paths:
        raw = open(path, encoding="utf-8", errors="replace").read()
        heads = list(head_re.finditer(raw))
        for i, m in enumerate(heads):
            site, typ, num = m.group(1).upper(), (m.group(2) or ""), m.group(3)
            tid = norm_id(f"{site}{typ}{num}")
            end = heads[i + 1].start() if i + 1 < len(heads) else len(raw)
            body = raw[m.end():end]
            tm = re.search(r"<TABLE.*?</TABLE>", body, re.S | re.I)
            if not tm:
                continue
            table = tm.group(0)
            by_side = {}
            for row in re.findall(r"<TR>(.*?)</TR>", table, re.S | re.I):
                cells = re.findall(r"<TD[^>]*>(.*?)</TD>", row, re.S | re.I)
                if len(cells) < 2:
                    continue
                side_m = re.match(r"\s*([a-z])\.", re.sub(r"<[^>]+>", "", cells[0]))
                side = side_m.group(1).upper() if side_m else ""
                words = []
                for ci, syll_only in ((1, False), (2, True)):
                    if ci >= len(cells):
                        continue
                    stmt = re.sub(r"<[^>]+>", " ", cells[ci])
                    stmt = html.unescape(stmt)
                    stmt = re.sub(r"\s*-\s*", "-", stmt)
                    stmt = re.sub(r"([A-Z]) (\d)", r"\1\2", stmt)
                    stmt = stmt.split("/")[0] if "/" in stmt else stmt
                    for tok in re.findall(r"[A-Z]+(?:-[A-Z0-9]+)+|\*[0-9]+[A-Z]?|[A-Z]{1,3}\d?", stmt):
                        tok = tok.rstrip("-")
                        if tok.startswith("*"):
                            if not syll_only:
                                words.append(norm_word(tok))
                            continue
                        if re.search(r"\d", tok) and not re.search(r"[A-Z]{2,}", tok):
                            continue
                        nw = norm_word(tok)
                        if "-" in nw or nw in SYLLABLES:
                            if syll_only and "-" not in nw and nw not in SYLLABLES:
                                continue
                            words.append(nw)
                if words:
                    by_side.setdefault(side, []).extend(words)
            if not by_side:
                continue
            sides = [s for s in by_side if s]
            if sides and any(norm_id(tid + s) in ours_set for s in sides):
                for s in sides:
                    entries.setdefault(norm_id(tid + s), []).extend(by_side[s])
            else:
                for s, ws in by_side.items():
                    entries.setdefault(tid, []).extend(ws)
    return entries

younger_words = parse_younger([
    XC / "younger_wayback" / "HTtexts.html",
    XC / "younger_wayback" / "misctexts.html",
])
# confronto Younger solo a livello di parole (la fonte è in trascrizione fonetica)
y_rows = []
for tid in ours_ids:
    nk = norm_id(tid)
    if nk not in younger_words:
        y_rows.append((tid, "absent_in_source", "", ""))
    elif not younger_words[nk]:
        y_rows.append((tid, "not_comparable", "intestazione trovata, nessuna parola estratta", ""))
    else:
        ew, detw = compare_words(ours_words[tid], younger_words[nk])
        y_rows.append((tid, ew, detw, ""))
results["younger"] = {"rows": y_rows,
                      "only_in_source": sorted(set(younger_words) - {norm_id(t) for t in ours_ids}),
                      "n_source": len(younger_words)}

# Younger a livello di SEGNI: le parole vengono appiattite in sillabe
# (Younger separa i logogrammi *NNN dalle parole, il nostro tokenizer
# no: il confronto di parole è dominato dalla segmentazione, quello
# di segni misura l'accordo di lettura). Mappa traslitterazione ->
# glifo; le 3 traslitterazioni ambigue (QI, MU, I) prendono il segno
# base senza suffisso.
TRANSLIT2GLYPH = {}
SYLL_CODES = set()
for _v in sorted(_SIGNS_DB["linear_a_signs"].values(),
                 key=lambda v: (v.get("translit", "").upper(),
                                len(v["sign_id"]))):
    if _v.get("category") == "syllabogram":
        SYLL_CODES.add(norm_code(_v["sign_id"]))
    _t = (_v.get("translit") or "").upper()
    if _t and _v.get("category") == "syllabogram" and _t not in TRANSLIT2GLYPH:
        TRANSLIT2GLYPH[_t] = _v["glyph"]

def younger_sign_seq(words):
    # Solo sillabe: i logogrammi *NNN, le frazioni e le lacune non
    # sono nella trascrizione fonetica di Younger in forma confrontabile.
    # I segni *NNN che nel nostro DB sono sillabogrammi (es. *79, *306)
    # vengono inclusi; i logogrammi (GRA, VIN, *118 in posizione
    # logogrammatica...) no: *118 resta incluso solo quando è
    # sillabogramma nel nostro DB (AB118 è sillabogramma).
    seq = []
    for w in words:
        for part in w.split("-"):
            if part in TRANSLIT2GLYPH:
                seq.append(TRANSLIT2GLYPH[part])
            elif re.fullmatch(r"[A-Z]+\d+[A-Z]?", part):
                if norm_code(part) in SYLL_CODES:
                    seq.append(code2glyph.get(norm_code(part), "?"))
                # altrimenti è un logogramma: scartato, non è una sillaba
            else:
                # sillaba letta da Younger ma senza corrispondenza nel
                # nostro DB (es. ZU per AB079): '?' = lettura diversa,
                # non lunghezza diversa
                seq.append("?")
    return seq

younger_sign = {k: younger_sign_seq(v) for k, v in younger_words.items()}
y_rows2, y_known2, y_only2 = run_comparison(
    "younger_signs", younger_sign,
    {k: [] for k in younger_words}, set(younger_words),
    ours_sign=ours_syll_seq)
y_rows2 = [(t, e, d, "") for t, e, d, _ in y_rows2]
results["younger_signs"] = {"rows": y_rows2, "known_rows": y_known2,
                            "only_in_source": y_only2,
                            "n_source": len(younger_words)}

# ---------------------------------------------------------------- output
out = {"generated": "2026-12-10", "n_ours": len(ours_ids)}
for name, r in results.items():
    c = Counter(row[1] for row in r["rows"])
    total = len(r["rows"])
    ident = c.get("identical", 0)
    out[name] = {
        "n_source_records": r["n_source"],
        "n_compared": total,
        "counts": dict(c),
        "identical_pct_of_compared": round(100 * ident / total, 1) if total else 0,
        "identical_pct_of_present": round(
            100 * ident / max(1, total - c.get("absent_in_source", 0)), 1),
        "only_in_source_n": len(r["only_in_source"]),
        "only_in_source": r["only_in_source"][:40],
    }
    if "unmapped_codes" in r:
        out[name]["sigla_unmapped_codes"] = r["unmapped_codes"]
        out[name]["n_documents"] = r["n_documents"]
        out[name]["merged_faces"] = r.get("merged_faces", 0)
    if "known_rows" in r:
        ck = Counter(row[1] for row in r["known_rows"])
        present = total - c.get("absent_in_source", 0)
        out[name]["known_signs_counts"] = dict(ck)
        out[name]["known_signs_identical_pct_of_present"] = round(
            100 * ck.get("identical", 0) / max(1, present), 1)
    out[name + "_divergences"] = [
        {"id": tid, "outcome": es, "detail": det, "words": w}
        for tid, es, det, w in r["rows"] if es not in ("identical", "absent_in_source")
    ][:400]
(XC / "alignment.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

for name in ("kaphtor", "sigla", "younger"):
    o = out[name]
    print(f"{name}: fonte={o['n_source_records']} confrontate={o['n_compared']} "
          f"counts={o['counts']} identiche={o['identical_pct_of_present']}% "
          f"delle presenti; solo_in_fonte={o['only_in_source_n']}")
print("divergenze registrate:",
      {k: len(v) for k, v in out.items() if k.endswith("_divergences")})
