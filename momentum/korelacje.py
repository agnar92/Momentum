"""Korelacja kursów spółek (skaner: „↔ chodzi jak …”).

Użytkownik, grudzień 2026: dwie spółki, których kursy chodzą razem, to w portfelu jeden zakład. Liczymy korelację
tygodniowych zmian kursu z ostatnich 2 lat (te same tygodnie, co najmniej pół roku wspólnych notowań) między spółkami
spełniającymi metodę lub do obserwacji i zapisujemy w wierszu listy pary ≥ 0,7. Tylko informacja — nie zmienia werdyktu.
"""
from __future__ import annotations

import pandas as pd

TYGODNI = 104       # 2 lata
MIN_TYG = 26        # para liczy się przy co najmniej pół roku wspólnych tygodni
PROG = 0.7          # „chodzą razem”
MAX_PAR = 5         # najwyżej tyle par na spółkę (najsilniejsze)


def pary(ceny, tygodni=TYGODNI, prog=PROG, max_par=MAX_PAR):
    """`ceny` = {T: {d: [daty tygodniowe], c: [zamknięcia]}} → {T: [[T2, r], …]} malejąco po r, tylko r ≥ `prog`."""
    serie = {t: pd.Series(k["c"], index=k["d"], dtype="float64") for t, k in (ceny or {}).items()
             if k and k.get("d") and k.get("c") and len(k["d"]) == len(k["c"])}
    if len(serie) < 2:
        return {}
    df = pd.DataFrame({t: s[~s.index.duplicated(keep="last")] for t, s in serie.items()}).sort_index()
    df = df.where(df > 0).iloc[-(tygodni + 1):]
    kor = df.pct_change(fill_method=None).iloc[1:].corr(min_periods=MIN_TYG)
    out = {}
    for t in kor.columns:
        s = kor[t].drop(t).dropna()
        s = s[s >= prog].sort_values(ascending=False).head(max_par)
        if len(s):
            out[t] = [[t2, round(float(r), 2)] for t2, r in s.items()]
    return out
