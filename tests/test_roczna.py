import copy

from momentum import roczna as R


def _karta(rev, ebit, q=(), dyw=1, t="X"):
    lata = [f"{2020 + i}-12-31" for i in range(len(rev))]
    y = [[d, r, e * 0.8, None, None, e, 0, dyw, 10] for d, r, e in zip(lata, rev, ebit)]
    return dict(t=t, n=t, m=dict(mcap=1e9, price=100.0, ni_ttm=60e6, op_ttm=80e6), hist=dict(y=y, q=list(q), ltm=["2026-09-30", 1, 1, 0, 0, 10]), ceny=None)


ROSNIE = ([100 * 1.15 ** i for i in range(6)], [10 * 1.2 ** i for i in range(6)])


def test_karta_roczna_bez_pozniejszych_kwartalow():
    k = _karta(*ROSNIE, q=[["2025-12-31", 50, 5, 5, 1, 1, 6], ["2026-03-31", 1, -5, -5, 1, 1, -6]])
    przed = copy.deepcopy(k)
    r = R.karta_roczna(k)
    assert [x[0] for x in r["hist"]["q"]] == ["2025-12-31"] and r["hist"]["ltm"] == ["2026-09-30", None, None, 0, 0]
    assert k == przed
    assert R.karta_roczna(dict(k, hist=dict(y=[], q=[]))) is None


def test_gpw_statusy():
    malejace = ([200, 190, 180, 170, 160, 150], ROSNIE[1])
    wolne = ([100, 101, 102, 103, 104, 105], [10, 10.1, 10.2, 10.3, 10.4, 10.5])
    strata = (ROSNIE[0], [10, 11, 12, 13, 14, -5])
    o = R.oceny([_karta(*ROSNIE, t="A"), _karta(*malejace, t="B"), _karta(*wolne, t="C"), _karta(*strata, t="D")], "GPW")
    assert {t: v["s"] for t, v in o.items()} == {"A": "ok", "B": "sprawdz", "C": "nie_dokupuj", "D": "sprawdz"}
    assert o["A"]["r"] == "2025-12-31"
    assert [round(v, 6) for v in o["A"]["w"]] == [0.15, 0.2]


def test_dywidenda_z_biezacego_roku_liczy_sie():
    k = _karta(*ROSNIE)
    for i, r in enumerate(k["hist"]["y"]):
        r[7] = 1 if i >= 3 else 0                                       # 3 lata z dywidendą …
    assert R.oceny([dict(k, hist=dict(k["hist"], ltm=None))], "GPW")["X"]["s"] == "nie_dokupuj"
    k["hist"]["ltm"] = ["2026-09-30", 1, -9, 0, 5, 99]                  # … i czwarta wypłacona już w tym roku; słaby kwartał bez wpływu
    assert R.oceny([k], "GPW")["X"]["s"] == "ok"


def test_kurs_nie_zmienia_oceny_gpw():
    spada = dict(d=[str(i) for i in range(261)], c=[200 - i * 0.7 for i in range(261)])
    assert R.oceny([dict(_karta(*ROSNIE), ceny=spada)], "GPW")["X"]["s"] == "ok"


def test_usa_statusy():
    def jk(wynik, flagi=(), cfo=1.1, akr=0.0):
        return dict(wynik=wynik, flagi=list(flagi), wsk=[dict(k="cfo_ni", v=cfo), dict(k="accruals", v=akr)])
    assert R.status_usa(jk(90), "spelnia") == "ok"
    assert R.status_usa(jk(90, ["beneish"]), "spelnia") == "nie_dokupuj"
    assert R.status_usa(jk(90, cfo=0.7), "spelnia") == "nie_dokupuj"      # zysk bez pokrycia w gotówce
    assert R.status_usa(jk(90, akr=0.05), "spelnia") == "nie_dokupuj"
    assert R.status_usa(jk(70), "obserwuj") == "nie_dokupuj"
    assert R.status_usa(jk(49.9), "odrzuc") == "sprawdz"
    assert R.status_usa(jk(None), "odrzuc") == "brak" and R.status_usa(None, "odrzuc") == "brak"
