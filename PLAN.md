# Proje Planı: Optik Akış ile Hareket Tespiti

**Konu:** Video içerisindeki hareketi tespit ederek hareket yönü ve hızını belirleme
**Yöntemler:** Lucas–Kanade, Farneback Optical Flow
**Alanlar:** Spor analitiği, Güvenlik
**Mevcut temel:** `optik_akis.py` (sabit ROI'de LK/Farneback karşılaştırma aracı — referans olarak korunur, dokunulmaz)

---

## 1. Hedef

Mevcut tek dosyalık analiz aracını, **tek optik akış çekirdeği + iki uygulama modu** olan bir pakete dönüştürmek:

- **Spor modu:** Mevcut davranış korunur (sabit ROI'de LK/Farneback hız-yön ölçümü).
- **Güvenlik modu:** Tam karede **otomatik** hareket tespiti; hareket eden nesneleri bulur, ısrarlı takip ile ID verir, nesne başına yön ve hız üretir, olay günlüğü tutar.
- **Kaynaklar:** Hem kayıtlı video dosyaları hem **webcam** (`--kaynak 0`) canlı modda çalışır.

---

## 2. Paket Yapısı

```
Görüntü İşleme Optik Işın/
├── hareket_analizi/            # paket (Türkçe, ASCII güvenli ad)
│   ├── __init__.py
│   ├── cekirdek.py             # video kaynak yönetimi (dosya/webcam), LK + Farneback,
│   │                           # hız-yön özetleme (optik_akis.py'den taşınır)
│   ├── takip.py                # ısrarlı nesne takipçisi (yeni)
│   ├── guvenlik.py             # maske → nesne → takip → olay günlüğü (yeni)
│   ├── spor.py                 # mevcut analiz davranışı (optik_akis.py'den taşınır)
│   ├── rapor.py                # CSV / JSON / grafik / ısı haritası / video yazıcıları
│   └── cli.py                  # argparse: --mod spor|guvenlik, --kaynak, ...
├── calistir.py                 # ince başlatıcı (kök dizinden tek satırla çalıştırma)
├── optik_akis.py               # referans — değiştirilmez
├── Videolar/                   # giriş videoları (+ indirilecek güvenlik test videosu)
├── sonuclar/                   # tüm çıktılar
└── PLAN.md                     # bu dosya
```

### Kullanım örnekleri

```bash
# Güvenlik modu — kayıtlı video
python calistir.py --mod guvenlik --kaynak Videolar/guvenlik_test.mp4

# Güvenlik modu — webcam (canlı)
python calistir.py --mod guvenlik --kaynak 0

# Spor modu — mevcut davranış
python calistir.py --mod spor --kaynak Videolar/plank.mp4 --baslangic 2.6 --bitis 35.2

# Korunan bölge ile alarm (güvenlik modu)
python calistir.py --mod guvenlik --kaynak 0 --bolge 100 80 220 160
```

---

## 3. Israrlı Takipçi Tasarımı (`takip.py`)

Her takip edilen nesne için tutulan durum:

| Alan | Açıklama |
|---|---|
| `id` | Kalıcı kimlik (1'den başlar, asla yeniden kullanılmaz) |
| `merkez` | Son kutu merkezi (px) |
| `kutu` | Son sınır kutusu |
| `gecmis` | Merkez geçmişi (iz çizgisi ve grafik için) |
| `hiz` | EMA ile yumuşatılmış hız (px/s) |
| `kayip_kare` | Görülmediği kare sayısı |
| `yas` | Toplam görüldüğü kare sayısı |

**Eşleştirme:** Son hıza göre bir sonraki konum **tahmin edilir**; tahmin–ölçüm merkez
mesafesine göre **en yakın eşleme** yapılır (Hungarian yerine greedy → yeni bağımlılık
yok, scipy gerekmez). Mesafe eşiği aşıyorsa eşleşme kurulmaz.

**Süreklilik:** Nesne en fazla ~25 kare kaybolursa ID'si korunur; tekrar görününce aynı
ID ile devam eder. Süre dolarsa ID kapatılır ve `KAYBOLDU` olayı yazılır.

**Nesne başına çıktı:** 8 yön pusulası etiketi (SAĞ, SAĞ-YUKARI, …) + hız (px/s,
isteğe bağlı `--olcek` piksel/metre kalibrasyonu ile m/s).

---

## 4. Güvenlik Modu Boru Hattı (`guvenlik.py`)

1. **Hareket maskesi:** Farneback akış büyüklüğü → eşik (sabit veya Otsu) →
   morfolojik açma/kapama ile gürültü temizliği
2. **Nesne bulma:** `cv2.connectedComponentsWithStats` → minimum alan filtresi →
   hareket eden kutular
3. **Takip:** Kutular `takip.py` takipçisine → ID'li, hızlı, yönlü nesneler
4. **Korunan bölge:** `--bolge X Y W H` verilen alanda ID'li hareket varsa `ALARM` olayı
5. **Çıktılar:**
   - ID + hız + yön etiketli, iz çizgili **video**
   - `olaylar.csv` — belirme / kaybolma / alarm zamanları
   - `ozet.json` — nesne başına özet istatistikler
   - **ısı haritası PNG** — hareket yoğunluğu
   - nesne başına **hız grafiği PNG**

**Webcam modu:** Canlı pencere (Q ile durdurma), çıkışta aynı raporlar yazılır.

---

## 5. Spor Modu (`spor.py`)

Mevcut davranış birebir korunur. Opsiyonel iyileştirmeler:

- Zaman serisi yumuşatma (tek karelik gürültüyü azaltır)
- Farneback'i tam kare yerine ROI + kenar payıyla hesaplayıp hız kazancı

---

## 6. Test Videosu

- Güvenlik modu için internetten ücretsiz stok kayıt (koridor/bahçede yürüyen insanlar)
  seçilip `Videolar/guvenlik_test.mp4` olarak eklenir (Pexels/Pixabay gibi kaynaklar).
- Kullanıcının mevcut videoları spor modunun test girdisi olarak kalır.

---

## 7. Aşamalar

| # | Aşama | İçerik | Bitiş kriteri |
|---|---|---|---|
| 1 | Paket iskeleti | Mevcut kod `cekirdek.py`/`rapor.py`/`spor.py`'ye taşınır; `calistir.py` + `cli.py` | `--mod spor` çıktıları mevcut araçla birebir aynı (regresyon kontrolü) |
| 2 | Takipçi | `takip.py` — ısrarlı takip, tek başına test edilebilir | Kısa videoda ID sürekliliği doğrulanır |
| 3 | Güvenlik modu | Maske → nesne → takip → olay günlüğü; video kaynağı; ardından webcam | `guvenlik_test.mp4` üzerinde ID'li kutulu video + olaylar.csv üretilir |
| 4 | Raporlama | Isı haritası, ID hız grafikleri, ozet.json zenginleştirme | Tüm çıktılar `sonuclar/` altında tutarlı |
| 5 | Test + sunum | Örnek koşular, README, sunum özeti | Temiz çalıştırma talimatı ve sonuç dosyaları hazır |

---

## 8. Çıktı Konvansiyonları (mevcuttan devralınır)

- Hızlar **piksel/saniye** (orijinal video koordinatları); m/s yalnızca kalibrasyon verilirse
- dx sağa, dy aşağıya pozitif
- CSV `utf-8-sig` (Excel uyumlu), JSON `allow_nan=False`
- Çıktı videosu sessizdir; eşik birimi piksel/kare'dir
