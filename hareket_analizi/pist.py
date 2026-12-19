"""Sabit kamerada tek sporcunun kalibre edilmiş kulvar çizgilerini geçişi."""
import cv2
import numpy as np
from .sporcu import kamera_donusumu


class PistSabitleme:
    """Hareketi ilk kareye göre hesapla. Ardışık dönüşüm hataları birikmez."""

    def __init__(self, ilk, pist, yandan=False):
        self.gri = cv2.cvtColor(ilk, cv2.COLOR_BGR2GRAY)
        self.maske = np.full_like(self.gri, 255)
        self.koseler = np.float64(pist).reshape(4, 2)
        cv2.fillConvexPoly(self.maske, self.koseler[[0,1,3,2]].astype("int32"), 0)
        if yandan:
            self.maske[int(.35*len(self.gri)):] = 0
        self.sinir = .02 * min(self.gri.shape)
        self.matrisler = {}
        self.en_buyuk = 0.
        noktalar = cv2.goodFeaturesToTrack(self.gri, 400, .01, 12, mask=self.maske)
        self.dokulu = noktalar is not None and len(noktalar) >= 15

    def duzelt(self, f, i):
        if not self.dokulu or i == 0:
            return f
        if i not in self.matrisler:
            gri = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
            m, _ = kamera_donusumu(self.gri, gri, self.maske)
            if m is None:
                # Sıkıştırma gürültüsünü bastırıp aynı güven koşullarıyla tekrar dene.
                m, _ = kamera_donusumu(cv2.GaussianBlur(self.gri, (5,5), 1),
                                       cv2.GaussianBlur(gri, (5,5), 1), self.maske)
            if m is None or not np.isfinite(m).all():
                raise ValueError(f"{i}. karede arka plan güvenle eşleştirilemedi. "
                                 "Kameranın sabit olduğu ve arka planın göründüğü bir kayıt seçin.")
            fark = self.koseler @ m[:, :2].T + m[:, 2] - self.koseler
            kayma = float(np.linalg.norm(fark, axis=1).max())
            if kayma > self.sinir or abs(np.hypot(*m[0,:2])-1) > .015 or abs(m[1,0]) > .018:
                raise ValueError(f"Kamera hareketi {i}. karede sabitleme sınırını aştı. "
                                 "Kamerayı sabitleyin, koşucuyu kamerayla takip etmeyin ve yakınlaştırmayın.")
            self.en_buyuk = max(self.en_buyuk, kayma)
            self.matrisler[i] = m.T.flatten().tolist()
        # İzleme ilk karede, tarayıcıdaki işaretler özgün görüntüde çizilir.
        m = np.array(self.matrisler[i]).reshape(3, 2).T
        h, w = self.gri.shape
        return cv2.warpAffine(f, m, (w,h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                              borderMode=cv2.BORDER_REPLICATE)


def kamera_kontrol(cap, ilk, n, pist):
    gri = cv2.cvtColor(ilk, cv2.COLOR_BGR2GRAY)
    maske = np.full_like(gri, 255)
    if pist is None:
        maske[int(.35*len(gri)):] = 0
    else:
        cv2.fillConvexPoly(maske, np.int32(pist).reshape(4, 2)[[0, 1, 3, 2]], 0)
    noktalar = cv2.goodFeaturesToTrack(gri, 200, .01, 12, mask=maske)
    if noktalar is None or len(noktalar) < 12:
        return False
    yeterli = True
    for i in np.linspace(0, n-1, 9, dtype=int)[1:]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if not ok:
            raise ValueError("Kamera kontrolü için kare okunamadı.")
        yeni, durum, hata = cv2.calcOpticalFlowPyrLK(
            gri, cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), noktalar, None)
        sec = (durum[:, 0] == 1) & (hata[:, 0] < 20)
        if sec.sum() < 12:
            yeterli = False
            continue
        fark = (yeni-noktalar)[sec, 0]
        if np.median(np.linalg.norm(fark, axis=1)) > max(3, min(gri.shape)*.006):
            raise ValueError("Kamera hareketi algılandı. Pist çizgileri kayıyor. Sabit kamerayla çekilmiş bir kayıt seçin.")
    return yeterli


def hat_noktalari(pist, oran):
    # Gerçek kulvar eninin sabit bir oranını zemin düzleminden görüntüye taşı.
    koseler = np.float32(pist).reshape(4,2)
    matris = cv2.getPerspectiveTransform(np.float32([[0,0],[1,0],[0,1],[1,1]]),koseler)
    hat = cv2.perspectiveTransform(np.float32([[[oran,t] for t in (0,.5,1)]]),matris)[0]
    if abs(hat[2,0]-hat[0,0]) < max(20,2*abs(hat[2,1]-hat[0,1])):
        raise ValueError("Çift duba için yandan çekim gerekli. Çıkış ve bitiş çiftlerini kontrol edin.")
    return hat.tolist()


def gecisler(iz, pist, hat=None, bosluk=0):
    matris = cv2.getPerspectiveTransform(np.float32(pist).reshape(4, 2),
                                        np.float32([[0,0],[1,0],[0,1],[1,1]]))
    konumlar = []
    for kutu in iz:
        konum = None
        if kutu:
            x, y, w, h = kutu
            merkez = x+w/2
            taban = y+h
            if hat is not None:
                (x1,y1),_,(x2,y2) = hat
                taban = y1+(merkez-x1)*(y2-y1)/(x2-x1)
            u, v, z = matris @ [merkez, taban, 1]
            if abs(z) > 1e-9 and -1e-5 <= u/z <= 1.00001 and -.3 <= v/z <= 1.3:
                konum = float(v/z)
        konumlar.append(konum)

    kareler = []
    for ad, hedef in (("Çıkış", 0), ("Orta", .5), ("Bitiş", 1)):
        adaylar = []
        for i in range(2, len(iz)-1):
            a, b, c, d = konumlar[i-2:i+2]
            if None in (a, b, c, d):
                continue
            if max(a,b) < hedef <= min(c,d) and max(abs(b-a), c-b, abs(d-c)) < .2:
                adaylar.append(i)
        if len(adaylar) != 1 or (kareler and adaylar[0] <= kareler[-1]):
            raise ValueError(f"{ad} geçişi güvenle belirlenemedi. Çizginin iki yanında sporcu görünmeli. "
                             "Geçişleri otomatik bul seçimini kapatıp kareleri elle seçebilirsiniz.")
        kareler.append(adaylar[0])
    # Dört ardışık gözlem geçişlerde zorunlu. Yalnız ara bölgede kısa kayıplara izin ver.
    eksik = 0
    for k in konumlar[kareler[0]:kareler[-1]+1]:
        eksik = eksik+1 if k is None else 0
        if eksik > bosluk:
            raise ValueError("Kulvar içinde takip kesildi. Geçiş karelerini elle seçin.")
    return kareler, konumlar
