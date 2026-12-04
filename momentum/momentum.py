"""Czyste obliczenia momentum cenowego i rankingu GARP + Momentum."""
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
    """Liczy 12-1 (pomija ostatnie 4 tygodnie), 12-1 vs SPY i 6M vs SPY."""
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
        end = common[-1]
        start_12_1 = common[-57]
        start_6m = common[-27]
        own_12_1 = _returns(series, start_12_1, end)
        spy_12_1 = _returns(ref, start_12_1, end)
        own_6m = _returns(series, start_6m, end)
        spy_6m = _returns(ref, start_6m, end)
        if all(_ok(x) for x in (own_12_1, spy_12_1, own_6m, spy_6m)):
            out[ticker] = {
                "ret_12_1": own_12_1,
                "rs_12_1": own_12_1 - spy_12_1,
                "rs_6m": own_6m - spy_6m,
                "data_od": start_12_1,
                "data_do": end,
            }
    return out


def _percentyle(values):
    valid = sorted(v for v in values if _ok(v))
    if len(valid) < 5:
        return {}
    return {i: (sum(x < v for x in valid) + 0.5 * sum(x == v for x in valid)) / len(valid)
            for i, v in enumerate(values) if _ok(v)}


def ocen(rows, ceny, benchmark="SPY"):
    """Dodaje osobne wyniki GARP, Momentum i łączony; brak danych nie dostaje punktów neutralnych."""
    raw = surowe(ceny, benchmark)
    keys = ("ret_12_1", "rs_12_1", "rs_6m")
    pct = {key: _percentyle([raw.get(r["t"], {}).get(key) for r in rows]) for key in keys}
    for r in rows:
        m = raw.get(r["t"], {})
        p = {}
        for key in keys:
            # percentyle są liczone na wspólnym uniwersum wszystkich kandydatów.
            vals = [raw.get(x["t"], {}).get(key) for x in rows]
            valid = sorted(v for v in vals if _ok(v))
            v = m.get(key)
            if _ok(v) and len(valid) >= 5:
                p[key] = (sum(x < v for x in valid) + 0.5 * sum(x == v for x in valid)) / len(valid)
            else:
                p[key] = None
        components = [p[k] for k in keys]
        momentum = (0.4 * p["ret_12_1"] + 0.4 * p["rs_12_1"] + 0.2 * p["rs_6m"]) * 10 if all(x is not None for x in components) else None
        o = r.get("oceny") or {}
        growth, quality, value = o.get("wzrost"), o.get("sila"), o.get("wycena")
        garp = (0.40 * growth + 0.35 * quality + 0.25 * value
                if all(_ok(x) for x in (growth, quality, value)) else None)
        combined = 0.70 * garp + 0.30 * momentum if _ok(garp) and _ok(momentum) else None
        r["momentum"] = {**m, "percentyle": p, "score": round(momentum, 2) if momentum is not None else None}
        r["garp_score"] = round(garp, 2) if garp is not None else None
        r["combined_score"] = round(combined, 2) if combined is not None else None
    ranked = sorted((r for r in rows if r.get("combined_score") is not None),
                    key=lambda r: r["combined_score"], reverse=True)
    for i, r in enumerate(ranked, 1):
        r["combined_rank"] = i
    return rows
