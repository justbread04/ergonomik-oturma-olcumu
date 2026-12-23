"""Boyun ölçümü testleri: çizilmiş bir yüz ve boyunla, doğru uzunluk bilinirken ölçülür."""

import cv2
import numpy as np

from oturma.boyun import BoyunOlcer
from oturma.yuz import Yuz

TEN, MAVI_DUVAR, YESIL_TISORT = (120, 160, 210), (200, 120, 60), (60, 140, 60)  # BGR

# Kutu (x, y, genişlik, yükseklik), gözler, burun, ağız köşeleri. Çene y=300'de.
YUZ_SAYILARI = np.array([220, 100, 200, 200, 280, 170, 360, 170, 320, 210, 290, 250, 350, 250], float)


def sahne(boyun_boyu, golge=False):
    kare = np.full((480, 640, 3), MAVI_DUVAR, np.uint8)
    cv2.rectangle(kare, (0, 300 + boyun_boyu), (639, 479), YESIL_TISORT, -1)
    if boyun_boyu > 0:
        cv2.rectangle(kare, (275, 280), (365, 300 + boyun_boyu), TEN, -1)
    cv2.ellipse(kare, (320, 200), (100, 100), 0, 0, 360, TEN, -1)
    if golge:  # çenenin altı daha karanlık: renk aynı, parlaklık düşük
        kare[300:310, 275:366] = (kare[300:310, 275:366] * 0.6).astype(np.uint8)
    return kare


def olc(kare, olcek=1.0):
    return BoyunOlcer().olc(kare, Yuz.sayilardan(YUZ_SAYILARI * olcek))


def uzunluk(kare):
    boyun = olc(kare)
    return boyun.alt - boyun.ust


def test_uzunluk_dogru():
    assert abs(uzunluk(sahne(80)) - 80) <= 6
    assert abs(uzunluk(sahne(35)) - 35) <= 6


def test_boyun_gorunmuyorsa_sifira_yakin():
    assert uzunluk(sahne(0)) <= 6


def test_cene_golgesi_atlanir():
    assert abs(uzunluk(sahne(80, golge=True)) - 80) <= 6


def test_ekrana_yaklasmak_orani_degistirmez():
    buyuk = cv2.resize(sahne(80), None, fx=1.2, fy=1.2)[:480, :640]
    assert abs(olc(buyuk, 1.2).oran - olc(sahne(80)).oran) < 0.05


def test_tek_hatali_kare_cizgiyi_oynatmaz():
    olcer, yuz = BoyunOlcer(), Yuz.sayilardan(YUZ_SAYILARI)
    boylar = [olcer.olc(sahne(20 if i == 20 else 80), yuz).oran for i in range(40)]
    assert max(boylar) - min(boylar) < 0.01


def test_gercek_kisalma_bir_saniyede_yakalanir():
    olcer, yuz = BoyunOlcer(), Yuz.sayilardan(YUZ_SAYILARI)
    for _ in range(30):
        olcer.olc(sahne(80), yuz)
    for _ in range(30):
        boyun = olcer.olc(sahne(20), yuz)
    assert abs(boyun.oran - 20 / 200) < 0.05
