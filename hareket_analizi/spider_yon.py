import cv2
from .ilerleme import bildir
import numpy as np


from .isik import aydinlat, renk_kazanci
from .rapor import csv_yaz, ozet_yaz


def izle(cap,n):
    """İlk karedeki belirgin giysi rengini izleyip arka plan kaymasını çıkar."""
    onceki = None
    son = None
    konum = []
    ofset = np.zeros(2)
    kaymalar = []
    for i in range(n):
        bildir("Kareler işleniyor", i+1, n)
        ok,f=cap.read()
        if not ok:
            raise ValueError(f"{i}. kare okunamadı.")
        h,w=f.shape[:2]
        oran=min(1.,860/w)
        if oran<1:
            f=cv2.resize(f,None,fx=oran,fy=oran)
        h,w=f.shape[:2]
        if not i:
            kazanc = renk_kazanci(f)
        f = aydinlat(f, kazanc)
        gri=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
        if onceki is not None:
            maske=np.full_like(gri,255)
            if son is not None:
                cv2.circle(maske,tuple(son.astype(int)),round(.22*h),0,-1)
            a=cv2.goodFeaturesToTrack(onceki,180,.01,12,mask=maske)
            if a is None or len(a)<10:break
            b,st,hata=cv2.calcOpticalFlowPyrLK(onceki,gri,a,None)
            sec=(st[:,0]==1)&(hata[:,0]<25)
            if sec.sum()<10:break
            delta=np.median((b-a)[sec,0],axis=0)
            if np.linalg.norm(delta)>.05*h:break
            ofset+=delta
        onceki=gri
        t,s,l=cv2.split(cv2.cvtColor(f,cv2.COLOR_BGR2HSV))
        if i==0:
            uy=(s>110)&(l>70)
            uy[:int(.25*h)]=False
            uy[int(.87*h):]=False
            uy[:,:int(.2*w)]=False
            uy[:,int(.8*w):]=False
            bolgeler=cv2.connectedComponentsWithStats(uy.astype("uint8"))[2][1:].tolist()
            if not bolgeler:
                raise ValueError("Sporcu için ayırt edici renk bulunamadı. Olay karelerini elle girin.")
            x,y,en,boy,_=max(bolgeler,key=lambda x:x[-1])
            renk=int(np.median(t[y:y+boy,x:x+en][uy[y:y+boy,x:x+en]]))

        fark=np.abs(t.astype(int)-renk)
        m=((np.minimum(fark,180-fark)<=14)&(s>105)&(l>65)).astype("uint8")
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
        aday=[]
        for x,y,en,boy,alan in cv2.connectedComponentsWithStats(m)[2][1:].tolist():
            p=np.array([x+en/2,y+boy/2])
            if son is None and np.linalg.norm(p-[w*.5,h*.5])>.35*h:continue
            if son is not None and np.linalg.norm(p-son)>.12*h:continue
            if alan>=h*w*.0001:aday.append((alan,p))
        if aday:
            son=max(aday,key=lambda a:a[0])[1]
            konum.append(son-ofset)
        else:
            konum.append([np.nan,np.nan])
        kaymalar.append(ofset.copy())
    return np.array(konum),np.array(kaymalar),oran,h

def olay_bul(iz,kayma,h,fps,bas=None):
    """Eğilme ve yön değişimlerinden sırayla hedef ve merkez anları öner."""
    hata = "Hedef ve merkez sırası belirlenemedi. Elle 9 veya 11 olay karesi girin."
    if len(iz)<round(5*fps):
        raise ValueError(hata)
    # Kayıt sonundaki ani kamera çevirmesini ölçüme katma.
    kopma=np.flatnonzero(np.linalg.norm(np.diff(kayma,axis=0),axis=1)>.03*h)
    son=int(kopma[0])+1 if len(kopma) else len(iz)
    p=iz[:son].copy()
    iyi=np.flatnonzero(np.isfinite(p[:,0]))
    if len(iyi)<.9*son or np.max(np.diff(iyi),initial=0)>.2*fps:
        raise ValueError(hata)
    for k in range(2):
        p[:,k]=np.interp(np.arange(son),iyi,p[iyi,k])
    r=max(1,round(.065*fps))
    p=np.array([np.median(p[max(0,i-r):i+r+1],axis=0) for i in range(son)])
    y=p[:,1]
    w=max(3,round(.33*fps))
    k=max(2,round(.23*fps))
    aday=[]
    for i in range(k,son-k):
        if y[i]<=y[i-1] or y[i]<max(y[i-k:i+k+1]):
            continue
        # İki tarafta aynı yönde hızlı koşu sürüyorsa bu bir adım salınımıdır.
        dx1=p[i,0]-p[i-k,0]
        dx2=p[i+k,0]-p[i,0]
        if dx1*dx2>0 and min(abs(dx1),abs(dx2))>.06*h:
            continue
        sol=y[i]-min(y[max(0,i-w):i])
        sag=y[i]-min(y[i+1:i+w+1])
        # Yatay yön de tersine döndüğünde, eğilmeden yavaş doğrulan
        # sporcunun iki yanını biraz daha uzun bir aralıkta doğrula.
        if min(sol, sag) <= .003*h and dx1*dx2 < 0 and max(abs(dx1), abs(dx2)) > .016*h:
            uzun = round(.47*fps)
            sol = y[i] - min(y[max(0, i-uzun):i])
            sag = y[i] - min(y[i+1:i+uzun+1])
        if min(sol,sag)>.003*h and max(sol,sag)>.008*h:
            aday.append((sol+sag,i))
    sec=[]
    for _,i in sorted(aday,reverse=True):
        if all(abs(j-i)>.8*fps for j in sec):
            sec.append(i)
    sec.sort()
    if len(sec)!=10:
        raise ValueError(hata)
    # Yatay dönüşte konumun yön değiştirdiği kare eğilmenin tepesinden farklı olabilir.
    for j,i in enumerate(sec):
        x=p[:,0]
        once=x[i]-x[max(0,i-w)]
        sonra=x[min(son-1,i+w)]-x[i]
        if once*sonra<0 and max(abs(once),abs(sonra))>.045*h:
            tepe=np.argmax if once>0 else np.argmin
            sec[j]=int(i-k+tepe(x[i-k:i+k+1]))
    merkez=p[sec[1::2]]
    if np.max(np.linalg.norm(merkez-np.median(merkez,axis=0),axis=1))>.33*h:
        raise ValueError(hata)
    if any(np.linalg.norm(p[a]-p[b])<.035*h for a,b in zip(sec,sec[1:])):
        raise ValueError(hata)
    if bas is None and sec[0]>fps*.8:
        # Tam kayıtta başlangıçta merkezde bekleme ve ardından sürekli hareket ara.
        ref=np.median(p[:k],axis=0)
        uzaklik=np.linalg.norm(p-ref,axis=1)
        if np.linalg.norm(ref-np.median(merkez,axis=0))<.2*h and max(uzaklik[:k])<.025*h:
            bas=next((i for i in range(k,sec[0]-r) if min(uzaklik[i:i+r+1])>.025*h),None)
    if bas is not None:
        if not 0<=bas<sec[0]:
            raise ValueError("Başlangıç ilk hedeften önce olmalı.")
        return [bas]+sec,None
    return sec[1:],sec[0]


YONLER=["Yakın yan","Yakın çapraz","Ön orta","Uzak çapraz","Uzak yan"]


def hesapla(kareler,zaman,ters=False,mesafeler=None):
    if (len(kareler) not in (9,11) or not 0<=kareler[0]<kareler[-1]<len(zaman)
            or any(a>=b for a,b in zip(kareler,kareler[1:]))):
        raise ValueError("Merkez ve hedefler için artan sırada 9 veya 11 kare girin.")
    adlar=YONLER[::-1] if ters else YONLER
    eksik=len(kareler)==9
    turlar=[]
    for no,i in enumerate(range(0,len(kareler)-1,2),1):
        a,b,c=kareler[i:i+3]
        gidis=zaman[b]-zaman[a]
        donus=zaman[c]-zaman[b]
        sira=no-1+int(eksik)
        tur=dict(tur=no,yon=adlar[sira],bas_kare=a,hedef_kare=b,merkez_kare=c,
                 gidis_s=gidis,donus_s=donus,tur_s=gidis+donus)
        if mesafeler:
            m=mesafeler[sira]
            tur.update(tek_yon_m=m,gidis_m_s=m/gidis,donus_m_s=m/donus,ortalama_m_s=2*m/(gidis+donus))
        turlar.append(tur)
    toplam=zaman[kareler[-1]]-zaman[kareler[0]]
    rota="Uzak başlangıç" if ters else "Yakın başlangıç"
    sonuc=dict(rota=f"Yön koşusu · {rota} · {len(turlar)} tur",spider_mod="yon",
               bas_kare=kareler[0],bitis_kare=kareler[-1],olay_kareleri=kareler,
               toplam_s=toplam,turlar=turlar,eksik_ilk_tur=eksik,
               en_kisa=min(turlar,key=lambda t:t["tur_s"])["yon"],
               en_uzun=max(turlar,key=lambda t:t["tur_s"])["yon"])
    if mesafeler:
        m=sum(t["tek_yon_m"]*2 for t in turlar)
        sonuc.update(nominal_mesafe_m=m,ortalama_m_s=m/toplam)
    return sonuc


def analiz(cap,n,fps,zaman,hedef,args):
    from .yeni_spider import kontrol
    ilk_hedef=None
    kareler=args.kareler
    if not kareler:
        cap.set(cv2.CAP_PROP_POS_FRAMES,0)
        iz,kayma,oran,h=izle(cap,n)
        kareler,ilk_hedef=olay_bul(iz,kayma,h,fps,args.bas_kare)
        args.iz=[(p/oran).tolist() if np.isfinite(p).all() else None for p in iz+kayma]
        args.iz.extend([None]*(n-len(args.iz)))
        csv_yaz([dict(kare=i,zaman_s=zaman[i],x=p[0] if p else None,y=p[1] if p else None)
                 for i,p in enumerate(args.iz)],hedef/"takip.csv")
    sonuc=hesapla(kareler,zaman,getattr(args,"ters",False),getattr(args,"mesafeler",None))
    sonuc.update(video=args.video_adi,yontem="Elle seçilen kareler" if args.kareler else "Giysi rengi ve arka plan hareketi",
                 zaman_kaynagi="kare zamanları")
    if ilk_hedef is not None:
        sonuc.update(ilk_hedef_kare=ilk_hedef,ilk_donus_s=zaman[kareler[0]]-zaman[ilk_hedef])
    olaylar=[(b,c,None,None,None) for b,c in zip(kareler[1::2],kareler[2::2])]
    tablo=kontrol(cap,olaylar,kareler[0],hedef_adi="Hedef")
    csv_yaz(sonuc["turlar"],hedef/"turlar.csv")
    ozet_yaz(sonuc,hedef/"ozet.json")
    (hedef/"gecisler.jpg").write_bytes(cv2.imencode(".jpg",tablo)[1].tobytes())
    return sonuc
