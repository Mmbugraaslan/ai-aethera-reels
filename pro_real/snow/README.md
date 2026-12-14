# p3_tokyo_snijeg — snow version of the PRO_REAL street

- `snow_street.py` goes in the skill's `scripts/scenes/` (reuses `street.py`, step 8 = Snow).
- `reel_pill.py` = skill's reel cutter + `cta_q` question line, `end_lines` end card and `tags` override.
- Renders: `render_snow.sh` (720x1280, CPU, ~2 h with birds/fly/hero shots).
- Reel: `make_reel.py --renders renders_snow --lang bs --labels labels_snow_bs.json --watermark ai.aethera --handle ai.aethera --step-dur 1.35 --shot-order birds,fly`
- Music: `gen_audio.py out.wav 22.4 2.20,3.55,4.90,6.25,7.60,8.95,10.30,11.65,13.00,14.90,16.80,20.20 16.8 131`, mixed at -14 LUFS.

## Video version (p3_tokyo_snijeg_video)
Opening, birds, fly and hero are Kling 3 Pro image-to-video clips (ElevenLabs flow "Aethera p3 Tokio pod snijegom - video"),
each started from the Blender render of that shot, 9:16 1080p, no audio. Extracted at 1.5x (hero 1x) into
`renders_kling/shots/<name>/f_*.png`; `reel_pill.py` plays `shots/open` as the hook.
`make_reel.py --renders renders_kling ... --hook-dur 2.4 --step-dur 1.25 --shot-dur 2.2 --shot-order birds,fly`
