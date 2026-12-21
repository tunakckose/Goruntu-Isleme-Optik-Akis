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

### Konisiz pist kaydında gövde takibi

Uzaklaşırken kol ve bacak hareketleri tam vücut kutusunu gereğinden
fazla genişletiyorsa `--govde` ile ilk karede gövdeyi seçin. Aşağıdaki
koordinatlar yalnızca bu 1280 × 720 kayda aittir.

```powershell
.\.venv\Scripts\python.exe calistir.py --mod sporcu --govde --kaynak "Videolar/kameradan uzaklaşan 10m sprint.mp4" --roi 622 223 166 154 --penceresiz --cikti sonuclar/uzaklasan_govde
```

CSRT seçilen bölgeyi özgün çözünürlükte izler. Kutu ölçeğini doğrudan
CSRT belirlediği için LK ölçek desteğini gösteren `olcek_gecerli` alanı
0 kalır. Görünüm kontrolü ve kamera telafisi devam eder. Sonuçlar gövde
bölgesindeki piksel hareketini gösterir. Bu modda geçiş süresi ölçülmez.

### Bağımsız süreyle karşılaştırma

Saha analizinin `ozet.json` dosyasını aynı koşunun aynı başlangıç ve
bitiş olayları arasında alınan kronometre süresiyle karşılaştırın.
Örnekteki 2,30 saniye temsili bir değerdir.

```powershell
.\.venv\Scripts\python.exe saha_dogrula.py "sonuclar/analiz/ozet.json" --kronometre 2,30
```

`fark_s` ölçümden referans çıkarılarak hesaplanır. Yüzde farkın paydası
referans süresidir. Araç raporu değiştirmez. Optik akış özetinde parkur
süresi bulunmadığı için bu dosya karşılaştırmada kullanılamaz.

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

## Dört videoda takip sürekliliği

İlk seçimde gövdenin belirgin bir rengi varsa takipçi yakın çevredeki
benzer renkli bölgelerle kutu merkezini ve boyutunu düzeltir. GrabCut
ön planının en az dörtte biri bu renkteyse görünüm eşiği 0,40'tan
0,20'ye iner. CSRT başarısızsa renk tek başına takibi sürdüremez.
Benzer renkli nesneler, örtüşme ve ışık değişimleri hata kaynağıdır.

```powershell
.\.venv\Scripts\python.exe sporcu_saha_testi.py
.\.venv\Scripts\python.exe sporcu_saha_testi.py --sec 505 mekik
```

Araç 720×1280 orijinal kayıtları ve dosyadaki sabit başlangıç kutularını
kullanır. Her çalışmada sonuclar/sporcu_gelistirme altında yeni bir dizine
kare kutularını ve üç gövde kontrolünü JSON, 12 örnek kareyi JPG olarak
yazar. Kayıp karelerde kutu null olur. İlk kare seçim içindir.

| Video | Önce takip edilen çift | Sonra | Toplam çift |
|---|---:|---:|---:|
| Sprint | 118 | 122 | 159 |
| 505 | 178 | 236 | 236 |
| Mekik | 132 | 388 | 388 |
| Spider | 79 | 479 | 479 |

Karşılaştırmada iki OpenCV iş parçacığı ve 42 rastgelelik tohumu kullanıldı.
Sprintte sıfır tabanlı 123. karede takip kesildi. Sporcu kadrajdan çıktığı
için kalan 37 çiftin tamamı takip hatası sayılamaz. Her videodan elle seçilen
üç gövde noktasının toplam 4'ü önceki, 12'si yeni kutuların içinde kaldı.
Bu kayıtlar geliştirmede de kullanıldı. Kontroller her karede kimliği,
uzuvların kapsanmasını veya hız doğruluğunu sınamaz. Araç yalnız takip
bileşenini çağırır. Tam akış analizi için calistir.py --mod sporcu kullanılır.

## Sprintte temaslar arası hız tahmini

Proje kökünde Python 3.12 ortamıyla çalıştırın.

```powershell
.\.venv\Scripts\python.exe sprint_hizi.py
```

Bağımsız araç sprint_kalibrasyon.json içindeki SHA-256 ile videoyu doğrular.
Koni tabanları ilk karede 0, 5, 10 m sırasındaki [x, y] noktalarıdır.
Temaslar [sıfır tabanlı kare, x, y] biçiminde elle seçilmiş ayakkabı
tabanı noktalarıdır. Her karede üst 450 pikseldeki arka planla ilk kare
arasında benzerlik dönüşümü tahmin edilir. Temas ilk kareye geri taşınır.
Enine çizgilerin görüntüde paralel ve varsayılan olarak yatay olduğu
varsayılır. y - enine_egim * x koordinatından üç koniyle tek boyutlu
projektif dönüşüm kurulur. Dosya FPS'sinin sabit ve gerçek zamanlı olduğu
varsayılır. Yavaş çekim veya farklı kayıt için bu ayarlar kullanılamaz.

sonuclar/sporcu_gelistirme altındaki her yeni dizinde kontrol.jpg kırmızı
temasları ve yeşil konileri gösterir. temaslar.csv ve ozet.json içindeki
aralik_hizi_m_s önceki temasla konum farkının mutlak değerinin geçen
süreye bölümüdür. Eksik konumlar üzerinden hız üretilmez. Son iki sütun
enine eğimin −0,1 ve +0,1 değiştirilmesiyle yapılan duyarlılık denemesidir.
Bu değerler istatistiksel güven aralığı değildir. Üç doğrusal referans
zemin homografisi için yetersizdir. Adım uzunluğu, ayak seçimi ve perspektif
tahmini etkiler. Bu yöntem gövdenin anlık hızını ölçmez.

### Deneysel otomatik temas seçimi

```powershell
.\.venv\Scripts\python.exe sprint_hizi.py --otomatik
```

Bu seçenek kalibrasyondaki sporcu_kutusu ile CSRT takibini başlatır.
Elle yazılan temaslar listesini okumaz. Takip kutusunun altında açık zemine
karşı koyu ayakkabı adaylarını arar ve koni tabanlarına yakın adayları eler.
Kısa süre sabit kalan tabanın orta karesini seçer. İlk yere değme anını
belirlemez. Takip kaybında arama durur. Kamera düzeltmesi konum hesabında
uygulanır. Temas araması küçük kamera kayması ve yanal hareket varsayar.
Benzer renkli nesneler veya eksik adımlar aralıkları değiştirebilir.

İki modda da hiz.png her temas aralığını ayrı bir yatay çizgiyle gösterir.
Kontrol görüntüsündeki kırmızı halkaları inceleyin. 30 FPS sprint kaydında
otomatik kareler 47, 58, 68, 78, 86, 95, 105 ve 115 oldu. İlk ve son seçim
elle işaretlemeden birer kare farklıydı. Aynı kayıt geliştirmede kullanıldı.

### Hız karşılaştırması

`.\.venv\Scripts\python.exe sprint_dogrula.py` iki analizi çalıştırır.
Otomatik sonuç klasörüne `karsilastirma.csv` ve `dogrulama.json` yazar.
Temasları ±2 kare içinde eşleştirir. Hız farkı için her iki dizide
ardışık ve konumu hesaplanmış iki eşleşme gerekir. Aynı videoyu ve
kalibrasyonu kullanan yöntemlerin ortak hataları bu farkta görünmez.

Bağımsız ölçüm varsa komuta `--referans ILK_KARE SON_KARE METRE SANIYE`
ekleyin. Kareler sıfırdan sayılır. Mesafe ve süre aynı iki otomatik
taban teması arasında bağımsız olarak ölçülmüş olmalıdır. Araç bu aralıktaki
ortalama hızı karşılaştırır. İlk ve son temasın tam 10 metreyi kapsadığı
varsayılamaz. Gövdenin fotoselden geçiş süreleri farklı olaylara karşılık
gelir. Referans verilmezse `bagimsiz_referans` alanı null kalır.

### 10 metre parkur süresi

`sprint_dogrula.py` aynı çalıştırmada `parkur.csv`, `gecisler.jpg` ve
`dogrulama.json` içindeki parkur bölümünü üretir. Görselde yeşil çerçeve
seçilen kareyi, sarı çizgi koni tabanından geçen varsayılan hizayı gösterir.

Bu kayda özel otomatik seçim, ilk ve son temasların konilere 25 cm içinde
olmasını gerektirir. İlk karedeki `arka_ayak` tabanı kamera düzeltmesinden
sonra 1,5 pikselden fazla yükselince süre başlar. Son ayakkabı, bitişteki
sabit temas noktasına 4 piksel içinde yaklaşınca süre biter. İki tarafta
ikişer kareyle geçiş kontrol edilir. Eşikler ve arama bölgeleri bu videoya
özeldir. Gövdenin çizgi geçişi veya ilk vücut hareketi ölçülmez.

Seçimi değiştirmek için komuta `--kareler 48 114` gibi sıfır tabanlı
kare numaraları ekleyin. Aynı olaylarla ve parkurla ölçülen bağımsız süre
varsa `--kronometre SANIYE` kullanın. Ondalık ayırıcı noktadır.
Süre kare farkının FPS'ye bölümüdür. Ortalama hız koniler arasındaki
varsayılan toplam mesafenin bu süreye bölünmesiyle hesaplanır.
