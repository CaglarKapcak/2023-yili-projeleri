"""Seri porttan gelen bir metin satırını (kanal adı, değer) çiftlerine çevirir.

Desteklenen satır biçimleri (ayraç `,` ya da `;`, ondalık ayracı `.`):
    23.5                       -> deger = 23.5
    23.5,40.1                  -> deger1 = 23.5, deger2 = 40.1
    sicaklik:23.5,nem:40.1     -> sicaklik = 23.5, nem = 40.1
"""
from __future__ import annotations

import math
import re

AD = re.compile(r"^[A-Za-zÇĞİÖŞÜçğıöşü_][\wÇĞİÖŞÜçğıöşü]*$")


class SatirHatasi(ValueError):
    pass


def _sayi(metin: str) -> float:
    try:
        x = float(metin.strip())
    except ValueError:
        raise SatirHatasi(f"sayı değil: {metin.strip()!r}") from None
    if not math.isfinite(x):
        raise SatirHatasi(f"geçersiz sayı: {metin.strip()!r}")
    return x


def ayristir(satir: str) -> list[tuple[str, float]]:
    satir = satir.strip().strip("\x00")
    if not satir:
        raise SatirHatasi("boş satır")
    parcalar = [p for p in re.split(r"[;,]", satir)]
    if any(not p.strip() for p in parcalar):
        raise SatirHatasi("boş alan var")
    adli = [":" in p for p in parcalar]
    if any(adli) and not all(adli):
        raise SatirHatasi("adlı ve adsız alanlar karışık")
    sonuc: list[tuple[str, float]] = []
    for i, p in enumerate(parcalar, 1):
        if adli[0]:
            ad, _, deger = p.partition(":")
            ad = ad.strip()
            if not AD.match(ad):
                raise SatirHatasi(f"geçersiz kanal adı: {ad!r}")
        else:
            ad, deger = ("deger" if len(parcalar) == 1 else f"deger{i}"), p
        sonuc.append((ad, _sayi(deger)))
    adlar = [a for a, _ in sonuc]
    if len(set(adlar)) != len(adlar):
        raise SatirHatasi("aynı kanal adı tekrar ediyor")
    return sonuc
