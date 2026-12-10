"""Składy indeksów USA do filtra Momentum (użytkownik, grudzień 2026: „Momentum dla USA … sam elementy z indeksu nasdaq100 lub sp500, daj mi przełączyć”).
S&P 500 — tabela na Wikipedii, Nasdaq-100 — api.nasdaq.com (to samo źródło co lista spółek). Zapis: <katalog>/indeksy_usa.json {sp500: [...], nasdaq100: [...], data}.
Brak danych nie zatrzymuje reszty: zostaje poprzedni plik.

    python -m momentum.skladniki docs/data
"""
import json
import os
import re
import sys
from datetime import date

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; fundamenta)", "Accept": "application/json, text/html"}


def _t(s):
    return s.strip().upper().replace(".", "-").replace("/", "-")


def sp500(html):
    """Symbole z tabeli #constituents (pierwsza kolumna każdego wiersza)."""
    i = html.find('id="constituents"')
    if i < 0:
        raise ValueError("brak tabeli constituents")
    tab = html[i:html.find("</table>", i)]
    out = []
    for tr in re.findall(r"<tr.*?</tr>", tab, flags=re.S):
        td = re.findall(r"<td.*?</td>", tr, flags=re.S)
        if td:
            s = _t(re.sub(r"<.*?>", "", td[0]))
            if re.fullmatch(r"[A-Z0-9-]{1,6}", s):
                out.append(s)
    return out


def nasdaq100(js):
    return [_t(x["symbol"]) for x in ((js.get("data") or {}).get("data") or {}).get("rows") or [] if x.get("symbol")]


def pobierz(katalog, log=print):
    import requests
    plik = os.path.join(katalog, "indeksy_usa.json")
    stare = {}
    if os.path.exists(plik):
        with open(plik) as fh:
            stare = json.load(fh)
    out = dict(stare)
    for klucz, funkcja, url, min_n in (
            ("sp500", lambda r: sp500(r.text), "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", 450),
            ("nasdaq100", lambda r: nasdaq100(r.json()), "https://api.nasdaq.com/api/quote/list-type/nasdaq100", 90)):
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            lista = sorted(set(funkcja(r)))
            if len(lista) < min_n:
                raise ValueError(f"tylko {len(lista)} symboli")
            out[klucz] = lista
        except Exception as e:  # noqa: BLE001 — brak składu nie może zatrzymać danych spółek
            log(f"skladniki: {klucz} — {e}; zostaje poprzedni plik")
    out["data"] = date.today().isoformat()
    with open(plik, "w") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    log(f"skladniki: S&P 500 {len(out.get('sp500', []))}, Nasdaq-100 {len(out.get('nasdaq100', []))}")
    return out


if __name__ == "__main__":
    pobierz(sys.argv[1] if len(sys.argv) > 1 else "docs/data")
