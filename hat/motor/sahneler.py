# Sahne çizimleri. Tasarım 1280x720 birimindedir; her ölçü u() ile çıktı çözünürlüğüne oransal ölçeklenir
# (önizleme 960x540, son render 1920x1080: kadraj, kart, yazı, çizgi kalınlığı ve boşluklar birlikte büyür).
# Her sahne fonksiyonu (oge, t) alır, RGBA PIL görüntüsü döndürür.
# Her karede tekrarlanan geometrik dönüşümler (zoom, kamera kayması, zemin kayması, harita perspektifi) OpenCV ile
# yapılır: PIL'in tek iş parçacıklı transform'u kare süresinin yarısından fazlasını alıyordu (2026-10-27 ölçümü).
import hashlib, json, math, random, re, subprocess, zlib
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import ayarlar as A
import harita_mozaik
from motor import yuz
from motor.zaman import ipucu_zamani, metin_zamani

W, H = A.W, A.H
OLCEK = A.OLCEK


def u(x):
    """Tasarım birimini (1280x720) çıktı pikseline çevirir."""
    return x * OLCEK


def ui(x):
    return max(1, int(round(x * OLCEK)))


KIMLIK = A.KIMLIKLER[A.KIMLIK]
KIRMIZI = KIMLIK["vurgu"]               # vurgu rengi (adı tarihsel): etiket kutusu, grafik çubuğu, harita rotası
VURGU_YAZI = KIMLIK["vurgu_yazi"]
ACIK_VURGU = tuple(min(255, int(c * 1.3 + 30)) for c in KIRMIZI)    # koyu zeminde (harita, grafik değeri) okunur ton
KOYU_VURGU = tuple(int(c * 0.55) for c in KIRMIZI)                  # açık kâğıtta küçük yazı (kişi unvanı) okunur ton
SERIF, ITALIK = KIMLIK["serif"], KIMLIK["italik"]
INCE, KALIN = KIMLIK["ince"], KIMLIK["kalin"]
SANS = "BarlowCondensed-SemiBold.ttf"   # grafik/harita etiketleri
SANS_KALIN = "BarlowCondensed-Bold.ttf"
ARSIV_W = W                             # fotoğraf planı tam kadraj (2026-10-30; önce 1010 birim + bulanık yan bant)
KLIP_KAPI_W = 2 * int(round(H * 4 / 3 / 2))   # 4:3 film, koyu zeminde "projektör kapısı" içinde (kenarları yumuşak)
CTX = {}            # render.py doldurur: cozum (yuva -> medya), harita (sahne -> kırpım bilgisi), kunye


# ------------------------------------------------------------------ yardımcılar
def k01(x): return min(max(x, 0.0), 1.0)
def yumusak_cik(x): x = k01(x); return 1 - (1 - x) ** 3
def yumusak(x): x = k01(x); return x * x * (3 - 2 * x)
def tr_buyuk(s): return s.replace("i", "İ").replace("ı", "I").upper()


def buyuk(s):
    """Ekran yazısı büyük harf: Türkçede i→İ, ı→I; Almancada standart (ß → SS: „STRASSE“)."""
    if CTX.get("dil", "tr") == "tr":
        return tr_buyuk(s)
    return s.upper()


SON_KART_BASLIK = {"tr": "KAYNAKLAR VE GÖRSELLER", "de": "QUELLEN UND BILDNACHWEISE", "en": "SOURCES AND IMAGE CREDITS"}


@lru_cache(None)
def font(ad, boy, kalinlik=None):
    """boy tasarım birimindedir; çıktı çözünürlüğüne göre ölçeklenir."""
    f = ImageFont.truetype(str(A.FONTLAR / ad), ui(boy))
    if kalinlik:
        f.set_variation_by_axes([kalinlik])
    return f


@lru_cache(None)
def _cmap(yol):
    from fontTools.ttLib import TTFont
    return frozenset(TTFont(yol).getBestCmap())


@lru_cache(None)
def _yedek(yol, boy):
    """Fontta olmayan karakter (Baskerville'de ≈ → ≥) için aynı boyutta EB Garamond (italikse italik)."""
    ad = "EBGaramond-Italic[wght].ttf" if "Italic" in str(yol) else "EBGaramond[wght].ttf"
    return ImageFont.truetype(str(A.FONTLAR / ad), boy)


def _f(f, c):
    return f if ord(c) in _cmap(f.path) else _yedek(f.path, f.size)


def yazi_g(s, f, ar=0):
    return sum(_f(f, c).getlength(c) for c in s) + u(ar) * max(len(s) - 1, 0)


def yaz(d, xy, s, f, renk, ar=0):
    """xy çıktı pikselinde; ar (harf aralığı) tasarım birimindedir. Fontta olmayan karakter yedek fontla çizilir."""
    x, y = xy
    if not ar and all(ord(c) in _cmap(f.path) for c in s):
        d.text((x, y), s, font=f, fill=renk); return
    for c in s:
        fc = _f(f, c)
        d.text((x, y), c, font=fc, fill=renk); x += fc.getlength(c) + u(ar)


class Cizim:
    """ImageDraw yerine, opak RGBA tuvale çizerken (2026-11-18). ImageDraw RGBA tuvalde yarı saydam rengi karıştırmaz,
    pikseli değiştirir: RGB tam renk yazılır, saydamlık `convert("RGB")`de kaybolur; yani belirme / sönme hiç görünmezdi.
    Yarı saydam çizim, çizimin kutusu kadar ayrı bir katmana yapılıp tuvale karıştırılır. Tam opak çizim ImageDraw'a gider.
    Saydam katmanlara (sonradan tuvale karıştırılan `ust`, `katman` …) ImageDraw ile çizmek doğrudur, oralarda gerekmez."""

    def __init__(self, im):
        self.im, self.d = im, ImageDraw.Draw(im)

    def __getattr__(self, ad):
        return getattr(self.d, ad)

    @staticmethod
    def _saydam(degerler):
        return any(isinstance(r, tuple) and len(r) == 4 and r[3] < 255 for r in degerler)

    def _katman(self, kutu, ciz):
        x0, y0 = max(0, math.floor(kutu[0])), max(0, math.floor(kutu[1]))
        x1, y1 = min(self.im.width, math.ceil(kutu[2])), min(self.im.height, math.ceil(kutu[3]))
        if x1 <= x0 or y1 <= y0:
            return
        k = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        ciz(ImageDraw.Draw(k), x0, y0)
        self.im.alpha_composite(k, (x0, y0))

    def text(self, xy, s, *a, **kw):
        if self.im.mode != "RGBA" or not self._saydam(list(a) + list(kw.values())):
            return self.d.text(xy, s, *a, **kw)
        bkw = {k: v for k, v in kw.items() if k in ("font", "anchor", "spacing", "align", "direction", "features",
                                                    "language", "stroke_width", "embedded_color")}
        b = self.d.textbbox(xy, s, *a[:1], **bkw)
        pay = 2 + int(kw.get("stroke_width", 0))
        self._katman((b[0] - pay, b[1] - pay, b[2] + pay, b[3] + pay),
                     lambda kd, ox, oy: kd.text((xy[0] - ox, xy[1] - oy), s, *a, **kw))

    def _sekil(self, ad, xy, a, kw):
        if self.im.mode != "RGBA" or not self._saydam(list(a) + list(kw.values())):
            return getattr(self.d, ad)(xy, *a, **kw)
        duz = []
        for v in xy:
            duz.extend(v) if isinstance(v, (tuple, list)) else duz.append(v)
        xs, ys = duz[0::2], duz[1::2]
        pay = 2 + (kw.get("width") or next((v for v in a if isinstance(v, (int, float)) and not isinstance(v, bool)), 1))
        noktalar = lambda ox, oy: [(x - ox, y - oy) for x, y in zip(xs, ys)]
        self._katman((min(xs) - pay, min(ys) - pay, max(xs) + pay, max(ys) + pay),
                     lambda kd, ox, oy: getattr(kd, ad)(noktalar(ox, oy), *a, **kw))

    def rectangle(self, xy, *a, **kw): self._sekil("rectangle", xy, a, kw)
    def rounded_rectangle(self, xy, *a, **kw): self._sekil("rounded_rectangle", xy, a, kw)
    def ellipse(self, xy, *a, **kw): self._sekil("ellipse", xy, a, kw)
    def line(self, xy, *a, **kw): self._sekil("line", xy, a, kw)
    def polygon(self, xy, *a, **kw): self._sekil("polygon", xy, a, kw)
    def arc(self, xy, *a, **kw): self._sekil("arc", xy, a, kw)
    def pieslice(self, xy, *a, **kw): self._sekil("pieslice", xy, a, kw)
    def chord(self, xy, *a, **kw): self._sekil("chord", xy, a, kw)


def yaz_saydam(tuval, xy, s, f, renk, ar=0):
    """Yarı saydam yazı, opak tuvale (bkz. `Cizim`)."""
    yaz(Cizim(tuval), xy, s, f, renk, ar)


def kapla(im, w, h):
    s = max(w / im.width, h / im.height)
    r = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x, y = (r.width - w) // 2, (r.height - h) // 2
    return r.crop((x, y, x + w, y + h))


_ton = np.linspace(0, 1, 256)
# siyah-beyaz görselin tonu (2026-10-30; önce nötre yakın gri): gölge koyu kahve, ışık krem
# Kimlik kendi tonunu verebilir (2026-11-16): KIMLIK["ton"] = {"golge": (r,g,b), "isik": (r,g,b), "gama": (gr,gg,gb)}
_TON = KIMLIK.get("ton") or dict(golge=(16, 13, 11), isik=(244, 233, 210), gama=(0.96, 1.0, 1.08))
TON_LUT = np.stack([g0 + (g1 - g0) * _ton ** ga for g0, g1, ga in zip(_TON["golge"], _TON["isik"], _TON["gama"])],
                   -1).astype(np.uint8)
TON_LUT_CV = TON_LUT.reshape(256, 1, 3)                                                        # cv2.LUT biçimi


def renkli_mi(im):
    """Gerçek renkli görsel mi (tablo, harita, renkli fotoğraf)? Sepya ya da tek renkli baskı renksiz sayılır: Lab'da
    a, b kanalları kendi ortalamaları çevresinde dar dağılıyorsa tek renk."""
    if A.RENKLI_KLIPLER_SIYAH_BEYAZ:
        return False
    k = im.convert("RGB"); k.thumbnail((160, 160))
    lab = cv2.cvtColor(np.asarray(k), cv2.COLOR_RGB2LAB).astype(np.float32)
    return float(np.hypot(lab[..., 1].std(), lab[..., 2].std())) > 7.0


def soluk_renk(rgb):
    """Renkli görselin hat tonu: doygunluk %60, sıcak denge, siyahlar hafif açık. uint8 dizi → uint8 dizi."""
    x = rgb.astype(np.float32)
    lum = (x @ np.float32([0.299, 0.587, 0.114]))[..., None]
    x = (lum + 0.6 * (x - lum)) * np.float32(KIMLIK.get("denge", (0.979, 0.95, 0.855))) + 8
    return np.clip(x, 0, 255).astype(np.uint8)


def _pil_kutu_matrisi(kutu, w, h):
    """PIL Image.transform(EXTENT, kutu) eşlemesi, OpenCV'nin piksel merkezi kuralıyla (ters eşleme matrisi)."""
    x0, y0, x1, y1 = kutu
    sx, sy = (x1 - x0) / w, (y1 - y0) / h
    return np.float32([[sx, 0, x0 + 0.5 * sx - 0.5], [0, sy, y0 + 0.5 * sy - 0.5]])


def kutu_donustur(dizi, kutu, w, h, kubik=True):
    """img.transform((w, h), Image.EXTENT, kutu, BICUBIC|BILINEAR) eşdeğeri (numpy dizisi → dizi); kutunun dışı 0."""
    return cv2.warpAffine(dizi, _pil_kutu_matrisi(kutu, w, h), (w, h),
                          flags=(cv2.INTER_CUBIC if kubik else cv2.INTER_LINEAR) | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


# Önbellekler sınırlı: render işçisi planları sırayla gezer; sınırsız önbellek 11 işçide GB'larca bellek tutuyordu.
@lru_cache(16)
def foto_gri(yol):
    return ImageOps.autocontrast(ImageOps.grayscale(Image.open(yol)), cutoff=1)


@lru_cache(16)
def foto(yol, kagit=False):
    """Fotoğrafın hat tonundaki hali: renkli görsel soluk/sıcak renk, siyah-beyaz görsel sıcak ton (kâğıt zeminde de)."""
    im = Image.open(yol)
    if renkli_mi(im):
        return Image.fromarray(soluk_renk(np.asarray(ImageOps.autocontrast(im.convert("RGB"), cutoff=0.5))))
    return Image.fromarray(TON_LUT[np.asarray(foto_gri(yol))])


@lru_cache(8)
def foto_kucuk(yol):
    """Arşiv planı için fotoğrafın tonlu hali, en büyük zoom'da bile kadrajı ~1,1 kat örnekleyecek boyuta alan
    ortalamasıyla bir kez küçültülmüş (4 kat büyütülmüş orijinalin her karede örtüşmeli küçültülmesi yerine).
    Döner: (RGB dizi, x ölçeği, y ölçeği)."""
    p = foto(yol)
    w0 = min(p.width, p.height * ARSIV_W / H)
    s = min(1.0, 1.1 * ARSIV_W * A.ZOOM_AZAMI / w0)
    dizi = np.asarray(p)
    if s < 1.0:
        dizi = cv2.resize(dizi, (max(1, round(p.width * s)), max(1, round(p.height * s))), interpolation=cv2.INTER_AREA)
    return dizi, dizi.shape[1] / p.width, dizi.shape[0] / p.height


def foto_duzeni(w, h):
    """Arşiv fotoğrafı tam kadraj mı kart mı: dar/dikey fotoğraf kırpılmaz, koyu kâğıt zeminde kart olur."""
    return "tam" if w / h >= A.TAM_KADRAJ_ORAN else "kart"


def medya(oge, i):
    return CTX["cozum"][f"{oge['sahne']['id']}.{i}"]


# ------------------------------------------------------------------ arşiv kliplerini okuma
class KlipOkuyucu:
    """Hazırlanmış (kırpılmış, 25 fps; siyah-beyazsa gri, renkliyse tonlanmış RGB) klipten sıralı kare okur; geri
    sarma/atlama olursa yeniden başlatır."""

    def __init__(self, yol, w, h, fps, renkli=False):
        self.yol, self.w, self.h, self.fps, self.k = yol, w, h, fps, 3 if renkli else 1
        self.proc, self.sira = None, 0
        self.son = np.zeros((h, w, 3) if renkli else (h, w), np.uint8)

    def _baslat(self, i):
        if self.proc:
            self.proc.kill()
        self.proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", f"{i / self.fps:.3f}", "-i", self.yol,
                                      "-f", "rawvideo", "-pix_fmt", "rgb24" if self.k == 3 else "gray", "-"],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.sira = i

    def kare(self, i):
        if self.proc is None or i < self.sira or i > self.sira + 60:
            self._baslat(i)
        n = self.w * self.h * self.k
        while self.sira <= i:
            b = self.proc.stdout.read(n)
            if len(b) < n:
                break                       # klip bitti: son kareyi tut
            self.son = np.frombuffer(b, np.uint8).reshape((self.h, self.w, 3) if self.k == 3 else (self.h, self.w))
            self.sira += 1
        return self.son


_okuyucular = {}


def klip_karesi(yol, t, w=None, renkli=False):
    o = _okuyucular.get(yol)
    if o is None:
        o = _okuyucular[yol] = KlipOkuyucu(yol, w or KLIP_KAPI_W, H, A.FPS, renkli)
    return o.kare(max(0, int(round(t * A.FPS))))


# ------------------------------------------------------------------ dokular
def gurultu(w, h, tohum, oktavlar=((8, 5, 1.0), (24, 14, .5), (80, 45, .25), (320, 180, .12))):
    rng = np.random.default_rng(tohum)
    acc = np.zeros((h, w), np.float32)
    for gw, gh, a in oktavlar:
        n = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += a * np.asarray(n, np.float32) / 255
    return (acc - acc.min()) / (acc.max() - acc.min())


@lru_cache(None)
def doku(tur):
    n = gurultu(W + ui(160), H + ui(90), 7 if tur == "koyu" else 11)
    if tur == "koyu":                                    # kimlik zemin tonunu verebilir: KIMLIK["koyu"] / ["krem"] = çarpanlar
        b = 50 + 34 * (n - 0.5); rgb = np.stack([b * c for c in KIMLIK.get("koyu", (1.02, 1, 0.97))], -1)
    else:
        b = 222 + 26 * (n - 0.5); rgb = np.stack([b * c for c in KIMLIK.get("krem", (1, 0.965, 0.89))], -1)
    return np.clip(rgb, 0, 255).astype(np.uint8)


@lru_cache(8)
def _zemin_dizi(tur):
    """Kart/pano zemini (2026-11-11, kullanıcı seçimi "1 + 2 + 5 karışık"): "koyu" (koyu doku), "krem" (krem kâğıt,
    kenarlara doğru hafif koyulaşır) ya da "harita:<parşömen dosyası>" (videonun kendi haritası; bulanık, soluk,
    karartılmış). Koyu ahşap ve yeşil çuha denendi, reddedildi."""
    if tur.startswith("harita:"):
        return _harita_zemini(tur[7:])
    if tur == "koyu" and KIMLIK.get("koyu_zemin"):
        return _radyal_zemin(**KIMLIK["koyu_zemin"])
    ox, oy = ui(80), ui(45)
    a = np.ascontiguousarray(doku(tur)[oy:oy + H, ox:ox + W])
    if tur != "koyu":
        a = (a.astype(np.float32) * (0.80 + 0.20 * _zemin_vinyet())).astype(np.uint8)
    return a


@lru_cache(None)
def _zemin_vinyet():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.clip(1 - np.hypot((xx - W / 2) / (W * 0.75), (yy - H / 2) / (H * 0.75)) ** 2.2 * 0.55, 0, 1)[..., None]


def _radyal_zemin(ic, dis, gren=3.5, odak=(0.42, 0.45), yay=0.85):
    """Kimliğin koyu zemini (2026-11-17, C: "derin petrol"): merkezden kenara renk geçişi + ince sabit gren."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.hypot((xx / W - odak[0]) / yay, (yy / H - odak[1]) / (yay * 0.75)), 0, 1)[..., None]
    a = np.array(ic, np.float32) * (1 - d) + np.array(dis, np.float32) * d
    a += np.random.default_rng(1).normal(0, gren, (H, W))[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


def _harita_zemini(yol):
    im = Image.open(yol).convert("RGB")
    w, h = im.size
    cw = min(w, h * W / H) * 0.45; ch = cw * H / W        # kırpımın ortası (rotanın çevresi)
    im = im.crop((int(w / 2 - cw / 2), int(h / 2 - ch / 2), int(w / 2 + cw / 2), int(h / 2 + ch / 2))).resize((W, H), Image.LANCZOS)
    a = cv2.GaussianBlur(np.asarray(im), (0, 0), u(5)).astype(np.float32)
    ton = KIMLIK.get("harita_zemin_ton")
    if ton:                                                # kimliğin iki tonu (C: petrol "soluk harita", 2026-11-17)
        g = a.mean(-1, keepdims=True) / 255
        a = np.array(ton[0], np.float32) + g * (np.array(ton[1], np.float32) - np.array(ton[0], np.float32))
        a *= 0.40 + 0.60 * _zemin_vinyet()
        a += np.random.default_rng(2).normal(0, 2.5, (H, W))[..., None]
        return np.clip(a, 0, 255).astype(np.uint8)
    a = a.mean(-1, keepdims=True) * 0.55 + a * 0.45       # soluk
    return np.clip(a * 0.42 * (0.55 + 0.45 * _zemin_vinyet()), 0, 255).astype(np.uint8)


def zemin_turu(oge, krem_olur=False):
    """Sahnenin zemini: senaryoda `"zemin": "koyu" | "krem" | "harita"`; yazılmamışsa rakam sahnesi krem, diğerleri
    koyu. Açık renk yazı taşıyan sahnelerde (arşiv kart planı, kişi) krem kullanılmaz. "harita" yalnız videoda harita
    sahnesi varsa (en son haritanın altlığı; render.hazirla → CTX["harita"]["_zemin"]), yoksa koyu."""
    sh = oge["sahne"]
    # kimlik varsayılanı (C, 2026-11-17: "harita" — videoda harita varsa koyu kartların arkası soluk petrol harita)
    z = sh.get("zemin") or ("krem" if sh["tip"] == "rakam" and krem_olur else KIMLIK.get("varsayilan_zemin", "koyu"))
    if z == "harita":
        yol = (CTX.get("harita") or {}).get("_zemin", {}).get(sh["id"])
        return "harita:" + yol if yol else "koyu"
    return z if (z == "koyu" or krem_olur) else "koyu"


def zemin(tur, t=0):
    """Kâğıt zemin. Durağan (2026-10-30; önce yavaşça kayıyordu): kart ve pano sahneleri kıpırdamaz."""
    return Image.fromarray(_zemin_dizi(tur).copy())


def kamera(img, z, dx=0.0, dy=0.0):
    if z <= 1.0005 and not dx and not dy:
        return img
    cw, ch = W / z, H / z
    x0, y0 = (W - cw) / 2 + dx * (W - cw) / 2, (H - ch) / 2 + dy * (H - ch) / 2
    # tuvaller opak: dönüşüm RGB'de (4 kanala göre ~%30 hızlı); dönen görüntü RGB
    return Image.fromarray(kutu_donustur(np.asarray(img.convert("RGB")), (x0, y0, x0 + cw, y0 + ch), W, H))


# ------------------------------------------------------------------ ortak öğeler
@lru_cache(None)
def kart_sprite(yol, max_w, max_h, aci, kagit=False):
    """Beyaz çerçeveli kart. max_w/max_h tasarım birimindedir. Fotoğraf hiç kırpılmaz, tamamı sığdırılır."""
    kenar, pad = ui(9), ui(40)
    p = foto(yol, kagit)
    s = min((u(max_w) - 2 * kenar) / p.width, (u(max_h) - 2 * kenar) / p.height)
    p = p.resize((max(1, round(p.width * s)), max(1, round(p.height * s))), Image.LANCZOS)
    cw, ch = p.width + 2 * kenar, p.height + 2 * kenar
    spr = Image.new("RGBA", (cw + 2 * pad, ch + 2 * pad), (0, 0, 0, 0))
    gl = Image.new("L", spr.size, 0)
    ImageDraw.Draw(gl).rectangle((pad + u(6), pad + u(9), pad + cw + u(6), pad + ch + u(9)), fill=170)
    spr.paste((0, 0, 0, 255), (0, 0), gl.filter(ImageFilter.GaussianBlur(u(9))))
    kart = Image.new("RGBA", (cw, ch), (243, 241, 235, 255))
    kart.paste(p, (kenar, kenar))
    spr.alpha_composite(kart, (pad, pad))
    return spr.rotate(aci, Image.BICUBIC, expand=True), ch


def yerlestir(tuval, spr, cx, cy, olcek=1.0, alfa=1.0):
    """cx, cy çıktı pikselinde."""
    if alfa <= 0:
        return
    if abs(olcek - 1) > 1e-3:
        spr = spr.resize((max(1, round(spr.width * olcek)), max(1, round(spr.height * olcek))), Image.BILINEAR)
    if alfa < 1:
        spr = spr.copy(); spr.putalpha(spr.getchannel("A").point(lambda v: int(v * alfa)))
    tuval.alpha_composite(spr, (round(cx - spr.width / 2), round(cy - spr.height / 2)))


def kart_dusur(tuval, yol, max_w, max_h, aci, cx, cy, gecen, kagit=False):
    """Konum ve boyutlar tasarım birimindedir. Döner: kartın çıktı pikselindeki (genişlik, yükseklik) ya da None."""
    if gecen < 0:
        return None
    spr, ch = kart_sprite(yol, max_w, max_h, aci, kagit)
    p = yumusak_cik(gecen / 0.45)
    yerlestir(tuval, spr, u(cx), u(cy - 18 * (1 - p)), 1.22 - 0.22 * p, k01(gecen / 0.2))
    return spr.width - 2 * ui(40), ch


def _orta(f, s, kutu_h):
    """Yazının kutu içinde dikey ortalanması için üst boşluk (harflerin gerçek sınırına göre)."""
    b = f.getbbox(s or "H")
    return (kutu_h - (b[3] - b[1])) / 2 - b[1]


def kunye_plakasi(tuval, kunye, x, y, gecen):
    """Görsel künyesi: koyu plaka, başlık serif + alt satır italik. Yalnız senaryoda `kunye` yazılmışsa çizilir (bilgisi
    kesin olmayan görselde plaka yok). x, y plakanın sol üstü, çıktı pikselinde (tuval şeritse şeride göre)."""
    if not kunye or gecen < 0 or not kunye.get("baslik"):
        return False
    a = k01(gecen / 0.35)
    # 2026-11-11: yazılar %18 büyüdü (17/13 → 20/15,5 birim; telefonda okunmuyordu — kullanıcı onayı)
    bf, af = font(SERIF, 20, INCE), font(ITALIK, 15.5, 400)
    b, alt = kunye["baslik"], kunye.get("alt", "")
    tw = max(yazi_g(b, bf), yazi_g(alt, af) if alt else 0)
    h = u(54 if alt else 36)
    d = Cizim(tuval)
    d.rectangle((x, y, x + tw + u(26), y + h), fill=(12, 11, 10, int(226 * a)))
    yaz(d, (x + u(13), y + u(6)), b, bf, (243, 239, 231, int(255 * a)))
    if alt:
        yaz(d, (x + u(13), y + u(31)), alt, af, (198, 191, 180, int(255 * a)))
    return True


def yazim_orani(gecen, metin, sure=None, hiz=30.0):
    """Daktilo: kaç karakter görünür. sure verilirse yazı o sürede (söylendiği aralıkta) biter; yoksa hiz kr/sn."""
    if gecen < 0 or not metin:
        return 0
    sure = max(0.3, min(sure, len(metin) / 14)) if sure else len(metin) / hiz
    return int(k01(gecen / sure) * len(metin) + 0.999)


def soylenme(oge, metin, yedek):
    """Ekran yazısının söylendiği (bas, sure); söylenmiyorsa (yedek, None)."""
    z = metin_zamani(oge, metin)
    return (z[0], z[1] - z[0]) if z else (yedek, None)


def tarih_anlari(oge, tarih):
    """Tarih etiketinin zaman çizelgesi: [(başlangıç, metin, yazım süresi)] sıralı. `tarih` tek metin (sahne boyunca
    kalır) ya da [{"metin": "SEPTEMBER 24, 1946"}, {"metin": "OCTOBER 18, 1946", "ipucu": "October"}, {"metin": "",
    "ipucu": "Greece"}] (2026-11-11): her etiket ipucusunda / söylendiği anda öncekinin yerini alır, BOŞ metin etiketi
    kaldırır (etiket sonraki planın görselini yanlış tarihlemesin: Rumeli Hisarı üstünde "MOSCOW, 1970s")."""
    if not tarih:
        return []
    if isinstance(tarih, str):
        tarih = [dict(metin=tarih)]
    out = []
    for i, e in enumerate(tarih):
        e = e if isinstance(e, dict) else dict(metin=e)
        m, yedek = e.get("metin") or "", 0.5 + 4.0 * i
        if not oge:
            t0, sure = yedek, None
        elif e.get("ipucu"):
            t0, sure = ipucu_zamani(oge, e["ipucu"], yedek), None
        elif m:
            t0, sure = soylenme(oge, m, yedek)
            if i == 0 and t0 > 0.4 * oge["sure"]:      # yalnız yer adı sahne sonunda geçiyorsa: açılışta göster
                t0, sure = 0.5, None
        else:
            t0, sure = yedek, None
        out.append((t0 - 0.1, m, sure))
    return sorted(out, key=lambda x: x[0])


def tarih_araliklari(oge, tarih):
    """Tarih etiketinin ekranda olduğu aralıklar [(bas, son)], sahne içi sn (son: sahne sonu için None)."""
    anlar, out = tarih_anlari(oge, tarih), []
    for i, (t0, m, _) in enumerate(anlar):
        if m:
            out.append((t0, anlar[i + 1][0] if i + 1 < len(anlar) else None))
    return out


def tarih_etiketi(tuval, metin, t, oge=None, oy=0):
    """Sağ üst yıl/tarih kutusu (koyu kutu, serif): anlatımda söylendiği anda belirir ve o sürede yazılır (söylenmiyorsa
    sahne başı +0,5). metin: tek metin ya da liste (bkz. tarih_anlari). oy: tuval karenin y=oy satırından başlayan bir
    şeritse. Döner: bir şey çizildi mi."""
    anlar = tarih_anlari(oge, metin)
    i = max((j for j, x in enumerate(anlar) if t >= x[0]), default=None)
    if i is None:
        return False
    t0, metin, sure = anlar[i]
    if metin:
        a, n = k01((t - t0) / 0.25), None
    else:                                                # kaldırma: önceki etiket 0,25 sn'de söner
        a = 1 - k01((t - t0) / 0.25)
        metin = next((x[1] for x in reversed(anlar[:i]) if x[1]), "")
        n = len(metin)
    if a <= 0 or not metin:
        return False
    f = font(SERIF, 22, INCE)                            # 2026-11-11: 19 → 22 birim
    d = Cizim(tuval)
    bh = u(37)
    x1 = W - u(58); x0 = x1 - yazi_g(metin, f, 0.6) - u(24)
    d.rectangle((x0, u(46) - oy, x1, u(46) - oy + bh), fill=(12, 11, 10, int(226 * a)))
    if n is None:
        n = yazim_orani(t - t0, metin, sure)
    yaz(d, (x0 + u(12), u(46) - oy + _orta(f, metin, bh)), metin[:n], f, (243, 239, 231, int(255 * a)), 0.6)
    return True


def etiket_kutusu(metin, cy=612, x0=None):
    """Vurgu etiketinin kutusu (x, y, w, h), çıktı pikselinde."""
    bw, bh = int(yazi_g(buyuk(metin), font(SERIF, 22, KALIN), 1.2) + u(28)), ui(36)
    x = int((W - bw) / 2) if x0 is None else int(min(x0, W - bw - u(40)))
    return x, int(u(cy) - bh / 2), bw, bh


def _goreli_parlaklik(rgb):
    c = np.asarray(rgb, np.float32) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c @ np.float32([0.2126, 0.7152, 0.0722]))


VURGU_PARLAKLIK = _goreli_parlaklik(KIRMIZI)
_KONTUR = {}                                            # (sahne, plan) → kontur gerekli mi


def kontur_gerekli_mi(dizi, kutu):
    """Vurgu kutusu altındaki görüntüden ayrışıyor mu: WCAG kontrast oranı 1,8'in altındaysa (orta tonlu sıcak sepya
    üstünde altın kutu kaybolur) kutuya ince koyu kontur + yumuşak gölge eklenir (renk değişmez; kullanıcı kararı)."""
    x, y, w, h = kutu
    bolge = dizi[max(0, y - ui(6)):y + h + ui(6), max(0, x - ui(6)):x + w + ui(6)]
    if not bolge.size:
        return False
    z = _goreli_parlaklik(bolge.reshape(-1, 3).mean(0))
    a, b = max(z, VURGU_PARLAKLIK), min(z, VURGU_PARLAKLIK)
    return (a + 0.05) / (b + 0.05) < 1.8


def altbant_listesi(sh):
    """Sahnenin vurgu etiketleri: `altbant` tek metin ya da [{"metin", "ipucu"}, …] (sırayla birbirinin yerini alır)."""
    a = sh.get("altbant")
    if not a:
        return []
    return [dict(metin=a)] if isinstance(a, str) else [x if isinstance(x, dict) else dict(metin=x) for x in a]


def aktif_altbant(oge, t):
    """t anında gösterilen vurgu etiketi: (metin, başlangıç) ya da None. Liste verilmişse her etiket kendi ipucu/söylenme
    anında gelir ve bir sonrakine kadar kalır (referans: kapanışta art arda SUBSCRIBE / NEXT … etiketleri)."""
    liste = altbant_listesi(oge["sahne"])
    if not liste:
        return None
    anlar = []
    for i, e in enumerate(liste):
        if e.get("ipucu"):
            t0 = ipucu_zamani(oge, e["ipucu"], 0.8 + 3.0 * i) - 0.1
        else:
            t0 = soylenme(oge, e["metin"], 0.8 + 3.0 * i)[0] - 0.1
        anlar.append((t0, e["metin"]))
    anlar.sort()
    secili = None
    for t0, metin in anlar:
        if t >= t0:
            secili = (metin, t0)
    if secili and not secili[0]:                         # boş metin: etiket kalkar (söz başka kişinin portresine taşmasın)
        return None
    return secili if secili else ((anlar[0][1], anlar[0][0]) if anlar[0][1] else None)


def alt_bant(tuval, metin, t, oge=None, oy=0, cy=612, x0=None, kontur=False, t0=None):
    """Vurgu etiketi (tez cümlesi): küçük serif büyük harf, vurgu renginde kutu; söylendiği anda kutu soldan sağa
    açılır (0,22 sn; söylenmiyorsa +0,8 sn). cy: kutunun dikey merkezi (tasarım birimi); x0: sol kenar (çıktı pikseli,
    verilmezse ortalanır; kart planında kartın sağı). kontur: zeminden ayrışmıyorsa koyu kontur + gölge.
    t0: başlangıç anı (aktif_altbant verir); oy: tuval şeritse başlangıcı."""
    if not metin:
        return False
    if t0 is None:
        t0 = (soylenme(oge, metin, 0.8)[0] - 0.1) if oge else 0.8
    p = yumusak_cik((t - t0) / 0.22)
    if p <= 0:
        return False
    f = font(SERIF, 22, KALIN)
    s = buyuk(metin)
    x, y, bw, bh = etiket_kutusu(metin, cy, x0)
    acik = max(1, int(bw * p))
    if kontur:
        pay = ui(8)
        golge = Image.new("RGBA", (acik + 2 * pay, bh + 2 * pay), (0, 0, 0, 0))
        ImageDraw.Draw(golge).rectangle((pay, pay + ui(2), pay + acik, pay + bh + ui(2)), fill=(10, 8, 6, 150))
        tuval.alpha_composite(golge.filter(ImageFilter.GaussianBlur(u(4))), (x - pay, y - pay - oy))
    katman = Image.new("RGBA", (bw, bh), (*KIRMIZI, 242))
    d = ImageDraw.Draw(katman)
    yaz(d, (u(14), _orta(f, s, bh)), s, f, (*VURGU_YAZI, 255), 1.2)
    katman = katman.crop((0, 0, acik, bh))
    if kontur:
        ImageDraw.Draw(katman).rectangle((0, 0, acik - 1, bh - 1), outline=(20, 16, 11, 255), width=max(1, ui(1.5)))
    tuval.alpha_composite(katman, (x, y - oy))
    return True


# ------------------------------------------------------------------ sahneler
def arsiv_zoom(tl, sure):
    """Plan süresinden bağımsız sabit hız (A.ZOOM_HIZ/sn); ilk 0,5 sn yumuşak kalkış, üst sınır A.ZOOM_AZAMI."""
    tt = tl - 0.25 + 0.25 * (1 - min(1.0, tl / 0.5)) ** 2 if tl < 0.5 else tl - 0.25
    return min(A.ZOOM_AZAMI, 1.0 + A.ZOOM_HIZ * max(0.0, tt))


def arsiv_yon(oge, plan):
    # Python'un hash()'i her süreçte rastgele tohumlanır: yön işçiden işçiye (ve yüz kontrolüyle render arasında)
    # değişiyordu. crc32 her süreçte aynı.
    return 1 if zlib.crc32(f"{oge['sahne']['id']}.{plan['i']}".encode()) % 2 else -1


def kapla_yuz(im, w, h, kutular):
    """kapla() gibi ama yüze göre: yüz üst üçte birde, yüzsüz dikeyde üstten."""
    kutu = yuz.kirp_kutusu(im.width, im.height, w / h, 1.0, yuz.piksele(kutular or [], im.width, im.height))
    if yuz.tasiyor_mu(kutu, im.width, im.height):        # başlık arka planı bulanık: taşma yerine kaplama yeterli
        return kapla(im, w, h)
    return im.transform((w, h), Image.EXTENT, kutu, Image.BICUBIC)


@lru_cache(None)
def _kapi_maskesi(w, h):
    """Projektör kapısı: yuvarlak köşeli, kenarı yumuşak maske (0..1 float32: cv2.blendLinear biçimi)."""
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((u(10), u(8), w - u(10), h - u(8)), radius=u(30), fill=255)
    return np.ascontiguousarray(np.asarray(m.filter(ImageFilter.GaussianBlur(u(9))), np.float32) / 255)


@lru_cache(None)
def _koyu_zemin():
    """Kapı ve sığdırma zemini: koyu kâğıt dokusu, iyice karartılmış (bulanık görüntü kopyası yerine)."""
    return np.ascontiguousarray((_zemin_dizi("koyu").astype(np.float32) * 0.42).astype(np.uint8))


def plan_duzeni(m):
    """Arşiv planının düzeni: "klip" (hareketli film), "tam" (tam kadraj fotoğraf) ya da "kart" (dar/dikey fotoğraf)."""
    if m["tur"] == "klip":
        return "klip"
    if m.get("duzen") in ("tam", "kart"):                  # senaryo zorlaması (ör. yüzü büyük geniş kartpostal)
        return m["duzen"]
    p = foto(m["yol"])
    return foto_duzeni(p.width, p.height)


def _kart_acisi(oge, plan):
    return ((zlib.crc32(f"{oge['sahne']['id']}.{plan['i']}k".encode()) % 33) - 16) / 10     # −1,6° … +1,6°


def _yazi_araligi(oge):
    """Sahnenin yazı katmanının (vurgu etiketi, satırlar, büyük yazı) ekranda olduğu aralık (sahne içi sn) ya da None."""
    sh = oge["sahne"]
    bas, son = [], 0.0
    ab = []
    for i, e in enumerate(altbant_listesi(sh)):
        ab.append((ipucu_zamani(oge, e["ipucu"], 0.8 + 3.0 * i) - 0.1 if e.get("ipucu")
                   else soylenme(oge, e["metin"], 0.8 + 3.0 * i)[0] - 0.1, e["metin"]))
    if ab:
        ab.sort()
        bas += [x[0] for x in ab if x[1]]
        son = math.inf if ab[-1][1] else ab[-1][0]     # son öğe boşsa etiket orada kalkar
    for i, e in enumerate(sh.get("satirlar") or []):
        bas.append(_yazi_zamani(oge, e, 0.8 + 1.6 * i))
        son = max(son, _satir_sonu(oge))
    if sh.get("buyuk_yazi"):
        e = sh["buyuk_yazi"]; t0 = _yazi_zamani(oge, e, 1.0)
        bas.append(t0); son = max(son, t0 + e["sure"] + 0.35 if e.get("sure") else math.inf)
    return (min(bas), son) if bas else None


def _kart_yer(oge, plan=None):
    """Kart planında kartın yatay merkezi ve en büyük genişliği (tasarım birimi). Planda yazı katmanı (vurgu etiketi,
    yığılan satırlar, büyük yazı) görünüyorsa kart sola kayar ve yazının sığacağı kadar daralır (2026-11-01: geniş
    kartta etiket kartın üstüne biniyor, satırlar kadrajdan taşıyordu); yazının henüz gelmediği ya da kalktığı planda
    kart ortada durur (sağ yarı boş kalmasın)."""
    sh = oge["sahne"]
    ara = _yazi_araligi(oge)
    if ara is None or (plan is not None and (plan["bas"] + plan["sure"] <= ara[0] or plan["bas"] >= ara[1] - 0.5)):
        return 640, 900
    gerek = 0.0                                          # yazının istediği genişlik (tasarım birimi)
    for e in altbant_listesi(sh):
        gerek = max(gerek, etiket_kutusu(e["metin"], 612, 0)[2] / OLCEK + 34)
    if sh.get("satirlar"):
        f = font(SERIF, 30, INCE)
        gerek = max(gerek, min(560, 0.75 * max(yazi_g(e["metin"], f) for e in sh["satirlar"]) / OLCEK) + 100)
    if sh.get("buyuk_yazi"):
        e = sh["buyuk_yazi"]
        gerek = max(gerek, min(480, 0.75 * yazi_g(e["metin"], font(SERIF, int(e.get("boy", 96)), KALIN), 1) / OLCEK) + 120)
    sol = 60                                             # kartın sol kenarı
    gen = max(420, min(800, 1280 - 40 - gerek - sol))
    return sol + gen / 2, gen


def _sigdir_font(ad, boy, kalinlik, metinler, genislik, ar=0):
    """Metinlerin en genişi `genislik` pikseli aşıyorsa yazı boyunu küçültür (en az %60)."""
    f = font(ad, boy, kalinlik)
    en = max(yazi_g(m, f, ar) for m in metinler) if metinler else 0
    if en > genislik:
        f = font(ad, max(int(boy * 0.6), int(boy * genislik / en)), kalinlik)
    return f


@lru_cache(4)
def _kart_plan_sabit(yol, aci, cx, gen, ztur="koyu"):
    """Kart planının düşüş bittikten sonraki durağan karesi (her karede yeniden birleştirilmez)."""
    tuval = zemin(ztur).convert("RGBA")
    kart_dusur(tuval, yol, gen, 600, aci, cx, 352, 10.0)
    return np.asarray(tuval.convert("RGB"))


def _arsiv_plan(oge, plan, t):
    """Arşiv planı: tam kadraj fotoğraf (yüze göre kırpma + çok yavaş zoom), koyu kâğıtta durağan kart ya da 4:3
    film için koyu zeminde projektör kapısı. Döner: H×W×3 uint8 dizi (yazılabilir)."""
    m = medya(oge, plan["i"])
    tl = t - plan["bas"]
    duzen = plan_duzeni(m)
    if duzen == "klip":
        kw = m.get("hazir_w") or KLIP_KAPI_W
        if m.get("renkli"):
            ana = klip_karesi(m["hazir"], tl, kw, True)          # renkli film hazırlanırken tonlandı
        else:
            g = klip_karesi(m["hazir"], tl, kw)
            ana = cv2.LUT(cv2.merge((g, g, g)), TON_LUT_CV)
        if kw >= W:
            return ana.copy()
        tuval = _koyu_zemin().copy()
        ag, x0 = _kapi_maskesi(kw, H), (W - kw) // 2
        tuval[:, x0:x0 + kw] = cv2.blendLinear(ana, np.ascontiguousarray(tuval[:, x0:x0 + kw]), ag, 1 - ag)
        return tuval
    if duzen == "kart":
        aci, (cx, gen) = _kart_acisi(oge, plan), _kart_yer(oge, plan)
        if tl >= 0.5 or plan.get("cozulme"):             # çözülmeyle gelen kart düşmez: çözülme kendi geçişidir
            return _kart_plan_sabit(m["yol"], aci, cx, gen, zemin_turu(oge)).copy()
        tuval = zemin(zemin_turu(oge)).convert("RGBA")
        kart_dusur(tuval, m["yol"], gen, 600, aci, cx, 352, tl)
        return np.asarray(tuval.convert("RGB")).copy()
    # tam kadraj: plan boyunca kesintisiz çok yavaş zoom (2026-10-30: kadraj bölümleri arasındaki sert kesmeler
    # sıçrama gibi görünüyordu; kullanıcı "anlık geçiş" diye şikâyet etti)
    return tam_kadraj(m, arsiv_zoom(tl, plan["sure"]), arsiv_yon(oge, plan))


def tam_kadraj(m, z, yon):
    """Fotoğrafın tam kadraj kırpımı, z yakınlıkta; kırpma yüze göre: yüz üst üçte birlik çizgide (motor/yuz.py).
    Yüz çok büyükse fotoğraf sığdırılır, taşan kısım koyu kâğıt. Döner: H×W×3 uint8 dizi."""
    p = foto(m["yol"])
    dizi, olx, oly = foto_kucuk(m["yol"])
    kutu = yuz.kirp_kutusu(p.width, p.height, W / H, z, yuz.piksele(m.get("yuzler") or [], p.width, p.height), yon)
    kk = (kutu[0] * olx, kutu[1] * oly, kutu[2] * olx, kutu[3] * oly)        # küçültülmüş fotoğrafın koordinatı
    ana = kutu_donustur(dizi, kk, W, H)
    if yuz.tasiyor_mu(kutu, p.width, p.height):
        alfa = kutu_donustur(np.full(dizi.shape[:2], 255, np.uint8), kk, W, H, kubik=False).astype(np.float32) / 255
        ana = cv2.blendLinear(ana, _koyu_zemin(), alfa, 1 - alfa)
    return ana


def _yazi_zamani(oge, e, yedek):
    """Yazı öğesinin başlangıcı: sabit `bas`, yoksa `ipucu` kelimesi, yoksa metnin söylendiği an, yoksa yedek."""
    if e.get("bas") is not None:
        return float(e["bas"])
    if e.get("ipucu"):
        return ipucu_zamani(oge, e["ipucu"], yedek) - 0.1
    return soylenme(oge, e.get("metin", ""), yedek)[0] - 0.1


@lru_cache(None)
def _leke_sprite(w, h):
    """Yazı arkası yumuşak koyu leke (okunurluk); w, h çıktı pikselinde."""
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse((w * 0.08, h * 0.12, w * 0.92, h * 0.88), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(min(w, h) * 0.18))
    spr = Image.new("RGBA", (w, h), (8, 6, 4, 0)); spr.putalpha(m.point(lambda v: int(v * 0.82)))   # 0,62 açık haritada yetmedi (2026-10-31)
    return spr


def _satir_sonu(oge):
    """Satır katmanının kalktığı an: sahnede `satirlar_son` ipucusu varsa o kelime söylenince (0,35 sn söner), yoksa sahne
    sonuna kadar kalır (2026-11-01: s065 satırları anlatım başka konuya geçtiği kart planlarında da duruyordu)."""
    son = oge["sahne"].get("satirlar_son")
    return ipucu_zamani(oge, son, math.inf) - 0.1 + 0.35 if son else math.inf


def _satir_bol(metin, f, genislik):
    """Sığmayan satırı kelime sınırından eşit uzunluklu parçalara böler."""
    if yazi_g(metin, f) <= genislik:
        return [metin]
    k = metin.split()
    for n in range(2, 5):
        parca, adim = [], len(metin) / n
        satir = ""
        for w in k:
            if satir and len(satir) + 1 + len(w) > adim * 1.15 and len(parca) < n - 1:
                parca.append(satir); satir = w
            else:
                satir = f"{satir} {w}".strip()
        parca.append(satir)
        if max(yazi_g(x, f) for x in parca) <= genislik:
            return parca
    return parca


def satirlar_ciz(tuval, oge, t, oy, kart):
    """Yığılan kısa cümleler (referans: "Rocky farmland." / "A mild winter."): sol ortada beyaz serif, her satır
    söylendiği anda 0,25 sn solarak eklenir; arkada yumuşak koyu leke. Kart planında kartın sağında."""
    sh = oge["sahne"]
    x = (kart[0] + kart[1] / 2 + u(40)) if kart else u(70)
    alan = W - x - (u(60) if kart else u(160))           # tam kadrajda sağda geniş pay (satır kenara dayanmasın)
    # önce en çok %75'e küçült, yine sığmayan satırı kelime sınırından böl (2026-11-01: uzun satır kadrajdan taşıyordu)
    f = font(SERIF, 30, INCE)
    en = max(yazi_g(e["metin"], f) for e in sh["satirlar"])
    if en > alan:
        f = font(SERIF, max(int(30 * 0.75), int(30 * alan / en)), INCE)
    bitis = k01((t - _satir_sonu(oge) + 0.35) / 0.35)
    parcalar = [_satir_bol(e["metin"], f, alan) for e in sh["satirlar"]]
    satirlar = []
    for i, e in enumerate(sh["satirlar"]):
        t0 = _yazi_zamani(oge, e, 0.8 + 1.6 * i)
        a = k01((t - t0) / 0.25) * (1 - bitis)
        if a > 0:
            satirlar += [(x_, a) for x_ in parcalar[i]]
    if not satirlar:
        return False
    adim = f.size * 1.4
    toplam = sum(len(x_) for x_ in parcalar)
    y_ust = u(300) - oy - max(0, toplam - 4) * adim / 2
    gen = max(yazi_g(x_, f) for pr in parcalar for x_ in pr) + u(60)
    yuk = adim * toplam + u(50)
    leke = _leke_sprite(int(gen + u(80)), int(yuk + u(60)))
    if bitis > 0:
        leke = leke.copy(); leke.putalpha(leke.getchannel("A").point(lambda v: int(v * (1 - bitis))))
    tuval.alpha_composite(leke, (int(x - u(70)), int(y_ust - u(55))))
    d = Cizim(tuval)
    for i, (s, a) in enumerate(satirlar):
        yaz(d, (x + u(2), y_ust + i * adim + u(2)), s, f, (0, 0, 0, int(120 * a)))
        yaz(d, (x, y_ust + i * adim), s, f, (246, 242, 234, int(255 * a)))
    return True


def buyuk_yazi_ciz(tuval, oge, t, oy, kart):
    """Görsel üstü büyük serif rakam/söz (referans: "+50%", "160 acres"): söylendiği anda bulanıktan netleşerek gelir,
    altında italik açıklama; arkada koyu radyal leke. Sağ ortada (kart planında kartın sağında)."""
    e = oge["sahne"]["buyuk_yazi"]
    t0 = _yazi_zamani(oge, e, 1.0)
    a = k01((t - t0) / 0.35)
    if e.get("sure"):                                    # isteğe bağlı: `sure` sn sonra 0,35 sn'de söner
        a *= 1 - k01((t - t0 - e["sure"]) / 0.35)
    if a <= 0:
        return False
    s = e["metin"]
    sol = (kart[0] + kart[1] / 2 + u(50)) if kart else u(560)          # yazı için ayrılan alanın sol kenarı
    f = _sigdir_font(SERIF, int(e.get("boy", 96)), KALIN, [s], W - sol - u(70), 1)
    tw = yazi_g(s, f, 1)
    alt = e.get("alt")
    # alt satır da ayrılan alana sığar (V9 s007.1 kart planında "… 1917" sağ kenardan taşıyordu, 2026-11-11)
    af = _sigdir_font(ITALIK, 26, 400, [alt], W - sol - u(70), 1) if alt else font(ITALIK, 26, 400)
    aw = yazi_g(alt, af) if alt else 0
    gw = max(tw, aw)
    cx = (sol + (W - u(50) - sol) / 2) if kart else u(900)
    cx = min(max(cx, gw / 2 + u(40)), W - gw / 2 - u(50))
    cy = u(360) - oy
    gen = int(max(tw, aw) + u(160)); yuk = int(f.size * 1.3 + (u(60) if alt else u(20)) + u(120))
    leke = _leke_sprite(gen, yuk).copy()
    leke.putalpha(leke.getchannel("A").point(lambda v: int(v * a)))
    tuval.alpha_composite(leke, (int(cx - gen / 2), int(cy - yuk / 2)))
    p = yumusak_cik((t - t0) / 0.5)
    katman = Image.new("RGBA", (int(tw + u(40)), int(f.size * 1.4)), (0, 0, 0, 0))
    yaz(ImageDraw.Draw(katman), (u(20), u(4)), s, f, (248, 244, 236, int(255 * a)), 1)
    sc = 1.10 - 0.10 * p
    katman = katman.resize((max(1, round(katman.width * sc)), max(1, round(katman.height * sc))), Image.BICUBIC)
    if p < 1:
        katman = katman.filter(ImageFilter.GaussianBlur(u(6) * (1 - p)))
    tuval.alpha_composite(katman, (int(cx - katman.width / 2), int(cy - katman.height / 2 - (u(16) if alt else 0))))
    if alt:
        d = Cizim(tuval)
        aa = k01((t - t0 - 0.3) / 0.4) * a
        for dx, dy in ((-1.5, 0), (1.5, 0), (0, -1.5), (0, 1.5), (1.2, 1.8), (2.2, 2.6)):
            yaz(d, (cx - aw / 2 + u(dx), cy + f.size * 0.55 + u(dy)), alt, af, (10, 9, 8, int(215 * aa)))
        yaz(d, (cx - aw / 2, cy + f.size * 0.55), alt, af, (236, 230, 218, int(255 * aa)))
    return True


def kunye_var_mi(plan, duzen):
    """Planda künye plakası çıkar mı (referans: kısa planda ve kısa film planında yok)."""
    return plan["sure"] >= (A.KUNYE_EN_KISA_KLIP if duzen == "klip" else A.KUNYE_EN_KISA)


def _seritte_ciz(dizi, y0, y1, ciz):
    """Yazıyı yalnız [y0, y1) satır şeridinde PIL ile çizer (tüm kareyi PIL'e çevirmeden): saydam katmana çizilip
    şeride bindirilir (yarı saydam solmalar için). ciz(katman, oy) → bir şey çizildi mi."""
    y0, y1 = max(0, int(y0)), min(H, int(math.ceil(y1)))
    katman = Image.new("RGBA", (W, y1 - y0), (0, 0, 0, 0))
    if ciz(katman, y0):
        serit = Image.fromarray(dizi[y0:y1]).convert("RGBA")
        serit.alpha_composite(katman)
        dizi[y0:y1] = np.asarray(serit.convert("RGB"))


def _cozulme(oge, t):
    """t bir çözülmenin içindeyse (önceki plan, sonraki plan, sonrakinin ağırlığı); değilse None. Çözülme kesme anının
    ortasındadır: [bas − COZULME/2, bas + COZULME/2]."""
    planlar, d = oge["planlar"], A.COZULME / 2
    for k in range(1, len(planlar)):
        q = planlar[k]
        if q.get("cozulme") and q["bas"] - d <= t < q["bas"] + d:
            return planlar[k - 1], q, yumusak((t - q["bas"] + d) / (2 * d))
    return None


def arsiv(oge, t):
    coz = _cozulme(oge, t)
    if coz:            # çapraz çözülme: iki planın tam karesi (künyesi, yazıları, yavaş itmesiyle) harmanlanır
        p0, p1, w = coz
        return cv2.addWeighted(_arsiv_kare(oge, p0, t), 1 - w, _arsiv_kare(oge, p1, t), w, 0)
    planlar = oge["planlar"]
    return _arsiv_kare(oge, next((p for p in reversed(planlar) if t >= p["bas"]), planlar[0]), t)


def _arsiv_kare(oge, plan, t):
    """Planın tam karesi (görüntü + künye + sahne yazıları) t anında. Çözülmede gelen plan başlamadan (t < bas) ilk
    karesinde, çıkan plan bittikten sonra kendi saatinde sürer."""
    dizi = _arsiv_plan(oge, plan, max(t, plan["bas"]))
    sh = oge["sahne"]
    m = medya(oge, plan["i"])
    duzen = plan_duzeni(m)
    kunye = sh["medya"][plan["i"]].get("kunye") if kunye_var_mi(plan, duzen) else None

    def ust(tv, oy):
        c = False
        if kunye and duzen != "kart":
            c = kunye_plakasi(tv, kunye, u(58), u(44) - oy, t - plan["bas"] - A.KUNYE_GECIKME) or c
        if sh.get("tarih"):
            c = tarih_etiketi(tv, sh["tarih"], t, oge, oy) or c
        return c
    if kunye or sh.get("tarih"):
        _seritte_ciz(dizi, u(40), u(104), ust)
    kart = None
    if duzen == "kart":
        cx, gen = _kart_yer(oge, plan)
        spr, ch = kart_sprite(m["yol"], gen, 600, _kart_acisi(oge, plan))
        kart = (u(cx), (spr.width - 2 * ui(40)), ch)               # merkez x, genişlik, yükseklik (px)
    if kunye and kart:                                   # kartta künye kartın sol alt köşesine biner
        x, y = kart[0] - kart[1] / 2 + u(16), u(352) + kart[2] / 2 - u(26)
        _seritte_ciz(dizi, y, y + u(60), lambda tv, oy: kunye_plakasi(tv, kunye, x, y - oy,
                                                                         t - plan["bas"] - A.KUNYE_GECIKME))
    etiket = aktif_altbant(oge, t)
    if etiket:
        metin, t0 = etiket
        if kart:                                         # kart planında etiket kartın sağında, alt üçte birde
            cy, x0 = (u(352) + kart[2] / 2) / OLCEK - 80, kart[0] + kart[1] / 2 + u(34)
        else:
            cy, x0 = 612, None
        anahtar = (sh["id"], plan["i"], metin)          # plan boyunca sabit (zoom'la açılıp kapanmasın)
        if anahtar not in _KONTUR:
            _KONTUR[anahtar] = kontur_gerekli_mi(dizi, etiket_kutusu(metin, cy, x0))
        kontur = _KONTUR[anahtar]
        _seritte_ciz(dizi, u(cy - 26), u(cy + 26),
                     lambda tv, oy: alt_bant(tv, metin, t, oge, oy, cy, x0, kontur, t0))
    if sh.get("satirlar"):                               # yığılan kısa cümleler (sol orta), söylendikçe eklenir
        _seritte_ciz(dizi, u(170), u(600), lambda tv, oy: satirlar_ciz(tv, oge, t, oy, kart))
    if sh.get("buyuk_yazi"):                             # görsel üstü büyük rakam / söz (sağ orta)
        _seritte_ciz(dizi, u(180), u(560), lambda tv, oy: buyuk_yazi_ciz(tv, oge, t, oy, kart))
    if kart and plan["sure"] > A.DEGISIM_AZAMI:          # uzun kart planı: kesme yok, çok yavaş kamera yaklaşması
        z = itme_zoom([0.0], plan["sure"], max(0.0, t - plan["bas"]))
        if z > 1.0005:
            dizi = np.asarray(kamera(Image.fromarray(dizi), z)).copy()
    return dizi


def kartlar(oge, t):
    sh = oge["sahne"]
    kagit = bool(sh.get("kagit"))
    tuval = zemin("krem" if kagit else zemin_turu(oge), oge["bas"] + t).convert("RGBA")
    n = len(sh["medya"])
    duzen = {1: ([(640, 330)], (640, 470)), 2: ([(375, 315), (905, 300)], (500, 370)),       # tasarım birimi
             3: ([(240, 300), (640, 330), (1040, 300)], (360, 300)),
             4: ([(390, 180), (890, 180), (390, 470), (890, 470)], (400, 230))}[n]
    olay = kart_olaylari(oge)
    rng = random.Random(sh["id"])
    for i, (mm, (cx, cy)) in enumerate(zip(sh["medya"], duzen[0])):
        t0 = olay[i][0]
        boyut = kart_dusur(tuval, medya(oge, i)["yol"], *duzen[1], round(rng.uniform(-3.2, 3.2), 1), cx, cy, t - t0,
                           kagit)
        if boyut and (mm.get("etiket") or mm.get("kunye")):
            # kart altı plakası: başlık = kart etiketi (söylendiği anda), alt satır = künye (kesin bilgi varsa)
            y0, _ = soylenme(oge, mm.get("etiket"), t0 + 0.35)
            k = dict(mm.get("kunye") or {})
            k["baslik"] = mm.get("etiket") or k.get("baslik")
            cw, ch = boyut
            kunye_plakasi(tuval, k, u(cx) - cw / 2 + u(12), u(cy) + ch / 2 - u(24), t - max(t0 + 0.3, y0))
    return sahne_itmesi(oge, tuval, t)                   # durağan; uzun boşlukta çok yavaş kamera yaklaşması


def kart_olaylari(oge):
    """Kart panosunda her kartın (düşüş anı, plaka anı), sahne içi sn. İlk kart pano boş açılmasın diye en geç 0,45'te."""
    out = []
    for i, mm in enumerate(oge["sahne"]["medya"]):
        t0 = ipucu_zamani(oge, mm.get("ipucu"), 0.3 + i * 0.9) - 0.15
        if i == 0:
            t0 = min(t0, 0.45)
        y0 = soylenme(oge, mm.get("etiket"), t0 + 0.35)[0] if mm.get("etiket") else t0 + 0.35
        out.append((t0, max(t0 + 0.3, y0)))
    return out


# --- harita
SEHIRLER = {
    "Berlin": (13.40, 52.52), "Viyana": (16.37, 48.21), "Sofya": (23.32, 42.70), "Edirne": (26.56, 41.68),
    "Ankara": (32.86, 39.93), "İstanbul": (28.98, 41.01), "Londra": (-0.13, 51.51), "Paris": (2.35, 48.86),
    "Roma": (12.50, 41.90), "Moskova": (37.62, 55.76), "Varşova": (21.01, 52.23), "Prag": (14.42, 50.08),
    "Budapeşte": (19.04, 47.50), "Belgrad": (20.46, 44.79), "Atina": (23.73, 37.98), "Bükreş": (26.10, 44.43),
    "Madrid": (-3.70, 40.42), "Lizbon": (-9.14, 38.72), "Bern": (7.45, 46.95), "Zürih": (8.54, 47.37),
    "Basel": (7.59, 47.56), "Brüksel": (4.35, 50.85), "Amsterdam": (4.90, 52.37), "Kopenhag": (12.57, 55.68),
    "Oslo": (10.75, 59.91), "Stockholm": (18.07, 59.33), "Helsinki": (24.94, 60.17), "Leningrad": (30.32, 59.94),
    "Stalingrad": (44.52, 48.71), "Kiev": (30.52, 50.45), "Minsk": (27.56, 53.90), "Münih": (11.58, 48.14),
    "Dresden": (13.74, 51.05), "Hamburg": (9.99, 53.55), "Kahire": (31.24, 30.04), "İskenderiye": (29.92, 31.20),
    "Kudüs": (35.21, 31.77), "Bağdat": (44.37, 33.31), "Tahran": (51.39, 35.69), "Şam": (36.29, 33.51),
    "Beyrut": (35.50, 33.89), "Tokyo": (139.69, 35.69), "Pearl Harbor": (-157.95, 21.36), "Pekin": (116.40, 39.90),
    "Şanghay": (121.47, 31.23), "Hanoi": (105.83, 21.03), "Saygon": (106.63, 10.82), "Seul": (126.98, 37.57),
    "Washington": (-77.04, 38.91), "New York": (-74.01, 40.71), "San Francisco": (-122.42, 37.77),
    "Delhi": (77.21, 28.61), "Kalküta": (88.36, 22.57), "Bombay": (72.88, 19.08), "Singapur": (103.82, 1.35),
    "Hong Kong": (114.17, 22.32), "Manila": (120.98, 14.60), "Yalta": (34.16, 44.50), "Potsdam": (13.06, 52.39),
}


YER_DE = {"Wien": "Viyana", "Sofia": "Sofya", "Adrianopel": "Edirne", "Istanbul": "İstanbul", "Konstantinopel": "İstanbul",
          "London": "Londra", "Rom": "Roma", "Moskau": "Moskova", "Warschau": "Varşova", "Budapest": "Budapeşte",
          "Athen": "Atina", "Bukarest": "Bükreş", "Lissabon": "Lizbon", "Zürich": "Zürih", "Brüssel": "Brüksel",
          "Kopenhagen": "Kopenhag", "Kiew": "Kiev", "München": "Münih", "Kairo": "Kahire", "Alexandria": "İskenderiye",
          "Jerusalem": "Kudüs", "Bagdad": "Bağdat", "Teheran": "Tahran", "Damaskus": "Şam", "Beirut": "Beyrut",
          "Tokio": "Tokyo", "Peking": "Pekin", "Schanghai": "Şanghay", "Saigon": "Saygon", "Seoul": "Seul",
          "Kalkutta": "Kalküta", "Singapur": "Singapur", "Hongkong": "Hong Kong", "Jalta": "Yalta",
          "Sankt Petersburg": "Leningrad", "Wolgograd": "Stalingrad"}
YER_EN = {"Vienna": "Viyana", "Sofia": "Sofya", "Adrianople": "Edirne", "Istanbul": "İstanbul", "Constantinople": "İstanbul",
          "London": "Londra", "Rome": "Roma", "Moscow": "Moskova", "Warsaw": "Varşova", "Budapest": "Budapeşte",
          "Prague": "Prag", "Belgrade": "Belgrad", "Athens": "Atina", "Bucharest": "Bükreş", "Lisbon": "Lizbon",
          "Zurich": "Zürih", "Brussels": "Brüksel", "Copenhagen": "Kopenhag", "Kyiv": "Kiev", "Munich": "Münih",
          "Cairo": "Kahire", "Alexandria": "İskenderiye", "Jerusalem": "Kudüs", "Baghdad": "Bağdat", "Tehran": "Tahran",
          "Damascus": "Şam", "Beirut": "Beyrut", "Beijing": "Pekin", "Peking": "Pekin", "Shanghai": "Şanghay",
          "Saigon": "Saygon", "Seoul": "Seul", "Calcutta": "Kalküta", "Kolkata": "Kalküta", "Mumbai": "Bombay",
          "Singapore": "Singapur", "Yalta": "Yalta", "Saint Petersburg": "Leningrad", "St. Petersburg": "Leningrad",
          "Volgograd": "Stalingrad"}


def nokta(r):
    if isinstance(r, (list, tuple)):
        return r[0], float(r[1]), float(r[2])
    yerel = YER_DE.get(r) or YER_EN.get(r)             # Almanca/İngilizce ad: koordinat Türkçe kayıttan, etiket olduğu gibi
    if yerel:
        return (r, *SEHIRLER[yerel])
    if r not in SEHIRLER:
        raise SystemExit(f"Haritada bilinmeyen yer: {r} — senaryoda [\"{r}\", boylam, enlem] olarak yazın")
    return (r, *SEHIRLER[r])


def harita_kapsam(sh):
    """Kadrajın kapsaması gereken (lon, lat) noktaları: rota, vurgu, ok uçları, menzil çemberi (2026-11-11). Rota
    zorunlu değil: yalnız bölge/ok/vurgu ile de harita kurulur."""
    pts = [(nokta(r)[1], nokta(r)[2]) for r in sh.get("rota") or []]
    pts += [(v["lon"], v["lat"]) for v in sh.get("vurgu", [])]
    for o in sh.get("oklar", []):
        pts += [tuple(o["den"]), tuple(o["e"])]
    for m in sh.get("menzil", []):
        lo, la = m["merkez"]
        dla = m["km"] / 111.0
        dlo = dla / max(0.2, math.cos(math.radians(la)))
        pts += [(lo - dlo, la), (lo + dlo, la), (lo, la + dla), (lo, la - dla)]
    if not pts:
        raise SystemExit(f"{sh.get('id')}: haritada rota, vurgu, ok ya da menzil yok (kadraj kurulamaz)")
    return pts


def _kaydir_mi(sh):
    """Rota 180. meridyeni geçiyorsa (ör. Tokyo → Hawaii) batı boylamları +360 kaydırılır."""
    lons = [p[0] for p in harita_kapsam(sh)]
    return max(lons) - min(lons) > 180


def _lon(lon, kaydir):
    return lon + 360 if kaydir and lon < 0 else lon


def harita_kirp(sh, hedef, en_fazla=9000):
    """Rotanın çevresini sahnenin ayına ait Blue Marble mozaiğinden bir kez kırpar (parşömen stilde kırpımdan parşömen
    harita + kara maskesi üretir). Ana süreçte çağrılır."""
    kay = _kaydir_mi(sh)
    pts = [(_lon(lo, kay), la) for lo, la in harita_kapsam(sh)]
    lons, lats = [p[0] for p in pts], [p[1] for p in pts]
    # kırpım kameranın en geniş kadrajını (harita(): w0 = max(1,8·span, 22), başlangıçta rotanın ilk noktasına kayık)
    # her zaman kapsamalı; önceki pay (0,6·span) dar kalınca kenarlarda siyah kama çıkıyordu (2026-10-31)
    span = max(max(lons) - min(lons), (max(lats) - min(lats)) * 1.5, 4)
    pay = max(16, span * 1.0)
    lon0, lon1 = min(lons) - pay, max(lons) + pay
    lat1, lat0 = min(85, max(lats) + pay * 0.8), max(-85, min(lats) - pay * 0.8)
    pxd = 60.0
    if (lon1 - lon0) * pxd > en_fazla:
        pxd = en_fazla / (lon1 - lon0)
    stil = harita_stili(sh)
    # önbellek adı kırpım sınırlarını taşır: rota/vurgu değişip sınır kayınca eski altlık kullanılmasın (V8 s130: ara
    # nokta eklenince lon0 3,4° kaydı, eski parşömen kaldı, işaretçiler kıyıdan 3° doğuya düştü)
    iz = hashlib.sha1(f"{lon0:.4f},{lon1:.4f},{lat0:.4f},{lat1:.4f},{pxd:.4f}".encode()).hexdigest()[:8]
    if stil == "parsomen":                                # parşömen: ay mozaiği yalnız uydu görünümü içindir
        hedef = hedef.with_name(f"{hedef.stem.split('_ay')[0]}_parsomen{PARSOMEN_SURUM}"
                                f"{'_sinir' if sh.get('sinirlar') else ''}_{iz}.jpg")
    else:
        hedef = hedef.with_name(f"{hedef.stem}_{iz}{hedef.suffix}")
    maske = hedef.with_name(hedef.stem + "_kara.png")
    if not hedef.exists() or (stil == "parsomen" and not maske.exists()):
        if stil == "parsomen":
            # kara/su maskesi yaz mozaiğinden (Ağustos: deniz buzu ve kar yok; kış ayında donmuş Botni kara sanılır)
            rgb, kara = parsomen_uret(_mozaik_kirp(8, lon0, lon1, lat0, lat1, pxd), lon0, lat1, pxd, kay,
                                      bool(sh.get("sinirlar")))
            Image.fromarray(rgb).save(hedef, quality=93)
            Image.fromarray(kara).save(maske)
        else:
            _mozaik_kirp(int(sh["ay"]), lon0, lon1, lat0, lat1, pxd).save(hedef, quality=92)
    return dict(yol=str(hedef), lon0=lon0, lat1=lat1, pxd=pxd, kaydir=kay, stil=stil,
                maske=str(maske) if stil == "parsomen" else None)


def harita_stili(sh):
    return sh.get("stil") or A.HARITA_STIL


def _mozaik_kirp(ay, lon0, lon1, lat0, lat1, pxd):
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(harita_mozaik.mozaik(ay))
    s = im.width / 360
    y0, y1 = int((90 - lat1) * s), int((90 - lat0) * s)
    x0, x1 = int((lon0 + 180) * s), int((lon1 + 180) * s)
    kirp = Image.new("RGB", (x1 - x0, y1 - y0))
    for kay_x in (-im.width, 0, im.width):              # dünya haritası yatayda sarmalanır
        a, b = max(x0, kay_x), min(x1, kay_x + im.width)
        if a < b:
            kirp.paste(im.crop((a - kay_x, y0, b - kay_x, y1)), (a - x0, 0))
    if pxd < 60:
        kirp = kirp.resize((round(kirp.width * pxd / 60), round(kirp.height * pxd / 60)), Image.LANCZOS)
    return kirp


# --- parşömen harita (2026-11-04, referans Qb3h9aacNC0): bej kara, yeşil deniz, koyu kıyı çizgisi, kâğıt dokusu.
# Kara/su Blue Marble'ın renginden ayrılır (deniz batimetri mavisi: B − R > 18; göl çok koyu ve mavimsi); kabartma
# Blue Marble'ın gölgeli rölyefinden (parlaklığın yüksek geçirgeni). Sınır çizgileri isteğe bağlı (`"sinirlar": true`):
# Natural Earth sınırları bugünkü sınırlardır, 1940 haritasında çoğu yanlış olur.
# Kimlik kendi harita paletini verebilir (2026-11-16): KIMLIK["harita"] = {"kara", "kabartma", "deniz_kiyi", "deniz_acik",
# "kiyi_cizgi", "bolge", "rota"}; verilen kimliğin altlıkları ayrı önbellek adıyla üretilir.
_HP = KIMLIK.get("harita") or {}
PARSOMEN_SURUM = "3" + (f"k{A.KIMLIK}" if _HP else "")   # 3: Natural Earth gölleri su maskesinde (2026-11-18)
PARSOMEN_KARA, PARSOMEN_KABARTMA = tuple(_HP.get("kara", (214, 197, 154))), tuple(_HP.get("kabartma", (150, 128, 92)))
PARSOMEN_DENIZ_KIYI = tuple(_HP.get("deniz_kiyi", (108, 146, 128)))
PARSOMEN_DENIZ_ACIK = tuple(_HP.get("deniz_acik", (60, 99, 89)))
PARSOMEN_KIYI_CIZGI = tuple(_HP.get("kiyi_cizgi", (84, 66, 44)))
PARSOMEN_BOLGE = tuple(_HP.get("bolge", (190, 100, 62)))   # bölge dolgusu varsayılanı (bej karada altın okunmuyor)
PARSOMEN_ROTA = tuple(_HP.get("rota", (122, 36, 28)))


def parsomen_uret(kirp, lon0, lat1, pxd, kaydir, sinirlar=False):
    """Blue Marble kırpımından parşömen harita (RGB uint8) + kara maskesi (uint8 0/255)."""
    c = np.asarray(kirp.convert("RGB")).astype(np.int16)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    su = ((b - r > 18) | ((b > r + 2) & (b >= g - 1) & (r + g + b < 60))).astype(np.uint8) * 255
    _golleri_boya(su, lon0, lat1, pxd, kaydir)
    su = cv2.medianBlur(su, 5)
    su = (cv2.GaussianBlur(su, (0, 0), 1.2) > 127).astype(np.uint8) * 255      # yumuşak kıyı kenarı
    kara = 255 - su
    h, w = kara.shape
    rng = np.random.default_rng(int(abs(lon0) * 100 + abs(lat1) * 7) & 0xFFFF)

    def gur(olcek):                                       # kırpım boyunda kâğıt gürültüsü (piksel ölçeği sabit)
        gw, gh = max(2, w // olcek), max(2, h // olcek)
        return cv2.resize(rng.random((gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    kagit = 0.55 * gur(220) + 0.3 * gur(60) + 0.15 * gur(9)
    # kabartma: Blue Marble'ın gölgeli rölyefi (parlaklığın yüksek geçirgeni), yalnız karada
    lum = cv2.cvtColor(c.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    rel = np.clip((lum - cv2.GaussianBlur(lum, (0, 0), pxd * 0.35)) / 18, -1, 1)
    k = (kara > 0)[..., None].astype(np.float32)
    kara_rgb = np.array(PARSOMEN_KARA, np.float32) * (0.9 + 0.16 * kagit[..., None])
    rel = cv2.GaussianBlur(rel, (0, 0), 1.5)               # tek tek piksel değil dağ sırtları (buruşuk kâğıt gibi olmasın)
    kara_rgb += (np.array(PARSOMEN_KABARTMA, np.float32) - kara_rgb) * np.clip(-rel, 0, 1)[..., None] * 0.3
    kara_rgb += 9 * np.clip(rel, 0, 1)[..., None]
    # deniz: kıyıya yakın açık, açıkta koyu (eski haritalardaki kıyı bandı)
    uzak = cv2.distanceTransform(su, cv2.DIST_L2, 5)
    yakin = np.exp(-uzak / (pxd * 0.35))[..., None]
    deniz = np.array(PARSOMEN_DENIZ_ACIK, np.float32) * (1 - yakin) + np.array(PARSOMEN_DENIZ_KIYI, np.float32) * yakin
    deniz *= 0.93 + 0.12 * kagit[..., None]
    rgb = kara_rgb * k + deniz * (1 - k)
    # kıyı: koyu ince çizgi + karada içe doğru hafif koyulaşma
    kenar = cv2.morphologyEx(kara, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32) / 255
    kenar = cv2.GaussianBlur(kenar, (0, 0), 0.7)
    ic = np.exp(-cv2.distanceTransform(kara, cv2.DIST_L2, 5) / (pxd * 0.12))[..., None] * k
    rgb *= 1 - 0.12 * ic
    rgb += (np.array(PARSOMEN_KIYI_CIZGI, np.float32) - rgb) * np.clip(kenar * 1.4, 0, 1)[..., None]
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    if sinirlar:
        d = ImageDraw.Draw(out, "RGBA")
        for a, b2 in _ortak_sinirlar():
            x0, y0 = (_lon(a[0], kaydir) - lon0) * pxd, (lat1 - a[1]) * pxd
            x1, y1 = (_lon(b2[0], kaydir) - lon0) * pxd, (lat1 - b2[1]) * pxd
            if max(x0, x1) < 0 or min(x0, x1) > w or max(y0, y1) < 0 or min(y0, y1) > h or abs(x1 - x0) > w / 2:
                continue
            d.line([(x0, y0), (x1, y1)], fill=(*PARSOMEN_KIYI_CIZGI, 150), width=2)
    return np.asarray(out), kara


GOLLER = A.HAT.parent / "kutuphane" / "haritalar" / "sinirlar" / "ne_50m_lakes.geojson"


@lru_cache(None)
def _goller():
    """Natural Earth 50m gölleri (kamu malı): [dış halka [(lon, lat), …]] listesi; dosya yoksa boş."""
    try:
        d = json.loads(GOLLER.read_text("utf-8"))
    except Exception:
        return ()
    out = []
    for f in d.get("features", []):
        g = f.get("geometry") or {}
        for poly in (g.get("coordinates") or []) if g.get("type") == "MultiPolygon" else [g.get("coordinates") or []]:
            if poly:
                out.append(tuple((p[0], p[1]) for p in poly[0]))
    return tuple(out)


def _golleri_boya(su, lon0, lat1, pxd, kaydir):
    """Göl çokgenlerini su maskesine ekler. Renkten ayırma sığ/tortulu gölü (Erie: Blue Marble'da yeşil-kahve) kara
    sayıyordu; haritada Akron'un kuzeyinde gri leke kalıyordu (2026-11-18, kauçuk pilotu s51)."""
    h, w = su.shape
    for halka in _goller():
        pts = np.array([((_lon(lo, kaydir) - lon0) * pxd, (lat1 - la) * pxd) for lo, la in halka], np.float32)
        if pts[:, 0].max() < 0 or pts[:, 0].min() > w or pts[:, 1].max() < 0 or pts[:, 1].min() > h:
            continue
        if pts[:, 0].max() - pts[:, 0].min() > w * 4:          # 180. meridyeni geçen halka: atla
            continue
        cv2.fillPoly(su, [np.round(pts).astype(np.int32)], 255)


@lru_cache(None)
def _ortak_sinirlar():
    """Natural Earth 110m'de iki ülkenin ortak kenarları (kara sınırı; kıyı kenarı yalnız bir ülkede geçer)."""
    from collections import Counter
    say = Counter()
    for f in _ulkeler():
        g = f["geometry"]
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            for halka in poly:
                for a, b in zip(halka, halka[1:]):
                    a, b = (round(a[0], 4), round(a[1], 4)), (round(b[0], 4), round(b[1], 4))
                    say[(min(a, b), max(a, b))] += 1
    return tuple(k for k, n in say.items() if n >= 2)


@lru_cache(2)
def _harita_im(yol):
    im = Image.open(yol).convert("RGB")
    im = ImageEnhance.Color(im).enhance(0.8)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    return np.asarray(ImageEnhance.Brightness(im).enhance(0.78))


@lru_cache(2)
def _parsomen_im(yol):
    return np.asarray(Image.open(yol).convert("RGB"))


@lru_cache(2)
def _parsomen_maske(yol):
    return np.asarray(Image.open(yol).convert("L"))


def _persp(dst, src):
    Am, B = [], []
    for (x, y), (uu, v) in zip(dst, src):
        Am += [[x, y, 1, 0, 0, 0, -uu * x, -uu * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; B += [uu, v]
    return np.linalg.solve(np.array(Am, float), np.array(B, float)).tolist()


FW, FH = W, ui(860)
PERSP = _persp([(0, 0), (W, 0), (W, H), (0, H)], [(FW * .13, 0), (FW * .87, 0), (FW, FH), (0, FH)])
# aynı eşleme OpenCV için: PIL çıkış pikselinin merkezini (x+0,5) eşler ve girişte merkezden örnekler (−0,5)
_yarim = lambda d: np.array([[1, 0, d], [0, 1, d], [0, 0, 1]], float)
PERSP_CV = _yarim(-0.5) @ np.array(PERSP + [1.0]).reshape(3, 3) @ _yarim(0.5)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_PUS = np.zeros((H, W, 4), np.uint8); _PUS[..., :3] = (150, 160, 178)
_PUS[..., 3] = (np.clip(1 - _yy / (H * .38), 0, 1) ** 1.6 * 150).astype(np.uint8)
_GOLGE = np.zeros((H, W, 4), np.uint8)
_GOLGE[..., 3] = (np.clip(1 - np.hypot(_xx / u(700), _yy / u(230)), 0, 1) ** 1.2 * 215).astype(np.uint8)   # başlık köşesi (karda okunurluk, 2026-10-31 genişletildi)
PUS, GOLGE = Image.fromarray(_PUS), Image.fromarray(_GOLGE)


def kutu_yerlestir(kutu, digerleri, kaymalar, alan=None):
    """Etiket kutusunu çakışmayan ilk kaymaya koyar (hiçbiri uymazsa sonuncusu). Kutular (x0, y0, x1, y1).
    alan=(w, h) verilirse kutu kadrajın içine itilir (kamera kayarken kenarda "AST GERMANY" diye kesiliyordu, V8)."""
    def kesisir(a, b):
        return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])

    def icine(k):
        if not alan:
            return k
        m = u(14)
        dx = max(m - k[0], 0) or min(alan[0] - m - k[2], 0)
        dy = max(m - k[1], 0) or min(alan[1] - m - k[3], 0)
        return (k[0] + dx, k[1] + dy, k[2] + dx, k[3] + dy)
    for dx, dy in kaymalar:
        k = icine((kutu[0] + dx, kutu[1] + dy, kutu[2] + dx, kutu[3] + dy))
        if not any(kesisir(k, o) for o in digerleri):
            return k
    return k


def kesikli_cizgi(d, pts, renk, kalinlik, cizgi, bosluk):
    """Çokgen kenarı boyunca kesikli çizgi (PIL'de yok)."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1:
            continue
        ux, uy, s = (x1 - x0) / L, (y1 - y0) / L, 0.0
        while s < L:
            e = min(L, s + cizgi)
            d.line([(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)], fill=renk, width=kalinlik)
            s += cizgi + bosluk


@lru_cache(None)
def _ulkeler():
    yol = A.HAT.parent / "kutuphane" / "haritalar" / "sinirlar" / "ne_110m_admin_0_countries.geojson"
    return json.loads(yol.read_text("utf-8"))["features"]


@lru_cache(None)
def ulke_poligonlari(ad):
    """Natural Earth 110m ülke sınırı: [[(lon, lat), …] halka, …] (yalnız dış halkalar). ad: NAME / NAME_LONG / ADMIN."""
    for f in _ulkeler():
        p = f["properties"]
        if ad in (p.get("NAME"), p.get("NAME_LONG"), p.get("ADMIN"), p.get("NAME_EN")):
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            return tuple(tuple((lo, la) for lo, la in poly[0]) for poly in polys)
    raise SystemExit(f"Haritada bilinmeyen bölge: {ad} (Natural Earth NAME/ADMIN adıyla yazın)")


# Bugün var olmayan devletler: bugünkü ülkelerin birleşimi (iç sınır çizilmez). Sınırlar yaklaşık olarak 1945–1991
# dönemidir; 1939 öncesi SSCB'de Baltık ülkeleri, Moldova ve Batı Ukrayna yoktu → o dönem için kullanma.
BILESIK_BOLGE = {
    "Soviet Union": ("Russia", "Ukraine", "Belarus", "Estonia", "Latvia", "Lithuania", "Moldova", "Georgia", "Armenia",
                     "Azerbaijan", "Kazakhstan", "Uzbekistan", "Turkmenistan", "Kyrgyzstan", "Tajikistan"),
    "Yugoslavia": ("Slovenia", "Croatia", "Bosnia and Herz.", "Serbia", "Montenegro", "Kosovo", "North Macedonia"),
    "Czechoslovakia": ("Czechia", "Slovakia"),
}


def bolge_poligonlari(b):
    """Bölge halkaları: `"noktalar": [[lon, lat], …]` serbest çokgen (tarihî bölge: Kars oblastı, işgal bölgesi) ya da
    `"ad"`: Natural Earth ülkesi / BILESIK_BOLGE adı."""
    if b.get("noktalar"):
        return (tuple((float(lo), float(la)) for lo, la in b["noktalar"]),)
    out = []
    for ad in BILESIK_BOLGE.get(b["ad"], (b["ad"],)):
        out += ulke_poligonlari(ad)
    return tuple(out)


def rota_kara_denetimi(sh, hk, esik=0.7, liman_payi=0.7):
    """Deniz rotası karadan geçiyor mu (V9'da Patagonya, V10 taslağında Yunanistan/Tunus: denetçiler iki turda buldu)?
    Parşömen kara maskesinde rota 0,05° adımla örneklenir. Sahne `"deniz": true` ise ya da örneklerin ≥ %60'ı sudaysa
    deniz rotası sayılır (`"deniz": false` denetimi kapatır). Adlı rota noktalarının (liman) `liman_payi`° çevresi ve
    `esik`°'den kısa kara parçaları (Boğazlar maskede kara görünür) sayılmaz. Uyarı listesi döner."""
    if hk.get("stil") != "parsomen" or not hk.get("maske") or sh.get("deniz") is False or len(sh.get("rota") or []) < 2:
        return []
    mk = _parsomen_maske(hk["maske"])
    rota = [nokta(r) for r in sh["rota"]]
    limanlar = [(_lon(r[1], hk["kaydir"]), r[2]) for r in rota if r[0]]
    ornek = []
    for a, b in zip(rota, rota[1:]):
        (lo0, la0), (lo1, la1) = (_lon(a[1], hk["kaydir"]), a[2]), (_lon(b[1], hk["kaydir"]), b[2])
        n = max(2, int(math.hypot(lo1 - lo0, la1 - la0) / 0.05))
        for i in range(n):
            lo, la = lo0 + (lo1 - lo0) * i / n, la0 + (la1 - la0) * i / n
            x, y = int((lo - hk["lon0"]) * hk["pxd"]), int((hk["lat1"] - la) * hk["pxd"])
            kara = 0 <= y < mk.shape[0] and 0 <= x < mk.shape[1] and mk[y, x] > 127
            liman = any(math.hypot(lo - l[0], la - l[1]) < liman_payi for l in limanlar)
            ornek.append((lo, la, bool(kara) and not liman))
    if not ornek or (not sh.get("deniz") and sum(1 for o in ornek if not o[2]) < 0.6 * len(ornek)):
        return []
    uyari, bas = [], None
    for i, o in enumerate(ornek + [(0, 0, False)]):
        if o[2] and bas is None:
            bas = i
        elif not o[2] and bas is not None:
            p0, p1 = ornek[bas], ornek[i - 1]
            uz = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if uz >= esik:
                lo, la = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                uyari.append(f"{sh['id']}: deniz rotası karadan geçiyor ({la:.1f}°K, {lo:.1f}°D çevresinde ≈{uz:.1f}°) — "
                             "ara nokta ekle")
            bas = None
    return uyari


def _ok_egrisi(a, b, egri, n=28):
    """a → b arası ikinci derece Bézier (kontrol noktası dikeyde `egri`·uzunluk kadar kayık); ekran pikseli."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    cx, cy = mx - dy * egri, my + dx * egri
    return [((1 - s) ** 2 * a[0] + 2 * (1 - s) * s * cx + s * s * b[0],
             (1 - s) ** 2 * a[1] + 2 * (1 - s) * s * cy + s * s * b[1]) for s in (i / n for i in range(n + 1))]


def _ok_ucu(d, uc, onceki, renk, boy):
    """Çizginin ucuna dolu üçgen ok başı (yön: onceki → uc)."""
    dx, dy = uc[0] - onceki[0], uc[1] - onceki[1]
    L = math.hypot(dx, dy)
    if L < 1e-3:
        return
    ux, uy = dx / L, dy / L
    d.polygon([(uc[0] + ux * boy * 0.55, uc[1] + uy * boy * 0.55),
               (uc[0] - ux * boy * 0.6 - uy * boy * 0.55, uc[1] - uy * boy * 0.6 + ux * boy * 0.55),
               (uc[0] - ux * boy * 0.6 + uy * boy * 0.55, uc[1] - uy * boy * 0.6 - ux * boy * 0.55)], fill=renk)


def harita(oge, t):
    sh, sure = oge["sahne"], oge["sure"]
    hk = CTX["harita"][sh["id"]]
    parsomen = hk.get("stil") == "parsomen"
    im = _parsomen_im(hk["yol"]) if parsomen else _harita_im(hk["yol"])
    fw, fh = (W, H) if parsomen else (FW, FH)            # parşömen düz (perspektifsiz); uydu perspektif payıyla
    g = lambda lon, lat: ((_lon(lon, hk["kaydir"]) - hk["lon0"]) * hk["pxd"], (hk["lat1"] - lat) * hk["pxd"])
    rota = [(r[0], _lon(r[1], hk["kaydir"]), r[2]) for r in map(nokta, sh.get("rota") or [])]
    kapsam = [(_lon(lo, hk["kaydir"]), la) for lo, la in harita_kapsam(sh)]
    lons, lats = [p[0] for p in kapsam], [p[1] for p in kapsam]
    span = max(max(lons) - min(lons), (max(lats) - min(lats)) * 1.5, 4)
    cl, cb = (max(lons) + min(lons)) / 2, (max(lats) + min(lats)) / 2
    bas_lon = rota[0][1] if rota else cl
    k = yumusak(t / sure)
    vf_, var_ = (font(SERIF, 30, KALIN), 9) if parsomen else (font(SANS, 42), 12)
    lf = font(SANS, 21)
    if parsomen:
        # düz kadraj: sonda bütün rota ve etiketler paylı sığar (yükseklik W/H oranıyla), başta biraz daha geniş;
        # merkez rotanın başından ortasına kayar. Etiket genişlikleri de kapsama girer: kenardaki ülke adı kadrajın
        # kenarına yapışmasın (V10 taslağı: "BULGARIA" sol kenarda, "NORTHERN IRAN" sağ kenarda, 2026-11-11)
        olc = lambda lo_, la_: max((max(lo_) - min(lo_)) * 1.3, (max(la_) - min(la_) + 4) * 1.3 * W / H, 10)
        w1 = olc(lons, lats)
        for _ in range(2):
            dpp = w1 / fw                                 # son kadrajda piksel başına derece
            glon = list(lons)
            for v in sh.get("vurgu", []):
                if v.get("gizli"):
                    continue
                yari = (yazi_g(buyuk(v["metin"]), lf if v.get("nokta") else vf_, 2 if v.get("nokta") else var_) / 2
                        + u(34)) * dpp
                vl = _lon(v["lon"], hk["kaydir"])
                glon += [vl - yari, vl + yari] if not v.get("nokta") else [vl + 2 * yari]
            for r in rota:
                if r[0]:
                    glon.append(r[1] + (yazi_g(buyuk(r[0]), lf, 2) + u(60)) * dpp)
            w1 = olc(glon, lats)
        cl = (max(glon) + min(glon)) / 2
        w0 = w1 * 1.18
        lon = cl + (bas_lon - cl) * 0.2 * (1 - k)
        lat = cb + 0.5 * (1 - k)
    else:
        # başta rotanın başlangıcına yakın ve geniş; sonda tüm rotayı kapsayan, perspektif payı bırakan kadraj
        w0, w1 = max(span * 1.8, 22), max(span * 1.4, 12)
        lon = cl + (bas_lon - cl) * 0.3 * (1 - k)
        lat = cb + 2.5 * (1 - k) - 0.06 * span * k
    wdeg = w0 + (w1 - w0) * k
    cx, cy = g(lon, lat)
    cw = wdeg * hk["pxd"]; ch = cw * fh / fw
    cw, ch = min(cw, im.shape[1]), min(ch, im.shape[0])
    x0 = min(max(cx - cw / 2, 0), im.shape[1] - cw)       # kadraj kırpımın dışına taşmaz (siyah kama yok)
    y0 = min(max(cy - ch / 2, 0), im.shape[0] - ch)
    kutu_g = (x0, y0, x0 + cw, y0 + ch)
    gorus = Image.fromarray(kutu_donustur(im, kutu_g, fw, fh, kubik=parsomen)).convert("RGBA")
    ust = Image.new("RGBA", gorus.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ust)
    v_ = lambda lon_, lat_: ((g(lon_, lat_)[0] - x0) * fw / cw, (g(lon_, lat_)[1] - y0) * fh / ch)
    # bölge boyama (referans: koloniler renkli, kesikli kenar): Natural Earth 110m ülke sınırları (kamu malı).
    # Parşömende dolgu kara maskesiyle kırpılır (110m sınırı kıyıda denize taşar).
    # Parşömende her bölge bir maskeye çizilir (2026-11-11): bileşik bölgede (Soviet Union) iç sınır görünmez, dolgu üst
    # üste binip koyulaşmaz, kenar çizgisi maskenin dış hattından çıkar. Uydu stilinde eski kesikli kenar sürer.
    mk_kara = (kutu_donustur(_parsomen_maske(hk["maske"]), kutu_g, fw, fh, kubik=False)
               if parsomen and sh.get("bolge") else None)
    for bi, b in enumerate(sh.get("bolge", [])):
        b0 = (ipucu_zamani(oge, b["ipucu"], 1.0) - 0.3) if b.get("ipucu") else 1.0 + 0.5 * bi * bool(b.get("sirali"))
        ba = k01((t - b0) / 1.2)
        if ba <= 0:
            continue
        renk = tuple(b.get("renk") or (PARSOMEN_BOLGE if parsomen else ACIK_VURGU))
        halkalar = [[v_(_lon(lo, hk["kaydir"]), la) for lo, la in h] for h in bolge_poligonlari(b)]
        halkalar = [h for h in halkalar if len(h) >= 3]
        if not parsomen:
            for pts_b in halkalar:
                d.polygon(pts_b, fill=(*renk, int(70 * ba)))
                kesikli_cizgi(d, pts_b + pts_b[:1], (*renk, int(230 * ba)), ui(2), u(9), u(6))
            continue
        mi = Image.new("L", gorus.size, 0); dm = ImageDraw.Draw(mi)
        for pts_b in halkalar:
            dm.polygon(pts_b, fill=255)
        m = np.asarray(mi)
        if len(halkalar) > 1:                             # komşu üyelerin dikiş yerlerini kapat
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((ui(5), ui(5)), np.uint8))
        m = cv2.bitwise_and(m, mk_kara)                   # 110m sınırı kıyıda denize taşar: kara maskesiyle kırp
        kenar = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((ui(3), ui(3)), np.uint8)),
                                 (0, 0), u(0.7)).astype(np.float32)
        alfa = np.clip(m.astype(np.float32) * (b.get("alfa", 120) / 255) + kenar * 0.85, 0, 255) * ba
        kat = np.empty((*m.shape, 4), np.uint8)
        kat[..., :3] = renk; kat[..., 3] = alfa.astype(np.uint8)
        gorus.alpha_composite(Image.fromarray(kat, "RGBA"))
    rota_adlari = {buyuk(r[0]) for r in rota}
    pts = [v_(r[1], r[2]) for r in rota]
    rota_renk = PARSOMEN_ROTA if parsomen else ACIK_VURGU
    hale = (246, 238, 220, 130) if parsomen else (*ACIK_VURGU, 90)
    # menzil çemberi (füze/uçak menzili): merkezden büyüyen kesikli çember + hafif dolgu
    for mi_, mz in enumerate(sh.get("menzil", [])):
        m0 = (ipucu_zamani(oge, mz["ipucu"], 1.2) - 0.4) if mz.get("ipucu") else 1.2 + 0.6 * mi_
        mp = yumusak_cik((t - m0) / 1.6)
        if mp <= 0:
            continue
        lo_, la_ = _lon(mz["merkez"][0], hk["kaydir"]), mz["merkez"][1]
        dla = mz["km"] / 111.0 * mp
        cem = [v_(lo_ + dla / max(0.2, math.cos(math.radians(la_))) * math.cos(a_), la_ + dla * math.sin(a_))
               for a_ in (2 * math.pi * i / 96 for i in range(97))]
        d.polygon(cem, fill=(*rota_renk, 34))
        kesikli_cizgi(d, cem, (*rota_renk, 240), ui(3), u(12), u(8))
        mx_, my_ = v_(lo_, la_)
        d.ellipse((mx_ - u(6), my_ - u(6), mx_ + u(6), my_ + u(6)), fill=(245, 245, 240, 255), outline=(*rota_renk, 255),
                  width=ui(3))
    # oklar (baskı/saldırı yönü): eğri gövde söylendiği anda uzar, ucunda dolu ok başı
    for oi, ok in enumerate(sh.get("oklar", [])):
        o0 = (ipucu_zamani(oge, ok["ipucu"], 1.4) - 0.5) if ok.get("ipucu") else 1.4 + 0.5 * oi
        op = yumusak((t - o0) / 0.9)
        if op <= 0:
            continue
        a_, b_ = v_(_lon(ok["den"][0], hk["kaydir"]), ok["den"][1]), v_(_lon(ok["e"][0], hk["kaydir"]), ok["e"][1])
        eg = _ok_egrisi(a_, b_, ok.get("egri", 0.18))
        eg = eg[:max(2, int(len(eg) * op))]
        kal = ok.get("kalin", 8)                          # kapakta daha kalın (kapak.py)
        d.line(eg, fill=hale, width=ui(kal + 7), joint="curve")
        d.line(eg, fill=(*rota_renk, 255), width=ui(kal), joint="curve")
        _ok_ucu(d, eg[-1], eg[-3] if len(eg) > 2 else eg[0], (*rota_renk, 255), u(kal * 3.75))
    # çizilen etiket kutuları (çakışma önleme); rota işaretçileri de engeldir (HENDAYE işaretçisi SAN SEBASTIÁN
    # etiketinin üstüne geliyordu, 2026-10-31)
    kutular = [(x - u(8), y - u(8), x + u(8), y + u(8)) for x, y in pts]
    if parsomen and KIMLIK.get("harita_topo"):           # kutusuz italik ad rota çizgisine binmesin: çizgi de engel
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n_ = max(1, int(math.hypot(xb - xa, yb - ya) // u(18)))
            kutular += [(xa + (xb - xa) * j / n_ - u(5), ya + (yb - ya) * j / n_ - u(5),
                         xa + (xb - xa) * j / n_ + u(5), ya + (yb - ya) * j / n_ + u(5)) for j in range(1, n_)]
    for vi, v in enumerate(sh.get("vurgu", [])):
        v0 = (ipucu_zamani(oge, v["ipucu"], 2.2) - 0.3) if v.get("ipucu") else 2.2
        ta = k01((t - v0) / 1.0)
        s = buyuk(v["metin"])
        if ta <= 0 or s in rota_adlari or v.get("gizli"):   # rota etiketiyle aynı yer iki kez yazılmaz; gizli = yalnız kadraj
            continue
        tx, ty = v_(_lon(v["lon"], hk["kaydir"]), v["lat"])
        if v.get("nokta"):                                # şehir: nokta işareti + koyu kutulu etiket (rota etiketi gibi)
            d.ellipse((tx - u(5), ty - u(5), tx + u(5), ty + u(5)), fill=(*rota_renk, int(255 * ta)),
                      outline=(245, 245, 240, int(255 * ta)), width=ui(2))
            if parsomen and KIMLIK.get("harita_topo"):
                kutular.append((tx - u(8), ty - u(8), tx + u(8), ty + u(8)))
                _topo_ad(d, gorus, kutular, v["metin"], tx, ty, ta)
                continue
            tw = yazi_g(s, lf, 2); bw, bh = tw + u(14), u(26)
            kutular.append((tx - u(8), ty - u(8), tx + u(8), ty + u(8)))
            kutu = kutu_yerlestir((tx + u(12), ty - u(14), tx + u(12) + bw, ty - u(14) + bh), kutular,
                                  [(0, 0), (-bw - u(24), 0), (-bw / 2 - u(12), u(16)), (-bw / 2 - u(12), -u(16) - bh)],
                                  alan=gorus.size)
            kutular.append(kutu)
            d.rectangle(kutu, fill=(14, 14, 14, int(225 * ta)))
            yaz(d, (kutu[0] + u(7), kutu[1] + u(2)), s, lf, (240, 240, 236, int(255 * ta)), 2)
            continue
        f, ar = vf_, var_
        tw, th = yazi_g(s, f, ar), u(40 if parsomen else 44)
        # önce dikey, sonra yatay kaymalar: iki bölge adı üst üste binmesin (V10 taslağı: ISTANBUL/BULGARIA,
        # SEVASTOPOL/BLACK SEA)
        kay_ = [(0, 0), (0, th + u(6)), (0, -th - u(6)), (0, 2 * (th + u(6))), (0, -2 * (th + u(6))),
                (tw * 0.6, th + u(6)), (-tw * 0.6, th + u(6)), (tw * 0.6, -th - u(6)), (-tw * 0.6, -th - u(6))]
        kutu = kutu_yerlestir((tx - tw / 2, ty - th / 2, tx + tw / 2, ty + th / 2), kutular, kay_, alan=gorus.size)
        kutular.append(kutu)
        if parsomen:                                      # referans: aralıklı serif; koyu zeminde krem, açıkta mürekkep
            alt = np.asarray(gorus.crop(tuple(int(x) for x in kutu)).convert("L"))
            if alt.size and alt.mean() < 150:             # bölge dolgusu / deniz: krem yazı, koyu yumuşak gölge
                for dx, dy, al in ((u(2), u(2), 150), (u(1), u(1), 110), (-u(1), 0, 60)):
                    yaz(d, (kutu[0] + dx, kutu[1] + dy), s, f, (38, 26, 16, int(al * ta)), ar)
                yaz(d, (kutu[0], kutu[1]), s, f, (246, 238, 220, int(250 * ta)), ar)
            else:                                         # bej kara: koyu mürekkep, açık hale
                for dx, dy in ((u(1), u(1)), (-u(1), -u(1)), (u(1), -u(1)), (-u(1), u(1))):
                    yaz(d, (kutu[0] + dx, kutu[1] + dy), s, f, (236, 226, 200, int(120 * ta)), ar)
                yaz(d, (kutu[0], kutu[1]), s, f, (58, 42, 26, int(235 * ta)), ar)
            continue
        yaz(d, (kutu[0] + u(2), kutu[1] + u(2)), s, f, (0, 0, 0, int(110 * ta)), 12)      # kar/açık zeminde gölge
        yaz(d, (kutu[0], kutu[1]), s, f, (255, 255, 255, int(165 * ta)), 12)
    uz = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    rb = ipucu_zamani(oge, sh.get("rota_bitis"), None)   # 2026-11-11: varış anlatımdaki kelimeye bağlanabilir
    ilerle = (k01((t - 0.6) / max(1.0, rb - 0.6)) if rb else yumusak((t - 0.6) / min(3.6, sure * 0.6))) * sum(uz)
    cizili, ulasilan = pts[:1], min(1, len(pts))
    for (a, b), L in zip(zip(pts, pts[1:]), uz):
        # pay: rota bitince kalan, kayan nokta hatasıyla son parçadan epsilon kısa kalıp son işaretçiyi (MOSCOW)
        # kare kare yakıp söndürüyordu (V8 s094; kamera kaydıkça uzunluklar değişiyor)
        if ilerle >= L - 1e-6:
            cizili.append(b); ilerle -= L; ulasilan += 1
        else:
            r = ilerle / L if L else 0
            cizili.append((a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r)); break
    topo = parsomen and KIMLIK.get("harita_topo")       # 2026-11-17 (atlas 15): kesikli rota, italik yer adı, koordinat
    if t > 0.6 and len(cizili) > 1:
        # rota çizgisi 2026-11-11'de kalınlaştı (3 → 4,5 birim; 1080p'de ince kalıyordu); `"ok": true` → ucunda ok başı
        if topo:
            kesikli_cizgi(d, cizili, hale, ui(10), u(16), u(9))
            kesikli_cizgi(d, cizili, (*rota_renk, 255), ui(4.5), u(16), u(9))
        else:
            d.line(cizili, fill=hale, width=ui(11), joint="curve")
            d.line(cizili, fill=(*rota_renk, 255), width=ui(4.5), joint="curve")
        # ok başı yalnız adsız uçta ya da rota ilerlerken: adlı varış noktasında işaretçinin üstüne biniyordu
        if sh.get("ok") and math.dist(cizili[-1], cizili[-2]) > 1 and (ulasilan < len(rota) or not rota[-1][0]):
            _ok_ucu(d, cizili[-1], cizili[-2], (*rota_renk, 255), u(24))
    for i, r in enumerate(rota[:ulasilan]):
        if not r[0]:                                     # adsız ara nokta (sınırın nehir/kıvrım izi): işaretçi yok
            continue
        x, y = pts[i]
        d.ellipse((x - u(6), y - u(6), x + u(6), y + u(6)), fill=(245, 245, 240, 255), outline=(*rota_renk, 255),
                  width=ui(3))
        if topo:                                          # italik yer adı, kutusuz, açık hale
            _topo_ad(d, gorus, kutular, r[0], x, y, 1.0)
            continue
        s = buyuk(r[0]); tw = yazi_g(s, lf, 2); bw, bh = tw + u(14), u(26)
        # etiket önce sağda; çakışırsa solda, altta, üstte denenir (GIBRALTAR/ORAN, HENDAYE/SAN SEBASTIÁN çakışıyordu)
        kutu = kutu_yerlestir((x + u(12), y - u(14), x + u(12) + bw, y - u(14) + bh), kutular,
                              [(0, 0), (-bw - u(24), 0), (-bw / 2 - u(12), u(16)), (-bw / 2 - u(12), -u(16) - bh)],
                              alan=gorus.size)
        kutular.append(kutu)
        d.rectangle(kutu, fill=(14, 14, 14, 225))
        yaz(d, (kutu[0] + u(7), kutu[1] + u(2)), s, lf, (240, 240, 236, 255), 2)
    gorus.alpha_composite(ust)
    if parsomen:
        cikis = gorus
    else:
        cikis = Image.fromarray(cv2.warpPerspective(np.asarray(gorus), PERSP_CV, (W, H),
                                                    flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                                                    borderMode=cv2.BORDER_CONSTANT, borderValue=0), "RGBA")
        cikis.alpha_composite(PUS)
    a = k01((t - 0.3) / 0.5)
    if parsomen:
        # başlık plakası (2026-11-11): bej karada köşe gölgesi yanık lekesi gibi duruyordu; tarih kutusu ve rota
        # etiketleriyle aynı dilde koyu, yarı saydam plaka — yazı kadar geniş, soldan açılır
        pw = max(yazi_g(buyuk(sh.get("yil", "")), font(SANS_KALIN, 23), 3), yazi_g(sh.get("baslik", ""), font(SERIF, 32, KALIN)))
        if pw > 0:
            plaka = Image.new("RGBA", cikis.size, (0, 0, 0, 0))
            ImageDraw.Draw(plaka).rectangle((u(42), u(30), u(42) + (pw + u(40)) * yumusak_cik((t - 0.2) / 0.5), u(116)),
                                            fill=(18, 15, 12, 205))
            cikis.alpha_composite(plaka)
    else:
        cikis.alpha_composite(GOLGE)
    d = Cizim(cikis)
    for dx, dy in ((u(2), u(2)), (u(1), u(1))):              # kar/açık zeminde okunsun diye yumuşak koyu gölge
        yaz(d, (u(60) + dx, u(42) + dy), buyuk(sh.get("yil", "")), font(SANS_KALIN, 23), (0, 0, 0, int(120 * a)), 3)
        yaz(d, (u(60) + dx, u(66) + dy), sh.get("baslik", ""), font(SERIF, 32, KALIN), (0, 0, 0, int(140 * a)))
    yaz(d, (u(60), u(42)), buyuk(sh.get("yil", "")), font(SANS_KALIN, 23), (*ACIK_VURGU, int(255 * a)), 3)
    yaz(d, (u(60), u(66)), sh.get("baslik", ""), font(SERIF, 32, KALIN), (245, 242, 235, int(255 * a)))
    if parsomen and KIMLIK.get("harita_topo"):            # merkez koordinatı, sağ alt köşe (atlas 15)
        ham = harita_kapsam(sh)
        mlon = (max(p_[0] for p_ in ham) + min(p_[0] for p_ in ham)) / 2
        mlat = (max(p_[1] for p_ in ham) + min(p_[1] for p_ in ham)) / 2
        ks = f"{_dms(mlat, 'NS')}   {_dms(mlon, 'EW')}"
        fk = font(SANS, 20); kx, ky = W - u(40) - yazi_g(ks, fk, 2), H - u(44)
        yaz(d, (kx + u(1), ky + u(1)), ks, fk, (236, 226, 200, int(150 * a)), 2)
        yaz(d, (kx, ky), ks, fk, (*PARSOMEN_KIYI_CIZGI, int(235 * a)), 2)
    return cikis


def _dms(x, yon):
    h = yon[0] if x >= 0 else yon[1]
    x = abs(x); g = int(x); dk = int(round((x - g) * 60))
    if dk == 60:
        g, dk = g + 1, 0
    return f"{g}°{dk:02d}' {h}"


def _topo_ad(d, gorus, kutular, ad, x, y, ta):
    """Topografya dili yer adı (2026-11-17): italik serif, kutusuz, yazıldığı gibi (büyük harfe çevrilmez); zemine göre
    koyu mürekkep + açık hale ya da krem + koyu gölge. Çakışırsa sağ/sol/alt/üst denenir."""
    f = font(ITALIK, 30, 500)
    tw, th = yazi_g(ad, f), u(38)
    kutu = kutu_yerlestir((x + u(12), y - th / 2 - u(2), x + u(12) + tw, y + th / 2), kutular,
                          [(0, 0), (-tw - u(24), 0), (-tw / 2 - u(12), th / 2 + u(10)), (-tw / 2 - u(12), -th / 2 - u(10) - th)],
                          alan=gorus.size)
    kutular.append(kutu)
    alt = np.asarray(gorus.crop(tuple(int(v) for v in kutu)).convert("L"))
    if alt.size and alt.mean() < 150:
        yaz(d, (kutu[0] + u(2), kutu[1] + u(2)), ad, f, (20, 24, 26, int(160 * ta)))
        yaz(d, (kutu[0], kutu[1]), ad, f, (246, 240, 226, int(250 * ta)))
    else:
        for dx, dy in ((u(1), u(1)), (-u(1), -u(1)), (u(1), -u(1)), (-u(1), u(1))):
            yaz(d, (kutu[0] + dx, kutu[1] + dy), ad, f, (236, 230, 214, int(150 * ta)))
        yaz(d, (kutu[0], kutu[1]), ad, f, (*PARSOMEN_ROTA, int(245 * ta)))


# --- grafik
@lru_cache(None)
def _grafik_zemin():
    n = gurultu(W, H, 21)
    rr = np.sqrt(((_xx - W * .45) / W) ** 2 + ((_yy - H * .35) / H) ** 2)
    b = (1 - np.clip(rr * 1.4, 0, 1)) * 0.9 + 0.1 * n
    # kimlik grafik zeminini verebilir (2026-11-16): KIMLIK["grafik"] = {"taban": rgb, "artis": rgb, "izgara": rgb}
    gz = KIMLIK.get("grafik") or dict(taban=(16, 12, 11), artis=(34, 22, 19), izgara=(255, 245, 235))
    im = Image.fromarray(np.stack([t0 + a * b for t0, a in zip(gz["taban"], gz["artis"])], -1).astype(np.uint8)).convert("RGBA")
    izgara = (*gz["izgara"], 26)
    ust = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ust); rng = random.Random(5)
    for x in range(-20, 1280 + 40, 118):              # el çizimi gibi titrek ızgara (tasarım birimi)
        d.line([(u(x + 4 * math.sin(y / 90 + x) + rng.uniform(-1, 1)), u(y)) for y in range(0, 720 + 30, 30)],
               fill=izgara, width=ui(2))
    for y in range(30, 720 + 40, 112):
        d.line([(u(x), u(y + 4 * math.sin(x / 110 + y) + rng.uniform(-1, 1))) for x in range(0, 1280 + 30, 30)],
               fill=izgara, width=ui(2))
    im.alpha_composite(ust)
    return im


def grafik(oge, t):
    sh = oge["sahne"]
    if sh.get("tur") == "cizgi":
        return _cizgi_grafik(oge, t)
    tuval = _grafik_zemin().copy(); d = Cizim(tuval)
    a = k01(t / 0.5)
    yaz(d, (u(70), u(62)), buyuk(sh.get("ust", "")), font(SANS, 18), (*ACIK_VURGU, int(255 * a)), 3)
    yaz(d, (u(70), u(82)), sh["baslik"], font(SERIF, 38, KALIN), (240, 238, 232, int(255 * a)))
    cub = sh["cubuklar"]
    vmax = max(abs(c[1]) for c in cub) or 1
    # yerleşim çubuk sayısına göre (2026-11-11): 2–3 çubuklu grafikte ince çubuklar üstte kalıp ekranın %60'ı boş
    # duruyordu → az çubukta kalın çubuk, büyük yazı, blok dikeyde (biraz yukarıda) ortalanır
    n_c = len(cub)
    kalin, vb, lb, eb = ((40, 46, 24, 24) if n_c <= 2 else (34, 42, 23, 23) if n_c == 3 else
                         (26, 36, 21, 21) if n_c == 4 else (20, 34, 20, 20))
    lf, vf, ef = font(SANS, lb), font(SANS_KALIN, vb), font(ITALIK, eb, 400)
    ek_say = max((len(c) - 2 for c in cub), default=0)
    aralik = min(150 if n_c <= 3 else 92, 440 / max(1, n_c)) + (eb + 4) * ek_say * (n_c <= 3)
    y_bas = 200 + max(0, (440 - ((n_c - 1) * aralik + kalin + (eb + 6) * ek_say)) * 0.42)

    def bicim(v):
        return sayi_bicim(v, sh.get("ondalik", 1))

    def deger_yazisi(v):
        birim = sh.get("birim") or ""
        # para birimi öneki: "$ MILLION" → "$825 MILLION" (İngilizce yazım; "825 $ MILLION" değil, 2026-11-06)
        on, birim = (birim[0], birim[1:].strip()) if birim[:1] in "$£€" and birim[:1] else ("", birim)
        # yüzde İngilizcede bitişik ("50%"); diğer dillerde boşluklu ("50 %")
        return on + bicim(v) + ((birim if birim.startswith("%") and _ingilizce_sayi() else f" {birim}") if birim else "")
    # en uzun çubuk değer yazısına binmesin (V9 s029: "10.8 BILLION MARKS" çubuğun ucunun altında kalıyordu, 2026-11-11)
    gen_tas = max(yazi_g(deger_yazisi(c[1]), vf) for c in cub) / u(1)
    boy = min(640, 1210 - gen_tas - 24 - 330)
    for i, (etiket, v, *ekler) in enumerate(cub):
        # çubuk, değeri anlatımda söylendiği anda hedefe varır (0,9 sn büyür); söylenmiyorsa sıralı zamanlama
        sabit = 0.7 + i * min(0.75, (oge["sure"] - 2) / max(1, len(cub)))
        soz = metin_zamani(oge, bicim(v))
        t0 = max(0.3, soz[0] - 0.9) if soz else sabit
        if t < t0:
            continue
        p = yumusak_cik((t - t0) / (0.9 if soz else 1.0))
        y = y_bas + i * aralik
        al = int(255 * k01((t - t0) / 0.3))
        yaz(d, (u(70), u(y + kalin / 2 - lb * 0.6)), buyuk(etiket), lf, (235, 232, 226, al), 2)
        d.rectangle((u(330), u(y), u(330 + boy * abs(v) / vmax * p), u(y + kalin)), fill=(*ACIK_VURGU, 255))
        s = deger_yazisi(v * p)
        yaz(d, (u(1210) - yazi_g(s, vf), u(y + kalin / 2 - vb * 0.56)), s, vf, (*ACIK_VURGU, al))
        for j, ek in enumerate(ekler):      # anlatımda geçen ek değer (ör. oy oranı): söylendiği anda yazılır
            e0, esure = soylenme(oge, ek, None)
            if e0 is None or t < e0 - 0.1:
                continue
            n = yazim_orani(t - e0 + 0.1, ek, esure)
            yaz(d, (u(1210) - yazi_g(ek, ef), u(y + kalin / 2 + vb * 0.5 + (eb + 2) * j)), ek[:n], ef, (235, 232, 226, 255))
    return sahne_itmesi(oge, tuval, t)                   # durağan; uzun boşlukta çok yavaş kamera yaklaşması


def _ingilizce_sayi():
    return CTX.get("dil", "tr") == "en"


def sayi_bicim(v, ondalik):
    """Ekran sayısı projenin dilinde: İngilizce 350,000 / 2.6; Türkçe ve Almanca 350.000 / 2,6."""
    s = f"{v:,.{ondalik}f}"
    return s if _ingilizce_sayi() else s.replace(",", "X").replace(".", ",").replace("X", ".")


def sayac_metni(s, oran):
    """Metindeki sayıları 0'dan değerine (oran 0..1) sayar; biçim korunur (dile göre binlik ayracı ve ondalık). Yıllar
    sayılmaz."""
    import re
    if oran >= 1:
        return s
    binlik, ond = (",", ".") if _ingilizce_sayi() else (".", ",")

    def cevir(m):
        ham = m.group(0)
        if re.fullmatch(r"1[5-9]\d\d|20\d\d", ham):
            return ham
        ondalik = len(ham.split(ond)[1]) if ond in ham else 0
        return sayi_bicim(float(ham.replace(binlik, "").replace(ond, ".")) * oran, ondalik)
    return re.sub(rf"\d[\d{re.escape(binlik)}]*(?:{re.escape(ond)}\d+)?", cevir, s)


def rakam_soz(oge):
    """Rakamın söylendiği an (sahne içi sn)."""
    soz = ipucu_zamani(oge, oge["sahne"].get("ipucu"), None)
    return soylenme(oge, oge["sahne"]["buyuk"], 1.2)[0] if soz is None else soz


def rakam(oge, t):
    sh = oge["sahne"]
    n = len(sh.get("medya", []))
    yerler = {0: [], 1: [(640, 235, 1.0)], 2: [(420, 240, -3.0), (860, 228, 2.6)]}[n]     # tasarım birimi
    ztur = zemin_turu(oge, krem_olur=True)
    krem = ztur == "krem"                                 # krem kâğıtta yazı mürekkep rengi
    tuval = zemin(ztur, oge["bas"] + t).convert("RGBA")
    ch = None
    for i, (cx, cy, aci) in enumerate(yerler):
        kb = kart_dusur(tuval, medya(oge, i)["yol"], 400, 270, aci, cx, cy, t - 0.15 - 0.45 * i, krem)
        ch = kb[1] if kb else ch
    d = Cizim(tuval)
    soz = rakam_soz(oge)
    # rakam söylendiği anda hedefe varır: SAYAC sn önceden sayarak gelir (yıl sayılmaz); "a → b" ise b kendi anında
    SAYAC = 0.75
    parcalar = [x.strip() for x in buyuk(sh["buyuk"]).split("→")]
    anlar = [soz] + [soylenme(oge, x, soz + 1.2 * (i + 1))[0] for i, x in enumerate(parcalar[1:])]
    ilk = max(1.1 if yerler else 0.3, soz - SAYAC)
    tb = t - ilk
    if tb > 0:
        goster = []
        for x, z in zip(parcalar, anlar):
            if t < max(ilk, z - SAYAC):
                break
            goster.append(sayac_metni(x, yumusak_cik((t - (z - SAYAC)) / SAYAC)))
        s = " → ".join(goster)
        p = yumusak_cik(tb / 0.6)
        bf = font(SERIF, 96, KALIN)
        kh = ui(150)
        katman = Image.new("RGBA", (W, kh), (0, 0, 0, 0)); kd = ImageDraw.Draw(katman)
        yaz(kd, ((W - yazi_g(s, bf, 1)) / 2, u(4)), s, bf, ((34, 29, 24) if krem else (246, 242, 234)) + (int(255 * k01(tb / 0.35)),), 1)
        sc = 1.08 - 0.08 * p
        katman = katman.resize((round(W * sc), round(kh * sc)), Image.BICUBIC)
        yy = u(470 if yerler else 330)
        tuval.alpha_composite(katman, (round((W - katman.width) / 2), round(yy - katman.height / 2)))
        if sh.get("alt"):
            cf = font(ITALIK, 27, 400); cs = sh["alt"]
            yaz(d, ((W - yazi_g(cs, cf)) / 2, yy + u(74)), cs, cf, ((*KOYU_VURGU,) if krem else (222, 216, 205)) + (int(255 * k01((tb - 0.4) / 0.4)),))
        if sh.get("kaynak"):
            # kaynak alt satırın altında küçük harfli satır (2026-11-18, kauçuk pilotu: fotoğrafsız kartta hiç
            # görünmüyordu, fotoğraflı kartta portrenin altına plaka olarak binip künye gibi okunuyordu)
            on = {"de": "Quelle", "en": "Source", "tr": "Kaynak"}.get(CTX.get("dil", "tr"), "Source")
            ks = f"{on}: {sh['kaynak']}"; kf = font(SANS, 21)
            yaz(d, ((W - yazi_g(ks, kf, 1)) / 2, yy + u(74 + (44 if sh.get("alt") else 0))), ks, kf,
                ((90, 84, 74) if krem else (170, 176, 178)) + (int(235 * k01((tb - 0.9) / 0.5)),), 1)
    return sahne_itmesi(oge, tuval, t)                   # durağan; uzun boşlukta çok yavaş kamera yaklaşması


def _yirtik(w, h, tohum):
    """Yırtık kâğıt şerit; w, h çıktı pikselinde."""
    rng = random.Random(tohum)
    m = Image.new("L", (w, h), 0)
    adim = ui(9)
    ImageDraw.Draw(m).polygon([(x, rng.uniform(0, u(7))) for x in range(0, w + 1, adim)] +
                              [(x, h - rng.uniform(0, u(7))) for x in range(w, -1, -adim)], fill=255)
    e = Image.new("RGBA", (w, h), (241, 238, 230, 255)); e.putalpha(m)
    return e


def kisi(oge, t):
    sh = oge["sahne"]
    tuval = zemin(zemin_turu(oge), oge["bas"] + t).convert("RGBA")
    boyut = kart_dusur(tuval, medya(oge, 0)["yol"], 470, 560, -2.0, 520, 345, t - 0.2)
    if boyut and t > 1.0:
        a = k01((t - 1.0) / 0.35)
        nf, rf = font(ITALIK, 40, 500), font(SERIF, 15, KALIN)
        unvan = buyuk(sh.get("unvan", ""))
        w = int(max(yazi_g(sh["isim"], nf), yazi_g(unvan, rf, 1.5)) + u(44))
        e = _yirtik(w, ui(92), sh["id"]); d = ImageDraw.Draw(e)
        yaz(d, (u(22), u(8)), sh["isim"], nf, (22, 20, 18, 255))
        yaz(d, (u(23), u(62)), unvan, rf, KOYU_VURGU + (255,), 1.5)
        e = e.rotate(2.5, Image.BICUBIC, expand=True)
        gl = Image.new("RGBA", e.size, (0, 0, 0, 0)); gl.putalpha(e.getchannel("A").point(lambda v: v * 0.5))
        yerlestir(tuval, gl.filter(ImageFilter.GaussianBlur(u(6))), u(795), u(527), 1.0, a)
        yerlestir(tuval, e, u(790), u(520), 1.06 - 0.06 * yumusak_cik((t - 1.0) / 0.4), a)
    return sahne_itmesi(oge, tuval, t)                   # durağan; uzun boşlukta çok yavaş kamera yaklaşması


def itme_araliklari(olaylar, sure):
    """Değişimsiz uzun boşluklarda kamera yaklaşmasının sürdüğü aralıklar [(baş, son)], sahne içi sn (değişim kuralı,
    2026-10-30): iki olay arası (ya da son olaydan sahne sonuna) boşluk DEGISIM_AZAMI'yı aşıyorsa olaydan 3 sn sonra
    başlar, sonraki olaya kadar sürer. Kesme yok (sert kadraj değişimi sıçrama gibi görünüyordu)."""
    e = sorted({0.0, *[x for x in olaylar if 0 <= x < sure]}) + [sure]
    return [(a + 3.0, z) for a, z in zip(e, e[1:]) if z - a > A.DEGISIM_AZAMI and z - (a + 3.0) > 1.0]


def itme_zoom(olaylar, sure, t):
    """Kesintisiz, çok yavaş yaklaşma: itme aralıklarında geçen süre × ZOOM_HIZ (yumuşak kalkış), en çok %10."""
    d = 0.0
    for a, z in itme_araliklari(olaylar, sure):
        if t > a:
            x = min(t, z) - a
            d += x - 0.5 + 0.5 * (1 - min(1.0, x)) ** 2 if x < 1.0 else x - 0.5
    return min(1.10, 1.0 + A.ZOOM_HIZ * max(0.0, d))


def sahne_olaylari(oge):
    """Kişi, kart panosu, rakam ve grafik sahnesinin ekran olayları (sahne içi sn)."""
    sh = oge["sahne"]
    if sh["tip"] == "kisi":
        return [0.2, 1.0]
    if sh["tip"] == "kartlar":
        return [x for ab in kart_olaylari(oge) for x in ab]
    if sh["tip"] == "rakam":
        soz = rakam_soz(oge)
        return [0.15, 1.0, soz - 0.75, soz]
    if sh["tip"] == "grafik" and sh.get("tur") == "cizgi":
        return [0.5] + cizgi_zamanlari(oge)
    if sh["tip"] == "grafik":
        return [0.5] + [soylenme(oge, sayi_bicim(c[1], sh.get("ondalik", 1)), 0.7 + 0.75 * i)[0]
                        for i, c in enumerate(sh.get("cubuklar", []))]
    if sh["tip"] == "alinti":                             # söz kelime kelime gelir: her saniye bir olay
        bas, bit = alinti_zamanlari(oge)
        return [0.2] + [bas + i for i in range(int(bit - bas) + 1)] + [bit + 0.15]
    if sh["tip"] == "belge":
        return [0.15] + [x + d_ for x in belge_zamanlari(oge) for d_ in (0.0, 0.8)]
    if sh["tip"] == "tez":
        return [x for x in tez_zamanlari(oge) if x is not None]
    if sh["tip"] == "secim":
        ts, oy = secim_zamanlari(oge)
        return ts + ([oy] if oy is not None else [])
    if sh["tip"] == "cizelge":
        zt = cizelge_zamanlari(oge)
        return zt + [max(zt[-1] + 0.8, min(zt[-1] + 1.8, oge["sure"] - 1.8))]
    return []


def sahne_itme_araliklari(oge):
    return itme_araliklari(sahne_olaylari(oge), oge["sure"])


def sahne_itmesi(oge, tuval, t):
    z = itme_zoom(sahne_olaylari(oge), oge["sure"], t)
    return kamera(tuval, z) if z > 1.0005 else tuval


@lru_cache(4)
def _baslik_zemini(yol, yuzler):
    """Başlık kartının durağan fotoğraf zemini (yüze göre kaplama + bulanıklık) bir kez hesaplanır."""
    return kapla_yuz(foto(yol), W, H, list(yuzler)).filter(ImageFilter.GaussianBlur(u(6)))


def baslik(oge, t):
    if KIMLIK.get("baslik_duzen") == "izgara":
        return _baslik_izgara(oge, t)
    sh = oge["sahne"]
    tuval = kamera(_baslik_arka(oge, t), 1.06 + 0.04 * t / oge["sure"]).convert("RGBA")
    if t > 0.35:
        p = yumusak_cik((t - 0.35) / 0.5)
        satirlar = [buyuk(x) for x in (sh.get("satir1"), sh.get("satir2")) if x]
        boy = 56                                    # sığmayan satırda yazı küçülür (V9 s087: kutu kadrajdan taşıyordu)
        while boy > 30 and max(yazi_g(s, font(SERIF, boy, KALIN), 3) for s in satirlar) + u(90) > W - u(80):
            boy -= 2
        f = font(SERIF, boy, KALIN)
        tw = max(yazi_g(s, f, 3) for s in satirlar)
        bw, bh = int(tw + u(90)), ui(40 + 76 * len(satirlar))
        kutu = Image.new("RGBA", (bw, bh), (*KIRMIZI, 240)); d = ImageDraw.Draw(kutu)
        for j, s in enumerate(satirlar):
            yaz(d, ((bw - yazi_g(s, f, 3)) / 2, u(20 + 76 * j) + _orta(f, s, ui(76))), s, f, (*VURGU_YAZI, 255), 3)
        yerlestir(tuval, kutu, W / 2, H / 2, 1.05 - 0.05 * p, k01((t - 0.35) / 0.25))
    return tuval


def _baslik_izgara(oge, t):
    """Bölüm kartı, İsviçre ızgarası (Motion Stil Atlası 03, kullanıcı seçimi 2026-11-17): 8 kolonluk soluk ızgara, solda
    vurgu renginde numara bloğu (soldan kayarak gelir), sağında sola yaslı başlık maskenin içinden çıkar, sert duruş;
    kamera ve dönme yok. satir1 = küçük etiket ("PART ONE"), satir2 = başlık (yazıldığı gibi; büyük harfe çevrilmez),
    alt = italik alt satır, no = numara (yoksa videodaki sırası)."""
    sh = oge["sahne"]
    tuval = _baslik_arka(oge, t).convert("RGBA")
    ust = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ust)
    a = k01(t / 0.3)
    for k in range(1, 8):                                    # ızgara
        x = ui(1280 * k / 8)
        d.line((x, 0, x, H), fill=(255, 255, 255, int(18 * a)), width=max(1, ui(1)))
    baslik_ = sh.get("satir2") or sh.get("satir1") or ""
    etiket = sh.get("satir1") if sh.get("satir2") else None
    no = str(sh.get("no") or f"{oge.get('baslik_no', 1):02d}")
    y0, y1 = 300, 410                                        # tasarım birimi: numara bloğu
    p1 = yumusak_cik((t - 0.15) / 0.45)
    if p1 > 0:
        blok = Image.new("RGBA", (ui(320), ui(y1 - y0)), (*KIRMIZI, 255)); bd = ImageDraw.Draw(blok)
        fn = font(SANS_KALIN, 100)
        yaz(bd, (u(24), _orta(fn, no, u(y1 - y0))), no, fn, (*VURGU_YAZI, 255))
        ust.alpha_composite(blok, (int(-ui(320) * (1 - p1)), ui(y0)))
    p2 = yumusak_cik((t - 0.35) / 0.45)
    if p2 > 0 and baslik_:
        boy = 64
        while boy > 34 and yazi_g(baslik_, font(SERIF, boy, KALIN)) > u(880):
            boy -= 2
        fb = font(SERIF, boy, KALIN)
        kat = Image.new("RGBA", (W, H), (0, 0, 0, 0)); kd = ImageDraw.Draw(kat)
        dy = u(70) * (1 - p2)
        # yumuşak koyu gölge (2026-11-18, kauçuk pilotu s22/s30): açık gri fotoğraf zemininde turkuaz alt satır
        # okunmuyordu; gölge koyu zeminde görünmez
        golge = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(golge)
        yaz(gd, (u(345), u(y0 - 6) + dy), baslik_, fb, (0, 0, 0, 200))
        if sh.get("alt"):
            yaz(gd, (u(347), u(y0 + 74) + dy * 1.4), sh["alt"], font(ITALIK, 28, 400), (0, 0, 0, 230))
        kat.alpha_composite(golge.filter(ImageFilter.GaussianBlur(u(5))))
        kat.alpha_composite(golge.filter(ImageFilter.GaussianBlur(u(2))))
        yaz(kd, (u(345), u(y0 - 6) + dy), baslik_, fb, (245, 242, 235, 255))
        if sh.get("alt"):                                    # vurgu rengi beyazla yarı yarıya: gri zeminde de okunsun
            acik = tuple(int(c + (240 - c) * 0.5) for c in ACIK_VURGU)
            yaz(kd, (u(347), u(y0 + 74) + dy * 1.4), sh["alt"], font(ITALIK, 28, 400), (*acik, 255))
        maske = np.zeros((H, W), np.uint8); maske[ui(y0 - 14):ui(y1 + 4), :] = 255   # maskeden çıkan yazı
        al = np.asarray(kat.getchannel("A"), np.float32) * (maske / 255)
        kat.putalpha(Image.fromarray(al.astype(np.uint8)))
        ust.alpha_composite(kat)
    if etiket:
        p3 = k01((t - 0.55) / 0.3)
        yaz(d, (u(347), u(y0 - 40)), buyuk(etiket), font(SANS_KALIN, 22), (*ACIK_VURGU, int(255 * p3)), 3)
    tuval.alpha_composite(ust)
    return tuval


# --- açılış dosya etiketi (Motion Stil Atlası 06 split-flap; kullanıcı seçimi 2026-11-17: zemin "soluk harita", haritasız
# konuda fildişi dosya kâğıdı; hücre yazısı Lora Bold). Harfler soldan sağa sırayla, saniyede 17 rastgele çevirmeyle oturur.
# Seri biçimi "defter + kayıt" (2026-11-18, War Footing): her savaş bir defter (alt satır), her video o defterde bir kayıt
DOSYA_ETIKET = {"en": ("ENTRY", "DATE", "PLACE"), "tr": ("KAYIT", "TARİH", "YER"), "de": ("EINTRAG", "DATUM", "ORT")}
FLAP_HARF = "ABCDEFGHIJKLMNOPRSTUVWXYZ0123456789"
FLAP_W, FLAP_H, FLAP_ARA = 48, 68, 5                          # tasarım birimi


@lru_cache(256)
def _flap_hucre(ch, kagit=False, olcek=1.0):
    cw, chh = ui(FLAP_W * olcek), ui(FLAP_H * olcek)
    pad = max(2, cw // 8)
    im = Image.new("RGBA", (cw + 2 * pad, chh + 2 * pad), (0, 0, 0, 0))
    gol = Image.new("L", im.size, 0)
    ImageDraw.Draw(gol).rounded_rectangle((pad, pad + chh // 12, pad + cw, pad + chh + chh // 12), max(2, cw // 10),
                                          fill=110 if kagit else 150)
    im.paste((0, 0, 0, 255), (0, 0), gol.filter(ImageFilter.GaussianBlur(max(1, cw // 12))))
    ust_r, alt_r = (30, 34, 38), (24, 27, 31)
    k = Image.new("RGB", (cw, chh), ust_r); kd = ImageDraw.Draw(k)
    kd.rectangle((0, chh // 2, cw, chh), fill=alt_r)
    for i in range(max(1, chh // 11)):
        kd.line((0, i, cw, i), fill=tuple(min(255, c + 12 - 2 * i) for c in ust_r))
    if ch.strip():
        f = font(SERIF, 44 * olcek, KALIN)
        bb = f.getbbox(ch)
        kd.text(((cw - (bb[2] - bb[0])) / 2 - bb[0], (chh - (bb[3] - bb[1])) / 2 - bb[1]), ch, font=f, fill=(240, 236, 226))
        a = np.asarray(k).astype(np.float32); a[chh // 2:] *= 0.88               # alt kanat gölgesi
        k = Image.fromarray(a.astype(np.uint8)); kd = ImageDraw.Draw(k)
    kd.line((0, chh // 2, cw, chh // 2), fill=(6, 7, 8), width=max(1, ui(2 * olcek)))
    kd.line((0, chh // 2 + max(1, ui(2 * olcek)), cw, chh // 2 + max(1, ui(2 * olcek))), fill=(52, 56, 60), width=1)
    for x in (max(1, cw // 16), cw - max(2, cw // 16)):
        kd.rectangle((x - 1, chh // 2 - 2, x, chh // 2 + 2), fill=(62, 66, 70))
    mask = Image.new("L", (cw, chh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, chh - 1), max(2, cw // 10), fill=255)
    im.paste(k, (pad, pad), mask)
    return im


AY_KISA_EN = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def dosya_tarih(sh, dil=None):
    """Kayıt kartında görünen tarih. Senaryoda "05.01.1942" (gün.ay.yıl) ya da "01.1942" yazılır; İngilizcede ay
    adıyla "JAN 05 1942" / "JAN 1942" gösterilir: Amerikalı izleyici "05.01.1942"yi 1 Mayıs diye okuyordu
    (2026-11-18, kauçuk pilotu denetimi). Diğer dillerde ve başka biçimde olduğu gibi kalır."""
    s = str(sh.get("tarih", "") or "")
    if (dil or CTX.get("dil", "en")) != "en":
        return s
    m = re.fullmatch(r"(?:(\d{1,2})\.)?(\d{1,2})\.(\d{4})", s.strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        return s
    ay = AY_KISA_EN[int(m.group(2)) - 1]
    return f"{ay} {int(m.group(1)):02d} {m.group(3)}" if m.group(1) else f"{ay} {m.group(3)}"


def _dosya_zaman(sh):
    n = len(str(sh.get("dosya", ""))) + len(dosya_tarih(sh)) + len(str(sh.get("yer", "")))
    adim = min(0.055, 1.6 / max(1, n))
    return [0.35 + adim * g for g in range(n)]


def dosya_zamanlari(oge):
    """Her hücrenin oturma anı (sahne içi sn), yerleşim sırasıyla."""
    return _dosya_zaman(oge["sahne"])


def _dosya_zemini(oge):
    zt = zemin_turu(oge)
    kagit = not zt.startswith("harita:")                     # haritasız konuda fildişi dosya kâğıdı
    return zemin("krem" if kagit else zt).convert("RGBA"), kagit


def dosya(oge, t):
    tuval, kagit = _dosya_zemini(oge)
    _dosya_blok(tuval, oge["sahne"], t, kagit)
    return tuval


def _dosya_blok(tuval, sh, t, kagit, alt_alfa=1.0):
    """Split-flap kayıt bloğu (kayıt no + tarih / yer + defter satırı); t: bloğun kendi saati (sn).
    Bloğun sol kenarını (çıktı pikseli değil, tasarım birimi) döndürür."""
    et = DOSYA_ETIKET.get(CTX.get("dil", "en"), DOSYA_ETIKET["en"])
    satirlar = [[(et[0], buyuk(str(sh.get("dosya", "")))), (et[1], buyuk(dosya_tarih(sh)))],
                [(et[2], buyuk(str(sh.get("yer", ""))))]]
    adim = FLAP_W + FLAP_ARA
    genis = [sum(len(m) for _, m in s) * adim + (len(s) - 1) * 2 * adim for s in satirlar]
    olcek = min(1.0, 1120 / max(genis + [1]))
    adim *= olcek
    x0 = (1280 - max(genis) * olcek) / 2
    ts = _dosya_zaman(sh)
    renk_et = (KIRMIZI if kagit else ACIK_VURGU)
    a = k01(t / 0.25)
    g, ys = 0, (262, 412)                                   # blok dikeyde ortalı (tasarım birimi)
    for si, satir in enumerate(satirlar):
        x = x0
        for ad, metin in satir:
            if metin:
                yaz_saydam(tuval, (u(x + 2), u(ys[si] - 34)), ad, font(SANS, 20), (*renk_et, int(255 * a)), 2)
            for ch in metin:
                if t < 0.15:
                    goster = " "
                elif t < ts[g]:
                    goster = FLAP_HARF[(g * 7 + int(t * 17) * 13) % len(FLAP_HARF)]
                else:
                    goster = ch
                tuval.alpha_composite(_flap_hucre(goster, kagit, round(olcek, 3)), (int(u(x)), int(u(ys[si]))))
                x += adim; g += 1
            x += 2 * adim
    if sh.get("alt"):
        p = k01((t - (ts[-1] if ts else 0.5) - 0.2) / 0.4) * alt_alfa
        f = font(ITALIK, 30, 400)
        yaz_saydam(tuval, (u(x0), u(530)), sh["alt"], f, ((40, 44, 48) if kagit else (240, 236, 226)) + (int(255 * p),))
    return x0


# --- kapanış mührü (2026-11-18, War Footing imzası C): açılıştaki kayıt kartı geri gelir, üstüne "PAID" mührü basılır
# + italik "Paid by: …" satırı (her videoda yeni); `sonraki` verilmişse harfler dönerek bir sonraki kayda çevrilir.
MUHUR_ETIKET = {"en": ("PAID", "ENTRY {} · CLOSED", "Paid by: {}", "Next entry"),
                "tr": ("ÖDENDİ", "KAYIT {} · KAPANDI", "Ödeyen: {}", "Sıradaki kayıt"),
                "de": ("BEZAHLT", "EINTRAG {} · GESCHLOSSEN", "Bezahlt von: {}", "Nächster Eintrag")}
MUHUR_BAS, MUHUR_GECIS = 0.45, 2.3                        # mührün indiği an / sonraki kayda dönüş anı (sahne içi sn)
MUHUR_X = 1040                                            # mührün yatay merkezi (tasarım birimi)


@lru_cache(8)
def _damga(ust, alt, renk, olcek=1.0):
    w, h = ui(430 * olcek), ui(168 * olcek)
    m = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(m)
    r = (*renk, 235)
    d.rounded_rectangle((ui(4 * olcek), ui(4 * olcek), w - ui(4 * olcek), h - ui(4 * olcek)), ui(12 * olcek), outline=r,
                        width=max(2, ui(6 * olcek)))
    d.rounded_rectangle((ui(16 * olcek), ui(16 * olcek), w - ui(16 * olcek), h - ui(16 * olcek)), ui(7 * olcek), outline=r,
                        width=max(1, ui(2 * olcek)))
    boy = 80 * olcek                                        # uzun dilde ("BEZAHLT") mühre sığana dek küçülür
    while yazi_g(ust, font(SERIF, boy, 700)) > w - ui(60 * olcek) and boy > 30:
        boy = round(boy * 0.92, 1)
    fu = font(SERIF, boy, 700)
    d.text((w / 2, ui(74 * olcek)), ust, font=fu, fill=r, anchor="mm")
    fa = font(SANS, 25 * olcek)
    d.text((w / 2, ui(132 * olcek)), alt, font=fa, fill=r, anchor="mm")
    rng = np.random.default_rng(3)                          # mürekkep düzensizliği (sabit tohum: kareden kareye aynı)
    a = np.asarray(m).copy()
    dolu = a[..., 3] > 0
    a[..., 3] = np.where(dolu & (rng.random(dolu.shape) < 0.22), (a[..., 3] * rng.uniform(0.25, 0.8, dolu.shape)).astype(np.uint8),
                         a[..., 3])
    return Image.fromarray(a).rotate(-9, expand=True, resample=Image.BICUBIC)


def muhur(oge, t):
    sh = oge["sahne"]
    dil = CTX.get("dil", "en")
    et = MUHUR_ETIKET.get(dil, MUHUR_ETIKET["en"])
    tuval, kagit = _dosya_zemini(oge)
    sonraki = sh.get("sonraki")
    tg = MUHUR_GECIS if sonraki else None
    if tg is not None and t >= tg:                          # harfler sonraki kayda döner
        yeni = dict(sonraki)
        if not yeni.get("alt"):
            parca = [x.strip() for x in (sh.get("alt") or "").split(" · ") if x.strip()]
            # numaralı defterde "Book II"; numarasız defterde ("Book · The Spice Wars") defterin adı
            defter = (parca[0] if len(parca[0].split()) > 1 or len(parca) == 1 else parca[1]) if parca else ""
            yeni["alt"] = et[3] + (f" · {defter}" if defter else "")
        _dosya_blok(tuval, yeni, t - tg + 0.15, kagit)
        return tuval
    sonme = 1.0 - (k01((t - (tg - 0.35)) / 0.3) if tg else 0.0)
    x0 = _dosya_blok(tuval, sh, 99.0, kagit, alt_alfa=sonme)
    p = k01((t - MUHUR_BAS) / 0.12)
    if p > 0:
        renk = KIRMIZI if kagit else ACIK_VURGU
        dm = _damga(et[0], et[1].format(sh.get("dosya", "")), renk, 0.9).copy()
        olc = 1.22 - 0.22 * p                               # damga yukarıdan iner, iz bırakır
        if olc != 1.0:
            dm = dm.resize((max(1, int(dm.width * olc)), max(1, int(dm.height * olc))), Image.BICUBIC)
        al = dm.getchannel("A").point(lambda v: int(v * p * sonme))
        dm.putalpha(al)
        cx, cy = u(MUHUR_X), u(592)                         # yer satırının sağ altı: hücrelerin üstüne binmez
        tuval.alpha_composite(dm, (int(cx - dm.width / 2), int(cy - dm.height / 2)))
    if sh.get("odeyen"):
        q = k01((t - MUHUR_BAS - 0.45) / 0.4) * sonme
        s = et[2].format(sh["odeyen"])                       # defter satırının altında, aynı hizada
        f = _sigdir_font(ITALIK, 32, 400, [s], u(MUHUR_X - 225) - u(x0))   # mühre değmesin
        yaz_saydam(tuval, (u(x0), u(578)), s, f, ((40, 44, 48) if kagit else (240, 236, 226)) + (int(255 * q),))
    return tuval


# --- seçim kartı / CTA (2026-11-18, War Footing): "sonraki kaydı sen seç". İki aday dosya kartı söylendikçe gelir,
# numaraları (1 / 2) split-flap hücrede döner; "write 1 or 2" söylenince kartların çerçevesi vurgulanır.
SECIM_ETIKET = {"en": "NEXT ENTRY · YOUR CHOICE", "tr": "SIRADAKİ KAYIT · SEÇİM SENİN", "de": "NÄCHSTER EINTRAG · DEINE WAHL"}
SECIM_OY_IPUCU = {"en": "write", "tr": "yaz", "de": "schreib"}
KART_W, KART_H, KART_ARA = 470, 300, 60                    # tasarım birimi


def _sar(metin, f, genislik, en_cok=2):
    satirlar, s = [], ""
    for k in metin.split():
        aday = f"{s} {k}".strip()
        if s and yazi_g(aday, f) > genislik:
            satirlar.append(s); s = k
        else:
            s = aday
    if s:
        satirlar.append(s)
    if len(satirlar) > en_cok:                              # sığmayan kısım son satıra katılır, yazı küçülmez
        satirlar = satirlar[:en_cok - 1] + [" ".join(satirlar[en_cok - 1:])]
    return satirlar


def secim_zamanlari(oge):
    """([kart_1 anı, kart_2 anı], oy anı ya da None) — sahne içi sn."""
    sh = oge["sahne"]
    ts = []
    for i, a in enumerate((sh.get("adaylar") or [])[:2]):
        yedek = 0.4 + 1.8 * i
        z = ipucu_zamani(oge, a.get("ipucu"), None) if a.get("ipucu") else None
        if z is None:
            z = soylenme(oge, a.get("baslik", ""), yedek)[0]
        z = max(0.25, z - 0.15)
        ts.append(z if not ts else max(ts[-1] + 0.6, z))
    oy = ipucu_zamani(oge, sh.get("oy_ipucu") or SECIM_OY_IPUCU.get(CTX.get("dil", "en"), "write"), None)
    return ts, oy


@lru_cache(8)
def _secim_karti(baslik, alt, kagit_zemin):
    w, h, pay = ui(KART_W), ui(KART_H), ui(26)
    im = Image.new("RGBA", (w + 2 * pay, h + 2 * pay), (0, 0, 0, 0))
    gol = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(gol).rounded_rectangle((pay + ui(6), pay + ui(10), pay + w + ui(6), pay + h + ui(10)), ui(10),
                                          fill=(0, 0, 0, 90 if kagit_zemin else 150))
    im.alpha_composite(gol.filter(ImageFilter.GaussianBlur(ui(10))))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pay, pay, pay + w, pay + h), ui(10), fill=(236, 231, 218, 255), outline=(*KIRMIZI, 255),
                        width=max(1, ui(1.5)))
    f = font(SERIF, 31, 700)
    y = pay + ui(150)
    for s in _sar(baslik, f, w - ui(72)):
        yaz(d, (pay + ui(36), y), s, f, (24, 28, 32, 255)); y += ui(42)
    if alt:
        yaz(d, (pay + ui(36), pay + h - ui(50)), buyuk(alt), font(SANS, 20), (*KIRMIZI, 255), 2)
    return im


def secim(oge, t):
    sh = oge["sahne"]
    tuval, kagit = _dosya_zemini(oge)
    et = SECIM_ETIKET.get(CTX.get("dil", "en"), SECIM_ETIKET["en"])
    ef = font(SANS, 22)
    yaz_saydam(tuval, ((W - yazi_g(et, ef, 4)) / 2, u(92)), et, ef,
               (*(KIRMIZI if kagit else ACIK_VURGU), int(255 * k01(t / 0.3))), 4)
    ts, oy = secim_zamanlari(oge)
    pay = ui(26)
    for i, (a, ti) in enumerate(zip((sh.get("adaylar") or [])[:2], ts)):
        p = yumusak_cik((t - ti) / 0.45)
        if p <= 0:
            continue
        alt = " · ".join(str(x) for x in (a.get("tarih"), a.get("yer")) if x)
        kart = _secim_karti(a.get("baslik", ""), alt, kagit).copy()
        no = str(i + 1)
        ch = no if t >= ti + 0.55 else FLAP_HARF[(i * 7 + int(t * 17) * 13) % len(FLAP_HARF)]
        kart.alpha_composite(_flap_hucre(ch, True, 1.3), (pay + ui(32), pay + ui(30)))
        if oy is not None and t >= oy:                      # "write 1 or 2": çerçeve vurgusu
            q = k01((t - oy) / 0.3)
            Cizim(kart).rounded_rectangle((pay, pay, pay + ui(KART_W), pay + ui(KART_H)), ui(10),
                                          outline=(*KIRMIZI, int(255 * q)), width=max(2, ui(4)))
        if p < 1:
            kart.putalpha(kart.getchannel("A").point(lambda v, p=p: int(v * p)))
        cx = 640 + (i - 0.5) * (KART_W + KART_ARA)
        tuval.alpha_composite(kart, (int(u(cx) - kart.width / 2), int(u(392) - kart.height / 2 + u(22) * (1 - p))))
    return tuval


def _baslik_arka(oge, t):
    """Başlık / tez kartının zemini: varsa bulanık, karartılmış görsel (film ya da fotoğraf), yoksa koyu kâğıt."""
    sh = oge["sahne"]
    if not sh.get("medya"):
        return zemin(zemin_turu(oge), oge["bas"] + t)
    m = medya(oge, 0)
    if m["tur"] == "klip":
        k = klip_karesi(m["hazir"], t, m.get("hazir_w"), m.get("renkli"))
        zem = Image.fromarray(k if m.get("renkli") else TON_LUT[k]).resize((W, H)).filter(ImageFilter.GaussianBlur(u(6)))
    else:
        zem = _baslik_zemini(m["yol"], tuple(map(tuple, m.get("yuzler") or [])))
    return ImageEnhance.Brightness(zem).enhance(0.45)


# --- tez kartı (2026-11-04, referans Qb3h9aacNC0: "THE FINNS HAD WON THE ADMIRATION OF THE WORLD. / THEY HAD NOT WON
# THE WAR."): koyu zeminde ortada büyük serif cümle, ikinci cümle vurgu kutusunda; her satır söylendiği anda gelir.
TEZ_GENISLIK = 1040                                       # tasarım birimi


def tez_zamanlari(oge):
    """(satir1 anı, satir2 anı) sahne içi sn: söylendiği an, söylenmiyorsa sabit."""
    sh = oge["sahne"]
    t1 = max(0.25, soylenme(oge, sh["satir1"], 0.4)[0] - 0.1)
    t2 = max(t1 + 0.6, soylenme(oge, sh["satir2"], t1 + 1.4)[0] - 0.1) if sh.get("satir2") else None
    return t1, t2


@lru_cache(64)
def _tez_satirlari(metin, boy):
    f = font(SERIF, boy, KALIN)
    return f, _satir_bol(buyuk(metin), f, u(TEZ_GENISLIK))


def tez(oge, t):
    sh = oge["sahne"]
    tuval = _baslik_arka(oge, t).convert("RGBA")
    t1, t2 = tez_zamanlari(oge)
    boy = 44 if max(len(sh["satir1"]), len(sh.get("satir2") or "")) <= 48 else 36
    f, s1 = _tez_satirlari(sh["satir1"], boy)
    s2 = _tez_satirlari(sh["satir2"], boy)[1] if sh.get("satir2") else []
    ad = u(boy * 1.32)                                    # satır aralığı
    y = H / 2 - (len(s1) + len(s2)) * ad / 2 - u(4)
    d = Cizim(tuval)
    a1 = yumusak_cik((t - t1) / 0.45)
    for s in s1:
        if a1 > 0:
            x = (W - yazi_g(s, f, 2)) / 2
            yy = y + u(10) * (1 - a1)
            yaz(d, (x + u(2), yy + u(2)), s, f, (0, 0, 0, int(150 * a1)), 2)
            yaz(d, (x, yy), s, f, (242, 236, 224, int(255 * a1)), 2)
        y += ad
    if t2 is not None and t >= t2:
        for j, s in enumerate(s2):                        # vurgu kutusu soldan sağa açılır, satır satır
            p = yumusak_cik((t - t2 - 0.12 * j) / 0.35)
            if p <= 0:
                continue
            tw = yazi_g(s, f, 2); bw, bh = tw + u(28), ad - u(6)
            kutu = Image.new("RGBA", (int(bw), int(bh)), (*KIRMIZI, 245))
            yaz(ImageDraw.Draw(kutu), (u(14), _orta(f, s, int(bh))), s, f, (*VURGU_YAZI, 255), 2)
            kutu = kutu.crop((0, 0, max(1, int(bw * p)), int(bh)))
            tuval.alpha_composite(kutu, (int((W - bw) / 2), int(y + j * ad)))
    return sahne_itmesi(oge, tuval, t)


# --- zaman çizelgesi notları (2026-11-04, referans Qb3h9aacNC0: "1939 FIRST THE BASES → 1940 THE OCCUPATION → …"):
# koyu zeminde iple bağlı kâğıt notlar, daktilo yazı; her not kendi kelimesinde düşer. Notlar ekrana sığmıyorsa kamera
# en yeni notu izler, son nottan sonra hepsini gösterecek kadar geri çekilir.
NOT_W, NOT_H, NOT_ARA = 440, 250, 90                     # tasarım birimi
CIZELGE_SABIT_OLCEK = 0.75                               # şerit bu ölçekte sığıyorsa kamera sabit (kaydırma yok)
DAKTILO = "CourierPrimeBold.ttf"


def cizelge_zamanlari(oge):
    notlar = oge["sahne"]["notlar"]
    out = []
    for i, n in enumerate(notlar):
        yedek = 0.5 + i * max(1.2, (oge["sure"] - 1.5) / len(notlar))
        tt = ipucu_zamani(oge, n["ipucu"], yedek) - 0.15 if n.get("ipucu") else soylenme(oge, n["metin"], yedek)[0] - 0.15
        out.append(max(0.3 if i == 0 else out[-1] + 0.6, tt))
    return out


@lru_cache(32)
def _not_sprite(ust, metin, aci, tohum):
    w, h, pay = ui(NOT_W), ui(NOT_H), ui(24)
    n = gurultu(w, h, tohum, ((6, 4, 1.0), (40, 22, .4), (160, 90, .2)))
    b = 226 + 20 * (n - 0.5)
    kag = Image.fromarray(np.clip(np.stack([b, b * 0.972, b * 0.9], -1), 0, 255).astype(np.uint8)).convert("RGBA")
    d = Cizim(kag)
    d.rectangle((0, 0, w - 1, h - 1), outline=(150, 140, 120, 120), width=ui(1))
    fy, fm = font(DAKTILO, 46), font(DAKTILO, 30)
    satirlar = _satir_bol(buyuk(metin), fm, w - u(40))[:3]
    yuk = (u(60) if ust else 0) + len(satirlar) * u(40)
    y = (h - yuk) / 2
    if ust:
        yaz(d, ((w - yazi_g(ust, fy, 1)) / 2, y), ust, fy, (*KOYU_VURGU, 255), 1); y += u(64)
    for s in satirlar:
        yaz(d, ((w - yazi_g(s, fm, 1)) / 2, y), s, fm, (32, 28, 24, 255), 1); y += u(40)
    tuval = Image.new("RGBA", (w + 2 * pay, h + 2 * pay), (0, 0, 0, 0))
    golge = Image.new("RGBA", tuval.size, (0, 0, 0, 0))
    ImageDraw.Draw(golge).rectangle((pay + u(6), pay + u(9), pay + w + u(6), pay + h + u(9)), fill=(0, 0, 0, 150))
    tuval.alpha_composite(golge.filter(ImageFilter.GaussianBlur(u(9))))
    tuval.alpha_composite(kag, (pay, pay))
    return tuval.rotate(aci, Image.BICUBIC, expand=True)


def _cizelge_iki_sira(n):
    """4+ not iki sıraya dizilir (2026-11-11): tek sırada kamera geri çekilince kartlar %46'ya küçülüyordu."""
    return n >= 4


def _cizelge_yerleri(n):
    """Notların sanal şeritteki merkezleri (tasarım birimi; şeridin solu 0) ve şeridin toplam genişliği. İki sıralı
    düzende (4+ not) üst sıra bir fazla not alır; ölçek sabittir (kamera kaymaz)."""
    if _cizelge_iki_sira(n):
        r1 = (n + 1) // 2
        gen = r1 * NOT_W + (r1 - 1) * NOT_ARA
        s = min(1.0, 1180 / gen)
        xs = [NOT_W / 2 + (i if i < r1 else i - r1) * (NOT_W + NOT_ARA) for i in range(n)]
        ys = [360 + ((250 if i < r1 else 512) - 360 + (10 if i % 2 else -8)) / s for i in range(n)]
        return xs, ys, gen
    xs = [NOT_W / 2 + i * (NOT_W + NOT_ARA) for i in range(n)]
    ys = [360 + (26 if i % 2 else -18) for i in range(n)]
    return xs, ys, n * NOT_W + (n - 1) * NOT_ARA


def cizelge_kamera(oge, t):
    """(şerit üzerindeki bakış merkezi x, ölçek). Sığıyorsa sabit; sığmıyorsa en yeni not ortada (referans), son
    nottan sonra hepsini gösterecek kadar geri çekilir."""
    notlar, zt = oge["sahne"]["notlar"], cizelge_zamanlari(oge)
    xs, _, toplam = _cizelge_yerleri(len(notlar))
    if _cizelge_iki_sira(len(notlar)):
        return toplam / 2, min(1.0, 1180 / toplam)
    if toplam <= 1180:
        return toplam / 2, 1.0
    if 1180 / toplam >= CIZELGE_SABIT_OLCEK:              # 3 not %79'da sığıyor: kaydırma yok (2026-11-18, kauçuk
        return toplam / 2, 1180 / toplam                  # pilotu s43: kamera kayınca ilk not sol kenardan taşıyordu)
    cx = xs[0]
    for i in range(1, len(notlar)):                           # not düşmeden 0,25 sn önce kamera kaymaya başlar
        cx += (xs[i] - xs[i - 1]) * yumusak((t - zt[i] + 0.25) / 0.8)
    # son nottan sonra hepsi görünsün — sahne bitmeden. Son not cümlenin son kelimesindeyse (V9 s119, V10 s112) geri
    # çekilmeye yer kalmıyor, sahne yarım şeritle bitiyordu: geri çekilme son not düşerken başlar ve sahne bitmeden
    # 0,4 sn önce tamamlanır (2026-11-11)
    bitis = oge["sure"] - 0.4
    gb = max(zt[-1] - 0.1, min(zt[-1] + 0.8, bitis - 1.4))
    geri = yumusak((t - gb) / max(0.6, min(1.4, bitis - gb)))
    s1 = 1180 / toplam
    return cx + (toplam / 2 - cx) * geri, 1.0 + (s1 - 1.0) * geri


def cizelge(oge, t):
    sh = oge["sahne"]
    notlar, zt = sh["notlar"], cizelge_zamanlari(oge)
    xs, ys, _ = _cizelge_yerleri(len(notlar))
    cx, s = cizelge_kamera(oge, t)
    ekran = lambda x, y: (u(640 + (x - cx) * s), u(360 + (y - 360) * s))
    tuval = zemin(zemin_turu(oge)).convert("RGBA")
    ip = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ip)
    rng = random.Random(sh["id"])
    acilar = [rng.uniform(-2.2, 2.2) for _ in notlar]
    pin = lambda i: (xs[i] - NOT_W / 2 + 38, ys[i] - NOT_H / 2 + 34)
    for i in range(1, len(notlar)):                           # ip önceki notun iğnesinden yenisine uzanır
        p = yumusak((t - zt[i] + 0.1) / 0.45)
        if p <= 0 or abs(ys[i] - ys[i - 1]) > 120:            # sıra değişiminde ip çizilmez (kartların üstünden geçiyordu)
            continue
        (x0, y0), (x1, y1) = pin(i - 1), pin(i)
        pts = []
        for k in range(25):
            r = k / 24 * p
            pts.append(ekran(x0 + (x1 - x0) * r, y0 + (y1 - y0) * r + 34 * math.sin(math.pi * r) * (1 if p >= 1 else r / p)))
        d.line(pts, fill=(*ACIK_VURGU, 235), width=max(1, ui(3 * s)))
    # ip kartların ALTINDA (2026-11-18, kauçuk pilotu s43): üstte çizilince önceki kartın tarih satırının içinden
    # geçiyordu; şimdi yalnız kartlar arasındaki boşlukta görünür, iğneler yine üstte
    tuval.alpha_composite(ip)
    for i, n in enumerate(notlar):
        p = yumusak_cik((t - zt[i]) / 0.35)
        if p <= 0:
            continue
        spr = _not_sprite(n.get("ust", ""), n["metin"], round(acilar[i], 2), zlib.crc32(f"{sh['id']}{i}".encode()))
        if abs(s - 1) > 1e-3:
            spr = spr.resize((max(1, int(spr.width * s)), max(1, int(spr.height * s))), Image.BILINEAR)
        x, y = ekran(xs[i], ys[i] - 26 * (1 - p))
        yerlestir(tuval, spr, x, y, 1.0 + 0.04 * (1 - p), p)
    for i in range(len(notlar)):                              # iğneler ipin üstünde
        if t >= zt[i]:
            x, y = ekran(*pin(i)); r = u(9 * s)
            ImageDraw.Draw(tuval).ellipse((x - r, y - r, x + r, y + r), fill=(*KIRMIZI, 255), outline=(20, 16, 12, 255),
                                          width=max(1, ui(2 * s)))
    if sh.get("etiket"):                                      # sol üst bölüm etiketi ("THE TEMPLATE")
        a = k01((t - 0.2) / 0.4)
        f = font(SERIF, 18, KALIN); e = buyuk(sh["etiket"]); bw = yazi_g(e, f, 2) + u(24)
        kutu = Image.new("RGBA", (int(bw), ui(34)), (*KIRMIZI, int(240 * a)))
        yaz(ImageDraw.Draw(kutu), (u(12), _orta(f, e, ui(34))), e, f, (*VURGU_YAZI, int(255 * a)), 2)
        tuval.alpha_composite(kutu, (ui(58), ui(44)))
    return tuval


# --- alıntı kartı (2026-11-11): bir kişinin sözü. Koyu zeminde büyük tırnak, italik serif söz (söylendikçe kelime
# kelime gelir), altında kim + kaynak. İsteğe bağlı portre solda kart olarak. `soz` anlatımdan birebir olmalı.
def alinti_zamanlari(oge):
    """(söz başı, söz sonu) sahne içi sn: sözün anlatımda söylendiği aralık; söylenmiyorsa okuma hızıyla."""
    sh = oge["sahne"]
    z = metin_zamani(oge, sh["soz"], None, pencere=max(3.0, oge["sure"]))
    bas = max(0.25, z[0] - 0.15) if z else 0.5
    bit = z[1] if z else min(oge["sure"] - 1.0, bas + len(sh["soz"]) / 14)
    return bas, max(bas + 0.8, bit)


@lru_cache(64)
def _alinti_satirlari(soz, gen):
    """Söz en çok 5 satıra sığana kadar küçülür: (font, satırlar, boy)."""
    for boy in (46, 42, 38, 34, 30, 27):
        f = font(ITALIK, boy, 500)
        kel, satir, out = soz.split(), "", []
        for w in kel:
            if satir and yazi_g(f"{satir} {w}", f) > u(gen):
                out.append(satir); satir = w
            else:
                satir = f"{satir} {w}".strip()
        out.append(satir)
        if len(out) <= (3 if boy >= 42 else 4 if boy >= 34 else 5):
            break
    return f, out, boy


def alinti(oge, t):
    sh = oge["sahne"]
    tuval = zemin(zemin_turu(oge)).convert("RGBA")
    fotolu = bool(sh.get("medya")) and f"{sh['id']}.0" in CTX.get("cozum", {})
    x0 = 500 if fotolu else 200
    gen = 1280 - x0 - 130
    if fotolu:
        kart_dusur(tuval, medya(oge, 0)["yol"], 340, 450, -2.5, 255, 350, t - 0.2)
    d = Cizim(tuval)
    bas, bit = alinti_zamanlari(oge)
    f, satirlar, boy = _alinti_satirlari("“" + sh["soz"].strip("“”\"") + "”", gen)
    ad = boy * 1.42
    yuk = len(satirlar) * ad
    y0 = 350 - yuk / 2 - 14
    a0 = k01((t - bas + 0.25) / 0.35)
    # sol kenarda vurgu çizgisi (söz ilerledikçe aşağı uzar)
    ilerle = k01((t - bas) / max(0.5, bit - bas))
    if a0 > 0:
        d.rectangle((u(x0 - 30), u(y0 + 6), u(x0 - 25), u(y0 + 6 + (yuk - 8) * yumusak_cik(max(ilerle, a0 * 0.15)))),
                    fill=(*ACIK_VURGU, int(255 * a0)))
    toplam_kel = sum(len(s.split()) for s in satirlar)
    gorunen = int(ilerle * toplam_kel + 0.999) if t >= bas else 0
    sayac = 0
    for i, s in enumerate(satirlar):
        kel = s.split()
        n = max(0, min(len(kel), gorunen - sayac)); sayac += len(kel)
        if n:
            yaz(d, (u(x0) + u(2), u(y0 + i * ad) + u(2)), " ".join(kel[:n]), f, (0, 0, 0, 140))
            yaz(d, (u(x0), u(y0 + i * ad)), " ".join(kel[:n]), f, (243, 238, 226, 255))
    ak = k01((t - bit - 0.15) / 0.4)
    if ak > 0 and sh.get("kim"):
        kf, sf = font(SANS_KALIN, 24), font(ITALIK, 19, 400)
        yk = y0 + yuk + 22
        yaz(d, (u(x0), u(yk)), "— " + buyuk(sh["kim"]), kf, (*ACIK_VURGU, int(255 * ak)), 3)
        if sh.get("kaynak"):
            yaz(d, (u(x0 + 26), u(yk + 34)), sh["kaynak"], sf, (198, 191, 180, int(255 * ak)))
    return sahne_itmesi(oge, tuval, t)


# --- belge sahnesi (2026-11-11; referanslarda planların %3–10'u belge yakın planı): koyu zeminde hafif eğik kâğıt,
# daktilo yazı; satırlar anlatımda söylendiği anda yazılır, `"vurgu": true` satırın altı çizilir. Bu bir TIPKIBASIM
# DEĞİL, belgenin özetidir: `dipnot` bunu söyler ("Summary of the note's five points"); gerçek belge görüntüsü arşiv
# fotoğrafı olarak kullanılır.
BELGE_W, BELGE_H = 800, 590                              # tasarım birimi (H: en fazla; kâğıt içeriğe göre kısalır)
BELGE_MIN_H = 330


@lru_cache(8)
def _belge_kagit(tohum):
    w, h = ui(BELGE_W), ui(BELGE_H)
    n = gurultu(w, h, tohum, ((6, 4, 1.0), (40, 22, .4), (160, 90, .2)))
    b = 228 + 18 * (n - 0.5)
    return Image.fromarray(np.clip(np.stack([b, b * 0.972, b * 0.9], -1), 0, 255).astype(np.uint8)).convert("RGBA")


def _belge_satirlari(sh):
    return [s if isinstance(s, dict) else {"metin": s} for s in sh.get("satirlar", [])]


def belge_zamanlari(oge):
    """Her satırın yazılmaya başladığı an (sahne içi sn): ipucu, yoksa satırın söylendiği an, yoksa sıralı."""
    out = []
    satirlar = _belge_satirlari(oge["sahne"])
    ham = []                                             # bilinen an ya da None
    for s in satirlar:
        tt = ipucu_zamani(oge, s["ipucu"], None) if s.get("ipucu") else (metin_zamani(oge, s["metin"]) or [None])[0]
        ham.append(None if tt is None else tt - 0.15)
    for i, s in enumerate(satirlar):                     # ipucusuz satırın eşleşmesi sonraki ipuculu satırla çelişiyorsa
        if ham[i] is not None and not s.get("ipucu"):    # (ortak kelime: "Black Sea powers") bilinmeyen sayılır
            sonra = [ham[j] for j in range(i + 1, len(ham)) if ham[j] is not None and satirlar[j].get("ipucu")]
            once = [ham[j] for j in range(i) if ham[j] is not None]
            if (sonra and ham[i] >= min(sonra) - 0.3) or (once and ham[i] <= max(once)):
                ham[i] = None
    for i, tt in enumerate(ham):                         # bilinmeyenler: önceki ve sonraki bilinen an arasına eşit
        if tt is None:
            j0 = max((j for j in range(i) if ham[j] is not None), default=None)
            j1 = min((j for j in range(i + 1, len(ham)) if ham[j] is not None), default=None)
            a = ham[j0] if j0 is not None else 0.5
            b = ham[j1] if j1 is not None else max(a + 1.0, oge["sure"] - 1.5)
            n0, n1 = (j0 if j0 is not None else -1), (j1 if j1 is not None else len(ham))
            tt = a + (b - a) * (i - n0) / (n1 - n0)
        out.append(max(0.5 if i == 0 else out[-1] + 0.4, tt))
    return out


def belge(oge, t):
    sh = oge["sahne"]
    tuval = zemin(zemin_turu(oge)).convert("RGBA")
    w, h = ui(BELGE_W), ui(BELGE_H)
    sol, sag = u(54), w - u(54)
    y = u(40) + (u(30) if sh.get("ust") else 0) + (u(46) if sh.get("baslik") else 0) + u(24)   # başlık bloğunun altı
    satirlar, zt = _belge_satirlari(sh), belge_zamanlari(oge)
    alt_pay = u(64 if sh.get("dipnot") else 40)
    for boy in (34, 30, 27, 24, 22, 20, 18, 16):          # kâğıda sığan en büyük boy (kısa belgede iri yazı)
        f = font(DAKTILO, boy)
        sarili = [_satir_sar(s["metin"], f, sag - sol - u(8)) for s in satirlar]
        ad, ara = u(boy * 1.38), u(boy * 0.62)
        if y + sum(len(x) * ad + ara for x in sarili) <= h - alt_pay:
            break
    # kâğıt içeriğe göre kısalır (2026-11-18, kauçuk pilotu s01: iki satırlık belgede 590 birimlik kâğıdın yarısı boş
    # kalıyordu; kullanıcı "fiş boş kalıyor" dedi). Alt sınır: kısa belge de belge gibi dursun.
    h = int(min(h, max(ui(BELGE_MIN_H), y + sum(len(x) * ad + ara for x in sarili) + alt_pay + u(18))))
    kag = _belge_kagit(zlib.crc32(sh["id"].encode()) & 0xFFFF).crop((0, 0, w, h))
    d = Cizim(kag)
    d.rectangle((0, 0, w - 1, h - 1), outline=(150, 140, 120, 130), width=ui(1))
    y = u(40)
    murekkep = (34, 30, 26, 255)
    if sh.get("ust"):
        yaz(d, (sol, y), buyuk(sh["ust"]), font(SANS, 17), (*KOYU_VURGU, 255), 3); y += u(30)
    if sh.get("baslik"):
        bf = _sigdir_font(DAKTILO, 30, None, [buyuk(sh["baslik"])], sag - sol, 1)
        yaz(d, (sol, y), buyuk(sh["baslik"]), bf, murekkep, 1); y += u(46)
    d.line([(sol, y), (sag, y)], fill=(60, 52, 44, 200), width=ui(2)); y += u(24)
    for si, (s, parcalar, t0) in enumerate(zip(satirlar, sarili, zt)):
        gecen = t - t0
        toplam_kr = sum(len(x) for x in parcalar)
        yazim = max(0.5, min(1.6, toplam_kr / 34))
        if si + 1 < len(zt):                             # satır, sonraki başlamadan bitsin (üç satır aynı anda yarım
            yazim = max(0.3, min(yazim, zt[si + 1] - t0 - 0.08))     # yazılıyordu: V10 s070, 2026-11-11)
        yazilan = int(k01(gecen / yazim) * toplam_kr + 0.999) if gecen >= 0 else 0
        for parca in parcalar:
            n = max(0, min(len(parca), yazilan)); yazilan -= len(parca)
            if n:
                yaz(d, (sol, y), parca[:n], f, murekkep, 1)
                if s.get("vurgu"):                        # altı çizili: yazıldıkça uzar
                    d.line([(sol, y + ad - u(5)), (sol + yazi_g(parca[:n], f, 1), y + ad - u(5))], fill=(*PARSOMEN_ROTA, 235),
                           width=ui(3))
            y += ad
        y += ara
    if sh.get("dipnot"):
        yaz(d, (sol, h - u(44)), sh["dipnot"], font(ITALIK, 16, 400), (96, 88, 78, 255))
    pay = ui(30)
    spr = Image.new("RGBA", (w + 2 * pay, h + 2 * pay), (0, 0, 0, 0))
    golge = Image.new("RGBA", spr.size, (0, 0, 0, 0))
    ImageDraw.Draw(golge).rectangle((pay + u(8), pay + u(12), pay + w + u(8), pay + h + u(12)), fill=(0, 0, 0, 160))
    spr.alpha_composite(golge.filter(ImageFilter.GaussianBlur(u(11))))
    spr.alpha_composite(kag, (pay, pay))
    aci = -1.6 + 3.2 * ((zlib.crc32(sh["id"].encode()) >> 4) % 100) / 100       # −1,6°…+1,6°, sahneye göre sabit
    p = yumusak_cik((t - 0.15) / 0.45)
    yerlestir(tuval, spr.rotate(aci, Image.BICUBIC, expand=True), u(640), u(366 - 16 * (1 - p)), 1.0, k01((t - 0.15) / 0.2))
    return sahne_itmesi(oge, tuval, t)


def _satir_sar(metin, f, genislik):
    """Kelime sınırından satır sarma (daktilo metni; _satir_bol eşit parçalara böler, bu soldan doldurur)."""
    out, satir = [], ""
    for w in metin.split():
        if satir and yazi_g(f"{satir} {w}", f, 1) > genislik:
            out.append(satir); satir = w
        else:
            satir = f"{satir} {w}".strip()
    return out + [satir]


# --- çizgi grafik (2026-11-11): zaman içinde değişen tek seri. grafik sahnesinde `"tur": "cizgi"`,
# `"noktalar": [["1940", 95.5], ["1945", 47.3], ["1946", 39.6]]`; çizgi her noktaya o değer/etiket söylendiği anda varır.
def cizgi_zamanlari(oge):
    sh = oge["sahne"]
    nk = sh["noktalar"]
    soz = [(metin_zamani(oge, sayi_bicim(v, sh.get("ondalik", 1))) or metin_zamani(oge, str(e)) or (None,))[0]
           for e, v, *_ in nk]
    bilinen = [(i, s) for i, s in enumerate(soz) if s is not None]
    out = []
    for i in range(len(nk)):                              # söylenmeyen ara nokta komşularının arasına düşer
        if soz[i] is not None:
            tt = soz[i]
        else:
            once = max((b for b in bilinen if b[0] < i), default=None)
            sonra = min((b for b in bilinen if b[0] > i), default=None)
            if once and sonra:
                tt = once[1] + (sonra[1] - once[1]) * (i - once[0]) / (sonra[0] - once[0])
            elif once:
                tt = once[1] + 0.9 * (i - once[0])
            elif sonra:
                tt = max(0.6, sonra[1] - 0.9 * (sonra[0] - i))
            else:
                tt = 0.9 + i * max(0.8, (oge["sure"] - 2.2) / max(1, len(nk)))
        out.append(max(0.6 if i == 0 else out[-1] + 0.35, tt))
    return out


def _cizgi_grafik(oge, t):
    sh = oge["sahne"]
    tuval = _grafik_zemin().copy(); d = Cizim(tuval)
    a = k01(t / 0.5)
    yaz(d, (u(70), u(62)), buyuk(sh.get("ust", "")), font(SANS, 18), (*ACIK_VURGU, int(255 * a)), 3)
    yaz(d, (u(70), u(82)), sh["baslik"], font(SERIF, 38, KALIN), (240, 238, 232, int(255 * a)))
    nk, zt = sh["noktalar"], cizgi_zamanlari(oge)
    vs = [float(n[1]) for n in nk]
    vmin, vmax = min(0.0, min(vs)) if sh.get("sifirdan", True) else min(vs), max(vs)
    x0, x1, yt, yb = 170, 1110, 235, 575                  # çizim alanı (tasarım birimi)
    px = lambda i: x0 + (x1 - x0) * (i / max(1, len(nk) - 1))
    py = lambda v: yb - (yb - yt) * ((v - vmin) / ((vmax - vmin) or 1))
    d.line([(u(x0 - 30), u(yb)), (u(x1 + 30), u(yb))], fill=(235, 232, 226, int(120 * a)), width=ui(2))
    lf, vf = font(SANS, 22), font(SANS_KALIN, 32)
    birim = sh.get("birim") or ""
    pts = [(u(px(i)), u(py(v))) for i, v in enumerate(vs)]
    cizili = []
    for i, p in enumerate(pts):
        if t >= zt[i]:
            cizili.append(p)
        elif i > 0 and t > zt[i - 1]:                     # iki nokta arasında: çizgi söylenme anına doğru uzar
            r = yumusak((t - zt[i - 1]) / max(0.3, zt[i] - zt[i - 1]))
            q = pts[i - 1]; cizili.append((q[0] + (p[0] - q[0]) * r, q[1] + (p[1] - q[1]) * r)); break
        else:
            break
    if len(cizili) > 1:
        alan = Image.new("RGBA", tuval.size, (0, 0, 0, 0))
        ImageDraw.Draw(alan).polygon(cizili + [(cizili[-1][0], u(yb)), (cizili[0][0], u(yb))], fill=(*ACIK_VURGU, 34))
        tuval.alpha_composite(alan); d = Cizim(tuval)
        d.line(cizili, fill=(*ACIK_VURGU, 255), width=ui(5), joint="curve")
    for i, ((etiket, v, *_), p) in enumerate(zip(nk, pts)):
        al = int(255 * k01((t - zt[i] + 0.1) / 0.3))
        if al <= 0:
            continue
        d.ellipse((p[0] - u(8), p[1] - u(8), p[0] + u(8), p[1] + u(8)), fill=(*ACIK_VURGU, al), outline=(20, 16, 12, al),
                  width=ui(2))
        s = sayi_bicim(v, sh.get("ondalik", 1)) + (birim if birim.startswith("%") and _ingilizce_sayi() else f" {birim}" if birim else "")
        tw = yazi_g(s, vf)
        tx = min(max(p[0] - tw / 2, u(60)), W - u(60) - tw)
        yaz(d, (tx, p[1] - u(52)), s, vf, (*ACIK_VURGU, al))
        e = buyuk(str(etiket)); ew = yazi_g(e, lf, 2)
        yaz(d, (min(max(p[0] - ew / 2, u(60)), W - u(60) - ew), u(yb + 16)), e, lf, (235, 232, 226, al), 2)
    return sahne_itmesi(oge, tuval, t)


def son(oge, t):
    tuval = zemin(zemin_turu(oge), oge["bas"] + t).convert("RGBA")
    d = Cizim(tuval)
    a = int(255 * k01(t / 0.8))
    dil = CTX.get("dil", "tr")
    # bitiş ekranı düzeni (2026-11-11): kart 8 sn sürüyor ve YouTube bitiş ekranı öğeleri bunun üstüne konuyor; yazılar
    # sol üst köşede küçük duruyordu. Üstte "sonraki video" çerçevesi (16:9) + abone dairesi, altta kaynaklar.
    et = SON_KART_ETIKET.get(dil, SON_KART_ETIKET["en"])
    ef = font(SANS, 18)
    cer = (u(150), u(96), u(710), u(411))                  # 560×315 birim: YouTube video öğesi buraya oturur
    d.rectangle(cer, outline=(*ACIK_VURGU, int(a * 0.75)), width=ui(2))
    yaz(d, (cer[0], cer[1] - u(30)), et[0], ef, (*ACIK_VURGU, a), 4)
    mx, my, mr = u(930), u(253), u(86)                     # abone öğesi (daire)
    d.ellipse((mx - mr, my - mr, mx + mr, my + mr), outline=(*ACIK_VURGU, int(a * 0.75)), width=ui(2))
    yaz(d, (mx - yazi_g(et[1], ef, 4) / 2, my + mr + u(16)), et[1], ef, (*ACIK_VURGU, a), 4)
    yaz(d, (u(150), u(468)), SON_KART_BASLIK.get(dil, SON_KART_BASLIK["tr"]), ef, (*ACIK_VURGU, a), 4)
    kunye = CTX.get("kunye", [])
    kf = _sigdir_font(SERIF, 21, INCE, kunye, W - u(150) - u(110)) if kunye else font(SERIF, 21, INCE)
    for i, s in enumerate(kunye):
        yaz(d, (u(150), u(502 + i * 32)), s, kf, (228, 225, 218, a))
    return tuval


SON_KART_ETIKET = {"en": ("WATCH NEXT", "SUBSCRIBE"), "de": ("ALS NÄCHSTES", "ABONNIEREN"), "tr": ("SIRADAKİ VİDEO", "ABONE OL")}


SAHNELER = dict(arsiv=arsiv, kartlar=kartlar, harita=harita, grafik=grafik, rakam=rakam, kisi=kisi, alinti=alinti, belge=belge,
                baslik=baslik, tez=tez, cizelge=cizelge, son=son, dosya=dosya, muhur=muhur, secim=secim)
