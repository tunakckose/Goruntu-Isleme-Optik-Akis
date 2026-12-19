"""Üç konili mekik için tek sporcunun yön değişimlerini sürele."""
import math
from statistics import median

import cv2
from .ilerleme import bildir
import numpy as np

from .mekik import diziler
from .isik import aydinlat, renk_kazanci
from .rapor import csv_yaz, ozet_yaz
from .yeni_sprint import aci_sec, elle_sec, hizala, koniler, oku, takip
from .aci import parkur_konumu


def ayakkabilar(f, noktalar):
    (x, y), _, (u, v) = noktalar
    dy = v-y
    ust = max(0, round(y-.09*dy))
    alt = min(f.shape[0], round(v+.28*dy))
    maske = (f[ust:alt].max(axis=2) < 125).astype("uint8")
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, np.ones((3,1), "uint8"))
    aday = []
    for a, b, en, boy, alan in cv2.connectedComponentsWithStats(maske)[2][1:].tolist():
        if not .018*dy <= en <= .5*dy or alan < .00018*dy*dy:
            continue
        px, py = a+en/2, ust+b+boy-1
        t = (py-y)/dy
        if abs(px-x-(u-x)*t) > dy*(.19+.57*max(0, t)):
            continue
        if any(math.dist((px,py), p) < dy*r for p,r in zip(noktalar, (.035,.06,.15))):
            continue
        aday.append((px,py))
    return sorted(aday, key=lambda p: -p[1])


def bolge_konumu(x, hizalar):
    # Yalnızca bölge seçimi için kullanılır. Fiziksel mesafe ölçümü değildir.
    a,b,c = hizalar
    return (x-a)/(b-a) if x <= b else 1+(x-b)/(c-b)


def olaylar(iz, hizalar, fps, rota, ayaklar=None, perspektif=False):
    ilk_n = max(3, round(.17*fps))
    if len(iz) < ilk_n or None in iz[:ilk_n]:
        raise ValueError("Çıkış öncesinde sporcu sabit ve görünür olmalı.")
    bas = median(iz[:ilk_n])
    konum = [bolge_konumu(x,hizalar) if x is not None else None for x in iz]
    s = bolge_konumu(bas,hizalar)
    merkez = round(s)
    if merkez not in (0,1,2) or abs(s-merkez) > .2 or max(abs(p-s) for p in konum[:ilk_n]) > .08:
        raise ValueError("Başlangıç konisi belirsiz.")
    tahmin = "5-10-5" if merkez == 1 else "uyarlama"
    if rota not in ("otomatik", tahmin):
        raise ValueError("İstenen rota başlangıç konumuyla uyuşmuyor.")
    uzunluk = max(2, round(.09*fps))
    hareket = [p is not None and abs(p-s) > .05 for p in konum]
    if ayaklar and merkez == 0 and all(len(a)>=2 for a in ayaklar[:ilk_n]):
        # Arkadaki ayakkabının hareketi öndeki sabit ayağın altında kaybolabilir.
        arka = tuple(median(k) for k in zip(*(a[1] for a in ayaklar[:ilk_n])))
        esik = max(3, .01*(hizalar[2]-hizalar[0]))
        for i, aday in enumerate(ayaklar):
            fark = min((math.dist(p,arka) for p in aday), default=math.inf)
            hareket[i] |= esik < fark < 5*esik
    # İlk küçük sallanmayı çıkış saymamak için ardından ilerleme arayın.
    cikis = next(((a,b) for a,b in diziler(hareket, uzunluk)
                  if any(p is not None and abs(p-s) > .18
                         for p in konum[a:a+max(uzunluk,round(.8*fps))])), None)
    if not cikis or cikis[0] < ilk_n:
        raise ValueError("Çıkış hareketi bulunamadı.")
    # Gürültüyü azalt, kayıp karelerde konum uydurma.
    temiz = konum.copy()
    mesafeler = [parkur_konumu(p,hizalar) if p is not None else None for p in iz] if perspektif else konum.copy()
    ilk_konum = parkur_konumu(bas,hizalar) if perspektif else s
    for i in range(1,len(iz)-1):
        if None not in konum[i-1:i+2]:
            temiz[i] = median(konum[i-1:i+2])
            mesafeler[i] = parkur_konumu(median(iz[i-1:i+2]),hizalar) if perspektif else temiz[i]
    # Yön değişimi için fiziksel ilerlemeyi, koni temasında ise gözlenen
    # yerel piksel aralığını kullan. Uzak konide piksel hatası büyütülmesin.
    yon = None
    tepe = None
    donusler = []
    kayip = 0
    for i in range(cikis[0],len(iz)):
        p = temiz[i]
        if p is None:
            kayip += 1
            if kayip > max(2, round(.15*fps)):
                raise ValueError("Takip kesildi. --kareler ile olayları belirtin.")
            continue
        kayip = 0
        if yon is None:
            if abs(mesafeler[i]-ilk_konum) < .35:
                continue
            yon = 1 if p > s else -1
            tepe = i
            rota_no = ([1, 1+yon, 1-yon, 1] if merkez == 1
                       else [merkez, 1, merkez, 2-merkez, merkez])
        if yon*(p-temiz[tepe]) > 0:
            tepe = i
        if yon*(mesafeler[tepe]-mesafeler[i]) < .36:
            continue
        hedef = rota_no[len(donusler)+1]
        if abs(temiz[tepe]-hedef) > .28:
            raise ValueError("Dönüş beklenen koni hizasında değil.")
        # Dönüş bölgesinde geçirilen kesintisiz sürenin ortasını kullan.
        sol = sag = tepe
        while sol > 0 and temiz[sol-1] is not None and yon*(temiz[sol-1]-hedef) >= -.14:
            sol -= 1
        while sag < i and temiz[sag+1] is not None and yon*(temiz[sag+1]-hedef) >= -.14:
            sag += 1
        if sag-sol+1 < 2:
            raise ValueError("Dönüş yalnızca bir karede görüldü.")
        donusler.append((sol+sag)/2)
        yon *= -1
        tepe = i
        if len(donusler) == len(rota_no)-2:
            bitis = [j >= i and q is not None and yon*(q-s) >= -.025
                     for j,q in enumerate(temiz)]
            son = next(diziler(bitis, uzunluk), None)
            if not son or temiz[son[0]-1] is None:
                raise ValueError("Bitiş doğrulanamadı.")
            if any(p is None for p in temiz[i:son[0]]):
                raise ValueError("Son bölümde takip kesildi.")
            return [cikis[0], *donusler, son[0]], rota_no
    raise ValueError("Mekik dönüşleri eksik.")


def hesapla(kareler, zaman, mesafe):
    if len(kareler) not in (4,5) or not 0 <= kareler[0] or kareler[-1] >= len(zaman):
        raise ValueError("Geçerli dört veya beş olay karesi gerekli.")
    if any(a >= b for a,b in zip(kareler,kareler[1:])):
        raise ValueError("Kareler artan sırada olmalı.")
    standart = len(kareler) == 4
    oranlar = (1,2,1) if standart else (1,1,2,2)
    toplam = 5*sum(oranlar) if mesafe is None else mesafe
    if not math.isfinite(toplam) or toplam <= 0:
        raise ValueError("Toplam mesafe pozitif olmalı.")
    t = np.interp(kareler, np.arange(len(zaman)), zaman).tolist()
    bolumler = []
    for i, oran in enumerate(oranlar):
        metre = toplam*oran/sum(oranlar)
        sure = t[i+1]-t[i]
        bolumler.append(dict(bolum=i+1, bas_kare=kareler[i], son_kare=kareler[i+1],
                             mesafe_m=metre, sure_s=sure, ortalama_m_s=metre/sure))
    return dict(rota="5-10-5" if standart else "uyarlama", olay_kareleri=kareler,
                bolumler=bolumler, toplam_s=t[-1]-t[0], nominal_mesafe_m=toplam,
                ortalama_m_s=toplam/(t[-1]-t[0]))


def analiz(video, hedef, args, zaman=None):
    cap = cv2.VideoCapture(str(video))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if n < 12 or not math.isfinite(fps) or fps <= 0:
            raise ValueError("Video okunamadı veya çok kısa.")
        kaynak = "sabit FPS varsayımı"
        if zaman is None:
            zaman = [i/fps for i in range(n)]
        else:
            if (not isinstance(zaman,list) or len(zaman)!=n
                    or not all(isinstance(t,(int,float)) and math.isfinite(t) for t in zaman)
                    or any(a>=b for a,b in zip(zaman,zaman[1:]))):
                raise ValueError("Kare zamanları geçersiz.")
            fps = (n-1)/(zaman[-1]-zaman[0])
            kaynak = "kare zamanları"
        ilk = oku(cap,0)
        h,w = ilk.shape[:2]
        gri = cv2.cvtColor(ilk,cv2.COLOR_BGR2GRAY)
        maske = np.zeros_like(gri)
        maske[:round(.3*h)] = 255

        args.matrisler = {}

        def duzelt(f):
            return hizala(f, gri, maske, args.matrisler, round(cap.get(cv2.CAP_PROP_POS_FRAMES))-1)

        if args.elle:
            noktalar = elle_sec(ilk)
        elif args.koniler:
            noktalar = list(zip(args.koniler[::2],args.koniler[1::2]))
        else:
            noktalar = koniler(ilk)
        if not all(0<=x<w and 0<=y<h for x,y in noktalar):
            raise ValueError("Koniler görüntü içinde olmalı.")
        aci = aci_sec(noktalar,args.aci)
        dik = aci != "yan"
        noktalar.sort(key=lambda p:p[int(dik)])
        hizalar = [p[int(dik)] for p in noktalar]
        if min(np.diff(hizalar)) < 15:
            raise ValueError("Koni hizaları fazla yakın.")
        hedef.mkdir(parents=True, exist_ok=True)
        kutular, ayaklar = [None]*n, []
        if args.kareler:
            kareler = args.kareler
            yontem = "elle seçilen kareler"
        else:
            kazanc = renk_kazanci(ilk)
            if dik and aci != "uzaklasan" and not args.kutu and ayakkabilar(aydinlat(ilk,kazanc),noktalar):
                cap.set(cv2.CAP_PROP_POS_FRAMES,0)
                for i in range(n):
                    bildir("Kareler işleniyor", i+1, n)
                    ok,f = cap.read()
                    if not ok:
                        raise ValueError(f"{i}. kare eksik.")
                    ayaklar.append(ayakkabilar(aydinlat(duzelt(f),kazanc),noktalar))
                iz = [a[0][1] if a else None for a in ayaklar]
                yontem = "ayakkabı hizası"
            else:
                kutular,_ = takip(cap,n,ilk,duzelt,args.kutu,dikey=dik)
                iz = [None if not b else b[1]+b[3] if dik else b[0]+b[2]/2 for b in kutular]
                yontem = "kutu alt kenarı" if dik else "kutu merkezi"
            csv_yaz([dict(kare=i,zaman_s=zaman[i],konum_px=p,
                          koni_konumu=parkur_konumu(p,hizalar) if p is not None else None)
                     for i,p in enumerate(iz)],hedef/"takip.csv")
            try:
                kareler, rota_no = olaylar(iz,hizalar,fps,args.rota,ayaklar,perspektif=dik)
            except ValueError as hata:
                if args.aci in ("uzaklasan","yaklasan"):
                    raise ValueError(f"{hata} İlk koşu yönünü kontrol edin veya Otomatik algıla seçin.") from hata
                raise
            uzak = rota_no[1] < rota_no[0]
            if dik and args.aci in ("yaklasan","uzaklasan") and uzak != (args.aci=="uzaklasan"):
                raise ValueError("İlk koşu yönü seçiminizle uyuşmuyor. Otomatik algıla seçeneğini deneyin.")
            if dik and uzak and aci != "capraz":
                aci = "uzaklasan"
        args.iz = [a[0][:2] if a else None for a in ayaklar] if ayaklar else kutular
        sonuc = hesapla(kareler,zaman,args.mesafe)
        if args.rota not in ("otomatik",sonuc["rota"]):
            raise ValueError("Kare sayısı rota ile uyumsuz.")
        sonuc.update(video=getattr(args,"video_adi",str(video)), koniler=noktalar, aci=aci, aci_secimi=args.aci, yontem=yontem, zaman_kaynagi=kaynak)
        if not args.kareler:
            sonuc["yon"] = "yan" if not dik else "uzaklasan" if uzak else "yaklasan"
            sonuc["koni_sirasi"] = [i+1 for i in rota_no]
        resimler = []
        for j,k in enumerate(kareler):
            i = round(k)
            f = duzelt(oku(cap,i))
            for x,y in noktalar:
                a,b = ((0,y),(w-1,y)) if dik else ((x,0),(x,h-1))
                cv2.line(f,a,b,(0,190,255),2)
            if kutular[i]:
                cv2.rectangle(f,kutular[i],(0,255,0),2)
            if ayaklar and ayaklar[i]:
                cv2.circle(f,tuple(map(round,ayaklar[i][0])),10,(0,255,0),2)
            ad = "Start" if not j else "Bitis" if j==len(kareler)-1 else f"Donus {j}"
            cv2.putText(f,f"{ad} | {i}",(8,32),0,.85,(0,0,255),2)
            resimler.append(cv2.resize(f,(400,round(h*400/w))))
    finally:
        cap.release()
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg",cv2.hconcat(resimler))[1].tobytes())
    csv_yaz(sonuc["bolumler"],hedef/"bolumler.csv")
    ozet_yaz(sonuc,hedef/"ozet.json")
    return sonuc
