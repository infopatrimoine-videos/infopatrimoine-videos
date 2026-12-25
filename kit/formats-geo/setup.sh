#!/bin/bash
# Prépare /home/claude/geo (≈ 2 min). La musique se télécharge à part (README).
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); bash $R/kit/devine-pays/setup.sh
[ -s /home/claude/assets/r10.json ] || curl -sfL -o /home/claude/assets/r10.json https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_rivers_lake_centerlines.geojson
[ -s /home/claude/assets/roads.json ] || curl -sfL -o /home/claude/assets/roads.json https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_roads.geojson
pip install scipy --break-system-packages -q 2>/dev/null || true
mkdir -p /home/claude/geo/voix; cp $R/kit/formats-geo/*.py $R/kit/formats-geo/itineraires.json $R/kit/neuronesat/helpers.py /home/claude/geo/
cp -r $R/kit/formats-geo/nuit /home/claude/geo/
cd /home/claude/geo && python3 episodes.py && echo "setup formats-geo ok"
