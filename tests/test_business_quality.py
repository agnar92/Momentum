from momentum import business_quality


def test_six_business_quality_pillars_are_reported_without_score():
    rows = [
        ["2021-12-31", 100, 10, 12, 1, 15, 2, 1, 10, 11, 0.9, 9.0],
        ["2022-12-31", 115, 12, 14, 1.2, 18, 3, 1, 10, 11, 1.0, 9.5],
        ["2023-12-31", 130, 14, 16, 1.3, 21, 2, 1, 10, 11, 1.1, 10.0],
        ["2024-12-31", 150, 17, 20, 1.4, 25, 4, 2, 10, 11, 1.3, 11.0],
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
    assert report["expected"] == 17
    assert "score" not in report
    assert any("organiczny" in x for x in report["pillars"][0]["unknowns"])
    assert any("nie dowodzą" in x for x in report["pillars"][3]["unknowns"])


def test_missing_history_is_not_treated_as_positive_evidence():
    report = business_quality.ocena({}, {"y": []})
    assert report["status"] == "partial"
    assert report["available"] == 0
    assert report["coverage"] == 0
    assert all(p["available"] == 0 for p in report["pillars"])
