# Video Hattı — kurulum

Arşiv görüntülü, anlatımlı tarih videoları (20–35 dakika) üreten yerel bir sistem. Sen konuyu verirsin; Claude
senaryoyu yazar, seslendirir, arşiv fotoğrafı ve film bulur, haritaları ve grafikleri çizer, videoyu render eder.
Her aşamada durur ve onayını bekler.

Sistemi Claude yönetir: komutları sen yazmazsın, Claude'a Türkçe söylersin.

## Gerekenler

- **Windows 10 ya da 11.** Sistem yalnız Windows'ta denendi.
- **Claude masaüstü uygulaması** (Code sekmesi) ya da Claude Code. Ücretli Claude aboneliği gerekir.
- **Python 3.12 ya da daha yeni** (python.org). Kurarken "Add python.exe to PATH" kutusunu işaretle.
- **ffmpeg.** Yoksa Claude kurulumda nasıl kuracağını söyler.
- **Ekran kartı.** NVIDIA kartla son render hızlıdır (30 dakikalık video yaklaşık 20 dakika). NVIDIA yoksa sistem
  işlemciyle kodlar; çalışır ama yavaştır.
- **Disk.** Sistem 150 MB; her video çalışırken 5–10 GB yer tutar, bitince büyük kısmı silinir. 30 GB boş alan rahat eder.
- **Seslendirme.** İki yol var:
  - *Ücretsiz:* Microsoft Edge sesi. Anahtar gerekmez, kalitesi orta.
  - *Ücretli:* GenAIPro, ai33 ya da ElevenLabs hesabı ve API anahtarı. Bir video kabaca 30.000 karakter tutar.

## Kurulum (10–20 dakika)

1. Zip'i `C:\dev\video-hatti` klasörüne aç. Klasör yolunda Türkçe karakter olmasın ve OneDrive'ın içinde olmasın
   (görüntü işleme kütüphaneleri bu ikisinde sorun çıkarıyor).
2. Claude masaüstü uygulamasında Code sekmesini aç ve çalışma klasörü olarak `C:\dev\video-hatti`'yi seç.
3. Şunu yaz: **kurulumu yap**
4. Claude Python'u ve ffmpeg'i bulur, gerekli paketleri kurar, sistemi dener ve sana üç şey sorar:
   - bitmiş videoların kopyalanacağı klasör,
   - Wikimedia için bir iletişim adresi (e-posta ya da kanal adresin; Wikimedia otomatik isteklerde bunu şart koşuyor),
   - hangi seslendirmeyi kullanacağın.
   Sonra sana kendi görünümünü seçtirmek için üç örnek hazırlar (aşağıda "Kendi görünümünü oluştur").
5. API anahtarın varsa **sohbete yazma.** Claude kontrol panelini açar; anahtarı oradaki Ayarlar bölümüne girersin.
   Anahtar Windows Kimlik Bilgisi Yöneticisi'nde saklanır, dosyaya yazılmaz.

İlk videoda iki şey kendiliğinden iner: harita görüntüleri (yaklaşık 330 MB) ve ses hizalama modeli (yaklaşık 500 MB).

## İlk video

Claude'a şunu söyle: **yeni proje: The Real Reason …** (konunu yaz). Sonra aşamalar sırayla gelir:

| Aşama | Ne olur | Sen ne yaparsın |
|---|---|---|
| Senaryo | Claude araştırır, yazar, seslendirir | Metni oku, sesi dinle, onayla ya da düzeltme iste |
| Görsel | Her plan için arşiv fotoğrafı ve film seçilir | Seçim özetine bak, onayla |
| Önizleme | Küçük boy hızlı video çıkar; Claude denetler | Önizlemeyi izle, onayla |
| Final | 1080p son video | İzle, onayla; video seçtiğin klasöre kopyalanır |

Bir aşamayı onaylamadan Claude sonrakine geçmez. Beğenmediğin her şeyi düz cümleyle söyleyebilirsin
("3. dakikadaki fotoğrafı değiştir", "şu cümleyi çıkar").

## Bilmen gerekenler

- **Sesi Claude dinleyemez.** Telaffuz hatası, atlanan cümle ya da ton kaymasını ancak sen duyarsın. Senaryo aşamasında
  sesi mutlaka dinle.
- **Görseller telifsiz kaynaklardan gelir:** Wikimedia Commons, ABD Ulusal Arşivi (NARA) ve Internet Archive. Sistem
  YouTube'dan, haber ajanslarından ya da ticari arşivlerden görüntü almaz. Her videonun `kaynaklar.md` dosyasında
  kullanılan her görselin kaynağı ve lisansı yazar.
- **Müzik:** pakette Kevin MacLeod'un dört parçası var (CC BY 3.0). Video açıklamasına şu satırı yazman gerekir:
  `Music: Kevin MacLeod (incompetech.com), licensed under CC BY 3.0`
- **Kurallar `CLAUDE.md` dosyasında.** Oradaki tarihli "kullanıcı kararı" notları sistemi kuran kişinin tercihleridir
  (kanal dili İngilizce, yazı tipi, renkler gibi). Hepsi varsayılan olarak geçerlidir; değiştirmek istediğini
  Claude'a söylemen yeter.
- **Ses pakette yok.** Ücretli seslendirme kullanacaksan ElevenLabs ses kütüphanesinden kendi sesini seç; ses
  kimliğini panelin Ayarlar bölümüne girersin. Ses, kanalın en tanınan özelliğidir; başka bir kanalla aynı sesi
  kullanma.
- **Sistem tek bir bilgisayarda geliştirildi** (Windows 11, NVIDIA ekran kartı). Başka makinede ilk kurulumda pürüz
  çıkabilir; hata mesajını Claude'a göster, düzeltir.

## Kendi görünümünü oluştur

Paket, çalışan bir kanalın görünümüyle gelir. Hiçbir şeyi değiştirmezsen videoların o kanalla aynı görünür; bu senin
kanalını kopya gibi gösterir ve izleyici iki kanalı karıştırır. İlk videodan önce Claude'a şunu söyle:

**kendi görünüm kimliğimi oluşturalım, üç seçenek göster**

Claude aynı örnek sahneleri üç farklı görünümle çizer ve yan yana gösterir; birini seçersin ya da karıştırırsın.
Fark yaratan şeyler, etkisi büyükten küçüğe:

| Ne | Şimdiki hâli | Değiştirme fikri |
|---|---|---|
| Yazı tipi ve vurgu rengi | Baskerville, eski altın | Başka bir serif aile ve tek bir imza rengi: petrol mavisi, kiremit, orman yeşili, bordo |
| Haritalar | Bej kara, yeşil deniz (parşömen) | Fildişi kara ve gri-mavi deniz, koyu "gece atlası" ya da hazır uydu görünümü |
| Fotoğraf tonu | Sıcak sepya | Nötr gümüş siyah-beyaz ya da daha koyu kahve ton |
| Zemin (kartların arkası) | Koyu gri doku | Lacivert, koyu yeşil ya da açık krem kâğıt |
| Eskitme efektleri | Orta güçte gren, toz, çizik | Daha temiz ve az grenli, ya da belirgin biçimde eski film |
| Müzik | Kevin MacLeod, dört parça | Kendi seçtiğin telifsiz parçalar |
| Bölüm ve kapanış kartları | Altın kutu içinde ortalı yazı | Farklı düzen: sola yaslı, çizgili, numarasız |

Renk seçerken tek kural: vurgu rengi hem koyu zeminde hem açık haritada okunmalı. Claude örnek karelerde ikisini de
gösterir.

Görünümün dışında üç şeyi de kendin bul: **seri adın** (başlık formülü), **bölüm adlandırma biçimin** ve videonun
sonundaki **abone ol cümlen**. Bunlar bir kanalın imzasıdır; stil rehberindeki kalıplar yapıyı öğretmek içindir, aynen
kullanmak için değil.

## Pakette olmayanlar

- Daha önce üretilmiş videolar ve senaryoları.
- İndirilmiş fotoğraf ve film kütüphanesi (ihtiyaç oldukça yeniden iner).
- Ses kimliği, API anahtarları ve kişisel ayarlar.
