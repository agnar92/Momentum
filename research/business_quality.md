# Strategia: najpierw jakość biznesu, potem cena

## Cel inwestycyjny

Budujemy uniwersum najlepszych przedsiębiorstw, a nie listę najtańszych akcji. Spółka musi najpierw przejść ocenę jakości biznesu i wiarygodności wyników. Dopiero wtedy liczymy PEG, DCF i potencjał ceny.

- **Kupuj / kandydat do zakupu:** wyjątkowy biznes + cena uczciwa lub z dyskontem do konserwatywnej wartości.
- **Obserwuj:** wyjątkowy biznes, ale cena jest zbyt wysoka. Nie obniżamy wymagań jakościowych tylko dlatego, że kurs spadł.
- **Odrzuć / wstrzymaj:** słaby model biznesowy, pogarszająca się ekonomika produktu albo istotne niewyjaśnione ryzyka raportowania.
- **Brak danych:** nie utożsamiamy braku danych z dobrym wynikiem.

## Etap A — jakość przedsiębiorstwa (bez ceny akcji)

### 1. Dowód popytu na produkt/usługę
- wzrost przychodów na rozwodnioną akcję i wzrost organiczny, jeśli możliwy do wyodrębnienia;
- wzrost przychodów szybszy niż rynek / branża, a nie tylko korzystanie z koniunktury;
- powtarzalność wzrostu w kilku latach i kwartałach;
- stabilna lub rosnąca marża brutto jako przybliżenie siły cenowej i atrakcyjności produktu;
- utrzymanie / poprawa marży operacyjnej i FCF przy wzroście skali;
- koncentracja klientów, churn, retencja, backlog, ARR, wolumeny i ceny — zależnie od modelu, z raportów i danych segmentowych.

Wzrost sprzedaży i marż jest mocnym dowodem, ale nie wystarcza samodzielnie: może wynikać z przejęć, cen, miksu, cyklu, jednorazowych kontraktów lub zmian księgowych. Wzrost organiczny, wolumeny, retencja i marża brutto pomagają ustalić źródło.

### 2. Ekonomia i przewaga konkurencyjna
- marża brutto i jej trend 5-letni;
- ROIC/FCF ROIC, zwrot na kapitale i ich trwałość;
- konwersja zysku na gotówkę i FCF na akcję;
- wzrost bez nadmiernego wzrostu kapitału obrotowego;
- niska potrzeba ciągłego finansowania i rozsądne rozwodnienie;
- trwałość przewagi: koszty zmiany dostawcy, efekty sieciowe, marka, skala, patenty, dystrybucja, koszty jednostkowe lub przewaga danych.

Nie przypisujemy automatycznie „moatu” na podstawie wysokiej marży. Szukamy dowodów, że marża i zwroty utrzymują się w czasie oraz na tle konkurencji.

### 3. Jakość zarządzania i alokacja kapitału
- przejęcia: cena, zwrot na kapitale, goodwill i późniejsze odpisy;
- SBC, rozwodnienie, skup akcji i dywidendy;
- zadłużenie, leasing, zobowiązania emerytalne i płynność;
- transakcje z podmiotami powiązanymi, zmiany audytora, korekty raportów i słabości kontroli wewnętrznej;
- zgodność deklaracji zarządu z późniejszymi wynikami.

### 4. Forensic Quality — wiarygodność sprawozdań
Sygnały ostrzegawcze obejmują:
- zysk netto bez konwersji na CFO/FCF;
- dodatnie accruals i szybki wzrost należności / zapasów względem sprzedaży;
- kapitalizowanie kosztów i nietypowe zmiany polityki rachunkowości;
- zysk GAAP wyraźnie wyższy od znormalizowanego;
- duże SBC, emisje akcji i rozwodnienie;
- rosnący goodwill i przejęcia, które nie poprawiają ekonomiki;
- opóźnione raporty, korekty, zmiany audytora, transakcje powiązane.

Beneish M-Score można dodać jako jeden z sygnałów po zebraniu i zweryfikowaniu kompletu historycznych danych. Nie traktujemy go jako werdyktu. Progi i wyjątki branżowe muszą być jawne.

## Etap B — wycena wyłącznie firm, które przeszły etap A

- PEG-H na znormalizowanym, rozwodnionym EPS; nie używać PEG mechanicznie dla cyklicznych i firm po zmianie modelu.
- DCF na konserwatywnym FCF po SBC, z uwzględnieniem długu, leasingu i scenariuszy bear/base/bull.
- Porównanie z własną historią wyceny i podobnymi spółkami jako kontrola, nie zamiennik wyceny.
- Wymagany margines bezpieczeństwa; wycena uczciwa to górna granica ceny zakupu, nie sygnał do gonienia kursu.
- Zbyt drogie firmy trafiają na listę obserwacyjną z ceną docelową / poziomem alertu.

## Logika decyzji

| Jakość biznesu | Wycena | Decyzja |
|---|---|---|
| Wyjątkowa | Niedowartościowana | Kandydat do zakupu |
| Wyjątkowa | Uczciwa | Kandydat do zakupu / etapowanie |
| Wyjątkowa | Droga | Obserwuj, czekaj na cenę |
| Średnia / słaba | Tania | Nie kupuj tylko z powodu taniości |
| Niepotwierdzona | Dowolna | Wstrzymaj, zbierz dane |

## Zasady metodologiczne

1. Nie zmieniamy wag na podstawie intuicji. Każda zmiana wymaga hipotezy, testu historycznego i analizy false positives.
2. Nie punktujemy braków danych jako neutralnych lub pozytywnych. Pokazujemy pokrycie i obniżamy pewność werdyktu.
3. Sygnały forensic nie są automatycznym oskarżeniem o oszustwo. Wymagają sprawdzenia not do 10-K/20-F.
4. Porównujemy spółki z branżą, ale wymagamy również wzrostu ponad rynek, gdy teza dotyczy zdobywania udziałów.
5. Oddzielamy ocenę produktu / biznesu, wiarygodność księgową, jakość zarządzania, wycenę i momentum.
6. Wynik ma być wyjaśnialny: każdy werdykt wskazuje metrykę, wartość, trend, benchmark, źródło i ograniczenie danych.

## Plan wdrożenia

1. Dodać i testować forensic metrics z istniejących danych SEC.
2. Rozszerzyć XBRL o należności, aktywa kontraktowe, zobowiązania kontraktowe, zapasy, kapitalizowane koszty i goodwill w ujęciu historycznym.
3. Zbudować warstwę danych o produktach / segmentach: wzrost organiczny, wolumen vs cena, koncentracja klientów, retencja, backlog/ARR — zależnie od branży.
4. Dodać kartę Business Quality i Forensic Quality z wykresami 5–10 lat oraz linkami do źródeł.
5. Zmienić ranking na dwa etapy: kwalifikacja jakości → wycena kwalifikowanych spółek. Wycena nie może poprawiać oceny jakości.
6. Przeprowadzić audyt na znanych przypadkach wysokiej jakości i znanych pułapkach księgowych, potem test out-of-sample.

## Literatura i badania

- Howard Schilit, *Financial Shenanigans* — typowe techniki upiększania wyników.
- Thornton O'Glove, *Quality of Earnings* — krytyczne czytanie sprawozdań.
- Messod Beneish, *The Detection of Earnings Manipulation* oraz Beneish, Lee, Nichols (2013), *Earnings Manipulation and Expected Returns*.
- Dechow, Ge, Schrand (2010), *Understanding Earnings Quality* — przegląd miar jakości zysków.
- Lewellen & Resutek (2019), *Why do accruals predict earnings?* — accruals a trwałość zysków i konkurencja.

Wniosek z badań: accruals są informacyjne, ale muszą być interpretowane w kontekście modelu biznesowego. Wysokie inwestycje wzrostowe mogą naturalnie zwiększać część accruals; sam sygnał nie dowodzi manipulacji.


### Jak czytać raport Forensic Quality

Moduł pokazuje dwie listy, których nie należy mylić:

- **Kontrole (`checks`)** — wskaźniki, które udało się policzyć, także te bez przekroczenia progu ostrzegawczego. Każdy zawiera wartość, status i objaśnienie.
- **Sygnały (`signals`)** — wyłącznie kontrole z poziomem `warning` lub `high`, wymagające ręcznego sprawdzenia.
- **Brakujące (`missing`)** — kontrole, których nie można policzyć z dostępnych danych. Brak nie jest zaliczany jako wynik pozytywny.
- **Nieadekwatne (`not_applicable`)** — kontrole, które nie mają sensu dla danego modelu biznesowego; przykładowo zapasy poniżej 3% przychodów.

Pokrycie (`coverage`) liczymy jako liczbę dostępnych kontroli podzieloną przez liczbę kontroli mających zastosowanie. Status `no_material_red_flags` wymaga pokrycia co najmniej 75%. To oznacza wyłącznie, że dostępne testy nie przekroczyły przyjętych progów — nie oznacza „spółka jest bezpieczna” ani nie zastępuje analizy raportu. Jeżeli pojawi się choć jeden silny sygnał, status `needs_review` ma pierwszeństwo przed oceną kompletności danych, aby ostrzeżenie nie zostało ukryte.


## Business Quality — panel dowodów (implementacja)

Karta spółki generuje osobny raport `m.business_quality` z sześcioma filarami:
1. **Popyt i wzrost** — CAGR przychodów oraz przychodów na rozwodnioną akcję.
2. **Ekonomia biznesu** — marża brutto, trend marży brutto i marża operacyjna.
3. **Gotówka i jakość zysków** — marża FCF, konwersja zysku netto na FCF i powtarzalność dodatniego FCF.
4. **Przewaga konkurencyjna** — FCF ROIC i trend marży jako poszlaki, nigdy automatyczny dowód moat.
5. **Zarządzanie i alokacja kapitału** — rozwodnienie, SBC, skup akcji i dywidendy.
6. **Trwałość i odporność** — długość historii, lata ujemnego FCF i spadki przychodów.

### Zasady interpretacji
- Raport nie tworzy punktacji i nie wpływa na ranking, Momentum ani wycenę.
- Wzrost przychodów nie jest nazywany wzrostem organicznym: wpływ przejęć, FX, cen i wolumenu nie jest jeszcze rozdzielony.
- Wskaźniki marż i FCF pokazują efekty ekonomiczne, ale nie identyfikują same z siebie przyczyn ani przewagi konkurencyjnej.
- Skup i dywidendy są prezentowane jako fakty, nie jako automatycznie pozytywna alokacja kapitału.
- Brak danych pozostaje brakiem danych. Każdy filar pokazuje pokrycie, dowody i nierozstrzygnięte pytania.
- Wykresy historyczne są rysowane tylko dla szeregów, które faktycznie są dostępne w zapisanej historii.

### Ograniczenia obecnej iteracji
- Brak danych segmentowych, wolumenów, cen, churn/retencji, backlog i udziałów rynkowych.
- Brak automatycznej oceny jakości przejęć i zwrotu z reinwestycji.
- Marża brutto w obecnym modelu jest podsumowaniem dostępnej historii; nie udajemy rocznego szeregu tam, gdzie nie jest zapisany.
- Odporność operacyjna w recesji wymaga osobnego szeregu przychodów i marż; historyczna stopa zwrotu z akcji nie jest jej zamiennikiem.


### Dane o przejęciach i wzroście na akcję

- Historia roczna zawiera teraz wydatki gotówkowe na przejęcia (SEC `PaymentsToAcquireBusinesses*`) oraz marżę brutto dla poszczególnych lat.
- Panel pokazuje nakłady na przejęcia jako odsetek przychodów (średnia z ostatnich 3 dostępnych lat). To kontekst dla wzrostu, nie estymacja przychodów przejętych firm.
- Wskaźnik przychodów na rozwodnioną akcję jest liczony bezpośrednio jako przychody / średnia rozwodniona liczba akcji z danego roku. Nie korzystamy z nieistniejącego pola w historii.
- Nadal nie odejmujemy nakładów na przejęcia od przychodów ani nie nazywamy reszty wzrostem organicznym. Do tego potrzebne są ujawnienia o przychodach przejętych podmiotów, zbyciach i wpływie FX w raportach zarządu (MD&A) lub danych segmentowych.
- Wydatki na przejęcia są przepływem gotówki i mogą być ujemne/zmienne; brak tagu SEC oznacza brak danych, a nie automatycznie zero.


### Benchmark branżowy i sektorowy

- Dla porównywalnych wskaźników procentowych i wskaźników konwersji panel pokazuje medianę innych spółek z tej samej branży.
- Jeśli branża ma mniej niż 5 innych spółek z dostępną daną, używana jest mediana sektora (również wymaga minimum 5 innych spółek).
- Spółka nie jest wliczana do własnej mediany. Wartość benchmarku pokazuje liczebność próby.
- Nie porównujemy w ten sposób kwot bezwzględnych (np. wydatków na skup i dywidend), ponieważ wielkość firmy zniekształcałaby taki benchmark.
- Benchmark pochodzi z bieżącego uniwersum analizowanego w danym przebiegu generatora, a nie z pełnej populacji wszystkich spółek w gospodarce. Różnice modeli biznesowych wewnątrz branży nadal wymagają ostrożności.
