"""Tek sporcu ve sabit kamera için üç konili sprint geçiş tahmini."""
import math
from itertools import combinations

import cv2
import numpy as np

from .rapor import csv_yaz, ozet_yaz
from .sporcu import kamera_donusumu
from .temas import adaylar


def koniler(kare):
    h, w = kare.shape[:2]
    maske = cv2.cvtColor(kare, cv2.COLOR_BGR2HSV)
    ton, doyum, parlaklik = cv2.split(maske)
    renk = (((ton <= 40) | (ton >= 170)) & (doyum > 110) & (parlaklik > 130)).astype("uint8")
    aday = []
    for x, y, en, boy, alan in cv2.connectedComponentsWithStats(renk)[2][1:]:
        if not (boy >= max(10, h*.014) and .23 < en/boy < .96 and alan >= 40):
            continue
        parca = renk[y:y+boy, x:x+en]
        if parca[boy//2:].sum() > 1.4*parca[:boy//2].sum():
            aday.append((int(x+en//2), int(y+boy)))
    uc = []
    if len(aday) <= 24:
        for grup in combinations(aday, 3):
            eksen = int(np.ptp([p[1] for p in grup]) > np.ptp([p[0] for p in grup]))
            a, b, c = sorted(grup, key=lambda p: p[eksen])
            boyut = (w, h)[eksen]
            if min(b[eksen]-a[eksen], c[eksen]-b[eksen]) < .04*boyut:
                continue
            if c[eksen]-a[eksen] < (.16 if eksen else .35)*boyut:
                continue
            sapma = abs((b[1]-a[1])*(c[0]-a[0])-(b[0]-a[0])*(c[1]-a[1]))
            if sapma/math.dist(a, c) < max(6, .012*h):
                uc.append((a, b, c))
    if len(uc) != 1:
        raise ValueError("Üç koni tekil seçilemedi. --elle veya --koniler kullanın.")
    return list(uc[0])


def elle_sec(kare, sayi=3):
    sira = "start, orta, bitis" if sayi == 3 else "gecis, donus"
    ad = f"Koni tabanlari: {sira} | R: sifirla | Enter: onay | Esc: iptal"
    oran = min(1, 1100/kare.shape[1], 700/kare.shape[0])
    noktalar = []

    def tikla(tur, x, y, bayrak, veri):
        if tur == cv2.EVENT_LBUTTONDOWN and len(noktalar) < sayi:
            noktalar.append((round(x/oran), round(y/oran)))

    cv2.namedWindow(ad)
    cv2.setMouseCallback(ad, tikla)
    try:
        while True:
            f = cv2.resize(kare, None, fx=oran, fy=oran)
            for x, y in noktalar:
                cv2.circle(f, (round(x*oran), round(y*oran)), 6, (0, 255, 0), 2)
            cv2.imshow(ad, f)
            tus = cv2.waitKey(30) & 255
            if tus == 27 or cv2.getWindowProperty(ad, cv2.WND_PROP_VISIBLE) < 1:
                raise ValueError("Seçim iptal edildi.")
            if tus in (10, 13) and len(noktalar) == sayi:
                return noktalar
            if tus in (82, 114):
                noktalar.clear()
    finally:
        cv2.destroyAllWindows()


def hizala(f, gri, maske):
    m, _ = kamera_donusumu(gri, cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), maske)
    if m is None:
        return f  # Dokusuz arka planda sabit kamera varsayımı.
    h, w = gri.shape
    return cv2.warpAffine(f, cv2.invertAffineTransform(m), (w, h), borderMode=cv2.BORDER_REPLICATE)


def oku(cap, i):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
    ok, f = cap.read()
    if not ok or int(cap.get(cv2.CAP_PROP_POS_FRAMES)) != i+1:
        raise ValueError(f"{i}. kare okunamadı.")
    return f


def taban_adaylari(f, kutu, koni):
    if kutu is None:
        return []
    x, y, w, h = kutu
    bolge = (max(0, x-w//3), y, w*5//3, int(h*1.24))
    return [(a, b, en) for a, b, en in adaylar(f, bolge)
            if not any(abs(a-u) <= .55*en and abs(b-v) <= max(6, .18*en) for u, v in koni)]


def takip(cap, n, ilk, duzelt, kutu, koni=None):
    h, w = ilk.shape[:2]
    if kutu:
        from .sporcu import SporcuTakibi
        x, y, en, boy = kutu
        if min(x, y) < 0 or min(en, boy) < 10 or x+en > w or y+boy > h:
            raise ValueError("Sporcu kutusu görüntü içinde olmalı.")
        takipci = SporcuTakibi(ilk, kutu)
    else:
        # Her pikselin boş parkurdaki rengini zamansal medyanla tahmin et.
        oran = min(1., 960/max(w, h))
        ornek = [cv2.resize(duzelt(oku(cap, int(i))), None, fx=oran, fy=oran)
                 for i in np.linspace(0, n-1, 11)]
        arka = cv2.resize(np.median(ornek, axis=0).astype("uint8"), (w, h))
        del ornek
        k = max(3, min(w, h)//150 | 1)
        ac = np.ones((k, k), "uint8")
        kapat = np.ones((3*k, 3*k), "uint8")
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    iz, tabanlar = [], []
    onceki = None
    for i in range(n):
        ok, f = cap.read()
        if not ok:
            raise ValueError(f"{i}. kare eksik.")
        f = duzelt(f)
        if kutu:
            secim = tuple(map(int, takipci.kutu)) if i == 0 or takipci.adim(f) else None
        else:
            fark = (cv2.absdiff(f, arka).max(axis=2) > 55).astype("uint8")
            fark = cv2.morphologyEx(fark, cv2.MORPH_OPEN, ac)
            fark = cv2.morphologyEx(fark, cv2.MORPH_CLOSE, kapat)
            aday = []
            for x, y, en, boy, alan in cv2.connectedComponentsWithStats(fark)[2][1:].tolist():
                if boy < .065*h or not .12 < en/boy < 1.5 or alan < h*w*.0009:
                    continue
                if onceki and math.dist((x+en/2, y+boy/2), onceki) > max(.12*w, .6*boy):
                    continue
                aday.append((alan, (x, y, en, boy)))
            aday.sort(reverse=True)
            secim = aday[0][1] if aday and (len(aday)==1 or aday[0][0] > 1.5*aday[1][0]) else None
        iz.append(secim)
        if koni:
            tabanlar.append(taban_adaylari(f, secim, koni))
        if secim:
            x, y, en, boy = secim
            onceki = x+en/2, y+boy/2
    return iz, tabanlar


def aci_sec(noktalar, secim):
    a, b, c = noktalar
    dx, dy = abs(c[0]-a[0]), abs(c[1]-a[1])
    if secim == "otomatik":
        secim = "yaklasan" if dy > .25*dx else "yan"
    eksen = int(secim == "yaklasan")
    u, v, z = a[eksen], b[eksen], c[eksen]
    if not (u < v < z or z < v < u):
        raise ValueError("Koniler seçilen ölçüm ekseninde sıralı olmalı.")
    return secim


def yaklasan_gecisler(iz, tabanlar, noktalar, otomatik):
    if otomatik:
        noktalar.sort(key=lambda p: p[1])
    bas, orta, son = [p[1] for p in noktalar]
    if not bas < orta < son or min(orta-bas, son-orta) < 20:
        raise ValueError("Yaklaşan koşuda koniler yukarıdan aşağıya yeterince ayrık olmalı.")
    ilk = [k for k in iz[:5] if k]
    if len(ilk) < 3:
        raise ValueError("Başlangıç kutusu belirsiz. --kutu kullanın.")
    boy = float(np.median([k[3] for k in ilk]))
    if abs(float(np.median([k[1]+k[3] for k in ilk]))-bas) > .35*boy:
        raise ValueError("Sporcu ilk koninin yanında görünmüyor.")

    # Başlangıçta iki tabandan daha yukarıda görüneni arka ayak kabul et.
    ilk_ayak = []
    for kare in tabanlar[:5]:
        yakin = [p for p in kare if abs(p[1]-bas) <= .085*boy]
        if len(yakin) >= 2 and abs(yakin[0][0]-yakin[1][0]) > .07*boy:
            ilk_ayak.append(yakin[1])
    if len(ilk_ayak) < 3:
        raise ValueError("Başlangıçta iki ayakkabı seçilemedi. --kareler kullanın.")
    x, y, en = np.median(ilk_ayak, axis=0)
    arka = []
    for kare in tabanlar:
        p = min(kare, key=lambda q: math.dist((x, y), q[:2]), default=None)
        arka.append(p if p and abs(p[0]-x) <= en and abs(p[1]-y) <= en else None)
    kalkis = next((i for i in range(5, len(arka)-1)
                   if all(p and abs(p[1]-y) <= max(1, .1*en) for p in arka[i-2:i])
                   and all(p and y-p[1] > max(1, .14*en) for p in arka[i:i+2])), None)
    if kalkis is None:
        raise ValueError("Arka ayağın kalkışı izlenemedi. --kareler kullanın.")

    # Geçişi yalnızca gözlenen ayakkabı konumlarından çıkar. Kayıp kareyi atlama.
    on = [k[0] if k else None for k in tabanlar]
    pay = max(2, .025*(son-bas))
    def gecis(ilk_kare, hedef, tolerans):
        for i in range(ilk_kare+1, len(on)-1):
            once, simdi, sonra = on[i-1:i+2]
            if not (once and simdi and sonra):
                continue
            if not (once[1] < hedef-tolerans <= simdi[1]
                    and abs(simdi[1]-hedef) <= max(pay, .4*simdi[2])):
                continue
            if sonra[1] >= hedef-tolerans and math.dist(simdi[:2], sonra[:2]) <= simdi[2]:
                return i
            # Orta koni ayakkabıyla birleşebilir. Hizada ölçülen geçişi
            # iki sonraki karede aynı ayağın ilerlemesiyle doğrula.
            if hedef == orta and i+2 < len(on) and on[i+2]:
                ileri = on[i+2]
                if ileri[1] > hedef and math.dist(simdi[:2], ileri[:2]) <= 2.5*simdi[2]:
                    return i
        raise ValueError("Taban geçişi izlenemedi. --elle veya --kareler kullanın.")

    ara = gecis(kalkis, orta, 0)
    bitis = gecis(ara, son, pay)
    return [kalkis, ara, bitis], [arka[kalkis][:2], on[ara][:2], on[bitis][:2]]


def gecisler(iz, noktalar, otomatik):
    xs = [b[0]+b[2]/2 if b else None for b in iz]
    ilk = [x for x in xs[:5] if x is not None]
    if len(ilk) < 3:
        raise ValueError("İlk karelerde sporcu bulunamadı. --kutu veya --kareler kullanın.")
    x0 = float(np.median(ilk))
    if otomatik and abs(x0-noktalar[-1][0]) < abs(x0-noktalar[0][0]):
        noktalar.reverse()
    bas, orta, son = (p[0] for p in noktalar)
    yon = 1 if son > bas else -1
    uzunluk = abs(son-bas)
    if abs(x0-bas) > .15*uzunluk:
        raise ValueError("Sporcu başlangıç konisinin yanında olmalı. --kutu veya --kareler kullanın.")
    # Başlangıç çizgisinde bekleyen koşucuda sürekli ilk hareketi kullan.
    esik = max(yon*bas, yon*x0 + max(3, uzunluk*.012))
    sonuc = []
    i = 0
    for hedef in (esik, yon*orta, yon*son):
        while i+1 < len(xs):
            if all(x is not None and yon*x >= hedef for x in xs[i:i+2]):
                break
            i += 1
        if i+1 >= len(xs) or i == 0 or xs[i-1] is None:
            raise ValueError("Geçiş güvenilir biçimde izlenemedi. --kutu veya --kareler kullanın.")
        sonuc.append(i)
        i += 1
    return sonuc


def sureler(kareler, zaman, metre):
    a, b, c = kareler
    if not 0 <= a < b < c < len(zaman) or not math.isfinite(metre) or metre <= 0:
        raise ValueError("Üç artan geçerli kare ve pozitif mesafe gerekli.")
    if not all(math.isfinite(t) for t in zaman) or any(y <= x for x, y in zip(zaman, zaman[1:])):
        raise ValueError("Kare zamanları geçersiz.")
    sure = zaman[c]-zaman[a]
    return dict(kareler=kareler, mesafe_m=metre, ilk_yari_s=zaman[b]-zaman[a],
                ikinci_yari_s=zaman[c]-zaman[b], sure_s=sure,
                ortalama_m_s=metre/sure, ortalama_km_sa=3.6*metre/sure)


def analiz(video, hedef, args, zaman=None):
    cap = cv2.VideoCapture(str(video))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if n < 12 or not math.isfinite(fps) or fps <= 0:
            raise ValueError("Video okunamadı veya çok kısa.")
        kaynak = "kare zamanları" if zaman is not None else "sabit FPS varsayımı"
        if zaman is None:
            zaman = [i/fps for i in range(n)]
        if not isinstance(zaman, list) or len(zaman) != n or not all(isinstance(t, (int, float)) for t in zaman):
            raise ValueError("Kayıt ve zaman sayısı farklı.")
        ilk = oku(cap, 0)
        h, w = ilk.shape[:2]
        gri = cv2.cvtColor(ilk, cv2.COLOR_BGR2GRAY)
        maske = np.zeros_like(gri)
        maske[:int(.35*h)] = 255

        def duzelt(f):
            return hizala(f, gri, maske)

        if args.kareler and not (args.elle or args.koniler):
            raise ValueError("Elle geçişlerde koşu yönünü belirtmek için --elle veya --koniler kullanın.")
        if args.elle:
            noktalar = elle_sec(ilk)
        elif args.koniler:
            noktalar = list(zip(args.koniler[::2], args.koniler[1::2]))
        else:
            noktalar = koniler(ilk)
        if not all(0 <= x < w and 0 <= y < h for x,y in noktalar):
            raise ValueError("Koniler görüntü içinde olmalı.")
        aci = aci_sec(noktalar, getattr(args, "aci", "otomatik"))
        derinlik = aci == "yaklasan"
        isaretler = [None]*3
        iz = [None]*n
        kareler = args.kareler
        if not kareler:
            iz, tabanlar = takip(cap, n, ilk, duzelt, args.kutu, noktalar if derinlik else None)
            hedef.mkdir(parents=True, exist_ok=True)
            csv_yaz([dict(kare=i, zaman_s=zaman[i], merkez_x=b[0]+b[2]/2 if b else None,
                          kutu=b, tabanlar=tabanlar[i] if derinlik else None)
                     for i, b in enumerate(iz)], hedef/"takip.csv")
            otomatik = not (args.elle or args.koniler)
            if derinlik:
                kareler, isaretler = yaklasan_gecisler(iz, tabanlar, noktalar, otomatik)
            else:
                kareler = gecisler(iz, noktalar, otomatik)
        rapor = sureler(kareler, zaman, args.mesafe)
        rapor.update(video=str(video), zaman_kaynagi=kaynak, koniler=noktalar, aci=aci,
                     takip="elle" if args.kareler else "CSRT" if args.kutu else "hareketli bölge",
                     yontem="elle" if args.kareler else "ayakkabı hizası" if derinlik else "kutu merkezi",
                     ayakkabi_noktalari=isaretler)
        resimler = []
        for i, (x, y), nokta in zip(kareler, noktalar, isaretler):
            f = duzelt(oku(cap, i))
            if derinlik:
                cv2.line(f, (0, y), (w-1, y), (0, 190, 255), 2)
            else:
                cv2.line(f, (x, 0), (x, h-1), (0, 190, 255), 2)
            if nokta:
                cv2.circle(f, nokta, 9, (0, 0, 255), 2)
            cv2.circle(f, (x,y), 7, (0, 190, 255), 2)
            if iz[i]:
                cv2.rectangle(f, iz[i], (0, 255, 0), 2)
            cv2.putText(f, str(i), (8, 32), 0, 1, (0, 0, 255), 2)
            resimler.append(cv2.resize(f, (480, round(h*480/w))))
    finally:
        cap.release()
    hedef.mkdir(parents=True, exist_ok=True)
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg", cv2.hconcat(resimler))[1].tobytes())
    csv_yaz([rapor], hedef/"parkur.csv")
    ozet_yaz(rapor, hedef/"ozet.json")
    return rapor
