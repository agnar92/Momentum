"""Etap 152: scala pobrane dzienne OHLC (yfinance, auto_adjust=False) do pliku JSONL dla Node (d57_hosoda.js).
Spółka ze skokiem zamknięcia >= 4x lub <= -75 % w sesji (niewykryty split / błąd) wypada. Użycie: python3 d57_przygotuj.py KATALOG_PARQUETOW WYJSCIE.jsonl"""
import sys, glob, json
import pandas as pd
kat, out = sys.argv[1], sys.argv[2]
d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(kat + "/*.parquet"))])
d = d.rename(columns={d.columns[0]: "Date", d.columns[1]: "Ticker"}) if "Ticker" not in d.columns else d
d = d.dropna(subset=["Close", "High", "Low", "Open"])
n_ok = n_skok = 0
with open(out, "w") as f:
    for t, g in d.groupby("Ticker"):
        g = g.sort_values("Date")
        if len(g) < 400: continue
        c = g["Close"].values
        r = c[1:] / c[:-1]
        if (r >= 4).any() or (r <= 0.25).any() or (g["Low"].values <= 0).any():
            n_skok += 1; continue
        f.write(json.dumps({"t": t, "x": [str(v)[:10] for v in g["Date"]], "o": [round(float(v), 4) for v in g["Open"]],
                            "h": [round(float(v), 4) for v in g["High"]], "l": [round(float(v), 4) for v in g["Low"]],
                            "c": [round(float(v), 4) for v in c]}) + "\n")
        n_ok += 1
print("spółek:", n_ok, "wykluczonych (skok):", n_skok)
