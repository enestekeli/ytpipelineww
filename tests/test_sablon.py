import unittest

from yardimci import gecici_dizin, proje_yaz, senaryo, uzun_metin

import sablon as S

YAPI = {"kanca": "belge", "iskelet": "karakter", "kapanis": "acik-soru"}


class YasakKalip(unittest.TestCase):
    def test_kurucu_kanal_muhru_ve_yapay_zeka_agzi(self):
        b = S.yasak_bul(senaryo("And that is the real reason Finland survived. Let's dive in. A tapestry of lies."))
        adlar = " ".join(a for a, _ in b)
        self.assertIn("mühür", adlar)
        self.assertIn("dive in", adlar)
        self.assertIn("tapestry", adlar)

    def test_baslik_formulleri(self):
        for b in ("The Real Reason Spain Stayed Out", "Why Spain Stayed Out — It Wasn't Fear",
                  "The True Origin of the Euro", "What Historians Get Wrong About Rome"):
            self.assertTrue(S.yasak_bul(senaryo("Plain text.", baslik=b)), b)
        self.assertFalse(S.yasak_bul(senaryo("Plain text.", baslik="Spain's Gold Went to Moscow")))

    def test_yol_haritasi_yalniz_ilk_uc_dakikada(self):
        self.assertTrue(S.yasak_bul(senaryo("We'll look at three things. " + uzun_metin(1, 100))))
        gec = uzun_metin(1, S.ILK3_KELIME + 50) + " We'll look at three things."
        self.assertFalse(S.yasak_bul(senaryo(gec)))

    def test_temiz_metin(self):
        self.assertFalse(S.yasak_bul(senaryo("Spring, 1948. The guards outside the palace changed shifts at dawn.")))


class SinirliKalip(unittest.TestCase):
    def test_sinir_asilinca(self):
        m = " ".join("It wasn't the gold. It was the debt." for _ in range(9))
        b = S.sinirli_bul(senaryo(m))
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0][1], 9)

    def test_sinirda_sorun_yok(self):
        m = " ".join("It wasn't the gold. It was the debt." for _ in range(8))
        self.assertFalse(S.sinirli_bul(senaryo(m)))


class Benzerlik(unittest.TestCase):
    def test_ortak_parca_bulunur(self):
        ortak = "the convoy left the harbor at night under a sky full of smoke and"
        a = senaryo(uzun_metin(1) + " " + ortak + " " + uzun_metin(2))
        b = senaryo(uzun_metin(3) + " " + ortak + " " + uzun_metin(4))
        sonuc = S.benzerlik(a, [("eski", "", b)])
        self.assertEqual(sonuc[0][0], "eski")
        self.assertTrue(any("convoy left the harbor" in p for p in sonuc[0][2]))

    def test_alakasiz_metinler(self):
        self.assertEqual(S.benzerlik(senaryo(uzun_metin(1)), [("eski", "", senaryo(uzun_metin(2)))]), [])

    def test_kanal_kalibi_iki_videoda_gecmeli(self):
        kalip = "if you made it this far thank you"
        yeni = senaryo(uzun_metin(1) + " " + kalip)
        bir = [("a", "", senaryo(uzun_metin(2) + " " + kalip))]
        iki = bir + [("b", "", senaryo(uzun_metin(3) + " " + kalip))]
        self.assertEqual(S.kanal_kaliplari(yeni, bir), [])
        self.assertEqual(S.kanal_kaliplari(yeni, iki), [kalip])


class YapiCesidi(unittest.TestCase):
    def test_eksik_ve_gecersiz(self):
        self.assertTrue(S.yapi_denetimi(senaryo("x"), [])[0])
        self.assertTrue(S.yapi_denetimi(senaryo("x", yapi={"kanca": "yok", "iskelet": "karakter", "kapanis": "acik-soru"}), [])[0])
        self.assertEqual(S.yapi_denetimi(senaryo("x", yapi=YAPI), []), ([], []))

    def test_art_arda_ayni_kanca_ve_uclu(self):
        onceki = [("a", "1", senaryo("x", yapi=YAPI))]
        h, u = S.yapi_denetimi(senaryo("x", yapi=YAPI), onceki)
        self.assertFalse(h)
        self.assertTrue(any("Kanca" in x for x in u))
        self.assertTrue(any("üçlüsü" in x for x in u))

    def test_baska_kanca_temiz(self):
        onceki = [("a", "1", senaryo("x", yapi=YAPI))]
        yeni = dict(YAPI, kanca="mit-masal", iskelet="dosya")
        self.assertEqual(S.yapi_denetimi(senaryo("x", yapi=yeni), onceki), ([], []))


class Baslik(unittest.TestCase):
    def test_ayni_ilk_uc_kelime(self):
        onceki = [("a", "1", senaryo("x", baslik="Why Stalin Never Took Finland"))]
        self.assertTrue(S.baslik_denetimi(senaryo("x", baslik="Why Stalin Never Bombed London"), onceki))
        self.assertFalse(S.baslik_denetimi(senaryo("x", baslik="Finland's Winter Bargain"), onceki))

    def test_seri_adi_muaf(self):
        onceki = [("a", "1", senaryo("x", baslik="Ledger of Empires: Spain"))]
        s = senaryo("x", baslik="Ledger of Empires: Portugal", seri="Ledger of Empires")
        self.assertFalse(S.baslik_denetimi(s, onceki))


class OncekiSenaryolar(unittest.TestCase):
    def test_deneme_kisa_ve_kendisi_atlanir(self):
        with gecici_dizin() as d:
            proje_yaz(d, "eski", senaryo(uzun_metin(1)), "2026-11-01 10:00")
            proje_yaz(d, "deneme", senaryo(uzun_metin(2)), "2026-11-02 10:00", deneme=True)
            proje_yaz(d, "kisa", senaryo("too short"), "2026-11-03 10:00")
            proje_yaz(d, "bu", senaryo(uzun_metin(3)), "2026-11-04 10:00")
            self.assertEqual([x[0] for x in S.onceki_senaryolar(d, haric="bu")], ["eski"])

    def test_denetle_ozet(self):
        with gecici_dizin() as d:
            sd = S.denetle(senaryo("Let's dive in.", yapi=YAPI), d)
            self.assertTrue(sd["hatalar"])
            self.assertTrue(any(x.startswith("⛔") for x in sd["satirlar"]))


if __name__ == "__main__":
    unittest.main()
