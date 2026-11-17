# Açılış dosya etiketi (atlas 06 Split-flap) — dört zemin seçeneği, gerçekçi hücrelerle.
# Kullanım: python kanal_kimligi/splitflap_zemin.py kanal_kimligi/splitflap_zeminler.jpg
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KOK = Path(__file__).resolve().parent.parent
F = KOK / "hat" / "fontlar"
W, H = 960, 540
VURGU, ACIK, YAZI = (32, 104, 114), (71, 165, 178), (240, 236, 226)


def font(ad, boy, agirlik=None):
    f = ImageFont.truetype(str(F / ad), boy)
    if agirlik:
        f.set_variation_by_axes([agirlik])
    return f


MONO = lambda b: font("CourierPrimeBold.ttf", b)
SANS = lambda b: font("BarlowCondensed-SemiBold.ttf", b)
SANS_K = lambda b: font("BarlowCondensed-Bold.ttf", b)
LORA = lambda b, w=400: font("Lora[wght].ttf", b, w)


def gren(a, guc, tohum):
    r = np.random.default_rng(tohum)
    return np.clip(a + r.normal(0, guc, a.shape[:2])[..., None], 0, 255)


def radyal(ic, dis, odak=(0.42, 0.45), yay=0.85):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.hypot((xx / W - odak[0]) / yay, (yy / H - odak[1]) / (yay * 0.75)), 0, 1)[..., None]
    return np.array(ic, np.float32) * (1 - d) + np.array(dis, np.float32) * d


# ---- zeminler
def zemin_petrol():
    """Derin petrol: tema rengine yaslanan koyu radyal geçiş + ince gren."""
    a = gren(radyal((22, 58, 64), (6, 16, 19)), 3.5, 1)
    return Image.fromarray(a.astype(np.uint8))


def zemin_fildisi():
    """Fildişi kâğıt: arşiv dosyası kâğıdı, kenarlara doğru hafif kararır, kâğıt lifi."""
    a = radyal((236, 232, 220), (206, 200, 186), yay=1.0)
    r = np.random.default_rng(2)
    lif = r.normal(0, 1, (H // 2, W // 6))
    lif = np.asarray(Image.fromarray(((lif - lif.min()) / np.ptp(lif) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    a = gren(a + (lif[..., None] / 255 - 0.5) * 10, 2.5, 3)
    return Image.fromarray(a.astype(np.uint8))


def zemin_kasa():
    """Tabela kasası: mat antrasit pano, yatay panel derzleri, iç gölgeli çerçeve, küçük petrol durum ışığı."""
    a = radyal((40, 43, 47), (22, 24, 27))
    for y in range(0, H, 90):                                    # panel derzleri
        a[y:y + 2] *= 0.75
        a[y + 2:y + 3] *= 1.12
    xx = np.arange(W, dtype=np.float32)                          # fırçalanmış metal: yatay ince çizgiler
    r = np.random.default_rng(4)
    a *= (1 + r.normal(0, 0.025, (H, 1)))[..., None] if False else (1 + r.normal(0, 0.02, (H, 1)))[:, :, None]
    a = gren(a, 2.0, 5)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle((24, 24, W - 24, H - 24), outline=(14, 15, 17), width=6)
    d.rectangle((30, 30, W - 30, H - 30), outline=(58, 62, 67), width=1)
    for x, y in ((40, 40), (W - 40, 40), (40, H - 40), (W - 40, H - 40)):     # perçinler
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(70, 74, 79), outline=(16, 17, 19))
    d.ellipse((W - 82, 56, W - 68, 70), fill=ACIK)
    return im


def zemin_harita():
    """Soluk harita: bölgenin parşömen haritası arkada, bulanık, petrol tonuna çekilmiş ve karartılmış."""
    # deneme projesinin C kimliğiyle çizilmiş harita karesi (yoksa düz zemin)
    yol = next(iter(sorted((KOK / "projeler" / "gorunum-denemesi" / "denetim" / "ornek").glob("s02_harita*.jpg"))), None)
    if yol:
        im = Image.open(yol).convert("L")
        w, h = im.size
        im = im.crop((int(w * 0.05), int(h * 0.12), int(w * 0.95), int(h * 0.95)))   # başlık plakasını dışarıda bırak
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(3))
        g = np.asarray(im, np.float32) / 255
    else:
        g = np.full((H, W), 0.5, np.float32)
    ton = np.array((10, 28, 32), np.float32) + g[..., None] * np.array((40, 70, 74), np.float32)
    vin = radyal((1, 1, 1), (0.45, 0.45, 0.45))
    a = gren(ton * vin, 2.5, 6)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---- gerçekçi split-flap hücresi
HUCRE_FONT = {"mono": lambda: MONO(46), "lora": lambda: LORA(44, 700), "barlow": lambda: SANS_K(54)}


def hucre(ch, w=48, h=68, yazi="mono"):
    im = Image.new("RGBA", (w + 12, h + 14), (0, 0, 0, 0))
    gol = Image.new("L", im.size, 0)
    ImageDraw.Draw(gol).rounded_rectangle((6, 9, w + 6, h + 11), 5, fill=150)
    im.putalpha(0)
    im = Image.new("RGBA", im.size, (0, 0, 0, 0)); im.paste((0, 0, 0, 255), (0, 0), gol.filter(ImageFilter.GaussianBlur(4)))
    ust, alt = ((30, 34, 38), (24, 27, 31))
    k = Image.new("RGBA", (w, h), ust + (255,)); kd = ImageDraw.Draw(k)
    kd.rectangle((0, h // 2, w, h), fill=alt + (255,))
    for i in range(6):                                           # üst yarıya hafif ışık geçişi
        kd.line((0, i, w, i), fill=tuple(min(255, c + 12 - 2 * i) for c in ust) + (255,))
    if ch.strip():
        f = HUCRE_FONT[yazi](); b = f.getbbox(ch); tw, th = b[2] - b[0], b[3] - b[1]
        kd.text(((w - tw) / 2 - b[0], (h - th) / 2 - b[1]), ch, font=f, fill=YAZI + (255,))
        # alt yarı yazısı biraz koyu (kanat gölgesi)
        alt_yarim = k.crop((0, h // 2, w, h)); ay = np.asarray(alt_yarim).astype(np.float32); ay[..., :3] *= 0.88
        k.paste(Image.fromarray(ay.astype(np.uint8)), (0, h // 2))
    kd = ImageDraw.Draw(k)
    kd.line((0, h // 2, w, h // 2), fill=(6, 7, 8, 255), width=2)            # kanat aralığı
    kd.line((0, h // 2 + 2, w, h // 2 + 2), fill=(52, 56, 60, 255), width=1)
    for x in (3, w - 4):                                                      # menteşe
        kd.rectangle((x - 1, h // 2 - 2, x, h // 2 + 2), fill=(62, 66, 70, 255))
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 5, fill=255)
    im.paste(k, (4, 4), mask)
    return im


def etiket(zemin, acik, yazi="mono"):
    im = zemin.copy().convert("RGBA"); d = ImageDraw.Draw(im)
    lbl = (32, 104, 114) if acik else ACIK
    alt_yazi = (40, 44, 48) if acik else YAZI
    soluk = (110, 110, 100) if acik else (160, 168, 176)

    def satir(baslik, metin, x, y):
        d.text((x, y - 28), baslik, font=SANS(20), fill=lbl)
        for i, ch in enumerate(metin):
            im.alpha_composite(hucre(ch, yazi=yazi), (x + i * 53, y))
    satir("DOSYA", "017", 80, 120)
    satir("TARİH", "22.06.1941", 300, 120)
    satir("YER", "BREST-LITOVSK", 80, 270)
    d.rectangle((80, 390, 84, 448), fill=lbl)
    d.text((100, 392), "Operation Barbarossa begins at 03:15.", font=LORA(30), fill=alt_yazi)
    d.text((100, 430), "her video bir dosya numarası ve tarih–yer satırıyla açılır", font=SANS(20), fill=soluk)
    return im.convert("RGB")


SECENEKLER = [("A · Derin petrol", "Tema rengine yaslanan koyu radyal geçiş; en sade, en 'kanal' rengi.", zemin_petrol, False),
              ("B · Fildişi dosya kâğıdı", "Arşiv dosyası kâğıdı; koyu tabela kâğıt üstünde. Belge kimliğine en yakın.", zemin_fildisi, True),
              ("C · Tabela kasası", "Gerçek istasyon tabelası panosu: derzler, çerçeve, perçin, durum ışığı.", zemin_kasa, False),
              ("D · Soluk harita", "Olayın haritası arkada, bulanık ve petrol tonunda; 'YER' satırını taşır.", zemin_harita, False)]

if __name__ == "__main__" and "--yazi" not in sys.argv:
    M, G = 50, 30
    pano = Image.new("RGB", (2 * W + G + 2 * M, 200 + 2 * (H + 110)), (22, 24, 28)); d = ImageDraw.Draw(pano)
    d.text((M, 40), "AÇILIŞ DOSYA ETİKETİ · ZEMİN SEÇENEKLERİ", font=SANS(30), fill=ACIK)
    d.text((M, 82), "Aynı tabela, dört zemin — hücreler yenilendi (iki yarım, kanat aralığı, menteşe, gölge)", font=LORA(40, 700), fill=YAZI)
    for i, (ad, aciklama, fn, acik) in enumerate(SECENEKLER):
        x = M + (i % 2) * (W + G); y = 170 + (i // 2) * (H + 110)
        pano.paste(etiket(fn(), acik), (x, y))
        d.text((x, y + H + 14), ad, font=SANS_K(32), fill=YAZI)
        d.text((x, y + H + 56), aciklama, font=SANS(24), fill=(180, 186, 194))
    cikti = Path(sys.argv[1]); pano.save(cikti, quality=90); print(cikti, pano.size)


def yazi_panosu(cikti):
    """Beğenilen iki zemin (B, D) × iki yazı (Lora, Barlow Condensed) — hücre yazısı seçimi."""
    M, G = 50, 30
    pano = Image.new("RGB", (2 * W + G + 2 * M, 200 + 2 * (H + 110)), (22, 24, 28)); d = ImageDraw.Draw(pano)
    d.text((M, 40), "AÇILIŞ DOSYA ETİKETİ · HÜCRE YAZISI", font=SANS(30), fill=ACIK)
    d.text((M, 82), "Courier yerine bizim yazılarımız: Lora (anlatı) ve Barlow Condensed (etiket)", font=LORA(40, 700), fill=YAZI)
    secim = [("D · Soluk harita + Lora Bold", "Kanalın anlatı yazısı; seriflerle tabela 'bizim' olur, nişte kimse yapmıyor.", zemin_harita, False, "lora"),
             ("D · Soluk harita + Barlow Condensed", "Grafik ve harita etiketlerimizin yazısı; gerçek tabela gibi dar ve sert.", zemin_harita, False, "barlow"),
             ("B · Fildişi kâğıt + Lora Bold", "Kâğıt üstünde serif tabela: arşiv dosyası hissi en güçlü.", zemin_fildisi, True, "lora"),
             ("B · Fildişi kâğıt + Barlow Condensed", "Kâğıt üstünde dar sans: daha teknik, daha 'tabela'.", zemin_fildisi, True, "barlow")]
    for i, (ad, aciklama, fn, acik, yazi) in enumerate(secim):
        x = M + (i % 2) * (W + G); y = 170 + (i // 2) * (H + 110)
        pano.paste(etiket(fn(), acik, yazi), (x, y))
        d.text((x, y + H + 14), ad, font=SANS_K(32), fill=YAZI)
        d.text((x, y + H + 56), aciklama, font=SANS(24), fill=(180, 186, 194))
    pano.save(cikti, quality=90); print(cikti, pano.size)


if len(sys.argv) > 2 and sys.argv[2] == "--yazi":
    yazi_panosu(Path(sys.argv[1]))
