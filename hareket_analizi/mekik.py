"""Kayıttaki 5 + 5 + 10 + 10 m mekik uyarlamasının süre tahmini."""
import hashlib
import math

import cv2
import numpy as np

from .rapor import csv_yaz, ozet_yaz
from .sporcu import kamera_donusumu


SHA256 = "89406cc657d4831e4a887df729a14194ba80eb8b3d9a17747da153c4cf24b319"
# İlk karedeki koni tabanları ve başlangıçtaki arka ayakkabı.
BAS, ORTA, UZAK = (618, 587), (518, 660), (50, 1006)
ARKA = (659, 583)
ROTA = (BAS, ORTA, BAS, UZAK, BAS)


def tabanlar(kare, ters):
    koyu = (kare[510:1180].max(axis=2) < 125).astype(np.uint8)
    adaylar = []
    for x, y, w, h, alan in cv2.connectedComponentsWithStats(koyu)[2][1:]:
        if w < 9 or alan <= 35:
            continue
        u, v = ters @ [x+w/2, 510+y+h-1, 1]
        # Koni sırasının sağındaki koşu koridoru perspektifle genişler.
        uzaklik = u-BAS[0]+1.32*(v-BAS[1])
        if 550 < v < 1120 and u > 105 and 10 < uzaklik < (300 if v > 1000 else 220):
            adaylar.append((float(u), float(v)))
    return sorted(adaylar, key=lambda p: -p[1])


def diziler(kosullar, en_az):
    bas = None
    for i, uygun in enumerate([*kosullar, False]):
        if uygun:
            if bas is None:
                bas = i
        elif bas is not None:
            if i-bas >= en_az:
                yield bas, i-1
            bas = None


def olaylar(iz):
    # Başlangıçta arka ayakkabının sola doğru kalıcı hareketi.
    hareket = []
    for adaylar in iz:
        p = min(adaylar, key=lambda q: math.dist(q, ARKA), default=None)
        hareket.append(p is not None and 4 < ARKA[0]-p[0] < 25 and abs(p[1]-ARKA[1]) < 15)
    cikis = next(diziler(hareket, 3), None)
    if cikis is None:
        raise ValueError("Çıkış hareketi bulunamadı.")
    bas = cikis[0]
    if bas < 5 or not all(any(math.dist(p, ARKA) <= 5 for p in a) for a in iz[bas-5:bas]):
        raise ValueError("Çıkış öncesi sabit ayak doğrulanamadı.")

    # En aşağıdaki tabanın koni hizasında uzun süre kalması dönüşe adaydır.
    # Hızlı ara geçişler ve başlangıçta beklenen süre dışarıda kalır.
    def bolge(alt, ust, uzunluk):
        return list(diziler([bool(a) and alt <= a[0][1] <= ust for a in iz], uzunluk))

    orta = bolge(ORTA[1]-5, ORTA[1]+10, 10)
    uzak = bolge(UZAK[1]-16, UZAK[1]+94, 10)
    if len(orta) != 1 or len(uzak) != 1 or not bas < orta[0][0] < uzak[0][0]:
        raise ValueError("Orta ve uzak koni dönüşleri belirsiz.")
    geri = [(a, b) for a, b in bolge(BAS[1]-7, BAS[1]+9, 10)
            if orta[0][1] < a and b < uzak[0][0]]
    son = next((a for a, _ in bolge(550, BAS[1]+1.5, 3) if a > uzak[0][1]), None)
    if len(geri) != 1 or son is None:
        raise ValueError("Başlangıç konisindeki dönüş veya bitiş bulunamadı.")
    return [(bas, bas), orta[0], geri[0], uzak[0], (son, son)]


def hesapla(araliklar, fps):
    if not math.isfinite(fps) or fps <= 0 or len(araliklar) != 5:
        raise ValueError("Beş olay ve pozitif FPS gerekli.")
    kareler = []
    for i, (a, b) in enumerate(araliklar):
        if not 0 <= a <= b or (i and a <= araliklar[i-1][1]):
            raise ValueError("Olaylar sıralı ve ayrık olmalı.")
        kareler.append((a+b)/2)
    bolumler = []
    for i, metre in enumerate((5, 5, 10, 10)):
        sure = (kareler[i+1]-kareler[i])/fps
        bolumler.append(dict(bolum=i+1, bas_kare=kareler[i], son_kare=kareler[i+1],
                             mesafe_m=metre, sure_s=sure, ortalama_m_s=metre/sure))
    toplam = (kareler[-1]-kareler[0])/fps
    return dict(fps=fps, olay_kareleri=kareler, donus_araliklari=araliklar[1:4],
                bolumler=bolumler, toplam_s=toplam, nominal_mesafe_m=30,
                ortalama_m_s=30/toplam, yontem="Koni bölgelerinde kalışın orta karesi")


def analiz_mekik(kaynak, hedef):
    with kaynak.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Mekik kalibrasyonu bu videoya ait değil.")
    cap = cv2.VideoCapture(str(kaynak))
    iz, matrisler = [], []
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
                maske[:380] = 255
            m, _ = kamera_donusumu(ilk, gri, maske)
            ters = cv2.invertAffineTransform(m) if m is not None else None
            matrisler.append(ters)
            iz.append(tabanlar(kare, ters) if ters is not None else [])
        sonuc = hesapla(olaylar(iz), fps)
        resimler = []
        for j, (konum, (x, y)) in enumerate(zip(sonuc["olay_kareleri"], ROTA)):
            i = round(konum)
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, kare = cap.read()
            if not ok or int(cap.get(cv2.CAP_PROP_POS_FRAMES)) != i+1:
                raise ValueError(f"{i}. kontrol karesi okunamadı.")
            f = cv2.warpAffine(kare, matrisler[i], (720, 1280))
            cv2.line(f, (0, y), (719, y), (0, 190, 255), 2)
            p = min(iz[i], key=lambda q: math.dist(q, ARKA)) if j == 0 else iz[i][0]
            cv2.circle(f, tuple(map(round, p)), 9, (0, 255, 0), 2)
            sol = min(400, max(0, x-100))
            parca = f[y-320:y+120, sol:sol+320].copy()
            etiket = ("Start", "Donus 1", "Donus 2", "Donus 3", "Bitis")[j]
            parca[:40] = 30
            cv2.putText(parca, f"{etiket} | {i}", (10, 28), 0, .75, (255, 255, 255), 2)
            resimler.append(parca)
    finally:
        cap.release()
    hedef.mkdir(parents=True, exist_ok=True)
    csv_yaz(sonuc["bolumler"], hedef/"bolumler.csv")
    ozet_yaz(sonuc, hedef/"ozet.json")
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg", np.hstack(resimler))[1].tobytes())
    return sonuc
