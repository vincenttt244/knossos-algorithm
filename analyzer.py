#!/usr/bin/env python3
"""analyzer.py - Analizzatore MINIMO, ricostruito da Muse (2026-12-09).

NON e' l'analyzer.py originale di Claude: quel file non era tra i 7 forniti
e non e' stato ritrovato. Questa versione NON inventa le regole R4/R5/R6.

Cosa fa, con precisione:
- Dati epigrafici certi: tokenizzazione con tokenizer.py (glifi, sign_id,
  traslitterazione convenzionale, tipo di unita', riga). Nessuna interpretazione.
- Calcoli deterministici: verifica contabile con advanced_algorithms.solve_tablet_gaps
  (aritmetica esatta Fraction, Delta = T - somma). Esito mappato cosi':
    esatto -> "verificato"
    discrepanza_esatta -> "discrepante"
    ricostruito -> "ricostruito"
    sottodeterminato / incoerente / lacuna_senza_residuo / non_risolvibile -> stesso nome
- Ipotesi analitiche (modello): NON disponibili in questa versione.
  `ipotesi_analitiche_modello["regole_applicate"]` e' sempre [] e la nota
  spiega che le regole R4/R5/R6 originali richiedono analyzer.py di Claude.
  Nessuna regola viene emessa per non inventare interpretazioni linguistiche.

Interfaccia compatibile con main.py:
  Analyzer(tokenizer, corpus_frequency=None, corpus_total_tokens=0)
  .analyze(text, tablet_id="input", mode="auto", context_subtotals=None)
  -> AnalysisResult con .to_json() e .report()

Separazione calcolo / report (2026-12-11, upgrade tecnico):
  - CALCOLO: Analyzer.analyze() / Analyzer.compute() — solo dati
    epigrafici certi + calcoli deterministici; restituisce i dati puri
    (dict), senza alcuna formattazione testuale.
  - FORMATO: AnalysisResult.report() — SOLO formattazione testuale dei
    dati gia' calcolati; non calcola nulla e non aggiunge etichette o
    interpretazioni semantiche non supportate dai dati. Le etichette di
    esito ("verificato", "discrepante", ...) sono la mappa deterministica
    _ESITO/_SPIEGAZIONI di stati aritmetici, non interpretazioni linguistiche.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from advanced_algorithms import solve_tablet_gaps
from tokenizer import Tokenizer, UnitType

logger = logging.getLogger(__name__)


_ESITO = {
    "esatto": "verificato",
    "discrepanza_esatta": "discrepante",
    "ricostruito": "ricostruito",
    "sottodeterminato": "sottodeterminato",
    "incoerente": "incoerente",
    "lacuna_senza_residuo": "lacuna_senza_residuo",
    "non_risolvibile": "non_verificabile",
}

_NOTA_IPOTESI = (
    "Regole R4/R5/R6 dell'analyzer originale non disponibili in questa versione "
    "corretta: nessuna ipotesi linguistica e' stata inventata. "
    "Per riattivarle serve analyzer.py originale di Claude."
)


_SPIEGAZIONI = {
    "verificato": "Totale dichiarato e somma degli addendi visibili coincidono (Δ = 0): i conti tornano.",
    "discrepante": "Totale dichiarato e somma degli addendi visibili non coincidono (Δ ≠ 0) e non ci sono lacune numeriche: errore dello scriba, sottomisura non registrata o numerali troncati. Il motore non sceglie tra le ipotesi.",
    "ricostruito": "Un solo valore perduto: Δ e' l'unico valore che rende l'account esatto. La scomposizione in frazioni unitarie e' una rappresentazione matematica, non prova di come lo scriba lo scrisse.",
    "sottodeterminato": "Piu' valori perduti: esiste solo il vincolo sulla loro somma, non una soluzione unica.",
    "incoerente": "Δ < 0: gli addendi visibili superano gia' il totale; nessun valore non negativo chiude l'account.",
    "lacuna_senza_residuo": "Δ = 0: la voce perduta varrebbe 0; la lacuna riguarda altro (es. il nome) o il totale non la include.",
    "non_verificabile": "Totale non verificabile con i dati disponibili (frazioni non valorizzate o nessun addendo): nessun valore e' stato inventato.",
}


class AnalysisResult:
    def __init__(self, data: Dict[str, Any]):
        self._data = data

    def to_json(self) -> str:
        return json.dumps(self._data, ensure_ascii=False)

    def to_dict(self) -> Dict[str, Any]:
        return self._data

    def report(self) -> str:
        """SOLO formattazione: rende in testo i dati gia' calcolati da
        Analyzer.analyze/compute. Non calcola nulla, non aggiunge etichette
        o interpretazioni oltre a quelle gia' presenti nei dati."""
        d = self._data
        righe = [f"Analisi: {d.get('tablet_id', '')}", ""]
        righe.append("Dati epigrafici certi:")
        for u in d.get("dati_epigrafici_certi", []):
            righe.append(f"  r{u.get('riga')}: {u.get('translit')} [{u.get('tipo')}]")
        righe.append("")
        righe.append("Calcoli deterministici:")
        for c in d.get("calcoli_deterministici", []):
            righe.append(
                f"  {c.get('operatore')} r{c.get('riga')}: esito={c.get('esito')}, "
                f"totale={c.get('totale_dichiarato')}, somma={c.get('somma_calcolata')}, delta={c.get('delta')}"
            )
            if c.get("spiegazione"):
                righe.append(f"    -> {c.get('spiegazione')}")
        righe.append("")
        righe.append("Ipotesi analitiche (modello): NON disponibili in questa versione corretta.")
        righe.append(_NOTA_IPOTESI)
        if d.get("avvisi"):
            righe.append("")
            righe.append("Avvisi:")
            for w in d["avvisi"]:
                righe.append(f"  - {w}")
        return "\n".join(righe)


class Analyzer:
    def __init__(self, tokenizer: Tokenizer, corpus_frequency=None, corpus_total_tokens: int = 0):
        self.tk = tokenizer
        self.corpus_frequency = corpus_frequency or {}
        self.corpus_total_tokens = corpus_total_tokens

    def compute(self, text: str, tablet_id: str = "input", mode: str = "auto",
                context_subtotals: Optional[Dict[str, object]] = None) -> Dict[str, Any]:
        """Fase di CALCOLO (pura): dati epigrafici + calcoli deterministici.
        Restituisce i dati puri (dict), senza formattazione. Identico ai
        dati di analyze(), che restituisce lo stesso contenuto avvolto in
        AnalysisResult per il report."""
        return self.analyze(text, tablet_id=tablet_id, mode=mode,
                            context_subtotals=context_subtotals).to_dict()

    def analyze(self, text: str, tablet_id: str = "input", mode: str = "auto",
                context_subtotals: Optional[Dict[str, object]] = None) -> AnalysisResult:
        """Calcolo + avvolgimento in AnalysisResult. La formattazione
        testuale e' SOLO in AnalysisResult.report()."""
        ins = self.tk.parse(text, mode)
        dati: List[Dict[str, Any]] = []
        for u in ins.units:
            sids = u.sign_ids if isinstance(u.sign_ids, (list, tuple)) else (u.sign_ids.split() if u.sign_ids else [])
            dati.append({
                "translit": u.translit, "glifi": u.glyphs, "tipo": u.utype.value,
                "riga": u.line, "segni": list(sids),
                # completo a livello tokenizer: tutti i token hanno un sign_id (un segno
                # ignoto resta con sign_id None o glifo UNMAPPED nel tokenizer)
                "completo": bool(all(t.sign_id for t in u.tokens)),
                "in_intestazione": bool(u.line == 1),
            })
        # Calcoli deterministici via solve_tablet_gaps (stesso testo, stesso contesto)
        try:
            sol = solve_tablet_gaps(text=text, context_subtotals=context_subtotals)
            calcoli: List[Dict[str, Any]] = []
            for r in sol.risultati:
                esito = _ESITO.get(r.get("stato", ""), r.get("stato"))
                calcoli.append({
                    "operatore": r.get("operatore"), "riga": r.get("riga"),
                    "totale_dichiarato": r.get("totale_dichiarato_T"),
                    "somma_calcolata": r.get("somma_addendi"),
                    "delta": r.get("delta"),
                    "residuo": r.get("delta"),
                    "esito": esito,
                    "spiegazione": _SPIEGAZIONI.get(esito, "Esito del calcolo deterministico (vedi stato_originale)."),
                    "stato_originale": r.get("stato"),
                    "valore_ricostruito": r.get("valore_ricostruito"),
                    "motivo": r.get("motivo"),
                })
            avvisi_sol = list(sol.avvisi)
        except (KeyError, ValueError, TypeError, ZeroDivisionError, AttributeError) as e:
            # solve_tablet_gaps puo' sollevare solo questi tipi (tavoletta
            # assente, testo non valido, divisione per zero in Fraction):
            # l'errore e' riportato in avvisi, non inghiottito.
            logger.debug("Analyzer: calcolo deterministico non eseguibile (%s: %s)", type(e).__name__, e)
            calcoli = []
            avvisi_sol = [f"calcolo deterministico non eseguibile: {e}"]

        avvisi: List[str] = list(ins.warnings) + avvisi_sol
        if any(u.utype == UnitType.LACUNA for u in ins.units):
            avvisi.append("lacune presenti: le somme potrebbero non essere affidabili (lacune adiacenti a numerali o voci perdute).")
        # legacy_aliases: registra in avvisi che l'alias e' stato usato, senza inventare regole
        # (il tokenizer segnala gia' alias_forzato nei flag; qui non aggiungiamo altro)

        data: Dict[str, Any] = {
            "tablet_id": tablet_id,
            "dati_epigrafici_certi": dati,
            "calcoli_deterministici": calcoli,
            "ipotesi_analitiche_modello": {
                "regole_applicate": [],
                "disponibile": False,
                "nota": _NOTA_IPOTESI,
            },
            "avvisi": avvisi,
            "versione_analyzer": "minimo-2026-12-09 (regole R4/R5/R6 non disponibili)",
        }
        return AnalysisResult(data)


if __name__ == "__main__":
    tk = Tokenizer()
    an = Analyzer(tk)
    res = an.analyze("da-ta-ru VIN 5\nke-ra-mi VIN [...]\npa-ta-ne VIN 3\nku-ro VIN 10", "TEST")
    print(res.report())
