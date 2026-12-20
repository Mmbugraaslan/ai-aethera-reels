// usage: node render.js <reelKey> [fps]
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const REELS = require('./reels.js');

(async () => {
  const key = process.argv[2], fps = +(process.argv[3] || 30);
  const reel = REELS[key]; if (!reel) throw new Error('unknown reel ' + key);
  fs.mkdirSync('out', { recursive: true });
  const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.addInitScript(r => { window.REEL = r; }, reel);
  await page.goto('file://' + path.resolve(reel.engine || 'engine.html'));
  await page.waitForFunction(() => window.READY === true);
  const total = await page.evaluate(() => window.TOTAL);
  const frames = Math.round(total * fps);
  const silent = `out/${key}_v.mp4`;
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', silent]);
  for (let i = 0; i < frames; i++) {
    await page.evaluate(t => window.renderAt(t), i / fps);
    const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  // audio
  let acc = 0; const cuts = [];
  reel.scenes.forEach((s, i) => { acc += s.dur; if (i < reel.scenes.length - 1) cuts.push(acc.toFixed(2)); });
  const ctaStart = total - reel.scenes[reel.scenes.length - 1].dur;
  // promo engine: soft pops on every on-screen item cue
  const pops = [];
  if (reel.engine) { let st = 0; reel.scenes.forEach(s => { (s.at || []).forEach(a => pops.push((st + a).toFixed(2))); if (s.cue != null) pops.push((st + s.cue).toFixed(2)); st += s.dur; }); }
  execFileSync('python3', ['gen_audio.py', `out/${key}.wav`, String(total), cuts.join(','), String(ctaStart), String(reel.seed), pops.join(','), reel.amb || '']);
  const ms = Math.round(reel.offset * 1000);
  const fc = reel.vo
    ? `[2:a]atempo=${reel.tempo},adelay=${ms}|${ms},highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,volume=1.0[v];` +
      `[1:a]volume=${reel.amb ? 0.5 : 0.32}[m];[m][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]`
    : `[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]`;
  const inputs = ['-i', silent, '-i', `out/${key}.wav`].concat(reel.vo ? ['-i', reel.vo] : []);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', fc, '-map', '0:v', '-map', '[a]',
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-movflags', '+faststart', `out/${key}.mp4`]);
  fs.unlinkSync(silent);
  console.log(`done ${key}: ${total}s, ${frames} frames`);
})().catch(e => { console.error(e); process.exit(1); });
