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
