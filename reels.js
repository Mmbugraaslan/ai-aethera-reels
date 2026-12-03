// Bosnian reels synced to ElevenLabs voiceover.
// Scene `from` and `at` values are seconds in the RAW voiceover file;
// build() converts them to video time (raw / tempo + offset) and derives durations.
const OFF = 0.15, TAIL = 1.1;

function build({ seed, vo, voUrl, voLen, tempo, scenes }) {
  const T = x => x / tempo + OFF;
  const end = T(voLen) + TAIL;
  const out = scenes.map((s, i) => {
    const start = i === 0 ? 0 : T(s.from);
    const next = i < scenes.length - 1 ? T(scenes[i + 1].from) : end;
    const o = { ...s, dur: +(next - start).toFixed(3) };
    if (s.at) o.at = s.at.map(a => +(T(a) - start).toFixed(3));
    delete o.from;
    return o;
  });
  return { seed, vo, voUrl, tempo, offset: OFF, scenes: out };
}

const CTA = from => ({
  type: 'cta', from,
  lines: [{ t: 'Recite nam šta' }, { t: 'želite izgraditi.', g: 1 }],
  button: 'Pišite nam u DM →',
  sub: 'Bez cjenovnika. Svaki projekat gradimo od nule.'
});

module.exports = {
  r01_manifesto: build({
    seed: 11, vo: 'vo/r01.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/1gx2nNsLGXrIBxUPVn1O/YoEMl3EYfMIlmnIaQXVV/content.mp3?Expires=1796335200&KeyName=assets-cdn-key-1&Signature=Kgrlg0JU_ESwjJhkpOd9cyyBzgA=', voLen: 24.27, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Aethera AI · Studio', lines: [{ t: 'Mi ne radimo' }, { t: 'kao druge' }, { t: 'agencije.', g: 1 }] },
      { type: 'versus', from: 2.3, left: 'DRUGI', right: 'AETHERA', at: [2.52, 4.03, 6.07, 7.63, 10.03, 11.72],
        rows: [['Šabloni', 'Gradimo od nule'], ['Cjenovnici', 'Prema vašem cilju'], ['Objavi i čekaj', 'Strategija + AI sistemi']] },
      { type: 'statement', from: 14.85, lines: [{ t: 'Web. Aplikacije.' }, { t: 'AI video. Mreže.', g: 1 }], sub: 'Jedan studio. Nula šablona.' },
      CTA(20.45)
    ]
  }),
  r02_services: build({
    seed: 23, vo: 'vo/r02.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/C21ffMlNFbEBedNICP4T/DlAvM2Q6OyuL4h8aji16/content.mp3?Expires=1796335200&KeyName=assets-cdn-key-1&Signature=aZnCOj7__GMMZ0x5_K7gMXBsjvA=', voLen: 14.29, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Jedan studio', lines: [{ t: 'Sve što' }, { t: 'vašem brendu' }, { t: 'treba.', g: 1 }] },
      { type: 'services', from: 3.3, at: [3.4, 4.62, 5.5, 6.66, 7.9, 9.14], items: [
        { t: 'Web stranice', d: 'Brze, moderne, napravljene da prodaju.' },
        { t: 'Aplikacije', d: 'iOS, Android i web aplikacije.' },
        { t: 'Softver', d: 'Alati i automatizacija po mjeri.' },
        { t: 'AI video', d: 'Reklame napravljene AI-em i kodom.' },
        { t: 'Društvene mreže', d: 'Strategija, sadržaj, rast.' },
        { t: 'Montaža', d: 'Video i foto, profesionalno.' }
      ] },
      CTA(10.2)
    ]
  }),
  r03_no_camera: build({
    seed: 37, vo: 'vo/r03.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/zWUbE0PsEkoVmLSwJStj/vpR4Xzwf7iMc4BygTyJ1/content.mp3?Expires=1796335200&KeyName=assets-cdn-key-1&Signature=ymAcCznTmF35SvxEm4opUlx8GT0=', voLen: 18.76, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Zanimljivost', lines: [{ t: 'Ovaj video' }, { t: 'nema kameru.', g: 1 }], sub: 'Ni ekipu. Ni studio. Samo kod + AI.' },
      { type: 'steps', from: 5.75, at: [6.05, 7.4, 8.82, 10.8], lines: [{ t: 'Kako ga pravimo' }],
        steps: [['Ideja', 'Vaš cilj, vaša publika'], ['Scenarij', 'Udica u prve 2 sekunde'], ['Kod + AI', 'Svaki kadar, izgrađen'], ['Objava', 'Spremno za Reels i TikTok']] },
      { type: 'statement', from: 12.4, lines: [{ t: 'Vaš brend može' }, { t: 'izgledati ovako.', g: 1 }] },
      CTA(14.75)
    ]
  }),
  r04_three_seconds: build({
    seed: 41, vo: 'vo/r04.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/gL2HB0GpYTbxKH5apQxw/2E1PZfsNgX4XPJVYIYC1/content.mp3?Expires=1796335200&KeyName=assets-cdn-key-1&Signature=tLNQiAsHeAt1gYWvU0QYEWPT_ZA=', voLen: 18.91, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Provjera stranice', lines: [{ t: 'Imate' }, { t: '3 sekunde.', g: 1 }], sub: 'Toliko posjetilac daje vašoj web stranici.' },
      { type: 'chips', from: 4.5, at: [4.85, 6.33, 7.77, 9.0, 10.6], lines: [{ t: 'Zašto odlaze:' }],
        chips: ['Sporo učitavanje', 'Zastario dizajn', 'Nije za mobitel', 'Nema jasne akcije', 'Generički šablon'] },
      { type: 'statement', from: 11.95, lines: [{ t: 'Gradimo stranice' }, { t: 'na kojima se ostaje.', g: 1 }], sub: 'Brzo. Moderno. Od nule.' },
      CTA(15.0)
    ]
  })
};
