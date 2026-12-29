"""Etap 193: biblioteka danych Kennetha Frencha - co dzialalo najlepiej (miesiecznie, do X 2026).

Uzycie: python r193_french.py KATALOG   (pobiera wszystkie *_CSV.zip i zapisuje KATALOG/*.csv)
"""
import glob, io, os, re, sys, urllib.parse, urllib.request, zipfile
import numpy as np
import pandas as pd

BAZA = 'https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/'
src = sys.argv[1]
os.makedirs(src, exist_ok=True)
strona = urllib.request.urlopen(BAZA + 'data_library.html').read().decode('latin-1')
for url in sorted(set(re.findall(r'href="(ftp/[^"]*_CSV\.zip)"', strona, re.I))):
    nazwa = os.path.join(src, os.path.basename(url)[:-4] + '.zip')
    if not os.path.exists(nazwa):
        dane = urllib.request.urlopen(BAZA + urllib.parse.quote(url)).read()
        open(nazwa, 'wb').write(dane)
    zipfile.ZipFile(nazwa).extractall(src)

def parse(path):
    lines = open(path, encoding='latin-1').read().splitlines()
    out, title, i = [], '', 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith(','):
            cols = [c.strip() for c in s.split(',')[1:]]
            rows, j = [], i + 1
            while j < len(lines):
                p = [x.strip() for x in lines[j].split(',')]
                if not re.fullmatch(r'\d{6}', p[0]) or len(p) != len(cols) + 1: break
                rows.append(p); j += 1
            if rows:
                df = pd.DataFrame([r[1:] for r in rows], columns=cols,
                                  index=pd.PeriodIndex([f'{r[0][:4]}-{r[0][4:]}' for r in rows], freq='M')).apply(pd.to_numeric, errors='coerce')
                out.append((title, df.mask(df <= -99.99) / 100))
            title, i = '', max(j, i + 1)
        else:
            if s: title = s
            i += 1
    return out
data = {}
for f in sorted(glob.glob(src + '/*.csv')):
    n = os.path.basename(f)[:-4]
    if re.search(r'daily|weekly|Wout_Div|Breakpoints', n, re.I): continue
    data[n] = parse(f)
P = lambda s: pd.Period(s, 'M')
ff = data['F-F_Research_Data_Factors'][0][1]
RF, MKT = ff['RF'], ff['Mkt-RF'] + ff['RF']
def met(r, m, a, b, rf=RF):
    r = r[a:b]
    if len(r) < 0.98 * ((P(b) - P(a)).n + 1) or r.isna().mean() > 0.02: return None
    x = pd.concat([r, m, rf], axis=1, join='inner').dropna(); x.columns = list('rmf')
    cagr = lambda s: np.prod(1 + s) ** (12 / len(s)) - 1
    w = (1 + x.r).cumprod(); dd = (w / w.cummax().clip(lower=1) - 1).min()
    e, me = x.r - x.f, x.m - x.f
    beta = np.cov(e, me)[0, 1] / me.var()
    res = e - beta * me
    X = np.c_[np.ones(len(e)), me]; se = np.sqrt(res.var(ddof=2) * np.linalg.inv(X.T @ X)[0, 0])
    d = x.r - x.m
    return dict(cagr=100*cagr(x.r), nad=100*(cagr(x.r)-cagr(x.m)), sh=e.mean()/e.std()*12**.5, dd=100*dd,
                beta=beta, alfa=1200*res.mean(), t=res.mean()/se, t_nad=d.mean()/d.std()*len(d)**.5)
def row(name, r, m=MKT, wins=(('1963-07','2002-12'),('2003-01','2026-10'),('2015-01','2026-10'),('1963-07','2026-10'))):
    out = {'nazwa': name}
    for (a, b), k in zip(wins, ['A','B','C','F']):
        v = met(r, m, a, b)
        if v: out.update({f'{k}_{n}': val for n, val in v.items()})
    return out
# ---- 1. wszystkie portfele USA: tylko duże spółki, ważone kapitalizacją
US = [n for n in data if not re.match(r'(Developed|Europe|Japan|Asia|North_America|Emerging|F-F)', n)]
rows = []
for n in US:
    if 'Industry' in n or n == 'Portfolios_Formed_on_ME': continue
    vw = data[n][0][1]
    for c in vw.columns:
        sized = bool(re.match(r'(SMALL|BIG|ME\d)', c))
        big = (not sized) or c.startswith('BIG') or bool(re.match(r'ME(4|5) ' if '5x5' in n else r'ME(8|9|10) ', c))
        if '10x10' in n and sized: big = c.startswith('BIG') or bool(re.match(r'ME(8|9|10) ', c))
        nf = next((df for t, df in data[n] if 'Number of Firms' in t), None)
        if nf is not None and (c not in nf or nf[c]['1963-07':].median() * 100 < 30): continue
        if big: rows.append(row(f'{n} | {c}', vw[c]))
R = pd.DataFrame(rows)
full = R.dropna(subset=['A_sh','B_sh'])
print('portfeli dużych z pełną historią:', len(full))
m = row('RYNEK', MKT); M = pd.Series(m)
print(M.drop('nazwa').astype(float).round(2).to_string())
pd.set_option('display.width', 250)
cols = ['nazwa','A_cagr','A_nad','A_sh','B_cagr','B_nad','B_sh','B_t','B_dd','F_cagr','F_dd']
top = full.sort_values('A_sh', ascending=False).head(20)
print('\nTOP 20 wg Sharpe 1963-2002 i co potem\n', top[cols].round(2).to_string(index=False))
print('\nich średnia nadwyżka potem:', top.B_nad.mean().round(2), 'bije rynek:', (top.B_nad>0).sum())
print('mediana wszystkich B_nad', full.B_nad.median().round(2), 'udział bijących', (full.B_nad>0).mean().round(2))
print('korelacja rang Sharpe A vs B', full.A_sh.rank().corr(full.B_sh.rank()).round(2))
print('\nTOP 15 wg Sharpe 1963-2026\n', full.sort_values('F_sh', ascending=False).head(15)[cols+['F_sh','F_t']].round(2).to_string(index=False))
print('\nTOP 15 wg CAGR 2003-2026\n', full.sort_values('B_cagr', ascending=False).head(15)[cols].round(2).to_string(index=False))
R.to_csv(src + '/wynik_usa_duze.csv', index=False)
# ---- 2. jeden czysty przedstawiciel każdego pomysłu
def col(f, c, i=0): return data[f][i][1][c]
pick = {
 'Rynek USA': MKT,
 'Duże: momentum (górne 30 %, 12-2)': col('6_Portfolios_ME_Prior_12_2','BIG HiPRIOR'),
 'Momentum: górny decyl': col('10_Portfolios_Prior_12_2','Hi PRIOR'),
 'Duże: rentowność OP': col('6_Portfolios_ME_OP_2x3','BIG HiOP'),
 'Duże: mało inwestują': col('6_Portfolios_ME_INV_2x3','BIG LoINV'),
 'Duże: tanie B/M': col('6_Portfolios_2x3','BIG HiBM'),
 'Duże: drogie B/M (wzrostowe)': col('6_Portfolios_2x3','BIG LoBM'),
 'Duże: tanie E/P': col('6_Portfolios_ME_EP_2x3','BIG HiEP'),
 'Duże: tanie CF/P': col('6_Portfolios_ME_CFP_2x3','BIG HiCFP'),
 'Duże: wysoka dywidenda': col('6_Portfolios_ME_DP_2x3','BIG HiDP'),
 'Niska beta (kwintyl)': col('Portfolios_Formed_on_BETA','Lo 20'),
 'Wysoka beta (kwintyl)': col('Portfolios_Formed_on_BETA','Hi 20'),
 'Niska zmienność (kwintyl)': col('Portfolios_Formed_on_VAR','Lo 20'),
 'Wysoka zmienność (kwintyl)': col('Portfolios_Formed_on_VAR','Hi 20'),
 'Niskie accruals (kwintyl)': col('Portfolios_Formed_on_AC','Lo 20'),
 'Skup akcji (ujemna emisja)': col('Portfolios_Formed_on_NI','< 0'),
 'Duża emisja akcji (decyl)': col('Portfolios_Formed_on_NI','Hi 10'),
 'Duże: przegrani 5 lat (odwrócenie)': col('6_Portfolios_ME_Prior_60_13','BIG LoPRIOR'),
 'Duże: przegrani 1 mies.': col('6_Portfolios_ME_Prior_1_0','BIG LoPRIOR'),
 'Duże+OP+tanie': col('32_Portfolios_ME_BEME_OP_2x4x4','BIG HiBM HiOP'),
 'Duże+OP+mało inwest.': col('32_Portfolios_ME_OP_INV_2x4x4','BIG HiOP LoINV'),
}
ind = data['49_Industry_Portfolios'][0][1]
for look, k in ((6,5),(12,5),(6,10)):
    past = (1+ind).rolling(look).apply(np.prod, raw=True).shift(1)
    rk = past.rank(axis=1, ascending=False)
    pick[f'Momentum branżowe: {k} z 49, {look} mies.'] = ind.where(rk <= k).mean(axis=1)
pick['50/50 momentum + rentowność (duże)'] = (pick['Duże: momentum (górne 30 %, 12-2)'] + pick['Duże: rentowność OP']) / 2
pick['50/50 momentum + tanie (duże)'] = (pick['Duże: momentum (górne 30 %, 12-2)'] + pick['Duże: tanie B/M']) / 2
T = pd.DataFrame([row(k, v) for k, v in pick.items()])
T.to_csv(src + '/wynik_pomysly.csv', index=False)
print('\nPOMYSŁY\n', T[['nazwa','A_cagr','A_sh','B_cagr','B_nad','B_sh','B_t','C_cagr','C_nad','F_cagr','F_nad','F_sh','F_dd','F_beta','F_alfa','F_t']].round(2).to_string(index=False))
# dekady
dec = {k: {f'{y}s': 100*(np.prod(1+v[f'{y}-01':f'{y+9}-12'].dropna())**(12/len(v[f'{y}-01':f'{y+9}-12'].dropna()))-np.prod(1+MKT[f'{y}-01':f'{y+9}-12'])**(12/len(MKT[f'{y}-01':f'{y+9}-12']))) for y in range(1970,2030,10)} for k, v in pick.items()}
print('\nnadwyżka nad rynkiem wg dekad (pp/rok)\n', pd.DataFrame(dec).T.round(1).to_string())
# ---- 3. inne rynki (USD), 1991-2026
regs = ['North_America','Developed','Developed_ex_US','Europe','Japan','Asia_Pacific_ex_Japan','Emerging']
W = (('1991-07','2026-10'),('2003-01','2026-10'))
out = []
for g in regs:
    pre = 'Emerging_Markets_' if g == 'Emerging' else g + '_'
    fac = data[('Emerging' if g=='Emerging' else g) + '_5_Factors'][0][1]
    mk = fac['Mkt-RF'] + fac['RF']
    for lab, f, c in (('momentum','6_Portfolios_ME_Prior_12_2','BIG HiPRIOR'),('rentowność','6_Portfolios_ME_OP','BIG HiOP'),
                      ('mało inwest.','6_Portfolios_ME_INV','BIG LoINV'),('tanie B/M','6_Portfolios_ME_BE-ME','BIG HiBM'),('drogie B/M','6_Portfolios_ME_BE-ME','BIG LoBM')):
        r = data[pre + f][0][1][c]
        v = row(f'{g}|{lab}', r, mk, W)
        out.append(dict(region=g, styl=lab, nad=v.get('A_nad'), nad03=v.get('B_nad'), sh=v.get('A_sh'), t=v.get('A_t')))
    v = row(g, mk, mk, W); out.append(dict(region=g, styl='rynek (CAGR)', nad=v['A_cagr'], nad03=v['B_cagr'], sh=v['A_sh']))
O = pd.DataFrame(out)
O.to_csv(src + '/wynik_regiony.csv', index=False)
for c in ['nad','nad03','sh','t']:
    print('\nREGIONY', c, '\n', O.pivot(index='region', columns='styl', values=c).round(2).to_string())
# ---- 4. branże: czy najlepsze się utrzymują
I = pd.DataFrame([row(c, ind[c]) for c in ind]).dropna(subset=['A_sh','B_sh'])
print('\nBRANŻE top 8 wg 1963-2002\n', I.sort_values('A_sh',ascending=False).head(8)[cols[:-2]].round(2).to_string(index=False))
