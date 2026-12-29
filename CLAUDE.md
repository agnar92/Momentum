# CLAUDE.md

## Co to jest

**Fundamenta** — statyczna strona (`docs/`, GitHub Pages) z własną metodą inwestycyjną użytkownika (rozdział książki „Inwestowanie aktywne w praktyce”, s. 221–266; „nasz święty gral” — nie zastępować reguł backtestami ani metodami innych autorów). Uniwersum: GPW (WIG20 + mWIG40 + sWIG80) i wszystkie akcje USA o kapitalizacji ≥ 2 mld USD, wszystkie sektory. Dane odświeżane co tydzień. Tylko informacyjnie, nie porada inwestycyjna. Kod, komentarze, UI i komunikaty po polsku.

## Kod

- `momentum/metoda.py` = `docs/js/metoda.js` + `docs/js/silnik.js` — **trzymać zsynchronizowane** (test `tests/js/silnik.test.js` przelicza każdą kartę w `docs/data` i porównuje z `k.metoda`).
- `spolki.py` (USA: lista Nasdaq, SEC XBRL, yfinance) i `gpw.py` (biznesradar + yfinance) zapisują karty `docs/data/spolki/<T>.json`, `docs/data/gpw/spolki/<T>.json` oraz `lista.json` / `gpw.json`; `python -m momentum.metoda docs/data` przelicza metodę lokalnie bez pobierania.
- Kalendarz raportów (`kalendarz.html`, `js/kalendarz.js`): `m.raport` = [data, „potw” | „szac” | „termin”] z `momentum/raporty.py` — najpierw Yahoo `earningsTimestampStart` (następny raport; `earningsTimestamp` to zwykle ostatni), inaczej termin ustawowy od ostatniego okresu w `hist` (USA 10-Q 40 dni / 10-K 60 dni; GPW kwartał 60 dni, półrocze 3 mies., rok 4 mies.); `metoda.przelicz` liczy termin od nowa. W wierszu listy `rd`, `rs`. Cache GPW v4.
- „Co kupić” = strona główna (`index.html`, `js/kupic.js`, reguły w `js/lista.js`; użytkownik, grudzień 2026, projekt `PLAN_CO_KUPIC.md`): raz w roku lista (bez limitu liczby spółek) wyłącznie z raportów rocznych (`momentum/roczna.py` → `ro` = {r, s, jp, w} w wierszu listy; kwartały po ostatnim roku pominięte); USA = **czysty ranking raportów między sobą**: jakość ≥ 80, bez flag, bez warunków `jk.war`, bez wskaźników z kursu (beta, Altman) i bez wyceny; GPW = warunki z książki (dywidenda z bieżącego roku liczy się, bez trendu kursu); nie dokładać filtrów kursu ani ryzyka (użytkownik). Jeden prompt na rynek (USA: ranking ≥ 10 mld USD): prompt uniwersalny dla każdego modelu (użytkownik): AI odpowiada tylko tak / nie / brak danych na 4 pytania (`KRYTERIA`: przewaga Morningstar, udział w rynku ≤ −2 pp w 5 lat, brak zagrożenia, czyste sprawozdania), część i kolejność liczy `LISTA.czytajOdpowiedz`; progi liczbowe USA wyłącznie z publikacji (`momentum/progi_literatura.py` → `ro.t`, źródła w PLAN_CO_KUPIC.md; użytkownik: „trzymaj się tych liczb, nie dobieraj na rozsądek” — nie zmieniać bez źródła); do promptu idą wszystkie spełniające progi części stabilnej + 20 najszybciej rosnących z reszty rankingu (`LISTA.doPromptu`), odpowiedź w partiach; GPW bez tych progów (metoda z książki); wybiera użytkownik; raz w miesiącu osobno jedna spółka z USA i jedna z GPW (`LISTA.miesiac({…, rynek})`, `miesiace["RRRR-MM:RYNEK"]`): najmniejsza pozycja w portfelu, przy remisie wyżej w analizie AI, potem lepszy raport; cena dopiero na końcu, po AI, **tylko wobec własnej historii spółki, bez sztywnych progów P/E i P/S** (użytkownik; `LISTA.cena`, `cs` = [P/E, P/S, mediana P/S, mediana P/E z 3 lat] z `momentum/cena.py`): oba niżej = „dobry moment” (pierwszeństwo w kolejce), oba wyżej = czeka, mieszane = można; **bez oczekiwanego zwrotu i cen docelowych, także w promptach** (użytkownik: „to są spekulacje”), AI może tylko zawetować, a gdy nikt nie przechodzi — ETF; w maju przegląd ze światłami. Spadek kursu ani wypadnięcie z krótkiej listy nie są sygnałem sprzedaży. Klucz `fundamenta_lista_roczna_v1` (scalanie `LISTA.polacz`, wygrywa nowsze `zm`); spółki z listy nie proszą o kwartalne odświeżanie analizy miękkiej (`AI.naLiscieRocznej`). Część ryzykowna (wpis `k: "ryzyko"`): 1–2 spółki z tego samego rankingu, osobno od spółki miesiąca i przeglądu, ostrzeżenie > 20 % akcji. Skaner (`skaner.html`) i kalendarz są pod „Zaawansowane”.
- Korelacja kursów (`momentum/korelacje.py`, w `metoda.przelicz`): tygodniowe zmiany z 2 lat między spółkami nie-„odrzuć”, pary ≥ 0,7 (bez drugiej klasy akcji tej samej firmy) → `kr` w wierszu listy; skaner pokazuje „↔ T r”, czerwono gdy druga spółka jest w portfelu. Tylko informacja.
- Lista „top 10 wzrostów w 6 miesięcy” na stronie Momentum (użytkownik, grudzień 2026, po testach w `research/`, etapy 189–192): jedyna strategia momentum w USA; spółki ≥ 10 mld USD z betą < 2 (`PRZ.duzaUSA`; `bt` w wierszu listy = `metoda.beta_mies`, 60 mies. do S&P 500, min. 24, brak bety = odpada), malejąco po zwrocie z 6 miesięcy, bez innych warunków. GPW: cała lista po 6 miesiącach.
- Karta: `m` (metryki; pola, których nic nie czyta, są w `ocena.M_NIEUZYWANE` i nie trafiają do plików), `hist {q, y, fin, ltm}`, `ceny`, `metoda`.
- Frontend: zwykły HTML/CSS/JS bez builda. Klucze localStorage zaczynają się od `fundamenta_`; ustawienia urządzenia dopisać do `KOPIA.USTAWIENIA`, nowe klucze danych — reguła scalania w `KOPIA.polacz`, klucze tylko-AI do `KLUCZE_AI`.
- Synchronizacja przez tajny GitHub Gist (okno ⇅ w `kopia.js`): plik `fundamenta-dane.json`, token i ID w `fundamenta_gist` — tylko na urządzeniu, `zbierz` go pomija; wysyłka = `KOPIA.doWyslania` (gist + to urządzenie, wygrywa urządzenie), pobranie = `importuj`.
- Tagi skryptów i stylów zostawić jako zwykłe `src="js/x.js"` (deploy dopisuje `?v=<commit>` przez sed).
- USA (grudzień 2026, `PLAN_JAKOSC_USA.md`): werdykt = ocena jakości z literatury (`metoda.jakosc` = `SILNIK.jakosc`): 6 filarów, percentyle w uniwersum USA (progi w `docs/data/jakosc_progi.json`, osobno spółki finansowe), czerwone flagi nie odcinają — trafiają do promptu AI („[klucz] …” w wyjaśnieniu flag), „groźne” od AI = flaga potwierdzona, wyklucza z krótkiej listy (`AI.flagiJakosci`); „Jakościowa” = wynik ≥ 80 (`JAKOSC_SPELNIA`; w skanerze pole „Jakość”, `PROGI.USA.jakosc`) + warunki `jk.war` (roic: ROIC 3 l ≥ 8 % / ROE ≥ 10 %; stale: tak w ≥ 80 % lat; wzrost: przychody i zysk na akcję 5 l > 0; brak danych nie blokuje) — bez kursu i wypłat; etykieta `typ_usa`: „wzrostowa” (≥ 10 %/rok) lub „stabilna”. Punktowane są tylko wskaźniki z wieloletnich badań powtórzonych poza próbą, indeksów jakości (S&P 500 Quality, MSCI Quality) i książek inwestorów z wynikami (kierunek 0 = informacja). Bezpieczeństwo ma betę do S&P 500 (`metoda.beta`, tygodniowo, 5 l, z `indeksy.json`). Wycena USA (`metoda.oczekiwany_zwrot` = `SILNIK.oczekiwanyZwrot`): oczekiwany zwrot = stopa FCF (średni FCF/akcję z 3 l ÷ kurs; spółki finansowe: zysk netto i C/Z; brak liczby akcji w raportach → dzisiejsza z kapitalizacji ÷ kurs) + wzrost przychodów (niższy z CAGR 5 l i 3 l) wygasający do PKB 4 % + zmiana P/FCF do mediany spółki z notowań (10 l, ±5 %); krótka lista ≥ 10 %, bez wyceny nie wchodzi (`ZWROT_MIN`, w skanerze `PROGI.USA.zwrot`), sygnał sprzedaży < 4 %; reguła C/Z z książki w USA tylko informacyjnie. Wiersz listy: `jw` (warunki), `oz` (oczekiwany zwrot). Znacznik „💎 rentowna, mało inwestuje” (`metoda.oznacz_rentowne`, `ri` = [EBIT ÷ kapitał, wzrost aktywów r/r] w karcie i wierszu; użytkownik po etapie 193): górne 25 % rentowności i dolne 25 % wzrostu aktywów wśród spółek USA poza finansowymi, tylko informacja. Kolumny `hist.y` 14–16 = R&D, SG&A, D&A; cache SEC v16. AI dla USA (`AI.ustawRynek`): teza, przewaga, produkt, co złamie tezę. GPW zostaje przy metodzie z książki, nie zmieniać.
- Ocena prognoz „jak Zacks” (`AI.ocenaPrognoz`, użytkownik, grudzień 2026): przychody 2 l ≥ 5 %, zysk na akcję 2 l ≥ 10 %, długoterminowy ≥ 10 % i rewizje z 60 dni (±1 % = podniesione / obniżone), wszystko z odpowiedzi AI; znacznik na karcie, w skanerze i na liście momentum. Tylko informacja — nie zmienia werdyktu, punktów ani kolejności.
- Analiza miękka: decyzje kroku 5 w `d` — „ja” (Twoja), „auto” (pewne „nie” AI), „zb” (przyjęta zbiorczo sugestia AI: `AI.przyjmijSugestie`, przycisk w skanerze i na karcie; idzie za nową odpowiedzią AI, „zmień” na karcie).
- Odpowiedzi AI wklejane jako JSON w przeglądarce; AI odpowiada na pytania, nie dostarcza liczb do werdyktu. Werdykt, punkty i kolejność zależą tylko od metody z książki.

## Nie przywracać bez pytania

CEM5 / CEM10 i lista USA wg składników S&P 500 / Nasdaq-100 (usunięte przez użytkownika, grudzień 2026), Ichimoku, strona Historia i dwa skany USA, skaner awaryjny (AI), Finviz, wyniki Siła / Wzrost / Wycena / Ogólna, strategie i typy Lynch, reguły Buffetta, DCF / PEG w UI i kartach, 8-K / insiderzy, zbiorcze zadania AI i dziennik (cofnięte), scoring autora skanera wzrostowego. `research/` to tylko notatki z backtestów — nic z nich nie wchodzi na stronę bez zgody użytkownika.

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
