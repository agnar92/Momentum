"""Metoda „historia + przyszłość”: liczby z przykładów w książce (s. 227, 233–234, 246–248)."""
from momentum import metoda as M


def test_cagr_procent_skladany():
    # s. 227: 1000 zł → 1402,55 zł w 5 lat = 7 % rocznie (nie 35 %, a 40,2 % łącznie)
    assert abs(M.cagr(1000, 1402.55, 5) - 0.07) < 1e-5
    assert M.cagr(0, 100, 5) is None and M.cagr(-5, 100, 5) is None


def test_etykiety_cz_20():
    # s. 246: C/Z 20 — wzrost 10 % drogo, 20 % odpowiednio, 30 % bardzo tanio; wzrost > C/Z = atrakcyjnie
    assert M.etykieta_wyceny(10 / 20) == "drogo"
    assert M.etykieta_wyceny(20 / 20) == "odpowiednio"
    assert M.etykieta_wyceny(30 / 20) == "bardzo_tanio"
    assert M.etykieta_wyceny(25 / 20) == "atrakcyjnie"


def test_synektik_cz_do_prognozy():
    # s. 246: 2,5 mld zł / 180 mln zł = 13,88; wzrost 20–25 % > C/Z → atrakcyjnie
    w = M.wycena(2.5e9, 180e6, 0.20)
    assert round(w["cz"], 2) == 13.89 and w["etykieta"] == "atrakcyjnie"
    assert M.wycena(2.5e9, -1, 0.2) is None


def test_tabela_zwrotu_s248():
    # cena 100 zł, EPS 7,14 zł, wzrost 20 %: rok 8 — 25,59 zł i 117,82 zł łącznie; zwrot w trakcie 8. roku
    t = M.tabela_zwrotu(100, 7.14, 0.20)
    assert abs(t[7][1] - 25.59) < 0.01 and abs(t[7][2] - 117.82) < 0.02
    assert abs(t[9][2] - 185.38) < 0.05          # książka zaokrągla każdy rok
    assert M.rok_zwrotu(14, 0.20) == 8


def test_kanal_s234():
    # wartość 100 zł rośnie 20 % rocznie, kanał ±30 %, zakup po 130 zł → dół kanału przebija cenę zakupu po 3,4 roku
    k = M.kanal(130, 5.0, 0.20)          # EPS 5 × wzrost 20 = wartość 100 zł
    assert abs(k["wartosc"] - 100) < 1e-9 and abs(k["dol"] - 70) < 1e-9
    assert abs(k["lata_dol"] - 3.4) < 0.05
    assert abs(100 * 1.2 ** 4 - 207.36) < 1e-9


def _karta(rev, ebit, dyw, ceny=None, akcje=None, **m):
    lata = [f"{2019 + i}-12-31" for i in range(len(rev))]
    y = [[d, r, e * 0.8, None, None, e, 0, dv, (akcje or [None] * len(rev))[i]] for i, (d, r, e, dv) in enumerate(zip(lata, rev, ebit, dyw))]
    base = dict(mcap=1e9, price=100.0, ni_ttm=60e6, op_ttm=80e6)
    base.update(m)
    return dict(t="X", n="X", m=base, hist=dict(y=y, q=[]), ceny=ceny)


def test_spolka_wzorcowa_spelnia_metode():
    rev = [100 * 1.15 ** i for i in range(6)]
    ebit = [10 * 1.2 ** i for i in range(6)]
    ceny = dict(d=[str(i) for i in range(261)], c=[50 + i * 0.2 for i in range(261)])
    o = M.ocena(_karta(rev, ebit, [1] * 6, ceny), "GPW")
    assert [c["s"] for c in o["skaner"]] == ["ok"] * 4
    assert [c["s"] for c in o["historia"]] == ["ok"] * 4      # dźwignia: marża EBIT rośnie
    assert o["werdykt"] == "spelnia"


def test_strata_operacyjna_i_brak_dywidendy_odrzuca():
    rev = [100, 90, 95, 120, 110, 140]
    ebit = [5, -2, 3, 8, -4, 6]
    o = M.ocena(_karta(rev, ebit, [0, 0, 0, 0, 1, 1]), "GPW")
    assert dict((c["k"], c["s"]) for c in o["skaner"])["wyplaty"] == "nie"
    assert o["historia"][1]["s"] == "nie"
    assert o["werdykt"] == "odrzuc"


def test_usa_skup_liczy_sie_jako_wyplata():
    lata = [dict(dywidenda=0, skup=5)] * 4 + [dict(dywidenda=1, skup=0)]
    assert M.lata_wyplat(lata, "USA") == 5
    assert M.lata_wyplat(lata, "GPW") == 1


def test_na_akcje_uwzglednia_rozwodnienie():
    rev = [100, 110, 121, 133.1, 146.41, 161.051]
    o = M.ocena(_karta(rev, rev, [1] * 6, akcje=[10, 10, 10, 10, 10, 20]), "GPW")
    assert o["skaner"][0]["v"] < 0                             # przychody +10 %/r, ale liczba akcji ×2


def test_jednorazowy_zysk_normalizowany():
    lata = [dict(przychody=100, ebit=10, akcje=None)] * 6
    zysk, zrodlo, _, _ = M.domyslna_prognoza(dict(ni_ttm=50.0, op_ttm=10.0, mcap=100), lata, "GPW")
    assert abs(zysk - 8.1) < 1e-9 and "jednorazowe" in zrodlo


def test_nie_dowozi_trzy_kwartaly():
    q = [["2025-03-31", 100, 10], ["2025-06-30", 100, 10], ["2025-09-30", 100, 10], ["2025-12-31", 100, 10],
         ["2026-03-31", 90, 9], ["2026-06-30", 95, 11], ["2026-09-30", 80, 8], ["2026-12-31", 120, 12]]
    k = M.ocena(dict(m=dict(mcap=1), hist=dict(y=[], q=q)), "GPW")
    assert k["sprzedaz"][0]["s"] == "nie" and k["sprzedaz"][0]["v"] == [3, 4]
