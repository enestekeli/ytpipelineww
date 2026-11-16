# NASA Blue Marble Next Generation (topoğrafya + batimetri, 2004) — 12 aylık dünya mozaiği, 21600x10800 (60 px/derece).
# Her harita sahnesi kendi "ay" alanındaki mozaiği kullanır. Mozaikler bir kez indirilip kutuphane/haritalar/ altında
# tutulur ve kütüphane dizinine lisans/kaynak bilgisiyle kaydedilir. Hepsi kamu malıdır (NASA).
import threading
from pathlib import Path

import kutuphane as K
from kaynaklar import ag

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
KAYIT = {1: 73580, 2: 73605, 3: 73630, 4: 73655, 5: 73701, 6: 73726,       # Visible Earth kayıt numaraları
         7: 73751, 8: 73776, 9: 73801, 10: 73826, 11: 73884, 12: 73909}
KLASOR = K.KOK / "haritalar"
_kilit = threading.Lock()


AY_EN = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
         "december"]


def dosya_url(ay):
    """2026-11-16: NASA Visible Earth'ü science.nasa.gov'a taşıdı; eski eoimages.gsfc.nasa.gov sunucusu yanıt vermiyor.
    Dosyalar aynı (12 ay, 26–28 MB), yeni adres ay adına göre klasörlü."""
    return (f"https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/"
            f"{AY_EN[ay - 1]}/world.topo.bathy.2004{ay:02d}.3x21600x10800.jpg")


def eski_dosya_url(ay):
    return (f"https://eoimages.gsfc.nasa.gov/images/imagerecords/{KAYIT[ay] // 1000 * 1000}/{KAYIT[ay]}/"
            f"world.topo.bathy.2004{ay:02d}.3x21600x10800.jpg")


def sayfa_url(ay):
    return f"https://visibleearth.nasa.gov/images/{KAYIT[ay]}"


def mozaik(ay):
    """Ayın mozaiğinin yerel yolu; yoksa bir kez indirir ve kütüphaneye kaydeder."""
    if ay not in KAYIT:
        raise SystemExit(f"Geçersiz ay: {ay} (1–12 olmalı)")
    hedef = KLASOR / f"bm_2004{ay:02d}.jpg"
    with _kilit:                       # aynı mozaik iki kez inmesin
        if not hedef.exists():
            KLASOR.mkdir(parents=True, exist_ok=True)
            print(f"  harita mozaiği indiriliyor: {AYLAR[ay - 1]} (~28 MB, yalnızca bir kez)…", flush=True)
            try:
                ag.indir(dosya_url(ay), hedef)
            except Exception as e:                       # yeni adres düşerse eski sunucu (yedek) bir kez denenir
                print(f"  yeni NASA adresi olmadı ({e}); eski sunucu deneniyor…", flush=True)
                ag.indir(eski_dosya_url(ay), hedef, deneme=2)
        kid = f"nasa_bm_2004{ay:02d}"
        if kid not in K._yukle():
            K._kayit(kid, dict(kaynak="nasa", kimlik=kid, baslik=f"Blue Marble Next Generation — {AYLAR[ay - 1]} 2004",
                               sayfa=sayfa_url(ay), lisans="Kamu malı (NASA)", yazar="NASA Earth Observatory",
                               aciklama="Topoğrafya ve batimetrili aylık dünya mozaiği, 21600x10800", tur="harita",
                               dosya=dosya_url(ay)),
                     f"haritalar/{hedef.name}", "harita mozaiği")
    return hedef


def hepsini_indir():
    for ay in KAYIT:
        mozaik(ay)
    return sorted(KLASOR.glob("bm_2004*.jpg"))
