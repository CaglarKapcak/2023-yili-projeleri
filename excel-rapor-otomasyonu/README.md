# Python Excel Rapor Otomasyonu

Bir klasördeki ham satış CSV dosyalarını (örn. ayda bir dosya) birleştirip tek komutla **düzenli bir Excel raporu** üretir. Her ay elle kopyala-yapıştır, toplama ve grafik hazırlama işini ortadan kaldırmak için yapıldı.

> Bu proje 2023'te yapıldı; 2026'da yeniden yazıldı ve revize edildi.

## Kullanım
    python -m pip install -r requirements.txt
    python -m rapor_uretici ornek/ham -o rapor.xlsx

`ornek/ham` içinde üç aylık örnek veri, `ornek/rapor.xlsx` içinde ondan üretilmiş rapor durur. Örnek veriyi yeniden üretmek: `python ornek/veri_uret.py ornek/ham`.

## Girdi
Klasördeki tüm `.csv` dosyaları birleştirilir. Sütunlar (sırası ve büyük/küçük harf önemsiz): `Tarih`, `Ürün`, `Kategori`, `Bölge`, `Adet`, `Birim Fiyat`.
Ayraç (`;` `,` ya da sekme) otomatik anlaşılır; tarih `gg.aa.yyyy`, `yyyy-aa-gg` ya da `gg/aa/yyyy`; sayılarda `85,5` ve `1.234,50` kabul edilir.
Herhangi bir satır hatalıysa (bozuk tarih, adet ≤ 0, boş ürün…) **rapor üretilmez**; tüm hatalar dosya adı ve satır numarasıyla birlikte listelenir.

## Rapor
| Sayfa | İçerik |
|---|---|
| **Özet** | Toplam ciro, adet, satış sayısı, ortalama satış; kategori / bölge / ürün tabloları (ciro, adet, pay; ciroya göre sıralı); aylık tablo ve önceki aya göre değişim; ürüne göre ciro çubuk grafiği ve aylık ciro çizgi grafiği |
| **Veri** | Birleştirilmiş ham veri, filtreli ve başlık satırı sabit; tutar sütunu formülle |

Özet'teki bütün sayılar `SUMIFS`/`SUM` formülleridir; Veri sayfasında bir değeri düzeltirsen rapor kendiliğinden güncellenir.

## Yapı
| Dosya | Görevi |
|---|---|
| `rapor_uretici/okuma.py` | CSV okuma, doğrulama, birleştirme |
| `rapor_uretici/rapor.py` | Excel raporunu üretme |
| `ornek/veri_uret.py` | Deterministik örnek veri |
| `tests/test_rapor.py` | Testler |

## Test
    python -m pip install -r requirements-dev.txt
    python -m pytest tests -q
12 test: dosya biçimleri ve Türkçe başlıklar, satır numaralı toplu hata mesajları, rapor yapısı, tablo sıralaması. Biri raporu bir formül motoruyla (`formulas`) hesaplatıp tüm toplamları, payları ve aylık değişimi bağımsız Python hesabıyla karşılaştırır.
