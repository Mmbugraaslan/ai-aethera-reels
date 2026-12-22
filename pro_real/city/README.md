# City films (c01-c08)

3D city scenes built in Blender from code (no downloaded models, textures or HDRIs), turned into
moving footage and used as the background of an ad reel with voiceover.

## Files
- `citylib.py`: shared builders (houses, roofs, domes, minarets, trees, awnings, flags, lamps,
  water / rock materials, skies) on top of the PRO_REAL skill's `pro_real_lib` / `pro_real_ext`.
- `scenes/mostar.py`, `scenes/istanbul.py`, `scenes/ankara.py`: one scene per city, `build(cfg)` + `SHOTS`.
- `render_city.py`: renders each shot as a beauty still, an aux pass (depth + class id), a sky plate and,
  for shots with a `b=(truck, pedestal, dolly)` pose, a second viewpoint at the end of the camera move.
- `animate_city.py`: the animator. Per-ray depth marching gives real parallax between the two viewpoints;
  water is treated as a mirror (reflections move like the mirrored scene) with ripples, glints and current
  on the surface; clouds drift; leaves and cloth sway; haze, sun rays, cloud shadows; rain, ripples, leaves,
  dust and birds are depth-tested 3D particles.
- `specs/<key>.json`: shot list, durations (= the reel's scene cuts), camera moves and effects per film.

## Run (CPU sandbox, ~1 h per city)
Copy `citylib.py`, `render_city.py`, `animate_city.py` into the PRO_REAL skill's `scripts/`, the scenes into
`scripts/scenes/`, the specs into `specs/` next to `scripts/`. `pip install bpy opencv-python-headless`.

    cd scripts
    # 1. framing check (seconds): look at the PNGs before anything else
    python3 render_city.py --scene mostar --out ../renders/mostar_pre --tag golden --scale 0.4 --samples 16 --no-aux --skip-b
    # 2. finals, in the background (nohup), 900x1600
    python3 render_city.py --scene mostar --out ../renders/mostar --tag golden --shots wide,crown,terrace --res 900x1600 --samples 64
    python3 render_city.py --scene mostar --out ../renders/mostar --tag dusk --cfg '{"time":"dusk"}' --shots terrace,wide --res 900x1600 --samples 56
    python3 render_city.py --scene mostar --out ../renders/mostar --tag golden --shots wide,crown,terrace --res 900x1600 --sky-only
    python3 render_city.py --scene mostar --out ../renders/mostar --tag dusk --cfg '{"time":"dusk"}' --shots terrace,wide --res 900x1600 --sky-only
    # 3. stills of the animation at a few times, then all frames into the repo's bg/<key>/
    python3 animate_city.py --spec ../specs/c01_mostar.json --out ../bg/test --only 0.5,6.3,9.4,13
    python3 animate_city.py --spec ../specs/c01_mostar.json --out <repo>/bg/c01_mostar
    # 4. in the repo: node snap.js c01_mostar 2 8 12 17 ; node render-all.js c01_mostar
    # 5. re-encode to ~20 MB: ffmpeg -i videos/<key>.mp4 -c:v libx264 -preset medium -b:v 8M -maxrate 10M -bufsize 16M -c:a copy -movflags +faststart out.mp4

Istanbul: tags `off` and `on` (`--cfg '{"neon":true}'`, shop sign lights up), 810x1440, 40 samples.
Ankara: one tag `a`, 900x1600, 48 samples.

## Notes
- Shot durations in the spec must add up to the reel length (`off + voLen + tail` in `reels.js`).
- Do not run a Blender render and the animator at the same time on 2 cores: both crawl.
- Two-viewpoint shots (`b`) cost a second render but remove the smearing behind near objects.
- A shot can fade between two renders of the same camera (`tag2`, `mix`): day to dusk, sign off to on.

## Realism layer (c04-c08: Sarajevo, Jajce, Visegrad, Banja Luka, Travnik)
- `real.py`: branching trees with real leaves, spruces, willows, instanced forests, recessed windows, oriented roof
  tiles, rock and slope materials, physical sky, settled snow, falling water. New scenes import this, not citylib's blob trees.
- `pro_real_ext.vmath` in the PRO_REAL skill must return the "Value" output for DISTANCE and LENGTH too (one-line patch):
  `return n.outputs["Value"] if op in ("DOT_PRODUCT", "DISTANCE", "LENGTH") else n.outputs[0]`
- `mkspecs.py` writes the five specs (run it in `scripts/`, after the renders, so chimney smoke finds the chimneys).
- Render: `python3 render_city.py --scene jajce --out ../renders/jajce --tag a --res 900x1600 --samples 40`, then the same with `--sky-only`.
  About 5 min per still on 2 cores, 6 stills per city.
- Shots past thin near objects (twigs, lamp posts): add a 4th value in the plan (`("quay", 0, .11, 1)`) for a short single-view move, otherwise they smear.
