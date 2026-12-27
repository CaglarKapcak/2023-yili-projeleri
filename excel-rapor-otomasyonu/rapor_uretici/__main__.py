from __future__ import annotations

import argparse
import sys

from .okuma import VeriHatasi, klasoru_oku
from .rapor import rapor_olustur


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rapor_uretici", description="Klasördeki satış CSV'lerinden Excel raporu üretir.")
    ap.add_argument("klasor", help="ham .csv dosyalarının bulunduğu klasör")
    ap.add_argument("-o", "--cikti", default="rapor.xlsx")
    a = ap.parse_args(argv)
    try:
        satislar = klasoru_oku(a.klasor)
        yol = rapor_olustur(satislar, a.cikti)
    except VeriHatasi as e:
        print(f"Hata:\n{e}", file=sys.stderr)
        return 1
    except PermissionError:
        print(f"Hata: {a.cikti} yazılamadı (Excel'de açık olabilir).", file=sys.stderr)
        return 1
    print(f"{len(satislar)} satış kaydı -> {yol}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
