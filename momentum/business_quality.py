"""Warstwa analizy jakości biznesu oparta wyłącznie na obserwowalnych danych SEC.

Nie tworzy punktacji. Oddziela wskaźniki historyczne od interpretacji i jawnie
oznacza obszary, których nie da się potwierdzić samymi danymi liczbowymi.
"""
from __future__ import annotations
import math
from datetime import date


def _num(value):
    return value if isinstance(value, (int, float)) and math.isfinite(value) else None


def _metric(code, label, value, unit="%", note="", limitation="", series=None, series_unit=None):
    return {
        "code": code, "label": label,
        "value": round(value, 6) if _num(value) is not None else None,
        "unit": unit, "series_unit": series_unit or unit, "note": note, "limitation": limitation,
        "series": [{"date": d, "value": round(v, 6)} for d, v in (series or []) if _num(v) is not None],
    }


def _cagr(series, years=3):
    values = [(d, _num(v)) for d, v in series if _num(v) is not None]
    if len(values) < years + 1:
        return None
    start, end = values[-years - 1], values[-1]
    if start[1] <= 0 or end[1] <= 0:
        return None
    try:
        days = (date.fromisoformat(end[0]) - date.fromisoformat(start[0])).days
    except (TypeError, ValueError):
        return None
    if not 330 * years <= days <= 430 * years:
        return None
    return (end[1] / start[1]) ** (1 / years) - 1


def _avg(values, minimum=3):
    values = [v for v in values if _num(v) is not None]
    return sum(values) / len(values) if len(values) >= minimum else None


def _pillar(code, title, summary, metrics, evidence, unknowns):
    available = sum(m["value"] is not None for m in metrics)
    return {
        "id": code, "title": title, "summary": summary, "metrics": metrics,
        "evidence": evidence, "unknowns": unknowns, "available": available,
        "expected": len(metrics),
        "coverage": round(available / len(metrics), 3) if metrics else 0,
    }


def dodaj_benchmarki(rows, minimum=5):
    """Dodaje mediany peer-group do metryk Business Quality; bez imputowania braków.

    Najpierw porównuje z innymi spółkami z tej samej branży (industry), a jeśli
    jest ich mniej niż minimum, przechodzi na sektor (sector). Spółka nie jest
    porównywana sama ze sobą.
    """
    def metric_map(row):
        report = (row.get("m") or {}).get("business_quality") or {}
        return {
            metric["code"]: metric
            for pillar in report.get("pillars", [])
            for metric in pillar.get("metrics", [])
        }

    maps = [metric_map(row) for row in rows]
    for index, row in enumerate(rows):
        own = maps[index]
        for code, metric in own.items():
            if metric.get("unit") not in {"%", "×", "pp/rok"}:
                metric.pop("benchmark", None)
                continue
            peers = [
                (other, other_map[code]["value"])
                for other_index, (other, other_map) in enumerate(zip(rows, maps))
                if other_index != index and code in other_map and _num(other_map[code].get("value")) is not None
            ]
            industry = row.get("industry")
            sector = row.get("sector")
            industry_values = [value for other, value in peers if industry and other.get("industry") == industry]
            sector_values = [value for other, value in peers if sector and other.get("sector") == sector]
            if len(industry_values) >= minimum:
                values, level = industry_values, "industry"
            elif len(sector_values) >= minimum:
                values, level = sector_values, "sector"
            else:
                metric.pop("benchmark", None)
                continue
            ordered = sorted(values)
            middle = len(ordered) // 2
            median = ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2
            metric["benchmark"] = {"value": round(median, 6), "n": len(values), "level": level}
    return rows


def ocena(m, hist):
    """Sześć filarów z historii rocznej zapisanej przez momentum.ocena.metryki.

Indeksy: 0 data, 1 revenue, 2 NI, 3 FCF, 4 SBC, 5 operating income,
6 buybacks, 7 dividends, 8 shares, 9 diluted shares, 10 acquisition cash spend,
11 gross margin ratio. Przychody na akcję liczymy z revenue / diluted shares.
"""
    rows = [r for r in ((hist or {}).get("y") or []) if isinstance(r, list) and len(r) >= 6]
    revenue = [(r[0], _num(r[1])) for r in rows]
    sales_ps = [
        (r[0], r[1] / shares if _num(r[1]) is not None and _num(shares) is not None and shares > 0 else None)
        for r in rows
        for shares in [r[9] if len(r) > 9 and _num(r[9]) is not None and r[9] > 0 else (r[8] if len(r) > 8 else None)]
    ]
    acquisition_ratio = [
        (r[0], r[10] / r[1] if len(r) > 10 and _num(r[10]) is not None and _num(r[1]) is not None and r[1] > 0 else None)
        for r in rows
    ]
    gross_margin_series = [(r[0], _num(r[11]) if len(r) > 11 else None) for r in rows]
    fcf_margin = [(r[0], r[3] / r[1] if _num(r[3]) is not None and _num(r[1]) not in (None, 0) else None) for r in rows]
    op_margin = [(r[0], r[5] / r[1] if _num(r[5]) is not None and _num(r[1]) not in (None, 0) else None) for r in rows]
    sbc_margin = [(r[0], r[4] / r[1] if len(r) > 4 and _num(r[4]) is not None and _num(r[1]) not in (None, 0) else None) for r in rows]
    rev_growth, sales_growth = _cagr(revenue), _cagr(sales_ps)
    gm, gm_trend = _num(m.get("gross_margin_5y")), _num(m.get("gross_margin_trend5"))
    op5, fcfroic = _num(m.get("oper_margin_5y")), _num(m.get("fcf_roic_5y"))
    conv, positive_years = _num(m.get("fcf_conversion_5y")), _num(m.get("fcf_positive_years5"))

    demand = _pillar("demand", "Popyt i wzrost",
        "Czy sprzedaż rośnie i czy wzrost przypada również na jedną rozwodnioną akcję.",
        [_metric("revenue_cagr3", "Przychody · CAGR 3 lata", rev_growth, note="Tempo wzrostu całkowitej sprzedaży."),
         _metric("sales_ps_cagr3", "Przychody na rozwodnioną akcję · CAGR 3 lata", sales_growth, note="CAGR liczone z przychodów / średniej rozwodnionej liczby akcji.", series=sales_ps[-8:], series_unit="USD/akcję"),
         _metric("acquisition_spend_ratio_3y", "Nakłady na przejęcia / przychody · średnia 3 lata", _avg([v for _, v in acquisition_ratio[-3:]]), note="Przepływ gotówki na przejęcia względem sprzedaży; nie jest to kwota przychodów przejętych firm.", series=acquisition_ratio[-8:])],
        ["Wzrost przychodów na akcję jest bardziej miarodajny dla akcjonariusza niż sam wzrost całej firmy."] if sales_growth is not None else [],
        ["Wzrost organiczny nie jest oddzielony od przejęć, zmian FX oraz ceny i wolumenu.",
         "Brak ujednoliconych danych o retencji, churn, backlog, wolumenach i udziałach rynkowych."])

    economics = _pillar("economics", "Ekonomia biznesu",
        "Czy firma zachowuje coraz większą część sprzedaży jako zysk brutto i operacyjny.",
        [_metric("gross_margin_5y", "Średnia marża brutto · 5 lat", gm, note="Średnia z dostępnych lat.", series=gross_margin_series[-8:]),
         _metric("gross_margin_trend5", "Trend marży brutto", gm_trend, "pp/rok", note="Nachylenie trendu; wartość dodatnia oznacza poprawę."),
         _metric("oper_margin_5y", "Średnia marża operacyjna · 5 lat", op5, note="Średnia z dostępnych obserwacji rocznych.", series=op_margin[-8:])],
        ["Rosnąca lub stabilna marża przy wzroście skali może wskazywać na korzystną ekonomikę produktu."],
        ["Marża brutto może być niedostępna lub nieporównywalna przy zmianach klasyfikacji kosztów."])

    cash = _pillar("cash", "Gotówka i jakość zysków",
        "Czy zysk księgowy przekłada się na gotówkę i czy firma regularnie generuje FCF.",
        [_metric("fcf_margin_5y", "Średnia marża FCF · 5 lat", _num(m.get("fcf_margin_5y")), note="FCF = CFO − nakłady inwestycyjne.", series=fcf_margin[-8:]),
         _metric("fcf_conversion_5y", "FCF / zysk netto · mediana 5 lat", conv, "×", note="Lata z dodatnim, istotnym zyskiem."),
         _metric("fcf_positive_years5", "Lata z dodatnim FCF · ostatnie 5 lat", positive_years, "lata", note="Wymagane co najmniej 3 obserwacje.")],
        ["Powtarzalny dodatni FCF zwiększa elastyczność finansową i możliwości alokacji kapitału."] if positive_years is not None and positive_years >= 3 else [],
        ["FCF może być zmienny przez cykl inwestycyjny i kapitał obrotowy; pojedynczy rok nie przesądza o jakości."])

    moat = _pillar("moat", "Przewaga konkurencyjna",
        "Wskaźniki mogą wskazać trwałe efekty ekonomiczne, ale same nie dowodzą istnienia moat.",
        [_metric("fcf_roic_5y", "FCF / kapitał zaangażowany · średnia 5 lat", fcfroic, note="Przybliżenie zwrotu gotówkowego z kapitału."),
         _metric("gross_margin_trend5_moat", "Trend marży brutto", gm_trend, "pp/rok", note="Poszlaka, nie bezpośredni pomiar moat.")],
        ["Wysoki i trwały zwrot z kapitału może być zgodny z istnieniem przewagi."] if fcfroic is not None and fcfroic > 0.15 else [],
        ["Brak danych o kosztach zmiany dostawcy, efektach sieciowych, sile marki, patentach i udziałach rynkowych.",
         "Wysokie marże i ROIC nie dowodzą same w sobie trwałej przewagi."])

    share_counts = [(r[0], _num(r[9]) if len(r) > 9 else (_num(r[8]) if len(r) > 8 else None)) for r in rows]
    share_cagr = _cagr(share_counts)
    sbc5 = _avg([v for _, v in sbc_margin[-5:]])
    buybacks = [(r[0], _num(r[6]) if len(r) > 6 else None) for r in rows]
    dividends = [(r[0], _num(r[7]) if len(r) > 7 else None) for r in rows]
    management = _pillar("management", "Zarządzanie i alokacja kapitału",
        "Rozwodnienie, wynagrodzenia akcjami oraz zwroty gotówki dla akcjonariuszy.",
        [_metric("diluted_shares_cagr3", "Zmiana liczby rozwodnionych akcji · CAGR 3 lata", share_cagr, note="Dodatnia wartość oznacza rozwodnienie."),
         _metric("sbc_margin_5y", "SBC / przychody · średnia 5 lat", sbc5, note="SBC jest kosztem ekonomicznym dla akcjonariuszy."),
         _metric("buybacks_latest", "Skup akcji · ostatni rok", buybacks[-1][1] if buybacks else None, "USD", note="Nie ocenia ceny skupu."),
         _metric("dividends_latest", "Dywidendy · ostatni rok", dividends[-1][1] if dividends else None, "USD")],
        ["Pokazujemy rozwodnienie i wypłaty, aby odróżnić wzrost firmy od wzrostu wartości na akcję."],
        ["Nie oceniamy automatycznie jakości przejęć, zwrotu z reinwestycji ani ceny skupu.",
         "Wydatki na skup i dywidendy nie są automatycznie pozytywne."])

    years = sum(v is not None for _, v in revenue) if rows else None
    if rows:
        try:
            cutoff = (date.fromisoformat(rows[-1][0]).replace(year=date.fromisoformat(rows[-1][0]).year - 5)).isoformat()
            recent_rows = [r for r in rows if r[0] >= cutoff]
        except (TypeError, ValueError):
            recent_rows = rows[-5:]
    else:
        recent_rows = []
    fcf_values = [_num(r[3]) for r in recent_rows if len(r) > 3 and _num(r[3]) is not None]
    negative_fcf = sum(v < 0 for v in fcf_values) if len(fcf_values) >= 3 else None
    adjacent = list(zip(recent_rows, recent_rows[1:]))
    comparable_pairs = []
    for a, b in adjacent:
        try:
            gap = (date.fromisoformat(b[0]) - date.fromisoformat(a[0])).days
        except (TypeError, ValueError):
            continue
        if 330 <= gap <= 430 and _num(a[1]) is not None and _num(b[1]) is not None:
            comparable_pairs.append((a[1], b[1]))
    rev_drops = sum(b < a for a, b in comparable_pairs) if len(comparable_pairs) >= 2 else None
    durability = _pillar("durability", "Trwałość i odporność",
        "Długość historii, powtarzalność gotówki i stabilność sprzedaży.",
        [_metric("annual_observations", "Lata historii przychodów", years, "lat"),
         _metric("negative_fcf_years5", "Lata z ujemnym FCF · ostatnie 5 lat", negative_fcf, "lata"),
         _metric("revenue_declines5", "Spadki przychodów r/r · ostatnie 5 lat", rev_drops, "lata")],
        ["Długa historia raportowania ułatwia ocenę zachowania firmy w różnych warunkach."] if years is not None and years >= 5 else [],
        ["Nie mierzymy jeszcze odporności operacyjnej w recesji na podstawie przychodów i marż.",
         "Pięć lat danych nie wystarcza do potwierdzenia trwałości przewagi na 10 lat."])

    pillars = [demand, economics, cash, moat, management, durability]
    available, expected = sum(p["available"] for p in pillars), sum(p["expected"] for p in pillars)
    return {"version": 1, "status": "partial" if available < expected else "data_available",
            "available": available, "expected": expected,
            "coverage": round(available / expected, 3) if expected else 0,
            "pillars": pillars,
            "disclaimer": "Panel dowodów i luk w danych, nie scoring ani rekomendacja. Część wniosków wymaga lektury 10-K/20-F i porównania z konkurencją."}
