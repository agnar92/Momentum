# Przekazanie (etap 177 WYKONANY)

Wyniki: `wyniki/r227_etap177.md`. Panel: `python3 dane/d119_panel.py` (ok. 5 min, nie jest w repo). Test: `dane/d124_test.py`, kontrole `dane/d125_kontrola_testu.py`.
Otwarte: przeliczyć reguły ze strony (🏰 Buffett, Siła) na nowych danych — decyzja użytkownika.

---
## Poprzednie przekazanie
# Przekazanie do nowej sesji (etap 177 — badanie fundamentów od nowa)

## Prośba usera (dosłownie)
„No to badałeś i nagle wychodzi że ROIC nie działa. To jak ty badałeś te fundamenty. Zrób to porządnie”
Pytanie stojące za tym (etap 174): które wskaźniki fundamentalne lub ich zestawy pomagają wybierać spółki i zarabiać więcej niż S&P 500.
Zasady: check only (nic na stronie), odpowiedzi prostym polskim, krzywe kapitału z obsunięciem, uczciwie o niepewności.
Nie obiecywać zwycięzcy. Nie pobierać nic z EODHD. Danych badawczych nie trzymać tylko na dysku sesji (commit do `research/dane/`).

## Co poszło źle (nie powtórzyć)
1. 47 905 zestawów puszczonych PRZED kontrolą danych wejściowych.
2. `cechy174.parquet`: brak części tagów długu (zamienne, senioralne…) → zawyżony ROIC (RHT 2016 6,88 zamiast 0,21). Wszystkie cechy z długiem w 174 są podejrzane.
3. `uniwersum.parquet`: 46 błędnych wpisów, brak Visy / Alphabetu / Disneya; `uniwersum174.parquet` poprawione częściowo (liczba akcji V / GOOGL wpisana ręcznie, Mylan 2020 podwójnie). Etapy 133–173 liczone na starym.
4. Po etapie 174 napisano „ROIC działa w każdym układzie” — po poprawce neutralnie sektorowo 13,7 % (przewaga znika).

## Plan (zapisać protokół w `research/protokol.md` przed uruchomieniem)
A. Kontrola danych: przychody, EBIT, zysk, dług, gotówka, kapitał vs niezależne źródło (yfinance, ostatnie 4 lata; `docs/data/spolki` ma inny kod ekstrakcji); tożsamości bilansowe; skoki rok do roku (dług znika przy kosztach odsetek); skoki kapitalizacji bez ruchu ceny; 2026 top 500 vs `docs/data/lista.json`. Progi zgodności z góry; bez przejścia kontroli nie testować.
B. Jedna czysta ekstrakcja (kwartalna + roczna, wszystkie klucze, PIT wg daty złożenia) zamiast 174 (roczna) i 175 (kwartalna) osobno.
C. Test: wszystkie spółki (kwintyle / Fama-MacBeth), nie tylko top 20; neutralnie sektorowo i z kontrolą wielkości; 4 terminy przeglądu uśrednione; wybór na 2012–18, sprawdzian 2019–26; poprawka na wielokrotne testy; definicje ustalone z góry (np. ROIC z odejmowaniem gotówki i bez).

## Stan wyników
- Etapy 174–176: `research/wyniki/r224_etap174.md`, `r225_etap175.md`, `r226_etap176.md`; wpisy w CLAUDE.md i `rejestr.csv` (do R232).
- ROIC po poprawce: 20 z 500 rocznie 17,9 % vs SPY 14,2 %; neutralnie sektorowo 13,7 %; ROIC + wypłaty + mniej akcji 18,9 %; ze 100 największych 16,6 % (bez MSFT/NVDA/AAPL 14,7 %).

## Kod i dane (`research/dane/`)
`d102` (roczne SEC + uniwersum174), `d103` (cechy174), `d104` (silnik testu: `przygotuj`, `bieg`, `topn`, `opis`), `d108` (kwartalne SEC → `sec_kwartalne175.parquet`), `d109` (cechy175, ~100 s na 4 rdzeniach), `d110` (test kwartalny), `ceny_m.parquet`, `splity.parquet`, `spy_miesieczne_2004.csv`. SEC User-Agent: `research kontakt@example.com`.

## Git
Gałąź `claude/sweet-thompson-rnunl4`, otwarty PR agnar92/Momentum#593 (push go aktualizuje).
