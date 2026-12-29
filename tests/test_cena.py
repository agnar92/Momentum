from datetime import date, timedelta

import pytest

from momentum import cena as C


def _karta(cena_dzis=20.0, q=True, tygodni=156, akcje=10):
    lata = [2021, 2022, 2023, 2024, 2025]
    y = [[f"{r}-12-31", 100, 5, None, None, 8, 0, 0, akcje] for r in lata]
    kw = [[f"{r}-{k}", 25, 1, 1, 1, 1, 1] for r in lata for k in ("03-31", "06-30", "09-30", "12-31")] if q else []
    d = [(date(2026, 12, 21) - timedelta(weeks=i)).isoformat() for i in range(tygodni)][::-1]
    c = [10.0] * (tygodni - 1) + [cena_dzis]
    return dict(t="X", m=dict(mcap=cena_dzis * 10, price=cena_dzis), hist=dict(q=kw, y=y), ceny=dict(d=d, c=c))


def test_pe_i_ps_wobec_mediany_z_3_lat():
    # kapitalizacja 200 (dawniej 100), sprzedaż 100, zysk z kwartałów 4, z lat 5
    assert C.wskazniki(_karta()) == [pytest.approx(x) for x in (50, 2, 1, 25)]
    assert C.wskazniki(_karta(q=False)) == [pytest.approx(x) for x in (40, 2, 1, 20)]      # spółka bez kwartałów: lata obrotowe


def test_split_po_raporcie_nie_zmienia_wskaznika():
    assert C.wskazniki(_karta(akcje=5)) == [pytest.approx(x) for x in (50, 2, 1, 25)]


def test_strata_krotka_historia_i_brak_danych():
    k = _karta()
    k["hist"]["q"][-1][2] = -10                                       # strata z 12 miesięcy: P/E nie ma sensu, mediana z wcześniejszych okresów zostaje
    assert C.wskazniki(k) == [None, pytest.approx(2), pytest.approx(1), pytest.approx(25)]
    assert C.wskazniki(_karta(tygodni=C.MIN_TYG - 1))[2:] == [None, None]
    assert C.wskazniki(dict(m={}, hist={}, ceny=None)) is None


def test_mediana_zna_tylko_raporty_opublikowane():
    k = _karta()
    k["hist"]["q"][-1][1] = 1e6                                       # ostatni kwartał nie wpływa na notowania sprzed publikacji
    assert C.wobec_historii(k, C.SPRZEDAZ)[1] == pytest.approx(1)
