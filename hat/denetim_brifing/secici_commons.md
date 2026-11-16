# Commons turu — brifing (boş kalan ya da reddedilen yuvalar için doğrudan arama)

Bir İngilizce tarih belgeseli için reddedilen ya da adaysız kalan görsel yuvalarına Wikimedia Commons'ta yeni görsel
bulacaksın. **Önce şu iki dosyayı oku:** videonun konu dosyası `{PROJE}\denetim\konu.md` ve seçim ölçütleri
`{HAT}\denetim_brifing\secici.md` ("Seçim ölçütleri" bölümü aynen geçerli; oradaki girdi/çıktı biçimi bu tur için
GEÇERSİZ, biçim aşağıda). Proje dosyalarına dokunma.

Girdi: `{GIRDI}` — her yuvada `okunan` (görsel ekrandayken TAM OLARAK ne söyleniyor), `sahne_metni`, `tip`, `tarih`
(ekrandaki tarih etiketi; görsel bununla çelişmemeli), `denenen_sorgu`, `eski_gorsel` (reddedilen görsel), `red_nedeni`
(aynı hatayı tekrarlama), `onerilen_sorgu` (başlangıç noktası, zorunlu değil), `komsu_secimler` (yakın yuvalarda zaten
seçili görseller — bunları ya da gözle aynı görüntüyü seçme).

## Araç (yalnız bunu kullan; hız sınırlı)
`python {HAT}\denetim.py ara "<sorgu>" {KLASOR}`
Çıktı: 12'ye kadar sonuç (no, dosya başlığı, boyut, lisans, yazar, açıklama) ve numaralı kontak sayfası (SAYFA: yolu) —
Read ile açıp gözle bak. Bir arama 30–90 sn sürebilir (Bash timeout 300000). Yuva başına en çok 3–4 arama. "HTTP 429" ya
da uzun bekleme olursa bir dakika ara verip tekrar dene; araç kodunu ve User-Agent'ı DEĞİŞTİRME.

Arama ipuçları: hat sorguyu "filetype:bitmap <sorgu>" olarak gönderir, kelimeler VE ile aranır; kısa, Commons
başlıklarına benzeyen sorgular iyi çalışır. Arşiv önekleri ("RIAN archive", "Bundesarchiv") + 1–2 konu kelimesi en iyisi;
Bundesarchiv başlıkları Almancadır ("Bundesarchiv Lebensmittel 1917"). Konu dosyasındaki kaynak listesine bak.

**KESİN SORGU:** Uygun dosyayı bulunca, sorgu olarak o dosyanın başlığından (uzantısız) ayırt edici 3–6 kelime yaz ve
araçla bir kez daha çalıştırıp hedef dosyanın 0–2 numarada geldiğini doğrula (parantez/noktalama sorun çıkarırsa kısalt).

Esneklik: anlatıma birebir uymayan ama başka bir olay olarak tanınmayan GENEL bir dönem görüntüsü kabul — nedeninde
"genel" yaz. Yer anlatılırken dönem görüntüsü yoksa yerin modern fotoğrafı son çare. Kavram anlatılırken (borç, kredi,
para) dönemin banknotu, belgesi, afişi, gazete manşeti uygundur. tip "kisi" ise MUTLAKA isim alanındaki kişinin portresi.
Gerçekten hiçbir şey yoksa sorgu null.

## Çıktı
`{CIKTI}` dosyasına JSON (UTF-8, ensure_ascii=False), girdideki HER yuva için bir satır:
`[{"yuva": "s001.2", "sorgu": "doğrulanmış sorgu" | null, "hedef": "Hedef dosya başlığı.jpg", "sira": 0, "neden": "Türkçe
kısa gerekçe (ne görülüyor, dönem/yer doğrulaması, genel mi birebir mi)", "kunye": {"baslik": "...", "alt": "..."} | null,
"kunye_dayanak": "kısa", "oneri": "yalnız sorgu null ise: 'atla' (önceki plan sürsün) ya da 'koru' (eski görsel kalsın)"}]`
`hedef`, aracın yazdığı başlıkla birebir aynı olsun (uzantı dahil). Künye kuralları: `{HAT}\denetim_brifing\kunye.md`
("KURAL" bölümü). Kontak sayfalarını yalnız `{KLASOR}` altına yaz.
Bitirince: kaç yuvaya hedef bulduğunu, null kalanları ve sınırda seçimleri kısaca yaz.
