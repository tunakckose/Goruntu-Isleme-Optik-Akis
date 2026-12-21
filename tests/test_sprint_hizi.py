import unittest

from sprint_hizi import Parkur, olcumler
from sprint_dogrula import karsilastir, referans_kiyasla
from hareket_analizi.sprint_suresi import gecis, sure_ozeti


class SprintTesti(unittest.TestCase):
    def test_parkur_suresi(self):
        sonuc = sure_ozeti(48, 114, 30, 10, 2.42)
        self.assertAlmostEqual(sonuc["sure_s"], 2.2)
        self.assertAlmostEqual(sonuc["ortalama_km_sa"], 36/2.2)
        self.assertAlmostEqual(sonuc["mutlak_hiz_hatasi_yuzde"], 10)
        for args in [(4, 4, 30, 10), (4, 6, 0, 10), (4, 6, 30, 10, -1)]:
            with self.assertRaises(ValueError):
                sure_ozeti(*args)

    def test_gecis_tek_ve_kesintisiz_olmali(self):
        dizi = [False, False, True, True]
        self.assertEqual(gecis(dict(enumerate(dizi, 46))), 48)
        for gecersiz in [dizi*2, dizi[:-1], [False, None, True, True]]:
            with self.assertRaises(ValueError):
                gecis(dict(enumerate(gecersiz)))

    def test_fazla_temas_ve_eksik_konum(self):
        elle = olcumler([(0, None, 1), (10, 1, 1), (20, 3, 1), (30, 4, 1)], 10)
        oto = olcumler([(1, 0, 1), (10, 1, 1), (15, 2, 1), (20, 3, 1), (30, 5, 1)], 10)
        _, ozet = karsilastir(elle, oto)
        self.assertEqual(ozet["ayni_kare"], 3)
        self.assertEqual(ozet["ortak_aralik"], 1)
        self.assertEqual(ozet["ortalama_mutlak_fark_m_s"], 1)

    def test_bagimsiz_referans(self):
        oto = olcumler([(10, 1, 1), (20, 4, 1)], 10)
        self.assertAlmostEqual(referans_kiyasla(oto, 10, 20, 4, 1)["mutlak_hata_yuzde"], 25)
        for args in [(9, 20, 4, 1), (10, 20, 4, 0), (20, 10, 4, 1)]:
            with self.assertRaises(ValueError):
                referans_kiyasla(oto, *args)

    def test_perspektif(self):
        # y = 100 + 10*s/(1-s/20)
        p = Parkur([(0, 100), (0, 100+200/3), (0, 300)], 5, 0)
        for s in (0, 1, 5, 7, 10):
            self.assertAlmostEqual(p.konum((42, 100+10*s/(1-s/20))), s)
        self.assertIsNone(p.konum((0, 301)))

    def test_ters_yon_ve_egim(self):
        p = Parkur([(0, 200), (0, 150), (0, 100)], 5, .2)
        self.assertAlmostEqual(p.konum((50, 160)), 5)

    def test_gecersiz_kalibrasyon(self):
        for orta in [(0, 0), (0, 250), (50, 100)]:
            with self.assertRaises(ValueError):
                Parkur([(0, 0), orta, (0, 200)], 5, 0)

    def test_eksik_temas_uzerinden_hiz_hesaplanmaz(self):
        r = olcumler([(0, 0, 80), (15, 2, 80), (20, None, None), (30, 4, 80)], 30)
        self.assertEqual([x["aralik_hizi_m_s"] for x in r], [None, 4, None, None])
        with self.assertRaises(ValueError):
            olcumler([(0, 0, 50), (0, 2, 50)], 30)
