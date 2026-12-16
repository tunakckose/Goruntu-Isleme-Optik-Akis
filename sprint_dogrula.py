"""Sprintte otomatik temasları elle işaretlenen temaslarla karşılaştırır."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean

from hareket_analizi.rapor import csv_yaz, ozet_yaz
from sprint_hizi import KOK, analiz
from hareket_analizi.sprint_suresi import parkur_suresi


def karsilastir(elle, otomatik, tolerans=2):
    # Eksik veya fazla temas sonraki adımların eşleşmesini kaydırmamalı.
    esler = {}
    kullanilan = set()
    for i, r in enumerate(elle):
        adaylar = [j for j, a in enumerate(otomatik)
                   if abs(a["kare"] - r["kare"]) <= tolerans]
        if len(adaylar) > 1 or kullanilan.intersection(adaylar):
            raise ValueError("Belirsiz temas eşleşmesi. Kare toleransını azaltın.")
        if adaylar:
            esler[i] = adaylar[0]
            kullanilan.add(adaylar[0])

    satirlar = []
    for i, r in enumerate(elle):
        j = esler.get(i)
        a = otomatik[j] if j is not None else None
        fark = a["kare"] - r["kare"] if a else None
        hata = None
        # Bir aralığın her iki ucu da iki dizide art arda gelmeli.
        if a and i and j and esler.get(i-1) == j-1:
            v, w = r["aralik_hizi_m_s"], a["aralik_hizi_m_s"]
            if v is not None and w is not None:
                hata = abs(v-w)
        satirlar.append(dict(elle_kare=r["kare"], otomatik_kare=a["kare"] if a else None,
                             kare_farki=fark, elle_hiz_m_s=r["aralik_hizi_m_s"],
                             otomatik_hiz_m_s=a["aralik_hizi_m_s"] if a else None,
                             mutlak_fark_m_s=hata))
    farklar = [r["mutlak_fark_m_s"] for r in satirlar if r["mutlak_fark_m_s"] is not None]
    ozet = dict(elle_temas=len(elle), otomatik_temas=len(otomatik), eslesen=len(esler),
                ayni_kare=sum(r["kare_farki"] == 0 for r in satirlar),
                tolerans_kare=tolerans, ortak_aralik=len(farklar),
                ortalama_mutlak_fark_m_s=mean(farklar) if farklar else None,
                en_buyuk_mutlak_fark_m_s=max(farklar, default=None))
    return satirlar, ozet


def referans_kiyasla(otomatik, ilk, son, metre, sure):
    if not all(math.isfinite(x) and x > 0 for x in (metre, sure)) or son <= ilk:
        raise ValueError("Artan kareler, pozitif mesafe ve süre gerekli.")
    noktalar = {r["kare"]: r for r in otomatik if r["konum_m"] is not None}
    if ilk not in noktalar or son not in noktalar:
        raise ValueError("Referans uçları geçerli otomatik temas kareleri olmalı.")
    a, b = noktalar[ilk], noktalar[son]
    tahmin = abs(b["konum_m"]-a["konum_m"])/(b["zaman_s"]-a["zaman_s"])
    gercek = metre/sure
    return dict(ilk_kare=ilk, son_kare=son, mesafe_m=metre, sure_s=sure,
                referans_m_s=gercek, tahmin_m_s=tahmin,
                mutlak_hata_yuzde=100*abs(tahmin-gercek)/gercek)


def oku(yol):
    return json.loads(yol.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ayar", type=Path, default=KOK/"sprint_kalibrasyon.json")
    p.add_argument("--kareler", nargs=2, type=int, metavar=("BASLANGIC", "BITIS"))
    p.add_argument("--kronometre", type=float, help="Aynı parkur ve olaylar için süre (s)")
    p.add_argument("--referans", nargs=4, metavar=("ILK_KARE", "SON_KARE", "METRE", "SANIYE"))
    args = p.parse_args()
    ayar = oku(args.ayar)
    elle = analiz(ayar)
    hedef = analiz(ayar, otomatik=True)
    veri = oku(hedef/"ozet.json")
    otomatik = veri["olcumler"]
    satirlar, ozet = karsilastir(oku(elle/"ozet.json")["olcumler"], otomatik)
    ozet["elle_klasoru"] = elle.name
    ozet["bagimsiz_referans"] = None
    if args.referans:
        i, j, m, s = args.referans
        try:
            ozet["bagimsiz_referans"] = referans_kiyasla(otomatik, int(i), int(j), float(m), float(s))
        except ValueError as hata:
            p.error(str(hata))
    csv_yaz(satirlar, hedef/"karsilastirma.csv")
    if args.kareler or "arka_ayak" in ayar or args.kronometre is not None:
        try:
            if not args.kareler and "arka_ayak" not in ayar:
                raise ValueError("Arka ayak kalibrasyonu veya --kareler gerekli.")
            ozet["parkur"] = parkur_suresi(KOK/ayar["video"], veri, hedef, args.kareler, args.kronometre)
            csv_yaz([ozet["parkur"]], hedef/"parkur.csv")
        except ValueError as hata:
            ozet["parkur_hatasi"] = str(hata)
            ozet_yaz(ozet, hedef/"dogrulama.json")
            p.error(f"{hata} Temas sonuçları {hedef} klasöründe.")
    ozet_yaz(ozet, hedef/"dogrulama.json")
    print(hedef)
    print(json.dumps(ozet, indent=2))
