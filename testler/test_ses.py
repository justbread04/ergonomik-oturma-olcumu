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


def calinan(konusmaci, simdi, uyarilar):
    calinanlar.clear()
    konusmaci.guncelle(simdi, uyarilar)
    return list(calinanlar)


def bitis(konusmaci, basi, ad):
    return basi + konusmaci.sesler[ad][1]


def test_yazi_ve_ses_ayni_anda_baslar():
    k = konusmaci_yap()
    assert calinan(k, 0, ["yaklasma"]) == ["yaklasma"] and k.ekranda == ["yaklasma"]


def test_ekranda_kalan_uyari_60_saniyede_bir_okunur():
    k = konusmaci_yap()
    calinan(k, 0, ["yaklasma"])
    assert calinan(k, 59.9, ["yaklasma"]) == []
    assert calinan(k, 60, ["yaklasma"]) == ["yaklasma"]


def test_ikinci_uyari_yazisi_da_kendi_sesiyle_gelir():
    k, ikisi = konusmaci_yap(), ["yaklasma", "boyun_uzatma"]
    assert calinan(k, 0, ikisi) == ["yaklasma"] and k.ekranda == ["yaklasma"]
    t = bitis(k, 0, "yaklasma")
    assert calinan(k, t - 0.1, ikisi) == [] and k.ekranda == ["yaklasma"]
    assert calinan(k, t, ikisi) == ["boyun_uzatma"] and k.ekranda == ikisi


def test_yazi_sesi_bitmeden_kalkmaz():
    k = konusmaci_yap()
    calinan(k, 0, ["cokme"])
    calinan(k, 1, [])
    assert k.ekranda == ["cokme"]
    calinan(k, bitis(k, 0, "cokme"), [])
    assert k.ekranda == []


def test_geri_gelen_uyari_yine_sesiyle_gelir():
    k = konusmaci_yap()
    calinan(k, 0, ["egim"])
    calinan(k, 10, [])
    assert calinan(k, 14, ["egim"]) == ["egim"] and k.ekranda == ["egim"]


def test_ses_kapaliyken_yazi_beklemeden_cikar():
    k = konusmaci_yap()
    k.ac_kapa()
    assert not k.acik
    assert calinan(k, 1, ["cokme", "mesafe"]) == [] and k.ekranda == ["cokme", "mesafe"]
    k.ac_kapa()
    assert calinan(k, 2, ["cokme", "mesafe"]) == ["cokme"]


def test_her_metnin_sesi_var():
    from oturma.ayarlar import METINLER
    assert set(METINLER) == set(konusmaci_yap().sesler)
