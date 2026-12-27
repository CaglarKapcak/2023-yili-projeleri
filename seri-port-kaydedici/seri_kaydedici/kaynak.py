"""Veri kaynakları: gerçek seri port ve donanımsız denemek için sahte kaynak."""
from __future__ import annotations

import math
import random
from typing import Iterator


class SeriKaynak:
    """pyserial ile bir porttan satır satır okur. Zaman aşımında `None` üretir (döngü kontrol edilebilsin diye)."""

    def __init__(self, port: str, baud: int = 9600, zaman_asimi: float = 1.0, nesne=None):
        if nesne is None:
            import serial                         # yalnızca gerçek port kullanılırken gerekir
            nesne = serial.Serial(port, baud, timeout=zaman_asimi)
        self.seri = nesne

    def satirlar(self) -> Iterator[str | None]:
        while True:
            ham = self.seri.readline()
            if not ham:
                yield None
                continue
            yield ham.decode("utf-8", errors="replace")

    def kapat(self):
        self.seri.close()


class SahteKaynak:
    """Arduino gibi davranan sahte kaynak: sinüs + gürültü üretir, istenirse arada bozuk satır da gönderir."""

    def __init__(self, kanallar=("sicaklik", "nem"), tohum: int = 1, bozuk_orani: float = 0.0, adli: bool = True):
        self.kanallar, self.bozuk, self.adli = list(kanallar), bozuk_orani, adli
        self.rnd = random.Random(tohum)
        self.n = 0

    def _deger(self, k: int) -> float:
        taban, genlik = 20 + 15 * k, 3 + 2 * k
        return round(taban + genlik * math.sin(self.n / (8 + 5 * k)) + self.rnd.gauss(0, 0.2), 2)

    def satirlar(self) -> Iterator[str | None]:
        while True:
            self.n += 1
            if self.rnd.random() < self.bozuk:
                yield self.rnd.choice(["@@#!", "12.x", "", "sicaklik:abc,nem:3"])
                continue
            degerler = [self._deger(k) for k in range(len(self.kanallar))]
            yield ",".join(f"{a}:{v}" for a, v in zip(self.kanallar, degerler)) if self.adli \
                else ",".join(str(v) for v in degerler)

    def kapat(self):
        pass
