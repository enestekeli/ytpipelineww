import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hat"))

from motor.sahneler import dosya_tarih  # noqa: E402


class DosyaTarih(unittest.TestCase):
    # 2026-11-18: "05.01.1942" Amerikalı izleyiciye 1 Mayıs gibi okunuyordu → İngilizcede ay adıyla
    def test_ingilizce_ay_adi(self):
        self.assertEqual(dosya_tarih({"tarih": "05.01.1942"}, "en"), "JAN 05 1942")
        self.assertEqual(dosya_tarih({"tarih": "6.6.1944"}, "en"), "JUN 06 1944")
        self.assertEqual(dosya_tarih({"tarih": "06.1498"}, "en"), "JUN 1498")

    def test_diger_dil_ve_bicim_degismez(self):
        self.assertEqual(dosya_tarih({"tarih": "05.01.1942"}, "tr"), "05.01.1942")
        self.assertEqual(dosya_tarih({"tarih": "1942"}, "en"), "1942")
        self.assertEqual(dosya_tarih({"tarih": "31.13.1942"}, "en"), "31.13.1942")
        self.assertEqual(dosya_tarih({}, "en"), "")


if __name__ == "__main__":
    unittest.main()
