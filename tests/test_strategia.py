from momentum.strategia import evaluate


def _metrics(**overrides):
    data = {
        "mcap": 12_000_000_000,
        "avg_dollar_volume": 25_000_000,
        "rev_cagr5": 0.12,
        "ebitda_ps_cagr5": 0.11,
        "dividend_years": 6,
        "gross_margin_trend5": 0.01,
        "oper_margin_trend5": 0.005,
        "eps_cagr5": 0.14,
        "cyclical": False,
        "net_debt_ebitda": 0.8,
        "interest_coverage": 9.0,
        "fcf_positive_years5": 5,
        "ocf_net_income": 1.1,
        "fcf_net_income": 0.9,
        "fcf_dividend_payout": 0.35,
        "div": 0.01,
        "peg_h": 1.4,
        "dcf_pot": 0.2,
        "pe": 22.0,
        "pe_med5": 25.0,
        "ev_ebitda": 14.0,
        "fcf_yield": 0.04,
    }
    data.update(overrides)
    return data


def test_us_company_passes_the_single_strategy():
    result = evaluate(_metrics(), "USA")
    assert result["decision"] == "qualified"
    assert [stage["status"] for stage in result["stages"][:3]] == ["pass", "pass", "pass"]


def test_us_dividend_is_preference_not_a_hard_gate():
    result = evaluate(_metrics(dividend_years=0, div=0.0, fcf_dividend_payout=None), "USA")
    assert result["stages"][0]["status"] == "pass"
    assert result["decision"] == "qualified"


def test_gpw_dividend_history_is_a_hard_gate():
    result = evaluate(_metrics(mcap=500_000_000, avg_dollar_volume=None, dividend_years=2), "GPW")
    assert result["stages"][0]["status"] == "fail"
    assert result["decision"] == "reject"


def test_missing_data_is_not_counted_as_a_pass():
    result = evaluate({}, "USA")
    assert result["decision"] == "incomplete"
    assert result["summary"]["unknown"] > 0


def test_cyclical_business_is_flagged_for_manual_cycle_review():
    result = evaluate(_metrics(cyclical=True), "USA")
    assert result["decision"] == "watch"
    assert result["summary"]["cycle_warning"] is True


def test_expensive_valuation_moves_qualified_company_to_watch():
    result = evaluate(_metrics(peg_h=2.5), "USA")
    assert result["decision"] == "watch"
    assert result["stages"][3]["status"] == "info"


def test_missing_dividend_value_does_not_crash_strategy():
    result = evaluate(_metrics(div=None, fcf_dividend_payout=None), "USA")
    assert result["decision"] == "qualified"
    payout = next(check for check in result["stages"][2]["checks"] if check["key"] == "fcf_dividend_payout")
    assert payout["status"] == "unknown"
    assert payout["required"] is False
