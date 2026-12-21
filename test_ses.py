"""Konusma kurallarini ses calmadan dener.  Calistir: python test_ses.py"""

import ses

calinanlar = []


class SahteWinsound:
    SND_FILENAME = SND_ASYNC = SND_NODEFAULT = 0

    @staticmethod
    def PlaySound(yol, bayrak):
        calinanlar.append(None if yol is None else yol.split("\\")[-1].split("/")[-1])


ses.winsound = SahteWinsound
k = ses.Konusmaci()
assert k.calisiyor, "sesler/ klasorunde WAV dosyasi yok, once: python sesleri_olustur.py"
sure = {ad: s for ad, (_, s) in k.sesler.items()}


def adim(t, uyarilar, iyi=False):
    calinanlar.clear()
    k.guncelle(t, uyarilar, iyi)
    return list(calinanlar)


# Uyari ilk cikinca hemen okunur, ekranda kaldikca 30 saniye tekrar edilmez.
assert adim(0, ["yaklasma"]) == ["yaklasma.wav"]
assert adim(10, ["yaklasma"]) == []
assert adim(29.9, ["yaklasma"]) == []
assert adim(30.0, ["yaklasma"]) == ["yaklasma.wav"]

# Bir cumle bitmeden digeri baslamaz; bitince sirasi gelen okunur.
t = 30.0 + 0.5
assert adim(t, ["yaklasma", "boyun_uzatma"]) == []
t = 30.0 + sure["yaklasma"] + ses.ARA
assert adim(t, ["yaklasma", "boyun_uzatma"]) == ["boyun_uzatma.wav"]

# Uyarilar kalkip durus 2 saniye duzelirse ovgu gelir, sadece bir kez.
t += sure["boyun_uzatma"] + ses.ARA
assert adim(t, [], iyi=True) == []
assert adim(t + 1.9, [], iyi=True) == []
assert adim(t + 2.0, [], iyi=True) == ["iyi.wav"]
assert adim(t + 10, [], iyi=True) == []

# Ekrandan kalkan uyari geri gelirse 30 saniye beklemeden hemen okunur.
t += 20
assert adim(t, ["yaklasma"]) == ["yaklasma.wav"]

# Durus bozukken (henuz uyari yazmasa da) ovgu gelmez.
t += sure["yaklasma"] + ses.ARA
assert adim(t, [], iyi=False) == [] and adim(t + 5, [], iyi=False) == []

# S tusu: kapatinca calan ses durur, hicbir sey okunmaz; acinca yine okunur.
calinanlar.clear()
assert k.ac_kapa() is False and calinanlar == [None]
assert adim(t + 100, ["cokme"]) == []
assert k.ac_kapa() is True
assert adim(t + 101, ["cokme"]) == ["cokme.wav"]

# Ses dosyasi olmayan bir sistemde program sessiz calisir, hata vermez.
eski = ses.KLASOR
ses.KLASOR = ses.Path("var_olmayan_klasor")
sessiz = ses.Konusmaci()
assert not sessiz.calisiyor and sessiz.ac_kapa() is False
sessiz.guncelle(0, ["yaklasma"], False)
ses.KLASOR = eski

print("Ses testleri gecti.")
