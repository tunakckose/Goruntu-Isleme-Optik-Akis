"""Saha ve salon analizleri için yerel HTTP servisi."""
import hashlib
import json
import logging
import math
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from types import SimpleNamespace
from typing import Literal
from uuid import UUID, uuid4

import cv2
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from starlette.background import BackgroundTask
from hareket_analizi.onizleme import onizleme_yaz
import av
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field
import csv
import io
from starlette.middleware.trustedhost import TrustedHostMiddleware

from hareket_analizi.yedek import yedekle
from hareket_analizi import oturum, ilerleme, salon, yeni_505, yeni_mekik, yeni_spider, yeni_sprint
from hareket_analizi.rapor import ozet_yaz, csv_yaz
from hareket_analizi.on_kontrol import on_kontrol
from hareket_analizi.video_girdi import calistir
from hareket_analizi.arsiv import aktar, baglanti, kaydet

KOK = Path(__file__).resolve().parent
SONUCLAR = KOK / "sonuclar" / "api"
SINIR = 250 * 1024**2
TESTLER = {"sprint": yeni_sprint, "505": yeni_505, "mekik": yeni_mekik, "spider": yeni_spider, "serbest": salon, **dict.fromkeys(salon.DOSYALAR, salon)}
TestAdi = Literal["sprint","505","mekik","spider","cmj","lateral","kombine","shuttle","serbest"]
DOSYALAR = {"sicramalar.csv", "parkur.csv", "turlar.csv", "bolumler.csv", "takip.csv",
            "iz.json", "temaslar.csv", "gecisler.jpg", "ozet.json"}
KILIT = Lock()
cv2.setNumThreads(2)


@asynccontextmanager
async def baslat(app):
    if (SONUCLAR/"tempo.sqlite3").exists():
        try:
            yedekle(SONUCLAR)
        except (OSError, ValueError, sqlite3.Error):
            logging.exception("Günlük yedek oluşturulamadı")
    aktar(SONUCLAR, TESTLER)
    oturum.kur(SONUCLAR)
    yield


app = FastAPI(title="Saha Analizi", version="1.2", lifespan=baslat)
oturum.bagla(app, lambda: SONUCLAR)


def arsiv_koku():
    user = oturum.aktif.get()
    if user and user["rol"]=="demo":
        return Path(user["tmp"].name)
    return SONUCLAR


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST", "PUT", "DELETE"])


class Profil(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    ad: str = Field(min_length=1, max_length=80)
    takim: str = Field(default="", max_length=80)
    yas: int | None = Field(None, ge=1, le=120)
    boy_cm: float | None = Field(None, gt=0, le=300)
    kilo_kg: float | None = Field(None, gt=0, le=600)
    brans: str = Field(default="", max_length=80)


class Atama(BaseModel):
    sporcu_id: UUID | None


def sporcu_bul(db, kimlik):
    if kimlik is None:
        return None
    satir = db.execute("SELECT s.id, ad, takim, yas, boy_cm, kilo_kg, brans FROM sporcu s LEFT JOIN profil_detay USING(id) WHERE s.id=?", (str(kimlik),)).fetchone()
    if not satir:
        raise HTTPException(404, "Sporcu bulunamadı.")
    return dict(satir)


@app.get("/api/sporcular")
def sporcular():
    sid = oturum.sporcu()
    with baglanti(arsiv_koku()) as db:
        return [dict(r) for r in db.execute("""SELECT s.id, s.ad, s.takim, yas, boy_cm, kilo_kg, brans, COUNT(o.id) AS adet,
            MAX(o.tarih) AS son FROM sporcu s LEFT JOIN profil_detay USING(id) LEFT JOIN olcum o ON o.sporcu_id=s.id
            AND NOT EXISTS (SELECT 1 FROM duzeltme WHERE onceki=o.id)
            AND NOT EXISTS (SELECT 1 FROM cop WHERE id=o.id)
            WHERE (? IS NULL OR s.id=?) GROUP BY s.id ORDER BY s.ad COLLATE NOCASE, s.takim""",(sid,sid))]


def profil_yaz(profil, kimlik=None):
    ad, takim = (" ".join(t.split()) for t in (profil.ad, profil.takim))
    anahtar = json.dumps([ad.casefold(), takim.casefold()])
    with baglanti(arsiv_koku()) as db:
        try:
            if kimlik is None:
                kimlik = uuid4()
                db.execute("INSERT INTO sporcu VALUES (?,?,?,?)", (str(kimlik),ad,takim,anahtar))
            else:
                sporcu_bul(db, kimlik)
                db.execute("UPDATE sporcu SET ad=?, takim=?, anahtar=? WHERE id=?",
                           (ad,takim,anahtar,str(kimlik)))
            db.execute("INSERT OR REPLACE INTO profil_detay VALUES (?,?,?,?,?)",
                       (str(kimlik), profil.yas, profil.boy_cm, profil.kilo_kg, profil.brans))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Bu ad ve takımla bir sporcu zaten kayıtlı.")
        return sporcu_bul(db, kimlik)


@app.post("/api/sporcular", status_code=201)
def profil_ekle(profil: Profil):
    return profil_yaz(profil)


@app.put("/api/sporcular/{kimlik}")
def profil_duzenle(kimlik: UUID, profil: Profil):
    return profil_yaz(profil, kimlik)


@app.delete("/api/sporcular/{kimlik}", status_code=204)
def profil_sil(kimlik: UUID):
    with baglanti(arsiv_koku()) as db:
        sporcu_bul(db, kimlik)
        if oturum.aktif.get()["rol"]!="demo" and db.execute("SELECT 1 FROM hesap WHERE sporcu_id=?", (str(kimlik),)).fetchone():
            raise HTTPException(409,"Hesaba bağlı sporcu profili silinemez.")
        db.execute("DELETE FROM sporcu WHERE id=?", (str(kimlik),))
    return Response(status_code=204)


@app.get("/api/gecmis")
def gecmis(sporcu_id: UUID | None = None, silinen: bool = False):
    with baglanti(arsiv_koku()) as db:
        sid = oturum.sporcu()
        if sid:
            if silinen or (sporcu_id and str(sporcu_id)!=sid):
                raise HTTPException(403,"Yalnız kendi ölçümlerini görebilirsin.")
            sporcu_id = UUID(sid)
        sporcu_bul(db, sporcu_id)
        sorgu = """SELECT o.*, s.ad, s.takim, p.mesafe_m, p.rota, d.destek_ayagi,
                   a.onceki, b.yeni AS sonraki, x.kalite, x.turlar, x.deneme_tarihi
                   FROM olcum o LEFT JOIN ayrinti x ON x.id=o.id
                   LEFT JOIN duzeltme a ON a.yeni=o.id LEFT JOIN duzeltme b ON b.onceki=o.id
                   LEFT JOIN destek d ON d.id=o.id
                   LEFT JOIN sporcu s ON o.sporcu_id=s.id LEFT JOIN parkur p ON p.id=o.id"""
        sorgu += " WHERE o.id " + ("IN" if silinen else "NOT IN") + " (SELECT id FROM cop)"
        if sid:
            sorgu += " AND b.yeni IS NULL"
        params = ()
        if sporcu_id:
            sorgu += " AND o.sporcu_id=?"
            params = (str(sporcu_id),)
        rows = []
        for r in db.execute(sorgu+" ORDER BY o.tarih DESC, o.rowid DESC", params):
            row = dict(r)
            if sid:
                row["onceki"] = None
            if row["turlar"]:
                row["turlar"] = json.loads(row["turlar"])
            rows.append(row)
        return rows


@app.put("/api/analiz/{kimlik}/cop")
def cop(kimlik: UUID, sil: bool):
    with baglanti(arsiv_koku()) as db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM olcum WHERE id=?", (str(kimlik),)).fetchone():
            raise HTTPException(404, "Ölçüm bulunamadı.")
        # Bir denemenin hiçbir eski sürümü yeniden aktif olmamalı.
        zincir = """WITH RECURSIVE surum(id) AS (
            SELECT ? UNION SELECT yeni FROM duzeltme JOIN surum ON onceki=surum.id
            UNION SELECT onceki FROM duzeltme JOIN surum ON yeni=surum.id) """
        sql = "INSERT OR IGNORE INTO cop SELECT id FROM surum" if sil else "DELETE FROM cop WHERE id IN (SELECT id FROM surum)"
        db.execute(zincir+sql, (str(kimlik),))
    return {"silindi":sil}


@app.post("/api/yedek")
def yedek():
    try:
        p = yedekle(arsiv_koku(), elle=True)
        if p is None:
            raise HTTPException(404, "Yedeklenecek arşiv yok.")
        return {"dosya": p.name}
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise HTTPException(409, "Yedek doğrulanamadı. Rapor erişimlerini kontrol edin.") from exc


@app.get("/api/islem/{islem}")
def durum(islem: UUID):
    return ilerleme.durum((oturum.aktif.get()["id"],islem))


@app.delete("/api/islem/{islem}")
def iptal(islem: UUID):
    return ilerleme.durum((oturum.aktif.get()["id"],islem), True)


@app.put("/api/analiz/{kimlik}/sporcu")
def ata(kimlik: UUID, atama: Atama):
    sonuc_bul(kimlik)
    with baglanti(arsiv_koku()) as db:
        sporcu = sporcu_bul(db, atama.sporcu_id)
        if db.execute("SELECT 1 FROM duzeltme WHERE onceki=?", (str(kimlik),)).fetchone():
            raise HTTPException(409, "Atamayı son sürümden değiştirin.")
        cursor = db.execute("UPDATE olcum SET sporcu_id=? WHERE id=?",
                            (sporcu["id"] if sporcu else None, str(kimlik)))
        if not cursor.rowcount:
            raise HTTPException(404, "Ölçüm arşivde bulunamadı.")
    return sonuc(kimlik)


@app.get("/", include_in_schema=False)
def deneme():
    return FileResponse(KOK / "api_deneme.html")


@app.get("/giris.mp4", include_in_schema=False)
def giris_video():
    return FileResponse(KOK / "frontend" / "giris.mp4", media_type="video/mp4")


@app.get("/giris.jpg", include_in_schema=False)
def giris_kapak():
    return FileResponse(KOK / "frontend" / "giris.jpg", media_type="image/jpeg")


@app.get("/api/testler")
def testler():
    return {"testler": list(TESTLER), "maksimum_bayt": SINIR}


@app.get("/api/ornek/{test}")
def ornek(test: TestAdi, ikinci: bool = False):
    isim = "cmj 2.mp4" if ikinci and test == "cmj" else salon.DOSYALAR.get(test)
    if not isim:
        raise HTTPException(404, "Örnek video bulunamadı.")
    kok = KOK / "Videolar"
    video = kok / isim
    if not video.is_file() or video.resolve().parent != kok.resolve():
        raise HTTPException(404, "Dosya Videolar klasöründe bulunamadı. Bilgisayardan seçin.")
    return FileResponse(video, media_type="video/mp4", headers={"Cache-Control": "no-store"})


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
    klasor = arsiv_koku() / str(kimlik)
    try:
        var = (klasor / "ozet.json").is_file()
    except PermissionError as exc:
        raise HTTPException(403, "Rapor klasörü okunamıyor. Windows erişim izinlerini kontrol edin.") from exc
    if not var:
        raise HTTPException(404, "Analiz bulunamadı.")
    return klasor


@app.get("/api/analiz/{kimlik}")
def sonuc(kimlik: UUID):
    with baglanti(arsiv_koku()) as db:
        oturum.sahip(db,kimlik)
        klasor = sonuc_bul(kimlik)
        satir = db.execute("SELECT sporcu_id FROM olcum WHERE id=?", (str(kimlik),)).fetchone()
        sporcu = sporcu_bul(db, satir[0]) if satir else None
        surum = db.execute("""SELECT
            (SELECT onceki FROM duzeltme WHERE yeni=?) AS onceki,
            (SELECT yeni FROM duzeltme WHERE onceki=?) AS sonraki""", (str(kimlik),)*2).fetchone()
    if oturum.sporcu():
        surum = {"onceki":None,"sonraki":None}
    kaynak = klasor/"kaynak.json"
    ozet = json.loads(kaynak.read_text(encoding="utf-8"))["sha256"] if kaynak.is_file() else None
    return {"id": str(kimlik), **dict(surum), "video_ozeti": ozet, "sporcu": sporcu, "sonuc": json.loads((klasor/"ozet.json").read_text(encoding="utf-8")),
            "dosyalar": {ad: f"/api/analiz/{kimlik}/dosya/{ad}" for ad in sorted(DOSYALAR)
                         if (klasor/ad).is_file()}}


@app.get("/api/analiz/{kimlik}/dosya/{ad}")
def dosya(kimlik: UUID, ad: str):
    if oturum.sporcu():
        with baglanti(arsiv_koku()) as db:
            oturum.sahip(db,kimlik)
    klasor = sonuc_bul(kimlik)
    if ad not in DOSYALAR or not (klasor/ad).is_file():
        raise HTTPException(404, "Çıktı bulunamadı.")
    if ad == "parkur.csv":
        # Önceki sürümlerin raporlarında kalmış olabilecek kaynak yolunu da çıkar.
        with (klasor/ad).open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if "video" in (reader.fieldnames or []):
                buf = io.StringIO()
                writer = csv.DictWriter(buf, [k for k in reader.fieldnames if k != "video"], extrasaction="ignore")
                writer.writeheader()
                writer.writerows(reader)
                return Response(buf.getvalue().encode("utf-8-sig"), media_type="text/csv",
                                headers={"Content-Disposition": "attachment; filename=parkur.csv"})
    return FileResponse(klasor/ad, filename=ad if ad.endswith(".csv") else None)


def video_kontrol(video):
    uzanti = Path(video.filename or "").suffix.lower()
    if uzanti not in {".mp4", ".mov", ".avi", ".webm", ".mkv"}:
        raise HTTPException(415, "MP4, MOV, AVI, WebM veya MKV yükleyin.")
    if not video.size:
        raise HTTPException(422, "Video boş.")
    if video.size > SINIR:
        raise HTTPException(413, "Video 250 MiB sınırını aşıyor.")
    return uzanti


def video_kopyala(video, tmp, uzanti):
    yol = Path(tmp)/("video"+uzanti)
    with yol.open("wb") as f:
        while parca := video.file.read(1024*1024):
            f.write(parca)
    return yol


@app.post("/api/onizleme")
def onizleme(video: UploadFile, bicim: Literal["mp4","webm"]="mp4"):
    uzanti = video_kontrol(video)
    tmp = TemporaryDirectory()
    try:
        yol = video_kopyala(video,tmp.name,uzanti)
        hedef = Path(tmp.name)/("onizleme."+bicim)
        onizleme_yaz(yol,hedef)
        return FileResponse(hedef, media_type="video/"+bicim,
                            headers={"Cache-Control":"no-store"},
                            background=BackgroundTask(tmp.cleanup))
    except (av.FFmpegError, ValueError, cv2.error, OSError) as hata:
        tmp.cleanup()
        raise HTTPException(422,"Video önizlemeye dönüştürülemedi.") from hata


@app.post("/api/on-kontrol/{test}")
def kontrol(test: TestAdi, video: UploadFile):
    uzanti = video_kontrol(video)
    with TemporaryDirectory() as tmp:
        yol = video_kopyala(video,tmp,uzanti)
        try:
            return on_kontrol(yol,test)
        except ValueError as hata:
            raise HTTPException(422,str(hata))
        except cv2.error:
            raise HTTPException(422,"Video ön kontrolü yapılamadı.")


def karsilastir(sure, referans):
    fark = abs(sure-referans)
    return dict(referans_s=referans, mutlak_fark_s=fark, yuzde_fark=100*fark/referans)


@app.post("/api/analiz/{test}", status_code=201)
def analiz(test: TestAdi, video: UploadFile,
           sporcu_id: UUID | None = Form(None),
           onceki: UUID | None = Form(None),
           islem: UUID | None = Form(None),
           iskelet: bool = Form(False),
           odak: str | None = Form(None),
           sabitle: bool = Form(False),
           iki_kare: bool = Form(False),
           referans: float | None = Form(None, ge=.001, le=86400),
           mesafe: float | None = Form(None, gt=0, description="Toplam veya ilk bölüm mesafesi (m)"),
           ikinci: float | None = Form(None, gt=0, le=1000),
           aci: Literal["otomatik", "yan", "yaklasan", "capraz", "uzaklasan"] = Form("otomatik"),
           destek: Literal["otomatik","sag","sol"] = Form("otomatik"),
           spider_mod: Literal["otomatik","yon","koni"] = Form("otomatik"),
           ters: bool = Form(False),
           yon_metre: str | None = Form(None),
           rota: Literal["otomatik", "5-10-5", "uyarlama"] = Form("otomatik"),
           koniler: str | None = Form(None, description="X Y çiftleri, boşlukla ayrılmış"),
           pist: str | None = Form(None, description="Çıkış ve bitiş çizgilerinin iki ucu"),
           kosu_hatti: float | None = Form(None,ge=0,le=1),
           pist_fps: float | None = Form(None, gt=0),
           pist_onay: bool = Form(False),
           pist_otomatik: bool = Form(False),
           kutu: str | None = Form(None, description="X Y genişlik yükseklik"),
           kareler: str | None = Form(None, description="Sıfır tabanlı olay kareleri"),
           bas_kare: int | None = Form(None, ge=0),
           zaman: UploadFile | None = None,
           zaman_onay: bool = Form(False, description="Kontrol edilen zaman dosyasındaki süre farkını kabul et")):
    """Videoyu analiz eder. Sonuç ve dosya bağlantıları işlem bittiğinde döner."""
    adet = {"mekik": (4,5), "spider": (9,11), **salon.ADET}.get(test, (3,))
    uzanti = video_kontrol(video)
    if onceki:
        ana = sonuc(onceki)
        if ana["sonraki"]:
            raise HTTPException(409, "Bu ölçüm zaten düzeltildi. Son sürümü açın.")
        if not ana["video_ozeti"] or ana["sonuc"]["test"] != test or not kareler:
            raise HTTPException(422, "Düzeltme için aynı test, özgün kayıt ve olay kareleri gerekli.")
        if zaman is not None:
            raise HTTPException(422, "Düzeltmede ilk ölçümün kare zamanları kullanılır.")
        kaynak = json.loads((sonuc_bul(onceki)/"kaynak.json").read_text(encoding="utf-8"))
        ayar = kaynak["ayar"]
        if ayar.get("iki_kare"):
            adet = (2,)
        args = SimpleNamespace(**ayar, kareler=sayilar(kareler, adet, "Kareler"))
        referans = kaynak["referans"]
        damgalar = kaynak["zaman"]
        if len(args.kareler) != kaynak["adet"]:
            raise HTTPException(422, "Düzeltme aynı sayıda olayı içermeli.")
    else:
        if test == "serbest" and not kareler:
            raise HTTPException(422, "Başlangıç ve son kareyi işaretleyin.")
        if (odak or sabitle) and test not in salon.DOSYALAR:
            raise HTTPException(422, "Gövde seçimi ve salon sabitlemesi yalnız salon testlerinde kullanılabilir.")
        if ikinci is not None and test not in ("kombine", "lateral"):
            raise HTTPException(422, "İkinci mesafeyi yalnızca iki uzunluklu parkurda kullanın.")
        if test in salon.ADET:
            if koniler or kutu or aci != "otomatik" or destek != "otomatik":
                raise HTTPException(422, "Bu testte olay karelerini kullanın.")
            if mesafe is not None and (test == "cmj" or mesafe > 1000):
                raise HTTPException(422, "Bu test için mesafeyi kontrol edin.")
        if iki_kare:
            if test != "sprint" or pist or koniler or kutu or aci != "otomatik" or not kareler:
                raise HTTPException(422, "İki kare ölçümü için yalnızca sprint çıkış ve bitiş karelerini seçin.")
            adet = (2,)
        if test == "sprint" and not iki_kare and mesafe is None:
            raise HTTPException(422, "Sprint için toplam mesafeyi metre olarak girin.")
        if pist or pist_onay or pist_fps is not None or pist_otomatik or kosu_hatti is not None:
            if test != "sprint" or not pist or koniler or kutu or aci != "otomatik" or zaman is not None:
                raise HTTPException(422, "Pist kalibrasyonu yalnız sabit FPS'li Sprint için tek başına kullanılır.")
            if not pist_onay or not pist_fps or not math.isfinite(pist_fps):
                raise HTTPException(422, "Mesafeyi ve kayıt hızını doğrulayın.")
            if bool(kareler) == pist_otomatik:
                raise HTTPException(422, "Otomatik geçişi veya üç elle seçilmiş kareyi kullanın.")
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
        if test!="spider" and (spider_mod!="otomatik" or ters or yon_metre):
            raise HTTPException(422,"Yön ayarları yalnızca Spider için kullanılabilir.")
        mesafeler = None
        if yon_metre:
            try:
                mesafeler = [float(x.replace(",",".")) for x in yon_metre.split()]
                if len(mesafeler)!=5 or not all(math.isfinite(x) and 0<x<=1000 for x in mesafeler):
                    raise ValueError
            except ValueError:
                raise HTTPException(422,"Hedef sırasına göre beş pozitif tek yön mesafesi girin.")
        if spider_mod=="koni" and (ters or mesafeler):
            raise HTTPException(422,"Koni taşıma modunda yön ayarlarını kaldırın.")
        args = SimpleNamespace(iskelet=iskelet, odak=sayilar(odak,(2,),"Gövde"), sabitle=sabitle, salon=test, ikinci=ikinci, iki_kare=iki_kare, spider_mod=spider_mod, ters=ters, mesafeler=mesafeler, kosu_hatti=kosu_hatti, destek=destek, mesafe=mesafe, aci=aci, rota=rota, elle=False, bas_kare=bas_kare, zaman_onay=zaman_onay,
                               pist=sayilar(pist, (8,), "Pist"), pist_fps=pist_fps, pist_otomatik=pist_otomatik,
                               koniler=sayilar(koniler, (4,) if test=="505" else (6,), "Koniler"),
                               kutu=sayilar(kutu, (4,), "Kutu"), kareler=sayilar(kareler, adet, "Kareler"))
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
        # Analiz sırasında eklenen izler ve geçici yollar ayarlara girmemeli.
        ayar = vars(args).copy()
        ayar.pop("kareler")
        ayar.update(pist_otomatik=False, kutu=None, bas_kare=None)
    if sporcu_id:
        with baglanti(arsiv_koku()) as db:
            sporcu_bul(db, sporcu_id)
    if not KILIT.acquire(blocking=False):
        raise HTTPException(409, "Başka bir analiz sürüyor. Tamamlandığında tekrar deneyin.")
    kimlik = uuid4()
    islem = (oturum.aktif.get()["id"],islem) if islem else None
    token = ilerleme.basla(islem)
    try:
        arsiv_koku().mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=arsiv_koku()) as tmp:
            yol = video_kopyala(video,tmp,uzanti)
            hedef = Path(tmp)/"rapor"
            with yol.open("rb") as f:
                ozet = hashlib.file_digest(f, "sha256").hexdigest()
            if onceki and ozet != ana["video_ozeti"]:
                raise HTTPException(422, "Seçilen video ilk ölçümle eşleşmiyor.")
            ilerleme.bildir("Video inceleniyor")
            rapor = calistir(TESTLER[test].analiz, yol, hedef, args, damgalar)
            if test == "sprint" and not args.pist and rapor.get("koniler"):
                oran = rapor.get("koordinat_olcegi", 1)
                ayar["koniler"] = [round(x/oran) for nokta in rapor["koniler"] for x in nokta]
            if onceki and ana["sonuc"].get("ters_parkur"):
                rapor["ters_parkur"] = True
            if onceki and ana["sonuc"].get("ilk_hedef_kare") is not None:
                # İlk dönüşü, başlangıç karesi değiştiğinde yeniden hesapla.
                ilk = ana["sonuc"]["ilk_hedef_kare"]
                if args.kareler[0] <= ilk:
                    raise HTTPException(422, "Merkeze dönüş ilk hedeften sonra olmalı.")
                zamanlar = damgalar or json.loads((hedef/"iz.json").read_text(encoding="utf-8"))["t"]
                rapor.update(ilk_hedef_kare=ilk, ilk_donus_s=zamanlar[args.kareler[0]]-zamanlar[ilk])
            if test == "spider":
                ayar["spider_mod"] = rapor.get("spider_mod", "koni")
            olaylar = rapor.get("olay_kareleri") or rapor.get("kareler")
            sayi = len(olaylar) if olaylar else (11 if test == "spider" else 3)
            kaynak = dict(sha256=ozet, ayar=ayar, referans=referans, zaman=damgalar, adet=sayi)
            (hedef/"kaynak.json").write_text(json.dumps(kaynak, allow_nan=False), encoding="utf-8")
            rapor.update(test=test, video=Path(video.filename.replace("\\","/")).name)
            if referans is not None:
                rapor.update(karsilastir(rapor.get("sure_s",rapor.get("toplam_s")),referans))
            ozet_yaz(rapor, hedef/"ozet.json")
            if test in ("sprint","505"):
                csv_yaz([{k:v for k,v in rapor.items() if k!="video"}], hedef/"parkur.csv")
            ilerleme.bildir("Kaydediliyor")
            with baglanti(arsiv_koku()) as db:
                db.execute("BEGIN IMMEDIATE")
                if onceki and db.execute("SELECT 1 FROM cop WHERE id=?", (str(onceki),)).fetchone():
                    raise HTTPException(409, "Önce ölçümü geri yükleyin.")
                if onceki:
                    satir = db.execute("""SELECT sporcu_id FROM olcum WHERE id=?
                        AND NOT EXISTS (SELECT 1 FROM duzeltme WHERE onceki=?)""", (str(onceki),)*2).fetchone()
                    if satir is None:
                        raise HTTPException(409, "Ölçüm değişti. Son sürümü yeniden açın.")
                    sporcu_id = satir["sporcu_id"]
                sporcu_bul(db, sporcu_id)
                dizin = arsiv_koku()/str(kimlik)
                kaydet(db, hedef, rapor, str(sporcu_id) if sporcu_id else None, kimlik=str(kimlik), onceki=onceki)
                if onceki:
                    db.execute("INSERT INTO duzeltme VALUES (?,?)", (str(onceki), str(kimlik)))
                hedef.rename(dizin)
        return sonuc(kimlik)
    except ilerleme.Iptal:
        raise HTTPException(409, "Analiz iptal edildi. Ölçüm kaydedilmedi.")
    except ValueError as hata:
        mesaj = str(hata)
        if test == "sprint" and "Üç koni" in mesaj:
            mesaj += " Mesafesi bilinen çizgilerle pist kalibrasyonu yapın veya İki kare arasında süre ölç seçeneğini kullanın."
        for anahtar, etiket in [("--bas-kare","Çıkış karesi"),("--kareler","Olay kareleri"),
                                ("--kutu","Sporcu seç"),("--koniler","Koni seç"),("--elle","Elle seçim")]:
            mesaj = mesaj.replace(anahtar, etiket)
        raise HTTPException(422, mesaj)
    except cv2.error:
        raise HTTPException(422, "Video görüntüsü işlenemedi. Kodlamayı ve görüntü boyutlarını kontrol edin.")
    except OSError:
        logging.exception("Analiz dosya hatası")
        raise HTTPException(500, "Analiz dosyası okunamadı veya yazılamadı.")
    finally:
        ilerleme.bitir(islem, token)
        KILIT.release()
