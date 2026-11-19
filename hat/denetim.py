"""Görsel seçimi, künye ve önizleme denetimi araçları (alt ajan akışı; CLAUDE.md → "Denetim akışı").

V3–V8'de geçici klasörde her video için kopyalanıp uyarlanan betiklerin kalıcı hali (2026-11-10). Hepsi proje adını
(slug) alır; çıktılar `projeler/<slug>/denetim/` altına yazılır. Ajan brifingleri `hat/denetim_brifing/` altındadır;
videoya özel konu ve kabul listesi `projeler/<slug>/denetim/konu.md`'dedir (brifingler onu okutur).

  python hat/denetim.py secim-girdi <slug> [--grup 8] [--yuvalar s001.0,s002.1]   # 1. tur seçici girdileri
  python hat/denetim.py secim-uygula <slug> <desen> [--yaz]                        # kod ("2", "1c") ile seçim
  python hat/denetim.py hedef-uygula <slug> <desen> [--yaz]                        # dosya başlığıyla seçim (Commons turu)
  python hat/denetim.py commons-girdi <slug> <null.json> [--grup 6]                # boş yuvalar → Commons turu girdisi
  python hat/denetim.py ara "<sorgu>" <klasör>                                     # Commons arama + numaralı kontak sayfası
  python hat/denetim.py kunye-girdi <slug> [--grup 2]                              # Commons künye bilgisi + plan süreleri
  python hat/denetim.py kunye-uygula <slug> <desen> [--yaz]                        # künye ajanı sonuçları → senaryo
  python hat/denetim.py plan-tablo <slug> [--grup 4] [--tur a]                     # önizleme planları + kareler + denetçi klasörleri
  python hat/denetim.py bulgular <slug> [--tur a]                                  # denetçi bulgularının özeti
  python hat/denetim.py ritim-duzelt <slug> [--en-az 1.65] [--yaz]                 # kısa planlar için ipucu kaydırma
  python hat/denetim.py kenar <slug> [yuvalar]                                     # seçili fotoğraflarda düz kenar şeridi ölçümü
  python hat/denetim.py bak <slug> <yuva,…>                                        # yuvanın okunan metni + seçili görsel
  python hat/denetim.py ornek-kareler <slug> [--tip harita,grafik] [--oran 0.5,0.97]  # medyasız sahnelerin kareleri (önizlemeden ÖNCE)
  python hat/denetim.py iddia-girdi <slug> [--grup 30] [--hepsi]                  # Konu ver: olgu denetçisi girdileri (iddia.md)
  python hat/denetim.py iddia-uygula <slug> "sonuc_*.json" [--yaz]                # olgu denetçisi sonuçları → iddialar.json
  python hat/denetim.py elestiri-girdi <slug>                                      # senaryo eleştirmeni girdisi (elestirmen.md)
  python hat/denetim.py elestiri-ozet <slug>                                       # eleştirmen bulgularının özeti
"""
import argparse, glob, io, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HAT = Path(__file__).resolve().parent
KOK = HAT.parent
sys.path.insert(0, str(HAT))
os.environ.setdefault("HAT_COZUNURLUK", "960x540")     # motor.* önizleme çözünürlüğünde (plan tablosu önizlemeden)
os.chdir(KOK)


def _proje(slug):
    from proje import Proje
    return Proje(slug)


def _yukle(p, ad):
    return json.loads(p.yol(ad).read_text("utf-8"))


def _klasor(p, *alt):
    d = p.yol("denetim", *alt)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sade(w):
    return re.sub(r"[^\w]", "", w.lower().replace("’", "'"))


def _ipucu_konum(ws, ipucu):
    """Senaryo kelimelerinde ipucunun (önek eşleşir, "kelime#n" n'inci geçiş) indeksi."""
    if not ipucu:
        return None
    n = 1
    if "#" in ipucu:
        ipucu, n = ipucu.split("#"); n = int(n)
    hedef = [_sade(x) for x in ipucu.split()]
    say = 0
    for i in range(len(ws)):
        if all(i + k < len(ws) and _sade(ws[i + k]).startswith(h) for k, h in enumerate(hedef)):
            say += 1
            if say == n:
                return i
    return None


def _okunan(sh):
    """{medya indeksi: o medya ekrandayken okunan metin} (ipucu kelimelerine göre)."""
    ws = sh.get("metin", "").split()
    md = sh.get("medya") or []
    konum = [_ipucu_konum(ws, m.get("ipucu")) for m in md]
    if md and konum[0] is None:
        konum[0] = 0
    sonuc = {}
    for j in range(len(md)):
        b = konum[j] if konum[j] is not None else 0
        e = next((k for k in konum[j + 1:] if k is not None), len(ws))
        sonuc[j] = " ".join(ws[b:e]) or sh.get("metin", "")
    return sonuc


def _bol(satirlar, grup, sahne_siniri=True):
    """Listeyi grup sayısına böler; mümkünse aynı sahnenin yuvaları aynı grupta kalır."""
    boy = -(-len(satirlar) // max(1, grup))
    parcalar, i = [], 0
    while i < len(satirlar):
        j = min(len(satirlar), i + boy)
        while sahne_siniri and 0 < j < len(satirlar) and \
                satirlar[j]["yuva"].split(".")[0] == satirlar[j - 1]["yuva"].split(".")[0]:
            j += 1
        parcalar.append(satirlar[i:j]); i = j
    return parcalar


def _secim_ozeti_yaz(p, secim, A=None):
    from asamalar import gorsel
    import on_indir
    p.yol("secim.json").write_text(json.dumps(secim, ensure_ascii=False, indent=1), "utf-8")
    gorsel.secim_ozeti(p, _yukle(p, "senaryo.json"), A or _yukle(p, "adaylar.json"), secim)
    on_indir.baslat(p)
    print("secim.json + secim_ozet.jpg yazıldı, ön indirme başlatıldı")


# ---------------------------------------------------------------- seçim
def secim_girdi(a):
    p = _proje(a.slug)
    S, A = _yukle(p, "senaryo.json"), _yukle(p, "adaylar.json")
    sadece = set(a.yuvalar.split(",")) if a.yuvalar else None
    satirlar = []
    for sh in S["sahneler"]:
        ok = _okunan(sh)
        for j, m in enumerate(sh.get("medya") or []):
            y = f"{sh['id']}.{j}"
            if m.get("atla") or y not in A or (sadece and y not in sadece):
                continue
            r = {"yuva": y, "tip": sh.get("tip"), "tur": m.get("tur"), "sorgu": m.get("sorgu"), "okunan": ok[j],
                 "sahne_metni": sh.get("metin", ""), "aday_sayfasi": str(p.yol("adaylar", f"{y}.jpg"))}
            for alan in ("etiket", "kunye"):
                if m.get(alan):
                    r[alan] = m[alan]
            for alan in ("tarih", "isim", "unvan", "satir1", "satir2", "buyuk", "altbant"):
                if sh.get(alan):
                    r[alan] = sh[alan]
            r["adaylar"] = [{"no": n, "kaynak": x.get("kaynak"), "baslik": x.get("baslik"), "yil": x.get("yil"),
                             "yazar": x.get("yazar"), "aciklama": (x.get("aciklama") or "")[:300]}
                            for n, x in enumerate(A[y])]
            satirlar.append(r)
    d = _klasor(p, "secim")
    # adaysız yuva seçiciye gitmez: doğrudan Commons turuna (commons-girdi <slug> denetim/secim/adaysiz.json)
    adaysiz = [{"yuva": r["yuva"], "neden": "hattın aramasında hiç aday yok", "yeni_sorgu": None} for r in satirlar
               if not r["adaylar"]]
    satirlar = [r for r in satirlar if r["adaylar"]]
    (d / "adaysiz.json").write_text(json.dumps(adaysiz, ensure_ascii=False, indent=1), "utf-8")
    for i, parca in enumerate(_bol(satirlar, a.grup), 1):
        (d / f"girdi_{i}.json").write_text(json.dumps(parca, ensure_ascii=False, indent=1), "utf-8")
        print(f"{d / f'girdi_{i}.json'}: {len(parca)} yuva  {parca[0]['yuva']}–{parca[-1]['yuva']}")
    print("toplam", len(satirlar), "| aday sayfası yok:", [r["yuva"] for r in satirlar if not Path(r["aday_sayfasi"]).exists()],
          f"| adaysız {len(adaysiz)} → {d / 'adaysiz.json'}:", [x["yuva"] for x in adaysiz])


def secim_uygula(a):
    """Seçici ajan sonuçları [{yuva, kod, neden, yeni_sorgu}] → secim.json. null kalanlar denetim/secim/null.json."""
    from asamalar.gorsel import HARF
    p = _proje(a.slug)
    A, secim = _yukle(p, "adaylar.json"), _yukle(p, "secim.json")
    nul, say, hata = [], 0, []
    for f in sorted(glob.glob(str(p.yol("denetim", "secim") / a.desen))):
        for r in json.loads(Path(f).read_text("utf-8")):
            y, kod = r["yuva"], r.get("kod")
            if kod in (None, "", "null"):
                nul.append({"yuva": y, "neden": r.get("neden"), "yeni_sorgu": r.get("yeni_sorgu")}); continue
            kod = str(kod); n = int(kod.rstrip(HARF)); harf = kod[len(str(n)):] or "a"
            if y not in A or n >= len(A[y]):
                hata.append((y, kod)); continue
            x, k = A[y][n], HARF.index(harf)
            secim[y] = dict(aday=n, kare=k)
            if x.get("kareler") and x["kareler"][0][0] is not None:
                secim[y]["bas"] = x["kareler"][min(k, len(x["kareler"]) - 1)][0]
            say += 1
    print(f"seçilen {say}, null {len(nul)}, hatalı {hata}")
    for x in nul:
        print(f"  {x['yuva']}: {x.get('yeni_sorgu')}")
    (_klasor(p, "secim") / "null.json").write_text(json.dumps(nul, ensure_ascii=False, indent=1), "utf-8")
    if a.yaz:
        _secim_ozeti_yaz(p, secim, A)


def commons_girdi(a):
    """Seçicinin null bıraktığı yuvalar → Commons'ta doğrudan arama turu girdisi (brifing: secici_commons.md)."""
    p = _proje(a.slug)
    S, A, secim = _yukle(p, "senaryo.json"), _yukle(p, "adaylar.json"), _yukle(p, "secim.json")
    nul = {x["yuva"]: x for x in json.loads(Path(a.null).read_text("utf-8"))}
    sira = [sh["id"] for sh in S["sahneler"]]; SH = {sh["id"]: sh for sh in S["sahneler"]}

    def baslik(y):
        return A[y][secim[y]["aday"]]["baslik"] if y in secim and y in A and secim[y]["aday"] < len(A[y]) else None
    satirlar = []
    for y, x in nul.items():
        sid, j = y.split("."); k = sira.index(sid); sh = SH[sid]; m = sh["medya"][int(j)]
        komsu = [b for s2 in sira[max(0, k - 2):k + 3] for i2, m2 in enumerate(SH[s2].get("medya") or [])
                 if f"{s2}.{i2}" != y and not m2.get("atla") and (b := baslik(f"{s2}.{i2}"))]
        r = {"yuva": y, "tip": sh["tip"], "tur": m.get("tur"), "okunan": _okunan(sh)[int(j)],
             "sahne_metni": sh.get("metin"), "denenen_sorgu": m.get("sorgu"), "eski_gorsel": baslik(y),
             "red_nedeni": x.get("neden") or x.get("sorun"), "onerilen_sorgu": x.get("yeni_sorgu"), "komsu_secimler": komsu}
        for alan in ("tarih", "isim", "unvan", "satir1", "satir2", "buyuk"):
            if sh.get(alan):
                r[alan] = sh[alan]
        satirlar.append(r)
    satirlar.sort(key=lambda r: (sira.index(r["yuva"].split(".")[0]), int(r["yuva"].split(".")[1])))
    d = _klasor(p, "commons")
    for i, parca in enumerate(_bol(satirlar, a.grup, sahne_siniri=False), 1):
        (d / f"girdi_{i}.json").write_text(json.dumps(parca, ensure_ascii=False, indent=1), "utf-8")
        print(f"{d / f'girdi_{i}.json'}: {len(parca)} yuva  {parca[0]['yuva']}–{parca[-1]['yuva']}")


def hedef_uygula(a):
    """Commons turu sonuçları [{yuva, sorgu, hedef, kunye, oneri}]: --senaryo ile sorgu/künye/atla senaryoya yazılır
    (sonra `vid.py geri <slug> gorsel` + `devam` ile yeniden aranır); aramadan sonra --secim ile hedef dosya başlıkla
    aday listesinde bulunup seçilir."""
    import unicodedata
    p = _proje(a.slug)
    norm = lambda s: re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", (s or "").removeprefix("File:")).lower())
    R = []
    for f in sorted(glob.glob(str(p.yol("denetim", "commons") / a.desen))):
        R += json.loads(Path(f).read_text("utf-8"))
    S = _yukle(p, "senaryo.json"); SH = {sh["id"]: sh for sh in S["sahneler"]}

    def var_mi(y):                     # sahnesi silinmiş ya da türü değişip medyasız kalmış yuvanın eski sonucu (2026-11-18)
        sid, _, j = y.partition(".")
        return sid in SH and j.isdigit() and int(j) < len(SH[sid].get("medya") or [])
    eski = [r["yuva"] for r in R if not var_mi(r["yuva"])]
    if eski:
        print("  artık medyası olmayan yuvalar atlandı:", eski)
    R = [r for r in R if var_mi(r["yuva"])]
    hedefler = {}
    for r in R:
        if r.get("sorgu") and r.get("hedef"):
            hedefler.setdefault(norm(r["hedef"]), []).append(r["yuva"])
    tekrar = {h: ys for h, ys in hedefler.items() if len(ys) > 1}
    if tekrar:
        print("! aynı dosya birden çok yuvada:", list(tekrar.values()))
    if a.asama == "senaryo":
        for r in R:
            sid, j = r["yuva"].split("."); m = SH[sid]["medya"][int(j)]
            if r.get("oneri") == "atla" or (not r.get("sorgu") and r.get("oneri") != "koru"):
                m["atla"] = True; print(r["yuva"], "atla"); continue
            if not r.get("sorgu"):
                print(r["yuva"], "korundu"); continue
            m["sorgu"] = r["sorgu"]; m.pop("atla", None)
            if r.get("kunye"):
                m["kunye"] = r["kunye"]
            else:
                m.pop("kunye", None)
        if a.yaz:
            shutil.copy(p.yol("senaryo.json"), p.yol(f"senaryo.onceki_commons_{time.strftime('%m%d_%H%M')}.json"))
            p.yol("senaryo.json").write_text(json.dumps(S, ensure_ascii=False, indent=1), "utf-8")
            print("senaryo.json yazıldı → vid.py geri <slug> gorsel ; vid.py devam <slug>")
        return
    A, secim = _yukle(p, "adaylar.json"), _yukle(p, "secim.json")
    bul, yok = 0, []
    for r in R:
        y = r["yuva"]; sid, j = y.split(".")
        if SH[sid]["medya"][int(j)].get("atla") or not r.get("sorgu"):
            continue
        n = next((k for k, x in enumerate(A.get(y, [])) if norm(x.get("baslik")) == norm(r["hedef"])), None)
        if n is None:
            yok.append((y, r["hedef"], [x.get("baslik") for x in A.get(y, [])[:3]])); continue
        secim[y] = dict(aday=n, kare=0); bul += 1
    print("eşleşen", bul, "| bulunamayan", len(yok))
    for x in yok:
        print("  ", x)
    eksik = [f"{sh['id']}.{k}" for sh in S["sahneler"] for k, m in enumerate(sh.get("medya") or [])
             if not m.get("atla") and f"{sh['id']}.{k}" not in secim]
    print("seçimi olmayan yuva:", eksik)
    if a.yaz:
        _secim_ozeti_yaz(p, secim, A)


def ara(a):
    """Hattın Commons aramasıyla (hız sınırlı, sorgu varyantları dahil) arar; numaralı kontak sayfası yapar."""
    from kaynaklar import commons
    from kaynaklar.ag import al
    from PIL import Image, ImageDraw, ImageFont
    klasor = Path(a.klasor); klasor.mkdir(parents=True, exist_ok=True)
    sonuc = commons.ara(a.sorgu, "foto", adet=12)
    if not sonuc:
        print("SONUÇ YOK"); return
    W, H = 300, 220
    sayfa = Image.new("RGB", (W * 4, (H + 30) * ((len(sonuc) + 3) // 4)), (25, 25, 25))
    d = ImageDraw.Draw(sayfa)
    try:
        f = ImageFont.truetype("arial.ttf", 18)
    except Exception:
        f = ImageFont.load_default()
    for i, x in enumerate(sonuc):
        px, py = (i % 4) * W, (i // 4) * (H + 30)
        try:
            im = Image.open(io.BytesIO(al(x["onizleme"], deneme=4).content)).convert("RGB")
            im.thumbnail((W - 6, H - 6)); sayfa.paste(im, (px + 3, py + 30))
        except Exception as e:
            d.text((px + 5, py + 60), f"önizleme yok: {e}"[:40], fill=(255, 80, 80), font=f)
        d.text((px + 5, py + 5), str(i), fill=(255, 220, 0), font=f)
        print(f"[{i}] {x['baslik']} | {x.get('genislik')}x{x.get('yukseklik')} | {x.get('lisans')} | {x.get('yazar', '')[:50]}\n"
              f"     {x.get('aciklama', '')[:220]}")
    yol = klasor / (re.sub(r"[^\w]+", "_", a.sorgu)[:60] + ".jpg")
    sayfa.save(yol, quality=85)
    print("SAYFA:", yol)


# ---------------------------------------------------------------- künye
def kunye_girdi(a):
    """Künyesiz seçili görseller için Commons extmetadata (50'lik toplu istek) + o görsel ekrandayken okunan metin + plan
    süresi (künye plakası kısa planda çıkmaz) → denetim/kunye/girdi_<n>.json. Brifing: denetim_brifing/kunye.md."""
    import requests
    from kaynaklar.ag import UA
    from motor import zaman
    import ayarlar as AY
    p = _proje(a.slug)
    S, A, secim = _yukle(p, "senaryo.json"), _yukle(p, "adaylar.json"), _yukle(p, "secim.json")
    temiz = lambda x: re.sub(r"\s+", " ", re.sub("<[^>]+>", "", x or "")).strip()
    og, _ = zaman.zaman_cizelgesi(p, S)
    sure = {}
    for o in og:
        sh = o["sahne"]
        if sh["tip"] == "arsiv":
            for pl in o.get("planlar", []):
                sure.setdefault(f"{sh['id']}.{pl['i']}", []).append(pl["sure"])
        else:
            for i in range(len(sh.get("medya") or [])):
                sure.setdefault(f"{sh['id']}.{i}", []).append(o["sure"])
    satir, commons = [], {}
    for sh in S["sahneler"]:
        ok = _okunan(sh)
        for i, m in enumerate(sh.get("medya") or []):
            y = f"{sh['id']}.{i}"
            if m.get("atla") or (m.get("kunye") and not a.hepsi) or y not in secim or y not in A:
                continue
            c = A[y][secim[y]["aday"]]
            sl = sure.get(y, [0])
            klip = m.get("tur") == "klip"
            r = dict(yuva=y, tip=sh["tip"], tur=m.get("tur"), soylenen=ok[i], metin=sh.get("metin", "")[:300],
                     etiket=m.get("etiket"), tarih=sh.get("tarih"), sorgu=m.get("sorgu"), baslik=c.get("baslik"),
                     sayfa=c.get("sayfa"), kaynak=c.get("kaynak"), aciklama=temiz(c.get("aciklama"))[:400],
                     yil=c.get("yil"), yazar=c.get("yazar"), sure=round(sum(sl), 1),
                     kunye_cikar=(sh["tip"] != "arsiv") or any(
                         x >= (AY.KUNYE_EN_KISA_KLIP if klip else AY.KUNYE_EN_KISA) for x in sl))
            if c.get("kaynak") == "commons" and c.get("sayfa"):
                import urllib.parse
                t = urllib.parse.unquote(c["sayfa"].split("/wiki/")[1]).replace("_", " ")
                commons.setdefault(t, []).append(r)
            satir.append(r)
    basliklar = list(commons)
    for k in range(0, len(basliklar), 50):
        parca = basliklar[k:k + 50]
        for _ in range(5):
            j = requests.get("https://commons.wikimedia.org/w/api.php", headers={"User-Agent": UA}, timeout=60,
                             params=dict(action="query", titles="|".join(parca), prop="imageinfo", iiprop="extmetadata",
                                         format="json", formatversion=2)).json()
            if "query" in j:
                break
            time.sleep(10)
        norm = {n["to"]: n["from"] for n in j["query"].get("normalized", [])}
        for pg in j["query"]["pages"]:
            em = (pg.get("imageinfo") or [{}])[0].get("extmetadata", {})
            g = lambda key: temiz(em.get(key, {}).get("value", ""))[:400]
            for r in commons.get(norm.get(pg["title"], pg["title"]), []):
                r.update(c_aciklama=g("ImageDescription"), c_tarih=g("DateTimeOriginal"), c_yazar=g("Artist"),
                         c_kredi=g("Credit")[:200], c_nesne=g("ObjectName"))
        time.sleep(1)
    d = _klasor(p, "kunye")
    for i, parca in enumerate(_bol(satir, a.grup), 1):
        (d / f"girdi_{i}.json").write_text(json.dumps(parca, ensure_ascii=False, indent=1), "utf-8")
        print(f"{d / f'girdi_{i}.json'}: {len(parca)} yuva  {parca[0]['yuva']}–{parca[-1]['yuva']}, "
              f"künye çıkabilir {sum(r['kunye_cikar'] for r in parca)}")


def kunye_uygula(a):
    """Künye ajanı sonuçları [{yuva, kunye|null, dayanak}] → senaryo.json (null olan yuvaya dokunulmaz)."""
    p = _proje(a.slug)
    S = _yukle(p, "senaryo.json"); SH = {sh["id"]: sh for sh in S["sahneler"]}
    say, uzun = 0, []
    for f in sorted(glob.glob(str(p.yol("denetim", "kunye") / a.desen))):
        for r in json.loads(Path(f).read_text("utf-8")):
            k = r.get("kunye")
            if not k:
                continue
            if len(k.get("baslik", "")) > 40 or len(k.get("alt", "")) > 48:
                uzun.append(r["yuva"])
            sid, i = r["yuva"].split(".")
            SH[sid]["medya"][int(i)]["kunye"] = k; say += 1
    print("künye", say, "| uzun:", uzun)
    if a.yaz:
        shutil.copy(p.yol("senaryo.json"), p.yol(f"senaryo.onceki_kunye_{time.strftime('%m%d_%H%M')}.json"))
        p.yol("senaryo.json").write_text(json.dumps(S, ensure_ascii=False, indent=1), "utf-8")
        print("senaryo.json yazıldı")


# ---------------------------------------------------------------- önizleme denetimi
YAZI = ("tarih", "altbant", "satirlar", "buyuk_yazi", "satir1", "satir2", "isim", "unvan", "buyuk", "alt", "baslik",
        "notlar", "cubuklar", "noktalar", "rota", "vurgu", "bolge", "oklar", "menzil", "ust", "etiket", "soz", "kim", "kaynak", "dipnot")


def plan_tablo(a):
    """Önizlemenin plan tablosu (söylenen kelimeler, görsel başlığı, künye, yazılar) + her planın karesi; denetçi başına
    klasör: denetim/tur_<t>/den<k>/ (tablo.txt + NNN.jpg 480×270). Brifing: denetim_brifing/denetci.md."""
    from concurrent.futures import ThreadPoolExecutor
    from motor import zaman
    from PIL import Image, ImageDraw, ImageFont
    p = _proje(a.slug)
    s, ad, sec = _yukle(p, "senaryo.json"), _yukle(p, "adaylar.json"), _yukle(p, "secim.json")
    og, top = zaman.zaman_cizelgesi(p, s)
    OUT = _klasor(p, f"tur_{a.tur}"); (OUT / "kare").mkdir(exist_ok=True)

    def sozler(o, b, e):
        pad = o.get("pad", 0)
        return " ".join(w["w"] for w in o["kelimeler"] if b <= pad + w["t"] < e)
    satirlar = []
    for o in og:
        sh = o["sahne"]
        if sh.get("tip") == "son":
            continue
        yazilar = {k: sh[k] for k in YAZI if k in sh}
        if sh["tip"] == "arsiv":
            for pl in o["planlar"]:
                m = sh["medya"][pl["i"]]; y = f"{sh['id']}.{pl['i']}"
                x = ad[y][sec[y]["aday"]] if y in sec and y in ad else {}
                satirlar.append(dict(bas=round(o["bas"] + pl["bas"], 2), sure=round(pl["sure"], 2), sahne=sh["id"],
                                     tip="arsiv", yuva=y, tur=m.get("tur"), gorsel=x.get("baslik"),
                                     aciklama=(x.get("aciklama") or "")[:200], kunye=m.get("kunye"), kirp=m.get("kirp"),
                                     duzen=m.get("duzen"), etiket=m.get("etiket"),
                                     soylenen=sozler(o, pl["bas"], pl["bas"] + pl["sure"]), yazilar=yazilar))
        else:
            med = []
            for i, m in enumerate(sh.get("medya") or []):
                y = f"{sh['id']}.{i}"
                x = ad[y][sec[y]["aday"]] if y in sec and y in ad else {}
                med.append(dict(yuva=y, gorsel=x.get("baslik"), etiket=m.get("etiket"), kunye=m.get("kunye"),
                                atla=m.get("atla")))
            satirlar.append(dict(bas=round(o["bas"], 2), sure=round(o["sure"], 2), sahne=sh["id"], tip=sh["tip"],
                                 medya=med, soylenen=sh.get("metin"), yazilar=yazilar))
    for n, r in enumerate(satirlar):
        r["no"] = n
    (OUT / "plan_tablo.json").write_text(json.dumps(satirlar, ensure_ascii=False, indent=1), "utf-8")
    video = p.yol(f"{a.video}.mp4")
    if not video.exists():
        raise SystemExit(f"{video} yok")

    def kare(r):
        t = r["bas"] + min(r["sure"] * 0.6, r["sure"] - 0.3) if r["sure"] > 0.6 else r["bas"] + r["sure"] / 2
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-q:v", "3",
                        str(OUT / "kare" / f"{r['no']:03d}.jpg")], check=False)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(kare, satirlar))
    n, g = len(satirlar), a.grup
    for i in range(g):
        b, e = i * n // g, (i + 1) * n // g
        D = OUT / f"den{i + 1}"; D.mkdir(exist_ok=True)
        sat = []
        for r in satirlar[b:e]:
            f = OUT / "kare" / f"{r['no']:03d}.jpg"
            if f.exists():
                im = Image.open(f).convert("RGB"); im.thumbnail((480, 270)); im.save(D / f"{r['no']:03d}.jpg", quality=85)
            dk = f"{int(r['bas'] // 60)}:{r['bas'] % 60:04.1f}"
            bas = f"#{r['no']:03d} {dk} +{r['sure']:.1f}s {r.get('yuva', r['sahne'])} [{r['tip']}{'/' + r['tur'] if r.get('tur') else ''}]"
            if r["tip"] == "arsiv":
                bas += f"\n   görsel: {r.get('gorsel')}"
                if r.get("aciklama"): bas += f"\n   açıklama: {r['aciklama'][:160]}"
                if r.get("kunye"): bas += f"\n   KÜNYE: {r['kunye']}"
                if r.get("kirp"): bas += f"\n   kırpma: {r['kirp']}"
                if r.get("duzen"): bas += f"\n   düzen: {r['duzen']}"
            else:
                bas += "\n   medya: " + "; ".join(
                    f"{m['yuva']}={m.get('gorsel')}" + (f" (etiket {m['etiket']})" if m.get('etiket') else "")
                    + (f" KÜNYE {m['kunye']}" if m.get('kunye') else "") for m in r.get("medya", []))
            if r.get("yazilar"): bas += f"\n   yazılar: {json.dumps(r['yazilar'], ensure_ascii=False)[:400]}"
            bas += f"\n   » {r.get('soylenen')}"
            sat.append(bas)
        (D / "tablo.txt").write_text("\n".join(sat), "utf-8")
        print(f"{D}: plan {b:03d}–{e - 1:03d}, {satirlar[b]['bas'] // 60:.0f}:{satirlar[b]['bas'] % 60:02.0f}–"
              f"{satirlar[e - 1]['bas'] // 60:.0f}:{satirlar[e - 1]['bas'] % 60:02.0f}")
    print(n, "plan,", f"{top:.0f} sn")


def bulgular(a):
    p = _proje(a.slug)
    toplam = 0
    for f in sorted(p.yol("denetim", f"tur_{a.tur}").glob("den*/bulgular.json")):
        for b in json.loads(f.read_text("utf-8")):
            toplam += 1
            print(f"{b.get('yuva', '?'):8} {b.get('zaman', ''):6} {b.get('kategori', '')} {str(b.get('ciddiyet', ''))[:3]} | "
                  f"{b.get('sorun', '')[:160]}\n      → {b.get('oneri', '')[:180]}")
    print("toplam", toplam)


# ---------------------------------------------------------------- ritim / kenar / bak
def ritim_duzelt(a):
    """Arşiv sahnelerinde ipucuları her plan en az --en-az sn kalacak şekilde asıl kelimeye en yakın kelimeye kaydırır;
    yer yoksa medya `atla` olur. Sonra `vid.py ritim <slug>` ile denetle."""
    from motor import zaman
    p = _proje(a.slug)
    s = _yukle(p, "senaryo.json")
    og, _ = zaman.zaman_cizelgesi(p, s)
    oge = {o["sahne"]["id"]: o for o in og}
    degis = []
    for sh in s["sahneler"]:
        if sh["tip"] != "arsiv" or sh["id"] not in oge:
            continue
        o = oge[sh["id"]]; pad = o.get("pad", 0); son = o["sure"]
        W = [(_sade(w["w"]), pad + w["t"]) for w in o["kelimeler"]]
        etkin = [i for i, m in enumerate(sh["medya"]) if not m.get("atla")]
        if len(etkin) < 2:
            continue

        def zamani(ip):
            k, n = (ip.split("#") + ["1"])[:2]; k = _sade(k); n = int(n)
            bul = [t for w, t in W if w.startswith(k)]
            return bul[n - 1] if len(bul) >= n else None
        bas, kalan = 0.0, etkin[1:]
        for sira, i in enumerate(kalan):
            m = sh["medya"][i]
            hedef = zamani(m["ipucu"]) if m.get("ipucu") else None
            alt, ust = bas + a.en_az, son - a.en_az * (len(kalan) - sira)
            if hedef is not None and alt <= hedef - 0.15 <= ust:
                bas = hedef - 0.15; continue
            aday = [(abs(t - (hedef if hedef is not None else (alt + ust) / 2)), j) for j, (w, t) in enumerate(W)
                    if alt <= t - 0.15 <= ust and len(w) >= 3]
            if not aday:
                m["atla"] = True; degis.append(f"{sh['id']}.{i}: atla (yer yok)"); continue
            _, j = min(aday); w, t = W[j]
            n = sum(1 for x, _ in W[:j + 1] if x.startswith(w))
            yeni = w + (f"#{n}" if n > 1 else "")
            degis.append(f"{sh['id']}.{i}: {m.get('ipucu')} → {yeni} ({t:.1f} sn / sahne {son:.1f})")
            m["ipucu"] = yeni; bas = t - 0.15
    print("\n".join(degis)); print(len(degis), "değişiklik")
    if a.yaz:
        shutil.copy(p.yol("senaryo.json"), p.yol(f"senaryo.onceki_ritim_{time.strftime('%m%d_%H%M')}.json"))
        p.yol("senaryo.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), "utf-8")
        print("senaryo.json yazıldı → vid.py ritim <slug>")


def kenar(a):
    """Seçili fotoğrafın (kırpılmış kopyası dahil) kenarlarında düz koyu/açık şerit oranı. Sığdırma bandı değil, kaynağın
    kendi tarama kenarıdır: ≥ %1 olanlar `kirp` adayıdır."""
    import numpy as np
    from PIL import Image
    from motor import zaman
    from asamalar import uretim
    import kutuphane as K
    p = _proje(a.slug)
    s = _yukle(p, "senaryo.json")
    og, _ = zaman.zaman_cizelgesi(p, s)
    cz = uretim.cozumle(p, s, og, onizleme=True)
    yuvalar = a.yuvalar.split(",") if a.yuvalar else [y for y, d in cz.items() if d.get("tur") == "foto"]

    def serit(g, eksen, ters):
        x = g if eksen == 1 else g.T
        x = x[:, ::-1] if ters else x
        # 2026-11-12: kirli beyaz kâğıt (≈ 200) ve beyaz kenarın önündeki koyu baskı kenarı da sayılır; aradaki ≤ %0,7
        # geçiş sütunları köprülenir. Eski eşik (< 35 / > 235, ilk bozuk sütunda dur) V10'daki altı bandın hiçbirini görmedi.
        D_ = x.shape[1]; son = 0
        for i in range(int(D_ * 0.14)):
            c = x[:, i]
            if (c.mean() > 175 and (c > 150).mean() > 0.85) or (c.mean() < 55 and (c < 90).mean() > 0.85):
                son = i + 1
            elif i - son > max(3, D_ * 0.007):
                break
        return son / D_
    for y in yuvalar:
        d = cz.get(y)
        if not d or d.get("tur") != "foto":
            continue
        yol = Path(d["yol"]) if Path(d["yol"]).is_absolute() else K.KOK / d["yol"]
        g = np.asarray(Image.open(yol).convert("L"), float)
        r = dict(sol=serit(g, 1, False), sag=serit(g, 1, True), ust=serit(g, 0, False), alt=serit(g, 0, True))
        if a.yuvalar or max(r.values()) >= 0.01:
            print(y, yol.name[:50], g.shape[::-1], {k: round(v, 3) for k, v in r.items()})


def bak(a):
    p = _proje(a.slug)
    S, A, sec = _yukle(p, "senaryo.json"), _yukle(p, "adaylar.json"), _yukle(p, "secim.json")
    SH = {sh["id"]: sh for sh in S["sahneler"]}
    for y in a.yuvalar.split(","):
        sid, j = y.split("."); sh = SH[sid]
        x = A[y][sec[y]["aday"]] if y in sec and y in A else {}
        print(f"{y} [{sh['tip']}] «{_okunan(sh)[int(j)]}»\n   → {x.get('baslik')} | {(x.get('aciklama') or '')[:120]}")


def ornek_kareler(a):
    """Medyasız çizilen sahnelerin (harita, grafik, çizelge, belge, alıntı, rakam/tez/başlık [arka plansız], kapanış
    kartı) kareleri — görsel seçimi beklemeden, önizlemeden ÖNCE bakılır (2026-11-11: V10'da haritalardaki etiket
    çakışması ve karadan geçen rota böyle yakalandı). Çıktı: denetim/ornek/<sahne>_<tip>_<oran>.jpg + sayfa_N.jpg
    (2×3, 960×540). Deniz rotası uyarıları da yazılır. Fotoğraflı sahnelerde fotoğraf çizilmez (cozum boş)."""
    import ayarlar as A
    A.cozunurluk_ayarla((1280, 720))
    from PIL import Image
    from motor import zaman, render, kaynakca
    from motor import sahneler as SS
    p = _proje(a.slug); S = _yukle(p, "senaryo.json")
    og, top = zaman.zaman_cizelgesi(p, S)
    tipler = set(a.tip.split(",")) if a.tip else {"harita", "grafik", "cizelge", "belge", "alinti", "rakam", "tez", "son",
                                                  "dosya", "baslik", "muhur", "secim"}
    sec = [o for o in og if o["sahne"]["tip"] in tipler and (not o["sahne"].get("medya") or o["sahne"]["tip"] == "alinti")]
    # bütün sahneler verilir: haritasız sahnelerin "zemin: harita" eşleşmesi de kurulsun (fotoğraf yuvası yok: cozum boş)
    har, uy = render.hazirla(p, [o for o in og if o["sahne"]["tip"] == "harita" or not o["sahne"].get("medya")], {})
    SS.CTX.update(dict(cozum={}, harita=har, dil=p.dil, kunye=kaynakca.kunye({}, p.dil)))
    d = _klasor(p, "ornek")
    for f in d.glob("*.jpg"):
        f.unlink()
    oranlar = [float(x) for x in a.oran.split(",")]
    yollar = []
    for i, o in enumerate(sec):
        sh = o["sahne"]
        for r in oranlar:
            im = render.kare(sec, i, max(0.0, o["sure"] * r - 0.01))
            y = d / f"{sh['id']}_{sh['tip']}_{int(r * 100):02d}.jpg"
            Image.fromarray(im).save(y, quality=88); yollar.append(y)
        print(f"{sh['id']} {sh['tip']} {o['sure']:.1f} sn")
    for k in range(0, len(yollar), 6):
        W = Image.new("RGB", (2 * 962, 3 * 542), (20, 20, 20))
        for j, y in enumerate(yollar[k:k + 6]):
            W.paste(Image.open(y).resize((960, 540)), ((j % 2) * 962, (j // 2) * 542))
        W.save(d / f"sayfa_{k // 6 + 1}.jpg", quality=88)
    print(f"{len(yollar)} kare, {(len(yollar) + 5) // 6} sayfa → {d}")
    for x in uy:
        print("⚠", x)


def otomatik(a):
    """Mekanik ön denetim (ipucu, yazım, tarih×künye, film, tekrar, ses, titreme) → denetim/otomatik.md. Önizleme
    üretilince kendiliğinden de çalışır; ayrıntı: hat/denetim_otomatik.py."""
    import denetim_otomatik as O
    p = _proje(a.slug)
    B = O.denetle(p, video=not a.video_yok, dosya=f"{a.video}.mp4")
    print(O.rapor(p, B, "otomatik" if a.video == "onizleme" else "otomatik_final"))
    for b in B:
        if b["ciddiyet"] != "dusuk" or a.hepsi:
            z = "" if b["zaman"] is None else f"{int(b['zaman'] // 60)}:{b['zaman'] % 60:04.1f} "
            print(f"  {b['ciddiyet']:6} {b['kod']:7} {z}{b['yer']}: {b['mesaj']}")


def temas(a):
    """Bütün planların temas sayfaları (ana oturumun kendi gözden geçirmesi için): plan-tablo'nun çektiği kareler
    5×4 dizilir → denetim/tur_<t>/temas_NN.jpg. Önce `plan-tablo <slug> --tur <t>` çalıştır."""
    from PIL import Image, ImageDraw
    from motor import sahneler as S
    p = _proje(a.slug)
    D = p.yol("denetim", f"tur_{a.tur}")
    pt = json.loads((D / "plan_tablo.json").read_text("utf-8"))
    gw, gh, n, sat = 384, 216, 5, 4
    f = S.font(S.SANS, 13)
    for s0 in range(0, len(pt), n * sat):
        grup = pt[s0:s0 + n * sat]
        im = Image.new("RGB", (gw * n, (gh + 20) * ((len(grup) + n - 1) // n)), (18, 18, 18))
        d = ImageDraw.Draw(im)
        for i, r in enumerate(grup):
            x, y = (i % n) * gw, (i // n) * (gh + 20)
            k = D / "kare" / f"{r['no']:03d}.jpg"
            if k.exists():
                im.paste(Image.open(k).convert("RGB").resize((gw, gh)), (x, y + 20))
            d.text((x + 4, y + 2), f"{r['no']:03d} {r.get('yuva', r['sahne'])} {int(r['bas'] // 60)}:{r['bas'] % 60:04.1f} "
                                   f"+{r['sure']:.1f}", fill=(255, 220, 120), font=f)
        c = D / f"temas_{s0 // (n * sat) + 1:02d}.jpg"; im.save(c, quality=84); print(c)


# ------------------------------------------------------------------ olgu denetimi (Konu ver iddia tablosu, 2026-11-17)
IDDIA_ALANLAR = ("iddia", "kaynak", "kaynak_baslik", "durum", "not_", "oneri")


def iddia_girdi(a):
    """Bekleyen (ya da --hepsi ile tüm) iddia satırlarını gruplara böler → denetim/iddia/girdi_N.json. Her satırda cümlenin
    öncesi/sonrası da verilir (bağlam). Ajan brifingi: denetim_brifing/iddia.md."""
    import iddia
    p = _proje(a.slug); S = _yukle(p, "senaryo.json")
    tablo, yeni, dusen = iddia.esitle(p, S)
    cumleler = {}
    from asamalar.hazirlik import cumleler as bol
    for sh in S["sahneler"]:
        cumleler[sh["id"]] = bol(sh.get("metin", ""))
    secilen = [x for x in tablo if a.hepsi or x.get("durum", "bekliyor") == "bekliyor"]
    d = _klasor(p, "iddia")
    for f in d.glob("girdi_*.json"):
        f.unlink()
    satirlar = []
    for x in secilen:
        cs = cumleler.get(x["sahne"], [])
        i = next((k for k, c in enumerate(cs) if c == x["cumle"]), None)
        satirlar.append(dict(id=x["id"], sahne=x["sahne"], cumle=x["cumle"], alintilar=x.get("alintilar", []),
                             once=" ".join(cs[max(0, i - 2):i]) if i is not None else "",
                             sonra=" ".join(cs[i + 1:i + 2]) if i is not None else ""))
    n = 0
    for n, k in enumerate(range(0, len(satirlar), a.grup), 1):
        (d / f"girdi_{n}.json").write_text(json.dumps(dict(konu=S.get("baslik"), dil=p.dil, satirlar=satirlar[k:k + a.grup]),
                                                      ensure_ascii=False, indent=1), "utf-8")
    print(f"iddialar.json eşitlendi ({len(tablo)} satır, {yeni} yeni, {dusen} düştü); {len(satirlar)} satır → {n} girdi "
          f"({d}\\girdi_N.json). Brifing: hat/denetim_brifing/iddia.md, çıktı sonuc_N.json")


def iddia_uygula(a):
    """Ajan sonuçlarını (denetim/iddia/<desen>) iddialar.json'a yazar. Yalnız IDDIA_ALANLAR; bilinmeyen id atlanır."""
    p = _proje(a.slug)
    yol = p.yol("iddialar.json"); veri = json.loads(yol.read_text("utf-8"))
    sat = {x["id"]: x for x in veri["iddialar"]}
    say, sorun = 0, []
    from iddia import DURUMLAR
    for f in sorted(p.yol("denetim", "iddia").glob(a.desen)):
        for r in json.loads(f.read_text("utf-8")):
            x = sat.get(r.get("id"))
            if not x:
                sorun.append(f"{f.name}: bilinmeyen id {r.get('id')}"); continue
            if r.get("durum") not in DURUMLAR or r.get("durum") == "bekliyor":
                sorun.append(f"{r['id']}: geçersiz durum {r.get('durum')!r}"); continue
            if r["durum"] == "dogru" and not str(r.get("kaynak", "")).startswith("http"):
                sorun.append(f"{r['id']}: 'dogru' ama kaynak URL yok → supheli yazıldı")
                r["durum"] = "supheli"
            x.update({k: r[k] for k in IDDIA_ALANLAR if k in r}); say += 1
    for s_ in sorun:
        print("!", s_)
    sayim = {}
    for x in veri["iddialar"]:
        sayim[x.get("durum", "bekliyor")] = sayim.get(x.get("durum", "bekliyor"), 0) + 1
    print(f"{say} satır güncellendi · {sayim}")
    for x in veri["iddialar"]:
        if x.get("durum") in ("yanlis", "supheli", "dogrulanamadi"):
            print(f"  {x['durum']:13} {x['id']} {x['sahne']}: {x['cumle'][:90]}\n                {x.get('not_', '')}"
                  + (f"\n                öneri: {x['oneri']}" if x.get("oneri") else ""))
    if a.yaz:
        yol.write_text(json.dumps(veri, ensure_ascii=False, indent=1), "utf-8")
        print("iddialar.json yazıldı")
    else:
        print("(deneme; yazmak için --yaz)")


# ------------------------------------------------------------------ senaryo eleştirisi (2026-11-17)
def elestiri_girdi(a):
    """Bağımsız senaryo eleştirmeni ajanlarının girdisi → denetim/elestiri/girdi.md: numaralı cümleler (tahmini zaman
    damgasıyla, 175 kelime/dk), yapı alanı, stil ölçümleri, şablon denetimi, önceki videoların başlık ve yapıları.
    Brifing: denetim_brifing/elestirmen.md (iki mercek: izleyici, editör)."""
    import sablon
    from asamalar.hazirlik import cumleler as bol
    from proje import PROJELER
    p = _proje(a.slug); S = _yukle(p, "senaryo.json")
    sd = sablon.denetle(S, PROJELER, slug=p.slug)
    onceki = sablon.onceki_senaryolar(PROJELER, haric=p.slug)[-8:]
    satir, kelime, no = [], 0, 0
    for sh in S["sahneler"]:
        if not (sh.get("metin") or "").strip():
            continue
        satir.append(f"\n### {sh['id']} · {sh['tip']}" + (f" · ekranda: {sh.get('satir1', '')} {sh.get('satir2', '')}".rstrip()
                                                          if sh["tip"] in ("tez", "baslik") else ""))
        for c in bol(sh["metin"]):
            no += 1
            sn = kelime / 175 * 60
            satir.append(f"[{no}] ({int(sn // 60)}:{int(sn % 60):02d}) {c}")
            kelime += len(c.split())
    y = S.get("yapi") or {}
    import matematik
    from asamalar.hazirlik import tahmini_ogeler
    ogeler, toplam = tahmini_ogeler(S, p.dil)
    mat, _ = matematik.senaryo_denetimi(S, ogeler, toplam, p.dil)
    md = [f"# Eleştiri girdisi — {S.get('baslik', p.slug)}", "",
          f"- Kelime: {kelime} (≈{kelime / 175:.0f} dk, 175 kelime/dk) · cümle: {no}",
          f"- Yapı: kanca **{y.get('kanca')}** ({sablon.YAPI['kanca'].get(y.get('kanca'), '?')}) · iskelet **{y.get('iskelet')}**"
          f" ({sablon.YAPI['iskelet'].get(y.get('iskelet'), '?')}) · kapanış **{y.get('kapanis')}**",
          "", "## Şablon denetimi (otomatik)", *[f"- {x}" for x in sd["satirlar"]],
          "", "## Senaryo matematiği (otomatik, tahmini zaman; hedefler referans formülünden)",
          f"- Vuruş planı (yazarın beyanı, senaryo.json → vurus): `{json.dumps(S.get('vurus'), ensure_ascii=False)}`",
          *[f"- {x}" for x in mat],
          "", "## Önceki videolar (eskiden yeniye)", *[f"- {x[2].get('baslik')} — {x[2].get('yapi')}" for x in onceki],
          "", "## Senaryo (numaralı cümleler; parantezde tahmini zaman)", *satir]
    d = _klasor(p, "elestiri")
    (d / "girdi.md").write_text("\n".join(md), "utf-8")
    print(f"{no} cümle → {d / 'girdi.md'}. Brifing: hat/denetim_brifing/elestirmen.md (mercek: izleyici | editor), "
          f"çıktı sonuc_<mercek>.json; özet: denetim.py elestiri-ozet {p.slug}")


def elestiri_ozet(a):
    """Eleştirmen sonuçlarını (denetim/elestiri/sonuc_*.json) önceliğe göre birleştirir → denetim/elestiri/ozet.md."""
    p = _proje(a.slug); d = p.yol("denetim", "elestiri")
    hepsi = []
    for f in sorted(d.glob("sonuc_*.json")):
        for r in json.loads(f.read_text("utf-8")):
            hepsi.append(dict(r, mercek=f.stem.removeprefix("sonuc_")))
    sira = {"yuksek": 0, "orta": 1, "dusuk": 2}
    hepsi.sort(key=lambda r: (sira.get(r.get("oncelik"), 3), r.get("cumle") or 0))
    md = [f"# Eleştiri özeti — {p.slug}", "", f"{len(hepsi)} bulgu · "
          + " · ".join(f"{k} {sum(1 for r in hepsi if r.get('oncelik') == k)}" for k in sira), "",
          "| Öncelik | Mercek | Cümle | Tür | Sorun | Öneri |", "|---|---|---|---|---|---|"]
    for r in hepsi:
        md.append(f"| {r.get('oncelik')} | {r['mercek']} | {r.get('cumle', '')} | {r.get('tur', '')} | "
                  f"{str(r.get('sorun', '')).replace('|', '/')} | {str(r.get('oneri', '')).replace('|', '/')} |")
    (d / "ozet.md").write_text("\n".join(md), "utf-8")
    print("\n".join(md[:3]))
    for r in hepsi:
        if r.get("oncelik") == "yuksek":
            print(f"  [{r['mercek']}] {r.get('cumle', '')} {r.get('tur', '')}: {r.get('sorun', '')}")
    print(f"→ {d / 'ozet.md'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)
    k = alt.add_parser("secim-girdi"); k.add_argument("slug"); k.add_argument("--grup", type=int, default=8)
    k.add_argument("--yuvalar"); k.set_defaults(f=secim_girdi)
    k = alt.add_parser("secim-uygula"); k.add_argument("slug"); k.add_argument("desen"); k.add_argument("--yaz", action="store_true")
    k.set_defaults(f=secim_uygula)
    k = alt.add_parser("commons-girdi"); k.add_argument("slug"); k.add_argument("null"); k.add_argument("--grup", type=int, default=6)
    k.set_defaults(f=commons_girdi)
    k = alt.add_parser("hedef-uygula"); k.add_argument("slug"); k.add_argument("desen")
    k.add_argument("asama", choices=["senaryo", "secim"]); k.add_argument("--yaz", action="store_true"); k.set_defaults(f=hedef_uygula)
    k = alt.add_parser("ara"); k.add_argument("sorgu"); k.add_argument("klasor"); k.set_defaults(f=ara)
    k = alt.add_parser("kunye-girdi"); k.add_argument("slug"); k.add_argument("--grup", type=int, default=2)
    k.add_argument("--hepsi", action="store_true", help="künyesi olanları da al"); k.set_defaults(f=kunye_girdi)
    k = alt.add_parser("kunye-uygula"); k.add_argument("slug"); k.add_argument("desen"); k.add_argument("--yaz", action="store_true")
    k.set_defaults(f=kunye_uygula)
    k = alt.add_parser("plan-tablo"); k.add_argument("slug"); k.add_argument("--grup", type=int, default=4)
    k.add_argument("--tur", default="a"); k.add_argument("--video", choices=["onizleme", "final"], default="onizleme")
    k.set_defaults(f=plan_tablo)
    k = alt.add_parser("bulgular"); k.add_argument("slug"); k.add_argument("--tur", default="a"); k.set_defaults(f=bulgular)
    k = alt.add_parser("ritim-duzelt"); k.add_argument("slug"); k.add_argument("--en-az", type=float, default=1.65)
    k.add_argument("--yaz", action="store_true"); k.set_defaults(f=ritim_duzelt)
    k = alt.add_parser("kenar"); k.add_argument("slug"); k.add_argument("yuvalar", nargs="?"); k.set_defaults(f=kenar)
    k = alt.add_parser("bak"); k.add_argument("slug"); k.add_argument("yuvalar"); k.set_defaults(f=bak)
    k = alt.add_parser("otomatik"); k.add_argument("slug"); k.add_argument("--video-yok", action="store_true")
    k.add_argument("--hepsi", action="store_true"); k.add_argument("--video", choices=["onizleme", "final"], default="onizleme")
    k.set_defaults(f=otomatik)
    k = alt.add_parser("temas"); k.add_argument("slug"); k.add_argument("--tur", default="a"); k.set_defaults(f=temas)
    k = alt.add_parser("ornek-kareler"); k.add_argument("slug"); k.add_argument("--tip"); k.add_argument("--oran", default="0.5,0.97")
    k.set_defaults(f=ornek_kareler)
    k = alt.add_parser("iddia-girdi"); k.add_argument("slug"); k.add_argument("--grup", type=int, default=30)
    k.add_argument("--hepsi", action="store_true", help="kaynaklanmış satırları da yeniden denetlet"); k.set_defaults(f=iddia_girdi)
    k = alt.add_parser("iddia-uygula"); k.add_argument("slug"); k.add_argument("desen"); k.add_argument("--yaz", action="store_true")
    k.set_defaults(f=iddia_uygula)
    k = alt.add_parser("elestiri-girdi"); k.add_argument("slug"); k.set_defaults(f=elestiri_girdi)
    k = alt.add_parser("elestiri-ozet"); k.add_argument("slug"); k.set_defaults(f=elestiri_ozet)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a.f(a)


if __name__ == "__main__":
    main()
