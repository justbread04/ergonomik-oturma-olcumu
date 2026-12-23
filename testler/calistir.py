"""Bütün birim testlerini çalıştırır; kamera ya da hoparlör gerekmez.

    python testler/calistir.py
"""

import sys
import traceback
from importlib import import_module
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
sys.path.insert(0, str(KLASOR.parent))  # oturma klasörünü bulmak için

hatali = 0
for dosya in sorted(KLASOR.glob("test_*.py")):
    modul = import_module(dosya.stem)
    for ad, test in list(vars(modul).items()):
        if not ad.startswith("test_"):
            continue
        try:
            test()
            print(f"GEÇTİ  {dosya.stem}: {ad}")
        except Exception:
            hatali += 1
            print(f"KALDI  {dosya.stem}: {ad}")
            traceback.print_exc()

print("\nBütün testler geçti." if hatali == 0 else f"\n{hatali} test kaldı.")
sys.exit(hatali > 0)
