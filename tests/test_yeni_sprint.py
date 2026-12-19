import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

from hareket_analizi.kayit import kaydet
from hareket_analizi.yeni_sprint import (aci_sec, analiz, gecisler, koniler,
                                        sureler, yaklasan_gecisler)


class YeniSprint(unittest.TestCase):
    def test_yuksek_cozunurluk_yan(self):
        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp)/"yan.avi"
            writer = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"MJPG"), 120, (2048,1152))
            for i in range(32):
                f = np.full((1152,2048,3), 185, np.uint8)
                for x in (320,1024,1728):
                    cv2.fillConvexPoly(f,np.int32([[x,890],[x-24,960],[x+24,960]]),(0,0,255))
                x = 1856-64*i
                cv2.rectangle(f,(x-50,480),(x+50,860),(150,20,20),-1)
                writer.write(f)
            writer.release()
            args = SimpleNamespace(koniler=None, elle=False, kutu=None, kareler=None, mesafe=10, aci="otomatik")
            r = analiz(yol,Path(tmp),args,[i/120 for i in range(32)])
            self.assertEqual(r["aci"],"yan")
            self.assertEqual(len(args.iz),32)
            self.assertAlmostEqual(r["sure_s"],22/120,delta=1/120)
            self.assertAlmostEqual(r["koniler"][0][0]/r["koordinat_olcegi"],1728,delta=3)

    def test_yaklasan_kosu_ve_kayip_bitis(self):
        koni = [(40, 300), (115, 165), (150, 100)]
        self.assertEqual(aci_sec(koni, "otomatik"), "yaklasan")
        iz = [(150, 0, 45, 100)]*14
        ayak = [[(160, 102, 10), (185, 98, 10)]]*5
        ayak += [[(160, 102, 10), (182, 95, 10)]]*2
        ayak += [[(130, y, 20)] for y in (150, 165, 170, 215, 275, 297, 300)]
        kareler, _ = yaklasan_gecisler(iz, ayak, koni, True)
        self.assertEqual(kareler, [5, 8, 12])
        with self.assertRaises(ValueError):
            yaklasan_gecisler(iz, ayak[:-1]+[[]], koni, True)
        with self.assertRaises(ValueError):
            yaklasan_gecisler(iz, [[]]*5+ayak[5:], koni, True)

    def test_dikey_koniler(self):
        f = np.zeros((480, 640, 3), np.uint8)
        for y in (115, 215, 360):
            cv2.fillConvexPoly(f, np.array([[220, y-35], [210, y], [230, y]]), (0, 190, 255))
        self.assertEqual(aci_sec(koniler(f), "otomatik"), "yaklasan")
        with self.assertRaises(ValueError):
            aci_sec(koniler(f), "yan")

    def test_kamera_dosyasi_ve_analiz(self):
        def kare(i):
            f = np.full((360, 640, 3), 190, np.uint8)
            for x in (100, 320, 540):
                cv2.fillConvexPoly(f, np.array([[x, 270], [x-12, 310], [x+12, 310]]), (0, 190, 255))
            x = 70+max(0, i-5)*10
            cv2.rectangle(f, (x-15, 110), (x+15, 250), (160, 30, 20), -1)
            return True, f

        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp)/"kayit.mp4"
            with (patch("hareket_analizi.kayit.cv2.VideoCapture") as kamera,
                  patch("hareket_analizi.kayit.time.monotonic", side_effect=[i/30 for i in range(61)])):
                cap = kamera.return_value
                cap.read.side_effect = (kare(i) for i in range(61))
                cap.get.return_value = 30
                zaman = kaydet(video, 0, 2)
                cap.release.assert_called_once()
            self.assertEqual(len(zaman), 61)
            args = SimpleNamespace(koniler=None, elle=False, kutu=None, kareler=None, mesafe=10)
            r = analiz(video, Path(tmp), args, zaman)
            self.assertAlmostEqual(r["sure_s"], 44/30, delta=1/30)
            self.assertTrue((Path(tmp)/"gecisler.jpg").exists())

    def test_ters_yon(self):
        iz = [(x-5, 0, 10, 30) for x in range(110, -10, -1)]
        self.assertEqual(gecisler(iz, [(10, 20), (55, 20), (100, 20)], True), [10, 55, 100])

    def test_eksik_bitis_ve_belirsiz_koni(self):
        with self.assertRaises(ValueError):
            gecisler([(0, 0, 10, 30)]*30, [(5, 0), (50, 0), (95, 0)], True)
        with self.assertRaises(ValueError):
            koniler(np.zeros((320, 480, 3), np.uint8))

    def test_degisken_kare_sureleri(self):
        r = sureler([0, 2, 3], [0, .1, .3, .5], 10)
        self.assertEqual(r["ortalama_m_s"], 20)
        self.assertAlmostEqual(r["ilk_yari_s"], .3)
        with self.assertRaises(ValueError):
            sureler([0, 2, 3], [0, .1, .1, .5], 10)
