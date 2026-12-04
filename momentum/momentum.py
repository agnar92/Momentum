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
    """Dodaje wynik fundamentalny Quality/Growth/Valuation i 10-procentowe potwierdzenie Momentum."""
    raw = surowe(ceny, benchmark)
    keys = ("ret_12_1", "rs_12_1", "rs_6m")
    for r in rows:
        m = raw.get(r["t"], {})
        p = {}
        for key in keys:
            # Percentyle są liczone na wspólnym uniwersum wszystkich kandydatów.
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
        fundamental = o.get("fundamental")
        if not _ok(fundamental):
            growth, quality, value = o.get("wzrost"), o.get("sila"), o.get("wycena")
            fundamental = ((0.30 * growth + 0.40 * quality + 0.20 * value) / 0.90
                           if all(_ok(x) for x in (growth, quality, value)) else None)
        combined = 0.90 * fundamental + 0.10 * momentum if _ok(fundamental) and _ok(momentum) else None
        r["momentum"] = {**m, "percentyle": p, "score": round(momentum, 2) if momentum is not None else None}
        r["fundamental_score"] = round(fundamental, 6) if fundamental is not None else None
        r["garp_score"] = r["fundamental_score"]  # alias zgodności dla istniejących widoków
        r["combined_score"] = round(combined, 6) if combined is not None else None
    ranked = sorted((r for r in rows if r.get("combined_score") is not None),
                    key=lambda r: r["combined_score"], reverse=True)
    for i, r in enumerate(ranked, 1):
        r["combined_rank"] = i
    return rows
