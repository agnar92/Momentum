"""Dwa rankingi Momentum, USA i GPW, w każdym zakresie czasu tak samo (zasada użytkownika, grudzień 2026, research etapy 255–260).

USA = 100 największych spółek, GPW = WIG20 + mWIG40 + sWIG80. Prosta regresji (log kursu) z 30 tygodni, 1 roku, 2, 5 i 10 lat albo z całej historii;
kanał = prosta ± 2 × odchylenie standardowe wartości SAMEJ PROSTEJ z 30 % zakresu (10 lat: 36 miesięcy), nie kursu: skoki kursu go nie poszerzają, szybsza spółka ma szerszy.
Warunki: prosta rośnie, w kanale ponad 80 % czasu i dziś; punkty = ile prosta rośnie na rok × udział czasu w kanale; 10 spółek po równo, przegląd co 3 miesiące.
10 lat i cała historia: miesięczne zamknięcia z Yahoo z dywidendami (10 lat wymaga pełnych 10 lat historii, cała historia min. 3 lat), krótsze: tygodnie z kart spółek. Ten sam wzór w docs/js/nalata.js i w programie Momentum (desktop/regresja.py).

    python -m momentum.na_lata docs/data          # pobiera historię i zapisuje docs/data/na_lata.json oraz docs/data/mies/ (pozostałe spółki USA, do wyszukiwarki)
"""
import datetime as dt
import json
import math
import os
import sys

PULA, KUP = 100, 10
OKNO, MIN_MIES = 120, 36          # prosta z 10 lat
KANAL, KANAL_MIES, CZAS = 2.0, 36, 0.8
TYGODNIE = (260, 104, 52, 30)
# test obejmował spółki z USA i te z siedzibą poza USA, które są notowane głównie w USA (bez ADR-ów, np. TSM, ASML)
SPOZA_USA = {"SHOP", "ACN", "ETN", "MDT", "CB", "MELI", "TT", "CRH", "AON", "JCI", "TEL", "NXPI", "WCN", "GRMN", "ACGL", "LIN", "STX"}
KRAJE_USA = {"USA", "United States"}
DRUGA_KLASA = {"GOOG", "BRK-A"}   # zostaje GOOGL i BRK-B


def _r2(b, vx, reszta):
    """Równość wzrostu: zwykłe R² prostej (`vx` = wariancja czasu, `reszta` = średni kwadrat odchyleń). Tylko informacja."""
    q = b * b * vx
    return q / (q + reszta) if q else 0.0


def ocen(c, okno=OKNO):
    """`c` = miesięczne zamknięcia od debiutu (None = brak), `okno` = ile miesięcy bierze prosta, tyle historii musi być (None = cała historia, min. 3 lata)
    → {lat, rok, odl, kanal, km, czas, ok, v0, v1} albo None (za krótka historia). rok = ile prosta rośnie na rok, odl = kurs wobec prostej, kanal = połowa szerokości (logarytm), czas = udział miesięcy w kanale, r2 = zwykłe R² prostej (tylko informacja), ok = spełnia warunki (1 / 0)."""
    y = [math.log(x) if x and x > 0 else None for x in c]
    while y and y[0] is None:
        y = y[1:]
    lat = (len(y) - 1) / 12
    if okno and len(y) - 1 < okno:   # 10 lat = pełne 10 lat historii (użytkownik, research etap 268)
        return None
    y = y[-(okno + 1):] if okno else y
    while y and y[0] is None:
        y = y[1:]
    n = len(y)
    i = [k for k in range(n) if y[k] is not None]
    m = len(i)
    if n < MIN_MIES + 1 or y[-1] is None or m < MIN_MIES:
        return None
    mx, my = sum(i) / m, sum(y[k] for k in i) / m
    vx = sum((k - mx) ** 2 for k in i) / m
    b = sum((k - mx) * (y[k] - my) for k in i) / m / vx
    e = {k: y[k] - my - b * (k - mx) for k in i}
    km = KANAL_MIES if okno else max(KANAL_MIES, int(0.3 * (n - 1) + 0.5))   # 10 lat: 36 miesięcy; cała historia: ta sama część zakresu (30 %)
    kanal = KANAL * abs(b) * math.sqrt((km ** 2 - 1) / 12)   # odchylenie standardowe km kolejnych punktów prostej o nachyleniu b
    czas = sum(abs(v) <= kanal for v in e.values()) / m
    return {"lat": lat, "rok": math.exp(12 * b) - 1, "odl": math.exp(e[n - 1]) - 1, "kanal": kanal, "km": km, "czas": czas, "r2": _r2(b, vx, sum(v * v for v in e.values()) / m),
            "ok": int(b > 0 and czas > CZAS and abs(e[n - 1]) <= kanal), "v0": math.exp(my - b * mx), "v1": math.exp(my + b * (n - 1 - mx))}


def tydzien(c, z):
    """To samo co `ocen`, ale z `z` ostatnich tygodni (5 lat to czasem 259 zamkniętych tygodni) → {n, rok, odl, kanal, km, czas, ok, v0, v1} albo None."""
    n = min(z, len(c)) if len(c) >= 0.96 * z else z
    c = c[-n:]
    if len(c) < n or any(not x or x <= 0 for x in c):
        return None
    y = [math.log(x) for x in c]
    sx, my = (n - 1) / 2, sum(y) / n
    b = sum((i - sx) * (v - my) for i, v in enumerate(y)) / sum((i - sx) ** 2 for i in range(n))
    e = [v - my - b * (i - sx) for i, v in enumerate(y)]
    km = int(0.3 * n + 0.5)
    kanal = KANAL * abs(b) * math.sqrt((km ** 2 - 1) / 12)
    czas = sum(abs(v) <= kanal for v in e) / n
    return {"n": n, "rok": math.exp(365.25 / 7 * b) - 1, "odl": math.exp(e[-1]) - 1, "kanal": kanal, "km": km, "czas": czas, "r2": _r2(b, (n * n - 1) / 12, sum(v * v for v in e) / n),
            "ok": int(b > 0 and czas > CZAS and abs(e[-1]) <= kanal), "v0": math.exp(my - b * sx), "v1": math.exp(my + b * sx)}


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


def punkty(o):
    return 100 * o["rok"] * o["czas"]


def ranking(rows, zakres="10l"):
    """Spółki spełniające warunki w danym zakresie („max”, „10l”, „260”, „104”, „52”, „30”), od największej liczby punktów."""
    return sorted((w for w in rows if (w["z"].get(zakres) or {}).get("ok")), key=lambda w: -punkty(w["z"][zakres]))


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


def _krotko(o):
    return {k: float(f"{v:.6g}") if isinstance(v, float) else v for k, v in o.items()}


def _wiersze(spolki, h, sym, karty):
    """Wiersze jednego rynku z ocenami w każdym zakresie; `m` = ok. 30 punktów kursu na mały wykres (długie zakresy biorą je z `h`)."""
    ost = max((_koniec(x) for x in h.values()), default="")
    k = {w["t"]: (karty(w["t"]).get("ceny") or {"d": [], "c": []}) for w in spolki}
    ost_t = max((x["d"][-1] for x in k.values() if x["d"]), default="")
    rows = []
    for w in spolki:
        z, x, ce = {}, h.get(sym(w["t"])), k[w["t"]]
        if x and _koniec(x) == ost:
            z = {"max": ocen(x["c"], None), "10l": ocen(x["c"])}
        if ce["d"] and ce["d"][-1] == ost_t:   # bez notowań w ostatnim tygodniu = zawieszona albo wycofana
            for n in TYGODNIE:
                o = tydzien(ce["c"], n)
                if o:
                    z[str(n)] = {**o, "m": [float(f"{v:.4g}") for v in ce["c"][-o["n"]:][::-max(1, o["n"] // 30)][::-1]]}
        rows.append({"t": w["t"], "n": w.get("n"), "s": w.get("s"), "mc": w.get("mc"), "z": {a: _krotko(o) for a, o in z.items() if o}})
    return rows, ost, ost_t


def pobierz(katalog, log=print, miesiace=_miesiace, dzis=None):
    """Zapisuje na_lata.json: oba rankingi i miesięczna historia ich spółek. Gdy Yahoo zawiedzie, zostaje stary plik."""
    usa, gpw = (_wczytaj(os.path.join(katalog, f)).get("rows") or [] for f in ("lista.json", "gpw.json"))
    karta = {r: lambda t, d=d: _wczytaj(os.path.join(katalog, d, "spolki", f"{t}.json")) for r, d in (("USA", ""), ("GPW", "gpw"))}
    spolki = {"USA": pula(usa, lambda t: karta["USA"](t).get("country")), "GPW": gpw}
    sym = {"USA": lambda t: t, "GPW": lambda t: t + ".WA"}
    h = miesiace([sym[r](w["t"]) for r, sp in spolki.items() for w in sp], log, dzis)
    out = {}
    for r, sp in spolki.items():
        w, ost, tydz = _wiersze(sp, {s: h[s] for s in (sym[r](x["t"]) for x in sp) if s in h}, sym[r], karta[r])
        dlugie = sum("max" in x["z"] for x in w)
        if len(sp) < 0.9 * (PULA if r == "USA" else 120) or dlugie < 0.8 * len(sp):
            log(f"rankingi: za mało danych {r} ({dlugie} z {len(sp)} spółek), zostaje poprzedni plik")
            return False
        out[r] = {"mies": ost, "tydz": tydz, "rows": w}
        log(f"{r}: {len(w)} spółek; " + "; ".join(f"{z}: spełnia {len(ranking(w, z))}, " + " ".join(x["t"] for x in ranking(w, z)[:KUP]) for z in ("max", "10l", *map(str, TYGODNIE))))
    with open(os.path.join(katalog, "na_lata.json"), "w") as fh:
        json.dump({"data": (dzis or dt.date.today()).isoformat(), **out, "h": {f"{r}:{w['t']}": h[sym[r](w["t"])] for r, sp in spolki.items() for w in sp if sym[r](w["t"]) in h}}, fh, ensure_ascii=False, separators=(",", ":"))
    return True


def pobierz_reszte(katalog, log=print, miesiace=_miesiace, dzis=None):
    """Miesięczna historia spółek z USA spoza rankingu → mies/<T>.json, żeby karta z wyszukiwarki miała też 10 lat i całą historię. Czego Yahoo nie zwróci, zostaje ze starego pliku."""
    kat = os.path.join(katalog, "mies")
    os.makedirs(kat, exist_ok=True)
    w_rankingu = set(_wczytaj(os.path.join(katalog, "na_lata.json")).get("h") or {})
    t = [w["t"] for w in _wczytaj(os.path.join(katalog, "lista.json")).get("rows") or []]
    if not t:
        return 0
    reszta = [x for x in t if f"USA:{x}" not in w_rankingu]
    h = miesiace(reszta, log, dzis)
    for x, v in h.items():
        with open(os.path.join(kat, f"{x}.json"), "w") as fh:
            json.dump(v, fh, separators=(",", ":"))
    for f in os.listdir(kat):
        if f[:-5] not in reszta:
            os.remove(os.path.join(kat, f))
    log(f"historia pozostałych spółek: {len(h)} z {len(reszta)}")
    return len(h)


def _koniec(x):
    r, m = int(x["od"][:4]), int(x["od"][5:]) + len(x["c"]) - 2
    return f"{r + m // 12}-{m % 12 + 1:02d}"


if __name__ == "__main__":
    kat_ = sys.argv[1] if len(sys.argv) > 1 else "docs/data"
    ok_ = pobierz(kat_)
    pobierz_reszte(kat_)
    sys.exit(0 if ok_ else 1)
