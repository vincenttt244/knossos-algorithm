#!/usr/bin/env python3
"""advanced_algorithms.py - SHIM di retrocompatibilita' (2026-12-11 punto 3).

L'implementazione vive ora nel package `algorithms/` (common, accounting,
distributional, network, ml_signtype, reference_data, selftest). Questo file
riesporta tutti i nomi pubblici e privati usati da main.py, check_all.py e
analyzer.py, cosi' `from advanced_algorithms import solve_tablet_gaps` e
`python advanced_algorithms.py` (self-test) continuano a funzionare senza
alcuna modifica ai chiamanti. Non duplicare qui logica: ogni modifica va
fatta nel modulo tematico di algorithms/.
"""
from __future__ import annotations

from algorithms import *  # noqa: F401,F403 - riesporta tutto (vedi algorithms/__init__.py)
from algorithms import __all__  # noqa: F401

if __name__ == "__main__":
    raise SystemExit(1 if _selftest() else 0)
