import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

from hareket_analizi.kayit import kaydet
from hareket_analizi.yeni_mekik import hesapla, olaylar, analiz


class YeniMekik(unittest.TestCase):
    def setUp(self):
        self.hizalar = [100, 320, 540]
        self.iz = ([320]*8 + list(range(330, 541, 10)) + [540]*3
                   + list(range(530, 99, -10)) + [100]*3
                   + list(range(110, 351, 10)))

    def test_iki_yon(self):
        for iz in [self.iz, [640-x for x in self.iz]]:
            k, rota = olaylar(iz, self.hizalar, 30, "otomatik")
            self.assertEqual(rota[0], 1)
            self.assertEqual(set(rota[1:3]), {0, 2})
            # Uçlarda 29–32 ve 76–79 kareleri boyunca bekliyor.
            self.assertEqual(k, [9, 30.5, 77.5, 101])

    def test_eksik_ve_yanlis_rota(self):
        for iz, rota in [(self.iz[:-20], "otomatik"), (self.iz,"uyarlama"),
                         (self.iz[:40]+[None]*12+self.iz[52:], "5-10-5")]:
            with self.assertRaises(ValueError):
                olaylar(iz, self.hizalar, 30, rota)

    def test_uyarlama(self):
        iz = ([100]*10 + list(range(110,321,10)) + list(range(320,99,-10))
              + list(range(100,541,10)) + list(range(540,99,-10)) + [100]*4)
        k, rota = olaylar(iz, self.hizalar, 30, "otomatik")
        self.assertEqual(rota, [0,1,0,2,0])
        r = hesapla(k, [i/30 for i in range(len(iz))], None)
        self.assertEqual(r["nominal_mesafe_m"], 30)
        self.assertAlmostEqual(r["toplam_s"], sum(b["sure_s"] for b in r["bolumler"]))

    def test_kayittan_analiz(self):
        def kare(x):
            f = np.full((360,640,3), 190, np.uint8)
            for u in self.hizalar:
                cv2.fillConvexPoly(f, np.array([[u,270],[u-12,310],[u+12,310]]), (0,190,255))
            cv2.rectangle(f, (x-15,110), (x+15,250), (160,30,20), -1)
            return True,f

        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp)/"kayit.mp4"
            t = [i/30 + (.1 if i>=50 else 0) for i in range(len(self.iz))]
            with (patch("hareket_analizi.kayit.cv2.VideoCapture") as kamera,
                  patch("hareket_analizi.kayit.time.monotonic", side_effect=t)):
                kamera.return_value.read.side_effect = map(kare,self.iz)
                kamera.return_value.get.return_value = 30
                zaman = kaydet(yol, 0, t[-1])
            args = SimpleNamespace(elle=False, koniler=None, mesafe=None, aci="otomatik",
                                   kareler=None, kutu=None, rota="otomatik")
            r = analiz(yol, Path(tmp), args, zaman)
            self.assertEqual(r["rota"], "5-10-5")
            self.assertEqual([b["mesafe_m"] for b in r["bolumler"]], [5,10,5])
            self.assertAlmostEqual(r["toplam_s"], t[101]-t[9], delta=.04)
            self.assertTrue((Path(tmp)/"gecisler.jpg").exists())
