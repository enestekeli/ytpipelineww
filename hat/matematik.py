"""Senaryo matematiği: kelime zamanlı anlatım metninden zaman eğrileri, ritim ve yoğunluk ölçüleri (2026-11-17).

Girdi: kelime zamanları [[kelime, sn], …] (referans: referans_metinler/<id>/<id>.kelimeler.json, YouTube otomatik
altyazısı) + isteğe bağlı info.json (chapters, heatmap = YouTube "en çok tekrar izlenen" eğrisi, 100 dilim).
Çıktı: video başına ölçüler + DILIM (varsayılan 20) eşit zaman dilimi için eğriler; heatmap varsa dilim özellikleriyle
ilişki (video içinde z-puanı → havuzlanmış Spearman).

  python hat/matematik.py ref <id> [<id> …] [--cikti dosya.json]     # referans videoları ölç
  python hat/matematik.py ozet <olcum.json>                            # kanal/niş medyanları + eğri tablosu (Markdown)
  python hat/matematik.py vurus <vurus-klasörü>                        # vuruş haritalarından formül (SEMA.md şeması)

Not: ASR noktalaması ve büyük harfi yaklaşıktır; özel ad sayımı (büyük harfle başlayan, cümle başı olmayan kelime) kaba
bir göstergedir. Ölçüler karşılaştırma içindir, mutlak gerçek değil.
"""
import json, math, re, statistics as st, sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
REF = KOK / "referans_metinler"
DILIM = 20

SAYI_SOZ = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
            "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty",
            "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million", "billion", "trillion", "dozen",
            "half", "percent"}
PIVOT = {"but", "yet", "however", "instead", "still"}
DUZELTME = re.compile(r"\b(?:not|n't|never|no longer)\b", re.I)
SIZ = {"you", "your", "you're", "you've", "you'd", "you'll", "yourself"}
ATIF = re.compile(r"\b(?:wrote|said|told|according|recalled|declared|reported|testified|noted)\b", re.I)
CANLANDIRMA = re.compile(r"\b(?:imagine|picture (?:this|it)|think about (?:that|this))\b", re.I)
DUYGU = {"shocking", "staggering", "brutal", "terrifying", "devastating", "horrifying", "incredible", "remarkable",
         "desperate", "disturbing", "extraordinary", "unthinkable", "catastrophic", "cynical", "chilling"}
YIL = re.compile(r"^(?:1[0-9]{3}|20[0-2][0-9])s?$")
BUYUK_ISTISNA = {"I", "I'm", "I've", "I'd", "I'll", "OK", "Okay"}


def _temiz(w):
    return re.sub(r"^[^\w$%]+|[^\w%'’]+$", "", w).replace("’", "'")


def cumleler(kel):
    """[(baş_sn, [kelimeler])] — noktalama ile biten kelimede cümle biter."""
    sonuc, cur, bas = [], [], None
    for w, t in kel:
        if bas is None:
            bas = t
        cur.append(w)
        if re.search(r"[.!?…]['\"”’)]*$", w):
            sonuc.append((bas, cur)); cur, bas = [], None
    if cur:
        sonuc.append((bas, cur))
    return sonuc


def _sayi_mi(w):
    c = _temiz(w).lower()
    return bool(re.search(r"\d", c)) or c in SAYI_SOZ or c.endswith("%")


def video_olc(kel, sure=None, info=None, dilim=DILIM):
    if not kel:
        return None
    sure = sure or (kel[-1][1] + 2)
    cs = cumleler(kel)
    uz = [len(c) for _, c in cs]
    ilk_kelime = set()
    i = 0
    for _, c in cs:
        ilk_kelime.add(i); i += len(c)
    # kelime düzeyi özellikler
    gorulen_ad, ozellik = set(), []
    for k, (w, t) in enumerate(kel):
        c = _temiz(w)
        lc = c.lower()
        ad = bool(c[:1].isupper()) and k not in ilk_kelime and c not in BUYUK_ISTISNA and len(c) > 1
        yeni_ad = ad and lc not in gorulen_ad
        if ad:
            gorulen_ad.add(lc)
        ozellik.append(dict(t=t, sayi=_sayi_mi(w), yil=bool(YIL.match(c)), pivot=lc in PIVOT and k in ilk_kelime,
                            siz=lc in SIZ, ad=ad, yeni_ad=yeni_ad, duygu=lc in DUYGU, soru=w.endswith("?")))
    # cümle düzeyi
    cdetay = []
    for (bas, c) in cs:
        metin = " ".join(c)
        cdetay.append(dict(t=bas, n=len(c), soru=metin.rstrip().endswith("?"), duzeltme=bool(DUZELTME.search(metin)),
                           atif=bool(ATIF.search(metin)), canlandirma=bool(CANLANDIRMA.search(metin))))
    # kısa cümle zincirleri (≥2 art arda ≤6 kelime)
    zincir, run = 0, 0
    for c in cdetay:
        if c["n"] <= 6:
            run += 1
        else:
            zincir += run >= 2; run = 0
    zincir += run >= 2
    # duraklamalar
    bosluk = [kel[k + 1][1] - kel[k][1] for k in range(len(kel) - 1)]
    dk = sure / 60
    genel = dict(
        sure_sn=round(sure), kelime=len(kel), wpm=round(len(kel) / dk), cumle=len(cs),
        cumle_ort=round(st.mean(uz), 1), cumle_medyan=st.median(uz), cumle_std=round(st.pstdev(uz), 1),
        kisa_oran=round(sum(u <= 6 for u in uz) / len(uz), 3), uzun_oran=round(sum(u >= 25 for u in uz) / len(uz), 3),
        kisa_zincir_dk=round(zincir / dk, 2),
        sayi_dk=round(sum(o["sayi"] for o in ozellik) / dk, 2), yil_dk=round(sum(o["yil"] for o in ozellik) / dk, 2),
        soru_dk=round(sum(c["soru"] for c in cdetay) / dk, 2), pivot_dk=round(sum(o["pivot"] for o in ozellik) / dk, 2),
        duzeltme_dk=round(sum(c["duzeltme"] for c in cdetay) / dk, 2), siz_dk=round(sum(o["siz"] for o in ozellik) / dk, 2),
        yeni_ad_dk=round(sum(o["yeni_ad"] for o in ozellik) / dk, 2), atif_dk=round(sum(c["atif"] for c in cdetay) / dk, 2),
        duygu_dk=round(sum(o["duygu"] for o in ozellik) / dk, 2), canlandirma=sum(c["canlandirma"] for c in cdetay),
        bosluk_1sn_dk=round(sum(b > 1.0 for b in bosluk) / dk, 2),
    )
    # ilk 90 sn ile gövde karşılaştırması
    def aralik(a, b):
        ws = [o for o in ozellik if a <= o["t"] < b]
        cc = [c for c in cdetay if a <= c["t"] < b]
        d = max(1e-6, (b - a) / 60)
        return dict(wpm=round(len(ws) / d), cumle_ort=round(st.mean([c["n"] for c in cc]), 1) if cc else None,
                    sayi_dk=round(sum(o["sayi"] for o in ws) / d, 2), yeni_ad_dk=round(sum(o["yeni_ad"] for o in ws) / d, 2),
                    soru_dk=round(sum(c["soru"] for c in cc) / d, 2), siz_dk=round(sum(o["siz"] for o in ws) / d, 2))
    genel["kanca90"] = aralik(0, 90)
    genel["govde"] = aralik(90, sure * 0.9)
    # dilim eğrileri
    egri = []
    for j in range(dilim):
        a, b = sure * j / dilim, sure * (j + 1) / dilim
        r = aralik(a, b)
        cc = [c for c in cdetay if a <= c["t"] < b]
        r["kisa_oran"] = round(sum(c["n"] <= 6 for c in cc) / len(cc), 3) if cc else None
        r["pivot_dk"] = round(sum(o["pivot"] for o in ozellik if a <= o["t"] < b) / ((b - a) / 60), 2)
        r["yil_dk"] = round(sum(o["yil"] for o in ozellik if a <= o["t"] < b) / ((b - a) / 60), 2)
        egri.append(r)
    sonuc = dict(genel=genel, egri=egri)
    if info:
        ch = info.get("chapters") or []
        if ch:
            boy = [c["end_time"] - c["start_time"] for c in ch]
            sonuc["bolumler"] = dict(sayi=len(ch), ort_sn=round(st.mean(boy)), medyan_sn=round(st.median(boy)),
                                     ilk_sn=round(boy[0]), son_sn=round(boy[-1]),
                                     baslar_yuzde=[round(100 * c["start_time"] / sure, 1) for c in ch],
                                     adlar=[c.get("title") for c in ch])
        hm = info.get("heatmap") or []
        if hm:
            # heatmap'i dilimlere indir (ortalama yoğunluk)
            hd = []
            for j in range(dilim):
                a, b = sure * j / dilim, sure * (j + 1) / dilim
                v = [h["value"] for h in hm if h["start_time"] < b and h["end_time"] > a]
                hd.append(round(st.mean(v), 3) if v else None)
            sonuc["heatmap"] = hd
    return sonuc


def _rank(x):
    s = sorted(range(len(x)), key=lambda i: x[i])
    r = [0] * len(x)
    for k, i in enumerate(s):
        r[i] = k
    return r


def spearman(a, b):
    if len(a) < 5:
        return None
    ra, rb = _rank(a), _rank(b)
    ma, mb = st.mean(ra), st.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return round(num / den, 3) if den else None


def _z(v):
    m, s = st.mean(v), st.pstdev(v)
    return [(x - m) / s if s else 0.0 for x in v]


def heatmap_iliski(olcumler, haric_bas=1, haric_son=1):
    """Dilim özelliği ↔ heatmap: her videoda z-puanı, havuzlanmış Spearman. Baş/son dilimler (açılış zirvesi, kapanış
    düşüşü) hariç tutulur."""
    alanlar = ["wpm", "cumle_ort", "sayi_dk", "yeni_ad_dk", "soru_dk", "siz_dk", "kisa_oran", "pivot_dk", "yil_dk"]
    havuz = {a: ([], []) for a in alanlar}
    for o in olcumler:
        hm = o.get("heatmap")
        if not hm or None in hm:
            continue
        idx = list(range(haric_bas, len(hm) - haric_son))
        hz = _z([hm[i] for i in idx])
        for a in alanlar:
            v = [o["egri"][i].get(a) for i in idx]
            if None in v:
                continue
            vz = _z(v)
            havuz[a][0].extend(vz); havuz[a][1].extend(hz)
    return {a: dict(rho=spearman(x, y), n=len(x)) for a, (x, y) in havuz.items()}


def ref_olc(ids):
    out = []
    for vid in ids:
        d = REF / vid
        kel = json.loads((d / f"{vid}.kelimeler.json").read_text("utf-8"))
        info = json.loads((d / f"{vid}.info.json").read_text("utf-8")) if (d / f"{vid}.info.json").exists() else {}
        o = video_olc(kel, info.get("duration"), info)
        o.update(id=vid, kanal=info.get("channel"), baslik=info.get("title"), izlenme=info.get("view_count"),
                 tarih=info.get("upload_date"))
        out.append(o)
    return out


def ozet_md(olcumler):
    """Kanal ve niş medyanları + ortalama eğri + heatmap ilişkisi (Markdown)."""
    alanlar = ["wpm", "cumle_ort", "cumle_std", "kisa_oran", "uzun_oran", "kisa_zincir_dk", "sayi_dk", "yil_dk",
               "soru_dk", "pivot_dk", "duzeltme_dk", "siz_dk", "yeni_ad_dk", "atif_dk", "duygu_dk", "bosluk_1sn_dk"]
    kanallar = {}
    for o in olcumler:
        kanallar.setdefault(o["kanal"], []).append(o)
    md = ["| ölçü | " + " | ".join(f"{k} (n={len(v)})" for k, v in kanallar.items()) + f" | NİŞ (n={len(olcumler)}) |",
          "|---|" + "---|" * (len(kanallar) + 1)]
    for a in alanlar:
        sat = [st.median([o["genel"][a] for o in v]) for v in kanallar.values()]
        sat.append(st.median([o["genel"][a] for o in olcumler]))
        md.append(f"| {a} | " + " | ".join(f"{x:g}" for x in sat) + " |")
    md += ["", "**İlk 90 sn / gövde oranı (niş medyanı):**", ""]
    for a in ["wpm", "cumle_ort", "sayi_dk", "yeni_ad_dk", "soru_dk", "siz_dk"]:
        k = [o["genel"]["kanca90"][a] for o in olcumler if o["genel"]["kanca90"][a] is not None]
        g = [o["genel"]["govde"][a] for o in olcumler if o["genel"]["govde"][a] is not None]
        md.append(f"- {a}: kanca {st.median(k):g} · gövde {st.median(g):g}")
    md += ["", f"**Ortalama eğri ({DILIM} dilim; yoğun ölçüler medyan, seyrek olanlar — soru, siz, pivot — ortalama):**",
           "", "| % | wpm | cümle | kısa | sayı/dk | yıl/dk | yeni ad/dk | soru/dk | siz/dk | pivot/dk | heatmap |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    seyrek = {"soru_dk", "siz_dk", "pivot_dk"}
    for j in range(DILIM):
        def m(a):
            v = [o["egri"][j][a] for o in olcumler if o["egri"][j].get(a) is not None]
            return (st.mean(v) if a in seyrek else st.median(v)) if v else float("nan")
        hm = [o["heatmap"][j] for o in olcumler if o.get("heatmap") and o["heatmap"][j] is not None]
        md.append(f"| {j * 100 // DILIM}–{(j + 1) * 100 // DILIM} | {m('wpm'):.0f} | {m('cumle_ort'):.1f} | "
                  f"{m('kisa_oran'):.2f} | {m('sayi_dk'):.1f} | {m('yil_dk'):.1f} | {m('yeni_ad_dk'):.1f} | "
                  f"{m('soru_dk'):.2f} | {m('siz_dk'):.2f} | {m('pivot_dk'):.2f} | "
                  f"{(st.median(hm) if hm else float('nan')):.2f} |")
    hi = heatmap_iliski(olcumler)
    md += ["", "**Dilim özelliği ↔ tekrar izlenme (heatmap) ilişkisi** (video içi z-puanı, havuzlanmış Spearman; ilk ve "
           "son dilim hariç; |ρ| < 0,1 anlamsız sayılır):", ""]
    md += [f"- {a}: ρ = {v['rho']} (n = {v['n']})" for a, v in hi.items()]
    return "\n".join(md)


# ------------------------------------------------------------------ vuruş haritaları (vurus/<id>.json, SEMA.md)
def _yuzde(sn, sure):
    return None if sn is None or not sure else round(100 * sn / sure, 1)


def _q(v):
    """medyan [Ç1–Ç3] metni."""
    v = sorted(x for x in v if x is not None)
    if not v:
        return "–"
    if len(v) < 4:
        return f"{st.median(v):g}"
    q = st.quantiles(v, n=4)
    return f"{st.median(v):g} [{q[0]:g}–{q[2]:g}]"


def _hm_deger(hm, yuzde):
    """heatmap (100 nokta) değerinin video içi z-puanı, verilen yüzde konumda (±1 nokta ortalaması)."""
    if not hm or yuzde is None:
        return None
    v = [h["value"] for h in hm]
    m, s = st.mean(v), st.pstdev(v)
    i = min(len(v) - 1, max(0, int(yuzde)))
    yakin = v[max(0, i - 1):i + 2]
    return round((st.mean(yakin) - m) / s, 2) if s else None


def vurus_ozet(klasor):
    """vurus/<id>.json dosyalarından kanal ve niş formülü (Markdown)."""
    vs = []
    for f in sorted(Path(klasor).glob("*.json")):
        try:
            v = json.loads(f.read_text("utf-8"))
        except ValueError:
            continue
        info_yol = REF / v["id"] / f"{v['id']}.info.json"
        info = json.loads(info_yol.read_text("utf-8")) if info_yol.exists() else {}
        v["_kanal"], v["_hm"] = info.get("channel", "?"), info.get("heatmap")
        v["sure_sn"] = v.get("sure_sn") or info.get("duration")
        vs.append(v)
    kanallar = {}
    for v in vs:
        kanallar.setdefault(v["_kanal"], []).append(v)
    gruplar = list(kanallar.items()) + [("NİŞ", vs)]

    def olcu(v):
        S = v["sure_sn"]
        bol = v.get("bolumler") or []
        bas = [b.get("bas_sn") for b in bol if b.get("bas_sn") is not None]
        boy = [b - a for a, b in zip(bas, bas[1:] + [S])]
        govde = [b for b in bol if b.get("tur") not in ("cta", "kapanis")]
        bitis = [b.get("bitis") for b in govde[:-1] if b.get("bitis")]
        tez = sorted(x for x in (v.get("tez_tekrarlari_sn") or []) if x is not None)
        to = [t for t in (v.get("tohum_odeme") or []) if t.get("tohum_sn") is not None and t.get("odeme_sn") is not None]
        kisi = [k.get("sn") for k in (v.get("kisi_tanitimlari") or []) if k.get("sn") is not None]
        va = v.get("vaat") or {}
        cta = v.get("cta") or {}
        return dict(
            kanca_bitis=_yuzde((v.get("kanca") or {}).get("bitis_sn"), S),
            kanca_sn=(v.get("kanca") or {}).get("bitis_sn"),
            ilk_ima=_yuzde(va.get("ilk_ima_sn"), S), acik_soru=_yuzde(va.get("acik_soru_sn"), S),
            ilk_cevap=_yuzde(va.get("ilk_cevap_sn"), S), tam_cevap=_yuzde(va.get("tam_cevap_sn"), S),
            doruk=_yuzde(v.get("doruk_sn"), S),
            karsi_tez=_yuzde(min(v.get("karsi_tez_sn") or [None], key=lambda x: x or 9e9), S),
            bugun=_yuzde(min(v.get("bugune_bag_sn") or [None], key=lambda x: x or 9e9), S),
            cta_bas=_yuzde(cta.get("bas_sn"), S), cta_sn=cta.get("sure_sn"),
            bolum_sayi=len(bol), bolum_boy_sn=st.median(boy) if boy else None,
            bolum_dk_basina=round(len(bol) / (S / 60), 2) if S else None,
            ucurum_oran=round(sum(b in ("ucurum", "soru", "pivot") for b in bitis) / len(bitis), 2) if bitis else None,
            tez_sayi=len(tez), tez_aralik_sn=st.median([b - a for a, b in zip(tez, tez[1:])]) if len(tez) > 1 else None,
            tohum_sayi=len(to), tohum_mesafe_yuzde=st.median([_yuzde(t["odeme_sn"] - t["tohum_sn"], S) for t in to]) if to else None,
            kisi_sayi=len(kisi), kisi_ilk_ceyrek=round(sum(k < S / 4 for k in kisi) / len(kisi), 2) if kisi else None,
            merdiven=len(v.get("rakam_merdivenleri") or []),
            hm_doruk=_hm_deger(v["_hm"], _yuzde(v.get("doruk_sn"), S)),
            hm_tam_cevap=_hm_deger(v["_hm"], _yuzde(va.get("tam_cevap_sn"), S)),
            hm_bolum_bas=st.mean([x for x in (_hm_deger(v["_hm"], _yuzde(b, S)) for b in bas[1:]) if x is not None] or [0])
            if v["_hm"] and len(bas) > 1 else None,
        )
    alanlar = [("kanca_sn", "kanca bitişi (sn)"), ("kanca_bitis", "kanca bitişi (%)"), ("ilk_ima", "vaadin ilk iması (%)"),
               ("acik_soru", "sorunun açıkça sorulması (%)"), ("ilk_cevap", "ilk kısmi cevap (%)"),
               ("tam_cevap", "asıl cevap (%)"), ("doruk", "doruk / en büyük ifşa (%)"), ("karsi_tez", "karşı tez (%)"),
               ("bugun", "bugüne ilk bağ (%)"), ("cta_bas", "CTA başlangıcı (%)"), ("cta_sn", "CTA süresi (sn)"),
               ("bolum_sayi", "bölüm sayısı"), ("bolum_boy_sn", "bölüm uzunluğu (sn, medyan)"),
               ("bolum_dk_basina", "bölüm / dakika"), ("ucurum_oran", "uçurum/soru/pivotla biten bölüm oranı"),
               ("tez_sayi", "tez tekrarı (adet)"), ("tez_aralik_sn", "tez tekrar aralığı (sn)"),
               ("tohum_sayi", "tohum–ödeme çifti"), ("tohum_mesafe_yuzde", "tohum→ödeme mesafesi (% süre)"),
               ("kisi_sayi", "tanıtılan kişi"), ("kisi_ilk_ceyrek", "kişilerin ilk çeyrekte tanıtılma oranı"),
               ("merdiven", "rakam merdiveni (adet)"), ("hm_doruk", "heatmap z @ doruk"),
               ("hm_tam_cevap", "heatmap z @ asıl cevap"), ("hm_bolum_bas", "heatmap z @ bölüm başları (ort.)")]
    olc = {k: [olcu(v) for v in g] for k, g in gruplar}
    md = ["| vuruş | " + " | ".join(f"{k} (n={len(g)})" for k, g in gruplar) + " |", "|---|" + "---|" * len(gruplar)]
    for a, ad in alanlar:
        md.append(f"| {ad} | " + " | ".join(_q([o[a] for o in olc[k]]) for k, _ in gruplar) + " |")
    # kanca türleri ve bölüm türlerinin konumu
    md += ["", "**Kanca türleri:** " + ", ".join(f"{t} {n}" for t, n in sorted(
        _say((v.get("kanca") or {}).get("tur") for v in vs).items(), key=lambda x: -x[1]))]
    turler = {}
    for v in vs:
        for b in v.get("bolumler") or []:
            if b.get("bas_sn") is not None and b.get("tur"):
                turler.setdefault(b["tur"], []).append(_yuzde(b["bas_sn"], v["sure_sn"]))
    md += ["", "**Bölüm türlerinin başladığı yer (% süre, medyan [Ç1–Ç3], adet):**", ""]
    md += [f"- {t}: {_q(p)} · {len(p)}" for t, p in sorted(turler.items(), key=lambda x: st.median(x[1]))]
    md += ["", "**Bölüm bitiş türleri:** " + ", ".join(f"{t} {n}" for t, n in sorted(_say(
        b.get("bitis") for v in vs for b in (v.get("bolumler") or [])).items(), key=lambda x: -x[1]))]
    return "\n".join(md)


def _say(it):
    d = {}
    for x in it:
        if x:
            d[x] = d.get(x, 0) + 1
    return d


# ------------------------------------------------------------------ bizim senaryomuzun denetimi (2026-11-17)
# Hedefler 36 referans videodan (MATEMATIK.md). Aralıklar referansların ~10.–90. yüzdeliği, alt sınırlar ~15.–20.
# yüzdeliği: kalibrasyonda (2026-11-17) her kontrolü referans videoların %80–100'ü geçer — denetim yalnız açıkça dışarıda
# kalan senaryoyu işaretler. Uyarıdır; senaryo aşamasını yalnız `vurus` alanının yokluğu/bozukluğu durdurur (Konu ver).
HEDEF = dict(
    kanca_sn=(55, 135),          # kanca biter (sn); niş medyanı 95
    ilk_cevap=(6, 42),           # % süre — NE; medyan 18
    doruk=(30, 78),              # % süre — en büyük ifşa; medyan 57
    asil_cevap=(60, 96),         # % süre — NEDEN; medyan 79
    doruk_cevap_ara_sn=0,        # asıl cevap doruktan önce gelmesin (medyan aralık 7 dk)
    tez=(3, 7), tez_son=90,      # tez tekrarı adedi (medyan 5); sonuncusu bu yüzdeden sonra
    tez_yakin_sn=20,             # iki tez tekrarı aynı yerde olmasın (referanslarda en yakın çift medyanı 75 sn)
    tohum_en_az=4, tohum_mesafe=30,   # tohum→ödeme mesafesi medyanı en az % süre (medyan %62)
    imge_donus=90,               # açılış imgesi bu yüzdeden sonra döner (36/36)
    bolum_sn=(40, 165), bolum_disi_oran=0.35,  # bölüm uzunluğu (medyan 90); dışında kalan bölüm oranı en çok
    gerilim=(1, 6),              # uçurum + soru ile biten bölüm (medyan 3)
    bugun_bas=80,                # son bugün/ders bloğu bu yüzdeden önce başlamasın
)
DIL_HEDEF = dict(govde_yeni_ad=4.5, sayi=3.5, cumle_std=7.0, kisa_zincir=0.15)
VURUS_ALANLAR = ("kanca_bitis", "ilk_cevap", "doruk", "asil_cevap", "tez", "tohum_odeme", "bolumler")
BITISLER = ("ucurum", "soru", "pivot", "ozet", "duz")


def vurus_alan_hatalari(s):
    """senaryo.json → "vurus" alanının varlığı ve sahne kimliklerinin geçerliliği (stil_rehberi §4c)."""
    v = s.get("vurus")
    if not isinstance(v, dict):
        return ["senaryo.json → \"vurus\" yok (stil_rehberi.md §4c: kanca_bitis, ilk_cevap, doruk, asil_cevap, tez, "
                "tohum_odeme, bolumler)"]
    idler = {sh.get("id") for sh in s.get("sahneler", [])}
    h = [f"vurus.{a} eksik" for a in VURUS_ALANLAR if not v.get(a)]

    def bak(ad, sid):
        if sid not in idler:
            h.append(f"vurus.{ad}: '{sid}' sahnesi yok")
    for a in ("kanca_bitis", "ilk_cevap", "doruk", "asil_cevap", "bugun", "acilis_imgesi_donus"):
        if v.get(a):
            bak(a, v[a])
    for sid in v.get("tez") or []:
        bak("tez", sid)
    for t in v.get("tohum_odeme") or []:
        bak("tohum_odeme.tohum", t.get("tohum")); bak("tohum_odeme.odeme", t.get("odeme"))
    for b in v.get("bolumler") or []:
        bak("bolumler.bas", b.get("bas"))
        if b.get("bitis") not in BITISLER:
            h.append(f"vurus.bolumler: '{b.get('bas')}' bitis {b.get('bitis')!r} ({' | '.join(BITISLER)})")
    return h


def ogelerden_kelimeler(ogeler):
    """Zaman çizelgesinden [[kelime (noktalamalı), sn], …]: sahne metni kelimeleri, hizalama kelime zamanları uyuyorsa
    onlarla, uymuyorsa sahnenin ses süresine eşit dağıtılarak."""
    out = []
    for o in ogeler:
        if o.get("ses_bas") is None:
            continue
        ws = (o["sahne"].get("metin") or "").split()
        kz = o.get("kelimeler") or []
        for k, w in enumerate(ws):
            t = kz[k]["t"] if len(kz) == len(ws) else o["ses_sure"] * k / max(1, len(ws))
            out.append([w, round(o["ses_bas"] + t, 2)])
    return out


def senaryo_denetimi(s, ogeler, toplam, dil="en"):
    """(satırlar, uyarılar) — vuruş planı (senaryo.json → vurus) + dil matematiği, referans formülüne göre."""
    bas = {o["sahne"].get("id"): o for o in ogeler}
    yz = lambda sid: 100 * bas[sid]["bas"] / toplam if sid in bas else None
    satir, uyari = [], []

    def kontrol(ok, yazi):
        satir.append(("✓ " if ok else "⚠ ") + yazi)
        if not ok:
            uyari.append(yazi)
    v = s.get("vurus") if isinstance(s.get("vurus"), dict) else None
    if not v or vurus_alan_hatalari(s):
        satir.append("⛔ vuruş planı yok ya da bozuk: " + "; ".join(vurus_alan_hatalari(s)[:3]))
    else:
        H = HEDEF
        kb = bas.get(v["kanca_bitis"])
        kanca = kb["bas"] + kb["sure"] if kb else None
        if kanca is not None:
            kontrol(H["kanca_sn"][0] <= kanca <= H["kanca_sn"][1], f"Kanca {kanca:.0f} sn'de bitiyor (hedef {H['kanca_sn'][0]}–{H['kanca_sn'][1]})")
        for ad, alan in (("İlk kısmi cevap (NE)", "ilk_cevap"), ("Doruk", "doruk"), ("Asıl cevap (NEDEN)", "asil_cevap")):
            p = yz(v[alan]); a, b = H[alan]
            kontrol(p is not None and a <= p <= b, f"{ad} %{p if p is not None else -1:.0f}'de (hedef %{a}–{b})")
        d, c = bas.get(v["doruk"]), bas.get(v["asil_cevap"])
        if d and c:
            kontrol(c["bas"] - d["bas"] >= H["doruk_cevap_ara_sn"],
                    f"Doruktan asıl cevaba {(c['bas'] - d['bas']) / 60:.1f} dk (asıl cevap doruktan sonra; referans medyanı 7 dk)")
        tz = sorted(bas[x]["bas"] for x in v["tez"] if x in bas)
        kontrol(H["tez"][0] <= len(tz) <= H["tez"][1], f"Tez {len(tz)} kez (hedef {H['tez'][0]}–{H['tez'][1]}, her seferinde farklı kelimeyle)")
        if tz:
            kontrol(kanca is None or tz[0] <= kanca + 5, "Tezin ilki kancada" if kanca is None or tz[0] <= kanca + 5
                    else f"Tezin ilki {tz[0]:.0f} sn'de — kancada (≤{kanca:.0f} sn) ima edilmeli")
            kontrol(100 * tz[-1] / toplam >= H["tez_son"], f"Tezin sonuncusu %{100 * tz[-1] / toplam:.0f}'de (hedef ≥%{H['tez_son']})")
            yakin = [f"{a:.0f}–{b:.0f} sn" for a, b in zip(tz, tz[1:]) if b - a < H["tez_yakin_sn"]]
            kontrol(not yakin, "Tez tekrarları yayılmış" if not yakin else f"Tez tekrarları çok yakın: {', '.join(yakin)}")
        to = [t for t in v["tohum_odeme"] if t.get("tohum") in bas and t.get("odeme") in bas]
        mes = [100 * (bas[t["odeme"]]["bas"] - bas[t["tohum"]]["bas"]) / toplam for t in to]
        kontrol(len(to) >= H["tohum_en_az"] and (st.median(mes) if mes else 0) >= H["tohum_mesafe"],
                f"Tohum–ödeme {len(to)} çift, mesafe medyanı %{st.median(mes) if mes else 0:.0f} "
                f"(hedef ≥{H['tohum_en_az']} çift, ≥%{H['tohum_mesafe']})")
        imge = v.get("acilis_imgesi_donus")
        kontrol(bool(imge) and (yz(imge) or 0) >= H["imge_donus"],
                f"Açılış imgesi %{yz(imge):.0f}'de dönüyor" if imge and yz(imge) is not None
                else "Açılış imgesinin kapanışta dönüşü (vurus.acilis_imgesi_donus) yok — 36 referans videonun hepsinde var")
        bl = [b for b in v["bolumler"] if b.get("bas") in bas]
        bs = sorted(bas[b["bas"]]["bas"] for b in bl)
        boy = [b - a for a, b in zip(bs, bs[1:] + [toplam])]
        disi = [x for x in boy if not H["bolum_sn"][0] <= x <= H["bolum_sn"][1]]
        kontrol(boy and len(disi) / len(boy) <= H["bolum_disi_oran"],
                f"Bölüm {len(boy)} adet, medyan {st.median(boy) if boy else 0:.0f} sn; {len(disi)} bölüm "
                f"{H['bolum_sn'][0]}–{H['bolum_sn'][1]} sn dışında (en çok %{H['bolum_disi_oran'] * 100:.0f})")
        ger = sum(b.get("bitis") in ("ucurum", "soru") for b in bl)
        kontrol(H["gerilim"][0] <= ger <= H["gerilim"][1],
                f"Uçurum/soru ile biten bölüm {ger} (hedef {H['gerilim'][0]}–{H['gerilim'][1]}; geri kalanı yeni bilgiyle akar)")
        if v.get("bugun"):
            kontrol((yz(v["bugun"]) or 0) >= H["bugun_bas"],
                    f"Son bugün/ders bloğu %{yz(v['bugun']):.0f}'de başlıyor (hedef ≥%{H['bugun_bas']}; ders kısa)")
    if dil == "en":
        o = video_olc(ogelerden_kelimeler(ogeler), toplam)
        if o:
            g, D = o["genel"], DIL_HEDEF
            kontrol(g["govde"]["yeni_ad_dk"] >= D["govde_yeni_ad"],
                    f"Gövdede yeni özel ad {g['govde']['yeni_ad_dk']:.1f}/dk (hedef ≥{D['govde_yeni_ad']:g}; tekrar izlemeyle en güçlü ilişki)")
            kontrol(g["sayi_dk"] >= D["sayi"], f"Rakam {g['sayi_dk']:.1f}/dk (hedef ≥{D['sayi']:g})")
            kontrol(g["cumle_std"] >= D["cumle_std"], f"Cümle uzunluğu çeşitliliği (std) {g['cumle_std']:.1f} kelime (hedef ≥{D['cumle_std']:g})")
            kontrol(g["kisa_zincir_dk"] >= D["kisa_zincir"], f"Kısa cümle zinciri {g['kisa_zincir_dk']:.2f}/dk (hedef ≥{D['kisa_zincir']:g})")
            satir.append(f"ℹ \"You\" hitabı kancada {g['kanca90']['siz_dk']:.1f}/dk, gövdede {g['govde']['siz_dk']:.1f}/dk "
                         f"(referans medyanı 1,3 / 0,3; zorunlu değil — referansların beşte birinde kancada hiç yok)")
    return satir, uyari


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 2 and sys.argv[1] == "ref":
        argv = sys.argv[2:]
        cikti = None
        if "--cikti" in argv:
            i = argv.index("--cikti"); cikti = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
        sonuc = ref_olc(argv)
        if cikti:
            Path(cikti).write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), "utf-8")
            print(f"{len(sonuc)} video → {cikti}")
        else:
            print(json.dumps([dict(id=o["id"], **o["genel"]) for o in sonuc], ensure_ascii=False, indent=1))
    elif len(sys.argv) > 2 and sys.argv[1] == "ozet":
        print(ozet_md(json.loads(Path(sys.argv[2]).read_text("utf-8"))))
    elif len(sys.argv) > 2 and sys.argv[1] == "vurus":
        print(vurus_ozet(sys.argv[2]))
    else:
        print(__doc__)
