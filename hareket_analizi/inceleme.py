"""Video zamanları, ölçüm uyarıları ve tarayıcıda oynatılan takip katmanı."""
import json
from statistics import median

import numpy as np
import av
import cv2

from .pist import kamera_kontrol


def damgalar(video, n):
    try:
        with av.open(str(video)) as kaynak:
            akis = kaynak.streams.video[0]
            # B karelerinin paket sırası gösterim sırasından farklı olabilir.
            t = sorted(float(p.pts*p.time_base) for p in kaynak.demux(akis) if p.pts is not None)
    except (av.FFmpegError, OSError, IndexError):
        return None
    if len(t) != n or n < 2 or any(b <= a for a,b in zip(t,t[1:])):
        return None
    return [x-t[0] for x in t]


def degisken(t):
    dt = [b-a for a,b in zip(t,t[1:])]
    adim = median(dt)
    return any(abs(x-adim) > max(.0011, .04*adim) for x in dt)


def incele(video, hedef, args, r, t, kaynak):
    uyari = []
    r["zaman_kaynagi"] = kaynak
    r["ortalama_fps"] = round((len(t)-1)/(t[-1]-t[0]), 3)
    if kaynak == "sabit FPS varsayımı":
        uyari.append("Kare zamanları okunamadı. Sabit FPS varsayıldı. Süreyi bağımsız ölçümle kontrol edin.")
    dt = [b-a for a,b in zip(t,t[1:])]
    if max(dt) > 1.8*median(dt):
        uyari.append("Kayıtta uzun kare aralığı var. Geçiş anında görüntü atlanmış olabilir.")
    if r.get("sicramalar"):
        uyari.append("Yükseklik uçuş süresinden tahmin edilir. Kalkış ve inişte vücut konumu farklıysa yükseklik sapabilir. Ayak temaslarını kontrol edin.")
    elif r.get("salon"):
        uyari.append("Parkur mesafeleri girilen değerlere dayanır. Çıkış, dönüş ve bitiş karelerini doğrulayın.")
    if r.get("iki_kare"):
        uyari.append("Süre elle seçilen iki kare arasındadır. Mesafe ve video oynatma hızını ayrıca doğrulayın.")
    if r.get("spider_mod")=="yon":
        uyari.append("Yön adları seçilen hedef sırasına dayanır. Hedef ve merkeze dönüş anlarını görüntülerle doğrulayın.")
        if r.get("eksik_ilk_tur"):
            uyari.append("İlk çıkış ölçülemedi. Toplam yalnızca dört tam gidiş-dönüşü kapsar.")
    if r.get("kosu_hatti"):
        uyari.append("Çift duba ölçümü seçilen koşu hattını kullanır. Sporcunun bu hattı izlediğini ve işaretli geçişleri doğrulayın.")
    if getattr(args, "kareler", None) and not r.get("iki_kare"):
        uyari.append("Olay kareleri elle seçildi. Sırasını ve geçiş anlarını doğrulayın.")
    if "ayak_kaynagi" in r and r["ayak_kaynagi"] == "Poz tahmini":
        uyari.append("Destek ayağı tahminini dönüş karesinde kontrol edin. Aynalı kayıt tarafları ters gösterebilir."
                     if r["destek_ayagi"] else "Destek ayağı belirsiz. Tarafı biliyorsanız ayarlardan seçin.")
    cap = cv2.VideoCapture(str(video))
    try:
        ok, ilk = cap.read()
        if not ok:
            raise ValueError("Kontrol karesi okunamadı.")
        h,w = ilk.shape[:2]
        uyari.extend(kalite(cap, ilk, len(t), r["ortalama_fps"]))
        if "kamera_kontrolu" not in r:
            try:
                r["kamera_kontrolu"] = kamera_kontrol(cap, ilk, len(t), getattr(args,"pist",None))
            except (ValueError,cv2.error):
                r["kamera_kontrolu"] = None
                if r.get("iki_kare") or r.get("salon"):
                    uyari.append("Kamera sabitliği doğrulanamadı. Tüm olayların açıkça göründüğünden emin olun.")
                elif r.get("spider_mod") == "yon":
                    uyari.append("Kamera sabitliği doğrulanamadı. Hedef ve merkez karelerini kontrol edin.")
                else:
                    uyari.append("Kamera hareket etti veya sabitliği doğrulanamadı. Çizgiler kayıyorsa ölçümü tekrarlayın.")
    finally:
        cap.release()
    iz = getattr(args,"iz",[])
    if iz and not getattr(args,"kareler",None):
        olay = r.get("kareler") or r.get("olay_kareleri") or [r.get("giris_kare"),r.get("donus_orta_kare"),r.get("cikis_kare")]
        olay = [round(k) for k in olay if k is not None]
        if olay:
            bolge = iz[min(olay):max(olay)+1]
            oran = sum(bool(b) for b in bolge)/max(1,len(bolge))
            r["takip_kapsami"] = round(oran,3)
            if oran < .8 or any(not iz[i] for i in olay):
                uyari.append("Takipte boşluklar var. Geçiş karelerini videoyla doğrulayın.")
    if r.get("kamera_kontrolu") is False:
        uyari.append("Arka planın sabitliği doğrulanamadı.")
    if getattr(args,"iskelet",False) and not getattr(args,"eklemler",{}):
        uyari.append("İskelet seçilemedi. Olay karelerini kontrol edin.")
    if r.get("salon_sabitleme"):
        uyari.append("Hafif kamera kayması arka planla düzeltildi. İşaretleri doğrulayın.")
    olay = r.get("olay_kareleri") or r.get("kareler") or [r.get("giris_kare"), r.get("cikis_kare")]
    if not any(k is not None for k in olay) and r.get("turlar"):
        olay = [r.get("bas_kare"), r["turlar"][-1].get("merkez_kare")]
    if not r.get("sicramalar") and len(olay)>=2 and all(k is not None for k in olay):
        # Bir sınır diğer kareye taşınırsa beklenen süre değişimi.
        r["kare_adimi_s"] = max(dt[max(0,min(len(dt)-1,round(k)))] for k in (olay[0],olay[-1]))
    r["uyarilar"] = uyari
    r["guvenilirlik"] = durum(uyari, r.get("takip_kapsami",1)<.5 or
                               (r.get("kamera_kontrolu") is None and bool(r.get("pist_cizgileri"))))
    olcek = r.get("koordinat_olcegi",1)
    katman = dict(eklemler=getattr(args,"eklemler",{}), poz_adim=getattr(args,"poz_adim",1), w=round(w*olcek), h=round(h*olcek), t=t, iz=iz, matrisler=getattr(args,"matrisler",{}),
                  nesneler=getattr(args,"nesneler",[]))
    (hedef/"iz.json").write_text(json.dumps(katman,default=float,allow_nan=False),encoding="utf-8")

def netlik(f):
    h, w = f.shape[:2]
    gri = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    if max(h,w) > 960:
        oran = 960/max(h,w)
        gri = cv2.resize(gri, None, fx=oran, fy=oran, interpolation=cv2.INTER_AREA)
    return cv2.Laplacian(gri, cv2.CV_64F).var()


def kalite(cap, ilk, n, fps):
    h, w = ilk.shape[:2]
    uyarilar = []
    degerler = [netlik(ilk)]
    for i in np.linspace(0,n-1,5,dtype=int)[1:]:
        cap.set(cv2.CAP_PROP_POS_FRAMES,int(i))
        ok, f = cap.read()
        if ok:
            degerler.append(netlik(f))
    if len(degerler)<5:
        uyarilar.append("Bazı kontrol kareleri okunamadı.")
    if min(w,h)<480:
        uyarilar.append("Çözünürlük düşük. Ayakları ve konileri daha yakından çekin.")
    if fps<24:
        uyarilar.append("Kare hızı düşük. Hızlı geçişler için 60 FPS deneyin.")
    if median(degerler)<40:
        uyarilar.append("Görüntü bulanık veya ayrıntı az. Odağı ve ışığı kontrol edin.")
    return uyarilar


def durum(uyarilar, yetersiz=False):
    if yetersiz:
        return "Yetersiz"
    return "Kontrol gerekli" if uyarilar else "Güvenilir"
