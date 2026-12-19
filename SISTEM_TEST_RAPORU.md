# Tempo sistem testi

## 20 Aralık 2026 · Sunum provası

Windows ve Python 3.12 ortamında 96 test geçti. Chrome'da geçici arşivle
sekiz tarayıcı senaryosu tamamlandı. 4K HEVC önizleme, koni ve sporcu
seçimi, video üzerinden düzeltme, sporcu geçmişi, Spider yönleri,
salon testleri, serbest ölçüm, iskelet, PDF oluşturma, çöp kutusundan
geri alma ve ZIP yedek oluşturma sınandı.

İkinci CMJ videosunda kalkış 40. ve iniş 56. karede bulundu. Gövde
seçimi, kamera düzeltmesi ve iskelet açıkken ayrı API denemesinde aynı
kareler elde edildi. Aynalı shuttle run ve küçük kamera ötelemesi
sentetik verilerle sınandı. Başlatıcı geçici sunucuda test edildi.

Bunlar yazılım ve tekrarlanabilirlik kontrolleridir. Yeni çekimlerde
ölçüm hatasını belirlemek için aynı olaylara ait bağımsız süreler gerekir.


## 18 Aralık 2026 · Otomatik pist geçişleri

Chrome ve geçici FastAPI arşiviyle sentetik 25 FPS WebM kaydında
otomatik seçim 5, 30 ve 55. kareleri verdi. Toplam süre 2,00 sn.
Kontrol görüntüsü açıldı. 375 ve 1366 piksel genişliklerde yatay
taşma olmadı. API testinde MJPG kaydıyla süre ve takip CSV'si doğrulandı.
Perspektifli kulvarın iki yönü, eksik bitiş, tekrar geçiş, takip kaybı ve
kamera kayması ayrı testlerle sınandı.

Gerçek pist videosunda deneme köşeleri kullanıldı. Arka plan noktalarında
ilk kare ile 210. kare arasında yaklaşık 74 piksel düşey kayma gözlendi.
Otomatik analiz kamera hareketi uyarısıyla HTTP 422 verdi. Performans
ölçümü oluşturulmadı. Sabit kamerayla çekilmiş, çizgiler arası mesafesi
bilinen gerçek bir koşuda doğrulama bekleniyor.

## 18 Aralık 2026 · Pist kalibrasyonu

Sentetik 320 × 240 parkurda çıkış genişliği 240, bitiş genişliği 120
pikseldi. Çıkış y=200, bitiş y=50 iken yarı mesafe y=100 bulundu.
24 FPS ve 3, 27, 51. karelerle 10 m için 2 sn ve 5 m/s doğrulandı.
Eksik onay, hatalı FPS, sırasız kareler, çapraz uçlar, görüntü dışı veya
aynı doğru üzerindeki noktalar ve takip kutusu çakışması HTTP 422 verdi.

Chrome'da 375 ve 1366 piksel genişliklerde yatay taşma görülmedi.
Pist videosunda deneme noktaları ve 0, 1, 2. karelerle geçici arşivde
HTTP 201 ve kontrol görüntüsünün açılması doğrulandı. Bu deneme
yalnızca arayüz ve API bağlantısını sınadı. Gerçek parkur süresi ölçülmedi.

## 18 Aralık 2026 · Konisiz pist kaydı

`kameradan uzaklaşan 10m sprint.mp4` dosyası 1280 × 720, 217 kare ve
24 FPS. İlk karede üç parkur konisi belirlenemedi. Tam vücut seçimiyle
(568, 201, 234, 490) takip 108. karede kayboldu. Yeni `--govde` seçeneğiyle
(622, 223, 166, 154) 216 kare çiftinde takip sürdü. Çıktı videosunun
216 karesi okundu. 1, 43, 86, 108, 166 ve 216. kaynak karelerde kutu
gövdeyi kapsıyordu. Bir çiftte kamera telafisi yetersiz kaldı. İki optik
akış yöntemi de 215 çiftte ölçüm verdi. 66 Python testi geçti.

Bu kayıtta 10 m sınırları, gerçek çekim hızı ve bağımsız süre
doğrulanmadı. Parkur süresi ve m/s hesaplanmadı. Yeniden çalıştırma
komutu [sporcu takibi belgesinde](SPORCU_TAKIBI.md) yer alıyor.

## 18 Aralık 2026 · Kamera yönü ve geçiş zamanları

63 Python testi geçti. Sprint, 505 ve Mekik örnekleri otomatik ayarlarla
analiz edildi. OpenCV ile okunan kareler yatay çevrilip aynı boyut ve FPS
ile FFV1 ve MP4V biçimlerinde ayrı ayrı yazıldı. Üç sürümde de kamera
açısı çapraz, ilk koşu yönü yaklaşan olarak belirlendi.

| Test | Özgün (sn) | Aynalı FFV1 (sn) | Aynalı MP4V (sn) |
|---|---:|---:|---:|
| Sprint | 2,200 | 2,200 | 2,200 |
| 505 | 3,358 | 3,374 | 3,319 |
| Mekik uyarlaması | 9,867 | 9,867 | 9,933 |

Kayıpsız FFV1 sürümünde Sprint ve Mekik geçiş kareleri korundu.
505 giriş tahmini 100,5 karede kaldı, çıkış 201,25'ten 201,71'e kaydı.
MP4V sürümünde en büyük süre farkı Mekik'te iki kareydi. Çıkış bir
kare erken, bitiş bir kare geç bulundu. Bu deney aynı çekimin farklı
sürümlerindeki tutarlılığı ölçer. Yatay çevirme kamera konumunu değiştirmez.

Sentetik uzaklaşan koşularda her geçiş ve toplam süre için birer kare
toleransla kontrol eklendi. 30 FPS'de beklenen kareler Sprint için
9/28/43, 505 için 8/30/52 ve Mekik için 9/23/58/78. Çapraz Sprint iki
yatay yönde de 9/28/43 sonucunu verdi. Bitiş hizasına tek kare ulaşıp
takibin kaybolduğu veya sporcunun geri döndüğü durumda süre üretilmedi.

### Sıradaki saha doğrulaması

Farklı sporcularla sabit kameradan, yakın koniden uzağa doğru düz ve çapraz
Sprint kaydedin. Üç koniyi 0, 5 ve 10 metreye yerleştirin. Çıkış öncesini
ve bitişten sonraki adımları kadraja alın. Her koşuda video adı, kamera
konumu, FPS, bağımsız süre ve zamanlamayı başlatan ve bitiren olayları
kaydedin. Uzaklaşan Sprint'te kutunun alt kenarı izlenir. Gövde geçişini
ölçen fotoselle karşılaştırırken olay tanımı farkını ayrıca belirtin.
Bu denemede bağımsız süre ve gerçek uzaklaşan koşu kaydı yoktu.

## 17 Aralık 2026 yeniden test

Önceki dört hata senaryosu düzeltmelerden sonra tekrar çalıştırıldı.
61 Python testi ve dört saha testinin Chrome kontrolleri geçti.

| Kontrol | Sonuç |
|---|---|
| Kamera açısı | Chrome'da Sprint için uyumsuz yandan seçim uyarısı görüldü. Çapraz seçildiğinde 2,20 sn ölçüldü. Otomatik seçim 505 ve Mekik videolarını çapraz olarak belirledi. |
| Uzaklaşan koşu | Sentetik videoda Sprint, 505 ve Mekik için elle seçilen yön ve otomatik koni algılama doğrulandı. Gerçek uzaklaşan koşu videosu ve bağımsız süre karşılaştırması eksik. |
| Perspektif | Üç konili doğrusal parkur için bilinen projektif konumlar iki yönde sınandı. |
| Gelişim ve karşılaştırma | Chrome'da örnek verilerle 360 ve 1280 piksel genişlikte denendi. Sporcu, parkur ve mesafe ayrımı, tek ölçüm, eşit süre, %20 kısalma ve %12,5 artış doğrulandı. |
| Sporcu profilleri | Chrome'da profil oluşturuldu, analiz formunda seçildi ve Sprint sonucu profile bağlandı. Yenilemeden sonra sporcu geçmişinde tek ölçüm bulundu. |
| SQLite arşivi | API testlerinde eski rapor içe aktarıldı, ikinci açılışta atama korundu ve profil silindiğinde rapor erişilebilir kaldı. |
| Video değişimi ve geçmişten dönüş | Eski zaman dosyası temizlendi. Yeni analiz başarıyla tamamlandı. |
| 160 karelik Sprint ile 15 FPS zamanları | Açık onay olmadan HTTP 422 döndü. |
| 360 × 640 Sprint | 48, 91 ve 114. kareler, 2,20 sn. Orijinalde orta geçiş 90. karede. |
| 360 × 640 Spider | Beş taşıma, 26–433. kareler, 13,57 sn. Orijinalde çıkış 27. karede. |
| Önceki 44 karelik Chrome WebM kaydı | 505 için elle seçilmiş 3, 16, 32. kareler okunarak HTTP 201 döndü. Bu kontrol dosya okuma ve zaman hesabını sınar. |
| 505 CSV | Yeni parkur raporunda kaynak yolu yok. Eski raporların API indirmelerinde de video sütunu çıkarılır. |

Önceden indirilmiş yerel CSV dosyaları değiştirilmedi. Yeni testler farklı
sporcular, fiziksel kamera ve bağımsız kronometre doğrulamasını kapsamıyor.

## İlk testin kayıtları

16 Aralık 2026 · Windows, yerel FastAPI, Chrome ve OpenCV

## Karar

Dört örnek video ile gösterim yapılabilir. Yeni saha kayıtlarını otomatik
puanlamadan önce aşağıdaki ölçüm ve kayıt sorunlarını giderin. Ölçülen
süreler aynı görüntüler üzerinde çalışan algoritmanın tahminleridir.
Bağımsız fotosel verisi, fiziksel kamera ve farklı sporcularla doğrulama yapılmadı.

## Aynı kaydın iki sürümü

| Test | Orijinal 720 × 1280 | 360 × 640, yeniden kodlanmış |
|---|---:|---:|
| Sprint | 2,20 sn | Üç koni seçilemedi |
| 505 | 3,36 sn | 3,32 sn |
| Mekik, 30 m uyarlama | 9,87 sn | 9,90 sn |
| Tenis Spider | 13,53 sn | İlk ve son karede beş koni doğrulanamadı |

Orijinaller React üzerinden yüklendi. Küçük sürümler OpenCV INTER_AREA ile
ölçeklenip MP4V ile aynı FPS ve kare sayısında geçici dosyaya yazıldı,
ardından doğrudan analiz modüllerine verildi. Çözünürlük ve sıkıştırma
birlikte değiştiğinden tek başına hangisinin etkili olduğu ayrıştırılmadı.

## Öncelikli bulgular

1. **Yanlış süre riski, yüksek.** Gelişmiş ayarlardan bir kare zamanları
   dosyası ekleyin. Videoyu kaldırıp başka bir video seçin. Eski dosya
   seçili kalıyor. Geçmişe gidip Yeni analiz ekranına geri dönünce alan
   boş görünüyor fakat form isteğinin içinde eski dosya bulunuyor.
   Ayrı API kontrolünde 160 karelik Sprint videosuna 15 FPS aralıklarla
   üretilmiş 160 zaman değeri verildi. Geçişler yine 48, 90 ve 114 oldu.
   API 201 döndürdü ve süre 2,20 yerine 4,40 sn oldu. Video değişiminde
   zaman seçimi sıfırlanmalı. Dosya adı görünür olmalı. Gerçek kamera
   zamanları değişken olabileceği için büyük zaman farklarında kullanıcıya
   uyarı gösterilmeli. Düzeltilene kadar videolar arasında sayfayı yenileyin.
2. **Bazı tarayıcı kayıtları açılamıyor, yüksek.** Chrome sanal kamera
   testinde varsayılan MP4 kaydının 31 karesi okundu. WebM seçeneğini
   sınamak için aynı tarayıcıda MP4 desteği test sırasında gizlendi.
   MediaRecorder WebM kaydının 44 karesi okunabildi ancak OpenCV kare
   sayısı için negatif değer verdi. 505 API çağrısı HTTP 422 döndürdü.
   Bu durum tüm WebM dosyalarına genellenemez. Üstveri eksikse kareler
   sayılmalı veya kayıt analiz öncesinde uygun biçime çevrilmeli.
3. **Küçük görüntüler, yüksek.** Sprint ve Spider için koni tespitini
   farklı boyutlarda ve sıkıştırma düzeylerinde sınayın. Özellikle
   koni renkleri ve piksel eşiklerini gözden geçirin.
4. **505 CSV çıktısı, orta.** İndirilen parkur.csv içinde kaynak video
   alanı bilgisayarın kullanıcı dizinini de içeren geçici tam yolu
   gösteriyor. Paylaşmadan önce video sütununu kaldırın. API tüm
   raporlarda yalnızca dosya adı veya analiz kimliği kullanmalı.

## Geçen kontroller

- 52 Python testi geçti. pip check bağımlılık sorunu bildirmedi.
- Chrome ile dört testte sonuç grafikleri açıldı. Sprint geçmişten
  yeniden okundu. 505, Mekik ve Spider için CSV indirmeleri tamamlandı.
- 320, 375, 768 ve 1366 piksel genişliklerde başlangıç sayfası yatay taşmadı.
- Dört örnekte bölüm sürelerinin toplamı raporlanan toplamla eşleşti.
- Desteklenmeyen uzantı 415, boş ve bozuk MP4 422 verdi. İki eşzamanlı
  yüklemeden biri 201, diğeri 409 aldı. İşlem sonunda API dizininde
  geçici MP4 kopyası kalmadı. Rapor ve görseller kalıcıdır.

## Tekrar çalıştırma

Yerel sunucu çalışırken proje kökünden çalıştırın. Bu komutlar standart
testleri ve tarayıcı akışını kapsar. Yukarıdaki ek hata senaryoları ayrıca denendi.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
$env:TUM_TESTLER='1'
npm.cmd --prefix frontend test
```
