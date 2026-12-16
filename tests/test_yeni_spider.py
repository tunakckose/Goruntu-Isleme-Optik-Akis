import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

from hareket_analizi.kayit import kaydet
from hareket_analizi.yeni_spider import analiz, hesapla, tasimalar


class YeniSpider(unittest.TestCase):
    def setUp(self):
        self.iz = []
        for i in range(130):
            kare = []
            for j, x in enumerate([580, 60, 460, 170, 330]):
                if i < 20+j*22:
                    kare.append((j%2, x, 270, 44))
                elif i >= 30+j*22:
                    kare.append((j%2, 240+32*j, 190, 44))
            self.iz.append(kare)

    def test_kisa_ortulme_ve_renk(self):
        for kare in self.iz[7:16]:
            kare.pop()
        olaylar = tasimalar(self.iz,30)
        self.assertEqual([a for a,*_ in olaylar], [20,42,64,86,108])
        t = [i/30 for i in range(130)]
        r = hesapla(5,olaylar,t,40)
        self.assertAlmostEqual(r["ortalama_m_s"],40/(t[118]-t[5]))
        with self.assertRaises(ValueError):
            hesapla(25,olaylar,t)

    def test_eksik_koni_ve_yanlis_renk(self):
        with self.assertRaises(ValueError):
            tasimalar(self.iz[:115],30)
        for kare in self.iz[118:]:
            kare[-1] = (1,368,190,44)
        with self.assertRaises(ValueError):
            tasimalar(self.iz,30)

    def test_sanal_kamera(self):
        def resim(kare):
            f = np.full((360,640,3), 180, np.uint8)
            for r,x,y,h in kare:
                renk = (0,0,255) if r else (0,255,210)
                cv2.fillConvexPoly(f,np.array([[x,y-h],[x-10,y],[x+10,y]]),renk)
            return True,f

        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp)/"kayit.mp4"
            t = [i/30 + (.12 if i>=60 else 0) for i in range(130)]
            with (patch("hareket_analizi.kayit.cv2.VideoCapture") as kamera,
                  patch("hareket_analizi.kayit.time.monotonic", side_effect=t)):
                kamera.return_value.read.side_effect = map(resim,self.iz)
                kamera.return_value.get.return_value = 30
                zaman = kaydet(video,0,t[-1])
            args = SimpleNamespace(kareler=None, bas_kare=5, mesafe=None)
            r = analiz(video,Path(tmp),args,zaman)
            self.assertEqual(len(r["turlar"]),5)
            self.assertAlmostEqual(r["toplam_s"],t[118]-t[5])
            self.assertNotIn("ortalama_m_s",r)
            self.assertTrue((Path(tmp)/"gecisler.jpg").exists())
            with self.assertRaises(ValueError):
                analiz(video,Path(tmp),args,zaman[:-1])
