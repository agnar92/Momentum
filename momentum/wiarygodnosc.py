"""Kontrola wiarygodności zysków i ryzyka rachunkowości.

To warstwa diagnostyczna, nie detektor oszustw. Brak sygnałów nie oznacza braku ryzyka.
Nie zastępuje czytania 10-K/20-F ani analizy modelu biznesowego.
"""
from __future__ import annotations

EXPECTED_CHECKS = (
    "cash_conversion",
    "accruals_assets",
    "reported_vs_normalized",
    "inventory_vs_sales",
    "stock_compensation",
    "fcf_consistency",
    "debt_to_assets",
    "gross_margin_trend",
)
MIN_CLEAR_COVERAGE = 0.75


def _num(value):
    """Zamienia wartość na skończoną liczbę; brak i NaN/inf pozostają None."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if value == value and abs(value) != float("inf") else None


def ocena(m):
    """Zwraca wszystkie dostępne kontrole, ostrzeżenia i pokrycie danych.

    Progi są heurystykami do ręcznego przeglądu, nie automatycznym wykluczeniem.
    'no_material_red_flags' wymaga co najmniej 75% pokrycia kontroli, które mają
    zastosowanie do danego modelu biznesowego. Pozostałe kontrole są jawnie
    oznaczone jako brakujące albo nieadekwatne.
    """
    checks = []
    signals = []
    not_applicable = []

    def add(code, label, value, severity, explanation):
        rounded = round(value, 4) if isinstance(value, (int, float)) else value
        check = {
            "code": code,
            "label": label,
            "value": rounded,
            "status": severity or "ok",
            "severity": severity,
            "explanation": (
                explanation if severity else
                "Nie przekracza progu ostrzegawczego. To nie jest samo w sobie potwierdzenie jakości biznesu."
            ),
        }
        checks.append(check)
        if severity:
            signals.append(check)

    ni, ocf, assets = (_num(m.get(k)) for k in ("ni_ttm", "ocf_ttm", "aktywa"))
    if ni is not None and ni > 0 and ocf is not None:
        ratio = ocf / ni
        add(
            "cash_conversion", "Przepływy operacyjne / zysk netto", ratio,
            "high" if ratio < 0.30 else "warning" if ratio < 0.70 else None,
            "Zysk netto słabo zamienia się w gotówkę; sprawdź kapitał obrotowy i rozliczenia międzyokresowe.",
        )

    if ni is not None and ocf is not None and assets is not None and assets > 0:
        accruals = (ni - ocf) / assets
        add(
            "accruals_assets", "Rozbieżność zysku i gotówki / aktywa", accruals,
            "high" if accruals > 0.20 else "warning" if accruals > 0.10 else None,
            "Wysoki dodatni poziom może oznaczać, że wynik w większym stopniu opiera się na memoriałach niż gotówce.",
        )

    reported, normalized = _num(m.get("ni_ttm")), _num(m.get("ni_norm"))
    if reported is not None and reported > 0 and normalized is not None:
        gap = (reported - normalized) / reported
        add(
            "reported_vs_normalized", "Udział zysku ponad zysk znormalizowany", gap,
            "high" if gap > 0.40 else "warning" if gap > 0.25 else None,
            "Sprawdź pozycje nieoperacyjne, jednorazowe korzyści podatkowe i zyski ze sprzedaży aktywów.",
        )

    inventory_share = _num(m.get("zapasy_przych"))
    inventory_growth, revenue_growth = _num(m.get("zapasy_1y")), _num(m.get("rev_1y"))
    if inventory_share is not None and 0 <= inventory_share < 0.03:
        not_applicable.append({
            "code": "inventory_vs_sales",
            "label": "Wzrost zapasów ponad wzrost sprzedaży",
            "reason": "Zapasy stanowią mniej niż 3% przychodów; ta kontrola ma ograniczone znaczenie dla takiego modelu biznesowego.",
        })
    elif inventory_share is not None and inventory_growth is not None and revenue_growth is not None:
        spread = inventory_growth - revenue_growth
        add(
            "inventory_vs_sales", "Wzrost zapasów ponad wzrost sprzedaży", spread,
            "high" if spread > 0.30 else "warning" if spread > 0.15 else None,
            "Zapasy rosną szybciej niż sprzedaż; sprawdź rotację, odpisy i ryzyko przestarzałych produktów.",
        )

    sbc = _num(m.get("sbc_przych"))
    if sbc is not None:
        add(
            "stock_compensation", "Wynagrodzenia akcjami / przychody", sbc,
            "high" if sbc > 0.15 else "warning" if sbc > 0.08 else None,
            "SBC jest realnym kosztem ekonomicznym dla akcjonariuszy; oceń rozwodnienie i skup akcji.",
        )

    fcf_rate = _num(m.get("fcf_positive_rate5"))
    if fcf_rate is not None:
        add(
            "fcf_consistency", "Udział lat z dodatnim FCF (ostatnie 5 lat)", fcf_rate,
            "high" if fcf_rate < 0.40 else "warning" if fcf_rate < 0.60 else None,
            "Niska powtarzalność wolnych przepływów wymaga wyjaśnienia cyklu inwestycyjnego i kapitału obrotowego.",
        )

    debt_assets = _num(m.get("debt_assets"))
    if debt_assets is not None:
        add(
            "debt_to_assets", "Dług / aktywa", debt_assets,
            "high" if debt_assets > 0.80 else "warning" if debt_assets > 0.60 else None,
            "Wysoka dźwignia ogranicza odporność na spadek popytu i marż.",
        )

    gm_trend = _num(m.get("gross_margin_trend5"))
    if gm_trend is not None:
        add(
            "gross_margin_trend", "Trend marży brutto (5 lat)", gm_trend,
            "warning" if gm_trend < -0.02 else None,
            "Trwała kompresja marży może wskazywać na presję cenową, koszty lub słabnącą przewagę produktu.",
        )

    checked_codes = {item["code"] for item in checks}
    not_applicable_codes = {item["code"] for item in not_applicable}
    labels = (
        ("cash_conversion", "Przepływy operacyjne / zysk netto"),
        ("accruals_assets", "Rozbieżność zysku i gotówki / aktywa"),
        ("reported_vs_normalized", "Zysk raportowany względem znormalizowanego"),
        ("inventory_vs_sales", "Wzrost zapasów ponad wzrost sprzedaży"),
        ("stock_compensation", "Wynagrodzenia akcjami / przychody"),
        ("fcf_consistency", "Powtarzalność dodatniego FCF"),
        ("debt_to_assets", "Dług / aktywa"),
        ("gross_margin_trend", "Trend marży brutto"),
    )
    missing = [
        {"code": code, "label": label}
        for code, label in labels
        if code not in checked_codes and code not in not_applicable_codes
    ]

    checked = len(checks)
    expected = len(EXPECTED_CHECKS)
    applicable = expected - len(not_applicable)
    coverage = checked / applicable if applicable else 1.0
    high = sum(item["severity"] == "high" for item in signals)
    warning = sum(item["severity"] == "warning" for item in signals)

    if high:
        status = "needs_review"
    elif warning:
        status = "monitor"
    elif coverage < MIN_CLEAR_COVERAGE:
        status = "insufficient_data"
    else:
        status = "no_material_red_flags"

    return {
        "status": status,
        "high": high,
        "warning": warning,
        "checked": checked,
        "available": checked,
        "expected": expected,
        "applicable": applicable,
        "coverage": round(coverage, 3),
        "coverage_level": "good" if coverage >= 0.75 else "partial" if coverage >= 0.50 else "low",
        "checks": checks,
        "signals": signals,
        "not_applicable": not_applicable,
        "missing": missing,
        "disclaimer": "Sygnały wymagają weryfikacji w raporcie; nie są dowodem manipulacji ani automatycznym wykluczeniem.",
    }
