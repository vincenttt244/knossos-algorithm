#!/usr/bin/env python3
"""Confronto incrociato lineara.xyz / kaphtor / SigLA / Younger.

Sola lettura di corpus.db (non viene modificato). Le fonti esterne devono essere fornite esplicitamente.
Usa SOLO le trascrizioni: di kaphtor non vengono mai usate letture,
traduzioni o ipotesi di decifrazione.

Confronto per tavoletta, su due livelli:
  A) sequenza di segni (glifi Unicode, lacune -> '?', divisori esclusi)
  B) parole sillabiche (traslitterazione, maiuscole, trattini)

Tipi di esito per tavoletta:
  identical | reading_divergence | segmentation_only | length_diff |
  absent_in_source | only_in_source | not_comparable (lacune/letture non confrontabili)
"""

import argparse
import html
import hashlib
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AlignmentConfig:
    database: Path
    registry: Path
    kaphtor: Path
    sigla: Path
    younger: tuple[Path, ...]
    generated: str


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
def norm_word(w: str, codes) -> str:
    """Normalizza una traslitterazione per il confronto tra fonti:
    maiuscole, cifre pedice -> cifre normali, *118 -> AB118,
    *306 -> A306, AB079 -> AB79, parentesi editoriali rimosse."""
    w = (w or "").strip().upper().translate(_SUB)
    w = w.strip("[]≈ ")

    def _star(m):
        n = int(m.group(1))
        return f"A{n}" if f"A{n}" in codes else f"AB{n}"

    w = re.sub(r"\*(\d+)", _star, w)
    w = re.sub(r"AB0+(\d+)", lambda m: f"AB{int(m.group(1))}", w)
    return w


def is_syllabic_word(w: str, syllables, codes) -> bool:
    w = norm_word(w, codes)
    if not w or w in ("\n",):
        return False
    if re.fullmatch(r"\d+", w):
        return False
    if "-" in w:
        return True
    if w.startswith("AB") and w[2:].isdigit():
        return True
    return w in syllables


def read_local(con, codes):
    ours_ids = [
        r[0]
        for r in con.execute(
            "SELECT id FROM tablets WHERE provenance='corpus_lineara_xyz'"
        )
    ]
    ours_sign_seq, ours_sign_seq_no_num, ours_words = {}, {}, {}
    ours_syll_seq = {}
    for tid in ours_ids:
        toks = con.execute(
            "SELECT glyph, ttype FROM tokens WHERE tablet_id=? ORDER BY idx", (tid,)
        ).fetchall()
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
        words = [
            r[0].upper()
            for r in con.execute(
                "SELECT translit FROM units WHERE tablet_id=? "
                "AND utype IN ('parola','segno_isolato') ORDER BY seq",
                (tid,),
            ).fetchall()
        ]
        ours_words[tid] = words
    ours_words = {t: [norm_word(w, codes) for w in ws] for t, ws in ours_words.items()}
    return ours_ids, ours_sign_seq, ours_sign_seq_no_num, ours_syll_seq, ours_words


# Codici SigLA senza corrispondenza diretta in signs_db (logogrammi
# con codice proprio di SigLA, varianti, segnaposto di numero):
# AB100 = VIR, AB302 = OLE (glifi dal nostro signs_db); N800 =
# segnaposto di numero: la posizione va saltata, non marcata '?',
# perché SigLA non registra i numeri e il confronto usa la nostra
# sequenza senza numeri. Le varianti con lettera finale (AB164A)
# ricadono sul segno base quando esiste.
SIGLA_EXTRA = {"AB100": "𐙇", "AB302": "𐙖"}
SIGLA_SKIP = {"N800"}


def sigla_glyph(code: str, code2glyph):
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


def classify(a, b):
    """a, b: liste di segni (glifi o '?'). Restituisce (esito, dettaglio)."""
    if not any(x != "?" for x in a) or not any(x != "?" for x in b):
        return "not_comparable", "evidenza insufficiente"
    if a == b:
        return "identical", ""
    if "?" in a or "?" in b:
        # confronto sui soli segni noti in comune di posizione
        n = min(len(a), len(b))
        known_diff = sum(
            1 for x, y in zip(a[:n], b[:n]) if x != "?" and y != "?" and x != y
        )
        if len(a) == len(b) and known_diff == 0:
            return "not_comparable", "lacune: segni noti concordano"
        if len(a) == len(b):
            return "reading_divergence", f"{known_diff} posizioni note diverse su {n}"
        return "length_diff", f"lunghezze {len(a)} vs {len(b)} (+lacune)"
    if len(a) != len(b):
        return "length_diff", f"lunghezze {len(a)} vs {len(b)}"
    diff = sum(1 for x, y in zip(a, b) if x != y)
    if Counter(a) == Counter(b):
        return "segmentation_only", f"{diff} posizioni diverse, stesso multiset"
    return "reading_divergence", f"{diff} posizioni diverse su {len(a)}"


def compare_words(a, b):
    if not any(x != "?" for x in a) or not any(x != "?" for x in b):
        return "not_comparable", "evidenza insufficiente"
    if a == b:
        return "identical", ""
    if Counter(a) == Counter(b):
        return "segmentation_only", "stesse parole, ordine/divisione diversa"
    return "reading_divergence", f"parole {len(a)} vs {len(b)}"


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key: {key!r}")
        result[key] = value
    return result


def read_kaphtor(path, syllables, codes, *, source_ids=None):
    kap = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    kap_by_norm = {}
    originals = {}
    for raw, record in kap.items():
        key = norm_id(raw)
        if not key:
            raise ValueError(f"Kaphtor empty identifier: {raw!r}")
        if key in originals:
            raise ValueError(f"Kaphtor collision: {originals[key]!r} and {raw!r} -> {key}")
        originals[key] = raw
        kap_by_norm[key] = record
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
        kap_words[nk] = [
            norm_word(w, codes)
            for w in v.get("transliteratedWords", [])
            if is_syllabic_word(w, syllables, codes)
        ]

    if source_ids is not None:
        source_ids.update(originals)
    return kap_sign_seq, kap_words


def run_comparison(ours_ids, ours_words, ours_sign, src_sign, src_words):
    src_ids_norm = set(src_sign)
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


# ---------------------------------------------------------------- SigLA (via sigla_db.json decodificato da kaphtor)
# SigLA divide alcune tavolette in facce/lati (corpus_match='face'):
# più documenti possono condividere lo stesso corpus_key; le sequenze
# vengono concatenate in ordine di sigla_id. SigLA non registra i
# numeri egei come posizioni: il confronto usa la nostra sequenza
# senza numeri (ours_sign_seq_no_num).
def read_sigla(path, code2glyph, *, source_ids=None):
    sig = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    sig_docs = sig["documents"]
    sig_sign, sig_words, sig_ids = {}, {}, {}
    unmapped_codes = Counter()
    merged_faces = 0
    for doc_id, doc in sorted(sig_docs.items(), key=lambda item: item[1].get("sigla_id", "")):
        key = norm_id(doc.get("corpus_key") or doc.get("corpus_id") or "")
        if not key:
            continue
        if source_ids is not None:
            source_ids.setdefault(key, []).append({
                "document": doc_id, "sigla_id": doc.get("sigla_id"),
                "original": doc.get("corpus_key") or doc.get("corpus_id")})
        if key in sig_ids:
            merged_faces += 1
        sig_ids[key] = doc.get("sigla_id")
        seq = []
        for p in doc.get("positions", []):
            signs = p.get("signs", [])
            if not p.get("read") or not signs:
                seq.append("?")
            else:
                g = sigla_glyph(signs[0].get("sign_id", ""), code2glyph)
                if g is None:
                    continue  # segnaposto di numero: posizione saltata
                if g == "?":
                    unmapped_codes[signs[0].get("sign_id", "")] += 1
                seq.append(g)
        sig_sign[key] = sig_sign.get(key, []) + seq
        sig_words[key] = sig_words.get(key, []) + [
            norm_word(w["text"], code2glyph) for w in doc.get("words", [])
        ]
    return sig_sign, sig_words, unmapped_codes, len(sig_docs), merged_faces


# ---------------------------------------------------------------- Younger (Wayback, parser best-effort)
SITES = r"HT|KH|KN|ZA|PH|IO|AR|MA|PE|PK|SY|THE|VRY|AK|AP|CR|MO|SKO|ZO|AN|ARM|KE|KO"
HEAD = re.compile(rf"\b({SITES})\s+([A-Za-z]{{1,3}}\s+)?(\d+[a-z]?)\s*,")
LINE = re.compile(r"\.(\d+(?:-\d+)?)\s+")


def younger_text(path):
    t = path.read_text(encoding="utf-8", errors="replace")
    txt = re.sub(r"<[^>]+>", " ", t)
    txt = html.unescape(txt)
    txt = re.sub(r"[ \t\r]+", " ", txt)
    txt = re.sub(r"\n\s*\n+", "\n", txt)
    return txt


def parse_younger(paths, ours_ids, SYLLABLES, codes):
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
        rf"<DT><B>({SITES})\s+([A-Za-z]{{1,3}})?\s*(\d+[a-z]?)</B>", re.I
    )
    for path in paths:
        raw = path.read_text(encoding="utf-8", errors="replace")
        heads = list(head_re.finditer(raw))
        for i, m in enumerate(heads):
            site, typ, num = m.group(1).upper(), (m.group(2) or ""), m.group(3)
            tid = norm_id(f"{site}{typ}{num}")
            end = heads[i + 1].start() if i + 1 < len(heads) else len(raw)
            body = raw[m.end() : end]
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
                    for tok in re.findall(
                        r"[A-Z]+(?:-[A-Z0-9]+)+|\*[0-9]+[A-Z]?|[A-Z]{1,3}\d?", stmt
                    ):
                        tok = tok.rstrip("-")
                        if tok.startswith("*"):
                            if not syll_only:
                                words.append(norm_word(tok, codes))
                            continue
                        if re.search(r"\d", tok) and not re.search(r"[A-Z]{2,}", tok):
                            continue
                        nw = norm_word(tok, codes)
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


def younger_sign_seq(words, TRANSLIT2GLYPH, SYLL_CODES, code2glyph):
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


def run_alignment(config: AlignmentConfig):
    """Read explicitly supplied editions. No output files or fallback editions."""
    if not config.younger:
        raise ValueError("Younger input paths required")
    sources = {
        "registry": config.registry,
        "kaphtor": config.kaphtor,
        "sigla": config.sigla,
        **{f"younger_{i}": path for i, path in enumerate(config.younger)},
    }
    fingerprints = {
        key: hashlib.sha256(path.read_bytes()).hexdigest()
        for key, path in sources.items()
    }
    sdb = json.loads(config.registry.read_text(encoding="utf-8"))
    SYLLABLES = {
        v["translit"].upper()
        for v in sdb["linear_a_signs"].values()
        if v.get("translit") and v.get("category") == "syllabogram"
    }
    SYLLABLES |= {"A", "E", "I", "O", "U"}
    code2glyph = {}
    for sec in ("linear_a_signs", "aegean"):
        for v in sdb[sec].values():
            code2glyph[norm_code(v["sign_id"])] = v["glyph"]
    # Younger a livello di SEGNI: le parole vengono appiattite in sillabe
    # (Younger separa i logogrammi *NNN dalle parole, il nostro tokenizer
    # no: il confronto di parole è dominato dalla segmentazione, quello
    # di segni misura l'accordo di lettura). Mappa traslitterazione ->
    # glifo; le 3 traslitterazioni ambigue (QI, MU, I) prendono il segno
    # base senza suffisso.
    TRANSLIT2GLYPH = {}
    SYLL_CODES = set()
    for _v in sorted(
        sdb["linear_a_signs"].values(),
        key=lambda v: (v.get("translit", "").upper(), len(v["sign_id"])),
    ):
        if _v.get("category") == "syllabogram":
            SYLL_CODES.add(norm_code(_v["sign_id"]))
        _t = (_v.get("translit") or "").upper()
        if _t and _v.get("category") == "syllabogram" and _t not in TRANSLIT2GLYPH:
            TRANSLIT2GLYPH[_t] = _v["glyph"]

    with closing(
        sqlite3.connect(config.database.resolve().as_uri() + "?mode=ro", uri=True)
    ) as con:
        con.execute("BEGIN")
        ours_ids, full, no_num, syll, ours_words = read_local(con, code2glyph)
    kap_ids = {}
    kap_sign, kap_words = read_kaphtor(config.kaphtor, SYLLABLES, code2glyph, source_ids=kap_ids)
    sig_ids = {}
    sig_sign, sig_words, unmapped, documents, merged = read_sigla(
        config.sigla, code2glyph, source_ids=sig_ids
    )
    younger_words = parse_younger(config.younger, ours_ids, SYLLABLES, code2glyph)
    younger_sign = {
        k: younger_sign_seq(v, TRANSLIT2GLYPH, SYLL_CODES, code2glyph)
        for k, v in younger_words.items()
    }

    def compare(local, signs, words):
        rows, known, only = run_comparison(ours_ids, ours_words, local, signs, words)
        return {
            "rows": rows,
            "known_rows": known,
            "only_in_source": only,
            "n_source": len(signs),
        }

    results = {
        "kaphtor": compare(full, kap_sign, kap_words),
        "sigla": compare(no_num, sig_sign, sig_words),
    }
    results["sigla"].update(
        unmapped_codes=dict(unmapped.most_common(10)),
        n_documents=documents,
        merged_faces=merged,
    )
    # confronto Younger solo a livello di parole (la fonte è in trascrizione fonetica)
    y_rows = []
    for tid in ours_ids:
        nk = norm_id(tid)
        if nk not in younger_words:
            y_rows.append((tid, "absent_in_source", "", ""))
        elif not younger_words[nk]:
            y_rows.append(
                (
                    tid,
                    "not_comparable",
                    "intestazione trovata, nessuna parola estratta",
                    "",
                )
            )
        else:
            ew, detw = compare_words(ours_words[tid], younger_words[nk])
            y_rows.append((tid, ew, detw, ""))
    results["younger"] = {
        "rows": y_rows,
        "only_in_source": sorted(set(younger_words) - {norm_id(t) for t in ours_ids}),
        "n_source": len(younger_words),
    }
    signs = compare(syll, younger_sign, {k: [] for k in younger_words})
    signs["rows"] = [(t, e, d, "") for t, e, d, _ in signs["rows"]]
    results["younger_signs"] = signs
    for key, path in sources.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != fingerprints[key]:
            raise RuntimeError(f"Edition changed during comparison: {key}")
    local = [
        (key, full[key], no_num[key], syll[key], ours_words[key]) for key in ours_ids
    ]
    fingerprints["ordered_local_projection"] = hashlib.sha256(
        json.dumps(local, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        **summarize(results, len(ours_ids), config.generated),
        "inputs_sha256": fingerprints,
        "kaphtor_source_ids": kap_ids,
        "sigla_source_ids": sig_ids,
    }


def summarize(results, count, generated):
    out = {
        "generated": generated,
        "n_ours": count,
        "schema": 1,
        "normalizer": "2026-12-10",
        "divergence_cap": 400,
    }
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
                100 * ident / max(1, total - c.get("absent_in_source", 0)), 1
            ),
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
                100 * ck.get("identical", 0) / max(1, present), 1
            )
        out[name + "_divergences"] = [
            {"id": tid, "outcome": es, "detail": det, "words": w}
            for tid, es, det, w in r["rows"]
            if es not in ("identical", "absent_in_source")
        ][:400]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("database", "registry", "kaphtor", "sigla", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--younger", type=Path, nargs="+", required=True)
    parser.add_argument("--generated", required=True)
    args = vars(parser.parse_args())
    output = args.pop("output")
    out = run_alignment(AlignmentConfig(**args))
    with output.open("x", encoding="utf-8") as stream:
        json.dump(out, stream, ensure_ascii=False, indent=1)
    for name in ("kaphtor", "sigla", "younger"):
        o = out[name]
        print(
            f"{name}: fonte={o['n_source_records']} confrontate={o['n_compared']} "
            f"counts={o['counts']} identiche={o['identical_pct_of_present']}% "
            f"delle presenti; solo_in_fonte={o['only_in_source_n']}"
        )
    print(
        "divergenze registrate:",
        {k: len(v) for k, v in out.items() if k.endswith("_divergences")},
    )


if __name__ == "__main__":
    main()
