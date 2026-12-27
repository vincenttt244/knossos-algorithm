#!/usr/bin/env python3
"""smart_query.py - Punto di ingresso unico per il ricercatore (2026-12-12).

Quattro semplificazioni ad alto impatto, in linguaggio accessibile:

1. Smart Query: ``knossos inspect <qualsiasi_cosa>`` accetta un codice
   tavoletta scritto in forme diverse (HT 13, ht13, HT013, HT 122 b),
   un glifo Unicode, un codice segno (*118, AB118, A346), una sillaba
   (ku), un logogramma (VIN) o una parola (ku-ro, anche in glifi).
   Se l'input e' ambiguo, le opzioni sono dichiarate, mai indovinate
   in silenzio.
2. Auto-linking delle facce: analizzando HT122B il motore cerca da solo
   HT122A nel database e dichiara di averla collegata. Se la faccia
   non c'e' nei dati, lo dice: nessuna faccia inventata.
3. Profili di ricerca: preset nominati ``conservativo`` ed
   ``esplorativo`` con valori dichiarati ed effetto sui falsi positivi.
   I parametri numerici restano per gli utenti avanzati e hanno
   precedenza sul preset.
4. Dossier tavoletta: ``knossos dossier HT13`` aggrega in una sola
   chiamata trascrizione, conto ku-ro, facce collegate, lacune,
   divergenze tra edizioni, ipotesi di contesto, espressioni simili,
   fonti e domande di controllo.

Regole di sempre: dati certi, calcoli e ipotesi separati; ipotesi di
contesto solo livello (b); nessuna traduzione inventata; la tavoletta
importata dall'utente resta separata dal corpus e non ne cambia i
conteggi. Solo esiti del confronto tra edizioni, mai testi di terzi.
"""
from __future__ import annotations

import math
import re
from typing import Optional
from dataclasses import dataclass
from knossos_contracts import CorpusScope, RunProvenance, EvidenceEnvelope, digest

# ------------------------------------------------------------ preset
# Valori dichiarati. Il cancello delle ipotesi di contesto (strumento
# 22) NON cambia col preset: e' un cancello statistico dichiarato
# prima, non un parametro di comodo. Il preset cambia solo quante
# ipotesi forti mostrare e le soglie degli strumenti esplorativi.
PRESETS = {
    "conservativo": {
        "descrizione": ("Pochi candidati, piu' solidi: soglie alte, "
                        "meno falsi positivi, qualche candidato vero "
                        "puo' sfuggire."),
        "similar_threshold": 0.80,
        "hypotheses_limit": 8,
        "entropy_threshold": 2.0,
        "entropy_min_prefix_len": 3,
        "network_hub_percentile": 95.0,
        "collocations_min_freq": 3,
        "bivalence_min_occ": 10,
        "formulas_min_tablets": 3,
    },
    "esplorativo": {
        "descrizione": ("Piu' candidati da guardare: soglie basse, "
                        "piu' falsi positivi da scartare a mano, "
                        "meno candidati veri persi."),
        "similar_threshold": 0.70,
        "hypotheses_limit": 30,
        "entropy_threshold": 1.0,
        "entropy_min_prefix_len": 2,
        "network_hub_percentile": 85.0,
        "collocations_min_freq": 2,
        "bivalence_min_occ": 5,
        "formulas_min_tablets": 2,
    },
}
# Valori abituali senza preset (quelli storici degli strumenti).
DEFAULT_PARAMS = {
    "similar_threshold": 0.75,
    "hypotheses_limit": 20,
    "entropy_threshold": 1.5,
    "entropy_min_prefix_len": 2,
    "network_hub_percentile": 90.0,
    "collocations_min_freq": 2,
    "bivalence_min_occ": 5,
    "formulas_min_tablets": 2,
}


def preset_params(mode: Optional[str] = None, **overrides) -> dict:
    """Parametri effettivi: default < preset < valori espliciti.

    Ritorna anche la dichiarazione leggibile del profilo usato, cosi'
    l'output dice sempre con quali soglie ha lavorato."""
    if mode is not None and mode not in PRESETS:
        raise ValueError(
            f"Profilo '{mode}' non noto. Profili disponibili: "
            + ", ".join(sorted(PRESETS))
            + " (oppure nessun profilo: valori abituali).")
    params = dict(DEFAULT_PARAMS)
    if mode:
        params.update({k: v for k, v in PRESETS[mode].items()
                       if k != "descrizione"})
    explicit = {k: v for k, v in overrides.items() if v is not None}
    for _k, _v in explicit.items():
        if isinstance(_v, float) and not math.isfinite(_v):
            raise ValueError(f"parametro {_k} non valido: deve essere un numero finito")
    params.update(explicit)
    if mode:
        declaration = (f"Profilo {mode}: {PRESETS[mode]['descrizione']} "
                       f"Valori usati: {params}.")
        if explicit:
            declaration += (f" Valori espliciti che sostituiscono il "
                            f"profilo: {explicit}.")
    elif explicit:
        declaration = f"Valori espliciti (nessun profilo): {explicit}."
    else:
        declaration = ("Nessun profilo: valori abituali degli strumenti "
                       f"({DEFAULT_PARAMS}). Profili disponibili: "
                       "conservativo, esplorativo.")
    return {"mode": mode, "parametri": params,
            "dichiarazione": declaration}


# ------------------------------------------------- risoluzione tavoletta
def normalize_tablet_query(query: str) -> str:
    """'HT 13' / 'ht13' / 'HT013' / 'HT 122 b' -> chiave canonica.

    Toglie spazi e trattini, maiuscole, e gli zeri iniziali del numero
    principale (HT013 -> HT13, HT0122B -> HT122B). I codici con
    suffisso di oggetto (HTWc3023, KNZg58) e con + (HT62+73) restano
    riconoscibili: gli zeri si tolgono solo dal primo gruppo di cifre
    dopo le lettere di sito/tipo."""
    q = re.sub(r"[\s\-_]+", "", (query or "")).upper()
    m = re.match(r"^([A-Z]+?)0*(\d.*)$", q)
    if m and not m.group(2).startswith("0"):
        q = m.group(1) + m.group(2)
    return q


def _tablet_candidates(db, query: str) -> list:
    # Prima la ricerca esatta, ripulita solo da spazi e maiuscole:
    # trattino e "?" restano, cosi' anche MARGWA1-26 / "MARG Wa 1-26",
    # PEWS / PEWs, PEZB / PEZb e PKZB? / PKZb? si raggiungono.
    # Solo dopo, normalizzazione abituale (HT013 -> HT13) e cancello
    # cifre per i suggerimenti vicini.
    exact_key = re.sub(r"\s+", "", query or "").upper()
    if exact_key:
        row = db.get_tablet(exact_key)
        if row:
            return [{"tipo": "tavoletta", "id": row["id"],
                     "etichetta": row.get("display_id") or row["id"],
                     "motivo": ("codice tavoletta riconosciuto come "
                                f"{row['id']}"),
                     "comando": f"knossos dossier {row['id']}"}]
    key = normalize_tablet_query(query)
    if not key or not re.search(r"\d", key):
        return []
    row = db.get_tablet(key)
    if row:
        return [{"tipo": "tavoletta", "id": key,
                 "etichetta": row.get("display_id") or key,
                 "motivo": f"codice tavoletta riconosciuto come {key}",
                 "comando": f"knossos dossier {key}"}]
    # Suggerimenti vicini dichiarati, mai scelti in silenzio.
    prefix = re.match(r"^[A-Z]+", key)
    near = []
    if prefix:
        for r in db.con.execute(
                "SELECT id, display_id FROM tablets WHERE id LIKE ? "
                "ORDER BY id LIMIT 8", (prefix.group(0) + "%",)):
            if r["id"].startswith(key) or key.startswith(r["id"]):
                near.append({"tipo": "tavoletta", "id": r["id"],
                             "etichetta": r["display_id"] or r["id"],
                             "motivo": "codice vicino, non identico",
                             "comando": f"knossos dossier {r['id']}"})
    return near


def _word_candidates(db, query: str) -> list:
    q = (query or "").strip().lower()
    out = []
    if "-" in q or (q and all(ord(c) > 0x10000 for c in q)):
        rows = db.con.execute(
            "SELECT translit, COUNT(*) n, COUNT(DISTINCT tablet_id) t "
            "FROM units WHERE lower(translit)=? AND utype='parola' "
            "GROUP BY translit", (q,)).fetchall()
        for r in rows:
            out.append({"tipo": "parola", "id": r["translit"],
                        "etichetta": r["translit"],
                        "motivo": (f"parola nel corpus: {r['n']} volte in "
                                   f"{r['t']} tavolette"),
                        "comando": f"knossos inspect {r['translit']}"})
    return out


def resolve_query(db, query: str) -> dict:
    """Risolve qualsiasi input in candidati dichiarati.

    Ritorna {query, candidati, ambiguo, scelto}. ``scelto`` e' il primo
    candidato solo se non c'e' ambiguita' vera tra tipi diversi; con
    ambiguita' resta None e l'utente sceglie con --tipo o col comando
    suggerito. Mai una scelta silenziosa tra tipi diversi."""
    from corpus_tools import CorpusTools
    q = (query or "").strip()
    candidates = []
    candidates.extend(_tablet_candidates(db, q))
    ct = CorpusTools(db)
    ids, note = ct.resolve_sign(q)
    if ids:
        for sid in ids:
            entry = ct.sd.by_id.get(sid, {})
            label = entry.get("translit") or sid
            glyph = entry.get("glyph", "")
            candidates.append({
                "tipo": "segno", "id": sid,
                "etichetta": f"{glyph} {label}".strip(),
                "motivo": note,
                "comando": f"knossos inspect {sid}"})
    candidates.extend(_word_candidates(db, q))
    # Parola in glifi senza trattini: sequenza di glifi nota come parola.
    if len(q) >= 2 and all(ord(c) > 0x10000 for c in q):
        rows = db.con.execute(
            "SELECT translit, COUNT(*) n, COUNT(DISTINCT tablet_id) t "
            "FROM units WHERE glyphs=? AND utype='parola' "
            "GROUP BY translit", (q,)).fetchall()
        for r in rows:
            if not any(c["tipo"] == "parola" and c["id"] == r["translit"]
                       for c in candidates):
                candidates.append({
                    "tipo": "parola", "id": r["translit"],
                    "etichetta": f"{q} {r['translit']}",
                    "motivo": (f"parola in glifi nel corpus: {r['n']} "
                               f"volte in {r['t']} tavolette"),
                    "comando": f"knossos inspect {r['translit']}"})
    types = {c["tipo"] for c in candidates}
    ambiguous = len(types) > 1 or len(candidates) > 1
    # Una sola tavoletta esatta + suggerimenti vicini: non ambiguo.
    exact = [c for c in candidates
             if c["motivo"].startswith("codice tavoletta riconosciuto")]
    if exact and len(types) == 1:
        ambiguous = False
        candidates = exact
    chosen = candidates[0] if candidates and not ambiguous else None
    return {"query": q, "candidati": candidates,
            "ambiguo": bool(ambiguous and candidates),
            "scelto": chosen}


# ------------------------------------------------------- facce collegate
def linked_faces(db, tablet_id: str) -> dict:
    """Cerca da solo le altre facce della tavoletta e le dichiara.

    Usa link_tablet_faces (strumento 6) quando la tavoletta ha una
    lettera di faccia o una faccia compagna esiste nei dati. Se non
    c'e' nessuna faccia compagna, lo dice: mai inventata."""
    from advanced_algorithms import link_tablet_faces
    from database import normalize_key
    key = normalize_key(tablet_id)
    tablet = db.get_tablet(key)
    if tablet is None:
        raise KeyError(f"tavoletta '{tablet_id}' non trovata")
    base = key[:-1] if len(key) >= 2 and key[-1] in "AB" \
        and key[-2].isdigit() else key
    companions = [r["id"] for r in db.con.execute(
        "SELECT id FROM tablets WHERE id IN (?, ?) AND id != ?",
        (base + "A", base + "B", key))]
    if not companions:
        return {"facce_collegate": [], "conto_con_facce": None,
                "avviso": ("Nessuna faccia compagna nei dati per "
                           f"{tablet.get('display_id') or key}: "
                           "nessuna faccia inventata.")}
    try:
        result = link_tablet_faces(db, key, include_synthetic=True)
        data = result.to_dict()
    except (KeyError, ValueError) as e:
        return {"facce_collegate": companions, "conto_con_facce": None,
                "avviso": (f"Faccia compagna presente ({', '.join(companions)}), "
                           f"ma conto collegato non calcolabile: {e}")}
    faces = []
    for r in data.get("risultati") or []:
        if isinstance(r, dict) and r.get("tablet_id") in companions:
            faces.append(r)
    # link_tablet_faces restituisce i risultati del conto con contesto;
    # le facce sono anche nei parametri/evidenza secondo versione:
    # dichiariamo comunque le compagne trovate nei dati.
    display = {c: (db.get_tablet(c) or {}).get("display_id") or c
               for c in companions}
    return {
        "facce_collegate": [{"id": c, "display_id": display[c]}
                            for c in companions],
        "conto_con_facce": data,
        "avviso": ("Collegata automaticamente la faccia "
                   + ", ".join(display[c] for c in companions)
                   + ": il conto qui sotto la include come contesto "
                     "dichiarato, l'originale non cambia."),
    }


# ---------------------------------------------------------------- dossier
@dataclass(frozen=True)
class DossierView:
    transcription: EvidenceEnvelope
    local_account: EvidenceEnvelope
    linked: EvidenceEnvelope

    @classmethod
    def read(cls, db, tablet):
        from algorithms.accounting import parse_account, solve_entries
        key = tablet["id"]
        epoch = db.snapshot_key()
        if db.get_tablet(key) != tablet:
            raise RuntimeError("Tablet changed before dossier read; retry")
        units, tokens = db.units(key), db.tokens(key)
        counts = {}
        for unit in units:
            counts[unit["utype"]] = counts.get(unit["utype"], 0) + 1
        params = {"tablet_id": key, "provenance": tablet.get("provenance")}
        scope = CorpusScope("explicit-tablet")
        transcription = (units, tokens, counts)
        local = solve_entries(parse_account(tablet["raw_text"], tablet["mode"] or "auto",
                                            tablet_id=key)).result
        faces = linked_faces(db, key)
        companions = [db.get_tablet(c["id"] if isinstance(c, dict) else c)
                      for c in faces["facce_collegate"]]
        if db.snapshot_key() != epoch:
            raise RuntimeError("Corpus changed during dossier read; retry")
        return cls(
            EvidenceEnvelope(RunProvenance("storage", scope, digest(transcription), params, "1"),
                             "transcription", transcription),
            EvidenceEnvelope(RunProvenance("accounting", scope, digest(tablet),
                                           {**params, "use_unverified_fractions": True}, "1"),
                             "calculation", local),
            EvidenceEnvelope(RunProvenance("linked_faces", CorpusScope("face-candidates"),
                                           digest([tablet, *companions]),
                                           {**params, "include_synthetic": True}, "1"),
                             "linked-calculation", faces))


def tablet_dossier(db, tablet_id: str, *, mode: Optional[str] = None,
                   lang: str = "it") -> dict:
    """Dossier completo per tavoletta, una sola chiamata.

    Aggrega trascrizione, conto ku-ro, facce collegate in automatico,
    lacune, divergenze tra edizioni (solo esiti), ipotesi di contesto
    livello (b), espressioni simili candidate, fonti e domande di
    controllo. Dati certi, calcoli e ipotesi separati."""
    from advanced_algorithms import (academic_sources,
                                     cross_source_comparison,
                                     similar_expressions)
    from context_hypotheses import hypotheses_for_tablet
    from database import PROV_CORPUS, PROV_PASTED, PROV_SYNTHETIC, normalize_key
    from rich_output import check_questions, context_sentences, corpus_context, line_story

    preset = preset_params(mode)
    params = preset["parametri"]
    key = normalize_tablet_query(tablet_id) or normalize_key(tablet_id)
    tablet = db.get_tablet(key)
    if tablet is None:
        # Prova anche la chiave grezza normalizzata storica.
        key = normalize_key(tablet_id)
        tablet = db.get_tablet(key)
    if tablet is None:
        raise KeyError(f"tavoletta '{tablet_id}' non trovata nel database locale")
    dossier = DossierView.read(db, tablet)
    units, tokens, counts = dossier.transcription.payload
    warnings = []
    provenance = tablet.get("provenance")
    if provenance == PROV_PASTED:
        warnings.append("Tavoletta fornita dall'utente, non verificata "
                        "contro GORILA, SigLA o lineara.xyz. Resta "
                        "separata dal corpus e non ne cambia i conteggi.")
    elif provenance == PROV_SYNTHETIC:
        warnings.append("Tavoletta di prova inventata: non e' un reperto.")
    elif provenance != PROV_CORPUS:
        warnings.append(f"Provenienza diversa dal corpus principale: {provenance}.")
    if counts.get("lacuna"):
        warnings.append(f"Parti mancanti o danneggiate: {counts['lacuna']} "
                        "unita' lacuna. Le somme possono essere incomplete.")

    faces = dossier.linked.payload
    warnings.append(faces["avviso"])
    gaps = dossier.local_account.payload
    warnings.extend(gaps.avvisi)
    try:
        cross = cross_source_comparison(db, tablet_id=key).to_dict()
        cross_results = cross.get("risultati") or []
    except Exception as e:  # file allineamento assente: dichiarato
        cross_results = []
        warnings.append(f"Confronto tra edizioni non disponibile: {e}")
    similar = similar_expressions(
        db, threshold=params["similar_threshold"], top=500)
    similar_here = [r for r in similar.risultati
                    if r.get("tavoletta_candidato") == key]
    context = corpus_context(db, key, units, tokens)
    hyps = hypotheses_for_tablet(db, units, lang=lang,
                                 limit=params["hypotheses_limit"])
    sources = academic_sources().to_dict()
    return {
        "dossier": tablet.get("display_id") or key,
        "tablet_id": key,
        "profilo": preset,
        "avvertenze": warnings,
        "tavoletta": {
            "id": tablet.get("id"), "display_id": tablet.get("display_id"),
            "site": tablet.get("site"), "provenance": provenance,
            "source": tablet.get("source"),
            "verification": tablet.get("verification"),
            "raw_text": tablet.get("raw_text"),
        },
        "trascrizione": {
            "unita": units, "token": tokens,
            "conteggi_per_tipo": counts,
            "racconto_righe": line_story(units, lang=lang),
        },
        "conto_totali": gaps.to_dict(),
        "facce": faces,
        "lacune": {"unita_lacuna": counts.get("lacuna", 0),
                   "unita_totali": len(units)},
        "divergenze_edizioni": {
            "esiti": cross_results,
            "nota": ("Solo esiti del confronto (identica, lunghezza "
                     "diversa, lettura diversa, non riportata nel file): "
                     "mai testi di terzi. 'Non riportata' non significa "
                     "identica. Quale lettura sia giusta si decide solo "
                     "con la collazione GORILA."),
        },
        "ipotesi_contesto": hyps,
        "espressioni_simili": {
            "candidati_su_questa_tavoletta": similar_here,
            "soglia_usata": params["similar_threshold"],
            "nota": ("Candidati da verificare a mano, non scoperte "
                     "automatiche. Il profilo cambia la soglia: "
                     "conservativo 0,80, abituale 0,75, esplorativo 0,70."),
        },
        "confronti_corpus": context,
        "confronti_corpus_frasi": context_sentences(context, lang=lang),
        "fonti": {
            "totale": sources["evidenza"]["metrica_esatta"]["totale_fonti"],
            "nota": ("Fonti accademiche verificate nel programma: "
                     "knossos sources. Provenienza corpus: lineara.xyz "
                     "(Robert Hogan; trascrizioni GORILA di Godart e "
                     "Olivier via G. Douros)."),
        },
        "domande_controllo": check_questions(
            units, gaps.to_dict(), similar_here, context),
        "ipotesi_nota": ("Nessuna lettura o traduzione nuova viene "
                         "proposta. Ipotesi di contesto ed espressioni "
                         "simili sono livello (b): compatibili, non provate."),
    }


# ---------------------------------------------------------------- inspect
def inspect_query(db, query: str, *, mode: Optional[str] = None,
                  tipo: Optional[str] = None, lang: str = "it") -> dict:
    """Smart Query: un unico ingresso per tavoletta, segno o parola."""
    preset = preset_params(mode)
    resolved = resolve_query(db, query)
    candidates = resolved["candidati"]
    if tipo:
        candidates = [c for c in candidates if c["tipo"] == tipo]
        if not candidates:
            raise ValueError(
                f"'{query}' non risulta un/una {tipo} nei dati locali. "
                f"Candidati trovati: {resolved['candidati'] or 'nessuno'}.")
        resolved = {**resolved, "candidati": candidates,
                    "ambiguo": len(candidates) > 1,
                    "scelto": candidates[0] if len(candidates) == 1 else None}
    if not candidates:
        raise KeyError(
            f"'{query}' non riconosciuto. Prova un codice tavoletta "
            "(HT13, HT 13, HT013), un segno (*118, AB118, ku, VIN, un "
            "glifo) o una parola (ku-ro).")
    result = {"query": query, "risoluzione": resolved, "profilo": preset,
              "avvertenze": [], "risultato": None}
    chosen = resolved["scelto"]
    if chosen is None:
        result["avvertenze"].append(
            "Input ambiguo: non scelgo in silenzio. Opzioni qui sotto; "
            "ripeti con --tipo tavoletta|segno|parola o col comando "
            "suggerito per ciascuna opzione.")
        return result
    if chosen["tipo"] == "tavoletta":
        result["risultato"] = tablet_dossier(
            db, chosen["id"], mode=mode, lang=lang)
    elif chosen["tipo"] == "segno":
        result["risultato"] = _inspect_sign(db, chosen, preset, lang)
    else:
        result["risultato"] = _inspect_word(db, chosen, preset, lang)
    return result


def _inspect_sign(db, chosen: dict, preset: dict, lang: str) -> dict:
    from context_hypotheses import query_context_hypotheses
    from corpus_tools import CorpusTools
    ct = CorpusTools(db)
    sid = chosen["id"]
    entry = ct.sd.by_id.get(sid, {})
    row = db.con.execute(
        "SELECT COUNT(*) n, COUNT(DISTINCT t.tablet_id) tabs "
        "FROM tokens t JOIN tablets b ON b.id=t.tablet_id "
        "WHERE t.sign_id=? AND b.provenance='corpus_lineara_xyz'",
        (sid,)).fetchone()
    examples = [dict(r) for r in db.con.execute(
        "SELECT t.tablet_id, b.display_id, t.line, u.translit, u.utype "
        "FROM tokens t JOIN tablets b ON b.id=t.tablet_id "
        "JOIN units u ON u.tablet_id=t.tablet_id AND u.seq=t.unit_seq "
        "WHERE t.sign_id=? AND b.provenance='corpus_lineara_xyz' "
        "ORDER BY t.tablet_id, t.idx LIMIT 10", (sid,))]
    label = entry.get("translit") or sid
    try:
        hyps = query_context_hypotheses(
            db, sign=label if entry.get("translit") else sid, lang=lang,
            limit=preset["parametri"]["hypotheses_limit"])
    except (KeyError, ValueError):
        hyps = {"ipotesi": [], "totale_corrispondenti": 0}
    category = entry.get("category", "non nota")
    type_plain = {
        "syllabogram": "sillabogramma, cioe' un segno per un suono",
        "logogram": "logogramma, cioe' un segno per una cosa o persona",
        "fraction": "segno di frazione",
        "integer": "numero intero egeo",
        "divider": "separatore",
    }.get(category, f"categoria nei dati: {category}")
    return {
        "tipo": "segno", "id": sid, "glifo": entry.get("glyph"),
        "lettura": label, "tipo_segno": type_plain,
        "frase": ((f"Questo segno si legge {label}: {type_plain}. "
                   if label != sid else
                   f"Questo segno non ha una lettura sillabica nota nei "
                   f"dati (codice {sid}): {type_plain}. ") +
                  f"Nel corpus compare {row['n']} volte in "
                  f"{row['tabs']} tavolette. Leggere il suono non e' "
                  "tradurre: il significato non viene inventato."),
        "occorrenze_corpus": row["n"], "tavolette_corpus": row["tabs"],
        "esempi": examples,
        "ipotesi_contesto": hyps,
        "prossimi_passi": [f"knossos hypotheses --sign {label}",
                           f"knossos inspect {examples[0]['tablet_id']}"
                           if examples else "knossos similar"],
    }


def _inspect_word(db, chosen: dict, preset: dict, lang: str) -> dict:
    from context_hypotheses import query_context_hypotheses
    word = chosen["id"]
    rows = [dict(r) for r in db.con.execute(
        "SELECT u.tablet_id, b.display_id, u.line, u.translit, u.glyphs, "
        "u.complete FROM units u JOIN tablets b ON b.id=u.tablet_id "
        "WHERE lower(u.translit)=? AND u.utype='parola' "
        "AND b.provenance='corpus_lineara_xyz' "
        "ORDER BY u.tablet_id, u.seq LIMIT 20", (word.lower(),))]
    total = db.con.execute(
        "SELECT COUNT(*) n, COUNT(DISTINCT u.tablet_id) t FROM units u "
        "JOIN tablets b ON b.id=u.tablet_id WHERE lower(u.translit)=? "
        "AND u.utype='parola' AND b.provenance='corpus_lineara_xyz'",
        (word.lower(),)).fetchone()
    try:
        hyps = query_context_hypotheses(
            db, word=word, lang=lang,
            limit=preset["parametri"]["hypotheses_limit"])
    except (KeyError, ValueError):
        hyps = {"ipotesi": [], "totale_corrispondenti": 0}
    return {
        "tipo": "parola", "id": word,
        "frase": (f"La parola {word} compare {total['n']} volte in "
                  f"{total['t']} tavolette del corpus. Leggiamo i "
                  "suoni, ma la lingua non e' tradotta: nessun "
                  "significato inventato."),
        "occorrenze_corpus": total["n"], "tavolette_corpus": total["t"],
        "esempi": rows,
        "ipotesi_contesto": hyps,
        "prossimi_passi": [f"knossos hypotheses --word {word}",
                           "knossos similar"],
    }
