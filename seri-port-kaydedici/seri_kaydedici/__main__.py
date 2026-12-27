from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime

from .kayit import Kaydedici
from .kaynak import SahteKaynak, SeriKaynak


def portlari_listele() -> int:
    from serial.tools import list_ports
    portlar = list(list_ports.comports())
    if not portlar:
        print("Seri port bulunamadı.")
    for p in portlar:
        print(f"{p.device}\t{p.description}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="seri_kaydedici", description="Seri port verisini CSV'ye kaydeder ve grafikte gösterir.")
    ap.add_argument("--port", help="örn. COM3 ya da /dev/ttyUSB0")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--sahte", action="store_true", help="donanım olmadan sahte sensör verisiyle çalış")
    ap.add_argument("--portlari-listele", action="store_true")
    ap.add_argument("-o", "--cikti", help="CSV dosyası (varsayılan: olcum_<tarih>.csv)")
    ap.add_argument("--sure", type=float, help="saniye cinsinden kayıt süresi (boşsa Ctrl+C'ye kadar)")
    ap.add_argument("--hz", type=float, default=5, help="sahte kaynağın saniyedeki örnek sayısı")
    ap.add_argument("--grafik", action="store_true", help="canlı grafik penceresi aç")
    a = ap.parse_args(argv)

    if a.portlari_listele:
        return portlari_listele()
    if not a.sahte and not a.port:
        ap.error("--port ya da --sahte gerekli")
    cikti = a.cikti or f"olcum_{datetime.now():%Y%m%d_%H%M%S}.csv"
    kaynak = SahteKaynak() if a.sahte else SeriKaynak(a.port, a.baud)
    k = Kaydedici(cikti)
    try:
        if a.grafik:
            from .grafik import canli
            canli(k, kaynak, a.sure, a.hz if a.sahte else None)
        else:
            bas = time.monotonic()
            for satir in kaynak.satirlar():
                if k.isle(satir) and k.istatistik.kayit % 20 == 0:
                    print(f"\r{k.istatistik.kayit} kayıt, {k.istatistik.hatali} hatalı satır", end="", flush=True)
                if a.sure and time.monotonic() - bas >= a.sure:
                    break
                if a.sahte:
                    time.sleep(1 / a.hz)
    except KeyboardInterrupt:
        pass
    finally:
        k.kapat()
        kaynak.kapat()
    i = k.istatistik
    print(f"\n{i.kayit} kayıt -> {cikti}" + (f" ({i.hatali} hatalı satır atlandı; son: {i.son_hata})" if i.hatali else ""))
    return 0 if i.kayit or i.hatali == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
