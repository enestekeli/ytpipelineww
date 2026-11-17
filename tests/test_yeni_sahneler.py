import unittest

from yardimci import python_calistir

# sahneler modül yüklenirken kimliği okur → ayrı süreçte (HAT_KIMLIK)
CIZ = """
import numpy as np
from motor import sahneler as S
S.CTX.update(dil="en", cozum={}, harita={})
dosya = dict(sahne=dict(id="s00", tip="dosya", dosya="017", tarih="22.06.1941", yer="Brest-Litovsk"), bas=0, sure=3.6,
             ses_bas=None, ses_sure=0, kelimeler=[])
bas = dict(sahne=dict(id="s01", tip="baslik", satir1="PART ONE", satir2="The pepper road", alt="Venice, 1490s"), bas=0,
           sure=2.8, ses_bas=None, ses_sure=0, kelimeler=[], baslik_no=2)
a = np.asarray(S.SAHNELER["dosya"](dosya, 0.5).convert("RGB")).astype(int)
b = np.asarray(S.SAHNELER["dosya"](dosya, 3.5).convert("RGB")).astype(int)
c = np.asarray(S.SAHNELER["baslik"](bas, 2.0).convert("RGB")).astype(int)
print(a.shape[1], a.shape[0], int(np.abs(a - b).mean() > 0.5), int(c.std() > 5), S.KIMLIK.get("baslik_duzen"),
      len(S.dosya_zamanlari(dosya)))
"""


class YeniSahneler(unittest.TestCase):
    def test_c_dosya_ve_izgara_cizilir(self):
        r = python_calistir(CIZ, env={"HAT_KIMLIK": "C"})
        self.assertEqual(r.returncode, 0, r.stderr)
        w, h, fark, dolu, duzen, n = r.stdout.split()
        self.assertEqual((w, h), ("1920", "1080"))
        self.assertEqual(fark, "1")            # çevrilen harfler ile oturmuş hâl farklı
        self.assertEqual(dolu, "1")
        self.assertEqual(duzen, "izgara")
        self.assertEqual(n, str(len("017") + len("22.06.1941") + len("Brest-Litovsk")))

    def test_b_eski_bolum_karti(self):
        r = python_calistir(CIZ, env={"HAT_KIMLIK": "B"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.split()[4], "None")

    def test_dogrula_dosya(self):
        from asamalar import senaryo as SEN
        SEN.dogrula({"sahneler": [{"id": "s00", "tip": "dosya", "dosya": "001", "tarih": "1941", "yer": "Moscow", "metin": ""}]})
        with self.assertRaises(SystemExit):
            SEN.dogrula({"sahneler": [{"id": "s00", "tip": "dosya", "dosya": "001", "metin": ""}]})

    def test_acilis_denetimi(self):
        r = python_calistir("from asamalar import senaryo as SEN\n"
                            "s = {'sahneler': [{'id': 's01', 'tip': 'tez', 'satir1': 'X', 'metin': 'One two.'}]}\n"
                            "sat, uy = SEN.rehber_denetimi(s, [], 60, 170, 'en')\n"
                            "print(any('Açılış ritüeli yok' in x for x in uy))", env={"HAT_KIMLIK": "C"})
        self.assertEqual(r.stdout.strip(), "True", r.stderr)


if __name__ == "__main__":
    unittest.main()
