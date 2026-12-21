"""CMJ için renk bağımsız poz takibi ve uçuş denetimi."""
import logging

import cv2
import numpy as np

from .poz_izle import pozlar


KONTROL = ("Ayrılma ve iniş güvenle belirlenemedi. Olayları videodan seç bölümünde "
           "iki ayağın havada olduğu ilk kareyi ve ilk yere temas karesini işaretleyin.")


def ucuslar(iz, t):
    """Ayağın iki yanındaki yer seviyelerini ve kalça hareketini doğrula."""
    t = np.asarray(t)
    y, kalca, yatay, omuz = iz[:,1:].T
    gecerli = np.isfinite(y)
    if gecerli.sum() < 6:
        raise ValueError(KONTROL)
    boy = np.percentile((y-omuz)[gecerli], 75)
    if boy <= 0:
        raise ValueError(KONTROL)
    olaylar = []
    for i in range(1, len(y)-1):
        if not y[i-1] > y[i] <= y[i+1]:
            continue
        l, r = np.searchsorted(t, [t[i]-.53, t[i]+.53])
        sol, sag = y[l:i], y[i+1:r]
        if min(np.isfinite(sol).sum(), np.isfinite(sag).sum()) < 3:
            continue
        z1, z2 = np.nanpercentile(sol, 80), np.nanpercentile(sag, 80)
        yuk = min(z1,z2)-y[i]
        if yuk < .055*boy or abs(z1-z2) > .12*boy:
            continue
        esik = max(.018*boy, .08*yuk)
        a = l+int(np.flatnonzero(sol >= z1-esik)[-1])+1
        b = i+1+int(np.flatnonzero(sag >= z2-esik)[0])
        if not .13 <= t[b]-t[a] <= 1 or not gecerli[a-1:b+1].all():
            continue
        if min(y[a:b]) < y[i] or not .2 < (t[i]-t[a])/(t[b]-t[a]) < .8:
            continue
        # Diz çekme, yürüyüş ve görüntüdeki kişi değişimini ele.
        if min(kalca[a-1],kalca[b])-min(kalca[a:b]) < .035*boy:
            continue
        if np.ptp(yatay[a-1:b+1]) > .42*boy or np.max(np.abs(np.diff(y[a-1:b+1]))) > .22*boy:
            continue
        if olaylar and t[a]-t[olaylar[-1]] < .12:
            continue
        olaylar.extend([int(a),int(b)])
    if not olaylar:
        raise ValueError(KONTROL)
    return olaylar


def analiz(cap, t, fps, taban, sicramalar, args=None):
    try:
        iz, tabanlar = pozlar(cap, len(t), fps, taban, args)
    except (ImportError, OSError, RuntimeError, AttributeError) as hata:
        logging.exception("CMJ poz modeli çalıştırılamadı")
        raise ValueError("Poz modeli yüklenemedi. " + KONTROL) from hata
    if getattr(args, "sabitle", False):
        from .salon import kayma
        fark = kayma(cap,len(t),fps)
        iz[:,0] -= fark[:,0]
        iz[:,3] -= fark[:,0]
        iz[:,[1,2,4]] -= fark[:,1,None]
    kareler = ucuslar(iz, t)
    if getattr(args, "sabitle", False):
        iz[:,:2] += fark
    noktalar = [p[:2].tolist() if np.isfinite(p[0]) else None for p in iz]
    yontem = "Ayak ve kalça takibi"
    if any(tabanlar) and not getattr(args,"odak",None) and not getattr(args,"sabitle",False):
        try:
            aday = sicramalar(tabanlar, fps, cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        except ValueError:
            aday = []
        if len(aday) == len(kareler) and all(
                abs(t[a]-t[b]) < .09 and tabanlar[a] and
                abs(tabanlar[a][1]-iz[a,1]) < .07*cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
                for a,b in zip(aday,kareler)):
            kareler = aday
            yontem += " · Tabanla doğrulama"
            for i in kareler:
                noktalar[i] = tabanlar[i]
    return kareler, noktalar, yontem
