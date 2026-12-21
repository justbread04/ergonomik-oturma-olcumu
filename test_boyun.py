"""Boyun olcumunu uydurma bir goruntuyle dener.  Calistir: python test_boyun.py"""

import cv2
import numpy as np

from boyun import boyun_olc

TEN = (120, 160, 210)       # BGR, acik ten rengi
ARKA_PLAN = (200, 120, 60)  # mavi duvar
TISORT = (60, 140, 60)      # yesil tisort

# Yuz kutusu: x=220, y=100, 200x200 -> cene y=300
YUZ = np.array([220, 100, 200, 200,
                280, 170, 360, 170,          # gozler
                320, 210,                    # burun
                290, 250, 350, 250,          # agiz koseleri
                0.99], dtype=np.float32)


def sahne(boyun_boyu, golge=False):
    kare = np.full((480, 640, 3), ARKA_PLAN, np.uint8)
    cv2.rectangle(kare, (0, 300 + boyun_boyu), (639, 479), TISORT, -1)
    if boyun_boyu > 0:
        cv2.rectangle(kare, (275, 280), (365, 300 + boyun_boyu), TEN, -1)
    cv2.ellipse(kare, (320, 200), (100, 100), 0, 0, 360, TEN, -1)
    if golge:  # cenenin hemen alti daha karanlik: renk ayni, parlaklik dusuk
        kare[300:310, 275:366] = (kare[300:310, 275:366] * 0.6).astype(np.uint8)
    return kare


def uzunluk(kare):
    sonuc = boyun_olc(kare, YUZ)
    assert sonuc is not None
    return sonuc["alt"] - sonuc["ust"]


assert abs(uzunluk(sahne(80)) - 80) <= 6, uzunluk(sahne(80))        # normal boyun
assert abs(uzunluk(sahne(80, golge=True)) - 80) <= 6                # cene golgesi atlanir
assert abs(uzunluk(sahne(35)) - 35) <= 6                             # one uzatilmis boyun
assert uzunluk(sahne(0)) <= 6                                        # boyun gorunmuyor (balikci yaka)
assert boyun_olc(sahne(80), YUZ)["oran"] > boyun_olc(sahne(35), YUZ)["oran"]

# Ayni sahnenin 1,2 kat buyutulmusu (kameraya yaklasmak): oran degismemeli.
buyuk = cv2.resize(sahne(80), None, fx=1.2, fy=1.2)[:480, :640]
yuz_buyuk = YUZ.copy()
yuz_buyuk[:14] *= 1.2
assert abs(boyun_olc(buyuk, yuz_buyuk)["oran"] - boyun_olc(sahne(80), YUZ)["oran"]) < 0.05

print("Boyun testleri gecti.")
