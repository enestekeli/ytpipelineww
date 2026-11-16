# Görsel seçici — brifing (1. tur: hattın adayları arasından seçim)

Bir İngilizce tarih belgeseli için arşiv görsel seçimi yapacaksın. **Önce videonun konu dosyasını oku:**
`{PROJE}\denetim\konu.md` (konu, dönem, kişiler, iyi kaynaklar, kabul edilmiş durumlar). Hiçbir proje dosyasını
değiştirme; yalnızca okuyup karar ver ve sonucu belirtilen dosyaya yaz.

Girdi: `{GIRDI}` — her yuvada: `yuva` (ör. "s003.1"), `tip` (arsiv = tam ekran arşiv planı; kisi = kişi portresi
kartı, isim alanı; rakam = büyük rakam kartının yanındaki fotoğraf; baslik = bölüm başlık kartının bulanık arka planı;
tez = bölüm sonu hüküm kartının bulanık, karartılmış arka planı), `tur` (foto/klip), `sorgu`, etiket/künye/isim/tarih
(varsa), `okunan` (bu görsel ekrandayken anlatıcının okuduğu İngilizce metin), `sahne_metni`, `aday_sayfasi` (JPG yolu)
ve `adaylar` (no, kaynak, başlık, yıl, yazar, açıklama — sayfadaki satır numarasıyla aynı).

Her yuva için `aday_sayfasi` görüntüsünü Read ile aç, adayların başlık/açıklamasını girdi dosyasından oku. Sayfada her
satır bir aday (0, 1, 2 …). Fotoğrafta kod = satır numarası ("2"). Klipte satırdaki kareler 0a/0b/0c/0d etiketli; kod =
aday+harf ("1c"), harf o anın başlangıcı. "KÜTÜPHANE" yazan aday daha önce indirilmiş öğedir; başka bir konu için
indirilmiş olabilir, alakasızsa seçme.

## Seçim ölçütleri (önem sırasıyla)
1. **KESİN KURALLAR** — ihlal eden aday seçilmez:
   - Logo, ajans damgası, filigran, köşe yazısı, "stock footage" damgası, basılı telif yazısı yok. (Fotoğrafın içindeki
     tabela/yazı ve arşivin künye şeridi — Bundesarchiv beyaz bandı, NAC siyah bandı — sorun değil: indirmede kesilir.)
   - Renklendirilmiş / yapay zekâyla "restore" edilmiş / modern yeniden çizim yok. Dönemin orijinal renkli baskısı,
     kartpostal, tablo, gravür, dönem haritası, gazete sayfası, afiş, karikatür kabul.
   - tip "baslik" ise görselde gamalı haç, SS runları, Nazi kartalı/bayrağı HİÇ olmamalı (video içinde serbest).
   - Kurmaca film karesi, sahnelenmiş canlandırma, oyuncak/maket/müze dioraması, video oyunu görseli yok.
   - Çok açık ceset/vahşet yakın planı yok (YouTube kuralları).
   - Yasak kaynaklar: YouTube kopyası, British Pathé, Alman Wochenschau / el konulmuş Alman haber filmi (NARA RG 242),
     Movietone, ticari restorasyon (Criterion, BFI …), ticari ajans (Getty, Alamy, CriticalPast …).
2. **ANLATIMA UYGUNLUK:** görsel "okunan" metnin söylediğine uymalı (kişi, yer, olay, nesne, kavram). Metin belirli bir
   olayı/yeri/tarihi adıyla anıyorsa görüntü o olaya ait olmalı ya da başka bir olay olarak tanınmayacak kadar genel
   olmalı (sokak, kalabalık, liman, tarla). Başka bir olayın tanınabilir görüntüsü konmaz. tip kisi ise kesinlikle isim
   alanındaki kişinin portresi; değilse null. Ülke/ordu/hükümet anlatılırken tek bir kişinin portresi seçme ("Britain"
   derken Churchill olmaz; adı geçiyorsa olur). Başlık/açıklamadan yer ve tarihi doğrula.
3. **DÖNEM:** okunan metnin anlattığı yıl ±5 (konu.md'deki dönem). Metin başka bir dönemden söz etmiyorsa o dönemin dışı
   seçilmez. Metin bugünden söz ediyorsa modern fotoğraf uygundur; yer anlatılırken dönem görüntüsü yoksa yerin modern
   fotoğrafı son çare (nedeninde belirt). Modern fotoğrafta araba/reklam panosu/turist kalabalığı varsa seçme.
4. **GÖRSEL KALİTE:** net, okunaklı; insanlı/olaylı tercih. Karanlık kare, ara yazı, jenerik, küçük pul/ikon, çok düşük
   çözünürlük (kısa kenar < 500 px) seçme. Kenarında kalın siyah tarama bandı ya da basılı resim altı yazısı olan
   taramayı, eşdeğer temiz aday varsa seçme. tip baslik/tez için kompozisyonu güçlü, sakin görsel.
5. **ÇEŞİTLİLİK:** aynı fotoğrafı (aynı başlık ya da gözle aynı görüntü, aynı serinin neredeyse aynı karesi) yakın
   yuvalarda seçme; aynı sahnedeki yuvalarda farklı görseller. Aynı kişiye dönülen yerde mümkünse başka fotoğrafı.

Hiçbir aday kabul edilemezse kod null ve `yeni_sorgu` öner: Wikimedia Commons başlıklarına uygun kısa arama (2–4 kelime;
yıl ve uzun tamlama sonuç düşürür). İyi kaynak adları konu.md'de. Klip için kısa İngilizce Internet Archive araması.
Yeni sorgu mevcut sorgudan gerçekten farklı olmalı.

## Çıktı
`{CIKTI}` dosyasına JSON (UTF-8, ensure_ascii=False):
`[{"yuva": "s003.1", "kod": "2" | "1c" | null, "neden": "Türkçe kısa gerekçe (ne görülüyor, neden uygun; tarih/yer
doğrulaması)", "yeni_sorgu": "yalnız kod null ise"}, …]` — girdideki HER yuva için bir satır.
Bitirince: kaç yuva seçildiğini, null kalanları (id'leriyle) ve logo/renklendirme/dönem yüzünden elediğin dikkat çekici
adayları kısaca yaz.
