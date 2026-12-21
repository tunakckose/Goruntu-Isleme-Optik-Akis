import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import av
import cv2
import numpy as np

from hareket_analizi.destek import taraf
from hareket_analizi.inceleme import damgalar, degisken
from hareket_analizi.video_girdi import calistir
from hareket_analizi.yeni_sprint import koniler, analiz


class IncelemeTesti(unittest.TestCase):
    def test_destek(self):
        iz = [[(.1,.9),(.3+i*.03,.9)] for i in range(9)]
        self.assertEqual(taraf(iz),"sol")
        self.assertEqual(taraf([k[::-1] for k in iz]),"sag")
        self.assertIsNone(taraf(iz[:3]))
        self.assertIsNone(taraf([iz[0]]*9))

    def test_golge(self):
        f = np.zeros((240,400,3),np.uint8)
        for x in [40,200,360]:
            cv2.fillConvexPoly(f,np.int32([[x,100],[x-10,130],[x+10,130]]),(0,0,105))
        self.assertEqual(len(koniler(f)),3)
        cv2.fillConvexPoly(f,np.int32([[120,100],[110,130],[130,130]]),(0,0,105))
        with self.assertRaises(ValueError):
            koniler(f)

    def test_zaman(self):
        self.assertFalse(degisken([0,.033,.067,.1]))
        with tempfile.TemporaryDirectory() as d:
            video = Path(d)/"test.mp4"
            with av.open(str(video),"w") as out:
                stream = out.add_stream("mpeg4",rate=25)
                stream.cctx.width,stream.cctx.height=320,180
                for i in range(16):
                    f = av.VideoFrame.from_ndarray(np.zeros((180,320,3),np.uint8),format="bgr24")
                    f.pts = i if i<8 else i+3
                    f.time_base = Fraction(1,25)
                    out.mux(stream.encode(f))
                out.mux(stream.encode())
            self.assertTrue(degisken(damgalar(video,16)))
            args = SimpleNamespace(koniler=[30,130,155,130,280,130], elle=False, kutu=None,
                                   kareler=[1,5,13],mesafe=10,aci="yan")
            r = calistir(analiz,video,Path(d)/"rapor",args)
            self.assertAlmostEqual(r["sure_s"],.6)
            self.assertIn("değişken",r["zaman_kaynagi"])
            self.assertTrue(any("uzun" in u for u in r["uyarilar"]))
            args.pist = [1]*8
            with self.assertRaisesRegex(ValueError,"sabit FPS"):
                calistir(analiz,video,Path(d)/"pist",args)
