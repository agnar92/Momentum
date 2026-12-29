"""Sprawdziany spółki jakościowej z progami z publikacji (użytkownik, grudzień 2026: „trzymaj się tych liczb, nie dobieraj na rozsądek … wolę liczby
z potwierdzonych badań lub obserwacji”). Źródła i zastrzeżenia: PLAN_CO_KUPIC.md, „Progi z literatury”. Nie zmieniać progów bez źródła.

Tylko raporty roczne. Wynik = 6 znaków w kolejności SPRAWDZIANY: „t” tak, „n” nie, „b” brak danych; w wierszu listy USA `ro.t`."""
from __future__ import annotations

from momentum import metoda as M

SPRAWDZIANY = ("roe", "roic", "zysk", "eps", "gotowka", "beneish")
LATA = 10                              # okres badania Fortune i wymóg Grahama
ROE_SREDNIE, ROE_MIN = 0.20, 0.15      # Fortune 1977–1986, za listem Buffetta z 1987 r.: średnio ponad 20 %, żaden rok poniżej 15 %
ROIC_MIN = 0.15                        # Greenwald i Kahn 2005: 15–25 % po podatku = przewaga, 6–8 % = brak
EPS_WZROST = 1 / 3                     # Graham, „Inteligentny inwestor”: zysk na akcję +1/3 w 10 lat, średnie z 3 lat na początku i końcu
BENEISH_MAX = -1.78                    # Beneish 1999


def _sr(x):
    return sum(x) / len(x)


def sprawdziany(karta):
    lata, fin = M.lata_jakosci(karta), M.finansowa(karta)
    if not lata:
        return "b" * len(SPRAWDZIANY)
    ost, x = lata[-LATA:], lata[-1]
    pelne = len(ost) == LATA
    w = dict.fromkeys(SPRAWDZIANY)
    roe = [r["roe"] for r in ost]                    # ujemny kapitał własny (skup akcji) = ROE nie ma sensu → brak danych
    if pelne and None not in roe:
        w["roe"] = _sr(roe) > ROE_SREDNIE and min(roe) >= ROE_MIN
    roic = [r["roic"] for r in ost]
    if pelne and not fin and None not in roic:
        w["roic"] = _sr(roic) >= ROIC_MIN
    ni = [r["ni"] for r in ost if r["ni"] is not None]
    w["zysk"] = False if any(v <= 0 for v in ni) else True if len(ni) == LATA else None      # Graham: zysk w każdym z 10 lat
    eps = [r["ni"] / r["akcje"] if r["ni"] is not None and r["akcje"] and r["akcje"] > 0 else None for r in ost]
    if pelne and None not in eps:
        a, b = _sr(eps[:3]), _sr(eps[-3:])
        w["eps"] = b > 0 and b >= a * (1 + EPS_WZROST)
    if not fin and x["ocf"] is not None and x["ni"] is not None:
        w["gotowka"] = x["ocf"] > 0 and x["ocf"] > x["ni"]                                   # Piotroski 2000: CFO dodatnie i wyższe od zysku
    m = M.beneish(lata[-2], x) if not fin and len(lata) > 1 else None
    if m is not None:
        w["beneish"] = m <= BENEISH_MAX
    return "".join("b" if w[k] is None else "t" if w[k] else "n" for k in SPRAWDZIANY)
