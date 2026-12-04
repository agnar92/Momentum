from momentum import momentum as M


def _series(values, dates):
    return (dates, values, [])


def test_momentum_12_1_i_sila_wzgledem_sp500():
    dates = [f"2025-W{i:02d}" for i in range(1, 61)]
    spy = [100 * (1.002 ** i) for i in range(60)]
    ceny = {"SPY": _series(spy, dates)}
    for i in range(6):
        ceny[f"T{i}"] = _series([100 * ((1.002 + i * 0.0005) ** j) for j in range(60)], dates)

    raw = M.surowe(ceny)
    assert set(raw) == {f"T{i}" for i in range(6)}
    assert raw["T0"]["ret_12_1"] > 0
    assert raw["T0"]["data_od"] == dates[-57]
    assert raw["T0"]["data_do"] == dates[-5]
    assert raw["T0"]["data_6m_od"] == dates[-27]
    assert raw["T0"]["data_6m_do"] == dates[-1]
    assert raw["T0"]["rs_12_1"] < raw["T5"]["rs_12_1"]
    assert raw["T0"]["rs_6m"] < raw["T5"]["rs_6m"]


def test_score_laczony_oddziela_garp_i_momentum():
    dates = [f"2025-W{i:02d}" for i in range(1, 61)]
    spy = [100 * (1.001 ** i) for i in range(60)]
    ceny = {"SPY": _series(spy, dates)}
    rows = []
    for i in range(6):
        ticker = f"T{i}"
        ceny[ticker] = _series([100 * ((1.001 + i * 0.0008) ** j) for j in range(60)], dates)
        rows.append({"t": ticker, "oceny": {"wzrost": 5 + i * 0.5, "sila": 6, "wycena": 7}})

    M.ocen(rows, ceny)
    assert rows[-1]["momentum"]["score"] > rows[0]["momentum"]["score"]
    expected = (0.30 * rows[-1]["oceny"]["wzrost"] + 0.40 * rows[-1]["oceny"]["sila"] + 0.20 * rows[-1]["oceny"]["wycena"]) / 0.90
    assert abs(rows[-1]["fundamental_score"] - expected) < 1e-6
    assert rows[-1]["garp_score"] == rows[-1]["fundamental_score"]
    expected_total = 0.90 * rows[-1]["fundamental_score"] + 0.10 * rows[-1]["momentum"]["score"]
    assert abs(rows[-1]["combined_score"] - expected_total) < 0.02
    assert rows[-1]["combined_score"] > rows[0]["combined_score"]
    assert rows[-1]["combined_rank"] == 1


def test_brak_historii_nie_dostaje_neutralnego_wyniku():
    dates = [f"2025-W{i:02d}" for i in range(1, 30)]
    ceny = {"SPY": _series([100 + i for i in range(29)], dates),
            "SHORT": _series([100 + i for i in range(29)], dates)}
    rows = [{"t": "SHORT", "oceny": {"wzrost": 8, "sila": 8, "wycena": 8}}]
    M.ocen(rows, ceny)
    assert rows[0]["momentum"]["score"] is None
    assert rows[0]["combined_score"] is None
