import unittest

import numpy as np

from hareket_analizi.spider_yon import hesapla, olay_bul


class SpiderYonTest(unittest.TestCase):
    def setUp(self):
        self.zaman = [i / 10 for i in range(111)]

    def test_eksik_ilk_tur(self):
        r = hesapla(list(range(0, 81, 10)), self.zaman, mesafeler=[1, 2, 3, 4, 5])
        self.assertTrue(r["eksik_ilk_tur"])
        self.assertEqual(len(r["turlar"]), 4)
        self.assertEqual(r["turlar"][0]["yon"], "Yakın çapraz")
        self.assertEqual(r["turlar"][0]["gidis_m_s"], 2)
        self.assertEqual(r["nominal_mesafe_m"], 28)
        self.assertEqual(r["ortalama_m_s"], 3.5)

    def test_ters_tam_kayit(self):
        r = hesapla([0, 5, 20, 30, 40, 50, 60, 70, 80, 90, 100], self.zaman, ters=True)
        self.assertFalse(r["eksik_ilk_tur"])
        self.assertEqual(r["turlar"][0]["yon"], "Uzak yan")
        self.assertEqual(r["turlar"][0]["gidis_s"], .5)
        self.assertEqual(r["turlar"][0]["donus_s"], 1.5)
        self.assertEqual(r["toplam_s"], 10)
        self.assertNotIn("ortalama_m_s", r)

    def test_gecersiz_kareler(self):
        for kareler in ([0, 5, 5, 6, 7, 8, 9, 10, 11], list(range(10)), list(range(104, 113))):
            with self.assertRaises(ValueError):
                hesapla(kareler, self.zaman)

    def test_sabit_konum(self):
        with self.assertRaises(ValueError):
            olay_bul(np.zeros((450, 2)), np.zeros((450, 2)), 480, 30)
