"""Salon videolarında yerel poz modeliyle ayak veya gövde takibi."""
from pathlib import Path

import cv2
from .ilerleme import bildir
import numpy as np


def pozlar(cap, n, fps, taban=None, args=None):
    odak = getattr(args, "odak", None)
    merkez = None
    ciz = getattr(args, "iskelet", False)
    if ciz:
        args.eklemler = {}
    import mediapipe as mp

    vision = mp.tasks.vision
    yol = Path(__file__).with_name("pose_landmarker_lite.task")
    opts = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=yol.read_bytes()),
        running_mode=vision.RunningMode.VIDEO, num_poses=3 if odak else 1, min_pose_detection_confidence=.45)
    adim = max(1, round(fps/(45 if taban else 30)))
    iz = np.full((n, 5), np.nan)
    tabanlar = []
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    with vision.PoseLandmarker.create_from_options(opts) as model:
        for i in range(n):
            bildir("Kareler işleniyor", i+1, n)
            ok, f = cap.read()
            if not ok:
                raise ValueError(f"{i}. kare okunamadı.")
            h, w = f.shape[:2]
            # Yüksek FPS'de temas karesini belirgin tabanla hassaslaştır.
            tabanlar.append(taban(f) if taban and adim > 1 else None)
            if i % adim and i != n-1:
                continue
            boy = min(640, h, int(960*h/w))
            g = cv2.resize(f, (max(1,round(w*boy/h)), max(1,boy)), interpolation=cv2.INTER_AREA)
            im = mp.Image(image_format=mp.ImageFormat.SRGB,
                          data=cv2.cvtColor(g, cv2.COLOR_BGR2RGB))
            sonuc = model.detect_for_video(im, round(1000*i/min(fps, 999)))
            if not sonuc.pose_landmarks:
                continue
            p = sonuc.pose_landmarks[0]
            if odak:
                if merkez is None:
                    if not 0 <= odak[0] < w or not 0 <= odak[1] < h:
                        raise ValueError("Sporcunun gövdesine dokunun.")
                    merkez = np.array(odak)
                adaylar = []
                for kisi in sonuc.pose_landmarks:
                    v = np.mean([[kisi[j].x*w,kisi[j].y*h] for j in (11,12,23,24)],axis=0)
                    adaylar.append((np.linalg.norm(v-merkez),v,kisi))
                uzak, yeni, p = min(adaylar, key=lambda a:a[0])
                if uzak > .22*h:
                    continue
                merkez = yeni
            if ciz:
                args.eklemler[i] = [[round(z.x,5),round(z.y,5)] if z.visibility>.45 and
                    z.presence>.45 and 0<=z.x<=1 and 0<=z.y<=1 else None for z in p]
                args.poz_adim = adim
            if taban is None:
                govde = [p[j] for j in (11,12,23,24)]
                if all(z.visibility > .35 and z.presence > .5 for z in govde):
                    iz[i,:2] = [sum(z.x for z in govde)*w/4, sum(z.y for z in govde)*h/4]
                continue
            ayak = [z for z in p[29:33] if z.presence > .45 and z.visibility > .35
                    and 0 <= z.x <= 1 and 0 <= z.y < .999]
            if not ayak or max(p[23].visibility, p[24].visibility) < .45:
                continue
            alt = max(ayak, key=lambda z:z.y)
            iz[i] = [alt.x*w, alt.y*h, (p[23].y+p[24].y)*h/2,
                     (p[23].x+p[24].x)*w/2, (p[11].y+p[12].y)*h/2]
    # Yalnızca kısa aralıkları tamamla. Uzun kayıpları uçuşa dahil etme.
    iyi = np.flatnonzero(np.isfinite(iz[:,0]))
    for a, b in zip(iyi, iyi[1:]):
        if 1 < b-a <= max(adim, round(.08*fps)):
            iz[a:b+1] = np.linspace(iz[a], iz[b], b-a+1)
    if taban is None:
        return [p[:2].tolist() if np.isfinite(p[0]) else None for p in iz]
    return iz, tabanlar
