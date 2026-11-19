# Aşama 3-4: seçilen medyayı kütüphaneye indir, önizleme veya son render üret.
import json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import ayarlar as A
import kutuphane as K
from motor import kaynakca, render, ses
from motor.zaman import zaman_cizelgesi


def gerekli_sureler(ogeler):
    sure = {}
    for o in ogeler:
        sh = o["sahne"]
        for pl in o.get("planlar", []):
            sure[f"{sh['id']}.{pl['i']}"] = pl["sure"]
        if sh["tip"] in ("baslik", "tez") and sh.get("medya"):
            sure[f"{sh['id']}.0"] = o["sure"] + A.GECIS
    return sure


def onizleme_fotosu(p, a):
    """Önizleme için hızlı fotoğraf: kütüphanede son hali yoksa Commons'ın 960 px standart küçük resmi (ya da IA/NARA
    dosyası), künye şeridi kesilir; Real-ESRGAN yok, kütüphaneye yazılmaz. Orijinal + büyütme arka planda sürer
    (on_indir) ve son render'da kullanılır (kullanıcı kararı 2026-10-26: büyütme önizlemeyi bekletmesin)."""
    import io
    from PIL import Image, ImageOps
    from kaynaklar import ag, commons, internet_archive
    hedef = p.yol("hazir", "onizleme_foto", f"{K.kimlik_uret(a)}.jpg")
    if not hedef.exists():
        hedef.parent.mkdir(parents=True, exist_ok=True)
        url = a.get("dosya")
        if not url and a["kaynak"].endswith("archive"):
            url, _ = internet_archive.dosya_sec(a["kimlik"], "foto")
        if a["kaynak"] == "commons":
            url = commons.kucuk_resim(url, a.get("genislik") or 99999, w=960)
        try:
            veri = ag.al(url, timeout=120).content
        except RuntimeError:
            # küçük dosyada url orijinalin kendisidir (sıkı 429 sınırı, ön indirme de aynı sınırı kullanır):
            # önizleme beklemesin, aday sayfasındaki 330 px standart küçük resim yeter
            if not a.get("onizleme") or a["onizleme"] == url:
                raise
            veri = ag.al(a["onizleme"], timeout=120).content
        im = K._alfa_duz(ImageOps.exif_transpose(Image.open(io.BytesIO(veri)))).convert("RGB")   # EXIF yönü; saydam zemin beyaz
        im, _ = K.kenar_seridi_kirp(im)
        im.thumbnail((1600, 1600)); im.save(hedef, quality=90)
    return hedef


def cozumle(p, s, ogeler, onizleme=False):
    adaylar = json.loads(p.yol("adaylar.json").read_text("utf-8"))
    secim = json.loads(p.yol("secim.json").read_text("utf-8"))
    sureler = gerekli_sureler(ogeler)
    # `"atla": true` olan medya gösterilmez: seçimi gerekmez, indirilmez (kaynakçaya da girmez)
    atla = {f"{sh['id']}.{i}" for sh in s["sahneler"] for i, m in enumerate(sh.get("medya", [])) if m.get("atla")}
    eksik = [f"{sh['id']}.{i}" for sh in s["sahneler"] for i, _ in enumerate(sh.get("medya", []))
             if f"{sh['id']}.{i}" not in secim and f"{sh['id']}.{i}" not in atla]
    if eksik:
        raise SystemExit("Seçimi olmayan yuvalar: " + ", ".join(eksik) + " — görsel aşamasına geri dönün.")
    sorgular = {f"{sh['id']}.{i}": m.get("sorgu", "") for sh in s["sahneler"] for i, m in enumerate(sh.get("medya", []))}
    kirpmalar = {f"{sh['id']}.{i}": m["kirp"] for sh in s["sahneler"] for i, m in enumerate(sh.get("medya", []))
                 if m.get("kirp")}

    gri = {f"{sh['id']}.{i}" for sh in s["sahneler"] for i, m in enumerate(sh.get("medya", [])) if m.get("renk") is False}

    def kirp(yuva, d):
        """`"kirp": {"alt": 0.09, "ust": 0, "sol": 0, "sag": 0}` (oran): kütüphane dosyasına dokunmadan kırpılmış kopya
        (hazir/kirpik). Kartpostal altındaki basılı yazı bandı gibi künye kırpıcısının yakalamadığı kenarlar için."""
        # `"renk": false` (2026-11-11): renkli görseli tek renge zorlar (hat tonu çizimde gelir) — parlak modern vektör
        # harita ya da tarih etiketi altındaki günümüz fotoğrafı sepya baskı gibi dursun diye (V10 s021.0, s126.3)
        k = kirpmalar.get(yuva) or ({} if yuva in gri else None)
        if k is None or d["tur"] != "foto":
            return d
        from PIL import Image
        kaynak = Path(d["yol"]) if Path(d["yol"]).is_absolute() else K.KOK / d["yol"]
        hedef = p.yol("hazir/kirpik") / f"{kaynak.stem}_{int(k.get('ust', 0) * 1000)}_{int(k.get('alt', 0) * 1000)}"                                         f"_{int(k.get('sol', 0) * 1000)}_{int(k.get('sag', 0) * 1000)}{'_g' if yuva in gri else ''}.jpg"
        if not hedef.exists() or hedef.stat().st_mtime < kaynak.stat().st_mtime:
            hedef.parent.mkdir(parents=True, exist_ok=True)
            im = Image.open(kaynak).convert("RGB"); w, h = im.size
            im = im.crop((round(w * k.get("sol", 0)), round(h * k.get("ust", 0)),
                          w - round(w * k.get("sag", 0)), h - round(h * k.get("alt", 0))))
            if yuva in gri:
                im = im.convert("L").convert("RGB")
            im.save(hedef, quality=93)
        return dict(d, yol=str(hedef))

    duzenler = {f"{sh['id']}.{i}": m["duzen"] for sh in s["sahneler"] for i, m in enumerate(sh.get("medya", []))
                if m.get("duzen")}

    def bir(yuva):
        yuva, d = _bir(yuva)
        if yuva in duzenler:                                # `"duzen": "kart" | "tam"` (motor.sahneler.plan_duzeni)
            d["duzen"] = duzenler[yuva]
        return yuva, kirp(yuva, d)

    def _bir(yuva):
        sc = secim[yuva]
        a = adaylar[yuva][sc["aday"]]
        if a.get("kutuphane_id"):
            kid = a["kutuphane_id"]
        elif a["tur"] == "foto" and onizleme and not K.foto_hazir_mi(a):
            yol = onizleme_fotosu(p, a)
            return yuva, dict(tur="foto", yol=str(yol), baslik=a.get("baslik"), sayfa=a.get("sayfa"),
                              lisans=a.get("lisans"), yazar=a.get("yazar"), kaynak=a.get("kaynak"),
                              kaynak_araligi=None, kutuphane_id=None)
        elif a["tur"] == "foto":
            kid = K.foto_indir(a, sorgular[yuva])
        else:
            kid = K.klip_indir(a, float(sc.get("bas", 0)), sureler.get(yuva, 6) + 1.5, sorgular[yuva])
        K.kullanim_ekle(kid, p.slug)
        e = K.getir(kid)
        return yuva, dict(tur=e["tur"], yol=e["yol"], baslik=e.get("baslik"), sayfa=e.get("sayfa"),
                          lisans=e.get("lisans"), yazar=e.get("yazar"), kaynak=e.get("kaynak"),
                          kaynak_araligi=e.get("kaynak_araligi"), kutuphane_id=kid)
    with ThreadPoolExecutor(4) as ex:
        return dict(ex.map(bir, [y for y in secim if y not in atla]))


def _mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def yazi_anlari(o):
    """Arşiv sahnesindeki yazı katmanlarının (vurgu etiketleri, yığılan satırlar, büyük yazı) başlangıç anları."""
    from motor import sahneler as S
    sh, anlar = o["sahne"], []
    for i, e in enumerate(S.altbant_listesi(sh)):
        anlar.append(S.ipucu_zamani(o, e["ipucu"], 0.8 + 3.0 * i) - 0.1 if e.get("ipucu") else S.soylenme(o, e["metin"], 0.8 + 3.0 * i)[0] - 0.1)
    for i, e in enumerate(sh.get("satirlar", [])):
        anlar.append(S._yazi_zamani(o, e, 0.8 + 1.6 * i))
    if sh.get("buyuk_yazi"):
        anlar.append(S._yazi_zamani(o, sh["buyuk_yazi"], 1.0))
    return anlar


def degisim_denetimi(ogeler, cozum):
    """Ekranda en geç A.DEGISIM_AZAMI sn'de bir değişim olmalı (kullanıcı kararı 2026-10-30): kesme, künye/yazı/etiket
    girişi, kart düşüşü, grafik çubuğu. Hareketli film planı ve harita sahnesi kendi hareketiyle sayılır.
    Döner: uyarı listesi."""
    from motor import sahneler as S
    from motor.zaman import ipucu_zamani
    olay, hareket = [], []
    for o in ogeler:
        sh, b = o["sahne"], o["bas"]
        olay.append(b)
        tip = sh["tip"]
        if tip == "harita":
            hareket.append((b, b + o["sure"]))
        for pl in o.get("planlar", []):
            m = cozum.get(f"{sh['id']}.{pl['i']}") or {}
            olay.append(b + pl["bas"])
            if m.get("tur") == "klip":
                hareket.append((b + pl["bas"], b + pl["bas"] + pl["sure"]))
            elif m and S.plan_duzeni(m) == "tam":       # tam kadraj fotoğraf plan boyunca yavaşça yaklaşır
                hareket.append((b + pl["bas"] + 0.5, b + pl["bas"] + pl["sure"]))
            elif m and pl["sure"] > A.DEGISIM_AZAMI:     # uzun kart planı 3. sn'den sonra yavaşça yaklaşır
                hareket.append((b + pl["bas"] + 3.0, b + pl["bas"] + pl["sure"]))
            if sh["medya"][pl["i"]].get("kunye") and m and S.kunye_var_mi(pl, S.plan_duzeni(m)):
                olay.append(b + pl["bas"] + A.KUNYE_GECIKME)
        if sh.get("tarih"):
            olay += [b + x[0] for x in S.tarih_anlari(o, sh["tarih"])]
        olay += [b + x for x in yazi_anlari(o)]
        if tip == "kartlar":
            for i, mm in enumerate(sh["medya"]):
                olay.append(b + ipucu_zamani(o, mm.get("ipucu"), 0.3 + i * 0.9))
                if mm.get("etiket"):
                    olay.append(b + S.soylenme(o, mm["etiket"], 0.65 + i * 0.9)[0])
        elif tip in ("kisi", "rakam"):
            olay += [b + 0.2, b + 1.0]
            if sh.get("buyuk"):                           # rakam sayarak gelir: çizimle aynı an (rakam_soz − sayaç)
                soz = S.rakam_soz(o)
                olay += [b + soz - 0.75, b + soz]
        if tip in ("tez", "cizelge", "alinti", "belge", "secim") or (tip == "grafik" and sh.get("tur") == "cizgi"):
            olay += [b + x for x in S.sahne_olaylari(o)]
        if tip in ("kisi", "kartlar", "rakam", "grafik", "tez", "alinti", "belge"):  # uzun boşlukta çok yavaş kamera yaklaşması
            hareket += [(b + a, b + z) for a, z in S.sahne_itme_araliklari(o)]
        if tip == "grafik":
            olay += [b + S.soylenme(o, S.sayi_bicim(c[1], sh.get("ondalik", 1)), 0.7 + 0.75 * i)[0]
                     for i, c in enumerate(sh.get("cubuklar", []))]
    for a, z in hareket:                                 # hareketli bölümde her saniye "değişim" var
        olay += list(np.arange(a, z, 1.0))
    olay = sorted(set(round(x, 2) for x in olay))
    son = ogeler[-1]["bas"] + ogeler[-1]["sure"] if ogeler else 0
    uyari = []
    for a, z in zip(olay, olay[1:] + [son]):
        if z - a > A.DEGISIM_AZAMI:
            sid = next((o["sahne"]["id"] for o in reversed(ogeler) if o["bas"] <= a + 0.01), "?")
            uyari.append(f"{_mmss(a)}–{_mmss(z)} ({sid}): {z - a:.1f} sn değişim yok")
    return uyari


def yazi_orani(ogeler, cozum, adim=0.5):
    """Ekranda herhangi bir yazının (künye, tarih, vurgu etiketi, kart plakası, kişi adı, rakam, grafik/harita başlığı,
    başlık kartı) göründüğü zamanın yüzdesi; zaman çizelgesinden (kare çizmeden). Hedef A.YAZILI_KARE_HEDEF (referans
    %74, 2026-10-30)."""
    from motor import sahneler as S
    from motor.zaman import ipucu_zamani
    araliklar = []
    for o in ogeler:
        sh, b, e = o["sahne"], o["bas"], o["bas"] + o["sure"]
        tip = sh["tip"]
        if tip in ("grafik", "son"):
            araliklar.append((b, e))
        elif tip == "harita" and (sh.get("baslik") or sh.get("yil")):
            araliklar.append((b + 0.3, e))
        elif tip in ("baslik", "dosya", "muhur"):
            araliklar.append((b + 0.35, e))
        elif tip in ("tez", "cizelge", "alinti", "belge", "secim"):
            araliklar.append((b + min(S.sahne_olaylari(o)), e))
        elif tip == "kisi":
            araliklar.append((b + 1.0, e))
        elif tip == "rakam":
            araliklar.append((b + S.soylenme(o, sh["buyuk"], 1.2)[0] - 0.75, e))
        elif tip == "kartlar":
            ilk = min((max(min(ipucu_zamani(o, mm.get("ipucu"), 0.3 + i * 0.9) - 0.15, 0.45 if i == 0 else 99) + 0.3,
                           S.soylenme(o, mm.get("etiket"), 0.65)[0]) for i, mm in enumerate(sh["medya"])
                       if mm.get("etiket") or mm.get("kunye")), default=None)
            if ilk is not None:
                araliklar.append((b + ilk, e))
        if tip == "arsiv":
            if sh.get("tarih"):
                araliklar += [(b + x0, e if x1 is None else b + x1) for x0, x1 in S.tarih_araliklari(o, sh["tarih"])]
            if yazi_anlari(o):
                araliklar.append((b + min(yazi_anlari(o)), e))
            for pl in o["planlar"]:
                m = cozum.get(f"{sh['id']}.{pl['i']}")
                if m and sh["medya"][pl["i"]].get("kunye") and S.kunye_var_mi(pl, S.plan_duzeni(m)):
                    araliklar.append((b + pl["bas"] + A.KUNYE_GECIKME, b + pl["bas"] + pl["sure"]))
    son = ogeler[-1]["bas"] + ogeler[-1]["sure"] if ogeler else 0
    t = np.arange(0, son, adim)
    var = np.zeros(len(t), bool)
    for a, z in araliklar:
        var |= (t >= a) & (t < z)
    return round(100 * var.mean(), 1) if len(t) else 0.0


def tekrar_denetimi(ogeler, cozum):
    """Aynı görsel arka arkaya ya da A.TEKRAR_ARALIK sn içinde yeniden gelirse uyarı (kullanıcı kararı 2026-10-30:
    anlatım aynı kişiye/olaya dönüyorsa tekrar serbest; görsel bulunamadığı için tekrar değil — mümkünse aynı kişinin
    başka fotoğrafı ya da başka kadrajı). Döner: uyarı listesi."""
    goruldu = []                                         # (zaman, dosya, yuva)
    for o in ogeler:
        sh = o["sahne"]
        planlar = o.get("planlar") or [dict(i=i, bas=0) for i in range(len(sh.get("medya", [])))]
        for pl in planlar:
            m = cozum.get(f"{sh['id']}.{pl['i']}")
            if m:
                goruldu.append((o["bas"] + pl["bas"], m.get("kutuphane_id") or m["yol"], f"{sh['id']}.{pl['i']}"))
    uyari, son = [], {}
    for k, (t, d, y) in enumerate(goruldu):
        if d in son:
            t0, y0, k0 = son[d]
            if k0 == k - 1:
                uyari.append(f"{y} ({_mmss(t)}): {y0} ile aynı görsel arka arkaya")
            elif t - t0 < A.TEKRAR_ARALIK:
                uyari.append(f"{y} ({_mmss(t)}): aynı görsel {t - t0:.0f} sn önce {y0}'da")
        son[d] = (t, y, k)
    return uyari


def uret(p, onizleme):
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    from asamalar import senaryo as SEN
    eksik = SEN.ses_eksik(p, s)
    if eksik:                                         # senaryo aşamasında ertelenmiş ses (proje.json → ses_sonra)
        print(f"  seslendirme: {len(eksik)} sahnenin sesi yok, şimdi üretiliyor…", flush=True)
        rapor = SEN.seslendir(p, s)
        if rapor:
            p.olay("Ertelenen seslendirme: " + "; ".join(f"hizalama {r['hizalama']} (eşleşme %{r['oran'] * 100:.0f})"
                                                        for r in rapor))
        kalan = SEN.ses_eksik(p, s)
        if kalan:
            raise SystemExit(f"Seslendirme tamamlanmadı: {len(kalan)} sahne ({', '.join(kalan[:6])} …)")
    ogeler, toplam = zaman_cizelgesi(p, s)
    import on_indir
    if onizleme:
        on_indir.baslat(p)                            # önizleme beklemez: hazır olmayan fotoğraf hızlı küçük resimle
    else:
        on_indir.bekle(p)                             # son render: arka plan ön indirmesi (orijinal + büyütme) bitmeli
    print("  medya hazırlanıyor (kütüphaneye indirme)…", flush=True)
    cozum = cozumle(p, s, ogeler, onizleme)
    harita, yuz_uyarilari = render.hazirla(p, ogeler, cozum)
    kunye = kaynakca.kunye(cozum, p.dil)
    sessiz = p.yol("hazir", "sessiz.mp4")
    # ses görüntüden bağımsız: miks ve loudnorm ölçümü kare çizimiyle aynı anda yapılır, sonda yalnızca videoya eklenir
    fps = A.ONIZLEME_FPS if onizleme else A.FPS
    with ThreadPoolExecutor(1) as ex:
        ses_isi = ex.submit(ses.ses_hazirla, p, ogeler, toplam, round(toplam * fps) / fps)
        t0 = time.time()
        rb = render.render(p, ogeler, toplam, cozum, harita, kunye, sessiz, onizleme)
        sn = round(time.time() - t0)
        ses_hazir = ses_isi.result()
    ad = "onizleme.mp4" if onizleme else "final.mp4"
    ses.sesi_bas(sessiz, ses_hazir, p.yol(ad))
    kaynakca.yaz(p, s, ogeler, cozum, p.yol("kaynaklar.md"))
    from motor import bolumler
    bolum_uyari = [f"Bölüm listesi: {u}" for u in bolumler.yaz(p, s, ogeler, p.yol("bolumler.txt"))]
    dosyalar = [ad, "kaynaklar.md", "bolumler.txt"]
    dusen = [f"{o['sahne']['id']}.{i} gösterilmedi (ritim güvenlik ağı: {neden})" for o in ogeler
             for i, _, neden in o.get("dusen", [])]
    degisim, tekrar = degisim_denetimi(ogeler, cozum), tekrar_denetimi(ogeler, cozum)
    denetim = ([f"Değişim denetimi: {len(degisim)} yerde {A.DEGISIM_AZAMI:g} sn'den uzun değişimsiz bölüm"] +
               degisim[:12] if degisim else []) + tekrar
    yazi = yazi_orani(ogeler, cozum)
    if not A.YAZILI_KARE_HEDEF[0] <= yazi <= A.YAZILI_KARE_HEDEF[1]:
        denetim.append(f"Yazılı kare %{yazi:g} (hedef %{A.YAZILI_KARE_HEDEF[0]}–{A.YAZILI_KARE_HEDEF[1]})")
    ozet = dict(toplam_sure=round(toplam, 1), uyarilar=dusen + yuz_uyarilari + denetim + bolum_uyari,
                sure_rapor=f"Görüntü: {sn // 60} dk {sn % 60:02d} sn — {rb['cizilen']}/{rb['birim']} plan birimi çizildi, "
                           f"{rb['onbellekten']} önbellekten; yazılı kare %{yazi:g}")
    if not onizleme:
        ses.altyazi(ogeler, p.yol("altyazi.srt"), p.dil, s.get("yazim"))
        dosyalar.append("altyazi.srt")
        ozet["teknik_rapor"] = teknik_rapor(p, p.yol(ad))
        dosyalar.append("final_teknik.md")
    dosyalar.append("hazir/yuz_kontrol.md")
    return dict(ozet, dosyalar=dosyalar)


def _ses_olc(dosya):
    """Dosyanın tümleşik ses yüksekliği ve gerçek tepesi (ffmpeg ebur128)."""
    import re, subprocess
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(dosya), "-map", "0:a", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    ozet = e[e.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", ozet)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", ozet)
    return (f"{float(i.group(1)):.1f} LUFS" if i else "?") + (f" / {float(tp.group(1)):.1f} dBTP" if tp else "")


def teknik_rapor(p, dosya):
    """Son render'ın ölçülen özellikleri + kullanılan kodlama ayarları (final_teknik.md'ye de yazılır)."""
    import subprocess
    bilgi = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                                "stream=codec_type,codec_name,profile,width,height,r_frame_rate,bit_rate,sample_rate,channels"
                                                ":format=duration,size,bit_rate", "-of", "json", str(dosya)]))
    v = next(s for s in bilgi["streams"] if s["codec_type"] == "video")
    a = next((s for s in bilgi["streams"] if s["codec_type"] == "audio"), {})
    f = bilgi["format"]
    pay, payda = (int(x) for x in v["r_frame_rate"].split("/"))
    kod_yol = p.yol("hazir", "kodlama.json")
    kod = json.loads(kod_yol.read_text("utf-8")) if kod_yol.exists() else {}
    sure = float(f["duration"])
    satirlar = [
        f"Çözünürlük: {v['width']}×{v['height']}",
        f"Kare hızı: {pay / payda:g} fps",
        f"Süre: {int(sure // 60)} dk {sure % 60:04.1f} sn",
        f"Dosya boyutu: {int(f['size']) / 1e6:.1f} MB",
        f"Ortalama bit hızı: toplam {int(f['bit_rate']) / 1e6:.2f} Mbps"
        + (f" (video {int(v['bit_rate']) / 1e6:.2f} Mbps)" if v.get("bit_rate") else ""),
        f"Video kodlama: {v['codec_name']} {v.get('profile', '')} — {kod.get('kodlayici', '?')}, "
        f"{kod.get('kalite', '?')}, maxrate {kod.get('maxrate', '?')}, bufsize {kod.get('bufsize', '?')}",
        f"Ses: {a.get('codec_name', '?')} {A.SES_BITHIZI} hedef"
        + (f" (ölçülen {int(a['bit_rate']) // 1000} kbps)" if a.get("bit_rate") else "")
        + f", {a.get('sample_rate', '?')} Hz, {a.get('channels', '?')} kanal",
        f"Ses yüksekliği: hedef {A.SES_LUFS:g} LUFS / {A.SES_TRUE_PEAK:g} dBTP — ölçülen {_ses_olc(dosya)}",
    ]
    p.yol("final_teknik.md").write_text("# Son render — teknik rapor\n\n" + "\n".join(f"- {s}" for s in satirlar) + "\n",
                                        "utf-8")
    return satirlar


def onizleme(p):
    ozet = uret(p, True)
    # Otomatik ön denetim (2026-11-11): mekanik hatalar her önizlemede kendiliğinden aranır (hat/denetim_otomatik.py).
    # Denetimin kendi hatası önizlemeyi düşürmez; yalnız uyarı yazar.
    try:
        import denetim_otomatik as O
        B = O.denetle(p)
        ozet["uyarilar"] = list(ozet.get("uyarilar", [])) + [O.rapor(p, B)] + [
            f"{b['kod']} {b['yer']}: {b['mesaj']}" for b in B if b["ciddiyet"] == "yuksek"]
        ozet["dosyalar"] = list(ozet.get("dosyalar", [])) + ["denetim/otomatik.md"]
    except Exception as e:                               # noqa: BLE001
        ozet["uyarilar"] = list(ozet.get("uyarilar", [])) + [f"Otomatik ön denetim çalışmadı: {type(e).__name__}: {e}"]
    return ozet


def final(p):
    ozet = uret(p, False)
    # Son render da denetlenir (2026-11-12): önizleme 960 px küçük resimlerle çizilir, son render kütüphanedeki
    # orijinal + büyütülmüş dosyalarla; ses, titreme, renk/soluk ölçümleri final.mp4 üzerinde yeniden yapılır.
    try:
        import denetim_otomatik as O
        B = O.denetle(p, dosya="final.mp4")
        ozet["uyarilar"] = list(ozet.get("uyarilar", [])) + [O.rapor(p, B, "otomatik_final")] + [
            f"{b['kod']} {b['yer']}: {b['mesaj']}" for b in B if b["ciddiyet"] == "yuksek"]
        ozet["dosyalar"] = list(ozet.get("dosyalar", [])) + ["denetim/otomatik_final.md"]
    except Exception as e:                               # noqa: BLE001
        ozet["uyarilar"] = list(ozet.get("uyarilar", [])) + [f"Otomatik denetim çalışmadı: {type(e).__name__}: {e}"]
    return ozet
