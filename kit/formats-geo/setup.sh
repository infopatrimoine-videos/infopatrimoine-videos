#!/bin/bash
# Prépare /home/claude/geo (≈ 2 min). La musique se télécharge à part (README).
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); bash $R/kit/devine-pays/setup.sh
[ -s /home/claude/assets/r10.json ] || curl -sfL -o /home/claude/assets/r10.json https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_rivers_lake_centerlines.geojson
mkdir -p /home/claude/geo; cp $R/kit/formats-geo/*.py $R/kit/neuronesat/helpers.py /home/claude/geo/
cd /home/claude/geo && python3 episodes.py && echo "setup formats-geo ok"
