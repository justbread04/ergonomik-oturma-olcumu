"""Kamera olmadan puanlamayi dener.  Calistir: python test_puanlama.py"""

import numpy as np

from puanlama import KURALLAR, hatalari_bul, puanla, uzaklik_cm, yuzu_olc


def yuz_yap(x=220, y=140, w=200, h=200, goz_farki=0, burun_kaymasi=0):
    """Uydurma bir yuz: kutu, iki goz, burun ve agiz.

    goz_farki basi yana eger, burun_kaymasi burnu agza dogru indirir (bas one egik).
    """
    goz_y, burun_y, agiz_y = y + 80, y + 120 + burun_kaymasi, y + 150
    return np.array([
        x, y, w, h,
        x + 60, goz_y, x + 140, goz_y + goz_farki,   # gozler
        x + 100, burun_y,                            # burun ucu
        x + 70, agiz_y, x + 130, agiz_y,             # agiz koseleri
        0.99,
    ], dtype=np.float32)


referans = yuzu_olc(yuz_yap())


def dene(**degisiklik):
    return puanla(hatalari_bul(yuzu_olc(yuz_yap(**degisiklik)), referans))


assert sum(kural[3] for kural in KURALLAR.values()) == 100
assert sum(KURALLAR[ad][3] for ad in ("yaklasma", "one_egilme", "egim")) == 75  # boyun agirlikli
assert dene()[0] == 100                          # ayni durus: tam puan
assert dene(x=225, y=145)[0] == 100              # kucuk kipirdama: ceza yok
assert dene(y=40)[0] == 100                      # daha dik oturmak: ceza yok
assert dene(burun_kaymasi=-10)[0] == 100         # basi kaldirmak: ceza yok

for beklenen, degisiklik in {
    "yaklasma": dict(x=180, y=100, w=280, h=280),
    "one_egilme": dict(burun_kaymasi=12),
    "egim": dict(goz_farki=30),
    "cokme": dict(y=220),
    "kayma": dict(x=350),
}.items():
    puan, kesintiler = dene(**degisiklik)
    assert puan < 100
    assert max(kesintiler, key=kesintiler.get) == beklenen
    print(f"{beklenen:10s} -> puan {puan:.0f}")

# Kameraya yaklasmak boyun egimi olarak sayilmamali.
_, kesintiler = dene(x=180, y=100, w=280, h=280)
assert kesintiler["one_egilme"] == 0

# Basi yana egmek (tum yuzun donmesi) one egilme olarak sayilmamali.
yuz = yuz_yap()
merkez = np.array([320.0, 240.0])
aci = np.radians(20)
donme = np.array([[np.cos(aci), -np.sin(aci)], [np.sin(aci), np.cos(aci)]])
for i in range(4, 14, 2):
    yuz[i:i + 2] = donme @ (yuz[i:i + 2] - merkez) + merkez
_, kesintiler = puanla(hatalari_bul(yuzu_olc(yuz), referans))
assert kesintiler["egim"] > 0
assert kesintiler["one_egilme"] < 1e-6

en_kotu, _ = dene(x=900, y=900, w=600, h=600, goz_farki=60, burun_kaymasi=25)
assert abs(en_kotu) < 1e-9                       # puan 0'in altina inmez

# 640 piksellik goruntude gozler 80 piksel arayken yaklasik 44 cm.
assert 40 < uzaklik_cm(yuz_yap(), 640) < 48
print("Tum testler gecti.")
