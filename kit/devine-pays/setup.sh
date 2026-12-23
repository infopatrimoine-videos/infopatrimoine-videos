#!/bin/bash
# Prépare /home/claude/dvp (≈ 2 min). La musique se télécharge à part (README).
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); bash $R/kit/neuronesat/setup.sh
mkdir -p /home/claude/dvp; cp $R/kit/devine-pays/*.py $R/kit/neuronesat/helpers.py /home/claude/dvp/
echo "setup devine-pays ok"
