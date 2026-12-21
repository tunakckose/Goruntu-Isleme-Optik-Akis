"""Tarayıcılar için küçük, sessiz bir kopya. Analiz her zaman özgün dosyayı kullanır."""
from fractions import Fraction

import av
import cv2


def onizleme_yaz(kaynak, hedef):
    with av.open(str(kaynak)) as video, av.open(str(hedef), "w") as cikti:
        if not video.streams.video:
            raise ValueError("Video akışı bulunamadı.")
        kanal = video.streams.video[0]
        kanal.cctx.thread_count = 4
        kanal.cctx.thread_type = "AUTO"
        hiz = kanal.average_rate or Fraction(30)
        if not 0 < hiz <= 1000:
            raise ValueError("Geçersiz kare hızı.")
        webm = hedef.suffix == ".webm"
        iz = cikti.add_stream("libvpx" if webm else "libx264", rate=hiz)
        iz.cctx.thread_count = 4
        iz.cctx.pix_fmt = "yuv420p"
        iz.cctx.time_base = Fraction(1,90000)
        iz.cctx.gop_size = min(60,max(1,round(hiz/2)))
        iz.cctx.options = ({"deadline":"realtime","cpu-used":"8","crf":"18"} if webm else
                      {"preset":"veryfast","crf":"22","tune":"zerolatency","profile":"baseline"})
        ilk = None
        son = -1
        for i,f in enumerate(video.decode(kanal)):
            if not i:
                oran = min(1,960/max(f.width,f.height))
                w,h = [max(2,round(x*oran/2)*2) for x in (f.width,f.height)]
                donus = (f.rotation//90)%4
                iz.cctx.width,iz.cctx.height = (h,w) if donus%2 else (w,h)
                ilk = f.pts*f.time_base if f.pts is not None else 0
            zaman = f.pts*f.time_base-ilk if f.pts is not None else i/hiz
            if donus:
                resim = f.reformat(width=w,height=h,format="bgr24").to_ndarray()
                cevir = [None,cv2.ROTATE_90_COUNTERCLOCKWISE,cv2.ROTATE_180,cv2.ROTATE_90_CLOCKWISE]
                kare = av.VideoFrame.from_ndarray(cv2.rotate(resim,cevir[donus]),format="bgr24")
            else:
                kare = f.reformat(width=w,height=h,format="yuv420p")
            kare.pict_type = 0
            kare.time_base = Fraction(1,90000)
            kare.pts = max(son+1,round(zaman*90000))
            son = kare.pts
            cikti.mux(iz.encode(kare))
        if ilk is None:
            raise ValueError("Okunabilir kare bulunamadı.")
        cikti.mux(iz.encode())