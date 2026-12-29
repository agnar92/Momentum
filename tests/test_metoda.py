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


# ---- rozdział „Jak czytać raporty finansowe” (s. 255–266) ----
def _fin_karta(eq, zob_lub_aktywa=None, aobr=None, lc=None, cfo=None, capex=None, zysk=None):
    lata = [f"{2020 + i}-12-31" for i in range(6)]
    y = [[e, 100 + 10 * i, (zysk or [10] * 6)[i], None, None, 15 + i] for i, e in enumerate(lata)]
    serie = dict(ocf=dict(zip(lata, cfo or [12] * 6)), capex=dict(zip(lata, capex or [-2] * 6)),
                 assets={lata[-1]: zob_lub_aktywa}, eq={lata[-1]: eq}, aobr={lata[-1]: aobr}, lc={lata[-1]: lc})
    return dict(m={}, hist=dict(y=y, q=[], fin=M.wiersze_fin(lata, serie)))


def _kontrole(karta):
    return {c["k"]: c for c in M.sprawozdania(karta)["kontrole"]}


def test_bilans_przyklad_s265():
    bezpieczna = _kontrole(_fin_karta(eq=80_000, zob_lub_aktywa=100_000))["dlug_kapital"]
    ryzykowna = _kontrole(_fin_karta(eq=20_000, zob_lub_aktywa=100_000))["dlug_kapital"]
    assert abs(bezpieczna["v"] - 0.25) < 1e-9 and bezpieczna["s"] == "ok"
    assert abs(ryzykowna["v"] - 4.0) < 1e-9 and ryzykowna["s"] == "nie"


def test_plynnosc_biezaca_s266():
    c = _kontrole(_fin_karta(eq=1, zob_lub_aktywa=2, aobr=100_000, lc=80_000))["plynnosc"]
    assert abs(c["v"] - 1.25) < 1e-9 and c["s"] == "ok"


def test_zysk_bez_gotowki_i_fcf():
    k = _kontrole(_fin_karta(eq=1, cfo=[3, 4, 5, 6, 5, 6], capex=[-8] * 6))
    assert k["zysk_gotowka"]["s"] == "nie"                     # CFO ≈ połowa zysku netto
    assert k["fcf"]["s"] == "czesc" and k["fcf"]["v"] == -2     # ujemny FCF — „nie musi oznaczać problemów”
    k = _kontrole(_fin_karta(eq=1, cfo=[10, 12, 14, 16, 18, 20]))
    assert k["zysk_gotowka"]["s"] == "ok" and k["cfo_rosnie"]["s"] == "ok" and k["fcf"]["s"] == "ok"


def _wyplaty_karta(skup, dlug):
    k = _fin_karta(eq=1)
    for r, sk in zip(k["hist"]["y"], skup):
        r += [sk, 1]                                        # kolumny 6 (skup) i 7 (dywidendy)
    k["hist"]["q"] = [[r[0], None, None, None, None, d] for r, d in zip(k["hist"]["y"], dlug)]
    return _kontrole(k)["wyplaty_fcf"]


def test_wyplaty_z_fcf_czy_z_kredytu_s263():
    fcf = _kontrole(_fin_karta(eq=1))["fcf"]["v"]
    c = _wyplaty_karta([fcf - 2] * 6, [50] * 6)              # wypłaty < FCF → z wolnej gotówki
    assert c["s"] == "ok" and c["v"][0] < c["v"][1]
    c = _wyplaty_karta([fcf * 3] * 6, [50, 60, 80, 100, 120, 150])   # wypłaty 3× FCF, dług +100
    assert c["s"] == "nie" and c["v"][2] == 100
    c = _wyplaty_karta([fcf * 3] * 6, [50] * 6)              # wypłaty > FCF, dług bez zmian → z kasy
    assert c["s"] == "czesc"
    assert _kontrole(_fin_karta(eq=1))["wyplaty_fcf"]["s"] == "brak"   # brak danych o wypłatach


def test_rachunek_zyskow_ostatni_rok():
    r = M.sprawozdania(_fin_karta(eq=1))["rzis"]
    assert r["przychody"] == 150 and r["ebit"] == 20 and r["zysk"] == 10
    assert r["koszty"] == 130 and r["finanse_podatek"] == 10


def test_krotka_lista_wytyczne_z_ksiazki():
    # Synektik (s. 238): spełnia, marża rośnie; CFO poniżej zysku to tylko flaga dla AI — nie odsiewa
    w = dict(wd="spelnia", wr=[125.4, 128.6, 166.9, 446.9, 624.1, 681.6], h=["ok", "ok", "ok", "ok"], et="raczej_drogo", sp=0,
             fz=["nie", "nie", "ok", "czesc", "ok", "ok"], sz=["ok", "ok"])
    assert all(M.krotka(w).values())                                   # „raczej drogo” nie odsiewa — za jakość trzeba płacić (s. 223)
    assert not M.krotka(dict(w, fz=["ok", "ok", "ok", "nie", "ok", "ok"]))["dlug"]
    assert not M.krotka(dict(w, fz=["ok", "ok", "ok", "ok", "nie", "ok"]))["plynnosc"]
    assert M.krotka(dict(w, fz=["ok", "ok", "ok", "nd", "nd", "ok"]))["dlug"]   # spółki finansowe: nie dotyczy
    assert not M.krotka(dict(w, sz=["nie", "ok"]))["dowozi"]
    assert not M.krotka(dict(w, sz=["ok", "nie"]))["bez_przewart"]
    assert not M.krotka(dict(w, h=["ok", "ok", "czesc", "ok"]))["dzwignia"]


def test_krotka_lista_jedna_klasa_akcji():
    w = dict(wd="spelnia", wr=[1, 2, 3, 4, 5, 6], h=["ok", "ok", "ok", "ok"], et="odpowiednio", sp=0)
    rows = [dict(w, t="GOOG", n="Alphabet Inc", mc=1), dict(w, t="GOOGL", n="Alphabet Inc", mc=2), dict(w, t="X", n="X", mc=3, sp=1)]
    assert M.oznacz_krotka(rows) == 1
    assert [r["t"] for r in rows if r["kl"]] == ["GOOGL"]




def test_dywidenda_z_biezacego_roku_jak_myfund_s229():
    # DIG / VRC: dywidendy w latach 2023–2025 i w 2026 (jeszcze bez zamkniętego roku obrotowego) — MyFund liczy 4 lata
    y = [[f"{2020 + i}-12-31", 100 + i, 10, None, None, 12, 0, d, None] for i, d in enumerate([0, 0, 0, 5, 6, 7])]
    ltm = ["2026-09-30", 110, 13, 0, 8, None]
    k = dict(m=dict(mcap=1e9), hist=dict(y=y, q=[], ltm=ltm))
    assert M.ocena(k, "GPW")["skaner"][3]["v"] == 4
    k["hist"]["ltm"] = ["2026-03-31", 110, 13, 0, 8, None]          # tylko 3 miesiące po roku obrotowym — nie liczymy
    assert M.ocena(k, "GPW")["skaner"][3]["v"] == 3
    k["hist"]["ltm"] = ["2026-09-30", 110, 13, 0, 0, None]          # bez wypłaty w ostatnich 12 mies. — seria się nie przerywa
    assert M.ocena(k, "GPW")["skaner"][3]["v"] == 3


def _kwartaly(n, rev, op, ni=None, start=2016):
    """Kwartały [koniec, przychody, zysk netto, fcf, gotówka, dług, EBIT] od 03.`start`."""
    ends = [f"{start + k // 4}-{['03-31', '06-30', '09-30', '12-31'][k % 4]}" for k in range(n)]
    return [[e, rev(k), (ni or op)(k), None, None, None, op(k)] for k, e in enumerate(ends)]


def test_skaner_z_ostatnich_4_kwartalow_jak_myfund_s226():
    # s. 226–228: MyFund liczy dynamikę 5Y CAGR na „ostatni kwartał” — 4 ostatnie kwartały vs 4 kwartały sprzed 5 lat
    q = _kwartaly(24, lambda k: 100 * 1.02 ** k, lambda k: 10 * 1.03 ** k)
    c, na_akcje, zr = M.skaner_cagr({"q": q}, [], "przychody")
    assert zr == "ttm" and na_akcje is False and abs(c - (1.02 ** 4 - 1)) < 1e-9
    c, _, zr = M.skaner_cagr({"q": q}, [], "ebit")
    assert zr == "ttm" and abs(c - (1.03 ** 4 - 1)) < 1e-9
    # za mało kwartałów → lata obrotowe
    assert M.skaner_cagr({"q": q[-12:]}, [], "przychody")[2] == "lata"


def test_sprzedaz_patrzy_na_ebit_nie_zysk_netto_s259():
    # s. 259–260: „zysk netto spadł, to sprzedaję” mógłby być błędem (np. odsetki po przejęciu na kredyt) — rozwój śledzi EBIT
    q = _kwartaly(12, lambda k: 100 + k, lambda k: 10 + k, ni=lambda k: 10 - k)
    karta = {"m": {"mcap": 1e9}, "hist": {"q": q}}
    nd = M.ocena(karta, "GPW")["sprzedaz"][0]
    assert nd["s"] == "ok" and "EBIT" in nd["o"]
    q = _kwartaly(12, lambda k: 100 + k, lambda k: 10 - k)
    assert M.ocena({"m": {"mcap": 1e9}, "hist": {"q": q}}, "GPW")["sprzedaz"][0]["s"] == "nie"


def _kurs_seria(n, krok, start=100.0, wahanie=0.02):
    """Tygodniowy kurs: stały wzrost `krok` na tydzień z naprzemiennym wahaniem ±`wahanie`."""
    c, x = [], start
    for i in range(n):
        x *= 1 + krok + (wahanie if i % 2 else -wahanie)
        c.append(x)
    return {"c": c}


def test_trend_spadek_mierzony_zmiennoscia_i_rynkiem_s222():
    # spółka rośnie 4 lata, potem 12 tygodni spada o ~3 %/tydz. (≈ −30 %); spokojna spółka (zmienność ~14 %) → nienormalny spadek
    up = _kurs_seria(248, 0.01, wahanie=0.01)["c"]
    c = up + [up[-1] * (0.97 ** (i + 1)) for i in range(12)]
    rynek_spokoj = _kurs_seria(260, 0.002, wahanie=0.005)
    k = M.kurs({"c": c}, rynek_spokoj, "S&P 500")
    s, cz = M.trend_kursu(k)
    assert k["spada"] and k["od_szczytu"] < cz["prog_spadku"] and cz["spadek"] == "nie" and s == "nie"
    # ta sama spółka, ale rynek w bessie (−25 % od ponad 2 miesięcy) i spada mniej niż spółka (w jednostkach zmienności) → częściowo
    r = _kurs_seria(240, 0.002, wahanie=0.005)["c"]
    bessa = r + [r[-1] * (0.985 ** (i + 1)) for i in range(20)]
    k2 = M.kurs({"c": c}, {"c": bessa}, "S&P 500")
    assert k2["rynek"]["stan"] == "bessa" and M.trend_kursu(k2)[1]["spadek"] in ("ok", "czesc")
    # spółka zmienna (wahania ±12 %/tydz.): taki sam spadek mieści się w jej normie
    zm = _kurs_seria(248, 0.01, wahanie=0.12)["c"]
    c3 = zm + [zm[-1] * (0.97 ** (i + 1)) for i in range(12)]
    assert M.trend_kursu(M.kurs({"c": c3}, rynek_spokoj, "S&P 500"))[1]["spadek"] == "ok"


def test_trend_dlugi_3_i_5_lat():
    # kurs niżej niż 5 lat temu, choć wyżej niż 3 lata temu → brak długiego trendu
    c = [100 - i * 0.3 for i in range(150)] + [55 + i * 0.1 for i in range(110)]
    s, cz = M.trend_kursu(M.kurs({"c": c}))
    assert cz["dlugi"] == "nie" and s == "nie"


def test_regularnosc_ebit_od_pierwszego_zysku_po_stracie():
    # strata 2 lata temu w oknie, potem 4 lata rosnącego zysku → liczymy od pierwszego zysku
    rev = [100 * 1.15 ** i for i in range(6)]
    o = M.ocena(_karta(rev, [-1, -0.5, 5, 9, 12, 15], [1] * 6), "GPW")
    c = o["historia"][1]
    assert c["v"] == [3, 3] and "liczone od pierwszego zysku" in c["o"] and "2020" in c["o"]
    assert c["s"] in ("ok", "czesc")
    # tylko 3 lata zysku po stracie → nadal „nie”
    o = M.ocena(_karta(rev, [5, -1, -0.5, 9, 12, 15], [1] * 6), "GPW")
    assert o["historia"][1]["s"] == "nie" and "3 lat z zyskiem" in o["historia"][1]["o"]


def test_ruch_faza_i_akcje():
    """Twarde dane ruchu (etap 2 planu satelity): spokojny wzrost = faza wczesna, parabola + emisja = późna."""
    d = [f"2025-{1 + i // 5:02d}-{1 + (i % 5) * 5:02d}" for i in range(60)]
    spokojny = [100 * 1.004 ** i for i in range(60)]
    k = M.kurs({"d": d, "c": spokojny})
    hist = {"ltm": ["2026-09-30", 1, 1, None, None, 103], "y": [["2025-09-30", 1, 1, 1, 1, 1, 0, 0, 100]], "q": []}
    r = M.ruch({"ceny": {"d": d, "c": spokojny}, "hist": hist}, k, [])
    assert abs(r["akcje_rr"] - 0.03) < 1e-9   # 365 dni — bez przeliczania
    assert r["faza"] == "srodkowa" and r["pozne"] == [["emisja", r["akcje_rr"]]]
    hist["ltm"][5] = 100
    r = M.ruch({"ceny": {"d": d, "c": spokojny}, "hist": hist}, k, [])
    assert r["pozne"] == [] and r["fundamenty"] == "brak"
    parabola = [10] * 40 + [10 * 1.15 ** i for i in range(20)]
    k = M.kurs({"d": d, "c": parabola})
    r = M.ruch({"ceny": {"d": d, "c": parabola}, "hist": hist}, k, [])
    assert r["faza"] == "pozna" and {p[0] for p in r["pozne"]} >= {"od_dolka", "nad_sma40"}
    assert M.akcje_rr({"ltm": ["2026-09-30", 1, 1, None, None, 103], "y": [["2024-12-31", 1, 1, 1, 1, 1, 0, 0, 100]]}) is None
    # rok obrotowy kończy się w marcu: 6 miesięcy wstecz, zmiana przeliczona na 12 miesięcy
    v = M.akcje_rr({"ltm": ["2026-09-30", 1, 1, None, None, 102], "y": [["2026-03-31", 1, 1, 1, 1, 1, 0, 0, 100]]})
    assert abs(v - (1.02 ** (365 / 183) - 1)) < 1e-9


def test_roce_punkt_w_sprawozdaniach():
    from momentum import metoda
    k = {"m": {"roce": 0.3}, "hist": {}}
    c = {x["k"]: x for x in metoda.sprawozdania(k)["kontrole"]}["roce"]
    assert c["s"] == "ok" and c["v"] == 0.3
    k["m"]["roce"] = 0.2
    assert {x["k"]: x for x in metoda.sprawozdania(k)["kontrole"]}["roce"]["s"] == "nie"
    # bez m.roce: z ostatniego roku obrotowego EBIT ÷ (aktywa − zobowiązania krótkoterminowe)
    k = {"m": {}, "hist": {"y": [["2025-12-31", 100, 10, None, None, 60]], "fin": [["2025-12-31", None, None, 200, 100, None, 50, None, None, None]]}}
    c = {x["k"]: x for x in metoda.sprawozdania(k)["kontrole"]}["roce"]
    assert c["s"] == "ok" and abs(c["v"] - 60 / 150) < 1e-9
    k["sector"] = "Financial"
    assert {x["k"]: x for x in metoda.sprawozdania(k)["kontrole"]}["roce"]["s"] == "nd"


def test_dalsze_kontrole_sprawozdan():
    def rok(i, ni, fcf):
        return [f"{2020 + i}-12-31", 1000, ni, fcf, 20, 150, None, None, 100]
    karta = {"sector": "Technology", "m": {"interest_coverage": 50.0, "dlug_krotki": 0.1, "przejecia_3l": 0.3},
             "hist": {"y": [rok(0, 100, 120), rok(1, 100, 120), rok(2, -5, 120), rok(3, 100, 120), rok(4, 120, 120), rok(5, 120, 120)],
                      "q": [["2025-12-31", 300, 30, 30, 500, 100, 40], ["2026-03-31", 300, 30, 30, 500, 100, 40]]}}
    k = {c["k"]: c for c in M.sprawozdania(karta)["kontrole"]}
    assert len(k) == 18 and k["ohlson"]["s"] == "brak"   # brak bilansu w tych danych
    assert k["zysk_lata"]["s"] == "czesc" and k["zysk_lata"]["v"] == [4, 5]
    assert k["fcf_lata"]["s"] == "ok"
    assert k["marza_fcf"]["s"] == "ok" and k["sbc"]["s"] == "ok"        # 120 ÷ 1000 = 12 %, SBC 2 %
    assert k["pokrycie_odsetek"]["s"] == "ok" and k["dlug_netto_ebit"]["s"] == "ok"   # gotówka netto
    assert k["przejecia"]["s"] == "nie"
    karta["sector"] = "Financial"
    k = {c["k"]: c for c in M.sprawozdania(karta)["kontrole"]}
    assert k["pokrycie_odsetek"]["s"] == "nd" and k["marza_fcf"]["s"] == "nd" and k["zysk_lata"]["s"] != "nd"


def _smith_lata(roce=0.3, cfo=100.0, ebit=100.0, rev0=100.0, krok=10.0, rok0=2019):
    return [dict(rok=f"{rok0 + i}-12-31", przychody=rev0 + krok * i, ebit=ebit, cfo=cfo, roce=roce) for i in range(6)]


def test_smith_s123():
    ok = M.smith(_smith_lata(), "USA")
    assert ok["s"] is True and ok["roce"] and ok["przychody"] and ok["ocf"]
    assert M.smith(_smith_lata(roce=0.2), "USA")["s"] is False                   # ROCE poniżej 25 % w którymś roku
    assert M.smith(_smith_lata(krok=-1.0), "USA")["s"] is False                  # przychody nie rosną
    assert M.smith(_smith_lata(cfo=70.0), "USA")["s"] is False                   # OCF 70 < EBIT po podatku 79
    assert M.smith(_smith_lata(cfo=80.0), "USA")["s"] is True
    assert M.smith(_smith_lata()[1:], "USA")["s"] is None                        # tylko 5 lat: przychody niezdefiniowane, nie fałsz
    assert M.smith(_smith_lata(rok0=2014, cfo=71.0), "USA")["s"] is True         # FY2015–17: 35 % (65), FY2018–19: 21 % (79) → suma 353 ≤ 355
    assert M.smith(_smith_lata(cfo=70.0), "GPW")["s"] is None and M.smith(_smith_lata(), "GPW")["roce"] is None   # GPW bez oznaczenia (wytyczne USA)




def test_ohlson():
    x = dict(aktywa=100e6, zobowiazania=40e6, aobr=50e6, zob_kr=20e6, zysk=10e6, cfo=15e6)
    p = M.ohlson(x, dict(zysk=8e6))
    assert 0 < p < 0.05                                   # zdrowa spółka: bliskie zera
    zla = dict(aktywa=100e6, zobowiazania=130e6, aobr=20e6, zob_kr=60e6, zysk=-30e6, cfo=-10e6)
    assert M.ohlson(zla, dict(zysk=-20e6)) > 0.5          # ujemny kapitał, straty dwa lata, ujemne CFO
    assert M.ohlson(dict(x, cfo=None), dict(zysk=8e6)) is None


def test_szeroki_skaner_usa():
    """Skaner „rynek szeroki” USA: 8 twardych warunków (kapitalizacja ≥ 5 mld); GPW bez skanera; brak danych nie przechodzi, finanse „nd”."""
    zdrowa = dict(sector="Technology", m=dict(mcap=1e10, debt_assets=0.2, ocf_dlug=0.8, interest_coverage=20, rev_lata=[0.1, 0.12, 0.09, 0.2, 0.15],
                                                eps_growth_median5=0.12, eps_growth_observations=5))
    spr = dict(lata=[dict(plynnosc=1.4)], kontrole=[dict(k="ohlson", s="ok", v=0.01)])
    r = M.szeroki(zdrowa, spr, "USA")
    assert r["s"] is True and [c["s"] for c in r["kontrole"]] == ["ok"] * 8
    zly = dict(zdrowa, m=dict(zdrowa["m"], debt_assets=0.6))
    assert M.szeroki(zly, spr, "USA")["s"] is False
    brak = dict(zdrowa, m=dict(zdrowa["m"], eps_growth_observations=2))
    assert M.szeroki(brak, spr, "USA")["s"] is None
    fin = dict(zdrowa, sector="Financial", m=dict(zdrowa["m"], debt_assets=0.9))
    assert M.szeroki(fin, dict(lata=[], kontrole=[dict(k="ohlson", s="nd", v=None)]), "USA")["kontrole"][1]["s"] == "nd"
    mala = dict(zdrowa, m=dict(zdrowa["m"], mcap=3e9))
    assert M.szeroki(mala, spr, "USA")["s"] is False
    assert M.szeroki(zdrowa, spr, "GPW") == dict(s=None, kontrole=[])


def test_spolka_finansowa_bufor_i_stabilny_zysk_zamiast_nd():
    """Spółki finansowe nie przechodzą krótkiej listy „za darmo”: kapitał ÷ aktywa i stabilność zysku zamiast zadłużenia i płynności."""
    lata = [dict(rok=f"{r}-12-31", kapital=k, aktywa=100.0, zysk=z) for r, k, z in
            [(2020, 9, 10), (2021, 9, 11), (2022, 9, 12), (2023, 9, 8), (2024, 9, 9), (2025, 4, 10)]]
    assert M._bufor_kapitalu(lata)[:2] == ("nie", 0.04)
    assert M._bufor_kapitalu(lata[:-1])[0] == "ok"
    lata[-1]["kapital"] = 6
    assert M._bufor_kapitalu(lata)[0] == "czesc"
    assert M._bufor_kapitalu([dict(rok="2025-12-31", kapital=None, aktywa=1.0)])[0] == "brak"
    ost = lata[-5:]                                       # zysk 11, 12, 8, 9, 10 → jeden spadek o 33 %
    st, v, _ = M._stabilny_zysk(ost)
    assert st == "czesc" and abs(v - (8 / 12 - 1)) < 1e-12
    ost[3]["zysk"] = 5                                    # drugi spadek > 25 %
    assert M._stabilny_zysk(ost)[0] == "nie"
    ost[3]["zysk"] = -1                                   # strata
    assert M._stabilny_zysk(ost)[0] == "nie"
    assert M._stabilny_zysk([dict(zysk=1.0), dict(zysk=1.1), dict(zysk=1.2)])[0] == "ok"


def test_werdykt_usa_jakosc_bez_kursu_i_wyplat():
    ok = ["ok", "ok", "ok", "nie"]          # wypłaty „nie” nie blokują w USA
    war = dict(roic="ok", stale="ok", wzrost="brak")   # brak danych nie blokuje
    assert M.werdykt_usa(ok, 85, war) == "spelnia"
    assert M.werdykt_usa(ok, 65, war) == "obserwuj"
    assert M.werdykt_usa(["nie", "ok", "ok", "ok"], 90, war) == "spelnia"   # bez progu tempa — wolniejszy wzrost to „stabilna”
    assert M.typ_usa(["nie"]) == "stabilna" and M.typ_usa(["ok"]) == "wzrostowa"
    for k in M.JAKOSC_WARUNKI:   # ROIC < 8 %, zwrot nietrwały, zysk lub przychody spadają — nie jest jakościowa
        assert M.werdykt_usa(ok, 95, dict(war, **{k: "nie"})) == "obserwuj"
    assert M.werdykt_usa(ok, 90, ["ok", "brak", "ok"]) == "spelnia"       # lista jw z wiersza skanera
    assert M.werdykt_usa(["ok", "ok", "nie", "ok"], 90, war) == "odrzuc"     # kapitalizacja
    assert M.werdykt_usa(ok, None, war) == "odrzuc"
    assert M.jakosc({"m": {}, "hist": {}}, {"lata": [], "kontrole": []}, None, None, "GPW") is None


def test_percentyl_interpolacja_i_remisy():
    b = [float(i) for i in range(21)]
    assert M.percentyl(-1, b) == 0 and M.percentyl(25, b) == 100
    assert M.percentyl(2.5, b) == 12.5
    assert M.percentyl(0, [0.0] * 5 + [float(i) for i in range(1, 17)]) == 10.0   # remis 5 progów = środek przedziału


def test_ocen_jakosc_filary_kierunek_i_status():
    progi = {"zw": {k: [float(i) for i in range(21)] for k, _, d in M.JAKOSC_WSK["zw"] if d in (1, -1)}}
    progi["zw"]["_kompozyt"] = [5.0 * i for i in range(21)]
    wsk = [dict(k=k, f=f, v=None) for k, f, _ in M.JAKOSC_WSK["zw"]]
    ust = dict(gpa=15.0, roic=15.0, lata_roic=10.0, stab_gm=5.0, wzrost5=10.0, wzrost10=10.0, accruals=5.0, cfo_ni=15.0,
               dlug_aktywa=5.0, zm_roa=5.0, akcje=5.0, wyplaty="ok")
    for w in wsk:
        w["v"] = ust.get(w["k"])
    o = M.ocen_jakosc(dict(grupa="zw", wsk=wsk, flagi=[]), progi)
    p = {w["k"]: w["p"] for w in o["wsk"]}
    assert p["gpa"] == 75 and p["stab_gm"] == 75 and p["wyplaty"] == 100      # „mniej lepiej” odwrócone, status wprost
    assert o["filary"]["rentownosc"] == 75 and o["filary"]["alokacja"] == 87.5
    assert o["kompozyt"] is not None and o["wynik"] == o["kompozyt"]
    assert M.ocen_jakosc(dict(grupa="zw", wsk=wsk[:3], flagi=[]), progi)["wynik"] is None    # za mało filarów


def test_progi_jakosci_osobno_dla_finansowych():
    jk = [dict(grupa="zw", wsk=[dict(k="gpa", f="rentownosc", v=float(i)), dict(k="roic", f="rentownosc", v=float(i))], flagi=[]) for i in range(40)]
    pr = M.progi_jakosci(jk)
    assert pr["zw"]["gpa"][0] == 0 and pr["zw"]["gpa"][-1] == 39 and len(pr["zw"]["gpa"]) == 21
    assert "roe" not in pr["fin"]


def test_beneish_neutralny_przy_braku_danych():
    r = dict(rev=100.0, nal=10.0, assets=200.0, aobr=50.0, ppe=50.0, zob=100.0, gm=None, da=None, sga=None, ni=10.0, ocf=10.0)
    m = M.beneish(r, dict(r))
    assert abs(m - (-4.84 + 0.920 + 0.528 + 0.404 + 0.892 + 0.115 - 0.172 - 0.327)) < 1e-12
    assert M.beneish(r, dict(r, ppe=None)) is None



def test_flaga_beneish_tylko_bez_pokrycia_w_gotowce():
    # M-score nagradza szybki wzrost sprzedaży — flaga dopiero, gdy zysk nie ma pokrycia w gotówce (sprawdzone na kartach USA)
    import glob
    import json
    wysokie = 0
    for plik in glob.glob("docs/data/spolki/*.json"):
        jk = (json.load(open(plik, encoding="utf-8")).get("metoda") or {}).get("jakosc")
        if not jk:
            continue
        w = {x["k"]: x["v"] for x in jk["wsk"]}
        papierowy = (w.get("cfo_ni") is not None and w["cfo_ni"] < M.FLAGA_BENEISH_CFO) or (w.get("accruals") is not None and w["accruals"] >= M.FLAGA_BENEISH_AKR)
        if w.get("beneish") is not None and w["beneish"] > M.FLAGA_BENEISH:
            wysokie += 1
            assert ("beneish" in jk["flagi"]) == papierowy, plik
        else:
            assert "beneish" not in jk["flagi"], plik
    assert wysokie > 0


def test_warunki_jakosci_roic_stale_wzrost():
    w = [dict(k="roic", v=0.07), dict(k="lata_roic", v=0.9), dict(k="wzrost5", v=0.03), dict(k="ebit_ps", v=-0.01),
         dict(k="roe", v=0.12), dict(k="lata_roe", v=0.7), dict(k="eps_ps", v=0.05)]
    assert M.warunki_jakosci("zw", w) == dict(roic="nie", stale="ok", wzrost="nie")
    assert M.warunki_jakosci("fin", w) == dict(roic="ok", stale="nie", wzrost="ok")
    assert M.warunki_jakosci("zw", []) == dict(roic="brak", stale="brak", wzrost="brak")


def test_oczekiwany_zwrot_i_krotka_usa():
    # FCF na akcję 1 → 1,1 → 1,21; kurs 20 → P/FCF ≈ 18, a historia notowań przy P/FCF ≈ 25 (mnożnik ma pole do wzrostu)
    y = [[f"{2016 + i}-12-31", 100.0 * 1.1 ** i, None, 1.1 ** i] + [None] * 4 + [1.0] for i in range(9)]
    d = [f"20{22 + i // 52}-{min((i % 52) // 4 + 1, 12):02d}-15" for i in range(5 * 52)]
    k = {"m": {"mcap": 20.0, "price": 20.0}, "hist": {"y": y}, "ceny": {"d": d, "c": [25.0 * 1.1 ** (i / 52) for i in range(len(d))]}}
    z = M.oczekiwany_zwrot(k, 0.1)
    assert abs(z["g5"] - 0.1) < 1e-9 and abs(z["g"] - 0.07) < 1e-9          # 10 % wygasa do PKB: (10 % + 4 %) ÷ 2
    assert 0 < z["zm"] <= M.ZWROT_MNOZNIK_MAX and abs(z["er"] - (z["fy"] + z["g"] + z["zm"])) < 1e-12
    assert M.oczekiwany_zwrot(k, None)["er"] == z["er"]                          # bez 5 lat wzrostu (wydzielona spółka) też liczymy
    assert M.oczekiwany_zwrot(dict(k, hist={"y": y[-3:]}), None) is None          # za krótka historia (3 lata)
    w = dict(jk=[80] * 6, wd="spelnia", sz=["ok", "ok"])
    assert M.krotka(dict(w, oz=0.12))["zwrot"] and not M.krotka(dict(w, oz=0.08))["zwrot"] and not M.krotka(dict(w, oz=None))["zwrot"]


def test_beta_tygodniowa_do_sp500():
    import math
    d = [f"w{i:03d}" for i in range(150)]
    m = [100 * math.exp(0.01 * math.sin(i)) for i in range(150)]
    s = [50 * (m[i] / m[0]) ** 2 for i in range(150)]   # zwroty ≈ 2 × zwroty indeksu
    b = M.beta({"d": d, "c": s}, {"d": d, "c": m})
    assert 1.9 < b < 2.1
    assert M.beta({"d": d[:50], "c": s[:50]}, {"d": d, "c": m}) is None   # za krótka historia (< 2 lat)
    assert M.beta({"d": d, "c": s}, None) is None


def test_raporty_najblizszy_termin():
    import datetime as dt
    from momentum import raporty as R
    d = dt.date(2026, 12, 18)
    ts = lambda s: int(dt.datetime.fromisoformat(s + "T12:00:00+00:00").timestamp())  # noqa: E731
    assert R.nastepny((ts("2027-01-27"), ts("2026-10-28")), True, dzis=d) == ["2027-01-27", "szac"]          # Start = następny raport
    assert R.nastepny((None, ts("2027-01-20")), False, dzis=d) == ["2027-01-20", "potw"]
    # Yahoo zna tylko miniony raport → termin ustawowy: kwartał do 31.12 = koniec roku obrotowego → 10-K w 60 dni
    assert R.nastepny((None, ts("2026-10-28")), True, "2026-09-30", "2025-12-31", "USA", d) == ["2027-03-01", "termin"]
    assert R.nastepny(None, None, "2026-09-30", "2026-06-30", "USA", d) == ["2027-02-09", "termin"]           # 10-Q: 40 dni
    assert R.nastepny(None, None, "2026-09-30", "2025-12-31", "GPW", d) == ["2027-04-30", "termin"]           # roczny: 4 miesiące
    assert R.termin(dt.date(2027, 6, 30), 12, "GPW") == dt.date(2027, 9, 30)                                     # półroczny: 3 miesiące
    assert R.termin(dt.date(2027, 3, 31), 12, "GPW") == dt.date(2027, 5, 30)                                     # kwartalny: 60 dni
    assert R.okresy({"q": [["2026-09-30"], ["2028-03-31"]], "y": [["2025-12-31"]]}, d) == dict(ostatni_okres="2026-09-30", koniec_roku="2025-12-31")
    assert R.nastepny(None, None, None, None, "USA", d) is None


def test_korelacje_pary():
    from momentum import korelacje
    d = [f"2025-{i:03d}" for i in range(60)]
    z = [(i % 3) - 1 for i in range(60)]

    def seria(f):
        c, out = 100.0, []
        for x in z:
            c *= 1 + f(x) * 0.01
            out.append(c)
        return {"d": d, "c": out}
    p = korelacje.pary({"A": seria(lambda x: x), "B": seria(lambda x: 2 * x), "C": seria(lambda x: -x), "D": {"d": d[:10], "c": list(range(1, 11))}})
    assert p == {"A": [["B", 1.0]], "B": [["A", 1.0]]}       # C odwrotnie (−1), D za krótka historia


def test_kat_linii():
    c = [10 * 1.02 ** i for i in range(40)]
    assert abs(M.kat_linii({"c": c}) - 0.02) < 1e-9
    assert M.kat_linii({"c": c[:29]}) is None and M.kat_linii(None) is None


def test_beta_mies():
    import datetime as dt
    d0 = dt.date(2021, 1, 4)
    d = [(d0 + dt.timedelta(days=7 * i)).isoformat() for i in range(160)]
    kon = {}
    for x in d:
        kon.setdefault((dt.date.fromisoformat(x) + dt.timedelta(days=4)).isoformat()[:7], len(kon))
    ix, sp = [100.0], [100.0]
    for i in range(1, len(kon)):
        r = 0.01 * ((i % 5) - 2)
        ix.append(ix[-1] * (1 + r))
        sp.append(sp[-1] * (1 + 1.5 * r))
    nr = [kon[(dt.date.fromisoformat(x) + dt.timedelta(days=4)).isoformat()[:7]] for x in d]
    c, i = {"d": d, "c": [sp[n] for n in nr]}, {"d": d, "c": [ix[n] for n in nr]}
    assert abs(M.beta_mies(c, i) - 1.5) < 1e-9
    assert M.beta_mies({"d": d[:90], "c": c["c"][:90]}, i) is None      # poniżej 24 miesięcznych zmian
    assert M.beta_mies(c, None) is None


def test_znacznik_rentownej_ktora_malo_inwestuje():
    def karta(ebit, aktywa, sektor="Technology"):
        lata = ["2024-12-31", "2025-12-31"]
        return dict(sector=sektor, ri=[0, 0], hist=dict(
            y=[[d, 100, 10, 5, 0, ebit] for d in lata],
            fin=[[lata[0], 1, 1, 100, 50], [lata[1], 1, 1, aktywa, 50]]))
    karty = [karta(i, 100 + i) for i in range(1, 21)] + [karta(40, 90), karta(40, 90, "Financial")]
    assert M.oznacz_rentowne(karty) == 1
    assert karty[20]["ri"] == [0.8, -0.1]
    assert all("ri" not in k for k in karty[:20] + karty[21:])
