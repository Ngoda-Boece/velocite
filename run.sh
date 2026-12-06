#!/usr/bin/env bash
# Enchaîne toute la chaîne ; s'arrête à la première erreur
set -euo pipefail
cd "$(dirname "$0")"

python src/check_data.py
python src/prepare.py
python src/train.py
python src/evaluate.py
python src/check_quality.py
