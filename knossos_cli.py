#!/usr/bin/env python3
"""knossos_cli.py - Comando `knossos` del pacchetto installabile.

Knossos Algorithm aiuta a esplorare le tavolette in Lineare A della Creta
dell'eta' del Bronzo e a mettere alla prova ipotesi su dati reali:
verifica i totali, confronta segni, parole, merci ed edizioni. Dati certi,
calcoli e ipotesi sono sempre separati ed etichettati (a)/(b)/(c);
nessuna traduzione inventata.

Uso tipico (ricercatore, tre comandi):
    knossos init          # crea il database locale e importa il corpus
    knossos serve         # interfaccia locale su http://127.0.0.1:8000
    knossos gaps HT13     # verifica i totali di una tavoletta
    knossos similar       # espressioni simili, anche danneggiate (candidati)
    knossos hypotheses --tablet HT13  # ipotesi sul contesto dei simboli
    knossos import MIA.txt --id MIA1 --site HT --source "mia lettura"
    knossos analyze MIA1  # analizza una tavoletta, anche del corpus
    knossos analyze MIA1 --3d  # tavoletta interattiva da girare e toccare
    knossos analyze HT13 --3d --no-open  # crea solo la pagina locale
    knossos inspect HT013      # qualsiasi cosa: tavoletta, segno o parola
    knossos inspect ku-ro      # parola; anche *118, AB118, un glifo, VIN
    knossos dossier HT13       # tutto su una tavoletta, una sola chiamata
    knossos similar --mode conservativo   # profilo: pochi candidati solidi

Il corpus NON e' incluso nel pacchetto: `init` lo reperisce da
lineara.xyz (Robert Hogan; trascrizioni GORILA di Godart e Olivier via
G. Douros) oppure da un file locale indicato con --file, e ne dichiara
provenienza, hash SHA-256 e data di importazione.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Optional

__version__ = "0.1.0"

EXPECTED = {"tavolette": 1712, "unita": 7984, "token": 11025, "siti": 62}
PROVENANCE_LINE = ("Provenienza: lineara.xyz / LinearAInscriptions.js "
                   "(Robert Hogan; trascrizioni GORILA di Godart e Olivier via G. Douros). "
                   "Testo ricostruito dal campo 'words', non collazionato sul GORILA cartaceo.")


def default_data_dir() -> Path:
    """Cartella dati dell'utente, senza dipendenze nuove.

    KNOSSOS_DATA_DIR ha precedenza; poi XDG_DATA_HOME (Linux),
    APPDATA (Windows), ~/Library/Application Support (macOS),
    ~/.local/share (fallback)."""
    env = os.environ.get("KNOSSOS_DATA_DIR")
    if env:
        return Path(env).expanduser()
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "knossos-algorithm"


def _data_dir(args) -> Path:
    return Path(args.data_dir).expanduser() if getattr(args, "data_dir", None) else default_data_dir()


def _db_path(args) -> Path:
    return _data_dir(args) / "corpus.db"


def _corpus_counts(db) -> dict:
    """Conteggi del solo corpus importato (provenienza corpus_lineara_xyz)."""
    from database import PROV_CORPUS
    q = lambda sql: db.con.execute(sql, (PROV_CORPUS,)).fetchone()[0]
    return {
        "tavolette": q("SELECT COUNT(*) FROM tablets WHERE provenance=?"),
        "unita": q("SELECT COUNT(*) FROM units u JOIN tablets t ON t.id=u.tablet_id "
                   "WHERE t.provenance=?"),
        "token": q("SELECT COUNT(*) FROM tokens k JOIN tablets t ON t.id=k.tablet_id "
                   "WHERE t.provenance=?"),
        "siti": q("SELECT COUNT(DISTINCT site) FROM tablets WHERE provenance=?"),
    }


def _print_counts(counts: dict) -> None:
    print(f"Corpus importato: {counts['tavolette']} tavolette, {counts['unita']} unita', "
          f"{counts['token']} token, {counts['siti']} siti.")
    if counts != EXPECTED:
        diff = {k: (counts[k], EXPECTED[k]) for k in EXPECTED if counts[k] != EXPECTED[k]}
        print("Nota: i conteggi differiscono da quelli attesi dello snapshot verificato "
              f"2026-12-09 {EXPECTED}; differenze (ottenuto, atteso): {diff}. "
              "La sorgente puo' essere cambiata: i numeri sopra sono quelli reali importati.")


def _open_db(args, *, require: bool = True):
    from database import Database
    path = _db_path(args)
    if require and not path.is_file():
        print(f"Database non trovato in {path}.\n"
              "Esegui prima:  knossos init", file=sys.stderr)
        raise SystemExit(2)
    return Database(str(path), bootstrap=False)


# --------------------------------------------------------------------- init
def cmd_init(args) -> int:
    from corpus_parser import DATA_SOURCES, http_get_bytes, parse_lineara_js
    from database import Database
    from scraper import import_records

    data_dir = _data_dir(args)
    data_dir.mkdir(parents=True, exist_ok=True)
    db_file = data_dir / "corpus.db"

    if db_file.is_file() and not args.force:
        db = Database(str(db_file), bootstrap=False)
        try:
            counts = _corpus_counts(db)
        finally:
            db.con.close()
        if counts["tavolette"] > 0:
            print(f"Database gia' presente in {db_file} (usa --force per reimportare).")
            _print_counts(counts)
            print(PROVENANCE_LINE)
            return 0

    if args.file:
        src = Path(args.file).expanduser()
        if not src.is_file():
            print(f"File non trovato: {src}", file=sys.stderr)
            return 2
        try:
            raw = src.read_bytes()
            body = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            print(f"File non leggibile come testo UTF-8: {src} ({e}). "
                  "Database esistente non modificato.", file=sys.stderr)
            return 2
        origin = f"file locale {src}"
    else:
        body, origin, errors = None, None, []
        for source in DATA_SOURCES[:2]:  # solo le due sorgenti verificate
            try:
                print(f"Scarico il corpus da {source['url']} ...")
                candidate_raw = http_get_bytes(source["url"], timeout=60)
                candidate = candidate_raw.decode("utf-8")
                if '"words"' in candidate or "parsedInscription" in candidate:
                    raw, body, origin = candidate_raw, candidate, source["url"]
                    break
                errors.append(f"{source['url']}: contenuto inatteso")
            except Exception as e:  # rete assente/timeout/HTTP: dichiarato, mai silenzioso
                errors.append(f"{source['url']}: {type(e).__name__}: {e}")
        if body is None:
            print("Download non riuscito:\n  " + "\n  ".join(errors) +
                  "\nScarica LinearAInscriptions.js a mano e riprova con:\n"
                  "  knossos init --file LinearAInscriptions.js", file=sys.stderr)
            return 1

    digest = hashlib.sha256(raw).hexdigest()
    # Parse e costruzione in DB temporaneo PRIMA di toccare quello esistente:
    # una sorgente invalida o un import fallito non distruggono il corpus locale.
    try:
        records, warnings = parse_lineara_js(body)
    except Exception as e:
        print(f"Sorgente non valida ({type(e).__name__}: {e}). "
              "Database esistente non modificato.", file=sys.stderr)
        return 1
    if not records:
        print("Sorgente senza record importabili. Database esistente non modificato.",
              file=sys.stderr)
        return 1
    tmp_db = data_dir / ".corpus.db.tmp"
    try:
        if tmp_db.exists():
            tmp_db.unlink()
        db = Database(str(tmp_db), bootstrap=False)
        try:
            db.init_schema()
            result = import_records(db, records)
            counts = _corpus_counts(db)
        finally:
            db.con.close()
        if counts["tavolette"] <= 0:
            print("Import senza tavolette valide. Database esistente non modificato.",
                  file=sys.stderr)
            return 1
        # Copia sorgente per riproducibilita', poi sostituzione atomica del DB.
        (data_dir / "LinearAInscriptions.js").write_bytes(raw)
        os.replace(tmp_db, db_file)
    except Exception as e:
        print(f"Import non riuscito ({type(e).__name__}: {e}). "
              "Database esistente non modificato.", file=sys.stderr)
        return 1
    finally:
        try:
            if tmp_db.exists():
                tmp_db.unlink()
        except OSError:
            pass

    print(f"Origine: {origin}")
    print(f"SHA-256 della sorgente: {digest}")
    print(f"Data di importazione: {date.today().isoformat()}")
    print(f"Record nel file: {len(records)}; importati: {result['importate']}; "
          f"scartati: {result['scartate']} (testo vuoto o record difettoso, dettaglio nel database).")
    if warnings:
        print(f"Avvisi del parser: {len(warnings)} (primi 3: {warnings[:3]})")
    _print_counts(counts)
    print(PROVENANCE_LINE)
    print(f"Database locale: {db_file}")
    print("Prossimi passi:  knossos gaps HT13   oppure   knossos serve")
    return 0 if counts["tavolette"] > 0 else 1


# -------------------------------------------------------------------- serve
def cmd_serve(args) -> int:
    if not isinstance(args.port, int) or not 1 <= args.port <= 65535:
        print("Porta non valida: usa un numero tra 1 e 65535, per esempio --port 8000.",
              file=sys.stderr)
        return 2
    if not str(args.host).strip() or any(c.isspace() for c in str(args.host)):
        print("Host non valido: usa per esempio --host 127.0.0.1.", file=sys.stderr)
        return 2
    db_file = _db_path(args)
    if not db_file.is_file():
        print(f"Database non trovato in {db_file}.\nEsegui prima:  knossos init",
              file=sys.stderr)
        return 2
    # main.py crea l'app all'import usando LINEARA_DB: impostarlo prima.
    os.environ["LINEARA_DB"] = str(db_file)
    import uvicorn
    import main as main_mod
    print(f"Knossos Algorithm in locale: http://{args.host}:{args.port}/")
    print(f"Documentazione API:          http://{args.host}:{args.port}/docs")
    print("Solo sul tuo computer, nessun dato inviato fuori. Ctrl+C per fermare.")
    uvicorn.run(main_mod.app, host=args.host, port=args.port)
    return 0


# --------------------------------------------------------------------- gaps
def cmd_gaps(args) -> int:
    from advanced_algorithms import solve_tablet_gaps
    db = _open_db(args)
    try:
        result = solve_tablet_gaps(db, tablet_id=args.tablet, include_synthetic=False)
    except KeyError:
        print(f"Tavoletta '{args.tablet}' non trovata nel corpus locale. "
              "Controlla il codice, per esempio HT13.", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0
    print(f"{args.tablet.upper()} — verifica dei totali (calcolo esatto, frazioni come frazioni)")
    for warning in result.avvisi:
        print(f"Avvertenza: {warning}")
    if not result.risultati:
        print("Nessun totale ku-ro / po-to-ku-ro in questa tavoletta: niente da verificare.")
    for r in result.risultati:
        print(f"- {r['operatore']} (riga {r['riga']}): totale dichiarato "
              f"{r.get('totale_dichiarato_T')}, somma delle voci {r.get('somma_addendi')}, "
              f"differenza {r.get('delta')} — stato: {r.get('stato')}.")
        if r.get("addendi"):
            print(f"  Voci sommate: {', '.join(r['addendi'])}")
        if r.get("affidabilita"):
            print(f"  Affidabilita': {r['affidabilita']}")
        if r.get("interpretazione_modello"):
            print(f"  Nota: {r['interpretazione_modello']}")
    print(PROVENANCE_LINE)
    print("Dati completi: ripeti con --json")
    return 0


# ------------------------------------------------------------------ similar
def cmd_similar(args) -> int:
    """Strumento 21: espressioni simili, anche danneggiate.

    Elenco di candidati da verificare a mano, mai scoperte automatiche."""
    from advanced_algorithms import similar_expressions
    from smart_query import preset_params
    try:
        preset = preset_params(getattr(args, "mode", None),
                               similar_threshold=args.threshold)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    db = _open_db(args)
    try:
        result = similar_expressions(
            db, threshold=preset["parametri"]["similar_threshold"],
            top=args.top)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0
    print("Espressioni simili, anche danneggiate — candidati da verificare")
    print(preset["dichiarazione"])
    for warning in result.avvisi:
        print(f"Avvertenza: {warning}")
    meta = result.evidenza["metrica_esatta"]
    print(f"Parole esaminate: {meta['parole_esaminate']}; espressioni modello: "
          f"{meta['espressioni_modello']}; candidati trovati: {meta['candidati_trovati']} "
          f"(somiglianza minima {meta['soglia_somiglianza']}).")
    controllo = result.evidenza.get("controllo_casuale") or {}
    if controllo.get("spiegazione_semplice"):
        print(controllo["spiegazione_semplice"])
    for r in result.risultati:
        stato = "completa" if r["candidato_completo"] else "incompleta o danneggiata"
        print(f"- {r['espressione_modello']}  ~  {r['candidato']} "
              f"({r['tavoletta_candidato']}, {r['sito_candidato']}, {stato}; "
              f"somiglianza {r['somiglianza']}, {r.get('forza_candidato', '')})")
        if r.get("lettura_semplice"):
            print(f"  {r['lettura_semplice']}")
        if r.get("contesto_vicino"):
            print(f"  Vicino sulla tavoletta: {r['contesto_vicino']}")
        print("  confronto: " + " ".join(
            f"{c['modello']}={c['candidato']}" if c["esito"] == "uguale"
            else f"{c['modello']}~{c['candidato']} ({c['esito']})"
            for c in r["confronto_segno_per_segno"]))
    print(PROVENANCE_LINE)
    print("Dati completi: ripeti con --json")
    return 0


# --------------------------------------------------------------- hypotheses
def cmd_hypotheses(args) -> int:
    """Strumento 22: ipotesi sul contesto dei simboli.

    Solo ipotesi forti livello (b): dove un segno compare e con cosa,
    mai che cosa significa. Nessuna traduzione inventata."""
    from context_hypotheses import query_context_hypotheses
    from smart_query import preset_params
    try:
        preset = preset_params(getattr(args, "mode", None),
                               hypotheses_limit=args.limit)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    db = _open_db(args)
    try:
        result = query_context_hypotheses(
            db, tablet_id=args.tablet, sign=args.sign, word=args.word,
            category=args.category, lang=args.lang,
            limit=preset["parametri"]["hypotheses_limit"])
    except KeyError as e:
        print(str(e).strip("'"), file=sys.stderr)
        return 1
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    meta = result["meta"]
    if args.lang == "en":
        print("22. Context hypotheses for symbols — compatible, not proven")
    else:
        print("22. Ipotesi sul contesto dei simboli — compatibili, non provate")
    for warning in result["avvisi"]:
        print(f"Avvertenza: {warning}" if args.lang == "it"
              else f"Warning: {warning}")
    print(preset["dichiarazione"])
    print("Nota: il profilo cambia solo quante ipotesi forti mostrare; "
          "il cancello statistico dichiarato non cambia.")
    print(f"Confronti provati: {meta['confronti_eleggibili']}; "
          f"ipotesi forti: {meta['ipotesi_forti_dopo_deduplica']}; "
          f"corrispondenti ai filtri: {result['totale_corrispondenti']}; "
          f"mostrate: {result['mostrate']}.")
    stability = meta["stabilita"]
    if args.lang == "en":
        print(f"Stability labels: {stability['alta']} high stability, "
              f"{stability['cautela']} caution, "
              f"{stability['supporto_concentrato']} concentrated support. "
              "Descriptive internal stability, not independent proof.")
    else:
        print(f"Etichette di stabilità: {stability['alta']} stabilità alta, "
              f"{stability['cautela']} cautela, "
              f"{stability['supporto_concentrato']} supporto concentrato. "
              "Stabilità interna descrittiva, non prova indipendente.")
    if not result["ipotesi"]:
        print("Nessuna ipotesi forte corrisponde ai filtri. "
              "Le ipotesi deboli non vengono mostrate come funzionalita'.")
    for hyp in result["ipotesi"]:
        print(f"- {hyp['frase']}")
    print(PROVENANCE_LINE)
    print("Dati completi: ripeti con --json")
    return 0


# ------------------------------------------------------- import / analyze
MAX_TABLET_FILE_BYTES = 256 * 1024
MAX_TABLET_LINES = 500
MAX_TABLET_CHARS = 100_000


def _clean_note(value: Optional[str], *, limit: int = 500) -> str:
    """Nota utente in una riga, senza caratteri di controllo."""
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", value or "")
    return re.sub(r"\s+", " ", text).strip()[:limit]


def _tablet_id_from_file(path: Path) -> str:
    stem = re.sub(r"[^A-Za-z0-9+_-]+", "-", path.stem).strip("-_")
    return stem.upper()


def cmd_import(args) -> int:
    """Importa una singola tavoletta da file di testo.

    Formati gia' supportati dal programma:
    - traslitterazione, per esempio: da-ta-ru VIN 5 / ku-ro VIN 10
    - glifi Unicode Lineare A, una riga della tavoletta per riga di testo.
    La tavoletta resta separata dal corpus: provenienza utente, non verificata.
    """
    from database import PROV_CORPUS, PROV_PASTED, normalize_key, site_of
    from scraper import normalize_pasted

    src = Path(args.file).expanduser()
    if not src.is_file():
        print(f"File non trovato: {src}\n"
              "Esempio:  knossos import MIA_TAVOLETTA.txt --id MIA1 --site HT",
              file=sys.stderr)
        return 2
    if src.suffix.lower() not in (".txt", ".text"):
        print("Serve un file di testo .txt con la trascrizione, per esempio:\n"
              "  da-ta-ru VIN 5\n  ke-ra-mi VIN [...]\n  ku-ro VIN 10",
              file=sys.stderr)
        return 2
    size = src.stat().st_size
    if size == 0 or size > MAX_TABLET_FILE_BYTES:
        print(f"File non importato: dimensione {size} byte. "
              f"Limite per una tavoletta: {MAX_TABLET_FILE_BYTES} byte, file non vuoto.",
              file=sys.stderr)
        return 2
    raw = src.read_bytes()
    if b"\x00" in raw:
        print("File non importato: contiene caratteri nulli, non sembra testo semplice.",
              file=sys.stderr)
        return 2
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        print("File non importato: salvalo come testo UTF-8 e riprova.", file=sys.stderr)
        return 2
    text = text.strip()
    if not text or len(text) > MAX_TABLET_CHARS or len(text.splitlines()) > MAX_TABLET_LINES:
        print(f"File non importato: testo vuoto o troppo lungo "
              f"(massimo {MAX_TABLET_CHARS} caratteri e {MAX_TABLET_LINES} righe).",
              file=sys.stderr)
        return 2

    tablet_id = normalize_key(args.id or _tablet_id_from_file(src))
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9+_-]{0,63}", tablet_id):
        print("Codice tavoletta non valido. Usa lettere, numeri, +, - o _, "
              "per esempio --id MIA1.", file=sys.stderr)
        return 2
    site = (args.site or "").strip().upper()
    if site and not re.fullmatch(r"[A-Z]{2,5}", site):
        print("Sito non valido. Usa il codice breve in maiuscolo, per esempio --site HT.",
              file=sys.stderr)
        return 2
    if not site:
        # Deriva il sito solo dai codici abituali con numero, per esempio HT13.
        site = site_of(tablet_id) if re.match(r"^[A-Z]{2,}(?:Z[a-g]|W[a-e])?\d", tablet_id) else "SCONOSCIUTO"

    db = _open_db(args)
    existing = db.get_tablet(tablet_id)
    if existing and not args.force:
        db.con.close()
        print(f"Non importata: nel database locale esiste gia' {tablet_id} "
              f"(provenienza: {existing.get('provenance')}).\n"
              "Per non mescolare i dati, scegli un altro codice con --id, "
              "oppure usa --force solo se vuoi davvero sostituire la copia locale.",
              file=sys.stderr)
        return 1
    if existing and args.force:
        kind = "del corpus" if existing.get("provenance") == PROV_CORPUS else "gia' presente"
        print(f"Avvertenza: --force sostituisce nella copia locale la tavoletta {kind} "
              f"{tablet_id}. Il corpus originale fuori dal tuo computer non cambia; "
              "per ripristinarlo: knossos init --force")

    canon, mode, notes = normalize_pasted(text)
    if not re.search(r"(^|\s)\.\d+", text):
        notes = [n for n in notes if "Numeri di riga" not in n]
    try:
        preview = db.tk.parse(canon, mode)
    except ValueError as e:
        db.con.close()
        print(f"File non importato: {e}", file=sys.stderr)
        return 2
    if not preview.units:
        db.con.close()
        print("File non importato: non ho riconosciuto nessuna unita' della tavoletta. "
              "Controlla traslitterazione o glifi, una riga per riga della tavoletta.",
              file=sys.stderr)
        return 2

    digest = hashlib.sha256(raw).hexdigest()
    today = date.today().isoformat()
    source_note = _clean_note(args.source)
    source = (f"file fornito dall'utente: {src.name}; "
              f"nota provenienza: {source_note or 'non dichiarata'}")
    verification = ("Fornita dall'utente, non verificata contro GORILA, SigLA o lineara.xyz. "
                    f"Importata il {today}; formato rilevato: {mode}; SHA-256 del file: {digest}.")
    metadata = {
        "origine": "file_utente",
        "file": src.name,
        "sha256": digest,
        "data_importazione": today,
        "nota_provenienza_utente": source_note or None,
        "formato_rilevato": mode,
        "note_lettura": notes,
        "avvisi_tokenizer": preview.warnings,
        "sostituita_copia_locale": bool(existing and args.force),
        "provenienza_precedente": existing.get("provenance") if existing else None,
    }
    saved = db.add_tablet(
        tablet_id, canon, mode=mode, provenance=PROV_PASTED, source=source,
        verification=verification, notes=json.dumps(metadata, ensure_ascii=False),
        site=site, replace=True)
    db.con.close()

    print(f"Importata {tablet_id} (sito {site}) nel database locale.")
    print("Avvertenza: fornita dall'utente, non verificata. Resta separata dal corpus "
          "GORILA / lineara.xyz e non lo modifica fuori dal tuo computer.")
    print(f"Formato rilevato: {'glifi Unicode' if mode == 'glyph' else 'traslitterazione'}; "
          f"{saved['units']} unita', {saved['tokens']} segni/token.")
    for note in notes:
        print(f"Nota di lettura: {note}")
    for warning in preview.warnings:
        print(f"Avvertenza: {warning}")
    print(f"Provenienza dichiarata: {source_note or 'non dichiarata'}")
    print(f"Data di importazione: {today}; SHA-256 del file: {digest}")
    print(f"Ora analizzala con:  knossos analyze {tablet_id}")
    print(f"Per esportarla:      knossos export {tablet_id}")
    return 0


def _analysis_data(db, tablet_id: str) -> Optional[dict]:
    from advanced_algorithms import similar_expressions, solve_tablet_gaps
    from database import PROV_CORPUS, PROV_PASTED, PROV_SYNTHETIC, normalize_key

    key = normalize_key(tablet_id)
    tablet = db.get_tablet(key)
    if not tablet:
        return None
    units = db.units(key)
    tokens = db.tokens(key)
    counts = {}
    for unit in units:
        counts[unit["utype"]] = counts.get(unit["utype"], 0) + 1

    warnings = []
    provenance = tablet.get("provenance")
    if provenance == PROV_PASTED:
        warnings.append("Tavoletta fornita dall'utente, non verificata contro GORILA, "
                        "SigLA o lineara.xyz. I calcoli valgono per questa trascrizione.")
    elif provenance == PROV_SYNTHETIC:
        warnings.append("Tavoletta di prova inventata: serve per testare il programma, "
                        "non e' un reperto.")
    elif provenance != PROV_CORPUS:
        warnings.append(f"Provenienza diversa dal corpus principale: {provenance}. "
                        "Controlla fonte e verifica qui sotto.")
    if counts.get("lacuna"):
        warnings.append(f"Parti mancanti o danneggiate: {counts['lacuna']} unita' lacuna. "
                        "Le somme possono essere incomplete.")
    if counts.get("unknown"):
        warnings.append(f"Segni o parti non riconosciuti: {counts['unknown']} unita'. "
                        "Sono mostrati, non inventati.")

    gaps = solve_tablet_gaps(db, tablet_id=key, include_synthetic=True)
    warnings.extend(gaps.avvisi)

    from context_hypotheses import hypotheses_for_tablet
    from rich_output import check_questions, context_sentences, corpus_context, line_story
    from smart_query import linked_faces
    faces = linked_faces(db, key)
    if faces["facce_collegate"]:
        warnings.append(faces["avviso"])
    context = corpus_context(db, key, units, tokens)
    context_hypotheses = hypotheses_for_tablet(db, units, lang="it")
    story = line_story(units)
    similar = similar_expressions(db, top=500, include_synthetic=False)
    similar_here = [r for r in similar.risultati if r.get("tavoletta_candidato") == key]
    if similar_here:
        warnings.append("Le espressioni simili sono candidati da verificare a mano, "
                        "non scoperte automatiche.")

    return {
        "tavoletta": {
            "id": tablet.get("id"),
            "display_id": tablet.get("display_id"),
            "site": tablet.get("site"),
            "provenance": provenance,
            "source": tablet.get("source"),
            "verification": tablet.get("verification"),
            "notes": tablet.get("notes"),
            "mode": tablet.get("mode"),
            "imported_at": tablet.get("imported_at"),
            "raw_text": tablet.get("raw_text"),
        },
        "avvertenze": warnings,
        "dati_certi": {
            "unita": units,
            "token": tokens,
            "conteggi_per_tipo": counts,
            "righe": sorted({u["line"] for u in units if u.get("line") is not None}),
            "unita_totali": len(units),
            "token_totali": len(tokens),
        },
        "calcoli": {
            "totali_ku_ro": gaps.to_dict(),
            "espressioni_simili_candidati_su_questa_tavoletta": similar_here,
            "nota_espressioni_simili": (
                "Confronto con le espressioni ripetute del corpus locale. "
                "Se hai appena importato la tavoletta, il controllo casuale "
                "dichiarato per il solo corpus originale puo' non applicarsi."),
        },
        "racconto_righe": story,
        "confronti_corpus": context,
        "confronti_corpus_frasi": context_sentences(context),
        "domande_controllo": check_questions(
            units, gaps.to_dict(), similar_here, context),
        "ipotesi_contesto": context_hypotheses,
        "facce": faces,
        "ipotesi": {
            "disponibile": bool(context_hypotheses.get("ipotesi")),
            "nota": ("Nessuna lettura o traduzione nuova viene proposta. "
                     "Le espressioni simili e le ipotesi di contesto sono "
                     "solo candidati livello (b): compatibili, ma non provati. "
                     "Le ipotesi di contesto dicono dove un segno compare, "
                     "non che cosa significa."),
            "livello_candidati_simili": "(b) compatibile ma non provato",
        },
        "export": {
            "epidoc": f"knossos export {key}",
            "json": f"knossos export {key} --format json",
            "csv": f"knossos export {key} --format csv",
        },
    }


def cmd_analyze(args) -> int:
    if getattr(args, "three_d", False) and args.json:
        print("Scegli una sola uscita: --3d per la tavoletta interattiva, "
              "oppure --json per i dati completi.", file=sys.stderr)
        return 2
    db = _open_db(args)
    data = _analysis_data(db, args.tablet)
    if data is None:
        db.con.close()
        print(f"Tavoletta '{args.tablet}' non trovata nel database locale.\n"
              "Controlla il codice, per esempio HT13, oppure importala con:\n"
              "  knossos import MIA_TAVOLETTA.txt --id MIA1 --site HT",
              file=sys.stderr)
        return 1
    if getattr(args, "three_d", False):
        from tablet_3d import build_tablet_3d_data, render_tablet_3d_html
        view = build_tablet_3d_data(db, args.tablet, analysis=data,
                                    lang=getattr(args, "lang", "it"))
        db.con.close()
        if view is None:  # difesa: _analysis_data l'ha appena trovata
            print(f"Tavoletta '{args.tablet}' non trovata nel database locale.",
                  file=sys.stderr)
            return 1
        page = render_tablet_3d_html(view, standalone=True)
        tablet_id = view["current_id"]
        if getattr(args, "output", None):
            output = Path(args.output).expanduser()
            if output.is_dir() or str(args.output).endswith(("/", os.sep)):
                output = output / f"{tablet_id}-3d.html"
        else:
            output = _data_dir(args) / "tablets" / f"{tablet_id}-3d.html"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(page, encoding="utf-8")
        print(f"Tavoletta interattiva creata: {output}")
        print("Aprila nel browser: puoi girarla, ingrandirla e toccare i segni. "
              "Le ricostruzioni restano ipotesi separate, non incise sulla tavoletta.")
        for warning in data["avvertenze"]:
            print(f"Avvertenza: {warning}")
        if not getattr(args, "no_open", False):
            import webbrowser
            opened = webbrowser.open(output.resolve().as_uri())
            if not opened:
                print("Non sono riuscito ad aprire il browser in automatico: "
                      "apri tu il file qui sopra.")
        return 0
    db.con.close()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    tablet = data["tavoletta"]
    certain = data["dati_certi"]
    print(f"{tablet['display_id'] or tablet['id']} — analisi in parole semplici")
    for warning in data["avvertenze"]:
        print(f"Avvertenza: {warning}")
    print(f"Provenienza: {tablet.get('provenance')}; fonte: {tablet.get('source') or 'non dichiarata'}")
    if tablet.get("verification"):
        print(f"Verifica: {tablet['verification']}")
    print("\nDati certi, cioe' cio' che e' scritto nella trascrizione:")
    print(f"- {certain['unita_totali']} unita', {certain['token_totali']} segni/token, "
          f"righe {', '.join(str(x) for x in certain['righe']) or 'non note'}.")
    labels = {"parola": "parole", "logogramma": "segni di merce", "quantita": "quantita'",
              "lacuna": "parti mancanti", "divisore": "divisori",
              "segno_isolato": "segni isolati", "unknown": "non riconosciuti"}
    print("- " + ", ".join(f"{labels.get(k, k)}: {v}"
                            for k, v in sorted(certain["conteggi_per_tipo"].items())) + ".")
    for unit in certain["unita"]:
        print(f"  riga {unit['line']}: {unit['glyphs']}  {unit['translit']} "
              f"[{labels.get(unit['utype'], unit['utype'])}]")

    print("\nCalcoli, cioe' conti verificabili sui dati sopra:")
    gaps = data["calcoli"]["totali_ku_ro"]["risultati"]
    if not gaps:
        print("- Nessun totale ku-ro / po-to-ku-ro: niente da verificare nei conti.")
    for result in gaps:
        print(f"- {result['operatore']} riga {result['riga']}: totale dichiarato "
              f"{result.get('totale_dichiarato_T')}, somma voci {result.get('somma_addendi')}, "
              f"differenza {result.get('delta')}, stato {result.get('stato')}.")
        if result.get("addendi"):
            print(f"  Voci sommate: {', '.join(result['addendi'])}")
    similar = data["calcoli"]["espressioni_simili_candidati_su_questa_tavoletta"]
    if similar:
        print(f"- Espressioni simili da verificare su questa tavoletta: {len(similar)}.")
        for result in similar:
            print(f"  {result['espressione_modello']} ~ {result['candidato']} "
                  f"(somiglianza {result['somiglianza']}, {result.get('forza_candidato', '')}). "
                  f"{result.get('lettura_semplice', '')}")
    else:
        print("- Nessuna espressione simile candidata su questa tavoletta alla soglia abituale.")

    faces = data.get("facce") or {}
    if faces.get("facce_collegate"):
        print("\nFacce collegate automaticamente: "
              + ", ".join(f["display_id"] for f in faces["facce_collegate"])
              + ". Il conto con le facce e' nei dati completi (--json) "
                "e nel dossier: knossos dossier " + str(tablet['id']))
    print("\nRacconto riga per riga, come voci di un registro:")
    for row in data.get("racconto_righe") or []:
        print(f"- Riga {row['riga']}: {row['racconto']}.")
    print("\nConfronti con tutto il corpus, con la base dei numeri:")
    for sentence in data.get("confronti_corpus_frasi") or []:
        print(f"- {sentence}")
    print("\nDomande utili di controllo:")
    for question in data.get("domande_controllo") or []:
        print(f"- {question}")
    print("\nIpotesi sul contesto dei simboli, livello (b) non provate:")
    context_hyps = (data.get("ipotesi_contesto") or {}).get("ipotesi") or []
    if context_hyps:
        for hyp in context_hyps:
            print(f"- {hyp['frase']}")
    else:
        print("- Nessuna ipotesi di contesto supera il cancello severo "
              "per questa tavoletta.")
    print("\nIpotesi:")
    print("- " + data["ipotesi"]["nota"])
    print("\nPer esportarla:")
    print(f"  {data['export']['epidoc']}")
    print(f"Per toccarla e girarla:  knossos analyze {tablet['id']} --3d")
    print("Dati completi: ripeti con --json")
    return 0



# ------------------------------------------------------- inspect / dossier
def _print_dossier(data: dict) -> None:
    tablet = data["tavoletta"]
    print(f"Dossier {data['dossier']} — tutto in una chiamata, in parole semplici")
    for warning in data["avvertenze"]:
        print(f"Avvertenza: {warning}")
    print(data["profilo"]["dichiarazione"])
    print(f"Provenienza: {tablet.get('provenance')}; "
          f"fonte: {tablet.get('source') or 'non dichiarata'}")
    if tablet.get("verification"):
        print(f"Verifica: {tablet['verification']}")
    print("\nTrascrizione, riga per riga:")
    for row in data["trascrizione"]["racconto_righe"]:
        print(f"- Riga {row['riga']}: {row['racconto']}.")
    counts = data["trascrizione"]["conteggi_per_tipo"]
    print("Conteggi: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
          + f". Parti mancanti: {data['lacune']['unita_lacuna']} "
            f"su {data['lacune']['unita_totali']} unita'.")
    print("\nConto dei totali ku-ro:")
    gaps = data["conto_totali"]["risultati"]
    if not gaps:
        print("- Nessun totale ku-ro / po-to-ku-ro: niente da verificare.")
    for r in gaps:
        print(f"- {r['operatore']} riga {r['riga']}: totale dichiarato "
              f"{r.get('totale_dichiarato_T')}, somma voci "
              f"{r.get('somma_addendi')}, differenza {r.get('delta')}, "
              f"stato {r.get('stato')}.")
        if r.get("addendi"):
            print(f"  Voci sommate: {', '.join(r['addendi'])}")
    faces = data["facce"]
    if faces["facce_collegate"]:
        print("\nFacce collegate automaticamente: "
              + ", ".join(f["display_id"] for f in faces["facce_collegate"]) + ".")
        conto = (faces.get("conto_con_facce") or {}).get("risultati") or []
        for entry in conto:
            for r in entry.get("soluzione") or []:
                print(f"- Conto con le facce, {r['operatore']} riga {r['riga']}: "
                      f"totale dichiarato {r.get('totale_dichiarato_T')}, "
                      f"somma {r.get('somma_addendi')}, differenza "
                      f"{r.get('delta')}, stato {r.get('stato')}.")
                if r.get("addendi"):
                    print(f"  Voci: {', '.join(r['addendi'])}")
    else:
        print("\nFacce: nessuna faccia compagna nei dati, nessuna inventata.")
    print("\nDivergenze tra edizioni (solo esiti, mai testi di terzi):")
    for e in data["divergenze_edizioni"]["esiti"]:
        print(f"- {e.get('etichetta') or e.get('fonte')}: {e.get('esito')}"
              + (f" — {e['dettaglio']}" if e.get("dettaglio") else ""))
    print("  " + data["divergenze_edizioni"]["nota"])
    print("\nConfronti con tutto il corpus, con la base dei numeri:")
    for sentence in data["confronti_corpus_frasi"]:
        print(f"- {sentence}")
    print("\nIpotesi sul contesto dei simboli, livello (b) non provate:")
    hyps = data["ipotesi_contesto"].get("ipotesi") or []
    if hyps:
        for h in hyps:
            print(f"- {h['frase']}")
    else:
        print("- Nessuna ipotesi supera il cancello severo per questa tavoletta.")
    similar = data["espressioni_simili"]["candidati_su_questa_tavoletta"]
    print(f"\nEspressioni simili candidate (soglia "
          f"{data['espressioni_simili']['soglia_usata']}): {len(similar)}.")
    for r in similar:
        print(f"- {r['espressione_modello']} ~ {r['candidato']} "
              f"(somiglianza {r['somiglianza']}, {r.get('forza_candidato', '')}). "
              f"{r.get('lettura_semplice', '')}")
    print("\nFonti: " + data["fonti"]["nota"]
          + f" Totale fonti nel programma: {data['fonti']['totale']}.")
    print("\nDomande utili di controllo:")
    for q in data["domande_controllo"]:
        print(f"- {q}")
    print("\n" + data["ipotesi_nota"])
    print(PROVENANCE_LINE)
    print("Dati completi: ripeti con --json")


def cmd_dossier(args) -> int:
    """Dossier completo per tavoletta: una sola chiamata."""
    from smart_query import tablet_dossier
    db = _open_db(args)
    try:
        data = tablet_dossier(db, args.tablet, mode=args.mode, lang=args.lang)
    except KeyError as e:
        print(str(e).strip("'"), file=sys.stderr)
        return 1
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    finally:
        db.con.close()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    _print_dossier(data)
    return 0


def cmd_inspect(args) -> int:
    """Smart Query: tavoletta, segno o parola da un unico ingresso."""
    from smart_query import inspect_query
    db = _open_db(args)
    query = " ".join(args.query)
    try:
        data = inspect_query(db, query, mode=args.mode, tipo=args.tipo,
                             lang=args.lang)
    except KeyError as e:
        print(str(e).strip("'"), file=sys.stderr)
        return 1
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    finally:
        db.con.close()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    print(f"Hai chiesto: {query}")
    print(data["profilo"]["dichiarazione"])
    for warning in data["avvertenze"]:
        print(f"Avvertenza: {warning}")
    resolved = data["risoluzione"]
    if data["risultato"] is None:
        print("Opzioni possibili, nessuna scelta in silenzio:")
        for c in resolved["candidati"]:
            print(f"- {c['tipo']}: {c['etichetta']} ({c['motivo']}). "
                  f"Per questa: {c['comando']} --tipo {c['tipo']}"
                  if c["tipo"] != "tavoletta" else
                  f"- {c['tipo']}: {c['etichetta']} ({c['motivo']}). "
                  f"Per questa: {c['comando']}")
        print("Dati completi: ripeti con --json")
        return 0
    chosen = resolved["scelto"]
    print(f"Riconosciuto come {chosen['tipo']}: {chosen['etichetta']} "
          f"({chosen['motivo']}).")
    result = data["risultato"]
    if chosen["tipo"] == "tavoletta":
        _print_dossier(result)
        return 0
    print(result["frase"])
    if result.get("tipo_segno"):
        print(f"Tipo di segno: {result['tipo_segno']}.")
    print(f"Nel corpus: {result['occorrenze_corpus']} occorrenze in "
          f"{result['tavolette_corpus']} tavolette.")
    if result.get("esempi"):
        print("Esempi (prime occorrenze):")
        for e in result["esempi"][:5]:
            print(f"- {e.get('display_id') or e.get('tablet_id')} "
                  f"riga {e.get('line')}: {e.get('translit')}")
    hyps = (result.get("ipotesi_contesto") or {}).get("ipotesi") or []
    print("\nIpotesi sul contesto, livello (b) non provate:")
    if hyps:
        for h in hyps:
            print(f"- {h['frase']}")
    else:
        print("- Nessuna ipotesi forte per questo elemento.")
    print("\nProssimi passi: " + "   |   ".join(result["prossimi_passi"]))
    print(PROVENANCE_LINE)
    print("Dati completi: ripeti con --json")
    return 0


# ------------------------------------------------------------------ sources
def cmd_sources(args) -> int:
    from advanced_algorithms import academic_sources
    try:
        result = academic_sources(category=args.category, year=args.year)
    except ValueError as e:
        print(f"Fonti non mostrate: {e}. Controlla categoria e anno, "
              "per esempio: knossos sources --year 2024", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0
    print(f"Studi e fonti verificate: {len(result.risultati)} voci"
          + (f" (categoria {args.category})" if args.category else "")
          + (f" (anno {args.year})" if args.year else ""))
    for warning in result.avvisi:
        print(f"Avvertenza: {warning}")
    for r in result.risultati:
        label = r.get("titolo") or r.get("title") or r.get("id") or ""
        print(f"- [{r.get('anno') or 'anno non noto'}] {label}")
    print("Dati completi: ripeti con --json")
    return 0


# ------------------------------------------------------------------- export
def cmd_export(args) -> int:
    from corpus_tools import CorpusTools
    db = _open_db(args)
    if not db.get_tablet(args.tablet):
        print(f"Tavoletta '{args.tablet}' non trovata nel corpus locale. "
              "Controlla il codice, per esempio HT13.", file=sys.stderr)
        db.con.close()
        return 1
    tools = CorpusTools(db)
    try:
        if args.format == "epidoc":
            output = tools.export_epidoc(args.tablet)
        elif args.format == "json":
            output = json.dumps(tools.export_json([args.tablet]),
                                ensure_ascii=False, indent=2)
        else:  # csv-units
            output = tools.export_csv("units", tablet_ids=[args.tablet])
    except KeyError:
        print(f"Tavoletta '{args.tablet}' non trovata nel corpus locale.", file=sys.stderr)
        return 1
    if args.output:
        try:
            Path(args.output).expanduser().write_text(output, encoding="utf-8")
        except OSError as e:
            print(f"Export non scritto in {args.output}: {e.strerror or e}. "
                  "Controlla che la cartella esista e sia scrivibile.",
                  file=sys.stderr)
            db.con.close()
            return 1
        print(f"Scritto {args.output} ({len(output.encode('utf-8'))} byte).")
    else:
        print(output)
    db.con.close()
    return 0


# -------------------------------------------------------------------- check
def cmd_check(args) -> int:
    """Controllo leggero dell'installazione (non sostituisce ./check.sh del repository)."""
    root = Path(__file__).resolve().parent
    ok = True
    for rel in ("signs_db.json", "academic_sources.json", "minoan_imprint.json",
                "static/index.html", "ml/sign_type_nb.json", "tablet_3d.py"):
        present = (root / rel).is_file()
        ok = ok and present
        print(f"[{'OK' if present else 'MANCA'}] file dati {rel}")
    db_file = _db_path(args)
    if db_file.is_file():
        db = _open_db(args)
        counts = _corpus_counts(db)
        _print_counts(counts)
        ok = ok and counts["tavolette"] > 0
    else:
        print(f"[MANCA] database locale {db_file}: esegui knossos init")
        ok = False
    print("Controllo installazione:", "OK" if ok else "problemi da correggere (vedi sopra)")
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="knossos",
        description="Knossos Algorithm — esplora 1.712 tavolette in Lineare A della Creta "
                    "dell'eta' del Bronzo e metti alla prova ipotesi su dati reali. "
                    "Dati certi, calcoli e ipotesi sempre separati ed etichettati.")
    parser.add_argument("--version", action="version", version=f"knossos-algorithm {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="comando")

    def common(p):
        p.add_argument("--data-dir", default=None,
                       help="cartella dati (default: cartella utente, o $KNOSSOS_DATA_DIR)")

    p = sub.add_parser("init", help="crea il database locale e importa il corpus da lineara.xyz")
    p.add_argument("--file", default=None,
                   help="usa un LinearAInscriptions.js locale invece di scaricarlo")
    p.add_argument("--force", action="store_true", help="reimporta anche se il database esiste")
    common(p)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("serve", help="avvia l'interfaccia locale nel browser")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    common(p)
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("gaps", help="verifica i totali ku-ro di una tavoletta, per esempio HT13")
    p.add_argument("tablet", help="codice tavoletta, per esempio HT13")
    p.add_argument("--json", action="store_true", help="dati completi in JSON")
    common(p)
    p.set_defaults(func=cmd_gaps)

    p = sub.add_parser("similar",
                       help="espressioni simili, anche danneggiate: candidati da verificare")
    p.add_argument("--threshold", type=float, default=None,
                   help="somiglianza minima tra 0,5 e 1,0 (default 0,75; "
                        "con --mode: conservativo 0,80, esplorativo 0,70; "
                        "un valore esplicito ha precedenza sul profilo)")
    p.add_argument("--mode", choices=("conservativo", "esplorativo"),
                   default=None,
                   help="profilo di ricerca: conservativo = pochi candidati "
                        "solidi, meno falsi positivi; esplorativo = piu' "
                        "candidati da scartare a mano")
    p.add_argument("--top", type=int, default=50, help="quanti candidati mostrare")
    p.add_argument("--json", action="store_true", help="dati completi in JSON")
    common(p)
    p.set_defaults(func=cmd_similar)

    p = sub.add_parser(
        "hypotheses",
        help="ipotesi sul contesto dei simboli: dove compaiono, non il significato",
        description="Strumento 22: mostra solo le ipotesi forti livello (b) "
                    "che superano il cancello dichiarato prima. Dicono dove "
                    "un segno o una parola compare e con cosa, mai che cosa "
                    "significa. Nessuna traduzione inventata; verifica sul "
                    "GORILA necessaria prima di interpretare.",
        epilog="Esempi: knossos hypotheses --tablet HT13   |   "
               "knossos hypotheses --sign ni   |   "
               "knossos hypotheses --word sa-ra2 --json")
    p.add_argument("--tablet", default=None,
                   help="solo ipotesi su segni e parole di questa tavoletta, per esempio HT13")
    p.add_argument("--sign", default=None,
                   help="segno per lettura, per esempio ni o ku, oppure codice tecnico AB081")
    p.add_argument("--word", default=None,
                   help="parola completa, per esempio sa-ra2")
    p.add_argument("--category", default=None,
                   help="categoria di contesto: next, prev, line_commodity, line_has, "
                        "tablet_has, site, object, cooccur_word, cooccur_sign, "
                        "header, line_start, line_end")
    p.add_argument("--limit", type=int, default=None,
                   help="quante ipotesi mostrare, da 1 a 200 (default 20; "
                        "con --mode: conservativo 8, esplorativo 30)")
    p.add_argument("--mode", choices=("conservativo", "esplorativo"),
                   default=None,
                   help="profilo di ricerca: cambia solo quante ipotesi "
                        "forti mostrare, mai il cancello statistico")
    p.add_argument("--lang", choices=("it", "en"), default="it",
                   help="lingua delle frasi (default: it)")
    p.add_argument("--json", action="store_true", help="dati completi in JSON")
    common(p)
    p.set_defaults(func=cmd_hypotheses)

    p = sub.add_parser(
        "import",
        help="importa una singola tavoletta da file .txt, separata dal corpus",
        description="Importa una singola tavoletta da un file di testo .txt. "
                    "Formati: traslitterazione, per esempio 'da-ta-ru VIN 5' poi "
                    "'ku-ro VIN 10', oppure glifi Unicode Lineare A. Una riga del "
                    "file per riga della tavoletta. La tavoletta resta separata "
                    "dal corpus: fornita dall'utente, non verificata.",
        epilog="Esempio: knossos import MIA_TAVOLETTA.txt --id MIA1 --site HT "
               "--source \"mia lettura del 2026\"")
    p.add_argument("file", help="file .txt con la trascrizione")
    p.add_argument("--id", default=None,
                   help="codice da dare alla tavoletta, per esempio MIA1 "
                        "(default: nome del file)")
    p.add_argument("--site", default=None,
                   help="codice breve del sito, per esempio HT, KN, PH, ZA, KH")
    p.add_argument("--source", default=None,
                   help="nota di provenienza, per esempio \"mia lettura\" "
                        "(se manca, viene scritto: non dichiarata)")
    p.add_argument("--force", action="store_true",
                   help="sostituisci la copia locale se il codice esiste gia' "
                        "(con avvertenza; mai in silenzio)")
    common(p)
    p.set_defaults(func=cmd_import)

    p = sub.add_parser(
        "analyze",
        help="analizza una tavoletta importata o del corpus, in parole semplici",
        description="Analizza una tavoletta gia' nel database locale: dati certi, "
                    "calcoli e ipotesi separati, avvertenze prima. Funziona anche "
                    "con una tavoletta del corpus, per esempio HT13. Con --3d crea "
                    "una pagina locale con la tavoletta da girare, ingrandire e "
                    "toccare; le ricostruzioni restano ipotesi separate.",
        epilog="Esempi: knossos analyze MIA1 --3d   |   "
               "knossos analyze HT13 --3d --no-open   |   "
               "knossos analyze HT13 --json")
    p.add_argument("tablet", help="codice tavoletta, per esempio MIA1 o HT13")
    p.add_argument("--json", action="store_true", help="dati completi in JSON")
    p.add_argument("--3d", dest="three_d", action="store_true",
                   help="crea la tavoletta interattiva da girare e toccare")
    p.add_argument("--output", default=None,
                   help="dove salvare la pagina --3d (file o cartella; "
                        "default: cartella dati/tablets)")
    p.add_argument("--no-open", action="store_true",
                   help="con --3d crea solo la pagina, senza aprire il browser")
    p.add_argument("--lang", choices=("it", "en"), default="it",
                   help="lingua della pagina --3d (default: it)")
    common(p)
    p.set_defaults(func=cmd_analyze)


    p = sub.add_parser(
        "inspect",
        help="qualsiasi cosa: tavoletta, segno o parola da un unico ingresso",
        description="Smart Query: scrivi come ti viene. Tavoletta in "
                    "qualsiasi forma (HT13, HT 13, ht13, HT013, HT 122 b), "
                    "segno (*118, AB118, A346, ku, VIN, un glifo Unicode) "
                    "o parola (ku-ro, anche in glifi). Se e' ambiguo, le "
                    "opzioni sono dichiarate, mai indovinate in silenzio.",
        epilog="Esempi: knossos inspect HT013   |   knossos inspect *118   |   "
               "knossos inspect ku-ro   |   knossos inspect GRA --tipo segno")
    p.add_argument("query", nargs="+",
                   help="tavoletta, segno o parola, come ti viene")
    p.add_argument("--tipo", choices=("tavoletta", "segno", "parola"),
                   default=None, help="scegli tu il tipo se e' ambiguo")
    p.add_argument("--mode", choices=("conservativo", "esplorativo"),
                   default=None,
                   help="profilo di ricerca: conservativo = pochi candidati "
                        "solidi; esplorativo = piu' candidati da scartare a mano")
    p.add_argument("--lang", choices=("it", "en"), default="it")
    p.add_argument("--json", action="store_true", help="dati completi in JSON")
    common(p)
    p.set_defaults(func=cmd_inspect)

    p = sub.add_parser(
        "dossier",
        help="tutto su una tavoletta in una sola chiamata",
        description="Dossier completo: trascrizione, conto ku-ro, facce "
                    "collegate in automatico, lacune, divergenze tra "
                    "edizioni, ipotesi di contesto, espressioni simili, "
                    "fonti e domande di controllo. Dati certi, calcoli "
                    "e ipotesi separati.",
        epilog="Esempi: knossos dossier HT13   |   "
               "knossos dossier HT122B --mode conservativo --json")
    p.add_argument("tablet", help="codice tavoletta, anche HT 13 o HT013")
    p.add_argument("--mode", choices=("conservativo", "esplorativo"),
                   default=None, help="profilo di ricerca")
    p.add_argument("--lang", choices=("it", "en"), default="it")
    p.add_argument("--json", action="store_true", help="dati completi in JSON")
    common(p)
    p.set_defaults(func=cmd_dossier)

    p = sub.add_parser("sources", help="studi e fonti accademiche verificate (55 voci)")
    p.add_argument("--category", default=None, help="filtra per categoria")
    p.add_argument("--year", type=int, default=None, help="filtra per anno")
    p.add_argument("--json", action="store_true", help="dati completi in JSON")
    common(p)
    p.set_defaults(func=cmd_sources)

    p = sub.add_parser("export", help="esporta una tavoletta (EpiDoc XML, JSON o CSV)")
    p.add_argument("tablet", help="codice tavoletta, per esempio HT13")
    p.add_argument("--format", choices=("epidoc", "json", "csv"), default="epidoc")
    p.add_argument("--output", default=None, help="file di destinazione (default: schermo)")
    common(p)
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("check", help="controllo leggero di installazione e database locale")
    common(p)
    p.set_defaults(func=cmd_check)
    return parser


def main(argv: Optional[list] = None) -> int:
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
