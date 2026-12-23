"""Konuşma kuralları testleri: sahte hoparlör, çalınan dosyaları sadece listeye yazar."""

from pathlib import Path
from types import SimpleNamespace

from oturma import ses

calinanlar = []


def konusmaci_yap():
    ses.winsound = SimpleNamespace(
        SND_FILENAME=0, SND_ASYNC=0, SND_NODEFAULT=0,
        PlaySound=lambda yol, _: calinanlar.append(Path(yol).stem if yol else "SUS"))
    return ses.Konusmaci()


def calinan(konusmaci, simdi, uyarilar, iyi=False):
    calinanlar.clear()
    konusmaci.guncelle(simdi, uyarilar, iyi)
    return list(calinanlar)


def bitis(konusmaci, basi, ad):
    return basi + konusmaci.sesler[ad][1] + ses.ARA


def test_ilk_uyari_hemen_sonra_30_saniyede_bir():
    k = konusmaci_yap()
    assert calinan(k, 0, ["yaklasma"]) == ["yaklasma"]
    assert calinan(k, 29.9, ["yaklasma"]) == []
    assert calinan(k, 30, ["yaklasma"]) == ["yaklasma"]


def test_cumleler_ust_uste_binmez():
    k = konusmaci_yap()
    calinan(k, 0, ["yaklasma"])
    assert calinan(k, 0.5, ["yaklasma", "boyun_uzatma"]) == []
    assert calinan(k, bitis(k, 0, "yaklasma"), ["yaklasma", "boyun_uzatma"]) == ["boyun_uzatma"]


def test_durus_duzelince_bir_kez_ovgu():
    k = konusmaci_yap()
    calinan(k, 0, ["cokme"])
    t = bitis(k, 0, "cokme")
    assert calinan(k, t, [], iyi=False) == []
    assert calinan(k, t + 5, [], iyi=True) == []
    assert calinan(k, t + 6.9, [], iyi=True) == []
    assert calinan(k, t + 7, [], iyi=True) == ["iyi"]
    assert calinan(k, t + 20, [], iyi=True) == []


def test_geri_gelen_uyari_beklemeden_okunur():
    k = konusmaci_yap()
    calinan(k, 0, ["egim"])
    calinan(k, 6, [])
    assert calinan(k, 7, ["egim"]) == ["egim"]


def test_s_tusu():
    k = konusmaci_yap()
    calinanlar.clear()
    k.ac_kapa()
    assert calinanlar == ["SUS"] and not k.acik
    assert calinan(k, 1, ["cokme"]) == []
    k.ac_kapa()
    assert calinan(k, 2, ["cokme"]) == ["cokme"]


def test_her_metnin_sesi_var():
    from oturma.ayarlar import METINLER
    assert set(METINLER) == set(konusmaci_yap().sesler)
