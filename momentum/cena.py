"""Cena wobec własnej historii spółki — ostatni krok na stronie „Co kupić”, po analizie AI (użytkownik, 2026-12-29: „jeżeli P/S i P/E jest poniżej
mediany z 3 lat, to dobry moment; wszystko jest relatywne do historii własnej spółki, bez sensu ustawiać sztywne progi”).

Tylko fakty: dzisiejszy kurs i już opublikowane raporty, bez prognoz. Wynik w wierszu listy:
`cs` = [P/E, P/S, mediana P/S z 3 lat, mediana P/E z 3 lat]. Reguła: lista.js, `cena`."""
from __future__ import annotations

import statistics

from momentum import metoda as M

LATA_MEDIANY = 3
MIN_TYG = 104          # mediana dopiero przy co najmniej 2 latach notowań z raportami
OPOZNIENIE = 60        # raport znany rynkowi ok. 60 dni po końcu okresu
SPRZEDAZ, ZYSK = 1, 2  # kolumny hist.q i hist.y


def z_12m(hist, kol):
    """[(koniec okresu, suma z 12 miesięcy)] z kwartałów, a gdzie ich brak — z lat obrotowych."""
    q = [r for r in (hist or {}).get("q") or [] if r and r[0]]
    pkt = {r[0]: r[kol] for r in (hist or {}).get("y") or [] if r and r[0] and r[kol] is not None}
    for i in range(3, len(q)):
        t = M._ttm(q, i, kol)
        if t is not None:
            pkt[q[i][0]] = t
    return sorted(pkt.items())


def wobec_historii(karta, kol):
    """[wskaźnik dziś, mediana z ostatnich 3 lat]: kapitalizacja ÷ sprzedaż albo zysk netto z 12 miesięcy. Strata = wskaźnik nie ma sensu (None)."""
    m, ce = karta.get("m") or {}, karta.get("ceny") or {}
    mc, cena, s = m.get("mcap"), m.get("price"), z_12m(karta.get("hist"), kol)
    if not mc or mc <= 0 or not cena or cena <= 0 or not s:
        return [None, None]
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
        if znane and znane[-1][1] > 0 and M._dni(d, znane[-1][0]) <= 550:
            h.append(c * akcje(d) / znane[-1][1])
    return [mc / s[-1][1] if s[-1][1] > 0 else None, statistics.median(h) if len(h) >= MIN_TYG else None]


def wskazniki(karta):
    """[P/E, P/S, mediana P/S, mediana P/E] albo None, gdy nie da się policzyć niczego."""
    (pe, mpe), (ps, mps) = wobec_historii(karta, ZYSK), wobec_historii(karta, SPRZEDAZ)
    w = [pe, ps, mps, mpe]
    return w if any(x is not None for x in w) else None
