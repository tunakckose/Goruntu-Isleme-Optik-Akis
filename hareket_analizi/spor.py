"""Sabit alan veya takip edilen sporcu maskesinde optik akış karşılaştırması."""
from pathlib import Path
import math
import time

import cv2
import numpy as np

from .cekirdek import YONTEMLER, farneback, kaynak_ac, lucas_kanade, ozetle, \
    roi_dogrula, roi_sec
from .rapor import csv_yaz, grafik_kaydet, ozet_yaz, panel_ciz


def analiz(video_yolu, hedef, roi=None, baslangic=0.0, bitis=None,
           penceresiz=False, esik=0.15, fps_duzelt=None,
           sporcu_takip=False, telafi=True, govde=False):
    if isinstance(video_yolu, int):
        raise ValueError("Spor modu şu anda yalnızca kayıtlı video kabul eder; "
                         "canlı kamera güvenlik modunda kullanılır.")
    video_yolu, hedef = Path(video_yolu), Path(hedef)
    cap = kaynak_ac(video_yolu)
    writer = None
    satirlar = []
    durum = "tamamlandi"
    onceki_is_parcacigi = cv2.getNumThreads()
    try:
        if sporcu_takip:
            cv2.setNumThreads(min(2, max(1, onceki_is_parcacigi)))
        if not cap.isOpened():
            raise ValueError(f"Video açılamadı: {video_yolu}")
        dosya_fps = cap.get(cv2.CAP_PROP_FPS)
        fps = fps_duzelt if fps_duzelt is not None else dosya_fps
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("FPS geçersiz. --fps ile doğru sabit kare hızını belirtin.")
        if (not math.isfinite(baslangic) or baslangic < 0
                or (bitis is not None and (not math.isfinite(bitis) or bitis <= baslangic))):
            raise ValueError("Başlangıç >= 0, bitiş > başlangıç olmalı.")
        if not math.isfinite(esik) or esik < 0:
            raise ValueError("Eşik sonlu ve sıfır veya pozitif olmalı.")
        ilk = int(math.ceil(baslangic*fps))
        cap.set(cv2.CAP_PROP_POS_FRAMES, ilk)
        ok, onceki_kare = cap.read()
        if not ok:
            raise ValueError("Başlangıç zamanında kare okunamadı.")
        roi = roi_dogrula(roi, onceki_kare.shape) if roi is not None else (
            roi_sec(onceki_kare) if not penceresiz else None)
        if roi is None:
            raise ValueError("Penceresiz kullanımda --roi X Y W H gerekli.")
        takipci = None
        ilk_roi = roi
        if sporcu_takip:
            from .sporcu import (SporcuTakibi, arkaplan_maskesi,
                                 kamera_donusumu, sporcu_vektorleri, yerel_akis)
            if roi[2]*roi[3] > onceki_kare.shape[0]*onceki_kare.shape[1]*.5:
                raise ValueError("Sporcu modunda parkuru değil, yalnız sporcuyu sıkıca seçin.")
            takipci = SporcuTakibi(onceki_kare, roi, govde=govde)
        hedef.mkdir(parents=True, exist_ok=True)
        temel = hedef / f"{video_yolu.stem}_{'sporcu_akis' if sporcu_takip else 'optik_akis'}"
        video_cikti = Path(f"{temel}_karsilastirma.mp4")
        H, W = onceki_kare.shape[:2]
        writer = cv2.VideoWriter(str(video_cikti), cv2.VideoWriter_fourcc(*"mp4v"),
                                 fps, (W*2, H+116))
        if not writer.isOpened():
            raise ValueError("MP4 çıktı yazıcısı açılamadı.")
        onceki = cv2.cvtColor(onceki_kare, cv2.COLOR_BGR2GRAY)
        indeks = ilk
        print(f"Video: {video_yolu.name} | {W}x{H} | FPS: {fps:g} | ROI: {roi}")
        while True:
            indeks += 1
            zaman = indeks/fps
            if bitis is not None and zaman > bitis:
                break
            ok, kare = cap.read()
            if not ok:
                break
            kare_t0 = time.perf_counter()
            simdiki = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
            kayit = dict(kare=indeks, zaman_s=zaman)
            paneller = []
            kamera = None
            takip_ok, kamera_ok = True, True
            if takipci is not None:
                onceki_roi, onceki_maske = takipci.kutu, takipci.maske.copy()
                takip_ok = takipci.adim(kare)
                roi = takipci.kutu
                kamera_n = 0
                if telafi:
                    kamera, kamera_n = kamera_donusumu(
                        onceki, simdiki, arkaplan_maskesi(onceki.shape, onceki_roi, roi))
                    kamera_ok = kamera is not None
                kayit.update(takip_durumu="TAKIP" if takip_ok else "TAKIP KAYIP",
                             gorunum_skoru=takipci.skor, olcek_gecerli=int(takipci.geometri_gecerli),
                             kamera_gecerli=int(kamera_ok),
                             kamera_destek_n=kamera_n, kamera_telafi=int(telafi),
                             sporcu_x=roi[0] if takip_ok else None,
                             sporcu_y=roi[1] if takip_ok else None,
                             sporcu_w=roi[2] if takip_ok else None,
                             sporcu_h=roi[3] if takip_ok else None)
            for ad, fonksiyon, etiket in (("lk", lucas_kanade, "Lucas-Kanade"),
                                          ("farneback", farneback, "Farneback")):
                t0 = time.perf_counter()
                if takipci is None:
                    noktalar, vektorler = fonksiyon(onceki, simdiki, roi)
                elif takip_ok and kamera_ok:
                    if ad == "lk":
                        noktalar, vektorler = yerel_akis(lucas_kanade, onceki, simdiki,
                                                         onceki_roi, roi, onceki_maske)
                    else:
                        noktalar, vektorler = yerel_akis(farneback, onceki, simdiki, onceki_roi, roi)
                    noktalar, vektorler = sporcu_vektorleri(
                        noktalar, vektorler, onceki_maske, takipci.maske, kamera)
                else:
                    noktalar = np.empty((0, 2), np.float32)
                    vektorler = np.empty((0, 2), np.float32)
                ms = (time.perf_counter()-t0)*1000
                olcum = ozetle(vektorler, fps, esik)
                olcum["hesap_ms"] = ms
                if takipci is not None:
                    if not takip_ok:
                        olcum["yon"] = "TAKIP KAYIP - YENIDEN SECIM GEREKLI"
                    elif not kamera_ok:
                        olcum["yon"] = "KAMERA TAHMINI YETERSIZ - OLCUM YOK"
                    etiket += " | Sporcu" + (" | Telafi" if telafi else " | Ham")
                kayit.update({f"{ad}_{k}": v for k, v in olcum.items()})
                paneller.append(panel_ciz(kare, roi, noktalar, vektorler,
                                          olcum, etiket, zaman, esik,
                                          maske=takipci.maske if takipci and takip_ok else None,
                                          takip_durumu=kayit.get("takip_durumu")))
            birlesik = np.hstack(paneller)
            writer.write(birlesik)
            kayit["islem_ms"] = (time.perf_counter()-kare_t0)*1000
            satirlar.append(kayit)
            onceki = simdiki
            if len(satirlar) % 300 == 0:
                print(f"{len(satirlar)} kare çifti işlendi; video zamanı {zaman:.1f} s")
            if not penceresiz:
                oran = min(1.0, 900/birlesik.shape[0], 1400/birlesik.shape[1])
                cv2.imshow("Optik akis - karsilastirma", cv2.resize(
                    birlesik, None, fx=oran, fy=oran))
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    durum = "kullanici_durdurdu"
                    break
        if not satirlar:
            raise ValueError("En az iki kare içeren bir zaman aralığı seçin.")
    finally:
        cap.release()
        if sporcu_takip:
            cv2.setNumThreads(onceki_is_parcacigi)
        if writer is not None:
            writer.release()
        if not penceresiz:
            cv2.destroyAllWindows()

    csv_yolu = Path(f"{temel}.csv")
    csv_yaz(satirlar, csv_yolu)
    grafik_yolu = Path(f"{temel}_grafik.png")
    grafik_kaydet(satirlar, grafik_yolu, sporcu_takip=sporcu_takip)
    ozet = dict(video=str(video_yolu), durum=durum, genislik=W, yukseklik=H,
                dosya_fps=dosya_fps if math.isfinite(dosya_fps) else None,
                analiz_fps=fps, baslangic_kare=ilk, ilk_olcum_s=satirlar[0]["zaman_s"],
                son_olcum_s=satirlar[-1]["zaman_s"], kare_cifti=len(satirlar),
                roi=list(ilk_roi), esik_piksel_kare=esik, yontemler={},
                mod="sporcu" if sporcu_takip else "spor",
                ortalama_islem_ms=float(np.mean([r["islem_ms"] for r in satirlar])))
    for ad in YONTEMLER:
        gecerli = [r for r in satirlar if math.isfinite(r[f"{ad}_medyan_hiz_px_s"])]
        ozet["yontemler"][ad] = dict(
            olculebilen_kare=len(gecerli),
            medyan_hiz_px_s=float(np.median([r[f"{ad}_medyan_hiz_px_s"]
                                           for r in gecerli])) if gecerli else None,
            ortalama_hesap_ms=float(np.mean([r[f"{ad}_hesap_ms"] for r in satirlar])))
    ozet["aciklama"] = [
        "Medyan hız = yerel vektör büyüklüklerinin medyanı x FPS.",
        "Baskın hız = bileşen medyanlarından oluşan vektörün büyüklüğü x FPS.",
        "dx sağa, dy aşağıya pozitiftir. Eşik yalnız yön etiketi ve hareket oranında kullanılır.",
        "N: LK için ileri-geri doğrulanmış nokta sayısı; Farneback için sonlu ROI piksel sayısı.",
        "LK her kare çiftinde yeni köşeler seçer; uzun süreli sporcu kimliği takibi yapmaz.",
        "LK sürelerine köşe seçimi ve geri kontrol dahildir; Farneback tam kare yoğun akış hesaplar.",
        "Sabit ROI arka plan içerebilir. Kamera, gölge, ışık, sıkıştırma ve doku ölçümü etkiler.",
        "Düşük akış değeri daha doğru ölçüm veya daha iyi plank tekniği anlamına gelmez.",
        "Gerçek dünya hızı ve klinik denge/teknik değerlendirmesi yapılmaz.",
        "Sabit kare aralığı varsayılır. Ağır çekimde sonuç dosya zamanına göredir.",
        "Çıktı videosu sessizdir. İlk kare referanstır; çıktı bir kare aralığı daha kısadır."]
    if sporcu_takip:
        ozet["takip"] = dict(
            takip_edilen_kare=sum(r["takip_durumu"] == "TAKIP" for r in satirlar),
            kayip_kare=sum(r["takip_durumu"] != "TAKIP" for r in satirlar),
            kamera_telafi=telafi,
            kamera_yetersiz_kare=sum(not r["kamera_gecerli"] for r in satirlar))
        ozet["aciklama"] = [
            "CSRT elle seçilen tek nesneyi takip eder; otomatik insan tanıma değildir.",
            "Yerel GrabCut maskesi iki karede de ön planda kalan akış örneklerini seçer.",
            "Ön plan LK eşleşmeleri kutu ölçeğini destekler; bağlı hareket alanı kutunun daralmasını sınırlar.",
            "Kutunun bağlam payı vardır; bütün uzuvların her karede kapsandığı garanti edilmez.",
            "Sporcu akışı bağlamlı kırpmada orijinal piksel biriminde; kamera tahmini en çok 640 piksel yükseklikte hesaplanır.",
            "Görünüm skoru bir olasılık veya ölçüm doğruluğu puanı değildir.",
            "Takip kaybından sonra otomatik yeniden yakalama yapılmaz; yeni seçim gerekir.",
            "Arka plan köşelerinden RANSAC benzerlik dönüşümü tahmin edilir; yetersizse ölçüm boş bırakılır.",
            "Telafi dönme/öteleme/tekdüze ölçeği yaklaşık giderir; paralaksı ve perspektifi tam çözmez.",
            "Yön görüntü düzlemindedir. Yerel vücut akışı sporcunun ilerleme hızı değildir.",
            "Hız birimi px/s; metre, m/s, ivme ve otomatik parkur süresi üretilmez.",
            "Kalibre edilmiş zemin ve geçiş çizgileri gerçek dünya ölçümleri için ayrı gereklidir.",
            "N<5, takip kaybı veya kamera tahmininde yetersizlik sıfır hız değil eksik ölçümdür.",
            "Çıktı sessizdir; sabit FPS ve dosya zamanı kullanılır."]
        if govde:
            ozet["takip"]["bolge"] = "gövde"
            ozet["aciklama"][2:4] = [
                "Yalnızca seçilen gövde bölgesi izlenir. Kutu konumu ve ölçeği CSRT'den alınır."]
    ozet_yolu = Path(f"{temel}_ozet.json")
    ozet_yaz(ozet, ozet_yolu)
    for p in (video_cikti, csv_yolu, grafik_yolu, ozet_yolu):
        print(f"Kaydedildi: {p}")
    return ozet
