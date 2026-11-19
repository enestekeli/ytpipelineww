# Aşama 1: senaryo.json doğrulama + paralel seslendirme + inceleme özeti.
import asyncio, json, subprocess

import ayarlar as A
import seslendirme

TIPLER = {
    "arsiv":   dict(medya=(1, 8)),
    "kartlar": dict(medya=(1, 4)),
    "harita":  dict(medya=(0, 0)),                    # rota / vurgu / oklar / menzil'den en az biri (dogrula)
    "grafik":  dict(medya=(0, 0), alan=["baslik"]),    # cubuklar ya da ("tur": "cizgi") noktalar (dogrula)
    "alinti":  dict(medya=(0, 1), alan=["soz", "kim"]),
    "belge":   dict(medya=(0, 0), alan=["satirlar"]),
    "rakam":   dict(medya=(0, 2), alan=["buyuk"]),
    "kisi":    dict(medya=(1, 1), alan=["isim"]),
    "baslik":  dict(medya=(0, 1), alan=["satir1"]),
    "tez":     dict(medya=(0, 1), alan=["satir1"]),
    "cizelge": dict(medya=(0, 0), alan=["notlar"]),
    "dosya":   dict(medya=(0, 0), alan=["dosya", "tarih", "yer"]),   # açılış dosya etiketi (2026-11-17)
    "muhur":   dict(medya=(0, 0), alan=["odeyen"]),                 # kapanış mührü (2026-11-18); kayıt alanları açılıştan
    "secim":   dict(medya=(0, 0), alan=["adaylar"]),                # CTA seçim kartı (2026-11-18): iki aday dosya
}

SABLON = {
    "baslik": "Videonun başlığı",
    "aciklama": "Bir cümlelik konu özeti",
    "sahneler": [
        {"id": "s01", "tip": "arsiv", "metin": "Kanca cümlesi…", "tarih": "PARİS · HAZİRAN 1940",
         "medya": [{"tur": "klip", "sorgu": "german army parade paris 1940"},
                   {"tur": "foto", "sorgu": "Paris 1940 occupation"}]},
        {"id": "s02", "tip": "baslik", "metin": "", "satir1": "BÜYÜK SORU", "satir2": "NEDEN?", "flas": True},
    ],
}


def yukle(p):
    f = p.yol("senaryo.json")
    if not f.exists():
        f.write_text(json.dumps(SABLON, ensure_ascii=False, indent=1), "utf-8")
        raise SystemExit(f"senaryo.json yok; örnek şablon yazıldı: {f}\nŞablonu stil_rehberi.md'ye göre doldurup tekrar çalıştırın.")
    return json.loads(f.read_text("utf-8"))


def dogrula(s):
    hatalar, idler = [], set()
    for i, sh in enumerate(s.get("sahneler", [])):
        sid = sh.get("id") or f"#{i + 1}"
        if sid in idler:
            hatalar.append(f"{sid}: id tekrar ediyor")
        idler.add(sid)
        t = TIPLER.get(sh.get("tip"))
        if not t:
            hatalar.append(f"{sid}: bilinmeyen tip '{sh.get('tip')}' (geçerli: {', '.join(TIPLER)})"); continue
        n = len(sh.get("medya", []))
        lo, hi = t["medya"]
        if not lo <= n <= hi:
            hatalar.append(f"{sid}: {sh['tip']} için {lo}-{hi} medya gerekli, {n} var")
        for a in t.get("alan", []):
            if not sh.get(a):
                hatalar.append(f"{sid}: '{a}' alanı eksik")
        if sh["tip"] == "grafik" and not (sh.get("noktalar") if sh.get("tur") == "cizgi" else sh.get("cubuklar")):
            hatalar.append(f"{sid}: grafikte 'cubuklar' (ya da \"tur\": \"cizgi\" ile 'noktalar') gerekli")
        if sh["tip"] == "harita" and not any(sh.get(k) for k in ("rota", "vurgu", "oklar", "menzil")):
            hatalar.append(f"{sid}: haritada 'rota', 'vurgu', 'oklar' ya da 'menzil'den en az biri gerekli")
        if sh["tip"] == "harita" and not (isinstance(sh.get("ay"), int) and 1 <= sh["ay"] <= 12):
            hatalar.append(f"{sid}: harita sahnesinde 'ay' (1–12) zorunlu — sahnenin anlattığı ay; "
                           "kış/yaz uydu mozaiği buna göre seçilir")
        if sh["tip"] == "cizelge" and not (2 <= len(sh.get("notlar") or []) <= 5
                                            and all(n.get("metin") for n in sh.get("notlar") or [])):
            hatalar.append(f"{sid}: cizelge sahnesinde 2–5 not gerekli, her notta 'metin' (isteğe bağlı 'ust', 'ipucu')")
        if sh["tip"] == "secim" and not (len(sh.get("adaylar") or []) == 2
                                          and all(a.get("baslik") for a in sh.get("adaylar") or [])):
            hatalar.append(f"{sid}: secim sahnesinde tam 2 aday gerekli, her adayda 'baslik' (isteğe bağlı 'tarih', 'yer', "
                           "'ipucu')")
        if sh["tip"] == "harita" and sh.get("stil") not in (None, "parsomen", "uydu"):
            hatalar.append(f"{sid}: harita 'stil' alanı 'parsomen' ya da 'uydu' olmalı")
        for m in sh.get("medya", []):
            if m.get("gecis") not in (None, "kesme", "cozulme"):
                hatalar.append(f"{sid}: medya 'gecis' alanı 'kesme' ya da 'cozulme' olmalı")
            if m.get("tur") not in ("klip", "foto"):
                hatalar.append(f"{sid}: medya türü 'klip' ya da 'foto' olmalı")
            if not (m.get("sorgu") or m.get("kutuphane_id")):
                hatalar.append(f"{sid}: her medyada 'sorgu' (İngilizce arama) ya da 'kutuphane_id' olmalı")
            if sh.get("tip") == "baslik" and m.get("sorgu"):
                from kaynaklar.filtre import sembol_var
                if sembol_var(m["sorgu"]):           # yalnızca sembolü arayan sorgu; Hitler, Wehrmacht vb. serbest
                    hatalar.append(f"{sid}: başlık kartı arka planı Nazi sembolü içeremez (sorgu sembol arıyor: "
                                   f"'{sembol_var(m['sorgu'])}'); başka bir arka plan seçin")
    if not s.get("sahneler"):
        hatalar.append("hiç sahne yok")
    for eski, yeni in (s.get("yazim") or {}).items():   # altyazı/m.txt yazımı: kelime sayısı aynı kalmalı (zaman eşlemesi)
        if not isinstance(yeni, str) or len(eski.split()) != len(yeni.split()):
            hatalar.append(f"yazim: “{eski}” → “{yeni}” aynı sayıda kelime olmalı")
    if hatalar:
        raise SystemExit("Senaryo hataları:\n  - " + "\n  - ".join(hatalar))


async def _tts(sem, metin, mp3, meta):
    if mp3.exists() and meta.exists():
        eski = json.loads(meta.read_text("utf-8"))
        if eski["metin"] == metin and eski.get("ses") == seslendirme.kimlik():
            return
    async with sem:
        ses, kelimeler = await seslendirme.uret(metin)
    mp3.write_bytes(ses)
    sure = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(mp3)]))
    meta.write_text(json.dumps(dict(metin=metin, ses=seslendirme.kimlik(), sure=sure, kelimeler=kelimeler),
                               ensure_ascii=False), "utf-8")


async def _hepsi(p, s):
    d = p.yol("ses"); d.mkdir(exist_ok=True)
    sem = asyncio.Semaphore(seslendirme.paralel())
    await asyncio.gather(*[_tts(sem, sh["metin"], d / f"{sh['id']}.mp3", d / f"{sh['id']}.json")
                           for sh in s["sahneler"] if sh.get("metin", "").strip()])


# ------------------------------------------------------------------ tam metin seslendirmesi (ai33, GenAIPro)
# Senaryonun tamamı tek istekte seslendirilir (sınırı aşarsa sahne/paragraf sınırından en büyük parçalara bölünür).
# Kelime zamanları çok dilli faster-whisper ile sesten çıkarılır (yedek: hece yöntemi); ses, iki sahne arasındaki
# doğal sessizliğin ortasından kesilir. Sahne dosyaları uç uca eklenince özgün ses aynen çıkar (sabit boşluk yok).
def _sure(yol):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(yol)]))


def _gruplar(sahneler, azami):
    """Sahneleri (paragrafları) sırayla, tek istek sınırını aşmayan en büyük gruplara böler."""
    gruplar, cari, uzunluk = [], [], 0
    for sh in sahneler:
        n = len(sh["metin"].strip()) + 2
        if n > azami:
            raise SystemExit(f"{sh['id']}: sahne metni tek istek sınırından ({azami} karakter) uzun")
        if cari and uzunluk + n > azami:
            gruplar.append(cari); cari, uzunluk = [], 0
        cari.append(sh); uzunluk += n
    return gruplar + ([cari] if cari else [])


def _sahne_araliklari(grup):
    """Grup sesinin kelime dizisinde her sahnenin [ilk, son+1) kelime aralığı (noktalamasız boş kelimeler hariç)."""
    import hizalama
    araliklar, i = [], 0
    for sh in grup:
        n = sum(1 for w in sh["metin"].split() if w.strip(hizalama.NOKTALAMA))
        araliklar.append((i, i + n)); i += n
    return araliklar


def _sahne_yamasi(p, k, grup, atlanan):
    """KURAL (kullanıcı kararı 2026-11-01): seste atlanmış cümle bulunursa grubun tamamı DEĞİL, yalnız atlanan kelimelerin
    düştüğü sahne(ler) ayrı ayrı yeniden seslendirilir (20.000 karakterlik grup yerine birkaç yüz karakter kredi).
    Grup sesi olduğu gibi kalır (kanıt için ayrıca yedeklenir). Dönüş: {sahne: {mp3, kelimeler, sure, hizalama, atlanan}}."""
    import hizalama
    d = p.yol("ses")
    araliklar = _sahne_araliklari(grup)
    etkilenen = [sh for sh, (a0, a1) in zip(grup, araliklar) if any(a < a1 and b > a0 for a, b, _ in atlanan)]
    yama = {}
    for sh in etkilenen:
        metin = sh["metin"].strip()
        print(f"  ↻ {sh['id']}: yalnız bu sahne yeniden seslendiriliyor ({len(metin):,} karakter)", flush=True)
        y = d / f"tam_{k:02d}_yama_{sh['id']}.mp3"
        y.write_bytes(seslendirme.tam_ses_uret(metin))
        kel, yontem, _, atl2 = hizalama.tam_hizala(y, metin, dil=p.dil, ayrinti=True)
        for _, _, parca in atl2:
            print(f"  ! {sh['id']}: sahne sesinde de atlanmış görünüyor: “{parca[:90]}” — sesi dinleyin", flush=True)
        yama[sh["id"]] = dict(mp3=y.name, kelimeler=kel, sure=_sure(y), hizalama=yontem,
                              atlanan=[x for _, _, x in atl2], karakter=len(metin))
    return yama


def _grup_isle(p, k, grup, rapor):
    import hashlib, shutil, time
    import hizalama
    d = p.yol("ses")
    metin = "\n\n".join(sh["metin"].strip() for sh in grup)
    kim = seslendirme.kimlik()
    # telaffuz sözlüğü anahtara metin üzerinden girer: sözlüğe kelime eklenince yalnız o kelimeyi içeren gruplar
    # yeniden seslendirilir (boş sözlükte anahtar eskisiyle aynı)
    anahtar = hashlib.sha1((kim + "\n" + seslendirme.telaffuz_uygula(metin)).encode("utf-8")).hexdigest()[:16]
    mp3, meta = d / f"tam_{k:02d}.mp3", d / f"tam_{k:02d}.json"
    m = json.loads(meta.read_text("utf-8")) if meta.exists() else {}
    yeni_ses = m.get("anahtar") != anahtar or not mp3.exists()
    yama = {} if yeni_ses else dict(m.get("yama") or {})   # sahne yamaları yalnız aynı grup sesiyle geçerli
    if yeni_ses or m.get("hizalama_surum", 1) < hizalama.HIZALAMA_SURUM:
        # hizalama düzeltildiyse (HIZALAMA_SURUM) var olan ses yeniden üretilmez, yalnız yeniden hizalanır (kredi harcanmaz)
        t0 = time.time()
        if yeni_ses:
            mp3.write_bytes(seslendirme.tam_ses_uret(metin))
        t1 = time.time()
        kelimeler, yontem, oran, atlanan = hizalama.tam_hizala(mp3, metin, dil=p.dil, ayrinti=True)
        m = dict(anahtar=anahtar, ses=kim, sure=_sure(mp3), kelimeler=kelimeler, hizalama=yontem, oran=round(oran, 3),
                 karakter=len(metin), tts_sn=round(t1 - t0) if yeni_ses else m.get("tts_sn"),
                 hizalama_sn=round(time.time() - t1), hizalama_surum=hizalama.HIZALAMA_SURUM,
                 atlanan=[parca for _, _, parca in atlanan], yama=yama)
        if atlanan and yeni_ses:
            # sağlayıcı bir cümleyi okumamış (GenAIPro uzun metinde ara sıra). KURAL: grubun tamamı değil, yalnız etkilenen
            # sahne(ler) yeniden seslendirilir; grup sesi kanıt için yedeklenir.
            for a, b, parca in atlanan:
                print(f"  ! tam_{k:02d}: seste atlanmış görünen bölge ({b - a} kelime): “{parca[:90]}”", flush=True)
            yedek = mp3.with_name(f"tam_{k:02d}_atlanmis_{time.strftime('%Y%m%d_%H%M')}.mp3")
            shutil.copy(mp3, yedek)
            print(f"  ↳ grup sesi dinlemek için yedeklendi: ses/{yedek.name}", flush=True)
            m["yama_bekliyor"] = [[a, b, parca] for a, b, parca in atlanan]
        # grup sesi ve hizalaması yamadan ÖNCE kaydedilir: yama isteği düşerse (2026-11-03: GenAIPro "sunucu meşgul")
        # yeniden çalıştırmada grup sesi baştan üretilmez (≈20.000 kredi), yalnız bekleyen yama yeniden denenir
        meta.write_text(json.dumps(m, ensure_ascii=False), "utf-8")
    if m.get("yama_bekliyor"):
        m["yama"] = _sahne_yamasi(p, k, grup, [tuple(x) for x in m["yama_bekliyor"]])
        del m["yama_bekliyor"]
        meta.write_text(json.dumps(m, ensure_ascii=False), "utf-8")
    rapor.append(m)
    K, toplam = m["kelimeler"], m["sure"]
    araliklar = _sahne_araliklari(grup)
    sessiz, _ = hizalama._sessizlikler(mp3, en_kisa=0.08)
    rapor_notu = []
    kesim = [0.0]
    for (a0, a1), (b0, b1) in zip(araliklar, araliklar[1:]):
        son_a, bas_b = K[a1 - 1]["t"] + K[a1 - 1]["d"], K[b0]["t"]
        # iki sahne arasındaki duraklamanın ortası. Whisper zamanları bir bölgede ~0,5 sn kayabildiği için ±1,2 sn içinde
        # aranır; puan = sessizliğin uzunluğu − tahmini sınırdan uzaklık (paragraf arası uzun duraklama, virgül kısa)
        aday = []
        for s0, s1 in sessiz:
            if s1 > son_a - 1.2 and s0 < bas_b + 1.2:
                uzak = max(0.0, son_a - s1, s0 - bas_b)
                aday.append(((s1 - s0) - 0.5 * uzak, (s0 + s1) / 2))
        kesim.append(max(aday)[1] if aday else (son_a + bas_b) / 2)
    kesim.append(toplam)
    sinir_kaydi = set()           # başı düzeltilmiş sahneler (önceki sahnenin sınırı kaydırıldı)
    for j, (sh, (a0, a1)) in enumerate(zip(grup, araliklar)):
        bas, son = kesim[j], kesim[j + 1]
        hedef = d / f"{sh['id']}.mp3"
        if sh["id"] in (m.get("yama") or {}):
            # atlanan cümle yaması: sahne kendi ayrı sesiyle (grup sesinden kesilmez); tam metin gibi doğal duraklama
            # taşımadığı için zaman çizelgesi sahne başına standart boşluğu ekler (dogal: false)
            y = m["yama"][sh["id"]]
            shutil.copy(d / y["mp3"], hedef)
            (d / f"{sh['id']}.json").write_text(json.dumps(dict(
                metin=sh["metin"], ses=kim, sure=y["sure"], kelimeler=y["kelimeler"], dogal=False, parca=k, yama=True,
                hizalama=y["hizalama"]), ensure_ascii=False), "utf-8")
            rapor_notu.append(f"{sh['id']}: atlanan cümle yüzünden sahne ayrı seslendirildi ({y['karakter']:,} karakter)")
            continue
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(mp3), "-ss", f"{bas:.3f}", "-to", f"{son:.3f}",
                        "-c:a", "libmp3lame", "-q:a", "0", str(hedef)], check=True)
        kel = [dict(w, t=round(max(0.0, w["t"] - bas), 3)) for w in K[a0:a1]]
        yontem = m["hizalama"]
        if j in sinir_kaydi:
            # önceki sahnenin sınırı düzeltildi: grup zamanları bu bölgede güvenilmez, sahne kendi sesinde hizalanır
            kel2, yontem2, _ = hizalama.tam_hizala(hedef, sh["metin"], dil=p.dil)
            kel, yontem = (kel2, "whisper-sahne") if yontem2 == "whisper" else (kel2, "hece")
        elif yontem == "whisper" and hizalama.supheli_mi(kel, dil=p.dil):
            # uzun seste Whisper bu bölgede zamanı çökertmiş: sahnenin kendi kısa sesinde yeniden hizala
            kel2, yontem2, _ = hizalama.tam_hizala(hedef, sh["metin"], dil=p.dil)
            if yontem2 == "whisper" and not hizalama.supheli_mi(kel2, dil=p.dil):
                kel, yontem = kel2, "whisper-sahne"
            else:
                kel, yontem = hizalama.kelime_zamanlari(hedef, sh["metin"], p.dil), "hece"
            rapor_notu.append(f"{sh['id']}: zamanlar sahne sesinde yeniden hizalandı ({yontem})")
        # sahne sınırı denetimi (2026-11-01, Video 4 s097/s098: grup hizalaması bir bölgede sıkışınca s097'nin son
        # cümlesi s098'in sesine düşmüştü): sahne sesi ilk kelimeden çok önce başlıyor ya da son kelimeden sonra uzun
        # sürüyorsa sınır kaymış olabilir
        if kel and j + 1 < len(grup) and (son - bas) - (kel[-1]["t"] + kel[-1].get("d", 0.3)) > 2.5 and yontem != "hece":
            # sonraki sahnenin başı bu sahnenin sesine düşmüş (Video 4 s097/s098, Video 5 s113/s114): sahne kendi sesinde
            # hizalanır; son kelime orada da erken bitiyorsa sınır son kelimeden sonraki ilk sessizliğin ortasına çekilir
            if yontem == "whisper":
                kel2, yontem2, _ = hizalama.tam_hizala(hedef, sh["metin"], dil=p.dil)
                if yontem2 == "whisper" and not hizalama.supheli_mi(kel2, dil=p.dil):
                    kel, yontem = kel2, "whisper-sahne"
            bitis = bas + kel[-1]["t"] + kel[-1].get("d", 0.3)
            aday = [(s0 + s1) / 2 for s0, s1 in sessiz if s1 > bitis - 0.05 and s0 < bitis + 1.0]
            if yontem != "whisper" and son - bitis > 2.5 and aday:
                son = kesim[j + 1] = round(aday[0], 3)
                sinir_kaydi.add(j + 1)
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(mp3), "-ss", f"{bas:.3f}", "-to", f"{son:.3f}",
                                "-c:a", "libmp3lame", "-q:a", "0", str(hedef)], check=True)
                rapor_notu.append(f"{sh['id']}: sahne sınırı düzeltildi — sonraki sahnenin başı bu sahnenin sesine düşmüştü "
                                  f"(kesim {kesim[j + 1]:.2f} sn)")
        if kel:
            ilk, sonra = kel[0]["t"], (son - bas) - (kel[-1]["t"] + kel[-1].get("d", 0.3))
            if ilk > 1.5 or sonra > 2.5:
                rapor_notu.append(f"! {sh['id']}: sahne sınırı kaymış olabilir (ilk kelime {ilk:.1f} sn'de, son kelimeden "
                                  f"sonra {sonra:.1f} sn ses) — sahne sesini dinleyin, gerekirse kesimi elle düzeltin")
        # süre kesim aralığından: ffprobe mp3 başlığı yüzünden ~40 ms fazla gösterir (çözülen uzunluk = aralık)
        (d / f"{sh['id']}.json").write_text(json.dumps(dict(
            metin=sh["metin"], ses=kim, sure=round(son - bas, 3), kelimeler=kel, dogal=True, parca=k,
            aralik=[round(bas, 3), round(son, 3)], hizalama=yontem), ensure_ascii=False), "utf-8")
    m["notlar"] = rapor_notu


def _grup_metinleri(gruplar):
    return ["\n\n".join(sh["metin"].strip() for sh in g) for g in gruplar]


def _ses_gerekli(p, k, metin):
    """Bu grup için yeni ses üretilecek mi (önbellek anahtarı _grup_isle ile aynı)."""
    import hashlib
    anahtar = hashlib.sha1((seslendirme.kimlik() + "\n" + seslendirme.telaffuz_uygula(metin)).encode("utf-8")).hexdigest()[:16]
    meta, mp3 = p.yol("ses") / f"tam_{k:02d}.json", p.yol("ses") / f"tam_{k:02d}.mp3"
    m = json.loads(meta.read_text("utf-8")) if meta.exists() else {}
    return m.get("anahtar") != anahtar or not mp3.exists()


def _tam_metin(p, s):
    from concurrent.futures import ThreadPoolExecutor
    p.yol("ses").mkdir(exist_ok=True)
    sahneler = [sh for sh in s["sahneler"] if sh.get("metin", "").strip()]
    gruplar = _gruplar(sahneler, seslendirme.tam_azami_karakter())
    if A.SES_SAGLAYICI == "genaipro":
        # kredi bir kez, toplu denetlenir: yeniden üretilecek grupların karakter toplamı kalan krediyi aşmasın
        gerekli = sum(len(g) for k, g in enumerate(_grup_metinleri(gruplar)) if _ses_gerekli(p, k, g))
        if gerekli:
            kalan = seslendirme.genaipro_kredi()
            print(f"  GenAIPro: {gerekli:,} karakter seslendirilecek, kalan kredi {kalan:,}", flush=True)
            if kalan < gerekli:
                raise SystemExit(f"GenAIPro kredisi yetmiyor: {gerekli:,} gerekli, {kalan:,} kaldı.")
    rapor = []
    with ThreadPoolExecutor(len(gruplar)) as ex:
        for f in [ex.submit(_grup_isle, p, k, g, rapor) for k, g in enumerate(gruplar)]:
            f.result()
    return rapor


def sablon_denetimi(p, s):
    """Seslendirmeden ÖNCEKİ kapılar: şablon içerik koruması (hat/sablon.py) + Konu ver projesinde kaynaklı iddia tablosu
    (hat/iddia.py). Konu ver projesinde hata aşamayı durdurur; Metin ver projesinde (kullanıcının kelimeleri; iddia
    tablosu hazırlıkta denetlendi) ve deneme projesinde yalnız uyarır. Dönüş: şablon sonucu, "iddia" anahtarıyla."""
    import os
    import sablon
    from proje import PROJELER
    sd = sablon.denetle(s, PROJELER, slug=p.slug)
    sd["iddia"] = None
    if p.mod != "metin":
        import iddia
        sd["iddia"] = iddia.denetle(p, s)
    kati = p.mod != "metin" and not p.d.get("deneme")
    hatalar = []
    if kati and os.environ.get("HAT_SABLON_GEC") != "1":
        hatalar += [f"Şablon: {h}" for h in sd["hatalar"]]
    if kati and sd["iddia"] and os.environ.get("HAT_IDDIA_GEC") != "1":
        hatalar += [f"İddia: {h}" for h in sd["iddia"]["hatalar"]]
    if kati and os.environ.get("HAT_SABLON_GEC") != "1":         # vuruş planı (stil_rehberi §4c, hat/matematik.py)
        import matematik
        hatalar += [f"Vuruş: {h}" for h in matematik.vurus_alan_hatalari(s)]
    if hatalar:
        kisa = hatalar[:25] + ([f"… ve {len(hatalar) - 25} satır daha"] if len(hatalar) > 25 else [])
        raise SystemExit("Seslendirme öncesi denetim — senaryo seslendirilmedi:\n  - " + "\n  - ".join(kisa)
                         + ("\nŞablon uyarıları:\n  - " + "\n  - ".join(sd["uyarilar"]) if sd["uyarilar"] else ""))
    return sd


def seslendir(p, s):
    """Sahneleri seçili sağlayıcıyla seslendirir; tam metin sağlayıcısında hizalama raporunu döndürür."""
    seslendirme.dil_ayarla(p.dil)
    if seslendirme.tam_metin_mi():
        return _tam_metin(p, s)
    asyncio.run(_hepsi(p, s))
    return None


def ses_eksik(p, s):
    """Sesi (ses/<id>.json) olmayan sesli sahnelerin id'leri."""
    return [sh["id"] for sh in s["sahneler"] if sh.get("metin", "").strip() and not p.yol("ses", f"{sh['id']}.json").exists()]


def ses_sonra(p):
    """proje.json → "ses_sonra": true (2026-11-18, kullanıcı kararı; GPU başka hattayken): senaryo aşaması seslendirmeden
    biter (tahmini zamanla özet), ses önizleme render'ının başında üretilir. Görsel aşaması sese bağlı değildir."""
    return bool(p.d.get("ses_sonra"))


def calistir(p):
    s = yukle(p)
    dogrula(s)
    sd = sablon_denetimi(p, s)
    seslendirme.dil_ayarla(p.dil)
    if p.mod == "metin":                 # Metin ver: kullanıcının kelimeleri seslendirmeden önce bir kez daha denetlenir
        from asamalar import hazirlik
        hazirlik.butunluk(p, s)
    ses_rapor = None
    ertelendi = ses_sonra(p) and bool(ses_eksik(p, s))
    if ertelendi:
        from asamalar.hazirlik import tahmini_ogeler
        ogeler, toplam = tahmini_ogeler(s, p.dil)
        print("  seslendirme önizlemeye ertelendi (proje.json → ses_sonra); süreler tahmini", flush=True)
    else:
        ses_rapor = seslendir(p, s)
        from motor.zaman import zaman_cizelgesi
        ogeler, toplam = zaman_cizelgesi(p, s)
    kelime = sum(len(sh.get("metin", "").split()) for sh in s["sahneler"])
    konusma = sum(o["ses_sure"] for o in ogeler if o.get("ses_sure"))
    wpm = kelime / (konusma / 60) if konusma else 0
    satirlar = [f"# {s.get('baslik', p.slug)} — senaryo özeti", "",
                f"- Toplam süre: **{int(toplam // 60)}:{int(toplam % 60):02d}**  ·  {len(s['sahneler'])} sahne  ·  "
                f"{kelime} kelime  ·  {wpm:.0f} kelime/dk (hedef {A.hedef_wpm(p.dil)[0]}–{A.hedef_wpm(p.dil)[1]})"
                + ("  ·  **TAHMİNİ** (ses önizlemeden önce üretilecek)" if ertelendi else ""),
                "- Seslendirme: **ertelendi** (proje.json → ses_sonra); önizleme aşamasının başında üretilir, gerçek süre "
                "ve kelime/dk orada ölçülür" if ertelendi else
                f"- Seslendirme: `ses/` klasöründe (sahne başına bir mp3)" + (
                    f" — tam metin, {len(ses_rapor)} istek; hizalama: "
                    + ", ".join(f"{r['hizalama']} (eşleşme %{r['oran'] * 100:.0f})" for r in ses_rapor) if ses_rapor else ""), "",
                "| Başlangıç | Sahne | Tip | Süre | Medya | Metin |", "|---|---|---|---|---|---|"]
    for o in ogeler:
        sh = o["sahne"]
        if sh.get("tip") == "son":
            continue
        medya = ", ".join(f"{m['tur']}: {m.get('sorgu', m.get('kutuphane_id'))}" for m in sh.get("medya", []))
        satirlar.append(f"| {int(o['bas'] // 60)}:{o['bas'] % 60:04.1f} | {sh['id']} | {sh['tip']}"
                        f"{' ⚡' if sh.get('flas') else ''} | {o['sure']:.1f} sn | {medya} | {sh.get('metin', '')} |")
    denetim, uyarilar = rehber_denetimi(s, ogeler, toplam, wpm, p.dil)
    from motor.zaman import ritim_denetimi
    ritim, ritim_uyari, ritim_hata = ritim_denetimi(ogeler)
    uyarilar += ritim_uyari
    uyarilar += [f"Şablon: {x}" for x in sd["hatalar"] + sd["uyarilar"]]
    idd = sd.get("iddia")
    if idd:
        uyarilar += [f"İddia: {x}" for x in idd["hatalar"] + idd["uyarilar"]]
    import matematik
    mat, mat_uyari = matematik.senaryo_denetimi(s, ogeler, toplam, p.dil)
    uyarilar += [f"Matematik: {x}" for x in mat_uyari]
    satirlar[3:3] = ["", "## Şablon denetimi (YPP: tekrar eden içerik)", *[f"- {d}" for d in sd["satirlar"]], "",
                     *(["## İddia tablosu (iddialar.json)", *[f"- {d}" for d in idd["satirlar"]], ""] if idd else []),
                     "## Senaryo matematiği (36 referans videonun formülü; referans_notlari/kanal_analizi_2026-11-17/"
                     "MATEMATIK.md)", *[f"- {d}" for d in mat], "",
                     "## Stil rehberi denetimi", *[f"- {d}" for d in denetim], "",
                     "## Plan ritmi denetimi", "Montaj dışı en kısa plan: film 1,2 sn, fotoğraf 1,5 sn (sahne sonu dahil); "
                     "2 sn'den kısa en çok 2 plan art arda; 1 sn altı yalnız `\"sayim\": true` sahnede. ⚠ satırlarını "
                     "ipucuyla ya da `atla` ile elle düzelt; ✂ satırlarını render'da güvenlik ağı düşürür.", *ritim, ""]
    p.yol("senaryo_ozet.md").write_text("\n".join(satirlar), "utf-8")
    if ritim_hata:
        raise SystemExit("İpucu sırası ters (senaryo_ozet.md → Plan ritmi denetimi):\n  - " + "\n  - ".join(ritim_hata))
    ozet = dict(dosyalar=["senaryo_ozet.md", "ses/"], toplam_sure=round(toplam, 1), uyarilar=uyarilar)
    if ses_rapor:
        ozet["sure_rapor"] = "Seslendirme: " + "; ".join(
            f"{r['karakter']} karakter tek istek, ses {r['tts_sn']} sn, hizalama ({r['hizalama']}, eşleşme "
            f"%{r['oran'] * 100:.0f}) {r['hizalama_sn']} sn" for r in ses_rapor)
        ozet["uyarilar"] = uyarilar + [f"Hizalama hece yöntemine düştü (parça {k})" for k, r in enumerate(ses_rapor)
                                       if r["hizalama"] != "whisper"] + [n for r in ses_rapor for n in r.get("notlar", [])]
    return ozet


# Dile göre denetim kalıpları. Almanca değerler GEÇİCİ: Almanca referans kanallar analiz edilince güncellenecek.
DENETIM_DIL = {
    "tr": dict(duzeltme=r"\bdeğil(?:di|dir)?\b[.,;:]", duzeltme_ad="“…değil(di). …” düzeltme hamlesi",
               cta=r"abone|yorum", cta_orta=r"abone ol|yorumlara yaz"),
    "de": dict(duzeltme=r"\bsondern\b|\b(?:nicht|kein\w*)\b[^.!?]{0,80}[.;:]\s+(?:Es|Sie|Er|Das)\s+(?:war|ging|lag)\b",
               duzeltme_ad="„nicht … sondern …“ düzeltme hamlesi",
               cta=r"abonnier|Kommentar|Glocke", cta_orta=r"abonniert|in die Kommentare"),
    # İngilizce: 11 referans transkriptinden (2026-11-07, referans_notlari/olcum_2026-11-07.md). Düzeltme kalıbı
    # "X, not Y" ve "not just" biçimlerini de sayar (elle sayımda bunlar düzeltmelerin yarısı).
    "en": dict(duzeltme=r"\bbut\s+rather\b|\b(?:not|wasn't|weren't|isn't|didn't)\b[^.!?]{0,80}[.;:]\s+"
                        r"(?:It|He|She|They|This|That)\s+(?!not\b)\w+|,\s+not\s+(?!only\b|even\b)\w+|\bnot\s+just\b"
                        r"|\bnot\b[^.!?;:]{0,60},\s+but\b|\bnot\s+\w+\s+but\b",
               duzeltme_ad="“It wasn't … It was …” / “X, not Y” düzeltme hamlesi",
               cta=r"subscribe|comment|bell|a like", cta_orta=r"subscribe|in the comments",
               ort=(13.5, 17.5, "14–17"), kisa=(0.08, 0.20, "%10–16"), uzun=(0.12, "%15–20"), soru=0.03,
               duzeltme_az=12),
}


# İngilizce çift okunuşlu kelimeler (diğer kanalın kalite listesi madde 23: izleyici "bow"un üç ayrı okunuşunu yakaladı).
# Tarih anlatımında sık geçenler; bağlam okunuşu zorlamıyorsa seslendirme yanlış vurguyla okuyabilir.
CIFT_OKUNUS = ("lead", "read", "live", "wound", "tear", "tears", "close", "wind", "bow", "object", "present", "record",
               "refuse", "minute", "desert", "content", "conduct", "project", "produce", "invalid", "row", "sow", "bass",
               "polish", "august")


def cift_okunus(s):
    """[(kelime, sahne)] — çift okunuşlu kelimelerin ilk geçişleri (August ay adı olarak büyük harfle geçiyorsa atlanır)."""
    import re
    bulunan, gorulen = [], set()
    for sh in s.get("sahneler", []):
        for m in re.finditer(r"\b[A-Za-z]+\b", sh.get("metin", "") or ""):
            w = m.group(0)
            lw = w.lower()
            if lw in CIFT_OKUNUS and lw not in gorulen and not (lw == "august" and w[0].isupper()) \
                    and not (lw == "polish" and w[0].isupper()):
                gorulen.add(lw); bulunan.append((lw, sh.get("id", "?")))
    return bulunan


# Anlatıcı sesi "we" + araştırmacı (kimlik C, 2026-11-18): "I" yok, "you" ≤ 1/dk. Tırnak içi alıntılar sayılmaz.
# "World War I", "Henry I", "Book I" gibi Roma rakamları: büyük harfli bir adın hemen ardından gelen "I" atlanır.
CUMLE_BASI = {"and", "but", "so", "then", "when", "if", "here", "now", "yet", "because", "as", "what", "this", "that",
              "today", "still", "once", "where", "after", "before", "perhaps", "maybe", "which", "who", "while"}
SEN_SINIR = 1.0                                           # "you" / dakika


def zamir_sayimi(metin):
    """(birinci tekil geçişleri listesi, "you" sayısı) — tırnak içi alıntılar hariç."""
    import re
    m = re.sub(r"“[^”]*”|\"[^\"]*\"", " ", (metin or "").replace("’", "'"))
    ben = []
    for x in re.finditer(r"(?:(\S+)\s+)?\b(I(?:'m|'ve|'ll|'d)?|[Mm]e|[Mm]y|[Mm]yself)\b", m):
        on, z = x.group(1), x.group(2)
        if z == "I" and on:
            o = on.strip(",;:()—–-")
            if o[:1].isupper() and not on.endswith((".", "!", "?", ":")) and o.lower() not in CUMLE_BASI:
                continue                                  # Roma rakamı: "War I", "Henry I"
        ben.append(z)
    sen = len(re.findall(r"\b[Yy]ou(?:'re|'ve|'ll|'d)?\b|\b[Yy]our(?:s|self|selves)?\b", m))
    return ben, sen


# Bölüm adı "hesap kalemi" (kimlik C, 2026-11-18): satir1 = kalem etiketi (FUEL, GRAIN …), satir2 = somut başlık ≤ 40.
KALEM_BOS_AD = r"^(?:the )?(?:rise|fall|beginning|end|problem|introduction|conclusion|aftermath|background)\b|\bproblems?$"
KALEM_BASLIK_EN_COK = 40


def kalem_hatalari(s):
    """[(sahne id, sorun)] — bölüm kartlarının hesap kalemi biçimine uymayan yerleri."""
    import re
    sorun = []
    for sh in s.get("sahneler", []):
        if sh.get("tip") != "baslik":
            continue
        sid, k, b = sh.get("id", "?"), (sh.get("satir1") or "").strip(), (sh.get("satir2") or "").strip()
        if not k or not b:
            sorun.append((sid, "kalem etiketi (satir1) ve başlık (satir2) ikisi de gerekli")); continue
        if re.match(r"^(?:PART|CHAPTER|SECTION)\b", k, re.I):
            sorun.append((sid, f"“{k}” — bölüm numarası etiketi değil, kalem (FUEL, GRAIN …)"))
        elif len(k.split()) > 2 or k != k.upper():
            sorun.append((sid, f"“{k}” — kalem etiketi tek ya da iki kelime, büyük harf"))
        if len(b) > KALEM_BASLIK_EN_COK:
            sorun.append((sid, f"başlık {len(b)} karakter (≤ {KALEM_BASLIK_EN_COK})"))
        if re.search(KALEM_BOS_AD, b, re.I):
            sorun.append((sid, f"“{b}” — boş ad; somut nesne, mümkünse rakam ya da tarih"))
    return sorun


def rehber_denetimi(s, ogeler, toplam, wpm, dil="tr"):
    """stil_rehberi.md §3–§9'daki ölçülebilir hedefleri kontrol eder. (satırlar, uyarılar) döndürür."""
    k = DENETIM_DIL.get(dil, DENETIM_DIL["tr"])
    hedef = A.hedef_wpm(dil)
    gecici = "" if A.HEDEF_WPM_OLCULDU.get(dil) else f" — geçici hedef, {A.DIL_ADLARI.get(dil, dil)} referanslar ölçülünce güncellenecek"
    import re
    metin = " ".join(sh.get("metin", "") for sh in s["sahneler"])
    cumleler = [c for c in re.split(r"(?<=[.!?…])\s+", metin) if c.strip()]
    soru = sum(c.rstrip().endswith("?") for c in cumleler)
    ort = sum(len(c.split()) for c in cumleler) / max(1, len(cumleler))
    kisa = sum(len(c.split()) <= 6 for c in cumleler) / max(1, len(cumleler))
    uzun = sum(len(c.split()) >= 25 for c in cumleler) / max(1, len(cumleler))
    o_a, o_u, o_y = k.get("ort", (9, 14, "10–13"))
    k_a, k_u, k_y = k.get("kisa", (0.10, 1.0, "~%16"))
    soru_azami = k.get("soru", 0.025)
    duz_az = k.get("duzeltme_az", 10)
    duzeltme = len(re.findall(k["duzeltme"], metin, re.I))
    flas = sum(1 for sh in s["sahneler"] if sh.get("flas"))
    planlar = [pl["sure"] for o in ogeler for pl in o.get("planlar", [])]
    plan_med = sorted(planlar)[len(planlar) // 2] if planlar else 0
    uzun_video = toplam > 600
    son = next((o for o in reversed(ogeler) if o.get("ses_bas") is not None), None)
    cta_sonda = bool(son and re.search(k["cta"], son["sahne"].get("metin", ""), re.I))
    cta_ortada = [o["sahne"]["id"] for o in ogeler[:-1] if o is not son and o.get("ses_bas") is not None
                  and re.search(k["cta_orta"], o["sahne"].get("metin", ""), re.I)]
    kontroller = [
        (hedef[0] <= wpm <= hedef[1] + 10, f"Anlatım hızı {wpm:.0f} kelime/dk (hedef {hedef[0]}–{hedef[1]}{gecici})"),
        (o_a <= ort <= o_u, f"Ortalama cümle {ort:.1f} kelime (hedef {o_y})"),
        (k_a <= kisa <= k_u, f"Kısa yumruk cümle (≤6 kelime) oranı %{kisa * 100:.0f} (hedef {k_y})"),
        *([(uzun >= k["uzun"][0], f"Uzun cümle (≥25 kelime) oranı %{uzun * 100:.0f} (hedef {k['uzun'][1]})")]
          if "uzun" in k else []),
        (soru / max(1, len(cumleler)) <= soru_azami, f"Soru cümlesi {soru} adet, %{soru / max(1, len(cumleler)) * 100:.1f} (hedef ≤%{soru_azami * 100:.0f}, bölüm açar)"),
        (not uzun_video or duzeltme >= duz_az, f"{k['duzeltme_ad']} {duzeltme} (uzun videoda ≥{duz_az})"),
        (not uzun_video or 3 <= flas <= 5, f"Flaş geçişi {flas} (uzun videoda 3–5, yalnızca büyük bölüm başlarında)"),
        (not planlar or plan_med <= 6.5, f"Arşiv planı medyanı {plan_med:.1f} sn (hedef ~4,8; bir medya ≈ 5 sn anlatım)"),
        (not uzun_video or cta_sonda, "CTA son sahnede" if cta_sonda else "Son sahnede CTA yok (yorum + abone çağrısı son 20–35 sn'de olmalı)"),
        (not cta_ortada, "Ortada CTA yok" if not cta_ortada else f"Ortada CTA var: {', '.join(cta_ortada)} (rehber: yalnızca sonda)"),
    ]
    acilis = A.KIMLIKLER.get(A.KIMLIK, {}).get("acilis")
    if acilis:
        ilk = next((sh for sh in s["sahneler"]), {})
        kontroller.append((ilk.get("tip") == acilis,
                           f"Açılış: ilk sahne `{acilis}`" if ilk.get("tip") == acilis else
                           f"Açılış ritüeli yok: ilk sahne `{acilis}` olmalı (kanal_kimligi/KIMLIK.md; kayıt no, tarih, yer)"))
        if acilis == "dosya" and ilk.get("tip") == "dosya":
            kontroller.append((bool(ilk.get("alt")), "Defter satırı var" if ilk.get("alt") else
                               "Defter satırı yok: açılışın `alt` alanı \"Book II · The Second World War\" biçiminde olmalı "
                               "(KIMLIK.md → Seri biçimi)"))
    cta_tip = A.KIMLIKLER.get(A.KIMLIK, {}).get("cta")
    if cta_tip and son is not None:
        ok = son["sahne"].get("tip") == cta_tip
        kontroller.append((ok, f"CTA ritüeli: son sesli sahne `{cta_tip}`" if ok else
                           f"CTA ritüeli yok: son sesli sahne `{cta_tip}` olmalı (iki aday dosya, yorumda 1 ya da 2; "
                           "KIMLIK.md → CTA)"))
    if A.KIMLIKLER.get(A.KIMLIK, {}).get("anlatici") == "we" and dil == "en":
        ben, sen = zamir_sayimi(metin)
        dk_sen = sen / max(toplam / 60, 1e-6)
        kontroller.append((not ben, "Anlatıcı sesi: “I” yok" if not ben else
                           f"Anlatıcı sesi: birinci tekil {len(ben)} kez ({', '.join(sorted(set(ben)))}); kanal sesi "
                           "“we” + araştırmacı, uydurma kişisel deneyim yok (KIMLIK.md)"))
        kontroller.append((dk_sen <= SEN_SINIR, f"“you” {dk_sen:.1f}/dk (sınır {SEN_SINIR:g})" if dk_sen <= SEN_SINIR else
                           f"“you” {dk_sen:.1f}/dk — sınır {SEN_SINIR:g}; yalnız belgeyi / ekranı işaret ederken (KIMLIK.md)"))
    if A.KIMLIKLER.get(A.KIMLIK, {}).get("bolum_adi") == "kalem" and any(sh.get("tip") == "baslik" for sh in s["sahneler"]):
        ks = kalem_hatalari(s)
        kontroller.append((not ks, "Bölüm adları hesap kalemi biçiminde" if not ks else
                           "Bölüm adı biçimi (KIMLIK.md → hesap kalemi): " + "; ".join(f"{i}: {m}" for i, m in ks[:5])))
    kapanis = A.KIMLIKLER.get(A.KIMLIK, {}).get("kapanis")
    if kapanis:
        sonlar = [sh.get("tip") for sh in s["sahneler"][-3:]]
        kontroller.append((kapanis in sonlar, f"Kapanış: `{kapanis}` sahnesi sonda" if kapanis in sonlar else
                           f"Kapanış ritüeli yok: son üç sahneden biri `{kapanis}` olmalı (son hikâye cümlesinden hemen sonra, "
                           "CTA'dan önce; KIMLIK.md → Mühür)"))
    if dil == "en":
        co = cift_okunus(s)
        kontroller.append((not co, "Çift okunuşlu kelime yok" if not co else
                           "Çift okunuşlu kelime (seslendirme yanlış okuyabilir; bağlamı netleştir ya da eşanlamlı kullan): "
                           + ", ".join(f"{w} ({sid})" for w, sid in co[:12])))
    satirlar = [("✓ " if ok else "⚠ ") + yazi for ok, yazi in kontroller]
    return satirlar, [yazi for ok, yazi in kontroller if not ok]
