"""Elle başlatılan tek sporcu takibi, görünüm maskesi ve arka plan telafisi.

CSRT nesneyi takip eder; insan tanıma veya yeniden kimliklendirme yapmaz.
"""
import cv2
import numpy as np


def onplan(kare, kutu):
    """Kutunun çevresini arka plan kabul eden yerel GrabCut maskesi."""
    x, y, w, h = map(int, kutu)
    H, W = kare.shape[:2]
    pay = max(8, int(max(w, h)*.15))
    x0, y0 = max(0, x-pay), max(0, y-pay)
    x1, y1 = min(W, x+w+pay), min(H, y+h+pay)
    parca = kare[y0:y1, x0:x1]
    # GrabCut maliyetini sınırla; maskeyi orijinal koordinatlara geri taşı.
    boyut = parca.shape[:2]
    oran = min(1., 280/max(boyut))
    if oran < 1:
        parca = cv2.resize(parca, None, fx=oran, fy=oran, interpolation=cv2.INTER_AREA)
    maske = np.zeros(parca.shape[:2], np.uint8)
    rx, ry = int(round((x-x0)*oran)), int(round((y-y0)*oran))
    w, h = int(round(w*oran)), int(round(h*oran))
    maske[ry:ry+h, rx:rx+w] = cv2.GC_PR_FGD
    # Kesin ön plan tohumu gövdenin orta bölümüdür.
    maske[ry+int(h*.25):ry+int(h*.55),
          rx+int(w*.35):rx+int(w*.65)] = cv2.GC_FGD
    try:
        cv2.grabCut(parca, maske, None, np.zeros((1, 65), np.float64),
                    np.zeros((1, 65), np.float64), 2, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return np.zeros((H, W), np.uint8)
    sonuc = np.zeros((H, W), np.uint8)
    yerel = np.isin(maske, [cv2.GC_FGD, cv2.GC_PR_FGD]).astype(np.uint8)*255
    sonuc[y0:y1, x0:x1] = cv2.resize(yerel, (boyut[1], boyut[0]), interpolation=cv2.INTER_NEAREST)
    return sonuc


def gorunum(kare, maske):
    hsv = cv2.cvtColor(kare, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], maske, [24, 16], [0, 180, 0, 256])
    return cv2.normalize(hist, None, 1, 0, cv2.NORM_L1)


def govde_tonu(kare, kutu):
    """İlk seçimde belirgin ve doygun bir giysi rengi ara."""
    x, y, w, h = kutu
    bolge = kare[y+h//4:y+h//2, x+w//4:x+3*w//4]
    if not bolge.size:
        return None
    ton, s, v = cv2.split(cv2.cvtColor(bolge, cv2.COLOR_BGR2HSV))
    renkler = ton[(s > 155) & (v > 65)]
    if not renkler.size:
        return None
    tepe = int(np.bincount(renkler).argmax())
    fark = np.abs(renkler.astype(int)-tepe)
    return tepe if (np.minimum(fark, 180-fark) <= 8).sum() > ton.size*.45 else None


def renk_maskesi(parca, ton):
    t, s, v = cv2.split(cv2.cvtColor(parca, cv2.COLOR_BGR2HSV))
    fark = cv2.absdiff(t, int(ton))
    return (((fark <= 9) | (fark >= 171)) & (s > 155) & (v > 55)).astype(np.uint8)


def govde_kutusu(kare, kutu, ton):
    """Yakın renk bileşeniyle biriken merkez ve ölçek sapmasını sınırla."""
    H, W = kare.shape[:2]
    x, y, w, h = kutu
    cx, cy = x+w/2, y+h*.36
    x0, y0 = max(0, int(cx-h*.48)), max(0, int(cy-h*.4))
    parca = kare[y0:min(H, int(cy+h*.4)), x0:min(W, int(cx+h*.48))]
    if not parca.size:
        return None
    uygun = renk_maskesi(parca, ton)
    boy = max(3, int(h*.04) | 1)
    _, _, stats, merkezler = cv2.connectedComponentsWithStats(
        cv2.morphologyEx(uygun, cv2.MORPH_OPEN, np.ones((boy, boy), np.uint8)))
    uzaklik = np.linalg.norm(merkezler[1:] - [cx-x0, cy-y0], axis=1)
    for i in np.argsort(uzaklik)+1:
        sol, ust, a, b, alan = stats[i]
        mx, my = merkezler[i] + [x0, y0]
        if not .015*h*h < alan < .18*h*h or not .3 < a/b < 2.1:
            continue
        if uzaklik[i-1] > h*.23 or a > .52*h or b > .55*h:
            continue
        nh = int(np.clip(min(3.95*np.sqrt(alan), 3.6*b), .94*h, 1.04*h))
        nw = int(np.clip(w, .46*nh, .64*nh))
        nx = round(.4*cx+.6*mx-nw/2)
        ny = round(.4*cy+.6*my-.36*nh)
        sol, ust = max(0, nx), max(0, ny)
        return sol, ust, min(W, nx+nw)-sol, min(H, ny+nh)-ust
    return None


class SporcuTakibi:
    def __init__(self, kare, kutu, *, govde=False):
        if not hasattr(cv2, 'TrackerCSRT_create'):
            raise ValueError('Sporcu takibi için opencv-contrib-python gerekli. '
                             'SPORCU_TAKIBI.md kurulum adımlarını uygulayın.')
        self.govde = govde
        self.oran = 1. if govde else min(1., 640/kare.shape[0])
        self.kutu = tuple(kutu)
        self.olcek_kutusu = tuple(float(v) for v in kutu)
        self.kayip = False
        self.maske = onplan(kare, self.kutu)
        if np.count_nonzero(self.maske) < 30:
            raise ValueError('Sporcu maskesi oluşturulamadı; sporcuyu daha sıkı seçin.')
        self.referans = gorunum(kare, self.maske)
        self.ton = govde_tonu(kare, self.kutu)
        self.kare_no = 0
        self.onceki_gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
        self.ham_kutu = tuple(kutu)
        self.geometri_gecerli = False
        self.yenile(kare)
        self.skor = 1.

    def kucult(self, kare):
        if self.oran == 1.:
            return kare
        return cv2.resize(kare, None, fx=self.oran, fy=self.oran)

    def yenile(self, kare):
        if self.govde:
            self.takipci = cv2.TrackerCSRT_create()
            self.takipci.init(kare, tuple(self.kutu))
            return
        ayar = cv2.TrackerCSRT_Params()
        ayar.template_size = 128
        ayar.number_of_scales = 17
        self.takipci = cv2.TrackerCSRT_create(ayar)
        kutu = tuple(int(round(v*self.oran)) for v in self.kutu)
        self.takipci.init(self.kucult(kare), kutu)
        self.ham_kutu = self.kutu

    def adim(self, kare):
        if self.kayip:
            return False
        ok, kutu = self.takipci.update(self.kucult(kare))
        ham = tuple(int(round(v/self.oran)) for v in kutu)
        if self.govde:
            # Kol ve bacak hareketleri gövde kutusunu genişletmemeli.
            return self.govde_adimi(kare, ok, ham)
        gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
        geometrik = olcekli_kutu(self.onceki_gri, gri, self.maske, self.olcek_kutusu)
        self.geometri_gecerli = geometrik is not None
        if geometrik is not None and ok:
            # Görünüm takipçisiyle geometrik hareketin yakın olması gerekir.
            gc = np.array(geometrik[:2])+np.array(geometrik[2:])/2
            hc = np.array(ham[:2])+np.array(ham[2:])/2
            if np.linalg.norm(gc-hc) > max(self.kutu[2:])*.65:
                geometrik = None
                self.geometri_gecerli = False
        if geometrik is not None:
            yeni_olcek_kutusu = geometrik
            x, y, w, h = (int(round(v)) for v in geometrik)
        else:
            # Güvenilir ölçek yokken CSRT'nin küçük gövde kutusuna aniden geçme.
            eski = self.ham_kutu
            dx = ham[0]+ham[2]/2-eski[0]-eski[2]/2
            dy = ham[1]+ham[3]/2-eski[1]-eski[3]/2
            x, y = int(round(self.kutu[0]+dx)), int(round(self.kutu[1]+dy))
            w, h = self.kutu[2:]
            yeni_olcek_kutusu = (x, y, *self.olcek_kutusu[2:])
        H, W = kare.shape[:2]
        if self.kare_no % 3 == 0 and x >= 0 and y >= 0 and x+w <= W and y+h <= H:
            hareket = hareket_kutusu(self.onceki_gri, gri, (x, y, w, h))
            if hareket is not None:
                nx, ny, nw, nh = hareket
                # Hareket sınırı genişletir; artikülasyon kutuyu bir anda daraltmaz.
                sag, alt = max(x+w, nx+nw), max(y+h, ny+nh)
                x, y = min(x, nx), min(y, ny)
                w, h = sag-x, alt-y
                yeni_olcek_kutusu = (float(x), float(y), float(w), float(h))
        destek = None
        if ok and self.ton is not None:
            destek = govde_kutusu(kare, (x, y, w, h), self.ton)
        if destek:
            x, y, w, h = yeni_olcek_kutusu = destek
        if not ok or w < 8 or h < 8 or x < 0 or y < 0 or x+w > W or y+h > H:
            self.kayip = True
            return False
        maske = onplan(kare, (x, y, w, h))
        self.skor = 1-float(cv2.compareHist(self.referans, gorunum(kare, maske),
                                           cv2.HISTCMP_BHATTACHARYYA))
        alan = cv2.countNonZero(maske)
        esik = .40
        if destek and self.skor < esik:
            # Doygunluk aydınlatmayla değişse de giysi tonu korunabilir.
            renk = renk_maskesi(kare[y:y+h, x:x+w], self.ton)
            if cv2.countNonZero(renk & maske[y:y+h, x:x+w]) >= .25*alan:
                esik = .20
        if alan < 30 or self.skor < esik:
            self.kayip = True
            return False
        self.kutu, self.maske = (x, y, w, h), maske
        self.olcek_kutusu = yeni_olcek_kutusu
        self.onceki_gri = gri
        self.ham_kutu = ham
        self.kare_no += 1
        # CSRT konum modelini birikmiş ölçeğe aralıklı olarak yeniden bağla.
        if self.kare_no % 12 == 0:
            oran = w/max(ham[2], 1)
            if oran > 1.15 or oran < .85:
                self.yenile(kare)
        return True


    def govde_adimi(self, kare, ok, kutu):
        x, y, w, h = kutu
        H, W = kare.shape[:2]
        if not ok or min(w, h) < 8 or min(x, y) < 0 or x+w > W or y+h > H:
            self.kayip = True
            return False
        maske = onplan(kare, kutu)
        self.skor = 1-float(cv2.compareHist(self.referans, gorunum(kare, maske),
                                            cv2.HISTCMP_BHATTACHARYYA))
        if cv2.countNonZero(maske) < 30 or self.skor < .40:
            self.kayip = True
            return False
        self.kutu, self.maske = kutu, maske
        self.kare_no += 1
        return True


def _kamera_donusumu(onceki, simdiki, maske):
    """Sporcu dışındaki köşelerden RANSAC ile benzerlik dönüşümü tahmini.

    Dönen destek ve hata değerleri güven kontrolüdür; fiziksel kalibrasyon değildir.
    """
    p0 = cv2.goodFeaturesToTrack(onceki, mask=maske, maxCorners=400,
                                qualityLevel=.01, minDistance=12)
    if p0 is None or len(p0) < 15:
        return None, 0
    ayar = dict(winSize=(21, 21), maxLevel=3)
    p1, s1, _ = cv2.calcOpticalFlowPyrLK(onceki, simdiki, p0, None, **ayar)
    if p1 is None:
        return None, 0
    pg, s2, _ = cv2.calcOpticalFlowPyrLK(simdiki, onceki, p1, None, **ayar)
    if pg is None:
        return None, 0
    a, b = p0.reshape(-1, 2), p1.reshape(-1, 2)
    uygun = ((s1.ravel() == 1) & (s2.ravel() == 1)
             & np.isfinite(b).all(axis=1) & np.isfinite(pg.reshape(-1, 2)).all(axis=1)
             & (np.linalg.norm(pg.reshape(-1, 2)-a, axis=1) < .75))
    a, b = a[uygun], b[uygun]
    if len(a) < 15:
        return None, 0
    M, destek = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC,
                                           ransacReprojThreshold=1.5)
    n = int(destek.sum()) if destek is not None else 0
    if M is None or n < 15 or n/len(a) < .6:
        return None, n
    alan = np.ptp(a[destek.ravel().astype(bool)], axis=0)
    H, W = onceki.shape
    olcek = float(np.hypot(M[0, 0], M[0, 1]))
    if alan[0] < W*.25 or alan[1] < H*.25 or not .9 < olcek < 1.1:
        return None, n
    return M, n


def arkaplan_maskesi(sekil, *kutular):
    maske = np.full(sekil[:2], 255, np.uint8)
    H, W = sekil[:2]
    for x, y, w, h in kutular:
        pay = max(15, int(max(w, h)*.25))
        maske[max(0, y-pay):min(H, y+h+pay), max(0, x-pay):min(W, x+w+pay)] = 0
    return maske


def sporcu_vektorleri(p, v, onceki_maske, simdiki_maske, M):
    """İki karede de ön planda kalan örnekleri seç, kamera akışını çıkar."""
    if not len(p):
        return p, v
    H, W = onceki_maske.shape
    a, b = np.rint(p).astype(int), np.rint(p+v).astype(int)
    uygun = ((a[:, 0] >= 0) & (a[:, 0] < W) & (a[:, 1] >= 0) & (a[:, 1] < H)
             & (b[:, 0] >= 0) & (b[:, 0] < W) & (b[:, 1] >= 0) & (b[:, 1] < H))
    ids = np.flatnonzero(uygun)
    ids = ids[(onceki_maske[a[ids, 1], a[ids, 0]] > 0)
              & (simdiki_maske[b[ids, 1], b[ids, 0]] > 0)]
    p, v = p[ids], v[ids]
    if M is not None:
        kamera = p @ M[:, :2].T + M[:, 2] - p
        v = v-kamera
    return p, v


def kamera_donusumu(onceki, simdiki, maske):
    """Arka planı en çok 640 piksel yükseklikte çöz, dönüşümü tam boyuta taşı."""
    H, W = onceki.shape
    if H <= 640:
        return _kamera_donusumu(onceki, simdiki, maske)
    w, h = max(8, round(W*640/H)), 640
    a = cv2.resize(onceki, (w, h), interpolation=cv2.INTER_AREA)
    b = cv2.resize(simdiki, (w, h), interpolation=cv2.INTER_AREA)
    m = cv2.resize(maske, (w, h), interpolation=cv2.INTER_NEAREST)
    M, n = _kamera_donusumu(a, b, m)
    if M is None:
        return None, n
    S = np.diag([w/W, h/H, 1.])
    tam = np.linalg.inv(S) @ np.vstack([M, [0, 0, 1]]) @ S
    return tam[:2], n


def olcekli_kutu(onceki, simdiki, maske, kutu):
    """Ön plan eşleşmelerinden kutu merkezini ve ölçeğini güncelle.

    Döndürülmüş eksen hizalı kutuları art arda büyütmek yerine yalnız
    benzerlik ölçeğini uygula. Belirsiz eşleşmede ölçek uydurma.
    """
    from .cekirdek import lucas_kanade
    p, v = yerel_akis(lucas_kanade, onceki, simdiki, kutu, kutu, maske)
    if len(p) < 8:
        return None
    M, destek = cv2.estimateAffinePartial2D(p, p+v, method=cv2.RANSAC,
                                           ransacReprojThreshold=1.5)
    if M is None or not np.isfinite(M).all() or destek is None:
        return None
    n = int(destek.sum())
    if n < 8 or n/len(p) < .55:
        return None
    secili = p[destek.ravel().astype(bool)]
    x, y, w, h = kutu
    alan = np.ptp(secili, axis=0)
    if alan[0] < w*.15 or alan[1] < h*.2:
        return None
    olcek = float(np.hypot(M[0, 0], M[0, 1]))
    if not .95 <= olcek <= 1.07 or abs(np.arctan2(M[1, 0], M[0, 0])) > .12:
        return None
    merkez = M[:, :2] @ [x+w/2, y+h/2] + M[:, 2]
    # Yuvarlama hatasının her karede ölçek biriktirmesini önle: float kutu dışarıda korunur.
    nw, nh = w*olcek, h*olcek
    return merkez[0]-nw/2, merkez[1]-nh/2, nw, nh


def yerel_akis(fonksiyon, onceki, simdiki, eski_kutu, yeni_kutu, maske=None):
    """İki kutunun birleşimini bağlam payıyla kırp; sonuçları tam kareye taşı.

    Görüntü yeniden ölçeklenmez; yerel akışın birimi orijinal piksel/karedir.
    """
    H, W = onceki.shape
    pay = max(48, int(max(eski_kutu[2:]+yeni_kutu[2:])*.3))
    x = max(0, int(min(eski_kutu[0], yeni_kutu[0]))-pay)
    y = max(0, int(min(eski_kutu[1], yeni_kutu[1]))-pay)
    sag = min(W, int(max(eski_kutu[0]+eski_kutu[2], yeni_kutu[0]+yeni_kutu[2]))+pay)
    alt = min(H, int(max(eski_kutu[1]+eski_kutu[3], yeni_kutu[1]+yeni_kutu[3]))+pay)
    roi = (int(round(eski_kutu[0]-x)), int(round(eski_kutu[1]-y)),
           int(round(eski_kutu[2])), int(round(eski_kutu[3])))
    a, b = onceki[y:alt, x:sag], simdiki[y:alt, x:sag]
    if maske is not None:
        p, v = fonksiyon(a, b, roi, maske[y:alt, x:sag])
    else:
        p, v = fonksiyon(a, b, roi)
    return p+np.float32([x, y]), v


def hareket_kutusu(onceki, simdiki, kutu):
    """Yakın çevredeki baskın arka plan akışından ayrılan bağlı hareket alanı.

    Yalnız kutuyla örtüşen, kırpma kenarına taşmayan bileşen kabul edilir.
    Bu bir insan algılayıcı değildir; belirsiz hareket sınırı kullanılmaz.
    """
    x, y, w, h = kutu
    H, W = onceki.shape
    pay = max(48, int(h*.6))
    x0, y0, x1, y1 = max(0, x-pay), max(0, y-pay), min(W, x+w+pay), min(H, y+h+pay)
    a, b = onceki[y0:y1, x0:x1], simdiki[y0:y1, x0:x1]
    rh, rw = a.shape
    oran = min(1., 320/max(rh, rw))
    sw, sh = max(8, round(rw*oran)), max(8, round(rh*oran))
    a, b = cv2.resize(a, (sw, sh)), cv2.resize(b, (sw, sh))
    akis = cv2.calcOpticalFlowFarneback(a, b, None, .5, 3, 21, 3, 5, 1.2, 0)
    akis *= np.float32([rw/sw, rh/sh])
    dis = np.ones((sh, sw), bool)
    rx, ry = round((x-x0)*sw/rw), round((y-y0)*sh/rh)
    bw, bh = max(1, round(w*sw/rw)), max(1, round(h*sh/rh))
    dis[ry:ry+bh, rx:rx+bw] = False
    bg = akis[dis]
    if len(bg) < 50:
        return None
    medyan = np.median(bg, axis=0)
    esik = max(.8, float(np.percentile(np.linalg.norm(bg-medyan, axis=1), 80))*2.5)
    hareket = (np.linalg.norm(akis-medyan, axis=2) > esik).astype(np.uint8)*255
    hareket = cv2.morphologyEx(hareket, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    hareket = cv2.morphologyEx(hareket, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(hareket)
    cekirdek = labels[ry+bh//4:ry+3*bh//4, rx+bw//4:rx+3*bw//4]
    sayim = np.bincount(cekirdek.ravel(), minlength=n)
    sayim[0] = 0
    if not np.any(sayim):
        return None
    lx, ly, lw, lh, alan = stats[int(np.argmax(sayim))]
    if lx < 2 or ly < 2 or lx+lw >= sw-2 or ly+lh >= sh-2:
        return None
    nx, ny = round(x0+lx*rw/sw), round(y0+ly*rh/sh)
    nw, nh = round(lw*rw/sw), round(lh*rh/sh)
    if alan < bw*bh*.08 or nw > w*1.65 or nh > h*1.65:
        return None
    return nx, ny, nw, nh
