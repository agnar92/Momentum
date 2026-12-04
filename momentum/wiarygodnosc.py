"""Kontrola wiarygodności zysków i ryzyka rachunkowości.

To warstwa diagnostyczna, nie detektor oszustw. Brak sygnałów nie oznacza braku ryzyka.
Nie zastępuje czytania 10-K/20-F ani analizy modelu biznesowego.
"""
from __future__ import annotations


def _num(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if value == value and abs(value) != float("inf") else None


def ocena(m):
    """Zwraca jawne sygnały, poziom przeglądu i pokrycie danych dla metryk jednej spółki.

    Wszystkie progi są heurystykami do przeglądu, nie automatycznym wykluczeniem.
    """
    signals = []
    checked = 0

    def add(code, label, value, severity, explanation):
        nonlocal checked
        checked += 1
        if severity:
            signals.append({
                "code": code,
                "label": label,
                "value": round(value, 4) if isinstance(value, (int, float)) else value,
                "severity": severity,
                "explanation": explanation,
            })

    ni, ocf, assets = (_num(m.get(k)) for k in ("ni_ttm", "ocf_ttm", "aktywa"))
    if ni is not None and ni > 0 and ocf is not None:
        ratio = ocf / ni
        add("cash_conversion", "Przepływy operacyjne / zysk netto", ratio,
            "high" if ratio < 0.30 else "warning" if ratio < 0.70 else None,
            "Zysk netto słabo zamienia się w gotówkę; sprawdź kapitał obrotowy i rozliczenia międzyokresowe.")
    if ni is not None and ocf is not None and assets is not None and assets > 0:
        accruals = (ni - ocf) / assets
        add("accruals_assets", "Rozbieżność zysku i gotówki / aktywa", accruals,
            "high" if accruals > 0.20 else "warning" if accruals > 0.10 else None,
            "Wysoki dodatni poziom może oznaczać, że wynik w większym stopniu opiera się na memoriałach niż gotówce.")
    reported, normalized = _num(m.get("ni_ttm")), _num(m.get("ni_norm"))
    if reported is not None and reported > 0 and normalized is not None:
        gap = (reported - normalized) / reported
        add("reported_vs_normalized", "Udział zysku ponad zysk znormalizowany", gap,
            "high" if gap > 0.40 else "warning" if gap > 0.25 else None,
            "Sprawdź pozycje nieoperacyjne, jednorazowe korzyści podatkowe i zyski ze sprzedaży aktywów.")
    inv, rev = _num(m.get("zapasy_1y")), _num(m.get("rev_1y"))
    if inv is not None and rev is not None and _num(m.get("zapasy_przych")) is not None and m["zapasy_przych"] >= 0.03:
        spread = inv - rev
        add("inventory_vs_sales", "Wzrost zapasów ponad wzrost sprzedaży", spread,
            "high" if spread > 0.30 else "warning" if spread > 0.15 else None,
            "Zapasy rosną szybciej niż sprzedaż; sprawdź rotację, odpisy i ryzyko przestarzałych produktów.")
    sbc = _num(m.get("sbc_przych"))
    if sbc is not None:
        add("stock_compensation", "Wynagrodzenia akcjami / przychody", sbc,
            "high" if sbc > 0.15 else "warning" if sbc > 0.08 else None,
            "SBC jest realnym kosztem ekonomicznym dla akcjonariuszy; oceń rozwodnienie i skup akcji.")
    fcf_rate = _num(m.get("fcf_positive_rate5"))
    if fcf_rate is not None:
        add("fcf_consistency", "Udział lat z dodatnim FCF (ostatnie 5 lat)", fcf_rate,
            "high" if fcf_rate < 0.40 else "warning" if fcf_rate < 0.60 else None,
            "Niska powtarzalność wolnych przepływów wymaga wyjaśnienia cyklu inwestycyjnego i kapitału obrotowego.")
    debt_assets = _num(m.get("debt_assets"))
    if debt_assets is not None:
        add("debt_to_assets", "Dług / aktywa", debt_assets,
            "high" if debt_assets > 0.80 else "warning" if debt_assets > 0.60 else None,
            "Wysoka dźwignia ogranicza odporność na spadek popytu i marż.")
    gm_trend = _num(m.get("gross_margin_trend5"))
    if gm_trend is not None:
        add("gross_margin_trend", "Trend marży brutto (5 lat)", gm_trend,
            "warning" if gm_trend < -0.02 else None,
            "Trwała kompresja marży może wskazywać na presję cenową, koszty lub słabnącą przewagę produktu.")

    high = sum(s["severity"] == "high" for s in signals)
    warning = sum(s["severity"] == "warning" for s in signals)
    if checked < 3:
        status = "insufficient_data"
    elif high:
        status = "needs_review"
    elif warning:
        status = "monitor"
    else:
        status = "no_material_red_flags"

    return {
        "status": status,
        "high": high,
        "warning": warning,
        "checked": checked,
        "coverage": round(checked / 8, 3),
        "signals": signals,
        "disclaimer": "Sygnały wymagają weryfikacji w raporcie; nie są dowodem manipulacji ani automatycznym wykluczeniem.",
    }
