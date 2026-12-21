"""Sabit kamerada beş koninin tek tek merkeze taşınmasını sürele."""
import math
from statistics import median

import cv2
from .ilerleme import bildir
import numpy as np

from .rapor import csv_yaz, ozet_yaz
from .spider import nesneler
from .isik import aydinlat, renk_kazanci
from .yeni_sprint import oku


def sabit_iz(iz, koni, pencere):
    """Yavaş kamera kaymasına izin ver, koni yer değiştirince dur."""
    renk, x, y, boy = koni
    gecmis = [(x, y)]
    son = 0
    nokta = (x, y)
    for i, kare in enumerate(iz[1:], 1):
        merkez = tuple(median(k) for k in zip(*gecmis[-pencere:]))
        aday = [(u,v) for r,u,v,h in kare if r == renk and h >= .45*boy
                and math.dist((u,v), merkez) <= max(4, .095*boy)]
        if aday:
            nokta = min(aday, key=lambda p: math.dist(p, merkez))
            gecmis.append(nokta)
            son = i
        elif i-son >= pencere:
            # Sporcu duran koniyi örtebilir. Yakında aynı renk yeniden
            # görünürse hareketin bittiğini bir pencere boyunca doğrula.
            if i-son > 12*pencere:
                break
            for r,u,v,h in kare:
                if r != renk or math.dist((u,v),merkez) > .45*boy:
                    continue
                seri = iz[i:i+pencere]
                if len(seri)==pencere and all(
                    any(rr==renk and math.dist((xx,yy),(u,v)) <= max(4,.1*boy)
                        for rr,xx,yy,_ in k) for k in seri):
                    nokta = (u,v)
                    gecmis = [nokta]
                    son = i
                    break
    if son < pencere or son+pencere >= len(iz):
        raise ValueError("Koni hareketi belirsiz. Başta ve sonda koniler sabit görünmeli.")
    return son, renk, nokta


def sabit_adaylar(kareler, fps):
    pencere = max(3, round(.17*fps))
    if len(kareler) < pencere:
        return []
    return [p for p in kareler[0] if sum(
        any(q[0]==p[0] and math.dist(p[1:3],q[1:3]) <= max(4,.15*p[3]) for q in kare)
        for kare in kareler[:pencere]) >= math.ceil(.8*pencere)]


def hedefler(kare, kazanc):
    return nesneler(aydinlat(kare, kazanc), tam=True)


def ilk_hedefler(cap, fps):
    """Geçici renk lekelerini ilk karelerdeki sabit hedeflerden ayır."""
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    seri = []
    for i in range(max(3, round(.17*fps))):
        ok, f = cap.read()
        if not ok:
            break
        if not i:
            kazanc = renk_kazanci(f)
        seri.append(hedefler(f, kazanc))
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    return sabit_adaylar(seri, fps)


def tasimalar(iz, fps):
    pencere = max(3, round(.17*fps))
    ters = iz[::-1]
    ilk, son_koniler = sabit_adaylar(iz,fps), sabit_adaylar(ters,fps)
    if len(ilk) != 5 or len(son_koniler) != 5:
        raise ValueError("Başta ve sonda beş ayrı sabit sarı/kırmızı koni gerekli. --kareler kullanılabilir.")
    # Merkeze toplanan koniler ilk dizilimden daha dar bir alanda olmalı.
    def aciklik(kare):
        return max(math.dist(a[1:3], b[1:3]) for a in kare for b in kare)
    if aciklik(son_koniler) >= .75*aciklik(ilk):
        raise ValueError("Son karede konilerin merkeze toplandığı doğrulanamadı.")
    alis = sorted(sabit_iz(iz, p, pencere) for p in ilk)
    birakma = sorted(sabit_iz(ters, p, pencere) for p in son_koniler)[::-1]
    sonuc = []
    onceki = -1
    for (a, renk, p), (b, diger, q) in zip(alis, birakma):
        al, son = a+1, len(iz)-1-b
        if renk != diger or not onceki < al < son:
            raise ValueError("Alış ve bırakma sırası eşleşmedi. --kareler kullanın.")
        sonuc.append((al, son, renk, p, q))
        onceki = son
    return sonuc


def cikis(cap, iz, ilk_alis, fps):
    """Zemine yakın görüntü noktalarındaki kalıcı hareketi ara."""
    ilk = cv2.cvtColor(oku(cap,0), cv2.COLOR_BGR2GRAY)
    koniler = sabit_adaylar(iz,fps)
    boy = median(k[3] for k in koniler)
    ys = [k[2] for k in koniler]
    maske = np.zeros_like(ilk)
    # Uzak koninin hizasında el veya diz hareketini çıkış sayma.
    # Merkezdeki ayaklar için tipik taban yüksekliğini esas al.
    ust = max(min(ys)-.1*boy, median(ys)-.65*boy)
    maske[max(0, int(ust)):int(max(ys)+.7*boy)] = 255
    noktalar = cv2.goodFeaturesToTrack(ilk, 500, .01, max(3, boy*.06), mask=maske)
    if noktalar is None:
        raise ValueError("Çıkış hareketi seçilemedi. --bas-kare kullanın.")
    pencere = max(2, round(.1*fps))
    boyut = max(17, min(21, round(boy/3) | 1))
    seri = 0
    for i in range(1, ilk_alis):
        ok, f = cap.read()
        if not ok:
            raise ValueError("Çıkış karesi okunamadı.")
        gri = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        yeni, durum, hata = cv2.calcOpticalFlowPyrLK(ilk, gri, noktalar, None, winSize=(boyut,boyut))
        fark = (yeni-noktalar).reshape(-1,2)
        iyi = (durum.ravel()==1) & (hata.ravel()<25)
        if iyi.sum() < 4:
            seri = 0
            continue
        fark = fark[iyi]-np.median(fark[iyi], axis=0)
        hareket = np.linalg.norm(fark, axis=1) > max(4, .16*boy)
        seri = seri+1 if hareket.sum() >= 3 else 0
        if seri >= pencere:
            return i-pencere+1
    raise ValueError("Çıkış hareketi belirlenemedi. --bas-kare kullanın.")


def hesapla(bas, olaylar, zaman, mesafe=None):
    if len(olaylar) != 5 or not 0 <= bas < len(zaman):
        raise ValueError("Başlangıç ve beş taşıma gerekli.")
    turlar = []
    onceki = bas
    for no, (al, son, renk, p, q) in enumerate(olaylar, 1):
        if not onceki < al < son < len(zaman):
            raise ValueError("Kareler video içinde ve artan sırada olmalı.")
        turlar.append(dict(tur=no, renk=None if renk is None else ("kırmızı" if renk else "sarı"),
                           bas_kare=onceki, alis_kare=al, merkez_kare=son,
                           alisa_kadar_s=zaman[al]-zaman[onceki], tasima_s=zaman[son]-zaman[al],
                           tur_s=zaman[son]-zaman[onceki]))
        onceki = son
    toplam = zaman[onceki]-zaman[bas]
    sonuc = dict(bas_kare=bas, bitis_kare=onceki, toplam_s=toplam, turlar=turlar)
    if mesafe is not None:
        if not math.isfinite(mesafe) or mesafe <= 0:
            raise ValueError("Toplam mesafe pozitif olmalı.")
        sonuc.update(nominal_mesafe_m=mesafe, ortalama_m_s=mesafe/toplam)
    return sonuc


def kontrol(cap, olaylar, bas, hedef_adi="Alis"):
    def resim(i, ad, p=None):
        f = oku(cap,i)
        if p:
            cv2.circle(f,p,max(8,round(min(f.shape[:2])*.032)),(0,255,0),3)
        oran = min(440/f.shape[1], 400/f.shape[0])
        f = cv2.resize(f,None,fx=oran,fy=oran)
        f = cv2.copyMakeBorder(f,32,0,0,0,cv2.BORDER_CONSTANT)
        cv2.putText(f,f"{ad} {i}",(6,23),0,.55,(255,255,255),1,cv2.LINE_AA)
        return f
    satirlar = [cv2.hconcat([resim(bas,"Start"),resim(olaylar[-1][1],"Bitis")])]
    for no,(al,son,_,p,q) in enumerate(olaylar,1):
        satirlar.append(cv2.hconcat([resim(al,f"{no} {hedef_adi}",p),resim(son,f"{no} Merkez",q)]))
    return cv2.vconcat(satirlar)


def analiz(video, hedef, args, zaman=None):
    cap = cv2.VideoCapture(str(video))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if n < 11 or not math.isfinite(fps) or fps <= 0:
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
        mod = getattr(args,"spider_mod","koni")
        if mod == "otomatik":
            mod = "koni" if len(ilk_hedefler(cap, fps))==5 else "yon"
            cap.set(cv2.CAP_PROP_POS_FRAMES,0)
        if mod == "yon":
            from . import spider_yon
            hedef.mkdir(parents=True,exist_ok=True)
            if args.mesafe is not None:
                raise ValueError("Yön koşusunda toplam mesafe yerine beş tek yön mesafesini girin.")
            return spider_yon.analiz(cap,n,fps,zaman,hedef,args)
        if getattr(args, "ters", False) or getattr(args, "mesafeler", None):
            raise ValueError("Hedef sırası ve tek yön mesafeleri için Yön koşusu seçin.")
        if len(args.kareler or []) not in (0,11):
            raise ValueError("Koni taşıma için 11 olay karesi gerekli.")
        if args.kareler:
            bas = args.kareler[0]
            olaylar = [(a,b,None,None,None) for a,b in zip(args.kareler[1::2],args.kareler[2::2])]
            yontem = "elle seçilen kareler"
        else:
            iz = []
            for i in range(n):
                bildir("Kareler işleniyor", i+1, n)
                ok, f = cap.read()
                if not ok:
                    raise ValueError(f"{i}. kare okunamadı.")
                if not i:
                    kazanc = renk_kazanci(f)
                iz.append(hedefler(f, kazanc))
            args.nesneler = [[(x,y) for _,x,y,_ in kare] for kare in iz]
            olaylar = tasimalar(iz,fps)
            bas = args.bas_kare
            if bas is None:
                bas = cikis(cap,iz,olaylar[0][0],fps)
            yontem = "otomatik koni takibi"
        sonuc = hesapla(bas,olaylar,zaman,args.mesafe)
        sonuc.update(video=getattr(args,"video_adi",str(video)), zaman_kaynagi=kaynak, yontem=yontem,
                     cikis_kaynagi="elle" if args.kareler or args.bas_kare is not None else "optik akış")
        tablo = kontrol(cap,olaylar,bas)
    finally:
        cap.release()
    hedef.mkdir(parents=True,exist_ok=True)
    csv_yaz(sonuc["turlar"],hedef/"turlar.csv")
    ozet_yaz(sonuc,hedef/"ozet.json")
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg",tablo)[1].tobytes())
    return sonuc
