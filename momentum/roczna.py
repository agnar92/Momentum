"""Ocena roczna spółki do strony „Co kupić” (użytkownik, grudzień 2026: „bazuję tylko i wyłącznie na raportach finansowych tych rocznych”).

Ta sama metoda co w skanerze, ale bez kwartałów po ostatnim roku obrotowym; na GPW także bez warunku trendu kursu. Nie zmienia werdyktu.
Wynik trafia do wiersza listy jako `ro` = {r: koniec roku obrotowego, s: status, jp: jakość 0–100 (USA), f: czerwone flagi (USA),
w: [wzrost przychodów, wzrost EBIT] na akcję rocznie z 5 lat}."""
from __future__ import annotations

from momentum import metoda as M

CFO_ZYSK_MIN = M.FLAGA_BENEISH_CFO    # gotówka z działalności ÷ zysk netto (5 lat): poniżej = zysk bez pokrycia w gotówce
AKRUALY_MAX = M.FLAGA_BENEISH_AKR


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


def status_usa(jk, werdykt):
    if not jk or jk.get("wynik") is None:
        return "brak"
    if jk["wynik"] < M.JAKOSC_OBSERWUJ:
        return "sprawdz"
    v = {w["k"]: w["v"] for w in jk["wsk"]}
    cfo, akr = v.get("cfo_ni"), v.get("accruals")
    papierowy = (cfo is not None and cfo < CFO_ZYSK_MIN) or (akr is not None and akr >= AKRUALY_MAX)
    return "ok" if werdykt == "spelnia" and not jk["flagi"] and not papierowy else "nie_dokupuj"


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
            w.append((k.get("t"), max(x[0] for x in r["hist"]["y"] if x and x[0]), M.ocena(r, rynek, None, indeksy)))
    if rynek != "USA":
        return {t: dict(r=rok, s=status_gpw(o), w=_wzrost(o)) for t, rok, o in w}
    progi = M.progi_jakosci([o["jakosc"] for _, _, o in w if o.get("jakosc")])
    out = {}
    for t, rok, o in w:
        jk = M.ocen_jakosc(o["jakosc"], progi) if o.get("jakosc") else None
        wd = M.werdykt_usa([c["s"] for c in o["skaner"]], jk["wynik"], jk["war"]) if jk else "odrzuc"
        out[t] = dict(r=rok, s=status_usa(jk, wd), jp=jk and jk["wynik"], f=jk["flagi"] if jk else [], w=_wzrost(o))
    return out
