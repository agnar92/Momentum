import datetime as dt
import json
import math
import statistics

import pytest

from momentum import na_lata as N


def test_ocen():
    assert N.ocen([None] + [10 * 1.02 ** i for i in range(120)]) is None                # 119 miesięcy to jeszcze nie 10 lat
    o = N.ocen([None] + [10 * 1.02 ** i for i in range(121)])
    assert o["rok"] == pytest.approx(1.02 ** 12 - 1) and o["czas"] == 1 and o["odl"] == pytest.approx(0) and o["ok"] == 1 and N.punkty(o) == pytest.approx(100 * o["rok"])
    prosta = [math.log(1.02) * i for i in range(36)]
    assert o["kanal"] == pytest.approx(2 * statistics.pstdev(prosta))          # 2 × stdev(prosta, 36)
    assert N.ocen([1.0] * 36) is None
    assert N.ocen([10] * 101 + [10 * 1.3 ** i for i in range(1, 11)] + [10 * 1.3 ** 10] * 10)["czas"] < 1      # skok zabiera punkty przez czas w kanale
    skok = N.ocen([10 * 1.02 ** i for i in range(120)] + [10 * 1.02 ** 120 * 3])
    assert skok["czas"] > 0.8 and not skok["ok"]                           # dziś daleko nad kanałem
    stara = [100.0] * 200 + [100 * 1.02 ** i for i in range(121)]
    assert N.ocen(stara)["rok"] == pytest.approx(1.02 ** 12 - 1) and N.ocen(stara, None)["rok"] < 0.2 and N.ocen(stara)["lat"] == pytest.approx(320 / 12)


def test_pula():
    r = [{"t": t, "n": n, "mc": m} for t, n, m in (("GOOG", "Alphabet Inc", 9), ("GOOGL", "Alphabet Inc", 9), ("TSM", "Taiwan", 8), ("SHOP", "Shopify", 7), ("A", "Agilent", 1))]
    kraj = {"GOOG": "USA", "GOOGL": "USA", "TSM": "Taiwan", "SHOP": "Canada", "A": "USA"}.get
    assert [w["t"] for w in N.pula(r, kraj)] == ["GOOGL", "SHOP", "A"]
    assert len(N.pula(r, kraj, 2)) == 2


def test_tydzien():
    c = [10 * 1.01 ** i for i in range(259)]
    o = N.tydzien(c, 260)
    assert o["n"] == 259 and o["ok"] == 1 and o["czas"] == 1 and o["rok"] == pytest.approx(1.01 ** (365.25 / 7) - 1) and N.tydzien(c, 104)["km"] == 31
    assert o["kanal"] == pytest.approx(2 * statistics.pstdev([math.log(1.01) * i for i in range(o["km"])]))
    assert N.tydzien(c[:100], 260) is None and not N.tydzien(c[::-1], 30)["ok"]


def test_pobierz(tmp_path):
    tyg = [(dt.date(2021, 1, 4) + dt.timedelta(days=7 * i)).isoformat() for i in range(120)]
    usa = [{"t": f"T{i}", "n": f"Firma {i}", "s": "Technology", "mc": 1e12 - i} for i in range(110)]
    gpw = [{"t": f"G{i}", "n": f"Spółka {i}"} for i in range(120)]
    for kat, rows, plik in (("spolki", usa, "lista.json"), ("gpw/spolki", gpw, "gpw.json")):
        (tmp_path / kat).mkdir(parents=True)
        for i, w in enumerate(rows):
            d = tyg[:-2] if w["t"] == "G119" else tyg                          # zawieszona
            (tmp_path / kat / f"{w['t']}.json").write_text(json.dumps({"country": "USA", "ceny": {"d": d, "c": [10 * (1.001 + i / 1e5) ** k for k in range(len(d))]}}))
        (tmp_path / plik).write_text(json.dumps({"rows": rows}))
    h = {f"T{i}": {"od": "2015-12", "c": [10 * (1.01 + i / 1e4) ** k for k in range(121)]} for i in range(110)} | {f"G{i}.WA": {"od": "2020-10", "c": [1.0] * 63} for i in range(120)}
    assert N.pobierz(tmp_path, log=lambda m: None, miesiace=lambda s, log, dzis: {k: h[k] for k in s}, dzis=dt.date(2026, 1, 2))
    d = json.loads((tmp_path / "na_lata.json").read_text())
    u, g = d["USA"]["rows"], d["GPW"]["rows"]
    assert d["USA"]["mies"] == "2025-12" and d["GPW"]["tydz"] == tyg[-1] and len(u) == 100 and len(g) == 120 and "GPW:G5" in d["h"]
    assert [N.ranking(u, z)[0]["t"] for z in ("10l", "104", "30")] == ["T99"] * 3 and N.ranking(g, "30")[0]["t"] == "G118" and not N.ranking(g, "10l")
    assert "260" not in u[0]["z"] and "30" not in g[119]["z"] and len(u[0]["z"]["104"]["m"]) == 35
    stare = (tmp_path / "na_lata.json").read_text()
    assert not N.pobierz(tmp_path, log=lambda m: None, miesiace=lambda *a: {})      # awaria Yahoo nie kasuje rankingów
    assert (tmp_path / "na_lata.json").read_text() == stare


def test_seria_z_luka():
    assert N._seria({"2025-11": 1.0, "2026-01": 3.0}) == {"od": "2025-11", "c": [1.0, None, 3.0]}


def test_r2():
    y = [0.01 * i + 0.1 * math.sin(i) for i in range(121)]
    assert N.ocen([math.exp(v) for v in y])["r2"] == pytest.approx(statistics.correlation(range(121), y) ** 2)
    assert N.tydzien([math.exp(v) for v in y], 104)["r2"] == pytest.approx(statistics.correlation(range(104), y[-104:]) ** 2)


def test_pobierz_reszte(tmp_path):
    (tmp_path / "lista.json").write_text(json.dumps({"rows": [{"t": t} for t in ("A", "B", "C")]}))
    (tmp_path / "na_lata.json").write_text(json.dumps({"h": {"USA:A": {}}}))
    (tmp_path / "mies").mkdir()
    for t in ("A", "C", "STARA"):
        (tmp_path / "mies" / f"{t}.json").write_text('{"od":"2020-01","c":[1]}')
    assert N.pobierz_reszte(tmp_path, log=lambda m: None, miesiace=lambda s, log, dzis: {"B": {"od": "2021-01", "c": [2.0]}}) == 1
    assert sorted(p.name for p in (tmp_path / "mies").iterdir()) == ["B.json", "C.json"]      # A jest w rankingu, STARA wypadła z listy, C zostaje ze starego pliku
