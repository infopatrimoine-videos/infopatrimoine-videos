#!/bin/bash
# Prépare /home/claude/dp (≈ 2 min). Les sons se téléchargent à part (README).
set -e
R=/home/claude/infopatrimoine-videos; bash $R/kit/neuronesat/setup.sh
mkdir -p /home/claude/dp/{son,flags,photos,voix}; cp -r $R/kit/dernier-pays/* /home/claude/dp/; cp $R/kit/neuronesat/helpers.py /home/claude/dp/
echo "setup dernier-pays ok"
