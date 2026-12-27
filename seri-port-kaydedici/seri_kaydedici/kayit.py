"""Satırları ayrıştırıp CSV'ye yazar, son değerleri grafik için bellekte tutar."""
from __future__ import annotations

import csv
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .ayrisma import SatirHatasi, ayristir


@dataclass
class Istatistik:
    kayit: int = 0
    hatali: int = 0
    son_hata: str = ""


class Kaydedici:
    """Kanal listesi ilk geçerli satırdan belirlenir; sonradan farklı kanallı satır hatalı sayılır."""

    def __init__(self, dosya: str | Path | None, pencere: int = 300, saat=time.monotonic, simdi=datetime.now):
        self.dosya, self.saat, self.simdi = (Path(dosya) if dosya else None), saat, simdi
        self.kanallar: list[str] | None = None
        self.t0 = saat()
        self.istatistik = Istatistik()
        self.zaman: deque[float] = deque(maxlen=pencere)
        self.degerler: dict[str, deque[float]] = {}
        self._f = self._yazici = None

    def _ac(self):
        if self.dosya is None:
            return
        self.dosya.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(self.dosya, "w", newline="", encoding="utf-8-sig")      # Excel Türkçe karakteri doğru açsın
        self._yazici = csv.writer(self._f, delimiter=";")
        self._yazici.writerow(["zaman", "gecen_sn", *self.kanallar])

    def isle(self, satir: str | None) -> bool:
        """Bir satırı işler. Kaydedildiyse True. Zaman aşımı (None) sayılmaz."""
        if satir is None:
            return False
        try:
            cift = ayristir(satir)
            adlar = [a for a, _ in cift]
            if self.kanallar is None:
                self.kanallar = adlar
                self.degerler = {a: deque(maxlen=self.zaman.maxlen) for a in adlar}
                self._ac()
            elif adlar != self.kanallar:
                raise SatirHatasi(f"kanallar uyuşmuyor: beklenen {self.kanallar}, gelen {adlar}")
        except SatirHatasi as e:
            self.istatistik.hatali += 1
            self.istatistik.son_hata = f"{satir.strip()!r}: {e}"
            return False
        gecen = round(self.saat() - self.t0, 3)
        if self._yazici:
            self._yazici.writerow([self.simdi().isoformat(timespec="milliseconds"), str(gecen).replace(".", ","),
                                   *[str(v).replace(".", ",") for _, v in cift]])
        self.zaman.append(gecen)
        for a, v in cift:
            self.degerler[a].append(v)
        self.istatistik.kayit += 1
        return True

    def kapat(self):
        if self._f:
            self._f.close()
            self._f = None
