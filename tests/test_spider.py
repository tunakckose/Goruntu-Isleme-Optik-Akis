import unittest

from hareket_analizi.spider import HEDEFLER, alis, cikis, hesapla


class SpiderTesti(unittest.TestCase):
    def setUp(self):
        self.iz = []
        merkez = []
        for renk, sol, sag, ust, alt, fark in HEDEFLER:
            hedef = (renk, (sol+sag)//2, (ust+alt)//2, 60)
            self.iz.extend([merkez+[hedef]]*10 + [merkez]*8)
            merkez = merkez + [(renk, 200+fark, 745, 65)]
            self.iz.extend([merkez]*6)

    def test_bes_tur(self):
        sonuc = hesapla(self.iz, 0, 30)
        self.assertEqual(sonuc["bitis_kare"], 114)
        self.assertEqual(len(sonuc["turlar"]), 5)
        self.assertAlmostEqual(sum(t["tur_s"] for t in sonuc["turlar"]), 114/30)
        self.assertAlmostEqual(sonuc["toplam_s"], 114/30)

    def test_kisa_kayip_alis_sayilmaz(self):
        iz = self.iz[:9] + [[]]*2 + self.iz
        self.assertEqual(alis(iz, 0, HEDEFLER[0]), 21)

    def test_eksik_merkez_veya_gecersiz_fps(self):
        for iz, fps in [(self.iz[:-1], 30), (self.iz, 0), ([], 30)]:
            with self.assertRaises(ValueError):
                hesapla(iz, 0, fps)

    def test_ayak_hareketi(self):
        self.assertEqual(cikis([230]*10+[200, None, 210, 209, 201]), 12)
        with self.assertRaises(ValueError):
            cikis([230]*15)
