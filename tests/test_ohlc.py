"""Pliki świec dla strony Ichimoku (momentum/ohlc.py)."""
import json

from momentum import ohlc


def test_zaokr_4_cyfry_znaczace():
    assert ohlc.zaokr(123.456) == 123.5
    assert ohlc.zaokr(0.012345) == 0.01235 or ohlc.zaokr(0.012345) == 0.01234
    assert ohlc.zaokr(98765.4) == 98765
    assert ohlc.zaokr(None) is None and ohlc.zaokr(0) is None and ohlc.zaokr(float("nan")) is None


def test_koduj_dekoduj_tam_i_z_powrotem():
    w = [("2024-01-01", 10.0, 12.0, 9.5, 11.0), ("2024-01-08", 11.0, None, 10.0, 10.5), ("2024-01-15", 1, 2, 1, None)]
    s = ohlc.koduj(w)
    assert s["d0"] == "2024-01-01" and s["d"] == [0, 7]          # wiersz bez zamknięcia pominięty
    assert s["h"][1] == 11.0                                   # brak maksimum → większe z otwarcia / zamknięcia
    assert ohlc.dekoduj(s) == [("2024-01-01", 10.0, 12.0, 9.5, 11.0), ("2024-01-08", 11.0, 11.0, 10.0, 10.5)]
    assert ohlc.koduj([]) is None


def test_zapisz_rynek_za_malo_danych_nic_nie_zapisuje(tmp_path, monkeypatch):
    monkeypatch.setattr(ohlc, "pobierz", lambda sym, interwal, od, log=print: {"A": [("2024-01-01", 1, 2, 1, 1.5)]})
    stary = tmp_path / "Z.json"
    stary.write_text("{}")
    assert ohlc.zapisz_rynek(["A", "B", "C"], str(tmp_path), lambda t: t, log=lambda *a: None) == 0
    assert stary.exists()
    assert ohlc.zapisz_rynek(["A"], str(tmp_path), lambda t: t, log=lambda *a: None, dzis="2024-02-01") == 1
    assert not stary.exists()
    doc = json.loads((tmp_path / "A.json").read_text())
    assert doc["pobrano"] == "2024-02-01" and doc["w"]["c"] == [1.5]


def test_bez_bledow_usuwa_blad_yahoo_a_zostawia_prawdziwy_wyskok():
    blad = [("2019-12-02", 0.70, 0.75, 0.69, 0.72), ("2019-12-09", 0.015, 0.015, 0.015, 0.015), ("2019-12-16", 0.72, 0.75, 0.70, 0.74)]
    assert [r[0] for r in ohlc.bez_bledow(blad)] == ["2019-12-02", "2019-12-16"]
    # GME, styczeń 2021: świeca handlowana od poprzedniego poziomu (minimum 15,28 ≈ poprzednie zamknięcie 16,25) zostaje
    gme = [("2021-01-18", 10.39, 19.19, 9.0, 16.25), ("2021-01-25", 24.18, 120.8, 15.28, 81.25), ("2021-02-01", 79.14, 80.5, 12.77, 15.94)]
    assert ohlc.bez_bledow(gme) == gme


def test_bez_bledow_przycina_knot_i_otwarcie():
    w = [("2018-11-26", 50, 53, 49, 52), ("2018-12-03", 54.69, 163.4, 51.67, 52.4), ("2018-12-10", 52, 55, 51, 54)]
    assert ohlc.bez_bledow(w)[1] == ("2018-12-03", 54.69, 54.69, 51.67, 52.4)
    # marzec 2020: niskie minimum potwierdzone przez sąsiada (OKE) zostaje
    oke = [("2020-02-01", 74.9, 78.5, 63.8, 66.7), ("2020-03-01", 67.65, 71.92, 12.16, 21.81), ("2020-04-01", 20.5, 32.6, 19.2, 29.9)]
    assert ohlc.bez_bledow(oke) == oke
    otw = [("2019-12-16", 0.72, 0.75, 0.70, 0.72), ("2019-12-23", 0.015, 0.75, 0.015, 0.72), ("2019-12-30", 0.72, 0.8, 0.7, 0.75)]
    assert ohlc.bez_bledow(otw)[1] == ("2019-12-23", 0.72, 0.75, 0.72, 0.72)


def test_zapisz_rynek_zapisuje_swiece_dzienne_od_poczatku_poprzedniego_roku(tmp_path, monkeypatch):
    wolania = []

    def pob(sym, interwal, od, log=print):
        wolania.append((interwal, od))
        return {"A": [("2026-12-14", 1, 2, 1, 1.5)]}
    monkeypatch.setattr(ohlc, "pobierz", pob)
    assert ohlc.zapisz_rynek(["A"], str(tmp_path), lambda t: t, log=lambda *a: None, dzis="2026-12-15") == 1
    assert ("1d", "2025-01-01") in wolania
    doc = json.loads((tmp_path / "A.json").read_text())
    assert doc["dz"]["c"] == [1.5] and doc["w"] and doc["m"]
