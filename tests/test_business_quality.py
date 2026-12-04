from momentum import business_quality


def test_six_business_quality_pillars_are_reported_without_score():
    rows = [
        ["2021-12-31", 100, 10, 12, 1, 15, 2, 1, 10, 11, 5, 0.40],
        ["2022-12-31", 115, 12, 14, 1.2, 18, 3, 1, 10, 11, 10, 0.42],
        ["2023-12-31", 130, 14, 16, 1.3, 21, 2, 1, 10, 11, 0, 0.44],
        ["2024-12-31", 150, 17, 20, 1.4, 25, 4, 2, 10, 11, 15, 0.46],
    ]
    report = business_quality.ocena({
        "gross_margin_5y": 0.55,
        "gross_margin_trend5": 0.01,
        "oper_margin_5y": 0.18,
        "fcf_margin_5y": 0.12,
        "fcf_conversion_5y": 1.1,
        "fcf_positive_years5": 5,
        "fcf_roic_5y": 0.2,
    }, {"y": rows})
    assert [p["id"] for p in report["pillars"]] == [
        "demand", "economics", "cash", "moat", "management", "durability"
    ]
    assert report["available"] > 0
    assert report["expected"] == 18
    assert "score" not in report
    demand = report["pillars"][0]
    sales_growth = next(m for m in demand["metrics"] if m["code"] == "sales_ps_cagr3")
    acquisition = next(m for m in demand["metrics"] if m["code"] == "acquisition_spend_ratio_3y")
    assert sales_growth["value"] is not None
    assert sales_growth["unit"] == "%"
    assert sales_growth["series_unit"] == "USD/akcję"
    assert sales_growth["series"][-1]["value"] == round(150 / 11, 6)
    assert acquisition["value"] is not None
    assert acquisition["value"] > 0
    economics = report["pillars"][1]
    gross_margin = next(m for m in economics["metrics"] if m["code"] == "gross_margin_5y")
    assert len(gross_margin["series"]) == 4
    assert any("organiczny" in x for x in report["pillars"][0]["unknowns"])
    assert any("nie dowodzą" in x for x in report["pillars"][3]["unknowns"])


def test_missing_history_is_not_treated_as_positive_evidence():
    report = business_quality.ocena({}, {"y": []})
    assert report["status"] == "partial"
    assert report["available"] == 0
    assert report["coverage"] == 0
    assert all(p["available"] == 0 for p in report["pillars"])


def test_peer_benchmarks_use_industry_then_sector_and_exclude_self():
    rows = []
    for index in range(7):
        industry = "Software" if index < 3 else "Semiconductors"
        rows.append({
            "t": f"T{index}",
            "industry": industry,
            "sector": "Technology",
            "m": {"business_quality": {"pillars": [{
                "metrics": [
                    {"code": "gross_margin_5y", "unit": "%", "value": index / 10},
                    {"code": "buybacks_latest", "unit": "USD", "value": 100 + index},
                ]
            }]}},
        })

    business_quality.dodaj_benchmarki(rows, minimum=5)
    first = rows[0]["m"]["business_quality"]["pillars"][0]["metrics"]
    gross_margin = next(m for m in first if m["code"] == "gross_margin_5y")
    buybacks = next(m for m in first if m["code"] == "buybacks_latest")
    assert gross_margin["benchmark"]["level"] == "sector"
    assert gross_margin["benchmark"]["n"] == 6
    assert gross_margin["benchmark"]["value"] == 0.35
    assert "benchmark" not in buybacks
