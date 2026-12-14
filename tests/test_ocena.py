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


def test_dcf_i_peg():
    v = O.dcf(100.0, 0.2, 0.1, 10.0, gotowka=50, dlug=20, r=0.10, tg=0.03, lata=5, wygaszanie=5)
    assert round(v, 4) == round(_dcf_reczny(), 4)
    assert O.dcf(100.0, -0.1, 0.1, 10.0) is None
    s = O.peg_scenariusze(30.0, 0.25)
    assert round(s["base"]["peg"], 3) == 1.2 and s["bear"]["peg"] > s["base"]["peg"] > s["bull"]["peg"]
    assert O.etykieta(0.5) == "Bardzo tania" and O.etykieta(0.0) == "Wyceniona uczciwie" and O.etykieta(None, 2.5) == "Droga"
    assert O.etykieta(0.5, 3.3) == "Bardzo droga" and O.etykieta(-0.5, 0.4) == "Bardzo tania"   # PEG przed DCF


def _dcf_reczny():
    pv, rev = 0.0, 100.0
    for t in range(1, 11):
        g = 0.1 if t <= 5 else 0.1 + (0.03 - 0.1) * (t - 5) / 5
        rev *= 1 + g
        pv += rev * 0.2 / 1.1 ** t
    pv += rev * 0.2 * 1.03 / 0.07 / 1.1 ** 10
    return (pv + 50 - 20) / 10


def test_oceny_percentyle_w_calej_liscie():
    rows = [dict(sector="T" if i < 5 else "Other", m=dict(
        rev_ps_cagr3=0.02 * i, eps_norm_cagr3=0.01 * i, pe_norm_score=10.0 + i, mcap=1e9
    )) for i in range(10)]
    O.oceny(rows)
    assert rows[9]["pct"]["rev_ps_cagr3"] > rows[0]["pct"]["rev_ps_cagr3"]
    assert "pe_norm_score" not in rows[0]["pct"]  # wycena nie jest częścią percentyli scoringu
    assert rows[0]["oceny"]["ogolna"] is None                                 # za mało wskaźników
    assert rows[0]["kompletnosc"]["niepelne"] and rows[0]["kompletnosc"]["wszystkie"] == 20


def test_strategie_i_typy():
    m = dict(rev_5y=0.8, rev_1y=0.2, ni_1y=0.3, roe=0.3, de=0.2, fcf_ttm=1e9, peg=0.8, peg_h=0.8, rev_cagr5=0.13, roa=0.15, roe_sec=0.3, roe_wcz=0.2, roe_wcz_lat=3, roce=0.25,
             rev_lata_10=4, mcap=100e9, rev_lata=[0.12, 0.13, 0.12, 0.14, 0.13])
    s = O.strategie(m, "Technology")
    assert all(ok for _, _, ok in s["7/7 (niskie ryzyko)"]) and all(ok for _, _, ok in s["Jakość (7 kryteriów)"])
    assert "7/7 (niskie ryzyko)" not in O.strategie(m, "Financial")
    assert O.typy(m, "Technology")[0][0] == "Stabilnie rosnąca"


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


def test_brakujace_dane_nie_dostaja_neutralnych_punktow_i_mediany():
    rows = [dict(sector="T", m=dict(rev_1y=0.1 * i, rev_cagr3=0.05 * i, ni_1y=0.02 * i, pe=10.0 + i, mcap=1e9)) for i in range(10)]
    rows[9]["m"]["rev_cagr3"] = None
    O.oceny(rows)
    assert rows[9]["oceny"]["wzrost"] is None
    assert rows[0]["med500"]["pe"] == 14.5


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


def test_dcf_wejscie_kontrola_z_finviz():
    m = dict(mcap=100e9, ps=5.0, pfcf=20.0, rev_ttm=10e9, fcf_ttm=30e9, fcf_margin=3.0, rev_cagr3=0.10, eps_next5=0.12)
    rev, g, mz, uw = O.dcf_wejscie(m)
    assert rev == 20e9                      # przychody SEC 2 × za małe -> Finviz
    assert abs(mz - 5e9 / 20e9) < 1e-12     # FCF SEC 6 × większy niż Finviz -> marża z Finviz
    assert len(uw) == 2
    ok = dict(mcap=100e9, ps=5.0, pfcf=20.0, rev_ttm=21e9, fcf_ttm=5.5e9, fcf_margin=5.5 / 21, rev_cagr3=0.10, eps_next5=0.12)
    assert O.dcf_wejscie(ok)[3] == []


def test_dcf_ostroznie_sbc_i_leasing():
    m = dict(fcf_margin=0.30, sbc_przych=0.10, rev_ttm=100.0, rev_cagr3=0.10, eps_next5=0.10)
    g, mz = O.dcf_domyslne(m, dict(y=[["2025-12-31", 100.0, 20.0, 30.0, 10.0]]))
    assert abs(mz - 0.20) < 1e-12               # (FCF − SBC) / przychody
    m2 = dict(m, mcap=1000.0, ps=10.0, shares=10.0, cash=0.0, debt=50.0, leasing=25.0)
    O.dcf_scenariusze(m2, dict(y=[]))
    assert m2["dcf_dlug"] == 75.0


def test_przeplywy_zyskownosc_i_ostrzezenia():
    m = dict(roe=0.30, roa=0.15, roe_sec=0.30, roe_wcz=0.20, roe_wcz_lat=3, roce=0.35, ocf_dlug=0.8, capex_ocf=0.07, skup_netto_mc=0.031, fcf_aktywa=0.19)
    s = O.strategie(m, "Technology")
    assert all(ok for _, _, ok in s["Zyskowność (4 kryteria)"]) and all(ok for _, _, ok in s["Przepływy pieniężne (4 kryteria)"])
    o = O.ostrzezenia(dict(eps_next5=0.17, rev_cagr5=0.03, rev_lata=[0.02, -0.15, 0.30], ni_1y=1.5, rev_1y=0.05), rank=10)
    assert len(o) == 2          # prognoza vs przychody, jednorazowy zysk (cykliczna wymaga prognozy > 25 %)
    assert O.ostrzezenia(dict(eps_next5=0.40, rev_cagr5=0.30, rev_lata=[0.5, -0.2, 0.6]), rank=5)   # cykliczna + duża spółka


def test_duzy_zwyciezca():
    m = dict(mcap=3e12, przych_lata_wzrostu_10=10, przych_10l=3.5, roe=0.3, fcf_ttm=7e10, de=0.2)
    assert all(ok for _, _, ok in O.strategie(m, "Technology")["Duży zwycięzca (10+ lat)"])
    m["przych_lata_wzrostu_10"] = 7
    assert not all(ok for _, _, ok in O.strategie(m, "Technology")["Duży zwycięzca (10+ lat)"])


def test_zysk_znormalizowany_i_peg():
    def kw(v):      # 4 kwartały 2026 o tej samej wartości
        return {"X": [[f"2026-{a}", f"2026-{b}", v, f"2026-{b[:2]}-28"] for a, b in
                      (("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"), ("10-01", "12-31"))]}
    ex = {k: kw(v) for k, v in dict(rev=100.0, ni=40.0, op=30.0, odsetki=5.0, przed_pod=50.0, podatek=10.0).items()}
    fv = dict(price=100.0, PE=25.0, estLTGrowth=20.0, marketCap=1000.0)
    m, _ = O.metryki(ex, fv, dzis=dt.date(2027, 3, 1))
    assert abs(m["ni_norm"] - 4 * 25 * 0.8) < 1e-9          # (op − odsetki) × (1 − 20 %)
    assert abs(m["eps_norm"] - 4.0 * 80 / 160) < 1e-9 and abs(m["peg_gaap"] - 1.25) < 1e-9
    assert m["peg_norm_uzyte"] and abs(m["peg"] - 2.5) < 1e-9
    assert any("zawyżony" in x for x in O.ostrzezenia(m))


def test_zdarzenia_8k():
    from momentum import zdarzenia as Z
    d = {"filings": {"recent": {"form": ["8-K", "8-K", "NT 10-Q", "8-K"], "filingDate": ["2026-11-12", "2026-10-01", "2026-08-01", "2025-01-01"],
                                "items": ["5.02,9.01", "2.02,9.01", "", "4.02"], "accessionNumber": ["0001-26-1", "0001-26-2", "0001-26-3", "0001-25-4"],
                                "primaryDocument": ["a.htm", "b.htm", "c.htm", "d.htm"]}}}
    zd = Z.z_submissions(d, 1045810, dzis=dt.date(2026, 11, 22))
    assert [z["f"] for z in zd] == ["8-K", "NT 10-Q"]       # wyniki kwartalne (2.02) pominięte, zdarzenie sprzed roku też
    assert zd[0]["poz"] == 1 and zd[1]["poz"] == 2 and zd[0]["u"].endswith("/1045810/0001261/a.htm")
    assert len(Z.ostrzezenia(zd)) == 1


def test_lynch_fazy_i_sygnaly():
    m = dict(rev_1y=0.30, rev_cagr3=0.25, rev_cagr5=0.25, przysp=0.01, rev_q_yoy3=[0.35, 0.30, 0.25], peg=2.5, peg_h=2.5, zapasy_1y=0.50, zapasy_przych=0.10, dlug_rosnie_kw=5)
    assert O.faza(m)[0] == "Szybka ekspansja"
    lis = O.lynch(m, "Szybko rosnąca")["lista"]
    stany = {k: s for k, _, s, _ in lis}
    assert stany["Sprzedaż nie hamuje 2 kwartały z rzędu"] is False and stany["P/E nie jest absurdalnie wysokie względem historycznego wzrostu (PEG-H < 2)"] is False
    assert stany["Zapasy nie rosną szybciej niż sprzedaż"] is False and stany["Dług nie rośnie 5 kwartałów z rzędu"] is False
    assert O.faza(dict(rev_1y=0.05, rev_cagr3=0.15, rev_cagr5=0.25))[0] == "Dojrzewanie"
    s = dict(pe=30.0, pe_med5=20.0, rev_1y=0.08, rev_cagr5=0.10)
    assert {k: v for k, _, v, _ in O.lynch(s, "Stabilnie rosnąca")["lista"]}["P/E nie odbiegło wysoko od normalnego (≤ 1,3 × mediana z 5 lat)"] is False
    assert all(st == "niepotwierdzony" for *_, st in lis[:4]) and lis[-1][3] == "nietestowany"
    wl = {k: (s_, st) for k, _, s_, st in O.lynch(dict(spadek_2l=["przychody"], div=0.02, dyw_rosnie_5=True), "Wolno rosnąca")["lista"]}
    assert wl["Sprzedaż nie spada 2 lata z rzędu (utrata rynku)"] == (False, "potwierdzony") and wl["Dywidenda rośnie 5 lat z rzędu"] == (True, "potwierdzony")
    st = {k: (s_, x) for k, _, s_, x in O.lynch(dict(nm=0.3, nm_gorna_tercyla_stab=True), "Stabilnie rosnąca")["lista"]}
    assert st["Wysoka marża netto (górna 1/3 stabilnie rosnących)"] == (True, "potwierdzony")
    assert abs(O.lynch(dict(eps_next5=0.15, div=0.02, pe=17.0), "Wolno rosnąca")["wskaznik"] - 1.0) < 1e-9
    h = dict(q=[[f"2025-{mm:02d}-28", 0, 10, 0, 0, 0] for mm in range(1, 13)])
    assert abs(O.pe_mediana(h, (["2024-01-01"], [100.0]), 4) - 10.0) < 1e-9    # 100 × 4 ÷ 40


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


def test_dcf_fcff_dodaje_odsetki_po_podatku():
    """FCFF: marża = FCF − SBC + odsetki × (1 − podatek); dług odejmowany od wartości, więc koszt długu nie jest liczony dwa razy."""
    m = dict(rev_cagr3=0.05, eps_next5=0.08, fcf_margin=0.20, sbc_przych=0.02, odsetki_ttm=50.0, rev_ttm=1000.0, stopa_pod=0.20)
    g, mz = O.dcf_domyslne(m, None)
    assert abs(g - 0.05) < 1e-12
    assert abs(m["odsetki_przych"] - 0.04) < 1e-12          # 50 × 0,8 ÷ 1000
    assert abs(mz - (0.20 - 0.02 + 0.04)) < 1e-12
    m2 = dict(rev_cagr3=0.05, fcf_margin=0.20, rev_ttm=1000.0)   # bez odsetek → bez zmian
    assert abs(O.dcf_domyslne(m2, None)[1] - 0.20) < 1e-12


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


def test_lynch_listy():
    """Rozdz. 8, 9, 13, 15: listy liczą się z danych; punkty jakościowe zostają do oceny własnej (None)."""
    m = dict(pe=15.0, pe_med5=20.0, peg=0.8, inst_proc=0.4, ins_kupujacy=2, ins_kupno_12m=2e6, akcje_3l=-0.05, zysk_lata=5, de=0.2, net_cash=1e9,
             rev_cagr5=0.12, rec_zysk=(2020, -0.1), rec_kurs_2020=-0.25, rec_spy_2020=-0.34, dyworsyfikacja=False, wydzielona="2019-05-01",
             analitycy=8, emerytury_mc=-0.02, marza_przed=0.25, marza_przed_med=0.15, net_cash_mc=0.1, gotowka_na_akcje=5.0, mcap=1e10)
    L = O.lynch(m, "Stabilnie rosnąca")
    zak = {co: s for co, _, s in L["zakup"]}
    assert zak["Zarząd lub rada kupują akcje (12 mies.)"] is True and zak["Zysk przetrwał recesję (2009 / 2020: spadek ≤ 25 %)"] is True
    assert any(s is None and w == "oceń sam" for _, w, s in L["zakup"])
    assert len(L["cechy"]) == 13 and dict((c, s) for c, _, s in L["cechy"])["Wydzielona ze spółki matki"] is True
    assert all(s is not False for _, _, s in L["unikaj"])
    liczby = {c: s for c, _, s, _ in L["liczby"]}
    assert liczby["Marża przed opodatkowaniem na tle branży"] is True and liczby["Zobowiązania emerytalne (niedofinansowanie)"] is True


def test_insiderzy_z_pliku_sec(tmp_path, monkeypatch):
    """Zbiorcze dane SEC Form 4: liczą się zakupy na rynku (P) zarządu i rady, nie 10-procentowych akcjonariuszy."""
    import io
    import zipfile
    import spolki
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("SUBMISSION.tsv", "ACCESSION_NUMBER\tISSUERCIK\tDOCUMENT_TYPE\nA1\t0000000123\t4\nA2\t0000000123\t4\nA3\t0000000123\t4\n")
        z.writestr("REPORTINGOWNER.tsv", "ACCESSION_NUMBER\tRPTOWNERCIK\tRPTOWNER_RELATIONSHIP\nA1\t9\tDirector\nA2\t8\tTenPercentOwner\nA3\t7\tOfficer\n")
        z.writestr("NONDERIV_TRANS.tsv", "ACCESSION_NUMBER\tTRANS_DATE\tTRANS_CODE\tTRANS_SHARES\tTRANS_PRICEPERSHARE\n"
                   "A1\t01-NOV-2026\tP\t3000\t10\nA2\t01-NOV-2026\tP\t1000\t10\nA3\t02-NOV-2026\tS\t50\t10\n")
    (tmp_path / "form345_2026q4.zip").write_bytes(buf.getvalue())

    class R:
        text = '<a href="/files/x/2026q4_form345.zip">'
    monkeypatch.setattr(spolki.requests, "get", lambda *a, **k: R())
    out = spolki.insiderzy(str(tmp_path), log=lambda *a: None, dzis=dt.date(2026, 11, 25))
    assert out["123"] == {"kupno": 30000.0, "sprzedaz": 500.0, "kupujacy": 1}


def test_wydzielenie():
    from momentum import zdarzenia as Z
    d = {"filings": {"recent": {"form": ["10-K", "10-12B", "10-12B/A"], "filingDate": ["2024-02-01", "2019-03-01", "2019-04-01"]}}}
    assert Z.wydzielenie(d) == "2019-03-01" and Z.wydzielenie({}) is None


def test_cykliczna_peg_nie_dotyczy():
    y = [["2016", 100, 10], ["2017", 90, 5], ["2018", 120, 12], ["2019", 100, -1], ["2020", 130, 15], ["2021", 140, 14]]
    assert O.cykl_spadki(y) == 2
    m = {"cykliczna": 70, "cykl_spadki": 2, "peg": 0.2, "pe": 8, "pe_med5": 20, "ni_1y": 1.5}
    assert O.cykliczna(m) and not O.cykliczna({"cykliczna": 40, "cykl_spadki": 3}) and not O.cykliczna({"cykliczna": 100, "cykl_spadki": 1})
    ost = O.ostrzezenia(m)
    assert m.get("cykl_szczyt") and any("cykliczna" in x for x in ost)
    st = O.strategie(dict(m, rev_5y=1, rev_1y=0.2, ni_1y=0.2, roe=0.3, de=0.1, fcf=1), "Technology")
    peg = [k for k in next(v for n, v in st.items() if n.startswith("7/7")) if k[0].startswith("PEG")][0]
    assert "nie dotyczy" in peg[0] and peg[2] is False


def test_typy_cykl_na_pierwszym_miejscu():
    ty = [("Szybko rosnąca", 100.0, ""), ("Cykliczna", 90.0, "")]
    assert O.typy_cykl(ty, {"cykliczna": 90, "cykl_spadki": 3})[0][0] == "Cykliczna"
    assert O.typy_cykl(ty, {"cykliczna": 90, "cykl_spadki": 1})[0][0] == "Szybko rosnąca"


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


def test_fundamental_score_uses_only_quality_and_growth():
    rows = _fundamental_rows()
    O.oceny(rows)
    r = rows[-1]
    o = r["oceny"]
    expected = (0.40 * o["sila"] + 0.30 * o["wzrost"]) / 0.70
    assert abs(o["fundamental"] - expected) < 0.001
    assert o["ogolna"] == round(o["fundamental"], 1)
    assert r["kompletnosc"]["ogolna_liczone"] == 2
    assert "peg_h" not in r["pct"]
    assert r["pct"]["qr"] is not None
    assert r["pct"]["debt_assets"] > rows[0]["pct"]["debt_assets"]


def test_analyst_forecasts_and_pfcf_do_not_change_score():
    rows = _fundamental_rows()
    O.oceny(rows)
    before = rows[-1]["oceny"]["fundamental"]
    rows[-1]["m"]["peg"] = 999.0
    rows[-1]["m"]["eps_next5"] = 9.0
    rows[-1]["m"]["pfcf"] = 9999.0
    O.oceny(rows)
    assert rows[-1]["oceny"]["fundamental"] == before


def test_history_eps_growth_uses_median_and_caps_outlier():
    series = [(f"{year}-12-31", value) for year, value in zip(range(2020, 2026), [10, 12, 14, 17, 20, 60])]
    median, consistency, count = O.history_eps_growth(series)
    assert count == 5
    assert median < 1.0
    assert consistency == 1.0
    assert O.history_eps_growth(series[:3])[2] == 2


def test_peg_h_uses_median_of_overlapping_three_year_eps_cagrs():
    series = [(f"{year}-12-31", value) for year, value in zip(range(2018, 2026), [10, 12, 14, 17, 20, 24, 29, 35])]
    growth, windows = O.history_eps_cagr3(series)
    expected = sorted((series[i + 3][1] / series[i][1]) ** (365.25 / (O.F.D(series[i + 3][0]) - O.F.D(series[i][0])).days) - 1
                      for i in range(len(series) - 3))
    assert windows == 5
    assert growth == (expected[2])


def test_peg_h_skips_negative_and_near_zero_eps_windows():
    negative = [(f"{year}-12-31", value) for year, value in zip(range(2018, 2024), [-2, 1, 2, 3, 4, 5])]
    near_zero = [(f"{year}-12-31", value) for year, value in zip(range(2018, 2023), [0.01, 1, 2, 3, 4])]
    growth, windows = O.history_eps_cagr3(negative)  # pomija okno loss-to-profit, używa dwóch późniejszych okien dodatnich
    assert growth is not None and windows == 2
    assert O.history_eps_cagr3(near_zero) == (None, 1)
    crossing = [(f"{year}-12-31", value) for year, value in zip(range(2018, 2024), [1, 2, -1, 3, 4, 5])]
    assert O.history_eps_cagr3(crossing) == (None, 0)


def test_fcf_conversion_uses_median_and_ignores_near_zero_or_missing_earnings():
    assert O.history_fcf_conversion([(10, 10), (12, 12), (1, 0.01), (15, 15), (16, 16)]) == 1.0
    assert O.history_fcf_conversion([(10, 10), (None, 12), (15, -2), (20, 20)]) is None


def test_fundamental_score_does_not_require_valuation_data():
    rows = _fundamental_rows(12)
    for row in rows:
        row["m"]["fcf_ttm"] = None
        row["m"]["dcf_pot"] = None
    O.oceny(rows)
    assert rows[0]["oceny"]["wycena"] is None
    assert rows[0]["oceny"]["fundamental"] is not None


def test_cyclical_company_is_not_scored_by_peg_h():
    rows = _fundamental_rows(12)
    for row in rows:
        row["m"]["cykliczna"] = 80
        row["m"]["cykl_spadki"] = 2
    O.oceny(rows)
    assert "peg_h" not in rows[-1]["pct"]
    assert "pe_norm_score" not in rows[-1]["pct"]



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
