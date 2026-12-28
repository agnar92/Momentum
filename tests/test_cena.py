from datetime import date, timedelta

import pytest

from momentum import cena as C


def _karta(cena_dzis=20.0, ni=5.0, q=True, tygodni=156, akcje=10):
    lata = [2021, 2022, 2023, 2024, 2025]
    y = [[f"{r}-12-31", 100, 5, None, None, 8, 0, 0, akcje] for r in lata]
    kw = [[f"{r}-{k}", 25, 1, 1, 1, 1, 1] for r in lata for k in ("03-31", "06-30", "09-30", "12-31")] if q else []
    d = [(date(2026, 12, 21) - timedelta(weeks=i)).isoformat() for i in range(tygodni)][::-1]
    c = [10.0] * (tygodni - 1) + [cena_dzis]
    return dict(t="X", m=dict(mcap=cena_dzis * 10, price=cena_dzis, ni_ttm=ni), hist=dict(q=kw, y=y), ceny=dict(d=d, c=c))


def test_ps_wobec_mediany_z_3_lat():
    assert C.wskazniki(_karta()) == [pytest.approx(40), pytest.approx(2), pytest.approx(1)]
    assert C.wskazniki(_karta(q=False)) == [pytest.approx(40), pytest.approx(2), pytest.approx(1)]      # spółka bez kwartałów: lata obrotowe


def test_split_po_raporcie_nie_zmienia_wskaznika():
    assert C.ps(_karta(akcje=5)) == [pytest.approx(2), pytest.approx(1)]


def test_strata_krotka_historia_i_brak_danych():
    assert C.wskazniki(_karta(ni=-3))[0] is None
    assert C.wskazniki(_karta(tygodni=C.MIN_TYG - 1))[2] is None
    assert C.wskazniki(dict(m={}, hist={}, ceny=None)) is None


def test_mediana_zna_tylko_raporty_opublikowane():
    k = _karta()
    k["hist"]["q"][-1][1] = 1e6                                       # ostatni kwartał nie wpływa na notowania sprzed publikacji
    assert C.ps(k)[1] == pytest.approx(1)
