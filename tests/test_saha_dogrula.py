import unittest

from saha_dogrula import karsilastir


class SahaDogrulama(unittest.TestCase):
    def test_sprint_ve_toplam_sure(self):
        for alan, sure in (("sure_s", 2.1), ("toplam_s", 1.9)):
            sonuc = karsilastir({alan: sure}, 2)
            self.assertAlmostEqual(sonuc["fark_s"], sure-2)
            self.assertAlmostEqual(sonuc["mutlak_fark_s"], .1)
            self.assertAlmostEqual(sonuc["mutlak_fark_yuzde"], 5)

    def test_gecersiz_sureler(self):
        for deger in (0, -1, None, True, "2", float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                karsilastir({"sure_s": deger}, 2)
            with self.assertRaises(ValueError):
                karsilastir({"toplam_s": 2}, deger)
