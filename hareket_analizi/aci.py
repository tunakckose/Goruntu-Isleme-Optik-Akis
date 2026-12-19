"""Sabit kamerada parkur ekseni ve eşit aralıklı üç koniyle perspektif hesabı."""


def parkur_acisi(noktalar, secim):
    ilk, son = noktalar[0], noktalar[-1]
    dx, dy = abs(son[0]-ilk[0]), abs(son[1]-ilk[1])
    if dx == dy == 0:
        raise ValueError("Parkurun iki ucu aynı noktada. Koni tabanlarını kontrol edin.")
    if secim == "otomatik":
        if dy <= .25*dx:
            return "yan"
        return "capraz" if dx >= dy else "yaklasan"
    if secim == "yan" and dy > .35*dx:
        raise ValueError("Koniler görüntüde farklı derinliklerde. Otomatik algıla seçeneğini kullanın "
                         "veya yandan çekim için kamerayı parkurun ortasına, koşu hattına dik yerleştirin.")
    if secim != "yan" and dy < max(30, .12*dx):
        raise ValueError("Konilerin düşey ayrımı yetersiz. Yandan seçeneğini deneyin veya koni tabanlarını kontrol edin.")
    if secim == "capraz" and dx < .2*dy:
        raise ValueError("Koniler neredeyse dikey dizili. Otomatik algıla seçeneğini deneyin.")
    return secim


def parkur_konumu(x, hizalar):
    """Tek boyutlu projektif dönüşüm. Eşit aralıklı konileri 0, 1, 2'ye taşır."""
    a, b, c = hizalar
    t = (x-a)/(c-a)
    m = (b-a)/(c-a)
    if not 0 < m < 1:
        raise ValueError("Orta koni diğer iki koninin arasında olmalı.")
    # Parkur dışında ufuk çizgisindeki tekilliğe yaklaşmadan teğetle devam et.
    if t < 0:
        return 2*t*(1-m)/m
    if t > 1:
        return 2+2*(t-1)*m/(1-m)
    return 2*t*(1-m)/(m+t*(1-2*m))
