"""Israrlı nesne takipçisi: hareket eden kutulara kalıcı ID atar.

Her nesne için son konum, hız tahmini ve görülme geçmişi tutulur. Nesne birkaç
kare kaybolursa ID korunur; kayıp süresi aşılırsa ID kapatılır ve asla
yeniden kullanılmaz. Yeni bağımlılık gerektirmez (greedy eşleştirme).
"""
import math

import numpy as np

YON_ETIKETLERI = ("SAG", "SAG-YUKARI", "YUKARI", "SOL-YUKARI", "SOL",
                  "SOL-ASAGI", "ASAGI", "SAG-ASAGI")


def yon_etiketi(dy, dx):
    """Bileşenlerden 8 yön etiketi üretir (dy aşağıya pozitif)."""
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return "DURUYOR"
    aci = math.degrees(math.atan2(-dy, dx)) % 360
    return YON_ETIKETLERI[int((aci + 22.5) // 45) % 8]


class Nesne:
    """Takip edilen tek bir hareketli nesnenin durumu."""

    def __init__(self, kimlik, kutu, zaman, konum_bilinmiyor=False):
        self.id = kimlik
        self.kutu = tuple(int(v) for v in kutu)
        self.merkez = self._merkez_hesapla(kutu)
        self.gecmis = [(zaman, self.merkez)]
        self.hiz = np.zeros(2, dtype=np.float64)      # EMA ile yumuşatılmış (px/s)
        self.kayip_kare = 0
        self.yas = 1
        self.dogum_s = zaman
        self.son_gorulme_s = zaman
        self.konum_bilinmiyor = konum_bilinmiyor      # hız tahmini güvenilmez

    @staticmethod
    def _merkez_hesapla(kutu):
        x, y, w, h = kutu
        return np.array([x + w / 2.0, y + h / 2.0], dtype=np.float64)

    def tahmin_merkez(self, fps):
        """Sabit hız varsayımıyla bir sonraki merkez tahmini."""
        if self.konum_bilinmiyor or fps <= 0:
            return self.merkez
        return self.merkez + self.hiz / fps

    def guncelle(self, kutu, zaman, fps, yumusatma=0.6):
        yeni = self._merkez_hesapla(kutu)
        if fps > 0:
            olculen = (yeni - self.merkez) * fps
            a = yumusatma
            self.hiz = a * self.hiz + (1.0 - a) * olculen
        self.kutu = tuple(int(v) for v in kutu)
        self.merkez = yeni
        self.gecmis.append((zaman, yeni))
        self.kayip_kare = 0
        self.yas += 1
        self.son_gorulme_s = zaman
        self.konum_bilinmiyor = False

    def kayip_isaretle(self):
        self.kayip_kare += 1

    @property
    def yon(self):
        return yon_etiketi(self.hiz[1], self.hiz[0])

    @property
    def hiz_buyuklugu(self):
        return float(np.linalg.norm(self.hiz))


class Takipci:
    """Greedy merkez eşleştirmesiyle ısrarlı takip.

    Parametreler:
      max_mesafe       tahmin ile ölçüm arası en fazla merkez uzaklığı (px)
      max_kayip_kare   bu kadar kare görülmeyen ID kapatılır
      min_yas          en az bu kadar kare görülen nesne "yerleşik" sayılır
    """

    def __init__(self, max_mesafe=90.0, max_kayip_kare=25, min_yas=3):
        self.max_mesafe = float(max_mesafe)
        self.max_kayip_kare = int(max_kayip_kare)
        self.min_yas = int(min_yas)
        self.nesneler = []          # aktif (ID'si açık) nesneler
        self.kapananlar = []        # ID'si kapatılan nesneler
        self.siradaki_id = 1

    def adim(self, kutular, zaman, fps):
        """Bir karenin kutularını işler; (yeni_beliren, kapanan) döndürür.

        kutular: (x, y, w, h) demetlerinin listesi
        """
        kalan = list(self.nesneler)
        eslesmis = {}
        # En güvenilir eşleşmeler önce: tahmine en yakın çiftler.
        adaylar = []
        for i, kutu in enumerate(kutular):
            m = Nesne._merkez_hesapla(kutu)
            for j, nesne in enumerate(kalan):
                tahmin = nesne.tahmin_merkez(fps)
                d = float(np.linalg.norm(m - tahmin))
                if d <= self.max_mesafe:
                    adaylar.append((d, i, j))
        kullanilan_k = set()
        kullanilan_n = set()
        for d, i, j in sorted(adaylar):
            if i in kullanilan_k or j in kullanilan_n:
                continue
            eslesmis[j] = i
            kullanilan_k.add(i)
            kullanilan_n.add(j)

        yeni_beliren = []
        for j, nesne in enumerate(kalan):
            if j in eslesmis:
                nesne.guncelle(kutular[eslesmis[j]], zaman, fps)
            else:
                nesne.kayip_isaretle()

        for i, kutu in enumerate(kutular):
            if i not in kullanilan_k:
                nesne = Nesne(self.siradaki_id, kutu, zaman)
                self.nesneler.append(nesne)
                yeni_beliren.append(nesne)
                self.siradaki_id += 1

        kapanan = [n for n in self.nesneler if n.kayip_kare > self.max_kayip_kare]
        for n in kapanan:
            self.nesneler.remove(n)
            self.kapananlar.append(n)
        return yeni_beliren, kapanan

    def yerlesik_nesneler(self):
        """En az min_yas karedir görülen nesneler (gürültü etiketlerini eler)."""
        return [n for n in self.nesneler if n.yas >= self.min_yas]

    def tum_kayit(self):
        """Kapanan ve aktif tüm nesneler (raporlama için)."""
        return self.kapananlar + list(self.nesneler)
