# Python Seri Port Veri Kaydedici

Arduino gibi bir karttan seri portla gelen sensör verisini okuyup **CSV dosyasına kaydeden** ve **canlı grafikte gösteren** Python aracı.

> Bu proje 2023'te yapıldı; 2026'da yeniden yazıldı ve revize edildi.

![Canlı grafik](docs/grafik.png)

## Kullanım
    python -m pip install -r requirements.txt

    python -m seri_kaydedici --portlari-listele                    # bağlı portlar
    python -m seri_kaydedici --port COM3 --baud 9600 --grafik      # canlı grafik + CSV
    python -m seri_kaydedici --port COM3 --sure 60 -o olcum.csv    # 60 sn kaydet, grafiksiz

Donanım yokken denemek için sahte sensör (sinüs + gürültü): `python -m seri_kaydedici --sahte --grafik --sure 30`

## Kartın göndermesi gereken satır biçimi
Her ölçüm bir satır (`Serial.println`). Ayraç `,` ya da `;`, ondalık ayracı `.`:

| Satır | Kanallar |
|---|---|
| `23.5` | `deger` |
| `23.5,40.1` | `deger1`, `deger2` |
| `sicaklik:23.5,nem:40.1` | `sicaklik`, `nem` |

Kanal listesi ilk geçerli satırdan belirlenir. Sonradan bozuk bir satır ya da farklı kanallı satır gelirse **atlanır ve sayılır**, kayıt durmaz. Bitişte kaç satırın atlandığı ve son hatanın ne olduğu yazılır.

## CSV çıktısı
`zaman; gecen_sn; <kanallar...>` sütunları. Türkçe Excel'de çift tıklayınca doğru açılsın diye ayraç `;`, ondalık ayracı `,`, kodlama UTF-8 (BOM'lu).

## Yapı
| Dosya | Görevi |
|---|---|
| `seri_kaydedici/ayrisma.py` | Satır ayrıştırma ve doğrulama |
| `seri_kaydedici/kaynak.py` | `SeriKaynak` (pyserial) ve `SahteKaynak` |
| `seri_kaydedici/kayit.py` | CSV yazma, son değerleri bellekte tutma, hata sayacı |
| `seri_kaydedici/grafik.py` | Matplotlib canlı grafik (okuma ayrı iş parçacığında) |
| `tests/` | Testler |

## Test
    python -m pip install pytest
    python -m pytest tests -q
22 test: satır biçimleri ve hata durumları, CSV içeriği, kanal uyuşmazlığı, bozuk satır oranı, grafik penceresi, sahte seri nesnesiyle okuma (zaman aşımı, çözülemeyen bayt), komut satırı.
