"""Rehberli duruş testi. Seni sırayla farklı duruşlara geçirir ve ölçümleri kaydeder.

    python araclar/durus_testi.py          -> bütün duruşlar (13 adım, ~1,5 dakika)
    python araclar/durus_testi.py boyun    -> sadece kaplumbağa boyun (7 adım, ~1 dakika)

Sonuçlar olcumler/ klasörüne CSV olarak yazılır; görüntü kaydedilmez. Q testi iptal eder.
"""

import csv
import math
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # oturma klasörünü bulmak için

from oturma.ayarlar import BEYAZ, EN_AZ_ORNEK, KIRMIZI, KURALLAR, OLCUM_KLASORU, SARI, YESIL
from oturma.boyun import BoyunOlcer
from oturma.ekran import Ekran
from oturma.puanlama import OLCUM_ADLARI, hatalari_bul, puanla, uzaklik_cm, yuzu_olc
from oturma.takip import boyun_referansi
from oturma.yuz import YuzBulucu, kamera_ac, kare_oku

HAZIRLIK = 3.0  # her adımdan önce hazırlanma süresi (saniye)

# (adım adı, ekranda yazan talimat, kayıt süresi). İlk adım her zaman kalibrasyondur.
TUM_ADIMLAR = [
    ("kalibrasyon", "Dik otur, başın düz, kıpırdama", 4),
    ("dik", "Dik otur, kıpırdama", 5),
    ("one_egilme_az", "Başını HAFİFÇE öne eğ", 5),
    ("one_egilme", "Başını telefona bakar gibi öne eğ", 5),
    ("dik_2", "Tekrar dik otur", 4),
    ("yaklasma_az", "Ekrana BİRAZ yaklaş", 5),
    ("yaklasma", "Ekrana ÇOK yaklaş", 5),
    ("dik_3", "Tekrar dik otur", 4),
    ("egim_az", "Başını HAFİFÇE yana eğ", 5),
    ("egim", "Başını omzuna doğru yana eğ", 5),
    ("cokme", "Sandalyede aşağı kay, kambur otur", 5),
    ("kayma", "Sandalyede yana kay", 5),
    ("dik_son", "Tekrar dik otur", 5),
]
BOYUN_ADIMLARI = [
    ("kalibrasyon", "Dik otur, başın düz, kıpırdama", 4),
    ("dik", "Dik otur, kıpırdama", 5),
    ("boyun_uzat_az", "Gövden sabit, boynunu HAFİFÇE öne uzat", 5),
    ("boyun_uzat", "Gövden sabit, boynunu kaplumbağa gibi öne uzat", 5),
    ("dik_2", "Tekrar dik otur", 5),
    ("boyun_uzat_2", "Yine boynunu kaplumbağa gibi öne uzat", 5),
    ("dik_son", "Tekrar dik otur", 5),
]


def main():
    sadece_boyun = sys.argv[1:] == ["boyun"]
    adimlar = BOYUN_ADIMLARI if sadece_boyun else TUM_ADIMLAR

    kayitlar = kayitlari_topla(adimlar)
    if kayitlar is None:
        print("Test iptal edildi, hiçbir şey kaydedilmedi.")
        return

    ilk = kayitlar.pop("kalibrasyon")
    if len(ilk) < EN_AZ_ORNEK:
        sys.exit("Kalibrasyonda yüz yeterince görünmedi. Testi baştan çalıştır.")
    referans = np.median([yuzu_olc(yuz) for _, yuz, _, _ in ilk], axis=0)
    ref_boyun = boyun_referansi([oran for _, _, oran, _ in ilk if oran is not None])
    if ref_boyun is None:
        print("Kalibrasyonda boyun görünmedi, boyun yüzdesi ölçülmeyecek.")

    satirlar = [satir_yap(adim, kayit, referans, ref_boyun)
                for adim, adim_kayitlari in kayitlar.items() for kayit in adim_kayitlari]
    if not satirlar:
        print("Hiçbir adımda yüz bulunamadı, kaydedilecek bir şey yok.")
        return

    ozet_yazdir(satirlar, kayitlar)
    dosya = csv_yaz("boyun_testi" if sadece_boyun else "durus_testi", satirlar, referans, ref_boyun)
    print(f"\nSonuçlar kaydedildi: {dosya}")


def kayitlari_topla(adimlar):
    """Adımları oynatır. {adım adı: [(zaman, yüz, boyun oranı, uzaklık)]}; iptalde None."""
    kamera, genislik, yukseklik = kamera_ac()
    yuz_bulucu = YuzBulucu(genislik, yukseklik)
    boyun_olcer = BoyunOlcer()
    ekran = Ekran(genislik, yukseklik)
    toplam_sure = sum(HAZIRLIK + sure for _, _, sure in adimlar)
    print(f"Test başlıyor: {len(adimlar)} adım, yaklaşık {toplam_sure:.0f} saniye.")

    kayitlar = {}
    test_basi = time.monotonic()
    try:
        for numara, (adim, talimat, sure) in enumerate(adimlar, start=1):
            kayitlar[adim] = []
            adim_basi = time.monotonic()
            while (gecen := time.monotonic() - adim_basi) < HAZIRLIK + sure:
                kare = kare_oku(kamera)
                if kare is None:
                    sys.exit("Kameradan görüntü gelmedi.")
                yuz = yuz_bulucu.bul(kare)
                boyun = boyun_olcer.olc(kare, yuz)
                kaydediyor = gecen >= HAZIRLIK
                if kaydediyor and yuz is not None:
                    kayitlar[adim].append((time.monotonic() - test_basi, yuz,
                                           None if boyun is None else boyun.oran,
                                           uzaklik_cm(yuz, genislik)))

                ekran.yeni_kare(kare)
                if yuz is not None:
                    ekran.yuz(yuz, YESIL)
                if boyun is not None:
                    ekran.boyun(boyun)
                if kaydediyor:
                    durum, renk = f"Kaydediliyor: {math.ceil(HAZIRLIK + sure - gecen)}", KIRMIZI
                else:
                    durum, renk = f"Hazırlan: {math.ceil(HAZIRLIK - gecen)}", BEYAZ
                ekran.golge(10, 10, 230, 76)
                ekran.yazi(f"Adım {numara}/{len(adimlar)}", 22, 34, BEYAZ, 18)
                ekran.yazi(durum if yuz is not None else "Yüz bulunamadı", 22, 64, renk, 24)
                ekran.bilgi(talimat, SARI)
                if ekran.goster() == "q":
                    return None
    finally:
        kamera.release()
        cv2.destroyAllWindows()
    return kayitlar


def satir_yap(adim, kayit, referans, ref_boyun):
    """Bir karenin CSV satırı."""
    zaman, yuz, boyun_orani, cm = kayit
    olcum = yuzu_olc(yuz)
    hatalar = hatalari_bul(olcum, referans)
    puan, kesintiler = puanla(hatalar)
    boyun_yuzde = "" if boyun_orani is None or ref_boyun is None else 100 * boyun_orani / ref_boyun
    satir = {"adim": adim, "zaman": zaman, "puan": puan, "uzaklik_cm": cm,
             "boyun_oran": "" if boyun_orani is None else boyun_orani, "boyun_yuzde": boyun_yuzde}
    satir.update(zip(OLCUM_ADLARI, olcum))
    satir.update({f"hata_{ad}": deger for ad, deger in hatalar.items()})
    satir.update({f"kesinti_{ad}": deger for ad, deger in kesintiler.items()})
    # Ham yüz noktaları: sınırlar sonra değişirse test yeniden puanlanabilsin.
    satir.update({f"yunet_{i}": deger for i, deger in enumerate(yuz.sayilar())})
    return {ad: deger if isinstance(deger, str) else round(float(deger), 4)
            for ad, deger in satir.items()}


def csv_yaz(tur, satirlar, referans, ref_boyun):
    """İlk satır kalibrasyondaki doğru duruştur, sonra her kare bir satır."""
    referans_satiri = {"adim": "referans", "boyun_oran": "" if ref_boyun is None else round(ref_boyun, 4)}
    referans_satiri.update({ad: round(float(d), 4) for ad, d in zip(OLCUM_ADLARI, referans)})
    OLCUM_KLASORU.mkdir(exist_ok=True)
    yol = OLCUM_KLASORU / f"{tur}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(yol, "w", newline="", encoding="utf-8") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        yazici.writerows([referans_satiri, *satirlar])
    return yol


def ozet_yazdir(satirlar, adimlar):
    """Her adımın ortanca puanını, kesintilerini ve görünen boyun yüzdesini yazar."""
    print(f"\n{'adım':15s} {'kare':>4s} {'puan':>5s} "
          + " ".join(f"{ad:>10s}" for ad in KURALLAR) + f" {'boyun%':>7s}")
    for adim in adimlar:
        secili = [s for s in satirlar if s["adim"] == adim]
        if not secili:
            print(f"{adim:15s}    0   yüz yok")
            continue
        kesintiler = " ".join(f"{_ortanca(secili, 'kesinti_' + ad):>10s}" for ad in KURALLAR)
        print(f"{adim:15s} {len(secili):4d} {_ortanca(secili, 'puan'):>5s} {kesintiler} "
              f"{_ortanca(secili, 'boyun_yuzde'):>7s}")


def _ortanca(satirlar, sutun):
    degerler = [s[sutun] for s in satirlar if s[sutun] != ""]
    if not degerler:
        return "-"
    return f"{np.median(degerler):.1f}" if sutun.startswith("kesinti") else f"{np.median(degerler):.0f}"


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Test Ctrl+C ile durduruldu, hiçbir şey kaydedilmedi.")
