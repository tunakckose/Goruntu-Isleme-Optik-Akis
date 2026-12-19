"""Koyu kayıtlarda sabit renk ve hareket eşiklerinin ölçeğini koru."""

import cv2
import numpy as np


def renk_kazanci(ilk):
    # Tek bir parlak piksel veya sıkıştırma gürültüsü beyazı belirlemesin.
    ornek = ilk[::3, ::3].max(axis=2)
    beyaz = float(np.percentile(ornek, 99.99))
    # Karanlık ve düşük kontrastlı sahnelerde gürültüyü büyütme.
    if beyaz >= 235 or beyaz < 120:
        return 1.0
    return min(1.5, 255 / beyaz)


def aydinlat(kare, kazanc):
    return cv2.convertScaleAbs(kare, alpha=kazanc) if kazanc > 1 else kare
