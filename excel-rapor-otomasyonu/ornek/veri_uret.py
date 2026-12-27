"""Örnek ham veriyi üretir: python ornek/veri_uret.py ornek/ham  (3 aylık, ayda bir dosya, tohum sabit)."""
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

URUNLER = [("Torna Kalemi", "Kesici Takım", 185.0), ("Freze Ucu 10 mm", "Kesici Takım", 240.0),
           ("Rulman 6204", "Yedek Parça", 95.0), ("V Kayış A-42", "Yedek Parça", 60.0),
           ("Nitril Eldiven (100'lü)", "İş Güvenliği", 130.0), ("Baret", "İş Güvenliği", 85.0),
           ("Dijital Kumpas", "Ölçüm", 420.0), ("Mikrometre", "Ölçüm", 760.0)]
BOLGELER = ["Marmara", "Ege", "İç Anadolu", "Akdeniz"]


def uret(klasor: Path, tohum: int = 2026):
    rnd = random.Random(tohum)
    klasor.mkdir(parents=True, exist_ok=True)
    for ay in (1, 2, 3):
        gunler = (date(2026, ay % 12 + 1, 1) - date(2026, ay, 1)).days
        with open(klasor / f"satis_2026_{ay:02d}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Tarih", "Ürün", "Kategori", "Bölge", "Adet", "Birim Fiyat"])
            for _ in range(rnd.randint(28, 36)):
                urun, kat, fiyat = rnd.choice(URUNLER)
                t = date(2026, ay, 1) + timedelta(days=rnd.randrange(gunler))
                fiyat = round(fiyat * rnd.uniform(0.95, 1.08) * (1 + 0.03 * (ay - 1)), 2)
                w.writerow([t.strftime("%d.%m.%Y"), urun, kat, rnd.choice(BOLGELER), rnd.randint(1, 12),
                            str(fiyat).replace(".", ",")])


if __name__ == "__main__":
    uret(Path(sys.argv[1] if len(sys.argv) > 1 else "ornek/ham"))
