"""Jedyna aktywna strategia Fundamenty: wzrost, jakość, bilans/gotówka i wycena.

Moduł nie wydaje rekomendacji kupna/sprzedaży. Zwraca jawne statusy PASS/FAIL/UNKNOWN,
a brak danych nigdy nie jest traktowany jako zaliczenie kryterium.
"""
from __future__ import annotations

from typing import Any

PROFILES = {
    "USA": {
        "currency": "USD",
        "min_market_cap": 8_000_000_000,
        "min_avg_dollar_volume": 10_000_000,
        "revenue_cagr5": 0.07,
        "ebitda_ps_cagr5": 0.08,
        "dividend_years_preferred": 5,
        "dividend_is_gate": False,
    },
    "GPW": {
        "currency": "PLN",
        "min_market_cap": 300_000_000,
        "min_avg_dollar_volume": None,
        "revenue_cagr5": 0.07,
        "ebitda_ps_cagr5": 0.07,
        "dividend_years_preferred": 4,
        "dividend_is_gate": True,
    },
}

def _check(key: str, label: str, value: Any, ok: bool | None, display: Any = None, required: bool = True) -> dict:
    status = "unknown" if ok is None else ("pass" if ok else "fail")
    return {"key": key, "label": label, "value": value, "display": display, "status": status, "required": required}


def _stage(name: str, checks: list[dict]) -> dict:
    required = [x for x in checks if x["required"]]
    statuses = [x["status"] for x in required]
    status = "info" if not statuses else "fail" if "fail" in statuses else "unknown" if "unknown" in statuses else "pass"
    return {"name": name, "status": status, "checks": checks}


def _pct(x: Any) -> str | None:
    return None if x is None else f"{100 * x:.1f}%"


def _num(x: Any, suffix: str = "") -> str | None:
    return None if x is None else f"{x:,.2f}{suffix}"


def evaluate(metrics: dict, market: str, history: dict | None = None) -> dict:
    """Ocenia spółkę według pięciu etapów strategii. metrics są w jednostkach bazowych."""
    market = "GPW" if str(market).upper() == "GPW" else "USA"
    p = PROFILES[market]
    m = metrics or {}
    mcap = m.get("mcap")
    rev = m.get("rev_cagr5")
    ebitda_ps = m.get("ebitda_ps_cagr5")
    div_years = m.get("dividend_years", m.get("dywidenda_lata"))
    avg_dollar = m.get("avg_dollar_volume")

    s1 = [
        _check("market_cap", f"Kapitalizacja ≥ {p['min_market_cap'] / (1e9 if market == 'USA' else 1e6):g} {'mld USD' if market == 'USA' else 'mln PLN'}",
               mcap, None if mcap is None else mcap >= p["min_market_cap"], mcap),
    ]
    if p["min_avg_dollar_volume"] is not None:
        s1.append(_check("avg_dollar_volume", "Średni dzienny obrót ≥ 10 mln USD", avg_dollar,
                         None if avg_dollar is None else avg_dollar >= p["min_avg_dollar_volume"], avg_dollar, required=False))
    s1.extend([
        _check("revenue_cagr5", f"Przychody CAGR 5Y > {p['revenue_cagr5']:.0%}", rev,
               None if rev is None else rev > p["revenue_cagr5"], _pct(rev)),
        _check("ebitda_ps_cagr5", f"EBITDA na akcję CAGR 5Y > {p['ebitda_ps_cagr5']:.0%}", ebitda_ps,
               None if ebitda_ps is None else ebitda_ps > p["ebitda_ps_cagr5"], _pct(ebitda_ps)),
    ])
    s1.append(_check("dividend_years", f"Dywidenda: {p['dividend_years_preferred']} lat",
                     div_years, None if div_years is None else div_years >= p["dividend_years_preferred"],
                     None if div_years is None else f"{div_years} lat",
                     required=p["dividend_is_gate"]))

    gm_trend, om_trend = m.get("gross_margin_trend5"), m.get("oper_margin_trend5")
    eps_cagr = m.get("eps_cagr5")
    cycle = m.get("cyclical")
    s2 = [
        _check("gross_margin_trend5", "Marża brutto: trend 5Y", gm_trend,
               None if gm_trend is None else gm_trend >= -0.01, _pct(gm_trend)),
        _check("oper_margin_trend5", "Marża operacyjna: trend 5Y", om_trend,
               None if om_trend is None else om_trend >= -0.01, _pct(om_trend)),
        _check("eps_cagr5", "EPS: wzrost i stabilność 5Y", eps_cagr,
               None if eps_cagr is None else eps_cagr > 0, _pct(eps_cagr)),
        _check("cyclical", "Ryzyko cykliczności — wymaga oceny szczytu cyklu", cycle,
               None if cycle is None else not cycle, "cykliczna" if cycle else ("nie wykryto" if cycle is False else None),
               required=False),
    ]

    nd_ebitda = m.get("net_debt_ebitda")
    interest = m.get("interest_coverage")
    fcf_years = m.get("fcf_positive_years5")
    ocf_ni = m.get("ocf_net_income")
    fcf_ni = m.get("fcf_net_income")
    payout = m.get("fcf_dividend_payout")
    s3 = [
        _check("net_debt_ebitda", "Dług netto / EBITDA < 2×", nd_ebitda,
               None if nd_ebitda is None else nd_ebitda < 2, _num(nd_ebitda, "×"), required=bool(m.get("debt") or nd_ebitda is not None)),
        _check("interest_coverage", "Pokrycie odsetek > 5×", interest,
               None if interest is None else interest > 5, _num(interest, "×"), required=bool(m.get("debt") and m.get("debt") > 0)),
        _check("fcf_positive_years5", "Dodatni FCF w min. 4 z 5 lat", fcf_years,
               None if fcf_years is None else fcf_years >= 4, None if fcf_years is None else f"{fcf_years}/5"),
        _check("ocf_net_income", "OCF / zysk netto ≥ 0,8", ocf_ni,
               None if ocf_ni is None else ocf_ni >= 0.8, _num(ocf_ni, "×")),
        _check("fcf_net_income", "FCF wspiera zysk netto", fcf_ni,
               None if fcf_ni is None else fcf_ni >= 0.6, _num(fcf_ni, "×")),
        _check("fcf_dividend_payout", "Dywidenda pokryta FCF (< 75%)", payout,
               None if payout is None else payout < 0.75, _pct(payout), required=bool((m.get("div") or 0) > 0)),
    ]

    peg = m.get("peg_h") if m.get("peg_h") is not None else m.get("peg")
    dcf_pot = m.get("dcf_pot")
    pe_now, pe_hist = m.get("pe"), m.get("pe_med5")
    ev_ebitda = m.get("ev_ebitda")
    fcf_yield = m.get("fcf_yield")
    valuation = [
        _check("peg_h", "PEG-H (historyczny wzrost EPS)", peg, None, _num(peg), required=False),
        _check("dcf_pot", "Potencjał względem DCF", dcf_pot, None, _pct(dcf_pot), required=False),
        _check("pe_history", "P/E względem własnej mediany 5Y", pe_now / pe_hist - 1 if pe_now and pe_hist and pe_hist > 0 else None,
               None, _pct(pe_now / pe_hist - 1) if pe_now and pe_hist and pe_hist > 0 else None, required=False),
        _check("ev_ebitda", "EV / EBITDA", ev_ebitda, None, _num(ev_ebitda, "×"), required=False),
        _check("fcf_yield", "Rentowność FCF", fcf_yield, None, _pct(fcf_yield), required=False),
    ]
    s4 = _stage("Wycena i moment wejścia", valuation)

    portfolio = [
        _check("position_size", "Wielkość pozycji (roboczo 5–10%)", m.get("position_size"), None,
               _pct(m.get("position_size")), required=False),
        _check("entry_tranches", "Wejście w 1–2 transzach", m.get("entry_tranches"), None,
               m.get("entry_tranches"), required=False),
        _check("review_after_report", "Przegląd po raporcie", m.get("review_after_report"), None,
               m.get("review_after_report"), required=False),
    ]
    stages = [
        _stage("Sito wstępne", s1),
        _stage("Jakość biznesu i przewaga", s2),
        _stage("Gotówka i bilans", s3),
        s4,
        _stage("Zarządzanie pozycją", portfolio),
    ]
    hard_stages = stages[:3]
    eps_check_failed = next(x for x in s2 if x["key"] == "eps_cagr5")["status"] == "fail"
    failed = hard_stages[0]["status"] == "fail" or hard_stages[2]["status"] == "fail" or eps_check_failed
    unknown = any(x["status"] == "unknown" for x in hard_stages)
    expensive = peg is not None and peg > 2.0
    margin_warning = any(x["status"] == "fail" for x in s2[:2])
    liquidity_warning = avg_dollar is not None and p["min_avg_dollar_volume"] is not None and avg_dollar < p["min_avg_dollar_volume"]
    cycle_warning = cycle is True
    if failed:
        decision = "reject"
    elif unknown:
        decision = "incomplete"
    elif expensive or margin_warning or cycle_warning or liquidity_warning:
        decision = "watch"
    else:
        decision = "qualified"
    return {
        "version": 1, "market": market, "profile": p, "stages": stages,
        "decision": decision,
        "summary": {
            "passed": sum(x["status"] == "pass" for x in hard_stages),
            "failed": sum(x["status"] == "fail" for x in hard_stages),
            "unknown": sum(x["status"] == "unknown" for x in hard_stages),
            "cycle_warning": cycle_warning,
            "margin_warning": margin_warning,
            "liquidity_warning": liquidity_warning,
            "valuation_expensive": expensive,
        },
    }
