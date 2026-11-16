# Yerel kontrol paneli: python hat/panel/sunucu.py  →  http://127.0.0.1:8765
# Yalnızca bu bilgisayardan erişilir. Aşamaları hat/vid.py üzerinden çalıştırır; onay yalnızca düğmeyle verilir.
import json, mimetypes, os, re, subprocess, sys, threading, time, webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

HAT = Path(__file__).resolve().parent.parent
KOK = HAT.parent
sys.path.insert(0, str(HAT))
sys.stdout.reconfigure(encoding="utf-8")

import ayarlar as A                     # noqa: E402
from proje import PROJELER, Proje   # noqa: E402

STATIK = Path(__file__).resolve().parent / "statik"
GECICI = Path(__file__).resolve().parent / "gecici"
PORT = int(os.environ.get("HAT_PANEL_PORT", 8765))      # testler başka port verebilir
KASA = ("tarih-video-hatti", "elevenlabs_api_key")
KASA_AI33 = ("tarih-video-hatti", "ai33_api_key")
KASA_GENAIPRO = ("tarih-video-hatti", "genaipro_api_key")   # önce GENAIPRO_API_KEY ortam değişkeni okunur
KASA_NARA = ("tarih-video-hatti", "nara_api_key")       # NARA Katalog API v2 (ücretsiz anahtar)
mimetypes.add_type("font/ttf", ".ttf")
mimetypes.add_type("text/markdown", ".md")

# ------------------------------------------------------------------ arka plan işleri (aşama çalıştırma)
isler = {}          # slug -> dict(proc, satirlar, basladi, komut)


def is_baslat(slug, *arg):
    eski = isler.get(slug)
    if eski and eski["proc"].poll() is None:
        raise ValueError("Bu projede zaten çalışan bir iş var")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    proc = subprocess.Popen([sys.executable, str(HAT / "vid.py"), *arg, slug], cwd=KOK, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    kayit = dict(proc=proc, satirlar=deque(maxlen=400), basladi=time.time(), komut=" ".join(arg))
    isler[slug] = kayit

    def oku():
        for satir in proc.stdout:
            kayit["satirlar"].append(satir.rstrip())
    threading.Thread(target=oku, daemon=True).start()


def is_durumu(slug):
    k = isler.get(slug)
    if not k:
        return dict(calisiyor=False, satirlar=[], kod=None)
    kod = k["proc"].poll()
    return dict(calisiyor=kod is None, satirlar=list(k["satirlar"]), kod=kod, komut=k["komut"],
                gecen=round(time.time() - k["basladi"]))


# ------------------------------------------------------------------ veri
def _json(yol, varsayilan=None):
    try:
        return json.loads(Path(yol).read_text("utf-8"))
    except Exception:
        return varsayilan


def proje_ozet(p):
    s = _json(p.yol("senaryo.json"), {})
    return dict(slug=p.slug, konu=p.d.get("konu"), baslik=s.get("baslik"), asama=p.asama, durum=p.durum,
                olusturma=p.d.get("olusturma"), son=(p.d.get("gecmis") or [""])[-1],
                calisiyor=is_durumu(p.slug)["calisiyor"],
                kapak=_kapak(p))


def _kapak(p):
    """Kart kapağı: ilk medya yuvasının seçili karesi."""
    adaylar, secim = _json(p.yol("adaylar.json"), {}), _json(p.yol("secim.json"), {})
    for yuva, sc in secim.items():
        try:
            kareler = adaylar[yuva][sc["aday"]]["kareler"]
            return _adres(p, kareler[min(sc.get("kare", 0), len(kareler) - 1)][1])
        except (KeyError, IndexError, TypeError):
            continue
    return None


def proje_detay(p):
    s = _json(p.yol("senaryo.json"))
    sesler = {}
    if s:
        for sh in s.get("sahneler", []):
            m = _json(p.yol("ses", f"{sh['id']}.json"))
            if m:
                sesler[sh["id"]] = dict(sure=m["sure"], mp3=f"/dosya/{p.slug}/ses/{sh['id']}.mp3",
                                        guncel=m.get("metin") == sh.get("metin"))
    adaylar = _json(p.yol("adaylar.json"), {})
    for yuva, liste in adaylar.items():          # yerel dosya yollarını panel adreslerine çevir
        for a in liste:
            a["kareler"] = [[t, _adres(p, f)] for t, f in a.get("kareler", [])]
    dosyalar = {ad: p.yol(ad).exists() for ad in ("senaryo_ozet.md", "secim_ozet.jpg", "onizleme.mp4", "final.mp4",
                                                   "kaynaklar.md", "altyazi.srt")}
    return dict(proje=p.d, asamalar=p.asamalar, senaryo=s, sesler=sesler, adaylar=adaylar, hazirlik=_hazirlik(p),
                secim=_json(p.yol("secim.json"), {}), dosyalar=dosyalar,
                kaynaklar=p.yol("kaynaklar.md").read_text("utf-8") if dosyalar["kaynaklar.md"] else None,
                ozet=p.yol("senaryo_ozet.md").read_text("utf-8") if dosyalar["senaryo_ozet.md"] else None,
                is_=is_durumu(p.slug))


def _hazirlik(p):
    """Metin ver projelerinde hazırlık durumu: sahne sınırı, eksikler, iddia tablosu, öneriler."""
    if p.mod != "metin":
        return None
    from asamalar import hazirlik
    try:
        eksik = hazirlik.eksikler(p)
    except Exception as e:
        eksik = [f"denetlenemedi: {e}"]
    veri = _json(p.yol("iddialar.json"), {})
    ozet = p.yol("hazirlik_ozet.md")
    return dict(sinir=p.d.get("sahne_siniri"), kelime=len(hazirlik.kaynak_metin(p).split()), eksikler=eksik,
                dil=hazirlik.DIL_AD.get(p.d.get("dil", "tr")),
                iddialar=veri.get("iddialar", []), oneriler=veri.get("oneriler", []), durumlar=hazirlik.DURUMLAR,
                ozet=ozet.read_text("utf-8") if ozet.exists() else None)


def _adres(p, yol):
    yol = Path(yol)
    for kok, on in ((p.dir, f"/dosya/{p.slug}/"), (KOK / "kutuphane", "/kutuphane/")):
        try:
            return on + yol.resolve().relative_to(kok.resolve()).as_posix()
        except ValueError:
            continue
    return None


def ayarlar_oku():
    kullanici = _json(A.KULLANICI_AYAR, {})
    deger = {k: kullanici.get(k, getattr(A, k)) for k in A.DUZENLENEBILIR}
    for on, kasa, ortam in (("", KASA, "ELEVENLABS_API_KEY"), ("ai33_", KASA_AI33, "AI33_API_KEY"),
                            ("genaipro_", KASA_GENAIPRO, "GENAIPRO_API_KEY"), ("nara_", KASA_NARA, "NARA_API_KEY")):
        try:
            import keyring
            anahtar = keyring.get_password(*kasa)
        except Exception:
            anahtar = None
        deger[on + "anahtar_var"] = bool(anahtar or os.environ.get(ortam))
        deger[on + "anahtar_ortamda"] = bool(os.environ.get(ortam))
    deger["cekirdek"] = os.cpu_count()
    # ses kimliği ve dışa aktarma klasörü dile özel: panel seçili video dilininkini gösterir/yazar
    dil = deger.get("VIDEO_DIL") or A.VIDEO_DIL
    deger["AI33_SES_ID"] = (deger.get("AI33_SES_DIL") or {}).get(dil) or deger.get("AI33_SES_ID")
    deger["GENAIPRO_SES_ID"] = (deger.get("GENAIPRO_SES_DIL") or {}).get(dil) or deger.get("GENAIPRO_SES_ID")
    deger["DISA_AKTAR_KLASORU"] = (deger.get("DISA_AKTAR_KLASORU_DIL") or {}).get(dil) or deger.get("DISA_AKTAR_KLASORU")
    return deger


def ayarlar_yaz(veri):
    kullanici = _json(A.KULLANICI_AYAR, {})
    dil = veri.get("VIDEO_DIL") or kullanici.get("VIDEO_DIL") or A.VIDEO_DIL
    for k, sozluk in (("AI33_SES_ID", "AI33_SES_DIL"), ("GENAIPRO_SES_ID", "GENAIPRO_SES_DIL"),
                      ("DISA_AKTAR_KLASORU", "DISA_AKTAR_KLASORU_DIL")):
        if k in veri:                                   # dile özel sözlüğe yazılır; diğer dillerin değeri korunur
            d = dict(kullanici.get(sozluk) or getattr(A, sozluk))
            d[dil] = (veri.pop(k) or "").strip() or None
            veri[sozluk] = d
    for k in A.DUZENLENEBILIR:
        if k in veri:
            kullanici[k] = veri[k] if veri[k] not in ("", None) else None
            if k.startswith("EFEKT_") and kullanici[k] is not None:
                kullanici[k] = round(min(1.5, max(0.0, float(kullanici[k]))), 2)
    A.KULLANICI_AYAR.write_text(json.dumps(kullanici, ensure_ascii=False, indent=1), "utf-8")
    import keyring
    for on, kasa in (("", KASA), ("ai33_", KASA_AI33), ("genaipro_", KASA_GENAIPRO), ("nara_", KASA_NARA)):
        if veri.get(on + "api_anahtari"):
            keyring.set_password(*kasa, veri[on + "api_anahtari"].strip())
        if veri.get(on + "anahtar_sil"):
            try:
                keyring.delete_password(*kasa)
            except Exception:
                pass


def ses_dene(metin):
    """Geçerli ayarlarla kısa bir örnek üretir (ayrı süreçte; ayarlar dosyadan taze okunur)."""
    GECICI.mkdir(exist_ok=True)
    hedef = GECICI / f"deneme_{int(time.time())}.mp3"
    kod = ("import asyncio,sys; sys.path.insert(0, r'%s'); import seslendirme as S; "
           "b,_=asyncio.run(S.uret(sys.argv[1])); open(sys.argv[2],'wb').write(b)") % HAT
    r = subprocess.run([sys.executable, "-c", kod, metin, str(hedef)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=420,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if r.returncode or not hedef.exists():
        raise ValueError((r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout) else "bilinmeyen hata")
    return f"/gecici/{hedef.name}"


def ai33_kredi():
    """ai33 hesabında kalan kredi (anahtar doğrulaması için de kullanılır)."""
    import seslendirme
    return dict(kredi=seslendirme.ai33_kredi())


def genaipro_kredi():
    """GenAIPro Labs'ta kalan kredi (anahtar doğrulaması için de kullanılır; kredi harcamaz)."""
    import seslendirme
    return dict(kredi=seslendirme.genaipro_kredi())


def kutuphane_ozet():
    ix = _json(KOK / "kutuphane" / "index.json", {})
    son = sorted(ix.items(), key=lambda kv: kv[1].get("indirildi", ""), reverse=True)[:60]
    return dict(toplam=len(ix), foto=sum(1 for e in ix.values() if e["tur"] == "foto"),
                klip=sum(1 for e in ix.values() if e["tur"] == "klip"),
                ogeler=[dict(id=k, tur=e["tur"], baslik=e.get("baslik"), kaynak=e.get("kaynak"), lisans=e.get("lisans"),
                             sayfa=e.get("sayfa"), dosya="/kutuphane/" + e["dosya"], projeler=e.get("projeler", []),
                             aralik=e.get("kaynak_araligi")) for k, e in son])


# ------------------------------------------------------------------ HTTP
class Isleyici(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _gonder(self, kod, govde, tur="application/json; charset=utf-8", ek=None):
        if isinstance(govde, (dict, list)):
            govde = json.dumps(govde, ensure_ascii=False).encode()
        elif isinstance(govde, str):
            govde = govde.encode()
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (ek or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(govde)

    def _dosya(self, yol, kok):
        yol = Path(yol).resolve()
        if not str(yol).startswith(str(Path(kok).resolve())) or not yol.is_file():
            return self._gonder(404, {"hata": "bulunamadı"})
        boy = yol.stat().st_size
        tur = mimetypes.guess_type(yol.name)[0] or "application/octet-stream"
        aralik = self.headers.get("Range")
        if aralik and (m := re.match(r"bytes=(\d*)-(\d*)", aralik)):      # video sarma için
            a = int(m[1] or 0); b = int(m[2]) if m[2] else boy - 1
            b = min(b, boy - 1)
            with open(yol, "rb") as f:
                f.seek(a); veri = f.read(b - a + 1)
            self.send_response(206)
            self.send_header("Content-Type", tur); self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {a}-{b}/{boy}"); self.send_header("Content-Length", str(len(veri)))
            self.end_headers(); self.wfile.write(veri)
            return
        self._gonder(200, yol.read_bytes(), tur, {"Accept-Ranges": "bytes"})

    def _govde(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        u = urlparse(self.path); yol = unquote(u.path)
        try:
            if yol in ("/", "/index.html"):
                return self._dosya(STATIK / "index.html", STATIK)
            if yol.startswith("/statik/"):
                return self._dosya(STATIK / yol[8:], STATIK)
            if yol.startswith("/fontlar/"):
                return self._dosya(A.FONTLAR / yol[9:], A.FONTLAR)
            if yol.startswith("/gecici/"):
                return self._dosya(GECICI / yol[8:], GECICI)
            if yol.startswith("/kutuphane/"):
                return self._dosya(KOK / "kutuphane" / yol[11:], KOK / "kutuphane")
            if m := re.match(r"^/dosya/([a-z0-9-]+)/(.+)$", yol):
                return self._dosya(PROJELER / m[1] / m[2], PROJELER / m[1])
            if yol == "/api/projeler":
                ps = [Proje(d.name) for d in sorted(PROJELER.glob("*"), key=lambda d: -d.stat().st_mtime)
                      if (d / "proje.json").exists()]
                return self._gonder(200, [proje_ozet(p) for p in ps])
            if m := re.match(r"^/api/proje/([a-z0-9-]+)$", yol):
                return self._gonder(200, proje_detay(Proje(m[1])))
            if m := re.match(r"^/api/proje/([a-z0-9-]+)/is$", yol):
                return self._gonder(200, is_durumu(m[1]))
            if yol == "/api/ayarlar":
                return self._gonder(200, ayarlar_oku())
            if yol == "/api/kutuphane":
                return self._gonder(200, kutuphane_ozet())
            if yol == "/api/ai33-kredi":
                return self._gonder(200, ai33_kredi())
            if yol == "/api/genaipro-kredi":
                return self._gonder(200, genaipro_kredi())
            self._gonder(404, {"hata": "yok"})
        except SystemExit as e:
            self._gonder(400, {"hata": str(e)})
        except Exception as e:
            self._gonder(500, {"hata": f"{type(e).__name__}: {e}"})

    def do_POST(self):
        yol = unquote(urlparse(self.path).path)
        try:
            v = self._govde()
            if yol == "/api/proje":
                if v.get("mod") == "metin":                 # Metin ver: metin aynen kalır, ilk aşama hazırlık
                    from asamalar import hazirlik
                    p = hazirlik.proje_ac(v["baslik"], v["metin"], v.get("sinir", "otomatik"), v.get("slug") or None)
                else:
                    p = Proje.yeni(v["konu"].strip(), v.get("slug") or None)
                return self._gonder(200, proje_ozet(p))
            if yol == "/api/metin-oku":                     # yüklenen .txt/.docx → düz metin (önizleme için)
                import base64
                from asamalar import hazirlik
                return self._gonder(200, {"metin": hazirlik.dosyadan_metin(v["ad"], base64.b64decode(v["icerik"]))})
            if yol == "/api/ayarlar":
                ayarlar_yaz(v); return self._gonder(200, ayarlar_oku())
            if yol == "/api/ses-dene":
                return self._gonder(200, {"mp3": ses_dene(v.get("metin") or "Bu bir ses denemesidir.")})
            m = re.match(r"^/api/proje/([a-z0-9-]+)/(devam|onayla|geri|sec|metin|disa_aktar)$", yol)
            if not m:
                return self._gonder(404, {"hata": "yok"})
            slug, eylem = m[1], m[2]
            p = Proje(slug)
            if is_durumu(slug)["calisiyor"]:
                return self._gonder(409, {"hata": "Çalışan iş bitmeden işlem yapılamaz"})
            if eylem == "devam":
                is_baslat(slug, "devam")
            elif eylem == "onayla":
                p.onayla()
            elif eylem == "disa_aktar":
                if p.durum != "bitti":
                    raise ValueError("Dışa aktarma için final onaylanmış olmalı")
                import disa_aktar
                disa_aktar.disa_aktar(p, zorla=bool(v.get("yeniden")))
            elif eylem == "geri":
                p.geri(v["asama"])
            elif eylem == "sec":
                if p.asama != "gorsel":
                    raise ValueError("Seçim yalnızca görsel aşamasında değiştirilebilir")
                from asamalar import gorsel
                gorsel.sec(p, v["yuva"], v["kod"])
            elif eylem == "metin":
                if p.asama not in ("senaryo", "hazirlik"):
                    raise ValueError("Metin yalnızca hazırlık ya da senaryo aşamasında düzenlenebilir")
                s = _json(p.yol("senaryo.json"))
                for sh in s["sahneler"]:
                    if sh["id"] == v["sahne"]:
                        sh["metin"] = v["metin"]
                p.yol("senaryo.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), "utf-8")
                if p.mod == "metin":                     # kullanıcının kendi değişikliği: kaynak metin de güncellenir
                    from asamalar import hazirlik
                    hazirlik.kaynak_guncelle(p, s, f"panel, {v['sahne']}")
                if p.durum == "onay_bekliyor":           # metin değişti: aşama yeniden çalıştırılmalı
                    p.geri(p.asama)
            return self._gonder(200, proje_detay(Proje(slug)))
        except (SystemExit, ValueError, KeyError) as e:
            self._gonder(400, {"hata": str(e)})
        except Exception as e:
            self._gonder(500, {"hata": f"{type(e).__name__}: {e}"})


def main():
    adres = f"http://127.0.0.1:{PORT}"
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Isleyici)
    except OSError:                                  # port dolu: panel zaten çalışıyor, ikinci kopya başlatma
        print(f"Panel zaten çalışıyor: {adres}")
        if "--tarayici-yok" not in sys.argv:
            webbrowser.open(adres)
        return
    print(f"Panel çalışıyor: {adres}  (kapatmak için bu pencereyi kapatın)")
    if "--tarayici-yok" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(adres)).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
