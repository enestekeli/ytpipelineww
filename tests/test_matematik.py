import unittest

import yardimci  # noqa: F401  (hat yolunu ekler)
import matematik as M

VURUS_TAM = {"kanca_bitis": "s01", "ilk_cevap": "s01", "doruk": "s01", "asil_cevap": "s01", "tez": ["s01"],
             "tohum_odeme": [{"tohum": "s01", "odeme": "s01"}], "bolumler": [{"bas": "s01", "bitis": "duz"}]}


def kurgu(n=28, sahne_sn=60.0, metin=None):
    """n sahnelik, her biri sahne_sn süren kurgu zaman çizelgesi (ogeler) ve senaryo."""
    metin = metin or ("In 1941 Churchill met Roosevelt in Placentia Bay. They signed 8 points. "
                      "It was short. Very short. The Atlantic Charter changed the war for 26 nations.")
    sahneler = [dict(id=f"s{i + 1:02d}", tip="tez", satir1="X", metin=metin) for i in range(n)]
    ogeler, t = [], 0.0
    for sh in sahneler:
        ogeler.append(dict(sahne=sh, bas=t, sure=sahne_sn, ses_bas=t, ses_sure=sahne_sn - 1, kelimeler=[]))
        t += sahne_sn
    return dict(sahneler=sahneler), ogeler, t


def sid(i):
    return f"s{i:02d}"


class VurusAlani(unittest.TestCase):
    def test_eksik_gecersiz_gecerli(self):
        self.assertTrue(M.vurus_alan_hatalari({"sahneler": [{"id": "s01"}]}))
        self.assertEqual(M.vurus_alan_hatalari({"sahneler": [{"id": "s01"}], "vurus": VURUS_TAM}), [])
        bozuk = dict(VURUS_TAM, doruk="s99", bolumler=[{"bas": "s01", "bitis": "patlama"}])
        h = M.vurus_alan_hatalari({"sahneler": [{"id": "s01"}], "vurus": bozuk})
        self.assertEqual(len(h), 2)


class SenaryoDenetimi(unittest.TestCase):
    def setUp(self):
        self.s, self.ogeler, self.toplam = kurgu()          # 28 sahne × 60 sn = 28 dk

    def _vurus(self, **ek):
        v = dict(kanca_bitis=sid(1), ilk_cevap=sid(6), doruk=sid(16), asil_cevap=sid(22), bugun=sid(25),
                 acilis_imgesi_donus=sid(27), tez=[sid(1), sid(8), sid(14), sid(20), sid(27)],
                 tohum_odeme=[{"tohum": sid(1), "odeme": sid(27)}, {"tohum": sid(2), "odeme": sid(18)},
                              {"tohum": sid(4), "odeme": sid(20)}, {"tohum": sid(5), "odeme": sid(24)}],
                 bolumler=[{"bas": sid(i), "bitis": "ucurum" if i in (4, 10, 16) else "duz"} for i in range(2, 29, 2)])
        v.update(ek)
        return v

    def test_hedefe_uyan_plan(self):
        self.s["vurus"] = self._vurus()
        satir, uyari = M.senaryo_denetimi(self.s, self.ogeler, self.toplam, "tr")   # yalnız vuruş (dil ölçüsü İngilizce)
        self.assertEqual(uyari, [], satir)

    def test_erken_doruk_ve_az_tohum(self):
        self.s["vurus"] = self._vurus(doruk=sid(5), tohum_odeme=[{"tohum": sid(1), "odeme": sid(27)}])
        _, uyari = M.senaryo_denetimi(self.s, self.ogeler, self.toplam, "tr")
        self.assertTrue(any("Doruk" in u for u in uyari))
        self.assertTrue(any("Tohum" in u for u in uyari))

    def test_yakin_tez_ve_uzun_bolum(self):
        self.s["vurus"] = self._vurus(tez=[sid(1), sid(1), sid(14), sid(27)], bolumler=[{"bas": sid(2), "bitis": "ucurum"},
                                                                                         {"bas": sid(10), "bitis": "soru"}])
        _, uyari = M.senaryo_denetimi(self.s, self.ogeler, self.toplam, "tr")
        self.assertTrue(any("çok yakın" in u for u in uyari))
        self.assertTrue(any("Bölüm" in u for u in uyari))

    def test_plan_yoksa(self):
        satir, _ = M.senaryo_denetimi(self.s, self.ogeler, self.toplam, "tr")
        self.assertTrue(satir[0].startswith("⛔"))

    def test_dil_olculeri(self):
        self.s["vurus"] = self._vurus()
        satir, _ = M.senaryo_denetimi(self.s, self.ogeler, self.toplam, "en")
        self.assertTrue(any("yeni özel ad" in x for x in satir))
        self.assertTrue(any("Rakam" in x for x in satir))


class Olcum(unittest.TestCase):
    def test_kelimeler_ve_yeni_ad(self):
        _, ogeler, toplam = kurgu(n=2, sahne_sn=30)
        kel = M.ogelerden_kelimeler(ogeler)
        self.assertEqual(kel[0][1], 0)
        o = M.video_olc(kel, toplam)
        # cümle başı olmayan büyük harfli kelimeler: Churchill, Roosevelt, Placentia, Bay, Atlantic, Charter → 6 yeni ad
        self.assertAlmostEqual(o["genel"]["yeni_ad_dk"], 6.0, places=1)
        self.assertEqual(o["genel"]["cumle"], 10)


if __name__ == "__main__":
    unittest.main()
