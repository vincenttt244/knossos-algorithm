#!/usr/bin/env python3
"""corpus_parser.py - Parser puro del file dati lineara.xyz (2026-12-11, pulizia ingegneristica punto 2).

Modulo INDIPENDENTE: non importa Database ne' scraper, cosi' il ciclo
database.py <-> scraper.py e' spezzato. Sia database.py sia scraper.py
importano da qui in modo lineare (corpus_parser -> database/scraper, mai
il contrario). Contiene solo: costanti DATA_SOURCES, regex sui glifi,
http_get (httpx con fallback urllib) e parse_lineara_js con i suoi helper
puri (_extract_json_object, _sanitize_json_text).

Il parser e' quello verificato il 2026-12-09 su LinearAInscriptions.js
(1722 record, 9 record riparati dal parser tollerante, 10 scartati per
testo vuoto): spostato qui senza alcuna modifica logica, solo di modulo.
Per retrocompatibilita' scraper.py riesporta tutti questi nomi.
"""
from __future__ import annotations

import json
import logging
import re
import urllib.request

logger = logging.getLogger(__name__)

from typing import List, Tuple


# `verified`: l'URL compare in fonti consultate (README/sito); gli altri sono tentativi di fallback.
DATA_SOURCES = [
    {"url": "https://lineara.xyz/LinearAInscriptions.js", "verified": True,
     "why": "citato come fonte di dati da progetti che usano il corpus (curl su questo URL)"},
    {"url": "https://raw.githubusercontent.com/mwenge/lineara.xyz/master/LinearAInscriptions.js", "verified": True,
     "why": "file presente nella radice del repository mwenge/lineara.xyz (branch master)"},
    {"url": "https://lineara.xyz/inscriptions.json", "verified": False,
     "why": "ipotesi (nome suggerito dall'utente) — VERIFICATO ASSENTE: HTTP 404 il 2026-12-09 (curl)"},
    {"url": "https://lineara.xyz/corpus.js", "verified": False,
     "why": "ipotesi (nome suggerito dall'utente) — VERIFICATO ASSENTE: HTTP 404 il 2026-12-09 (curl)"},
]

GLYPH_RE = re.compile(r"[\U00010100-\U0001013F\U00010600-\U0001077F]")
GLYPH_RUN_RE = re.compile(r"[\U00010100-\U0001013F\U00010600-\U0001077F][\U00010100-\U0001013F\U00010600-\U0001077F\s\[\]+.?…]*")
_ENTRY_RE = re.compile(r'\[\s*"((?:[^"\\]|\\.)+)"\s*,\s*\{')

def _http_get(url: str, timeout: int, *, raw: bool):
    """httpx se disponibile, altrimenti urllib. Solleva eccezione con messaggio chiaro.

    Nota 2026-12-09: in ambienti con proxy autenticato via variabili d'ambiente,
    httpx puo' fallire con InvalidURL sul parsing del proxy (verificato in sandbox:
    `Invalid port: ':1]'`), mentre urllib con lo stesso proxy funziona. Per questo
    ogni errore di httpx ricade su urllib invece di propagarsi subito.
    """
    headers = {"User-Agent": "linear-a-research-platform/1.0 (+uso accademico)"}
    try:
        import httpx  # type: ignore
        r = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
        r.raise_for_status()
        return r.content if raw else r.text
    except ImportError:
        pass
    except Exception as e:
        # Eccezione generica INTENZIONALE qui: ogni errore di httpx
        # (HTTPError, InvalidURL, timeout) ricade su urllib (vedi nota sopra).
        logger.debug("http_get: httpx fallito, ricado su urllib (%s: %s)", type(e).__name__, e)
        pass  # ricade su urllib (vedi nota sopra)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        content = resp.read()
        return content if raw else content.decode("utf-8", errors="replace")


def http_get_bytes(url: str, timeout: int = 60) -> bytes:
    """Legge i byte da conservare nella copia di archivio."""
    return _http_get(url, timeout, raw=True)


def http_get(url: str, timeout: int = 60) -> str:
    return _http_get(url, timeout, raw=False)

def _extract_json_object(text: str, start: int):
    """Estrae l'oggetto JSON che inizia a `start` (carattere '{'), rispettando
    stringhe ed escape. Ritorna (sottostringa, indice_fine) oppure (None, start)."""
    depth, in_str, esc, i = 0, False, False, start
    while i < len(text):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1], i + 1
        i += 1
    return None, start


def _sanitize_json_text(s: str) -> str:
    """Ripara solo difetti NON standard del file dati, senza toccare i valori:
    - escape `\\u{1076b}` (stile JS) -> carattere reale U+1076B (marcatore di
      segno perduto/illeggibile, documentato nel docstring del modulo);
    - virgole finali prima di `]` o `}` (JSON non le ammette).
    Usato SOLO come fallback quando il parsing stretto fallisce."""
    def repair(m):
        token = m.group()
        if not token.startswith('"'):
            return ""

        def repair_escape(esc):
            if not esc[1]:
                return esc.group()
            cp = int(esc[1], 16)
            return json.dumps(chr(cp), ensure_ascii=0xD800 <= cp <= 0xDFFF)[1:-1]

        return re.sub(r"\\u\{([0-9A-Fa-f]+)\}|\\.", repair_escape, token, flags=re.S)

    # Match complete string tokens first; remove structural trailing commas only outside them.
    return re.sub(r'"(?:[^"\\]|\\.)*"|,\s*(?=[}\]])', repair, s, flags=re.S)



def parse_lineara_js(js_text: str) -> Tuple[List[dict], List[str]]:
    """Estrae i record ["NOME", {...}] dal file JS. Ritorna (record, avvisi). Tollerante a wrapper JS."""
    dec = json.JSONDecoder()
    recs, warns, pos = [], [], 0
    for m in _ENTRY_RE.finditer(js_text):
        if m.start() < pos:
            continue
        try:
            obj, end = dec.raw_decode(js_text, m.end() - 1)
        except json.JSONDecodeError as e:
            # Fallback tollerante: il file reale contiene 9 record con virgole
            # finali negli array e 1 escape \u{1076b} (verificato 2026-12-09 su
            # LinearAInscriptions.js: KH104, KH105, THEZg15, THEZg16, VRYZb2,
            # VRYZb3, KNZg57a, KNZg57b, KNZg58). Senza fallback andrebbero persi.
            obj_text, end = _extract_json_object(js_text, m.end() - 1)
            if obj_text is None:
                warns.append(f"{m.group(1)}: JSON non valido ({e.msg} @ {e.pos})")
                continue
            try:
                obj = json.loads(_sanitize_json_text(obj_text))
            except ValueError as e2:
                warns.append(f"{m.group(1)}: JSON non valido ({e.msg} @ {e.pos}; dopo sanitizzazione: {e2})")
                continue
            warns.append(f"{m.group(1)}: JSON riparato (virgole finali / escape non standard nel file sorgente)")
        pos = end
        name = json.loads('"' + m.group(1) + '"')
        obj.setdefault("name", name)
        recs.append(obj)
    if not recs:
        warns.append("nessun record ['NOME', {...}] riconosciuto: formato diverso dal README?")
    return recs, warns


def _smoke() -> int:
    """Smoke test: snapshot completo se presente, altrimenti campione sintetico.

    Lo snapshot di terzi non e' redistribuito nella repo pubblica: da clone
    pulito il test deve comunque verificare parser e riparazione JSON senza
    rete e senza dati esterni. Il controllo completo sul corpus resta in
    check_all.py dopo `knossos init`.
    """
    from pathlib import Path as _P
    snap = _P(__file__).resolve().parent / "corpus_snapshot_2026-12-09" / "LinearAInscriptions.js"
    if snap.is_file():
        recs, warns = parse_lineara_js(snap.read_text(encoding="utf-8"))
        ok = len(recs) == 1722 and len(warns) == 9 and len(DATA_SOURCES) == 4
        print(f"-- corpus_parser: {'OK' if ok else 'FAIL'} ({len(recs)} record, {len(warns)} avvisi, {len(DATA_SOURCES)} sorgenti)")
        return 0 if ok else 1
    sample = '''var x = [["HT1", {"name":"HT1","words":["ku-ro"]}], ["HT2", {"name":"HT2","words":[],}]];'''
    recs, warns = parse_lineara_js(sample)
    ok = len(recs) == 2 and len(warns) == 1 and len(DATA_SOURCES) == 4
    print(f"-- corpus_parser: {'OK' if ok else 'FAIL'} (snapshot assente, smoke sintetico: {len(recs)} record, {len(warns)} avvisi, {len(DATA_SOURCES)} sorgenti)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(_smoke())
