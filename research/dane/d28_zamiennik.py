"""Etap 140: zamiennik akcji — głęboko ITM call 12 mies. na puli jakościowej Q (modelowany)."""
import os
_s = open('d25_opcje_momentum.py').read(); exec(_s[:_s.index("rows = []")])
H = 12
def dane(k, m, s):
    out = []
    for mi in range(12, NM - H):
        ids = np.flatnonzero(INU[:, mi] & QOK[:, mi] & np.isfinite(VOL[:, mi]) & np.isfinite(PX[:, mi]) & np.isfinite(PX[:, mi + H]))
        if len(ids) < 10: continue
        sig = VOL[ids, mi] * m; prem = bs_call(np.maximum(sig, 0.05), 1.0, k) * (1 + s)
        R = PX[ids, mi + H] / PX[ids, mi]
        pay = np.maximum(R - k, 0); repl = pay + (1 - prem) * 1.02 - 1       # na 1 zł ekspozycji
        out.append((MIES[mi], R.mean() - 1, repl.mean(), float(prem.mean()), float(np.mean(pay <= 0))))
    return pd.DataFrame(out, columns=['m', 'akcje', 'zam', 'prem', 'bez'])
L = ['# Etap 140 — zamiennik akcji: ITM call 12 mies. na puli jakościowej (modelowany)\n',
     '| strike | m | koszt | n startów | akcje śr. | zamiennik śr. | różnica | akcje p5 | zam. p5 | akcje najgorszy | zam. najgorszy | straty akcje | straty zam. | premia / cena | 2013–19 różn. | 2020–25 różn. |', '|' + '---|' * 16]
for k in (0.7, 0.8, 0.9):
    for m in (1.0, 1.15, 1.3):
        for s in (0.0, 0.05, 0.10):
            d = dane(k, m, s); a, z = d.akcje, d.zam; h1 = d.m < pd.Period('2020-01', 'M')
            L.append(f'| {k} | {m} | {s:.0%} | {len(d)} | {a.mean():+.1%} | {z.mean():+.1%} | {(z-a).mean()*100:+.1f} pp | {a.quantile(.05):+.0%} | {z.quantile(.05):+.0%} | {a.min():+.0%} | {z.min():+.0%} | {(a<0).mean():.0%} | {(z<0).mean():.0%} | {d.prem.mean():.0%} | {(z-a)[h1].mean()*100:+.1f} | {(z-a)[~h1].mean()*100:+.1f} |')
open('../wyniki/r176_etap140.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
