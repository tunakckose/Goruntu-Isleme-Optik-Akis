"""Bağımsız kamera/nesne hareketi ve kayıp takibin ölçümden ayrılması."""
import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from hareket_analizi.sporcu import (
    SporcuTakibi, arkaplan_maskesi, kamera_donusumu, sporcu_vektorleri,
    govde_tonu, govde_kutusu, renk_maskesi)
from hareket_analizi.spor import analiz


class GovdeTesti(unittest.TestCase):
    def test_govde_secimi_ve_kayip(self):
        kare = np.full((160, 200, 3), 200, np.uint8)
        kare[40:110, 60:130] = np.random.default_rng(42).integers(
            0, 140, (70, 70, 3), dtype=np.uint8)
        takip = SporcuTakibi(kare, (60, 40, 70, 70), govde=True)
        self.assertTrue(takip.adim(kare))
        self.assertAlmostEqual(takip.kutu[0], 60, delta=5)
        self.assertFalse(takip.govde_adimi(kare, True, (-1, 40, 70, 70)))
        self.assertFalse(takip.adim(kare))

    def test_soluk_ve_karisik_renkte_destek_yok(self):
        kare = np.full((100, 80, 3), 160, np.uint8)
        self.assertIsNone(govde_tonu(kare, (0, 0, 80, 100)))
        kare[:, 25:35] = (255, 0, 0)
        self.assertIsNone(govde_tonu(kare, (0, 0, 80, 100)))

    def test_kirmizi_ton_cemberi(self):
        hsv = np.array([[[179, 200, 200], [1, 220, 200], [90, 230, 200]]], np.uint8)
        kare = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        np.testing.assert_array_equal(renk_maskesi(kare, 0), [[1, 1, 0]])

    def test_kenar_ve_uzak_renk(self):
        kare = np.zeros((160, 180, 3), np.uint8)
        kutu = (0, 20, 50, 100)
        kare[40:72, 2:30] = (0, 255, 255)
        ton = govde_tonu(kare, kutu)
        self.assertIsNotNone(ton)
        x, y, w, h = govde_kutusu(kare, kutu, ton)
        self.assertEqual(x, 0)
        self.assertTrue(30 <= w <= 50 and 0 <= y < y+h <= 160)
        self.assertIsNone(govde_kutusu(kare, (110, 20, 50, 100), ton))


class SporcuTesti(unittest.TestCase):
    def setUp(self):
        cv2.setNumThreads(2)
        cv2.setRNGSeed(4)

    def test_kamera_otelemesi_ve_bagimsiz_sporcu_hareketi(self):
        rng = np.random.default_rng(3)
        a = rng.integers(0, 256, (240, 320), dtype=np.uint8)
        a = cv2.GaussianBlur(a, (5, 5), 0)
        b = cv2.warpAffine(a, np.float32([[1, 0, 3], [0, 1, -2]]), (320, 240))
        M, destek = kamera_donusumu(a, b, arkaplan_maskesi(a.shape, (130, 90, 40, 70)))
        self.assertIsNotNone(M)
        self.assertGreater(destek, 15)
        np.testing.assert_allclose(M[:, 2], [3, -2], atol=.15)
        p = np.float32([[150, 110], [151, 111], [152, 112], [153, 113], [154, 114]])
        maske = np.full(a.shape, 255, np.uint8)
        # Kamera 3,-2; sporcu bağımsız olarak 2,1 hareket ediyor.
        _, v = sporcu_vektorleri(p, np.tile([5., -1.], (5, 1)), maske, maske, M)
        np.testing.assert_allclose(v, np.tile([2., 1.], (5, 1)), atol=.15)
        _, sabit = sporcu_vektorleri(p, np.tile([3., -2.], (5, 1)), maske, maske, M)
        np.testing.assert_allclose(sabit, 0, atol=.15)

    def test_dokusuz_kamerada_olcum_yok(self):
        a = np.zeros((240, 320), np.uint8)
        M, n = kamera_donusumu(a, a, np.full(a.shape, 255, np.uint8))
        self.assertIsNone(M)
        self.assertEqual(n, 0)

    def test_maskeler_arka_plani_ve_kadraj_disi_noktayi_eler(self):
        maske = np.zeros((100, 100), np.uint8)
        maske[30:60, 30:60] = 255
        p = np.float32([[40, 40], [10, 10], [99, 99]])
        v = np.float32([[2, 1], [2, 1], [5, 5]])
        secili, _ = sporcu_vektorleri(p, v, maske, maske, None)
        np.testing.assert_array_equal(secili, [[40, 40]])

    def test_yerel_akis_global_koordinat_ve_birimi_korur(self):
        from hareket_analizi.cekirdek import farneback, lucas_kanade
        from hareket_analizi.sporcu import yerel_akis
        rng = np.random.default_rng(32)
        a = rng.integers(0, 256, (360, 480), dtype=np.uint8)
        a = cv2.GaussianBlur(a, (5, 5), 0)
        b = cv2.warpAffine(a, np.float32([[1, 0, 2], [0, 1, -1]]), (480, 360))
        roi = (180, 140, 80, 100)
        maske = np.full(a.shape, 255, np.uint8)
        for f in (lucas_kanade, farneback):
            p, v = yerel_akis(f, a, b, roi, (182, 139, 80, 100),
                              maske if f is lucas_kanade else None)
            self.assertGreater(len(p), 5)
            self.assertTrue(np.all(p[:, 0] >= roi[0]))
            self.assertTrue(np.all(p[:, 1] >= roi[1]))
            np.testing.assert_allclose(np.median(v, axis=0), [2, -1], atol=.1)

    def test_kamera_kucultme_donusumu_orijinal_piksel_birimindedir(self):
        rng = np.random.default_rng(9)
        a = rng.integers(0, 256, (900, 680), dtype=np.uint8)
        a = cv2.GaussianBlur(a, (5, 5), 0)
        b = cv2.warpAffine(a, np.float32([[1, 0, 4], [0, 1, -3]]), (680, 900))
        M, _ = kamera_donusumu(a, b, np.full(a.shape, 255, np.uint8))
        self.assertIsNotNone(M)
        np.testing.assert_allclose(M[:, 2], [4, -3], atol=.2)

    def test_geometrik_kutu_yaklasan_nesneyle_buyur(self):
        from hareket_analizi.sporcu import olcekli_kutu
        rng = np.random.default_rng(19)
        a = rng.integers(0, 256, (300, 300), dtype=np.uint8)
        a = cv2.GaussianBlur(a, (5, 5), 0)
        roi = (100, 70, 80, 150)
        maske = np.zeros(a.shape, np.uint8)
        maske[70:220, 100:180] = 255
        M = cv2.getRotationMatrix2D((140, 145), 0, 1.04)
        M[:, 2] += [2, 1]
        b = cv2.warpAffine(a, M, (300, 300))
        kutu = olcekli_kutu(a, b, maske, roi)
        self.assertIsNotNone(kutu)
        np.testing.assert_allclose(kutu[2:], [83.2, 156], atol=.5)
        np.testing.assert_allclose(np.array(kutu[:2])+np.array(kutu[2:])/2,
                                   [142, 146], atol=.5)

    def test_hareket_siniri_kutunun_disindaki_bolumu_bulur(self):
        from hareket_analizi.sporcu import hareket_kutusu
        rng = np.random.default_rng(13)
        bg = rng.integers(70, 90, (260, 360), dtype=np.uint8)
        parca = rng.integers(140, 240, (130, 80), dtype=np.uint8)
        a, b = bg.copy(), bg.copy()
        a[60:190, 130:210] = parca
        b[61:191, 127:207] = parca
        kutu = hareket_kutusu(a, b, (125, 70, 90, 110))
        self.assertIsNotNone(kutu)
        self.assertLess(kutu[1], 70)
        self.assertGreater(kutu[1]+kutu[3], 180)
        self.assertIsNone(hareket_kutusu(bg, bg, (125, 70, 90, 110)))

    @staticmethod
    def sahne(bg, x=None):
        f = bg.copy()
        if x is not None:
            cv2.rectangle(f, (x, 65), (x+26, 122), (220, 60, 10), -1)
            for y in range(70, 120, 8):
                cv2.line(f, (x+3, y), (x+22, y), (180, 90, 30), 2)
        return f

    def test_takip_kaybinda_hiz_sifir_olarak_yazilmaz(self):
        if not hasattr(cv2, 'TrackerCSRT_create'):
            self.skipTest('opencv-contrib gerekli')
        rng = np.random.default_rng(8)
        bg = rng.integers(60, 100, (200, 240, 3), dtype=np.uint8)
        ilk = self.sahne(bg, 60)
        takip = SporcuTakibi(ilk, (58, 63, 31, 62))
        for x in (62, 64, 66, 68):
            self.assertTrue(takip.adim(self.sahne(bg, x)))
        self.assertFalse(takip.adim(bg))
        self.assertFalse(takip.adim(ilk), 'Kaybolunca sessizce yeniden yakalamamalı')
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video = root/'sentetik.avi'
            writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*'MJPG'), 30, (240, 200))
            self.assertTrue(writer.isOpened())
            for x in [60, 62, 64, 66, 68, None, None, None]:
                writer.write(self.sahne(bg, x))
            writer.release()
            sonuc = analiz(video, root, roi=(58, 63, 31, 62),
                           penceresiz=True, sporcu_takip=True, telafi=False)
            self.assertEqual(sonuc['kare_cifti'], 7)
            self.assertGreaterEqual(sonuc['takip']['kayip_kare'], 1)
            import csv
            with (root/'sentetik_sporcu_akis.csv').open(encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f))
            for row in rows:
                if row['takip_durumu'] == 'TAKIP KAYIP':
                    self.assertEqual(row['lk_medyan_hiz_px_s'], '')
                    self.assertEqual(row['farneback_medyan_hiz_px_s'], '')
                    self.assertEqual(row['sporcu_x'], '')
            json.loads((root/'sentetik_sporcu_akis_ozet.json').read_text())


if __name__ == '__main__':
    unittest.main()
