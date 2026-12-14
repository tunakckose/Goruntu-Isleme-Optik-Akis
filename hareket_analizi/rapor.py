"""Çıktı yazıcıları: panel çizimi, CSV, grafik ve JSON özet."""
import csv
import json
import math
from pathlib import Path

import cv2
import numpy as np


def panel_ciz(kare, roi, noktalar, vektorler, olcum, baslik, zaman, esik,
              maske=None, takip_durumu=None):
    goruntu = kare.copy()
    if maske is not None:
        renkli = goruntu.copy()
        renkli[maske > 0] = (255, 200, 0)
        goruntu = cv2.addWeighted(goruntu, .78, renkli, .22, 0)
    panel = cv2.copyMakeBorder(goruntu, 116, 0, 0, 0, cv2.BORDER_CONSTANT)
    x, y, w, h = roi
    if takip_durumu != "TAKIP KAYIP":
        cv2.rectangle(panel, (x, y+116), (x+w, y+h+116), (0, 220, 255), 2)
    # Farneback yoğun alanını sadece çizim sırasında seyrekleştir.
    adim = max(1, math.ceil(len(noktalar)/200))
    for p, v in zip(noktalar[::adim], vektorler[::adim]):
        if np.linalg.norm(v) < esik:
            continue
        bas = np.rint(p + [0, 116]).astype(int)
        son = np.rint(p + v*5 + [0, 116]).astype(int)
        cv2.arrowedLine(panel, tuple(bas), tuple(son), (70, 255, 100), 1, tipLength=0.3)
    hiz = olcum["medyan_hiz_px_s"]
    metin = f"Medyan akis: {hiz:.2f} px/s" if math.isfinite(hiz) else "Olcum yok"
    satirlar = [f"{baslik} | t={zaman:.2f} s", metin, olcum["yon"],
                f"N={olcum['n']} | {takip_durumu or 'Sabit alan'} | Q: durdur | Oklar: 5x"]
    for i, s in enumerate(satirlar):
        cv2.putText(panel, s, (10, 23+i*26), cv2.FONT_HERSHEY_SIMPLEX,
                    0.50, (245, 245, 245), 1, cv2.LINE_AA)
    return panel


def csv_yaz(satirlar, yol):
    """NaN değerleri boş bırakarak kayıtları UTF-8 BOM'lu CSV'ye yazar."""
    with Path(yol).open("w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        for r in satirlar:
            yazici.writerow({k: "" if isinstance(v, float) and not math.isfinite(v)
                             else v for k, v in r.items()})


def grafik_kaydet(satirlar, hedef, sporcu_takip=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = [r["zaman_s"] for r in satirlar]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), constrained_layout=True)
    grafikler = [("medyan_hiz_px_s", "Medyan yerel akış hızı", "piksel/s"),
                 ("dy_px_s", "Baskın düşey hız (+ aşağı)", "piksel/s"),
                 ("hareket_orani", "Eşiği aşan örneklerin oranı", "oran (0–1)"),
                 ("hesap_ms", "Algoritma süresi (çizim hariç)", "ms/kare çifti")]
    for ax, (alan, baslik, birim) in zip(axes.flat, grafikler):
        for yontem, ad in (("lk", "Lucas–Kanade"), ("farneback", "Farneback")):
            ax.plot(t, [r[f"{yontem}_{alan}"] for r in satirlar], label=ad,
                    linewidth=0.9, alpha=0.85)
        ax.set(title=baslik, xlabel="Video zamanı (s)", ylabel=birim)
        ax.grid(alpha=0.2)
        ax.legend(fontsize=8)
    fig.suptitle(("Optik akış karşılaştırması — takip edilen sporcu maskesi\n" if sporcu_takip else
                  "Optik akış karşılaştırması — aynı sabit analiz alanı\n") +
                 "Yöntemlerin örneklediği noktalar farklıdır; sonuçlar doğruluk puanı değildir.")
    fig.savefig(hedef, dpi=160)
    plt.close(fig)


def ozet_yaz(ozet, yol):
    Path(yol).write_text(json.dumps(ozet, ensure_ascii=False, indent=2, allow_nan=False),
                         encoding="utf-8")
