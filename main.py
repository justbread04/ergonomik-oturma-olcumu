"""Ergonomik Oturma Olcumu.  BOSLUK: kalibrasyon   M: ten maskesi   S: ses   Q: cikis

Ekrandaki yazilar OpenCV 5'in yazi tipi destegiyle (cv2.FontFace) Turkce karakterli
yazilir. Eski OpenCV surumlerinde Turkce karakterler yerine soru isareti cikabilir.
"""

import sys
import time
from pathlib import Path

import cv2
import numpy as np

from boyun import boyun_ciz, boyun_olc, maskeyi_koy
from puanlama import KURALLAR, hatalari_bul, puanla, uzaklik_cm, yuzu_olc
from ses import Konusmaci
from uyarilar import METINLER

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

try:
    YAZI_TIPI = cv2.FontFace("sans")  # OpenCV 5: Turkce karakterleri yazabilen yazi tipi
except (AttributeError, cv2.error):
    YAZI_TIPI = None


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
    """Yazinin altina siyah bir kenar cizer, boylece yazi her arka planda okunur.

    Yazi pencereye sigmiyorsa kucultulur.
    """
    if YAZI_TIPI is None:
        cv2.putText(kare, metin, konum, cv2.FONT_HERSHEY_SIMPLEX, boyut, (0, 0, 0), 5, cv2.LINE_AA)
        cv2.putText(kare, metin, konum, cv2.FONT_HERSHEY_SIMPLEX, boyut, renk, 2, cv2.LINE_AA)
        return
    x, y = konum
    piksel = int(boyut * 30)
    while piksel > 10 and _genislik(metin, piksel) > kare.shape[1] - x - 10:
        piksel -= 1
    kenar = 2 if piksel >= 20 else 1
    for dx, dy in ((-kenar, 0), (kenar, 0), (0, -kenar), (0, kenar),
                   (-kenar, -kenar), (kenar, kenar), (-kenar, kenar), (kenar, -kenar)):
        cv2.putText(kare, metin, (x + dx, y + dy), (0, 0, 0), YAZI_TIPI, piksel, 700)
    cv2.putText(kare, metin, konum, renk, YAZI_TIPI, piksel, 700)


_genislikler = {}


def _genislik(metin, piksel):
    """Yazinin piksel genisligi. Bir kez olculur, sonra hatirlanir."""
    if (metin, piksel) not in _genislikler:
        bos = np.zeros((piksel * 2, 8, 3), np.uint8)
        son_x = cv2.putText(bos, metin, (0, piksel), (0, 0, 0), YAZI_TIPI, piksel, 700)[0][0]
        _genislikler[(metin, piksel)] = son_x
    return _genislikler[(metin, piksel)]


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
    yaz(kare, f"Ekrana uzaklık: ~{cm:.0f} cm", (20, satir), boyut=0.55)
    metin = "ölçülemiyor" if boyun_yuzde is None else f"%{boyun_yuzde:.0f}"
    boyun_rengi = KIRMIZI if boyun_yuzde is not None and boyun_yuzde < BOYUN_UYARI_YUZDESI else CAMGOBEGI
    yaz(kare, f"Görünen boyun: {metin}", (20, satir + 25), boyun_rengi, 0.55)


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
    print("Hazir. Kamera penceresine tikla.  BOSLUK: kalibrasyon   M: ten maskesi   S: ses   Q: cikis")
    konusmaci = Konusmaci()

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
            yaz(kare, "Yüz bulunamadı", alt_yazi, SARI)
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
                yaz(kare, "Dik otur, kıpırdama...", alt_yazi, SARI)
            elif referans is None:
                yuzu_ciz(kare, yuz, BEYAZ)
                yaz(kare, "Dik otur ve BOŞLUK tuşuna bas", alt_yazi)
            else:
                puan, kesintiler = puanla(hatalari_bul(yumusak, referans))
                boyun_yuzde = (None if ref_boyun is None or boyun_yumusak is None
                               else 100 * boyun_yumusak / ref_boyun)
                yuzu_ciz(kare, yuz, renk_sec(puan))
                paneli_ciz(kare, puan, kesintiler, uzaklik_cm(yuz, genislik), boyun_yuzde)
                aktif_uyarilar = []
                bozuk = durus_bozuk_mu(puan, kesintiler)
                if not bozuk:
                    bozuk_basi = None
                elif bozuk_basi is None:
                    bozuk_basi = simdi
                elif simdi - bozuk_basi >= UYARI_GECIKMESI:
                    en_buyuk_hata = max(kesintiler, key=kesintiler.get)
                    yaz(kare, METINLER[en_buyuk_hata], alt_yazi, KIRMIZI, 0.8)
                    aktif_uyarilar.append(en_buyuk_hata)

                # Ekstra uyari: puandan bagimsiz, gorunen boyun kisaldiysa (kaplumbaga boyun).
                boyun_kisa = boyun_yuzde is not None and boyun_yuzde < BOYUN_UYARI_YUZDESI
                if not boyun_kisa:
                    boyun_kisa_basi = None
                elif boyun_kisa_basi is None:
                    boyun_kisa_basi = simdi
                elif simdi - boyun_kisa_basi >= UYARI_GECIKMESI:
                    yaz(kare, METINLER["boyun_uzatma"], (20, yukseklik - 60), KIRMIZI, 0.8)
                    aktif_uyarilar.append("boyun_uzatma")

                konusmaci.guncelle(simdi, aktif_uyarilar, not bozuk and not boyun_kisa)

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

        if konusmaci.calisiyor and not konusmaci.acik:
            yaz(kare, "Ses kapalı (S)", (genislik - 150, yukseklik - 100), SARI, 0.5)
        cv2.imshow(PENCERE, kare)
        tus = cv2.waitKey(1) & 0xFF
        if tus in (ord("q"), ord("Q")) or cv2.getWindowProperty(PENCERE, cv2.WND_PROP_VISIBLE) < 1:
            break
        if tus == ord(" "):
            kalibrasyon_basi, ornekler, bozuk_basi = simdi, [], None
            boyun_ornekleri, boyun_kisa_basi = [], None
        if tus in (ord("m"), ord("M")):
            maske_goster = not maske_goster
        if tus in (ord("s"), ord("S")):
            print("Ses " + ("acildi." if konusmaci.ac_kapa() else "kapatildi."))

    konusmaci.sustur()
    kamera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Program Ctrl+C ile durduruldu.")
