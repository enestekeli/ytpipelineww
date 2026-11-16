import unittest

from yardimci import python_calistir

OLCUM = """
import numpy as np
from motor import sahneler as S
t = np.linspace(0, 1, 256)
eski = np.stack([16 + 228 * t ** 0.96, 13 + 220 * t, 11 + 199 * t ** 1.08], -1).astype(np.uint8)
print(S.KIMLIK["serif"], S.PARSOMEN_SURUM, S.PARSOMEN_KARA, int((S.TON_LUT == eski).all()), S.KIRMIZI)
"""


class Kimlik(unittest.TestCase):
    def _olc(self, k):
        r = python_calistir(OLCUM, env={"HAT_KIMLIK": k})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def test_b_paketle_gelen_birebir(self):
        # 2026-11-16 değişikliği (kimliğe bağlı ton/harita/zemin) B'nin görünümünü değiştirmemeli
        self.assertEqual(self._olc("B"), "LibreBaskerville[wght].ttf 2 (214, 197, 154) 1 (178, 138, 66)")

    def test_c_kendi_paleti_ve_onbellegi(self):
        cikti = self._olc("C")
        self.assertTrue(cikti.startswith("Lora[wght].ttf 2kC (228, 222, 204) 0"), cikti)

    def test_tum_kimliklerin_fontlari_var(self):
        r = python_calistir("import ayarlar as A\n"
                            "print(all((A.FONTLAR / k[a]).exists() for k in A.KIMLIKLER.values() for a in ('serif', 'italik')))")
        self.assertEqual(r.stdout.strip(), "True", r.stderr)


if __name__ == "__main__":
    unittest.main()
