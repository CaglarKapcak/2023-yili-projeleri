"""Ham CSV dosyalarını okur ve doğrular. Bir dosyadaki herhangi bir hata, hangi dosya ve satır olduğuyla bildirilir."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

SUTUNLAR = {"tarih": ("tarih",), "urun": ("ürün", "urun"), "kategori": ("kategori",), "bolge": ("bölge", "bolge"),
            "adet": ("adet",), "birim_fiyat": ("birim fiyat", "birim_fiyat", "fiyat")}


class VeriHatasi(ValueError):
    pass


@dataclass(frozen=True)
class Satis:
    tarih: date
    urun: str
    kategori: str
    bolge: str
    adet: int
    birim_fiyat: float

    @property
    def tutar(self) -> float:
        return round(self.adet * self.birim_fiyat, 2)


def kucuk(m: str) -> str:
    """Türkçe küçük harf: İ→i, I→ı (Python'un lower()'ı 'İ'yi bozar)."""
    return m.strip().replace("İ", "i").replace("I", "ı").lower()


def _tarih(m: str) -> date:
    for bicim in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(m.strip(), bicim).date()
        except ValueError:
            pass
    raise ValueError(f"tarih anlaşılamadı: {m!r}")


def _sayi(m: str) -> float:
    m = m.strip().replace(" ", "")
    if "," in m and "." in m:                 # 1.234,50 -> 1234.50
        m = m.replace(".", "").replace(",", ".")
    else:
        m = m.replace(",", ".")
    return float(m)


def _ayrac(ornek: str) -> str:
    return max(";,\t", key=lambda a: ornek.count(a)) if any(a in ornek for a in ";,\t") else ";"


def dosyayi_oku(yol: Path) -> list[Satis]:
    metin = yol.read_text(encoding="utf-8-sig")
    satirlar = metin.splitlines()
    if not satirlar:
        raise VeriHatasi(f"{yol.name}: dosya boş")
    okuyucu = csv.reader(satirlar, delimiter=_ayrac(satirlar[0]))
    baslik = [kucuk(h) for h in next(okuyucu)]
    idx, eksik = {}, []
    for alan, adaylar in SUTUNLAR.items():
        i = next((baslik.index(a) for a in adaylar if a in baslik), None)
        (eksik.append(adaylar[0]) if i is None else idx.__setitem__(alan, i))
    if eksik:
        raise VeriHatasi(f"{yol.name}: şu sütunlar yok: {', '.join(eksik)}")
    sonuc, hatalar = [], []
    for no, satir in enumerate(okuyucu, 2):
        if not any(h.strip() for h in satir):
            continue
        try:
            al = lambda a: satir[idx[a]].strip()                                   # noqa: E731
            adet, fiyat = _sayi(al("adet")), _sayi(al("birim_fiyat"))
            if adet != int(adet) or adet <= 0:
                raise ValueError("adet pozitif tam sayı olmalı")
            if fiyat < 0:
                raise ValueError("birim fiyat negatif olamaz")
            for a in ("urun", "kategori", "bolge"):
                if not al(a):
                    raise ValueError(f"{SUTUNLAR[a][0]} boş")
            sonuc.append(Satis(_tarih(al("tarih")), al("urun"), al("kategori"), al("bolge"), int(adet), fiyat))
        except (ValueError, IndexError) as e:
            hatalar.append(f"{yol.name}, satır {no}: {e}")
    if hatalar:
        raise VeriHatasi("\n".join(hatalar))
    return sonuc


def klasoru_oku(klasor: str | Path) -> list[Satis]:
    """Klasördeki tüm .csv dosyalarını birleştirir; tarihe göre sıralar. Hatalar toplu bildirilir."""
    klasor = Path(klasor)
    dosyalar = sorted(klasor.glob("*.csv"))
    if not dosyalar:
        raise VeriHatasi(f"{klasor} içinde .csv dosyası yok")
    hepsi, hatalar = [], []
    for d in dosyalar:
        try:
            hepsi += dosyayi_oku(d)
        except VeriHatasi as e:
            hatalar.append(str(e))
    if hatalar:
        raise VeriHatasi("\n".join(hatalar) + "\nHiçbir rapor üretilmedi.")
    return sorted(hepsi, key=lambda s: (s.tarih, s.urun))
