# 3D comedy ads (English)

Built with the `kilavuz-3d-komedi` skill (three.js characters and sets, everything from code).

1. Copy the skill to a writable folder, run `scripts/kur.sh`, apply `engine.patch` (`patch -p1`). It adds the Aethera look
   (`"stil": "aethera"`: pill captions, tagline, end card), Space Grotesk / Inter, sentence captions and extra sounds.
   Copy the woff2 files from `node_modules/@fontsource/{space-grotesk,inter}` to `assets/font/`.
2. Copy an episode folder next to it. `mk.py` cuts the ElevenLabs takes in `ses/_*.mp3` into lines and writes `film.json`.
3. `python3 scripts/uret.py bak <episode>` for a contact sheet, `... final <episode> --sn 6000` for the film (about 15 min on 2 cores).

`k01_website_shop`: "If your website was a shop". Voices: Axel (owner), Ann Hawes (customer), James (cookies), Tom (Aethera), Sascha (cashier).
