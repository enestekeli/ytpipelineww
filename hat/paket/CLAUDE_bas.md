## Yeni kurulum (bu klasörü ilk kez açan Claude için)

Bu klasör, çalışan bir hattın paketlenmiş kopyasıdır (`hat/paketle.py`). Kök klasörde `kurulum_tamam.txt` yoksa kurulum
yapılmamıştır: kullanıcı "kurulumu yap" dediğinde ya da ilk işten önce şunları yap.

1. **Python:** `py -3 --version` ve `python --version` dene (3.12 ya da daha yeni olmalı). Yoksa kullanıcıdan python.org
   sürümünü kurmasını iste. Bulduğun yorumlayıcının tam yolunu bu dosyadaki "Python:" satırına, `Panel.bat`'a ve
   `.claude/launch.json`'a yaz.
2. **Paketler:** `python -m pip install -r requirements.txt`.
3. **ffmpeg:** `ffmpeg -version` ve `ffprobe -version`. Yoksa kullanıcıya sor ve onayıyla `winget install Gyan.FFmpeg` çalıştır.
4. **Deneme:** `python hat/vid.py durum` ve `python hat/denetim.py -h` hatasız çalışmalı.
5. **Kullanıcıya üç şeyi sor ve yaz:**
   - Bitmiş videoların kopyalanacağı klasör → `ayarlar_kullanici.json → "DISA_AKTAR_KLASORU_DIL": {"en": "…"}`.
   - Wikimedia için iletişim adresi (e-posta ya da kanal adresi) → `ayarlar_kullanici.json → "ILETISIM"`. Wikimedia'nın
     User-Agent politikası bunu ister; yazılmazsa istekler daha sık 429 alır. Bu bilgi kullanıcının özel bilgisidir:
     başka hiçbir yere yazma. User-Agent'ı tarayıcı taklidiyle değiştirme.
   - Seslendirme: anahtarsız `edge` (ücretsiz) ya da GenAIPro / ai33 / ElevenLabs. **API anahtarını sohbete yazdırma:**
     paneli aç (`Panel.bat`), kullanıcı Ayarlar bölümüne kendisi girsin. **Ses kimliği pakette yoktur** (hattı kuran
     kişi kendi kanalının sesini paylaşmıyor): kullanıcı ElevenLabs ses kütüphanesinden kendi sesini seçer ve kimliğini
     panelden girer. Hangi sesin kullanıldığını tahmin etmeye ya da bulmaya çalışma.
6. **Haritalar:** `python hat/vid.py haritalar` (NASA mozaikleri, yaklaşık 330 MB, bir kez).
7. **Kısayol (isteğe bağlı, kullanıcı onayıyla):** masaüstüne "Video Hattı" kısayolu (`pythonw hat/panel/baslat.pyw`,
   simge `hat/panel/statik/video-hatti.ico`).
8. **Görünüm kimliği (ilk videodan önce, aşağıdaki bölüm):** kullanıcıya kendi görünümünü kurmayı öner.
9. Bitince kök klasöre `kurulum_tamam.txt` yaz (tarih, Python yolu, ffmpeg sürümü, seçilen seslendirme, görünüm kimliği).

**Bu dosyanın geri kalanını okurken:**
- Tarihli "kullanıcı kararı" notları hattı kuran kişinin kararlarıdır. Varsayılan olarak geçerlidir; yeni kullanıcı
  açıkça isterse değişir (değişikliği bu dosyaya tarihle yaz).
- Adı geçen eski projeler (V1–V10, `der-wahre-grund-…`, `arsiv/`, `demo/`, `tasima-testi`) pakette yoktur; anlatılan
  dersler geçerlidir, dosyaları arama.
- `referans_metinler/` pakettedir (yt-dlp bilgi dosyaları sadeleştirilmiş). Yalnız yapı incelemesi içindir: senaryoya
  cümle kopyalanmaz.
- `kutuphane/` boş başlar: görseller ve klipler ihtiyaç oldukça iner. Film kataloğu (`kutuphane/film_katalog/`) ve müzik
  (`kutuphane/muzik/`) pakettedir.
- NVIDIA kart yoksa son render x264'e düşer (yavaş ama çalışır). Real-ESRGAN Vulkan destekli ekran kartı ister;
  çalışmazsa fotoğraflar büyütülmeden kullanılır.

### Görünüm kimliği (yeni kanal kendi görünümünü kurar)

Paket, çalışan bir kanalın görünümüyle gelir: Baskerville yazı + eski altın vurgu, bej–yeşil parşömen harita, sıcak sepya
fotoğraf tonu, koyu dokulu zemin, Kevin MacLeod müzikleri. Hiçbir şey değişmezse yeni kanalın videoları o kanalla aynı
görünür. İlk videodan önce kullanıcıya **üç seçenek** hazırla ve göster; seçileni kalıcı yap.

**Nasıl gösterilir:** küçük bir deneme projesi aç (harita, grafik, çizelge, tez, belge, kişi kartı birer sahne; ücretsiz
`edge` sesiyle `devam`), her seçenek için `python hat/denetim.py ornek-kareler <slug>` çiz ve sayfaları yan yana göster.
Deneme kimliği `HAT_KIMLIK` ortam değişkeniyle seçilir (kalıcı ayara dokunmadan). İş bitince deneme projesini kullanıcıya
bildir (kalıcı silme yapma).

**Değişecek yerler (etkisi büyükten küçüğe):**
1. **Yazı ailesi ve vurgu rengi** — ekrandaki her yazıyı ve her etiket kutusunu belirler. `ayarlar.KIMLIKLER`'e yeni giriş:
   `serif`, `italik` (font dosyaları `hat/fontlar/`'da; OFL lisanslı olmalı, lisans metnini `OFL_<ad>.txt` olarak yanına
   koy), `ince`/`kalin` (ağırlık; `sahneler.font` değişken ağırlık ekseni bekler → adı `[wght]` ile biten değişken font seç),
   `vurgu` (RGB) ve `vurgu_yazi` (kutunun üstündeki yazı; koyu vurguda krem, açık vurguda mürekkep). Sonra `KIMLIK`.
   Vurgu rengi hem koyu zeminde hem bej haritada okunmalı: `sahneler.ACIK_VURGU` / `KOYU_VURGU` ondan türer, örnek
   karelerde ikisine de bak. Pakette hazır yedek: `"A"` (Garamond + mühür kırmızısı). Klasörde başka fontlar da var
   (Playfair, Jost, Urbanist, Outfit); yenisi gerekiyorsa Google Fonts'un OFL serifleri (Spectral, Source Serif 4,
   Crimson Pro, Cormorant, Newsreader, Fraunces) uygundur.
2. **Harita paleti** — haritalar uzun süre ekranda kalır. `sahneler.PARSOMEN_KARA / _KABARTMA / _DENIZ_KIYI / _DENIZ_ACIK /
   _KIYI_CIZGI / _BOLGE / _ROTA`; değiştirince `PARSOMEN_SURUM`'u artır (harita önbelleği). Hazır alternatif: sahnede ya da
   `ayarlar.HARITA_STIL`'de `"uydu"` (Blue Marble uydu görüntüsü, perspektifli).
3. **Fotoğraf tonu** — `sahneler.TON_LUT` (şimdi sıcak sepya). Nötr gümüş ton ya da daha koyu kahve ton kanalı hemen ayırır.
   Renkli görsellerin soluk rengi `soluk_renk`'te.
4. **Zemin** — kart, kişi ve rakam sahnelerinin arkası: `sahneler.zemin` (koyu doku / krem kâğıt / soluk harita). Doku
   rengini vurgu rengiyle uyumlu seç (lacivert, koyu yeşil, kömür).
5. **Etiket fontu** — grafik ve harita etiketleri `sahneler.SANS` (Barlow Condensed).
6. **Eskitme efektleri** — gren, vinyet, titreme, toz, çizik güçleri panelden (`EFEKT_*`); temiz, az grenli bir görünüm de
   başlı başına bir kimliktir.
7. **Müzik** — `ayarlar.MUZIK_DOSYASI` + `kutuphane/muzik/muzik.json`. Başka CC BY / kamu malı parçalar (atıf kapanış
   kartına ve açıklamaya yazılır) ya da kullanıcının YouTube Audio Library'den seçtikleri.
8. **Bölüm kartı ve kapanış kartı** — `baslik` / `tez` / `son` sahnelerinin düzeni (`sahneler.py`); kutu yerine çizgi,
   ortalı yerine sola yaslı gibi küçük bir düzen farkı bile seriyi ayırır.

**Görünüm dışında kopyalanmaması gerekenler:** kurucu kanalın başlık formülü ("The Real Reason … — It Wasn't …"), bölüm
numaralama biçimi ("I · THE THROAT") ve kapanış cümleleri o kanalın imzasıdır. `stil_rehberi.md`'deki kalıplar yapı içindir;
yeni kanal kendi seri adını, bölüm biçimini ve CTA cümlesini bulsun. Karar verince bu dosyaya tarihle yaz.

