import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import pytest
from openpyxl import load_workbook

from rapor_uretici import Satis, VeriHatasi, klasoru_oku, rapor_olustur
from rapor_uretici.__main__ import main

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ornek"))
from veri_uret import uret  # noqa: E402

BASLIK = "Tarih;Ürün;Kategori;Bölge;Adet;Birim Fiyat\n"


@pytest.fixture(scope="module")
def ham(tmp_path_factory):
    klasor = tmp_path_factory.mktemp("ham")
    uret(klasor)
    return klasor


def yaz(klasor, ad, govde, baslik=BASLIK):
    (klasor / ad).write_text(baslik + govde, encoding="utf-8")


# ----------------------------------------------------------------- okuma
def test_ornek_veri_okunur(ham):
    satislar = klasoru_oku(ham)
    assert 80 <= len(satislar) <= 110
    assert satislar == sorted(satislar, key=lambda s: (s.tarih, s.urun))
    assert {s.tarih.month for s in satislar} == {1, 2, 3}


def test_ayni_veri_ayni_dosya(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    uret(a)
    uret(b)
    assert klasoru_oku(a) == klasoru_oku(b)


def test_bicimler(tmp_path):
    yaz(tmp_path, "a.csv", "05.01.2026;Baret;İş Güvenliği;Ege;3;85,5\n2026-01-06;Baret;İş Güvenliği;Ege;1;1.234,50\n"
                           "07/01/2026;Baret;İş Güvenliği;Ege;2;10\n\n")
    s = klasoru_oku(tmp_path)
    assert [x.tarih for x in s] == [date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 7)]
    assert [x.birim_fiyat for x in s] == [85.5, 1234.5, 10.0]
    assert s[0].tutar == 256.5


def test_virgul_ayracli_dosya_ve_baslik_varyantlari(tmp_path):
    (tmp_path / "a.csv").write_text("TARİH,ÜRÜN,KATEGORİ,bolge,ADET,FİYAT\n05.01.2026,Baret,K,Ege,3,85\n", encoding="utf-8")
    assert klasoru_oku(tmp_path)[0].adet == 3


def test_eksik_sutun(tmp_path):
    (tmp_path / "a.csv").write_text("Tarih;Ürün\n05.01.2026;Baret\n", encoding="utf-8")
    with pytest.raises(VeriHatasi, match="sütunlar yok.*kategori.*bölge.*adet"):
        klasoru_oku(tmp_path)


def test_hatalar_dosya_ve_satir_numarasiyla_toplu(tmp_path):
    yaz(tmp_path, "a.csv", "05.01.2026;Baret;K;Ege;3;85\n31.02.2026;Baret;K;Ege;3;85\n05.01.2026;Baret;K;Ege;0;85\n")
    yaz(tmp_path, "b.csv", "05.01.2026;Baret;K;Ege;2,5;85\n05.01.2026;;K;Ege;1;85\n05.01.2026;Baret;K;Ege;1;-5\n")
    with pytest.raises(VeriHatasi) as e:
        klasoru_oku(tmp_path)
    m = str(e.value)
    for beklenen in ("a.csv, satır 3", "a.csv, satır 4", "b.csv, satır 2", "b.csv, satır 3", "b.csv, satır 4", "Hiçbir rapor"):
        assert beklenen in m
    assert "a.csv, satır 2" not in m


def test_bos_klasor_ve_bos_dosya(tmp_path):
    with pytest.raises(VeriHatasi, match="csv dosyası yok"):
        klasoru_oku(tmp_path)
    (tmp_path / "a.csv").write_text("", encoding="utf-8")
    with pytest.raises(VeriHatasi, match="dosya boş"):
        klasoru_oku(tmp_path)


# ----------------------------------------------------------------- rapor
def test_yapi(ham, tmp_path):
    satislar = klasoru_oku(ham)
    kitap = load_workbook(rapor_olustur(satislar, tmp_path / "r.xlsx"))
    assert kitap.sheetnames == ["Özet", "Veri"]
    veri = kitap["Veri"]
    assert veri.max_row == len(satislar) + 1 and veri["H2"].value == "=F2*G2" and veri.freeze_panes == "A2"
    assert len(kitap["Özet"]._charts) == 2


def test_bos_veri_reddedilir(tmp_path):
    with pytest.raises(ValueError):
        rapor_olustur([], tmp_path / "r.xlsx")


def test_excel_formulleri_dogru_hesaplar(ham, tmp_path):
    """Raporu formül motoruyla hesaplar ve bağımsız Python toplamlarıyla karşılaştırır."""
    formulas = pytest.importorskip("formulas")
    satislar = klasoru_oku(ham)
    yol = rapor_olustur(satislar, tmp_path / "r.xlsx")
    sol = formulas.ExcelModel().loads(str(yol)).finish().calculate()

    def hucre(adres):
        for k in sol:
            if k.upper().endswith(f"ÖZET'!{adres}"):
                v = sol[k].value
                return v[0][0] if hasattr(v, "__len__") else v
        raise KeyError(adres)

    ozet = load_workbook(yol)["Özet"]
    satir_of = defaultdict(list)                       # etiket -> satırlar (aynı etiket başka tabloda da olabilir)
    for r in range(1, ozet.max_row + 1):
        v = ozet.cell(r, 1).value
        if isinstance(v, str) and not v.startswith("="):
            satir_of[v].append(r)

    toplam = sum(s.tutar for s in satislar)
    assert hucre("A5") == pytest.approx(toplam)
    assert hucre("B5") == sum(s.adet for s in satislar)
    assert hucre("C5") == len(satislar)
    assert hucre("D5") == pytest.approx(toplam / len(satislar))

    gruplar = {"kategori": defaultdict(float), "bolge": defaultdict(float), "urun": defaultdict(float),
               "ay": defaultdict(float)}
    adetler = {k: defaultdict(int) for k in gruplar}
    for s in satislar:
        for g, anahtar in (("kategori", s.kategori), ("bolge", s.bolge), ("urun", s.urun),
                           ("ay", f"{s.tarih.year}-{s.tarih.month:02d}")):
            gruplar[g][anahtar] += s.tutar
            adetler[g][anahtar] += s.adet
    for g, d in gruplar.items():
        for etiket, tutar in d.items():
            (r,) = satir_of[etiket]
            assert hucre(f"B{r}") == pytest.approx(tutar), (g, etiket)
            assert hucre(f"C{r}") == adetler[g][etiket], (g, etiket)
            if g != "ay":
                assert hucre(f"D{r}") == pytest.approx(tutar / toplam)
    for r in satir_of["Toplam"]:                      # her tablonun toplamı genel cirodur
        assert hucre(f"B{r}") == pytest.approx(toplam) and hucre(f"D{r}") == pytest.approx(1)
    ay_satirlari = sorted(satir_of[a][0] for a in gruplar["ay"])
    for onceki, r in zip(ay_satirlari, ay_satirlari[1:]):
        assert hucre(f"D{r}") == pytest.approx(hucre(f"B{r}") / hucre(f"B{onceki}") - 1)


def test_tablolar_ciroya_gore_siralidir(ham, tmp_path):
    satislar = klasoru_oku(ham)
    ozet = load_workbook(rapor_olustur(satislar, tmp_path / "r.xlsx"))["Özet"]
    toplam = defaultdict(float)
    for s in satislar:
        toplam[s.urun] += s.tutar
    beklenen = [u for u, _ in sorted(toplam.items(), key=lambda x: (-x[1], x[0]))]
    sira = [ozet.cell(r, 1).value for r in range(1, ozet.max_row + 1) if ozet.cell(r, 1).value in toplam]
    assert sira == beklenen


# ------------------------------------------------------------------- CLI
def test_cli(ham, tmp_path, capsys):
    cikti = tmp_path / "r.xlsx"
    assert main([str(ham), "-o", str(cikti)]) == 0 and cikti.exists()
    assert main([str(tmp_path / "yok"), "-o", str(cikti)]) == 1
    assert "Hata" in capsys.readouterr().err
