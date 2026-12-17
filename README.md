# Ergonomik Oturma Ölçümü

Bilgisayar başındaki oturuşu laptop kamerasıyla izleyip 100 üzerinden anlık puanlayan bir görüntü işleme projesi. Python ve OpenCV ile yazıldı.

## Nasıl çalışır?

1. OpenCV'nin yüz dedektörü (YuNet) yüzü ve gözleri bulur.
2. Kullanıcı dik oturup kalibrasyon yapar. Bu duruş referans alınır.
3. Her karede yüzün konumu referansla karşılaştırılır ve puan düşülür.
4. Duruş 3 saniye bozuk kalırsa ekranda uyarı çıkar.

| Hata | Ölçüm | En fazla kesinti |
|---|---|---|
| Çökme | Yüzün aşağı inmesi | 35 |
| Ekrana yaklaşma | Yüzün büyümesi | 35 |
| Yana kayma | Yüzün sağa ya da sola gitmesi | 15 |
| Baş eğikliği | Göz çizgisinin açısı | 15 |

## Kurulum

```
pip install -r requirements.txt
```

Yüz modeli `face_detection_yunet_2023mar.onnx` depoyla birlikte gelir, ayrıca indirmeye gerek yok. Model [OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) projesinden alınmıştır ve MIT lisanslıdır (`YUNET_LICENSE.txt`).

## Kullanım

```
python main.py
```

- **Boşluk:** kalibrasyon (3 saniye dik ve sabit oturun)
- **Q:** çıkış

Puanlamayı kamera olmadan denemek için: `python test_puanlama.py`

## Sınırlar

- Yalnızca yüzü izler. Omuz, sırt ve bel duruşunu doğrudan ölçmez.
- Puan, kişinin kendi kalibrasyonuna göredir. Tıbbi bir ölçüm değildir.
- Kamera açısı ya da oturma yeri değişirse yeniden kalibrasyon gerekir.
