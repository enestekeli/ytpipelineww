"""Referans videoların YouTube altyazısını (json3, otomatik ASR) okunur metne ve kelime zamanlarına çevirir.

Kullanım: python hat/referans_metin.py [<video-id> …]   (id verilmezse referans_metinler/ altındakilerin hepsi)
Girdi : referans_metinler/<id>/<id>.en-orig.json3 (yoksa .en.json3) + <id>.info.json   (yt-dlp çıktısı)
Çıktı : <id>.txt (başlık bilgisi + ~30 sn'lik [dk:sn] paragraflar), <id>.kelimeler.json ([[kelime, sn], …])
Metinler yapı incelemesi içindir; senaryoya cümle kopyalanmaz (stil_rehberi.md §6)."""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent / "referans_metinler"
PARAGRAF_SN = 30


def kelimeler(json3):
    d = json.loads(json3.read_text("utf-8"))
    out = []
    for e in d.get("events", []):
        t0 = e.get("tStartMs", 0)
        for s in e.get("segs") or []:
            w = s.get("utf8", "").strip()
            if w:
                out.append([w, round((t0 + s.get("tOffsetMs", 0)) / 1000, 2)])
    return out


def donustur(vid):
    k = KOK / vid
    kaynak = next((f for f in (k / f"{vid}.en-orig.json3", k / f"{vid}.en.json3") if f.exists()), None)
    if kaynak is None:
        print(f"{vid}: altyazı yok"); return
    info = json.loads((k / f"{vid}.info.json").read_text("utf-8")) if (k / f"{vid}.info.json").exists() else {}
    ws = kelimeler(kaynak)
    (k / f"{vid}.kelimeler.json").write_text(json.dumps(ws, ensure_ascii=False), "utf-8")
    sure = info.get("duration") or (ws[-1][1] if ws else 0)
    bas = [f"# {info.get('title', vid)}",
           f"Kanal: {info.get('channel', '?')} · https://www.youtube.com/watch?v={vid}",
           f"Süre {info.get('duration_string', '?')} · yüklenme {info.get('upload_date', '?')} · "
           f"{info.get('view_count', '?')} izlenme (indirme anında) · {len(ws)} kelime · "
           f"{len(ws) / (sure / 60):.0f} kelime/dk" if sure else "",
           f"Altyazı: {kaynak.name} (YouTube otomatik; özel adlar ve rakamlar hatalı olabilir)", ""]
    satirlar, parca, sinir = [], [], PARAGRAF_SN
    for w, t in ws:
        if t >= sinir and parca:
            satirlar.append(parca); parca = []
            while t >= sinir:
                sinir += PARAGRAF_SN
        parca.append((w, t))
    if parca:
        satirlar.append(parca)
    govde = [f"[{int(p[0][1] // 60)}:{int(p[0][1] % 60):02d}] " + " ".join(w for w, _ in p) for p in satirlar]
    (k / f"{vid}.txt").write_text("\n".join(bas) + "\n" + "\n\n".join(govde) + "\n", "utf-8")
    print(f"{vid}: {len(ws)} kelime → {vid}.txt")


SAYI_SOZ = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
            "twenty", "thirty", "forty", "fifty", "hundred", "thousand", "million", "millions", "billion", "billions",
            "half", "percent", "dozen", "dozens"}


def olcum(vid):
    """stil_rehberi §5 ölçüleri (yaklaşık; noktalama YouTube'un otomatik altyazısından)."""
    import re
    import statistics
    ws = json.loads((KOK / vid / f"{vid}.kelimeler.json").read_text("utf-8"))
    ws = [w for w in ws if not w[0].startswith((">>", "["))]
    dk = (ws[-1][1] - ws[0][1]) / 60
    metin = " ".join(w for w, _ in ws)
    cumleler = [c.strip() for c in re.split(r"(?<=[.!?])\s+", metin) if c.strip()]
    uz = [len(c.split()) for c in cumleler]
    alt = [w.lower().strip(".,!?;:\"'") for w, _ in ws]
    sayi = sum(1 for a in alt if re.search(r"\d", a) or a in SAYI_SOZ)
    yil = sum(1 for a in alt if re.fullmatch(r"1[5-9]\d\ds?|20[0-2]\d", a))
    # düzeltme çifti: olumsuz cümle (not / n't / never) ardından "It was / It's / They were / This was …" ile başlayan
    duz = sum(1 for a, b in zip(cumleler, cumleler[1:])
              if re.search(r"\b(not|never|n't)\b|n't\b", a, re.I)
              and re.match(r"(but )?(it|this|that|they|he|she) (was|were|is|'s)\b|(it|that)'s\b", b, re.I))
    # CTA: son %15'te ilk "give (this video|it) a like" / "subscribe" / "comment(s)"
    cta = None
    for i, (w, t) in enumerate(ws):
        pencere = " ".join(x for x, _ in ws[i:i + 5]).lower()
        if t > ws[-1][1] * 0.85 and re.match(r"(give (this video|it|the video) a like|subscrib|comment|hit (the )?like)", pencere):
            cta = t
            break
    baslik = next((t for i, (w, t) in enumerate(ws) if w.lower() == "real" and i and ws[i - 1][0].lower() == "the"
                   and i + 1 < len(ws) and ws[i + 1][0].lower().startswith("reason")), None)
    sn = lambda t: f"{int(t // 60)}:{int(t % 60):02d}" if t is not None else "–"
    return dict(id=vid, dk=round(dk, 1), kelime=len(ws), wpm=round(len(ws) / dk), cumle=len(cumleler),
                ort=round(statistics.mean(uz), 1), medyan=statistics.median(uz),
                kisa=f"%{100 * sum(u <= 6 for u in uz) / len(uz):.0f}", uzun=f"%{100 * sum(u >= 25 for u in uz) / len(uz):.0f}",
                soru=f"%{100 * sum(c.endswith('?') for c in cumleler) / len(cumleler):.1f}",
                sayi_dk=round(sayi / dk, 1), yil_dk=round(yil / dk, 1), duzeltme=duz,
                siz_dk=round(sum(a in ("you", "your", "you're", "you'll", "you've", "you'd") for a in alt) / dk, 2),
                baslik_okunur=sn(baslik), cta=sn(cta), cta_kalan=f"{ws[-1][1] - cta:.0f} sn" if cta else "–")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for vid in args or sorted(p.name for p in KOK.iterdir() if p.is_dir()):
        if not (KOK / vid / f"{vid}.kelimeler.json").exists() or "--olcum" not in sys.argv:
            donustur(vid)
        if "--olcum" in sys.argv and (KOK / vid / f"{vid}.kelimeler.json").exists():
            print(json.dumps(olcum(vid), ensure_ascii=False))
