// Bosnian reels synced to ElevenLabs voiceover.
// Scene `from` and `at` values are seconds in the RAW voiceover file;
// build() converts them to video time (raw / tempo + offset) and derives durations.
const OFF = 0.15, TAIL = 1.1;

function build({ seed, vo, voUrl, voLen, tempo, scenes, engine, off = OFF, tail = TAIL, bg, amb, lang }) {
  const T = x => x / tempo + off;
  const end = T(voLen) + tail;
  const out = scenes.map((s, i) => {
    const start = i === 0 ? 0 : T(s.from);
    const next = i < scenes.length - 1 ? T(scenes[i + 1].from) : end;
    const o = { ...s, dur: +(next - start).toFixed(3) };
    if (s.at) o.at = s.at.map(a => +(T(a) - start).toFixed(3));
    if (s.cue != null) o.cue = +(T(s.cue) - start).toFixed(3);
    if (s.textAt != null) o.textAt = +(T(s.textAt) - start).toFixed(3);
    if (s.lineAt) o.lineAt = s.lineAt.map(a => a == null ? null : +(T(a) - start).toFixed(3));
    if (s.w && s.w.selfAt && s.w.raw) o.w = { ...s.w, selfAt: s.w.selfAt.map(a => +(T(a) - start).toFixed(3)) };
    delete o.from;
    return o;
  });
  return { seed, vo, voUrl, tempo, offset: off, scenes: out, ...(engine ? { engine } : {}), ...(bg ? { bg: { dir: bg, fps: 30, frames: Math.round(end * 30) } } : {}), ...(amb ? { amb } : {}), ...(lang ? { lang } : {}) };
}

const CTA_EN = from => ({
  type: 'cta', from,
  lines: [{ t: 'Tell us what' }, { t: 'you want to build.', g: 1 }],
  button: 'Send us a DM →',
  sub: 'No price list. Every project built from zero.',
  w: { me: 'Hi! We need a new website.', them: 'Great! Tell us what you want to build.' }
});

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
  }),
  r05_kafic_sarajevo: build({
    seed: 53, vo: 'vo/r05.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/If97SWpZAL7KqCR1EGZw/TiEzSoAi7BLJpuimAYiD/content.mp3?Expires=1796504400&KeyName=assets-cdn-key-1&Signature=394vRb82Bks4U31eH0fZRtfwmaM=', voLen: 19.23, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Za kafiće u Sarajevu', lines: [{ t: 'Najbolja kafa' }, { t: 'u gradu?', g: 1 }], sub: 'Super. Ali ko to zna?' },
      { type: 'chips', from: 4.2, at: [5.6, 6.64, 7.84, 8.88], lines: [{ t: 'Gosti vas' }, { t: 'traže na:' }],
        chips: ['Instagramu', 'Google mapama', 'TikToku', 'Vašoj web stranici'] },
      { type: 'statement', from: 10.5, lines: [{ t: 'Mi se brinemo' }, { t: 'da vas pronađu.', g: 1 }], sub: 'Reels, web meni i online rezervacije.' },
      CTA(15.62)
    ]
  }),
  r06_instagram_ne_prodaje: build({
    seed: 59, vo: 'vo/r06.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/ECn8os9Te6VFPtwHsbXt/6mvQ88qNvb6A1wVHwhuI/content.mp3?Expires=1796504400&KeyName=assets-cdn-key-1&Signature=SxCB1yvY8-SuyKM5y8uJgMddo4A=', voLen: 22.36, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Instagram provjera', lines: [{ t: 'Zašto vaš' }, { t: 'Instagram' }, { t: 'ne prodaje?', g: 1 }] },
      { type: 'chips', from: 2.3, at: [4.08, 5.68, 7.04, 8.4, 10.08], lines: [{ t: 'Najčešći razlozi:' }],
        chips: ['Nasumične objave', 'Nema strategije', 'Slabi vizuali', 'Nema poziva na akciju', 'Spori odgovori na DM'] },
      { type: 'statement', from: 11.9, lines: [{ t: 'Pratioci' }, { t: 'nisu cilj.' }, { t: 'Kupci jesu.', g: 1 }], sub: 'Strategija, sadržaj i AI video po mjeri.' },
      CTA(18.7)
    ]
  }),
  // r07: vo/r07.mp3 is the voUrl take with every pause >0.24 s shortened to 0.24 s (keeps the reel under 22 s).
  r07_prije_poslije: build({
    seed: 61, vo: 'vo/r07.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/7re4NH12E3bMgNKt7dJv/GEtoM0lPbguvEf4WScsf/content.mp3?Expires=1796504400&KeyName=assets-cdn-key-1&Signature=X6PL5mLX0O-Jhi3gFzSusvV4t2o=', voLen: 22.99, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Prije / poslije', lines: [{ t: 'Ista firma.' }, { t: 'Nova stranica.', g: 1 }], sub: 'Evo šta se promijeni.' },
      { type: 'versus', from: 3.4, left: 'PRIJE', right: 'POSLIJE', at: [3.55, 5.85, 8.1, 10.12, 12.4, 14.15],
        rows: [['8 s učitavanja', 'Ispod 1 sekunde'], ['Tekst svuda', 'Jedna jasna poruka'], ['Kontakt nigdje', 'Jedan klik do upita']] },
      { type: 'statement', from: 16.2, lines: [{ t: 'Ne krpimo' }, { t: 'stare stranice.' }, { t: 'Gradimo nove.', g: 1 }] },
      CTA(19.2)
    ]
  }),
  r08_berbernica: build({
    seed: 67, vo: 'vo/r08.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/2cgO2aAThUU0gp8SB4v9/3AXsSWkKN5hy1ofyedaY/content.mp3?Expires=1796504400&KeyName=assets-cdn-key-1&Signature=Lqvo8UM6es6u-UF9NinE3RlpmrU=', voLen: 16.77, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Sarajevo · Berbernica', lines: [{ t: 'Prazna' }, { t: 'stolica?' }, { t: 'Riješeno.', g: 1 }], sub: 'Primjer kampanje za berbernicu.' },
      { type: 'steps', from: 4.3, at: [5.36, 6.64, 7.76, 8.8], lines: [{ t: 'Šta gradimo?' }],
        steps: [['Online termini', 'Rezervacija u dva klika'], ['Reels kampanja', 'Vaši rezovi, u pokretu'], ['Google profil', 'Da vas nađu u blizini'], ['Podsjetnici', 'Klijent se vraća sam']] },
      { type: 'statement', from: 10.4, lines: [{ t: 'Vi šišate.' }, { t: 'Mi punimo' }, { t: 'kalendar.', g: 1 }] },
      CTA(13.05)
    ]
  }),
  r09_ideja_aplikacija: build({
    seed: 71, vo: 'vo/r09.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/faEPuqDG3aYy310JdSNd/tHO7MXhz570Cg873c956/content.mp3?Expires=1796504400&KeyName=assets-cdn-key-1&Signature=qrILIJF4d2GCBJhoIYh0gzcQA_s=', voLen: 16.27, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Od ideje do aplikacije', lines: [{ t: 'Imate' }, { t: 'ideju za' }, { t: 'aplikaciju?', g: 1 }], sub: 'Evo kako postaje proizvod.' },
      { type: 'steps', from: 3.95, at: [5.44, 6.32, 7.24, 8.08], lines: [{ t: 'Put do lansiranja' }],
        steps: [['Ideja', 'Cilj i korisnici, jasno'], ['Prototip', 'Klikabilan dizajn prije koda'], ['Razvoj', 'iOS, Android i web'], ['Lansiranje', 'App Store, Google Play i rast']] },
      { type: 'statement', from: 9.1, lines: [{ t: 'Bez šablona.' }, { t: 'Vaša ideja,' }, { t: 'vaš proizvod.', g: 1 }] },
      CTA(12.65)
    ]
  }),
  r10_bez_cjenovnika: build({
    seed: 73, vo: 'vo/r10.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/z4UFCpVwLfO3WxNhghfM/Rt6Xiwq94jFvuXO66X1J/content.mp3?Expires=1796504400&KeyName=assets-cdn-key-1&Signature=--5HGIiXwmDE8PdAiauVH3W0WFQ=', voLen: 19.15, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Aethera manifest', lines: [{ t: 'Zašto nemamo' }, { t: 'cjenovnik?', g: 1 }] },
      { type: 'statement', from: 2.0, lines: [{ t: 'Vaš biznis' }, { t: 'nije paket.', g: 1 }] },
      { type: 'chips', from: 4.7, at: [6.0, 7.44, 9.04, 10.24], lines: [{ t: 'Prvo pitamo:' }],
        chips: ['Ko su vaši kupci?', 'Šta želite postići?', 'Gdje ste sada?', 'Šta vas koči?'] },
      { type: 'statement', from: 11.5, lines: [{ t: 'Tek onda' }, { t: 'gradimo.', g: 1 }], sub: 'Od nule. Samo za vas.' },
      CTA(15.45)
    ]
  }),
  r17_nekretnine: build({
    seed: 79, vo: 'vo/r17.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/JNyObel37m3AEPxv2YbQ/xeDow9hhtyVpzi72atqA/content.mp3?Expires=1796763600&KeyName=assets-cdn-key-1&Signature=qvwUZ_H3HizTjBHLhwUiBtSRMW4=', voLen: 19.8, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Sarajevo · Nekretnine', lines: [{ t: 'Tri mutne' }, { t: 'slike.' }, { t: 'Nula poziva.', g: 1 }], sub: 'Ovako se stanovi ne prodaju.' },
      { type: 'steps', from: 4.7, at: [5.95, 7.33, 9.5, 11.08], lines: [{ t: 'Šta gradimo?' }],
        steps: [['Video obilazak', 'Stan u pokretu, prije posjete'], ['Stranica za oglas', 'Svaka nekretnina, svoj link'], ['Upit na klik', 'Kupac se javlja odmah'], ['Reels kampanja', 'Do pravih kupaca u gradu']] },
      { type: 'statement', from: 12.6, lines: [{ t: 'Vi pokazujete.' }, { t: 'Mi dovodimo' }, { t: 'kupce.', g: 1 }] },
      CTA(16.1)
    ]
  }),
  r18_excel_softver: build({
    seed: 83, vo: 'vo/r18.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/Q1j3GFpfTNsJjUxwcyyK/1Hoqq88hj6282dyG24Ce/content.mp3?Expires=1796763600&KeyName=assets-cdn-key-1&Signature=NdRKbaQVmtosflSLIG9VZmFhewQ=', voLen: 21.47, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Softver po mjeri', lines: [{ t: 'Još vodite' }, { t: 'firmu u' }, { t: 'Excelu?', g: 1 }], sub: 'Pet tabela. Tri verzije. Nijedna tačna.' },
      { type: 'versus', from: 5.45, left: 'SADA', right: 'SA NAMA', at: [5.7, 6.72, 8.3, 9.65, 11.9, 13.3],
        rows: [['Ručni unos', 'Automatski podaci'], ['Mailovi i pozivi', 'Jedan sistem za tim'], ['Izvještaj 7 dana', 'Izvještaj za sekundu']] },
      { type: 'statement', from: 14.9, lines: [{ t: 'Softver' }, { t: 'napravljen' }, { t: 'samo za vas.', g: 1 }], sub: 'Ne za svakoga. Za vaš način rada.' },
      CTA(17.5)
    ]
  }),
  r19_hotel_turisti: build({
    seed: 89, vo: 'vo/r19.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/xVwtPOyqqLHx0fkzz32V/E0BhUXotGZ4Z29ImcBT9/content.mp3?Expires=1796763600&KeyName=assets-cdn-key-1&Signature=nb7JtAcmEvHjxfLP2sZaRSVd0gY=', voLen: 19.88, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Sarajevo · Turizam', lines: [{ t: 'Sarajevo je' }, { t: 'pun turista.' }, { t: 'A vaš hotel?', g: 1 }] },
      { type: 'chips', from: 3.2, at: [4.78, 6.55, 8.04, 9.95, 11.16], lines: [{ t: 'Šta gosti' }, { t: 'traže?' }],
        chips: ['Stranicu na 3 jezika', 'Direktnu rezervaciju', 'Video soba i pogleda', 'Brze odgovore', 'Mjesto na mapi'] },
      { type: 'statement', from: 12.74, lines: [{ t: 'Manje provizija.' }, { t: 'Više direktnih' }, { t: 'gostiju.', g: 1 }], sub: 'Web, rezervacije i AI video za vaš smještaj.' },
      CTA(15.85)
    ]
  }),
  r20_restoran_oci: build({
    seed: 97, vo: 'vo/r20.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/03453057f91b4981a8bb0efebdc1cb09/content_generation/FnvkAY67S1YzJYd8eBI1/ztf18SxDGpr7sYTgLkE7/content.mp3?Expires=1796763600&KeyName=assets-cdn-key-1&Signature=MtPHWp6DS1mltJU3CW_at45lhVI=', voLen: 18.99, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Za restorane', lines: [{ t: 'Gosti' }, { t: 'prvo jedu' }, { t: 'očima.', g: 1 }], sub: 'A vaš meni je mutni PDF.' },
      { type: 'steps', from: 4.8, at: [6.03, 7.94, 9.9, 11.81], lines: [{ t: 'Šta gradimo?' }],
        steps: [['Digitalni meni', 'QR na stolu, slika svakog jela'], ['AI video jela', 'Reels od kojih se ogladni'], ['Web stranica', 'Meni, lokacija, rezervacija'], ['Instagram plan', 'Objave svake sedmice']] },
      { type: 'statement', from: 13.1, lines: [{ t: 'Neka ogladne' }, { t: 'prije nego' }, { t: 'što uđu.', g: 1 }] },
      CTA(15.3)
    ]
  }),
  r21_tri_greske_sajt: build({
    seed: 101, vo: 'vo/r21.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/uivJXHFGX4uf0MnsjSB0/oaAYq9pu1a8QN7K1guOB/content.mp3?Expires=1797109200&KeyName=assets-cdn-key-1&Signature=TJAqSCj8MSh_0k4wjNOQs_GrfFQ=', voLen: 21.97, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Provjera stranice', lines: [{ t: 'Vaša stranica' }, { t: 'ima 3 greške.', g: 1 }], sub: 'Popravite ih danas.' },
      { type: 'steps', from: 4.2, at: [4.35, 7.44, 10.44], lines: [{ t: 'Najčešće greške' }],
        steps: [['Broj se ne može kliknuti', 'Kupac s mobitela odustane'], ['Nema mape ni radnog vremena', 'Ne znaju gdje ste ni kada'], ['Nema jasnog dugmeta', 'Posjetilac ne zna šta dalje']] },
      { type: 'statement', from: 13.45, lines: [{ t: 'Male greške.' }, { t: 'Veliki' }, { t: 'gubici.', g: 1 }], sub: 'Gradimo stranice bez njih. Od nule.' },
      CTA(18.3)
    ]
  }),
  r22_stomatolog_strah: build({
    seed: 103, vo: 'vo/r22.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/8kCVXJdLLjZDpf8Y0Afm/GgiEnFxLTcQc4ChRSKVC/content.mp3?Expires=1797109200&KeyName=assets-cdn-key-1&Signature=04Nrof7HuakRbOtuQOPgkOSMqm0=', voLen: 20.61, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Sarajevo · Stomatolozi', lines: [{ t: 'Strah od' }, { t: 'zubara?', g: 1 }], sub: 'Počinje prije prvog termina.' },
      { type: 'steps', from: 3.3, at: [5.28, 7.2, 9.44, 11.92], lines: [{ t: 'Šta gradimo?' }],
        steps: [['Video upoznavanja', 'Doktor i ordinacija, prije posjete'], ['Online termin', 'Bez poziva, bez čekanja'], ['Jasna stranica', 'Usluge, tim i lokacija'], ['Podsjetnik', 'Poruka dan prije termina']] },
      { type: 'statement', from: 14.1, lines: [{ t: 'Manje straha.' }, { t: 'Više' }, { t: 'pacijenata.', g: 1 }] },
      CTA(16.75)
    ]
  }),
  // r23: vo/r23.mp3 is the voUrl take with every pause >0.24 s shortened to 0.24 s (keeps the reel under 22 s).
  r23_ai_video_snimanje: build({
    seed: 107, vo: 'vo/r23.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/fMunzc4bGdIbc4nVXc09/VYXlM4vuiLvijrZjrCFN/content.mp3?Expires=1797109200&KeyName=assets-cdn-key-1&Signature=Gl8-D05R4pXuWkvih8rJ2KHAgrg=', voLen: 21.94, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'AI video · Iza kulisa', lines: [{ t: 'Reklama' }, { t: 'bez snimanja?', g: 1 }], sub: 'Da. Evo razlike.' },
      { type: 'versus', from: 3.0, left: 'SNIMANJE', right: 'AI + KOD', at: [3.15, 5.45, 7.2, 9.2, 10.7, 12.65],
        rows: [['Ekipa i studio', 'Ideja i kod'], ['Dani na setu', 'Bez kamere'], ['Jedan format', 'Verzija za svaku mrežu']] },
      { type: 'statement', from: 14.9, lines: [{ t: 'Vaša priča.' }, { t: 'Bez kamere.' }, { t: 'Bez granica.', g: 1 }] },
      CTA(18.2)
    ]
  }),
  r24_kartica_aplikacija: build({
    seed: 109, vo: 'vo/r24.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/NUKXsW4NmGVu2Ar50cwp/aW5p8ctvLtqktOBthvQh/content.mp3?Expires=1797109200&KeyName=assets-cdn-key-1&Signature=QZ8AAm4N7pdvOOHf9cI_6WcThPg=', voLen: 21.16, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Sarajevo · Kafići', lines: [{ t: 'Kartica s' }, { t: 'pečatima?' }, { t: 'Izgubljena.', g: 1 }], sub: 'Aplikacija se ne gubi.' },
      { type: 'steps', from: 4.35, at: [6.08, 9.2, 11.04, 13.16], lines: [{ t: 'Vaša aplikacija' }],
        steps: [['Digitalni pečati', 'Svaka kafa se broji sama'], ['Obavijesti', 'Nova ponuda, ravno u telefon'], ['Narudžba unaprijed', 'Kafa čeka, bez reda'], ['Vaš brend', 'Vaše boje, vaše ime']] },
      { type: 'statement', from: 15.05, lines: [{ t: 'Gosti se' }, { t: 'vraćaju.' }, { t: 'Sami.', g: 1 }] },
      CTA(17.5)
    ]
  }),
  r25_restoran_dostava: build({
    seed: 113, vo: 'vo/r25.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/SHgVoe2fd2l4kiABGX11/tJsV3B1LeMb6Lu9u527Y/content.mp3?Expires=1797368400&KeyName=assets-cdn-key-1&Signature=qqw56Jd1klx54Al3dxSO16ZVAns=', voLen: 22.91, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Sarajevo · Restorani', lines: [{ t: 'Dostava' }, { t: 'jede vašu' }, { t: 'zaradu?', g: 1 }], sub: 'Provizija na svaku narudžbu.' },
      { type: 'steps', from: 4.3, at: [6.24, 8.8, 11.84, 13.65], lines: [{ t: 'Vaša narudžba' }],
        steps: [['Vlastita stranica', 'Meni i narudžba, bez posrednika'], ['Plaćanje online', 'Ili gotovinom na vratima'], ['Popust za stalne goste', 'Ko se vraća, plaća manje'], ['Obavijest', 'Gost zna kad hrana krene']] },
      { type: 'statement', from: 15.7, lines: [{ t: 'Vaši gosti.' }, { t: 'Vaša narudžba.' }, { t: 'Vaša zarada.', g: 1 }] },
      CTA(19.25)
    ]
  }),
  // r26: vo/r26.mp3 is the voUrl take with every pause >0.24 s shortened to 0.24 s (keeps the reel under 22 s).
  r26_bio_tri_greske: build({
    seed: 127, vo: 'vo/r26.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/JRx9gR6ilnax6YOdosl0/xGK3SOs16eGxD7v2dTtQ/content.mp3?Expires=1797368400&KeyName=assets-cdn-key-1&Signature=IqBwD7Y_oKPsSz8H3UEhLf2tiMc=', voLen: 23.33, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Instagram provjera', lines: [{ t: 'Vaš bio' }, { t: 'tjera' }, { t: 'kupce.', g: 1 }], sub: 'Tri greške. Popravite ih danas.' },
      { type: 'steps', from: 4.69, at: [4.8, 8.93, 12.31], lines: [{ t: 'Greške u biju' }],
        steps: [['Ne kaže šta radite', '„Dobrodošli” nije usluga'], ['Nema grada', 'Kupac ne zna da ste blizu'], ['Nema poziva na akciju', 'Ni link, ni „pišite nam”']] },
      { type: 'statement', from: 16.29, lines: [{ t: 'Jedna rečenica.' }, { t: 'Jedan grad.' }, { t: 'Jedan poziv.', g: 1 }], sub: 'Tako počinje profil koji prodaje.' },
      CTA(19.73)
    ]
  }),
  r27_webshop_prije_poslije: build({
    seed: 131, vo: 'vo/r27.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/BGixbIF7Z5v4HXRsFWFN/EgyhCnBzcIpEHch1RiGV/content.mp3?Expires=1797368400&KeyName=assets-cdn-key-1&Signature=03zYHOyxCPHcGE-mf9reFC4Vi3Q=', voLen: 20.51, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Prije / poslije · Web shop', lines: [{ t: 'Prodajete' }, { t: 'preko DM-a?', g: 1 }], sub: 'Evo šta se promijeni s web shopom.' },
      { type: 'versus', from: 3.84, left: 'PRIJE', right: 'WEB SHOP', at: [3.9, 5.2, 7.44, 8.8, 10.72, 12.0],
        rows: [['Pitanja o cijeni', 'Cijena uz svaki artikal'], ['Narudžba u poruci', 'Korpa i plaćanje'], ['Zalihe u glavi', 'Zalihe se broje same']] },
      { type: 'statement', from: 13.7, lines: [{ t: 'Vi pakujete.' }, { t: 'Shop prodaje' }, { t: 'i noću.', g: 1 }] },
      CTA(16.75)
    ]
  }),
  // r28: vo/r28.mp3 is the voUrl take with every pause >0.24 s shortened to 0.24 s (keeps the reel under 22 s).
  r28_slika_u_video: build({
    seed: 137, vo: 'vo/r28.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/yXGayVzCicPWewmXn8OO/vldvBQlm5Dk1AGwlrFze/content.mp3?Expires=1797368400&KeyName=assets-cdn-key-1&Signature=b234DzWAafZIg_KFBNri6NW3pl8=', voLen: 21.97, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'AI video · Iza kulisa', lines: [{ t: 'Jedna' }, { t: 'fotografija.' }, { t: 'Cijela reklama.', g: 1 }], sub: 'Evo kako to radimo.' },
      { type: 'steps', from: 3.77, at: [3.85, 7.05, 9.79, 12.45], lines: [{ t: 'Od slike do videa' }],
        steps: [['Fotografija', 'Vaš proizvod, jedan snimak'], ['Scena', 'AI gradi prostor oko njega'], ['Pokret', 'Kamera, svjetlo i ritam'], ['Verzije', 'Reels, TikTok i Stories']] },
      { type: 'statement', from: 15.46, lines: [{ t: 'Bez studija.' }, { t: 'Vaš proizvod' }, { t: 'u glavnoj ulozi.', g: 1 }] },
      CTA(18.56)
    ]
  }),
  r29_isti_sablon: build({
    seed: 139, vo: 'vo/r29.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/rj5uz9t1EAzQkzuuBte9/5MbWjlyHbmm5LmLqTrKs/content.mp3?Expires=1797368400&KeyName=assets-cdn-key-1&Signature=ZFkbS2dZbSM9SiloZZTQuxbkUQ0=', voLen: 21.32, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Aethera manifest', lines: [{ t: 'Ista tema.' }, { t: 'Isti font.' }, { t: 'Ista slika.', g: 1 }], sub: 'Hiljade stranica izgledaju isto.' },
      { type: 'statement', from: 6.0, lines: [{ t: 'Šablon vas' }, { t: 'čini' }, { t: 'nevidljivim.', g: 1 }] },
      { type: 'chips', from: 8.25, at: [10.0, 11.12, 12.48, 13.76], lines: [{ t: 'Zato gradimo' }, { t: 'oko vas:' }],
        chips: ['Vaše priče', 'Vaših kupaca', 'Vašeg grada', 'Vašeg stila'] },
      { type: 'statement', from: 15.15, lines: [{ t: 'Od nule.' }, { t: 'Svaki put.', g: 1 }] },
      CTA(17.5)
    ]
  }),
  r30_prva_verzija: build({
    seed: 149, vo: 'vo/r30.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/UVQMXyqEt8vRNiLPlM3R/wXagTP2ImLxfPpltmrEo/content.mp3?Expires=1797368400&KeyName=assets-cdn-key-1&Signature=d_oPntNQKbpzmHHzRVCPgiQJgjo=', voLen: 21.47, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Od ideje do aplikacije', lines: [{ t: 'Ne gradite' }, { t: 'sve' }, { t: 'odjednom.', g: 1 }], sub: 'Najčešća greška s novom aplikacijom.' },
      { type: 'versus', from: 4.9, left: 'SVE ODMAH', right: 'PRVA VERZIJA', at: [4.96, 7.2, 8.56, 10.48, 11.92, 13.6],
        rows: [['20 funkcija', 'Jedna ključna'], ['Godina razvoja', 'Brzo do korisnika'], ['Nagađanje', 'Mišljenje korisnika']] },
      { type: 'statement', from: 14.9, lines: [{ t: 'Prvo radi.' }, { t: 'Onda raste.', g: 1 }], sub: 'Od ideje do proizvoda, korak po korak.' },
      CTA(17.55)
    ]
  }),
  r31_pratioci_poruke: build({
    seed: 151, vo: 'vo/r31.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/bVuZbIhfbUYPBZrtAK6Q/kkZP6ZwAAFhI1o2NrYVX/content.mp3?Expires=1797368400&KeyName=assets-cdn-key-1&Signature=Lv4IYIjW0lVQcQBT7Wfiz7XgPLI=', voLen: 19.49, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Instagram provjera', lines: [{ t: '1.000' }, { t: 'pratilaca.' }, { t: '0 poruka.', g: 1 }], sub: 'Poznato?' },
      { type: 'chips', from: 3.93, at: [5.28, 6.8, 8.0, 9.6, 11.04], lines: [{ t: 'Šta nedostaje?' }],
        chips: ['Jasna ponuda', 'Vaši radovi', 'Lice iza brenda', 'Recenzije kupaca', 'Razlog da pišu'] },
      { type: 'statement', from: 12.8, lines: [{ t: 'Sadržaj koji' }, { t: 'vodi u DM.', g: 1 }], sub: 'Strategija, AI video i jasna ponuda.' },
      CTA(15.62)
    ]
  }),
  // r32: vo/r32.mp3 is the voUrl take with every pause >0.24 s shortened to 0.24 s (keeps the reel under 22 s).
  r32_spor_sajt: build({
    seed: 157, vo: 'vo/r32.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/6D0hNQiaMh8TlVsByCdy/zV3Q9CUkbCA2sfZ6Uimv/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=4ocaFKHn9j0eav6B2icUhSenEgY=', voLen: 23.43, tempo: 1.15, engine: 'promo.html',
    scenes: [
      { type: 'hook', from: 0, tag: 'Provjera stranice', lines: [{ t: 'Vaša stranica' }, { t: 'je spora.', g: 1 }], sub: 'Evo tri razloga.',
        w: { kind: 'loadphone', url: 'vasafirma.ba', secs: 8.4, leave: ['−1 kupac', '−1 kupac', '−1 kupac'], leaveAt: [0.8, 1.3, 1.8] } },
      { type: 'steps', from: 3.1, at: [3.16, 7.35, 11.39], lines: [{ t: 'Šta je usporava?' }], wtop: 580,
        w: { kind: 'cards', tone: 'bad', meter: { label: 'Učitavanje', unit: ' s', vals: [0.8, 3.9, 6.3, 8.4] },
          items: [{ ic: 'img', t: 'Teške slike', d: 'Fotografija od 5 MB', badge: '+3.1 s' }, { ic: 'puzzle', t: 'Previše dodataka', d: 'Svaki plugin, nova sekunda', badge: '+2.4 s' }, { ic: 'server', t: 'Slab hosting', d: 'Najjeftinije postaje najskuplje', badge: '+2.1 s' }] } },
      { type: 'statement', from: 15.39, cue: 17.4, lines: [{ t: 'Svaka sekunda' }, { t: 'košta kupca.', g: 1 }], sub: 'Gradimo brze stranice. Od nule.', wtop: 640,
        w: { kind: 'gauge', from: 8.4, to: 0.9, unit: ' s', label: 'Vrijeme učitavanja',
          toasts: [{ ic: 'cart', t: 'Nova narudžba', b: 'vasafirma.ba · upravo sada' }, { ic: 'msg', t: 'Novi upit', b: 'Kontakt forma · upravo sada' }] } },
      CTA(20.0)
    ]
  }),
  r33_teretana_januar: build({
    seed: 163, vo: 'vo/r33.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/aCq3zVlDAPESJP3mADW0/9ZoOxUEBWa8xzRq52Snz/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=wGu9GbNr-31DKzz6l72LL2_ic4M=', voLen: 22.05, tempo: 1.15, engine: 'promo.html',
    scenes: [
      { type: 'hook', from: 0, cue: 3.0, tag: 'Sarajevo · Teretane', lines: [{ t: 'Januar dolazi.' }, { t: 'Teretana' }, { t: 'spremna?', g: 1 }], wtop: 690,
        w: { kind: 'bars', labels: ['OKT', 'NOV', 'DEC', 'JAN'], vals: [0.38, 0.45, 0.32, 1], hi: 3, note: 'Najviše novih članova' } },
      { type: 'chips', from: 5.76, at: [7.52, 8.72, 10.16, 11.24, 12.52], lines: [{ t: 'Šta novi' }, { t: 'članovi traže?' }],
        caps: ['Online upis', 'Raspored treninga', 'Video prostora', 'Plaćanje karticom', 'Brz odgovor u DM'],
        w: { kind: 'blocks', brand: 'FitZona Sarajevo', logo: 'dumb', c1: '#ff4d5e', c2: '#b06ab3', items: [
          { ic: 'user', t: 'Online upis', c: '#4facfe', ui: { k: 'btn', t: 'Upiši se' } },
          { ic: 'cal', t: 'Raspored treninga', c: '#b06ab3', ui: { k: 'tag', t: 'PON · SRI · PET' } },
          { ic: 'play', t: 'Video prostora', c: '#ff9a3d', ui: { k: 'play' } },
          { ic: 'card', t: 'Plaćanje karticom', c: '#3ddc97', ui: { k: 'tag', t: '•••• 4821' } },
          { ic: 'chat', t: 'Brz odgovor u DM', c: '#ff4d5e', ui: { k: 'tag', t: 'za 2 min' } }] } },
      { type: 'statement', from: 14.4, lines: [{ t: 'Novogodišnja' }, { t: 'odluka traje' }, { t: 'kratko.', g: 1 }], sub: 'Budite prvi izbor.', wtop: 720,
        w: { kind: 'notifs', time: '08:00', date: 'Ponedjeljak, 4. januar', selfAt: [0.5, 1.05, 1.6, 2.15], items: [
          { app: 'FitZona', t: 'Novi član: Amra', b: 'Online upis · paket 3 mjeseca', ic: 'user', c: '#4facfe' },
          { app: 'FitZona', t: 'Plaćeno karticom', b: 'Tarik · mjesečna članarina', ic: 'card', c: '#3ddc97' },
          { app: 'Poruke', t: 'Lejla', b: 'Ima li mjesta u grupi u 18h?', ic: 'chat', c: '#b06ab3' },
          { app: 'FitZona', t: 'Novi član: Emir', b: 'Online upis · mjesečni paket', ic: 'user', c: '#4facfe' }] } },
      CTA(18.46)
    ]
  }),
  // r34: vo/r34.mp3 is the voUrl take with every pause >0.24 s shortened to 0.24 s (keeps the reel under 22 s).
  r34_pet_jezika: build({
    seed: 167, vo: 'vo/r34.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/wMGuGDMOieVPT80LRzCZ/ZCsTYuZ3QJ8H8Qz6u9JN/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=3rbdPbNPDuHbqNDTUeZDSyHUvdg=', voLen: 23.09, tempo: 1.15, engine: 'promo.html',
    scenes: [
      { type: 'hook', from: 0, tag: 'AI video · Iza kulisa', lines: [{ t: 'Jedna reklama.' }, { t: 'Pet jezika.', g: 1 }], sub: 'Za turiste iz cijelog svijeta.', wtop: 690,
        w: { kind: 'langs', lines: [['BS', 'Dobrodošli u Sarajevo'], ['EN', 'Welcome to Sarajevo'], ['DE', 'Willkommen in Sarajevo'], ['TR', "Saraybosna'ya hoş geldiniz"], ['IT', 'Benvenuti a Sarajevo']] } },
      { type: 'steps', from: 4.22, at: [5.33, 7.93, 10.77, 13.1], lines: [{ t: 'Kako to radimo?' }], wtop: 580,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'text', t: 'Scenarij', d: 'Prilagođen svakom tržištu', badge: 'check' },
          { ic: 'mic', t: 'AI glas', d: 'Prirodan na svakom jeziku', badge: 'check' },
          { ic: 'subs', t: 'Titlovi', d: 'Za gledanje bez zvuka', badge: 'check' },
          { ic: 'frames', t: 'Formati', d: 'Reels, TikTok i YouTube', badge: 'check' }] } },
      { type: 'statement', from: 15.92, lines: [{ t: 'Bez novog' }, { t: 'snimanja.', g: 1 }], sub: 'Gost vas razumije na svom jeziku.', wtop: 640,
        w: { kind: 'formats', lines: [['EN', 'Welcome to Sarajevo'], ['DE', 'Willkommen in Sarajevo'], ['TR', "Saraybosna'ya hoş geldiniz"]] } },
      CTA(19.55)
    ]
  }),
  r35_istaknute_price: build({
    seed: 173, vo: 'vo/r35.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/xOX2YKSFvayTDBsEOTsq/Pd4dUK67SUrdafneoy7q/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=1gNeLXm943_1q1UwaxQf4CL9ESw=', voLen: 19.72, tempo: 1.1, engine: 'promo.html',
    scenes: [
      { type: 'hook', from: 0, tag: 'Instagram provjera', lines: [{ t: 'Vaše istaknute' }, { t: 'priče su' }, { t: 'prazne?', g: 1 }], wtop: 690,
        w: { kind: 'insta', mode: 'empty', handle: 'salon.lejla', name: 'Salon Lejla · Sarajevo', ini: 'L', hl: [{ l: 'Usluge', ic: 'grid', c: '#4facfe' }, { l: 'Radovi', ic: 'img', c: '#b06ab3' }, { l: 'Recenzije', ic: 'star', c: '#ffb347' }, { l: 'Naručite', ic: 'cart', c: '#2fbf84' }, { l: 'Lokacija', ic: 'pin', c: '#ff4d5e' }], leave: ['Otišao bez poruke', 'Otišla bez poruke'], leaveAt: [1.3, 2.3] } },
      { type: 'chips', from: 4.8, at: [6.16, 7.0, 8.12, 9.12, 10.28], lines: [{ t: 'Šta tu' }, { t: 'mora biti?' }],
        caps: ['Usluge', 'Vaši radovi', 'Recenzije', 'Kako naručiti', 'Lokacija'],
        w: { kind: 'insta', mode: 'fill', handle: 'salon.lejla', name: 'Salon Lejla · Sarajevo', ini: 'L', hl: [{ l: 'Usluge', ic: 'grid', c: '#4facfe' }, { l: 'Radovi', ic: 'img', c: '#b06ab3' }, { l: 'Recenzije', ic: 'star', c: '#ffb347' }, { l: 'Naručite', ic: 'cart', c: '#2fbf84' }, { l: 'Lokacija', ic: 'pin', c: '#ff4d5e' }] } },
      { type: 'statement', from: 11.44, lines: [{ t: 'Vaša mala' }, { t: 'web stranica.', g: 1 }], sub: 'Istaknute priče. Iskoristite ih.', wtop: 640,
        w: { kind: 'insta', mode: 'full', handle: 'salon.lejla', name: 'Salon Lejla · Sarajevo', ini: 'L', hl: [{ l: 'Usluge', ic: 'grid', c: '#4facfe' }, { l: 'Radovi', ic: 'img', c: '#b06ab3' }, { l: 'Recenzije', ic: 'star', c: '#ffb347' }, { l: 'Naručite', ic: 'cart', c: '#2fbf84' }, { l: 'Lokacija', ic: 'pin', c: '#ff4d5e' }], banAt: [0.6, 1.9],
          banners: [{ t: 'Nova poruka', b: 'Može termin u petak u 17h?' }, { t: 'Nova poruka', b: 'Vidjela sam radove, super!' }] } },
      CTA(15.92)
    ]
  }),
  r36_aplikacija_ili_web: build({
    seed: 179, vo: 'vo/r36.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/z4ljWdBmtMmmeWeRubJe/yf3OWocu6MxSiqmdpkcp/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=a5Ux2GboqgDJ4JvB8IYgCJAc8-w=', voLen: 22.44, tempo: 1.15, engine: 'promo.html',
    scenes: [
      { type: 'hook', from: 0, cue: 1.65, tag: 'Od ideje do aplikacije', lines: [{ t: 'Treba vam' }, { t: 'aplikacija?' }, { t: 'Možda ne.', g: 1 }], wtop: 690,
        w: { kind: 'home', label: 'Vaša app' } },
      { type: 'chips', from: 5.28, at: [6.8, 8.8, 10.48], lines: [{ t: 'Aplikacija ima' }, { t: 'smisla kad:' }],
        caps: ['Kupci dolaze svaki dan', 'Trebaju obavijesti', 'Mora raditi offline'],
        w: { kind: 'notifs', time: '07:45', date: 'Utorak, 22. decembar', items: [
          { app: 'Kafa & Co', t: 'Vaša jutarnja kafa', b: 'Spremna za 5 min · 7. pečat', ic: 'heart', c: '#ff9a3d' },
          { app: 'Kafa & Co', t: 'Termin sutra u 10:00', b: 'Podsjetnik za rezervaciju', ic: 'bell', c: '#4facfe' },
          { app: 'Kafa & Co', t: 'Radi i bez interneta', b: 'Kartica i pečati offline', ic: 'wifioff', c: '#b06ab3' }] } },
      { type: 'statement', from: 13.04, cue: 15.9, lines: [{ t: 'Inače?' }, { t: 'Brza stranica' }, { t: 'je dovoljna.', g: 1 }], wtop: 690,
        w: { kind: 'site', brand: 'Kafa & Co', head: 'Kafa za ponijeti, bez čekanja.', tag: 'Naruči online, pokupi za 5 min.', btn: 'Naruči online', speed: '0.9 s',
          feats: [{ ic: 'clock', t: 'Otvoreno 07–22', c: '#4facfe' }, { ic: 'pin', t: 'Ferhadija, Sarajevo', c: '#ff4d5e' }],
          toasts: [{ ic: 'cart', t: 'Nova narudžba', b: 'Kafa & Co · upravo sada' }] } },
      CTA(18.64)
    ]
  }),
  r37_lijepo_nije_dovoljno: build({
    seed: 181, vo: 'vo/r37.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/0YmU5YOfyhRHUVxcSZif/2oUEIcbEn0kd178Ol1xy/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=jhtmPtYZvflQQapBOcMlsCB1SJs=', voLen: 21.32, tempo: 1.1, engine: 'promo.html',
    scenes: [
      { type: 'hook', from: 0, tag: 'Aethera manifest', lines: [{ t: 'Lijepo' }, { t: 'nije' }, { t: 'dovoljno.', g: 1 }], wtop: 690,
        w: { kind: 'loadphone', fancy: true, url: 'lijepasamo.ba', secs: 6.5, leave: ['−1 kupac', '−1 kupac'], leaveAt: [1.4, 2.3] } },
      { type: 'versus', from: 4.16, left: 'SAMO LIJEPO', right: 'RADI', at: [4.37, 5.84, 7.36, 8.64, 10.56, 11.44],
        rows: [['Animacije', 'Brzina'], ['Moderan font', 'Jasna poruka'], ['Lajkovi', 'Upiti i prodaja']],
        w: { kind: 'split', brand: 'Studio M', head: 'Namještaj po mjeri', btn: 'Pošalji upit', counts: [3, 8, 14] } },
      { type: 'statement', from: 13.84, lines: [{ t: 'Dizajn koji' }, { t: 'prodaje.', g: 1 }], sub: 'Svaki projekat od nule.', wtop: 640,
        w: { kind: 'notifs', time: '19:30', date: 'Utorak, 22. decembar', selfAt: [0.5, 1.15, 1.8], items: [
          { app: 'Studio M', t: 'Novi upit', b: 'Ugaona garnitura, 3 m', ic: 'msg', c: '#4facfe' },
          { app: 'Studio M', t: 'Nova narudžba', b: 'Trpezarijski sto · hrast', ic: 'cart', c: '#3ddc97' },
          { app: 'Studio M', t: 'Novi upit', b: 'Kuhinja po mjeri, Ilidža', ic: 'msg', c: '#4facfe' }] } },
      CTA(17.68)
    ]
  }),
  // c01-c08: 3D city films. Background = Blender scene animated by pro_real/city (frames in bg/<key>/), ad overlay on top.
  c01_mostar: build({
    seed: 191, vo: 'vo/c01.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/8hd8BYGUNCa3ZzptjmoY/SWcidssiuhHNZmZKWwgs/content.mp3?Expires=1797930000&KeyName=assets-cdn-key-1&Signature=x9QydWruVCOh0XHdpzgW62-3z50=', voLen: 17.24, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c01_mostar', amb: 'river:0.9,birds:0.5,wind:0.25,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.15, at: [1.05, 2.25], tag: 'Bosna i Hercegovina', title: 'Mostar', lines: [{ t: 'Stari most.' }, { t: 'Ispod njega, Neretva.' }], ttop: 230 },
      { type: 'statement', small: true, from: 4.3, lineAt: [null, 5.86], lines: [{ t: 'Svi dođu zbog mosta.' }, { t: 'A ko dođe zbog vas?', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.56, at: [7.68, 8.88, 10.56], lines: [{ t: 'Šta gost vidi' }, { t: 'prije dolaska?', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'globe', t: 'Web stranica', d: 'Meni, lokacija i priča, na svakom jeziku', badge: 'check' },
          { ic: 'cal', t: 'Online rezervacije', d: 'Sto je zauzet prije nego što gost stigne', badge: 'check' },
          { ic: 'play', t: 'Video koji prodaje', d: 'Vaša terasa, viđena prije dolaska', badge: 'check' }] } },
      CTA(13.6)
    ]
  }),
  c02_istanbul: build({
    seed: 193, vo: 'vo/c02.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/JMKRVQWmuJr58ev0oHhp/wB7ZoluUncnh3iGzLD45/content.mp3?Expires=1797930000&KeyName=assets-cdn-key-1&Signature=FxJszIJJeUX98cIkqzmgJh0-tss=', voLen: 18.91, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c02_istanbul', amb: 'rain:1.0,wind:0.2,gulls:0.5,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.15, at: [1.05, 2.5], tag: 'Turska', title: 'Istanbul', lines: [{ t: 'Kiša nad Galatom.' }, { t: 'Grad koji nikad ne staje.' }], ttop: 230 },
      { type: 'statement', small: true, from: 4.72, lineAt: [null, 6.02, 7.4], lines: [{ t: 'Hiljade izloga.' }, { t: 'Hiljade tabli.' }, { t: 'Ko će primijetiti vašu?', g: 1 }], ttop: 250 },
      { type: 'steps', from: 9.12, at: [9.2, 10.8, 12.56], lines: [{ t: 'Šta gradimo?' }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'sparkle', t: 'Brend koji se pamti', d: 'Ime, znak i glas koji ostaju', badge: 'check' },
          { ic: 'globe', t: 'Stranica koja prodaje', d: 'Brza i jasna, napravljena od nule', badge: 'check' },
          { ic: 'play', t: 'Reklama koja zaustavi', d: 'AI video za Reels i TikTok', badge: 'check' }] } },
      CTA(15.12)
    ]
  }),
  c03_ankara: build({
    seed: 197, vo: 'vo/c03.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/UFgNmTnInAv3E6FQstaV/nr3B3IDp6OSIPe8UfmOG/content.mp3?Expires=1797930000&KeyName=assets-cdn-key-1&Signature=YurtuczudtAZqJVffz2rELHjswE=', voLen: 17.48, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c03_ankara', amb: 'wind:1.0,birds:0.3,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.15, at: [0.98, 2.2], tag: 'Turska', title: 'Ankara', lines: [{ t: 'Ovdje vjetar nosi sve' }, { t: 'što nije čvrsto.' }], ttop: 230 },
      { type: 'statement', small: true, from: 3.84, lineAt: [null, 5.22, 5.22], lines: [{ t: 'Tako je i s brendom.' }, { t: 'Bez temelja, nestane' }, { t: 's prvim vjetrom.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 8.0, at: [9.62, 10.76, 11.96], lines: [{ t: 'Mi gradimo temelj.' }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'sparkle', t: 'Identitet', d: 'Ime, logo i boje koje se pamte', badge: 'check' },
          { ic: 'globe', t: 'Web stranica', d: 'Brza i jasna, napravljena od nule', badge: 'check' },
          { ic: 'play', t: 'Sadržaj koji ostaje', d: 'Video i objave s planom', badge: 'check' }] } },
      CTA(13.76)
    ]
  }),
  c04_sarajevo: build({
    seed: 211, vo: 'vo/c04.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/NVFMRyweuRdTn9ABy0OS/1FrIdmhI9qbmTxKkmhyr/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Sar_2026-12-22T08%3A27%3A06.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Sar_2026-12-22T08%253A27%253A06.mp3&Expires=1798102800&KeyName=assets-cdn-key-1&Signature=W-ebS-YCbKqjyyxCeIZVI0p7yE4=', voLen: 17.71, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c04_sarajevo', amb: 'river:0.35,wind:0.55,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.05, 1.9], tag: 'Bosna i Hercegovina', title: 'Sarajevo', lines: [{ t: 'Snijeg pada' }, { t: 'na Vijećnicu.' }], ttop: 230 },
      { type: 'statement', small: true, from: 3.2, lineAt: [null, 4.75, 5.6], lines: [{ t: 'Grad utihne.' }, { t: 'Ali vaši kupci' }, { t: 'su na telefonu.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.0, at: [7.1, 9.78, 11.78], lines: [{ t: 'Radite li' }, { t: 'i kad sniježi?', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'globe', t: 'Web stranica', d: 'Otvorena i kad je radnja zatvorena', badge: 'check' },
          { ic: 'phone', t: 'Aplikacija', d: 'Prima narudžbe, dan i noć', badge: 'check' },
          { ic: 'play', t: 'Video', d: 'Podsjeća kupce da ste tu', badge: 'check' }] } },
      CTA(13.82)
    ]
  }),
  c05_jajce: build({
    seed: 223, vo: 'vo/c05.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/dQyaqo64sUsX4PNXqZTc/NcFVnWQe5j2df2nEE8IF/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Jaj_2026-12-22T08%3A27%3A06.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Jaj_2026-12-22T08%253A27%253A06.mp3&Expires=1798102800&KeyName=assets-cdn-key-1&Signature=e8d-8Il-x4ZFtnFt_8jcZYv4-w0=', voLen: 15.07, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c05_jajce', amb: 'river:1.0,birds:0.35,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.0, 1.68], tag: 'Bosna i Hercegovina', title: 'Jajce', lines: [{ t: 'Vodopad' }, { t: 'usred grada.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.88, lineAt: [null, 3.7, 4.98], lines: [{ t: 'Niko ne prođe' }, { t: 'a da ne pogleda.' }, { t: 'A vašu reklamu?', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.22, at: [7.28, 8.8, 9.92], lines: [{ t: 'Reklama koju' }, { t: 'ljudi pogledaju.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'play', t: 'Prvi kadar', d: 'Zaustavi palac u prvoj sekundi', badge: 'check' },
          { ic: 'sparkle', t: 'Priča', d: 'Zadrži gledaoca do kraja', badge: 'check' },
          { ic: 'msg', t: 'Ponuda', d: 'Pretvori gledaoca u poruku', badge: 'check' }] } },
      CTA(11.3)
    ]
  }),
  c06_visegrad: build({
    seed: 227, vo: 'vo/c06.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/u1u0J8mey5eOd49OKurr/vofLR21rlSx2w7EMJuJX/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Vis_2026-12-22T08%3A27%3A07.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Vi%25C5%25A1_2026-12-22T08%253A27%253A07.mp3&Expires=1798102800&KeyName=assets-cdn-key-1&Signature=PyYPG-956OXZzI42jsWanQ83IGw=', voLen: 17.32, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c06_visegrad', amb: 'river:0.4,birds:0.6,wind:0.2,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.05, 1.5], tag: 'Bosna i Hercegovina', title: 'Višegrad', lines: [{ t: 'Magla' }, { t: 'nad Drinom.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.8, lineAt: [null, 4.48, 5.88], lines: [{ t: 'Stoji više od' }, { t: 'četiri stoljeća.' }, { t: 'Jer je dobro zamišljen.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.66, at: [9.36, 10.64, 12.08], lines: [{ t: 'Tako gradimo' }, { t: 'i softver.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'shield', t: 'Čvrsta osnova', d: 'Brz i siguran sistem od prvog dana', badge: 'check' },
          { ic: 'grid', t: 'Jasna struktura', d: 'Sve na svom mjestu, bez lutanja', badge: 'check' },
          { ic: 'chart', t: 'Prostor za rast', d: 'Raste zajedno s vašim poslom', badge: 'check' }] } },
      CTA(13.54)
    ]
  }),
  c07_banjaluka: build({
    seed: 229, vo: 'vo/c07.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/DCTNAFu567SzXVhk2euz/8pRDygdNjLweXZ7iU0dj/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Ban_2026-12-22T08%3A27%3A07.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Ban_2026-12-22T08%253A27%253A07.mp3&Expires=1798102800&KeyName=assets-cdn-key-1&Signature=u6ysDqhtTaec61OYWn2CZrtPDYQ=', voLen: 17.71, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c07_banjaluka', amb: 'rain:1.0,river:0.3,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.2, 1.65], tag: 'Bosna i Hercegovina', title: 'Banja Luka', lines: [{ t: 'Kiša' }, { t: 'nad Vrbasom.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.88, lineAt: [null, 3.8, 4.88], lines: [{ t: 'Po kiši niko' }, { t: 'ne gleda izloge.' }, { t: 'Svi gledaju u telefon.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 6.62, at: [8.68, 10.32, 12.0], lines: [{ t: 'Budite tamo' }, { t: 'gdje gledaju.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'play', t: 'Reels', d: 'Zaustavi ih dok listaju', badge: 'check' },
          { ic: 'user', t: 'Profil', d: 'Za tri sekunde objasni ko ste', badge: 'check' },
          { ic: 'cart', t: 'Stranica', d: 'Pretvori posjetu u kupovinu', badge: 'check' }] } },
      CTA(13.86)
    ]
  }),
  c08_travnik: build({
    seed: 233, vo: 'vo/c08.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/u8HjJuTe4vgcG07qEmUc/Qbkq9WvjO4zYmhdmjNal/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Tra_2026-12-22T08%3A27%3A07.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Tra_2026-12-22T08%253A27%253A07.mp3&Expires=1798102800&KeyName=assets-cdn-key-1&Signature=jBBpFzaDu-Yka5x0dSatEja3UWM=', voLen: 17.08, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c08_travnik', amb: 'wind:0.9,river:0.35,birds:0.4,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.0, 2.28], tag: 'Bosna i Hercegovina', title: 'Travnik', lines: [{ t: 'Vjetar, sunce' }, { t: 'i tvrđava.' }], ttop: 230 },
      { type: 'statement', small: true, from: 3.44, lineAt: [null, 4.3, 5.8], lines: [{ t: 'Vidi se' }, { t: 'iz cijelog grada.' }, { t: 'A vaš brend?', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.68, at: [7.72, 9.44, 11.04], lines: [{ t: 'Brend koji se' }, { t: 'vidi izdaleka.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'sparkle', t: 'Logo koji se pamti', d: 'Znak koji se prepozna na prvi pogled', badge: 'check' },
          { ic: 'globe', t: 'Stranica koja se nađe', d: 'Kad vas neko traži, tu ste', badge: 'check' },
          { ic: 'chat', t: 'Kampanja o kojoj se priča', d: 'Video, objave i oglasi s planom', badge: 'check' }] } },
      CTA(13.32)
    ]
  }),
  c09_blagaj: build({
    seed: 239, vo: 'vo/c09.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/mLKHP7FrWKcf0Ktdfup0/Rx93WJugfABWPCOqP4fr/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Bla_2026-12-22T20%3A21%3A27.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Bla_2026-12-22T20%253A21%253A27.mp3&Expires=1798146000&KeyName=assets-cdn-key-1&Signature=BDiGoz8vvoThIr1bxpw95ezteFY=', voLen: 17.01, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c09_blagaj', amb: 'river:0.8,birds:0.55,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.06, 1.95], tag: 'Bosna i Hercegovina', title: 'Blagaj', lines: [{ t: 'Rijeka izvire' }, { t: 'ispod stijene.' }], ttop: 230 },
      { type: 'statement', small: true, from: 3.0, lineAt: [null, 4.05, 5.68], lines: [{ t: 'Nije kopija' }, { t: 'nijedne druge rijeke.' }, { t: 'Ni vaš posao nije.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.2, at: [8.89, 9.87, 10.98], lines: [{ t: 'Zato radimo' }, { t: 'od nule.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'grid', t: 'Bez šablona', d: 'Dizajn nastaje za vaš posao', badge: 'check' },
          { ic: 'chat', t: 'Bez cjenovnika', d: 'Ponuda prema onome što gradimo', badge: 'check' },
          { ic: 'sparkle', t: 'Ispočetka', d: 'Svaki projekat od prazne stranice', badge: 'check' }] } },
      CTA(13.1)
    ]
  }),
  c10_konjic: build({
    seed: 241, vo: 'vo/c10.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/Nmi6IZ3FFF6JObvYARPY/xxEWP3faqZPXpotFnetx/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Kon_2026-12-22T20%3A21%3A31.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Kon_2026-12-22T20%253A21%253A31.mp3&Expires=1798146000&KeyName=assets-cdn-key-1&Signature=TZKmX0ECXA8pykNf9YHST_U7R74=', voLen: 17.24, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c10_konjic', amb: 'river:0.35,wind:0.5,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.01, 1.6], tag: 'Bosna i Hercegovina', title: 'Konjic', lines: [{ t: 'Snijeg na' }, { t: 'Staroj ćupriji.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.8, lineAt: [null, 5.05, 5.9], lines: [{ t: 'Most spaja dvije obale.' }, { t: 'Šta spaja vas' }, { t: 'i vaše kupce?', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.2, at: [9.34, 10.57, 11.54], lines: [{ t: 'Mi gradimo' }, { t: 'taj most.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'globe', t: 'Web stranica', d: 'Kupac vas nađe i kad pada snijeg', badge: 'check' },
          { ic: 'user', t: 'Instagram', d: 'Svaki dan vidi šta radite', badge: 'check' },
          { ic: 'cal', t: 'Poruke i rezervacije', d: 'Jedna poruka i dogovoreno', badge: 'check' }] } },
      CTA(13.2)
    ]
  }),
  c11_neum: build({
    seed: 251, vo: 'vo/c11.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/ja6UPo9BILFyTpiPyDA4/ZjKVj37h3k1L8r8Q0taS/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Neu_2026-12-22T20%3A21%3A31.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Neu_2026-12-22T20%253A21%253A31.mp3&Expires=1798146000&KeyName=assets-cdn-key-1&Signature=5kL1bR-sNLgv-QwLs8p0SloxkPU=', voLen: 15.8, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c11_neum', amb: 'wind:1.0,gulls:0.6,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [0.89, 1.3], tag: 'Bosna i Hercegovina', title: 'Neum', lines: [{ t: 'Bura' }, { t: 'nad morem.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.2, lineAt: [null, 4.05, 4.8], lines: [{ t: 'More ne stoji mirno.' }, { t: 'Ni vaš profil' }, { t: 'ne smije.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 5.6, at: [7.15, 8.38, 9.96], lines: [{ t: 'Mi ga' }, { t: 'pokrećemo.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'cal', t: 'Plan objava', d: 'Svaki dan razlog da vas prate', badge: 'check' },
          { ic: 'play', t: 'Reels koji se gleda', d: 'Talas pregleda, ne mirno more', badge: 'check' },
          { ic: 'msg', t: 'Odgovor na svaku poruku', d: 'Nijedan upit ne ostane bez odgovora', badge: 'check' }] } },
      CTA(11.8)
    ]
  }),
  c12_pocitelj: build({
    seed: 257, vo: 'vo/c12.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/rEMQf9yZUfgvq4odtWQI/XrDqpINFWEGBd130VTWz/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Poc_2026-12-22T20%3A21%3A31.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Po%25C4%258D_2026-12-22T20%253A21%253A31.mp3&Expires=1798146000&KeyName=assets-cdn-key-1&Signature=pBiBe08hg4FoVzLUIvUih9A7q9k=', voLen: 16.51, tempo: 1.0, engine: 'promo.html',
    off: 1.2, tail: 1.5, bg: 'bg/c12_pocitelj', amb: 'river:0.4,birds:0.7,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.06, 1.9], tag: 'Bosna i Hercegovina', title: 'Počitelj', lines: [{ t: 'Zalazak sunca' }, { t: 'nad Neretvom.' }], ttop: 230 },
      { type: 'statement', small: true, from: 3.1, lineAt: [null, 4.5, 5.51], lines: [{ t: 'Građen kamen' }, { t: 'po kamen.' }, { t: 'Zato i danas stoji.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 7.0, at: [9.85, 10.66, 11.59], lines: [{ t: 'I mi gradimo' }, { t: 'korak po korak.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'sparkle', t: 'Ideja', d: 'Slušamo šta vam treba', badge: 'check' },
          { ic: 'grid', t: 'Dizajn', d: 'Vidite proizvod prije prve linije koda', badge: 'check' },
          { ic: 'phone', t: 'Lansiranje', d: 'Proizvod u rukama vaših kupaca', badge: 'check' }] } },
      CTA(12.7)
    ]
  }),
  c09_blagaj_en: build({
    seed: 263, vo: 'vo/c09en.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/RSvk6EqP2DRLoupxuvrV/vg7blndWkBO5uaJ0CTML/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Bla_2026-12-23T09%3A16%3A38.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Bla_2026-12-23T09%253A16%253A38.mp3&Expires=1798192800&KeyName=assets-cdn-key-1&Signature=Ju9Inr3XOBGlkUVP7e6hPQMte7Q=', voLen: 14.99, tempo: 1.0, engine: 'promo.html', lang: 'en',
    off: 1.2, tail: 1.5, bg: 'bg/c09_blagaj_en', amb: 'river:0.8,birds:0.55,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.12, 2.1], tag: 'Bosnia and Herzegovina', title: 'Blagaj', lines: [{ t: 'A river rises' }, { t: 'from under the rock.' }], ttop: 230 },
      { type: 'statement', small: true, from: 3.3, lineAt: [null, 4.16, 5.44, 5.44], lines: [{ t: 'It copies' }, { t: 'no other river.' }, { t: 'Neither does', g: 1 }, { t: 'your business.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 6.8, at: [8.56, 9.44, 10.56], lines: [{ t: 'So we build' }, { t: 'from zero.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'grid', t: 'No templates', d: 'Design made for your business', badge: 'check' },
          { ic: 'chat', t: 'No price list', d: 'A quote based on what we build', badge: 'check' },
          { ic: 'sparkle', t: 'From scratch', d: 'Every project starts on a blank page', badge: 'check' }] } },
      CTA_EN(12.5)
    ]
  }),
  c10_konjic_en: build({
    seed: 269, vo: 'vo/c10en.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/Nil1oe599sDksUYQbAKi/fwG5XgFR80uoO3b7jqiU/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Kon_2026-12-23T09%3A16%3A37.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Kon_2026-12-23T09%253A16%253A37.mp3&Expires=1798192800&KeyName=assets-cdn-key-1&Signature=IvLBuVMYlateGXuDsKIe9-Kdho0=', voLen: 14.45, tempo: 1.0, engine: 'promo.html', lang: 'en',
    off: 1.2, tail: 1.5, bg: 'bg/c10_konjic_en', amb: 'river:0.35,wind:0.5,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [0.96, 1.6], tag: 'Bosnia and Herzegovina', title: 'Konjic', lines: [{ t: 'Snow on the' }, { t: 'Old Bridge.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.5, lineAt: [null, 3.52, 4.56, 5.36], lines: [{ t: 'A bridge connects' }, { t: 'two banks.' }, { t: 'What connects you' }, { t: 'to your customers?', g: 1 }], ttop: 250 },
      { type: 'steps', from: 6.5, at: [8.32, 9.2, 10.16], lines: [{ t: 'We build' }, { t: 'that bridge.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'globe', t: 'Website', d: 'Customers find you, even in the snow', badge: 'check' },
          { ic: 'user', t: 'Instagram', d: 'They see what you do, every day', badge: 'check' },
          { ic: 'cal', t: 'Messages and bookings', d: 'One message and it is booked', badge: 'check' }] } },
      CTA_EN(11.7)
    ]
  }),
  c11_neum_en: build({
    seed: 271, vo: 'vo/c11en.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/wAiMNTmSlHTfLFcpdaYW/wStSoP73YAa94q3ERVUT/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Neu_2026-12-23T09%3A16%3A38.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Neu_2026-12-23T09%253A16%253A38.mp3&Expires=1798192800&KeyName=assets-cdn-key-1&Signature=KeMhCvhWSfqC5iZRx36rhD2HXVU=', voLen: 14.99, tempo: 1.0, engine: 'promo.html', lang: 'en',
    off: 1.2, tail: 1.5, bg: 'bg/c11_neum_en', amb: 'wind:1.0,gulls:0.6,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [0.88, 1.7], tag: 'Bosnia and Herzegovina', title: 'Neum', lines: [{ t: 'A cold wind' }, { t: 'over the sea.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.8, lineAt: [null, null, 4.88, 5.36], lines: [{ t: 'The sea never' }, { t: 'stands still.' }, { t: 'Neither should' }, { t: 'your profile.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 6.2, at: [7.68, 8.96, 10.48], lines: [{ t: 'We keep it' }, { t: 'moving.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'cal', t: 'A posting plan', d: 'A reason to follow you, every day', badge: 'check' },
          { ic: 'play', t: 'Reels people watch', d: 'A wave of views, not a calm sea', badge: 'check' },
          { ic: 'msg', t: 'A reply to every message', d: 'No enquiry left unanswered', badge: 'check' }] } },
      CTA_EN(12.4)
    ]
  }),
  c12_pocitelj_en: build({
    seed: 277, vo: 'vo/c12en.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/dZG8axZ6i7gL13EmAglm/lcdoSKoGkGyZK9nabBrK/content.mp3?response-content-disposition=attachment%3B%20filename%3D%22ElevenLabs_audio_elevenlabs-v4_%5Bconfident%5D%20Poc_2026-12-23T09%3A16%3A37.mp3%22%3B%20filename%2A%3DUTF-8%27%27ElevenLabs_audio_elevenlabs-v4_%255Bconfident%255D%2520Po%25C4%258D_2026-12-23T09%253A16%253A37.mp3&Expires=1798192800&KeyName=assets-cdn-key-1&Signature=bCq5CkhL6BhnISTaZY_pNyvZqY8=', voLen: 13.87, tempo: 1.0, engine: 'promo.html', lang: 'en',
    off: 1.2, tail: 1.5, bg: 'bg/c12_pocitelj_en', amb: 'river:0.4,birds:0.7,quiet:1',
    scenes: [
      { type: 'title', from: 0, textAt: -0.75, at: [1.04, 1.8], tag: 'Bosnia and Herzegovina', title: 'Počitelj', lines: [{ t: 'Sunset over' }, { t: 'the Neretva.' }], ttop: 230 },
      { type: 'statement', small: true, from: 2.8, lineAt: [null, 3.76, 4.8, 4.8], lines: [{ t: 'Built stone' }, { t: 'by stone.' }, { t: 'That is why', g: 1 }, { t: 'it still stands.', g: 1 }], ttop: 250 },
      { type: 'steps', from: 6.6, at: [8.64, 9.52, 10.4], lines: [{ t: 'We build' }, { t: 'step by step too.', g: 1 }], ttop: 240, wtop: 1010,
        w: { kind: 'cards', tone: 'good', items: [
          { ic: 'sparkle', t: 'Idea', d: 'We listen to what you need', badge: 'check' },
          { ic: 'grid', t: 'Design', d: 'See it before the first line of code', badge: 'check' },
          { ic: 'phone', t: 'Launch', d: 'In your customers\' hands', badge: 'check' }] } },
      CTA_EN(11.2)
    ]
  })
};
