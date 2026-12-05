"""Czyste obliczenia pomocniczego momentum i łącznego rankingu fundamentalnego."""
from __future__ import annotations

import math


def _ok(value):
    return isinstance(value, (int, float)) and math.isfinite(value)


def _returns(series, start_date, end_date):
    by_date = dict(zip(series[0], series[1]))
    if start_date not in by_date or end_date not in by_date or by_date[start_date] <= 0:
        return None
    return by_date[end_date] / by_date[start_date] - 1


def surowe(ceny, benchmark="SPY"):
    """Liczy zwrot 12–1 (52 tygodnie kończące się 4 tygodnie temu), RS 12–1 i RS 6M vs SPY."""
    ref = ceny.get(benchmark)
    if not ref or len(ref[0]) < 57 or len(ref[1]) < 57:
        return {}
    ref_dates = ref[0]
    out = {}
    for ticker, series in ceny.items():
        if ticker == benchmark or not series or len(series[0]) < 57 or len(series[1]) < 57:
            continue
        dates = series[0]
        common = [d for d in dates if d in set(ref_dates)]
        if len(common) < 57:
            continue
        # 12–1: 52 tygodnie kończące się 4 tygodnie temu; pomijamy ostatnie 4 tygodnie.
        start_12_1, end_12_1 = common[-57], common[-5]
        start_6m, end_6m = common[-27], common[-1]
        own_12_1 = _returns(series, start_12_1, end_12_1)
        spy_12_1 = _returns(ref, start_12_1, end_12_1)
        own_6m = _returns(series, start_6m, end_6m)
        spy_6m = _returns(ref, start_6m, end_6m)
        if all(_ok(x) for x in (own_12_1, spy_12_1, own_6m, spy_6m)):
            out[ticker] = {
                "ret_12_1": own_12_1,
                "rs_12_1": own_12_1 - spy_12_1,
                "rs_6m": own_6m - spy_6m,
                "data_od": start_12_1,
                "data_do": end_12_1,
                "data_6m_od": start_6m,
                "data_6m_do": end_6m,
            }
    return out



def ocen(rows, ceny, benchmark="SPY"):
    """Dodaje niezależne, pomocnicze miary Momentum; nie tworzy wyniku łączonego ani rankingu."""
    raw = surowe(ceny, benchmark)
    keys = ("ret_12_1", "rs_12_1", "rs_6m")
    for r in rows:
        m = raw.get(r["t"], {})
        p = {}
        for key in keys:
            vals = [raw.get(x["t"], {}).get(key) for x in rows]
            valid = sorted(v for v in vals if _ok(v))
            v = m.get(key)
            p[key] = ((sum(x < v for x in valid) + 0.5 * sum(x == v for x in valid)) / len(valid)
                      if _ok(v) and len(valid) >= 5 else None)
        components = [p[k] for k in keys]
        score = (0.4 * p["ret_12_1"] + 0.4 * p["rs_12_1"] + 0.2 * p["rs_6m"]) * 10 if all(x is not None for x in components) else None
        fundamental = (r.get("oceny") or {}).get("fundamental")
        r["momentum"] = {**m, "percentyle": p, "score": round(score, 2) if score is not None else None}
        r["fundamental_score"] = round(fundamental, 6) if _ok(fundamental) else None
        r["garp_score"] = r["fundamental_score"]  # alias zgodności ze starszymi widokami
    return rows
