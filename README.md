# Æ Aethera AI · Reels

Kodla üretilen 1080x1920 Instagram Reels videoları (@ai.aethera), Boşnakça seslendirmeli.

- `engine.html`: animasyon motoru (Space Grotesk + Inter, Aethera marka renkleri)
- `reels.js`: her videonun sahneleri, Boşnakça metinler, seslendirme zamanlamaları
- `render.js` / `render-all.js`: Playwright ile kare kare çekim, ffmpeg ile MP4 + müzik + seslendirme
- `gen_audio.py`: prosedürel müzik ve geçiş efektleri
- `captions.json`: Instagram açıklamaları ve paylaşım saatleri
- `videos/`: hazır videolar (Buffer buradan çekiyor)
