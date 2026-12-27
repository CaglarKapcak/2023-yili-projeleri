import csv
import itertools

import matplotlib
import pytest

matplotlib.use("Agg")

from seri_kaydedici import Kaydedici, SahteKaynak, SatirHatasi, SeriKaynak, ayristir
from seri_kaydedici.__main__ import main
from seri_kaydedici.grafik import ciz


# --------------------------------------------------------------- ayrıştırma
def test_tek_deger():
    assert ayristir("23.5\r\n") == [("deger", 23.5)]


def test_adsiz_cok_kanal():
    assert ayristir("1,2.5;-3") == [("deger1", 1.0), ("deger2", 2.5), ("deger3", -3.0)]


def test_adli_kanallar_ve_bosluk():
    assert ayristir(" sıcaklık: 23.5 , nem:40 ") == [("sıcaklık", 23.5), ("nem", 40.0)]


@pytest.mark.parametrize("satir, parca", [
    ("", "boş"), ("   ", "boş"), ("abc", "sayı değil"), ("1,,2", "boş alan"), ("a:1,2", "karışık"),
    ("a:1,a:2", "tekrar"), ("1a:3", "kanal adı"), ("nan", "geçersiz sayı"), ("inf", "geçersiz sayı"),
    ("23,5", "deger2"),   # virgül ayraçtır: "23,5" iki değerdir, hata değil (aşağıda ayrıca denetlenir)
])
def test_hatali_satirlar(satir, parca):
    if parca == "deger2":
        assert ayristir(satir) == [("deger1", 23.0), ("deger2", 5.0)]
        return
    with pytest.raises(SatirHatasi, match=parca):
        ayristir(satir)


# ---------------------------------------------------------------- kaydedici
def sayac():
    t = itertools.count()
    return lambda: next(t) * 0.5


def test_csv_yazilir_ve_hatali_satirlar_sayilir(tmp_path):
    yol = tmp_path / "o.csv"
    k = Kaydedici(yol, saat=sayac())
    girdiler = ["sicaklik:20.5,nem:40", "bozuk!", None, "sicaklik:21,nem:41", "sicaklik:22", "sicaklik:23,nem:42"]
    sonuc = [k.isle(g) for g in girdiler]
    k.kapat()
    assert sonuc == [True, False, False, True, False, True]
    assert (k.istatistik.kayit, k.istatistik.hatali) == (3, 2)   # zaman aşımı (None) hatalı sayılmaz
    satirlar = list(csv.reader(open(yol, encoding="utf-8-sig"), delimiter=";"))
    assert satirlar[0] == ["zaman", "gecen_sn", "sicaklik", "nem"]
    assert [s[2:] for s in satirlar[1:]] == [["20,5", "40,0"], ["21,0", "41,0"], ["23,0", "42,0"]]
    assert [s[1] for s in satirlar[1:]] == ["0,5", "1,0", "1,5"]


def test_ilk_satir_kanal_listesini_belirler():
    k = Kaydedici(None)
    assert not k.isle("a:1,b:2,c:x")             # geçersiz değer: kanal listesi oluşmaz
    assert k.kanallar is None
    assert k.isle("a:1,b:2") and k.kanallar == ["a", "b"]


def test_grafik_penceresi_sinirlidir():
    k = Kaydedici(None, pencere=10)
    for i in range(50):
        k.isle(f"x:{i}")
    assert list(k.degerler["x"]) == list(range(40, 50)) and len(k.zaman) == 10


def test_grafik_cizilir():
    import matplotlib.pyplot as plt
    k = Kaydedici(None)
    kaynak = SahteKaynak()
    for _, s in zip(range(50), kaynak.satirlar()):
        k.isle(s)
    fig, ax = plt.subplots()
    ciz(ax, k)
    assert len(ax.lines) == 2 and "Kayıt: 50" in ax.get_title()
    plt.close(fig)


# ------------------------------------------------------------------ kaynaklar
def test_sahte_kaynak_deterministik_ve_gecerli():
    a = list(itertools.islice(SahteKaynak(tohum=7).satirlar(), 100))
    b = list(itertools.islice(SahteKaynak(tohum=7).satirlar(), 100))
    assert a == b
    assert all(len(ayristir(s)) == 2 for s in a)


def test_sahte_kaynak_bozuk_oran():
    k = Kaydedici(None)
    for _, s in zip(range(2000), SahteKaynak(bozuk_orani=0.2, tohum=3).satirlar()):
        k.isle(s)
    assert 0.15 < k.istatistik.hatali / 2000 < 0.25


class SahteSeri:
    def __init__(self, satirlar):
        self.satirlar, self.kapali = list(satirlar), False

    def readline(self):
        return self.satirlar.pop(0) if self.satirlar else b""

    def close(self):
        self.kapali = True


def test_seri_kaynak_okur_zaman_asimini_bildirir_ve_bozuk_bayti_tolere_eder():
    seri = SahteSeri([b"a:1\r\n", b"", b"a:\xff2\n"])
    kaynak = SeriKaynak("COM_SAHTE", nesne=seri)
    it = kaynak.satirlar()
    assert next(it) == "a:1\r\n"
    assert next(it) is None
    k = Kaydedici(None)
    assert not k.isle(next(it))                 # çözülemeyen bayt "�" olur, satır hatalı sayılır; çökmez
    kaynak.kapat()
    assert seri.kapali


# ----------------------------------------------------------------------- CLI
def test_cli_sahte_kayit(tmp_path, capsys):
    yol = tmp_path / "o.csv"
    assert main(["--sahte", "--sure", "0.3", "--hz", "100", "-o", str(yol)]) == 0
    satirlar = list(csv.reader(open(yol, encoding="utf-8-sig"), delimiter=";"))
    assert 10 <= len(satirlar) - 1 <= 40 and satirlar[0][2:] == ["sicaklik", "nem"]
    assert "kayıt ->" in capsys.readouterr().out


def test_cli_port_ya_da_sahte_ister():
    with pytest.raises(SystemExit):
        main([])
