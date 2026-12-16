"""Tek dönüşlü 505 kaydında ayakkabı temaslarından geçiş süresi tahmini."""
import hashlib
import math

import cv2
import numpy as np

from .rapor import csv_yaz, ozet_yaz
from .sporcu import kamera_donusumu


SHA256 = "e7a992ac819b392f1dc9b6bfff03ae8d34d1e1608339f0353c6c960d4eeae24c"
# İlk karede kırmızı ve yakın sarı koninin tabanları. Enine çizgiler yatay varsayılır.
KAPI = (433, 718)
DONUS = (78, 975)


def taban(kare, ters):
    koyu = (kare[640:1070].max(axis=2) < 125).astype(np.uint8)
    aday = []
    for x, y, w, h, alan in cv2.connectedComponentsWithStats(koyu)[2][1:]:
        if not (9 <= w <= 115 and alan > 40):
            continue
        u, v = ters @ [x+w/2, 640+y+h-1, 1]
        # Koni sırasının sağındaki koşu koridoru, ilk kare koordinatlarında.
        if 655 < v < 1030 and -80 < u-500+1.2*(v-KAPI[1]) < 105:
            if np.hypot(u-KAPI[0], v-KAPI[1]) > 22:
                aday.append((float(u), float(v)))
    return max(aday, key=lambda p: p[1], default=None)


def temaslar(noktalar, tolerans=5, en_az=3):
    """En az üç ardışık karede sabit kalan tabanları birleştir."""
    sonuc = []
    i = 0
    while i < len(noktalar):
        p = noktalar[i]
        j = i+1
        if p is not None:
            while j < len(noktalar) and noktalar[j] is not None and math.dist(p, noktalar[j]) <= tolerans:
                j += 1
        if j-i >= en_az:
            x, y = np.median(noktalar[i:j], axis=0)
            sonuc.append(dict(ilk=i, son=j-1, orta=(i+j-1)/2, x=float(x), y=float(y)))
            i = j
        else:
            i += 1
    return sonuc


def sureler(dizi, fps, kapi=KAPI[1], donus=DONUS[1], zaman=None, mesafe=10):
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("Geçersiz FPS")
    destek = [r for r in dizi if abs(r["y"]-donus) <= .06*(donus-kapi)
              and r["son"]-r["ilk"]+1 >= max(3, round(.2*fps))]
    if len(destek) != 1:
        raise ValueError("Tek bir dönüş desteği bulunamadı.")
    d = destek[0]
    gecis = []
    for a, b in zip(dizi, dizi[1:]):
        u, v = a["y"]-kapi, b["y"]-kapi
        if u <= 0 < v or v <= 0 < u:
            fark = b["orta"]-a["orta"]
            if not 0 < fark <= .65*fps:
                raise ValueError("Kapı çevresinde yeterli temas yok.")
            gecis.append((a["orta"]-u*fark/(v-u), v > u))
    if len(gecis) != 2 or not gecis[0][1] or gecis[1][1]:
        raise ValueError("Gidiş ve dönüş geçişleri belirsiz.")
    bas, son = gecis[0][0], gecis[1][0]
    if not bas < d["ilk"] <= d["son"] < son:
        raise ValueError("Dönüş, geçişler arasında olmalı.")
    sonuc = zaman_ozeti((bas, d["orta"], son), fps, zaman, mesafe)
    sabit = ((d["son"]-d["ilk"]+1)/fps if zaman is None
             else zaman[d["son"]+1]-zaman[d["ilk"]])
    sonuc.update(destek_ilk=d["ilk"], destek_son=d["son"], sabit_taban_s=sabit)
    return sonuc


def zaman_ozeti(kareler, fps, zaman, mesafe):
    bas, orta, son = kareler
    if not 0 <= bas < orta < son or not math.isfinite(mesafe) or mesafe <= 0:
        raise ValueError("Sıralı üç geçiş ve pozitif toplam mesafe gerekli.")
    if zaman is None:
        a, b, c = (i/fps for i in kareler)
    else:
        if son > len(zaman)-1:
            raise ValueError("Geçiş video dışında.")
        a, b, c = map(float, np.interp(kareler, np.arange(len(zaman)), zaman))
    return dict(fps=fps, giris_kare=bas, donus_orta_kare=orta, cikis_kare=son,
                gidis_s=b-a, donus_s=c-b, toplam_s=c-a, nominal_mesafe_m=mesafe,
                ortalama_m_s=mesafe/(c-a))


def analiz_505(kaynak, hedef):
    with kaynak.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("505 kalibrasyonu bu videoya ait değil.")
    cap = cv2.VideoCapture(str(kaynak))
    noktalar, donusumler = [], {}
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        for i in range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))):
            ok, kare = cap.read()
            if not ok:
                raise ValueError(f"{i}. kare okunamadı.")
            gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
            if i == 0:
                ilk = gri
                maske = np.zeros_like(gri)
                maske[:450] = 255
            m, _ = kamera_donusumu(ilk, gri, maske)
            if m is None:
                noktalar.append(None)
                continue
            ters = cv2.invertAffineTransform(m)
            donusumler[i] = ters
            noktalar.append(taban(kare, ters))
        dizi = temaslar(noktalar)
        sonuc = sureler(dizi, fps)
        sonuc.update(destek_ayagi="sol", ayak_kaynagi="Bu kayda özel görsel inceleme",
                     yontem="Taban temasları arasında doğrusal geçiş tahmini")
        resimler = []
        for ad, anahtar, koni in [("Gidis", "giris_kare", KAPI), ("Destek", "donus_orta_kare", DONUS),
                                  ("Donus", "cikis_kare", KAPI)]:
            i = round(sonuc[anahtar])
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, kare = cap.read()
            if not ok or i not in donusumler:
                raise ValueError(f"{i}. kontrol karesi hazırlanamadı.")
            f = cv2.warpAffine(kare, donusumler[i], (720, 1280))
            x, y = koni
            cv2.line(f, (0, y), (719, y), (0, 190, 255), 2)
            if noktalar[i]:
                cv2.circle(f, tuple(map(round, noktalar[i])), 10, (0, 255, 0), 2)
            sol = max(0, x-140)
            parca = f[y-470:y+70, sol:sol+420]
            cv2.putText(parca, f"{ad} {i}", (12, 35), 0, .9, (0, 0, 0), 2)
            resimler.append(parca)
    finally:
        cap.release()
    hedef.mkdir(parents=True, exist_ok=True)
    csv_yaz(dizi, hedef/"temaslar.csv")
    csv_yaz([sonuc], hedef/"parkur.csv")
    ozet_yaz(sonuc, hedef/"ozet.json")
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg", np.hstack(resimler))[1].tobytes())
    return sonuc
