"""Yandan çekilmiş sıçrama ve renkli üst giyilen salon parkurları."""
import math

import cv2
from .ilerleme import bildir
import numpy as np

from .rapor import csv_yaz
from .yeni_sprint import oku


DOSYALAR = {
    "cmj": "CMJ.mp4",
    "lateral": "lateral shuffle 2.mp4",
    "kombine": "lateral shuffle+10m sprint.mp4",
    "shuttle": "shuttle run.mp4",
}
ADET = {"serbest":tuple(range(2,21)), "cmj": tuple(range(2, 21, 2)), "lateral": (9,), "kombine": (3,), "shuttle": (4,)}
BOLUMLER = {
    "kombine": ["Yan adım", "Sprint"],
    "shuttle": ["İlk koniye", "Karşı koniye", "Merkeze dönüş"],
    "lateral": ["Arka uzun", "Sol kısa", "Ön uzun", "Sağ kısa",
                "Sağ kısa dönüş", "Ön uzun dönüş", "Sol kısa dönüş", "Arka uzun dönüş"],
}


def parkur(test, uzunluk=None, ikinci=None):
    if test in ("cmj","serbest"):
        return []
    a = uzunluk if uzunluk is not None else (5.25 if test == "lateral" else 5.)
    if test == "shuttle":
        return [a, 2*a, a]
    b = ikinci if ikinci is not None else (2.06 if test == "lateral" else 10.)
    return [a, b] if test == "kombine" else [a, b, a, b, b, a, b, a]


def hesapla(test, kareler, t, metre):
    if (len(kareler) not in ADET[test] or not 0 <= kareler[0] < kareler[-1] < len(t)
            or any(a >= b for a, b in zip(kareler, kareler[1:]))):
        raise ValueError("Olayları video içinde artan kare sırasıyla seçin.")
    r = dict(olay_kareleri=kareler, salon=True)
    if test == "serbest":
        r["bolumler"] = [dict(bolum=i, ad=f"{i}. bölüm", bas_kare=a, bitis_kare=b, sure_s=t[b]-t[a])
                         for i,(a,b) in enumerate(zip(kareler,kareler[1:]),1)]
        r.update(toplam_s=t[kareler[-1]]-t[kareler[0]],rota=f"{len(kareler)-1} bölüm")
        return r
    if test == "cmj":
        atlamalar = []
        for no, (a, b) in enumerate(zip(kareler[::2], kareler[1::2]), 1):
            sure = t[b]-t[a]
            if not .08 <= sure <= 1.2:
                raise ValueError("Uçuş süresi beklenen aralıkta değil. Ayrılma ve iniş karelerini kontrol edin.")
            katsayi = 100*9.80665/8
            yukseklik = katsayi*sure**2
            komsu = b+1 if b+1 < len(t) else b-1
            fark = abs(katsayi*(t[komsu]-t[a])**2-yukseklik)
            atlamalar.append(dict(tekrar=no, ayrilma_kare=a, inis_kare=b, ucus_s=sure,
                                  yukseklik_cm=yukseklik, bir_kare_farki_cm=fark))
        en = max(atlamalar, key=lambda k:k["ucus_s"])
        r.update(sicramalar=atlamalar, sure_s=en["ucus_s"], en_iyi_cm=en["yukseklik_cm"],
                 ortalama_cm=sum(k["yukseklik_cm"] for k in atlamalar)/len(atlamalar),
                 en_iyi_tekrar=en["tekrar"])
    else:
        satirlar = []
        for i, (a, b) in enumerate(zip(kareler, kareler[1:])):
            sure = t[b]-t[a]
            satirlar.append(dict(bolum=i+1, ad=BOLUMLER[test][i], bas_kare=a, bitis_kare=b,
                                 sure_s=sure, mesafe_m=metre[i], ortalama_m_s=metre[i]/sure))
        toplam = t[kareler[-1]]-t[kareler[0]]
        r.update(bolumler=satirlar, toplam_s=toplam, mesafe_m=round(sum(metre), 6),
                 ortalama_m_s=sum(metre)/toplam, rota=" + ".join(f"{m:g}" for m in metre))
    return r


def taban(f):
    h, w = f.shape[:2]
    maske = cv2.inRange(f, (0, 0, 0), (57, 57, 57))
    aday = [(alan, x+en//2, y+boy) for x,y,en,boy,alan in
            cv2.connectedComponentsWithStats(maske)[2][1:].tolist()
            if y > h*.5 and w*.2 < x+en/2 < w*.82 and alan > w*h*.0009
            and en > w*.04 and boy > h*.012]
    return list(max(aday)[1:]) if aday else None


def seri(iz, eksen, fps):
    p = np.array([q[eksen] if q else np.nan for q in iz])
    iyi = np.flatnonzero(np.isfinite(p))
    if len(iyi) < fps or iyi[0] > .1*fps or np.max(np.diff(iyi), initial=0) > .16*fps:
        raise ValueError("Takip kesildi. Olayları videodan seçin.")
    p = np.interp(np.arange(iyi[-1]+1), iyi, p[iyi])
    r = max(1, round(.018*fps))
    return np.median(np.lib.stride_tricks.sliding_window_view(np.pad(p,r,mode="edge"),2*r+1),axis=1)


def sicramalar(iz, fps, h):
    """Yer seviyesini her sıçramanın iki yanında ayrı tahmin et."""
    y = seri(iz, 1, fps)
    pencere = round(.48*fps)
    tolerans = max(2, .0035*h)
    olay = []
    for i in range(1,len(y)-1):
        if not y[i-1] > y[i] <= y[i+1]:
            continue
        sol = y[max(0,i-pencere):i]
        sag = y[i+1:i+pencere+1]
        if min(len(sol),len(sag)) < .15*fps:
            continue
        once, sonra = np.percentile(sol,85), np.percentile(sag,85)
        if min(once,sonra)-y[i] < .035*h or abs(once-sonra) > .04*h:
            continue
        a = i-len(sol)+int(np.flatnonzero(sol >= once-tolerans)[-1])+1
        b = i+1+int(np.flatnonzero(sag >= sonra-tolerans)[0])
        if not .14*fps <= b-a <= .95*fps or (olay and a <= olay[-1]+.12*fps):
            continue
        if np.max(np.abs(np.diff(y[a-1:b+1]))) > .035*h or min(y[a:b]) != y[i]:
            continue
        if any(z is None for z in iz[a-1:b+1]):
            raise ValueError("Sıçrama sırasında ayak takibi kesildi. Kareleri elle işaretleyin.")
        olay.extend([a,b])
    if not olay:
        raise ValueError("Taban takibi doğrulanamadı.")
    return olay


def isaretler(f, test):
    if test in ("cmj","serbest"):
        return []
    h, w = f.shape[:2]
    ton, s, v = cv2.split(cv2.cvtColor(f,cv2.COLOR_BGR2HSV))
    sari = (s>95)&(v>125)&(ton>=19)&(ton<=42)
    kirmizi = (s>180)&(v>130)&((ton>172)|(ton<6))
    aday = []
    for maske in [sari,kirmizi]:
        for x,y,en,boy,alan in cv2.connectedComponentsWithStats(maske.astype("uint8"))[2][1:].tolist():
            if (y > .55*h and .028*h < boy < .17*h and .18 < en/boy < .78
                    and alan > .00012*w*h and en < .04*w):
                aday.append([x+en//2,y+boy])
    return sorted(aday)


def govde(f):
    ton, s, v = cv2.split(cv2.cvtColor(f,cv2.COLOR_BGR2HSV))
    m = ((ton>=14)&(ton<=38)&(s>120)&(v>85)).astype("uint8")
    aday = [(a,x+en/2,y+boy/2) for x,y,en,boy,a in
            cv2.connectedComponentsWithStats(m)[2][1:].tolist()
            if boy > .052*f.shape[0] and en < 2*boy and en > .28*boy and a > .0008*f.size/3]
    return list(max(aday)[1:]) if aday else None


def donusler(x, bas, yon, fark):
    tepe = bas
    olay = []
    for i in range(bas+1, len(x)):
        if yon*(x[i]-x[tepe]) > 0:
            tepe = i
        if yon*(x[tepe]-x[i]) >= fark:
            # Eşit konumda geçirilen süre varsa merkezini al.
            a = b = tepe
            while a > bas and abs(x[a-1]-x[tepe]) <= .04*fark:
                a -= 1
            while b < i and abs(x[b+1]-x[tepe]) <= .04*fark:
                b += 1
            olay.append((a+b)//2)
            yon *= -1
            tepe = i
    return olay


def gecis(x, a, b, hedef, yon):
    for i in range(a+1, b+1):
        if yon*(x[i-1]-hedef) < 0 <= yon*(x[i]-hedef):
            return i
    raise ValueError("Koni geçişi görülmedi. Olay karelerini elle seçin.")


def kosu(test, iz, fps, w, koniler):
    # İlk poz geç bulunabilir. Yalnız başlangıç öncesi sabit bekleyişi
    # doğrulayabiliyorsak boş kareleri atla ve özgün kare numaralarını koru.
    iyi = np.flatnonzero([bool(p) for p in iz])
    if not len(iyi):
        raise ValueError("Sporcu bulunamadı. Olayları videodan seçin.")
    baslar = iyi[1:][np.diff(iyi) > .16*fps]
    ilk = int(baslar[-1] if len(baslar) else iyi[0])
    if ilk:
        once = [p[0] for p in iz[:ilk+round(.35*fps)] if p]
        if ilk > 2*fps or len(once) < .25*fps or np.ptp(once) > .055*w:
            raise ValueError("Takip kesildi. Olayları videodan seçin.")
        return [i+ilk for i in kosu(test, iz[ilk:], fps, w, koniler)]
    x = seri(iz, 0, fps)
    yon = -1 if test == "lateral" else 1
    uygun = np.flatnonzero(yon*(x-np.median(x[:round(.2*fps)])) > .09*w)
    if not len(uygun):
        raise ValueError("İlk hareket bulunamadı. Olay karelerini elle seçin.")
    i = int(uygun[0])
    adim = max(2,round(.12*fps))
    # İlk sürekli hareketin öncesindeki son sabit aralığı ara.
    while i > adim and yon*(x[i]-x[i-adim]) > .005*w:
        i -= 1
    if i <= adim:
        raise ValueError("Çıkıştan önce sabit bekleyin veya kareleri elle seçin.")
    bas = i
    tepeler = donusler(x,bas,yon,.065*w)
    beklenen = {"shuttle":2, "kombine":1, "lateral":5}[test]
    if len(tepeler) != beklenen:
        raise ValueError("Parkur dönüşleri eşleşmedi. Olayları videodan seçin.")
    if test == "shuttle":
        sag, sol = tepeler
        orta = min(koniler, key=lambda q:abs(q[0]-x[bas]))[0] if koniler else x[bas]
        if abs(orta-x[bas]) > .09*w or min(x[sag]-orta,orta-x[sol]) < .22*w:
            raise ValueError("Merkez ve uç konileri kontrol edin.")
        return [bas,sag,sol,gecis(x,sol,len(x)-1,orta,1)]
    if test == "kombine":
        son = [u for u,_ in koniler if u < .23*w]
        if len(son)!=1 or x[tepeler[0]]-x[bas] < .22*w:
            raise ValueError("Soldaki bitiş konisi veya dönüş bulunamadı. Olayları videodan seçin.")
        return [bas,tepeler[0],gecis(x,tepeler[0],len(x)-1,son[0],-1)]
    if len(koniler)!=4:
        raise ValueError("Dikdörtgenin dört konisi gerekli. Olayları videodan seçin.")
    sol, sag = koniler[1][0], koniler[2][0]
    if sag-sol < .4*w or abs(x[bas]-sag)>.12*w:
        raise ValueError("Arka köşeleri kontrol edin.")
    ilk = gecis(x,bas,tepeler[0],sol,-1)
    geri = gecis(x,tepeler[-1],len(x)-1,sol,1)
    bitis = gecis(x,geri,len(x)-1,sag,1)
    return [bas,ilk,*tepeler,geri,bitis]


def kayma(cap, n, fps):
    """Küçük ötelemeleri ilk karenin dış bölgelerine göre ölç."""
    from .sporcu import kamera_donusumu
    cap.set(cv2.CAP_PROP_POS_FRAMES,0)
    deger, kare = [], []
    for i in range(n):
        bildir("Kamera hareketi ölçülüyor", i+1, n)
        ok, f = cap.read()
        if not ok:
            raise ValueError("Sabitleme sırasında kare okunamadı.")
        if i % max(1, round(fps/24)) and i != n-1:
            continue
        gri = cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
        h,w = gri.shape
        if not i:
            ilk = gri
            maske = np.full_like(gri,255)
            maske[h//5:9*h//10,w//5:4*w//5] = 0
            delta = np.zeros(2)
        else:
            m,_ = kamera_donusumu(ilk,gri,maske)
            if m is None or np.linalg.norm(m[:,:2]-np.eye(2)) > .025:
                raise ValueError("Sabitleme güvenilir değil. Sabitlemeyi kapatıp olayları elle seçin.")
            delta = (m[:,:2]-np.eye(2)) @ [w/2,h/2]+m[:,2]
            if np.linalg.norm(delta) > .06*min(w,h):
                raise ValueError("Kamera çok hareketli. Olayları elle seçin.")
        kare.append(i)
        deger.append(delta)
    return np.column_stack([np.interp(np.arange(n),kare,kolon) for kolon in np.array(deger).T])


def yonlu_kosu(test, iz, fps, w, koniler):
    x = np.asarray([q[0] for q in iz if q])
    if len(x) < 2:
        raise ValueError("Sporcu bulunamadı.")
    fark = x-np.median(x[:max(1,round(.2*fps))])
    hareket = np.flatnonzero(np.abs(fark) > .09*w)
    ters = bool(len(hareket) and (fark[hareket[0]] > 0) == (test=="lateral"))
    if ters:
        iz = [[w-1-q[0],q[1]] if q else None for q in iz]
        koniler = sorted([[w-1-x,y] for x,y in koniler])
    return kosu(test,iz,fps,w,koniler), ters


def analiz(video, hedef, args, zaman):
    test = args.salon
    cap = cv2.VideoCapture(str(video))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if n < 3 or not math.isfinite(fps) or fps <= 0:
            raise ValueError("Video süresi veya kare hızı yetersiz.")
        t = zaman if zaman is not None else [i/fps for i in range(n)]
        fps = (n-1)/(t[-1]-t[0])
        ilk = oku(cap,0)
        h,w = ilk.shape[:2]
        koniler = [] if test=="serbest" else isaretler(ilk,test)
        ters = False
        sabit = getattr(args,"sabitle",False) and not args.kareler
        kareler = args.kareler
        yontem = "Elle seçim"
        if not kareler and test == "cmj":
            from . import cmj
            kareler, iz, yontem = cmj.analiz(cap, t, fps, taban, sicramalar, args)
            args.iz = iz
        elif not kareler:
            yontem = "Sarı üst takibi"
            cap.set(cv2.CAP_PROP_POS_FRAMES,0)
            iz = []
            for i in range(n):
                bildir("Kareler işleniyor", i+1, n)
                ok,f = cap.read()
                if not ok:
                    raise ValueError(f"{i}. kare okunamadı.")
                iz.append(govde(f))
            fark = kayma(cap,n,fps) if sabit else None
            def duzelt(iz):
                return [(p-d).tolist() if p else None for p,d in zip(iz,fark)] if sabit else iz
            try:
                if getattr(args,"odak",None):
                    raise ValueError("Seçilen sporcuyu izle")
                kareler, ters = yonlu_kosu(test,duzelt(iz),fps,w,koniler)
                if any(not iz[i] for i in kareler):
                    raise ValueError("Olay sırasında takip kesildi.")
            except ValueError:
                from .poz_izle import pozlar
                try:
                    iz = pozlar(cap, n, fps, args=args)
                except (ImportError, OSError, RuntimeError, AttributeError) as hata:
                    raise ValueError("Gövde takibi yapılamadı. Olayları videodan seçin.") from hata
                kareler, ters = yonlu_kosu(test,duzelt(iz),fps,w,koniler)
                if any(not iz[i] for i in kareler):
                    raise ValueError("Olay sırasında takip kesildi. Kareleri elle seçin.")
                yontem = "Omuz ve kalça takibi"
            args.iz = iz
        metre = parkur(test,args.mesafe,args.ikinci)
        r = hesapla(test,kareler,t,metre)
        if test=="serbest" and args.mesafe is not None:
            r.update(mesafe_m=args.mesafe, ortalama_m_s=args.mesafe/r["toplam_s"])
        r.update(isaretler=koniler, yontem=yontem, ters_parkur=ters, salon_sabitleme=sabit)
        hedef.mkdir(parents=True,exist_ok=True)
        paneller = []
        for no,k in enumerate(kareler):
            f = oku(cap,k)
            if not args.kareler:
                cv2.circle(f,tuple(map(round,iz[k])),max(6,w//75),(70,255,120),2)
            gen = 270 if test=="cmj" else 400
            panel = cv2.resize(f,(gen,max(1,round(h*gen/w))),interpolation=cv2.INTER_AREA)
            panel = cv2.copyMakeBorder(panel,34,0,0,0,cv2.BORDER_CONSTANT)
            ad = ("Inis" if no%2 else "Ayrilma") if test=="cmj" else f"Olay {no+1}"
            cv2.putText(panel,f"{ad}  {k}",(10,23),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),1,cv2.LINE_AA)
            paneller.append(panel)
        cols = 2 if len(paneller)%2==0 else 3
        while len(paneller) % cols:
            paneller.append(np.zeros_like(paneller[0]))
        tablo = np.vstack([np.hstack(paneller[i:i+cols]) for i in range(0,len(paneller),cols)])
        (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg",tablo)[1].tobytes())
        if test == "cmj":
            csv_yaz(r["sicramalar"],hedef/"sicramalar.csv")
        else:
            csv_yaz(r["bolumler"],hedef/"bolumler.csv")
        return r
    finally:
        cap.release()
