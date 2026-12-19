"""Yerel sporcu profilleri ve rapor dizini."""
import json
import logging
import math
import sqlite3
from contextlib import closing, contextmanager
from uuid import UUID


@contextmanager
def baglanti(kok):
    kok.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(kok/"tempo.sqlite3", timeout=10)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("""CREATE TABLE IF NOT EXISTS sporcu (
            id TEXT PRIMARY KEY, ad TEXT NOT NULL, takim TEXT NOT NULL,
            anahtar TEXT UNIQUE NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS olcum (
            id TEXT PRIMARY KEY, sporcu_id TEXT REFERENCES sporcu(id) ON DELETE SET NULL,
            test TEXT NOT NULL, video TEXT NOT NULL, tarih INTEGER NOT NULL, sure REAL NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS sporcu_tarih ON olcum(sporcu_id, tarih DESC)")
        db.execute("""CREATE TABLE IF NOT EXISTS parkur (
            id TEXT PRIMARY KEY REFERENCES olcum(id) ON DELETE CASCADE,
            mesafe_m REAL, rota TEXT)""")
        db.execute("""CREATE TABLE IF NOT EXISTS destek (
            id TEXT PRIMARY KEY REFERENCES olcum(id) ON DELETE CASCADE, destek_ayagi TEXT)""")
        db.execute("""CREATE TABLE IF NOT EXISTS duzeltme (
            onceki TEXT PRIMARY KEY REFERENCES olcum(id),
            yeni TEXT UNIQUE NOT NULL REFERENCES olcum(id))""")
        db.execute("""CREATE TABLE IF NOT EXISTS ayrinti (
            id TEXT PRIMARY KEY REFERENCES olcum(id) ON DELETE CASCADE,
            kalite TEXT, turlar TEXT, deneme_tarihi INTEGER)""")
        db.execute("""CREATE TABLE IF NOT EXISTS profil_detay (
            id TEXT PRIMARY KEY REFERENCES sporcu(id) ON DELETE CASCADE,
            yas INTEGER, boy_cm REAL, kilo_kg REAL, brans TEXT)""")
        db.execute("""CREATE TABLE IF NOT EXISTS cop (
            id TEXT PRIMARY KEY REFERENCES olcum(id) ON DELETE CASCADE)""")
        yield db


def kaydet(db, dizin, rapor, sporcu_id=None, kimlik=None, onceki=None):
    sure = float(rapor.get("sure_s", rapor.get("toplam_s")))
    if not isinstance(rapor["video"], str):
        raise ValueError("Geçersiz video adı")
    if not math.isfinite(sure) or sure <= 0:
        raise ValueError("Geçersiz süre")
    tarih = (dizin/"ozet.json").stat().st_mtime_ns // 1_000_000
    kimlik = kimlik or dizin.name
    db.execute("""INSERT INTO olcum(id, sporcu_id, test, video, tarih, sure)
                  VALUES (?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING""",
               (kimlik, sporcu_id, rapor["test"], rapor["video"], tarih, sure))
    deneme_tarihi = tarih
    if onceki:
        eski = db.execute("SELECT deneme_tarihi FROM ayrinti WHERE id=?", (str(onceki),)).fetchone()
        if eski:
            deneme_tarihi = eski[0]
    turlar = None
    if rapor.get("spider_mod") == "yon" and isinstance(rapor.get("turlar"), list):
        alanlar = ("yon", "tek_yon_m", "gidis_s", "donus_s", "tur_s")
        turlar = json.dumps([{k:t.get(k) for k in alanlar} for t in rapor["turlar"]
                             if isinstance(t, dict)], allow_nan=False)
    db.execute("INSERT OR IGNORE INTO ayrinti VALUES (?,?,?,?)",
               (kimlik, rapor.get("guvenilirlik"), turlar, deneme_tarihi))
    mesafe = rapor.get("mesafe_m", rapor.get("nominal_mesafe_m"))
    if type(mesafe) not in (int, float) or not 0 < mesafe < math.inf:
        mesafe = None
    if rapor["test"] == "505" and rapor.get("destek_ayagi") in ("sag","sol"):
        db.execute("INSERT OR IGNORE INTO destek VALUES (?,?)", (kimlik, rapor["destek_ayagi"]))
    rota = rapor.get("rota")
    if rapor.get("salon"):
        rota = rapor.get("rota")
        if rapor.get("ters_parkur"):
            rota = f"Ters yön · {rota}"
    elif rapor.get("iki_kare"):
        rota = "İki kare"
    elif rapor["test"]=="spider" and rapor.get("spider_mod")=="yon":
        rota = str(rapor["rota"])
    elif rapor["test"] != "mekik" or rota not in ("5-10-5", "uyarlama"):
        rota = None
    db.execute("INSERT OR IGNORE INTO parkur(id, mesafe_m, rota) VALUES (?,?,?)",
               (kimlik, mesafe, rota))


def aktar(kok, testler):
    """Eski raporlara sahip atamadan dizine ekle. Mevcut atamaları koru."""
    with baglanti(kok) as db:
        # Önceki sürümdeki ölçümlerin parkurunu profilleri değiştirmeden tamamla.
        bilinen = {r[0] for r in db.execute("SELECT id FROM parkur JOIN ayrinti USING(id)")}
        for dosya in kok.glob("*/ozet.json"):
            ad = dosya.parent.name
            if ad in bilinen or len(ad) != 36:
                continue
            try:
                if str(UUID(ad)) != ad:
                    continue
                rapor = json.loads(dosya.read_text(encoding="utf-8"))
                if isinstance(rapor, dict) and rapor.get("test") in testler:
                    kaydet(db, dosya.parent, rapor)
            except (KeyError, ValueError, TypeError, OverflowError, RecursionError, OSError):
                logging.warning("Geçersiz rapor atlandı: %s", ad)
