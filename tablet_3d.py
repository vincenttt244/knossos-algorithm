#!/usr/bin/env python3
"""Tavoletta interattiva non statica per comando e notebook.

In parole semplici: la tavoletta si puo' girare, ingrandire e toccare.
Ogni segno spiega che tipo di segno e'. Le parti mancanti restano
danneggiate. Le ricostruzioni possibili stanno in un riquadro separato,
come ipotesi da verificare: non vengono mai incise sulla tavoletta come
se fossero certe e nessuna lettura nuova viene inventata.

Uso da Python / notebook:
    from tablet_3d import show_tablet_3d
    show_tablet_3d(db, "HT13", lang="it")

Uso da comando:
    knossos analyze HT13 --3d
    knossos analyze MIA1 --3d --no-open
"""
from __future__ import annotations

import html
import json
import re
from typing import Optional

LABELS = {
    "it": {
        "title": "Tavoletta interattiva",
        "intro": "L'analisi qui sotto e' fatta sul momento, in questa pagina e senza collegamenti esterni. Girala trascinando l'argilla vuota, ingrandiscila con due dita o con i pulsanti, tocca un segno per capire che cos'e'. L'originale non cambia mai.",
        "warnings": "Avvertenze, prima di tutto",
        "provenance": "Da dove viene il dato",
        "verification": "Verifica",
        "goods": "Evidenzia le merci",
        "totals": "Evidenzia i totali",
        "gaps": "Evidenzia le parti mancanti",
        "show_all": "Mostra tutto",
        "move_left": "Sposta a sinistra",
        "move_right": "Sposta a destra",
        "rotate": "Ruota",
        "zoom_in": "Ingrandisci",
        "zoom_out": "Riduci",
        "front": "Vista frontale",
        "simple": "Vista semplice",
        "face_a": "Faccia A",
        "face_b": "Faccia B",
        "reset": "Ripristina",
        "banner": "Prova tua: ordine modificato da te, non e' la tavoletta originale. L'analisi e' rifatta sul tuo ordine di prova; puoi ripristinare l'originale quando vuoi.",
        "restore": "Ripristina l'originale",
        "legend_word": "Parola",
        "legend_goods": "Merce o persona (logogramma)",
        "legend_syll": "Suono (sillabogramma)",
        "legend_qty": "Quantita'",
        "legend_gap": "Parte mancante",
        "legend_total": "Totale ku-ro / po-to-ku-ro",
        "detail_none": "Tocca un segno o un'unita' sulla tavoletta: qui comparira' la spiegazione in parole semplici.",
        "hypotheses": "Ipotesi separate, non incise sulla tavoletta",
        "hypotheses_intro": "Queste sono possibilita' da verificare a mano. Non sono segni certi e non cambiano la tavoletta qui sopra.",
        "no_hypothesis": "Nessuna ricostruzione numerica o espressione simile candidata per questa tavoletta.",
        "fallback": "Se la parte interattiva non si apre, questi sono i dati in testo semplice:",
        "line": "Riga",
        "reading": "Lettura",
        "not_known": "non nota",
        "sign_code": "Codice del segno",
        "known_type": "Tipo noto dai dati",
        "estimate": "Stima del modello, non verita'",
        "probability": "probabilita'",
        "estimate_note": "Il modello non vede l'identita' del segno: guarda solo il contesto. Il tipo noto dai dati resta distinto dalla stima.",
        "drag": "Trascina per spostare questa unita' come prova tua",
        "touch_sign": "Tocca il segno",
        "no_faces": "Questa tavoletta non ha facce A/B nei dati: nessuna faccia inventata.",
        "other_face_missing": "L'altra faccia non e' presente nei dati locali: nessuna faccia inventata.",
        "total_declared": "Totale dichiarato",
        "sum_entries": "somma delle voci",
        "difference": "differenza",
        "state": "stato",
        "missing_note": "Parte mancante o danneggiata: i numeri vicini possono essere incerti. Una ricostruzione, se possibile, sta solo nel riquadro delle ipotesi.",
        "similar_candidate": "Espressione simile candidata da verificare",
        "similarity": "somiglianza",
        "reconstruction": "Possibile ricostruzione dai totali, ipotesi da verificare",
        "discrepancy": "Conto che non torna, da verificare",
        "analysis": "Cosa dice questa tavoletta, in parole semplici",
        "analysis_intro": "Analisi fatta ora, qui nella pagina, dai segni che vedi: nessun server e nessuna rete.",
        "complete_data": "Dati completi per i ricercatori",
        "complete_intro": "Qui stanno i dettagli tecnici, compreso il codice del segno. Nella vista principale non servono.",
        "story": "Racconto riga per riga",
        "story_intro": "Ogni riga come voce di un registro: parola, merce, quantita', parte mancante.",
        "corpus": "Confronti con tutto il corpus",
        "corpus_intro": "Numeri di confronto calcolati dal programma e incorporati in questa pagina: l'analisi resta locale, senza server e senza rete. Ogni percentuale dice la sua base.",
        "checks": "Domande utili di controllo",
        "ask": "Chiedi in parole semplici",
        "ask_intro": "Domande predefinite o poche parole tue: la risposta e' calcolata qui dai dati incorporati. Se il dato non c'e', la pagina dice che non lo sappiamo.",
        "ask_placeholder": "Esempio: quanto vino c'e' qui?",
        "ask_button": "Rispondi",
        "context_hypotheses": "Ipotesi sul contesto dei simboli",
        "context_hypotheses_intro": "Pattern osservati nel corpus che superano un cancello severo dichiarato prima. Livello (b): compatibili ma non provati. Dicono dove un segno compare e con cosa, non che cosa significa.",
        "context_hypotheses_button": "Ipotesi contesto",
        "no_context_hypothesis": "Nessuna ipotesi di contesto supera il cancello severo per i segni e le parole di questa tavoletta.",
    },
    "en": {
        "title": "Interactive tablet",
        "intro": "The analysis below is made on the spot, in this page and with no external connections. Turn it by dragging the empty clay, zoom with two fingers or the buttons, touch a sign to learn what it is. The original never changes.",
        "warnings": "Warnings first",
        "provenance": "Where the data comes from",
        "verification": "Verification",
        "goods": "Highlight goods",
        "totals": "Highlight totals",
        "gaps": "Highlight missing parts",
        "show_all": "Show everything",
        "move_left": "Move left",
        "move_right": "Move right",
        "rotate": "Rotate",
        "zoom_in": "Zoom in",
        "zoom_out": "Zoom out",
        "front": "Front view",
        "simple": "Simple view",
        "face_a": "Face A",
        "face_b": "Face B",
        "reset": "Reset",
        "banner": "Your test: order changed by you, this is not the original tablet. The analysis is redone on your test order; you can restore the original at any time.",
        "restore": "Restore the original",
        "legend_word": "Word",
        "legend_goods": "Goods or person (logogram)",
        "legend_syll": "Sound (syllabogram)",
        "legend_qty": "Quantity",
        "legend_gap": "Missing part",
        "legend_total": "Total ku-ro / po-to-ku-ro",
        "detail_none": "Touch a sign or unit on the tablet: the plain-language explanation will appear here.",
        "hypotheses": "Separate hypotheses, not carved on the tablet",
        "hypotheses_intro": "These are possibilities to check by hand. They are not certain signs and they do not change the tablet above.",
        "no_hypothesis": "No numerical reconstruction or similar-expression candidate for this tablet.",
        "fallback": "If the interactive part does not open, here is the data in plain text:",
        "line": "Line",
        "reading": "Reading",
        "not_known": "not known",
        "sign_code": "Sign code",
        "known_type": "Type known from the data",
        "estimate": "Model estimate, not truth",
        "probability": "probability",
        "estimate_note": "The model does not see the sign's identity: it only looks at context. The type known from the data stays separate from the estimate.",
        "drag": "Drag to move this unit as your own test",
        "touch_sign": "Touch sign",
        "no_faces": "This tablet has no A/B faces in the data: no invented face.",
        "other_face_missing": "The other face is not present in the local data: no invented face.",
        "total_declared": "Declared total",
        "sum_entries": "sum of entries",
        "difference": "difference",
        "state": "state",
        "missing_note": "Missing or damaged part: nearby numbers may be uncertain. A reconstruction, if possible, appears only in the hypotheses box.",
        "similar_candidate": "Similar-expression candidate to check",
        "similarity": "similarity",
        "reconstruction": "Possible reconstruction from the totals, a hypothesis to check",
        "discrepancy": "A total that does not add up, to check",
        "analysis": "What this tablet says, in plain words",
        "analysis_intro": "Analysis made now, here in the page, from the signs you see: no server and no network.",
        "complete_data": "Complete data for researchers",
        "complete_intro": "Technical details live here, including the sign code. They are not needed in the main view.",
        "story": "Line-by-line account",
        "story_intro": "Each line as an entry in a register: word, goods, quantity, missing part.",
        "corpus": "Comparisons with the whole corpus",
        "corpus_intro": "Comparison numbers calculated by the program and embedded in this page: the analysis stays local, with no server and no network. Every percentage states its base.",
        "checks": "Useful checking questions",
        "ask": "Ask in plain words",
        "ask_intro": "Preset questions or a few words of your own: the answer is calculated here from the embedded data. If the data is not there, the page says we do not know.",
        "ask_placeholder": "Example: how much wine is here?",
        "ask_button": "Answer",
        "context_hypotheses": "Context hypotheses for the symbols",
        "context_hypotheses_intro": "Patterns observed in the corpus that pass a strict gate declared in advance. Level (b): compatible but not proven. They say where a sign appears and with what, not what it means.",
        "context_hypotheses_button": "Context hypotheses",
        "no_context_hypothesis": "No context hypothesis passes the strict gate for the signs and words on this tablet.",
    },
}

TYPE_LABELS = {
    "parola": {"it": "Parola", "en": "Word"},
    "logogramma": {"it": "Merce o persona (logogramma)", "en": "Goods or person (logogram)"},
    "segno_isolato": {"it": "Segno da solo", "en": "Standalone sign"},
    "quantita": {"it": "Quantita'", "en": "Quantity"},
    "lacuna": {"it": "Parte mancante o danneggiata", "en": "Missing or damaged part"},
    "divisore": {"it": "Separatore tra voci", "en": "Separator between entries"},
    "sillabogramma": {"it": "Suono (sillabogramma)", "en": "Sound (syllabogram)"},
    "numero": {"it": "Numero", "en": "Number"},
    "frazione": {"it": "Frazione", "en": "Fraction"},
    "unknown": {"it": "Non riconosciuto", "en": "Not recognised"},
    "segno_singolo": {"it": "Segno da solo", "en": "Standalone sign"},
    "non_classificato": {"it": "Parte non riconosciuta", "en": "Unrecognised part"},
    "sigla_acrofonica": {"it": "Segno breve di merce", "en": "Short goods sign"},
    "numero_intero_egeo": {"it": "Numero", "en": "Number"},
    "frazione_unitaria": {"it": "Parte di quantita'", "en": "Part of a quantity"},
}


def _lang(lang: str) -> str:
    return lang if lang in LABELS else "it"


def _sign_reading(unit: dict, pos: int, count: int) -> Optional[str]:
    translit = unit.get("translit")
    if not translit or translit == "[...]":
        return None
    parts = translit.split("-")
    if len(parts) == count:
        return parts[pos]
    return translit if count == 1 else None


def _enrich_units(db, tablet_id: str, units: list, tokens: list) -> list:
    """Aggiunge segni toccabili e stima tipo-segno dichiarata come stima."""
    from advanced_algorithms import predict_sign_type

    by_unit = {}
    for token in tokens:
        by_unit.setdefault(token.get("unit_seq"), []).append(token)
    enriched = []
    for unit in units:
        item = dict(unit)
        toks = sorted(by_unit.get(unit.get("seq"), []),
                      key=lambda t: t.get("pos_in_unit", 0))
        signs = []
        if toks:
            for pos, token in enumerate(toks):
                sign = {
                    "glyph": token.get("glyph") or "?",
                    "sign_id": token.get("sign_id"),
                    "known_type": token.get("ttype") or unit.get("utype"),
                    "reading": _sign_reading(unit, pos, len(toks)),
                    "pos_in_unit": pos,
                    "estimate": None,
                }
                try:
                    pred = predict_sign_type(
                        db, tablet_id, int(unit["seq"]), pos,
                        include_synthetic=True)
                    estimate = pred.get("predizione_ml") or {}
                    sign["estimate"] = {
                        "type": estimate.get("tipo"),
                        "probability": estimate.get("probabilita"),
                        "origin": pred.get("origine_predizione"),
                    }
                except Exception:
                    sign["estimate"] = None
                signs.append(sign)
        else:
            signs.append({
                "glyph": unit.get("glyphs") or "[...]",
                "sign_id": None,
                "known_type": unit.get("utype"),
                "reading": None,
                "pos_in_unit": 0,
                "estimate": None,
            })
        item["signs"] = signs
        enriched.append(item)
    return enriched



def _human_warnings(warnings: list) -> list:
    """Avvertenze leggibili: niente codici tecnici nella vista principale."""
    out = []
    for warning in warnings or []:
        text = str(warning)
        if "U+" in text and "lacuna" in text:
            text = ("Alcuni segni danneggiati sono mostrati come parti "
                    "mancanti, perche' non si leggono con sicurezza.")
        text = text.replace("unita' lacuna", "parti mancanti")
        text = text.replace("lacune adiacenti a numerali",
                            "parti mancanti vicino ai numeri")
        if text not in out:
            out.append(text)
    return out

def _face_payload(db, tablet_id: str, analysis: Optional[dict] = None,
                  lang: str = "it") -> Optional[dict]:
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

    if analysis and (analysis.get("tavoletta") or {}).get("id") == key:
        warnings = list(analysis.get("avvertenze") or [])
        gaps = (analysis.get("calcoli") or {}).get("totali_ku_ro") or {}
        similar = (analysis.get("calcoli") or {}).get(
            "espressioni_simili_candidati_su_questa_tavoletta") or []
    else:
        warnings = []
        provenance = tablet.get("provenance")
        if provenance == PROV_PASTED:
            warnings.append(
                "Tavoletta fornita dall'utente, non verificata contro GORILA, "
                "SigLA o lineara.xyz. I calcoli valgono per questa trascrizione.")
        elif provenance == PROV_SYNTHETIC:
            warnings.append(
                "Tavoletta di prova inventata: serve per testare il programma, "
                "non e' un reperto.")
        elif provenance != PROV_CORPUS:
            warnings.append(
                f"Provenienza diversa dal corpus principale: {provenance}. "
                "Controlla fonte e verifica.")
        if counts.get("lacuna"):
            warnings.append(
                f"Parti mancanti o danneggiate: {counts['lacuna']} unita' lacuna. "
                "Le somme possono essere incomplete.")
        gaps_result = solve_tablet_gaps(db, tablet_id=key, include_synthetic=True)
        warnings.extend(gaps_result.avvisi)
        gaps = gaps_result.to_dict()
        similar_result = similar_expressions(db, top=500, include_synthetic=False)
        similar = [r for r in similar_result.risultati
                   if r.get("tavoletta_candidato") == key]
        if similar:
            warnings.append(
                "Le espressioni simili sono candidati da verificare a mano, "
                "non scoperte automatiche.")

    from context_hypotheses import hypotheses_for_tablet
    from rich_output import check_questions, corpus_context, line_story
    context = None
    if analysis and (analysis.get("tavoletta") or {}).get("id") == key:
        context = analysis.get("confronti_corpus")
    if context is None:
        context = corpus_context(db, key, units, tokens)
    context = json.loads(json.dumps(context, ensure_ascii=False))
    for sign in context.get("segni") or []:
        sign.pop("_sid", None)
    return {
        "context": context,
        "story": line_story(units, lang=lang),
        "check_questions": check_questions(units, gaps, similar, context, lang=lang),
        "context_hypotheses": hypotheses_for_tablet(db, units, lang=lang),
        "tablet": {
            "id": tablet.get("id"),
            "display_id": tablet.get("display_id"),
            "site": tablet.get("site"),
            "provenance": tablet.get("provenance"),
            "source": tablet.get("source"),
            "verification": tablet.get("verification"),
            "mode": tablet.get("mode"),
            "imported_at": tablet.get("imported_at"),
        },
        "warnings": _human_warnings(warnings),
        "units": _enrich_units(db, key, units, tokens),
        "counts": counts,
        "gaps": gaps,
        "similar_candidates": similar,
    }


def build_tablet_3d_data(db, tablet_id: str,
                         analysis: Optional[dict] = None,
                         lang: str = "it") -> Optional[dict]:
    """Dati sicuri e completi per la tavoletta interattiva.

    Se la tavoletta ha una faccia A/B reale nel database locale, anche
    l'altra faccia viene inclusa. Se non c'e', viene dichiarato: nessuna
    faccia viene inventata.
    """
    from database import normalize_key

    lang = _lang(lang)
    key = normalize_key(tablet_id)
    current = _face_payload(db, key, analysis=analysis, lang=lang)
    if current is None:
        return None
    faces = {key: current}
    face_note = LABELS[lang]["no_faces"]
    match = re.fullmatch(r"(.+)([AB])", key)
    if match:
        other_id = match.group(1) + ("B" if match.group(2) == "A" else "A")
        other = _face_payload(db, other_id, lang=lang)
        if other is not None:
            faces[other_id] = other
            face_note = ""
        else:
            face_note = LABELS[lang]["other_face_missing"]
    return {
        "lang": lang,
        "labels": LABELS[lang],
        "type_labels": {k: v[lang] for k, v in TYPE_LABELS.items()},
        "current_id": key,
        "faces": faces,
        "face_note": face_note,
    }


def _safe_json(data: dict) -> str:
    return (json.dumps(data, ensure_ascii=False)
            .replace("&", "\\u0026").replace("<", "\\u003c")
            .replace(">", "\\u003e").replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029"))


def render_tablet_3d_html(data: dict, *, standalone: bool = True) -> str:
    """Pagina HTML autonoma, senza rete e senza librerie esterne.

    I dati dell'utente stanno in un blocco JSON con caratteri pericolosi
    neutralizzati e la pagina li mostra solo con textContent/createElement:
    nessun innerHTML con dati della tavoletta.
    """
    lang = _lang(data.get("lang", "it"))
    labels = LABELS[lang]
    current = data["faces"][data["current_id"]]
    tablet = current["tablet"]
    title = f"{labels['title']} — {tablet.get('display_id') or tablet.get('id')}"
    warnings_html = "".join(
        f"<li>{html.escape(str(w))}</li>" for w in current.get("warnings", []))
    fallback_lines = []
    for unit in current.get("units", []):
        fallback_lines.append(
            f"{labels['line']} {unit.get('line')}: {unit.get('glyphs') or ''} "
            f"{unit.get('translit') or ''} "
            f"[{TYPE_LABELS.get(unit.get('utype'), {}).get(lang, unit.get('utype') or '')}]")
    fallback = html.escape("\n".join(fallback_lines))

    body = f"""
<main class="k3d" id="k3d-root">
  <h1>{html.escape(title)}</h1>
  <p>{html.escape(labels['intro'])}</p>
  <section class="k3d-warn" aria-label="{html.escape(labels['warnings'])}">
    <h2>{html.escape(labels['warnings'])}</h2>
    <ul>{warnings_html}</ul>
    <p><strong>{html.escape(labels['provenance'])}:</strong>
      <span id="k3d-provenance"></span></p>
    <p><strong>{html.escape(labels['verification'])}:</strong>
      <span id="k3d-verification"></span></p>
  </section>
  <section class="k3d-analysis" aria-live="polite">
    <h2>{html.escape(labels['analysis'])}</h2>
    <p>{html.escape(labels['analysis_intro'])}</p>
    <div id="k3d-analysis"></div>
  </section>
  <section class="k3d-analysis">
    <h2>{html.escape(labels['story'])}</h2>
    <p>{html.escape(labels['story_intro'])}</p>
    <div id="k3d-story"></div>
  </section>
  <section class="k3d-analysis">
    <h2>{html.escape(labels['corpus'])}</h2>
    <p>{html.escape(labels['corpus_intro'])}</p>
    <div id="k3d-corpus"></div>
  </section>
  <section class="k3d-analysis">
    <h2>{html.escape(labels['checks'])}</h2>
    <div id="k3d-checks"></div>
  </section>
  <section class="k3d-analysis" id="k3d-context-section">
    <h2>{html.escape(labels['context_hypotheses'])}</h2>
    <p>{html.escape(labels['context_hypotheses_intro'])}</p>
    <div id="k3d-context-hypotheses"></div>
  </section>
  <section class="k3d-analysis">
    <h2>{html.escape(labels['ask'])}</h2>
    <p>{html.escape(labels['ask_intro'])}</p>
    <div class="k3d-controls" id="k3d-ask-buttons"></div>
    <p><input id="k3d-ask-input" type="text" size="36"
      placeholder="{html.escape(labels['ask_placeholder'])}">
    <button type="button" id="k3d-ask-button">{html.escape(labels['ask_button'])}</button></p>
    <div id="k3d-ask-answer" aria-live="polite"></div>
  </section>
  <div class="k3d-banner" id="k3d-banner" role="alert" hidden>
    <span>{html.escape(labels['banner'])}</span>
    <button type="button" id="k3d-restore">{html.escape(labels['restore'])}</button>
  </div>
  <div class="k3d-controls" aria-label="Controls">
    <button type="button" id="k3d-goods" aria-pressed="false">{html.escape(labels['goods'])}</button>
    <button type="button" id="k3d-totals" aria-pressed="false">{html.escape(labels['totals'])}</button>
    <button type="button" id="k3d-gaps" aria-pressed="false">{html.escape(labels['gaps'])}</button>
    <button type="button" id="k3d-show-all">{html.escape(labels['show_all'])}</button>
    <button type="button" id="k3d-left">{html.escape(labels['move_left'])}</button>
    <button type="button" id="k3d-right">{html.escape(labels['move_right'])}</button>
    <button type="button" id="k3d-rotate">{html.escape(labels['rotate'])}</button>
    <button type="button" id="k3d-zoom-in">{html.escape(labels['zoom_in'])}</button>
    <button type="button" id="k3d-zoom-out">{html.escape(labels['zoom_out'])}</button>
    <button type="button" id="k3d-front">{html.escape(labels['front'])}</button>
    <button type="button" id="k3d-simple" aria-pressed="false">{html.escape(labels['simple'])}</button>
    <button type="button" id="k3d-face-a">{html.escape(labels['face_a'])}</button>
    <button type="button" id="k3d-face-b">{html.escape(labels['face_b'])}</button>
    <button type="button" id="k3d-reset">{html.escape(labels['reset'])}</button>
    <button type="button" id="k3d-context-button" aria-pressed="true">{html.escape(labels['context_hypotheses_button'])}</button>
  </div>
  <p class="k3d-legend">
    <span>{html.escape(labels['legend_word'])}</span>
    <span>{html.escape(labels['legend_goods'])}</span>
    <span>{html.escape(labels['legend_syll'])}</span>
    <span>{html.escape(labels['legend_qty'])}</span>
    <span>{html.escape(labels['legend_gap'])}</span>
    <span>{html.escape(labels['legend_total'])}</span>
  </p>
  <h2 id="k3d-tablet-title"></h2>
  <div class="k3d-wrap" id="k3d-wrap"><div class="k3d-clay" id="k3d-clay"></div></div>
  <section class="k3d-detail" id="k3d-detail" aria-live="polite">
    <p>{html.escape(labels['detail_none'])}</p>
  </section>
  <section class="k3d-hyp">
    <h2>{html.escape(labels['hypotheses'])}</h2>
    <p>{html.escape(labels['hypotheses_intro'])}</p>
    <div id="k3d-hypotheses"></div>
  </section>
  <details class="k3d-complete">
    <summary>{html.escape(labels['complete_data'])}</summary>
    <p>{html.escape(labels['complete_intro'])}</p>
    <div id="k3d-complete"></div>
  </details>
  <details>
    <summary>{html.escape(labels['fallback'])}</summary>
    <pre>{fallback}</pre>
  </details>
  <script type="application/json" id="k3d-data">{_safe_json(data)}</script>
</main>
"""
    style = """
.k3d{font-family:system-ui,-apple-system,Segoe UI,sans-serif;color:#241a10;
 max-width:1100px;margin:0 auto;padding:1rem;line-height:1.45;box-sizing:border-box}
.k3d *{box-sizing:border-box}.k3d h1{font-size:1.7rem;margin:.2rem 0}
.k3d-warn{border:2px solid #8c3e24;background:#fff4e5;padding:.8rem 1rem;border-radius:12px}
.k3d-analysis{border:1px solid #cbb28c;border-left:5px solid #c99a3c;background:#fffaf0;
 padding:.8rem 1rem;margin:1rem 0;border-radius:12px}
.k3d-analysis h2{margin:.2rem 0}.k3d-analysis li{margin:.35rem 0}
.k3d-detail p:first-child{font-size:1.08rem}
.k3d input[type="text"]{min-height:44px;padding:.55rem .8rem;border:1px solid #8c6a45;
 border-radius:999px;background:#fff;color:#241a10;max-width:100%}
.k3d-analysis button{min-height:44px;padding:.55rem .9rem;cursor:pointer;
 border:1px solid #8c6a45;border-radius:999px;background:#fffaf0;color:#241a10}
.k3d-complete{margin:1rem 0;padding:.8rem 1rem;border:1px solid #d8c3a5;border-radius:12px;background:#fffdf6}
.k3d-complete summary{cursor:pointer;min-height:44px;font-weight:700}
.k3d-banner{display:flex;gap:1rem;align-items:center;justify-content:space-between;flex-wrap:wrap;
 border:2px solid #a33;background:#ffe9e5;padding:.8rem 1rem;margin:1rem 0;border-radius:12px}
.k3d-banner[hidden]{display:none}
.k3d-controls{display:flex;flex-wrap:wrap;gap:.5rem;margin:1rem 0}
.k3d-controls button,.k3d-banner button{min-height:44px;padding:.55rem .9rem;cursor:pointer;
 border:1px solid #8c6a45;border-radius:999px;background:#fffaf0;color:#241a10}
.k3d-controls button[aria-pressed="true"]{outline:3px solid #c99a3c;outline-offset:1px}
.k3d-legend{display:flex;flex-wrap:wrap;gap:.5rem}.k3d-legend span{border:1px solid #d8c3a5;
 border-radius:999px;padding:.25rem .6rem;background:#fffaf0}
.k3d-wrap{perspective:900px;overflow:auto;padding:1rem;border:1px solid #cbb28c;
 background:#f6efe3;border-radius:16px;touch-action:pan-y}
.k3d-clay{transform-style:preserve-3d;transition:transform .25s ease;
 background:linear-gradient(145deg,#d9b48c,#c79a68);border-radius:18px;padding:1.2rem;
 box-shadow:0 18px 40px rgba(20,27,36,.25);min-width:min(42rem,100%)}
.k3d-simple .k3d-clay{transform:none!important;box-shadow:none}
.k3d-line{display:flex;flex-wrap:wrap;gap:.55rem;align-items:stretch;margin:.55rem 0}
.k3d-line-label{align-self:center;font-weight:700;min-width:4.5rem}
.k3d-unit{display:flex;flex-direction:column;align-items:center;gap:.15rem;
 border:2px solid transparent;border-radius:10px;padding:.3rem;background:rgba(255,250,238,.3)}
.k3d-unit.selected{border-color:#1f4e5f;background:#fff8e8}
.k3d-unit.highlight{outline:3px solid #a33;outline-offset:1px}
.k3d-unit.dim{opacity:.45}.k3d-unit.gap{border-style:dashed;border-color:#7a3b2e;background:rgba(255,235,225,.55)}
.k3d-signs{display:flex;gap:.15rem}
.k3d-sign{min-width:44px;min-height:44px;font-size:1.7rem;line-height:1;background:transparent;
 border:0;cursor:pointer;color:inherit;padding:.2rem}
.k3d-sign:focus-visible,.k3d-unit:focus-visible,.k3d button:focus-visible{
 outline:3px solid #1f4e5f;outline-offset:2px}
.k3d-translit{font-family:ui-monospace,monospace;font-size:.85rem}
.k3d-handle{min-width:44px;min-height:44px;cursor:grab;background:transparent;border:0;
 font-size:1.1rem;touch-action:none}
.k3d-detail{margin:1rem 0;padding:1rem;border:1px solid #cbb28c;border-left:4px solid #1f4e5f;
 background:#fffaf0;border-radius:12px}
.k3d-hyp{border:2px dashed #8c6a45;background:#fffdf6;padding:1rem;border-radius:12px}
.k3d pre{white-space:pre-wrap;overflow-wrap:anywhere}
@media (prefers-reduced-motion:reduce){.k3d-clay{transition:none}}
@media (max-width:640px){.k3d{padding:.6rem}.k3d-clay{padding:.8rem}.k3d-line-label{min-width:3.5rem}}
"""
    script = """
<script>
(function(){
"use strict";
const DATA=JSON.parse(document.getElementById("k3d-data").textContent);
const L=DATA.labels, TYPES=DATA.type_labels;
const $=id=>document.getElementById(id);
const state={id:DATA.current_id,order:[],selected:-1,sign:0,modified:false,
 rotX:0,rotY:0,zoom:1,simple:false,highlight:null};
function face(){return DATA.faces[state.id];}
function el(tag,text,cls){const e=document.createElement(tag);if(cls)e.className=cls;
 if(text!=null)e.textContent=text;return e;}
function isTotal(u){return u.translit==="ku-ro"||u.translit==="po-to-ku-ro";}
function kind(u){if(isTotal(u))return"total";if(u.utype==="logogramma")return"goods";
 if(u.utype==="lacuna")return"gaps";return u.utype;}
function typeLabel(t){return TYPES[t]||t||L.not_known;}
function apply(){ $("k3d-clay").style.transform=state.simple?"none":
 "rotateX("+state.rotX+"deg) rotateY("+state.rotY+"deg) scale("+state.zoom+")"; }
const IT=DATA.lang!=="en";
function t(it,en){return IT?it:en;}
const GOODS={VIN:["il vino","wine"],GRA:["il grano","grain"],OLE:["l'olio","oil"],
 OLIV:["le olive","olives"],VIR:["una persona","a person"]};
function goodsName(u){const g=GOODS[u.translit];return g?(IT?g[0]:g[1]):null;}
function orderedUnits(){const f=face();return state.order.map(i=>f.units[i]);}
function gcd(a,b){a=a<0n?-a:a;b=b<0n?-b:b;while(b){const r=a%b;a=b;b=r;}return a||1n;}
function rat(n,d){d=d||1n;if(d<0n){n=-n;d=-d;}const g=gcd(n,d);return[n/g,d/g];}
function parseQty(u){
 const m=String(u.translit||"").match(/^(-?\\d+)(?:\\/(\\d+))?/);if(!m)return null;
 return{value:rat(BigInt(m[1]),BigInt(m[2]||"1")),
  unvalued:/frazioni non valorizzate|unvalued/.test(String(u.translit||""))};
}
function addRat(a,b){return rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);}
function subRat(a,b){return rat(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);}
function ratText(r){
 const neg=r[0]<0n,n=neg?-r[0]:r[0],whole=n/r[1],rem=n%r[1];
 const sign=neg?"-":"";
 if(rem===0n)return sign+whole.toString();
 const frac=rem.toString()+"/"+r[1].toString();
 if(whole===0n)return sign+frac+(r[1]===2n?t(" (mezzo)"," (a half)"):"");
 return sign+whole.toString()+t(" e "," and ")+frac+
  (r[1]===2n?t(" (mezzo)"," (a half)"):"")+" ("+sign+n.toString()+"/"+r[1].toString()+")";
}
function qtyText(u){const q=parseQty(u);return q?ratText(q.value):(u.translit||L.not_known);}
function nearbyQty(units,pos){
 for(let i=pos+1;i<Math.min(units.length,pos+4);i++){
   const u=units[i];
   if(u.utype==="quantita")return u;
   if(u.utype==="lacuna")return u;
   if(u.utype==="parola"||u.utype==="divisore"||isTotal(u))return null;
 }
 return null;
}
function localTotals(units){
 const totals=[],subtotals=[];let start=0;
 units.forEach((u,pos)=>{
   if(!isTotal(u))return;
   let declared=null,declaredPos=-1;
   for(let i=pos+1;i<Math.min(units.length,pos+5);i++){
     if(units[i].utype==="quantita"){declared=units[i];declaredPos=i;break;}
     if(units[i].utype==="parola"&&!isTotal(units[i]))break;
   }
   const grand=u.translit==="po-to-ku-ro",basisMissing=grand&&!subtotals.length;
   const entries=grand?subtotals.slice():[];let sum=[0n,1n],unvalued=false,gapsBefore=0;
   for(const entry of entries){const q=parseQty(entry);sum=addRat(sum,q.value);unvalued||=q.unvalued;}
   for(let i=start;i<pos;i++){
     if(units[i].utype==="lacuna")gapsBefore++;
     if(units[i].utype!=="quantita")continue;
     const q=parseQty(units[i]);if(!q)continue;
     entries.push(units[i]);sum=addRat(sum,q.value);unvalued=unvalued||q.unvalued;
   }
   const dq=declared?parseQty(declared):null;
   if(dq&&!grand)subtotals.push(declared);
   unvalued||=!!(dq&&dq.unvalued);
   totals.push({unit:u,pos,declared,entries,sum,gapsBefore,grand,basisMissing,
     delta:dq&&!basisMissing&&!unvalued?subRat(dq.value,sum):null});
   start=declaredPos>=0?declaredPos+1:pos+1;
 });
 return totals;
}
function totalSentence(x){
 const head=t("Totale ","Total ")+x.unit.translit+t(" alla riga "," on line ")+x.unit.line+": ";
 if(!x.declared)return head+t("accanto non si legge una quantita' dichiarata, quindi il conto non si puo' chiudere.",
   "no declared quantity can be read beside it, so the account cannot be closed.");
 if(x.basisMissing)return head+t("nessun subtotale leggibile su questa faccia; il confronto non si può fare.",
   "no readable subtotal on this face; a comparison is not possible.");
 const entries=x.entries.map(qtyText).join(" + ")||"0";
 let s=head+t("il totale scritto e' ","the written total is ")+qtyText(x.declared)+
   (x.grand?t(". Subtotali e voci residue su questa faccia: ",". Subtotals and remaining entries on this face: "):
    t(". Le quantita' visibili prima sono ",". The visible quantities before it are "))+
   entries+" = "+ratText(x.sum)+". ";
 if(x.delta===null)return s+t("Il confronto è incompleto.","The comparison is incomplete.");
 if(x.grand)return s+t("Differenza su questa faccia: ","Difference on this face: ")+ratText(x.delta)+".";
 if(x.delta[0]===0n)s+=t("Il conto torna esattamente.","The account adds up exactly.");
 else if(x.delta[0]>0n&&x.gapsBefore>0)s+=t("Mancano ","There is ")+ratText(x.delta)+
   t(" per arrivare al totale: potrebbe stare in una parte mancante, ma e' un'ipotesi da verificare, non una certezza.",
     " missing to reach the total: it could be in a missing part, but that is a hypothesis to check, not a certainty.");
 else s+=t("La differenza e' ","The difference is ")+ratText(x.delta)+
   t(": il conto non torna con i numeri visibili. Non sappiamo perche': errore di chi scriveva, parte danneggiata o altra ragione restano possibilita' aperte.",
     ": the account does not add up from the visible numbers. We do not know why: a writer's error, a damaged part or another reason remain open possibilities.");
 return s;
}
function analysis(){
 const box=$("k3d-analysis");if(!box)return;box.replaceChildren();
 const f=face(),units=orderedUnits();
 const lines=[...new Set(units.map(u=>u.line).filter(x=>x!=null))].sort((a,b)=>a-b);
 const words=units.filter(u=>u.utype==="parola");
 const goods=units.filter(u=>u.utype==="logogramma");
 const qtys=units.filter(u=>u.utype==="quantita");
 const gaps=units.filter(u=>u.utype==="lacuna");
 const name=f.tablet.display_id||f.tablet.id;
 const lead=el("p");
 lead.appendChild(el("strong",name+" — "));
 lead.appendChild(document.createTextNode(IT?
   "e' una tavoletta di "+lines.length+(lines.length===1?" riga. Contiene ":" righe. Contiene ")+
   words.length+(words.length===1?" parola, ":" parole, ")+
   goods.length+(goods.length===1?" segno di merce o persona, ":" segni di merce o persona, ")+
   qtys.length+(qtys.length===1?" quantita' e ":" quantita' e ")+
   gaps.length+(gaps.length===1?" parte mancante.":" parti mancanti.")
  :"is a tablet of "+lines.length+(lines.length===1?" line. It contains ":" lines. It contains ")+
   words.length+(words.length===1?" word, ":" words, ")+
   goods.length+(goods.length===1?" goods or person sign, ":" goods or person signs, ")+
   qtys.length+(qtys.length===1?" quantity and ":" quantities and ")+
   gaps.length+(gaps.length===1?" missing part.":" missing parts.")));
 box.appendChild(lead);
 if(state.modified)box.appendChild(el("p",t(
   "Attenzione: stai guardando il tuo ordine di prova. Questa analisi e' rifatta ora su quell'ordine; la tavoletta originale non e' cambiata.",
   "Careful: you are looking at your test order. This analysis is redone now on that order; the original tablet has not changed.")));
 const list=el("ul");
 if(words.length)list.appendChild(el("li",t("Parole che si leggono: ","Words that can be read: ")+
   words.map(u=>(u.translit||L.not_known)+" ("+t("riga ","line ")+u.line+")").join(", ")+
   t(". Leggere i suoni non vuol dire sapere che cosa significano: questa lingua non e' ancora tradotta.",
     ". Reading the sounds does not mean knowing what they mean: this language is not translated yet.")));
 else list.appendChild(el("li",t("Non si legge nessuna parola intera.","No whole word can be read.")));
 if(goods.length)list.appendChild(el("li",t("Merci e persone indicate dai segni: ","Goods and people shown by the signs: ")+
   goods.map(u=>{const pos=units.indexOf(u),near=nearbyQty(units,pos);
     const gname=goodsName(u)||(u.translit||L.not_known);
     let extra="";
     if(near&&near.utype==="quantita")extra=t(", quantita' ",", quantity ")+qtyText(near);
     else if(near&&near.utype==="lacuna")extra=t(", quantita' in una parte mancante",", quantity in a missing part");
     else extra=t(", nessuna quantita' scritta subito dopo",", no quantity written right after it");
     return gname+" ("+t("riga ","line ")+u.line+extra+")";}).join("; ")+"."));
 else list.appendChild(el("li",t("Nessun segno di merce o persona si legge su questa faccia.",
   "No goods or person sign can be read on this face.")));
 if(qtys.length)list.appendChild(el("li",t("Quantita' scritte, in ordine: ","Quantities written, in order: ")+
   qtys.map(u=>qtyText(u)+" ("+t("riga ","line ")+u.line+")").join(", ")+"."));
 if(gaps.length)list.appendChild(el("li",t("Parti mancanti o danneggiate: ","Missing or damaged parts: ")+
   gaps.length+t(", alle righe ",", on lines ")+
   [...new Set(gaps.map(u=>u.line))].join(", ")+
   t(". Per questo parole e somme possono essere incomplete.",
     ". Words and sums may therefore be incomplete.")));
 else list.appendChild(el("li",t("Nessuna parte mancante segnata nei dati.",
   "No missing part is marked in the data.")));
 const totals=localTotals(units);
 if(totals.length)totals.forEach(x=>list.appendChild(el("li",totalSentence(x))));
 else list.appendChild(el("li",t("Non c'e' una parola di totale ku-ro o po-to-ku-ro da verificare.",
   "There is no ku-ro or po-to-ku-ro total word to check.")));
 const similar=f.similar_candidates||[];
 if(similar.length)list.appendChild(el("li",t("Espressioni simili da guardare con cautela: ",
   "Similar expressions to look at with care: ")+
   similar.map(r=>r.candidato+t(" somiglia a "," resembles ")+r.espressione_modello).join("; ")+
   t(". Sono candidati da verificare a mano, non scoperte certe.",
     ". They are candidates to check by hand, not certain discoveries.")+
   (state.modified?t(" Questo confronto vale per l'ordine originale, non per la tua prova.",
     " This comparison applies to the original order, not to your test."):"")));
 box.appendChild(list);
}
function fmtN(n){if(n==null)return L.not_known;
 const x=Number(n);
 if(Number.isInteger(x)){const s=String(Math.abs(x)).replace(/\\B(?=(\\d{3})+(?!\\d))/g,IT?".":",");
   return (x<0?"-":"")+s;}
 const s=x.toFixed(1);return IT?s.replace(".",","):s;}
function fmtPct(n){if(n==null)return L.not_known;
 const s=Number(n).toFixed(1);return (IT?s.replace(".",","):s)+"%";}
function fracText(v){if(v==null)return L.not_known;const s=String(v);
 const m=s.match(/^(-?\\d+)\\/(\\d+)$/);if(!m)return s;
 const n=Number(m[1]),d=Number(m[2]),whole=Math.trunc(Math.abs(n)/d),rem=Math.abs(n)%d;
 if(!whole)return s;return (n<0?"-":"")+whole+t(" e "," and ")+rem+"/"+d+" ("+s+")";}
function lineStory(){
 const box=$("k3d-story");if(!box)return;box.replaceChildren();
 const units=orderedUnits(),by={};
 units.forEach(u=>{(by[u.line]=by[u.line]||[]).push(u);});
 const list=el("ul");
 Object.keys(by).sort((a,b)=>a-b).forEach(ln=>{
   const parts=by[ln].map(u=>{
     if(isTotal(u))return t("parola del totale ","total word ")+u.translit;
     if(u.utype==="parola")return t("parola ","word ")+u.translit;
     if(u.utype==="logogramma")return t("segno: ","sign: ")+(goodsName(u)||u.translit);
     if(u.utype==="quantita")return t("quantita' ","quantity ")+qtyText(u);
     if(u.utype==="lacuna")return t("parte mancante","missing part");
     if(u.utype==="divisore")return t("separatore","separator");
     if(u.utype==="segno_isolato")return t("segno da solo ","standalone sign ")+u.translit;
     return t("parte non riconosciuta ","unrecognised part ")+u.translit;});
   list.appendChild(el("li",t("Riga ","Line ")+ln+": "+parts.join(", ")+"."));
 });
 box.appendChild(list);
 if(state.modified)box.appendChild(el("p",t(
   "Racconto rifatto sul tuo ordine di prova; l'originale non e' cambiato.",
   "Account redone on your test order; the original has not changed.")));
}
function corpusComparisons(){
 const box=$("k3d-corpus");if(!box)return;box.replaceChildren();
 const c=face().context||{},base=c.base_confronto||{},size=c.dimensione||{};
 const list=el("ul");
 list.appendChild(el("li",t("Base del confronto: ","Comparison base: ")+
   fmtN(base.tavolette_corpus)+t(" tavolette del corpus in questo computer, ",
   " corpus tablets on this computer, ")+fmtN(base.unita_corpus)+
   t(" unita', "," units, ")+fmtN(base.siti_corpus)+t(" siti"," sites")+
   (base.sito?t("; sito ","; site ")+base.sito+": "+fmtN(base.tavolette_sito)+
     t(" tavolette."," tablets."):".")));
 if(base.corpus_completo===false&&base.nota)list.appendChild(el("li",base.nota));
 [["corpus",size.corpus],[t("sito ","site ")+(base.sito||""),size.sito]].forEach(pair=>{
   const st=pair[1];if(!st)return;
   list.appendChild(el("li",t("Dimensione: questa tavoletta ha ","Size: this tablet has ")+
     fmtN(size.unita_questa_tavoletta)+t(" unita'; nel "," units; in the ")+pair[0]+
     t(" la tavoletta tipica ne ha "," the typical tablet has ")+fmtN(st.unita_mediane)+
     t(" (mediana su "," (median over ")+fmtN(st.tavolette_n)+t(" tavolette). E' piu' grande di ",
     " tablets). It is larger than ")+fmtN(st.piu_piccole_di_questa_n)+
     t(" tavolette su "," tablets out of ")+fmtN(st.tavolette_n)+" ("+
     fmtPct(st.piu_grande_di_pct)+t("), grande come ",", as large as ")+
     fmtN(st.grandi_come_questa_n)+t(" e piu' piccola di "," and smaller than ")+
     fmtN(st.piu_grandi_di_questa_n)+"."));});
 const rarity={assente_corpus:t("non compare nel corpus locale","does not appear in the local corpus"),
   unica_o_solo_qui:t("unica nel corpus locale o solo qui","unique in the local corpus or only here"),
   rara:t("rara","rare"),ripetuta_poco:t("ripetuta poco","repeated a few times"),
   ripetuta:t("ripetuta","repeated")};
 (c.parole||[]).forEach(w=>{
   list.appendChild(el("li",t("Parola ","Word ")+w.parola+": "+(rarity[w.rarita]||w.rarita)+
     t(". Compare ",". It appears ")+fmtN(w.occorrenze_corpus)+
     (w.occorrenze_corpus===1?t(" volta in "," time in "):t(" volte in "," times in "))+
     fmtN(w.tavolette_corpus_n)+
     (w.tavolette_corpus_n===1?t(" tavoletta su "," tablet out of "):t(" tavolette su "," tablets out of "))+
     fmtN(w.tavolette_corpus_base)+t(" del corpus ("," in the corpus (")+
     fmtPct(w.tavolette_corpus_pct)+t("), in ","), at ")+fmtN(w.siti_n)+
     (w.siti_n===1?t(" sito"," site"):t(" siti"," sites"))+
     ((w.siti&&w.siti.length)?" ("+w.siti.join(", ")+")":"")+". "+
     ((w.altre_tavolette_esempi&&w.altre_tavolette_esempi.length)?
       t("Altre tavolette, per esempio: ","Other tablets, for example: ")+
       w.altre_tavolette_esempi.join(", ")+".":
       t("Nessun'altra tavoletta nel corpus locale la contiene.",
         "No other tablet in the local corpus contains it."))+
     (w.e_parola_totale?t(" E' la parola del totale."," It is the total word."):"")));});
 (c.segni||[]).slice(0,8).forEach(sg=>{
   list.appendChild(el("li",t("Segno ","Sign ")+(sg.glifo||"")+" ("+(sg.lettura||"?")+", "+
     (sg.tipo==="sillabogramma"?t("suono","sound"):sg.tipo==="logogramma"?
       t("merce o persona","goods or person"):t("segno","sign"))+
     t("): nel corpus compare ","): in the corpus it appears ")+fmtN(sg.occorrenze_corpus)+
     t(" volte su "," times out of ")+fmtN(sg.segni_corpus_base)+
     t(" segni contati ("," counted signs (")+fmtPct(sg.quota_corpus_pct)+
     t("), in ","), in ")+fmtN(sg.tavolette_corpus_n)+t(" tavolette. Nel sito ",
     " tablets. At site ")+(base.sito||"")+": "+fmtN(sg.occorrenze_sito)+
     t(" volte su "," times out of ")+fmtN(sg.segni_sito_base)+t(" segni ("," signs (")+
     fmtPct(sg.quota_sito_pct)+t(" grezzo"," raw")+
     (sg.quota_sito_prudente_pct!=null?", "+fmtPct(sg.quota_sito_prudente_pct)+
       t(" nella vista prudente che non si fida troppo dei siti piccoli",
         " in the prudent view that does not trust small sites too much"):"")+
     ")."+(sg.sito_piccolo?t(" Sito piccolo: quota da guardare con molta cautela.",
       " Small site: treat this share with great care."):"")));});
 (c.merci_sito||[]).forEach(m=>{
   list.appendChild(el("li",t("Merce: ","Goods: ")+
     (GOODS[m.glossa]?(IT?GOODS[m.glossa][0]:GOODS[m.glossa][1]):m.glossa)+
     t(", nel sito ",", at site ")+m.sito+t(": segno presente in ",": sign present in ")+
     fmtN(m.tavolette_sito_n)+t(" tavolette su "," tablets out of ")+
     fmtN(m.tavolette_sito_base)+t(" del sito ("," at the site (")+
     fmtPct(m.tavolette_sito_pct)+"), "+fmtN(m.unita_logogramma)+
     t(" segni in tutto. Sulle "," signs in all. Over the ")+
     fmtN(m.quantita_valorizzate_n)+
     t(" quantita' con valore sicuro, il totale del sito e' ",
       " quantities with a secure value, the site total is ")+
     fracText(m.quantita_totale)+t(" e la quantita' tipica e' ",
       " and the typical quantity is ")+fracText(m.quantita_mediana)+
     t(" (mediana). Quantita' in parti mancanti: "," (median). Quantities in missing parts: ")+
     fmtN(m.lacune_dopo_n)+t("; senza quantita' accanto: ","; with no quantity beside them: ")+
     fmtN(m.quantita_assente_n)+
     t(". Il totale del sito e' parziale per difetto: le parti mancanti non vengono stimate.",
       ". The site total is partial by defect: missing parts are not estimated.")));});
 const outcomes={
   non_riportato_nel_file:t("nessuna divergenza elencata nel file di confronto per questa tavoletta: non vuol dire identica e non vuol dire assente, il file elenca solo le divergenze",
     "no divergence listed in the comparison file for this tablet: that does not mean identical and does not mean absent, the file lists only divergences"),
   length_diff:t("lunghezza diversa segnalata nel confronto","different length flagged in the comparison"),
   reading_divergence:t("lettura diversa segnalata nel confronto","different reading flagged in the comparison"),
   not_comparable:t("confronto non decidibile per le parti mancanti","comparison undecidable because of missing parts"),
   segmentation_only:t("differenza solo di segmentazione segnalata","segmentation-only difference flagged"),
   identical:t("identica nel confronto","identical in the comparison"),
   absent_in_source:t("assente in quella fonte","absent from that source")};
 if((c.altre_edizioni||[]).length)(c.altre_edizioni||[]).forEach(e=>{
   list.appendChild(el("li",t("Altra edizione ","Other edition ")+e.fonte+": "+
     (outcomes[e.esito]||e.esito||"")+(e.dettaglio?" ("+e.dettaglio+")":"")+
     t(". Quale lettura sia giusta non si decide da qui: serve la collazione.",
       ". Which reading is right cannot be decided here: collation is needed.")));});
 else list.appendChild(el("li",t(
   "Altre edizioni: questa tavoletta non e' nel corpus principale, quindi non c'e' un confronto SigLA/kaphtor pronto per lei.",
   "Other editions: this tablet is not in the main corpus, so no ready SigLA/kaphtor comparison exists for it.")));
 box.appendChild(list);
}
function checkQuestions(){
 const box=$("k3d-checks");if(!box)return;box.replaceChildren();
 const list=el("ul");
 (face().check_questions||[]).forEach(q=>list.appendChild(el("li",q)));
 box.appendChild(list);
 if(state.modified)box.appendChild(el("p",t(
   "Domande calcolate sull'ordine originale; la tua prova non cambia i controlli da fare.",
   "Questions calculated on the original order; your test does not change the checks to make.")));
}
function answerQuestion(raw){
 const q=String(raw||"").toLowerCase(),units=orderedUnits(),c=face().context||{};
 const goodsWords=[["VIN",["vino","wine"]],["GRA",["grano","grain","wheat"]],
   ["OLE",["olio","oil"]],["OLIV",["olive","olives"]],["VIR",["persona","person","people"]]];
 for(const pair of goodsWords){
   if(pair[1].some(w=>q.indexOf(w)>=0)){
     const here=units.map((u,i)=>[u,i]).filter(x=>x[0].translit===pair[0]);
     if(!here.length)return t("Su questa tavoletta non si legge il segno di ",
       "On this tablet the sign for ")+(IT?GOODS[pair[0]][0]:GOODS[pair[0]][1])+
       t(": non lo sappiamo da questa tavoletta, e non viene inventato.",
         " cannot be read: we do not know from this tablet, and nothing is invented.");
     return here.map(x=>{const near=nearbyQty(units,x[1]);
       return (IT?GOODS[pair[0]][0]:GOODS[pair[0]][1])+" ("+t("riga ","line ")+x[0].line+"): "+
       (near&&near.utype==="quantita"?t("quantita' ","quantity ")+qtyText(near):
        near&&near.utype==="lacuna"?t("quantita' in una parte mancante, non si legge",
          "quantity in a missing part, cannot be read"):
        t("nessuna quantita' scritta subito dopo","no quantity written right after it"));}).join("; ")+".";
   }
 }
 if(/significa|significato|traduc|mean|translation/.test(q))return t(
   "Non lo sappiamo: leggiamo i suoni delle parole, ma questa lingua non e' ancora tradotta. Nessun significato viene inventato.",
   "We do not know: we can read the sounds of the words, but this language is not translated yet. No meaning is invented.");
 const word=(c.parole||[]).find(w=>q.indexOf(w.parola.toLowerCase())>=0);
 if(word||/parol|word|compare|appear|dove|where/.test(q)){
   const rows=word?[word]:(c.parole||[]);
   if(!rows.length)return t("Non lo sappiamo: nessuna parola intera si legge qui.",
     "We do not know: no whole word can be read here.");
   return rows.map(w=>w.parola+t(": compare ",": appears ")+fmtN(w.occorrenze_corpus)+
     (w.occorrenze_corpus===1?t(" volta in "," time in "):t(" volte in "," times in "))+
     fmtN(w.tavolette_corpus_n)+
     (w.tavolette_corpus_n===1?t(" tavoletta su "," tablet out of "):t(" tavolette su "," tablets out of "))+
     fmtN(w.tavolette_corpus_base)+t(" del corpus (",
     " in the corpus (")+fmtPct(w.tavolette_corpus_pct)+")"+
     ((w.altre_tavolette_esempi&&w.altre_tavolette_esempi.length)?
       t("; altre tavolette, per esempio: ","; other tablets, for example: ")+
       w.altre_tavolette_esempi.join(", "):
       t("; nessun'altra tavoletta nel corpus locale","; no other tablet in the local corpus"))+".").join(" ");
 }
 if(/total|conto|somma|add/.test(q)){
   const totals=localTotals(units);
   return totals.length?totals.map(totalSentence).join(" "):
     t("Non c'e' una parola di totale ku-ro o po-to-ku-ro da verificare qui.",
       "There is no ku-ro or po-to-ku-ro total word to check here.");
 }
 if(/manc|danneggi|missing|damage|lacun/.test(q)){
   const gaps=units.filter(u=>u.utype==="lacuna");
   return gaps.length?t("Parti mancanti o danneggiate: ","Missing or damaged parts: ")+
     gaps.length+t(", alle righe ",", on lines ")+
     [...new Set(gaps.map(u=>u.line))].join(", ")+
     t(". Non sappiamo che segni ci fossero.",". We do not know what signs were there."):
     t("Nessuna parte mancante segnata nei dati di questa tavoletta.",
       "No missing part is marked in this tablet's data.");
 }
 if(/edizion|sigla|kaphtor|younger|edition/.test(q)){
   const eds=c.altre_edizioni||[];
   if(!eds.length)return t(
     "Non lo sappiamo da un confronto pronto: questa tavoletta non e' nel corpus principale, quindi non c'e' un confronto SigLA/kaphtor per lei.",
     "We do not know from a ready comparison: this tablet is not in the main corpus, so no SigLA/kaphtor comparison exists for it.");
   return eds.map(e=>e.fonte+": "+(e.riportata_nel_file?
     t("differenza segnalata nel file di confronto","difference flagged in the comparison file")+
     (e.dettaglio?" ("+e.dettaglio+")":""):
     t("nessuna divergenza elencata nel file, che non vuol dire identica ne' assente",
       "no divergence listed in the file, which does not mean identical or absent"))+".").join(" ")+
     t(" Quale lettura sia giusta si decide solo con la collazione.",
       " Which reading is right can only be decided by collation.");
 }
 if(/grand|piccol|dimens|size|large|small/.test(q)){
   const st=(c.dimensione||{}).corpus;
   if(!st)return t("Non lo sappiamo: base di confronto non disponibile.",
     "We do not know: comparison base not available.");
   return t("Questa tavoletta ha ","This tablet has ")+
     fmtN((c.dimensione||{}).unita_questa_tavoletta)+t(" unita' ed e' piu' grande di ",
     " units and is larger than ")+fmtN(st.piu_piccole_di_questa_n)+
     t(" tavolette su "," tablets out of ")+fmtN(st.tavolette_n)+" ("+
     fmtPct(st.piu_grande_di_pct)+t(") del corpus.",") of the corpus.");
 }
 return t("Non lo sappiamo rispondere da questi dati incorporati, e non viene inventato nulla. Prova una domanda predefinita, oppure chiedi di vino, grano, olio, olive, una parola scritta qui, totali, parti mancanti o altre edizioni.",
   "We cannot answer that from this embedded data, and nothing is invented. Try a preset question, or ask about wine, grain, oil, olives, a word written here, totals, missing parts or other editions.");
}
function askSetup(){
 const host=$("k3d-ask-buttons");if(!host||host.children.length)return;
 const presets=[
   [t("Quanto vino, grano o olio c'e' qui?","How much wine, grain or oil is here?"),"vino grano olio"],
   [t("Dove compaiono queste parole?","Where do these words appear?"),"dove compaiono le parole"],
   [t("I conti tornano?","Do the accounts add up?"),"totali conti"],
   [t("Cosa manca?","What is missing?"),"parti mancanti"],
   [t("Le altre edizioni leggono uguale?","Do the other editions read it the same?"),"altre edizioni SigLA kaphtor"]];
 presets.forEach(pair=>{
   const b=el("button",pair[0]);b.type="button";
   b.addEventListener("click",()=>{
     $("k3d-ask-answer").replaceChildren(el("p",answerQuestion(pair[1])));});
   host.appendChild(b);});
 const run=()=>{$("k3d-ask-answer").replaceChildren(
   el("p",answerQuestion($("k3d-ask-input").value)));};
 $("k3d-ask-button").addEventListener("click",run);
 $("k3d-ask-input").addEventListener("keydown",e=>{if(e.key==="Enter")run();});
}
function contextHypotheses(){
 const box=$("k3d-context-hypotheses");if(!box)return;box.replaceChildren();
 const data=(face().context_hypotheses||{}).ipotesi||[];
 if(!data.length){box.appendChild(el("p",L.no_context_hypothesis));return;}
 const list=el("ul");data.forEach(h=>list.appendChild(el("li",h.frase)));
 box.appendChild(list);
}
function hypotheses(){
 const box=$("k3d-hypotheses");box.replaceChildren();const f=face();let any=false;
 localTotals(orderedUnits()).forEach(x=>{
   if(!x.delta||x.grand||x.delta[0]===0n)return;any=true;
   box.appendChild(el("p",(x.delta[0]>0n&&x.gapsBefore>0?L.reconstruction:L.discrepancy)+
     ": "+totalSentence(x)+t(" Solidita': ipotesi compatibile ma non provata, livello (b).",
       " Strength: compatible but not proven hypothesis, level (b).")));
 });
 (f.similar_candidates||[]).forEach(r=>{any=true;
   box.appendChild(el("p",L.similar_candidate+": "+r.candidato+
     t(" somiglia a "," resembles ")+r.espressione_modello+". "+
     (r.lettura_semplice||t("Da verificare a mano.","To check by hand."))+
     t(" Solidita': candidato compatibile ma non provato, livello (b); possibili falsi positivi segnalati dalla cautela.",
       " Strength: compatible but not proven candidate, level (b); possible false positives are flagged by the caution.")));
 });
 if(!any)box.appendChild(el("p",L.no_hypothesis));
}
function provenanceText(){
 const f=face();
 if(f.tablet.source)return f.tablet.source;
 if(f.tablet.provenance==="testo_incollato")return t("file fornito dall'utente","file supplied by the user");
 if(f.tablet.provenance==="corpus_lineara_xyz")return "lineara.xyz";
 return f.tablet.provenance||L.not_known;
}
function estimateSentence(sign,knownType){
 const e=sign&&sign.estimate;
 if(!e||!e.type||e.type===knownType)return null;
 if(e.origin&&String(e.origin).indexOf("deterministica")===0)return null;
 const pct=e.probability==null?null:Math.round(Number(e.probability)*100);
 return t("Guardando solo i segni vicini, il programma pensa che potrebbe anche essere: ",
   "Looking only at the neighbouring signs, the program thinks it could also be: ")+
   typeLabel(e.type).toLowerCase()+
   (pct==null?"":t(", circa ",", about ")+pct+t(" volte su 100"," times out of 100"))+
   t(". E' una stima, non una certezza: il tipo noto dai dati resta quello detto sopra.",
     ". It is an estimate, not a certainty: the type known from the data remains the one stated above.");
}
function completeData(unit,sign){
 const box=$("k3d-complete");if(!box)return;box.replaceChildren();
 const rows=[];
 if(sign&&sign.sign_id)rows.push(L.sign_code+": "+sign.sign_id);
 if(unit.sign_ids)rows.push(t("Codici dell'unita': ","Unit codes: ")+unit.sign_ids);
 rows.push(t("Tipo noto dai dati: ","Type known from the data: ")+
   typeLabel((sign&&sign.known_type)||unit.utype));
 if(sign&&sign.estimate&&sign.estimate.type)rows.push(L.estimate+": "+
   typeLabel(sign.estimate.type)+" ("+L.probability+" "+
   sign.estimate.probability+"). "+(sign.estimate.origin||""));
 rows.push(t("Posizione nei dati: riga ","Position in the data: line ")+unit.line+
   ", "+t("unita' ","unit ")+(unit.seq==null?L.not_known:unit.seq)+".");
 rows.push(L.provenance+": "+provenanceText()+".");
 rows.forEach(r=>box.appendChild(el("p",r)));
}
function detail(unit,sign){
 const units=orderedUnits(),pos=units.indexOf(unit);
 const parts=[];let knownType=(sign&&sign.known_type)||unit.utype;
 const reading=sign&&sign.reading;
 if(isTotal(unit)){
   parts.push(t("Questa e' la parola del totale, ","This is the total word, ")+
     unit.translit+t(", alla riga ",", on line ")+unit.line+
     t(". I segni sono suoni: ",". The signs are sounds: ")+
     (unit.signs||[]).map(s=>s.reading||L.not_known).join("-")+
     t(". Tipo di segno: sillabogramma, cioe' segno di suono.",
       ". Sign type: syllabogram, that is, a sound sign."));
   const x=localTotals(units).find(y=>y.unit===unit);
   if(x)parts.push(totalSentence(x));
 }else if(unit.utype==="parola"||knownType==="sillabogramma"){
   if(reading&&reading.charAt(0)==="*")parts.push(t(
     "Questo e' un suono che non conosciamo ancora: per comodita' viene scritto ",
     "This is a sound we do not know yet: for convenience it is written ")+reading+
     t(". Fa parte della parola ",". It is part of the word ")+unit.translit+
     t(" alla riga "," on line ")+unit.line+".");
   else parts.push(t("Questo e' un suono: si legge ","This is a sound: it reads ")+
     "\u00ab"+(reading||unit.translit||L.not_known)+"\u00bb"+
     (unit.utype==="parola"?t(". Fa parte della parola ",". It is part of the word ")+
       unit.translit:t(". Sta da solo"))+
     t(" alla riga "," on line ")+unit.line+".");
   parts.push(t("Tipo di segno: sillabogramma, cioe' un segno per un suono. Leggere i suoni non e' ancora tradurre la parola.",
     "Sign type: syllabogram, that is, a sign for a sound. Reading the sounds is not yet translating the word."));
 }else if(unit.utype==="logogramma"){
   const gname=goodsName(unit);
   parts.push(gname?t("Questo segno indica ","This sign stands for ")+gname+
       t(", alla riga ",", on line ")+unit.line+"."
     :t("Questo segno indica una merce o una persona, alla riga ",
       "This sign stands for goods or a person, on line ")+unit.line+
       t(". Il nome convenzionale e' ",". Its conventional name is ")+
       (unit.translit||L.not_known)+t(", ma il significato preciso non e' sicuro.",
       ", but the exact meaning is not secure."));
   const near=nearbyQty(units,pos);
   if(near&&near.utype==="quantita")parts.push(t("La quantita' scritta accanto e' ",
     "The quantity written beside it is ")+qtyText(near)+".");
   else if(near&&near.utype==="lacuna")parts.push(t(
     "La quantita' accanto sta in una parte mancante, quindi non si legge.",
     "The quantity beside it is in a missing part, so it cannot be read."));
   else parts.push(t("Accanto non c'e' una quantita' scritta subito dopo.",
     "There is no quantity written right after it."));
   parts.push(t("Tipo di segno: logogramma, cioe' un segno per una cosa, non per un suono.",
     "Sign type: logogram, that is, a sign for a thing, not for a sound."));
 }else if(unit.utype==="quantita"){
   const prev=pos>0?units[pos-1]:null;
   parts.push(t("Questa e' una quantita': ","This is a quantity: ")+qtyText(unit)+
     t(", alla riga ",", on line ")+unit.line+"."+
     (prev&&prev.utype==="parola"?t(" Segue la parola "," It follows the word ")+
       prev.translit+".":"")+
     (prev&&prev.utype==="logogramma"?t(" Segue il segno di "," It follows the sign for ")+
       (goodsName(prev)||prev.translit)+".":""));
   parts.push(t("Tipo di segno: numero o parte di quantita', scritto con i segni numerici dell'epoca.",
     "Sign type: number or part of a quantity, written with the numeral signs of the time."));
 }else if(unit.utype==="lacuna"){
   parts.push(t("Qui manca un pezzo della tavoletta, alla riga ",
     "A piece of the tablet is missing here, on line ")+unit.line+
     t(". Non sappiamo che segni ci fossero: parole e somme vicine possono essere incomplete.",
       ". We do not know what signs were there: nearby words and sums may be incomplete."));
   parts.push(t("Tipo: parte mancante o danneggiata. Non viene inventato nessun segno al suo posto.",
     "Type: missing or damaged part. No sign is invented in its place."));
 }else if(unit.utype==="divisore"){
   parts.push(t("Questo e' un separatore, alla riga ","This is a separator, on line ")+
     unit.line+t(": divide una voce dall'altra, come una virgola in un elenco.",
       ": it divides one entry from the next, like a comma in a list."));
   parts.push(t("Tipo di segno: separatore.","Sign type: separator."));
 }else{
   parts.push(t("Questo segno sta alla riga ","This sign is on line ")+unit.line+
     t(" e si legge "," and reads ")+(unit.translit||L.not_known)+".");
   parts.push(t("Tipo di segno: ","Sign type: ")+typeLabel(knownType)+".");
 }
 const est=estimateSentence(sign,knownType);
 if(est)parts.push(est);
 parts.push(t("Da dove viene il dato: ","Where the data comes from: ")+provenanceText()+".");
 if(state.modified)parts.push(t(
   "Stai guardando il tuo ordine di prova: l'analisi e' rifatta su questo ordine, l'originale non e' cambiato.",
   "You are looking at your test order: the analysis is redone on this order, the original has not changed."));
 const box=$("k3d-detail");box.replaceChildren();
 parts.forEach((p,i)=>{const node=el("p");if(i===0)node.appendChild(el("strong",p));
   else node.textContent=p;box.appendChild(node);});
 completeData(unit,sign);
}
function select(pos,signIndex){
 state.selected=pos;state.sign=signIndex||0;
 const unit=face().units[state.order[pos]];if(!unit)return;
 if(isTotal(unit))state.highlight="total";
 else if(unit.utype==="logogramma")state.highlight="goods";
 else if(unit.utype==="lacuna")state.highlight="gaps";
 render();
 detail(unit,(unit.signs||[])[state.sign]);
}
function render(){
 const f=face(),host=$("k3d-clay");host.replaceChildren();
 $("k3d-tablet-title").textContent=
   ((f.tablet.display_id||f.tablet.id)+" · "+(f.tablet.site||""));
 $("k3d-provenance").textContent=provenanceText();
 $("k3d-verification").textContent=f.tablet.verification||L.not_known;
 const lines={};
 state.order.forEach((ui,pos)=>{const u=f.units[ui];
   (lines[u.line]=lines[u.line]||[]).push([ui,pos]);});
 Object.keys(lines).sort((a,b)=>a-b).forEach(ln=>{
   const row=el("div",null,"k3d-line");
   row.appendChild(el("span",L.line+" "+ln,"k3d-line-label"));
   lines[ln].forEach(pair=>{
     const ui=pair[0],pos=pair[1],u=f.units[ui];
     const wrap=el("div",null,"k3d-unit"+(u.utype==="lacuna"?" gap":""));
     wrap.dataset.pos=pos;wrap.tabIndex=0;wrap.setAttribute("role","group");
     wrap.setAttribute("aria-label",typeLabel(u.utype)+": "+
       (u.translit||L.not_known));
     if(pos===state.selected)wrap.classList.add("selected");
     if(state.highlight){
       wrap.classList.toggle("highlight",kind(u)===state.highlight);
       wrap.classList.toggle("dim",kind(u)!==state.highlight);
     }
     const signs=el("div",null,"k3d-signs");
     (u.signs&&u.signs.length?u.signs:[{glyph:u.glyphs||"?"}]).forEach((s,si)=>{
       const b=el("button",s.glyph,"k3d-sign");b.type="button";
       b.setAttribute("aria-label",L.touch_sign+" "+(si+1)+", "+
         (s.reading||u.translit||L.not_known)+", "+typeLabel(s.known_type||u.utype));
       b.addEventListener("click",ev=>{ev.stopPropagation();select(pos,si);});
       signs.appendChild(b);
     });
     wrap.appendChild(signs);
     wrap.appendChild(el("span",u.translit||L.not_known,"k3d-translit"));
     const handle=el("button","⠿","k3d-handle");handle.type="button";
     handle.setAttribute("aria-label",L.drag);
     handle.addEventListener("pointerdown",ev=>startDrag(ev,pos));
     wrap.appendChild(handle);
     wrap.addEventListener("click",()=>select(pos,0));
     wrap.addEventListener("keydown",ev=>{
       if(ev.key==="ArrowLeft"){ev.preventDefault();move(-1,pos);}
       if(ev.key==="ArrowRight"){ev.preventDefault();move(1,pos);}
       if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();select(pos,0);}
     });
     row.appendChild(wrap);
   });
   host.appendChild(row);
 });
 apply();analysis();lineStory();corpusComparisons();checkQuestions();askSetup();contextHypotheses();hypotheses();
}
function setModified(){state.modified=true;$("k3d-banner").hidden=false;}
function move(dir,pos){
 const p=(pos==null?state.selected:pos);if(p<0)return;const q=p+dir;
 if(q<0||q>=state.order.length)return;
 const tmp=state.order[p];state.order[p]=state.order[q];state.order[q]=tmp;
 state.selected=q;setModified();render();
 const u=face().units[state.order[q]];detail(u,(u.signs||[])[0]);
}
function restore(){
 state.order=face().units.map((_,i)=>i);state.modified=false;
 state.highlight=null;state.selected=-1;$("k3d-banner").hidden=true;render();
}
function startDrag(ev,pos){
 ev.preventDefault();state.selected=pos;
 const onMove=e=>{
   const t=document.elementFromPoint(e.clientX,e.clientY);
   const w=t&&t.closest?t.closest(".k3d-unit"):null;if(!w)return;
   const q=Number(w.dataset.pos);
   if(q===state.selected||Number.isNaN(q))return;
   const item=state.order.splice(state.selected,1)[0];
   state.order.splice(q,0,item);state.selected=q;setModified();render();
 };
 const onUp=()=>{removeEventListener("pointermove",onMove);
   removeEventListener("pointerup",onUp);};
 addEventListener("pointermove",onMove);addEventListener("pointerup",onUp);
}
function toggle(id,kindName){
 $(id).addEventListener("click",()=>{
   state.highlight=state.highlight===kindName?null:kindName;
   ["k3d-goods","k3d-totals","k3d-gaps"].forEach(x=>
     $(x).setAttribute("aria-pressed","false"));
   $(id).setAttribute("aria-pressed",String(state.highlight===kindName));
   render();
 });
}
toggle("k3d-goods","goods");toggle("k3d-totals","total");toggle("k3d-gaps","gaps");
$("k3d-show-all").addEventListener("click",()=>{state.highlight=null;render();});
$("k3d-left").addEventListener("click",()=>move(-1));
$("k3d-right").addEventListener("click",()=>move(1));
$("k3d-rotate").addEventListener("click",()=>{
 state.rotY=Math.max(-28,Math.min(28,state.rotY+10));apply();});
$("k3d-zoom-in").addEventListener("click",()=>{
 state.zoom=Math.min(1.8,state.zoom+0.15);apply();});
$("k3d-zoom-out").addEventListener("click",()=>{
 state.zoom=Math.max(0.6,state.zoom-0.15);apply();});
$("k3d-front").addEventListener("click",()=>{
 state.rotX=0;state.rotY=0;state.zoom=1;apply();});
$("k3d-simple").addEventListener("click",()=>{
 state.simple=!state.simple;
 $("k3d-simple").setAttribute("aria-pressed",String(state.simple));
 $("k3d-wrap").classList.toggle("k3d-simple",state.simple);apply();});
$("k3d-restore").addEventListener("click",restore);
$("k3d-reset").addEventListener("click",()=>{
 restore();state.rotX=0;state.rotY=0;state.zoom=1;apply();});
function goFace(letter){
 const base=state.id.replace(/[AB]$/,"");
 const target=base+letter;
 if(base===state.id||!DATA.faces[target]){
   const box=$("k3d-detail");
   box.replaceChildren(el("p",DATA.face_note||L.no_faces));return;
 }
 state.id=target;restore();
}
$("k3d-context-button").addEventListener("click",()=>{
 const sec=$("k3d-context-section");sec.hidden=!sec.hidden;
 $("k3d-context-button").setAttribute("aria-pressed",String(!sec.hidden));
 if(!sec.hidden)sec.scrollIntoView({behavior:"smooth",block:"start"});});
$("k3d-face-a").addEventListener("click",()=>goFace("A"));
$("k3d-face-b").addEventListener("click",()=>goFace("B"));
if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches){
 state.simple=true;$("k3d-simple").setAttribute("aria-pressed","true");
 $("k3d-wrap").classList.add("k3d-simple");
}
(function(){
 const wrap=$("k3d-wrap");let drag=null;const pts=new Map();let pinch=0;
 wrap.addEventListener("pointerdown",e=>{
   pts.set(e.pointerId,[e.clientX,e.clientY]);
   if(e.target.closest(".k3d-unit")||e.target.closest("button"))return;
   drag=[e.clientX,e.clientY,state.rotX,state.rotY];
 });
 wrap.addEventListener("pointermove",e=>{
   if(pts.has(e.pointerId))pts.set(e.pointerId,[e.clientX,e.clientY]);
   if(pts.size===2){
     const a=Array.from(pts.values());
     const d=Math.hypot(a[0][0]-a[1][0],a[0][1]-a[1][1]);
     if(pinch)state.zoom=Math.max(0.6,Math.min(1.8,state.zoom*d/pinch));
     pinch=d;apply();return;
   }
   if(!drag)return;
   state.rotY=Math.max(-28,Math.min(28,drag[3]+(e.clientX-drag[0])/8));
   state.rotX=Math.max(-18,Math.min(18,drag[2]-(e.clientY-drag[1])/10));
   apply();
 });
 const end=e=>{pts.delete(e.pointerId);if(pts.size<2)pinch=0;drag=null;};
 wrap.addEventListener("pointerup",end);
 wrap.addEventListener("pointercancel",end);
})();
state.order=face().units.map((_,i)=>i);
render();
})();
</script>
"""
    fragment = f"<style>{style}</style>{body}{script}"
    if not standalone:
        return fragment
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{lang}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(title)}</title></head><body>{fragment}</body></html>\n"
    )


def tablet_3d_html(db, tablet_id: str, lang: str = "it",
                   analysis: Optional[dict] = None) -> Optional[str]:
    """HTML autonomo della tavoletta interattiva, o None se assente."""
    data = build_tablet_3d_data(db, tablet_id, analysis=analysis, lang=lang)
    if data is None:
        return None
    return render_tablet_3d_html(data, standalone=True)


def show_tablet_3d(db, tablet_id: str, lang: str = "it"):
    """Mostra la tavoletta interattiva in un notebook.

    In Jupyter/Colab restituisce un riquadro HTML con la pagina autonoma
    incorporata. Se IPython non e' disponibile, restituisce l'HTML come
    testo, cosi' il codice non si rompe e i dati restano leggibili.
    """
    page = tablet_3d_html(db, tablet_id, lang=lang)
    if page is None:
        raise KeyError(f"Tavoletta non trovata nel database locale: {tablet_id}")
    iframe = (
        '<iframe title="Knossos Algorithm interactive tablet" '
        'style="width:100%;height:920px;border:1px solid #cbb28c;'
        'border-radius:16px;background:#fffaf0" '
        f'srcdoc="{html.escape(page, quote=True)}"></iframe>'
    )
    try:
        from IPython.display import HTML
    except Exception:
        return iframe
    return HTML(iframe)


if __name__ == "__main__":
    print("tablet_3d: usa knossos analyze HT13 --3d oppure show_tablet_3d(db, 'HT13')")
