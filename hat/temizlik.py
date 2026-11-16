# Disk temizliği (kullanıcı kararı 2026-10-27). Silinen her şey yeniden üretilebilir; senaryo.json, secim.json,
# adaylar.json, ses/ (ai33 kredisi), kaynaklar.md, altyazı ve teknik rapor hiçbir zaman silinmez.
#   - Dışa aktarılan video: kopya bayt bayt doğrulandıktan sonra final, önizleme, arsiv/*.mp4 ve hazir/ ara dosyaları.
#   - Görsel onayından sonra aday kareleri (projeler/<proje>/adaylar/; kütüphanedeki film kataloğu karelerine dokunulmaz).
#   - Plan önbelleği (tüm projeler): ayarlar.PLAN_ONBELLEK_GB sınırı, en uzun süredir kullanılmayan parçalar önce silinir.
import filecmp, shutil
from pathlib import Path

import ayarlar as A
from proje import PROJELER


def _boyut(f):
    f = Path(f)
    if f.is_dir():
        return sum(x.stat().st_size for x in f.rglob("*") if x.is_file())
    return f.stat().st_size if f.exists() else 0


def _sil(yollar):
    bos = 0
    for f in yollar:
        f = Path(f)
        if not f.exists():
            continue
        bos += _boyut(f)
        shutil.rmtree(f) if f.is_dir() else f.unlink()
    return bos


def ayni_mi(a, b):
    """İki dosya bayt bayt aynı mı (boyut + tam içerik karşılaştırması)."""
    a, b = Path(a), Path(b)
    return a.exists() and b.exists() and a.stat().st_size == b.stat().st_size and filecmp.cmp(a, b, shallow=False)


def disa_aktarim_sonrasi(p):
    """Dışa aktarılmış projenin final, önizleme ve ara dosyalarını siler. Şart: dışa aktarılan kopya duruyor ve final.mp4
    hâlâ varsa onunla bayt bayt aynı; değilse hiçbir şey silinmez. Plan önbelleği ve ses önbelleği (hazir/ses.m4a) kalır:
    dışa aktarımdan sonraki küçük düzeltmeler dakikalar sürsün. Döner: rapor satırı."""
    d = p.d.get("disa_aktarim")
    if not d:
        return "temizlik yok: proje dışa aktarılmamış"
    kopya = Path(d["klasor"]) / f"video{d['no']}.mp4"
    final = p.yol("final.mp4")
    if not kopya.exists():
        return f"temizlik yok: dışa aktarılan kopya bulunamadı ({kopya})"
    if final.exists() and not ayni_mi(final, kopya):
        return f"temizlik yok: {kopya} final.mp4 ile bayt bayt aynı değil"
    h = p.yol("hazir")
    silinecek = [final, p.yol("onizleme.mp4"), *p.yol("arsiv").glob("*.mp4"), h / "mix.f32", h / "onizleme_foto",
                 *h.glob("*.mp4"), *h.glob("harita_*.jpg")]   # hazir/*.mp4: sessiz.mp4 + hazırlanmış klipler
    bos = _sil(silinecek)
    p.olay(f"temizlik: dışa aktarım sonrası {bos / 1e9:.1f} GB silindi")
    return f"temizlik: kopya doğrulandı, final/önizleme/ara dosyalar silindi ({bos / 1e9:.1f} GB)"


def aday_kareleri(p):
    """Görsel onayından sonra aday kareleri ve aday sayfaları (projeler/<proje>/adaylar/). Görsel aşamasına dönülürse
    eksik kareler `devam` ile yeniden çekilir. Döner: rapor satırı."""
    bos = _sil([p.yol("adaylar")])
    if bos:
        p.olay(f"temizlik: aday kareleri silindi ({bos / 1e6:.0f} MB)")
    return f"temizlik: aday kareleri silindi ({bos / 1e6:.0f} MB)" if bos else ""


def plan_onbellegi(korunan=()):
    """Tüm projelerin plan önbelleğini A.PLAN_ONBELLEK_GB'ye indirir; en uzun süredir kullanılmayan (dosya değişme
    zamanı; render kullandığı parçaya dokunur) önce silinir. korunan: az önce kullanılanlar, silinmez."""
    korunan = {Path(f).resolve() for f in korunan}
    dosyalar = [(f.stat().st_mtime, f.stat().st_size, f) for f in PROJELER.glob("*/hazir/parca_onbellek/*.mp4")]
    toplam, sinir, bos = sum(s for _, s, _ in dosyalar), A.PLAN_ONBELLEK_GB * 1e9, 0
    for _, s, f in sorted(dosyalar):
        if toplam <= sinir:
            break
        if f.resolve() in korunan:
            continue
        f.unlink(missing_ok=True); toplam -= s; bos += s
    return bos
