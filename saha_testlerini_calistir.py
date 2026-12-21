"""Dört saha videosunu mevcut paketle analiz eder ve çıktıları doğrular.

python saha_testlerini_calistir.py --girdi-klasoru Videolar
python saha_testlerini_calistir.py --girdi-klasoru Videolar --sec sprint10
python saha_testlerini_calistir.py --girdi-klasoru Videolar --dogrula-son sonuclar/saha_testleri/RUN_ID

Video dosyaları manifestteki kısa adla veya orijinal gönderim adıyla bulunabilir.
Çıktı klasörü her çalıştırmada yenidir; mevcut sonuçlar ezilmez.
Varsayılan mod optik akış entegrasyon testidir. Yeni sprint kayıtları için
--kamera 0 --mesafe 10 veya --sprint-video DOSYA --mesafe 10 kullanın.
"""
import argparse
import csv
import json
import math
import platform
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

KOK=Path(__file__).resolve().parent


def json_oku(p):
    return json.loads(p.read_text(encoding='utf-8-sig'),
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))


def video_bilgisi(p):
    import cv2
    c=cv2.VideoCapture(str(p))
    try:
        if not c.isOpened():raise ValueError(f'Video açılamadı: {p}')
        fps=c.get(cv2.CAP_PROP_FPS)
        w,h=int(c.get(cv2.CAP_PROP_FRAME_WIDTH)),int(c.get(cv2.CAP_PROP_FRAME_HEIGHT))
        n=0
        while True:
            ok,f=c.read()
            if not ok:break
            if f.shape[:2]!=(h,w):raise ValueError('Video boyutları kare içinde değişti.')
            n+=1
        if n<2 or not math.isfinite(fps) or fps<=0:raise ValueError('Kare/FPS geçersiz.')
        return dict(genislik=w,yukseklik=h,fps=fps,kare=n,sure_s=n/fps)
    finally:c.release()


def dosya_bul(klasor,v):
    for ad in (v['dosya'],v['orijinal_ad']):
        p=klasor/ad
        if p.is_file():return p
    raise ValueError(f"Video yok: {v['dosya']} (veya {v['orijinal_ad']})")


def dogrula(girdi,bilgi,hedef):
    temel=hedef/f'{girdi.stem}_optik_akis'
    dosyalar={k:Path(str(temel)+ek) for k,ek in
              [('csv','.csv'),('grafik','_grafik.png'),('ozet','_ozet.json'),
               ('video','_karsilastirma.mp4')]}
    for k,p in dosyalar.items():
        if not p.is_file() or not p.stat().st_size:raise ValueError(f'Eksik çıktı: {k}')
    o=json_oku(dosyalar['ozet'])
    with dosyalar['csv'].open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    beklenen=bilgi['kare']-1
    if len(rows)!=beklenen or o['kare_cifti']!=beklenen:
        raise ValueError(f'Kayıt sayısı hatası: beklenen {beklenen}, CSV {len(rows)}')
    kareler=[int(r['kare']) for r in rows]
    if kareler!=list(range(1,bilgi['kare'])):raise ValueError('CSV kare sırası hatalı.')
    zamanlar=[float(r['zaman_s']) for r in rows]
    if any(not math.isfinite(t) for t in zamanlar) or any(b<=a for a,b in zip(zamanlar,zamanlar[1:])):
        raise ValueError('Zaman sırası geçersiz.')
    oranlar={}
    for y in ('lk','farneback'):
        gecerli=0
        for r in rows:
            v=r[f'{y}_medyan_hiz_px_s']
            if v:
                s=float(v)
                if not math.isfinite(s) or s<0:raise ValueError('Hız alanı geçersiz.')
                gecerli+=1
            ms=float(r[f'{y}_hesap_ms'])
            if not math.isfinite(ms) or ms<0:raise ValueError('Hesap süresi geçersiz.')
        if gecerli!=o['yontemler'][y]['olculebilen_kare']:raise ValueError('Geçerli kare sayısı tutarsız.')
        oranlar[y]=dict(olcum_uretilen_kare=gecerli,
                       olcum_uretim_orani=gecerli/beklenen,
                       yon_etiketleri=dict(Counter(r[f'{y}_yon'] for r in rows)))
    vb=video_bilgisi(dosyalar['video'])
    if vb['kare']!=beklenen:raise ValueError('Çıktı videosunda kare eksik.')
    if (vb['genislik'],vb['yukseklik'])!=(bilgi['genislik']*2,bilgi['yukseklik']+116):
        raise ValueError('Karşılaştırma video boyutu hatalı.')
    if abs(vb['fps']-bilgi['fps'])>0.05:raise ValueError('Çıktı FPS değeri değişti.')
    import cv2
    import numpy as np

    grafik_verisi = np.frombuffer(
        dosyalar["grafik"].read_bytes(),
        dtype=np.uint8,
    )
    grafik = cv2.imdecode(grafik_verisi, cv2.IMREAD_COLOR)

    if grafik is None:
        raise ValueError("Grafik okunamadı.")
    return dict(kare_cifti=beklenen,yontemler=oranlar,
                dosyalar={k:str(p.resolve()) for k,p in dosyalar.items()})


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--girdi-klasoru',type=Path,default=KOK/'Videolar')
    p.add_argument('--manifest',type=Path,default=KOK/'saha_testleri.json')
    p.add_argument('--sec',nargs='+',choices=['sprint10','505','mekik','spider'])
    sure = p.add_mutually_exclusive_group()
    sure.add_argument('--kamera', type=int, help='Kamera numarası. Testi --sec ile seçin. Varsayılan sprint')
    sure.add_argument('--spider-video', type=Path, help='Yeni koni taşımalı Spider videosu')
    sure.add_argument('--mekik-video', type=Path, help='Yeni mekik videosu')
    p.add_argument('--rota', choices=['otomatik','5-10-5','uyarlama'], help='Mekik parkuru')
    sure.add_argument('--505-video', dest='video505', type=Path, help='Yeni 505 videosu')
    sure.add_argument('--sprint-video', type=Path, help='Yeni sprint videosu')
    p.add_argument('--saniye', type=float, help='Önizlemesiz kayıt süresi')
    p.add_argument('--zaman-onay', action='store_true', help='Kontrol edilen zaman dosyasındaki süre farkını kabul et')
    p.add_argument('--mesafe', type=float, help='Toplam mesafe (m). 505 için gidiş ve dönüş toplamı')
    p.add_argument('--aci', choices=['otomatik', 'yan', 'yaklasan', 'capraz', 'uzaklasan'], help='Kamera açısı')
    kalibrasyon = p.add_mutually_exclusive_group()
    kalibrasyon.add_argument('--koniler', type=int, nargs='+', help='Koni tabanlarının X Y çiftleri')
    kalibrasyon.add_argument('--elle', action='store_true', help='Koni tabanlarını tıklayın')
    takip = p.add_mutually_exclusive_group()
    takip.add_argument('--bas-kare', type=int, help='Spider çıkış karesini elle belirtin')
    takip.add_argument('--kutu', type=int, nargs=4, metavar=('X','Y','EN','BOY'))
    takip.add_argument('--kareler', type=int, nargs='+', help='Başlangıç, ara olaylar ve bitiş kareleri')
    sure.add_argument('--sure-505', action='store_true', help='Yalnızca 505 geçiş ve dönüş sürelerini hesapla')
    sure.add_argument('--sure-mekik', action='store_true', help='Mekik kaydının dört bölümünü sürele')
    sure.add_argument('--sure-spider', action='store_true', help='Spider kaydında beş koni taşımasını sürele')
    p.add_argument('--cikti',type=Path,default=KOK/'sonuclar'/'saha_testleri')
    p.add_argument('--dogrula-son',type=Path,help='Bu çalışma klasörünün mevcut çıktılarını kontrol et')
    a=p.parse_args()
    import cv2,numpy,matplotlib
    from hareket_analizi.spor import analiz
    from hareket_analizi.cekirdek import roi_dogrula
    # Paralel çalışmada aşırı OpenCV iş parçacığını önler; sayısal yöntemi değiştirmez.
    cv2.setNumThreads(2)
    if a.kamera is not None or a.sprint_video or a.video505 or a.mekik_video or a.spider_video:
        from hareket_analizi.kayit import kaydet
        from hareket_analizi.video_girdi import calistir
        if a.spider_video or (a.kamera is not None and a.sec == ['spider']):
            from hareket_analizi.yeni_spider import analiz as video_analizi
            ad, sayi = 'spider', 0
            if a.koniler or a.elle or a.aci or a.kutu:
                p.error('Spider için --bas-kare veya --kareler ile düzeltme yapın.')
        elif a.mekik_video or (a.kamera is not None and a.sec == ['mekik']):
            from hareket_analizi.yeni_mekik import analiz as video_analizi
            ad, sayi = 'mekik', 6
            a.rota = a.rota or 'otomatik'
        elif a.video505 is not None or (a.kamera is not None and a.sec == ['505']):
            from hareket_analizi.yeni_505 import analiz as video_analizi
            ad, sayi = '505', 4
            if a.mesafe is None:
                a.mesafe = 10
        else:
            from hareket_analizi.yeni_sprint import analiz as video_analizi
            ad, sayi = 'sprint10', 6
        if a.dogrula_son or (a.sec and a.sec != [ad]):
            p.error('Yeni video için yalnızca ilgili testi seçin.')
        if a.koniler and len(a.koniler) != sayi:
            p.error(f'{ad} için {sayi//2} koninin X Y koordinatlarını girin.')
        if a.rota and ad != 'mekik':
            p.error('--rota yalnızca mekik için kullanılabilir.')
        if a.bas_kare is not None and (ad != 'spider' or a.bas_kare < 0):
            p.error('--bas-kare yalnızca Spider için sıfır veya pozitif olmalı.')
        izinli = {'spider':(11,), 'mekik':(4,5)}.get(ad, (3,))
        if a.kareler and len(a.kareler) not in izinli:
            p.error('Spider için 11, mekik için 4 veya 5, diğer testler için 3 kare gerekli.')
        if ((a.mesafe is None and ad not in ('mekik','spider')) or
                (a.mesafe is not None and (not math.isfinite(a.mesafe) or a.mesafe <= 0))):
            p.error('--mesafe ile ölçülen toplam mesafeyi metre olarak belirtin.')
        if a.saniye is not None and (a.kamera is None or not math.isfinite(a.saniye) or a.saniye <= 0):
            p.error('--saniye pozitif olmalı ve --kamera ile kullanılmalı.')
        hedef = a.cikti/datetime.now().strftime('%Y%m%d_%H%M%S_%f')/('sprint' if ad == 'sprint10' else ad)
        hedef.mkdir(parents=True)
        print(f"Çalışma klasörü: {hedef}", flush=True)
        try:
            if a.kamera is not None:
                video = hedef/'kayit.mp4'
                zaman = kaydet(video, a.kamera, a.saniye)
            else:
                video = (a.spider_video or a.mekik_video or a.video505 or a.sprint_video).resolve()
                yan = video.with_suffix('.zaman.json')
                zaman = json_oku(yan) if yan.exists() else None
            a.aci = a.aci or 'otomatik'
            print(json.dumps(calistir(video_analizi, video, hedef, a, zaman), ensure_ascii=False, indent=2))
        except (OSError, ValueError, cv2.error) as hata:
            p.error(str(hata))
        return
    if a.saniye is not None or a.mesafe is not None or a.koniler or a.elle or a.kutu or a.kareler or a.aci or a.rota or a.bas_kare is not None:
        p.error('Bu ayarlar için kamera veya yeni video gerekli.')
    manifest=json_oku(a.manifest)
    if a.sure_505 or a.sure_mekik or a.sure_spider:
        if a.sure_505:
            from hareket_analizi.ceviklik505 import analiz_505 as sure_analizi
            ad = '505'
        elif a.sure_mekik:
            from hareket_analizi.mekik import analiz_mekik as sure_analizi
            ad = 'mekik'
        else:
            from hareket_analizi.spider import analiz_spider as sure_analizi
            ad = 'spider'
        if a.dogrula_son or (a.sec and a.sec != [ad]):
            p.error(f'--sure-{ad} yalnızca {ad} kaydı için ayrı çalışır.')
        video = next((v for v in manifest['videolar'] if v['id'] == ad), None)
        if video is None:
            p.error(f'Manifest içinde {ad} bulunamadı.')
        hedef = a.cikti/datetime.now().strftime('%Y%m%d_%H%M%S_%f')/ad
        sonuc = sure_analizi(dosya_bul(a.girdi_klasoru, video), hedef)
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
        print(f"Çıktılar: {hedef}")
        return
    videolar=[v for v in manifest['videolar'] if not a.sec or v['id'] in a.sec]
    hedef=a.dogrula_son or a.cikti/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    hedef.mkdir(parents=True,exist_ok=True)
    rapor_adi='dogrulama_raporu.json' if a.dogrula_son else 'toplu_test_raporu.json'
    rapor=dict(olusturma_utc=datetime.now(timezone.utc).isoformat(),
               kapsam=manifest['amac'],sinir=manifest['sinir'],
               ortam=dict(python=platform.python_version(),opencv=cv2.__version__,
                          numpy=numpy.__version__,matplotlib=matplotlib.__version__),
               testler=[])
    for v in videolar:
        r=dict(id=v['id'],ad=v['ad'],notlar=v['not'],roi=v['roi'])
        bas=time.perf_counter()
        try:
            kaynak=dosya_bul(a.girdi_klasoru,v);b=video_bilgisi(kaynak)
            if [b['genislik'],b['yukseklik']]!=v['beklenen_boyut']:
                raise ValueError('Video boyutu manifest ile farklı; ROI ayarını yeniden kontrol edin.')
            roi_dogrula(v['roi'],(b['yukseklik'],b['genislik']))
            alt=hedef/v['id']
            print(f"\n=== {v['ad']} ===",flush=True)
            if not a.dogrula_son:
                analiz(kaynak,alt,roi=v['roi'],penceresiz=True)
            r.update(dogrula(kaynak,b,alt));r.update(durum='GECTI',girdi=b)
            print(f"GECTI: {r['kare_cifti']} kare çifti; 4 çıktı doğrulandı.",flush=True)
        except Exception as e:
            r.update(durum='KALDI',hata=f'{type(e).__name__}: {e}')
            print(f"KALDI: {r['hata']}",flush=True)
        r['toplam_duvar_s']=time.perf_counter()-bas
        rapor['testler'].append(r)
        (hedef/rapor_adi).write_text(
            json.dumps(rapor,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print(f"\nRapor: {hedef/rapor_adi}",flush=True)
    if any(r['durum']!='GECTI' for r in rapor['testler']):raise SystemExit(1)


if __name__=='__main__':main()
