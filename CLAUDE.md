# Aethera AI Reels — playbook

Bu repo, Buğra'nın stüdyosu **Aethera AI**'nin Instagram hesabı **@ai.aethera** için kodla üretilen Reels fabrikası.
Kullanıcıyla **Türkçe** konuş. Videolardaki yazı ve seslendirme **Boşnakça** (ijekavica). Açıklamalar Boşnakça + tek satır İngilizce.

## Marka
- Aethera AI · "Æ" logo · aetheraai.xyz · iletişim sadece Instagram DM.
- Mesaj: fiyat listesi yok, şablon yok, her proje sıfırdan. "Diğer ajanslar gibi çalışmıyoruz."
- Hizmetler: web siteleri, uygulamalar, yazılım, AI video, sosyal medya yönetimi, video/foto edit.
- Takipçi satışı gibi hizmetleri asla videoda anma.
- Görsel dil: #050505 zemin, Space Grotesk + Inter, iridescent gradyan, dönen ağ küre.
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

## Buffer
- Organizasyon `6b11bae421b6f48256e917ce`, kanal ai.aethera `6b11bb1d8541f09ecb34aca5` (Instagram business), saat dilimi Europe/Sarajevo.
- Slotlar: her gün **12:30** ve **19:30**. Ücretsiz plan: sırada en fazla 10 paylaşım — önce `list_posts` ile say.
- Paylaşım: `metadata.instagram = {type: "reel", shouldShareToFeed: true}`; videoyu `upload_asset` ile raw GitHub linkinden yükleyip asset id ile ekle.
  Bir videoyu yeniden render ettiysen `main` yerine commit SHA'lı raw linki kullan (raw önbelleği eski dosyayı verebilir).
- **Onay kuralı:** yeni paketi önce `saveToDraft: true` ile taslak kaydet, videoları kullanıcıya gönder.
  Kullanıcı sohbette açıkça onay verince taslakları `edit_post` ile `mode: customScheduled` + `dueAt` olarak zamanla. Onay yoksa zamanlama.

## Konu havuzu (dönüşümlü)
Saraybosna işletmelerine özel örnek reklamlar (kafe, restoran, klinik, berber, emlak, otel/turizm) · "Sitenizin 3 hatası" tarzı ipuçları ·
önce/sonra site yenileme · AI video süreci perde arkası · Instagram hesabı neden satmıyor · uygulama fikrinden ürüne · Aethera manifestosu varyasyonları.
