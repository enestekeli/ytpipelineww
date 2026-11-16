# Yerel yüz tespiti (OpenCV YuNet, çevrimdışı) ve yüze göre kırpma kuralları.
#  - Yüz varsa: kırpma yüzü üst üçte birlik çizgiye koyar; zoom yüze doğru gider (her zoom adımında aynı kural).
#  - Yüz yoksa ve fotoğraf dikeyse: kırpma üstten yapılır (kafalar genelde üsttedir).
#  - Beyaz çerçeveli kartlar bu modülü kullanmaz: kartta fotoğraf hiç kırpılmaz.
import json, threading
from pathlib import Path

import numpy as np
from PIL import Image

import ayarlar as A

MODEL = A.HAT / "varliklar" / "face_detection_yunet_2023mar.onnx"
ONBELLEK = A.HAT.parent / "kutuphane" / "yuz_onbellek.json"
ESIK = 0.7               # YuNet güven eşiği
EN_KUCUK = 0.025         # görüntü genişliğinin bu oranından küçük yüzler (kalabalık/gürültü) yok sayılır
ANA_ORAN = 0.25          # en büyük yüzün alanının en az bu kadarı olan yüzler "ana yüz" sayılır
_kilit = threading.Lock()
_dedektor = None
_bellek = None


def _model():
    global _dedektor
    import cv2                       # render işçileri cv2 yüklemesin: yalnızca tespit yapan ana süreçte
    if _dedektor is None:
        # OpenCV Windows'ta Türkçe karakterli yolları açamıyor; modeli bellekten yükle (her konumda çalışır)
        tampon = np.frombuffer(MODEL.read_bytes(), np.uint8)
        _dedektor = cv2.FaceDetectorYN.create("onnx", tampon, np.empty(0, np.uint8), (320, 320), ESIK, 0.3, 50)
    return _dedektor


def tespit(im):
    """PIL görüntüsündeki ana yüzler: [(x, y, w, h)] — 0..1 aralığında, görüntüye oranla."""
    rgb = im.convert("RGB")
    s = min(1.0, 960 / max(rgb.size))
    kucuk = rgb.resize((max(1, round(rgb.width * s)), max(1, round(rgb.height * s))))
    bgr = np.ascontiguousarray(np.asarray(kucuk)[:, :, ::-1])
    with _kilit:
        d = _model()
        d.setInputSize(kucuk.size)
        _, yuzler = d.detect(bgr)
    if yuzler is None:
        return []
    w, h = kucuk.size
    kutular = [(float(f[0]) / w, float(f[1]) / h, float(f[2]) / w, float(f[3]) / h) for f in yuzler]
    kutular = [k for k in kutular if k[2] >= EN_KUCUK]
    if not kutular:
        return []
    en_buyuk = max(k[2] * k[3] for k in kutular)
    return [tuple(round(v, 4) for v in k) for k in kutular if k[2] * k[3] >= ANA_ORAN * en_buyuk]


def dosyadaki_yuzler(yol):
    """Önbellekli: aynı dosya (yol + boyut + değiştirilme zamanı) bir kez taranır."""
    global _bellek
    yol = Path(yol)
    anahtar = f"{yol.name}|{yol.stat().st_size}|{int(yol.stat().st_mtime)}"
    with _kilit:
        if _bellek is None:
            _bellek = json.loads(ONBELLEK.read_text("utf-8")) if ONBELLEK.exists() else {}
        if anahtar in _bellek:
            return [tuple(k) for k in _bellek[anahtar]]
    kutular = tespit(Image.open(yol))
    with _kilit:
        _bellek[anahtar] = kutular
        ONBELLEK.write_text(json.dumps(_bellek), "utf-8")
    return kutular


def piksele(kutular, gw, gh):
    return [(x * gw, y * gh, w * gw, h * gh) for x, y, w, h in kutular]


def birlesim(kutular_px):
    return (min(k[0] for k in kutular_px), min(k[1] for k in kutular_px),
            max(k[0] + k[2] for k in kutular_px), max(k[1] + k[3] for k in kutular_px))


def kirp_kutusu(gw, gh, oran, z=1.0, kutular_px=(), yon=0):
    """gw x gh görüntüden en/boy oranı `oran` olan, z kat yakınlaştırılmış kırpma kutusu (x0, y0, x1, y1)."""
    bw, bh = (gh * oran, gh) if gw / gh > oran else (gw, gw / oran)
    cw, ch = bw / z, bh / z
    if kutular_px:
        ux0, uy0, ux1, uy1 = birlesim(kutular_px)
        uw, uh = ux1 - ux0, uy1 - uy0
        # Yüzler (pay ile) sığmıyorsa yakınlaştırma sınırlanır; pay da sığmıyorsa önce tam kadraja inilir, yüzler tam
        # kadraja bile sığmıyorsa kutu görüntüden taşar (sığdırma: fotoğraf küçülür, kenar koyu kâğıt). Yüz asla kesilmez.
        gerek_h = max(uh * 1.45, uw * 1.25 / oran)
        if ch < gerek_h:
            ch, cw = gerek_h, gerek_h * oran
            # pay görüntüye sığmıyor ama yüzlerin kendisi tam kadraja (bw×bh) sığıyorsa payı kısıp tam kadraj kullan:
            # taşan kutu fotoğrafı küçültüp tek yanında koyu bant bırakıyordu (V8 2. denetim: s069.2, s095.1, s078.1 …)
            if ch > bh and uh * 1.15 <= bh and uw <= bw:
                ch, cw = bh, bw
        x0 = (ux0 + ux1) / 2 - cw / 2
        y0 = min((uy0 + uy1) / 2 - ch / 3,            # yüz merkezi üst üçte birlik çizgide…
                 uy0 - uh * 0.15)                     # …ama yüzün üstünde her zaman pay kalır
        x0 = min(max(0.0, x0), gw - cw) if cw <= gw else (ux0 + ux1) / 2 - cw / 2
        y0 = min(max(0.0, y0), gh - ch) if ch <= gh else min(max(gh - ch, y0), 0.0)
        return (x0, y0, x0 + cw, y0 + ch)
    elif gh > gw:
        x0, y0 = (gw - cw) / 2, 0.0                   # yüzsüz dikey: üstten kırp
    else:
        x0 = gw / 2 + yon * (bw - cw) / 2 * 0.8 - cw / 2
        y0 = gh / 2 - (bh - ch) / 2 * 0.4 - ch / 2
    x0 = min(max(0.0, x0), gw - cw)
    y0 = min(max(0.0, y0), gh - ch)
    return (x0, y0, x0 + cw, y0 + ch)


def tasiyor_mu(kutu, gw, gh):
    """Kırpma kutusu görüntünün dışına taşıyor mu (sığdırma modu)?"""
    x0, y0, x1, y1 = kutu
    return x0 < -0.5 or y0 < -0.5 or x1 > gw + 0.5 or y1 > gh + 0.5


def icinde_mi(kutu, kutular_px):
    """Tüm yüz kutuları kırpma kutusunun tamamen içinde mi?"""
    x0, y0, x1, y1 = kutu
    return all(k[0] >= x0 and k[1] >= y0 and k[0] + k[2] <= x1 and k[1] + k[3] <= y1 for k in kutular_px)
