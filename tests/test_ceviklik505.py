import unittest

from hareket_analizi.ceviklik505 import sureler, temaslar


class CeviklikTesti(unittest.TestCase):
    def setUp(self):
        noktalar = [None]*51
        for i, y, adet in [(0, 708, 3), (10, 728, 3), (20, 975, 9),
                           (35, 738, 3), (45, 698, 3)]:
            noktalar[i:i+adet] = [(200, y)]*adet
        self.dizi = temaslar(noktalar)

    def test_gecis_ve_bolumler(self):
        r = sureler(self.dizi, 30)
        self.assertEqual(r["giris_kare"], 6)
        self.assertEqual(r["cikis_kare"], 41)
        self.assertEqual(r["donus_orta_kare"], 24)
        self.assertAlmostEqual(r["sabit_taban_s"], .3)
        self.assertAlmostEqual(r["gidis_s"]+r["donus_s"], 35/30)
        self.assertAlmostEqual(r["ortalama_m_s"], 300/35)

    def test_eksik_ve_coklu_donus(self):
        for dizi in [self.dizi[:-1], self.dizi[1:], self.dizi*2, self.dizi[:2]+self.dizi[3:]]:
            with self.assertRaises(ValueError):
                sureler(dizi, 30)

    def test_kesinti_ve_zaman(self):
        self.assertFalse(temaslar([(1, 2), None, (1, 2), (1, 2)]))
        for fps in [0, float("nan"), 10]:
            with self.assertRaises(ValueError):
                sureler(self.dizi, fps)
