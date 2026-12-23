"""Çenenin altında görünen boyun uzunluğunu ten rengi segmentasyonuyla ölçer.

Kamera boynu yandan göremez. Ama boyun öne uzatılınca (kaplumbağa boyun) çene öne ve
aşağı gelir, önden bakınca görünen boyun kısalır. Bu dosya o kısalmayı ölçer:

1. Ten rengi örneği : yüzün ortasından alınır.
2. Renk uzayı       : BGR -> YCrCb. Işık en çok Y'yi (parlaklık) değiştirir, bu yüzden
                      ten kararı Cr ve Cb'ye (renk) göre verilir.
3. Eşikleme         : çenenin altındaki şeritte rengi örneğe yakın pikseller "ten" olur.
4. Morfoloji        : açma küçük gürültüleri siler, kapama küçük delikleri doldurur.
5. Satır tarama     : aşağı inilerek boynun bittiği yer (yaka) bulunur.
"""

from dataclasses import dataclass

import cv2
import numpy as np

ARAMA_DERINLIGI = 1.5       # çenenin altında yüz yüksekliğinin kaç katı kadar aranır
SERIT_GENISLIGI = 0.4       # aranan şeridin genişliği (yüz genişliğine oran)
SATIR_ESIGI = 0.5           # satırın en az bu kadarı ten ise satır "ten" sayılır
BOSLUK_ORANI = 0.08         # çene gölgesi gibi kısa kesintiler atlanır (yüz yüksekliğine oran)
EN_KARANLIK = 40            # bundan karanlık piksellerde renk bilgisi güvenilmez
TOLERANS_ARALIGI = (8, 20)  # Cr/Cb'de ten renginden izin verilen en az ve en çok sapma


@dataclass
class Boyun:
    oran: float  # boyun uzunluğu / yüz yüksekliği
    x: int       # çizmek için: şeridin ortası
    ust: int     # boynun başladığı ve bittiği satır
    alt: int
    maske: np.ndarray  # şeridin ten maskesi (beyaz = ten)


def boyun_olc(kare, yuz):
    """Boynu ölçer, ölçemezse None döndürür. Kareye bir şey çizilmeden önce çağrılmalı."""
    if yuz.w <= 0 or yuz.h <= 0:
        return None
    bulanik = cv2.GaussianBlur(kare, (5, 5), 0)  # tek tek piksellerdeki gürültüyü azaltır
    ycrcb = cv2.cvtColor(bulanik, cv2.COLOR_BGR2YCrCb)

    ten = _ten_rengi(ycrcb, yuz)
    if ten is None:
        return None

    # Aranacak şerit: çenenin (yüz kutusunun alt kenarı) hemen altı, ağız hizası.
    yukseklik, genislik = kare.shape[:2]
    orta = yuz.agiz_ortasi[0]
    yari = SERIT_GENISLIGI / 2 * yuz.w
    cene = yuz.y + yuz.h
    x1, x2 = int(max(0, orta - yari)), int(min(genislik, orta + yari))
    ust, alt = int(max(0, cene)), int(min(yukseklik, cene + ARAMA_DERINLIGI * yuz.h))
    if alt - ust < 5 or x2 - x1 < 5:
        return None

    maske = _ten_maskesi(ycrcb[ust:alt, x1:x2], *ten)
    uzunluk = _boyun_uzunlugu(maske, en_fazla_bosluk=max(3, int(BOSLUK_ORANI * yuz.h)))
    return Boyun(uzunluk / yuz.h, (x1 + x2) // 2, ust, ust + uzunluk, maske)


def _ten_rengi(ycrcb, yuz):
    """Gözlerle ağız arasından ten renginin (Cr, Cb) ortancasını ve toleransını bulur."""
    goz_y, agiz_y = yuz.goz_ortasi[1], yuz.agiz_ortasi[1]
    yukseklik, genislik = ycrcb.shape[:2]
    x1 = int(max(0, min(yuz.goz1[0], yuz.goz2[0])))
    x2 = int(min(genislik, max(yuz.goz1[0], yuz.goz2[0])))
    y1 = int(max(0, goz_y + 0.3 * (agiz_y - goz_y)))
    y2 = int(min(yukseklik, agiz_y - 0.15 * (agiz_y - goz_y)))
    if x2 - x1 < 3 or y2 - y1 < 3:
        return None

    pikseller = ycrcb[y1:y2, x1:x2].reshape(-1, 3)
    pikseller = pikseller[pikseller[:, 0] > EN_KARANLIK]
    if len(pikseller) < 20:
        return None
    renkler = pikseller[:, 1:].astype(float)
    return np.median(renkler, axis=0), np.clip(3 * renkler.std(axis=0), *TOLERANS_ARALIGI)


def _ten_maskesi(serit, renk, tolerans):
    """Ten rengine yakın pikselleri beyaz (255), diğerlerini siyah (0) yapar."""
    renk_yakin = (np.abs(serit[..., 1:] - renk) <= tolerans).all(axis=2)
    yeterince_aydinlik = serit[..., 0] > EN_KARANLIK
    maske = (renk_yakin & yeterince_aydinlik).astype(np.uint8) * 255

    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek)
    return cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek)


def _boyun_uzunlugu(maske, en_fazla_bosluk):
    """Yukarıdan aşağı iner; kısa boşlukları atlar, uzun boşlukta boyun bitmiştir."""
    ten_satirlari = (maske > 0).mean(axis=1) >= SATIR_ESIGI
    uzunluk = bosluk = 0
    for satir, ten_mi in enumerate(ten_satirlari, start=1):
        if ten_mi:
            uzunluk, bosluk = satir, 0
        else:
            bosluk += 1
            if bosluk > en_fazla_bosluk:
                break
    return uzunluk
