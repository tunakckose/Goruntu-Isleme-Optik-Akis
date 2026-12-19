import unittest
from unittest.mock import Mock

import cv2
import numpy as np

from hareket_analizi.pist import gecisler, kamera_kontrol, hat_noktalari
from hareket_analizi.dubalar import ciftler, yon_sec


class PistTesti(unittest.TestCase):
    def test_iki_cift_orta_koni_ve_yon(self):
        f = np.zeros((540,960,3),np.uint8)
        for x,y in [(190,360),(480,360),(770,360)]:
            cv2.fillConvexPoly(f,np.int32([[x,340],[x-7,y],[x+7,y]]),(0,220,240))
        self.assertEqual(ciftler(f),[])
        for x in (150,810):
            cv2.fillConvexPoly(f,np.int32([[x,357],[x-8,380],[x+8,380]]),(0,220,240))
        p = ciftler(f)
        self.assertEqual([x for x,y in p],[190,150,770,810])
        ilk = f.copy()
        ilk[240:370,830:890]=210
        self.assertEqual(yon_sec(p,ilk,f),p[2:]+p[:2])
        cv2.fillConvexPoly(f,np.int32([[120,357],[112,380],[128,380]]),(0,220,240))
        self.assertEqual(ciftler(f),[])

    def test_kosu_hatti_ve_suruklenen_uc(self):
        p = [190,360,150,380,770,360,810,380]
        iz = [(x-5,230,10,80) for x in range(100,860,2)]
        hat = hat_noktalari(p,.5)
        ilk = gecisler(iz,p,hat)[0]
        self.assertEqual(ilk[1],190)
        self.assertLess(ilk[0],gecisler(iz,p,hat_noktalari(p,0))[0][0])
        p[2] -= 30
        yeni = gecisler(iz,p,hat_noktalari(p,.5))[0]
        self.assertLess(yeni[0],ilk[0])
        ters = p[4:]+p[:4]
        with self.assertRaises(ValueError):
            gecisler(iz,ters,hat_noktalari(ters,.5))
        iz[ilk[1]] = None
        with self.assertRaises(ValueError):
            gecisler(iz,[190,360,150,380,770,360,810,380],hat,10)

    def test_perspektif_iki_yon(self):
        yakin = [40, 200, 280, 200]
        uzak = [100, 50, 220, 50]
        iz = [(150, y-20, 20, 20) for y in range(220, 34, -2)]
        self.assertEqual(gecisler(iz, yakin+uzak)[0], [10,60,85])
        self.assertEqual(gecisler(iz[::-1], uzak+yakin)[0], [7,32,82])

    def test_belirsiz_gecis(self):
        pist = [40, 200, 280, 200, 100, 50, 220, 50]
        iz = [(150, y-20, 20, 20) for y in range(220, 34, -2)]
        for parca in (iz[:86], iz+[ *iz[::-1], *iz ], iz[:34]+[None]+iz[35:], iz[::-1]):
            with self.assertRaises(ValueError):
                gecisler(parca, pist)

    def test_kamera_kaymasi(self):
        f = np.random.default_rng(10).integers(0,256,(240,320,3),dtype=np.uint8)
        cap = Mock()
        pist = [40, 200, 280, 200, 100, 50, 220, 50]
        cap.read.return_value = True, f
        self.assertTrue(kamera_kontrol(cap,f,100,pist))
        cap.read.return_value = True, cv2.warpAffine(f,np.float32([[1,0,6],[0,1,3]]),(320,240))
        with self.assertRaisesRegex(ValueError, "Kamera hareketi"):
            kamera_kontrol(cap,f,100,pist)
