#!/bin/bash
cd "$(dirname "$0")/.."
for k in h03_cekaonica_prazna h04_cevapi_bascarsija h05_hljeb_na_policama h06_sta_ih_spaja; do
  python3 pro_real/dosje_reel.py $k 2>&1 | grep -v "frame [0-9]"
  echo "DONE $k"
done
echo HOOK_ALLDONE
