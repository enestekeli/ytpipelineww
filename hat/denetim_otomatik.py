"""Otomatik ön denetim (2026-11-11, V10'dan çıkan dersler): ajanların ve gözün kaçırabildiği MEKANİK hataları koda
bağlar. Önizleme her üretildiğinde kendiliğinden çalışır (uretim.uret) ve `projeler/<slug>/denetim/otomatik.md` yazar;
elle: `python hat/denetim.py otomatik <slug> [--video-yok] [--video final]`. Son render bitince `final.mp4` üzerinde de
çalışır (uretim.final) → `denetim/otomatik_final.md`.

Denetimler (her bulgu: ciddiyet [yuksek|orta|dusuk], kod, yer, açıklama):
  IPUCU   senaryodaki bir `ipucu` / `rota_bitis` kelimesi sahnenin anlatımında yok (yazı/kesme yedek zamana düşer)
  YAZIM   ekran yazısında `yazim` haritasının fonetik biçimi (Inonu) kalmış; künyelerde iki tarih biçimi karışık;
          satırlar / tez / alıntı anlatımla birebir değil
  TARIH   tarih etiketi ekrandayken planın künyesi başka yıl söylüyor ya da günümüz fotoğrafı (V10: 11 sahne)
  KUNYE   künyesi olan plan plakanın çıkması için kısa (yalnız bilgi; portre ise planı uzat)
  FILM    film yuvasında seçili aday katalog klibi değil / aralık plandan kısa / aynı film aralığı iki yuvada
  TEKRAR  aynı görsel birden çok yuvada (aralarındaki süreyle)
  KENAR   fotoğrafın kâğıt/tarama kenarı kadraja girmiş (düz açık şerit; `_kenar_bandi`, 2026-11-12)
  UZUN    12 sn'den uzun tek fotoğraf planı
  SES     beklenmeyen sessizlik, ses yüksekliği / tepe hedef dışı, hece yedeğine düşen ya da yamalı sahneler
  RENK    doygun renkli plan (günümüz fotoğrafı, modern vektör harita); tarih etiketi altındaysa orta
  SOLUK   film klibinin kontrastı çok düşük (sis gibi kopya)   BULANIK  film klibi çok yumuşak
  TITREME tek karelik yanıp sönme (önceki ve sonraki kare aynı, aradaki farklı): harita işaretçisi, bozuk kare
Görsel–anlatım uyumu, kenar yazısı, yanlış kişi gibi ANLAM hataları buraya girmez: onlar denetçi ajanların işi.
"""
import json, re, subprocess
from pathlib import Path

AYLAR = "January|February|March|April|May|June|July|August|September|October|November|December"
YIL = re.compile(r"\b(1[5-9]\d\d|20\d\d)\b")
# künyedeki yıl eserin yapım yılıysa (tablo, gravür, kartpostal, harita) olayın yılıyla çelişki sayılmaz
SANAT = re.compile(r"\b(painting|painted|lithograph|engraving|drawing|sketch|cartoon|poster|postcard|map|atlas|chart)\b", re.I)
ARALIK = re.compile(r"\b(1[5-9]\d\d|20\d\d)\s*[–-]\s*(\d{2,4})\b")


def _norm(s):
    return re.sub(r"[^a-z0-9çğıöşüäßé' ]+", " ", (s or "").lower().replace("’", "'")).split()


def _yillar(metin):
    """Metindeki yıllar ve yıl aralıkları → küme (1945–1949 → beş yıl; 1946–47 → iki yıl)."""
    out = set()
    metin = metin or ""
    for a, b in ARALIK.findall(metin):
        a = int(a); b = int(b) if len(b) == 4 else int(str(a)[:4 - len(b)] + b)
        if a <= b <= a + 60:
            out |= set(range(a, b + 1))
    out |= {int(y) for y in YIL.findall(metin)}
    if re.search(r"\b(1[5-9]\d|20\d)0s\b", metin):               # 1930s → on yıl
        for d in re.findall(r"\b((?:1[5-9]\d|20\d)0)s\b", metin):
            out |= set(range(int(d), int(d) + 10))
    return out


def _mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def _ekran_yazilari(sh):
    """(alan, metin) çiftleri: sahnenin ekrana yazılan bütün metinleri (künyeler dahil)."""
    out = []

    def ekle(alan, x):
        if isinstance(x, str) and x.strip():
            out.append((alan, x))
        elif isinstance(x, list):
            for i in x:
                ekle(alan, i)
        elif isinstance(x, dict):
            for k in ("metin", "alt", "ust", "baslik", "soz", "kim", "kaynak"):
                ekle(f"{alan}.{k}", x.get(k))
    for k in ("tarih", "altbant", "satirlar", "buyuk_yazi", "satir1", "satir2", "isim", "unvan", "buyuk", "alt", "ust",
              "baslik", "soz", "kim", "kaynak", "dipnot", "etiket", "notlar"):
        ekle(k, sh.get(k))
    for v in sh.get("vurgu") or []:
        if not v.get("gizli"):
            ekle("vurgu", v.get("metin"))
    for i, m in enumerate(sh.get("medya") or []):
        if m.get("atla"):
            continue
        ekle(f".{i} künye", m.get("kunye"))
        ekle(f".{i} etiket", m.get("etiket"))
    return out


def _ipuclari(sh):
    """Sahnedeki bütün ipucu kelimeleri: (yer, ipucu)."""
    out = []
    for i, m in enumerate(sh.get("medya") or []):
        if m.get("ipucu") and not m.get("atla"):
            out.append((f".{i}", m["ipucu"]))
    for k in ("tarih", "altbant", "satirlar", "notlar", "vurgu", "bolge", "oklar", "menzil"):
        x = sh.get(k)
        for j, e in enumerate(x if isinstance(x, list) else []):
            if isinstance(e, dict) and e.get("ipucu"):
                out.append((f"{k}[{j}]", e["ipucu"]))
    for k in ("buyuk_yazi",):
        if isinstance(sh.get(k), dict) and sh[k].get("ipucu"):
            out.append((k, sh[k]["ipucu"]))
    if sh.get("tip") == "rakam" and sh.get("ipucu"):
        out.append(("ipucu", sh["ipucu"]))
    if sh.get("rota_bitis"):
        out.append(("rota_bitis", sh["rota_bitis"]))
    return out


def denetle(p, video=True, dosya="onizleme.mp4"):
    """Bütün denetimleri çalıştırır → bulgu listesi [dict(ciddiyet, kod, yer, zaman, mesaj)]."""
    import ayarlar as A
    from motor import zaman
    from motor import sahneler as S
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    ad = json.loads(p.yol("adaylar.json").read_text("utf-8")) if p.yol("adaylar.json").exists() else {}
    sec = json.loads(p.yol("secim.json").read_text("utf-8")) if p.yol("secim.json").exists() else {}
    og, top = zaman.zaman_cizelgesi(p, s)
    B = []

    def bulgu(cid, kod, yer, t, mesaj):
        B.append(dict(ciddiyet=cid, kod=kod, yer=yer, zaman=None if t is None else round(t, 1), mesaj=mesaj))

    def aday(y):
        try:
            return ad[y][sec[y]["aday"]]
        except Exception:
            return {}
    yazim = s.get("yazim") or {}
    # ---------------------------------------------------------------- IPUCU
    for o in og:
        sh = o["sahne"]
        if not o.get("kelimeler"):
            continue
        for yer, ip in _ipuclari(sh):
            if zaman.ipucu_zamani(o, ip, None) is None:
                bulgu("yuksek", "IPUCU", f"{sh['id']} {yer}", o["bas"],
                      f"ipucu “{ip}” bu sahnenin anlatımında yok (yazı/kesme yedek zamana düşer)")
    # ---------------------------------------------------------------- YAZIM
    kunye_tarih = {"gun_ay": [], "ay_gun": []}
    for o in og:
        sh = o["sahne"]
        for alan, m in _ekran_yazilari(sh):
            for fonetik, dogru in yazim.items():
                if fonetik != dogru and re.search(rf"\b{re.escape(fonetik)}\b", m):
                    bulgu("orta", "YAZIM", f"{sh['id']} {alan}", o["bas"], f"“{m}”: “{fonetik}” → “{dogru}” olmalı")
            if "  " in m or m != m.strip():
                bulgu("dusuk", "YAZIM", f"{sh['id']} {alan}", o["bas"], f"“{m}”: fazladan boşluk")
            if "künye" in alan:
                if re.search(rf"\b\d{{1,2}} (?:{AYLAR}) \d{{4}}\b", m):
                    kunye_tarih["gun_ay"].append((sh["id"], alan, m, o["bas"]))
                if re.search(rf"\b(?:{AYLAR}) \d{{1,2}}, \d{{4}}\b", m):
                    kunye_tarih["ay_gun"].append((sh["id"], alan, m, o["bas"]))
        # anlatımdan birebir olması gereken yazılar
        anlatim = _norm(sh.get("metin"))
        birebir = [("satirlar", e.get("metin")) for e in (sh.get("satirlar") or []) if sh.get("tip") == "arsiv"]
        if sh.get("tip") == "tez":
            birebir += [("satir1", sh.get("satir1")), ("satir2", sh.get("satir2"))]
        if sh.get("tip") == "alinti":
            birebir += [("soz", sh.get("soz"))]
        for alan, m in birebir:
            w = [x for x in _norm(m) if len(x) > 2]
            eksik = [x for x in w if x not in anlatim]
            if w and len(eksik) > max(1, len(w) // 4):
                bulgu("orta" if alan != "satirlar" else "dusuk", "YAZIM", f"{sh['id']} {alan}", o["bas"],
                      f"“{m}” anlatımda birebir geçmiyor (eksik: {', '.join(eksik[:5])})")
    az, cok = sorted(kunye_tarih.values(), key=len)
    if az and cok:
        for sid, alan, m, t in az:
            bulgu("dusuk", "YAZIM", f"{sid} {alan}", t, f"“{m}”: künyelerin çoğu ({len(cok)}) öteki tarih biçiminde")
    # ---------------------------------------------------------------- TARIH / KUNYE / UZUN / FILM / TEKRAR
    kullanim, film_ar, plan_bilgi = {}, [], []
    for o in og:
        sh = o["sahne"]
        if sh.get("tip") != "arsiv":
            for i, m in enumerate(sh.get("medya") or []):
                a = aday(f"{sh['id']}.{i}")
                if a and not m.get("atla"):
                    kullanim.setdefault(a.get("kimlik") or a.get("baslik"), []).append((f"{sh['id']}.{i}", o["bas"]))
            continue
        etiketler = [(a0, o["sure"] if a1 is None else a1, m) for (a0, a1), m in
                     zip(S.tarih_araliklari(o, sh.get("tarih")),
                         [x[1] for x in S.tarih_anlari(o, sh.get("tarih")) if x[1]])] if sh.get("tarih") else []
        for pl in o["planlar"]:
            m = sh["medya"][pl["i"]]; y = f"{sh['id']}.{pl['i']}"; a = aday(y)
            t0 = o["bas"] + pl["bas"]
            kun = m.get("kunye") or {}
            kmetin = f"{kun.get('baslik', '')} {kun.get('alt', '')}"
            ustte = [em for e0, e1, em in etiketler if min(pl["bas"] + pl["sure"], e1) - max(pl["bas"], e0) >= 1.0]
            plan_bilgi.append(dict(yuva=y, t=t0, sure=pl["sure"], tur=m.get("tur"), etiket=ustte[0] if ustte else None,
                                   kunye=kmetin.strip(), tek_renk=m.get("renk") is False))
            if a:
                kimlik = a.get("kimlik") or a.get("baslik")
                if not a.get("katalog"):
                    kullanim.setdefault(kimlik, []).append((y, t0))
            # tarih etiketi × künye
            for e0, e1, em in etiketler:
                ortak = min(pl["bas"] + pl["sure"], e1) - max(pl["bas"], e0)
                if ortak < 1.0 or not kun:
                    continue
                ey, ky = _yillar(em), _yillar(kmetin)
                if "photographed" in kmetin.lower() and ey and max(ey) < 1990:
                    bulgu("orta", "TARIH", y, t0, f"“{em}” etiketi {ortak:.1f} sn günümüz fotoğrafının üstünde (künye: {kmetin.strip()})")
                elif ey and ky and min(abs(a_ - b_) for a_ in ey for b_ in ky) > 2 and not SANAT.search(kmetin):
                    bulgu("orta", "TARIH", y, t0, f"“{em}” etiketi {ortak:.1f} sn ekrandayken künye başka yıl: {kmetin.strip()}")
            # künye plakası çıkmayacak kadar kısa plan
            esik = A.KUNYE_EN_KISA_KLIP if m.get("tur") == "klip" else A.KUNYE_EN_KISA
            if kun and pl["sure"] < esik:
                bulgu("dusuk", "KUNYE", y, t0, f"plan {pl['sure']:.1f} sn < {esik:.0f} sn: künye görünmez ({kun.get('baslik')})")
            if m.get("tur") == "foto" and pl["sure"] > 12:
                bulgu("orta", "UZUN", y, t0, f"tek fotoğraf {pl['sure']:.1f} sn (12 sn üstü)")
            # film yuvaları
            q = str(m.get("sorgu", ""))
            if q.startswith("film:"):
                f, _, r = q[5:].partition("@")
                try:
                    b0, b1 = (float(x) for x in r.split("-")[:2])
                except Exception:
                    b0 = b1 = None
                k = a.get("katalog") if a else None
                if not k or k.get("film") != f or (b0 is not None and abs(k.get("bas", -1) - b0) > 0.05):
                    bulgu("yuksek", "FILM", y, t0, f"{q}: seçili aday bu film aralığı değil ({(a or {}).get('baslik')})")
                if b0 is not None and b1 is not None:
                    if b1 - b0 < pl["sure"]:
                        bulgu("orta", "FILM", y, t0, f"{q}: aralık {b1 - b0:.1f} sn, plan {pl['sure']:.1f} sn → doğrulanmış aralığın "
                              f"dışındaki görüntü ({b1:.1f}–{b0 + pl['sure']:.1f}) gösterilir ya da son kare donar; kare şeridinde bak")
                    elif b1 - b0 < pl["sure"] + 0.3:
                        bulgu("dusuk", "FILM", y, t0, f"{q}: aralık {b1 - b0:.1f} sn, plan {pl['sure']:.1f} sn (pay 0,3 sn'den az)")
                    film_ar.append((f, b0, min(b1, b0 + pl["sure"] + 0.3), y, t0))
    film_ar.sort()
    for i, (f, b0, b1, y, t0) in enumerate(film_ar):
        for f2, c0, c1, y2, t2 in film_ar[i + 1:]:
            if f2 != f or c0 >= b1:
                break
            if min(b1, c1) - c0 >= 1.0:
                bulgu("orta" if abs(t2 - t0) < 300 else "dusuk", "FILM", f"{y} / {y2}", min(t0, t2),
                      f"aynı film görüntüsü iki yuvada: {f} {c0:.1f}–{min(b1, c1):.1f} ({_mmss(t0)} ve {_mmss(t2)})")
    for kimlik, l in kullanim.items():
        l.sort(key=lambda x: x[1])
        for (y1, t1), (y2, t2) in zip(l, l[1:]):
            if y1.split(".")[0] == y2.split(".")[0] and abs(t2 - t1) < 0.5:
                continue
            ara = t2 - t1
            bulgu("orta" if ara < 120 else "dusuk", "TEKRAR", f"{y1} / {y2}", t1,
                  f"aynı görsel {ara:.0f} sn arayla: {str(kimlik)[:70]}")
    # ---------------------------------------------------------------- SES
    for o in og:
        sh = o["sahne"]
        if not sh.get("metin", "").strip():
            continue
        try:
            meta = json.loads(p.yol("ses", f"{sh['id']}.json").read_text("utf-8"))
        except Exception:
            continue
        if meta.get("hizalama") not in (None, "whisper", "saglayici", "whisper-sahne"):
            bulgu("dusuk", "SES", sh["id"], o["bas"], f"kelime zamanları “{meta.get('hizalama')}” yedeğinden: yazı/kesme anlarını gözle kontrol et")
    for f in sorted(p.yol("ses").glob("tam_*.json")):
        try:
            d = json.loads(f.read_text("utf-8"))
        except Exception:
            continue
        if d.get("oran") is not None and float(d["oran"]) < 0.9:
            bulgu("orta", "SES", f.name, None, f"Whisper eşleşmesi %{float(d['oran']) * 100:.0f} (< %90): grubu dinle")
        for sid in (d.get("yama") or {}):
            bulgu("orta", "SES", sid, next((o["bas"] for o in og if o["sahne"]["id"] == sid), None),
                  "sahne ayrı seslendirildi (atlanan cümle yaması): geçişi ve tonu dinle")
    vid = p.yol(dosya)
    if video and vid.exists():
        sessiz_olur = [(o["bas"] - 0.6, o["bas"] + o["sure"] + 0.6) for o in og
                       if not o["sahne"].get("metin", "").strip() or o["sahne"].get("muzik_sus")]
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(vid), "-af",
                            "silencedetect=noise=-40dB:d=2.2,ebur128=peak=true", "-vn", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        bas = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
        son = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
        for b0, b1 in zip(bas, son):
            if b0 > top - 9:                               # kapanış kartı
                continue
            if not any(a0 <= b0 and b1 <= a1 + 1.5 for a0, a1 in sessiz_olur):
                bulgu("yuksek", "SES", "-", b0, f"{b1 - b0:.1f} sn sessizlik ({_mmss(b0)}–{_mmss(b1)}): anlatım kopmuş olabilir")
        oz = r[r.rfind("Summary:"):]
        i_ = re.search(r"I:\s+(-?[\d.]+) LUFS", oz); tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", oz)
        if i_ and abs(float(i_.group(1)) - A.SES_LUFS) > 1.0:
            bulgu("orta", "SES", "-", None, f"ses yüksekliği {i_.group(1)} LUFS (hedef {A.SES_LUFS})")
        if tp and float(tp.group(1)) > A.SES_TRUE_PEAK + 0.1:
            bulgu("orta", "SES", "-", None, f"gerçek tepe {tp.group(1)} dBTP (hedef ≤ {A.SES_TRUE_PEAK})")
        # ------------------------------------------------------------ TITREME
        B.extend(_titreme(vid, og))
        B.extend(_plan_olcumleri(vid, plan_bilgi))
    sira = {"yuksek": 0, "orta": 1, "dusuk": 2}
    B.sort(key=lambda b: (sira[b["ciddiyet"]], b["kod"], b["zaman"] or 0))
    return B


def _titreme(vid, og):
    """Tek karelik yanıp sönme: kare i komşularından çok farklı, i−1 ile i+1 ise neredeyse aynı. Film kliplerinin
    kendi parlamaları ve bölüm geçişi (flas) sayılmaz; film greni/tozu küçük (64×36) karede eşiğin altında kalır."""
    import cv2, numpy as np
    out = []
    haric = []                                             # hareketli film planları + flas geçişleri
    for o in og:
        sh = o["sahne"]
        if sh.get("flas"):
            haric.append((o["bas"] - 1.5, o["bas"] + 1.8))
        for pl in o.get("planlar") or []:
            if sh["medya"][pl["i"]].get("tur") == "klip":
                haric.append((o["bas"] + pl["bas"] - 0.4, o["bas"] + pl["bas"] + pl["sure"] + 0.4))
    cap = cv2.VideoCapture(str(vid))
    fps = cap.get(cv2.CAP_PROP_FPS) or 12
    onceki2 = onceki = None
    i = 0
    son_t = -9
    while True:
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32)
        if onceki2 is not None:
            d01 = float(np.abs(onceki - onceki2).mean()); d02 = float(np.abs(g - onceki2).mean())
            d12 = float(np.abs(g - onceki).mean())
            t = (i - 1) / fps
            if d01 > 6.0 and d12 > 6.0 and d02 < 1.6 and t - son_t > 2 and not any(a <= t <= b for a, b in haric):
                sid = next((o["sahne"]["id"] for o in og if o["bas"] <= t < o["bas"] + o["sure"]), "?")
                out.append(dict(ciddiyet="orta", kod="TITREME", yer=sid, zaman=round(t, 2),
                                mesaj=f"tek karelik yanıp sönme ({_mmss(t)}; fark {d01:.1f}/{d12:.1f}, komşular {d02:.1f})"))
                son_t = t
        onceki2, onceki = onceki, g
        i += 1
    cap.release()
    return out


def _kenar_bandi(g):
    """Karenin dört kenarında kaynak fotoğrafın kâğıt/tarama kenarı: kenar bölgesinde (%9) boydan boya düz ve açık
    (ortalama > 185, sapma < 30) bir şerit, içeriye keskin geçişle bitiyor. Gökyüzü gibi açık alanlar kenar bölgesinin
    dışına taştığı ve keskin bitmediği için sayılmaz. V10 son render'ında 400 planda 6 gerçek bant, yanlış alarm yok
    (2026-11-12). g: 960×540 gri float. Dönen: [(kenar, genişlik px)]."""
    out = []
    for ad, a in (("sol", g), ("sağ", g[:, ::-1]), ("üst", g.T), ("alt", g.T[:, ::-1])):
        D = a.shape[1]; n = int(D * 0.09); enaz = max(4, int(D * 0.006))
        ort = a[:, :n + 12].mean(0); sap = a[:, :n + 12].std(0)
        p = (ort > 185) & (sap < 30)
        i = 0
        while i < n:
            if not p[i]:
                i += 1; continue
            j = i
            while j < n + 12 and p[j]:
                j += 1
            if j - i >= enaz and j < n:
                bant = a[:, i:j].mean(1); ic = a[:, min(j + 6, D - 1)]
                if float(((bant - ic) > 45).mean()) >= 0.55:
                    out.append((ad, j))
            i = j
    return out


def _plan_olcumleri(vid, plan_bilgi):
    """Her arşiv planının önizleme karesinde (planın %60'ı) renk doygunluğu, kontrast ve netlik. Eşikler V10'un 400
    planında ayarlandı (2026-11-11): renk = Lab a/b sapması (sepya ≈ 3, renkli fotoğraf ≥ 10, parlak vektör harita 25+);
    kontrast = L'nin %2–%98 aralığı (soluk kopya < 80); netlik = orta frekans enerjisi / kontrast (yumuşak klip < 3,1)."""
    import cv2, numpy as np
    out = []
    cap = cv2.VideoCapture(str(vid))
    for b in plan_bilgi:
        t = b["t"] + (min(b["sure"] * 0.6, b["sure"] - 0.3) if b["sure"] > 0.6 else b["sure"] / 2)
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if not ok:
            continue
        if f.shape[1] != 960:                              # son render: eşikler önizleme boyutunda ayarlı
            f = cv2.resize(f, (960, 540), interpolation=cv2.INTER_AREA)
        if b["tur"] == "foto":
            kb = _kenar_bandi(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
            if kb:
                out.append(dict(ciddiyet="dusuk", kod="KENAR", yer=b["yuva"], zaman=round(b["t"], 1),
                                mesaj="fotoğrafın kâğıt/tarama kenarı kadrajda: " + ", ".join(
                                    f"{ad} {gen / (960 if ad in ('sol', 'sağ') else 540) * 100:.1f}%" for ad, gen in kb)
                                + " (yalnız bilgi: düz beyaz kenar doğal durur, kullanıcı 2026-11-12; kenarda yazı/damga varsa `kirp`)"))
        h, w = f.shape[:2]
        c = f[h // 5:h * 4 // 5, w // 4:w * 3 // 4]
        lab = cv2.cvtColor(c, cv2.COLOR_BGR2LAB).astype(np.float32)
        renk = float(np.hypot(lab[..., 1].std(), lab[..., 2].std()))
        L = lab[..., 0]
        kon = float(np.percentile(L, 98) - np.percentile(L, 2))
        ey = _yillar(b["etiket"]) if b["etiket"] else set()
        gunumuz = "photographed" in b["kunye"].lower()
        if renk >= 8 and ey and max(ey) < 1990 and not gunumuz and not SANAT.search(b["kunye"]):
            out.append(dict(ciddiyet="orta", kod="RENK", yer=b["yuva"], zaman=round(b["t"], 1),
                            mesaj=f"“{b['etiket']}” etiketi altında renkli görsel (renk {renk:.0f}): günümüz fotoğrafıysa "
                                  'etiketi kaldır ya da `"renk": false` ile tek renge çevir'))
        elif renk >= 10:
            out.append(dict(ciddiyet="orta" if renk >= 20 else "dusuk", kod="RENK", yer=b["yuva"], zaman=round(b["t"], 1),
                            mesaj=f"doygun renkli plan (renk {renk:.0f})" + ("" if renk < 20 else
                                  ': parlak modern grafik olabilir; `"renk": false` ya da başka görsel')))
        if b["tur"] == "klip":
            g = cv2.resize(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), None, fx=0.5, fy=0.5,
                           interpolation=cv2.INTER_AREA).astype(np.float32)
            net = float((cv2.GaussianBlur(g, (0, 0), 1.2) - cv2.GaussianBlur(g, (0, 0), 3.5)).std()) / max(8.0, kon) * 100
            if kon < 80:
                out.append(dict(ciddiyet="orta" if kon < 60 else "dusuk", kod="SOLUK", yer=b["yuva"], zaman=round(b["t"], 1),
                                mesaj=f"film klibi soluk (kontrast {kon:.0f}/255): başka aralık ya da fotoğraf düşün"))
            if net < 3.1:
                out.append(dict(ciddiyet="dusuk", kod="BULANIK", yer=b["yuva"], zaman=round(b["t"], 1),
                                mesaj=f"film klibi çok yumuşak (netlik {net:.1f}): kareye bak"))
    cap.release()
    return out


def rapor(p, B, ad="otomatik"):
    """denetim/<ad>.md yazar (önizleme: otomatik, son render: otomatik_final); özet satırını döndürür."""
    d = p.yol("denetim"); d.mkdir(exist_ok=True)
    say = {c: sum(1 for b in B if b["ciddiyet"] == c) for c in ("yuksek", "orta", "dusuk")}
    sat = [f"# Otomatik denetim ({ad}) — {p.slug}", "",
           f"{len(B)} bulgu: {say['yuksek']} yüksek, {say['orta']} orta, {say['dusuk']} düşük. Mekanik denetimdir; görsel–anlatım "
           "uyumu ve kenar yazıları denetçi ajanlara ve göze kalır. Kabul edilen bulguyu `denetim/konu.md`'ye yaz.", "",
           "| Ciddiyet | Kod | Yer | Zaman | Bulgu |", "|---|---|---|---|---|"]
    for b in B:
        sat.append(f"| {b['ciddiyet']} | {b['kod']} | {b['yer']} | {'' if b['zaman'] is None else _mmss(b['zaman'])} | "
                   f"{b['mesaj'].replace('|', '/')} |")
    (d / f"{ad}.md").write_text("\n".join(sat), "utf-8")
    (d / f"{ad}.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), "utf-8")
    return f"Otomatik ön denetim: {len(B)} bulgu ({say['yuksek']} yüksek, {say['orta']} orta, {say['dusuk']} düşük) → denetim/{ad}.md"
