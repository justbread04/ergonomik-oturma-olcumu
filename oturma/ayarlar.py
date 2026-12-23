"""Programın bütün ayarları. Bir sayıyı ya da cümleyi değiştirmek için sadece buraya bak."""

from pathlib import Path
from typing import NamedTuple

# --- Dosya yolları ---------------------------------------------------------------

PROJE = Path(__file__).resolve().parent.parent
MODEL = PROJE / "model" / "face_detection_yunet_2023mar.onnx"
SES_KLASORU = PROJE / "sesler"
OLCUM_KLASORU = PROJE / "olcumler"

# --- Puanlama --------------------------------------------------------------------


class Kural(NamedTuple):
    etiket: str      # ekranda görünen ad
    tolerans: float  # hata bundan küçükse puan düşmez
    en_kotu: float   # hata bu değere ulaşınca puanın tamamı düşer
    en_fazla: int    # bu hatanın düşürebileceği en fazla puan


# "en_fazla" değerlerinin toplamı 100'dür. İlk üç kural boyunla ilgilidir (75 puan).
# Sınırlar 21 Aralık'taki rehberli duruş testine göre ayarlandı.
KURALLAR = {
    "yaklasma":   Kural("Ekrana mesafe",   0.10,  0.45, 30),
    "one_egilme": Kural("Boyun öne eğik",  0.035, 0.10, 30),
    "egim":       Kural("Boyun yana eğik", 4.0,   15.0, 15),
    "cokme":      Kural("Çökme",           0.10,  0.50, 15),
    "kayma":      Kural("Yana kayma",      0.30,  0.90, 10),
}

# --- Uyarılar --------------------------------------------------------------------

# Ekranda yazan ve sesli okunan cümleler. Her cümlenin kaydı sesler/<ad>.wav dosyasıdır.
# Bir cümleyi değiştirirsen aynı adla yeni bir WAV kaydı da koy.
METINLER = {
    "yaklasma": "Ekrana biraz daldın galiba, şöyle rahatça geriye yaslan istersen.",
    "one_egilme": "Başını azıcık kaldıralım mı? Boynun rahatlasın.",
    "egim": "Başın hafif yana kaymış, bir düzeltelim mi?",
    "cokme": "Sandalyede biraz aşağı kaymışsın, gel şöyle bir toparlanalım.",
    "kayma": "Biraz kenarda kaldın, ortaya doğru gelsene.",
    "boyun_uzatma": "Boynun yine öne uzamış, çeneni hafifçe geri alıver.",
    "mesafe": "Gözlerin yorulmasın, ekrandan birazcık uzaklaşalım mı?",
    "hareketsiz": "Epeydir hiç kıpırdamadın, şöyle bir esneyelim mi?",
}

UYARI_PUANI = 80         # puan bunun altına inerse duruş bozuk sayılır
UYARI_GECIKMESI = 3.0    # duruş bu kadar saniye bozuk kalırsa uyarı çıkar

# Görünen boyun, kalibrasyondakinin bu yüzdesinin altına inerse "kaplumbağa boyun" uyarısı.
# 21 Aralık testi: dik oturma %125-140, hafif uzatma %104, kaplumbağa boyun %29-32.
BOYUN_UYARI_YUZDESI = 60

EN_AZ_UZAKLIK_CM = 50     # OSHA önerisi: göz ile ekran arası 50-100 cm

# Bu kadar saniye aynı pozisyonda kalınca uyarı çıkar. 15 saniye DENEME içindir;
# gerçek kullanımda örneğin 20 * 60 (20 dakika) yapılabilir.
HAREKETSIZLIK_SURESI = 15.0
# Yüz bu kadar yer değiştirir / büyür (yüz boyutuna oran) ya da dönerse (derece) hareket sayılır.
# 21 Aralık testinde dik otururken en fazla %8 ve 4-5 derece oynama görüldü.
HAREKET_ORANI = 0.12
HAREKET_ACISI = 7.0

SES_TEKRAR_SURESI = 60.0  # ekranda kalan uyarı kaç saniyede bir tekrar okunur

# --- Kalibrasyon ve ölçüm --------------------------------------------------------

KALIBRASYON_SURESI = 3.0  # saniye
EN_AZ_ORNEK = 10          # kalibrasyon için yüzün görünmesi gereken en az kare sayısı
EN_KISA_BOYUN = 0.05      # kalibrasyonda boyun bundan kısaysa "görünmüyor" sayılır
YUMUSATMA = 0.2           # 0-1 arası: küçükse puan daha sakin, büyükse daha hızlı değişir

# Ekrana uzaklık (cm) tahmini için ortalama değerler; sonuç yaklaşıktır.
GOZLER_ARASI_CM = 6.3     # yetişkinlerde iki göz bebeği arası
KAMERA_YATAY_ACI = 60.0   # laptop kameralarının tipik görüş açısı (derece)
UZAKLIK_DUZELTMESI = 7.0  # cm. Cetvelle ölçünce program 7 cm eksik gösterdi, fark burada eklenir

# --- Görünüm ---------------------------------------------------------------------

PENCERE = "Ergonomik Oturma Olcumu"

# OpenCV renkleri mavi, yeşil, kırmızı (BGR) sırasıyla yazılır.
BEYAZ = (255, 255, 255)
YESIL = (120, 230, 120)
SARI = (90, 220, 255)
KIRMIZI = (120, 120, 255)     # açık kırmızı: koyu panelin üstünde yazı rengi
UYARI_ZEMINI = (30, 30, 180)  # koyu kırmızı: beyaz uyarı yazısının arkası
CAMGOBEGI = (255, 220, 90)
