#!/bin/sh
# check.sh - Controllo unico del progetto Lineare A.
# Esegue: self-test di tutti i moduli, main --test, check_all.py
# (regressione snapshot, TestClient, OpenAPI, errore 502, UI).
# Uso:  ./check.sh             (controlli veloci)
#       ./check.sh --coverage  (in piu': copertura via stdlib trace)
# Non tocca la rete e usa solo DB in memoria / temporanei.
set -e
cd "$(dirname "$0")"
VENV_PY=".venv/bin/python"
if [ ! -x "$VENV_PY" ]; then VENV_PY="$HOME/.venvs/linearA/bin/python"; fi
if [ ! -x "$VENV_PY" ]; then VENV_PY="/tmp/linearA_venv/bin/python"; fi
PY="${LINEAR_A_PY:-$VENV_PY}"
if [ ! -x "$PY" ]; then PY="python3"; fi
export LINEARA_NO_NETWORK=1
for m in tokenizer database corpus_tools corpus_parser advanced_algorithms scraper; do
  "$PY" "$m.py"
done
"$PY" main.py --test
"$PY" -m unittest test_engines
"$PY" check_all.py "$@"
echo "check.sh: TUTTO OK"
