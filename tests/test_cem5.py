import datetime as dt

from momentum import cem5


def test_wybierz_kapitalizacja_sektory_10k_klasy():
    rows = [
        dict(t="A", n="Alfa", s="Technology", mc=500),
        dict(t="JPM", n="JPMorgan", s="Financial Services", mc=900),   # wykluczony sektor
        dict(t="XOM", n="Exxon", s="Energy", mc=800),
        dict(t="TSM", n="TSMC", s="Technology", mc=700),               # 20-F, bez 10-K
        dict(t="GOOGL", n="Alphabet", s="Communication Services", mc=600),
        dict(t="GOOG", n="Alphabet", s="Communication Services", mc=590),  # druga klasa akcji
        dict(t="B", n="Beta", s="Healthcare", mc=None),
        dict(t="C", n="Gamma", s="Industrials", mc=100),
    ]
    out = cem5.wybierz(rows, lambda t: t != "TSM", n=3)
    assert out == ["GOOGL", "A", "C"]


def test_pelne_miesiace():
    m = ["2026-10", "2026-11", "2026-12"]
    assert cem5.pelne_miesiace(m, dt.date(2026, 12, 21)) == ["2026-10", "2026-11"]
    # sobota 31 X 2026 — po ostatniej sesji październik jest pełny
    assert cem5.pelne_miesiace(["2026-09", "2026-10"], dt.date(2026, 10, 31)) == ["2026-09", "2026-10"]
    # sobota 24 X 2026 — sesje jeszcze będą
    assert cem5.pelne_miesiace(["2026-09", "2026-10"], dt.date(2026, 10, 24)) == ["2026-09"]
