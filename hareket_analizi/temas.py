"""Açık zeminde koyu ayakkabıların kısa süre sabit kaldığı evreleri bul."""
import cv2
import numpy as np

from .sporcu import SporcuTakibi


def adaylar(kare, kutu):
    x, y, w, h = kutu
    ust = y + int(.60*h)
    bolge = kare[ust:y+h+round(.06*h), x:x+w]
    koyu = (bolge.max(axis=2) < 125).astype(np.uint8)
    stats = cv2.connectedComponentsWithStats(koyu)[2][1:]
    noktalar = []
    for a, b, en, boy, alan in stats.tolist():
        if .038*h <= en <= .28*h and .012*h <= boy <= .2*h and alan >= .0008*h*h:
            noktalar.append((x+a+en//2, ust+b+boy-1, en))
    return sorted(noktalar, key=lambda p: -p[1])


def duraklar(noktalar, fps):
    """Tabanın sabit kaldığı kısa dizinin orta karesini al."""
    sonuc = []
    bas = 0
    while bas < len(noktalar):
        if noktalar[bas] is None:
            bas += 1
            continue
        x, y, en = noktalar[bas]
        son = bas+1
        while son < len(noktalar) and noktalar[son] is not None:
            a, b, _ = noktalar[son]
            if np.hypot(a-x, b-y) > max(2, .12*en):
                break
            son += 1
        if max(3, round(.10*fps)) <= son-bas <= round(.3*fps):
            i = (bas+son-1)//2
            sonuc.append((i, *noktalar[i][:2]))
        bas = son
    return sonuc


def otomatik_temaslar(cap, ilk, kutu, koniler, fps):
    """İlk kare okunmuş videoda takip kaybına kadar ayakkabı ara."""
    takip = SporcuTakibi(ilk, kutu)
    noktalar = [None]
    while True:
        ok, kare = cap.read()
        if not ok or not takip.adim(kare):
            break
        x, _, w, _ = takip.kutu
        # Bu çapraz sprintte gövde başlangıç konumundan ayrılana kadar bekle.
        if abs(x+w/2-kutu[0]-kutu[2]/2) < .12*kutu[2]:
            noktalar.append(None)
            continue
        nokta = None
        for a, b, en in adaylar(kare, takip.kutu):
            # Koni tabanı da koyu ve sabittir. Küçük kamera kaymasına pay bırak.
            if not any(abs(a-u) < max(6, .55*en) and abs(b-v) < 18 for u, v in koniler):
                nokta = (a, b, en)
                break
        noktalar.append(nokta)
    return duraklar(noktalar, fps)
