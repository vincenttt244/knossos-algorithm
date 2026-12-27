"""algorithms.common - Convenzione epistemica, diagnostica standard e caricamento corpus condivisi."""
from __future__ import annotations

import logging
from types import MappingProxyType
from functools import cached_property
from knossos_contracts import CorpusScope

import sqlite3
from collections import defaultdict
from dataclasses import asdict
from dataclasses import dataclass
from dataclasses import field
from fractions import Fraction
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from database import Database
from database import PROV_PASTED
from database import PROV_SYNTHETIC
from database import PROV_USER_SEED
logger = logging.getLogger(__name__)


# Convenzione interna descrittiva (NON un test statistico): il campo
# storico 'statistically_significant' vale True se n >= SIGNIFICANCE_N.
# Nessun p-value, intervallo di confidenza o verifica di ipotesi e'
# calcolato: e' solo una soglia di campione dichiarata (vedi ev()).
SIGNIFICANCE_N = 10
SIGNIFICANCE_NOTE = ("convenzione interna descrittiva: statistically_significant = "
                     "(campione_n >= 10); non e' un test statistico "
                     "(nessun p-value o intervallo di confidenza)")


ENTROPY_THRESHOLD = 1.5


# Frazioni egee — stati (verifica 2026-12-09, fonti in README_FIX.md):
# - "consensus": J=1/2, E=1/4, F=1/8. Consenso pre-Corazza, confermato da
#   Corazza et al. 2021 (JAS 125, 105214). JE=3/4 e' la COMBINAZIONE J+E
#   (Unicode A732 JE "three quarters", U+10755; Corazza Tab. 9, 24 att.):
#   JE NON vale 1/5 — lo spec precedente che assegnava 1/5 a JE era sbagliato.
# - "corazza2021_proposed": B=1/5, D=1/6, K=1/10, L2=1/20, L3=1/30, L4=1/40,
#   L6=1/60. Proposta peer-reviewed piu' sistematica (Corazza et al. 2021),
#   ma NON consenso: Montecchi 2013 (stessa autrice, proposta precedente)
#   dava D=1/3 e K=1/16; le annotazioni Unicode per B/D/K sono pre-Corazza
#   e in conflitto (B="one third", D="one fifth", K="one sixteenth").
# - "tentative": H=1/16, A=1/24. Corazza li dichiara esplicitamente tentativi
#   ("specific values for H and A cannot be postulated through optimality");
#   alternative 1/24-1/84; Montecchi 2013: H=3/10, A=1/20.
# Tutto cio' che dipende da un valore non-consensus e' marcato
# `unverified_fraction` (flag conservativo: proposto e tentativo restano
# entrambi "non verificato" ai fini del calcolo).


FRACTION_TABLE: Dict[str, Tuple[Fraction, str]] = {
    "J": (Fraction(1, 2), "consensus"),
    "E": (Fraction(1, 4), "consensus"),
    "F": (Fraction(1, 8), "consensus"),
    "JE": (Fraction(3, 4), "consensus"),
    "B": (Fraction(1, 5), "corazza2021_proposed"),
    "D": (Fraction(1, 6), "corazza2021_proposed"),
    "K": (Fraction(1, 10), "corazza2021_proposed"),
    "L2": (Fraction(1, 20), "corazza2021_proposed"),
    "L3": (Fraction(1, 30), "corazza2021_proposed"),
    "L4": (Fraction(1, 40), "corazza2021_proposed"),
    "L6": (Fraction(1, 60), "corazza2021_proposed"),
    "H": (Fraction(1, 16), "tentative"),
    "A": (Fraction(1, 24), "tentative"),
}


def ev(metrica: dict, n: int, interpretazione: str, **extra) -> dict:
    """Blocco epistemico standard. `n` e' il numero di osservazioni del
    blocco che lo contiene: a livello di evidenza il denominatore
    dell'esecuzione, a livello di singola voce le osservazioni di quella
    voce (vedi 'campione_n_voce' nelle voci di isolation/collocazioni/
    morfemi, bugfix 2026-12-11 punto 3).
    'statistically_significant' (campo storico, invariato per compatibilita'
    API) e' la convenzione n >= 10, NON un test statistico: lo dichiara
    il campo additivo 'nota_significativita' in ogni blocco."""
    return {"metrica_esatta": metrica, "campione_n": n, "statistically_significant": n >= SIGNIFICANCE_N,
            "nota_significativita": SIGNIFICANCE_NOTE,
            "interpretazione_modello": interpretazione, **extra}


@dataclass
class AlgorithmResult:
    algoritmo: str
    parametri: dict
    evidenza: dict                    # blocco epistemico complessivo
    risultati: list = field(default_factory=list)
    avvisi: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------- diagnostica standard (2026-12-11)
# Wrapper/normalizzatore ADDITIVO: arricchisce un risultato esistente con
# una diagnostica uniforme (copertura, esclusi/lacunosi, parametri,
# denominatore) SENZA riscrivere i 19 algoritmi e SENZA cambiare i numeri.
# Restituisce sempre una NUOVA copia: il risultato originale non e' mutato.


def diagnostics_from_db(db, *, include_synthetic: bool = False,
                        exclude_unverified_seed: bool = False) -> dict:
    """Copertura sul corpus: token validi / lacunosi / non classificati.
    'Valido' = token con ttype diverso da lacuna e non_classificato.

    Denominatori etichettati (revisione packaging 2026-12-11; prima
    unita_totali/token_totali contavano TUTTO il DB anche con
    include_synthetic=False, mescolando le fixture al corpus reale):
      - unita_totali/token_totali (e copertura/quote): ambito primario,
        segue include_synthetic come _load degli algoritmi
        (False = senza fixture sintetiche, True = con fixture);
      - unita_reali/token_reali: provenienza diversa da fixture sintetica
        E da seed utente non verificato (stessa definizione di
        tavolette_reali in database.stats): corpus reale
        7.984 unita' / 11.025 token;
      - unita_con_fixture/token_con_fixture: tutto il DB, fixture incluse
        (con le 3 fixture di seed: 8.013 unita' / 11.070 token);
      - unita_senza_fixture/token_senza_fixture e
        unita_fixture_sintetiche/token_fixture_sintetiche: scomposizione.
    I numeri degli algoritmi non cambiano: cambia solo l'etichetta e,
    con include_synthetic=False, il denominatore della diagnostica."""
    st = db.stats()

    def _counts(where: str, args: tuple) -> dict:
        q = ("SELECT (SELECT COUNT(*) FROM units u JOIN tablets b ON b.id=u.tablet_id {w}),"
             " (SELECT COUNT(*) FROM tokens t JOIN tablets b ON b.id=t.tablet_id {w}),"
             " (SELECT COUNT(*) FROM tokens t JOIN tablets b ON b.id=t.tablet_id {w}"
             "   AND t.ttype='lacuna'),"
             " (SELECT COUNT(*) FROM tokens t JOIN tablets b ON b.id=t.tablet_id {w}"
             "   AND t.ttype='non_classificato'),"
             " (SELECT COUNT(*) FROM units u JOIN tablets b ON b.id=u.tablet_id {w}"
             "   AND u.utype='lacuna')").format(w=where)
        # Gli argomenti si ripetono per ogni sottoquery (5), in ordine.
        row = db.con.execute(q, args * 5).fetchone()
        return {"unita": int(row[0]), "token": int(row[1]),
                "lac_tok": int(row[2]), "unk_tok": int(row[3]), "lac_unit": int(row[4])}

    try:
        con_fixture = _counts("WHERE 1=1", ())
        senza_fixture = _counts("WHERE b.provenance NOT IN (?, ?)", (PROV_SYNTHETIC, PROV_PASTED))
        reali = _counts("WHERE b.provenance NOT IN (?, ?, ?)", (PROV_SYNTHETIC, PROV_USER_SEED, PROV_PASTED))
    except (sqlite3.Error, AttributeError, TypeError) as e:
        # Diagnostica additiva: se il DB non risponde, i conteggi sono 0,
        # mai un crash dell'algoritmo chiamante.
        logger.debug("diagnostics_from_db: conteggi non leggibili (%s: %s)", type(e).__name__, e)
        zero = {"unita": 0, "token": 0, "lac_tok": 0, "unk_tok": 0, "lac_unit": 0}
        con_fixture = senza_fixture = reali = zero
    primario = con_fixture if include_synthetic else (reali if exclude_unverified_seed else senza_fixture)
    n_tok, n_unit = primario["token"], primario["unita"]
    n_lac_tok, n_unk_tok = primario["lac_tok"], primario["unk_tok"]
    n_valid = max(0, n_tok - n_lac_tok - n_unk_tok)
    return {"denominatore_tavolette_reali": int(st.get("tavolette_reali", 0)),
            "ambito_denominatore": ("con_fixture_sintetiche" if include_synthetic
                                    else ("corpus_reale" if exclude_unverified_seed else "senza_fixture_sintetiche")),
            "unita_totali": n_unit, "token_totali": n_tok,
            "unita_reali": reali["unita"], "token_reali": reali["token"],
            "unita_senza_fixture": senza_fixture["unita"],
            "token_senza_fixture": senza_fixture["token"],
            "unita_con_fixture": con_fixture["unita"],
            "token_con_fixture": con_fixture["token"],
            "unita_fixture_sintetiche": con_fixture["unita"] - senza_fixture["unita"],
            "token_fixture_sintetiche": con_fixture["token"] - senza_fixture["token"],
            "nota_denominatore": ("unita_totali/token_totali seguono include_synthetic "
                                  "(ambito_denominatore); unita_reali/token_reali escludono "
                                  "fixture sintetiche e seed utente non verificato; "
                                  "unita_con_fixture/token_con_fixture includono tutto il DB"),
            "token_validi": n_valid, "token_lacunosi": int(n_lac_tok),
            "token_non_classificati": int(n_unk_tok), "unita_lacuna": int(primario["lac_unit"]),
            "copertura_token_validi": round(n_valid / n_tok, 4) if n_tok else None,
            "quota_token_lacunosi": round(n_lac_tok / n_tok, 4) if n_tok else None,
            "quota_token_esclusi": round((n_lac_tok + n_unk_tok) / n_tok, 4) if n_tok else None,
            "include_synthetic": include_synthetic}


def enrich_algorithm_result(result, *, db=None, denominatore: Optional[int] = None,
                            parametri: Optional[dict] = None) -> dict:
    """Aggiunge 'diagnostica_standard' a un risultato (AlgorithmResult o
    dict). Non muta l'input, non cambia nessun numero esistente, non
    aggiunge etichette interpretative: solo conteggi e parametri usati."""
    import copy as _copy
    d = _copy.deepcopy(result.to_dict() if hasattr(result, "to_dict") else result)
    params = parametri if parametri is not None else d.get("parametri", {})
    # Il denominatore segue l'include_synthetic dell'esecuzione (se il
    # risultato lo dichiara nei parametri): senza, diagnostica e algoritmo
    # descriverebbero ambiti diversi (fixture incluse/escluse).
    include_synthetic = bool(params.get("include_synthetic", False)) if isinstance(params, dict) else False
    exclude_unverified_seed = isinstance(params, dict) and params.get("exclude_unverified_seed") is True
    diag = diagnostics_from_db(db, include_synthetic=include_synthetic,
                               exclude_unverified_seed=exclude_unverified_seed) if db is not None else {
        "denominatore_tavolette_reali": denominatore,
        "ambito_denominatore": ("con_fixture_sintetiche" if include_synthetic
                                else "senza_fixture_sintetiche"),
        "unita_totali": None, "token_totali": None,
        "unita_reali": None, "token_reali": None,
        "unita_senza_fixture": None, "token_senza_fixture": None,
        "unita_con_fixture": None, "token_con_fixture": None,
        "unita_fixture_sintetiche": None, "token_fixture_sintetiche": None,
        "nota_denominatore": None,
        "token_validi": None, "token_lacunosi": None,
        "token_non_classificati": None, "unita_lacuna": None,
        "copertura_token_validi": None, "quota_token_lacunosi": None,
        "quota_token_esclusi": None, "include_synthetic": include_synthetic}
    if denominatore is not None:
        diag["denominatore_tavolette_reali"] = denominatore
    diag["parametri_usati"] = dict(params) if isinstance(params, dict) else params
    diag["nota"] = ("Diagnostica standard additiva (2026-12-11): copertura ed esclusi "
                    "ricalcolati dal corpus; i numeri dell'algoritmo sono invariati.")
    d["diagnostica_standard"] = diag
    return d


# Alias con nome esplicito, stessa funzione.


standard_diagnostics = enrich_algorithm_result


def _fs(x: Optional[Fraction]) -> Optional[str]:
    if x is None:
        return None
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


# =============================================================================
# utilita' corpus (letture SQL)
# =============================================================================


def _db_cache(db, name: str) -> dict:
    """Use the database generation; adapters without invalidation do not cache."""
    get = getattr(db, "_get_cache", None)
    if callable(get):
        return get(name)
    return {}  # Unknown write semantics: do not retain results.


def analysis_scope(include_synthetic=False, *, site=False):
    if include_synthetic:
        return CorpusScope("all")
    excluded = (PROV_SYNTHETIC, PROV_PASTED)
    if site:
        return CorpusScope("site", excluded + (PROV_USER_SEED,))
    return CorpusScope("analysis", excluded)


@dataclass(frozen=True)
class CorpusReadView:
    scope: CorpusScope
    epoch: tuple
    tablets: MappingProxyType
    units: MappingProxyType
    tokens: MappingProxyType

    @cached_property
    def rows(self):
        return self.tablets, self.units, self.tokens


def read_view(db: Database, scope: CorpusScope) -> CorpusReadView:
    """Ordered, immutable rows. A write retires the entire local generation."""
    with db._write_lock:
        epoch, cache = db.cache_generation("_load")
        if scope not in cache:
            view = _read_rows(db, scope, epoch)
            if db.snapshot_key() != epoch:
                raise RuntimeError("Corpus changed during read; retry")
            if len(cache) >= 3:
                cache.pop(next(iter(cache)))
            cache[scope] = view
        return cache[scope]


def _read_rows(db, scope, epoch):
    clause, args = scope.predicate("b")
    where = "WHERE " + clause if clause else ""
    tabs = {r["id"]: dict(r) for r in db.con.execute(
        f"SELECT b.id,b.site,b.display_id,b.provenance FROM tablets b {where} ORDER BY b.id", args)}
    units: Dict[str, List[dict]] = defaultdict(list)
    for r in db.con.execute(f"SELECT u.* FROM units u JOIN tablets b ON b.id=u.tablet_id {where} ORDER BY u.tablet_id,u.seq", args):
        units[r["tablet_id"]].append(dict(r))
    toks: Dict[str, List[dict]] = defaultdict(list)
    for r in db.con.execute(f"SELECT t.* FROM tokens t JOIN tablets b ON b.id=t.tablet_id {where} ORDER BY t.tablet_id,t.idx", args):
        toks[r["tablet_id"]].append(dict(r))
    def freeze(groups):
        return MappingProxyType({k: tuple(map(MappingProxyType, rows)) for k, rows in groups.items()})

    return CorpusReadView(scope, epoch, MappingProxyType({k: MappingProxyType(v) for k, v in tabs.items()}),
                          freeze(units), freeze(toks))


def _load(db: Database, include_synthetic: bool, *, exclude_unverified_seed: bool = False):
    """Legacy unpacking adapter; readers must not modify shared rows."""
    view = read_view(db, analysis_scope(include_synthetic, site=exclude_unverified_seed))
    return view.rows


def _pos_bucket(rank: int, n: int) -> str:
    return "unico" if n == 1 else ("inizio" if rank == 0 else ("fine" if rank == n - 1 else "mezzo"))


def _clean_sids(raw: Optional[str]) -> List[str]:
    """sign_ids di un'unita' come lista, scartando i 'None' letterali: i DB
    creati prima della correzione 2026-12-09 memorizzavano sign_id None
    (segno ignoto / lacuna) come stringa 'None' (2254 unita' nel corpus
    completo, quasi tutte lacune '[...]'). I DB nuovi memorizzano '' al
    posto di 'None' (vedi database._store_structure); questo filtro resta
    come difesa per i DB legacy non ancora riparati."""
    return [s for s in (raw or "").split() if s and s != "None"]


def _word_sign_seqs(units_for_tablet: List[dict]) -> List[List[str]]:
    """Sequenze di sign_id delle unita' parola (complete e non), in ordine di riga/seq.
    Le legature ('AB080+AB026') restano un singolo elemento."""
    seqs = []
    for u in sorted(units_for_tablet, key=lambda x: (x["line"], x["seq"])):
        if u["utype"] != "parola":
            continue
        sids = _clean_sids(u.get("sign_ids"))
        if sids:
            seqs.append(sids)
    return seqs
