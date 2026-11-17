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


MUHUR = """
import numpy as np
from motor import sahneler as S
from motor import zaman as Z
S.CTX.update(dil="en", cozum={}, harita={})
acilis = dict(id="s00", tip="dosya", dosya="017", tarih="22.06.1941", yer="Brest-Litovsk", alt="Book II · The Second World War")
m = dict(id="s09", tip="muhur", odeyen="the grain farmers of Ukraine", sonraki=dict(dosya="018", tarih="06.06.1944", yer="Normandy"))
class P:
    def yol(self, *a): return None
og, _ = Z.zaman_cizelgesi(P(), {"sahneler": [acilis, m]})
o = og[1]
kare = lambda t: np.asarray(S.SAHNELER["muhur"](o, t).convert("RGB")).astype(int)
once, damga, sonra = kare(0.2), kare(1.5), kare(4.8)
alt = (slice(860, 915), slice(363, 1150))                 # "Paid by" satırının bölgesi (1080p; tasarım y 578)
print(o["sahne"]["dosya"], o["sahne"]["alt"], round(o["sure"], 1),
      int(np.abs(damga[alt] - once[alt]).max() > 60),
      int(np.abs(once - damga).mean() > 0.3), int(np.abs(damga - sonra).mean() > 0.3),
      int(np.abs(once[alt] - np.asarray(S.SAHNELER["dosya"](og[0], 9.0).convert("RGB"))[alt].astype(int)).max() < 40))
"""


class YeniSahneler(unittest.TestCase):
    def test_muhur_paid_ve_sonraki_kayit(self):
        r = python_calistir(MUHUR, env={"HAT_KIMLIK": "C"})
        self.assertEqual(r.returncode, 0, r.stderr)
        no, *alt, sure, satir_geldi, damga_var, gecis_var, sessiz_bas = r.stdout.split()
        self.assertEqual(no, "017")                       # kayıt alanları açılış kartından gelir
        self.assertEqual(" ".join(alt), "Book II · The Second World War")
        self.assertEqual(sure, "5.4")                     # sonraki kayıt varsa uzun süre
        self.assertEqual((damga_var, gecis_var), ("1", "1"))
        self.assertEqual(sessiz_bas, "1")                 # "Paid by" satırı mühürden önce görünmez (saydamlık gerçekten uygulanır)
        self.assertEqual(satir_geldi, "1")                # ... ve mühürden sonra görünür (bölge doğru)

    def test_yaz_saydam_karistirir(self):
        r = python_calistir("from PIL import Image\nfrom motor import sahneler as S\n"
                            "im = Image.new('RGBA', (300, 120), (200, 200, 200, 255))\n"
                            "S.yaz_saydam(im, (5, 5), 'HHH', S.font(S.SERIF, 60, 700), (0, 0, 0, 0))\n"
                            "a = im.convert('RGB').getextrema()\n"
                            "S.yaz_saydam(im, (5, 5), 'HHH', S.font(S.SERIF, 60, 700), (0, 0, 0, 128))\n"
                            "b = im.convert('RGB').getextrema()\n"
                            "print(a[0][0], b[0][0])", env={"HAT_KIMLIK": "C"})
        self.assertEqual(r.returncode, 0, r.stderr)
        sifir, yarim = map(int, r.stdout.split())
        self.assertEqual(sifir, 200)                      # alfa 0: hiç iz yok
        self.assertTrue(80 <= yarim <= 120, yarim)        # alfa 128: yarı karışım, tam siyah değil

    def test_cizim_sekil_karistirir(self):
        r = python_calistir("from PIL import Image\nfrom motor import sahneler as S\n"
                            "im = Image.new('RGBA', (100, 100), (200, 200, 200, 255)); d = S.Cizim(im)\n"
                            "d.rectangle((10, 10, 90, 90), outline=(0, 0, 0, 128), width=4)\n"
                            "d.line([(0, 50), (100, 50)], fill=(0, 0, 0, 0), width=6)\n"
                            "d.ellipse((30, 30, 70, 70), fill=(0, 0, 0, 255))\n"
                            "print(im.getpixel((11, 50))[0], im.getpixel((50, 20))[0], im.getpixel((50, 50))[0], im.getpixel((11, 50))[3])",
                            env={"HAT_KIMLIK": "C"})
        self.assertEqual(r.returncode, 0, r.stderr)
        kenar, bos, dolu, alfa = map(int, r.stdout.split())
        self.assertTrue(80 <= kenar <= 120, kenar)          # yarı saydam çerçeve karışır
        self.assertEqual(bos, 200)                          # alfa 0 çizgi iz bırakmaz
        self.assertEqual(dolu, 0)                           # opak çizim olduğu gibi
        self.assertEqual(alfa, 255)                         # tuval opak kalır

    def test_kapanis_denetimi(self):
        r = python_calistir("from asamalar import senaryo as SEN\n"
                            "s = {'sahneler': [{'id': 's01', 'tip': 'tez', 'satir1': 'X', 'metin': 'One two.'}]}\n"
                            "sat, uy = SEN.rehber_denetimi(s, [], 60, 170, 'en')\n"
                            "print(any('Kapanış ritüeli yok' in x for x in uy))", env={"HAT_KIMLIK": "C"})
        self.assertEqual(r.stdout.strip(), "True", r.stderr)

    def test_dogrula_muhur(self):
        from asamalar import senaryo as SEN
        SEN.dogrula({"sahneler": [{"id": "s09", "tip": "muhur", "odeyen": "the farmers", "metin": ""}]})
        with self.assertRaises(SystemExit):
            SEN.dogrula({"sahneler": [{"id": "s09", "tip": "muhur", "metin": ""}]})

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
