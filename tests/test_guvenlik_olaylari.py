"""Görüntüden kaybolan bir nesnenin olayı sonraki karelerde tekrarlanmamalı."""
import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from hareket_analizi.guvenlik import analiz


class KaybolduTesti(unittest.TestCase):
    def test_her_id_icin_bir_kayboldu_olayi(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            video=root/'hareket.avi'
            w=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'MJPG'),30,(160,120))
            if not w.isOpened():self.skipTest('MJPG kodlayıcı yok')
            try:
                for i in range(75):
                    f=np.zeros((120,160,3),np.uint8)
                    if i<25:
                        x=10+2*i
                        cv2.rectangle(f,(x,35),(x+24,75),(230,230,230),-1)
                    w.write(f)
            finally:w.release()
            analiz(video,root/'cikti',esik=.5,min_alan=25,max_kayip_kare=2,
                   penceresiz=True,telafi=False)
            with (root/'cikti'/'hareket_guvenlik_olaylar.csv').open(encoding='utf-8-sig') as f:
                rows=list(csv.DictReader(f))
            kapanan=Counter(r['id'] for r in rows if r['olay']=='KAYBOLDU')
            self.assertTrue(kapanan,'Nesnenin kaybolması ölçülmeli')
            self.assertTrue(all(n==1 for n in kapanan.values()),kapanan)
            self.assertTrue(all(r['olay'] in {'BELIRDI','KAYBOLDU','ALARM'} for r in rows))


if __name__=='__main__':
    cv2.setNumThreads(2)
    unittest.main()
