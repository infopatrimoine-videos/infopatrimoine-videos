#!/bin/bash
# Installe tout ce qu'il faut pour fabriquer une vidéo NeuroneSat (≈ 2-3 min).
set -e
pip install cairocffi cairosvg --break-system-packages -q 2>&1 | grep -v WARN || true
mkdir -p /home/claude/dl /home/claude/assets/emoji /home/claude/work/icons
B=https://raw.githubusercontent.com
# Image satellite NASA Blue Marble (domaine public), 21600x10800, 60 px par degré
[ -s /home/claude/dl/9e8029.jpg ] || curl -sL --max-time 600 -o /home/claude/dl/9e8029.jpg "$B/stdcout1/airline3d/HEAD/airports/world.topo.bathy.200412.3x21600x10800.jpg"
# Natural Earth : pays, fleuves, régions (déserts, bassins…)
cd /home/claude/assets
[ -s countries.geojson ] || curl -sL -o countries.geojson "$B/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"
[ -s rivers.geojson ]    || curl -sL -o rivers.geojson    "$B/nvkelso/natural-earth-vector/master/geojson/ne_50m_rivers_lake_centerlines.geojson"
[ -s regions.geojson ]   || curl -sL -o regions.geojson   "$B/nvkelso/natural-earth-vector/master/geojson/ne_50m_geography_regions_polys.geojson"
# Police Montserrat (si absente du système)
if ! fc-list | grep -qi montserrat; then
  mkdir -p ~/.fonts && curl -sL -o ~/.fonts/Montserrat.ttf "$B/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf" && fc-cache -f >/dev/null
fi
# Icônes Twemoji (CC-BY 4.0) : ajoute ici les codes dont tu as besoin
ICONS="1f5fb 2744 1f321 1f327 1f4a7 1f465 2600 1f3d4 1f9ca 1f30a 1f9ed 23f3 1f3d5 1f4c9 1f9a5 1f43b 1f999 1f40e 1f406 1f990 1f41f 1f6a2 1f6e3 1f3d9 1f9c2 2693 1f300 1f333 1f99b 1f992 1f32a 1f4d6 $EXTRA_ICONS"
for c in $ICONS; do
  [ -s emoji/$c.svg ] || curl -sL -o emoji/$c.svg "$B/jdecked/twemoji/main/assets/svg/$c.svg"
  python3 -c "import cairosvg;cairosvg.svg2png(url='emoji/$c.svg',write_to='/home/claude/work/icons/$c.png',output_width=128,output_height=128)"
done
cp /home/claude/infopatrimoine-videos/kit/neuronesat/helpers.py /home/claude/work/
cp /home/claude/infopatrimoine-videos/kit/neuronesat/voix.py /home/claude/work/
ls -la /home/claude/dl/9e8029.jpg && echo "setup ok"
