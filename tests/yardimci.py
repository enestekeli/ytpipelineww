# Testler için ortak yardımcılar. Çalıştırma (kök klasörde):
#   .venv\Scripts\python.exe -m unittest discover -s tests -v
import json, os, subprocess, sys, tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
HAT = KOK / "hat"
if str(HAT) not in sys.path:
    sys.path.insert(0, str(HAT))


def senaryo(metin, baslik="A test title", yapi=None, **ek):
    s = {"baslik": baslik, "sahneler": [{"id": "s01", "tip": "tez", "satir1": "X", "metin": metin}], **ek}
    if yapi is not None:
        s["yapi"] = yapi
    return s


def uzun_metin(tohum, n=600):
    """Konu kelimeleri birbirinden farklı, tekrarsız ~n kelimelik metin (benzerlik testleri için)."""
    import random
    r = random.Random(tohum)
    sozluk = [f"w{tohum}x{i}" for i in range(4000)]
    return " ".join(r.choice(sozluk) for _ in range(n)) + "."


def proje_yaz(dizin, slug, s, olusturma, **pj):
    d = Path(dizin) / slug
    d.mkdir(parents=True, exist_ok=True)
    (d / "senaryo.json").write_text(json.dumps(s, ensure_ascii=False), "utf-8")
    (d / "proje.json").write_text(json.dumps(dict(slug=slug, olusturma=olusturma, asama="senaryo", durum="hazirlaniyor",
                                                  gecmis=[], dil="en", **pj), ensure_ascii=False), "utf-8")
    return d


def python_calistir(kod, env=None):
    """Ayrı süreçte (modül düzeyi ayarlar için: HAT_KIMLIK, HAT_PROJELER) hat ortamında kod çalıştırır."""
    e = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    return subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, r'{HAT}')\n" + kod],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=KOK, env=e)


def gecici_dizin():
    return tempfile.TemporaryDirectory(prefix="hat-test-")
