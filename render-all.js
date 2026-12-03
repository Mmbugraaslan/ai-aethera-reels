// Renders every reel in reels.js that has no file in videos/ yet.
// Downloads each voiceover from its voUrl first when the mp3 is missing.
const fs = require('fs');
const { execFileSync } = require('child_process');
const REELS = require('./reels.js');

(async () => {
  fs.mkdirSync('videos', { recursive: true });
  fs.mkdirSync('vo', { recursive: true });
  const only = process.argv.slice(2);
  for (const [key, reel] of Object.entries(REELS)) {
    if (only.length && !only.includes(key)) continue;
    const dest = `videos/${key}.mp4`;
    if (fs.existsSync(dest)) { console.log(`skip ${key}`); continue; }
    if (reel.vo && !fs.existsSync(reel.vo)) {
      const res = await fetch(reel.voUrl);
      if (!res.ok) throw new Error(`voiceover download failed for ${key}: ${res.status}`);
      fs.writeFileSync(reel.vo, Buffer.from(await res.arrayBuffer()));
    }
    execFileSync('node', ['render.js', key], { stdio: 'inherit' });
    fs.copyFileSync(`out/${key}.mp4`, dest);
    console.log(`saved ${dest}`);
  }
})().catch(e => { console.error(e); process.exit(1); });
