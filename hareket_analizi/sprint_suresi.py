"""Sabit çıkışlı sprintte ayak hareketlerinden parkur süresi tahmini."""
import math

import cv2
import numpy as np

from .sporcu import kamera_donusumu
from .temas import adaylar


def sure_ozeti(bas, son, fps, metre, kronometre=None):
    if not 0 <= bas < son or not all(math.isfinite(v) and v > 0 for v in (fps, metre)):
        raise ValueError("Sıralı kareler, pozitif FPS ve mesafe gerekli.")
    sure = (son-bas)/fps
    hiz = metre/sure
    sonuc = dict(baslangic_kare=bas, bitis_kare=son, fps=fps, mesafe_m=metre,
                 baslangic_s=bas/fps, bitis_s=son/fps, sure_s=sure,
                 ortalama_m_s=hiz, ortalama_km_sa=hiz*3.6)
    if kronometre is not None:
        if not math.isfinite(kronometre) or kronometre <= 0:
            raise ValueError("Kronometre süresi pozitif ve sonlu olmalı.")
        sonuc.update(kronometre_s=kronometre, sure_farki_s=sure-kronometre,
                     referans_m_s=metre/kronometre,
                     mutlak_hiz_hatasi_yuzde=100*abs(kronometre/sure-1))
    return sonuc


def gecis(durumlar):
    """İki kare önce ve sonra doğrulanmış tek geçişi seç."""
    aday = [i for i in sorted(durumlar)
            if [durumlar.get(j) for j in range(i-2, i+2)] == [False, False, True, True]]
    if len(aday) != 1:
        raise ValueError("Geçiş belirsiz. Kontrol için --kareler kullanın.")
    return aday[0]


def otomatik_kareler(oku, ayar, olcumler):
    ilk, son = olcumler[0], olcumler[-1]
    uzunluk = 2*ayar["aralik_m"]
    if (ilk["konum_m"] is None or son["konum_m"] is None or
            ilk["konum_m"] > .25 or son["konum_m"] < uzunluk-.25):
        raise ValueError("Her iki koninin 25 cm yakınında temas bulunamadı.")
    x, y = ayar["arka_ayak"]
    bitis = oku(son["kare"])[1] @ [son["taban_x"], son["taban_y"], 1]
    kalkis, inis = {}, {}
    for i in range(max(0, ilk["kare"]-6), ilk["kare"]+7):
        kare, ters = oku(i)
        noktalar = [ters @ [a, b, 1] for a, b, _ in adaylar(kare, (x-74, y-139, 125, 175))]
        # Kayıp ayakkabıyı kalkış sayma.
        yakin = [v for u, v in noktalar if abs(u-x) <= 10 and abs(v-y) <= 12]
        if yakin:
            kalkis[i] = max(yakin) < y-1.5
    for i in range(max(0, son["kare"]-6), son["kare"]+3):
        kare, ters = oku(i)
        u, v = son["taban_x"], son["taban_y"]
        kutu = (max(0, u-170), v-419, 340, 450)
        noktalar = [ters @ [a, b, 1] for a, b, _ in adaylar(kare, kutu)]
        yakin = [p for p in noktalar if abs(p[0]-bitis[0]) < 75 and abs(p[1]-bitis[1]) < 80]
        if yakin:
            inis[i] = any(np.linalg.norm(p-bitis) <= 4 for p in yakin)
    return gecis(kalkis), gecis(inis)


def parkur_suresi(video, veri, hedef, kareler=None, kronometre=None):
    ayar = veri["kalibrasyon"]
    cap = cv2.VideoCapture(str(video))
    try:
        ok, kare = cap.read()
        if not ok:
            raise ValueError("Sprint videosu okunamadı.")
        gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
        maske = np.zeros_like(gri)
        maske[:ayar["sabit_arka_plan_alt_y"]] = 255

        def oku(i):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, f = cap.read()
            if not ok or int(cap.get(cv2.CAP_PROP_POS_FRAMES)) != i+1:
                raise ValueError(f"{i}. kare okunamadı.")
            m, _ = kamera_donusumu(gri, cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), maske)
            if m is None:
                raise ValueError(f"{i}. karede kamera hareketi düzeltilemedi.")
            return f, cv2.invertAffineTransform(m)

        bas, son = kareler or otomatik_kareler(oku, ayar, veri["olcumler"])
        sonuc = sure_ozeti(bas, son, veri["fps"], 2*ayar["aralik_m"], kronometre)
        sonuc["yontem"] = "elle seçilen kareler" if kareler else "arka ayak kalkışı ve son taban teması başlangıcı"
        satirlar = []
        for i, koni, etiket in [(bas, 0, "Start"), (son, 2, "Finis")]:
            x, y = ayar["koni_tabanlari"][koni]
            h, w = gri.shape
            resimler = []
            for j in (max(0, i-1), i, min(i+1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT))-1)):
                f, ters = oku(j)
                f = cv2.warpAffine(f, ters, (w, h))
                egim = ayar["enine_egim"]
                cv2.line(f, (0, round(y-egim*x)), (w, round(y+egim*(w-x))), (0, 190, 255), 1)
                sol = min(max(0, x-160), w-320)
                parca = f[y-200:y+60, sol:sol+320].copy()
                cv2.putText(parca, f"{etiket} {j}", (10, 26), 0, .7, (0, 0, 0), 2)
                if j == i:
                    cv2.rectangle(parca, (1, 1), (318, 258), (0, 210, 0), 3)
                resimler.append(parca)
            satirlar.append(np.hstack(resimler))
        (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg", np.vstack(satirlar))[1].tobytes())
        return sonuc
    finally:
        cap.release()
