"""Koni taşımalı Spider kaydında beş turun video süreleri."""
import hashlib
import math
from statistics import median

import cv2

from .rapor import csv_yaz, ozet_yaz


SHA256 = "9657e81d1823856ac8c1c97d7bdc354ffdb087ec1dfd4082b8bc0f8fb49ed090"
# Renk (0 sarı, 1 kırmızı), hedefin x aralığı, taban y aralığı,
# merkezde ilk koniye göre yatay uzaklık. Değerler bu kayda özgüdür.
HEDEFLER = (
    (0, 10, 85, 800, 865, 0),
    (0, 440, 530, 850, 925, 40),
    (1, 580, 665, 720, 795, 62),
    (0, 640, 720, 665, 730, 86),
    (1, 365, 465, 665, 715, 109),
)


def nesneler(f, tam=False):
    ust, alt = (0, f.shape[0]) if tam else (560, 960)
    olcek = min(f.shape[:2])/720 if tam else 1
    hsv = cv2.cvtColor(f[ust:alt], cv2.COLOR_BGR2HSV)
    sari = cv2.inRange(hsv, (29, 95, 120), (45, 255, 255))
    kirmizi = cv2.inRange(hsv, (0, 130, 237), (7, 255, 255)) | cv2.inRange(hsv, (170, 130, 237), (179, 255, 255))
    sonuc = []
    for renk, maske in enumerate((sari, kirmizi)):
        for x, y, w, h, alan in cv2.connectedComponentsWithStats(maske)[2][1:]:
            if (alan >= max(20,100*olcek**2) and h >= 23*olcek and 6*olcek <= w <= 100*olcek
                    and (not tam or .1 <= w/h <= 1.05)):
                sonuc.append((renk, int(x+w//2), int(y+h+ust), int(h)))
    return sonuc


def ayak(kare):
    koyu = (kare[680:820, 150:340].max(axis=2) < 115).astype("uint8")
    return min((int(x+150) for x, y, w, h, alan in
                cv2.connectedComponentsWithStats(koyu)[2][1:]
                if alan > 150 and y+h > 60), default=None)


def cikis(ayaklar):
    if len(ayaklar) < 13 or None in ayaklar[:10]:
        raise ValueError("Başlangıç ayağı bulunamadı.")
    esik = median(ayaklar[:10])-12
    for i in range(10, len(ayaklar)-2):
        if all(x is not None and x < esik for x in ayaklar[i:i+3]):
            return i
    raise ValueError("Çıkış hareketi bulunamadı.")


def alis(iz, bas, hedef):
    renk, sol, sag, ust, alt, _ = hedef
    taban = [max((y for r, x, y, h in kare if r == renk and sol <= x <= sag
                  and ust <= y <= alt), default=None) for kare in iz]
    for i in range(bas+8, len(iz)-5):
        once = [y for y in taban[i-8:i] if y is not None]
        if len(once) < 6 or max(once)-min(once) > 8:
            continue
        esik = median(once)-6
        if all(y is None or y < esik for y in taban[i:i+6]):
            return i
    raise ValueError("Hedefte koni kaldırma anı bulunamadı.")


def merkez(kare, hedef):
    renk, *_, fark = hedef
    ilk = min(((x, y) for r, x, y, h in kare
               if r == 0 and 180 <= x <= 245 and 737 <= y <= 790 and h >= 55),
              default=None)
    if ilk is None:
        return None
    if fark == 0:
        return ilk
    return next(((x, y) for r, x, y, h in kare if r == renk and h >= 40
                 and abs(x-ilk[0]-fark) <= 10 and abs(y-ilk[1]) <= 10), None)


def birakma(iz, bas, hedef):
    for i in range(bas+1, len(iz)-5):
        seri = [merkez(kare, hedef) for kare in iz[i:i+6]]
        if None not in seri and all(max(v)-min(v) <= 6 for v in zip(*seri)):
            return i
    raise ValueError("Merkezde sabit koni bulunamadı.")


def hesapla(iz, bas, fps):
    if not math.isfinite(fps) or fps <= 0 or not 0 <= bas < len(iz):
        raise ValueError("Geçersiz FPS veya başlangıç.")
    turlar = []
    onceki = bas
    for no, hedef in enumerate(HEDEFLER, 1):
        al = alis(iz, onceki, hedef)
        son = birakma(iz, al, hedef)
        turlar.append(dict(tur=no, renk="kırmızı" if hedef[0] else "sarı",
                           bas_kare=onceki, alis_kare=al, merkez_kare=son,
                           alisa_kadar_s=(al-onceki)/fps, tasima_s=(son-al)/fps,
                           tur_s=(son-onceki)/fps))
        onceki = son
    return dict(fps=fps, bas_kare=bas, bitis_kare=onceki, toplam_s=(onceki-bas)/fps,
                turlar=turlar, yontem="İlk ayak hareketinden son koninin merkezde sabitlenmesine")


def kontrol(cap, iz, turlar):
    satirlar = []
    for tur, hedef in zip(turlar, HEDEFLER):
        parcalar = []
        for alan, ad in (("alis_kare", "Alis"), ("merkez_kare", "Merkez")):
            i = tur[alan]
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, f = cap.read()
            if not ok or int(cap.get(cv2.CAP_PROP_POS_FRAMES)) != i+1:
                raise ValueError(f"{i}. kontrol karesi okunamadı.")
            if alan == "alis_kare":
                _, sol, sag, ust, alt, _ = hedef
                x, y = (sol+sag)//2, (ust+alt)//2
                cv2.rectangle(f, (sol, ust-90), (sag, alt), (0, 255, 0), 2)
            else:
                x, y = merkez(iz[i], hedef)
                cv2.circle(f, (x, y), 15, (0, 255, 0), 2)
            sol = min(300, max(0, x-210))
            parca = f[y-275:y+55, sol:sol+420].copy()
            parca[:36] = 30
            cv2.putText(parca, f"{tur['tur']}  {ad} | {i}", (10, 26), 0, .7, (255, 255, 255), 2)
            parcalar.append(parca)
        satirlar.append(cv2.hconcat(parcalar))
    return cv2.vconcat(satirlar)


def analiz_spider(kaynak, hedef):
    with kaynak.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Spider kalibrasyonu bu videoya ait değil.")
    cap = cv2.VideoCapture(str(kaynak))
    iz, ayaklar = [], []
    try:
        for i in range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))):
            ok, kare = cap.read()
            if not ok:
                raise ValueError(f"{i}. kare okunamadı.")
            iz.append(nesneler(kare))
            ayaklar.append(ayak(kare))
        sonuc = hesapla(iz, cikis(ayaklar), cap.get(cv2.CAP_PROP_FPS))
        tablo = kontrol(cap, iz, sonuc["turlar"])
    finally:
        cap.release()
    hedef.mkdir(parents=True, exist_ok=True)
    csv_yaz(sonuc["turlar"], hedef/"turlar.csv")
    ozet_yaz(sonuc, hedef/"ozet.json")
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg", tablo)[1].tobytes())
    return sonuc
