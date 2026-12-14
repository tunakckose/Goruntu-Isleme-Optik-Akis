# Sporcu takip modu

`--mod sporcu` ilk karede elle seçilen tek sporcuyu CSRT ile takip eder.
Lucas–Kanade ve Farneback, iki karede de yerel GrabCut ön plan maskesinde
kalan örnekleri ölçer. Sarı kutu takip alanı, açık mavi bölge ölçüm maskesidir.
Maske otomatik insan segmentasyonu değildir; kıyafet, gölge ve arka plan
benzerliği sonucu etkiler. Ön plan LK eşleşmeleri kutu ölçeğini günceller;
üç karede bir bağlı hareket sınırı kutunun eksik kalan bölümlerini genişletir.
Kutuda bağlam payı bulunur; bütün uzuvların her karede kapsandığı garanti edilmez.
Hızlı yaklaşma, örtüşme, gölge ve kadraj kenarında takip yine kaybolabilir.

## Windows kurulumu

Proje kökünde PowerShell açın. Mevcut sanal ortam kullanılabilir. OpenCV'nin
aynı `cv2` adını paylaşan paketlerini birlikte kurmayın; contrib paketi CSRT'yi
ve önceki OpenCV özelliklerini içerir:

```powershell
.\.venv\Scripts\python.exe -m pip uninstall -y opencv-python opencv-python-headless opencv-contrib-python opencv-contrib-python-headless
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Başlatma

```powershell
.\.venv\Scripts\python.exe calistir.py --mod sporcu --kaynak "Videolar/10-sprint.mp4" --cikti "sonuclar/sporcu_takip"
```

İlk karede yalnız sporcunun başını, gövdesini ve ayaklarını içine alan sıkı bir
kutu seçin; parkuru seçmeyin. Enter ile onaylayın, Q ile bitirin.
Başka bir videoda sporcu ilk karede görünmüyorsa `--baslangic 1.5` gibi bir
başlangıç zamanı seçilebilir. Takip kaybolursa işlem yeniden başlatılarak yeni
başlangıç ve yeni kutu seçilir; sessizce başka nesneye geçiş yapılmaz.

Bilinen ilk kare kutusuyla penceresiz tekrar:

```powershell
.\.venv\Scripts\python.exe calistir.py --mod sporcu --kaynak "Videolar/10-sprint.mp4" --roi 624 498 60 144 --penceresiz --cikti "sonuclar/sporcu_takip"
```

Bu kutu yalnız 720x1280 boyutundaki mevcut sprint videosu içindir.

## Kamera telafisi ve eksik ölçüm

Sporcunun çevresindeki alan dışlanarak arka plan köşelerinden ileri–geri
kontrollü LK eşleşmeleri çıkarılır. RANSAC benzerlik dönüşümü, kamera kaynaklı
öteleme/dönme/tekdüze ölçeği yaklaşık tahmin eder. Bu dönüşümün her örnekteki
akışı sporcu akışından çıkarılır. Paralaks, güçlü perspektif değişimi ve
hareketli arka plan tamamen giderilmez. Kamera tahmini en çok 640 piksel
yüksekliğe küçültülmüş arka planda yapılır ve dönüşüm orijinal koordinatlara
geri taşınır. Ölçülen akış vektörlerinin birimi orijinal piksel/karedir.

- Yeterli, görüntüye dağılmış arka plan desteği yoksa o karede ölçüm yapılmaz.
- Takipçi başarısız olursa veya görünüm referanstan belirgin uzaklaşırsa
  `TAKIP KAYIP` gösterilir; kalan karelerde ölçüm boş bırakılır.
- Yeterli akış örneği bulunamazsa `OLCUM YOK` gösterilir.
- Sabit kamera ile telafisiz karşılaştırma için `--telafisiz` kullanılabilir.
- Bu kontroller yanlış takip ihtimalini tamamen ortadan kaldırmaz.

## Çıktılar

`*_sporcu_akis_karsilastirma.mp4`, `*_sporcu_akis.csv`,
`*_sporcu_akis_grafik.png`, `*_sporcu_akis_ozet.json` üretilir.
CSV'de takip durumu, görünüm benzerlik skoru, kutu koordinatları, kamera desteği
ve iki yöntemin ölçümleri bulunur. Eksik hız boş hücredir; sıfır hız değildir.
Görünüm skoru bir başarı olasılığı değildir. Yöntem hesaplama süreleri takip,
maskeleme, kamera tahmini, çizim ve video yazma süresini kapsamaz.
`islem_ms` bunları kapsayan kare başına süreyi, JSON'daki
`ortalama_islem_ms` bu sürelerin ortalamasını verir. Video okuma, seçim ekranı,
pencere beklemesi ve son CSV/PNG/JSON üretimi bu süreye dahil değildir.
`olcek_gecerli`, o karede ön plan eşleşmelerinden geometrik ölçek alınabildiğini
belirtir; takip doğruluğu puanı değildir.

**px/s görüntü akışıdır.** Yerel kol/bacak hareketi ve perspektif de bu değere
katılır. Bu sürüm m/s koşu hızı, ivme, 5/10 metre geçiş süresi veya klinik
performans puanı üretmez. Gerçek hız için kalibre edilmiş saha ve sporcu zemin
konumunun ayrı izlenmesi gerekir. Yön etiketi görüntü düzlemindedir.

`--mod spor` önceki sabit alan karşılaştırması olarak kullanılabilir.

## Doğrulama

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Sentetik testler: bağımsız kamera ve nesne hareketinin ayrılması, dokusuz
arka planda telafinin reddedilmesi, maskenin arka planı elemesi ve kayıp takipte
hızın boş kalması. Güvenlik modunun olay tekrar testi de çalıştırılır.

## Ölçek ve hız güncellemesi

İlk sporcu takip yaması kuruluysa `sporcu_olcek_hiz_guncelleme.patch` dosyasını
proje köküne koyup uygulayın. Bağımlılıklar aynı; OpenCV'yi yeniden kurmayın.

```powershell
git apply --check sporcu_olcek_hiz_guncelleme.patch
git apply sporcu_olcek_hiz_guncelleme.patch
.\.venv\Scripts\python.exe calistir.py --mod sporcu --kaynak "Videolar/10-sprint.mp4" --cikti "sonuclar/sporcu_takip_v2"
```

- Sporcu optik akışı, önceki ve güncel kutunun birleşimini kapsayan bağlamlı
  kırpmada hesaplanır. Piksel koordinatları tam görüntüye geri taşınır.
- Kutunun ölçeği ileri–geri doğrulanmış ön plan eşleşmeleri ve RANSAC ile
  desteklenir; yetersiz eşleşmede önceki boyut korunur.
- Yakın çevrede baskın arka plan akışından ayrılan bağlı hareket alanı,
  vücut bölümlerinin kutu dışında kalmasını azaltır. Gölge de bu alana katılabilir.
- CSRT boyut modeline aralıklı yeniden başlatma uygulanır; kayıp takip
  otomatik yeniden yakalama yapmaz.
- GrabCut kırpması en çok 280 piksel kenara indirilir; maske tam boyuta taşınır.
- Sporcu analizi sırasında OpenCV en çok iki iş parçacığı kullanır;
  tamamlanınca çağıranın önceki ayarı geri yüklenir.

İki sürüm mevcut sprint videosunun aynı 616/496/71/155 ilk kutusuyla,
aynı geliştirme ortamında iki OpenCV iş parçacığıyla karşılaştırıldı.
159 kare çifti ve video/CSV/PNG/JSON çıktıları işlendi. Tek koşuda toplam süre
önceki sürümde yaklaşık 34,7 s, güncel sürümde yaklaşık 16,8 s oldu.
Bu süre video çözme, işleme, video yazma ve rapor üretimini içerir;
Windows'ta aynı süre veya gerçek zamanlı çalışma garantisi vermez.

3,5. saniyede eski kutu 64x138, yeni kutu 206x356 piksel oldu; yeni kutu
inceleme görüntüsünde başı ve ayakları daha iyi kapsadı. Bu bir doğruluk
puanı değildir: büyüklük tek başına doğru takip anlamına gelmez.
Yeni sürümde 117 kare çiftinde takip bildirildi; 3,93. saniyeden itibaren
42 karede takip kaybı gösterildi ve hız boş bırakıldı. Önceki sürümde 119 çift
raporlanmıştı. Yeni kutu, son hızlı geçişte ve kadraj kenarında tam takip
sağlamıyor; kayıp ölçümler korunuyor. Elle etiketlenmiş referans kutularla
nicel takip doğruluğu ölçülmedi. Diğer saha videolarında ayrıca test gerekir.

Dokuz otomatik test; yerel akışın koordinat ve birimlerini, küçültülmüş
kamera dönüşümünü, geometrik büyümeyi, hareket sınırını, maske elemesini,
dokusuz arka planı ve takip kaybını kontrol eder.
