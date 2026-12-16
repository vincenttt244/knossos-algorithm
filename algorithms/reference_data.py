"""algorithms.reference_data - Confronto tra fonti, fonti accademiche, contesto storico generale."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Dict
from typing import Optional
from database import Database
from database import normalize_key
from .common import AlgorithmResult, ev


# Fonti del confronto incrociato (cross_corpus_2026-12-10/alignment.json):
# kaphtor (trascrizioni), sigla (SigLA via sigla_db.json decodificato da
# kaphtor, 802 documenti), younger (parole, trascrizione fonetica),
# younger_signs (segni sillabici di Younger). La decodifica live di SigLA
# (827 documenti, sigla_live/) NON e' in alignment.json: e' un addendum
# separato (CROSS_CORPUS_REPORT.md) e non e' esposta da questi endpoint.


CROSS_SOURCE_SOURCES = ("kaphtor", "sigla", "younger", "younger_signs")


CROSS_SOURCE_LABELS = {
    "kaphtor": "kaphtor (trascrizioni)",
    "sigla": "SigLA (via sigla_db.json decodificato da kaphtor, 802 documenti)",
    "younger": "Younger (parole, trascrizione fonetica)",
    "younger_signs": "Younger (segni sillabici)",
}


_ALIGNMENT_CACHE: Dict[str, object] = {}


def _load_alignment(alignment_path: Optional[Path] = None) -> dict:
    """Carica cross_corpus_2026-12-10/alignment.json (con cache su mtime).
    Il file contiene, per fonte, conteggi aggregati e liste di divergenze
    (solo le tavolette NON identiche e NON assenti); NON contiene il testo
    delle fonti ne' il nostro testo, e NON elenca per tavoletta le
    identiche ne' le assenti."""
    path = Path(alignment_path) if alignment_path else (
        Path(__file__).resolve().parent.parent / "cross_corpus_2026-12-10" / "alignment.json")
    if not path.exists():
        raise FileNotFoundError(f"file di allineamento assente: {path}")
    key = str(path)
    mtime = path.stat().st_mtime
    hit = _ALIGNMENT_CACHE.get(key)
    if hit is not None and hit[0] == mtime:
        return hit[1]
    data = json.loads(path.read_text(encoding="utf-8"))
    _ALIGNMENT_CACHE.clear()
    _ALIGNMENT_CACHE[key] = (mtime, data)
    return data


def cross_source_comparison(db: Optional[Database] = None, *, tablet_id: Optional[str] = None,
                            alignment_path: Optional[Path] = None) -> AlgorithmResult:
    """Algoritmo 18 (nuovo 2026-12-10). Confronto tra fonti per tavoletta.

    Metodo: legge SOLO cross_corpus_2026-12-10/alignment.json (generato
    2026-12-10, CROSS_CORPUS_REPORT.md). Per fonte (kaphtor, sigla,
    younger, younger_signs) il file riporta conteggi aggregati
    (identical / length_diff / reading_divergence / not_comparable /
    absent_in_source / segmentation_only) e la lista delle divergenze
    ({id, outcome, detail, words}). Limiti strutturali del file, dichiarati
    e mai aggirati: (1) le liste delle divergenze sono troncate a 400 voci
    (align.py): per SigLA ne risultano 400 su 468 attese (417 length_diff
    + 21 reading_divergence + 30 not_comparable), quindi 68 divergenze
    SigLA NON sono nel file; (2) le tavolette identiche e quelle assenti
    nella fonte NON sono elencate per id: per una tavoletta assente dalle
    liste si puo' dire solo 'non riportata nel file', non 'identica' ne'
    'assente'; (3) il file NON contiene il testo delle fonti ne' il nostro:
    le 'versioni' disponibili sono solo le stringhe di dettaglio (es.
    'lunghezze 46 vs 44 (+lacune)'). L'endpoint espone quindi solo esiti
    di confronto, mai il testo delle fonti (SigLA CC BY-NC-SA 4.0: dati di
    terzi solo per ricerca/confronto, mai redistribuiti). Livello (a) per
    i conteggi di accordo; livello (b) per ogni interpretazione delle
    divergenze (una divergenza di lettura non prova da sola quale lettura
    sia giusta: serve la collazione GORILA / revisione esterna).
    """
    data = _load_alignment(alignment_path)
    n_ours = data.get("n_ours")
    summary: Dict[str, dict] = {}
    div_by_source: Dict[str, Dict[str, dict]] = {}
    for src in CROSS_SOURCE_SOURCES:
        entry = data.get(src) or {}
        counts = dict(entry.get("counts") or {})
        divs = data.get(f"{src}_divergences") or []
        by_id = {d["id"]: d for d in divs if isinstance(d, dict) and d.get("id")}
        div_by_source[src] = by_id
        attese = sum(counts.values()) - counts.get("identical", 0) - counts.get("absent_in_source", 0)
        summary[src] = {"fonte": src, "etichetta": CROSS_SOURCE_LABELS[src],
                        "n_record_fonte": entry.get("n_source_records"),
                        "n_confrontate": entry.get("n_compared"),
                        "conteggi_per_esito": counts,
                        "identiche_pct_su_confrontate": entry.get("identical_pct_of_compared"),
                        "identiche_pct_su_presenti": entry.get("identical_pct_of_present"),
                        "solo_in_fonte_n": entry.get("only_in_source_n"),
                        "solo_in_fonte": entry.get("only_in_source"),
                        "conteggi_segni_noti": entry.get("known_signs_counts"),
                        "identiche_segni_noti_pct_su_presenti": entry.get("known_signs_identical_pct_of_present"),
                        "divergenze_elencate_nel_file": len(divs),
                        "divergenze_attese_dai_conteggi": attese,
                        "divergenze_mancanti_nel_file": attese - len(divs),
                        "liste_troncate_a_400": len(divs) >= 400}
    if tablet_id is None:
        out = []
        for src in CROSS_SOURCE_SOURCES:
            s = summary[src]
            out.append({**s,
                        **ev({"formula": "conteggi per esito dal file di allineamento (denominatore n_confrontate)",
                              "n_confrontate": s["n_confrontate"]}, s["n_confrontate"] or 0,
                             "riepilogo aggregato per fonte; le divergenze mancanti nel file "
                             "(SigLA: 68) non sono conteggiate due volte, sono assenti dall'elenco")})
        return AlgorithmResult("cross_source_comparison",
                               {"tablet_id": None, "modalita": "riepilogo",
                                "fonti": list(CROSS_SOURCE_SOURCES)},
                               ev({"formula": "conteggi per esito dal file di allineamento",
                                   "tavolette_nostre": n_ours, "fonti": len(CROSS_SOURCE_SOURCES),
                                   "divergenze_mancanti_nel_file_sigla": summary["sigla"]["divergenze_mancanti_nel_file"],
                                   "livello_valutazione": "(a) corroborato per i conteggi di accordo; "
                                                         "(b) compatibile ma non provato per ogni interpretazione"},
                                  sum((s["n_confrontate"] or 0) for s in summary.values()),
                                  "riepilogo aggregato del confronto tra fonti; i conteggi sono "
                                  "quelli del file, le liste di divergenze sono troncate a 400 voci"),
                               out,
                               ["Il file di allineamento non contiene il testo delle fonti: "
                                "questo endpoint espone solo esiti di confronto, mai testi di terzi."])
    key = normalize_key(tablet_id)
    if db is not None and not db.get_tablet(key):
        raise KeyError(f"tavoletta '{tablet_id}' non trovata")
    out = []
    for src in CROSS_SOURCE_SOURCES:
        d = div_by_source[src].get(key)
        if d is not None:
            out.append({"tablet_id": key, "fonte": src, "etichetta": CROSS_SOURCE_LABELS[src],
                        "esito": d.get("outcome"), "dettaglio": d.get("detail"),
                        "parole": d.get("words"),
                        "riportata_nel_file": True,
                        **ev({"formula": "esito registrato nel file di allineamento per questa tavoletta",
                              "esito": d.get("outcome")}, 1,
                             "divergenza registrata tra le letture; quale lettura sia giusta "
                             "non si decide da questo confronto")})
        else:
            out.append({"tablet_id": key, "fonte": src, "etichetta": CROSS_SOURCE_LABELS[src],
                        "esito": "non_riportato_nel_file", "dettaglio": None, "parole": None,
                        "riportata_nel_file": False,
                        **ev({"formula": "assenza dalla lista delle divergenze del file",
                              "esito": "non_riportato_nel_file"}, 0,
                             "il file elenca solo le divergenze (troncate a 400 voci per SigLA) "
                             "e non elenca per id ne' le identiche ne' le assenti: da questa "
                             "assenza NON si puo' dedurre che la tavoletta sia identica o assente")})
    return AlgorithmResult("cross_source_comparison",
                           {"tablet_id": key, "modalita": "per_tavoletta",
                            "fonti": list(CROSS_SOURCE_SOURCES)},
                           ev({"formula": "esiti per fonte dal file di allineamento",
                               "tavolette_nostre": n_ours, "fonti": len(CROSS_SOURCE_SOURCES),
                               "livello_valutazione": "(a) corroborato per i conteggi di accordo; "
                                                     "(b) compatibile ma non provato per ogni interpretazione"},
                              len(out),
                              "esiti di confronto per tavoletta; solo le divergenze elencate "
                              "nel file sono affermabili per id",
                              riepilogo_per_fonte=summary),
                           out,
                           ["Il file di allineamento non contiene il testo delle fonti: "
                            "questo endpoint espone solo esiti di confronto, mai testi di terzi."])


# =============================================================================
# 19. FONTI ACCADEMICHE SALVATE NELLA PIATTAFORMA (2026-12-10)
# =============================================================================


ACADEMIC_SOURCES_PATH = Path(__file__).resolve().parent.parent / "academic_sources.json"


ACADEMIC_SOURCE_CATEGORIES = ("edizione_primaria", "dataset", "articolo_peer_reviewed",
                              "monografia", "tesi_dottorato", "atti_convegno", "preprint",
                              "risorsa_progetto", "capitolo_handbook", "istituzionale")


def _load_academic_sources(sources_path: Optional[Path] = None) -> dict:
    """Carica academic_sources.json (le 55 fonti di ACADEMIC_SOURCES.md)."""
    path = Path(sources_path) if sources_path else ACADEMIC_SOURCES_PATH
    if not path.exists():
        raise FileNotFoundError(f"file delle fonti accademiche assente: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def academic_sources(*, category: Optional[str] = None, year: Optional[int] = None,
                     sources_path: Optional[Path] = None) -> AlgorithmResult:
    """Fonti accademiche 19 (2026-12-10, estese 2026-12-11). Elenco
    strutturato delle 55 fonti verificate di ACADEMIC_SOURCES.md
    (26 + 17 aggiornamento + 12 contesto storico generale §11), salvate
    dentro la piattaforma in academic_sources.json, filtrabile per
    categoria e anno. Metodo: lettura deterministica del file dati, nessun
    calcolo sul corpus, nessun ML. I campi mancanti (DOI/URL/anno per 13/6
    voci) sono null nel file e dichiarati in 'note': non sono inventati.
    Livello (a) per l'esistenza e i metadati delle fonti verificate;
    (b) per ogni interpretazione che ne discende. Il file di riferimento
    resta ACADEMIC_SOURCES.md (vedi ACADEMIC_SOURCES_INTEGRATION.md).
    """
    if category is not None and category not in ACADEMIC_SOURCE_CATEGORIES:
        raise ValueError(f"categoria non valida: {category!r}. Categorie: {list(ACADEMIC_SOURCE_CATEGORIES)}")
    if year is not None and not (1000 <= int(year) <= 2100):
        raise ValueError(f"anno non valido: {year!r}")
    data = _load_academic_sources(sources_path)
    all_sources = data.get("fonti") or []
    per_categoria = dict(sorted(Counter(s.get("categoria") or "senza_categoria" for s in all_sources).items()))
    per_anno = {str(k): v for k, v in sorted(
        Counter(s["anno"] for s in all_sources if s.get("anno") is not None).items())}
    filtrate = [s for s in all_sources
                if (category is None or s.get("categoria") == category)
                and (year is None or s.get("anno") == int(year))]
    if category is not None and not filtrate:
        raise ValueError(f"nessuna fonte nella categoria {category!r}")
    if year is not None and not filtrate:
        raise ValueError(f"nessuna fonte nell'anno {year}")
    return AlgorithmResult(
        "academic_sources",
        {"categoria": category, "anno": year, "file": "academic_sources.json",
         "file_riferimento": "ACADEMIC_SOURCES.md"},
        ev({"formula": "conteggi per categoria/anno sul file dati (denominatore: totale fonti)",
            "totale_fonti": len(all_sources),
            "totale_dichiarato_nel_file": data.get("totale_fonti"),
            "fonti_filtrate": len(filtrate),
            "conteggi_per_categoria": per_categoria,
            "conteggi_per_anno": per_anno,
            "fonti_senza_doi_ne_url": sum(1 for s in all_sources if not s.get("doi") and not s.get("url")),
            "fonti_senza_anno": sum(1 for s in all_sources if s.get("anno") is None),
            "livello_valutazione": "(a) corroborato per esistenza e metadati delle fonti verificate; "
                                   "(b) compatibile ma non provato per ogni interpretazione che ne discende"},
           len(filtrate),
           "elenco strutturato delle fonti accademiche salvate nella piattaforma; "
           "i campi nulli sono limiti di verifica dichiarati, non dati mancanti inventati",
           conteggi_per_categoria=per_categoria, conteggi_per_anno=per_anno),
        filtrate,
        ["ACADEMIC_SOURCES.md resta il file di riferimento: qui sono salvati i metadati, "
         "non i testi delle fonti. 13 voci non hanno DOI né URL e 6 non hanno anno in "
         "ACADEMIC_SOURCES.md: i campi sono null e il limite è dichiarato in 'note'. "
         "Tsirkas 2026 è un preprint non peer-reviewed; kaphtor e lineara.xyz/eu sono "
         "risorse di progetto, non edizioni accademiche. Le 12 fonti §11 sono di "
         "contesto storico generale; Schoep 2012: testo integrale non aperto; "
         "World History Encyclopedia e Khan Academy solo incrociate, livello (b)."])


# =============================================================================
# 20. CONTESTO STORICO GENERALE (2026-12-10) — solo storia, niente scrittura
# =============================================================================


MINOAN_IMPRINT_PATH = Path(__file__).resolve().parent.parent / "minoan_imprint.json"


HISTORICAL_CONTEXT_THEMES = ("cronologia", "palazzi", "societa_politica",
                             "economia_commercio", "religione", "fine")


_HISTORICAL_BANNED = ("lineare", "segno", "glossa", "frazione", "trascri",
                      "decifr", "sillabogramm", "logogramm")


def _load_minoan_imprint(imprint_path: Optional[Path] = None) -> dict:
    """Carica minoan_imprint.json (sezione contesto_storico_generale)."""
    path = Path(imprint_path) if imprint_path else MINOAN_IMPRINT_PATH
    if not path.exists():
        raise FileNotFoundError(f"file imprinting minoico assente: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def historical_context(*, tema: Optional[str] = None,
                       imprint_path: Optional[Path] = None) -> AlgorithmResult:
    """Contesto storico generale 20 (2026-12-10). Solo storia della civilta'
    minoica (cronologia, palazzi, societa'/politica, economia/commercio,
    religione, fine): 26 voci in minoan_imprint.json, sezione
    contesto_storico_generale, ognuna con fonte attendibile e livello
    (a)/(b). NESSUNA voce sul sistema di scrittura: la sezione non contiene
    i termini lineare/segno/glossa/frazione/trascrizione/decifrazione
    (verificato in self-test). Metodo: lettura deterministica del file
    dati, nessun calcolo sul corpus, nessun ML. Fonti: UNESCO (pagina
    ufficiale 1733), Oxford Handbook of the Bronze Age Aegean (Nakassis
    et al. 2010; Schoep 2012), Manning et al. 2014 (Antiquity), Peatfield
    1983/1992, Shaw 2019, Sakellarakis e Panagiotopoulos 2006, Swedish
    Institute at Athens; World History Encyclopedia e Khan Academy solo
    incrociate con UNESCO/Oxford Handbook, livello (b). Il file di
    riferimento e' HISTORICAL_CONTEXT.md.
    """
    if tema is not None and tema not in HISTORICAL_CONTEXT_THEMES:
        raise ValueError(f"tema non valido: {tema!r}. Temi: {list(HISTORICAL_CONTEXT_THEMES)}")
    data = _load_minoan_imprint(imprint_path)
    all_entries = data.get("contesto_storico_generale") or []
    per_tema = dict(sorted(Counter(e.get("tema") or "senza_tema" for e in all_entries).items()))
    per_livello = dict(sorted(Counter(e.get("livello") or "senza_livello" for e in all_entries).items()))
    filtrate = [e for e in all_entries if tema is None or e.get("tema") == tema]
    if tema is not None and not filtrate:
        raise ValueError(f"nessuna voce storica per il tema {tema!r}")
    return AlgorithmResult(
        "historical_context",
        {"tema": tema, "file": "minoan_imprint.json",
         "file_riferimento": "HISTORICAL_CONTEXT.md"},
        ev({"formula": "conteggi per tema/livello sulla sezione contesto_storico_generale "
                       "(denominatore: totale voci storiche)",
            "totale_voci_storiche": len(all_entries),
            "voci_filtrate": len(filtrate),
            "conteggi_per_tema": per_tema,
            "conteggi_per_livello": per_livello,
            "voci_livello_a": per_livello.get("a", 0),
            "voci_livello_b": per_livello.get("b", 0),
            "livello_valutazione": "(a) corroborato per i fatti UNESCO / Oxford Handbook / "
                                   "riviste peer-reviewed; (b) compatibile ma non provato per "
                                   "interpretazioni e fonti secondarie incrociate"},
           len(filtrate),
           "contesto storico generale della civilta' minoica, solo storia: "
           "nessuna voce sul sistema di scrittura in questa sezione",
           conteggi_per_tema=per_tema, conteggi_per_livello=per_livello),
        filtrate,
        ["Solo contesto storico generale: cronologia, palazzi, societa'/politica, "
         "economia/commercio, religione, fine. Il sistema di scrittura e' ESCLUSO da "
         "questa sezione per decisione esplicita. Le date assolute sono contestate "
         "(cronologia alta/bassa, Thera): entrambe le versioni sono registrate. "
         "Le voci (b) da World History Encyclopedia e Khan Academy sono incrociate con "
         "UNESCO o Oxford Handbook e vanno incrociate prima di citare in pubblicazione."])
