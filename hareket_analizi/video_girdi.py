"""Dosya ve HTTP analizleri için ortak kare ve zaman denetimi."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
from .ilerleme import bildir
from .inceleme import damgalar, degisken, incele
from .rapor import ozet_yaz


def zaman_dogrula(zaman, n, fps, onay=False):
    if zaman is None:
        return
    if (not isinstance(zaman, list) or len(zaman) != n or n < 2
            or not all(type(t) in (int, float) and 0 <= t < 1e12 for t in zaman)
            or any(a >= b for a, b in zip(zaman, zaman[1:]))):
        raise ValueError("Kare zamanları video ile aynı uzunlukta, artan saniye değerleri olmalı.")
    beklenen = (n-1)/fps
    verilen = zaman[-1]-zaman[0]
    if not onay and abs(verilen-beklenen) > max(.1, .1*beklenen):
        raise ValueError(f"Zaman dosyası {verilen:.2f} sn, video yaklaşık {beklenen:.2f} sn. "
                         "Dosyayı kontrol edin. Yalnızca aynı kayda aitse zaman farkını onaylayın.")


def donustur(cap, hedef, fps):
    """Karelere atlanamayan tarayıcı kayıtlarını sırayla oku."""
    yazar = None
    zaman = []
    try:
        while True:
            ok, kare = cap.read()
            if not ok:
                break
            if yazar is None:
                h,w = kare.shape[:2]
                yazar = cv2.VideoWriter(str(hedef), cv2.VideoWriter_fourcc(*"FFV1"), fps, (w,h))
                if not yazar.isOpened():
                    raise ValueError("Geçici video yazılamadı.")
            if kare.shape[:2] != (h,w):
                raise ValueError("Video boyutu kayıt sırasında değişiyor.")
            zaman.append(cap.get(cv2.CAP_PROP_POS_MSEC)/1000)
            yazar.write(kare)
    finally:
        if yazar is not None:
            yazar.release()
    if len(zaman) < 2:
        raise ValueError("Video okunamadı veya çok kısa.")
    return zaman


def calistir(analiz, video, hedef, args, zaman=None):
    video = Path(video)
    with TemporaryDirectory() as tmp:
        cap = cv2.VideoCapture(str(video))
        kaynak = video
        try:
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            if not cap.isOpened() or not math.isfinite(fps) or fps <= 0:
                raise ValueError("Video açılamadı veya kare hızı okunamadı.")
            harici = zaman is not None
            pts = None
            if n <= 0 or video.suffix.lower() == ".webm":
                kaynak = Path(tmp)/"kareler.avi"
                pts = donustur(cap, kaynak, fps)
                n = len(pts)
                if all(math.isfinite(t) for t in pts) and all(a < b for a,b in zip(pts,pts[1:])):
                    fps = (n-1)/(pts[-1]-pts[0])
                else:
                    pts = None
            else:
                pts = damgalar(video, n)
            if n < 2:
                raise ValueError("Video çok kısa.")
            if pts is not None:
                pts = [x-pts[0] for x in pts]
                fps = (n-1)/pts[-1]
                if getattr(args,"pist",None) and degisken(pts):
                    raise ValueError("Pist seçimi için sabit FPS gerekli. Değişken kare aralığı algılandı.")
            zaman_dogrula(zaman, n, fps, getattr(args, "zaman_onay", False))
        finally:
            cap.release()
        args.video_adi = video.name
        t = pts if pts is not None else [i/fps for i in range(n)]
        ad = ("Harici kare zamanları" if harici else "sabit FPS varsayımı" if pts is None
              else "Video zamanları · değişken FPS" if degisken(t) else "Video zamanları · sabit FPS")
        rapor = analiz(kaynak, hedef, args, zaman if harici else pts)
        if getattr(args, "iskelet", False) and not hasattr(args,"eklemler"):
            from .poz_izle import pozlar
            poz_cap = cv2.VideoCapture(str(kaynak))
            try:
                pozlar(poz_cap,n,fps,args=args)
            except (ImportError, OSError, RuntimeError, AttributeError, cv2.error):
                args.eklemler = {}
            finally:
                poz_cap.release()
        bildir("Kalite ve zaman kontrolü")
        incele(kaynak, hedef, args, rapor, t, ad)
        ozet_yaz(rapor, hedef/"ozet.json")
        return rapor
