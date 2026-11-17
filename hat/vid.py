# Tarih videosu hattı — tek giriş noktası.
#
#   python hat/vid.py yeni "Konu"              yeni proje — Konu ver (senaryo şablonu yazılır; Claude yazar)
#   python hat/vid.py metin "Başlık" metin.docx [--sinir kullanici]   yeni proje — Metin ver (metin aynen kalır)
#   python hat/vid.py devam <proje>            sıradaki aşamayı çalıştır, sonra onay için dur
#   python hat/vid.py onayla <proje>           bekleyen aşamayı onayla (sonraki aşamanın kilidi açılır)
#   python hat/vid.py sec <proje> <yuva> <kod> [--bas SN]   görsel seçimini değiştir (ör. s03.0 2b)
#   python hat/vid.py geri <proje> <aşama>     önceki bir aşamaya dön (hazirlik|senaryo|gorsel|onizleme|final)
#   python hat/vid.py durum [<proje>]          durum özeti
#   python hat/vid.py calistir <proje>         etkileşimli: her aşamadan sonra terminalde e/h sorar
#   python hat/vid.py haritalar                12 aylık NASA harita mozaiğini bir kez indir (kutuphane/haritalar)
#   python hat/vid.py ritim <proje>            plan ritmi denetimi (kısa planlar, art arda kısa, ilk 60 sn kesme sayısı)
#   python hat/vid.py sablon <proje>           şablon içerik denetimi (YPP): yasak/sınırlı kalıp, benzerlik, yapı çeşidi
#   python hat/vid.py iddialar <proje>         Konu ver: iddia tablosunu senaryoyla eşitle (kaynak/durum doldurulur)
#   python hat/vid.py temizle <proje>          dışa aktarılmış projenin final/ara dosyalarını sil (kopya doğrulanırsa)
import argparse, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")

from proje import ACIKLAMA, PROJELER, TUM_ASAMALAR, Proje  # noqa: E402


def _asama_fonk(ad):
    if ad == "hazirlik":
        from asamalar import hazirlik; return hazirlik.calistir
    if ad == "senaryo":
        from asamalar import senaryo; return senaryo.calistir
    if ad == "gorsel":
        from asamalar import gorsel; return gorsel.calistir
    from asamalar import uretim
    return uretim.onizleme if ad == "onizleme" else uretim.final


def devam(p):
    if p.durum == "bitti":
        print("Proje tamamlandı. Değişiklik için: vid.py geri <proje> <aşama>"); return False
    if p.durum == "onay_bekliyor":
        print(f"'{ACIKLAMA[p.asama]}' onay bekliyor. İnceleyin, sonra: python hat/vid.py onayla {p.slug}")
        return False
    # çözünürlük aşamaya göre: render modülleri (ve işçi süreçleri) yüklenmeden önce ortamda olmalı
    import ayarlar as _A
    _coz = _A.ONIZLEME_COZUNURLUK if p.asama == "onizleme" else _A.SON_COZUNURLUK
    _A.cozunurluk_ayarla(_coz)
    if "motor.sahneler" in sys.modules:
        sys.exit("İç hata: render modülleri çözünürlük ayarlanmadan yüklenmiş.")
    print(f"[{p.slug}] {ACIKLAMA[p.asama]} çalışıyor… ({_coz[0]}x{_coz[1]})", flush=True)
    t0 = time.time()
    ozet = _asama_fonk(p.asama)(p)
    ozet["sure_sn"] = round(time.time() - t0)
    p.onay_bekle(ozet)
    sn = ozet["sure_sn"]
    print(f"\n✔ {ACIKLAMA[p.asama]} bitti ({sn // 60} dk {sn % 60:02d} sn). İncelenecek dosyalar ({p.dir}):")
    if ozet.get("sure_rapor"):
        print(f"   ⏱ {ozet['sure_rapor']}")
    for s in ozet.get("teknik_rapor", []):
        print(f"   ▸ {s}")
    for f in ozet.get("dosyalar", []):
        print(f"   - {f}")
    for u in ozet.get("uyarilar", []):
        print(f"   ! {u}")
    print(f"\nONAY GEREKİYOR → python hat/vid.py onayla {p.slug}")
    return True


def durum(slug=None):
    projeler = [Proje(slug)] if slug else [Proje(d.name) for d in sorted(PROJELER.glob("*")) if (d / "proje.json").exists()]
    for p in projeler:
        cizgi = " → ".join(f"[{a}]" if a == p.asama else a for a in p.asamalar)
        print(f"{p.slug}: {cizgi}   durum: {p.durum}")
        if slug:
            for g in p.d["gecmis"][-8:]:
                print("   ", g)
    if not projeler:
        print("Henüz proje yok: python hat/vid.py yeni \"Konu\"")


def main():
    ap = argparse.ArgumentParser(description="Tarih videosu hattı")
    alt = ap.add_subparsers(dest="komut", required=True)
    a = alt.add_parser("yeni"); a.add_argument("konu"); a.add_argument("--slug")
    for k in ("devam", "onayla", "calistir"):
        alt.add_parser(k).add_argument("proje")
    a = alt.add_parser("sec"); a.add_argument("proje"); a.add_argument("yuva"); a.add_argument("kod")
    a.add_argument("--bas", type=float)
    a = alt.add_parser("geri"); a.add_argument("proje"); a.add_argument("asama", choices=TUM_ASAMALAR)
    a = alt.add_parser("metin", help="Metin ver: metin dosyasından proje aç (sahne taslağı + iddia adayları)")
    a.add_argument("baslik"); a.add_argument("dosya", help=".txt ya da .docx"); a.add_argument("--slug")
    a.add_argument("--sinir", choices=["otomatik", "kullanici"], default="otomatik",
                   help="kullanici: boş satır = yeni sahne")
    alt.add_parser("durum").add_argument("proje", nargs="?")
    a = alt.add_parser("disa_aktar", help="bitmiş videoyu DISA_AKTAR_KLASORU/V<n>'ye kopyala (final onayında otomatik)")
    a.add_argument("proje"); a.add_argument("--yeniden", action="store_true", help="projenin kendi V<n> klasöründeki video ve metni güncel final ile değiştir")
    alt.add_parser("temizle", help="dışa aktarılmış projenin final/önizleme/ara dosyalarını sil (kopya bayt bayt "
                                   "doğrulanırsa), görsel onaylıysa aday karelerini sil, plan önbelleğini sınırla").add_argument("proje")
    alt.add_parser("haritalar")
    alt.add_parser("ritim", help="plan ritmi denetimi (seslendirmeden sonra; ipucu düzeltirken)").add_argument("proje")
    alt.add_parser("sablon", help="şablon içerik denetimi (yasak/sınırlı kalıp, benzerlik, yapı çeşidi); "
                                  "seslendirmeden önce, senaryo yazarken").add_argument("proje")
    alt.add_parser("iddialar", help="Konu ver: iddialar.json'u senaryoyla eşitle (tarih/rakam cümleleri) ve "
                                    "denetim durumunu yaz").add_argument("proje")
    g = ap.parse_args()

    if g.komut == "metin":
        from asamalar import hazirlik
        p = hazirlik.proje_ac(g.baslik, hazirlik.dosyadan_metin(g.dosya, Path(g.dosya).read_bytes()), g.sinir, g.slug)
        print(f"Proje oluşturuldu (Metin ver): {p.dir}\n{hazirlik.taslak_ozeti(p)}\n"
              f"Sıradaki: Claude hazırlığı (“{p.slug} metnini hazırla”), sonra python hat/vid.py devam {p.slug}")
    elif g.komut == "yeni":
        p = Proje.yeni(g.konu, g.slug)
        from asamalar import senaryo
        try:
            senaryo.yukle(p)
        except SystemExit:
            pass
        print(f"Proje oluşturuldu: {p.dir}\n1) {p.yol('senaryo.json')} dosyasını stil_rehberi.md'ye göre yazın\n"
              f"2) python hat/vid.py devam {p.slug}")
    elif g.komut == "devam":
        devam(Proje(g.proje))
    elif g.komut == "onayla":
        p = Proje(g.proje); onceki = p.asama; p.onayla()
        print(f"✔ {ACIKLAMA[onceki]} onaylandı." + ("" if p.durum == "bitti" else
              f" Sıradaki: {ACIKLAMA[p.asama]} → python hat/vid.py devam {p.slug}"))
    elif g.komut == "sec":
        p = Proje(g.proje)
        if p.asama != "gorsel":
            sys.exit("Seçim yalnızca görsel aşamasında değiştirilebilir (gerekirse: geri <proje> gorsel).")
        from asamalar import gorsel
        print(gorsel.sec(p, g.yuva, g.kod, g.bas))
    elif g.komut == "geri":
        Proje(g.proje).geri(g.asama); print("Tamam.")
    elif g.komut == "durum":
        durum(g.proje)
    elif g.komut == "disa_aktar":
        import disa_aktar
        print("↗", disa_aktar.disa_aktar(Proje(g.proje), zorla=g.yeniden))
    elif g.komut == "sablon":
        import json, sablon
        p = Proje(g.proje)
        s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
        sd = sablon.denetle(s, PROJELER, slug=p.slug)
        print("## Şablon denetimi\n" + "\n".join(sd["satirlar"]))
        # vuruş planı + dil matematiği, seslendirme olmadan tahmini zamanlarla (hedef hızın ortası)
        import matematik
        from asamalar.hazirlik import tahmini_ogeler
        ogeler, toplam = tahmini_ogeler(s, p.dil)
        mat, _ = matematik.senaryo_denetimi(s, ogeler, toplam, p.dil)
        print(f"\n## Senaryo matematiği (tahmini zaman: {int(toplam // 60)}:{int(toplam % 60):02d})\n" + "\n".join(mat))
        if sd["hatalar"] or matematik.vurus_alan_hatalari(s):
            sys.exit(1)
    elif g.komut == "iddialar":
        import json, iddia
        p = Proje(g.proje)
        if p.mod == "metin":
            sys.exit("Metin ver projesinin iddia tablosu hazırlık aşamasındadır (hazirlik_ozet.md).")
        s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
        tablo, yeni, dusen = iddia.esitle(p, s)
        print(f"iddialar.json: {len(tablo)} satır ({yeni} yeni, {dusen} satır senaryodan çıktığı için düştü)")
        print("\n".join(iddia.denetle(p, s)["satirlar"][:30]))
    elif g.komut == "ritim":
        import json
        from motor.zaman import ritim_denetimi, zaman_cizelgesi
        p = Proje(g.proje)
        print("\n".join(ritim_denetimi(zaman_cizelgesi(p, json.loads(p.yol("senaryo.json").read_text("utf-8")))[0])[0]))
    elif g.komut == "temizle":
        import ayarlar as A, temizlik
        p = Proje(g.proje)
        print(temizlik.disa_aktarim_sonrasi(p))
        if p.durum == "bitti" or p.asamalar.index(p.asama) > p.asamalar.index("gorsel"):
            print(temizlik.aday_kareleri(p) or "temizlik: aday kareleri zaten yok")
        print(f"temizlik: plan önbelleği sınırı ({A.PLAN_ONBELLEK_GB} GB): {temizlik.plan_onbellegi() / 1e9:.1f} GB silindi")
    elif g.komut == "haritalar":
        import harita_mozaik
        for f in harita_mozaik.hepsini_indir():
            print(f"   {f.name}  {f.stat().st_size // 1_000_000} MB")
    elif g.komut == "calistir":
        p = Proje(g.proje)
        while p.durum != "bitti":
            if p.durum != "onay_bekliyor" and not devam(p):
                break
            if not sys.stdin.isatty():
                break
            if input("Onaylıyor musunuz? [e/h]: ").strip().lower() != "e":
                print("Durduruldu. Düzeltip tekrar çalıştırın."); break
            p.onayla()


if __name__ == "__main__":
    main()
