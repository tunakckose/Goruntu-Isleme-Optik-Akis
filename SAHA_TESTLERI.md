# Gerçek saha videolarıyla entegrasyon testi

## Sprint için pist çizgileriyle kalibrasyon

Sabit kamerayla, sabit FPS ve gerçek hızda çekilmiş düz bir kulvar kullanın.
İki enine çizgi arasındaki mesafeyi sahada doğrulayın. Kulvar numaraları ve
boyuna çizgiler tek başına mesafeyi belirlemez. Kamera kayıyor veya yakınlaştırma
değişiyorsa bu yöntem uygun değildir.

1. Sprint videosunu yükleyip **Pist çizgileriyle kalibre et** seçeneğini açın.
2. Çıkış çizgisinin iki kulvar kenarıyla kesiştiği noktalara tıklayın.
   Bitişte aynı sırayı izleyin. Örneğin önce sol ve sağ çıkış, sonra sol
   ve sağ bitiş. Yeşil çizgi düzlemsel perspektif dönüşümüyle bulunan
   yarı mesafedir. Gerekirse **Son noktayı sil** ile düzeltin.
3. Dosyanın FPS değerini girin. **Geçişleri otomatik bul** seçeneğini
   açın veya elle seçim için kaydırıcı ve tek kare düğmeleriyle her
   geçişi bulun, sırayla **Çıkış**, **Orta** ve **Bitiş** düğmelerine basın.
   Önceki bir geçişi yeniden seçerseniz sonraki seçimler temizlenir.
4. Mesafeyi metre olarak girin, koşulları onaylayıp analizi başlatın.
   Aynı geçiş ölçütünü her üç karede de kullanın. Zemindeki çizgiyi
   gövde hizasıyla karşılaştırmak perspektif hatası yaratabilir.
   Tarayıcıdaki kare arama yaklaşık olduğundan rapordaki yeşil çizgileri
   ve sıfır tabanlı kare numaralarını kontrol edin.

`POST /api/analiz/sprint` için video ve mesafeye ek olarak `pist`
(dört X Y çifti), `pist_fps`, `pist_onay=true` ve `kareler` (üç artan
kare numarası) gönderilir. Otomatik seçimde `kareler` alanını çıkartıp
`pist_otomatik=true` gönderin. Özetin `pist_cizgileri` alanında çıkış, orta
ve bitiş çizgileri yer alır. FPS kontrolü dosya üstverisiyle uyumu sınar.
Ağır çekimi veya her değişken kare hızlı kaydı otomatik saptayamaz.

### Otomatik pist geçişleri

Bu seçenek çizgiyi koşarak geçen tek bir sporcu içindir. Kaydı sporcu
çıkış çizgisinden önceyken başlatın ve bitişi geçtikten sonra durdurun.
Çizgi üzerinde hareketsiz başlayan sporcu için kareleri elle seçin.
Takip kutusunun alt orta noktası, dört köşeden hesaplanan perspektif
dönüşümüyle kulvar koordinatlarına çevrilir. Her çizgi için önce iki
kare geride, ardından iki kare çizgide veya ileride olmalıdır. Geçiş
karesi ileri taraftaki ilk karedir. Eksik, tekrarlı veya sırası bozuk
geçişlerde ölçüm reddedilir.

Kontrol görüntüsünde mavi kutuyu ve kırmızı noktayı inceleyin. Gölge ve
ayak hareketleri kutuyu kaydırabilir. Bu nokta yaklaşık bir zemin
konumudur. Fotosel veya ilk ayak temasıyla aynı olayı ölçmeyebilir.
`takip.csv` içinde `parkur_orani` çıkışta 0, ortada 0,5 ve bitişte 1 olur.

Kamera kontrolü kulvar dışındaki noktaları ilk kareyle sekiz farklı
kare arasında karşılaştırır. Belirgin hareket ölçülürse analiz durur.
Yeterli arka plan noktası bulunamazsa `kamera_kontrolu=false` döner
ve sonuç ekranında uyarı gösterilir. Kısa sarsıntılar gözden kaçabilir.

## Yerel FastAPI sunucusu

Proje kökünde PowerShell ile başlatın.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

[Tempo arayüzünde](http://127.0.0.1:8000/) testi seçin. **Dosya seç** ile
bir video yükleyin veya **Kamera** sekmesinden izin verip **Kaydı başlat**
ve **Kaydı bitir** düğmelerini kullanın. Önizlemeyi kontrol edip **Analizi başlat**
düğmesine basın. Tarayıcı kaydı sessizdir. Orijinali saklamak isterseniz
önizlemedeki indirme simgesini kullanın. API belgeleri [Swagger UI](http://127.0.0.1:8000/docs)
üzerinden açılır. Sunucuyu kendi terminalinizde başlattıysanız Ctrl+C durdurur.

| İstek | İşlev |
|---|---|
| `GET /api/testler` | Test adları ve dosya boyutu sınırı |
| `POST /api/analiz/{test}` | Video yükleme, analiz ve sonuç bağlantıları |
| `GET /api/analiz/{kimlik}` | Önceki analizi kimlikle okuma |
| `GET /api/analiz/{kimlik}/dosya/{ad}` | Görsel, CSV veya JSON alma |

İkinci bir PowerShell terminalinde örnek istek gönderebilirsiniz.

```powershell
curl.exe -F "video=@Videolar/10-sprint.mp4" -F "mesafe=10" http://127.0.0.1:8000/api/analiz/sprint
```

Test adları `sprint`, `505`, `mekik` ve `spider` olarak tanımlıdır.
Sprint, 505 ve Mekik için `aci` alanı `otomatik`, `yan`, `capraz`,
`yaklasan` veya `uzaklasan` olabilir. Tenis Spider kendi parkurunu izler.
Sonuçtaki `aci_secimi` gönderilen tercihi, `aci` kullanılan açıyı,
`yon` belirlenebilen ilk koşu yönünü ve `yontem` ölçüm yöntemini gösterir.
Uyumsuz bir seçimde açı kendiliğinden değiştirilmez. İlgili uyarıyı
kontrol edip uygun açıyla yeniden deneyin.

İstek biçimi `multipart/form-data` olmalıdır. `video` zorunludur.
`mesafe` toplam metre değeridir ve Sprint için gereklidir. İsteğe bağlı
`zaman` alanı aynı videonun kare zamanlarını içeren JSON dosyasıdır.
WebM dosyalarında karelere erişim için geçici kayıpsız bir kopya oluşturulur.
Zaman dosyası yoksa WebM'de kullanılabilir kare zamanları, aksi halde sabit
FPS kullanılır. Zaman dosyası ile video arasındaki süre farkı hem %10'u
hem 0,1 saniyeyi aşıyorsa işlem durur. Yalnızca aynı kayda ait olduğundan
eminseniz gelişmiş ayarlarda farkı onaylayın. API alanı `zaman_onay=true`,
komut satırı seçeneği `--zaman-onay` şeklindedir. Bu onay, kare sayısı ve
zaman sırası denetimlerini kaldırmaz. `aci`, `rota`, `koniler`,
`kutu`, `kareler`, `bas_kare` alanları aşağıdaki test ayarlarını kullanır.
Sayı dizilerini boşlukla ayırın. Tarayıcı kaydında video dosyasındaki FPS
kullanılır. Kare zamanlarının ayrıca kaydedilmesi gerekiyorsa aşağıdaki
PowerShell kamera komutlarını kullanın. MP4 ile birlikte zaman dosyasını
**Gelişmiş ayarlar** bölümünden seçin.

İstek analiz bitene kadar açık kalır. Başarıda HTTP 201 ile `id`, `sporcu`, `sonuc`
ve `dosyalar` döner. Aynı süreçte devam eden bir analiz varsa 409,
250 MiB üstü video için 413, desteklenmeyen dosya uzantısı için 415,
geçersiz ayar veya belirsiz ölçüm için 422 döner.

Profil oluşturmak için `POST /api/sporcular` isteğinde JSON olarak
`{"ad":"Ada Kaya","takim":"Genç"}` gönderin. Dönen `id` değerini analiz
formunda `sporcu_id` alanına ekleyebilirsiniz. `GET /api/sporcular` profilleri,
`GET /api/gecmis?sporcu_id=<id>` seçilen sporcunun ölçümlerini listeler.
`PUT /api/analiz/<kimlik>/sporcu` ile `{"sporcu_id":null}` göndermek atamayı kaldırır.

Bu servis tek kullanıcı ve tek Uvicorn süreci için tasarlandı. Kimlik
doğrulaması yoktur. Yalnızca yerel ve güvenilir videolarla kullanın.
Yüklenen video kopyası işlem sonunda silinir. Raporlar ve sporcunun
göründüğü kontrol kareleri `sonuclar/api/<kimlik>` altında kalır.
Otomatik süre tahminlerini görsellerden kontrol edin.

## React arayüzünü geliştirme

React kaynakları `frontend` içindedir. `api_deneme.html` oluşturulan
tek dosyalı sürümdür. Bu dosyayı doğrudan düzenlemeyin. Uygulamayı
kullanırken ayrı bir Node sunucusu veya internet bağlantısı gerekmez.

**Sporcular** sekmesinden ad soyad ve isteğe bağlı takım bilgisiyle profil
oluşturun. Analiz öncesinde sporcu seçebilir veya **Geçmiş** sekmesinden
bir sonucu açıp **Atamayı kaydet** ile sporcuyu sonradan belirleyebilirsiniz.
Profil silindiğinde raporlar **Atanmamış ölçümler** filtresinde kalır.

**Sporcular → Ölçümler ve gelişim** bölümünde test, mesafe ve rotaya göre
bir parkur seçin. Son, en iyi ve ortalama süreler seçilen grubun tamamını
kapsar. İki veya daha fazla ölçüm varsa grafik analiz sırasını gösterir.
Tarihler raporun oluşturulduğu zamana aittir. Videonun çekim tarihi farklı
olabilir. Mesafesi eksik raporlarda parkur eşleşmesini kendiniz kontrol edin.

Varsayılan karşılaştırma son iki ölçümü kullanır. Açılır listelerle iki farklı
ölçüm seçebilirsiniz. Yüzde farkı önceki süreye göre hesaplanır. Örneğin
5 saniyeden 4 saniyeye düşen bir süre %20 kısalmıştır.

Sunucu açılırken önceki geçerli API raporlarını mevcut atamaları koruyarak
geçmişe ekler. Profiller ve rapor bağlantıları `sonuclar/api/tempo.sqlite3`
içinde tutulur. Yedek almak için sunucuyu durdurup `sonuclar/api` klasörünün
tamamını kopyalayın. Tarayıcı verilerini temizlemek bu arşivi silmez.
Giriş kontrolü bulunmadığından sunucuyu yalnızca yerel bilgisayarda çalıştırın.

Kaynaklar değiştiğinde proje kökünde aşağıdaki komutları çalıştırın.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

Tarayıcı testleri için Chrome ve 8000 numaralı portta çalışan API gerekir.
Testler sanal kamera kullanır, saha videolarını yerel API'ye gönderir ve
gerçek raporlar oluşturur.

```powershell
npm.cmd --prefix frontend test
# Dört video ve CSV indirme kontrolleri
$env:TUM_TESTLER='1'
npm.cmd --prefix frontend test
```

## Komut satırında optik akış

Bu ekleme mevcut `hareket_analizi.spor.analiz` işlevini değiştirmeden çalıştırır.
Sabit analiz alanında iki optik akış yönteminin video, CSV, grafik ve JSON
üretimini kontrol eder. Varsayılan modda sporcuya özel süre ölçülmez.

## Yeni sprint kaydı ve dosyadan ölçüm

Kamerayı sabitleyin. Parkuru yandan veya koşucu kameraya yaklaşacak şekilde çekin. Başlangıç, orta ve bitişe
eşit aralıklı, zeminden ayırt edilen sarı, kırmızı veya turuncu koniler koyun.
Üç koni ve tek sporcu ilk kareden itibaren görünmeli. Sporcu ilk koninin
yanında kısa süre beklemeli ve son çizgiyi geçtikten sonra da birkaç kare
kadrajda kalmalı. Koşunun tamamı görünmeli. Arka planın çoğu karede boş
kalması otomatik takibi kolaylaştırır.

Örnekte toplam mesafe 10 metredir. Ölçtüğünüz değeri girin.

```powershell
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --kamera 0 --mesafe 10
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --sprint-video "Videolar/yeni.mp4" --mesafe 10
```

Kamera komutu hemen kayda başlar. Önizlemede boşluk kaydı bitirip analizi
başlatır. Esc kaydı durdurur, dosyayı korur ve analizi iptal eder.
`--saniye 15` ile 15 saniye önizlemesiz kayıt yapılabilir. Telefonla
çekilen normal hızlı videoyu bilgisayara aktarıp ikinci komutu kullanın.

Her çalışmada `sonuclar/saha_testleri/<çalışma>/sprint` altında yeni
bir klasör açılır. Kamera kaydı `kayit.mp4` ve `kayit.zaman.json` olarak
saklanır. Yeniden analiz için MP4 yolunu `--sprint-video` ile verin.
Kare alım zamanlarının kullanılabilmesi için iki dosyayı birlikte tutun.
Diğer dosyalarda sabit FPS varsayılır. Ağır çekim ve değişken FPS süreyi bozabilir.

Varsayılan `--aci otomatik` seçeneğinde ilk ve son koni arasındaki düşey
fark yatay farkın dörtte birini aşmıyorsa yandan takip seçilir. Aşıyorsa
derinlik takibi yapılır. Yatay fark en az düşey fark kadarsa bu çekim
çapraz olarak gösterilir. Koşunun yönü başlangıç konumundan belirlenir.
Kamera eğimi bu seçimi yanıltabilir. Açıyı komutta da belirleyebilirsiniz.

- `--aci yan` takip kutusunun yatay merkezini konilerin dikey
  hizalarıyla karşılaştırır. Başlangıç, çizgiye ulaşma ve ilk sürekli
  hareket koşulları sağlandığında belirlenir.
- `--aci yaklasan` açık zemin üzerinde iki koyu ayakkabıyla sabit
  çıkış varsayar. Çıkışta arka ayağın yükselişini, ortada ve bitişte
  ayakkabının koni tabanı hizasına gelişini arar. Hiza yatay varsayılır.
  Bitişte konilerin düşey açıklığının %2,5'i kadar (en az 2 piksel)
  yaklaşma payı vardır. Bu yöntem kameradan uzaklaşan koşular için uygun değildir.
- `--aci uzaklasan` ile yakın koniden uzağa koşulur. Sporcunun takip
  kutusunun alt kenarı izlenir. Bitişten sonra da ayakları kadrajda tutun.
- `--aci capraz` hem yatay hem düşey ayrım gerektirir. Yöne göre
  ayakkabı hizası veya kutunun alt kenarı kullanılır.

Sprint ve Mekik takibinde `takip.csv` içindeki `koni_konumu`, eşit aralıklı
üç koniyi 0, 1 ve 2 konumlarına taşıyan tek boyutlu perspektif hesabıdır.
Uzaklaşan Sprint geçişleri ve derinlikte Mekik yön değişimleri bu hesabı
kullanır. Kamera sabit, koşu hattı düz olmalıdır. Tüm sahanın ölçüleri
bu yöntemle çıkarılamaz.

Küçük Sprint videolarında otomatik tespit için görüntü en fazla iki kat
büyütülür. Rapordaki piksel koordinatlarını özgün boyuta çevirmek için
`koordinat_olcegi` değerine bölün. Elle girişlerde özgün pikselleri kullanın.
Koniyle ayağın örtüşmesi ve perspektif süreyi etkileyebilir.
`gecisler.jpg` görüntülerinde turuncu koni hizasını, yeşil takip kutusunu
ve yaklaşan koşuda kırmızı ayakkabı işaretlerini kontrol edin. İki yöntemin
çıkış tanımları farklıdır. Sonuçlar fotosel ölçümüyle doğrulanmamıştır.
`parkur.csv` ve `ozet.json` iki bölüm süresini ve toplam ortalama hızı verir.
Otomatik geçiş bulunamazsa `takip.csv` ile kare konumlarını inceleyin.

Elle düzeltme seçenekleri aşağıdaki gibidir.

- `--elle` ile ilk karede başlangıç, orta ve bitiş konilerinin tabanlarını
  sırayla tıklayın. R seçimi sıfırlar, Enter onaylar.
- `--koniler X1 Y1 X2 Y2 X3 Y3` aynı sırada piksel koordinatlarını alır.
- `--kutu X Y EN BOY` ilk karede sporcuyu çevreleyen kutuyla CSRT takibini başlatır.
- `--kareler BAS ORTA SON` ile üç geçişin sıfır tabanlı karelerini girin.
  Koşu yönü için `--elle` veya `--koniler` ile birlikte kullanın.

## Yeni 505 kaydı ve dosyadan ölçüm

```powershell
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --kamera 0 --sec 505
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --505-video "Videolar/505.sağ ve sol destek.mp4"
```

Kamera hemen kayda başlar. Boşluk kaydı bitirip analizi başlatır.
Esc analizi iptal eder. Önizlemesiz kayıt için örneğin `--saniye 15` ekleyin.
Kayıt ve kare zamanları aynı klasörde tutulur. Tekrar analizde
`--505-video` ile MP4 dosyasını seçin. Zaman dosyası yoksa sabit FPS varsayılır.

Tek sporcuyu sabit kamerayla, kapıya yaklaşmadan önce kaydetmeye başlayın.
Sporcu kapıyı ikinci kez geçene kadar çekin. Geçiş konisi kırmızı, dönüş
konisi sarı olmalı. Otomatik seçim her renkte en büyük belirgin adayı kullanır.
Farklı renklerde veya hatalı seçimde `--elle` ile önce geçiş sonra dönüş
konisinin tabanına tıklayın. Aynı sıra `--koniler X1 Y1 X2 Y2` için de geçerlidir.
Mesafe varsayılan olarak 5 + 5 metredir. `--mesafe` gidiş ve dönüş toplamını alır.

- `--aci yaklasan` modunda dönüş konisi kameraya daha yakındır.
  Açık zemindeki koyu ayakkabıların sabit temasları arasında kapı geçişleri
  tahmin edilir. Dönüş desteğinin orta karesi süreyi ikiye ayırır.
- `--aci yan` takip kutusunun yatay merkezini izler. Dönüş, kutunun
  gidiş yönündeki en uzak konumuna yakın karelerin ortasıdır. İsteğe bağlı
  `--kutu X Y EN BOY` ile ilk kareden CSRT takibi başlatılır.
- Dönüş konisi daha uzaktaysa `--aci uzaklasan` ile kutunun alt kenarı
  izlenir. Otomatik veya çapraz seçimde gidiş yönünü kırmızı geçiş ve sarı
  dönüş konilerinin konumu belirler. İki koniyle üç noktalı perspektif
  hesabı yapılmaz. `--kareler GIRIS DONUS CIKIS`
  ile üç olayı sıfır tabanlı kare olarak elle belirleyebilirsiniz.

`sonuclar/saha_testleri/<çalışma>/505` klasöründe `gecisler.jpg` ile
seçimleri kontrol edin. `parkur.csv` ve `ozet.json` sonuçları içerir.
Destek ayağının tarafı otomatik belirlenmez. Bağımsız süre doğrulaması
yapılmamıştır.

## Önceden kalibre edilen 505 kaydı

```powershell
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --sure-505
```

Bu seçenek yalnızca kalibre edilen tek dönüşlü 505 kaydını işler.
`--sec 505` ise mevcut optik akış testini çalıştırır.
`sonuclar/saha_testleri/<çalışma>/505` altında `parkur.csv`, `ozet.json`,
`temaslar.csv` ve `gecisler.jpg` oluşur. Görselde turuncu çizgi koni
hizasını, yeşil halka seçilen ayakkabı tabanını gösterir.

Kamera kayması düzeltildikten sonra en az üç kare sabit kalan koyu
ayakkabı adayları aranır. Kırmızı koni hizasındaki iki geçiş, komşu
temasların orta kareleri ve görüntüdeki dikey konumları arasında doğrusal
olarak tahmin edilir. Kareler sıfırdan başlar. Yakın sarı konideki sabit
taban aralığının ortası gidiş ve dönüşü ayırır. Sabit taban süresi toplamın
içindedir. Ortalama hız için 5 + 5 metre varsayılır.

Yatay koni hizası, perspektif ve adım konumu tahmini etkiler. Sonuçlar
fotoselle doğrulanmamıştır. Sol destek etiketi bu videoda elle belirlenmiştir.
Sağ ve sol karşılaştırması için karşı ayakla ikinci bir kayıt gerekir.

## Yeni mekik kaydı ve dosyadan ölçüm

```powershell
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --kamera 0 --sec mekik
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --mekik-video "Videolar/5-10-5 mekik.mp4"
```

Sabit kamerada tek sporcu ve üç eşit aralıklı koni görünmeli. Sporcu ilk
karelerde çıkış noktasında beklemeli. Boşluk kaydı bitirip analizi başlatır.
Esc analizi iptal eder. Önizlemesiz kayıt için örneğin `--saniye 20` ekleyin.
Yeniden analizde MP4 ve aynı adlı `.zaman.json` dosyasını birlikte tutun.
Zaman dosyası olmayan videolarda sabit FPS varsayılır.

Varsayılan `--rota otomatik` başlangıç konisine göre aşağıdaki düzeni seçer.

| Seçenek | Koni sırası | Varsayılan bölüm mesafeleri |
|---|---|---|
| `--rota 5-10-5` | Orta → ilk uç → diğer uç → orta | 5 + 10 + 5 m |
| `--rota uyarlama` | Uç → orta → başlangıç → diğer uç → başlangıç | 5 + 5 + 10 + 10 m |

Komşu koniler 5 metre aralıklı kabul edilir. Farklı aralıklar için
`--mesafe` ile koşulan toplam mesafeyi metre cinsinden belirtin.
Otomatik koni seçiminde sorun olursa `--elle` ile bir uçtan diğerine
sırayla üç tabanı tıklayın. `--koniler X1 Y1 X2 Y2 X3 Y3` de kullanılabilir.

`--aci yan` seçeneği takip kutusunun merkezini kullanır. İsteğe bağlı
`--kutu X Y EN BOY` ile ilk karede sporcuyu seçin. `--aci yaklasan`
ilk bölümde kameraya doğru koşulduğunu belirtir. `--aci uzaklasan`
ilk bölümde uzaklaşmayı belirtir. Ayakkabılar ilk karede ayırt edilemiyorsa,
sporcu kutusu girildiyse veya uzaklaşma elle seçildiyse kutunun alt kenarı
izlenir. Varsayılan seçim
koni hizalarına bağlıdır. Dönüşler koni bölgesindeki kalışın orta
karesiyle tahmin edilir. El teması ve resmi çizgi geçişi doğrulanmaz.
`--kareler` ile çıkış, dönüşler ve bitişi sıfır tabanlı kare olarak
verebilirsiniz. İlk rota için dört, ikinci rota için beş sayı gerekir.

`sonuclar/saha_testleri/<çalışma>/mekik` klasöründe `gecisler.jpg`,
`bolumler.csv` ve `ozet.json` oluşur. Otomatik analiz ayrıca
`takip.csv` yazar. Koniler soldan sağa veya yukarıdan aşağıya
1'den başlayarak numaralanır.

## Önceden kalibre edilen mekik kaydı

```powershell
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --sure-mekik
```

`5-10-5 mekik.mp4` kaydında sporcu başlangıçtan orta koniye gidip
başlangıca döner, sonra uzak koniye gidip başlangıca döner.
Komşu koniler arasını 5 m kabul ederek dört bölümü 5 + 5 + 10 + 10 m
olarak raporluyoruz. Sonuç standart 5-10-5 puanı olarak kullanılamaz.

Kamera hareketi düzeltildikten sonra arka ayakkabının en az üç kare
süren sola hareketinin ilk karesi çıkış kabul edilir. Koni hizasındaki
bölgede en az on kare görülen tabanın kalış aralığının ortası bölümleri
ayırır. El temasının anı ölçülmez. Son dönüşten sonra en aşağıdaki
tabanın başlangıç hizasına ulaşıp üç kare boyunca aynı hizada veya
ötesinde kaldığı dizinin ilk karesi bitiştir. Eşikler bu 30 FPS kayda
özeldir. Süre ve nominal mesafeden hesaplanan hız bağımsız ölçümle
doğrulanmamıştır.

`sonuclar/saha_testleri/<çalışma>/mekik` altında `bolumler.csv`,
`ozet.json` ve `gecisler.jpg` oluşur. Görselde turuncu çizgi koni
hizasını, yeşil halka seçilen tabanı gösterir. Kareler sıfırdan başlar.
Yarım kareler görüntüde en yakın tam kareye yuvarlanır.
`--sec mekik` mevcut optik akış testini ayrı çalıştırır.

## Yeni Tenis Spider kaydı ve dosyadan ölçüm

```powershell
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --kamera 0 --sec spider
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --spider-video "Videolar/Tenis Spider Testi.mp4"
```

Kamerayı sabitleyin ve beş sarı veya parlak kırmızı koninin tamamını
kadrajda tutun. Başlangıçta sporcu kısa süre sabit beklesin. Koniler
tek tek merkeze taşınmalı ve birbirini örtmeden dar bir grupta durmalı.
Son koni bırakıldıktan sonra en az bir saniye daha kaydedin. Boşluk
kaydı bitirip analizi başlatır. Esc analizi iptal eder. Önizlemesiz
çekim için örneğin `--saniye 25` ekleyebilirsiniz.

Program başlangıçtaki beş koniyi ileri, son karede merkezde bulunan
beş koniyi geri izler. Renk ve zaman sırasını karşılaştırır. Çıkış,
zemine yakın görüntü noktalarının optik akışla belirlenen ilk sürekli
hareketidir. Bitiş, son koninin merkezde sabit görünmeye başladığı
karedir. Kamera kayması, benzer renkli nesneler ve uzun örtülmeler
tahmini etkileyebilir. Bu yöntem koni taşımalı uyarlamaya özeldir.

- `--bas-kare 28` yalnızca çıkış karesini elle belirler.
- `--kareler` ile önce çıkışı, ardından her tur için alış ve bırakma
  karelerini girin. Toplam 11 sayı gerekir. Kareler sıfırdan başlar.
  Bu seçenekte renk ve konum tespiti atlanır.
- `--mesafe` yalnızca beş turun toplam parkur uzunluğu metre cinsinden
  biliniyorsa kullanılmalıdır. Bu durumda toplam ortalama hız da yazılır.

`sonuclar/saha_testleri/<çalışma>/spider` altında `gecisler.jpg`,
`turlar.csv` ve `ozet.json` oluşur. Kameradan kaydedilen MP4 ve aynı adlı
`.zaman.json` dosyasını birlikte saklayın. Diğer dosyalarda sabit FPS
varsayılır. Kontrol görselinde ilk satır çıkış ve bitişi, sonraki beş satır
her koninin alış ve bırakma anlarını gösterir.

## Önceden kalibre edilen Tenis Spider kaydı

```powershell
.\.venv\Scripts\python.exe saha_testlerini_calistir.py --sure-spider
```

Koni taşımalı uyarlamada çıkış, ayakkabının ilk on karedeki konumuna
göre 12 pikselden fazla sola kaydığı üç karelik dizinin başlangıcıdır.
Program renk ve konumla beş hedefi sırayla arar. Hedefteki koni tabanı
altı kare boyunca önceki hizasından yukarıda kaldığında veya görünmediğinde
alınış tahmin edilir. Örtülme bu tahmini etkileyebilir.

Merkeze dönüş, koninin merkez sırasındaki yerinde en az altı kare
sabit göründüğü dizinin ilk karesidir. Bir sonraki tur aynı karede başlar.
Son koninin yerleşmesi testi bitirir. Yöntem elin koniyi bıraktığı anı
ölçmez. Hedef sırası, renkler ve bölgeler yalnızca bu kayıt için ayarlıdır.
Mesafeler kesinleşmediği için hız hesaplanmaz.

`sonuclar/saha_testleri/<çalışma>/spider` klasöründe `turlar.csv`,
`ozet.json` ve `gecisler.jpg` oluşur. Görselde her satırda solda hedef
bölgesi, sağda merkeze gelen koninin tabanı işaretlenir. Kareler sıfırdan
başlar. `--sec spider` mevcut optik akış testini ayrı çalıştırır.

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
