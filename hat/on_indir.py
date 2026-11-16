# Arka plan ön indirmesi: görsel aşaması biter bitmez seçili fotoğrafların orijinalleri sabırla (Wikimedia'nın hız
# sınırı cezası beklenerek) indirilir, künye şeridi kesilir, gerekiyorsa Real-ESRGAN ile büyütülür. Böylece bu iş
# önizlemenin önüne yığılmaz (2026-10-26 ölçümü: 114 fotoğrafta indirme 55 dk, Real-ESRGAN 19 dk).
# Proje başına tek kopya çalışır (projeler/<slug>/on_indir.kilit); ilerleme ve süreler on_indir.json'a yazılır.
# Seçim değişirse işçi yeni fotoğrafları da alır (her turda secim.json yeniden okunur). Önizleme/son render
# başlamadan önce bekle() ile işçinin bitmesini bekler (iki süreç aynı dosyayı aynı anda yazmasın).
import json, os, subprocess, sys, time
from pathlib import Path

HAT = Path(__file__).resolve().parent
sys.path.insert(0, str(HAT))


def _kilit(p):
    return p.yol("on_indir.kilit")


def calisiyor(p):
    k = _kilit(p)
    if not k.exists():
        return False
    try:
        pid = int(k.read_text().strip() or 0)
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            k.unlink(missing_ok=True); return False
        kod = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(kod))
        ctypes.windll.kernel32.CloseHandle(h)
        if kod.value != 259:                                               # STILL_ACTIVE değil: bayat kilit
            k.unlink(missing_ok=True); return False
        return True
    except Exception:
        return False


def baslat(p):
    """İşçiyi penceresiz, ayrı süreçte başlatır (çalışıyorsa yeniden başlatmaz)."""
    if calisiyor(p):
        return False
    log = open(p.yol("on_indir.log"), "a", encoding="utf-8")
    subprocess.Popen([sys.executable, str(HAT / "on_indir.py"), p.slug], cwd=str(HAT.parent), stdout=log, stderr=log,
                     stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                     creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP | 0x00000008)
    return True


def durum(p):
    f = p.yol("on_indir.json")
    return json.loads(f.read_text("utf-8")) if f.exists() else None


def bekle(p):
    """Önizleme/son render öncesi: işçi çalışıyorsa bitmesini bekler, ilerlemeyi yazar."""
    if not calisiyor(p):
        return
    print("  arka plan ön indirmesi sürüyor; bitmesi bekleniyor…", flush=True)
    son = 0
    while calisiyor(p):
        if time.time() - son > 60:
            d = durum(p) or {}
            print(f"    {d.get('bitti', 0)}/{d.get('toplam', '?')} fotoğraf hazır", flush=True); son = time.time()
        time.sleep(5)


def _gerekenler(p):
    import kutuphane as K
    ad = json.loads(p.yol("adaylar.json").read_text("utf-8")); sec = json.loads(p.yol("secim.json").read_text("utf-8"))
    tum, gorulen = [], set()
    for y, s in sec.items():
        a = (ad.get(y) or [None])[s["aday"]] if ad.get(y) and s["aday"] < len(ad[y]) else None
        if not a or a.get("tur") != "foto" or a.get("kutuphane_id"):
            continue
        kid = K.kimlik_uret(a)
        if kid not in gorulen:
            gorulen.add(kid); tum.append(a)
    return tum, [a for a in tum if not K.foto_hazir_mi(a)]


def calistir(slug):
    from proje import Proje
    import kutuphane as K
    p = Proje(slug)
    _kilit(p).write_text(str(os.getpid()))
    bas, s_indir, s_buyut, buyutulen, islenen = time.time(), 0.0, 0.0, 0, 0
    try:
        while True:
            tum, eksik = _gerekenler(p)
            if not eksik:
                break
            for a in eksik:
                try:
                    kid = K.foto_indir(a, sabirli=True)
                    e = K._yukle().get(kid, {})
                    s_indir += e.get("sure_indir", 0); s_buyut += e.get("sure_buyut", 0)
                    buyutulen += bool(e.get("buyutme")); islenen += 1
                except Exception as ex:
                    print("HATA", a.get("baslik", "")[:60], ex, flush=True)
                guncel, kalan = _gerekenler(p)     # seçim iş sırasında değişebilir: ikisi aynı listeden (bitti eksiye düşmesin)
                p.yol("on_indir.json").write_text(json.dumps(dict(
                    toplam=len(guncel), bitti=len(guncel) - len(kalan), islenen=islenen, buyutulen=buyutulen,
                    sure_indir_sn=round(s_indir), sure_buyut_sn=round(s_buyut), gecen_sn=round(time.time() - bas),
                    calisiyor=True), ensure_ascii=False, indent=1), "utf-8")
            if len(_gerekenler(p)[1]) >= len(eksik):     # bu turda hiçbiri hazır olmadı: sonsuz döngüye girme
                break
        d = durum(p) or {}
        d.update(calisiyor=False, gecen_sn=round(time.time() - bas), bitis=time.strftime("%Y-%m-%d %H:%M"))
        p.yol("on_indir.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
        print("BİTTİ", json.dumps(d, ensure_ascii=False), flush=True)
    finally:
        _kilit(p).unlink(missing_ok=True)


if __name__ == "__main__":
    calistir(sys.argv[1])
