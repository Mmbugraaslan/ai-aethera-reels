#!/bin/bash
cd "$(dirname "$0")/.."
for k in d01_prazni_stolovi d02_prazna_stolica d03_nevidljiva_ordinacija d04_tajna_carsije d05_hljeb_do_podne d06_ko_stoji_iza_svega; do
  python3 pro_real/dosje_reel.py $k 2>&1 | grep -v "frame [0-9]"
  echo "DONE $k"
done
echo DOSJE_ALLDONE
