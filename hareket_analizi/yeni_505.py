"""Sabit kamera, tek sporcu ve tek dönüş için iki konili 505."""
import math

import cv2
from .ilerleme import bildir
import numpy as np

from .ceviklik505 import sureler, temaslar, zaman_ozeti
from .rapor import csv_yaz, ozet_yaz
from .yeni_sprint import elle_sec, hizala, oku, takip
from .destek import tahmin
from .aci import parkur_acisi


def koniler_505(f, esnek=False):
    h, w = f.shape[:2]
    ton, s, v = cv2.split(cv2.cvtColor(f, cv2.COLOR_BGR2HSV))
    renkler = [((ton < 10) | (ton > 170)) & (s > (85 if esnek else 110)) & (v > (90 if esnek else 130)),
               (ton >= 18) & (ton <= 45) & (s > 60) & (v > (100 if esnek else 140))]
    noktalar = []
    for renk in renkler:
        aday = []
        for x, y, en, boy, alan in cv2.connectedComponentsWithStats(renk.astype("uint8"))[2][1:].tolist():
            if boy < max(10, .012*h) or not .22 < en/boy < 1 or alan < 40:
                continue
            bolge = renk[y:y+boy, x:x+en]
            if bolge[boy//2:].sum() > 1.35*bolge[:boy//2].sum():
                aday.append((alan, (x+en//2, y+boy)))
        aday.sort(reverse=True)
        if not aday or (len(aday)>1 and aday[0][0] < 1.6*aday[1][0]):
            if not aday and not esnek:
                return koniler_505(f, True)
            raise ValueError("Kırmızı geçiş ve sarı dönüş konisini görüntüden işaretleyin.")
        noktalar.append(aday[0][1])
    return noktalar


def taban(f, kapi, donus, arka):
    # Koni sırasının iki yanında, görüntü derinliğine göre genişleyen koridor.
    x, y = kapi
    dx, dy = donus[0]-x, donus[1]-y
    ust = max(0, round(y-.27*dy))
    alt = min(f.shape[0], round(donus[1]+.22*dy))
    maske = (f[ust:alt].max(axis=2) < 125).astype("uint8")
    # İlk karede sporcu kapıdan uzaktayken görülen koyu zemin detaylarını ele.
    maske[arka[ust:alt] != 0] = 0
    aday = []
    for a, b, en, boy, alan in cv2.connectedComponentsWithStats(maske)[2][1:].tolist():
        if not .03*dy <= en <= .46*dy or alan < .00055*dy*dy:
            continue
        u, v = a+en/2, ust+b+boy-1
        t = (v-y)/dy
        if abs(u-x-dx*t) > dy*(.43+.39*max(0, t)):
            continue
        # Yakın koninin koyu tabanı iki parçaya ayrılabilir.
        if math.dist((u, v), kapi) < .09*dy or math.dist((u, v), donus) < .19*dy:
            continue
        aday.append((u, v))
    return max(aday, key=lambda p: p[1], default=None)


def yan_kareler(iz, kapi, donus, uzak=False):
    bas, son = kapi[int(uzak)], donus[int(uzak)]
    merkez = [None if b is None else b[1]+b[3] if uzak else b[0]+b[2]/2 for b in iz]
    konum = [None if p is None else (p-bas)/(son-bas) for p in merkez]
    gecisler = []
    for i in range(2, len(iz)-1):
        pencere = konum[i-2:i+2]
        if None in pencere:
            continue
        a, b, c, d = pencere
        if (max(a,b) <= 0 < min(c,d)) or (min(a,b) > 0 >= max(c,d)):
            gecisler.append((i-1-b/(c-b), c > b))
    if len(gecisler) != 2 or not gecisler[0][1] or gecisler[1][1]:
        raise ValueError("İki yönlü kapı geçişi bulunamadı. --kutu veya --kareler kullanın.")
    bas, son = (g[0] for g in gecisler)
    aralik = range(math.ceil(bas), math.floor(son)+1)
    if any(konum[i] is None for i in aralik):
        raise ValueError("Dönüş sırasında takip kesildi.")
    tepe = max(konum[i] for i in aralik)
    yakin = [i for i in aralik if konum[i] >= tepe-.025]
    if (not .88 <= tepe <= 1.2 or yakin[-1]-yakin[0]+1 != len(yakin)
            or yakin[0] <= aralik.start or yakin[-1] >= aralik.stop-1
            or (len(yakin) == 1 and min(konum[yakin[0]-1], konum[yakin[-1]+1]) < tepe-.1)):
        raise ValueError("Tek bir dönüş doğrulanamadı.")
    return bas, (yakin[0]+yakin[-1])/2, son


def analiz(video, hedef, args, zaman=None):
    cap = cv2.VideoCapture(str(video))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if n < 12 or not math.isfinite(fps) or fps <= 0:
            raise ValueError("Video okunamadı veya çok kısa.")
        kaynak = "sabit FPS varsayımı"
        if zaman is not None:
            if (not isinstance(zaman, list) or len(zaman) != n
                    or not all(isinstance(t, (int, float)) and math.isfinite(t) for t in zaman)
                    or any(a >= b for a,b in zip(zaman, zaman[1:]))):
                raise ValueError("Kare zamanları geçersiz.")
            kaynak = "kare zamanları"
            fps = (n-1)/(zaman[-1]-zaman[0])
        ilk = oku(cap, 0)
        h, w = ilk.shape[:2]
        gri = cv2.cvtColor(ilk, cv2.COLOR_BGR2GRAY)
        maske = np.zeros_like(gri)
        maske[:int(.35*h)] = 255

        args.matrisler = {}

        def duzelt(f):
            return hizala(f, gri, maske, args.matrisler, round(cap.get(cv2.CAP_PROP_POS_FRAMES))-1)

        if args.elle:
            kapi, donus = elle_sec(ilk, 2)
        elif args.koniler:
            kapi, donus = tuple(args.koniler[:2]), tuple(args.koniler[2:])
        else:
            kapi, donus = koniler_505(ilk)
        if not all(0 <= x < w and 0 <= y < h for x,y in (kapi, donus)):
            raise ValueError("Koniler görüntü içinde olmalı.")
        dx, dy = abs(kapi[0]-donus[0]), donus[1]-kapi[1]
        aci = parkur_acisi([kapi, donus], args.aci)
        uzak = aci != "yan" and dy < 0
        if (aci == "yan" and dx < .12*w) or (aci != "yan" and abs(dy) < max(30, .08*h)):
            raise ValueError("Geçiş ve dönüş konileri birbirine çok yakın. Koni tabanlarını kontrol edin.")
        if args.aci in ("yaklasan","uzaklasan") and uzak != (args.aci == "uzaklasan"):
            raise ValueError("Dönüş konisi seçilen yönle uyuşmuyor. Geçiş için kırmızı, dönüş için sarı koni kullanın ve Otomatik algıla seçin.")
        if uzak and aci != "capraz":
            aci = "uzaklasan"
        if aci != "yan" and not uzak and args.kutu:
            raise ValueError("Yaklaşan 505 koşusunda gelişmiş ayarlardaki sporcu kutusunu boş bırakın.")
        hedef.mkdir(parents=True, exist_ok=True)
        iz, ayaklar = [None]*n, [None]*n
        if args.kareler:
            if args.kareler[-1] >= n:
                raise ValueError("Çıkış karesi video dışında.")
            sonuc = zaman_ozeti(args.kareler, fps, zaman, args.mesafe)
            yontem = "elle seçilen kareler"
        elif aci == "yan" or uzak:
            iz, _ = takip(cap, n, ilk, duzelt, args.kutu, dikey=uzak)
            csv_yaz([dict(kare=i, kutu=b) for i,b in enumerate(iz)], hedef/"takip.csv")
            sonuc = zaman_ozeti(yan_kareler(iz, kapi, donus, uzak), fps, zaman, args.mesafe)
            yontem = "kutu alt kenarı" if uzak else "takip kutusu merkezi"
        else:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            arka = (ilk.max(axis=2) < 125).astype("uint8")
            arka = cv2.dilate(arka, np.ones((5, 5), np.uint8))
            for i in range(n):
                bildir("Kareler işleniyor", i+1, n)
                ok, kare = cap.read()
                if not ok:
                    raise ValueError(f"{i}. kare eksik.")
                ayaklar[i] = taban(duzelt(kare), kapi, donus, arka)
            dizi = temaslar(ayaklar, max(2, .02*dy), max(2, round(.1*fps)))
            if not dizi:
                raise ValueError("Sabit ayakkabı teması bulunamadı.")
            csv_yaz(dizi, hedef/"temaslar.csv")
            sonuc = sureler(dizi, fps, kapi[1], donus[1], zaman, args.mesafe)
            yontem = "taban temasları arasında doğrusal geçiş tahmini"
        args.iz = iz if any(iz) else ayaklar
        secim = getattr(args, "destek", "otomatik")
        taraf = tahmin(cap, sonuc, fps) if secim == "otomatik" else secim
        sonuc.update(video=getattr(args,"video_adi",str(video)), aci=aci, kapi=kapi, donus=donus, yontem=yontem,
                     aci_secimi=args.aci, yon="yan" if aci=="yan" else "uzaklasan" if uzak else "yaklasan",
                     zaman_kaynagi=kaynak, destek_ayagi=taraf,
                     ayak_kaynagi="Poz tahmini" if secim=="otomatik" else "Elle seçildi")
        resimler = []
        for anahtar, (x,y) in zip(("giris_kare","donus_orta_kare","cikis_kare"), (kapi,donus,kapi)):
            i = round(sonuc[anahtar])
            f = duzelt(oku(cap, i))
            a, b = ((0,y),(w-1,y)) if aci != "yan" else ((x,0),(x,h-1))
            cv2.line(f, a, b, (0,190,255), 2)
            if ayaklar[i]:
                cv2.circle(f, tuple(map(round, ayaklar[i])), 10, (0,255,0), 2)
            if iz[i]:
                cv2.rectangle(f, iz[i], (0,255,0), 2)
            cv2.putText(f, str(i), (8,32), 0, 1, (0,0,255), 2)
            resimler.append(cv2.resize(f, (480, round(h*480/w))))
    finally:
        cap.release()
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg", cv2.hconcat(resimler))[1].tobytes())
    csv_yaz([{k:v for k,v in sonuc.items() if k!="video"}], hedef/"parkur.csv")
    ozet_yaz(sonuc, hedef/"ozet.json")
    return sonuc
