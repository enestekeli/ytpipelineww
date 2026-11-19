# Ortak medya kütüphanesi: indirilen görsel/klipler lisans ve kaynak bilgisiyle birikir, sonraki videolarda tekrar kullanılır.
import hashlib, io, json, os, re, subprocess, threading, time

import numpy as np
from contextlib import contextmanager, nullcontext
from pathlib import Path

from PIL import Image, ImageOps

from kaynaklar import ag, commons, internet_archive

KOK = Path(__file__).resolve().parent.parent / "kutuphane"
INDEKS = KOK / "index.json"


def _yukle():
    # Windows'ta başka süreç (arka plan ön indirmesi) indeksi os.replace ile yazarken okuma anlık PermissionError
    # verir: kısa beklemeyle yeniden dene
    for deneme in range(40):
        try:
            return json.loads(INDEKS.read_text("utf-8")) if INDEKS.exists() else {}
        except PermissionError:
            if deneme == 39:
                raise
            time.sleep(0.05)


_kilit = threading.RLock()     # indeks oku-değiştir-yaz işlemleri iş parçacıkları arasında sıralı
_klip_kilitleri = {}


def _klip_kilidi(kid):
    with _kilit:
        return _klip_kilitleri.setdefault(kid, threading.Lock())
KILIT = KOK / "index.kilit"   # … ve süreçler arasında (arka plan ön indirmesi + önizleme aynı anda yazabilir)


@contextmanager
def _dosya_kilidi(zaman_asimi=180):
    bas = time.time()
    while True:
        try:
            fd = os.open(KILIT, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                if time.time() - KILIT.stat().st_mtime > 60:       # çöken sürecin bıraktığı kilit
                    KILIT.unlink(missing_ok=True); continue
            except FileNotFoundError:
                continue
            if time.time() - bas > zaman_asimi:
                raise RuntimeError("kütüphane kilidi alınamadı")
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd); KILIT.unlink(missing_ok=True)


def _kaydet(ix):
    KOK.mkdir(parents=True, exist_ok=True)
    tmp = INDEKS.with_suffix(f".{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(ix, ensure_ascii=False, indent=1), "utf-8")
    for _ in range(20):            # OneDrive/antivirüs dosyayı anlık kilitleyebiliyor
        try:
            tmp.replace(INDEKS); return
        except PermissionError:
            time.sleep(0.25)
    tmp.replace(INDEKS)


def kimlik_uret(aday, ek=""):
    h = hashlib.sha1(f"{aday['kaynak']}|{aday['kimlik']}|{ek}".encode()).hexdigest()[:10]
    return f"{aday['kaynak'].split('-')[0][:3]}_{h}"


# Her başlıkta geçen arşiv/biçim sözcükleri eşleşme sayılmaz (yoksa her yuvaya aynı kütüphane görselleri gelir).
GENEL_KELIME = {"bundesarchiv", "bild", "jpg", "jpeg", "png", "tif", "file", "foto", "photo", "the", "and", "von", "der",
                "die", "das", "und", "berlin", "film", "commons"}


def kelimeler(s):
    return {w for w in re.findall(r"[a-zçğıöşüäß0-9]{3,}", (s or "").lower())} - GENEL_KELIME


def ara(sorgu, tur, adet=4):
    """Kütüphanede daha önce indirilmiş eşleşen medya (etiket + başlık örtüşmesi)."""
    hedef = kelimeler(sorgu)
    # Tek ortak kelime ("station", "palace", "1914") ilgisiz öğeleri aday yapıyordu (2026-11-07, Osmanlı videosu:
    # Japon generalleri Abdülhamid yuvasına). Sorgu kelimelerinin en az yarısı ve en az bir sayı dışı kelime eşleşmeli.
    esik = max(1, -(-len(hedef) // 2))
    puanli = []
    for k, e in _yukle().items():
        if e["tur"] != tur or not Path(KOK / e["dosya"]).exists():
            continue
        ortak = hedef & (kelimeler(" ".join(e.get("etiketler", []))) | kelimeler(e.get("baslik")))
        p = len(ortak)
        if p >= esik and any(not w.isdigit() for w in ortak):
            puanli.append((p, k, e))
    puanli.sort(key=lambda x: -x[0])
    return [dict(e, kutuphane_id=k, kaynak_ham=e["kaynak"]) for _, k, e in puanli[:adet]]


def getir(kid):
    e = _yukle().get(kid)
    if not e:
        raise KeyError(f"kütüphanede yok: {kid}")
    return dict(e, yol=str(KOK / e["dosya"]))


def _kayit(kid, aday, dosya, etiket, **ek):
    with _kilit, _dosya_kilidi():
        return _kayit_kilitli(kid, aday, dosya, etiket, **ek)


def _kayit_kilitli(kid, aday, dosya, etiket, **ek):
    ix = _yukle()
    eski = ix.get(kid)
    e = dict(eski or {})
    e.update({k: aday.get(k) for k in ("kaynak", "kimlik", "baslik", "sayfa", "lisans", "yazar", "aciklama", "yil")})
    e.update(tur=aday["tur"], dosya=dosya, kaynak_dosya=aday.get("dosya"), indirildi=time.strftime("%Y-%m-%d"), **ek)
    e["etiketler"] = sorted(set(e.get("etiketler", [])) | ({etiket} if etiket else set()))
    if eski and dict(e, indirildi=eski.get("indirildi")) == eski:
        return kid                  # değişen bir şey yok (yeniden kullanım): ~900 KB'lık indeksi yeniden yazma
    ix[kid] = e
    _kaydet(ix)
    return kid


def kenar_seridi_kirp(im):
    """Arşiv künye şeridini (ör. Bundesarchiv'in alt/yan kenardaki beyaz "Bundesarchiv, Bild …" bandı) keser.
    Kenardan içeri doğru satır/sütun medyanı çok açık (≥225) ya da çok koyu (≤22) olan düz bandı bulur; bant görüntünün
    %1,5–15'i kadarsa ve hemen içerisi belirgin biçimde farklıysa (fotoğrafın kendisi) bant kırpılır. Üst kenara
    dokunulmaz (açık gökyüzü bant sanılmasın). Dönüş: (görüntü, kırpılan kenarlar)."""
    import numpy as np
    g = np.asarray(im.convert("L"), dtype=np.int16)
    h, w = g.shape
    kesik, kutu = [], [0, 0, w, h]
    for kenar in ("alt", "sol", "sag"):
        cizgiler = (g[::-1] if kenar == "alt" else g.T if kenar == "sol" else g.T[::-1])
        uzun = h if kenar == "alt" else w
        med = np.median(cizgiler, axis=1)
        tip = "acik" if med[0] >= 225 else "koyu" if med[0] <= 22 else None
        if not tip:
            continue
        beyaz = (cizgiler >= 238).mean(axis=1) if tip == "acik" else None

        def bant(esik):
            n = 0
            while n < len(med) and (med[n] >= esik if tip == "acik" else med[n] <= esik):
                n += 1
            return n if 0.015 * uzun <= n <= 0.15 * uzun and n + 8 < len(med) else 0

        n = bant(225 if tip == "acik" else 22)
        if n and tip == "koyu" and float(np.median(med[n:n + 6])) < 45:
            n = 0                                     # içerisi de aynı tonda: şerit değil, fotoğrafın parçası
        elif n and tip == "acik" and float(np.median(med[n:n + 6])) > 200:
            # içerisi de açık (soluk sokak/kâğıt): şerit saf beyazdır (≥238), fotoğraf değildir → beyaz oranına bak
            if not (np.median(beyaz[:n]) >= 0.8 and np.median(beyaz[n + 2:n + 8]) <= 0.25):
                n = 0
        if not n and tip == "acik":
            # aşırı açık fotoğraf (içerisi ~235): şeridi kâğıt beyazıyla (medyan ≥250) ayır
            n = bant(250)
            if n and not (np.median(beyaz[:n]) >= 0.8 and np.median(med[n + 2:n + 8]) <= 245
                          and np.median(beyaz[n + 2:n + 8]) <= 0.6):
                n = 0
        if not n:
            continue
        pay = n + max(2, int(0.004 * uzun))
        if kenar == "alt": kutu[3] = h - pay
        elif kenar == "sol": kutu[0] = pay
        else: kutu[2] = w - pay
        kesik.append(kenar)
    return (im.crop(tuple(kutu)) if kesik else im), kesik


_esrgan_kilit = threading.Lock()


def buyut(im):
    """Kısa kenarı ESRGAN_ESIK'ten küçük fotoğrafı Real-ESRGAN (x4plus) ile 4 kat büyütür. Dönüş: (görüntü, model|None)."""
    import os, tempfile
    import ayarlar as A
    if min(im.size) >= A.ESRGAN_ESIK or not A.ESRGAN_EXE.exists():
        return im, None
    with tempfile.TemporaryDirectory() as td, _esrgan_kilit:      # GPU tek iş: aynı anda bir büyütme
        gir, cik = Path(td) / "g.png", Path(td) / "c.png"
        im.save(gir)
        r = subprocess.run([str(A.ESRGAN_EXE), "-i", str(gir), "-o", str(cik), "-n", A.ESRGAN_MODEL, "-s", "4",
                            "-g", str(A.ESRGAN_GPU)], capture_output=True, cwd=A.ESRGAN_EXE.parent,
                           env=dict(os.environ, DISABLE_LAYER_AMD_SWITCHABLE_GRAPHICS_1="1"))
        if r.returncode or not cik.exists():
            print(f"  ! Real-ESRGAN çalışmadı ({r.returncode}); görsel büyütülmeden kullanılıyor")
            return im, None
        es = Image.open(cik).convert("RGB")
    return _kucuk_yuz_harmanla(im, es), A.ESRGAN_MODEL


def _kucuk_yuz_harmanla(orj, es):
    """Real-ESRGAN küçük/bulanık yüzleri mumsu, boyanmış gibi yapar (2026-10-26 testi). Orijinalde ESRGAN_YUZ_PX'ten dar
    yüzlerin çevresinde ESRGAN çıktısı Lanczos büyütmeyle (ESRGAN_YUZ_ORAN kadar ESRGAN) yumuşak maskeyle harmanlanır."""
    import ayarlar as A
    from PIL import ImageDraw, ImageFilter
    from motor import yuz
    kucukler = [k for k in yuz.tespit(orj) if k[2] * orj.width < A.ESRGAN_YUZ_PX]
    if not kucukler:
        return es
    W, H = es.size
    maske = Image.new("L", (W, H), 0); d = ImageDraw.Draw(maske)
    for x, y, w, h in kucukler:                       # yüz + saç/omuz payı
        d.ellipse(((x - w * .45) * W, (y - h * .5) * H, (x + w * 1.45) * W, (y + h * 1.4) * H),
                  fill=round(255 * (1 - A.ESRGAN_YUZ_ORAN)))
    maske = maske.filter(ImageFilter.GaussianBlur(max(4, W / 200)))
    return Image.composite(orj.resize((W, H), Image.LANCZOS), es, maske)


def _commons_al(url, genislik, sabirli=False):
    """Commons fotoğrafı: önce orijinal (gerçek ayrıntı; büyütme bunun üzerinde yapılır). Orijinal sunucusu IP'yi
    sıkı sınırlıyor (art arda isteklerde 429, Retry-After 600). sabirli=False: uzun cezadaysa 1920 px standart küçük
    resme (yoksa 1280) düşer. sabirli=True (arka plan ön indirmesi): cezayı bekler, orijinali alır.
    Dönüş: (görüntü, orijinal mi)."""
    if sabirli and (genislik or 0) <= 4000:
        try:
            return Image.open(io.BytesIO(ag.al(commons.orijinal_url(url), 5, timeout=180).content)), True
        except RuntimeError:
            pass
    elif (genislik or 0) <= 4000 and ag._grup("commons-orijinal")["ceza"] - time.time() < 30:
        try:
            return Image.open(io.BytesIO(ag.al(commons.orijinal_url(url), 2, timeout=120).content)), True
        except RuntimeError:
            pass
    for w, deneme in ((1920, 3), (1280, 6)):
        if w == 1920 and ag._grup("commons-buyuk")["ceza"] - time.time() > 30:
            continue                          # 1920 üretimi uzun cezada: beklemeden 1280'e geç
        try:
            im = Image.open(io.BytesIO(ag.al(commons.indirme_url(url, w), deneme, timeout=120).content))
            # orijinalden küçük ya da eşit standart boyut gerçek ayrıntıdır; büyüğü sunucunun büyütmesidir (sahte)
            return im, bool(genislik) and w <= int(genislik)
        except RuntimeError:
            if w == 1280: raise


def foto_hazir_mi(aday):
    """Kütüphanede son haliyle (orijinalden, gerekiyorsa büyütülmüş) duruyor mu?"""
    kid = kimlik_uret(aday)
    e = _yukle().get(kid, {})
    return (KOK / "gorseller" / f"{kid}.jpg").exists() and "kaynak_boyut" in e and         (aday["kaynak"] != "commons" or bool(e.get("orijinal"))) and         (not str(aday.get("baslik", "")).lower().endswith(".png") or bool(e.get("alfa_duz")))


def _alfa_duz(im):
    """Saydamlığı olan görüntüyü (RGBA, LA, saydam renkli P) beyaz zemine harmanlar. Doğrudan RGB'ye çevirmek saydam
    piksellerin gizli rengini açığa çıkarıyordu (çervonets PNG'sinde hardal/beyaz yamalar, banknotta siyah dolgu)."""
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        zemin = Image.new("RGBA", im.size, (255, 255, 255, 255))
        zemin.alpha_composite(im)
        return zemin.convert("RGB")
    return im


def foto_indir(aday, etiket="", sabirli=False):
    """Kütüphaneye fotoğraf: orijinal → künye şeridi kesimi → (küçükse) Real-ESRGAN → uzun kenar ≤2400.
    Eski kayıtlar (kaynak boyutu yazılmamış, ya da Commons'tan orijinal yerine küçük resim gelmiş) yeniden işlenir.
    sabirli: Commons orijinali için sunucu cezasını bekle (arka plan ön indirmesi; hat/on_indir.py)."""
    kid = kimlik_uret(aday)
    hedef = KOK / "gorseller" / f"{kid}.jpg"
    e = _yukle().get(kid, {})
    yenile = hedef.exists() and ("kaynak_boyut" not in e or (aday["kaynak"] == "commons" and not e.get("orijinal"))
                                 # saydam PNG düz zemine harmanlanmadan kaydedilmişti (2026-11-10, V8 çervonets): bir kez
                                 or (str(aday.get("baslik", "")).lower().endswith(".png") and not e.get("alfa_duz")))
    if not hedef.exists() or yenile:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        url = aday.get("dosya")
        if not url and aday["kaynak"].endswith("archive"):
            url, _ = internet_archive.dosya_sec(aday["kimlik"], "foto")
        if aday["kaynak"] == "commons":
            im, orijinal = _commons_al(url, aday.get("genislik"), sabirli)
        else:
            im, orijinal = Image.open(io.BytesIO(ag.al(url, timeout=120).content)), True
        sure_indir = time.time() - t0                  # sunucu hız sınırı beklemeleri dahil
        im = ImageOps.exif_transpose(im)               # telefon fotoğrafı: EXIF yönü (yan dönmüş kayıt) uygulanır
        im = _alfa_duz(im)                             # saydam zemin (para, banknot PNG'si) beyaza harmanlanır
        im, _ = kenar_seridi_kirp(im.convert("RGB"))  # arşiv künye şeridi videoda görünmesin (logo/filigran kuralı)
        boyut = list(im.size)
        if yenile and not orijinal and e.get("kaynak_boyut"):
            return _kayit(kid, aday, f"gorseller/{kid}.jpg", etiket)    # orijinal yine alınamadı: eldekini koru
        t1 = time.time()
        im, model = buyut(im)
        sure_buyut = time.time() - t1                  # GPU kilidi beklemesi dahil
        im.thumbnail((2400, 2400), Image.LANCZOS)
        im.save(hedef, quality=93)
        return _kayit(kid, aday, f"gorseller/{kid}.jpg", etiket, kaynak_boyut=boyut, orijinal=orijinal, buyutme=model,
                      sure_indir=round(sure_indir, 2), sure_buyut=round(sure_buyut, 2), alfa_duz=True)
    return _kayit(kid, aday, f"gorseller/{kid}.jpg", etiket)


def klip_url(aday):
    if aday.get("dosya"):
        return aday["dosya"], aday.get("sure")
    if aday["kaynak"] in ("internet_archive", "nara-ia"):
        url, sure = internet_archive.dosya_sec(aday["kimlik"], "klip")
        aday["dosya"], aday["sure"] = url, sure
        return url, sure
    return None, None


def uzak_sure(url):
    try:
        with ag.sinirli(url):
            return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                  "-of", "csv=p=0", url], timeout=90, stderr=subprocess.DEVNULL))
    except Exception:
        return None


def _ia_kareleri(aday, hedef_klasor, n):
    """Archive'ın hazır küçük resimlerinden n kare: videoyu açmadan, tek küçük JPEG istekleriyle (çok daha hızlı)."""
    kucukler = internet_archive.kucuk_resimler(aday["kimlik"])
    if len(kucukler) < n:
        return []
    secilen = [kucukler[min(len(kucukler) - 1, int(len(kucukler) * (0.12 + 0.76 * i / max(1, n - 1))))] for i in range(n)]
    kareler = []
    for t, url in secilen:
        f = hedef_klasor / f"{kimlik_uret(aday)}_{t}.jpg"
        if not f.exists():
            try:
                f.write_bytes(ag.al(url, deneme=4).content)
            except Exception:
                continue
        kareler.append((float(t), f))
    return kareler


def klip_kareleri(aday, hedef_klasor, n=4):
    """Uzak videodan birkaç an (yüzde) için tek kare çeker; tüm dosyayı indirmeden aday sayfası yapmak için."""
    url, sure = klip_url(aday)
    if not url:
        return []
    sure = sure or uzak_sure(url)
    if not sure:
        return []
    aday["sure"] = sure
    if aday["kaynak"] in ("internet_archive", "nara-ia"):
        hazir = _ia_kareleri(aday, hedef_klasor, n)
        if hazir:
            return hazir
    kareler = []
    for i in range(n):
        t = sure * (0.12 + 0.76 * i / max(1, n - 1))
        f = hedef_klasor / f"{kimlik_uret(aday)}_{int(t)}.jpg"
        if not f.exists():
            with ag.sinirli(url):           # kaynak sunucunun eşzamanlılık sınırına uy
                try:
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.1f}", "-i", url, "-frames:v",
                                    "1", "-vf", "scale=320:-2", str(f)], timeout=120, stderr=subprocess.DEVNULL)
                except subprocess.TimeoutExpired:
                    pass
        if f.exists():
            kareler.append((round(t, 1), f))
    return kareler


def _ia_dosya_suresi(url):
    """archive.org/download/<kimlik>/<ad> için IA metadata'sındaki `length` (sn); yoksa None."""
    m = re.match(r"https?://archive\.org/download/([^/]+)/(.+)$", url)
    if not m:
        return None
    try:
        for f in internet_archive.metadata(m.group(1)).get("files", []):
            if f["name"] == m.group(2) and f.get("length"):
                return float(f["length"])
    except Exception:
        pass
    return None


YEREL_KAYNAK_SINIR = 1500 * 2**20      # bu boyuta kadar uzak MP4 bir kez bütünüyle indirilir


def _yerel_kaynak(url):
    """archive.org MP4'ünü kaynak_onbellek/'e bir kez bütünüyle indirir (kaldığı yerden devam ederek); yolu döner,
    dosya çok büyükse ya da inemezse None. ffmpeg uzak MP4'te ararken çok sayıda aralık bağlantısı açıyor ve önizlemenin
    paralel klip indirmesinde bunlar zaman aşımına düşüyordu (2026-11-18, "Error number -138"; aynı Firestone filmi
    10 yuvada kullanılıyordu). Yerel kopya hem bu hatayı hem aynı filmin tekrar tekrar akıtılmasını bitirir."""
    import requests, zlib
    kod = zlib.crc32(url.encode()) % 10**8
    hedef = KOK / "kaynak_onbellek" / f"{kod}{Path(url.split('?')[0]).suffix or '.mp4'}"
    with _klip_kilidi(f"kaynak_{kod}"):
        if hedef.exists():
            return hedef
        try:
            boyut = int(requests.head(url, headers={"User-Agent": ag.UA}, allow_redirects=True,
                                      timeout=60).headers["Content-Length"])
        except Exception:
            return None
        if boyut > YEREL_KAYNAK_SINIR:
            return None
        hedef.parent.mkdir(parents=True, exist_ok=True)
        gecici = hedef.with_suffix(".indiriliyor")
        for deneme in range(6):
            eldeki = gecici.stat().st_size if gecici.exists() else 0
            if eldeki >= boyut:
                break
            try:
                with ag.sinirli(url):
                    r = requests.get(url, headers={"Range": f"bytes={eldeki}-", "User-Agent": ag.UA}, timeout=120,
                                     stream=True)
                    r.raise_for_status()
                    if eldeki and r.status_code != 206:          # sunucu aralığı yok saydı: baştan
                        eldeki = 0; gecici.unlink(missing_ok=True)
                    with open(gecici, "ab") as f:
                        for chunk in r.iter_content(1 << 20):
                            f.write(chunk)
            except Exception as e:
                print(f"    kaynak indirme kesildi ({e.__class__.__name__}), yeniden deneniyor: {url.rsplit('/', 1)[-1]}")
                time.sleep(5 * (deneme + 1))
        if not gecici.exists() or gecici.stat().st_size < boyut:
            return None
        gecici.replace(hedef)
        print(f"    kaynak önbelleğe indi: {url.rsplit('/', 1)[-1]} ({boyut / 2**20:.0f} MB)")
        return hedef


def _pts_bas(yol):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-probesize", "4M", "-analyzeduration", "4M",
                                          "-show_entries", "format=start_time", "-of", "csv=p=0", str(yol)],
                                         timeout=60, stderr=subprocess.DEVNULL).decode().strip())


def _mpeg_parca(url, bas, uzunluk, hedef_klasor, sure):
    """MPEG-PS (NARA .mpeg) uzaktan aranamıyor: ffmpeg -ss dosyayı baştan okur (2,6 GB'lık filmde kare başına ~3 dk,
    2026-10-31 ölçümü). Sabit bit hızlı akışta [bas−pay, bas+uzunluk+pay] aralığı HTTP bayt aralığıyla indirilir;
    ffmpeg parçanın ilk I-karesinden çözer. Döner: (yerel parça yolu, parçanın gerçek başlangıç sn'si).
    Süre IA metadata'sındaki dosya uzunluğundan alınır (katalog `sure`si yarım kalmış taramada kısa olabiliyor:
    Battle of Britain 1970 sn yazılmıştı, dosya 3194 sn → klipler 60–90 sn kaymıştı, 2026-10-31)."""
    import requests, zlib
    from kaynaklar import ag
    sure = _ia_dosya_suresi(url) or sure
    boyut = int(requests.head(url, headers={"User-Agent": ag.UA}, allow_redirects=True, timeout=60).headers["Content-Length"])
    bps = boyut / float(sure)                           # bayt/sn (ortalama; NARA MPEG'de ±1 sn, 2026-10-31 ölçümü)
    pay = 12.0
    b0, b1 = max(0, int((bas - pay) * bps)), min(boyut - 1, int((bas + uzunluk + pay) * bps))
    kod = zlib.crc32(url.encode()) % 10**8                 # hash() süreçten sürece değişir
    parca = hedef_klasor / f"parca_{kod}_{int(bas)}_{os.getpid()}.mpeg"
    with ag.sinirli(url):
        r = requests.get(url, headers={"Range": f"bytes={b0}-{b1}", "User-Agent": ag.UA}, timeout=600, stream=True)
        r.raise_for_status()
        with open(parca, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    # PS paketleri PTS taşır: parçanın gerçek başlangıcı ffprobe start_time'dan. Dosyanın kendi PTS başlangıcı sıfır
    # değildir (NARA MPEG'de ~1–5 sn): katalog zamanı (MP4 ekseni) = PTS − dosya başlangıcı.
    try:
        bas_dosya = hedef_klasor / f"bas_{kod}.mpeg"
        with _klip_kilidi(f"bas_{kod}"):                 # iki yuva aynı filmi indiriyorsa yarım dosya okunmasın
            if not bas_dosya.exists():
                r0 = requests.get(url, headers={"Range": "bytes=0-3000000", "User-Agent": ag.UA}, timeout=120)
                gecici = bas_dosya.with_suffix(".tmp"); gecici.write_bytes(r0.content); gecici.replace(bas_dosya)
        ofset = _pts_bas(parca) - _pts_bas(bas_dosya)
        kaynak_ofset = "pts"
    except Exception as e:
        ofset, kaynak_ofset = b0 / bps, f"bayt ({e})"
    if not (bas - pay - 3 <= ofset <= bas + 3):          # PTS saçma (sarmalanmış) ise tahmine dön
        ofset, kaynak_ofset = b0 / bps, "bayt (pts aralık dışı)"
    print(f"    MPEG parça {url.rsplit('/', 1)[-1]} @{bas:.1f}: bayt {b0}–{b1}, başlangıç {ofset:.2f} sn [{kaynak_ofset}]")
    return parca, ofset


def _klip_dogrula(hedef, aday, bas):
    """İndirilen klibin karesi katalog kopyasının (düşük çözünürlük MP4, aranabilir) aynı anındaki kareyle
    karşılaştırılır: normalize edilmiş korelasyon. Döner: skor (−1..1) ya da None (katalog kopyası yok)."""
    kat = aday.get("katalog") or {}
    try:
        import film_katalog
        url = film_katalog.FILMLER[kat["film"]].get("katalog_url")
    except Exception:
        return None
    if not url:
        return None
    def gri(kaynak, t):
        b = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", kaynak, "-frames:v", "1", "-vf",
                            "scale=64:48", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, timeout=120).stdout
        return np.frombuffer(b, np.uint8).astype(np.float32) if len(b) == 64 * 48 else None
    try:
        with ag.sinirli(url):
            ref = gri(url, bas + 1.0)
        kl = gri(str(hedef), 1.0)
    except Exception:
        return None
    if ref is None or kl is None:
        return None
    ref, kl = ref - ref.mean(), kl - kl.mean()
    payda = float(np.sqrt((ref ** 2).sum() * (kl ** 2).sum()))
    return round(float((ref * kl).sum() / payda), 3) if payda > 1e-6 else None


def _klip_gecerli(yol, uzunluk):
    """İndirilen klipte görüntü akışı var mı ve süresi beklenenin en az %60'ı mı. Uzak akış yarıda kopunca ffmpeg
    0 koduyla yalnız başlıktan ibaret (261 baytlık) dosya bırakabiliyor (2026-11-11, V10: önizleme IndexError ile durdu)."""
    try:
        j = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                                "stream=width:format=duration", "-of", "json", str(yol)], timeout=60))
        return bool(j.get("streams")) and float(j["format"]["duration"]) >= max(0.5, 0.6 * uzunluk)
    except Exception:
        return False


def klip_indir(aday, bas, uzunluk, etiket=""):
    """Kaynak videonun yalnızca [bas, bas+uzunluk] aralığını indirir ve kütüphaneye ekler."""
    url, kaynak_sure = klip_url(aday)
    kid = kimlik_uret(aday, f"{bas:.1f}-{uzunluk:.1f}")
    hedef = KOK / "klipler" / f"{kid}.mp4"
    ek = {}
    with _klip_kilidi(kid):                          # aynı aralık iki yuvada seçiliyse aynı dosyaya iki ffmpeg yazmasın
        if hedef.exists() and hedef.stat().st_size < 4096 and not _klip_gecerli(hedef, uzunluk):
            hedef.unlink()                           # yarım inmiş (yalnız başlık) dosya: yeniden indir
        if not hedef.exists():
            hedef.parent.mkdir(parents=True, exist_ok=True)
            gecici = hedef.with_suffix(".indiriliyor.mp4")
            kaynak, ofset = url, 0.0
            if url.lower().endswith(".mpeg"):        # MPEG-PS: uzaktan aranamaz, bayt aralığıyla parça indir
                kaynak, ofset = _mpeg_parca(url, bas, uzunluk, hedef.parent, kaynak_sure or uzak_sure(url))
                kaynak = str(kaynak)
            elif "archive.org" in url:
                yerel = _yerel_kaynak(url)
                if yerel:
                    kaynak = str(yerel)
            uzak = kaynak.startswith("http")
            for deneme in range(4):                  # uzak akış ara sıra kopuyor: birkaç kez dene
                with (ag.sinirli(kaynak, "ia-akis" if "archive.org" in kaynak else None) if uzak else nullcontext()):
                    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{bas - ofset:.2f}", "-i", kaynak,
                                        "-t", f"{uzunluk:.2f}", "-an", "-vf", "scale='min(1280,iw)':-2", "-c:v", "libx264",
                                        "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", str(gecici)], timeout=900)
                if r.returncode == 0 and gecici.exists() and _klip_gecerli(gecici, uzunluk):
                    gecici.replace(hedef); break
                time.sleep(5 * (deneme + 1))
            else:
                raise RuntimeError(f"klip indirilemedi: {url} @{bas:.1f}")
            if url.lower().endswith(".mpeg"):
                Path(kaynak).unlink(missing_ok=True)   # geçici MPEG parçası (yerel kaynak önbelleği silinmez)
            ek["dogrulama"] = _klip_dogrula(hedef, aday, bas)
            if ek["dogrulama"] is not None and ek["dogrulama"] < 0.5:
                print(f"    ⚠ klip {kid} katalog karesiyle uyuşmuyor (korelasyon {ek['dogrulama']}): "
                      f"{aday.get('kimlik')} @{bas:.1f} — kareyi gözle kontrol et")
    return _kayit(kid, aday, f"klipler/{kid}.mp4", etiket, kaynak_araligi=[round(bas, 2), round(bas + uzunluk, 2)], **ek)


def kullanim_ekle(kid, proje):
    with _kilit, _dosya_kilidi():
        ix = _yukle()
        if kid in ix and proje not in ix[kid].get("projeler", []):
            ix[kid]["projeler"] = sorted(set(ix[kid].get("projeler", [])) | {proje})
            _kaydet(ix)
