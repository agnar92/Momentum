import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd25_opcje_momentum.py')).read()
exec(_s[:_s.index("rows = []")])
rb = np.random.default_rng(1)
def ci(x): return np.percentile([np.mean(rb.choice(x, len(x))) for _ in range(2000)], [2.5, 97.5])
print('wariant | termin | strike | cała próba | I połowa 2013–19 | II połowa 2020–26 | 95 % CI średniej (całość)', flush=True)
for wariant, nm in (('A', 'momentum'), ('B', 'momentum+jakość'), ('C', 'momentum+PEG<2'), ('D', 'losowe'), ('E', 'wszystkie')):
    for h in (1, 3):
        for k, kn in ((1.0, 'ATM'), (1.05, 'OTM5')):
            ser = wyniki_opcji(wariant, h, k, 1.15, 0.05); x = np.array([v for _, v, *_ in ser]); mi = np.array([m for m, *_ in ser]); cut = MIES.index(pd.Period('2020-01', 'M'))
            lo, hi = ci(x); print(f'{nm:18s} {h} mies. {kn:5s} {100 * x.mean():+6.0f} %   {100 * x[mi < cut].mean():+6.0f} %   {100 * x[mi >= cut].mean():+6.0f} %   [{100 * lo:+.0f} %; {100 * hi:+.0f} %]', flush=True)
# różnica momentum - losowe (te same miesiące)
for h, k in ((1, 1.0), (1, 1.05), (3, 1.0)):
    a = dict((m, v) for m, v, *_ in wyniki_opcji('A', h, k, 1.15, 0.05)); e = dict((m, v) for m, v, *_ in wyniki_opcji('E', h, k, 1.15, 0.05)); ks = sorted(set(a) & set(e)); d = np.array([a[m] - e[m] for m in ks]); lo, hi = ci(d)
    print(f'różnica momentum − wszystkie ({h} mies., strike {k}): {100 * d.mean():+.0f} pp na 1 zł premii, CI [{100 * lo:+.0f}; {100 * hi:+.0f}]', flush=True)
