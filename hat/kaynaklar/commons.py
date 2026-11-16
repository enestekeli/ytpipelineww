# Wikimedia Commons: fotoğraf ve video arama.
import re

from .ag import al
from .filtre import lisans_kabul, yasak_mi

API = "https://commons.wikimedia.org/w/api.php"


def _temiz(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def kucuk_resim(url, genislik, w=330):
    """Önizleme için Commons'ın önbellekli standart küçük resim boyutu (330 px); orijinal istemekten çok daha hafif."""
    if not url:
        return None
    url = url.split("?")[0]
    m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/([0-9a-f]/[0-9a-f]{2})/(.+)$", url)
    if not m or genislik <= w:
        return url
    ad = m.group(3)
    uzanti = ad.rsplit(".", 1)[-1].lower()
    son = ad if uzanti in ("jpg", "jpeg", "png", "gif") else ad + (".png" if uzanti == "svg" else ".jpg")
    return f"{m.group(1)}/thumb/{m.group(2)}/{ad}/{w}px-{son}"


def indirme_url(url, w=1920):
    """İndirme için standart küçük resim boyutu (1920 px; küçük orijinali sunucu büyütür). upload.wikimedia.org
    orijinallerde IP'yi sıkı sınırlar (429, Retry-After 600); standart boyutlar önbellekten sorunsuz gelir."""
    if not url:
        return url
    url = url.split("?")[0]
    m = re.match(r"https://(?:upload|thumb)\.wikimedia\.org(/wikipedia/commons)/thumb/([0-9a-f]/[0-9a-f]{2})/([^/]+)/[^/]+$", url)
    if m:
        url = f"https://upload.wikimedia.org{m.group(1)}/{m.group(2)}/{m.group(3)}"
    return kucuk_resim(url, 10 ** 9, w)


def orijinal_url(url):
    """Küçük resim ya da sorgulu adresten orijinal dosya adresi."""
    if not url:
        return url
    url = url.split("?")[0]
    m = re.match(r"https://(?:upload|thumb)\.wikimedia\.org(/wikipedia/commons)/thumb/([0-9a-f]/[0-9a-f]{2})/([^/]+)/[^/]+$", url)
    return f"https://upload.wikimedia.org{m.group(1)}/{m.group(2)}/{m.group(3)}" if m else url


# Arşiv adı önekleri anlamlı kelime sayılmaz: "RIAN archive Samotlor" sonuç vermeyince "RIAN archive"a genişleyip
# arşivin rastgele fotoğraflarını getiriyordu (2026-11-09, V8: 144 boş yuvanın çoğu bundan).
ARSIV_ONEK = {"bundesarchiv", "rian", "archive", "fortepan", "documerica"}


def sorgu_varyantlari(sorgu):
    """Commons tüm kelimeleri birlikte (VE) arar; uzun sorgu sonuç vermezse kademeli genişlet.
    Yıl korunur (tarihsel uygunluk için), sondaki kelimeler düşer, "Bundesarchiv" en son bırakılır."""
    kel = sorgu.split()
    yil = [k for k in kel if re.fullmatch(r"1[89]\d\d|20\d\d", k)]
    ana = [k for k in kel if k not in yil]
    ba = [k for k in ana if k.lower() not in ARSIV_ONEK]
    adaylar = [sorgu, " ".join(ana[:3] + yil), " ".join(ana[:2] + yil), " ".join(ba[:2] + yil),
               " ".join(ba[:3]), " ".join(ba[:2])]
    if yil and ba and len(ba[0]) >= 5:           # tek güçlü kelime + yıl ("Inflation 1923"); "Ich 1932" gibi zayıflar hariç
        adaylar.append(" ".join(ba[:1] + yil))
    asgari = min(2, len(ba))                     # en az iki anlamlı kelime (çok genel arama alakasız sonuç verir)
    sonuc = []
    for v in adaylar:
        anlamli = [k for k in v.split() if k.lower() not in ARSIV_ONEK and not k.isdigit()]
        if v and v not in sonuc and (len(anlamli) >= asgari or (yil and len(anlamli) == 1 and len(anlamli[0]) >= 5)):
            sonuc.append(v)
    return sonuc


def ara(sorgu, tur="foto", adet=8, izin_nd=False):
    sonuc, gorulen = [], set()
    for v in sorgu_varyantlari(sorgu):
        for a in _ara(v, tur, adet, izin_nd):
            if a["kimlik"] not in gorulen:
                sonuc.append(a); gorulen.add(a["kimlik"])
        if len(sonuc) >= max(3, adet // 2):
            break
    return sonuc[:adet]


def _ara(sorgu, tur="foto", adet=8, izin_nd=False):
    if tur == "foto":
        prm = dict(gsrsearch=f"filetype:bitmap {sorgu}", prop="imageinfo",
                   iiprop="url|size|mime|extmetadata", iiurlwidth=1280)
    else:   # videoinfo, hazır küçültülmüş (transcode) sürümlerin listesini de verir
        prm = dict(gsrsearch=f"filetype:video {sorgu}", prop="videoinfo",
                   viprop="url|size|mime|extmetadata|derivatives", viurlwidth=640)
    r = al(API, params=dict(action="query", format="json", generator="search", gsrnamespace=6,
                            gsrlimit=adet * 3, **prm)).json()
    sayfalar = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    sonuc = []
    for p in sayfalar:
        ii = (p.get("imageinfo") or p.get("videoinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lisans = _temiz(md.get("LicenseShortName", {}).get("value"))
        aciklama = _temiz(md.get("ImageDescription", {}).get("value"))[:300]
        yazar = _temiz(md.get("Artist", {}).get("value"))[:120]
        kategoriler = _temiz(md.get("Categories", {}).get("value"))
        neden = yasak_mi(p["title"], aciklama, yazar, kategoriler)
        if neden or not lisans_kabul(lisans, izin_nd):
            continue
        aday = dict(kaynak="commons", kimlik=p["title"], baslik=p["title"].removeprefix("File:"),
                    sayfa=ii.get("descriptionurl"), lisans=lisans, yazar=yazar, aciklama=aciklama,
                    genislik=ii.get("width"), yukseklik=ii.get("height"), tur=tur)
        if tur == "foto":
            aday["dosya"] = ii.get("thumburl") if (ii.get("width") or 0) > 1280 else ii.get("url")
            aday["onizleme"] = kucuk_resim(ii.get("url"), ii.get("width") or 0) or ii.get("thumburl")
        else:
            # orijinal yerine ~720p/480p transcode: daha küçük ve Commons'ın orijinal sınırına takılmaz
            turevler = sorted((d for d in ii.get("derivatives", []) if d.get("height") and "webm" in d.get("type", "")
                               and d["height"] <= 720), key=lambda d: -d["height"])
            aday["dosya"] = turevler[0]["src"] if turevler else ii.get("url")
            aday["sure"] = ii.get("duration")
            aday["onizleme"] = ii.get("thumburl")
        sonuc.append(aday)
        if len(sonuc) >= adet:
            break
    return sonuc
