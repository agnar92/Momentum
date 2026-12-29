# „Co kupić” — plan prac

> Wykonanie: superpowers:executing-plans, w jednej sesji, test przed kodem.

**Cel:** strona główna, która raz w roku układa listę spółek, a raz w miesiącu wskazuje jedną do dokupienia.
**Architektura:** Python dopisuje do wiersza listy ocenę roczną `ro`; czyste reguły są w `docs/js/lista.js`, widok w `docs/js/kupic.js`. Metoda i silnik JS bez zmian.
**Projekt:** `PLAN_CO_KUPIC.md` (progi i teksty stamtąd obowiązują w każdym zadaniu).

## Na co uważać (każdy punkt ma test w swoim zadaniu)
1. Spółka znika z danych (przejęcie) → powód „brak danych”, nie błąd strony.
2. Raport roczny jeszcze nie wyszedł → „czekamy na raport”, światło bez zmian; ocena wraca po raporcie.
3. Zmiany listy na dwóch urządzeniach → nowsza wygrywa, usunięta spółka nie wraca.
4. Dane GPW stare, a USA świeże → GPW pominięta z powodem, nie „w tym miesiącu ETF”, gdy stare są wszystkie.
5. AI zwraca spółkę spoza listy albo ponad 8 → odrzucone.

## Zadanie 1. Ocena roczna w danych
Pliki: `momentum/roczna.py`, `momentum/metoda.py` (`przelicz`), `tests/test_roczna.py`.
- `karta_roczna(k) -> dict`: bez kwartałów po ostatnim roku obrotowym i bez `ltm`; oryginał nietknięty.
- `status_usa(jk, werdykt) -> str`, `status_gpw(o) -> str`: `ok` | `nie_dokupuj` | `sprawdz` | `brak`.
- `oceny(karty, rynek, indeksy) -> {t: {"r": data roku, "s": status, "jp": jakość, "f": flagi}}`; progi percentyli liczone z ocen rocznych.
- `przelicz` dopisuje wynik jako `ro` w wierszu listy. Gotowe, gdy testy przechodzą, a zmiana kwartału nie zmienia `ro`.

## Zadanie 2. Reguły w `docs/js/lista.js` (`window.LISTA`), test `tests/js/lista.test.js`
- `cykl(dzis)` (rok zmienia się 1 maja), `filtr(rows, rynek)`, `doAI(rows, rynek)` (≥ 10 mld USD, 40 najlepszych).
- `cena(r, rynek) -> {ok, tekst, w}`; `miesiac({stan, wiersze, portfel, usdpln, dzis}) -> {wybor, reszta, powod}`.
- `przeglad(stan, wiersze, dzis) -> {potrzebny, pozycje}`, `zatwierdzPrzeglad(...)`.
- `zmienListe`, `kup`, `pomin`, `wstrzymaj`: zwracają nowy stan; `wynik(stan, wiersze, indeks, usdpln)`.
- `promptRoczny`, `promptWeto`, `czytajKandydatow`, `czytajWeto`; `polacz(a, b)` dla synchronizacji.

## Zadanie 3. Synchronizacja i koniec kwartalnego odświeżania
`kopia.js`: reguła dla `fundamenta_lista_roczna_v1`. `AI.naLiscieRocznej(id)` wyłącza „do odświeżenia” na karcie, w skanerze, portfelu i kalendarzu.

## Zadanie 4. Strona i menu
`index.html` → `skaner.html`; nowy `index.html` + `kupic.js`; menu Co kupić / Portfel / Momentum / Zaawansowane; stare adresy `index.html?r=…` i `index.html#…` przekierowują do skanera.

## Zadanie 5. Dane i kontrola
Przeliczenie `docs/data` lokalnie, `pytest`, `ruff`, `npm test`, `npm run lint`, przejście całej ścieżki w przeglądarce (telefon i komputer), `CLAUDE.md`, `README.md`, przegląd zmian.
