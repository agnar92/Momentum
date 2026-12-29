"""Dane strony Fundamenta: wszystkie spółki z giełd USA o kapitalizacji ≥ 2 mld USD (lista Nasdaq) + raporty SEC + ceny tygodniowe
i profil (sektor, prognozowane C/Z) z yfinance -> docs/data/lista.json i docs/data/spolki/<TICKER>.json.

Uruchamiany co tydzień przez workflow „Dane spółek” (i ręcznie). Bez Finviz (grudzień 2026: blokuje serwery; użytkownik: „zrezygnujemy
z Finviz … prognozę będę sam wpisywał lub użyję prompta”): lista Nasdaq (zapas: ostatnie karty), CIK z listy SEC, companyfacts każdej
spółki (4 wątki), ceny tygodniowe 5 lat, wskaźniki (momentum/ocena.py), metoda (momentum/metoda.py)."""
import argparse
import datetime as dt
import json
import os
import re
import sys
import threading
import time

import requests

from momentum import fundamenty, indeksy, metoda, ocena, raporty

OUT = os.path.join("docs", "data")
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
UA = {"User-Agent": os.environ.get("SEC_UA") or "Fundamenta research bot admin@example.com"}
MIN_MCAP_M = 2_000  # USA od mid cap: minimum 2 mld USD kapitalizacji (użytkownik, grudzień 2026)


def sec_get(url, tries=5):
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=90)
            if r.status_code == 404:
                return None
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(2 ** i)
    return None


def cik_mapa():
    return {v["ticker"].upper().replace(".", "-"): int(v["cik_str"]) for v in (sec_get("https://www.sec.gov/files/company_tickers.json") or {}).values()}










def z_poprzednikiem(facts, cik, t, log=print):
    """Nowy CIK po reorganizacji w holding (XOM 2026) ma 1–2 lata danych: dołącz fakty poprzednika, jeśli jego przychody pokrywają się z nowymi."""
    pc = fundamenty.poprzednik(facts, cik)
    if not pc:
        return facts
    d = sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{pc:010d}.json")
    if not d or "facts" not in d:
        return facts
    def klucz(f):
        return {(r["end"], r["val"]) for tg in fundamenty.TAGI["rev"][1] for r in (f.get("us-gaap", {}).get(tg) or {}).get("units", {}).get("USD", [])}
    if not klucz(facts) & klucz(d["facts"]):
        return facts
    log(f"SEC: {t} — dołączam dane poprzednika CIK {pc} ({d.get('entityName')})")
    return fundamenty.scal_fakty(d["facts"], facts)


def sec_wyciagi(tickers, cache=None, log=print, watki=4, mapa=None):
    mapa = mapa or cik_mapa()
    zad = [t for t in tickers if t in mapa]
    out, lock = {}, threading.Lock()
    def praca():
        while True:
            with lock:
                if not zad:
                    return
                t = zad.pop()
            p = os.path.join(cache, f"{t}.json") if cache else None
            ex = json.load(open(p)) if p and os.path.exists(p) and time.time() - os.path.getmtime(p) < 8 * 86400 else None
            if ex is None or ex.get("v", 1) < 16:    # v16: R&D, PP&E, wartości niematerialne, zyski zatrzymane, przychody odroczone, RPO (ocena jakości USA); v15: capex z noty o segmentach (URI), II kw. z 9 mies.; v14: średnia rozwodniona w tysiącach / milionach nie psuje akcji (MCD, NMR); v13: przychody banków (bez „Revenues” brutto), kasy oszczędnościowe, poprzednik bez agentów (audyt 12.2026)
                d = sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{mapa[t]:010d}.json")
                if d and "facts" in d:
                    d["facts"] = z_poprzednikiem(d["facts"], mapa[t], t, log)
                ex = fundamenty.wyciag(d["facts"]) if d and "facts" in d else {"waluta": None, "v": 15}   # v: bez ponownego pobierania co przebieg
                if p:
                    json.dump(ex, open(p, "w"))
                time.sleep(0.25)
            with lock:
                out[t] = ex
                if len(out) % 100 == 0:
                    log(f"SEC: {len(out)}/{len(tickers)}")
    th = [threading.Thread(target=praca) for _ in range(watki)]
    [x.start() for x in th]
    [x.join() for x in th]
    waluty = sorted({ex.get("waluta") for ex in out.values() if ex.get("waluta") not in (None, "USD")})
    k = kursy(waluty, log)
    for t, ex in out.items():
        w = ex.get("waluta")
        if w and w != "USD":
            out[t] = fundamenty.przelicz(ex, k.get(w)) if k.get(w) else {}   # bez kursu nie mieszamy walut
    return out


def kursy(waluty, log=print):
    """{waluta: USD za 1 jednostkę} — bieżący kurs z yfinance (np. TWDUSD=X)."""
    if not waluty:
        return {}
    import yfinance as yf
    out = {}
    try:
        d = yf.download([f"{w}USD=X" for w in waluty], period="10d", interval="1d", progress=False, group_by="column")["Close"]
        for w in waluty:
            s = d[f"{w}USD=X"].dropna() if f"{w}USD=X" in d else []
            if len(s):
                out[w] = float(s.iloc[-1])
    except Exception as e:  # noqa: BLE001
        log(f"kursy walut: błąd ({e})")
    log(f"kursy walut: {', '.join(f'{w} {v:.4g}' for w, v in out.items())}")
    return out


HL_TYG = 130   # tyle ostatnich tygodni maksimów i minimów w karcie (Ichimoku: 52 tyg. na wykresie + 52 + 26)


def ceny(tickers, log=print):
    """{ticker: (daty, zamknięcia, splity, (maksima, minima))} — tygodniowe, 5 lat, skorygowane (yfinance)."""
    import yfinance as yf
    out = {}
    for i in range(0, len(tickers), 100):
        part = tickers[i:i + 100]
        try:
            dd_ = yf.download(part, period="5y", interval="1wk", auto_adjust=True, progress=False, group_by="column", threads=True, actions=True)
            d, spl = dd_["Close"], dd_.get("Stock Splits")
        except Exception as e:  # noqa: BLE001
            log(f"yfinance: błąd ({e})")
            continue
        for t in part:
            if t in d:
                s = d[t].dropna()
                if len(s) > 10:
                    sp = spl[t].fillna(0) if spl is not None and t in spl else None
                    # splity (data, mnożnik liczby akcji) — do porównania liczby akcji w czasie (skup / rozwodnienie)
                    sp = [(x.strftime("%Y-%m-%d"), float(v)) for x, v in sp[sp > 0].items()] if sp is not None else []
                    hl = tuple([round(float(v), 2) for v in dd_[k][t].reindex(s.index).fillna(s).values] for k in ("High", "Low"))
                    out[t] = ([x.strftime("%Y-%m-%d") for x in s.index], [round(float(v), 2) for v in s.values], sp, hl)
        log(f"ceny: {min(i + 100, len(tickers))}/{len(tickers)}")
    return out


def zwroty(c):
    if not c or len(c[1]) < 2:
        return {}
    v = c[1]
    def f(k):
        return v[-1] / v[-1 - k] - 1 if len(v) > k and v[-1 - k] > 0 else None
    return {"1t": f(1), "1m": f(4), "1r": f(52), "5l": v[-1] / v[0] - 1 if v[0] > 0 else None}


FPE_DNI = 30


def lista_z_kart(out=OUT):
    """Zapas, gdy lista Nasdaq jest niedostępna, i źródło sektorów: spółki z ostatnich kart (nazwa, sektor, cena, kapitalizacja).
    Bez starych wskaźników Finviz — prognozowane C/Z dokłada `profil_yf`, ceny i kapitalizację aktualizuje `aktualizuj_ceny`."""
    d = os.path.join(out, "spolki")
    fv = {}
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        k = json.load(open(os.path.join(d, f)))
        m = k.get("m") or {}
        if not m.get("mcap") or not m.get("price"):
            continue
        fv[k["t"]] = r = dict(ticker=k["t"], company=k.get("n"), sector=k.get("sector"), industry=k.get("industry"), country=k.get("country"),
                              www=k.get("www"), price=m["price"], marketCap=m["mcap"] / 1e6)
        # C/Z z Yahoo z poprzedniego pobrania (≤ 30 dni) zostaje, gdy tym razem Yahoo nie odpowie; aktualizuj_ceny przelicza je na nową cenę
        if m.get("fpe") and m.get("fpe_data") and (dt.date.today() - dt.date.fromisoformat(m["fpe_data"])).days <= FPE_DNI:
            r["forwardPE"], r["fpe_data"] = m["fpe"], m["fpe_data"]
    return fv


# Nasdaq (api.nasdaq.com) — pełna lista spółek z giełd USA z kapitalizacją; zastępuje screener Finviz, który blokuje serwery (403).
NASDAQ_SEKTORY = {"Finance": "Financial", "Health Care": "Healthcare", "Consumer Discretionary": "Consumer Cyclical",
                  "Consumer Staples": "Consumer Defensive", "Telecommunications": "Communication Services", "Technology": "Technology",
                  "Industrials": "Industrials", "Energy": "Energy", "Utilities": "Utilities", "Real Estate": "Real Estate",
                  "Basic Materials": "Basic Materials"}


# Nie akcje zwykłe spółki (użytkownik, grudzień 2026: „wyrzuć obligacje”): obligacje / noty, akcje uprzywilejowane, warranty, prawa, jednostki
# hybrydowe. Zostają ADR-y (także na akcje uprzywilejowane, np. ITUB — to główny papier spółki) i jednostki spółek komandytowych (MPLX, BEP).
NIE_AKCJE = re.compile(r"\b(notes?|debentures?|bonds?|preferred|preference|warrants?|rights|tangible equity units?|corporate units?)\b", re.I)
ADR = re.compile(r"american depositary|\bADR\b", re.I)


def nie_akcja(nazwa):
    """Czy instrument z listy Nasdaq to papier dłużny lub inny niż akcje zwykłe / ADR / jednostki spółki komandytowej."""
    n = nazwa or ""
    return bool(NIE_AKCJE.search(n)) and not ADR.search(n)


def nasdaq_lista():
    """Wszystkie spółki z giełd USA (NYSE, Nasdaq, AMEX) z kapitalizacją (w mln USD).
    Spółki z sektorem „Miscellaneous” lub bez sektora dostają sektor z kart / yfinance później; tu zostają bez wykluczenia."""
    r = requests.get("https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=25&download=true", headers=HEADERS, timeout=60)
    r.raise_for_status()
    out = {}
    for x in (r.json().get("data") or {}).get("rows") or []:
        t = (x.get("symbol") or "").strip().upper().replace("/", "-")
        if not t or "^" in t or " " in t:
            continue
        try:
            mc, cena = float(x.get("marketCap") or 0), float(str(x.get("lastsale") or "").replace("$", "").replace(",", "") or 0)
        except ValueError:
            continue
        if mc <= 0 or cena <= 0:
            continue
        if nie_akcja(x.get("name")):
            out[t] = dict(ticker=t, nie_akcja=True, marketCap=0)    # znacznik: usuwany też z wierszy odtworzonych z kart
            continue
        out[t] = dict(ticker=t, company=(x.get("name") or t).replace(" Common Stock", "").replace(" Class A", "").strip(),
                      sector=NASDAQ_SEKTORY.get(x.get("sector") or ""), industry=x.get("industry") or None, country=x.get("country") or None,
                      price=cena, marketCap=mc / 1e6, zrodlo="Nasdaq")
    return out


YF_SEKTORY = {"Financial Services": "Financial"}   # nazwy sektorów jak na dotychczasowych kartach, poza tym jednym


PROFIL_POLA = ("sector", "industry", "country", "website", "longName", "forwardPE", "currentPrice", "marketCap",
               "earningsTimestampStart", "earningsTimestamp", "isEarningsDateEstimate")   # najbliższy raport (Start) i ostatni (kalendarz raportów)


def profil_yf(tickers, cache=None, log=print, watki=8, proby=3, pauza=60, pobierz=None):
    """Sektor, branża i prognozowane C/Z (konsensus na następny rok) z yfinance (sektory z Nasdaq bywają inne: Visa = „Consumer Discretionary”).
    Pusta odpowiedź (Yahoo przy limicie zapytań zwraca słownik bez danych) nie trafia do cache i jest ponawiana: kolejne rundy po `pauza` s,
    mniej wątków i sekunda między zapytaniami (grudzień 2026: ~650 z 1979 spółek bez C/Z, bo puste odpowiedzi zapisywały się na 6 dni)."""
    if pobierz is None:
        import yfinance as yf
        pobierz = lambda t: yf.Ticker(t).info or {}  # noqa: E731
    # bez klucza marketCap = profil sprzed kontroli kapitalizacji (popraw_kapitalizacje) — pobieramy ponownie
    # bez klucza earningsTimestampStart = profil sprzed kalendarza raportów (grudzień 2026) — też pobieramy ponownie
    pelny = lambda d: bool(d) and "marketCap" in d and "earningsTimestampStart" in d and any(d.get(k) for k in ("sector", "forwardPE", "longName"))  # noqa: E731
    out, lock = {}, threading.Lock()

    def runda(zad, n, odstep):
        def praca():
            while True:
                with lock:
                    if not zad:
                        return
                    t = zad.pop()
                p = os.path.join(cache, f"{t}.pr.json") if cache else None
                d = json.load(open(p)) if p and os.path.exists(p) and time.time() - os.path.getmtime(p) < 6 * 86400 else None
                if not pelny(d):
                    try:
                        i = pobierz(t)
                        d = {k: i.get(k) for k in PROFIL_POLA}
                    except Exception:  # noqa: BLE001 — pojedyncza spółka bez danych nie przerywa pobierania
                        d = {}
                    if p and pelny(d):
                        json.dump(d, open(p, "w"))
                    if odstep:
                        time.sleep(odstep)
                with lock:
                    out[t] = d
        th = [threading.Thread(target=praca) for _ in range(n)]
        [x.start() for x in th]
        [x.join() for x in th]

    runda(list(tickers), watki, 0)
    for proba in range(1, proby):
        brak = [t for t in tickers if not pelny(out.get(t))]
        if not brak:
            break
        log(f"yfinance profil: {len(brak)} spółek bez danych — ponawiam za {pauza} s (runda {proba + 1})")
        time.sleep(pauza)
        runda(brak, 2, 1)
    log(f"yfinance profil: {len(out)} spółek, z sektorem {sum(1 for v in out.values() if v.get('sector'))}, "
        f"z prognozowanym C/Z {sum(1 for v in out.values() if v.get('forwardPE'))}")
    return out


def dolacz_nasdaq(fv, nq, mapa=None, profil=None, log=print):
    """Uzupełnia wiersze z ostatnich kart o spółki z listy Nasdaq z kapitalizacją ≥ progu, których brakuje
    (użytkownik: „po kapitalizacji jak w filtrze”). Jedna spółka = jeden ticker: przy kilku klasach akcji (GOOGL / GOOG)
    zostaje ta z kart albo większa z listy. `profil(tickery)` → {t: info yfinance}: dla nowych spółek sektor, branża, nazwa
    (zamiast sektora Nasdaq), dla wszystkich prognozowane C/Z."""
    if len(nq) < 3000:
        return fv
    fv = {t: r for t, r in fv.items() if not (nq.get(t) or {}).get("nie_akcja")}
    ciki = {mapa.get(t) for t in fv if mapa and mapa.get(t)}
    nowe = []
    for t, r in sorted(nq.items(), key=lambda kv: -kv[1]["marketCap"]):
        if t in fv or r.get("nie_akcja") or r["marketCap"] < MIN_MCAP_M:
            continue
        cik = mapa.get(t) if mapa else None
        if mapa is not None and not cik:
            continue                                   # bez raportów SEC (jednostki, akcje uprzywilejowane, część ADR) — metoda wymaga sprawozdań
        if cik in ciki:
            continue
        ciki.add(cik)
        nowe.append(dict(r))
    for r in nowe:
        fv[r["ticker"]] = r
    log(f"Nasdaq: {len(nq)} spółek na liście; dołączono {len(nowe)} spółek ≥ {MIN_MCAP_M / 1000:.0f} mld USD spoza dotychczasowej listy.")
    if profil:
        dolacz_profil(fv, profil([r["ticker"] for r in wybierz(fv)]), {r["ticker"] for r in nowe})
    return fv


def dolacz_profil(fv, info, nowe=()):
    """Profil yfinance: sektor / branża / nazwa dla nowych spółek (i tych bez sektora), prognozowane C/Z dla wszystkich."""
    for t, r in fv.items():
        i = info.get(t) or {}
        if i.get("sector") and (t in nowe or not r.get("sector")):
            r["sector"] = YF_SEKTORY.get(i["sector"], i["sector"])
            r["industry"] = i.get("industry") or r.get("industry")
        if t in nowe:
            r["country"] = i.get("country") or r.get("country")
            r["www"] = i.get("website")
            if i.get("longName"):
                r["company"] = i["longName"]
        if i.get("forwardPE") and i["forwardPE"] > 0 and i.get("currentPrice"):
            r["forwardPE"] = i["forwardPE"] * r["price"] / i["currentPrice"]   # C/Z przeliczone na cenę z listy (potem aktualizuj_ceny)
            r["fpe_data"] = dt.date.today().isoformat()
        if i.get("earningsTimestampStart") or i.get("earningsTimestamp"):
            r["raport_yf"] = ((i.get("earningsTimestampStart"), i.get("earningsTimestamp")), i.get("isEarningsDateEstimate"))
        if i.get("marketCap") and i.get("currentPrice") and r.get("price"):
            r["mc_yf"] = i["marketCap"] / 1e6 * r["price"] / i["currentPrice"]   # do kontroli kapitalizacji z Nasdaq (popraw_kapitalizacje)


def popraw_kapitalizacje(fv, ex, log=print):
    """Kapitalizacja z listy Nasdaq bywa błędna (WMB: 174 mld USD przy 1,22 mld akcji po 68,6 USD = 84 mld; audyt, grudzień 2026).
    Gdy Nasdaq i Yahoo różnią się > 1,5×, a liczba akcji z SEC × cena zgadza się z Yahoo (± 25 %), bierzemy Yahoo.
    Przy kilku klasach akcji (FOX, HEI, CWEN) oba źródła liczą klasy różnie, a SEC podaje jedną klasę — tam nic nie zmieniamy."""
    n = []
    for t, r in fv.items():
        yf_, mc, c = r.get("mc_yf"), r.get("marketCap"), r.get("price")
        if not (yf_ and mc and c) or 1 / 1.5 <= mc / yf_ <= 1.5:
            continue
        sh = [x for x in (ex.get(t) or {}).get("shares") or [] if x[1]]
        if sh and 0.8 <= max(sh)[1] * c / 1e6 / yf_ <= 1.25:
            n.append(f"{t} {mc / 1000:.0f} → {yf_ / 1000:.0f} mld")
            r["marketCap"] = yf_
    if n:
        log(f"Kapitalizacja z Yahoo zamiast Nasdaq (zgodna z liczbą akcji z SEC): {', '.join(n)}")


def aktualizuj_ceny(fv, px):
    """Wiersze z kart: cena z ostatniego notowania tygodniowego, wskaźniki cena / X i kapitalizacja przeliczone proporcjonalnie, stopa dywidendy odwrotnie."""
    for t, r in fv.items():
        c = px.get(t)
        if not c or not c[1] or not r.get("price"):
            continue
        k = c[1][-1] / r["price"]
        r["price"] = c[1][-1]
        r["marketCap"] *= k
        for p in ("PE", "forwardPE", "PS", "PB", "PC", "PFCF"):
            if r.get(p):
                r[p] *= k
        if r.get("dividendYield"):
            r["dividendYield"] /= k


def wybierz(fv, top=None):
    """Spółki USA z kapitalizacją ≥ 2 mld USD, wszystkie sektory (autor żadnych nie wyklucza); opcjonalny limit tylko do testów."""
    rows = sorted((r for r in fv.values() if r.get("marketCap") and r["marketCap"] >= MIN_MCAP_M), key=lambda r: -r["marketCap"])
    return rows if top is None else rows[:top]


def buduj(fv, ex, px, top=None, kandydaci=None, log=print):
    """Buduje bazę spółek według jedynej aktywnej strategii jakości i wzrostu."""
    kand = set(kandydaci) if kandydaci is not None else {r["ticker"] for r in wybierz(fv, top)}
    lista = [r for r in wybierz(fv) if r["ticker"] in kand]
    rows = []
    for r in lista:
        if top is not None and len(rows) >= top:
            break
        t = r["ticker"]
        m, hist = ocena.metryki(ex.get(t) or {}, r, splity=(px.get(t) or (None, None, []))[2] if px.get(t) and len(px[t]) > 2 else [])
        m["cyclical"] = ocena.cykl_spadki((hist or {}).get("y")) >= 2
        m["dividend_years"] = m.get("dywidenda_lata")
        m["raport"] = raporty.nastepny(*(r.get("raport_yf") or (None, None)), **raporty.okresy(hist), rynek="USA")
        rows.append(dict(t=t, n=r.get("company", t), sector=r.get("sector"),
                         industry=r.get("industry"), country=r.get("country"), www=r.get("www"),
                         m=m, hist=hist, ceny=px.get(t),
                         zw=zwroty(px.get(t))))
    return rows




def _czysc(x):
    if isinstance(x, float):
        return round(x, 6) if x == x and abs(x) != float("inf") else None
    if isinstance(x, dict):
        return {k: _czysc(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_czysc(v) for v in x]
    return x


def zapisz(rows, out=OUT, today=None, usdpln=None):
    """Zapisuje tylko dane potrzebne do jednej strategii i jej narzędzi wyceny."""
    today = today or dt.date.today()
    os.makedirs(os.path.join(out, "spolki"), exist_ok=True)
    for f in os.listdir(os.path.join(out, "spolki")):
        os.remove(os.path.join(out, "spolki", f))
    lista = []
    for r in rows:
        m = r["m"]
        lista.append(dict(t=r["t"], n=r["n"], s=r["sector"], i=r["industry"], mc=m.get("mcap"),
                          rev_cagr5=m.get("rev_cagr5"), ebitda_ps_cagr5=m.get("ebitda_ps_cagr5"),
                          dividend_years=m.get("dividend_years"), avg_dollar_volume=m.get("avg_dollar_volume"),
                          fundamental=None))
        karta = {k: r.get(k) for k in ("t", "n", "sector", "industry", "country", "www", "m", "hist")}
        karta["ceny"] = {"d": r["ceny"][0], "c": r["ceny"][1]} if r.get("ceny") else None
        if karta["ceny"] and len(r["ceny"]) > 3 and (m.get("mcap") or 0) >= metoda.MOM_MC:   # maksima i minima tygodni tylko do Ichimoku na stronie Momentum
            karta["ceny"].update({k: v[-HL_TYG:] for k, v in zip("hl", r["ceny"][3])})
        karta["generated_at"] = today.isoformat()
        karta["m"] = {k: v for k, v in (karta.get("m") or {}).items() if k not in ocena.M_NIEUZYWANE}
        json.dump(_czysc(karta), open(os.path.join(out, "spolki", f"{r['t']}.json"), "w"),
                  ensure_ascii=False, separators=(",", ":"))
    json.dump(_czysc(dict(generated_at=today.isoformat(), usdpln=usdpln,
                          n=len(lista), rows=lista, sectors=sorted({x["s"] for x in lista if x.get("s")}))),
              open(os.path.join(out, "lista.json"), "w"), ensure_ascii=False, separators=(",", ":"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=None, help="opcjonalny limit liczby spółek (tylko do testów)")
    ap.add_argument("--cache", default=None, help="katalog podręczny wyciągów SEC")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    fv = lista_z_kart(a.out)
    mapa = cik_mapa()
    try:
        nq = nasdaq_lista()
    except (requests.RequestException, ValueError) as e:
        print(f"Lista Nasdaq niedostępna ({e}) — zostaje lista z ostatnich kart.")
        nq = {}
    if len(nq) >= 3000:
        fv = dolacz_nasdaq(fv, nq, mapa, profil=lambda ts: profil_yf(ts, a.cache))
    else:
        dolacz_profil(fv, profil_yf([r["ticker"] for r in wybierz(fv)], a.cache))
    if len(wybierz(fv)) < 400:
        print("Za mało spółek (lista Nasdaq i ostatnie karty) — nic nie zapisuję.")
        return 1
    kandydaci = wybierz(fv, a.top + 200 if a.top is not None else None)
    tickers = [r["ticker"] for r in kandydaci]
    if a.cache:
        os.makedirs(a.cache, exist_ok=True)
    ex = sec_wyciagi(tickers, a.cache, mapa=mapa)
    popraw_kapitalizacje(fv, ex)
    if sum(1 for v in ex.values() if v.get("rev")) < 0.7 * len(tickers):
        print("Za mało danych SEC — nic nie zapisuję.")
        return 1
    px = ceny(tickers)
    aktualizuj_ceny(fv, px)
    rows = buduj(fv, ex, px, a.top, kandydaci=tickers)
    pln = kursy(["PLN"]).get("PLN")
    zapisz(rows, a.out, usdpln=1 / pln if pln else None)
    indeksy.pobierz(a.out)
    metoda.przelicz(os.path.join(a.out, "spolki"), os.path.join(a.out, "lista.json"), "USA")
    print(f"Zapisano {len(rows)} spółek USA dla strategii; z danymi SEC {sum(1 for v in ex.values() if v.get('rev'))}, z cenami {len(px)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
