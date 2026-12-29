# „Co kupić” — lista na rok, jedna spółka na miesiąc (projekt do akceptacji, 2026-12-28)

(Plik w katalogu głównym, bo `docs/` to publikowana strona.)

## Po co
Użytkownik pracuje na etacie i kupuje mniej więcej jedną spółkę miesięcznie. Podstawą jest ETF na S&P 500 i GEM (EIMI, CNDX), a momentum prowadzi osobno i sam.
Aplikacja ma raz w miesiącu odpowiedzieć: którą jedną dobrą firmę dokupić, dlaczego i czy nie jest za droga. Poza tym ma się nic nie dziać.

**Sukces:** około godziny raz w roku i około 5 minut raz w miesiącu; po rocznej przerwie widać, co kupiono, dlaczego i czy firma nadal jest dobra.
**Porażka:** kwartalne odświeżanie, zmiana listy co tydzień, udawanie, że trafiamy w dołek.

**Poza zakresem:** obsługa GEM i ETF, zmiany strategii momentum, automatyczne zakupy, zmiany reguł metody z książki.

## Rozważone podejścia
| | Kto wskazuje spółkę miesiąca | Wada |
|---|---|---|
| **A (wybrane przez użytkownika)** | liczby; AI może tylko zawetować | newsy i sektor liczą się głównie przy wyborze rocznym |
| B | AI na podstawie newsów i sektorów | inna odpowiedź przy każdym pytaniu, gorące branże bywają drogie |
| C | najwyższy oczekiwany zwrot | może miesiącami wskazywać tę samą spółkę |

## 1. Raz w roku (maj): lista
**Filtr liczbowy — tylko raporty roczne** (kwartały po ostatnim roku obrotowym pominięte, kurs nie ma wpływu na wybór GPW):
- USA: „Jakościowa” jak dziś (jakość ≥ 80 i trzy warunki), bez czerwonych flag i z zyskiem pokrytym gotówką (gotówka z działalności ≥ 0,8 zysku z 5 lat, akruały < 5 % aktywów). Dziś około 200 spółek.
- GPW: skaner 4 z 4 oraz regularny wzrost przychodów i EBIT, bez warunku trendu kursu. Dywidenda wypłacona w bieżącym roku liczy się jak w książce. Dziś 19 spółek.
- Beta i Altman w ocenie jakości USA korzystają z kursu; zostają bez zmian (małe wagi).

**Zbiorczy prompt AI**, osobny dla rynku. Wejście: do 40 spółek USA (najwyższa jakość wśród ≥ 10 mld USD) i wszystkie z GPW, z liczbami z raportów rocznych. AI ocenia przewagę, trwałość biznesu, branżę, sentyment, ryzyka i wiarygodność raportu, po czym zwraca JSON: do 8 kandydatów z różnych branż, powód w jednym zdaniu, co złamałoby tezę, źródła. AI nie podaje liczb do reguł.

**Zatwierdzenie:** użytkownik zaznacza do 5 spółek z USA i do 5 z GPW; może wybrać też spółkę z filtra, której AI nie zaproponowała. Zapisuje się migawka: data, rok raportu, jakość, wycena, kurs, powód. Lista nie zmienia się sama do następnego maja; użytkownik może ją zmienić ręcznie.
Pierwszą listę można zrobić od razu, a przegląd wypada wtedy w maju 2027.

## 2. Raz w miesiącu: jedna spółka
Kandydat musi spełnić wszystkie warunki:
1. jest na zatwierdzonej liście i nie ma statusu „nie dokupuj” ani „sprawdź, czy sprzedać”;
2. cena jest rozsądna: USA — oczekiwany zwrot ≥ 10 % rocznie; GPW — wycena z książki co najmniej „odpowiednio”; brak wyceny = nie przechodzi;
3. nie ma weta z tego miesiąca.

**Kolejność:** najmniejsza wartość pozycji w portfelu (w zł, spółki nieposiadane = 0). Remis w obrębie rynku: lepsza wycena. Remis między rynkami: rynek o mniejszej wartości w portfelu, potem USA.
**Nikt nie przechodzi:** „w tym miesiącu ETF”. Pozostałe spółki z listy są pod spodem, każda z jednym powodem.

**Weto AI:** krótki prompt o jednej wskazanej spółce: czy w ostatnim miesiącu stało się coś, co łamie tezę (oszustwo, utrata kluczowego klienta, obniżenie prognoz, przejęcie, proces)? Odpowiedź: „bez zmian” albo „wstrzymaj”, z powodem i źródłem. „Wstrzymaj” potwierdza użytkownik; wtedy wchodzi następna spółka. Weto wygasa po miesiącu. Bez pytania AI wskazanie też działa.

**Zakup:** przycisk „Kupiłem” otwiera dodanie pozycji (liczba akcji, cena) i zamyka miesiąc; „Pomijam ten miesiąc” też go zamyka. Import z XTB działa jak dziś.

## 3. Po roku: przegląd
| Światło | USA | GPW | Skutek |
|---|---|---|---|
| 🟢 Zostaje | nadal przechodzi filtr roczny | nadal przechodzi filtr roczny | dokupujemy |
| 🟡 Nie dokupuj | nie przechodzi, jakość ≥ 50 | nie przechodzi, ale przychody i EBIT z 5 lat rosną | trzymamy |
| 🔴 Sprawdź, czy sprzedać | jakość < 50 lub nowa czerwona flaga | przychody lub EBIT na akcję z 5 lat spadają | istniejąca analiza AI pozycji |

Sam spadek kursu, droga wycena ani wypadnięcie z krótkiej listy nie zapalają czerwonego światła. Brak nowego raportu = „czekamy na raport”, bez zmiany światła. Pozycje spoza listy (np. momentum) nie są oceniane.
Obok: wynik kupionych spółek wobec S&P 500 od tych samych dat zakupu (bez dywidend, z taką adnotacją).

## 4. Układ strony
- Menu: **Co kupić** (strona główna) · **Portfel** · **Momentum** · **Zaawansowane** (skaner, kalendarz). Niczego nie usuwamy; stare adresy działają.
- „Co kupić” pokazuje jedno: brak listy → „Ułóż listę”; jest lista → spółka miesiąca; miesiąc zamknięty → „następny zakup w lutym”; maj → przegląd.
- Analiza miękka spółek z listy rocznej nie prosi o odświeżenie po każdym kwartale.

## Co wiemy, a czego nie
- Po roku „jakościowa” pozostaje 77 % spółek, po 3 latach 64 % (tylko spółki notowane do dziś, więc zawyżone). GPW nie sprawdzono.
- W teście 2013–2026 „Jakościowa” dała 13,6 % rocznie, S&P 500 13,8 %. Przewagi nad indeksem nie wykazano.
- Moment zakupu, 2023–2026, 6 reguł: wyniki zależą od składu listy i okresu. Na poprawnej liście lepsze od średniej były i największy spadek od szczytu, i najsilniejszy wzrost, czyli reguły przeciwne; okres był krótki i wzrostowy. Próg 10 % nie podnosił zysku. Jest hamulcem przed przepłacaniem, a nie źródłem przewagi.
- Progi świateł (80 / 50) nie były testowane pod kątem zysku.

## Dla wykonawcy
- Python liczy ocenę roczną obok `metoda` (jak `ri`), więc zgodność `metoda.py` ↔ `silnik.js` pozostaje bez zmian; wiersz listy dostaje krótkie pole z wynikiem.
- Reguły wyboru miesiąca i świateł: czyste funkcje w nowym pliku JS z testami `node --test`.
- Nowy klucz `fundamenta_lista_roczna_v1`: reguła scalania w `KOPIA.polacz`. To dane użytkownika, więc nie trafia do `KLUCZE_AI`.
- Awaria źródła: gdy dane są starsze niż 30 dni, zamiast wskazania pojawia się ostrzeżenie.

## Zmiany po pierwszym użyciu (użytkownik, 2026-12-28)
- Bez limitu 5 spółek: AI proponuje do 15 na rynek, użytkownik wybiera, ile chce.
- (Nieaktualne od 2026-12-29, patrz „10 najlepszych raportów”) Do AI idą wszystkie spółki USA z filtra od 10 mld USD (około 120), a nie 40 o najwyższej jakości: różnica między 88 a 95 punktami nic nie znaczy, a odcinała m.in. Apple i Amazona.
- Prompt pyta przede wszystkim o przyszłość i przewagę („nie growth, nie value, jakość”), wzór: „Zawód Inwestor” — „jak najlepsze spółki przez jak najwięcej czasu”.
Te punkty zastępują wcześniejsze liczby (5, 8, 40) w tym dokumencie.

## Część ryzykowna (użytkownik, 2026-12-28: „maksymalny zysk … dobre biznesy, które są hot … ale też mają duże ryzyko”)
- Obok części stabilnej, osobno USA i GPW; wybór 1–2 spółek z koszyka w dowolnym momencie.
- Koszyk (`LISTA.koszyk`): raport roczny `ro.s` = „ok” albo „nie_dokupuj”, przychody na akcję ≥ 15 % rocznie z 5 lat, EBIT na akcję rośnie, kurs z 6 miesięcy > 0; 30 najmocniejszych. Czerwone flagi nie odcinają, trafiają do promptu.
- AI podaje do 8 kandydatów: katalizator, możliwy zysk i strata, kiedy wysiąść. Propozycje ważne 30 dni.
- Nie wchodzi do spółki miesiąca, przeglądu majowego ani wyniku części stabilnej. Ostrzeżenie powyżej 20 % akcji z Portfela (bez blokady).
- „Traci siłę” (6 miesięcy ≤ 0) = nie dokupuj i sprawdź powód; nie nakaz sprzedaży, bo w teście automatyczne wyjście obniżyło średni wynik z +23 do +15 %.
- Test (USA, VI 2022 – XII 2025, wynik po roku, tylko spółki, które przetrwały): top 30 koszyka średnio +23 %, mediana +14 %, strata > 30 % w 10 % przypadków, zysk > 50 % w 23 %; część stabilna +14 / +10 / 9 / 12 %. GPW nie testowana.

## Czysty ranking fundamentów (użytkownik, 2026-12-28: „lista to czysta lista fundamentów … AI ma ocenić, co warto”) — zastępuje wcześniejsze filtry listy i koszyk ryzykowny
- USA: `ro.s` = „ok”, gdy jakość ≥ 80 z samych raportów rocznych (SEC). Bez czerwonych flag, bez warunków dodatkowych, bez wskaźników liczonych z notowań (beta, Altman), bez wyceny. GPW: warunki z książki, bez zmian.
- Jeden ranking i jeden prompt na rynek. AI ocenia przewagę, przyszłość, analityków (ocena, cena docelowa, kierunek prognoz) i możliwy zwrot w rok i 3 lata; dzieli kandydatów na część stabilną (do 14) i ryzykowną (do 6).
- Koszyk ryzykowny z warunkiem kursu z 6 miesięcy usunięty; stan spółki ryzykownej zależy tylko od raportu.
- Na stronie jest cały ranking z wyszukiwarką; spółka spoza niego ma podany powód.
- Bez zmian: spółka miesiąca nadal musi być w rozsądnej cenie.

## Bez wyceny i prognoz zwrotu (użytkownik, 2026-12-28: „nie interesuje mnie oczekiwany zwrot … to są spekulacje … interesuje, co reprezentuje raport finansowy, i analiza miękka”)
- Warunek rozsądnej ceny usunięty. Spółka miesiąca: najmniejsza pozycja → rynek z mniejszą kwotą → USA → wyżej w analizie AI → lepszy raport. ETF tylko, gdy żadna się nie nadaje (weto, słabszy raport, brak danych).
- Prompt: przewaga, przyszłość, zarząd i wiarygodność, opinie o biznesie, trwałość wyników, ryzyko; zakaz podawania cen docelowych i oczekiwanego zwrotu.

- Lista pokazuje kolejkę zakupów („teraz”, „2. w kolejce”…) zamiast „można dokupić”.
- Propozycja miesiąca osobno dla USA i GPW („proponuj osobno GPW i USA”): własna kolejka, zakup, pominięcie i ETF; w rynku decyduje najmniejsza pozycja → analiza AI → raport. Bez wyrównywania kwot między rynkami.

## Cena na końcu (użytkownik, 2026-12-28: „dopiero po zbiorczym prompcie AI musimy podjąć decyzję, czy cena jest adekwatna … kosmiczne P/E lub bardzo poza medianą P/S z 3 lat”)
- Kolejność: raport → AI → wybór użytkownika → cena. Ranking i prompt nadal bez ceny.
- Reguła: patrz „Cena wobec własnej historii” na końcu pliku (sztywne progi P/E i P/S wycofane przez użytkownika 2026-12-29).

## Prompt uniwersalny (użytkownik, 2026-12-29: „duże różnice w wyborze spółek pomiędzy modelami AI … jasne i precyzyjne instrukcje”)
- Przyczyna: „wskaż najlepsze biznesy” bez definicji i kroków. Teraz AI odpowiada tak / nie na 4 pytania o każdej wysłanej spółce, a część i kolejność ustala strona. Prompt zawiera tylko kolejne 25 nieocenionych spółek, a odpowiedzi się dopisują (`LISTA.postep`; użytkownik, 2026-12-29: modele oddawały tylko pierwszą partię). Odpowiedzi na stary prompt nadal się wczytują.

## Progi z literatury (użytkownik, 2026-12-29: „trzymaj się tych liczb, nie dobieraj na rozsądek … wolę liczby z potwierdzonych badań lub obserwacji”)
Liczone z raportów rocznych (USA; GPW zostaje przy książce):

| Sprawdzian | Próg | Źródło | Rodzaj dowodu i zastrzeżenia |
|---|---|---|---|
| ROE | średnio > 20 % w 10 lat, żaden rok < 15 % | badanie „Fortune” 1977–1986, list Buffetta 1987 (przeczytany) | 25 z 1000 spółek spełniło; 24 z 25 pobiły S&P 500 — ale w tym samym okresie, więc to nie dowód prognozy |
| ROIC | średnio ≥ 15 % w 10 lat | Greenwald i Kahn, „Competition Demystified” (streszczenie): 15–25 % po podatku = przewaga, 6–8 % = brak | reguła praktyka |
| Zysk | dodatni w każdym z 10 lat | Graham, „Inteligentny inwestor” (streszczenia) | reguła praktyka |
| Zysk na akcję | +1/3 w 10 lat, średnie z 3 lat | Graham (streszczenia) | reguła praktyka |
| Gotówka | CFO > 0 i CFO > zysk netto | Piotroski 2000; potwierdzone poza USA: Walkshäusl 2020 | badanie; to 2 z 9 sygnałów F-Score, sprawdzanego razem |
| Beneish | M ≤ −1,78 | Beneish 1999; Beneish, Lee, Nichols 2013 | badanie; przy bardzo szybkim wzroście częste fałszywe alarmy |

Pytania do AI:
- Przewaga: 5 źródeł Morningstar (metodologia 2020, przeczytana). Kanuri i McLeod 2016: spółki „wide moat” pobiły indeksy; praca ze Skidmore (2008–2017): wynik odwrotny.
- Udział w rynku ±2 pp w 5 lat: Mauboussin, „Measuring the Moat” 2016 (przeczytane); Greenwald podobnie (5–8 lat, powyżej 5 pp brak barier). Oryginał mierzy średnią zmianę w całej branży, tu użyte dla jednej firmy.
- Zagrożenie: Morningstar („substantial threat of value destruction”), bez liczby.
- Sprawozdania: Palmrose i in. 2004 (korekta sprawozdań = średnio −9,2 % w 2 dni); Ghosh i in. 2026 (po istotnej słabości kontroli powtórka w 79 % przypadków wobec 6 % zwykle).

Usunięte, bo bez potwierdzenia: punkty 0–2 i próg 9 z 12, limity 14 / 6 / 4 z branży, próg jednego klienta (badania sprzeczne: Dhaliwal i in. 2016 wobec Chan, Kumar, Yerramilli 2026), wzrost segmentu jako kryterium (Chan, Karceski, Lakonishok 2003: wzrost zysków prawie się nie powtarza).

Nie z badań, tylko układ strony: część stabilna = zysk 10 lat + EPS (brak danych nie blokuje) + ROE albo ROIC + przewaga „tak” i żadnego „nie”; kolejność = najmniej niespełnionych sprawdzianów, potem ranking raportów; jakość ≥ 80.

## Progi ceny w badaniach (użytkownik, 2026-12-29: „znajdź w badaniach progi dla ceny P/E i P/S”)
- **P/E ≥ 50**: Smith, „The Nifty-Fifty Re-Revisited” (z wyników wyszukiwania): z 16 spółek z P/E ≥ 50 w grudniu 1972 tylko 3 pobiły S&P 500. Siegel 1998 (AAII, przeczytane): 25 najdroższych (średnio P/E 54) dało ok. połowy późniejszego zwrotu 25 najtańszych (średnio 30). Przeciw: ten sam Siegel ostrzega przed sztywną granicą — zysk najlepszych (Philip Morris, Coca-Cola) uzasadniał P/E 68–82. Jedna epoka, mała próba.
- **P/S > 10**: GMO 2Q 2021 (omówienie): portfel spółek USA powyżej 10 × sprzedaż gorszy od rynku o ponad 4 % rocznie od 1980 do 2021. Alpha Architect (z wyników wyszukiwania): słabo w całym okresie, ale w ostatnich 10 latach lepiej od rynku. Man Group: brak stałej słabości.
- **P/S > 25**: WisdomTree (z wyników wyszukiwania): z 231 dużych spółek tylko 9 % pobiło rynek w następne 3 lata.
- **P/S Fishera** (0,75 / 1,5 / 3, „Super Stocks” 1984): notatki z książki, bez badania; autor uwag uważa część za nieaktualną.
- **P/S wobec własnej mediany z 3 lat**: nie znaleziono badania z progiem. Najbliżej: Gerakos i Linnainmaa 2018 (premia za wartość bierze się ze zmian kapitalizacji), wynik nie powtórzył się w Australii. Granica 1,5 × zostaje umowna do decyzji użytkownika.

## Cena wobec własnej historii (użytkownik, 2026-12-29: „wszystko jest relatywne do historii własnej spółki, bez sensu ustawiać sztywne progi P/E i P/S”) — zastępuje progi 50 i 1,5 ×
- P/E i P/S dziś wobec ich median z 3 lat (min. 2 lata notowań; raport znany po 60 dniach; okresy straty pominięte w P/E).
- Oba najwyżej na medianie = „dobry moment”, pierwszeństwo w kolejce miesiąca. Oba powyżej = „drożej niż zwykle”, czeka (gdy tak jest ze wszystkimi — ETF). Jedno niżej, drugie wyżej = „cena mieszana”, można kupić, dalej w kolejce. Brak danych nie blokuje.
- Kolejka: dobry moment → najmniejsza pozycja → analiza AI → raport. W części ryzykownej tylko informacja. Nie jest to sygnał sprzedaży.
- To decyzja użytkownika; badania z takim porównaniem nie znaleziono (patrz wyżej).

## 10 najlepszych raportów (użytkownik, 2026-12-29: „miało być 10 najlepszych raportów, a nie aż tyle; mamy wybrać najlepsze spółki z najlepszych”)
- USA: do AI idzie 10 spółek zamiast 104: od 10 mld USD, wszystkie 6 sprawdzianów z literatury na „tak” (użytkownik: „tylko 6 na 6”; brak danych = odpada), kolejność według jakości raportu. Liczba 10 to decyzja użytkownika.
- 20 najszybciej rosnących nie idzie już do AI; spółkę do części ryzykownej dodaje się z całego rankingu.
- GPW bez zmian: wszystkie, które spełniają warunki z książki (nie ma tam punktów za raport, więc nie da się uczciwie wskazać 10 najlepszych).
