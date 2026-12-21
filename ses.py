"""Hatali durusta uyari cumlelerini sesli okur (sesler/ klasorundeki WAV dosyalari).

Kurallar:
- Bir uyari ekranda ilk cikinca hemen okunur.
- Ayni uyari ekranda kalmaya devam ederse en fazla TEKRAR_SURESI saniyede bir tekrar okunur.
- Bir cumle bitmeden digeri baslamaz.
- Uyari verildikten sonra durus IYI_SURESI saniye duzgun kalirsa "Harika, boyle devam!" denir.
"""

import sys
import wave
from pathlib import Path

try:
    import winsound  # Python'la gelir, sadece Windows'ta var
except ImportError:
    winsound = None

KLASOR = Path(__file__).parent / "sesler"
TEKRAR_SURESI = 30.0
IYI_SURESI = 2.0
ARA = 0.3  # iki cumle arasina birakilan kisa sessizlik (saniye)


class Konusmaci:
    def __init__(self, acik=True):
        self.sesler = {}  # uyari adi -> (dosya yolu, sure)
        if winsound is not None:
            for dosya in KLASOR.glob("*.wav"):
                with wave.open(str(dosya)) as w:
                    self.sesler[dosya.stem] = (str(dosya), w.getnframes() / w.getframerate())
        self.calisiyor = bool(self.sesler)
        self.acik = acik and self.calisiyor
        self.bitis = 0.0          # su an calan cumlenin bitecegi an
        self.son_okunma = {}      # ekrandaki her uyarinin en son okundugu an
        self.ovgu_bekliyor = False
        self.iyi_basi = None
        if not self.calisiyor:
            print("Ses dosyalari bulunamadi ya da bu sistemde ses calinamiyor; program sessiz calisacak.")

    def _cal(self, ad, simdi):
        if not self.acik or ad not in self.sesler or simdi < self.bitis:
            return False
        yol, sure = self.sesler[ad]
        # SND_ASYNC: ses arka planda calar, kamera goruntusu donmaz.
        winsound.PlaySound(yol, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        self.bitis = simdi + sure + ARA
        return True

    def guncelle(self, simdi, aktif_uyarilar, durus_iyi):
        """Her karede cagrilir.

        aktif_uyarilar: su an ekranda kirmizi yazan uyarilarin adlari
        durus_iyi: hicbir hata yokken True
        """
        # Ekrandan kalkan uyarilar unutulur; tekrar cikarlarsa hemen okunurlar.
        for ad in list(self.son_okunma):
            if ad not in aktif_uyarilar:
                del self.son_okunma[ad]

        for ad in aktif_uyarilar:
            son = self.son_okunma.get(ad)
            if (son is None or simdi - son >= TEKRAR_SURESI) and self._cal(ad, simdi):
                self.son_okunma[ad] = simdi
                self.ovgu_bekliyor = True

        if not durus_iyi or aktif_uyarilar:
            self.iyi_basi = None
        elif self.ovgu_bekliyor:
            if self.iyi_basi is None:
                self.iyi_basi = simdi
            elif simdi - self.iyi_basi >= IYI_SURESI and self._cal("iyi", simdi):
                self.ovgu_bekliyor = False
                self.iyi_basi = None

    def sustur(self):
        """Calan cumleyi hemen durdurur (program kapanirken)."""
        if self.calisiyor:
            winsound.PlaySound(None, 0)

    def ac_kapa(self):
        """Sesi acar ya da kapatir. Kapatinca calan cumle de susar."""
        if not self.calisiyor:
            return False
        self.acik = not self.acik
        if not self.acik:
            winsound.PlaySound(None, 0)
            self.bitis = 0.0
            self.ovgu_bekliyor = False
        return self.acik


if __name__ == "__main__":
    # Hizli deneme: python ses.py  -> tum cumleleri sirayla okur
    import time
    k = Konusmaci()
    for ad, (_, sure) in k.sesler.items():
        print(ad)
        k._cal(ad, 0)
        time.sleep(sure + ARA)
    sys.exit(0)
