"""Ocena roczna spółki do strony „Co kupić” (użytkownik, grudzień 2026: „bazuję tylko i wyłącznie na raportach finansowych tych rocznych”).

Ta sama metoda co w skanerze, ale bez kwartałów po ostatnim roku obrotowym; na GPW także bez warunku trendu kursu. Nie zmienia werdyktu.
Wynik trafia do wiersza listy jako `ro` = {r: koniec roku obrotowego, s: status, jp: jakość 0–100 (USA),
w: [wzrost przychodów, wzrost EBIT] na akcję rocznie z 5 lat, t: sprawdziany z literatury (USA, `progi_literatura`)}.
USA = czysty ranking raportów między sobą, bez czerwonych flag, bez kursu i bez innych warunków (użytkownik, grudzień 2026:
„lista to czysta lista fundamentów, ranking najmocniejszych fundamentalnie spółek”); GPW = warunki z książki."""
from __future__ import annotations

from momentum import metoda as M
from momentum import progi_literatura as P

Z_KURSU = ("beta", "altman")    # wskaźniki jakości liczone z notowań — w ocenie rocznej pominięte


def karta_roczna(k):
    """Kopia karty z danymi do końca ostatniego roku obrotowego; None, gdy nie ma raportów rocznych."""
    h = k.get("hist") or {}
    daty = [r[0] for r in h.get("y") or [] if r and r[0]]
    if not daty:
        return None
    rok = max(daty)
    # z ostatnich 12 miesięcy zostaje tylko wypłacona dywidenda / skup: książka liczy też dywidendę z bieżącego roku (s. 228–229; BFT, VRC, DIG);
    # przychody, zysk i liczba akcji po końcu roku obrotowego odpadają
    ltm = h.get("ltm")
    ltm = [ltm[0], None, None, ltm[3], ltm[4]] if ltm and len(ltm) > 4 else None
    return dict(k, hist=dict(h, q=[r for r in h.get("q") or [] if r and r[0] and r[0] <= rok], ltm=ltm))


def bez_kursu(jk):
    return dict(jk, wsk=[dict(w, v=None) if w["k"] in Z_KURSU else w for w in jk["wsk"]])


def status_usa(wynik):
    return "brak" if wynik is None else "ok" if wynik >= M.JAKOSC_SPELNIA else "nie_dokupuj" if wynik >= M.JAKOSC_OBSERWUJ else "sprawdz"


def status_gpw(o):
    sk = {c["k"]: c for c in o["skaner"]}
    ost = (o["lata"] or [{}])[-1]
    cg = [sk["przychody"]["v"], sk["ebit"]["v"]]
    if (ost.get("ebit") is not None and ost["ebit"] <= 0) or any(v is not None and v < 0 for v in cg):
        return "sprawdz"
    if None in cg:
        return "brak"
    return "ok" if all(c["s"] == "ok" for c in o["skaner"]) and all(c["s"] == "ok" for c in o["historia"][:2]) else "nie_dokupuj"


def _wzrost(o):
    v = {c["k"]: c["v"] for c in o["skaner"]}
    return [v["przychody"], v["ebit"]]


def oceny(karty, rynek, indeksy=None):
    """{ticker: ro}. Progi percentyli USA liczone z ocen rocznych, nie z bieżących."""
    w = []
    for k in karty:
        r = karta_roczna(k)
        if r:
            w.append((k.get("t"), max(x[0] for x in r["hist"]["y"] if x and x[0]), M.ocena(r, rynek, None, indeksy), P.sprawdziany(r) if rynek == "USA" else None))
    if rynek != "USA":
        return {t: dict(r=rok, s=status_gpw(o), w=_wzrost(o)) for t, rok, o, _ in w}
    jk = {t: bez_kursu(o["jakosc"]) for t, _, o, _ in w if o.get("jakosc")}
    progi = M.progi_jakosci(list(jk.values()))
    out = {}
    for t, rok, o, spr in w:
        jp = M.ocen_jakosc(jk[t], progi)["wynik"] if t in jk else None
        out[t] = dict(r=rok, s=status_usa(jp), jp=jp, w=_wzrost(o), t=spr)
    return out
