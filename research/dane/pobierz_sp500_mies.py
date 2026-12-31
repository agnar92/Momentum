"""S&P 500 miesięcznie od 1962: ^GSPC (+0,25 % / mies. za dywidendy) do 1993, potem SPY z dywidendami (Yahoo)."""
import numpy as np, pandas as pd, yfinance as yf
g, s = (yf.Ticker(t).history(period='max', interval='1mo', auto_adjust=True).Close.dropna() for t in ('^GSPC', 'SPY'))
g, s = (np.log(x.groupby(x.index.tz_localize(None).to_period('M')).last()).diff() for x in (g, s)); r = (g + .0025).loc['1962':]; r.update(s.dropna()); r = r[r.index <= '2026-11']; pd.DataFrame(dict(m=r.index.astype(str), r=r.values)).to_parquet('sp500_mies.parquet'); print(len(r), r.isna().sum())
