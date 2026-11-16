import json, unittest
from unittest import mock

from yardimci import gecici_dizin, senaryo

import seslendirme as SS
from asamalar import senaryo as SEN
import sablon as S


class Telaffuz(unittest.TestCase):
    def _sozluk(self, d, veri):
        from pathlib import Path
        f = Path(d) / "telaffuz.json"
        f.write_text(json.dumps(veri), "utf-8")
        return mock.patch.object(SS, "TELAFFUZ_DOSYA", f)

    def test_uygula_iyelik_ve_tam_kelime(self):
        with gecici_dizin() as d, self._sozluk(d, {"en": {"Khedive": "keh-DEEV", "Ras": "RAHS"}}):
            self.assertEqual(SS.telaffuz_uygula("The Khedive's debt. Khedives. Ras Tafari. Rasputin.", "en"),
                             "The keh-DEEV's debt. Khedives. RAHS Tafari. Rasputin.")

    def test_bosluklu_okunus_ve_aciklama_yok_sayilir(self):
        with gecici_dizin() as d, self._sozluk(d, {"_aciklama": "x", "en": {"Mannerheim": "MAN er hime", "_not": "y"}}):
            self.assertEqual(SS.telaffuz_sozlugu("en"), {})
            self.assertEqual(SS.telaffuz_uygula("Mannerheim", "en"), "Mannerheim")

    def test_dosya_yoksa_degismez(self):
        with gecici_dizin() as d:
            from pathlib import Path
            with mock.patch.object(SS, "TELAFFUZ_DOSYA", Path(d) / "yok.json"):
                self.assertEqual(SS.telaffuz_uygula("Khedive", "en"), "Khedive")


class CiftOkunus(unittest.TestCase):
    def test_bulur_ve_ay_adini_atlar(self):
        s = {"sahneler": [{"id": "s01", "metin": "In August the lead ship read the record."},
                          {"id": "s02", "metin": "The lead was heavy."}]}
        self.assertEqual(SEN.cift_okunus(s), [("lead", "s01"), ("read", "s01"), ("record", "s01")])


class BelirsizOtorite(unittest.TestCase):
    def test_dorduncuye_kadar_serbest(self):
        dort = " ".join(["Historians believe it was gold."] * 4)
        self.assertFalse([x for x in S.sinirli_bul(senaryo(dort)) if "otorite" in x[0]])
        bes = dort + " Many argue it was debt."
        self.assertTrue([x for x in S.sinirli_bul(senaryo(bes)) if "otorite" in x[0]])


if __name__ == "__main__":
    unittest.main()
