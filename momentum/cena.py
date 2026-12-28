"""Czy kurs nie jest skrajnie wysoki — ostatni krok na stronie „Co kupić” (użytkownik, grudzień 2026: „po zbiorczym prompcie AI musimy podjąć
decyzję, czy cena jest adekwatna, czy nie kupujemy super drogo, czyli jakieś kosmiczne P/E lub bardzo poza medianą P/S z 3 lat”).

Tylko fakty: dzisiejszy kurs i już opublikowane raporty, bez prognoz. Wynik w wierszu listy: `cs` = [P/E, P/S, mediana P/S z 3 lat];
P/E z zysku netto z ostatnich 12 miesięcy (None przy stracie). Progi: lista.js."""
from __future__ import annotations

import statistics

from momentum import metoda as M

LATA_MEDIANY = 3
MIN_TYG = 104          # mediana dopiero przy co najmniej 2 latach notowań z raportami
OPOZNIENIE = 60        # raport znany rynkowi ok. 60 dni po końcu okresu


def sprzedaz_12m(hist):
    """[(koniec okresu, sprzedaż z 12 miesięcy)] z kwartałów, a gdzie ich brak — z lat obrotowych."""
    q = [r for r in (hist or {}).get("q") or [] if r and r[0]]
    pkt = {r[0]: r[1] for r in (hist or {}).get("y") or [] if r and r[0] and r[1]}
    for i in range(3, len(q)):
        t = M._ttm(q, i, 1)
        if t:
            pkt[q[i][0]] = t
    return sorted((d, v) for d, v in pkt.items() if v > 0)


def ps(karta):
    """[P/S dziś, mediana P/S z ostatnich 3 lat (albo None)]; None bez kapitalizacji, kursu lub sprzedaży."""
    m, ce = karta.get("m") or {}, karta.get("ceny") or {}
    mc, cena, s = m.get("mcap"), m.get("price"), sprzedaz_12m(karta.get("hist"))
    if not mc or mc <= 0 or not cena or cena <= 0 or not s:
        return None
    lata = [r for r in M.lata_jakosci(karta) if r["akcje"] and r["akcje"] > 0]
    dzis = mc / cena
    sk = M.skala_akcji(mc, cena, lata[-1]["akcje"]) if lata else 1

    def akcje(d):
        a = min(lata, key=lambda r: abs(M._dni(d, r["rok"])), default=None)
        return a["akcje"] * sk if a and abs(M._dni(d, a["rok"])) <= 400 else dzis
    notowania = [(d, c) for d, c in zip(ce.get("d") or [], ce.get("c") or []) if c and c > 0][-52 * LATA_MEDIANY:]
    h = []
    for d, c in notowania:
        znane = [x for x in s if M._dni(d, x[0]) >= OPOZNIENIE]
        if znane and M._dni(d, znane[-1][0]) <= 550:
            h.append(c * akcje(d) / znane[-1][1])
    return [mc / s[-1][1], statistics.median(h) if len(h) >= MIN_TYG else None]


def wskazniki(karta):
    """[P/E, P/S, mediana P/S z 3 lat] albo None, gdy nie da się policzyć niczego."""
    m = karta.get("m") or {}
    mc, ni, p = m.get("mcap"), m.get("ni_ttm"), ps(karta) or [None, None]
    if ni is None:
        ni = next((r["ni"] for r in reversed(M.lata_jakosci(karta)) if r["ni"] is not None), None)
    w = [mc / ni if mc and mc > 0 and ni and ni > 0 else None, *p]
    return w if any(x is not None for x in w) else None
