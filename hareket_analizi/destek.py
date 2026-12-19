"""505 dönüşünde iki ayağın zemine göre hareketinden destek tarafı tahmini."""
import logging
from pathlib import Path

import cv2
import numpy as np


def taraf(ornekler):
    # Her karede iki ayağın da görünmesini iste. Poz modeli kuvvet ölçmez.
    if len(ornekler) < 5:
        return None
    iz = np.asarray(ornekler)
    # Ayak ucunun medyan konumundan sapması (görüntü yüksekliği biriminde).
    hareket = np.median(np.linalg.norm(iz - np.median(iz, axis=0), axis=2), axis=0)
    sabit = int(np.argmin(hareket))
    if hareket[sabit] > .035 or hareket[1-sabit] < max(.02, 1.7*hareket[sabit]):
        return None
    return ("sol", "sag")[sabit]


def tahmin(cap, sonuc, fps):
    try:
        import mediapipe as mp
        vision = mp.tasks.vision
        model = Path(__file__).with_name("pose_landmarker_lite.task").read_bytes()
        options = vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=model),
            min_pose_detection_confidence=.55)
        merkez = round(sonuc["donus_orta_kare"])
        yarim = max(3, round(.16*fps))
        bas = max(0, merkez-yarim)
        son = min(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))-1, merkez+yarim)
        sec = set(np.linspace(bas, son, 11, dtype=int))
        cap.set(cv2.CAP_PROP_POS_FRAMES, bas)
        ornekler = []
        with vision.PoseLandmarker.create_from_options(options) as model:
            for i in range(bas, son+1):
                ok, f = cap.read()
                if not ok or i not in sec:
                    continue
                im = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(f,cv2.COLOR_BGR2RGB))
                poz = model.detect(im).pose_landmarks
                if len(poz) != 1:
                    continue
                ayak = poz[0][31:33]
                if all(p.visibility >= .65 and p.presence >= .65 and 0 <= p.x <= 1
                       and 0 <= p.y <= 1 for p in ayak):
                    ornekler.append([(p.x*f.shape[1]/f.shape[0], p.y) for p in ayak])
        return taraf(ornekler)
    except (ImportError, OSError, RuntimeError, ValueError, AttributeError):
        logging.exception("Poz modeli çalıştırılamadı")
        return None
