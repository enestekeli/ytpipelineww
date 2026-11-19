import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hat"))

from motor.zaman import ipucu_zamani  # noqa: E402


class Ipucu(unittest.TestCase):
    # 2026-11-18: tr_kucuk "Institute"u "ınstitute" yapıyordu; küçük harfli ipucu büyük harfle söylenen kelimeyi bulamıyordu
    def test_buyuk_kucuk_i_farki_yok(self):
        oge = {"pad": 0.0, "kelimeler": [{"t": 0.0, "w": "The"}, {"t": 0.4, "w": "Institute"}, {"t": 1.0, "w": "plant"}]}
        self.assertEqual(ipucu_zamani(oge, "institute", None), 0.4)
        self.assertEqual(ipucu_zamani(oge, "INSTITUTE", None), 0.4)
        self.assertIsNone(ipucu_zamani(oge, "Congress", None))

    def test_turkce_i_harfleri(self):
        oge = {"pad": 0.0, "kelimeler": [{"t": 0.0, "w": "İstanbul"}, {"t": 0.5, "w": "IRMAK"}]}
        self.assertEqual(ipucu_zamani(oge, "istanbul", None), 0.0)
        self.assertEqual(ipucu_zamani(oge, "ırmak", None), 0.5)


if __name__ == "__main__":
    unittest.main()
