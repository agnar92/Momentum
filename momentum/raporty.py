"""Najbliższy raport okresowy spółki (kalendarz raportów, użytkownik, grudzień 2026: „kiedy mam odświeżać dane”).

Data z Yahoo (`earningsTimestampStart` = najbliższy raport; `earningsTimestamp` bywa ostatnim — bierzemy pierwszą datę od dziś), a gdy jej brak lub jest nieaktualna — ustawowy termin „najpóźniej”:
- USA (SEC, duże spółki — „large accelerated filer”): 10-Q 40 dni po kwartale, 10-K 60 dni po roku obrotowym;
- GPW (rozporządzenie MF o informacjach bieżących i okresowych): raport kwartalny 60 dni, półroczny 3 miesiące, roczny 4 miesiące.
Wynik: [data RRRR-MM-DD, status] — status „potw” (data ogłoszona), „szac” (szacunek Yahoo), „termin” (ustawowy termin najpóźniej).
"""
from __future__ import annotations

import calendar
import datetime as dt

DNI_USA = {"q": 40, "y": 60}
MIES_GPW = {"q": 2, "h": 3, "y": 4}   # 60 dni ≈ 2 miesiące; półrocze 3, rok 4 miesiące


def _koniec_miesiaca(r, m):
    return dt.date(r, m, calendar.monthrange(r, m)[1])


def _plus_mies(d, n):
    m = d.month - 1 + n
    return _koniec_miesiaca(d.year + m // 12, m % 12 + 1)


def _data(x):
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except (TypeError, ValueError):
        return None


def termin(koniec, koniec_roku_mies, rynek):
    """Ustawowy termin raportu za okres kończący się `koniec` (rok obrotowy kończy się w miesiącu `koniec_roku_mies`)."""
    od_roku = (koniec.month - koniec_roku_mies) % 12   # 0 = koniec roku obrotowego, 6 = półrocze
    if rynek == "USA":
        return koniec + dt.timedelta(days=DNI_USA["y" if od_roku == 0 else "q"])
    if od_roku == 0:
        return _plus_mies(koniec, MIES_GPW["y"])
    if od_roku == 6:
        return _plus_mies(koniec, MIES_GPW["h"])
    return koniec + dt.timedelta(days=60)


def okresy(hist, dzis=None):
    """Koniec ostatniego kwartału i roku obrotowego z `hist` karty (q, y) — argumenty `nastepny`. Daty z przyszłości (błąd danych) pomijamy."""
    jutro = ((dzis or dt.date.today()) + dt.timedelta(days=1)).isoformat()
    q = [r[0] for r in (hist or {}).get("q") or [] if r and r[0] and str(r[0])[:10] < jutro]
    y = [r[0] for r in (hist or {}).get("y") or [] if r and r[0] and str(r[0])[:10] < jutro]
    return dict(ostatni_okres=max(q + y) if q or y else None, koniec_roku=max(y) if y else None)


def nastepny(yahoo_ts=None, yahoo_szac=None, ostatni_okres=None, koniec_roku=None, rynek="USA", dzis=None):
    """[data, status] najbliższego raportu albo None. `yahoo_ts` = znacznik czasu albo kilka (pierwszy od dziś wygrywa). `ostatni_okres` = koniec ostatniego kwartału w danych (RRRR-MM-DD),
    `koniec_roku` = koniec ostatniego roku obrotowego (miesiąc wyznacza raport roczny)."""
    dzis = dzis or dt.date.today()
    for ts in yahoo_ts if isinstance(yahoo_ts, (list, tuple)) else [yahoo_ts]:
        try:
            d = dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).date() if ts else None
        except (TypeError, ValueError, OverflowError, OSError):
            d = None
        if d and d >= dzis:
            return [d.isoformat(), "szac" if yahoo_szac else "potw"]
    q, y = _data(ostatni_okres), _data(koniec_roku)
    if not q:
        return None
    mies_roku = (y or q).month
    okres = _plus_mies(q, 3)
    for _ in range(8):   # raport, którego jeszcze nie ma w danych: najbliższy termin od dziś (najwyżej 2 lata do przodu)
        t = termin(okres, mies_roku, rynek)
        if t >= dzis:
            return [t.isoformat(), "termin"]
        okres = _plus_mies(okres, 3)
    return None
