"""Takip testleri: kalibrasyon, uyarı gecikmesi ve kaplumbağa boyun uyarısı."""

from types import SimpleNamespace

from oturma.takip import DurusTakibi
from test_puanlama import yuz_yap

KARE_ARASI = 0.05  # saniye
DIK, YAKIN = yuz_yap(), yuz_yap(x=150, y=70, boyut=340)


def oynat(takip, basi, sure, yuz, boyun_orani=0.6):
    """Aynı duruşu bir süre oynatır, son karenin sonucunu döndürür."""
    durus = None
    for i in range(round(sure / KARE_ARASI) + 1):
        durus = takip.guncelle(basi + i * KARE_ARASI, yuz, SimpleNamespace(oran=boyun_orani))
    return durus


def kalibre_takip(boyun_orani=0.6):
    takip = DurusTakibi()
    takip.kalibrasyonu_baslat(0)
    oynat(takip, 0, 3.1, DIK, boyun_orani)
    return takip


def test_kalibrasyondan_once_sonuc_yok():
    assert oynat(DurusTakibi(), 0, 1, DIK) is None


def test_dik_durus():
    durus = oynat(kalibre_takip(), 10, 5, DIK)
    assert durus.puan == 100 and durus.iyi and durus.uyarilar == []


def test_uyari_3_saniye_sonra_cikar():
    assert oynat(kalibre_takip(), 10, 2.5, YAKIN).uyarilar == []
    assert oynat(kalibre_takip(), 10, 4, YAKIN).uyarilar == ["yaklasma"]


def test_kaplumbaga_boyun_puani_etkilemez():
    durus = oynat(kalibre_takip(), 10, 5, DIK, boyun_orani=0.2)
    assert durus.uyarilar == ["boyun_uzatma"]
    assert durus.puan == 100 and not durus.iyi


def test_kalibrasyonda_boyun_gorunmezse_uyari_kapali():
    durus = oynat(kalibre_takip(boyun_orani=0.0), 10, 5, DIK, boyun_orani=0.0)
    assert durus.boyun_yuzde is None and durus.uyarilar == []


def test_yuz_gorunmezse_kalibrasyon_olmaz():
    takip = DurusTakibi()
    takip.kalibrasyonu_baslat(0)
    takip.guncelle(3.1, None, None)
    assert takip.referans is None and not takip.kalibrasyonda
