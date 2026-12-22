# Aethera AI Reels — playbook

Bu repo, Buğra'nın stüdyosu **Aethera AI**'nin Instagram hesabı **@ai.aethera** için kodla üretilen Reels fabrikası.
Kullanıcıyla **Türkçe** konuş. Videolardaki yazı ve seslendirme **Boşnakça** (ijekavica). Açıklamalar Boşnakça + tek satır İngilizce.

## Marka
- Aethera AI · "Æ" logo · aetheraai.xyz · iletişim sadece Instagram DM.
- Mesaj: fiyat listesi yok, şablon yok, her proje sıfırdan. "Diğer ajanslar gibi çalışmıyoruz."
- Hizmetler: web siteleri, uygulamalar, yazılım, AI video, sosyal medya yönetimi, video/foto edit.
- Takipçi satışı gibi hizmetleri asla videoda anma.
- Görsel dil: #050505 zemin, Space Grotesk + Inter, iridescent gradyan, dönen ağ küre.
- **Tercih edilen tarz: 3D şehir filmleri (Buğra'nın talebi, 20.12.2026).** Başçarşı / Tokyo videoları gibi Blender'da kodla kurulan
  şehir sahneleri (Mostar, İstanbul, Ankara yapıldı), üstünde Boşnakça anlatıcı ve reklam katmanı. Su, yağmur, güneş, rüzgar hissedilmeli.
  Yeni paketlerde önce bu tarzı kullan; üretim hattı aşağıda "3D şehir filmleri" bölümünde.
- **Hareketsiz video yok (Buğra'nın talebi, 19.12.2026).** Sadece yazı slaytı yapma. Her sahnede pazarlayan, hareketli bir ürün demosu olsun:
  telefonda yüklenen site, hız göstergesi, düşen bildirimler, profil/öne çıkanlar, uygulama blokları, DM sohbeti gibi.
  Yeni reel'ler `engine: 'promo.html'` ile yapılır (`engine.html` sadece eski r01–r31 için).

## Üretim hattı
1. `npm install` · `pip install --break-system-packages numpy scipy` · Chrome `/usr/bin/google-chrome` · ffmpeg.
2. `reels.js` içindeki mevcut reel'lere ve `captions.json`'a bak, konu tekrarı yapma. Yeni reel'leri `rNN_slug` adıyla ekle (numara devam eder).
   Sahne tipleri: hook, statement, versus, chips, steps, cta (son sahne her zaman `CTA(from)`; promo motorunda CTA'da DM sohbeti otomatik gelir).
   Promo motoru (`promo.html`): her sahneye `w: { kind, ... }` widget'ı ekle; `at` (öğe zamanları) ve `cue` (tek vurgu anı) HAM ses saniyesi.
   İsteğe bağlı `caps` (büyük altyazı hapları, `at` ile), `wtop` (widget'ın y konumu). Widget'lar:
   `loadphone` (yavaş site + sayaç + "−1 kupac"; `fancy` = gösterişli ama yavaş), `cards` (`tone` bad/good, `meter` ile artan süre; `badge: 'check'`),
   `gauge` (hız ibresi from→to, `cue`'da döner, `toasts`), `bars` (aylık çubuklar, `hi` vurgulu), `notifs` (kilit ekranı bildirimleri, `selfAt`),
   `blocks` (uygulama ekranında beliren bloklar, `ui` {k: btn|tag|play}), `langs` (5 dilde altyazılı video), `formats` (9:16/16:9/1:1),
   `insta` (genel profil, `mode` empty|fill|full, `banners`, `leave`), `home` (ana ekrana inen uygulama + "?"), `site` (hızlı site + hız rozeti + sipariş toast'ı),
   `split` (versus sahnesinde iki mini telefon, sayaç `counts`). Örnekler: r32–r37.
3. Seslendirme: ElevenLabs `creative_create_flow` → `creative_generate_speech`
   voice_id `DAGnQ7r9sMtV0Q44g1Mi` (Nikola – Balkan Pro), model `eleven_v4`, `generations_count: 1`.
   Metin `[confident]` ile başlar; her ekran öğesi ayrı kısa cümle; sahneler arasında boş satır + `...`. Kapanış hep: "Recite nam šta želite izgraditi. Pišite nam u DM."
   `creative_get_generations` ile `preview_url`'yi al, `vo/rNN.mp3` olarak indir, `voUrl` alanına yaz.
4. Zamanlama: `ffmpeg -i vo/rNN.mp3 -af silencedetect=noise=-35dB:d=0.2 -f null -` ile konuşma aralıklarını bul;
   sahne `from` ve öğe `at` değerlerini HAM ses saniyesiyle yaz, `voLen` = ses süresi. `tempo` 1.1 (ses 22 sn'den uzunsa 1.15).
   Ses 22 sn'yi hâlâ aşıyorsa 0.24 sn'den uzun duraklamaları 0.24 sn'ye kısalt (r26/r28/r32/r34'teki not gibi).
5. Kontrol: `node snap.js <key> <t1> <t2> ...` ile kareleri al ve bak (taşan/üst üste binen yazı olmasın).
6. Render: `node render-all.js` → `videos/rNN_slug.mp4` (1080x1920, 30fps, -14 LUFS).
7. `captions.json`'a açıklama + slot ekle, commit + push. `https://raw.githubusercontent.com/Mmbugraaslan/ai-aethera-reels/main/videos/<key>.mp4` 200 dönmeli.

## 3D şehir filmleri (`cNN_sehir`)
Kaynak: `pro_real/city/` (README'si adım adım komutları verir). Özet:
1. Sahne: `pro_real/city/scenes/<sehir>.py` (`build(cfg)` + `SHOTS`). Yeni şehir için birini kopyala; `citylib.py` içindeki
   hazır parçaları kullan (ev, kubbe, minare, ağaç, tente, bayrak, su/kaya materyali, gökyüzü: golden / dusk / rain / windy).
   PRO_REAL skill'inin `scripts/` klasörüne kopyalayıp çalıştır, `pip install bpy`. Önce `--scale 0.4 --samples 16` ile kareye bak.
2. Render: `render_city.py` her çekim için görüntü + derinlik/sınıf geçişi + gökyüzü plakası verir; `b=(truck, pedestal, dolly)` olan
   çekimlerde hareketin sonundaki ikinci bakış noktasını da alır. CPU'da şehir başına yaklaşık 1 saat, `nohup` ile arka planda.
3. Seslendirme aynı kural (Nikola, `eleven_v4`, tek take), ama `tempo: 1.0`, `off: 1.2`, `tail: 1.5` (ses hızlandırılmaz, başta 1.2 sn sadece görüntü).
4. Hareket: `animate_city.py --spec specs/<key>.json --out <repo>/bg/<key>`. Spec'teki çekim süreleri reel'in sahne kesimleriyle aynı olmalı
   (toplam = `off + voLen + tail`). Efektler spec'te: `water`, `rain`, `wind`, `leaves`, `sun`, `shafts`, `haze`, `cloud_shadow`, `birds`, `dust`, `sky`.
5. Reel: `reels.js` içinde `engine: 'promo.html'`, `bg: 'bg/<key>'`, `amb: 'river:0.9,birds:0.5,...'` (ortam sesi: river, rain, wind, birds, gulls; `quiet:1` müziği kısar).
   Sahne tipleri: `title` (şehir adı + satırlar), `statement` (`small`, `lineAt`), `steps` + `cards` widget'ı, `CTA`. Yazılar üst üçte birde, kartlar `wtop: 1010`.
6. Render sonrası dosyayı ~20 MB'a indir (README'deki ffmpeg komutu), sonra normal akış: captions.json, commit, push, Buffer taslağı.
Blender render'ı ile `animate_city.py` aynı anda çalışmasın (2 çekirdekte ikisi de çok yavaşlar).

### Gerçekçi katman (`real.py`, 22.12.2026, c04–c08: Sarajevo, Jajce, Višegrad, Banja Luka, Travnik; c09–c12: Blagaj, Konjic, Neum, Počitelj)
Buğra "tamamen gerçekçi" istiyor: yeni şehirleri HER ZAMAN `real.py` ile kur, eski `citylib` ağaç/ev/pencere parçalarını (top ağaç, yapıştırma pencere) kullanma.
- `real.py`: dallı-yapraklı ağaçlar (`broad_tree`, `willow_tree`, `conifer`), instancing ile orman (`forest`, `scatter_xy`), gömme pencereli duvar (`wall`, `window_fill`, `rhouse`),
  eğimi takip eden kiremit (`tile_material`), kaya/yamaç (`cliff_material`, `slope_material`), fiziksel gökyüzü (`phys_sky`), kar (`snowify`, `hip_roof(snow=..)`), şelale (`fall_material`).
- `animate_city.py` yeni efektler: `hfog` (vadi sisi), `fall` (akan şelale), `advect` (köpüğün akıntıyla taşınması), `puffs` (su zerresi, baca dumanı), odak derinlikli `snow`.
- Hava koşulu gerçekçiliği taşır: her filme tek bir hava seç (kar, sis, yağmur, su zerresi, rüzgar) ve reklam mesajını ona bağla.
- CPU'da 900x1600 / 40 örnek ≈ kare başına 5–8 dk (şehir başına 6 kare, ~50 dk). Spec'ler `mkspecs.py` (c04–c08) / `mkspecs2.py` (c09–c12, süreler `durs_c09_c12.json`) ile üretilir (süreler reel kesimleriyle aynı).
- Animasyon Blender ile aynı anda `nice -n 15` ile çalışabilir (bir şehir render olurken öncekini canlandır); film başına ~25 dk.

## Buffer
- Organizasyon `6b11bae421b6f48256e917ce`, kanal ai.aethera `6b11bb1d8541f09ecb34aca5` (Instagram business), saat dilimi Europe/Sarajevo.
- Slotlar: her gün **12:30** ve **19:30**. Ücretsiz plan: sırada en fazla 10 paylaşım — önce `list_posts` ile say.
- Paylaşım: `metadata.instagram = {type: "reel", shouldShareToFeed: true}`; videoyu `upload_asset` ile raw GitHub linkinden yükleyip asset id ile ekle.
  Bir videoyu yeniden render ettiysen `main` yerine commit SHA'lı raw linki kullan (raw önbelleği eski dosyayı verebilir).
- **Onay kuralı:** yeni paketi önce `saveToDraft: true` ile taslak kaydet, videoları kullanıcıya gönder.
  Kullanıcı sohbette açıkça onay verince taslakları `edit_post` ile `mode: customScheduled` + `dueAt` + `saveToDraft: false` olarak zamanla
  (`saveToDraft: false` olmadan paylaşım taslak kalır ve yayınlanmaz; dönen `status` "scheduled" olmalı). Onay yoksa zamanlama.

## Konu havuzu (dönüşümlü)
Saraybosna işletmelerine özel örnek reklamlar (kafe, restoran, klinik, berber, emlak, otel/turizm) · "Sitenizin 3 hatası" tarzı ipuçları ·
önce/sonra site yenileme · AI video süreci perde arkası · Instagram hesabı neden satmıyor · uygulama fikrinden ürüne · Aethera manifestosu varyasyonları.
