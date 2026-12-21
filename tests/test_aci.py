import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

from hareket_analizi import yeni_505, yeni_mekik, yeni_sprint
from hareket_analizi.aci import parkur_acisi, parkur_konumu


class KameraAcisi(unittest.TestCase):
    def gecisleri_dogrula(self, sonuc, beklenen):
        if "giris_kare" in sonuc:
            kareler = [sonuc[k] for k in ("giris_kare", "donus_orta_kare", "cikis_kare")]
        elif "olay_kareleri" in sonuc:
            kareler = sonuc["olay_kareleri"]
        else:
            kareler = sonuc["kareler"]
        self.assertEqual(len(kareler), len(beklenen))
        for kare, hedef in zip(kareler, beklenen):
            self.assertAlmostEqual(kare, hedef, delta=1)
        sure = (beklenen[-1] - beklenen[0])/30
        self.assertAlmostEqual(sonuc.get("sure_s", sonuc.get("toplam_s")), sure, delta=1/30 + 1e-9)

    def test_geometri(self):
        for secim in ("otomatik", "capraz"):
            self.assertEqual(parkur_acisi([(621,633),(471,699),(43,872)], secim), "capraz")
        with self.assertRaisesRegex(ValueError,"Otomatik algıla"):
            parkur_acisi([(621,633),(43,872)], "yan")
        with self.assertRaisesRegex(ValueError,"Yandan"):
            parkur_acisi([(45,100),(300,102)], "yaklasan")

    def test_perspektif(self):
        # Yansıtılmış konum x = 100 + 300s/(1+s), s = 0, 1, 2.
        for s in (0, .25, 1, 1.5, 2):
            x = 100+300*s/(1+s)
            self.assertAlmostEqual(parkur_konumu(x,[100,250,300]),s)
            self.assertAlmostEqual(parkur_konumu(x,[300,250,100]),2-s)

    def test_capraz_uzaklasan_sprint_iki_yonde(self):
        # İlk hareket 9, orta geçiş 28, bitiş 43. karede.
        for ayna in (False, True):
            with self.subTest(ayna=ayna), tempfile.TemporaryDirectory() as tmp:
                video = Path(tmp)/"capraz.avi"
                writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 30, (640, 360))
                try:
                    for i in range(50):
                        f = np.full((360, 640, 3), 200, np.uint8)
                        for y in (310, 230, 170):
                            x = 100 + 2*(310-y)
                            cv2.fillConvexPoly(f, np.array([[x,y-34],[x-10,y],[x+10,y]]), (0,190,255))
                        y = 310 - 4*max(0, i-8)
                        x = 150 + 2*(310-y)
                        cv2.rectangle(f, (x-10,y-70), (x+10,y-1), (180,60,40), -1)
                        writer.write(cv2.flip(f, 1) if ayna else f)
                finally:
                    writer.release()
                args = SimpleNamespace(elle=False, kutu=None, kareler=None, mesafe=10,
                                       koniler=None, aci="otomatik")
                r = yeni_sprint.analiz(video, Path(tmp)/"sonuc", args)
                self.assertEqual((r["aci"], r["yon"]), ("capraz", "uzaklasan"))
                self.gecisleri_dogrula(r, [9, 28, 43])

    def test_uzaklasan_sprint_bitis_dogrulanmali(self):
        koniler = [(280,310), (280,230), (280,170)]
        iz = [(310,y-70,20,70) for y in [310]*8 + list(range(310,169,-4))]
        for son in (None, (310,105,20,70)):
            with self.subTest(son=son), self.assertRaisesRegex(ValueError, "geçiş izlenemedi"):
                yeni_sprint.uzaklasan_gecisler(iz+[son], koniler, False)

    def test_uzaklasan_video(self):
        for modul, koniler, iz in [
            (yeni_sprint,[310,230,170],[310]*8+list(range(310,145,-4))),
            (yeni_505,[280,170],list(range(320,170,-5))+list(range(170,325,5))),
            (yeni_mekik,[170,230,310],[230]*8+list(range(230,170,-4))+
             list(range(170,310,4))+list(range(310,210,-4)))
        ]:
            with self.subTest(test=modul.__name__), tempfile.TemporaryDirectory() as tmp:
                video = Path(tmp)/"test.avi"
                writer = cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*"MJPG"),30,(640,360))
                for y in iz:
                    f = np.full((360,640,3),200,np.uint8)
                    for j,v in enumerate(koniler):
                        cv2.fillConvexPoly(f,np.array([[280,v-34],[270,v],[290,v]]),(0,220 if j else 0,255))
                    cv2.rectangle(f,(310,y-70),(330,y-1),(180,60,40),-1)
                    writer.write(f)
                writer.release()
                for secim in ("uzaklasan","otomatik"):
                    args = SimpleNamespace(elle=False,kutu=None,kareler=None,mesafe=10,
                                           koniler=None if secim=="otomatik" else [v for y in koniler for v in (280,y)],
                                           aci=secim,rota="otomatik")
                    r = modul.analiz(video,Path(tmp)/secim,args)
                    self.assertEqual(r["aci"],"uzaklasan")
                    self.assertEqual(r["yon"],"uzaklasan")
                    self.assertEqual(r["aci_secimi"],secim)
                    self.assertEqual(r["yontem"],"kutu alt kenarı")
                    self.gecisleri_dogrula(r, {
                        yeni_sprint: [9, 28, 43],
                        yeni_505: [8, 30, 52],
                        yeni_mekik: [9, 23, 58, 78],
                    }[modul])
