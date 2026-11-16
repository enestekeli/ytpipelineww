# Aşama 2: her medya yuvası için aday arama (kütüphane → arşivler), aday sayfaları ve varsayılan seçim.
import json, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import ayarlar as A
import kutuphane as K
from kaynaklar import ag, commons, internet_archive, nara

KAYNAK_ARA = {"commons": commons.ara, "internet_archive": internet_archive.ara, "nara": nara.ara}
HARF = "abcd"
# Paralellik: sunucu başına hız sınırını kaynaklar/ag.py korur; bunlar yalnızca aynı anda çalışan iş sayısı.
ARAMA_PARALEL, KARE_PARALEL = 8, 16
_onbellek, _onbellek_kilit = {}, threading.Lock()


def dk(sn):
    sn = int(round(sn))
    return f"{sn // 60} dk {sn % 60:02d} sn"


def _kaynak_ara(kaynak, sorgu, tur):
    """Aynı (kaynak, sorgu) bir çalıştırmada bir kez aranır."""
    anahtar = (kaynak, sorgu, tur)
    with _onbellek_kilit:
        if anahtar in _onbellek:
            return [dict(a) for a in _onbellek[anahtar]]
    sonuc = KAYNAK_ARA[kaynak](sorgu, tur, adet=A.ADAY_SAYISI[tur], izin_nd=A.IZIN_ND)
    with _onbellek_kilit:
        _onbellek[anahtar] = sonuc
    return [dict(a) for a in sonuc]


def _font(n):
    return ImageFont.truetype(str(A.FONTLAR / "BarlowSemi.ttf"), n)


def yuvalar(s):
    for sh in s["sahneler"]:
        for i, m in enumerate(sh.get("medya", [])):
            yield f"{sh['id']}.{i}", sh, m


def adaylari_bul(m, uyarilar):
    tur, sorgu = m["tur"], m["sorgu"]
    if sorgu.startswith("film:"):                            # kataloğun tek, kesin aralığı: başka kaynak aranmaz
        import film_katalog
        adaylar = film_katalog.ara(sorgu)
        if not adaylar:
            uyarilar.append(f"film kataloğunda yok ya da dışarıda bırakılmış aralık: {sorgu}")
        return adaylar
    adaylar, gorulen = [], set()
    for e in K.ara(sorgu, tur, adet=3):                     # önce kütüphane: yeniden kullanım
        e = dict(e, kaynak=e["kaynak_ham"])
        if (e["kaynak"], e["kimlik"]) in gorulen:
            continue
        if tur == "klip" and e.get("kaynak_dosya"):
            # Kütüphanedeki klip başka bir plan için kesilmiş bir aralıktır; aday olarak kaynak filmin tamamı
            # sunulur ki başlangıç anı seçilebilsin. Aynı aralık seçilirse klip_indir kütüphanedekini kullanır.
            e = dict({k: v for k, v in e.items() if k in ("kaynak", "kimlik", "baslik", "sayfa", "lisans", "yazar",
                                                          "aciklama", "yil", "tur")},
                     dosya=e["kaynak_dosya"], kutuphanede=True)
        adaylar.append(e); gorulen.add((e["kaynak"], e["kimlik"]))
    if tur == "klip":                                        # dönem filmleri kataloğu (plan plan etiketli)
        import film_katalog
        for a in film_katalog.ara(sorgu, adet=A.ADAY_SAYISI[tur]):
            if (a["kaynak"], a["kimlik"]) not in gorulen and len(adaylar) < A.ADAY_SAYISI[tur]:
                adaylar.append(a); gorulen.add((a["kaynak"], a["kimlik"]))
    for kaynak in A.KAYNAK_SIRASI[tur]:
        if len(adaylar) >= A.ADAY_SAYISI[tur]:
            break
        try:
            for a in _kaynak_ara(kaynak, sorgu, tur):
                if (a["kaynak"], a["kimlik"]) not in gorulen and len(adaylar) < A.ADAY_SAYISI[tur]:
                    adaylar.append(a); gorulen.add((a["kaynak"], a["kimlik"]))
        except Exception as e:
            uyarilar.append(f"{kaynak} araması başarısız ('{sorgu}'): {str(e)[:90]}")
    return adaylar


def _onizleme_foto(a, klasor):
    if a.get("kutuphane_id"):
        return [(None, Path(K.getir(a["kutuphane_id"])["yol"]))]
    f = klasor / f"{K.kimlik_uret(a)}.jpg"
    if not f.exists() and a.get("onizleme"):
        try:
            f.write_bytes(ag.al(a["onizleme"], deneme=7).content)
        except Exception:
            return []
    return [(None, f)] if f.exists() else []


def _onizleme_klip(a, klasor):
    if a.get("kutuphane_id"):
        e = K.getir(a["kutuphane_id"])
        f = klasor / f"{a['kutuphane_id']}.jpg"
        if not f.exists():
            import subprocess
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", e["yol"], "-frames:v", "1",
                            "-vf", "scale=320:-2", str(f)])
        return [(0.0, f)] if f.exists() else []
    return K.klip_kareleri(a, klasor)


def aday_sayfasi(yuva, sh, m, adaylar, hedef):
    satir_h, kare_w = 200, 300
    S = Image.new("RGB", (4 * (kare_w + 6) + 260, 70 + len(adaylar) * (satir_h + 10)), (24, 24, 24))
    d = ImageDraw.Draw(S)
    kaynak = f"sorgu: {m['sorgu']}" if m.get("sorgu") else f"kütüphane: {m.get('kutuphane_id')}"
    d.text((10, 8), f"{yuva}  [{m['tur']}]  {kaynak}", font=_font(22), fill=(255, 210, 80))
    d.text((10, 38), (sh.get("metin", "") or "")[:150], font=_font(16), fill=(200, 200, 200))
    for i, a in enumerate(adaylar):
        y = 70 + i * (satir_h + 10)
        for j, (t, f) in enumerate(a.get("kareler", [])):
            try:
                im = Image.open(f).convert("RGB"); im.thumbnail((kare_w, satir_h))
            except Exception:
                continue
            x = 10 + j * (kare_w + 6)
            S.paste(im, (x, y))
            etiket = f"{i}{HARF[j]}" if m["tur"] == "klip" else f"{i}"
            if t is not None and m["tur"] == "klip":
                etiket += f"  {int(t // 60)}:{int(t % 60):02d}"
            d.rectangle((x, y, x + 110, y + 26), fill=(0, 0, 0))
            d.text((x + 5, y + 2), etiket, font=_font(20), fill=(255, 230, 0))
        bilgi = f"{a['kaynak']}\n{a.get('lisans', '')[:30]}\n{(a.get('baslik') or '')[:60]}"
        if a.get("kutuphane_id") or a.get("kutuphanede"):
            bilgi = "KÜTÜPHANE\n" + bilgi
        d.multiline_text((4 * (kare_w + 6) + 16, y + 6), bilgi, font=_font(15), fill=(220, 220, 220), spacing=4)
    S.save(hedef, quality=85)


def secim_ozeti(p, s, adaylar, secim):
    kucuk = []
    for yuva, sh, m in yuvalar(s):
        sc = secim.get(yuva)
        if not sc:
            kucuk.append((yuva, None)); continue
        a = adaylar[yuva][sc["aday"]]
        kareler = a.get("kareler", [])
        f = kareler[min(sc.get("kare", 0), len(kareler) - 1)][1] if kareler else None
        kucuk.append((yuva, f))
    S = Image.new("RGB", (6 * 262, ((len(kucuk) + 5) // 6) * 176), (20, 20, 20))
    d = ImageDraw.Draw(S)
    for i, (yuva, f) in enumerate(kucuk):
        x, y = (i % 6) * 262, (i // 6) * 176
        if f and Path(f).exists():
            im = Image.open(f).convert("RGB"); im.thumbnail((258, 146)); S.paste(im, (x + 2, y + 2))
        d.text((x + 6, y + 150), yuva + ("" if f else "  (aday yok!)"), font=_font(18), fill=(255, 230, 0))
    S.save(p.yol("secim_ozet.jpg"), quality=85)


def calistir(p):
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    klasor = p.yol("adaylar"); (klasor / "kare").mkdir(parents=True, exist_ok=True)
    eski = json.loads(p.yol("adaylar.json").read_text("utf-8")) if p.yol("adaylar.json").exists() else {}
    eski_secim = json.loads(p.yol("secim.json").read_text("utf-8")) if p.yol("secim.json").exists() else {}
    adaylar, secim, uyarilar = {}, {}, []
    t0 = time.time()
    aranacak = []
    for yuva, sh, m in yuvalar(s):
        if m.get("kutuphane_id"):
            e = K.getir(m["kutuphane_id"])
            adaylar[yuva] = [dict(e, kutuphane_id=m["kutuphane_id"])]
        elif yuva in eski and eski[yuva] and eski[yuva][0].get("_sorgu") == m["sorgu"]:
            adaylar[yuva] = eski[yuva]                  # aynı sorgu: tekrar arama yapma
        else:
            aranacak.append((yuva, m))
    tur_of = {yuva: m["tur"] for yuva, sh, m in yuvalar(s)}
    sorgu_of = {yuva: m.get("sorgu") for yuva, sh, m in yuvalar(s)}

    def kare_al(ya):
        yuva, a = ya
        try:
            a["kareler"] = (_onizleme_klip if tur_of[yuva] == "klip" else _onizleme_foto)(a, klasor / "kare")
        except Exception as e:
            a["kareler"] = []; uyarilar.append(f"{yuva}: önizleme alınamadı ({str(e)[:60]})")

    # İş hattı: bir yuvanın araması biter bitmez adaylarının kareleri ayrı havuzda çekilmeye başlar.
    # Her kaynak sunucusunun hız sınırı kaynaklar/ag.py'de ortak tutulur.
    kare_ex, kare_isleri = ThreadPoolExecutor(KARE_PARALEL), []

    def kareleri_baslat(yuva):
        for a in adaylar[yuva]:
            a["_sorgu"] = sorgu_of[yuva]
            # kareler hiç çekilmemişse ya da görsel onayından sonra silinmişse (temizlik.aday_kareleri) yeniden çekilir
            if not a.get("kareler") or not all(Path(f).exists() for _, f in a["kareler"]):
                kare_isleri.append(kare_ex.submit(kare_al, (yuva, a)))
    for yuva in list(adaylar):                       # önbellek/kütüphaneden gelenler
        kareleri_baslat(yuva)
    tasinan = {}                                     # sorgu değişen yuvada eski seçim: yeni listeye taşınır, seçili kalır
    with ThreadPoolExecutor(ARAMA_PARALEL) as ex:
        gelecek = {ex.submit(adaylari_bul, m, uyarilar): yuva for yuva, m in aranacak}
        for f in as_completed(gelecek):
            yuva = gelecek[f]
            adaylar[yuva] = f.result()
            onceki, eski_liste = eski_secim.get(yuva), eski.get(yuva) or []
            # `film:` sorgusu kataloğun kesin aralığıdır: eski seçim (fotoğraf) taşınmaz, film adayı seçilir. V10'da
            # (2026-11-11) 51 film yuvasının 47'sinde eski fotoğraf seçili kalmıştı; künye ajanı bayat bilgiden fark etti.
            film_sorgu = str(next(m_ for y_, m_ in aranacak if y_ == yuva).get("sorgu", "")).startswith("film:")
            if onceki and onceki["aday"] < len(eski_liste) and not film_sorgu:
                a = eski_liste[onceki["aday"]]
                i = next((j for j, b in enumerate(adaylar[yuva]) if b.get("kimlik") == a.get("kimlik")), None)
                if i is None:
                    adaylar[yuva].append(dict(a, _tasindi=True))
                tasinan[yuva] = (a.get("kimlik"), onceki)       # sıra no kareler elendikten sonra kimlikle bulunur
            print(f"  {yuva}: {len(adaylar[yuva])} aday", flush=True)
            kareleri_baslat(yuva)
    t_ara = time.time() - t0
    for f in kare_isleri:
        f.result()
    kare_ex.shutdown()
    t_kare = time.time() - t0
    isler = kare_isleri
    from kaynaklar.filtre import sembol_var
    for yuva, sh, m in yuvalar(s):
        # önceki seçim sıra numarasıyla değil kimlikle izlenir: karesi bu çalıştırmada alınamayan (ör. Commons 429)
        # aday listeden düşünce numaralar kayıyor ve seçim sessizce başka fotoğrafa geçiyordu (2026-10-30 hatası)
        onceki = eski_secim.get(yuva)
        if not any(y == yuva for y, _ in aranacak) and onceki and onceki["aday"] < len(adaylar[yuva]):
            tasinan[yuva] = (adaylar[yuva][onceki["aday"]].get("kimlik"), onceki)
        secili = tasinan.get(yuva, (None, None))[0]
        adaylar[yuva] = [a for a in adaylar[yuva] if a.get("kareler") or (secili and a.get("kimlik") == secili)]
        if sh.get("tip") == "baslik":            # KURAL: başlık kartı arka planında Nazi sembolü olmaz
            elenen = [a for a in adaylar[yuva] if sembol_var(a.get("baslik"), a.get("aciklama"))]
            if elenen:
                adaylar[yuva] = [a for a in adaylar[yuva] if a not in elenen]
                uyarilar.append(f"{yuva}: başlık kartı için {len(elenen)} aday elendi (açıklamasında Nazi sembolü var); "
                                "kalan adayların karelerine de bak — sembol görünüyorsa seçme")
        if not adaylar[yuva]:
            uyarilar.append(f"{yuva}: hiç aday yok — sorguyu değiştirin ('{m.get('sorgu')}')"); continue
        aday_sayfasi(yuva, sh, m, adaylar[yuva], klasor / f"{yuva}.jpg")
        onceki = None
        if yuva in tasinan:
            kimlik, onceki = tasinan[yuva]
            i = next((j for j, b in enumerate(adaylar[yuva]) if b.get("kimlik") == kimlik), None)
            onceki = dict(onceki, aday=i) if onceki and i is not None else None
        if onceki and onceki["aday"] < len(adaylar[yuva]):
            secim[yuva] = onceki
        else:
            kare = 1 if m["tur"] == "klip" and len(adaylar[yuva][0]["kareler"]) > 1 else 0
            secim[yuva] = dict(aday=0, kare=kare)
        a = adaylar[yuva][secim[yuva]["aday"]]
        if m["tur"] == "klip":
            kareler = a["kareler"]
            if "bas" not in secim[yuva]:
                secim[yuva]["bas"] = kareler[min(secim[yuva]["kare"], len(kareler) - 1)][0] if kareler else 0.0
    for yuva in adaylar:
        for a in adaylar[yuva]:
            a["kareler"] = [(t, str(f)) for t, f in a.get("kareler", [])]
    p.yol("adaylar.json").write_text(json.dumps(adaylar, ensure_ascii=False, indent=1), "utf-8")
    p.yol("secim.json").write_text(json.dumps(secim, ensure_ascii=False, indent=1), "utf-8")
    secim_ozeti(p, s, adaylar, secim)
    toplam = time.time() - t0
    n = sum(1 for _ in yuvalar(s))
    rapor = (f"Görsel arama süresi: {dk(toplam)} — aramalar {dk(t_ara)}'da bitti ({len(aranacak)}/{n} yuva yeniden "
             f"arandı, {n - len(aranacak)} önbellekten), kareler {dk(t_kare)}'da bitti ({len(isler)} aday; arama ile paralel)")
    print("  " + rapor, flush=True)
    import on_indir                                   # seçili fotoğrafların orijinali + büyütme arka planda başlasın
    if on_indir.baslat(p):
        print("  arka plan ön indirmesi başladı (orijinaller + Real-ESRGAN; ilerleme: on_indir.json)", flush=True)
    return dict(dosyalar=["secim_ozet.jpg", "adaylar/<yuva>.jpg", "secim.json"], uyarilar=uyarilar,
                sure_rapor=rapor)


def sec(p, yuva, kod, bas=None):
    """Kullanıcı seçimi: kod '2' (foto) ya da '2b' (klip, b karesinden başla)."""
    adaylar = json.loads(p.yol("adaylar.json").read_text("utf-8"))
    secim = json.loads(p.yol("secim.json").read_text("utf-8"))
    if yuva not in adaylar:
        raise SystemExit(f"Yuva yok: {yuva}")
    n = int(kod.rstrip(HARF)); harf = kod[len(str(n)):] or "a"
    if n >= len(adaylar[yuva]):
        raise SystemExit(f"{yuva} için {len(adaylar[yuva])} aday var")
    a = adaylar[yuva][n]
    k = HARF.index(harf)
    secim[yuva] = dict(aday=n, kare=k)
    if a.get("kareler") and a["kareler"][0][0] is not None:
        secim[yuva]["bas"] = float(bas) if bas is not None else a["kareler"][min(k, len(a["kareler"]) - 1)][0]
    p.yol("secim.json").write_text(json.dumps(secim, ensure_ascii=False, indent=1), "utf-8")
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    secim_ozeti(p, s, adaylar, secim)
    import on_indir                                   # değişen seçimin fotoğrafı da arka planda hazırlansın
    on_indir.baslat(p)
    return secim[yuva]
