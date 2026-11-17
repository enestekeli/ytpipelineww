# Görünüm kimliği C — tema kartı: palet (hex), yazı tipleri, örnek kareler, fotoğraf tonu.
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

KOK = Path(r"C:\Users\Tekeli\Desktop\Youtube Pipeline-3")
sys.path.insert(0, str(KOK / "hat"))
import ayarlar as A
from motor import sahneler as S

FOTO = Path(sys.argv[1]); CIKTI = Path(sys.argv[2])
K = A.KIMLIKLER[A.KIMLIK]
F = A.FONTLAR
hx = lambda c: "#%02X%02X%02X" % tuple(int(x) for x in c)

palet = [("Vurgu", S.KIRMIZI), ("Açık vurgu (koyu zeminde)", S.ACIK_VURGU), ("Koyu vurgu (açık kâğıtta)", S.KOYU_VURGU),
         ("Vurgu üstü yazı", S.VURGU_YAZI), ("Koyu zemin", tuple(int(50 * c) for c in K["koyu"])),
         ("Krem kâğıt", tuple(int(222 * c) for c in K["krem"])), ("Harita kara", S.PARSOMEN_KARA),
         ("Harita kabartma", S.PARSOMEN_KABARTMA), ("Deniz kıyı", S.PARSOMEN_DENIZ_KIYI), ("Deniz açık", S.PARSOMEN_DENIZ_ACIK),
         ("Kıyı çizgisi", S.PARSOMEN_KIYI_CIZGI), ("Bölge dolgusu", S.PARSOMEN_BOLGE), ("Rota", S.PARSOMEN_ROTA),
         ("Fotoğraf gölge", K["ton"]["golge"]), ("Fotoğraf ışık", K["ton"]["isik"]),
         ("Grafik zemini", tuple(a + b * 0.6 for a, b in zip(K["grafik"]["taban"], K["grafik"]["artis"])))]

W, M = 2400, 60
zemin = (24, 26, 30)
kart = Image.new("RGB", (W, 3300), zemin)
d = ImageDraw.Draw(kart)
serif = lambda b, w=700: (lambda f: (f.set_variation_by_axes([w]), f)[1])(ImageFont.truetype(str(F / K["serif"]), b))
italik = lambda b, w=400: (lambda f: (f.set_variation_by_axes([w]), f)[1])(ImageFont.truetype(str(F / K["italik"]), b))
sans = lambda b: ImageFont.truetype(str(F / "BarlowCondensed-SemiBold.ttf"), b)
acik = (236, 234, 228); soluk = (170, 176, 184)

d.text((M, 50), "GÖRÜNÜM KİMLİĞİ C", font=sans(34), fill=S.ACIK_VURGU)
d.text((M, 92), "Lora · petrol mavisi · fildişi atlas · gümüş ton · arduvaz zemin", font=serif(64), fill=acik)
d.text((M, 180), "Seçim 2026-11-17 · hat/ayarlar.py : KIMLIKLER[\"C\"] · ayarlar_kullanici.json : KIMLIK", font=sans(30), fill=soluk)

# palet
y = 260
d.text((M, y), "PALET", font=sans(32), fill=S.ACIK_VURGU); y += 50
sw, sh, gap = 268, 150, 22
for i, (ad, renk) in enumerate(palet):
    x = M + (i % 8) * (sw + gap); yy = y + (i // 8) * (sh + 90)
    d.rectangle((x, yy, x + sw, yy + sh), fill=tuple(int(c) for c in renk), outline=(70, 74, 80))
    d.text((x, yy + sh + 8), ad, font=sans(26), fill=acik)
    d.text((x, yy + sh + 40), hx(renk), font=sans(26), fill=soluk)
y += 2 * (sh + 90) + 20

# yazı tipleri
d.text((M, y), "YAZI TİPLERİ", font=sans(32), fill=S.ACIK_VURGU); y += 52
d.text((M, y), "Lora Bold 700 — THE ROUTE WAS STILL OPEN.", font=serif(58, 700), fill=acik); y += 78
d.text((M, y), "Lora Regular 400 — Ekran yazısı, künye ve kart başlıkları.", font=serif(46, 400), fill=acik); y += 66
d.text((M, y), "Lora Italic — a load of pepper in Antwerp, 1496", font=italik(46), fill=acik); y += 66
d.text((M, y), "BARLOW CONDENSED SEMIBOLD — GRAFİK VE HARİTA ETİKETLERİ · 1,600 · VENICE · ALEXANDRIA", font=sans(44),
       fill=acik); y += 64
d.text((M, y), "Türkçe/Almanca kapsam: ĞÜŞİÖÇ ğüşıöç ÄÖÜß — OFL lisanslı (hat/fontlar/OFL_Lora.txt)", font=serif(34, 400),
       fill=soluk); y += 70

# vurgu kutusu örnekleri
d.text((M, y), "VURGU KUTUSU", font=sans(32), fill=S.ACIK_VURGU); y += 52
for i, (z, yazi) in enumerate([((46, 49, 54), "THE MONEY HAD ALREADY LEFT."), ((218, 218, 209), "PART ONE · THE PEPPER ROAD")]):
    x = M + i * 1150
    d.rectangle((x, y, x + 1100, y + 130), fill=z)
    f = serif(44, 700); tw = f.getlength(yazi)
    d.rectangle((x + 40, y + 35, x + 60 + tw, y + 95), fill=S.KIRMIZI)
    d.text((x + 50, y + 40), yazi, font=f, fill=S.VURGU_YAZI)
y += 180

# örnek kareler
d.text((M, y), "ÖRNEK KARELER (gerçek render, deneme projesi)", font=sans(32), fill=S.ACIK_VURGU); y += 52
ornek = KOK / "projeler" / "gorunum-denemesi" / "denetim" / "ornek"
secim = ["s01_baslik", "s02_harita", "s03_grafik", "s04_grafik", "s06_belge", "s07_rakam", "s08_tez", "son_son"]
tw, th = 560, 315
for i, ad in enumerate(secim):
    f = next(ornek.glob(ad + "*.jpg"))
    im = Image.open(f).convert("RGB").resize((tw, th))
    kart.paste(im, (M + (i % 4) * (tw + 20), y + (i // 4) * (th + 20)))
y += 2 * (th + 20) + 20

# fotoğraf tonu
d.text((M, y), "FOTOĞRAF TONU (nötr gümüş) — siyah-beyaz arşiv görseli bu tona çevrilir", font=sans(32), fill=S.ACIK_VURGU); y += 52
g = ImageOps.autocontrast(Image.open(FOTO).convert("L"), cutoff=0.5)
g = g.resize((int(g.width * 520 / g.height), 520))
kart.paste(Image.fromarray(S.TON_LUT[np.asarray(g)]), (M, y))
gx = M + g.width + 40
d.text((gx, y + 10), "Gölge " + hx(K["ton"]["golge"]) + "  ile ışık " + hx(K["ton"]["isik"]), font=sans(34), fill=acik)
d.text((gx, y + 60), "Gama 1,0 (doğrusal) · renkli görsel dengesi " + str(K["denge"]), font=sans(30), fill=soluk)
d.text((gx, y + 110), "Örnek: Dorothea Lange, 1936 (kamu malı, Library of Congress / Commons)", font=sans(30), fill=soluk)
d.text((gx, y + 200), "Neden bu tema:", font=serif(40, 700), fill=acik)
for k, s in enumerate(["Nişin ortak dili sıcak sepya + kırmızı/bordo vurgu; C soğuk palet, akışta ayrı okunur.",
                       "Fildişi atlas uzun süre ekranda kalan haritalarda göz yormaz, rota petrol mavisiyle belirgin.",
                       "Lora kalın ve açık: telefonda küçük yazılar (künye, kaynak) okunur.",
                       "Gerçek arşiv fotoğrafı nötr tonda 'belge' gibi durur, yapay zekâ görseli izlenimi vermez."]):
    d.text((gx, y + 260 + k * 48), "• " + s, font=sans(30), fill=acik)
y += 560
kart = kart.crop((0, 0, W, y + 20))
CIKTI.parent.mkdir(parents=True, exist_ok=True)
kart.save(CIKTI, quality=90)
print(CIKTI, kart.size)
print("\n".join(f"{ad}: {hx(r)}" for ad, r in palet))
