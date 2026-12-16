# Tempo sistem testi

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
