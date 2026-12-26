"""Etap 152f. Użycie: python3 d62_analiza.py KAT WYJSCIE.md"""
import sys, json, glob
import numpy as np, pandas as pd
kat, out = sys.argv[1:3]; rng = np.random.default_rng(1521)
rows = []; uz = 0
for f in sorted(glob.glob(kat + "/k_[0-9].json")):
    d = json.load(open(f)); rows += d["t"]; uz += d["uzyte"]
df = pd.DataFrame(rows); df = df[df.d >= "2015-01-01"].copy(); df["mies"] = df.d.str[:7]; df["rok"] = df.d.str[:4].astype(int)
def boot(g, kol, n=3000):
    a = g.groupby("mies")[kol].agg(["sum", "count"]).values; i = rng.integers(0, len(a), (n, len(a)))
    m = a[i, 0].sum(1) / a[i, 1].sum(1); return np.percentile(m, [2.5, 97.5])
def wiersz(nazwa, g):
    r = {"zestaw": nazwa, "n": len(g), "spółek": g.t.nunique(), "mediana odl. do N %": 100 * g.dist.median(), "mediana mies. od C": g.odC.median()}
    for H in [26, 52, 104, 156]:
        s = g[g.pokr >= H].copy()
        s["ok"] = ((s.reach.notna()) & (s.reach <= H) & ((s.inval.isna()) | (s.inval > s.reach.fillna(1e9)))).astype(int)
        s["bad"] = (s.inval.notna() & (s.inval <= H) & (s.reach.isna() | (s.inval < s.reach.fillna(1e9)))).astype(int)
        if len(s) < 20: r[f"N≤{H}t %"] = np.nan; continue
        ci = boot(s, "ok"); r[f"N≤{H}t %"] = 100 * s.ok.mean(); r[f"CI{H}"] = "%.0f…%.0f" % tuple(100 * ci); r[f"unieważn.≤{H}t %"] = 100 * s.bad.mean(); r[f"n{H}"] = len(s)
    rr = g[g.reach.notna()]; r["med. tyg. do N"] = rr.reach.median() if len(rr) else np.nan
    return r
res = []
for typ in ["baza", "kijun"]:
    for m2 in [None, 1]:
        g = df[df.typ == typ] if m2 is None else df[(df.typ == typ) & (df.m2 == 1)]
        nm = ("Kijun (dotknięcie)" if typ == "kijun" else "baza (nad Kijun)") + ("" if m2 is None else " + M2")
        res.append(wiersz(nm, g))
        if m2 is None:
            for p, h in [("2015–20", g[g.rok <= 2020]), ("2021–26", g[g.rok > 2020])]: res.append(wiersz(nm + " | " + p, h))
            q = g.dist.quantile([1/3, 2/3]).values
            for nn, h in [("odl. do N najbliższa 1/3", g[g.dist <= q[0]]), ("odl. do N środek", g[(g.dist > q[0]) & (g.dist <= q[1])]), ("odl. do N najdalsza 1/3", g[g.dist > q[1]])]: res.append(wiersz(nm + " | " + nn, h))
            for nn, h in [("C ≤ 12 mies.", g[g.odC <= 12]), ("C > 12 mies.", g[g.odC > 12])]: res.append(wiersz(nm + " | " + nn, h))
r = pd.DataFrame(res)
txt = ["# Etap 152f — wejście przy tygodniowej Kijun a osiągnięcie zasięgu N z fali miesięcznej", "", f"Spółki: {uz}; wejścia 2015-01 → 2026-12; wynik: tygodniowe high ≥ N w H tygodni przed unieważnieniem fali (zamknięcie tygodnia < C miesięczne); horyzont tylko dla wejść z pełnym horyzontem danych.", "", r.to_markdown(index=False, floatfmt=".1f"), ""]
open(out, "w").write("\n".join(txt)); print("\n".join(txt))
