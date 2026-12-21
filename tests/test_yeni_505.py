import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

from hareket_analizi.kayit import kaydet
from hareket_analizi.yeni_505 import analiz, koniler_505, yan_kareler


class Yeni505(unittest.TestCase):
    def test_kamera_yan_ve_zamanlar(self):
        def kare(i):
            f = np.full((360, 640, 3), 190, np.uint8)
            for x, renk in [(200, (0, 0, 255)), (500, (0, 240, 255))]:
                cv2.fillConvexPoly(f, np.array([[x, 260], [x-12, 310], [x+12, 310]]), renk)
            x = 500-abs(i-45)*10
            cv2.rectangle(f, (x-15, 110), (x+15, 245), (160, 30, 20), -1)
            return True, f

        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp)/"kayit.mp4"
            zaman = [i/30 + (.08 if i >= 40 else 0) for i in range(91)]
            with (patch("hareket_analizi.kayit.cv2.VideoCapture") as kamera,
                  patch("hareket_analizi.kayit.time.monotonic", side_effect=zaman)):
                kamera.return_value.read.side_effect = (kare(i) for i in range(91))
                kamera.return_value.get.return_value = 30
                damgalar = kaydet(yol, 0, zaman[-1])
            args = SimpleNamespace(elle=False, koniler=None, mesafe=10, aci="otomatik",
                                   kareler=None, kutu=None)
            r = analiz(yol, Path(tmp), args, damgalar)
            self.assertEqual(r["aci"], "yan")
            self.assertAlmostEqual(r["toplam_s"], 2.08, delta=.035)
            self.assertIsNone(r["destek_ayagi"])
            with self.assertRaises(ValueError):
                analiz(yol, Path(tmp), args, damgalar[:-1])

    def test_ters_yon_ve_eksik_donus(self):
        iz = [(abs(i-20)*5, 0, 10, 30) for i in range(41)]
        iz[19:22] = [(0, 0, 10, 30)]*3
        self.assertEqual(yan_kareler(iz, (65, 50), (5, 50)), (8, 20, 32))
        for eksik in (iz[:22], iz*2, iz[:20]+[None]+iz[21:]):
            with self.assertRaises(ValueError):
                yan_kareler(eksik, (65, 50), (5, 50))

    def test_koni_yok(self):
        with self.assertRaises(ValueError):
            koniler_505(np.zeros((300, 400, 3), np.uint8))
