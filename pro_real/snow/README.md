# p3_tokyo_snijeg — snow version of the PRO_REAL street

- `snow_street.py` goes in the skill's `scripts/scenes/` (reuses `street.py`, step 8 = Snow).
- `reel_pill.py` = skill's reel cutter + `cta_q` question line, `end_lines` end card and `tags` override.
- Renders: `render_snow.sh` (720x1280, CPU, ~2 h with birds/fly/hero shots).
- Reel: `make_reel.py --renders renders_snow --lang bs --labels labels_snow_bs.json --watermark ai.aethera --handle ai.aethera --step-dur 1.35 --shot-order birds,fly`
- Music: `gen_audio.py out.wav 22.4 2.20,3.55,4.90,6.25,7.60,8.95,10.30,11.65,13.00,14.90,16.80,20.20 16.8 131`, mixed at -14 LUFS.
