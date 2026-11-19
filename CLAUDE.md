# Tarih videosu hattı

"Markets of the Past" tarzı (arşiv görüntülü, anlatımlı, ~20–35 dk) tarih videoları üreten yerel hat.
Stil kuralları **`stil_rehberi.md`** dosyasındadır; senaryo ve görsel kararları ona göre verilir.

**Kanalın dili İngilizce (2026-10-26'dan itibaren; kullanıcı kararı).** Videonun kendisi İngilizce: senaryo,
seslendirme, altyazı ve ekran yazıları. **Panel ve kullanıcıya yazılan mesajlar Türkçe kalır.** Varsayılan:
`ayarlar.VIDEO_DIL = "en"` (panelden değişir); her proje kendi dilini `proje.json → dil`'de tutar (dil alanı olmayan
eski projeler Türkçedir). **Almanca desteği korunur** (kullanıcı ileride Almanca kanal açabilir): `de` projeleri
(ör. `der-wahre-grund-…`) aynen çalışır. Dile özel ayarlar `ayarlar.py`'de sözlüktür: GenAIPro ses kimliği
`GENAIPRO_SES_DIL`, ai33 ses kimliği `AI33_SES_DIL` (ikisi de boş gelir; her kanal kendi sesini panelden girer), dışa aktarma klasörü
`DISA_AKTAR_KLASORU_DIL`, Edge sesi `EDGE_SES_DIL`, kelime/dk `HEDEF_WPM_DIL`; panel seçili video dilininkini gösterir
ve yazar.
Türkçe deneme projesi `arsiv/tr/japonya-teslim/` altında arşivde (bkz. oradaki ARSIV.md).
`arsiv/test/tasima-testi/` eski taşıma testidir.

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

**Bu kurulumun seçimi (kullanıcı kararı 2026-11-16): kimlik `"C"`** — Lora + petrol mavisi vurgu (32, 104, 114), fildişi
kara / gri-mavi deniz parşömen haritası, nötr gümüş fotoğraf tonu, arduvaz mavisi koyu zemin, soğuk fildişi krem kâğıt
(`ayarlar.KIMLIKLER["C"]`, `ayarlar_kullanici.json → KIMLIK`). D (Crimson Pro + kiremit) ve E (Cormorant + orman yeşili)
de tanımlı; karşılaştırma `projeler/gorunum-denemesi/denetim/karsilastirma_*.jpg`. Kimlik artık harita paletini (`harita`),
siyah-beyaz tonu (`ton`), renkli görsel dengesini (`denge`), zemin dokusunu (`koyu`/`krem`) ve grafik sahnesinin
ızgaralı zeminini (`grafik`: taban/artış/ızgara; C'de arduvaz-lacivert) da taşıyabilir
(`motor/sahneler.py`; harita altlıkları kimliğe göre ayrı önbellek adıyla üretilir).

**Görünüm dışında kopyalanmaması gerekenler:** kurucu kanalın başlık formülü ("The Real Reason … — It Wasn't …"), bölüm
numaralama biçimi ("I · THE THROAT") ve kapanış cümleleri o kanalın imzasıdır. `stil_rehberi.md`'deki kalıplar yapı içindir;
yeni kanal kendi seri adını, bölüm biçimini ve CTA cümlesini bulsun. Karar verince bu dosyaya tarihle yaz.

## Komutlar (tek giriş noktası: `hat/vid.py`)

```
python hat/vid.py yeni "Konu"                 # proje oluşturur → projeler/<slug>/
python hat/vid.py devam <slug>                # sıradaki aşamayı çalıştırır ve ONAY İÇİN DURUR
python hat/vid.py onayla <slug>               # yalnızca kullanıcı açıkça onayladıktan sonra
python hat/vid.py sec <slug> <yuva> <kod>     # görsel seçimini değiştir: s03.0 2b  (aday 2, b karesinden başla)
python hat/vid.py geri <slug> <aşama>         # senaryo | gorsel | onizleme | final
python hat/vid.py durum [<slug>]
python hat/vid.py ritim <slug>                # plan ritmi denetimi (seslendirmeden sonra; ipucu düzeltirken)
python hat/vid.py sablon <slug>               # şablon içerik denetimi (seslendirmeden önce; stil_rehberi §4b)
python hat/vid.py temizle <slug>              # dışa aktarılmış projenin final/ara dosyalarını sil (kopya doğrulanırsa)
python hat/vid.py calistir <slug>             # kullanıcı terminalde kendisi kullanırsa: her aşamada e/h sorar
```

Python: `C:\Users\Tekeli\Desktop\Youtube Pipeline-3\.venv\Scripts\python.exe` (proje içi sanal ortam, Python 3.12.10;
kurulum 2026-11-16). Sistemdeki varsayılan `python` / `py -3` 3.15'tir: KULLANMA, her komutta bu tam yolu (ya da
`.venv/Scripts/python.exe`) kullan.
Donanım (2026-11-16): AMD Radeon RX 7700 XT, NVIDIA yok → `KODLAYICI = "x264"` (`ayarlar_kullanici.json`). Real-ESRGAN
Vulkan bu kartta çalışıyor.
Seslendirme (kullanıcı kararı 2026-11-16): `SES_SAGLAYICI = "chatterbox"` — kullanıcının Masaüstü\tts klasöründeki yerel
Chatterbox (kendi `.venv`'i; EN Turbo `erkek_tok`, ES `erkek_es`). `hat/seslendirme.py` → `chatterbox_ses_uret`: tam metin
yolu, 20.000 karakterlik gruplar, her grup bir `speak.py` çağrısı (model yükleme ~30 sn), sonra hattın Whisper
hizalaması. Kredi yok. GPU tek: diğer YouTube Pipeline'la ortak kilit `tts\.ytp-kilit` (meşgulse bekler). Ayarlar
`ayarlar.CHATTERBOX_*`. Deneme: 144 karakter → 8 sn ses, Whisper eşleşme %96. **Kullanıcı ses kalitesini dinleyip
onayladı (2026-11-17).**
İnternet (2026-11-16): Claude'un Bash aracı korumalı alanda çalışıyor ve çoğu siteye çıkamıyor (google, NASA "bağlantı"
hatası verdi). İndirme yapan `vid.py` komutlarını (haritalar, devam, görsel aşaması) PowerShell aracıyla çalıştır.
Konum: önerilen `C:\dev\video-hatti` (Türkçe karakter ve OneDrive dışı; OpenCV ve ffmpeg için). Kod yolları göreli; projeyi
taşırsan `projeler/*/adaylar.json` içindeki mutlak kare yollarını da güncelle.

## Kontrol paneli

Masaüstündeki **“Video Hattı”** kısayolu (`pythonw hat/panel/baslat.pyw`, simge `hat/panel/statik/video-hatti.ico`):
panel çalışmıyorsa sunucuyu penceresiz başlatır, çalışıyorsa ikinci kopyayı açmaz; panel sekmesi önde olan tarayıcı
penceresini öne getirir, yoksa tarayıcıda açar (günlük: `hat/panel/baslat.log`, sunucu çıktısı `sunucu.log`).
Konsollu başlatma: `Panel.bat` (ya da `python hat/panel/sunucu.py`; port doluysa ikinci kopya açılmaz) → http://127.0.0.1:8765 . Kullanıcı projeleri, aşamaları, aday
seçimini, önizleme/son videoyu ve ayarları (seslendirme sağlayıcısı, ElevenLabs ses kimliği, API anahtarı) buradan
yönetir; onayı panelden de verebilir. **Bir projeye dokunmadan önce `vid.py durum <slug>` ile güncel durumu oku** —
kullanıcı panelden onaylamış ya da aşama çalıştırmış olabilir. API anahtarları Windows Kimlik Bilgisi Yöneticisi'nde
(`keyring`; girdiler `tarih-video-hatti/ai33_api_key` ve `tarih-video-hatti/elevenlabs_api_key`); asla dosyaya ya da
sohbete yazdırma. **GenAIPro anahtarı** önce `GENAIPRO_API_KEY` kullanıcı ortam değişkeninden (kullanıcının diğer
projeleriyle ortak), yoksa `tarih-video-hatti/genaipro_api_key` girdisinden okunur; dosyaya, komut satırına ya da ekrana
yazılmaz. Panel sunucusu yeniden başlatılırsa Claude'un araç ortamı süreç ayıramaz: sunucuyu arka plan görevi olarak
başlat ya da kullanıcıdan "Video Hattı" kısayolunu açmasını iste.

## Senaryo yazma (kullanıcı “<slug> için senaryo yaz” dediğinde)

0. **Dil:** senaryoyu projenin dilinde yaz (varsayılan İngilizce). İngilizce: tarih ve sayılar `August 6, 1945`,
   `on August 9`, `70,000`, `1.5 million`, `about / more than / nearly …`; ekran yazıları (`tarih`, `altbant`, `etiket`,
   `isim`, `unvan`, `satir1/2`, harita `baslik`/`vurgu`, rota yer adları: `Moscow`, `Vienna`, `Warsaw` …) İngilizce.
   Referans kanallar zaten İngilizce: §6 kalıp bankası yapı içindir; cümleleri yeniden kur, referans cümlelerini kopyalama.
   Kelime/dk hedefi İngilizce 165–185 (referanslardan ölçülü). Almanca projede: `6. August 1945`, `70.000`,
   `1,5 Millionen`, `rund / über …`, yer adları `Moskau`, `Warschau`; Almanca hedef 130–150 GEÇİCİ (`HEDEF_WPM_DIL["de"]`).
1. `stil_rehberi.md`'yi baştan sona oku; gerekirse `referans_notlari/` içinden ilgili videoların notlarına bak.
2. Konu için önce araştırma yap (tarihler, rakamlar, isimler doğrulanmış olsun; emin olmadığın rakamı yazma).
3. Rehber §4 iskeletine göre yaz: kanca (8 adım) → köprü → 3–5 katman (en derin ekonomik katman sonda, ~%50) →
   hüküm (tek gerçek soru + sayılı özet) → bedel/mit-gerçek → ders+bugün → çember kapanış → son 20–35 sn CTA.
4. Cümle kuralları §5 — **İngilizce hedef sütunu** (2026-11-07, 11 transkript: ortalama cümle 14–17 kelime, ≤6
   kelimelik %10–16, ≥25 kelimelik %15–20, ≥12 düzeltme [“It wasn't… It was…”, “X, not Y”, “not just”], soru %1–3,
   ~5 sayı/dk + ölçek çapası, tek metafor ailesi). V6 eski Türkçe 10–13 hedefiyle yazıldı ve fazla kesik çıktı.
   Yapı için `referans_metinler/<id>/<id>.txt` transkriptlerine bak (cümle kopyalama). Kalıp bankası §6 yapı içindir; cümleleri her videoda yeniden kur, referans
   videoların cümlelerini çevirme/kopyalama.
5. Görsel planlama §8.2/§9: arşiv sahnesinde ~5 sn anlatıma 1 medya, 3–4 `flas`, tez anlarında `altbant`, bölüm
   açılışlarında `tarih`, her coğrafi sıçramada `harita`, ilk anılan kişide `kisi`; katman sonu hükmünde (2–4 kez)
   `tez`, "önce … sonra …" sıralamasında `cizelge`.
6. **Harita ayı (KURAL):** her `harita` sahnesine, sahnenin anlattığı olayın ayını `ay` olarak yaz (ör. Mançurya
   saldırısı 9 Ağustos 1945 → `"ay": 8`). Hat o ayın NASA Blue Marble Next Generation mozaiğini kullanır (12 aylık set,
   `hat/harita_mozaik.py`); böylece kar örtüsü ve bitki örtüsü anlatılan aya uyar. Mozaikler bir kez indirilip
   `kutuphane/haritalar/` altında tutulur (`vid.py haritalar` hepsini indirir; eksik ay ilk kullanımda iner) ve
   `kaynaklar.md`'ye o ayın NASA kayıt sayfasıyla yazılır. Önizlemede haritanın mevsimini ayrıca gözle kontrol et.
   **Harita stili (2026-11-04):** varsayılan `ayarlar.HARITA_STIL = "parsomen"` (boyalı parşömen: bej kara, yeşil deniz,
   koyu kıyı, aralıklı serif etiketler, düz kadraj; referans Qb3h9aacNC0). Parşömende mevsim görünmez: kara/su maskesi
   ve kabartma Ağustos mozaiğinden gelir (`kaynaklar.md`'ye Ağustos mozaiği + Natural Earth yazılır); `ay` yine
   zorunludur. Sahne `"stil": "uydu"` ile eski Blue Marble görünümüne döner (perspektifli, mevsimli). Parşömende
   `"sinirlar": true` Natural Earth ülke sınırlarını çizer — bunlar **bugünkü** sınırlardır, yalnız dönemle aynıysa
   kullan. `bolge` dolgusu kara maskesiyle kırpılır (varsayılan renk kiremit; bej karada altın okunmuyor). Vurgu
   etiketi zemine göre renk alır (koyu zeminde krem, bej karada mürekkep).
7. **Yapı çeşidi ve şablon denetimi (KURAL, 2026-11-17; diğer kanalın YPP "tekrar eden içerik" reddi dersi):**
   yazmaya başlamadan önceki videoların `senaryo.json → yapi` alanlarına bak ve bu video için farklı bir
   `{"kanca", "iskelet", "kapanis"}` seç (stil_rehberi.md §4b); senaryoya `"yapi"` olarak yaz. **Vuruş planı (KURAL,
   2026-11-17):** yazmadan önce §4c'deki zaman çizelgesine göre planla (niş medyanı hedeftir: kanca ~95 sn, ilk kısmi cevap %18, doruk %57,
   asıl cevap %79, ~90 sn'lik bölümler, 5 tez tekrarı, ≥4 tohum–ödeme, açılış imgesi kapanışta, gövdede dakikada ~6 yeni
   özel ad ve ~4,7 rakam; denetimin sınırları daha geniştir, bkz. §4c) ve senaryoya `"vurus"` alanı olarak yaz (hangi sahne ne). Yazınca
   `python hat/vid.py sablon <slug>` çalıştır (seslendirmeden önce, saniyeler sürer; şablon denetimi + tahmini zamanla
   senaryo matematiği): ⛔ satırları (yasak kalıp, eksik `yapi`, eksik/bozuk `vurus`) senaryo aşamasını durdurur;
   matematik ⚠ satırlarını vuruşları kaydırarak ya da bilgi yoğunluğunu artırarak düzelt; ⚠ satırlarındaki ortak parçaları ve kanal kalıplarını yeniden kur, sınırlı
   kalıpları azalt. Denetimi geçmek için cümleyi bir kelime değiştirmek yetmez: yapıyı değiştir. `HAT_SABLON_GEC=1`
   yalnız kullanıcı açıkça isterse. Metin ver projesinde denetim yalnız uyarır (kullanıcının kelimeleri); deneme
   projesi (`proje.json → "deneme": true`) karşılaştırmaya girmez.
8. **İddia tablosu (KURAL, 2026-11-17):** `python hat/vid.py iddialar <slug>` senaryodaki tarih/rakam içeren her
   cümleyi `iddialar.json`'a yazar (Metin ver'deki tabloyla aynı biçim; senaryo değişince yeniden çalıştır — doldurulmuş
   satırlar aynı cümle için korunur). Satırları **yazandan bağımsız olgu denetçisi ajanlarıyla** doldur:
   `denetim.py iddia-girdi <slug> [--grup 30]` → her `denetim/iddia/girdi_N.json` için bir ajan (brifing
   `denetim_brifing/iddia.md`; çıktı `denetim/iddia/sonuc_N.json`) → `denetim.py iddia-uygula <slug> "sonuc_*.json" --yaz`.
   `yanlis` satırı düzelt; `supheli`/`dogrulanamadi` satırı çekinceyle yeniden kur ya da çıkar (ajanın `oneri`'si),
   sonra `vid.py iddialar` ile yeniden eşitle. Senaryo aşaması seslendirmeden önce tabloyu denetler: bekleyen satır,
   kaynaksız `dogru`, `yanlis` ya da tabloda olmayan cümle aşamayı **durdurur** (`HAT_IDDIA_GEC=1` yalnız kullanıcı
   açıkça isterse). Durumlar: `dogru` (kaynak URL zorunlu) · `supheli` · `yanlis` · `dogrulanamadi` · `iddia_degil`.
9. **Senaryo eleştirisi (KURAL, 2026-11-17):** `denetim.py elestiri-girdi <slug>` → iki eleştirmen ajanı, aynı girdiyle
   farklı mercek: `izleyici` (tutma: açılış, köprü, merak, ilk 3 dk, tohum–ödeme, bölüm sonları, sarkma) ve `editor`
   (yapay zekâ ağzı, şablon, belirsiz otorite, kulak için netlik, çift okunuş, ton). Brifing
   `denetim_brifing/elestirmen.md` (`{MERCEK}`, `{GIRDI}` = `denetim/elestiri/girdi.md`, `{CIKTI}` =
   `denetim/elestiri/sonuc_<mercek>.json`, `{HAT}`). Sonra `denetim.py elestiri-ozet <slug>` → `ozet.md`. `yuksek`
   bulguların hepsini uygula ya da neden uygulamadığını kullanıcıya söyle; `orta` bulgulardan anlamlı olanları uygula.
   Eleştirmen dersleri diğer kanalın izlenme verisinden ölçüldü (bkz. brifing); izleyici merceği onları arar.
10. Şablon denetimini (7) ve iddia eşitlemesini (8) son metinle bir kez daha çalıştır, `devam` ile çalıştır,
    `senaryo_ozet.md`'deki “Şablon denetimi”, “İddia tablosu” ve “Stil rehberi denetimi” uyarılarını düzelt, sonra
    kullanıcıya sun: eleştiri özetinden uygulananları ve uygulanmayanları, iddia tablosunun durum sayılarını da söyle.
11. **Telaffuz:** kullanıcı bir adın yanlış okunduğunu söylerse kökteki `telaffuz.json`'a ekle (dil → {yazım: okunuş},
    okunuş tek kelime, tire serbest); seslendirmeye giden metne uygulanır, ekran yazısı/altyazı asıl yazımla kalır, yalnız
    o kelimeyi içeren ses grupları yeniden üretilir. Videoya özel eski yol (`senaryo.json → "yazim"`) da çalışır.
12. **Kanal imzası (kimlik C, War Footing, 2026-11-18; ayrıntı `kanal_kimligi/KIMLIK.md`):**
    - **Açılış:** ilk sahne `dosya`; defter satırı `alt` alanına yazılır.
    - **Kapanış:** son hikâye cümlesi → `muhur` ("Paid by: …") → son sesli sahne `secim` (iki aday, yorumda 1 ya da 2) → bitiş kartı.
    - **Bölüm adları:** hesap kalemi biçimi. Kartta `satir1` FUEL / GRAIN…, `satir2` somut başlık. YouTube bölüm listesi `bolumler.txt` final render ile kendiliğinden üretilir: `00:00 Entry 017` … `Paid by …`.
    - **Anlatıcı sesi:** "we" + araştırmacı duruşu. "I" hiç yok; uydurma kişisel deneyim ("I found…") yok. "you" dakikada en fazla bir kez, yalnız belgeyi ya da ekranı işaret ederken. Bilinmeyen açıkça söylenir, görüş ayrılığında iki taraf adıyla verilir.
    - **Denetim:** rehber denetimi bunların hepsini uyarı olarak denetler.

## Metin ver: hazırlık (kullanıcı “<slug> metnini hazırla” dediğinde)

İki giriş var: **Konu ver** (senaryoyu sen yazarsın, yukarıdaki bölüm) ve **Metin ver** (kullanıcının metni).
Metin ver projesi panelden ya da `vid.py metin "Başlık" metin.docx [--sinir kullanici]` ile açılır; `proje.json` →
`mod: "metin"`, aşamalar `hazirlik → senaryo → gorsel → onizleme → final`. Açılışta kod `kaynak_metin.txt`'yi
yazar, metni sahnelere böler (`sahne_siniri: kullanici` → her boş satırla ayrılan blok bir sahne; `otomatik` →
paragraf/cümle sınırında ~25–60 kelimelik sahneler) ve tarih/rakam içeren cümleleri `iddialar.json`'a aday yazar.

**Dil:** metnin dili kelime sıklığından algılanır (`hazirlik.dil_algila`; `en` | `de` | `tr`; İngilizce iddia biçimleri: `July 31, 1932`, `70,000`, `more than 6 million`) ve `proje.json` →
`dil`'e yazılır. İddia adayları dile göre çıkarılır: Almancada `6. August 1945`, `15.8.1945`, `8:15 Uhr`,
`20. Jahrhundert`, `70.000`, `1,5 Millionen`, `siebenhunderttausend`, `drei Tage` ve önündeki `rund / über /
mehr als / fast / knapp / etwa / ca. / bis zu …` (Türkçede `yaklaşık / en az / neredeyse …`) alıntıya dahil
edilir. Cümle bölme sıra sayısı (`6.`, `2. Dünya Savaşı`) ve kısaltmalarda (`z. B.`, `ca.`, `M.Ö.`) bölmez.
Whisper hizalaması ve hece yedeği projenin diliyle çalışır; Edge sesi ve ElevenLabs `language_code` projenin
dilinden gelir. Stil denetimi dile göre: Almancada „nicht … sondern …“ sayımı ve „abonniert / Kommentare“ CTA'sı —
Almanca eşikler GEÇİCİ (İngilizce eşikler referanslardan ölçülü); Almanca projede bunu kullanıcıya belirt.

**KURAL: kullanıcının kelimelerine dokunma.** Ne yazım düzeltmesi, ne noktalama, ne “daha iyi” cümle. Kod bunu
denetler (`hazirlik.butunluk`): sahnelerin metni `kaynak_metin.txt` ile kelimesi kelimesine aynı olmalı; aynı
değilse hazırlık da seslendirme de durur. Kullanıcı sınırlarında bölme de değiştirilemez.

1. `stil_rehberi.md`, `kaynak_metin.txt`, `senaryo.json` (taslak) ve `iddialar.json`'u oku.
2. `senaryo.json`: her sahneden `taslak` alanını kaldır; `tip`, `medya` (İngilizce `sorgu`, `tur`, metinde geçen bir
   `ipucu` kelimesi, gerekirse `etiket`), `tarih`, `altbant`, `flas`, harita sahnesinde **`ay`** ata (Konu ver ile
   aynı kurallar: §8.2/§9, harita ayı kuralı). Otomatik bölmede sınırları yeniden düzenleyebilirsin (kelimeler aynı
   kalmak şartıyla). Sessiz `baslik` sahnesi (metin "") eklenebilir; metni olan sahne eklenemez.
3. `iddialar.json`: her satıra `iddia` (tek cümlelik özet), `kaynak` (URL), `kaynak_baslik`, `durum` (`dogru` |
   `supheli` | `yanlis` | `dogrulanamadi`) ve gerekirse `not_` yaz; adaylarda olmayan tarihsiz iddiaları da ekle
   (`tur: ["iddia"]`, `alintilar` metinden birebir alıntı). Her iddiayı web'de araştır; emin değilsen `supheli`.
   Metni düzeltme — yalnızca işaretle.
4. İstersen `iddialar.json` → `oneriler`: `[{sahne, oneri, neden}]` (stil ya da doğruluk önerisi). **Uygulama.**
   Kullanıcı “öneri N'i uygula” derse metni değiştir, `kaynak_metin.txt`'yi de aynı şekilde güncelle ve söyle.
5. `vid.py devam <slug>` → bütünlük + şema + stil denetimi (yalnızca uyarı; süre ve kelime/dk seslendirmeden önce
   tahmini) → `hazirlik_ozet.md`. Eksik varsa liste verir. Sahne bölmesini ve iddia tablosunu (işaretlileri
   vurgulayarak) kullanıcıya göster ve onayını bekle; sonrası normal akış.

## Aşamalar ve onay kuralı (ZORUNLU)

`senaryo → gorsel → onizleme → final`. Her aşama bitince durum `onay_bekliyor` olur.

**Sesi sona alma (2026-11-18):** `proje.json → "ses_sonra": true` olursa senaryo aşaması seslendirmeden biter. Süreler tahmini hızla hesaplanır, `senaryo_ozet.md` bunu TAHMİNİ diye yazar. Eksik ses, önizleme render'ının başında üretilir (`uretim.uret` → `senaryo.seslendir`). Ne zaman kullanılır: GPU (Chatterbox) başka hattayken görsel seçimi beklemesin. Görsel aşaması sese bağlı değildir. Ses gelmeden çalışmayanlar: `denetim.py ornek-kareler`, `vid.py ritim`, **`kunye-girdi`** (künye turu önizlemeden önce zorunlu olduğu için ses_sonra modunda sesi görsel onayından hemen sonra üret: `senaryo.seslendir`, ~28 dk / 26 dk ses). Gerçek süre ve kelime/dk önizlemede ölçülür.

1. Aşamayı `devam` ile çalıştır.
2. Çıktıları **kendin incele** (aşağıdaki listeye bak), sorunları düzelt, sonra kullanıcıya göster/özetle.
3. **Kullanıcı açıkça "onay / tamam / devam" demeden `onayla` çalıştırma.** Bir aşamanın onayı sonrakini kapsamaz.
4. **Onayı asla kendi yorumunla verme (KURAL).** Talimat bir aşama onayını gerektiriyor gibi görünse bile (ör.
   "seçimleri uygula ve önizlemeyi yeniden üret" → görsel aşamasının yeniden onaylanması gerekir) `onayla`yı
   çalıştırmadan önce dur ve kullanıcıya hangi aşamayı neden onaylaman gerektiğini söyleyip sor. Daha önce verilmiş
   bir onay, aşama yeniden çalıştırıldıktan sonra geçerli değildir.
5. Kullanıcı değişiklik isterse düzelt, aşamayı yeniden çalıştır (`geri` gerekebilir), tekrar onay iste.
6. **Final render'dan sonra (KURAL)** kullanıcıya şunları raporla: çözünürlük, fps, dosya boyutu, ortalama bit hızı
   ve kullanılan kodlama ayarları (kodlayıcı, CQ/CRF, maxrate/bufsize, ses bit hızı). Hat bunları ölçüp `devam`
   çıktısında `▸` satırları olarak yazar ve `final_teknik.md`'ye kaydeder; değerleri oradan aynen aktar.

| Aşama | Ne yapar | İncelenecek |
|---|---|---|
| hazirlik (yalnız Metin ver) | Kelime bütünlüğü + şema + stil (uyarı) + iddia tablosu | `hazirlik_ozet.md`, `iddialar.json` |
| senaryo | `senaryo.json` doğrular, sahneleri paralel seslendirir (seçili sağlayıcı: Edge / ElevenLabs / ai33) | `senaryo_ozet.md` (süre, kelime/dk, sahne tablosu) |
| gorsel | Her medya yuvası için önce `kutuphane/`, sonra NARA → Internet Archive → Commons arar; klipleri indirmeden kare çeker | `secim_ozet.jpg`, `adaylar/<yuva>.jpg`, `secim.json` |
| onizleme | Seçilenleri kütüphaneye indirir, 960x540/12 fps hızlı render | `onizleme.mp4`, `kaynaklar.md`, `hazir/yuz_kontrol.md` |
| final | 1920x1080/25 fps çok çekirdekli render + ses miksajı + altyazı | `final.mp4`, `kaynaklar.md`, `altyazi.srt`, `final_teknik.md` |

**Görsel aşamasında:** varsayılan seçim ilk adaydır ve çoğu zaman yanlıştır. Her `adaylar/<yuva>.jpg` sayfasına
bakıp sahnenin anlatımına en uygun aday ve kareyi `sec` ile seç (klipte harf = başlangıç anı). Uygun aday yoksa
o medyanın `sorgu`sunu değiştir (`adaylar.json` aynı sorguyu önbellekten okur; sorgu değişince yeniden arar) ve
`devam` ile aşamayı tekrar çalıştır. Kütüphanedeki klipler aday olarak kaynak filmin tamamıyla sunulur ("KÜTÜPHANE"
yazar); aynı aralık seçilirse yeniden indirilmez. Son olarak `secim_ozet.jpg`'yi kullanıcıya göster.
Eski bir son render'ı silme: yeniden üretmeden önce `projeler/<slug>/arsiv/` altına taşı (dışa aktarımdan sonra
bkz. "Disk temizliği").

## Denetim akışı (alt ajanlar; `hat/denetim.py`, brifingler `hat/denetim_brifing/`)

V3–V8'de geçici klasörde kopyalanıp uyarlanan betiklerin kalıcı hali (2026-11-10). Komutlar proje adını alır, çıktılar
`projeler/<slug>/denetim/` altına yazılır; ayrıntı: `python hat/denetim.py -h`. Brifinglerdeki `{PROJE}` (proje
klasörü), `{HAT}`, `{GIRDI}`, `{CIKTI}`, `{KLASOR}` yer tutucularını ajanı başlatırken doldur.
0. **`projeler/<slug>/denetim/konu.md`** (görsel aşamasının başında yaz, turlar ilerledikçe büyüt): konu ve dönem,
   kişiler, yer adı biçimi, iyi Commons kaynakları/örnek sorgular, **kabul edilmiş durumlar** (bilerek seçilen modern
   fotoğraf, genel görüntü, uzak tekrar …). Bütün brifingler bunu okutur.
1. **Seçim (görsel aşaması):** `secim-girdi <slug> --grup 8` → 8 seçici ajan (`secici.md`; girdi
   `denetim/secim/girdi_N.json`, çıktı `denetim/secim/sonuc_N.json`) → `secim-uygula <slug> "sonuc_*.json" --yaz`
   (null'lar `denetim/secim/null.json`) → `commons-girdi <slug> <null.json> --grup 6` → Commons ajanları
   (`secici_commons.md`, araç `denetim.py ara`) → `hedef-uygula <slug> "sonuc_*.json" senaryo --yaz` → `vid.py geri
   <slug> gorsel` + `devam` → `hedef-uygula … secim --yaz`. Ajanlar arası tekrarı (aynı dosya, aynı nesnenin farklı
   fotoğrafı) sen ayıkla; `atla` ya da eski görsel. Sonra `vid.py ritim`.
2. **Künye (ZORUNLU, önizlemeden önce; V8'de unutulunca yazılı kare %40 kaldı):** `kunye-girdi <slug>` → 2 künye ajanı
   (`kunye.md`) → `kunye-uygula <slug> "sonuc_*.json" --yaz`. Künye senaryo alanıdır; görsel onayını bozmaz.
   **Ağ (2026-11-18):** archive.org MP4 kaynakları ilk kullanımda `kutuphane/kaynak_onbellek/`'e bütünüyle iner (≤1,5 GB; ffmpeg'in paralel uzak akışları "Error number -138" ile kopuyordu). Haritada göller Natural Earth `kutuphane/haritalar/sinirlar/ne_50m_lakes.geojson`'dan su sayılır (yoksa yalnız renkten; Erie kara görünüyordu).
   **Film tekrarı:** aynı filmi birden çok yuvada kullanırken `secim.json` → `bas` her yuvada farklı olmalı; aday listesi filmin yalnız 4 anını örnekliyor (kauçuk pilotunda 10 yuva 4 anı paylaştı). Filmin 10 sn'lik kontak sayfasıyla seç.
3. **Önizleme denetimi (en az 2 tur):** `plan-tablo <slug> --grup 4 --tur a` → 4 denetçi (`denetci.md`, klasör
   `denetim/tur_a/denN`) → `bulgular <slug> --tur a` → düzelt (senaryo alanları; yeni görsel gerekiyorsa 1. adımın Commons
   turu) → önizlemeyi yeniden üret → `--tur b` ile değişenlere odaklı ikinci tur (`denetci.md` → "İkinci tur" bölümüne
   ek bilgi ver). Kenar bandı bulgusunda önce `kenar <slug> <yuvalar>` ile kaynağı ölç: kaynakta şerit varsa `kirp`,
   yoksa kod/sığdırma sorunudur. 2. tur V8'de üç kod hatası buldu (sığdırma bandı, harita önbelleği, PNG saydamlığı).
   **Önizlemeyi yeniden üretmek:** aşama `onay_bekliyor` iken `devam` yeniden çizmez ("onay bekliyor" yazıp çıkar); önce
   `vid.py geri <slug> onizleme`, sonra `devam`. Yalnız senaryo alanı (kırpma, künye, etiket, `atla`, harita) değiştiyse
   görsel aşamasına dönmek gerekmez; görsel seçimi ya da `sorgu` değiştiyse `geri gorsel` + kullanıcının yeniden onayı gerekir.
   Çıktıda `plan birimi … çizilecek` satırını gör: yoksa önizleme eskidir (V10'da bir kez eski videoya plan tablosu çıkarıldı).
5. **Otomatik ön denetim (KURAL, 2026-11-11; kullanıcı hedefi: "videolar hatasıza yakın çıksın, kontrol mekanizmaları iyi
   olsun"):** `hat/denetim_otomatik.py` her önizlemenin sonunda kendiliğinden çalışır ve `denetim/otomatik.md` yazar
   (elle: `denetim.py otomatik <slug> [--hepsi]`). Mekanik hataları arar: senaryoda olup anlatımda geçmeyen `ipucu`;
   ekran yazısında fonetik ad (`yazim`), karışık künye tarih biçimi, anlatımla birebir olmayan tez/alıntı; tarih etiketi
   ekrandayken başka yıl söyleyen künye ya da günümüz fotoğrafı; etiket altında renkli görsel; film yuvasında yanlış aday,
   plandan kısa aralık, iki yuvada aynı film görüntüsü; aynı görselin tekrarı; 12 sn üstü tek fotoğraf; beklenmeyen
   sessizlik, ses yüksekliği/tepe; yamalı ya da hece yedeğine düşen sahne; soluk/bulanık klip; tek karelik yanıp sönme;
   kadraja giren kâğıt/tarama kenarı (`KENAR`, 2026-11-12; yalnız bilgi — düz beyaz kenar kusur sayılmaz, bkz. 7. madde).
   **Yüksek bulgu varken önizleme kullanıcıya sunulmaz; orta bulguların her biri ya düzeltilir ya da gerekçesiyle
   `denetim/konu.md`'ye "kabul" yazılır.** V10'da ilk çalıştırmada ajanların iki turda kaçırdığı film aralığı taşmasını
   buldu. Yeni bir hata türü elle bulununca buraya denetim olarak eklenir (eşikler dosyanın içinde, V10'da ayarlandı).
6. **Ana oturumun kendi göz turu (KURAL, 2026-11-11):** ajan turlarından sonra `plan-tablo <slug> --grup 1 --tur c` +
   `denetim.py temas <slug> --tur c` → bütün planlar 5×4 temas sayfalarında (`denetim/tur_c/temas_NN.jpg`, 400 plan ≈ 21
   sayfa); hepsine kendin bak. V10'da ajanların kaçırıp bu turda çıkanlar: 1953 etiketi altında günümüz renkli fotoğrafı,
   Forrestal'ın günlüğü diye gösterilen 1945 tarihli Truman günlüğü, 1946 etiketi altında 1949 filmi, parlak modern vektör
   haritalar, sis gibi film kopyaları. Ayrıca `denetim.py` çıktısındaki bütün ekran yazılarını baştan sona oku (yazım,
   tutarlılık, doğrulanmamış yıl). Sesi dinleyemezsin: kullanıcıya bunu açıkça söyle (yamalı sahneleri adıyla ver).
7. **Son render denetimi (KURAL, 2026-11-12):** önizleme 960 px küçük resimlerle, son render kütüphanedeki orijinal +
   büyütülmüş dosyalarla çizilir; bu yüzden son render da denetlenir. Otomatik denetim final bitince kendiliğinden
   `final.mp4` üzerinde çalışır → `denetim/otomatik_final.md` (elle: `denetim.py otomatik <slug> --video final`).
   Sonra `plan-tablo <slug> --grup 1 --tur f --video final` + `temas <slug> --tur f` ile son videonun temas sayfalarına
   kendin bak; kırpılmış yuvaların karelerini tam boy aç (kenarlar temas sayfasında görünmez). Kusur varsa senaryo
   alanını düzelt, eski `final.mp4`'ü `arsiv/`'e taşı, `vid.py geri <slug> final` + `devam` (yalnız değişen planlar çizilir).
   **Beyaz kâğıt kenarı kusur değildir (kullanıcı kararı 2026-11-12: "kenarda o tarz bir beyazlık doğal duruyor, sorun
   yok"):** fotoğraf baskısının düz beyaz kenarı kadrajda kalabilir; bunun için kırpma, yeniden render ya da ajan bulgusu
   yok. `KENAR` denetimi yalnız bilgi (düşük) verir. Kırpılacak olan kenardaki YAZI ve DAMGADIR (negatif numarası,
   basılı başlık, kurum damgası, dergi başlığı).
   Finali yeniden çizdiren kusurlar: yanlış görsel/etiket/yazı, ses, donan ya da bozuk plan. `denetim.py kenar` kirli beyaz kâğıdı ve baskı kenarını da ölçer
   (düz renkli çizimde ve aşırı pozlanmış zeminde yanlış alarm verebilir; kare şeridine bakarak karar ver).
4. **Ritim:** ipucu ihlallerinde `ritim-duzelt <slug> --yaz` (asgari 1,65 sn; yer yoksa `atla`), sonra `vid.py ritim`.

## senaryo.json şeması

```json
{"baslik": "…", "aciklama": "…", "sahneler": [ {sahne}, … ]}
```
Ortak alanlar: `id` (benzersiz, s01…), `tip`, `metin` (anlatım; boşsa sahne `sure` sn kadar sessiz sürer),
`flas` (true → kırmızı film yanığı + gümbürtü; bölüm geçişlerinde), `medya` (yuvalar).
Medya yuvası: `{"tur": "klip"|"foto", "sorgu": "İngilizce arşiv araması", "etiket": "KART ETİKETİ", "ipucu": "kelime"}`
— `ipucu`, anlatımda o kelime söylendiğinde planın kesileceği/kartın düşeceği yerdir. Daha önce indirilmiş bir
öğe için `sorgu` yerine `"kutuphane_id": "…"` yazılabilir.
`"kunye": {"baslik": "London after a German raid", "alt": "Harrington Square, 9 September 1940"}` → görsel künye
plakası (videonun dilinde). **KURAL (kullanıcı kararı 2026-10-30):** yalnız kaynakta (Commons açıklaması/tarih/yazar,
kaynaklar.md) kesin bilgisi olan görsele yazılır; emin olunmayan görselde yalnız yer + yıl, o da yoksa `kunye` yazılmaz
(plaka çıkmaz). Günümüz fotoğrafı kendi yılıyla yazılır („photographed 2012“). Kartlarda başlık = `etiket`, `alt` künyeden.
Sahne alanı `"muzik_sus": true` → o sahne boyunca müzik susar (dramatik an).
Medya alanı `"kirp": {"alt": 0.155, "ust": 0, "sol": 0, "sag": 0}` (oran) → kütüphane dosyasına dokunmadan kırpılmış kopya
(`hazir/kirpik/`, `uretim.cozumle`): kartpostal altındaki basılı yayıncı satırı gibi künye kırpıcısının yakalamadığı
kenarlar için (2026-10-31, Hendaye kartpostalı).
Medya alanı `"renk": false` (2026-11-11) → renkli fotoğraf/harita tek renge zorlanır (hat tonu çizimde gelir): tarih etiketi
altındaki günümüz fotoğrafı ya da parlak modern vektör harita sepya baskı gibi dursun diye (`hazir/kirpik/…_g.jpg`).
Medya alanı `"duzen": "kart" | "tam" → fotoğrafın en/boy oranına göre verilen düzeni zorlar (2026-11-08: yüzleri
büyük geniş kartpostal tam kadrajda "sığdırılıp" bir yanında koyu bant bırakıyordu → `kart`).
**Yazı katmanları (2. adım, 2026-10-31; arşiv sahnesi):** `"satirlar": [{"metin": "Rocky farmland.", "ipucu": "Rocky"}, …]`
(2–4 kısa cümle, sol ortada beyaz serif, söylendikçe alt alta eklenir; metin anlatımdan birebir); `"buyuk_yazi":
{"metin": "7 HOURS", "ipucu": "seven", "alt": "italik açıklama", "bas": sabit sn, "boy": 96}` (görsel üstü büyük serif
rakam/söz, sağ ortada; açılışta `{"metin": "1940", "bas": 0.6, "boy": 150}`); `"altbant"` tek metin ya da
`[{"metin", "ipucu"}, …]` (sırayla birbirinin yerini alan etiketler; kapanış CTA'sı). Kart planında kart sola kayar,
yazı sağına; sığmayan yazı küçülür. Bir sahnede tek katman türü (etiket / satırlar / büyük yazı). Harita sahnesi
`"bolge": [{"ad": "Spain", "renk": [r,g,b]}]` → Natural Earth 110m ülke sınırı boyanır (kamu malı;
`kutuphane/haritalar/sinirlar/`); yalnız modern sınırı 1940 sınırıyla aynı ülkeler (Fransız Fas vb. boyanmaz).

| tip | medya | alanlar |
|---|---|---|
| `arsiv` | 1–8 (klip/foto karışık; sahne bu kadar plana bölünür) | `tarih` (sol üst etiket), `altbant` (kırmızı alt bant) |
| `kartlar` | 1–4 foto | her medyada `etiket`, `ipucu`; `kagit: true` krem zemin |
| `harita` | – | `ay` (1–12, **zorunlu**); `rota` / `vurgu` / `oklar` / `menzil`'den en az biri (ayrıntı: aşağıda "Harita öğeleri"); `rota`: ["Berlin", …] ya da [["Yer", boylam, enlem], …]; `vurgu`: [{"metin","lon","lat"}] (rota adıyla aynı olan vurgu çizilmez; etiketler çakışmayacak yere kayar, rota işaretçileri de engeldir; tek noktalı rota = yalnız işaretçi, çizgi yok); `bolge`; `yil`, `baslik` |
| `grafik` | – | `ust`, `baslik`, `cubuklar`: [["ETİKET", sayı], …], `birim`, `ondalik`. **Çizgi grafik:** `"tur": "cizgi"`, `"noktalar": [["1940", 95.5], ["1945", 47.3], …]` (zaman içinde değişen tek seri, 3+ nokta; çizgi her noktaya değer söylendiği anda varır) |
| `rakam` | 0–2 foto | `buyuk` (büyük serif yazı), `alt`, `kaynak`, `ipucu` |
| `kisi` | 1 foto | `isim` (el yazısı etiket), `unvan` |
| `baslik` | 0–1 (bulanık arka plan) | `satir1`, `satir2` (kırmızı kutu). **Kimlik C (ızgara düzeni, 2026-11-17):** `satir1` = **hesap kalemi** etiketi (FUEL, GRAIN, RAIL…; 2026-11-18, "PART ONE" yazılmaz), `satir2` başlık (somut, ≤ 40 karakter) — **yazıldığı gibi** (büyük harfe çevrilmez; normal büyük/küçük harf yaz), `alt` italik alt satır, `no` numara (yoksa videodaki sırası: 01, 02 …); numara bloğu soldan kayar, başlık maskeden çıkar |
| `dosya` | – | **Açılış dosya etiketi (kanal ritüeli, kimlik C; 2026-11-17): her videonun İLK sahnesi.** `dosya` (kayıt no, ör. "017". Kanal genelinde sıralıdır: yayınlanan videoların sayısı + 1. Ekranda "ENTRY" etiketiyle görünür), `tarih` ("22.06.1941" ya da "06.1498"), `yer` ("BREST-LITOVSK"; büyük harfe çevrilir), `alt` = **defter satırı** (seri biçimi 2026-11-18). Biçimi "Book II · The Second World War". Defter listesi `kanal_kimligi/KIMLIK.md`'dedir. Yoksa rehber denetimi uyarır. Split-flap tabela: harfler soldan sağa sırayla, rastgele çevrilerek oturur (Lora Bold). Zemin: videoda harita varsa soluk petrol harita, yoksa fildişi kâğıt. Sessizse `sure` (varsayılan 3,6 sn); `metin` verilirse kancanın ilk cümleleri üstünde okunur |
| `muhur` | – | **Kapanış mührü (kanal ritüeli, kimlik C; 2026-11-18)** — son hikâye cümlesinden hemen sonra, CTA'dan önce (son üç sahneden biri olmazsa rehber denetimi uyarır). `odeyen` (zorunlu; ≤ 40 karakter, ör. "the grain farmers of Ukraine" → ekranda "Paid by: …"; her videoda yeni yazılır, anlatımın son cümlesiyle aynı fikir), isteğe bağlı `sonraki` (`{"dosya": "018", "tarih": "06.06.1944", "yer": "Normandy"}` — bir sonraki videonun kaydı; harfler 2,3. sn'de dönerek ona çevrilir, altında "Next entry · Book II"). Kayıt no / tarih / yer / defter satırı açılış `dosya` sahnesinden kendiliğinden gelir. Sessiz sahne (`metin` boş): 3,4 sn, `sonraki` varsa 5,4 sn. Mühür: "PAID · ENTRY 017 · CLOSED" (Lora Bold, petrol; koyu zeminde açık petrol) |
| `secim` | – | **CTA seçim kartı (kanal ritüeli, kimlik C; 2026-11-18): son sesli sahne** (değilse rehber denetimi uyarır), `muhur`dan sonra. `adaylar`: tam 2 aday, her biri `{"baslik": "The fuel that ran out at Normandy", "tarih": "1944", "yer": "Normandy", "ipucu": "Normandy"}`; kart ipucu (yoksa başlık) söylendiği anda gelir, numarası (1 / 2) split-flap hücrede döner. `oy_ipucu` (varsayılan "write") söylenince iki kartın çerçevesi vurgulanır. Üstte "NEXT ENTRY · YOUR CHOICE". `metin` = CTA cümleleri (iki aday + "write 1 or 2" + abone çağrısı; her videoda yeniden yazılır, adaylara kayıt numarası verilmez) |
| `tez` | 0–1 (bulanık, karartılmış arka plan; yoksa koyu kâğıt) | `satir1` (büyük serif büyük harf, krem), `satir2` (vurgu kutusunda, soldan sağa açılır); her satır anlatımda söylendiği anda gelir. Bölüm sonu hükmü / kapanış tezi için (referans Qb3h9aacNC0: "THE FINNS HAD WON THE ADMIRATION OF THE WORLD. / THEY HAD NOT WON THE WAR."); metin anlatımdan birebir |
| `alinti` | 0–1 foto (portre, solda kart) | `soz` (anlatımdan birebir; söylendikçe kelime kelime gelir), `kim`, `kaynak` ("recorded by Felix Chuev, Moscow, 1981"). Sahnenin tamamı ya da çoğu alıntıysa kullan; alıntıdan sonra uzun anlatım süren sahnede arşiv + `satirlar` daha iyi (2026-11-11) |
| `belge` | – | `ust` ("Moscow, August 7, 1946"), `baslik`, `satirlar`: [{"metin", "ipucu", "vurgu": true}] (daktilo; satır söylendiği anda yazılır, `vurgu` satırının altı çizilir), `dipnot`. **Tıpkıbasım değil özet:** `dipnot` bunu söyler ("Summary of the note's five proposals"); uydurma alıntı/antet yazılmaz, yalnız kaynağı doğrulanmış içerik (2026-11-11) |
| `cizelge` | – | `notlar`: 2–5 × {"ust": "1939", "metin": "First the bases", "ipucu": "bases"} (iple bağlı kâğıt notlar, daktilo; her not kendi ipucusunda düşer; sığmazsa kamera en yeni notu izler, sonda hepsini gösterir); `etiket` (sol üst bölüm etiketi). "Önce … sonra … ardından …" sıralama cümlesi için |

Arşiv sahnelerinde planlar ortalama ~5 sn olmalı: 15 sn'lik bir anlatıma 3 medya ver (bkz. stil_rehberi.md).

**Harita öğeleri (2026-11-11, V10 görsel incelemesi; önce/sonra kareleri kullanıcıya gösterildi):**
- **Topografya dili (kimlik C, 2026-11-17; Motion Stil Atlası 15):** parşömende rota kesikli çizgi, rota ve `nokta` yer adları
  kutusuz **italik** (yazıldığı gibi; rota çizgisi de etiket engeli), sağ alt köşede merkez koordinatı. Rota adlarını
  normal büyük/küçük harfle yaz ("Venice", "Alexandria").
- **Bölge:** `"bolge": [{"ad": "Bulgaria"}, {"ad": "Soviet Union", "alfa": 105}, {"noktalar": [[lon, lat], …], "renk":
  [122, 36, 28], "alfa": 150, "ipucu": "kelime"}]`. `ad` Natural Earth ülkesi ya da **bileşik ad** (`sahneler.BILESIK_BOLGE`:
  `Soviet Union` [1945–1991 sınırı; 1939 öncesi için kullanma], `Yugoslavia`, `Czechoslovakia`); `noktalar` serbest
  çokgendir (tarihî bölge: Kars oblastı, işgal bölgesi — yaklaşık çiz, başlıkta/anlatımda "claim / zone" de). Dolgu kara
  maskesiyle kırpılır, bileşik bölgede iç sınır görünmez. **KURAL: bir devletin baskısı/varlığı anlatılıyorsa haritada
  bölgesi boyanır; yalnız yazı etiketi yetmez.**
- **Vurgu:** `{"metin", "lon", "lat"}` ülke/deniz adıdır (aralıklı serif). **Şehir için `"nokta": true`** (nokta işareti +
  koyu kutulu etiket). `"ipucu"` verilirse söylendiği anda gelir. Etiketler çakışırsa kayar; kadraj etiket genişliğini
  de kapsar. Küçük su/yer adını (Marmara gibi) etiketleme: sığmaz, kayar.
- **Rota:** `"ok": true` → ucunda ok başı (adlı varışta yok). **Deniz rotası (KURAL): `"deniz": true` yaz ve ara
  noktaları denizden geçir**; önizleme/son render `sahneler.rota_kara_denetimi` ile parşömen kara maskesinde denetler,
  0,7°'den uzun kara geçişini "deniz rotası karadan geçiyor" diye uyarır (Boğazlar ve liman çevresi sayılmaz). Kara
  rotasında `"deniz": false`. Akdeniz için denenmiş ara noktalar: Cebelitarık (−5.6, 35.95) → (−2, 36.2) → (5, 37.6) →
  (9, 38.0) → (11.3, 37.35) → (13.5, 36.4) → (17, 36.0) → (21.5, 36.0) → (23.2, 35.98) → Ege.
- **Ok:** `"oklar": [{"den": [lon, lat], "e": [lon, lat], "ipucu": "kelime", "egri": 0.18}]` → eğri saldırı/baskı oku
  (en az ~1,5° uzunluk; kısa ok lekeye döner). Yalnız gerçekten hareket/saldırı anlatılırken.
- **Menzil:** `"menzil": [{"merkez": [lon, lat], "km": 2400, "ipucu": "kelime"}]` → büyüyen kesikli çember (füze/uçak
  menzili); "rota" ile iki şehir arasına çizgi çekme.
- **Rota varışı:** `"rota_bitis": "kelime"` → rota o kelime söylenirken tamamlanır (varsayılan en çok 3,6 sn; uzun anlatımda
  gemi limana cümleden önce varıyordu, V10 s061).
- **Tarih etiketi ve vurgu etiketi süresi (KURAL, 2026-11-11, V10 denetimi: 11 sahnede etiket sonraki planı yanlış
  tarihledi — Rumeli Hisarı üstünde "MOSCOW, 1970s"):** `tarih` ve `altbant` liste olabilir: `[{"metin": "SEPTEMBER 24, 1946"},
  {"metin": "OCTOBER 18, 1946", "ipucu": "October"}, {"metin": "", "ipucu": "Greece"}]`; her öğe ipucusunda öncekinin yerini
  alır, **boş metin etiketi kaldırır**. Sahnenin sonraki planı başka yer/yıl/kişi gösteriyorsa etiketi o planın ipucusunda
  kaldır; alıntı etiketi alıntı bitince kalksın. `{"metin": "…", "ipucu": "kelime"}` tek öğeyle etiket geç de gelebilir.
- Parşömende başlık koyu plakadadır (köşe gölgesi kalktı). Kısa harita sahnesinde (< 4 sn) bölge/vurgu/menzile `ipucu` ver
  (varsayılan gecikmeler 1–2,2 sn).
- **Grafik:** yerleşim çubuk sayısına göre ölçeklenir (2–3 çubukta kalın çubuk, büyük yazı, dikeyde ortalı).
  **Çizelge:** son not cümlenin sonundaysa geri çekilme not düşerken başlar, sahne bitmeden tüm notlar görünür. 4+ not iki sıraya dizilir (kamera kaymaz).
- **Kart zemini (kullanıcı seçimi 2026-11-11: "koyu + krem + soluk harita karışık"):** sahne alanı `"zemin": "koyu" |
  "krem" | "harita"`. Varsayılan: rakam sahnesi **krem kâğıt** (yazı mürekkep rengi), diğerleri koyu doku. `"harita"` =
  videonun en son harita sahnesinin altlığı, bulanık/soluk/karartılmış: **yer ya da coğrafya anlatılan kart planlı arşiv
  sahnesinde ve kişi kartında** kullan (her sahnede değil; kabaca kart sahnelerinin üçte biri). Açık yazı taşıyan
  sahnelerde (arşiv kart planı, kişi) krem kullanılmaz (kod koyuya çevirir). Koyu ahşap ve yeşil çuha denendi, reddedildi.
- **Künye ve tarih yazıları** %18 büyüdü (künye 20/15,5 birim, tarih 22 birim; telefonda okunmuyordu).
- **Örnek kare denetimi (KURAL, önizlemeden önce):** `python hat/denetim.py ornek-kareler <slug>` medyasız sahnelerin
  (harita, grafik, çizelge, belge, alıntı, kapanış) karelerini `denetim/ornek/sayfa_N.jpg` olarak çizer ve deniz rotası
  uyarılarını yazar; görsel seçimi beklemeden bak, etiket çakışması/kadraj/taşma hatalarını render'dan önce düzelt.
  **Kapanış kartı:** üstte "WATCH NEXT" çerçevesi (16:9) ve "SUBSCRIBE" dairesi, altta kaynaklar — kullanıcı YouTube
  bitiş ekranı öğelerini bu çerçevelere oturtur.
- **Seslendirme ibaresi yok (KURAL, kullanıcı kararı 2026-11-11, kesin):** kapanış kartında, ekran yazılarında ve
  Claude'un yazdığı video açıklamalarında "Narration: AI voice" / "KI-Stimme" / "yapay zekâ seslendirmesi" YAZILMAZ
  (`kaynakca.kunye`). Müzik atfı (CC BY) kendi satırında kalır. `kaynaklar.md` iç kayıttır; açıklamaya aynen yapıştırılmaz.

## Kaynak kuralları (değiştirme)

- Kaynaklar: **Internet Archive, NARA, Wikimedia Commons**. **Lisans şartı kaldırıldı (kullanıcı kararı,
  2026-10-25):** `ayarlar.LISANS_KATI = False` → kamu malı/CC aranmaz; ~100 yıllık arşiv görüntüsü serbest kabul
  edilir (lisansı bilinmeyen öğe `kaynaklar.md`'ye "Lisans belirtilmemiş" diye yazılır). `True` yapılırsa eski
  kural (yalnız kamu malı/CC, ND ret) geri gelir.
- **Logo / filigran (KURAL):** görüntüde kanal logosu, ajans damgası, filigran, köşe yazısı olan aday **seçilmez**.
  Filtre damgalı ticari arşivleri adından eler (CriticalPast, Periscope Film, Getty, Alamy, Shutterstock, Pond5,
  Movietone, AP, Reuters …); karelerde damga görürsen o adayı seçme.
  **Arşiv künye şeridi** (Bundesarchiv'in alt/yan beyaz "Bundesarchiv, Bild …" bandı, Narodowe Archiwum Cyfrowe'nin
  siyah alt bandı) kütüphaneye indirirken otomatik kesilir (`kutuphane.kenar_seridi_kirp`; üst kenara dokunmaz);
  bu yüzden şeritli aday seçilebilir. Görüntünün içine basılmış damga/telif yazısı ise kesilmez → seçme.
- **Commons sorgusu:** başlıklar kısa ("Bundesarchiv Bild 102-12023, Berlin, Bankenkrach, Andrang bei der Sparkasse");
  "Bundesarchiv" + 1–2 Almanca konu kelimesi en iyi sonucu verir (yıl ve uzun tamlama sonuç düşürür). Commons tüm
  kelimeleri VE ile arar; az sonuçta `commons.sorgu_varyantlari` kademeli genişletir. Weimar dönemi için serbest
  arşiv filmi çok azdır (NARA/IA adayları çoğunlukla 1945); klip yuvası boş kalırsa fotoğrafa çevir.
- **Yasak:** YouTube içeriği ve kopyaları, referans videolar, British Pathé, Alman Wochenschau / el konulmuş Alman
  haber filmleri (NARA RG 242), renklendirilmiş/AI ile "restore" edilmiş sürümler. Filtre: `hat/kaynaklar/filtre.py`.
  Filtre başlık/açıklamaya bakar; aday karelerinde bu tür görüntü görürsen o adayı seçme.
- **Ticari haber filmi derlemeleri (KURAL, kullanıcı kararı 2026-10-26):** NARA'da kamu malı görünen ama içeriği Fox
  Movietone News ya da Fox Tönende Wochenschau reeli olan derlemeler (ör. CIA derlemeleri RG 263: arc 644640, 646996,
  2049945) kullanılmaz; telif ticari sahibindedir. Haber filminde güvenli kaynak Universal Newsreel'dir (kamu malı).
  Film kataloğunda bu filmler `haric_aralik` ile tamamen kapalı.
- Orijinal renkli arşiv görüntüsü serbesttir (stile uysun diye tek renge çevrilir); renklendirilmiş olan değil.
- **Olay–görüntü eşleşmesi (KURAL):** anlatım belirli bir olayı, yeri ya da tarihi adıyla anıyorsa (ör. „Ansturm der
  Sparer“ 13 Temmuz 1931, „Konferenz in Lausanne“), görüntü ya o olaya ait olmalı ya da başka bir olay olarak
  tanınmayacak kadar genel olmalı (sokak, kalabalık, bina). Başka bir olayın tanınabilir görüntüsü (1918 kalabalığı
  1931 banka hücumu diye, Cenevre salonu Lozan diye) konmaz; olayın fotoğrafı yoksa harita/kart/belge kullanılır.
  Adı anılmayan genel anlatımda dönem kayması (ör. 1918–23 sokak kalabalığı 1930'lar için) kabul.
- **Kurmaca film (KURAL):** kurmaca/oyunlu filmler (ör. Menschen am Sonntag, Kuhle Wampe) belgesel görüntüsü olarak
  kullanılmaz — sahnelenmiş görüntü olayın kendisi gibi sunulamaz. Belgesel, haber filmi, şehir senfonisi kabul.
- **Ticari restorasyon (KURAL):** Criterion, Kino Lorber, Eureka, BFI, Flicker Alley, Masters of Cinema vb. ticari
  restorasyon/yayın kopyaları kullanılmaz (restorasyonun kendi hakları + logo). Filtre adlarından eler; karelerde ya da
  açıklamada görürsen o kopyayı seçme.
- **Film kataloğu ve telif kontrolü (KURAL):** uzun dönem filmleri `hat/film_katalog.py` ile plan plan taranır,
  etiketlenir (`kutuphane/film_katalog/<film>.json`); görsel aşaması klip yuvalarını önce burada arar (`film:<id>@<sn>`
  sorgusu tek planı seçer). Kataloğa eklenen HER film için `FILMLER` kaydına yapımcı, yönetmen/senarist/besteci ve
  ölüm yılları, tahmini Almanya telif bitişi (UrhG §65(2): yönetmen, senarist, diyalog yazarı, film için yazılmış
  müziğin bestecisinden en son ölenin ölümü + 70 yıl, yıl sonu) yazılır; alanlar eksikse tarama başlamaz. Nazi
  propaganda filmlerinden (Triumph des Willens, Wochenschau vb.) alınmış planlar (`propaganda: evet`) ve şüpheliler
  dışarıda kalır; şüphelileri kullanıcıya göster.
  **Açık aralık yöntemi (2026-10-31):** derleme filmlerde (Why We Fight: `divide1943`, `battlebritain1943`,
  `nazisstrike1943`, `prelude1942`) Alman haber filmi planları çoğunluktadır; bu yüzden JSON'da yalnız kare kare
  doğrulanmış Müttefik/tarafsız kaynaklı aralıklar `acik_aralik` olarak açık bırakılır, gerisi `haric_aralik` ile
  kapalıdır (`haric_notu` nedenini yazar). Yeni aralık açmadan önce o aralığın kaynağını kareden doğrula.
  **Universal Newsreel (kamu malı, NARA bağışı)** İspanya/1940 videosu için kataloğa eklendi: `un360909` (İspanya
  hava saldırısı 1936), `un380919`, `un390904` (Avrupa savaşta 1939), `un400610`, `un410327`, `un410623` (Barbarossa —
  görüntü Alman kaynaklı olabilir, KULLANILMADI), `un420713` (Akdeniz konvoyu 1942), `un421019` (Rusya konvoyu 1942),
  `un450517` (U-boat teslimi 1945), `un570408` (Madrid geçit töreni 1957). Klip yuvası `film:<id>@<baş>-<son>` ile
  aralığı alır; aralık plan süresinden kısa kalırsa son kare donar (klip_hazirla) — aralığı plan süresi + 1 sn yap.
- **Nazi sembolleri (KURAL):** yasak olan **görseldeki semboldür**, kelime değil. Kapak (küçük resim) ve başlık
  kartı (`baslik` sahnesi) **arka plan görseline** gamalı haç, SS runları, Nazi kartalı, Hakenkreuzfahne,
  Totenkopf vb. içeren görsel **girmez**. Kapak ve başlık kartı **metninde** Hitler, Wehrmacht, SS gibi kelimeler
  serbesttir. Kod, başlık kartı sorgusunda ve adayların başlık/açıklamasında sembolü tarif eden ifadeleri tam kelime
  olarak arar ve eler (`filtre.sembol_var`; "SS" tek başına aranmaz, "Russland"ın içi eşleşmez). Açıklamada geçmeyen
  sembolü kod göremez: başlık kartı adaylarının karelerine bak, sembol görünen kareyi seçme (parti mitingi, bayraklı
  cephe gibi görüntüler çoğunlukla sembol içerir). **Video içindeki arşiv fotoğraf ve filmlerinde** (`arsiv`,
  `kartlar`, `kisi`, `rakam` dahil) semboller tarihsel bağlamda **serbesttir**, zoom dahil (kullanıcı kararı
  2026-10-26; önceki "ön plana çıkarma, zoom sembole gitmesin" kuralı kaldırıldı). Yasak yalnızca kapak ve başlık
  kartı arka planı içindir. Nazi propaganda filmlerinden alınmış planlar ayrı kuraldır ve geçerlidir (film kataloğu).
- NARA: `NARA_API_KEY` ortam değişkeni varsa Katalog API v2, yoksa NARA'nın Internet Archive aynası (FedFlix).
- **MPEG-PS kaynak (NARA `.mpeg`, 2026-10-31):** uzaktan `ffmpeg -ss` dosyayı baştan okur (2,6 GB'lık filmde kare
  başına ~3 dk). `kutuphane._mpeg_parca` aralığı HTTP bayt aralığıyla (ortalama bayt/sn ± 12 sn pay) indirir, parçanın
  gerçek zamanını PS paketlerindeki PTS'ten alır (`ffprobe start_time` − dosyanın kendi başlangıç PTS'i; NARA'da ~1 sn)
  ve ffmpeg parçanın içinde göreli `-ss` yapar. Katalog zaman ekseni (512 kb MP4 türevi) ile MPEG ekseni ölçümde
  yarım saniye içinde aynı çıktı (Battle of Britain 1671 sn). Dosya süresi IA metadata'sındaki `length`'ten alınır
  (`_ia_dosya_suresi`), katalog `sure`sinden değil: yarım kalmış taramada katalog süresi kısa olur (Battle of Britain
  1970 sn yazılıydı, dosya 3194 sn → klipler 60–90 sn kaymıştı, 2026-10-31). İndirilen her katalog klibi
  `kutuphane._klip_dogrula` ile katalog kopyasının aynı anındaki kareyle karşılaştırılır (64×48 gri, normalize
  korelasyon; `index.json → dogrulama`, < 0,5 ise uyarı): kaymış klip anında görünür. Katalog plan sınırları açık
  gökyüzü gibi düz kesmelerde şaşabilir: aralığı seçmeden önce kare şeridine bak (scratchpad `serit.py` mantığı: URL'den
  `-ss` ile tek kareler).
- Her kullanılan öğe `kaynaklar.md`'ye link, lisans, yazar ve videodaki saniyelerle yazılır; klipler için kaynak
  dosyadaki aralık da. Bu dosyayı elle düzenleme; yeniden render üretir.

## Referansa yaklaşma (2026-10-26 ölçümü: `referans_notlari/karsilastirma_*.md`)

- **Kesme ve yazılar:** arşiv kesmesi ipucu kelimesinden `KESME_ONCE` (0,15 sn) önce. Tarih etiketi, alt bant, rakam
  (sayarak gelir, söylendiği anda hedefe varır; "a → b" ise b kendi anında), grafik çubukları/değerleri ve kart etiketi
  daktilosu, metinleri anlatımda **söylendiği anda** çıkar (`zaman.metin_zamani`); söylenmiyorsa eski sabit zamanlama.
  Grafikte söylenen ama çubuk olmayan değer `cubuklar: [["ETİKET", sayı, "2,6 %"]]` üçüncü alanıyla gösterilir.
  Ekrana gömülü altyazı yok (.srt ayrı). **Kullanıcı kararı 2026-11-04:** gömülü altyazı ve seslendirme hızını
  artırma (referans Qb3h9aacNC0: 179 kelime/dk, gömülü altyazı) **önerilmez/yapılmaz**.
- **Çözülme (2026-11-04, referans Qb3h9aacNC0: 158 çözülme + 133 kesme):** arşiv sahnesinde cümle sonuna (metinde
  noktalama) ya da ≥ `COZULME_DURAKLAMA` (0,5 sn) duraklamaya düşen plan geçişi `COZULME` (0,6 sn) çapraz çözülmedir,
  kesme anının ortasında; iki planın tam karesi (künye, yazılar, kartın yavaş itmesi dahil) harmanlanır. Cümle içi
  geçiş, `sayim` montajı ve 2 sn'den kısa plan kesme kalır; çözülmeyle gelen kart düşmez. Medyada `"gecis":
  "kesme" | "cozulme"` kararı zorlar; `ayarlar.COZULME_ACIK = False` hepsini kapatır (Video 5'te geçişlerin %27'si).
- **Zoom:** yalnız tam kadraj fotoğrafta, plan süresinden bağımsız sabit `ZOOM_HIZ` (%0,6/sn; 2026-10-30'a kadar
  %1,2), en çok `ZOOM_AZAMI`. Kart, pano, kişi, rakam ve grafik sahneleri **durağan** (kamera ve zemin kıpırdamaz).
- **Görünüm paketi (2026-10-30, referans n9jBeN9SaOA ölçümü: `referans_notlari/n9jBeN9SaOA.md`):**
  - Ton: siyah-beyaz görsel sıcak tona (`TON_LUT`), gerçek renkli görsel (tablo, harita, renkli fotoğraf) soluk/sıcak
    renge (`soluk_renk`; Lab a/b dağılımıyla ayrılır, sepya baskı renksiz sayılır). `RENKLI_KLIPLER_SIYAH_BEYAZ=True`
    eski tek renk davranışı.
  - Kadraj: en/boy ≥ `TAM_KADRAJ_ORAN` (1,3) fotoğraf tam kadraj (yüze göre kırpma); daha dar/dikey fotoğraf koyu
    kâğıtta durağan kart (kırpılmaz). 4:3 film koyu zeminde "projektör kapısı" içinde, geniş film tam kadraj.
    Bulanık yan bant kaldırıldı.
  - Kimlik: anlatı yazıları tek serif aile, grafik/harita etiketleri Barlow Condensed; vurgu rengi bize özgü.
    `ayarlar.KIMLIK` = **"B" Baskerville + eski altın (kullanıcı seçimi 2026-10-30)**; "A" Garamond + mühür kırmızısı
    yedekte (`KIMLIKLER`). Fontlar OFL (`hat/fontlar/OFL_*.txt`). Referansın kendisi birebir kopyalanmaz (kullanıcı
    kararı). Altın vurgu rengi değiştirilmez: etiket kutusu altındaki zeminle WCAG kontrastı < 1,8 ise (orta tonlu
    sepya) kutuya ince koyu kontur + yumuşak gölge eklenir (`sahneler.kontur_gerekli_mi`, plan başına bir kez);
    açık kâğıtta küçük yazı (kişi unvanı) koyu altın (`KOYU_VURGU`).
  - Yazılar: vurgu etiketi (`altbant`) küçük serif büyük harf, soldan sağa açılır; kart planında kartın sağında. Tarih
    sağ üstte koyu kutu. Künye plakası sol üstte (kartta kartın sol altında), plandan `KUNYE_GECIKME` (1,4 sn) sonra
    gelir ve plan sonuna kadar kalır; `KUNYE_EN_KISA` (3 sn) altındaki fotoğraf planında, `KUNYE_EN_KISA_KLIP` (4 sn)
    altındaki film planında yok (referans ölçümü 2026-10-30: plaka 0–1,4 sn sonra gelir, plan boyunca kalır, film ve
    atmosfer planlarının çoğunda yoktur). Yazılı kare hedefi %70–80 (`YAZILI_KARE_HEDEF`; referans %74):
    `uretim.yazi_orani` render özetinde yazar, hedef dışındaysa uyarır.
- **Değişim kuralı (KURAL, 2026-10-30):** ekranda en geç `DEGISIM_AZAMI` (5) sn'de bir değişim (kesme, yazı, künye,
  kart); hareketli film ve harita kendi hareketiyle sayılır. `uretim.degisim_denetimi` render sonunda uyarır.
  Otomatik karşılık: **kesme değil, hareket.** Tam kadraj fotoğraf plan boyunca çok yavaş yaklaşır (zaten değişim
  sayılır); uzun kart planında ve kişi, kart panosu, rakam, grafik sahnesinde olaylar arası 5 sn'yi aşan boşlukta,
  olaydan 3 sn sonra kesintisiz çok yavaş kamera yaklaşması başlar (`sahneler.itme_araliklari`, en çok %10).
  **Aynı görselde genişten yakına sert kesme yapılmaz** (2026-10-30 denemesi sıçrama gibi göründü, kullanıcı
  "anlık geçiş" diye reddetti). Kalan uyarıyı senaryoda (yeni görsel / ipucu) çöz.
- **Görsel–anlatım uyumu (KURAL, kullanıcı şikâyeti 2026-10-30):** önizlemeyi kullanıcıya vermeden önce her planı
  söylenen kelimelerle yan yana denetle (plan tablosu + plan kareleri): kişi portresi yalnız o kişi anlatılırken
  (ülke/ordu anlatılırken kişi portresi değil — "Britain" derken Churchill olmaz); künye anlatımla çelişmez
  (1940 anlatılırken "1962" künyesi olmaz); anlamsız/dekoratif görüntü (taş, doku, başka ülkenin çocukları) yok.
  Sayım montajı (0,6–1 sn planlar) yalnız gerçekten gerekiyorsa; varsayılan en kısa plan ~2 sn.
- **EXIF yönü (KURAL):** indirilen her fotoğrafa `ImageOps.exif_transpose` uygulanır (`kutuphane.foto_indir`,
  `uretim.onizleme_fotosu`); telefon fotoğrafları önce yan/ters kaydediliyordu (2026-10-30'da 5 dosya düzeltildi).
- **Tekrar kuralı (KURAL, 2026-10-30):** aynı görsel anlatım aynı kişiye/olaya döndüğünde tekrar kullanılabilir; görsel
  bulunamadığı için arka arkaya aynı kare gelmez, mümkünse aynı kişinin başka fotoğrafı ya da başka kadrajı.
  `uretim.tekrar_denetimi` arka arkaya ve `TEKRAR_ARALIK` (30) sn içindeki tekrarı uyarır.
- **Ritim:** uzun bekleyiş için medyaya `"atla": true` (görüntü gösterilmez, önceki plan sürer). Kısa planlar yalnız
  **sayım cümlelerinde**: her sayılan öğeye bir fotoğraf, ipucu o öğenin kelimesi; aynı kelime tekrar ediyorsa
  `"ipucu": "Fehlende#2"` (n'inci geçiş). Film montajı (`"montaj": true`) filmin kendi kısa planlarını kesintisiz verir.
- **Plan ritmi kuralı (KURAL, kullanıcı kararı 2026-10-27):** montaj dışında en kısa plan **film 1,2 sn, fotoğraf
  1,5 sn**; sahnenin son planı da sahne bitmeden bu kadar kalır (ipucuyu cümlenin son kelimesine koyma). 2 sn'den kısa
  en çok **2 plan art arda**. 1 sn altı yalnız sahnesi `"sayim": true` olan liste/sayım montajında (en az 0,6 sn; patlama
  en çok 6 plan, ardından ≥3 sn plan). İpucu sırası medya sırasıyla aynı olmalı (ters sıra senaryo aşamasını durdurur;
  ipucu önek eşleşir: "Not" → "noticed"i de yakalar, gerekirse `#n`). İlk 60 sn hedefi 14–16 kesme. Senaryo aşaması
  ihlalleri `senaryo_ozet.md` → "Plan ritmi denetimi"ne yazar; ipucu düzeltirken `vid.py ritim <slug>`. Render'da
  güvenlik ağı (`zaman.planlar`) kalan ihlaldeki kesmeyi düşürür (önceki plan sürer) ve uyarı verir — asıl düzeltme
  ipucularla elle yapılır. Değerler `ayarlar.py` (`PLAN_EN_KISA_*`, `KISA_ART_ARDA_AZAMI`, `SAYIM_*`, `ILK_DAKIKA_KESME`).
- **Arşiv film kaynağı (KURAL, kullanıcı kararı 2026-10-30):** hareketli film yalnız telifsiz kaynaklardan:
  Prelinger Arşivi (Internet Archive), NARA, Wikimedia Commons.
- **Hareketli film:** klip yuvası `"sorgu": "film:<film>@<baş>-<son>"` ile film kataloğunun tam aralığını alır (başka
  kaynak aranmaz). **Yuva sonradan filme çevrilirse (KURAL, 2026-11-11):** eski seçim artık taşınmaz (`gorsel.py`; V10'da 51 film
  yuvasının 47'sinde eski fotoğraf seçili kalmıştı, künye ajanı fark etti). Yine de `devam`dan sonra her film yuvasında
  seçili adayın `katalog` alanı olduğunu doğrula (`denetim/film_yuvalari.json` listesiyle) ve aralık uzunluğunu plan
  süresiyle karşılaştır (aralık < plan + 0,3 sn ise son kare donar → aralığı uzat ya da başka aralık seç). Hedef arşiv planlarının %10–15'i (NARA anahtarı gelince %25'e çıkılabilir). Aralıkları kare kare
  kontrol et: katalog plan sınırları çözülmelerde şaşabilir (örn. "kalabalık" planının başında Nazi kartalı çıktı).
- **Fontlar (2026-10-30):** anlatı yazıları (etiket, tarih, künye, rakam, kişi adı, başlık kartı, grafik/harita
  başlığı) `ayarlar.KIMLIK`'in serif ailesi; grafik/harita etiketleri ve değerleri Barlow Condensed. (Önce Outfit +
  Barlow + Caveat; kullanıcı 2026-10-30'da editi yetersiz buldu.)
- **Görsel kalitesi:** fotoğraf önce orijinalinden iner (`commons-orijinal` sınır grubu), künye şeridi kesilir, kısa
  kenarı 1080'den küçükse Real-ESRGAN x4plus (GPU) ile büyütülür; orijinalde 90 px'ten dar yüzler mumsu olmasın diye
  yüz çevresinde ESRGAN %35 harmanlanır (`ESRGAN_YUZ_*`). Kayıtta `kaynak_boyut`, `orijinal`, `buyutme`,
  `sure_indir`, `sure_buyut` alanları. `orijinal`: gerçek ayrıntı (orijinal ya da ondan küçük standart boyut);
  sunucunun büyüttüğü küçük resim sahte sayılır ve yeniden işlenir.
- **Arka plan ön indirmesi (`hat/on_indir.py`):** görsel aşaması bitince (ve her `sec`'te) seçili fotoğrafların
  orijinali sabırla (Wikimedia cezası beklenerek) iner ve büyütülür; proje başına tek işçi (`on_indir.kilit`),
  ilerleme/süreler `on_indir.json`. Son render işçiyi bekler; önizleme beklemez: hazır olmayan fotoğraf için Commons 960 px küçük resmi (`uretim.onizleme_fotosu`, `hazir/onizleme_foto/`, ESRGAN yok, kütüphaneye yazılmaz) kullanır (kullanıcı kararı 2026-10-26). Ölçüm (2026-10-26, 114 fotoğraf):
  indirme 55 dk (%71, ort. 29 sn, 600 sn'lik cezalar), Real-ESRGAN 19 dk (ort. 21 sn) → darboğaz indirme.
  Kütüphane indeksine yazım süreçler arası kilitle (`index.kilit`).

## Dışa aktarma

Final onaylanınca (`onayla` → durum bitti) bitmiş video projenin dilinin klasörü (`ayarlar.DISA_AKTAR_KLASORU_DIL`:
varsayılan `Videos\VideoHatti\EN` ve `…\DE`; kurulumda kullanıcının seçtiği klasör `ayarlar_kullanici.json`'a yazılır) altında sıradaki `V<n>` klasörüne `video<n>.mp4` olarak kopyalanır ve
yanına `m<n>.txt` (yalnız anlatım metni, düz UTF-8) ve `video<n>.srt` (`altyazi.srt`'nin kopyası; kullanıcı kararı
2026-10-29) yazılır; önceden dışa aktarılmış projede `vid.py disa_aktar <slug>` eksik `.srt`'yi ekler; n = en büyük V numarası + 1, başka bir videonun
klasörünün üzerine yazılmaz. Klasör yolu `proje.json → disa_aktarim`'a kaydedilir. Elle: panel → final → "Dışa aktar"
ya da `vid.py disa_aktar <slug> [--yeniden]`; `--yeniden` projenin **kendi** V<n> klasöründeki video ve metni güncel
final ile değiştirir. Kopya `final.mp4` ile **bayt bayt doğrulanmadan** yerine konmaz. Render yine `C:\dev\video-hatti`
içinde yapılır.

## Disk temizliği (KURAL, kullanıcı kararı 2026-10-27; `hat/temizlik.py`)

- **Dışa aktarımdan sonra** (otomatik, ya da `vid.py temizle <slug>`): dışa aktarılan kopya duruyor ve `final.mp4` ile
  bayt bayt aynıysa projenin `final.mp4`, `onizleme.mp4`, `arsiv/*.mp4` (eski finaller), `hazir/` ara dosyaları
  (`sessiz.mp4`, `mix.f32`, hazırlanmış klipler, harita kırpımları, `onizleme_foto/`) silinir. Doğrulanamazsa hiçbir şey
  silinmez. **Kalır:** `senaryo.json`, `secim.json`, `adaylar.json`, `ses/` (ai33 kredisi), `kaynaklar.md`,
  `altyazi.srt`, `final_teknik.md`, ses önbelleği (`hazir/ses.m4a`) ve plan önbelleği; video gerekirse yeniden render edilir.
  Dışa aktarılmamış projede eski son render silinmez: yeniden üretmeden önce `projeler/<slug>/arsiv/` altına taşı.
- **Görsel onayından sonra** aday kareleri ve aday sayfaları (`projeler/<slug>/adaylar/`) silinir; `secim_ozet.jpg`
  kalır. Görsel aşamasına dönülürse eksik kareler `devam` ile yeniden çekilir. Film kataloğu kareleri
  (`kutuphane/film_katalog/`) paylaşımlıdır, silinmez.
- **Plan önbelleği** tüm projelerde en çok `PLAN_ONBELLEK_GB` (20 GB); her render sonunda en uzun süredir kullanılmayan
  parçalar önce silinir (33 dk'lık bir final ~2,5 GB).
- Kütüphane fotoğrafları zaten JPEG (kalite 93); ESRGAN'ın PNG'si yalnız geçici klasörde kalır.
- **Test ve ölçüm dosyaları** (`_test/`, eski kod anlık kopyaları gibi) iş bitince silinir: Claude kalıcı silme
  yapmaz, silinecekleri boyutlarıyla listeleyip kullanıcıya verir (ya da hattın kendi temizlik kodu çalışır).

## Kütüphane

`kutuphane/index.json` + `gorseller/`, `klipler/`. Klipler tam film değil, kullanılan aralık (+ pay) olarak
saklanır. Görsel aşaması önce kütüphanede arar; kullanılan öğeler `projeler` alanına işlenir. Elle silme.

## Seslendirme ve render

- Sağlayıcı `hat/ayarlar.py` / panel (Ayarlar → Seslendirme): `edge` (ücretsiz, sık boş yanıt verir — yavaş),
  `elevenlabs` (doğrudan api.elevenlabs.io; kelime zamanları harf hizalamasından), `ai33` (ai33.pro / OpenSpeaker;
  Video 1–3 bununla seslendirildi) ya da **`genaipro`** (kullanıcı kararı 2026-11-01'den beri kullanılan; genaipro.io
  Labs aracılığıyla ElevenLabs sesi). Sağlayıcı/ses değişince sesler yeniden üretilir (ses izi sağlayıcıyı içerir).
- **GenAIPro (`seslendirme.genaipro_*`):** taban `https://genaipro.io/api`, başlık `Authorization: Bearer <anahtar>`,
  JSON. Kredi `GET /v1/labs/credits` (süresi dolmamış satırların `amount` toplamı; kredi harcamaz, panelde "Krediyi
  kontrol et"); görev `POST /v1/labs/task` {`input`, `voice_id` (öneksiz), `model_id`, `stability` 0,5, `similarity` 0,75,
  `style` 0, `speed` 1, `use_speaker_boost` true} → `task_id`; `GET /v1/labs/task/<id>` → `status` "completed" iken
  `result` mp3 adresi, "failed"/"error" → dur. Model **`eleven_v4`** (`GENAIPRO_MODEL`), ayarlar `GENAIPRO_AYAR`
  (kullanıcının tüm kanallarında aynı). **Karakter başına 1 kredi.** Tam metin yolu ai33 ile aynıdır (gruplar + Whisper
  hizalama), grup sınırı `GENAIPRO_AZAMI_KARAKTER` 20.000 (18.580 tek görevde denenmiş). Senaryo aşaması yeniden
  üretilecek grupların karakter toplamını kalan krediyle karşılaştırır, yetmezse durur. Kelime zamanı vermez.
  **Atlanan cümle denetimi (kullanıcı notu):** GenAIPro uzun metinde ara sıra bir cümle atlıyor. `hizalama.atlanan_bolgeler`
  Whisper'ın hiç duymadığı ≥4 kelimelik diziyi, iki çapa arasındaki boşluk o kelimelerin hecelerine yetmiyorsa (sesin kendi
  hece hızının %55'inden az) atlanmış sayar (6+ kelimelik cümle yakalanır; Video 3'ün 34 dk'lık sesinde yanlış alarm yok).
  **KURAL (kullanıcı kararı 2026-11-01): grubun tamamı yeniden üretilmez; yalnız atlanan kelimelerin düştüğü sahne(ler)
  ayrı seslendirilir** (`senaryo._sahne_yamasi`; ~20.000 yerine birkaç yüz kredi). Grup sesi kanıt için
  `ses/tam_NN_atlanmis_<tarih>.mp3` olarak yedeklenir, yama sesi `ses/tam_NN_yama_<sahne>.mp3`; `tam_NN.json → yama`
  kaydı sonraki çalıştırmalarda korunur (sahne grup sesinden yeniden kesilmez; `dogal: false` → standart sahne boşluğu).
  Yama sesinde de eksik görünürse uyarır ("sesi dinleyin"). Bu uyarıları ve harcanan krediyi kullanıcıya bildir.
  (2026-11-01 Video 4'te bu kuraldan önce grubun tamamı bir kez yeniden üretildi: ~20.000 kredi.)
  **2026-11-03 (Video 5):** grup sesi ve hizalaması yama isteğinden ÖNCE `tam_NN.json`'a yazılır (`yama_bekliyor`);
  yama isteği düşerse (GenAIPro "sunucu meşgul") yeniden çalıştırmada grup sesi baştan üretilmez, yalnız yama denenir.
  1,5 sn'den uzun Whisper "kelimesi" çapa sayılmaz (çöken bölgenin sınır kelimesi tüm boşluğa yayılıp sahte "atlanan
  cümle" alarmı vermişti; `HIZALAMA_SURUM` 3). Sahne sesi son kelimeden sonra 2,5 sn'den uzun sürerse sahne kendi sesinde
  hizalanır ve sınır son kelimeden sonraki sessizliğe otomatik çekilir; sonraki sahne de kendi sesinde hizalanır
  (Video 4 s097/s098, Video 5 s113/s114 aynı hata). Belgedeki "rakamları yazıyla yaz" notu Metin ver projesinde
  uygulanmaz (kullanıcının kelimeleri değişmez); ElevenLabs rakamları okuyor.
- ai33: `POST https://api.ai33.pro/v3/text-to-speech` (form: `text`, `voice_id`, `speed`, `model_id`,
  `with_transcript=false`), başlık `xi-api-key`; ses kimliği önekli (`elevenlabs_<id>`). Model: `AI33_MODEL`
  = **`eleven_v4`** (kullanıcı kararı 2026-10-29; öncesi `eleven_multilingual_v2` — Video 1–2 v2 ile seslendirildi).
  ai33'ün model listesi: `GET /v1/models` (kredi harcamaz; v4/v4_turbo en/de/tr destekler, istek sınırı 10.000
  karakter, kredi çarpanı tüm modellerde 1). Model değişince sesler yeniden üretilir (ses izi modeli içerir). Görev eşzamansız:
  `/v1/task/{id}` sorgulanır, `metadata.audio_url` indirilir; 429 → Retry-After, 503 `server_busy` → üstel bekleme.
  ai33 anahtarı ElevenLabs alanına girilirse api.elevenlabs.io 401 verir — iki anahtar ayrı girdilerdedir.
  Önceki/sonraki metin bağlamını (`previous_text`/`next_text`) desteklemez; v1 TTS kapalıdır.
- **Tam metin seslendirmesi (ai33, `AI33_TEK_ISTEK`):** senaryonun tamamı TEK istekte seslendirilir (sınır
  1.000.000 karakter; aşılırsa sahne/paragraf sınırından en büyük parçalara bölünür). `ses/tam_NN.mp3` + `.json`.
  Kelime zamanları çok dilli faster-whisper **small** ile sesten çıkarılıp senaryo kelimelerine eşlenir
  (`hat/hizalama.py`; Edge'e karşı ort. hata 0,06 sn; medium hem daha kötü hem 5 kat yavaş; eşleşme < %60 ya da
  hata → hece yöntemi yedek). Ses iki sahne arasındaki doğal sessizliğin ortasından kesilir; sahne dosyaları uç uca
  özgün sesi verir ve zaman çizelgesi sabit boşluk eklemez (`dogal: true`). Hız: ~5 dk ses → ai33 ~35 sn + hizalama
  ~3,5 dk (CPU). Aynı metin + ses için `tam_NN.json` önbelleği kullanılır (yeniden istek gitmez).
- **Altyazı (KURAL):** metin her zaman `senaryo.json`'dan gelir; Whisper (ya da sağlayıcı) yalnızca zaman verir.
  Belirteçler zamanlara kelime kelime eşlenir (`hizalama.belirtec_zamanlari`). Whisper uzun seste bir bölgenin
  zamanını çökertebilir (art arda kelimeler aynı anda): bu kelimeler çapa sayılmaz ve o sahne kendi sesinde yeniden
  hizalanır (`whisper-sahne`; o da tutmazsa hece). `senaryo` çıktısındaki bu notları kullanıcıya bildir.
  Satırlar ~38 (en fazla 48) karakter; tek kelimelik "yetim" satır bırakılmaz.
  Seslendirme için fonetik yazılmış adlar (ör. "Keh-deev") senaryo.json → `"yazim": {"Keh-deev": "Khedive", …}` ile
  altyazıda ve dışa aktarılan `m<n>.txt`'de doğru yazılır (anahtar ve değer aynı sayıda kelime; ses ve hizalama fonetik
  metinle yapılır, `hizalama.yazim_uygula`). Metin ver projesinde kullanıcının kelimeleri değişmez; bu yalnız gösterimdir.
- **Müzik açık (kullanıcı kararı 2026-11-04; 2026-10-30'dan beri kapalıydı):** `MUZIK_ACIK = True`, ses efektleri
  (geçiş gümbürtüsü, kart sesi) ayrı ve kapalı: `SES_EFEKT_ACIK = False`. Çalma listesi `ayarlar.MUZIK_DOSYASI`
  (liste; parçalar 3 sn çapraz geçişle art arda, liste bitince baştan; her parça uçlarındaki solma kırpılıp
  `dynaudnorm` ile yavaşça dengelenir, parçalar aynı ortalama düzeye çekilir): Kevin MacLeod (incompetech.com),
  **CC BY 3.0** — Lightless Dawn, Long Note Four, Cryptic Sorrow, Long Note Two; Wikimedia Commons'tan indirildi,
  `kutuphane/muzik/` + künye `muzik.json`. CC BY atfı kapanış kartına ve `kaynaklar.md`'ye otomatik yazılır;
  **video açıklamasına da yazılmalı** ("Music: Kevin MacLeod (incompetech.com), CC BY 3.0"). Ölçüm (Video 5 anlatımı):
  duraklamada müzik konuşma medyanının −21 dB altı (referans Qb3h9aacNC0 −18 dB; müziksiz −31 dB).
- **Müzik (2026-10-30):** `proje.json → muzik` (dosya yolu) ya da `ayarlar.MUZIK_DOSYASI`; yoksa sentez yatak (orta
  register; eski 73 Hz drone kaldırıldı). Her ikisine high-pass `MUZIK_HIGHPASS` (100 Hz), konuşma altında ducking
  (`MUZIK_DUCK` 9 dB, atak 0,08 / bırakma 0,6 sn), konuşmasız düzey anlatımın −18 dB altı; bölüm geçişinde (`flas`)
  müzik 1 sn önceden söner, geçişten ~1,2 sn sonra geri gelir; `"muzik_sus": true` sahnede tamamen sessiz. Müzik
  adayını kullanıcı seçer (YouTube Audio Library; Studio oturumu gerekir — Claude oturum açmaz) ya da Commons'taki
  CC BY / kamu malı parçalardan onayla indirilir. Proje kendi listesini `proje.json → muzik` (yol ya da liste) ile seçer.
- **Kredi:** GenAIPro karakter başına 1 kredi (2026-11-01: 100.208 kredi; ~30 bin karakterlik bir video ≈ 30 bin kredi),
  ai33 ≈ karakter × 1,12. Deneme/test isteği göndermeden önce kullanıcıya sor ve maliyeti söyle; yalnızca istenen gerçek
  üretimi sormadan yap.
- Çözünürlük: **önizleme 960×540 / 12 fps**, **son render 1920×1080 / 25 fps**; ikisi de kendi boyutunda doğrudan
  çizilir. Tasarım 1280×720 birimindedir; `motor/sahneler.py` her ölçüyü `u()` ile oransal ölçekler (yeni öğe
  eklerken sabit piksel yazma, `u()`/`ui()` kullan). `vid.py` aşamaya göre `HAT_COZUNURLUK` ortam değişkenini ayarlar;
  render modüllerini doğrudan import eden betikler, `motor.*` import edilmeden önce
  `ayarlar.cozunurluk_ayarla((w, h))` çağırmalı (ana süreç ile işçiler aynı boyutu görmeli; `render()` uyuşmazlıkta durur).
- Son kodlama (`ayarlar.py`): H.264 High, NVENC p5/hq, VBR **CQ 23**, **maxrate 16M / bufsize 32M** (NVENC yoksa x264
  medium, tune grain, **CRF 21**, aynı tavan); ses **AAC-LC 192 kbps, 48 kHz, stereo**, ses yüksekliği **−14 LUFS, gerçek tepe −1 dBTP** (iki geçişli
  loudnorm, `SES_LUFS`/`SES_TRUE_PEAK`; 2026-10-24'e kadar −16 LUFS idi). Teknik rapor ölçülen değeri de yazar.
  AAC kodlaması gerçek tepeyi sinyale göre 0,4–1 dB yükseltir: loudnorm tepe hedefi `SES_KODLAMA_PAYI` kadar düşük
  tutulur ve `ses.ses_hazirla` kodlamadan sonra tepeyi ölçer, −1 dBTP'yi aşarsa payı artırıp sesi yeniden kodlar.
  2. adım öğeleri (yazı katmanları, harita bölge boyama, kapanış etiket dizisi, Why We Fight film kataloğu) kullanıcı
  kararıyla (2026-10-31, "V3 kusursuz olsun") Video 3'e de uygulandı; belge sahnesi ve çizgi grafik henüz yok.
  Ses (miks + loudnorm + AAC, `hazir/ses.m4a`) görüntüden bağımsızdır: kare çizimiyle paralel hazırlanır, sonda yalnız
  kopyalanarak eklenir; girdileri aynıysa (`hazir/ses_iz.json`) yeniden üretilmez.
  Önizleme: x264 veryfast CRF 28. Film greni yüzünden 1080p bit hızı ~10–14 Mbps olur.
- **Render (plan önbellekli, 2026-10-27):** video plan birimlerine bölünür (arşiv sahnesinde her plan, diğerlerinde
  sahne); her birim içeriğinin parmak iziyle (`render.birim_izi`: kod + ayarlar + sahne alanları, süre, planlar, kelime
  zamanları, medya dosyaları; geçişte önceki sahne; açılış/kapanışta kararma) `hazir/parca_onbellek/` altında ayrı
  parçadır. İzi değişmeyen birim yeniden çizilmez; parçalar sonda kopyalanarak birleşir. Son render'da işçiler doğrudan
  NVENC'le son kalitede kodlar (işçi sayısı `NVENC_OTURUM` = 7: GeForce sürücüsü en çok 8 eşzamanlı oturum açar; açılamazsa
  birim ara x264'e düşer ve tüm video tek geçişte sıkıştırılır). Sahne kare ızgarasına oturur, sahne içi zaman k/fps
  (görüntü sesle en çok yarım kare kayar); film efektinin deseni sahne + sahne içi kareyle tohumlanır, böylece çizelge
  kaysa da birim aynı kalır. Kare çizimi OpenCV/numpy'de (PIL yalnız yazı ve kartlarda); efektler önceden hesaplanmış
  uint8 tablolarla. Ölçüm (2026-10-27, 33 dk video): darboğaz bellek/önbellek paylaşımı (6–11 işçi aynı hızda);
  kare başına ~29–34 ms (eski 73 ms) → tam render ~25–30 dk; küçük düzeltme (birkaç plan) ~1–3 dk.
  Uzun render'ları arka planda çalıştır.
- **Klip geçerliliği (2026-11-11):** `kutuphane._klip_gecerli` indirilen klipte görüntü akışı ve beklenen sürenin en az
  %60'ını arar; uzak akış kopunca ffmpeg 0 koduyla 261 baytlık başlık dosyası bırakıyor, önizleme `IndexError` ile duruyordu.
  Geçersiz küçük dosya bir sonraki çalıştırmada silinip yeniden iner. Ses miksajı ~0,6 GB tek parça bellek ister: render
  sırasında başka ağır program (CapCut, Blender) açıksa `ArrayMemoryError` verir; yeniden çalıştırmak yeter (parçalar önbellekte).
- **Soluk klip düzeltmesi (2026-11-11):** `render.klip_seviyeleri` klibin parlaklık aralığı darsa (%2–%98 arası < 150/255)
  siyah/beyaz noktalarını klip boyunca sabit bir `colorlevels` ile %75 açar (Elbe 1945, AFIF 1952, Bikini kopyaları sis
  gibiydi). Bulanıklığı düzeltmez: otomatik denetim BULANIK der, en kötüleri başka aralıkla değiştir.
- Hazır klip adı (`hazir/<sahne>_<plan>_…_<iz>.mp4`) kütüphane klibinin boyut+zamanından türeyen bir iz taşır: kütüphane
  klibi yeniden indirilince (yanlış aralık düzeltmesi) eski hazır klip kullanılmaz (2026-10-31: Spitfire yuvası eski
  yanlış klibi göstermişti). Kapanış kartındaki müzik ibaresi yalnız `MUZIK_ACIK` iken yazılır (dosya müziğinde sanatçı + lisans, sentezde "original synthesis").
- Fotoğraf zoom yönü `zlib.crc32` ile belirlenir (eskiden Python `hash()`: süreçten sürece değişiyor, plan iki işçiye
  bölündüğünde zoom yönü ortada sıçrayabiliyordu). Klip kırpma/yüz sonucu `hazir/kirpma.json`'da önbelleklidir.
- Dil: ekran yazıları projenin dilinde büyük harfe çevrilir (`sahneler.buyuk`: Türkçede i→İ, Almancada
  standart, ß → SS: „STRASSE“); kapanış kartı dile göre („SOURCES AND IMAGE CREDITS“ / „QUELLEN UND BILDNACHWEISE“)
  + künye (`kaynakca.KUNYE`); harita İngilizce ve Almanca yer adlarını tanır (`YER_EN`, `YER_DE`). İngilizce hece
  yedeği ünlü gruplarıyla sayar (sondaki sessiz e hariç); iddia adayları `July 31, 1932`, `70,000`, `37.3 percent`,
  `more than 6 million`, `three days` biçimlerini yakalar; stil denetimi “not … It was …” düzeltmesini ve
  „subscribe / comment“ CTA'sını sayar. Hece yedeği Almancada ünlü gruplarıyla sayar (Edge'in gerçek zamanlarına karşı ort.
  0,106 sn; Türkçe yöntem 0,155 sn), Whisper small Almancada ort. 0,069 sn. `kaynaklar.md` kullanıcı belgesidir, Türkçe.
- **Ses:** her dilin kendi ses kimliği var (`AI33_SES_DIL`; panel → ai33 → ses kimliği, seçili video dili için yazar).
  Test isteğinden önce maliyeti söyle (≈ karakter × 1,12 kredi; kısa bir cümle ≈ 90–110 kredi) ve onay al.
- Yüz kuralı: kırpılan her arşiv fotoğrafı/klibinde OpenCV YuNet ile çevrimdışı yüz tespiti (`motor/yuz.py`). Yüz üst
  üçte birlik çizgiye konur, zoom yüze doğru gider; yüz çok büyükse zoom sınırlanır ve fotoğraf kadraja sığdırılır
  (kenarlar bulanık zemin). Yüzsüz dikey fotoğraf üstten kırpılır. Kartlarda fotoğraf hiç kırpılmaz. Önizleme ve son
  render `hazir/yuz_kontrol.md` yazar; uyarıları (zoom'un ilk/son karesinde yüz kadraj dışında) kullanıcıya raporla.
- Eskitme efektleri (`motor/render.py → film()`): gren, vinyet, parlaklık titremesi, toz, dikey çizik. Güçler
  `EFEKT_GENEL` × `EFEKT_GREN/VINYET/TITREME/TOZ/CIZIK` (0–1,5; 1,0 = ilk ayar), panel → Ayarlar'dan değişir ve
  `ayarlar_kullanici.json`'a yazılır. Kullanıcının seçtiği değeri kodda sabitleme; ayar dosyasından gelir.
- Görsel arama: yuvalar paralel aranır (8), kareler iş hattıyla paralel çekilir (16). Sunucu başına hız sınırı ve
  429/Retry-After'a uyum `hat/kaynaklar/ag.py`'de (SINIR tablosu); paralelliği artırırken bu sınırları gevşetme.
  Klip kareleri Internet Archive'ın hazır küçük resimlerinden, Commons önizlemeleri 330 px standart boyuttan gelir.
  Ölçülen: 62 yuva sıfırdan ~2 dk (25 dk video ≈ 250 yuva ≈ 8–15 dk). **Her görsel aşamasından sonra
  `⏱ Görsel arama süresi` satırını kullanıcıya raporla** (panelde de görünür).

## Kod düzeni

`hat/vid.py` (CLI) · `hat/proje.py` (durum/onay) · `hat/asamalar/` (senaryo, gorsel, uretim) ·
`hat/kaynaklar/` (commons, internet_archive, nara, filtre, ag) · `hat/kutuphane.py` ·
`hat/motor/` (zaman, sahneler, render [çok çekirdekli], ses, kaynakca) · `hat/seslendirme.py` · `hat/ayarlar.py`
(+ panelin yazdığı `ayarlar_kullanici.json`) · `hat/panel/` (sunucu + statik arayüz) · `hat/sablon.py` (şablon
içerik denetimi, stil_rehberi §4b; eşikler 12 referans transkriptiyle ayarlandı, dosyanın başında) · `hat/iddia.py`
(Konu ver iddia tablosu: eşitleme + seslendirme öncesi kapı) · kökte `telaffuz.json` (kanal geneli okunuş sözlüğü,
`seslendirme.telaffuz_uygula`) · `hat/matematik.py` (senaryo matematiği: referans ölçümü `ref`/`ozet`/`vurus`, bizim
senaryonun vuruş planı ve dil denetimi `senaryo_denetimi`; hedefler `HEDEF` / `DIL_HEDEF`, kaynak
`referans_notlari/kanal_analizi_2026-11-17/MATEMATIK.md`; yeni referans kanal eklenince yeniden ölç, hedefleri güncelle).
**Git ve testler (2026-11-17):** klasör git deposudur (`.gitignore`: `.venv`, büyük kütüphane dosyaları, `araclar/`,
projelerin ses/kare/render dosyaları ve e-posta içeren `ayarlar_kullanici.json` dışarıda). Testler `tests/`
(unittest, ek paket gerekmez): `.venv\Scripts\python.exe -m unittest discover -s tests` — kod değişikliğinden sonra
çalıştır; yeni denetim ya da kural eklerken testini de yaz. Commit yalnız kullanıcı isteyince.
`referans_notlari/` ve `stil_rehberi.md` analiz çıktısıdır; referans videolar silindi. **Referans transkriptleri
saklanır (kullanıcı kararı 2026-11-07):** `referans_metinler/<id>/` (yt-dlp YouTube otomatik altyazısı `.json3`,
`info.json`, okunur `<id>.txt` [dk:sn] paragraflı, `<id>.kelimeler.json`). Yeni link: `yt-dlp --skip-download
--write-subs --write-auto-subs --sub-langs "en-orig,en" --sub-format json3 --write-info-json -o
"referans_metinler/%(id)s/%(id)s.%(ext)s"` (çok link 429 verir: tek tek, `--sleep-subtitles 15`), sonra
`python hat/referans_metin.py [<id>…] [--olcum]` (metin + stil ölçümleri). Transkriptler yalnız yapı incelemesi
içindir: senaryoya cümle kopyalanmaz, kalıplar §6'daki gibi yeniden kurulur.
`demo/` ilk denemedir; hat onu kullanmaz.

**Paketleme (2026-11-12, kullanıcı sistemi arkadaşlarına veriyor):** `python hat/paketle.py <hedef.zip>` kod + kurallar +
stil rehberi + fontlar + müzik + film kataloğundan temiz bir zip üretir (şablonlar `hat/paket/`: `KURULUM.md`, kurulum
bölümü, `requirements.txt`). Projeler, indirilen kütüphane, referans transkriptleri ve günlükler girmez; bilgisayar
yolları ve User-Agent'taki iletişim adresi kopyada genelleştirilir. Kopya kullanıcı adı, ev klasörü yolu ve e-posta
için taranır; iz bulunursa zip yazılmaz. Hatta kişiye özel yeni bir değer eklersen `paketle.py → hazirla`'ya da ekle.

## Çalışma ilkeleri (hattı kuran kişiyle on videoda öğrenilenler)

- **Metin yapay zekâ gibi durmasın.** Kalıp cümle zinciri, her paragrafta üçlü sıralama, süslü soyut ifade, art arda aynı
  "It wasn't X. It was Y." biçimi ve tire yığını yok. Somut sahne, isim, tarih ve rakamla, insan anlatıcı gibi yaz;
  bitince metni "bunu bir insan böyle söyler mi" diye baştan oku. Stil rehberinin sayısal hedefleri korunur ama mekanik durmaz.
- **Önizlemeyi sunmadan önce sıra:** künye ajanları → 4 denetçi ajan × en az 2 tur → `denetim/otomatik.md` → temas
  sayfalarında bütün planlara kendin bak → bütün ekran yazılarını oku. Ajan raporu kanıt değildir.
- **Durum bildirirken "kontrol edildi" deme.** Neye sen baktın, neye ajanlar baktı, neye kimse bakmadı (ses, hareket)
  ayrı ayrı söyle.
- **Elle bulunan her yeni hata türü kalıcı denetime eklenir** (`hat/denetim_otomatik.py` ve `denetci.md` → "Sık kaçan hatalar").
- **Her sapma hata değildir.** İş açmadan önce izleyicinin gözünde gerçekten kusur mu diye tart (örnek: fotoğraf
  baskısının beyaz kâğıt kenarı doğal durur, kırpılmaz).
- **Önerilmeyecek ikisi:** ekrana gömülü altyazı ve seslendirme hızını artırma.
- **Wikimedia 429 verirse** bekle; User-Agent'ı tarayıcı gibi göstermeye çalışma. Sürerse kullanıcıya sor.
- **Kapanış kartına, ekran yazılarına ve video açıklamasına** "yapay zekâ seslendirmesi" ibaresi yazılmaz; müzik atfı yazılır.
