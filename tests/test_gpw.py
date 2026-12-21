

def test_nastepny_okres_dla_daty_z_przyszlosci():
    import datetime as dt
    import gpw
    d = dt.date(2026, 12, 20)
    assert gpw._nastepny_okres(["2025-09-30", "2025-12-31"], d) == "2026-03-31"          # krok kwartalny
    assert gpw._nastepny_okres(["2024-12-31", "2025-12-31"], d) is None                  # następny rok jeszcze się nie skończył
    assert gpw._nastepny_okres(["2023-12-31", "2024-12-31"], d) == "2025-12-31"
    assert gpw._nastepny_okres(["2025-12-31"], d) is None
    th = lambda t: f'<th class="thq h">{t}</th>'  # noqa: E731
    h = ('<table class="report-table">' + th("(wrz 25)") + th("(gru 25)") + th("(mar 28)") + th("(cze 28)")
         + '<tr data-field="IncomeRevenues">' + "".join(f'<td class="h"><span class="pv"><span>{v}</span></span></td>' for v in (1, 2, 3, 4)) + "</tr></table>")
    assert sorted(gpw.br_tabela(h, ("IncomeRevenues",))["IncomeRevenues"]) == ["2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30"]


def test_napraw_daty_br_z_pamieci_podrecznej():
    import datetime as dt
    import gpw
    d = {"_v": 7, "qIncomeRevenues": {"2025-09-30": 1, "2025-12-31": 2, "2028-03-31": 3, "2028-06-30": 4, "ttm:2028-06-30": 10}, "IncomeRevenues": {"2025-12-31": 5}}
    w = gpw.napraw_daty_br(d, dt.date(2026, 12, 20))
    assert w["qIncomeRevenues"] == {"2025-09-30": 1, "2025-12-31": 2, "2026-03-31": 3, "2026-06-30": 4, "ttm:2026-06-30": 10}
    assert w["IncomeRevenues"] == {"2025-12-31": 5}
