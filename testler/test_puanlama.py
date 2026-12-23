"""Puanlama testleri: uydurma bir yüzün konumu değiştirilir, hangi puanın düştüğüne bakılır."""

import math

import numpy as np

from oturma.ayarlar import KURALLAR
from oturma.puanlama import hatalari_bul, puanla, uzaklik_cm, yuzu_olc
from oturma.yuz import Yuz


def yuz_yap(x=220, y=140, boyut=200, goz_farki=0, burun_kaymasi=0):
    """goz_farki başı yana eğer, burun_kaymasi burnu ağza doğru indirir (baş öne eğik)."""
    return Yuz(x, y, boyut, boyut,
               goz1=np.array([x + 60.0, y + 80]), goz2=np.array([x + 140.0, y + 80 + goz_farki]),
               burun=np.array([x + 100.0, y + 120 + burun_kaymasi]),
               agiz1=np.array([x + 70.0, y + 150]), agiz2=np.array([x + 130.0, y + 150]))


def puan_al(yuz):
    return puanla(hatalari_bul(yuzu_olc(yuz), yuzu_olc(yuz_yap())))


def test_agirliklar_100_eder():
    assert sum(kural.en_fazla for kural in KURALLAR.values()) == 100


def test_dogru_durus_tam_puan():
    assert puan_al(yuz_yap())[0] == 100
    assert puan_al(yuz_yap(x=225, y=145))[0] == 100         # küçük kıpırdama
    assert puan_al(yuz_yap(y=40))[0] == 100                 # daha dik oturmak
    assert puan_al(yuz_yap(burun_kaymasi=-10))[0] == 100    # başı kaldırmak


def test_her_hata_kendi_puanini_dusurur():
    for beklenen, yuz in {
        "yaklasma": yuz_yap(x=180, y=100, boyut=280),
        "one_egilme": yuz_yap(burun_kaymasi=12),
        "egim": yuz_yap(goz_farki=30),
        "cokme": yuz_yap(y=220),
        "kayma": yuz_yap(x=350),
    }.items():
        puan, kesintiler = puan_al(yuz)
        assert puan < 100
        assert max(kesintiler, key=kesintiler.get) == beklenen


def test_basi_yana_egmek_one_egilme_sayilmaz():
    yuz, merkez, aci = yuz_yap(), np.array([320.0, 240.0]), math.radians(20)
    donme = np.array([[math.cos(aci), -math.sin(aci)], [math.sin(aci), math.cos(aci)]])
    for nokta in ("goz1", "goz2", "burun", "agiz1", "agiz2"):
        setattr(yuz, nokta, donme @ (getattr(yuz, nokta) - merkez) + merkez)
    _, kesintiler = puan_al(yuz)
    assert kesintiler["egim"] > 0
    assert kesintiler["one_egilme"] < 1e-6


def test_puan_sifirin_altina_inmez():
    puan, _ = puan_al(yuz_yap(x=900, y=900, boyut=600, goz_farki=60, burun_kaymasi=25))
    assert abs(puan) < 1e-9


def test_uzaklik():
    # 640 piksellik görüntüde gözler 80 piksel arayken yaklaşık 44 + 7 = 51 cm
    assert 47 < uzaklik_cm(yuz_yap(), 640) < 55
