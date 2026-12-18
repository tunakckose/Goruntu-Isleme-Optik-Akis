"""Yerel kameradan kayıt ve kare başına geçen gerçek süre."""
import time

import cv2

from .rapor import ozet_yaz


def kaydet(yol, kamera, saniye=None):
    cap = cv2.VideoCapture(kamera)
    yazici = None
    zamanlar = []
    pencere = "Sprint | Bosluk: bitir | Esc: iptal"
    try:
        if not cap.isOpened():
            raise ValueError("Kamera açılamadı. Kamera numarasını ve erişim iznini kontrol edin.")
        while True:
            ok, kare = cap.read()
            an = time.monotonic()
            if not ok:
                raise ValueError("Kamera akışı kesildi.")
            if yazici is None:
                h, w = kare.shape[:2]
                fps = cap.get(cv2.CAP_PROP_FPS)
                yazici = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"mp4v"),
                                         fps if 1 <= fps <= 240 else 30, (w, h))
                if not yazici.isOpened():
                    raise ValueError("MP4 yazıcısı açılamadı.")
                ilk = an
            if kare.shape[:2] != (h, w):
                raise ValueError("Kamera boyutu kayıt sırasında değişti.")
            yazici.write(kare)
            zamanlar.append(an-ilk)
            if saniye is not None:
                if an-ilk >= saniye:
                    break
            else:
                cv2.imshow(pencere, kare)
                tus = cv2.waitKey(1) & 255
                if tus == 27 or cv2.getWindowProperty(pencere, cv2.WND_PROP_VISIBLE) < 1:
                    raise ValueError("Kayıt durduruldu. Yerel dosya korundu, analiz yapılmadı.")
                if tus == 32:
                    break
    finally:
        cap.release()
        if yazici is not None:
            yazici.release()
        if saniye is None:
            cv2.destroyAllWindows()
    ozet_yaz(zamanlar, yol.with_suffix(".zaman.json"))
    return zamanlar
