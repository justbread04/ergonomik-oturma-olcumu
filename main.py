"""Ergonomik Oturma Olcumu.  BOSLUK: kalibrasyon   Q: cikis

Not: cv2.putText Turkce karakterleri duzgun yazmayabilir, ekrandaki yazilar bu yuzden
Turkce karaktersiz.
"""

import sys
import time
from pathlib import Path

import cv2
import numpy as np

from puanlama import KURALLAR, hatalari_bul, puanla, yuzu_olc

MODEL = Path(__file__).parent / "face_detection_yunet_2023mar.onnx"
PENCERE = "Ergonomik Oturma Olcumu"
KALIBRASYON_SURESI = 3.0  # saniye
UYARI_GECIKMESI = 3.0     # durus bu kadar saniye bozuk kalirsa uyar
UYARI_PUANI = 80          # bu puanin altina "bozuk" diyoruz
YUMUSATMA = 0.2           # 0-1: kucukse puan daha sakin, buyukse daha hizli degisir

YESIL, SARI, KIRMIZI, BEYAZ = (80, 200, 80), (0, 200, 255), (60, 60, 230), (255, 255, 255)


def dedektor_olustur(genislik, yukseklik):
    return cv2.FaceDetectorYN.create(str(MODEL), "", (genislik, yukseklik), 0.8)


def en_buyuk_yuz(dedektor, kare):
    """Birden fazla kisi varsa kameraya en yakin olani (en buyuk yuzu) secer."""
    _, yuzler = dedektor.detect(kare)
    if yuzler is None or len(yuzler) == 0:
        return None
    return max(yuzler, key=lambda yuz: yuz[2] * yuz[3])


def renk_sec(puan):
    if puan >= 80:
        return YESIL
    return SARI if puan >= 60 else KIRMIZI


def yaz(kare, metin, konum, renk=BEYAZ, boyut=0.7):
    # Once kalin siyah, sonra renkli: yazi her arka planda okunur.
    cv2.putText(kare, metin, konum, cv2.FONT_HERSHEY_SIMPLEX, boyut, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(kare, metin, konum, cv2.FONT_HERSHEY_SIMPLEX, boyut, renk, 2, cv2.LINE_AA)


def yuzu_ciz(kare, yuz, renk):
    x, y, w, h = yuz[0:4].astype(int).tolist()
    cv2.rectangle(kare, (x, y), (x + w, y + h), renk, 2)
    goz1, goz2 = yuz[4:6].astype(int).tolist(), yuz[6:8].astype(int).tolist()
    cv2.line(kare, goz1, goz2, renk, 2)


def paneli_ciz(kare, puan, kesintiler):
    renk = renk_sec(puan)
    yaz(kare, f"{puan:.0f}/100", (20, 50), renk, 1.4)
    cv2.rectangle(kare, (20, 65), (220, 80), (60, 60, 60), -1)
    cv2.rectangle(kare, (20, 65), (20 + int(2 * puan), 80), renk, -1)
    for i, (ad, kesinti) in enumerate(kesintiler.items()):
        yaz(kare, f"{ad}: -{kesinti:.0f}", (20, 110 + i * 25), boyut=0.55)


def durus_bozuk_mu(puan, kesintiler):
    # Yana egilme en fazla 15 puan dusurur, yani puan 85'te kalir. O yuzden sadece
    # toplam puana degil, tek bir hatanin kendi sinirinin yarisini gecmesine de bakiyoruz.
    return puan < UYARI_PUANI or any(
        kesinti >= KURALLAR[ad][2] / 2 for ad, kesinti in kesintiler.items())


def main():
    if not MODEL.exists():
        sys.exit(f"Yuz modeli bulunamadi: {MODEL.name} dosyasi bu klasorde olmali.")

    # OpenCV 5 model yuklenirken zararsiz bir uyari basiyor. Sadece gercek hatalari goster.
    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)

    print("Kamera aciliyor, birkac saniye surebilir...")
    kamera = cv2.VideoCapture(0)
    tamam, kare = kamera.read()
    if not tamam:
        kamera.release()
        sys.exit("Kamera acilamadi. Kamerayi kullanan baska bir program acik mi?")

    yukseklik, genislik = kare.shape[:2]
    dedektor = dedektor_olustur(genislik, yukseklik)

    # Pencere diger pencerelerin arkasinda kalmasin.
    cv2.namedWindow(PENCERE)
    cv2.setWindowProperty(PENCERE, cv2.WND_PROP_TOPMOST, 1)
    print("Hazir. Kamera penceresine tikla.  BOSLUK: kalibrasyon   Q: cikis")

    referans = None             # dogru durusun olcumleri
    kalibrasyon_basi = None     # None degilse su an kalibrasyon yapiliyor
    ornekler = []
    yumusak = None              # titremesi azaltilmis olcum
    bozuk_basi = None           # durus ne zaman bozuldu

    while True:
        tamam, kare = kamera.read()
        if not tamam:
            print("Kameradan goruntu gelmedi.")
            break
        kare = cv2.flip(kare, 1)  # ayna goruntusu
        simdi = time.monotonic()
        yuz = en_buyuk_yuz(dedektor, kare)
        alt_yazi = (20, yukseklik - 25)

        if yuz is None:
            yumusak = bozuk_basi = None
            yaz(kare, "Yuz bulunamadi", alt_yazi, SARI)
        else:
            olcum = yuzu_olc(yuz)
            # Ustel ortalama: yeni olcumun %20'si + eskinin %80'i
            yumusak = olcum if yumusak is None else YUMUSATMA * olcum + (1 - YUMUSATMA) * yumusak

            if kalibrasyon_basi is not None:
                ornekler.append(olcum)
                yuzu_ciz(kare, yuz, SARI)
                yaz(kare, "Dik otur, kipirdama...", alt_yazi, SARI)
            elif referans is None:
                yuzu_ciz(kare, yuz, BEYAZ)
                yaz(kare, "Dik otur ve BOSLUK tusuna bas", alt_yazi)
            else:
                puan, kesintiler = puanla(hatalari_bul(yumusak, referans))
                yuzu_ciz(kare, yuz, renk_sec(puan))
                paneli_ciz(kare, puan, kesintiler)
                if not durus_bozuk_mu(puan, kesintiler):
                    bozuk_basi = None
                elif bozuk_basi is None:
                    bozuk_basi = simdi
                elif simdi - bozuk_basi >= UYARI_GECIKMESI:
                    en_buyuk_hata = max(kesintiler, key=kesintiler.get)
                    yaz(kare, KURALLAR[en_buyuk_hata][3], alt_yazi, KIRMIZI, 0.9)

        if kalibrasyon_basi is not None and simdi - kalibrasyon_basi >= KALIBRASYON_SURESI:
            if len(ornekler) >= 10:
                # Ortanca (medyan), tek tuk hatali olcumlerden etkilenmez.
                referans = np.median(ornekler, axis=0)
            else:
                print("Kalibrasyon olmadi: yuz yeterince gorunmedi, tekrar dene.")
            kalibrasyon_basi = None

        cv2.imshow(PENCERE, kare)
        tus = cv2.waitKey(1) & 0xFF
        if tus in (ord("q"), ord("Q")) or cv2.getWindowProperty(PENCERE, cv2.WND_PROP_VISIBLE) < 1:
            break
        if tus == ord(" "):
            kalibrasyon_basi, ornekler, bozuk_basi = simdi, [], None

    kamera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Program Ctrl+C ile durduruldu.")
