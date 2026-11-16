# Internet Archive: yalnızca kamu malı / CC lisanslı film ve fotoğraflar.
import re, threading
from .ag import al
from .filtre import IA_KM_KOLEKSIYON, lisans_kabul, yasak_mi

ARAMA = "https://archive.org/advancedsearch.php"
LISANS_SORGU = ("(licenseurl:(*publicdomain* OR *creativecommons*) OR collection:(prelinger OR FedFlix))"
                " AND NOT identifier:youtube-* AND NOT collection:(altcensored OR deemphasize)")
SERBEST_SORGU = "NOT identifier:youtube-* AND NOT collection:(altcensored OR deemphasize)"   # LISANS_KATI = False


def _liste(v):
    return v if isinstance(v, list) else ([v] if v else [])


def lisans_bul(doc):
    if doc.get("licenseurl"):
        return doc["licenseurl"]
    for k in _liste(doc.get("collection")):
        if k in IA_KM_KOLEKSIYON:
            return IA_KM_KOLEKSIYON[k]
    import ayarlar as A
    return "" if A.LISANS_KATI else "Lisans belirtilmemiş (Internet Archive)"


GENEL = {"footage", "film", "newsreel", "photo", "photograph", "video", "the", "of", "and", "in", "on"}


# Tek başına arandığında her şeyle eşleşen yer/ülke adları (2026-10-26: "Germany 1932 unemployed" kısalınca
# "Germany film"e düşüp NARA aynasındaki 1945 ABD ordusu filmlerinin tamamını getiriyordu).
GENEL_YER = {"germany", "german", "germans", "berlin", "europe", "european", "america", "american", "usa", "weimar",
             "newsreel", "documentary", "street", "people", "men", "1920s", "1930s"}


def sorgu_varyantlari(sorgu):
    """Arama kelimeleri birlikte (VE) aranır; uzun sorgu sonuç vermezse kademeli kısalt. Bir varyant en az bir
    ayırt edici kelime (genel yer adı / yıl / tür sözcüğü olmayan) içermeli; yoksa aranmaz."""
    kel = [k for k in sorgu.split() if k.lower() not in GENEL]
    yilsiz = [k for k in kel if not re.fullmatch(r"\d{4}", k)]
    adaylar = [" ".join(kel), " ".join(yilsiz), " ".join(yilsiz[:3]), " ".join(yilsiz[:2])]

    def ayirt_edici(v):
        return any(k.lower() not in GENEL_YER and not re.fullmatch(r"\d{4}", k) for k in v.split())
    return [v for i, v in enumerate(adaylar) if v and v not in adaylar[:i] and ayirt_edici(v)]


def ara(sorgu, tur="klip", adet=8, izin_nd=False, koleksiyon=None):
    sonuc, gorulen = [], set()
    for v in sorgu_varyantlari(sorgu):
        for a in _ara(v, tur, adet, izin_nd, koleksiyon):
            if a["kimlik"] not in gorulen:
                sonuc.append(a); gorulen.add(a["kimlik"])
        if len(sonuc) >= max(2, adet // 2):
            break
    return sonuc[:adet]


def _ara(sorgu, tur, adet, izin_nd, koleksiyon):
    medya = "movies" if tur == "klip" else "image"
    # tam metin yerine başlık/konu/açıklama: alakasız röportaj ve derlemeleri azaltır
    import ayarlar as A
    q = (f"(title:({sorgu}) OR subject:({sorgu}) OR description:({sorgu})) AND mediatype:{medya} AND "
         f"{LISANS_SORGU if A.LISANS_KATI else SERBEST_SORGU}")
    if koleksiyon:
        q += f" AND collection:{koleksiyon}"
    r = al(ARAMA, params={"q": q, "fl[]": ["identifier", "title", "description", "licenseurl", "collection",
                                           "creator", "year", "rights"],
                          "rows": adet * 3, "output": "json"}).json()
    sonuc = []
    anahtar = {k.lower() for k in re.findall(r"[A-Za-z0-9-]{3,}", sorgu)} - GENEL
    for d in r.get("response", {}).get("docs", []):
        kol = _liste(d.get("collection"))
        aciklama = " ".join(_liste(d.get("description")))[:400]
        lisans = lisans_bul(d)
        if yasak_mi(d["identifier"], d.get("title"), aciklama, " ".join(kol), d.get("creator")) \
                or not lisans_kabul(lisans, izin_nd):
            continue
        # isabet filtresi: başlıkta sorgudan en az bir anlamlı kelime yoksa (yalnız açıklamada geçiyorsa) atla
        baslik_kel = {k.lower() for k in re.findall(r"[A-Za-z0-9-]{3,}", str(d.get("title", "")))}
        if anahtar and not (anahtar & baslik_kel):
            continue
        nara = "FedFlix" in kol or "fedflix" in kol
        sonuc.append(dict(kaynak="nara-ia" if nara else "internet_archive", kimlik=d["identifier"],
                          baslik=d.get("title", ""), sayfa=f"https://archive.org/details/{d['identifier']}",
                          lisans=lisans, yazar=" ".join(_liste(d.get("creator")))[:120], aciklama=aciklama,
                          yil=d.get("year"), tur=tur,
                          onizleme=f"https://archive.org/services/img/{d['identifier']}"))
        if len(sonuc) >= adet:
            break
    return sonuc


_md, _md_kilit = {}, threading.Lock()


def metadata(kimlik):
    """Öğe metadata'sı; bir çalıştırmada her öğe için bir kez istenir."""
    with _md_kilit:
        if kimlik in _md:
            return _md[kimlik]
    md = al(f"https://archive.org/metadata/{kimlik}").json()
    with _md_kilit:
        _md[kimlik] = md
    return md


def kucuk_resimler(kimlik):
    """Archive'ın film için önceden ürettiği küçük resimler: [(saniye, url)]. Dosya adındaki sayı = saniye."""
    sonuc = []
    for f in metadata(kimlik).get("files", []):
        m = re.search(r"_(\d{6})\.jpg$", f["name"]) if f.get("format") == "Thumbnail" else None
        if m:
            sonuc.append((int(m.group(1)), f"https://archive.org/download/{kimlik}/{f['name']}"))
    return sorted(sonuc)


def dosya_sec(kimlik, tur="klip"):
    """Öğenin içinden en uygun video/görsel dosyasını bul (orijinale yakın, makul boyutta)."""
    md = metadata(kimlik)
    dosyalar = md.get("files", [])
    if tur == "klip":
        tercih = ["h.264 HD", "h.264", "MPEG4", "512Kb MPEG4", "Ogg Video", "Cinepack"]
        for fmt in tercih:
            for f in dosyalar:
                if f.get("format") == fmt and f["name"].lower().endswith((".mp4", ".ogv", ".avi", ".mov")):
                    sure = float(f.get("length") or 0) if str(f.get("length", "")).replace(".", "").isdigit() else None
                    return f"https://archive.org/download/{kimlik}/{f['name']}", sure
    else:
        for f in sorted(dosyalar, key=lambda f: -int(f.get("size") or 0)):
            if f.get("format") in ("JPEG", "PNG", "TIFF") and int(f.get("size") or 0) < 25_000_000:
                return f"https://archive.org/download/{kimlik}/{f['name']}", None
    return None, None
