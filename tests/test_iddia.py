import json, unittest

from yardimci import gecici_dizin, proje_yaz, python_calistir, senaryo, uzun_metin

YAPI = {"kanca": "belge", "iskelet": "karakter", "kapanis": "acik-soru"}
METIN = ("On August 23, 1939, the pact was signed in Moscow. The weather was cold. "
         "About 70,000 soldiers crossed the border two weeks later.")

# iddia modülü Proje ister → proje klasörü HAT_PROJELER ile ayrı süreçte
KOD = """
import json, sys
from proje import Proje
import iddia
p = Proje("bu")
s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
islem = sys.argv[1] if len(sys.argv) > 1 else "esitle"
"""


class _Ortak(unittest.TestCase):
    def calistir(self, d, kod):
        r = python_calistir(KOD + kod, env={"HAT_PROJELER": d})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()


class YaziylaSayilar(unittest.TestCase):
    def test_yaziyla_yil_bilesik_sayi_para(self):
        from asamalar.hazirlik import aday_iddialar

        def al(t):
            return [x["alintilar"] for x in aday_iddialar([{"id": "s", "metin": t}], "en")]
        self.assertEqual(al("The war ended in nineteen forty-five."), [["nineteen forty-five"]])
        self.assertEqual(al("It cost fifty-two ducats."), [["fifty-two ducats"]])
        self.assertEqual(al("A hundred and twenty men died."), [["A hundred and twenty"]])
        self.assertEqual(al("He had two sons and one daughter."), [])
        self.assertEqual(al("Two of them left."), [])


class Esitle(_Ortak):
    def test_adaylar_ve_korunma(self):
        with gecici_dizin() as d:
            pd = proje_yaz(d, "bu", senaryo(METIN, yapi=YAPI), "2026-11-17 10:00", mod="konu")
            self.assertEqual(self.calistir(d, "t, y, du = iddia.esitle(p, s); print(len(t), y, du)"), "2 2 0")
            veri = json.loads((pd / "iddialar.json").read_text("utf-8"))
            veri["iddialar"][0].update(durum="dogru", kaynak="https://example.org/pact", iddia="Pact signed 23 Aug 1939")
            (pd / "iddialar.json").write_text(json.dumps(veri), "utf-8")
            # senaryo değişir: ikinci cümle değişti, ilki aynı → ilkin kaynağı korunur, eski ikinci düşer
            s2 = senaryo(METIN.replace("About 70,000", "Nearly 60,000"), yapi=YAPI)
            (pd / "senaryo.json").write_text(json.dumps(s2), "utf-8")
            self.assertEqual(self.calistir(d, "t, y, du = iddia.esitle(p, s); print(len(t), y, du, t[0]['durum'], t[0]['kaynak'])"),
                             "2 1 1 dogru https://example.org/pact")


class Denetle(_Ortak):
    def _tablo(self, d, durumlar):
        pd = proje_yaz(d, "bu", senaryo(METIN, yapi=YAPI), "2026-11-17 10:00", mod="konu")
        self.calistir(d, "iddia.esitle(p, s)")
        veri = json.loads((pd / "iddialar.json").read_text("utf-8"))
        for x, (dur, kay) in zip(veri["iddialar"], durumlar):
            x.update(durum=dur, kaynak=kay)
        (pd / "iddialar.json").write_text(json.dumps(veri), "utf-8")
        return self.calistir(d, "r = iddia.denetle(p, s); print(len(r['hatalar']), len(r['uyarilar']))")

    def test_tamami_dogru(self):
        with gecici_dizin() as d:
            self.assertEqual(self._tablo(d, [("dogru", "https://a"), ("iddia_degil", "")]), "0 0")

    def test_kaynaksiz_dogru_ve_yanlis_hata(self):
        with gecici_dizin() as d:
            self.assertEqual(self._tablo(d, [("dogru", ""), ("yanlis", "https://b")]), "2 0")

    def test_supheli_uyari(self):
        with gecici_dizin() as d:
            self.assertEqual(self._tablo(d, [("supheli", "https://a"), ("dogrulanamadi", "")]), "0 2")

    def test_tablo_yoksa_ve_aday_yoksa(self):
        with gecici_dizin() as d:
            proje_yaz(d, "bu", senaryo(METIN, yapi=YAPI), "2026-11-17 10:00", mod="konu")
            self.assertEqual(self.calistir(d, "print(len(iddia.denetle(p, s)['hatalar']))"), "1")
        with gecici_dizin() as d:
            proje_yaz(d, "bu", senaryo("No numbers here at all.", yapi=YAPI), "2026-11-17 10:00", mod="konu")
            self.assertEqual(self.calistir(d, "print(len(iddia.denetle(p, s)['hatalar']))"), "0")


class OlguDenetcisiAkisi(unittest.TestCase):
    def test_girdi_ve_uygula(self):
        import subprocess, sys
        from yardimci import KOK
        with gecici_dizin() as d:
            pd = proje_yaz(d, "bu", senaryo(METIN, yapi=YAPI), "2026-11-17 10:00", mod="konu")
            env = {"HAT_PROJELER": d, "PYTHONIOENCODING": "utf-8"}
            import os
            e = dict(os.environ, **env)
            r = subprocess.run([sys.executable, str(KOK / "hat" / "denetim.py"), "iddia-girdi", "bu"], capture_output=True,
                               text=True, encoding="utf-8", env=e)
            self.assertEqual(r.returncode, 0, r.stderr)
            girdi = json.loads((pd / "denetim" / "iddia" / "girdi_1.json").read_text("utf-8"))
            self.assertEqual(len(girdi["satirlar"]), 2)
            self.assertIn("weather", girdi["satirlar"][1]["once"])
            sonuc = [{"id": girdi["satirlar"][0]["id"], "durum": "dogru", "kaynak": "https://x", "iddia": "a"},
                     {"id": girdi["satirlar"][1]["id"], "durum": "dogru", "kaynak": "", "iddia": "b"}]
            (pd / "denetim" / "iddia" / "sonuc_1.json").write_text(json.dumps(sonuc), "utf-8")
            r = subprocess.run([sys.executable, str(KOK / "hat" / "denetim.py"), "iddia-uygula", "bu", "sonuc_*.json", "--yaz"],
                               capture_output=True, text=True, encoding="utf-8", env=e)
            self.assertEqual(r.returncode, 0, r.stderr)
            t = json.loads((pd / "iddialar.json").read_text("utf-8"))["iddialar"]
            self.assertEqual([x["durum"] for x in t], ["dogru", "supheli"])     # kaynaksız "dogru" → supheli


if __name__ == "__main__":
    unittest.main()
