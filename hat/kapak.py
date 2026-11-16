"""Kapak (küçük resim) üretici: harita motoru + portre + iri yazı → projeler/<slug>/kapak_<ad>.jpg (1280×720).

  python hat/kapak.py <slug> [--ad a]        # projeler/<slug>/kapak.json'daki bütün (ya da tek) varyantı üretir

kapak.json: [{"ad": "a",
              "harita": {harita sahnesi alanları: bolge / oklar / vurgu / rota / menzil, "ay": 6},   # başlık yazılmaz
              "foto": "kutuphane/gorseller/….jpg" | mutlak yol,  "foto_yer": "sag" | "sol",  "foto_olcek": 1.0,
              "yazi": [{"metin": "STALIN"}, {"metin": "NEVER CAME", "kutu": true}],  "yazi_yer": "sol_alt" | "sol_ust",
              "ust": "1946"}]
KURAL: kapakta Nazi sembolü (gamalı haç, SS runları, kartal) olmaz — fotoğrafı buna göre seç. Kapak videonun vaadini
aşmaz (olmamış işgali olmuş gibi göstermez: ok = baskı yönü, yazı soru/iddia). 2026-11-11.
"""
import argparse, json, os, sys
from pathlib import Path

HAT = Path(__file__).resolve().parent
KOK = HAT.parent
sys.path.insert(0, str(HAT))
os.chdir(KOK)


def uret(p, v):
    import numpy as np, cv2
    from PIL import Image, ImageDraw, ImageEnhance
    from motor import sahneler as S
    W, H, u = S.W, S.H, S.u
    # 1) harita: sahnenin son karesi (bütün öğeler yerinde), başlıksız
    sh = dict(v["harita"], id=f"kapak_{v['ad']}", tip="harita"); sh.pop("baslik", None); sh.pop("yil", None)
    sh.setdefault("ay", 6)
    d = p.yol("hazir"); d.mkdir(exist_ok=True)
    hk = S.harita_kirp(sh, d / f"harita_{sh['id']}_ay{int(sh['ay']):02d}.jpg")
    S.CTX.update(dict(cozum={}, harita={sh["id"]: hk}, dil=p.dil, kunye=[]))
    oge = dict(sahne=sh, sure=8.0, bas=0.0, kelimeler=[])
    im = S.harita(oge, 7.99).convert("RGB")
    im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.18)).enhance(1.35)
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vin = np.clip(1 - np.hypot((xx - W / 2) / (W * 0.72), (yy - H / 2) / (H * 0.72)) ** 2.4 * 0.6, 0, 1)[..., None]
    a *= 0.62 + 0.38 * vin
    # 2) portre: sağda (ya da solda), haritaya doğru yumuşak geçiş; yüksek kontrastlı sıcak siyah-beyaz
    sag = v.get("foto_yer", "sag") == "sag"
    if v.get("foto"):
        fy = Path(v["foto"]); fy = fy if fy.is_absolute() else KOK / fy
        f = Image.open(fy).convert("L")
        f = ImageEnhance.Contrast(f).enhance(1.25)
        olc = H * v.get("foto_olcek", 1.0) / f.height
        f = f.resize((max(1, round(f.width * olc)), max(1, round(f.height * olc))), Image.LANCZOS)
        fw = min(f.width, int(W * 0.46))
        kx = int(v.get("foto_kay", 0.5) * (f.width - fw))
        f = f.crop((kx, max(0, (f.height - H) // 2), kx + fw, max(0, (f.height - H) // 2) + H))
        fa = S.TON_LUT[np.asarray(f)].astype(np.float32)
        gec = np.clip(np.arange(fw, dtype=np.float32) / (fw * 0.20), 0, 1)                 # iç kenarda kısa, yumuşak geçiş
        gec = gec * gec * (3 - 2 * gec)
        if not sag:
            gec = gec[::-1]
        x0 = W - fw if sag else 0
        m = gec[None, :, None]
        a[:, x0:x0 + fw] = a[:, x0:x0 + fw] * (1 - m) + fa * m
    # 3) yazı tarafında alt karartma (okunurluk)
    kar = np.clip((yy - H * 0.45) / (H * 0.55), 0, 1)[..., None] ** 1.4
    yan = np.clip(1 - xx / (W * 0.75), 0, 1)[..., None] if sag else np.clip((xx - W * 0.25) / (W * 0.75), 0, 1)[..., None]
    a *= 1 - 0.62 * kar * (0.35 + 0.65 * yan)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    dz = ImageDraw.Draw(im)
    # 4) yazı: iri, sıkışık sans; kutu satırı vurgu renginde
    satirlar = v.get("yazi", [])
    azami_g = W * (0.60 if v.get("foto") else 0.86)
    boy = v.get("boy", 132)
    while boy > 50 and max((S.yazi_g(s["metin"], S.font(S.SANS_KALIN, boy), 1) for s in satirlar), default=0) > azami_g:
        boy -= 4
    fnt = S.font(S.SANS_KALIN, boy)
    ad_ = u(boy * 1.02)
    x = u(54) if sag else W - u(54) - max(S.yazi_g(s["metin"], fnt, 1) for s in satirlar)
    y = (H - u(46) - ad_ * len(satirlar)) if v.get("yazi_yer", "sol_alt") == "sol_alt" else u(40) + (u(46) if v.get("ust") else 0)
    if v.get("ust"):
        uf = S.font(S.SANS_KALIN, 44)
        S.yaz(dz, (x + u(3), y - u(54) + u(3)), v["ust"], uf, (0, 0, 0, 200), 4)
        S.yaz(dz, (x, y - u(54)), v["ust"], uf, (*S.ACIK_VURGU, 255), 4)
    for s in satirlar:
        tw = S.yazi_g(s["metin"], fnt, 1)
        if s.get("kutu"):
            dz.rectangle((x - u(14), y + u(boy * 0.10), x + tw + u(14), y + u(boy * 1.02)), fill=(*S.PARSOMEN_ROTA, 255))
            S.yaz(dz, (x, y), s["metin"], fnt, (255, 250, 240, 255), 1)
        else:
            for dx in range(-4, 5, 2):                    # kalın koyu kontur
                for dy in range(-4, 5, 2):
                    S.yaz(dz, (x + u(dx), y + u(dy) + u(2)), s["metin"], fnt, (10, 8, 6, 255), 1)
            S.yaz(dz, (x, y), s["metin"], fnt, (255, 252, 244, 255), 1)
        y += ad_
    cikis = p.yol(f"kapak_{v['ad']}.jpg")
    im.convert("RGB").save(cikis, quality=93)
    return cikis


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug"); ap.add_argument("--ad")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    import ayarlar as A
    A.cozunurluk_ayarla((1280, 720))
    from proje import Proje
    p = Proje(a.slug)
    for v in json.loads(p.yol("kapak.json").read_text("utf-8")):
        if a.ad and v["ad"] != a.ad:
            continue
        print("→", uret(p, v))


if __name__ == "__main__":
    main()
