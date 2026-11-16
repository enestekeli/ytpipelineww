"""Hattı başkasına verilecek temiz bir zip'e paketler (2026-11-12).

Pakete GİRER : hat/ (kod, fontlar, panel, brifingler), CLAUDE.md (genelleştirilmiş + kurulum bölümü), KURULUM.md,
               requirements.txt, stil_rehberi.md, stil_analizi.md, referans_notlari/*.md, referans_metinler (transkriptler;
               yt-dlp bilgi dosyaları sadeleştirilir), ayarlar_kullanici.json (efekt ayarları), araclar/realesrgan (yalnız
               x4plus modeli), kutuphane/muzik, kutuphane/film_katalog, kutuphane/haritalar/sinirlar.
Pakete GİRMEZ: projeler (videolar, senaryolar, sesler), indirilen görsel/klip kütüphanesi ve indeksi, harita mozaikleri
               (kendiliğinden iner), demo/arsiv/ses_deneme, günlükler, önbellekler, API anahtarları (zaten dosyada değil)
               ve KİŞİYE ÖZEL olanlar: bilgisayar yolları, Wikimedia User-Agent'ındaki iletişim adresi, SES KİMLİKLERİ
               (kullanıcı kararı 2026-11-12: kanalın sesi paylaşılmaz) ve yt-dlp bilgi dosyalarındaki indirme adresleri
               (içlerinde indirenin IP adresi var). Bunlar kopyada silinir ya da genelleştirilir.

Güvenlik ağı: kopyadaki her metin dosyası kullanıcı adı, ev klasörü yolu, e-posta, IP'li adres ve çalışan kurulumdan
okunan yasak dizeler (iletişim adresi, ses kimlikleri) için taranır; bir tane bile bulunursa zip YAZILMAZ. Yasak dizeler
bu dosyaya yazılmaz, çalışan kurulumun ayarlarından okunur. Çalışan kuruluma dokunmaz (yalnız geçici kopyayı değiştirir).

Kullanım: python hat/paketle.py <hedef.zip>
"""
import json, re, shutil, sys, tempfile, zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SABLON = KOK / "hat" / "paket"
AD = "video-hatti"

ATLA_KLASOR = {"__pycache__", "gecici", "paket"}
ATLA_UZANTI = {".log", ".err", ".pyc", ".kilit", ".tmp"}
IKILI = {".ttf", ".otf", ".onnx", ".mp3", ".jpg", ".jpeg", ".png", ".ico", ".exe", ".dll", ".bin", ".param", ".geojson"}
EPOSTA = re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}")
# Üçüncü tarafın kendi metinleri (font tasarımcılarının adresleri, başka kanalların transkript ve açıklamaları): genel
# e-posta ve "kullanıcı adı" taramasından muaftır (transkriptte aynı ad tarihî bir kişinin adı olarak geçebilir); yasak dizeler, ev klasörü
# yolu ve IP'li adres taraması bunlara da uygulanır.
UCUNCU_TARAF = ("hat/fontlar/", "araclar/realesrgan/", "referans_metinler/")
INFO_ALANLARI = ("id", "title", "fulltitle", "channel", "channel_url", "duration", "duration_string", "upload_date",
                 "view_count", "like_count", "webpage_url", "language")
ORNEK_SES = "21m00Tcm4TlvDq8ikWAM"      # ElevenLabs belgelerindeki herkese açık örnek kimlik (yer tutucu metinler için)


def yasak_dizeler():
    """Pakette hiçbir yerde geçmemesi gereken dizeler; çalışan kurulumdan okunur (bu dosyaya yazılmaz)."""
    y = set()
    m = re.search(r"\(([^()]*)\) python-requests", (KOK / "hat" / "kaynaklar" / "ag.py").read_text("utf-8"))
    if m:
        y.update(EPOSTA.findall(m.group(1)))
    metin = "\n".join(s for s in (KOK / "hat" / "ayarlar.py").read_text("utf-8").splitlines() if "SES" in s)
    if (KOK / "ayarlar_kullanici.json").exists():
        metin += (KOK / "ayarlar_kullanici.json").read_text("utf-8")
    y.update(re.findall(r"(?<![A-Za-z0-9])(?:elevenlabs_)?([A-Za-z0-9]{20})(?![A-Za-z0-9])", metin))
    return {x for x in y if x and x != ORNEK_SES}


def kopyala(kaynak, hedef, suz=None):
    """Klasörü önbellek/günlük/geçici dosyalar olmadan kopyalar; `suz(yol)` False dönerse dosya atlanır."""
    for f in sorted(kaynak.rglob("*")):
        g = f.relative_to(kaynak)
        if f.is_dir() or ATLA_KLASOR & set(g.parts[:-1]) or f.suffix.lower() in ATLA_UZANTI or f.name.endswith(".log.err"):
            continue
        if suz and not suz(f):
            continue
        (hedef / g).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, hedef / g)


def degis(yol, desen, yeni, kac=1):
    """Kopyadaki dosyada düzenli ifadeyi değiştirir; beklenen sayıda eşleşme yoksa durur (kod değişmişse sessizce
    atlamak kişisel bilgiyi pakette bırakırdı)."""
    t = yol.read_text("utf-8")
    t2, n = re.subn(desen, lambda m: yeni, t)
    if n != kac:
        raise SystemExit(f"! {yol.name}: “{desen[:50]}” {n} kez bulundu ({kac} bekleniyordu) — paketle.py'yi güncelle")
    yol.write_text(t2, "utf-8")


def hazirla(D, yasak):
    # ---- kod ve belgeler
    kopyala(KOK / "hat", D / "hat")
    for ad in ("CLAUDE.md", "stil_rehberi.md", "stil_analizi.md", "ayarlar_kullanici.json"):
        shutil.copy2(KOK / ad, D / ad)
    shutil.copytree(SABLON, D / "hat" / "paket")                       # paket şablonları (yeniden paketlenebilsin)
    for ad in ("KURULUM.md", "requirements.txt", "Panel.bat"):
        shutil.copy2(SABLON / ad, D / ad)
    kopyala(KOK / "referans_notlari", D / "referans_notlari", lambda f: f.suffix.lower() == ".md")
    # ---- referans transkriptleri (kullanıcı kararı 2026-11-12: pakete girer). yt-dlp bilgi dosyası sadeleştirilir:
    #      özgün dosyada her biçimin indirme adresi ve o adreste indirenin IP'si durur.
    if (KOK / "referans_metinler").exists():
        kopyala(KOK / "referans_metinler", D / "referans_metinler", lambda f: not f.name.endswith(".info.json"))
        for f in sorted((KOK / "referans_metinler").glob("*/*.info.json")):
            d = json.loads(f.read_text("utf-8"))
            h = D / "referans_metinler" / f.parent.name / f.name
            h.parent.mkdir(parents=True, exist_ok=True)
            h.write_text(json.dumps({k: d[k] for k in INFO_ALANLARI if k in d}, ensure_ascii=False, indent=1), "utf-8")
    # ---- araçlar ve kütüphanenin paylaşılabilir kısmı
    kopyala(KOK / "araclar" / "realesrgan", D / "araclar" / "realesrgan",
            lambda f: f.suffix.lower() in (".exe", ".dll", ".md") or f.name.startswith("realesrgan-x4plus."))
    kopyala(KOK / "kutuphane" / "muzik", D / "kutuphane" / "muzik")
    kopyala(KOK / "kutuphane" / "film_katalog", D / "kutuphane" / "film_katalog")
    kopyala(KOK / "kutuphane" / "haritalar" / "sinirlar", D / "kutuphane" / "haritalar" / "sinirlar")
    for bos, not_ in (("projeler", "Her video kendi klasöründe burada durur (python hat/vid.py yeni \"Konu\")."),
                      ("kutuphane/gorseller", "İndirilen fotoğraflar (kendiliğinden dolar)."),
                      ("kutuphane/klipler", "İndirilen film aralıkları (kendiliğinden dolar).")):
        (D / bos).mkdir(parents=True, exist_ok=True)
        (D / bos / "BENIOKU.txt").write_text(not_ + "\n", "utf-8")

    # ---- kişiye özel olanı genelleştir
    ev = r"C:\\" + r"Users\\[^\\`\"]+"          # iki parça: bu satırın kendisi taramaya takılmasın
    A = D / "hat" / "ayarlar.py"
    degis(A, r'DISA_AKTAR_KLASORU_DIL = \{"en": r"[^"]+",\s*\n\s*"de": r"[^"]+"\}',
          'DISA_AKTAR_KLASORU_DIL = {"en": str(Path.home() / "Videos" / "VideoHatti" / "EN"),\n'
          '                          "de": str(Path.home() / "Videos" / "VideoHatti" / "DE")}')
    # ses kimlikleri: sözlükler boş başlar; kullanıcı kendi sesini panelden girer
    degis(A, r"(?m)^AI33_SES_DIL = \{[^}\n]*\}.*$", "AI33_SES_DIL = {}                # dil → ses kimliği (önekli: elevenlabs_<id>); panelden girilir")
    degis(A, r"(?m)^GENAIPRO_SES_DIL = \{[^}\n]*\}.*$", "GENAIPRO_SES_DIL = {}            # dil → öneksiz ElevenLabs ses kimliği; panelden girilir")
    degis(D / "hat" / "kaynaklar" / "ag.py", r'UA = "tarih-video-hatti/1\.0 \([^"]*\) python-requests"',
          'def _iletisim():\n'
          '    """Wikimedia User-Agent politikası iletişim bilgisi ister: ayarlar_kullanici.json → "ILETISIM" (e-posta ya da\n'
          '    kanal adresi). Yoksa UA iletişimsiz gider ve istekler daha sık 429 alır."""\n'
          '    try:\n'
          '        import json\n'
          '        from pathlib import Path\n'
          '        d = json.loads((Path(__file__).resolve().parents[2] / "ayarlar_kullanici.json").read_text("utf-8"))\n'
          '        return str(d.get("ILETISIM") or "").strip()\n'
          '    except Exception:\n'
          '        return ""\n\n\n'
          'UA = "tarih-video-hatti/1.0 (kisisel, ticari olmayan proje" + (f"; {_iletisim()}" if _iletisim() else "") + ") python-requests"')
    degis(D / "hat" / "denetim_brifing" / "secici_commons.md", "`" + ev + r"\\[^`]*python\.exe ", "`python ")
    (D / ".claude").mkdir()
    (D / ".claude" / "launch.json").write_text(json.dumps({"version": "0.0.1", "configurations": [
        {"name": "arsiv-masasi", "runtimeExecutable": "python", "runtimeArgs": ["hat/panel/sunucu.py", "--tarayici-yok"],
         "port": 8765}]}, indent=2), "utf-8")
    C = D / "CLAUDE.md"
    degis(C, r"Python: `" + ev + r"[^`]*` \(Windows uygulama takma adı `python` çalışmaz\)\.",
          "Python: kurulumda bulunan yorumlayıcı (tam yolunu kurulumda buraya yaz; Windows uygulama takma adı `python` "
          "çalışmıyorsa her komutta tam yolu kullan).")
    degis(C, r"Konum: `C:\\dev\\video-hatti` \(", "Konum: önerilen `C:\\dev\\video-hatti` (")
    degis(C, r"İngilizce `" + ev + r"[^`]*`, Almanca `[^`]*`\)",
          "varsayılan `Videos\\VideoHatti\\EN` ve `…\\DE`; kurulumda kullanıcının seçtiği klasör `ayarlar_kullanici.json`'a yazılır)")
    degis(C, r"GenAIPro ses kimliği\s+`GENAIPRO_SES_DIL` \([^)]*\), ai33 ses kimliği `AI33_SES_DIL`\s+\([^)]*\)",
          "GenAIPro ses kimliği\n`GENAIPRO_SES_DIL`, ai33 ses kimliği `AI33_SES_DIL` (ikisi de boş gelir; her kanal kendi sesini panelden girer)")
    t = C.read_text("utf-8")
    i = t.index("## Komutlar")
    C.write_text(t[:i] + (SABLON / "CLAUDE_bas.md").read_text("utf-8") + t[i:].rstrip("\n") + "\n"
                 + (SABLON / "CLAUDE_son.md").read_text("utf-8"), "utf-8")
    # ayar dosyası: yalnız efekt/kodlama tercihleri kalsın; ses anahtarsız çalışan ücretsiz Edge ile başlar
    K = D / "ayarlar_kullanici.json"
    a = json.loads(K.read_text("utf-8"))
    for k in ("DISA_AKTAR_KLASORU", "DISA_AKTAR_KLASORU_DIL", "ILETISIM", "MUZIK_DOSYASI", "ELEVEN_SES_ID", "AI33_SES_ID",
              "AI33_SES_DIL", "GENAIPRO_SES_ID", "GENAIPRO_SES_DIL"):
        a.pop(k, None)
    a["SES_SAGLAYICI"] = "edge"
    K.write_text(json.dumps(a, ensure_ascii=False, indent=1), "utf-8")
    # kalan ses kimliği anmaları (yer tutucu metinler, hata iletilerindeki örnekler) → herkese açık örnek kimlik
    for f in sorted(D.rglob("*")):
        if f.is_file() and f.suffix.lower() not in IKILI and not f.relative_to(D).as_posix().startswith(UCUNCU_TARAF):
            try:
                t = f.read_text("utf-8")
            except UnicodeDecodeError:
                continue
            t2 = t
            for x in yasak:
                if "@" not in x:
                    t2 = t2.replace(x, ORNEK_SES)
            if t2 != t:
                f.write_text(t2, "utf-8")


def tara(D, yasak):
    """Kişisel bilgi taraması. Dönen: bulgu listesi (boş olmalı)."""
    kullanici = Path.home().name
    ev_yolu = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s`\"']+", re.I)
    ad = re.compile(r"(?<![A-Za-z])" + re.escape(kullanici) + r"(?![A-Za-z])", re.I)
    ipli = re.compile(r"[?&]ip=\d|ip%3D\d", re.I)
    bulgu = []
    for f in sorted(D.rglob("*")):
        if f.is_dir() or f.suffix.lower() in IKILI:
            continue
        g = f.relative_to(D).as_posix()
        try:
            t = f.read_text("utf-8")
        except UnicodeDecodeError:
            bulgu.append((g, "okunamayan dosya (ikili mi?)", ""))
            continue
        for x in yasak:
            if x in t:
                bulgu.append((g, "yasak dize (iletişim adresi / ses kimliği)", x[:4] + "…"))
        for etiket, d in (("ev klasörü yolu", ev_yolu), ("IP'li adres", ipli)):
            for m in d.finditer(t):
                bulgu.append((g, etiket, t[max(0, m.start() - 30):m.end() + 30].replace("\n", " ")))
        if not g.startswith(UCUNCU_TARAF):
            for m in ad.finditer(t):
                bulgu.append((g, "kullanıcı adı", t[max(0, m.start() - 30):m.end() + 30].replace("\n", " ")))
            for m in EPOSTA.finditer(t):
                bulgu.append((g, "e-posta", m.group(0)))
    return bulgu


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    hedef = Path(sys.argv[1]).resolve()
    yasak = yasak_dizeler()
    with tempfile.TemporaryDirectory() as td:
        D = Path(td) / AD
        D.mkdir()
        hazirla(D, yasak)
        bulgu = tara(D, yasak)
        if bulgu:
            for g, ad, parca in bulgu[:40]:
                print(f"  ! {g}: {ad}: {parca}")
            raise SystemExit(f"! {len(bulgu)} kişisel bilgi izi bulundu — zip yazılmadı")
        dosyalar = [f for f in sorted(D.rglob("*")) if f.is_file()]
        with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for f in dosyalar:
                z.write(f, Path(AD) / f.relative_to(D))
        boyut = sum(f.stat().st_size for f in dosyalar)
        ust = {}
        for f in dosyalar:
            k = f.relative_to(D).parts[0] if len(f.relative_to(D).parts) > 1 else "(kök)"
            ust[k] = ust.get(k, 0) + f.stat().st_size
        print(f"✔ {hedef}  —  {len(dosyalar)} dosya, {boyut / 1e6:.0f} MB (zip {hedef.stat().st_size / 1e6:.0f} MB); "
              f"kişisel bilgi taraması temiz ({len(yasak)} yasak dize arandı)")
        for k, v in sorted(ust.items(), key=lambda x: -x[1]):
            print(f"   {v / 1e6:7.1f} MB  {k}")


if __name__ == "__main__":
    main()
