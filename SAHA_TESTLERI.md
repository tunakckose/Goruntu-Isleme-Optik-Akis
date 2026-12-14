# Gerçek saha videolarıyla entegrasyon testi

Bu ekleme mevcut `hareket_analizi.spor.analiz` işlevini değiştirmeden çalıştırır.
Sabit analiz alanında iki optik akış yönteminin video, CSV, grafik ve JSON
üretimini kontrol eder. Sporcuya özel otomatik süre veya metre/saniye ölçmez.

## Windows'ta kurulum

Depo kökünde:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe saha_testlerini_calistir.py
```

Pencereli elle alan seçimi için mevcut başlatıcı kullanılabilir:

```powershell
.\.venv\Scripts\python.exe calistir.py --mod spor --kaynak "Videolar/10_sprint.mp4"
```

Bu toplu test penceresizdir. Analiz alanı `saha_testleri.json` içindeki
`roi` değeridir: `[x, y, genişlik, yükseklik]`, orijinal piksel koordinatları.
Önayar 720x1280 videolar için `(0,400,720,650)` sabit dikdörtgenidir.
Farklı boyutlu videoda alanı tekrar belirlemek gerekir. Kamera hareketi veya
arka plan hareketleri bu alanın ölçümünü etkiler; otomatik sporcu maskesi yoktur.

## Videoları ekleme

Dört dosyayı `Videolar` klasörüne koyun. Kısa ad veya orijinal ad kabul edilir:

| Kısa ad | Orijinal gönderim adı |
|---|---|
| `10_sprint.mp4` | `10-sprint.mp4` |
| `505_sag_sol.mp4` | `505.sağ ve sol destek.mp4` |
| `5_10_5_mekik.mp4` | `5-10-5 mekik.mp4` |
| `tenis_spider.mp4` | `Tenis Spider Testi.mp4` |

Kısa adlar `.gitignore` ile dışarıda bırakılmıştır. Orijinal adları kullanırken
videoları Git'e eklemeyin; bu ekleme uzak depoya video yüklemez.

## Çalıştırma seçenekleri

```powershell
# Yalnız sprint
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --sec sprint10

# Yalnız dönüş ve mekik
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --sec 505 mekik

# Videolar başka klasördeyse
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --girdi-klasoru "C:\Videolarim"
```

Her çalışma `sonuclar/saha_testleri/<yeni_calisma_kodu>/` içine yazılır;
eski çalışma ezilmez. Her test için dört çıktı ve kökte `toplu_test_raporu.json`
oluşur. Bir test başarısız olsa da diğerlerine devam edilir; en az bir hata varsa
program çıkış kodu 1 olur.

## Otomatik kontrol kapsamı

- Kaynak video gerçekten açılır ve kareleri sayılır.
- Kaynak boyutu ve ROI sınırları doğrulanır.
- CSV ve JSON kare çiftleri `kaynak kare sayısı - 1` ile karşılaştırılır.
- CSV zaman/kare sırası ve hız/süre alanları kontrol edilir.
- Özetin ölçüm üretilen kare sayısı CSV ile karşılaştırılır.
- Karşılaştırma videosu baştan sona açılarak kare sayısı, FPS ve boyutu kontrol edilir.
- PNG grafik açılır; JSON standart dışı NaN/Infinity içeremez.

`GECTI`, bu teknik kontrollerin geçmesidir. Yönün gerçek sporcu yönüne uyduğunu,
sporcu takibinin doğru olduğunu veya performans ölçümünün doğrulandığını göstermez.
Ölçüm üretim oranı da bir takip doğruluğu oranı değildir.

## Test sürümleri

Koniler arasındaki doğrulanmış aralık 5 metredir. Mekik standart yard sürümü ve
standart sıra ile aynı değildir. Spider koni taşımalı, yaklaşık mesafeli uyarlamadır.
505 kaydı tek dönüş içerir. Bunlar standart normlarla otomatik puanlanmaz.

## Sonraki geliştirmeler

Sporcuya özel hareketli alan/maske, kamera hareketi telafisi, yer düzlemi ve geçiş
çizgilerinin kalibrasyonu, manuel referanslarla süre doğrulaması. Güvenlik modundaki
hareketli nesne ID'leri kişi/atlet kimliği olarak kullanılmamalıdır.

## Güvenlik kaydı düzeltmesi

`guvenlik.py` artık `KAYBOLDU` olayını yalnız o karede kapanan takipler için
bir kez yazar. Eski kod tüm geçmiş kapanan takipleri her karede yeniden yazıyordu.
Aşağıdaki regresyon kontrolü, hareket eden nesnenin kaybolmasından sonra
aynı ID için ikinci olay yazılmadığını sentetik video üzerinde sınar:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
