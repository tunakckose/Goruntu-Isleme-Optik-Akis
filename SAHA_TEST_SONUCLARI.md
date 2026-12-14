# Dört saha videosu - entegrasyon testi sonuçları

## Sonuç

Dört video mevcut spor modunda sonuna kadar işlendi. Bu sonuç, dosya üretiminin teknik doğrulamasıdır; sporcuya özel yön/hız doğruluğu veya standart saha testi geçerliliği değildir.

| Kayıt | Kaynak kare | İşlenen kare çifti | Teknik durum |
|---|---:|---:|---|
| 10 metre sprint | 160 | 159 | Geçti |
| 505 dönüş kaydı | 237 | 236 | Geçti |
| Metre tabanlı mekik uyarlaması | 389 | 388 | Geçti |
| Koni taşımalı Spider uyarlaması | 480 | 479 | Geçti |

Toplam 1262 kare çifti, iki yöntem ve video başına dört çıktı (toplam 16 çıktı) doğrulandı.

## Kontroller

- CSV, JSON ve çıktı videosunun kare sayıları aynı; kaynakta ilk kare referans olduğu için çıktı bir kare eksik.
- Kare ve zaman sırası, sonlu hız alanları, geçerli ölçüm sayıları, çıktı FPS/boyutları ve PNG okunabilirliği kontrol edildi.
- Bilinen 2 piksel sağa / 1 piksel yukarı kaydırma ve hareketsiz görüntü kontrolleri iki yöntemle geçti.
- Raporlanan ölçüm üretim oranı takip doğruluğu veya sporcu algılama başarısı değildir.

## Görsel incelemede bulunan sınırlamalar

- Spor modunda geniş, sabit bir ROI kullanılıyor. Sprintin 2,5-2,9 saniye civarında hareket okları koşucuda görünse de medyan tüm alandan hesaplandığı için ekranda belirgin hareket yok etiketi çıkabiliyor.
- Arka planın büyük kısmı hareketsiz; kamera hareketi ve havuz görüntüsü de ölçümü etkiliyor. Sporcuyu izleyen dar bir alan/maske henüz yok.
- Güvenlik modu aynı sprintte 262 hareket bölgesi/ID üretti. Bu ID’ler 262 kişi anlamına gelmez; bu varsayılanlarla tek sporcu kimliği takibi için uygun değil.
- Bu testte otomatik 5/10 metre süreleri, gerçek m/s veya ivme hesaplanmadı.

## Düzeltilen hata

Güvenlik modunda geçmişte kapanmış tüm ID’ler her karede yeniden KAYBOLDU olayı üretiyordu. Yalnız o karede yeni kapanan ID’ler loglanacak şekilde düzeltildi.

Aynı gerçek sprint kaydında olay satırı sayısı 6739’dan 368’e indi; tekrar eden olay/ID çifti kalmadı. Hareket bölgesi sayısı değişmedi (262). Sentetik kaybolma videosuyla regresyon testi de geçti.

## Eklenen dosyalar ve kullanım

`saha_testleri.json` dört videonun adlarını, ROI önayarını ve test uyarlamalarını tanımlar. `saha_testlerini_calistir.py` mevcut spor modunu çağırır ve çıktılarını doğrular. Kurulum/komutlar `SAHA_TESTLERI.md` içindedir.

Kişisel videolar ve yeni test çıktıları yerel kalacak şekilde Git dışında bırakıldı. Değişiklikler uzak depoya gönderilmedi.

## Sonraki öncelik

Koşucuya özel hareketli ROI/maske ve kamera hareketi telafisi; ardından yer düzlemi/geçiş çizgilerinin tanımı ve manuel referanslara göre süre doğrulaması.

## Test ortamı

{"python": "3.12.16", "opencv": "5.1.0", "numpy": "2.3.5", "matplotlib": "3.10.8"}
