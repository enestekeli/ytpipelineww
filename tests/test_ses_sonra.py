import unittest

from yardimci import gecici_dizin, proje_yaz, python_calistir

# proje.json → "ses_sonra" (2026-11-18): senaryo aşaması seslendirmeden biter, ses önizlemenin başında üretilir.
KOD = """
from proje import Proje
from asamalar import senaryo as SEN
p = Proje("deneme")
s = SEN.yukle(p)
print(SEN.ses_sonra(p), ",".join(SEN.ses_eksik(p, s)))
(p.yol("ses")).mkdir(exist_ok=True)
p.yol("ses", "s01.json").write_text("{}", "utf-8")
print(",".join(SEN.ses_eksik(p, s)) or "-")
"""


class SesSonra(unittest.TestCase):
    def test_eksik_ses_ve_bayrak(self):
        with gecici_dizin() as d:
            s = {"baslik": "A test title", "sahneler": [
                {"id": "s00", "tip": "baslik", "satir1": "X", "metin": ""},
                {"id": "s01", "tip": "tez", "satir1": "X", "metin": "One two three."},
                {"id": "s02", "tip": "tez", "satir1": "Y", "metin": "Four five."}]}
            proje_yaz(d, "deneme", s, "2026-11-18 10:00", ses_sonra=True)
            r = python_calistir(KOD, env={"HAT_PROJELER": d})
            self.assertEqual(r.returncode, 0, r.stderr)
            ilk, sonra = r.stdout.strip().splitlines()
            self.assertEqual(ilk, "True s01,s02")          # sessiz sahne (s00) ses istemez
            self.assertEqual(sonra, "s02")


if __name__ == "__main__":
    unittest.main()
