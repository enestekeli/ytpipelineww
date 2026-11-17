# Tema C + "Motion Stil Atlası": atlastan alınan altı stilin bizim sahnelere uyarlanmış örnek kareleri (konsept panosu).
# Kullanım: python kanal_kimligi/tema_atlas.py <arşiv-fotoğrafı.jpg> kanal_kimligi/tema_atlas_C.jpg
# Kareler taslaktır: içerik (tarih, yer, metin) örnektir, gerçek belge değildir.
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

KOK = Path(__file__).resolve().parent.parent
F = KOK / "hat" / "fontlar"
FOTO, CIKTI = Path(sys.argv[1]), Path(sys.argv[2])

# tema C paleti (hat/ayarlar.py → KIMLIKLER["C"])
VURGU, ACIK, KOYU, YAZI = (32, 104, 114), (71, 165, 178), (17, 57, 62), (240, 236, 226)
ARDUVAZ, KREM, KARA, KABARTMA = (46, 49, 54), (217, 217, 208), (228, 222, 204), (158, 152, 134)
DENIZ, KIYI, ROTA, MUREKKEP = (156, 178, 186), (58, 62, 66), (24, 64, 74), (22, 24, 27)
W, H = 960, 540


def font(ad, boy, agirlik=None):
    f = ImageFont.truetype(str(F / ad), boy)
    if agirlik:
        f.set_variation_by_axes([agirlik])
    return f


LORA = lambda b, w=700: font("Lora[wght].ttf", b, w)
LORA_I = lambda b, w=400: font("Lora-Italic[wght].ttf", b, w)
MONO = lambda b: font("CourierPrimeBold.ttf", b)
SANS = lambda b: font("BarlowCondensed-SemiBold.ttf", b)
SANS_K = lambda b: font("BarlowCondensed-Bold.ttf", b)
rng = random.Random(7)


def doku(renk, guc=10, tohum=1):
    r = np.random.default_rng(tohum)
    n = r.normal(0, 1, (H // 6 + 1, W // 6 + 1))
    n = np.asarray(Image.fromarray(((n - n.min()) / (np.ptp(n) or 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC),
                   np.float32) / 255 - 0.5
    a = np.clip(np.array(renk, np.float32)[None, None] + n[..., None] * guc * 2, 0, 255).astype(np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - 0.35 * (((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    return Image.fromarray(np.clip(a * v[..., None], 0, 255).astype(np.uint8))


# 1 — 06 Split-flap → açılış "dosya etiketi"
def kare_splitflap():
    im = doku(ARDUVAZ, 8, 2); d = ImageDraw.Draw(im)
    def satir(etiket, metin, x, y, hucre=46):
        d.text((x, y - 26), etiket, font=SANS(19), fill=ACIK)
        for i, ch in enumerate(metin):
            cx = x + i * (hucre + 5)
            d.rounded_rectangle((cx, y, cx + hucre, y + 64), 4, fill=(24, 28, 33))
            d.line((cx, y + 32, cx + hucre, y + 32), fill=(12, 14, 17), width=2)
            if ch.strip():
                f = MONO(44); tw = f.getlength(ch)
                d.text((cx + (hucre - tw) / 2, y + 7), ch, font=f, fill=YAZI)
    satir("DOSYA", "017", 70, 120)
    satir("TARİH", "22.06.1941", 300, 120)
    satir("YER", "BREST-LITOVSK", 70, 270)
    d.rectangle((70, 380, 74, 440), fill=ACIK)
    d.text((92, 382), "Operation Barbarossa begins at 03:15.", font=LORA(30, 400), fill=YAZI)
    d.text((92, 420), "her video bir dosya numarası ve tarih–yer satırıyla açılır", font=SANS(20), fill=(160, 168, 176))
    return im


# 2 — 03 İsviçre ızgarası → bölüm kartı
def kare_izgara():
    im = doku(KREM, 6, 3); d = ImageDraw.Draw(im)
    for k in range(1, 8):
        x = int(W * k / 8); d.line((x, 0, x, H), fill=(200, 200, 190), width=1)
    d.rectangle((0, 300, int(W * 2 / 8), 410), fill=VURGU)
    d.text((24, 302), "02", font=SANS_K(100), fill=YAZI)
    d.text((int(W * 2 / 8) + 20, 300), "the gold train", font=LORA(64, 700), fill=MUREKKEP)
    d.text((int(W * 2 / 8) + 22, 378), "Madrid to Cartagena, October 1936", font=LORA_I(28), fill=KOYU)
    d.text((int(W * 2 / 8) + 22, 470), "BÖLÜM 2 / 5", font=SANS(20), fill=(120, 120, 112))
    return im


# 3 — 08 Fotokopi zine → basın kesikleri (yalnız gazete manşeti anlatılırken)
def kare_zine():
    r = np.random.default_rng(4)
    taban = np.full((H, W), 232, np.float32) + r.normal(0, 9, (H, W))
    for _ in range(9):                                            # fotokopi kiri, tarama çizgisi
        y = r.integers(0, H); taban[y:y + r.integers(1, 3), :] -= r.uniform(20, 60)
    taban[(r.random((H, W)) > 0.996)] = 30
    im = Image.fromarray(np.clip(taban, 0, 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(im)
    fontlar = ["Playfair.ttf", "BarlowCondensed-Bold.ttf", "CourierPrimeBold.ttf", "Jost[wght].ttf", "LibreBaskerville[wght].ttf",
               "Outfit[wght].ttf"]
    x, y = 60, 120
    for i, kelime in enumerate("GOLD LEAVES MADRID BY NIGHT".split()):
        f = ImageFont.truetype(str(F / fontlar[i % len(fontlar)]), rng.choice([62, 70, 78]))
        tw = f.getlength(kelime); aci = rng.uniform(-4, 4)
        kart = Image.new("RGBA", (int(tw + 30), 100), (0, 0, 0, 0)); kd = ImageDraw.Draw(kart)
        vurgu = kelime == "GOLD"
        kd.rectangle((0, 0, tw + 30, 100), fill=(VURGU if vurgu else (250, 248, 240)) + (255,), outline=(20, 20, 20, 255), width=2)
        kd.text((15, 6), kelime, font=f, fill=(YAZI if vurgu else (16, 16, 16)) + (255,))
        kart = kart.rotate(aci, expand=True, resample=Image.BICUBIC)
        if x + kart.width > W - 40:
            x, y = 60, y + 130
        im.paste(kart, (x, y), kart); x += kart.width + 14
    d.rectangle((0, 0, W, 34), fill=(20, 20, 20))
    d.text((14, 4), "THE TIMES · 26 OCT 1936 · s. 13", font=MONO(22), fill=(235, 235, 230))
    d.text((60, 470), "tek renk + tek petrol vurgu; yalnız basın anlatılırken", font=SANS(22), fill=(70, 70, 70))
    return im


# 4 — 07 Termal fiş → bedel dökümü (rakam merdiveni)
def kare_fis():
    im = doku(ARDUVAZ, 8, 5); d = ImageDraw.Draw(im)
    x0, x1 = 300, 660
    d.rectangle((x0 - 20, 0, x1 + 20, 26), fill=(20, 22, 26))
    kag = Image.new("RGB", (x1 - x0, 470), (244, 242, 236)); kd = ImageDraw.Draw(kag)
    satirlar = [("BEDEL DÖKÜMÜ", None), ("SPAIN · GOLD RESERVE", None), ("-" * 26, None),
                ("Gold, tonnes", "510"), ("Share of reserve", "72%"), ("Crates", "7,800"), ("Ships", "4"),
                ("-" * 26, None), ("RETURNED", "0")]
    y = 18
    for sol, sag in satirlar:
        f = MONO(26)
        if sag is None:
            kd.text(((x1 - x0 - f.getlength(sol)) / 2, y), sol, font=f, fill=(30, 30, 30))
        else:
            renk = VURGU if sol == "RETURNED" else (30, 30, 30)
            kd.text((22, y), sol, font=f, fill=renk); kd.text((x1 - x0 - 22 - f.getlength(sag), y), sag, font=f, fill=renk)
        y += 42
    for xx in range(0, x1 - x0, 14):                                 # yırtma dişi
        kd.polygon([(xx, 470), (xx + 7, 458), (xx + 14, 470)], fill=ARDUVAZ)
    im.paste(kag, (x0, 26))
    d.text((40, 400), "satır satır basılır", font=SANS(22), fill=(160, 168, 176)); d.text((40, 430), "her rakam söylendiği an", font=SANS(22), fill=(160, 168, 176))
    return im


# 5 — 15 Topografya → harita dili
def kare_topo():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    h = np.zeros((H, W), np.float32)
    for cx, cy, s, a in [(620, 230, 150, 1.0), (380, 330, 120, 0.7), (760, 400, 90, 0.5), (200, 160, 110, 0.45)]:
        h += a * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * s ** 2))
    r = np.random.default_rng(6); n = r.normal(0, 1, (30, 54))
    n = np.asarray(Image.fromarray(((n - n.min()) / np.ptp(n) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    h += 0.12 * n
    sev = np.floor(h * 14)
    kenar = (sev != np.roll(sev, 1, 0)) | (sev != np.roll(sev, 1, 1))
    kalin = kenar & (sev % 4 == 0)
    a = np.empty((H, W, 3), np.float32); a[:] = KARA
    a[h < 0.18] = DENIZ
    a[kenar] = KABARTMA; a[kalin] = (110, 104, 88)
    im = Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.SMOOTH); d = ImageDraw.Draw(im)
    nokta = [(110, 420), (260, 380), (380, 330), (500, 280), (620, 230), (760, 160), (870, 120)]
    for (x0, y0), (x1, y1) in zip(nokta, nokta[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        for t in np.arange(0, L, 16):
            p = (x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L); q = (x0 + (x1 - x0) * min(L, t + 9) / L, y0 + (y1 - y0) * min(L, t + 9) / L)
            d.line((p, q), fill=ROTA, width=4)
    for x, y in (nokta[0], nokta[-1]):
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=VURGU, outline=YAZI, width=2)
    d.text((70, 432), "Madrid", font=LORA_I(30), fill=KIYI)
    d.text((800, 78), "Cartagena", font=LORA_I(30), fill=KIYI)
    d.text((560, 300), "Sierra de Alcaraz", font=LORA_I(22), fill=(110, 104, 88))
    d.text((16, 12), "38°00' N   1°00' W", font=MONO(18), fill=KIYI)
    d.rectangle((16, 470, 330, 520), fill=(30, 34, 38)); d.text((28, 476), "Oct 1936 · 450 km", font=LORA(28, 700), fill=YAZI)
    return im


# 6 — 05 Teknik çizim → belge işaretleme
def kare_teknik():
    im = doku(ARDUVAZ, 8, 7); d = ImageDraw.Draw(im)
    kag = (140, 50, 560, 500); d.rectangle(kag, fill=(236, 232, 220))
    satir = ["MINISTERIO DE HACIENDA", "", "REF. 7 / 1936", "", "[örnek belge metni]", "Transfer of reserves to", "a place of safety is", "authorised in full.", "", "                  (sgd.)"]
    y = 80
    for s in satir:
        d.text((170, y), s, font=MONO(24), fill=(40, 40, 40)); y += 36
    # ölçü ve işaret çizgileri (teknik çizim): yalnız çizgi, dolgu yok
    hedef_y = 80 + 7 * 36 + 18
    d.line((160, hedef_y + 14, 530, hedef_y + 14), fill=VURGU, width=3)
    for x in (160, 530):
        d.line((x, hedef_y + 4, x, hedef_y + 24), fill=VURGU, width=3)
    d.line((560, hedef_y + 14, 660, hedef_y + 14), fill=ACIK, width=2)
    d.line((660, hedef_y + 14, 690, hedef_y - 40), fill=ACIK, width=2)
    d.text((660, hedef_y - 90), "A — \"in full\"", font=MONO(24), fill=YAZI)
    d.text((660, hedef_y - 62), "the whole reserve", font=SANS(22), fill=(170, 178, 186))
    d.line((120, 50, 120, 500), fill=ACIK, width=2)
    for y0 in (50, 500):
        d.line((110, y0, 130, y0), fill=ACIK, width=2)
    d.text((40, 260), "1 p.", font=MONO(20), fill=ACIK)
    return im


# 7 — 09 Halftone → gazete arşivi fotoğrafı
def kare_halftone():
    im = Image.new("RGB", (W, H), (238, 234, 222)); d = ImageDraw.Draw(im)
    g = ImageOps.autocontrast(Image.open(FOTO).convert("L"), cutoff=1)
    g = g.resize((int(g.width * (H - 40) / g.height), H - 40))
    x0 = 60; ad = 9
    gn = np.asarray(g, np.float32) / 255
    for katman, renk, kay in ((0, VURGU, 3), (1, MUREKKEP, 0)):
        for y in range(0, g.height, ad):
            for x in range(0, g.width, ad):
                v = 1 - gn[min(g.height - 1, y + ad // 2), min(g.width - 1, x + ad // 2)]
                r = (ad / 2 + 0.6) * math.sqrt(v) * (0.8 if katman == 0 else 1.0)
                if r > 0.6:
                    cx, cy = x0 + x + kay, 20 + y + kay
                    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=renk)
    tx = x0 + g.width + 40
    d.text((tx, 140), "MIGRANT MOTHER", font=SANS_K(46), fill=MUREKKEP)
    d.text((tx, 196), "Nipomo, California, 1936", font=LORA_I(28), fill=KOYU)
    d.text((tx, 250), "Dorothea Lange", font=LORA(26, 400), fill=MUREKKEP)
    d.text((tx, 420), "iki katman, iki açı: mürekkep + petrol", font=SANS(22), fill=(100, 100, 92))
    return im


# 8 — Kapak taslağı (05 + 06 + tema C): belge yakın plan + tek işaret + 3 kelime
def kare_kapak():
    im = doku((30, 34, 40), 8, 9); d = ImageDraw.Draw(im)
    kag = Image.new("RGB", (560, 640), (236, 232, 220)); kd = ImageDraw.Draw(kag)
    for i, s in enumerate(["REF. 7 / 1936", "", "Transfer of reserves", "to a place of safety", "is authorised", "IN FULL.", "", "Madrid, 13 Sept."]):
        kd.text((40, 60 + i * 58), s, font=MONO(38), fill=(40, 40, 40))
    kag = kag.rotate(-4, expand=True, fillcolor=(30, 34, 40))
    im.paste(kag, (420, -40))
    d.line((470, 368, 830, 340), fill=ACIK, width=6)
    d.ellipse((800, 300, 880, 380), outline=ACIK, width=5)
    d.rectangle((40, 320, 430, 470), fill=VURGU)
    d.text((60, 322), "510 TONS.", font=LORA(66, 700), fill=YAZI)
    d.text((60, 396), "Where?", font=LORA(62, 700), fill=YAZI)
    for i, ch in enumerate("017"):
        d.rounded_rectangle((40 + i * 52, 40, 88 + i * 52, 100), 4, fill=(20, 24, 28))
        d.line((40 + i * 52, 70, 88 + i * 52, 70), fill=(8, 10, 12), width=2)
        d.text((52 + i * 52, 46), ch, font=MONO(42), fill=YAZI)
    return im


KARELER = [
    (kare_splitflap, "06 Split-flap  ·  Açılış dosya etiketi", "Harfler soldan sağa çevrilir, mekanik ritim; kanalın açılış ritüeli.", "Kayan yazı, renkli zemin"),
    (kare_izgara, "03 İsviçre ızgarası  ·  Bölüm kartı", "Yalnız yatay/dikey kayma, maskeden çıkan yazı, sert duruş.", "Dönme, ortalama, süs"),
    (kare_zine, "08 Fotokopi zine  ·  Basın kesikleri", "Kesikler 6 fps düşer; yalnız gazete/propaganda anlatılırken.", "Renk yığını, her sahnede kullanmak"),
    (kare_fis, "07 Termal fiş  ·  Bedel dökümü", "Kâğıt sabit hızla iner, satır söylendiği an basılır.", "İkon, büyük başlık"),
    (kare_topo, "15 Topografya  ·  Harita dili", "Eğriler yavaş nefes alır, rota kesik çizgiyle ilerler.", "Uydu görüntüsü, 3D arazi, ikon yağmuru"),
    (kare_teknik, "05 Teknik çizim  ·  Belge işaretleme", "Çizgi baştan sona çizilir, ölçü sonra gelir; dolgu yok.", "Fosforlu dolgu, renk çeşitliliği"),
    (kare_halftone, "09 Halftone  ·  Gazete arşivi fotoğrafı", "Noktalar büyüyüp küçülerek görüntüyü kurar.", "Düz dolgu, bulanıklık"),
    (kare_kapak, "Kapak taslağı  (05 + 06 + tema C)", "Gerçek belge yakın planı, tek işaret, 2–3 kelime, dosya no.", "Kırmızı ok/daire, yırtık kolaj, sert portre"),
]

if __name__ == "__main__":
    M, G = 50, 30
    pw = 2 * W + G + 2 * M
    ph = 230 + 4 * (H + 150)
    pano = Image.new("RGB", (pw, ph), (22, 24, 28)); d = ImageDraw.Draw(pano)
    d.text((M, 40), "TEMA C × MOTION STİL ATLASI", font=SANS(30), fill=ACIK)
    d.text((M, 80), "Atlastan ne alıyoruz: altı stil, bizim sahnelerimize uyarlanmış", font=LORA(50, 700), fill=YAZI)
    d.text((M, 150), "Ortak öğe (atlasın kuralı): petrol mavisi #206872 + Lora. Kareler taslaktır, içerik örnektir.  "
                     "Almadıklarımız: 01 Kâğıt kolaj (niş klişesi), 17 Tel kafes, 20 Neon, 16 Osiloskop (konuya yabancı).",
           font=SANS(24), fill=(170, 176, 184))
    for i, (fn, baslik, hareket, kacin) in enumerate(KARELER):
        x = M + (i % 2) * (W + G); y = 230 + (i // 2) * (H + 150)
        pano.paste(fn(), (x, y))
        d.rectangle((x, y + H, x + W, y + H + 4), fill=VURGU)
        d.text((x, y + H + 14), baslik, font=SANS_K(32), fill=YAZI)
        d.text((x, y + H + 56), "Hareket: " + hareket, font=SANS(24), fill=(200, 204, 210))
        d.text((x, y + H + 88), "Kaçın: " + kacin, font=SANS(24), fill=(150, 156, 164))
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    pano.save(CIKTI, quality=90)
    print(CIKTI, pano.size)
