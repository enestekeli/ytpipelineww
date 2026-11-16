# Ölçümlü karşılaştırma — referans ahUtiSKEVDc (05:00–08:00) ↔ bizim final (11:30–14:30)

Tarih: 2026-10-26. Referans bölüm geçici indirildi (YouTube 1080p/30 fps, ~1,9 Mbps), ölçüldü ve silindi; kareleri ve
transkripti saklanmadı. Bizim bölüm: `der-wahre-grund-warum-hitler-an-die-macht-kam-es/final.mp4` (1080p/25 fps master,
henüz YouTube kodlamasından geçmemiş). Yöntem: kesmeler kare farkıyla (bizde zaman çizelgesiyle doğrulandı, sapma ≤0,04 sn),
kelime zamanları faster-whisper small, keskinlik Laplace varyansı (960×540), zoom ORB + afin dönüşüm (plan başı/sonu).

## 1. Senkron ve kurgu

| Ölçüm | Referans | Biz | Not |
|---|---|---|---|
| Plan değişimi (3 dk) | 37 (22 kesme + 15 çözülme) | 36 (24 + 12) | sayı aynı |
| Plan süresi medyan / ort. | 4,1 / 4,9 sn | 4,6 / 5,0 sn | ortalama aynı |
| Plan süresi p10 / p90 | **0,9** / 8,3 sn | 2,9 / 7,1 sn | ref. ≤1 sn montaj patlamaları yapıyor |
| Plan süresi en kısa / en uzun | 0,65 / 17,5 sn | 2,2 / 11,8 sn | |
| Değişkenlik (CV) | **0,77** | 0,41 | bizim ritim düz |
| Kesme–kelime başı farkı (medyan) | 0,12 sn | **0,04 sn** | biz daha sıkı |
| Kesmelerin kelime başına ≤150 ms | %59 | %78 | |
| Kesme yönü | genelde kelimeden **0,1–0,3 sn ÖNCE** (görüntü sesi öncüler) | kelimeyle aynı anda (+0,02) | |
| Kesme duraklamada (cümle/öbek arası) | %73 | %69 | benzer |
| Kesme kelimenin içinde | %22 | %22 | benzer |
| Konuşma hızı (Whisper) | 165 kelime/dk (İng.) | 124 kelime/dk (Alm.) | Almanca kelime uzun; yine de belirgin yavaş |
| Hareketli arşiv filmi | ~10/34 plan (~%30, gözle) | 0/37 | biz yalnız fotoğraf |

## 2. Ekran yazıları

| Öğe | Referans | Biz |
|---|---|---|
| Altyazı | Ekrana gömülü, her an; 3–6 kelimelik öbek, alt orta, beyaz sans, yarı saydam koyu kutu; öbek konuşmayla değişir | Yok (ayrı `.srt`) |
| Bilgi kartı metni | Kâğıt/ızgara zemin, fotoğraf kartı + satır satır **daktilo**; her satır kendi öbeği söylenirken başlar, anahtar ad/tarih **kırmızı yarı kalın** | Fotoğraf kartı + Courier etiket, kart düştükten 0,35 sn sonra |
| Daktilo hızı | ~30–36 karakter/sn; satır, ilgili kelimeden 0,2–1,0 sn önce başlar ve kelimede biter | 28 karakter/sn; konuşmaya bağlı değil |
| Rakam | Sayaç (0→6) rakam söylendiği anda hedefe oturur (±0,05 sn); üstte küçük kırmızı tarih, altta ince çizgi + büyük harf açıklama | `rakam` sahnesinde ipucu kelimesinden 0,1 sn önce, ölçekle belirir (ipucu varsa) |
| Grafik | Çubuk + değer, başlık sol üst | Çubuklar sabit sürede (0,7 + i·0,75 sn) büyür; söylenen rakamla ilgisiz. Örn. "2,6 → 18,3 Prozent" söylendi, ekranda yok |
| Tarih etiketi | Olay söylenirken | Sahne başı +0,5 sn (statik). Örn. "14. September 1930" etiketi kelimeden **2,5 sn önce** |
| Harita etiketi | Yer adı söylendikten 0,1–0,4 sn sonra pin + etiket | Harita sahnesinde sabit zamanlama |
| Yazı tipi | Geometrik sans (Poppins/Montserrat benzeri) metin; dar, büyük harf, aralıklı etiket (Barlow/Oswald benzeri); kalın sans rakam | Playfair (serif) tarih/alt bant/rakam, Courier daktilo, Barlow grafik, Caveat isim |
| Giriş/çıkış | Kart: hafif dönüşle düşme ~0,4 sn; çıkış 0,2–0,4 sn çözülme; turuncu ışık sızıntısı + beyaz "sayfa" geçişi | Kart düşme 0,2 sn; tarih/alt bant 0,4 sn solma; kırmızı flaş |

## 3. Görüntü kalitesi ve hareket

| Ölçüm | Referans | Biz | Not |
|---|---|---|---|
| Keskinlik (Laplace varyansı, medyan) | 610 | 332 | bizimki grenle şişmiş; gerçek fark daha büyük |
| Keskin alan oranı (medyan) | 0,72 | 0,63 | |
| Kaynak çözünürlük (kısa kenar, medyan) | — (temizlenmiş/büyütülmüş fotoğraflar, AI üretimi kareler) | **564 px**; %71'i <1080, %66'sı <720, %21'i <540 | 1080p'de ~2 kat büyütme |
| %100 kırpım | Fotoğraflar pürüzsüz, yüksek mikro kontrast; filmler yumuşak | Baskı rasteri ve tarama gürültüsü + eklediğimiz gren | |
| Zoom hızı (medyan / p90) | 1,2 / 1,8 %/sn | **1,8 / 3,3 %/sn** | bizimki ~%55 hızlı; kısa planda daha da hızlı |
| Durağan plan | 5/21 | 9/37 | |
| Kaydırma (medyan) | 11,5 px/sn | 15,4 px/sn | |
| Dikey fotoğraf | Kâğıt zeminde kart ya da tam kadraj | Bulanık yan bantlı tam ekran | |

## 4. Kök nedenler (madde 2–4 için)

1. **Senkron hissi kesme zamanından değil, yazıdan geliyor.** Kesmelerimiz kelimeye zaten sıkı oturuyor. Referansta
   ekrandaki yazılar (altyazı, daktilo satırları, sayaç, pin) söylenen kelimeyle aynı anda çıkıyor; bizde tarih etiketi,
   alt bant ve grafik sahne başına bağlı.
2. **Ritim düz.** Plan süreleri dar aralıkta; referans 0,6–1 sn'lik montajla 15 sn'lik bekleyişleri karıştırıyor.
   Ayrıca görüntü sesi 0,1–0,3 sn öncülüyor.
3. **Bulanıklık kaynaktan.** Commons/Bundesarchiv dosyalarının kısa kenar medyanı 564 px. Üstüne zoom ve gren
   eklenince yumuşak görünüyor. Zoom hızı da plan süresine bağlı (`arsiv_zoom`: 11 % / (süre+1)), kısa planda sertleşiyor.
4. **Hareket yok.** Referansın ~%30'u hareketli arşiv filmi; bizde hiç yok.
