#!/bin/bash
cd "$(dirname "$0")/.."
for key in r13_klinika_3d r14_cevabdzinica_3d r15_pekara_3d r16_aethera_studio_3d; do
  until grep -q "FINISHED $key" pro_real/render_finals2.log; do sleep 20; done
  python3 pro_real/animate_reel.py $key 2>&1 | grep -v "frame [0-9]"
  echo "ANIMATED $key"
done
echo ANIM_ALLDONE
