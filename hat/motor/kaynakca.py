# Kaynak listesi: her görsel/klibin linki, lisansı ve videoda kullanıldığı saniyeler.
import json
from collections import Counter
from pathlib import Path

import ayarlar as A
import harita_mozaik
from motor.zaman import ipucu_zamani


def _zs(x):
    return f"{int(x // 60)}:{x % 60:05.2f}"


def kullanimlar(ogeler):
    """(yuva, video_bas, video_bit, plan_icindeki_ofset) listesi."""
    out = []
    for o in ogeler:
        sh, b, s = o["sahne"], o["bas"], o["sure"]
        if sh["tip"] == "arsiv":
            out += [(f"{sh['id']}.{pl['i']}", b + pl["bas"], b + pl["bas"] + pl["sure"]) for pl in o["planlar"]]
        elif sh["tip"] == "kartlar":
            out += [(f"{sh['id']}.{i}", b + max(0, ipucu_zamani(o, m.get("ipucu"), 0.3 + i * 0.9) - 0.15), b + s + A.GECIS)
                    for i, m in enumerate(sh["medya"])]
        elif sh["tip"] == "rakam":
            out += [(f"{sh['id']}.{i}", b + 0.15 + 0.45 * i, b + s + A.GECIS) for i in range(len(sh.get("medya", [])))]
        elif sh["tip"] in ("kisi", "baslik", "tez", "alinti") and sh.get("medya"):
            out.append((f"{sh['id']}.0", b, b + s + A.GECIS))
        elif sh["tip"] == "harita":
            parsomen = (sh.get("stil") or A.HARITA_STIL) == "parsomen"     # parşömenin kara/su maskesi Ağustos mozaiğinden
            out.append((f"harita:{8 if parsomen else sh.get('ay', 12)}{':parsomen' if parsomen else ''}", b, b + s + A.GECIS))
    return out


def yaz(p, s, ogeler, cozum, yol):
    satir = [f"# Kaynak listesi — {s.get('baslik', p.slug)}", "",
             "Zamanlar videodaki konumdur (dakika:saniye). Klipler için kaynak dosyadaki aralık da verilmiştir.", "",
             "| Videoda | Sahne | Tür | Başlık | Kaynak | Lisans | Yazar/Kurum | Kaynak aralığı |",
             "|---|---|---|---|---|---|---|---|"]
    for yuva, a, b in kullanimlar(ogeler):
        if yuva.startswith("harita:"):
            ay = int(yuva.split(":")[1])
            ek = " (parşömen haritanın kara/su maskesi ve kabartması)" if yuva.endswith(":parsomen") else ""
            satir.append(f"| {_zs(a)}–{_zs(b)} | harita | harita | Blue Marble Next Generation — "
                         f"{harita_mozaik.AYLAR[ay - 1]} 2004 mozaiği{ek} | {harita_mozaik.sayfa_url(ay)} | Kamu malı (NASA) | "
                         f"NASA Earth Observatory | – |")
            satir.append(f"| {_zs(a)}–{_zs(b)} | harita | sınır | Natural Earth 1:110m ülke sınırları (bölge boyama) | "
                         "https://www.naturalearthdata.com | Kamu malı | Natural Earth | – |")
            continue
        m = cozum[yuva]
        aralik = "–"
        if m["tur"] == "klip" and m.get("kaynak_araligi"):
            k0 = m["kaynak_araligi"][0]
            aralik = f"{_zs(k0)}–{_zs(k0 + (b - a))}"
        satir.append(f"| {_zs(a)}–{_zs(b)} | {yuva} | {m['tur']} | {(m.get('baslik') or '').replace('|', '/')[:70]} | "
                     f"{m.get('sayfa', '')} | {m.get('lisans', '')} | {(m.get('yazar') or '').replace('|', '/')[:50]} | {aralik} |")
    saglayici = {"edge": "Microsoft Edge TTS", "elevenlabs": "ElevenLabs", "ai33": "ai33.pro üzerinden ElevenLabs",
                 "genaipro": "GenAIPro üzerinden ElevenLabs"}.get(
        A.SES_SAGLAYICI, A.SES_SAGLAYICI)
    if A.MUZIK_ACIK and muzik_kunyesi():
        muz = "Müzik: " + "; ".join(f"“{k['baslik']}” — {k['sanatci']}, {k['lisans']} ({k['lisans_url']}), {k['sayfa']}"
                                    for k in muzik_kunyesi()) + "."
    elif A.MUZIK_ACIK:
        muz = "Müzik: hat içinde sentezlendi."
    else:
        muz = "Müzik yok."
    if A.MUZIK_ACIK and A.SES_EFEKT_ACIK:
        muz += " Ses efektleri: hat içinde sentezlendi."
    satir += ["", f"Anlatım: yapay zekâ seslendirmesi ({saglayici}). {muz}",
              "Haritalar: NASA Blue Marble Next Generation aylık mozaikleri, Natural Earth sınırları (kamu malı)."]
    yol.write_text("\n".join(satir), "utf-8")


KUNYE = {
    "tr": dict(kaynak={"commons": "Wikimedia Commons", "internet_archive": "Internet Archive", "nara": "ABD Ulusal Arşivi (NARA)",
                       "nara-ia": "ABD Ulusal Arşivi (NARA, FedFlix)"},
               kamu="Kamu malı", arsiv="Arşiv görüntüleri: ", lisans="Lisanslar: ", harita="Harita: NASA Blue Marble, Natural Earth (kamu malı)",
               anlatim="Anlatım: yapay zekâ seslendirmesi", muzik=" · Müzik: özgün sentez", muzik_dosya=" · Müzik: ",
               liste="Tam kaynak listesi ve kullanım saniyeleri: video açıklamasında"),
    "de": dict(kaynak={"commons": "Wikimedia Commons", "internet_archive": "Internet Archive", "nara": "US-Nationalarchiv (NARA)",
                       "nara-ia": "US-Nationalarchiv (NARA, FedFlix)"},
               kamu="Gemeinfrei", arsiv="Archivmaterial: ", lisans="Lizenzen: ", harita="Karten: NASA Blue Marble, Natural Earth (gemeinfrei)",
               anlatim="Sprecher: KI-Stimme", muzik=" · Musik: eigene Synthese", muzik_dosya=" · Musik: ",
               liste="Vollständige Quellenliste mit Zeitangaben: in der Videobeschreibung"),
    "en": dict(kaynak={"commons": "Wikimedia Commons", "internet_archive": "Internet Archive", "nara": "US National Archives (NARA)",
                       "nara-ia": "US National Archives (NARA, FedFlix)"},
               kamu="Public domain", arsiv="Archival images and film: ", lisans="Licenses: ", harita="Maps: NASA Blue Marble, Natural Earth (public domain)",
               anlatim="Narration: AI voice", muzik=" · Music: original synthesis", muzik_dosya=" · Music: ",
               liste="Full source list with timestamps: in the video description"),
}


def kunye(cozum, dil="tr"):
    """Son karttaki kısa özet satırları (videonun dilinde)."""
    k = KUNYE.get(dil, KUNYE["tr"])
    c = Counter(k["kaynak"].get(m.get("kaynak"), m.get("kaynak")) for m in cozum.values())
    lis = Counter(k["kamu"] if "kamu" in (m.get("lisans") or "").lower() or "public" in (m.get("lisans") or "").lower()
                  else "Creative Commons" for m in cozum.values())
    # KURAL (kullanıcı kararı 2026-11-11): kapanış kartında seslendirme ibaresi ("Narration: AI voice") YAZILMAZ.
    # Müzik atfı (CC BY zorunlu) kendi satırında kalır; müzik kapalıysa satır hiç çıkmaz.
    muzik = _muzik_satiri(k).lstrip(" ·")
    return [k["arsiv"] + ", ".join(f"{a} ({v})" for a, v in c.most_common()),
            k["lisans"] + ", ".join(f"{a} ({v})" for a, v in lis.most_common()),
            k["harita"], *([muzik] if muzik else []), k["liste"]]


def muzik_kunyesi():
    """Kullanılan müzik dosyalarının künyesi (kutuphane/muzik/muzik.json; CC BY atfı). Sentez yatakta boş."""
    dosyalar = A.MUZIK_DOSYASI if isinstance(A.MUZIK_DOSYASI, (list, tuple)) else [A.MUZIK_DOSYASI] if A.MUZIK_DOSYASI else []
    yol = Path(A.MUZIK_KLASORU) / "muzik.json"
    kayit = {k["dosya"]: k for k in json.loads(yol.read_text("utf-8"))} if yol.exists() else {}
    return [kayit[Path(d).name] for d in dosyalar if Path(d).exists() and Path(d).name in kayit]


def _muzik_satiri(k):
    if not A.MUZIK_ACIK:
        return ""
    kun = muzik_kunyesi()
    if not kun:
        return k["muzik"]
    sanatci = ", ".join(dict.fromkeys(x["sanatci"] for x in kun)); lis = ", ".join(dict.fromkeys(x["lisans"] for x in kun))
    return f"{k['muzik_dosya']}{sanatci} ({lis})"
