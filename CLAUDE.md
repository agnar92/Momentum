# CLAUDE.md

## Co to jest

**Fundamenta** — statyczna strona (`docs/`, GitHub Pages) z własną metodą inwestycyjną użytkownika (rozdział książki „Inwestowanie aktywne w praktyce”, s. 221–266; „nasz święty gral” — nie zastępować reguł backtestami ani metodami innych autorów). Uniwersum: GPW (WIG20 + mWIG40 + sWIG80) i wszystkie akcje USA o kapitalizacji ≥ 2 mld USD, wszystkie sektory. Dane odświeżane co tydzień. Tylko informacyjnie, nie porada inwestycyjna. Kod, komentarze, UI i komunikaty po polsku.

## Kod

- `momentum/metoda.py` = `docs/js/metoda.js` + `docs/js/silnik.js` — **trzymać zsynchronizowane** (test `tests/js/silnik.test.js` przelicza każdą kartę w `docs/data` i porównuje z `k.metoda`).
- `spolki.py` (USA: lista Nasdaq, SEC XBRL, yfinance) i `gpw.py` (biznesradar + yfinance) zapisują karty `docs/data/spolki/<T>.json`, `docs/data/gpw/spolki/<T>.json` oraz `lista.json` / `gpw.json`; `python -m momentum.metoda docs/data` przelicza metodę lokalnie bez pobierania.
- Kalendarz raportów (`kalendarz.html`, `js/kalendarz.js`): `m.raport` = [data, „potw” | „szac” | „termin”] z `momentum/raporty.py` — najpierw Yahoo `earningsTimestampStart` (następny raport; `earningsTimestamp` to zwykle ostatni), inaczej termin ustawowy od ostatniego okresu w `hist` (USA 10-Q 40 dni / 10-K 60 dni; GPW kwartał 60 dni, półrocze 3 mies., rok 4 mies.); `metoda.przelicz` liczy termin od nowa. W wierszu listy `rd`, `rs`. Cache GPW v4.
- Korelacja kursów (`momentum/korelacje.py`, w `metoda.przelicz`): tygodniowe zmiany z 2 lat między spółkami nie-„odrzuć”, pary ≥ 0,7 (bez drugiej klasy akcji tej samej firmy) → `kr` w wierszu listy; skaner pokazuje „↔ T r”, czerwono gdy druga spółka jest w portfelu. Tylko informacja.
- Strategia CEM5 (strona Momentum, użytkownik, grudzień 2026 — reguły z testu historycznego, nie zmieniać progów ani nie dodawać warunków): `momentum/cem5.py` (w `spolki.py` po `metoda.przelicz`) zapisuje `docs/data/cem5.json` — miesięczne zamknięcia skorygowane (yfinance, 8 lat, bez bieżącego miesiąca) 100 największych spółek USA z 10-K, bez sektorów Financial, Basic Materials, Energy, Utilities, Real Estate (uniwersum ustalane raz w roku), plus SPY. `docs/js/cem5.js` (testy `tests/js/cem5.test.js`): (1) zamknięcie < SMA10 → sprzedaj; (2) zakupy tylko przy SPY > SMA12; (3) R6 > 30 % i zamknięcie > SMA10, malejąco po R6, do 5 pozycji po 1/5 portfela (≤ gotówka), koszt 0,1 %. `js/cem5-widok.js` pokazuje portfel modelowy z symulacji, sygnały i kandydatów. Nie dodawać: SMA 40 tyg., trailing / stopy, ranking zwrot ÷ zmienność, filtry zmienności; wariant 6 pozycji + sprzedaż połowy przy SPY < SMA12 tylko za zgodą.
- Lista „top 10 wzrostów w 6 miesięcy” na stronie Momentum (użytkownik, grudzień 2026, po testach w `research/`, etapy 189–192; osobno od CEM5): USA domyślnie spółki ≥ 10 mld USD z betą < 2 (`PRZ.duzaUSA`; `bt` w wierszu listy = `metoda.beta_mies`, 60 mies. do S&P 500, min. 24, brak bety = odpada), malejąco po zwrocie z 6 miesięcy, bez innych warunków. Po wyborze indeksu w polu — poprzednia lista (składniki, 3 m > 0, 12 m > +20 %, bez bety). GPW bez zmian.
- Karta: `m` (metryki; pola, których nic nie czyta, są w `ocena.M_NIEUZYWANE` i nie trafiają do plików), `hist {q, y, fin, ltm}`, `ceny`, `metoda`.
- Frontend: zwykły HTML/CSS/JS bez builda. Klucze localStorage zaczynają się od `fundamenta_`; ustawienia urządzenia dopisać do `KOPIA.USTAWIENIA`, nowe klucze danych — reguła scalania w `KOPIA.polacz`, klucze tylko-AI do `KLUCZE_AI`.
- Synchronizacja przez tajny GitHub Gist (okno ⇅ w `kopia.js`): plik `fundamenta-dane.json`, token i ID w `fundamenta_gist` — tylko na urządzeniu, `zbierz` go pomija; wysyłka = `KOPIA.doWyslania` (gist + to urządzenie, wygrywa urządzenie), pobranie = `importuj`.
- Tagi skryptów i stylów zostawić jako zwykłe `src="js/x.js"` (deploy dopisuje `?v=<commit>` przez sed).
- USA (grudzień 2026, `PLAN_JAKOSC_USA.md`): werdykt = ocena jakości z literatury (`metoda.jakosc` = `SILNIK.jakosc`): 6 filarów, percentyle w uniwersum USA (progi w `docs/data/jakosc_progi.json`, osobno spółki finansowe), czerwone flagi nie odcinają — trafiają do promptu AI („[klucz] …” w wyjaśnieniu flag), „groźne” od AI = flaga potwierdzona, wyklucza z krótkiej listy (`AI.flagiJakosci`); „Jakościowa” = wynik ≥ 80 (`JAKOSC_SPELNIA`; w skanerze pole „Jakość”, `PROGI.USA.jakosc`) + warunki `jk.war` (roic: ROIC 3 l ≥ 8 % / ROE ≥ 10 %; stale: tak w ≥ 80 % lat; wzrost: przychody i zysk na akcję 5 l > 0; brak danych nie blokuje) — bez kursu i wypłat; etykieta `typ_usa`: „wzrostowa” (≥ 10 %/rok) lub „stabilna”. Punktowane są tylko wskaźniki z wieloletnich badań powtórzonych poza próbą, indeksów jakości (S&P 500 Quality, MSCI Quality) i książek inwestorów z wynikami (kierunek 0 = informacja). Bezpieczeństwo ma betę do S&P 500 (`metoda.beta`, tygodniowo, 5 l, z `indeksy.json`). Wycena USA (`metoda.oczekiwany_zwrot` = `SILNIK.oczekiwanyZwrot`): oczekiwany zwrot = stopa FCF (średni FCF/akcję z 3 l ÷ kurs; spółki finansowe: zysk netto i C/Z; brak liczby akcji w raportach → dzisiejsza z kapitalizacji ÷ kurs) + wzrost przychodów (niższy z CAGR 5 l i 3 l) wygasający do PKB 4 % + zmiana P/FCF do mediany spółki z notowań (10 l, ±5 %); krótka lista ≥ 10 %, bez wyceny nie wchodzi (`ZWROT_MIN`, w skanerze `PROGI.USA.zwrot`), sygnał sprzedaży < 4 %; reguła C/Z z książki w USA tylko informacyjnie. Wiersz listy: `jw` (warunki), `oz` (oczekiwany zwrot). Kolumny `hist.y` 14–16 = R&D, SG&A, D&A; cache SEC v16. AI dla USA (`AI.ustawRynek`): teza, przewaga, produkt, co złamie tezę. GPW zostaje przy metodzie z książki, nie zmieniać.
- Analiza miękka: decyzje kroku 5 w `d` — „ja” (Twoja), „auto” (pewne „nie” AI), „zb” (przyjęta zbiorczo sugestia AI: `AI.przyjmijSugestie`, przycisk w skanerze i na karcie; idzie za nową odpowiedzią AI, „zmień” na karcie).
- Odpowiedzi AI wklejane jako JSON w przeglądarce; AI odpowiada na pytania, nie dostarcza liczb do werdyktu. Werdykt, punkty i kolejność zależą tylko od metody z książki.

## Nie przywracać bez pytania

Ichimoku, strona Historia i dwa skany USA, skaner awaryjny (AI), Finviz, wyniki Siła / Wzrost / Wycena / Ogólna, strategie i typy Lynch, reguły Buffetta, DCF / PEG w UI i kartach, 8-K / insiderzy, zbiorcze zadania AI i dziennik (cofnięte), scoring autora skanera wzrostowego. `research/` to tylko notatki z backtestów — nic z nich nie wchodzi na stronę bez zgody użytkownika.

## Workflow

- Po każdej wypchniętej zmianie ZAWSZE otwórz nowy PR do `main` bez pytania (jeśli PR gałęzi jest otwarty, push go aktualizuje).
- Push: `git fetch -q origin main && git merge --no-edit -q origin/main && git push -q origin <gałąź>`; bez force-push.
- Nie commitować raportów XTB użytkownika ani sekretów.

## Komendy

```bash
pip install -r requirements.txt -r requirements-dev.txt
python spolki.py --cache /tmp/sec_cache
python -m pytest -q && ruff check .
npm ci && npm test && npm run lint
cd docs && python3 -m http.server
```

## CI (`.github/workflows/`)

- `dane.yml`: sobota 05:23 UTC + ręcznie (bez triggera na push); `spolki.py` + `gpw.py`, commit `docs/data`, potem dispatch `deploy-pages.yml` (sam nie deployuje).
- `deploy-pages.yml`: Pages na push do `main`, dopisuje `?v=<commit>` do js / css, ponawia deploy.
- `tests.yml`: ruff + pytest, ESLint + `node --test`.
