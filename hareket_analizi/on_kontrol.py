"""Yüklemede kısa ön kontrol ve analizde kullanılan teknik kalite işaretleri."""
import math

import cv2

from .inceleme import damgalar, degisken, kalite, durum
from .pist import kamera_kontrol
from .dubalar import ciftler, yon_sec
from .yeni_sprint import koniler
from .yeni_505 import koniler_505
from .salon import DOSYALAR, isaretler
from .yeni_spider import ilk_hedefler


def on_kontrol(yol, test):
    cap = cv2.VideoCapture(str(yol))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        ok, ilk = cap.read()
        if not ok or not math.isfinite(fps) or fps<=0:
            raise ValueError("Video veya FPS okunamadı.")
        if n<=0 or yol.suffix.lower()==".webm":
            t = [cap.get(cv2.CAP_PROP_POS_MSEC)/1000]
            while cap.grab():
                t.append(cap.get(cv2.CAP_PROP_POS_MSEC)/1000)
            n = len(t)
            if not all(math.isfinite(x) for x in t) or any(b<=a for a,b in zip(t,t[1:])):
                t = None
            else:
                t = [x-t[0] for x in t]
                if n>1:
                    fps = (n-1)/t[-1]
        else:
            t = damgalar(yol,n)
        if n<2:
            raise ValueError("Video çok kısa.")
        h,w = ilk.shape[:2]
        uyari = kalite(cap,ilk,n,fps)
        if t is None:
            uyari.append("Kare zamanları okunamadı. Sabit FPS varsayılıyor.")
        vfr = bool(t and degisken(t))
        if vfr and test == "sprint":
            uyari.append("Değişken kare aralığı algılandı. Pist kalibrasyonu sabit FPS gerektirir.")
        try:
            kamera = "Sabit" if kamera_kontrol(cap,ilk,n,None) else "Belirsiz"
        except (ValueError,cv2.error):
            kamera = "Hareket veya eşleşme sorunu"
        if kamera!="Sabit":
            uyari.append("Kamera sabitliğini arka plandaki işaretlerden kontrol edin.")
        try:
            if test=="serbest":
                noktalar = []
            elif test in DOSYALAR:
                noktalar = isaretler(ilk, test)
            elif test=="505":
                noktalar = koniler_505(ilk)
            elif test=="spider":
                noktalar = [(x,y) for _,x,y,_ in ilk_hedefler(cap, fps)]
            else:
                oran = max(1.,min(2.,720/min(h,w),1280/max(h,w))) if test=="sprint" else 1.
                noktalar = [[round(x/oran),round(y/oran)] for x,y in
                            koniler(cv2.resize(ilk,None,fx=oran,fy=oran) if oran>1 else ilk)]
        except ValueError:
            noktalar = []
        beklenen = {"serbest":0,"505":2,"spider":5,"cmj":0,"kombine":4,"lateral":4}.get(test,3)
        cift = ciftler(ilk) if test=="sprint" and not vfr else []
        if cift:
            cap.set(cv2.CAP_PROP_POS_FRAMES,n-1)
            cift = yon_sec(cift,ilk,cap.read()[1])
        mod = ("koni" if len(noktalar)==5 else "yon") if test=="spider" else None
        return dict(spider_mod=mod,dubalar=cift,w=w,h=h,fps=fps,t=t or [i/fps for i in range(n)],degisken=vfr,
                    kamera=kamera,uyarilar=uyari,koniler=noktalar,beklenen=beklenen,
                    durum=durum(uyari,n<12))
    finally:
        cap.release()
