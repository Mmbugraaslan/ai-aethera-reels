#!/bin/bash
cd "$(dirname "$0")"
for k in w1_rezervacije_dok_spavate w2_nasli_konkurenciju; do python3 ui_reel.py $k > ui_$k.log 2>&1; done &
for k in w3_jedan_tim w4_jos_telefonom; do python3 ui_reel.py $k > ui_$k.log 2>&1; done &
wait
echo ALLDONE > ui_render.done
