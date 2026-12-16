"""Saha videolarında yalnızca SporcuTakibi bileşeninin sürekliliğini ölç."""
import argparse
import json
from datetime import datetime
from pathlib import Path
from tempfile import mkdtemp

import cv2
import numpy as np

from hareket_analizi.sporcu import SporcuTakibi
from saha_testlerini_calistir import KOK, json_oku


KUTULAR = {
    "sprint10": (624, 498, 60, 144),
    "505": (578, 514, 46, 112),
    "mekik": (622, 428, 64, 164),
    "spider": (210, 418, 108, 340),
}


# Orijinal videolarda görsel olarak seçilen yaklaşık gövde noktaları.
# Kareler sıfır tabanlıdır. Başlangıç karesi değerlendirmeye katılmaz.
KONTROLLER = {
    "sprint10": {43: (642, 564), 86: (531, 584), 115: (165, 605)},
    "505": {128: (354, 596), 193: (480, 563), 236: (585, 566)},
    "mekik": {141: (654, 497), 282: (372, 557), 352: (651, 494)},
    "spider": {130: (414, 620), 304: (594, 548), 479: (324, 542)},
}


def govde_kontrolleri(ad, kutular):
    sonuc = {}
    for i, (px, py) in KONTROLLER[ad].items():
        kutu = kutular[i] if i < len(kutular) else None
        if kutu is None:
            sonuc[i] = False
        else:
            x, y, w, h = kutu
            sonuc[i] = x <= px < x+w and y <= py < y+h
    return sonuc


def ince(video, hedef):
    ad = video["id"]
    kaynak = KOK / "Videolar" / video["orijinal_ad"]
    if not kaynak.is_file():
        kaynak = kaynak.with_name(video["dosya"])
    cv2.setRNGSeed(42)
    cap = cv2.VideoCapture(str(kaynak))
    kutular, ornekler = [], []
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if n < 12:
            raise ValueError(f"Video açılamadı veya çok kısa: {kaynak}")
        secim = set(np.linspace(0, n-1, 12, dtype=int))
        for i in range(n):
            ok, kare = cap.read()
            if not ok or kare.shape[:2] != (1280, 720):
                raise ValueError(f"{ad} kare {i} okunamadı veya boyutu yanlış")
            if i == 0:
                takip = SporcuTakibi(kare, KUTULAR[ad])
            if i == 0 or takip.adim(kare):
                x, y, w, h = map(int, takip.kutu)
                kutular.append([x, y, w, h])
                cv2.rectangle(kare, (x, y), (x+w, y+h), (0, 255, 0), 5)
            else:
                kutular.append(None)
            if i in secim:
                resim = cv2.resize(kare, (270, 480))
                cv2.putText(resim, str(i), (4, 25), 0, .7, (0, 0, 255), 2)
                ornekler.append(resim)
    finally:
        cap.release()
    tablo = np.vstack([np.hstack(ornekler[j:j+4]) for j in (0, 4, 8)])
    (hedef / f"{ad}.jpg").write_bytes(cv2.imencode(".jpg", tablo)[1].tobytes())
    sayi = n-1-kutular.count(None)
    kontrol = govde_kontrolleri(ad, kutular)
    veri = dict(kare_cifti=n-1, takip=sayi, govde_kontrolleri=kontrol,
                ilk_kayip=kutular.index(None)
                if None in kutular else None, kutular=kutular)
    (hedef / f"{ad}.json").write_text(json.dumps(veri), encoding="utf-8")
    print(f"{ad}  {sayi}/{n-1}  %{100*sayi/(n-1):.1f}  "
          f"Gövde kutuda {sum(kontrol.values())}/{len(kontrol)}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sec", nargs="+", choices=list(KUTULAR), default=list(KUTULAR))
    args = parser.parse_args()
    cv2.setNumThreads(2)
    kok = KOK / "sonuclar/sporcu_gelistirme"
    kok.mkdir(parents=True, exist_ok=True)
    hedef = Path(mkdtemp(prefix=datetime.now().strftime("%Y%m%d_%H%M%S_"), dir=kok))
    print(hedef, flush=True)
    for video in json_oku(KOK / "saha_testleri.json")["videolar"]:
        if video["id"] in args.sec:
            ince(video, hedef)
