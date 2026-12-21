"""Strategia CEM5 (użytkownik, grudzień 2026) — dane miesięczne dla strony Momentum: docs/data/cem5.json.

Reguły liczy przeglądarka (docs/js/cem5.js); tu tylko:
- uniwersum: 100 największych spółek USA wg kapitalizacji z lista.json, bez sektorów Financial, Basic Materials, Energy,
  Utilities i Real Estate, tylko spółki składające 10-K w SEC; ustalane raz w roku (pierwsze odświeżenie w styczniu),
  lista obowiązuje cały rok; z kilku klas akcji tej samej spółki zostaje największa;
- miesięczne zamknięcia skorygowane o dywidendy i splity (yfinance, interwał 1 mies.) dla uniwersum i SPY, tylko pełne miesiące.

python -m momentum.cem5 [docs/data]   — tylko ten plik, bez pobierania reszty danych.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time

import requests

PLIK = "cem5.json"
ROZMIAR = 100
BEZ_SEKTOROW = {"Financial", "Financial Services", "Basic Materials", "Energy", "Utilities", "Real Estate"}
LAT_CEN = 8          # historia do symulacji portfela modelowego (wskaźniki potrzebują 12 miesięcy)
SPY = "SPY"
UA = {"User-Agent": os.environ.get("SEC_UA") or "Fundamenta research bot admin@example.com"}


def _sec(url, proby=4):
    for i in range(proby):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 404:
                return None
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(2 ** i)
    return None


def sklada_10k(cik):
    """True, gdy spółka złożyła 10-K wśród ostatnich zgłoszeń w SEC (20-F / 40-F = spółka zagraniczna → False); None = brak odpowiedzi."""
    d = _sec(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    if not d:
        return None
    formy = ((d.get("filings") or {}).get("recent") or {}).get("form") or []
    return any(f in ("10-K", "10-K/A") for f in formy)


def wybierz(rows, czy_10k, n=ROZMIAR):
    """Wiersze lista.json → n tickerów: malejąco po kapitalizacji, bez wykluczonych sektorów, tylko 10-K, jedna klasa akcji na spółkę.
    `czy_10k(t)` → True / False / None (None = nie wiadomo → pomijamy)."""
    out, byly = [], set()
    for r in sorted(rows, key=lambda r: -(r.get("mc") or 0)):
        if len(out) >= n:
            break
        if not r.get("mc") or r.get("s") in BEZ_SEKTOROW or r.get("n") in byly:
            continue
        if czy_10k(r["t"]) is not True:
            continue
        out.append(r["t"])
        byly.add(r.get("n"))
    return out


def pelne_miesiace(miesiace, dzis=None):
    """Etykiety „RRRR-MM” bez bieżącego, niezakończonego miesiąca (w weekend po ostatniej sesji miesiąc jest już pełny)."""
    dzis = dzis or dt.date.today()
    teraz = dzis.strftime("%Y-%m")
    if dzis.weekday() >= 5:
        d, sesja = dzis + dt.timedelta(days=1), False
        while d.month == dzis.month:
            sesja = sesja or d.weekday() < 5
            d += dt.timedelta(days=1)
        if not sesja:
            teraz = None
    return [m for m in miesiace if m != teraz and (teraz is None or m < teraz)]


def ceny_miesieczne(tickery, lat=LAT_CEN):
    """yfinance: miesięczne zamknięcia skorygowane → (miesiące, {T: [cena | None]})."""
    import yfinance as yf
    h = yf.download(list(tickery), period=f"{lat}y", interval="1mo", auto_adjust=True, progress=False, threads=True)
    c = h["Close"] if "Close" in h else h
    miesiace = [d.strftime("%Y-%m") for d in c.index]
    out = {}
    for t in tickery:
        if t in c:
            out[t] = [None if v != v else round(float(v), 4) for v in c[t].tolist()]
    return miesiace, out


def zbuduj(dane, log=print, dzis=None):
    dzis = dzis or dt.date.today()
    p = os.path.join(dane, PLIK)
    stary = json.load(open(p)) if os.path.exists(p) else {}
    uni = stary.get("uniwersum") or {}
    if uni.get("rok") != dzis.year or not uni.get("t"):
        rows = json.load(open(os.path.join(dane, "lista.json")))["rows"]
        mapa = {v["ticker"].upper().replace(".", "-"): int(v["cik_str"]) for v in (_sec("https://www.sec.gov/files/company_tickers.json") or {}).values()}
        if not mapa:
            log("CEM5: brak listy SEC — zostaje poprzednie uniwersum.")
        else:
            pamiec = {}

            def czy(t):
                if t not in pamiec:
                    pamiec[t] = sklada_10k(mapa[t]) if t in mapa else False
                    time.sleep(0.12)
                return pamiec[t]
            t = wybierz(rows, czy)
            if len(t) >= ROZMIAR * 0.9:
                uni = dict(rok=dzis.year, ustalono=dzis.isoformat(), t=t, nazwy={r["t"]: r.get("n") for r in rows if r["t"] in t},
                           sektory={r["t"]: r.get("s") for r in rows if r["t"] in t},
                           pominiete_bez_10k=sorted(k for k, v in pamiec.items() if v is False))
                log(f"CEM5: uniwersum {dzis.year} — {len(t)} spółek.")
            else:
                log(f"CEM5: za mało spółek ({len(t)}) — zostaje poprzednie uniwersum.")
    if not uni.get("t"):
        log("CEM5: brak uniwersum — nic nie zapisuję.")
        return 1
    miesiace, ceny = ceny_miesieczne(uni["t"] + [SPY])
    pelne = pelne_miesiace(miesiace, dzis)
    k = len(pelne)
    if k < 13 or SPY not in ceny:
        log("CEM5: za mało danych cenowych — nic nie zapisuję.")
        return 1
    out = dict(generated_at=dzis.isoformat(), miesiace=pelne, spy=ceny.pop(SPY)[:k], ceny={t: v[:k] for t, v in ceny.items()}, uniwersum=uni)
    with open(p, "w") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    log(f"CEM5: zapisano {len(out['ceny'])} spółek, miesiące {pelne[0]} – {pelne[-1]}.")
    return 0


if __name__ == "__main__":
    sys.exit(zbuduj(sys.argv[1] if len(sys.argv) > 1 else os.path.join("docs", "data")))
