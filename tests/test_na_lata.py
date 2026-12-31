import datetime as dt
import json
import math
import statistics

import pytest

from momentum import na_lata as N


def test_ocen():
    o = N.ocen([None] + [10 * 1.02 ** i for i in range(80)])
    assert o["rok"] == pytest.approx(1.02 ** 12 - 1) and o["bez"] == pytest.approx(o["rok"]) and o["r2"] == pytest.approx(1) and o["czas"] == 1 and o["odl"] == pytest.approx(0) and o["pkt"] == pytest.approx(100 * o["rok"])
    prosta = [math.log(1.02) * i for i in range(36)]
    assert o["kanal"] == pytest.approx(2 * statistics.pstdev(prosta))          # 2 × stdev(prosta, 36)
    assert N.ocen([1.0] * 36) is None
    strzal = N.ocen([10] * 60 + [10 * 1.3 ** i for i in range(1, 11)] + [10 * 1.3 ** 10] * 10)
    assert strzal["pkt"] is None or strzal["pkt"] < 100 * strzal["rok"]          # skok zabiera punkty przez czas w kanale
    skok = N.ocen([10 * 1.02 ** i for i in range(79)] + [10 * 1.02 ** 79 * 3])
    assert skok["czas"] > 0.8 and skok["pkt"] is None                           # dziś daleko nad kanałem
    stara = [100.0] * 200 + [100 * 1.02 ** i for i in range(121)]
    assert N.ocen(stara)["rok"] == pytest.approx(1.02 ** 12 - 1) and N.ocen(stara, None)["rok"] < 0.2 and N.ocen(stara)["lat"] == pytest.approx(320 / 12)


def test_pula():
    r = [{"t": t, "n": n, "mc": m} for t, n, m in (("GOOG", "Alphabet Inc", 9), ("GOOGL", "Alphabet Inc", 9), ("TSM", "Taiwan", 8), ("SHOP", "Shopify", 7), ("A", "Agilent", 1))]
    kraj = {"GOOG": "USA", "GOOGL": "USA", "TSM": "Taiwan", "SHOP": "Canada", "A": "USA"}.get
    assert [w["t"] for w in N.pula(r, kraj)] == ["GOOGL", "SHOP", "A"]
    assert len(N.pula(r, kraj, 2)) == 2


def test_pobierz(tmp_path):
    (tmp_path / "spolki").mkdir()
    rows = [{"t": f"T{i}", "n": f"Firma {i}", "s": "Technology", "mc": 1e12 - i, "bt": 1.0, "kt": 0.01} for i in range(110)]
    for w in rows:
        (tmp_path / "spolki" / f"{w['t']}.json").write_text(json.dumps({"country": "USA"}))
    (tmp_path / "lista.json").write_text(json.dumps({"rows": rows}))
    (tmp_path / "gpw.json").write_text(json.dumps({"rows": [{"t": "ALE", "n": "Allegro", "kt": 0.01, "bt": 1.0}]}))
    h = {**{f"T{i}": {"od": "2016-01", "c": [10 * (1.01 + i / 1e4) ** k for k in range(120)]} for i in range(110)}, "ALE.WA": {"od": "2020-10", "c": [1.0] * 63}}
    assert N.pobierz(tmp_path, log=lambda m: None, miesiace=lambda s, log, dzis: {k: h[k] for k in s}, dzis=dt.date(2026, 1, 2))
    d = json.loads((tmp_path / "na_lata.json").read_text())
    assert d["mies"] == "2025-12" and len(d["rows"]) == 100 and "GPW:ALE" in d["h"] and N.ranking(d["rows"])[0]["t"] == "T99"
    stare = (tmp_path / "na_lata.json").read_text()
    assert not N.pobierz(tmp_path, log=lambda m: None, miesiace=lambda *a: {})      # awaria Yahoo nie kasuje listy
    assert (tmp_path / "na_lata.json").read_text() == stare


def test_seria_z_luka():
    assert N._seria({"2025-11": 1.0, "2026-01": 3.0}) == {"od": "2025-11", "c": [1.0, None, 3.0]}
