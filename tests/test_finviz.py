import pytest
import requests

import spolki


class _Forbidden:
    status_code = 403
    text = ""

    def raise_for_status(self):
        raise requests.HTTPError("403 Forbidden")


def test_finviz_does_not_retry_forbidden_response(monkeypatch):
    calls = []
    sleeps = []
    logs = []

    def get(*args, **kwargs):
        calls.append((args, kwargs))
        return _Forbidden()

    monkeypatch.setattr(spolki.time, "sleep", lambda seconds: sleeps.append(seconds))

    with pytest.raises(requests.HTTPError):
        spolki.finviz(get=get, log=logs.append)

    assert len(calls) == 1
    assert sleeps == []
    assert any("403" in message for message in logs)


def test_dolacz_nasdaq_uzupelnia_liste_po_kapitalizacji():
    import spolki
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
