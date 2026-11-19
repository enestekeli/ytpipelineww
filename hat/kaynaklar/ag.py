# Ortak HTTP: sunucu başına hız sınırı (iş parçacığı güvenli), 429'da Retry-After'a uyan ortak geri çekilme.
# Paralel aramada her sunucunun kendi kuralı korunur: istekler arası en az süre + aynı anda en fazla istek.
import os, threading, time
from contextlib import contextmanager
from urllib.parse import urlparse

import requests

def _iletisim():
    """Wikimedia User-Agent politikası iletişim bilgisi ister: ayarlar_kullanici.json → "ILETISIM" (e-posta ya da
    kanal adresi). Yoksa UA iletişimsiz gider ve istekler daha sık 429 alır."""
    try:
        import json
        from pathlib import Path
        d = json.loads((Path(__file__).resolve().parents[2] / "ayarlar_kullanici.json").read_text("utf-8"))
        return str(d.get("ILETISIM") or "").strip()
    except Exception:
        return ""


UA = "tarih-video-hatti/1.0 (kisisel, ticari olmayan proje" + (f"; {_iletisim()}" if _iletisim() else "") + ") python-requests"

# grup: (iki istek arası en az saniye, aynı anda en fazla istek)
SINIR = {
    "commons-api": (0.5, 2),        # commons.wikimedia.org/w/api.php — Wikimedia API nezaket kuralları
    "commons-dosya": (0.35, 3),     # upload.wikimedia.org — küçük resim/dosya sunucusu (orijinallerde daha sıkı)
    "commons-buyuk": (1.5, 1),      # 1920 px indirme: önbellekte yoksa sunucu üretir; üretim IP başına sınırlı (429)
    "commons-orijinal": (4.0, 1),   # orijinaller: art arda birkaç istekten sonra 429 → tek tek ve aralıklı
    "ia-api": (0.25, 6),            # archive.org arama + metadata
    "ia-indir": (0.05, 10),         # archive.org/download ve ia*.us.archive.org dosya sunucuları
    "ia-akis": (1.0, 3),            # ffmpeg'in uzak klip akışı (sinirli(url, "ia-akis")): 10 paralel akışta bağlantılar
                                    # zaman aşımına düşüyor (2026-11-18, önizleme "Error number -138" ile durdu)
    "nara-api": (0.5, 3),
    "diger": (0.1, 8),
}
_gruplar, _genel = {}, threading.Lock()
_yerel = threading.local()


def grup_adi(url):
    u = urlparse(url)
    h = u.hostname or ""
    if h == "commons.wikimedia.org":
        return "commons-api"
    if h in ("upload.wikimedia.org", "thumb.wikimedia.org"):
        if "/thumb/" not in u.path:
            return "commons-orijinal"                 # orijinal dosya: IP başına sıkı patlama sınırı (429)
        return "commons-buyuk" if "/1920px-" in u.path else "commons-dosya"
    if h.endswith("archive.org"):
        return "ia-indir" if (u.path.startswith("/download") or h != "archive.org") else "ia-api"
    if h == "catalog.archives.gov":
        return "nara-api"
    return "diger"


def _grup(ad):
    with _genel:
        if ad not in _gruplar:
            aralik, es = SINIR[ad]
            _gruplar[ad] = dict(aralik=aralik, sem=threading.BoundedSemaphore(es), kilit=threading.Lock(),
                                son=0.0, ceza=0.0)
        return _gruplar[ad]


def _sira_bekle(g):
    with g["kilit"]:
        simdi = time.time()
        zaman = max(simdi, g["son"] + g["aralik"], g["ceza"])
        g["son"] = zaman                      # bu isteğin zaman dilimini ayır
    if zaman > simdi:
        time.sleep(zaman - simdi)


def _ceza(g, saniye):
    with g["kilit"]:
        g["ceza"] = max(g["ceza"], time.time() + saniye)   # sınıra takılınca bu sunucuya giden herkes bekler


@contextmanager
def sinirli(url, grup=None):
    """Requests dışı uzak erişimler (ffmpeg ile kare çekme vb.) için aynı sunucu sınırı; `grup` verilirse o grup."""
    g = _grup(grup or grup_adi(url))
    with g["sem"]:
        _sira_bekle(g)
        yield


def _oturum():
    if not hasattr(_yerel, "s"):
        _yerel.s = requests.Session()
        _yerel.s.headers["User-Agent"] = UA
    return _yerel.s


def al(url, deneme=6, **kw):
    g = _grup(grup_adi(url))
    kw.setdefault("timeout", 60)
    r = None
    for i in range(deneme):
        with g["sem"]:
            _sira_bekle(g)
            try:
                r = _oturum().get(url, **kw)
            except requests.RequestException:
                r = None
        if r is not None and r.status_code == 200:
            return r
        if r is None or r.status_code in (429, 500, 502, 503, 504):
            ra = r.headers.get("Retry-After", "") if r is not None else ""
            _ceza(g, float(ra) if ra.isdigit() else min(60, 3 * 2 ** i))
            continue
        r.raise_for_status()
    raise RuntimeError(f"{url} indirilemedi ({r.status_code if r is not None else 'bağlantı'}); biraz sonra tekrar deneyin")


def indir(url, hedef, deneme=6):
    """Süreçler arası güvenli: her indirme kendi geçici dosyasına yazar; hedef başka biri tarafından
    tamamlanmışsa fazlası atılır."""
    r = al(url, deneme, stream=True, timeout=300)
    tmp = hedef.with_name(f"{hedef.name}.{os.getpid()}.{threading.get_ident()}.part")
    with open(tmp, "wb") as f:
        for parca in r.iter_content(1 << 20):
            f.write(parca)
    for _ in range(20):
        if hedef.exists():
            tmp.unlink(missing_ok=True)
            return hedef
        try:
            tmp.replace(hedef)
            return hedef
        except PermissionError:          # OneDrive/antivirüs ya da diğer süreç anlık kilitli tutuyor
            time.sleep(0.5)
    tmp.replace(hedef)
    return hedef
