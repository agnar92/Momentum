"""Etap 152: statystyki, SPY, połowy, bootstrap po miesiącach wejścia. Użycie: python3 d57_hosoda_analiza.py KAT_WYNIKOW (t_0..3.json, t_gpw.json) SPY.parquet WYJSCIE.md"""
import sys, json, glob
import numpy as np, pandas as pd
kat, spy_f, out = sys.argv[1:4]
rng = np.random.default_rng(152)
def wczytaj(pliki):
    t1, t2, u = [], [], []
    for f in pliki:
        d = json.load(open(f)); t1 += d["t1"]; t2 += d["t2"]; u += d["uzyte"]
    return pd.DataFrame(t1), pd.DataFrame(t2), pd.DataFrame(u)
t1, t2, uzyte = wczytaj(sorted(glob.glob(kat + "/t_[0-9].json")))
g1, _, guz = wczytaj([kat + "/t_gpw.json"])
spy = pd.read_parquet(spy_f).set_index("Date")["Close"]; spy.index = pd.to_datetime(spy.index)
def spy_ret(a, b):
    sa = spy.reindex(pd.to_datetime(a), method="ffill").values; sb = spy.reindex(pd.to_datetime(b), method="ffill").values
    return sb / sa - 1
def przygotuj(df, start="2015-01-01"):
    df = df[df["d"] >= start].copy()
    otw = int(df["open"].notna().sum()) if "open" in df else 0
    if "open" in df: df = df[df["open"].isna()].copy()
    df["mies"] = df["d"].str[:7]; df["rok"] = df["d"].str[:4].astype(int); df["pol"] = np.where(df["rok"] <= 2020, "2015–20", "2021–26")
    return df, otw
def bootstrap(df, kol, n=5000):
    g = df.groupby("mies")[kol].agg(["sum", "count"]).values
    idx = rng.integers(0, len(g), (n, len(g))); s = g[idx, 0].sum(1); c = g[idx, 1].sum(1)
    m = s / c; return np.percentile(m, [2.5, 97.5])
def maxdd(df, kol="r"):
    x = df.sort_values("dx")[kol].cumsum().values
    return float((x - np.maximum.accumulate(np.r_[0, x])[1:]).min()) if len(x) else np.nan
def serie(df):
    z = (df.sort_values("dx")["r"] < 0).astype(int).values; best = cur = 0
    for v in z: cur = cur + 1 if v else 0; best = max(best, cur)
    return best
def wiersz(nazwa, df, spy_on=True, t2=False, otw=0):
    n = len(df)
    if n == 0: return {"wariant": nazwa, "n": 0}
    df = df.copy(); lo, hi = df.r.quantile([0.01, 0.99]); df["rw"] = df.r.clip(lo, hi)   # obcięcie 1–99 % (luki przy bardzo małym R); dopisane po pierwszym przebiegu
    r = {"wariant": nazwa, "n": n, "cele %": 100 * (df.kind == "cel").mean(), "stopy %": 100 * (df.kind == "stop").mean(), "czas %": 100 * (df.kind == "czas").mean(),
         "śr. %": 100 * df.pct.mean(), "med. %": 100 * df.pct.median(), "E[R]": df.r.mean(), "E[R] obc.": df.rw.mean(), "med. R": df.r.median(), "E[R] obc. CI": "%.2f…%.2f" % tuple(bootstrap(df, "rw")),
         "E[%] CI": "%.1f…%.1f" % tuple(100 * bootstrap(df, "pct")), "czas": df["tyg" if "tyg" in df else "ses"].mean(), "DD(R obc.)": maxdd(df, "rw"), "najgorsza %": 100 * df.pct.min(), "niezamk.": otw}
    for p in ["2015–20", "2021–26"]:
        s = df[df.pol == p]; r["E[R] obc. " + p] = s.rw.mean() if len(s) else np.nan; r["n " + p] = len(s)
    if spy_on:
        sp = spy_ret(df["d"], df["dx"]); r["ponad SPY pp"] = 100 * (df.pct.values - sp).mean()
    if t2:
        r["seria strat"] = serie(df); r["maks seria/spółka"] = int(df.groupby("t").apply(serie).max())
        st = df[df.kind == "stop"]; r["stopy ≤5 sesji %"] = 100 * (st.ses <= 5).mean() if len(st) else np.nan
    return r
lines = ["# Etap 152 — Ichimoku (Hosoda): fale i zasięgi (test tygodniowy i dwuinterwałowy)", ""]
def tab(rows):
    d = pd.DataFrame(rows); return d.to_markdown(index=False, floatfmt=".2f")
# --- dane ---
d1, otw1 = przygotuj(t1)
lines += ["## Dane", f"Spółki USA użyte: {uzyte['t'].nunique()} (świece tygodniowe zbudowane z dziennych yfinance bez korekty o dywidendy; zakres dat danych {uzyte['od'].min()} → {uzyte['do'].max()}). Transakcje z wejściem od 2015-01; lata z wejściami: {sorted(d1.rok.unique())[0]}–{sorted(d1.rok.unique())[-1]}.", ""]
# --- TEST 1 ---
rows = []
for w, nazwa in [("0", "0 (5/5 przed przebiciem B)"), ("B", "B (zamkn. > B)"), ("NT", "NT (zamkn. > max(NT,B))")]:
    rows.append(wiersz(nazwa, d1[d1.w == w], otw=int(((t1.w == w) & (t1.open == 1) & (t1.d >= "2015-01-01")).sum())))
nt = d1[d1.w == "NT"]
rows.append(wiersz("NT, gdy NT > B", nt[nt.ntB == True])); rows.append(wiersz("NT, gdy NT ≤ B", nt[nt.ntB == False]))
lines += ["## Test 1 (tygodniowy), USA", tab(rows), ""]
lines += ["### Test 1 wg roku wejścia (n / E[R] / % celów / śr. % )"]
for w in ["0", "B", "NT"]:
    s = d1[d1.w == w].groupby("rok").agg(n=("r", "size"), ER=("r", "mean"), cele=("kind", lambda x: 100 * (x == "cel").mean()), sr=("pct", lambda x: 100 * x.mean())).reset_index()
    lines += [f"**Wariant {w}**", s.to_markdown(index=False, floatfmt=".2f"), ""]
# GPW
dg, otwg = przygotuj(g1, "2015-01-01")
rows = [wiersz(n, dg[dg.w == w], spy_on=False) for w, n in [("0", "0"), ("B", "B"), ("NT", "NT")]]
lines += [f"## Test 1 (tygodniowy), GPW — {guz['t'].nunique()} spółek, dane tygodniowe od 2018-01, wejścia od {dg['d'].min()}, bez porównania z indeksem", tab(rows), ""]
# --- TEST 2 ---
d2, _ = przygotuj(t2)
otw2 = int(((t2.open == 1) & (t2.d >= "2015-01-01")).sum())
rows = []
for w in ["B", "NT"]:
    for st in ["A", "B"]:
        for thr in [3, 5, 10]:
            for f5 in [0, 1]:
                s = d2[(d2.w == w) & (d2.stop == st) & (d2.thr == thr) & (d2.f5 == f5)]
                r = wiersz(f"{w} | stop {st} | RR≥{thr}" + (" | dz. 5/5" if f5 else ""), s, t2=True); rows.append(r)
rows=[]
for nm,df in [("T1 0",d1[d1.w=="0"]),("T1 B",d1[d1.w=="B"]),("T1 NT",d1[d1.w=="NT"]),("T2 B stopB RR3",d2[(d2.w=="B")&(d2.stop=="B")&(d2.thr==3)&(d2.f5==0)]),("T2 B stopB RR10",d2[(d2.w=="B")&(d2.stop=="B")&(d2.thr==10)&(d2.f5==0)]),("T2 NT stopB RR5",d2[(d2.w=="NT")&(d2.stop=="B")&(d2.thr==5)&(d2.f5==0)])]:
    df=df.copy(); df["roz"]=df.pct-spy_ret(df["d"],df["dx"]); rows.append({"zestaw":nm,"n":len(df),"śr. wynik % ":100*df.pct.mean(),"różnica vs SPY pp":100*df.roz.mean(),"CI":"%.2f…%.2f"%tuple(100*bootstrap(df,"roz"))})
lines += ["## Różnica wyniku transakcji względem SPY w tym samym okresie trzymania (bootstrap po miesiącach)", tab(rows), ""]
lines += ["## Test 2 (dwa interwały)", f"Niezamknięte do końca danych (wyłączone): {otw2}.", tab(rows), ""]
open(out, "w").write("\n".join(lines))
print("\n".join(lines))
