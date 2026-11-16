# Konu ver projelerinde kaynaklı iddia tablosu (2026-11-17).
#
# Metin ver projesinde iddia tablosu hazırlık aşamasında zaten vardı (asamalar/hazirlik.py); Konu ver projesinde senaryoyu
# Claude yazdığı için olgular yalnız "araştırdım" beyanına dayanıyordu. Artık:
#   1. `vid.py iddialar <slug>` senaryodaki tarih/rakam içeren her cümleyi iddialar.json'a aday satır olarak yazar
#      (önceki satırların kaynak ve durumu aynı cümle için korunur; senaryodan çıkan cümlenin satırı düşer).
#   2. Satırlar doldurulur (iddia, kaynak URL, kaynak_baslik, durum) — tercihen yazandan bağımsız olgu denetçisi
#      ajanlarıyla (`denetim.py iddia-girdi` / `iddia-uygula`, brifing `denetim_brifing/iddia.md`).
#   3. Senaryo aşaması seslendirmeden önce tabloyu denetler: eksik/bekleyen satır, kaynaksız "dogru", "yanlis" → DURUR;
#      "supheli" / "dogrulanamadi" → uyarı (cümle çekinceyle yeniden kurulur ya da çıkarılır).
# Durumlar: dogru | supheli | yanlis | dogrulanamadi | iddia_degil (anlatı süsü: "two days later", sıra sayısı …) | bekliyor
import json, re

from asamalar.hazirlik import DURUMLAR, aday_iddialar

DURUMLAR = dict(DURUMLAR, iddia_degil="· iddia değil")


def _anahtar(sahne, cumle):
    return sahne + "|" + re.sub(r"\s+", " ", cumle.strip().lower())


def esitle(p, s):
    """iddialar.json'u senaryoyla eşitler. Dönüş: (iddialar, yeni_sayısı, düşen_sayısı)."""
    yol = p.yol("iddialar.json")
    eski = json.loads(yol.read_text("utf-8")) if yol.exists() else {"iddialar": [], "oneriler": []}
    eski_satir = {_anahtar(x["sahne"], x.get("cumle", "")): x for x in eski["iddialar"]}
    adaylar = aday_iddialar(s["sahneler"], p.dil)
    yeni, sonuc = 0, []
    for a in adaylar:
        e = eski_satir.pop(_anahtar(a["sahne"], a["cumle"]), None)
        if e:
            a.update({k: e[k] for k in ("iddia", "kaynak", "kaynak_baslik", "durum", "not_") if k in e})
            a.update({k: e[k] for k in e if k not in a})               # ek alanlar (ör. kaynaklar listesi) korunur
        else:
            yeni += 1
        a["id"] = f"i{len(sonuc) + 1:03d}"
        sonuc.append(a)
    dusen = len(eski_satir)
    yol.write_text(json.dumps(dict(iddialar=sonuc, oneriler=eski.get("oneriler", [])), ensure_ascii=False, indent=1),
                   "utf-8")
    return sonuc, yeni, dusen


def denetle(p, s):
    """dict(hatalar, uyarilar, satirlar) — senaryo aşamasında seslendirmeden önce."""
    yol = p.yol("iddialar.json")
    if not yol.exists():
        if not aday_iddialar(s["sahneler"], p.dil):
            return dict(hatalar=[], uyarilar=[], satirlar=["Tarih/rakam içeren cümle yok"])
        return dict(hatalar=["iddialar.json yok — `python hat/vid.py iddialar <slug>` ile aday tabloyu üret, kaynakla"],
                    uyarilar=[], satirlar=["⛔ İddia tablosu yok"])
    iddialar = json.loads(yol.read_text("utf-8"))["iddialar"]
    var = {_anahtar(x["sahne"], x.get("cumle", "")) for x in iddialar}
    eksik = [a for a in aday_iddialar(s["sahneler"], p.dil) if _anahtar(a["sahne"], a["cumle"]) not in var]
    hatalar, uyarilar = [], []
    if eksik:
        hatalar.append(f"{len(eksik)} tarih/rakam cümlesi tabloda yok (senaryo değişmiş) — `vid.py iddialar` ile eşitle: "
                       + " | ".join(f"{a['sahne']}: “{a['cumle'][:70]}”" for a in eksik[:4]))
    for x in iddialar:
        d = x.get("durum", "bekliyor")
        ad = f"{x['id']} ({x['sahne']}) “{x.get('cumle', '')[:80]}”"
        if d not in DURUMLAR:
            hatalar.append(f"{ad}: durum '{d}' geçersiz ({', '.join(DURUMLAR)})")
        elif d == "bekliyor":
            hatalar.append(f"{ad}: kaynaklandırılmadı")
        elif d == "dogru" and not str(x.get("kaynak", "")).startswith("http"):
            hatalar.append(f"{ad}: 'dogru' ama kaynak URL yok")
        elif d == "yanlis":
            hatalar.append(f"{ad}: kaynaklarla çelişiyor — {x.get('not_') or 'düzelt'}")
        elif d in ("supheli", "dogrulanamadi"):
            notu = str(x.get("not_", ""))
            notu = notu if len(notu) <= 160 else notu[:157] + "…"          # tam not iddialar.json'da
            uyarilar.append(f"{ad}: {DURUMLAR[d]} — çekinceyle yeniden kur ya da çıkar"
                            + (f" ({notu})" if notu else "") + (f" · öneri: {x['oneri']}" if x.get("oneri") else ""))
    sayim = {d: sum(1 for x in iddialar if x.get("durum") == d) for d in DURUMLAR}
    kaynaklar = {x.get("kaynak") for x in iddialar if x.get("kaynak")}
    satirlar = [f"{len(iddialar)} satır · " + " · ".join(f"{DURUMLAR[d]} {n}" for d, n in sayim.items() if n)
                + f" · {len(kaynaklar)} ayrı kaynak"]
    bekleyen = sum(1 for h in hatalar if "kaynaklandırılmadı" in h)
    satirlar += [f"⛔ {h}" for h in hatalar if "kaynaklandırılmadı" not in h]
    if bekleyen:
        satirlar.append(f"⛔ {bekleyen} satır kaynaklandırılmadı")
    satirlar += [f"⚠ {u}" for u in uyarilar]
    return dict(hatalar=hatalar, uyarilar=uyarilar, satirlar=satirlar)
