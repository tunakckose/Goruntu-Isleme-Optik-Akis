"""Komut satırı arayüzü: mod seçimi, kaynak ve analiz argümanları."""
import argparse
from pathlib import Path

import cv2

from .cekirdek import KOK


def kaynak_degeri(metin):
    """'0' gibi sayı metnini kamera indeksine, aksi halde dosya yoluna çevirir."""
    if metin.isdigit():
        return int(metin)
    return Path(metin)


def parser_olustur():
    p = argparse.ArgumentParser(
        description="Optik akış ile hareket tespiti (spor ve güvenlik modları). "
                    "Kaynak verilmezse videolar klasörü listelenir.")
    p.add_argument("--mod", choices=("spor", "sporcu", "guvenlik"), default="spor",
                   help="uygulama modu (varsayılan: spor)")
    p.add_argument("--kaynak", "--video", type=kaynak_degeri, metavar="KAYNAK",
                   help="video dosyası veya kamera indeksi (ör. 0)")
    p.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                   help="spor: sabit alan; sporcu: ilk karede sıkı sporcu kutusu (X Y W H)")
    p.add_argument("--baslangic", type=float, default=0)
    p.add_argument("--bitis", type=float)
    p.add_argument("--esik", type=float, default=None,
                   help="piksel/kare (spor varsayılan 0.15, güvenlik 0.25)")
    p.add_argument("--bolge", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                   help="güvenlik modu korunan bölge; ihlalde ALARM olayı")
    p.add_argument("--min-alan", type=int, default=500,
                   help="güvenlik modu minimum nesne alanı (piksel)")
    p.add_argument("--telafisiz", action="store_true",
                   help="Kamera hareketi (global akış) telafisini kapatır")
    p.add_argument("--fps", type=float,
                   help="Dosya FPS değerini bilinen sabit FPS ile düzelt")
    p.add_argument("--penceresiz", action="store_true")
    p.add_argument("--govde", action="store_true",
                   help="Sporcu modunda yalnızca seçilen gövde bölgesini CSRT ile izle")
    p.add_argument("--cikti", type=Path, default=KOK / "sonuclar" / "optik_akis")
    return p


def main():
    args = parser_olustur().parse_args()
    if args.govde and args.mod != "sporcu":
        raise SystemExit("--govde yalnızca --mod sporcu ile kullanılabilir.")
    kaynak = args.kaynak
    if kaynak is None:
        from .cekirdek import video_sec
        kaynak = video_sec()
    try:
        if args.mod == "guvenlik":
            from . import guvenlik
            guvenlik.analiz(kaynak, args.cikti, args.bolge,
                            args.esik if args.esik is not None else 0.25,
                            args.min_alan,
                            penceresiz=args.penceresiz, fps_duzelt=args.fps,
                            baslangic=args.baslangic, bitis=args.bitis,
                            telafi=not args.telafisiz)
        else:
            from . import spor
            spor.analiz(kaynak, args.cikti, args.roi, args.baslangic,
                        args.bitis, args.penceresiz,
                        args.esik if args.esik is not None else 0.15, args.fps,
                        sporcu_takip=args.mod == "sporcu", telafi=not args.telafisiz,
                        govde=args.govde)
    except (ValueError, cv2.error, OSError) as hata:
        raise SystemExit(f"Analiz tamamlanamadı: {hata}") from hata
