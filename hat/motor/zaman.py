# Zaman çizelgesi: sahne süreleri seslendirmeden, arşiv planları anlatımdaki ipucu kelimelerinden.
import json, re
from functools import lru_cache

import ayarlar as A


def tr_kucuk(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def ipucu_zamani(oge, ipucu, yedek):
    """ipucu kelimesinin (önek eşleşmesi) söylendiği an. "Fehlende#2" → ikinci geçişi (sayım cümlelerinde montaj)."""
    if ipucu:
        kok, _, sira = ipucu.partition("#")
        n = int(sira) if sira.isdigit() else 1
        # ı/i farkı yok sayılır: tr_kucuk İngilizce "Institute"u "ınstitute" yapıyordu, küçük harfli "institute" ipucu
        # hiç eşleşmiyordu (2026-11-18, rubber pilotu: I ile başlayan her ipucu yedek zamana düşüyordu)
        norm = lambda x: tr_kucuk(x).replace("ı", "i")
        for w in oge.get("kelimeler", []):
            if norm(w["w"]).startswith(norm(kok)):
                n -= 1
                if n == 0:
                    return oge.get("pad", A.PAD_ONCE) + w["t"]
    return yedek


SAYI_KELIME = {"eins": "1", "ein": "1", "zwei": "2", "drei": "3", "vier": "4", "fünf": "5", "sechs": "6", "sieben": "7",
               "acht": "8", "neun": "9", "zehn": "10", "elf": "11", "zwölf": "12", "zwanzig": "20", "hundert": "100",
               "tausend": "1000", "bir": "1", "iki": "2", "üç": "3", "dört": "4", "beş": "5", "altı": "6", "yedi": "7",
               "sekiz": "8", "dokuz": "9",          # Türkçe "on" (10) yok: İngilizce "on" ile karışır
               "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
               "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "twenty": "20", "hundred": "100",
               "thousand": "1000",
               # V9 denetimi (2026-11-11): yazıyla söylenen onlar eşleşmiyordu → grafik çubukları söylenmeden önce düşüyordu
               "thirteen": "13", "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
               "eighteen": "18", "nineteen": "19", "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60",
               "seventy": "70", "eighty": "80", "ninety": "90",
               "dreizehn": "13", "vierzehn": "14", "fünfzehn": "15", "sechzehn": "16", "siebzehn": "17",
               "achtzehn": "18", "neunzehn": "19", "dreißig": "30", "vierzig": "40", "fünfzig": "50", "sechzig": "60",
               "siebzig": "70", "achtzig": "80", "neunzig": "90"}
DOLGU = {"der", "die", "das", "den", "dem", "des", "und", "von", "vom", "auf", "mit", "ein", "eine", "einer", "im", "in",
         "zu", "zum", "am", "an", "als", "für", "ve", "bir", "ile", "için", "bu",
         "the", "of", "and", "a", "to", "on", "at", "for", "by", "from", "with", "as", "its", "was"}


def _norm(s):
    s = re.sub(r"[^\w]", "", tr_kucuk(s).replace("ı", "i"))     # eşleşme için ı/i farkı yok (BÜYÜK HARFLİ ekran yazısı)
    return SAYI_KELIME.get(s, s)


def metin_zamani(oge, metin, yedek=None, pencere=3.0):
    """Ekran yazısının (tarih, alt bant, rakam, grafik değeri, kart etiketi) anlatımda söylendiği aralık: (bas, son),
    sahne başına göre sn. Yazının anlamlı sözcükleri (sayılar dahil; "sechs" = 6, "2,6" = "26") sahne kelimeleriyle
    eşlenir; `pencere` sn içinde en çok eşleşmenin toplandığı yer seçilir. Eşleşme yoksa `yedek` döner."""
    hedef = {_norm(x) for x in re.split(r"[\s·/–\-]+", metin or "")}
    hedef = {h for h in hedef if h and h not in DOLGU and (h.isdigit() or len(h) >= 3)}
    kel = oge.get("kelimeler", [])
    if not hedef or not kel:
        return yedek

    def eslesir(w):
        n = _norm(w)
        return n in hedef or any(len(h) >= 5 and n.startswith(h[:max(5, len(h) - 2)]) for h in hedef)
    isabet = [i for i, w in enumerate(kel) if eslesir(w["w"])]
    if not isabet:
        return yedek
    en_iyi = max(([j for j in isabet if kel[i]["t"] <= kel[j]["t"] <= kel[i]["t"] + pencere] for i in isabet),
                 key=lambda g: (len({_norm(kel[j]["w"]) for j in g}), -kel[g[0]]["t"]))
    pad = oge.get("pad", A.PAD_ONCE)
    son = kel[en_iyi[-1]]
    return pad + kel[en_iyi[0]]["t"], pad + son["t"] + son.get("d", 0.3)


def kelime_basina_oturt(oge, t):
    """t'ye en yakın kelime başlangıcı (sahneye göre sn); kelime yoksa t."""
    kel = oge.get("kelimeler", [])
    if not kel:
        return t
    pad = oge.get("pad", A.PAD_ONCE)
    return min((pad + w["t"] for w in kel), key=lambda x: abs(x - t))


def zaman_cizelgesi(p, s):
    t, ogeler, kisa = 0.0, [], 0
    for sh in s["sahneler"]:
        meta = p.yol("ses", f"{sh['id']}.json")
        if sh.get("metin", "").strip():
            m = json.loads(meta.read_text("utf-8"))
            # tam metin seslendirmesinde sahne sesi doğal duraklamaları zaten içerir: sabit boşluk eklenmez
            once, sonra = (0.0, 0.0) if m.get("dogal") else (A.PAD_ONCE, A.PAD_SONRA)
            sure = once + m["sure"] + sonra
            o = dict(sahne=sh, bas=t, sure=sure, ses_bas=t + once, ses_sure=m["sure"], kelimeler=m["kelimeler"],
                     pad=once)
        else:
            varsayilan = {"dosya": A.DOSYA_SURE,
                          "muhur": A.MUHUR_SONRAKI_SURE if sh.get("sonraki") else A.MUHUR_SURE}.get(sh["tip"], A.BASLIK_SURE)
            o = dict(sahne=sh, bas=t, sure=float(sh.get("sure", varsayilan)), ses_bas=None, ses_sure=0, kelimeler=[])
        if sh["tip"] == "muhur":                      # kapanış mührü: eksik kayıt alanları açılış kartından gelir
            acilis = next((x for x in s["sahneler"] if x["tip"] == "dosya"), {})
            eksik = {k: acilis[k] for k in ("dosya", "tarih", "yer", "alt") if k in acilis and not sh.get(k)}
            if eksik:
                o["sahne"] = sh = {**sh, **eksik}
        if sh["tip"] == "baslik":                     # bölüm numarası (ızgara düzenli bölüm kartı, 2026-11-17)
            o["baslik_no"] = 1 + sum(1 for x in ogeler if x["sahne"]["tip"] == "baslik")
        if sh["tip"] == "arsiv":
            sayim = sh.get("sayim")
            o["planlar"] = planlar(o, 0 if sayim else kisa)
            son = len(o["planlar"]) - 1
            kisa = 0 if sayim else _kisa_dizi([pl["sure"] - (A.GECIS if k == son else 0)
                                               for k, pl in enumerate(o["planlar"])], kisa)
        else:
            kisa = _kisa_dizi([o["sure"]], kisa)
        ogeler.append(o)
        t += o["sure"]
    ogeler.append(dict(sahne=dict(id="son", tip="son"), bas=t, sure=A.SON_SURE, ses_bas=None, ses_sure=0, kelimeler=[]))
    return ogeler, t + A.SON_SURE


def _kisa_dizi(sureler, onceki=0):
    """Sondaki art arda kısa (< KISA_PLAN) plan sayısı; `onceki` önceki sahnelerden gelen dizi."""
    for d in sureler:
        onceki = onceki + 1 if d < A.KISA_PLAN else 0
    return onceki


def plan_en_kisa(sahne, m):
    """Montaj dışı en kısa plan: hareketli film 1,2 sn, fotoğraf 1,5 sn; sayım montajında (`"sayim": true`) 0,6 sn."""
    if sahne.get("sayim"):
        return A.PLAN_EN_KISA_MONTAJ
    return A.PLAN_EN_KISA_KLIP if m.get("tur") == "klip" else A.PLAN_EN_KISA_FOTO


def ham_kesmeler(o):
    """[(medya no, istenen kesme anı)]: ilk etkin medya sahne başında; diğerleri ipucu kelimesinden KESME_ONCE sn önce
    (görüntü sesi öncüler; referans ölçümü 2026-10-26: 0,1–0,3 sn), ipucu yoksa eşit aralığa en yakın kelime başında.
    `"atla": true` olan medya gösterilmez: önceki plan sürer (uzun bekleyiş; ritim çeşitliliği). Süre/sıra denetlenmez."""
    medya = o["sahne"]["medya"]
    etkin = [i for i, m in enumerate(medya) if not m.get("atla")] or [0]
    n = len(medya)
    kes = [(etkin[0], 0.0)]
    for i in etkin[1:]:
        yedek = kelime_basina_oturt(o, o["sure"] * i / n)
        kes.append((i, ipucu_zamani(o, medya[i].get("ipucu"), yedek) - A.KESME_ONCE))
    return kes


def planlar(o, onceki_kisa=0):
    """Arşiv sahnesini planlara böler (ham_kesmeler) ve ritim kuralının güvenlik ağını uygular: önceki planı türünün en
    kısa süresinin (plan_en_kisa) altına düşürecek ya da sahne sonuna o süreden yakın kesme düşer, önceki plan sürer;
    art arda kısa plan sınırını (montaj dışı KISA_ART_ARDA_AZAMI, sayımda SAYIM_PATLAMA_AZAMI) aşan kesme de kaldırılır.
    `onceki_kisa`: bu sahneden hemen önce art arda gelen kısa plan sayısı. Düşen medyalar o["dusen"]'e
    [(medya no, kesme anı, neden)] yazılır; asıl düzeltme senaryoda ipucularla yapılır (ritim_denetimi)."""
    sh = o["sahne"]
    medya = sh["medya"]
    secilen, dusen = [], []
    for i, t in ham_kesmeler(o):
        if not secilen:
            secilen.append((i, t)); continue
        oi, ot = secilen[-1]
        if t - ot < plan_en_kisa(sh, medya[oi]):
            dusen.append((i, t, f"önceki plan {max(0.0, t - ot):.2f} sn kalırdı"))
        elif o["sure"] - t < plan_en_kisa(sh, medya[i]):
            dusen.append((i, t, f"sahne sonuna {o['sure'] - t:.2f} sn kalıyordu"))
        else:
            secilen.append((i, t))
    azami = A.SAYIM_PATLAMA_AZAMI if sh.get("sayim") else A.KISA_ART_ARDA_AZAMI
    while len(secilen) > 1:
        sinir = [t for _, t in secilen] + [o["sure"]]
        dizi, bozan = onceki_kisa, None
        for k, (a, b) in enumerate(zip(sinir, sinir[1:])):
            dizi = dizi + 1 if b - a < A.KISA_PLAN else 0
            if dizi > azami:
                bozan = max(k, 1); break        # k. planın kesmesi kaldırılır (sahne başı kaldırılamaz → bir sonraki)
        if bozan is None:
            break
        dusen.append((*secilen.pop(bozan), "art arda kısa plan sınırı"))
    o["dusen"] = dusen
    sinirlar = [t for _, t in secilen] + [o["sure"] + A.GECIS]   # son plan sonraki sahneye geçiş boyunca da sürer
    pl = [dict(i=i, bas=a, sure=b - a) for (i, a), b in zip(secilen, sinirlar[1:])]
    for k in range(1, len(pl)):
        if cozulme_mi(o, pl[k - 1], pl[k]):
            pl[k]["cozulme"] = True
    return pl


CUMLE_SONU = re.compile(r"[.!?;:…][\"'”’)\]]*$")


def cozulme_mi(o, onceki, plan):
    """Plan geçişi çözülme mi (ayarlar: COZULME_*): kesme bir cümle sonuna düşüyorsa (ipucu kelimesinden önceki kelime
    noktalamayla bitiyor) ve iki plan da en az KISA_PLAN sürüyorsa. Sayım montajında hep kesme. Medyanın `"gecis"`
    alanı kararı zorlar. Kart planına geçiş render'da kesme kalır (kartın düşüşü kendi geçişidir)."""
    sh = o["sahne"]
    zorla = sh["medya"][plan["i"]].get("gecis")
    if zorla in ("kesme", "cozulme"):
        return zorla == "cozulme"
    if not A.COZULME_ACIK or sh.get("sayim") or min(onceki["sure"], plan["sure"]) < A.KISA_PLAN:
        return False
    kel, pad = o.get("kelimeler", []), o.get("pad", A.PAD_ONCE)
    if not kel:
        return False
    j = min(range(len(kel)), key=lambda n: abs(pad + kel[n]["t"] - (plan["bas"] + A.KESME_ONCE)))
    if j == 0:
        return False
    duraklama = kel[j]["t"] - kel[j - 1]["t"] - kel[j - 1].get("d", 0.3)
    return (j - 1) in cumle_sonlari(sh.get("metin", ""), tuple(w["w"] for w in kel)) or duraklama >= A.COZULME_DURAKLAMA


@lru_cache(512)
def cumle_sonlari(metin, kelimeler):
    """Cümle sonu olan kelimelerin sırası. Kelime zamanlarında noktalama yok: metnin belirteçleri kelimelere sırayla
    eşlenir (noktalamasız biçimleri aynıysa), eşleşmeyen belirteç atlanır."""
    bel = metin.split()
    sonlar, k = set(), 0
    for j, w in enumerate(kelimeler):
        hedef = _norm(w)
        for kk in range(k, min(k + 4, len(bel))):          # birkaç belirteç ileri bak (tire, sayı yazımı farkı)
            if _norm(bel[kk]) == hedef:
                if CUMLE_SONU.search(bel[kk]):
                    sonlar.add(j)
                k = kk + 1
                break
    return frozenset(sonlar)


def _zd(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def ritim_denetimi(ogeler):
    """Plan ritmi kuralını (ayarlar: PLAN_EN_KISA_*, KISA_ART_ARDA_AZAMI, SAYIM_*, ILK_DAKIKA_KESME) senaryonun ham
    kesmeleri üzerinde denetler: elle düzeltilecek ihlaller + güvenlik ağının düşüreceği medyalar.
    Dönüş: (satırlar, uyarılar, hatalar); ters ipucu sırası hatadır."""
    ihlal, hatalar, akis = [], [], []        # akis: (mutlak baş, süre, yuva, sayım mı), tüm görüntü planları sırayla
    for o in ogeler:
        sh = o["sahne"]
        if sh.get("tip") == "son":
            continue
        if sh.get("tip") != "arsiv":
            akis.append((o["bas"], o["sure"], sh["id"], False)); continue
        medya, kes = sh["medya"], ham_kesmeler(o)
        for k, (i, t) in enumerate(kes):
            yuva, m = f"{sh['id']}.{i}", medya[i]
            if k and m.get("ipucu") and ipucu_zamani(o, m["ipucu"], None) is None:
                ihlal.append(f"{_zd(o['bas'] + t)} {yuva}: ipucu “{m['ipucu']}” anlatımda yok (eşit aralık kullanıldı)")
            if k and t < kes[k - 1][1]:
                hatalar.append(f"{_zd(o['bas'] + t)} {yuva}: ipucu sırası ters (“{m.get('ipucu')}” önceki medyanın "
                               "ipucusundan önce söyleniyor)")
            son = k == len(kes) - 1
            sure = (o["sure"] if son else kes[k + 1][1]) - t
            en_kisa = plan_en_kisa(sh, m)
            if sure < en_kisa:
                ihlal.append(f"{_zd(o['bas'] + t)} {yuva} ({m.get('tur')}): {sure:.2f} sn"
                             + (" — sahne sonu" if son else "") + f" (en az {en_kisa:g})")
            akis.append((o["bas"] + t, sure, yuva, bool(sh.get("sayim"))))
    dizi = []
    for b, d, yuva, sayim in akis + [(None, 99.0, None, False)]:
        if d < A.KISA_PLAN and (not dizi or dizi[-1][3] == sayim):
            dizi.append((b, d, yuva, sayim)); continue
        if dizi:
            if not dizi[0][3] and len(dizi) > A.KISA_ART_ARDA_AZAMI:
                ihlal.append(f"{_zd(dizi[0][0])} {dizi[0][2]} … {dizi[-1][2]}: art arda {len(dizi)} kısa plan "
                             f"(< {A.KISA_PLAN:g} sn; en çok {A.KISA_ART_ARDA_AZAMI})")
            if dizi[0][3] and len(dizi) > A.SAYIM_PATLAMA_AZAMI:
                ihlal.append(f"{_zd(dizi[0][0])} {dizi[0][2]}: sayım patlaması {len(dizi)} plan (en çok {A.SAYIM_PATLAMA_AZAMI})")
            if dizi[0][3] and yuva and d < A.SAYIM_SONRASI_EN_AZ:
                ihlal.append(f"{_zd(b)} {yuva}: sayım montajından sonraki plan {d:.2f} sn (en az {A.SAYIM_SONRASI_EN_AZ:g})")
        dizi = [(b, d, yuva, sayim)] if d < A.KISA_PLAN else []
    dusen = [(o["bas"] + t, f"{o['sahne']['id']}.{i}", neden) for o in ogeler for i, t, neden in o.get("dusen", [])]
    kesme = sum(1 for o in ogeler if 0 < o["bas"] < 60) + sum(
        1 for o in ogeler for pl in o.get("planlar", [])[1:] if o["bas"] + pl["bas"] < 60)
    lo, hi = A.ILK_DAKIKA_KESME
    satirlar = ([f"- ❌ {h}" for h in hatalar] + [f"- ⚠ {x}" for x in ihlal]
                + [f"- ✂ güvenlik ağı düşürecek: {_zd(b)} {y} ({n})" for b, y, n in dusen]
                + [("- ✓ " if lo <= kesme <= hi else "- ⚠ ") + f"İlk 60 sn: {kesme} kesme (hedef {lo}–{hi})"])
    if not hatalar and not ihlal and not dusen:
        satirlar.insert(0, "- ✓ Ritim kuralına uymayan plan yok")
    uyarilar = [f"Plan ritmi: {len(ihlal)} ihlal, güvenlik ağı {len(dusen)} medyayı düşürüyor"] if ihlal or dusen else []
    if not lo <= kesme <= hi:
        uyarilar.append(f"İlk 60 sn: {kesme} kesme (hedef {lo}–{hi})")
    return satirlar, uyarilar, hatalar
