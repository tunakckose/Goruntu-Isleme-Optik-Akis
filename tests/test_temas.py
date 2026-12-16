import unittest

import numpy as np

from hareket_analizi.temas import adaylar, duraklar


class TemasTesti(unittest.TestCase):
    def test_alt_bolgede_ayakkabi(self):
        kare = np.full((140, 90, 3), 220, np.uint8)
        kare[40:47, 30:45] = 0
        kare[108:115, 35:49] = 30
        self.assertEqual(adaylar(kare, (20, 15, 50, 100)), [(42, 114, 14)])

    def test_durak_ortasi_ve_eksik_kare(self):
        p = (20, 30, 12)
        q = (50, 55, 14)
        self.assertEqual(duraklar([p]*5+[None]+[q]*3, 30),
                         [(2, 20, 30), (7, 50, 55)])
        self.assertEqual(duraklar([p, p, None, p, p], 30), [])

    def test_sabit_nesne_ve_hareketli_ayak_elenir(self):
        self.assertEqual(duraklar([(10, 20, 10)]*30, 30), [])
        self.assertEqual(duraklar([(5*i, 20, 10) for i in range(20)], 30), [])
