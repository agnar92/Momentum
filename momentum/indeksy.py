"""Tygodniowe notowania indeksów do porównania trendu kursu spółki z rynkiem (s. 222–223: spadek razem z rynkiem
to okazja, spadek przy rosnącym rynku — ostrożność). Użytkownik, grudzień 2026: „z indeksami powinieneś to porównywać”;
GPW — indeks spółki (WIG20 / mWIG40 / sWIG80), USA — S&P 500.

yfinance nie ma historii polskich indeksów (tylko ostatni dzień), stooq blokuje automaty — dlatego GPW z ETF-ów Beta
na indeksy z dochodem (WIG20TR / mWIG40TR / sWIG80TR), USA z SPY. Wszystkie z dywidendami, tak jak ceny spółek
(yfinance auto_adjust), więc porównanie jest uczciwe.

    python -m momentum.indeksy docs/data
"""
import json
import os
import sys

INDEKSY = {
    "S&P 500": ("SPY", "S&P 500 (ETF SPY, z dywidendami)"),
    "WIG20": ("ETFBW20TR.WA", "WIG20TR (ETF Beta, z dywidendami)"),
    "mWIG40": ("ETFBM40TR.WA", "mWIG40TR (ETF Beta, z dywidendami)"),
    "sWIG80": ("ETFBS80TR.WA", "sWIG80TR (ETF Beta, z dywidendami)"),
}


def pobierz(katalog, log=print):
    """Zapisuje <katalog>/indeksy.json: {nazwa: {ticker, opis, d: [daty], c: [kursy]}}; indeks bez danych zostaje ze starego pliku."""
    import yfinance as yf
    plik = os.path.join(katalog, "indeksy.json")
    stare = {}
    if os.path.exists(plik):
        with open(plik) as fh:
            stare = json.load(fh)
    out = {}
    for nazwa, (ticker, opis) in INDEKSY.items():
        try:
            h = yf.Ticker(ticker).history(period="5y", interval="1wk", auto_adjust=True)
            h = h[h["Close"].notna()]
            if len(h) < 60:
                raise ValueError(f"tylko {len(h)} notowań")
            out[nazwa] = dict(ticker=ticker, opis=opis, d=[x.strftime("%Y-%m-%d") for x in h.index],
                              c=[round(float(x), 4) for x in h["Close"]])
        except Exception as e:  # noqa: BLE001 — brak indeksu nie może zatrzymać danych spółek
            log(f"indeksy: {nazwa} ({ticker}) — {e}; zostają poprzednie dane")
            if nazwa in stare:
                out[nazwa] = stare[nazwa]
    with open(plik, "w") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    log(f"indeksy: zapisano {len(out)} ({', '.join(out)})")
    return out


def wczytaj(katalog):
    plik = os.path.join(katalog, "indeksy.json")
    if not os.path.exists(plik):
        return {}
    with open(plik) as fh:
        return json.load(fh)


if __name__ == "__main__":
    pobierz(sys.argv[1] if len(sys.argv) > 1 else "docs/data")
