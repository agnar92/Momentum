import spolki


def test_dolacz_nasdaq_uzupelnia_liste_po_kapitalizacji():
    fv = {"GOOGL": dict(ticker="GOOGL", marketCap=3_000_000, sector="Communication Services")}
    nq = {f"X{i}": dict(ticker=f"X{i}", marketCap=1_000, sector=None, price=10.0) for i in range(3000)}   # małe — poniżej progu
    nq.update({
        "GOOG": dict(ticker="GOOG", marketCap=2_900_000, sector="Technology", price=300.0),      # ta sama spółka (CIK) co GOOGL
        "V": dict(ticker="V", marketCap=600_000, sector="Consumer Cyclical", price=350.0),       # Nasdaq: zły sektor
        "NEW": dict(ticker="NEW", marketCap=9_000, sector="Technology", price=50.0),
        "BEZCIK": dict(ticker="BEZCIK", marketCap=20_000, sector="Technology", price=5.0),       # bez raportów SEC
    })
    mapa = {"GOOGL": 1, "GOOG": 1, "V": 2, "NEW": 3}
    profil = lambda ts: {"V": {"sector": "Financial Services", "forwardPE": 25.0, "currentPrice": 350.0}}   # noqa: E731
    out = spolki.dolacz_nasdaq(fv, nq, mapa, profil=profil, log=lambda *_: None)
    assert set(out) == {"GOOGL", "V", "NEW"}
    assert out["V"]["sector"] == "Financial" and out["V"]["forwardPE"] == 25.0
    assert [r["ticker"] for r in spolki.wybierz(out)] == ["GOOGL", "V", "NEW"]       # wszystkie sektory, próg 2 mld


def test_nie_akcja_wyrzuca_obligacje_zostawia_adr_i_jednostki():
    for n in ("Brookfield Infrastructure Corporation 5.000% Subordinated Notes due 2081", "Algonquin Power & Utilities Corp. 6.200% Fixed-to-Floating Subordinated Notes",
              "AGNC Investment Corp. Depositary Shares, each representing a 1/1000th interest in a share of 7.75% Series G Preferred Stock",
              "Core Scientific, Inc. Tranche 2 Warrants", "PPL Corporation 2026 Corporate Units", "Entergy New Orleans First Mortgage Bonds"):
        assert spolki.nie_akcja(n), n
    for n in ("Itau Unibanco Banco Holding SA American Depositary Shares (Each repstg 500 Preferred shares)", "MPLX LP Common Units Representing Limited Partner Interests",
              "Apple Inc. Common Stock", "Brookfield Renewable Partners L.P."):
        assert not spolki.nie_akcja(n), n
    fv = {"BIPJ": dict(ticker="BIPJ", marketCap=3_000), "A": dict(ticker="A", marketCap=30_000)}     # zapas z kart: obligacja z dawnej karty
    nq = {f"X{i}": dict(ticker=f"X{i}", marketCap=1_000, price=10.0) for i in range(3000)}
    nq["BIPJ"] = dict(ticker="BIPJ", nie_akcja=True, marketCap=0)
    assert set(spolki.dolacz_nasdaq(fv, nq, {}, log=lambda *_: None)) == {"A"}


def test_popraw_kapitalizacje():
    # WMB: Nasdaq 174 mld przy 1,22 mld akcji × 68,6 USD — Yahoo (86 mld) zgadza się z SEC, więc wygrywa; FOX (klasy) bez zmian
    fv = {"WMB": {"marketCap": 174_000, "mc_yf": 85_800, "price": 68.6},
          "FOX": {"marketCap": 38_300, "mc_yf": 26_700, "price": 60.0},
          "AAPL": {"marketCap": 3_000_000, "mc_yf": 3_010_000, "price": 200.0}}
    ex = {"WMB": {"shares": [["2025-02-01", 1.21e9], ["2026-10-30", 1.22e9]]}, "FOX": {"shares": [["2026-10-30", 2.1e8]]}}
    spolki.popraw_kapitalizacje(fv, ex, log=lambda *_: None)
    assert fv["WMB"]["marketCap"] == 85_800 and fv["FOX"]["marketCap"] == 38_300 and fv["AAPL"]["marketCap"] == 3_000_000
