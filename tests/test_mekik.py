import unittest

from hareket_analizi.mekik import hesapla, olaylar


class MekikTesti(unittest.TestCase):
    def setUp(self):
        self.iz = ([[(659, 583)]]*8 + [[(652, 584)]]*3 + [[(630, 610)]]*5
                   + [[(580, 663)]]*12 + [[(620, 610)]]*5 + [[(645, 590)]]*14
                   + [[(580, 663)]]*6 + [[(210, 1080)]]*16 + [[(580, 663)]]*5
                   + [[(640, 587)]]*4)

    def test_kisa_gecisler_donus_sayilmaz(self):
        sonuc = hesapla(olaylar(self.iz), 30)
        self.assertEqual(sonuc["olay_kareleri"], [8, 21.5, 39.5, 60.5, 74])
        self.assertEqual([r["mesafe_m"] for r in sonuc["bolumler"]], [5, 5, 10, 10])
        self.assertAlmostEqual(sum(r["sure_s"] for r in sonuc["bolumler"]), 66/30)
        self.assertAlmostEqual(sonuc["ortalama_m_s"], 30/(66/30))

    def test_eksik_veya_tekrarlanan_olay(self):
        for iz in (self.iz[:-4], self.iz[:33]+[[]]*14+self.iz[47:],
                   self.iz*2, self.iz[8:], self.iz[:53]):
            with self.assertRaises(ValueError):
                olaylar(iz)

    def test_zaman_kontrolu(self):
        araliklar = olaylar(self.iz)
        with self.assertRaises(ValueError):
            hesapla(araliklar, 0)
        with self.assertRaises(ValueError):
            hesapla(araliklar[::-1], 30)
