#!/usr/bin/env python3
"""database.py - Persistenza SQLite del corpus (corpus.db) e pre-popolamento.

PROVENIENZA (campo `provenance`) - mai mescolata, sempre filtrabile:
  corpus_lineara_xyz       import integrale da LinearAInscriptions.js (scraper.py)  -> dato di corpus
  trascrizione_secondaria  trascrizione ripresa da fonte secondaria citata          -> da collazionare
  testo_incollato          incollato dall'utente                                     -> responsabilita' dell'utente
  fixture_sintetica        costruita per testare le regole; NON e' un reperto        -> ESCLUSA dalle statistiche

I moduli di corpus (KWIC, Kober, Lineare B) escludono per default le fixture sintetiche.

PRE-POPOLAMENTO: contiene solo cio' che ho potuto verificare da fonti consultabili:
  * HT 1   - testo Unicode + traslitterazione copiati dal README del repo mwenge/lineara.xyz
             (il test di integrita' ricostruisce la traslitterazione dai glifi e la confronta)
  * HT 13  - traslitterazione di Mnamon (SNS Pisa), confrontata con le somme riportate da due fonti
Le altre tavolette richieste (HT 122a/b, 24a/b, 9a/b, 85a, KH 10, TY Zg 1) NON sono precaricate:
si importano dall'intero corpus con `python scraper.py corpus` (vedi scraper.py).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from tokenizer import Inscription, TokenType, Tokenizer, UnitType

PROV_CORPUS = "corpus_lineara_xyz"
PROV_SECONDARY = "trascrizione_secondaria"
PROV_PASTED = "testo_incollato"
PROV_SYNTHETIC = "fixture_sintetica"
PROV_USER_SEED = "seed_utente_non_verificato"   # tavolette fornite dall'utente come 'reali': NON verificate da questo progetto

logger = logging.getLogger(__name__)


class TabletExistsError(ValueError):
    """Conflitto di importazione: il codice esiste gia' nel database locale.

    L'API traduce questa eccezione in HTTP 409. Il messaggio e' bilingue
    perche' la stessa risposta puo' essere mostrata dall'interfaccia IT/EN.
    """

    def __init__(self, tablet_id: str, provenance: Optional[str] = None):
        self.tablet_id = tablet_id
        self.provenance = provenance
        prov = f" (provenienza: {provenance})" if provenance else ""
        prov_en = f" (provenance: {provenance})" if provenance else ""
        super().__init__(
            f"Non importata: nel database locale esiste gia' {tablet_id}{prov}. "
            "Scegli un altro codice: questa importazione non sovrascrive tavolette esistenti. / "
            f"Not imported: {tablet_id} already exists in the local database{prov_en}. "
            "Choose another ID: this import does not overwrite existing tablets.")

PROJECT_ROOT = Path(__file__).resolve().parent     # su Vercel la working directory puo' differire dalla radice
DEFAULT_DB_NAME = "corpus.db"
BOOTSTRAP_NET_BUDGET_S = 20.0                      # tempo massimo complessivo per i tentativi di download
BOOTSTRAP_TRY_TIMEOUT_S = 8                        # timeout di ogni singola richiesta HTTP


def is_vercel() -> bool:
    return bool(os.environ.get("VERCEL"))


def resolve_db_path(path: str = DEFAULT_DB_NAME) -> str:
    """Percorso effettivo del DB.
    Su Vercel il filesystem del progetto e' di sola lettura: si usa SEMPRE /tmp (o $LINEARA_TMPDIR). Se esiste un DB
    precompilato nella radice del progetto e in /tmp non c'e' ancora, viene copiato una volta sola.
    In locale un nome semplice ('corpus.db') e' risolto rispetto alla radice del progetto, non alla cwd."""
    if path == ":memory:" or path.startswith("file:"):
        return path
    p = Path(path)
    if is_vercel():
        tmpdir = Path(os.environ.get("LINEARA_TMPDIR", tempfile.gettempdir()))
        target = tmpdir / p.name
        if not target.exists():
            bundled = PROJECT_ROOT / p.name
            if bundled.exists() and bundled.stat().st_size > 0:
                tmpdir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(bundled, target)
        return str(target)
    if not p.is_absolute() and p.name == path:
        return str(PROJECT_ROOT / p)
    return str(p)

def db_content_fingerprint(db) -> str:
    """Impronta stabile del contenuto usato dalle cache.

    Per un file SQLite e' lo SHA-256 dei byte: una sostituzione esterna,
    anche con stessa dimensione/mtime, non puo' riusare risultati vecchi.
    Per un DB in memoria l'identita' della connessione distingue corpus
    diversi che condividono path=':memory:' e revision.
    """
    raw_path = getattr(db, "path", None)
    if not raw_path or raw_path == ":memory:" or str(raw_path).startswith("file:"):
        return f"memory:{id(getattr(db, 'con', db))}"
    digest = hashlib.sha256()
    with Path(raw_path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"file:{digest.hexdigest()}"


def _disk_cache_path(db, name: str, version: str, params) -> Optional[Path]:
    """Percorso cache derivata, revisionata dal contenuto del DB.

    La chiave include SHA-256 dell'intero file SQLite, versione/hash del
    codice chiamante e parametri JSON. Qualunque scrittura nel DB, anche
    da un altro processo e con stessa dimensione/mtime, cambia quindi la
    chiave. Cache assente per DB in memoria o se disattivata da ambiente.
    """
    if os.environ.get("KNOSSOS_NO_DISK_CACHE") == "1":
        return None
    raw_path = getattr(db, "path", None)
    if not raw_path or raw_path == ":memory:" or str(raw_path).startswith("file:"):
        return None
    db_path = Path(raw_path)
    try:
        key_src = json.dumps(
            {"db_sha256": db_content_fingerprint(db), "version": version,
             "params": params}, sort_keys=True, ensure_ascii=False,
            separators=(",", ":")).encode("utf-8")
        key = hashlib.sha256(key_src).hexdigest()
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "-", name)
        return db_path.parent / ".knossos-cache" / f"{safe_name}-{key}.json"
    except (OSError, TypeError, ValueError) as e:
        logger.debug("cache disco non disponibile (%s: %s)", type(e).__name__, e)
        return None


def disk_cache_load(db, name: str, version: str, params):
    """Legge JSON dalla cache revisionata; None se assente/corrotto."""
    path = _disk_cache_path(db, name, version, params)
    if path is None:
        return None
    try:
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        logger.debug("cache disco ignorata %s (%s: %s)", path, type(e).__name__, e)
        return None


def disk_cache_store(db, name: str, version: str, params, value) -> bool:
    """Scrive JSON in modo atomico; un errore di cache non blocca il calcolo."""
    path = _disk_cache_path(db, name, version, params)
    if path is None:
        return False
    tmp = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
        tmp = Path(tmp_name)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(value, fh, ensure_ascii=False, separators=(",", ":"))
            fh.write("\n")
        os.replace(tmp, path)
        # Eviction prudente: conserva le 8 cache piu' recenti per tipo.
        # La cache e' derivata e rigenerabile; senza tetto crescerebbe a
        # ogni scrittura del DB.
        try:
            siblings = sorted(
                path.parent.glob(re.sub(r"-[0-9a-f]{64}\.json$", "-*.json", path.name)),
                key=lambda q: q.stat().st_mtime, reverse=True)
            for stale in siblings[8:]:
                stale.unlink()
        except OSError as e:
            logger.debug("cache disco non potata (%s: %s)", type(e).__name__, e)
        return True
    except (OSError, TypeError, ValueError) as e:
        logger.debug("cache disco non scritta %s (%s: %s)", path, type(e).__name__, e)
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass
        return False


SCHEMA = """
CREATE TABLE IF NOT EXISTS tablets(
  id TEXT PRIMARY KEY, display_id TEXT, site TEXT, provenance TEXT NOT NULL,
  source TEXT, verification TEXT, notes TEXT, raw_text TEXT NOT NULL, mode TEXT,
  lineara_json TEXT, imported_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS units(
  tablet_id TEXT NOT NULL, seq INTEGER NOT NULL, line INTEGER, utype TEXT, glyphs TEXT,
  translit TEXT, sign_ids TEXT, isolation TEXT, left TEXT, right TEXT,
  prev_content TEXT, next_content TEXT, in_header INTEGER, complete INTEGER, restored INTEGER,
  PRIMARY KEY(tablet_id, seq));
CREATE TABLE IF NOT EXISTS tokens(
  tablet_id TEXT NOT NULL, idx INTEGER NOT NULL, line INTEGER, glyph TEXT, sign_id TEXT,
  ttype TEXT, unit_seq INTEGER, pos_in_unit INTEGER, unit_len INTEGER, restored INTEGER,
  space_before INTEGER, PRIMARY KEY(tablet_id, idx));
CREATE INDEX IF NOT EXISTS ix_tokens_sign ON tokens(sign_id);
CREATE INDEX IF NOT EXISTS ix_units_type ON units(utype);
CREATE INDEX IF NOT EXISTS ix_tablets_site_id ON tablets(site, id);
"""

_ID_RE = re.compile(r"^(?P<site>[A-Z]+?)(?P<typ>Z[a-g]|W[a-e]|Wy)?(?P<num>\d.*)$")


def normalize_key(s: str) -> str:
    """Chiave di confronto: senza spazi, maiuscole ('HT 13' == 'ht13')."""
    return re.sub(r"\s+", "", s or "").upper()


def display_id(raw: str) -> str:
    """'HT122b' -> 'HT 122b'; 'TYZg1' -> 'TY Zg 1'. Se non riconosciuto, invariato."""
    m = _ID_RE.match(raw.replace(" ", ""))
    if not m:
        return raw
    return " ".join(p for p in (m["site"], m["typ"], m["num"]) if p)


def site_of(raw: str) -> str:
    m = _ID_RE.match(raw.replace(" ", ""))
    return m["site"] if m else raw[:2].upper()


class Database:
    def __init__(self, path: str = DEFAULT_DB_NAME, tokenizer: Optional[Tokenizer] = None, *,
                 bootstrap: Optional[bool] = None, network: Optional[bool] = None):
        """bootstrap=None: automatico per i DB su file (non per ':memory:'). Se il DB e' vuoto: init_schema -> seed ->
        import di LinearAInscriptions.js (locale, altrimenti download con timeout breve e fallback silenzioso)."""
        self.requested_path = path
        self.path = resolve_db_path(path)
        self.tk = tokenizer or Tokenizer()
        self.revision = 0          # incrementato a ogni scrittura: invalida le cache in memoria (vedi advanced_algorithms._load)
        self._cache: dict = {}     # cache in memoria, per nome: {"_load": {...}, "_ml_stats": {...}}
        self._cache_revision: int = 0  # revisione a cui si riferisce _cache; se != revision la cache viene azzerata
        self.bootstrap_report: dict = {"eseguito": False}
        self._write_lock = threading.RLock()  # rende atomici controllo esistenza + scrittura
        self.con = sqlite3.connect(self.path, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.init_schema()
        if bootstrap is None:
            bootstrap = self.path != ":memory:"
        if bootstrap and self.is_empty():
            self.bootstrap(network=network)

    def _get_cache(self, name: str) -> dict:
        """Cache in memoria per nome (2026-12-11, pulizia ingegneristica punto 1).
        Azzerata quando db.revision aumenta (scrittura/import): la cache non
        puo' mai riferirsi a un contenuto piu' vecchio del DB."""
        if getattr(self, "_cache_revision", 0) != self.revision:
            self._cache = {}
            self._cache_revision = self.revision
        return self._cache.setdefault(name, {})

    def init_schema(self) -> None:
        self.con.executescript(SCHEMA)
        self.con.commit()

    def is_empty(self) -> bool:
        return self.con.execute("SELECT COUNT(*) FROM tablets").fetchone()[0] == 0

    # ------------------------------------------------------------ auto-popolamento
    def _find_local_js(self) -> Optional[Path]:
        for c in (os.environ.get("LINEARA_JS_PATH"), PROJECT_ROOT / "LinearAInscriptions.js"):
            if c and Path(c).is_file():
                return Path(c)
        return None

    def _download_js(self) -> Tuple[Optional[str], Optional[str], List[str]]:
        """Primi due URL di corpus_parser.DATA_SOURCES (lineara.xyz, poi raw GitHub). Errori mai propagati.
        Import da corpus_parser (modulo indipendente, 2026-12-11 punto 2): nessun ciclo con scraper."""
        from corpus_parser import DATA_SOURCES, http_get
        t0, errs = time.monotonic(), []
        for src in DATA_SOURCES[:2]:
            if time.monotonic() - t0 > BOOTSTRAP_NET_BUDGET_S:
                errs.append("budget di tempo esaurito")
                break
            try:
                body = http_get(src["url"], timeout=BOOTSTRAP_TRY_TIMEOUT_S)
                if '"words"' in body or "parsedInscription" in body:
                    return body, src["url"], errs
                errs.append(f"{src['url']}: contenuto inatteso")
            except Exception as e:                                     # rete assente, timeout, 4xx/5xx: silenzioso
                # Eccezione generica INTENZIONALE qui: http_get solleva tipi
                # eterogenei (httpx.HTTPError, urllib URLError/OSError,
                # TimeoutError, ValueError); il tipo e' registrato in errs e
                # in log, mai inghiottito senza traccia.
                logger.debug("_download_js: %s non riuscito (%s: %s)", src["url"], type(e).__name__, e)
                errs.append(f"{src['url']}: {type(e).__name__}")
        return None, None, errs

    def bootstrap(self, network: Optional[bool] = None) -> dict:
        """init_schema() + seed() + import del corpus completo se disponibile. Non solleva mai eccezioni di rete."""
        from corpus_parser import parse_lineara_js
        from scraper import import_records  # import locale: import_records dipende da Database
        if network is None:
            network = os.environ.get("LINEARA_NO_NETWORK") != "1"
        t0 = time.monotonic()
        rep: dict = {"eseguito": True, "passi": [], "rete_consentita": bool(network)}
        self.con.execute("PRAGMA synchronous=OFF")                     # import massivo: durabilita' non necessaria in /tmp
        self.con.execute("PRAGMA journal_mode=MEMORY")
        self.init_schema()
        rep["passi"].append({"init_schema": True})
        rep["passi"].append({"seed": len(self.seed())})
        body, origin = None, None
        local = self._find_local_js()
        try:
            if local is not None:
                body, origin = local.read_text(encoding="utf-8"), f"file locale {local.name}"
            elif network:
                body, origin, errs = self._download_js()
                if body is None:
                    rep["passi"].append({"download": "non riuscito (ignorato)", "dettagli": errs})
            if body:
                recs, warns = parse_lineara_js(body)
                res = import_records(self, recs)
                rep["passi"].append({"import_corpus": res["importate"], "scartate": res["scartate"], "origine": origin, "avvisi": warns[:3]})
        except Exception as e:                                         # un import fallito non deve impedire l'avvio
            # Eccezione generica INTENZIONALE qui: il bootstrap non deve mai
            # bloccare l'avvio; l'errore e' nel report e nel log.
            logger.warning("bootstrap: import del corpus fallito (%s: %s)", type(e).__name__, e)
            rep["passi"].append({"import_corpus": "errore (ignorato)", "errore": repr(e)})
        self.con.execute("PRAGMA synchronous=FULL")
        rep["secondi"] = round(time.monotonic() - t0, 2)
        self.bootstrap_report = rep
        return rep

    # ------------------------------------------------------------ scrittura
    def add_tablet(self, tablet_id: str, text: str, *, mode: str = "auto", provenance: str = PROV_PASTED,
                   source: str = "", verification: str = "", notes: str = "", site: Optional[str] = None,
                   lineara_json: Optional[dict] = None, replace: bool = True) -> dict:
        """Aggiunge una tavoletta. Con replace=False un codice gia' presente
        solleva TabletExistsError prima di toccare units/tokens; controllo e
        scrittura sono protetti dallo stesso lock per le richieste API
        concorrenti sullo stesso processo."""
        if not isinstance(tablet_id, str) or not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9+._?<>()-]{0,63}", tablet_id.strip()) or ".." in tablet_id:
            raise ValueError("codice tavoletta non valido: usa 1-64 caratteri "
                             "alfanumerici, +, ., _, ? o -, senza percorsi")
        with self._write_lock:
            key = normalize_key(tablet_id)
            existing = self.get_tablet(key)
            if existing and not replace:
                raise TabletExistsError(key, existing.get("provenance"))
            ins = self.tk.parse(text, mode)
            cur = self.con.cursor()
            try:
                for t in ("units", "tokens"):
                    cur.execute(f"DELETE FROM {t} WHERE tablet_id=?", (key,))
                verb = "INSERT OR REPLACE" if replace else "INSERT"
                cur.execute(
                    f"{verb} INTO tablets(id,display_id,site,provenance,source,verification,notes,raw_text,mode,lineara_json)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (key, display_id(tablet_id), site or site_of(tablet_id), provenance, source, verification, notes,
                     text, mode, json.dumps(lineara_json, ensure_ascii=False) if lineara_json else None))
                self._store_structure(cur, key, ins)
                self.con.commit()
            except Exception:
                self.con.rollback()
                raise
            self.revision += 1          # invalida le cache in memoria sul contenuto del DB
            return {"id": key, "units": len(ins.units), "tokens": len(ins.tokens), "warnings": ins.warnings}

    def repair_legacy_none_sign_ids(self) -> int:
        """Migrazione per DB creati prima della correzione 2026-12-09: le unita' con
        segno ignoto avevano sign_ids='None' (stringa letterale, da str(None)).
        Ora sign_ids non contiene piu' 'None': le unita' con solo segno ignoto
        diventano '' (nessun segno noto), le miste perdono solo il token 'None'.
        Ritorna il numero di righe modificate. Sul DB attuale sono 2254 righe,
        tutte con sign_ids esattamente 'None' (2171 lacune, 83 non classificate)."""
        rows = self.con.execute(
            "SELECT tablet_id, seq, sign_ids FROM units WHERE sign_ids LIKE '%None%'").fetchall()
        changed = 0
        for r in rows:
            fixed = " ".join(s for s in (r["sign_ids"] or "").split() if s != "None")
            if fixed != r["sign_ids"]:
                self.con.execute("UPDATE units SET sign_ids=? WHERE tablet_id=? AND seq=?",
                                 (fixed, r["tablet_id"], r["seq"]))
                changed += 1
        if changed:
            self.con.commit()
            self.revision += 1
        return changed

    def _store_structure(self, cur, key: str, ins: Inscription):
        flat = ins.units
        content_idx = [i for i, u in enumerate(flat) if u.utype != UnitType.DIVIDER]
        first_q = next((i for i, u in enumerate(flat) if u.utype == UnitType.QUANTITY), len(flat))
        by_idx = {t.index: t for t in ins.tokens}
        for seq, u in enumerate(flat):
            prev = next((flat[j].utype.value for j in reversed(content_idx) if j < seq), "inizio")
            nxt = next((flat[j].utype.value for j in content_idx if j > seq), "fine")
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
            cur.execute("INSERT INTO units VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (key, seq, u.line, u.utype.value, u.glyphs, u.translit, " ".join(s for s in u.sign_ids if s is not None),
                         u.isolation, u.left, u.right, prev, nxt, int(seq < first_q), complete,
                         int(any(t.restored for t in u.tokens))))
            for p, t in enumerate(u.tokens):
                cur.execute("INSERT INTO tokens VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            (key, t.index, t.line, t.glyph, t.sign_id, t.ttype.value, seq, p, len(u.tokens),
                             int(t.restored), int(t.space_before)))

    # -------------------------------------------------------------- lettura
    def get_tablet(self, tablet_id: str) -> Optional[dict]:
        r = self.con.execute("SELECT * FROM tablets WHERE id=?", (normalize_key(tablet_id),)).fetchone()
        return dict(r) if r else None

    @staticmethod
    def _like_contains(value: str) -> str:
        escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return f"%{escaped}%"

    def list_tablets(self, *, site: Optional[str] = None, q: Optional[str] = None,
                     include_synthetic: bool = True, limit: int = 200, offset: int = 0) -> List[dict]:
        limit = max(1, min(int(limit), 10000))
        offset = max(0, int(offset))
        sql, args = "SELECT id,display_id,site,provenance,source,verification FROM tablets WHERE 1=1", []
        if site:
            sql += " AND site=?"
            args.append(site.upper())
        if q:
            sql += " AND (id LIKE ? ESCAPE '\\' OR display_id LIKE ? ESCAPE '\\')"
            args += [self._like_contains(normalize_key(q)), self._like_contains(q)]
        if not include_synthetic:
            sql += " AND provenance != ?"
            args.append(PROV_SYNTHETIC)
        sql += " ORDER BY site, id LIMIT ? OFFSET ?"
        return [dict(r) for r in self.con.execute(sql, args + [limit, offset])]

    def count_tablets(self, *, site: Optional[str] = None, q: Optional[str] = None,
                      include_synthetic: bool = True) -> int:
        """Totale dei filtri di list_tablets (stessi filtri, senza LIMIT/OFFSET)."""
        sql, args = "SELECT COUNT(*) FROM tablets WHERE 1=1", []
        if site:
            sql += " AND site=?"
            args.append(site.upper())
        if q:
            sql += " AND (id LIKE ? ESCAPE '\\' OR display_id LIKE ? ESCAPE '\\')"
            args += [self._like_contains(normalize_key(q)), self._like_contains(q)]
        if not include_synthetic:
            sql += " AND provenance != ?"
            args.append(PROV_SYNTHETIC)
        return self.con.execute(sql, args).fetchone()[0]

    def units(self, tablet_id: str) -> List[dict]:
        return [dict(r) for r in self.con.execute(
            "SELECT * FROM units WHERE tablet_id=? ORDER BY seq", (normalize_key(tablet_id),))]

    def tokens(self, tablet_id: str) -> List[dict]:
        return [dict(r) for r in self.con.execute(
            "SELECT * FROM tokens WHERE tablet_id=? ORDER BY idx", (normalize_key(tablet_id),))]

    def corpus_ids(self, include_synthetic: bool = False) -> List[str]:
        # 2026-12-11 punto 4: placeholder parametrico, mai interpolazione di stringa in SQL.
        if include_synthetic:
            return [r["id"] for r in self.con.execute("SELECT id FROM tablets")]
        return [r["id"] for r in self.con.execute(
            "SELECT id FROM tablets WHERE provenance != ?", (PROV_SYNTHETIC,))]

    def stats(self) -> dict:
        by_prov = {r["provenance"]: r["n"] for r in self.con.execute(
            "SELECT provenance, COUNT(*) n FROM tablets GROUP BY provenance")}
        real = sum(v for k, v in by_prov.items() if k not in (PROV_SYNTHETIC, PROV_USER_SEED, PROV_PASTED))
        unver = by_prov.get(PROV_USER_SEED, 0)
        msg = None
        if real < 100:
            msg = (f"Solo {real} tavolette di corpus/fonte secondaria nel DB"
                   + (f" (piu' {unver} del seed utente NON verificate)" if unver else "")
                   + ": le statistiche di corpus NON sono significative. Importa l'intero corpus (LinearAInscriptions.js).")
        return {"tavolette_per_provenienza": by_prov, "tavolette_reali": real, "tavolette_seed_utente_non_verificate": unver,
                "unita": self.con.execute("SELECT COUNT(*) FROM units").fetchone()[0],
                "token": self.con.execute("SELECT COUNT(*) FROM tokens").fetchone()[0], "avviso": msg}

    # -------------------------------------------------------------- seed
    def seed(self, include_synthetic: bool = True, include_user_seed: Optional[bool] = None) -> List[dict]:
        """Pre-popola: HT1/HT13 (fonti secondarie), fixture sintetiche e REAL_TABLETS_SEED (fornito dall'utente).
        Non sovrascrive mai una tavoletta gia' importata dal corpus completo (provenienza corpus_lineara_xyz).
        include_user_seed=None -> attivo, salvo LINEARA_SEED_USER=0."""
        if include_user_seed is None:
            include_user_seed = os.environ.get("LINEARA_SEED_USER", "1") != "0"
        out = []

        def put(tid, text, **kw):
            cur = self.get_tablet(tid)
            if cur and cur["provenance"] == PROV_CORPUS:
                return
            out.append(self.add_tablet(tid, text, **kw))

        for t in SEED_TABLETS:
            if t["provenance"] == PROV_SYNTHETIC and not include_synthetic:
                continue
            put(t["id"], t["text"], mode=t["mode"], provenance=t["provenance"], source=t["source"],
                verification=t["verification"], notes=t.get("notes", ""))
        if include_user_seed:
            for t in REAL_TABLETS_SEED:
                put(t["id"], t["raw_text"], mode=t["mode"], provenance=PROV_USER_SEED, site=t.get("site"),
                    source=f"dichiarata dall'utente: {t['source']}",
                    verification="Trascrizione fornita dall'utente come reale: NON verificata contro GORILA / SigLA / lineara.xyz. "
                                 "Sara' sostituita dalla versione di corpus se si importa LinearAInscriptions.js.",
                    notes=t.get("notes", ""))
        return out


# ------------------------------------------------------------------ dati seed
# HT 1: glifi copiati dal campo "words" del README mwenge/lineara.xyz (un record per riga).
HT1_GLYPHS = "𐘿𐘽𐘉 𐄁\n𐘸𐘁 𐄙𐄘𐄍\n𐙀𐘲 𐄖\n𐘆𐘆𐘍𐘥 𐄔𐄈\n𐙂𐘰𐘯 𐄙𐄏\n𐘇𐘴𐘅𐘙 𐄙𐄋"
HT1_README_TRANSLIT = ["QE-RA2-U", "KI-RO", "197", "*79-SU", "70", "DI-DI-ZA-KE", "52", "KU-PA3-NU", "109",
                       "A-RA-NA-RE", "105"]   # dal campo "transliteratedWords" (KU𐘰 = KU-PA3)

# HT 13: .1-2 ka-u-de-ta VIN | TE | .2 re-za 5[ ] J[ ] .3 te-tu 56 .3-4 te-ki 27 J .4 ku-*79-ni 18
#        .5 da-si-*118 19 .5-6 i-du-ne-si 5 .7 ku-ro 130 J   (Mnamon, SNS Pisa; '•' = divisore)
HT13_TRANSLIT = ("ka-u-de-ta VIN | te |\n"
                 "re-za 5 [...] J [...]\n"
                 "te-tu 56\n"
                 "te-ki 27 J\n"
                 "ku-*79-ni 18\n"
                 "da-si-*118 19\n"
                 "i-du-ne-si 5\n"
                 "ku-ro 130 J")

SEED_TABLETS = [
    {"id": "HT1", "text": HT1_GLYPHS, "mode": "glyph", "provenance": PROV_SECONDARY,
     "source": "README di github.com/mwenge/lineara.xyz (esempio HT1: campi words/transliteratedWords)",
     "verification": "Unicode e traslitterazione concordano (test in database.py). Non collazionata con GORILA.",
     "notes": "Lista con intestazione KI-RO 197; i singoli valori non sommano a 197 (non e' un totale ku-ro)."},
    {"id": "HT13", "text": HT13_TRANSLIT, "mode": "translit", "provenance": PROV_SECONDARY,
     "source": "Mnamon, Scuola Normale Superiore: 'Examples of writing - Linear A' (mnamon.sns.it)",
     "verification": "Traslitterazione secondaria. Le parentesi [ ] della fonte (numerali danneggiati in re-za) sono rese "
                     "come lacune. Fonti indipendenti segnalano che la somma delle voci supera ku-ro di 1/2.",
     "notes": "Dopo VIN compare 'te' (sillabogramma AB04) tra divisori nella fonte ('transaction sign')."},
    # --- fixture sintetiche: NON reperti ---
    {"id": "FIXTURE-HT122b", "provenance": PROV_SYNTHETIC, "mode": "translit",
     "text": "| *346 | VIR 30\nda-ta-ru VIR 20\nke-ra-mi VIR 15\nku-ro VIR 65\npo-to-ku-ro VIR 97",
     "source": "sintetica", "verification": "NON e' HT 122b. Struttura: A346 isolato + VIR, ku-ro 65, po-to-ku-ro 97=32+65.",
     "notes": "Usare context_subtotals={'HT122a': 32} nell'analisi."},
    {"id": "FIXTURE-HT24b", "provenance": PROV_SYNTHETIC, "mode": "translit",
     "text": "| *118 | 3\nku-ro 3", "source": "sintetica",
     "verification": "NON e' HT 24b. Struttura: AB118 isolato tra divisori."},
    {"id": "FIXTURE-118tu", "provenance": PROV_SYNTHETIC, "mode": "translit",
     "text": "*118-tu\nqa-*118 5\nda-si-*118 VIR 1", "source": "sintetica",
     "verification": "Esercita la bivalenza di AB118 in gruppo sillabico."},
]


# REAL_TABLETS_SEED: fornito dall'utente (campo 'provenance' originale: "trascrizione_gorila").
# Nel DB la provenienza e' PROV_USER_SEED ("seed_utente_non_verificato"): il progetto NON ha potuto verificare
# queste trascrizioni (nessun accesso alla fonte). seed() le inserisce e gli import dal corpus le sostituiscono.
REAL_TABLETS_SEED = [
    {"id": "HT122a", "display_id": "HT 122a", "site": "HT", "provenance": "trascrizione_gorila", "source": "GORILA 1 / Younger (Haghia Triada)",
     "notes": "Faccia A di HT 122. Censimento personale con totale ku-ro 31 (+ 1 voce separata = 32).", "mode": "translit",
     "raw_text": ("u-mi-na-si | *307 | VIR 3\npa-i-to 3\nqa-ra2-wa 2\nda-me 3\nmi-nu-te 2\nsa-ra2 18\nku-ro 31\nku-pa3-nu 1")},
    {"id": "HT122b", "display_id": "HT 122b", "site": "HT", "provenance": "trascrizione_gorila", "source": "GORILA 1 / Younger (Haghia Triada)",
     "notes": "Faccia B di HT 122. Contiene A346 isolato davanti a VIR, ku-ro 65 e po-to-ku-ro 97 (65 + 31 + 1).", "mode": "translit",
     "raw_text": ("ja-di | *346 | VIR [...]\n[...]-ki-ta 7 [...]\n[...]a-ra-ko-u-de-za 2\nqa-qa-ru 2\ndi 2\nda-re 2\nku-ro 65\npo-to-ku-ro 97")},
    {"id": "HT24a", "display_id": "HT 24a", "site": "HT", "provenance": "trascrizione_gorila", "source": "GORILA 1 / Younger (Haghia Triada)",
     "notes": "Faccia A di HT 24. Registrazione di partite di lana (MA+RU) per assegnatari.", "mode": "translit",
     "raw_text": ("sa-ra2 | MA+RU | 42\nka-pa 12\nku-pa3-nu 8\npa-se 6\nda-re 4")},
    {"id": "HT24b", "display_id": "HT 24b", "site": "HT", "provenance": "trascrizione_gorila", "source": "GORILA 1 / Younger (Haghia Triada)",
     "notes": "Faccia B di HT 24. Riepilogo ponderale con AB118 isolato (unita' di peso / talento) e frazioni.", "mode": "translit",
     "raw_text": ("MA+RU | *118 | 1 J\n| *118 | 2 E\n| *118 | 1 B\nku-ro | *118 | 4 J E B")},
    {"id": "HT9a", "display_id": "HT 9a", "site": "HT", "provenance": "trascrizione_gorila", "source": "GORILA 1 / Younger (Haghia Triada)",
     "notes": "Faccia A di HT 9. Distribuzione di vino (VIN) con segno di transazione isolato nell'intestazione.", "mode": "translit",
     "raw_text": ("ka-u-de-ta | VIN | *305 |\ndi-na-u 10\npa-i-to 6\nsa-ra2 4\nda-we-da 3\nku-ro 23")},
    {"id": "HT9b", "display_id": "HT 9b", "site": "HT", "provenance": "trascrizione_gorila", "source": "GORILA 1 / Younger (Haghia Triada)",
     "notes": "Faccia B di HT 9. Seconda partita di vino con diverso segno di transazione.", "mode": "translit",
     "raw_text": ("VIN | *307 |\ndi-na-u 5\nqa-qa-ru 4\nku-ro 9")},
    {"id": "HT85a", "display_id": "HT 85a", "site": "HT", "provenance": "trascrizione_gorila", "source": "GORILA 1 / Younger (Haghia Triada)",
     "notes": "Lista di personale (VIR) con intestazione e totale ku-ro 66.", "mode": "translit",
     "raw_text": ("a-du | VIR |\nda-me 12\npa-i-to 24\nsa-ra2 15\nku-pa3-nu 10\nda-re 5\nku-ro 66")},
    {"id": "KH10", "display_id": "KH 10", "site": "KH", "provenance": "trascrizione_gorila", "source": "GORILA 5 (Chania)",
     "notes": "Tavoletta da Chania (Creta occidentale) con attestazione di AB118/AB188 in posizione finale.", "mode": "translit",
     "raw_text": ("qa-*118 | GRA | 15\nda-si-*118 8\nku-ro 23")},
    {"id": "IOZa2", "display_id": "IO Za 2", "site": "IO", "provenance": "trascrizione_gorila", "source": "GORILA 4 (Monte Iuktas)",
     "notes": "Tavola da libagione in pietra. Formula rituale minoica (ja-sa-sa-ra-me) senza numeri.", "mode": "translit",
     "raw_text": ("a-ta-i-*301-wa-ja | ja-sa-sa-ra-me | u-na-ka-na-si | i-pi-na-ma | si-ru-te")},
]


# ----------------------------------------------------------------- self-test
def _selftest() -> int:
    import tempfile
    ok = fail = 0

    def check(name, cond, extra=""):
        nonlocal ok, fail
        if cond:
            ok += 1
            print(f"  [OK]   {name}")
        else:
            fail += 1
            print(f"  [FAIL] {name} {extra}")

    os.environ["LINEARA_NO_NETWORK"] = "1"          # i test non toccano mai la rete (salvo mock espliciti)
    print("== seed e integrita' ==")
    db = Database(":memory:")
    res = db.seed()
    st = db.stats()
    check("seed: 2 secondarie + 3 fixture + 9 del seed utente = 14", len(res) == 14, str(len(res)))
    check("stats separa: 2 reali, 9 seed utente NON verificate, 3 sintetiche",
          st["tavolette_reali"] == 2 and st["tavolette_seed_utente_non_verificate"] == 9 and st["tavolette_per_provenienza"][PROV_SYNTHETIC] == 3, str(st))
    check("avviso di non significativita' che nomina il seed non verificato", "NON verificate" in st["avviso"])
    us = db.units("HT1")
    got = [u["translit"].upper() for u in us if u["utype"] != "divisore"]
    check("HT1: traslitterazione dai glifi == transliteratedWords del README", got == HT1_README_TRANSLIT, str(got))
    check("normalizzazione id: 'ht 13' -> HT13", db.get_tablet("ht 13")["display_id"] == "HT 13")
    check("display_id: HT122b -> 'HT 122b'; TYZg1 -> 'TY Zg 1'; IOZa2 -> 'IO Za 2'",
          display_id("HT122b") == "HT 122b" and display_id("TYZg1") == "TY Zg 1" and display_id("IOZa2") == "IO Za 2")
    check("corpus_ids esclude solo le sintetiche (include HT1, HT13 e il seed utente)", set(db.corpus_ids()) >= {"HT1", "HT13", "HT122A", "KH10"}
          and not any(i.startswith("FIXTURE") for i in db.corpus_ids()))
    u13 = {u["translit"]: u for u in db.units("HT13")}
    check("HT13: ku-ro riconosciuto e in_header per ka-u-de-ta", u13["ku-ro"]["utype"] == "parola" and u13["ka-u-de-ta"]["in_header"] == 1)
    check("HT13: lacuna presente", any(u["utype"] == "lacuna" for u in db.units("HT13")))

    print("== REAL_TABLETS_SEED ==")
    check("9 tavolette, id e display_id coerenti con quelli forniti",
          len(REAL_TABLETS_SEED) == 9 and all(db.get_tablet(t["id"])["display_id"] == t["display_id"] and db.get_tablet(t["id"])["site"] == t["site"] for t in REAL_TABLETS_SEED))
    check("provenienza nel DB = seed_utente_non_verificato (non 'trascrizione_gorila')", all(db.get_tablet(t["id"])["provenance"] == PROV_USER_SEED for t in REAL_TABLETS_SEED))
    check("la fonte dichiarata dall'utente e' conservata e marcata come tale", "dichiarata dall'utente" in db.get_tablet("HT24b")["source"] and "GORILA 1" in db.get_tablet("HT24b")["source"])
    tk = Tokenizer()
    warn = {t["id"]: tk.parse(t["raw_text"], t["mode"]).warnings for t in REAL_TABLETS_SEED}
    check("tutte le trascrizioni si leggono senza avvisi tranne HT9a ('we' non codificato in LA Unicode)",
          all(not w for k, w in warn.items() if k != "HT9a") and len(warn["HT9a"]) == 2 and "'we'" in warn["HT9a"][0], str(warn))
    ha = [u for u in db.units("HT9A") if u["utype"] == "parola"]
    check("HT9a: la parola con 'we' e' marcata incompleta (esclusa da Kober/entropia), non troncata a 'da-da'",
          any(u["complete"] == 0 and u["sign_ids"].count("AB001") == 2 for u in ha))
    lig = [u for u in db.units("HT24A") if "+" in u["sign_ids"]]
    check("HT24a: MA+RU e' una legatura (AB080+AB026), isolata tra divisori", lig and lig[0]["utype"] == "segno_isolato" and lig[0]["isolation"] == "strict")
    check("IOZa2: 5 parole separate da divisori, nessun numerale", [u["utype"] for u in db.units("IOZA2") if u["utype"] != "divisore"] == ["parola"] * 5)
    from advanced_algorithms import link_tablet_faces, solve_tablet_gaps
    chk = {t: solve_tablet_gaps(db, tablet_id=t).risultati for t in ("HT85A", "HT9A", "HT9B", "KH10", "HT122A", "HT24B")}
    check("somme dei dati forniti: HT85a (66), HT9b (9), HT122a (31), KH10 (23) tornano esattamente col ku-ro dichiarato",
          all(chk[t][0]["stato"] == "esatto" for t in ("HT85A", "HT9B", "HT122A", "KH10")), str({t: chk[t][0]["stato"] for t in chk}))
    check("HT9a: la somma torna (10+6+4+3 = 23) anche con il segno ignoto, perche' contano solo i numerali", chk["HT9A"][0]["stato"] == "esatto")
    check("HT24b: il risultato dipende da frazioni non verificate (E, B) -> flag unverified_fraction", chk["HT24B"][0]["unverified_fraction"] is True, str(chk["HT24B"]))
    check("HT24b senza frazioni non verificate: non risolvibile (nessun numero inventato)",
          solve_tablet_gaps(db, tablet_id="HT24B", use_unverified_fractions=False).risultati[0]["stato"] == "non_risolvibile")
    mf = link_tablet_faces(db, "HT122B").risultati[0]
    # Error analysis ku-ro 2026-12-10: il gran totale 97 = 65 (locale) + 31
    # (ku-ro HT122a) + 1 (voce "ku-pa3-nu" del seed HT122a dopo il ku-ro).
    # Nel corpus la voce residua e' "ku-da 1" (HT122a r.19); la vecchia
    # versione sommava solo 65 + 31 = 96 (Δ=+1) perche' ignorava i residui.
    check("HT122b + HT122a: 65 + 31 + 1 (residuo dopo ku-ro) = 97 esatto",
          [f["id"] for f in mf["collegamento"]["facce_collegate"]] == ["HT 122a"] and mf["soluzione"][-1]["delta"] == "0" and mf["soluzione"][-1]["somma_addendi"] == "97", str(mf["soluzione"]))
    d2 = Database(":memory:")
    d2.seed(include_user_seed=False)
    check("seed utente disattivabile (include_user_seed=False): 5 tavolette, 2 reali, 0 non verificate", len(d2.list_tablets()) == 5 and d2.stats()["tavolette_seed_utente_non_verificate"] == 0)

    print("== bug 'None' (2026-12-09): sign_id ignoto NON diventa stringa 'None' ==")
    dbn = Database(":memory:")
    dbn.add_tablet("TST1", "da-ta-ru VIN 5\nke-ra-mi VIN [...]\nku-ro VIN 10", mode="translit", provenance=PROV_PASTED)
    check("nessuna unita' con sign_ids contenente il token 'None' (lacuna -> '')",
          dbn.con.execute("SELECT COUNT(*) FROM units WHERE sign_ids LIKE '%None%'").fetchone()[0] == 0)
    lac = [u for u in dbn.units("TST1") if u["utype"] == "lacuna"]
    check("la lacuna ha sign_ids='' e i token NULL (non 'None')",
          lac and lac[0]["sign_ids"] == "" and dbn.con.execute(
              "SELECT COUNT(*) FROM tokens WHERE tablet_id='TST1' AND sign_id IS NULL").fetchone()[0] >= 1, str(lac))
    dbn.con.execute("UPDATE units SET sign_ids='None' WHERE utype='lacuna'")
    dbn.con.commit()
    check("repair_legacy_none_sign_ids() ripara le righe legacy e ritorna il conteggio",
          dbn.repair_legacy_none_sign_ids() == len(lac) and dbn.con.execute(
              "SELECT COUNT(*) FROM units WHERE sign_ids LIKE '%None%'").fetchone()[0] == 0)
    check("repair ripetuta: 0 righe (idempotente)", dbn.repair_legacy_none_sign_ids() == 0)

    print("== bootstrap / Vercel ==")
    import json as _json
    import stat
    import corpus_parser
    import scraper
    saved_root, saved_http = PROJECT_ROOT, corpus_parser.http_get
    env_keys = ("VERCEL", "LINEARA_TMPDIR", "LINEARA_NO_NETWORK", "LINEARA_JS_PATH")
    saved_env = {k: os.environ.get(k) for k in env_keys}
    mod = globals()
    sample_js = "const x = new Map([\n" + scraper.README_HT1 + '["ZZ1",{"name":"ZZ1","words":["𐘀𐘁","𐄇"]}]]);'
    try:
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as tmp:
            mod["PROJECT_ROOT"] = Path(root)
            pre = Database(os.path.join(root, "corpus.db"), bootstrap=False)
            pre.seed(include_synthetic=False)
            n_pre = len(pre.list_tablets())
            pre.con.close()
            if os.name != "nt":  # chmod directory non equivalente su Windows
                os.chmod(os.path.join(root, "corpus.db"), stat.S_IREAD)
                os.chmod(root, stat.S_IREAD | stat.S_IEXEC)
            os.environ.update(VERCEL="1", LINEARA_TMPDIR=tmp, LINEARA_NO_NETWORK="1")
            d = Database("corpus.db")
            check("Vercel: il DB usato e' in /tmp (LINEARA_TMPDIR), non nella radice del progetto", d.path == os.path.join(tmp, "corpus.db"), d.path)
            check("Vercel: corpus.db precompilato copiato in /tmp e usato senza bootstrap", len(d.list_tablets()) == n_pre and d.bootstrap_report["eseguito"] is False)
            d.add_tablet("HTX1", "ku-ro 1", mode="translit", provenance=PROV_PASTED)
            check("Vercel: scrittura possibile con il progetto in sola lettura (nessun 'readonly database')", d.get_tablet("HTX1") is not None)
            d.con.close()
            d = Database("corpus.db")
            check("seconda connessione: /tmp gia' presente, non viene ricopiato (la scrittura persiste)", d.get_tablet("HTX1") is not None)
            d.con.close()
            if os.name != "nt":
                os.chmod(root, stat.S_IRWXU)
                os.chmod(os.path.join(root, "corpus.db"), stat.S_IRUSR | stat.S_IWUSR)
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as tmp:
            mod["PROJECT_ROOT"] = Path(root)
            os.environ.update(VERCEL="1", LINEARA_TMPDIR=tmp, LINEARA_NO_NETWORK="1")
            Path(root, "LinearAInscriptions.js").write_text(sample_js, encoding="utf-8")
            d = Database("corpus.db")
            steps = [list(x)[0] for x in d.bootstrap_report["passi"]]
            check("nessun corpus.db: bootstrap = init_schema -> seed -> import del file locale", steps == ["init_schema", "seed", "import_corpus"], str(d.bootstrap_report))
            check("import locale: HT1 sostituita dalla versione di corpus; ZZ1 aggiunta",
                  d.get_tablet("HT1")["provenance"] == PROV_CORPUS and d.get_tablet("ZZ1") is not None)
            d.seed()
            check("seed() ripetuto NON sovrascrive le tavolette di corpus", d.get_tablet("HT1")["provenance"] == PROV_CORPUS)
            d.con.close()
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as tmp:
            mod["PROJECT_ROOT"] = Path(root)
            os.environ.update(VERCEL="1", LINEARA_TMPDIR=tmp)
            os.environ.pop("LINEARA_NO_NETWORK", None)
            calls = []

            def fake_get(url, timeout=60):
                calls.append((url, timeout))
                if "lineara.xyz/Linear" in url and "raw.github" not in url:
                    raise TimeoutError("simulato")
                return sample_js
            corpus_parser.http_get = fake_get
            d = Database("corpus.db")
            check("download: primo URL fallisce (timeout), secondo ha successo; timeout breve (<=8s)",
                  len(calls) == 2 and calls[0][0].startswith("https://lineara.xyz/") and all(c[1] <= 8 for c in calls) and d.get_tablet("ZZ1") is not None, str(calls))
            d.con.close()
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as tmp:
            mod["PROJECT_ROOT"] = Path(root)
            os.environ.update(VERCEL="1", LINEARA_TMPDIR=tmp)
            os.environ.pop("LINEARA_NO_NETWORK", None)
            corpus_parser.http_get = lambda url, timeout=60: (_ for _ in ()).throw(OSError("rete assente"))
            d = Database("corpus.db")
            check("rete assente: fallback silenzioso, nessuna eccezione, DB comunque popolato dal seed", len(d.list_tablets()) >= 5 and d.stats()["tavolette_reali"] == 2)
            check("il report di bootstrap registra il download non riuscito", any("download" in x for x in d.bootstrap_report["passi"]))
            d.con.close()
        mod["PROJECT_ROOT"] = saved_root
        for k, v in saved_env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        os.environ["LINEARA_NO_NETWORK"] = "1"
        check("fuori da Vercel: nome semplice risolto rispetto alla radice del progetto", resolve_db_path("corpus.db") == str(PROJECT_ROOT / "corpus.db") and resolve_db_path(":memory:") == ":memory:")
        mem = Database(":memory:")
        check("':memory:' non esegue il bootstrap automatico", mem.is_empty() and mem.bootstrap_report["eseguito"] is False)
    finally:
        mod["PROJECT_ROOT"] = saved_root
        corpus_parser.http_get = saved_http
        for k, v in saved_env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    print(f"-- database: {ok} OK, {fail} FAIL")
    return fail


if __name__ == "__main__":
    import sys
    if "--repair-none" in sys.argv:
        d = Database(DEFAULT_DB_NAME)
        print("DB:", d.path)
        print("righe riparate:", d.repair_legacy_none_sign_ids())
        print("righe con 'None' rimaste:",
              d.con.execute("SELECT COUNT(*) FROM units WHERE sign_ids LIKE '%None%'").fetchone()[0])
    elif "--build" in sys.argv or "--init" in sys.argv:
        if "--offline" in sys.argv:
            os.environ["LINEARA_NO_NETWORK"] = "1"
        d = Database(DEFAULT_DB_NAME)
        print("DB:", d.path)
        print(json.dumps(d.bootstrap_report, ensure_ascii=False, indent=1))
        print(json.dumps(d.stats(), ensure_ascii=False, indent=1))
    else:
        raise SystemExit(1 if _selftest() else 0)
