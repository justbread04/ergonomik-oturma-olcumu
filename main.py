"""Ergonomik Oturma Ölçümü: oturuşunu kamerayla izler ve 100 üzerinden puanlar.

Tuşlar:  BOŞLUK kalibrasyon   M ten maskesi   S ses   Q çıkış

Her karede yapılanlar:
    1. Yüzü bul              (oturma/yuz.py)
    2. Boynu ölç             (oturma/boyun.py)
    3. Duruşu değerlendir    (oturma/takip.py, oturma/puanlama.py)
    4. Ekrana çiz, seslendir (oturma/ekran.py, oturma/ses.py)

Ayarlar ve uyarı cümleleri: oturma/ayarlar.py
"""

import time

import cv2

from oturma.ayarlar import BEYAZ, SARI
from oturma.boyun import boyun_olc
from oturma.ekran import Ekran, puan_rengi
from oturma.puanlama import uzaklik_cm
from oturma.ses import Konusmaci
from oturma.takip import DurusTakibi
from oturma.yuz import YuzBulucu, kamera_ac, kare_oku


def main():
    kamera, genislik, yukseklik = kamera_ac()
    yuz_bulucu = YuzBulucu(genislik, yukseklik)
    ekran = Ekran(genislik, yukseklik)
    takip = DurusTakibi()
    konusmaci = Konusmaci()
    maske_goster = False
    print("Hazır. Kamera penceresine tıkla.")
    print("BOŞLUK: kalibrasyon   M: ten maskesi   S: ses   Q: çıkış")

    while True:
        kare = kare_oku(kamera)
        if kare is None:
            print("Kameradan görüntü gelmedi.")
            break
        simdi = time.monotonic()

        # Ölç
        yuz = yuz_bulucu.bul(kare)
        boyun = boyun_olc(kare, yuz) if yuz is not None else None
        kalibrasyonda = takip.kalibrasyonda
        durus = takip.guncelle(simdi, yuz, boyun)

        # Çiz
        ekran.yeni_kare(kare)
        if boyun is not None:
            ekran.boyun(boyun)
            if maske_goster:
                ekran.ten_maskesi(boyun.maske)

        if yuz is None:
            ekran.bilgi("Yüz bulunamadı", SARI)
        elif kalibrasyonda:
            ekran.yuz(yuz, SARI)
            ekran.bilgi("Dik otur, kıpırdama...", SARI)
        elif durus is None:
            ekran.yuz(yuz, BEYAZ)
            ekran.bilgi("Dik otur ve BOŞLUK tuşuna bas")
        else:
            ekran.yuz(yuz, puan_rengi(durus.puan))
            ekran.panel(durus, uzaklik_cm(yuz, genislik))
            ekran.uyarilar(durus.uyarilar)
            konusmaci.guncelle(simdi, durus.uyarilar, durus.iyi)

        if not konusmaci.acik:
            ekran.ses_kapali()

        # Tuşlar
        tus = ekran.goster()
        if tus == "q":
            break
        elif tus == " ":
            takip.kalibrasyonu_baslat(simdi)
        elif tus == "m":
            maske_goster = not maske_goster
        elif tus == "s":
            konusmaci.ac_kapa()

    konusmaci.sustur()
    kamera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Program Ctrl+C ile durduruldu.")
