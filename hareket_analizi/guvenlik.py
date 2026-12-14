"""Güvenlik modu: tam karede otomatik hareket tespiti ve ısrarlı nesne takibi.

Boru hattı (her kare çifti):
  1. Farneback yoğun akış → büyüklük → eşik → morfolojik temizlik (hareket maskesi)
  2. Bağlı bileşenler → minimum alan filtresi → hareket eden kutular
  3. Kutular ısrarlı takipçiye → ID + hız + yön
  4. Korunan bölge verildiyse bölgeye giren yerleşik nesne için ALARM olayı

Kaynak olarak kayıtlı video veya kamera indeksi (ör. 0) kullanılabilir.
Akış, hız için iç ölçekte (en uzun kenar ~960 px) hesaplanır; kutular ve hızlar
orijinal video koordinatlarına geri ölçeklenir.
"""
from pathlib import Path
import csv
import math
import time

import cv2
import numpy as np

from .cekirdek import kaynak_ac, roi_dogrula
from .takip import Takipci


def _kesisiyor(kutu, bolge):
    x, y, w, h = kutu
    bx, by, bw, bh = bolge
    return not (x + w <= bx or bx + bw <= x or y + h <= by or by + bh <= y)


def _kutu_kirp(kutu, W, H):
    x, y, w, h = kutu
    x, y = max(0, x), max(0, y)
    w, h = min(w, W - x), min(h, H - y)
    return x, y, w, h


def _nesne_ciz(panel, nesne, bolge, iz_uzunlugu=40):
    x, y, w, h = nesne.kutu
    tehlike = bolge is not None and _kesisiyor(nesne.kutu, bolge)
    renk = (0, 0, 255) if tehlike else (80, 220, 80)
    cv2.rectangle(panel, (x, y), (x + w, y + h), renk, 2)
    etiket = f"ID {nesne.id} | {nesne.hiz_buyuklugu:.1f} px/s | {nesne.yon}"
    ty = y - 8 if y - 8 > 14 else y + h + 22
    cv2.putText(panel, etiket, (x, ty), cv2.FONT_HERSHEY_SIMPLEX,
                0.55, renk, 1, cv2.LINE_AA)
    noktalar = [tuple(int(v) for v in m) for _, m in nesne.gecmis[-iz_uzunlugu:]]
    for i in range(1, len(noktalar)):
        cv2.line(panel, noktalar[i - 1], noktalar[i], (255, 180, 60), 1, cv2.LINE_AA)


def analiz(kaynak, hedef, bolge=None, esik=0.25, min_alan=500, max_kayip_kare=25,
           penceresiz=False, fps_duzelt=None, baslangic=0.0, bitis=None,
           telafi=True):
    hedef = Path(hedef)
    canli = isinstance(kaynak, int)
    cap = kaynak_ac(kaynak)
    writer = None
    olaylar = []
    loglanan = set()      # BELIRDI olayı yazılmış ID'ler
    alarm_idler = set()   # bölge ihlali yazılmış ID'ler
    toplam_isi = None
    durum = "tamamlandi"
    takipci = Takipci(max_kayip_kare=max_kayip_kare)
    stem = f"kamera{kaynak}" if canli else kaynak.stem
    try:
        if not cap.isOpened():
            raise ValueError(f"Kaynak açılamadı: {kaynak}")
        dosya_fps = cap.get(cv2.CAP_PROP_FPS)
        fps = fps_duzelt if fps_duzelt is not None else dosya_fps
        if not math.isfinite(fps) or fps <= 0:
            if canli:
                fps = 30.0  # kameralar genelde FPS bildirmez; tahmini değer
            else:
                raise ValueError("FPS geçersiz. --fps ile doğru sabit kare hızını belirtin.")
        if not math.isfinite(esik) or esik < 0:
            raise ValueError("Eşik sonlu ve sıfır veya pozitif olmalı.")
        if min_alan < 8:
            raise ValueError("Minimum alan en az 8 piksel olmalı.")
        if not canli:
            if (not math.isfinite(baslangic) or baslangic < 0
                    or (bitis is not None and (not math.isfinite(bitis) or bitis <= baslangic))):
                raise ValueError("Başlangıç >= 0, bitiş > başlangıç olmalı.")
            ilk = int(math.ceil(baslangic * fps))
            cap.set(cv2.CAP_PROP_POS_FRAMES, ilk)
            indeks = ilk
        else:
            indeks = 0
        ok, onceki_kare = cap.read()
        if not ok:
            raise ValueError("İlk kare okunamadı.")
        H, W = onceki_kare.shape[:2]
        if bolge is not None:
            bolge = roi_dogrula(bolge, onceki_kare.shape)
        olcek = min(1.0, 960.0 / max(H, W))
        onceki_kucuk = cv2.resize(onceki_kare, None, fx=olcek, fy=olcek)
        onceki_kucuk = cv2.cvtColor(onceki_kucuk, cv2.COLOR_BGR2GRAY)
        # Isı haritası akışla aynı iç ölçekte tutulur; çıktıda orijinale ölçeklenir.
        toplam_isi = np.zeros(onceki_kucuk.shape, dtype=np.float32)

        hedef.mkdir(parents=True, exist_ok=True)
        temel = hedef / f"{stem}_guvenlik"
        video_cikti = Path(f"{temel}_takip.mp4")
        writer = cv2.VideoWriter(str(video_cikti), cv2.VideoWriter_fourcc(*"mp4v"),
                                 fps, (W, H))
        if not writer.isOpened():
            raise ValueError("MP4 çıktı yazıcısı açılamadı.")
        print(f"Kaynak: {stem} | {W}x{H} | FPS: {fps:g} | "
              f"ölçek: {olcek:g} | eşik: {esik:g} px/kare"
              + (f" | bölge: {bolge}" if bolge else ""))

        while True:
            ok, kare = cap.read()
            if not ok:
                durum = "kaynak_bitti" if canli else durum
                break
            indeks += 1
            zaman = indeks / fps
            if bitis is not None and not canli and zaman > bitis:
                break
            simdiki_kucuk = cv2.resize(kare, None, fx=olcek, fy=olcek)
            simdiki_kucuk = cv2.cvtColor(simdiki_kucuk, cv2.COLOR_BGR2GRAY)
            t0 = time.perf_counter()
            akis = cv2.calcOpticalFlowFarneback(onceki_kucuk, simdiki_kucuk, None,
                                                0.5, 3, 15, 3, 5, 1.2, 0)
            if telafi:
                # Kamera hareketini global akışın medyanıyla tahmin edip çıkar.
                # Sabit kamerada medyan ~0 olduğu için ölçümü bozmaz.
                medyan_dx = float(np.median(akis[..., 0]))
                medyan_dy = float(np.median(akis[..., 1]))
                akis[..., 0] -= medyan_dx
                akis[..., 1] -= medyan_dy
            buyukluk = np.linalg.norm(akis, axis=2) / olcek  # orijinal px/kare
            ms = (time.perf_counter() - t0) * 1000
            toplam_isi += buyukluk

            maske = (buyukluk >= esik).astype(np.uint8) * 255
            cekirdek = np.ones((3, 3), np.uint8)
            maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek, iterations=1)
            maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE,
                                     np.ones((5, 5), np.uint8), iterations=2)

            sayi, _, istatistik, _ = cv2.connectedComponentsWithStats(maske, 8)
            alan_siniri = min_alan * olcek * olcek
            kutular = []
            for i in range(1, sayi):
                x, y, w, h, alan = istatistik[i]
                if alan < alan_siniri:
                    continue
                kutu = _kutu_kirp((int(round(x / olcek)), int(round(y / olcek)),
                                   int(round(w / olcek)), int(round(h / olcek))), W, H)
                kutular.append(kutu)

            _, yeni_kapananlar = takipci.adim(kutular, zaman, fps)
            yerlesik = takipci.yerlesik_nesneler()

            for n in takipci.nesneler:
                if n.yas >= takipci.min_yas and n.id not in loglanan:
                    loglanan.add(n.id)
                    olaylar.append(dict(
                        olay="BELIRDI", id=n.id, zaman_s=round(zaman, 3),
                        detay=f"{n.hiz_buyuklugu:.1f} px/s {n.yon}"))
            # Kapanmış eski ID'leri her karede yeniden loglama.
            for n in yeni_kapananlar:
                if n.id in loglanan:
                    olaylar.append(dict(olay="KAYBOLDU", id=n.id,
                                        zaman_s=round(zaman, 3), detay=""))
            alarm_var = False
            if bolge is not None:
                for n in yerlesik:
                    if _kesisiyor(n.kutu, bolge):
                        alarm_var = True
                        if n.id not in alarm_idler:
                            alarm_idler.add(n.id)
                            olaylar.append(dict(
                                olay="ALARM", id=n.id, zaman_s=round(zaman, 3),
                                detay=f"{n.hiz_buyuklugu:.1f} px/s {n.yon}"))

            panel = kare
            if bolge is not None:
                bx, by, bw, bh = bolge
                cv2.rectangle(panel, (bx, by), (bx + bw, by + bh),
                              (255, 120, 0), 2)
                cv2.putText(panel, "Bolge", (bx + 4, by + 22),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 120, 0), 1, cv2.LINE_AA)
            for n in yerlesik:
                _nesne_ciz(panel, n, bolge)
            baslik = f"t={zaman:6.2f} s | Nesne: {len(yerlesik)} | akis: {ms:.0f} ms"
            if alarm_var:
                baslik += " | ALARM!"
            cv2.rectangle(panel, (0, 0), (W, 34), (0, 0, 0), -1)
            cv2.putText(panel, baslik, (10, 24), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, (0, 0, 255) if alarm_var else (245, 245, 245),
                        1, cv2.LINE_AA)
            writer.write(panel)
            onceki_kucuk = simdiki_kucuk

            if indeks % 30 == 0:
                print(f"{indeks} kare işlendi; video zamanı {zaman:.1f} s | "
                      f"aktif nesne: {len(takipci.nesneler)} | "
                      f"görülen toplam: {len(loglanan)}")
            if not penceresiz:
                cv2.imshow("Guvenlik - hareket takibi", panel)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    durum = "kullanici_durdurdu"
                    break
    finally:
        cap.release()
        if writer is not None:
            writer.release()
        if not penceresiz:
            cv2.destroyAllWindows()

    olaylar.sort(key=lambda o: (o["zaman_s"], o["olay"]))
    olay_yolu = Path(f"{temel}_olaylar.csv")
    with olay_yolu.open("w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=("olay", "id", "zaman_s", "detay"))
        yazici.writeheader()
        yazici.writerows(olaylar)

    isi = cv2.resize(toplam_isi, (W, H), interpolation=cv2.INTER_LINEAR)
    isi = isi / max(isi.max(), 1e-9)
    isi = (isi * 255).astype(np.uint8)
    isi_renkli = cv2.applyColorMap(isi, cv2.COLORMAP_JET)
    isi_yolu = Path(f"{temel}_isi_haritasi.png")
    cv2.imwrite(str(isi_yolu), isi_renkli)

    nesne_ozetleri = []
    for n in takipci.tum_kayit():
        if n.yas < takipci.min_yas:
            continue
        yol = sum(float(np.linalg.norm(n.gecmis[i][1] - n.gecmis[i - 1][1]))
                  for i in range(1, len(n.gecmis)))
        sure = n.gecmis[-1][0] - n.gecmis[0][0]
        nesne_ozetleri.append(dict(
            id=n.id, dogum_s=round(n.dogum_s, 3), son_gorulme_s=round(n.son_gorulme_s, 3),
            yas=n.yas, son_hiz_px_s=round(n.hiz_buyuklugu, 2), yon=n.yon,
            ortalama_hiz_px_s=round(yol / sure, 2) if sure > 0 else None))
    ozet = dict(mod="guvenlik", kaynak=str(kaynak), durum=durum,
                genislik=W, yukseklik=H, analiz_fps=fps,
                kare_sayisi=indeks, esik_piksel_kare=esik, min_alan_piksel=min_alan,
                olcek=olcek, kamera_telafi=telafi,
                bolge=list(bolge) if bolge else None,
                olay_sayisi=len(olaylar), nesne_sayisi=len(nesne_ozetleri),
                nesneler=nesne_ozetleri,
                aciklama=[
                    "Eşik piksel/kare birimindedir; akış iç ölçekte hesaplanıp orijinal "
                    "koordinata ölçeklenir.",
                    "Hızlar piksel/saniyedir; EMA ile yumuşatılmış merkez hızlarıdır.",
                    "BELIRDI: nesne en az 3 kare üst üste görüldüğünde yazılır.",
                    "KAYBOLDU: nesne kayıp toleransı (kare) aşınca yazılır; ID asla yeniden kullanılmaz.",
                    "ALARM: yerleşik nesne korunan bölgeye girdiğinde bir kez yazılır.",
                    "Isı haritası tüm karelerdeki akış büyüklüğünün ortalamasıdır.",
                    "Kamera telafisi açıkken global akışın medyanı tüm kareden çıkarılır; "
                    "kamera kayması nesne gibi görünebilir.",
                    "Kamera sabit değilse tüm kare hareketi nesne olarak görünebilir."])
    ozet_yolu = Path(f"{temel}_ozet.json")
    from .rapor import ozet_yaz
    ozet_yaz(ozet, ozet_yolu)
    for p in (video_cikti, olay_yolu, isi_yolu, ozet_yolu):
        print(f"Kaydedildi: {p}")
    return ozet
