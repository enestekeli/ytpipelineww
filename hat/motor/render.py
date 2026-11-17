# Çok çekirdekli render, plan önbellekli: video plan birimlerine bölünür (arşivde her plan, diğer sahnelerde sahne),
# her birim içeriğinin parmak iziyle adlandırılmış ayrı bir parça olarak kodlanır; izi değişmeyen birim yeniden çizilmez.
# Parçalar sonda kopyalanarak birleştirilir (son render'da işçiler doğrudan NVENC'le son kalitede kodlar).
import hashlib, io, json, math, os, random, shutil, subprocess, time, zlib
from multiprocessing import get_context
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import ayarlar as A
from motor import sahneler as S
from motor import yuz as Y

W, H = A.W, A.H

# ------------------------------------------------------------------ film efektleri
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((_xx - W / 2) / (W / 2)) ** 2 + ((_yy - H / 2) / (H / 2)) ** 2) / 1.414
_vinyetler = {}


def vinyet(guc):
    """Köşe kararması; guc=1 → köşede %62."""
    k = round(guc, 3)
    if k not in _vinyetler:
        _vinyetler[k] = (1 - min(0.95, 0.62 * guc) * np.clip(_r, 0, 1) ** 2.0)[..., None]
    return _vinyetler[k]


def efekt_gucleri(genel=None):
    """Ayarlardan uygulanacak güçler (genel × efekt). genel verilirse ayardaki genel çarpanın yerine geçer."""
    g = A.EFEKT_GENEL if genel is None else genel
    return dict(gren=g * A.EFEKT_GREN, vinyet=g * A.EFEKT_VINYET, titreme=g * A.EFEKT_TITREME,
                toz=g * A.EFEKT_TOZ, cizik=g * A.EFEKT_CIZIK)


GUC = efekt_gucleri()
_rng = np.random.default_rng(3)
# gren tasarım biriminde (640x360) üretilip büyütülür: her çözünürlükte aynı görünür
GREN = [np.asarray(Image.fromarray((128 + 40 * _rng.standard_normal((360, 640))).clip(0, 255).astype(np.uint8))
                   .resize((W, H), Image.BILINEAR), np.float32)[..., None] - 128 for _ in range(10)]


def _leke(cx, cy, rx, ry):
    return np.exp(-(((_xx - cx) / rx) ** 2 + ((_yy - cy) / ry) ** 2))[..., None]


SIZINTI = [(_leke(W * .25, H * .4, S.u(520), S.u(420)), np.array([255, 70, 35], np.float32)),
           (_leke(W * .8, H * .65, S.u(420), S.u(380)), np.array([255, 150, 50], np.float32)),
           (_leke(W * .5, H * .45, S.u(380), S.u(300)), np.array([255, 245, 235], np.float32))]


def isik_sizintisi(a, t):
    """Kırmızı/turuncu film yanığı geçişi: 0.18 sn'de tepe, ~1 sn'de söner."""
    if not 0 <= t <= 1.0:
        return a
    k = (t / 0.18) if t < 0.18 else math.exp(-(t - 0.18) * 4.2)
    o = a / 255
    for i, (m, renk) in enumerate(SIZINTI):
        mm = np.roll(m, int(S.u(t * 260) * (1 if i % 2 else -1)), axis=1)
        kk = k if i < 2 else max(0.0, k - 0.45) * 1.8
        o = 1 - (1 - o) * (1 - mm * (renk / 255) * kk)
    return o * 255


_efekt_tablolari = {}


def _tablolar(g):
    """Güçlere göre bir kez hesaplanan uint8 tablolar: 3 kanallı vinyet (×255) ve vinyetle çarpılmış gren dokularının
    artı/eksi kısımları. (görüntü·titreme + gren)·vinyet = görüntü·vinyet·titreme + gren·vinyet. Kare başına işlemler
    uint8'de yapılır: float32 ara dizilere göre bellek trafiği ~4 kat az (11 işçide darboğaz bellek bant genişliği)."""
    k = (round(g["gren"], 4), round(g["vinyet"], 4))
    if k not in _efekt_tablolari:
        v = vinyet(g["vinyet"])
        v3 = np.ascontiguousarray(np.repeat(np.round(v * 255), 3, axis=2).astype(np.uint8))
        artilar, eksiler = [], []
        for gr in GREN:
            gv = np.repeat(gr * (0.32 * g["gren"]) * v, 3, axis=2)
            artilar.append(np.ascontiguousarray(np.round(np.clip(gv, 0, 255)).astype(np.uint8)))
            eksiler.append(np.ascontiguousarray(np.round(np.clip(-gv, 0, 255)).astype(np.uint8)))
        _efekt_tablolari[k] = (v3, artilar, eksiler)
    return _efekt_tablolari[k]


def film(img, n, guc=None, sabit=None):
    """Eskitme: titreme, gren, vinyet, toz, çizik. Aynı n her güçte aynı rastgele deseni üretir. Döner: uint8 dizi.
    Doygun (satürasyonlu) uint8 işlemleri eski float hesabın 0–255 kırpmasıyla aynı sonucu verir (±1 yuvarlama).
    sabit: durağan sahne (kart, pano, kişi, rakam, grafik; kâğıt masada, film değil) için birim tohumu — titreme,
    toz ve çizik yok, gren deseni birim boyunca aynı (kullanıcı kararı 2026-10-30: kart/pano durağan)."""
    g = guc or GUC
    rnd = random.Random(n)
    v3, artilar, eksiler = _tablolar(g)
    titreme = 1.0 if sabit is not None else 1 + g["titreme"] * (0.025 * math.sin(n * 1.7) + 0.02 * (rnd.random() - 0.5))
    k = (sabit if sabit is not None else rnd.randrange(len(GREN))) % len(GREN)
    a = cv2.multiply(np.asarray(img), v3, scale=titreme / 255)
    a = cv2.subtract(cv2.add(a, artilar[k]), eksiler[k])      # artı ve eksi kısım aynı pikselde birlikte olmaz
    if sabit is not None:
        return a
    if rnd.random() < 0.35 * g["toz"]:
        for _ in range(rnd.randint(1, 3)):
            x, y, r = rnd.randrange(W), rnd.randrange(H), S.ui(rnd.choice((1, 1, 2)))
            a[max(0, y - r):y + r, max(0, x - r):x + r] = 235 if rnd.random() < .5 else 25
    if rnd.random() < 0.04 * g["cizik"]:
        x = rnd.randrange(W); g = S.ui(1); a[:, x:x + g] = (a[:, x:x + g] * 0.8 + 35).astype(np.uint8)
    return a


# ------------------------------------------------------------------ kare üretimi
def _rgb_dizi(x):
    """Sahne çıktısı (PIL görüntüsü ya da arşiv sahnesinin numpy dizisi) → H×W×3 uint8 dizi."""
    if isinstance(x, np.ndarray):
        return x
    return np.asarray(x if x.mode == "RGB" else x.convert("RGB"))


def kare(ogeler, i, t):
    o = ogeler[i]
    img = _rgb_dizi(S.SAHNELER[o["sahne"]["tip"]](o, t))
    if t < A.GECIS and i > 0:
        onceki = ogeler[i - 1]
        w = S.yumusak(t / A.GECIS)
        img = cv2.addWeighted(_rgb_dizi(S.SAHNELER[onceki["sahne"]["tip"]](onceki, onceki["sure"] + t)), 1 - w, img, w, 0)
    return img


# ------------------------------------------------------------------ plan birimleri (önbellek birimi)
def birimler(ogeler, toplam, fps):
    """Videoyu önbelleğe alınabilir birimlere böler: arşiv sahnesinde her plan, diğer sahnelerde sahnenin tamamı.
    Sahne kare ızgarasına oturur (ilk karesi round(bas·fps)) ve içinde kare k'nin zamanı k/fps'tir (sahnenin kendi
    saati). Böylece önceki bir sahnenin süresi değişip çizelge kaydığında sonraki birimlerin içeriği değişmez ve
    önbellekten gelir; görüntü sesle en çok bir kare (40 ms) kayar (kesmeler zaten kare ızgarasında)."""
    N = int(round(toplam * fps))
    basl = [0] + [min(N, int(round(o["bas"] * fps))) for o in ogeler[1:]] + [N]
    out = []
    for i, o in enumerate(ogeler):
        n0, say = basl[i], basl[i + 1] - basl[i]
        sinir = [0]
        if o["sahne"]["tip"] == "arsiv":                # plan sınırı: arsiv()'in seçtiği plan k/fps ≥ plan["bas"]'ta değişir
            sinir += [min(say, max(0, math.ceil(pl["bas"] * fps - 1e-6))) for pl in o["planlar"][1:]]
        sinir.append(say)
        out += [dict(i=i, n0=n0, k0=k0, k1=k1) for k0, k1 in zip(sinir, sinir[1:]) if k1 > k0]
    return out


DURAGAN_TIPLER = {"kartlar", "kisi", "rakam", "grafik", "tez", "alinti", "belge"}


def _duragan_mi(o, t):
    """Birim durağan bir kâğıt/pano sahnesi mi: kart, kişi, rakam, grafik sahnesi ya da arşivde kart düzenli plan."""
    tip = o["sahne"]["tip"]
    if tip in DURAGAN_TIPLER:
        return True
    if tip == "arsiv":
        plan = next((p for p in reversed(o["planlar"]) if t >= p["bas"]), o["planlar"][0])
        return S.plan_duzeni(S.medya(o, plan["i"])) == "kart"
    return False


def birim_kareleri(ogeler, toplam, fps, b):
    """Birimin kareleri (uint8, H×W×3). Film efektinin rastgele deseni sahne + sahne içi kareyle tohumlanır (videodaki
    mutlak konumla değil): sahne kaysa da birimin görüntüsü aynı kalır."""
    i, o = b["i"], ogeler[b["i"]]
    sid = o["sahne"]["id"]
    sabit = zlib.crc32(f"{sid}|{b['k0']}".encode()) if _duragan_mi(o, b["k0"] / fps) else None
    for k in range(b["k0"], b["k1"]):
        t = k / fps
        gecis = t < A.GECIS and i > 0                  # geçişte önceki sahne de görünür: film efekti normal
        x = film(kare(ogeler, i, t), zlib.crc32(f"{sid}|{k}".encode()), sabit=None if gecis else sabit)
        if o["sahne"].get("flas") and 0 <= t <= 1.0:   # film yanığı: yalnız sahnenin ilk saniyesi (float hesap)
            x = np.clip(isik_sizintisi(x.astype(np.float32), t), 0, 255).astype(np.uint8)
        T = (b["n0"] + k) / fps                         # açılış/kapanış kararması videonun mutlak zamanına bağlı
        kararma = min(S.k01(T / 0.8), S.k01((toplam - T) / 1.2))
        if kararma < 1:
            x = cv2.convertScaleAbs(x, alpha=kararma, beta=-0.4999)    # beta≈−0,5: yuvarlama değil kesme (eskisi gibi)
        yield x


def _dosya_izi(yol):
    try:
        st = Path(yol).stat()
        return [Path(yol).name, st.st_size, int(st.st_mtime)]
    except (OSError, TypeError):
        return [str(yol)]


def kod_izi(fps, tur):
    """Görüntüyü etkileyen kod + ayarlar: biri değişirse bütün önbellek geçersiz olur. render.py'den yalnız kareyi
    belirleyen baştaki bölüm (efektler, kare çizimi, birimler) girer: kodlama/işçi düzeni değişince önbellek bozulmaz."""
    h = hashlib.sha1()
    for f in ("sahneler.py", "yuz.py", "zaman.py"):
        h.update((Path(__file__).parent / f).read_bytes())
    kaynak = Path(__file__).read_text("utf-8")
    h.update(kaynak[:kaynak.index("\ndef _dosya_izi(")].encode())
    kodlama = nvenc_argumanlari() if tur == "nvenc" else [tur, A.ONIZLEME_CRF]
    h.update(json.dumps([W, H, fps, GUC, A.ZOOM_HIZ, A.ZOOM_AZAMI, A.GECIS, kodlama, A.KIMLIK, A.KIMLIKLER[A.KIMLIK],
                         A.TAM_KADRAJ_ORAN, A.RENKLI_KLIPLER_SIYAH_BEYAZ, A.KUNYE_GECIKME, A.KUNYE_EN_KISA,
                         A.KUNYE_EN_KISA_KLIP], sort_keys=True).encode())
    return h.hexdigest()


def sahne_izi(o):
    """Sahnenin çizimini belirleyen her şey: senaryo alanları, süre, planlar, kelime zamanları, medya dosyaları."""
    sh, ctx = o["sahne"], S.CTX
    medya = []
    for j in range(len(sh.get("medya", []))):
        m = ctx["cozum"].get(f"{sh['id']}.{j}") or {}
        medya.append(dict(tur=m.get("tur"), yol=_dosya_izi(m.get("yol")), yuzler=m.get("yuzler"),
                          hazir=_dosya_izi(m["hazir"]) if m.get("hazir") else None,
                          **({"duzen": m["duzen"]} if m.get("duzen") else {})))
    veri = dict(sahne=sh, sure=o["sure"], planlar=o.get("planlar"), kelimeler=o.get("kelimeler"), pad=o.get("pad"),
                medya=medya, harita=ctx["harita"].get(sh["id"]), dil=ctx.get("dil"),
                zemin=(ctx["harita"].get("_zemin") or {}).get(sh["id"]),
                kunye=ctx.get("kunye") if sh["tip"] == "son" else None)
    return hashlib.sha1(json.dumps(veri, sort_keys=True, default=str).encode()).hexdigest()


def birim_izi(b, ogeler, toplam, fps, kod, sahne_izleri):
    i = b["i"]
    gecis = sahne_izleri[i - 1] if i > 0 and b["k0"] < A.GECIS * fps else None      # geçişte önceki sahne de çizilir
    na, nb = b["n0"] + b["k0"], b["n0"] + b["k1"]
    kararma = [na, nb, round(toplam, 4)] if na < 0.8 * fps or nb > (toplam - 1.2) * fps else None
    veri = [kod, sahne_izleri[i], b["k0"], b["k1"], gecis, kararma]
    return hashlib.sha1(json.dumps(veri).encode()).hexdigest()


def nvenc_argumanlari():
    return ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", str(A.NVENC_CQ), "-b:v", "0",
            "-maxrate", A.VIDEO_MAXRATE, "-bufsize", A.VIDEO_BUFSIZE, "-profile:v", "high"]


NVENC_BILGI = lambda: dict(kodlayici="h264_nvenc (preset p5, tune hq, profil high)", kalite=f"VBR CQ {A.NVENC_CQ}",
                           maxrate=A.VIDEO_MAXRATE, bufsize=A.VIDEO_BUFSIZE)


def _kodlayici(cikis, fps, tur):
    """İşçinin kodlayıcısı. onizleme: x264 veryfast; ara: neredeyse kayıpsız hafif x264 (sonda tek geçişte sıkıştırılır);
    nvenc: doğrudan son kalite (GPU; parçalar sonda yalnızca kopyalanarak birleşir)."""
    kod = {"onizleme": ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(A.ONIZLEME_CRF), "-threads", "1"],
           "ara": ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-threads", "1"],
           "nvenc": nvenc_argumanlari()}[tur]
    return subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(fps), "-i", "-", *kod, "-pix_fmt", "yuv420p", str(cikis)], stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)


def _birim_yaz(ogeler, toplam, fps, b, yol, tur):
    """Birimi yol'a yazar (önce geçici adla: yarım dosya önbellekte sayılmasın). NVENC oturumu açılamazsa (GeForce'ta
    eşzamanlı oturum sınırı) birim ara x264'le önbellek dışı bir dosyaya yazılır; render sonda tümünü yeniden sıkıştırır.
    Döner: (dosya, NVENC'ten ara x264'e düşüldü mü)."""
    hedef, dustu, deneme = yol, False, 0
    while True:
        gecici = hedef.with_name(hedef.stem + ".yaziliyor.mp4")
        ff = _kodlayici(gecici, fps, tur)
        sid, k = ogeler[b["i"]]["sahne"]["id"], b["k0"]
        try:
            for k, x in enumerate(birim_kareleri(ogeler, toplam, fps, b), b["k0"]):
                if x.shape != (H, W, 3) or x.dtype != np.uint8:
                    raise RuntimeError(f"{sid} kare {k}: beklenmeyen kare {x.shape} {x.dtype}")
                ff.stdin.write(x.tobytes())
            ff.stdin.close()
            if ff.wait() == 0:
                gecici.replace(hedef)
                return str(hedef), dustu
            if tur != "nvenc":
                raise RuntimeError(f"kodlama başarısız ({sid}, kare {k}): {hedef.name}: "
                                   f"{ff.stderr.read().decode('utf-8', 'replace')[-600:]}")
        except OSError as e:                            # kodlayıcı açılamadı/çöktü (boru kırıldı)
            ff.kill(); hata = ff.stderr.read().decode("utf-8", "replace")[-600:]; ff.wait()
            if tur != "nvenc":
                raise RuntimeError(f"kodlayıcı çöktü ({sid}, kare {k}): {e}; ffmpeg: {hata}") from e
        deneme += 1
        if tur == "nvenc" and deneme < 3:               # oturum anlık açılamayabilir (2026-10-27: 395 birimde 1 kez)
            time.sleep(2 * deneme)
            continue
        tur, dustu, hedef = "ara", True, yol.with_name(yol.stem + "_ara.mp4")


def _isci(arg):
    """Bir işçiye ardışık birimlerden bir grup (fotoğraf/klip önbellekleri sıralı gezinmede işe yarasın)."""
    ctx, ogeler, toplam, fps, isler, tur = arg
    S.CTX.update(ctx)
    cv2.setNumThreads(1)                                # her çekirdekte zaten bir işçi var: OpenCV iş parçacığı açmasın
    return [_birim_yaz(ogeler, toplam, fps, b, Path(yol), tur) for b, yol in isler]


# ------------------------------------------------------------------ hazırlık
def _klip_boyut(kaynak):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height:format=duration", "-of", "json", kaynak])
    j = json.loads(o)
    return j["streams"][0]["width"], j["streams"][0]["height"], float(j["format"]["duration"])


def klip_kareleri(kaynak, sure, n=3):
    """Yüz tespiti için klipten n kare (PIL)."""
    kareler = []
    for i in range(n):
        t = max(0.0, min(sure - 0.2, sure * (0.15 + 0.7 * i / max(1, n - 1))))
        png = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", kaynak, "-frames:v", "1",
                              "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
        if png:
            kareler.append(Image.open(io.BytesIO(png)))
    return kareler


def klip_kirpma(kaynak, sure):
    """Klibin genişliği, rengi, yüzlerine göre kırpma ofseti ve kontrol bilgisi. Geniş (≥1,6) film tam kadraj, eski
    4:3 film koyu zeminde projektör kapısı genişliğinde (S.KLIP_KAPI_W). Klip önce kadrajı kaplayacak şekilde ölçeklenir;
    yüz varsa kırpma yüzü üst üçte bire koyar. Döner: (x, y, yüz sayısı, dışarıda kalan kare, genişlik, renkli mi)."""
    w, h, _ = _klip_boyut(kaynak)
    gw = W if w / h >= 1.6 else S.KLIP_KAPI_W
    s = max(gw / w, H / h)
    sw, sh = round(w * s), round(h * s)
    kareler = klip_kareleri(kaynak, sure)
    renkli = sum(S.renkli_mi(k) for k in kareler) * 2 > len(kareler)
    kare_yuzleri = [Y.tespit(k) for k in kareler]
    tum = [k for ky in kare_yuzleri for k in ky]
    kutu = Y.kirp_kutusu(sw, sh, gw / H, 1.0, Y.piksele(tum, sw, sh))
    # videoda "sığdırma" (görüntü dışına taşma) yapılamaz: kırpma her zaman ölçeklenmiş karenin içinde kalır;
    # yüz yine de sığmazsa aşağıdaki kontrol uyarı üretir
    x = min(max(0, int(round(kutu[0]))), sw - gw)
    y = min(max(0, int(round(kutu[1]))), sh - H)
    kutu = (x, y, x + gw, y + H)
    disari = sum(1 for ky in kare_yuzleri if ky and not Y.icinde_mi(kutu, Y.piksele(ky, sw, sh)))
    return x, y, len(tum), disari, gw, bool(renkli)


def klip_seviyeleri(kaynak):
    """Soluk kopya düzeltmesi (2026-11-11, V10: Elbe 1945 ve AFIF 1952 kopyaları sis gibi çıkıyordu): klibin parlaklık
    aralığı darsa (%2–%98 yüzdelikleri arası < 150/255) siyah ve beyaz noktaları kısmen açan `colorlevels` süzgeci
    döner; değilse "". Değerler klip boyunca sabittir (kare kare değil: titreme yapmaz); düzeltme %75 uygulanır."""
    try:
        cap = cv2.VideoCapture(str(kaynak))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        ornek = []
        for i in range(6):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (i + 0.5) / 6))
            ok, f = cap.read()
            if ok:
                g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
                hh, ww = g.shape
                ornek.append(g[hh // 8:hh * 7 // 8, ww // 8:ww * 7 // 8].ravel()[::7])
        cap.release()
        if not ornek:
            return ""
        v = np.concatenate(ornek)
        a, b = float(np.percentile(v, 2)), float(np.percentile(v, 98))
    except Exception:
        return ""
    if b - a >= 150 or b - a < 12:                       # yeterince kontrastlı ya da düz kare (kararma): dokunma
        return ""
    a2, b2 = a * 0.75 / 255, (b + (255 - b) * 0.25) / 255
    return (f"format=rgb24,colorlevels=rimin={a2:.3f}:gimin={a2:.3f}:bimin={a2:.3f}:"
            f"rimax={b2:.3f}:gimax={b2:.3f}:bimax={b2:.3f},")


def klip_hazirla(kaynak, hedef, sure, kx=None, ky=None, gw=None, renkli=False):
    """Kütüphane klibini gw×H, 25 fps ve gereken uzunlukta hazırlar (kısaysa yavaşlat, sonra son kareyi tut). Siyah-beyaz
    klip gri saklanır (ton çizimde), renkli klip burada hat tonuna (soluk, sıcak; sahneler.soluk_renk) çevrilir.
    kx, ky: yüze göre kırpma ofseti (None = ortadan)."""
    if hedef.exists():
        return
    gw = gw or S.KLIP_KAPI_W
    var = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", kaynak]))
    yavas = min(1.6, max(1.0, sure / max(0.1, var)))
    kirp = f"crop={gw}:{H}" + (f":{kx}:{ky}" if kx is not None else "")
    ton = ("hue=s=0.6,format=rgb24,colorchannelmixer=rr=0.979:gg=0.95:bb=0.855,lutrgb=r=val+8:g=val+8:b=val+8,"
           "format=yuv420p" if renkli else "format=gray")
    vf = (f"setpts={yavas:.3f}*PTS,fps={A.FPS},scale={gw}:{H}:force_original_aspect_ratio=increase,"
          f"{kirp},{klip_seviyeleri(kaynak)}{ton},tpad=stop_mode=clone:stop_duration={sure + 1:.2f}")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", kaynak, "-an", "-vf", vf, "-t", f"{sure + 0.6:.2f}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-g", "25", str(hedef)], check=True)


def hazirla(p, ogeler, cozum):
    """Haritaları kırpar, klipleri hazırlar, kırpılan her fotoğraf/klipte yüz tespiti yapar ve kadraj kontrolü yazar.
    Döner: (harita bilgisi, yüz uyarıları)."""
    d = p.yol("hazir"); d.mkdir(exist_ok=True)
    harita, uyarilar = {}, []
    # klip kırpma (ffprobe + 3 kare + yüz tespiti) her render'da tekrarlanmasın: dosya + süre + çözünürlük anahtarlı
    kirpma_yol = d / "kirpma.json"
    kirpma = json.loads(kirpma_yol.read_text("utf-8")) if kirpma_yol.exists() else {}
    rapor = ["# Yüz/kadraj kontrolü", "",
             "Kırpılan her arşiv fotoğrafı ve klipte yüz tespiti (OpenCV YuNet). Fotoğraflarda zoom'un ilk ve son karesi,",
             "kliplerde örnek kareler kontrol edilir. Kartlarda (beyaz çerçeve) fotoğraf kırpılmaz.", "",
             "| Yuva | Tür | Yüz | İlk kare | Son kare | Durum |", "|---|---|---|---|---|---|"]
    for o in ogeler:
        sh = o["sahne"]
        if sh["tip"] == "harita":
            harita[sh["id"]] = S.harita_kirp(sh, d / f"harita_{sh['id']}_ay{int(sh['ay']):02d}.jpg")
            uyarilar += S.rota_kara_denetimi(sh, harita[sh["id"]])     # deniz rotası karadan geçiyor mu
        if sh["tip"] in ("kisi", "kartlar", "rakam", "alinti"):   # yakın kadraj bölümleri yüze kırpılır
            for j in range(len(sh.get("medya", []))):
                if f"{sh['id']}.{j}" in cozum:
                    cozum[f"{sh['id']}.{j}"]["yuzler"] = Y.dosyadaki_yuzler(cozum[f"{sh['id']}.{j}"]["yol"])
        # `"atla": true` olan arka plan medyası çözülmez (cozum'da yok): sahne medyasız çizilir
        baslik = bool(sh["tip"] in ("baslik", "tez") and sh.get("medya") and f"{sh['id']}.0" in cozum)
        planlar = o.get("planlar") or ([dict(i=0, bas=0, sure=o["sure"] + A.GECIS)] if baslik else [])
        for pl in planlar:
            yuva = f"{sh['id']}.{pl['i']}"
            m = cozum[yuva]
            if m["tur"] == "klip":
                st = Path(m["yol"]).stat()
                anahtar = f"{Path(m['yol']).name}|{st.st_size}|{int(st.st_mtime)}|{round(pl['sure'], 2)}|{W}x{H}|k3"
                if anahtar not in kirpma:
                    kirpma[anahtar] = klip_kirpma(m["yol"], pl["sure"])
                kx, ky, n, disari, gw, renkli = kirpma[anahtar]
                renkli = renkli and not A.RENKLI_KLIPLER_SIYAH_BEYAZ
                # ad çözünürlüğü içerir: önizleme (960x540) ve son render (1920x1080) klipleri karışmaz
                # ad kaynak dosyanın boyut+zamanını da içerir: kütüphane klibi yeniden indirilince (yanlış aralık düzeltmesi,
                # 2026-10-31) eski hazır klip kullanılmasın
                hedef = d / (f"{sh['id']}_{pl['i']}_{round(pl['sure'], 2)}_{gw}x{H}_{kx}_{ky}{'_r' if renkli else ''}"
                             f"_{hashlib.sha1(anahtar.encode()).hexdigest()[:8]}.mp4")
                klip_hazirla(m["yol"], hedef, pl["sure"], kx, ky, gw, renkli)
                m["hazir"], m["hazir_w"], m["renkli"] = str(hedef), gw, renkli
                durum = "✓" if not disari else f"⚠ {disari} karede yüz kadraj dışında"
                rapor.append(f"| {yuva} | klip | {n} | – | – | {durum} |")
                if disari:
                    uyarilar.append(f"{yuva} (klip): {disari} örnek karede yüz kadrajın tamamen içinde değil")
                continue
            m["yuzler"] = Y.dosyadaki_yuzler(m["yol"])
            gw, gh = Image.open(m["yol"]).size
            if not baslik and (m.get("duzen") or S.foto_duzeni(gw, gh)) == "kart":
                rapor.append(f"| {yuva} | foto | – | – | – | kart (kırpılmaz) |")
                continue
            kutular = Y.piksele(m["yuzler"], gw, gh)
            oran = W / H
            z0, z1 = (1.0, 1.0) if baslik else (S.arsiv_zoom(0, pl["sure"]), S.arsiv_zoom(pl["sure"], pl["sure"]))
            yon = 0 if baslik else S.arsiv_yon(o, pl)
            if not kutular:
                rapor.append(f"| {yuva} | foto | 0 | – | – | yüz yok{' (dikey: üstten kırpıldı)' if gh > gw else ''} |")
                continue
            k0, k1 = Y.kirp_kutusu(gw, gh, oran, z0, kutular, yon), Y.kirp_kutusu(gw, gh, oran, z1, kutular, yon)
            ilk, son = Y.icinde_mi(k0, kutular), Y.icinde_mi(k1, kutular)
            sigdi = Y.tasiyor_mu(k0, gw, gh) or Y.tasiyor_mu(k1, gw, gh)
            durum = ("✓" + (" (yüz büyük: zoom sınırlandı, fotoğraf kadraja sığdırıldı)" if sigdi else "")
                     if ilk and son else "⚠ yüz kadraj dışında")
            rapor.append(f"| {yuva} | foto | {len(kutular)} | {'✓' if ilk else '✗'} | {'✓' if son else '✗'} | {durum} |")
            if not (ilk and son):
                yer = " ve ".join(x for x, ok in (("ilk", ilk), ("son", son)) if not ok)
                uyarilar.append(f"{yuva} (foto): zoom'un {yer} karesinde yüz kutusu kadrajın tamamen içinde değil")
    # `"zemin": "harita"` sahneleri (ya da kimliğin varsayılanı "harita" ise zemini yazılmamış her sahne, 2026-11-17):
    # en son harita sahnesinin altlığı (öncesinde harita yoksa videonun ilk haritası)
    h_yol = [(i, harita[o["sahne"]["id"]]["yol"]) for i, o in enumerate(ogeler) if o["sahne"]["tip"] == "harita"]
    harita["_zemin"] = {o["sahne"]["id"]: ([y for j, y in h_yol if j < i] or [h_yol[0][1]])[-1]
                        for i, o in enumerate(ogeler)
                        if (o["sahne"].get("zemin") or S.KIMLIK.get("varsayilan_zemin")) == "harita" and h_yol}
    kirpma_yol.write_text(json.dumps(kirpma), "utf-8")
    rapor += ["", f"Uyarı: {len(uyarilar)}"] + [f"- {u}" for u in uyarilar]
    (d / "yuz_kontrol.md").write_text("\n".join(rapor), "utf-8")
    return harita, uyarilar


def render(p, ogeler, toplam, cozum, harita, kunye, cikis, onizleme=False):
    fps = A.ONIZLEME_FPS if onizleme else A.FPS
    # İşçiler çözünürlüğü ortamdan okur; ana süreçte hazırlanan klipler/haritalar aynı boyutta olmalı.
    beklenen = A.ONIZLEME_COZUNURLUK if onizleme else A.SON_COZUNURLUK
    if (S.W, S.H) != tuple(beklenen) or os.environ.get("HAT_COZUNURLUK") != f"{S.W}x{S.H}":
        raise SystemExit(f"Çözünürlük uyuşmazlığı: motor {S.W}x{S.H}, ortam {os.environ.get('HAT_COZUNURLUK')}, "
                         f"beklenen {beklenen[0]}x{beklenen[1]}")
    isci = A.ISCI or max(1, (os.cpu_count() or 2) - 1)
    tur = "onizleme" if onizleme else ("nvenc" if A.KODLAYICI == "nvenc" and A.NVENC_OTURUM else "ara")
    if tur == "nvenc":
        # GeForce sürücüsü eşzamanlı NVENC oturumunu sınırlar (GTX 1650 Ti, sürücü 555: 8). 2026-10-27 ölçümü: darboğaz
        # bellek/önbellek paylaşımı, 6–11 işçi aynı hızda; işçi sayısını oturum sınırına çekmek hız kaybettirmez.
        isci = min(isci, A.NVENC_OTURUM)
    eski = p.yol("hazir", "parcalar")                   # eski düzenin ara parçaları (onlarca GB): artık kullanılmıyor
    if eski.exists():
        shutil.rmtree(eski, ignore_errors=True)
    ctx = dict(cozum=cozum, harita=harita, kunye=kunye, dil=p.dil)
    S.CTX.update(ctx)                                   # sahne izleri ana süreçte hesaplanır

    # plan önbelleği: her birim içeriğinin parmak izi adlı dosyada; izi değişmeyen birim yeniden çizilmez
    t0 = time.time()
    onbellek = p.yol("hazir", "parca_onbellek"); onbellek.mkdir(parents=True, exist_ok=True)
    onek = f"{W}x{H}_{fps}_"
    kod = kod_izi(fps, tur)
    izler = [sahne_izi(o) for o in ogeler]
    liste_b = birimler(ogeler, toplam, fps)
    yollar = [onbellek / f"{onek}{birim_izi(b, ogeler, toplam, fps, kod, izler)[:24]}.mp4" for b in liste_b]
    bekleyen = [(b, y) for b, y in zip(liste_b, yollar) if not y.exists()]
    kare_say = lambda bs: sum(b["k1"] - b["k0"] for b, _ in bs)
    # işçilere ardışık birim grupları (her işçiye ~4 grup düşecek kadar): yük dengesi + fotoğraf/klip önbelleği yerelliği
    hedef_kare, gruplar, grup = max(1, kare_say(bekleyen) // (isci * 4)), [], []
    for by in bekleyen:
        grup.append(by)
        if kare_say(grup) >= hedef_kare:
            gruplar.append(grup); grup = []
    gruplar += [grup] if grup else []
    gruplar.sort(key=kare_say, reverse=True)            # uzun gruplar önce: son işçi tek başına beklemesin
    N = int(round(toplam * fps))
    print(f"  render: {N} kare, {len(liste_b)} plan birimi — {len(bekleyen)} çizilecek ({kare_say(bekleyen)} kare), "
          f"{len(liste_b) - len(bekleyen)} önbellekten; {min(isci, max(1, len(gruplar)))} işçi "
          f"({'önizleme' if onizleme else 'son'}, {tur})", flush=True)
    dusen = []
    if gruplar:
        with get_context("spawn").Pool(min(isci, len(gruplar))) as havuz:
            for sonuc in havuz.imap_unordered(_isci, [(ctx, ogeler, toplam, fps, g, tur) for g in gruplar]):
                dusen += [Path(y) for y, d in sonuc if d]
    print(f"  çizim bitti: {time.time() - t0:.0f} sn", flush=True)
    for f in list(dusen):                               # NVENC'i açamayan birim: yalnız onu (tek oturumla) yeniden kodla
        y = f.with_name(f.name.replace("_ara.mp4", ".mp4"))
        gecici = y.with_name(y.stem + ".yaziliyor.mp4")
        if subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(f), *nvenc_argumanlari(), "-pix_fmt",
                           "yuv420p", str(gecici)]).returncode == 0:
            gecici.replace(y); f.unlink(missing_ok=True); dusen.remove(f)
            print(f"  {y.name}: NVENC ile yeniden kodlandı", flush=True)
    ara = {y: y.with_name(y.stem + "_ara.mp4") for y in yollar}
    liste = onbellek / f"{onek}liste.txt"
    liste.write_text("\n".join(f"file '{(ara[y] if ara[y] in dusen else y).as_posix()}'" for y in yollar), "utf-8")
    if onizleme or (tur == "nvenc" and not dusen):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(liste),
                        "-c", "copy", str(cikis)], check=True)
        kodlama = dict(NVENC_BILGI(), kodlayici=NVENC_BILGI()["kodlayici"] + ", plan parçaları işçilerde doğrudan")
    else:
        if dusen:
            print(f"  ! {len(dusen)} birimde NVENC oturumu açılamadı: tüm video yeniden sıkıştırılıyor", flush=True)
        # parça listesi doğrudan son sıkıştırmaya girer: araya birleşik ham dosya yazılmaz
        kodlama = sikistir(["-f", "concat", "-safe", "0", "-i", str(liste)], cikis)
    for f in dusen:
        f.unlink(missing_ok=True)                       # ara x264 birimi önbellekte kalmaz (son kalitede değil)
    for f in onbellek.glob("*.yaziliyor.mp4"):          # yarıda kalmış birimler
        f.unlink(missing_ok=True)
    simdi = time.time()
    for y in yollar:                                    # son kullanım zamanı: önbellek sınırı en eskiyi önce siler
        if y.exists():                                  # (yedek x264 birimi önbellekte yok)
            os.utime(y, (simdi, simdi))
    import temizlik
    temizlik.plan_onbellegi(korunan=yollar)
    if not onizleme:
        p.yol("hazir", "kodlama.json").write_text(json.dumps(kodlama, ensure_ascii=False), "utf-8")
    print(f"  render bitti: {time.time() - t0:.0f} sn", flush=True)
    return dict(birim=len(liste_b), cizilen=len(bekleyen), onbellekten=len(liste_b) - len(bekleyen))


def sikistir(girdi, cikis):
    """Son sıkıştırma: varsa NVIDIA NVENC (GPU, çok hızlı), yoksa x264. girdi: ffmpeg giriş argümanları (dosya yolu ya
    da parça listesi için ["-f", "concat", …]). Döner: kullanılan kodlama ayarları."""
    girdi = ["-i", str(girdi)] if isinstance(girdi, (str, Path)) else list(girdi)
    if A.KODLAYICI == "nvenc":
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *girdi, *nvenc_argumanlari(),
                            "-pix_fmt", "yuv420p", str(cikis)])
        if r.returncode == 0:
            return NVENC_BILGI()
        print("  NVENC kullanılamadı, x264 ile sıkıştırılıyor…", flush=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *girdi, "-c:v", "libx264", "-preset", "medium",
                    "-crf", str(A.X264_CRF), "-tune", "grain", "-maxrate", A.VIDEO_MAXRATE, "-bufsize", A.VIDEO_BUFSIZE,
                    "-pix_fmt", "yuv420p", str(cikis)], check=True)
    return dict(kodlayici="libx264 (preset medium, tune grain)", kalite=f"CRF {A.X264_CRF}",
                maxrate=A.VIDEO_MAXRATE, bufsize=A.VIDEO_BUFSIZE)
