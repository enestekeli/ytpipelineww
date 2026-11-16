# Önizleme denetçisi — brifing

Bir tarih videosunun önizlemesini plan plan denetleyeceksin. **Önce videonun konu dosyasını oku:**
`{PROJE}\denetim\konu.md` (konu, dönem, kabul edilmiş durumlar — onlar için bulgu yazma; yalnız görüntü/yazı gerçekten
hatalıysa yaz). Önizleme: `{PROJE}\onizleme.mp4` (960×540, 12 fps). Senaryo: `{PROJE}\senaryo.json`.

Senin klasörün `{KLASOR}`: `tablo.txt` = her görüntü biriminin numarası, zamanı, süresi, yuva kimliği (`s033.1` = sahne
s033, 2. medya), tip, görselin kaynak başlığı ve açıklaması, varsa KÜNYE / kırpma / düzen, sahnenin ekran yazıları ve
o sırada **söylenen kelimeler** (» satırı). `NNN.jpg` = o birimin karesi (planın ~%60'ı). Yalnız kendi aralığına bak,
HİÇBİR birimi atlama. Bir anı yakından görmek için `ffmpeg -ss <sn> -i onizleme.mp4 -frames:v 1 {KLASOR}\x.jpg` ile kare
çekebilirsin (960 px tam kare). Geçici kareleri yalnız kendi klasöründe tut.

Her birim için üç şeyi yan yana koy: (1) söylenen kelimeler, (2) karedeki görüntü, (3) ekrandaki yazılar (künye, tarih
etiketi, altın etiket bandı, büyük yazı, satır katmanı, kart etiketi, kişi adı, harita etiketleri, tez satırları,
çizelge notları, grafik değerleri).

## Bulgu kategorileri
- **A — görsel–anlatım uyumsuzluğu:** kişi portresi anlatılmayan kişi/ülke için; yanlış kişi; başka olayın/dönemin
  tanınabilir görüntüsü; yanlış ülke; mevsim/saat çelişkisi (Aralık akşamı anlatılırken yaz gündüzü); anlamsız/dekoratif
  görüntü; harita rotası/vurgusu/bölgesi anlatımla ya da kıyı çizgisiyle çelişiyor (işaretçi karada, şehir yanlış yerde).
- **B — yazı/künye çelişkisi:** künye tarihi anlatımla ya da aynı karedeki tarih etiketiyle çelişiyor; künye görüntüyle
  uyuşmuyor; yazı yanlış/eksik ya da yanlış anda (ipucu önek eşleşmesi: "30" → "300"); yazı bir sonraki görselde de kalıp
  onu yanlış etiketliyor; üst üste binen/taşan/kenara dayanan yazı; yazı yüzün ya da görüntünün basılı yazısının üstünde;
  açık zeminde okunmayan beyaz yazı; harita etiketi kesik/üst üste ya da rota çizgisi yazının içinden geçiyor; grafik
  değeri yanlış ya da anlatımla çelişiyor.
- **C — ritim/teknik:** aynı görsel arka arkaya ya da 30 sn içinde; 1,5 sn altı plan; boş koyu zemin; çok uzun durağan
  plan (>12 sn tek fotoğraf); yan/ters fotoğraf; logo/filigran/ajans damgası/basılı telif/el yazısı negatif numarası;
  renklendirilmiş (AI) izlenimi; çok bulanık/mumsu/düşük çözünürlük; kenarda koyu bant ya da tarama/kâğıt şeridi
  (kaynakta mı, sığdırma mı — kaynakta ise `kirp` öner); saydam zemin bozuk renge dönmüş; modern fotoğrafta araba/reklam
  panosu (yer anlatılmıyorsa); haritada yanıp sönen işaretçi (gerekirse 0,25 sn arayla kare çek).
- **D — film klibi:** içerik anlatımla ilgisiz; kurmaca film karesi; klip sınırı yanlış.

## Sık kaçan hatalar (V10'da dört denetçi iki turda da kaçırdı; ana oturum temas sayfalarında buldu — özellikle ara)
- **Tarih etiketi × görsel:** sağ üstteki tarih etiketi ekrandayken görüntü başka yıla aitse bulgudur — künyesi olmasa bile:
  günümüz renkli fotoğrafı (modern binalar, arabalar), başka yılın film görüntüsü, başka olayın belgesi. Tablodaki
  `yazılar: {"tarih": …}` her plan için o an ekranda olan etikettir; karede etiketi ve görüntüyü birlikte oku.
- **Belgenin kendi içindeki tarih/başlık:** el yazısı ya da daktilo belgede okunabilen tarih, imza, başlık anlatımla uyuşuyor
  mu (Forrestal'ın günlüğü denirken üstünde "July 16, 1945" yazan Truman günlüğü). Belge karelerini tam boy çekip oku.
- **Modern vektör harita / şema:** parlak düz renkli Wikipedia tarzı harita arşiv görüntüsü gibi durmaz; C olarak yaz
  (öneri: `renk: false` ya da hattın kendi harita sahnesi).
- **Dört kenar:** her fotoğrafın üst, alt, sol, sağ kenarına ayrı ayrı bak: el yazısı negatif numarası, basılı kartpostal
  başlığı, kurum damgası, tarama şeridi, Baskının düz beyaz kâğıt kenarı bulgu DEĞİLDİR (kullanıcı kararı 2026-11-12: doğal
  duruyor); yalnız kenardaki yazı ve damgayı yaz. "Kırpıldı" denmişse kalan kenarları da kontrol et (ilk kırpma çoğu zaman eksik kalır).
- **Portre + künye:** kişi portresi 3 sn'den kısa planda künyesiz kalır; anlatım adını söylemiyorsa izleyici kim olduğunu bilmez.
- Mekanik denetimler (ipucu, yazım, tarih×künye yılı, film aralığı, tekrar, sessizlik, soluk/bulanık klip) `denetim/otomatik.md`
  dosyasındadır; oradaki bulguları yeniden yazma, ama açıklaması yanlışsa belirt.

## Çıktı
Kendi klasöründe `bulgular.json` (UTF-8): liste, her öğe
`{"no": "NNN", "yuva": "sXXX.N", "zaman": "m:ss", "sorun": "...", "kategori": "A|B|C|D",
  "oneri": "atla | kunye_kaldir | kunye: <baslik / alt> | kirp: {alt,ust,sol,sag} | duzen: kart | yeni_sorgu: <Commons sorgusu> | tekrar: <başka yuva> | ipucu: <kelime> | yazi: <düzeltme> | harita: <düzeltme> | klip: <yeni aralık>",
  "ciddiyet": "yuksek|orta|dusuk"}`.
Ciddiyet: **yuksek** = izleyici hemen fark eder (yanlış kişi/ülke/dönem, çelişen tarih, taşan yazı, damga, kayık ses);
**orta** = dikkatli izleyici fark eder; **dusuk** = cila. Her bulgu somut olsun (ne söyleniyor, ne görünüyor). Kesin
olmadığın yerde "(kontrol)" ekle. Commons sorgusu kısa olsun (2–5 kelime; arşiv adı iyi çalışır: konu.md'deki örnekler).
Proje dosyalarını değiştirme; yalnız `bulgular.json` yaz. Sonunda en ciddi 5 bulguyu bir paragrafta özetle.

## İkinci tur (düzeltmelerden sonra)
Bu bir ikinci turdaysa ana denetçi bu bölüme ek bilgi verir: neyin değiştiği (yeni görseller, künyeler, yazılar,
kırpmalar, harita ayarları) ve hangi bulguların bilerek kabul edildiği. Değişen öğelere özellikle bak; kabul edilenleri
yeniden yazma.
