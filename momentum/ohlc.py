"""Notowania OHLC (otwarcie / maksimum / minimum / zamknięcie) do pełnej analizy Ichimoku (strona ichimoku.html).

Karty spółek mają tylko tygodniowe zamknięcia z 5 lat — za mało na Ichimoku miesięczne (Senkou B = 52 miesiące) i bez maksimów / minimów
potrzebnych do fal i zasięgów cenowych. Ten moduł pobiera z yfinance świece tygodniowe od `OD_TYG` i miesięczne od `OD_MIES` dla wszystkich
spółek z lista.json (USA) i gpw.json (GPW, symbol `<T>.WA`) i zapisuje je osobno: docs/data/ichimoku/<T>.json, docs/data/gpw/ichimoku/<T>.json.

Ceny NIE są korygowane o dywidendy (auto_adjust=False; yfinance koryguje je tylko o splity) — poziomy z Ichimoku i zasięgi cenowe mają
odpowiadać kursom z wykresu notowań. Stała data początkowa sprawia, że co tydzień do pliku dochodzi tylko nowa świeca (mały przyrost w git).
Uruchomienie: python -m momentum.ohlc docs/data  (dane.yml po spolki.py i gpw.py).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys

OD_TYG = "2018-01-01"     # świece tygodniowe: ~9 lat (pokazane do 6, reszta na Senkou B i fale)
OD_MIES = "2005-01-01"    # świece miesięczne: ~22 lata
PACZKA = 80
MIN_UDANYCH = 0.7         # mniej spółek z notowaniami = nic nie zapisujemy (zostają stare pliki)


def zaokr(v):
    """4 cyfry znaczące — 0,05 % dokładności wystarcza do linii Ichimoku i zasięgów, a pliki są ~2× mniejsze."""
    if v is None or not math.isfinite(v) or v <= 0:
        return None
    n = max(0, 3 - math.floor(math.log10(v)))
    r = round(v, n)
    return int(r) if n == 0 else r


def koduj(wiersze):
    """[(data 'RRRR-MM-DD', o, h, l, c)] → {d0, d: dni od d0, o, h, l, c}; wiersze bez zamknięcia pomijane, brak o / h / l = zamknięcie."""
    w = [r for r in wiersze if zaokr(r[4]) is not None]
    if not w:
        return None
    d0 = dt.date.fromisoformat(w[0][0])
    out = dict(d0=w[0][0], d=[], o=[], h=[], l=[], c=[])
    for d, o, h, lo, c in w:
        c = zaokr(c)
        o, h, lo = zaokr(o) or c, zaokr(h) or c, zaokr(lo) or c
        out["d"].append((dt.date.fromisoformat(d) - d0).days)
        out["o"].append(o)
        out["h"].append(max(h, o, c))
        out["l"].append(min(lo, o, c))
        out["c"].append(c)
    return out


def dekoduj(s):
    """Odwrotność `koduj` → [(data, o, h, l, c)]."""
    if not s:
        return []
    d0 = dt.date.fromisoformat(s["d0"])
    return [((d0 + dt.timedelta(days=k)).isoformat(), o, h, lo, c) for k, o, h, lo, c in zip(s["d"], s["o"], s["h"], s["l"], s["c"])]


def _z_ramki(df, sym):
    """Ramka yfinance (group_by='ticker') → wiersze jednej spółki."""
    try:
        r = df[sym] if sym in df.columns.get_level_values(0) else None
    except (AttributeError, KeyError):
        r = None
    if r is None:
        return []
    out = []
    for idx, x in r.iterrows():
        c = x.get("Close")
        if c is None or not math.isfinite(c):
            continue
        g = lambda k: x.get(k) if x.get(k) is not None and math.isfinite(x.get(k)) else None  # noqa: E731
        out.append((idx.date().isoformat(), g("Open"), g("High"), g("Low"), float(c)))
    return out


def pobierz(symbole, interwal, od, log=print):
    """{ticker: symbol yfinance} → {ticker: [(data, o, h, l, c)]}; paczki po `PACZKA`, nieudane paczki pomijane."""
    import yfinance as yf
    tick = list(symbole.items())
    wynik = {}
    for i in range(0, len(tick), PACZKA):
        part = tick[i:i + PACZKA]
        try:
            df = yf.download([s for _, s in part], start=od, interval=interwal, auto_adjust=False, progress=False,
                             group_by="ticker", threads=True)
        except Exception as e:  # noqa: BLE001 — sieć / Yahoo: pomijamy paczkę
            log(f"  OHLC {interwal}: paczka {i // PACZKA + 1} nieudana ({e})")
            continue
        for t, s in part:
            w = _z_ramki(df, s)
            if w:
                wynik[t] = w
        log(f"  OHLC {interwal}: {min(i + PACZKA, len(tick))} z {len(tick)}")
    return wynik


def zapisz_rynek(tickery, katalog, symbol, log=print, dzis=None):
    """Pobiera i zapisuje pliki jednego rynku; usuwa pliki spółek, których nie ma już na liście. Zwraca liczbę zapisanych."""
    sym = {t: symbol(t) for t in tickery}
    tyg = pobierz(sym, "1wk", OD_TYG, log)
    mies = pobierz(sym, "1mo", OD_MIES, log)
    ok = [t for t in tickery if t in tyg or t in mies]
    if len(ok) < MIN_UDANYCH * len(tickery):
        log(f"  OHLC: tylko {len(ok)} z {len(tickery)} spółek z notowaniami — nic nie zapisuję")
        return 0
    os.makedirs(katalog, exist_ok=True)
    dzis = dzis or dt.date.today().isoformat()
    for t in ok:
        doc = dict(t=t, zrodlo="yfinance", pobrano=dzis, w=koduj(tyg.get(t, [])), m=koduj(mies.get(t, [])))
        with open(os.path.join(katalog, f"{t}.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    zostaw = {f"{t}.json" for t in tickery}
    for p in os.listdir(katalog):
        if p.endswith(".json") and p not in zostaw:
            os.remove(os.path.join(katalog, p))
    return len(ok)


def _tickery(sciezka):
    with open(sciezka, encoding="utf-8") as f:
        d = json.load(f)
    return [r["t"] for r in d.get("rows", d if isinstance(d, list) else []) if r.get("t")]


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    out = argv[0] if argv else "docs/data"
    for plik, kat, symbol in [("lista.json", "ichimoku", lambda t: t), ("gpw.json", os.path.join("gpw", "ichimoku"), lambda t: f"{t}.WA")]:
        p = os.path.join(out, plik)
        if not os.path.exists(p):
            continue
        t = _tickery(p)
        n = zapisz_rynek(t, os.path.join(out, kat), symbol)
        print(f"OHLC {plik}: zapisano {n} z {len(t)} spółek")


if __name__ == "__main__":
    main()
