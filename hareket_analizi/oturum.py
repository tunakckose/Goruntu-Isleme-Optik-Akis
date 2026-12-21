"""Yerel Tempo oturumları, kullanıcı yetkileri ve geçici demo arşivleri."""
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import tempfile
import time
from contextvars import ContextVar
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from .arsiv import baglanti, kaydet

aktif = ContextVar("aktif", default=None)
router = APIRouter(prefix="/api")
CEREZ = "tempo_oturum"
_demo = {}
_kilit = Lock()
_deneme = {}


def kur(kok):
    with baglanti(kok) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS hesap(
          id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, rol TEXT NOT NULL,
          sporcu_id TEXT UNIQUE REFERENCES sporcu(id) ON DELETE CASCADE,
          parola TEXT NOT NULL, etkin INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS oturum(
          anahtar TEXT PRIMARY KEY, hesap_id TEXT NOT NULL REFERENCES hesap(id) ON DELETE CASCADE,
          bitis INTEGER NOT NULL);
        """)


def parola(sifre, tuz=None):
    tuz = tuz or secrets.token_hex(16)
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode(), bytes.fromhex(tuz), 600000)
    return tuz+"$"+ozet.hex()


def dogru(sifre, kayit):
    return hmac.compare_digest(parola(sifre, kayit.split("$")[0]), kayit)


def duzenle(email):
    email = email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Geçerli bir e-posta adresi gir.")
    return email


def anahtar(req):
    return hashlib.sha256(req.cookies.get(CEREZ, "").encode()).hexdigest()


def gorunen(user):
    return {k:user[k] for k in ("id","email","rol","sporcu_id")} if user else None


def kimlik(kok, kod):
    with _kilit:
        for k in [k for k, v in _demo.items() if v["bitis"] <= time.time()]:
            _demo.pop(k)
        if kod in _demo:
            return _demo[kod]
    with baglanti(kok) as db:
        r = db.execute("""SELECT h.id,email,rol,sporcu_id FROM oturum o JOIN hesap h
            ON h.id=o.hesap_id WHERE anahtar=? AND bitis>? AND etkin=1""", (kod,time.time())).fetchone()
        return dict(r) if r else None


def izin(user, path, method):
    if path in ("/api/kurulum","/api/giris") and user and user["rol"]=="demo":
        return False
    if path in ("/api/oturum","/api/giris","/api/kurulum","/api/demo","/api/cikis","/api/testler"):
        return True
    if not user:
        return False
    rol = user["rol"]
    if rol == "yonetici":
        return True
    if path.startswith("/api/hesaplar") or path == "/api/yedek":
        return False
    if rol == "demo":
        return not path.startswith(("/api/ornek", "/api/parola"))
    if rol == "antrenor":
        return True
    return path == "/api/parola" or (method == "GET" and (
        path in ("/api/sporcular","/api/gecmis") or
        re.fullmatch(r"/api/analiz/[\da-fA-F-]+(/dosya/[^/]+)?", path)))


def bagla(app, kok):
    app.state.kok = kok
    app.include_router(router)

    @app.middleware("http")
    async def denetle(req: Request, call_next):
        path = req.scope["path"].rstrip("/")
        if req.method not in ("GET","HEAD","OPTIONS"):
            origin = req.headers.get("origin")
            if (origin and origin != str(req.base_url).rstrip("/")) or req.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse({"detail":"İstek kaynağına izin verilmiyor."},403)
        user = None
        if path.startswith("/api/"):
            if req.cookies.get(CEREZ):
                user = await run_in_threadpool(kimlik, kok(), anahtar(req))
            if not izin(user,path,req.method):
                return JSONResponse({"detail":"Bu işlem için yetkin yok." if user else "Oturum açmalısın."},403 if user else 401)
        token = aktif.set(user)
        try:
            yanit = await call_next(req)
            yanit.headers["Cache-Control"] = "no-store"
            yanit.headers["X-Frame-Options"] = "DENY"
            return yanit
        finally:
            aktif.reset(token)


class Giris(BaseModel):
    email: str = Field(max_length=254)
    sifre: str = Field(min_length=1,max_length=256)
    hatirla: bool = False


class Yeni(Giris):
    sifre: str = Field(min_length=10,max_length=256)


class Hesap(Yeni):
    rol: Literal["yonetici","antrenor","sporcu"]
    sporcu_id: UUID | None = None


class Degisim(BaseModel):
    yeni: str = Field(min_length=10,max_length=256)
    mevcut: str = Field(min_length=1,max_length=256)


class Guncelle(BaseModel):
    etkin: bool | None = None
    sifre: str | None = Field(default=None,min_length=10,max_length=256)


def ekle(db, veri, rol, sporcu_id=None):
    if (rol=="sporcu") != bool(sporcu_id):
        raise HTTPException(422,"Sporcu hesabını bir sporcu profiline bağla.")
    user = dict(id=str(uuid4()),email=duzenle(veri.email),rol=rol,
                sporcu_id=str(sporcu_id) if sporcu_id else None)
    try:
        db.execute("INSERT INTO hesap(id,email,rol,sporcu_id,parola) VALUES (?,?,?,?,?)",
                   (*user.values(),parola(veri.sifre)))
    except sqlite3.IntegrityError:
        raise HTTPException(409,"E-posta veya sporcu zaten kayıtlı ya da profil bulunamadı.")
    return user


def cerez(req, resp, hatirla):
    deger = secrets.token_urlsafe(32)
    sure = 30*86400 if hatirla else 8*3600
    resp.set_cookie(CEREZ,deger,max_age=sure if hatirla else None,httponly=True,
                    secure=req.url.scheme=="https",samesite="strict")
    return hashlib.sha256(deger.encode()).hexdigest(), int(time.time())+sure


def ac(req,resp,db,user,hatirla):
    kod,bitis = cerez(req,resp,hatirla)
    db.execute("DELETE FROM oturum WHERE bitis<=? OR anahtar=?", (time.time(),anahtar(req)))
    db.execute("INSERT INTO oturum VALUES (?,?,?)",(kod,user["id"],bitis))
    return gorunen(user)


@router.get("/oturum")
def durum(req: Request):
    with baglanti(req.app.state.kok()) as db:
        return dict(kullanici=gorunen(aktif.get()),kurulum=not db.execute("SELECT 1 FROM hesap LIMIT 1").fetchone())


@router.post("/kurulum")
def kurulum(req: Request, resp: Response, veri: Yeni):
    with baglanti(req.app.state.kok()) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM hesap LIMIT 1").fetchone():
            raise HTTPException(409,"Yönetici zaten oluşturuldu.")
        return ac(req,resp,db,ekle(db,veri,"yonetici"),veri.hatirla)


@router.post("/giris")
def giris(req: Request, resp: Response, veri: Giris):
    email = duzenle(veri.email)
    with _kilit:
        zaman = time.monotonic()
        for k in [k for k,v in _deneme.items() if zaman-v[-1]>=300]:
            _deneme.pop(k)
        son = [t for t in _deneme.get(email,[]) if zaman-t<300]
        if len(son)>=8:
            raise HTTPException(429,"Çok fazla deneme. Beş dakika sonra yeniden dene.")
        _deneme[email] = son+[zaman]
    with baglanti(req.app.state.kok()) as db:
        row = db.execute("SELECT * FROM hesap WHERE email=? AND etkin=1",(email,)).fetchone()
        if not dogru(veri.sifre,row["parola"] if row else "00"*16+"$"+"00"*32) or not row:
            raise HTTPException(401,"E-posta veya şifre hatalı.")
        with _kilit:
            _deneme.pop(email,None)
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM hesap WHERE id=? AND etkin AND parola=?", (row["id"],row["parola"])).fetchone():
            raise HTTPException(401,"Hesap değişti. Tekrar giriş yap.")
        return ac(req,resp,db,row,veri.hatirla)


@router.post("/cikis")
def cikis(req: Request,resp: Response):
    kod = anahtar(req)
    with _kilit:
        demo_user = _demo.pop(kod,None)
    if demo_user:
        demo_user["tmp"].cleanup()
    with baglanti(req.app.state.kok()) as db:
        db.execute("DELETE FROM oturum WHERE anahtar=?",(kod,))
    resp.delete_cookie(CEREZ)
    return {"ok":True}


@router.get("/hesaplar")
def hesaplar(req: Request):
    with baglanti(req.app.state.kok()) as db:
        return [dict(r) for r in db.execute("SELECT id,email,rol,sporcu_id,etkin FROM hesap ORDER BY email")]


@router.post("/hesaplar",status_code=201)
def olustur(req: Request, veri: Hesap):
    with baglanti(req.app.state.kok()) as db:
        return ekle(db,veri,veri.rol,veri.sporcu_id)


@router.put("/hesaplar/{kimlik}")
def degistir(req: Request, kimlik: UUID, veri: Guncelle):
    if aktif.get()["id"]==str(kimlik):
        raise HTTPException(409,"Kendi hesabın için Şifremi değiştir seçeneğini kullan.")
    with baglanti(req.app.state.kok()) as db:
        row = db.execute("UPDATE hesap SET etkin=coalesce(?,etkin),parola=coalesce(?,parola) WHERE id=?",
                         (veri.etkin,parola(veri.sifre) if veri.sifre else None,str(kimlik)))
        if not row.rowcount:
            raise HTTPException(404,"Hesap bulunamadı.")
        db.execute("DELETE FROM oturum WHERE hesap_id=?",(str(kimlik),))
    return {"ok":True}


@router.put("/parola")
def parola_degistir(req: Request, resp: Response, veri: Degisim):
    user = aktif.get()
    with baglanti(req.app.state.kok()) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT parola FROM hesap WHERE id=?",(user["id"],)).fetchone()
        if not row or not dogru(veri.mevcut,row[0]):
            raise HTTPException(403,"Mevcut şifre yanlış.")
        db.execute("UPDATE hesap SET parola=? WHERE id=?",(parola(veri.yeni),user["id"]))
        db.execute("DELETE FROM oturum WHERE hesap_id=?",(user["id"],))
        return ac(req,resp,db,user,False)

def demo_verisi(kok):
    with baglanti(kok) as db:
        for i,ad in enumerate(("Deniz","Ege")):
            sid = str(uuid4())
            db.execute("INSERT INTO sporcu VALUES (?,?,?,?)",(sid,ad,"Demo",ad.lower()+" demo"))
            for j in range(3):
                sure = round(2.12+.08*i-.06*j,2)
                r = dict(test="sprint",video="Kurgusal deneme "+str(j+1),sure_s=sure,
                         ilk_yari_s=sure*.55,ikinci_yari_s=sure*.45,ortalama_m_s=10/sure,
                         mesafe_m=10,zaman_kaynagi="Demo verisi",guvenilirlik="Kontrol gerekli",
                         uyarilar=["Kurgusal örnek. Video üzerinden ölçülmedi."])
                dizin = kok/str(uuid4())
                dizin.mkdir()
                (dizin/"ozet.json").write_text(json.dumps(r),encoding="utf8")
                kaydet(db,dizin,r,sid)
                tarih = int((time.time()-86400*(2-j))*1000)
                db.execute("UPDATE olcum SET tarih=? WHERE id=?",(tarih,dizin.name))
                db.execute("UPDATE ayrinti SET deneme_tarihi=? WHERE id=?",(tarih,dizin.name))


@router.post("/demo")
def demo(req: Request,resp: Response):
    if aktif.get():
        raise HTTPException(409,"Önce oturumunu kapat.")
    tmp = tempfile.TemporaryDirectory(prefix="tempo-demo-")
    demo_verisi(Path(tmp.name))
    kod,bitis = cerez(req,resp,False)
    user = dict(id=str(uuid4()),rol="demo",email="Demo",sporcu_id=None,tmp=tmp,bitis=bitis)
    with _kilit:
        _demo[kod] = user
    return gorunen(user)


def sporcu():
    user = aktif.get()
    if user and user["rol"]=="sporcu":
        return user["sporcu_id"]


def sahip(db,kimlik):
    sid = sporcu()
    if sid and not db.execute("""SELECT 1 FROM olcum WHERE id=? AND sporcu_id=?
                AND id NOT IN (SELECT id FROM cop) AND id NOT IN (SELECT onceki FROM duzeltme)""",
                (str(kimlik),sid)).fetchone():
        raise HTTPException(404,"Ölçüm bulunamadı.")


if __name__ == "__main__":
    from getpass import getpass
    kok = Path(__file__).resolve().parents[1]/"sonuclar"/"api"
    email = duzenle(input("Yönetici e-postası > "))
    yeni = getpass("Yeni şifre (10–256 karakter) > ")
    if not 10<=len(yeni)<=256 or yeni!=getpass("Yeni şifre tekrar > "):
        raise SystemExit("Şifreler uyuşmuyor veya uzunluk geçersiz.")
    with baglanti(kok) as db:
        row = db.execute("SELECT id FROM hesap WHERE email=? AND rol='yonetici'",(email,)).fetchone()
        if not row:
            raise SystemExit("Yönetici bulunamadı.")
        db.execute("UPDATE hesap SET parola=?,etkin=1 WHERE id=?",(parola(yeni),row[0]))
        db.execute("DELETE FROM oturum WHERE hesap_id=?",(row[0],))
    print("Şifre değiştirildi. Önceki oturumlar kapatıldı.")
