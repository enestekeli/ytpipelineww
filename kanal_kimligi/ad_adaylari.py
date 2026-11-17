"""Kanal adı adaylarını tema C'de wordmark olarak çizer → kanal_kimligi/ad_adaylari.jpg"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

K = Path(__file__).resolve().parent
F = K.parent / "hat" / "fontlar"
KREM, PETROL, PETROL_ACIK, KOYU, MUREKKEP = (233, 228, 214), (32, 104, 114), (71, 165, 178), (8, 22, 26), (17, 57, 62)


def lora(px, kalin=True, italik=False):
    f = ImageFont.truetype(str(F / ("Lora-Italic[wght].ttf" if italik else "Lora[wght].ttf")), px)
    try:
        f.set_variation_by_axes([700 if kalin else 400])
    except Exception:
        pass
    return f


def barlow(px):
    return ImageFont.truetype(str(F / "BarlowCondensed-SemiBold.ttf"), px)


ADAY = [("Blue Ink", "@BlueInk", "History, read from the signed original."),
        ("Second Copy", "@SecondCopy", "Every deal left a second copy."),
        ("The Cable Room", "@TheCableRoom", "History, as it came over the wire."),
        ("Folio & Map", "@FolioAndMap", "The document, and the place it happened.")]

SIKKE = [("Ducat", "@Ducat", "History, counted in gold."),
         ("Florin", "@Florin", "Every empire had a price."),
         ("Thaler", "@Thaler", "The coin that named the dollar."),
         ("Solidus", "@Solidus", "What history was paid with."),
         ("Denarius", "@Denarius", "What history cost."),
         ("Piece of Eight", "@PieceOfEightHistory", "The money behind the map.")]
SAVAS = [("War Footing", "@WarFooting", "What it cost to fight."),
         ("Materiel", "@Materiel", "Wars are won in the factory."),
         ("Attrition", "@AttritionHistory", "Who ran out first."),
         ("Ration Book", "@RationBook", "History, counted in rations."),
         ("Iron Ration", "@IronRationHistory", "What armies ran on."),
         ("Steel & Bread", "@SteelAndBread", "What it took to keep fighting.")]
MOD = sys.argv[1] if len(sys.argv) > 1 else ""
SIKKE_MOD = MOD == "sikke"
ADAY = {"sikke": SIKKE, "savas": SAVAS}.get(MOD, ADAY)
SUT = 3 if MOD else 2
W, H = 960, 600
SAT = (len(ADAY) + SUT - 1) // SUT
tuval = Image.new("RGB", (W * SUT + 30 * (SUT - 1), H * SAT + 30 * (SAT - 1)), (20, 20, 22))
for i, (ad, tut, vaat) in enumerate(ADAY):
    t = Image.new("RGB", (W, H), KREM)
    d = ImageDraw.Draw(t)
    # üst: fildişi kâğıt üstünde wordmark
    d.rectangle([40, 40, W - 40, 360], outline=MUREKKEP, width=2)
    d.text((70, 62), f"FILE {i + 1:03d}", font=barlow(26), fill=PETROL)
    f = lora(96)
    while d.textlength(ad, font=f) > W - 160:
        f = lora(f.size - 4)
    d.text((W / 2, 190), ad, font=f, fill=MUREKKEP, anchor="mm")
    d.line([W / 2 - 60, 262, W / 2 + 60, 262], fill=PETROL, width=3)
    d.text((W / 2, 305), vaat, font=lora(30, kalin=False, italik=True), fill=MUREKKEP, anchor="mm")
    # alt: koyu zemin, kapak köşe mührü + handle
    d.rectangle([0, 390, W, H], fill=KOYU)
    m = lora(40)
    mw = d.textlength(ad.upper(), font=m)
    d.rectangle([60, 440, 60 + mw + 48, 520], outline=PETROL_ACIK, width=3)
    d.text((84, 480), ad.upper(), font=m, fill=PETROL_ACIK, anchor="lm")
    if SIKKE_MOD and len(tut) < 14:    # sikke mührü (uzun handle'da sığmaz): çift halka + baş harf
        cx, cy, r = W / 2 + 40, 495, 62
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=PETROL_ACIK, width=4)
        d.ellipse([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], outline=PETROL_ACIK, width=1)
        d.text((cx, cy), ad[0], font=lora(64), fill=PETROL_ACIK, anchor="mm")
    d.text((W - 60, 480), tut, font=barlow(44), fill=KREM, anchor="rm")
    d.text((W - 60, 540), "youtube handle: boş", font=barlow(24), fill=(120, 150, 150), anchor="rm")
    tuval.paste(t, ((i % SUT) * (W + 30), (i // SUT) * (H + 30)))
tuval.save(K / (f"ad_adaylari_{MOD}.jpg" if MOD else "ad_adaylari.jpg"), quality=92)
print("ok")
