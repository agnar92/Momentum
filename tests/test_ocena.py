"""Testy obliczeń strony: kwartały z wartości narastających, TTM, dług, oceny, strategie, PEG i DCF."""
import datetime as dt
from momentum import fundamenty as F, ocena as O


def test_kwartalne_z_narastajacych_i_q4():
    rows = [["2025-01-01", "2025-03-31", 10, "2025-05-01"], ["2025-01-01", "2025-06-30", 25, "2025-08-01"],
            ["2025-01-01", "2025-09-30", 45, "2025-11-01"], ["2025-01-01", "2025-12-31", 70, "2026-02-01"],
            ["2025-04-01", "2025-06-30", 15, "2025-08-01"]]
    q = F.kwartalne(rows)
    assert q == {"2025-03-31": 10, "2025-06-30": 15, "2025-09-30": 20, "2025-12-31": 25}
    assert F.ttm(q) == [("2025-12-31", 70)]


def test_pierwsze_zlozenie_i_polacz():
    rows = [["2025-01-01", "2025-03-31", 10, "2025-05-01"], ["2025-01-01", "2025-03-31", 99, "2026-05-01"]]
    assert F.kwartalne(rows) == {"2025-03-31": 10}
    d = {"A": [["2024-12-31", 1, "2025-02-01"]], "B": [["2024-12-31", 5, "2025-02-01"], ["2025-12-31", 7, "2026-02-01"]]}
    assert F.polacz(d, F.chwilowe) == {"2024-12-31": 1, "2025-12-31": 7}


def test_dlug_bez_podwojnego_liczenia():
    d = {"LongTermDebtNoncurrent": [["2025-12-31", 100, "2026-02-01"]], "LongTermDebtCurrent": [["2025-12-31", 10, "2026-02-01"]],
         "LongTermDebt": [["2025-12-31", 110, "2026-02-01"]], "CommercialPaper": [["2025-12-31", 5, "2026-02-01"]]}
    assert F.dlug(d, "2025-12-31") == 115


def test_wybor_wszystkich_sektorow():
    import spolki
    fv = {f"T{i}": dict(ticker=f"T{i}", marketCap=9000 - i, sector="Energy" if i % 2 else "Technology") for i in range(10)}
    w = spolki.wybierz(fv, 3)
    assert [r["ticker"] for r in w] == ["T0", "T1", "T2"]          # autor nie wyklucza sektorów


def test_universe_midcap_plus_bez_limitu():
    import spolki
    fv = {f"T{i}": dict(ticker=f"T{i}", marketCap=9000 + i, sector="Technology") for i in range(540)}
    fv["SMALL"] = dict(ticker="SMALL", marketCap=1999, sector="Technology")
    fv["MID"] = dict(ticker="MID", marketCap=2000, sector="Technology")
    fv["ENERGY"] = dict(ticker="ENERGY", marketCap=5000, sector="Energy")
    rows = spolki.wybierz(fv)
    assert len(rows) == 542                                            # energia też (autor nie wyklucza sektorów)
    assert rows[0]["ticker"] == "T539" and rows[-1]["ticker"] == "MID"
    assert all(r["marketCap"] >= 2000 for r in rows)


def test_kwartaly_52_tygodniowe_z_16_tygodniowym_q4():
    rows = [["2025-09-01", "2025-11-23", 100, "2025-12-20"], ["2025-09-01", "2026-02-15", 200, "2026-03-10"],
            ["2025-09-01", "2026-05-10", 300, "2026-06-01"], ["2025-09-01", "2026-08-30", 440, "2026-10-01"]]
    q = F.kwartalne(rows)
    assert q["2026-08-30"] == 140 and F.ttm(q) == [("2026-08-30", 440)]


def test_mssf_i_przeliczenie_walut():
    def fy(y, v):
        return {"start": f"{y}-01-01", "end": f"{y}-12-31", "val": v, "filed": f"{y + 1}-03-01", "form": "20-F", "fp": "FY"}
    facts = {"ifrs-full": {"Revenue": {"units": {"TWD": [fy(2019 + i, 1000 * 1.2 ** i) for i in range(7)]}},
                           "ProfitLoss": {"units": {"TWD": [fy(2019 + i, 300 * 1.2 ** i) for i in range(7)]}}}}
    ex = F.wyciag(facts)
    assert ex["waluta"] == "TWD" and "rev" in ex
    usd = F.przelicz(ex, 0.03)
    assert usd["waluta"] == "USD" and usd["waluta_zrodlo"] == "TWD"
    m, _ = O.metryki(usd, {}, dzis=dt.date(2026, 6, 1))
    assert abs(m["rev_ttm"] - 30 * 1.2 ** 6) < 1e-6
    assert abs(m["rev_cagr3"] - 0.2) < 1e-9 and m["rev_lata_10"] == 5
    stare, _ = O.metryki(usd, {}, dzis=dt.date(2028, 1, 1))   # raporty sprzed > 550 dni -> pomijane
    assert stare.get("rev_ttm") is None


def test_zmiana_liczby_akcji_ze_splitem():
    sh = {"2022-06-30": 100.0, "2025-06-30": 900.0}
    # split 10:1 w 2024 -> 100 akcji = 1000 dzisiejszych; 900 = skup 10 %
    assert abs(O.zmiana_akcji(sh, [("2024-06-10", 10.0)]) - (-0.1)) < 1e-9
    assert O.zmiana_akcji(sh, []) is None          # bez splitu 9x więcej = poza zakresem (błąd danych)
    assert O.zmiana_akcji({"2025-06-30": 5.0}, []) is None


def test_spadek_dwa_lata_z_rzedu():
    def fy(y, v):
        return {"start": f"{y}-01-01", "end": f"{y}-12-31", "val": v, "filed": f"{y + 1}-03-01"}
    rev = [100, 110, 120, 115, 105]          # dwa ostatnie lata spadek
    facts = {"us-gaap": {"Revenues": {"units": {"USD": [fy(2021 + i, v) for i, v in enumerate(rev)]}},
                         "NetIncomeLoss": {"units": {"USD": [fy(2021 + i, v) for i, v in enumerate([10, 11, 12, 13, 14])]}}}}
    m, _ = O.metryki(F.wyciag(facts), {}, dzis=dt.date(2026, 6, 1))
    assert m["spadek_2l"] == ["przychody"]


def test_zysk_znormalizowany():
    def kw(v):      # 4 kwartały 2026 o tej samej wartości
        return {"X": [[f"2026-{a}", f"2026-{b}", v, f"2026-{b[:2]}-28"] for a, b in
                      (("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"), ("10-01", "12-31"))]}
    ex = {k: kw(v) for k, v in dict(rev=100.0, ni=40.0, op=30.0, odsetki=5.0, przed_pod=50.0, podatek=10.0).items()}
    fv = dict(price=100.0, PE=25.0, estLTGrowth=20.0, marketCap=1000.0)
    m, _ = O.metryki(ex, fv, dzis=dt.date(2027, 3, 1))
    assert abs(m["ni_norm"] - 4 * 25 * 0.8) < 1e-9          # (op − odsetki) × (1 − 20 %)
    assert abs(m["eps_norm"] - 4.0 * 80 / 160) < 1e-9


def test_pierwszy_kwartal_z_polrocza():
    rows = [["2026-01-01", "2026-06-30", 500.0, "2026-08-01"], ["2026-04-01", "2026-06-30", 230.0, "2026-08-01"],
            ["2026-01-01", "2026-09-30", 850.0, "2026-11-01"], ["2026-07-01", "2026-09-30", 350.0, "2026-11-01"]]
    q = F.kwartalne(rows)
    assert q == {"2026-03-31": 270.0, "2026-06-30": 230.0, "2026-09-30": 350.0}     # I kw. = 6 mies. − II kw.


def test_gpw_metryki_przychody_cagr5():
    import gpw
    d = dict(info=dict(marketCap=1e9, currentPrice=10.0, trailingPE=10.0),
             rev={"2020-12-31": 100.0, "2021-12-31": 110.0, "2022-12-31": 121.0,
                  "2023-12-31": 133.1, "2024-12-31": 146.41, "2025-12-31": 161.051},
             ni={"2020-12-31": 10.0, "2021-12-31": 12.0, "2022-12-31": 14.0,
                 "2023-12-31": 16.0, "2024-12-31": 18.0, "2025-12-31": 20.0},
             eq={"2020-12-31": 80.0, "2025-12-31": 100.0}, assets={"2025-12-31": 150.0},
             lc={"2025-12-31": 30.0}, op={"2025-12-31": 25.0}, debt={"2025-12-31": 20.0},
             fcf={"2025-12-31": 15.0}, cash={"2025-12-31": 30.0})
    m = gpw.metryki(d)
    assert abs(m["rev_cagr5"] - 0.10) < 1e-9


def test_gpw_biznesradar_tabela_i_dywidendy():
    """Parser tabeli raportu biznesradar.pl (tys. zł, kolumna „O4K” = 12 mies.) i dywidendy w metrykach GPW."""
    import gpw
    lata = [2019, 2020, 2021, 2022, 2023, 2024]
    th = "".join(f'<th class="thq h">{r} <span>(gru {r % 100:02d})</span></th>' for r in lata) + '<th class="thq h newest">O4K <span>(cze 25)</span>*</th>'
    td = lambda vals: "".join(f'<td class="h"><span class="value"><span class="pv"><span>{v}</span></span></span></td>' for v in vals)  # noqa: E731
    h = (f'<table class="report-table"><tr>{th}</tr>'
         f'<tr data-field="IncomeRevenues"><td class="f">x</td>{td(["1 000", "1 100", "1 210", "1 331", "1 464", "1 611", "1 700"])}</tr>'
         f'<tr data-field="IncomeShareholderNetProfit"><td class="f">x</td>{td(["100", "110", "121", "133", "146", "161", "170"])}</tr>'
         f'<tr data-field="CashflowDividend"><td class="f">x</td>{td(["-40", "-44", "-48", "-50", "-55", "-60", "-62"])}</tr></table>')
    br = gpw.br_tabela(h, ("IncomeRevenues", "IncomeShareholderNetProfit", "CashflowDividend"))
    assert br["IncomeRevenues"]["2024-12-31"] == 1_611_000 and br["IncomeRevenues"]["ttm:2025-06-30"] == 1_700_000
    d = gpw.scal_br(dict(info=dict(marketCap=10e6, currentPrice=10.0, trailingPE=None)), br)
    m = gpw.metryki(d)
    assert m["rev_ttm"] == 1_700_000 and abs(m["rev_cagr5"] - 0.10) < 1e-3
    assert m["dywidenda_lata"] == 5 and m["dywidenda_stabilna"] is True and m["dyw_rosnie_5"] is True
    assert abs(m["pe"] - 10e6 / 170_000) < 1e-6                 # P/E z kapitalizacji ÷ zysk 12 mies., gdy yfinance nie podaje


def test_lista_z_kart_bez_wskaznikow_finviz(tmp_path):
    """Zapas i źródło sektorów: spółki z ostatnich kart, bez starych wskaźników Finviz; ceny i kapitalizacja z nowej ceny."""
    import json as js
    import spolki
    d = tmp_path / "spolki"
    d.mkdir()
    m = dict(price=100.0, mcap=1e9, pe=20.0, fpe=18.0, eps_next5=0.1)
    (d / "AAA.json").write_text(js.dumps(dict(t="AAA", n="Aaa Inc", sector="Technology", m=m, generated_at="2026-11-20")))
    fv = spolki.lista_z_kart(str(tmp_path))
    r = fv["AAA"]
    assert r["marketCap"] == 1000 and r["sector"] == "Technology" and "forwardPE" not in r and "estLTGrowth" not in r
    spolki.dolacz_profil(fv, {"AAA": {"forwardPE": 20.0, "currentPrice": 100.0, "sector": "Healthcare"}})
    assert r["forwardPE"] == 20.0 and r["sector"] == "Technology"      # sektor z karty zostaje, C/Z z Yahoo
    spolki.aktualizuj_ceny(fv, {"AAA": (["2026-11-27"], [110.0], [])})
    assert abs(r["forwardPE"] - 22) < 1e-9 and abs(r["marketCap"] - 1100) < 1e-9 and r["price"] == 110
    mm, _ = O.metryki({}, r)
    assert abs(mm["fpe"] - 22) < 1e-9 and mm["eps_next5"] is None


def test_lista_z_kart_zachowuje_swieze_cz_yahoo(tmp_path):
    """C/Z z Yahoo z poprzedniego tygodnia zostaje, gdy Yahoo tym razem nie odpowie; starsze niż 30 dni — nie."""
    import datetime as dt
    import json as js
    import spolki
    d = tmp_path / "spolki"
    d.mkdir()
    dzis = dt.date.today()
    for t, dni in (("AAA", 7), ("BBB", 40)):
        m = dict(price=100.0, mcap=1e9, fpe=18.0, fpe_data=(dzis - dt.timedelta(days=dni)).isoformat())
        (d / f"{t}.json").write_text(js.dumps(dict(t=t, n=t, sector="Technology", m=m)))
    fv = spolki.lista_z_kart(str(tmp_path))
    assert fv["AAA"]["forwardPE"] == 18.0 and "forwardPE" not in fv["BBB"]


def test_profil_yf_ponawia_puste_odpowiedzi(tmp_path):
    """Pusta odpowiedź Yahoo (limit zapytań) nie trafia do cache i jest ponawiana w kolejnej rundzie."""
    import spolki
    proby = {}

    def pobierz(t):
        proby[t] = proby.get(t, 0) + 1
        return {"forwardPE": 20.0, "currentPrice": 10.0, "sector": "Technology"} if proby[t] > 1 or t == "AAA" else {"forwardPE": None}

    out = spolki.profil_yf(["AAA", "BBB"], cache=str(tmp_path), log=lambda *_: None, pauza=0, pobierz=pobierz)
    assert out["BBB"]["forwardPE"] == 20.0 and proby == {"AAA": 1, "BBB": 2}
    assert sorted(p.name for p in tmp_path.iterdir()) == ["AAA.pr.json", "BBB.pr.json"]


def _fundamental_rows(n=30):
    rows = []
    for k in range(n):
        rows.append({"sector": "Technology", "m": {
            "rev_ps_cagr3": 0.05 + k * 0.01, "eps_norm_cagr3": 0.04 + k * 0.012,
            "eps_growth_consistency": 0.30 + k * 0.02, "sales_ps_accel": -0.02 + k * 0.002,
            "gross_profit_assets": 0.10 + k * 0.01, "fcf_roic_5y": 0.05 + k * 0.01,
            "gross_margin_5y": 0.25 + k * 0.005, "gross_margin_trend5": -0.02 + k * 0.002, "eps_positive": 1.0,
            "fcf_margin_5y": 0.04 + k * 0.005, "fcf_positive_rate5": 0.40 + k * 0.02, "fcf_conversion_5y": 0.5 + k * 0.02,
            "de": 1.2 - k * 0.03, "debt_assets": 0.8 - k * 0.01, "qr": 0.5 + k * 0.04, "net_cash": (k - 10) * 1e7, "mcap": 1e9,
            "ocf_dlug": 0.2 + k * 0.05, "interest_coverage": 1 + k,
            "oper_margin_5y": 0.05 + k * 0.008, "akcje_3l": 0.12 - k * 0.01,
            "pe": 35 - k * 0.5, "pe_norm_score": 35 - k * 0.5, "peg_h": 2.5 - k * 0.05,
            "fcf_ttm": 1e7 + k * 1e6, "dcf_pot": -0.2 + k * 0.02,
            "peg": 0.1 + k, "eps_next5": 0.5 + k, "pfcf": 10 + k, "ps": 2 + k
        }})
    return rows


def test_history_eps_growth_uses_median_and_caps_outlier():
    series = [(f"{year}-12-31", value) for year, value in zip(range(2020, 2026), [10, 12, 14, 17, 20, 60])]
    median, consistency, count = O.history_eps_growth(series)
    assert count == 5
    assert median < 1.0
    assert consistency == 1.0
    assert O.history_eps_growth(series[:3])[2] == 2


def test_fcf_conversion_uses_median_and_ignores_near_zero_or_missing_earnings():
    assert O.history_fcf_conversion([(10, 10), (12, 12), (1, 0.01), (15, 15), (16, 16)]) == 1.0
    assert O.history_fcf_conversion([(10, 10), (None, 12), (15, -2), (20, 20)]) is None


def test_ebit_zastepczy():
    rev = {f"{r}-12-31": 100.0 for r in range(2019, 2026)}
    op = {f"{r}-12-31": 10.0 for r in range(2019, 2026)}
    przed = {f"{r}-12-31": 8.0 for r in range(2019, 2026)}
    ods = {f"{r}-12-31": 3.0 for r in range(2019, 2026)}
    # pełny zysk operacyjny — bez zmian
    s, z = O.ebit_zastepczy(op, przed, ods, rev, False)
    assert z is None and s == op
    # brak linii „zysk operacyjny” w jednym z 6 ostatnich lat → cała seria z zysku przed opodatkowaniem + odsetki
    op2 = dict(op)
    del op2["2022-12-31"]
    s, z = O.ebit_zastepczy(op2, przed, ods, rev, False)
    assert z == "przed_pod_odsetki" and s["2022-12-31"] == 11.0 and s["2019-12-31"] == 11.0
    # bank / ubezpieczyciel: sam zysk przed opodatkowaniem
    s, z = O.ebit_zastepczy({}, przed, ods, rev, True)
    assert z == "przed_pod" and s["2025-12-31"] == 8.0
    # zastępczego też brakuje → bez zmian (brak danych zostaje)
    przed2 = dict(przed)
    del przed2["2023-12-31"]
    s, z = O.ebit_zastepczy(op2, przed2, ods, rev, False)
    assert z is None and s == op2


def test_polacz_przychody_bez_innej_definicji():
    # MA: Revenues = przychód netto (do dziś), RevenueFromContract… 2019–2021 = brutto przed rabatami — nie może wejść do szeregu
    def roczny(e, v):
        return (e[:4] + "-01-01", e, v, e[:4] + "-02-15")
    d = {"Revenues": [roczny("2019-12-31", 16.9), roczny("2020-12-31", 15.3), roczny("2021-12-31", 18.9), roczny("2022-12-31", 22.2)],
         "RevenueFromContractWithCustomerExcludingAssessedTax": [roczny("2019-12-31", 25.0), roczny("2020-12-31", 23.6), roczny("2021-12-31", 29.8)]}
    assert F.polacz(d, F.roczne, True) == {"2019-12-31": 16.9, "2020-12-31": 15.3, "2021-12-31": 18.9, "2022-12-31": 22.2}
    # tag będący częścią przychodów (mniejszy) nadal nie wygrywa, a większy tag tej samej definicji (różnica < 15 %) wciąż wypełnia daty
    d2 = {"Revenues": [roczny("2021-12-31", 10.0), roczny("2022-12-31", 11.0)], "SalesRevenueNet": [roczny("2020-12-31", 9.0), roczny("2021-12-31", 10.5)]}
    assert F.polacz(d2, F.roczne, True) == {"2020-12-31": 9.0, "2021-12-31": 10.5, "2022-12-31": 11.0}


def test_przychody_banku():
    # bank bez RevenuesNetOfInterestExpense: wynik odsetkowy netto + przychody nieodsetkowe, nie same prowizje (RevenueFromContract…)
    def fakt(s, e, v):
        return {"start": s, "end": e, "val": v, "filed": e[:4] + "-12-31", "form": "10-K"}
    g = {"InterestIncomeExpenseNet": {"units": {"USD": [fakt("2024-01-01", "2024-12-31", 5.0), fakt("2025-01-01", "2025-12-31", 6.0)]}},
         "NoninterestIncome": {"units": {"USD": [fakt("2024-01-01", "2024-12-31", 2.0), fakt("2025-01-01", "2025-12-31", 2.5)]}},
         "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [fakt("2025-01-01", "2025-12-31", 1.5)]}}}
    ex = F.wyciag({"us-gaap": g})
    assert ex["rev_bank"] is True
    assert F.polacz(ex["rev"], F.roczne, False) == {"2024-12-31": 7.0, "2025-12-31": 8.5}
    # zwykła spółka z InterestIncomeExpenseNet (koszt odsetek) nie jest bankiem
    assert F.przychody_banku({"InterestIncomeExpenseNet": {}, "Revenues": {}}) is None


def test_kwartal_rowny_rokowi_i_akcje_w_tysiacach():
    # AZZ: „kwartał” 3-mies. otagowany wartością całego roku -> kwartał z różnicy rok − 9 mies.
    rows = [["2023-03-01", "2023-11-30", 1.17, "2024-01-09"], ["2023-03-01", "2024-02-29", 1.54, "2024-04-22"],
            ["2023-12-01", "2024-02-29", 1.54, "2024-04-22"]]
    assert abs(F.kwartalne(rows)["2024-02-29"] - 0.37) < 1e-9
    # PKG: odczyty dei w tysiącach i × 1000 -> skalowane do średniej rozwodnionej
    sh = [["2024-02-20", 89_801], ["2025-02-20", 89_213_394_000], ["2026-02-20", 89_100_000]]
    dil = [["2023-01-01", "2023-12-31", 89_600_000, "x"], ["2024-01-01", "2024-12-31", 89_500_000, "x"], ["2025-01-01", "2025-12-31", 89_300_000, "x"]]
    assert [round(r[1]) for r in F.akcje_bez_bledow(sh, dil)] == [89_801_000, 89_213_394, 89_100_000]
    # MCD: średnia rozwodniona w milionach (714), dei poprawne -> dei zostaje, średnia przeskalowana; NMR: średnia × 1 000 000
    sh_mcd = [["2024-12-31", 714_461_139, "x"], ["2025-12-31", 710_398_642, "x"]]
    dil_mcd = [["2024-01-01", "2024-12-31", 720.0, "x"], ["2025-01-01", "2025-12-31", 715.0, "x"]]
    assert [r[1] for r in F.akcje_bez_bledow(sh_mcd, dil_mcd)] == [714_461_139, 710_398_642]
    assert [r[2] for r in F.rozwodnione_bez_bledow(dil_mcd, sh_mcd)] == [720e6, 715e6]
    dil_nmr = [["2025-04-01", "2026-03-31", 2.95e15, "x"]]
    assert F.akcje_bez_bledow([["2026-03-31", 2_901_337_224, "x"]], dil_nmr)[0][1] == 2_901_337_224
    # Seaboard: ~1 mln akcji naprawdę — zostaje bez skalowania
    assert F.rozwodnione_bez_bledow([["2025-01-01", "2025-12-31", 971_055, "x"]], [["2025-12-31", 1_167_771, "x"]])[0][2] == 971_055


def test_polacz_przychody_reit_najem():
    # CPT (REIT): RevenueFromContract… to drobne usługi, przychód = najem; obie serie do tej samej daty -> główny większy
    d = {"RevenueFromContractWithCustomerExcludingAssessedTax": [["2024-01-01", "2024-12-31", 7e6, "x"], ["2025-01-01", "2025-12-31", 13e6, "x"]],
         "OperatingLeaseLeaseIncome": [["2024-01-01", "2024-12-31", 1.54e9, "x"], ["2025-01-01", "2025-12-31", 1.57e9, "x"]]}
    assert F.polacz(d, F.roczne, True) == {"2024-12-31": 1.54e9, "2025-12-31": 1.57e9}


def test_wyglada_na_bank_i_ostatnie_wspolne_lata():
    # YUMC: wynik odsetkowy od gotówki (0,09 mld) przy przychodach 11,8 mld — to nie bank
    def r(v):
        return [["2025-01-01", "2025-12-31", v, "x"]]
    assert not F.wyglada_na_bank({"_wynik_odsetkowy_i_nieodsetkowy": r(0.09e9)}, {"Revenues": r(11.8e9)})
    assert F.wyglada_na_bank({"_wynik_odsetkowy_i_nieodsetkowy": r(83.7e9)}, {"RevenueFromContractWithCustomerExcludingAssessedTax": r(30e9)})
    # RITM / ECPG / NHI: seria bankowa tylko z dawnych lat, zwykłe przychody bieżące -> nie bank
    stara = [["2019-01-01", "2019-12-31", 0.83e9, "x"]]
    assert not F.wyglada_na_bank({"_wynik_odsetkowy_i_nieodsetkowy": stara}, {"Revenues": r(4.59e9)})
    # IHG: stary tag „Revenue” 2015–2017 = same opłaty; w ostatnich wspólnych latach tagi zgodne -> pełny tag zostaje
    def roczny(e, v):
        return [e[:4] + "-01-01", e, v, e[:4] + "-02-15"]
    d = {"Revenue": [roczny("2016-12-31", 1.72e9), roczny("2017-12-31", 1.78e9), roczny("2023-12-31", 4.62e9), roczny("2024-12-31", 4.92e9),
                     roczny("2025-12-31", 5.19e9)],
         "RevenueFromContractsWithCustomers": [roczny("2016-12-31", 3.91e9), roczny("2017-12-31", 4.08e9), roczny("2020-12-31", 2.39e9),
                                               roczny("2023-12-31", 4.62e9), roczny("2024-12-31", 4.92e9)]}
    assert F.polacz(d, F.roczne, True)["2020-12-31"] == 2.39e9


def test_poprzednik_bez_agentow():
    # XOM: nowy CIK (1), wartości z lat dawnych złożył poprzednik 34088; agent Workiva (1628280) składa też najnowsze dane — nie jest poprzednikiem
    def w(e, v, accn, form="10-Q"):
        return {"start": e[:4] + "-01-01", "end": e, "val": v, "accn": accn, "form": form, "filed": e}
    rows = [w("2023-12-31", 3e11, "0000034088-24-000010"), w("2024-12-31", 3.4e11, "0000034088-25-000010", "10-K"),
            w("2025-12-31", 3.3e11, "0001628280-26-000001", "10-K"), w("2026-09-30", 2.5e11, "0001628280-26-000002")]
    facts = {"us-gaap": {"Revenues": {"units": {"USD": rows}}}}
    assert F.poprzednik(facts, 1) == 34088
    # sam agent (świeże IPO, wszystko składa Workiva) -> brak poprzednika
    facts_ipo = {"us-gaap": {"Revenues": {"units": {"USD": [w("2025-12-31", 1e9, "0001628280-26-000001", "10-K"),
                                                             w("2026-09-30", 8e8, "0001628280-26-000002")]}}}}
    assert F.poprzednik(facts_ipo, 2) is None
    # scal_fakty łączy jednostki obu CIK
    s = F.scal_fakty({"us-gaap": {"Revenues": {"units": {"USD": rows[:2]}}}}, {"us-gaap": {"Revenues": {"units": {"USD": rows[2:]}}}})
    assert len(s["us-gaap"]["Revenues"]["units"]["USD"]) == 4


def test_kasa_oszczednosciowa_to_bank():
    # kasa oszczędnościowa: wynik odsetkowy + nieodsetkowy 0,12 mld przy przychodach odsetkowych brutto 0,30 mld („Revenues”) — bank (TFSL ~ 40 %);
    # poniżej 30 % — nie bank (kontrola zawsze, także przy przychodach nieodsetkowych)
    def r(v):
        return [["2025-01-01", "2025-12-31", v, "x"]]
    assert F.wyglada_na_bank({"_wynik_odsetkowy_i_nieodsetkowy": r(0.12e9)}, {"Revenues": r(0.30e9)})
    assert not F.wyglada_na_bank({"_wynik_odsetkowy_i_nieodsetkowy": r(0.08e9)}, {"Revenues": r(0.30e9)})


def test_akcje_ltm_mediana_lat():
    # Up-C bez dei: kwartał 59 mln (sama klasa A), lata 103 / 104 / 59 (rok ze stratą) -> mediana 103 mln, nie 59
    def fy(r, v):
        return [f"{r}-01-01", f"{r}-12-31", v, f"{r + 1}-02-15"]
    lata = range(2019, 2026)
    ex = {"rev": {"Revenues": [fy(r, 1e9 + r) for r in lata]}, "ni": {"NetIncomeLoss": [fy(r, 1e8) for r in lata]},
          "sh_dil": [fy(r, 103e6) for r in lata if r < 2025] + [fy(2025, 59e6), ["2026-07-01", "2026-09-30", 59e6, "2026-11-01"]]}
    _, h = O.metryki(ex, {}, dzis=dt.date(2026, 12, 1))
    assert abs(h["ltm"][5] - 103e6) < 1e3


def test_biznesradar_bez_dat_z_przyszlosci():
    # PKO: nagłówki kwartałów 2026 dały 2028-03-31…; rok z opisu „2026/Q1”, kolumna O4K -> koniec ostatniego kwartału
    import datetime as dt
    import gpw
    d = dt.date(2026, 12, 14)
    assert gpw._bez_przyszlosci("2028-03-31", "2026/Q1 (mar 28)", d) == "2026-03-31"
    assert gpw._bez_przyszlosci("2026-09-30", "2026/Q3 (wrz 26)", d) == "2026-09-30"
    assert gpw._bez_przyszlosci("2028-01-31", "2025 (sty 28)", d) is None


def test_kwartal_srodkowy_z_9_miesiecy():
    # URI: raport za II kw. bez wartości w companyfacts; II kw. = 9 mies. − I kw. − III kw.
    rows = [["2026-01-01", "2026-03-31", 3.7e9, "a"], ["2026-01-01", "2026-09-30", 13.288e9, "c"], ["2026-07-01", "2026-09-30", 5.178e9, "c"]]
    q = F.kwartalne(rows)
    assert round(q["2026-06-30"]) == round(13.288e9 - 3.7e9 - 5.178e9)


def test_polacz_pelny_tag_spozniony_o_kwartal():
    # CPT: przychody z najmu bez ostatniego kwartału nie mogą przegrać z wąskim RevenueFromContract… (review drugiego modelu)
    najem = [["2026-01-01", "2026-03-31", 380e6, "a"], ["2026-04-01", "2026-06-30", 390e6, "b"]]
    waski = [["2026-01-01", "2026-03-31", 3e6, "a"], ["2026-04-01", "2026-06-30", 4e6, "b"], ["2026-07-01", "2026-09-30", 5e6, "c"]]
    out = F.polacz({"RevenueFromContractWithCustomerExcludingAssessedTax": waski, "OperatingLeaseLeaseIncome": najem}, F.kwartalne, True)
    assert out["2026-06-30"] == 390e6


def test_akcje_wzorzec_mediana_rozwodnionych():
    # FITB: obok prawidłowej średniej rozwodnionej błędny wiersz 6 mln na tę samą datę — odczyt dei 796 mln zostaje
    sh = [["2010-09-30", 796e6, "x"]]
    dil = [["2010-07-01", "2010-09-30", 6e6, "b"], ["2010-07-01", "2010-09-30", 800e6, "a"]]
    assert F.akcje_bez_bledow(sh, dil)[0][1] == 796e6


def _st(v, e="2026-09-30"):
    return [[e, v, "2026-11-01"]]


def test_dlug_pod_innymi_nazwami():
    assert F.dlug({"NotesPayable": _st(26), "LoansPayable": _st(3), "CommercialPaper": _st(1)}, "2026-09-30") == 30
    assert F.dlug({"DebtLongtermAndShorttermCombinedAmount": _st(8), "ShortTermBorrowings": _st(1)}, "2026-09-30") == 8
    assert F.dlug({"SecuredDebt": _st(4), "SeniorNotes": _st(9), "UnsecuredDebt": _st(1)}, "2026-09-30") == 13


def test_dlug_nieznany_to_nie_zero():
    d = {"LongTermDebtNoncurrent": _st(30, "2025-12-31"), "CommercialPaper": _st(5)}
    assert F.dlug(d, "2026-06-30") is None                 # CAT: w kwartale brak tagu, choć dług był
    assert F.dlug(d, "2026-09-30") is None                 # same papiery komercyjne to nie cały dług
    assert F.dlug(None, "2026-09-30") is None              # MSSF: tagów długu nie czytamy
    assert F.dlug({}, "2026-09-30") == 0                   # spółka nigdy nie raportowała długu
    assert F.dlug(d, "2028-12-31") == 0                    # spłacony dawno temu


def _rok(y, v):
    return {"start": f"{y}-01-01", "end": f"{y}-12-31", "val": v, "filed": f"{y + 1}-02-15"}


def _fakty(**tagi):
    g = {k: {"units": {"USD": [_rok(y, v) for y in range(2020, 2026)]}} for k, v in tagi.items()}
    g["StockholdersEquity"] = {"units": {"USD": [{"end": f"{y}-12-31", "val": 500, "filed": f"{y + 1}-02-15"} for y in range(2020, 2026)]}}
    return {"us-gaap": g}


def _metryki(facts):
    return O.metryki(F.wyciag(facts), {}, dzis=dt.date(2026, 6, 1))


def test_capex_nieruchomosci_i_brak_capex():
    baza = dict(Revenues=1000, NetIncomeLoss=100, NetCashProvidedByUsedInOperatingActivities=300)
    _, hist = _metryki(_fakty(**baza))
    assert hist["y"][-1][3] is None                        # brak capexu w raportach to nie capex 0
    _, hist = _metryki(_fakty(**baza, PaymentsToAcquireRealEstate=150, PaymentsToAcquireCommercialRealEstate=150,
                              PaymentsToDevelopRealEstateAssets=40, PaymentsForCapitalImprovements=10, PaymentsForTenantImprovements=5))
    assert hist["y"][-1][3] == 300 - (150 + 40 + 15)
    _, hist = _metryki(_fakty(**baza, PaymentsToAcquireOtherProductiveAssets=120))
    assert hist["y"][-1][3] == 180


def test_pokrycie_odsetek_bez_tagu():
    baza = dict(Revenues=1000, NetIncomeLoss=100, OperatingIncomeLoss=200)
    f = _fakty(**baza)
    assert _metryki(f)[0]["interest_coverage"] == 50       # nigdy nie było długu
    f["us-gaap"]["LongTermDebtNoncurrent"] = {"units": {"USD": [{"end": "2025-12-31", "val": 400, "filed": "2026-02-15"}]}}
    assert _metryki(f)[0].get("interest_coverage") is None  # jest dług, nie ma odsetek = brak danych
    f["us-gaap"]["InterestPaidNet"] = {"units": {"USD": [_rok(2025, 25)]}}
    assert _metryki(f)[0]["interest_coverage"] == 8


def test_zysk_brutto_z_kosztu():
    _, hist = _metryki(_fakty(Revenues=1000, NetIncomeLoss=100, CostOfRevenue=400))
    assert hist["y"][-1][11] == 0.6


def test_wycena_bez_fcf_z_ostatniego_roku():
    from momentum import metoda as MT
    lata = [[f"{y}-12-31", 1000 + y - 2020, 100, 100 if y < 2025 else None, 0, 200, 0, 0, 100] for y in range(2020, 2026)]
    karta = {"m": {"mcap": 2000, "price": 20}, "sector": "Technology", "hist": {"y": lata}}
    assert MT.oczekiwany_zwrot(karta, None) is None        # FCF za 2025 nieznany: nie wyceniamy po starym
    lata[-1][3] = 100
    assert MT.oczekiwany_zwrot(karta, None) is not None


def test_metryki_przy_nieznanym_dlugu():
    f = _fakty(Revenues=1000, NetIncomeLoss=100, OperatingIncomeLoss=200, NetCashProvidedByUsedInOperatingActivities=300)
    f["us-gaap"]["CashAndCashEquivalentsAtCarryingValue"] = f["us-gaap"]["StockholdersEquity"]
    f["us-gaap"]["LongTermDebtNoncurrent"] = {"units": {"USD": [{"end": "2024-12-31", "val": 400, "filed": "2025-02-15"}]}}
    m, _ = _metryki(f)
    assert m["debt"] is None and m.get("net_cash") is None and m.get("net_debt_ebitda") is None


def test_capex_ogolne_tagi_po_nieruchomosciach():
    baza = dict(Revenues=1000, NetIncomeLoss=100, NetCashProvidedByUsedInOperatingActivities=300)
    _, hist = _metryki(_fakty(**baza, PaymentsToAcquireOtherPropertyPlantAndEquipment=53))
    assert hist["y"][-1][3] == 247
    _, hist = _metryki(_fakty(**baza, PaymentsToAcquireOtherPropertyPlantAndEquipment=1, PaymentsToAcquireRealEstate=200))
    assert hist["y"][-1][3] == 100


def test_capex_naftowy_i_brak_akcji_w_ostatnim_roku():
    baza = dict(Revenues=1000, NetIncomeLoss=100, NetCashProvidedByUsedInOperatingActivities=300)
    _, hist = _metryki(_fakty(**baza, PaymentsToAcquireOilAndGasPropertyAndEquipment=120, PaymentsToAcquireOilAndGasProperty=30))
    assert hist["y"][-1][3] == 150
    from momentum import metoda as MT
    lata = [[f"{y}-12-31", 1000, 100, 100, 0, 200, 0, 0, 100 if y < 2025 else None] for y in range(2020, 2026)]
    karta = {"m": {"mcap": 2000, "price": 20}, "sector": "Technology", "hist": {"y": lata}}
    assert MT.oczekiwany_zwrot(karta, None) is not None    # FCF jest, brakuje tylko liczby akcji
