# YouTube bölüm listesi (chapters) — kimlik C "hesap kalemi" biçimi (2026-11-18, kanal_kimligi/KIMLIK.md):
#   00:00 Entry 017 · mm:ss Fuel — Forty days of diesel · … · mm:ss Paid by the farmers of Ukraine
# YouTube kuralları: ilk bölüm 00:00, en az 3 bölüm, her bölüm ≥ 10 sn. Kısa kalan bölüm bir öncekine katılır.
EN_KISA = 10.0
ETIKET = {"en": ("Entry {}", "Opening", "Paid by {}"), "tr": ("Kayıt {}", "Açılış", "Ödeyen: {}"),
          "de": ("Eintrag {}", "Einstieg", "Bezahlt von {}")}


def zaman(sn):
    sn = int(sn)
    return f"{sn // 3600}:{sn % 3600 // 60:02d}:{sn % 60:02d}" if sn >= 3600 else f"{sn // 60:02d}:{sn % 60:02d}"


def _kalem(k):
    return " ".join(w.capitalize() for w in k.split())


def bolum_listesi(s, ogeler, dil="en"):
    """([(sn, ad)], uyarılar)."""
    et = ETIKET.get(dil, ETIKET["en"])
    acilis = next((sh for sh in s.get("sahneler", []) if sh.get("tip") == "dosya"), None)
    bolumler = [(0.0, et[0].format(acilis["dosya"]) if acilis and acilis.get("dosya") else et[1])]
    uyarilar = []
    for o in ogeler:
        sh = o["sahne"]
        if sh.get("tip") == "baslik":
            k, b = (sh.get("satir1") or "").strip(), (sh.get("satir2") or "").strip()
            ad = f"{_kalem(k)} — {b}" if k and b else (b or _kalem(k))
        elif sh.get("tip") == "muhur" and sh.get("odeyen"):
            ad = et[2].format(sh["odeyen"])
        else:
            continue
        if o["bas"] - bolumler[-1][0] < EN_KISA:
            uyarilar.append(f"“{ad}” bir öncekinden {o['bas'] - bolumler[-1][0]:.0f} sn sonra başlıyor (YouTube ≥ {EN_KISA:g} sn): "
                            "listeye alınmadı")
            continue
        bolumler.append((o["bas"], ad))
    if len(bolumler) < 3:
        uyarilar.append(f"{len(bolumler)} bölüm: YouTube en az 3 ister, açıklamaya bölüm listesi konmaz")
    return bolumler, uyarilar


def yaz(p, s, ogeler, hedef):
    bolumler, uyarilar = bolum_listesi(s, ogeler, p.dil)
    hedef.write_text("".join(f"{zaman(t)} {ad}\n" for t, ad in bolumler), "utf-8")
    return uyarilar
