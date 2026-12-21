"""Cenenin altinda gorunen boyun uzunlugunu ten rengi segmentasyonu ile olcer.

Kamera boynu yandan goremez. Ama boyun one uzatildiginda (kaplumbaga boyun) cene one
ve asagi gelir; onden bakinca cenenin altinda gorunen boyun kisalir. Bu modul o
kisalmayi olcer. Hazir model yok, dersteki klasik tekniklerle:

1. Ten rengi ornegi: yuzun ortasindan (gozlerle agiz arasi) renk alinir.
2. Renk uzayi: BGR -> YCrCb. Isik degisimi en cok Y'yi (parlaklik) etkiler, Cr ve Cb
   (renk) daha kararlidir. Bu yuzden ten kararini Cr ve Cb'ye gore veririz.
3. Esikleme: cenenin altindaki seritte rengi ornege yakin pikseller "ten" olur.
4. Morfoloji: acma (kucuk gurultuleri siler) + kapama (kucuk delikleri doldurur).
5. Satir tarama: ten olan satirlar boyunca asagi inilir, boynun bittigi yer (yaka) bulunur.
"""

import cv2
import numpy as np

ARAMA_DERINLIGI = 1.5   # cenenin altinda, yuz yuksekliginin kac kati kadar aranir
SERIT_GENISLIGI = 0.4   # boyun seridinin genisligi (yuz genisligine oran)
SATIR_ESIGI = 0.5       # bir satirin "ten" sayilmasi icin gereken ten piksel orani
BOSLUK_ORANI = 0.08     # cene golgesi gibi kisa kesintiler atlanir (yuz yuksekligine oran)
EN_KARANLIK = 40        # bundan karanlik piksellerde renk bilgisi guvenilmez
TOLERANS_ARALIGI = (8, 20)  # Cr/Cb esik araligi (renk birimi)


def ten_rengi_ornegi(ycrcb, yuz):
    """Gozlerle agiz arasindaki bolgeden ten renginin Cr/Cb ortancasini ve sapmasini alir."""
    goz1_x, goz1_y, goz2_x, goz2_y = yuz[4:8]
    goz_y = (goz1_y + goz2_y) / 2
    agiz_y = (yuz[11] + yuz[13]) / 2
    yukseklik, genislik = ycrcb.shape[:2]
    x1 = int(max(0, min(goz1_x, goz2_x)))
    x2 = int(min(genislik, max(goz1_x, goz2_x)))
    y1 = int(max(0, goz_y + 0.3 * (agiz_y - goz_y)))
    y2 = int(min(yukseklik, agiz_y - 0.15 * (agiz_y - goz_y)))
    if x2 - x1 < 3 or y2 - y1 < 3:
        return None
    pikseller = ycrcb[y1:y2, x1:x2].reshape(-1, 3)
    pikseller = pikseller[pikseller[:, 0] > EN_KARANLIK]
    if len(pikseller) < 20:
        return None
    renk = pikseller[:, 1:].astype(float)
    return np.median(renk, axis=0), renk.std(axis=0)


def boyun_olc(kare, yuz):
    """Gorunen boyun uzunlugunu olcer.

    Dondurur: None (olculemedi) ya da sozluk:
      oran  -> boyun uzunlugu / yuz yuksekligi (kameraya yaklasmak bunu degistirmez)
      ust, alt, x1, x2 -> ekrana cizmek icin boyun seridinin konumu
      maske -> seridin ten maskesi (sunumda gostermek icin)
      kesik -> boyun goruntunun alt kenarina kadar uzaniyor mu
    """
    yukseklik, genislik = kare.shape[:2]
    x, y, w, h = (float(d) for d in yuz[0:4])
    if w <= 0 or h <= 0:
        return None

    # Kucuk bir bulaniklastirma, tek tek piksellerdeki gurultuyu azaltir.
    ycrcb = cv2.cvtColor(cv2.GaussianBlur(kare, (5, 5), 0), cv2.COLOR_BGR2YCrCb)
    ornek = ten_rengi_ornegi(ycrcb, yuz)
    if ornek is None:
        return None
    merkez, sapma = ornek
    tolerans = np.clip(3 * sapma, *TOLERANS_ARALIGI)

    # Arama seridi: cenenin (yuz kutusunun alt kenari) hemen altinda, agzin hizasinda.
    agiz_x = (yuz[10] + yuz[12]) / 2
    x1 = int(max(0, agiz_x - SERIT_GENISLIGI / 2 * w))
    x2 = int(min(genislik, agiz_x + SERIT_GENISLIGI / 2 * w))
    ust = int(max(0, y + h))
    alt = int(min(yukseklik, y + h + ARAMA_DERINLIGI * h))
    if alt - ust < 5 or x2 - x1 < 5:
        return None

    serit = ycrcb[ust:alt, x1:x2].astype(np.int16)
    ten = ((np.abs(serit[..., 1] - merkez[0]) <= tolerans[0])
           & (np.abs(serit[..., 2] - merkez[1]) <= tolerans[1])
           & (serit[..., 0] > EN_KARANLIK))
    maske = ten.astype(np.uint8) * 255
    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek)

    # Yukaridan asagi: kisa kesintileri (golge) atla, uzun kesintide boyun bitmistir.
    ten_satirlar = (maske > 0).mean(axis=1) >= SATIR_ESIGI
    izin_verilen_bosluk = max(3, int(BOSLUK_ORANI * h))
    son_ten_satiri, bosluk = -1, 0
    for i, satir_ten_mi in enumerate(ten_satirlar):
        if satir_ten_mi:
            son_ten_satiri, bosluk = i, 0
        else:
            bosluk += 1
            if bosluk > izin_verilen_bosluk:
                break
    uzunluk = son_ten_satiri + 1

    return {
        "oran": uzunluk / h,
        "ust": ust, "alt": ust + uzunluk, "x1": x1, "x2": x2,
        "maske": maske,
        "kesik": ust + uzunluk >= yukseklik - 1,
    }


def boyun_ciz(kare, boyun, renk):
    """Olculen boyun uzunlugunu yuzun altinda dikey bir cetvel olarak cizer."""
    orta = (boyun["x1"] + boyun["x2"]) // 2
    cv2.line(kare, (orta, boyun["ust"]), (orta, boyun["alt"]), renk, 2)
    for y in (boyun["ust"], boyun["alt"]):
        cv2.line(kare, (orta - 12, y), (orta + 12, y), renk, 2)


def maskeyi_koy(kare, boyun, yukseklik=120):
    """Ten maskesini sag ust koseye kucuk resim olarak koyar (M tusu)."""
    maske = boyun["maske"]
    if maske.size == 0:
        return
    olcek = yukseklik / maske.shape[0]
    kucuk = cv2.resize(maske, (max(1, int(maske.shape[1] * olcek)), yukseklik),
                       interpolation=cv2.INTER_NEAREST)
    kucuk = cv2.cvtColor(kucuk, cv2.COLOR_GRAY2BGR)
    h, w = kucuk.shape[:2]
    x0 = kare.shape[1] - w - 10
    if x0 < 0 or h + 10 > kare.shape[0]:
        return
    kare[10:10 + h, x0:x0 + w] = kucuk
    cv2.rectangle(kare, (x0, 10), (x0 + w, 10 + h), (255, 255, 255), 1)
