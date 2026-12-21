"""Yandan çekimde aynı renkli iki duba çiftinden kulvar önerisi."""
from itertools import combinations

import cv2
import numpy as np


def adaylar(renk):
    h,w = renk.shape
    for x,y,en,boy,alan in cv2.connectedComponentsWithStats(renk.astype("uint8"))[2][1:].tolist():
        if not (max(9,.012*h) <= boy < .22*h and .25 < en/boy < 1.05
                and .32*en*boy <= alan <= .95*en*boy and y+boy<h):
            continue
        parca = renk[y:y+boy,x:x+en]
        if parca[boy//2:].sum() > 1.22*parca[:boy//2].sum():
            yield (x+en//2,y+boy,boy)


def gruplar(ton, uygun):
    h, w = ton.shape
    bulunan = []
    for renk in ((ton>=19)&(ton<=43), (ton<19)|(ton>=170)):
        noktalar = list(adaylar(uygun&renk))
        if not 4<=len(noktalar)<=24:
            continue
        for grup in combinations(sorted(noktalar),4):
            a,b = sorted(grup[:2],key=lambda p:p[1])
            c,d = sorted(grup[2:],key=lambda p:p[1])
            boylar = [p[2] for p in grup]
            if max(boylar)>1.75*min(boylar):
                continue
            aciklik = min(c[0]-a[0],d[0]-b[0])
            if aciklik<.3*w or max(abs(a[0]-b[0]),abs(c[0]-d[0]))>.23*aciklik:
                continue
            sol,sag = b[1]-a[1],d[1]-c[1]
            if min(sol,sag)<max(5,h*.008) or max(sol,sag)>1.65*min(sol,sag):
                continue
            if max(abs(a[1]-c[1]),abs(b[1]-d[1]))>min(.12*aciklik,1.5*max(sol,sag)):
                continue
            if d[0]-b[0] < .96*(c[0]-a[0]):
                continue
            bulunan.append([p[:2] for p in (a,b,c,d)])
    return bulunan


def ciftler(ilk):
    ton, s, v = cv2.split(cv2.cvtColor(ilk, cv2.COLOR_BGR2HSV))
    ilk_secim = gruplar(ton, (s > 100) & (v > 120))
    if ilk_secim:
        return ilk_secim[0] if len(ilk_secim) == 1 else []

    # Küçük dubalarda sıkıştırma renk sınırını birkaç piksel kaydırabilir.
    # Alternatif eşikler aynı dört tabanı doğrulamıyorsa öneride bulunma.
    oneriler = []
    for doygunluk, parlaklik in ((80, 100), (120, 120), (120, 150), (140, 110)):
        secim = gruplar(ton, (s > doygunluk) & (v > parlaklik))
        if len(secim) > 1:
            return []
        oneriler.extend(secim)
    if len(oneriler) < 2:
        return []
    if np.ptp(oneriler, axis=0).max() > max(4, .008 * ton.shape[0]):
        return []
    return [tuple(map(int, p)) for p in np.rint(np.median(oneriler, axis=0))]


def yon_sec(noktalar, ilk, son):
    """İlk ve son kare arasındaki değişimin yoğun olduğu ucu çıkış olarak öner."""
    if son is None or ilk.shape!=son.shape:
        return noktalar
    h,w = ilk.shape[:2]
    def degisim(ikili):
        x,y = np.mean(ikili,axis=0).astype(int)
        roi = np.s_[max(0,y-h//3):min(h,y+h//20),max(0,x-w//6):min(w,x+w//6)]
        return np.mean(cv2.absdiff(ilk[roi],son[roi]).max(axis=2)>55)
    if degisim(noktalar[2:])>degisim(noktalar[:2]):
        return noktalar[2:]+noktalar[:2]
    return noktalar
