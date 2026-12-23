"""Yüzün konumundan duruş puanını hesaplar.

Sıra: yuzu_olc -> hatalari_bul -> puanla
"""

import math

import numpy as np

from .ayarlar import GOZLER_ARASI_CM, KAMERA_YATAY_ACI, KURALLAR, UZAKLIK_DUZELTMESI

# yuzu_olc'un döndürdüğü 5 sayının adları
OLCUM_ADLARI = ["merkez_x", "merkez_y", "yuz_boyutu", "goz_acisi", "burun_orani"]


def yuzu_olc(yuz):
    """Yüzden 5 ölçüm çıkarır (sırası OLCUM_ADLARI'ndaki gibi)."""
    goz_farki = yuz.goz2 - yuz.goz1

    # Baş öne eğildikçe burun ucu, göz ile ağız arasında ağza doğru kayar.
    # Burnun yerini göz-ağız çizgisi boyunca ölçüyoruz (izdüşüm). Bu oran, kameraya
    # yaklaşınca da baş yana eğilince de değişmez.
    eksen = yuz.agiz_ortasi - yuz.goz_ortasi
    burun_orani = np.dot(yuz.burun - yuz.goz_ortasi, eksen) / max(np.dot(eksen, eksen), 1e-6)

    return np.array([
        yuz.x + yuz.w / 2,          # merkez_x
        yuz.y + yuz.h / 2,          # merkez_y: yüz aşağı indikçe artar
        math.sqrt(yuz.w * yuz.h),   # yuz_boyutu: ekrana yaklaştıkça artar
        math.degrees(math.atan2(goz_farki[1], goz_farki[0])),  # goz_acisi
        burun_orani,
    ])


def hatalari_bul(olcum, referans):
    """Şu anki ölçümü kalibrasyondaki doğru duruşla karşılaştırır."""
    x, y, boyut, aci, burun = olcum
    ref_x, ref_y, ref_boyut, ref_aci, ref_burun = referans
    # Piksel farkları yüz boyutuna bölünür; böylece kamera çözünürlüğü sonucu etkilemez.
    return {
        "yaklasma": max(0.0, boyut / ref_boyut - 1),
        "one_egilme": max(0.0, burun - ref_burun),
        "egim": abs(aci - ref_aci),
        "cokme": max(0.0, (y - ref_y) / ref_boyut),
        "kayma": abs(x - ref_x) / ref_boyut,
    }


def puanla(hatalar):
    """100'den başlar, her hata için puan düşer. (puan, kesintiler) döndürür."""
    kesintiler = {}
    for ad, kural in KURALLAR.items():
        oran = (hatalar[ad] - kural.tolerans) / (kural.en_kotu - kural.tolerans)
        kesintiler[ad] = min(1.0, max(0.0, oran)) * kural.en_fazla
    return 100 - sum(kesintiler.values()), kesintiler


def uzaklik_cm(yuz, goruntu_genisligi):
    """Ekrana yaklaşık uzaklık. İğne deliği kamera modeli:

    uzaklık = odak uzaklığı * gerçek boyut / görüntüdeki boyut

    Sonuca, cetvelle bulunan UZAKLIK_DUZELTMESI eklenir.
    """
    goz_piksel = math.dist(yuz.goz1, yuz.goz2)
    odak_piksel = (goruntu_genisligi / 2) / math.tan(math.radians(KAMERA_YATAY_ACI / 2))
    return odak_piksel * GOZLER_ARASI_CM / max(goz_piksel, 1e-6) + UZAKLIK_DUZELTMESI
