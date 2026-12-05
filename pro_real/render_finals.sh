#!/bin/bash
# Stage renders (0-6) + aux pass for the animated Aethera PRO_REAL reels (CPU, 720x1280).
cd "$(dirname "$0")/scripts"
for pair in r11_kafic_3d:kafic r12_berbernica_3d:berbernica r13_klinika_3d:klinika \
            r14_cevabdzinica_3d:cevabdzinica r15_pekara_3d:pekara r16_aethera_studio_3d:aethera; do
  key=${pair%%:*}; v=${pair##*:}
  out=../renders/$key
  python3 run_pipeline.py --scene sarajevo_shop --cfg "{\"variant\":\"$v\"}" --out $out \
      --res 720x1280 --stages 0-4 --skip-existing
  python3 run_pipeline.py --scene sarajevo_shop --cfg "{\"variant\":\"$v\"}" --out $out \
      --res 720x1280 --stages 5-6 --samples 96 --skip-existing
  [ -f $out/aux.png ] || python3 aux_pass.py --variant $v --out $out/aux.png --res 720x1280
  echo "FINISHED $key"
done
echo ALLDONE
