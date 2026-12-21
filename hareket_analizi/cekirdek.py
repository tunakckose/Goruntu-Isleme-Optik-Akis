"""Ortak çekirdek: video kaynağı, ROI yönetimi, optik akış ve özetleme.

Spor ve güvenlik modlarının paylaştığı altyapı burada yaşar.
"""
from pathlib import Path
import math

import cv2
import numpy as np

# Paket bir alt klasörde olduğu için proje kökü bir üst dizindir.
KOK = Path(__file__).resolve().parent.parent
YONTEMLER = ("lk", "farneback")
ALANLAR = ("n", "dx_px_s", "dy_px_s", "medyan_hiz_px_s",
           "baskin_hiz_px_s", "hareket_orani", "tutarlilik", "yon", "hesap_ms")


def kaynak_ac(kaynak):
    """Dosya yolu veya kamera indeksinden VideoCapture açar."""
    if isinstance(kaynak, int):
        return cv2.VideoCapture(kaynak)
    return cv2.VideoCapture(str(kaynak))


def video_sec():
    klasorler = [p for p in (KOK / "videolar", KOK / "Videolar") if p.is_dir()]
    dosyalar = sorted({p.resolve() for k in klasorler for p in k.iterdir()
                       if p.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv"}},
                      key=lambda p: p.name.casefold())
    if not dosyalar:
        raise ValueError("Video yok. --kaynak ile dosya yolunu belirtin.")
    for i, p in enumerate(dosyalar, 1):
        print(f"{i} - {p.name}")
    while True:
        cevap = input("Video numarası (Q: çıkış): ").strip()
        if cevap.lower() == "q":
            raise SystemExit(0)
        if cevap.isdigit() and 1 <= int(cevap) <= len(dosyalar):
            return dosyalar[int(cevap) - 1]
        print("Listeden geçerli bir numara yazın.")


def roi_dogrula(roi, sekil):
    x, y, w, h = map(int, roi)
    H, W = sekil[:2]
    if x < 0 or y < 0 or w < 8 or h < 8 or x + w > W or y + h > H:
        raise ValueError(f"ROI görüntü sınırlarında ve en az 8x8 olmalı. Video: {W}x{H}")
    return x, y, w, h


def roi_sec(kare):
    # Yalnız seçim önizlemesi küçültülür; analiz orijinal çözünürlüktedir.
    oran = min(1.0, 960 / kare.shape[0], 1200 / kare.shape[1])
    onizleme = cv2.resize(kare, None, fx=oran, fy=oran)
    ad = "Govdeyi secin | ENTER: onay | C: iptal"
    secim = cv2.selectROI(ad, onizleme, False, False)
    cv2.destroyWindow(ad)
    roi = tuple(int(round(v / oran)) for v in secim)
    return roi_dogrula(roi, kare.shape)


def lucas_kanade(onceki, simdiki, roi, onplan_maskesi=None):
    x, y, w, h = roi
    maske = np.zeros_like(onceki)
    maske[y:y+h, x:x+w] = 255
    if onplan_maskesi is not None:
        maske = cv2.bitwise_and(maske, onplan_maskesi)
    p0 = cv2.goodFeaturesToTrack(onceki, mask=maske, maxCorners=250,
                                qualityLevel=0.01, minDistance=5, blockSize=7)
    bos = np.empty((0, 2), dtype=np.float32)
    if p0 is None:
        return bos, bos
    ayar = dict(winSize=(21, 21), maxLevel=3,
                criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    p1, st1, _ = cv2.calcOpticalFlowPyrLK(onceki, simdiki, p0, None, **ayar)
    if p1 is None or st1 is None:
        return bos, bos
    # İleri-geri tutarlılık: hatalı eşleşmeleri ele.
    pgeri, st2, _ = cv2.calcOpticalFlowPyrLK(simdiki, onceki, p1, None, **ayar)
    if pgeri is None or st2 is None:
        return bos, bos
    a, b, geri = p0.reshape(-1, 2), p1.reshape(-1, 2), pgeri.reshape(-1, 2)
    H, W = onceki.shape
    uygun = ((st1.ravel() == 1) & (st2.ravel() == 1)
             & np.isfinite(b).all(axis=1) & np.isfinite(geri).all(axis=1)
             & (np.linalg.norm(geri-a, axis=1) < 0.75)
             & (b[:, 0] >= 0) & (b[:, 0] < W)
             & (b[:, 1] >= 0) & (b[:, 1] < H))
    return a[uygun], (b-a)[uygun]


def farneback(onceki, simdiki, roi):
    # Akış tam karede hesaplanır, ölçüm aynı sabit ROI'den alınır.
    akis = cv2.calcOpticalFlowFarneback(onceki, simdiki, None,
                                       0.5, 3, 21, 3, 5, 1.2, 0)
    x, y, w, h = roi
    yy, xx = np.mgrid[y:y+h, x:x+w]
    p = np.column_stack((xx.ravel(), yy.ravel())).astype(np.float32)
    v = akis[y:y+h, x:x+w].reshape(-1, 2)
    uygun = np.isfinite(v).all(axis=1)
    return p[uygun], v[uygun]


def ozetle(vektorler, fps, esik):
    # Veri yokluğu sıfır hız olarak gösterilmez.
    bos = {k: float("nan") for k in ALANLAR}
    bos.update(n=len(vektorler), yon="OLCUM YOK")
    if len(vektorler) < 5:
        return bos
    buyukluk = np.linalg.norm(vektorler, axis=1)
    dx, dy = np.median(vektorler, axis=0)
    baskin = float(np.hypot(dx, dy))
    tutarlilik = float(np.clip(np.linalg.norm(np.sum(vektorler, axis=0)) /
                               (np.sum(buyukluk) + 1e-12), 0, 1))
    medyan = float(np.median(buyukluk))
    if medyan < esik:
        yon = "BELIRGIN HAREKET YOK"
    elif baskin < esik or tutarlilik < 0.3:
        yon = "KARISIK YON"
    else:
        aci = math.degrees(math.atan2(-dy, dx)) % 360
        yon = ("SAG", "SAG-YUKARI", "YUKARI", "SOL-YUKARI", "SOL",
               "SOL-ASAGI", "ASAGI", "SAG-ASAGI")[int((aci+22.5)//45) % 8]
    return dict(n=len(vektorler), dx_px_s=float(dx*fps), dy_px_s=float(dy*fps),
                medyan_hiz_px_s=medyan*fps, baskin_hiz_px_s=baskin*fps,
                hareket_orani=float(np.mean(buyukluk >= esik)),
                tutarlilik=tutarlilik, yon=yon, hesap_ms=float("nan"))
