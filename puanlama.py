"""Yuz bilgisinden durus puani hesaplar. Kamera ile ilgili hicbir sey burada yok."""

import math

import numpy as np

# Her hata icin: (tolerans, en kotu deger, en fazla kac puan gider, uyari)
# Tolerans altindaysa puan gitmez, en kotu degerde puanin tamami gider.
# Agirliklarin toplami 100'dur. Denedikce bu sayilari degistirebilirsin.
KURALLAR = {
    "cokme": (0.10, 0.60, 35, "Dik otur, asagi cokmussun"),
    "yaklasma": (0.08, 0.45, 35, "Ekrana cok yakinsin"),
    "kayma": (0.20, 0.90, 15, "Yana kaymissin, ortala"),
    "egim": (5.0, 25.0, 15, "Basin yana egik"),
}


def yuzu_olc(yuz):
    """YuNet'in bir yuz icin verdigi 15 sayidan 4 olcum cikarir.

    yuz[0:4] -> kutu (x, y, genislik, yukseklik)
    yuz[4:8] -> goruntunun solundaki ve sagindaki gozun x, y konumu
    """
    x, y, w, h = yuz[0:4]
    goz1_x, goz1_y, goz2_x, goz2_y = yuz[4:8]
    return np.array([
        x + w / 2,                      # yuz merkezi, yatay
        y + h / 2,                      # yuz merkezi, dikey (asagi indikce artar)
        math.sqrt(w * h),               # yuz boyutu (yaklastikca artar)
        math.degrees(math.atan2(goz2_y - goz1_y, goz2_x - goz1_x)),  # goz cizgisi acisi
    ], dtype=float)


def hatalari_bul(olcum, referans):
    """Su anki olcumu, kalibrasyondaki dogru durusla karsilastirir."""
    x, y, boyut, aci = olcum
    ref_x, ref_y, ref_boyut, ref_aci = referans
    # Piksel farkini yuz boyutuna boluyoruz: kamera cozunurlugu sonucu etkilemesin.
    return {
        "cokme": max(0.0, (y - ref_y) / ref_boyut),
        "yaklasma": max(0.0, boyut / ref_boyut - 1),
        "kayma": abs(x - ref_x) / ref_boyut,
        "egim": abs(aci - ref_aci),
    }


def puanla(hatalar):
    """100'den baslar, her hata icin puan duser. (puan, kesintiler) dondurur."""
    kesintiler = {}
    for ad, (tolerans, en_kotu, agirlik, _) in KURALLAR.items():
        oran = (hatalar[ad] - tolerans) / (en_kotu - tolerans)
        oran = min(1.0, max(0.0, oran))  # 0 ile 1 arasinda tut
        kesintiler[ad] = oran * agirlik
    return 100 - sum(kesintiler.values()), kesintiler
