"""Takip testleri: kalibrasyon, uyarı gecikmesi ve puandan bağımsız uyarılar."""

from types import SimpleNamespace

from oturma.ayarlar import HAREKETSIZLIK_SURESI
from oturma.takip import DurusTakibi
from test_puanlama import yuz_yap

KARE_ARASI = 0.05  # saniye
BASLA = 3.15        # kalibrasyondan hemen sonraki kare
GENISLIK = 1000     # bu genişlikte test yüzünün uzaklığı yaklaşık 75 cm çıkar
DIK, YAKIN = yuz_yap(), yuz_yap(x=150, y=70, boyut=340)


def oynat(takip, basi, sure, yuz, boyun_orani=0.6):
    """Aynı duruşu bir süre oynatır, son karenin sonucunu döndürür."""
    durus = None
    for i in range(round(sure / KARE_ARASI) + 1):
        durus = takip.guncelle(basi + i * KARE_ARASI, yuz, SimpleNamespace(oran=boyun_orani))
    return durus


def kalibre_takip(boyun_orani=0.6, genislik=GENISLIK):
    takip = DurusTakibi(genislik)
    takip.kalibrasyonu_baslat(0)
    oynat(takip, 0, 3.1, DIK, boyun_orani)
    return takip


def test_kalibrasyondan_once_sonuc_yok():
    assert oynat(DurusTakibi(GENISLIK), 0, 1, DIK) is None


def test_dik_durus():
    durus = oynat(kalibre_takip(), 10, 5, DIK)
    assert durus.puan == 100 and durus.uyarilar == []


def test_uyari_3_saniye_sonra_cikar():
    assert oynat(kalibre_takip(), 10, 2.5, YAKIN).uyarilar == []
    assert oynat(kalibre_takip(), 10, 4, YAKIN).uyarilar == ["yaklasma"]


def test_kaplumbaga_boyun_puani_etkilemez():
    durus = oynat(kalibre_takip(), 10, 5, DIK, boyun_orani=0.2)
    assert durus.uyarilar == ["boyun_uzatma"]
    assert durus.puan == 100


def test_kalibrasyonda_boyun_gorunmezse_uyari_kapali():
    durus = oynat(kalibre_takip(boyun_orani=0.0), 10, 5, DIK, boyun_orani=0.0)
    assert durus.boyun_yuzde is None and durus.uyarilar == []


def test_yuz_gorunmezse_kalibrasyon_olmaz():
    takip = DurusTakibi(GENISLIK)
    takip.kalibrasyonu_baslat(0)
    takip.guncelle(3.1, None, None)
    assert takip.referans is None and not takip.kalibrasyonda


def test_50_cm_uyarisi_kalibrasyondan_bagimsiz():
    # 560 genişlikte aynı yüz 50 cm'den yakın: kalibrasyon yakında yapılsa da uyarmalı.
    assert oynat(kalibre_takip(genislik=560), BASLA, 2.5, DIK).uyarilar == []
    durus = oynat(kalibre_takip(genislik=560), BASLA, 4, DIK)
    assert durus.uyarilar == ["mesafe"] and durus.puan == 100


def test_yaklasma_ve_mesafe_ayni_anda_soylenmez():
    assert oynat(kalibre_takip(genislik=560), 10, 5, YAKIN).uyarilar == ["yaklasma"]


def test_hareketsizlik():
    takip = kalibre_takip()
    assert oynat(takip, BASLA, HAREKETSIZLIK_SURESI - 1, DIK).uyarilar == []
    assert oynat(takip, BASLA + HAREKETSIZLIK_SURESI, 1, DIK).uyarilar == ["hareketsiz"]
    # Küçük titreme hareket sayılmaz, belirgin hareket uyarıyı kaldırır.
    assert oynat(takip, BASLA + HAREKETSIZLIK_SURESI + 2, 1, yuz_yap(x=230)).uyarilar == ["hareketsiz"]
    assert oynat(takip, BASLA + HAREKETSIZLIK_SURESI + 4, 2, yuz_yap(x=260)).uyarilar == []


def test_uyari_cumlesi_3_saniye_ayni_hata_surmeden_degismez():
    takip, yan = kalibre_takip(), yuz_yap(x=420)
    assert oynat(takip, BASLA, 4, YAKIN).uyarilar == ["yaklasma"]
    assert oynat(takip, BASLA + 4.05, 1.5, yan).uyarilar == ["yaklasma"]
    assert oynat(takip, BASLA + 5.6, 3, yan).uyarilar == ["kayma"]
