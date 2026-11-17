# Hat genelindeki ayarlar. Stil değerleri stil_rehberi.md'deki ölçümlerden gelir.
from pathlib import Path

HAT = Path(__file__).resolve().parent
FONTLAR = HAT / "fontlar"
# Harita: NASA Blue Marble'ın 12 aylık mozaiği — her harita sahnesi kendi "ay" alanının mozaiğini kullanır
# (hat/harita_mozaik.py; mozaikler bir kez indirilip kutuphane/haritalar/ altında tutulur).
# Harita stili (2026-11-04, referans Qb3h9aacNC0): "parsomen" = boyalı parşömen (bej kara, yeşil deniz, Natural Earth
# sınırları; kara/su maskesi Blue Marble'dan), düz ve perspektifsiz; "uydu" = Blue Marble uydu görüntüsü, perspektifli
# (2026-11-04'e kadarki görünüm). Sahne kendi `"stil"` alanıyla değiştirebilir.
HARITA_STIL = "parsomen"

# Görüntü. Tasarım 1280x720 birimindedir; her şey OLCEK ile oransal çizilir (motor/sahneler.py → u()).
# Çözünürlük aşamaya göre seçilir: vid.py, aşamayı çalıştırmadan önce HAT_COZUNURLUK ortam değişkenini ayarlar
# (render işçileri de bunu devralır). Varsayılan son render çözünürlüğüdür.
import os as _os

SON_COZUNURLUK = (1920, 1080)          # son render: 1080p
ONIZLEME_COZUNURLUK = (960, 540)       # önizleme doğrudan bu boyutta çizilir (ölçeklenmez)
FPS, ONIZLEME_FPS = 25, 12


def cozunurluk_ayarla(coz=None):
    """W, H, OLCEK'i ayarlar ve ortama yazar (render işçileri ortamdan okur). Ana süreçte motor modülleri
    (sahneler, render) import edilmeden ÖNCE çağrılmalı; onlar bu değerleri import anında kopyalar."""
    global W, H, OLCEK
    if coz is None:
        _c = _os.environ.get("HAT_COZUNURLUK")
        coz = tuple(int(x) for x in _c.split("x")) if _c else SON_COZUNURLUK
    W, H = coz
    OLCEK = W / 1280
    _os.environ["HAT_COZUNURLUK"] = f"{W}x{H}"


cozunurluk_ayarla()

# Video dili: senaryo, seslendirme, altyazı ve ekran yazıları bu dilde. Panel ve kullanıcıya yazılan mesajlar Türkçe kalır.
# Yeni projeler bu dili alır (proje.json → dil); "Metin ver" projelerinde dil metinden algılanır.
VIDEO_DIL = "en"                 # "en" (İngilizce kanal, 2026-10-26'dan itibaren) | "de" (Almanca) | "tr"
DIL_ADLARI = {"en": "İngilizce", "de": "Almanca", "tr": "Türkçe"}

# Ses
SES_SAGLAYICI = "edge"          # "edge" (ücretsiz) | "elevenlabs" (doğrudan) | "ai33" (ai33.pro / OpenSpeaker) | "genaipro" (genaipro.io Labs) | "chatterbox" (yerel)
SES = "de-DE-ConradNeural"       # edge; sesin dili projenin diline uymazsa EDGE_SES_DIL'deki varsayılan kullanılır
EDGE_SES_DIL = {"en": "en-US-AndrewNeural", "de": "de-DE-ConradNeural", "tr": "tr-TR-AhmetNeural"}
SES_HIZ, SES_PERDE = "+6%", "-6Hz"
# ElevenLabs: anahtar ELEVENLABS_API_KEY ortam değişkeninden okunur (dosyaya yazmayın).
ELEVEN_SES_ID = None             # ya da ELEVENLABS_VOICE_ID ortam değişkeni
ELEVEN_MODEL = "eleven_multilingual_v2"
ELEVEN_DIL = None                # None = projenin dili (language_code)
ELEVEN_AYAR = (("stability", 0.5), ("similarity_boost", 0.8), ("style", 0.15), ("use_speaker_boost", True))
TTS_PARALEL = 3                  # ElevenLabs planınızın eşzamanlı istek sınırını aşmayın
# ai33.pro: anahtar Kimlik Bilgisi Yöneticisi'nde (ya da AI33_API_KEY). Ses kimliği önekli: elevenlabs_<id> vb.
AI33_SES_ID = None              # dile özel kimlik yoksa kullanılan ses
# Dile göre ses kimliği (proje.json → dil). Panelde girilen kimlik o anki VIDEO_DIL'in kaydına yazılır.
AI33_SES_DIL = {}                # dil → ses kimliği (önekli: elevenlabs_<id>); panelden girilir
AI33_HIZ = 1.0                   # 0.5–1.5
AI33_MODEL = "eleven_v4"   # ai33 model_id (v1/models listesinde; 2026-10-29 kullanıcı kararıyla v2 → v4). Gönderilmezse sağlayıcı varsayılanı.
AI33_PARALEL = 8                 # aynı anda gönderilen sahne sayısı (ai33 kotası: 100 ani, 50/sn yenilenir)
AI33_TEK_ISTEK = True            # senaryonun tamamı tek istekte seslendirilir; sahneler sesten ayrılır (doğal duraklamalar)
AI33_AZAMI_KARAKTER = 1_000_000  # tek istek sınırı (ai33 v3; 1.000.001 → 413 text_too_long; 29.110 karakter tek istekte 59 sn); aşılırsa paragraf (sahne) sınırından bölünür
# GenAIPro Labs (genaipro.io; kullanıcı kararı 2026-11-01): anahtar GENAIPRO_API_KEY ortam değişkeninde ya da Kimlik
# Bilgisi Yöneticisi'nde. Ses kimliği öneksiz ElevenLabs kimliği. Ayarlar kullanıcının kanallarında ortak (belge).
GENAIPRO_SES_ID = None
GENAIPRO_SES_DIL = {}            # dil → öneksiz ElevenLabs ses kimliği; panelden girilir
GENAIPRO_MODEL = "eleven_v4"
GENAIPRO_AYAR = {"stability": 0.5, "similarity": 0.75, "style": 0, "speed": 1, "use_speaker_boost": True}
GENAIPRO_PARALEL = 4
GENAIPRO_AZAMI_KARAKTER = 20_000   # tam metin grubu (18.580 karakter tek görevde denenmiş; atlanan cümle riski uzunlukla artar)
# Chatterbox (yerel, ücretsiz; kurulum 2026-11-16): kullanıcının Masaüstü\tts klasöründeki motor (kendi .venv'i, AMD
# ROCm). EN = Turbo, diğer diller = Multilingual. speak.py her çağrıda modeli yükler (~20–60 sn), bu yüzden tam metin
# yolundan büyük gruplar hâlinde çağrılır. GPU tek: diğer YouTube Pipeline ile ortak kilit dosyası (tts\.ytp-kilit).
CHATTERBOX_DIZIN = str(Path.home() / "Desktop" / "tts")
CHATTERBOX_SES_DIL = {"en": "erkek_tok", "es": "erkek_es"}   # dil → voices/<ad>.wav (ya da klonlanacak .wav yolu)
CHATTERBOX_AYAR = {}               # speak.py bayrakları: temperature, exaggeration, cfg (boş = speak.py varsayılanı)
CHATTERBOX_AZAMI_KARAKTER = 20_000
# Tam metin seslendirmesinde kelime zamanları: çok dilli faster-whisper (yedek: hece yöntemi, hat/hizalama.py)
HIZALAMA_MODELI = "small"        # "small" | "medium"
HIZALAMA_CIHAZ = "cpu"           # "cpu" | "cuda" (cuDNN kuruluysa)

# Zamanlama (sn)
PAD_ONCE, PAD_SONRA = 0.25, 0.25
DOSYA_SURE = 3.6                # açılış dosya etiketi (sessizse); harfler ~2 sn'de oturur
MUHUR_SURE = 3.4                # kapanış mührü (PAID) — sonraki kayıt yoksa
MUHUR_SONRAKI_SURE = 5.4        # mühür + harflerin sonraki kayda dönüşü (2,3. sn'de başlar, ~2 sn'de oturur)
BASLIK_SURE, SON_SURE, GECIS = 2.8, 8.0, 0.4   # SON_SURE 3.0 → 8.0 (2026-11-11, V9 denetimi: künye kartı okunmuyordu, YouTube bitiş ekranına süre)
# Referans karşılaştırması (2026-10-26, referans_notlari/karsilastirma_*.md): kesme kelimeden önce gelir, zoom
# plan süresinden bağımsız sabit hızdadır, planlar 1 sn altından 15 sn üstüne kadar değişir.
KESME_ONCE = 0.15               # arşiv kesmesi ipucu kelimesinden bu kadar önce
# Çözülme (2026-11-04, referans Qb3h9aacNC0: 158 çözülme + 133 kesme): arşiv sahnesinde cümle sonuna düşen geçiş
# kesme yerine COZULME sn'lik çapraz çözülmedir (kesme anının ortasında). Cümle içi geçiş, sayım montajı, 2 sn'den
# kısa plan ve kart planına geçiş kesme kalır. Medyada `"gecis": "kesme" | "cozulme"` kararı zorlar.
COZULME_ACIK = True
COZULME = 0.6
COZULME_DURAKLAMA = 0.5        # sn: noktalama olmasa da bu kadar duraklamaya düşen geçiş de çözülme
# Plan ritmi (kullanıcı kararı 2026-10-27). Montaj dışında en kısa plan türe göre; 1 sn altı yalnız `"sayim": true`
# sahnede (liste/sayım montajı). Senaryo aşaması ihlalleri raporlar (zaman.ritim_denetimi); render'da güvenlik ağı
# kurala uymayan kesmeyi düşürür, önceki plan sürer (zaman.planlar).
PLAN_EN_KISA_KLIP = 1.2         # montaj dışı hareketli film planı
PLAN_EN_KISA_FOTO = 1.5         # montaj dışı fotoğraf planı; sahnenin son planı da sahne bitmeden bu kadar kalır
PLAN_EN_KISA_MONTAJ = 0.6       # sayım montajında iki kesme arası en az
KISA_PLAN, KISA_ART_ARDA_AZAMI = 2.0, 2     # montaj dışında 2 sn'den kısa en çok 2 plan art arda
SAYIM_PATLAMA_AZAMI, SAYIM_SONRASI_EN_AZ = 6, 3.0   # montaj patlaması en çok 6 kısa plan, ardından ≥3 sn'lik plan
ILK_DAKIKA_KESME = (14, 16)     # ilk 60 sn'deki kesme sayısı hedefi (referans ~14–15)
# Fotoğraf zoomu yalnız tam kadraj fotoğrafta, çok yavaş (kullanıcı kararı 2026-10-30; önce %1,2/sn). Kart ve pano durağan.
ZOOM_HIZ, ZOOM_AZAMI = 0.006, 1.22   # saniyede %0,6, en çok %22
TAM_KADRAJ_ORAN = 1.3           # en/boy bu orandan küçük fotoğraf kırpılmaz: koyu kâğıt zeminde kart olarak gösterilir
DEGISIM_AZAMI = 5.0             # ekranda en geç bu kadar sn'de bir değişim (kesme, yazı, kart; hareketli film sayılmaz)
TEKRAR_ARALIK = 30.0            # aynı görsel bu kadar sn içinde yeniden gelirse uyarı (anlatım gerektiriyorsa serbest)
# Künye plakası (referans ölçümü 2026-10-30: plandan 0–1,4 sn sonra gelir, plan sonuna kadar kalır; film/atmosfer
# planlarının çoğunda yok). Hedef: yazılı kare %70–80 (referans %74).
KUNYE_GECIKME = 1.4             # sn: plan başından sonra (referans medyanı 1,41)
KUNYE_EN_KISA = 3.0             # sn: bundan kısa fotoğraf planında plaka yok
KUNYE_EN_KISA_KLIP = 4.0        # sn: hareketli filmde
YAZILI_KARE_HEDEF = (70, 80)    # % (uretim.yazi_orani)

# Görsel kimlik (2026-10-30): anlatı yazıları tek serif aile (OFL lisanslı, hat/fontlar/OFL_*.txt), grafik/harita
# etiketleri dar sans, vurgu rengi bize özgü. Kullanıcı iki seçenekten birini seçer.
KIMLIKLER = {
    "A": dict(ad="Garamond · mühür kırmızısı", serif="EBGaramond[wght].ttf", italik="EBGaramond-Italic[wght].ttf",
              ince=500, kalin=650, vurgu=(124, 31, 36), vurgu_yazi=(245, 237, 224)),
    "B": dict(ad="Baskerville · eski altın", serif="LibreBaskerville[wght].ttf",
              italik="LibreBaskerville-Italic[wght].ttf", ince=400, kalin=700, vurgu=(178, 138, 66),
              vurgu_yazi=(24, 20, 15)),
    # Yeni kanalın görünüm seçenekleri (2026-11-16). İsteğe bağlı alanlar (motor/sahneler.py): harita (parşömen paleti),
    # ton (siyah-beyaz fotoğraf tonu: gölge/ışık/gama), denge (renkli görsel çarpanı), koyu/krem (zemin dokusu çarpanı).
    "C": dict(ad="Lora · petrol mavisi · fildişi atlas · gümüş ton", serif="Lora[wght].ttf",
              italik="Lora-Italic[wght].ttf", ince=400, kalin=700, vurgu=(32, 104, 114), vurgu_yazi=(240, 236, 226),
              harita=dict(kara=(228, 222, 204), kabartma=(158, 152, 134), deniz_kiyi=(156, 178, 186),
                          deniz_acik=(106, 134, 150), kiyi_cizgi=(58, 62, 66), bolge=(60, 130, 140), rota=(24, 64, 74)),
              ton=dict(golge=(14, 15, 17), isik=(236, 236, 232), gama=(1.0, 1.0, 1.0)), denge=(0.95, 0.97, 1.0),
              koyu=(0.92, 0.98, 1.08), krem=(0.98, 0.98, 0.94),
              grafik=dict(taban=(10, 13, 16), artis=(24, 31, 40), izgara=(235, 245, 255)),
              # 2026-11-17 kullanıcı seçimi (açılış etiketi zemin denemesi "D"): gri gürültü yerine petrol
              koyu_zemin=dict(ic=(22, 58, 64), dis=(6, 16, 19), gren=3.5),
              harita_zemin_ton=((8, 22, 26), (36, 62, 66)), varsayilan_zemin="harita",
              # 2026-11-17 kullanıcı seçimi (Motion Stil Atlası uyarlaması): açılış dosya etiketi (06 split-flap, Lora Bold),
              # bölüm kartı İsviçre ızgarası (03), harita topografya dili (15: kesikli rota, italik yer adı, koordinat)
              acilis="dosya", kapanis="muhur", cta="secim", anlatici="we", bolum_adi="kalem", baslik_duzen="izgara", harita_topo=True),
    "D": dict(ad="Crimson Pro · kiremit · kum atlas · koyu kahve ton", serif="CrimsonPro[wght].ttf",
              italik="CrimsonPro-Italic[wght].ttf", ince=500, kalin=700, vurgu=(174, 78, 46), vurgu_yazi=(246, 238, 226),
              harita=dict(kara=(226, 208, 180), kabartma=(160, 128, 96), deniz_kiyi=(140, 160, 166),
                          deniz_acik=(86, 106, 118), kiyi_cizgi=(90, 60, 42), bolge=(174, 78, 46), rota=(96, 34, 20)),
              ton=dict(golge=(20, 12, 8), isik=(238, 222, 198), gama=(1.0, 1.06, 1.18)), denge=(0.99, 0.93, 0.82),
              koyu=(1.0, 0.97, 0.94)),
    "E": dict(ad="Cormorant · orman yeşili · adaçayı atlas · sert gümüş ton", serif="Cormorant[wght].ttf",
              italik="Cormorant-Italic[wght].ttf", ince=500, kalin=700, vurgu=(44, 98, 68), vurgu_yazi=(240, 236, 224),
              harita=dict(kara=(214, 214, 196), kabartma=(142, 146, 124), deniz_kiyi=(172, 186, 190),
                          deniz_acik=(122, 142, 152), kiyi_cizgi=(50, 58, 50), bolge=(150, 92, 48), rota=(36, 78, 52)),
              ton=dict(golge=(8, 9, 8), isik=(242, 242, 236), gama=(1.12, 1.1, 1.1)), denge=(0.96, 0.98, 0.96),
              koyu=(0.86, 1.0, 0.9), krem=(0.97, 0.97, 0.9),
              grafik=dict(taban=(10, 14, 11), artis=(22, 33, 26), izgara=(240, 250, 240))),
}
KIMLIK = "B"                    # kurucu kanalın seçimi 2026-10-30 (Baskerville + eski altın). Bu kurulumda
                                # ayarlar_kullanici.json → "C" (kullanıcı seçimi 2026-11-16, Lora + petrol mavisi)

# Stil hedefleri (stil_rehberi.md'den)
HEDEF_PLAN_SURESI = 4.8         # arşiv sahnesinde plan başına hedef süre; uzun anlatım birden çok plana bölünür
# Anlatım hızı (kelime/dk) dile göre. Türkçe: İngilizce referans 165–185 ≈ aynı hece hızı.
# Almanca: GEÇİCİ tahmin — Almanca referans kanallar analiz edilince ölçülen değerle değiştirilecek.
# İngilizce: referans kanalın kendi ölçümü (stil_rehberi.md, Markets of the Past 165–185).
HEDEF_WPM_DIL = {"en": (165, 185), "tr": (115, 135), "de": (130, 150)}
HEDEF_WPM_OLCULDU = {"en": True, "tr": True, "de": False}
HEDEF_WPM = HEDEF_WPM_DIL["tr"]   # geriye dönük; yeni kod hedef_wpm(dil) kullanır


def hedef_wpm(dil):
    return HEDEF_WPM_DIL.get(dil, HEDEF_WPM_DIL["tr"])


def ai33_ses_kimligi(dil):
    return AI33_SES_DIL.get(dil) or AI33_SES_ID


def genaipro_ses_kimligi(dil):
    return GENAIPRO_SES_DIL.get(dil) or GENAIPRO_SES_ID


def disa_aktar_klasoru(dil):
    return DISA_AKTAR_KLASORU_DIL.get(dil) or DISA_AKTAR_KLASORU

# Kaynaklar
KAYNAK_SIRASI = {"klip": ["nara", "internet_archive", "commons"], "foto": ["commons", "internet_archive", "nara"]}
ADAY_SAYISI = {"klip": 4, "foto": 6}
IZIN_ND = False                 # CC "türetilemez" (ND) lisanslarını kabul etme
# Lisans şartı (kullanıcı kararı, 2026-10-25): False → kamu malı/CC şartı aranmaz, ~100 yıllık arşiv görüntüsü serbest.
# Yasak kaynaklar (YouTube, Pathé, Wochenschau/RG 242, renklendirilmiş) ve LOGO/FİLİGRANLI görüntüler her durumda elenir.
LISANS_KATI = False
# Renk (2026-10-30): renkli görsel soluk/sıcak renkte kalır, siyah-beyaz görsel sıcak tona çevrilir (motor/sahneler.py → ton).
# True yapılırsa renkli kaynak da tek renge çevrilir (2026-10-30'a kadarki davranış).
RENKLI_KLIPLER_SIYAH_BEYAZ = False
# Büyütme: kütüphaneye inen fotoğrafın kısa kenarı ESRGAN_ESIK'ten küçükse Real-ESRGAN (fotoğraf modeli x4plus,
# ncnn-vulkan, GPU) ile 4 kat büyütülür, sonra uzun kenar 2400'e indirilir. Hibrit AMD+NVIDIA dizüstünde AMD'nin
# Vulkan katmanı aygıt listesini bozuyor → çalıştırırken DISABLE_LAYER_AMD_SWITCHABLE_GRAPHICS_1=1.
ESRGAN_EXE = HAT.parent / "araclar" / "realesrgan" / "realesrgan-ncnn-vulkan.exe"
ESRGAN_MODEL, ESRGAN_GPU, ESRGAN_ESIK = "realesrgan-x4plus", 0, 1080
ESRGAN_YUZ_PX, ESRGAN_YUZ_ORAN = 90, 0.35   # orijinalde 90 px'ten dar yüzlerde yalnız %35 ESRGAN (mumsu görünüm)

# Render
ISCI = None                     # None = çekirdek sayısı - 1
KODLAYICI = "nvenc"             # "nvenc" (NVIDIA GPU, hızlı) | "x264" (işlemci)
PLAN_ONBELLEK_GB = 20           # tüm projelerin plan önbelleği (hazir/parca_onbellek) en çok; en eski kullanılan önce silinir
NVENC_OTURUM = 7               # son render'da işçiler doğrudan NVENC'le kodlar; işçi sayısı en çok bu (GeForce sürücüsü
                                # eşzamanlı oturumu sınırlar: GTX 1650 Ti / 555.85'te 8, biri yedek). 0 = eski yol (ara x264)
# Son render kodlama (1080p25, H.264, film greni yüksek bit hızı ister; YouTube 1080p için yeterli tavan)
NVENC_CQ = 23                   # NVENC sabit kalite: düşük = daha iyi/büyük dosya
X264_CRF = 21                   # NVENC yoksa x264 (preset medium, tune grain)
VIDEO_MAXRATE, VIDEO_BUFSIZE = "16M", "32M"
SES_KODEK, SES_BITHIZI, SES_ORNEKLEME = "aac", "192k", 48000
SES_LUFS, SES_TRUE_PEAK, SES_LRA = -14.0, -1.0, 11   # EBU R128 iki geçişli normalizasyon (önceden −16 LUFS / −1,5 dBTP)
SES_KODLAMA_PAYI = 0.7          # dB: AAC kodlaması gerçek tepeyi ~0,4 dB yükseltir; loudnorm TP = SES_TRUE_PEAK − pay
                                # (2026-10-25 ölçümü: TP −1,0 → kodlama sonrası −0,6; −1,5 → −1,2; −2,0 → −1,6)
ONIZLEME_CRF = 28               # önizleme: x264 veryfast
# Müzik (2026-10-30): dosya verilirse o (döngülü), yoksa sentez yatak. Her ikisine high-pass, konuşma altında ducking,
# bölüm geçişinde (flas) ve `"muzik_sus": true` sahnede sessizlik. Proje kendi dosyasını proje.json → muzik ile seçer.
MUZIK_ACIK = True               # 2026-10-30 – 11-04 kapalıydı; kullanıcı kararıyla (2026-11-04, referans Qb3h9aacNC0:
                                # müzik yatağı hiç susmuyor) açıldı. Ses efektleri (gümbürtü, kart sesi) ayrı: SES_EFEKT_ACIK
SES_EFEKT_ACIK = False
# Müzik dosyası ya da sıralı çalma listesi (parçalar 3 sn çapraz geçişle art arda, liste bitince baştan). Kevin MacLeod
# (incompetech.com), CC BY 3.0 — Wikimedia Commons'tan indirildi 2026-11-04; künye kutuphane/muzik/muzik.json.
MUZIK_KLASORU = HAT.parent / "kutuphane" / "muzik"
MUZIK_DOSYASI = [str(MUZIK_KLASORU / ad) for ad in (
    "Lightless Dawn (ISRC USUAN1100655).mp3", "Long Note Four (ISRC USUAN1100467).mp3",
    "Cryptic Sorrow (ISRC USUAN1100276).mp3", "Long Note Two (ISRC USUAN1100420).mp3")]
MUZIK_HIGHPASS = 100            # Hz
MUZIK_DUZEY = -18.0             # dB: konuşma yokken müzik, anlatımın RMS'ine göre
MUZIK_DUCK = 9.0                # dB: konuşma altında ek kısma
MUZIK_ATAK, MUZIK_BIRAKMA = 0.08, 0.6   # sn: kısma hızı / geri gelme hızı

# Eskitme efektleri (motor/render.py → film()). 1.0 = hattın ilk ayarı; panelden 0–1.5 arası ayarlanır.
# Uygulanan güç = EFEKT_GENEL × efektin kendi çarpanı.
EFEKT_GENEL = 1.0
EFEKT_GREN = 1.0                # film greni (±12,8/255 ortalama sapma, 640x360 desen büyütülür)
EFEKT_VINYET = 1.0              # köşe kararması (köşede %62)
EFEKT_TITREME = 1.0             # parlaklık titremesi (±%3,5)
EFEKT_TOZ = 1.0                 # toz zerreleri (karelerin %35'inde 1–3 zerre)
EFEKT_CIZIK = 1.0               # dikey çizik (karelerin %4'ünde)

# ------------------------------------------------------------------ kullanıcı ayarları (panelden düzenlenir)
# Gizli olmayan tercihler ayarlar_kullanici.json'da; API anahtarı Windows Kimlik Bilgisi Yöneticisi'nde (keyring).
import json as _json

KULLANICI_AYAR = HAT.parent / "ayarlar_kullanici.json"
# Dışa aktarma (hat/disa_aktar.py): final onaylanınca bitmiş video buraya V<n>/video<n>.mp4 + m<n>.txt olarak kopyalanır.
DISA_AKTAR_KLASORU_DIL = {"en": str(Path.home() / "Videos" / "VideoHatti" / "EN"),
                          "de": str(Path.home() / "Videos" / "VideoHatti" / "DE")}
DISA_AKTAR_KLASORU = DISA_AKTAR_KLASORU_DIL["en"]    # dile özel klasör yoksa
DUZENLENEBILIR = ["VIDEO_DIL", "DISA_AKTAR_KLASORU", "DISA_AKTAR_KLASORU_DIL", "AI33_SES_DIL", "SES_SAGLAYICI", "SES", "SES_HIZ", "SES_PERDE", "ELEVEN_SES_ID", "ELEVEN_MODEL", "ELEVEN_DIL",
                  "TTS_PARALEL", "AI33_SES_ID", "AI33_HIZ", "AI33_MODEL", "AI33_PARALEL",
                  "GENAIPRO_SES_ID", "GENAIPRO_SES_DIL", "GENAIPRO_MODEL", "GENAIPRO_AYAR", "GENAIPRO_PARALEL", "CHATTERBOX_DIZIN", "CHATTERBOX_SES_DIL", "CHATTERBOX_AYAR", "HIZALAMA_MODELI", "IZIN_ND", "LISANS_KATI", "ISCI", "KODLAYICI",
                  "EFEKT_GENEL", "EFEKT_GREN", "EFEKT_VINYET", "EFEKT_TITREME", "EFEKT_TOZ", "EFEKT_CIZIK", "KIMLIK",
                  "MUZIK_DOSYASI", "MUZIK_ACIK", "HARITA_STIL", "COZULME_ACIK"]
if KULLANICI_AYAR.exists():
    for _k, _v in _json.loads(KULLANICI_AYAR.read_text("utf-8")).items():
        if _k in DUZENLENEBILIR:
            globals()[_k] = _v
if _os.environ.get("HAT_KIMLIK") in KIMLIKLER:      # deneme render'ı: işçiler kimliği ortamdan devralır
    KIMLIK = _os.environ["HAT_KIMLIK"]
