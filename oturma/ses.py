"""Uyarı cümlelerini sesli okur (sesler/ klasöründeki hazır WAV dosyaları).

- Uyarı ilk çıkınca hemen okunur; ekranda kalırsa SES_TEKRAR_SURESI'nde bir tekrarlanır.
- Bir cümle bitmeden diğeri başlamaz.
- Uyarıdan sonra duruş düzelirse "Harika, böyle devam!" denir.

Hoparlörü denemek için: python -m oturma.ses
"""

import time
import wave

try:
    import winsound  # Python'la gelir, sadece Windows'ta vardır
except ImportError:
    winsound = None

from .ayarlar import OVGU_SURESI, SES_KLASORU, SES_TEKRAR_SURESI

ARA = 0.3  # iki cümle arasındaki sessizlik (saniye)


class Konusmaci:
    def __init__(self):
        self.sesler = self._sesleri_bul()  # uyarı adı -> (dosya yolu, süre)
        self.acik = bool(self.sesler)
        self.bitis = 0.0         # şu an çalan cümlenin biteceği an
        self.son_okunma = {}     # ekrandaki her uyarının en son okunduğu an
        self.ovgu_bekliyor = False
        self.iyi_basi = None     # duruş ne zamandan beri düzgün
        if not self.sesler:
            print("Ses dosyaları bulunamadı ya da bu sistemde çalınamıyor; program sessiz çalışacak.")

    @staticmethod
    def _sesleri_bul():
        sesler = {}
        if winsound is not None:
            for yol in SES_KLASORU.glob("*.wav"):
                with wave.open(str(yol)) as dosya:
                    sesler[yol.stem] = (str(yol), dosya.getnframes() / dosya.getframerate())
        return sesler

    def guncelle(self, simdi, uyarilar, durus_iyi):
        """Her karede çağrılır. uyarilar: şu an ekranda yazan uyarıların adları."""
        # Ekrandan kalkan uyarı unutulur; tekrar çıkarsa beklemeden okunur.
        self.son_okunma = {ad: an for ad, an in self.son_okunma.items() if ad in uyarilar}

        for ad in uyarilar:
            son = self.son_okunma.get(ad)
            sirasi_geldi = son is None or simdi - son >= SES_TEKRAR_SURESI
            if sirasi_geldi and self.oku(ad, simdi):
                self.son_okunma[ad] = simdi
                self.ovgu_bekliyor = True

        if not durus_iyi:
            self.iyi_basi = None
        elif self.ovgu_bekliyor:
            if self.iyi_basi is None:
                self.iyi_basi = simdi
            if simdi - self.iyi_basi >= OVGU_SURESI and self.oku("iyi", simdi):
                self.ovgu_bekliyor = False
                self.iyi_basi = None

    def oku(self, ad, simdi):
        """Cümleyi arka planda çalar. Ses kapalıysa ya da başka cümle çalıyorsa False."""
        if not self.acik or ad not in self.sesler or simdi < self.bitis:
            return False
        yol, sure = self.sesler[ad]
        winsound.PlaySound(yol, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        self.bitis = simdi + sure + ARA
        return True

    def ac_kapa(self):
        """Sesi açar ya da kapatır (S tuşu)."""
        self.acik = bool(self.sesler) and not self.acik
        if not self.acik:
            self.sustur()

    def sustur(self):
        """Çalan cümleyi hemen durdurur."""
        if self.sesler:
            winsound.PlaySound(None, 0)
        self.bitis = 0.0
        self.ovgu_bekliyor = False


if __name__ == "__main__":
    konusmaci = Konusmaci()
    for ad, (_, sure) in konusmaci.sesler.items():
        print(ad)
        konusmaci.oku(ad, time.monotonic())
        time.sleep(sure + ARA)
