"""Notowania OHLC (otwarcie / maksimum / minimum / zamknięcie) do pełnej analizy Ichimoku (strona ichimoku.html).

Karty spółek mają tylko tygodniowe zamknięcia z 5 lat — za mało na Ichimoku miesięczne (Senkou B = 52 miesiące) i bez maksimów / minimów
potrzebnych do fal i zasięgów cenowych. Ten moduł pobiera z yfinance świece tygodniowe od `OD_TYG` i miesięczne od `OD_MIES` dla wszystkich
spółek z lista.json (USA) i gpw.json (GPW, symbol `<T>.WA`), a także dzienne od 1 stycznia poprzedniego roku (`dz`), i zapisuje je osobno: docs/data/ichimoku/<T>.json, docs/data/gpw/ichimoku/<T>.json.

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
# świece dzienne (wejście i stop z dziennego, cel z tygodniowego — użytkownik, grudzień 2026: „tygodniowy i dzienny … 10RR do zasięgu
# tygodniowego”): od 1 stycznia poprzedniego roku, 12–24 miesiące; stała data przez cały rok = co tydzień dochodzą tylko nowe świece


def od_dzien(dzis):
    return f"{int(dzis[:4]) - 1}-01-01"
PACZKA = 80
MIN_UDANYCH = 0.7         # mniej spółek z notowaniami = nic nie zapisujemy (zostają stare pliki)
BLAD_SWIECY = 2.5         # świeca / knot tyle razy dalej od sąsiadów = błąd danych Yahoo (nasz próg)
ZGODNI_SASIEDZI = 1.35    # sąsiednie zamknięcia zgodne w tej granicy = wyskok jednej świecy to błąd, nie ruch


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


def bez_bledow(wiersze):
    """Usuwa oczywiste błędy Yahoo, które psują linie Ichimoku na 26–52 okresy i fale (audyt, grudzień 2026):
    - pojedyncza świeca z zamknięciem ≥ 2,5× od obu sąsiadów, gdy sąsiedzi są zgodni (±35 %) — np. DFTX 0,72 → 0,015 → 0,72; świeca usunięta;
    - knot ≥ 2,5× poza korpusem świecy i ≥ 2,5× poza knotami obu sąsiadów — np. EW 2018 maksimum 163 przy kursie 52; knot przycięty do korpusu.
    Prawdziwe krachy (marzec 2020) zostają: wtedy sąsiednie świece też mają niskie minima albo zamknięcia się nie zgadzają."""
    w = [list(r) for r in wiersze]
    usun = set()
    for i in range(1, len(w) - 1):
        a, c, b = w[i - 1][4], w[i][4], w[i + 1][4]
        if not (a and b and c) or max(a, b) / min(a, b) > ZGODNI_SASIEDZI:
            continue
        sr, lo, h = math.sqrt(a * b), w[i][3] or c, w[i][2] or c
        # prawdziwy wyskok (GME, styczeń 2021) handlowano od poprzedniego poziomu: zakres świecy sięga poprzedniego zamknięcia
        if (c / sr >= BLAD_SWIECY and lo > a * ZGODNI_SASIEDZI) or (sr / c >= BLAD_SWIECY and h < a / ZGODNI_SASIEDZI):
            usun.add(i)
    w = [r for i, r in enumerate(w) if i not in usun]
    for i, r in enumerate(w):
        # błędne otwarcie (≥ 2,5× od poprzedniego i własnego zamknięcia) → poprzednie zamknięcie
        if i and r[1] and w[i - 1][4] and r[4]:
            o, pc = r[1], w[i - 1][4]
            if min(o / pc, o / r[4]) >= BLAD_SWIECY or min(pc / o, r[4] / o) >= BLAD_SWIECY:
                r[1] = pc
                r[2], r[3] = max(x for x in (pc, r[4], r[2] if r[2] != o else None) if x), min(x for x in (pc, r[4], r[3] if r[3] != o else None) if x)
        d, o, h, lo, c = r
        korpus_g, korpus_d = max(o or c, c), min(o or c, c)
        sas = [w[j] for j in (i - 1, i + 1) if 0 <= j < len(w)]
        if h and h >= BLAD_SWIECY * korpus_g and all((x[2] or x[4]) * BLAD_SWIECY <= h for x in sas) and sas:
            r[2] = korpus_g
        if lo and lo * BLAD_SWIECY <= korpus_d and all(lo * BLAD_SWIECY <= (x[3] or x[4]) for x in sas) and sas:
            r[3] = korpus_d
    return [tuple(r) for r in w]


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
    dzis = dzis or dt.date.today().isoformat()
    dzien = pobierz(sym, "1d", od_dzien(dzis), log)
    ok = [t for t in tickery if t in tyg or t in mies]
    if len(ok) < MIN_UDANYCH * len(tickery):
        log(f"  OHLC: tylko {len(ok)} z {len(tickery)} spółek z notowaniami — nic nie zapisuję")
        return 0
    os.makedirs(katalog, exist_ok=True)
    for t in ok:
        doc = dict(t=t, zrodlo="yfinance", pobrano=dzis, w=koduj(bez_bledow(tyg.get(t, []))), m=koduj(bez_bledow(mies.get(t, []))),
                   dz=koduj(bez_bledow(dzien.get(t, []))))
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
