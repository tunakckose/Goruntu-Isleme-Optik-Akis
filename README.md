# Tempo · Video ile saha analizi

Tempo yerel bilgisayarda video üzerinden sporcu performansını ölçer. Sprint, 505, mekik, Tenis Spider, CMJ, lateral shuffle, yan adım + sprint ve shuttle run için ayrı akışlar sunar. Serbest ölçümle diğer hareketlerde başlangıcı, ara olayları ve bitişi elle seçebilirsin.

## Windows'ta ilk kurulum

Python 3.12 ile proje klasöründe PowerShell aç.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Tempo.cmd
```

Sonraki açılışlarda **Tempo.cmd** dosyasına çift tıkla. Tarayıcı [yerel uygulamayı](http://127.0.0.1:8000) açar. Sunucuyu başlatan pencereyi açık tut. Kapatmak için Ctrl+C kullan. Sunucu zaten açıksa mevcut oturum kullanılır. Alternatif başlatma komutu aşağıdadır.

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Arayüz derlenmiş olarak gelir. Poz takibi için MediaPipe Pose Landmarker Lite modeli `hareket_analizi/pose_landmarker_lite.task` altında yerel olarak bulunur. Kişisel saha videoları, sporcu arşivi ve yedekleri kuruluma dahil değildir. Kullanıcı hesabı veya oturum denetimi yoktur. Hizmeti yalnızca yerel bilgisayarda çalıştır.

## Sunum akışı

1. **Yeni analiz** ekranında testi seç ve en fazla 250 MiB büyüklüğünde MP4, MOV, AVI, WebM veya MKV yükle. Dosyanın kodlaması ve okunabilirliği önizlemeyi etkileyebilir. Çekim rehberinde kadrajı kontrol et.
2. Gerçek hızda çekildiğini doğrula. Konileri kontrol et. Salon testlerinde birden çok kişi varsa ilk karede **Sporcu seç** ile gövdeyi işaretle. Hafif kamera kaymasını düzeltme seçeneği hızlı dönüşleri ve yakınlaştırmayı telafi edemez. İskelet ek görüntü işleme süresi gerektirir.
3. Otomatik seçim başarısız olursa **Olayları videodan seç** ile geçişleri sırayla işaretle. CMJ için iki ayağın havada olduğu ilk kareyi ve ilk yer temasını seç. Sıçrama yüksekliği uçuş süresinden tahmin edilir. Sprintte sadece iki sınır görünüyorsa **İki kare arasında süre ölç** seçeneğini kullan.
4. Farklı bir harekette **Serbest ölçüm** seç. 2–20 kare işaretle. Toplam süre ve ara süreler video zamanlarından hesaplanır. Hız için yalnızca bilinen toplam mesafeyi gir.
5. Takip videosu ve kontrol karelerini incele. Gerekirse geçişleri düzeltip yeni sürüm kaydet. Sonucu veya geçmişi **Yazdır / PDF** ile dışa aktar. Açılış ekranındaki örnek karşılaştırma kurgusaldır.
6. Aynı olaylar arasındaki bağımsız süreyi referans alanına girebilirsin. Bir karenin süresi 30 FPS için yaklaşık 33 ms, 120 FPS için yaklaşık 8 ms'dir. Otomatik takip, yavaş çekim, perspektif ve olay seçimi ek hata oluşturabilir. Testlerin geçmesi ölçümün saha doğruluğunu kanıtlamaz.

[Çekim ve düzeltme ayrıntıları](SAHA_KONTROL.md) · [Parkurlar](SAHA_TESTLERI.md) · [API](http://127.0.0.1:8000/docs)

## Arşiv ve kurtarma

SQLite veritabanı ve raporlar `sonuclar/api` altında saklanır. Düzeltme için özgün videoyu ayrıca sakla. Arşivdeki çöp kutusu bir denemenin tüm sürümlerini birlikte taşır ve geri getirir. Çöp kutusundaki dosyalar diskte kalır.

Mevcut veritabanı açılışta günde bir kez yedeklenir. Geçmişten ayrıca **Arşivi yedekle** seçilebilir. ZIP dosyaları `sonuclar/api/yedekler` altında birikir. Yedekler profil bilgilerini ve görüntü içeren raporları kapsar. Bunları özel tut ve disk alanını kontrol et.

Geri yüklerken sunucuyu kapat. Aşağıdaki komut en yeni yedeği henüz var olmayan bir klasöre çıkarır ve doğrular.

```powershell
$zip = Get-ChildItem .\sonuclar\api\yedekler\*.zip | Sort-Object LastWriteTime -Descending | Select-Object -First 1
.\.venv\Scripts\python.exe -m hareket_analizi.yedek --ac $zip.FullName --hedef .\sonuclar\kurtarilan
```

Doğrulama başarılıysa mevcut `api` klasörünü ayrı bir adla sakla ve kurtarılan klasörü `api` olarak adlandır. Sunucuyu yeniden aç.

## Geliştirme ve testler

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
Set-Location frontend
npm ci
npm run build
npm test -- --tam
```

Tarayıcı testleri Chrome ve Node.js kullanır. Testler geçici bir arşiv açar. Tam senaryolar yerel `Videolar` klasöründeki özgün çekimleri gerektirir. Yalnızca sunum akışını sınamak için `npm test -- --sunum` ve `Videolar/cmj 2.mp4` kullanılır.
