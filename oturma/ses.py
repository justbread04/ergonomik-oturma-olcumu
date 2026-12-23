"""Uyarı cümlelerini sesli okur (sesler/ klasöründeki hazır WAV dosyaları).

- Yazı ve ses birlikte başlar: ekrana hangi cümle geliyorsa o anda o okunur.
- İki uyarı birden varsa sırayla gelirler; ikincinin yazısı da kendi sesiyle çıkar.
- Ekranda kalan uyarı SES_TEKRAR_SURESI'nde bir tekrar okunur.

Hoparlörü denemek için: python -m oturma.ses
"""

import time
import wave

try:
    import winsound  # Python'la gelir, sadece Windows'ta vardır
except ImportError:
    winsound = None

from .ayarlar import SES_KLASORU, SES_TEKRAR_SURESI


class Konusmaci:
    def __init__(self):
        self.sesler = self._sesleri_bul()  # uyarı adı -> (dosya yolu, süre)
        self.acik = bool(self.sesler)
        self.bitis = 0.0         # çalan cümlenin biteceği an
        self.konusulan = None    # en son başlayan cümle
        self.ekranda = []        # şu an ekranda yazan cümleler
        self.son_okunma = {}     # her cümlenin en son okunduğu an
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

    def guncelle(self, simdi, uyarilar):
        """Her karede çağrılır, ekranda yazılacak cümlelerin adlarını döndürür.

        uyarilar: takibin şu an geçerli bulduğu uyarılar.
        """
        # Geçerliliği biten yazı kalkar; ama sesi hâlâ çalıyorsa cümlenin bitmesi beklenir.
        self.ekranda = [ad for ad in self.ekranda
                        if ad in uyarilar or (ad == self.konusulan and simdi < self.bitis)]

        for ad in uyarilar:
            if ad not in self.ekranda:
                # Yazı, sesi başladığı anda eklenir. Ses yoksa beklemeden eklenir.
                if not self.acik or ad not in self.sesler or self.oku(ad, simdi):
                    self.ekranda.append(ad)
            elif simdi - self.son_okunma.get(ad, -SES_TEKRAR_SURESI) >= SES_TEKRAR_SURESI:
                self.oku(ad, simdi)

        return self.ekranda

    def oku(self, ad, simdi):
        """Cümleyi arka planda çalar. Ses kapalıysa ya da başka cümle çalıyorsa False."""
        if not self.acik or ad not in self.sesler or simdi < self.bitis:
            return False
        yol, sure = self.sesler[ad]
        winsound.PlaySound(yol, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        self.konusulan = ad
        self.son_okunma[ad] = simdi
        self.bitis = simdi + sure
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


if __name__ == "__main__":
    konusmaci = Konusmaci()
    for ad, (_, sure) in konusmaci.sesler.items():
        print(ad)
        konusmaci.oku(ad, time.monotonic())
        time.sleep(sure)
