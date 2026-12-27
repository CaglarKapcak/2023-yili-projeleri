"""Satış verisinden Excel raporu: Veri sayfası + formüllerle hesaplanan Özet sayfası + grafikler."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

from .okuma import Satis

LACIVERT, ACIK, GRI = "1F3A5F", "E8EEF6", "D0D7E2"
BASLIK = PatternFill("solid", fgColor=LACIVERT)
ACIK_DOLGU = PatternFill("solid", fgColor=ACIK)
ince = Side(style="thin", color=GRI)
KENAR = Border(left=ince, right=ince, top=ince, bottom=ince)
PARA = '#,##0.00 "₺"'
AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def _baslik(ws, satir, basliklar, ilk_sutun=1):
    for j, b in enumerate(basliklar):
        h = ws.cell(satir, ilk_sutun + j, b)
        h.font, h.fill, h.border = Font(bold=True, color="FFFFFF"), BASLIK, KENAR
        h.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _genislik(ws, genislikler):
    for i, g in enumerate(genislikler, 1):
        ws.column_dimensions[L(i)].width = g


def ay_anahtari(t) -> tuple[int, int]:
    return (t.year, t.month)


def rapor_olustur(satislar: list[Satis], yol: str | Path) -> Path:
    if not satislar:
        raise ValueError("Rapor için en az bir satış kaydı gerekir")
    yol = Path(yol)
    n = len(satislar)
    kitap = Workbook()
    ozet, veri = kitap.active, kitap.create_sheet("Veri")
    ozet.title = "Özet"

    # ---------------------------------------------------------- Veri sayfası
    _baslik(veri, 1, ["Tarih", "Yıl-Ay", "Ürün", "Kategori", "Bölge", "Adet", "Birim fiyat", "Tutar"])
    for i, s in enumerate(satislar, 2):
        veri.append([s.tarih, f"{s.tarih.year}-{s.tarih.month:02d}", s.urun, s.kategori, s.bolge, s.adet, s.birim_fiyat,
                     f"=F{i}*G{i}"])
        veri.cell(i, 1).number_format = "dd.mm.yyyy"
        veri.cell(i, 7).number_format = veri.cell(i, 8).number_format = PARA
    veri.freeze_panes, veri.auto_filter.ref = "A2", f"A1:H{n + 1}"
    _genislik(veri, [12, 10, 22, 16, 14, 8, 14, 16])
    son = n + 1
    aralik = lambda sutun: f"Veri!${sutun}$2:${sutun}${son}"                      # noqa: E731

    # -------------------------------------------------------- Özet sayfası
    ozet["A1"], ozet["A1"].font = "Satış Raporu", Font(size=18, bold=True, color=LACIVERT)
    ilk, son_t = min(s.tarih for s in satislar), max(s.tarih for s in satislar)
    ozet["A2"] = f"Dönem: {ilk:%d.%m.%Y} – {son_t:%d.%m.%Y}  ·  {n} satış kaydı"
    ozet["A2"].font = Font(color="666666")
    kpi = [("Toplam ciro", f"=SUM({aralik('H')})", PARA), ("Toplam adet", f"=SUM({aralik('F')})", "#,##0"),
           ("Satış sayısı", f"=COUNTA({aralik('C')})", "#,##0"), ("Ortalama satış", "=IFERROR(A5/C5,0)", PARA)]
    for j, (ad, f, bicim) in enumerate(kpi):
        a, d = ozet.cell(4, 1 + j, ad), ozet.cell(5, 1 + j, f)
        a.font, a.fill, a.alignment = Font(size=9, color="666666"), ACIK_DOLGU, Alignment(horizontal="center")
        d.font, d.fill, d.number_format = Font(size=14, bold=True, color=LACIVERT), ACIK_DOLGU, bicim
        d.alignment = Alignment(horizontal="center")

    def tablo(bas_satir, baslik, etiketler, etiket_sutunu, ek_etiket=None):
        """Etiket başına ciro, adet ve pay (SUMIFS formülleriyle). Son satır toplam."""
        ozet.cell(bas_satir, 1, baslik).font = Font(bold=True, size=12, color=LACIVERT)
        _baslik(ozet, bas_satir + 1, [ek_etiket or "Ad", "Ciro", "Adet", "Pay"])
        for i, e in enumerate(etiketler):
            r = bas_satir + 2 + i
            ozet.cell(r, 1, e)
            ozet.cell(r, 2, f'=SUMIFS({aralik("H")},{aralik(etiket_sutunu)},A{r})').number_format = PARA
            ozet.cell(r, 3, f'=SUMIFS({aralik("F")},{aralik(etiket_sutunu)},A{r})').number_format = "#,##0"
            ozet.cell(r, 4, f"=IFERROR(B{r}/$A$5,0)").number_format = "0.0%"
            for c in range(1, 5):
                ozet.cell(r, c).border = KENAR
        r1, r2 = bas_satir + 2, bas_satir + 1 + len(etiketler)
        t = r2 + 1
        ozet.cell(t, 1, "Toplam")
        ozet.cell(t, 2, f"=SUM(B{r1}:B{r2})").number_format = PARA
        ozet.cell(t, 3, f"=SUM(C{r1}:C{r2})").number_format = "#,##0"
        ozet.cell(t, 4, f"=SUM(D{r1}:D{r2})").number_format = "0.0%"
        for c in range(1, 5):
            ozet.cell(t, c).font, ozet.cell(t, c).border, ozet.cell(t, c).fill = Font(bold=True), KENAR, ACIK_DOLGU
        return r1, r2

    def ciro_sirali(anahtar):
        toplam: dict[str, float] = {}
        for s in satislar:
            toplam[anahtar(s)] = toplam.get(anahtar(s), 0) + s.tutar
        return [k for k, _ in sorted(toplam.items(), key=lambda x: (-x[1], x[0]))]

    kategoriler = ciro_sirali(lambda s: s.kategori)
    bolgeler = ciro_sirali(lambda s: s.bolge)
    urunler = ciro_sirali(lambda s: s.urun)
    aylar = sorted({ay_anahtari(s.tarih) for s in satislar})

    k1, k2 = tablo(7, "Kategoriye göre", kategoriler, "D", "Kategori")
    b_bas = k2 + 4
    b1, b2 = tablo(b_bas, "Bölgeye göre", bolgeler, "E", "Bölge")
    u_bas = b2 + 4
    u1, u2 = tablo(u_bas, "Ürüne göre (ciroya göre sıralı)", urunler, "C", "Ürün")
    ay_bas = u2 + 4
    ozet.cell(ay_bas, 1, "Aylık").font = Font(bold=True, size=12, color=LACIVERT)
    _baslik(ozet, ay_bas + 1, ["Ay", "Ciro", "Adet", "Önceki aya göre"])
    for i, (y, a) in enumerate(aylar):
        r = ay_bas + 2 + i
        ozet.cell(r, 1, f"{y}-{a:02d}")
        ozet.cell(r, 2, f'=SUMIFS({aralik("H")},{aralik("B")},A{r})').number_format = PARA
        ozet.cell(r, 3, f'=SUMIFS({aralik("F")},{aralik("B")},A{r})').number_format = "#,##0"
        ozet.cell(r, 4, "" if i == 0 else f"=IFERROR(B{r}/B{r - 1}-1,0)").number_format = '+0.0%;-0.0%;0.0%'
        for c in range(1, 5):
            ozet.cell(r, c).border = KENAR
    a1, a2 = ay_bas + 2, ay_bas + 1 + len(aylar)
    _genislik(ozet, [26, 18, 14, 18, 3])

    # ------------------------------------------------------------ grafikler
    g = BarChart()
    g.type, g.title, g.style, g.legend = "bar", "Ürüne göre ciro", 10, None
    g.add_data(Reference(ozet, min_col=2, min_row=u1 - 1, max_row=u2), titles_from_data=True)
    g.set_categories(Reference(ozet, min_col=1, min_row=u1, max_row=u2))
    g.y_axis.number_format, g.height, g.width = "#,##0", max(7, 0.9 * len(urunler) + 3), 16
    g.x_axis.delete = g.y_axis.delete = False
    ozet.add_chart(g, "F4")
    c = LineChart()
    c.title, c.style, c.legend, c.height, c.width = "Aylık ciro", 12, None, 7.5, 16
    c.add_data(Reference(ozet, min_col=2, min_row=a1 - 1, max_row=a2), titles_from_data=True)
    c.set_categories(Reference(ozet, min_col=1, min_row=a1, max_row=a2))
    c.y_axis.number_format = "#,##0"
    c.x_axis.delete = c.y_axis.delete = False
    ozet.add_chart(c, f"F{4 + int(g.height * 2) + 3}")
    ozet.sheet_view.showGridLines = False
    kitap.save(yol)
    return yol
