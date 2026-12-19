# Tempo saha kontrolü

## İlk denemeyi sahada kontrol et

1. Kısa bir deneme videosu seç. **Ön kontrol** çözünürlüğü, kare hızını, örnek karelerdeki netliği ve arka plan hareketini inceler. Ön kontrol geçmişe ölçüm eklemez.
2. İlk karede sarı halkaların gerçek koni tabanlarıyla eşleştiğini doğrula. Halkalar otomatik algılamanın ilk tahminidir. Sprint, 505 ve mekikte gerektiğinde **Koni seç** ile düzelt. Pist modunda FPS dosyadan doldurulur.
3. Aynı başlangıç ve bitiş ölçütleriyle kronometre tuttuysan **Referans süre** alanına saniye olarak gir. Yüzde fark, mutlak süre farkının referans süreye bölünüp 100 ile çarpılmasıyla hesaplanır. Referans değeri ve farklar özet raporuna kaydedilir.
4. Analiz tamamlandığında **Takip videosu → Geçişleri düzelt** bölümünü aç. Olayı seç, kare numarasını yaz ve **Düzeltilmiş sonucu kaydet** düğmesine bas. Tek bir olayı değiştirmek için videoyu hedef karede durdurup o kareyi gösteren kaydet düğmesini de kullanabilirsin. Birden fazla olayı düzenlerken her biri için **Kareyi ata** düğmesini kullan. Elle ölçümde ara kare tahminleri tam kareye yuvarlanır.
5. Bu işlem geçmişe yeni bir ölçüm ekler. Düzeltilen ölçüm sporcu atamasını korur. Grafikte yalnızca son sürüm sayılır. Önceki ölçümlerde sürüm bağlantısı yoksa mükerrer kayıtları kontrol et.

**Güvenilir** teknik kontrollerde uyarı bulunmadığını gösterir. **Kontrol gerekli** durumunda uyarıları ve geçişleri incele. **Yetersiz** durumunda ölçüme dayanmadan önce yeni çekim yap. Bu sınıflar saha doğruluğu garantisi vermez. Az dokulu bir sahada netlik uyarısı çıkabilir.

## Çekim ve analiz

1. Kamerayı sabitle. Kaydı normal hızda başlat. Ayakları ve işaretleri kadrajda tut. Ölçülen mesafeyi ve 505 için dönüşte kullanılan ayağı ayrıca kaydet.
2. Videoyu seç. Sprintte üç koniyi çıkış, orta ve bitiş sırasıyla işaretle. Mekikte bir uçtan diğerine ilerle. 505 için kırmızı geçiş, ardından sarı dönüş konisini seç. Otomatik algılama için seçimleri boş bırak.
3. Sporcu seçimi ilk kareyi kullanır. Kutuyu iki karşı köşeye dokunarak çiz. Yaklaşan 505 için kutuyu boş bırak. Elle olay kareleri girerken kutu kullanma.
4. Konisiz sprintte yalnızca gerçek mesafesi bilinen çizgilerle pist kalibrasyonu yap. Aynı kulvarın dört köşesi ve sabit FPS gerekir. Kulvar kenarları tek başına mesafeyi vermez.
5. Sonuçta video üzerindeki izleri ve geçiş görüntülerini kontrol et. Takip yüzdesi, olaylar arasındaki karelerin kaçında konum bulunduğunu gösterir. Yüksek oran doğru sporcunun veya doğru geçiş anının bulunduğunu garanti etmez.
6. 505 için model dönüş çevresindeki iki ayak ucunun görüntüdeki hareketini karşılaştırır. Bu yöntem zemine uygulanan kuvveti ölçmez. Örtülme, aynalama ve kamera hareketi sonucu etkiler. Tarafı biliyorsan analizden önce elle seç. Sağ ve sol kayıtları gelişim grafiğinde ayrı gösterilir.

## Yandan sprintte çift duba

Çıkışa ve bitişe aynı renkte ikişer duba koy. Her çiftin biri kameraya yakın, diğeri uzak olsun. Dört taban da ilk karede görünsün. Kamera sabit ve koşu yönüne dik olsun.

Sabit FPS ile çekilen sprintte iki çift tek anlamlı olarak bulunursa pist ayarları açılır. Önce turuncu çıkış ve pembe bitişin doğru yönde olduğunu doğrula. Gerekiyorsa **Çıkış ve bitişi değiştir** düğmesine bas. Uçları duba tabanlarına sürükle. Otomatik seçim yoksa **Pist çizgileriyle kalibre et** ve **Yandan çekim · Çift duba** seçeneklerini aç. Sırayla uzak çıkış, yakın çıkış, uzak bitiş ve yakın bitişe dokun.

Mavi hat başlangıçta kulvarın ortasındadır. **Koşu hattı** kaydırıcısı uzak dubadan yakın dubaya doğru ilerler. Koşucunun izlediği düz hatta getir. Yeşil çizgi perspektif hesabıyla bulunan yarı mesafedir. Ortadaki beşinci duba bu hesabı belirlemez.

Otomatik süre, takip kutusu merkezinin seçilen hatta düşen noktasının iki çizgiyi geçişi arasındadır. Sporcunun ilk hareketini veya gövdesinin tam geçişini ölçmez. Sporcu yanlara kayarsa, işaretler zeminden ayrılırsa veya kutu yanlış kişiyi izlerse sonucu kontrol et. Gerekiyorsa geçişleri elle seç. Çizgiler değiştiğinde tekrar analiz yap.

## Otomatik pist sabitleme

Pist çizgilerini seçip **Geçişleri otomatik bul** seçeneğini aç. Sabitleme kendiliğinden çalışır. Kulvar dışında sabit ve ayırt edilebilir ayrıntılar bırak. Uygulama her kareyi ilk kareyle eşleştirir. Sonuçta görünen piksel değeri pist köşelerindeki en büyük düzeltmedir.

Köşelerde kısa kenarın %2’sini aşan kayma, fazla dönme veya yakınlaştırma ölçümü durdurur. Eşleştirme sonradan kaybolursa da ölçüm durur. İlk karede yeterli arka plan noktası yoksa sabitleme devreye giremez ve sonuç uyarıyla gösterilir. Böyle bir kayıtta kamera hareket etmişse ölçümü kullanma. Elle kare seçiminde sabitleme uygulanmaz.

## Veriler ve sınırlar

Sunucu geçici videoyu siler. Raporla birlikte kontrol görüntüleri ve iz.json içindeki zaman ve konum bilgileri saklanır. Oynatma için tarayıcıdaki özgün dosya kullanılır. Yeni kayıtları Geçmiş’ten düzeltmek için özgün videoyu tekrar seç. Uygulama video içeriğinin SHA-256 özetini doğrular. Eski kayıtların dosya özeti yoksa yeni analiz başlat. Kaynak ayarları ve varsa harici zaman dizisi ölçümle saklanır. Tarayıcının çözemediği video biçimlerinde önizleme çalışmayabilir.

Harici kare zamanları girildiğinde ölçüm onları kullanır. Oynatma dosyanın kendi zaman çizelgesini izler. Otomatik zaman bilgisi okunamazsa sabit FPS varsayımı raporlanır. Değişken FPS veya yavaşlatılmış görüntüyle pist kalibrasyonu kullanma.

## Yerel model

[Google MediaPipe Pose Landmarker Lite](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task) dosyası hareket_analizi/pose_landmarker_lite.task konumundadır. SHA256 özeti `59929E1D1EE95287735DDD833B19CF4AC46D29BC7AFDDBBF6753C459690D574A`. Çıkarım yerelde yapılır.

## Tenis Spider yön koşusu

- **Tenis Spider** sekmesinde videoyu aç ve **Spider türü** alanını kontrol et. İlk karelerde beş sabit koni bulunursa koni taşıma, aksi halde yön koşusu önerilir.
- Kamerayı sabitle. İlk çıkıştan önce merkezde kısa bir süre bekle. Sporcunun kıyafeti zeminden ve arka plandan renk olarak ayrışmalı.
- Kameraya göre yakın yan → yakın çapraz → ön orta → uzak çapraz → uzak yan sırasını veya tersini seç. Her hedeften sonra aynı merkeze dön. Yön adları bu sıradan gelir.
- Her hedefin merkezden uzaklığını metre cinsinden koşu sırasıyla boşlukla ayırarak girersen gidiş ve dönüş için ayrı ortalama hızlar hesaplanır. Mesafeler bilinmiyorsa alanı boş bırak.
- Hedefe ulaşma ve merkeze dönüş anları sporcu hareketinden tahmin edilir. **Geçişleri düzelt** ile videodan kontrol et. Otomatik takip başarısız olursa **Gelişmiş ayarlar** altında çıkış ve beş hedef–merkez çifti için 11 kare gir.
- İlk çıkış yoksa ilk merkeze dönüşten başlayarak 9 kare kullan. Dört tam tur ölçülür. Bu toplamı beş turluk süreyle kıyaslama. Mesafe giriyorsan yine beşini de sırayla yaz.

## Yeni salon kayıtları

**Yeni analiz** ekranında testi seç, **Videolar klasöründen aç** ile kaydı yükle. Kendi çekimin için dosya seçebilirsin. Yavaşlatılmış kopyalarda gerçek çekim zamanını doğrula. İzleme hızını değiştirmek ölçümü etkilemez.

| Test | Varsayılan düzen | Ölçüm |
|---|---|---|
| CMJ | Önden veya yandan çekim, görünür ayaklar ve gövde | Her tekrarın ayrılma ve iniş kareleri, uçuş süresi ve tahmini yükseklik |
| Lateral Shuffle 2 | 5,25 × 2,06 m dikdörtgen | 8 bölüm, 29,24 m |
| Yan adım + sprint | Sağa 5 m, sola 10 m | İki ayrı süre ve ortalama hız |
| Shuttle Run | Sağ 5 m, sola 10 m, merkeze 5 m | Üç ayrı süre ve ortalama hız |

Üç salon koşusunda sarı üst takibi başarısız olursa omuz ve kalça takibi denenir. Parkur düzeni ve koşu yönü seçilen testle eşleşmeli. Otomatik çıkış, gövdenin ilk sürekli yatay hareketinden tahmin edilir. Dönüşte yatay yön değişimi, koni geçişlerinde gövde merkezinin koni hizasına gelişi kullanılır. Bunlar ayak teması veya fotosel ölçümü değildir. Lateral Shuffle 2 sağ arkadan başlar, sol arka, sol ön, sağ ön ve sağ arka sırasını izler. Aynı yoldan ters sırada geri döner.

CMJ’de ayak ve kalça hareketleri yerel poz modeliyle takip edilir. Yüksek kare hızlı çekimde belirgin bir taban izi varsa ayrılma ve iniş bu izle karşılaştırılır. Ayak seviyesinin yerden ayrıldığı ve yere döndüğü kareleri doğrula. Tahmini yükseklik metre cinsinden 9,80665 × uçuş süresi² / 8 formülüyle hesaplanır. Kalkış ve iniş anında ağırlık merkezi yüksekliğinin aynı olduğu varsayılır. Geçmişte ve gelişim grafiğinde en yüksek tekrar gösterilir. Referans süresi en uzun uçuşla kıyaslanır.

Otomatik takip kesilirse **Olayları videodan seç** bölümünden sırayla işaretle. CMJ için her tekrarın ayrılma ve inişini ayrı ayrı seç. Sonuç ekranından hatalı kareyi değiştirerek yeni sürüm kaydedebilirsin. Hatalı veya eksik tekrar sayısını düzeltmek için yeni analiz başlat.

## Teknik kontroller

Proje ortamında `python -m unittest discover -s tests` ile birim ve API testlerini çalıştır. `python tarayici_testleri.py --salon` dört yeni videoyu, `python tarayici_testleri.py --tam` tüm tarayıcı senaryolarını çalıştırır. Tarayıcı kontrolleri geçici arşiv kullanır.
