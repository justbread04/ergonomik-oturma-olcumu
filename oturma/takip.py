"""Duruşu zaman içinde izler: kalibrasyon, titreme azaltma ve uyarı kararı.

Kamera, çizim ve ses burada yoktur; sadece "şu an duruş nasıl" sorusuna cevap verir.
"""

from typing import NamedTuple

import numpy as np

from .ayarlar import (BOYUN_UYARI_YUZDESI, EN_AZ_ORNEK, EN_AZ_UZAKLIK_CM, EN_KISA_BOYUN,
                      HAREKET_ACISI, HAREKET_ORANI, HAREKETSIZLIK_SURESI, KALIBRASYON_SURESI,
                      KURALLAR, UYARI_GECIKMESI, UYARI_PUANI, YUMUSATMA)
from .puanlama import hatalari_bul, puanla, uzaklik_cm, yuzu_olc


class Durus(NamedTuple):
    puan: float
    kesintiler: dict     # hata adı -> düşen puan
    boyun_yuzde: float   # kalibrasyona göre görünen boyun; ölçülemiyorsa None
    cm: float            # ekrana yaklaşık uzaklık
    uyarilar: list       # şu an gösterilecek uyarıların adları


class Kronometre:
    """Bir sorunun ne zamandır sürdüğünü tutar."""

    def __init__(self):
        self.basladi = None

    def uyari_zamani(self, sorun_var, simdi):
        """Sorun UYARI_GECIKMESI saniyedir kesintisiz sürüyorsa True."""
        if not sorun_var:
            self.basladi = None
            return False
        if self.basladi is None:
            self.basladi = simdi
        return simdi - self.basladi >= UYARI_GECIKMESI


class HareketTakibi:
    """Aynı pozisyonda ne kadar kalındığını ölçer."""

    def __init__(self):
        self.ilk_olcum = None  # son hareketten sonraki pozisyon
        self.basladi = None

    def hareketsiz_sure(self, simdi, olcum):
        if self.ilk_olcum is None or self._hareket_etti(olcum):
            self.ilk_olcum, self.basladi = olcum, simdi
        return simdi - self.basladi

    def _hareket_etti(self, olcum):
        x, y, boyut, aci, _ = olcum
        ilk_x, ilk_y, ilk_boyut, ilk_aci, _ = self.ilk_olcum
        kayma = np.hypot(x - ilk_x, y - ilk_y) / ilk_boyut
        buyume = abs(boyut / ilk_boyut - 1)
        return kayma > HAREKET_ORANI or buyume > HAREKET_ORANI or abs(aci - ilk_aci) > HAREKET_ACISI


class DurusTakibi:
    def __init__(self, goruntu_genisligi):
        self.goruntu_genisligi = goruntu_genisligi
        self.referans = None        # doğru duruşun ölçümleri
        self.referans_boyun = None  # doğru duruşta görünen boyun
        self.kalibrasyon_basi = None
        self._sifirla()

    @property
    def kalibrasyonda(self):
        return self.kalibrasyon_basi is not None

    def kalibrasyonu_baslat(self, simdi):
        self.kalibrasyon_basi = simdi
        self.ornekler, self.boyun_ornekleri = [], []
        self._kronometreleri_sifirla()

    def guncelle(self, simdi, yuz, boyun):
        """Her karede bir kez çağrılır. Kalibrasyon yapılmışsa Durus, yoksa None döndürür."""
        durus = None
        if yuz is None:
            self._sifirla()
        else:
            olcum = yuzu_olc(yuz)
            self.olcum = _yumusat(self.olcum, olcum)
            self.cm = _yumusat(self.cm, uzaklik_cm(yuz, self.goruntu_genisligi))
            if boyun is not None:
                self.boyun = _yumusat(self.boyun, boyun.oran)

            if self.kalibrasyonda:
                self.ornekler.append(olcum)
                if boyun is not None:
                    self.boyun_ornekleri.append(boyun.oran)
            elif self.referans is not None:
                durus = self._degerlendir(simdi)

        if self.kalibrasyonda and simdi - self.kalibrasyon_basi >= KALIBRASYON_SURESI:
            self._kalibrasyonu_bitir()
        return durus

    def _degerlendir(self, simdi):
        puan, kesintiler = puanla(hatalari_bul(self.olcum, self.referans))
        uyarilar = []

        bozuk = durus_bozuk_mu(puan, kesintiler)
        en_buyuk_hata = max(kesintiler, key=kesintiler.get) if bozuk else None
        if self.durus_kronometresi.uyari_zamani(bozuk, simdi):
            # Cümle, yeni hata da 3 saniye sürmeden değişmez; yoksa uyarılar sürekli yer değiştirir.
            ayni_kaldi = self.hata_kronometresi.uyari_zamani(
                en_buyuk_hata != self.gosterilen_hata, simdi)
            if self.gosterilen_hata is None or ayni_kaldi:
                self.gosterilen_hata = en_buyuk_hata
            uyarilar.append(self.gosterilen_hata)
        else:
            self.gosterilen_hata = None

        # Buradan sonraki uyarılar puanı etkilemez.
        # Kaplumbağa boyun:
        boyun_yuzde = None
        if self.referans_boyun is not None and self.boyun is not None:
            boyun_yuzde = 100 * self.boyun / self.referans_boyun
        boyun_kisa = boyun_yuzde is not None and boyun_yuzde < BOYUN_UYARI_YUZDESI
        if self.boyun_kronometresi.uyari_zamani(boyun_kisa, simdi):
            uyarilar.append("boyun_uzatma")

        # Ekrana 50 cm'den yakın. "Ekrana çok yaklaştın" zaten yazıyorsa tekrar söylenmez.
        cok_yakin = self.cm < EN_AZ_UZAKLIK_CM
        if self.mesafe_kronometresi.uyari_zamani(cok_yakin, simdi) and "yaklasma" not in uyarilar:
            uyarilar.append("mesafe")

        # Uzun süre aynı pozisyonda kalmak.
        if self.hareket.hareketsiz_sure(simdi, self.olcum) >= HAREKETSIZLIK_SURESI:
            uyarilar.append("hareketsiz")

        return Durus(puan, kesintiler, boyun_yuzde, self.cm, uyarilar)

    def _kalibrasyonu_bitir(self):
        self.kalibrasyon_basi = None
        if len(self.ornekler) < EN_AZ_ORNEK:
            print("Kalibrasyon olmadı: yüz yeterince görünmedi, tekrar dene.")
            return
        self.referans = np.median(self.ornekler, axis=0)
        self.referans_boyun = boyun_referansi(self.boyun_ornekleri)
        if self.referans_boyun is None:
            print("Boyun görünmedi (yaka, saç ya da ışık?). Kaplumbağa boyun uyarısı kapalı.")

    def _sifirla(self):
        """Yüz kaybolunca eski ölçümler ve süreler unutulur."""
        self.olcum = None
        self.boyun = None
        self.cm = None
        self._kronometreleri_sifirla()

    def _kronometreleri_sifirla(self):
        self.durus_kronometresi = Kronometre()
        self.hata_kronometresi = Kronometre()
        self.gosterilen_hata = None
        self.boyun_kronometresi = Kronometre()
        self.mesafe_kronometresi = Kronometre()
        self.hareket = HareketTakibi()


def durus_bozuk_mu(puan, kesintiler):
    """Toplam puan düşükse ya da tek bir hata kendi puanının yarısını düşürdüyse True.

    İkinci koşul gerekli: örneğin yana kayma en fazla 10 puan düşürür, tek başına
    toplam puanı UYARI_PUANI'nın altına indiremez.
    """
    return puan < UYARI_PUANI or any(
        kesinti >= KURALLAR[ad].en_fazla / 2 for ad, kesinti in kesintiler.items())


def boyun_referansi(oranlar):
    """Kalibrasyondaki boyun ölçümlerinin ortancası. Boyun görünmüyorsa None."""
    if len(oranlar) < EN_AZ_ORNEK or np.median(oranlar) < EN_KISA_BOYUN:
        return None
    return float(np.median(oranlar))


def _yumusat(eski, yeni):
    """Üstel ortalama: yeni ölçümün %20'si + eskinin %80'i. Puanın titremesini azaltır."""
    return yeni if eski is None else YUMUSATMA * yeni + (1 - YUMUSATMA) * eski
