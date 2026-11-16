# NARA (ABD Ulusal Arşivi). Kayıtların çoğu ABD hükümeti eseridir, yani kamu malıdır.
# NARA anahtarı (panel → Ayarlar → Render ve kaynaklar; Windows Kimlik Bilgisi Yöneticisi girdisi
# tarih-video-hatti/nara_api_key) ya da NARA_API_KEY ortam değişkeni varsa doğrudan Katalog API v2 kullanılır;
# yoksa NARA filmlerinin Internet Archive'daki aynası (FedFlix koleksiyonu) aranır — o ayna çok eksiktir
# (2026-10-26: 1929–1934 için yalnız 9 Universal Newsreel makarası).
import os

from . import internet_archive
from .ag import al
from .filtre import yasak_mi

API = "https://catalog.archives.gov/api/v2/records/search"


def anahtar_al():
    if os.environ.get("NARA_API_KEY"):
        return os.environ["NARA_API_KEY"]
    try:
        import keyring
        return keyring.get_password("tarih-video-hatti", "nara_api_key")
    except Exception:
        return None


def ara(sorgu, tur="klip", adet=8, izin_nd=False):
    anahtar = anahtar_al()
    if not anahtar:
        if tur != "klip":
            return []
        return internet_archive.ara(sorgu, "klip", adet, izin_nd, koleksiyon="FedFlix")
    malzeme = "Moving Images" if tur == "klip" else "Photographs and other Graphic Materials"
    r = al(API, params=dict(q=sorgu, typeOfMaterials=malzeme, availableOnline="true", rows=adet * 2),
           headers={"x-api-key": anahtar, "Accept": "application/json"}).json()
    sonuc = []
    for hit in r.get("body", {}).get("hits", {}).get("hits", []):
        rec = hit.get("_source", {}).get("record", {})
        nesneler = [o for o in rec.get("digitalObjects", []) if o.get("objectUrl")]
        if tur == "klip":
            nesneler = [o for o in nesneler if o["objectUrl"].lower().endswith((".mp4", ".mov", ".m4v"))]
        else:
            nesneler = [o for o in nesneler if o["objectUrl"].lower().endswith((".jpg", ".jpeg", ".png", ".tif"))]
        if not nesneler or yasak_mi(rec.get("title"), rec.get("scopeAndContentNote")):
            continue
        kisit = " ".join(str(u.get("status", "")) for u in rec.get("useRestriction", {}).values()) \
            if isinstance(rec.get("useRestriction"), dict) else str(rec.get("useRestriction", ""))
        if "restricted" in kisit.lower() and "unrestricted" not in kisit.lower():
            continue
        naid = rec.get("naId")
        sonuc.append(dict(kaynak="nara", kimlik=str(naid), baslik=rec.get("title", ""),
                          sayfa=f"https://catalog.archives.gov/id/{naid}", lisans="Kamu malı (ABD hükümeti eseri, NARA)",
                          yazar="U.S. National Archives", aciklama=(rec.get("scopeAndContentNote") or "")[:400],
                          tur=tur, dosya=nesneler[0]["objectUrl"], onizleme=None))
        if len(sonuc) >= adet:
            break
    return sonuc
