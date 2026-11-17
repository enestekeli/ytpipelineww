import json, unittest

from yardimci import gecici_dizin, proje_yaz, python_calistir, senaryo, uzun_metin

YAPI = {"kanca": "belge", "iskelet": "karakter", "kapanis": "acik-soru"}
VURUS = {"kanca_bitis": "s01", "ilk_cevap": "s01", "doruk": "s01", "asil_cevap": "s01", "tez": ["s01"],
         "tohum_odeme": [{"tohum": "s01", "odeme": "s01"}], "bolumler": [{"bas": "s01", "bitis": "duz"}]}

# senaryo aşaması proje klasörünü modül yüklenirken okur (HAT_PROJELER) → ayrı süreçte çalıştırılır
SABLON_KOD = """
import json
from proje import Proje
from asamalar import senaryo
p = Proje("bu")
try:
    sd = senaryo.sablon_denetimi(p, json.loads(p.yol("senaryo.json").read_text("utf-8")))
    print("GECTI", len(sd["hatalar"]))
except SystemExit as e:
    print("DURDU", str(e).splitlines()[0])
"""


class Dogrula(unittest.TestCase):
    def setUp(self):
        from asamalar import senaryo as SEN
        self.SEN = SEN

    def test_gecerli(self):
        self.SEN.dogrula({"sahneler": [{"id": "s01", "tip": "tez", "satir1": "X", "metin": "a"},
                                       {"id": "s02", "tip": "harita", "ay": 6, "vurgu": [{"metin": "Sea", "lon": 1, "lat": 1}],
                                        "metin": "b"}]})

    def test_hatalar(self):
        for s in ({"sahneler": [{"id": "s01", "tip": "son", "metin": ""}]},
                  {"sahneler": [{"id": "s01", "tip": "harita", "vurgu": [{"metin": "x"}], "metin": ""}]},
                  {"sahneler": [{"id": "s01", "tip": "arsiv", "metin": "x"}]},
                  {"sahneler": []}):
            with self.assertRaises(SystemExit):
                self.SEN.dogrula(s)


class SablonEntegrasyon(unittest.TestCase):
    def _calistir(self, s, **pj):
        with gecici_dizin() as d:
            proje_yaz(d, "bu", s, "2026-11-17 10:00", **pj)
            r = python_calistir(SABLON_KOD, env={"HAT_PROJELER": d})
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.strip()

    def test_konu_ver_yasak_kalipta_durur(self):
        self.assertTrue(self._calistir(senaryo("Let's dive in. " + uzun_metin(1), yapi=YAPI), mod="konu").startswith("DURDU"))

    def test_konu_ver_yapi_yoksa_durur(self):
        self.assertTrue(self._calistir(senaryo(uzun_metin(1)), mod="konu").startswith("DURDU"))

    def test_metin_ver_yalniz_uyarir(self):
        self.assertEqual(self._calistir(senaryo("Let's dive in. " + uzun_metin(1)), mod="metin"), "GECTI 2")

    def test_deneme_projesi_uyarir(self):
        self.assertTrue(self._calistir(senaryo(uzun_metin(1)), mod="konu", deneme=True).startswith("GECTI"))

    def test_temiz_senaryo_gecer(self):
        self.assertEqual(self._calistir(senaryo(uzun_metin(1), yapi=YAPI, vurus=VURUS), mod="konu"), "GECTI 0")

    def test_konu_ver_vurus_plani_yoksa_durur(self):
        cikti = self._calistir(senaryo(uzun_metin(1), yapi=YAPI), mod="konu")
        self.assertTrue(cikti.startswith("DURDU"), cikti)

    def test_konu_ver_iddia_tablosu_yoksa_durur(self):
        cikti = self._calistir(senaryo("About 70,000 men crossed in 1939. " + uzun_metin(1), yapi=YAPI), mod="konu")
        self.assertTrue(cikti.startswith("DURDU"), cikti)


class RehberDenetimi(unittest.TestCase):
    def test_cumle_olcumleri(self):
        from asamalar import senaryo as SEN
        s = senaryo("One two three four. " * 10 + "This sentence is a little longer than the short ones before it today.")
        satirlar, uyarilar = SEN.rehber_denetimi(s, [], 120, 170, "en")
        self.assertTrue(any("Ortalama cümle" in x for x in satirlar))
        self.assertTrue(any("Kısa yumruk" in x for x in uyarilar))


if __name__ == "__main__":
    unittest.main()
