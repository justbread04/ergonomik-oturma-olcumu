"""Kamera olmadan puanlamayi dener.  Calistir: python test_puanlama.py"""

import numpy as np

from puanlama import KURALLAR, hatalari_bul, puanla, yuzu_olc


def yuz_yap(x=220, y=140, w=200, h=200, goz_farki=0):
    """Uydurma bir yuz: kutu + iki goz. goz_farki basi yana eger."""
    goz_y = y + 80
    return np.array([x, y, w, h, x + 60, goz_y, x + 140, goz_y + goz_farki] + [0] * 7, dtype=np.float32)


referans = yuzu_olc(yuz_yap())


def dene(**degisiklik):
    return puanla(hatalari_bul(yuzu_olc(yuz_yap(**degisiklik)), referans))


assert sum(kural[2] for kural in KURALLAR.values()) == 100
assert dene()[0] == 100                          # ayni durus: tam puan
assert dene(x=225, y=145)[0] == 100              # kucuk kipirdama: ceza yok
assert dene(y=40)[0] == 100                      # daha dik oturmak: ceza yok

for beklenen, degisiklik in {
    "cokme": dict(y=220),
    "yaklasma": dict(x=180, y=100, w=280, h=280),
    "kayma": dict(x=350),
    "egim": dict(goz_farki=30),
}.items():
    puan, kesintiler = dene(**degisiklik)
    assert puan < 100
    assert max(kesintiler, key=kesintiler.get) == beklenen
    print(f"{beklenen:9s} -> puan {puan:.0f}")

en_kotu, _ = dene(x=900, y=900, w=600, h=600, goz_farki=200)
assert abs(en_kotu) < 1e-9                       # puan 0'in altina inmez
print("Tum testler gecti.")
