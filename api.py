"""Dört saha analizi için yerel HTTP servisi."""
import json
import logging
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from types import SimpleNamespace
from typing import Literal
from uuid import UUID, uuid4

import cv2
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from hareket_analizi import yeni_505, yeni_mekik, yeni_spider, yeni_sprint
from hareket_analizi.rapor import ozet_yaz

KOK = Path(__file__).resolve().parent
SONUCLAR = KOK / "sonuclar" / "api"
SINIR = 250 * 1024**2
TESTLER = {"sprint": yeni_sprint, "505": yeni_505, "mekik": yeni_mekik, "spider": yeni_spider}
DOSYALAR = {"parkur.csv", "turlar.csv", "bolumler.csv", "takip.csv",
            "temaslar.csv", "gecisler.jpg", "ozet.json"}
KILIT = Lock()
cv2.setNumThreads(2)
app = FastAPI(title="Saha Analizi", version="1.0")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST"])


@app.get("/", include_in_schema=False)
def deneme():
    return FileResponse(KOK / "api_deneme.html")


@app.get("/api/testler")
def testler():
    return {"testler": list(TESTLER), "maksimum_bayt": SINIR}


def sayilar(metin, adet, alan):
    if not metin:
        return None
    try:
        dizi = [int(x) for x in metin.replace(",", " ").split()]
    except ValueError:
        dizi = []
    if len(dizi) not in adet or min(dizi) < 0:
        raise HTTPException(422, f"{alan} için beklenen sayı adedi {adet}. Negatif değer kullanmayın.")
    return dizi


def sonuc_bul(kimlik):
    klasor = SONUCLAR / str(kimlik)
    if not (klasor / "ozet.json").is_file():
        raise HTTPException(404, "Analiz bulunamadı.")
    return klasor


@app.get("/api/analiz/{kimlik}")
def sonuc(kimlik: UUID):
    klasor = sonuc_bul(kimlik)
    return {"id": str(kimlik), "sonuc": json.loads((klasor/"ozet.json").read_text(encoding="utf-8")),
            "dosyalar": {ad: f"/api/analiz/{kimlik}/dosya/{ad}" for ad in sorted(DOSYALAR)
                         if (klasor/ad).is_file()}}


@app.get("/api/analiz/{kimlik}/dosya/{ad}")
def dosya(kimlik: UUID, ad: str):
    klasor = sonuc_bul(kimlik)
    if ad not in DOSYALAR or not (klasor/ad).is_file():
        raise HTTPException(404, "Çıktı bulunamadı.")
    return FileResponse(klasor/ad, filename=ad if ad.endswith(".csv") else None)


@app.post("/api/analiz/{test}", status_code=201)
def analiz(test: Literal["sprint", "505", "mekik", "spider"], video: UploadFile,
           mesafe: float | None = Form(None, gt=0, description="Toplam mesafe (m)"),
           aci: Literal["otomatik", "yan", "yaklasan"] = Form("otomatik"),
           rota: Literal["otomatik", "5-10-5", "uyarlama"] = Form("otomatik"),
           koniler: str | None = Form(None, description="X Y çiftleri, boşlukla ayrılmış"),
           kutu: str | None = Form(None, description="X Y genişlik yükseklik"),
           kareler: str | None = Form(None, description="Sıfır tabanlı olay kareleri"),
           bas_kare: int | None = Form(None, ge=0),
           zaman: UploadFile | None = None):
    """Videoyu analiz eder. Sonuç ve dosya bağlantıları işlem bittiğinde döner."""
    if test == "sprint" and mesafe is None:
        raise HTTPException(422, "Sprint için toplam mesafeyi metre olarak girin.")
    if test == "505" and mesafe is None:
        mesafe = 10
    if mesafe is not None and not math.isfinite(mesafe):
        raise HTTPException(422, "Mesafe sonlu olmalı.")
    if test != "mekik" and rota != "otomatik":
        raise HTTPException(422, "Rota yalnızca mekik için kullanılabilir.")
    if test == "spider" and (koniler or kutu or aci != "otomatik"):
        raise HTTPException(422, "Spider için koni, kutu veya açı seçilmez.")
    if (bas_kare is not None and test != "spider") or (kareler and (kutu or bas_kare is not None)):
        raise HTTPException(422, "Kare ve takip ayarları uyumsuz.")
    adet = {"mekik": (4,5), "spider": (11,)}.get(test, (3,))
    args = SimpleNamespace(mesafe=mesafe, aci=aci, rota=rota, elle=False, bas_kare=bas_kare,
                           koniler=sayilar(koniler, (4,) if test=="505" else (6,), "Koniler"),
                           kutu=sayilar(kutu, (4,), "Kutu"), kareler=sayilar(kareler, adet, "Kareler"))
    uzanti = Path(video.filename or "").suffix.lower()
    if uzanti not in {".mp4", ".mov", ".avi", ".webm", ".mkv"}:
        raise HTTPException(415, "MP4, MOV, AVI, WebM veya MKV yükleyin.")
    if not video.size:
        raise HTTPException(422, "Video boş.")
    if video.size > SINIR:
        raise HTTPException(413, "Video 250 MiB sınırını aşıyor.")
    damgalar = None
    if zaman is not None:
        try:
            if not zaman.size or zaman.size > 2*1024**2:
                raise ValueError
            damgalar = json.load(zaman.file)
            if not isinstance(damgalar, list):
                raise ValueError
        except (ValueError, RecursionError):
            raise HTTPException(422, "Zaman dosyası en fazla 2 MiB boyutunda JSON dizisi olmalı.")
    if not KILIT.acquire(blocking=False):
        raise HTTPException(409, "Başka bir analiz sürüyor. Tamamlandığında tekrar deneyin.")
    kimlik = uuid4()
    try:
        SONUCLAR.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=SONUCLAR) as tmp:
            yol = Path(tmp)/("video"+uzanti)
            with yol.open("wb") as f:
                while parca := video.file.read(1024*1024):
                    f.write(parca)
            hedef = Path(tmp)/"rapor"
            rapor = TESTLER[test].analiz(yol, hedef, args, damgalar)
            rapor.update(test=test, video=Path(video.filename.replace("\\","/")).name)
            ozet_yaz(rapor, hedef/"ozet.json")
            # Sprint CSV'si de kaynak yolunu içerir.
            if test == "sprint":
                from hareket_analizi.rapor import csv_yaz
                csv_yaz([{k:v for k,v in rapor.items() if k!="video"}], hedef/"parkur.csv")
            hedef.rename(SONUCLAR/str(kimlik))
        return sonuc(kimlik)
    except ValueError as hata:
        raise HTTPException(422, str(hata))
    except cv2.error:
        raise HTTPException(422, "Video görüntüsü işlenemedi. Kodlamayı ve görüntü boyutlarını kontrol edin.")
    except OSError:
        logging.exception("Analiz dosya hatası")
        raise HTTPException(500, "Analiz dosyası okunamadı veya yazılamadı.")
    finally:
        KILIT.release()
