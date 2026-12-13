"""Sporcu hareket analizi: bağımsız Lucas–Kanade / Farneback karşılaştırması.

Proje köküne kaydedin. Doğrudan çalıştırınca videolar/Videolar listelenir.
  python optik_akis.py
  python optik_akis.py --video videolar/plank.mp4 --baslangic 2.6 --bitis 35.2
Penceresiz kullanım (orijinal video koordinatlarında x y genişlik yükseklik):
  python optik_akis.py --video videolar/plank.mp4 --roi 110 225 195 80 --penceresiz

ROI sabittir; otomatik sporcu takibi veya kamera telafisi yapılmaz.
Hızlar orijinal görüntünün piksel/saniye birimindedir. m/s ölçülmez.
Sabit kare aralığı varsayılır. Ağır çekimde dosya zaman çizelgesi kullanılır.
MediaPipe ve model dosyası bu sürüm için gerekli değildir.
"""
from pathlib import Path
import argparse
import csv
import json
import math
import time

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent
YONTEMLER = ("lk", "farneback")
ALANLAR = ("n", "dx_px_s", "dy_px_s", "medyan_hiz_px_s",
           "baskin_hiz_px_s", "hareket_orani", "tutarlilik", "yon", "hesap_ms")


def video_sec():
    klasorler = [p for p in (KOK / "videolar", KOK / "Videolar") if p.is_dir()]
    dosyalar = sorted({p.resolve() for k in klasorler for p in k.iterdir()
                       if p.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv"}},
                      key=lambda p: p.name.casefold())
    if not dosyalar:
        raise ValueError("Video yok. --video ile dosya yolunu belirtin.")
    for i, p in enumerate(dosyalar, 1):
        print(f"{i} - {p.name}")
    while True:
        cevap = input("Video numarası (Q: çıkış): ").strip()
        if cevap.lower() == "q":
            raise SystemExit(0)
        if cevap.isdigit() and 1 <= int(cevap) <= len(dosyalar):
            return dosyalar[int(cevap) - 1]
        print("Listeden geçerli bir numara yazın.")


def roi_dogrula(roi, sekil):
    x, y, w, h = map(int, roi)
    H, W = sekil[:2]
    if x < 0 or y < 0 or w < 8 or h < 8 or x + w > W or y + h > H:
        raise ValueError(f"ROI görüntü sınırlarında ve en az 8x8 olmalı. Video: {W}x{H}")
    return x, y, w, h


def roi_sec(kare):
    # Yalnız seçim önizlemesi küçültülür; analiz orijinal çözünürlüktedir.
    oran = min(1.0, 960 / kare.shape[0], 1200 / kare.shape[1])
    onizleme = cv2.resize(kare, None, fx=oran, fy=oran)
    ad = "Govdeyi secin | ENTER: onay | C: iptal"
    secim = cv2.selectROI(ad, onizleme, False, False)
    cv2.destroyWindow(ad)
    roi = tuple(int(round(v / oran)) for v in secim)
    return roi_dogrula(roi, kare.shape)


def lucas_kanade(onceki, simdiki, roi):
    x, y, w, h = roi
    maske = np.zeros_like(onceki)
    maske[y:y+h, x:x+w] = 255
    p0 = cv2.goodFeaturesToTrack(onceki, mask=maske, maxCorners=250,
                                qualityLevel=0.01, minDistance=5, blockSize=7)
    bos = np.empty((0, 2), dtype=np.float32)
    if p0 is None:
        return bos, bos
    ayar = dict(winSize=(21, 21), maxLevel=3,
                criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    p1, st1, _ = cv2.calcOpticalFlowPyrLK(onceki, simdiki, p0, None, **ayar)
    if p1 is None or st1 is None:
        return bos, bos
    # İleri-geri tutarlılık: hatalı eşleşmeleri ele.
    pgeri, st2, _ = cv2.calcOpticalFlowPyrLK(simdiki, onceki, p1, None, **ayar)
    if pgeri is None or st2 is None:
        return bos, bos
    a, b, geri = p0.reshape(-1, 2), p1.reshape(-1, 2), pgeri.reshape(-1, 2)
    H, W = onceki.shape
    uygun = ((st1.ravel() == 1) & (st2.ravel() == 1)
             & np.isfinite(b).all(axis=1) & np.isfinite(geri).all(axis=1)
             & (np.linalg.norm(geri-a, axis=1) < 0.75)
             & (b[:, 0] >= 0) & (b[:, 0] < W)
             & (b[:, 1] >= 0) & (b[:, 1] < H))
    return a[uygun], (b-a)[uygun]


def farneback(onceki, simdiki, roi):
    # Akış tam karede hesaplanır, ölçüm aynı sabit ROI'den alınır.
    akis = cv2.calcOpticalFlowFarneback(onceki, simdiki, None,
                                       0.5, 3, 21, 3, 5, 1.2, 0)
    x, y, w, h = roi
    yy, xx = np.mgrid[y:y+h, x:x+w]
    p = np.column_stack((xx.ravel(), yy.ravel())).astype(np.float32)
    v = akis[y:y+h, x:x+w].reshape(-1, 2)
    uygun = np.isfinite(v).all(axis=1)
    return p[uygun], v[uygun]


def ozetle(vektorler, fps, esik):
    # Veri yokluğu sıfır hız olarak gösterilmez.
    bos = {k: float("nan") for k in ALANLAR}
    bos.update(n=len(vektorler), yon="OLCUM YOK")
    if len(vektorler) < 5:
        return bos
    buyukluk = np.linalg.norm(vektorler, axis=1)
    dx, dy = np.median(vektorler, axis=0)
    baskin = float(np.hypot(dx, dy))
    tutarlilik = float(np.clip(np.linalg.norm(np.sum(vektorler, axis=0)) /
                               (np.sum(buyukluk) + 1e-12), 0, 1))
    medyan = float(np.median(buyukluk))
    if medyan < esik:
        yon = "BELIRGIN HAREKET YOK"
    elif baskin < esik or tutarlilik < 0.3:
        yon = "KARISIK YON"
    else:
        aci = math.degrees(math.atan2(-dy, dx)) % 360
        yon = ("SAG", "SAG-YUKARI", "YUKARI", "SOL-YUKARI", "SOL",
               "SOL-ASAGI", "ASAGI", "SAG-ASAGI")[int((aci+22.5)//45) % 8]
    return dict(n=len(vektorler), dx_px_s=float(dx*fps), dy_px_s=float(dy*fps),
                medyan_hiz_px_s=medyan*fps, baskin_hiz_px_s=baskin*fps,
                hareket_orani=float(np.mean(buyukluk >= esik)),
                tutarlilik=tutarlilik, yon=yon, hesap_ms=float("nan"))


def panel_ciz(kare, roi, noktalar, vektorler, olcum, baslik, zaman, esik):
    panel = cv2.copyMakeBorder(kare, 116, 0, 0, 0, cv2.BORDER_CONSTANT)
    x, y, w, h = roi
    cv2.rectangle(panel, (x, y+116), (x+w, y+h+116), (0, 220, 255), 2)
    # Farneback yoğun alanını sadece çizim sırasında seyrekleştir.
    adim = max(1, math.ceil(len(noktalar)/200))
    for p, v in zip(noktalar[::adim], vektorler[::adim]):
        if np.linalg.norm(v) < esik:
            continue
        bas = np.rint(p + [0, 116]).astype(int)
        son = np.rint(p + v*5 + [0, 116]).astype(int)
        cv2.arrowedLine(panel, tuple(bas), tuple(son), (70, 255, 100), 1, tipLength=0.3)
    hiz = olcum["medyan_hiz_px_s"]
    metin = f"Medyan akis: {hiz:.2f} px/s" if math.isfinite(hiz) else "Olcum yok"
    satirlar = [f"{baslik} | t={zaman:.2f} s", metin, olcum["yon"],
                f"N={olcum['n']} | Q: durdur | Oklar: 5x"]
    for i, s in enumerate(satirlar):
        cv2.putText(panel, s, (10, 23+i*26), cv2.FONT_HERSHEY_SIMPLEX,
                    0.50, (245, 245, 245), 1, cv2.LINE_AA)
    return panel


def grafik_kaydet(satirlar, hedef):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = [r["zaman_s"] for r in satirlar]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), constrained_layout=True)
    grafikler = [("medyan_hiz_px_s", "Medyan yerel akış hızı", "piksel/s"),
                 ("dy_px_s", "Baskın düşey hız (+ aşağı)", "piksel/s"),
                 ("hareket_orani", "Eşiği aşan örneklerin oranı", "oran (0–1)"),
                 ("hesap_ms", "Algoritma süresi (çizim hariç)", "ms/kare çifti")]
    for ax, (alan, baslik, birim) in zip(axes.flat, grafikler):
        for yontem, ad in (("lk", "Lucas–Kanade"), ("farneback", "Farneback")):
            ax.plot(t, [r[f"{yontem}_{alan}"] for r in satirlar], label=ad,
                    linewidth=0.9, alpha=0.85)
        ax.set(title=baslik, xlabel="Video zamanı (s)", ylabel=birim)
        ax.grid(alpha=0.2)
        ax.legend(fontsize=8)
    fig.suptitle("Optik akış karşılaştırması — aynı sabit analiz alanı\n"
                 "Yöntemlerin örneklediği noktalar farklıdır; sonuçlar doğruluk puanı değildir.")
    fig.savefig(hedef, dpi=160)
    plt.close(fig)


def analiz(video_yolu, hedef, roi=None, baslangic=0.0, bitis=None,
           penceresiz=False, esik=0.15, fps_duzelt=None):
    video_yolu, hedef = Path(video_yolu), Path(hedef)
    cap = cv2.VideoCapture(str(video_yolu))
    writer = None
    satirlar = []
    durum = "tamamlandi"
    try:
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
        hedef.mkdir(parents=True, exist_ok=True)
        temel = hedef / f"{video_yolu.stem}_optik_akis"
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
            simdiki = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
            kayit = dict(kare=indeks, zaman_s=zaman)
            paneller = []
            for ad, fonksiyon, etiket in (("lk", lucas_kanade, "Lucas-Kanade"),
                                          ("farneback", farneback, "Farneback")):
                t0 = time.perf_counter()
                noktalar, vektorler = fonksiyon(onceki, simdiki, roi)
                ms = (time.perf_counter()-t0)*1000
                olcum = ozetle(vektorler, fps, esik)
                olcum["hesap_ms"] = ms
                kayit.update({f"{ad}_{k}": v for k, v in olcum.items()})
                paneller.append(panel_ciz(kare, roi, noktalar, vektorler,
                                          olcum, etiket, zaman, esik))
            birlesik = np.hstack(paneller)
            writer.write(birlesik)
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
        if writer is not None:
            writer.release()
        if not penceresiz:
            cv2.destroyAllWindows()

    csv_yolu = Path(f"{temel}.csv")
    with csv_yolu.open("w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        for r in satirlar:
            yazici.writerow({k: "" if isinstance(v, float) and not math.isfinite(v)
                             else v for k, v in r.items()})
    grafik_yolu = Path(f"{temel}_grafik.png")
    grafik_kaydet(satirlar, grafik_yolu)
    ozet = dict(video=str(video_yolu), durum=durum, genislik=W, yukseklik=H,
                dosya_fps=dosya_fps if math.isfinite(dosya_fps) else None,
                analiz_fps=fps, baslangic_kare=ilk, ilk_olcum_s=satirlar[0]["zaman_s"],
                son_olcum_s=satirlar[-1]["zaman_s"], kare_cifti=len(satirlar),
                roi=list(roi), esik_piksel_kare=esik, yontemler={})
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
    ozet_yolu = Path(f"{temel}_ozet.json")
    ozet_yolu.write_text(json.dumps(ozet, ensure_ascii=False, indent=2, allow_nan=False),
                         encoding="utf-8")
    for p in (video_cikti, csv_yolu, grafik_yolu, ozet_yolu):
        print(f"Kaydedildi: {p}")
    return ozet


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--video", type=Path)
    p.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    p.add_argument("--baslangic", type=float, default=0)
    p.add_argument("--bitis", type=float)
    p.add_argument("--esik", type=float, default=0.15, help="piksel/kare; başlangıç değeri")
    p.add_argument("--fps", type=float, help="Dosya FPS değerini bilinen sabit FPS ile düzelt")
    p.add_argument("--penceresiz", action="store_true")
    p.add_argument("--cikti", type=Path, default=KOK / "sonuclar" / "optik_akis")
    args = p.parse_args()
    try:
        analiz(args.video or video_sec(), args.cikti, args.roi, args.baslangic,
               args.bitis, args.penceresiz, args.esik, args.fps)
    except (ValueError, cv2.error, OSError) as hata:
        raise SystemExit(f"Analiz tamamlanamadı: {hata}") from hata


if __name__ == "__main__":
    main()
