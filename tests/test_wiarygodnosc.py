from momentum import wiarygodnosc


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


def test_brak_danych_nie_jest_uznawany_za_brak_ryzyka():
    result = wiarygodnosc.ocena({})
    assert result["status"] == "insufficient_data"
    assert result["checked"] == 0
    assert result["signals"] == []


def test_sbc_i_presja_na_marze_sa_widoczne():
    result = wiarygodnosc.ocena({
        "ni_ttm": 10, "ocf_ttm": 12, "aktywa": 100,
        "sbc_przych": 0.18, "gross_margin_trend5": -0.04,
    })
    assert result["status"] == "needs_review"
    assert {s["code"] for s in result["signals"]} == {"stock_compensation", "gross_margin_trend"}
