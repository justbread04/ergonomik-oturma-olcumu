"""Pencere ve ekrandaki bütün çizimler.

Konumlar kamera görüntüsüne (640x480) göre verilir. Görüntü önce pencerenin boyutuna
büyütülür, yazılar sonra yazılır; böylece pencere büyüyünce yazılar bulanıklaşmaz.
"""

import cv2
import numpy as np

from .ayarlar import (BEYAZ, BOYUN_UYARI_YUZDESI, CAMGOBEGI, EN_AZ_UZAKLIK_CM, KIRMIZI, KURALLAR,
                      METINLER, PENCERE, SARI, UYARI_ZEMINI, YESIL)

SIYAH = (0, 0, 0)
YAZI_TIPI = cv2.FontFace("sans")  # Türkçe karakterleri yazabilir (OpenCV 5 gerekir)
KALINLIK = 600
SERIT_YUKSEKLIGI = 40
EN_COK_BUYUTME = 3


def puan_rengi(puan):
    if puan >= 80:
        return YESIL
    return SARI if puan >= 60 else KIRMIZI


class Ekran:
    def __init__(self, genislik, yukseklik):
        self.genislik, self.yukseklik = genislik, yukseklik
        self.olcek = 1.0
        self.tuval = None
        # Pencere büyütülebilir, en/boy oranı korunur ve diğer pencerelerin üstünde durur.
        cv2.namedWindow(PENCERE, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
        cv2.resizeWindow(PENCERE, genislik, yukseklik)
        cv2.setWindowProperty(PENCERE, cv2.WND_PROP_TOPMOST, 1)

    def yeni_kare(self, kare):
        """Kareyi pencere boyutuna büyütür; sonraki çizimler bunun üstüne yapılır."""
        _, _, pencere_g, pencere_y = cv2.getWindowImageRect(PENCERE)
        sigan = min(pencere_g / self.genislik, pencere_y / self.yukseklik)
        self.olcek = min(EN_COK_BUYUTME, max(1.0, sigan))
        self.tuval = cv2.resize(kare, None, fx=self.olcek, fy=self.olcek)

    def goster(self):
        """Kareyi gösterir. Basılan tuşu döndürür; pencere kapatıldıysa "q"."""
        cv2.imshow(PENCERE, self.tuval)
        tus = cv2.waitKey(1) & 0xFF
        if cv2.getWindowProperty(PENCERE, cv2.WND_PROP_VISIBLE) < 1:
            return "q"
        return "" if tus == 0xFF else chr(tus).lower()

    # --- Ekranın parçaları -------------------------------------------------------

    def yuz(self, yuz, renk):
        self.dikdortgen(yuz.x, yuz.y, yuz.x + yuz.w, yuz.y + yuz.h, renk, dolu=False)
        self.cizgi(*yuz.goz1, *yuz.goz2, renk)

    def boyun(self, boyun):
        """Ölçülen boynu dikey bir cetvel olarak çizer."""
        self.cizgi(boyun.x, boyun.ust, boyun.x, boyun.alt, CAMGOBEGI)
        for y in (boyun.ust, boyun.alt):
            self.cizgi(boyun.x - 12, y, boyun.x + 12, y, CAMGOBEGI)

    def ten_maskesi(self, maske):
        """Ten maskesini sağ üst köşede küçük resim olarak gösterir."""
        y1, y2 = self._p(10), self._p(130)
        genislik = max(1, round(maske.shape[1] * (y2 - y1) / maske.shape[0]))
        x2 = self.tuval.shape[1] - self._p(10)
        x1 = max(0, x2 - genislik)
        kucuk = cv2.resize(maske, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)
        self.tuval[y1:y2, x1:x2] = cv2.cvtColor(kucuk, cv2.COLOR_GRAY2BGR)
        cv2.rectangle(self.tuval, (x1, y1), (x2, y2), BEYAZ, 1)

    def panel(self, durus):
        """Sol üstteki koyu panel: puan, kesintiler, uzaklık ve görünen boyun."""
        sol, sag = 22, 233
        renk = puan_rengi(durus.puan)
        self.golge(10, 10, 245, 292)
        self.yazi(f"{durus.puan:.0f}/100", sol, 52, renk, 40)
        self.dikdortgen(sol, 64, sag, 76, (80, 80, 80))
        self.dikdortgen(sol, 64, sol + (sag - sol) * durus.puan / 100, 76, renk)

        y = 104
        for ad, kesinti in durus.kesintiler.items():
            kural = KURALLAR[ad]
            dusen = round(kesinti)
            self.satir(kural.etiket, f"{-dusen}/{kural.en_fazla}", sol, sag, y,
                       SARI if dusen > 0 else BEYAZ)
            y += 26

        self.cizgi(sol, y - 12, sag, y - 12, (120, 120, 120), 1)
        self.satir("Ekrana uzaklık", f"~{durus.cm:.0f} cm", sol, sag, y + 12,
                   KIRMIZI if durus.cm < EN_AZ_UZAKLIK_CM else BEYAZ)
        if durus.boyun_yuzde is None:
            deger, renk = "ölçülemiyor", SARI
        else:
            deger = f"%{durus.boyun_yuzde:.0f}"
            renk = KIRMIZI if durus.boyun_yuzde < BOYUN_UYARI_YUZDESI else BEYAZ
        self.satir("Görünen boyun", deger, sol, sag, y + 38, renk)

    def uyarilar(self, adlar):
        """Cümleleri alttan yukarı dizer: kırmızı şerit, beyaz yazı."""
        for sira, ad in enumerate(adlar):
            self.serit(METINLER[ad], sira, BEYAZ, UYARI_ZEMINI, 0.9)

    def bilgi(self, metin, renk=BEYAZ):
        self.serit(metin, 0, renk, SIYAH, 0.65)

    def ses_kapali(self):
        x1 = self.genislik - 145
        self.golge(x1, 140, self.genislik - 10, 166)
        self.yazi("Ses kapalı (S)", x1 + 10, 159, SARI, 16)

    # --- Temel çizimler ----------------------------------------------------------

    def yazi(self, metin, x, y, renk, boyut):
        """(x, y): yazının sol alt köşesi. boyut: harf yüksekliği."""
        cv2.putText(self.tuval, metin, (self._p(x), self._p(y)), renk, YAZI_TIPI,
                    self._p(boyut), KALINLIK)

    def satir(self, etiket, deger, sol, sag, y, renk):
        """Panel satırı: etiket solda, değer sağa yaslı."""
        self.yazi(etiket, sol, y, renk, 17)
        self.yazi(deger, sag - yazi_genisligi(deger, 17), y, renk, 17)

    def serit(self, metin, sira, renk, zemin, opaklik):
        """Alt kenarda boydan boya şerit. sira 0 en alttadır. Yazı ortalanır."""
        alt = self.yukseklik - sira * (SERIT_YUKSEKLIGI + 2)
        self.golge(0, alt - SERIT_YUKSEKLIGI, self.genislik, alt, zemin, opaklik)
        boyut = 24
        while boyut > 12 and yazi_genisligi(metin, boyut) > self.genislik - 30:
            boyut -= 1
        x = (self.genislik - yazi_genisligi(metin, boyut)) / 2
        self.yazi(metin, x, alt - 12, renk, boyut)

    def golge(self, x1, y1, x2, y2, renk=SIYAH, opaklik=0.65):
        """Yarı saydam zemin: arkadaki görüntü ne renk olursa olsun yazı okunur."""
        bolge = self.tuval[self._p(y1):self._p(y2), self._p(x1):self._p(x2)]
        zemin = np.full_like(bolge, renk)
        cv2.addWeighted(zemin, opaklik, bolge, 1 - opaklik, 0, dst=bolge)

    def dikdortgen(self, x1, y1, x2, y2, renk, dolu=True):
        cv2.rectangle(self.tuval, (self._p(x1), self._p(y1)), (self._p(x2), self._p(y2)),
                      renk, -1 if dolu else self._p(2))

    def cizgi(self, x1, y1, x2, y2, renk, kalinlik=2):
        cv2.line(self.tuval, (self._p(x1), self._p(y1)), (self._p(x2), self._p(y2)),
                 renk, self._p(kalinlik))

    def _p(self, deger):
        """Kamera görüntüsündeki konumu tuvaldeki piksele çevirir."""
        return round(float(deger) * self.olcek)


_genislikler = {}


def yazi_genisligi(metin, boyut):
    """Yazının genişliği. Her yazı bir kez ölçülür, sonra hatırlanır."""
    if (metin, boyut) not in _genislikler:
        bos = np.zeros((8, 8, 3), np.uint8)
        (bitis_x, _), _ = cv2.putText(bos, metin, (0, 8), BEYAZ, YAZI_TIPI, boyut, KALINLIK)
        _genislikler[metin, boyut] = bitis_x
    return _genislikler[metin, boyut]
