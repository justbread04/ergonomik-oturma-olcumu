"""Yuz bilgisinden durus puani hesaplar. Kamera ile ilgili hicbir sey burada yok."""

import math

import numpy as np

# Her hata icin: (ekran etiketi, tolerans, en kotu deger, en fazla kac puan gider, uyari)
# Tolerans altindaysa puan gitmez, en kotu degerde puanin tamami gider.
# Agirliklarin toplami 100'dur. Boyunla ilgili ilk uc kural 75 puan tutar.
# Sinirlar 21 Aralik'taki rehberli test (durus_testi.py) sonuclarina gore ayarlandi:
# dik otururken olcumlerin ne kadar oynadigina ve her durusta ne kadar degistigine bakildi.
KURALLAR = {
    "yaklasma": ("Ekrana mesafe", 0.10, 0.45, 35, "Ekrana cok yakinsin, geri cekil"),
    "one_egilme": ("Boyun one egik", 0.035, 0.10, 25, "Boynunu one egme, basini kaldir"),
    "egim": ("Boyun yana egik", 4.0, 15.0, 15, "Boynun yana egik, basini dikle"),
    "cokme": ("Cokme", 0.10, 0.50, 15, "Dik otur, asagi cokmussun"),
    "kayma": ("Yana kayma", 0.30, 0.90, 10, "Yana kaymissin, ortala"),
}

# Ekrana uzakligi cm olarak tahmin etmek icin. Yaklasik degerler, kesin olcum degil.
GOZLER_ARASI_CM = 6.3       # yetiskinlerde ortalama goz bebekleri arasi mesafe
KAMERA_YATAY_ACI = 60.0     # laptop kameralarinin tipik yatay gorus acisi (derece)


def yuzu_olc(yuz):
    """YuNet'in bir yuz icin verdigi 15 sayidan 5 olcum cikarir.

    yuz[0:4]   -> kutu (x, y, genislik, yukseklik)
    yuz[4:8]   -> iki gozun x, y konumu
    yuz[8:10]  -> burun ucu
    yuz[10:14] -> iki agiz kosesi
    """
    x, y, w, h = yuz[0:4]
    goz1_x, goz1_y, goz2_x, goz2_y = yuz[4:8]
    goz_orta = np.array([(goz1_x + goz2_x) / 2, (goz1_y + goz2_y) / 2])
    agiz_orta = np.array([(yuz[10] + yuz[12]) / 2, (yuz[11] + yuz[13]) / 2])
    burun = np.array([yuz[8], yuz[9]])
    # Bas one egildikce burun ucu, goz ile agiz arasinda agza dogru kayar.
    # Burnun konumunu goz-agiz cizgisi boyunca olcuyoruz (izdusum). Boylece:
    # - kameraya yaklasmak orani degistirmez (oran olcekten bagimsiz),
    # - basi yana egmek de degistirmez (cizgi basla birlikte doner).
    eksen = agiz_orta - goz_orta
    burun_orani = float(np.dot(burun - goz_orta, eksen) / max(np.dot(eksen, eksen), 1e-6))
    return np.array([
        x + w / 2,                      # yuz merkezi, yatay
        y + h / 2,                      # yuz merkezi, dikey (asagi indikce artar)
        math.sqrt(w * h),               # yuz boyutu (yaklastikca artar)
        math.degrees(math.atan2(goz2_y - goz1_y, goz2_x - goz1_x)),  # goz cizgisi acisi
        burun_orani,                    # basin one-arkaya egimi
    ], dtype=float)


def uzaklik_cm(yuz, goruntu_genisligi):
    """Iki goz arasindaki piksel mesafesinden ekrana yaklasik uzakligi hesaplar.

    Igne deligi kamera modeli: uzaklik = odak uzakligi * gercek boyut / piksel boyutu
    """
    goz_px = math.hypot(yuz[6] - yuz[4], yuz[7] - yuz[5])
    odak_px = (goruntu_genisligi / 2) / math.tan(math.radians(KAMERA_YATAY_ACI / 2))
    return odak_px * GOZLER_ARASI_CM / max(goz_px, 1e-6)


def hatalari_bul(olcum, referans):
    """Su anki olcumu, kalibrasyondaki dogru durusla karsilastirir."""
    x, y, boyut, aci, burun = olcum
    ref_x, ref_y, ref_boyut, ref_aci, ref_burun = referans
    # Piksel farkini yuz boyutuna boluyoruz: kamera cozunurlugu sonucu etkilemesin.
    return {
        "yaklasma": max(0.0, boyut / ref_boyut - 1),
        "one_egilme": max(0.0, burun - ref_burun),
        "egim": abs(aci - ref_aci),
        "cokme": max(0.0, (y - ref_y) / ref_boyut),
        "kayma": abs(x - ref_x) / ref_boyut,
    }


def puanla(hatalar):
    """100'den baslar, her hata icin puan duser. (puan, kesintiler) dondurur."""
    kesintiler = {}
    for ad, (_, tolerans, en_kotu, agirlik, _) in KURALLAR.items():
        oran = (hatalar[ad] - tolerans) / (en_kotu - tolerans)
        oran = min(1.0, max(0.0, oran))  # 0 ile 1 arasinda tut
        kesintiler[ad] = oran * agirlik
    return 100 - sum(kesintiler.values()), kesintiler
