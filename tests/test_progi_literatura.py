import pytest

from momentum import progi_literatura as P


def _karta(roe=0.25, ni=None, sektor="Technology", n=10, ocf=2.0, akcje=1.0):
    ni = ni or [1.1 ** i for i in range(n)]
    roe = roe if isinstance(roe, list) else [roe] * n
    y = [[f"{2016 + i}-12-31", 10 * v, v, None, None, v * 1.3, 0, 0, akcje] for i, v in enumerate(ni)]
    fin = [[f"{2016 + i}-12-31", ocf * v, 0, 12 * v, v / r if r else -1.0, 3 * v, 2 * v, v, 0, 5 * v, v] for i, (v, r) in enumerate(zip(ni, roe))]
    return dict(sector=sektor, hist=dict(y=y, fin=fin, q=[]))


def _w(**k):
    return dict(zip(P.SPRAWDZIANY, P.sprawdziany(_karta(**k))))


def test_progi_sa_z_publikacji():
    assert (P.LATA, P.ROE_SREDNIE, P.ROE_MIN, P.ROIC_MIN, P.BENEISH_MAX) == (10, 0.20, 0.15, 0.15, -1.78)
    assert P.EPS_WZROST == pytest.approx(1 / 3)


def test_roe_srednio_ponad_20_i_zaden_rok_ponizej_15():
    assert _w()["roe"] == "t"
    assert _w(roe=[0.40] * 9 + [0.14])["roe"] == "n"
    assert _w(roe=0.19)["roe"] == "n"
    assert _w(roe=[0.25] * 9 + [None])["roe"] == "b"       # ujemny kapitał własny


def test_zysk_w_kazdym_roku_i_wzrost_o_jedna_trzecia():
    assert (_w()["zysk"], _w()["eps"]) == ("t", "t")
    assert _w(ni=[1.0] * 5 + [-0.1] + [1.5] * 4)["zysk"] == "n"
    assert _w(ni=[1.0] * 3 + [1.2] * 7)["eps"] == "n"
    assert _w(ni=[1.0] * 3 + [1.4] * 7)["eps"] == "t"
    assert _w(akcje=None)["eps"] == "b"


def test_krotka_historia_i_spolki_finansowe():
    k = _w(n=6)
    assert (k["roe"], k["roic"], k["zysk"], k["eps"]) == ("b", "b", "b", "b")
    f = _w(sektor="Financial")
    assert (f["roic"], f["gotowka"], f["beneish"], f["roe"]) == ("b", "b", "b", "t")
    assert P.sprawdziany(dict(hist={})) == "bbbbbb"


def test_gotowka_wyzsza_od_zysku():
    assert (_w()["gotowka"], _w(ocf=0.9)["gotowka"]) == ("t", "n")
