"""Kamerayı açar ve görüntüdeki yüzü bulur (OpenCV'nin YuNet yüz dedektörü)."""

import sys
from dataclasses import dataclass

import cv2
import numpy as np

from .ayarlar import MODEL


@dataclass
class Yuz:
    """Bulunan yüz: çevresindeki kutu ve 5 nokta. Her nokta [x, y] piksel konumudur."""

    x: float  # kutunun sol üst köşesi
    y: float
    w: float  # kutunun genişliği ve yüksekliği
    h: float
    goz1: np.ndarray  # görüntünün solundaki göz
    goz2: np.ndarray  # görüntünün sağındaki göz
    burun: np.ndarray
    agiz1: np.ndarray  # ağız köşeleri
    agiz2: np.ndarray

    @classmethod
    def sayilardan(cls, sayilar):
        """YuNet'in verdiği sayı dizisini okunur hale getirir: 4 kutu + 5 nokta x 2."""
        d = np.asarray(sayilar, dtype=float)
        return cls(*d[:4], *d[4:14].reshape(5, 2))

    def sayilar(self):
        return np.concatenate([[self.x, self.y, self.w, self.h], self.goz1, self.goz2,
                               self.burun, self.agiz1, self.agiz2])

    @property
    def goz_ortasi(self):
        return (self.goz1 + self.goz2) / 2

    @property
    def agiz_ortasi(self):
        return (self.agiz1 + self.agiz2) / 2


class YuzBulucu:
    def __init__(self, genislik, yukseklik):
        if not MODEL.exists():
            sys.exit(f"Yüz modeli bulunamadı: {MODEL}")
        # OpenCV 5 modeli yüklerken zararsız bir uyarı basıyor; sadece gerçek hatalar görünsün.
        cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
        en_az_guven = 0.8
        self.dedektor = cv2.FaceDetectorYN.create(str(MODEL), "", (genislik, yukseklik), en_az_guven)

    def bul(self, kare):
        """Kameraya en yakın (en büyük) yüzü döndürür, yüz yoksa None."""
        _, yuzler = self.dedektor.detect(kare)
        if yuzler is None or len(yuzler) == 0:
            return None
        return Yuz.sayilardan(max(yuzler, key=lambda yuz: yuz[2] * yuz[3]))


def kamera_ac():
    """Kamerayı açar. (kamera, genişlik, yükseklik) döndürür."""
    print("Kamera açılıyor, birkaç saniye sürebilir...")
    kamera = cv2.VideoCapture(0)
    tamam, kare = kamera.read()
    if not tamam:
        kamera.release()
        sys.exit("Kamera açılamadı. Kamerayı kullanan başka bir program açık mı?")
    yukseklik, genislik = kare.shape[:2]
    return kamera, genislik, yukseklik


def kare_oku(kamera):
    """Sıradaki kareyi ayna görüntüsü olarak döndürür, görüntü gelmezse None."""
    tamam, kare = kamera.read()
    return cv2.flip(kare, 1) if tamam else None
