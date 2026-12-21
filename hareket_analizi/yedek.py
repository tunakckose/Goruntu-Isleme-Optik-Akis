"""SQLite ve değişmez analiz raporlarını birlikte yedekle."""
import argparse
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path
from uuid import UUID


def yedekle(kok, elle=False):
    kaynak = kok/"tempo.sqlite3"
    if not kaynak.exists():
        return None
    dizin = kok/"yedekler"
    dizin.mkdir(exist_ok=True)
    etiket = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f" if elle else "%Y-%m-%d")
    yol = dizin/f"tempo-{etiket}.zip"
    if yol.exists():
        return yol
    with tempfile.TemporaryDirectory(dir=dizin) as tmp:
        db = Path(tmp)/"tempo.sqlite3"
        with closing(sqlite3.connect(kaynak)) as eski, closing(sqlite3.connect(db)) as yeni:
            eski.backup(yeni)
            if yeni.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='oturum'").fetchone():
                yeni.execute("DELETE FROM oturum")
                yeni.commit()
            if yeni.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Yedek veritabanı doğrulanamadı.")
            kimlikler = [str(UUID(x[0])) for x in yeni.execute("SELECT id FROM olcum")]
        gecici = Path(tmp)/"arsiv.zip"
        with zipfile.ZipFile(gecici, "x", zipfile.ZIP_DEFLATED) as z:
            z.write(db,db.name)
            for kimlik in kimlikler:
                klasor = kok/kimlik
                if klasor.resolve().parent != kok.resolve() or not (klasor/"ozet.json").is_file():
                    raise ValueError("Ölçüm klasörü okunamadı.")
                for f in klasor.iterdir():
                    if f.is_file() and not f.is_symlink() and f.suffix in {".json",".jpg",".csv"}:
                        z.write(f,f"{kimlik}/{f.name}")
        with zipfile.ZipFile(gecici) as z:
            if z.testzip():
                raise ValueError("Yedek doğrulanamadı.")
        gecici.replace(yol)
    return yol


def geri_yukle(yol, hedef):
    """Yalnızca yeni bir klasöre geri yükle. Mevcut arşivi değiştirme."""
    hedef.mkdir()
    with zipfile.ZipFile(yol) as z:
        for ad in z.namelist():
            parca = ad.split("/")
            if ad != "tempo.sqlite3" and not (
                len(parca)==2 and str(UUID(parca[0]))==parca[0] and
                not any(c in ad for c in (":", "\\")) and
                Path(parca[1]).suffix in {".json",".jpg",".csv"}
            ):
                raise ValueError("Beklenmeyen arşiv içeriği.")
            z.extract(ad, hedef)
    with closing(sqlite3.connect((hedef/"tempo.sqlite3").resolve().as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Geri yüklenen veritabanı doğrulanamadı.")
        for (kimlik,) in db.execute("SELECT id FROM olcum"):
            if not (hedef/str(UUID(kimlik))/"ozet.json").is_file():
                raise ValueError("Rapor eksik.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ac",type=Path)
    parser.add_argument("--hedef",type=Path)
    args = parser.parse_args()
    if args.ac and args.hedef:
        geri_yukle(args.ac, args.hedef)
        print(args.hedef)
    elif args.ac or args.hedef:
        parser.error("--ac ve --hedef birlikte kullanılmalı.")
    else:
        print(yedekle(Path("sonuclar/api"), elle=True))
