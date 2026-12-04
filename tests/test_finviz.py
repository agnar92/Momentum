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
