import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import cv2
import numpy as np

from hareket_analizi.video_girdi import zaman_dogrula, donustur
from hareket_analizi.yeni_spider import sabit_adaylar


class VideoGirdiTesti(unittest.TestCase):
    def test_baska_video_zamanlari(self):
        farkli = [i/15 for i in range(160)]
        with self.assertRaisesRegex(ValueError, "Zaman dosyası"):
            zaman_dogrula(farkli, 160, 30)
        zaman_dogrula(farkli, 160, 30, onay=True)
        zaman_dogrula([i/30 for i in range(160)], 160, 30)

    def test_onay_hatalari_atlamaz(self):
        for zaman in [[0,0], [0], [0,float("nan")], [0,"1"], [0,True], [-1,1]]:
            with self.assertRaises(ValueError):
                zaman_dogrula(zaman, 2, 30, onay=True)

    def test_sirali_kayittan_kareye_atlama(self):
        cap = Mock()
        cap.read.side_effect = [(True,np.full((64,96,3),i*30,np.uint8)) for i in range(4)] + [(False,None)]
        cap.get.side_effect = [0, 40, 93, 130]
        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp)/"kayit.avi"
            self.assertEqual(donustur(cap,yol,25), [0,.04,.093,.13])
            okuma = cv2.VideoCapture(str(yol))
            try:
                for i in (3,1,0):
                    okuma.set(cv2.CAP_PROP_POS_FRAMES,i)
                    ok,f = okuma.read()
                    self.assertTrue(ok)
                    self.assertTrue((f==i*30).all())
            finally:
                okuma.release()

    def test_gecici_renk_lekesi(self):
        sabit = [(1,100,200,20)]
        iz = [sabit+[(0,110,80,12)]]*2 + [sabit]*3
        self.assertEqual(sabit_adaylar(iz,30),sabit)
