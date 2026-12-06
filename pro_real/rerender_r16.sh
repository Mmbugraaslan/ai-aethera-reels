#!/bin/bash
cd "$(dirname "$0")/scripts"
out=../renders/r16_aethera_studio_3d
python3 run_pipeline.py --scene sarajevo_shop --cfg '{"variant":"aethera"}' --out $out --res 720x1280 --stages 1-4
python3 run_pipeline.py --scene sarajevo_shop --cfg '{"variant":"aethera"}' --out $out --res 720x1280 --stages 5-6 --samples 96
python3 aux_pass.py --variant aethera --out $out/aux.png --res 720x1280
cd ../.. && python3 pro_real/dosje_reel.py d06_ko_stoji_iza_svega 2>&1 | grep -v "frame [0-9]"
echo R16_DONE
