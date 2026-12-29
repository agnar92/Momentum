"""GPW (Fundamenta): WIG20 + mWIG40 + sWIG80, osobny pipeline danych z BiznesRadar i Yahoo Finance, wspólny silnik pięcioetapowej strategii. Progi GPW są robocze i wymagają testu historycznego. Wynik: docs/data/gpw.json.

python gpw.py [--cache DIR] [--out docs/data/gpw.json]
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time

import requests

from momentum import indeksy, metoda, ocena, raporty

INDEKSY = ("WIG20", "mWIG40", "sWIG80")
SKLAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "data", "gpw_sklad.json")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "data", "gpw.json")
UA = {"User-Agent": "Mozilla/5.0 (Fundamenta research bot)"}

# progi GPW (obniżone progi wzrostu względem USA; pozostałe jak w USA) — NIETESTOWANE
BRAK_BF = 99   # jak ocena.BRAK_BF: strata / ujemny zysk brutto = najgorzej
GPW_PROGI = dict(rev_cagr3=0.05, rev_3y=0.16, rok=0.03, lata_wzrostu=0.06)


def sklad(log=print):
    """Skład indeksów z biznesradar.pl; przy błędzie — ostatni zapisany (docs/data/gpw_sklad.json)."""
    out, slug = {}, {}
    for ind in INDEKSY:
        try:
            h = requests.get(f"https://www.biznesradar.pl/gielda/indeks:{ind}", headers=UA, timeout=30).text
            pary = re.findall(r'href="/notowania/([A-Z0-9\-]+)"[^>]*>\s*([A-Z0-9]{2,6})', h)
            t = sorted({x for _, x in pary if x != ind.upper() and x != ind})
            if len(t) >= {"WIG20": 15, "mWIG40": 30, "sWIG80": 60}[ind]:
                out[ind] = t
                slug.update({x: sl for sl, x in pary if x in t})
        except requests.RequestException as e:
            log(f"skład {ind}: błąd ({e})")
    if len(out) == len(INDEKSY):
        json.dump(dict(data=dt.date.today().isoformat(), slug=slug, **out), open(SKLAD, "w"), ensure_ascii=False)
        return dict(out, slug=slug)
    log("skład: używam ostatniego zapisanego")
    d = json.load(open(SKLAD)) if os.path.exists(SKLAD) else {}
    return dict({k: d[k] for k in INDEKSY if k in d}, slug=d.get("slug") or {})


def _wiersz(df, nazwy):
    for n in nazwy:
        if df is not None and n in df.index:
            s = df.loc[n].dropna()
            if len(s):
                return {c.strftime("%Y-%m-%d"): float(v) for c, v in s.items()}
    return {}


MIES = {"sty": 1, "lut": 2, "mar": 3, "kwi": 4, "maj": 5, "cze": 6, "lip": 7, "sie": 8, "wrz": 9, "paź": 10, "lis": 11, "gru": 12}
BR_STRONY = {"rachunek-zyskow-i-strat": ("IncomeRevenues", "IncomeEBIT", "IncomeNetProfit", "IncomeShareholderNetProfit", "IncomeGrossProfit",
                                         "IncomeCostOfSales", "IncomeDistributionExpenses", "IncomeAdministrativExpenses", "IncomeEBITDA", "IncomeInterestExpense",
                                         "IncomeNetIntrestIncome", "IncomeNetFeeExpense", "IncomeBeforTaxProfit"),   # banki
             "przeplywy-pieniezne": ("CashflowOperatingCashflow", "CashflowCapex", "CashflowFCM", "CashflowDividend", "CashflowStockBuyback",
                                     "CashflowShareCapitalCash"),
             "bilans": ("BalanceCapital", "BalanceTotalAssets", "BalanceCurrentLiabilities", "BalanceCash", "BalanceNoncurrentBorrowings",
                        "BalanceNoncurrentObligations", "BalanceCurrentBorrowings", "BalanceCurrentObligations", "BalanceNoncurrentLeasing",
                        "BalanceCurrentLeasing", "BalanceInventory", "BalanceCurrentAssets", "BalanceCurrentReceivables")}


def _koniec(rok, mies):
    m = MIES.get(mies)
    if not m:
        return None
    nast = dt.date(rok + (m == 12), m % 12 + 1, 1)
    return (nast - dt.timedelta(days=1)).isoformat()

def _bez_przyszlosci(e, tx, dzis=None):
    """Koniec okresu z nagłówka biznesradar „(mmm rr)” bywa błędny: PKO 2026/Q1–Q3 dało 2028-03-31… (audyt, grudzień 2026). Data z przyszłości ->
    kolumna kwartalna „2026/Q1” bierze rok z opisu; roczna i inne -> None (kolumna pominięta; „O4K” dostaje potem koniec ostatniego kwartału)."""
    dzis = dzis or dt.date.today()
    if not e or dt.date.fromisoformat(e) <= dzis + dt.timedelta(days=31):
        return e
    mr = re.search(r"(\d{4})\s*/\s*Q", tx)
    if mr:
        k = dt.date(int(mr.group(1)), int(e[5:7]), 1)
        k = _koniec(k.year, next(m for m, n in MIES.items() if n == k.month))
        if dt.date.fromisoformat(k) <= dzis + dt.timedelta(days=31):
            return k
    return None


def _nastepny_okres(daty, dzis=None):
    """Koniec okresu po ostatniej kolumnie (krok = odstęp dwóch ostatnich: kwartał albo rok); None, gdy wypada w przyszłości lub brak danych.
    PKO (grudzień 2026): kwartały 2026 w nagłówku jako „(mar 28)…”, bez „2026/Q1” w opisie."""
    if len(daty) < 2:
        return None
    a, b = dt.date.fromisoformat(daty[-2]), dt.date.fromisoformat(daty[-1])
    krok = round(((b.year - a.year) * 12 + b.month - a.month) / 3) * 3 or 3
    m = b.month + krok
    k = _koniec(b.year + (m - 1) // 12, next(x for x, n in MIES.items() if n == (m - 1) % 12 + 1))
    return k if dt.date.fromisoformat(k) <= (dzis or dt.date.today()) and k not in daty else None   # okres w raporcie musiał się już skończyć


BR_KWARTALY = ("IncomeRevenues", "IncomeEBIT", "IncomeShareholderNetProfit", "IncomeNetProfit",
               "IncomeNetIntrestIncome", "IncomeNetFeeExpense", "IncomeBeforTaxProfit")
# bank (biznesradar nie ma linii „przychody”): przychody = wynik z tytułu odsetek + wynik z tytułu prowizji (użytkownik, grudzień 2026:
# „wynik odsetkowy plus prowizyjny”), EBIT = zysk przed opodatkowaniem (jak ebit_zastepczy dla banków z USA)
BANK_PRZYCH, BANK_EBIT = ("IncomeNetIntrestIncome", "IncomeNetFeeExpense"), "IncomeBeforTaxProfit"


def bank_br(br):
    """Dokłada do danych biznesradar.pl banku pola IncomeRevenues / IncomeEBIT (roczne, kwartalne i O4K) z wyniku odsetkowego,
    prowizyjnego i zysku przed opodatkowaniem. Spółki z linią przychodów zostają bez zmian. Zwraca (br, czy_bank)."""
    if (br.get("IncomeRevenues") or not br.get(BANK_PRZYCH[0])):
        return br, False
    br = dict(br)
    for p in ("", "q"):
        a, b = br.get(p + BANK_PRZYCH[0]) or {}, br.get(p + BANK_PRZYCH[1]) or {}
        if a:
            br[p + "IncomeRevenues"] = {e: v + b[e] for e, v in a.items() if e in b}
        if not br.get(p + "IncomeEBIT") and br.get(p + BANK_EBIT):
            br[p + "IncomeEBIT"] = dict(br[p + BANK_EBIT])
    return br, True


def br_tabela(h, pola):
    """Tabela raportu biznesradar.pl → {pole: {koniec okresu: wartość w zł}}; kolumna „O4K” (ostatnie 4 kwartały) pod kluczem "ttm:<koniec>"."""
    i = h.find('<table class="report-table"')
    if i < 0:
        return {}
    tab = h[i:h.find("</table>", i)]
    kol = []
    for th in re.findall(r'<th class="thq h[^"]*"[^>]*>(.*?)</th>', tab, re.S):
        tx = re.sub(r"<[^>]+>|\s+", " ", th).strip()
        mm = re.search(r"\((\w{3}) (\d{2})\)", tx)
        e = _koniec(2000 + int(mm.group(2)), mm.group(1)) if mm else None
        e0, e = e, _bez_przyszlosci(e, tx)
        if e0 and not e and not tx.startswith("O4K"):
            e = _nastepny_okres([k for k in kol if k and not k.startswith("ttm:")])   # nagłówek bez „rrrr/Qn”: kolejny okres po poprzedniej kolumnie
        kol.append(("ttm:" + e if tx.startswith("O4K") else e) if e else ("ttm:?" if tx.startswith("O4K") else None))
    daty = [k for k in kol if k and not k.startswith("ttm:")]
    kol = [("ttm:" + max(daty) if daty else None) if k == "ttm:?" else k for k in kol]
    out = {}
    for pole in pola:
        w = re.search(r'<tr[^>]*data-field="' + pole + r'".*?</tr>', tab, re.S)
        if not w:
            continue
        tds = re.findall(r'<td class="h[^"]*"[^>]*>(.*?)</td>', w.group(0), re.S)
        for k, td in zip(kol, tds):
            v = re.search(r'<span class="pv"><span>([^<]*)</span>', td)
            if k and v:
                x = v.group(1).replace("\xa0", "").replace(" ", "").replace(",", ".")
                try:
                    out.setdefault(pole, {})[k] = float(x) * 1000      # tys. zł → zł
                except ValueError:
                    pass
    return out


def napraw_daty_br(d, dzis=None):
    """Tabele biznesradar {pole: {koniec okresu: wartość}}: daty z przyszłości → kolejne okresy po ostatniej poprawnej (jak `_nastepny_okres`);
    „ttm:<data z przyszłości>” → „ttm:<ostatni poprawny okres>”. Nie da się ustalić okresu → wartość pominięta."""
    dzis = dzis or dt.date.today()
    gr = (dzis + dt.timedelta(days=31)).isoformat()
    for pole, w in list(d.items()):
        if not isinstance(w, dict) or not any(k > gr if not k.startswith("ttm:") else k[4:] > gr for k in w):
            continue
        daty = sorted(k for k in w if not k.startswith("ttm:") and k <= gr)
        nowe = {k: v for k, v in w.items() if not k.startswith("ttm:") and k <= gr}
        for k in sorted(k for k in w if not k.startswith("ttm:") and k > gr):
            e = _nastepny_okres(daty, dzis)
            if e:
                nowe[e] = w[k]
                daty.append(e)
        for k, v in w.items():
            if k.startswith("ttm:"):
                nowe["ttm:" + (k[4:] if k[4:] <= gr else (max(daty) if daty else "?"))] = v
        d[pole] = nowe
    return d


def pobierz_br(t, slug, cache=None):
    """Roczne sprawozdania z biznesradar.pl (rachunek zysków, przepływy, bilans) — dłuższa historia niż yfinance (od 2007)."""
    p = os.path.join(cache, f"{t}.br.json") if cache else None
    if p and os.path.exists(p) and time.time() - os.path.getmtime(p) < 14 * 86400:
        d = json.load(open(p))
        # v6: kwartały z EBIT (sygnał sprzedaży s. 236 / 259–260, skaner z 4 kwartałów jak MyFund); v7: pola banków — pobieramy ponownie
        # tylko spółki bez linii przychodów (banki), reszta ma w v6 wszystko
        if d.get("_v", 1) >= 7 or (d.get("_v", 1) >= 6 and d.get("IncomeRevenues")):
            return napraw_daty_br(d)   # pamięć podręczna sprzed poprawki dat (PKO 2026 jako 2028)
    out = {"_v": 7}
    for strona, pola in BR_STRONY.items():
        try:
            h = requests.get(f"https://www.biznesradar.pl/raporty-finansowe-{strona}/{slug}", headers=UA, timeout=30).text
            out.update(br_tabela(h, pola))
        except requests.RequestException:
            pass
        time.sleep(1.0)
    # kwartalny rachunek zysków — yfinance daje tylko ~5 kwartałów, za mało do porównań rok do roku
    try:
        h = requests.get(f"https://www.biznesradar.pl/raporty-finansowe-rachunek-zyskow-i-strat/{slug},Q", headers=UA, timeout=30).text
        out.update({"q" + k: v for k, v in br_tabela(h, BR_KWARTALY).items()})
    except requests.RequestException:
        pass
    time.sleep(1.0)
    if p and len(out) > 1:
        json.dump(out, open(p, "w"))
    return out


def pobierz(t, cache=None):
    """Surowe dane yfinance dla tickera GPW (z pamięci podręcznej do 6 dni)."""
    p = os.path.join(cache, f"{t}.json") if cache else None
    if p and os.path.exists(p) and time.time() - os.path.getmtime(p) < 6 * 86400:
        d = json.load(open(p))
        if d.get("v", 1) >= 5:   # v4: data najbliższego raportu (kalendarz raportów); v5: maksima i minima tygodni (Ichimoku)
            return d
    import yfinance as yf
    tk = yf.Ticker(f"{t}.WA")
    inf = tk.info or {}
    f, b, c, q = tk.financials, tk.balance_sheet, tk.cashflow, tk.quarterly_financials
    h = tk.history(period="5y", interval="1wk", auto_adjust=True)
    hc = h.dropna(subset=["Close"]) if h is not None and len(h) else None
    d = dict(
        info={k: inf.get(k) for k in ("longName", "shortName", "sector", "industry", "marketCap", "currentPrice", "trailingPE", "dividendYield",
                                       "sharesOutstanding", "currency", "financialCurrency", "website",
                                       "earningsTimestampStart", "earningsTimestamp", "isEarningsDateEstimate")},
        rev=_wiersz(f, ["Total Revenue", "Operating Revenue"]), ni=_wiersz(f, ["Net Income Common Stockholders", "Net Income"]),
        op=_wiersz(f, ["Operating Income", "EBIT"]), gp=_wiersz(f, ["Gross Profit"]), ebitda=_wiersz(f, ["EBITDA", "Normalized EBITDA"]), interest=_wiersz(f, ["Interest Expense Non Operating", "Interest Expense"]), norm=_wiersz(f, ["Normalized Income"]),
        eq=_wiersz(b, ["Stockholders Equity", "Common Stock Equity"]), assets=_wiersz(b, ["Total Assets"]), lc=_wiersz(b, ["Current Liabilities"]),
        debt=_wiersz(b, ["Total Debt"]), cash=_wiersz(b, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"]),
        ocf=_wiersz(c, ["Operating Cash Flow"]), capex=_wiersz(c, ["Capital Expenditure"]), fcf=_wiersz(c, ["Free Cash Flow"]),
        div=_wiersz(c, ["Cash Dividends Paid", "Common Stock Dividend Paid"]),
        q_rev=_wiersz(q, ["Total Revenue", "Operating Revenue"]), q_ni=_wiersz(q, ["Net Income Common Stockholders", "Net Income"]),
        akcje=_wiersz(b, ["Ordinary Shares Number", "Share Issued"]),
        dps=[[x.strftime("%Y-%m-%d"), float(v)] for x, v in tk.dividends.items()] if len(tk.dividends) else [],
        ceny=[[x.strftime("%Y-%m-%d"), round(float(v), 2)] for x, v in hc["Close"].items()] if hc is not None else [],
        hl=[[round(float(v), 2) for v in hc[k].fillna(hc["Close"])[-metoda.HL_TYG:]] for k in ("High", "Low")] if hc is not None else None, v=5)
    if p:
        json.dump(d, open(p, "w"))
    return d


def scal_br(d, br):
    """Zastępuje roczne serie yfinance (4–5 lat) seriami z biznesradar.pl (od 2007), gdy są dłuższe; dokłada skup, emisję, dywidendy, leasing i 12 mies."""
    if not br:
        return d
    def rok(pole):
        return {k: v for k, v in (br.get(pole) or {}).items() if not k.startswith("ttm:")}

    def ttm(pole):
        return next(((k[4:], v) for k, v in (br.get(pole) or {}).items() if k.startswith("ttm:")), (None, None))
    d = dict(d)
    br, d["bank"] = bank_br(br)
    ni = rok("IncomeShareholderNetProfit") or rok("IncomeNetProfit")
    zam = {"rev": rok("IncomeRevenues"), "ni": ni, "op": rok("IncomeEBIT"), "ebitda": rok("IncomeEBITDA"), "interest": rok("IncomeInterestExpense"), "ocf": rok("CashflowOperatingCashflow"), "capex": rok("CashflowCapex"),
           "fcf": rok("CashflowFCM"), "eq": rok("BalanceCapital"), "assets": rok("BalanceTotalAssets"), "lc": rok("BalanceCurrentLiabilities"),
           "cash": rok("BalanceCash"), "aobr": rok("BalanceCurrentAssets"), "nal": rok("BalanceCurrentReceivables")}
    if len(zam["rev"]) >= max(3, len(d.get("rev") or {})):
        for k, v in zam.items():
            if v:
                d[k] = v
        dl = {}
        for pole in ("BalanceNoncurrentBorrowings", "BalanceNoncurrentObligations", "BalanceCurrentBorrowings", "BalanceCurrentObligations"):
            for e, v in rok(pole).items():
                dl[e] = dl.get(e, 0.0) + v
        if dl:
            d["debt"] = dl
        ls = {}
        for pole in ("BalanceNoncurrentLeasing", "BalanceCurrentLeasing"):
            for e, v in rok(pole).items():
                ls[e] = ls.get(e, 0.0) + v
        d["leasing"] = ls
        d["br"] = True
    # koszty sprzedaży + ogólnego zarządu (SG&A) i koszt wytworzenia — tylko spółki raportujące w wariancie kalkulacyjnym
    sp_, za_, ko_ = rok("IncomeDistributionExpenses"), rok("IncomeAdministrativExpenses"), rok("IncomeCostOfSales")
    # wariant porównawczy: biznesradar pokazuje tam koszty sprzedaży i zarządu jako 0 → to brak danych, nie zerowe koszty
    d["sga_r"] = {e: abs(sp_[e]) + abs(za_[e]) for e in sp_ if e in za_ and abs(sp_[e]) + abs(za_[e]) > 0}
    d["koszt_r"] = {e: abs(v) for e, v in ko_.items()}
    d["dyw_r"] = {e: abs(v) for e, v in rok("CashflowDividend").items()}
    d["skup_r"] = {e: abs(v) for e, v in rok("CashflowStockBuyback").items()}
    d["emisja_r"] = {e: max(0.0, v) for e, v in rok("CashflowShareCapitalCash").items()}
    # kwartały z biznesradar.pl (ostatnie 12) zamiast ~5 z yfinance — do porównań kwartał do kwartału sprzed roku
    q_rev = {k: v for k, v in (br.get("qIncomeRevenues") or {}).items() if not k.startswith("ttm:")}
    q_ni = {k: v for k, v in (br.get("qIncomeShareholderNetProfit") or br.get("qIncomeNetProfit") or {}).items() if not k.startswith("ttm:")}
    q_op = {k: v for k, v in (br.get("qIncomeEBIT") or {}).items() if not k.startswith("ttm:")}
    if len(q_rev) >= max(5, len(d.get("q_rev") or {})):
        ost = sorted(q_rev)[-40:]                # 10 lat: skaner porównuje 4 ostatnie kwartały z 4 kwartałami sprzed 5 lat
        d["q_rev"] = {e: q_rev[e] for e in ost}
        d["q_ni"] = {e: q_ni[e] for e in ost if e in q_ni}
        d["q_op"] = {e: q_op[e] for e in ost if e in q_op}
    d["ttm"] = {k: ttm(p_) for k, p_ in (("rev", "IncomeRevenues"), ("ni", "IncomeShareholderNetProfit"), ("op", "IncomeEBIT"), ("ebitda", "IncomeEBITDA"), ("interest", "IncomeInterestExpense"), ("fcf", "CashflowFCM"),
                                          ("dyw", "CashflowDividend"), ("skup", "CashflowStockBuyback"), ("emisja", "CashflowShareCapitalCash"))}
    if d["ttm"]["ni"][1] is None:
        d["ttm"]["ni"] = ttm("IncomeNetProfit")
    return d


def _lata(s):
    return [v for _, v in sorted(s.items())]


def metryki(d):
    """Wskaźniki z danych rocznych (ostatni rok obrotowy) i kwartalnych (TTM z 4 kwartałów, jeśli są)."""
    inf, m = d.get("info") or {}, {}
    m["mcap"], m["price"], m["pe"] = inf.get("marketCap"), inf.get("currentPrice"), inf.get("trailingPE")
    m["div"] = (inf.get("dividendYield") or 0) / (100 if (inf.get("dividendYield") or 0) > 1 else 1)
    if d.get("bank"):                                          # metoda opisuje na karcie, skąd przychody i EBIT banku
        m["przych_zr"], m["ebit_zr"] = "bank", "przed_pod"
    rev, ni = _lata(d.get("rev") or {}), _lata(d.get("ni") or {})
    qr, qn = _lata(d.get("q_rev") or {}), _lata(d.get("q_ni") or {})
    m["rev_ttm"] = sum(qr[-4:]) if len(qr) >= 4 else (rev[-1] if rev else None)
    m["ni_ttm"] = sum(qn[-4:]) if len(qn) >= 4 else (ni[-1] if ni else None)
    tt = d.get("ttm") or {}
    if (tt.get("rev") or (None, None))[1]:                     # ostatnie 4 kwartały z biznesradar.pl
        m["rev_ttm"] = tt["rev"][1]
    if (tt.get("ni") or (None, None))[1] is not None:
        m["ni_ttm"] = tt["ni"][1]
    if (tt.get("op") or (None, None))[1] is not None:
        m["op_ttm"] = tt["op"][1]
    if not (m["pe"] and m["pe"] > 0) and m["mcap"] and m["ni_ttm"] and m["ni_ttm"] > 0:
        m["pe"] = m["mcap"] / m["ni_ttm"]                        # P/E z kapitalizacji i zysku, gdy yfinance nie podaje
    g = [rev[k + 1] / rev[k] - 1 for k in range(len(rev) - 1) if rev[k] and rev[k] > 0]
    m["rev_lata"] = g[-4:]
    m["rev_1y"] = g[-1] if g else None
    if len(rev) >= 4 and rev[-4] and rev[-4] > 0 and rev[-1] > 0:
        m["rev_3y"] = rev[-1] / rev[-4] - 1
        m["rev_cagr3"] = (rev[-1] / rev[-4]) ** (1 / 3) - 1
    m["ni_1y"] = ni[-1] / ni[-2] - 1 if len(ni) >= 2 and ni[-2] and ni[-2] > 0 and ni[-1] > 0 else None
    if len(ni) >= 4 and ni[-4] and ni[-4] > 0 and ni[-1] > 0:
        m["ni_cagr3"] = (ni[-1] / ni[-4]) ** (1 / 3) - 1
    if len(rev) >= 6 and rev[-6] and rev[-6] > 0 and rev[-1] > 0:
        m["rev_5y"] = rev[-1] / rev[-6] - 1
        m["rev_cagr5"] = (rev[-1] / rev[-6]) ** (1 / 5) - 1

    if len(ni) >= 6 and ni[-6] and ni[-6] > 0 and ni[-1] > 0:
        m["ni_5y"] = ni[-1] / ni[-6] - 1
    ebitda = _lata(d.get("ebitda") or {})
    ebitda_dates = sorted((d.get("ebitda") or {}).keys())
    if len(ebitda_dates) >= 6:
        e0, e1 = ebitda_dates[-6], ebitda_dates[-1]
        sh0, sh1 = _akcje_na(d, e0), _akcje_na(d, e1)
        if ebitda[-6] > 0 and ebitda[-1] > 0 and sh0 and sh1 and sh0 > 0 and sh1 > 0:
            m["ebitda_ps_cagr5"] = ((ebitda[-1] / sh1) / (ebitda[-6] / sh0)) ** (1 / 5) - 1
    ni_dates = sorted((d.get("ni") or {}).keys())
    if len(ni_dates) >= 6:
        sh0, sh1 = _akcje_na(d, ni_dates[-6]), _akcje_na(d, ni_dates[-1])
        if sh0 and sh1 and sh0 > 0 and sh1 > 0 and d["ni"][ni_dates[-6]] > 0 and d["ni"][ni_dates[-1]] > 0:
            m["eps_cagr5"] = ((d["ni"][ni_dates[-1]] / sh1) / (d["ni"][ni_dates[-6]] / sh0)) ** (1 / 5) - 1
    def trend(series):
        vals = [v for v in series if v is not None]
        if len(vals) < 3:
            return None
        xs = list(range(len(vals)))
        xm, ym = sum(xs) / len(xs), sum(vals) / len(vals)
        den = sum((x - xm) ** 2 for x in xs)
        return sum((x - xm) * (y - ym) for x, y in zip(xs, vals)) / den if den else None
    gm_series = [d["gp"][e] / d["rev"][e] for e in sorted(d.get("rev", {}))[-5:]
                 if e in (d.get("gp") or {}) and d["rev"][e] > 0]
    om_series = [d["op"][e] / d["rev"][e] for e in sorted(d.get("rev", {}))[-5:]
                 if e in (d.get("op") or {}) and d["rev"][e] > 0]
    m["gross_margin_trend5"], m["oper_margin_trend5"] = trend(gm_series), trend(om_series)
    years = sorted(d.get("ni", {}))[-5:]
    fcf_vals = [d.get("fcf", {}).get(e) for e in years]
    m["fcf_positive_years5"] = sum(v > 0 for v in fcf_vals if v is not None) if sum(v is not None for v in fcf_vals) >= 3 else None
    ocf_ni = [d["ocf"][e] / d["ni"][e] for e in years if e in d.get("ocf", {}) and e in d.get("ni", {}) and d["ni"][e] > 0]
    fcf_ni = [d["fcf"][e] / d["ni"][e] for e in years if e in d.get("fcf", {}) and e in d.get("ni", {}) and d["ni"][e] > 0]
    m["ocf_net_income"] = sorted(ocf_ni)[len(ocf_ni)//2] if len(ocf_ni) >= 3 else None
    m["fcf_net_income"] = sorted(fcf_ni)[len(fcf_ni)//2] if len(fcf_ni) >= 3 else None
    fcf_sum = sum(v for v in fcf_vals if v is not None and v > 0)
    div_sum = sum(abs(d.get("dyw_r", {}).get(e, 0)) for e in years)
    m["fcf_dividend_payout"] = div_sum / fcf_sum if fcf_sum > 0 and div_sum > 0 else (0.0 if fcf_sum > 0 else None)
    if ebitda:
        ebitda_ttm = (tt.get("ebitda") or (None, None))[1] or ebitda[-1]
        m["ebitda_ttm"] = ebitda_ttm
        debt_now = _lata(d.get("debt") or {})[-1] if d.get("debt") else 0.0
        cash_now = _lata(d.get("cash") or {})[-1] if d.get("cash") else 0.0
        if ebitda_ttm > 0:
            m["net_debt_ebitda"] = (debt_now - cash_now) / ebitda_ttm
            if m.get("mcap") is not None:
                m["ev_ebitda"] = (m["mcap"] + debt_now - cash_now) / ebitda_ttm
    op_vals = _lata(d.get("op") or {})
    op_now = op_vals[-1] if op_vals else None
    if op_now is not None:
        interest_vals = _lata(d.get("interest") or {})
        interest = interest_vals[-1] if interest_vals else None
        m["interest_coverage"] = op_now / abs(interest) if interest and interest != 0 else None
    cykle = 0
    for i in range(1, min(len(rev), len(ni), 11)):
        if rev[-i] < rev[-i-1] and ni[-i] < ni[-i-1]:
            cykle += 1
    m["cyclical"] = cykle >= 2
    # dywidendy (wypłaty z przepływów, biznesradar.pl): lata z wypłatą z 5 ostatnich, stabilna (bez cięcia > 20 %, jak w USA), rośnie 5 lat
    dv = _lata(d.get("dyw_r") or {})
    if len(dv) >= 4:
        okno = dv[-5:] if len(dv) >= 5 else dv[-4:]
        m["dywidenda_lata"] = sum(v > 0 for v in okno)
    if len(dv) >= 5:
        d5 = dv[-5:]
        med_ = sorted(d5)[2]
        reg = [v for v in d5 if med_ and v <= 1.5 * med_]
        m["dywidenda_stabilna"] = bool(all(v > 0 for v in d5) and all(reg[k + 1] >= 0.8 * reg[k] for k in range(len(reg) - 1)))
        d6 = dv[-6:]
        m["dyw_rosnie_5"] = bool(len(d6) == 6 and d6[0] > 0 and all(d6[k + 1] > d6[k] for k in range(5)))
    # stopa dywidendy: z yfinance, a gdy brak — suma dywidend na akcję z 12 mies. ÷ kurs
    dps = d.get("dps") or []
    if not m["div"] and dps and m["price"]:
        rok_temu = (dt.date.today() - dt.timedelta(days=365)).isoformat()
        m["div"] = sum(v for e, v in dps if e >= rok_temu) / m["price"]
    # skup akcji netto z 12 mies. (lub ostatniego roku) ÷ kapitalizacja
    sk, em = (tt.get("skup") or (None, None))[1], (tt.get("emisja") or (None, None))[1]
    if sk is None and d.get("skup_r"):
        sk, em = _lata(d["skup_r"])[-1], (_lata(d.get("emisja_r") or {}) or [0])[-1]
    if sk is None and d.get("br"):                               # przepływy z biznesradar bez wiersza „Skup akcji” = brak skupu
        sk, em = 0.0, (_lata(d.get("emisja_r") or {}) or [0])[-1]
    if sk is not None and m["mcap"]:
        m["skup_netto_mc"] = (abs(sk) - max(0.0, em or 0)) / m["mcap"]
    # liczba akcji: zmiana w 3 lata (yfinance, bilans)
    ak = _lata(d.get("akcje") or {})
    if len(ak) >= 4 and ak[-4] and ak[-4] > 0:
        z_ = ak[-1] / ak[-4] - 1
        m["akcje_3l"] = z_ if -0.6 < z_ < 3 else None
    m["lata_wzrostu"] = sum(x > GPW_PROGI["lata_wzrostu"] for x in g[-3:]) if len(g) >= 3 else None
    def last(k):
        return _lata(d.get(k) or {})[-1] if d.get(k) else None
    eq, assets, lc, debt, cash = last("eq"), last("assets"), last("lc"), last("debt") or 0.0, last("cash")
    op, gp, fcf, ocf = last("op"), last("gp"), last("fcf"), last("ocf")
    r0 = rev[-1] if rev else None
    if r0:
        m["gm"] = gp / r0 if gp is not None else None
        m["om"] = op / r0 if op is not None else None
        m["nm"] = ni[-1] / r0 if ni else None
        m["fcf_margin"] = fcf / r0 if fcf is not None else None
    if eq and eq > 0 and ni:
        m["roe"] = ni[-1] / eq
        m["de"] = debt / eq
        eqs = _lata(d.get("eq") or {})
        if len(eqs) >= 4 and len(ni) >= 4 and eqs[-4] and eqs[-4] > 0:
            m["roe_wcz"] = ni[-4] / eqs[-4]
    if assets and ni:
        m["roa"] = ni[-1] / assets
        if lc is not None and op is not None and assets - lc > 0:
            m["roce"] = op / (assets - lc)
    if ocf is not None and debt:
        m["ocf_dlug"] = ocf / debt
    if cash is not None and m["mcap"]:
        m["net_cash_mc"] = (cash - debt) / m["mcap"]
    if fcf and m["mcap"] and fcf > 0:
        m["pfcf"] = m["mcap"] / fcf
    if m["rev_ttm"] and m["mcap"]:
        m["ps"] = m["mcap"] / m["rev_ttm"]
    # PEG z przeszłego wzrostu zysku (3 lata) — prognoz analityków na 5 lat dla GPW nie mamy
    if m["pe"] and m["pe"] > 0 and m.get("ni_cagr3") and m["ni_cagr3"] > 0:
        m["peg"] = m["pe"] / (100 * m["ni_cagr3"])
    # zysk znormalizowany (yfinance „Normalized Income”: bez pozycji jednorazowych)
    nr = _lata(d.get("norm") or {})
    if nr and ni and ni[-1] > 0 and nr[-1] > 0 and m["pe"]:
        m["pe_norm"] = m["pe"] * ni[-1] / nr[-1]
    # ⬇ fundamenty słabną 2 lata z rzędu (roczne przychody lub zysk netto)
    sp = []
    for nm_, s in (("przychody", rev), ("zysk netto", ni)):
        if len(s) >= 3 and s[-1] < s[-2] < s[-3]:
            sp.append(nm_)
    m["spadek_2l"] = sp or None
    m["dividend_years"] = m.get("dywidenda_lata")
    # pola karty spółki (te same nazwy co w USA)
    m["fcf_ttm"], m["cash"], m["debt"], m["roe_sec"] = fcf, cash, debt, m.get("roe")
    m["shares"] = (m["mcap"] / m["price"]) if m["mcap"] and m["price"] else inf.get("sharesOutstanding")
    m["eps"] = m["price"] / m["pe"] if m["price"] and m["pe"] and m["pe"] > 0 else None
    if cash is not None:
        m["net_cash"] = cash - debt
    if m.get("ni_cagr3") is not None:
        m["ni_3y"] = (1 + m["ni_cagr3"]) ** 3 - 1
    if m.get("pfcf"):
        m["fcf_yield"] = 1 / m["pfcf"]
    if len(g) >= 3:
        m["rev_lata_10"] = sum(x > 0.10 for x in g[-5:])
    if d.get("leasing"):
        m["leasing"] = _lata(d["leasing"])[-1]
    c = [x[1] for x in d.get("ceny") or []]
    if len(c) >= 53:
        m["zw_1r"] = c[-1] / c[-53] - 1
    if len(c) >= 52:
        m["od_maks_12m"] = c[-1] / max(c[-52:]) - 1
    if len(c) >= 2:
        def zw_(n):
            return c[-1] / c[-1 - n] - 1 if len(c) > n else None
        m["zw"] = {"1t": zw_(1), "1m": zw_(4), "1r": zw_(52), "5l": zw_(len(c) - 1) if len(c) >= 250 else None}
    # reguły Buffetta jak w USA (ocena.buffett): SG&A ÷ zysk brutto (ostatni rok) i capex ÷ zysk netto (suma 3 lat); strata / ujemny zysk brutto = 99 (najgorzej)
    rv, sg, ko = d.get("rev") or {}, d.get("sga_r") or {}, d.get("koszt_r") or {}
    lata_sg = sorted(e for e in sg if e in rv and e in ko)
    if lata_sg:
        e = lata_sg[-1]
        gp = rv[e] - ko[e]
        m["bf_sga_gp"] = BRAK_BF if gp <= 0 else sg[e] / gp
    cx, nis = d.get("capex") or {}, d.get("ni") or {}
    lata_cx = sorted(e for e in cx if e in nis)[-3:]
    if len(lata_cx) == 3:
        sn = sum(nis[e] for e in lata_cx)
        m["bf_capex_ni"] = BRAK_BF if sn <= 0 else sum(abs(cx[e]) for e in lata_cx) / sn
    return m


def _czysc(x):
    if isinstance(x, float):
        return round(x, 6) if x == x and abs(x) != float("inf") else None
    if isinstance(x, dict):
        return {k: _czysc(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_czysc(v) for v in x]
    return x


DANE = {}


def _akcje_na(d, e):
    """liczba akcji na koniec roku obrotowego (yfinance, bilans; ± 120 dni)"""
    ak = d.get("akcje") or {}
    z = [(k, v) for k, v in ak.items() if abs((dt.date.fromisoformat(k) - dt.date.fromisoformat(e)).days) <= 120]
    return min(z, key=lambda x: abs((dt.date.fromisoformat(x[0]) - dt.date.fromisoformat(e)).days))[1] if z else None


def karty(rows, katalog, dane):
    """Generuje kartę spółki GPW zgodną z pięcioetapową strategią USA/GPW."""
    os.makedirs(katalog, exist_ok=True)
    for filename in os.listdir(katalog):
        os.remove(os.path.join(katalog, filename))
    for r in rows:
        m, d = r["m"], dane.get(r["t"]) or {}
        hist = dict(
            q=[[e, v, (d.get("q_ni") or {}).get(e), None, None, None, (d.get("q_op") or {}).get(e)]
               for e, v in sorted((d.get("q_rev") or {}).items())],
            y=[[e, v, (d.get("ni") or {}).get(e), (d.get("fcf") or {}).get(e), None,
                (d.get("op") or {}).get(e), (d.get("skup_r") or {}).get(e, 0.0 if d.get("br") else None),
                (d.get("dyw_r") or {}).get(e, 0.0 if d.get("br") else None), _akcje_na(d, e)]
               for e, v in sorted((d.get("rev") or {}).items())][-12:])
        # sprawozdania roczne (krok „Sprawozdania finansowe”): przepływy operacyjne, CapEx, bilans
        hist["fin"] = metoda.wiersze_fin(
            [e for e, _ in sorted((d.get("rev") or {}).items())][-12:],
            {k: d.get(k) or {} for k in ("ocf", "capex", "assets", "eq", "aobr", "lc", "nal", "cash")})
        tt = d.get("ttm") or {}
        if (tt.get("rev") or (None, None))[0] and hist["y"] and tt["rev"][0] > hist["y"][-1][0]:
            hist["ltm"] = [tt["rev"][0], tt["rev"][1], (tt.get("op") or (None, None))[1],
                           abs((tt.get("skup") or (None, 0))[1] or 0),
                           abs((tt.get("dyw") or (None, 0))[1] or 0), m.get("shares")]
        inf = d.get("info") or {}
        m["raport"] = raporty.nastepny((inf.get("earningsTimestampStart"), inf.get("earningsTimestamp")), inf.get("isEarningsDateEstimate"), **raporty.okresy(hist), rynek="GPW")
        prices = d.get("ceny") or []
        price_series = ([x[0] for x in prices], [x[1] for x in prices])
        karta = dict(t=r["t"], n=r["n"], sector=r["s"], industry=r["i"], country="Polska",
                     www=r.get("www"), ind=r.get("ind"), m=m, hist=hist,
                     ceny={"d": price_series[0], "c": price_series[1], **(dict(zip("hl", d["hl"])) if d.get("hl") else {})} if prices else None,
                     generated_at=dt.date.today().isoformat(), gpw=True)
        karta["m"] = {k: v for k, v in m.items() if k not in ocena.M_NIEUZYWANE}
        json.dump(_czysc(karta), open(os.path.join(katalog, f"{r['t']}.json"), "w"),
                  ensure_ascii=False, separators=(",", ":"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=None)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    sk = sklad()
    if not sk:
        print("Brak składu indeksów — nic nie zapisuję.")
        return 1
    ind = {t: i for i in INDEKSY for t in sk.get(i, [])}
    print(f"biznesradar: adresy spółek dla {len(sk.get('slug') or {})} tickerów", flush=True)
    if a.cache:
        os.makedirs(a.cache, exist_ok=True)
    rows, bledy = [], []
    for n, t in enumerate(sorted(ind)):
        try:
            d = pobierz(t, a.cache)
        except Exception as e:  # noqa: BLE001
            bledy.append(t)
            print(f"{t}: błąd ({e})")
            continue
        inf = d.get("info") or {}
        try:
            d = scal_br(d, pobierz_br(t, (sk.get("slug") or {}).get(t, t), a.cache))
        except Exception as e:  # noqa: BLE001
            print(f"{t}: biznesradar — błąd ({e})")
        if not d.get("rev") or not inf.get("marketCap"):
            bledy.append(t)
            continue
        m = metryki(d)
        DANE[t] = d
        rows.append(dict(t=t, n=inf.get("longName") or inf.get("shortName") or t, s=inf.get("sector"), i=inf.get("industry"), ind=ind[t], www=inf.get("website"),
                         m=m, ceny=d.get("ceny")[-260:] if d.get("ceny") else None))
        if (n + 1) % 20 == 0:
            print(f"GPW: {n + 1}/{len(ind)}", flush=True)
        if not a.cache or not os.path.exists(os.path.join(a.cache, f"{t}.json")):
            time.sleep(1.0)
    if len(rows) < 40:
        print(f"Za mało spółek z danymi ({len(rows)}) — nic nie zapisuję.")
        return 1
    rows.sort(key=lambda r: -(r["m"].get("mcap") or 0))
    karty(rows, os.path.join(os.path.dirname(a.out), "gpw", "spolki"), DANE)
    out = dict(generated_at=dt.date.today().isoformat(), progi=GPW_PROGI, bez_danych=bledy, rows=rows)
    json.dump(_czysc(out), open(a.out, "w"), ensure_ascii=False, separators=(",", ":"))
    indeksy.pobierz(os.path.dirname(a.out) or ".")
    metoda.przelicz(os.path.join(os.path.dirname(a.out), "gpw", "spolki"), a.out, "GPW")
    print(f"Zapisano {len(rows)} spółek GPW; bez danych: {len(bledy)} ({', '.join(bledy[:20])}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
