"""Üç eşit aralıklı koni ve elle işaretlenmiş taban temaslarından hız tahmini."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from tempfile import mkdtemp

import cv2
import numpy as np

from hareket_analizi.rapor import csv_yaz, ozet_yaz
from hareket_analizi.sporcu import kamera_donusumu

KOK = Path(__file__).resolve().parent


class Parkur:
    def __init__(self, koniler, aralik, egim):
        p = np.asarray(koniler, dtype=float)
        if (p.shape != (3, 2) or not np.isfinite(p).all()
                or not math.isfinite(aralik) or aralik <= 0 or not math.isfinite(egim)):
            raise ValueError("Üç koni, pozitif metre aralığı ve sonlu eğim gerekli.")
        self.normal = np.array([-egim, 1.]) / math.hypot(1, egim)
        a, b, c = p @ self.normal
        if (b-a)*(c-b) <= 0 or min(abs(b-a), abs(c-b)) < 5:
            raise ValueError("Koniler sıralı ve izdüşümleri yeterince ayrık olmalı.")
        dx, dy = p[2]-p[0]
        if abs((p[1]-p[0]) @ [-dy, dx]) > 5*math.hypot(dx, dy):
            raise ValueError("Koni tabanları aynı doğru üzerinde olmalı.")
        self.ilk, self.uzunluk = a, c-a
        self.oran = (c-b)/(b-a)
        self.metre = 2*aralik

    def konum(self, nokta):
        # Projektif dönüşüm 0, orta koni ve son koniyi 0, L/2, L'ye taşır.
        u = (self.normal @ nokta - self.ilk)/self.uzunluk
        if not 0 <= u <= 1:
            return None
        return float(self.metre*self.oran*u/(1-u+self.oran*u))


def olcumler(temaslar, fps):
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("Geçersiz FPS")
    satirlar = []
    for i, s, n in temaslar:
        hiz = None
        if satirlar:
            onceki = satirlar[-1]
            fark = i-onceki["kare"]
            if fark <= 0:
                raise ValueError("Temas kareleri artan sırada olmalı.")
            if s is not None and onceki["konum_m"] is not None:
                hiz = abs(s-onceki["konum_m"])*fps/fark
        durum = "kamera_yetersiz" if n is None else "aralik_disi" if s is None else "ok"
        satirlar.append(dict(kare=i, zaman_s=i/fps, konum_m=s,
                             aralik_hizi_m_s=hiz, kamera_destek=n, durum=durum))
    return satirlar


def hiz_grafigi(satirlar, yol):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(9, 4), layout="constrained")
    ax = fig.subplots()
    ax.set(title="Sprint • Temaslar arası ortalama hız tahmini",
           xlabel="Video zamanı (s)", ylabel="Hız (m/s)")
    ax.grid(axis="y", alpha=.2)
    for onceki, r in zip(satirlar, satirlar[1:]):
        hiz = r["aralik_hizi_m_s"]
        if hiz is None:
            continue
        bas, son = onceki["zaman_s"], r["zaman_s"]
        ax.hlines(hiz, bas, son, color="#087f79", linewidth=4)
        ax.annotate(f"{hiz:.2f}", ((bas+son)/2, hiz), xytext=(0, 7),
                    textcoords="offset points", ha="center")
    ax.set_xlim(satirlar[0]["zaman_s"], satirlar[-1]["zaman_s"])
    ax.set_ylim(0, max([1]+[r["aralik_hizi_m_s"] or 0 for r in satirlar])*1.18)
    fig.savefig(yol, dpi=140)


def analiz(ayar, otomatik=False):
    yol = KOK / ayar["video"]
    with yol.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != ayar["sha256"]:
            raise ValueError("Kalibrasyon bu video dosyasına ait değil.")
    parkurlar = [Parkur(ayar["koni_tabanlari"], ayar["aralik_m"], ayar["enine_egim"]+fark)
                 for fark in (0, -.1, .1)]
    cap = cv2.VideoCapture(str(yol))
    seriler = [[] for _ in parkurlar]
    ornekler = []
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        ok, ilk = cap.read()
        if not ok:
            raise ValueError("İlk kare okunamadı.")
        gri = cv2.cvtColor(ilk, cv2.COLOR_BGR2GRAY)
        h, w = gri.shape
        maske = np.zeros_like(gri)
        maske[:ayar["sabit_arka_plan_alt_y"]] = 255
        if otomatik:
            from hareket_analizi.temas import otomatik_temaslar
            temaslar = otomatik_temaslar(cap, ilk, ayar["sporcu_kutusu"],
                                         ayar["koni_tabanlari"], fps)
        else:
            temaslar = ayar["temaslar"]
        for i, x, y in temaslar:
            if not (isinstance(i, int) and i >= 0 and 0 <= x < w and 0 <= y < h):
                raise ValueError("Geçersiz temas karesi veya koordinatı.")
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, kare = cap.read()
            if not ok or int(cap.get(cv2.CAP_PROP_POS_FRAMES)) != i+1:
                raise ValueError(f"{i}. kare okunamadı.")
            M, n = kamera_donusumu(gri, cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY), maske)
            nokta = None
            if M is not None:
                nokta = cv2.invertAffineTransform(M) @ [x, y, 1]
                for a, b in ayar["koni_tabanlari"]:
                    merkez = tuple(np.rint(M @ [a, b, 1]).astype(int))
                    cv2.circle(kare, merkez, 9, (0, 255, 0), 2)
            for parkur, seri in zip(parkurlar, seriler):
                seri.append((i, None, None) if nokta is None else (i, parkur.konum(nokta), n))
            cv2.circle(kare, (x, y), 8, (0, 0, 255), 2)
            cv2.putText(kare, str(i), (10, h//3+32), 0, 1, (0, 0, 255), 2)
            ornekler.append(kare[h//3:3*h//4])
    finally:
        cap.release()
    satirlar, eksi, arti = [olcumler(seri, fps) for seri in seriler]
    for r, a, b, (_, x, y) in zip(satirlar, eksi, arti, temaslar):
        r.update(taban_x=x, taban_y=y)
        r["egim_eksi_0_1_hiz_m_s"] = a["aralik_hizi_m_s"]
        r["egim_arti_0_1_hiz_m_s"] = b["aralik_hizi_m_s"]
    if len(satirlar) < 2:
        raise ValueError("En az iki temas gerekli.")
    kok = KOK / "sonuclar/sporcu_gelistirme"
    kok.mkdir(parents=True, exist_ok=True)
    hedef = Path(mkdtemp(prefix="sprint_hiz_", dir=kok))
    csv_yaz(satirlar, hedef/"temaslar.csv")
    hiz_grafigi(satirlar, hedef/"hiz.png")
    ozet_yaz(dict(fps=fps, kalibrasyon=dict(ayar, temaslar=temaslar), olcumler=satirlar,
                  temas_kaynagi="otomatik" if otomatik else "elle",
                  yontem="Temaslar arasında tek eksenli ortalama hız tahmini"),
             hedef/"ozet.json")
    if len(ornekler) % 2:
        ornekler.append(np.zeros_like(ornekler[0]))
    tablo = np.vstack([np.hstack(ornekler[j:j+2]) for j in range(0, len(ornekler), 2)])
    (hedef/"kontrol.jpg").write_bytes(cv2.imencode(".jpg", tablo)[1].tobytes())
    return hedef


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ayar", type=Path, default=KOK/"sprint_kalibrasyon.json")
    p.add_argument("--otomatik", action="store_true", help="Temasları takip kutusunda bul")
    args = p.parse_args()
    print(analiz(json.loads(args.ayar.read_text(encoding="utf-8-sig")), args.otomatik))
