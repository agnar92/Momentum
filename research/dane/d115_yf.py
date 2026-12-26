"""Etap 177: niezależne źródło do kontroli - roczne sprawozdania z yfinance -> yf_roczne177.parquet."""
import os, sys, time, concurrent.futures as cf, pandas as pd, yfinance as yf
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SUR = os.environ.get('YFDIR', '/tmp/yf177'); os.makedirs(SUR, exist_ok=True)
def pob(t):
    f = f'{SUR}/{t}.parquet'
    if os.path.exists(f): return 'ok'
    for p in range(4):
        try:
            x = yf.Ticker(t.replace('.', '-')); cz = []
            for d in (x.income_stmt, x.balance_sheet, x.cashflow):
                if d is None or d.empty: raise ValueError('pusto')
                cz.append(d.stack().rename_axis(['pole', 'end']).rename('val').reset_index())
            pd.concat(cz).assign(t=t, waluta=x.history_metadata.get('currency')).to_parquet(f, index=False); return 'ok'
        except Exception as e:
            err = str(e)[:80]; time.sleep(20 if '429' in err or 'Rate' in err else 2 * (p + 1))
    return err
if __name__ == '__main__':
    X = pd.read_parquet(('uniwersum177.parquet' if os.path.exists('uniwersum177.parquet') else 'uniwersum174.parquet')); T = sorted(X[X.rok >= 2023].t.unique()); print('tickery', len(T), flush=True)
    with cf.ThreadPoolExecutor(3) as ex: w = list(ex.map(pob, T))
    bad = {t: x for t, x in zip(T, w) if x != 'ok'}; print('bez danych', len(bad), bad)
    d = pd.concat([pd.read_parquet(f'{SUR}/{f}') for f in sorted(os.listdir(SUR))]); d = d[d.val.notna()]; d.to_parquet('yf_roczne177.parquet', index=False, compression='zstd'); print(len(d), d.t.nunique())
