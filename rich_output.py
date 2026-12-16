#!/usr/bin/env python3
"""Risposte piu' ricche in parole semplici, con confronti onesti.

Fase 1: racconto della singola tavoletta riga per riga.
Fase 2: confronti con tutto il corpus locale, sempre con denominatore.

Regole: dati certi, calcoli e ipotesi restano separati. Nessuna
traduzione inventata. Le percentuali sono sempre accompagnate dalla
base, per esempio "26 tavolette su 1.103". Il codice tecnico del
segno resta solo nei dati completi chiusi della pagina interattiva.
"""
from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from fractions import Fraction
from typing import Optional

GOODS = {
    "VIN": {"it": "il vino", "en": "wine"},
    "GRA": {"it": "il grano", "en": "grain"},
    "OLE": {"it": "l'olio", "en": "oil"},
    "OLIV": {"it": "le olive", "en": "olives"},
    "VIR": {"it": "una persona", "en": "a person"},
}

# Alpha Empirical Bayes segni stimato sul corpus completo
# (esperimento 2026-12-11): usato solo come vista prudente dichiarata,
# e solo quando il corpus locale e' quello completo.
EB_ALPHA_SIGNS = 316.2278


def _pct(part: float, whole: float) -> Optional[float]:
    if not whole:
        return None
    return round(100.0 * part / whole, 1)


def _fmt_pct(value: Optional[float], lang: str = "it") -> str:
    if value is None:
        return "non calcolabile" if lang == "it" else "not calculable"
    text = f"{value:.1f}"
    if lang == "it":
        text = text.replace(".", ",")
    return text + "%"


def _fmt_num(value, lang: str = "it") -> str:
    if value is None:
        return "non noto" if lang == "it" else "not known"
    if isinstance(value, float):
        if value == int(value):
            return _fmt_num(int(value), lang)
        text = f"{value:.1f}"
        return text.replace(".", ",") if lang == "it" else text
    text = f"{int(value):,}"
    return text.replace(",", ".") if lang == "it" else text


def _frac_text(value, lang: str = "it") -> str:
    if value is None:
        return "non nota" if lang == "it" else "not known"
    try:
        frac = Fraction(str(value))
    except Exception:
        return str(value)
    if frac.denominator == 1:
        return str(frac.numerator)
    whole, rem = divmod(abs(frac.numerator), frac.denominator)
    sign = "-" if frac.numerator < 0 else ""
    if whole:
        joiner = " e " if lang == "it" else " and "
        return f"{sign}{whole}{joiner}{rem}/{frac.denominator} ({value})"
    return f"{sign}{rem}/{frac.denominator}"


def corpus_context(db, tablet_id: str, units: list, tokens: list) -> dict:
    """Confronti compatti con il corpus locale, pronti da incorporare.

    Solo tavolette del corpus principale fanno da base di confronto:
    tavolette importate dall'utente e prove inventate non entrano nei
    denominatori. Se il corpus locale e' piccolo o assente, viene
    dichiarato e i confronti restano prudenti.
    """
    from database import PROV_CORPUS, normalize_key

    key = normalize_key(tablet_id)
    tablet = db.get_tablet(key) or {}
    site = tablet.get("site")
    con = db.con

    corpus_ids = [r[0] for r in con.execute(
        "SELECT id FROM tablets WHERE provenance=?", (PROV_CORPUS,))]
    corpus_set = set(corpus_ids)
    n_corpus = len(corpus_ids)
    site_ids = [r[0] for r in con.execute(
        "SELECT id FROM tablets WHERE provenance=? AND site=?",
        (PROV_CORPUS, site))] if site else []
    n_site = len(site_ids)
    n_units_corpus = con.execute(
        "SELECT COUNT(*) FROM units u JOIN tablets t ON t.id=u.tablet_id "
        "WHERE t.provenance=?", (PROV_CORPUS,)).fetchone()[0]
    n_tokens_corpus = con.execute(
        "SELECT COUNT(*) FROM tokens k JOIN tablets t ON t.id=k.tablet_id "
        "WHERE t.provenance=?", (PROV_CORPUS,)).fetchone()[0]
    n_sites = con.execute(
        "SELECT COUNT(DISTINCT site) FROM tablets WHERE provenance=?",
        (PROV_CORPUS,)).fetchone()[0]

    # --- dimensione: unita' per tavoletta, corpus e sito
    def size_stats(ids):
        if not ids:
            return None
        counts = [r[0] for r in con.execute(
            "SELECT COUNT(u.seq) FROM tablets t LEFT JOIN units u "
            "ON u.tablet_id=t.id WHERE t.provenance=? "
            + ("AND t.site=? " if ids is site_ids else "")
            + "GROUP BY t.id",
            (PROV_CORPUS, site) if ids is site_ids else (PROV_CORPUS,))]
        mine = len(units)
        smaller = sum(1 for c in counts if c < mine)
        equal = sum(1 for c in counts if c == mine)
        return {
            "tavolette_n": len(counts),
            "unita_mediane": statistics.median(counts),
            "unita_minime": min(counts),
            "unita_massime": max(counts),
            "piu_piccole_di_questa_n": smaller,
            "grandi_come_questa_n": equal,
            "piu_grandi_di_questa_n": len(counts) - smaller - equal,
            "piu_grande_di_pct": _pct(smaller, len(counts)),
        }

    size = {
        "unita_questa_tavoletta": len(units),
        "corpus": size_stats(corpus_ids),
        "sito": size_stats(site_ids) if n_site else None,
    }

    # --- parole: dove altro compaiono, nel solo corpus
    words = []
    seen_words = []
    for unit in units:
        if unit.get("utype") == "parola" and unit.get("translit"):
            if unit["translit"] not in seen_words:
                seen_words.append(unit["translit"])
    for word in seen_words:
        rows = con.execute(
            "SELECT u.tablet_id, t.site FROM units u "
            "JOIN tablets t ON t.id=u.tablet_id "
            "WHERE t.provenance=? AND u.utype='parola' AND u.translit=?",
            (PROV_CORPUS, word)).fetchall()
        tabs = sorted({r[0] for r in rows})
        sites = sorted({r[1] for r in rows if r[1]})
        others = [t for t in tabs if t != key][:5]
        if len(tabs) == 0:
            rarity = "assente_corpus"
        elif len(tabs) == 1:
            rarity = "unica_o_solo_qui"
        elif len(tabs) <= 3:
            rarity = "rara"
        elif len(tabs) <= 10:
            rarity = "ripetuta_poco"
        else:
            rarity = "ripetuta"
        words.append({
            "parola": word,
            "occorrenze_corpus": len(rows),
            "tavolette_corpus_n": len(tabs),
            "tavolette_corpus_base": n_corpus,
            "tavolette_corpus_pct": _pct(len(tabs), n_corpus),
            "siti_n": len(sites),
            "siti": sites[:8],
            "altre_tavolette_esempi": others,
            "rarita": rarity,
            "e_parola_totale": word in ("ku-ro", "po-to-ku-ro"),
        })

    # --- segni: distribuzione sito contro corpus, vista prudente
    _sign_base_cache = {}
    def sign_base(ttype, site_only=False):
        # Stessa base per ogni segno dello stesso tipo: conteggio identico,
        # query eseguita una sola volta per (tipo, ambito).
        key = (ttype, site_only)
        if key in _sign_base_cache:
            return _sign_base_cache[key]
        sql = ("SELECT COUNT(*) FROM tokens k JOIN tablets t ON t.id=k.tablet_id "
               "WHERE t.provenance=? AND k.sign_id IS NOT NULL AND k.sign_id<>'' "
               "AND k.ttype=?")
        args = [PROV_CORPUS, ttype]
        if site_only:
            if not site:
                _sign_base_cache[key] = 0
                return 0
            sql += " AND t.site=?"
            args.append(site)
        value = con.execute(sql, args).fetchone()[0]
        _sign_base_cache[key] = value
        return value
    full_corpus = n_corpus >= 1000
    signs = []
    seen_signs = {}
    unit_by_seq = {u.get("seq"): u for u in units}
    for token in tokens:
        sid = token.get("sign_id")
        if not sid or sid in seen_signs:
            continue
        if token.get("ttype") not in ("sillabogramma", "logogramma",
                                      "segno_isolato", "sigla_acrofonica"):
            continue
        unit = unit_by_seq.get(token.get("unit_seq")) or {}
        reading = None
        translit = unit.get("translit")
        if translit and translit != "[...]":
            parts = translit.split("-")
            pos = token.get("pos_in_unit") or 0
            if len(parts) == (token.get("unit_len") or len(parts)):
                reading = parts[pos] if pos < len(parts) else None
            elif len(parts) == 1:
                reading = translit
        seen_signs[sid] = {
            "lettura": reading or translit,
            "glifo": token.get("glyph"),
            "tipo": token.get("ttype"),
            "_sid": sid,
        }
    for sid, info in seen_signs.items():
        occ_corpus, tabs_corpus = con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT k.tablet_id) FROM tokens k "
            "JOIN tablets t ON t.id=k.tablet_id "
            "WHERE t.provenance=? AND k.sign_id=?",
            (PROV_CORPUS, sid)).fetchone()
        occ_site = con.execute(
            "SELECT COUNT(*) FROM tokens k JOIN tablets t ON t.id=k.tablet_id "
            "WHERE t.provenance=? AND t.site=? AND k.sign_id=?",
            (PROV_CORPUS, site, sid)).fetchone()[0] if site else 0
        sign_tokens_corpus = sign_base(info["tipo"])
        sign_tokens_site = sign_base(info["tipo"], site_only=True)
        share_corpus = (occ_corpus / sign_tokens_corpus
                        if sign_tokens_corpus else None)
        share_site = (occ_site / sign_tokens_site
                      if sign_tokens_site else None)
        prudent = None
        if (full_corpus and info["tipo"] == "sillabogramma"
                and share_corpus is not None and sign_tokens_site):
            prudent = round(100.0 * (occ_site + EB_ALPHA_SIGNS * share_corpus)
                            / (sign_tokens_site + EB_ALPHA_SIGNS), 2)
        signs.append({
            "lettura": info["lettura"],
            "glifo": info["glifo"],
            "tipo": info["tipo"],
            "occorrenze_corpus": occ_corpus,
            "tavolette_corpus_n": tabs_corpus,
            "segni_corpus_base": sign_tokens_corpus,
            "quota_corpus_pct": _pct(occ_corpus, sign_tokens_corpus),
            "occorrenze_sito": occ_site,
            "segni_sito_base": sign_tokens_site,
            "quota_sito_pct": _pct(occ_site, sign_tokens_site),
            "quota_sito_prudente_pct": prudent,
            "sito_piccolo": n_site < 10,
            "_sid": sid,
        })
    signs.sort(key=lambda s: -(s["occorrenze_corpus"] or 0))

    # --- merci: totale del sito per le merci presenti qui
    glosses = []
    for unit in units:
        if unit.get("utype") == "logogramma" and unit.get("translit"):
            if unit["translit"] not in glosses:
                glosses.append(unit["translit"])
    commodities = []
    if glosses and site and n_corpus:
        # Solo corpus principale: una tavoletta importata non deve
        # cambiare i totali del sito usati come confronto.
        rows = con.execute(
            "SELECT u.tablet_id, u.seq, u.utype, u.translit FROM units u "
            "JOIN tablets t ON t.id=u.tablet_id "
            "WHERE t.provenance=? AND t.site=? ORDER BY u.tablet_id, u.seq",
            (PROV_CORPUS, site)).fetchall()
        by_tablet = defaultdict(list)
        for tid, seq, utype, translit in rows:
            by_tablet[tid].append({"seq": seq, "utype": utype,
                                   "translit": translit})
        for gloss in glosses:
            if gloss not in GOODS:
                continue
            tabs_with, logo_n, values = set(), 0, []
            lacuna_n = absent_n = unvalued_n = 0
            for tid, us in by_tablet.items():
                for i, unit in enumerate(us):
                    if unit["utype"] != "logogramma" or unit["translit"] != gloss:
                        continue
                    tabs_with.add(tid)
                    logo_n += 1
                    following = None
                    for nxt in us[i + 1:]:
                        if nxt["utype"] == "divisore":
                            continue
                        following = nxt
                        break
                    if following is None:
                        absent_n += 1
                    elif following["utype"] == "lacuna":
                        lacuna_n += 1
                    elif following["utype"] == "quantita":
                        text = following["translit"] or ""
                        if "frazioni non valorizzate" in text:
                            unvalued_n += 1
                        else:
                            match = __import__("re").match(
                                r"^(-?\d+)(?:/(\d+))?", text)
                            if match:
                                values.append(Fraction(
                                    int(match.group(1)),
                                    int(match.group(2) or 1)))
                            else:
                                unvalued_n += 1
                    else:
                        absent_n += 1
            total = sum(values, Fraction(0)) if values else None
            median = statistics.median(values) if values else None
            commodities.append({
                "glossa": gloss,
                "sito": site,
                "tavolette_sito_n": len(tabs_with),
                "tavolette_sito_base": n_site,
                "tavolette_sito_pct": _pct(len(tabs_with), n_site),
                "unita_logogramma": logo_n,
                "quantita_valorizzate_n": len(values),
                "quantita_totale": (str(total.numerator) if total is not None
                                    and total.denominator == 1 else
                                    f"{total.numerator}/{total.denominator}"
                                    if total is not None else None),
                "quantita_mediana": (str(median.numerator) if median is not None
                                     and median.denominator == 1 else
                                     f"{median.numerator}/{median.denominator}"
                                     if median is not None else None),
                "quantita_non_valorizzate_n": unvalued_n,
                "lacune_dopo_n": lacuna_n,
                "quantita_assente_n": absent_n,
            })

    # --- altre edizioni: solo esiti, mai testi di terzi
    editions = []
    if key in corpus_set:
        try:
            from advanced_algorithms import cross_source_comparison
            result = cross_source_comparison(db, tablet_id=key)
            labels = {"kaphtor": "kaphtor", "sigla": "SigLA",
                      "younger": "Younger (parole)",
                      "younger_signs": "Younger (segni)"}
            for row in result.risultati:
                editions.append({
                    "fonte": labels.get(row.get("fonte"), row.get("fonte")),
                    "esito": row.get("esito"),
                    "dettaglio": row.get("dettaglio"),
                    "parole": row.get("parole"),
                    "riportata_nel_file": bool(row.get("riportata_nel_file")),
                })
        except Exception:
            editions = []

    return {
        "base_confronto": {
            "tavolette_corpus": n_corpus,
            "unita_corpus": n_units_corpus,
            "segni_token_corpus": n_tokens_corpus,
            "siti_corpus": n_sites,
            "sito": site,
            "tavolette_sito": n_site,
            "corpus_completo": full_corpus,
            "nota": ("Confronti solo con le tavolette del corpus principale "
                     "presenti in questo computer. Tavolette importate "
                     "dall'utente e prove inventate non entrano nelle basi."
                     if full_corpus else
                     "Attenzione: il corpus locale non sembra completo, "
                     "quindi i confronti valgono solo per i dati presenti "
                     "in questo computer."),
        },
        "dimensione": size,
        "parole": words,
        "segni": signs,
        "merci_sito": commodities,
        "altre_edizioni": editions,
    }


def line_story(units: list, lang: str = "it") -> list:
    """Racconto riga per riga, come voci di un registro."""
    by_line = defaultdict(list)
    for unit in units:
        by_line[unit.get("line")].append(unit)
    story = []
    for line in sorted(k for k in by_line if k is not None):
        parts = []
        for unit in by_line[line]:
            translit = unit.get("translit") or "?"
            utype = unit.get("utype")
            if translit in ("ku-ro", "po-to-ku-ro"):
                parts.append(f"parola del totale {translit}" if lang == "it"
                             else f"total word {translit}")
            elif utype == "parola":
                parts.append(f"parola {translit}" if lang == "it"
                             else f"word {translit}")
            elif utype == "logogramma":
                name = GOODS.get(translit, {}).get(lang)
                if name:
                    parts.append(f"segno: {name}" if lang == "it"
                                 else f"sign for {name}")
                else:
                    parts.append(f"segno di merce o persona {translit}"
                                 if lang == "it" else
                                 f"goods or person sign {translit}")
            elif utype == "quantita":
                parts.append(f"quantita' {_frac_text(translit, lang)}"
                             if lang == "it" else
                             f"quantity {_frac_text(translit, lang)}")
            elif utype == "lacuna":
                parts.append("parte mancante" if lang == "it"
                             else "missing part")
            elif utype == "divisore":
                parts.append("separatore" if lang == "it" else "separator")
            elif utype == "segno_isolato":
                parts.append(f"segno da solo {translit}" if lang == "it"
                             else f"standalone sign {translit}")
            else:
                parts.append(f"parte non riconosciuta {translit}"
                             if lang == "it" else
                             f"unrecognised part {translit}")
        story.append({"riga": line, "racconto": ", ".join(parts)})
    return story


def check_questions(units: list, gaps: dict, similar: list,
                    context: dict, lang: str = "it") -> list:
    """Domande utili di controllo manuale, senza inventare risposte."""
    it = lang == "it"
    questions = []
    counts = Counter(u.get("utype") for u in units)
    if counts.get("lacuna"):
        questions.append(
            "Guardare le parti mancanti sulla foto o sul disegno: "
            "quanti segni potevano starci, e una quantita' mancante "
            "spiegherebbe il totale?" if it else
            "Look at the missing parts in the photo or drawing: how many "
            "signs could fit, and would a missing quantity explain the total?")
    for result in (gaps or {}).get("risultati") or []:
        if result.get("stato") not in ("esatto", "ricostruito"):
            questions.append(
                f"Ricontrollare a mano il totale {result.get('operatore')} "
                f"alla riga {result.get('riga')}: lettura dei numeri, "
                "frazioni e possibili errori di chi scriveva." if it else
                f"Recheck the {result.get('operatore')} total on line "
                f"{result.get('riga')} by hand: number readings, fractions "
                "and possible writer's errors.")
    for word in context.get("parole") or []:
        if word.get("rarita") in ("unica_o_solo_qui", "assente_corpus") and not word.get("e_parola_totale"):
            questions.append(
                f"La parola {word['parola']} non compare altrove nel corpus "
                "locale: controllare segno per segno sul GORILA." if it else
                f"The word {word['parola']} does not appear elsewhere in the "
                "local corpus: check it sign by sign in GORILA.")
    for edition in context.get("altre_edizioni") or []:
        if edition.get("riportata_nel_file"):
            questions.append(
                f"Confrontare la lettura con {edition['fonte']}: il file di "
                "confronto segnala una differenza per questa tavoletta; "
                "quale lettura sia giusta si decide solo con la collazione."
                if it else
                f"Compare the reading with {edition['fonte']}: the comparison "
                "file flags a difference for this tablet; which reading is "
                "right can only be decided by collation.")
    if similar:
        questions.append(
            "Guardare una per una le espressioni simili candidate: "
            "somiglianza vera o parola diversa?" if it else
            "Look at the similar-expression candidates one by one: true "
            "resemblance or a different word?")
    if not questions:
        questions.append(
            "Nessun controllo urgente segnalato dai dati: restano la "
            "collazione sul GORILA e il confronto con le altre edizioni."
            if it else
            "No urgent check flagged by the data: GORILA collation and "
            "comparison with the other editions remain.")
    return questions


def context_sentences(context: dict, lang: str = "it") -> list:
    """Frasi umane dei confronti corpus, denominatore sempre presente."""
    it = lang == "it"
    out = []
    base = context.get("base_confronto") or {}
    size = context.get("dimensione") or {}
    site = base.get("sito")
    out.append(
        f"Base del confronto: {_fmt_num(base.get('tavolette_corpus'), lang)} "
        f"tavolette del corpus in questo computer, "
        f"{_fmt_num(base.get('unita_corpus'), lang)} unita', "
        f"{_fmt_num(base.get('siti_corpus'), lang)} siti"
        + (f"; sito {site}: {_fmt_num(base.get('tavolette_sito'), lang)} tavolette."
           if site else ".")
        if it else
        f"Comparison base: {_fmt_num(base.get('tavolette_corpus'), lang)} "
        f"corpus tablets on this computer, "
        f"{_fmt_num(base.get('unita_corpus'), lang)} units, "
        f"{_fmt_num(base.get('siti_corpus'), lang)} sites"
        + (f"; site {site}: {_fmt_num(base.get('tavolette_sito'), lang)} tablets."
           if site else "."))
    if not base.get("corpus_completo"):
        out.append(base.get("nota") or "")
    for label, stats in (("corpus", size.get("corpus")),
                         (f"sito {site}" if site else "sito", size.get("sito"))):
        if not stats:
            continue
        out.append(
            f"Dimensione: questa tavoletta ha "
            f"{_fmt_num(size.get('unita_questa_tavoletta'), lang)} unita'; "
            f"nel {label} la tavoletta tipica ne ha "
            f"{_fmt_num(stats['unita_mediane'], lang)} (mediana su "
            f"{_fmt_num(stats['tavolette_n'], lang)} tavolette). "
            f"E' piu' grande di {_fmt_num(stats['piu_piccole_di_questa_n'], lang)} "
            f"tavolette su {_fmt_num(stats['tavolette_n'], lang)} "
            f"({_fmt_pct(stats['piu_grande_di_pct'], lang)}), grande come "
            f"{_fmt_num(stats['grandi_come_questa_n'], lang)} e piu' piccola di "
            f"{_fmt_num(stats['piu_grandi_di_questa_n'], lang)}."
            if it else
            f"Size: this tablet has "
            f"{_fmt_num(size.get('unita_questa_tavoletta'), lang)} units; "
            f"in the {label} the typical tablet has "
            f"{_fmt_num(stats['unita_mediane'], lang)} (median over "
            f"{_fmt_num(stats['tavolette_n'], lang)} tablets). "
            f"It is larger than {_fmt_num(stats['piu_piccole_di_questa_n'], lang)} "
            f"tablets out of {_fmt_num(stats['tavolette_n'], lang)} "
            f"({_fmt_pct(stats['piu_grande_di_pct'], lang)}), as large as "
            f"{_fmt_num(stats['grandi_come_questa_n'], lang)} and smaller than "
            f"{_fmt_num(stats['piu_grandi_di_questa_n'], lang)}.")
    rarity_it = {"assente_corpus": "non compare nel corpus locale",
                 "unica_o_solo_qui": "unica nel corpus locale o solo qui",
                 "rara": "rara", "ripetuta_poco": "ripetuta poco",
                 "ripetuta": "ripetuta"}
    rarity_en = {"assente_corpus": "does not appear in the local corpus",
                 "unica_o_solo_qui": "unique in the local corpus or only here",
                 "rara": "rare", "ripetuta_poco": "repeated a few times",
                 "ripetuta": "repeated"}
    for word in context.get("parole") or []:
        rarity = (rarity_it if it else rarity_en).get(word["rarita"], word["rarita"])
        others = word.get("altre_tavolette_esempi") or []
        out.append(
            f"Parola {word['parola']}: {rarity}. Compare "
            f"{_fmt_num(word['occorrenze_corpus'], lang)} "
            f"{'volta' if word['occorrenze_corpus'] == 1 else 'volte'} in "
            f"{_fmt_num(word['tavolette_corpus_n'], lang)} "
            f"{'tavoletta' if word['tavolette_corpus_n'] == 1 else 'tavolette'} su "
            f"{_fmt_num(word['tavolette_corpus_base'], lang)} del corpus "
            f"({_fmt_pct(word['tavolette_corpus_pct'], lang)}), in "
            f"{_fmt_num(word['siti_n'], lang)} "
            f"{'sito' if word['siti_n'] == 1 else 'siti'}"
            + (f" ({', '.join(word['siti'])})." if word.get("siti") else ".")
            + (f" Altre tavolette, per esempio: {', '.join(others)}."
               if others else " Nessun'altra tavoletta nel corpus locale la contiene.")
            + (" E' la parola del totale." if word.get("e_parola_totale") else "")
            if it else
            f"Word {word['parola']}: {rarity}. It appears "
            f"{_fmt_num(word['occorrenze_corpus'], lang)} times in "
            f"{_fmt_num(word['tavolette_corpus_n'], lang)} tablets out of "
            f"{_fmt_num(word['tavolette_corpus_base'], lang)} in the corpus "
            f"({_fmt_pct(word['tavolette_corpus_pct'], lang)}), at "
            f"{_fmt_num(word['siti_n'], lang)} sites"
            + (f" ({', '.join(word['siti'])})." if word.get("siti") else ".")
            + (f" Other tablets, for example: {', '.join(others)}."
               if others else " No other tablet in the local corpus contains it.")
            + (" It is the total word." if word.get("e_parola_totale") else ""))
    for sign in (context.get("segni") or [])[:8]:
        reading = sign.get("lettura") or "?"
        prudent = sign.get("quota_sito_prudente_pct")
        out.append(
            f"Segno {sign.get('glifo') or ''} ({reading}, "
            f"{'suono' if sign.get('tipo') == 'sillabogramma' else 'merce o persona' if sign.get('tipo') == 'logogramma' else 'segno'}): "
            f"nel corpus compare {_fmt_num(sign['occorrenze_corpus'], lang)} volte "
            f"su {_fmt_num(sign['segni_corpus_base'], lang)} segni contati "
            f"({_fmt_pct(sign['quota_corpus_pct'], lang)}), in "
            f"{_fmt_num(sign['tavolette_corpus_n'], lang)} tavolette. "
            f"Nel sito {site}: {_fmt_num(sign['occorrenze_sito'], lang)} volte su "
            f"{_fmt_num(sign['segni_sito_base'], lang)} segni "
            f"({_fmt_pct(sign['quota_sito_pct'], lang)} grezzo"
            + (f", {_fmt_pct(prudent, lang)} nella vista prudente che "
               "non si fida troppo dei siti piccoli" if prudent is not None else "")
            + ")."
            + (" Sito piccolo: quota da guardare con molta cautela."
               if sign.get("sito_piccolo") else "")
            if it else
            f"Sign {sign.get('glifo') or ''} ({reading}, "
            f"{'sound' if sign.get('tipo') == 'sillabogramma' else 'goods or person' if sign.get('tipo') == 'logogramma' else 'sign'}): "
            f"in the corpus it appears {_fmt_num(sign['occorrenze_corpus'], lang)} times "
            f"out of {_fmt_num(sign['segni_corpus_base'], lang)} counted signs "
            f"({_fmt_pct(sign['quota_corpus_pct'], lang)}), in "
            f"{_fmt_num(sign['tavolette_corpus_n'], lang)} tablets. "
            f"At site {site}: {_fmt_num(sign['occorrenze_sito'], lang)} times out of "
            f"{_fmt_num(sign['segni_sito_base'], lang)} signs "
            f"({_fmt_pct(sign['quota_sito_pct'], lang)} raw"
            + (f", {_fmt_pct(prudent, lang)} in the prudent view that does "
               "not trust small sites too much" if prudent is not None else "")
            + ")."
            + (" Small site: treat this share with great care."
               if sign.get("sito_piccolo") else ""))
    for comm in context.get("merci_sito") or []:
        name = GOODS.get(comm["glossa"], {}).get(lang, comm["glossa"])
        out.append(
            f"Merce: {name}, nel sito {comm['sito']}: segno presente in "
            f"{_fmt_num(comm['tavolette_sito_n'], lang)} tavolette su "
            f"{_fmt_num(comm['tavolette_sito_base'], lang)} del sito "
            f"({_fmt_pct(comm['tavolette_sito_pct'], lang)}), "
            f"{_fmt_num(comm['unita_logogramma'], lang)} segni in tutto. "
            f"Sulle {_fmt_num(comm['quantita_valorizzate_n'], lang)} quantita' "
            f"con valore sicuro, il totale del sito e' "
            f"{_frac_text(comm['quantita_totale'], lang)} e la quantita' "
            f"tipica e' {_frac_text(comm['quantita_mediana'], lang)} (mediana). "
            f"Quantita' in parti mancanti: {_fmt_num(comm['lacune_dopo_n'], lang)}; "
            f"senza quantita' accanto: {_fmt_num(comm['quantita_assente_n'], lang)}. "
            "Il totale del sito e' parziale per difetto: le parti mancanti "
            "non vengono stimate."
            if it else
            f"Goods: {name}, at site {comm['sito']}: sign present in "
            f"{_fmt_num(comm['tavolette_sito_n'], lang)} tablets out of "
            f"{_fmt_num(comm['tavolette_sito_base'], lang)} at the site "
            f"({_fmt_pct(comm['tavolette_sito_pct'], lang)}), "
            f"{_fmt_num(comm['unita_logogramma'], lang)} signs in all. "
            f"Over the {_fmt_num(comm['quantita_valorizzate_n'], lang)} quantities "
            f"with a secure value, the site total is "
            f"{_frac_text(comm['quantita_totale'], lang)} and the typical "
            f"quantity is {_frac_text(comm['quantita_mediana'], lang)} (median). "
            f"Quantities in missing parts: {_fmt_num(comm['lacune_dopo_n'], lang)}; "
            f"with no quantity beside them: {_fmt_num(comm['quantita_assente_n'], lang)}. "
            "The site total is partial by defect: missing parts are not estimated.")
    outcome_it = {
        "non_riportato_nel_file": "nessuna divergenza elencata nel file di confronto per questa tavoletta: non vuol dire identica e non vuol dire assente, il file elenca solo le divergenze",
        "length_diff": "lunghezza diversa segnalata nel confronto",
        "reading_divergence": "lettura diversa segnalata nel confronto",
        "not_comparable": "confronto non decidibile per le parti mancanti",
        "segmentation_only": "differenza solo di segmentazione segnalata",
        "identical": "identica nel confronto",
        "absent_in_source": "assente in quella fonte",
    }
    outcome_en = {
        "non_riportato_nel_file": "no divergence listed in the comparison file for this tablet: that does not mean identical and does not mean absent, the file lists only divergences",
        "length_diff": "different length flagged in the comparison",
        "reading_divergence": "different reading flagged in the comparison",
        "not_comparable": "comparison undecidable because of missing parts",
        "segmentation_only": "segmentation-only difference flagged",
        "identical": "identical in the comparison",
        "absent_in_source": "absent from that source",
    }
    for edition in context.get("altre_edizioni") or []:
        outcome = (outcome_it if it else outcome_en).get(
            edition.get("esito"), edition.get("esito") or "")
        detail = edition.get("dettaglio")
        out.append(
            f"Altra edizione {edition['fonte']}: {outcome}"
            + (f" ({detail})." if detail else ".")
            + " Quale lettura sia giusta non si decide da qui: serve la collazione."
            if it else
            f"Other edition {edition['fonte']}: {outcome}"
            + (f" ({detail})." if detail else ".")
            + " Which reading is right cannot be decided here: collation is needed.")
    if not context.get("altre_edizioni"):
        out.append(
            "Altre edizioni: questa tavoletta non e' nel corpus principale, "
            "quindi non c'e' un confronto SigLA/kaphtor pronto per lei."
            if it else
            "Other editions: this tablet is not in the main corpus, so no "
            "ready SigLA/kaphtor comparison exists for it.")
    return [s for s in out if s]
