const { chromium } = require('playwright'); const path=require('path'); const R=require('./reels.js');
(async()=>{const [key,...ts]=process.argv.slice(2);const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--allow-file-access-from-files']});
const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));await p.addInitScript(r=>{window.REEL=r},R[key]);
await p.goto('file://'+path.resolve(R[key].engine||'engine.html'));await p.waitForFunction(()=>window.READY===true);
for(const t of ts){await p.evaluate(t=>renderAt(t),+t);await p.screenshot({path:`snap_${key}_${t}.jpg`,type:'jpeg',quality:70});}
await b.close();})();
