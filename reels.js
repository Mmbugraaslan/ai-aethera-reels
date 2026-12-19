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
    seed: 157, vo: 'vo/r32.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/6D0hNQiaMh8TlVsByCdy/zV3Q9CUkbCA2sfZ6Uimv/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=4ocaFKHn9j0eav6B2icUhSenEgY=', voLen: 23.43, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Provjera stranice', lines: [{ t: 'Vaša stranica' }, { t: 'je spora.', g: 1 }], sub: 'Evo tri razloga.' },
      { type: 'steps', from: 3.1, at: [3.16, 7.35, 11.39], lines: [{ t: 'Šta je usporava' }],
        steps: [['Teške slike', 'Fotografija od 5 MB na mobitelu'], ['Previše dodataka', 'Svaki plugin, nova sekunda'], ['Slab hosting', 'Najjeftinije postaje najskuplje']] },
      { type: 'statement', from: 15.39, lines: [{ t: 'Svaka sekunda' }, { t: 'košta' }, { t: 'kupca.', g: 1 }], sub: 'Gradimo brze stranice. Od nule.' },
      CTA(20.0)
    ]
  }),
  r33_teretana_januar: build({
    seed: 163, vo: 'vo/r33.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/aCq3zVlDAPESJP3mADW0/9ZoOxUEBWa8xzRq52Snz/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=wGu9GbNr-31DKzz6l72LL2_ic4M=', voLen: 22.05, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Sarajevo · Teretane', lines: [{ t: 'Januar dolazi.' }, { t: 'Teretana' }, { t: 'spremna?', g: 1 }], sub: 'Najveći mjesec za nove članove.' },
      { type: 'chips', from: 5.76, at: [7.52, 8.72, 10.16, 11.24, 12.52], lines: [{ t: 'Šta novi' }, { t: 'članovi traže?' }],
        chips: ['Online upis', 'Raspored treninga', 'Video prostora', 'Plaćanje karticom', 'Brz odgovor u DM'] },
      { type: 'statement', from: 14.4, lines: [{ t: 'Novogodišnja' }, { t: 'odluka traje' }, { t: 'kratko.', g: 1 }], sub: 'Budite prvi izbor.' },
      CTA(18.46)
    ]
  }),
  // r34: vo/r34.mp3 is the voUrl take with every pause >0.24 s shortened to 0.24 s (keeps the reel under 22 s).
  r34_pet_jezika: build({
    seed: 167, vo: 'vo/r34.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/wMGuGDMOieVPT80LRzCZ/ZCsTYuZ3QJ8H8Qz6u9JN/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=3rbdPbNPDuHbqNDTUeZDSyHUvdg=', voLen: 23.09, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'AI video · Iza kulisa', lines: [{ t: 'Jedna reklama.' }, { t: 'Pet jezika.', g: 1 }], sub: 'Za turiste iz cijelog svijeta.' },
      { type: 'steps', from: 4.22, at: [5.33, 7.93, 10.77, 13.1], lines: [{ t: 'Kako to radimo' }],
        steps: [['Scenarij', 'Prilagođen svakom tržištu'], ['AI glas', 'Prirodan na svakom jeziku'], ['Titlovi', 'Za gledanje bez zvuka'], ['Formati', 'Reels, TikTok i YouTube']] },
      { type: 'statement', from: 15.92, lines: [{ t: 'Bez novog' }, { t: 'snimanja.', g: 1 }], sub: 'Gost vas razumije na svom jeziku.' },
      CTA(19.55)
    ]
  }),
  r35_istaknute_price: build({
    seed: 173, vo: 'vo/r35.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/xOX2YKSFvayTDBsEOTsq/Pd4dUK67SUrdafneoy7q/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=1gNeLXm943_1q1UwaxQf4CL9ESw=', voLen: 19.72, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Instagram provjera', lines: [{ t: 'Vaše istaknute' }, { t: 'priče su' }, { t: 'prazne?', g: 1 }], sub: 'Tako gubite kupce prije prve poruke.' },
      { type: 'chips', from: 4.8, at: [6.16, 7.0, 8.12, 9.12, 10.28], lines: [{ t: 'Šta tu' }, { t: 'mora biti?' }],
        chips: ['Usluge', 'Vaši radovi', 'Recenzije', 'Kako naručiti', 'Lokacija'] },
      { type: 'statement', from: 11.44, lines: [{ t: 'Istaknute priče' }, { t: 'su vaša mala' }, { t: 'web stranica.', g: 1 }], sub: 'Iskoristite ih.' },
      CTA(15.92)
    ]
  }),
  r36_aplikacija_ili_web: build({
    seed: 179, vo: 'vo/r36.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/z4ljWdBmtMmmeWeRubJe/yf3OWocu6MxSiqmdpkcp/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=a5Ux2GboqgDJ4JvB8IYgCJAc8-w=', voLen: 22.44, tempo: 1.15,
    scenes: [
      { type: 'hook', from: 0, tag: 'Od ideje do aplikacije', lines: [{ t: 'Treba vam' }, { t: 'aplikacija?' }, { t: 'Možda ne.', g: 1 }], sub: 'Iskren savjet prije prvog koraka.' },
      { type: 'chips', from: 5.28, at: [6.8, 8.8, 10.48], lines: [{ t: 'Aplikacija' }, { t: 'ima smisla kad:' }],
        chips: ['Kupci dolaze svaki dan', 'Trebaju obavijesti', 'Rad bez interneta'] },
      { type: 'statement', from: 13.04, lines: [{ t: 'Inače?' }, { t: 'Brza stranica' }, { t: 'je dovoljna.', g: 1 }], sub: 'Gradimo ono što vam zaista treba.' },
      CTA(18.64)
    ]
  }),
  r37_lijepo_nije_dovoljno: build({
    seed: 181, vo: 'vo/r37.mp3', voUrl: 'https://elevenlabsusercontent.com/database/workspace/e46d63a0b3a249a58f63fd24335b5d98/content_generation/0YmU5YOfyhRHUVxcSZif/2oUEIcbEn0kd178Ol1xy/content.mp3?Expires=1797879600&KeyName=assets-cdn-key-1&Signature=jhtmPtYZvflQQapBOcMlsCB1SJs=', voLen: 21.32, tempo: 1.1,
    scenes: [
      { type: 'hook', from: 0, tag: 'Aethera manifest', lines: [{ t: 'Lijepo' }, { t: 'nije' }, { t: 'dovoljno.', g: 1 }], sub: 'Vaša stranica mora raditi.' },
      { type: 'versus', from: 4.16, left: 'SAMO LIJEPO', right: 'RADI', at: [4.37, 5.84, 7.36, 8.64, 10.56, 11.44],
        rows: [['Animacije', 'Brzina'], ['Moderan font', 'Jasna poruka'], ['Lajkovi', 'Upiti i prodaja']] },
      { type: 'statement', from: 13.84, lines: [{ t: 'Dizajn koji' }, { t: 'prodaje.', g: 1 }], sub: 'Svaki projekat od nule.' },
      CTA(17.68)
    ]
  })
};
