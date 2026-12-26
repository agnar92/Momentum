"""Etap 152b: statystyki zgodności interwałów. Użycie: python3 d58_analiza.py KAT SPY.parquet WYJSCIE.md"""
import sys, json, glob
import numpy as np, pandas as pd
kat, spy_f, out = sys.argv[1:4]
rng = np.random.default_rng(1520)
rows, uz = [], 0
for f in sorted(glob.glob(kat + "/z_[0-9].json")):
    d = json.load(open(f)); rows += d["t"]; uz += d["uzyte"]
df = pd.DataFrame(rows); df = df[df.d >= "2015-01-01"]
otw = df[df.open == 1]; df = df[df.open.isna()].copy()
df["mies"] = df.d.str[:7]; df["rok"] = df.d.str[:4].astype(int)
spy = pd.read_parquet(spy_f).set_index("Date")["Close"]; spy.index = pd.to_datetime(spy.index)
def sret(a, b): return spy.reindex(pd.to_datetime(b), method="ffill").values / spy.reindex(pd.to_datetime(a), method="ffill").values - 1
def boot(g, kol, n=5000):
    a = g.groupby("mies")[kol].agg(["sum", "count"]).values
    i = rng.integers(0, len(a), (n, len(a))); m = a[i, 0].sum(1) / a[i, 1].sum(1); return np.percentile(m, [2.5, 97.5])
def serie(g):
    best = cur = 0
    for v in (g.sort_values("dx").r < 0).values: cur = cur + 1 if v else 0; best = max(best, cur)
    return best
res = []
for (w, mc, f5, thr), g in df.groupby(["w", "mc", "f5", "thr"]):
    if len(g) < 5: continue
    lo, hi = g.r.quantile([.01, .99]); g = g.assign(rw=g.r.clip(lo, hi))
    ci = boot(g, "rw"); p1, p2 = g[g.rok <= 2020], g[g.rok > 2020]
    res.append({"war": w, "miesięczny": ["brak", "", "M2", "", "", "M5"][mc], "dz.5/5": "tak" if f5 else "nie", "RR≥": thr or "–", "n": len(g),
        "cele %": 100 * (g.kind == "cel").mean(), "stopy %": 100 * (g.kind == "stop").mean(), "czas %": 100 * (g.kind == "czas").mean(),
        "śr. %": 100 * g.pct.mean(), "E[R] obc.": g.rw.mean(), "CI": "%.2f…%.2f" % tuple(ci), "med.R": g.r.median(), "tyg": g.tyg.mean(),
        "E[R] 15–20": p1.rw.mean() if len(p1) else np.nan, "n1": len(p1), "E[R] 21–26": p2.rw.mean() if len(p2) else np.nan, "n2": len(p2),
        "vs SPY pp": 100 * (g.pct.values - sret(g.d, g.dx)).mean(), "maks seria/spółka": int(g.groupby("t").apply(serie).max())})
r = pd.DataFrame(res)
txt = ["# Etap 152b — zgodność interwałów (miesięczny → tygodniowy → dzienne wejście; zarządzanie tygodniowe)", "",
       f"Spółki USA użyte: {uz} (wymagane ≥ 90 miesięcy historii; świece miesięczne z plików użytkownika, tygodniowe i dzienne z yfinance bez dywidend). Wejścia 2015-01 → 2026-12; niezamknięte (wyłączone): {len(otw)}. Zestawy: wariant × warunek miesięczny × dzienne 5/5 × RR.", "",
       r.to_markdown(index=False, floatfmt=".2f"), ""]
open(out, "w").write("\n".join(txt)); print("\n".join(txt))
