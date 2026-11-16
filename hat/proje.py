# Proje durumu ve onay kapıları. Her aşama bitince "onay_bekliyor"a geçer; onay gelmeden sonraki aşama çalışmaz.
import json, os, re, time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
PROJELER = Path(os.environ.get("HAT_PROJELER") or KOK / "projeler")      # testler geçici klasör verebilir
ASAMALAR = ["senaryo", "gorsel", "onizleme", "final"]
# "Metin ver" modunda kullanıcının metni hazırdır: önce sahne bölme + iddia tablosu onaylanır
METIN_ASAMALARI = ["hazirlik"] + ASAMALAR
TUM_ASAMALAR = METIN_ASAMALARI
ACIKLAMA = {"hazirlik": "Metin hazırlığı (sahne bölme + iddia tablosu)", "senaryo": "Senaryo + seslendirme",
            "gorsel": "Görsel/klip seçimi", "onizleme": "Düşük kaliteli önizleme", "final": "Son render"}


def slugla(s):
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return re.sub(r"[^a-z0-9]+", "-", s.translate(tr).lower()).strip("-")[:48]


class Proje:
    def __init__(self, slug):
        self.slug = slug
        self.dir = PROJELER / slug
        self.dosya = self.dir / "proje.json"
        if not self.dosya.exists():
            raise SystemExit(f"Proje yok: {slug}  (mevcutlar: {', '.join(p.name for p in PROJELER.glob('*') if p.is_dir())})")
        self.d = json.loads(self.dosya.read_text("utf-8"))

    @classmethod
    def yeni(cls, konu, slug=None, mod="konu", **ek):
        """mod: "konu" (senaryoyu Claude yazar) | "metin" (kullanıcının metni; ilk aşama hazırlık)."""
        slug = slug or slugla(konu)
        if not slug:
            raise SystemExit("Başlıktan proje adı çıkarılamadı")
        d = PROJELER / slug
        if (d / "proje.json").exists():
            raise SystemExit(f"Bu isimde proje zaten var: {slug}")
        d.mkdir(parents=True)
        import ayarlar as A
        ek.setdefault("dil", A.VIDEO_DIL)              # Metin ver: hazırlık metinden algılayıp günceller
        (d / "proje.json").write_text(json.dumps(dict(
            slug=slug, konu=konu, mod=mod, olusturma=time.strftime("%Y-%m-%d %H:%M"),
            asama="hazirlik" if mod == "metin" else "senaryo", durum="hazirlaniyor", gecmis=[], **ek),
            ensure_ascii=False, indent=1), "utf-8")
        return cls(slug)

    @property
    def mod(self):
        return self.d.get("mod", "konu")

    @property
    def dil(self):
        """Videonun dili. Dil alanı olmayan eski projeler Türkçedir."""
        return self.d.get("dil", "tr")

    @property
    def asamalar(self):
        return METIN_ASAMALARI if self.mod == "metin" else ASAMALAR

    def kaydet(self):
        self.dosya.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")

    def yol(self, *p):
        return self.dir.joinpath(*p)

    @property
    def asama(self):
        return self.d["asama"]

    @property
    def durum(self):
        return self.d["durum"]

    def olay(self, metin):
        self.d["gecmis"].append(f"{time.strftime('%Y-%m-%d %H:%M')}  {metin}")
        self.kaydet()

    def onay_bekle(self, ozet):
        self.d["durum"] = "onay_bekliyor"
        self.d["inceleme"] = ozet
        self.olay(f"{self.asama}: tamamlandı, onay bekliyor")

    def onayla(self):
        if self.durum != "onay_bekliyor":
            raise SystemExit(f"Onaylanacak bir şey yok (aşama: {self.asama}, durum: {self.durum}).")
        self.olay(f"{self.asama}: ONAYLANDI")
        i = self.asamalar.index(self.asama)
        if i + 1 < len(self.asamalar):
            self.d["asama"], self.d["durum"] = self.asamalar[i + 1], "hazirlaniyor"
        else:
            self.d["durum"] = "bitti"
        self.d.pop("inceleme", None)
        self.kaydet()
        if self.durum == "bitti" and self.asama == "final":     # final onaylandı → bitmiş videoyu dışa aktar
            import disa_aktar
            print(f"  ↗ dışa aktarıldı: {disa_aktar.disa_aktar(self)}")
        elif self.asamalar[i] == "gorsel":                       # seçim onaylandı: aday kareleri artık gereksiz
            import temizlik
            rapor = temizlik.aday_kareleri(self)
            if rapor:
                print(f"  {rapor}")

    def geri(self, asama):
        if asama not in self.asamalar:
            raise SystemExit(f"Aşama şunlardan biri olmalı: {', '.join(self.asamalar)}")
        if self.asamalar.index(asama) > self.asamalar.index(self.asama) and self.durum != "bitti":
            raise SystemExit("İleri atlanamaz; yalnızca geri dönülebilir.")
        self.d["asama"], self.d["durum"] = asama, "hazirlaniyor"
        self.olay(f"{asama} aşamasına geri dönüldü")
