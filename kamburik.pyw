"""Programı siyah komut penceresi olmadan açar. Masaüstündeki Kamburik kısayolu bunu çalıştırır.

Komut penceresi olmadığı için hata mesajları küçük bir pencerede gösterilir.
"""

import ctypes
import traceback


def hata_goster(mesaj):
    HATA_SIMGESI, EN_USTTE = 0x10, 0x40000
    ctypes.windll.user32.MessageBoxW(None, mesaj, "Kamburik", HATA_SIMGESI | EN_USTTE)


def baslat():
    try:
        from main import main
        main()
    except SystemExit as cikis:  # örneğin "Kamera açılamadı..."
        if isinstance(cikis.code, str):
            hata_goster(cikis.code)
    except Exception:
        hata_goster(traceback.format_exc())


if __name__ == "__main__":
    baslat()
