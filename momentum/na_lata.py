"""Lista Momentum „Na lata” (zasada użytkownika, grudzień 2026, research etapy 255–258): 100 największych spółek z USA, prosta regresji z 10 lat.

Kanał = prosta ± 2 × odchylenie standardowe wartości SAMEJ PROSTEJ z 36 miesięcy (nie kursu: skoki kursu go nie poszerzają, szybsza spółka ma szerszy).
Na listę wchodzą spółki, które były w kanale ponad 80 % czasu i są w nim dziś; punkty = ile prosta rośnie na rok × udział czasu w kanale; 10 spółek po równo, przegląd co 3 miesiące.
Młodsza spółka liczy się z tylu lat, ile ma (min. 3). Miesięczne zamknięcia z Yahoo z dywidendami, tylko pełne miesiące. Ten sam wzór w docs/js/nalata.js i w programie Momentum (desktop/regresja.py).

    python -m momentum.na_lata docs/data          # pobiera historię i zapisuje docs/data/na_lata.json
"""
import datetime as dt
import json
import math
import os
import sys

PULA, KUP, POKAZ = 100, 10, 30
OKNO, MIN_MIES = 120, 36          # prosta z 10 lat
KANAL, KANAL_MIES, CZAS = 2.0, 36, 0.8
# test obejmował spółki z USA i te z siedzibą poza USA, które są notowane głównie w USA (bez ADR-ów, np. TSM, ASML)
SPOZA_USA = {"SHOP", "ACN", "ETN", "MDT", "CB", "MELI", "TT", "CRH", "AON", "JCI", "TEL", "NXPI", "WCN", "GRMN", "ACGL", "LIN", "STX"}
KRAJE_USA = {"USA", "United States"}
DRUGA_KLASA = {"GOOG", "BRK-A"}   # zostaje GOOGL i BRK-B


def ocen(c, okno=OKNO):
    """`c` = miesięczne zamknięcia od debiutu (None = brak), `okno` = ile miesięcy bierze prosta (None = cała historia)
    → {lat, rok, bez, r2, odl, kanal, km, czas, pkt, v0, v1} albo None (za krótka historia). odl = kurs wobec prostej, kanal = połowa szerokości (logarytm), czas = udział miesięcy w kanale; pkt = None: nie spełnia warunków."""
    y = [math.log(x) if x and x > 0 else None for x in c]
    while y and y[0] is None:
        y = y[1:]
    lat = (len(y) - 1) / 12
    y = y[-(okno + 1):] if okno else y
    while y and y[0] is None:
        y = y[1:]
    n = len(y)
    i = [k for k in range(n) if y[k] is not None]
    m = len(i)
    if n < MIN_MIES + 1 or y[-1] is None or m < MIN_MIES:
        return None
    mx, my = sum(i) / m, sum(y[k] for k in i) / m
    vx, vy = sum((k - mx) ** 2 for k in i) / m, sum((y[k] - my) ** 2 for k in i) / m
    b = sum((k - mx) * (y[k] - my) for k in i) / m / vx
    e = {k: y[k] - my - b * (k - mx) for k in i}
    km = KANAL_MIES if okno else max(KANAL_MIES, round(0.3 * (n - 1)))   # 10 lat: 36 miesięcy; cała historia: ta sama część zakresu (30 %)
    kanal = KANAL * abs(b) * math.sqrt((km ** 2 - 1) / 12)   # odchylenie standardowe km kolejnych punktów prostej o nachyleniu b
    czas = sum(abs(v) <= kanal for v in e.values()) / m
    naj = max((y[k] - y[k - 12] for k in range(12, n) if y[k] is not None and y[k - 12] is not None), default=0.0)
    bn = (y[-1] - y[0] - naj) / (n - 1 - 12)
    bez = math.exp(12 * bn) - 1
    ok = b > 0 and czas > CZAS and abs(e[n - 1]) <= kanal
    return {"lat": lat, "rok": math.exp(12 * b) - 1, "bez": bez, "r2": b * b * vx / vy if vy > 0 else 0.0, "odl": math.exp(e[n - 1]) - 1, "kanal": kanal, "km": km, "czas": czas,
            "pkt": 100 * (math.exp(12 * b) - 1) * czas if ok else None, "v0": math.exp(my - b * mx), "v1": math.exp(my + b * (n - 1 - mx))}


def pula(rows, kraj, ile=PULA):
    """`ile` największych spółek z USA; z kilku klas akcji tej samej firmy zostaje jedna, np. GOOGL bez GOOG."""
    out, firmy = [], set()
    for w in sorted(rows, key=lambda w: -(w.get("mc") or 0)):
        t = w["t"]
        f = (w.get("n") or t).lower().split(" class ")[0].split(" cl ")[0].strip()
        if t in DRUGA_KLASA or f in firmy or (t not in SPOZA_USA and kraj(t) not in KRAJE_USA):
            continue
        firmy.add(f)
        out.append(w)
        if len(out) == ile:
            break
    return out


def ranking(rows):
    return sorted((w for w in rows if w.get("pkt") is not None), key=lambda w: -w["pkt"])


def _miesiace(symbole, log=print, dzis=None):
    """{symbol: {od: "RRRR-MM", c: [...]}}: cała historia, pełne miesiące, z dywidendami i splitami."""
    import yfinance as yf
    ten = (dzis or dt.date.today()).strftime("%Y-%m")
    out = {}
    for i in range(0, len(symbole), 50):
        cz = symbole[i:i + 50]
        d = yf.download(cz, period="max", interval="1mo", auto_adjust=True, progress=False, group_by="column", threads=True)["Close"]
        for s in cz:
            if s not in d:
                continue
            v = {x.strftime("%Y-%m"): float(p) for x, p in d[s].dropna().items() if p > 0 and x.strftime("%Y-%m") < ten}
            if v:
                out[s] = _seria(v)
        log(f"historia miesięczna: {min(i + 50, len(symbole))}/{len(symbole)}")
    return out


def _seria(v):
    a, b = min(v), max(v)
    r, m, c = int(a[:4]), int(a[5:]), []
    while True:
        k = f"{r}-{m:02d}"
        c.append(float(f"{v[k]:.5g}") if k in v else None)
        if k == b:
            return {"od": a, "c": c}
        r, m = (r + 1, 1) if m == 12 else (r, m + 1)


def _wczytaj(p):
    try:
        with open(p) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def pobierz(katalog, log=print, miesiace=_miesiace, dzis=None):
    """Zapisuje na_lata.json: ocena 100 największych i historia spółek ze wszystkich list Momentum. Gdy Yahoo zawiedzie, zostaje stary plik."""
    usa, gpw = (_wczytaj(os.path.join(katalog, f)).get("rows") or [] for f in ("lista.json", "gpw.json"))
    p100 = pula(usa, lambda t: _wczytaj(os.path.join(katalog, "spolki", f"{t}.json")).get("country"))
    mom = [sorted((w for w in r if w.get("kt") is not None and (w.get("bt") or 9) < 2 and (g or (w.get("mc") or 0) >= 1e10)), key=lambda w: -w["kt"])[:POKAZ] for r, g in ((usa, False), (gpw, True))]
    sym = {f"USA:{w['t']}": w["t"] for w in p100 + mom[0]} | {f"GPW:{w['t']}": w["t"] + ".WA" for w in mom[1]}
    h = miesiace(list(dict.fromkeys(sym.values())), log, dzis)
    rows = []
    ost = max((_koniec(x) for x in h.values()), default="")
    for w in p100:
        x = h.get(w["t"])
        if x and _koniec(x) == ost:
            o = ocen(x["c"])
            rows.append({"t": w["t"], "n": w.get("n"), "s": w.get("s"), "mc": w.get("mc"), **({k: round(v, 6) if v is not None else None for k, v in o.items()} if o else {})})
    if len(rows) < 0.9 * PULA or len(ranking(rows)) < POKAZ:
        log(f"na lata: za mało danych ({len(rows)} spółek), zostaje poprzednia lista")
        return False
    with open(os.path.join(katalog, "na_lata.json"), "w") as fh:
        json.dump({"data": (dzis or dt.date.today()).isoformat(), "mies": ost, "pula": len(p100), "rows": rows, "h": {k: h[s] for k, s in sym.items() if s in h}}, fh, ensure_ascii=False, separators=(",", ":"))
    log(f"na lata: {len(rows)} spółek, spełnia {len(ranking(rows))}; " + ", ".join(w["t"] for w in ranking(rows)[:KUP]))
    return True


def _koniec(x):
    r, m = int(x["od"][:4]), int(x["od"][5:]) + len(x["c"]) - 2
    return f"{r + m // 12}-{m % 12 + 1:02d}"


if __name__ == "__main__":
    sys.exit(0 if pobierz(sys.argv[1] if len(sys.argv) > 1 else "docs/data") else 1)
