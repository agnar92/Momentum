from momentum import ocena, wiarygodnosc


def test_silny_przeplyw_gotowki_i_brak_sygnalow():
    result = wiarygodnosc.ocena({
        "ni_ttm": 100, "ocf_ttm": 110, "aktywa": 1000, "ni_norm": 98,
        "zapasy_1y": 0.08, "rev_1y": 0.12, "zapasy_przych": 0.10,
        "sbc_przych": 0.02, "fcf_positive_rate5": 1.0,
        "debt_assets": 0.20, "gross_margin_trend5": 0.01,
    })
    assert result["status"] == "no_material_red_flags"
    assert result["high"] == 0
    assert result["warning"] == 0
    assert result["checked"] == 8
    assert result["available"] == result["expected"] == 8
    assert result["coverage"] == 1.0
    assert len(result["checks"]) == 8
    assert result["signals"] == []
    assert result["missing"] == []
    assert result["not_applicable"] == []
    assert all(check["status"] == "ok" for check in result["checks"])


def test_slaba_konwersja_i_duza_roznica_zysku():
    result = wiarygodnosc.ocena({
        "ni_ttm": 100, "ocf_ttm": 20, "aktywa": 300,
        "ni_norm": 50, "fcf_positive_rate5": 0.2,
    })
    assert result["status"] == "needs_review"
    assert result["high"] >= 2
    assert {s["code"] for s in result["signals"]} >= {
        "cash_conversion", "accruals_assets", "reported_vs_normalized", "fcf_consistency"
    }
    assert len(result["checks"]) == 4
    assert result["coverage"] == 0.5


def test_brak_danych_nie_jest_uznawany_za_brak_ryzyka():
    result = wiarygodnosc.ocena({})
    assert result["status"] == "insufficient_data"
    assert result["checked"] == 0
    assert result["available"] == 0
    assert result["coverage"] == 0.0
    assert len(result["missing"]) == 8
    assert result["signals"] == []
    assert result["checks"] == []


def test_sbc_i_presja_na_marze_sa_widoczne():
    result = wiarygodnosc.ocena({
        "ni_ttm": 10, "ocf_ttm": 12, "aktywa": 100,
        "sbc_przych": 0.18, "gross_margin_trend5": -0.04,
    })
    assert result["status"] == "needs_review"
    assert {s["code"] for s in result["signals"]} == {"stock_compensation", "gross_margin_trend"}
    assert {c["code"] for c in result["checks"]} == {"cash_conversion", "accruals_assets", "stock_compensation", "gross_margin_trend"}


def test_niskie_zapasy_sa_jawnie_oznaczone_jako_nieadekwatne():
    result = wiarygodnosc.ocena({
        "ni_ttm": 100, "ocf_ttm": 100, "aktywa": 1000,
        "zapasy_przych": 0.01,
    })
    assert result["status"] == "insufficient_data"
    assert result["available"] == 2
    assert result["applicable"] == 7
    assert result["coverage"] == round(2 / 7, 3)
    assert result["not_applicable"][0]["code"] == "inventory_vs_sales"
    assert "inventory_vs_sales" not in {x["code"] for x in result["missing"]}


def test_wartosci_niepoprawne_nie_sa_punktowane():
    result = wiarygodnosc.ocena({
        "ni_ttm": float("nan"), "ocf_ttm": float("inf"),
        "sbc_przych": "nieznane", "debt_assets": None,
    })
    assert result["available"] == 0
    assert result["status"] == "insufficient_data"
    assert result["signals"] == []


def test_metryki_dolaczaja_raport_forensic_przy_braku_danych():
    metrics, _ = ocena.metryki({}, {})
    report = metrics["wiarygodnosc"]
    assert report["status"] == "insufficient_data"
    assert report["available"] == 0
    assert len(report["missing"]) == 8
