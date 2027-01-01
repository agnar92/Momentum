# Protokół badania ruchów ceny (etap 0, preregistracja)

Data zamrożenia: 2026-11-10. Każda późniejsza zmiana trafia do sekcji "Odstępstwa" z datą i powodem.
Pełny plan z uzasadnieniem: dokument "Plan badania ruchów ceny" (claude.ai).

## Zasada nadrzędna
Wnioski wynikają z danych. Tam, gdzie wybór progu nie może wynikać z danych bez podglądania wyniku
(definicja ruchu, podział czasu), wariant główny jest ustalony tutaj z góry, a wszystkie inne warianty
są raportowane obok (siatka wrażliwości). Wniosek uznajemy, gdy ma ten sam znak w ≥ 75 % wariantów.

## Pytania
P1 wzorce przed ruchem · P2 parametry początkowe · P3 ślad katalizatora · P4 wolumen ·
P5 czas trwania · P6 wygasanie · P7 czas trzymania / wyjście · P8 przewidywania psychologii tłumu.

## Dane
- Źródło: EODHD, `eodhd.duckdb` (skrypty `01_symbols.py` … `05_finalize.py`), widok `prices_valid`.
- Uniwersum: akcje zwykłe USA (`type = 'Common Stock'`), w tym wycofane. Giełdy: rozstrzyga audyt (etap 1).
- Filtr dnia (wariant główny): close ≥ 1 USD, mediana obrotów 20 dni ≥ 1 mln USD, dni bez zmiany ceny w 20 sesjach ≤ 20 %,
  dane po czyszczeniu z `r01_baza.py` (widok `dc`).
  Warianty: obroty ≥ 0,2 / 5 / 20 mln USD.
- Ceny: kształt i zwroty z `adjusted_close`; OHLC skalowane współczynnikiem adjusted_close / close.

## Podział czasu (nie zmieniany)
- Uczenie 1998-01-01 … 2012-12-31 (pierwotnie 1995, odstępstwo 1); walidacja 2013-07-01 … 2018-12-31 (pół roku embarga);
  test nietknięty 2019-07-01 … koniec danych. Test otwierany raz, po zamrożeniu kodu (tag git `test-freeze`).
- Lata < 1995: tylko test odporności.
- Do etapu 10 żaden skrypt nie czyta dat ≥ 2013-07-01, z wyjątkiem walidacji oznaczonej w rejestrze.

## Definicja ruchu (wariant główny + siatka)
- Wzrost: tygodniowe zamknięcia; od dołka do szczytu ≥ +50 %, bez obsunięcia > 25 % od bieżącego szczytu.
  Siatka: wzrost {30, 50, 100} % × obsunięcie {15, 25, 35} %.
- Spadek (symetria): ≥ −40 % od szczytu bez odbicia > 25 % od bieżącego dołka.
- Wybicie: pierwsze zamknięcie tygodnia > max zamknięć z 26 tyg. przed tym tygodniem.
- Koniec: obsunięcie o próg od szczytu; ruch trwający na końcu danych = ucięty (cenzurowanie).

## Statystyka
- Przedziały 95 %: błędy grupowane po dacie i spółce lub bootstrap blokowy (bloki 12 mies., 2000 losowań).
- Wielokrotne testy: rejestr `rejestr.csv`, FDR Benjaminiego-Hochberga q < 0,05; główne hipotezy t > 3.
- Efekt praktyczny: lift ≥ 1,2; przewaga ≥ 2 pp/rok netto; ΔAUC ≥ 0,02.
- Koszty: 0,1 % na stronę (obroty ≥ 20 mln), 0,25 % (5–20 mln), 0,5 % (< 5 mln).
- Model bazowy dla każdego predyktora: samo momentum 6M.
- Ziarno losowości: 20261110.

## Odstępstwa
1. 2026-11-10, etap 1 (dane): próba ucząca zaczyna się 1998-01-01, nie 1995-01-01. Powód: EODHD ma spółki
   wycofane dopiero od 1998 r. (spółek wycofanych później, obecnych w danym roku: 1997 = 339, 1998 = 2 267,
   `wyniki/r02_audyt.md`, sekcja B), więc lata 1995-1997 mają silny błąd przeżywalności. Lata 1985-1997 = tylko
   test odporności.
2. 2026-11-10, etap 1: filtr dnia uzupełniony o "odsetek dni bez zmiany zamknięcia w 20 sesjach <= 20 %".
   Powód: obroty w USD są w części szeregów EODHD w niespójnych jednostkach (cena skorygowana o odwrócone splity,
   wolumen nie); miara bez jednostek odcina śmieciowe spółki, które dzięki temu błędowi przechodzą filtr obrotów.
   Spread Corwina-Schultza sprawdzony i odrzucony (w starych danych high = low = close, spread = 0).
3. 2026-11-10, etap 1: obroty liczone z ceny skorygowanej tylko o splity (`ps`), bo wolumen EODHD jest
   skorygowany o splity, a close nie. Reguły czyszczenia w `r01_baza.py` (błędy adj, filtr Hampela, tickery
   z niemożliwymi obrotami, duplikaty, skoki-błędy).
4. 2026-11-10, etap 1/2: KM i Weibull w bootstrapie liczone na 500 / 300 losowaniach (zamiast 2000) z powodu czasu
   obliczeń; pozostałe przedziały 2000 losowań.
5. 2026-11-10, etap 3: pierwsza wersja opisu liczyła "wszystkie wybicia" z ruchów potwierdzonych zygzakiem; zygzak
   potwierdza ruch dopiero po wzroście o 33 % od dołka, więc próba była warunkowa na sukcesie (błąd selekcji).
   Poprawka: perspektywa bezwarunkowa liczona ze wszystkich świeżych wybić (tabela zdarzenia), koniec ruchu =
   spadek o Y od maksimum po wybiciu; opis ruchów zygzaka zostaje jako jawnie warunkowy.
6. 2026-11-10, etap 5: szeregi dzielone na serie przy przerwie w notowaniach > 30 dni kalendarzowych (ponowne użycie
   tickera, np. TCT: 2006-03-31 = 40,59 USD, 2014-12-04 = 79 000 USD; 0,1 % zdarzeń dawało 74 % sumy zwrotów 52 tyg.).
   Koniec serii = wyjście po ostatniej cenie. Średnie zwrotów raportowane jako winsoryzowane 1/99 % obok median.
   Przeliczone etapy 2-5.
7. 2026-11-11, etap 6b: nowa seria także po dziennym wzroście adj > +400 % (zmiana jednostek bez przerwy w notowaniach,
   np. SPM 2012-06: 40 -> 35 600 USD przy wolumenie spadającym 1000x; 395 obserwacji panelu ze zwrotem 52 tyg. > +500 %).
   Duże jednodniowe spadki zostają (bankructwa są realne; ich wycięcie zawyżałoby wyniki). Przeliczone etapy 2-7 i 6b.

## Walidacja 2013-07 ... 2018-12 (zapisane 2026-11-11 PRZED uruchomieniem, jedno spojrzenie)
Kandydaci wybrani na próbie uczącej (dane po poprawce 7):
- V1 "spokojny trend": ranking s_B1 z r12_model.py (średnia rang: -zmienność dzienna, -maks. dzienny wzrost,
  +odsetek dni wzrostowych, +bliskość szczytu 12 mies., +sezonowość własna), 500 spółek o największych obrotach,
  top 10 i top 50, równe wagi, rebalancing co miesiąc, koszty jak w r12. Odniesienie: równe wagi 500 największych.
  Sukces, jeśli: (a) zmienność portfela top 50 <= 70 % zmienności odniesienia ORAZ (b) dolna granica 95 % różnicy
  miesięcznego zwrotu netto top 50 vs odniesienie >= -0,25 pp/mies. (nie gorzej o więcej niż ok. 3 % rocznie).
  Dodatkowo raportowane: CAGR, Sharpe, maks. obsunięcie, top 10.
- V2 "trailing stop": wejście = świeże wybicie (r06), wyjście "stop 15 + trailing 25" i "trailing 25" vs
  "czas 52"; wejścia 2013-07 ... 2017-06 (ścieżka do 2018-12-31). Sukces, jeśli zwrot na tydzień trzymania
  "trailing 25" > "czas 52" z dolną granicą 95 % (bootstrap blokowy po miesiącach) > 0.
Wynik raportowany niezależnie od tego, jaki będzie; żadnych zmian parametrów po spojrzeniu.
8. 2026-11-11, PO pierwszym spojrzeniu na walidację: odkryte błędy jednostek w dół (26 miesięcy z f1 < -80 % w walidacji,
   ceny > 1000 USD spadające do 1 USD). Nowa seria także przy spadku > 80 % w jeden dzień, gdy cena przed > 500 USD lub
   wolumen < 3x średniej 20 dni (prawdziwy krach ma wybuch wolumenu). To poprawka danych, nie zmiana parametrów strategii;
   kryteria walidacji bez zmian. Raportowane są oba wyniki walidacji (przed i po poprawce danych), a druga ocena jest
   jawnie oznaczona jako drugie spojrzenie. Uwaga projektowa: odniesienie "500 spółek o największych obrotach" przegrywa
   z RSP także w próbie uczącej (5,8 % vs ok. 10 % rocznie), więc nie jest dobrym przybliżeniem rynku dużych spółek;
   w raportach dodane SPY i RSP jako odniesienia opisowe.

## Wynik walidacji (2026-11-11)
Żaden kandydat nie spełnił kryteriów (szczegóły: wyniki/r16_walidacja_spojrzenie1.md i _spojrzenie2.md, rejestr R022-R023).
Zgodnie z protokołem test nietknięty 2019-07 ... nie jest otwierany: nie ma strategii, która przeszła walidację.
Okres testowy zostaje zachowany dla przyszłych hipotez.
9. 2026-11-11, etap 12 (CEM10): kolejne błędy danych wykryte na transakcjach CEM10: (a) nowa seria, gdy adj i close
   rozjeżdżają się > 1,5x w jeden dzień bez rozpoznanego splitu (TWX 1999: close +11 %, adj +100 %; 511 takich dni
   w płynnych spółkach >= 5 USD); (b) dopasowanie składu indeksu do serii tylko przy obrotach >= 50 mln USD w miesiącu
   (CBE.US w 2003 = spółka groszowa zamiast Cooper Industries; TEK_old z wolumenem 70 akcji). Przeliczone etapy 2-7,
   6b, 11, 12. Walidacja (r16) NIE jest uruchamiana ponownie: obowiązuje wynik spojrzenia 2 (uniknięcie kolejnych
   spojrzeń na lata 2013-2018); wynik mógłby się nieznacznie zmienić po poprawce (a).

## Etap 13: warianty CEM10 łapiące wcześniej / oddające mniej (zapisane 2026-11-11 PRZED uruchomieniem)
Pytanie użytkownika: czy CEM10 może łapać większą część ruchu niż ok. 30 % (wejście przy ok. 78 % ruchu w log).
Zamknięta lista wariantów (skład S&P 500 point-in-time, 10 pozycji, filtr SPY < SMA 12 i koszty jak w r19):
 M0 baza CEM10 (6M > 30 %, > SMA 10 mies., ranking 6M, wyjście < SMA 10 mies.);
 M1 próg 6M > 15 %; M2 3M > 15 % i > SMA 10, ranking 3M; M3 6M w przedziale 15-60 % (bez przegrzanych), ranking 6M;
 M4 początek trendu: pierwszy miesiąc nad SMA 10 po >= 3 miesiącach pod nią i 3M > 0, ranking 6M;
 M5 baza, wyjście trailing -20 % od maks. zamknięcia miesiąca; M6 baza, wyjście < SMA 10 lub trailing -25 %;
 W1 tygodniowy CEM10: 26 tyg. > 30 %, > SMA 40 tyg., ranking 26 tyg., wyjście < SMA 40 tyg.;
 W2 tygodniowy wczesny: 13 tyg. > 15 %, > SMA 40 tyg., ranking 13 tyg., wyjście < SMA 40 tyg.
Miary: CAGR, maks. obsunięcie, faza wejścia (mediana części ruchu zygzaka już za nami), część złapanego ruchu
wśród złapanych dużych wzrostów, różnica miesięcznego zwrotu vs M0 (bootstrap blokowy 12 mies.).
Wariant "lepszy", jeśli: niższa faza wejścia lub większa część złapanego ruchu ORAZ wyższy CAGR w obu połowach
(1998-2012 i 2013-2026) ORAZ dolna granica 95 % różnicy vs M0 > 0. Charakter rozpoznawczy (CEM10 dobierany na tych latach).

## Etap 14: Minervini Trend Template + VCP (zapisane 2026-11-12 PRZED uruchomieniem)
Hipoteza zewnętrzna (nie z naszych danych), więc oceniana na 1998-2018 ORAZ jednorazowo na nietkniętym 2019-07 ... 2026.
Dane dzienne po czyszczeniu (dc), serie dzielone jak w r03; uniwersum: filtr główny + cena >= 5 USD.
Trend Template (dzień t, wszystkie 10 warunków): RP > 70, close > SMA 50, > SMA 150, > SMA 200, SMA 50 > SMA 150,
SMA 50 > SMA 200, SMA 150 > SMA 200, close >= 1,3 x min 252 dni, close >= 0,75 x max 252 dni, SMA 200 > SMA 200 sprzed
22 sesji. RP = percentyl (0-100) wśród spółek uniwersum w dniu t wskaźnika 0,4 r63 + 0,2 r126 + 0,2 r189 + 0,2 r252
(przybliżenie IBD RS).
VCP (przybliżenie opisu Minerviniego, sprawdzane w dniu t z TT): baza = od najwyższego zamknięcia z ostatnich 120 sesji
(bez 5 ostatnich) do t-1, długość >= 15 sesji; zygzak 5 % na zamknięciach w bazie daje kolejne cofnięcia (szczyt -> dołek);
>= 2 cofnięcia, każde płytsze niż poprzednie, pierwsze <= 35 %, ostatnie <= 12 %; wolumen 10 sesji przed t < średniej 50;
punkt zwrotny (pivot) = najwyższe zamknięcie od ostatniego szczytu cofnięcia; sygnał: close_t > pivot i wolumen_t >= 1,4 x średniej 50.
Transakcje: wejście po otwarciu następnej sesji; stop początkowy = max(dołek ostatniego cofnięcia, wejście x 0,92) w trakcie
sesji (wykonanie po stopie lub po otwarciu przy luce); wyjście: zamknięcie < SMA 50 (sprzedaż po następnym otwarciu); koszt 0,1 %/stronę.
Porównanie "TT bez VCP": wejście w pierwszym dniu spełnienia TT (po >= 20 sesjach bez TT), stop = wejście x 0,92, te same wyjścia.
Portfel: maks. 10 pozycji, równe kwoty, kolejność sygnałów wg RP; odniesienie SPY.
Kryteria: H1 selekcja: spółki z TT na koniec miesiąca mają dodatni średni zwrot nadwyżkowy (vs równe wagi uniwersum) za 1/3/6/12 mies.,
t Neweya-Westa > 2 w 1998-2018 i ten sam znak w 2019-2026. H2 wejście VCP: oczekiwany zwrot na transakcję (śr. winsoryzowana)
TT+VCP > TT bez VCP z dolną granicą 95 % (bootstrap blokowy po miesiącach) > 0 w 1998-2018 i ten sam znak w 2019-2026;
portfel TT+VCP: CAGR > SPY w obu okresach.
Wynik etapu 14 (2026-11-12): H1 nie spełniona (nadwyżka TT dodatnia w obu okresach, ok. +2..+5 % rocznie, ale t < 2);
H2 nie spełniona (VCP nie poprawia transakcji, w okresie B istotnie gorszy; portfele TT i TT+VCP poniżej SPY).
Uwaga: do pierwszej wersji raportu H1 grupowała miesiące po dacie ostatniej sesji spółki (błąd, poprawione na miesiąc kalendarzowy).

## Etap 15: CEM10 + filtr przyspieszenia EPS (zapisane 2026-11-12 PRZED uruchomieniem)
Dane: kwartalny EPS rozwodniony z SEC companyfacts (/home/user/ndx/sec_q, 710 spółek; Q4 = rok - Q1..Q3), znany od daty
złożenia raportu (filed). Pokrycie składu S&P 500: 64 % (2010) ... 96 % (2026), braki głównie spółek usuniętych później,
dlatego WSZYSTKIE warianty liczone na tym samym uniwersum: członkowie S&P 500 z danymi SEC. Okres 2011-01 ... 2026-09.
g_k = EPS kwartału k / EPS tego samego kwartału rok wcześniej - 1 (tylko gdy EPS rok wcześniej > 0); g0 = ostatni znany kwartał.
 E0 baza CEM10 na tym uniwersum (6M > 30 %, > SMA 10, ranking 6M, wyjście < SMA 10, SPY < SMA 12, 10 pozycji);
 E1 + g0 > 0 i g0 > g1 (przyspieszenie 1 kwartał); E2 + g0 > g1 > g2 i g0 > 0 (2 kwartały); E3 + g0 >= 25 % (CANSLIM "C").
Filtr działa tylko przy wejściu. Kryterium "lepszy": CAGR > E0 w obu połowach (2011-2018, 2019-2026) i dolna granica 95 %
różnicy miesięcznej vs E0 (bootstrap blokowy 12 mies.) > 0. Charakter rozpoznawczy (CEM10 dobierany na tych latach).
Wynik etapu 15 (2026-11-12): żaden filtr EPS nie spełnia kryteriów; wszystkie obniżają CAGR (E3 istotnie).

## Etap 16: linie trendu w stylu Tori Trades na wykresach miesięcznych (zapisane 2026-11-12 PRZED uruchomieniem)
Tylko strona długa (IKE). Świece miesięczne OHLC skorygowane (tabela m). Log ceny.
Szczyt / dołek lokalny w miesiącu i: high (low) jest najwyższy (najniższy) w oknie i-2 ... i+2; potwierdzony w miesiącu i+2
(linia w miesiącu t używa tylko punktów i <= t-2). Okno szukania: 60 miesięcy.
Czerwona linia: przez 2 szczyty lokalne, nachylenie <= 0, co najmniej 3 szczyty w odległości <= 3 % od linii, rozpiętość >= 6 mies.,
żadne zamknięcie miesiąca nad linią od pierwszego dotknięcia do t-1. Zielona linia: analogicznie dołki, nachylenie >= 0, żadne
zamknięcie pod linią. Przy kilku liniach: najwięcej dotknięć, potem najświeższe ostatnie dotknięcie. Trójkąt: obie linie
istnieją i zielona(t) < czerwona(t).
Przebicie: zamknięcie_t > czerwona(t) przy zamknięciu_{t-1} <= czerwona(t-1). Retest: w miesiącach t+1..t+3 low <= czerwona x 1,03
i zamknięcie >= czerwona x 0,97 -> wejście na zamknięciu miesiąca retestu (bez retestu w 3 mies. lub zamknięcie pod zieloną = brak transakcji).
Wariant bez retestu: wejście na zamknięciu miesiąca przebicia.
Stop: zielona linia przedłużona (low miesiąca < zielona -> wyjście po zielonej albo po otwarciu przy luce). Wyjście A: cel =
cena przebicia x wysokość trójkąta w momencie przebicia (exp(log czerwona - log zielona)), high >= cel -> wyjście po celu.
Wyjście B: sam stop (maks. 60 mies.). Koszt 0,1 %/stronę.
Uniwersa: U1 (prośba użytkownika) = 10 największych spółek S&P 500 po kapitalizacji w miesiącu przebicia (kapitalizacja z
pit_cap2.npy; klasy akcji jednej spółki liczone raz), 2010-2026; U2 (moc statystyczna) = wszyscy członkowie S&P 500, 1998-2026.
Miary: liczba transakcji, trafione, średni / mediana zwrot, R (zysk / ryzyko początkowe), czas trzymania, zwrot nadwyżkowy vs SPY
w tym samym okresie trzymania (średnia, 95 % z bootstrapu po miesiącach wejścia). Strategię uznaję za działającą, jeśli w U2
średni zwrot nadwyżkowy na transakcję ma dolną granicę 95 % > 0 dla co najmniej jednego wariantu (z retestem / bez; A / B) z
korektą Bonferroniego na 4 warianty (granice 98,75 %). U1 raportowane opisowo (mała liczba transakcji).
Wynik etapu 16 (2026-11-12): kryterium niespełnione (U2: żaden wariant nie ma dolnej granicy 98,75 % > 0); U1 tylko 7-10 transakcji.

## Etap 17: filtry dla linii trendu (zapisane 2026-11-12 PRZED uruchomieniem)
Transakcje z etapu 16, uniwersum U2 (S&P 500), wyjście B (sam stop), z retestem i bez (raportowane osobno).
Zamknięta lista filtrów (znane w miesiącu przebicia): F1 SPY > SMA 10 mies.; F2 zwrot 6 mies. > 0; F3 zwrot 6 mies. > 30 %;
F4 zamknięcie > SMA 10 mies.; F5 zamknięcie >= 0,85 x max 12 mies.; F6 zmienność 12 mies. poniżej mediany członków S&P 500
w tym miesiącu; F7 wysokość trójkąta >= 15 %; F8 wysokość trójkąta < 15 %; F9 wolumen miesiąca przebicia >= 1,5 x średniej
12 mies.; F10 obroty powyżej mediany członków; F11 zwrot 12 mies. spółki > zwrot SPY; F12 czerwona linia trwa >= 24 mies.
Procedura: krok 1 (szukanie) na wejściach 1998-2012: dla każdego filtra średnia nadwyżka vs SPY na transakcję i 95 % z bootstrapu
po miesiącach; wybrane = dolna granica 95 % > 0 (jeśli żaden: 2 najlepsze wg dolnej granicy) oraz kombinacja 2 najlepszych.
Krok 2 (sprawdzian, jedno spojrzenie) na wejściach 2013-2026: filtr działa, jeśli dolna granica 95 % nadwyżki > 0
z korektą Bonferroniego na liczbę wybranych filtrów. Wszystkie filtry raportowane w obu okresach dla przejrzystości.
Wynik etapu 17 (2026-11-12): w sprawdzianie 2013-2026 żaden filtr wybrany w 1998-2012 nie działa; sam sygnał też traci przewagę (-3 % vs SPY na transakcję).

## Etap 18: szukanie strategii 50-100 % rocznie (zapisane 2026-11-12 PRZED uruchomieniem)
Rodzina prostych reguł miesięcznych (zamknięta lista, 320 wariantów): uniwersum {S&P 500 point-in-time; 1000 spółek
o największych obrotach 3 mies. z ceną >= 5 USD i filtrem płynności} x ranking {zwrot 1M, 3M, 6M, 12-1} x liczba pozycji
{1, 2, 3, 5, 10} x próg {brak, 6M > 30 %} x wyjście {zamknięcie < SMA 10; rotacja: sprzedaż, gdy spółka wypada poza
2 x N najlepszych lub zamyka < SMA 10} x filtr rynku {brak, brak zakupów przy SPY < SMA 12}. Wejście: zamknięcie > SMA 10.
Równe kwoty przy wejściu, koszt 0,1 % (S&P 500) / 0,25 % (1000 płynnych) na stronę, koniec serii = ostatnia cena.
Procedura: CAGR w okresie wyboru 1998-2012 i w okresie sprawdzianu 2013-2026 (osobne symulacje). Raport: ile wariantów
>= 50 % rocznie w każdym okresie, 10 najlepszych z okresu wyboru i ich wynik w sprawdzianie, korelacja rang między okresami.
Charakter rozpoznawczy: żaden okres nie jest już nietknięty; 2026 (do września) zawiera wyjątkowo silne ruchy.
Wynik etapu 18 (2026-11-12): żaden z 320 wariantów nie daje >= 50 % (ani >= 30 %) rocznie w obu okresach; najlepsze z 1998-2012 dały w 2013-2026 21-35 %.

## Etap 19: spółki napędzające indeks (zapisane 2026-11-15 PRZED uruchomieniem)
Pomysł użytkownika: inwestować w spółki, które napędzają wzrost S&P 500. Wkład spółki i w okresie k miesięcy:
w_i(t-k) x r_i(t-k, t), gdzie w_i = kapitalizacja spółki / suma kapitalizacji członków S&P 500 w miesiącu t-k (pit_cap2.npy,
klasy akcji jednej spółki raz), r_i = zwrot w okresie. Ranking po wkładzie, k = 1, 3, 6, 12. Zasady jak CEM10: skład indeksu
w miesiącu t, wejście: zamknięcie > SMA 10 i wkład > 0; wyjście < SMA 10; brak zakupów przy SPY < SMA 12; N = 5 i 10; koszt 0,1 %.
Okres 2010-01 ... 2026-09 (kapitalizacja wiarygodna od 2010), połowy 2010-2017 i 2018-2026. Porównanie: CEM10 (ranking 6M,
6M > 30 %) na tym samym okresie, SPY, QQQ, losowy wybór (20 prób). Wariant "lepszy od CEM10", jeśli wyższy CAGR w obu połowach
i dolna granica 95 % różnicy miesięcznej (bootstrap blokowy 12 mies.) > 0. Rozpoznawcze (8 wariantów, okres znany).
Wynik etapu 19 (2026-11-15): ranking po wkładzie w indeks bije SPY i losowy wybór, ale żaden wariant nie jest lepszy od CEM10 (gorszy w 2018-2026).

## Etap 20: siła względna vs RSP i SPY (zapisane 2026-11-15 PRZED uruchomieniem, rozpoznawcze)
Ranking po RS 12 mies. (spółka / indeks) = ranking po zwrocie 12 mies. (ten sam mianownik dla wszystkich), więc testowane są filtry.
S&P 500 PIT, zasady CEM10 (6M > 30 %, > SMA 10, ranking 6M, wyjście < SMA 10, SPY < SMA 12), N = 5 i 10, 2005-01 ... 2026-09.
Filtry przy wejściu, osobno dla RSP i SPY: (a) zwrot 12M spółki > zwrot 12M indeksu; (b) linia RS (cena spółki / indeks) > SMA 10 mies.
linii RS; (c) linia RS na maksimum 12 mies. Dodatkowo ranking po RS 12M vs RSP (dla potwierdzenia równoważności z rankingiem 12M).
"Lepszy", jeśli wyższy CAGR w obu połowach (2005-2015, 2016-2026) i dolna granica 95 % różnicy vs CEM10 > 0.
Wynik etapu 20 (2026-11-15): żaden filtr RS (vs RSP ani SPY) nie poprawia CEM10; ranking RS 12M = ranking 12M, gorszy od 6M.
Etap 20b (2026-11-15): RS 6M - ranking = CEM10; filtry zwrot 6M > indeks i RS > SMA 6 nic nie zmieniają; RS na max 6M: +0,05..+0,18 pp/mies. (wszystkie przedziały obejmują 0).

## Etap 21: ranking łączony 1M + 6M (zapisane 2026-11-15 PRZED uruchomieniem)
Wynik spółki = w x ranga percentylowa zwrotu 1M + (1 - w) x ranga percentylowa zwrotu 6M (rangi wśród członków indeksu
w danym miesiącu), w = 0,5 i 1/3. Zasady CEM10: wejście > SMA 10 i 6M > 30 % (oraz wariant bez progu), wyjście < SMA 10,
filtr SPY < SMA 12, koszt 0,1 %. S&P 500 1998-2026 (połowy 1998-2012 / 2013-2026), NDX 2008-2026 (połowy 2008-2016 / 2017-2026),
N = 5 i 10. Porównanie z rankingiem 6M (CEM10) przy tych samych ustawieniach. "Lepszy": wyższy CAGR w obu połowach i dolna
granica 95 % różnicy miesięcznej (bootstrap blokowy 12 mies.) > 0. Rozpoznawcze (okresy znane, 16 porównań).
Wynik etapu 21 (2026-11-15): ranking łączony 1M + 6M gorszy od 6M we wszystkich 16 porównaniach; żaden nie spełnia kryteriów.

## Etap 22: filtr beta 0,9-1,1 (zapisane 2026-11-16 PRZED uruchomieniem)
Pomysł użytkownika: kupować tylko spółki o becie 0,9-1,1. Beta = cov(r_spółki, r_SPY) / var(r_SPY) z TYGODNIOWYCH zwrotów
(tabela w, SPY z rynek_w), liczona na koniec każdego miesiąca z okien 52, 156 i 260 tygodni (1, 3, 5 lat); wymagane >= 80 %
tygodni z danymi. Filtr przy wejściu: 0,9 <= beta <= 1,1; reszta zasad CEM10 (wejście > SMA 10, 6M > 30 % oraz wariant bez progu,
ranking 6M, wyjście < SMA 10, brak zakupów przy SPY < SMA 12, koszt 0,1 %). S&P 500 1998-2026 (połowy 1998-2012 / 2013-2026),
NDX 2008-2026 (połowy 2008-2016 / 2017-2026), N = 5 i 10. Porównanie z CEM10 bez filtra. "Lepszy": wyższy CAGR w obu połowach
i dolna granica 95 % różnicy miesięcznej (bootstrap blokowy 12 mies.) > 0. Dodatkowo opis: rozkład bety spółek kupowanych przez
CEM10 i odsetek kandydatów z betą 0,9-1,1. Rozpoznawcze (24 porównania, okresy znane).
Wynik etapu 22 (2026-11-16): filtr beta 0,9-1,1 obniża CAGR we wszystkich 24 wariantach (S&P ~10-11 %, NDX 4-13 %), w 16 istotnie; mediana bety kupowanych przez CEM10 1,2-1,3, w przedziale 0,9-1,1 tylko 9-18 % zakupów.

## Etap 22b: filtr beta > 1,5 (zapisane 2026-11-16 PRZED uruchomieniem)
Jak etap 22 (te same bety 1 / 3 / 5 lat, zasady, okresy, N, kryterium "lepszy"), ale filtr przy wejściu: beta > 1,5. 24 porównania, rozpoznawcze.
Wynik etapu 22b (2026-11-16): beta > 1,5 - przy N = 5 częściej wyżej, przy N = 10 częściej niżej niż CEM10; wszystkie 24 przedziały różnicy obejmują 0; żaden wariant nie spełnia kryteriów.

## Etap 23: "wzrost w rozsądnej cenie" - P/E względem wzrostu zysku (zapisane 2026-11-16 PRZED uruchomieniem)
Pomysł z filmu (inwestor wartościowy: nie niskie P/E, tylko P/E uczciwe względem tempa wzrostu zysku; forward P/E dla spółek
rosnących). Mechaniczna wersja; elementy uznaniowe (fosa, zarząd, przekonanie) są nietestowalne.
Dane: EPS kwartalny z SEC (/home/user/ndx/sec_q, 710 spółek, pierwsza publikacja, znany od daty złożenia; Q4 = rok - Q1..Q3),
przeliczony na bazę ceny skorygowanej: EPS x adj / close z dnia złożenia (splity). TTM = suma 4 kolejnych kwartałów.
P/E = cena skorygowana na koniec miesiąca / TTM (tylko TTM > 0, P/E <= 100). g1 = TTM / TTM sprzed 4 kwartałów - 1,
g3 = CAGR TTM z 3 lat. PEG = P/E / (100 x g), tylko 10 % <= g <= 100 %.
Uniwersum: członkowie S&P 500 point-in-time z danymi SEC; okres 2011-01 ... 2026-09; połowy 2011-2018 / 2019-2026.
Decyzje co kwartał (koniec lutego, maja, sierpnia, listopada), N = 20 równych kwot, bez rebalancingu; pozycja trzymana, dopóki
spółka jest w top 2N według swojego wskaźnika i spełnia warunki (sprzedaż = "lepsza okazja / za drogo"); koszt 0,1 %/stronę.
Warianty: S1 najniższe P/E (błąd "tanie = niskie P/E"); S2 najniższy PEG z g1; S3 najniższy PEG z g3;
S4 forward PEG z WIEDZĄ O PRZYSZŁOŚCI (faktyczny EPS następnych 4 kwartałów; nie do zrealizowania, górna granica wartości
dobrych prognoz). Odniesienia: równe wagi całego uniwersum (miesięcznie), SPY, CEM10 na tym samym uniwersum (N = 10).
"Lepszy od równych wag": wyższy CAGR w obu połowach i dolna granica 95 % różnicy miesięcznej (bootstrap blokowy) > 0.
Ograniczenie: lista 710 spółek SEC to w dużej części obecni członkowie indeksów (przeżywalność) - porównania tylko wewnątrz uniwersum.
Wynik etapu 23 (2026-11-16): niskie P/E i PEG (1 i 3 lata) ~10,2 % rocznie, poniżej równych wag uniwersum (12,8 %) i SPY (14,1 %); forward PEG z faktycznym przyszłym zyskiem 22,8 % (nierealne); CEM10 na tym samym uniwersum 21,9 %.

## Etap 24: CEM10 z limitem udziału pozycji (zapisane 2026-11-16 PRZED uruchomieniem)
Pomysł z filmu: przycinanie pozycji, która urosła za bardzo. Na koniec każdego miesiąca (po wyjściach, przed zakupami) pozycja
większa niż L kapitału jest sprzedawana do L. L = 10 % (wskazane przez użytkownika), dodatkowo 15 % i 20 %. Nadwyżka:
(a) czeka w gotówce (0 %) i jest używana do zakupów nowych pozycji przy wolnych miejscach (nowa = kapitał / N, jak w CEM10);
(b) gotówka ponad potrzeby zakupów trzymana w SPY. Odniesienia: CEM10 bez limitu, CEM10 z miesięcznym rebalancingiem do równych wag.
N = 10 i 20 (przy N = 10 równa waga = 10 %, więc limit 10 % przycina każdego zwycięzcę). Zasady CEM10 (6M > 30 %, > SMA 10, ranking 6M,
wyjście < SMA 10, SPY < SMA 12), koszt 0,1 %/stronę od każdej transakcji (także przycięć). S&P 500 1998-2026 (połowy 1998-2012 /
2013-2026), NDX 2008-2026 (połowy 2008-2016 / 2017-2026). "Lepszy": wyższy CAGR w obu połowach i dolna granica 95 % różnicy > 0. Rozpoznawcze.
Wynik etapu 24 (2026-11-16): limit 10 % obniża CAGR CEM10 (S&P N=10 18,1 vs 19,0 %, NDX N=10 21,1 vs 23,6 %, istotnie), lekko spłyca spadki; limity 15-20 % bez istotnej zmiany; nadwyżka w SPY pogłębia DD; żaden wariant nie spełnia kryteriów.

## Etap 24b: rebalancing raz w roku (zapisane 2026-11-16 PRZED uruchomieniem)
Jak etap 24, ale wyrównanie wszystkich pozycji do kapitał / N raz w roku (koniec grudnia); dla porównania co kwartał
(marzec, czerwiec, wrzesień, grudzień) i co miesiąc. Pozostałe zasady, okresy, N i kryterium bez zmian. Rozpoznawcze.
Wynik etapu 24b (2026-11-16): rebalancing (rocznie, kwartalnie, miesięcznie) nie poprawia CEM10; żaden wariant nie spełnia kryteriów (szczegóły w wyniki/r41_rebal_rok.md).

## Etap 25: arkusz użytkownika - PEG i wartość wewnętrzna Lyncha (zapisane 2026-11-16 PRZED uruchomieniem)
Arkusz: P/E = cena / EPS (TTM); g = oczekiwany wzrost EPS w % (użytkownik: średni wzrost rok do roku z poprzednich lat);
PEG = P/E / g; wartość wewnętrzna = g x EPS (P/E "uczciwe" = tempo wzrostu, Peter Lynch); potencjał = wartość / cena - 1.
Uwaga: potencjał = 1 / PEG - 1, więc oba wskaźniki dają ten sam ranking; "wartość > cena" = PEG < 1.
Odtworzenie historyczne: EPS TTM z SEC (jak etap 23, baza ceny skorygowanej), g = średnia arytmetyczna K ostatnich zmian r/r
EPS TTM (co 12 mies.), K = 3 i 5; wszystkie EPS w łańcuchu > 0, g > 0, bez górnego limitu g i P/E (jak w arkuszu).
Warianty: A_K top 20 najniższy PEG, decyzje kwartalne, trzymaj dopóki w top 40 (jak etap 23); B_K wszystkie spółki z PEG < 1
(wartość > cena), równe wagi, przebudowa co kwartał; C CEM10 (N = 10) tylko spółki z PEG_3 < 1 przy wejściu.
Uniwersum, okres, koszty, odniesienia i kryterium "lepszy" jak etap 23 (równe wagi uniwersum, SPY, CEM10 na tym uniwersum).

## Etap 25b: wartość z arkusza jako prognoza ceny za rok (zapisane 2026-11-16 PRZED uruchomieniem)
Doprecyzowanie użytkownika: wartość wewnętrzna (g x EPS) = cena, jakiej można się spodziewać za rok. Sprawdzian prognozy:
dla par (spółka, koniec lutego / maja / sierpnia / listopada) 2011-2025 z uniwersum etapu 25: prognoza = g x EPS / cena - 1,
faktycznie = cena skorygowana za 12 mies. / cena - 1 (bez dywidend poza korektą ceny). Miary: mediana i średnia faktycznej
zmiany w decylach prognozy; odsetek przypadków, gdy cena za rok >= wartość; mediana błędu (faktyczna - prognoza); średnia
korelacja rang (IC) prognozy z faktyczną zmianą per data z t-statystyką Newey-West (lag 4). K = 3 i 5. Opisowe.

## Etap 26: jak szacować wzrost zysku i ile akcja rośnie w rok (zapisane 2026-11-16 PRZED uruchomieniem)
Pytanie użytkownika: jak poprawnie "interpolować" wzrost i ile akcja może urosnąć w rok. Opisowe.
(a) Trafność prognoz wzrostu EPS TTM na następny rok (spółki z danymi SEC, końce kwartałów 2012-2025, TTM bieżący > 0):
E1 średnia arytmetyczna 3 zmian r/r (arkusz), E2 średnia 5 zmian r/r, E3 CAGR 3 lata, E4 CAGR 5 lat, E5 mediana 5 zmian r/r,
E6 nachylenie regresji log(TTM) z 5 lat (20 kwartałów, wymagane wszystkie TTM > 0), E7 ostatnia zmiana r/r, E8 zero (brak wzrostu),
E9 CAGR 3 lata obcięty do 0-30 %, E10 CAGR 3 lata przychodów (TTM). Cel: faktyczna zmiana EPS TTM za 4 kwartały.
Miary: średnia korelacja rang per kwartał (IC), mediana błędu bezwzględnego, odsetek błędów <= 10 pp, nachylenie regresji
faktycznej zmiany na prognozę (odporna: regresja kwantylowa mediany) = trwałość wzrostu.
(b) Rozkład 12-mies. zmiany ceny (skorygowanej) członków S&P 500 point-in-time 1998-2025: percentyle 5/25/50/75/95, odsetek
> +50 % i > +100 %, w podziale na kwintyle faktycznego (z wiedzą o przyszłości) wzrostu EPS w tym samym roku (2012-2025).
Wynik etapu 25 (2026-11-16): portfele z arkusza 8,7-11,5 % rocznie, poniżej równych wag (12,8 %) i SPY (14,1 %); CEM10 z filtrem PEG < 1 10,6 % vs 21,9 %. Żaden lepszy.
Wynik etapu 25b (2026-11-16): wartość g x EPS nie przewiduje ceny za rok (IC -0,001 i -0,011, decyle płaskie ~ +11 %).
Wynik etapu 26 (2026-11-16): wszystkie prognozy z przeszłego wzrostu EPS mają UJEMNE IC (-0,10..-0,19) - wzrost zysku wraca do średniej; najmniejszy błąd dają "zero" i obcięty CAGR (~25-27 pp); tylko wzrost przychodów ma słabo dodatnie IC. Roczna zmiana ceny S&P 500: mediana +9,5 %, 50 % w -9..+29 %, 90 % w -41..+69 %.

## Etap 27: forward PEG i wartość wewnętrzna z CAGR "od początku" z korektą (zapisane 2026-11-16 PRZED uruchomieniem)
Metoda użytkownika: g = CAGR EPS TTM od pierwszego dodatniego TTM w danych SEC (ok. 2008-2010) do bieżącego (okno rosnące,
min. 3 lata, oba > 0); co kwartał liczone na nowo z nowymi danymi. EPS za rok = EPS x (1 + g). Forward P/E = cena / EPS za rok;
forward PEG = forward P/E / (100 g); wartość wewnętrzna IV = EPS x 100 g (arkusz); potencjał = IV / cena - 1.
Korekta (wariant K): co kwartał regresja mediany faktycznego wzrostu TTM za rok na prognozę g ze WSZYSTKICH wcześniejszych par
(spółka, data), których wynik był już znany (min. 500 par); g_kor = a + b g; IV_kor = EPS x 100 g_kor.
Sprawdziany: (1) trafność g i g_kor dla wzrostu EPS (IC, mediana błędu) i IV/cena dla zmiany ceny za rok (IC, decyle);
(2) portfele jak etap 25: top 20 najwyższy potencjał IV (= najniższy PEG trailing), top 20 najniższy forward PEG,
wszystkie z IV > cena, wszystkie z forward PEG < 1, top 20 najwyższy potencjał IV_kor; równe wagi, decyzje kwartalne.
Uniwersum, okres (2011-2026, połowy 2011-2018 / 2019-2026), koszty, odniesienia i kryterium "lepszy" jak etap 25.
Wynik etapu 27 (2026-11-16): żaden portfel nie lepszy od równych wag (najlepszy: wszystkie z forward PEG < 1, 12,6 % vs 12,8 %); korekta uczy się ujemnego nachylenia (-0,07..-0,13); IV nie przewiduje ceny za rok (IC -0,008 i 0,000).

## Etap 27b: przeszły CAGR EPS a przyszły wzrost EPS w przedziałach (zapisane 2026-11-16 PRZED uruchomieniem, opisowe)
Dla końców kwartałów 2012-2025 (spółki z danymi SEC, TTM > 0): przeszły CAGR EPS TTM (3 lata, 5 lat, od początku danych, min. 3 lata)
w przedziałach < 0, 0-10, 10-20, 20-30, 30-50, > 50 %; w każdym: mediana i kwartyle faktycznej zmiany EPS za 1 rok, odsetek
przypadków, gdy faktyczny wzrost >= przeszły CAGR, oraz faktyczny CAGR za kolejne 3 lata (gdy dostępny, oba końce > 0).
Wynik etapu 27b (2026-11-16): im wyższy przeszły CAGR EPS, tym niższy przyszły wzrost (CAGR 3 l. > 50 %: mediana za rok -5 %, za 3 lata 5 %/rok; < 0 %: +28 % / 23 %/rok); kolejne lata zbiegają do ~10 %.

## Etap 28: wartość wewnętrzna z prognozą jakości analityków (zapisane 2026-11-16 PRZED uruchomieniem)
Historii konsensusu analityków brak (EODHD fundamentals niedostępne w tym planie: 403). Symulacja: g_hat = faktyczny wzrost
EPS TTM za 4 kwartały (wiedza o przyszłości) + błąd; błąd ~ N(b, s): (s, b) = (0, 0) idealna prognoza, (10 pp, +5 pp),
(20 pp, +5 pp), (35 pp, +5 pp) (analitycy są przeciętnie zbyt optymistyczni); ziarno 20261116. Odniesienie: g = 10 % dla wszystkich.
IV = EPS TTM x 100 g_hat (arkusz, tylko g_hat > 0); potencjał = IV / cena - 1. Sprawdziany (decyzje kwartalne 2011-2025):
(1) IC potencjału z faktyczną zmianą ceny za rok i kwintyle; (2) portfele: top 20 najwyższy potencjał (trzymaj w top 40) i
wszystkie z IV > cena, jak etap 27. Uniwersum, okres, koszty, odniesienia jak etap 27. Opisowe (wiedza o przyszłości - nierealne).
Wynik etapu 28 (2026-11-16): z wiedzą o przyszłym wzroście (nawet z błędem 35 pp) top 20 IV daje 24-27 % rocznie; bez prognozy (g = 10 %) 10 %. IV porządkuje spółki (IC 0,08-0,14), ale jako cena docelowa myli się o ~70 pp. Symulowany błąd jest niezależny od informacji rynku - zawyża wynik względem konsensusu, który jest już w cenie.

## Etap 29: strategia użytkownika - PEG <= 1, top N po potencjale IV, roczna przebudowa, kwartalne przycinanie (zapisane 2026-11-16 PRZED uruchomieniem)
Kandydaci: forward PEG <= 1 (PEG = cena / (EPS x (1 + g)) / (100 g), g > 0) i IV > cena (IV = EPS x 100 g), ranking malejąco po
potencjale IV / cena - 1; N = 10 i 20. Przebudowa raz w roku (koniec lutego): (R1) trzymaj pozycję, dopóki ma potencjał
(IV > cena i PEG <= 1), (R2) trzymaj tylko, jeśli nadal w top N; wolne miejsca = kolejni z rankingu, kwota = kapitał / N
(z dostępnej gotówki). Co kwartał (luty, maj, sierpień, listopad) pozycja > L kapitału przycinana do L, L = 7 % i 10 %
(oraz bez przycinania); gotówka czeka (0 %) do następnej przebudowy rocznej. Wzrost g: (A) CAGR EPS od początku danych
(metoda z etapu 27, realna), (B) faktyczny wzrost + błąd N(+5 pp, 10 pp) (symulacja jakości analityka, wiedza o przyszłości,
nierealne, górna granica). Koszt 0,1 %/stronę (także przycięcia). Uniwersum, okres, połowy, odniesienia, kryterium jak etap 27.
Wynik etapu 29 (2026-11-16): wersja realna (CAGR od początku) 7,1-11,7 %, żadna nie lepsza od równych wag; z prognozą jakości analityka (nierealne) 15-20 %, 10 z 12 lepszych; przycinanie 7 % kosztuje 4-5 pp przy N = 10.

## Etap 29b: rozkład różnicy etap 28 (26 %) vs etap 29 (18-20 %) (diagnostyka, 2026-11-16)
Wariant B (prognoza jak analityk), N = 20 i 10, bez przycinania: częstotliwość decyzji (kwartalnie, trzymaj w top 2N jak etap 28 /
raz w roku jak etap 29 R1) x filtr PEG <= 1 (bez / z).
Wynik etapu 29b: różnica wynika z częstotliwości decyzji (kwartalnie 26,4 % vs raz w roku 16-20 %); filtr PEG <= 1 nie szkodzi (przy rocznych decyzjach pomaga +1,3..+4 pp). Kwartalne decyzje z prognozą opartą na przyszłości korzystają z niej częściej - to część przewagi nierealnej.

## Etap 29c: sprawdzanie PEG i wartości (fair value) co miesiąc (zapisane 2026-11-16 PRZED uruchomieniem)
Jak etap 29 (PEG <= 1 i IV > cena = akcja "tania", ranking po potencjale IV), bez przycinania, ale decyzje: co miesiąc / co kwartał /
raz w roku. Trzymanie: (R1) dopóki tania (IV > cena i PEG <= 1), (R3) dopóki w top 2N. Wolne miejsca = kolejni z rankingu, kwota =
kapitał / N z gotówki. Wzrost A (CAGR EPS od początku, realne) i B (jak analityk, nierealne). N = 10 i 20. Reszta jak etap 29.
Wynik etapu 29c (2026-11-16): realne (CAGR EPS) 8,7-12,5 %, żaden lepszy; z prognozą jak analityk co miesiąc 26-27 % (DD -21..-28 %), co kwartał podobnie, raz w roku 18-20 %.

## Etap 30: wzrost z ważonej średniej kwartalnych zmian przychodów r/r (metoda użytkownika) (zapisane 2026-11-16 PRZED uruchomieniem)
Metoda użytkownika: g = 0,1 x gQ(t-3) + 0,2 x gQ(t-2) + 0,3 x gQ(t-1) + 0,4 x gQ(t), gdzie gQ = zmiana r/r przychodów kwartału
(4 ostatnie znane kwartały, kolejne, odstępy 75-110 dni; kwartał rok wcześniej > 0; znany od późniejszej daty złożenia z obu).
Wariant: średnia arytmetyczna tych 4 zmian. g używane jako prognoza wzrostu EPS na następny rok: IV = EPS TTM x 100 g, PEG = P/E / (100 g),
forward PEG jak etap 29. Sprawdziany: (1) IC g z faktyczną zmianą EPS TTM za 4 kwartały i potencjału IV z ceną za rok (decyzje kwartalne);
(2) portfele jak etap 29c: kandydaci PEG <= 1 i IV > cena, ranking po potencjale, N = 10 i 20, decyzje co miesiąc / kwartał / rok,
trzymanie dopóki tania (R1) albo w top 2N (R3), bez przycinania. Uniwersum, okres 2011-2026, koszty, odniesienia, kryterium jak etap 29c.
Wynik etapu 30 (2026-11-16): ważony wzrost przychodów najlepiej z historycznych prognoz przewiduje wzrost EPS (IC 0,133, t 11,8), ale potencjał IV z nim nie przewiduje ceny (IC -0,04); portfele 10,8-15,8 % (najlepszy N=10 co miesiąc 14,6 % ważona / 15,8 % arytm.), żaden nie spełnia kryteriów; wynik w całości z 2019-2026 (2011-18: 2,7-6,4 %).

## Etap 31: EPS 5 lat > 15 % i niskie forward P/E (zapisane 2026-11-16 PRZED uruchomieniem)
Strategia użytkownika: kandydaci = CAGR EPS TTM z 5 lat > 15 % (oba końce > 0, znane na datę decyzji); ranking rosnąco po forward P/E =
cena / (EPS TTM x (1 + g)), tylko forward EPS > 0. g (estymata wzrostu EPS): (A) ważona średnia kwartalnych zmian przychodów r/r (etap 30,
metoda użytkownika), (B) g = 0 (zwykłe trailing P/E, kontrola: czy estymata coś dodaje), (C) faktyczny wzrost + błąd 10 pp (jak analityk, nierealne).
N = 10 i 20; decyzje co miesiąc / kwartał / rok; trzymanie (R1) dopóki spełnia warunek EPS 5 lat > 15 %, (R3) dopóki w top 2N.
Uniwersum, okres 2011-2026, koszty, odniesienia, kryterium "lepszy" jak etap 29c. 36 wariantów, rozpoznawcze.
Poprawka etapu 31 (2026-11-16, PRZED wynikami; pierwsze uruchomienie przerwane bez wyników): użytkownik doprecyzował regułę: zamiast progu
EPS 5 lat > 15 % -> co decyzję 40 spółek z najwyższym CAGR EPS z 5 lat (wśród członków S&P 500 z dodatnim EPS), z nich 10 z najniższym
forward P/E. N = 10 (dodatkowo 20 dla porównania). Trzymanie: (R1) dopóki spółka jest w top 40 po EPS 5 lat, (R3) dopóki w top 2N rankingu forward P/E
wśród tej czterdziestki. Reszta bez zmian.
Wynik etapu 31 (2026-11-16): top 40 po EPS 5 lat + najniższe forward P/E: 5,9-10,9 % rocznie, wszystkie poniżej równych wag (12,8 %); 2011-2018 ok. 0 %; estymata z przychodów dodaje ok. +1 pp względem trailing P/E.

## Etap 32: GARP (wzrost w rozsądnej cenie, wersja Lyncha) (zapisane 2026-11-16 PRZED uruchomieniem)
Reguły (z literatury, bez dopasowania do wyników): (1) umiarkowany wzrost: CAGR EPS TTM z 5 lat w przedziale 10-30 % (wyklucza odbicia
z niskiej bazy i spółki cykliczne na szczycie), (2) stabilność: EPS TTM > 0 w każdym z 6 punktów rocznych i wzrost r/r w co najmniej 4 z 5 lat,
(3) wzrost trwa: ważona średnia kwartalnych zmian przychodów r/r (etap 30) > 5 %, (4) cena: PEG = P/E / (100 g) <= 1, gdzie g = mniejsza z
(CAGR EPS 5 lat, ważony wzrost przychodów) - konserwatywnie. Ranking rosnąco po PEG, N = 10 i 20, decyzje co miesiąc i co kwartał,
trzymanie dopóki spełnia warunki (R1). Warianty: G1 pełny GARP; G2 bez warunku stabilności; G3 pełny GARP + zamknięcie miesiąca nad SMA 10
(trend, jak w CEM10). Uniwersum, okres 2011-2026, koszty, odniesienia i kryterium "lepszy" jak etap 29c. Rozpoznawcze (12 wariantów).
Wynik etapu 32 (2026-11-16): reguły zbyt ostre - kandydatów w miesiącu mediana 1-4,5, portfel głównie w gotówce, CAGR 0,1-4,2 %; test nieinformacyjny.
Odstępstwo 10 / etap 32b (zapisane PO wyniku etapu 32, PRZED uruchomieniem 32b; wynik 32 znany tylko co do liczby kandydatów i zwrotu):
g = CAGR EPS z 5 lat (jak u Lyncha, bez minimum z przychodami), filtry (1) EPS 5 lat 10-30 %, (2) stabilność >= 4 z 5 lat, (3) ważony wzrost przychodów > 5 %;
ranking rosnąco po PEG = P/E / (100 g); warianty progu: bez progu (zawsze top N) i PEG <= 1,5; G3 jak wyżej + nad SMA 10. Reszta jak etap 32.
Diagnostyka etapów 31 i 32b (2026-11-16): CAGR EPS 5 lat wymaga TTM sprzed 5 lat, a dane SEC zaczynają się ok. 2009-2010 -> w 2011-2014 mogło brakować kandydatów (portfel w gotówce). Ponowne uruchomienie z liczbą kandydatów wg lat i CAGR od 2015-03 (porównanie z równymi wagami od tej samej daty).
Wynik etapu 32b (2026-11-16): dane EPS 5 lat dostępne od 2015 (2011-2014 bez kandydatów). Od 2015-03: GARP 4,2-11,9 % vs równe wagi 11,4 %; etap 31 od 2015-03: metoda użytkownika 9,8-12,6 %, trailing P/E 8,4-13,1 %, jak analityk 11,4-15,5 %.

## Etap 33: strategia użytkownika - szybki wzrost EPS i przychodów, PEG z estymaty, przycinanie, cena docelowa (zapisane 2026-11-16 PRZED uruchomieniem)
Decyzje co miesiąc, 10 miejsc (nowa pozycja = kapitał / 10). g = ważona średnia kwartalnych zmian przychodów r/r (etap 30, estymata użytkownika).
Kandydaci: EPS TTM > 0, wzrost EPS TTM r/r >= 25 % i g >= 25 %; ranking malejąco po wzroście EPS TTM r/r (najszybciej rosnące);
kupno tylko przy PEG = P/E / (100 g) <= 1. Trzymane pozycje: PEG > 1 i udział > 7 % -> przycięcie do 7 % (gotówka czeka na kolejne zakupy).
Sprzedaż całości, gdy: (a) pogorszenie: wzrost EPS TTM r/r albo g niższe niż 3 miesiące wcześniej (wariant P) / spadek: EPS TTM r/r < 0 albo
ostatni kwartał przychodów r/r < 0 (wariant S); (b) cena docelowa = mediana P/E z ostatnich 36 mies. (tylko P/E > 0, min. 12 mies.) x EPS TTM x (1 + g)
niższa niż 3 miesiące wcześniej. Warianty: P i S, każdy z regułą (b) i bez niej, z przycinaniem i bez (8 wariantów). Koszt 0,1 %/stronę.
Uniwersum: członkowie S&P 500 z danymi SEC, 2011-2026 (połowy 2011-2018 / 2019-2026) i od 2015-03. Odniesienia: równe wagi, SPY, CEM10 (etap 27).
"Lepszy": wyższy CAGR w obu połowach i dolna granica 95 % różnicy vs równe wagi > 0. Rozpoznawcze.
Wynik etapu 33 (2026-11-16): 6,7-11,4 % rocznie (od 2015: 6,4-12,8 % vs równe wagi 11,4 %, CEM10 25,9 %); najlepsze: sprzedaż tylko przy spadku r/r, bez ceny docelowej i bez przycinania (11,4 %); wariant 'pogorszenie' istotnie gorszy od równych wag.

## Etap 34: screener użytkownika (Scrab) - mały indeks top 10 po potencjale ceny docelowej (zapisane 2026-11-16 PRZED uruchomieniem)
Kryteria ze screenshotu i ich odtworzenie z danych dostępnych na datę decyzji (prognoz analityków i ich cen docelowych brak w historii):
forward PEG <= 1,5 (cena / (EPS TTM x (1 + g)) / (100 g)); wzrost EPS na 2 lata >= 10 % -> g >= 10 % (g = ważona średnia kwartalnych zmian
przychodów r/r, estymata użytkownika); P/E (TTM) <= 40 i > 0; ROE >= 15 % (zysk netto TTM / ostatni kapitał własny > 0, SEC); dług / kapitał <= 1
(dług = LongTermDebt albo część długoterminowa + bieżąca, + krótkoterminowe pożyczki i commercial paper; brak tagów długu = 0);
potencjał ceny docelowej >= 50 %, cena docelowa = mediana P/E z 36 mies. x EPS TTM x (1 + g) (definicja użytkownika z etapu 33).
Co miesiąc ranking malejąco po potencjale, portfel = top 10 (równe kwoty dla nowych; wypadnięcie z top 10 = sprzedaż, wolne miejsce = kolejna
z rankingu). Warianty: Z1 pełny screener; Z2 bez progu potencjału 50 % (sam ranking); Z3 jak Z1, decyzje co kwartał; Z4 jak Z1 z g jak analityk
(faktyczny wzrost EPS + błąd 10 pp, nierealne). Uniwersum S&P 500 PIT z danymi SEC, 2011-2026 i od 2015-03; koszty, odniesienia, kryterium jak etap 33.
Wynik etapu 34 (2026-11-16): z estymatą użytkownika (przychody ważone) 6,7-12,8 % (równe wagi 12,8 %, od 2015 9,7-12,9 % vs 11,4 %); z prognozą jak analityk (nierealne) 25,2 % (od 2015 30,3 %, CEM10 25,9 %). Ograniczenia: cena docelowa = formuła użytkownika, nie analityków; brak tagów długu w SEC = D/E 0.

## Etap 35: co w fundamentach 5 lat wcześniej wskazywało największych wygranych (zapisane 2026-11-17 PRZED uruchomieniem, opisowe)
Kohorty: koniec marca 2011 ... 2021 (11 lat); spółki = członkowie S&P 500 point-in-time z danymi SEC. Wynik: maksymalny zwrot w 5 lat =
max(zamknięcie miesiąca w t+1 ... t+60) / zamknięcie w t - 1 (ceny skorygowane), dodatkowo zwrot po 5 latach. "Wielki wygrany" = górne 10 % maks. zwrotu w kohorcie.
Cechy (znane na t, wg dat złożenia raportów): EPS TTM (baza ceny skorygowanej): wzrost r/r 1 rok, CAGR 2 / 3 / 5 lat, przyspieszenie (wzrost 1 r. teraz - rok
wcześniej), liczba lat wzrostu z 5; przychody TTM: wzrost 1 rok, CAGR 2 / 3 / 5 lat, ostatni kwartał r/r, ważona średnia kwartałów (estymata użytkownika),
przyspieszenie; marża operacyjna TTM, zmiana 1 i 3 lata; wycena: E/P (zysk netto TTM / kapitalizacja), P/E (dodatnie), S/P (przychody / kapitalizacja),
PEG (P/E / CAGR EPS 3 lata), forward P/E i potencjał ceny docelowej użytkownika (mediana P/E 36 mies. x EPS x (1 + estymata)); jakość: ROE, dług / kapitał;
wielkość: log kapitalizacji; kontrole cenowe: zwrot 6 i 12 mies.
Miary: korelacja rang (Spearman) cechy z maks. zwrotem w każdej kohorcie, średnia i t (kohorty jako niezależne obserwacje, n = 11, dla cech 5-letnich mniej);
zgodność znaku w kohortach 2011-2015 i 2016-2021; odsetek wielkich wygranych w kwintylach cechy; mediany cech wielkich wygranych vs reszty.
Wielokrotne testy: ~30 cech -> próg Bonferroniego |t| > 3,3 (5 % / 30). Ograniczenia: lista spółek SEC to głównie obecni członkowie indeksów (przeżywalność),
kohorty nakładają się w czasie (okna 5-letnie).
Wynik etapu 35 (2026-11-17): próg Bonferroniego przechodzą tylko CAGR przychodów 5 lat i liczba lat wzrostu EPS (oba tylko 7 kohort 2015-2021); żadna miara wyceny nie wskazywała przyszłych wielkich wygranych; korelacje <= 0,10.

## Etap 36: wybór po wzroście przychodów 5 lat (vs EPS 5 lat), dług / kapitał < 1, PEG tylko jako moment wejścia (zapisane 2026-11-17 PRZED uruchomieniem)
Pomysł użytkownika po etapie 35. Co roku na koniec marca lista docelowa = top N członków S&P 500 (z danymi SEC) po rankingu: (R) CAGR przychodów TTM z 5 lat
albo (E) CAGR EPS TTM z 5 lat; filtr dług / kapitał < 1 (wariant z filtrem i bez). Sprzedaż w marcu, gdy spółka wypadła z top 2N listy.
Wejście (sprawdzane co miesiąc dla spółek z listy, których nie mamy, przy wolnym miejscu): (W0) od razu; (W1) PEG <= 1; (W2) PEG <= 1,5;
PEG = P/E TTM / (100 x CAGR EPS 5 lat) (EPS > 0, CAGR > 0); niespełnione = gotówka (0 %) czeka. N = 10 i 20; kwota = kapitał / N. Koszt 0,1 %/stronę.
Okres 2015-03 ... 2026-09 (dane 5-letnie od 2015). Odniesienia od 2015-03: równe wagi uniwersum, SPY, CEM10 na tym samym uniwersum.
"Lepszy": wyższy CAGR w obu połowach (2015-03 ... 2020-12, 2021-01 ... 2026-09) i dolna granica 95 % różnicy vs równe wagi > 0. Rozpoznawcze (24 warianty).
Wynik etapu 36 (2026-11-17): ranking po przychodach 5 lat + dług < 1, kupno od razu, N = 20: 18,9 % rocznie (równe wagi 11,4 %, SPY 13,9 %, CEM10 25,9 %), lepszy w obu połowach, przedział różnicy obejmuje 0; PEG jako moment wejścia obniża wynik; EPS 5 lat zamiast przychodów ~ rynek.

## Etap 37: przychody 5 lat > +50 %, FCF > 0, PEG z wykładniczej projekcji EPS (zapisane 2026-11-17 PRZED uruchomieniem)
Doprecyzowanie użytkownika po etapie 36. Filtry na koniec marca: łączny wzrost przychodów TTM w 5 lat > +50 % (CAGR > 8,45 %); FCF z ostatniego
rocznego raportu (przepływy operacyjne - capex, SEC, znane na datę) > 0; dług / kapitał < 1 (jak etap 36). PEG = P/E TTM / (100 g), g = CAGR EPS z 5 lat
(projekcja wykładnicza EPS x (1 + g)^n na kolejne 5 lat ma to samo roczne tempo). Warianty (N = 10 i 20, lista co marzec, sprzedaż po wypadnięciu z top 2N):
F1 ranking po CAGR przychodów, kupno od razu; F2 jak F1, wejście przy PEG <= 1; F3 jak F1, wejście przy PEG <= 1,5; F4 ranking rosnąco po PEG (PEG jako wybór),
kupno od razu; F5 jak F1 bez filtra długu; F6 CAGR przychodów > 50 % rocznie (dosłowne odczytanie), FCF > 0, dług < 1, od razu.
Okres, koszty, odniesienia i kryterium jak etap 36. Rozpoznawcze (12 wariantów).
Wynik etapu 37 (2026-11-17): F1 (przychody 5 l. > +50 %, FCF > 0, dług < 1, ranking po przychodach, od razu) N = 20: 19,1 % rocznie, N = 10: 16,8 %; filtr FCF ~ bez zmian vs etap 36; PEG jako wejście i jako ranking obniża wynik; >50 % rocznie - za mało spółek.

## Etap 38: Lynch PEG = P/E / PRZYSZŁY wzrost EPS, PEG < 2, ROE > 15 %, dług < 1, przychody 5 lat > +50 %, 10 spółek co rok (zapisane 2026-11-17 PRZED uruchomieniem)
Uwaga użytkownika: PEG Lyncha używa przyszłego wzrostu EPS (w etapach 36-37 g = przeszły CAGR EPS 5 lat). Historii prognoz brak, więc g (przyszły wzrost EPS)
w trzech wersjach: (A) estymata użytkownika - ważona średnia kwartalnych zmian przychodów r/r; (B) przeszły CAGR EPS 5 lat (projekcja); (C) faktyczny wzrost
EPS TTM za 4 kwartały + błąd N(+5 pp, 10 pp) (jak analityk, nierealne). PEG = P/E TTM / (100 g), tylko EPS > 0 i g > 0.
Na koniec marca: filtry łączny wzrost przychodów 5 lat > +50 %, ROE > 15 %, dług / kapitał < 1, PEG < 2; z przechodzących 10 spółek wg rankingu
(R) CAGR przychodów 5 lat malejąco albo (P) PEG rosnąco; portfel = dokładnie ta dziesiątka do następnego marca (wymiana spółek spoza nowej dziesiątki).
Wariant kontrolny bez filtra PEG (ranking R). Okres 2015-03 ... 2026-09, koszty, odniesienia i kryterium jak etap 36. Rozpoznawcze (7 wariantów).
Technicznie: macierze wskaźników zapisywane do /home/user/ndx/wskazniki_cache.npz (kolejne etapy bez ponownego liczenia).
Uzupełnienie etapu 38 (2026-11-17, PRZED wynikami): użytkownik dodał filtr kapitalizacji > 10 mld USD (large cap; kapitalizacja point-in-time
/home/user/ndx/pit_cap2.npy na koniec marca). Warianty etapu 38 liczone dodatkowo z tym filtrem (skrypt r59b z cache wskaźników); wyniki obu wersji raportowane.
Wynik etapu 38/38b (2026-11-17): filtr > 10 mld podnosi wynik (kontrola bez PEG: 16,1 -> 20,9 %); PEG < 2 z realną estymatą obniża (> 10 mld: 15,2-16,8 %); tylko PEG z wiedzą o przyszłości (C) daje istotną przewagę (18,1-20,1 %).

## Etap 39: przychody rosną co roku o >= 10 % przez 5 lat ("słupki rosną") + ROE, dług, > 10 mld, PEG < 2; miary ryzyka (zapisane 2026-11-17 PRZED uruchomieniem)
Doprecyzowanie użytkownika: zamiast łącznego wzrostu przychodów 5 lat > +50 % - każda z 5 zmian rocznych przychodów TTM (t vs t-1 rok, ..., t-4 vs t-5)
>= +10 % (łącznie wtedy >= +61 %). Reszta jak etap 38b z filtrem > 10 mld: ROE > 15 %, dług / kapitał < 1; warianty: bez PEG (ranking po CAGR przychodów 5 lat),
PEG Lyncha < 2 z estymatą użytkownika (ranking po przychodach / po najniższym PEG), PEG < 2 z przeszłym CAGR EPS 5 lat (ranking po przychodach);
dla porównania te same warianty z warunkiem łącznym (etap 38b). Dodatkowe miary: maks. spadek, Sharpe (miesięczny, bez stopy wolnej), Calmar = CAGR / |maxDD|,
średni udział w akcjach. 10 spółek co marzec, 2015-03 ... 2026-09. Rozpoznawcze.
Wynik etapu 39 (2026-11-17): warunek "co roku >= +10 %" przy > 10 mld daje 0-13 kandydatów w marcu (portfel 27-60 % w akcjach), CAGR 4,5-6,8 % - test nieinformacyjny.
Etap 39b (zapisane PO wyniku 39, PRZED uruchomieniem, odstępstwo 11): łagodniejsze wersje "słupków": (S2) >= +10 % w co najmniej 4 z 5 lat i łącznie > +50 %;
(S3) przychody nie spadają w żadnym roku (każda zmiana roczna > 0 %) i łącznie > +50 %. Reszta jak etap 39.
Wynik etapu 39b (2026-11-17): ostrzejsze warunki stabilności przychodów zmniejszają liczbę spółek i wynik (S1 4,5-6,8 %, S2 11-16 %, S3 8,8-12,4 % vs łącznie > +50 %: 15,2-20,9 %); PEG < 2 obniża maks. spadek o 7-20 pp kosztem 4-5 pp CAGR, Calmar podobny lub nieco lepszy.

## Etap 40: po prostu top 10 po CAGR przychodów 5 lat (zapisane 2026-11-17 PRZED uruchomieniem)
Ranking malejąco po CAGR przychodów TTM z 5 lat wśród członków S&P 500 z danymi SEC; 10 równych pozycji; dokładnie top 10 (wymiana spoza dziesiątki).
Warianty filtrów: (a) bez filtrów, (b) kapitalizacja > 10 mld, (c) > 10 mld + dług / kapitał < 1, (d) > 10 mld + dług < 1 + ROE > 15 % (= kontrola etapu 38b).
Przebudowa: raz w roku (marzec) i co miesiąc. Okres 2015-03 ... 2026-09; miary: CAGR, połowy, maxDD, Sharpe, Calmar, różnica vs równe wagi spółek > 10 mld. 8 wariantów.
Wynik etapu 40 (2026-11-17): sam ranking po przychodach 5 lat bez filtrów 3,4-8,2 % (poniżej rynku); każdy filtr jakości dodaje (> 10 mld, dług < 1, ROE > 15 %) - pełny zestaw roczny 20,9 %.

## Etap 41: kiedy sprzedać - które pogorszenie fundamentów zapowiada koniec wzrostu ceny (zapisane 2026-11-18 PRZED uruchomieniem, opisowe)
Obserwacje: spółka x koniec miesiąca, członkowie S&P 500 z danymi SEC, 2012-01 ... 2025-09 (12 mies. naprzód). Podzbiór "liderzy" = zwrot 6 mies. > +30 %
i zamknięcie nad SMA 10 (spółki, które się trzyma). Wyniki: nadwyżka zwrotu 6 i 12 mies. nad równymi wagami uniwersum; P(spadek >= 25 % od ceny w t
w ciągu 6 mies.); P(zwrot 12 mies. < 0).
Sygnały (znane na t): przychody - ostatni kwartał r/r < 0; spadek wzrostu r/r o >= 10 pp vs 3 mies. wcześniej (hamowanie); ważona estymata użytkownika
niższa niż 3 mies. wcześniej; EPS TTM r/r < 0; spadek wzrostu EPS r/r o >= 10 pp vs 3 mies.; marża operacyjna TTM niższa o >= 2 pp r/r; ROE niższe o
>= 5 pp r/r; dług / kapitał wyższy o >= 0,2 r/r; FCF niższy niż rok wcześniej; FCF < 0; P/E > 1,5 x mediana P/E z 36 mies.; technicznie: zamknięcie pod SMA 10.
Miary: średnia nadwyżka przy sygnale vs bez, różnica z 95 % bootstrapem blokowym po miesiącach; korelacja rang wielkości ciągłych (zmiany) z nadwyżką 12 mies.
(średnia po miesiącach, t Newey-West, lag 12); macierz korelacji rang sygnałów ciągłych między sobą. Wielokrotne testy: ~13 sygnałów x 2 grupy -> |t| > 3.
Wynik etapu 41 (2026-11-18): pogorszenie fundamentów nie przewiduje słabszego zwrotu (cena już to wyceniła); hamowanie przychodów, FCF < 0 i cena pod SMA 10 ok. podwajają ryzyko spadku >= 25 % w 6 mies.; najlepszy moment wyjścia nadal cenowy.

## Etap 42: ROE jako warunek trzymania / sygnał sprzedaży (zapisane 2026-11-18 PRZED uruchomieniem)
Pomysł użytkownika: trzymaj, dopóki ROE >= 10 % i nie spada r/r. Sygnały (ROE = zysk netto TTM / kapitał, znane na t): R1 ROE < 10 %; R2 przejście poniżej 10 %
(rok wcześniej >= 10 %); R3 ROE niższe niż rok wcześniej (o > 1 pp); R4 = R1 lub R3 (warunek trzymania niespełniony); R5 ROE niższe r/r o > 1 pp i < 15 %.
(a) Opis jak etap 41 (nadwyżka 12 mies., P(spadek >= 25 % w 6 mies.), wszyscy i liderzy). (b) Reguła wyjścia w strategii etapu 38b (d): co marzec 10 spółek > 10 mld,
dług < 1, ROE > 15 %, ranking po CAGR przychodów 5 lat; wyjście co miesiąc: brak (trzymaj do marca) / sygnał R1..R5 / zamknięcie pod SMA 10 / R4 lub SMA 10;
sprzedane miejsce czeka w gotówce do marca. 2015-03 ... 2026-09; CAGR, maxDD, Sharpe, Calmar. Rozpoznawcze.
Wynik etapu 42 (2026-11-18): wyjście przy ROE spadającym r/r i < 15 % (R5) lub ROE < 10 % (R1) lekko poprawia strategię (21,4-21,9 % vs 20,9 %, DD -35..-38 % vs -41 %, Sharpe 1,03-1,04 vs 0,96); wyjście przy każdym spadku ROE r/r (R3) za częste (6,1 %); u liderów R5 -4,6 pp/12 mies. (95 %, nie Bonferroni).

## Etap 43: inwestowanie długoterminowe - trzymaj, dopóki fundamenty się zgadzają; sprzedaż przy załamaniu fundamentów lub przewartościowaniu (zapisane 2026-11-18 PRZED uruchomieniem)
Podejście użytkownika: kupno spółek dobrych fundamentalnie i trzymanie latami (bez patrzenia na wykres), sprzedaż tylko, gdy fundamenty się łamią albo spółka jest przewartościowana.
Wybór i kupno: jak etap 38b (d) - > 10 mld, dług / kapitał < 1, ROE > 15 %, ranking po CAGR przychodów 5 lat; maks. 10 pozycji; wolne miejsca uzupełniane
w terminach kontroli kolejnymi z bieżącego rankingu (których nie mamy i które nie mają aktywnego sygnału sprzedaży). BRAK corocznej wymiany - pozycja trwa do sygnału.
Kontrola sygnałów raz na kwartał po sezonie raportów (luty, maj, sierpień, listopad). Sygnały sprzedaży (wszystkie znane na datę kontroli):
X1 P/E > 1,5 x mediana P/E z 5 lat (60 mies., min. 36); X2 P/E > 2 x mediana P/E z 5 lat; X3 PEG z mediany wzrostu = P/E / (100 x mediana 5 rocznych zmian EPS TTM r/r) > 2
(lub mediana <= 0); X4 PEG bieżący = P/E / (100 x wzrost EPS TTM r/r) > 2 (wzrost <= 0 -> sygnał X5); X5 EPS TTM r/r < 0; X6 dług / kapitał > 1;
X7 przychody (ostatni kwartał r/r) < 0 przy medianie 5 rocznych zmian > 0 (spadek wbrew normie); X8 załamanie = X5 lub X6 lub X7; X9 załamanie lub przewartościowanie = X8 lub X2;
X10 X5 przez 2 kolejne kontrole (potwierdzony spadek EPS). Odniesienia: kupno bez sprzedaży (trzymaj zawsze, wolne miejsca tylko po zniknięciu spółki),
coroczna wymiana (etap 38b), równe wagi spółek > 10 mld, SPY. 2015-03 ... 2026-09; CAGR, połowy, maxDD, Sharpe, Calmar, średni czas trzymania, liczba sprzedaży.
Ograniczenie: 11,5 roku danych - kilka pełnych 5-letnich cykli trzymania. Rozpoznawcze.
Etap 43 - dodatek rozpoznawczy PO wynikach (nie rejestrowany wcześniej): X5 lub X6 (EPS r/r < 0 lub dług / kapitał > 1) - kombinacja dwóch najlepszych pojedynczych reguł; wynik traktować jako dopasowany do danych.
Wynik dodatku (po wynikach): X5 lub X6 -> 18,9 % rocznie, DD -29 %, Sharpe 0,99, Calmar 0,65, mediana trzymania 1 rok, 61 sprzedaży.

## Etap 44: CEM10 z filtrem zadłużenia (zapisane 2026-11-18 PRZED uruchomieniem)
CEM10 (co miesiąc: zamknięcie > SMA 10 i zwrot 6M > +30 %, ranking po 6M, 10 pozycji, wyjście < SMA 10, brak zakupów przy SPY < SMA 12, koszt 0,1 %)
na członkach S&P 500 z danymi SEC (cache r59). Warianty: bez filtra; przy zakupie dług / kapitał < 1; < 0,5 (brak danych o długu = odrzucona);
dodatkowo wariant "< 0,5 lub brak danych" (brak danych przepuszczony) i wyjście także przy dług / kapitał > 1. Okres 2011-01 ... 2026-09 i od 2015-03;
CAGR, połowy (2011-2018 / 2019-2026), maxDD, Sharpe, Calmar, różnica vs CEM10 bez filtra (bootstrap blokowy). Rozpoznawcze.
Wynik etapu 44 (2026-11-18): filtr długu w CEM10 obniża maks. spadek o 2-5 pp; CAGR 2011-26 lekko niższy (< 1: 20,5 vs 21,7 %), 2015-26 wyższy (25,7 vs 22,8 %); wariant przepuszczający brak danych najlepszy (24,1 / 29,4 %), ale to po części efekt doboru spółek bez danych SEC.
Etap 44b (2026-11-18, po wynikach 44, kontrola): CEM10 tylko na spółkach z danymi dług / kapitał, bez progu - rozdziela efekt dostępności danych od progu.
Wynik etapu 44b: CEM10 tylko na spółkach z danymi o długu, bez progu: 2011-26 21,2 % / DD -30 %, 2015-26 28,4 % / -30 %; próg < 1 przy tych samych spółkach obniża do 20,5 / 25,7 %, < 0,5 do 19,8 / 24,1 % - sam próg długu nie pomaga, poprawa w 44 wynikała z doboru spółek z danymi.

## Etap 45: screener "low risk, high reward" ze zrzutu użytkownika (zapisane 2026-11-18 PRZED uruchomieniem)
Kupno (wszystkie warunki, znane na datę): łączny wzrost przychodów TTM 5 lat > +50 %; przychody TTM r/r > +5 %; EPS TTM r/r > +5 %; ROE > 15 %; 0 <= dług / kapitał < 1;
FCF (ostatni rok) > 0; PEG (5Y exp-base) = P/E / (100 x CAGR EPS 5 lat) w (0, 1); bez sektorów Financials, Materials, Energy, Utilities, Real Estate
(GICS z /home/user/eodhd-data/gics.csv dla obecnych członków, dla pozostałych SIC z SEC submissions: 6000-6799, 1000-1499, 2900-2999, 4900-4949, 4960-4999,
2600-2699, 2800-2829, 2840-2899, 3300-3399, 2400-2499, 3200-3299). Ranking po najniższym PEG, maks. N = 10 (dodatkowo 20) pozycji, kontrola co miesiąc
(wariant: co kwartał luty/maj/sierpień/listopad), wolne miejsca uzupełniane kolejnymi przechodzącymi screener.
Sprzedaż (użytkownik): gdy co najmniej 2 z 3: PEG > 3 (lub CAGR EPS 5 lat <= 0), wzrost przychodów 5 lat < +50 %, dług / kapitał > 1. Warianty sprzedaży: (S2) 2 z 3;
(Sb) PEG > 3 i przychody 5 lat < 50 % (oba najważniejsze); (S1) którykolwiek z 3; (S0) nigdy. Kontrola: bez wykluczenia sektorów.
Okres 2015-03 ... 2026-09; CAGR, połowy, maxDD, Sharpe, Calmar, średni udział w akcjach, mediana czasu trzymania, liczba kandydatów. Rozpoznawcze.
Wynik etapu 45 (2026-11-18): screener przepuszcza zwykle 6 spółek; reguła 2 z 3 daje 9-15 %, sprzedaż przy którymkolwiek z 3 13,8-15,7 % (najlepszy Calmar 0,69 bez wykluczania sektorów); trzymanie bez sprzedaży 6-12 %.
Etap 45b (2026-11-18, po wynikach 45, prośba użytkownika): ten sam screener i reguły sprzedaży z maks. 5 pozycjami (kontrola co miesiąc), z i bez wykluczenia sektorów.
Wynik etapu 45b: maks. 5 spółek - sprzedaż 2 z 3: 12,6 % (co miesiąc, DD -29 %), którykolwiek z 3: 15,9 % (DD -28 %, Calmar 0,57), nigdy 5,6 %.
Etap 45c (2026-11-18, PRZED uruchomieniem, prośba użytkownika): jak 45b (maks. 5, kontrola co miesiąc, wykluczenie sektorów) + wymiana pojedyncza: jeśli spółka nr 1 rankingu
(najniższy PEG wśród przechodzących screener) nie jest w portfelu, a portfel jest pełny, sprzedaj JEDNĄ posiadaną spółkę, która nie jest w top 5 bieżącego rankingu
(najgorszą: nieprzechodzącą screenera albo z najwyższym PEG) i kup nr 1; jeśli wszystkie posiadane są w top 5 - bez zmian. Reguły sprzedaży: S2 (2 z 3), S1 (którykolwiek), S0 (nigdy).
Wynik etapu 45c: wymiana pojedyncza na nr 1 - z regułą 2 z 3: 9,4 % (bez wymiany 12,6 %); z którymkolwiek z 3: 14,9 % (bez 15,9 %); bez reguły sprzedaży: 10,7 % (bez wymiany 5,6 %); maks. spadek głębszy o 5-6 pp.

## Etap 46: usprawnienie screenera low risk / high reward - przegląd czynnikowy z próbą wyboru i sprawdzianem (zapisane 2026-11-18 PRZED uruchomieniem)
Baza: etap 45b (screener, wykluczenie sektorów, sprzedaż przy którymkolwiek z 3: PEG > 3 / przychody 5 l. < 50 % / dług > 1, kontrola co miesiąc).
Czynniki (pełna siatka 2 x 3 x 2 x 2 x 2 x 2 = 96 wariantów): ranking {najniższy PEG, najwyższy CAGR przychodów 5 l.}; próg PEG przy zakupie {< 1, < 1,5, < 2};
trend przy zakupie {brak, zamknięcie nad SMA 10}; kapitalizacja {brak, > 10 mld}; filtr rynku {brak, bez zakupów przy SPY < SMA 12}; N {5, 10}.
Procedura: symulacje osobno od zera w okresie wyboru 2015-03 ... 2020-12 i w sprawdzianie 2021-01 ... 2026-09; wybór 5 najlepszych wariantów wg Calmar
(CAGR / |maxDD|) w okresie wyboru; raport ich wyniku w sprawdzianie, korelacja rang Calmar między okresami, średni efekt każdego czynnika (różnica średnich CAGR
po wariantach z / bez) w obu okresach osobno. Wnioski tylko z czynników o zgodnym kierunku w obu okresach. Rozpoznawcze; dane od 2015 (krótka historia).
Wynik etapu 46 (2026-11-18): ranking wariantów niestabilny między okresami (rho ~0), ale wszystkie 5 wybranych w 2015-2020 bije SPY w 2021-2026 (19,7-22,9 % vs 15,2 %); zgodne usprawnienia: kapitalizacja > 10 mld, PEG < 2 zamiast < 1, 10 spółek zamiast 5.

## Etap 47: parametry Finviz a zwroty długoterminowe - pełne badanie (zapisane 2026-11-18 PRZED uruchomieniem)
Panel: członkowie S&P 500 z danymi SEC, koniec każdego miesiąca 2012-01 ... 2026-09, parametry znane na datę (SEC wg dat złożenia, ceny skorygowane, kapitalizacja PIT).
Parametry (odpowiedniki Finviz możliwe do odtworzenia): wycena - P/E, E/P, forward P/E (estymata użytkownika: EPS x (1 + ważony wzrost przychodów)), PEG (EPS 5 lat),
PEG (estymata), P/S, P/B, cena / gotówka, P/FCF, FCF yield, EV/Sales, EV/EBITDA, stopa dywidendy; wzrost - EPS TTM r/r, EPS 3 i 5 lat (CAGR), przychody kwartał r/r, TTM r/r,
3 i 5 lat (CAGR), estymata użytkownika, wzrost dywidendy r/r; rentowność - ROA, ROE, ROIC (przybliżenie: zysk oper. x 0,79 / (kapitał + dług - gotówka)), marża brutto,
operacyjna, netto, wypłata dywidendy / zysk; kondycja - current ratio, quick ratio, dług / kapitał, dług długoterminowy / kapitał; cenowe - zwrot 3 / 6 / 12 mies.,
odległość od maks. 12 mies., od SMA 10 mies., zmienność 12 mies., log kapitalizacji. Niedostępne historycznie (pominięte): prognozy analityków (forward P/E, EPS next Y / 5Y),
niespodzianki wyników, własność insiderów i instytucji, transakcje.
Wyniki: zwrot (skorygowany) po 1, 3, 6, 12, 24, 36, 60 mies. minus średnia uniwersum (nadwyżka); dodatkowo maks. zwrot w 60 mies.
Analizy: (1) każdy parametr osobno na całym przekroju (nie tylko top N): korelacja rang z nadwyżką dla każdego horyzontu (średnia po miesiącach startu, t Newey-West
z lagiem = horyzont), spread kwintyli Q5 - Q1 (roczny), monotoniczność; próg istotności Bonferroniego dla ~40 parametrów x horyzont 60 mies.: |t| > 3,2;
(2) progi Finviz dla parametrów strategii (PEG < 1 / 2 / 3, sprzedaż 5 lat > 10 / 20 / 30 %, ROE > 10 / 15 / 20 %, dług / kapitał < 0,5 / 1) - średnia nadwyżka 5-letnia
przechodzących vs reszty; (3) pary i komplet składników strategii (PEG < 2, sprzedaż 5 lat > 30 %, ROE > 15 %, dług / kapitał < 0,5): nadwyżka par, interakcja = efekt pary - suma
efektów pojedynczych; (4) częstotliwość przebudowy: portfel 20 % najlepszych wg wyniku modelu i wg kompletu strategii, przebudowa co 1 / 3 / 6 / 12 / 24 / 60 mies.;
(5) model: rangi parametrów w przekroju, (a) regresja Fama-MacBeth na nadwyżce 12 i 60 mies., (b) LightGBM z treningiem kroczącym (trening do roku Y-1 z wynikiem znanym
przed startem testu, test w roku Y) na nadwyżce 12 mies.; ocena poza próbą: IC i nadwyżka górnego kwintyla; ważność SHAP. Strona-raport z wynikami.
Ograniczenia: lista spółek SEC to głównie obecni członkowie indeksów (przeżywalność); 5-letnie okna od startów 2012-2021 nakładają się (efektywnie ~2 niezależne okresy).
Wynik etapu 47 (2026-11-18): patrz R071; dywidendy (stopa, wzrost) i EV/EBITDA niewiarygodne (kwartalne przepływy SEC są narastające - TTM rzadko z kompletu).

## Etap 48: kombinacje parametrów (pary, trójki, czwórki) a nadwyżka 5 lat (zapisane 2026-11-18 PRZED uruchomieniem)
Filtry z etapu 47, które pojedynczo działały lub są w strategii użytkownika: A przychody 5 l. łącznie > +50 % (CAGR > 8,45 %); B przychody 5 l. CAGR > 20 %;
C EPS 5 l. CAGR > 10 %; D dług / kapitał 0-0,5; E marża operacyjna > 25 %; F quick ratio > 1,5; G ROE > 15 %; H PEG (EPS 5 l.) 0-2; I zwrot 3 mies. > 0; J current ratio > 1,5.
Dla każdej pary (45) i trójki (120) oraz czwórek budowanych z 10 najlepszych trójek: średnia nadwyżka 5 lat spółek spełniających kombinację (vs średnia wszystkich spółek),
t Newey-West (lag 60), średnia liczba spółek w miesiącu; osobno w dwóch połowach startów (2012-01 ... 2016-09 i 2016-10 ... 2021-09). Kombinacja "stabilna", jeśli
nadwyżka > 0 w obu połowach i średnio >= 10 spółek. Próg Bonferroniego dla ~175 kombinacji: |t| > 3,6. Dodatkowo interakcja pary = nadwyżka pary - max(nadwyżki składników).
Ograniczenia jak etap 47; wybór najlepszych kombinacji po fakcie zawyża ich wynik (stąd raport obu połów).
Wynik etapu 48 (2026-11-18): najlepsze stabilne kombinacje łączą quick ratio > 1,5 z PEG < 2 / EPS 5 l. > 10 % / dług < 0,5 (+53..+69 pp nadwyżki w 5 lat, 14-28 spółek, zgodnie w obu połowach); przychody 5 l. > +50 % + dług < 0,5: +31 pp (35 spółek).

## Etap 49: czy wzrost przychodów z 5 lat przewiduje wzrost EPS w kolejnych 5 latach (łańcuch przychody -> EPS -> cena) (zapisane 2026-11-18 PRZED uruchomieniem, opisowe)
Pytanie użytkownika: sprzedaż z 5 lat napędza przyszły EPS. Panel etapu 47: dla startu t i spółki - przyszły CAGR EPS 5 lat = wartość "EPS 5 lat (CAGR)" w t + 60,
przyszły CAGR przychodów 5 lat = "przychody 5 lat (CAGR)" w t + 60 (ta sama seria). Predyktory w t: CAGR przychodów 5 / 3 lata, CAGR EPS 5 / 3 lata, EPS TTM r/r,
estymata ważona, marża operacyjna, ROE, quick ratio, dług / kapitał. Miary: korelacja rang w każdym miesiącu startu (2012-2021), średnia i t NW (lag 60);
kwintyle predyktora -> mediana przyszłego CAGR EPS. Druga część: korelacja przyszłego CAGR EPS 5 lat z nadwyżką ceny w tych samych 5 latach (czy EPS napędza cenę)
oraz korelacja z nadwyżką po kontroli P/E na starcie (czy wzrost był już w cenie).
Wynik etapu 49 (2026-11-18): przychody 5 l. przewidują przyszły EPS 5 l. (IC +0,08) i przyszłe przychody (+0,31), przeszły EPS - odwrotnie (-0,22); przyszły EPS mocno napędza cenę (+0,42), ale najlepszym 'predyktorem' przyszłego EPS jest P/E (+0,37), więc rynek już go wycenia; efekt przychodów skupiony w górnym kwintylu.

## Etap 50: teza użytkownika - jak często pobijamy rynek (zapisane 2026-11-18 PRZED uruchomieniem)
Miara: nie wielkość zysku, lecz częstość pobicia rynku. Filtry (znane na start t, co miesiąc 2012-01 ... 2025-09): R przychody TTM rosną w KAŻDYM z ostatnich 5 lat o >= 8 %;
D dług / kapitał 0-1; F FCF > 0; O ROE > 15 %; S ROE nie spada r/r (ROE_t >= ROE_t-12 - 1 pp); P PEG z przychodów = P/E / (100 x CAGR przychodów 5 lat) < 2 (i < 1);
dla porównania PE PEG z EPS 5 lat < 2. Zestawy: S0 wszystkie spółki; S1 R; S2 R+D+F; S3 S2+O; S4 S3+S; S5 S4+P<2; S6 S4+P<1; S7 S4+PE<2; S8 R+D+F+P<2 (bez ROE).
Wyniki dla każdego zestawu: (a) portfel równych wag spółek zestawu ze startu t: czy pobił (i) równe wagi wszystkich spółek, (ii) SPY, po 12 i po 60 mies.
- odsetek startów, w których pobił, średnia przewaga; (b) pojedyncza spółka: odsetek spółek zestawu, które pobiły SPY po 60 mies.; (c) lata kalendarzowe 2012-2025:
portfel ze stycznia trzymany rok - w ilu latach pobił SPY. Średnia liczba spółek w zestawie. Ograniczenia jak etap 47 (przeżywalność, nakładające się okna).
Wynik etapu 50 (2026-11-18): przychody +8 % co rok + dług < 1 + FCF > 0 pobijają SPY w 54 % 5-letnich okresów (wszystkie spółki 31 %); warunki ROE nie pomagają; PEG z przychodów < 1 podnosi do 72 %, ale zestaw ma średnio 2 spółki; na rok częstość pobicia 35-59 %.

## Etap 51: wejście PEG z przychodów < 1 (< 2) przy przychodach +8 % co rok, dług < 1, FCF > 0 - które WYJŚCIE i jaka przebudowa (zapisane 2026-11-18 PRZED uruchomieniem)
Portfel maks. N = 10 równych miejsc (kwota = kapitał / N), wolna gotówka w SPY (wariant: gotówka 0 %), kontrola co miesiąc, koszt 0,1 %/stronę.
Kupno: spółka spełnia rdzeń (przychody TTM +8 % w każdym z 5 lat, dług / kapitał 0-1, FCF > 0) i PEG_przych = P/E / (100 x CAGR przychodów 5 lat) < 1 (wariant < 2);
kolejność po najniższym PEG_przych. Wyjścia: W0 trzymaj 60 mies.; W1 załamanie: przychody TTM r/r < 0 albo dług / kapitał > 1 albo FCF < 0; W2 przewartościowanie PEG_przych > 2;
W3 PEG_przych > 3; W4 W1 lub W3; W5 coroczna przebudowa (styczeń: sprzedaj spółki niespełniające warunków kupna); W6 W1 lub W2; W7 nigdy (do zniknięcia z danych).
Okres 2015-01 ... 2026-09 (warunek 5-letni). Miary: CAGR, maks. spadek, odsetek kroczących okien 12 i 60 mies. z wynikiem lepszym od SPY, średni udział spółek, mediana czasu trzymania.

Wynik etapu 51 (2026-11-18): najlepsze wyjście = coroczna przebudowa w styczniu (sprzedaj, jeśli spółka nie spełnia już warunków wejścia): PEG < 1 15,9 %/rok vs SPY 14,1 %, DD −18,7 %, 86 % okien 5-letnich lepszych od SPY, ale średnio tylko 49 % kapitału w spółkach (mediana 4 kandydatów). Trzymanie 5 lat 11,0 %, bez sprzedaży 8,1 %.

## Etap 52: portfel narastający do 30 spółek, pozycja max 10 % / 5 % / 1/30 konta (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „sprawdzaj co miesiąc i kupuj kolejne, nie przekraczaj max 30 spółek, zawsze inwestuję max 10 % konta na spółkę”.
Co miesiąc dokupujemy nowe spółki spełniające rdzeń (przychody +8 % co rok 5 lat, dług/kapitał 0–1, FCF > 0) i PEG z przychodów < 1 (oraz < 2),
od najniższego PEG, dopóki portfel ma < 30 spółek; kwota = min(s × wartość konta, wolna gotówka), s ∈ {10 %, 5 %, 1/30}; wolna gotówka w SPY.
Wyjścia: W5 przebudowa w styczniu, W3 PEG > 3, W0 trzymaj 5 lat, W1 załamanie. Koszt 0,1 %/stronę, 2015-01..2026-09.
Miary: CAGR, max DD, odsetek okien 12 / 60 mies. lepszych od SPY, średni udział w spółkach, średnia liczba spółek, mediana trzymania.
Hipoteza: więcej miejsc nie zmieni wyniku istotnie, bo kandydatów jest mało (mediana 4 przy PEG < 1); różnice CAGR < 2 pp = szum.
Dodatkowo: lista spółek kupionych w wariancie PEG < 1 + W5, s = 10 %, z wynikiem każdej pozycji.

Wynik etapu 52 (2026-11-18): limit 30 spółek się nie zapełnia — przy PEG < 1 portfel ma średnio 5–11 spółek (max 17), bo co miesiąc warunki spełnia mediana 4 spółek. Wyniki w granicach szumu względem etapu 51 (14–16 %/rok vs SPY 14,1 %). Mniejsza pozycja (5 %) zostawia więcej w SPY i daje podobny CAGR. Hipoteza potwierdzona.

## Etap 53: powtórka etapów 50–52 na pełnym składzie S&P 500 (ze spółkami usuniętymi z indeksu) (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „dlaczego masz tylko akcje, które są w indeksie, przecież mieliśmy dane pełne”. Sprawdzenie: ceny były pełne (1084 spółki kiedykolwiek w S&P 500,
w tym usunięte), ale dane SEC pobrano tylko dla tickerów z dzisiejszej listy SEC (company_tickers.json) — 271 z 865 spółek z indeksu od 2008 r. nie miało
fundamentów, więc nigdy nie mogły zostać wybrane (błąd przeżywalności w etapach 31–52). Naprawa (/home/user/ndx/delisted): nazwy usuniętych spółek z listy
EODHD (delisted), CIK z SEC cik-lookup-data.txt (dopasowanie nazwy + sprawdzenie, że raporty CIK pokrywają okres notowań; kilka CIK ręcznie), pobrane
companyfacts dla 238 spółek (216 nowych, 22 dopisane do ponownie użytych tickerów tylko do daty końca starej spółki); kapitalizacja spółek bez dzisiejszej
liczby akcji = P/E × zysk netto TTM. Pokrycie członków S&P 500 danymi SEC 2015: 95 %. Panel: 728 spółek, 82 712 obserwacji (było 567 / 70 655).
Plan: bez zmian reguł ponownie r72 (etap 50), r73 (51), r74 (52); poprzednie wyniki zachowane jako *_bez_usunietych.md.
Hipoteza: wyniki spadną (usunięte spółki to częściej przegrane); jeśli przewaga nad SPY zniknie, poprzednie wnioski były skutkiem błędu przeżywalności.

Wynik etapu 53 (2026-11-18): z usuniętymi spółkami średnia spółka wypada gorzej (pobija SPY w 5 lat w 19 % zamiast 31 % okresów), przewaga rdzenia (przychody + dług + FCF) maleje (41 % zamiast 54 %). Wariant PEG z przychodów < 1 + przebudowa w styczniu się utrzymał (16,4 %/rok vs SPY 14,1 %, DD −16 %, 94 % okien 5-letnich), bo nowe spółki w wyborze to głównie przejęte z premią (ABMD, ALXN, AGN). Warianty PEG < 2 i trzymanie 5 lat spadły o 1–2 pp i są poniżej SPY. Hipoteza częściowo potwierdzona.

## Etap 54: nowa strategia użytkownika — przychody 5 lat > +50 %, dług/kapitał < 1, ROE > 15 %, FCF > 0, wagi wg PEG (max 10 %), przebudowa co rok / kwartał / miesiąc (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „weź przychody z 5 lat powyżej 50 %, debt/equity < 1, ROE > 15 %, FCF > 0 i rebalansuj raz w roku lub sprawdzaj co miesiąc czy fundamenty się
zgadzają, pewnie najlepiej kwartalnie, ale dobieraj wagi do PEG — im mniejszy PEG, tym większy udział, ale nie przekraczaj 10 % konta”.
Warunki (dane znane na koniec miesiąca, panel z etapu 53, ze spółkami usuniętymi): przychody TTM / przychody TTM 5 lat wcześniej > 1,5 (CAGR > 8,45 %/rok),
0 ≤ dług/kapitał < 1, ROE > 15 %, FCF TTM > 0 (FCF yield > 0); PEG = P/E ÷ (100 × CAGR przychodów 5 lat), wymagany P/E > 0.
Wagi: w ∝ 1/PEG, limit 10 % (nadwyżka rozdzielana na resztę proporcjonalnie do 1/PEG, iteracyjnie); gdy spółek < 10, reszta w SPY. Porównanie: równe wagi (limit 10 %).
Przebudowa do wag docelowych: co 12 mies. (styczeń), co 3 mies. (sty/kwi/lip/paź), co miesiąc; między przebudowami opcjonalnie miesięczna kontrola:
spółka, która nie spełnia już czterech warunków, sprzedana, pieniądze w SPY do następnej przebudowy. Koszt 0,1 % od obrotu. 2015-01..2026-09.
Miary: CAGR, max DD, odsetek okien 12 / 60 mies. lepszych od SPY, średnia liczba spółek, średni udział w spółkach, obrót roczny; skład na 2026-09.
Hipoteza: wagi wg PEG ≈ równe wagi (różnica < 2 pp = szum); częstsza przebudowa nie poprawia wyniku (koszty, powrót do średniej), a kontrola miesięczna zmniejsza DD.

Wynik etapu 54 (2026-11-18): co miesiąc warunki spełnia mediana 39 spółek. Najlepszy wariant (wagi 1/PEG, przebudowa w styczniu, kontrola miesięczna) 14,1 %/rok = SPY 14,1 %, DD −24,5 % vs −23,9 %, 83 % okien 5-letnich lepszych od SPY. Przebudowa co kwartał gorsza (11,0–12,4 %), co miesiąc 13,1 %. Wagi wg PEG lepsze od równych o 0–1,4 pp i mniejszy DD o 3–5 pp. Hipoteza: wagi ≈ równe — potwierdzona co do CAGR; częstsza przebudowa nie pomaga — potwierdzona; kontrola miesięczna pomaga (+1,4–1,9 pp). Uwaga: wzrost przychodów 5 lat od dna COVID daje skrajnie niski PEG (RCL 0,09, UAL, DAL).

## Etap 55: etap 54 + zastępowanie sprzedanej spółki (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „jeżeli sprzedam spółkę, to sprawdź aktualnie top 1 spółkę, którą mogę ją zastąpić, z tym kapitałem, nie w SP500”. Reguły etapu 54
(przychody 5 lat > +50 %, dług/kapitał < 1, ROE > 15 %, FCF > 0, wagi 1/PEG lub równe, limit 10 %, przebudowa w styczniu / co kwartał, kontrola miesięczna);
zmiana: przy sprzedaży w kontroli miesięcznej cały kapitał ze sprzedaży (max 10 % konta, nadwyżka w SPY) idzie od razu w spółkę spełniającą warunki
z najniższym PEG, której nie mamy; brak takiej = SPY. Porównanie z etapem 54 (kapitał do SPY). Miary jak w etapie 54.
Hipoteza: różnica < 1 pp (sprzedaży między przebudowami jest mało, a spółka z najniższym PEG nie jest lepsza od SPY).

Wynik etapu 55 (2026-11-18): zastępowanie sprzedanej spółki tą z najniższym PEG nie zmienia wyniku (wagi PEG, styczeń: 14,1 % → 14,1 %, DD −24,5 → −25,7 %; co kwartał +0,3 pp; równe wagi −1,0 pp), ok. 19 zamian rocznie. Hipoteza potwierdzona.

## Etap 56: sprzedaż dopiero, gdy padną 2 kryteria; PEG liczy się tylko przy P/E > 50 (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „do sprzedaży liczy się, jeżeli dwa kryteria upadają z fundamentów; PEG tylko z wysokim P/E powyżej 50”.
Kryteria sprzedaży (miesięcznie): K1 przychody 5 lat ≤ +50 %, K2 dług/kapitał ≥ 1 lub < 0, K3 ROE ≤ 15 %, K4 FCF ≤ 0, K5 P/E > 50 i PEG > 3
(wariant K5' = samo P/E > 50); brak danych = kryterium nie pada. Sprzedaż, gdy padną ≥ 2 z 5. Wejście jak w etapie 54 (wszystkie 4 warunki), wagi 1/PEG
lub równe, limit 10 %. Przebudowa (styczeń / co kwartał): spółki spełniające 4 warunki + trzymane, którym padło < 2 kryteria; wagi 1/PEG (trzymana bez PEG
= najmniejsza waga z listy). Po sprzedaży: SPY albo spółka z najniższym PEG (etap 55). Porównanie z etapami 54–55 (sprzedaż przy 1 kryterium).
Hipoteza: łagodniejsza sprzedaż = mniej transakcji, wynik w granicach ±1 pp.

Wynik etapu 56 (2026-11-18): sprzedaż przy 2 z 5 kryteriów jest gorsza o 1–2 pp/rok od sprzedaży przy jednym (wagi PEG, styczeń: 12,2–12,4 % vs 14,1 %; SPY 14,1 %), DD mniejszy o ok. 1 pp, portfel puchnie do 51–60 spółek. K5 z PEG > 3 czy samo P/E > 50 — prawie bez różnicy (P/E > 50 ma 16 % spełniających warunki, ale K5 rzadko pada razem z innym kryterium). Hipoteza (±1 pp) odrzucona: łagodniejsza sprzedaż szkodzi.

## Etap 57: etapy 54–56 tylko dla spółek > 10 mld USD (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „ogranicz kapitalizację do 10b” (jak wcześniej: tylko spółki powyżej 10 mld). Warunek wejścia (i wyboru przy przebudowie oraz przy zastępowaniu):
kapitalizacja na koniec miesiąca > 10 mld USD, plus 4 warunki z etapu 54. Spadek kapitalizacji poniżej 10 mld NIE jest kryterium sprzedaży.
Warianty jak w etapie 56 (sprzedaż 1 z 4 / 2 z 5, SPY / najniższy PEG, styczeń / kwartał, wagi PEG / równe). Hipoteza: mniej spółek, wynik w granicach ±2 pp
(w etapie 46 filtr > 10 mld pomagał: +0,4 / +6,0 pp w dwóch okresach).

Wynik etapu 57 (2026-11-18): w S&P 500 filtr > 10 mld prawie nic nie zmienia w składzie (mediana 38 zamiast 39 spółek), wynik niższy o ok. 1 pp (najlepszy wariant 13,2 % vs 14,1 % bez filtra, SPY 14,1 %). Hipoteza potwierdzona (w granicach ±2 pp).

## Etap 58: które fundamenty wskazują spółki, które przez lata poprawiają wyniki i rosną (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „jakie fundamenty wskazują na przyszłe wzrosty … spółki świetne w wynikach, które poprawiają swoje wyniki rok do roku i dzięki temu cena rośnie;
w długim terminie; dokupuję, gdy PEG < 2; sprzedaż dopiero, gdy fundamenty pogarszają się rok do roku”.
Dane: panel z etapu 53 (S&P 500 PIT ze spółkami usuniętymi, 728 spółek), starty 2012-01..2021-09 dla 60 mies.
Cechy (znane na t): (a) poziomy z panelu (wzrost, rentowność, wycena, dług, płynność); (b) poprawa r/r: Δ ROE, Δ ROIC, Δ marży oper. / brutto / netto,
przyspieszenie przychodów TTM r/r i EPS TTM r/r (teraz minus rok wcześniej); (c) konsekwencja w 5 latach (punkty co 12 mies.): liczba lat z przychodami r/r > 0,
> 10 %, z EPS r/r > 0, z rosnącą marżą oper., z ROE > 15 %, z ROIC > 15 %; zmienność wzrostu przychodów (odch. std 5 punktów).
Cele: (1) nadwyżka ceny 36 i 60 mies. (względem średniej spółek); (2) PRZYSZŁY wzrost fundamentów: CAGR przychodów i EPS w kolejnych 5 latach (czy cecha
przewiduje dalszą poprawę wyników). Miary: miesięczny IC Spearmana, t Neweya-Westa (lag = horyzont), znak w obu połowach startów (2012–16 / 2017–21),
istotność po Bonferronim |t| > 3,2; kwintyle (K5 − K1). Wynik złożony: średnia rang cech wybranych w 1. połowie (|t| > 2, ten sam znak dla ceny 60 mies.),
sprawdzony w 2. połowie (poza próbą). Hipoteza: konsekwencja wzrostu przychodów i ROIC przewiduje przyszły wzrost wyników; cena — słabiej, bo część jest w cenie.

Wynik etapu 58 (2026-11-18): najmocniejsza i stabilna cecha = liczba lat (z 5) ze wzrostem przychodów > 10 % r/r: przewiduje nadwyżkę ceny 60 mies. (IC 0,12, t 7,5, obie połowy), przyszły wzrost przychodów (0,30) i jako jedyna z cech wzrostu także przyszły wzrost EPS (0,18, t 8,5). Dalej: lata z EPS r/r > 0, quick ratio, trwały ROIC > 15 %, niski dług. Chwilowa poprawa r/r (marże, ROIC, przyspieszenie) i wycena (P/E, PEG) ≈ 0. Wynik złożony poza próbą działa tylko w górnym kwintylu (+23 pp w 5 lat). Hipoteza potwierdzona dla przychodów; dla ROIC — cena tak, przyszły wzrost wyników nie.

## Etap 59: portfel „świetnych spółek” — wybór po konsekwencji wzrostu, dokupowanie i kolejność kupna po PEG (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „przetestuj to, dokupowanie za pomocą PEG i hierarchia kupna też po PEG, bo to pokazuje fair value”.
Spółka „świetna” (na koniec miesiąca, dane PIT): przychody TTM r/r > 10 % w ≥ 3 z ostatnich 5 lat (warianty ≥ 4, 5 z 5), 0 ≤ dług/kapitał < 1,
ROIC > 15 % w ≥ 3 z 5 lat (wariant bez ROIC; wariant + quick ratio > 1). PEG = P/E ÷ (100 × CAGR przychodów 5 lat).
Kupno co miesiąc: kandydaci = świetne z PEG < 2 (nowe i trzymane poniżej 10 % konta), kolejność od najniższego PEG; transza 2,5 % konta (wariant 5 %), najwyżej
4 transze w miesiącu (wariant: bez limitu), pozycja max 10 % konta; pieniądze z rezerwy w SPY (start: 100 % w SPY), brak rezerwy = brak kupna.
Sprzedaż (warianty): S1 przychody r/r < 10 % dwa lata z rzędu (TTM teraz i 12 mies. wcześniej), S2 spółka przestaje być świetna (< 3 lat z 5 z przychodami > 10 %),
S3 przychody TTM r/r < 0, S4 nigdy. Pieniądze ze sprzedaży do SPY. Koszt 0,1 %. 2015-01..2026-09.
Porównanie: te same świetne spółki, równe wagi, przebudowa w styczniu (bez PEG); SPY.
Miary: CAGR, max DD, okna 12 / 60 mies. vs SPY, średnia liczba spółek, udział w spółkach, mediana trzymania.
Hipoteza: wybór po konsekwencji wzrostu bije SPY o 1–3 pp; PEG jako kolejność/dokupowanie ≈ bez PEG (wycena miała IC ~0); S1 najlepsze z wyjść.
Poprawka etapu 59 przed odczytem wniosków (2026-11-18): w 1. przebiegu kandydat do kupna mógł już spełniać warunek sprzedaży (np. S1: przychody < 10 % dwa lata z rzędu przy ≥ 3 z 5 lat > 10 %), co dawało kupno i sprzedaż w kolejnym miesiącu (mediana trzymania 2–7 mies.). Poprawione: kandydat nie może spełniać warunku sprzedaży danego wariantu. Dodane kontrole: bez progu PEG z kolejnością losową (z ROIC i bez). Wynik 1. przebiegu zachowany w wyniki/r81_swietne_peg_v1_blad_wejscia.md.

Wynik etapu 59 (2026-11-18, po poprawce wejścia): świetne spółki kupowane bez progu PEG (kolejność od najniższego PEG, transze 2,5 %, wyjście S1) 19,4 %/rok vs SPY 14,1 %, DD −27 %, 100 % okien 5-letnich lepszych od SPY; kolejność losowa 20,0 % (12 losowań 18,6–21,1 %), DD −33 %. Próg kupna PEG < 2 obniża wynik do 13,4 % (kapitał czeka w SPY), PEG < 1 15,5 % z DD −18 %. Wyjścia: S2 (seria wzrostu przerwana) ≥ S1 > S4 > S3. Hipoteza: bije SPY — tak (o 5 pp bez progu PEG); PEG jako kolejność ≈ bez PEG dla zwrotu — tak, ale niższy DD. Uwaga: wiele wariantów na jednym okresie, ranking wariantów niepewny.
Kontrola etapu 59 (2026-11-18): wynik 19,4 % zależy od NVDA (na koniec ok. 4,1 z kapitału startowego 1 w jednej spółce, bo limit 10 % dotyczy tylko kupna). Bez NVDA 12,4 % (< SPY 14,1 %), bez 5 największych pozycji 11,1 %. Wniosek z etapu 59 („bije SPY o 5 pp”) jest kruchy: to głównie jedna trafiona spółka.

## Etap 60: kategorie Lyncha — stalwarts (przychody +8…+15 % r/r) i fast growers (≥ +20 % r/r), ROE stabilnie > 15 %, dług < 1, FCF > 0 (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „daj ROE zamiast ROIC; stalwart: sprzedaż +8…+15 % r/r, stabilne spółki wzrostowe; fast growers: +20 % r/r; na tych dwóch grupach chcemy się skupić;
dług/kapitał < 1, ROE > 15 % stabilnie rok do roku, FCF > 0”.
Definicje (5 punktów rocznych TTM r/r: teraz, −12, −24, −36, −48 mies.): STALWART = przychody r/r w [8 %, 15 %] w ≥ 4 z 5 lat i wszystkie 5 > 0;
FAST = przychody r/r ≥ 20 % w ≥ 3 z 5 lat i CAGR 5 lat ≥ 20 %; wspólne: 0 ≤ dług/kapitał < 1, ROE > 15 % we wszystkich 5 punktach, FCF yield > 0.
Kupno jak w etapie 59 (kolejność od najniższego PEG, bez progu; wariant PEG < 2; transze 2,5 %, max 4 / mies., max 10 % przy kupnie, rezerwa w SPY).
Sprzedaż: WA = przychody r/r < 8 % dwa lata z rzędu; WB = spółka nie należy już do żadnej grupy ani nie spełnia warunków wspólnych; WC = nigdy.
Dodatkowo: przycinanie raz w roku (styczeń) pozycji > 15 % konta do 15 %; kontrola bez najlepszej spółki (wyłączona z wyboru).
Grupy osobno i razem. Miary jak w etapie 59. Hipoteza: fast growers > SPY głównie dzięki pojedynczym spółkom (bez najlepszej przewaga znika); stalwarts ≈ SPY z mniejszym DD.

Wynik etapu 60 (2026-11-18): definicje są bardzo rzadkie w S&P 500 — stalwarts mediana 0 spółek w miesiącu (0–6), fast growers 1 (0–4); portfel ma średnio 1–5 spółek, reszta w SPY. Fast growers (WA) 20,8 % (SPY 14,1 %), ale NVDA 43 % portfela na koniec; bez NVDA 15,5 %. Obie grupy 20,2 %, bez NVDA 13,9 %. Stalwarts 10,2–13,0 % (< SPY). Hipoteza potwierdzona: przewaga fast growers to głównie NVDA; stalwarts ≈/< SPY.

## Etap 61: łagodniejsze definicje grup (średni wzrost 5 lat) (zapisane 2026-11-18 PRZED uruchomieniem)
Powód: w etapie 60 za mało spółek (warunek „8–15 % w ≥ 4 z 5 lat” prawie nigdy nie jest spełniony: 2 spółki przed innymi filtrami).
STALWART2 = CAGR przychodów 5 lat w [8 %, 15 %] i przychody r/r > 0 w każdym z 5 lat; FAST2 = CAGR 5 lat ≥ 20 % i r/r > 0 w każdym roku;
wspólne: dług/kapitał 0–1, FCF > 0, ROE > 15 % w ≥ 4 z 5 lat (wariant 5 z 5). Reszta jak w etapie 60 (WA, WB, WC, PEG < 2, przycinanie, bez NVDA).
Liczebność (mediana w miesiącu, przed uruchomieniem strategii): STALWART2 + warunki 5 (ROE 4/5) / 3 (ROE 5/5), FAST2 2 / 1.

Wynik etapu 61 (2026-11-18): z łagodniejszymi definicjami (ROE 4 z 5): obie grupy, wyjście WA 14,0 %/rok = SPY 14,1 %, ale max DD −17 % vs −24 % i 84 % okien 5-letnich lepszych od SPY; stalwarts 14,1 % (DD −20 %), fast growers 15,1 % (DD −22 %, bez ANET 13,9 %). Próg PEG < 2 i wyjście WB / WC gorsze. ROE 5 z 5: 12,7–15,2 %. NVDA nie spełnia „każdy rok > 0” (spadek przychodów 2023), więc wynik nie zależy od NVDA. Wniosek: grupy Lyncha dają zwrot jak rynek przy mniejszym obsunięciu; przewagi zwrotu nie wykazano.

## Etap 62: przychody 5 lat > +50 % i maks. obsunięcie przychodów w 5 lat ≥ −20 % (stabilny wzrost) + warunki z etapu 61 (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „weź tylko ten pierwszy warunek: sprzedaż powyżej 50 % z 5 lat i maksymalne obsunięcie w ciągu 5 lat max −20 % z tych sprzedaży — będzie wiadomo,
że rosły stabilnie; reszta bez zmian”. Wybór: przychody TTM / przychody TTM 5 lat wcześniej > 1,5 i największy spadek przychodów TTM od szczytu w ostatnich 60 mies.
≥ −20 % (przychody TTM = kapitalizacja / P/S z panelu, wymagane ≥ 48 z 60 mies.); dług/kapitał 0–1, FCF > 0, ROE > 15 % w ≥ 4 z 5 lat; kupno co miesiąc
od najniższego PEG (bez progu; wariant PEG < 2), transze 2,5 %, max 4 / mies., max 10 % przy kupnie, rezerwa w SPY; sprzedaż WA (przychody r/r < 8 % dwa lata),
warianty WB (wypada z warunków), WC (nigdy). Dodatkowo (gdyby „obsunięcie” dotyczyło ceny): maks. obsunięcie ceny w 5 lat ≥ −20 % / ≥ −30 % zamiast przychodów.
Kontrola: bez najlepszej spółki i bez NVDA. Miary jak w etapie 61. Hipoteza: więcej spółek niż w etapie 61, zwrot ≈ SPY ± 2 pp.

Wynik etapu 62 (2026-11-18): mediana 4 spółki; 20,0 %/rok (SPY 14,1 %), ale NVDA = 63 % portfela na koniec; bez NVDA 12,2 %; z przycinaniem pozycji do 15 % w styczniu 16,9 % (DD −27 %). Obsunięcie ceny zamiast przychodów 8,4–10,5 %. Hipoteza (≈ SPY ± 2 pp) — z NVDA odrzucona, bez NVDA potwierdzona (−1,9 pp).

## Etap 63: etap 62 + przycinanie do 10 % (raz w roku lub gdy PEG > 3) i dokupowanie po 2 % przy PEG < 2 (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „rebalansowanie raz do roku lub gdy PEG przekroczy 3 — wtedy ucinamy do 10 % konta; jak spadnie PEG znowu poniżej 2, dokupujemy o 2 % itd.”
Wybór jak w etapie 62 (przychody 5 lat > +50 %, obsunięcie przychodów ≥ −20 %, dług < 1, FCF > 0, ROE > 15 % w ≥ 4 z 5), sprzedaż WA.
Zmiany: transza 2 % konta (max 4 / mies.); nowa spółka — kolejność od najniższego PEG, bez progu (wariant: tylko PEG < 2); dokupienie trzymanej — tylko gdy PEG < 2,
do 10 % konta; przycinanie do 10 %: (a) w styczniu, (b) gdy PEG > 3 (sprawdzane co miesiąc), (c) oba [wariant główny]; nadwyżka do SPY. Warianty: limit 15 %,
bez NVDA. Hipoteza: z przycinaniem wynik bliżej SPY niż 20 % z etapu 62, ok. 15–17 %; bez NVDA < SPY.

Wynik etapu 63 (2026-11-18): przycinanie do 10 % (styczeń / PEG > 3) + dokup 2 % przy PEG < 2: 15,2 %/rok vs SPY 14,1 %, DD −23 %, wszystkie okna 5-letnie lepsze od SPY, ale średnio tylko 41 % kapitału w spółkach (6 spółek). Bez NVDA 13,2 %. Rodzaj przycinania prawie bez znaczenia (15,2–15,6 %). Hipoteza potwierdzona (15–17 %; bez NVDA < SPY).

## Etap 64: dlaczego „jakościowe” spółki dają mało + proste rankingi: top 10 po najniższym PEG / najniższym długu, przebudowa co miesiąc (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „czemu tak słabo? wybieramy jakościowe spółki z S&P 500 … nie dajemy im rosnąć? Sprawdź coś prostszego: ranking po PEG co miesiąc, kup top 10;
potem to samo dla najmniejszego długu/kapitału, przebudowa co miesiąc”.
Diagnoza (2015-01..2026-09): (a) SPY vs równe wagi wszystkich członków S&P 500 (miesięcznie, PIT); (b) równe wagi wszystkich spółek spełniających warunki etapu 63
(przebudowa co miesiąc, 100 % w spółkach) — czy same spółki są lepsze od rynku; (c) udział SPY w etapie 63 i zwrot części „spółkowej”.
Rankingi (co miesiąc, równe wagi, 10 spółek, koszt 0,1 % od obrotu): R1 najniższy PEG z przychodów (P/E ÷ 100 × CAGR przychodów 5 lat, tylko PEG > 0),
R2 najniższy PEG z EPS 5 lat (jak Finviz „PEG” historyczny), R3 najniższy dług/kapitał (≥ 0), R3b najniższy dług przy ROE > 15 %; dodatkowo top 20 i przebudowa
co kwartał. Miary: CAGR, DD, okna 12 / 60 mies. vs SPY i vs równe wagi S&P 500. Hipoteza: R1–R3 ≈ równe wagi S&P 500 (~11 %), poniżej SPY; „jakość” nie przegrywa
z rynkiem przez złe spółki, tylko przez to, że SPY (ważony kapitalizacją) w tym okresie wygrywał dzięki największym spółkom.

Wynik etapu 64 (2026-11-18): równe wagi S&P 500 11,1 %/rok vs SPY 14,1 % — w tym okresie największe spółki dały rynkowi 3 pp/rok przewagi, więc każdy portfel równych wag startuje z handicapem. Spółki z etapu 63 w równych wagach (100 % w spółkach) 15,9 %, ale bez NVDA 12,0 %. Proste rankingi: najniższy PEG z przychodów 11–12 % (≈ równe wagi), PEG z EPS 8–10 %, najniższy dług 9–12 %, najniższy dług przy ROE > 15 % 13,7–15,2 % (odporny na NVDA). Hipoteza potwierdzona (rankingi ≈ równe wagi, poniżej SPY), z wyjątkiem R3b (≈ SPY+1 pp; wiele wariantów — możliwy przypadek).

## Etap 65: dług/kapitał < 1 vs ≥ 1 oraz portfel spółek o stabilnym lub parabolicznym wzroście z wagami 1/PEG (max 10 %) (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „według badań biorąc tylko spółki z debt/equity < 1 zwiększamy znacznie przychody z S&P 500 na rzecz tych odwrotnych; PEG to ranking, ale też dobór wag —
im niższy PEG, tym większa pozycja, max 10 % konta; fundamenty muszą być spełnione: stabilny wzrost lub paraboliczny”.
(A) Równe wagi co miesiąc: członkowie S&P 500 z dług/kapitał w [0, 1) vs ≥ 1 (lub ujemny kapitał) vs wszyscy; także kwintyle dług/kapitał (nadwyżka 60 mies., etap 58 dane).
(B) Wszechświat: (STALWART2: CAGR przychodów 5 lat 8–15 %, każdy rok > 0) LUB (FAST2: CAGR ≥ 20 %, każdy rok > 0) LUB (przychody 5 lat > +50 % i obsunięcie
przychodów ≥ −20 %); oraz dług/kapitał 0–1, FCF > 0, ROE > 15 % w ≥ 4 z 5 lat. Wagi ∝ 1/PEG (PEG z przychodów), limit 10 % (nadwyżka rozdzielana iteracyjnie),
brakujące do 100 % w SPY (gdy < 10 spółek). Przebudowa co miesiąc / kwartał / rok (styczeń); porównanie: równe wagi; kontrola bez NVDA.
Hipoteza: (A) dług < 1 > dług ≥ 1 o 1–3 pp/rok; (B) wagi 1/PEG ≈ równe wagi, wynik ≈ SPY ± 2 pp.

Wynik etapu 65 (2026-11-18): (A) w kwintylach 5-letnich niski dług wygrywa (K1 +9,0 %, K5 −7,7 % nadwyżki), ale w portfelach równych wag przebudowywanych co miesiąc 2015–2026 dług 0–1 (10,6 %) ≈ dług ≥ 1 (11,3 %) — różnica wynika z miary (średnia 5-letnich zwrotów pojedynczych spółek vs składany zwrot portfela) i z innego okresu; hipoteza (A) potwierdzona tylko dla kwintyli. (B) wagi 1/PEG co miesiąc 15,5 % vs równe 14,3 % vs SPY 14,1 %; bez NVDA 14,1 %; limit 20 % 17,5 %. Hipoteza (B) potwierdzona (≈ SPY ± 2 pp).

## Etap 66: bez przebudowy — kupno raz z wielkością wg PEG, sprzedaż przy wysokim P/E i PEG (zapisane 2026-11-18 PRZED uruchomieniem)

Użytkownik: „nie rebalansuj, bo to zabija zyski; jeżeli akcja ma wysokie P/E i PEG — sprzedaj”.
Wszechświat jak w etapie 65 (B). Co miesiąc spółka z wszechświata, której nie mamy, jest kupowana (kolejność od najniższego PEG) za min(5 % / PEG, 10 %) konta
(min 1 %), z rezerwy w SPY (brak rezerwy = brak kupna). Bez przycinania, bez przebudowy, bez dokupowania. Sprzedaż (warianty): X1 P/E > 50 i PEG > 3;
X2 P/E > 40 i PEG > 3; X3 P/E > 30 i PEG > 2; X4 = X1 lub przychody r/r < 8 % dwa lata z rzędu; X0 nigdy. Pieniądze ze sprzedaży do SPY. Ponowny zakup dozwolony.
Kontrola: bez NVDA; wielkość stała 5 % zamiast 5 %/PEG. Hipoteza: bez przebudowy wynik zależy od 1–2 spółek; sprzedaż przy wysokim P/E i PEG ≈ trzymanie (wycena IC ~0).
Poprawka etapu 66 przed odczytem wniosków (2026-11-18): w 1. przebiegu kupowano spółki, które już spełniały warunek sprzedaży (np. NVDA 2019-11..2020-02 kupiona i sprzedana co miesiąc przy P/E ~60, PEG ~3,5). Poprawione: nie kupujemy spółki z aktywnym sygnałem sprzedaży. Wynik 1. przebiegu: wyniki/r88_bez_przebudowy_v1_blad_wejscia.md.

Wynik etapu 66 (2026-11-18, po poprawce): bez przebudowy 11,1–14,4 %/rok (SPY 14,1 %), gorzej niż wagi 1/PEG z przebudową co miesiąc (15,5 %, etap 65). Rezerwa wydana głównie w 2016 (17 kupień), później brak pieniędzy na nowe spółki. Sprzedaż przy P/E > 50 i PEG > 3 obniża wynik (11,1 % vs 13,5 % bez sprzedaży); łagodniejszy próg P/E > 30 i PEG > 2 13,9 %; z warunkiem przychodów 14,4 %. Hipoteza: wycena jako wyjście ≈ trzymanie — odrzucona (X1 szkodzi, X3 ≈).

## Etap 66b: jak etap 66, ale kupno tylko przy PEG < 2 (zapisane 2026-11-18 PRZED uruchomieniem)
Użytkownik: „jak NVDA mogła wejść z 3,3 — to za drogo, poniżej 2 to cena godziwa”. W etapie 66 nowe spółki nie miały progu PEG (wniosek z etapów 59–63).
Teraz: kupno tylko przy PEG < 2 (warianty < 1,5 i < 1); reszta bez zmian (wielkość 5 %/PEG, bez przebudowy, wyjścia X0–X4, kontrola bez NVDA).
Hipoteza: niższy wynik niż bez progu (więcej kapitału w SPY), mniejszy DD.

Wynik etapu 66b (2026-11-18): z progiem PEG przy kupnie i wyjściem X4 (P/E > 50 i PEG > 3 lub przychody < 8 % dwa lata): PEG < 2 14,5 %, PEG < 1,5 15,1 %, PEG < 1 15,1 % (SPY 14,1 %); bez NVDA praktycznie bez zmian (14,2 / 15,0 / 14,9 %) — po raz pierwszy wynik nie zależy od NVDA. Większość kapitału w SPY (58–70 %). Bez sprzedaży lub sprzedaż tylko po wycenie gorsze (10,8–13,3 %). Hipoteza (niższy wynik niż bez progu) odrzucona: próg przy braku przebudowy pomaga.

## Etap 67: strategia „Lower Risk (Hello Stocks)” — 7 kryteriów, kupno 7/7, trzymanie 6/7, sprzedaż ≤ 5/7 (zapisane 2026-11-19 PRZED uruchomieniem)

Użytkownik (PDF z zestawieniem): „wyszukuje i kupuje spółki z 7/7, trzyma, gdy mają 6/7, a gdy 5/7 — sprzedaje; autor twierdzi, że od 2025 ma 140 % zysku.
Nielimitowany kapitał … trzymamy wszystkie i mierzymy zysk procentowy; sprawdź na inne lata; sprawdź też portfel 15–30 spółek”.
Kryteria (na koniec miesiąca, PIT): K1 przychody 5 lat > +50 %, K2 przychody TTM r/r > 5 %, K3 EPS TTM r/r > 5 %, K4 ROE > 15 %, K5 0 ≤ dług/kapitał < 1, K6 FCF TTM > 0,
K7 0 < PEG < 1, gdzie PEG = P/E ÷ (100 × wzrost EPS 5 lat). Autor używa PEG z PROGNOZY 5-letniej („5Y Exp-Based”), której historycznie nie mamy — przybliżenie:
(a) historyczny CAGR EPS 5 lat [główne], (b) CAGR przychodów 5 lat. Wykluczone sektory: finanse, materiały, energia, użyteczność publiczna, nieruchomości (GICS / SIC).
Wszechświat: członkowie S&P 500 PIT ze spółkami usuniętymi (autor ma szerszy rynek USA — ograniczenie). Brak danych dla kryterium = niespełnione.
(1) Nielimitowany kapitał: każda spółka, która osiąga 7/7 i nie jest trzymana, kupowana za 1 jednostkę; trzymana dopóki ma ≥ 6/7; sprzedaż przy ≤ 5/7
(albo koniec notowań); ponowne wejście dozwolone. Wynik okresu startującego w miesiącu S i kończącego się w E: zysk % = (wartość pozycji otwartych + wpływy ze sprzedaży)
/ suma zainwestowana − 1 (start z pustym portfelem: w S kupowane wszystkie 7/7); porównanie: te same przepływy w SPY (każda jednostka w SPY od kupna do sprzedaży lub E).
Okresy: S = 2025-01, E = 2026-09 (ostatni miesiąc z fundamentami; poprawione przed odczytem: w 2026-10 brak danych przychodów -> wszystko sprzedawane) — weryfikacja tezy „+140 % od 2025”; oraz S = styczeń każdego roku 2015–2024 z E = S + 21 mies.
(taka sama długość) i E = 2026-10. Także roczna stopa (IRR) strategii i SPY przy tych samych przepływach.
(2) Portfel ograniczony: N ∈ {15, 20, 30} równych miejsc (1/N konta przy kupnie), kupno 7/7 od najniższego PEG gdy jest wolne miejsce, trzymanie ≥ 6/7, sprzedaż ≤ 5/7,
wolna gotówka w SPY, bez przebudowy; 2015-01..2026-10, CAGR, DD, okna vs SPY; także wyniki od 2025-01.
Hipoteza: +140 % w ~21 mies. na S&P 500 nie do odtworzenia (spodziewane rzędu +20–60 %); inne lata zmienne; portfel ograniczony ≈ SPY ± 3 pp.

Wynik etapu 67 (2026-11-19): (1) nielimitowany kapitał od 2025-01 do 2026-09: +30,8 % (PEG z EPS) / +10,4 % (PEG z przychodów) vs SPY przy tych samych przepływach +12,2 / +8,3 % — teza „+140 %” nie potwierdzona na S&P 500 (autor: szerszy rynek USA i PEG z prognozy). Okna 21-mies. od stycznia 2015–2024: −4 % … +30 %. (2) Portfel 15–30 miejsc 2015–2026: 18,5–20,8 %/rok vs SPY 14,1 %, DD −22 … −34 %; bez FIX 17,3–17,7 %, bez 5 najlepszych spółek 16,1–17,0 %. Hipoteza: +140 % nie do odtworzenia — potwierdzona; portfel ograniczony ≈ SPY ± 3 pp — odrzucona (lepszy o 2–7 pp).

## Etap 68: strategia Hello Stocks na „top 500 spółek USA wg kapitalizacji” (zapisane 2026-11-19 PRZED uruchomieniem)

Użytkownik: autor robi „screening of the top 500 US stocks by market cap” (nie S&P 500; 13 z 60 spółek jego listy jest poza S&P 500).
Dane: kandydaci = kody z szerokiego zbioru EODHD (14 300) ze średnimi obrotami 12 mies. w top 600 w dowolnym miesiącu od 2009 (bez warrantów / preferowanych / OTC),
CIK: dotychczasowe mapy + lista SEC + nazwy EODHD (aktywne i wycofane) dopasowane do cik-lookup-data i sprawdzone pokryciem okresu raportów;
companyfacts dla wszystkich kandydatów: te same pozycje co dotąd + liczba akcji (dei:EntityCommonStockSharesOutstanding, zapas us-gaap CommonStockSharesOutstanding)
-> /home/user/ndx/szer/. Kapitalizacja = cena (niekorygowana, koniec miesiąca) × ostatnia znana liczba akcji (≤ 400 dni). Skład = 500 największych w danym miesiącu
spośród spółek z danymi SEC (spółki raportujące w IFRS / 20-F bez us-gaap odpadają — ograniczenie). Ten skład zastępuje S&P 500 w łańcuchu r19 → r25 → r59 → r66 → r90
(ścieżki przez zmienne środowiskowe, osobny cache); reguły etapu 67 bez zmian (7 kryteriów, 5 sektorów wykluczonych, 7/7 / 6/7 / ≤ 5/7, nielimitowany kapitał
i portfel 15 / 20 / 30). Porównanie z etapem 67 (S&P 500). Hipoteza: szerszy wszechświat podnosi wynik od 2025 (więcej mniejszych zwycięzców), ale nie do +140 %.

Wynik etapu 68 (2026-11-19): top 500 USA (91 spółek spoza S&P 500 w 2026-10; z 13 spółek autora spoza S&P 9 w naszym składzie — HEI, ONC, TOST, UI wypadły przez brak liczby akcji / 20-F / obroty). Od 2025-01 nielimitowany kapitał: +35,5 % (PEG z EPS) vs SPY +12,9 % przy tych samych przepływach (S&P 500: +30,8 %); portfel 15–30: od 2025 +65…+71 %, 2015–2026 17,8–19,1 %/rok (S&P 500: 18,5–19,6 %). Hipoteza potwierdzona: szerszy rynek podnosi wynik o kilka pp, nie do +140 %.

## Poprawka danych (2026-11-19): EPS przy splicie w trakcie roku finansowego
Wykryte przy sprawdzaniu PEG dla NVDA: 4. kwartał = EPS roczny − Q1..Q3 liczony z wartości sprzed korekty o splity; przy splicie w trakcie roku (NVDA 10:1 w 06.2024)
Q4 wychodził ujemny (−4,49 USD), EPS TTM i wzrost EPS r/r w 2025–26 = brak → kryterium K3 niespełnione (NVDA 6/7 zamiast 7/7). Członek z EPS TTM > 0 bez wzrostu
r/r: 5,9 % obserwacji. Poprawka w r59: korekta każdego wiersza EPS (współczynnik adj/close w dniu złożenia) PRZED wyliczeniem Q4. Przeliczenie: cache top 500 i S&P 500,
etapy 67 i 68 (wyniki przed poprawką zachowane). Etapy 31–66 korzystały z tego samego cache (EPS, P/E, PEG z EPS) — do ewentualnego przeliczenia.
Wynik po poprawce EPS (2026-11-19): top 500 od 2025-01 +35,9 % (PEG z EPS) / +18,1 % (PEG z przychodów), NVDA kupiona w 2025 (+91 %); S&P 500 +31,3 % / +14,6 %; portfele 15–30: 17,7–21,3 %/rok 2015–2026. Wnioski etapów 67–68 bez zmian.

## Etap 69: dwa wzorce wzrostu sprzedaży i zysków — „paraboliczny” (jak NVIDIA) i „stabilny, znaczny” (jak Microsoft); czy się powtarzają w innych spółkach (zapisane 2026-11-19 PRZED uruchomieniem)

Użytkownik: „szukamy dwóch typów wzrostowych sprzedaży: jeden jak NVIDIA — paraboliczna sprzedaż rok do roku; drugi jak Microsoft — wzrost stabilny, ale znaczny;
przeanalizuj wykresy sprzedaży i zarobków i szukaj podobnych wzorców w innych, sprawdź, czy się powtarzają”.
Dane: top 500 USA (etap 68), przychody i zysk netto kwartalnie z SEC → TTM znane od daty złożenia; ceny miesięczne (skorygowane). Okres: 2012-01..2026-09.
Cechy (na koniec miesiąca, z kwartałów znanych do t): g_k = wzrost przychodów TTM r/r dla kolejnych kwartałów; g0 = ostatni, g4 = 4 kwartały wcześniej.
PARABOLA (typ NVIDIA): g0 ≥ 30 %, przyspieszenie g0 − g4 ≥ 15 pp, zysk netto TTM > 0 i wzrost zysku TTM r/r ≥ 50 %.
STABILNY (typ Microsoft): wszystkie g z ostatnich 12 kwartałów w [8 %, 30 %], odch. std ≤ 5 pp, zysk TTM r/r > 0 teraz, rok i dwa lata temu, marża operacyjna
teraz ≥ marża 3 lata temu − 2 pp. Sprawdzenie kalibracji: miesiące NVDA i MSFT oznaczone wzorcem (wykres przychodów i zysku obu spółek).
Wyniki: (a) zwrot 12 / 36 mies. naprzód spółek we wzorcu vs średnia spółek top 500 (równe wagi) i vs SPY — średnia, mediana, odsetek pobić, osobno starty 2012–2017
i 2018–2023; (b) portfel równych wag spółek we wzorcu przebudowywany co miesiąc vs SPY, QQQ, równe wagi top 500; (c) trwałość wzorca: P(wzorzec za 12 mies. | wzorzec teraz);
(d) lista spółek we wzorcu dziś. Hipoteza: STABILNY bije średnią spółkę o kilka pp/rok (konsekwencja wzrostu, etap 58), PARABOLA ma wysoki średni, ale niski medianowy wynik
(kilka wielkich zwycięzców, wiele odwróceń), wzorzec PARABOLA mało trwały.

Wynik etapu 69 (2026-11-19): PARABOLA (typ NVIDIA) po wykryciu daje w 36 mies. średnio −9 pp względem średniej spółki (mediana −21 pp, 35 % pobić); wzorzec prawie nie trwa (5,5 % po roku), najczęściej łapie szczyty cyklu (fundusze, półprzewodniki pamięci, surowce). STABILNY (typ Microsoft): +6 pp średnio w 36 mies., ale tylko w 2018–2023 (+10 pp), w 2012–2017 −1 pp, mediana −2 pp. Portfele: 13,7 % i 9,9 %/rok vs SPY 14,7 %, QQQ 19,6 %. Hipoteza: PARABOLA wysoka średnia / niska mediana — częściowo (średnia też ujemna); STABILNY bije średnią o kilka pp — tylko w drugiej połowie.

## Etap 70: kupno tylko przy PEG < 2 i trzymanie do 5 lat — MSFT, NVDA i spółki z wzorców (zapisane 2026-11-19 PRZED uruchomieniem)

Użytkownik: „takie spółki zaczynają zarabiać po kilku latach, np. 5, bo dopiero rynek je wycenia; dlatego ważne jest PEG i kupowanie po rozsądnej cenie;
sprawdź, kiedy Microsoft miał PEG poniżej 2 — kupuj; tak samo NVIDIA”.
PEG = P/E (TTM) ÷ (100 × CAGR EPS 5 lat), dane top 500 USA po poprawce EPS (etap 68); wariant z CAGR przychodów 5 lat. Dla każdego miesiąca 2012-01..2025-09:
zwrot ceny 12 / 36 / 60 mies. naprzód (60 mies. tylko starty do 2021-09). (a) MSFT i NVDA: miesiące z PEG < 1, 1–2, ≥ 2 (lub brak PEG) — średni zwrot i nadwyżka
nad SPY; (b) spółki we wzorcach STABILNY / PARABOLA (etap 69) oraz wszystkie spółki top 500: to samo w koszykach PEG; nadwyżka nad średnią spółek i nad SPY,
mediana, odsetek pobić, połowy startów 2012–2016 / 2017–2021. Hipoteza: dla pojedynczych spółek (MSFT, NVDA) kupno przy PEG < 2 daje lepszy zwrot 5-letni;
w przekroju PEG < 2 w spółkach STABILNY daje kilka pp więcej niż PEG ≥ 2, ale efekt słaby (etap 47: PEG ~ 0 dla 5 lat).

Wynik etapu 70 (2026-11-19): spółki o stabilnym wzroście (typ Microsoft) kupione przy PEG < 1 dały w 5 lat średnio +54 pp ponad średnią spółkę (mediana +53 pp, 64 % pobić SPY), przy PEG 1–2 i ≥ 2 — od −32 do −37 pp; efekt w obu połowach, ale tylko 13 różnych spółek. Dla wzorca PARABOLA i dla wszystkich spółek PEG działa słabo. MSFT: najlepsze lata zakupu (2015–2018) miały PEG ≥ 2 lub brak PEG (spadek EPS po odpisach). Hipoteza: dla pojedynczych spółek — nie (MSFT odwrotnie); w przekroju STABILNY + PEG < 2 — efekt dużo silniejszy niż zakładano, ale tylko przy PEG < 1.

## Etap 71: własna prognoza wzrostu EPS na 5 lat (z historii EPS i przychodów) w PEG (zapisane 2026-11-19 PRZED uruchomieniem)

Użytkownik: „weź przykładowe szacowanie po wzroście EPS i sprzedaży, sam oszacuj i dodaj do PEG, sprawdź wtedy”.
Prognoza wzrostu EPS (CAGR 5 lat naprzód), dane top 500 USA po poprawce EPS: F1 historyczny CAGR EPS 5 lat; F2 CAGR przychodów 5 lat; F3 estymata ważona przychodów
(ostatnie 4 kwartały r/r, wagi 0,1/0,2/0,3/0,4 — wzór użytkownika); F4 średnia F1 i F2; F5 model: regresja (najmniejsze kwadraty, zmienne przycięte do [−50 %, 100 %])
przyszłego CAGR EPS 5 lat na F1, F2, F3 i wzrost EPS r/r, dopasowana na startach 2012–2016 i stosowana do wszystkich (2017+ = poza próbą); prognozy przycięte do [0, 60 %].
Odniesienie (nieosiągalne): F* = faktyczny przyszły CAGR EPS 5 lat. PEG_k = P/E ÷ (100 × F_k).
Miary: (a) trafność: IC Spearmana prognozy z faktycznym CAGR EPS 5 lat i średni błąd bezwzględny (starty 2012–2021); (b) jak w etapie 70: zwrot 3 i 5 lat
wg koszyków PEG < 1 / 1–2 / ≥ 2 dla spółek STABILNY i wszystkich, nadwyżka nad średnią spółek, pobicie SPY, połowy 2012–2016 / 2017+; liczba różnych spółek.
Hipoteza: F5 ≥ F1 w trafności, ale IC prognozy ≤ 0,3; PEG z F5 daje wyraźniejszy podział niż z F1 tylko poza próbą o kilka pp.

Wynik etapu 71 (2026-11-19): najlepsza własna prognoza (model F5: wzrost przychodów + mean reversion historycznego EPS) ma IC 0,25 poza próbą (historyczny EPS −0,21). W całym top 500 PEG z każdą prognozą słabo dzieli zwroty (mediany nadwyżki ok. −15…−22 pp w każdym koszyku), tylko z faktycznym przyszłym EPS (nieosiągalne) PEG < 1 daje +94 pp. W spółkach STABILNY niski PEG pomaga przy każdej prognozie (+51…+164 pp), ale to 1–12 spółek. Hipoteza potwierdzona (F5 trafniejszy, IC ≤ 0,3; zysk zwrotu z lepszej prognozy mały w przekroju).

## Etap 72: PEG z własną prognozą (model F5 i estymata przychodów F3) — MSFT, NVDA i portfel spółek stabilnych (zapisane 2026-11-19 PRZED uruchomieniem)
Użytkownik: „jaki zysk z NVIDIA i MSFT przy takim estymowanym EPS i PEG; sprawdź też portfel spółek stabilnych z tym szacowaniem EPS do PEG”.
(a) MSFT, NVDA: koszyki PEG (< 1, 1–2, ≥ 2) wg F5 i F3, zwrot 1 / 3 / 5 lat i nadwyżka nad SPY (jak etap 70). (b) Portfel: co roku w styczniu kupno spółek STABILNY
(etap 69) z PEG < 1 (wariant < 2, < 1,5) wg F5 / F3 / F1, każda za 1/10 konta (max 10 pozycji, kolejność od najniższego PEG), trzymanie 5 lat (wariant: sprzedaż,
gdy przestaje być STABILNY i PEG ≥ 3), wolna gotówka w SPY, koszt 0,1 %; 2013-01..2026-09; CAGR, DD, vs SPY / QQQ; kontrola bez najlepszej spółki.
Hipoteza: portfel ≈ SPY ± 3 pp (mało spółek, większość w SPY).

Wynik etapu 72 (2026-11-19): z prognozą F5 NVDA nigdy nie ma PEG < 2 (model przewiduje spowolnienie po szybkim wzroście EPS), MSFT tylko w 2014–2016. Portfele spółek stabilnych z PEG z własną prognozą: 12,6–15,5 %/rok vs SPY 14,6 % (QQQ 20,2 %), średnio 1–6 spółek, reszta w SPY. Hipoteza (≈ SPY ± 3 pp) potwierdzona.

## Etap 73: inwestor długoterminowy — spółki stabilne (przychody 10–18 % r/r) i paraboliczne; czy fundamenty liczą się dopiero po 5–10 latach; portfel z dokupowaniem przy niskim PEG (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „autor twierdzi, że w długim terminie (5–10 lat) dopiero stabilne przychody mają znaczenie, a rok–dwa to sentyment; chcę mieć spółkę nawet 10 lat i kupować,
gdy jest tania (PEG < 2, stabilne często ~1,5 to świetne okno; wzrostowe często < 1); 70 % spółek to stabilnie rosnące ze sprzedażą 10–18 % r/r; jedna paraboliczna da więcej”.
Dane top 500 USA (etap 68). STABILNA = przychody TTM r/r w [10 %, 18 %] teraz, 12 i 24 mies. temu, 0 ≤ dług/kapitał < 1, FCF > 0. PARABOLICZNA = wzorzec PARABOLA (etap 69).
(A) Horyzont: nadwyżka zwrotu nad średnią spółek top 500 po 12 / 36 / 60 / 120 mies. dla STABILNEJ, PARABOLICZNEJ i reszty (120 mies.: starty 2012–2016); mediana, odsetek pobić.
(B) Portfel 2013-01..2026-09: co miesiąc kupno transzą 2 % konta (max 4 transze / mies., max 10 % na spółkę przy kupnie, kolejność od najniższego PEG): STABILNA przy PEG < 2,
PARABOLICZNA przy PEG < 1 (część paraboliczna max 30 % konta); dokupowanie trzymanych przy tych samych progach; trzymanie bez limitu czasu; sprzedaż tylko przy załamaniu:
przychody r/r < 5 % teraz i rok temu albo dług/kapitał > 1; wolna gotówka w SPY. PEG = P/E ÷ (100 × CAGR EPS 5 lat) [wariant: ÷ CAGR przychodów 5 lat].
Warianty: tylko STABILNE; tylko PARABOLICZNE; obie; bez NVDA. CAGR, DD, vs SPY / QQQ / równe wagi top 500. Hipoteza: (A) przewaga STABILNEJ rośnie z horyzontem; (B) obie ≈ SPY + 0–3 pp.

Wynik etapu 73 (2026-11-20): (A) przewaga spółek o stabilnym wzroście 10–18 % nie rośnie wyraźnie z horyzontem (1 rok −4,8 pp, 3 lata −1,9, 5 lat +2,4 pp; 10 lat — 7 spółek, niewiarygodne); paraboliczne: wysoka średnia, ujemna mediana. Takie spółki to 1,2 % top 500 (3 lata z rzędu 10–18 %). (B) Portfele 10,5–13,2 %/rok vs SPY 14,6 %. Hipoteza (A) odrzucona, (B) — wynik poniżej SPY (gorzej niż zakładano).

## Etap 74: wzrost przychodów 5 lat > 8 %/rok, dług < 1, FCF > 0, ROE > 15 %, ROA > 10 %, ROE dziś > ROE 5 lat temu — portfel długoterminowy (zapisane 2026-11-20 PRZED uruchomieniem)
Użytkownik: „CAGR 5 lat sprzedaży powyżej 8 % plus reszta (dług itd.); podobno ROE > 15 %, ROA > 10 % i ROE dziś większe niż 5 lat temu”.
Dane top 500 USA (etap 68) + aktywa ogółem z SEC (nowe pobranie). Warunki na koniec miesiąca: K1 CAGR przychodów 5 lat > 8 %, K2 0 ≤ dług/kapitał < 1, K3 FCF > 0,
K4 ROE > 15 %, K5 ROA (zysk netto TTM / aktywa) > 10 %, K6 ROE teraz > ROE 60 mies. temu (wariant: 36 mies.). Zestawy: Z1 = K1–K3; Z2 = Z1 + K4; Z3 = Z2 + K5; Z4 = Z3 + K6.
(A) nadwyżka nad średnią spółek po 1 / 3 / 5 lat (mediana, pobicia, liczba spółek), połowy 2012–2016 / 2017+. (B) portfel w stylu użytkownika: co miesiąc transze 2 % konta
(max 4 / mies.), max 10 % na spółkę przy kupnie, kolejność od najniższego PEG (P/E ÷ CAGR przychodów 5 lat), warianty: bez progu PEG / PEG < 2; dokupowanie przy tych samych
warunkach; sprzedaż przy załamaniu (przychody r/r < 5 % teraz i rok temu lub dług/kapitał > 1); gotówka w SPY; 2013-01..2026-09; wariant z przycinaniem do 15 % w styczniu;
bez NVDA. Hipoteza: Z3 / Z4 dają kilka pp nad średnią spółek w 5 lat; portfel ≈ SPY + 0–3 pp; K6 (ROE rośnie) bez efektu (etap 58: Δ ROE słabe).

Wynik etapu 74 (2026-11-20): warunki jakości działają narastająco: mediana nadwyżki 5 lat nad średnią spółkę: Z1 −21 pp, Z2 −12, Z3 +1, Z4 (ROE rośnie vs 5 lat temu) +13 pp, w obu połowach (+15 / +13 pp), 77 spółek. Hipoteza: Z3/Z4 kilka pp — potwierdzona (więcej niż zakładano); K6 bez efektu — odrzucona (rosnące ROE dodaje najwięcej). Portfel Z4 20,5–22,8 %/rok, ale NVDA = 69–73 % portfela; bez NVDA 12,3 %, z przycinaniem do 15 % 16,0 % (SPY 14,6 %).

## Etap 75: + ROCE > 15 % (Z5) (zapisane 2026-11-20 PRZED uruchomieniem)
Użytkownik: „podobno używa jeszcze ROCE, też powyżej 15 %, jako Z5”. ROCE = zysk operacyjny TTM ÷ kapitał zaangażowany, kapitał zaangażowany = aktywa ogółem − zobowiązania bieżące
(ostatnie znane, ≤ 400 dni; zobowiązania bieżące — nowe pobranie z SEC; brak zobowiązań bieżących (np. banki) = brak ROCE). Z5 = Z4 + ROCE > 15 %; dodatkowo Z3 + ROCE > 15 %
(bez warunku rosnącego ROE). Analiza i portfel jak w etapie 74 (bez progu PEG / PEG < 2, przycinanie do 15 %, bez NVDA). Hipoteza: ROCE w dużej mierze pokrywa się z ROE i ROA
(mało spółek odpada), zmiana wyniku w granicach szumu.

Wynik etapu 75 (2026-11-20): ROCE jest silnie powiązane z ROE (0,83) i ROA (0,88). Z5 (Z4 + ROCE > 15 %): mediana nadwyżki 5 lat +22 pp (Z4 +13), ale tylko w 2017+ (+26 pp); w 2012–2016 +0,7 pp (10 spółek). Portfel z przycinaniem 17,7 % vs 16,0 % (Z4), bez NVDA 13,0 % vs 12,3 %. Hipoteza (zmiana w granicach szumu) potwierdzona — poprawa niestabilna między połowami.

## Etap 76: czy ocena ze strony wybiera dobre spółki, jakie wagi kategorii, nowe cechy jakości (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „czy możemy coś jeszcze określić lub dodać, żeby wyznaczyć dobrą spółkę? … sprawdzałeś korelację różnych parametrów?” + „do etapu 76 dodaj
4 pierwsze punkty z «czego jeszcze nie badaliśmy»” (rozwodnienie / skup akcji, jakość zysku FCF ÷ zysk netto, stabilność marży brutto, momentum ceny).
Dane: top 500 USA (etap 68, ze spółkami usuniętymi), koniec miesiąca 2012-01..2026-09, dane SEC znane w danym dniu (data złożenia); sektor: GICS (gics.csv),
brak — z kodu SIC (zakresy jak w etapie 45, przypisane do sektorów GICS). Nowe pobranie z SEC: zysk brutto (GrossProfit, zapas: przychody − CostOfRevenue /
CostOfGoodsAndServicesSold), aktywa bieżące, zapasy, gotówka + inwestycje krótkoterminowe.
Wynik = nadwyżka zwrotu nad średnią spółek top 500 po 12 / 36 / 60 mies. (60 mies.: starty do 2021-09).

(A) Ocena ze strony odtworzona historycznie (percentyle w sektorze, ≥ 5 spółek, brak = 50 pkt, ≥ 2 wskaźniki w grupie): Wzrost = przychody 1 r., CAGR 3 i 5 l.,
EPS 1 r., EPS 5 l. (łącznie), lata z przychodami > 10 % (z 5); Siła = marża brutto / operacyjna / netto, ROE, ROA, ROCE, marża FCF, dług/kapitał (mniej
lepiej), quick ratio, gotówka netto / kapitalizacja; Wycena = P/E, PEG (P/E ÷ CAGR EPS 5 l.), P/S, P/FCF (mniej lepiej), stopa FCF. Pominięte (brak historii):
prognoza EPS analityków, potencjał DCF. Ogólna = 0,4 / 0,35 / 0,25. Miary: IC Spearmana (średnia miesięczna, t Neweya-Westa z opóźnieniem h − 1), nadwyżka
kwintyli (K5 − K1), mediana nadwyżki K5, połowy 2012–2016 / 2017+.
(B) Wagi: siatka wag (wzrost, siła, wycena) co 0,05, suma 1; wybór najlepszego IC 36 mies. na startach 2012–2018, sprawdzian na startach 2019–2023-09
(36 mies.) i 2019–2021-09 (60 mies.); porównanie z 0,4 / 0,35 / 0,25 i z każdą grupą osobno.
(C) Nowe cechy: C1 lata z EPS r/r > 0 (z 5), C2 lata z ROIC > 15 % (z 5; ROIC ≈ zysk operacyjny × 0,79 ÷ (kapitał + dług − gotówka)), C3 zmiana liczby
akcji 3 lata (mniej = lepiej; skup), C4 FCF ÷ zysk netto (3 lata łącznie; zysk ≤ 0 = brak), C5 marża brutto (poziom) i C5b zmienność marży brutto
(odch. std. rocznej marży z 5 lat, mniej = lepiej), C6 momentum: zwrot 3 mies., 6 mies., 12 mies. bez ostatniego (12-1). Dla każdej: IC 12 / 36 / 60 mies.,
K5 − K1, połowy; IC częściowy po odjęciu oceny ogólnej (reszta rang z regresji na ranga oceny). Reguła przyjęcia do strony (ustalona teraz): IC 36 lub 60
mies. o tym samym znaku w obu połowach, |t| ≥ 2 w całości i IC częściowy > 0 (po uwzględnieniu kierunku).
Hipoteza: (A) ocena ogólna ma dodatni, ale słaby IC 60 mies. (0,03–0,08), siła i wzrost mocniejsze niż wycena; (B) najlepsze wagi przesuwają się od wyceny
do wzrostu / siły, ale zysk poza próbą ≤ 0,02 IC; (C) C1 i C2 przechodzą regułę (etap 58), C3 słaby dodatni, C4 słaby, C5b dodatni, momentum 12-1 dodatni
na 12 mies., ~0 na 60 mies.

Wynik etapu 76 (2026-11-20): (A) ocena ogólna ze strony prawie nie przewiduje nadwyżki: IC 5 lat 0,02 (t 2,0), top 10 % spółek wg oceny — średnio +24 pp
w 5 lat, ale mediana −17 pp (bije średnią 43 %). Siła finansowa działa (IC 5 lat 0,077, t 3,3, obie połowy), wycena ~0, wzrost liczony w sektorze ujemny
(−0,04). (B) najlepsze wagi w próbie 0,05 / 0,95 / 0 (prawie sama siła): poza próbą IC 3 lata 0,054 vs 0,029 przy wagach strony (5 lat 0,057 vs 0,054);
sama wycena: w próbie −0,06, poza próbą +0,14 — niestabilna. (C) regułę przechodzą: C1 lata z rosnącym zyskiem netto (IC 5 lat 0,051, t 3,2; częściowy 0,03)
i C3 zmiana liczby akcji 3 lata — mniej akcji (skup) lepiej (IC 5 lat 0,093, t 4,9, obie połowy 0,08 / 0,10; częściowy 0,083, t 3,8; K5 − K1 +12 pp).
Nie przechodzą: C2 lata z ROIC > 15 % (połowy z różnym znakiem), C4 FCF ÷ zysk (t 1,9), C5 marża brutto (t 1,4), C5b zmienność marży (~0), momentum 3 / 6 /
12-1 mies. (~0). Diagnoza po wyniku (poza regułą): te same cechy rankowane w całym zbiorze zamiast w sektorze działają lepiej — lata z przychodami > 10 %
IC 5 lat 0,058 (t 2,9) vs 0,001 w sektorze, gotówka netto / kapitalizacja 0,123 vs 0,072, marża netto 0,10 vs 0,056, quick ratio 0,084 vs −0,01; sektor
technologiczny +66 pp nadwyżki 5 lat (pozostałe −36…−3 pp) — porównanie tylko w sektorze usuwa znaczną część sygnału. Hipoteza: (A) słabiej niż zakładano,
siła > wycena — tak, wzrost > wycena — nie; (B) przesunięcie do siły — tak, zysk poza próbą 0,003–0,025 IC; (C) C1 tak, C2 nie, C3 silniej niż zakładano,
C4 słaby — tak, C5b i momentum — nie.

## Etap 77: ocena z odniesieniem do wszystkich spółek zbioru (decyzja użytkownika) i reguła „fundamenty spadają 2 lata z rzędu” (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „zamień odniesienie do wszystkich tych 500 spółek, nie zmieniaj reszty … jeżeli fundamenty zaczynają upadać dwa lata z rzędu, to coś jest nie tak
i trzeba sprzedać … silnie stabilne firmy rosnące rok do roku w perspektywie 5 lat dadzą duże zyski”. Zmiana na stronie jest decyzją użytkownika (nie zależy od wyniku);
test tylko opisuje skutek. Dane i miary jak w etapie 76 (cechy z r101). (A) Ocena z percentylami w całym zbiorze (zamiast w sektorze), z cechami dodanymi w etapie 76
(lata ze wzrostem zysku — wzrost, zmiana liczby akcji — siła), wagi strony 0,4 / 0,35 / 0,25; porównanie z tą samą oceną w sektorze: IC 1 / 3 / 5 lat, połowy,
top 10 % (średnia, mediana, odsetek pobić). (B) Flaga SPADEK = przychody TTM r/r < 0 teraz i 12 mies. temu ALBO zysk netto TTM r/r < 0 teraz i 12 mies. temu:
nadwyżka 1 / 3 / 5 lat spółek z flagą vs bez (średnia, mediana, pobicia), połowy; (C) spółki „silne i stabilne”: przychody > 10 % r/r w ≥ 4 z 5 lat i zysk
rósł w ≥ 4 z 5 lat, bez flagi SPADEK: nadwyżka 3 / 5 lat (średnia, mediana, pobicia), połowy.
Hipoteza: (A) IC 5 lat wyższy niż w sektorze (0,02) — ok. 0,05; (B) SPADEK: nadwyżka 3–5 lat ujemna (−5…−15 pp); (C) dodatnia średnia i mediana w 5 lat (+5…+20 pp).

Wynik etapu 77 (2026-11-20): (A) ocena na tle całego zbioru przewiduje wyraźnie lepiej niż w sektorze: IC 5 lat 0,066 (t 5,5; połowy 0,055 / 0,076) vs 0,039;
top 10 % wg oceny: średnio +33 pp w 5 lat (2012–2016 +16, 2017+ +49 pp), w sektorze +23 pp; siła na tle całego zbioru IC 5 lat 0,135 (t 6,2) — najsilniejsza;
wzrost ~0, wycena ~0. (B) flaga SPADEK (przychody lub zysk r/r < 0 dwa lata z rzędu; mediana 36 spółek): nadwyżka średnio −4,1 pp w 3 lata i −4,3 pp w 5 lat
(bez flagi +1,3 / +1,9 pp), odsetek pobić średniej 38 % vs 40 % (5 lat); efekt stały w połowach dla 5 lat, słaby. (C) spółki silne i stabilne (przychody > 10 %
w ≥ 4 z 5 lat, zysk rósł w ≥ 4 z 5, bez SPADKU; mediana 18): średnio +17 pp w 5 lat (2017+ +24 pp, 2012–2016 −5 pp), mediana −27 pp (jak cały zbiór −24) —
wynik średni ciągną najlepsze spółki. Hipoteza: (A) tak (0,066); (B) słabiej niż zakładano (−4 pp); (C) średnia tak, mediana nie, w 2012–2016 ujemna.

## Etap 78: każdy parametr osobno — 5 grup (kwintyle) i zwrot w 3 / 5 lat (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „dlaczego nie analizujesz pojedynczo jeden parametr, czy wpływał na wzrost”. Analiza opisowa jednego parametru naraz, dane i cechy jak w etapie 76
(top 500 USA PIT bez wykluczonych sektorów, starty co miesiąc 2012-01..2021-09 dla 5 lat, 2012-01..2023-09 dla 3 lat). Dla każdego parametru w każdym miesiącu
spółki z wartością dzielone na 5 równych grup (G1 najniższa … G5 najwyższa wartość, bez odwracania kierunku); dla każdej grupy: średni zwrot spółki w 3 / 5 lat,
nadwyżka nad średnią wszystkich spółek (pp), odsetek spółek bijących średnią; G5 − G1; zgodność znaku G5 − G1 w połowach 2012–2016 / 2017+. Parametry: wszystkie
wskaźniki oceny (przychody 1 r., CAGR 3 / 5 l., lata z przychodami > 10 %, zysk 1 r. / 5 l., lata ze wzrostem zysku, marże, ROE, ROA, ROCE, marża FCF, dług/kapitał,
quick ratio, gotówka netto / kapitalizacja, zmiana liczby akcji, P/E, PEG, P/S, P/FCF, stopa FCF) + FCF ÷ zysk, marża brutto, momentum 12-1.
Hipoteza: rosnące G1 → G5 (lub malejące) z różnicą ≥ 10 pp w 5 lat dla: lata z przychodami > 10 %, marże, ROE / ROA, gotówka netto, zmiana liczby akcji (malejąca);
brak wyraźnego schodka dla P/E, P/S, przychodów 1 r., momentum.

Wynik etapu 78 (2026-11-20): 5 lat, G5 − G1 (nadwyżka nad średnią, pp), zgodne w obu połowach: gotówka − dług / kapitalizacja +55, quick ratio +53, marża FCF +51,
FCF ÷ zysk +39, lata z przychodami > 10 % +34 (+35 / +33 — najrówniejszy schodek), P/S +26 (droższe lepiej), CAGR przychodów 5 l. +25, marża netto +24, CAGR
przychodów 3 l. +19, P/E +17, skup akcji +15 (G5: 46 % bije średnią vs 35 % w G1), przychody 1 r. −9, zysk 1 r. −16 (najszybszy wzrost w ostatnim roku gorzej).
Niezgodne połowy: zysk 5 l., ROA, ROE, ROCE, marża operacyjna i brutto, dług, lata ze wzrostem zysku, PEG (2012–2016 wysoki PEG lepiej, 2017+ gorzej), momentum.
Średnie ciągną najlepsze spółki: odsetek spółek bijących średnią w G5 to 38–49 %. Hipoteza: schodki dla lat z przychodami, marż (FCF, netto), gotówki, skupu — tak;
ROE / ROA — nie (niestabilne); brak schodka dla P/E i P/S — nie (wyższa wycena była lepsza), dla przychodów 1 r. i momentum — tak.

## Etap 79: szukanie bez założeń — ok. 50 cech z raportów i cen, wybór na 2012–2016, sprawdzian na 2017+ (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „nadal robisz podsumowanie moich, zamiast sprawdzić, co tak naprawdę ma znaczenie”. Zbiór jak w etapie 76 (top 500 USA PIT bez wykluczonych sektorów).
Cechy: wszystkie z etapów 76–78 + nowe: log kapitalizacji; wzrost aktywów 1 r.; wzrost kapitału własnego 3 l.; zysk brutto / aktywa; narosty (zysk − przepływy
operacyjne) / aktywa; capex / przychody; zapasy r/r − przychody r/r; gotówka / aktywa; current ratio; książkowa / rynkowa (kapitał / kapitalizacja); EV / przychody;
stopa zysku (zysk / kapitalizacja); zmiana marży operacyjnej 1 r. i 3 l.; zmiana marży brutto 3 l.; zmiana ROE 3 l.; przyspieszenie przychodów (1 r. − CAGR 3 l.);
przyspieszenie zysku; najgorszy rok przychodów z 5; zmienność rocznego wzrostu przychodów (5 l.); maks. spadek przychodów TTM w 5 l.; zmienność zysku (5 l.);
dźwignia operacyjna (wzrost zysku operacyjnego − wzrost przychodów, 3 l.); wzrost zysku 3 l.; przychody ostatni kwartał r/r i jego przyspieszenie (kwartał r/r −
ten sam 4 kwartały wcześniej); zmiana liczby akcji 1 r.; zwrot ceny 3 l. i 5 l. (odwrócenie długoterminowe); zmienność ceny 12 mies.; odległość od maks. 12 mies.
Metoda: (1) każda cecha osobno: IC Spearmana i G5 − G1 (kwintyle) dla nadwyżki 3 i 5 lat; okres WYBORU = starty 2012-01..2016-12, SPRAWDZIAN = starty 2017-01..
(2021-09 dla 5 l., 2023-09 dla 3 l.). „Odkrycie” = |t NW| ≥ 2 w wyborze i ten sam znak w sprawdzianie z |IC| ≥ połowa IC z wyboru. (2) Model LightGBM (płytkie
drzewa, 200 drzew, uczenie 0,03, liście ≥ 200 obs.) na rangach cech (w miesiącu) → ranga nadwyżki 5 l.; uczenie na wyborze, ocena na sprawdzianie: IC, nadwyżka
najlepszej piątki (G5) i porównanie z oceną ogólną strony (wersja z etapu 77) na tych samych startach; ważność cech = spadek IC po przemieszaniu cechy (sprawdzian).
Uwaga: zwroty okresu wyboru (do 2021) częściowo nakładają się w czasie na zwroty sprawdzianu (od 2017).
Hipoteza: odkrycia ≤ 10 cech, w tym gotówka netto / płynność, marża FCF, konsekwencja przychodów, zysk brutto / aktywa (znany czynnik), wzrost aktywów (ujemny);
model poza próbą IC 0,05–0,10, lepszy od oceny strony o ≤ 0,03.

Wynik etapu 79 (2026-11-20): odkrycia (5 lat; |t| ≥ 2 w 2012–2016 i ten sam znak w 2017+): skup akcji 3 l. (IC 0,082 / 0,104) i 1 r., marża FCF (0,115 / 0,070;
G5 − G1 +47 / +56 pp), marża netto i operacyjna, lata z przychodami > 10 % (0,074 / 0,052), CAGR przychodów 5 l., lata ze wzrostem zysku, wielkość (0,052 / 0,145),
niska zmienność kursu, oraz ujemne: szybki wzrost kapitału własnego 3 l. (−0,078 / −0,100) i zapasy rosnące szybciej niż sprzedaż; dla 3 lat dodatkowo capex /
przychody ujemnie (−0,029 / −0,106; w 5 l. sprawdzian −0,130, G5 − G1 −59 pp). Zmieniły znak między okresami: ROE, ROA, ROCE, zmiana ROE (2012–2016 ujemne, 2017+
mocno dodatnie), wskaźnik księgowa / rynkowa (2017+ −0,164: tanie „value” przegrywały), zwrot 3–5 l., zmienność zysku; gotówka netto i quick ratio silne w 2012–2016,
słabsze w 2017+. Model LightGBM poza próbą (2017–2021): IC 0,126 (t 2,3) vs ocena strony 0,076 (t 4,3), ale najlepsza piątka modelu +14,6 pp vs strony +27,3 pp;
najważniejsze w modelu: wielkość, księgowa / rynkowa, gotówka / aktywa, capex / przychody, maks. spadek przychodów 5 l., skup akcji, marża operacyjna. Hipoteza:
≤ 10 odkryć — 12 (5 l.); gotówka / płynność — tylko w 2012–2016; zysk brutto / aktywa — nie; wzrost aktywów — nie; model lepszy o ≤ 0,03 — o 0,05 IC, ale gorsza piątka.

## Etap 80: strategia ze strony — kupno spółek z najwyższą oceną przy uczciwej wycenie i reguły sprzedaży (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „jak byś wybierał akcje o najwyższym score i uczciwej wycenie, czy ta strategia zarabia i kiedy sprzedać? To jest teraz najważniejsze”.
Zbiór: top 500 USA PIT bez wykluczonych sektorów (etap 76), tylko spółki z kursem sprzed ≥ 60 mies. (≥ 5 lat na giełdzie). Ocena ogólna jak na stronie
(percentyle w całym zbiorze; wzrost: przychody 1 r., CAGR 3 / 5 l., zysk 1 r. / 5 l., lata z przychodami > 10 %, lata ze wzrostem zysku; siła: marże brutto /
operacyjna / netto, ROE, ROA, ROCE, marża FCF, dług/kapitał, quick ratio, gotówka netto / kapitalizacja, zmiana liczby akcji 3 l., capex / przychody, wzrost
kapitału 3 l.; wycena: P/E, PEG, P/S, P/FCF, stopa FCF; wagi 0,4 / 0,35 / 0,25). PEG historyczny = P/E ÷ (100 × CAGR zysku netto 5 l.) — prognozy analityków
(używane na stronie) nie mają historii. Portfel co miesiąc, 2013-01..2026-09, koszt 0,1 % przy transakcji, równe wagi przy kupnie (1 / N konta), wolne miejsca
uzupełniane spółkami z najwyższą oceną spełniającymi warunek kupna, gotówka w SPY.
Kupno (K): ocena ogólna w top 10 % zbioru i PEG 0–2 (warianty: PEG 0–1; bez progu PEG; top 20 %). N = 20 (warianty 10, 30).
Sprzedaż (S): S0 nigdy (tylko wycofanie z obrotu); S1 ocena spada poza top 30 %; S2 fundamenty słabną 2 lata z rzędu (przychody lub zysk r/r < 0 teraz i rok
wcześniej); S3 PEG > 3 lub ujemny zysk; S4 = S2 lub S3; S5 co rok w styczniu sprzedaż spółek niespełniających warunku kupna.
Miary: CAGR, maks. obsunięcie, średni czas trzymania, średnia liczba spółek, odsetek kapitału w spółkach; vs SPY, QQQ, równe wagi zbioru; połowy 2013–2019 /
2020–2026; kontrola bez najlepszej spółki (NVDA). Hipoteza: K + S0/S2 ≈ SPY + 0–4 pp/rok; S1 (sprzedaż po spadku oceny) gorzej niż S0 przez koszty i wcześniejszą
sprzedaż zwycięzców; S3 (PEG > 3) obcina zwycięzców — gorzej niż S0; S2 ≈ S0 ± 1 pp.

Wynik etapu 80 (2026-11-20): kupno top 10 % oceny + PEG 0–2, N = 20, 2013-01..2026-09 (SPY 14,6 %/rok, QQQ 20,2 %, równe wagi 13,8 %): S0 nigdy 16,0 %
(DD −29 %; tylko 24 zakupy — portfel z 2013 r.), S1 spadek oceny 16,7 %, S2 fundamenty słabną 2 lata 20,1 % (DD −36 %, mediana trzymania 24 mies.), S3 PEG > 3
16,1 %, S4 (S2 lub S3) 16,9 %, S5 roczna przebudowa 16,3 %. Bez NVDA: S0 16,0 %, S2 16,4 %. Połowy: 2013–2019 S0 14,5 %, S2 13,2 %, S4 13,4 % (SPY 14,0 %);
2020–2026 S0 14,9 %, S2 17,7 %, S3 22,1 %, S4 24,3 % (SPY 15,5 %, QQQ 20,8 %). PEG 0–1 + S0 30,9 % i N = 30 + S0 29,3 % to efekt NVDA (63–78 % portfela).
Hipoteza: K + S0/S2 ≈ SPY + 0–4 pp — tak (+1,4 / +5,5 pp, bez NVDA +1,4 / +1,8 pp); S1 gorzej niż S0 — nie (podobnie); S3 obcina zwycięzców — w całości ≈ S0,
w 2020–2026 lepiej; S2 ≈ S0 ± 1 pp — nie, S2 +4 pp (głównie NVDA i 2020–2026; w 2013–2019 −1,3 pp).

## Etap 81: strategia użytkownika — trzymaj dobre firmy, dokupuj przy korzystnym PEG, sprzedaj, gdy fundamenty się psują (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „jak firma rośnie, to trzymasz i dokupujesz, kiedy PEG pokaże korzystną cenę … trzymasz, aż wszystko się zgadza, ale jak zaczyna się psuć
i pogarszać, to rozważamy sprzedaż”. Zbiór, ocena, PEG (historyczny) jak w etapie 80; 2013-01..2026-09, koszt 0,1 %, wolna gotówka w SPY.
Wejście: ocena w top 10 % i PEG 0–2 → pierwsza transza 4 % konta (max 4 nowe spółki / mies., kolejność od najwyższej oceny).
Dokupowanie (D): trzymana spółka z PEG 0–1 („korzystna cena”) i bez pogorszenia → transza 2 % konta, max 1 transza / spółkę / mies., limit pozycji 15 %
konta przy dokupowaniu (warianty: bez dokupowania; PEG 0–1,5; limit 10 % / 20 %). Sprzedaż (P = pogorszenie): P1 fundamenty słabną 2 lata z rzędu
(przychody lub zysk r/r < 0 teraz i rok wcześniej); P2 = P1 lub ocena spada poniżej mediany zbioru (pogorszenie jakości); P3 = P1 lub 2 z 3: przychody r/r < 0,
zysk r/r < 0, ocena siły finansowej spadła o ≥ 2 pkt w 12 mies. Bez sprzedaży z powodu samej wysokiej wyceny.
Miary: CAGR, maks. obsunięcie, średnia liczba spółek, odsetek w spółkach, największe pozycje; vs SPY, QQQ, etap 80 (S2: 20,1 %); połowy 2013–2019 / 2020–2026
(start od zera); bez NVDA. Hipoteza: dokupowanie przy PEG 0–1 dodaje 0–2 pp/rok vs bez dokupowania; P1 ≈ P3, P2 gorzej (sprzedaje za wcześnie);
całość ≈ etap 80 S2 ± 2 pp; bez NVDA SPY + 0–3 pp.

Wynik etapu 81 (2026-11-20): 2013-01..2026-09 (SPY 14,6 %, QQQ 20,2 %): P1 (sprzedaż, gdy fundamenty słabną 2 lata) z dokupowaniem przy PEG 0–1 18,2 %/rok
(DD −37 %, średnio 10 spółek), bez dokupowania 18,4 % (DD −34 %, 23 spółki); dokupowanie przy PEG 0–1,5 20,4 %, limit 10 % 19,8 %, 20 % 19,3 %; P2 (P1 lub ocena
poniżej mediany) 17,2–17,3 %; P3 (P1 lub 2 z 3 pogorszeń) 13,5–15,0 %. Bez NVDA: P1 z dokupowaniem 16,2 %, bez dokupowania 17,0 %. Połowy: 2013–2019 P1 bez
dokupowania 15,0 % (SPY 14,0 %), z dokupowaniem 11,4 % (dokupowanie tanich SBUX, LUV); 2020–2026 bez 21,4 %, z 22,6 % (SPY 15,5 %, QQQ 20,8 %).
Hipoteza: dokupowanie +0–2 pp — nie (≈ 0 w całości, −3,6 pp w 2013–2019, +1,2 pp w 2020–2026; koncentruje portfel); P1 ≈ P3 — nie (P3 −3…−5 pp, sprzedaje
za wcześnie); P2 gorzej — tak (−1 pp); ≈ etap 80 S2 ± 2 pp — tak; bez NVDA SPY + 0–3 pp — tak (+1,6…+2,4 pp).

## Etap 82: sygnały ostrzegawcze — co wyprzedza załamanie kursu dobrych spółek i czy sprzedaż na sygnale poprawia portfel (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „sprawdź, jakie parametry sprawiają pogorszenie ceny, żeby spodziewać się załamania i sprzedać spółkę”. Zbiór jak w etapie 80 (≥ 5 lat na giełdzie).
Próba: spółki „dobre” — ocena ogólna w top 30 % zbioru w danym miesiącu (to, co mogłoby być w portfelu). Wynik: nadwyżka zwrotu nad średnią zbioru w 12 mies.
i „załamanie” = nadwyżka 12 mies. ≤ −30 pp. Sygnały (stan na koniec miesiąca): Z1 przychody ostatniego kwartału r/r < 0; Z2 wzrost przychodów 12 mies. spadł
o ≥ 10 pp vs rok wcześniej; Z3 marża operacyjna spadła o ≥ 3 pp r/r; Z4 zysk netto r/r < 0; Z5 ocena ogólna spadła o ≥ 1,5 pkt w 12 mies.; Z6 ocena siły spadła
o ≥ 2 pkt w 12 mies.; Z7 kurs ≥ 30 % poniżej maks. 12 mies.; Z8 kurs poniżej średniej 10 mies.; Z9 zwrot 6 mies. ≤ −20 %; Z10 PEG > 3; Z11 P/E > 1,5 × mediana
własnego P/E z 36 mies.; Z12 liczba akcji +3 % r/r (emisja); Z13 zapasy rosną o ≥ 10 pp szybciej niż przychody; Z14 FCF < 0; Z15 (odniesienie) fundamenty słabną
2 lata z rzędu. Miary: dla każdego sygnału — średnia nadwyżka 12 mies. z sygnałem vs bez, odsetek załamań z sygnałem vs bez (krotność), liczba obserwacji;
okres WYBORU starty 2013–2018, SPRAWDZIAN 2019–2025-09. Sygnał „ostrzegawczy” = w wyborze nadwyżka z sygnałem niższa o ≥ 5 pp (t ≥ 2, błąd grupowany po miesiącach)
i ten sam znak w sprawdzianie. Portfel: strategia z etapu 81 bez dokupowania (sprzedaż P1) + dodatkowa sprzedaż przy każdym sygnale ostrzegawczym osobno
i przy dwóch najlepszych łącznie; CAGR, DD, połowy 2013–2019 / 2020–2026, bez NVDA.
Hipoteza: sygnały cenowe (Z7–Z9) i spadek oceny (Z5, Z6) wskazują gorszą przyszłość o kilka pp, ale jako reguła sprzedaży nie poprawiają portfela (sprzedają
zwycięzców w korektach); wycena (Z10, Z11) — słaby sygnał; Z1 / Z3 — ostrzegawcze, poprawa portfela ≤ 1 pp.

Wynik etapu 82 (2026-11-20): żaden sygnał nie przeszedł reguły ostrzegawczej. Dla dobrych spółek (ocena top 30 %) nadwyżka 12 mies. z sygnałem vs bez: w wyborze
od −6 pp (emisja akcji, t −1,0) do +41 pp (P/E > 1,5 × własna mediana), w sprawdzianie od −43 pp (spadek oceny siły, 3 obs.) do +14 pp; odsetek załamań (≤ −30 pp)
z sygnałem 6–24 % vs bez 10–17 % — sygnały cenowe (kurs −30 % od szczytu, zwrot 6 mies. ≤ −20 %) nieco częściej poprzedzają dalsze spadki (14–21 % vs 10–15 %),
ale średnio bez gorszego zwrotu (odbicia). Portfel (P1 18,4 %/rok): każdy dodatkowy sygnał sprzedaży poza dwoma obniżył wynik — przychody kwartału r/r < 0: 13,4 %,
spadek wzrostu przychodów: 13,2 %, spadek oceny: 14,3 %, kurs −30 % od szczytu: 14,4 %, kurs poniżej średniej 10 mies.: 15,3 % (DD −30 %), PEG > 3: 16,9 %;
emisja akcji > 3 % r/r 19,5 % i FCF < 0 19,0 % (poprawa po fakcie, bez sprawdzenia w połowach). Hipoteza: sygnały cenowe nie poprawiają portfela — tak; Z1 / Z3
ostrzegawcze — nie (Z1 −5 pp w portfelu); wycena słaba — tak (w wyborze wysokie P/E wręcz lepiej).

## Etap 83: sprzedaż, gdy 2 z 7 kryteriów listy kontrolnej przestają być spełnione (zapisane 2026-11-20 PRZED uruchomieniem)

Użytkownik: „tam jest ta ocena przez 7 parametrów — jak dwa będą niespełnione, to sprzedaj; sprawdź takie coś”. Zbiór, portfel i PEG (historyczny) jak w etapach 80–81
(transza 4 % konta, bez dokupowania, gotówka w SPY, koszt 0,1 %, 2013-01..2026-09). Listy: L7 „7/7 niskie ryzyko” — przychody 5 l. > +50 %, przychody 1 r. > 5 %,
zysk 1 r. > 5 %, ROE > 15 %, dług/kapitał 0–1, FCF > 0, PEG 0–1; J7 „Jakość” — CAGR przychodów 5 l. > 8 %, dług/kapitał 0–1, FCF > 0, ROE > 15 %, ROA > 10 %,
ROE wyższe niż 3 lata temu, ROCE > 15 %. Przy sprzedaży brak danych = kryterium spełnione (nie sprzedajemy przez lukę w danych); przy kupnie brak = niespełnione.
Warianty: wejście E1 = ocena top 10 % + PEG 0–2 (jak etap 81); E2 = 7/7 danej listy (kolejność od najwyższej oceny). Sprzedaż: ≤ 5/7 (2 niespełnione) danej listy;
≤ 4/7 (3 niespełnione); ≤ 5/7 lub P1 (fundamenty słabną 2 lata); odniesienie P1. Miary: CAGR, DD, liczba spółek, mediana trzymania, połowy 2013–2019 / 2020–2026,
bez NVDA. Hipoteza: E1 + sprzedaż ≤ 5/7 L7 gorzej niż P1 (kryterium PEG 0–1 i przychody 1 r. sprzedają zwycięzców przy przejściowych wahaniach), J7 ≈ P1 ± 2 pp;
E2 L7 ≈ etap 68 (18–21 %).

Wynik etapu 83 (2026-11-20): 2013-01..2026-09 (SPY 14,6 %, QQQ 20,2 %; odniesienie E1 + P1 18,4 %): wejście E1 (ocena + PEG) i sprzedaż ≤ 5/7: lista 7/7 16,6 %,
Jakość 16,3 % (≤ 5/7 lub P1: 16,5 / 15,6 %); ≤ 4/7: 16,5 / 19,9 %. Wejście 7/7: lista 7/7 — sprzedaż ≤ 5/7 14,4 % (średnio 49 % kapitału w spółkach, mało
spółek spełnia 7/7), P1 16,4 %; Jakość 7/7 — ≤ 5/7 16,9 % (DD −30 %), ≤ 4/7 21,0 %, P1 20,7 % (NVDA 43–45 % portfela). Połowy: 2013–2019 wszystkie warianty
≤ 5/7 12,3–13,6 % (SPY 14,0 %, E1 + P1 15,0 %); 2020–2026 17,1–22,2 % (SPY 15,5 %, E1 + P1 21,4 %). Bez NVDA: E1 + P1 17,0 %, Jakość 7/7 + ≤ 5/7 16,6 %,
E1 + ≤ 5/7 7/7 16,0 %, 7/7 + ≤ 5/7 14,4 %. Hipoteza: lista 7/7 ≤ 5/7 gorzej niż P1 — tak (−1,8 pp); Jakość ≈ P1 ± 2 pp — tak (−2,1 pp z E1, −1,5 pp z
wejściem 7/7); wejście 7/7 ≈ etap 68 (18–21 %) — nie (14,4 %; tu PEG historyczny zamiast prognoz analityków, transza 4 %, inny zbiór).

## Etap 84: portfel pół na pół — CEM10 i strategia fundamentalna (zapisane 2026-11-21 PRZED uruchomieniem)

Użytkownik: „tak, sprawdź pół na pół CEM10 i fundamentalną”. Okres 2013-01..2026-09 (wspólny; dane SEC od 2011). CEM10 jak w etapie 12 (S&P 500 PIT, N = 10,
zwrot 6 mies. > 30 % i kurs > SMA 10, ranking po zwrocie 6 mies., wyjście pod SMA 10, brak zakupów, gdy SPY < SMA 12, gotówka nieoprocentowana, koszt 0,1 %).
Fundamentalna F1 = etap 81 bez dokupowania (ocena top 10 % + PEG 0–2, transza 4 %, sprzedaż, gdy przychody lub zysk spadają 2 lata z rzędu, gotówka w SPY);
F2 = wejście 7/7 Jakość + ta sama sprzedaż (etap 83). Połączenia: 50/50 z wyrównaniem do 50/50 co rok w styczniu; 50/50 bez wyrównywania; 50/50 z wyrównaniem
co miesiąc. Miary: CAGR, maks. obsunięcie, zmienność, Sharpe (bez stopy wolnej), korelacja miesięcznych zwrotów CEM10 i F, zwroty rok po roku, najgorszy rok,
lata lepsze od SPY; połowy 2013–2019 / 2020–2026 (start od zera); bez NVDA w obu częściach. Hipoteza: korelacja 0,6–0,85; 50/50 CAGR między składnikami,
obsunięcie mniejsze od gorszego składnika o 2–5 pp, Sharpe ≥ lepszego składnika.

Wynik etapu 84 (2026-11-21): 2013–2026: CEM10 23,6 %/rok (DD −33 %, zmienność 27 %), F1 18,4 % (DD −34 %), F2 20,7 % (DD −34 %), SPY 14,6 %, QQQ 20,2 %;
korelacja miesięcznych zwrotów CEM10–F 0,61–0,63. 50/50 z wyrównaniem co rok: CEM10 + F1 21,7 % (DD −23 %, Sharpe 1,04), CEM10 + F2 22,9 % (DD −23 %, Sharpe 1,07);
bez wyrównywania 21,4 / 22,3 %, co miesiąc 21,6 / 22,8 % (DD −23 %). Połowy: 2013–2019 CEM10 10,8 %, F1 15,0 %, 50/50 13,1 % (SPY 14,0 %); 2020–2026 CEM10 37,2 %,
F1 21,4 %, 50/50 30,3 % (SPY 15,5 %). Najgorszy rok: CEM10 −16 % (2018), F1 −25 % (2022), 50/50 −14 % (2018) / −11 % (2022). Bez NVDA: CEM10 21,3 %, F1 17,0 %,
50/50 19,8 % (DD −22 %). Hipoteza: korelacja 0,6–0,85 — tak; CAGR między składnikami — tak; obsunięcie mniejsze o 2–5 pp — więcej: o ok. 10 pp (−23 % vs −33/−34 %);
Sharpe ≥ lepszego składnika — tak (≈ F2, wyżej niż CEM10). CEM10 i F wygrywają w różnych latach (2014, 2019, 2022, 2023 vs 2024, 2026).

## Etap 85: pół na pół z ograniczoną liczbą spółek — po 5 lub po 10 na strategię (zapisane 2026-11-21 PRZED uruchomieniem)

Użytkownik: „ile akcji wziąłeś? nie chcę 50, tylko po 5 max na strategię albo po 10, żeby mieć 20 akcji”. Jak etap 84, ale: CEM10 N = 5 lub 10; część fundamentalna
ma N miejsc po 1/N swojej części (kupno w wolne miejsca od najwyższej oceny, bez dokupowania, sprzedaż, gdy przychody lub zysk spadają 2 lata z rzędu, gotówka
w SPY): F1 = ocena top 10 % + PEG 0–2, F2 = 7/7 Jakość. Warianty: 5 + 5 i 10 + 10, 50/50 z wyrównaniem co rok. Miary jak w etapie 84 (CAGR, DD, zmienność, Sharpe,
połowy, rok po roku, bez NVDA). Hipoteza: 10 + 10 ≈ etap 84 (±2 pp); 5 + 5 — wyższa zmienność i obsunięcie o kilka pp, CAGR ±4 pp (większa zależność od kilku spółek).

Wynik etapu 85 (2026-11-21): 2013–2026 (SPY 14,6 %, QQQ 20,2 %): 10 + 10 — CEM10 + F1 24,2 %/rok (DD −24 %, Sharpe 1,10), CEM10 + F2 23,2 % (DD −24 %);
5 + 5 — CEM10 + F1 25,7 % (DD −30 %), CEM10 + F2 29,4 % (DD −30 %). Składniki: CEM10 N=5 28,0 % (DD −41 %), N=10 23,6 %; F1 N=5 19,8 %, N=10 22,9 %; F2 N=5 26,2 %
(DD −43 %), N=10 21,1 %. Połowy: 2013–2019 — 10 + 10 F1 13,5 %, F2 10,9 %; 5 + 5 10,3–10,7 % (SPY 14,0 %, CEM10 N=5 6,8 %); 2020–2026 — 10 + 10 27,2–30,2 %, 5 + 5
37–38 % (CEM10 N=5 54,9 %, w 2026 +229 %). Bez NVDA: 10 + 10 19,1–21,1 % (DD −21 %), 5 + 5 25,2–26,5 %. Hipoteza: 10 + 10 ≈ etap 84 ± 2 pp — tak (+1,5 / +0,3 pp);
5 + 5 większe obsunięcie — tak (−30 % vs −24 %), CAGR ± 4 pp — wyższy o 4–6 pp, ale cała przewaga z 2020–2026 (w 2013–2019 o 3–4 pp poniżej SPY).

## Etap 86: test wszystkich tez z 4 filmów autora (rentowność, przepływy, typy Lyncha, przewidywanie wzrostu zysku) (zapisane 2026-11-21 PRZED uruchomieniem)

Użytkownik: „przetestuj wszystko z tych filmów, nie pomijaj niczego”. Dane: top 500 USA PIT ze spółkami usuniętymi (etap 68), dane SEC znane w dniu startu;
starty: styczeń każdego roku 2012–2021 (5 lat naprzód) i 2012–2023 (3 lata); miara jak u autora: MEDIANA zwrotu ceny spółek w grupie w 5 (3) lat, liczba
obserwacji, odsetek bijących medianę wszystkich, połowy startów 2012–2016 / 2017–2021. Filmy 1–3: bez sektorów wykluczonych (jak u autora); film 4: wszystkie sektory.
Przepływy i bilans: ostatni znany rok obrotowy (autor: 12 mies.) — przybliżenie; skup / emisja / dywidendy — nowe pobranie z SEC (PaymentsForRepurchaseOfCommonStock,
ProceedsFromIssuanceOfCommonStock + ProceedsFromStockOptionsExercised, PaymentsOfDividends[CommonStock]).
F1 (rentowność, filtry narastająco): R1 ROE ≥ 15 %; R2 + ROA ≥ 10 %; R3 + ROE wyższe niż 3 lata temu; R4 + ROCE (zysk operacyjny ÷ (aktywa − zobowiązania bieżące))
≥ 30 %; wariant R4' ROCE ≥ 25 %; dla każdego kroku: mediana spółek, które przeszły, i tych, które przeszły poprzednie, ale odpadły na tym kroku; to samo bez sektora
technologicznego. Teza autora: 63 → 68 → 78 → 82 → 91 % (ROCE ≥ 25 %: 88 %), bez technologii 61 → 83 %.
F2 (przepływy, narastająco): P1 przepływy operacyjne ≥ 30 % długu (brak długu = spełnione); P2 + capex < 35 % przepływów operacyjnych; P3 + skup netto (skup − emisje)
> 2 % kapitalizacji; P4 + FCF > 12 % aktywów; bez technologii. Teza: 51 / 77 → 80 → 82 → 86 % (wszystkie 66 %). Rampy capex: capex ≥ 2 × capex sprzed 2 lat i ≥ 5 %
przychodów; podział: „bogate w gotówkę przed rampą” (przepływy operacyjne sprzed 2 lat ≥ 3 × ówczesny capex); wśród bogatych: zwrot z nowych aktywów (Δ przepływów
operacyjnych ÷ Δ aktywów, 2 lata) ≥ 0,20 vs < 0,10; odsetek spełniających P1–P4 po 3 latach. Teza: rampy 56 % vs reszta 67 %; bogate 82 % vs reszta 28 %; bogate
z wysokim zwrotem 149 % vs niskim 20 %; 3 × częściej spełniają P1–P4 później.
F3 (typy Lyncha, na starcie; spółka może mieć kilka): stabilnie rosnąca — CAGR przychodów 5 l. 8–18 % i kapitalizacja ≥ 20 mld; szybko rosnąca — CAGR przychodów lub
zysku 5 l. ≥ 20 %; wolno rosnąca — CAGR przychodów < 8 % i dywidenda; cykliczna — w którymś z 5 lat przychody −10 % lub gorzej; wychodząca z kłopotów — zysk 12 mies.
> 0, a rok wcześniej < 0. Miary: mediana 3 / 5 lat; stabilnie rosnące: odsetek z ≥ +50 % w 3 lata; PEG (historyczny, P/E ÷ CAGR zysku 5 l.) ≤ 1,5 vs > 1,5
(stabilne), < 1 / 1–1,6 / > 1,6 (szybkie); cykliczne: P/E w dolnej vs górnej tercyli (teza: niskie P/E u cyklicznych = pułapka); wolno rosnące: P/E ≤ 18 vs > 25;
wychodzące z kłopotów: mediana i odsetek spadków > 50 %.
F4 (przewidywanie wzrostu zysku; wszystkie sektory): pasma przeszłego wzrostu przychodów 5 l. (łącznie < 0, 0–25, 25–50, 50–100, > 100 %) → mediana przyszłego wzrostu
przychodów i zysku netto w 5 lat (starty 2012–2021, gdy jest 5 lat danych); stabilność dla spółek cyklicznych (korelacja rang przeszłego i przyszłego wzrostu: cykliczne
vs pozostałe); wielkość: 100 największych vs pozostałe — mediana przyszłego CAGR zysku 5 l. (teza: 5,7 vs 8,4 % dla 10 lat); stopa bazowa: rozkład CAGR zysku 5 l.
(teza: ~50 % w 0–20 %, ~25 % spadek, 13 % ≥ 30 %); jednorazowe zyski: zysk r/r > +100 % przy przychodach < +30 % — mediana zwrotu 1 / 3 lata vs reszta; skup a EPS:
różnica wzrostu EPS i zysku netto 5 l. (udział skupu) i czy wzrost EPS „ze skupu” (EPS − zysk ≥ 5 pp/rok) daje gorszy zwrot; migawka dziś: odsetek spółek z prognozą
EPS ≥ 15 % i wzrostem przychodów < 5 %/rok (teza: 1 na 7). Nietestowalne (brak danych historycznych): trafność prognoz analityków, wartość aktywów (asset play).
Hipoteza: kierunki z F1 i F2 potwierdzą się (rosnąca mediana z filtrami), ale słabiej niż u autora i nie we wszystkich połowach; ROCE ≥ 30 % i skup > 2 % — mała różnica;
rampy bogate z wysokim zwrotem — lepiej, ale mało obserwacji; typy: niski PEG pomaga stabilnym (etap 70), cykliczne z niskim P/E gorzej; F4: przeszły wzrost przychodów
monotonicznie przewiduje przyszły (etap 49), duże spółki rosną wolniej, jednorazowe zyski — gorszy zwrot.

Wynik etapu 86 (2026-11-21), mediana zwrotu ceny w 5 lat, starty w styczniu 2012–2021:
F1 rentowność (bez wykluczonych sektorów): wszystkie 69 %, R1 ROE ≥ 15 % 70 %, R2 + ROA ≥ 10 % 79 % (odpadłe 63 %), R3 + ROE rośnie 86 % (odpadłe 71 %), R4 + ROCE ≥ 30 % 103 %
(odpadłe 78 %), ROCE ≥ 25 % 99 % — jak u autora (63 → 91 %), ale tylko dla startów 2017+ (R4 113 % vs 59 %); w 2012–2016 filtry nie pomagały (R4 75 % vs 81 %).
Bez technologii: 64 → 62 → 66 → 73 → 86 %. F2 przepływy: P1 OCF ≥ 30 % długu 73 % vs odpadłe 54 % (obie połowy), P2 capex < 35 % OCF 76 % vs 63 %, P3 skup > 2 % 79 % vs 72 %
(bez technologii 72 vs 56 %), P4 FCF > 12 % aktywów 77 % vs odpadłe 79 % — bez efektu; wynik końcowy 77 % (autor 86 %). Rampy capex: 35 % vs 68 % bez rampy; bogate w gotówkę
77 % vs niebogate 0 %; bogate z wysokim zwrotem z nowych aktywów 108 % (n 11) vs niskim 63 % (n 15); spełniają P1–P4 po 3 latach 20 % vs 4–6 % — kierunki jak u autora.
F3 typy: stabilnie rosnące 83 % (najlepiej; 2012–2016 80 %, 2017+ 84 %), szybko rosnące 56 %, wolno rosnące 63 %, cykliczne 78 %, wychodzące z kłopotów 58 %; stabilne z ≥ +50 % w 3 lata
39 % (wszystkie 40 %). Stabilne PEG ≤ 1,5 93 % vs > 1,5 86 % (połowy przeciwne: 62 / 121 % i 117 / 84 %); szybkie PEG < 1 57 %, 1–1,6 43 %, > 1,6 56 % — bez wzoru; cykliczne
z niskim P/E 79 % = wysokie P/E 79 % (pułapka nie potwierdzona); wolno rosnące P/E ≤ 18 43 % vs > 25 65 % (odwrotnie niż teza); wychodzące z kłopotów: spadek > 50 % 11 % vs 5 %.
F4: przeszły wzrost przychodów 5 l. → przyszłe przychody 20 / 20 / 35 / 51 / 96 % i zysk 21 / 16 / 47 / 65 / 103 % (rośnie od pasma 25–50 %); korelacja przeszłego i przyszłego wzrostu:
cykliczne 0,11 vs pozostałe 0,50; 100 największych: przyszły CAGR zysku 6,7 % vs 8,0 %; stopa bazowa zysku 5 l.: spadek 32 %, 0–20 %/rok 51 %, 20–30 % 8 %, ≥ 30 % 9 %; skok zysku
przy słabych przychodach: 3 lata 28 % vs 38 %; EPS „ze skupu” 68 % vs 63 % (bez kary); dziś 20 % spółek z prognozą ≥ 15 % ma przychody < 5 %/rok (autor 14 %).
Hipoteza: F1 i F2 kierunkowo tak, słabiej i nie w obu połowach (F1 tylko 2017+); ROCE ≥ 30 % — więcej niż zakładano; skup > 2 % — mała różnica (tak); P4 — bez efektu; rampy — tak
(mało obserwacji); typy: niski PEG u stabilnych — niestabilny, cykliczne z niskim P/E — nie gorzej (teza nie potwierdzona); F4 — tak (monotonicznie od 25 %, duże wolniej,
jednorazowe zyski gorzej).

Uwaga do etapów 70–72, 80–83 i 86 (2026-11-21, po uwadze użytkownika): wszystkie testy z PEG używały PEG historycznego (P/E ÷ przeszły CAGR zysku 5 l.) albo własnej prognozy,
bo nie mamy historii prognoz analityków. Teza autora dotyczy PEG z prognozą analityków (P/E ÷ oczekiwany wzrost EPS 3–5 lat) — tych testów NIE należy traktować jako
potwierdzenia ani obalenia. Etap 86 „progi PEG w typach niestabilne” = niesprawdzone, nie „niepotwierdzone”. Dane autora (szerszy zbiór, prognozy, normalizacja zysków) są lepsze.

## Etap 87: test tez z kolejnych 4 filmów autora (przyspieszenie przychodów, ROIC, pułapki wartości, spadki po dobrych wynikach) (zapisane 2026-11-21 PRZED uruchomieniem)

Użytkownik wkleił transkrypcje 4 kolejnych filmów (wcześniej: „przetestuj wszystko z tych filmów, nie pomijaj niczego”). Dane jak w etapie 86 (top 500 USA PIT ze spółkami usuniętymi,
starty w styczniu, MEDIANA zwrotu ceny, połowy), wszystkie sektory (jak u autora: S&P 500) i wariant bez wykluczonych sektorów.
F5 przyspieszenie: 5 rocznych wzrostów przychodów (TTM rok do roku) z ostatnich 5 lat; „przyspiesza” = nachylenie prostej dopasowanej do nich > 0. Mediana zwrotu 1 i 5 lat:
przyspieszające vs wszystkie; przyspieszające + przychody 5 l. ≥ +50 % vs wszystkie; także średnia; w podziale na sektory (ile sektorów lepiej); starty 2016–2021 (jak autor)
i 2012–2021. Teza: 11 vs 9 % (1 r.), 64 vs 53 % (5 l.); z ≥ +50 %: 12,4 vs 8,9 % i 72,6 vs 53 %; 9 z 11 sektorów. Dodatkowo: pasma przeszłego wzrostu przychodów 5 l. →
wzrost przychodów w następnym roku (teza: liniowo).
F6 ROIC (≈ zysk operacyjny × 0,79 ÷ (kapitał + dług − gotówka)): kwintyle w każdym styczniu 2012–2021; mediana zwrotu 1 / 3 / 5 lat i 10 lat (starty 2012–2016); CAGR zysku netto
10 l. (bez kwintyla najniższego w interpretacji); odsetek z zyskiem w każdym roku przez 10 lat; zmienność zysku (odch. std. rocznego zysku ÷ średni zysk); odsetek z przychodami
rosnącymi w każdym roku przez 10 lat; mediana zmiany liczby akcji w 10 lat. Teza: najwyższe kwintyle najlepiej (+59 pp w 10 lat), wzrost EPS podobny, zysk co rok 74 vs 59 %,
stabilniejsze zyski, 1 na 6 z przychodami rosnącymi co rok, akcje −17 %.
F7 pułapki wartości: (a) cykliczne (spadek przychodów ≥ 10 % w którymś z 5 lat): przychody nadal rosną, ale wzrost zwolnił o ≥ 10 pp r/r vs pozostałe cykliczne — mediana zwrotu
1 rok (teza: kurs spada, zanim spadną przychody); (b) P/B < 1 (kapitał > kapitalizacja) vs reszta — 1 / 5 lat; (c) kurs ≥ 40 % poniżej maks. 12 mies.: P/E w górnej tercyli vs
dolnej (zamiast PEG z prognozą — niedostępnej) — 1 / 3 lata. Teza: (a) gorzej, (b) bez przewagi, (c) drogie po spadku gorzej.
F8 spadki po dobrych wynikach: zdarzenie = pierwsza publikacja raportu kwartalnego w SEC (data złożenia), „dobre wyniki” = przychody kwartału r/r ≥ +15 %; (a) kurs +20 % lub więcej
w 3 mies. przed publikacją vs bez wzrostu — nadwyżka nad SPY 1 i 3 mies. po (teza: dobre wyniki „wycenione wcześniej” → spadek po); (b) dobre wyniki przy rynku w strachu
(SPY ≥ 10 % poniżej maks. 12 mies.) vs spokojnym — nadwyżka 3 i 12 mies. (teza: w strachu kurs najpierw nie reaguje, potem odrabia). Nietestowalne: prognozy spółek (guidance),
wyniki vs oczekiwania analityków, korekty jednorazowe (poza przybliżeniem z etapu 86).
Hipoteza: F5 kierunkowo tak, ale słabiej (etap 58: przyspieszenie ~0 przy innej definicji); F6 wyższy ROIC lepiej (etap 79: ROIC lata niestabilne), stabilność zysków tak;
F7 (a) tak, (b) bez przewagi, (c) słabo; F8 (a) mały efekt na 1 mies., (b) dobre wyniki w strachu lepiej w 12 mies.

Wynik etapu 87 (2026-11-21). Uwaga metodyczna (dotyczy też etapu 86, F4): cechy z raportów liczone są tylko dla spółek bez wykluczonych sektorów, więc „wszystkie sektory”
w F4 etapu 86 to w praktyce ten sam zbiór bez finansów, surowców, energii, użyteczności i nieruchomości (wnioski bez zmian, poprawiona etykieta). Etap 87 — ten zbiór, mediana zwrotu.
F5: przychody przyspieszają (nachylenie 5 rocznych wzrostów > 0) — 1 rok 17,3 % vs nie przyspieszają 15,2 % (wszystkie 14,3 %), 5 lat 75 % vs 66 % (wszystkie 69 %), średnia 100 %;
przyspieszają + przychody 5 l. ≥ +50 % — 15,0 % i 71 % (średnia 115 %) — słabiej niż samo przyspieszenie (autor: 72,6 vs 53 %); sektory: lepiej w 2 z 3 z ≥ 10 obs. (Health Care gorzej).
Przeszły wzrost przychodów → przychody w następnym roku: 3,5 / 2,5 / 7,1 / 8,0 / 17,2 % (rośnie od 25 %). F6 ROIC: zwroty bez wzoru (5 lat 61–67 %, 10 lat K1 228 % vs K5 176 %; połowy:
2012–2016 K1 najlepszy, 2017+ K5 najlepszy); ale stabilność jak u autora: zysk co rok 10 lat K1 39 % vs K4–K5 67–74 %, zmienność zysku 0,86 vs 0,40–0,46, liczba akcji 10 lat
−5 % vs −20 %; przychody rosnące co rok bez wzoru (12–26 %). F7: cykliczne z hamującym wzrostem 18 % vs 11 % (1 rok, n 20) — teza nie potwierdzona; P/B < 1 1 rok 12 % = 12 %,
5 lat 86 % vs 68 % (n 37; 2017+ 4 %) — bez stałej przewagi; kurs −40 % od szczytu i nadal drogo (P/E górna tercyla): 1 rok −7 % vs tanie +8 %, 3 lata −40 % vs +19 % (n 10 / 14) —
kierunek jak u autora, bardzo mało obserwacji. F8: dobre wyniki po wzroście kursu +20 % — 1 mies. po −0,0 pp vs +0,2 pp (średnio +1,1) — „spadek po wycenionych wynikach” nie widać
w danych miesięcznych; dobre wyniki w strachu rynku +1,5 pp w 1 i 3 mies. vs ~0, w 12 mies. jak w spokoju (−4,4 vs −4,2 pp). Hipoteza: F5 tak, słabiej (z warunkiem ≥ 50 % — nie
wzmacnia); F6 zwroty nie, stabilność tak; F7 (a) nie, (b) tak (bez przewagi), (c) kierunek tak; F8 (a) brak efektu, (b) mały efekt krótkoterminowy.

## Etap 88: bootstrap dla spornych tez autora (zapisane 2026-11-21 PRZED uruchomieniem)

Użytkownik: „zrób ten bootstrap dla spornych”. Dane i grupy jak w etapach 86–87 (zbiór bez wykluczonych sektorów, starty w styczniu, mediana zwrotu ceny 5 lat; ROIC także 10 lat).
Statystyka: różnica median (grupa A − grupa B) z puli obserwacji. Bootstrap blokowy po latach startowych: losowanie lat ze zwracaniem (B = 2000), w wylosowanym roku wszystkie
spółki; 95 % przedział (percentyle 2,5–97,5). Porównania sporne: (1) ROIC K5 vs K1 — 5 i 10 lat (autor: +59 pp w 10 lat); (2) FCF > 12 % aktywów: przeszły P1–P4 vs przeszły P1–P3,
odpadły na P4 (autor: +4 pp na tym kroku, 86 vs 82); (3) cykliczne: P/E dolna vs górna tercyla (autor: niskie P/E = pułapka, czyli różnica < 0); (4) wolno rosnące: P/E ≤ 18 vs > 25
(autor: kupuj w okolicach kilkunastu → > 0); (5) ROCE ≥ 30 %: przeszły R1–R4 vs przeszły R1–R3, odpadły na R4 (autor: 91 vs 77 → +14 pp). Kontrolnie (potwierdzone): (6) R2 vs
odpadłe na R2 (autor +16 pp), (7) P1 vs odpadłe na P1 (autor +26 pp), (8) przyspieszające przychody vs nieprzyspieszające (autor: 64 vs 53 vs wszystkie). Werdykt dla każdej tezy:
„zgodne z autorem” (przedział zawiera wartość autora i nie zawiera 0 albo ma jego znak), „nasze dane nie rozstrzygają” (przedział zawiera 0 i wartość autora), „sprzeczne” (przedział
nie zawiera wartości autora i ma znak przeciwny lub 0 poza nim). Hipoteza: większość spornych (1–4) — „nie rozstrzygają” (szerokie przedziały przy 10 startach).

Wynik etapu 88 (2026-11-21), różnica median 5 lat [95 % przedział z bootstrapu po latach]: ROIC K5 − K1 +2 pp [−22; +31] — nie rozstrzyga; 10 lat −52 pp [−96; −2] — sprzeczne
z autorem (+59), ale tylko 5 nakładających się startów 2012–2016; FCF > 12 % aktywów −2 [−20; +13] — nie rozstrzyga (autor +4); cykliczne niskie − wysokie P/E −0 [−51; +39] —
nie rozstrzyga; wolno rosnące P/E ≤ 18 − > 25: −22 [−46; −6] — sprzeczne z autorem; ROCE ≥ 30 %: +25 [−9; +50] — nie rozstrzyga (autor +14 w przedziale); kontrolne: ROA ≥ 10 %
+16 [+10; +25] i OCF ≥ 30 % długu +19 [+4; +34] — zgodne z autorem; przyspieszające przychody +9 [−9; +22] — nie rozstrzyga. Hipoteza (sporne głównie „nie rozstrzygają”) — tak
dla 4 z 6; sprzeczne 2 (ROIC 10 lat — słaba podstawa, wolno rosnące z niskim P/E). Wniosek: przy 10 latach startowych większość różnic rzędu ±10–20 pp mieści się w szumie;
nawet przyspieszenie przychodów (dodane do oceny w etapie 87 na prośbę użytkownika) nie jest statystycznie pewne.

## Etap 89: jak budować pozycję — wpłaty co miesiąc, dokupowanie wg wyceny a stałe kwoty (zapisane 2026-11-22 PRZED uruchomieniem)

Użytkownik: „metoda budowania pozycji w portfelu, sugestie dokupu po PEG, jak robić average costing, żeby nie próbować wyczuć rynku”. Badamy SAM sposób kupowania, przy tym
samym wyborze spółek. Dane i zbiór jak w etapach 80–85 (top 500 USA PIT, bez wykluczonych sektorów, spółki ≥ 5 lat na giełdzie, ceny miesięczne, koszt 0,1 %).
Lista do dokupowania w miesiącu = spółki spełniające Jakość 7/7 (bez kryterium wyceny; J7 z etapu 83, braki = niespełnione). Spółek nie sprzedajemy (raz kupione zostają);
spółka, która wypadła z listy, nie dostaje nowych wpłat. Limit pozycji: wpłata nie trafia do spółki, która ma > 15 % portfela (jeśli wszystkie powyżej — równo).
Inwestor wpłaca 1 jednostkę co miesiąc. Sposoby podziału wpłaty (wszystkie wydają całą wpłatę w miesiącu, chyba że zaznaczono):
- M0 równe kwoty (klasyczne uśrednianie): wpłata po równo na spółki z listy;
- M1 przechył wg PEG (historyczny PEG = P/E ÷ przeszły wzrost EPS, prognoz analityków w danych nie mamy): waga × 2 przy PEG 0–1, × 1 przy 1–2, × 0,5 przy 2–3, × 0 przy > 3 lub braku;
  gdy wszystkie wagi 0 — równo;
- M2 przechył wg spadku: waga × 2, gdy kurs ≥ 15 % poniżej maksimum z 12 mies., inaczej × 1;
- M3 przechył wg P/E względem własnej mediany z 5 lat: × 2 gdy P/E < 0,8 × mediana, × 0,5 gdy > 1,2 ×, inaczej × 1;
- M4 czekanie na okazję (próba wyczucia rynku): kupujemy tylko spółki z listy z PEG 0–1; jeśli żadnej nie ma — gotówka (0 %) czeka i trafia do pierwszej okazji;
- M5 czekanie w SPY: jak M4, ale czekająca gotówka w SPY.
Okresy: cały 2013-01..2026-09 oraz okna 5-letnie startujące w styczniu 2013..2021 (od zera, osobno). Miary: wartość końcowa ÷ suma wpłat, roczna stopa zwrotu ważona
kapitałem (IRR), maxDD wartości portfela, średni koszt zakupu względem średniej ceny (w %, dla M0–M3), bez NVDA (kontrola koncentracji). Drugie pytanie (jednorazowa kwota):
na starcie każdego stycznia 2013..2021 kwota 12 jednostek w spółki z listy (równo) — od razu (L) vs 12 równych miesięcznych transz (D12, czekająca gotówka 0 %); wynik po 5 latach.
Statystyka: różnica (Mk − M0) w IRR okien 5-letnich, bootstrap po latach startowych (B = 2000), 95 % przedział.
Hipotezy: (1) przechyły M1–M3 zmieniają IRR o < 1 pp rocznie względem M0 (przedział zawiera 0); (2) czekanie M4 jest gorsze od M0 (gotówka czeka, a dobre spółki rosną),
M5 bliżej M0; (3) jednorazowo od razu (L) daje więcej niż D12 w ≥ 2/3 startów, D12 ma mniejsze najgorsze wyniki. Reguła dla strony: przechył wg wyceny dodajemy jako sugestię
tylko, jeśli dolna granica przedziału > 0 albo różnica ≥ 0 przy mniejszym maxDD; inaczej strona zaleca stałe kwoty, a PEG służy tylko do wyboru spółek i ostrzeżenia „drogo”.

Wynik etapu 89 (2026-11-22). Lista Jakość 7/7 jest mała na początku (0 spółek w 2013–2014, 1–10 w 2015–2019, 15–24 od 2020), więc okna 2013–2015 są słabo
obsadzone. Cały okres 2013–2026 (IRR wpłat): M0 równe kwoty 20,1 %, M1 PEG 21,9 %, M2 spadek 20,3 %, M3 P/E vs mediana 17,4 %, M4 czekanie 22,5 % (maxDD −44 % vs −33 %),
M5 22,9 % (−45 %); bez NVDA M0 12,5 %, M1 13,8 %, M2 13,0 %. Okna 5 lat (9 startów), różnica IRR vs M0: M1 +0,51 pp [−0,84; +1,92] (5/9), M2 +0,80 [+0,37; +1,30] (9/9),
M3 +0,09 [−0,34; +0,58], M4 +0,02 [−3,19; +3,31] (najgorsze okno −1,4 % vs +4,7 %), M5 +0,54 [−2,62; +3,52]. Kontrolnie (poza protokołem, top 10 % oceny ogólnej, ok. 40 spółek):
M1 +0,11 [−0,28; +0,47], M2 +0,25 [−0,04; +0,58] (5/9), M3 −0,52 [−0,86; −0,26], M4 −2,08 [−5,15; +0,05] (2/9), M5 −1,87. Jednorazowa kwota: od razu lepiej niż 12 transz w 5/7 startów
(najgorszy wynik po 5 latach 1,63× vs 1,52×). Hipotezy: (1) przechyły < 1 pp — tak; M2 jako jedyny ma przedział > 0 na liście z protokołu (na szerszej liście na granicy);
(2) czekanie na okazję — nie lepsze, większe obsunięcia, na szerszej liście −2 pp rocznie — tak; (3) od razu częściej lepiej — tak (5/7, nie 2/3 z 9, bo 2 starty bez listy).
Wniosek dla strony (wg reguły zapisanej przed testem): stałe kwoty co miesiąc w spółki z listy; dodatkowo × 2 dla spółki ≥ 15 % poniżej maksimum z 12 mies. (M2, mały efekt
+0,3–0,8 pp/rok); bez czekania na okazję; PEG tylko do wyboru spółek i ostrzeżenia „drogo” (przechył wg PEG nie przeszedł); limit 15 % na spółkę; wolne środki jednorazowo — od razu.

Dopisek do etapu 89 (2026-11-22, PO teście — reguły użytkownika, nie były zapisane przed uruchomieniem, więc to wynik eksploracyjny): użytkownik: „dokupować, kiedy PEG
między 0–2, im niższy, tym większa waga, ale nie więcej niż 10 % portfela”, potem „włóż w to score i market cap”. M6: waga 2 − PEG przy PEG 0–2, limit 10 %, brak okazji → gotówka
czeka w SPY: 24,1 % (M0 20,1 %), maxDD −39 % (−33 %), bez NVDA 17,5 % (12,5 %); okna 5 lat +1,56 pp [+0,37; +2,73] 6/9; szersza lista +0,55 [−0,32; +1,51]. M7 (strona):
waga (2 − PEG) × ocena ogólna ÷ 6 (0,5–1,5) × (1 + 0,25 log10(kapit. ÷ 100 mld)) (0,5–1,5): 24,4 %, maxDD −40 %, bez NVDA 17,8 %; okna +1,92 pp [+0,61; +3,09] 7/9;
szersza lista +0,62 [−0,13; +1,41] 6/9. Wniosek: na liście Jakość 7/7 reguła użytkownika wypada lepiej niż równe kwoty, ale za cenę większych obsunięć, a na szerszej
liście przewaga jest w granicach szumu; parametry (próg 2, wzór wag) wybrane po obejrzeniu wyników etapu 89 — ryzyko dopasowania.

## Etap 90: kanał odchylenia standardowego (10 lat) — kupno przy −3σ / −4σ, sprzedaż na linii regresji (zapisane 2026-11-22 PRZED uruchomieniem)

Użytkownik: „sprawdź, czy to w ogóle ma sens na danych” (film: spółki > 50 mld USD, kanał regresji liniowej z 2500 dni sesyjnych na wykresie dziennym,
kupno, gdy kurs spadnie poniżej −3σ (spółki z top 10 wg kapitalizacji) albo −4σ (pozostałe); warunki: ≥ 10 lat historii, kanał rosnący, linia −3σ/−4σ > 0;
realizacja zysku przy dotknięciu linii regresji; 5–10 % portfela na spółkę, gotówka, gdy nic nie ma; autor: „od 2016 bije S&P 500 i Nasdaq”, 10 tys. → 99,9 tys. USD).
Dane: dzienne ceny skorygowane (eodhd, `prices_valid`), kapitalizacja miesięczna (cap.pkl, USD, z poprzedniego miesiąca — bez zaglądania w przyszłość),
wszystkie spółki z USA w danych ze spółkami usuniętymi z giełdy (bez listy dzisiejszych zwycięzców). Kanał liczony każdego dnia na ostatnich 2500 dniach:
regresja liniowa kursu względem czasu, σ = odchylenie standardowe reszt, linia = wartość regresji w bieżącym dniu (tak jak rysuje TradingView; dokładny wzór
wskaźnika autora nie jest znany — założenie). Sygnał: pierwsze zamknięcie poniżej linii −kσ (k = 3 dla top 10, k = 4 dla reszty spółek ≥ 50 mld USD), nachylenie > 0,
linia −kσ > 0; kolejny sygnał tej samej spółki dopiero po powrocie kursu do linii regresji. Okres sygnałów 2012-01..2025-10.
Pytania i miary: (A) zdarzenia — zwrot do wyjścia na linii regresji (najdłużej 36 mies.; inaczej sprzedaż po 36 mies. lub na końcu danych), odsetek wyjść z zyskiem
(„trafność”), czas do wyjścia, najgłębszy spadek od zakupu; zwrot 12 i 24 mies. od sygnału i nadwyżka nad SPY; (B) porównanie z kupnem przy spadku ≥ 30 % od
szczytu (ta sama grupa spółek, ta sama reguła wyjścia) i z losowym dniem w tej grupie (zwrot 12/24 mies.); (C) portfel 2013-01..2026-10: 10 % konta na pozycję
(najwyżej 10 pozycji), gotówka 0 %, wyjście na linii regresji — roczna stopa, maxDD, roczne zwroty, porównanie z SPY i QQQ (z dywidendami w cenach skorygowanych);
wariant „po dotknięciu linii regresji zatrzymaj połowę” pominięty (prosta reguła). Analiza fundamentalna z AI z filmu — nietestowalna (pominięta; zaznaczamy).
Hipotezy: (1) trafność wyjść ≥ 70 %, ale średni zwrot 12/24 mies. bliski SPY (nadwyżka w granicach ±3 pp); (2) sygnałów jest mało (kilka–kilkanaście rocznie), więc
portfel większość czasu w gotówce i przegrywa z SPY w stopie rocznej, ma za to mniejsze obsunięcie; (3) kupno przy −30 % od szczytu nie gorsze niż −3σ/−4σ.

Wynik etapu 90 (2026-11-22). 359 spółek kiedykolwiek ≥ 50 mld USD, 314 z ≥ 10 lat cen. Sygnałów 63 w 14 lat (54 spółki; 33 w marcu 2020, 11 w 2022, 7 w 2025;
w latach 2013–2014, 2016–2017 żadnego), top 10 (−3σ) tylko 5. Wyjście na linii regresji w 79 %, z zyskiem 89 %, średnio +33,5 % (mediana +35 %, mediana 205 dni),
najgłębszy spadek po zakupie mediana −12 %, najgorszy wynik −60 %. Zwrot 12 mies. od sygnału +44 %, ale SPY w tym samym czasie prawie tyle samo: nadwyżka +0,7 pp,
lepiej niż SPY w 46 % sygnałów; 24 mies. −1,8 pp (top 10: +7,6 pp i +25 pp, ale 5 zdarzeń). Losowy miesiąc w tej grupie: 12 mies. nad SPY −1,0 pp, lepiej w 43 %.
Spadek ≥ 30 % od szczytu: 12 mies. +19,5 %, nad SPY +4,9 pp, lepiej w 46 % (wyjście na linii regresji nie ma tu sensu — kurs często jest już nad linią, porównujemy
tylko 12/24 mies.). Portfel (10 % na pozycję, gotówka 0 %): 2013–2026 5,4 % rocznie (SPY 14,5 %, QQQ 19,3 %), maxDD −28 % (SPY −34 %), średnio zainwestowane 34 %
konta, 26 % dni bez żadnej pozycji; 2016–2026 6,7 % (SPY 14,8 %); 10 tys. USD od 2016 → 20 tys. (autor: 99,9 tys.; SPY 44,7 tys.). Hipotezy: (1) trafność ≥ 70 % przy
nadwyżce ±3 pp — tak (89 %, +0,7 pp); (2) mało sygnałów, portfel w gotówce przegrywa z SPY, mniejsze obsunięcie — tak; (3) −30 % od szczytu nie gorsze — tak.
Wrażliwość (poza protokołem, r115b): niższe progi (−2σ/−3σ) i kanał na log-cenie — 81–159 sygnałów, trafność 85–89 %, nadwyżka 12 mies. −2,1 … +1,1 pp, portfel
5,9–8,2 % (gotówka 0 %) albo 13,2–14,2 % (gotówka w SPY; SPY 14,5 %). Wniosek: sygnał „często ma rację” (sprzedaż z zyskiem w ~9 na 10 przypadków), ale nie dlatego,
że trafia w spółki lepsze od rynku — kupuje w ogólnych krachach (marzec 2020, 2022), po których rośnie cały rynek; wynik autora nie odtwarza się na regułach z filmu
(różnice: jego decyzje uznaniowe, częściowe trzymanie po linii regresji, analiza z AI, nieznany wzór wskaźnika).

## Etap 91: kanał odchylenia standardowego na wykresie miesięcznym — siatka wariantów (zapisane 2026-11-22 PRZED uruchomieniem)

Użytkownik: „potestuj te odchylenia na miesięcznym wykresie, może coś można zmienić”. Dane i grupa jak w etapie 90 (spółki ≥ 50 mld USD, ceny skorygowane, ze spółkami
usuniętymi). Zamknięcia miesięczne (ostatnia sesja miesiąca); kanał z ostatnich L miesięcy, sygnał i wyjście sprawdzane tylko na zamknięciu miesiąca; wejście po cenie
zamknięcia miesiąca sygnału; wyjście: pierwsze zamknięcie miesiąca ≥ linia regresji, najdłużej 36 mies. Siatka (12 wariantów): L ∈ {60, 120} mies. × skala ∈ {cena,
log-cena} × progi (top 10 / reszta) ∈ {−2σ/−2σ, −2σ/−3σ, −3σ/−4σ}. Warunki jak w filmie: kanał rosnący, (dla skali cena) dolna linia > 0. Portfel: 10 % konta na pozycję,
najwyżej 10, gotówka 0 % albo w SPY; 2013-01..2026-10 oraz połowy 2013–2019 i 2020–2026 (każda od zera). Miary: liczba sygnałów, odsetek z zyskiem, nadwyżka 12 mies.
nad SPY (średnia i odsetek > 0), stopa roczna portfela i maxDD, średnie zaangażowanie. Reguła oceny (wiele wariantów = ryzyko dopasowania): wariant uznajemy za lepszy
od SPY tylko, jeśli z gotówką 0 % bije SPY w obu połowach; jeśli żaden — wniosek „zmiana parametrów nie pomaga”; nadwyżkę 12 mies. uznajemy, gdy jest > 0 w obu połowach.
Hipotezy: (1) żaden wariant z gotówką 0 % nie bije SPY w obu połowach; (2) z gotówką w SPY warianty w granicach SPY ±2 pp rocznie; (3) trafność (z zyskiem) 80–90 %
we wszystkich wariantach.

Wynik etapu 91 (2026-11-22). SPY 2013–2026 14,3 % rocznie (2013–2019 13,8 %, 2020–2026 14,9 %), QQQ 19,4 %. Z gotówką 0 % żaden z 12 wariantów nie bije SPY
w obu połowach (najlepszy: 120 mies., log-cena, −2σ/−2σ — 12,2 % rocznie, maxDD −18 % vs SPY −34 %; 2013–2019 9,2 % < 13,8 %, 2020–2026 21,1 % > 14,9 %; 208 sygnałów,
zaangażowanie 74 %). Z gotówką w SPY: 11,0–16,1 % (6 wariantów ponad SPY, najwięcej 120 mies. log −3σ/−4σ 16,1 % i log −2σ 15,0–15,1 %). Trafność 73–85 %. Nadwyżka 12 mies.
nad SPY > 0 w obu połowach tylko w 3 wariantach: 120 mies. cena −2σ/−3σ (+3,3 / +2,7 pp; 82 sygnały), 120 mies. log −2σ/−2σ (+0,8 / +2,4 pp; 208), 120 mies. log −3σ/−4σ
(+31 / +0,7 pp; 33 — pierwsza połowa z kilku zdarzeń); kanał 60 mies. — gorzej (prawie wszystkie ujemne). Hipotezy: (1) żaden wariant nie bije SPY w obu połowach
z gotówką 0 % — tak; (2) z gotówką w SPY w granicach ±2 pp — częściowo (kanał 60 mies. 11–12 %, czyli −2 … −3 pp); (3) trafność 80–90 % — prawie (73–85 %).
Wniosek: 10-letni kanał (120 mies.) działa lepiej niż 5-letni; na log-cenie z progiem −2σ sygnałów jest dużo (ok. 15 rocznie), portfel jest w ok. 3/4 zainwestowany
i ma o połowę mniejsze obsunięcie niż SPY (−18 % vs −34 %), ale w 2013–2019 przegrał z SPY o 4,6 pp rocznie; przewaga tylko w latach 2020–2026. 12 wariantów =
duże ryzyko dopasowania; żadna zmiana parametrów nie spełnia reguły zapisanej przed testem.

## Etap 92: test sygnałów Lyncha z karty spółki (zapisane 2026-11-22 PRZED uruchomieniem)

Użytkownik: „to są reguły Lyncha, czemu dodałeś to bez backtestu?” — słusznie: lista kontrolna Lyncha (karta spółki, sekcja „Peter Lynch”) trafiła na stronę
bez testu. Sprawdzamy każdy sygnał ostrzegawczy (⚠), który da się odtworzyć historycznie. Dane i zbiór jak w etapach 86–88: top 500 USA PIT bez wykluczonych sektorów,
starty w styczniu 2012–2023 (12 mies.) i 2012–2023 do 2023-09 (36 mies.), cechy z raportów dostępnych na dany dzień. Typ (przybliżenie strony bez prognozy EPS, której
historycznie nie mamy): cykliczna — najgorszy rok przychodów w 5 lat ≤ −10 %; szybko rosnąca — przychody 5 lat ≥ 20 % rocznie; stabilnie rosnąca — 8–20 %; wolno — < 8 %
(trzy ostatnie tylko spoza cyklicznych). Sygnały (jak na stronie): szybko rosnąca — dojrzewanie (przychody 1 rok < 0,6 × średnia 5 lat), hamowanie sprzedaży
kwartalnej 2 kwartały z rzędu (zmiana wzrostu r/r < 0 teraz i 3 mies. wcześniej), PEG ≥ 2 (historyczny), zapasy r/r > sprzedaż r/r + 10 pp; stabilnie rosnąca —
P/E > 1,3 × mediana własnego P/E z 60 mies., przychody 1 rok < średnia 5 lat − 5 pp, fundamenty słabną 2 lata (⬇); wolno rosnąca — ⬇; cykliczna — zapasy (jw.),
rampa capex, sprzedaż kwartalna r/r < 0, „pułapka” (zysk +50 % r/r i P/E poniżej własnej mediany). Nietestowane (brak historii): dług rosnący 5 kwartałów, cięcie
i pokrycie dywidendy, zmiany w zarządzie, ukryte aktywa, wychodzące z kłopotów, wskaźnik Lyncha z prognozą. Miara: zwrot ceny 12 i 36 mies. minus mediana zbioru
w tym samym starcie; różnica median (⚠ − ✓) w danym typie, bootstrap blokowy po latach startowych (B = 2000), 95 % przedział. Reguła dla strony: sygnał zostaje jako
ostrzeżenie, jeśli różnica dla 36 mies. jest ujemna, a górna granica przedziału < 0 (albo tak samo dla 12 mies. przy 36 mies. ≤ 0); w przeciwnym razie na stronie
oznaczamy go „niepotwierdzony w teście” (szary, nie ⚠). Hipoteza: większość sygnałów nie rozstrzyga (szerokie przedziały), potwierdzą się ⬇ (etap 77) i ewentualnie
P/E wysoko ponad własną normą u stabilnych.

Wynik etapu 92 (2026-11-22). Różnica median nadwyżki (⚠ − ✓), 36 mies. [95 % przedział]: szybko rosnące — dojrzewanie +4,5 [−19,8; +33,0], hamowanie sprzedaży
kwartalnej −8,9 [−31,2; +10,1], PEG ≥ 2 +8,1 [−26,0; +64,2], zapasy +22,5 [−33,4; +68,1]; stabilnie rosnące — P/E > 1,3 × własna mediana +6,9 [−24,6; +22,9],
wzrost hamuje +2,1 [−15,6; +20,8], ⬇ −0,9 [−34,3; +31,7]; wolno rosnące ⬇ −10,9 [−21,3; −1,9] (12 mies. +0,3) — jedyny potwierdzony; cykliczne — zapasy +11,1
[−12,3; +28,3], rampa capex (4 przypadki), sprzedaż kwartalna < 0 −11,4 [−31,9; +5,6], „pułapka” +0,8 [−12,9; +21,4]. Łącznie (co najmniej jeden sygnał vs żaden):
szybko +3,3, stabilne +0,1, cykliczne −3,6 pp (wszystkie przedziały obejmują 0). Hipoteza (większość nie rozstrzyga, potwierdzi się ⬇) — tak, ale ⬇ tylko u wolno
rosnących; P/E ponad własną normą u stabilnych — nie. Strona: ⚠ tylko dla potwierdzonego sygnału, pozostałe szare ○ „niepotwierdzony w teście”, sygnały bez historii
— „nietestowany”.

## Etap 93: pozostałe reguły Lyncha z „One Up on Wall Street” (zapisane 2026-11-22 PRZED uruchomieniem)

Użytkownik: „nie masz wszystkich reguł Petera Lyncha z jego książki”. Spis reguł (rozdz. 7–10, 13, 15, 17) i to, co da się odtworzyć historycznie (dane, zbiór, starty,
miara i bootstrap jak w etapie 92; porównanie grupa A vs grupa B, różnica median nadwyżki nad medianą zbioru, 12 i 36 mies.):
L1 gotówka netto ≥ 10 % kapitalizacji vs dług netto (gotówka netto < 0) — „poduszka gotówkowa”, rozdz. 13; L2 dług / kapitał ≤ 0,33 vs > 1 — „normalnie 75 % kapitału,
25 % długu”; L3 wskaźnik Lyncha z dywidendą (wzrost zysku 5 lat rocznie % + stopa dywidendy %) ÷ P/E ≥ 2 vs < 1 — historyczny wzrost zamiast prognozy; L4 szybko
rosnące: wzrost zysku 20–25 % rocznie (5 lat) vs > 50 % („za gorące”); L5 „najgorętsza spółka”: zwrot 12 mies. i P/E w górnych 10 % zbioru vs reszta; L6 P/E poniżej
własnej mediany z 5 lat vs > 1,3 × (wszystkie typy; rozdz. 10); L7 stabilnie rosnące: marża netto w górnej vs dolnej tercyli; L8 wolno rosnące płacące dywidendę:
dywidenda (suma wypłat) wyższa niż rok wcześniej w każdym z 5 lat vs nie; L9 skup akcji (liczba akcji 3 lata ≤ −2 %) vs rozwadnianie (> +5 %) — „idealna spółka” cecha 13;
L10 P/FCF ≤ 15 vs > 30 (rozdz. 13: przepływy). Nietestowalne (brak danych historycznych lub reguła jakościowa): udział produktu w sprzedaży, nudna nazwa / branża,
wydzielenie, nisza, odbiorcy > 25 % sprzedaży, plotki, zakupy insiderów, udział instytucji i liczba analityków, zobowiązania emerytalne, ukryte aktywa (nieruchomości,
patenty, straty podatkowe), struktura długu (bankowy vs obligacje), przejęcia („diworsyfikacja”), okładki gazet, „następny IBM”.
Reguła dla strony jak w etapie 92: potwierdzony, jeśli różnica 36 mies. ma kierunek Lyncha i przedział go wyklucza 0 (albo 12 mies. przy tym samym znaku 36 mies.).
Hipoteza: potwierdzą się co najwyżej 2–3 reguły (najpewniej L9 skup akcji i L2 niski dług), reszta nie rozstrzyga.

Wynik etapu 93 (2026-11-22). A − B, 36 mies. [95 % przedział]: L1 gotówka netto +5,8 [−4,5; +15,6]; L2 mały dług −0,5 [−6,0; +7,2]; L3 wskaźnik z dywidendą −12,7
[−20,4; +3,8] (raczej wbrew Lynchowi); L4 za mało spółek (7 vs 30); L5 „najgorętsze” −8,1 [−58; +31] (najgorętsze nie gorsze); L6 P/E poniżej własnej normy −6,7
[−18,1; +6,1]; L7 stabilnie rosnące z wysoką marżą netto +28,0 [+7,1; +53,3] — potwierdzona; L8 wolno rosnące z dywidendą rosnącą 5 lat +10,8 [+2,1; +20,9]
(12 mies. +3,6) — potwierdzona; L9 skup akcji vs rozwadnianie −12,1 [−17,7; −8,8] — SPRZECZNA z Lynchem (rozwadniające spółki, głównie technologiczne z wynagrodzeniami
w akcjach, wypadały lepiej w 2012–2026; uwaga: w ocenie „Siła” liczba akcji 3 lata liczy się „mniej = lepiej” na podstawie etapu 76 — inna miara, IC całego zbioru);
L10 P/FCF ≤ 15 −3,5 [−14,9; +6,9]. Hipoteza (2–3 potwierdzone, w tym skup i mały dług) — liczba tak (2), ale potwierdziły się marża u stabilnych i rosnąca dywidenda
u wolno rosnących, a skup wyszedł odwrotnie. Strona: dwie nowe pozycje listy kontrolnej (potwierdzone), reszta opisana w metodzie jako niepotwierdzona / nietestowana.

## Etap 94: „nie trzymaj stabilnie rosnącej po podwojeniu” i podział portfela wg typów (zapisane 2026-11-22 PRZED uruchomieniem)

Użytkownik przysłał streszczenie Lyncha: kategoryzuj najpierw wg wielkości, potem „historii”; nie trzymaj stabilnie rosnącej po 2× licząc na 10×; podział portfela
inwestora indywidualnego (10 spółek): stabilnie rosnące 20 %, szybko rosnące 40 %, wychodzące z kłopotów 40 %, wolno rosnące i ukryte aktywa 0. Test (dane, zbiór,
starty, miara i bootstrap jak w etapach 92–93): stabilnie rosnące (typ jak w etapie 92), których kurs wzrósł ≥ 100 % w 3 lata, vs stabilnie rosnące z wzrostem < 100 %
(oraz vs < 50 %); kierunek Lyncha: po podwojeniu gorzej (różnica < 0). Podział portfela: wyniki typów są już w etapie 86 (mediana 5 lat: stabilnie +83 %, cykliczne +78 %,
wolno rosnące +63 %, wychodzące z kłopotów +58 %, szybko rosnące +56 %, wszystkie +69 %) — nie liczymy ponownie; na stronie Portfel pokażemy tylko informacyjnie skład
portfela użytkownika wg typów obok podziału Lyncha i wyników etapu 86 (bez zmian w regułach dokupu). Hipoteza: po podwojeniu nie gorzej (różnica w granicach szumu).

Wynik etapu 94 (2026-11-22). Stabilnie rosnące po wzroście kursu ≥ 100 % w 3 lata vs < 100 %: 12 mies. +1,4 pp [−5,9; +10,9], 36 mies. +8,7 [−15,5; +29,9]
(vs < 50 %: +1,8 / +9,9). Hipoteza (nie gorzej) — tak; reguła Lyncha „sprzedaj stabilnie rosnącą po 2×” niepotwierdzona (raczej odwrotnie). Strona Portfel:
informacyjna tabela składu wg typów (udział użytkownika, podział Lyncha 20/40/40, mediana 5 lat z etapu 86), bez zmian w regułach dokupu.

## Etap 95: „Prosty wybór” — licznik potwierdzonych cech dobrej spółki (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik: „prosty algorytm oceniający, co zwiększa prawdopodobieństwo dobrej spółki, bo mamy ich za dużo do decyzji”. Licznik 0–6 punktów z cech, które
wcześniejsze etapy potwierdziły (bez nowych progów): P1 Jakość 7/7 (etap 83), P2 ocena Siła finansowa ≥ 7 (etap 76: najsilniejsza grupa), P3 przychody > 10 %
w ≥ 3 z 5 lat (etap 58), P4 ROA ≥ 10 % (etap 88), P5 przepływy operacyjne ≥ 30 % długu (etap 88), P6 brak ⬇ — przychody i zysk nie spadają 2 lata z rzędu (etap 77).
Wycena (PEG) celowo poza licznikiem — o cenie decyduje reguła dokupu użytkownika. Dane i zbiór jak w etapach 92–94 (top 500 USA PIT bez wykluczonych sektorów,
starty w styczniu 2012–2023), brak danych = punkt niezaliczony. Miary dla grup 0–2 / 3–4 / 5–6 punktów: mediana nadwyżki zwrotu 12 i 36 mies. nad medianą zbioru,
odsetek spółek lepszych od mediany („prawdopodobieństwo”), odsetek ze stratą po 36 mies.; różnica 5–6 vs 0–2 z bootstrapem po latach (B = 2000), połowy 2012–2017
i 2018–2023. Uwaga: wszystkie cechy wybrano na tych samych danych — wynik będzie optymistyczny (ryzyko dopasowania). Reguła dla strony: pokazujemy licznik,
jeśli 5–6 pkt ma wyższą medianę 36 mies. niż 0–2 pkt z przedziałem > 0 i odsetek lepszych od mediany > 50 % w obu połowach.
Hipoteza: 5–6 pkt — ok. 60 % spółek lepszych od mediany w 3 lata (vs ok. 45 % dla 0–2), różnica kilka–kilkanaście pp.

Wynik etapu 95 (2026-11-23). 36 mies.: 5–6 pkt — 81 obserwacji, mediana nadwyżki +17,3 pp, lepsze od mediany 63 %, ze stratą 17 % (wszystkie: 50 % / 23 %); 3–4 pkt
+1,6 pp / 51 %; 0–2 pkt −0,5 pp / 49 %. Połowy: 2012–2017 5–6 pkt tylko 14 obserwacji, −21,3 pp, 29 % lepszych (gorzej); 2018–2023 67 obserwacji, +24,0 pp, 70 %.
5–6 vs 0–2: 36 mies. +17,8 pp [−1,1; +40,0], 12 mies. +9,0 [−11,3; +24,4]. Pojedynczo (36 mies.): Siła ≥ 7 +16,2 [+2,5; +26,8] — jedyna z przedziałem > 0; Jakość 7/7
+13,5 [−2,1; +32,2]; przychody > 10 % w 3/5 lat +6,6 [−0,4; +12,1]; ROA ≥ 10 % +3,7; OCF/dług +0,6; brak ⬇ +3,6. Reguła dla strony NIE spełniona (przedział obejmuje 0,
w 2012–2017 grupa 5–6 pkt gorsza). Hipoteza (ok. 60 % vs 45 %) — liczbowo tak w całości (63 % vs 49 %), ale wynik niestabilny w czasie i oparty na małej grupie.

## Etap 96: dywidenda 5 lat z rzędu a jakość; PEGY vs PEG (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik: „sprawdź, co daje 5 lat wypłacanej dywidendy, czy do parametrów jakości coś daje; czy PEGY jest lepszy czy gorszy niż PEG”. Dane, zbiór, starty, miara
(nadwyżka nad medianą zbioru 12 / 36 mies.) i bootstrap po latach jak w etapach 92–95. (A) D5 = dywidenda (suma wypłat z przepływów, SEC) wypłacona w każdym z 5 ostatnich
lat obrotowych. Porównania: D5 vs spółki bez dywidendy w ostatnim roku — wszystkie spółki; w Jakość 7/7; w Siła ≥ 7; w Jakość 7/7 lub Siła ≥ 7; dodatkowo odsetek ze stratą
po 36 mies. i najgorszy decyl (miara stabilności — użytkownik woli stabilność). (B) PEG = P/E ÷ (100 × CAGR zysku 5 lat), PEGY = P/E ÷ (100 × CAGR zysku 5 lat + 100 ×
stopa dywidendy) — oba z tego samego przeszłego wzrostu (prognoz historycznych nie mamy); spółki z P/E > 0 i wzrostem > 0. Dla każdego: korelacja rang ze zwrotem
(średnia z startów, znak ujemny = niższy wskaźnik → lepiej) oraz dolna tercyla − górna tercyla (36 mies.) z bootstrapem; także różnica PEGY − PEG w tercylach.
Hipotezy: (A) D5 zmniejsza odsetek strat i dolny ogon, ale nie podnosi mediany; w grupach jakości różnica w granicach szumu; (B) PEGY ≈ PEG (różnica rzędu 1–2 pp,
w granicach szumu), bo stopy dywidendy w tym zbiorze są małe względem wzrostu.

Wynik etapu 96 (2026-11-23). (A) D5 − bez dywidendy, 36 mies.: wszystkie +5,8 pp [+0,9; +13,1]; Jakość 7/7 +15,5 [−0,6; +43,1]; Siła ≥ 7 +6,3 [−10,1; +27,8];
Jakość lub Siła +7,9 [−3,9; +21,8]. Stabilność (36 mies.): strata — wszystkie 20 % vs 27 %, Jakość 7/7 13 % vs 27 %, Siła ≥ 7 7 % vs 20 %, Jakość lub Siła 10 % vs 23 %;
najgorsze 10 % nadwyżki: −54 vs −70 pp, −26 vs −52, −15 vs −50, −25 vs −52. Hipoteza (A) — tak: dywidenda przez 5 lat wyraźnie zmniejsza ryzyko straty i dolny ogon
(w grupach jakości o połowę), mediana tylko lekko wyżej (we wszystkich spółkach +5,8 pp, przedział > 0; w grupach jakości w granicach szumu). (B) PEG i PEGY z przeszłego
wzrostu: korelacja rang z 36 mies. +0,077 i +0,084 (dodatnia = niski wskaźnik → GORZEJ), tania minus droga tercyla −10,3 [−18,0; −1,7] i −9,3 [−16,8; +2,1] pp; tanie
tercyle pokrywają się w 59 %; tanie tylko wg PEGY vs tylko wg PEG +6,2 [−26,7; +21,2] (n 18/21). Hipoteza (B) — tak: PEGY ≈ PEG; oba liczone z przeszłego wzrostu
zysku nie wskazują lepszych spółek (raczej odwrotnie). PEG na stronie liczony z prognozy analityków — niesprawdzalny (brak historii prognoz).

## Etap 97: P/FCF wśród spółek z długiem / kapitałem < 1 — warianty progów (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik: „sprawdź, jaki wpływ ma P/FCF na akcje z debt/equity below 1, przetestuj różne warianty P/FCF”. Dane, zbiór (top 500 USA PIT bez wykluczonych sektorów),
starty w styczniu 2012–2023, miara (nadwyżka nad medianą zbioru 12 / 36 mies.), bootstrap po latach jak w etapach 92–96. Grupa bazowa: D/E 0–1 (jak w Jakość 7/7).
P/FCF = kapitalizacja ÷ FCF 12 mies. (FCF ≤ 0 osobno). Warianty: (1) progi P/FCF ≤ 10 / ≤ 15 / ≤ 20 / ≤ 25 / ≤ 30 vs reszta grupy z FCF > 0; (2) kwintyle P/FCF;
(3) FCF ≤ 0 vs FCF > 0; (4) to samo wewnątrz D/E < 1 i Siła ≥ 7. Miary: mediana nadwyżki, odsetek lepszych od mediany, odsetek ze stratą po 36 mies., połowy
2012–2017 / 2018–2023. Etap 93 (wszystkie spółki): P/FCF ≤ 15 vs > 30 −3,5 pp [−14,9; +6,9]. Hipoteza: tanie P/FCF nie daje wyższej mediany (raczej najdroższy
kwintyl też nie gorszy), ale FCF ≤ 0 wyraźnie gorzej; najtańszy kwintyl może mieć mniejsze straty. Reguła: wariant „działa”, jeśli przedział 36 mies. wyklucza 0 i znak
jest taki sam w obu połowach.

Wynik etapu 97 (2026-11-23). D/E < 1 (wszystkie z FCF > 0): progi P/FCF ≤ 10 / 15 / 20 / 25 / 30 vs wyżej — 36 mies. −4,5 / −4,4 / −0,7 / −0,8 / −0,1 pp, wszystkie przedziały
obejmują 0, znaki różne w połowach; kwintyle: K1 (mediana P/FCF 11) −3,3 pp, K2–K4 (18–32) ok. 0, K5 (59) −5,8 pp; strata po 36 mies. K1 25 %, K2 18 %, K3 20 %, K4 24 %,
K5 28 %; K1 − K5 +2,4 [−11,2; +16,5]. FCF ≤ 0: −9,0 pp, strata 35 % (vs FCF > 0: 12 mies. +8,2 [+1,6; +18,9]). D/E < 1 i Siła ≥ 7: TANIE P/FCF GORZEJ — ≤ 15 vs > 15
−34,0 pp [−47,7; −15,7] (obie połowy ujemne: −19,6 / −31,8; n 33 / 91), ≤ 20 vs > 20 −19,1 [−32,9; −7,8] (−9,9 / −12,9), ≤ 30 −18,5 [−32,4; −3,8]; lepsze od mediany: tanie 39–57 %
vs drogie 69–72 %. Hipoteza — tak w części (tanie P/FCF nie pomaga, FCF ≤ 0 gorzej), ale najmniejsze straty ma środek (P/FCF ok. 15–35), a wśród silnych spółek niskie
P/FCF to sygnał ostrzegawczy (najpewniej szczyt cyklu / jednorazowo wysoki FCF), nie okazja. Małe grupy — wynik do potwierdzenia.

## Etap 98: spółki z ujemnym kapitałem własnym (bez ROE) — czy skup akcji albo ROA / ROCE coś mówią (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik: „jak nie ma ROE, to sprawdzaj skup akcji, bo odkup zawsze ruszy cenę do góry?”. Dane, zbiór, starty, miara i bootstrap jak w etapach 92–97. Grupa: kapitał
własny < 0 (wartość księgowa / kapitalizacja < 0). Porównania wewnątrz grupy: (1) skup netto 12 mies. > 2 % kapitalizacji vs reszta; (2) liczba akcji 3 lata ≤ −2 %
vs reszta; (3) ROA ≥ 10 % vs < 10 %; (4) ROCE ≥ 15 % vs < 15 %; (5) cała grupa vs wszystkie spółki (czy ujemny kapitał sam w sobie szkodzi). Miary: mediana nadwyżki
12 / 36 mies., odsetek lepszych od mediany, strata po 36 mies. Hipoteza: grupa mała (kilkadziesiąt spółek rocznie), więc przedziały szerokie; skup nie daje pewnej przewagi
(etap 93: skup wbrew Lynchowi), ROA / ROCE też w granicach szumu; ujemny kapitał sam w sobie nie szkodzi (to często dojrzałe firmy ze skupem).

Wynik etapu 98 (2026-11-23). Spółek z ujemnym kapitałem w zbiorze: 7–31 rocznie (rośnie z czasem). Ujemny vs dodatni kapitał, 36 mies.: +10,7 pp [+4,5; +20,6], lepsze
od mediany 61 % vs 49 %, strata 15 % vs 23 % (12 mies. +3,9 [−0,0; +11,1]). Wewnątrz ujemnego kapitału: skup netto > 2 % +4,0 [−16,6; +27,4] (62 vs 56 % lepszych),
akcje 3 lata ≤ −2 % +9,3 [−33,5; +32,2] — w granicach szumu; ROA ≥ 10 % −22,3 [−46,4; −15,4] (54 vs 72 %), ROCE ≥ 15 % −15,0 [−42,8; +6,7]. Hipoteza: skup nie daje pewnej
przewagi — tak; ROA / ROCE w granicach szumu — nie (wyższe ROA raczej gorzej; mała grupa, ok. 75 vs 75 obserwacji); ujemny kapitał nie szkodzi — tak, a nawet lepiej
(to głównie dojrzałe, rentowne firmy oddające gotówkę akcjonariuszom). Wniosek: brak ROE przy ujemnym kapitale nie jest sygnałem ostrzegawczym; skupu nie dodajemy jako
zamiennika ROE.

## Etap 99: propozycja portfela do 10 spółek wg typów Lyncha — 6 stabilnie / 2 szybko / 1 wolno rosnąca (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik: „zrób sugestie budowania portfela max do 10 spółek z różnych typów akcji Lyncha” (jego cel: 6 stabilnie, 2 szybko, 1 wolno rosnąca). Reguła doboru tylko
z cech potwierdzonych wcześniej (bez nowych progów): wszędzie bez ⬇ (etapy 77, 92) i FCF > 0 (etap 97); stabilnie rosnące — Siła ≥ 7 lub Jakość 7/7 (etapy 83, 95),
kolejność wg marży netto (etap 93), 6 spółek; szybko rosnące — Siła ≥ 7 lub Jakość 7/7, kolejność wg oceny Siła, 2 spółki; wolno rosnące — dywidenda rośnie 5 lat
(etap 93), kolejność wg Siła, 1 spółka. Typy jak w etapie 92 (przybliżenie bez prognoz). Test: co roku w styczniu 2012–2023 wybór, równe wagi, trzymanie 12 mies.
(i osobno 36 mies.), bez kosztów; porównanie ze średnią i medianą zbioru (równe wagi wszystkich spółek) w tym samym okresie. Miary: średni roczny zwrot portfela vs zbioru,
lata lepsze od zbioru (z 12), najgorszy rok, odsetek spółek portfela ze stratą; połowy 2012–2017 / 2018–2023; bootstrap po latach dla różnicy średnich. Hipoteza: portfel
lepszy od zbioru o kilka pp rocznie, w większości lat, z mniejszym odsetkiem strat; wynik niepewny (9 spółek, 12 startów). Reguła dla strony: propozycje pokazujemy
(jako podpowiedź, użytkownik wybiera), jeśli portfel nie jest gorszy od zbioru w obu połowach; w przeciwnym razie — nie.

**Wynik etapu 99** (`r124_etap99.py`, `wyniki/r124_etap99.md`): 12 mies., 10 startów 2012–2023: portfel +18,0 % vs zbiór +11,8 % (+6,2 pp [−0,7; +13,6]), lepiej w 6/10 lat,
spółek ze stratą 24 vs 34 %; połowy: 2012–2017 −3,1 pp (1/4, średnio 4,8 spółki — w 2014 r. tylko 1, w 2015 r. 2), 2018–2023 +12,5 pp (5/6). 36 mies.: +76,1 vs +44,2 %
(+32,0 pp [+6,6; +67,3]), 2012–2017 +8,0 pp, 2018–2023 +47,9 pp, strata 14 vs 24 %. **Reguła z protokołu NIE spełniona** (12 mies. w pierwszej połowie gorzej niż zbiór),
przedział dla 12 mies. obejmuje 0 → propozycji nie dodajemy na stronę. Na plus (nie zmienia decyzji): mniej spółek ze stratą w obu horyzontach i lepszy wynik 36 mies.
w obu połowach; w latach 2012–2017 reguła wybierała za mało spółek, żeby ocenić.

## Etap 100: ta sama propozycja przy celu 6 / 2 / 2 (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik zmienił cel na 6 stabilnie / 2 szybko / 2 wolno rosnące. Reguła doboru i test bez zmian względem etapu 99 (tylko 2 zamiast 1 wolno rosnącej, kolejność wg Siła).
Ta sama reguła dla strony: pokazujemy, jeśli portfel nie jest gorszy od zbioru w obu połowach (12 mies.). Spodziewamy się wyniku bardzo podobnego do etapu 99 (1 spółka różnicy).

**Wynik etapu 100** (`r125_etap100.py`, `wyniki/r125_etap100.md`): 12 mies. +5,5 pp [−0,4; +11,5] (6/10 lat), 2012–2017 −2,7 pp (1/4, ~5,5 spółki), 2018–2023 +11,0 pp;
36 mies. +30,2 pp [+8,1; +58,6], obie połowy dodatnie; spółek ze stratą 24 vs 34 % (12 m), 16 vs 24 % (36 m). Jak w etapie 99 — **reguła niespełniona** (pierwsza połowa
12 mies. gorsza), propozycji nie dodajemy. Cel 6 / 2 / 2 w tabeli portfela ustawiony (decyzja użytkownika, nie z testu).

## Etap 101: faza spółki (cykl życia 1–5) a zwrot (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik (zrzuty z innego serwisu, model 5 faz: start, hiperwzrost, dźwignia operacyjna, zwrot kapitału, schyłek): „wykres fazy … mówi czy mamy szanse na zarobek”.
Faza z trzech pytań, nasze reguły (bez dopasowania progów): **5 Schyłek** — przychody 3 lata CAGR < 0; inaczej, gdy marża operacyjna TTM ≤ 0: **1 Start** (zysk netto TTM
nie lepszy niż rok wcześniej) albo **2 Hiperwzrost** (strata się zmniejsza); gdy marża operacyjna > 0: **4 Zwrot kapitału** (dywidenda wypłacona w ostatnim roku obrotowym
lub skup netto > 0), w przeciwnym razie **3 Dźwignia operacyjna**. Zbiór, starty i miary jak w etapach 92–98 (top 500 USA PIT bez wykluczonych sektorów, styczeń 2012–2023;
nadwyżka nad medianą zbioru 12 / 36 mies., odsetek lepszych od mediany, odsetek ze stratą, połowy 2012–17 / 2018–23, bootstrap po latach). Porównania: każda faza vs
pozostałe; fazy 3–4 vs 1, 2, 5. Hipoteza z filmu: fazy 3–4 lepsze, 5 gorsza. Reguła dla strony: fazę pokazujemy zawsze jako opis faktów (trzy pytania), a obok wynik
testu; twierdzenie „faza X daje większą szansę” oznaczamy jako potwierdzone tylko, gdy różnica 36 mies. ma przedział bez zera i ten sam znak w obu połowach.

**Wynik etapu 101** (`r126_etap101.py`, `wyniki/r126_etap101.md`): żadna faza nie różni się od pozostałych istotnie (wszystkie przedziały 36 mies. obejmują 0, znaki zmieniają się
między połowami). 3–4 vs 1, 2, 5: 36 mies. −1,5 pp [−6,5; +3,0]. Schyłek (przychody 3 lata w dół) NIE gorszy: +2,4 pp [−3,5; +10,2], strata 19 % (najniższa). Start: więcej
spółek ze stratą (40 % / 12 m, 46 % / 36 m vs 30 / 23 %), ale mediana bez pewności (n = 68). W top 500 ~60 % spółek jest w fazie 4. **Twierdzenie „faza mówi o szansie na
zarobek” niepotwierdzone** → na stronie faza tylko jako opis faktów z dopiskiem o wyniku testu.

## Etap 102: fazy rynkowe Weinsteina (kurs vs średnia 30-tygodniowa) a zwrot (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik: „może możemy lepiej określić te fazy? … dużo traderów o tym mówi”. Traderzy mówią o fazach kursu (Stan Weinstein, „Secrets for Profiting in Bull and Bear
Markets”, 1988; podobnie Wyckoff): 1 Baza, 2 Wzrost (kupuj), 3 Szczyt, 4 Spadek (unikaj). Reguła (miesięczne zamknięcia z badania jako przybliżenie tygodniowych:
średnia 7 mies. ≈ 30 tyg.): nachylenie = średnia teraz ÷ średnia miesiąc wcześniej − 1; płaska, gdy |nachylenie| < 1 %. Rosnąca: kurs ≥ średniej → 2, poniżej → 3.
Malejąca: kurs < średniej → 4, powyżej → 1. Płaska: średnia wyższa niż 6 mies. wcześniej → 3, inaczej → 1. Zbiór, starty (styczeń 2012–2023) i miary jak w etapie 101.
Porównania: A) faza 2 vs 4 (wszystkie); B) każda faza vs pozostałe; C) wśród spółek jakościowych (Jakość 7/7 lub Siła ≥ 7) faza 4 vs pozostałe i faza 2 vs pozostałe;
D) faza spółki z etapu 101 (4 Zwrot kapitału) × faza kursu 2. Hipoteza Weinsteina: 2 lepsza, 4 gorsza (głównie 12 mies.; z literatury o momentum możliwe odwrócenie
w 36 mies.). Reguła dla strony: twierdzenie oznaczamy jako potwierdzone, gdy różnica 12 mies. (horyzont traderów) ma przedział bez zera i ten sam znak w obu połowach;
fazę kursu pokazujemy na karcie jako opis (z wynikiem testu), a do kryteriów / zasad dokupu NIE dodajemy bez potwierdzenia.

**Wynik etapu 102** (`r127_etap102.py`, `wyniki/r127_etap102.md`): faza 4 Spadek gorsza od pozostałych w obu połowach: 12 mies. −4,3 pp [−12,7; +2,3] (strata 39 vs 29 %),
36 mies. −8,2 pp [−15,1; −0,6]; 2 Wzrost vs 4 Spadek: +4,5 pp [−1,7; +13,2] / 12 m, +8,6 [−0,3; +16,6] / 36 m. Faza 2 vs pozostałe ~+2 pp (szum), 3 Szczyt nie gorsza
(+3,8 pp / 36 m), 1 Baza lekko gorsza (−4,0 / 36 m, przedział do 0). Jakość: za mało spółek w fazie 4 (n = 34), wynik niepewny. D (faza spółki 4 × kurs 2) — brak różnicy.
Według reguły (12 mies., przedział bez zera) **niepotwierdzone**; kierunek zgodny z Weinsteinem dla fazy 4 i istotny na 36 mies. → na karcie faza kursu jako opis z wynikiem
testu (faza 4: więcej spółek ze stratą), bez zmian w kryteriach i zasadach dokupu.

## Etap 103: cykl życia spółki wg Lyncha (zapisane 2026-11-23 PRZED uruchomieniem)

Użytkownik: „nie o to mi chodziło, to jest analiza techniczna … chcę analizę Petera Lyncha cykli spółki” (faza kursu z etapu 102 zdjęta z karty). Lynch („One Up on
Wall Street”, rozdz. o szybko rosnących): spółka przechodzi fazę startu (dopracowanie modelu, największe ryzyko), szybkiej ekspansji (wchodzi na nowe rynki — tu się
najwięcej zarabia), dojrzewania / nasycenia (nie ma już łatwej drogi wzrostu — tu kończy się szybki wzrost akcji), potem staje się stabilnie lub wolno rosnącą, a na końcu
może tracić. Reguła (progi z typów Lyncha i naszego `ocena.faza`: 15 %): **5 Schyłek** — przychody 3 lata CAGR < 0; bez zysku operacyjnego: **2 Szybka ekspansja**, gdy
strata maleje i przychody 3 lata ≥ 15 % rocznie, inaczej **1 Start**; z zyskiem: **2 Szybka ekspansja** — przychody 3 lata ≥ 15 % i 1 rok ≥ 15 %; **3 Dojrzewanie** —
przychody 3 lub 5 lat ≥ 15 % rocznie, ale ostatni rok < 15 % (hamowanie); **4 Dojrzałość** — pozostałe (przychody 0–15 % rocznie). Zbiór, starty, miary jak w etapie 101.
Hipotezy Lyncha: 2 lepsza od pozostałych; 3 gorsza od 2; 5 i 1 najgorsze. Reguła dla strony: fazę pokazujemy jako opis (trzy pytania + schemat); twierdzenie
o fazie oznaczamy jako potwierdzone, gdy różnica 36 mies. ma przedział bez zera i ten sam znak w obu połowach.

**Wynik etapu 103** (`r128_etap103.py`, `wyniki/r128_etap103.md`): **3 Dojrzewanie gorsze od pozostałych: 36 mies. −11,0 pp [−19,1; −0,8], obie połowy ujemne (−20,0 / −1,6)
→ potwierdzone** (12 mies. −2,8 [−10,6; +1,3]). 2 Szybka ekspansja wbrew Lynchowi nie lepsza: −2,7 pp [−14,5; +4,1] (2012–17 −20, 2018–23 +2). 1 Start −22,8 [−45,5; +15,5],
strata 43 vs 23 %. 4 Dojrzałość +2,8 (szum), 5 Schyłek +2,3 (szum). 3 vs 2: −7,8 [−17,2; +8,0]. Na karcie: faza wg Lyncha jako opis, ⚠ dla Dojrzewania (potwierdzone);
faza kursu Weinsteina (etap 102) zdjęta z karty na prośbę użytkownika.

## Etap 104: strategia „kup przy wejściu w fazę, sprzedaj przy schyłku” (zapisane 2026-11-24 PRZED uruchomieniem)

Użytkownik: „sprawdzasz, w której fazie zacząłeś kupować spółkę, i wychodzisz, kiedy jest schyłek”. Fazy dokładnie jak na stronie (`W.fazyLat`, wersja długoterminowa:
okno 3 lat, fazy 1 → 4 tylko do przodu, schyłek przy trwałym spadku 2 lata z rzędu, wyjście ze schyłku po przebiciu szczytu przychodów i typowego zysku, zmiana
struktury −30 % przy marży ≥ 80 % = nowa historia), liczone co roku w styczniu z danych znanych w tym dniu: lata obrotowe do 10 wstecz (przychody i zysk operacyjny
z sum 4 kwartałów na koniec roku obrotowego, zapas: zysk netto; dywidendy + skup akcji z rocznych przepływów). Wejście: styczeń, w którym faza bieżąca = X, a
poprzedni punkt serii ≠ X (wejście w fazę); wariant B: każdy styczeń w fazie X (bez warunku wejścia). Wyjście: pierwszy styczeń z fazą 5 albo koniec danych
(2026-09) albo koniec notowań. Zbiór: top 500 USA PIT bez wykluczonych sektorów; wejścia 2012–2023. Miary: roczna stopa zwrotu (CAGR) pozycji, nadwyżka nad
medianą CAGR wszystkich spółek zbioru w tym samym okresie (od wejścia do wyjścia), odsetek pozycji ze stratą, średni czas trzymania; połowy wg roku wejścia
(2012–17 / 2018–23); bootstrap po latach wejścia. Hipoteza (z logiki cyklu): wejście w 2 Hiperwzrost lub 3 Dźwignię operacyjną daje najwyższą nadwyżkę.
Reguła: fazę uznajemy za „najlepszy moment wejścia”, gdy mediana nadwyżki > 0, przedział bez zera i ten sam znak w obu połowach.

**Wynik etapu 104** (`r129_etap104.py`, `wyniki/r129_etap104.md`): żadna faza wejścia nie daje nadwyżki. A (wejście w fazę; mało przejść w danych od 2012):
2 Hiperwzrost +1,9 pp/rok [−6,8; +9,4] (n = 24, połowy +4,3 / −2,4), 3 Dźwignia −1,1 [−13,7; +14,8] (n = 22), 4 Zwrot kapitału −0,9 [−3,5; +0,7] (n = 100).
B (każdy styczeń w fazie): 3 Dźwignia operacyjna **−3,2 pp/rok [−4,3; −1,4], obie połowy ujemne** (n = 289), 4 Zwrot kapitału −0,8 [−1,5; −0,1] (obie połowy
ujemne, ale ~1 pp), 1 i 2 — szum. Wyjście przez schyłek rzadkie (4–23 % pozycji; zwykle trzymanie do 2026). **Reguła niespełniona dla każdej fazy** — brak
„najlepszego momentu wejścia” według fazy; trzymanie spółek w fazie dźwigni operacyjnej wypadało gorzej od mediany. Strona bez zmian (faza tylko jako opis).

## Etap 105: faza rozwoju + korzystna cena (PEG / DCF) — kup, trzymaj do schyłku (zapisane 2026-11-24 PRZED uruchomieniem)

Użytkownik: „nie mówiłem, żebyś wchodził w każdym momencie, ale w momencie, kiedy PEG lub DCF mówi, że to dobry moment … faza to jedno, a cena spółki to drugie”.
Jak etap 104 (fazy ze strony, styczeń, wyjście przy pierwszym schyłku albo 2026-09, ta sama miara: CAGR pozycji − CAGR mediany zbioru w tym samym okresie), ale
wejście tylko w styczniu, gdy spółka jest w fazie X I cena jest korzystna. PEG historyczny = P/E ÷ (100 × wzrost zysku 5 lat rocznie) (prognoz z przeszłości nie ma);
DCF historyczny jak na stronie (wzrost przychodów 3 lata w [0; 25 %], 5 lat + 5 lat wygaszania do 3 %, stopa 10 %, marża FCF z 12 mies. w [0; 60 %], gotówka netto),
liczony względem kapitalizacji (przychody = kapitalizacja ÷ P/S): potencjał = wartość ÷ kapitalizacja − 1. Dwa progi „dobrego momentu”:
T1 (etykieta strony „Niedowartościowana / Bardzo tania”): PEG 0–1, a gdy PEG nie ma — DCF ≥ +15 %; T2 (reguła dokupu użytkownika): PEG 0–2 lub DCF ≥ +15 %.
Porównania w każdej fazie: tanio vs ta sama faza bez korzystnej ceny; oraz nadwyżka nad medianą zbioru. Hipoteza użytkownika: faza + korzystna cena > rynek.
Reguła: kombinację uznajemy za działającą, gdy mediana nadwyżki > 0, przedział bez zera i ten sam znak w obu połowach (2012–17 / 2018–23).

**Wynik etapu 105** (`r130_etap105.py`, `wyniki/r130_etap105.md`): żadna kombinacja faza + korzystna cena nie bije rynku. T1 (PEG 0–1 / DCF ≥ +15 %):
3 Dźwignia +0,8 pp/rok [−4,4; +4,4] (n = 38; połowy −6,5 / +3,2), 4 Zwrot kapitału −0,6 [−2,7; +0,9] (n = 358); tanio vs drożej w tej samej fazie: dźwignia
+4,3 [−0,7; +8,5], zwrot kapitału +0,2 [−2,0; +2,0]. T2 (PEG 0–2 / DCF ≥ +15 %): dźwignia −4,1 [−9,0; −1,3] (obie połowy ujemne, strata 44 %), zwrot kapitału
−0,7 [−2,5; +0,8]. Start i Hiperwzrost: 1–4 przypadki (prawie nigdy nie są tanie wg PEG / DCF). **Reguła niespełniona.** Ograniczenia: PEG historyczny z przeszłego
wzrostu zysku (strona używa prognoz analityków), dostępny tylko u 19 % ocen; DCF historyczny bez korekty o SBC i odsetki.

**Sprawdzenie metody etapów 104–105** (po fakcie, NIE przed-rejestrowane; użytkownik: „coś robisz źle … KO oddaje kapitał przez dekady”): ceny w `cache.npz` zawierają
dywidendy (KO ×4,0 vs ×3,9 z adjusted_close). Lata 2012-01–2026-09 (z dywidendami): KO 9,6 %/rok, PEP 7,7 %, PG 8,5 %, MCD 8,8 %, JNJ 13,0 %, COST 20,1 %, MSFT 24,3 %,
AAPL 25,1 %, NVDA 56,1 %; S&P 500 (SPY) 14,9 %, równoważone S&P 500 (RSP) 12,5 %. Pozycje z etapu 105 względem SPY w tym samym okresie: wszystkie spółki zbioru —
CAGR mediana 8,1 % / średnia 8,9 %, SPY 14,8 %, pobiło SPY 29 %; faza 4 tanio (T1) — 7,9 / 9,4 %, 28 % pobiło; faza 3 tanio — 6,0 / 12,7 %, 32 %; faza 3 lub 4 tanio —
7,7 / 9,7 %, 28 %; faza 2 lub 3 dowolna cena — 6,5 / 7,2 %, 25 %. Wniosek: metoda poprawna; przeciętna duża spółka przegrywała z SPY (indeks ważony kapitalizacją
ciągnęło kilka gigantów technologicznych), a faza rozwoju nie wyróżnia zwycięzców — spółki w fazie 3–4 zarabiały stabilnie (~8–10 %/rok, mniej strat), ale nie więcej
niż przeciętna duża spółka.

## Etap 106: top 10 / 25 / 50 największych spółek USA (zapisane 2026-11-24 PRZED uruchomieniem)

Użytkownik: „to co, kupowanie top 25 po market cap jest lepsze?”. Co roku w styczniu (2012–2026) N największych spółek USA wg kapitalizacji z poprzedniego
miesiąca (dane PIT, ze spółkami później zdjętymi z giełdy; wszystkie sektory oraz wariant bez sektorów wykluczonych na stronie), trzymanie 12 mies., ceny
z dywidendami, koszt 0,1 % na stronę przy zmianie składu. Wagi: równe albo wg kapitalizacji. N = 10, 25, 50. Porównanie: SPY (S&P 500) i RSP (równoważony S&P 500).
Miary: roczna stopa zwrotu, największe obsunięcie (miesięcznie), lata lepsze od SPY, połowy 2012–18 / 2019–26. Hipoteza: top 25 ważone kapitalizacją ≈ SPY
plus trochę (kilka gigantów ciągnęło indeks); równe wagi — wynik zależy od okresu. Bez reguły dla strony — odpowiedź na pytanie.
Dodatek (zapisany przed uruchomieniem): sprawdzenie dłuższego okresu — kapitalizacje w bazie są dopiero od 2009-04, więc najdłużej od 2010 r. (połowy 2010–2017 / 2018–2026); lat 2000–2009 tymi danymi nie da się sprawdzić.

**Wynik etapu 106** (`r131_etap106.py`, `wyniki/r131_etap106.md`; dodatek od 2010: `r131b_etap106_od2010.py`): 2012–2026 — SPY 15,0 %/rok (obsunięcie −24 %), RSP 12,6 %;
top 10 wg kapitalizacji 19,3 % (−38 %), top 25 wg kapitalizacji 18,0 % (−32 %, lepsze od SPY 12 z 15 lat), top 25 równe wagi 16,3 % (−28 %), top 50 wg kap. 17,0 %.
Połowy: 2012–18 top 25 13,3 % vs SPY 12,6 % (prawie równo), 2019–26 22,4 % vs 17,2 % — przewaga z ery gigantów technologicznych. Od 2010: top 25 wg kap. 16,6 % vs SPY
14,2 %; 2010–17 13,5 % vs 13,8 % (bez przewagi), 2018–26 19,6 % vs 14,5 %. Kapitalizacje w bazie od 2009-04 — lat wcześniejszych nie da się sprawdzić; literatura
(Arnott i in., Research Affiliates 2010–2018) na dłuższej historii: największe spółki zwykle przegrywały z rynkiem w kolejnej dekadzie — prognoza z 2018 r. dla gigantów
technologicznych się nie sprawdziła. Wariant bez sektorów wykluczonych nie policzony (brak mapy sektorów w danych badawczych). Wniosek: top 25 biło SPY tylko
w jednym okresie i z większymi obsunięciami; nie jest to trwała przewaga.

## Etap 107: „top po fundamentach” — wszystkie kryteria spełnione, najwyżej 10 spółek, przegląd raz w roku (zapisane 2026-11-24 PRZED uruchomieniem)

Użytkownik: „to kupuj top po fundamentach. Wszystko spełnione, max 10 spółek, rewizja raz do roku”. Co roku w styczniu 2012–2026 (zbiór: top 500 USA PIT bez
wykluczonych sektorów), wybór spółek spełniających kryteria, kolejność wg oceny Siła finansowa (jedyny czynnik z potwierdzoną przewagą, etap 95), najwyżej 10, równe wagi,
trzymanie 12 mies. (ceny z dywidendami, koszt 0,1 % na stronę dla zmienionej części); gdy żadna spółka nie spełnia — SPY na ten rok. Warianty kryteriów:
A — „wszystko”: Jakość 7/7 (przychody 5 lat > 8 %/rok, D/E 0–1, FCF > 0, ROE > 15 %, ROA > 10 %, ROE wyżej niż 3 lata temu, ROCE > 15 %) + 7/7 bez PEG
(przychody 5 lat > +50 %, przychody i zysk 1 rok > 5 %, ROE > 15 %, D/E 0–1, FCF > 0) + PEG historyczny 0–2 + brak ⬇;
B — jak A bez PEG (PEG historyczny dostępny rzadko: przeszły wzrost zysku 5 lat zamiast prognoz); C — B + Siła ≥ 7.
Porównanie: SPY, top 25 wg kapitalizacji (etap 106). Miary: stopa roczna, największe obsunięcie, lata lepsze od SPY, połowy 2012–18 / 2019–26, średnia liczba spółek.
Hipoteza: wariant B / C ≥ SPY (etapy 67–68: 7/7 18–21 %/rok przy 15–30 spółkach). Reguła: strategia „działa”, gdy biła SPY w obu połowach.

**Wynik etapu 107** (`r132_etap107.py`, `wyniki/r132_etap107.md`): 2012-01–2026-09 — SPY 14,7 %/rok (obsunięcie −24 %); A (wszystko z PEG) 9,9 % (−52 %), B (bez PEG)
13,1 % (−38 %), C (B + Siła ≥ 7) 14,9 % (−52 %). Połowy: 2012–18 A −1,1 %, B 5,0 %, C 4,0 % vs SPY 12,0 %; 2019–26 A 20,8 %, B 20,9 %, C 25,5 % vs SPY 17,2 %.
**Reguła niespełniona** (pierwsza połowa przegrana). Ważne ograniczenie: w 2012–2014 żadna spółka nie spełniała wszystkich kryteriów (w danych badawczych 5-letni
wzrost dostępny dopiero od ~2015 — SEC XBRL od 2009), a w 2015–2018 portfel miał 1–4 spółki (QCOM, GILD, BIIB, NVDA 2018 −50 %) — wynik pierwszej połowy to głównie
brak danych i koncentracja. Od 2019 (7–10 spółek): B 20,9 % vs SPY 17,2 % (6/8 lat lepiej). GOOGL i GOOG liczone osobno (dwie klasy akcji) — do poprawy przy wdrożeniu.

## Etap 108: PEG Lyncha z limitem wzrostu 25 % (zapisane 2026-11-24 PRZED uruchomieniem)

Użytkownik: „dodaj limit 25 %” (Lynch: wzrost > 20–25 % rocznie rzadko się utrzymuje; PEG z długoterminowego wzrostu). Historycznie mamy tylko PEG z przeszłego wzrostu
zysku 5 lat (prognoz z przeszłości brak): PEG = P/E ÷ (100 × wzrost), PEG25 = P/E ÷ (100 × min(wzrost, 25 %)). Zbiór top 500 USA PIT bez wykluczonych sektorów, starty
styczniowe 2012–2023, nadwyżka nad medianą 12 / 36 mies., bootstrap po latach, połowy. Porównania: (1) „tanie tylko dzięki wzrostowi > 25 %” (PEG < 1, ale PEG25 ≥ 1)
vs „tanie także z limitem” (PEG25 < 1); (2) to samo dla progu 2 (PEG < 2, PEG25 ≥ 2 vs PEG25 < 2); (3) PEG25 < 1 vs PEG < 1 (cała grupa). Hipoteza Lyncha: tanie tylko
dzięki > 25 % wypadają gorzej. Reguła dla strony: jeśli (1) lub (2) ma różnicę 36 mies. < 0 z przedziałem bez zera i tym samym znakiem w obu połowach — główny PEG na
stronie dostaje limit 25 % (etykiety, 7/7, dokup); w przeciwnym razie PEG z limitem pokazujemy tylko jako dodatkową informację („PEG Lyncha”).

**Wynik etapu 108** (`r133_etap108.py`, `wyniki/r133_etap108.md`): wzrost > 25 % miało ~20 % spółek z PEG. (1) PEG < 1 tylko dzięki wzrostowi > 25 % vs PEG25 < 1:
12 mies. +6,2 pp [−11,9; +22,2], 36 mies. −0,3 [−18,4; +32,6] (połowy +7,1 / −6,9); (2) próg 2: +5,3 / −4,0 pp, przedziały szerokie (n = 30); (3) PEG25 < 1 vs PEG < 1:
−1,0 / +0,0 pp. **Reguła niespełniona** — limit 25 % nie poprawia wyboru (z przeszłym wzrostem; prognoz historycznych brak). Główny PEG bez zmian; „PEG Lyncha
(wzrost max 25 %)” na karcie tylko jako informacja. Uboczne: PEG25 < 1 (z przeszłego wzrostu) vs reszta z PEG −6,4 pp / 12 m [−11,1; −0,8] — niski PEG z historii
nie wskazuje zwycięzców (jak etap 96).

## Etap 109: faworyzowanie stabilnego wzrostu przychodów i EPS z 5 lat (zapisane 2026-11-24 PRZED uruchomieniem)

Użytkownik: „faworyzuj spółki rosnące stabilnie przeszłe 5 lat revenue i EPS”. Definicja (w styczniu, dane znane w tym dniu; przychody i zysk netto z sum 4 kwartałów
w odstępach roku, EPS = zysk netto ÷ liczba akcji skorygowana o splity): S — przychody rosły w każdym z 5 lat (5/5) i EPS w ≥ 4 z 5; S55 — oba 5/5.
A) cecha: S vs reszta i S55 vs reszta (top 500 USA PIT bez wykluczonych sektorów, starty 2012–2023, nadwyżka nad medianą 12 / 36 mies., bootstrap, połowy).
B) portfel z etapu 107 (B: Jakość 7/7 + 7/7 bez PEG + bez ⬇, najwyżej 10, przegląd w styczniu): kolejność „najpierw S, potem Siła” vs „tylko Siła”; vs SPY.
Reguła dla strony: znacznik / filtr „stabilny wzrost 5 lat” i pierwszeństwo w kolejności, jeśli A (S vs reszta) ma różnicę 36 mies. > 0 z przedziałem bez zera
i dodatnią w obu połowach; w przeciwnym razie tylko informacja na karcie (bez wpływu na kolejność).

**Wynik etapu 109** (`r134_etap109.py`, `wyniki/r134_etap109.md`): A) S vs reszta 36 mies. +3,9 pp [−4,4; +11,2] (połowy +7,5 / +1,2), 12 mies. +0,6 [−5,2; +6,2];
S55 vs reszta 36 mies. +8,2 [−8,4; +22,8] (połowy −13,5 / +17,0). B) portfel top 10: tylko Siła 13,1 %/rok, najpierw S 12,9 %, najpierw S55 13,2 % (SPY 14,7 %) — pula
„wszystko spełnione” już w 60 % składa się ze spółek S. **Reguła niespełniona** (przedział obejmuje 0) — kierunek dodatni jak w etapie 58, ale bez pewności;
na stronie tylko informacja na karcie (krok „Wzrost”: lata wzrostu przychodów i EPS z 5), bez wpływu na kolejność.

## Etap 110 — przychody rosnące 5 lat z rzędu, horyzont 5–10 lat (protokół przed uruchomieniem, 2026-11-24)

Użytkownik: „revenue ma rosnąć stabilnie 5 lat z rzędu — to najważniejsze, EPS pójdzie za nią … zwrot jest najlepszy po 5–10 latach, rok to spekulacja,
wszystko poniżej 5 lat ma małe znaczenie”. Etap 109 mierzył 12 / 36 mies. i wymagał też EPS — tu sama sprzedaż i dłuższe horyzonty.
- Cecha P5: przychody roczne rosły w każdym z 5 ostatnich lat (5/5; dane jak w etapie 109, styczeń każdego roku, top 500 PIT bez wykluczonych sektorów).
  Porównania: P5 vs reszta z danymi; P5 vs ≤ 3/5 lat wzrostu.
- Miary: nadwyżka nad medianą zbioru (różnica median, bootstrap po latach startu) po 36, 60 i 120 mies.; odsetek spółek ze stratą; „EPS idzie za
  sprzedażą”: odsetek spółek, których zysk netto za 5 lat jest wyższy niż dziś (P5 vs reszta).
- Starty: 60 mies. — 2012–2021 (połowy 2012–16 / 2017–21); 120 mies. — 2012–2016 (tylko 5 startów: opisowo, bez reguły).
- Reguła: jeśli P5 vs reszta po 60 mies. ma przedział bez 0 i obie połowy dodatnie → znacznik „📈 5/5” na liście + filtr „Przychody rosną 5 lat”
  i pierwszeństwo w rankingu top 10 (najpierw P5, potem Siła). W przeciwnym razie zostaje tylko informacja na karcie (etap 109).

**Wynik etapu 110** (`r135_etap110.py`, `wyniki/r135_etap110.md`): P5 vs reszta po 5 latach +11,0 pp [−6,5; +26,8] (połowy +14,8 / +8,8; mediana zwrotu
+74 % vs +65 %, ze stratą 17 vs 18 %), po 3 latach +3,5 [−5,3; +9,0]; P5 vs ≤ 3/5 po 5 latach +13,5 [−5,6; +26,5]. 10 lat: tylko 75 spółek P5 (dane SEC od ~2009),
wynik nieczytelny (−22 pp [−68; +88]). Zysk idzie za sprzedażą: zysk netto za 5 lat wyższy niż dziś u 79 % spółek P5 vs 69 % reszty. Kierunek dodatni i rośnie
z horyzontem (3 l. +3,5 → 5 l. +11), ale przedział obejmuje 0 → **reguła niespełniona**: bez znacznika i pierwszeństwa; ramka na karcie liczy „stabilny” jako
przychody 5/5 (EPS pokazany obok).

**Uwaga do etapów 109–110** (użytkownik: „nie prosiłem, żebyś dodawał te rzeczy, chciałem, żebyś sprawdził tylko”): ramka „Stabilność wzrostu” usunięta z karty —
oba etapy to wyłącznie sprawdzenie, na stronie nic nie zostaje.

## Etap 111 — 8 reguł Buffetta z książki „Warren Buffett and the Interpretation of Financial Statements” (protokół przed uruchomieniem, 2026-11-24)

Użytkownik wkleił film (autor: „spółki spełniające regułę dały 93 % w 5 lat, niespełniające 65 % … wszystkie 8 reguł znalazło lepsze spółki”). Tylko
sprawdzenie — nic na stronę (użytkownik: „chciałem, żebyś sprawdził tylko”). Zbiór: top 500 USA PIT bez Financials / Materials / Energy / Utilities / Real
Estate (jak w filmie), starty styczeń 2012–2021 (5 lat) i 2012–2023 (3 lata), dane znane w dniu startu, ostatni rok obrotowy (FY).
Reguły (dane SEC; brak = poza porównaniem):
1. marża brutta > 40 % w 2 ostatnich FY; 2. EPS rósł w ≥ 9 z 10 lat i zawsze zysk (dane od ~2008 → starty 2019+; dodatkowo wariant 4 z 5 lat);
3. marża netto > 20 % w 2 ostatnich FY; 4. zobowiązania ÷ (kapitał + akcje własne) < 0,8; 5. odsetki < 15 % zysku operacyjnego (brak odsetek przy braku
długu = 0); 6. dług długoterminowy ≤ 4 × zysk netto (brak długu = spełnia, strata przy długu = nie); 7. capex ÷ zysk netto (suma 3 FY): < 25 / 25–50 / > 50 %;
8. SG&A ÷ zysk brutto: < 30 / 30–80 / > 80 %. Łącznie: reguły 3 + 6 + 8 wszystkie vs żadna.
Miary: mediana zwrotu 5 lat spełnia / nie (jak w filmie) i różnica median nadwyżki nad medianą zbioru z bootstrapem po latach startu, połowy 2012–16 / 2017–21; 3 lata.
Teza z filmu potwierdzona, gdy różnica 5 lat > 0, przedział bez 0 i obie połowy dodatnie.

## Etap 112 — trzy tezy z filmu „simple choices” (protokół przed uruchomieniem, 2026-11-24)

Tylko sprawdzenie, nic na stronę. Zbiór jak w etapie 111 (top 500 USA PIT bez wykluczonych sektorów), starty w styczniu.
1. Dług (Jag Capital: najniższy kwintyl 17,1 %/rok, najwyższy 7,5 %): kwintyle D/E w każdym starcie (ujemny kapitał osobno); średni zwrot 12 mies. równych
   wag, uśredniony po startach 2012–2025 (jak „roczny zwrot” w badaniu) + różnica nadwyżki Q1 vs Q5 po 5 latach (bootstrap, połowy).
2. „Ignoruj skrajne wyceny”: P/E 0–50 i PEG 0–3 (PEG z przeszłego wzrostu zysku 5 lat — prognoz historycznych nie mamy) vs P/E ≥ 50 lub PEG ≥ 3; straty osobno.
   Różnica nadwyżki po 3 i 5 latach.
3. BCG („po 10 latach 60 % wzrostu kursu ze sprzedaży”): rozkład log-zwrotu 5 lat na przychody na akcję, zmianę marży netto, zmianę P/E i resztę
   (dywidendy, różnice dat); dla górnych 25 % spółek i dla wszystkich (zysk dodatni na obu końcach). 10 lat — za mało danych, tylko starty 2012–2016 opisowo.
Teza potwierdzona, gdy kierunek jak w filmie, przedział bez 0 i obie połowy w tę samą stronę (1, 2); dla 3 — udział przychodów ≥ 50 % w górnym kwartylu.

**Wynik etapu 111** (`r136_etap111.py`, `wyniki/r136_etap111.md`; dane `r136a_sec_buffett.py`): potwierdzone 9 z 12 porównań (5 lat, przedział bez 0, obie
połowy dodatnie): marża brutto > 40 % +27 pp, EPS 4 z 5 lat +18, marża netto > 20 % +29, skorygowany D/E < 0,8 +9, dług ≤ 4 × zysk +17, capex < 25 % zysku vs > 50 %
+32, SG&A < 30 % zysku brutto +59 (mediana zwrotu 5 lat +124 % vs +61 %), łącznie 3 + 6 + 8 +66 (+122 % vs +40 %). Niepotwierdzone: odsetki < 15 % (pierwsza połowa
ujemna), EPS 9 z 10 lat (tylko 13 spółek — dane za krótkie). Kierunek wszystkich reguł jak w filmie; u nas różnice większe. Tylko sprawdzenie — nic na stronę.

**Wynik etapu 112** (`r137_etap112.py`, `wyniki/r137_etap112.md`): 1) kwintyle długu: średnio 15,0 / 16,3 / 12,5 / 13,8 / 12,5 %/rok (ujemny kapitał 17,1 %) —
różnica Q1 vs Q5 po 5 latach −1,3 pp [−8,7; +9,4] → teza Jag Capital (17,1 vs 7,5 %) **niepotwierdzona** w top 500; 2) P/E < 50 i PEG < 3 vs drożsi −1,0 pp / 5 lat
[−20,9; +18,8] → **niepotwierdzona** (PEG z przeszłego wzrostu); vs spółki ze stratą +15,4 [−36,5; +35,2] — kierunek zgodny, bez pewności; 3) rozkład zwrotu: 5 lat —
przychody 53 % (górne 25 %: 39 %), skup akcji 14 % (6 %), marża 12 % (28 %), P/E i dywidendy 22 % (26 %); 10 lat (starty 2012–16) przychody 44 %; 1 rok górne 25 %:
P/E 52 %. Kierunek BCG potwierdzony (rok = wycena, dłużej = sprzedaż), ale 60 % nie — u nas 40–53 %, dla najlepszych spółek ważna też marża.

## Etap 113 — portfel 10 spółek z najwyższym potencjałem DCF (protokół przed uruchomieniem, 2026-11-25)

Użytkownik: „sprawdź inwestowanie w spółki, które mają top 10 najwyższy potencjał DCF”. Tylko sprawdzenie.
- Potencjał DCF w styczniu każdego roku jak w etapie 105 (`dcf_wzgl`: przychody TTM, wzrost = przychody 3 lata 0–25 %, marża FCF 0–60 %, r 10 %, tg 3 %, 5 + 5 lat,
  gotówka netto; bez korekty o SBC i bez prognozy EPS — tych danych historycznie nie mamy) ÷ kapitalizacja − 1. Zbiór: top 500 USA PIT bez wykluczonych sektorów.
- Portfele (równe wagi, przegląd w styczniu, koszt 0,1 % obrotu, 2012-01 → 2026-09): A) top 10 po potencjale DCF; B) top 10 po DCF wśród spółek z dodatnim
  FCF i D/E < 1; C) top 10 po DCF wśród Jakość 7/7 + bez ⬇ (pula B z etapu 107). Porównanie: SPY, równe wagi całego zbioru; połowy 2012–18 / 2019–26, obsunięcie.
- Cecha: najwyższe 10 % potencjału DCF vs reszta, nadwyżka 12 / 36 / 60 mies. (bootstrap po latach startu, połowy).
- Teza „top 10 DCF bije rynek” potwierdzona, gdy portfel A lub B ma wyższy zwrot roczny niż SPY w obu połowach.

**Wynik etapu 113** (`r138_etap113.py`, `wyniki/r138_etap113.md`): A) top 10 po potencjale DCF 12,4 %/rok (2012–18 6,4 %, 2019–26 18,1 %, obsunięcie −30 %),
B) wśród FCF > 0 i D/E < 1 12,5 % (8,1 / 16,7 %), C) wśród Jakość 7/7 12,0 % (5,0 / 18,6 %, −39 %); SPY 14,7 % (12,0 / 17,2 %), równe wagi zbioru 13,7 %. Górne 10 %
potencjału DCF vs reszta: 12 mies. −1,6 pp, 36 mies. −3,5, 60 mies. +1,3 (wszystkie przedziały obejmują 0, pierwsza połowa zawsze ujemna). **Teza niepotwierdzona**:
najwyższy potencjał DCF częściej oznacza tanią spółkę z problemami (LUMN, WBD, CNC, LUV, GM) niż okazję. W 2012 tylko 3 spółki z danymi. Tylko sprawdzenie.

## Etap 114 — model dochodu rezydualnego (V/P) i EBIT/EV (protokół przed uruchomieniem, 2026-11-26)

Użytkownik: „który z modeli miał największą przewidywalność wycen w długim okresie? … przetestuj to”. Literatura: V/P z modelu dochodu rezydualnego
(Frankel i Lee 1998; Lee, Myers, Swaminathan 1999) i EBIT/EV (Gray i Carlisle 2012; Loughran i Wellman 2011). Tylko sprawdzenie — nic na stronę bez decyzji użytkownika.
- **V/P (dochód rezydualny)** w styczniu każdego roku: V/B = 1 + Σ_{t=1..10} (ROE_t − r) · B_{t−1}/B_0 ÷ (1 + r)^t + RI_10 ÷ (r · (1 + r)^10); r = 10 %;
  ROE_1 = bieżące ROE (zysk TTM ÷ kapitał, przycięte do −30…60 %), dalej liniowo do mediany ROE zbioru w tym miesiącu w roku 10; B_t = B_{t−1} · (1 + ROE_t · 0,6)
  (wypłata 40 % — brak historycznych prognoz analityków, więc bez nich); V/P = (kapitał ÷ kapitalizacja) · V/B. Kapitał ≤ 0 → brak (model nie działa).
- **EBIT/EV** = marża operacyjna TTM ÷ (EV ÷ przychody); EV = kapitalizacja + dług − gotówka. EV ≤ 0 → brak.
- **Łącznie z jakością**: Greenblatt — suma miejsc w rankingu EBIT/EV i ROCE; oraz oba wskaźniki wśród spółek z FCF > 0 i D/E < 1.
- Testy (top 500 USA PIT bez wykluczonych sektorów, starty 2012–2023): górne 10 % vs reszta i górne 20 % vs dolne 20 %, nadwyżka nad medianą 12 / 36 / 60 mies.,
  bootstrap po latach startu, połowy (12/36: 2012–17 / 2018–23; 60: 2012–16 / 2017–21). Portfele top 10 / top 30 (równe wagi, przegląd w styczniu, koszt 0,1 %,
  2012-01 → 2026-09) vs SPY i równe wagi zbioru; połowy 2012–18 / 2019–26.
- Model „przewiduje”, gdy górne 10 % lub kwintyl 5 vs 1 ma nadwyżkę > 0 po 36 lub 60 mies. z przedziałem bez 0 i dodatnią w obu połowach; portfel — gdy bije SPY w obu połowach.

**Wynik etapu 114** (`r139_etap114.py`, `wyniki/r139_etap114.md`): **żaden model nie przewidywał zwrotów** w top 500 w latach 2012–2026. V/P (dochód rezydualny):
górne 10 % vs reszta 36 mies. −2,7 pp [−17,5; +10,2], 60 mies. −11,2 [−35,1; +16,9] (pierwsza połowa dodatnia, druga ujemna); kwintyl 5 vs 1 też ujemny.
EBIT/EV: górne 10 % 60 mies. −19,0 [−42,8; +0,4], wśród FCF > 0 i D/E < 1 −15,1. Greenblatt (EBIT/EV + ROCE): najbliżej zera (kwintyl 5 vs 1 36 mies. +1,7
[−7,0; +11,8]). Portfele: top 10 Greenblatt 14,7 %/rok = SPY 14,7 % (2012–18 13,5 vs 12,0 %, 2019–26 15,7 vs 17,2 %), top 30 14,6 %; top 10 V/P 14,0 % (obsunięcie
−38 %), top 10 EBIT/EV 12,6 % (−42 %). Wzorzec jak w literaturze po 2007: „tanie” spółki przegrywały w 2019–26; w 2012–18 V/P i Greenblatt lekko lepsze od SPY.
Teza „model wyceny przewiduje zwroty” **niepotwierdzona** dla żadnego z trzech. Tylko sprawdzenie — nic na stronę.

## Etap 115 — kupno „tanio” wśród dobrych spółek: DCF vs PEG vs P/E na tle własnych 5 lat (protokół przed uruchomieniem, 2026-11-26)

Użytkownik: „jak się ma kupowanie po DCF, do PEG i do historycznego P/E (5 lat, jeżeli jest nisko — kupować); oczywiście fundamenty muszą być dobre”. Tylko sprawdzenie.
- Pule jakości (styczeń, PIT): **J** = przychody 5 lat > 8 %/rok, ROE > 15 %, FCF > 0, D/E 0–1 (rdzeń „Jakość 7”); **J77** = pula B z etapu 107 (Jakość 7/7 + 7/7 bez PEG + bez ⬇).
- Sygnały „tanio” (jak na stronie): **DCF** potencjał ≥ +15 % (etap 113, `dcf_wzgl`); **PEG 0–2** (reguła dokupu użytkownika) i **PEG < 1** (historyczny PEG, wzrost z przeszłości);
  **P/E w dolnej 1/3 własnych 5 lat** (dodatnie P/E z miesięcy t−60…t−1, ≥ 24 obserwacji; jak pasma na karcie); dodatkowo **P/E < 0,8 × mediana 5 lat**.
- Test: w puli — „tanio” vs reszta puli, nadwyżka nad medianą zbioru 12 / 36 / 60 mies., bootstrap po latach, połowy. Portfele (równe wagi, przegląd w styczniu,
  koszt 0,1 %, 2012-01 → 2026-09): cała pula J, pula J ∩ sygnał (dla każdego sygnału), vs SPY; połowy 2012–18 / 2019–26.
- Sygnał działa, gdy „tanio” vs reszta puli > 0 po 36 lub 60 mies. z przedziałem bez 0 i dodatnie w obu połowach; portfel — gdy bije i SPY, i całą pulę J w obu połowach.

**Wynik etapu 115** (`r140_etap115.py`, `wyniki/r140_etap115.md`): **żaden sygnał „tanio” nie działa** w pulach jakości (mało spółek: pula J średnio 26, J77 7; PEG
historyczny dopiero od ~2015, więc pierwsza połowa często pusta). Pula J, 36 mies.: DCF ≥ +15 % −2,5 pp [−33,5; +27,2] (połowy −27,9 / +15,4), PEG 0–2 −3,4, PEG < 1 +2,1,
**P/E w dolnej 1/3 własnych 5 lat −13,6 [−34,7; +7,1], obie połowy ujemne (−13,2 / −15,0)**, P/E < 0,8 × mediana −3,8. Portfele: cała pula J 13,6 %/rok (2012–18 9,1,
2019–26 17,9 %), J + DCF 12,3 %, J + PEG 0–2 12,7 %, J + P/E nisko 11,8 %; SPY 14,7 %. J77 + PEG < 1 15,7 % (3 spółki; 2012–18 8,1 vs SPY 12,0 %). Żaden portfel nie bije
SPY i całej puli w obu połowach. Wniosek: wśród dobrych spółek czekanie na „tanio” nie dodało zwrotu; niskie P/E względem własnej historii wręcz gorzej (dobre spółki
tanieją zwykle z powodu, a drożeją, gdy rosną). Zgodne z etapem 89 (czekanie na tanie ceny nie lepsze) i 97. Tylko sprawdzenie — nic na stronę.

## Etap 116 — reguła budowania pozycji użytkownika: start od razu przy bardzo dobrych fundamentach, dokup przy PEG 0–2 (protokół przed uruchomieniem, 2026-11-26)

Użytkownik: „przetestuj to: kupuj spółki początkowo za część kapitału, nie całość, dokupuj, kiedy PEG zejdzie poniżej 2, jeżeli nadal jakość i siła”. Tylko sprawdzenie.
Symulacja miesięczna, wpłata 1 jednostki na początku każdego miesiąca, koszt 0,1 %, bez sprzedaży (spółka znikająca z danych → gotówka).
- Bardzo dobre fundamenty (BD): Jakość 7/7 (7 kryteriów jak etap 95) albo Siła ≥ 7 (etap 95), wartości z ostatniego stycznia (przegląd raz w roku), w zbiorze top 500.
- Najwyżej 10 spółek naraz (cel = 10 % wartości konta na spółkę). Wolne miejsce → nowa spółka BD o najwyższej Sile (u użytkownika wybiera on sam).
- **A (nowa reguła)**: pierwszy zakup 20 % celu od razu; dokup 10 % celu najwyżej raz w miesiącu, gdy PEG 0–2, kurs ±7 % od ostatniego zakupu i spółka nadal BD.
- **B (stara reguła)**: jak A, ale także pierwszy zakup tylko przy PEG 0–2. **C (bez PEG)**: jak A, dokup bez warunku PEG (±7 % i raz w miesiącu zostają).
  **D (uśrednianie)**: cała wpłata co miesiąc równo do posiadanych spółek BD poniżej celu (pierwszy zakup od razu, bez PEG i ±7 %). **E**: wpłaty do SPY.
- Gotówka czekająca: wariant 0 % i wariant „w SPY”. Okresy: 2013-01 → 2026-09 oraz osobno 2013-01 → 2019-12 i 2019-01 → 2026-09.
- Miary: roczna stopa wpłat (IRR), wartość ÷ wpłaty, obsunięcie (TWR), średni udział gotówki.
- Reguła A „lepsza”, gdy IRR A ≥ B i A ≥ C w obu podokresach; „PEG przy dokupie pomaga”, gdy A > C w obu podokresach.

**Wynik etapu 116** (`r141_etap116.py`, `wyniki/r141_etap116.md`): reguła z protokołu **niespełniona** (A < B w 2013–19, A < C w obu podokresach). 2013–2026, gotówka
0 %: A 3,2 %/rok (średnio 81 % gotówki), B 5,4 %, C 8,2 %, D uśrednianie 15,3 % (4 % gotówki, obsunięcie −21 %), SPY 14,8 %; gotówka w SPY: A 14,1 %, B 14,0, C 15,0,
D 16,1, SPY 14,8. 2019–26: D 33–34 % (−37 %), A 18–25 %, SPY 16,5 %; 2013–19: D 12,6–13,2 % ≈ SPY 13,3 %. Główna przyczyna: warunki dokupu (PEG 0–2, ±7 %, raz
w miesiącu, krok 10 % celu) zostawiają większość wpłat w gotówce; PEG przy dokupie obniża wynik o ~1 pp (A vs C, gotówka w SPY). Ograniczenia: historyczny PEG
wśród BD brak w 2013–15 (0–1 spółek), mało spółek BD (7–32), dane PEG z przeszłego wzrostu. Tylko sprawdzenie — nic na stronę.

## Etap 117 — szukanie sposobu wyboru „dobra spółka w dobrej cenie” z podziałem na lata odkrywania i lata sprawdzające (protokół przed uruchomieniem, 2026-11-26)

Użytkownik: „przeprowadź badania, które wyłonią sposób wyceny spółki, który z dużym prawdopodobieństwem pokaże przyszły wzrost na podstawie fundamentów z lat
wcześniejszych; przetestuj wszystko, wszystkie kombinacje; zachowuj się jak inwestor na 10–20 lat”. Tylko sprawdzenie — nic na stronę bez decyzji użytkownika.
Ochrona przed przypadkiem (przy ~120 kombinacjach kilka „wygra” losowo): **odkrywanie** na startach 2012–2017, **sprawdzenie** tylko wybranych na startach
2018–2023 (36 mies.) / 2018–2021 (60 mies.), których przy wyborze nie oglądamy. Cel: nadwyżka zwrotu nad medianą zbioru (top 500 USA PIT bez wykluczonych sektorów).
- **Cechy** (styczeń, percentyl w zbiorze, kierunek ustalony z góry z teorii, brak = 0,5):
  jakość — Siła (etap 95), liczba kryteriów Jakość 7, ROE, ROA, ROCE, marże brutto / operacyjna / netto / FCF, D/E (−), zmiana liczby akcji (jak w Sile), przychody
  3 i 5 lat, lata z przychodami > 10 %, lata ze wzrostem zysku, lata z wysokim ROIC, zmiana ROE 3 lata, zmienność zysku (−), reguły Buffetta (marża brutto > 40 %,
  netto > 20 %, EPS 4/5, skoryg. D/E < 0,8, dług ≤ 4 × zysk, capex ÷ zysk (−), SG&A ÷ zysk brutto (−));
  wycena (wyżej = taniej) — V/P dochodu rezydualnego (etap 114), EBIT/EV, potencjał DCF (etap 113), 1/PEG, E/P, FCF/kapitalizacja, B/P, S/P, sprzedaż/EV,
  P/E względem własnej mediany 5 lat (−); moment — zwrot 12-1 mies. (+), zwrot 3 lata (−, odwrócenie długoterminowe).
- **Złożone z góry (teoria):** Q = średnia percentyli jakości, V = średnia percentyli wyceny, QV = (Q + V) / 2, QVM = (Q + V + zwrot 12-1) / 3;
  model liniowy (grzbietowy, λ = 10) na percentylach wszystkich cech, uczony tylko na latach odkrywania, cel = percentyl zwrotu 60 mies.
- **Kombinacje:** filtr jakości {wszystkie, Siła ≥ 7, Jakość 7/7, górne 30 % Q, Buffett 3 + 6 + 8} × wybór ceny {bez, górne 30 % każdej miary wyceny w filtrze, górne
  30 % V} × moment {bez, zwrot 12-1 w górnej połowie} = 120; miara w odkrywaniu: średnia po latach mediany nadwyżki 60 mies. (min. średnio 5 spółek).
- **Do sprawdzenia** idą: 5 najlepszych kombinacji z odkrywania + z góry: górne 20 % Q, V, QV, QVM i modelu. Sposób „działa”, gdy w latach sprawdzających
  nadwyżka 36 mies. > 0 z przedziałem bootstrap (po latach) bez 0 i nadwyżka 60 mies. > 0.
- Na końcu portfele top 20 (równe wagi, przegląd w styczniu, koszt 0,1 %) dla sposobów, które przeszły (albo najlepszych 3), 2012-01 → 2026-09 vs SPY, połowy.

**Wynik etapu 117** (`r142_etap117.py`, `wyniki/r142_etap117.md`): **przewiduje jakość, nie wycena.** Cechy z IC 60 mies. dodatnim w obu okresach: Siła 0,15 / 0,18,
SG&A ÷ zysk brutto (−) 0,24 / 0,15, marża FCF 0,15 / 0,13, marża netto 0,14 / 0,12, Q 0,13 / 0,18; wszystkie miary wyceny ≈ 0 lub ujemne w obu (V −0,06 / −0,05, B/P
−0,03 / −0,17, 1/PEG −0,11 / −0,04); moment 12-1 ≈ 0; odwrócenie 3 lata zmienia znak. Sprawdzenie 2018–2023 (36 mies.) — **przeszły**: Siła ≥ 7 +44,7 pp [+21,3; +68,6]
(60 mies. +40,4), Buffett 3 + 6 + 8 (= odznaka 🏰) +44,5 [+5,1; +96,4] (+30,9), górne 20 % Q +15,1 [+7,7; +22,7] (+24,8), górne 20 % modelu +7,1 [+4,3; +9,9] (+11,9);
**nie przeszły**: najlepsze kombinacje „jakość + tanio + moment” z odkrywania (+67 pp → +6,5…+12,0, przedziały z 0 — dodatnie, ale słabsze, typowe kurczenie po
wyborze), V −4,4, QV −1,2, QVM +1,8. Portfele top 20 2012–2026: model 22,6 %/rok (poza próbą uczenia 2019–26: 24,9 vs SPY 17,2 %), Siła ≥ 7 wg QV 17,7 % (2012–18
8,3 %), Q 16,8 % (9,9 %), kombinacje #1–#3 15,2–15,8 % (12,9–14,2 % / 16,1–18,5 %), QV 12,4 %, V 11,0 %; SPY 14,7 %. Wagi modelu niestabilne (ROCE −, ROE −
przy Sile +) — silne powiązania cech, trzeba ostrożnie. Tylko sprawdzenie — nic na stronę.

## Etap 118 — wagi ogólnej oceny (protokół przed uruchomieniem, 2026-11-26)

Użytkownik: „czyli po tych badaniach musimy zmienić scoring … źle pokazuje ogólny score” → „tak” (test wariantów, potem zmiana na zwycięski).
- Oceny grup odtworzone jak na stronie (`ocena.oceny`): percentyl każdej miary wśród zbioru, brak = 0,5, średnia × 10. Wzrost: przychody 1 / 3 / 5 lat, zysk 1 / 5 lat,
  lata z przychodami > 10 %, lata ze wzrostem zysku, przyspieszenie przychodów (prognozy EPS historycznie brak → 0,5); Siła: marże brutto / operacyjna / netto / FCF, ROE,
  ROA, ROCE, D/E (−), quick ratio, gotówka netto / kapitalizacja, zmiana liczby akcji, capex / przychody (−), wzrost kapitału 3 lata (−) (ROIC historycznie brak);
  Wycena: P/E (−), PEG (−), P/S (−), P/FCF (−), stopa FCF, potencjał DCF. **SB** = Siła + SG&A ÷ zysk brutto (−) i capex ÷ zysk (−) (reguły Buffetta z etapu 117).
- Warianty: **O0** obecny 0,4 W + 0,35 S + 0,25 Wy; **O1** 0,6 S + 0,4 W; **O2** sama S; **O3** sama SB; **O4** 0,6 SB + 0,4 W; **O5** 0,5 S + 0,3 W + 0,2 Wy.
- Miary: IC (Spearman z zwrotem) 36 / 60 mies.; nadwyżka górnych 20 % nad medianą; portfel top 20 (przegląd w styczniu) 2012–2026 vs SPY.
  Odkrywanie: starty 2012–2017; sprawdzenie: 2018–2023 (36 mies.) / 2018–2021 (60 mies.).
- Wybór: wariant z najwyższym IC 60 mies. w odkrywaniu; przyjęty, gdy w sprawdzeniu ma IC 36 i 60 mies. wyższe niż O0 i nadwyżkę górnych 20 % (36 mies.) z przedziałem bez 0.
  Jeśli nie — zostaje ten z wariantów, który spełnia warunek w sprawdzeniu i ma najwyższe IC w odkrywaniu; gdy żaden — scoring bez zmian.

**Wynik etapu 118** (`r143_etap118.py`, `wyniki/r143_etap118.md`): IC 60 mies. odkrywanie / sprawdzenie — O0 obecny 0,090 / 0,112, O1 0,118 / 0,156, O2 sama Siła 0,150 / 0,178,
**O3 Siła + Buffett 0,163 / 0,198**, O4 0,131 / 0,170, O5 0,122 / 0,148; sama ocena Wzrostu −0,053 / 0,034, Wyceny −0,005 / 0,011. Warunek w sprawdzeniu spełniają O1–O5;
wybór wg protokołu: **O3** (górne 20 % 36 mies. w sprawdzeniu +12,0 pp [+7,0; +17,8] vs O0 +10,0). Portfele top 20 2012–2026: O3 18,8 %/rok (2012–18 13,6 %, 2019–26
23,8 %, obsunięcie −26 %), O2 18,5 %, O4 17,9 %, O1 17,4 %, O5 17,1 %, O0 16,1 % (9,8 / 22,0 %, −33 %), SPY 14,7 %. **Wdrożone na stronie** (decyzja użytkownika przed testem):
ocena ogólna = Siła + SG&A ÷ zysk brutto + capex ÷ zysk netto; GPW — sama Siła (brak danych SG&A).

## Etap 119 — momentum 12 mies. jako filtr „pułapki fundamentów” (protokół przed uruchomieniem, 2026-11-27)

Użytkownik: „brakuje momentum z 12 miesięcy — prosta sprawa sprawdzenia, czy cena w ogóle rośnie, żeby nie wpaść w pułapkę samych fundamentów i czekać kilka lat na odrobinę ruchu ceny” (reguła z platformy do scoringu: zwrot 1 rok, skala 5 % → 20 %).
- Pule jakości (styczeń): **Siła ≥ 7**, **Jakość 7/7**, **Buffett 3 + 6 + 8** (🏰). Zbiór: top 500 USA PIT bez wykluczonych sektorów.
- Momentum = zwrot ceny z poprzednich 12 mies. (styczeń do stycznia). Grupy: **A** ≥ +5 % (dolna granica skali z platformy), **B** ≥ 0, **C** ≥ +20 %; porównanie z resztą puli (poniżej progu).
- Miary: nadwyżka nad medianą zbioru 12 / 36 / 60 mies. (różnica median grupa vs reszta puli, bootstrap po latach startu, połowy 2012–17 / 2018–23); udział spółek ze stratą po 36 mies.
- Filtr „działa”, gdy w którejś puli grupa A lub B ma po 36 lub 60 mies. różnicę > 0 z przedziałem bez 0 i dodatnią w obu połowach; ewentualnie gdy zmniejsza udział spółek ze stratą w obu połowach.
- Na stronie (niezależnie od wyniku): zwykły fakt — zmiana ceny 1 rok jako jedno pytanie ✓/✗ z paskiem skali 5 % → 20 %, bez wpływu na oceny i na regułę dokupu.

**Wynik etapu 119** (`r144_etap119.py`, `wyniki/r144_etap119.md`): **niepotwierdzone** — żadna z 27 kombinacji (3 pule × 3 progi × 3 horyzonty) nie spełnia warunku (przedział bez 0 i obie połowy dodatnie). W puli Siła ≥ 7 spółki z kursem rosnącym ≥ +5 % w 12 mies. mają po 36 / 60 mies. wyższą nadwyżkę (+16,5 / +22,5 pp), ale przedziały obejmują 0 [−27; +35] / [−39; +97], a w drugiej połowie (2018–23) znak jest ujemny (−20 / −33 pp); po 12 mies. −6,8 pp. Udział spółek ze stratą po 36 mies. mniejszy w Sile ≥ 7 (13 vs 19 %) i w 🏰 (16 vs 23 %), bez różnicy w Jakości 7/7 (20 vs 24 %) — bez podziału na połowy. W 2012–17 spółki jakościowe z malejącym kursem zwykle odrabiały, w 2018–23 nie. Wniosek: momentum 12 mies. nie jest sprawdzonym filtrem; pokazane na stronie wyłącznie jako fakt (bez wpływu na oceny i regułę dokupu).

## Etap 120 — strategia z filmu „Zawód Inwestor” (skaner + model scoringowy, portfel hiperwzrostowy USA) (protokół przed uruchomieniem, 2026-11-28)

Użytkownik: „przetestuj to, co ten yt mówi” (film: skaner 117 spółek z całego świata → model scoringowy → top 8 z top 15, przegląd co miesiąc, wymiana dopiero po wypadnięciu poza top 15, koncentracja w dominującym sektorze). Tylko sprawdzenie — nic na stronę.
**Czego NIE da się sprawdzić** (brak historycznych prognoz i celów analityków): prognozowany wzrost zysku / przychodów 2 i 5 lat, cena do prognozowanych zysków i przychodów, upside do ceny docelowej, rewizje cen docelowych i prognoz, prawdopodobieństwo bankructwa Olsona (9 składników — pominięte). Zamiast nich: **przeszły** wzrost i ceny z ostatnich 12 mies. (odpowiedniki z danych historycznych — słabsze, więc wynik to dolna granica tego, co model z filmu mógłby dać). Kapitalizacja ≥ 5 mld USD: nasz zbiór (top 500) ją spełnia. Odstępstwa: rewizja **raz w roku w styczniu** (dane roczne), nie co miesiąc; porównanie z SPY i z równymi wagami całego zbioru (NASDAQ 100 niedostępny).
- **Skaner (odpowiednik z historii, styczeń każdego roku):** dług ÷ aktywa ≤ 50 %; przepływy operacyjne roczne ÷ dług ≥ 40 % (film: kwartalnie ≥ 10 %) albo brak długu; zysk operacyjny ÷ odsetki > 2; current ratio > 1; przychody 5 lat ≥ 8 %/rok i zysk netto 5 lat ≥ 8 %/rok. Pula **S** = wszystkie warunki; wariant **S-przychody** = bez warunku na zysk 5 lat. Testy: każdy warunek osobno i pula S vs reszta zbioru: nadwyżka 12 / 36 / 60 mies. nad medianą zbioru, bootstrap po latach startu 2012–2023, połowy 2012–17 / 2018–23.
- **Momentum:** zwrot ceny z 12 mies. ≥ +20 % (pełna skala z filmu) vs reszta zbioru — te same miary.
- **Model scoringowy (odpowiednik, wagi z filmu, bez strojenia):** w puli S percentyle: momentum 12 mies. 25 %, wycena (niskie P/E i P/S z ostatnich 12 mies.; strata = 0) 15 %, wzrost (przychody 3 i 5 lat, zysk 1 rok) 30 %, bezpieczeństwo (ROCE, quick ratio, niski dług ÷ kapitał, przepływy ÷ dług) 30 %; brak = 0,5.
- **Portfele (równe wagi, przegląd w styczniu, koszt 0,1 % obrotu, 2012-01 → 2026-09):** P1 = zasada z filmu: top 8 modelu, wymiana tylko spółek poza top 15; P2 = top 8 co roku bez histerezy; P3 = cała pula S równymi wagami; wszystkie dla S i S-przychody. Odniesienia: SPY, równe wagi całego zbioru. Portfel P „działa”, gdy w obu połowach 2012–18 i 2019–26 ma wyższy zwrot roczny niż SPY.
- **Koncentracja w sektorze:** sektor z najwyższą medianą momentum 12 mies. (min. 12 spółek) w styczniu: spółki tego sektora vs reszta zbioru, nadwyżka 12 / 36 / 60 mies. (czy „dominujący sektor” dalej prowadzi).
- Warunek „działa” dla cech i grup: nadwyżka po 36 lub 60 mies. > 0, przedział bootstrap bez 0 i dodatnia w obu połowach.

**Wynik etapu 120** (research/wyniki/r145_etap120.md): Pula S jest bardzo mała (0 spółek w 2012–14, 3–15 w 2015–18, 25–45 od 2020; portfele średnio 5 pozycji w pierwszych latach), bo 5-letnie dane SEC sięgają ok. 2015 — to ogranicza wiarygodność. Skaner: tylko „przepływy operacyjne ÷ dług ≥ 40 %” działa osobno po 60 mies. (+15,5 pp [+5,8; +22,5], obie połowy dodatnie); pula S-przychody po 60 mies. +30,1 pp [+15,8; +49,4] (połowy +6,8 / +32,0), po 12 i 36 mies. bez przewagi; pula S (6 warunków) po 60 mies. +25,3 [−6,2; +55,7], niepotwierdzona. Momentum ≥ +20 %: cały zbiór +1,4 pp / 12 mies., +2,4 / 36, 0 / 60 — bez przewagi; w pulach S / S-przychody ujemne po 12 mies. i nieistotne. Sektor z najwyższym momentum: +3,2 pp / 12 mies. [−0,0; +8,2], po 36 i 60 mies. bez przewagi (60 mies. połowy −24,3 / +19,5). Portfele (SPY 14,7 %; 2012–18 12,0 %, 2019–26 17,2 %): P1 film (S) 19,7 %, P2 (S) 22,3 % — „działają” formalnie (12,4 vs 12,0 oraz 26,7 / 32,0 vs 17,2), ale przewaga pochodzi z 2019–26 przy 5–45 spółkach w puli, w 2012–18 praktycznie remis; wersje S-przychody 14,5 / 16,4 / 15,0 — nie biją SPY w obu połowach; równe wagi całego zbioru 13,7 %. Obsunięcie top 8: −40…−46 % vs SPY −24 %. Wniosek: dająca się sprawdzić część strategii (jakość bilansu + wzrost + momentum) potwierdza się tylko częściowo; momentum samo nie działa; elementy kluczowe filmu (prognozy, rewizje, cele cenowe) są niesprawdzalne. Nic nie dodano na stronę.

## Etap 121 — „dobre fundamenty”: rosnące zarobki i sprzedaż + mały dług + duża wolna gotówka + rosnąca cena (protokół przed uruchomieniem, 2026-11-28)

Użytkownik: „sprawdź dobre fundamenty, czyli rosnące zarobki i sprzedaż, mały dług, duża wolna gotówka i rosnąca cena”. Tylko sprawdzenie — nic na stronę.
- **Definicje (styczeń każdego roku, top 500 USA PIT bez wykluczonych sektorów, starty 2012–2023, dane jak w etapie 113):** (R) wzrost: przychody 1 rok ≥ +5 % i zysk netto 1 rok ≥ +5 % i przychody 3 lata (CAGR) > 0; (D) mały dług: dług ÷ kapitał (D/E) od 0 do 0,5 (wariant D/E < 1); (G) duża wolna gotówka: marża FCF ≥ 10 % (wariant: marża FCF ≥ 10 % i gotówka netto > 0); (C) rosnąca cena: zwrot z 12 mies. ≥ +5 % (próg ze strony; wariant ≥ +20 %).
- **Testy:** każdy element osobno, R+D+G (bez ceny), R+D+G+C (pełny zestaw), warianty (D/E < 1; gotówka netto; C ≥ +20 %), oraz wkład ceny: R+D+G+C vs R+D+G bez C. Każdy: nadwyżka nad resztą zbioru po 12 / 36 / 60 mies. (mediana), bootstrap po latach startu, połowy 2012–17 / 2018–23 (60 mies.: 2012–16 / 2017–21). „Działa”: przedział bez 0 i obie połowy dodatnie po 36 lub 60 mies.
- **Portfele (równe wagi całej puli, przegląd w styczniu, koszt 0,1 % obrotu, 2012-01 → 2026-09):** pełny zestaw, zestaw bez ceny, zestaw z ceną ≥ +20 %; odniesienia SPY i równe wagi zbioru. Portfel „bije” rynek tylko, gdy w obu połowach 2012–18 i 2019–26 przewyższa SPY. Raportować liczbę spółek w puli w każdym roku (małe pule = małe zaufanie).

**Wynik etapu 121** (research/wyniki/r146_etap121.md): Elementy osobno (nadwyżka mediany grupa vs reszta): rosnące przychody i zysk +4,2 pp / 36 mies. [+0,2; +9,0] (obie połowy dodatnie); D/E ≤ 0,5 +3,0 / 36 i +6,2 / 60 (przedziały obejmują 0); marża FCF ≥ 10 % +10,5 pp / 60 mies. [+1,5; +18,9]; FCF ≥ 10 % z gotówką netto > 0 +24,6 pp / 60 mies. [+13,3; +39,9] (połowy +23,0 / +24,3) — najsilniejszy pojedynczy element; cena ≥ +5 % +6,5 / 36 [+0,0; +13,0], ≥ +20 % bez przewagi. Zestawy: R+D+G bez ceny +9,9 pp / 36 [+0,3; +21,3]; z ceną ≥ +5 % +12,0 [+8,0; +20,7] (obie połowy +21,6 / +10,7); z ceną ≥ +20 % +19,6 / 36 [+10,1; +28,4] i +35,2 / 60 [+5,9; +46,1], obie połowy dodatnie; R+D+GN (gotówka netto) bez ceny +14,7 / 36 [+6,8; +25,0], z ceną ≥ +5 % +17,4 [+13,2; +24,0]. Po roku żaden zestaw nie ma przewagi (−3,8…+3,0). Wkład ceny w puli R+D+G (≥ +5 % vs poniżej): +12,1 pp / 36 mies., przedział [−14,9; +22,1], po 60 mies. −4,3 — niepotwierdzony (pule 23–143 obserwacji). Portfele równych wag (SPY 14,7 %; pule 0–21 spółek, w latach bez spółek SPY): R+D+G 12,8 %, + cena ≥ +5 % 12,1 %, + cena ≥ +20 % 17,1 % (2012–18 17,0 vs 12,0; 2019–26 17,1 vs 17,2 — formalnie „nie” o 0,1 pp), R+D+GN+C5 15,8 %, R+D+GN bez ceny 16,8 % (jedyny bijący SPY w obu połowach: 15,6 / 17,8). Mediany pokazują przewagę, ale średnie portfele nie — zwroty są silnie skośne, pojedyncze duże straty w małych pulach. Nic nie dodano na stronę.

## Etap 122 — wśród dobrych spółek: która miara „oddawania kapitału akcjonariuszowi” wskazuje najwyższy zwrot dla posiadacza akcji (protokół przed uruchomieniem, 2026-11-28)

Użytkownik: „jak z pośród tych dobrych wybrać te, które mają największy potencjał oddania kapitału akcjonariuszowi, czyli dadzą najwięcej zarobić posiadaczowi akcji”. Test najpierw, na stronie tylko to, co się potwierdzi.
- **Pule „dobrych” (styczeń 2012–2023, top 500 USA PIT bez wykluczonych sektorów):** P1 = Siła finansowa ≥ 7; P2 = marża FCF ≥ 10 % przy gotówce netto > 0 (jak etap 121).
- **Miary (w obrębie puli, górna 1/3 po percentylu wobec reszty puli):** (a) stopa wypłat dla akcjonariuszy SY = (dywidendy + skup netto akcji z ostatniego roku obrotowego) ÷ kapitalizacja; (b) sam skup netto ÷ kapitalizacja; (c) sama dywidenda ÷ kapitalizacja; (d) zmiana liczby akcji w 3 lata (mniej = lepiej) i w 1 rok; (e) FCF ÷ kapitalizacja; (f) wypłaty ÷ FCF (przy FCF > 0); (g) złożone C1 = średni percentyl [SY, −zmiana akcji 3 l, stopa FCF]; (h) C2 = C1 + wzrost przychodów 3 l (CAGR) — „powód do zarobku” (wypłaty + brak rozwodnienia + wzrost). Dodatkowo prosta reguła: „wypłaca (SY > 0) i nie rozwadnia (akcje 3 l ≤ 0)” vs reszta puli.
- **Testy:** nadwyżka mediany zwrotu po 12 / 36 / 60 mies. (grupa vs reszta puli), bootstrap po latach startu, połowy 2012–17 / 2018–23 (60 mies.: 2012–16 / 2017–21). „Działa”: po 36 lub 60 mies. przedział bez 0 i obie połowy dodatnie. Liczba testów ~36, więc wyniki traktować ostrożnie (żadnych dopasowań progów po fakcie).
- **Portfele (równe wagi, przegląd w styczniu, koszt 0,1 % obrotu, 2012-01 → 2026-09):** top 10 w P1 według SY, C1, C2; odniesienia: cała P1 równymi wagami, SPY. Portfel „działa”, gdy bije SPY w 2012–18 i 2019–26 oraz bije całą P1.

**Wynik etapu 122** (research/wyniki/r147_etap122.md): Żadna miara nie spełniła warunku „działa” (przedział bez 0 i obie połowy dodatnie po 36 / 60 mies.) w żadnej z dwóch pul. Wśród spółek z Siłą ≥ 7 (P1, 8–13 spółek w styczniu, 0–20 w pierwszych latach): wypłaty ÷ kapitalizacja −12,8 pp / 36 mies. [−22,0; +2,6]; stopa FCF −13,0 / 36 [−32,8; −2,5] i −30,4 / 60 (wysoka stopa FCF = gorzej); mniej akcji w 3 lata +44,3 pp / 60 mies. [+8,2; +110,3], ale tylko 18 obserwacji i połowa pusta (NaN) — niewiarygodne. Wśród FCF ≥ 10 % z gotówką netto (P2): wypłaty −0,2 / 36, skup −4,6, dywidenda +8,5 [−0,4; +15,9], mniej akcji w 3 lata −11,6 [−21,0; −0,8] (gorzej), stopa FCF −24,8 / 60 [−52,4; +1,6], wypłaty ÷ FCF +16,4 / 60 [−8,1; +28,9]; złożone C1 −9,4 / 36, C2 −9,2 / 36; „wypłaca i nie rozwadnia” −8,4 / 36. Portfele top 10 (równe wagi): P1 wg SY 13,8 %, C1 14,1 %, C2 17,3 % vs cała P1 17,7 % i SPY 14,7 %; P2 wg SY 18,2 %, C1 16,4 %, C2 22,3 % (2012–18 13,2 %, 2019–26 31,0 %) vs cała P2 16,4 % (14,0 / 18,5 %); C2 w P2 to jedyny wynik ponad pulę, ale w teście górnej 1/3 ta sama miara wychodzi ujemnie (−9…−15 pp), a portfel to 1 z 9 sprawdzeń bez przedziału niepewności — traktowane jako szum. Wniosek: przewagę dają same cechy jakości (pula), a wewnątrz puli wyższe wypłaty, skup, dywidenda, niskie rozwodnienie i wysoka stopa FCF nie wskazują lepszego zwrotu; wysoka stopa FCF i wysoka stopa dywidendy to często spółki o niskim wzroście. Nic nie dodano na stronę.

## Etap 123 — test prostego widoku „zarabia / bezpieczna / akcjonariusz zarabia” (protokół przed uruchomieniem, 2026-11-28)

Użytkownik: „spółka zarabia, oddaje akcjonariuszom i stara się pozyskać nowych… musi stać za tym jakość firmy, że inni chcą jej akcje … ma być proste”. Prosty widok na karcie (3 światła) nie był dotąd testowany na zwrotach — sprawdzam go tak, jak działa na stronie.
- **Światła (styczeń 2012–2023, top 500 USA PIT bez wykluczonych sektorów):** S1 zarabia = marża netto > 0 i marża FCF ≥ 10 %; S2 bezpieczna = gotówka netto > 0 lub D/E ≤ 0,5; S3 akcjonariusz zarabia = z testów [wypłaty (dywidendy + skup netto) > 0; liczba akcji 3 l ≤ +1 %; cena z 5 lat > 0] min. 2 znane i wszystkie znane spełnione.
- **Grupy:** A = S1 + S2 + S3 (3 zielone); B = A + przychody 3 l (CAGR) ≥ 5 % („inni chcą akcji” = rośnie); C = tylko S1 + S2 (bez światła akcjonariusza); D = tylko S3; E = S1 + S2 + wzrost przychodów 3 l ≥ 5 % (bez S3). Odniesienie: reszta zbioru z danymi.
- **Testy:** nadwyżka mediany zwrotu po 12 / 36 / 60 mies., bootstrap po latach startu, połowy 2012–17 / 2018–23 (60 mies.: 2012–16 / 2017–21); „działa” = przedział bez 0 i obie połowy dodatnie po 36 lub 60 mies. Dodatkowo portfele równych wag całej grupy (przegląd w styczniu, koszt 0,1 %, 2012-01 → 2026-09) vs SPY i vs równe wagi zbioru; liczba spółek w grupie w każdym styczniu.

**Wynik etapu 123** (research/wyniki/r148_etap123.md): Światło „akcjonariusz zarabia” (wypłaty > 0, liczba akcji 3 l ≤ +1 %, cena 5 l > 0) samodzielnie jest ZŁE: −8,7 pp / 60 mies. [−19,4; −0,5], −4,7 / 36 [−9,3; −0,3], −1,4 / 12; dołożone do „zarabia + bezpieczna” nic nie wnosi (A: −1,8 pp / 36 [−8,2; +5,8], +9,3 / 60 [−8,9; +30,4]). „Zarabia + bezpieczna” (marża netto > 0, FCF ≥ 10 %, gotówka netto lub D/E ≤ 0,5): +18,0 pp / 60 mies. [+8,5; +29,4] (połowy +20,0 / +16,1) — działa; po dodaniu wzrostu przychodów 3 l ≥ 5 %/rok (E): +27,6 pp / 60 [+5,3; +46,5] (połowy +46,9 / +17,2), +5,1 / 36 [−0,3; +11,6]; liczebność E 1–64 spółek (1 w 2012, od 2014 ≥ 9). Portfele równych wag (SPY 14,7 %; 2012–18 12,0 %, 2019–26 17,2 %): C (zarabia + bezpieczna) 15,1 % (12,5 / 17,5 — bije SPY w obu połowach, 65 spółek), A (3 zielone z akcjonariuszem) 16,1 % (10,0 / 21,8), E 13,1 %, B 13,4 %, D 14,0 %. Wniosek: dla posiadacza akcji liczy się, że firma zarabia gotówkę i jest bezpieczna (i rośnie), a nie to, ile i jak wypłaca; „cena rośnie 5 lat” i wypłaty jako kryterium wyboru wskazują słabsze spółki. Na karcie werdykt oparto na zarabia + bezpieczna + rośnie (przychody 3 l ≥ 5 %/rok); wypłaty / akcje / cena zostały jako kafel informacyjny.

## Etap 124 — „kupuj firmy z największą sprzedażą i największym FCF” (protokół przed uruchomieniem, 2026-11-28)

Użytkownik: „sprawdź firmy z największą sprzedażą i największym FCF, te kupuje”. Test przed czymkolwiek na stronie.
- **Cechy (styczeń 2012–2026, top 500 USA PIT bez wykluczonych sektorów):** sprzedaż = kapitalizacja ÷ P/S (przychody 12 m); FCF = marża FCF × sprzedaż (wartości bezwzględne w USD); FCF ≤ 0 wyklucza z rankingu FCF. Wynik łączny SF = średni percentyl [sprzedaż, FCF] w zbiorze.
- **Testy grup (starty 2012–2023, nadwyżka mediany po 12 / 36 / 60 mies., bootstrap po latach, połowy 2012–17 / 2018–23, „działa” = przedział bez 0 i obie połowy dodatnie po 36 lub 60 mies.):** górny decyl i górna 1/5 według: sprzedaży, FCF, SF, marży FCF (porównawczo) vs reszta zbioru z danymi.
- **Portfele równych wag (przegląd w styczniu, koszt 0,1 %, 2012-01 → 2026-09), top 10 i top 20:** (a) wg sprzedaży, (b) wg FCF, (c) wg SF, (d) wg marży FCF (FCF > 0), (e) wg kapitalizacji (odniesienie, etap 106), (f) wg FCF wśród spółek z gotówką netto > 0. Odniesienia: SPY, równe wagi zbioru. Portfel „działa”, gdy w obu połowach 2012–18 i 2019–26 bije SPY i równe wagi zbioru.

**Wynik etapu 124** (research/wyniki/r149_etap124.md): Kwotowa sprzedaż i kwotowy FCF (też łącznie, SF) NIE wskazują lepszych spółek: górny decyl / górna 1/5 vs reszta zbioru po 36 i 60 mies. od −4,4 do +3,6 pp, wszystkie przedziały obejmują 0 (np. FCF kwota, górna 1/5: +2,7 / 36 [−3,6; +8,8]; sprzedaż, górny decyl: −1,9 / 36 [−8,7; +7,8]). Dla porównania marża FCF działa wyraźnie: górny decyl +14,5 pp / 36 mies. [+8,0; +22,3] i +44,9 / 60 [+30,6; +56,9], górna 1/5 +12,2 / 36 i +34,5 / 60, obie połowy dodatnie. Portfele równych wag (SPY 14,7 %, zbiór 13,7 %): top 10 wg sprzedaży 14,0 %, wg FCF 14,0 %, wg SF 15,8 % (14,2 / 17,3 — jedyny top 10 bijący SPY i zbiór w obu połowach), wg marży FCF 13,2 %, wg kapitalizacji 20,1 % (26,6 % w 2019–26, obsunięcie −36 %); top 20 wg sprzedaży 13,9 %, wg FCF 15,1 %, wg SF 13,4 %, wg marży FCF 14,0 %, wg kapitalizacji 16,9 %, wg FCF wśród spółek z gotówką netto 17,0 % (14,4 / 19,3). Wyniki portfeli są niespójne między top 10 i top 20 (SF: 15,8 vs 13,4 %; FCF: 14,0 vs 15,1 %) — szum małych próbek i epoki dużych spółek technologicznych (2019–26), bez potwierdzenia w testach grup. Wniosek: sama wielkość (sprzedaż, kwota FCF) nie jest przewagą; liczy się marża FCF (ile z przychodów zostaje jako gotówka). Nic nie dodano na stronę.

## Etap 125 — FCF do wszystkich zobowiązań (protokół przed uruchomieniem, 2026-11-28)

Użytkownik: „firma zarabia więcej niż zobowiązania wszelkie … sprawdź to FCF do wszystkich zobowiązań”. Dotąd mieliśmy tylko przepływy operacyjne ÷ dług (+15,5 pp / 60 mies.) i zobowiązania ÷ kapitał (Buffett).
- **Miary (styczeń 2012–2023, top 500 USA PIT bez wykluczonych sektorów):** LB = zobowiązania ogółem na koniec ostatniego roku obrotowego (tag Liabilities; brak → aktywa − kapitał własny); FCF/LB = (przepływy operacyjne − nakłady) ostatniego roku ÷ LB; OCF/LB = przepływy operacyjne ÷ LB (wariant). Wymagane LB > 0.
- **Przedziały FCF/LB (zależność dawka–efekt):** ≤ 0; (0; 10 %]; (10; 20 %]; (20; 40 %]; > 40 % — każdy vs reszta zbioru z danymi. Progi: FCF/LB ≥ 10 %, ≥ 20 %, ≥ 40 % oraz OCF/LB ≥ 20 % vs reszta; warianty z dodatkowym warunkiem wzrostu przychodów 3 l ≥ 5 %/rok.
- **Testy:** nadwyżka mediany zwrotu po 12 / 36 / 60 mies., bootstrap po latach startu, połowy 2012–17 / 2018–23 (60 mies.: 2012–16 / 2017–21); „działa” = przedział bez 0 i obie połowy dodatnie po 36 lub 60 mies. Portfele równych wag (przegląd w styczniu, koszt 0,1 %, 2012-01 → 2026-09) dla FCF/LB ≥ 20 % oraz ≥ 20 % + wzrost vs SPY i równe wagi zbioru.

**Wynik etapu 125** (research/wyniki/r150_etap125.md): FCF/LB ≤ 0 (firma nie generuje wolnej gotówki) jest wyraźnie złe: −14,7 pp / 12 mies. [−20,2; −3,7], −27,7 pp / 60 mies. [−43,9; −3,4], obie połowy ujemne. Zależność dawka–efekt po 60 mies. (każdy przedział vs reszta): (0; 10 %] −4,9, (10; 20 %] −1,6, (20; 40 %] +5,7, > 40 % +25,8 [+6,6; +47,6] (połowy +6,6 / +47,8) — rośnie, ale dopiero od 20 %, wyraźnie od 40 %. Progi: FCF/LB ≥ 10 % +10,2 pp / 60 [+2,3; +19,1] (połowy +1,1 / +18,2), ≥ 20 % +14,2 / 60 [+4,0; +24,0], ≥ 40 % +25,8 / 60 [+7,4; +47,7]; po 12 i 36 mies. przedziały obejmują 0 (np. ≥ 20 %: +5,0 / 36 [−0,5; +12,5]). OCF/LB ≥ 20 % +9,6 / 60 [−0,4; +21,3] (niepotwierdzone). Z dodanym wzrostem przychodów ≥ 5 %/rok: FCF/LB ≥ 20 % +16,8 / 60 [+0,3; +37,2], ≥ 40 % +37,7 / 60 [−1,7; +53,1] (niepotwierdzone). Portfele równych wag (SPY 14,7 %): FCF/LB ≥ 10 % 13,7 %, ≥ 20 % 14,9 % (11,5 / 18,0), ≥ 40 % 14,7 % (8,9 / 20,2), ≥ 20 % + wzrost 13,9 % — żaden nie bije SPY w obu połowach. Wniosek: FCF ÷ wszystkie zobowiązania działa jako sygnał 5-letni (zwłaszcza > 40 %) i wyraźnie odrzuca spółki bez wolnej gotówki, ale jest słabszy niż marża FCF (górny decyl +44,9 pp / 60 mies.) i zestaw zarabia + bezpieczna + rośnie (+27,6); nic nie dodano na stronę.

## Etap 126 — ranking WEWNĄTRZ spółek, które przeszły 3 światła (zarabia + bezpieczna + rośnie) (protokół przed uruchomieniem, 2026-11-28)

Użytkownik: „mamy filtr początkowy w 3 krokach; potem musimy z tych wybranych odnieść się do reszty wybranych, żeby wiedzieć, co jest najlepsze, a co najgorsze z tych już spełniających 3 karty”. Test najpierw, na stronie tylko to, co się potwierdzi.
- **Pule (styczeń 2012–2023, top 500 USA PIT bez wykluczonych sektorów):** PE = marża netto > 0 i marża FCF ≥ 10 % i (gotówka netto > 0 lub D/E ≤ 0,5) i przychody 3 l ≥ 5 %/rok (3 światła z karty; stage 123: E); PC = bez warunku wzrostu (większa próba: „zarabia + bezpieczna”).
- **Miary rankingu w puli (górna 1/3 po percentylu wobec reszty puli, wyższe = lepiej, chyba że zaznaczono):** (1) marża FCF; (2) FCF ÷ zobowiązania ogółem (jak etap 125); (3) wzrost przychodów 3 l (CAGR); (4) ROCE; (5) ocena Siła finansowa (0–10); (6) marża netto; (7) niskie D/E (mniej = lepiej); (8) wzrost zysku netto 1 r; (9) złożone Q = średni percentyl [marża FCF, FCF ÷ zobowiązania, wzrost przychodów 3 l, ROCE]; (10) złożone Q2 = średni percentyl [Q, Siła]. Brak miary = poza testem tej miary.
- **Testy:** nadwyżka mediany zwrotu po 12 / 36 / 60 mies. (górna 1/3 vs reszta puli), bootstrap po latach startu, połowy 2012–17 / 2018–23 (60 mies.: 2012–16 / 2017–21); „działa” = przedział bez 0 i obie połowy dodatnie po 36 lub 60 mies. Liczba testów ~60 — traktować ostrożnie, bez zmiany progów po fakcie.
- **Portfele (równe wagi, przegląd w styczniu, koszt 0,1 %, 2012-01 → 2026-09):** top 5 i top 10 według Q i Q2 w puli PC (min. 10 spółek w styczniu, inaczej poza); odniesienia: cała pula PC równymi wagami, SPY.

**Wynik etapu 126** (research/wyniki/r151_etap126.md): Pule w styczniu: PC (zarabia + bezpieczna) 23–94 spółek, PE (3 światła) 1 (2012), 9–64 później. Wewnątrz PC (górna 1/3 miary vs reszta puli; 36 / 60 mies.): marża FCF +17,5 [+9,9; +22,7] / +43,2 [+29,4; +59,0]; marża netto +11,8 [+6,5; +20,3] / +40,6 [+23,6; +53,9]; FCF ÷ zobowiązania ogółem +9,5 [−1,7; +22,5] / +36,8 [+15,6; +64,6]; Siła finansowa +15,5 [+6,3; +25,5] / +38,4 [+9,5; +61,5]; złożone Q +18,7 [+5,5; +27,3] / +49,3 [+11,5; +67,3]; złożone Q2 +19,5 [+7,4; +29,7] / +39,6 [+4,2; +66,0] — wszystkie z obiema połowami dodatnimi. Nie wskazują: wzrost przychodów 3 l (−5,9 / +1,7), ROCE (+4,8 / −3,9), niskie D/E (+3,0 / −2,1); wzrost zysku netto 1 r wręcz gorzej (−6,4 [−14,1; −1,2] / −26,7 [−43,0; −0,3]). Wewnątrz PE (mniej obserwacji): marża FCF +26,6 / +44,9 (obie połowy dodatnie), marża netto +29,3 / 60, Q +53,7 / 60; reszta bez potwierdzenia. Portfele równych wag (SPY 14,7 %; cała PC 15,1 %: 12,5 / 17,5): top 10 wg Q 18,6 % (12,3 / 24,5), top 10 wg Q2 17,9 % (8,4 / 27,2), top 5 wg Q 16,6 %, top 10 wg marży FCF 16,2 %; w PE top 10 wg Q2 21,2 % (15,6 / 26,4), obsunięcia −30…−35 %. Ranking Q2 (średnia z marży FCF, FCF ÷ zobowiązań, wzrostu przychodów, ROCE oraz Siły) wskazuje lepsze spółki wewnątrz puli niż losowy wybór, ale pojedyncze portfele top 5 / 10 w pierwszej połowie (2012–18) nie biją puli. Na stronie: przycisk filtruje spółki spełniające 3 światła i sortuje wg Q2 (🏁 miejsce).

## Etap 127 — strategia „wartość + jakość + wzrost + momentum” z opisu InvestingPro (protokół przed uruchomieniem, 2026-11-29)

Użytkownik wkleił opis 12 kroków modelu (uniwersum → wartość → porównanie w sektorze → jakość → wzrost → momentum → wynik łączny z przykładowymi wagami wartość 35 % / jakość 25 % / wzrost 20 % / momentum 15 % / ryzyko 5 % → top 20 spółek równymi wagami → przegląd co miesiąc) i prosty sposób ręcznego odtworzenia (kapitalizacja > 1 mld, dodatni zysk, P/E poniżej średniej branży, stopa FCF > 5 %, dodatni wzrost, bez nadmiernego długu, filtr momentum, ranking, 10–20 spółek). Tylko sprawdzenie, nic na stronę. Wagi z artykułu są „ilustracją”, więc to test pomysłu, a nie tego produktu. Odstępstwa: przegląd raz w roku w styczniu (cechy roczne), prognozy analityków, rewizje i Fair Value niedostępne (zastępuje przeszłość), „branża” = sektor.
- **Uniwersum (styczeń 2012–2026, top 500 USA PIT bez wykluczonych sektorów):** kwalifikuje się spółka z P/E > 0, marżą FCF > 0 i D/E < 2 (usunięcie skrajnego zagrożenia).
- **Czynniki (percentyl; wartość liczona w obrębie sektora, gdy ≥ 6 spółek, inaczej w zbiorze):** wartość = średnia z [niskie P/E, niskie P/S, stopa FCF, niski P/B, niski EV/przychody]; jakość = [ROCE, ROE, marża FCF, niskie D/E, quick ratio]; wzrost = [przychody 3 l, przychody 1 r, zysk 1 r]; momentum = [zwrot 12−1 mies., 6 mies.]; ryzyko = [niska zmienność 12 m, niskie D/E]; brak = pomijany (min. 3 czynniki).
- **Wyniki łączne:** W = 0,35 wartość + 0,25 jakość + 0,20 wzrost + 0,15 momentum + 0,05 ryzyko (wagi z artykułu); J = 0,60 jakość + 0,20 wzrost + 0,20 momentum (nasze wnioski z etapów 117–118, bez wartości).
- **Portfele równych wag, top 20, przegląd w styczniu, koszt 0,1 %, 2012-01 → 2026-09:** (1) W (cały model), (2) HF = prosta replika: kwalifikacja + P/E poniżej mediany sektora + stopa FCF > 5 % + wzrost przychodów lub zysku > 0 + D/E < 1 + zwrot 12 mies. > 0, ranking wg W, do 20 spółek, (3) J, (4) tylko jakość (Q), (5) tylko wartość (V). Odniesienia: SPY, równe wagi zbioru. „Działa”: bije SPY i zbiór w obu połowach 2012–18 i 2019–26.
- **Testy czynników:** górna 1/5 każdego czynnika (wartość, jakość, wzrost, momentum, ryzyko) vs reszta kwalifikowanych: nadwyżka mediany po 12 / 36 / 60 mies., bootstrap po latach, połowy 2012–17 / 2018–23; „działa” = przedział bez 0 i obie połowy dodatnie po 36 lub 60 mies.

## Etap 128 — „dokładne progi” z drugiej części opisu InvestingPro: 100-punktowa skala, wejście ≥ 70, wyjście < 60 (protokół przed uruchomieniem, 2026-11-29)

Użytkownik wkleił drugą część opisu: konkretne przedziały punktowe (wartość 35, jakość 25, wzrost 20, momentum 15, ryzyko 5 = 100), pierwszy filtr (kapitalizacja > 1 mld, P/E 0–15, P/B < 3, stopa FCF > 5 %, przychody rosną, D/E < 1), wejście ≥ 70 pkt (pewniej ≥ 80), wyjście < 60. Artykuł sam zaznacza, że to przybliżenie edukacyjne, nie oficjalna formuła. Tylko sprawdzenie, nic na stronę. Etap 127 testuje wersję percentylową z wagami 35/25/20/15/5; ten etap odtwarza progi punktowe dosłownie.
- **Punktacja (styczeń 2012–2026, top 500 USA PIT bez wykluczonych sektorów; dane tylko historyczne):** wartość: P/E (< 8: 10, 8–12: 8, 12–16: 6, 16–22: 3, > 22 lub strata: 0) + stopa FCF (> 10 %: 10, 7,5–10: 8, 5–7,5: 6, 2,5–5: 3, < 2,5: 0) + P/B (< 1: 5, 1–2: 4, 2–3: 2, > 3: 0); suma maks. 25 (artykuł podaje 35, więc skaluję × 35/25). Jakość: D/E (< 0,25: 8, 0,25–0,5: 6, 0,5–1: 4, 1–2: 2, > 2: 0) + FCF dodatni w każdym z 4 ostatnich lat obrotowych 6 + FCF ≥ 80 % zysku netto 5 + ROCE > 10 % (zamiast ROIC) 4 + current ratio > 1 („brak ostrzeżenia bilansu”) 2; maks. 25. Wzrost: przychody 3 l CAGR (> 15 %: 8, 5–15: 6, 0–5: 3, < 0: 0) + wzrost zysku netto 1 r (te same przedziały); rewizje prognoz niedostępne (0), suma maks. 16, skaluję × 20/16. Momentum (miesięczne zamknięcia: SMA 10 mies. ≈ 200 dni, SMA 3 mies. ≈ 50 dni): cena > SMA 10 mies. 4, cena > SMA 3 mies. 3, zwrot 6 mies. > 0: 3, zwrot 6 mies. powyżej mediany sektora 3, zwrot 3 mies. powyżej mediany sektora 2 (zamiast „siła względna rośnie”); maks. 15. Ryzyko i katalizator niedostępne → stała 3 (nie wpływa na kolejność). Wynik 0–100.
- **Grupy (styczeń każdego roku; kwalifikacja: P/E > 0, marża FCF > 0, D/E < 2):** ≥ 80, ≥ 70 (wejście), 60–69 („tylko obserwacja”), < 60 (wyjście); pierwszy filtr artykułu (P/E 0–15, P/B < 3, stopa FCF > 5 %, przychody rosną, D/E < 1). Test: grupa vs reszta kwalifikowanych, nadwyżka mediany po 12 / 36 / 60 mies., bootstrap po latach startu, połowy 2012–17 / 2018–23; „działa” = przedział bez 0 i obie połowy dodatnie po 36 lub 60 mies.
- **Portfele równych wag (przegląd w styczniu, koszt 0,1 %, 2012-01 → 2026-09):** wynik ≥ 70 (max 20 najwyższych), wynik ≥ 80, pierwszy filtr artykułu (max 20 wg wyniku), same czynniki: tylko wartość (≥ 20 pkt z 35). Odniesienia: SPY, równe wagi kwalifikowanych. Portfel „działa”, gdy w obu połowach 2012–18 i 2019–26 bije SPY i zbiór.

**Wynik etapu 127** (research/wyniki/r152_etap127.md; w pierwszym przebiegu odwrócony był kierunek P/B — przebieg zatrzymany przed odczytem wyników i powtórzony po poprawce): Kwalifikowanych 55–187 w styczniu. Górna 1/5 czynnika vs reszta kwalifikowanych (36 / 60 mies.): jakość +18,3 [+9,7; +28,0] / +36,5 [+25,3; +51,0] (obie połowy dodatnie — jedyny działający czynnik); wartość −0,9 [−9,5; +7,3] / +2,8; wzrost −5,9 / −10,5; momentum +0,8 / +2,4; ryzyko (niska zmienność, niski dług) −5,3 / −11,2; wynik łączny W (35/25/20/15/5) +1,8 [−4,4; +11,2] / +5,3 [−7,1; +16,2] — bez przewagi; wynik J (60 % jakość, 20 % wzrost, 20 % momentum) +12,6 [+2,3; +22,4] / +21,2 (po 60 mies. pierwsza połowa −2,1). Portfele równych wag, top 20 (SPY 14,7 %, kwalifikowani 13,6 %): W 12,1 % (10,4 / 13,5), prosta replika HF 11,4 % (13,4 / 9,6), J 17,3 % (11,2 / 22,9), tylko jakość 16,8 % (10,1 / 23,2), tylko wartość 10,7 % (11,5 / 10,1); żaden nie bije SPY i zbioru w obu połowach. **Wynik etapu 128** (research/wyniki/r153_etap128.md): punktacja 0–100 z progami z artykułu (mediana ok. 52, p90 ok. 63–70; 2–12 spółek ≥ 70 w styczniu, 0–3 ≥ 80): wynik ≥ 70 −9,8 pp / 36 mies. [−18,7; +1,3] i −5,8 / 60; ≥ 80 (11 obserwacji) −18,7 [−42,6; −3,5]; „obserwacja” 60–69 −0,9 / −12,0; < 60 (wyjście) +2,0 / +11,4; pierwszy filtr artykułu −1,3 / +2,9 (4–7 spółek rocznie); sama wartość (≥ 25 pkt z 35) −13,6 [−24,5; −2,5] / −33,0, obie połowy ujemne; samą jakość (≥ 18 z 25) +1,3 / +5,9, wzrost +1,3 / +2,6, momentum −0,3 / +8,4 (bez potwierdzenia). Portfele (SPY 14,7 %): ≥ 70 do 20 spółek 8,3 % (średnio 6 spółek), ≥ 80 5,1 % (1 spółka, obsunięcie −75 %), pierwszy filtr 11,6 %, top 20 wg samej wartości 11,0 %. Wniosek: opisana receptura „wartość 35 % + jakość + wzrost + momentum”, w wersji z wagami i w wersji z progami punktowymi, nie bije rynku na naszych danych; ciężar wartości ją osłabia (wartość sama −13,6 pp / 36 mies.), a jakość jest jedynym czynnikiem z przewagą (+18 / +36 pp). Zastrzeżenia: nie mamy rewizji prognoz, Fair Value, katalizatorów ani przeglądu co miesiąc; „branża” = sektor; test dotyczy 500 największych spółek USA; artykuł sam nazywa schemat edukacyjnym przybliżeniem, więc wynik nie dotyczy produktu InvestingPro. Nic nie dodano na stronę.

## Etap 129 — który czynnik działał w ostatnich 10 latach: jakość, wartość, wzrost, momentum, niska zmienność (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „ostatnie 10 lat — co bardziej działa: jakość, wartość, momentum, czy coś innego?”. Te same czynniki co etap 127 (percentyle; wartość w sektorze), ale tylko okres od 2016: starty w styczniu 2016–2023 dla testów grup, portfele top 20 równych wag z przeglądem w styczniu liczone od 2016-01 do 2026-09. Dodatkowe czynniki „coś innego”: marża FCF, wzrost przychodów 3 l, ROCE, mała kapitalizacja (niższa połowa kapitalizacji), niska zmienność. Tylko sprawdzenie, nic na stronie.
- Testy grup: górna 1/5 czynnika vs reszta kwalifikowanych (P/E > 0, marża FCF > 0, D/E < 2), nadwyżka mediany po 12 / 36 mies., bootstrap po latach startu (przy tak krótkim okresie przedziały są szerokie; połowy pomijam).
- Portfele top 20, przegląd w styczniu, koszt 0,1 %: zwrot roczny 2016-01 → 2026-09, podział 2016–20 i 2021–26, obsunięcie; odniesienia: SPY, równe wagi kwalifikowanych.

**Wynik etapu 129** (research/wyniki/r154_etap129.md): Starty 2016–2023 (przedziały szerokie). Górna 1/5 czynnika vs reszta kwalifikowanych po 36 mies.: jakość +27,4 pp [+18,5; +37,0] (istotna), marża FCF +16,1 [+6,9; +26,1] (istotna), ryzyko (niska zmienność + niski dług) +3,3 [−4,5; +10,8] (po 12 mies. +5,9 [+0,3; +10,9]), ROCE +10,0 [−5,5; +22,2], wartość −4,7 [−19,2; +2,3], wzrost −1,2, wzrost przychodów −1,2, momentum −2,5 [−11,5; +6,6], niska zmienność −10,8 [−23,1; +4,3], mała kapitalizacja −9,1 [−15,1; −1,4] (ujemna). Portfele top 20 równych wag 2016-01 → 2026-09 (SPY 15,6 % rocznie; 16,0 % w 2016–20, 15,2 % w 2021–26; kwalifikowani 14,0 %): niska zmienność 24,4 % (19,3 / 29,2), momentum 21,6 % (21,3 / 21,8), jakość 20,8 % (24,8 / 17,4), ryzyko 18,7 %, wzrost 16,4 %, marża FCF 16,2 %, wzrost przychodów 14,4 %, ROCE 14,4 %, mała kapitalizacja 14,1 %, wartość 9,6 % (najgorsza; 11,1 / 8,3). Wniosek: jedyny czynnik z potwierdzeniem w teście grup i w portfelu w obu podokresach to jakość (z marżą FCF); wartość działała najgorzej; momentum i niska zmienność dały wysokie wyniki portfeli top 20, ale testu grup (mediana vs reszta) nie potwierdzają — możliwa koncentracja / szczęście okresu (8 startów, nakładające się okna, era dużych spółek technologicznych). Nic nie dodano na stronę.

## Etap 130 — WSZYSTKIE wskaźniki jakości firmy a zwrot w następnych 5 latach (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „weź wszystkie parametry jakościowe, jakie możesz, i sprawdź, jak wpływają na zwroty z następnych 5 lat; nie pomijaj żadnego, bo widziałem, że część pomijasz”. Dotąd testowałem wybrane cechy (etapy 79, 111, 117, 121–126); ten etap zbiera KAŻDY wskaźnik jakości, który da się policzyć z naszych danych historycznych, i testuje wszystkie tym samym protokołem. Tylko sprawdzenie, nic na stronie.
- **Cechy** (styczeń 2012–2021, top 500 USA PIT bez wykluczonych sektorów; kierunek „wyżej = lepsza jakość”, odwrócony tam, gdzie mniej = lepiej): *marże i trend marż* (brutto, operacyjna, netto, FCF, zmiana marży brutto 3 l, operacyjnej 1 r i 3 l); *zwroty z kapitału* (ROE, ROA, ROCE, lata wysokiego ROIC, zmiana ROE 3 l, rentowność brutto aktywów); *jakość przepływów* (FCF ÷ zysk, FCF 4 lata dodatni, FCF ÷ zysk netto roczny, accruals, capex ÷ przychody, capex ÷ przepływy operacyjne, capex ÷ zysk, przepływy operacyjne ÷ dług); *bilans* (D/E, dług ÷ aktywa, current ratio, quick ratio, gotówka netto ÷ kapitalizacja, gotówka ÷ aktywa, FCF ÷ zobowiązania ogółem, pokrycie odsetek zyskiem operacyjnym, odsetki ÷ zysk operacyjny, dług długoterminowy ÷ zysk); *stabilność i wzrost jakościowy* (lata przychodów > 10 %, lata wzrostu zysku, najgorszy rok przychodów, zmienność wzrostu przychodów, zmienność zysku, spadek przychodów 5 l, EPS rośnie 4 z 5 i 9 z 10 lat, dźwignia operacyjna, wzrost przychodów 1 r / 3 l / 5 l, wzrost zysku 1 r / 3 l / 5 l, przyspieszenie przychodów i zysku); *efektywność* (zapasy ÷ przychody, wzrost aktywów 1 r, wzrost kapitału 3 l); *akcjonariusz* (zmiana liczby akcji 1 r i 3 l, skup netto ÷ kapitalizacja, dywidenda płacona); *reguły Buffetta* (marża brutto > 40 %, marża netto > 20 %, EPS, skorygowany D/E, odsetki, dług ≤ 4× zysk, SG&A ÷ zysk brutto, liczba spełnionych z 8); *złożone* (Siła, Jakość 7/7 liczba, F-score Piotroskiego przybliżony z 8 testów dostępnych w danych). Cechy cenowe (zmienność ceny) dołączam kontrolnie.
- **Test:** dla każdej cechy: średni IC (korelacja rangowa Spearmana cechy ze zwrotem po 60 mies.) po startach w styczniu 2012–2021, bootstrap po latach startu, IC w połowach 2012–16 / 2017–21, nadwyżka mediany górnej 1/5 nad dolną 1/5 po 60 mies., liczba obserwacji; oraz IC wewnątrz spółek z Siłą ≥ 6 („co dodaje ponad Siłę”). „Potwierdzona” = przedział IC bez 0 i obie połowy dodatnie i górna 1/5 lepsza od dolnej 1/5. Pełna tabela wszystkich cech (bez pomijania) w wynikach.
- Liczba testów ~80 — kilka „istotnych” może być przypadkiem; patrzymy na spójność w połowach i grupach.

## Etap 131 — scoring z cech o mocnym IC (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „zbuduj scoring na podstawie tego co odkryłeś co działa, co ma mocne IC, i tyle”. Reguła doboru ustalona z góry i stosowana TYLKO na starach 2012–2016 (odkrywanie): do scoringu wchodzą cechy z etapu 130, które jednocześnie (a) mamy w danych strony (marża brutto / operacyjna / netto / FCF, gotówka netto ÷ kapitalizacja, SG&A ÷ zysk brutto, capex ÷ zysk, dług LT ÷ zysk, lata przychodów > 10 %, zmiana akcji 3 l, wzrost kapitału 3 l, quick ratio), (b) mają IC ≥ 0,10 w 2012–16 (kierunek jak na stronie). Score = średni percentyl wybranych cech (brak = 0,5), wszystkie wagi równe. Sprawdzenie na startach 2017–2021 (holdout, 60 mies.): IC, nadwyżka mediany górnej 1/5 nad resztą, średni zwrot 5-letni 20 najwyższych / rok startu vs wszystkie i vs obecna „Ogólna” (Siła + SG&A + capex) i vs sama Siła. Kryterium: nowy score ma być ≥ obecnej Ogólnej w IC holdoutu i w górnej 1/5; w przeciwnym razie strona zostaje przy obecnej Ogólnej.

## Etap 132 — co działało w ostatnich 5 i 3 latach (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „sprawdź teraz ostatnie 5 lat i 3 lata co działało”. Dane do 2026-11. Okno „5 lat”: start w styczniu 2021 i 2022, zwrot roczny do ostatniego notowania (5,8 i 4,8 l.); okno „3 lata”: start w styczniu 2023 i 2024 (3,8 i 2,8 l.). Zwrot roczny = (cena końcowa ÷ cena startowa)^(1/lata) − 1, cena końcowa = ostatnia znana cena spółki (wycofane spółki liczone do ostatniego notowania). Zbiór: top 500 USA PIT bez wykluczonych sektorów (jak etapy 111–131). Cechy: WSZYSTKIE z etapu 130 (69 jakościowych, bez pomijania) + wycena (P/E, P/S, FCF yield, P/B odwrócone, EV/przychody, stopa zysku, PEG, potencjał DCF jeśli dostępny w danych) + momentum (12-1, 6, 3 mies.) + wielkość; plus złożone Siła i obecna Ogólna. Dla każdej cechy w każdym oknie (obie daty startu łącznie): IC Spearman z rocznym zwrotem, nadwyżka mediany górnej 1/5 nad resztą w pp rocznie, przedział 95 % z bootstrapu po spółkach (1000 losowań, obserwacje z obu startów), zgodność znaku w obu startach. „Działało” = CI > 0 w oknie i dodatni znak w obu startach. Okna krótkie = 2 starty zależne od siebie, więc wynik opisowy, nie dowód; porównanie z etapem 130 (60 mies., 2012–21) pokazuje, które cechy utrzymują się w czasie. Nic na stronie.

## Etap 133 — dywidenda 5 lat z rzędu + top 10 po kapitalizacji (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „sprawdź inwestowanie w firmy wypłacające pozytywne dywidendy od 5 lat i kupuj po market cap top 10”. Reguła: w styczniu każdego roku (2012–2026) z top 500 USA PIT bez wykluczonych sektorów wybieram spółki, które płaciły dywidendę w każdym z ostatnich 5 lat obrotowych (`D5` jak w etapie 96, SEC PaymentsOfDividends), i kupuję 10 największych po kapitalizacji, równe wagi, przegląd raz w roku w styczniu, koszt 0,1 % obrotu (jak etapy 106–129). Porównania w tych samych latach: SPY, wszystkie spółki z top 500 (równe wagi), top 10 po kapitalizacji bez filtra dywidendy, wszystkie spółki D5 (równe wagi), top 20 po kapitalizacji z D5. Miary: roczny zwrot 2012–26, w połowach 2012–18 i 2019–26, maksymalne obsunięcie, liczba spółek, składy. Dodatkowo test grupowy: górne 10 po kapitalizacji w D5 vs reszta D5 i vs reszta top 500, nadwyżka mediany po 12 / 36 / 60 mies. z bootstrapem po latach startu. Kryterium sukcesu ustalone z góry: portfel bije SPY w OBU połowach (2012–18 i 2019–26) i obsunięcie nie jest większe niż SPY. Tylko sprawdzenie, nic na stronie.

**Stan etapu 133 (2026-11-29):** uruchomiony na ODBUDOWANYCH danych (stary katalog `/home/user/ndx` przepadł wraz z kontenerem). Nowe dane są w repo: `research/dane/` (skrypty `d01`–`d06`, ceny miesięczne EODHD 2006–2026 ze spółkami wycofanymi, liczba akcji z SEC frames, SIC z SEC submissions, dywidendy i splity z EODHD). Odstępstwa od starej bazy: kapitalizacja = cena × liczba akcji z okładek 10-K / 10-Q (dei) albo średnia rozwodniona (us-gaap), jeden ticker na CIK; uniwersum tylko spółki składające 10-K (bez ADR-ów z 20-F, np. TSM); wykluczone sektory przybliżone przez kody SIC; spółki wycofane liczone do ostatniego notowania. Wyniki nie są więc identyczne ze starymi etapami (np. SPY 14,2 %/rok 2012–26 zamiast 14,7 %).

## Etap 134 — sprawdzenie naszej jakości na odbudowanych danych (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „sprawdź naszą jakość na tych danych”. Cel: czy jakość (to, co jest w „Ogólnej” i werdykcie) przewiduje zwroty także na NIEZALEŻNIE odbudowanych danych (`research/dane`: ceny EODHD, liczba akcji i fundamenty z SEC companyfacts, uniwersum PIT top 500 spółek 10-K bez wykluczonych sektorów, styczeń 2012–2026). Cechy PIT z rocznych 10-K (tylko fakty ze „złożono” ≤ 31 stycznia danego roku, ostatni rok obrotowy ≤ 15 mies. wcześniej): marża netto, marża brutto, SG&A ÷ zysk brutto (SG&A lub sprzedaż + ogólne), marża FCF (przepływy operacyjne − capex), dług długoterminowy ÷ zysk netto, gotówka netto ÷ kapitalizacja, capex ÷ zysk netto, lata przychodów > 10 % z ostatnich 5. Wynik jakości Q = średni percentyl 6 cech (SG&A ÷ zysk brutto, marża FCF, marża netto, marża brutto, gotówka netto ÷ kapitalizacja, capex ÷ zysk netto; brak = 0,5, min. 3 dostępne) — odpowiednik „Ogólnej”; znacznik 🏰 = marża netto > 20 % i dług ≤ 4× zysk i SG&A < 30 % zysku brutto. Miary (te same co etapy 111/117/130): IC (Spearman) po 12 / 36 / 60 mies. z bootstrapem po latach startu i w połowach (60 mies.: 2012–16 / 2017–21; 12 / 36: 2012–18 / 2019–25), nadwyżka mediany górnej 1/5 Q i znacznika 🏰 nad resztą, portfel top 20 po Q i portfel 🏰 (równe wagi, przegląd w styczniu, koszt 0,1 %) vs SPY i vs wszystkie. „Jakość działa” = IC 60 m > 0 z CI nad zerem w obu połowach i górna 1/5 lepsza od reszty. Cechy pojedyncze też podane. Tylko sprawdzenie, nic na stronie.

**Poprawka etapu 134 (2026-11-29):** błąd w budowie cech PIT — dla danego roku obrotowego zachowywałem tylko jeden wiersz (najwyższy priorytet tagu, najwcześniej złożony), więc gdy ten tag pojawił się w SEC dopiero po 31 stycznia (np. po zmianie tagów przychodów po ASC 606), spółka wypadała z próby; stąd luka 2018–19 (206 / 241 spółek). Poprawka: wybór wiersza dopiero po filtrze „złożono ≤ 31 stycznia”. Etap 134 uruchamiam ponownie z poprawką; wyniki z poprzedniego uruchomienia zastępuję.

## Etap 135 — czy rosnąca sprzedaż przez 5 lat daje dobre wyniki w kolejnych 5 latach (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „czy rosnąca sprzedaż przez 5 lat daje na kolejne 5 lat dobre wyniki? Sprawdź to”. Odtworzenie etapów 58 / 110 na odbudowanych danych. Zbiór: top 500 spółek 10-K bez wykluczonych sektorów, starty w styczniu 2012–2021 (60 mies. do przodu; dodatkowo 12 i 36 mies.), przychody roczne PIT z SEC (złożono ≤ 31 stycznia, 6 kolejnych lat obrotowych → 5 zmian rok do roku). Grupy (ustalone z góry): A = przychody wzrosły w każdym z 5 lat; B = w ≥ 4 z 5 lat; C = CAGR 5 l ≥ 10 %; D = przychody wzrosły w 5 z 5 lat i CAGR ≥ 10 % (stabilnie i szybko). Miary: nadwyżka mediany zwrotu 60 mies. (zwrot z cen skorygowanych) nad medianą wszystkich w tym roku, grupa vs reszta, średnia po latach startu z bootstrapem (3000), połowy 2012–16 / 2017–21; „działa” = CI > 0 i obie połowy dodatnie. Dodatkowo: IC (Spearman) CAGR 5 l ze zwrotem 60 mies.; trwałość (czy przychody grupy rosną dalej: mediana CAGR przychodów kolejnych 5 lat grupa vs reszta, z późniejszych raportów) i wynik zysku netto po 5 latach; portfel równych wag z grupy A i D (przegląd w styczniu) vs SPY. Tylko sprawdzenie, nic na stronie.

## Etap 136 — screener HelloStocks 7/7 (zrzut ekranu użytkownika) na danych, max 10 % konta na spółkę (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „przetestuj to na danych. Kupuj max do 10 % konta” (zrzut: Revenue Growth 5Y > 0,5; Revenue Growth 1Y TTM > 0,05; Earnings Growth 1Y TTM > 0,05; ROE > 0,15; Debt to Equity ≥ 0 i < 1; Free Cash Flow TTM > 0; PEG (5Y Exp-Base) > 0 i < 1; sektory Financial, Basic Materials, Energy, Utilities, Real Estate wykluczone). Odtworzenie na odbudowanych danych (top 500 spółek 10-K, fundamenty roczne PIT z SEC — złożono ≤ 31 stycznia, ostatni rok obrotowy; styczeń 2012–2026): (1) sprzedaż rok / 5 lat temu − 1 > 50 %; (2) sprzedaż rok do roku > 5 %; (3) zysk netto rok do roku > 5 % (zysk rok wcześniej > 0); (4) ROE = zysk netto ÷ kapitał własny na koniec roku > 15 % (kapitał > 0); (5) dług ÷ kapitał własny od 0 do < 1 (dług = długoterminowy + bieżąca część, jak etapy 134); (6) FCF (przepływy operacyjne − capex) > 0; (7) 0 < PEG < 1, PEG = P/E (kapitalizacja ÷ zysk netto) ÷ (100 × CAGR zysku netto z 5 lat wstecz) — ODSTĘPSTWO: strona używa prognozy analityków 5 l, a w danych historycznych jej nie ma (etapy 105 / 115 też używały historii). Portfel: w styczniu każdego roku wszystkie spółki spełniające 7/7, każda z wagą min(10 %, 1 ÷ N) (limit użytkownika), reszta w gotówce bez oprocentowania, koszt 0,1 % obrotu; przegląd co rok. Miary: roczny zwrot 2012–26, połowy 2012–18 / 2019–26, obsunięcie, średnia liczba spółek i udział zainwestowany, vs SPY; dodatkowo zwrot samej zainwestowanej części (równe wagi spełniających, informacyjnie) oraz wariant 6/7 bez PEG (jako informacja, bo PEG z historii różni się od prognozowanego); test grupowy (spełnia 7/7 vs reszta, nadwyżka mediany zwrotu po 12 / 36 / 60 mies., bootstrap po latach startu). Kryterium: portfel bije SPY w obu połowach przy obsunięciu nie większym niż SPY. Tylko sprawdzenie, nic na stronie.

**Uzupełnienie etapu 136 (2026-11-29):** użytkownik słusznie zauważył, że PEG na stronie HelloStocks („PEG (5Y Exp-Base)”) używa PROGNOZY wzrostu EPS na 5 lat, a nie historii. Historycznych prognoz analityków nie mam (EODHD fundamentals / estimates: brak dostępu 403; Finviz tylko stan bieżący). Test górnej granicy: PEG z „doskonałą prognozą” = zrealizowany CAGR zysku netto w KOLEJNYCH 5 latach (patrzenie w przyszłość, celowo zawyżone — analitycy się mylą i zwykle przeszacowują), tylko starty w styczniu 2012–2021 (potrzebny zysk po 5 latach), reszta kryteriów bez zmian, limit 10 % na spółkę, reszta w gotówce. Jeśli nawet przy doskonałej prognozie screener nie bije SPY, wniosek jest odporny na brak prognoz. Porównanie z SPY w tym samym oknie (I 2012 → I 2022, połowy I 2012–I 2017 / I 2017–I 2022).

**Korekta uzupełnienia 136b (2026-11-29):** wynik testu z PEG z zrealizowanego wzrostu zysku (0–2 spółki spełniające 7/7 rocznie, PEG < 1 spełnia 3 % spółek) NIE jest górną granicą dla screenera, bo analitycy zwykle przeszacowują wzrost, więc prognozowany PEG przepuszcza więcej spółek niż zrealizowany. Etap 136b jest nieinformatywny (za mało spółek) i nie wolno z niego wyciągać wniosków; historycznych prognoz analityków nie ma.

## Etap 136c — reguła wyjścia użytkownika (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „zasada jest taka, że przestajesz [trzymać] dopiero jak dwa z 7 zawiodą; trzymasz do momentu, kiedy spełniają warunek 7/7 i 6/7”. Reguła: w styczniu kupuję spółki spełniające 7/7; trzymam, dopóki w kolejnych przeglądach (styczeń każdego roku) spełniają co najmniej 6 z 7 kryteriów; sprzedaję, gdy zawiodą dwa lub więcej (≤ 5/7) albo spółka wypadnie z top 500 / zniknie z danych. Wagi min(10 %, 1/N), reszta w gotówce bez oprocentowania, koszt 0,1 % obrotu, przegląd raz w roku. Wariant A: PEG z historycznego 5-letniego wzrostu zysku (jak etap 136). Wariant B (bez PEG, bo prognozy nie ma): 6 kryteriów, wejście 6/6, trzymanie przy ≥ 5/6 (zawiodły dwa → sprzedaż, analogicznie). Miary: roczny zwrot 2012–26, połowy 2012–18 / 2019–26, obsunięcie, średnia liczba pozycji, udział zainwestowany, średni czas trzymania, vs SPY; porównanie z regułą „co roku od nowa 7/7” (etap 136). Tylko sprawdzenie, nic na stronie.

## Etap 136d — reguła użytkownika w wersji miesięcznej, jak u autora (protokół przed uruchomieniem, 2026-11-29)

Użytkownik: „61 holdings = na ten moment 61 spełniających 6/7 i 7/7; jeżeli akcje spełniają 7/7 kupujesz; jeżeli nadal 7/7 lub 6/7 trzymasz; sprzedajesz, kiedy są poniżej 6, czyli 5/7”. Strona autora aktualizuje listy codziennie, więc przegląd roczny (136c) jest zbyt wolny. Wersja miesięczna: koniec każdego miesiąca 2012-01 … 2026-11; kryteria 1–6 liczone ze sprawozdań rocznych złożonych do tego dnia (PIT, tak jak 136), kryterium 7 (PEG < 1) z bieżącej ceny miesięcznej (cena nieskorygowana × liczba akcji ze stycznia), P/E = kapitalizacja ÷ zysk netto ostatniego roku, wzrost = historyczny CAGR zysku 5 l (brak prognoz — odstępstwo). Uniwersum: top 500 w styczniu danego roku (jak dotąd, to ograniczenie względem większej bazy HelloStocks). Wejście przy 7/7, trzymanie przy ≥ 6/7, sprzedaż przy ≤ 5/7 albo gdy spółka wypadnie z uniwersum / danych. Portfel = indeks równych wag spółek trzymanych (po 1/N, limit 10 % na spółkę, gdy N < 10 reszta w gotówce), przestawiany co miesiąc, koszt 0,1 % obrotu. Miary: roczny zwrot 2012–26 i połowy, obsunięcie, liczba pozycji w czasie (porównanie z 61 u autora w XI 2026), oraz zwrot od stycznia 2025 do 2026-11 vs SPY (porównanie z 108,3 % podanym przez autora). Tylko sprawdzenie, nic na stronie.

## Etap 136g — reguła użytkownika BEZ rebalansowania (protokół przed uruchomieniem, 2026-11-30)

Użytkownik: „po co rebalansing? Kupujesz 10 % konta i trzymasz, aż spełnia warunki; nie ważne, czy urośnie do 50 % konta, trzymasz, nie rebalansujesz”. Symulacja miesięczna 2012-01 … 2026-11 (top 500 spółek 10-K bez wykluczonych sektorów, PEG z historii 5 l — brak prognoz): konto startuje w gotówce (0 % odsetek). Na koniec miesiąca: (1) sprzedaż pozycji, których wynik spadł poniżej progu trzymania (≤ 5/7) albo które wypadły z uniwersum / danych; (2) zakup spółek o wyniku ≥ progu wejścia (7/7), których jeszcze nie mam: każda za 10 % AKTUALNEJ wartości konta (gotówka + pozycje), w kolejności kapitalizacji, aż do wyczerpania gotówki (ostatnia zakup za resztę, jeśli ≥ 1 % konta); pozycje potem NIE są przestawiane — rosną i maleją swobodnie. Koszt 0,1 % wartości transakcji. Warianty: A = PEG z historii, wejście 7/7, trzymanie ≥ 6/7; B = 6 kryteriów bez PEG, wejście 6/6, trzymanie ≥ 5/6; C = wejście ≥ 6/7, trzymanie ≥ 6/7. Miary: roczny zwrot 2012–26, połowy 2012–18 / 2019–26, obsunięcie, średnia liczba pozycji i udział gotówki, największa waga pozycji, zwrot od końca XII 2024 vs SPY (+26,7 %; wg ceny z 2 I 2025 +27,0 %). Tylko sprawdzenie, nic na stronie.

## Etap 136h — „kupuj wszystkie” (bez limitu 10 %), reguła użytkownika bez rebalansowania (protokół przed uruchomieniem, 2026-11-30)

Użytkownik: „kupuj wszystkie, nie 10 %; chcę zobaczyć, jak działa strategia”. Jak 136g (miesięczny przegląd 2012-01 … 2026-11, top 500 spółek 10-K bez wykluczonych sektorów, PEG z historii, koszt 0,1 %), ale BEZ limitu 10 %: każda spółka spełniająca kryteria wejścia jest kupowana. Wielkość zakupu: konto / liczba pozycji po zakupie (równy udział w chwili wejścia), finansowana najpierw z gotówki, a brakująca kwota przez proporcjonalne przycięcie istniejących pozycji wyłącznie w momentach zakupów; poza tym pozycje nie są przestawiane i rosną swobodnie (brak rebalansowania miesięcznego). Sprzedaż przy utracie kryteriów trzymania lub wypadnięciu z uniwersum. Warianty A (PEG z historii, wejście 7/7, trzymanie ≥ 6/7), B (bez PEG, wejście 6/6, trzymanie ≥ 5/6), C (wejście ≥ 6/7, trzymanie ≥ 6/7). Miary: roczny zwrot 2012–26, połowy, obsunięcie, średnia liczba pozycji, udział gotówki, największa waga, od końca XII 2024 vs SPY; porównanie z indeksem równych wag rebalansowanym co miesiąc (136d). Tylko sprawdzenie, nic na stronie.

## Etap 136i — reverse engineering 108,3 %: jakie reguły 7 kryteriów kupna / sprzedaży dałyby taki wynik (protokół przed uruchomieniem, 2026-11-30)

Użytkownik: „masz 7 kryteriów do spełnienia, zrób reverse engineering i jakie reguły kupna i sprzedaży dałyby te 108 %, które autor twierdzi”. Przeszukanie przestrzeni reguł na moich danych (top 500 spółek 10-K, sprawozdania PIT z SEC, ceny miesięczne, indeks równych wag przestawiany co miesiąc, koszt pomijam w przeszukiwaniu): (a) które z 7 kryteriów zostają (odrzucenie 0, 1 lub 2 z nich), (b) próg PEG ∈ {1; 1,5; 2; 3}, (c) podstawa wzrostu w PEG ∈ {CAGR zysku 5 l, CAGR 3 l, max(5 l, 3 l, zrealizowany 2 l)}, (d) wejście = wszystkie pozostałe kryteria, trzymanie = pozostałe − {0, 1, 2} (reguła użytkownika: trzymaj do 6/7 → sprzedaj, gdy zawiodą dwa). Cel: zwrot od końca XII 2024 do końca XI 2026 bliski +108 % (SPY +26,7 %). OSTRZEŻENIE ustalone z góry: to dopasowanie do jednego okresu (2025–26), więc każdą znalezioną regułę sprawdzam na okresie, którego nie użyto do dopasowania (styczeń 2012 – grudzień 2024: roczny zwrot vs SPY, połowy 2012–18 / 2019–24); reguła, która „daje 108 %” tylko w 2025–26, a poza nim przegrywa, to artefakt dopasowania, nie odtworzenie autora. Tylko sprawdzenie, nic na stronie.

## Etap 137 — część stabilna (spółki podnoszące dywidendę od lat) + część wzrostowa (protokół przed uruchomieniem, 2026-12-01)

Użytkownik: „Peter Lynch mówił o spółkach wolno rosnących stabilnych … chcę mieć część portfela w nich do budowania stałego zwrotu z dywidendy, jak robił to Buffett; część wzrostową i część stabilną jak wypłata na akcjach, które od lat powiększają dywidendy”. Test na odbudowanych danych (top 500 spółek 10-K bez wykluczonych sektorów, styczeń 2012–2026, dywidendy EODHD z research/dane, ceny skorygowane = zwrot całkowity). Część stabilna: spółki, których dywidenda na akcję (suma wypłat w roku kalendarzowym, skorygowana o splity) wzrosła w każdym z 5 ostatnich pełnych lat (rok do roku ≥ +0,5 %, dywidenda sprzed 6 lat > 0); warianty: wszystkie spełniające (równe wagi) i 20 o najwyższej stopie dywidendy. Część wzrostowa: znacznik 🏰 (marża netto > 20 %, dług ≤ 4× zysk, SG&A < 30 % zysku brutto, etap 134). Przegląd w styczniu, koszt 0,1 %, równe wagi w częściach. Mieszanki: 100 / 0, 70 / 30, 50 / 50, 30 / 70, 0 / 100 (część wzrostowa / stabilna), stałe udziały przestawiane co miesiąc. Miary: roczny zwrot 2012–26, połowy 2012–18 / 2019–26, obsunięcie, zmienność roczna, najgorszy rok, średnia stopa dywidendy z kolejnych 12 mies. (dywidendy nieskorygowane ÷ cena nieskorygowana w styczniu), „stopa na koszt” kosza z I 2012 (dywidenda roczna ÷ cena zakupu, spółki z listy z I 2012) w kolejnych latach, liczba spółek. Ograniczenie ustalone z góry: uniwersum bez Financial, Basic Materials, Energy, Utilities i Real Estate wyklucza klasyczne spółki dywidendowe (banki, naftowe, energetyka, REIT-y), a EODHD nie pozwala już pobrać ich danych. Tylko sprawdzenie, nic na stronie.

## Etap 137b — 10 spółek wzrostowych + 10 dywidendowych stabilnych (protokół przed uruchomieniem, 2026-12-01)

Użytkownik: „trochę dużo tych spółek, chcę mieć 10 wzrostowych i 10 dywidendowych stabilnych”. Portfel 20 spółek, po 5 % każda (10 + 10), przegląd w styczniu 2012–2026, koszt 0,1 %, ten sam materiał co etap 137. Część wzrostowa (10 z puli 🏰): GR_kap = 10 największych po kapitalizacji; GR_Q = 10 o najwyższym wyniku jakości Q (etap 134). Część stabilna (10 z puli „dywidenda na akcję rośnie 5 lat z rzędu”): ST_stopa = 10 o najwyższej stopie dywidendy z 12 mies.; ST_kap = 10 największych po kapitalizacji; ST_stopa8 = 10 o najwyższej stopie przy stopie ≤ 8 % (odrzucenie stóp, które zwykle znaczą kłopoty). Sprawdzane kombinacje: wszystkie pary (GR_kap lub GR_Q) × (ST_stopa, ST_kap, ST_stopa8) + część stabilna i wzrostowa osobno. Miary jak w etapie 137 (roczny zwrot 2012–26, połowy 2012–18 / 2019–26, obsunięcie, zmienność, najgorszy rok, stopa dywidendy z kolejnych 12 mies.). Reguły wyboru ustalone z góry, żadna nie jest dobierana po wyniku; porównanie z SPY. Tylko sprawdzenie, nic na stronie.

## Etap 138 — momentum z użyciem opcji (model, bez prawdziwych cen opcji) (protokół przed uruchomieniem, 2026-12-08)

Użytkownik (konto spekulacyjne, nie emerytalne; XTB oferuje opcje kupna / sprzedaży rozliczane gotówkowo): „mając dane cenowe historyczne przetestuj strategię momentum, ale z użyciem opcji; liczę na twoją kreatywność”. Brak historycznych cen opcji (EODHD nieaktywny, nie było ich w planie), więc CENY OPCJI MODELUJĘ: Black-Scholes, S = 1, r = 2 %, bez dywidend, zmienność = realizowana zmienność miesięcznych zwrotów z ostatnich 12 mies. (roczna, √12) × mnożnik zmienności implikowanej m (1,0 / 1,15 / 1,3; zmienność implikowana zwykle przewyższa realizowaną), koszt wejścia = narzut s na premię (3 % / 8 % — spread i prowizje). Wypłata na wygaśnięciu = max(zwrot − (strike − 1), 0) z miesięcznych cen skorygowanych (przybliżenie: dywidendy pomijam). Sygnał: momentum 12-1 (cena t−1 mies. ÷ cena t−12 mies. − 1) w koniec każdego miesiąca 2013-01 … 2026-10, top 500 spółek 10-K bez wykluczonych sektorów (PIT, jak etapy 133–137). Warianty wyboru 10 spółek: (A) 10 najwyższego momentum; (B) 10 najwyższego momentum wśród górnych 40 % wyniku jakości Q; (C) 10 najwyższego momentum wśród spółek z PEG < 2 (historia 5 l, TTM); (D) kontrola: 10 losowych ze zbioru (bez sygnału, powtórzone 20×); (E) kontrola: wszystkie spółki. Instrumenty: call ATM (strike = cena), call OTM +5 %, terminy 1 i 3 miesiące (przy 3 mies. okna nakładają się); porównanie: kupno samych akcji z tego samego wyboru (równe wagi, miesięczne przestawianie). Miary: średni wynik koszyka opcji na 1 zł premii, odsetek miesięcy z zyskiem, odsetek wygaśnięć bez wartości, najgorszy miesiąc, krzywa kapitału przy udziale f = 5 % / 10 % konta w opcjach (reszta w gotówce 0 %): roczny zwrot, obsunięcie; test wrażliwości na m i s. Ostrzeżenie ustalone z góry: wyniki zależą od założeń o zmienności i spreadzie, więc to jest rząd wielkości, nie dowód; prawdziwa opcja ma skośność i zmienność implikowaną zmienną w czasie, której nie modeluję. Tylko sprawdzenie, nic na stronie.

## Etap 139 — TTM Squeeze i ułożenie średnich jako sygnał wejścia (akcje i modelowane opcje call) (protokół przed uruchomieniem, 2026-12-08)

Użytkownik (konto spekulacyjne, opcje XTB): „a TTM Squeeze? Czy wejścia call, kiedy średnie są ułożone pozytywnie? Może coś takiego?”. Dane: dzienne ceny OHLC z yfinance (EODHD nieaktywny) dla ok. 150 największych spółek USA z naszego uniwersum (top 500 w 2026 bez wykluczonych sektorów), 2012–2026; UWAGA: obecne duże spółki = obciążenie przeżywalności (wzrost wszystkich wyników), ale porównuję sygnał z kontrolą na tych samych spółkach i datach, więc obciążenie głównie się znosi. Wskaźniki (okna dzienne): TTM Squeeze = pasma Bollingera (SMA20 ± 2 odchylenia) całkowicie wewnątrz kanału Keltnera (SMA20 ± 1,5 × średni rzeczywisty zakres 20 dni); „wystrzał” = pierwszy dzień po ≥ 6 dniach ściśnięcia, gdy ściśnięcia już nie ma; kierunek = oscylator pędu Cartera (regresja liniowa z (close − średnia z (średnia (maks20, min20), SMA20)) w oknie 20): długi wystrzał = pęd > 0 i rosnący. Ułożenie średnich: close > SMA20 > SMA50 > SMA200, wejście = pierwszy dzień takiego ułożenia po ≥ 5 dniach bez niego. Sygnały: S1 wystrzał długi; S2 świeże ułożenie średnich; S3 wystrzał długi przy ułożeniu średnich (close > SMA50 > SMA200); S4 kontrola = wszystkie dni; S5 kontrola = losowe dni (te same ilości). Przerwa między sygnałami tej samej spółki ≥ 10 dni. Wyniki: (a) zwrot akcji po 5 / 10 / 21 sesjach: średnia, mediana, odsetek dodatnich vs kontrola, przedział ufności różnicy z bootstrapu po miesiącach kalendarzowych; (b) call kupiony w dniu sygnału, ATM i OTM +5 %, 21 sesji, cena modelowana Black-Scholesem (zmienność realizowana 60 dni × m = 1,15, r 2 %, koszt 5 % premii, wrażliwość m 1,0 / 1,3), średni wynik na 1 zł premii, odsetek wygasających bez wartości, vs kontrola; połowy 2012–19 / 2020–26. Ostrzeżenie ustalone z góry: ceny opcji modelowane, nie prawdziwe; przy braku przewagi sygnału nad kontrolą wniosek brzmi „brak przewagi”, a nie „nie działa”. Tylko sprawdzenie, nic na stronie.

## Etap 140 — „Zamiennik akcji”: głęboko ITM call 12-mies. na spółkach jakościowych (protokół przed uruchomieniem, 2026-12-08)

Użytkownik: „zaproponuj coś, co działa, w miarę stabilną strategię opcyjną”. XTB pozwala tylko kupować call / put, więc odpada sprzedaż premii. Hipoteza: call głęboko w pieniądzu (strike 0,70 / 0,80 × cena, 12 mies.) ma cenę głównie z wartości wewnętrznej, więc mało zależy od niemodelowanej zmienności implikowanej, a kupiony na spółkach z górnych 40 % jakości Q (pula z etapu 138) daje akcyjną ekspozycję z mniejszym kapitałem i ograniczoną stratą. Dane i model jak etap 138 (miesięczne ceny skorygowane, top 500 spółek 10-K bez wykluczonych sektorów, zmienność realizowana 12 mies. × m, r 2 %, koszt s 5 %), starty co miesiąc 2013-01 … 2025-11, zwrot po 12 mies. Wynik: zamiennik na 1 zł ekspozycji = (wypłata calla + (cena − premia) w gotówce 2 %) ÷ cena − 1, vs akcja ta sama pula (równe wagi). Miary: średnia, mediana, 5. percentyl, najgorszy start, odsetek strat, połowy 2013–19 / 2020–25, wrażliwość m 1,0 / 1,15 / 1,3 i s 0 / 5 / 10 %. Kryterium z góry: zamiennik uznany za „działa”, jeśli przy m = 1,3 i s = 10 % średnia nie jest gorsza od akcji o więcej niż 1 pp rocznie, a 5. percentyl i najgorszy start są lepsze niż akcji w obu połowach. Tylko sprawdzenie, nic na stronie; ceny opcji modelowane.

## Etap 141 — „Compounder” wg Terry'ego Smitha (Investing for Growth; film HelloStocks) (protokół przed uruchomieniem, 2026-12-08)

Użytkownik wkleił transkrypt filmu: trzy cechy spółki-compoundera: (1) ROCE ≥ 25 % w każdym z 5 poprzednich lat (ROCE = zysk operacyjny ÷ (aktywa − zobowiązania krótkoterminowe)), (2) przychody rosły w każdym z tych 5 lat, (3) przepływy operacyjne (OCF) w sumie z 5 lat ≥ zysk operacyjny z 5 lat. Autor twierdzi (mediana zwrotu 5 lat, 15 lat danych): (1) 79 % vs 64 % wszystkie, (1)+(2) 102 %, (1)+(2)+(3) 108 %; ROCE 20 % → 89 %, ROCE 30 % → 120 % (mało spółek). Test na odbudowanych danych: top 500 spółek 10-K bez wykluczonych sektorów, fundamenty roczne PIT (złożono ≤ 31 stycznia), starty I 2012–2021, zwrot po 12 / 36 / 60 mies. (ceny skorygowane). Nowe dane z SEC companyfacts: OperatingIncomeLoss, Assets, LiabilitiesCurrent (+ istniejące rev, ocf) → `fundamenty_roce.parquet`; wymagane pełne 5 lat (6 lat przychodów dla 5 wzrostów). Grupy: G1 ROCE ≥ 25 %; G2 G1 + przychody rosły 5/5; G3 G2 + OCF ≥ zysk operacyjny (suma 5 l); wariant ROCE 20 % i 30 %; dodatkowo G3 bez ROCE (tylko 2 + 3). Miary: mediana zwrotu grupy vs mediana wszystkich spółek w tym samym roku (jak w filmie) i nadwyżka mediany (grupa − reszta) z bootstrapem po latach startu [95 % CI], obie połowy (60 m: 2012–16 / 2017–21), portfel równych wag rebalansowany w styczniu vs SPY, liczebność grup. Kryterium „działa”: CI nadwyżki 60 m > 0 i obie połowy dodatnie (jak etapy 134 / 135). Wcześniejsze wyniki: ROCE osobno (etap 130) nie przewidywał zwrotów, przychody 5/5 działały (etap 135). Lista spółek spełniających G3 na I 2026 podana informacyjnie. Tylko sprawdzenie, nic na stronie.

## Etap 141c — cecha 3 Smitha PO PODATKU (protokół przed uruchomieniem, 2026-12-08)

Zrzut z filmu: „Operating cash flow ≥ operating profit, after tax, over the last 5 years”, czyli suma OCF z 5 lat ≥ suma zysku operacyjnego po podatku (NOPAT). Podatek przybliżony stawką ustawową (35 % do roku obrotowego 2017, 21 % od 2018); wariant czułości: stała 21 %. Reszta jak etap 141 (ROCE ≥ 25 / 30 %, przychody 5/5, top 500, PIT, starty 2012–2021, 60 m, kryterium jak wcześniej). Grupy: ROCE 25 % + przychody 5/5 + cecha 3 po podatku („komplet”), ROCE 25 % + cecha 3, sama cecha 3, ROCE 30 % + komplet. Tylko sprawdzenie, nic na stronie.

## Etap 142 — Metoda z książki „Inwestowanie aktywne w praktyce” (część historyczna: skaner 5Y CAGR przychodów i EBIT na akcję ≥ 7 %, dywidendy 4 lata, trend) (protokół przed uruchomieniem, 2026-12-08)

Użytkownik wgrał skany książki (autor opisuje strategię opartą na podejściu Buffetta na GPW) i prosi o test metody. Reguły historyczne ze skanów (testowalne): (1) dynamika przychodów NA AKCJĘ 5Y CAGR ≥ 7 %, najlepiej rok po roku (s. 221, 226–227); (2) dynamika zysku operacyjnego (EBIT) NA AKCJĘ 5Y CAGR ≥ 7 %, regularny wzrost (s. 221, 227); (3) kapitalizacja ≥ 300 mln zł (u nas: top 500 USA, spełnione); (4) dywidenda wypłacana od 4 lat co roku (s. 228); (5) efekt dźwigni operacyjnej: EBIT rośnie szybciej niż przychody (s. 222); (6) długoterminowy trend wzrostowy kursu 3–5 lat, a nie spadki o kilkadziesiąt % (s. 222–223). Nietestowalne (jakościowe lub prognozy): fosa / monopol, rynek z prognozą wzrostu, ekspansja zagraniczna, dotrzymywanie obietnic przez zarząd, wycena C/Z vs prognozowany wzrost zysku (C/Z < tempo wzrostu = atrakcyjnie; prognoz historycznie nie mamy). Autor zaznacza, że cena w pierwszym kroku nie ma znaczenia („zupełnie zignorowałem cenę”) i że 12–15 spółek w portfelu. Test na odbudowanych danych (top 500 spółek 10-K bez wykluczonych sektorów; PIT, złożono ≤ 31 stycznia; starty I 2012–2021; EBIT = OperatingIncomeLoss z `fundamenty_roce.parquet`, przychody z `fundamenty.parquet`; liczba akcji z `uniwersum.akcje` skorygowana o splity z `splity.parquet`; dywidendy z `dywidendy.parquet`). Grupy: A przychody na akcję CAGR 5 l ≥ 7 %; B = A + EBIT na akcję CAGR ≥ 7 % (EBIT > 0 na początku i końcu) = skaner autora; C = B + dywidenda w każdym z 4 ostatnich lat = skaner z książki; D = B + przychody i EBIT rosły w każdym z 5 lat (regularność); E = B + dźwignia operacyjna; F = B + trend ceny (zwrot 36 mies. > 0 i brak spadku > 30 % od 12-mies. szczytu); G = C + F; warianty bez „na akcję” (A_tot, B_tot) jako czułość na jakość danych o akcjach. Miary jak etapy 135 / 141: mediana zwrotu grupy vs reszta (nadwyżka z bootstrapem po latach startu, 12 / 36 / 60 m), połowy, portfele równych wag vs SPY (przegląd w styczniu, koszt 0,1 %), liczebność. Kryterium „działa”: CI nadwyżki 60 m > 0 i obie połowy dodatnie. Tylko sprawdzenie, nic na stronie.

## Etap 143 — Strategia łączona: skaner z książki + cechy Smitha (ROCE, przychody 5/5, OCF po podatku) + 🏰 (protokół przed uruchomieniem, 2026-12-08)

Użytkownik: „do całej tej strategii dodaj jeszcze to, co testowaliśmy z ROCE itd.”. Łączę reguły z etapów 141–142 (i znacznik 🏰 z etapu 134) w jedną strategię i sprawdzam, czy dokładają przewagę. Dane i metoda jak etap 142 (starty I 2017–2021 dla 60 m, bo wzrost EBIT na akcję wymaga 5 lat wstecz; starty 2017–2023 dla 36 m; portfele od I 2017 vs SPY). Składniki: K = skaner z książki (przychody i EBIT na akcję CAGR 5 l ≥ 7 % + dywidenda 4 lata, grupa C z etapu 142); S1 = ROCE ≥ 25 % w każdym z 5 lat; S2 = przychody rosły w każdym z 5 lat; S3 = suma OCF 5 l ≥ suma zysku operacyjnego po podatku (35 % do FY2017, 21 % potem); Z = 🏰 (marża netto > 20 %, dług LT ≤ 4× zysk netto, SG&A < 30 % zysku brutto). Grupy: K; K+S1; K+S1+S2; K+S1+S2+S3 (pełna); K+Z; K+S1+Z; pełna+Z; luźniejsze: K z ROCE ≥ 20 %. Miary i kryterium jak etap 142 (mediana 60 m i 36 m vs reszta, bootstrap po latach, portfele równych wag, liczebność); jeśli grupa ma średnio < 5 spółek rocznie — „za mało” (nie wniosek). Tylko sprawdzenie, nic na stronie.

## Etap 144 — Po ilu latach spółka podwaja wartość i co to wskazuje (protokół przed uruchomieniem, 2026-12-09)

Użytkownik: „sprawdź na danych, co ile lat spółka podwaja wartość, ile jest takich spółek, co wskazuje na podwojenie; jak zainwestuję 100 USD, to za ile podwoję kapitał?”. Dane: `ceny_m.parquet` (ceny skorygowane o dywidendy i splity, miesięczne), top 500 spółek 10-K bez wykluczonych sektorów (`cechy.parquet`), starty w styczniu 2012–2026, koniec danych XI 2026. Czas podwojenia = pierwszy miesiąc, w którym skorygowana cena ≥ 2× cena ze stycznia startu (obserwacje ucięte po stronie prawej, estymator Kaplana–Meiera mediany). Miary: (a) odsetek spółek, które podwoiły w 12 / 24 / 36 / 60 / 120 m (tylko starty z pełnym horyzontem); (b) mediana czasu podwojenia KM dla wszystkich i dla SPY; (c) rozkład 5-letniego CAGR → implikowany czas podwojenia. Co wskazuje: cechy z początku okresu (marża netto, marża brutto, SG&A ÷ zysk brutto, marża FCF, dług LT ÷ zysk, gotówka netto ÷ kapitalizację, capex ÷ zysk, lata przychodów > 10 %, 5 lat dodatnich zysków, CAGR 5 l, kapitalizacja, momentum 12 m) → odsetek podwojeń w 60 m, górna vs dolna 1/5 w obrębie roku startu, bootstrap po latach startu (starty 2012–2021), obie połowy (2012–16 / 2017–21) muszą być dodatnie; grupy: 🏰, marża FCF ≥ 10 %, marża netto > 20 %. Tylko sprawdzenie, nic na stronie. Bez korekty na wielokrotne testy; obciążenie przeżywalności (lista spółek z danych z tym samym uniwersum co etapy 134–143).

## Etap 145 — Która metoda podnosi szansę podwojenia kapitału w 5 lat (protokół przed uruchomieniem, 2026-12-09)

Użytkownik: „czy metoda z książki wybiera spółki podwajające, czy metoda z ROCE > 25 %? Która naprawdę zwiększa prawdopodobieństwo podwojenia kapitału?”. Wynik: podwojenie skorygowanej ceny w ≤ 60 m od stycznia startu (jak etap 144). Metody (definicje z etapów 134, 141c, 142, 143): K = skaner z książki (przychody i EBIT na akcję CAGR 5 l ≥ 7 %, dywidenda 4 lata); S1 = ROCE ≥ 25 % w każdym z 5 lat; S123 = pełny Smith (ROCE 25 % 5 l + przychody 5/5 + OCF po podatku); 🏰; K+S1; PEŁNA = K+S1+S2+S3; K+🏰; kontrola: wszystkie z danymi na akcję. Starty I 2017–2021 (ograniczenie danych „na akcję”), wspólne dla wszystkich metod, żeby były porównywalne. Miary: odsetek podwojeń w grupie, przewaga nad resztą (pp) z bootstrapem po latach, mediana KM czasu podwojenia, odsetek strat po 5 l, liczba spółek; dodatkowo „precyzja” (odsetek podwojeń) vs „zasięg” (jaka część wszystkich podwajających zostaje złapana). Tylko sprawdzenie, nic na stronie; mała liczba spółek i 5 lat startowych = ostrożny wniosek.

## Etap 146 — Dodatkowy filtr: FCF rosnący 5/5 lat, szansa podwojenia w 5 lat (protokół przed uruchomieniem, 2026-12-09)

Użytkownik: „sprawdź to do tego wszystkiego jeszcze wzrost FCF w 5/5”. Do metod z etapu 145 (K = książka, S1 = ROCE ≥ 25 % w 5 latach, S123 = pełny Smith, PEŁNA = K+S1+S2+S3, 🏰) dodaję cechę F5 = FCF (OCF − capex, rok obrotowy) wyższy niż rok wcześniej w każdym z 5 ostatnich lat (5 porównań r/r, 6 lat obrotowych, PIT ≤ 31 I). Wariant luźniejszy F4 = rośnie w ≥ 4 z 5 lat i FCF dodatni w każdym z 5 lat. Miara jak etap 145: odsetek podwojeń ceny w ≤ 60 m, przewaga nad resztą (bootstrap po latach startu 2017–2021), mediana KM, odsetek strat po 5 l, liczba spółek rocznie, zasięg. Grupy: F5 sam, F4 sam, K+F5, S1+F5, S123+F5, PEŁNA+F5, K+S1+F5, 🏰+F5, oraz S123+F4. Jeśli średnio < 5 spółek rocznie — „za mało”. Tylko sprawdzenie, nic na stronie.

## Etap 147 — Dodatkowe filtry ROE, ROIC, rosnące ROE a szansa podwojenia (protokół przed uruchomieniem, 2026-12-09)

Użytkownik: „czy dodatkowo ROE, ROIC i rosnące ROE coś zmieniają?”. Do metod z etapu 145 (K, S1 = ROCE ≥ 25 % w 5 l, S123, PEŁNA) dodaję: R1 = ROE (zysk netto ÷ kapitał własny, rok obrotowy) ≥ 15 % w ostatnim roku; R5 = ROE ≥ 15 % w każdym z 5 lat; RU = ROE ostatniego roku ≥ ROE sprzed 3 lat (definicja ze strony); I1 = ROIC ≥ 15 % w ostatnim roku, I5 = w każdym z 5 lat, gdzie ROIC = zysk operacyjny × (1 − 0,21) ÷ (kapitał własny + dług długo- i krótkoterminowy − gotówka); brak tagu długu / gotówki = 0; ujemny lub zerowy kapitał inwestowany = brak. Starty I 2017–2021, miary jak etap 145 (odsetek podwojeń ceny w ≤ 60 m, przewaga nad resztą, mediana KM, strata po 5 l, liczba spółek rocznie, zasięg). Grupy: każdy filtr sam, oraz dołożony do K, S1, S123, K+S1. < 5 spółek rocznie = „za mało”. Tylko sprawdzenie, nic na stronie.

## Etap 148 — Test historyczny: filtr A („metoda z książki”) vs filtr B („skaner wzrostowy”), pełna specyfikacja użytkownika (protokół przed uruchomieniem, 2026-12-10)

Zlecenie (cytowane warunki w zadaniu użytkownika, punkty 0–9). Sprawdzenie, nie rekomendacja. Poniżej: co wykonuję 1:1 oraz — z góry — **odstępstwa wynikające z danych** (żeby nie zmieniać niczego po zobaczeniu wyników).

### Odstępstwa od zadania (dane)
1. **Nie ma 30 lat.** Mamy: sprawozdania SEC XBRL od 2009 (ściągane z companyfacts z datami złożenia), ceny miesięczne od 2006, migawki uniwersum (spółki USA, w tym później wycofane) od stycznia 2012. Wymóg „CAGR 5 lat” (TTM wobec TTM sprzed 5 lat) jest policzalny dopiero od decyzji **30 czerwca 2015** (baza = TTM z marca 2010). Daty decyzji: koniec czerwca 2015–2025 (12 m do 2025-06, 36 m do 2023-06, 60 m do 2021-06 → 7 dat dla 60 m); test odporności: koniec grudnia 2015–2025. Zamiast „1996–2010 vs 2011–koniec” połówki = pierwsza i druga połowa dostępnych dat danego horyzontu; zamiast dekad: 2015–2018, 2019–2022, 2023–2025 (dla portfeli). „Bez lat 2019–2026” = tylko daty decyzji 2015–2018 (okno zwrotu może sięgać po 2019; wskazane w tabeli).
2. **Jest dużo mniej obserwacji niż w zadaniu zakładano** → przedziały ufności będą szerokie; wnioski ostrożne.
3. Ceny: miesięczne (pierwsza sesja miesiąca; skorygowane o dywidendy i splity = total return). „Pierwsza sesja po dacie decyzji” = pierwszy wiersz lipca (dla czerwca) / stycznia (dla grudnia). Kapitalizacja w dacie decyzji = kurs zamknięcia (niekorygowany) tego wiersza × liczba akcji z okładki 10-K/10-Q najbliższa przed datą (dei); fallback `uniwersum.akcje`.
4. Uniwersum w dacie decyzji = migawka z stycznia roku decyzji (`uniwersum.parquet`: spółki ze sprawozdaniem 10-K, także później wycofane, jeśli mają ceny w naszej bazie). Spółki bez zachowanych cen (`ceny_brak.json`) nie wchodzą → **obciążenie przeżywalności (wynik zawyżony)**; spółki, które ZNIKNĘŁY z cen w trakcie horyzontu, zachowują zwrot do ostatniego notowania; zwrot −100 % tylko gdy ostatnia skorygowana cena ≤ 10 % ceny sprzed 12 mies. (przybliżenie upadłości — brak flagi upadłości w danych); inaczej do ostatniej ceny.
5. Wykluczenia z uniwersum: tylko akcje zwykłe ze sprawozdaniem 10-K; SIC 6770 (SPAC), 6798 (REIT), 6726/6722 (fundusze) usunięte; sektor Financial (SIC 6000–6799 poza powyższymi) ZOSTAJE (dla B: warunki 2–5 „n/d”, nie blokują). Energia, surowce, użyteczność wchodzą (w odróżnieniu od innych etapów repo).
6. Brakujące dane: **spółka bez danych do warunku nie przechodzi** (zgodnie z zadaniem). Jeśli spółka nie raportuje „OperatingIncomeLoss” (większość banków) — warunki EBIT nie przejdą dla A; dla B warunek 4 jest n/d tylko dla Financial.
7. Dostępność danych: roczne = max(data złożenia, koniec FY + 90 dni), kwartalne = max(data złożenia, koniec kwartału + 45 dni). Wartości „jak pierwotnie raportowane” (najwcześniej złożone) dla przychodów, EBIT, odsetek, zysku, CFO, bilansu; **wyjątek EPS rozwodniony**: ostatnia wartość znana w dniu decyzji (korekty o splity) — inaczej wzrost EPS r/r zafałszowany splitami.
8. Liczba akcji (do „na akcję”, skupów): dei „EntityCommonStockSharesOutstanding” (najbliższy odczyt ±150 dni) przeliczony na bazę daty decyzji splitami z `splity.parquet`.
9. Kapitalizacja w dolarach bieżących: próg w roku Y = 2 mld (A) / 5 mld (B) × CPI_Y ÷ CPI_ref, CPI-U (FRED CPIAUCSL, miesiąc daty decyzji), ref = ostatni dostępny; wariant nominalny: stałe 2 / 5 mld.
10. Koszty portfela: 0,2 % od każdej transakcji; przy rocznym rebalansie zakładam pełną wymianę pozycji (kupno + sprzedaż = 0,4 % rocznie od wartości). Sharpe z rf = 0 (brak serii stóp). Brak spółek w grupie w dacie = gotówka 0 % (oznaczone). Grupy < 10 spółek = „mało wiarygodny”.

### Filtr A (6 warunków)
A1 przychody na akcję CAGR 5 l ≥ 10 % (TTM wobec TTM sprzed 5 lat; przy braku kwartałów lata obrotowe); A2 EBIT na akcję CAGR 5 l ≥ 10 % (jeśli baza ≤ 0 a teraz > 0: od pierwszego roku zysku po ostatniej stracie, min. 2 lata rozpiętości, na danych rocznych); A3 kapitalizacja ≥ 2 mld USD bieżących; A4 ≥ 4 z 5 ostatnich lat kalendarzowych (Y−1…Y−5) z dywidendą (wypłata wg `dywidendy.parquet`) LUB ze skupem (wypłata na wykup akcji > 0 w roku obrotowym kończącym się w tym roku I liczba akcji dziś ≤ liczba akcji na początku tego roku × 1,01); A5 przychody rosły r/r w ≥ 4 z 5 ostatnich lat obrotowych ORAZ EBIT rósł w ≥ 4 z 5 (strata operacyjna w oknie = brak, chyba że po ostatniej stracie ≥ 4 lata zysku → regularność od pierwszego roku zysku, wymagane ≥ ⌈0,8 × liczba porównań⌉ wzrostów); A6 cena > cena 3 lata temu i > cena 5 lat temu (skorygowana). Wariant: bez A6.

### Filtr B (8 warunków)
B1 kap. ≥ 5 mld USD bieżących; B2 dług ÷ aktywa ≤ 0,5 (dług = długoterminowy + bieżąca część + kredyty krótkoterminowe / papiery komercyjne wg tagów SEC; brak tagu długu przy dodatnich aktywach = 0 tylko gdy firma raportuje inne zobowiązania — w przeciwnym razie brak danych); B3 CFO TTM ÷ dług ≥ 0,4 (dług = 0 i CFO > 0 → spełnione); B4 EBIT TTM ÷ odsetki TTM > 2 (odsetki brak/0 przy zerowym długu → spełnione); B5 aktywa obrotowe ÷ zobowiązania krótkoterminowe > 1 (bilans nieklasyfikowany = brak); B6 prawdopodobieństwo bankructwa Ohlsona < 10 % (O = −1,32 − 0,407·SIZE + 6,03·TLTA − 1,43·WCTA + 0,0757·CLCA − 1,72·OENEG − 2,37·NITA − 1,83·FUTL + 0,285·INTWO − 0,521·CHIN; SIZE = ln(aktywa w mln USD ÷ 6); FUTL = CFO TTM ÷ zobowiązania; NITA = zysk netto TTM ÷ aktywa; INTWO = 1 gdy zysk netto TTM i sprzed roku < 0; CHIN = (NI_t − NI_t−1) ÷ (|NI_t| + |NI_t−1|); OENEG = 1 gdy zobowiązania > aktywa; P = e^O ÷ (1 + e^O); zobowiązania ogółem = tag Liabilities, a gdy brak: aktywa − kapitał własny); B7 mediana r/r wzrostu przychodów z 5 ostatnich lat obrotowych ≥ 8 % (≥ 4 obserwacji); B8 mediana r/r wzrostu EPS rozwodnionego ≥ 8 % (obserwacje tylko gdy EPS roku bazowego > 0; ≥ 4 obserwacji).

### Grupy, metryki, statystyka, odporność
Grupy A, B, A∧B, A\B, B\A, baza (wszystkie z uniwersum o kap. ≥ 2 mld bieżących) oraz SPY. Metryki: nadwyżka nad SPY (średnia i mediana grupy; najpierw średnia w dacie, potem po datach), odsetek bijących SPY / ze stratą / podwajających (60 m) / p10 zwrotu; portfel równych wag (CAGR, odchylenie, max DD, Sharpe, podokresy). Bootstrap blokowy po datach decyzji (≥ 2000 losowań, 95 %); „potwierdzone” = CI bez zera I ten sam znak w obu połowach dat. Tabele: osobno daty 2015–2018; odporność: progi nominalne, A bez trendu, B z CFO/dług ≥ 0,1 z jednego kwartału, usunięcie każdego warunku B i A po kolei, A∧B tech vs bez tech (SIC 3570–3579, 3661–3679, 7370–7379). Wszystko wylicza jeden skrypt (`research/dane/d40_etap148.py`), wyniki: `research/wyniki/r186_etap148.md`.

## Etap 149 — Filtr C („krótka lista”: A + 5 dodatkowych warunków) vs A i B (protokół przed uruchomieniem, 2026-12-10)

Zlecenie użytkownika: punkty 3C, 5C, 8C (rozszerzenie etapu 148; wszystkie zasady z etapu 148 — dane PIT, ceny, daty decyzji, bootstrap po datach, „potwierdzone” = CI bez zera + ten sam znak w obu połowach — bez zmian, w tym odstępstwa: decyzje VI 2015–2025, 60 m tylko 7 dat, obciążenie przeżywalności). Sprawdzenie, nie rekomendacja. Nic na stronie.

**Filtr C = A ∧ C1 ∧ C2 ∧ C3 ∧ C4 ∧ C5** (A = wersja bazowa z A6):
- C1 dźwignia operacyjna: marża EBIT TTM (EBIT ÷ przychody TTM) dziś > marża TTM sprzed 5 lat (ten sam kwartał); brak danych = nie przechodzi (jak A: dane potrzebne do A i tak istnieją).
- C2 zobowiązania ogółem ÷ kapitał własny < 2 (ostatni raport dostępny w dacie); kapitał ≤ 0 = nie przechodzi; brak danych = nie blokuje.
- C3 wskaźnik płynności bieżącej > 1 (jak B5); brak danych = nie blokuje (dla sektora finansowego też nie blokuje).
- C4 dowożenie: NIE w ≥ 3 z ostatnich 4 kwartałów przychody lub EBIT (kwartał r/r) spadły; brak kwartalnego EBIT → zysk netto; Q4 = rok − 9M; kwartał bez danych = nie liczy się jako spadek (brak danych nie blokuje).
- C5 wycena: C/Z = kapitalizacja ÷ zysk netto TTM (gdy EBIT TTM > zysk netto, użyj EBIT × (1 − 21 %)); g = min(a1v, a2v) obcięte do 0–30 %; wskaźnik = g[%] ÷ C/Z; ≤ 0,5 → odpada. Zysk (po zastosowaniu reguły) ≤ 0 → odpada (brak wyceny); brak zysku → nie blokuje. PRZYBLIŻENIE (brak prognoz analityków; g historyczne).
- Jedna spółka na jedną firmę: w grupach C i C0 przy tym samym `cik` w danej dacie zostaje wiersz o największej kapitalizacji (liczba akcji i tak z jednej klasy — dei). Inne grupy bez zmian.
- **C0** = C bez C5.

**Grupy (5C):** A, B, C, C0, A∧B, C∧B, C\B, B\C, baza (kap. ≥ 2 mld USD bieżących), SPY. Dla każdej pary z listy (poza SPY) różnica średniej nadwyżki nad SPY po datach z CI (bootstrap 2000, po datach) i oceną „potwierdzone” / „niepotwierdzone”; liczebność grup w każdej dacie; < 8 spółek na datę = ⚠ mało wiarygodne.

**Odporność (8C):** C bez C1…C5 (każdy osobno) — nadwyżka i różnica względem samego A; bez lat 2019–2026 (decyzje 2015–2018); XII jako data decyzji; portfel równych wag z rocznym rebalansem (koszt 0,4 %/rok). Odpowiedzi wprost: czy C lepsze od A i od B; czy C∧B lepsze od C i od B osobno; „niepotwierdzone”, gdy CI obejmuje 0 lub znaki połówek różne.

Kod: `research/dane/d40_cechy148.py` (nowe kolumny c1n, c1o, c2v, c4n, c4k, c5r), `research/dane/d44_etap149.py`; wynik `research/wyniki/r187_etap149.md`.

## Etap 150 — Filtry A, B, C przy decyzjach KWARTALNYCH (protokół przed uruchomieniem, 2026-12-10)

Po etapie 149 (C vs A / B niepotwierdzone przy 11 datach rocznych) użytkownik: „tak” — policz wariant kwartalny, żeby mieć więcej dat. Te same definicje filtrów A, B, C, C0 (etap 148–149), te same dane PIT i zasady (zwroty od pierwszego miesięcznego wiersza po dacie, total return, upadłość −100 %, koszt 0,4 %/rok). Zmiany: daty decyzji = końce kwartałów III, VI, IX, XII 2015–2025 (do 44 dat; panel `panel148q.parquet`, uniwersum migawka styczniowa roku decyzji).
**Statystyka:** okna nakładają się (decyzje kwartalne tego samego roku dzielą większość okna 36 / 60 m), więc przedziały po datach byłyby zbyt wąskie. Dlatego: średnia nadwyżka w danym roku kalendarzowym (z 4 dat) = jedna obserwacja, bootstrap po latach (2000 losowań), połowy = pierwsza / druga połowa lat. Liczba lat dla 12 / 36 / 60 m: 11 / 9 / 7 (ostatnie lata niepełne dla długich horyzontów) — więc liczba niezależnych obserwacji NIE rośnie względem etapu 149; zyskujemy tylko mniejszy wpływ wyboru miesiąca w roku (VI vs XII). Oczekiwanie z góry: przedziały podobnie szerokie; wynik traktować jako test odporności na dzień decyzji, nie jako 4× więcej dowodów.
Kryterium „potwierdzone” jak wcześniej (CI bez zera + ten sam znak w połowach). Wynik: `research/wyniki/r188_etap150.md`, kod `d40_cechy148.py` (tryb `KWARTALNIE=1`) i `d45_etap150.py`.

## Etap 151 — Momentum + Ichimoku: wszystkie permutacje wejść i wyjść (protokół przed uruchomieniem, 2026-12-14)

Użytkownik: „Przetestuj momentum z ichimoku. Które wejście i wyjście da najlepszy wynik, sprawdź wszystkie permutacje momentum i ichimoku razem.” Sprawdzenie, nic na stronie (strona nie ma analizy technicznej — użytkownik wcześniej jej nie chciał, etap 102).

**Dane:** `dzienne_ohlc.parquet` — dzienne OHLC 160 największych OBECNYCH spółek USA (2011-06 → 2026-12-07). OBCIĄŻENIE PRZEŻYWALNOŚCI (obecni zwycięzcy; kontrola = kup i trzymaj tych samych spółek). Brak SPY dziennego w pliku → benchmark = kup-i-trzymaj koszyka (równe wagi) + SPY miesięczny (`spy_miesieczne.csv`) tylko jako odniesienie w opisie.

**Wskaźniki (dzienne, bez zerkania w przyszłość; sygnał z zamknięcia dnia t, wykonanie na otwarciu t+1):**
Ichimoku 9 / 26 / 52: Tenkan = (max9 + min9) / 2, Kijun = (max26 + min26) / 2, Senkou A w dniu t = (Tenkan + Kijun) / 2 z dnia t−26, Senkou B w dniu t = (max52 + min52) / 2 z dnia t−26 (chmura = [min, max] z A i B), Chikou: zamknięcie t vs zamknięcie t−26. Momentum: 12−1 = zamknięcie(t−21) / zamknięcie(t−252) − 1; moment względny: percentyl 12−1 wśród spółek z danymi tego dnia.
**Atomy wejścia (7):** M1 = 12−1 > 0; M2 = percentyl 12−1 ≥ 66,7 (górna tercja); I1 = zamknięcie > górna krawędź chmury; I2 = Tenkan > Kijun; I3 = zamknięcie > Kijun; I4 = Senkou A > Senkou B (chmura wzrostowa); I5 = Chikou > cena sprzed 26 sesji. **Wejście = koniunkcja podzbioru atomów** (wszystkie 127 niepustych podzbiorów).
**Atomy wyjścia (8):** X_M1 = 12−1 ≤ 0; X_M2 = percentyl 12−1 < 50; X_I1 = zamknięcie < górna krawędź chmury; X_I1b = zamknięcie < dolna krawędź chmury; X_I2 = Tenkan < Kijun; X_I3 = zamknięcie < Kijun; X_I4 = Senkou A < Senkou B; X_I5 = Chikou < cena sprzed 26 sesji. **Wyjście = alternatywa (dowolny) podzbioru atomów** (wszystkie 255 niepustych podzbiorów). Razem 127 × 255 = 32 385 reguł.
**Pozycja:** na każdej spółce osobno długa albo gotówka (0 %); koszyk równych wag z 160 spółek (cały koszyk = 1; gotówka w pozycji „poza rynkiem” bez odsetek). Koszt 0,1 % od każdej transakcji (wejście i wyjście). Brak dźwigni, brak stop-lossów.
**Okresy:** ocena od 2012-07-02 (rozgrzewka 12−1 i Ichimoku), DISCOVERY = 2012-07 → 2018-12, HOLDOUT = 2019-01 → 2026-12-07 (z góry ustalone). Wybór „najlepszej” reguły TYLKO na discovery (wg Sharpe'a, rf = 0; oraz osobno wg CAGR), raportowany wynik na holdout. Dodatkowo cały okres.
**Miary na regułę:** CAGR, odchylenie, max DD, Sharpe, udział czasu w rynku, liczba wejść na spółkę-rok; vs kup-i-trzymaj koszyka (różnica CAGR i Sharpe'a).
**Kontrola wielokrotnych testów:** (a) korelacja rang Sharpe'a discovery vs holdout po wszystkich 32 385 regułach; (b) odsetek reguł z Sharpe'em > kup-i-trzymaj w obu okresach; (c) top 20 z discovery — ich mediana Sharpe'a na holdout vs mediana wszystkich reguł; (d) osobno najlepsze wejście z ustalonym wyjściem i najlepsze wyjście z ustalonym wejściem (marginalnie, uśrednione po pozostałych); (e) wariant momentum-only i Ichimoku-only (podzbiory bez / tylko z atomami M).
**Kryterium sukcesu (z góry):** reguła „działa”, jeśli na HOLDOUT ma Sharpe'a wyższego niż kup-i-trzymaj I CAGR nie niższy niż kup-i-trzymaj − 2 pp ORAZ wybrana została na discovery. Brak benchmarku SPY dziennego oraz obciążenie przeżywalności (obecni zwycięzcy) skłaniają do tego, by traktować wynik ostrożnie — nie dowód.
Kod: `research/dane/d46_ichimoku.py`; wynik `research/wyniki/r189_etap151.md`.

## Etap 151b — Momentum + Ichimoku na wykresie TYGODNIOWYM i MIESIĘCZNYM (protokół przed uruchomieniem, 2026-12-14)

Użytkownik: „Sprawdzałeś na miesięcznym wykresie? … Nie ważne, zrób to.” Powtarzam etap 151 (te same 127 wejść × 255 wyjść, te same definicje atomów, koszt 0,1 %, gotówka 0 %, równe wagi 160 spółek, wykonanie na otwarciu następnego okresu) na świecach złożonych z dziennych OHLC: TYGODNIOWYCH (piątek) i MIESIĘCZNYCH (koniec miesiąca), ostatni niepełny okres odrzucony. Parametry w OKRESACH wykresu: Ichimoku 9 / 26 / 52 okresów (chmura przesunięta o 26 okresów), momentum 12−1: tydzień = zamknięcie(t−4) ÷ zamknięcie(t−52) − 1, miesiąc = zamknięcie(t−1) ÷ zamknięcie(t−12) − 1; Chikou: zamknięcie vs zamknięcie sprzed 26 okresów; percentyl względny jak wcześniej.
**Okresy:** tygodniowy — ocena od 2013-01 (rozgrzewka ~78 tygodni), discovery = 2013-01 → 2018-12, holdout = 2019-01 → 2026-12 (jak w dziennym). Miesięczny — rozgrzewka 78 miesięcy ⇒ ocena dopiero od 2018-01; discovery = 2018-01 → 2022-06, holdout = 2022-07 → 2026-11 (podział na pół ustalony z góry, ok. 53 miesiące każdy; BARDZO krótka próba — wynik tylko poglądowy). Kryterium sukcesu i miary jak w etapie 151 (Sharpe z rf = 0 anualizowany √52 / √12, CAGR, DD, czas w rynku, wejść na spółkę-rok). Wybór reguł wyłącznie na discovery. Obciążenie przeżywalności (160 obecnych spółek) i brak SPY — jak w 151. Kod: `d48_ichimoku_tm.py <W|M>`, analiza `d49_ichimoku_tm_analiza.py`; wynik `research/wyniki/r190_etap151b.md`.

## Etap 151c — momentum 1–12 miesięcy + Ichimoku, wykres MIESIĘCZNY (user: „sprawdź od 1 do 12 miesięcy momentum sortowane po najwyższym zwrocie … do tego ichimoku”)

Tylko sprawdzenie. Te same dane i silnik co 151b (miesięczne świece z dziennych OHLC 160 obecnych największych spółek, obciążenie przeżywalności; Ichimoku 9/26/52; wykonanie na otwarciu następnego miesiąca; koszt 0,1 %; równy podział na spółki w pozycji). ZMIANA: momentum = zwrot z ostatnich L miesięcy, close(t)/close(t−L)−1, dla każdego L = 1…12 osobno (bez pomijania ostatniego miesiąca). Atomy momentum: M1 = zwrot L mies. > 0; M2 = spółka w górnej 1/3 rankingu zwrotu L mies. (sortowanie po najwyższym zwrocie); wyjścia XM1 zwrot ≤ 0, XM2 poniżej mediany rankingu. Atomy Ichimoku jak w 151 (7 wejść = M1, M2, I1–I5; 8 wyjść). Dla każdego L: 127 wejść × 255 wyjść = 32 385 reguł; razem 388 620 reguł. Ocena na całym okresie 2018-01 → 2026-11 (bez podziału discovery/holdout i bez porównania z kup-i-trzymaj, zgodnie z prośbą); raportowane: CAGR, Sharpe (rf = 0), największe obsunięcie, czas w rynku, wejścia na spółkę-rok. Najlepsza kombinacja = najwyższy CAGR i osobno najwyższy Sharpe, ogółem i dla każdego L, oraz osobno reguły z momentum I Ichimoku w wejściu. Zastrzeżenia: ~106 miesięcy, brak korekty na wielokrotne testy, obciążenie przeżywalności. Kod `d50_ichimoku_L.py <L>`, analiza `d51_ichimoku_L_analiza.py`, wynik `research/wyniki/r191_etap151c.md`.

## Etap 151d — Ichimoku bez momentum: świeże przecięcia, płaski Kijun, stack; wykres MIESIĘCZNY (user: „dodaj … przecięcie tenkan z kijun, płaski kijun … wejście 3 sygnałów w stack”; pytanie „jak wybierasz spółki?”)

Tylko sprawdzenie. Te same dane i silnik co 151b/c (miesięczne świece 160 obecnych największych spółek, Ichimoku 9/26/52, wykonanie na otwarciu następnego miesiąca, koszt 0,1 %, 2018-01 → 2026-11, cały okres, bez holdoutu i kup-i-trzymaj). Zasada doboru spółek w silniku (wyjaśnienie dla użytkownika): każda spółka jest oceniana osobno; gdy spełnia warunek wejścia, jest kupowana, wszystkie takie spółki naraz, bez limitu liczby i bez kolejności; każda spółka ma stałą wagę 1/160, niewykorzystana część leży w gotówce (0 %). Atomy wejścia (8, koniunkcje, 255): I1 cena > chmura, I2 Tenkan > Kijun, I3 cena > Kijun, I4 chmura wzrostowa, I5 Chikou > cena z 26 mies. temu, I6 ŚWIEŻE przecięcie Tenkan z Kijun w górę (w tym miesiącu Tenkan > Kijun, w poprzednim ≤), I7 PŁASKI Kijun (|Kijun_t / Kijun_{t−1} − 1| ≤ 1 %), I8 ŚWIEŻE przebicie Kijun przez cenę w górę (cena > Kijun, w poprzednim miesiącu ≤). Atomy wyjścia (8, alternatywy, 255): cena < góra chmury, cena < dół chmury, Tenkan < Kijun, cena < Kijun, chmura spadkowa, Chikou < cena, X7 świeże przecięcie Tenkan w dół, X8 świeże przebicie Kijun przez cenę w dół. 65 025 reguł. Raportowane: CAGR, Sharpe (rf = 0), obsunięcie, czas w rynku, wejścia na spółkę-rok; wyróżnione stacki I1∧I2∧I5, I1∧I2∧I3∧I5, wszystkie 5 klasycznych, oraz reguły ze świeżymi przecięciami / płaskim Kijunem. CZĘŚĆ B (dobór spółek): reguła wejście I1 (cena > chmura), wyjście chmura spadkowa, portfel z limitem N ∈ {5, 10, 20, wszystkie} pozycji o równej wadze 1/N (zamiast 1/160), wolne miejsca zajmują spółki spełniające wejście o NAJWYŻSZYM zwrocie z L ∈ {3, 6, 12} miesięcy (kolejność: najwyższy zwrot pierwszy), pozycje trzymane do wyjścia, brak rotacji; porównanie z doborem losowym (średnia 200 losowań). Zastrzeżenia: ~106 mies., przeżywalność, brak korekty na wielokrotne testy. Kod `d52_ichimoku_nowe.py`, `d53_dobor.py`, wynik `research/wyniki/r192_etap151d.md`.

## Etap 151e — top N spółek po zwrocie z L miesięcy (L = 1…12) + Ichimoku, wykres MIESIĘCZNY (user: „chciałem momentum żebym brał top 5–10 spółek po zwrocie z przedziału … który okres dobrze działa z ichimoku”)

Tylko sprawdzenie. Dane i silnik jak 151b–d (miesięczne świece 160 obecnych największych spółek, Ichimoku 9/26/52, decyzja na zamknięciu miesiąca t−1, wykonanie na otwarciu t, koszt 0,1 % od transakcji, 2018-01 → 2026-11, cały okres; dodatkowo pół okresu 2018–2022 / 2023–2026 tylko jako informacja o stabilności). Portfel: maks. N ∈ {5, 10} pozycji o wadze 1/N, niewykorzystane miejsca w gotówce (0 %). Ranking: zwrot z ostatnich L miesięcy close(t−1)/close(t−1−L) − 1, L = 1…12. TRYB A (wejście z wyjściem): wolne miejsca zajmują spółki spełniające filtr Ichimoku (wejście), w kolejności od najwyższego zwrotu; pozycja trzymana do sygnału wyjścia Ichimoku, bez rotacji. Filtry wejścia (8): brak, cena > chmura, Tenkan > Kijun, cena > Kijun, Chikou > cena, chmura wzrostowa, stack 3 (cena > chmura + Tenkan > Kijun + Chikou > cena), stack 5 (+ cena > Kijun + chmura wzrostowa). Wyjścia (4): chmura spadkowa, cena < dół chmury, Tenkan < Kijun, cena < Kijun. TRYB B (co miesiąc od nowa): portfel = N spółek o najwyższym zwrocie z L mies. spośród spełniających filtr Ichimoku (stan) w danym miesiącu; wypadnięcie z top N lub utrata filtra = sprzedaż. Razem: 12 L × 2 N × (8 filtrów × 4 wyjścia + 8 filtrów) = 960 + ... ≈ 1 920 konfiguracji. Raport: dla każdego L mediana i najlepszy wynik, najlepsze konfiguracje, porównanie z samym momentum (filtr „brak”, tryb B), z losowym wyborem N spośród spełniających filtr (60 losowań) dla wybranych konfiguracji. Zastrzeżenia: przeżywalność (obecni najwięksi — wybór liderów zwrotu silnie zawyżony), 10–60 transakcji na konfigurację, brak korekty na wielokrotne testy. Kod `d54_top_n.py`, wynik `research/wyniki/r193_etap151e.md`.

## Etap 151f — momentum wybiera spółkę, Ichimoku decyduje o WYJŚCIU; który sygnał wyjścia trzyma najdłużej i zmniejsza obsunięcie (wykres MIESIĘCZNY)

Tylko sprawdzenie (user: „jeżeli jest momentum, ichimoku jest już spełnione, więc sygnał wyjścia ichimoku musi być … szukam co pozostanie najdłużej w pozycji i zmniejszy DD”). Dane i silnik jak 151e (160 obecnych największych spółek, miesięczne świece, decyzja na zamknięciu t−1, wykonanie na otwarciu t, koszt 0,1 %, 2018-01 → 2026-11). Portfel: maks. N ∈ {5, 10} pozycji, waga 1/N, gotówka 0 %. WEJŚCIE: tylko momentum — wolne miejsca zajmują spółki o najwyższym zwrocie z L miesięcy (L = 1…12), ALE spółka, która w chwili zakupu spełnia warunek wyjścia testowanej reguły, nie jest kupowana (żeby nie kupować i od razu sprzedawać). WYJŚCIE: alternatywa podzbioru 8 atomów Ichimoku (cena < góra chmury, cena < dół chmury, Tenkan < Kijun, cena < Kijun, chmura spadkowa, Chikou < cena, świeże przecięcie Tenkan↓Kijun, świeże przebicie Kijun↓ ceną), 255 podzbiorów; pozycja trzymana do sygnału wyjścia, bez rotacji. 12 L × 2 N × 255 = 6 120 konfiguracji. Raportowane: CAGR, Sharpe, największe obsunięcie, odsetek czasu w pozycji (zajęte miejsca), średni czas trzymania pozycji (miesiące), liczba wejść, CAGR w dwóch połowach okresu (informacyjnie). Odniesienie: ten sam ranking bez Ichimoku, co miesiąc od nowa (tryb B z 151e). Kryterium użytkownika: długie trzymanie (wysoki czas w pozycji i długi czas trzymania) i mniejsze obsunięcie przy zachowanym zwrocie; zestawienie: najlepsze reguły wg najmniejszego obsunięcia przy CAGR ≥ 25 %, wg Sharpe'a, wg czasu trzymania; wpływ każdego atomu wyjścia (średnia po regułach z atomem i bez). Zastrzeżenia: przeżywalność (wybór liderów zwrotu spośród obecnych zwycięzców), mała liczba wejść, brak korekty na wielokrotne testy. Kod `d55_wyjscia.py`, wynik `research/wyniki/r194_etap151f.md`.

## Etap 152 — Ichimoku (Hosoda): fale, zasięgi, cel i stop (test tygodniowy i dwuinterwałowy; protokół zapisany PRZED uruchomieniem)
Użytkownik, grudzień 2026: „Przeprowadź test historyczny strategii Ichimoku (Hosoda) na moich danych. Bez zaglądania w przyszłość … silnik docs/js/ichimoku.js … tygodniowe i dzienne OHLC bez korekty o dywidendy, USA ≥ 2 mld USD (osobno GPW), 2015–2026”. Tylko sprawdzenie, nic na stronie.
SILNIK: `docs/js/ichimoku.js` z `origin/main` (kopia w `research/dane/ichimoku_silnik.js`, uruchamiana w Node 22 bez zmian): `linie`, `piwoty`, `zasiegi` (NT = C + (C − A), N = C + (B − A), V = B + (B − C), E = B + (B − A)). 5/5 sygnałów liczone na liniach z `ICHI.linie` (cena nad chmurą, Tenkan > Kijun, zamknięcie ≥ zamknięcia sprzed 26 świec, przyszła chmura A ≥ B na +26, cena ≥ Kijun) — zgodność z `ICHI.odczyt` sprawdzana na próbce przed testem.
DANE: dzienne OHLC z yfinance, `auto_adjust=False` (korekta o splity, BEZ korekty o dywidendy), od 2013-06 (rozbieg), do 2026-12-14; spółki = 1 947 z `docs/data/lista.json` na `origin/main` (kapitalizacja ≥ 2 mld USD dzisiaj — obciążenie przeżywalności: nie ma spółek wyrzuconych z rynku ani tych, które dziś mają < 2 mld). Spółka z skokiem zamknięcia ≥ 4× lub ≤ −75 % w jednej sesji (niewykryty split / błąd) wypada w całości. Świece tygodniowe budowane z dziennych (tydzień pn–pt, etykieta = ostatnia sesja tygodnia; ostatni niepełny tydzień pominięty). Transakcje od 2015-01 (rozbieg 2013-06 → pierwsze sygnały ~2014-12); podam faktyczną liczbę spółek i lat. GPW: 138 plików tygodniowych `docs/data/gpw/ichimoku/` z `origin/main` (od 2018-01, dzienne danych brak) — tylko test 1, wejścia od ~2019-07; bez porównania z indeksem (brak danych WIG).
BEZ ZAGLĄDANIA W PRZYSZŁOŚĆ: w świecy k próg zygzaka = clamp(3 × mediana (H−L)/C ze świec ≤ k; 8–30 % tydz. / 5–20 % dzien.; w oknie dziennym ostatnie 750 świec), zygzak `ICHI.piwoty` uruchamiany na prefiksie świec ≤ k (punkt potwierdzony dopiero po ruchu o próg; lista potwierdzonych na prefiksie), trzy ostatnie potwierdzone punkty = A, B, C; „osiągnięty” = high świec ≤ k po C. Decyzja dzienna używa świec tygodniowych dopiero od następnej sesji po zamknięciu tygodnia.
FALA W GÓRĘ: ostatnie trzy potwierdzone punkty dołek–szczyt–dołek (C typ L), C nie dawniej niż 26 tygodni (k − C.i ≤ 26), kolejna fala = nowe C (jedno wejście na C i wariant).
TEST 1: wejścia na zamknięciu tygodnia k przy 5/5: wariant 0 — pierwszy taki tydzień fali, w którym zamknięcie ≤ B (przed jakimkolwiek przebiciem szczytu B; doprecyzowanie dopisane przed uruchomieniem); B — pierwszy tydzień z zamknięciem > B; NT — pierwszy tydzień z zamknięciem > max(NT, B). Cel = najbliższy nieosiągnięty zasięg (NT, N, V, E) powyżej ceny wejścia (brak = brak transakcji; poziom ważny tylko gdy > C). Stop: zamknięcie tygodnia < C (wyjście po tym zamknięciu). Cel: high tygodnia ≥ cel (wyjście po celu; w tygodniu, w którym trafił cel, cel ma pierwszeństwo, bo stop liczy się na zamknięciu). Limit 52 tygodni (wyjście po zamknięciu). Tydzień wejścia nie sprawdza wyjść. R = wejście − C; wynik w R = (wyjście − wejście) ÷ R. Transakcje niezamknięte do końca danych wyłączone (liczba podana). Statystyki: liczba, % cele / stopy / limit czasu, średni i mediana wynik %, średni wynik w R (= oczekiwana wartość w R), średni czas (tyg.), maks. obsunięcie krzywej skumulowanych R w kolejności dat wyjścia, najgorsza transakcja; wg roku wejścia i połowy (2015–2020 vs 2021–2026); SPY (yfinance, bez dywidend) od zamknięcia tygodnia wejścia do zamknięcia tygodnia wyjścia — różnica średnia. NT osobno: NT > B vs NT ≤ B.
TEST 2: sygnał tygodniowy = wejście wariantu B lub NT z testu 1 (bez wymogu istnienia celu w momencie sygnału); okno od następnej sesji, kończy je: zamknięcie tygodnia < C, limit 52 tygodni. Dzień d w oknie: zamknięcie dzienne > poziom (B lub max(NT, B)); cel = najbliższy zasięg tygodniowy > zamknięcie, nieosiągnięty (high dzienne od C do d < poziom); stop A = Kijun dzienna(26) − 0,5 × ATR(14); stop B = ostatni potwierdzony dzienny dołek (zygzak dzienny na oknie 750 sesji) poniżej zamknięcia − 0,5 × ATR(14); ATR(14) = średnia prosta True Range z 14 sesji; pomiń dzień, gdy ATR(14) < 0,5 % ceny lub stop ≥ zamknięcie. RR = (cel − zamknięcie) ÷ (zamknięcie − stop); wejście na zamknięciu pierwszego dnia z RR ≥ próg (3 / 5 / 10), raz na sygnał tygodniowy. Wyjście: dzienny low ≤ stop (po stopie, a przy luce w dół po otwarciu), high ≥ cel (po celu); gdy oba w jednej sesji — stop; limit czasu = koniec okna (52 tyg. od sygnału, wyjście po zamknięciu). 12 kombinacji (stop A/B × próg × B/NT) + wariant z dodatkowym wymogiem dziennego 5/5 w dniu wejścia (wejście = pierwszy dzień z RR ≥ próg ORAZ 5/5 dziennie). Statystyki jak w teście 1 + oczekiwana wartość w %, najdłuższa seria strat (po dacie wyjścia, łącznie i maks. w pojedynczej spółce), średni czas (sesje), udział stopów w pierwszych 5 sesjach wśród stopów.
WNIOSKI: przedziały ufności 95 % bootstrapem po miesiącach wejścia (próby nakładają się w czasie i między spółkami; 5 000 losowań) dla oczekiwanej wartości w R i w %; przewaga „trzyma się”, gdy średnia R jest > 0 w obu połowach okresu. Zastrzeżenia: przeżywalność i dzisiejsza kapitalizacja, transakcje nakładają się (nie są niezależne), brak korekty na wielokrotne testy (12 + 12 kombinacji i 3 warianty), kolejność stop/cel w sesji nieznana (stop pierwszy w teście 2). Kod `d57_hosoda.js`, `d57_hosoda_analiza.py`, wynik `research/wyniki/r195_etap152.md`.

## Etap 152b — Ichimoku: zgodność interwałów (miesięczny → tygodniowy → dzienny); dzienny tylko wejście, zarządzanie na tygodniowym (protokół zapisany PRZED uruchomieniem)
Użytkownik, grudzień 2026, po etapie 152: „z ichimoku musisz mieć zgodność interwałów. Miesięczny, tygodniowy a potem dzienny. Dzienny tylko wejście. Zarządzanie pozycji na tygodniowym. Tam są cele”. Tylko sprawdzenie, nic na stronie. Dane i silnik jak w 152 (1 824 spółki z `dzienne.jsonl`); świece MIESIĘCZNE z plików użytkownika `docs/data/ichimoku/<T>.json` (`m`, od 2005-01, korekta tylko o splity), miesiąc ostatni (niepełny) pomijany; decyzja w dniu d używa tylko miesięcy zakończonych przed miesiącem d.
SYGNAŁ TYGODNIOWY: wejście wariantu B lub NT z etapu 152 (5/5 tygodniowo, fala w górę, C ≤ 26 tyg., zamknięcie > B / > max(NT, B); jedno na C), cel i stop z fali tygodniowej (A, B, C, zasięgi z prefiksu).
ZGODNOŚĆ MIESIĘCZNA w dniu wejścia: M0 = brak warunku (odniesienie); M2 = ostatni zakończony miesiąc: cena nad chmurą i Tenkan ≥ Kijun; M5 = ostatni zakończony miesiąc ma 5/5 sygnałów (jak w silniku).
WEJŚCIE DZIENNE: okno jak w 152 (od sesji po zamknięciu tygodnia sygnału do pierwszego zamknięcia tygodnia < C lub 52 tyg.); pierwszy dzień z: zamknięcie dzienne > poziom (B / max(NT,B)), cel tygodniowy nieosiągnięty (high dzienne od C < cel), warunek miesięczny, dzienne 5/5 (D5) i RR ≥ próg, gdzie RR = (cel − zamknięcie) ÷ (zamknięcie − C) — stop = tygodniowe C. Progi RR: brak, 3, 5, 10. Odniesienie D0: bez dziennego 5/5 (pierwszy dzień spełniający pozostałe warunki). Raz na sygnał tygodniowy.
ZARZĄDZANIE TYGODNIOWE: od świecy tygodniowej dnia wejścia: cel — high tygodnia ≥ cel (wyjście po celu; cel ma pierwszeństwo), stop — zamknięcie tygodnia < C (wyjście po zamknięciu), limit czasu 52 tyg. od tygodnia sygnału (wyjście po zamknięciu). R = zamknięcie wejścia − C; wynik w R = (wyjście − wejście) ÷ R. Transakcje niezamknięte do końca danych wyłączone.
STATYSTYKI jak w 152 (liczba, % cele / stopy / czas, średni i mediana %, E[R], E[R] obcięte 1–99 %, średni czas w tygodniach, DD krzywej R, połowy 2015–20 / 2021–26, różnica vs SPY w okresie trzymania, bootstrap po miesiącach wejścia 5 000 losowań, najdłuższa seria strat w pojedynczej spółce). Zestawienia: wariant (B / NT) × miesięczny (M0 / M2 / M5) × dzienne 5/5 (tak / nie) × RR (brak / 3 / 5 / 10) = 48; wniosek o RR ≥ 10 wyłącznie z liczby wejść i trafień. Zastrzeżenia jak w 152 (przeżywalność, nakładanie transakcji, brak korekty na wielokrotne testy). Kod `d58_zgodnosc.js`, `d57_hosoda_analiza.py` (rozszerzony), wynik `research/wyniki/r196_etap152b.md`.

## Etap 152c — Ichimoku: cel z zasięgu MIESIĘCZNEGO (czy daje 10R?) (protokół zapisany PRZED uruchomieniem)
Użytkownik, grudzień 2026, po 152b (cel tygodniowy za blisko stopu — RR ≥ 5 nie występowało): „może miesięczne zasięgi dadzą nam 10R?”. Tylko sprawdzenie, nic na stronie. Dane i silnik jak 152 / 152b (1 550 spółek z miesięcznymi plikami użytkownika).
FALA MIESIĘCZNA (na prefiksie miesięcy zakończonych przed dniem decyzji): zygzak `ICHI.piwoty` z progiem clamp(3 × mediana (H−L)/C, 8–50 %) (limit miesięczny silnika), ostatnie trzy potwierdzone punkty A, B, C z C typ L (fala w górę), C nie starsze niż 36 miesięcy; zasięgi NT / N / V / E z `ICHI.zasiegi`; „osiągnięty” = dzienne high od sesji po zakończeniu miesiąca C (dokładniej niż świeca miesięczna).
SYGNAŁ i WEJŚCIE: sygnał tygodniowy B lub NT jak w 152 (jedno na C tygodniowe); warunek miesięczny: fala miesięczna w górę jak wyżej oraz (wariant M2) ostatni zakończony miesiąc ma cenę nad chmurą i Tenkan ≥ Kijun (M0 = bez tego dodatkowego warunku). Okno wejścia jak w 152 (do pierwszego zamknięcia tygodnia < C tygodniowe lub 52 tyg.). Pierwszy dzień z: zamknięcie dzienne > poziom (B / max(NT,B)), nieosiągnięty zasięg miesięczny > zamknięcie (cel = najbliższy), dzienne 5/5 (D5 tak / nie), RR ≥ próg 3 / 5 / 10, ATR(14) ≥ 0,5 % ceny; raz na sygnał tygodniowy.
STOP: W = zamknięcie tygodnia < C tygodniowe (RR liczone do C tygodniowego, zarządzanie tygodniowe, cel: high tygodnia ≥ cel, cel pierwszy); D = stop dzienny B jak w 152 (ostatni potwierdzony dzienny dołek − 0,5 × ATR(14), wyjście przy dziennym low ≤ stop, cel przy dziennym high ≥ cel, stop pierwszy). Limit czasu 104 tygodnie od tygodnia sygnału (cele miesięczne są dalekie), wyjście po zamknięciu. Statystyki i bootstrap jak 152b (liczba, % celów / stopów / czasu, śr. %, E[R] obcięte 1–99 %, CI po miesiącach wejścia, połowy 2015–20 / 2021–26, vs SPY, seria strat na spółkę). Zestawy: B / NT × stop W / D × M0 / M2 × D5 × RR 3 / 5 / 10 = 48. Zastrzeżenia jak 152b. Kod `d59_miesieczne_cele.js`, `d59_analiza.py`, wynik `research/wyniki/r197_etap152c.md`.

## Etap 152d — Ichimoku: cel tygodniowy, stop tygodniowy, wejście dzienne na cofnięciu z RR ≥ 5 (protokół zapisany PRZED uruchomieniem)
Użytkownik, grudzień 2026: „Cel tygodniowy, stop tygodniowe, wejście dzienne zasięg 5R na dziennym”. Interpretacja (zapisana przed uruchomieniem): sygnał tygodniowy jak w 152 (warianty 0 / B / NT), ale wejście dzienne NIE wymaga zamknięcia nad B / NT (w 152b wymóg ten sprawiał, że cena była za daleko od C): pierwszy dzień po zamknięciu tygodnia sygnału, w którym zamknięcie dzienne > C tygodniowe, cel = najbliższy nieosiągnięty zasięg tygodniowy > zamknięcie (dzienne high od C < cel), RR = (cel − zamknięcie) ÷ (zamknięcie − C) ≥ próg 3 / 5 / 10, ATR(14) ≥ 0,5 % ceny; opcjonalnie dzienne 5/5 (D5 tak / nie). Okno: do pierwszego zamknięcia tygodnia < C lub 52 tyg. od sygnału. Zarządzanie tygodniowe: cel — high tygodnia ≥ cel (cel pierwszy), stop — zamknięcie tygodnia < C, limit 52 tyg. od sygnału. Bez warunku miesięcznego. Statystyki i bootstrap jak 152b; zestawy: 0 / B / NT × RR 3 / 5 / 10 × D5 = 18. Zastrzeżenia jak 152b; dodatkowo: wejście na cofnięciu to inna strategia niż wejście na wybiciu (wybór momentu po cofnięciu). Kod `d60_cofniecie.js` (kopia `d58_zgodnosc.js` bez warunku poziomu), wynik `research/wyniki/r198_etap152d.md`.

## Etap 152e — Ichimoku: punkt wejścia = niższy z poziomów NT i B; cel i stop tygodniowe; wejście dzienne (protokół zapisany PRZED uruchomieniem; poprawka po błędnych 152b / 152d)
Użytkownik, grudzień 2026: „jak masz niżej NT to bierzesz NT jako punkt wejścia, jak B jest niżej to B”. Poziom wejścia P = min(NT, B) (gdy NT ≤ C lub brak — P = B). Sygnał tygodniowy: 5/5 + fala w górę + C ≤ 26 tyg. (pierwszy taki tydzień na C, niezależnie od ceny względem B), jak w 152. Wejście dzienne: pierwszy dzień po zamknięciu tygodnia sygnału, w którym zamknięcie dzienne > P (i > C), cel = najbliższy nieosiągnięty zasięg tygodniowy > zamknięcie (dzienne high od C < cel), RR = (cel − zamknięcie) ÷ (zamknięcie − C) ≥ próg 3 / 5 / 10, ATR(14) ≥ 0,5 % ceny, opcjonalnie dzienne 5/5. Okno do pierwszego zamknięcia tygodnia < C lub 52 tyg.; zarządzanie tygodniowe jak 152b (cel: high tygodnia ≥ cel, pierwszeństwo celu; stop: zamknięcie tygodnia < C; limit 52 tyg.). Statystyki jak 152b, 6 zestawów (RR 3 / 5 / 10 × D5). Kod `d61_poziom_min.js`, wynik `research/wyniki/r199_etap152e.md`.

## Etap 152f — Ichimoku: jak często po wejściu przy tygodniowej Kijun cena osiąga zasięg N z fali miesięcznej (bez R; protokół zapisany PRZED uruchomieniem)
Użytkownik, grudzień 2026: „pomiń R, cele. Jak bym miał analizę na wykresie miesięcznym i zasięgi N z analizą fal i czasów to jak często z wejścia ok. Kijun na tygodniowym osiągnę zasięg N?”. Tylko sprawdzenie, nic na stronie. Dane jak w 152 (1 550 spółek z miesięcznymi plikami, tygodnie z dziennych bez dywidend, wejścia 2015-01 → 2026-12).
FALA MIESIĘCZNA na prefiksie miesięcy zakończonych przed tygodniem decyzji: zygzak `ICHI.piwoty`, próg clamp(3 × mediana (H−L)/C; 8–50 %), ostatnie trzy potwierdzone punkty A, B, C z C typ L, C nie starsze niż 36 miesięcy; zasięg N = C + (B − A) z `ICHI.zasiegi`; N musi być nieosiągnięty (tygodniowe high od tygodnia po zakończeniu miesiąca C < N) i leżeć nad zamknięciem.
WEJŚCIE „przy Kijun”: tydzień k, w którym tygodniowe Kijun(26) jest dotknięte od góry: poprzednie zamknięcie > Kijun, low tygodnia ≤ Kijun, zamknięcie ≥ Kijun; wejście na zamknięciu tygodnia; pierwsze takie dotknięcie na falę miesięczną (po C miesięcznym). Odniesienie „baza”: pierwszy tydzień fali miesięcznej, w którym zamknięcie > Kijun tygodniowe (bez wymogu dotknięcia). Zestawy także z warunkiem M2 (ostatni zakończony miesiąc: cena nad chmurą, Tenkan ≥ Kijun).
WYNIK (bez R, stopów i celów procentowych): czy tygodniowe high ≥ N w ciągu 26 / 52 / 104 / 156 tygodni, zanim tygodniowe zamknięcie < C miesięczne (unieważnienie fali); odsetek osiągnięcia, odsetek unieważnień, odsetek ani jedno, mediana tygodni do N (wśród osiągnięć), odległość do N (%), czas od C miesięcznego (miesiące). Horyzont liczony tylko dla wejść z dostępnymi danymi na cały horyzont (k + H ≤ koniec danych). Podział: M0 / M2, odległość do N (tercyle), czas od C (≤ 12 / > 12 mies.), połowy 2015–20 / 2021–26; bootstrap po miesiącach wejścia (5 000 losowań) dla odsetka osiągnięcia. Zastrzeżenia: przeżywalność, nakładanie wejść, brak korekty na wielokrotne testy. Kod `d62_kijun_N.js`, `d62_analiza.py`, wynik `research/wyniki/r200_etap152f.md`.

## Etap 153: portfel w stylu CEM10, ale z regułami Ichimoku / teorii Hosody (zapisane 2026-12-16 PRZED uruchomieniem)
Pytanie użytkownika: „badania jak przy CEM10, tylko zamiast średnich ichimoku — nie tylko linie, ale cała teoria Hosody ze wszystkich tomów”.
OGRANICZENIE: nie mam tekstu książek Hosody; używam tego, co koduje nasz silnik `docs/js/ichimoku.js` (kopia `research/dane/ichimoku_silnik.js`): 5 linii (9 / 26 / 52, chmura, Chikou), fale I / V / N / P / Y z punktami A–B–C, zasięgi V, N, E, NT, liczby czasu Kihon (9, 17, 26, 33, 42, 51 …) od punktu zwrotnego. Reszty teorii (np. dalsze tomy: fale złożone, cykle sezonowe, analiza „równych czasów” poza silnikiem) NIE testuję — zapis w wynikach.
Dane: miesięczne OHLC 1 824 spółek USA z plików użytkownika (od 2005-01, korekta o splity; przeżywalność: dzisiejsze duże spółki — zawyża wszystkie warianty podobnie), SPY (Adj Close) z yfinance. Decyzja na zamknięciu miesiąca q (dane ≤ q; zygzak, próg, chmura liczone na prefiksie), zwrot w miesiącu q+1 (zamknięcie → zamknięcie). Ocena od 2010-01 do 2026-11 (połowy: 2010–17 / 2018–26). Warunek: ≥ 60 świec historii.
Reguły wspólne (jak CEM10): ranking po zwrocie 6 mies., do 10 pozycji równych wag (1/10 aktualnej wartości portfela przy zakupie, bez rebalansowania), brak NOWYCH zakupów gdy SPY < SMA 12 mies., koszt 0,1 % na stronę, gotówka 0 %, wyjście po spełnieniu reguły wyjścia (zamknięcie miesiąca). Jeśli spółka znika z danych, pozycja zamknięta po ostatniej cenie.
Warianty (zamknięta lista, bez dostrajania):
 P0 CEM10: 6M > 30 %, zamknięcie > SMA 10 mies.; wyjście < SMA 10.
 P1 linie (san'yaku): zamknięcie > górna krawędź chmury, Tenkan ≥ Kijun, zamknięcie ≥ zamknięcie sprzed 26 mies. (Chikou); wyjście: zamknięcie < dolna krawędź chmury.
 P2a fala N: ostatnie 3 potwierdzone punkty A–B–C z C = dołek, wiek C ≤ 36 mies., typ fali N (korekta płytsza niż A), zamknięcie > B (wybicie szczytu fali); wyjście: maksimum miesiąca ≥ N lub zamknięcie < C.
 P2b jak P2a, wyjście: maksimum ≥ E lub zamknięcie < C.
 P3 komplet: wejście P1 ORAZ warunek fali P2a (zamknięcie > B, typ N, C ≤ 36 mies.), wyjście: zamknięcie < dolna krawędź chmury LUB < C LUB maksimum ≥ E.
 P4 czas: wejście P1 ORAZ miesiąc wejścia w oknie ±1 od liczby Kihon (9, 17, 26, 33, 42, 51) liczonej od dołka C ostatniej fali w górę (C ≤ 52 mies. wstecz); wyjście P1.
Kontrole: S = SPY kup-i-trzymaj (Adj Close); B = koszyk wszystkich spółek spełniających warunek historii, równe wagi, rebalans miesięczny.
Miary: CAGR, zmienność, Sharpe, maks. obsunięcie, średnia liczba pozycji, % czasu zainwestowany, liczba transakcji; różnica miesięcznego zwrotu vs B i vs SPY (bootstrap blokowy 12 mies., 5 000), CAGR w połowach.
Kryterium „działa”: CAGR > SPY w OBU połowach ORAZ dolna granica 95 % różnicy vs B > 0. Charakter rozpoznawczy (CEM10 dobierany na starszych latach).
Część B (zdarzeniowa, wszystkie spółko-miesiące 2010–2026, bez portfela): zwrot 12 i 36 mies. do przodu ponad medianę wszystkich spółek tego miesiąca, dla grup cech Hosody: typ fali (I / V / N / P / Y), położenie ceny w fali w górę (< B, B–N, N–E, > E), san'yaku, okno czasu Kihon od C, chmura (cena nad / w / pod), Chikou. Mediana grupy w miesiącu, średnia po miesiącach, bootstrap po miesiącach (5 000); „potwierdzone”: CI > 0 w obu połowach.

## Etap 154: „Betting Against Beta” (Frazzini, Pedersen 2014) na naszych danych (zapisane 2026-12-18 PRZED uruchomieniem)
Pytanie użytkownika: „sprawdź tę teorię na naszych danych”. Teza: akcje o niskiej becie mają wyższą alfę (płaska linia SML); czynnik BAB (długo niska beta z dźwignią do beta 1, krótko wysoka beta z delewarowaniem do beta 1) daje dodatnią alfę.
Dane: uniwersum PIT z `research/dane/uniwersum.parquet` (styczeń 2012–2026, top 500 USA po kapitalizacji, raportujące 10-K, bez wykluczonych sektorów, lista z danego stycznia obowiązuje przez rok) + miesięczne ceny `ceny_m.parquet` (kolumna adj, z dywidendami, od 2006) + SPY (Adj Close, miesięczny) jako rynek, stopa wolna od ryzyka = 3-mies. T-bill (yfinance ^IRX, miesięczna), jeśli niedostępna to 0 (zapis w wynikach).
Beta (odstępstwo od FP: miesięczne, nie dzienne zwroty): σ_i i σ_m z 36 ostatnich miesięcy (min 24), ρ z 60 (min 36), β_ts = ρ·σ_i/σ_m, β = 0,6·β_ts + 0,4·1 (shrinkage jak FP). Tylko dane ≤ miesiąca decyzji, zwrot w kolejnym miesiącu. Ocena: decyzje 2012-01…2026-10.
Testy: (1) kwintyle po becie, równe wagi, rebalans miesięczny (też kwintyle po zmienności σ_i): zwrot, zmienność, Sharpe, beta portfela, alfa CAPM (regresja nadwyżki vs nadwyżka SPY, błędy HAC 6 mies.); (2) czynnik BAB wg FP (wagi rangowe, k = 2 / Σ|z − z̄|, r_BAB = (r_L − rf)/β_L − (r_H − rf)/β_H): średnia, Sharpe, alfa vs SPY (HAC), połowy 2012–18 / 2019–26; (3) praktyczne wersje bez dźwigni i krótkiej sprzedaży (konto emerytalne, tylko long): 20 najmniejszych bet równe wagi, najniższy kwintyl; vs SPY, vs wszystkie spółki równe wagi; CAGR, DD, Sharpe, połowy. Kryterium „teoria potwierdzona”: alfa BAB > 0 z |t| > 2 w całym okresie ORAZ dodatnia średnia w obu połowach; dla long-only: Sharpe niskiej bety > Sharpe wszystkich spółek w obu połowach.
Zastrzeżenia z góry: uniwersum największych spółek (FP: wszystkie spółki, także małe), brak kosztów finansowania dźwigni poza rf, miesięczne betay mniej dokładne, przeżywalność ograniczona (uniwersum PIT, spółki wycofane liczone do ostatniego notowania).

## Etap 155: wyjścia z momentum na 100 największych spółkach USA (zamiennik Nasdaq 100) (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika: „strategia na Nasdaq 100 z momentum, wyjścia: średnia, Kijun czy inny wskaźnik? Wejścia znam” → wejście = CEM10; „zrób uniwersum zastępcze i daj znać, jak wybierałeś 100 spółek”; „Kijun z samych zamknięć to nie Kijun”.
Uniwersum zastępcze (to NIE jest Nasdaq 100 — brak historycznego składu NDX i informacji o giełdzie): w każdym styczniu 2012–2026 100 największych spółek wg kapitalizacji (cena × liczba akcji z SEC) z `uniwersum.parquet` (raportujące 10-K, bez Financial / Basic Materials / Energy / Utilities / Real Estate; jeden ticker na CIK), lista obowiązuje przez cały rok kalendarzowy i służy tylko do WEJŚĆ (pozycja zostaje do sygnału wyjścia, także gdy spółka wypadnie z listy). Zawiera spółki z NYSE, spółki później przejęte / wycofane są w niej do końca notowań.
Wejście (CEM10, bez zmian): zwrot 6 mies. > +30 %, zamknięcie > SMA 10 mies., ranking po 6M malejąco, do 10 pozycji (1/10 wartości portfela przy zakupie, bez rebalansowania), brak NOWYCH zakupów gdy SPY < SMA 12 mies., koszt 0,1 % na stronę, gotówka 0 %, decyzja na zamknięciu miesiąca, zwrot w następnym; decyzje 2012-01…2026-10.
Wyjścia (zamknięta lista, sprzedaż po zamknięciu miesiąca po spełnieniu warunku):
 Grupa 1 — z zamknięć, pełne uniwersum (ceny `ceny_m` z dywidendami, 205 tickerów): X0 zamknięcie < SMA 10 (CEM10); X1 < SMA 6; X2 < SMA 8; X3 < SMA 12; X4 < SMA 15; X5 trailing −15 % od maks. zamknięcia od zakupu; X6 −20 %; X7 −25 %; X8 zamknięcie < minimum zamknięć z 10 mies.; X9 zwrot 6M < 0; X10 SMA 10 LUB trailing −25 %; X11 spółka poza top 20 wg 6M wśród listy roku.
 Grupa 2 — Ichimoku z prawdziwymi maksimami / minimami (miesięczne OHLC z yfinance, tylko spółki, które nadal mają notowania: 169 z 205; brakuje 36 przejętych / wycofanych, np. CELG, TWX, ATVI, VMW — przeżywalność; ta grupa i jej odniesienie liczone TYLKO na tych 169): K1 zamknięcie < Kijun (26 mies.); K2 zamknięcie < Tenkan (9); K3 Tenkan < Kijun; K4 zamknięcie < dolna krawędź chmury; K5 K3 LUB K4; oraz odniesienia X0, X2, X3, X6 policzone na tych samych 169 (porównanie uczciwe).
Odniesienia: SPY, QQQ (kup-i-trzymaj, zwrot całkowity), koszyk równych wag z listy rocznej (rebalans miesięczny).
Miary: CAGR, zmienność, Sharpe (rf = ^IRX), maks. obsunięcie, średni czas trzymania (mies.), liczba transakcji, % czasu w rynku; połowy 2012–18 / 2019–26; różnica miesięcznego zwrotu vs X0 (bootstrap blokowy 12 mies., 5 000).
Kryterium „wyjście lepsze od SMA 10”: wyższy CAGR w OBU połowach ORAZ dolna granica 95 % różnicy miesięcznej vs X0 > 0. Osobno raportuję wyjścia z mniejszym obsunięciem (DD lepsze o ≥ 5 pp przy CAGR nie niższym o więcej niż 2 pp). Charakter rozpoznawczy (CEM10 dobierany na starszych latach), brak korekty na wielokrotne testy.

## Etap 156: momentum + pullback tygodniowy do SMA 10 / 20 / 40 / 50 na 100 największych spółkach USA (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika: „sprawdź momentum i pullback tygodniowy wykres do średnich SMA 10, 20, 40, 50; sprawdź które pullbacki działają przy tych 100 największych po kapitalizacji; jak wybierasz”.
Uniwersum: jak w etapie 155 — w każdym styczniu 2012–2026 100 największych wg kapitalizacji (cena × liczba akcji z SEC; `uniwersum.parquet`, spółki 10-K, bez Financial / Basic Materials / Energy / Utilities / Real Estate); lista roku obowiązuje przez ten rok kalendarzowy. Ceny tygodniowe z yfinance (Open / High / Low / Close nieskorygowane o dywidendy, Adj Close do zwrotów) tylko dla spółek, które nadal notują (ok. 169 z 205 tickerów): przeżywalność (36 przejętych / wycofanych brakuje) — zapis w wynikach. Zdarzenia 2012-01 … 2026-09 (zwroty do przodu do 52 tyg.).
Definicje (tygodniowe świece, dane ≤ tygodnia zdarzenia):
 Momentum M1: zwrot 26 tyg. ≥ +30 % (jak CEM10), M2: spółka w górnej 1/5 listy roku wg zwrotu 26 tyg. i zwrot 26 tyg. > 0. Trend: SMA_L rośnie (SMA_L > SMA_L sprzed 4 tyg.).
 Pullback do SMA_L (L ∈ {10, 20, 40, 50} tyg.): w poprzednim tygodniu zamknięcie > SMA_L, w tygodniu zdarzenia minimum ≤ SMA_L a zamknięcie ≥ SMA_L (dotknięcie i obrona); pierwsze takie zdarzenie, jeśli w 4 poprzednich tygodniach minimum > SMA_L. Warunek: M (M1 lub M2) w tygodniu zdarzenia ORAZ trend SMA_L rosnący.
 Baza porównawcza: wszystkie spółko-tygodnie z listy roku spełniające M (bez względu na pullback) oraz wszystkie spółko-tygodnie listy.
Miary: zwrot do przodu 4 / 13 / 26 / 52 tyg. (Adj Close); nadwyżka pullbacku nad medianą bazy M z tego samego tygodnia (mediana grupy w tygodniu, średnia po tygodniach), bootstrap po miesiącach (5 000; zdarzenia i okna nakładają się — CI orientacyjne), połowy 2012–18 / 2019–26; liczba zdarzeń; odsetek dodatnich.
Transakcja: wejście po zamknięciu tygodnia zdarzenia, wyjście przy pierwszym tygodniowym zamknięciu < SMA_L tego samego L (lub po 52 tyg.): średni zwrot, odsetek wygranych, średni czas, CAGR puli (stały kapitał: exp(Σ ln(1 + r) / Σ lat) − 1) vs SPY w tych samych okresach.
Kryterium „pullback działa”: nadwyżka 26 tyg. > 0 z dolną granicą CI > 0 w całym okresie ORAZ dodatnia średnia w obu połowach. Charakter rozpoznawczy, brak korekty na wielokrotne testy (4 długości × 2 definicje momentum × 4 horyzonty).

## Etap 157: czy CEM10 i GLB można ulepszyć (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika: „przeanalizuj GLB i CEM10 i samo SPY i sprawdź czy możemy to jeszcze jakoś ulepszyć”. Uniwersum i silnik jak 156c (100 największych wg kapitalizacji co styczeń, miesięczne z tygodniowych zamknięć, 10 miejsc po 1/10 wartości, koszt 0,1 %/stronę, 2012–2026-09, przeżywalność).
Warianty CEM10 (zmiana jednego parametru naraz, baza: zwrot 6 mies. > 30 %, cena > SMA 10, ranking po 6 mies., N = 10, nowe zakupy tylko SPY > SMA 12): okno zwrotu 3 / 6 / 9 / 12 mies.; próg 0 / 15 / 30 / 50 %; SMA wyjścia 6 / 8 / 10 / 12; N 5 / 10 / 15 / 20; filtr SPY: brak / tylko nowe zakupy (baza) / też wyjście do gotówki; dodatkowo wyjście trailing −20 / −25 % od szczytu pozycji; warunek bliskości szczytu (cena ≥ 90 % maks. 12 mies.); ranking po zwrocie 12−1; mieszanka CEM10 + GLB (miejsca zajęte przez sygnały obu, wspólna reguła wyjścia: pod SMA 10 mies.).
Warianty GLB: potwierdzenie ≥ 13 / 26 tyg.; wyjście SMA 30 tyg. / 40 tyg. / trailing −25 %; z filtrem SPY.
Ocena: tylko spójność, nie maksimum — wariant „ulepsza”, jeśli CAGR i Sharpe są wyższe od bazy w OBU połowach (2012–18, 2019–26) i maks. DD nie jest gorszy o > 3 pp. Ok. 35 wariantów bez korekty na wielokrotne testy → wyniki rozpoznawcze; nic na stronie. Dodatkowo opis bazy (SPY, GLB, CEM10): udział czasu w gotówce, liczba transakcji, średni czas trzymania, najgorsze 12 mies., udział lat 2019–26 w wyniku.

## Etap 158: CEM5 — ograniczyć obsunięcie bez utraty CAGR (zapisane 2026-12-21 PRZED uruchomieniem)
Cel użytkownika: „badania nad CEM5, żeby nie zejść z CAGR, a ograniczyć DD”. Baza: CEM5 z etapu 157b (100 największych wg kapitalizacji co styczeń, miesięcznie, 5 miejsc po 1/5 wartości, zwrot 6 mies. > 30 %, cena > SMA 10 mies., ranking po 6 mies., nowe zakupy tylko SPY > SMA 12, wyjście pod SMA 10, koszt 0,1 %/stronę; CAGR 29,0 %, DD −36,4 %; 2012–18 / 2019–26 CAGR 17,4 / 40,1 %).
Zmiany (jedna naraz, potem kombinacja): (R1) ranking po zwrocie 6 mies. ÷ zmienność 12 mies.; (R2) wykluczenie spółek o zmienności 12 mies. powyżej mediany listy; (R3) wykluczenie ceny > 1,3 × SMA 10; (R4) wagi odwrotnie do zmienności (waga/1,0 = mediana zmienności listy ÷ zmienność, przycięte do 0,5–1,5); (S1) SPY < SMA 12 → sprzedaż połowy każdej pozycji; (S2) SPY < SMA 12 → całość do gotówki; (S3) brak nowych zakupów, gdy SPY > 10 % poniżej maksimum 12 mies.; (P1) sprzedaż pozycji po spadku miesięcznym > 15 %; (P2) trailing −30 % od szczytu pozycji; (F1) wolne miejsca (gotówka) w SPY, gdy SPY > SMA 12; (N6) N = 6 i N = 7 (więcej pozycji — dla porównania). 
Ocena: wybór wariantów na DISCOVERY 2012–18: CAGR_disc ≥ baza − 1,5 pp i maks. DD_disc lepszy niż baza. Wybrane warianty + kombinacja wszystkich wybranych sprawdzane na HOLDOUT 2019–26 (bez dalszych poprawek). „Sukces” = na całym okresie CAGR ≥ 27,5 % (baza −1,5 pp) i maks. DD ≥ −30 % (poprawa ≥ 6 pp), w obu połowach CAGR nie gorszy niż baza −2 pp i DD nie gorszy niż baza. Liczba prób ~12 + kombinacja, bez korekty na wielokrotne testy; przeżywalność (170 z ~205 tickerów) zawyża wyniki. Nic na stronie.

## Etap 159: strategia przecięć EMA 10 / 20 na wykresie miesięcznym, top 50 po kapitalizacji (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika: „sprawdź strategię przecięć EMA 10/20 na miesięcznym, top 50 po kapitalizacji”.
Uniwersum: w każdym styczniu 2012–2026 50 największych wg kapitalizacji z `uniwersum.parquet` (spółki 10-K, bez Financial / Basic Materials / Energy / Utilities / Real Estate, jedna na CIK), lista obowiązuje cały rok. Ceny: `ceny_m.parquet` (miesięczne Adj Close, także spółki wycofane → BEZ błędu przeżywalności, o ile spółka ma ceny). EMA 10 i 20 z miesięcznych zamknięć (wygładzanie 2/(n+1), start od pierwszego notowania, wynik używany dopiero po ≥ 24 miesiącach historii).
Reguła: sygnał „w rynku” na koniec miesiąca t, gdy EMA10 > EMA20; pozycja trzymana przez miesiąc t+1 (zwrot z miesiąca t+1, bez zaglądania w przyszłość). Przecięcie w górę = wejście, w dół = wyjście.
Warianty portfela: (A) każda z 50 spółek ma stałą wagę 1/50 gdy sygnał włączony, inaczej gotówka 0 % (jak slot w CEM); (B) cały kapitał równo podzielony na spółki z włączonym sygnałem (gdy brak — gotówka). Koszt 0,1 % od wartości zmian wag, zmiana listy w styczniu wlicza się do obrotu.
Odniesienia: koszyk top 50 równych wag rebalansowany miesięcznie (kup i trzymaj), SPY, oraz kapitalizacyjny koszyk top 50 nie jest liczony.
Miary: CAGR, zmienność, maks. DD, Sharpe (rf = 0), połowy 2012–18 / 2019–26, średnia część czasu w rynku, liczba transakcji (wejść), średni zwrot transakcji, odsetek wygranych, średni czas trzymania; dodatkowo mediana najgorszego 12-miesięcznego okresu. Kryterium „strategia działa”: CAGR i Sharpe wyższe niż koszyk top 50 (kup i trzymaj) w OBU połowach. Jedna reguła, brak dostrajania parametrów (10 / 20 zadane przez użytkownika) → brak problemu wielokrotnych testów. Nic na stronie.

## Etap 160: Tenkan/Kijun i sam Kijun na wykresie miesięcznym, top 50 po kapitalizacji (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika: „przecięcia Tenkan/Kijun lub sam Kijun na miesięcznym w tych top 50”. Uniwersum i silnik jak etap 159 (50 największych co styczeń 2012–2026, koszt 0,1 %, warianty A: 1/50 na spółkę, reszta gotówka, i B: równo na spółki w sygnale), ale linie liczone z PRAWDZIWYCH miesięcznych High / Low (`ohlc_top100.parquet`, yfinance, 169 spółek; pokrycie top 50: 88–100 % slotów w roku, brakuje spółek wycofanych → lekka przeżywalność; koszyk odniesienia = ta sama podgrupa kup i trzymaj). Tenkan = (najwyższy High 9 mies. + najniższy Low 9 mies.) / 2, Kijun = to samo dla 26 mies. (ze świec miesięcznych z bieżącą). Sygnał „w rynku” na koniec miesiąca t → pozycja w t+1: (K) zamknięcie > Kijun; (TK) Tenkan > Kijun. Porównanie: koszyk kup i trzymaj, SPY, EMA 10/20 (etap 159) na tej samej podgrupie nie jest powtarzane. Kryterium: CAGR i Sharpe wyższe niż koszyk w OBU połowach. Dwie reguły zadane przez użytkownika, bez dostrajania. Nic na stronie.

## Etap 161: Senkou Span B (52 tygodnie), wykres tygodniowy, top 50 po kapitalizacji (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika (kontynuacja etapów 159–160): „sprawdź span B ten 52 tygodnie”. Interpretacja: Senkou Span B = (najwyższy High 52 tyg. + najniższy Low 52 tyg.) / 2 na świecach tygodniowych; sygnał „w rynku” na koniec tygodnia, gdy zamknięcie > Span B. Dwie wersje: (S0) linia niewysunięta (bieżący środek zakresu 52 tyg.), (S26) Span B tak jak na wykresie Ichimoku, czyli wysunięta o 26 tyg. do przodu (porównanie z wartością sprzed 26 tyg., górna lub dolna krawędź chmury nie jest brana — tylko sam Span B). Pozycja w następnym tygodniu. Uniwersum: 50 największych co styczeń 2012–2026 (jak etapy 159–160), ceny tygodniowe z `tyg_top100.parquet` (170 spółek z danymi, pokrycie slotów ok. 90–100 %, brak spółek wycofanych → lekka przeżywalność; koszyk odniesienia = ta sama podgrupa kup i trzymaj), daty znormalizowane do poniedziałku, High/Low/Close nieskorygowane o dywidendy (split-adjusted), zwroty z Adj Close, koszt 0,1 %. Warianty portfela A (1/50 na spółkę, reszta gotówka) i B (równo na spółki w sygnale). Kryterium: CAGR i Sharpe wyższe niż koszyk w OBU połowach (2012–18 / 2019–26). Okres 52 tyg. zadany przez użytkownika, brak dostrajania. Nic na stronie.

## Etap 162: każda linia Ichimoku z osobna, wykres miesięczny, top 50 (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika: „sprawdź każdą linię z osobna z ichimoku na wykresie miesięcznym dla tego top 50”. Uniwersum, dane i silnik jak etap 160 (50 największych co styczeń 2012–2026, prawdziwe miesięczne High/Low z `ohlc_top100.parquet`, pokrycie ok. 95 %, koszt 0,1 %, warianty A: 1/50 na spółkę, reszta gotówka, i B: równo na spółki w sygnale; koszyk odniesienia = ta sama podgrupa kup i trzymaj). Sygnał „w rynku” na koniec miesiąca t → pozycja w t+1, gdy zamknięcie jest nad linią: (1) Tenkan (9), (2) Kijun (26), (3) Senkou Span A wysunięta o 26 mies. (jak na wykresie), (4) Senkou Span B (52) wysunięta o 26 mies., (5) Span A niewysunięta, (6) Span B niewysunięta, (7) Chikou: zamknięcie > zamknięcie sprzed 26 mies. (Chikou nad ceną z tamtego czasu). Parametry standardowe 9 / 26 / 52, bez dostrajania. Kryterium: CAGR i Sharpe wyższe niż koszyk w OBU połowach (2012–18 / 2019–26). Nic na stronie.

## Etap 162b: te same linie Ichimoku, top 20 i top 100 (zapisane 2026-12-21 PRZED uruchomieniem)
Pytanie użytkownika: „a top 100 albo top 20?”. Dokładnie test z etapu 162 (siedem linii, wykres miesięczny, prawdziwe High/Low, koszt 0,1 %, warianty A i B, koszyk kup i trzymaj tej samej podgrupy jako odniesienie), zmienia się tylko rozmiar listy: 20 lub 100 największych co styczeń 2012–2026; w wariancie A waga 1/20 lub 1/100 na spółkę. Pokrycie slotów danymi podane w wynikach (spółki wycofane bez High/Low → przeżywalność). Kryterium jak w etapie 162. Nic na stronie.

## Etap 163: wszystkie wskaźniki techniczne na top 50, miesięcznie (zapisane 2026-12-22 PRZED uruchomieniem)
Pytanie użytkownika: „sprawdź wszystkie wskaźniki jakie możesz znaleźć na tych top 50 … które naprawdę działa … podaj 5 najlepszych i narysuj krzywą kapitału z DD”.
Dane i silnik jak etap 162 (50 największych co styczeń 2012–26, miesięczne OHLC z `ohlc_top100.parquet`, bez wolumenu → bez wskaźników wolumenowych; koszt 0,1 %, sygnał z końca miesiąca t → pozycja w t+1, warianty A: 1/50 na spółkę w sygnale, reszta gotówka; B: równo wśród spółek w sygnale). Wskaźniki (długa pozycja gdy warunek spełniony; ~150 sygnałów, parametry z zakresu spotykanego w podręcznikach, nie dobierane do wyniku): ceny vs SMA/EMA, przecięcia SMA/EMA, MACD (kilka ustawień), RSI (>50, >60 i wejście/wyjście na przecięciach), Stochastic, ROC/momentum, Donchian (wybicie + wyjście), Bollinger, Keltner/ATR, Supertrend, Parabolic SAR, ADX/DI, Aroon, CCI, Williams %R, TRIX, Awesome Oscillator, Coppock, regresja liniowa (nachylenie), KAMA, HMA, Heikin-Ashi, bliskość maksimum 12 mies., chmura Ichimoku (z 162).
Kryterium „działa”: CAGR ORAZ Sharpe powyżej koszyka kup-i-trzymaj tej samej listy w OBU połowach (2012–18, 2019–26). Ranking 5 najlepszych: wynik = min po połowach (Sharpe sygnału − Sharpe koszyka), jeden najlepszy wariant na rodzinę wskaźników. Dodatkowo: wybór wg połowy 2012–18 i wynik na 2019–26 (test poza próbą). Ostrzeżenie o wielokrotnych testach (~300 konfiguracji): oczekiwane przypadkowe „zwycięzcy”; wynik końcowy interpretuję z tą poprawką. Nic na stronie.

## Etap 164: Keltner i Supertrend na większej liczbie spółek + dobór spółek (zapisane 2026-12-22 PRZED uruchomieniem)
Pytanie użytkownika: „sprawdź keltnera i super trend na większej ilości spółek, sam sprawdź dobieranie spółek tak żeby wyniki były powtarzalne i najlepsze”.
Dane: miesięczne OHLC z yfinance dla unii 500 największych (spółki 10-K bez wykluczonych sektorów, jak w 162/163) 2012–26; spółki wycofane bez danych → przeżywalność (podane pokrycie slotów). Lista: N największych co styczeń, N ∈ {20, 50, 100, 200, 500}. Koszt 0,1 %, sygnał z końca miesiąca t → pozycja w t+1, wynik 2012-01…2026-10, połowy 2012–18 / 2019–26.
Sygnały (siatka z góry, bez dopasowywania): Keltner(n, m) wybicie nad EMA(n) + m·ATR(n), wyjście pod EMA(n): n ∈ {8, 10, 12, 14}, m ∈ {1,2; 1,5; 1,8; 2,0}; Supertrend(n, m): n ∈ {5, 7, 10, 14}, m ∈ {1,5; 2; 3}. 28 sygnałów.
Dobór spółek spośród spółek w sygnale: S0 wszystkie (równe wagi, wariant B z 163); wybór K ∈ {10, 20} spółek wg rankingu: momentum 6 mies. (S1), momentum 12−1 (S2), siła trendu = (cena − EMA) ÷ ATR (S3), niska zmienność 12 mies. (S4), jakość Q (S5; średni percentyl w roku: marża netto, brutto, FCF, gotówka netto ÷ kap., −SG&A ÷ zysk brutto, −capex ÷ zysk z `cechy.parquet`; spółki bez danych = 0,5). Pozycje trzymane, dopóki sygnał trwa; wolne miejsca zajmuje najlepsza wg rankingu spółka w sygnale; waga 1/K, reszta gotówka.
Kryteria powtarzalności (z góry): (1) udział konfiguracji siatki, które mają CAGR i Sharpe powyżej koszyka tej samej listy w obu połowach; (2) mediana przewagi Sharpe'a po siatce; (3) udział startów 2012…2020 (do 2026-10), w których CAGR > koszyka; (4) wybór parametrów i doboru wg Sharpe'a 2012–18 → wynik 2019–26 (poza próbą). „Najlepszy i powtarzalny” = przechodzi (1) ≥ 60 % siatki i (4) na wielu N. Wielokrotne testy: ~1 400 konfiguracji, wynik interpretuję ostrożnie. Nic na stronie.

## Etap 165: Keltner (dobór wg siły trendu) vs CEM10 na tych samych danych (zapisane 2026-12-22 PRZED uruchomieniem)
Pytanie użytkownika: „porównaj teraz to do naszego CEM10 na tych samych danych”. Dane i listy jak etap 164 (N = 100 / 200 / 500 największych co styczeń 2012–26, wersja A: ceny z wycofanymi spółkami `ceny_m.parquet` (adj), wersja B: OHLC ocalałych). CEM10 jak w etapach 155–158: kandydat = spółka z listy roku, 6-mies. zwrot > +30 % i zamknięcie > SMA 10 mies., ranking wg 6-mies. zwrotu, 10 miejsc, zakup 1/10 wartości portfela (bez rebalansowania), nowe zakupy tylko gdy SPY > SMA 12 mies., wyjście zamknięcie < SMA 10 mies. (lista roku tylko do wejść), koszt 0,1 %/stronę, sygnał z końca miesiąca → pozycja w następnym. Spółka znikająca z cen = sprzedaż po ostatniej cenie. Porównanie: CAGR, DD, Sharpe, połowy 2012–18 / 2019–26, starty 2012–20. Keltner(10;1,5) K10 i Supertrend(10;3) K20 z etapu 164 (pochodzą z wybranych ustawień, CEM10 ma ustawienie stałe — przewaga wyboru po stronie Keltnera). Nic na stronie.

## Etap 166: Keltner / Supertrend / CEM10 na próbie kontrolnej S&P 500 1996–2011 (zapisane 2026-12-22 PRZED uruchomieniem)
Pytanie użytkownika: „weź dane S&P 500 które mamy te 30 lat i sprawdź jak to działało na próbie kontrolnej”. Dane 30-letnie z EODHD (`eodhd.duckdb`) zginęły z kontenerem, EODHD zwraca 401 → nowe dane: yfinance miesięcznie 1990–2026 (^GSPC, aktualni członkowie S&P 500 z Wikipedii; brak historii zmian składu → spółki wycofane z indeksu NIE są w danych = przeżywalność, zawyża wszystko, także koszyk). Skład roku Y = aktualni członkowie z „Date added” ≤ 1 stycznia Y (brak daty = wchodzi), lista roku = N (100; kontrolnie 50) o największym 12-mies. obrocie dolarowym (cena×wolumen) z grudnia poprzedniego roku (przybliżenie kapitalizacji, brak akcji historycznych); lata z < 30 spółek pomijane.
Próba kontrolna = 1996-01 … 2011-12 (przed 2012, z którego pochodził wybór ustawień). Ustawienia STAŁE, bez strojenia: Keltner(10; 1,5) + dobór wg siły trendu K10 (i K20), Supertrend(10; 3) + siła trendu K20, CEM10 (jak etap 165). Porównanie z koszykiem i ^GSPC: CAGR, DD, Sharpe, najgorszy 12 m, połowy próby (1996–2003 / 2004–11). Dodatkowo (a) test samego indeksu ^GSPC: kup, gdy zamknięcie > EMA10 + 1,5·ATR10, wyjdź < EMA10 (gotówka 0 %) 1990–2026, (b) mediana siatki 28 ustawień Keltnera (n 8/10/12/14 × m 1,2/1,5/1,8/2,0) w próbie kontrolnej, (c) cały okres 1996–2026 jako opis. Kryterium „działa”: CAGR i Sharpe wyższe niż koszyk w OBU połowach próby kontrolnej. Koszt 0,1 %. Nic na stronie.

## Etap 167: te same strategie na danych bez przeżywalności 2007–2026 (`ceny_m.parquet`) i skąd niespójność KC vs CEM10 (zapisane 2026-12-22 PRZED uruchomieniem)
Pytanie użytkownika: „przetestuj na tym co mamy te twoje strategie, ale jak to się dzieje, że raz KC działa a raz CEM10”. Dane: `ceny_m.parquet` (EODHD, 2006–2026, ze spółkami wycofanymi, tylko zamknięcia skorygowane) — jedna metoda doboru list na CAŁYM okresie 2007–2026: N = 100 / 200 spółek o największym obrocie dolarowym (średnia 12 mies. z poprzedniego roku adj × wolumen). Ustawienia stałe, bez strojenia: Keltner(10;1,5) + siła trendu K10 / K20 / bez doboru, Supertrend(10;3) K20, CEM10 (jak etap 165), koszyk, SPY. ATR przybliżony z zamknięć × 2,04 (kalibracja z etapu 164), Supertrend z hl2 = zamknięcie (przybliżenie). Okresy: 2007–2011 (próba kontrolna, w tym 2008), 2012–2018, 2019–2026, całość; do tego zwroty rok po roku dla top 100. Kryterium „działa”: CAGR i Sharpe wyższe niż koszyk w obu połowach każdej próby; ocena spójności: w ilu latach z 20 każda strategia bije koszyk i jak zależy to od rynku (rok SPY wzrostowy / spadkowy). Nic na stronie.

### Korekta etapu 167c (2026-12-22): BŁĄD w etapach 164 i 165
W `d82_keltner_super.py` / `d83_bez_przezywalnosci.py` sygnał brany był z poprzedniego miesiąca (`sigv[p]`), ale ranking doboru spółek (siła trendu, momentum, zmienność) z miesiąca inwestycji (`arr[i] for i in mi`) = zaglądanie w przyszłość. Test `d91_test_zagladania.py` (te same ceny i listy 2012–26): Keltner(10;1,5) K10 z rankingiem z miesiąca inwestycji 23,3 % / Sharpe 1,23 (jak etap 165), z poprawnym rankingiem z poprzedniego miesiąca 17,1 % / 1,00; K20 19,9 → 15,1 %. Wyniki z doborem (S1–S5) z etapów 164 i 165 są NIEWAŻNE. Etapy 163 (`run` używa m − 1) i 166 (`sim` używa poprzedniego miesiąca) oraz CEM10 nie były dotknięte. Kod poprawiono (arr[i − 1]); pełny ponowny przebieg siatki 164 jeszcze niewykonany.

## Etap 168: wszystkie wskaźniki z literatury vs CEM10 i SPY na danych bez przeżywalności (zapisane 2026-12-22 PRZED uruchomieniem)
Pytanie użytkownika: „sprawdź jeszcze wszystkie wskaźniki jakie są opracowane do tej pory, jakie znajdziesz w literaturze, i sprawdź je na naszych danych i porównaj do CEM10 i SPY” (po tym, jak okazało się, że etap 163 porównywał tylko z koszykiem, a etapy 164–165 miały błąd).
Dane: `ceny_m.parquet` (EODHD, ze spółkami wycofanymi), miesięcznie, ceny skorygowane; tylko zamknięcia i wolumen → High / Low / Open przybliżone zamknięciem (H = L = C, Open = poprzednie zamknięcie), więc wskaźniki oparte na zakresie (ATR, Stochastic, Williams, ADX, Ichimoku, SAR, Supertrend, świece) są PRZYBLIŻONE i mniej wiarygodne niż etap 163 na prawdziwym OHLC; zwroty > +400 % w miesiącu usuwane jako błędy. Próba główna: 100 największych wg kapitalizacji z SEC bez wykluczonych sektorów (`uniwersum.parquet`), styczeń 2012–2026, połowy 2012–18 / 2019–26. Próba kontrolna 2007–2011: 100 o największym obrocie dolarowym (cena ≥ 10 USD) — lista słabsza, dlatego tylko jako kontrola.
Wskaźniki: wszystkie 186 z etapu 163 (silnik `d80_wskazniki.py`, sygnał z m − 1, bez zaglądania w przyszłość) + ok. 40 dodatkowych z literatury (OBV, MFI, Force Index, VPT, wolumen + trend, dual momentum Antonacciego, Mansfield RS, Minervini miesięczny, Weinstein etap 2, KST, PPO, DPO, CMO, TSI, Elder, Chandelier, Fisher, z-score, wstęga SMA, DEMA / TEMA, Halloween, SPY > SMA10 / SMA12 jako filtr rynku). Wariant A (1/N, reszta gotówka) i B (równo wśród spółek w sygnale), koszt 0,1 %.
Odniesienia: CEM10 (jak etap 165 / 167), SPY, koszyk top 100. Poziomy: L1 = CAGR i Sharpe > koszyka w obu połowach; L2 = CAGR i Sharpe > CEM10 w obu połowach (twarda poprzeczka); L3 = wybór z 2012–18 (top 5 wg Sharpe'a, po jednym na rodzinę) → wynik 2019–26 i próba kontrolna 2007–11 vs CEM10. ~460 konfiguracji → wielokrotne testy, wyniki orientacyjne. Nic na stronie.

## Etap 169: reguły z literatury, których nie było w 222 sygnałach etapu 168 (zapisane 2026-12-22 PRZED uruchomieniem)
Użytkownik: „sprawdź jeszcze raz to samo” (wskaźniki z literatury vs CEM10 i SPY) po przeglądzie literatury (`reports/Wskaźniki techniczne w literaturze.md`). Dane i listy jak etap 168 (`ceny_m`, 100 największych wg kapitalizacji z SEC bez wykluczonych sektorów 2012–26, połowy 2012–18 / 2019–26; kontrola 2007–11: 100 wg obrotu, cena ≥ 10 USD). Sygnał z końca miesiąca m − 1 → zwrot m.
Nowe reguły (rankingowe, 10 i 20 pozycji z 100, równe wagi, miesięczne przebudowanie, koszt 0,1 % × obrót): momentum 12−1 (Jegadeesh-Titman), 6−1, cena ÷ maksimum 12 mies. (George-Hwang), krótkoterminowe odwrócenie (najniższy zwrot 1 mies.), niska zmienność 12 mies., momentum skalowane zmiennością, momentum rezydualne względem SPY (Blitz, 36 mies.), niska zmienność idiosynkratyczna, frog-in-the-pan (z górnych 30 wg momentum 12−1 po najniższym ID), czynnik trendu (średnia cena ÷ SMA 3 / 6 / 12 mies., Han-Zhou-Zhu uproszczony), sezonowość (średni zwrot tego samego miesiąca z 5 lat, Heston-Sadka). Reguły sygnałowe: SMA 3 / 6 / 10 / 12 mies. z pasmem ±1 % (Brock-Lakonishok-LeBaron), warianty A / B jak w etapie 168. Dodatkowo CEM10 ze skalowaniem zmiennością (Barroso-Santa-Clara): ekspozycja = min(1, cel ÷ zmienność 6 mies. opóźniona o miesiąc), cel 15 % i 20 % rocznie, reszta w gotówce 0 %, bez dźwigni.
Kryterium: CAGR wyższy niż CEM10 w obu połowach (twarde); drugorzędnie Sharpe i DD oraz kontrola 2007–11 (CAGR i Sharpe > CEM10). Ograniczenia: tylko zamknięcia miesięczne, zmienność idiosynkratyczna i MAX z danych miesięcznych (przybliżenie), kontrola 2007–11 ma za krótką historię dla okien 36 mies. Nic na stronie; ~60 konfiguracji, wyniki orientacyjne.

## Etap 170: top 10 spółek wg F-score Piotroskiego (zapisane 2026-12-22 PRZED uruchomieniem)
Użytkownik: „sprawdź teraz wybór spółek score-F Piotroskiego top 10”. Tylko sprawdzenie.
Dane: fakty SEC z datą złożenia (`sec_pelne.parquet`; zysk brutto / koszt sprzedaży z `fundamenty.parquet`), akcje `akcje_sec.parquet` (dei, korekta o splity), ceny `ceny_m.parquet` ze spółkami wycofanymi. Point-in-time: dla stycznia Y tylko fakty złożone do 31 I Y; ostatni rok obrotowy i dwa poprzednie. Portfel od końca stycznia Y do końca stycznia Y+1 (II 2012 – XI 2026).
9 punktów Piotroskiego: ROA > 0; OCF > 0; ROA wyższe r/r; OCF > zysk netto; dług długoterminowy ÷ aktywa nie wyższy r/r (brak długu = zaliczony); płynność bieżąca wyższa; liczba akcji nie wzrosła (> 0,5 %); marża brutto wyższa; rotacja aktywów wyższa. Wymagane ≥ 8 z 9 policzalnych (brak = 0 pkt).
Uniwersa: 100 i 500 największych wg kapitalizacji (bez wykluczonych sektorów, `uniwersum.parquet`). Wybór: 10 o najwyższym F, remisy wg kapitalizacji (większa pierwsza); równe wagi w styczniu, bez przebudowy w roku, koszt 0,1 % × obrót. Dodatkowo (opisowo): wszystkie F ≥ 8 równymi wagami, 10 o najniższym F. Odniesienia na tych samych miesiącach: CEM10 (top 100), koszyk, SPY. Test grupowy: nadwyżka mediany 12 / 36 mies. F ≥ 7 vs reszta (top 500), CI bootstrap po latach. Kryterium: CAGR i Sharpe top 10 > SPY w obu połowach (2012–18, 2019–26). Ograniczenia: Piotroski opisywał F-score dla tanich (wysokie B/M) małych spółek — tu duże spółki; XBRL od 2009, brak próby kontrolnej przed 2012.

## Etap 171: Conservative Formula, G-score Mohanrama i gross profitability, top 10 (zapisane 2026-12-22 PRZED uruchomieniem)
Użytkownik: „tak, przetestuj Conservative Formula, G-score i gross profitability top 10”. Tylko sprawdzenie. Dane, uniwersa (100 i 500 największych), okres (II 2012 – XI 2026), koszt 0,1 % i odniesienia (CEM10, koszyk, SPY) jak etap 170; fakty SEC złożone do daty wyboru.
- **Conservative Formula** (Blitz, van Vliet 2018): co kwartał (koniec I / IV / VII / X) połowa uniwersum o niższej zmienności 36 mies.; w niej średnia rang: wypłata netto dla akcjonariuszy (dywidendy 12 mies. ÷ cena + zmiana liczby akcji z 24 mies., ujęta rocznie, ze znakiem minus) i momentum 12−1; top 10 równymi wagami (oryginał: top 100 z 1000; dodatkowo opisowo top 50).
- **G-score** (Mohanram 2005), 8 punktów względem mediany branży (SIC 2 cyfry, min. 5 spółek, inaczej całe uniwersum): ROA, CFO ÷ aktywa, CFO > zysk, zmienność ROA i zmienność wzrostu sprzedaży (niższa; dane roczne z 5 lat, min. 3 — oryginał: kwartalne), R&D, capex i reklama ÷ aktywa (brak danych = 0). Rocznie w styczniu, top 10, remisy wg kapitalizacji.
- **Gross profitability** (Novy-Marx 2013): (przychody − koszt sprzedaży) ÷ aktywa; rocznie w styczniu, top 10; brak zysku brutto = poza rankingiem.
Kryterium: CAGR i Sharpe top 10 > SPY w obu połowach (2012–18, 2019–26). Opisowo: top 50, porównanie z CEM10. Ograniczenia: duże spółki, XBRL od 2009, brak próby przed 2012.

## Etap 172: Conservative Formula razem z momentum i CEM10 (zapisane 2026-12-22 PRZED uruchomieniem)
Użytkownik: „przetestuj Conservative Formula z momentum i CEM10 razem”. Tylko sprawdzenie. „Razem” rozumiem na trzy sposoby (CF ma już momentum 12−1 w środku):
- **A. Dwa portfele obok siebie:** CF top 10 + CEM10 w proporcji 50 / 50 (opisowo 25 / 75 i 75 / 25), wyrównywane co miesiąc.
- **B. CEM10 na spokojnej połowie:** reguły CEM10 bez zmian (6 mies. > 30 %, cena > SMA10, SPY > SMA12, 10 miejsc), ale kandydaci tylko z połowy uniwersum o niższej zmienności 36 mies. (pierwszy krok CF).
- **C. CEM10 z rankingiem CF:** jak B, kolejność zakupów wg wyniku CF (wypłata netto + momentum 12−1) zamiast zwrotu 6 mies.
- **D. CF z ochroną CEM10:** wybór CF top 10 (co kwartał); spółka trzymana tylko, gdy cena > SMA10 i SPY > SMA12, inaczej jej część w gotówce (sprawdzane co miesiąc).
Uniwersa 100 i 500 największych, II 2012 – XI 2026, koszt 0,1 %, odniesienia CF, CEM10, SPY. Kontrola 2007–11 tylko dla B i CEM10 (lista wg obrotu; CF wymaga liczby akcji od 2010). Kryterium: CAGR i Sharpe > SPY w obu połowach; dodatkowo porównanie z CEM10 (CAGR, obsunięcie, Sharpe). ~16 wariantów. Nic na stronie.

## Etap 173: koszyk „marża FCF, mały dług, wzrost” ze sprzedażą po dwóch słabych latach (zapisane 2026-12-23 PRZED uruchomieniem)
Użytkownik wkleił zestaw zasad („Sprawdź to na naszych danych i zrób krzywą kapitału”). Tylko sprawdzenie.
Dane: top 500 spółek 10-K bez wykluczonych sektorów (`uniwersum.parquet`), fakty SEC złożone do 31 I roku Y, ceny `ceny_m.parquet` (ze spółkami wycofanymi; po zniknięciu ceny pieniądze w gotówce do następnego przeglądu). II 2012 – XI 2026, równe wagi przy zakupie, koszt 0,1 % obrotu, gotówka 0 %.
- **Wejście:** zysk netto > 0; marża FCF (OCF − capex) / przychody ≥ 10 %; gotówka ≥ dług albo dług / kapitał ≤ 0,5 (dług = długo- i krótkoterminowy, brak tagu = 0); przychody CAGR 3 lata ≥ 5 %.
- **Wybór:** N spółek o najwyższej marży FCF; limit sektora 25 % (sektory wg SIC: technologia, zdrowie, dobra podstawowe, komunikacja i media, dobra uznaniowe, przemysł i reszta).
- **Sprzedaż (B, zasada użytkownika):** w styczniu, gdy przychody lub zysk netto spadły r/r w obu ostatnich latach obrotowych (albo brak danych); wolne miejsca uzupełniane z listy, bez wyrównywania wag. Wariant A: co styczeń wybór od nowa.
- Warianty: N 15 / 20 / 25 × limit tak / nie × A / B (12). Główny: N = 20, limit, B. Dodatkowo bez NVDA. Odniesienia: cała pula spełniająca wejście, wszystkie 500 (równe wagi), SPY.
- Testy grupowe (liczby z wklejonego tekstu): górna 1/5 po marży FCF i pula vs reszta, nadwyżka mediany po 36 / 60 m; 1000 losowych koszyków 20 spółek z górnej 1/5 — jak często biją średnią po 1 / 2 / 3 latach.
Ocena: „działa”, jeśli CAGR i Sharpe > SPY w obu połowach (II 2012 – XII 2018, I 2019 – XI 2026). Nic na stronie.
Poprawka danych po pierwszym uruchomieniu (2026-12-23, zasady bez zmian): brakowało capex części spółek (inne tagi SEC, np. Eli Lilly, NVIDIA od 2022) → `d101_sec_capex.py` pobiera wszystkie tagi capex. NVIDIA za lata obrotowe 2013–2021 nadal bez capex (własny tag spółki), więc do 2023 nie może wejść do koszyka.

## Etap 174: które wskaźniki fundamentalne (i ich zestawy) dają więcej niż S&P 500 (zapisane 2026-12-23 PRZED uruchomieniem)
Użytkownik: „sprawdź wszystkie wskaźniki fundamentalne lub ich zestaw, które dają lepszy wynik niż samo sp500 … co tak naprawdę pomaga w wyborze spółek”. Tylko sprawdzenie.
**Dane:** uniwersum PIT top 500 (bez wykluczonych sektorów) UZUPEŁNIONE o duże spółki, których brakowało (Alphabet, Visa, Disney, Avago/Broadcom, Celgene, Red Hat … ręczna mapa CIK, liczba akcji = średnia rozwodniona); nowe pełne pobranie SEC companyfacts (10-K, lata obrotowe, fakty złożone do 31 I). Ceny ze spółkami wycofanymi. SPY z dywidendami.
**Wskaźniki (~65, kierunek ustalony z góry):** marże, zwroty na kapitale, efektywność kosztów, wzrost 1/3/5 lat, stabilność, dług i płynność, wypłaty i liczba akcji, wycena, wielkość, F-score; dla porównania momentum 12−1 i niska zmienność.
**Budowa portfela (wybór co styczeń, trzymanie rok, koszt 0,1 % obrotu):** K1 = 20 najlepszych z 500 równo; K2 = 20 najlepszych ze 100 największych równo; K3 = najlepsze 100 z 500 ważone kapitalizacją (najbliższe budowie S&P 500).
**Zestawy:** wszystkie pary i trójki (średnia percentyli), K1 i K2.
**Podział:** odkrywanie = starty I 2012 – I 2018, sprawdzian = starty I 2019 – I 2026 (do XI 2026).
**Ocena:** wskaźnik „pomaga”, jeśli CAGR > SPY w obu okresach w co najmniej 2 z 3 budów; siła = t-statystyka miesięcznej nadwyżki. Punkt odniesienia dla przypadku: 2000 losowych koszyków w każdej budowie (jak często bije SPY w obu okresach). Zestawy: 50 najlepszych z odkrywania (wg t nadwyżki) → średni wynik w sprawdzianie vs losowe i vs SPY; to samo w odwrotną stronę. Wyróżnione zestawy: test bez największego zwycięzcy i z przeglądem w IV / VII / X. Tysiące prób → najlepszy wynik zawsze częściowo przypadkowy. Nic na stronie.

## Etap 175 — ROIC co kwartał + niski dług + wysokie marże (zapisane PRZED uruchomieniem)
User: „sprawdź kwartalnie ROIC rebalansing i do tego nisko dług i wysokie marże. Czy da to coś.” Check only.
- Dane: SEC companyfacts 10-Q i 10-K (`sec_kwartalne175.parquet`), PIT wg daty złożenia; strumienie = ostatnie 12 miesięcy (rok + narastająco − narastająco rok wcześniej), bilans z ostatniego raportu. Uniwersum `uniwersum174` (500 największych ze stycznia, obowiązuje cały rok), II 2012 – XI 2026, koszt 0,1 % obrotu, 20 spółek po równo.
- ROIC = EBIT 12 m × (1 − podatek ≤ 35 %, domyślnie 21 %) ÷ (kapitał własny + dług − gotówka); ≤ 0 w mianowniku = brak. Dług = dług ÷ aktywa (mniej = lepiej); brak tagów długu przy odsetkach > 0,3 % aktywów = brak danych, nie zero. Marża = operacyjna 12 m.
- Warianty: A ROIC; B ROIC + niski dług; C ROIC + marża; **D ROIC + dług + marża (główny, średnia rang percentylowych)**; E progi: D/E ≤ 0,5 i marża operacyjna ≥ 15 %, z tego 20 o najwyższym ROIC. Każdy: raz w roku (koniec I) i co kwartał (główny termin: koniec II / V / VIII / XI, po sezonie wyników; pierwszy zakup koniec I 2012).
- Pytanie 1: czy kwartalnie lepiej niż rocznie (ten sam wariant, te same dane)? Pytanie 2: czy D lepsze niż A? „Tak” = wyższy CAGR w obu okresach (do I 2019 / od II 2019) i t różnicy ≥ 2; „bije SPY” = CAGR > SPY w obu okresach.
- Odporność: pozostałe terminy kwartalne (I/IV/VII/X, III/VI/IX/XII), N 10 / 30, ze 100 największych, marża netto i FCF zamiast operacyjnej, neutralnie sektorowo, bez 3 największych zwycięzców, bufor (sprzedaż dopiero poza 40. miejscem).

## Etap 176 — ROIC ze 100 największych (zapisane przed uruchomieniem)
User: „A weź ROIC i top 100 po kapitalizacji”. Check only. Dane i silnik z etapu 175 (poprawiony ROIC), 100 największych co styczeń, 20 o najwyższym ROIC po równo, raz w roku (główny) i co kwartał; odporność: 10 / 30 spółek, bez 3 największych zwycięzców; porównanie: cała setka po równo i SPY.

## Etap 177 — fundamenty od nowa: najpierw kontrola danych, potem testy (zapisane 2026-12-23 PRZED uruchomieniem)
Użytkownik: „No to badałeś i nagle wychodzi że ROIC nie działa. To jak ty badałeś te fundamenty. Zrób to porządnie”. Tylko sprawdzenie, nic na stronie. Pytanie: które wskaźniki fundamentalne pomagają wybierać spółki (w obrębie ~500 największych) i zarabiać więcej niż S&P 500.

**B. Jedna ekstrakcja.** Surowe SEC companyfacts → jeden kod dla danych rocznych i kwartalnych (10-K, 10-Q i korekty), punkt w czasie wg daty złożenia (najnowsza wartość znana w dniu decyzji). Strumienie = ostatnie 12 miesięcy, bilans = ostatni raport (≤ 480 dni). Dług = długoterminowy (część długa + bieżąca) + krótkoterminowe pożyczki i papiery, bez leasingu operacyjnego i bez podwójnego liczenia; brak tagów długu przy kosztach odsetek > 0,3 % aktywów = brak danych, nie zero.

**A. Kontrola danych (przed testami; progi ustalone z góry).**
1. Zewnętrzna: roczne sprawozdania z yfinance (ok. 2022–2026), wszystkie spółki z uniwersum 2023–2026 jeszcze notowane. Zgodność = różnica ≤ 5 % (przychody, zysk netto, aktywa, kapitał, przepływy operacyjne), ≤ 10 % (capex, gotówka z inwestycjami krótkoterminowymi, zysk operacyjny, zysk brutto), dług: różnica ≤ większa z (15 % długu, 2 % aktywów). Próg zaliczenia: ≥ 95 % zgodnych spółko-lat (pierwsza grupa), ≥ 90 % (pozostałe); pokrycie (my mamy wartość, gdy yfinance ma) ≥ 90 %.
2. Wewnętrzna (wszystkie lata od 2009 — jedyna dla lat sprzed 2022): aktywa ≥ gotówka i ≥ aktywa obrotowe, zobowiązania + kapitał ≈ aktywa (±5 %), zysk brutto = przychody − koszt; naruszenia < 2 % obserwacji. Skoki: dług znika przy trwających odsetkach, pole, które było, znika, zmiana > 10× rok do roku (błąd jednostek) → przejrzane i oznaczone jako brak.
3. Lista spółek: 2026 wobec `docs/data/lista.json` (≥ 95 % spółek z USA z pierwszej setki, ≥ 90 % z 500), obecni członkowie S&P 500 (dodani przed danym rokiem, pierwsze 100 wg kapitalizacji) obecni w danym roczniku; skoki kapitalizacji bez ruchu ceny (> 1,5× lub < 0,67× ponad zmianę ceny) sprawdzone; duże obroty bez przypisanego CIK wypisane i przypisane.
Pole, które nie przejdzie po poprawkach, wypada z testu razem ze wskaźnikami, które go używają. Ograniczenie z góry: dla 2009–2021 nie ma niezależnego źródła (EODHD fundamenty niedostępne).

**C. Test.**
- Uniwersum: 500 największych ze stycznia roku Y (bez wykluczonych sektorów), decyzje na koniec I / IV / VII / X 2012–2026, zwroty miesięczne II 2012 – XI 2026, ceny ze spółkami wycofanymi (po zniknięciu gotówka).
- Sygnał = średnia rang percentylowych z 4 ostatnich przeglądów (odpowiednik 4 terminów przeglądu i trzymania 12 miesięcy); przed 2012 przeglądy z I 2011 – X 2011 liczone na uniwersum 2012.
- Miara główna: co miesiąc regresja przekrojowa (Fama–MacBeth) zwrotu na rangę cechy z kontrolą sektora (zmienne zero-jedynkowe) i wielkości (ranga log kapitalizacji); t Newey–West (3 opóźnienia). Współczynnik = różnica zwrotu między najlepszą a najgorszą spółką, % rocznie. Dodatkowo bez kontroli sektora, kwintyle (równe wagi i wg kapitalizacji) i top 20.
- Cechy i kierunek ustalone z góry (lista w `d117`), w tym ROIC w dwóch definicjach (kapitał + dług − gotówka oraz kapitał + dług). Zestawy tylko te, z góry: jakość (SG&A ÷ zysk brutto, marża FCF, marża netto, zysk brutto ÷ aktywa); ROIC + wypłaty + mniej akcji (uwaga: wybrany na starych danych 2012–18); ROIC + niski dług + marża (175); wycena (E/P, FCF/P, EBIT/EV); wszystko razem. Żadnego przeszukiwania par i trójek.
- Wybór 2012 – I 2019, sprawdzian II 2019 – XI 2026. „Pomaga” = w wyborze przechodzi poprawkę Benjaminiego–Hochberga (FDR 5 %, jednostronnie, po wszystkich cechach i zestawach, wersja sektor + wielkość) ORAZ w sprawdzianie ten sam znak i t ≥ 1,65. „Bije S&P 500” = osobno: portfel top 20 lub górny kwintyl ma CAGR > SPY w obu okresach (to nie jest to samo, co „pomaga”).
- Uczciwie: oba okresy były już oglądane w etapach 130–176, więc sprawdzian nie jest dziewiczy; 7 lat daje mało mocy (brak przejścia ≠ dowód, że cecha nie działa).

**Doprecyzowania po kontroli danych (zapisane PRZED testem, 2026-12-23):**
- Kontrola A1: zysk operacyjny porównany z polem yfinance „as reported” (nasz jest z raportu, nieoczyszczony); po poprawkach ekstrakcji przechodzi 12 z 13 pól (przychody 99,0 %, zysk 99,0, aktywa 100, dług 95,8, gotówka 94,8, capex 92,6, EBIT 99,9). Zysk brutto: zgodność 96,4 %, ale pokrycie 84,9 % < 90 % → marża brutto, zysk brutto ÷ aktywa, SG&A ÷ zysk brutto i EV/zysk brutto WYPADAJĄ z testu głównego (pokazane informacyjnie); zestaw „jakość” = marża FCF + marża netto.
- Capex = środki trwałe + oprogramowanie i wartości niematerialne.
- Kontrola A3: stara lista (`uniwersum174`) pomijała m.in. UnitedHealth, Elevance, Cigna, Waste Management, Republic Services, Corning, Kimberly-Clark (sektory wg SIC) i Hershey / Constellation (kilka klas akcji) → nowa lista `uniwersum177` (`d121`): sektory jak na stronie (lista.json / GICS), dla pozostałych SIC z wyjątkami (6324, 4953, 4955); liczba akcji z okładki / średniej rozwodnionej; Hershey, Constellation, Alphabet, Visa wpisane ręcznie (przybliżenie).
- Ceny: błędy serii skorygowanej usuwane w `d123` (ON, MA: błąd skali ceny 10×).
- Lista cech i ich definicje: `d124_test.py` (zapisane przed uruchomieniem).

## Etap 178 — kafelek „Spełnia metodę” na danych historycznych USA (zapisane 2026-12-24 PRZED wynikami)
Użytkownik: „sprawdź, jak wybieram spółki GPW. Spełnia metodę — kafelek. I sprawdź wybieranie tych spółek na USA, daj krzywą kapitału”. Tylko sprawdzenie, nic na stronie.
- Kod aplikacji (`momentum/metoda.ocena` z main), karty budowane co kwartał (koniec I / IV / VII / X) tylko z faktów SEC złożonych do tego dnia; uniwersum: 1000 największych spółek 10-K ze wszystkich sektorów (`uniwersum178`; aplikacja: wszystkie ≥ 2 mld USD); trend z tygodniowych kursów yfinance, bez kursów (spółki wycofane) warunek trendu nie odrzuca — jak w aplikacji.
- Warianty z góry: A kafelek „Spełnia metodę” z progami GPW (7 %, 7 %, 4 lata dywidendy) — główny; B ta sama reguła z progami USA z aplikacji (10 %, 10 %, dywidenda lub skup); C obecny kafelek USA „Jakościowa”; D „Krótka lista” USA (bez oceny AI); A z regułą sprzedaży metody (kup, gdy wchodzi do kafelka; trzymaj, dopóki zero sygnałów sprzedaży).
- Portfel po równo wszystkich spółek z kafelka, przegląd co kwartał, koszt 0,1 %, po ostatnim notowaniu gotówka. Porównanie: SPY, wszystkie 1000 (równo i wg kapitalizacji). Start: pierwszy kwartał, w którym A ma ≥ 10 spółek (wcześniej brak 5–6 lat danych XBRL).
- Ocena: „działa”, jeśli CAGR > SPY w obu połowach okresu. Podane też obsunięcie, liczba spółek i porównanie z 1000 po równo.
- Kontrola: stan z X 2026 porównany z werdyktami w `docs/data/lista.json`.

## Etap 179 — co zwiększa szansę na +30 % w 2 miesiące (przypadki PANW i AVGO) (zapisane 2026-12-25 PRZED uruchomieniem)
Użytkownik: „co by wykryło ten wzrost i wczesne wejście … zwiększenie prawdopodobieństwa wykrycia takiego ruchu, nawet w krótkim terminie” (PANW +40 %, AVGO +30 % od początku XI 2026). Tylko sprawdzenie, nic na stronie; CEM5 bez zmian.
- Zbiór: 1000 największych spółek 10-K (`uniwersum178`, PIT), koniec każdego miesiąca I 2012 – IX 2026, ceny miesięczne EODHD ze spółkami wycofanymi (`d123`). Wynik: zwrot po 2 miesiącach.
- Trafienie = ≥ +30 %; wpadka = ≤ −20 %. Podawane ZAWSZE razem, plus średni zwrot ponad średnią wszystkich spółek z tego miesiąca (to decyduje o zarobku).
- Kontrola zmienności: spółki zmienne częściej mają i +30 %, i −20 %. Dlatego szansa oczekiwana = średnia w tym samym miesiącu i tym samym decylu zmienności (12 mies.); „krotność” = szansa w grupie ÷ oczekiwana.
- Sygnały (lista zamknięta): S1 momentum jak CEM5 (R6 > 30 %, cena > SMA10, SPY > SMA12); S2 S1 i górne 5 % R6; S3 S1 i spadek w ostatnim miesiącu (cofnięcie, PANW na początku XI); S4 cena ≤ 5 % od szczytu 12 mies.; S5 silna branża (mediana R6 spółek z tym samym 3-cyfrowym SIC w górnych 20 %); S6 S1 + S5; S7 przychody kwartału r/r ≥ 20 % i szybciej niż kwartał wcześniej; S8 S1 + S7; S9 spadek ≥ 25 % od szczytu 12 mies. (kontrola dla AVGO); S10 S9 + S7 (typ AVGO); S11 dobra reakcja na wyniki: w ostatnich 21 sesjach dzień wyników (8-K 2.02) i następny razem ≥ +5 pp ponad SPY przy wolumenie ≥ 1,5× średniej z 50 sesji; S12 S11 + S1; S13 S11 + S7; S14 Jakość ≥ 80 (kod aplikacji, percentyl z etapu 178); S15 S14 + S1; S16 najwyższy decyl zmienności (kontrola). S11–S13 tylko dla spółek z dziennymi kursami yfinance (bez części wycofanych) i porównane z tą samą grupą.
- Ocena: „pomaga”, jeśli średni zwrot ponad rynek > 0 z t ≥ 2 (średnie miesięczne, Newey–West 2) ORAZ dodatni w obu połowach (do 2019-06 / potem). Krotność trafień i wpadek opisowo. 16 testów → t ≥ 3 traktowane jako mocne, 2–3 jako słabe.
- Dodatkowo: ile spółek z sygnału faktycznie robi +30 % (precyzja) i jaką część wszystkich ruchów +30 % sygnał łapie (zasięg); które sygnały świeciły dla PANW i AVGO na koniec X i XI 2026.

## Etap 180 — co zapala i co podtrzymuje wzrosty > 50 % (zapisane 2026-12-25 PRZED uruchomieniem)
Użytkownik: „potwierdzić, co jest katalizatorem i co utrzymuje wzrost … weź wszystkie przypadki z tego roku, co urosły więcej niż 50 %, sprawdź na wszystkich aspektach … na pewno istnieją rozpoznawalne cechy, które można replikować z dużym prawdopodobieństwem”. Tylko sprawdzenie, nic na stronie.
**Dane nowe:** dzienne kursy i wolumen (yfinance), wszystkie 8-K z punktami i godziną (SEC), niespodzianki EPS i historia rekomendacji / cen docelowych (yfinance), krótka sprzedaż (FINRA), treść komunikatów wynikowych (SEC, załącznik 99), przychody / EBIT / zysk kwartalny (SEC).
**A. Zwycięzcy 2026:** spółki ≥ 1 mld USD na koniec I 2026 (lista sprzed ruchu), zwrot 2025-12-31 → 2026-12-24 ≥ +50 %. Rozbiór wzrostu dzień po dniu na: rynek (SPY), branżę (mediana spółek z tym samym SIC-3, ≥ 5 spółek, inaczej SIC-2), dni wyników (dzień 8-K 2.02 i następny), inne wiadomości spółki (dzień innego 8-K lub zmiany rekomendacji i następny), resztę bez wiadomości. To samo dla wszystkich pozostałych spółek (porównanie). Osobno: ile ruchu wyjaśnia wzrost przychodów, a ile zmiana wyceny (P/S). Wiadomości największych zwycięzców sprawdzone ręcznie w prasie.
**B. Cechy PRZED ruchem** (stan na 31 XII roku poprzedniego) zwycięzcy vs reszta: zmienność, wielkość, momentum 1/6/12 mies., odległość od szczytu, przychody r/r i przyspieszenie, marża i jej zmiana, wyjście ze straty, średnia niespodzianka EPS z 4 kwartałów, podwyżki minus obniżki cen docelowych 3 mies., krótka sprzedaż, wycena, rozwodnienie, momentum i przyspieszenie przychodów BRANŻY. Miara: AUC w 2026 i osobno w każdym roku 2013–2025; cecha „powtarzalna” = ten sam kierunek w ≥ 10 z 13 wcześniejszych lat i w 2026, także po wyrównaniu zmienności (decyle).
**C. Zapłon i podtrzymanie:** zapłon = dzień z wynikiem ≥ +8 pp ponad SPY przy wolumenie ≥ 2,5× średniej z 50 sesji, pierwszy od 60 sesji, 2013–2026, kurs ≥ 5 USD; spółki przejmowane (kurs zamrożony: zmienność 20 sesji po zapłonie < 0,7 % dziennie) wykluczone jako osobna grupa. Cechy znane do końca następnego dnia, zakup na zamknięciu 2. dnia po zapłonie, wynik po 126 sesjach ponad SPY; „trwa” = zwrot ≥ +30 %, „gaśnie” = ≤ −10 %. Rodzaj zapłonu: wyniki / inna wiadomość spółki / ruch całej branży / brak wiadomości.
Model (regresja logistyczna i drzewa wzmacniane) uczony na 2013–2020, sprawdzony na 2021–2025 i osobno 2026. „Wykrywalne” = górne 20 % wskazań poza próbą ma średni wynik ponad resztę z 95 % CI > 0 (bootstrap po miesiącach).
Podtrzymanie: cechy z pierwszych 63 sesji po zapłonie (utrzymanie kursu z dnia zapłonu, następne wyniki też lepsze i dobrze przyjęte, dalsze podwyżki cen docelowych, branża dalej silna), wynik liczony DOPIERO od 63. do 189. sesji, żeby nie mylić przyczyny ze skutkiem.
Uczciwie z góry: kursy dzienne i dane analityków tylko dla spółek nadal notowanych (przeżywalność); współwystąpienie wiadomości i ruchu nie dowodzi przyczyny; wynik może brzmieć „nie da się z dużym prawdopodobieństwem”.
**Dodatek do etapu 180 (zapisany po obejrzeniu wyników B i pierwszego przebiegu C, PRZED uruchomieniem D i E):** cechy sprzed ruchu ≈ przypadek (poza zmiennością), a po zapłonie średnio brak dalszej przewagi.
- **D. W trakcie:** w każdym roku 2013–2026 zwycięzcy (≥ +50 %) vs reszta: zmiana tempa przychodów (koniec − początek roku), zmiana marży, średnia niespodzianka EPS i udział raportów lepszych, dobre reakcje na raporty, podwyżki minus obniżki cen docelowych, zwrot „rodziny” (10 najbardziej skorelowanych z poprzedniego roku). AUC w każdym roku. To opis współwystępowania, NIE prognoza.
- **E. Każdy raport wynikowy jako moment wykrycia (2013–2026):** stan po raporcie (niespodzianka, reakcja dnia, przychody r/r i przyspieszenie, marża, seria kolejnych dobrych raportów, podwyżki cen docelowych w 2 dni, rodzina: zwrot i odsetek dobrych reakcji w ostatnich 30 sesjach, momentum, zmienność), zakup na zamknięciu 2 sesje później, wynik ponad SPY po 63 i 126 sesjach. Model uczony tylko na latach wcześniejszych (krocząco, test 2018–2026), górne 10 % wskazań w każdym roku. Reguły proste z góry: E1 niespodzianka > 0 i reakcja ≥ +5 %; E2 E1 + przyspieszenie przychodów ≥ 5 pp; E3 E2 + rodzina: ≥ 50 % dobrych reakcji; E4 E2 + seria ≥ 2 poprzednich dobrych; E5 E1 + podwyżki cen docelowych ≥ 3; E6 maruder: rodzina ma dobre reakcje (≥ 60 %) i rośnie, a spółka jeszcze nie raportowała i jest za rodziną w ostatnim miesiącu (zakup przed raportem).
- **F (dopisane po wynikach A–E, przed uruchomieniem F):** wejście E2 (lepszy raport + reakcja ≥ +5 % + przychody szybciej o ≥ 5 pp; zakup 2 sesje później), wyjścia: 126 sesji / strata −15 % / spadek −25 % od szczytu / pierwszy zły raport (wynik nie lepszy albo reakcja ≤ −5 %) / zły raport lub −25 % od szczytu; najdłużej 504 sesje. Portfel dzienny po równo otwartych pozycji, koszt 0,1 % na stronę, vs SPY i vs wszystkie spółki z dziennymi kursami po równo (to samo obciążenie przeżywalności). „Działa” = lepiej od obu w obu połowach (do 2019 / od 2020).

## Etap 181 — co daje większą pewność w momentum i czy da się wejść wcześniej (zapisane 2026-12-25 PRZED uruchomieniem)
Użytkownik: „jak zwiększyć prawdopodobieństwo wyboru dobrych spółek z momentum … CEM10 daje dużo fałszywych sygnałów, już po fakcie … złapać te środkowe ruchy? Jakie momentum, wolumen czy inne połączenie”. Tylko sprawdzenie; CEM5 / CEM10 w aplikacji bez zmian.
**Dane:** ceny i wolumen miesięczne EODHD ZE spółkami wycofanymi; 1000 największych (`uniwersum178`) i osobno 100 największych, 2012–2026. Kontrola na danych wcześniejszych: 2008–2011, 1000 spółek o największym obrocie (kapitalizacji brak), tylko cechy z ceny i wolumenu.
**A. Pula momentum** = R6 > 30 %, cena > SMA10, SPY > SMA12 (wejście CEM). W puli co miesiąc ranga cech i związek (IC) ze zwrotem 1 / 3 / 6 mies. ponad średnią puli:
- gładkość: R² trendu 12 mies., udział miesięcy dodatnich − ujemnych („żaba w garnku”), największy miesiąc ÷ cały ruch;
- wiek i faza: od ilu miesięcy R6 > 30 %, R3 − poprzednie R3 (przyspieszenie), R12−7, R12−1, R3, R1, odległość od SMA10, od szczytu 12 mies., od dołka 12 mies.;
- wolumen (obrót w USD): 3 mies. ÷ 12 mies., obrót w miesiącach wzrostowych ÷ spadkowych, obrót ÷ kapitalizacja, wzrost obrotu w ostatnim miesiącu;
- ryzyko: zmienność 12 mies., R6 ÷ zmienność;
- otoczenie: siła „rodziny” (10 najbardziej skorelowanych z 36 poprzednich mies.), R6 ponad rodzinę;
- fundamenty: przychody r/r, przyspieszenie; z danych dziennych (tylko spółki nadal notowane): ostatnia niespodzianka i reakcja na wyniki, obrót dni wzrostowych ÷ spadkowych 50 sesji.
**Wybór:** odkrywanie 2012–2018; do wyniku łączonego wchodzą cechy z |t| ≥ 1,5 dla 3 mies. i tym samym znakiem dla 1 i 6 mies. (równe wagi). Sprawdzian 2019–2026 i kontrola 2008–2011 bez zmian w doborze.
**B. Portfel:** zasady CEM (SPY > SMA12 do zakupów, wyjście < SMA10, 10 i 5 pozycji, koszt 0,1 %), ranking R6 (baza) vs wynik łączony vs R6 tylko w górnej połowie wyniku; listy 100 i 1000. Miary: CAGR, obsunięcie, Sharpe, odsetek zyskownych transakcji, „fałszywy sygnał” = transakcja zamknięta stratą w ≤ 4 mies. Szum: 200 losowych rankingów w tej samej puli.
**C. Wcześniejsze wejście** (pierwszy miesiąc sygnału od 6 mies.): W0 R6 > 30 % (baza); W1 R3 > 15 % i nowy szczyt 12 mies.; W2 nowy szczyt 12 mies. po ≥ 6 mies. bez szczytu; W3 W2 + obrót ≥ 1,5× średniej 12 mies.; W4 W2 + silna rodzina (górne 30 %); W5 przecięcie SMA10 od dołu z obrotem ≥ 1,5×; W6 R6 10–30 % i rosnący obrót i silna rodzina. Dla każdego: ile ruchu od dołka już minęło, zwrot 6 mies. ponad 1000 spółek, szanse +30 / −20 %, oraz portfel 10 pozycji z tym samym wyjściem.
**Ocena:** „poprawia” = wyższy CAGR i Sharpe niż baza w OBU okresach (2012–18, 2019–26) i lepszy od 95 % losowych rankingów w sprawdzianie. Momentum było już wielokrotnie testowane na tych latach, więc sprawdzian nie jest dziewiczy.
- **Dopisane po wynikach A, przed B i C:** reguła wyboru dała 7 cech (największy miesiąc ÷ ruch −, nad SMA10, od dołka, obrót 1 ÷ 6 mies., obrót wzrost ÷ spadek, przyspieszenie przychodów, reakcja na wyniki); w sprawdzianie większość słabnie. Ten sam znak we wszystkich trzech okresach mają miary GŁADKOŚCI (R², „żaba”, R6 ÷ zmienność, największy miesiąc −). Dodaję więc drugi wynik łączony „gładkość” z tych 4 cech, oznaczony jako dobrany PO obejrzeniu wszystkich okresów (niezależne wsparcie tylko z literatury: Da, Gurun, Warachka 2014).
- **D (dopisane po B i C, przed uruchomieniem): próba obalenia W3 i W5** (wejścia z obrotem ≥ 1,5×, lista 1000), bo pojedynczy portfel 10 spółek to duży szum. Siatka: próg obrotu 1,0 / 1,25 / 1,5 / 2 / 2,5 × przerwa bez szczytu 3 / 6 / 9 mies. (W3); próg obrotu (W5); 10 i 20 pozycji; 200 losowych kolejności zakupów spośród spółek z sygnałem; kontrola 2008–2011; bez 5 najlepszych transakcji; lista 500 zamiast 1000. Przechodzi, jeśli: (1) ≥ 80 % siatki z obrotem ≥ 1,25× bije bazę R6 Sharpe'em w obu okresach, (2) mediana losowych kolejności ma CAGR > SPY w obu okresach, (3) 2008–2011 lepiej niż baza R6, (4) bez 5 najlepszych transakcji nadal ≥ baza bez 5 najlepszych.

## Etap 182 — momentum od zera, bez założeń (zapisane 2026-12-25 PRZED uruchomieniem)
Użytkownik: „zwiększyć prawdopodobieństwo wybrania zwycięskich koni z fenomenu momentum. Sprawdź od początku bez żadnych założeń.” Żadnych progów z CEM (R6 > 30 %, SMA10, SPY > SMA12) ani z etapu 181. Tylko sprawdzenie.
**Zwycięski koń** = spółka w górnych 20 % z 1000 w kolejnych 6 miesiącach (przypadek: 20 %). Zawsze podawane też: szansa na dolne 20 %, szansa pobicia SPY, średni zwrot ponad SPY i ponad średnią spółkę. Horyzonty 1 / 3 / 12 mies. dodatkowo. Dane: ceny i obrót miesięczny ze spółkami wycofanymi, 2008 – XI 2026 (2008–11 lista wg obrotu, od 2012 wg kapitalizacji).
**A. Mapa zjawiska:** okno 1–24 mies. × pominięty ostatni miesiąc tak / nie × trzymanie 1 / 3 / 6 / 12 mies. × jak bardzo skrajni zwycięzcy (górne 20 / 10 / 5 / 2 / 1 %). Najlepszy punkt z 2008–2016 sprawdzony na 2017–2026.
**B. Uczenie od zera, krocząco (uczenie tylko na przeszłości z 6-mies. przerwą, test rok po roku 2013–2026):** wejście = wyłącznie surowe rangi 24 miesięcznych zwrotów i 12 miesięcznych obrotów, zmienność, stan rynku (SPY 1 / 3 / 6 / 12 mies., jego zmienność, rozrzut spółek). Trzy metody: regresja liniowa, drzewa wzmacniane, sieć neuronowa oraz ich średnia. Drugi wariant: tylko WEWNĄTRZ zwycięzców (górne 20 % wg średniej rang zwrotów z 3 / 6 / 9 / 12 mies.) z pełnym zestawem cech etapu 181 (28 + fundamenty). Porównanie: 10 / 20 / 50 najwyżej ocenionych vs najprostsze momentum (R12 bez ostatniego miesiąca; średnia rang).
**C. Kiedy momentum działa:** wynik górnych 10 % w następnych 6 mies. a stan rynku (SPY 12 i 24 mies., zmienność SPY, rozrzut, własny wynik momentum z 6 / 12 mies.); reguły włącz / wyłącz wybrane na 2008–2016, sprawdzone 2017–2026.
**D. Budowa portfela dla większej pewności:** liczba spółek 5 / 10 / 20 / 30 / 50, trzymanie 1 / 3 / 6 / 12 mies. (portfele zachodzące, bez stopów), wagi równe / odwrotność zmienności / kapitalizacja; miara: szansa pobicia SPY w dowolnym oknie 12 i 36 mies., CAGR, obsunięcie. Wybór na 2008–2016, sprawdzian 2017–2026.
**„Zwiększa prawdopodobieństwo”** = w teście odsetek zwycięskich koni wyższy niż najprostsze momentum o istotną różnicę (95 % CI z bootstrapu blokami 6-mies.) ORAZ wyższy średni zwrot. Jeśli nic nie przejdzie, to jest wynik.
- **Dopisane po pierwszym wyniku B, przed drugim przebiegiem:** cel uczenia (średnia ranga zwrotu) był źle dobrany do pytania — modele nauczyły się unikać zmienności (mniej zwycięzców i mniej przegranych). Drugi przebieg z celem wprost: (a) szansa bycia zwycięskim koniem (górne 20 %), (b) szansa dolnych 20 %, (c) zwrot ponad średnią spółkę przycięty do ±100 %; oceny: a, a − b, c; drzewa i regresja logistyczna / liniowa; te same lata testu i cechy. Oba przebiegi będą w raporcie.
- **E (dopisane po przebiegu 2, przed uruchomieniem E): kiedy zsiąść z konia.** Kupno N najsilniejszych, trzymanie dopóki spółka jest w pierwszych K×N rankingu (K = 1 / 2 / 5 / 10 / 20), siatka okien 3–12 mies. i N = 10 / 20 / 30, bez stopów; liczy się mediana z siatki, nie najlepszy punkt. Wybór K na 2008–2016, sprawdzian 2017–2026.

### Dopisek do etapu 182 (po obejrzeniu wyników)
Przebieg 2 uczenia (`d155`, cel wprost: szansa na konia), część E (`d157`, bufor rankingu) i część F (`d158`, skąd wzięła się przewaga nad SPY — po uwadze użytkownika) powstały PO obejrzeniu wcześniejszych wyników; traktować jako opis, nie potwierdzenie.

## Etap 183: dlaczego SPMO bije SPY, skoro mój portfel momentum prawie nie (pytanie użytkownika)
Zapisane przed uruchomieniem replik (po obejrzeniu rocznych stóp SPMO / SPY / MTUM z Yahoo). Tylko opis, bez zmian na stronie.
1. **Fakty:** SPMO, MTUM vs SPY od startu SPMO (koniec X 2015): CAGR, spadek, Sharpe, t (Newey–West 6), rok po roku, bez 3 najlepszych miesięcy, stan na koniec 2023.
2. **Długa historia tej samej zasady:** dane Kennetha Frencha: największe spółki (górna 1/5 wg kapitalizacji) × górna 1/5 momentum 12−1, ważone kapitalizacją, vs rynek; 1927–2026, 1963–, dekady, 2008–16, 2017–; bez kosztów.
3. **Replika SPMO** na naszych danych PIT od III 2012: 500 największych; wynik = zwrot 12 mies. bez ostatniego ÷ odchylenie (miesięczne, w indeksie dzienne); z obcięte ±3; score = 1+z albo 1/(1−z); 100 spółek z buforem 80/120; waga = kapitalizacja × score, limit min(9 %, 3 × waga rynkowa); dane z końca II i VIII, zmiana na koniec III i IX; koszt 0,1 %. Kontrola: korelacja i CAGR vs prawdziwe SPMO.
4. **Rozkład różnicy:** zmieniam po jednej cesze: wagi równe; 20 spółek; 1000 spółek; co miesiąc; momentum średnia 3/6/9/12 bez dzielenia przez zmienność. Potem wszystkie razem.
Rozstrzygam: czy różnicę robi waga (duże spółki), liczba spółek, okres (SPMO istnieje dopiero od X 2015) czy sposób liczenia.
Dopisek po obejrzeniu punktów 1–4: (5) mój portfel z etapu 182 w okresie SPMO; (6) replika z innymi parami miesięcy wymiany (6 możliwości); (7) wkład spółek w replice.

## Etap 184: ETF-y stylów (value, growth, quality, dywidendy, niska zmienność, momentum, małe, równe wagi, skup akcji) — który najlepszy (pytanie użytkownika)
Zapisane przed pobraniem. Tylko opis. Yahoo, kursy z dywidendami, dzienne → koniec miesiąca, do XI 2026; opłaty funduszy są w kursie, bez podatku.
Z każdego stylu 1–5 najstarszych / największych funduszy akcji USA (lista w `d161`). Porównanie WYŁĄCZNIE we wspólnych oknach: od najstarszych (2000), od 2007/08, od 2013, od startu SPMO; dodatkowo pełne życie każdego vs SPY z tych samych miesięcy, t (Newey–West), spadek, Sharpe, odsetek okien 10-letnich lepszych od SPY, dekady. Najdłuższa historia stylów: Kenneth French, największe spółki, od 1963 vs rynek (bez kosztów).
Ograniczenia z góry: zamkniętych funduszy nie ma w Yahoo (przeżywalność), część zmieniała indeks (SPHQ, XMMO, VIG), wybór najlepszego z ~35 zawyża wynik.

## Etap 185: symulacja ETF-u growth wstecz (prośba użytkownika: „dobieraj tak, jak jest w ETF, wyłuskaj spółki wzrostowe”)
Zapisane przed uruchomieniem. Tylko opis, bez zmian na stronie.
**Zasady S&P 500 Growth (IVW):** 500 największych spółek USA, wszystkie sektory (uniwersum178, ranking kapitalizacji, ze spółkami wycofanymi). Co roku na koniec grudnia, tylko raporty złożone do tego dnia. Wzrost: (a) zmiana zysku na akcję za 3 lata ÷ kurs, (b) wzrost przychodów na akcję za 3 lata rocznie (brak 3 lat → 2 lub 1), (c) zmiana kursu 12 mies. Taniość: wartość księgowa / kurs, zysk / kurs, przychody / kurs. Każdy wskaźnik obcięty do 5–95 percentyla, standaryzowany, brak = 0; wynik = średnia trzech. Sortowanie wg (miejsce we wzroście ÷ miejsce w taniości); pierwsze 33 % kapitalizacji = koszyk wzrostowy, ostatnie 33 % = koszyk value, środek dzielony wg odległości wyniku od obu koszyków. Waga = kapitalizacja. „Pure Growth” (RPG): sam koszyk wzrostowy, waga = wynik wzrostu.
**Okres:** I 2012 – XI 2026 (raporty SEC w danych od 2009 r.). Koszt 0,1 % obrotu.
**Kontrola:** korelacja miesięczna i zwrot vs prawdziwe IVW, RPG, IVE.
**Warianty (ustalone z góry):** 1) replika IVW; 2) koszyk wzrostowy ważony kapitalizacją; 3) replika RPG; 4) 50 / 20 / 10 spółek o najwyższym wyniku wzrostu, po równo i wg kapitalizacji; 5) 20 spółek wg pojedynczych wskaźników (przychody, zysk, kurs) i bez kursu; 6) replika value. Odniesienie: SPY, QQQ, SPMO, 1000 losowań po 20 spółek. Pokazuję wszystko, nie tylko najlepsze.
**Odporność:** rok po roku, 2012–16 / 2017–23 / 2024–26, bez 3 najlepszych miesięcy, bez NVDA, wymiana w innych kwartałach (III, VI, IX).
**Dalej wstecz:** przed 2012 nie mam raportów, więc: prawdziwe IVW od 2000 i duże drogie spółki Frencha od 1926.
Poprawka przed uruchomieniem etapu 185: lista 1000 spółek i ich kapitalizacja są z końca STYCZNIA, więc wymiana co roku na koniec stycznia (indeks: trzeci piątek grudnia; raporty dostępne w obu dniach są prawie te same). Pierwsza inwestycja II 2012. Ten sam szczegół w replice SPMO (etap 183: kapitalizacja przeliczana od grudnia zamiast stycznia) do poprawienia i sprawdzenia.

## Etap 186: GARP (wzrost po rozsądnej cenie) — pytanie użytkownika
Zapisane przed uruchomieniem. Tylko opis, bez zmian na stronie. Ta sama lista 500 największych, raporty złożone do dnia D, koszt 0,1 %, jak w etapie 185. II 2012 – XI 2026.
1. **Prawdziwe fundusze:** SPGP (zasady GARP dopiero od VI 2019; wcześniej ten sam ticker miał inny indeks), GARP iShares (od 2020) vs SPY, IVW, QQQ w tych samych miesiącach.
2. **Replika S&P 500 GARP:** wzrost = średnia z (zysk na akcję 3 l rocznie, przychody na akcję 3 l rocznie); 150 najwyższych; z nich 75 o najlepszej średniej z (dług ÷ kapitał własny odwrotnie, ROE, zysk ÷ kurs); waga = wynik wzrostu, limit 5 %; wymiana 2 razy w roku (koniec I i VI). Kontrola vs SPGP od VII 2019.
3. **PEG (Lynch):** C/Z ÷ wzrost zysku na akcję 3 l (%), tylko zysk > 0 i wzrost 5–50 %: 20 i 50 najniższych; wszystkie z PEG < 1; po równo i wg wielkości.
4. **Czy cena pomaga wśród rosnących:** siatka 3 × 3 (wzrost × zysk ÷ kurs), zwrot następnych 12 mies. po równo ponad średnią z 500, oraz portfel „górna 1/3 wzrostu i górna 1/3 taniości”; to samo ze wzrostem samych przychodów.
5. **Odporność:** 3 podokresy, bez 3 najlepszych miesięcy, inne miesiące wymiany, 500 losowań o tej samej liczbie spółek.
6. **Dalej wstecz (przybliżenie):** French od 1963, duże spółki: tanie × rentowne, tanie × szybko rosnące aktywa.

## Etap 187: 20 mocno wzrostowych, wzrost + momentum, GARP + momentum (prośba użytkownika)
Zapisane przed uruchomieniem. Tylko opis, bez zmian na stronie. II 2012 – XI 2026, spółki z wycofanymi, raporty złożone do dnia (stan z końca I / III / VI / IX), momentum z końca poprzedniego miesiąca, koszt 0,1 % obrotu, 20 spółek po równo.
**Pule:** wszystkie 500 (samo momentum = punkt odniesienia); koszyk wzrostowy ETF-u (S&P); górna 1/3 wzrostu zysku i przychodów; przychody na akcję ≥ 20 % rocznie („mocno wzrostowe”); przychody ≥ 20 % i zysk rośnie; przychody przyspieszają (r/r ostatniego kwartału > poprzedniego i > 10 %); GARP 75; szybko rosnące i tanie (1/3 × 1/3); PEG < 1. Dla wzrostu także pula 1000.
**Wybór 20:** (a) najwyższy wzrost bez momentum; (b) najwyższe momentum w puli; (c) suma rang wzrostu i momentum we wszystkich 500.
**Siatka, żeby nie wybierać najlepszego:** momentum = 6 mies. / 12−1 / średnia rang 3-6-9-12; wymiana co 1 / 3 / 12 miesięcy → 9 ustawień na pulę; podaję medianę, najgorsze i najlepsze.
**Pytanie rozstrzygające:** czy pula + momentum bije SAMO momentum z 500 przy tych samych ustawieniach (różnica miesięczna, t Newey–West; ile z 9), w trzech podokresach. **Placebo:** 200 losowych pul tej samej wielkości + momentum. Uznaję za poprawę tylko, gdy: lepsze w ≥ 7 z 9 ustawień, lepsze w ≥ 2 z 3 podokresów, powyżej 90. centyla placebo, i t ≥ 2 dla mediany. Dodatkowo SPY, QQQ, bez 3 najlepszych miesięcy.

## Etap 188: jakość + momentum (pytanie użytkownika)
Zapisane przed uruchomieniem. Tylko opis. Te same zasady co etap 187 (500 największych, 20 spółek po równo, 9 ustawień, mediana, placebo 200 losowych pul, porównanie z samym momentum i SPY, trzy podokresy, koszt 0,1 %).
**Pule:** S&P Quality (ROE, niski dług ÷ kapitał, niskie rozliczenia międzyokresowe = (zysk − gotówka operacyjna) ÷ aktywa; średnia z, braki = 0) — górna 1/3; zysk brutto ÷ aktywa — górna 1/3; zysk operacyjny ÷ (kapitał + dług) — górna 1/3; bez najgorszej 1/3 jakości S&P („bez śmieci”); ocena z aplikacji: wynik ≥ 80 i warunki („Jakościowa”) oraz górna 1/3 wyniku (oceny178, od pierwszej daty z ocenami; samo momentum i SPY w tym samym okresie). Dodatkowo suma rang jakość + momentum i 20 najlepszych jakościowo bez momentum.
**Poprawa zwrotu** = jak w etapie 187 (≥ 7 z 9, ≥ 2 z 3 podokresów, > 90. centyl placebo, t ≥ 2). **Poprawa ryzyka** (osobne pytanie): wyższy Sharpe i płytszy spadek w ≥ 7 z 9 ustawień oraz powyżej 90. centyla placebo.
Dopisek po obejrzeniu wyników etapu 188: pula „najgorsza 1/3 jakości” dodana jako lustro „bez śmieci” (nie była w protokole); placebo 100, nie 200 losowań; ocena aplikacji na 1000 spółek. Dodatkowo (opis, nie potwierdzenie): rozkład na składniki — ROE, dług, rozliczenia — osobno usuwana najgorsza 1/3 i osobno sama najgorsza 1/3.

## Etap 189: skan Finviz użytkownika
Zapisane przed uruchomieniem. Tylko opis. Filtry z linku: kapitalizacja ≥ 10 mld USD; 1 mies. > 0; 3 mies. > 0; kurs > średnia 200 dni (u nas średnia 10 miesięcznych zamknięć); beta < 2 (60 mies. do SPY, min. 24; brak = przechodzi); sortowanie malejąco po 6 mies. Lista 1000 największych z wycofanymi, II 2012 – XI 2026; osobno 2008–2011 (lista 500 największych wg obrotu, bez progu kapitalizacji).
Siatka: 5 / 10 / 20 pierwszych × wymiana co 1 / 3 mies. + „trzymaj, dopóki przechodzi filtry”. Równe wagi, koszt 0,1 %, puste miejsca = gotówka. Porównanie: to samo sortowanie bez filtrów (≥ 10 mld), bez każdego filtra po kolei, tylko jeden filtr, 200 losowań spośród przechodzących, SPY, QQQ. Podokresy, bez 3 najlepszych miesięcy, t. Dzisiejsza lista z bieżących kursów Yahoo.

## Etap 190: sortowanie po 6 miesiącach × beta (prośba użytkownika)
Zapisane przed uruchomieniem. Spółki ≥ 10 mld USD, sort malejąco po 6 mies., bez innych filtrów. Beta (60 mies. do SPY, min. 24; brak bety = osobno wykluczane poza „bez limitu”): bez limitu; < 2; < 1,5; < 1,2; < 1; < 0,8; > 1; > 1,2; > 1,5; > 2; 0,5–1,5; 1–2. Ustawienia: 5 / 10 / 20 spółek × (co miesiąc; co kwartał z 3 możliwymi startami) = 12; podaję medianę. Podokresy, 2008–2011 osobno, placebo: 60 losowych pul tej samej wielkości. Lista dzisiejsza dla każdego progu.

## Etap 191: momentum 6…12 i 6−1…12−1 × beta z 5 / 3 / 1 roku (prośba użytkownika)
Zapisane przed uruchomieniem. Spółki ≥ 10 mld USD, 12 ustawień jak w etapie 190 (mediana). Momentum J = 6…12 mies., z ostatnim miesiącem i bez („J−1” = od J miesięcy temu do miesiąca temu). Beta z miesięcznych stóp 60 / 36 / 12 mies. (min. 24 / 24 / 12). Limity: brak, < 2, < 1,5, < 1,2, < 1 → 14 × 13 = 182 kombinacje. Nie wybieram najlepszej komórki: oceniam wiersze i kolumny (mediany), oraz trwałość: korelacja rang komórek II 2012–VI 2019 vs VII 2019–XI 2026 i wynik 10 najlepszych z pierwszej połowy w drugiej. 2008–2011 osobno. Stabilność bety: korelacja bety z beta następnych 12 mies.

## Etap 192: przedziały kapitalizacji × momentum × beta (prośba użytkownika)
Zapisane przed uruchomieniem. Momentum 6 / 7 / 8 / 9 mies., beta 5 lat: bez limitu / < 2 / < 1,2; 12 ustawień z etapu 190 → mediana. Kapitalizacja bieżąca (styczniowa × zmiana kursu). Przedziały w USD: 2–5, 5–10, 2–10 (mid), 10–20, 20–50, 50–200, 10–200 (large), > 200 (mega), ≥ 10. Przedziały wg miejsca: 1–50, 51–100, 101–200, 201–500, 501–1000, 1–500, 1–1000. Dla każdego: średnia pula po równo (żeby odróżnić efekt wielkości od momentum), dwie połowy, trzy podokresy, koszt 0,1 % i 0,3 %. Ograniczenie: lista ma tylko 1000 największych, więc w późniejszych latach brakuje mniejszych mid-capów, a small-capów (< 2 mld) nie ma wcale — podaję liczebność pul po latach.

## Etap 193: beta przy wejściu i zmiana bety jako sygnał wyjścia (prośba użytkownika)
Zapisane przed uruchomieniem. Spółki ≥ 10 mld USD, 20 (i 10) najmocniejszych z 6 mies. co miesiąc, II 2012 – XI 2026, ze spółkami wycofanymi.
A. Beta 5 lat w dniu wejścia: < 0,5; 0,5–1; 1–1,5; 1,5–2; 2–3; > 3; brak. Zwrot następnych 1 / 3 / 6 / 12 mies.: średnia, mediana, % na plusie, % lepszych od SPY, % ≥ +50 % i ≤ −30 % w 12 mies.; dwie połowy.
B. Zmiana bety w 3 i 6 mies. (beta 5 lat, 3 lata, 1 rok): spada / bez zmian / rośnie (tercyle w grupie) → następne 1 / 3 / 6 mies. ponad średnią listy; t z szeregu miesięcznego (Newey–West). To samo dla spółek trzymanych.
C. Reguła wyjścia: 10 i 20 miejsc, beta < 2, trzymaj dopóki w pierwszych 3×N; dodatkowo sprzedaj, gdy beta (5 lat / 1 rok) przez 3 mies. spadła / wzrosła o ≥ 0,1 i ≥ 0,2 (1 rok: ≥ 0,3); ponowny zakup tej samej spółki dopiero po 3 mies. Porównanie: bez reguły i 100 losowych wyjść o tej samej częstości. Uznaję sygnał tylko, gdy lepszy od reguły bazowej dla obu N, w obu połowach i powyżej 95. centyla losowych.
Dopisek po obejrzeniu wyników etapu 193: wrażliwość reguły bazowej na próg wypadnięcia (pierwsze 1/2/3/5 × N), żeby podać zwykłe wyjście z rankingu.

## Etap 194: beta > 3 z bliska (prośba użytkownika po etapie 193)
Zapisane przed uruchomieniem, ale PO obejrzeniu etapu 193 (28 spółek, 140 przypadków, +29 % w 6 mies.) — to sprawdzanie znaleziska, nie nowy dowód.
1. Lista spółek i dat; ile niezależnych epizodów (przerwa ≥ 6 mies. = nowy); rozkład po latach.
2. Bez 1 / 3 / 5 spółek o największym wkładzie; średnia na spółkę zamiast na przypadek; bootstrap po spółkach (90 % przedział) nadwyżki nad SPY i nad resztą listy.
3. Progi 2,5 / 3 / 3,5 i szersza próba: 20, 50, 100 najmocniejszych; ≥ 10 mld i cała lista 1000; II 2008 – I 2012 osobno.
4. Droga: największy spadek w ciągu 12 mies. od wejścia (z końców miesięcy).
5. Portfel: do 5 i 10 spółek z betą > 3 spośród 20 / 50 / 100 najmocniejszych, wymiana co miesiąc, puste miejsca = gotówka albo SPY; oraz lista z etapu 193 bez limitu bety i z limitem < 2 dla porównania.
Uznaję za wiarygodne, gdy: przedział bootstrap > 0 wobec reszty listy, znak zgodny w obu połowach i dla progów 2,5 / 3 / 3,5, dodatnie bez 3 najlepszych spółek i w szerszej próbie.

## Etap 195: najpierw beta > 3, potem sortowanie po 6 miesiącach (prośba użytkownika)
Zapisane przed uruchomieniem. ≥ 10 mld USD (oraz cała lista 1000), beta 5 lat ≥ 3 (kontrola: 2,5 i 3,5; dla porównania 2 i 1,5), sort po 6 mies., pierwsze 3 / 5 / 10 po równo, wymiana co miesiąc i co kwartał (3 starty). Wolne miejsca w SPY. Warianty: bez warunku; 6 mies. > 0; 6 mies. > 20 %. Porównanie: ta sama pula po równo bez sortowania, poprzednia wersja (z pierwszej 20), SPY, QQQ. Połowy, bez 3 najlepszych spółek, 2008–11, wielkość puli po latach. Koszt 0,1 %.

## Etap 196: 5 spółek wg samej bety; beta < 1,5 i 5 najmocniejszych (prośba użytkownika)
Zapisane przed uruchomieniem. ≥ 10 mld USD, beta 5 lat, II 2012 – XI 2026, wymiana co miesiąc i co kwartał (3 starty), koszt 0,1 %. (1) sort po becie: 5 / 10 / 20 najwyższych, 5 najniższych, bez momentum; 5 najwyższych bet z pierwszych 20 / 50 po 6 mies. (2) beta < 1,5 → 5 najmocniejszych z 6 mies.; to samo trzymane do wypadnięcia z pierwszych 15 / 30; dla porównania 10 i 20 spółek, beta < 2 i bez limitu, wszystkie z betą < 1,5 po równo. Połowy, podokresy, bez 3 najlepszych spółek, 2008–11.

## Etap 197: najpierw K najwyższych bet, potem 5 najmocniejszych z 6 mies. (prośba użytkownika)
Zapisane przed uruchomieniem. Bez progu bety. ≥ 10 mld USD, beta 5 lat, K = 10 / 20 / 30 / 50 / 100 / 200, N = 5 i 10 (N < K), wymiana co miesiąc i co kwartał (3 starty); wariant: tylko 6 mies. > 0, wolne w SPY. Porównanie: cała pula K po równo, 5 losowych z puli (100 losowań), bez limitu, beta < 2. Połowy, bez 3 najlepszych spółek, 2026, 2008–11. Oceniam cały rząd K, nie najlepszą komórkę.

## Etap 198: czy jest coś lepszego od bety (pytanie użytkownika)
Zapisane przed uruchomieniem. ≥ 10 mld USD, sort po 6 mies. Wszystkie filtry dostają te same warunki: z 100 najmocniejszych odpada najgorsze 20 / 40 / 60 % wg miary, z reszty N = 5 / 10 / 20 najmocniejszych, trzymane do wypadnięcia z pierwszych 1×N albo 3×N (6 ustawień, mediana). Koszt 0,1 %, II 2012 – XI 2026.
**Miary (odpada →):** wysoka beta 5 l; niska beta (odwrotnie); wysoka zmienność 12 mies.; wysoka zmienność własna (po odjęciu rynku); beta spadkowa (tylko miesiące spadku SPY); głęboki spadek w 12 mies.; mała gładkość wzrostu (R² 12 mies.); mało miesięcy na plusie; daleko od szczytu 12 mies.; duży ostatni miesiąc; słaby wzrost obrotu (3 mies. ÷ 12 mies.); zysk nie pokryty gotówką; mała kapitalizacja; młoda spółka (< 5 lat notowań).
**Ochrona portfela (bez filtra i z betą < 2):** gotówka przy SPY < średnia 10 / 12 mies.; wagi odwrotne do zmienności; docelowa zmienność 20 % (bez dźwigni); najwyżej 2 / 3 spółki z branży (SIC 2 cyfry).
**Ocena:** lepsze od bety przy tym samym odsetku = wyższy Sharpe ORAZ płytszy spadek bez niższego CAGR o > 1 pp, w ≥ 2 z 3 poziomów, w obu połowach (Sharpe), i powyżej 95. centyla 60 losowych filtrów. 2008–11 osobno.
Dopisek po obejrzeniu etapu 198 (opis, nie potwierdzenie): dwa najlepsze filtry („mały ostatni miesiąc”, „rosnący obrót”) i cel zmienności na stałych progach (ostatni miesiąc ≤ 10 / 15 / 20 / 30 %; obrót 3 mies. ÷ 12 mies. ≥ 1,0 / 1,1 / 1,2), osobno „tylko przy zakupie” i „także dla trzymanych”, w połączeniu ze sobą i z betą < 2; bez 3 najlepszych spółek; 2008–11.

## Etap 199: pominięcie ostatniego miesiąca (6−1, 7−1, 12−1) a odrzucanie spółek po skoku (pytanie użytkownika)
Zapisane przed uruchomieniem. ≥ 10 mld USD, 6 ustawień z etapu 198 (N 5 / 10 / 20, sprzedaż poza 1×N / 3×N), II 2012 – XI 2026. Ranking: 6, 6−1, 7−1, 9−1, 12, 12−1; każdy bez filtra, z odrzucaniem ostatniego miesiąca > 15 % (także trzymane) i z betą < 2. Dodatkowo: jaki odsetek pierwszej 20 wg X−1 jest po skoku > 15 % i jak te spółki wypadają w następnym miesiącu i 3 miesiącach wobec reszty.

## Etap 200: 6−1 / 12−1 z betą > 2 (prośba użytkownika)
Zapisane przed uruchomieniem. Jak etap 199; beta 5 lat ≥ 1,5 / 2 / 2,5 / 3, ranking 6 / 6−1 / 7−1 / 12 / 12−1, N 5 / 10, sprzedaż poza 1×N / 3×N (4 ustawienia, mediana), wolne miejsca w SPY. Porównanie: beta < 2, cała pula po równo, połowy, 2026, bez 3 najlepszych spółek.

## Etap 201: kanał regresji (TradingView „Standard Deviation Channel”, leojez) na spółkach jakościowych
Zapisane przed uruchomieniem. (Etap 200 policzony, użytkownik przerwał przed omówieniem — wyniki w r250.) z = (kurs − linia regresji na ostatnim punkcie) ÷ odchylenie standardowe reszt; logarytm kursu; okna 12 / 24 / 36 / 60 miesięcy na danych ze spółkami wycofanymi, dodatkowo tygodniowo 20 / 50 / 100 tygodni (tylko spółki z notowaniami Yahoo). Linia liczona tylko z danych do dnia decyzji (na wykresie TradingView przerysowuje się z każdą świecą).
**Spółki:** „Jakościowa” z aplikacji (ocena na dany kwartał); jakość S&P górna 1/3; wszystkie 1000 (kontrola).
**A.** Zwrot następnych 1 / 3 / 6 / 12 mies. ponad średnią spółkę jakościową wg położenia: z < −2, −2…−1, −1…0, 0…1, 1…2, > 2; osobno przy linii rosnącej i spadającej; t Newey–West na szeregu miesięcznym; połowy.
**B.** Portfele jakościowych: 20 najniżej pod linią; 20 najwyżej nad linią; wszystkie pod linią; wszystkie nad; reguła kup przy z < −1 (linia rosnąca) i sprzedaj przy z > +1, do 20 miejsc, wolne w SPY; porównanie: wszystkie jakościowe po równo, SPY, 60 losowych dwudziestek.
Uznaję za dobre, gdy „pod linią” bije wszystkie jakościowe w ≥ 3 z 4 okien, w obu połowach i t ≥ 2.
Dopisek przed częścią tygodniową etapu 201: kanał 20 / 50 / 100 tygodni, kupno na zamknięciu tygodnia, zwrot następnych 4 / 13 / 26 tygodni; dodatkowo „linia z przyszłością” = kanał dorysowany 26 tygodni później (tak widać go dziś na wykresie), żeby pokazać skalę złudzenia.

## Etap 202: kąt nachylenia linii regresji 3–5 lat (metoda użytkownika)
Zapisane przed uruchomieniem. Linia na logarytmie kursu (z dywidendami), okno 36 / 48 / 60 mies.; nachylenie w % rocznie, liczone tylko z danych do dnia decyzji; zmiana = nachylenie dziś − rok temu. Spółki „Jakościowe” z aplikacji (kontrola: wszystkie 1000). Koszt 0,1 %, II 2012 – XI 2026, przegląd co miesiąc.
**A.** Następne 6 i 12 mies. ponad średnią grupy: wg poziomu nachylenia (≤ 0, 0–5, 5–10, 10–20, 20–30, > 30 % rocznie) i wg zmiany (rośnie > +2 pp, stałe ±2, maleje < −2); razem oba; t, połowy.
**B.** Portfele: (1) wszystkie jakościowe; (2) nachylenie > 0; (3) rosnące lub stałe; (4) **reguła użytkownika**: kup jakościową, gdy nachylenie ≥ 10 % rocznie i nie maleje; pełna waga, gdy stałe / rośnie, połowa, gdy maleje; sprzedaj, gdy się wypłaszczy (< 5 %); utrata oceny jakości nie wymusza sprzedaży; (5) jak 4, bez redukcji; (6) jak 4, ale wyjście już przy malejącym; (7) odwrotnie: tylko malejące; (8) 20 najbardziej stromych; progi wejścia 5 / 10 / 15 i wyjścia 0 / 5 / 8 jako wrażliwość. Pieniądze zawsze rozłożone na trzymane spółki; wariant z wolnym w SPY dla reguły 4.
**C.** Czy wyjście pomaga: co robi spółka 6 / 12 mies. po sygnale wyjścia i redukcji wobec nadal trzymanych; spadek typowej spółki przy „kup i trzymaj” i przy regule.
Dobre = bije wszystkie jakościowe w 3 z 3 okien i obu połowach; osobno oceniam mniejszy spadek.
Uzupełnienie etapu 202 (doprecyzowanie użytkownika, zapisane przed obejrzeniem wyników): wejście tylko, gdy kurs jest POD linią (z < 0; wariant z < −1) i nachylenie ≥ 10 % i nie maleje; redukcja / wyjście wg kąta jak w regule 4. Porównanie: to samo wejście NAD linią oraz bez warunku położenia; oraz zdarzenia: zwrot od zakupu do wyjścia i 12 mies. po zakupie.

## Etap 203: ranking po kącie nachylenia, zakup w ±1 odchyleniu, okazja przy drugim odchyleniu (metoda użytkownika)
Zapisane przed uruchomieniem. Linia na logarytmie kursu z 60 mies., a gdy spółka notowana krócej — od początku notowań (min. 12 mies.; wrażliwość: min. 24; oraz 36 mies.). Ranking malejąco po kącie (% rocznie). N = 10 / 20 po równo.
**Zakup:** (a) bez warunku; (b) |z| ≤ 1; (c) z od −1 do 0; (d) z < −1 („drugie odchylenie”, okazja); (e) b lub d = z ≤ 1; (f) jak e, ale spółki z z < −1 podwójna waga i pierwszeństwo.
**Trzymanie:** co miesiąc od nowa z rankingu (musi spełniać warunek) albo dopóki w pierwszych 3×N po kącie (położenie tylko przy zakupie).
**Pule:** „Jakościowa” z aplikacji; wszystkie ≥ 10 mld USD; lista 1000. Porównanie: pula po równo, SPY, 60 losowych N z puli; połowy; bez 3 najlepszych spółek.
**Zdarzenia:** następne 6 / 12 mies. ponad średnią puli: górne 10 / 20 % kąta × z (−2…−1, −1…0, 0…1, > 1, < −2), t i połowy.
Dobre = bije pulę i SPY w obu połowach, dla N = 10 i 20, i > 90. centyla losowych.

## Etap 204: wszystkie ≥ 10 mld USD, ranking tylko po kącie (prośba użytkownika)
Zapisane przed uruchomieniem (wynik dla linii z 5 lat znany z etapu 203). Linia z 6 / 9 / 12 / 24 / 36 / 48 / 60 mies. albo od początku notowań (min. 6 mies. przy krótkich, 12 przy ≥ 24), malejąco po kącie, 10 i 20 spółek, co miesiąc albo trzymane w pierwszych 3×N, bez innych warunków; dodatkowo beta < 2. Porównanie: zwykły wzrost z 6 mies. na tych samych zasadach, SPY. Połowy, bez 3 najlepszych spółek, losowe.
Dopisek po obejrzeniu etapu 204: kąt z 9 mies. wypadł najlepiej, więc odporność: 7 / 8 / 10 / 11 mies., lata II 2008 – I 2012, podokresy i dzisiejsza lista (39 tygodni, beta < 2).

## Etap 205: kiedy sprzedawać i jaka wersja kąta (prośba użytkownika)
Zapisane przed uruchomieniem. ≥ 10 mld USD, beta < 2 przy zakupie, ranking po kącie linii. Każde wyjście oceniam na 9 ustawieniach naraz (linia 8 / 9 / 10 mies. × 5 / 10 / 20 spółek), mediana; decyzje na koniec miesiąca, koszt 0,1 %.
**Wyjścia:** wypadnięcie z pierwszych 1 / 2 / 3 / 5 / 10 × N; kąt ≤ 0; kąt spadł do połowy tego z zakupu; kurs < −1 / −2 odch. pod linią; kurs < średnia 10 mies.; spadek od szczytu od zakupu 15 / 20 / 25 / 30 %; strata od zakupu 15 / 20 %; miesiąc ≤ −15 %; po 6 / 12 mies.; połączenia: 3×N lub 20 / 25 % od szczytu, 3×N lub średnia 10, 3×N lub kąt ≤ 0. Beta ≥ 2 u trzymanej: sprzedaż albo nie. Przegląd co miesiąc / co kwartał.
**Całość portfela:** cel zmienności 25 / 30 %; SPY < średnia 10 → bez nowych zakupów albo gotówka; wagi po równo co miesiąc albo bez wyrównywania.
**Wybór:** najlepsze wg Sharpe na II 2012 – VI 2019 sprawdzam na VII 2019 – XI 2026 i odwrotnie; „optymalna” = wysoko w obu połowach, z podobnymi sąsiadami, nie najwyższa liczba. 2008–11 osobno.
Dopisek etapu 205: wybrana wersja (linia 9 mies., 10 spółek, wyjście poza 30, beta < 2, cel zmienności 25 / 30 %) — koszt 0,3 / 0,5 %, bez 3 i 5 najlepszych spółek, zakup miesiąc później, lata, t, losowe opuszczanie co piątej spółki.

## Etap 206: wybrana wersja bez bety i z różnymi limitami (prośba użytkownika)
Zapisane przed uruchomieniem. Reguły z etapu 205 (kąt, sprzedaż poza 3×N, z celem zmienności 25 % i bez). Limit bety 5 lat: brak (także młode spółki bez bety); brak, ale z historią ≥ 2 lat; < 3; < 2,5; < 2; < 1,5; < 1,2; < 1. Mediana 9 ustawień (8 / 9 / 10 mies. × 5 / 10 / 20) i osobno 9 mies. × 10 spółek; połowy, podokresy, bez 3 najlepszych spółek, 2008–11.

## Etap 207: czy 9 miesięcy to dopasowanie do danych? I to samo na Nasdaq-100 (prośba użytkownika)
Zapisane przed uruchomieniem. 9 mies. wybrano w etapie 204 z okien 6–12 na TYCH SAMYCH danych, więc trzeba to sprawdzić. Reguły z etapu 205 (sprzedaż poza 3×N, cel zmienności 25 %, koszt 0,1 %), beta < 2 i bez bety.
1. Wszystkie okna 3–18 mies. (mediana 5 / 10 / 20 spółek): czy 9 to szczyt czy płaskowyż; które okno najlepsze w I i II połowie i ile daje w drugiej; 2008–11.
2. Wybór bez podglądania: co styczeń okno najlepsze (Sharpe) tylko z wcześniejszych lat, stosowane przez następny rok (od 2012, historia od II 2008).
3. Losowy podział spółek na pół (30 razy): okno najlepsze na jednej połowie spółek liczone na drugiej, wobec stałych 9 mies. i mediany okien.
4. Średnia miejsc z okien 6–12 (bez wybierania jednego okna).
5. Nasdaq-100: skład z archiwalnych wersji strony Wikipedii (stan znany w danym momencie, co pół roku), reszta reguł ta sama, wszystkie okna, porównanie z QQQ i średnią ze spółek indeksu. Podać pokrycie danymi.
Kryterium: 9 uznać za dobrane pod dane, jeśli wyraźnie odstaje od sąsiadów albo wybór bez podglądania daje dużo mniej niż stałe 9.

## Etap 208: długość linii w tygodniach, 26–52 (prośba użytkownika)
Zapisane przed uruchomieniem. Kąt linii regresji z tygodniowych zamknięć (log), każda długość 26…52; decyzje dalej na koniec miesiąca, reguły z etapu 205 (sprzedaż poza 3×N, cel zmienności 25 %, koszt 0,1 %), beta < 2 i bez bety, 5 / 10 / 20 spółek. Spółki bez kursów tygodniowych (głównie wycofane) lub niezgodne: kursy z końca miesiąca połączone linią w skali log na tygodnie (podać ilu spółek dotyczy). Ocena: cały okres, połowy, 2008–11, wybór kroczący bez podglądania, bootstrap blokowy (jak często każda długość wygrywa), podział spółek na pół, średnia miejsc z 26–52. „Najlepszy” tydzień uznać za pewny tylko, gdy wygrywa w obu połowach i w > 50 % losowań bootstrapu.

## Etap 209: 30 tygodni z betą < 2 wobec CEM10 z tej samej puli ≥ 10 mld (prośba użytkownika)
Zapisane przed uruchomieniem. A: kąt linii z 30 tygodni, beta < 2 (z zakupem i trzymaniem), 10 spółek, sprzedaż poza 30, z celem zmienności 25 % i bez. B: CEM10 w dawnych regułach: wzrost 6 mies. > 30 % i kurs > SMA 10 mies., kolejność wg 6 mies., 10 miejsc po 1/10 portfela, sprzedaż gdy kurs < SMA 10, zakupy tylko przy SPY > SMA 12, bez wyrównywania; pula ≥ 10 mld USD (wszystkie sektory). Dodatkowo B z betą < 2 przy zakupie, B z celem zmienności 25 %, B na dawnej puli (100 największych). Koszt 0,1 %, gotówka 0 %. Miary: zysk, spadek, Sharpe, połowy, 5 / 20 spółek, bez 3 najlepszych, koszt 0,3 %, miesiąc opóźnienia, 2008–11, rok po roku, t różnicy A − B, wspólne spółki. „Lepszy” tylko, gdy lepszy w obu połowach i t > 2.

## Etap 210: kiedy wymienić spółkę na lepszą (30 tygodni, beta < 2, 10 spółek, cel zmienności 25 %)
Zapisane przed uruchomieniem, do opisu zasad na stronie. Sprzedaż, gdy spółka wypadnie poza miejsce 10 / 15 / 20 / 30 / 40 / 50 / 100, z wyrównywaniem wag co miesiąc i bez; także przegląd co kwartał i sprzedaż dodatkowo przy kursie < średnia 10 mies. Miary: zysk, spadek, Sharpe, połowy, zakupy na rok. Decyzja z góry: zostaje „poza 30” (etap 205), chyba że inny próg wygrywa w obu połowach.

## Etap 211: czy przedłużona linia regresji trafia w przyszłą cenę (pomysł użytkownika)
Zapisane przed uruchomieniem. Spółki ≥ 10 mld USD ze stanu na dany miesiąc, z wycofanymi (po wycofaniu ostatnia wartość zostaje bez zmian). Co miesiąc, od I 2012 (osobno od I 2008, gdzie jest historia): linia z 1 / 2 / 3 / 4 / 5 lat (log kursu z dywidendami, dane miesięczne) przedłużona o tyle samo lat. Pytania: jak często cena jest na linii lub wyżej, w granicach ±10 % i ±20 % linii, w kanale ±1 / ±2 odchylenia; zapowiadany a prawdziwy zwrot (mediany); czy linia rosnąca trafia kierunek częściej niż zwykły odsetek spółek rosnących; korelacja rang zapowiedzi i wyniku w tym samym miesiącu (t Neweya–Westa z opóźnieniem = horyzont); błąd bezwzględny (mediana) wobec dwóch prostych prognoz: „kurs bez zmian” i „każda spółka rośnie tyle, ile typowa spółka rosła wcześniej (mediana z poprzednich okresów)”. Podział na 5 grup nachylenia i na połowy. „Przewiduje” tylko, gdy błąd mniejszy od obu prostych prognoz i korelacja dodatnia z t > 2 w obu połowach.

## Etap 212: który okres linii przewidywał najlepiej (pytanie użytkownika)
Zapisane przed uruchomieniem. Siatka: linia z 3 / 6 / 7 / 9 / 12 / 18 / 24 / 36 / 48 / 60 mies. × przyszłość 1 / 3 / 6 / 12 / 24 / 36 / 48 / 60 mies. (80 par), te same spółki i miesiące co etap 211, od I 2012. Samo „trafienie ±20 %” faworyzuje krótką przyszłość, więc główne miary to: (a) błąd linii wobec prognoz „kurs bez zmian” i „jak typowa spółka wcześniej”, (b) korelacja rang nachylenia i późniejszego zwrotu w miesiącu (t N–W z opóźnieniem = horyzont, połowy, 2008–11), (c) różnica średniego zwrotu najbardziej stromych 10 % i wszystkich. Druga wersja prognozy: nachylenie doliczone do dzisiejszego kursu zamiast końca linii. „Najlepszy” podać, ale za pewny uznać tylko przy tym samym znaku w obu połowach i t > 3 (80 prób).

## Etap 213: czy alfa coś daje na liście Momentum (pytanie użytkownika)
Zapisane przed uruchomieniem. Baza: kąt z 30 tygodni, beta < 2, sprzedaż poza 3×N, cel zmienności 25 %, 5 / 10 / 20 spółek (mediana i osobno 10). Alfa = wyraz wolny regresji miesięcznych zwrotów spółki do SPY z 7 / 12 / 24 / 36 / 60 mies. (dla 36 i 60 min. 24). (A) ranking po alfie zamiast kąta; ranking po alfie ÷ jej błąd (t); (B) kąt + warunek alfa > 0 i kąt + alfa w górnej połowie puli (także dla trzymanych); (C) średnia miejsc kąta i alfy. Każde z betą < 2 i ranking A także bez bety. Miary: zysk, spadek, Sharpe, połowy, bez 3 najlepszych, 2008–11, t różnicy wobec bazy. „Daje” tylko, gdy lepsza w obu połowach i t > 2; ok. 30 prób, więc pojedyncza wygrana to za mało.

## Etap 214: jak usunąć „ostrą krawędź” okna 30 tygodni (prośba użytkownika „pomyśl, jak to lepiej zrobić”)
Zapisane przed uruchomieniem. Problem: miejsce spółki (np. PANW 49. przy 30 tyg., 8. przy 39 tyg.) zależy od tego, czy duży ruch mieści się w oknie. Pomysły: (1) średnia miejsc z okien 26–39, 26–52, {30, 39, 52}; (2) średnie nachylenie z 26–52; (3) regresja ważona: starsze tygodnie ważą coraz mniej (połowa wagi po 8 / 10 / 13 / 17 / 20 / 26 tyg., do 104 tyg. wstecz, min. 26) – brak krawędzi; (4) kupno jak dotąd wg 30 tyg., ale sprzedaż dopiero, gdy spółka jest poza 3×N przy 30, 39 i 52 tyg. naraz; (5) to samo z kupnem wg średniej {30, 39, 52}. Baza: 30 tyg. i 39 tyg. Reguły bez zmian (beta < 2, 3×N, cel 25 %). Miary: mediana i najgorszy wynik z 5 / 8 / 10 / 15 / 20 spółek, połowy, 2008–11, bez 3 najlepszych, zakupy na rok; stabilność: ile z pierwszej 10 zostaje w pierwszej 30 po miesiącu i ile z pierwszej 10 jest wspólne przy sąsiednim ustawieniu (okno ±4 tyg., połowa wagi ±3 tyg.). Wybór: najpierw stabilność, wynik ma być nie gorszy (t różnicy > −1, obie połowy ≥ −3 pp); nie wybierać po samym najwyższym zysku.

## Etap 215: ta sama metoda (kąt z 30 tygodni) na GPW
Zapisane przed uruchomieniem, przed wprowadzeniem na stronę na prośbę użytkownika. Dane: Yahoo tygodniowo 2004–2026, DZISIEJSZY skład WIG20 + mWIG40 + sWIG80 (138 spółek) – błąd przeżywalności zawyża każdy wynik, więc liczy się tylko porównanie z tą samą pulą po równo i z obecną listą po 6 miesiącach. Decyzje na koniec miesiąca, koszt 0,3 %, 5 / 10 / 20 spółek, sprzedaż poza 3×N, z celem zmienności 25 % i bez; beta < 2 do średniej puli; okna 26 / 30 / 39 / 52. Okres II 2010 – XI 2026, połowy, osobno 2007–09. „Działa” = lepsza od puli po równo w obu połowach.

## Etap 216: miesięczne Ichimoku na spółkach ≥ 10 mld USD (strategia użytkownika)
Zapisane przed uruchomieniem. Zakup na koniec miesiąca: Tenkan (9) > Kijun (26) i zamknięcie nad chmurą (Senkou A / B 52 przesunięte o 26 mies.); sprzedaż, gdy Tenkan < Kijun. Pula: spółki ≥ 10 mld USD z danego miesiąca, z wycofanymi. Chmura wymaga 78 miesięcy historii, więc test od VII 2012, a spółki notowane krócej niż 6,5 roku nie wchodzą (to też ograniczenie samej strategii). Maksima i minima: prawdziwe miesięczne (Yahoo), gdy są, inaczej z zamknięć tygodniowych, inaczej z miesięcznych. Wersje: (a) wszystkie spełniające po równo; (b) 5 / 10 / 20 spółek, wolne miejsce zajmuje spółka z największym kątem 30 tyg. / zwrotem 6 mies. / kapitalizacją / losowo (30 razy); (c) zakup tylko w miesiącu, w którym warunek pojawił się pierwszy raz; (d) wyjście także pod chmurą albo pod Kijun; (e) z betą < 2 i celem zmienności 25 %. Koszt 0,1 %. Porównanie: cała pula po równo, pula tylko ze spółek mających 78 mies. historii, SPY, lista kąta 30 tyg. w tym samym okresie. Kryterium „działa”: lepsza od puli z tą samą historią w obu połowach i t > 2.

## Etap 217: jak dobierać spółki do miesięcznego Ichimoku przy wyjściu Tenkan < Kijun (pytanie użytkownika)
Zapisane przed uruchomieniem. Wejście (Tenkan > Kijun, cena nad chmurą) i wyjście (Tenkan < Kijun) bez zmian, pula ≥ 10 mld USD, VII 2012 – XI 2026, koszt 0,1 %. Cechy na dzień zakupu, każda w obu kierunkach: kąt linii 3 / 7 / 9 / 12 / 24 / 36 / 60 mies.; zwrot 12−1; odległość od chmury, od Kijun, Tenkan − Kijun; wiek sygnału; odległość od szczytu 12 mies.; zmienność 12 mies.; beta; wielkość; ostatni miesiąc; z raportów (500 największych, dane złożone do tego dnia): wzrost przychodów 1 rok i 3 lata, przyspieszenie, wzrost zysku na akcję, ROE, zysk brutto ÷ aktywa, ROIC, marża operacyjna, cena / przychody, zysk ÷ cena.
Miara 1 (mało szumu): co miesiąc kupujemy pierwsze 10 spełniających wg cechy, jeśli ich nie ma, i trzymamy do wyjścia (portfel bez limitu, po równo). Miara 2: 10 i 20 miejsc, mediana z 12 różnych miesięcy startu. Wybór bez podglądania: 3 najlepsze cechy z I połowy → wynik w II połowie; połączenie 3 cech. Kontrola: 10 losowych co miesiąc (20 razy); to samo dobieranie bez warunku Ichimoku i z wyjściem „poza pierwszą 30”. Kryterium: lepsza od puli spełniających w obu połowach i t > 2,5 (ok. 50 prób).

## Etap 218: audyt wyniku listy z 30 tygodni (użytkownik: „mam wrażenie, że to błąd”)
Zapisane przed uruchomieniem. (1) Czy daty kursów tygodniowych nie zdradzają przyszłości: porównanie z kursami dziennymi. (2) Nowy, niezależny kod (tylko pandas, surowe `ceny_m`, `uniwersum178`), linia z 7 mies. zamknięć EODHD, bez kursów tygodniowych. (3) Placebo: losowy i odwrócony ranking w tym samym kodzie; ranking z podglądem o miesiąc (musi być dużo wyższy) i z opóźnieniem o miesiąc. (4) Miesięczne zwroty trzymanych spółek EODHD wobec Yahoo; największe miesięczne zwroty. (5) Udział spółek w wyniku, wynik bez 1 / 3 / 5 / 10 najlepszych. (6) Przedział ufności (bootstrap). Jeśli (1) pokaże podgląd, wszystkie etapy 208–216 do przeliczenia.

## Etap 219: skaner + tygodniowe Ichimoku, żeby wynik mniej zależał od przypadku (prośba użytkownika)
Zapisane przed uruchomieniem. Skaner wybiera kandydatów, Ichimoku (tygodniowe 9 / 26 / 52, prawdziwe maksima i minima z Yahoo; brakujące spółki z zamknięć) decyduje o wejściu i wyjściu; przegląd na koniec miesiąca, tylko tygodnie zakończone do tego dnia; zwroty miesięczne EODHD; ≥ 10 mld USD, beta < 2; koszt 0,1 %; II 2012 – XI 2026, osobno 2008–11.
- Skanery: 20 / 30 / 50 / 100 najbardziej stromych linii 30 tyg.; 50 o najwyższym ROIC; bez skanera.
- Wejście: brak warunku; W1 cena nad chmurą i Tenkan > Kijun; W2 pełne (W1 + cena nad Kijun, Chikou nad kursem sprzed 26 tyg., przyszła chmura rosnąca); W3 cofnięcie: W1 i kurs najwyżej 5 % nad Kijun.
- Wyjście: poza skanerem (dla kąta: poza 3× liczba miejsc, min. 30); Tenkan < Kijun; pod chmurą; pod Kijun; poza skanerem lub Tenkan < Kijun.
- Portfel: 10 i 20 miejsc (kolejność skanera), wszystkie spełniające po równo.
Najważniejsze: efekt każdego elementu uśredniony po wszystkich pozostałych ustawieniach (nie pojedynczy rekord), osobno w połowach. „Przypadek” mierzony: wynik bez 10 najlepszych spółek, rozrzut na 30 losowych połówkach spółek (10 % najgorszych), spadek. Wybór zestawu tylko na I połowie → sprawdzenie w II. Ichimoku „pomaga”, gdy ten sam skaner z nim ma wyższy Sharpe i lepszy wynik najgorszych 10 % połówek w obu połowach.

## Etap 219b: trzy inne zastosowania Ichimoku (dopisane po wynikach siatki, przed uruchomieniem)
Siatka pokazała, że pierwsze 30 wg kąta w 96 % już jest nad chmurą z Tenkan > Kijun. Dlatego: (1) skaner daje 30, Ichimoku wybiera 10: wg odległości od Kijun (najbliżej / najdalej), Tenkan − Kijun, odległości od chmury, grubości chmury, najkrótszego / najdłuższego trwania sygnału, wobec losowej 10 z 30 (40 razy) i 10 wg kąta; (2) Ichimoku na SPY (tygodniowe i miesięczne) jako hamulec: pod chmurą albo Tenkan < Kijun → bez nowych zakupów / cała gotówka, wobec średniej 10 mies.; (3) mieszanka: 10 wg kąta + 10 wg ROIC z W1. Odporność: 40 losowych połówek spółek (te same dla każdej wersji), bez 10 najlepszych, połowy, 2008–11.

## Etap 219c: hamulec Ichimoku na S&P 500 od 1950 r. i zestaw końcowy (dopisane przed uruchomieniem)
Hamulec w 219b oceniony właściwie na jednej bessie (2008). Dlatego: indeks S&P 500 (^GSPC, bez dywidend) 1950–2026, sygnał na koniec miesiąca, następny miesiąc: w rynku albo gotówka (0 %); te same cztery sygnały i średnia 10 mies.; osobno 1957–1989, 1990–2026; spadki w bessach 1973–74, 2000–02, 2007–09, 2020, 2022. Potem zestaw: 10 kąt + 10 ROIC z hamulcem „bez zakupów” / „gotówka” (tydz. pod chmurą; mies. Tenkan < Kijun).

## Etap 220: czemu linia działa, a Ichimoku nie – zamiana ról (pytanie użytkownika)
Zapisane przed uruchomieniem. Hipoteza: decyduje ranking (skrajne 10 z ok. 450) a nie samo narzędzie. (a) Linia jako „tak / nie”: wszystkie spółki z linią 30 tyg. rosnącą, po równo; (b) Ichimoku jako „tak / nie”: wszystkie W1; (c) Ichimoku jako ranking całej puli: odległość od Kijun, od chmury, Tenkan − Kijun (tygodniowo), 10 / 20 pierwszych, sprzedaż poza 3×N; (d) linia jako ranking. Ta sama pula (≥ 10 mld, beta < 2), koszt 0,1 %, II 2012 – XI 2026, połowy, 40 połówek spółek.

## Etap 221: jak połączyć linię z Ichimoku (pytanie użytkownika)
Zapisane przed uruchomieniem. Rankingi: kąt 30 tyg. (K) i odległość nad tygodniową chmurą (C). Połączenia: średnia miejsc K i C; gorsze z dwóch miejsc (musi być wysoko w obu); K tylko wśród 30 / 50 najwyższych wg C i odwrotnie; portfele osobne 5 K + 5 C i 10 K + 10 C; każde w wersji 10 miejsc (i 20 tam, gdzie ma sens); sprzedaż poza 3×N danego rankingu. Do dwóch najodporniejszych: hamulec (S&P tydz. pod chmurą → bez zakupów) i druga część ROIC. Ocena najpierw odporność: mediana i 10 % najgorszych z 60 losowych połówek spółek, bez 10 najlepszych, spadek; dopiero potem zysk; różnica wobec K z t. „Lepsze od samej linii” tylko, gdy mediana połówek wyższa, spadek nie głębszy i obie połowy okresu nie gorsze o więcej niż 2 pp.

## Etap 222: skaner fundamentalny użytkownika + linia albo Ichimoku; ROE czy ROIC
Zapisane przed uruchomieniem. Warunki ze zrzutu: przychody 5 lat > +50 % łącznie (0,5; odczyt „50 % rocznie” prawie nikogo nie zostawia – podać liczbę spółek), przychody 12 mies. r/r > 5 %, zysk netto r/r > 5 %, ROE > 15 %, dług ÷ kapitał 0–1, wolna gotówka (operacyjna − nakłady) > 0. Zamiana ROE > 15 % na ROIC > 15 % (EBIT ÷ (kapitał + dług)). Tylko raporty złożone do dnia (SEC), stan co kwartał. SEC XBRL zaczyna się w 2009–11, więc 5 lat historii jest od ok. 2014: test II 2014 – XI 2026 (bez przychodów 5 lat od 2012 osobno, jeśli pokrycie pozwoli). Pula ≥ 10 mld USD.
Z listy spełniających: wszystkie po równo; 10 / 20 wg linii 30 tyg.; 10 / 20 wg odległości nad tygodniową chmurą; Ichimoku „tak / nie” (nad chmurą i Tenkan > Kijun); wg ROE / ROIC; losowe 10 (30 razy). Sprzedaż: wypada z warunków albo poza 3×N; osobno sprzedaż tylko poza 3×N listy (warunki tylko przy zakupie). Porównanie: te same rankingi na całej puli z pełnymi danymi, SPY. Odporność: 40 połówek spółek, bez 10 najlepszych, połowy. Każdy warunek osobno: pula z nim i bez niego (co wnosi). Kryterium: skaner pomaga, gdy ten sam ranking na nim lepszy w obu połowach i na medianie połówek.

### Etap 222, poprawka danych (dopisana po pierwszym przebiegu, przed drugim)
Kontrola po pierwszym przebiegu: NVDA, META i in. odpadały nie przez warunki, lecz przez braki w tabeli. Zasady uzupełnienia (ogólne, bez wyjątków dla spółek): (1) nakłady: brak pełnych 12 mies. → najdłuższy okres z ostatnich 400 dni przeliczony na rok; spółka, która w ogóle nie podaje nakładów (banki, ubezpieczyciele) → 0; (2) dług: brak pozycji → 0, jeśli wszystkie zobowiązania < kapitał własny (wtedy dług ÷ kapitał < 1 na pewno), inaczej nadal brak; (3) przychody: przy zmianie tagu szereg złożony z największego tagu w każdym okresie. Progi, portfele i kryterium bez zmian. W raporcie podać oba przebiegi.

## Etap 223: miesięczny Kijun (pytanie użytkownika „a kijun miesięczny?”)
Zapisane przed uruchomieniem. Kijun = środek z maksimum i minimum 26 miesięcy; decyzja na koniec miesiąca. (a) Sprzedaż spółki, lista 10 linii, ≥ 10 mld, beta < 2: poza 30 (baza); poza 30 lub pod Kijunem; tylko pod Kijunem (miejsce bez znaczenia); poza 30 i zarazem pod Kijunem; poza 10 i zarazem pod Kijunem; to samo z Kijunem tygodniowym; Tenkan < Kijun mies. Spółka bez 26 mies. historii nie ma Kijuna: wtedy obowiązuje tylko poza 30. (b) Hamulec: S&P 500 pod miesięcznym Kijunem → bez zakupów / gotówka, wobec tygodniowej chmury i średniej 10 mies.; indeks od 1957 i lista (z 2008–11). Miary jak w 219b: zysk, spadek, połowy, bez 10 najlepszych, 40 połówek spółek, 2008–11, z celem zmienności i bez. Lepsze od bazy tylko, gdy mediana połówek spółek wyższa, spadek nie głębszy, żadna połowa okresu gorsza o > 2 pp.

## Etap 224: miesięczny Tenkan (pytanie użytkownika „tenkan miesięczny?”)
Zapisane przed uruchomieniem. Jak etap 223, ale linia = Tenkan, środek z maksimum i minimum 9 miesięcy: (a) sprzedaż spółki, (b) hamulec na S&P 500. Te same wersje, miary i kryterium. Przecięcie Tenkan < Kijun policzone w etapach 219 i 223.

## Etap 225: tygodniowe przecięcie Tenkan < Kijun (pytanie użytkownika)
Zapisane przed uruchomieniem. Jak etapy 223–224, sygnał = tygodniowy Tenkan (9) poniżej Kijuna (26) na koniec miesiąca: sprzedaż spółki i hamulec na S&P 500. Te same wersje, miary i kryterium.

## Etap 226: CEM10 wobec obecnych zasad z linią regresji (prośba użytkownika)
Zapisane przed uruchomieniem. Jeden kod dla obu, pula ≥ 10 mld USD, 10 miejsc, zakup za 1/10 portfela, bez wyrównywania, koszt 0,1 %, przegląd co miesiąc. Linia: beta < 2, zakup z pierwszej 10, sprzedaż poza 30 / z puli; osobno z hamulcem (S&P tydz. pod chmurą → bez zakupów). CEM10: zwrot 6 mies. > 30 %, kurs i SPY nad średnią 10 mies. przy zakupie, kolejność wg zwrotu 6 mies., sprzedaż pod średnią 10 mies., bez bety. Miary: jak dotąd + 40 połówek spółek, rok po roku, t różnicy oraz wynik po podatku 19 % (zysk zrealizowany netto na koniec roku, straty przechodzą na następne lata bez limitu 5 lat i 50 %, na końcu wszystko sprzedane; bez różnic kursowych i podatku od dywidend). Zgodność kontrolna: linia ok. 28,3 / −30, CEM10 ok. 24,9 / −47. „Lepsza” = obie połowy, mediana połówek spółek i t > 2.

## Etap 227: dlaczego lista z linią stała w miejscu w latach 2021–2023 (pytanie użytkownika)
Tylko opis przeszłości: skład, transakcje, zmiana liderów, porównanie okresów. Bez wyboru nowych reguł.

## Etap 228: czy lista z linią może reagować szybciej (prośba użytkownika po etapie 227)
Zapisane przed uruchomieniem. Symulacja tygodniowa (Yahoo; spółki bez kursów tygodniowych: tylko znane zamknięcia miesięczne, bez interpolacji w przód), 10 miejsc, ≥ 10 mld USD, beta < 2, koszt 0,1 %, bez wyrównywania. Baza: 30 tyg., przegląd co miesiąc, sprzedaż poza 30. Zmiany pojedynczo: (1) przegląd co 2 tyg. / co tydzień; (2) linia 13 / 20 tyg., przegląd co miesiąc i co tydzień; (3) sprzedaż poza 15 co tydzień; (4) stop od szczytu −15 / −25 %, co tydzień; (5) sprzedaż pod średnią 10 tyg.; (6) ranking wg równości wzrostu: nachylenie ÷ zmienność, nachylenie × R²; (7) najwyżej 3 spółki z branży (energia, technologia, zdrowie, finanse, reszta wg 2 cyfr SIC); (8) lista poniżej własnej średniej 26 tyg. → bez zakupów / połowa w gotówce; (9) cel zmienności 15 / 25 %; (10) pół listy, pół SPY. Ocena na CAŁYM okresie, nie na 2021–23: zysk, spadek (z końców miesięcy), Sharpe, połowy, 2008–11, 20 połówek spółek, t różnicy. „Pomaga” = Sharpe i mediana połówek spółek wyższe, żadna połowa okresu gorsza o > 2 pp. Ok. 20 prób, więc pojedynczy najlepszy wynik nie wystarcza.

## Etap 229: czy w złych latach cokolwiek dało się zrobić; portfel rzadziej na minusie przez 2 lata (pytanie użytkownika)
Zapisane przed uruchomieniem. (a) Opis XII 2021 – XII 2023: S&P 500, złoto (GLD), bony skarbowe (BIL), obligacje (IEF), ropa (XLE), Nasdaq, lista z linią, 10 ROIC, CEM10; ile spółek z puli urosło; branże. (b) Miara „ciągle w górę”: udział okresów 12 / 24 / 36 mies. na minusie, najgorsze 24 mies., najdłuższy czas pod szczytem, II 2012 – XI 2026 i osobno VI 2007 – XI 2026 bez ROIC (dane od 2012). Portfele ustalone z góry, równe części, wyrównanie raz w miesiącu: lista; SPY; lista + SPY; lista + bony; lista + złoto; lista + ROIC; lista + SPY + złoto; lista + ROIC + złoto; lista + ROIC + SPY + złoto. Złoto po hossie 2024–26 wygląda lepiej, niż wyglądało wcześniej, więc osobno I połowa (2012–VI 2019) i okres do XII 2023. Dane ETF: Yahoo, z dywidendą.

## Etap 230: najpierw sektor (momentum ETF z 12 miesięcy), potem spółki linią albo Ichimoku (pomysł użytkownika)
Zapisane przed uruchomieniem. ETF: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, od 12 mies. historii także XLRE i XLC (Yahoo, z dywidendą). Sektor spółki: dzisiejszy z listy strony, dla wycofanych z kodu SIC; nieruchomości przed XLRE → XLF, komunikacja przed XLC → XLK (oprogramowanie, telekomy) lub XLY. Koniec miesiąca, pula ≥ 10 mld USD, beta < 2, 10 miejsc, bez wyrównywania, koszt 0,1 %, II 2012 – XI 2026 i 2008–11.
Główna wersja (dosłownie pomysł użytkownika): 1 najlepszy sektor wg 12 mies., 10 spółek z niego. Obok: 2 i 3 sektory; momentum 6 i 12−1; 5 spółek. Wybór spółek: linia 30 tyg.; odległość nad tyg. chmurą; Ichimoku tak / nie (W1) po równo; cały sektor po równo; sam ETF. Sprzedaż: sektor wypada z czołówki albo spółka poza 30 w tych sektorach; osobno: sektor tylko przy zakupie, sprzedaż poza 30 całej listy. Kontrola: losowy sektor co miesiąc nie ma sensu (obrót), więc losowe sektory trzymane średnio tyle, ile trwa lider (30 prób). Miary: jak dotąd + 2-letnie okresy na minusie, 2021–23. „Działa” = lepsze od listy bez sektorów: Sharpe i mediana 20 połówek spółek wyższe, żadna połowa okresu gorsza o > 2 pp.

## Etap 231: zmniejszanie pozycji, która za bardzo urosła, i cały WIG jako rynek (prośba użytkownika do programu na Windows)
Zapisane przed uruchomieniem. (a) Zmniejszanie, raz w miesiącu, lista 10 linii bez wyrównywania (USA ≥ 10 mld USD, beta < 2; GPW): brak (baza); udział > 15 / 20 / 25 / 30 % portfela → z powrotem do 10 %; > 20 % → obetnij do 20 %; pełne wyrównanie co miesiąc; kurs ≥ 15 / 25 / 40 % nad linią → sprzedaj połowę (raz na wejście ponad próg); zysk +100 % → sprzedaj połowę (raz). Pieniądze: najpierw nowe spółki z listy, reszta po równo do pozycji poniżej 10 %. Miary: zysk, spadek, Sharpe, połowy, największy udział jednej spółki, 2008–11, 20 połówek spółek, po podatku 19 %. Wybór: wśród reguł, które nie pogarszają Sharpe ani mediany Sharpe połówek w obu krajach, ta z najmniejszą liczbą sprzedaży i prostym progiem; nie po najwyższym zysku.
(b) GPW: dzisiejszy skład WIG (321 spółek; pierwszy przebieg błędnie 297; błąd przeżywalności zawyża wszystko, liczy się tylko porównanie z tą samą pulą), beta < 2 do WIG (BiznesRadar), koszt 0,3 %, II 2010 – XI 2026, osobno 2007–09. Porównanie: cały WIG; WIG z medianą obrotu z 26 tyg. ≥ 0,5 / 2,5 mln zł tygodniowo; WIG20 + mWIG40 + sWIG80.

## Etap 232: czy faworyzować równy wzrost (pytanie użytkownika)
Zapisane przed uruchomieniem. Znane z etapu 228: nachylenie × R² 23,3 i nachylenie ÷ zmienność 17,7 wobec 30,4 bazy. Miary równości w 30 tyg.: R²; odchylenie od linii ÷ tygodniowa zmienność tej spółki z 74 tygodni PRZED oknem (jej zwykłe ruchy, min. 40); odchylenie ÷ zmienność w oknie. Użycie: (a) wśród 30 najbardziej stromych kupuj najpierw najrówniejsze (sprzedaż nadal poza 30); kontrola: najpierw najmniej równe i losowo (20 prób); (b) filtr R² ≥ 0,6 / 0,8 / 0,9 w rankingu; (c) średnia miejsc nachylenia i R²; nachylenie × R²; nachylenie ÷ zwykła zmienność spółki. USA (≥ 10 mld, beta < 2, II 2012 – XI 2026, 0,1 %) i GPW (WIG20 + mWIG40 + sWIG80, dzisiejszy skład, 2010–2026, 0,3 %). Miary jak w 231 + zwrot następnego miesiąca najrówniejszej i najmniej równej trzeciej części pierwszej 30. „Pomaga” = Sharpe i mediana Sharpe połówek wyższe w obu krajach, żadna połowa okresu gorsza o > 2 pp.

## Etap 233: faworyzowanie spółek spokojniejszych niż zwykle (prośba użytkownika)
Zapisane przed uruchomieniem. Miara spokoju = odchylenie od linii 30 tyg. ÷ zwykła tygodniowa zmienność spółki z 74 tyg. przed oknem (im mniej, tym spokojniej); wersja „z 30” znana z etapu 232 (USA 23,0, GPW 28,5). Siła faworyzowania: (a) zakup najspokojniejszych z pierwszych 15 / 20 / 30 / 50 wg stromości (sprzedaż poza 30, dla 50 poza 50); (b) przy zakupie pomiń najbardziej nerwową jedną trzecią / połowę całej puli z tego miesiąca (sprzedaż bez zmian); (c) to samo jako filtr także przy trzymaniu; (d) średnia miejsc stromości i spokoju z wagą 75/25 i 50/50; (e) wielkość zakupu bez zmian. Kontrola: odwrotnie (pomiń najspokojniejszą jedną trzecią) i zwykła zmienność z 52 i 104 tyg. dla (b). USA i GPW jak w 232, 40 połówek spółek, okresy 2-letnie na minusie, 2008–11. Kryterium jak w 232: Sharpe i mediana Sharpe połówek wyższe w obu krajach, żadna połowa okresu gorsza o > 2 pp.

## Etap 234: pochylenie i stabilność osobno, najlepszy balans (prośba użytkownika)
Zapisane przed uruchomieniem. Pochylenie = linia 30 tyg. (miejsce w puli); stabilność = odchylenie od linii ÷ zwykła zmienność z 74 tyg. przed oknem (trzecie części puli z miesiąca: spokojna / zwykła / nerwowa). Opis: (a) grupy pochylenia: miejsca 1–10, 11–30, 31–100 (GPW 31–60), dalej rosnące, opadające; (b) trzy części stabilności w całej puli; (c) siatka obu. Każda grupa po równo, co miesiąc od nowa, bez kosztu (porównanie grup, nie strategia): zysk, zmienność, Sharpe, spadek, połowy; na spółkę: udział miesięcy < −15 % i > +15 %. „Balans” = Sharpe. (d) Portfele do użycia (z kosztem, sprzedaż poza 30): spółka nerwowa kupowana za pół kwoty – reszta w gotówce albo dokupowane kolejne spółki z pierwszej 30, aż pieniądze pracują; kontrola: pół kwoty dla spokojnych. Kryterium portfeli jak w 233. Na koniec dzisiejsze pierwsze 30 z podziałem na grupy (kursy Yahoo z dnia uruchomienia).

## Etap 235: czy linia podpowiada, kiedy trzymać DOWOLNĄ własną spółkę (do ekranu „Mój portfel”)
Zapisane przed uruchomieniem. Spółki z puli (USA ≥ 10 mld USD, 2012–2026, z wycofanymi; GPW WIG20 + mWIG40 + sWIG80, 2010–2026, dzisiejszy skład), koniec miesiąca, bez warunku bety. Stany: linia 30 tyg. rośnie i kurs nad kanałem (+2 odch.) / w kanale / pod kanałem (−2 odch.); linia opada; osobno: linia rośnie szybciej / wolniej niż indeks (SPY, WIG). (a) Zwrot następnego 1, 3 i 6 mies. ponad średnią puli z tego miesiąca, t Neweya–Westa z miesięcznych średnich; udział miesięcy < −15 %. (b) Jedna spółka trzymana od pierwszego miesiąca w puli przez najwyżej 10 lat (min. 3 lata danych): zawsze trzymaj albo sprzedaj w danym stanie i do powrotu sygnału trzymaj indeks / gotówkę; koszt 0,1 % / 0,3 % za zamianę. Mediana zysku i spadku po spółkach, udział spółek, którym zasada pomogła. Etykieta w programie „rozważ sprzedaż” tylko dla stanu, po którym zwrot jest niższy od puli w obu krajach; inaczej sam opis.

## Etap 236: zgodność linii z 30 tyg. / 1 roku / 2 / 5 lat i częstość dalszego wzrostu (prośba użytkownika)
Zapisane przed uruchomieniem. Linie regresji log kursu z 30, 52, 104 i 260 tygodni (brak pełnej historii = linia pominięta). Układ: linia 30 tyg. rośnie / opada × ile z dłuższych rośnie (część z dostępnych: 0, ok. 1/3, ok. 2/3, wszystkie). Częstości: kurs (z dywidendą) wyższy po 6 i 12 mies.; lepszy od indeksu po 12 mies. USA ≥ 10 mld USD ze spółkami wycofanymi, 2008–2026 (jest bessa); GPW dzisiejszy skład, 2008–2026; ETF: S&P 500 od 1957. Kontrola: tabela z I połowy lat zastosowana do II połowy (czy kolejność się utrzymuje i o ile się myli), rozrzut między latami. W programie pokazać zawsze razem z częstością zwykłą dla wszystkich spółek; gdy różnice między układami są mniejsze niż błąd między latami – powiedzieć to wprost.

## Etap 237: czy połączenie wszystkich okresów i danych lepiej przewiduje zachowanie spółki (prośba użytkownika)
Zapisane przed uruchomieniem. USA ≥ 10 mld USD ze spółkami wycofanymi, stan na koniec miesiąca, 2008–2025. Wyniki po 12 mies.: wyżej; lepiej niż SPY; po drodze (końce miesięcy) spadek ≥ 20 % od dziś; percentyle zwrotu 10 / 50 / 90. Cechy: nachylenia 30 / 52 / 104 / 260 tyg. ÷ zmienność; kurs wobec linii 30 i 260 tyg.; siła wobec SPY 26 tyg.; nerwowość; zmienność tygodniowa z 52 tyg.; zestaw z wynikami firmy: przychody i zysk r/r (raporty złożone do dnia, `warunki222`, od 2013) jako zastępstwo prognoz analityków, bo historii prognoz nie mamy. Modele: średnia; sama linia 30 tyg.; cztery linie; wszystko; wszystko + wyniki firmy; regresja logistyczna, uczona tylko na latach zakończonych przed rokiem oceny (rozszerzane okno, przerwa 12 mies.), ocena 2014–2025. Miary: AUC, Brier wobec średniej, częstość w dolnej i górnej piątej części. „Zwiększa prawdopodobieństwo” = Brier lepszy od samej średniej i AUC > 0,55 w obu połowach ocenianych lat. Do programu trafią tylko te procenty, które przejdą; pozostałe z podaniem zwykłej częstości. Osobno: zgodność (linia 30 tyg. w górę i przychody oraz zysk rosną > 5 %) wobec niezgodności.

## Etap 238: linie z 2 i 5 lat do inwestowania długoterminowego (pytanie użytkownika)
Zapisane przed uruchomieniem. USA ≥ 10 mld USD, beta < 2, ze spółkami wycofanymi, II 2012 – XI 2026, 10 spółek, bez wyrównywania, koszt 0,1 %, wynik przed i po podatku 19 %. (a) Ranking po linii 30 / 52 / 104 / 156 / 260 tyg., sprzedaż poza 30, przegląd co miesiąc i raz w roku (koniec stycznia); (b) kontrola: 30 tyg. tylko wśród spółek z 5-letnią historią; (c) „zgodne”: tylko spółki, u których rosną wszystkie cztery linie, w kolejności stromości 5 lat, równości 5 lat (nachylenie ÷ odchylenie) albo 30 tyg.; sprzedaż, gdy opada linia 2 lat (przegląd co miesiąc) – podejście z nowego ekranu; (d) średnia miejsc 30 tyg. i 5 lat. (e) Opis: zwrot następnych 1, 3 i 5 lat według piątych części stromości i równości linii 5-letniej. Miary jak dotąd + 2-letnie okresy na minusie, najdłużej pod szczytem, zakupy na rok, 40 połówek spółek, SPY po podatku (sprzedaż na końcu). „Lepsze do długiego terminu” = po podatku nie gorsze niż 30 tyg. i mniejszy spadek, w obu połowach lepsze od SPY po podatku, mediana połówek lepsza od SPY.

## Etap 239: linia z 12 miesięcy cofnięta o miesiąc wobec momentum 12-1 i linii z 30 tygodni (pomysł użytkownika)
Zapisane przed uruchomieniem. USA ≥ 10 mld USD, beta < 2, ze spółkami wycofanymi, II 2012 – XI 2026 i 2008–11, 10 spółek, sprzedaż poza 30, bez wyrównywania, 0,1 %. Rankingi: linia z 30 / 39 / 48 / 52 tyg. bez cofnięcia i cofnięta o 4 tyg.; zwrot 12, 12-1, 6, 6-1 mies. (tygodnie 52 / 26, cofnięcie 4). Główna wersja z pomysłu: linia 48 tyg. kończąca się 4 tyg. temu (12-1). Opis: korelacja kolejności i wspólne spółki w pierwszej 10 z linią 30 tyg. i z momentum 12-1. Miary jak dotąd: zysk, spadek, połowy, po podatku, 40 połówek spółek, 2008–11, t wobec 30 tyg. „Lepsza” = Sharpe i mediana połówek wyższe, żadna połowa okresu gorsza o > 2 pp.

## Etap 240: trzymaj, dopóki tempo linii 5-letniej się utrzymuje lub rośnie; przegląd raz w roku (pomysł użytkownika)
Zapisane przed uruchomieniem. USA ≥ 10 mld USD, beta < 2 przy zakupie, ze spółkami wycofanymi, min. 6 lat historii (linia dziś i sprzed roku), II 2012 – XI 2026, 10 spółek, koszt 0,1 %, przed i po podatku 19 %. Przegląd raz w roku; wynik = mediana i rozrzut z 12 możliwych miesięcy przeglądu. Trzymaj, gdy nachylenie linii z 5 lat ≥ nachylenia sprzed roku × (1 − tolerancja), tolerancja 0 („nie gorsze”) i 10 / 25 % („utrzymuje się”). Wybór dziesiątki: A najbardziej strome z 5 lat; B najbardziej strome, ale tylko te, których tempo się utrzymało lub wzrosło (główna wersja z pomysłu); C największa poprawa tempa; D najrówniejsze z 5 lat, których tempo się utrzymało. Kontrola: B ze sprzedażą losową tej samej częstości (30 prób) – czy to sprawdzanie tempa coś daje; oraz spółki kupione i trzymane bez sprawdzania. Opis: zwrot następnego roku i 3 lat dla spółek z tempem rosnącym / malejącym, w całej puli i wśród 30 najbardziej stromych. Porównanie: SPY, lista 30 tyg., „równe 5 lat” z etapu 238. „Działa” = mediana z 12 miesięcy po podatku lepsza od SPY w obu połowach.

## Etap 241: okno rosnące o rok albo cała historia zamiast przesuwanego okna 5 lat (pomysł użytkownika)
Zapisane przed uruchomieniem. Założenia jak w etapie 240 (10 spółek, przegląd raz w roku, 12 miesięcy przeglądu, po podatku 19 %). (1) Rosnące: przy zakupie linia z 5 lat, początek okna zostaje na stałe, co rok dochodzi rok; trzymaj, gdy nachylenie ≥ poprzedniego × (1 − tolerancja). (2) Cała historia: linia od początku notowań (dane od 2006 r., min. 5 lat); wybór i sprawdzanie na tej samej linii. Wybór: najbardziej strome i najrówniejsze (nachylenie ÷ odchylenie). Tolerancja 0 / 10 / 25 %. Porównanie z przesuwanym oknem z etapu 240 na tych samych warunkach zakupu (bez wymogu poprawy tempa przy zakupie, żeby różnił się tylko sposób sprawdzania). Opis: następny rok i 3 lata po tempie rosnącym / malejącym dla każdego sposobu. „Lepsze” = mediana po podatku wyższa niż przy oknie przesuwanym i niż SPY w obu połowach, spadek nie głębszy.
Dopisane po wynikach etapu 241, przed uruchomieniem kontroli: wersje, które prawie nie sprzedają, zależą od jednej dziesiątki z 2012 r. Kontrola: te same zasady startujące co miesiąc od I 2012 do XI 2021 (min. 5 lat trzymania), wynik do XI 2026 wobec SPY z tego samego okresu.

## Etap 242: wzrost z całej historii od debiutu, premia za długość historii, trzymanie 5 lat (pomysł użytkownika)
Zapisane przed uruchomieniem. USA ≥ 10 mld USD w dniu wyboru, ze spółkami wycofanymi, min. 5 lat historii. Historia miesięczna z Yahoo od debiutu (najwcześniej lata 60.), dopasowana do naszych kursów; spółki, których Yahoo nie ma (wycofane), z naszych danych od 2006 r. – mają zaniżony staż, co podać. Linia regresji log kursu z całej historii do dnia wyboru. Punkty: nachylenie × premia za staż: bez premii; × pierwiastek z (lata ÷ 30, najwyżej 1); × (lata ÷ 30, najwyżej 1); równość (nachylenie ÷ odchylenie) × pierwiastek; równość × lata ÷ 30. Dziesięć i dwadzieścia pierwszych, po równo, kupione i trzymane 5 lat bez sprawdzania (wycofana → SPY). Główny punkt: koniec XI 2021 → XI 2026. Kontrola: starty co miesiąc I 2008 – XI 2021. Porównanie: SPY, wszystkie spółki puli po równo, 10 losowych (200 razy). „Działa” = lepsze od SPY w > 60 % startów i w obu połowach startów.
Dopisane po pobraniu danych, przed obliczeniami etapu 242: Yahoo nie ma 260 z 1223 spółek (wycofane), więc ich staż jest zaniżony i premia za staż faworyzuje ocalałe. Kontrola: te same punkty na historii uciętej do 2006 r. dla wszystkich.

## Etap 243: tylko największe spółki, pełna historia z premią za staż, 10 najlepszych wybieranych co roku (pomysł użytkownika)
Zapisane przed uruchomieniem. Koszyki wg kapitalizacji w dniu wyboru: 100 największych (główna wersja), 50, 200, 500. Punkty jak w etapie 242: nachylenie linii od debiutu × min(staż ÷ 30, 1); dla porównania bez premii. Raz w roku: zostaje 10 najlepszych (sprzedaż poza 10) albo sprzedaż dopiero poza 20; także 20 spółek (poza 20 / 40). Bez wyrównywania, koszt 0,1 %, przed i po podatku 19 %. II 2012 – XI 2026 (wcześniej nie mamy kapitalizacji ze spółkami wycofanymi). Mediana i rozrzut z 12 miesięcy przeglądu. Kontrole: historia ucięta do 2006 r. dla wszystkich (ocalałe spółki); bez 3 najlepszych spółek; cały koszyk po równo; starty co miesiąc do XI 2021 wobec SPY. „Działa” = po podatku lepsze od SPY w obu połowach (mediana z 12 miesięcy) i > 60 % startów, także na historii od 2006 r.

## Etap 244: ta sama metoda dla wszystkich spółek od 10 mld USD (prośba użytkownika)
Zapisane przed uruchomieniem. Jak etap 243, koszyk = kapitalizacja ≥ 10 mld USD w dniu wyboru (główna wersja) oraz ≥ 20 / 50 / 100 / 200 mld; 10, 20 i 30 spółek; sprzedaż poza N lub 2N; z premią za staż i bez. Opis: skład, w którym punkcie szeroki koszyk przegrywa (wielkość wybranych spółek, zwrot następnego roku według wielkości wśród 30 najwyżej punktowanych). Kryterium jak w 243.

## Etap 245: „spółki jak Apple i Broadcom” – równy wzrost przez całą historię (prośba użytkownika)
Zapisane przed uruchomieniem. Linia z całej historii (miesięcznie) znana w dniu wyboru. Warunki główne: staż ≥ 10 lat, R² ≥ 0,80, kurs w kanale ± 2 odchylenia, linia rośnie ≥ 15 % rocznie. Kolejność: stromość × staż min(lata/30, 1). Koszyki: ≥ 10 mld USD i 100 największych; 10 i 20 spółek, przegląd raz w roku, sprzedaż dopiero, gdy spółka przestaje spełniać warunki (główna) albo wypada poza N. Porównania: bez warunku R², R² ≥ 0,90, R² < 0,80, kurs pod linią, kolejność wg R². Opis: następny rok i następne 5 lat ponad SPY według R² i według miejsca w kanale (tylko linie ≥ 15 % rocznie). Kryterium jak w 243: po podatku lepiej od SPY w obu połowach i ≥ 65 % startów. Poza konkursem: lista na dziś.

## Etap 246: wzrost roczny linii × R² z całej historii (pomysł użytkownika; u Clenowa na 90 dniach)
Zapisane przed uruchomieniem. Punkty = (exp(12·nachylenie) − 1) × R², linia z całej historii znanej w dniu wyboru, staż ≥ 5 lat. Koszyki: 100 największych (główny) i ≥ 10 mld USD; 10 spółek (też 20), raz w roku, sprzedaż poza 10 / 20. Porównania: sam wzrost roczny; wzrost × staż; wzrost × R² × staż; wzrost × R² przy stażu ≥ 10 lat. Kryterium jak w 243 oraz lepiej niż wzrost × staż. Lista na XI 2026.
Dopisane po wyniku (wersja „od 10 lat” spełniła kryterium): kontrola sąsiadów – próg stażu 7 / 8 / 9 / 11 / 12 / 15 lat, koszyki 75 / 125 / 150 największych, sam wzrost od 10 lat (czy R² cokolwiek wnosi), 8 / 12 / 15 spółek, sprzedaż poza 12 / 15, bez samego Broadcoma.

## Etap 247: wzrost roczny × R² z całej historii, jedyny warunek: rok na giełdzie (wersja użytkownika)
Zapisane przed uruchomieniem. Jak etap 246, ale staż ≥ 1 rok (13 zamknięć miesięcznych); koszyki 100 i 500 największych; 10 i 20 spółek, przegląd raz w roku, sprzedaż poza 10 / 20. Obok staż ≥ 3, 5 i 10 lat. Opis: wiek wybieranych spółek i ich następny rok ponad SPY według wieku; lista na XI 2026 z odchyleniem od linii. Kryterium jak w 243.

## Etap 248: własne tempo w kanale, przyspieszające w górę, zwalniające w dół (opis użytkownika)
Zapisane przed uruchomieniem. Bez premii za wiek; staż ≥ 3 lata (mniej nie da się ocenić „długoletniego trendu”). Punkty równego wzrostu = wzrost roczny z całej historii PO ODJĘCIU najlepszych 12 miesięcy × R² z całej historii; kurs w kanale ± 2. Tempo = nachylenie z 24 mies. ÷ nachylenie z całej historii (kontrola: 12 mies.). Wersje na 100 największych, 10 spółek: (A) wzrost linii × R², (B) bez najlepszego roku × R², (C) B × tempo przycięte do 0,5–1,5, (D) wybór jak B, wielkość pozycji wg tempa, (E) B bez zwalniających (tempo < 0,5), (F) kontrola odwrotna: B ÷ tempo. Przegląd co 12 i co 3 miesiące. 500 największych: A, B, C, E. Główna: C co 12 miesięcy. Opis: następny rok ponad SPY według tempa. Kryterium jak w 243.
Dopisane po wyniku (najlepsza D co 3 miesiące: 18,3 / −37): kontrola – równe wagi z wyrównywaniem co kwartał (czy to samo wyrównywanie), wagi odwrotne, tempo z 12 / 18 / 36 mies., zakres wag 0,67–1,33 i 0,25–2, przegląd co 1 / 2 / 4 / 6 mies., 8 / 15 / 20 spółek, sprzedaż poza 15 / 20, koszyki 75 / 150, bez kanału, bez Broadcoma, staż ≥ 5.

## Etap 249: „na lata” na GPW (pytanie użytkownika)
Zapisane przed uruchomieniem. Te same zasady co etap 248 (wzrost bez najlepszego roku × R², kanał ± 2, staż ≥ 3 lata, wielkość wg tempa, 10 spółek, co 3 miesiące), koszt 0,3 %. Pule: WIG20+mWIG40+sWIG80 dzisiejsze (główna, jak na stronie), cały WIG z obrotem ≥ 0,5 mln zł tygodniowo w dniu wyboru, 60 i 100 o największym obrocie. Porównania: cała pula po równo (najważniejsze, bo skład jest dzisiejszy, bez spółek wycofanych), WIG, wzrost linii × R², równe wagi, lista 30 tygodni z tej samej puli. Okres II 2010 – XI 2026, osobno II 2007 – XII 2009; połowy; bez 3 najlepszych. Kryterium: po kosztach lepiej od puli w obu połowach i płytszy albo równy spadek; starty od 2010 do 2021.

## Etap 250: jakie okno dla listy „na lata” (pytanie użytkownika; MSFT ok. 13 lat w miejscu)
Zapisane przed uruchomieniem. Zasady etapu 248, ale linia, R², kanał i wzrost bez najlepszego roku z ostatnich najwyżej 3 / 4 / 5 / 7 / 10 / 12 / 15 / 20 lat albo z całej historii (młodsza spółka: tyle, ile ma, min. 3 lata); tempo = 24 mies. ÷ linia okna. Dodatkowo średnie miejsce z okien 5, 10 i cała historia. 100 największych z USA. Dwa pytania: (1) opis, wszystkie spółki spełniające warunki: po 12 i 36 miesiącach jak często kurs wyżej, jak często wyżej I w przedłużonym kanale, ile kanał ma szerokości, mediana błędu przedłużonej linii (niezależna od szerokości kanału), związek punktów ze zwrotem ponad SPY; (2) strategia 10 spółek co 3 miesiące. Wybór okna tylko, gdy sąsiednie okna są podobne; pojedynczy szczyt = przypadek.
Dopisane po wyniku (12–20 lat podobne): kontrola okien 11 / 13 / 14 / 16 / 17 / 18 lat, bez opisu.

## Etap 251: ocena tempa wzrostu z uwzględnieniem niepewności (prośba użytkownika: bez progów lat, bez faworyzowania starych i wolnych)
Zapisane przed uruchomieniem. R² poziomu kursu względem czasu rośnie z długością próby także dla błądzenia losowego z dryfem (pozorna regresja), więc zastępujemy je rachunkiem na miesięcznych zmianach log kursu ponad S&P 500. Waga miesiąca = 0,5^(wiek / H). Średnia m, wariancja s², liczba efektywna n = (Σw)²/Σw². Bayes empiryczny: ocena = p + (m − p)·τ²/(τ² + s²/n), p i τ² z przekroju koszyka w dniu wyboru (τ² = wariancja średnich − średnia s²/n). Jedyny wymóg: 12 miesięcy zmian. Główna wersja: H = 5 lat, 100 największych, 10 spółek po równo, co 3 miesiące, sprzedaż poza 10. Kontrole: H = 3 / 7 / 10 / bez zapominania; sama średnia bez ściągania; dolna granica m − 1·s/√n; prawdopodobieństwo, że spółka rośnie szybciej niż rynek (ocena ÷ odchylenie a posteriori); 500 największych (najtrudniejsza próba, poprzednie wzory tam zawodziły); sprzedaż poza 20. Porównanie: etap 248 (cała historia) i okno 15 lat, po równo. Opis: wiek i tempo wybranych, związek z następnym rokiem. Kryterium jak w 243 oraz działanie na obu koszykach.
Dopisane po wyniku (główna wersja nie spełnia kryterium; ściąganie do średniej znów wybiera starsze spółki, sama średnia ma spadek ok. −57): ostatnia próba w tej serii – wybór wg samego tempa (H = 5 / 10 / bez zapominania), a niepewność w wielkości pozycji: część ∝ 1/s (równe ryzyko) i ∝ ocena Bayesa ÷ s² (Kelly). Część najwyżej 20 %. Dla porównania okno 15 lat (etap 250) po równo i ∝ 1/s. Oba koszyki. Opis: wiek, udział spółek < 5 i < 10 lat, tempo. Po tej próbie nie szukamy dalej wzoru z samego kursu.

## Etap 252: ile czasu kurs spędza blisko linii (pomysł użytkownika)
Zapisane przed uruchomieniem. Okno 15 lat, 100 największych, po równo, co 3 miesiące. Udział miesięcy w ± 1 i ± 2 własnych odchyleniach (oczekiwanie: ok. 68 / 95 % u każdej spółki z definicji, więc nie rozróżnia) oraz w stałym pasie ± 25 % od linii, takim samym dla wszystkich (główna wersja). Punkty = wzrost bez najlepszego roku × udział zamiast × R²; kontrola pasa ± 15 / ± 40 %. Opis: rozrzut miary, związek z R², z następnym rokiem i z trafnością przedłużonej linii po 12 miesiącach.

## Etap 253: odchylenie w procentach od linii zamiast kanału ze zmienności (uwaga użytkownika)
Zapisane przed uruchomieniem. Okno 15 lat, 100 największych, po równo, co 3 miesiące. Warunek dziś: brak / ± 2 własne odchylenia (obecny) / stały pas ± 25 / ± 40 / ± 60 % / tylko nie niżej niż 40 % pod linią. Punkty: wzrost bez najlepszego roku × R² (główne) oraz wzrost ÷ (1 + typowa odległość od linii w %). Opis: następny rok ponad SPY według dzisiejszej odległości od linii w stałych przedziałach.

## Etap 254: wstęga Bollingera wokół linii regresji (pomysł użytkownika)
Zapisane przed uruchomieniem. Środek = linia regresji z 15 lat zamiast SMA, szerokość = ± 2 odchylenia logarytmu zamknięć z 20 ostatnich miesięcy (kontrola 12 / 36). Miara = udział miesięcy w pasie. Punkty: wzrost bez najlepszego roku × udział (główne, 20 mies.); wzrost × R² × udział; próg udział ≥ 80 % i × R². Bez warunku kanału. Pozostałe zasady i kryterium jak w etapie 253.

## Etap 255: kanał użytkownika: prosta regresji ± 2 × stdev(prosta, N)
Zapisane przed uruchomieniem. Prosta z 15 lat (log kursu); odchylenie wartości samej prostej z N miesięcy = nachylenie × √((N² − 1) / 12), więc kanał ± 2 to tyle, ile prosta pokonuje w ok. 0,58 × N miesięcy: szybciej rosnąca spółka dostaje proporcjonalnie szerszy kanał, a jej wahania go nie poszerzają. Miara = udział miesięcy z kursem w kanale. N = 36 (główne), 12 / 24 / 60. Punkty: wzrost bez najlepszego roku × udział zamiast × R²; wzrost × R² × udział; próg udział ≥ 60 % i × R². Zasady i kryterium jak w etapie 253, bez warunku kanału na dziś; dodatkowo wersja z warunkiem „dziś w kanale”.
Dopisane po wyniku (wersja „udział w kanale N 36 × wzrost, dziś w kanale” najlepsza: 20,1 / −33, po podatku 17,4 / 17,7): kontrola – N 24 / 30 / 42 / 48 / 60, okno prostej 10 / 12 / 13 / 17 / 20 lat, 8 / 12 / 15 / 20 spółek, sprzedaż poza 15 / 20, przegląd co 1 / 6 / 12 miesięcy, sam warunek „dziś w kanale” bez miary i z R², tylko „dziś nie pod kanałem”, 500 największych, bez AVGO i NVDA.

## Etap 256: jaki zakres prostej dla kanału z etapu 255 (pytanie użytkownika)
Zapisane przed uruchomieniem. Okno 4 / 5 / 7 / 8 / 10 / 12 / 15 / 20 / 25 lat i cała historia (młodsza spółka: tyle, ile ma, min. 3 lata) × N 30 / 36 / 42; reszta jak w etapie 255. Oceniamy średnią z trzech N i sąsiednich okien, nie pojedynczy szczyt; także obie połowy po podatku i bez Broadcoma.

## Etap 257: wersja do wstawienia: prosta z 10 lat, w kanale ponad 80 % czasu (decyzja użytkownika)
Zapisane przed uruchomieniem. N = 36, próg udziału > 80 %; wśród nich kolejność wg wzrostu bez najlepszego roku (główna) albo × udział; z warunkiem „dziś w kanale” i bez. Gdy spółek jest mniej niż 10, reszta czeka w gotówce (0 %) – druga wersja: wtedy pieniądze dzielone po równo między te, które są. Kontrola progu 70 / 75 / 85 / 90 %.
Doprecyzowane przez użytkownika przed wstawieniem: wśród spółek z udziałem > 80 % kolejność = roczny wzrost samej prostej (bez odejmowania najlepszego roku). Sprawdzamy z warunkiem „dziś w kanale” i bez, progi 70 / 75 / 85 / 90 %, okna 8 / 12 / 15 lat, bez AVGO i NVDA.

## Etap 258: punkty = roczny wzrost prostej × udział czasu w kanale (użytkownik, zamiast progu 80 %)
Zapisane przed uruchomieniem. Prosta z 10 lat, N = 36, 100 największych, 10 po równo, co 3 miesiące. Bez warunku na dziś (dosłownie jak w opisie) i z warunkiem „dziś w kanale”; obok wersja z progiem 80 %; okna 8 / 12 / 15 lat; bez AVGO i NVDA.
Doprecyzowane przez użytkownika przed wstawieniem: próg udziału > 70 %, kolejność = wzrost prostej × udział. Z warunkiem „dziś w kanale” (główna) i bez; progi 60 / 65 / 75; okna 12 / 15 lat; bez AVGO i NVDA.

## Etap 259: nowa zasada „na lata” na GPW (prośba użytkownika)
Zapisane przed uruchomieniem. Zasada z etapu 258 bez zmian: prosta z 10 lat (młodsza: ile ma, min. 3), kanał ± 2 × stdev(prosta, 36 mies.), w kanale > 70 % czasu i dziś, punkty = wzrost prostej × czas, 10 po równo, co 3 miesiące, koszt 0,3 %. Pule i porównania jak w etapie 249 (najważniejsze: cała pula po równo, bo skład jest dzisiejszy). Kontrole: okno 7 lat, bez progu, bez warunku na dziś, 5 / 15 spółek, lista z 30 tygodni. Gdy warunki spełnia mniej niż 10 spółek, reszta w gotówce (0 %).
Decyzja użytkownika po wyniku: próg 80 % zamiast 70 % (ta sama kolejność wzrost × czas); poniżej liczby tej wersji, progi 75 / 85 / 90.

## Etap 260: jeden ranking dla każdego zakresu (prośba użytkownika: „punkty rób dla wszystkich przedziałów czasowych”)
Zapisane przed uruchomieniem. Ta sama zasada co na liście „na lata” (w kanale > 80 % czasu i dziś, punkty = wzrost prostej na rok × czas, kanał ± 2 × odchylenie prostej z 30 % zakresu, 10 lat: 36 miesięcy), prosta z 30, 52, 104 i 260 tygodni, z 10 lat i z całej historii. USA: 100 największych w dniu wyboru (tygodnie `tyg178p`), GPW: WIG20 + mWIG40 + sWIG80 z dzisiejszego składu, koszt 0,3 %. 10 po równo, brakujące miejsca w gotówce; główna wersja: przegląd co 3 miesiące, sprzedaż poza 10; dla porównania co miesiąc. Kontrola bez progu 80 % i bez warunku na dziś (sam iloczyn) oraz sam kąt z 30 tygodni (dotychczasowa lista: poza 30, co miesiąc). Wynik służy tylko do opisu na stronie i wyboru zakresu startowego, zasady wybrał użytkownik.

## Etap 261: R² bez premii za staż (prośba użytkownika; tylko kafelek, bez testu strategii)
Pomysł zapisany przed sprawdzeniem: trend rośnie z kwadratem długości, a wahania kursu wokół prostej (błądzenie losowe) z długością, więc R²/(1 − R²) rośnie proporcjonalnie do długości; przeliczenie na 10 lat = × 120 / n. Sprawdzian: te same spółki z historią uciętą do 4 / 5 / 7 / 10 / 15 / 20 lat mają mieć podobny wynik; porównanie z poprawką kwadratową.

## Etap 262: przebicie GLB i dolna część kanału jako sygnał kupna (prośba użytkownika)
Zapisane przed uruchomieniem. Ranking z 10 lat (etap 258: w kanale > 80 % czasu i dziś, wzrost × czas), 100 największych z USA, koszt 0,1 %. Raz w miesiącu: trzymamy spółkę, dopóki jest w pierwszej 30 rankingu; na wolne miejsca (10, po równo) kupujemy tylko spółki z pierwszej 30 z sygnałem w tym miesiącu, od najwyżej stojącej; brak sygnału = gotówka (osobno: wolne pieniądze w S&P 500).
Sygnały: (A) GLB: miesięczne zamknięcie przebija szczyt wszech czasów niepobity przez ≥ 3 miesiące; (B) dół kanału: kurs w kanale, ale nie wyżej niż połowa drogi od prostej do dolnej granicy (położenie ≤ −0,5); (C) A albo B. Najważniejsze porównanie: to samo bez sygnału (kup najwyższe wolne miejsce, sprzedaj poza 30), bo sprzedaż poza 30 sama zmienia wynik; dalej obecna zasada 10 / 10 co 3 miesiące i S&P 500.
Kontrole: B przy ≤ −0,3 / −0,7, A z ostatnich 3 miesięcy, bez AVGO i NVDA, starty co kwartał 2012–2021, połowy. Opis niezależny od strategii: średni zwrot 3 i 12 miesięcy po sygnale wobec średniej pierwszej 30 w tym samym miesiącu (różnica średnia z miesięcy, błąd z bloków 12-miesięcznych).
GPW: to samo z rankingiem z 30 tygodni (etap 260, sprzedaż poza 30 spośród rosnących wg punktów, bo warunki spełnia za mało spółek), koszt 0,3 %, sygnały z miesięcy. Kryterium: sygnał lepszy od tej samej strategii bez sygnału w obu połowach i w większości startów.
Dopisane po wyniku (C: 20,4 / −32 w USA, ale opis po sygnale ≈ 0): kontrola losowa – 200 razy sygnał losowy o tej samej częstości co C i A (każda spółka pierwszej 30 niezależnie w miesiącu), ta sama sprzedaż poza 30; oraz C z progiem −0,3 / −0,7 i kolejność losowa zamiast rankingu.

## Etap 263: jak zmniejszyć spadek listy USA z 10 lat (pytanie użytkownika, obecnie 21,7 / −50)
Zapisane przed uruchomieniem. Baza: etap 258, 10 / 10, co 3 miesiące, próg 80 %, 100 największych, II 2012 – XI 2026. Sposoby, każdy osobno:
(1) więcej spółek 15 / 20; (2) sprzedaż dopiero poza 20 / 30; (3) prosta z 12 / 15 lat; (4) najwyżej 3 (2 / 4) spółki z jednego sektora (sektor dzisiejszy z listy); (5) wagi ∝ 1 / zmienność z 12 miesięcy, ustawiane przy przeglądzie; (6) filtr rynku: S&P 500 na koniec miesiąca pod średnią z 10 miesięcy → bez nowych zakupów / całość w gotówce; (7) część w akcjach = 20 / 25 % ÷ zmienność listy z 6 miesięcy, najwyżej 100 %; (8) stała część: 70 / 50 % listy, reszta S&P 500 albo gotówka (0 %), wyrównanie raz w roku. Miary: zysk, spadek, Sharpe, po podatku (1–5), połowy, 2022, najgorsze 12 miesięcy, starty co kwartał wobec S&P 500. Dobry sposób: spadek płytszy o ≥ 10 pp we wszystkich przesunięciach przeglądu, sąsiednie ustawienia podobne, zysk na jednostkę spadku lepszy niż przy zwykłym zmniejszeniu kwoty (8, gotówka). Na końcu jedno połączenie najwyżej dwóch sposobów, jeśli oba są dobre osobno.

## Etap 264: pół USA, pół GPW tą samą metodą linii (prośba użytkownika)
Zapisane przed uruchomieniem. USA: ranking z 10 lat, GPW: ranking z 30 tygodni, oba z warunkiem > 80 % czasu i dziś w kanale, 10 po równo, brakujące miejsca w gotówce, co 3 miesiące, sprzedaż poza 10, koszt 0,1 / 0,3 %. Podział 50 / 50 wyrównywany w styczniu. II 2012 – XI 2026, w złotych (USD/PLN z Yahoo, koniec miesiąca), obok bez zmian kursu dolara. Porównanie: pół S&P 500 (w zł), pół WIG. Z trzech przesunięć przeglądu środkowe wg zysku. Ostrożna wersja GPW (dzisiejszy skład zawyża): miesięczny zwrot listy − zwrot całej puli po równo + WIG.

## Etap 265: po ile spółek na rynek przy podziale pół USA, pół GPW (pytanie użytkownika)
Zapisane przed uruchomieniem. Zasady etapu 264 (USA 10 lat, GPW 30 tygodni, sprzedaż po wypadnięciu z pierwszych N, co 3 miesiące, puste miejsca w gotówce, złote, wyrównanie w styczniu). N = 3, 4, 5, 6, 8, 10, 12, 15, 20, najpierw tyle samo na obu rynkach, potem siatka osobno dla USA i GPW. Każda liczba to mediana z 9 par przesunięć przeglądu, z zakresem. Obok: połowy okresu, bez jednej najlepszej spółki z każdego rynku, GPW ostrożnie (− cała pula + WIG). Wybór: nie najwyższy zysk, tylko środek płaskiego obszaru, w którym zysk i zysk ÷ spadek są dobre w obu połowach i także bez najlepszych spółek.

## Etap 266: czy próg czasu w kanale szkodzi na GPW (pytanie użytkownika)
Zapisane przed uruchomieniem. GPW, prosta z 30 tygodni, punkty = wzrost × czas, 10 / 10, co 3 miesiące, koszt 0,3 %, puste miejsca w gotówce, II 2010 – XI 2026. Próg czasu 0 / 50 / 60 / 70 / 80 / 90 %, każdy z warunkiem „dziś w kanale” i bez. Obok: część w akcjach, połowy, bez najlepszej spółki, i to samo, gdy bez filtra trzymać w akcjach tylko tyle, ile miała wersja z filtrem (żeby oddzielić wybór spółek od gotówki). Opis: następne 3 miesiące spółek z pierwszej 30 wg punktów, które przechodzą warunek, wobec tych, które nie przechodzą.

## Etap 267: pula USA od 10 mld USD zamiast 100 największych (prośba użytkownika)
Zapisane przed uruchomieniem. Obecna zasada (10 lat, > 80 % czasu i dziś w kanale, wzrost × czas, 10 / 10, co 3 miesiące, 0,1 %), II 2012 – XI 2026. Pule w dniu wyboru: 50 / 100 / 150 / 200 / 300 / 500 największych i wszystkie od 10 mld USD (oraz od 20, 50, 100 mld). Zysk, spadek, Sharpe, po podatku, połowy, 2022, starty co kwartał wobec S&P 500, bez AVGO i NVDA, ile spółek spełnia warunki i mediana kapitalizacji wybranych. Obok 20 spółek z puli od 10 mld.

## Etap 268: kontrola etapu 267 (zarzut użytkownika: „coś jest nie tak z obliczeniami”)
Zapisane przed uruchomieniem. (1) Wymagana długość historii: co najmniej 3 (jak na stronie) / 5 / 7 / 10 lat przy pulach 100, 200, od 10 mld USD. (2) Przegląd transakcji puli od 10 mld: największe straty, miesięczne zmiany poza −60…+100 %, spółki znikające z danych. (3) Niezależny, prosty rachunek portfela (bez funkcji bieg48) i niezależna regresja (numpy polyfit) na próbce. (4) Opis bez portfela: średni zwrot następnych 12 miesięcy dziesiątki wobec całej puli po równo.

## Etap 269: prosta z 5 lat na trzech pulach USA (prośba użytkownika)
Zapisane przed uruchomieniem. Prosta z 60 miesięcy (kanał ± 2 × odchylenie prostej z 18 miesięcy = 30 %), pełne 5 lat historii (obok min. 3), warunki, punkty i zasady jak w etapie 268; pule 100 / 200 / od 10 mld USD. Obok 10 lat z pełną historią oraz 5 lat liczone tylko wśród spółek z pełnymi 10 latami. Miesięczne kursy, żeby były też spółki wycofane (etap 260 liczył 5 lat z tygodni i miał ok. 86 % spółek).

## Etap 271: VIX ÷ VIX3M jako filtr rynku (pytanie użytkownika, próg „> 0,7”)
Zapisane przed uruchomieniem. Lista USA (100 największych, pełne 10 lat, 10 / 10 co 3 miesiące), II 2012 – XI 2026, dzienne wyniki z kursów trzymanych spółek. Sygnał: dzienne zamknięcie VIX / VIX3M > próg 0,70 / 0,80 / 0,85 / 0,90 / 0,95 / 1,00 / 1,05. Reakcja na zamknięciu następnego dnia, koszt 0,1 % od kwoty. Wersje: (A) wyjście całości do gotówki, powrót gdy ≤ progu; (B) to samo na średniej z 5 dni; (C) bez nowych zakupów, gdy sygnał na koniec miesiąca przeglądu (wolne pieniądze czekają do następnego przeglądu). Uczciwe porównanie: stała część w akcjach równa średniej części filtra. Miary: zysk, spadek dzienny, Sharpe, połowy, 2018 / 2020 / 2022, zmian na rok, % dni poza rynkiem. Obok sam S&P 500 od 2008 (cała historia VIX3M), bo obejmuje bessę 2008. Kryterium: lepszy stosunek zysku do spadku niż przy stałej części, przy sąsiednich progach też.
Dopisane przed wynikiem dla indeksów (pomysł użytkownika: lepiej na Nasdaq-100 i S&P 500 jako CFD): ten sam filtr A i B na ^GSPC i ^NDX (kursy bez dywidend, jak CFD z wyrównaniem dywidend pominiętym) od początku VIX3M, dźwignia 1× i 2×. Koszt CFD: finansowanie ^IRX + 3 % rocznie od wartości pozycji za każdy dzień trzymania, spread i poślizg 0,02 % za stronę; wolna gotówka 0 %. Porównanie: CFD bez filtra, ten sam indeks jako ETF (SPY / QQQ z dywidendami) bez filtra i z filtrem, stała część. Dodatkowo odwrócenie (> 1 = kup) jako kontrola kierunku i podział na połowy.

## Etap 272: po jakim czasie kurs robi wzrost zapowiadany przez prostą (pytanie użytkownika)
Zapisane przed uruchomieniem. Każdy miesiąc 2012–2026, 100 największych z USA, pełne 10 lat, spełnia warunki; osobno pierwsza 10. Cel = dzisiejszy kurs × (1 + roczny wzrost prostej). Jak często miesięczne zamknięcie (z dywidendami) osiąga cel w ciągu 12 / 24 / 36 / 60 miesięcy (tylko starty z pełnym okresem obserwacji), mediana czasu, rzeczywisty zwrot po 12 miesiącach wobec zapowiadanego. Podział: kurs dziś pod prostą (−15 % i niżej) / blisko / nad prostą (+15 % i wyżej) oraz tempo prostej do 20 / 20–35 / ponad 35 %. GPW, 30 tygodni, pierwsza 10: to samo z celem rocznym. Przypadki nachodzą na siebie, więc podajemy też wynik po latach.

## Etap 273: na jakie liczby można liczyć na GPW (30 tygodni) i kontrola etapu 272 (prośba użytkownika)
Zapisane przed uruchomieniem. GPW, spółki spełniające warunki z pierwszej 10 (30 tygodni, > 80 % i dziś), I 2010 – X 2026, koszt 0,3 % za stronę pominięty w opisie pojedynczych spółek. Po 1 / 3 / 6 / 12 miesiącach: 1 na 4 najgorszych, środek, 1 na 4 najlepszych, średnia, % strat, wobec średniej całej puli; jak często w 3 / 6 / 12 miesięcy dotyka +10 / +20 / +30 / +50 % i −10 / −20 / −30 %. Transakcje według zasady (co 3 miesiące, do wypadnięcia z 10): czas trzymania, wynik, % na plus. Kontrola 272: ten sam cel (+29 % itd.) dla całej setki największych z USA i dla S&P 500 w tych samych datach.
