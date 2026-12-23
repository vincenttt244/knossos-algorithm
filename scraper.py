#!/usr/bin/env python3
"""scraper.py - Acquisizione di tavolette da lineara.xyz, da URL, o da testo incollato.

FORMATO REALE DEI DATI (README di github.com/mwenge/lineara.xyz): LinearAInscriptions.js e' una raccolta di
coppie  ["HT1", {"name":"HT1","parsedInscription":"...","transcription":"...","words":[...],
"transliteratedWords":[...],"translatedWords":[...],"image":...}]  dove "words" contiene parole, numerali e "\\n".
Il carattere U+1076B (non assegnato in Unicode) e' usato dal sito come marcatore di segno perduto/illeggibile.

Strategia (tutta dichiarata, nessun URL inventato):
  1. fetch diretto del file dati, provando in ordine le sorgenti in DATA_SOURCES;
  2. fallback: parsing di una pagina HTML (item o dump) con BeautifulSoup + regex sui blocchi Unicode;
  3. testo incollato: blocchi Unicode oppure traslitterazione GORILA/Younger (normalizzata).

NOTA (aggiornata 2026-12-09, ore 23:31-23:32 CET): il fetch live E' stato eseguito e verificato in
sandbox: `fetch_corpus` importa 1712 tavolette da lineara.xyz (1722 record nel
file, 10 con testo vuoto scartati, 9 record riparati dal parser tollerante).
Le sorgenti `inscriptions.json` e `corpus.js` hanno risposto HTTP 404 e sono
marcate come assenti in DATA_SOURCES. In ambienti con proxy autenticato httpx
puo' fallire e http_get ricade su urllib (vedi nota in http_get).
SNAPSHOT: il file e' archiviato in `corpus_snapshot_2026-12-09/` con SHA-256
9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e, dopo che
Vincenzo ha segnalato la scomparsa del file su GitHub. Verifica 2026-12-09:
lineara.xyz 200 e raw GitHub `mwenge/lineara.xyz/master` 200 e IDENTICHE;
il percorso `lineara/lineara.github.io/master` e' 404 (non e' il percorso
usato dal progetto) e il branch `main` di mwenge e' 404 (il branch e' master).
"""
from __future__ import annotations

import json
import logging
import re
import sqlite3
import sys
import urllib.request
from typing import Dict, Iterable, List, Optional, Tuple

logger = logging.getLogger(__name__)

from database import PROV_CORPUS, PROV_PASTED, Database, TabletExistsError, normalize_key

# Parser puro e sorgenti dati: modulo indipendente corpus_parser.py
# (2026-12-11 punto 2: spezza il ciclo database <-> scraper). Qui sono
# riesportati per retrocompatibilita': `from scraper import parse_lineara_js`
# e `scraper.DATA_SOURCES` continuano a funzionare.
from corpus_parser import (DATA_SOURCES, GLYPH_RE, GLYPH_RUN_RE, _ENTRY_RE,
                           _extract_json_object, _sanitize_json_text, http_get,
                           parse_lineara_js)


def words_to_text(words: Iterable[str]) -> str:
    """Ricostruisce il testo da `words`: parole separate da spazio, '\\n' = a capo."""
    out, line = [], []
    for w in words:
        if w == "\n":
            out.append(" ".join(line))
            line = []
        elif w:
            line.append(w)
    out.append(" ".join(line))
    return "\n".join(l for l in out if l.strip())


def record_to_tablet(rec: dict) -> dict:
    name = rec["name"]
    if rec.get("words"):
        text, how = words_to_text(rec["words"]), "words"
    else:
        text, how = rec.get("parsedInscription") or rec.get("transcription") or "", "parsedInscription"
    return {"id": name, "text": text, "mode": "glyph", "provenance": PROV_CORPUS,
            "source": "lineara.xyz / LinearAInscriptions.js (GORILA via G. Douros)",
            "verification": f"testo ricostruito da campo '{how}'; non collazionato",
            "extra": {k: rec.get(k) for k in ("transliteratedWords", "translatedWords", "image") if rec.get(k)}}


def import_records(db: Database, records: List[dict], *, progress=None,
                   replace_existing: bool = True) -> dict:
    ok, bad = 0, []
    for i, rec in enumerate(records):
        try:
            t = record_to_tablet(rec)
            if not t["text"].strip():
                bad.append((rec.get("name"), "testo vuoto"))
                continue
            db.add_tablet(t["id"], t["text"], mode="glyph", provenance=t["provenance"], source=t["source"],
                          verification=t["verification"], lineara_json={**t["extra"]},
                          replace=replace_existing)
            ok += 1
        except TabletExistsError:
            raise  # conflitto di sovrascrittura: mai declassato a semplice scarto
        except (KeyError, ValueError, TypeError, AttributeError, sqlite3.Error) as e:
            # Un record difettoso non deve fermare l'import (comportamento
            # invariato); lo scarto e' registrato, non inghiottito.
            logger.debug("import_records: record %s scartato (%s: %s)", rec.get("name"), type(e).__name__, e)
            bad.append((rec.get("name"), repr(e)))
        if progress and i % 200 == 0:
            progress(i, len(records))
    return {"importate": ok, "scartate": len(bad), "dettaglio_scarti": bad[:20]}


def fetch_corpus(db: Database, sources: Optional[List[dict]] = None, log=print) -> dict:
    tried = []
    for s in sources or DATA_SOURCES:
        try:
            log(f"[scraper] provo {s['url']} ({'verificato' if s['verified'] else 'ipotesi'})")
            body = http_get(s["url"])
            if s["url"].endswith(".json"):
                data = json.loads(body)
                recs = data if isinstance(data, list) else list(data.values())
                recs = [r if isinstance(r, dict) else r[1] for r in recs]
                warns = []
            else:
                recs, warns = parse_lineara_js(body)
            if recs:
                res = import_records(db, recs)
                res.update(sorgente=s["url"], avvisi=warns[:10], tentativi=tried)
                return res
            tried.append({"url": s["url"], "esito": "nessun record", "avvisi": warns[:3]})
        except Exception as e:
            # Eccezione generica INTENZIONALE qui: la sorgente puo' fallire
            # per rete, parsing o import; l'esito e' registrato in `tried`.
            logger.debug("fetch_corpus: sorgente %s fallita (%s: %s)", s["url"], type(e).__name__, e)
            tried.append({"url": s["url"], "esito": f"errore: {e!r}"})
    return {"importate": 0, "errore": "nessuna sorgente dati raggiungibile/valida", "tentativi": tried,
            "suggerimento": "Scarica LinearAInscriptions.js a mano e usa: python scraper.py file LinearAInscriptions.js"}


# ----------------------------------------------------- 2. fallback HTML
def parse_html(html: str) -> dict:
    """Euristica: estrae i blocchi di glifi Lineare A da una pagina HTML. Struttura del sito NON verificata:
    controllare sempre il risultato nell'anteprima prima di salvare."""
    try:
        from bs4 import BeautifulSoup  # type: ignore
        soup = BeautifulSoup(html, "html.parser")
        for t in soup(["script", "style"]):
            t.decompose()
        title = (soup.title.string.strip() if soup.title and soup.title.string else "")
        blocks = []
        for el in soup.find_all(["div", "p", "pre", "span", "td", "li"]):
            if el.find(["div", "p", "pre", "td", "li"]):
                continue                                  # solo elementi foglia
            txt = el.get_text("\n", strip=False)
            if len(GLYPH_RE.findall(txt)) >= 2:
                blocks.append(re.sub(r"[ \t]+", " ", txt).strip())
        method = "bs4/foglie"
    except ImportError:
        title, blocks, method = "", [m.group().strip() for m in GLYPH_RUN_RE.finditer(html)], "regex"
    if not blocks:
        blocks = [m.group().strip() for m in GLYPH_RUN_RE.finditer(html)]
        method += "+regex"
    best = max(blocks, key=lambda b: len(GLYPH_RE.findall(b)), default="")
    return {"titolo": title, "testo": best, "metodo": method, "candidati": len(blocks),
            "avviso": "Parsing euristico: verifica il testo prima di importare." if best else "nessun glifo trovato"}


def id_from_url(url: str) -> str:
    m = re.search(r"/([A-Za-z0-9_.()+-]+?)\.html?$", url)
    return m.group(1) if m else re.sub(r"\W+", "", url)[-16:]


def fetch_url(db: Database, url: str, tablet_id: Optional[str] = None, *, save: bool = True,
              force: bool = False) -> dict:
    """Importa da URL senza sovrascrivere codici esistenti, salvo force=True
    esplicito del chiamante locale. L'API non espone force: per aggiornare
    l'intero corpus resta l'endpoint dedicato /api/import/corpus."""
    body = http_get(url)
    if url.endswith((".js", ".json")) or _ENTRY_RE.search(body[:2_000_000] if len(body) > 2_000_000 else body):
        recs, warns = parse_lineara_js(body)
        if recs:
            if not save:
                return {"anteprima": [r["name"] for r in recs[:50]], "record": len(recs), "avvisi": warns[:5]}
            if not force:
                seen = set()
                for rec in recs:
                    t = record_to_tablet(rec)
                    if not t["text"].strip():
                        continue
                    key = normalize_key(t["id"])
                    existing = db.get_tablet(key)
                    if existing or key in seen:
                        raise TabletExistsError(key, existing.get("provenance") if existing else "duplicato nel file")
                    seen.add(key)
            return import_records(db, recs, replace_existing=force)
    p = parse_html(body)
    tid = tablet_id or id_from_url(url)
    out = {"tablet_id": tid, **p}
    if save and p["testo"]:
        out["salvata"] = db.add_tablet(tid, p["testo"], mode="glyph", provenance=PROV_PASTED,
                                       source=url, verification="HTML euristico, da verificare",
                                       replace=force)
    return out


# ------------------------------------------------------- 3. testo incollato
_SUBS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
LOGOGRAMS = {"VIR", "VIN", "GRA", "FIC", "OLIV", "OLE", "TELA", "CYP", "CAP", "OVIS", "SUS", "BOS", "EQU", "AROM",
             "MUL", "VAS", "LANA", "NI"}
FRACTION_LETTERS = {"A", "B", "D", "E", "F", "H", "J", "K", "L", "W", "X", "Y", "JE", "L2", "L3", "L4", "L6"}


def normalize_pasted(text: str) -> Tuple[str, str, List[str]]:
    """Ritorna (testo_canonico, modo, note). Gestisce glifi Unicode oppure traslitterazione GORILA/Younger:
    numeri di riga '.1', '.2-3'; divisore '•' o '·'; '[ ]' / '[?]' / '[...]' come lacune; 'RA₂' -> ra2;
    sillabe in maiuscolo (KI-RO); logogrammi in maiuscolo; lettere frazionarie dopo un numero."""
    notes: List[str] = []
    if GLYPH_RE.search(text):
        t = text.replace("\r", "")
        return t, "glyph", ["Rilevati glifi Unicode: testo usato com'e'."]
    t = text.replace("\r", "").translate(_SUBS)
    t = re.sub(r"\s*\.(\d+)(?:-\d+)?\s+", lambda m: "\n", " " + t) if re.search(r"(^|\s)\.\d+", " " + t) else t
    if "\n" in t:
        notes.append("Numeri di riga '.N' convertiti in a capo.")
    t = t.replace("•", " | ").replace("·", " | ").replace("𐄁", " | ")
    t = re.sub(r"\[\s*\]", " [...] ", t)
    t = re.sub(r"\[\s*\?\s*\]", " [?] ", t)
    out_lines = []
    for ln in t.split("\n"):
        toks, prev_num = [], False
        for w in re.split(r"(\s+|\|)", ln):
            if not w or w.isspace():
                continue
            if w in ("|", "[...]", "[?]") or re.fullmatch(r"\d+(/\d+)?", w) or w.startswith(("*", "[")):
                toks.append(w)
                prev_num = bool(re.fullmatch(r"\d+(/\d+)?", w))
                continue
            core = re.sub(r"[^A-Za-z0-9\-*+]", "", w)
            if core.upper() in LOGOGRAMS and "-" not in core:
                toks.append(core.upper())
                prev_num = False
            elif prev_num and core.upper() in FRACTION_LETTERS:
                toks.append(core.upper())
                prev_num = True
            else:
                toks.append(re.sub(r"[A-Za-z]+", lambda m: m.group().lower(), core) if core else w)
                prev_num = False
        out_lines.append(" ".join(toks))
    return "\n".join(l for l in out_lines if l.strip()), "translit", notes


def import_pasted(db: Database, text: str, tablet_id: str, *, save: bool = True,
                  source: str = "testo incollato", force: bool = False) -> dict:
    canon, mode, notes = normalize_pasted(text)
    preview = db.tk.parse(canon, mode)
    out = {"tablet_id": tablet_id, "modo": mode, "testo_canonico": canon, "note": notes,
           "unita": len(preview.units), "avvisi": preview.warnings}
    if save:
        out["salvata"] = db.add_tablet(tablet_id, canon, mode=mode, provenance=PROV_PASTED, source=source,
                                       verification="inserita dall'utente; non verificata", replace=force)
    return out


# ----------------------------------------------------------------- self-test
README_HT1 = '''
["HT1",{
    "image": "images/HT1-Inscription.jpg",
    "name": "HT1",
    "parsedInscription": "𐘿𐘽𐘉𐄁\\n𐘸𐘁𐄙𐄘𐄍\\n𐙀𐘲𐄖\\n𐘆𐘆𐘍𐘥𐄔𐄈\\n𐙂𐘰𐘯𐄙𐄏\\n𐘇𐘴𐘅𐘙𐄙𐄋",
    "tracingImage": "images/HT1-Tracing.jpg",
    "transcription": "x",
    "translatedWords": ["QE-RA2-U","𐄁","\\n","KI-RO(owed)","197"],
    "transliteratedWords": ["QE-RA2-U","𐄁","\\n","KI-RO","197","\\n","𐙀-SU","70","\\n","DI-DI-ZA-KE","52","\\n","KU𐘰-NU","109","\\n","A-RA-NA-RE","105"],
    "words": ["𐘿𐘽𐘉","𐄁","\\n","𐘸𐘁","𐄙𐄘𐄍","\\n","𐙀𐘲","𐄖","\\n","𐘆𐘆𐘍𐘥","𐄔𐄈","\\n","𐙂𐘰𐘯","𐄙𐄏","\\n","𐘇𐘴𐘅𐘙","𐄙𐄋"]
}],
'''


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

    print("== parser file dati (formato README, HT1 reale) ==")
    wrapped = "const inscriptions = new Map([\n" + README_HT1 + \
        '["ZZtest",{"name":"ZZtest","words":["𐘀𐘁","𐄇"]}],\n]);'
    recs, w = parse_lineara_js(wrapped)
    check("estrae 2 record dal wrapper JS", [r["name"] for r in recs] == ["HT1", "ZZtest"], str(w))
    t = record_to_tablet(recs[0])
    check("testo ricostruito da 'words' (6 righe)", t["text"].count("\n") == 5)
    db = Database(":memory:")
    res = import_records(db, recs)
    check("import in SQLite", res["importate"] == 2 and db.get_tablet("ht 1")["provenance"] == PROV_CORPUS, str(res))
    got = [u["translit"].upper() for u in db.units("HT1") if u["utype"] not in ("divisore",)]
    check("HT1 importata: traslitterazione dai glifi == README",
          got == ["QE-RA2-U", "KI-RO", "197", "*79-SU", "70", "DI-DI-ZA-KE", "52", "KU-PA3-NU", "109", "A-RA-NA-RE", "105"], str(got))
    r2, w2 = parse_lineara_js("[\"BAD\",{\"name\": }]")
    check("JSON difettoso: avviso, nessun crash", r2 == [] and w2)
    print("== parser tollerante (difetti reali del file lineara.xyz, 2026-12-09) ==")
    trailing = '["KH104",{"name":"KH104","words":["𐙉","𐄇","grain",],"transliteratedWords":["GRA",]}]'
    recs3, w3 = parse_lineara_js(trailing)
    check("virgola finale in array: record riparato, non perso",
          len(recs3) == 1 and recs3[0]["name"] == "KH104" and any("riparato" in x for x in w3), str(w3))
    esc = '["KNZg57b",{"name":"KNZg57b","words":["𐘚","\\u{1076b}","𐙉"]}]'
    recs4, w4 = parse_lineara_js(esc)
    check("escape \\\\u{1076b}: riparato nel marcatore U+1076B",
          len(recs4) == 1 and "\U0001076b" in recs4[0]["words"], str(w4))
    check("_sanitize_json_text ripara virgole finali ed escape \\\\u{...} senza toccare i valori",
          _sanitize_json_text('{"a": [1, 2,], "b": "\\u{1076b}"}') == '{"a": [1, 2], "b": "\U0001076b"}')
    repaired, _ = parse_lineara_js(r'["TEST1",{"note":"a, } and \\u{1076b}","words":["\u{1076b}"],}]')
    check("la riparazione rispetta virgole e backslash letterali nelle stringhe",
          repaired and repaired[0]["note"] == r"a, } and \u{1076b}"
          and repaired[0]["words"] == ["\U0001076b"])
    check("_extract_json_object trova la fine dell'oggetto rispettando le stringhe",
          _extract_json_object('{"a": "}x", "b": 1} resto', 0)[0] == '{"a": "}x", "b": 1}')
    print("== fallback HTML ==")
    h = parse_html("<html><title>HT 1</title><body><div>ciao</div><div>𐘿𐘽𐘉<br>𐘸𐘁 𐄙𐄘𐄍</div><script>x</script></body></html>")
    check("HTML: estrae il blocco di glifi (euristico)", "𐘸𐘁" in h["testo"] and h["titolo"] == "HT 1", str(h))
    check("id da URL item", id_from_url("https://lineara.xyz/items/HT1.html") == "HT1")
    print("== testo incollato ==")
    pasted = ".1-2 ka-u-de-ta VIN • TE • .2 re-za 5[ ] J[ ] .3 te-tu 56 .3-4 te-ki 27 J .4 ku-*79-ni 18 .5 da-si-*118 19 .5-6 i-du-ne-si 5 .7 ku-ro 130 J"
    canon, mode, _ = normalize_pasted(pasted)
    check("traslitterazione Younger/Mnamon normalizzata", mode == "translit" and "ku-ro 130 J" in canon and "|" in canon, canon)
    up, mode, _ = normalize_pasted("KA-U-DE-TA VIN\nKU-RO 10 J")
    check("sillabe MAIUSCOLO -> minuscolo, logogrammi e frazione preservati", "ka-u-de-ta VIN" in up and "ku-ro 10 J" in up, up)
    lg, _, _ = normalize_pasted("SA-RA₂ • MA+RU • 42")
    check("ligatura MA+RU preservata dalla normalizzazione ('+' non rimosso)", "ma+ru" in lg and "|" in lg, lg)
    sub, _, _ = normalize_pasted("QE-RA₂-U")
    check("pedice RA₂ -> ra2", sub == "qe-ra2-u", sub)
    res = import_pasted(db, pasted, "HT13-incollata")
    check("import incollato: salvata con provenienza 'testo_incollato'", res["salvata"]["tokens"] > 20
          and db.get_tablet("HT13-incollata")["provenance"] == PROV_PASTED)
    res = import_pasted(db, "𐙂𐘁 𐄇𐄇", "G1", save=False)
    check("anteprima senza salvare (glifi)", res["modo"] == "glyph" and "salvata" not in res)
    check("fetch_corpus senza rete: errore gestito con suggerimento",
          "suggerimento" in fetch_corpus(Database(":memory:"), sources=[{"url": "http://127.0.0.1:1/x.js", "verified": False}], log=lambda *_: None))
    print(f"-- scraper: {ok} OK, {fail} FAIL")
    return fail


def _cli(argv: List[str]) -> int:
    if len(argv) < 2 or argv[1] == "test":
        return _selftest()
    db = Database("corpus.db")
    cmd = argv[1]
    if cmd == "corpus":
        print(json.dumps(fetch_corpus(db), ensure_ascii=False, indent=1))
    elif cmd == "url" and len(argv) > 2:
        print(json.dumps(fetch_url(db, argv[2], argv[3] if len(argv) > 3 else None), ensure_ascii=False, indent=1))
    elif cmd == "file" and len(argv) > 2:
        recs, warns = parse_lineara_js(open(argv[2], encoding="utf-8").read())
        print(json.dumps({**import_records(db, recs), "avvisi": warns[:10]}, ensure_ascii=False, indent=1))
    elif cmd == "paste" and len(argv) > 3:
        print(json.dumps(import_pasted(db, open(argv[3], encoding="utf-8").read(), argv[2]), ensure_ascii=False, indent=1))
    else:
        print("uso: scraper.py [test | corpus | url URL [ID] | file LinearAInscriptions.js | paste ID file.txt]")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli(sys.argv))
