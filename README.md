# Ergonomik Oturma Ölçümü

Bilgisayar başındaki oturuşu laptop kamerasıyla izleyip 100 üzerinden anlık puanlayan bir görüntü işleme projesi. Python ve OpenCV ile yazıldı.

## Dosya düzeni

```
main.py                         Programın başladığı yer: ölç, çiz, seslendir döngüsü
Ergonomik_Oturma_Olcumu.bat     Çift tıklayınca programı açar

oturma/                         Programın parçaları
    ayarlar.py                  Bütün ayarlar: puanlar, süreler, renkler, uyarı cümleleri
    yuz.py                      Kamera ve yüz tespiti
    puanlama.py                 Yüzün konumundan puan hesabı
    boyun.py                    Ten rengi segmentasyonuyla boyun ölçümü
    takip.py                    Kalibrasyon, titreme azaltma, uyarı kararı
    ekran.py                    Pencere, panel ve yazılar
    ses.py                      Sesli uyarılar

araclar/                        Ara sıra çalıştırılan yardımcılar
    durus_testi.py              Rehberli duruş testi

testler/                        Birim testleri (kamera gerekmez)
model/                          YuNet yüz modeli ve lisansı
sesler/                         Uyarı cümlelerinin ses kayıtları (WAV)
```

Kodu okumaya `main.py` ile başla; her adımda hangi dosyanın kullanıldığı en üstte yazıyor.

## Nasıl çalışır?

1. OpenCV'nin yüz dedektörü (YuNet) yüzü, gözleri, burnu ve ağız köşelerini bulur.
2. Kullanıcı dik oturup kalibrasyon yapar. Bu duruş referans alınır.
3. Her karede yüzün konumu referansla karşılaştırılır ve puan düşülür.
4. Duruş 3 saniye bozuk kalırsa ekranda uyarı çıkar.

Puanlama boyun ağırlıklıdır: 100 puanın 75'i boyunla ilgili ölçümlerden gelir.

| Hata | Ölçüm | En fazla kesinti |
|---|---|---|
| Ekrana mesafe | Yüzün büyümesi (ekrana yaklaşma, başı öne uzatma) | 30 |
| Boyun öne eğik | Burun ucunun göz ile ağız arasında aşağı kayması | 30 |
| Boyun yana eğik | Göz çizgisinin açısı | 15 |
| Çökme | Yüzün aşağı inmesi | 15 |
| Yana kayma | Yüzün sağa ya da sola gitmesi | 10 |

### Kaplumbağa boyun uyarısı

Kamera boynu yandan göremez. Ama boyun öne uzatıldığında çene öne ve aşağı gelir, önden bakınca çenenin altında görünen boyun kısalır. `oturma/boyun.py` bunu klasik görüntü işlemeyle ölçer:

1. Yüzün ortasından ten rengi örneği alınır.
2. Görüntü YCrCb renk uzayına çevrilir. Ten kararı ışıktan az etkilenen Cr ve Cb kanallarıyla verilir.
3. Çenenin altındaki şerit eşiklenerek ten maskesi çıkarılır.
4. Maske morfolojik açma ve kapama ile temizlenir.
5. Satır satır aşağı inilerek boynun bittiği yer (yaka) bulunur.
6. Son 15 karenin ortancası alınır ve sonuç yumuşatılır, böylece mavi çizgi titremez.

Boyun uzunluğu yüz yüksekliğine bölünür, böylece yalnızca ekrana yaklaşmak ölçümü değiştirmez. Görünen boyun, kalibrasyondakinin %60'ının altına inip 3 saniye orada kalırsa ekranda ayrı bir uyarı çıkar. Bu uyarı puanı etkilemez.

Test sonucu (görünen boyun, kalibrasyona göre): dik oturma %125-140, hafif uzatma %104, kaplumbağa boyun %29-32.

### Mesafe ve hareketsizlik uyarıları

Bu uyarılar da puanı etkilemez. Sınırları `oturma/ayarlar.py` dosyasındadır.

| Uyarı | Ne zaman çıkar? | Dayanak |
|---|---|---|
| Mesafe | Ekrana uzaklık 3 saniye boyunca 50 cm'den az kalırsa | [OSHA](https://www.osha.gov/etools/computer-workstations/components/monitors): 50-100 cm |
| Hareketsizlik | 15 saniye aynı pozisyonda kalınırsa (deneme süresi, gerçek kullanımda uzatılmalı) | [OSHA](https://www.osha.gov/etools/computer-workstations/positions): pozisyonu sık değiştirmek |

### Sesli uyarılar

Hatalı duruşta kırmızı şerit üstünde beyaz bir uyarı yazısı çıkar ve aynı anda bu cümlenin ses kaydı çalınır:

| Hata | Cümle |
|---|---|
| Ekrana mesafe | Ekrana biraz daldın galiba, şöyle rahatça geriye yaslan istersen. |
| Boyun öne eğik | Başını azıcık kaldıralım mı? Boynun rahatlasın. |
| Boyun yana eğik | Başın hafif yana kaymış, bir düzeltelim mi? |
| Çökme | Sandalyede biraz aşağı kaymışsın, gel şöyle bir toparlanalım. |
| Yana kayma | Biraz kenarda kaldın, ortaya doğru gelsene. |
| Kaplumbağa boyun | Boynun yine öne uzamış, çeneni hafifçe geri alıver. |
| Mesafe | Gözlerin yorulmasın, ekrandan birazcık uzaklaşalım mı? |
| Hareketsizlik | Epeydir hiç kıpırdamadın, şöyle bir esneyelim mi? |

- Bozuk duruş 3 saniye sürmeden uyarı çıkmaz. Yazı ve ses aynı anda başlar. Uyarı ekranda kalırsa cümle 60 saniyede bir tekrar okunur.
- İki uyarı birden varsa sırayla gelirler: ikincinin yazısı, ilk cümle bitince kendi sesiyle birlikte çıkar.
- Cümleler `oturma/ayarlar.py` dosyasındadır. Her cümlenin kaydı `sesler/` klasöründe aynı adla durur (örneğin `yaklasma.wav`), bu yüzden internet ya da kurulu bir Türkçe ses gerekmez. Bir cümleyi değiştirirsen aynı adla yeni bir WAV kaydı da koymalısın.

### Ekrana uzaklık

Ekranda ayrıca ekrana yaklaşık uzaklık cm olarak gösterilir. Bu değer ortalama göz arası mesafe (6,3 cm) ve tipik laptop kamera açısı (60°) varsayılarak hesaplanır, üstüne cetvelle bulunan 7 cm düzeltme eklenir (`UZAKLIK_DUZELTMESI`). Düzeltme bu bilgisayarın kamerasına göredir; kesin bir ölçüm değildir.

## Kurulum

```
pip install -r requirements.txt
```

Yüz modeli `model/face_detection_yunet_2023mar.onnx` depoyla birlikte gelir, ayrıca indirmeye gerek yok. Model [OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) projesinden alınmıştır ve MIT lisanslıdır (`model/YUNET_LICENSE.txt`).

## Kullanım

Windows'ta `Ergonomik_Oturma_Olcumu.bat` dosyasına çift tıklamak yeterli. Ya da terminalden:

```
python main.py
```

- **Boşluk:** kalibrasyon (3 saniye dik ve sabit oturun)
- **M:** ten maskesini göster / gizle
- **S:** sesi aç / kapat
- **Q:** çıkış

Pencere kenarından çekilerek ya da büyüt düğmesiyle büyütülebilir, görüntü de onunla büyür.

## Testler

- `python testler/calistir.py`: Bütün birim testleri. Kamera olmadan, uydurma verilerle çalışır.
- `python araclar/durus_testi.py`: Rehberli duruş testi. Sırayla 13 duruş istenir, ölçümler `olcumler/` klasörüne CSV olarak kaydedilir (görüntü kaydedilmez).
- `python araclar/durus_testi.py boyun`: Yalnızca kaplumbağa boyun testi (7 adım).
- `python -m oturma.ses`: Bütün uyarı cümlelerini sırayla okur (hoparlör denemesi).

## Sınırlar

- Yalnızca yüzü izler. Boyun duruşunu yüzün konumundan ve açısından çıkarır; omuz, sırt ve bel duruşunu doğrudan ölçmez.
- Puan, kişinin kendi kalibrasyonuna göredir. Tıbbi bir ölçüm değildir.
- Kamera açısı ya da oturma yeri değişirse yeniden kalibrasyon gerekir.
- Sesli uyarılar yalnızca Windows'ta çalışır, diğer sistemlerde program sessiz çalışır.
- OpenCV 5 gerekir (Türkçe ekran yazıları için).
- Boyun ölçümü ten rengine dayanır. Ten rengine yakın renkte kıyafet, balıkçı yaka, atkı, sakal ya da boynu örten saç ölçümü bozabilir. Boyun kalibrasyonda görünmezse uyarı kendiliğinden kapanır.
