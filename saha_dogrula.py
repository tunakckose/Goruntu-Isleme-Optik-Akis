"""Bir saha testi raporunu aynı koşunun bağımsız süresiyle karşılaştır."""
import argparse
import json
import math
from pathlib import Path


def karsilastir(rapor, referans):
    if not isinstance(rapor, dict):
        raise ValueError("Saha testi özeti bekleniyor.")
    sure = rapor.get("sure_s", rapor.get("toplam_s"))
    for deger in (sure, referans):
        if type(deger) not in (int, float) or not 0 < deger < math.inf:
            raise ValueError("Ölçüm ve referans pozitif, sonlu saniye değerleri olmalı.")
    fark = sure - referans
    return dict(video=rapor.get("video"), test=rapor.get("test"),
                olcum_s=sure, referans_s=referans, fark_s=fark,
                mutlak_fark_s=abs(fark), mutlak_fark_yuzde=abs(fark)/referans*100)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ozet", type=Path, help="Analiz klasöründeki ozet.json")
    parser.add_argument("--kronometre", required=True,
                        help="Aynı çıkış ve bitiş olayları arasındaki bağımsız süre (sn)")
    args = parser.parse_args()
    try:
        rapor = json.loads(args.ozet.read_text(encoding="utf-8-sig"))
        sonuc = karsilastir(rapor, float(args.kronometre.replace(",", ".")))
        print(json.dumps(sonuc, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as hata:
        parser.error(str(hata))


if __name__ == "__main__":
    main()
