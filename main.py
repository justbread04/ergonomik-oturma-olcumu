"""Ergonomik Oturma Olcumu.  BOSLUK: kalibrasyon   M: ten maskesi   Q: cikis

Not: cv2.putText Turkce karakterleri duzgun yazmayabilir, ekrandaki yazilar bu yuzden
Turkce karaktersiz.
"""

import sys
import time
from pathlib import Path

import cv2
import numpy as np

from boyun import boyun_ciz, boyun_olc, maskeyi_koy
from puanlama import KURALLAR, hatalari_bul, puanla, uzaklik_cm, yuzu_olc

MODEL = Path(__file__).parent / "face_detection_yunet_2023mar.onnx"
PENCERE = "Ergonomik Oturma Olcumu"
KALIBRASYON_SURESI = 3.0  # saniye
UYARI_GECIKMESI = 3.0     # durus bu kadar saniye bozuk kalirsa uyar
UYARI_PUANI = 80          # bu puanin altina "bozuk" diyoruz
YUMUSATMA = 0.2           # 0-1: kucukse puan daha sakin, buyukse daha hizli degisir
# Gorunen boyun, kalibrasyondakinin bu yuzdesinin altina inerse "boynunu one uzatma"
# uyarisi verilir. 21 Aralik boyun testi: dik %125-140, hafif uzatma %104,
# kaplumbaga boyun %29-32. %60, kalibrasyon biraz kotu yapilsa bile ikisini ayirir.
BOYUN_UYARI_YUZDESI = 60
EN_KISA_REFERANS_BOYUN = 0.05  # kalibrasyonda boyun bundan kisaysa (gorunmuyorsa) olcme

YESIL, SARI, KIRMIZI, BEYAZ = (80, 200, 80), (0, 200, 255), (60, 60, 230), (255, 255, 255)
CAMGOBEGI = (255, 200, 0)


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


def paneli_ciz(kare, puan, kesintiler, cm, boyun_yuzde):
    renk = renk_sec(puan)
    yaz(kare, f"{puan:.0f}/100", (20, 50), renk, 1.4)
    cv2.rectangle(kare, (20, 65), (220, 80), (60, 60, 60), -1)
    cv2.rectangle(kare, (20, 65), (20 + int(2 * puan), 80), renk, -1)
    for i, (ad, kesinti) in enumerate(kesintiler.items()):
        etiket, agirlik = KURALLAR[ad][0], KURALLAR[ad][3]
        yaz(kare, f"{etiket}: -{kesinti:.0f}/{agirlik}", (20, 110 + i * 25), boyut=0.55)
    satir = 110 + len(kesintiler) * 25 + 10
    yaz(kare, f"Ekrana uzaklik: ~{cm:.0f} cm", (20, satir), boyut=0.55)
    metin = "olculemiyor" if boyun_yuzde is None else f"%{boyun_yuzde:.0f}"
    boyun_rengi = KIRMIZI if boyun_yuzde is not None and boyun_yuzde < BOYUN_UYARI_YUZDESI else CAMGOBEGI
    yaz(kare, f"Gorunen boyun: {metin}", (20, satir + 25), boyun_rengi, 0.55)


def durus_bozuk_mu(puan, kesintiler):
    # Bazi hatalar en fazla 10-15 puan dusurur, yani puan 85-90'da kalir. O yuzden sadece
    # toplam puana degil, tek bir hatanin kendi sinirinin yarisini gecmesine de bakiyoruz.
    return puan < UYARI_PUANI or any(
        kesinti >= KURALLAR[ad][3] / 2 for ad, kesinti in kesintiler.items())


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
    # WINDOW_NORMAL: pencere kenarindan cekilerek ya da buyut dugmesiyle buyutulebilir,
    # goruntu de onunla buyur. KEEPRATIO: goruntu sundurulmez, en/boy orani korunur.
    # Goruntu yine 640x480 islenir, sadece gosterirken buyutulur.
    cv2.namedWindow(PENCERE, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
    cv2.resizeWindow(PENCERE, genislik, yukseklik)
    cv2.setWindowProperty(PENCERE, cv2.WND_PROP_TOPMOST, 1)
    print("Hazir. Kamera penceresine tikla.  BOSLUK: kalibrasyon   M: ten maskesi   Q: cikis")

    referans = None             # dogru durusun olcumleri
    kalibrasyon_basi = None     # None degilse su an kalibrasyon yapiliyor
    ornekler = []
    yumusak = None              # titremesi azaltilmis olcum
    bozuk_basi = None           # durus ne zaman bozuldu
    ref_boyun = None            # kalibrasyondaki gorunen boyun orani
    boyun_ornekleri = []
    boyun_yumusak = None
    boyun_kisa_basi = None      # boyun ne zamandan beri kisa
    maske_goster = False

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
            yumusak = bozuk_basi = boyun_yumusak = boyun_kisa_basi = None
            yaz(kare, "Yuz bulunamadi", alt_yazi, SARI)
        else:
            olcum = yuzu_olc(yuz)
            # Ustel ortalama: yeni olcumun %20'si + eskinin %80'i
            yumusak = olcum if yumusak is None else YUMUSATMA * olcum + (1 - YUMUSATMA) * yumusak
            # Boyun, ustune bir sey cizilmeden once olculmeli (cizgiler renkleri bozar).
            boyun = boyun_olc(kare, yuz)
            if boyun is not None:
                boyun_yumusak = (boyun["oran"] if boyun_yumusak is None else
                                 YUMUSATMA * boyun["oran"] + (1 - YUMUSATMA) * boyun_yumusak)
                boyun_ciz(kare, boyun, CAMGOBEGI)
                if maske_goster:
                    maskeyi_koy(kare, boyun)

            if kalibrasyon_basi is not None:
                ornekler.append(olcum)
                if boyun is not None:
                    boyun_ornekleri.append(boyun["oran"])
                yuzu_ciz(kare, yuz, SARI)
                yaz(kare, "Dik otur, kipirdama...", alt_yazi, SARI)
            elif referans is None:
                yuzu_ciz(kare, yuz, BEYAZ)
                yaz(kare, "Dik otur ve BOSLUK tusuna bas", alt_yazi)
            else:
                puan, kesintiler = puanla(hatalari_bul(yumusak, referans))
                boyun_yuzde = (None if ref_boyun is None or boyun_yumusak is None
                               else 100 * boyun_yumusak / ref_boyun)
                yuzu_ciz(kare, yuz, renk_sec(puan))
                paneli_ciz(kare, puan, kesintiler, uzaklik_cm(yuz, genislik), boyun_yuzde)
                if not durus_bozuk_mu(puan, kesintiler):
                    bozuk_basi = None
                elif bozuk_basi is None:
                    bozuk_basi = simdi
                elif simdi - bozuk_basi >= UYARI_GECIKMESI:
                    en_buyuk_hata = max(kesintiler, key=kesintiler.get)
                    yaz(kare, KURALLAR[en_buyuk_hata][4], alt_yazi, KIRMIZI, 0.9)

                # Ekstra uyari: puandan bagimsiz, gorunen boyun kisaldiysa.
                if boyun_yuzde is None or boyun_yuzde >= BOYUN_UYARI_YUZDESI:
                    boyun_kisa_basi = None
                elif boyun_kisa_basi is None:
                    boyun_kisa_basi = simdi
                elif simdi - boyun_kisa_basi >= UYARI_GECIKMESI:
                    yaz(kare, "Boynunu one uzatma! (kaplumbaga boyun)",
                        (20, yukseklik - 65), KIRMIZI, 0.9)

        if kalibrasyon_basi is not None and simdi - kalibrasyon_basi >= KALIBRASYON_SURESI:
            if len(ornekler) >= 10:
                # Ortanca (medyan), tek tuk hatali olcumlerden etkilenmez.
                referans = np.median(ornekler, axis=0)
                ref_boyun = np.median(boyun_ornekleri) if len(boyun_ornekleri) >= 10 else None
                if ref_boyun is not None and ref_boyun < EN_KISA_REFERANS_BOYUN:
                    ref_boyun = None
                if ref_boyun is None:
                    print("Boyun gorunmedi (yaka, sac ya da isik?). Boyun uyarisi kapali.")
            else:
                print("Kalibrasyon olmadi: yuz yeterince gorunmedi, tekrar dene.")
            kalibrasyon_basi = None

        cv2.imshow(PENCERE, kare)
        tus = cv2.waitKey(1) & 0xFF
        if tus in (ord("q"), ord("Q")) or cv2.getWindowProperty(PENCERE, cv2.WND_PROP_VISIBLE) < 1:
            break
        if tus == ord(" "):
            kalibrasyon_basi, ornekler, bozuk_basi = simdi, [], None
            boyun_ornekleri, boyun_kisa_basi = [], None
        if tus in (ord("m"), ord("M")):
            maske_goster = not maske_goster

    kamera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Program Ctrl+C ile durduruldu.")
