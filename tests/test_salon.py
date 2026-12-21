import unittest

import numpy as np

from hareket_analizi.cmj import ucuslar

from hareket_analizi.salon import hesapla, parkur, sicramalar, kosu


class SalonTest(unittest.TestCase):
    def test_ayna_mekik(self):
        from hareket_analizi.salon import yonlu_kosu
        iz = np.interp(np.arange(135), [0,30,55,95,125,134], [500,500,850,150,560,560])
        normal, ters = yonlu_kosu("shuttle", [[x,90] for x in iz],30,1000,[])
        self.assertFalse(ters)
        ayna, ters = yonlu_kosu("shuttle", [[999-x,90] for x in iz],30,1000,[])
        self.assertTrue(ters)
        self.assertEqual(ayna,normal)

    def test_kamera_kaymasi(self):
        from unittest.mock import Mock
        from hareket_analizi.salon import kayma
        cap = Mock()
        resim = np.random.default_rng(5).integers(0,255,(360,480,3),dtype=np.uint8)
        cap.read.side_effect = [(True,np.roll(resim,i,axis=1)) for i in range(7)]
        d = kayma(cap,7,30)
        np.testing.assert_allclose(d[-1],[6,0],atol=.5)

    def test_poz_farkli_olcek_ve_kare_hizlari(self):
        for fps, boy in [(24, 240), (30, 640), (60, 900), (120, 1080)]:
            t = np.arange(2*fps)/fps
            yuk = np.maximum(0, 1-((t-.8)/.24)**2)
            y = (.85-.18*yuk)*boy
            x = np.full(len(t), .5*boy)
            iz = np.column_stack((x,y,y-.32*boy,x,y-.55*boy))
            bas, son = ucuslar(iz, t)
            self.assertAlmostEqual(t[son]-t[bas], .48, delta=.05)
            self.assertIs(type(bas), int)
            self.assertIs(type(son), int)
            # Kalça sabitse yalnızca ayağı kaldırmak sıçrama sayılmamalı.
            iz[:,2] = .5*boy
            with self.assertRaises(ValueError):
                ucuslar(iz, t)

    def test_eksik_poz_ve_hareketsiz_kayit(self):
        t = np.arange(90)/30
        for iz in (np.full((90,5), np.nan), np.tile([60,100,60,55,20],(90,1))):
            with self.assertRaises(ValueError):
                ucuslar(iz,t)

    def test_cmj_ucus_zamanlari(self):
        t = [0, .12, .31, .45, .68, .85, 1.18]
        r = hesapla("cmj", [0, 3, 4, 6], t, [])
        self.assertEqual(r["en_iyi_tekrar"], 2)
        self.assertAlmostEqual(r["en_iyi_cm"], 100*9.80665*.5**2/8)
        self.assertAlmostEqual(r["sure_s"], .5)
        self.assertEqual(len(r["sicramalar"]), 2)
        self.assertAlmostEqual(r["sicramalar"][0]["bir_kare_farki_cm"], 100*9.80665*(.68**2-.45**2)/8)

    def test_sabit_goruntu(self):
        iz = [[25, 90]]*150
        with self.assertRaises(ValueError):
            sicramalar(iz, 30, 100)
        for test in ("lateral", "kombine", "shuttle"):
            with self.assertRaises(ValueError):
                kosu(test, iz, 30, 160, [])

    def test_bolumler(self):
        for test, toplam, adet in (("lateral",29.24,8), ("shuttle",20,3), ("kombine",15,2)):
            t = list(range(adet+1))
            r = hesapla(test, t, t, parkur(test))
            self.assertAlmostEqual(r["mesafe_m"], toplam)
            self.assertEqual(len(r["bolumler"]), adet)
            self.assertAlmostEqual(r["ortalama_m_s"], toplam/adet)
            self.assertEqual(sum(b["sure_s"] for b in r["bolumler"]), r["toplam_s"])
        self.assertEqual(parkur("shuttle",4),[4,8,4])
        self.assertEqual(parkur("kombine",3,9),[3,9])
        self.assertEqual(parkur("lateral",3,2),[3,2,3,2,2,3,2,3])

    def test_sira_ve_sinir(self):
        for test, seq in [("cmj",[2,1]),("cmj",[1]),("cmj",[0,2,3]),
                          ("shuttle",[1,2,2,3]), ("kombine",[0,1,9]), ("lateral",[0,1])]:
            with self.assertRaises(ValueError):
                hesapla(test,seq,[0,.1,.2,.3],parkur(test))
