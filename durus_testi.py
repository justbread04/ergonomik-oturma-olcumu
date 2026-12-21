"""Rehberli durus testi.  Q: iptal

    python durus_testi.py          -> tum duruslar (13 adim, ~1,5 dakika)
    python durus_testi.py boyun    -> sadece boynu one uzatma testi (7 adim, ~1 dakika)

Seni sirayla farkli duruslara gecirir ve her karedeki olcumleri testler/ klasorune
CSV olarak kaydeder. Goruntu kaydetmez, sadece sayilar. Sonuclar puan sinirlarini
ayarlamak ve sunumdaki test tablosu icin kullanilir.
"""

import csv
import math
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from boyun import boyun_ciz, boyun_olc
from main import (CAMGOBEGI, KIRMIZI, MODEL, PENCERE, SARI, YESIL, dedektor_olustur,
                  en_buyuk_yuz, yaz, yuzu_ciz)
from puanlama import KURALLAR, hatalari_bul, puanla, uzaklik_cm, yuzu_olc

HAZIRLIK = 3.0  # her adimdan once hazirlanma suresi (saniye)
KAYIT_KLASORU = Path(__file__).parent / "testler"
OLCUM_ADLARI = ["merkez_x", "merkez_y", "yuz_boyutu", "goz_acisi", "burun_orani"]

# (adim adi, ekranda yazacak talimat, kayit suresi)
ADIMLAR = [
    ("kalibrasyon", "Dik otur, basin duz, kipirdama", 4),
    ("dik", "Dik otur, kipirdama", 5),
    ("one_egilme_az", "Basini HAFIFCE one eg", 5),
    ("one_egilme", "Basini telefona bakar gibi one eg", 5),
    ("dik_2", "Tekrar dik otur", 4),
    ("yaklasma_az", "Ekrana BIRAZ yaklas", 5),
    ("yaklasma", "Ekrana COK yaklas", 5),
    ("dik_3", "Tekrar dik otur", 4),
    ("egim_az", "Basini HAFIFCE yana eg", 5),
    ("egim", "Basini omzuna dogru yana eg", 5),
    ("cokme", "Sandalyede asagi kay, kambur otur", 5),
    ("kayma", "Sandalyede yana kay", 5),
    ("dik_son", "Tekrar dik otur", 5),
]

# Boyun testi: govde sabitken sadece boyun one uzatilir (kaplumbaga boyun).
ADIMLAR_BOYUN = [
    ("kalibrasyon", "Dik otur, basin duz, kipirdama", 4),
    ("dik", "Dik otur, kipirdama", 5),
    ("boyun_uzat_az", "Govden sabit, boynunu HAFIFCE one uzat", 5),
    ("boyun_uzat", "Govden sabit, boynunu kaplumbaga gibi one uzat", 5),
    ("dik_2", "Tekrar dik otur", 5),
    ("boyun_uzat_2", "Yine boynunu kaplumbaga gibi one uzat", 5),
    ("dik_son", "Tekrar dik otur", 5),
]


def adimi_calistir(kamera, dedektor, numara, toplam, talimat, sure):
    """Bir adimi oynatir, kayit suresindeki (zaman, yuz, boyun orani) listesini dondurur.

    Q'ya basilirsa None dondurur.
    """
    yuzler = []
    basla = time.monotonic()
    while True:
        tamam, kare = kamera.read()
        if not tamam:
            sys.exit("Kameradan goruntu gelmedi.")
        kare = cv2.flip(kare, 1)
        gecen = time.monotonic() - basla
        if gecen >= HAZIRLIK + sure:
            return yuzler

        yuz = en_buyuk_yuz(dedektor, kare)
        boyun = None
        if yuz is not None:
            boyun = boyun_olc(kare, yuz)  # cizimlerden once olc
            if boyun is not None:
                boyun_ciz(kare, boyun, CAMGOBEGI)
            yuzu_ciz(kare, yuz, YESIL)
        yaz(kare, f"Adim {numara}/{toplam}", (20, 35), boyut=0.6)
        yaz(kare, talimat, (20, 75), SARI, 0.8)
        if gecen < HAZIRLIK:
            yaz(kare, f"Hazirlan: {math.ceil(HAZIRLIK - gecen)}", (20, 115), boyut=0.8)
        else:
            yaz(kare, f"Kaydediliyor... {math.ceil(HAZIRLIK + sure - gecen)}", (20, 115), KIRMIZI, 0.8)
            if yuz is None:
                yaz(kare, "Yuz bulunamadi", (20, 155), KIRMIZI, 0.7)
            else:
                yuzler.append((time.monotonic(), yuz, None if boyun is None else boyun["oran"]))

        cv2.imshow(PENCERE, kare)
        tus = cv2.waitKey(1) & 0xFF
        if tus in (ord("q"), ord("Q")) or cv2.getWindowProperty(PENCERE, cv2.WND_PROP_VISIBLE) < 1:
            return None


def ozet_yazdir(satirlar, adimlar):
    """Her adim icin medyan puani, kesintileri ve gorunen boyun yuzdesini yazar."""
    adlar = list(KURALLAR)
    print()
    print(f"{'adim':15s} {'kare':>4s} {'puan':>5s} " + " ".join(f"{ad[:10]:>10s}" for ad in adlar)
          + f" {'boyun%':>7s}")
    for adim, *_ in adimlar[1:]:
        secili = [s for s in satirlar if s["adim"] == adim]
        if not secili:
            print(f"{adim:15s} {0:4d}   yuz yok")
            continue
        puan = np.median([s["puan"] for s in secili])
        kesinti = [np.median([s[f"kesinti_{ad}"] for s in secili]) for ad in adlar]
        boyunlar = [s["boyun_yuzde"] for s in secili if s["boyun_yuzde"] != ""]
        boyun = f"{np.median(boyunlar):7.0f}" if boyunlar else f"{'-':>7s}"
        print(f"{adim:15s} {len(secili):4d} {puan:5.0f} " + " ".join(f"{k:10.1f}" for k in kesinti)
              + f" {boyun}")


def main():
    if not MODEL.exists():
        sys.exit(f"Yuz modeli bulunamadi: {MODEL.name} dosyasi bu klasorde olmali.")
    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)

    print("Kamera aciliyor, birkac saniye surebilir...")
    kamera = cv2.VideoCapture(0)
    tamam, kare = kamera.read()
    if not tamam:
        kamera.release()
        sys.exit("Kamera acilamadi. Kamerayi kullanan baska bir program acik mi?")
    genislik = kare.shape[1]
    dedektor = dedektor_olustur(genislik, kare.shape[0])
    cv2.namedWindow(PENCERE)
    cv2.setWindowProperty(PENCERE, cv2.WND_PROP_TOPMOST, 1)
    boyun_testi = len(sys.argv) > 1 and sys.argv[1].lower() == "boyun"
    adimlar = ADIMLAR_BOYUN if boyun_testi else ADIMLAR
    sure = sum(HAZIRLIK + adim[2] for adim in adimlar)
    print(f"Test basliyor: {len(adimlar)} adim, yaklasik {sure:.0f} saniye. Ekrandaki talimatlara uy.")

    referans = None
    ref_boyun = None
    satirlar = []
    test_basi = time.monotonic()
    try:
        for numara, (adim, talimat, sure) in enumerate(adimlar, start=1):
            yuzler = adimi_calistir(kamera, dedektor, numara, len(adimlar), talimat, sure)
            if yuzler is None:
                print("Test iptal edildi, hicbir sey kaydedilmedi.")
                return
            olcumler = [yuzu_olc(yuz) for _, yuz, _ in yuzler]

            if adim == "kalibrasyon":
                if len(olcumler) < 10:
                    sys.exit("Kalibrasyonda yuz yeterince gorunmedi. Testi bastan calistir.")
                referans = np.median(olcumler, axis=0)
                boyunlar = [b for _, _, b in yuzler if b is not None]
                if len(boyunlar) >= 10 and np.median(boyunlar) > 0.05:
                    ref_boyun = float(np.median(boyunlar))
                else:
                    print("Kalibrasyonda boyun gorunmedi, boyun yuzdesi olculmeyecek.")
                continue

            for (zaman, yuz, boyun), olcum in zip(yuzler, olcumler):
                hatalar = hatalari_bul(olcum, referans)
                puan, kesintiler = puanla(hatalar)
                satir = {"adim": adim, "zaman": round(zaman - test_basi, 3),
                         "puan": round(puan, 2), "uzaklik_cm": round(uzaklik_cm(yuz, genislik), 1),
                         "boyun_oran": "" if boyun is None else round(boyun, 4),
                         "boyun_yuzde": ("" if boyun is None or ref_boyun is None
                                         else round(100 * boyun / ref_boyun, 1))}
                satir.update({ad: round(float(d), 4) for ad, d in zip(OLCUM_ADLARI, olcum)})
                satir.update({f"hata_{ad}": round(d, 4) for ad, d in hatalar.items()})
                satir.update({f"kesinti_{ad}": round(d, 2) for ad, d in kesintiler.items()})
                # Ham yuz noktalari: sinirlar sonra degisirse test yeniden puanlanabilsin.
                satir.update({f"yunet_{i}": round(float(d), 2) for i, d in enumerate(yuz[:14])})
                satirlar.append(satir)
    finally:
        kamera.release()
        cv2.destroyAllWindows()

    if not satirlar:
        print("Hicbir adimda yuz bulunamadi, kaydedilecek bir sey yok.")
        return

    KAYIT_KLASORU.mkdir(exist_ok=True)
    tur = "boyun_testi" if boyun_testi else "durus_testi"
    dosya = KAYIT_KLASORU / f"{tur}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(dosya, "w", newline="", encoding="utf-8") as f:
        yazici = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        # Ilk satir kalibrasyonda olculen dogru durus
        yazici.writerow({"adim": "referans", "boyun_oran": "" if ref_boyun is None else round(ref_boyun, 4),
                         **{ad: round(float(d), 4) for ad, d in zip(OLCUM_ADLARI, referans)}})
        yazici.writerows(satirlar)

    ozet_yazdir(satirlar, adimlar)
    print(f"\nSonuclar kaydedildi: {dosya}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Test Ctrl+C ile durduruldu, hicbir sey kaydedilmedi.")
