# Plan: satelita momentum + sentyment z AI, potem UI

Spisane 7 grudnia 2026 na podstawie wiadomości użytkownika. To ostatni etap rozbudowy metody. Kolejność: etapy 1–7 (satelita), potem etap 8 (UI).

## Cel (słowami użytkownika, streszczenie)

- **Rdzeń portfela:** spółki na lata według metody z książki, stabilny zarobek na dobrych firmach. To cel główny i on się nie zmienia.
- **Satelita:** 1–3 spółki wzrostowe z dużym popytem (przykład: Moderna i szczepionka na czerniaka), żeby podbić zwrot kosztem trochę większego ryzyka.
- **Ulepszenie momentum:** listy top 10 po zwrocie z 6 miesięcy już są. Brakuje dokładnego i rzetelnego „dlaczego to rośnie”.
- **Katalizator:** musi istnieć konkretne zdarzenie, jak w Modernie pozytywne próby kliniczne. AI ma go znaleźć i ocenić, czy ruch ma jeszcze potencjał.
- **Najważniejsze ryzyko:** nie wejść na końcu wzrostu.
- **Założenie użytkownika:** sentyment trzyma się ok. 1–2 lat, dłużej, jeśli dołączą fundamenty.

## Uwagi i zastrzeżenia (Claude)

1. **Ile trwa sentyment.**
   - Badania nad momentum (Jegadeesh i Titman i późniejsze) pokazują, że trend zwykle trwa **3–12 miesięcy**.
   - Po 1–2 latach przeważa **odwrócenie**, czyli spadki zwycięzców.
   - Dłużej trwa tylko wtedy, gdy wyniki rzeczywiście doganiają kurs. Twoja intuicja „dłużej, jeśli dołączą fundamenty” jest więc trafna.
   - Jako domyślny horyzont satelity proponuję **do 12 miesięcy**. Przedłużenie tylko wtedy, gdy fundamenty dołączają, a to da się zmierzyć (etap 2).
2. **Spółki z katalizatorem binarnym** (biotech, decyzja FDA, wyniki badania) często zachowują się według schematu „kupuj plotki, sprzedawaj fakty”.
   - Kurs rośnie przed zdarzeniem i spada po nim, nawet przy dobrym wyniku.
   - Po dużym wzroście biotechy często **emitują akcje**, co obniża kurs.
   - Oba sygnały trzeba sprawdzać jawnie.
3. **Nasze testy** (etapy 119–120) nie potwierdziły przewagi z samego rosnącego kursu wewnątrz dobrych spółek. Dlatego satelita:
   - jest mały;
   - ma z góry ustalone wyjście;
   - jest mierzony osobno.
4. **Sygnałów AI nie da się przetestować na historii.** Model zna przyszłość tamtych lat ze swoich danych treningowych.
   - Jedyny uczciwy test to **dziennik prowadzony od dziś** (etap 6): każda ocena AI zapisana z datą i ceną, wynik sprawdzony po 3, 6 i 12 miesiącach.
   - Po roku będzie wiadomo, czy to działa.
5. **Tylko potwierdzone dane** (użytkownik: „jeżeli każesz bazować tylko na raportach i artykułach, tak zrobi; aplikacja ma brać tylko potwierdzone dane”).
   - Prompt: wyłącznie raporty spółki, komunikaty, rejestry i artykuły; każdy fakt z linkiem i datą; czego nie da się potwierdzić, model pisze „brak źródła”.
   - Aplikacja: fakt bez linku jest pokazany jako „niepotwierdzone” i NIE wchodzi do oceny.
   - W prompcie dzisiejsza data; model z wyszukiwaniem w sieci (użytkownik ma płatny ChatGPT: Deep Research do pierwszej analizy top 10, zwykłe wyszukiwanie do aktualizacji tygodniowych).
6. **Twarde dane liczymy sami I prosimy o nie AI** (użytkownik: „można poprosić o wyciągnięcie podstawowych informacji, nawet prostą SMA10, albo test, czy liczba akcji rośnie, czy spada wraz z rosnącą kapitalizacją — jeżeli nie, mamy wygasanie trendu”).
   - Liczymy sami z naszych danych (notowania tygodniowe, liczba akcji) i prosimy AI o te same liczby: porównanie wychwytuje błędy obu stron; spółki spoza naszych danych mają liczby tylko z AI (z oznaczeniem).
   - Test „kapitalizacja rośnie dzięki cenie, a nie nowym akcjom”: zmiana kapitalizacji = zmiana ceny + zmiana liczby akcji; rosnąca liczba akcji (emisja) przy rosnącej kapitalizacji = sygnał wygasania.

## Etapy satelity

### Etap 1. Podział ról

- **Decyzje należą do użytkownika:** ile spółek, które, ile kupić i kiedy sprzedać. Aplikacja NIE proponuje liczby pozycji, wielkości ani poziomów wyjścia.
- Aplikacja daje: listy momentum, twarde dane, analizę AI z potwierdzonymi źródłami, ocenę potencjału i cotygodniowy przegląd tezy (etap 7).
- Zrobione: pole `pozycja_spekulacyjna` zastąpione przez `obserwuj` (obserwuj / nie + uzasadnienie).

### Etap 2. Twarde dane ruchu (Python + JS, bez AI)

**Zrobione (grudzień 2026):** `metoda.ruch` = `SILNIK.ruch`, karta (krok „Kurs”), kolumna „Ruch” w top 10, opcja „bez późnej fazy”.
Uwaga z danych: top 10 USA po 6 miesiącach to prawie zawsze faza późna (≥ +150 % w 6 m); lista bez późnej fazy pokazuje ruchy na wcześniejszym etapie.
Sprzedaży insiderów i zdarzeń 8-K nie ma już w kartach (usunięte przy przepisaniu aplikacji) — do dodania jako nowe źródło danych albo do pytania AI w etapie 3.

Dla listy top 10 po 6 miesiącach (USA i GPW osobno) liczymy z notowań tygodniowych i sprawozdań, które już mamy.

- **Zwroty:** 1, 3, 6 i 12 miesięcy oraz to, czy ruch **przyspiesza** (zwrot z 3 m większy niż połowa zwrotu z 6 m).
- **Przegrzanie:**
  - odległość od średniej 40-tygodniowej;
  - wzrost od dołka z 12 miesięcy;
  - zmienność teraz wobec jej mediany (już liczymy);
  - odległość od szczytu 52 tygodni.
- **Fundamenty dołączają:**
  - przyspieszenie przychodów kwartał do kwartału r/r;
  - EBIT przechodzi ze straty w zysk;
  - marża rośnie.
  - Dane mamy w `hist.q`.
- **Sygnały końca:**
  - emisja akcji (liczba akcji r/r);
  - sprzedaż przez insiderów (USA, już pobieramy);
  - zdarzenia 8-K poziomu 2.
- **Trend:** cena nad SMA10 (10 tygodni) i nachylenie SMA10.
- **Kapitalizacja vs liczba akcji:** czy wzrost kapitalizacji to cena, czy nowe akcje.
- **Faza ruchu** (nasze progi, do kalibracji w dzienniku):
  - wczesna: ruch < +60 % od dołka, przyspiesza;
  - środkowa;
  - późna: > +200 % od dołka, daleko nad średnią, zmienność ponad 1,5× mediany, emisja albo sprzedaż insiderów.
- Wynik trafia do `k.metoda.kurs` / nowego pola i do tabeli top 10.

### Etap 3. Prompt „katalizator” dla całej listy top 10

**Zrobione (grudzień 2026):** `AI.promptLista` + `AI.rozdzielListe` (pod każdą tabelą top 10: „Jeden prompt dla całej listy”), nowe pola także w prompcie dla jednej spółki, katalizator bez linku = niepotwierdzony, liczby AI obok naszych.

Jeden prompt na 10 spółek naraz, żeby model porównywał je między sobą, plus wariant na jedną spółkę. Prompt zawiera dzisiejszą datę i nasze twarde dane z etapu 2. Pola JSON:

- **`katalizator`:** co, kiedy, typ (jednorazowy / binarny / trwała zmiana biznesu), **link do źródła pierwotnego**, czy potwierdzony.
- **`czy_w_cenie`:** jak bardzo rynek już to wycenił (porównanie z celami analityków i potencjałem przychodów).
- **`fundamenty_dolaczaja`:** czy wyniki już to pokazują albo kiedy mogą pokazać.
- **`kalendarz`:** następne zdarzenia z datami (wyniki, odczyty badań, decyzje regulatorów), z oznaczeniem, które są binarne.
- **`ryzyka_konca`:**
  - emisja;
  - sprzedaż insiderów;
  - „sprzedaj fakty”;
  - konkurencja;
  - euforia w mediach.
- **`scenariusze`:** byczy / bazowy / niedźwiedzi z prawdopodobieństwem i ceną.
- **`faza_wg_ai`:** wczesna / środkowa / późna, z uzasadnieniem.
- **`potencjal`:** 1–5 i ranking 10 spółek.
- **`liczby`:** SMA10, liczba akcji teraz i rok temu, kapitalizacja — do porównania z naszymi (etap 2).
- Każdy fakt: `zrodlo` (link) i `data`; bez linku = niepotwierdzone, poza oceną.

Istniejące pola (`powody_wzrostu`, `cel_rynku`, `kiedy_sprawdzic`, `sentyment`, `pozycja_spekulacyjna`) wchodzą do tego promptu. Nie dublujemy ich.

### Etap 3b. Zadanie zbiorcze przez plik ✅ (grudzień 2026)

Zaznaczone spółki (skaner: „AI”, Analiza: kolumna „AI”, „Zaznacz całą listę” przy top 10) → jeden plik zadania JSON. Model układa plan, robi paczki po
5 (sam kurs) albo 3 (z analizą miękką), po każdej czeka na „dalej” i na końcu oddaje plik wyników. Aplikacja rozdziela wyniki na spółki. Analiza
rozwija się w wierszu listy, a nie w panelu na dole. Tło: relacje między spółkami (dostawca / klient / konkurent), wspólne tematy rynkowe z fazą
(rośnie / szczyt / słabnie), nastroje w sektorach i koncentracja (kilka spółek = jedna teza) — w Analizie i na karcie spółki. Pierwsza prawdziwa odpowiedź (GPT-6, szybki model): format i plik OK, ale bez tła, ranking bez uzasadnień, puste cele
analityków / liczba akcji / SMA10 / ceny scenariuszy, przepisane pola wejściowe. Poprawki: w zadaniu „wymagania” (skąd brać każdą liczbę, jedno nazwane
źródło lepsze niż null), obowiązkowe „porownanie” (najlepsze z uzasadnieniem, najsłabsze, co na co wpływa, wspólne ryzyka) i ranking z uzasadnieniem;
prompt „dopytaj o braki” do tego samego czatu (uzupełnienie łączy się z poprzednią odpowiedzią); w Analizie „Podsumowanie analizy zbiorczej” z naszą
macierzą korelacji tygodniowych zmian kursu (52 tygodnie).

### ⏸ Grudzień 2026: warstwa AI zamrożona

Użytkownik: „nie za dużo? … nie chcę tracić czasu ani tokenów”. Nie dobudowujemy nic do AI (etapy 4–5 i dalsze czekają), dopóki dziennik w Analizie
(„Dziennik: czy AI trafia?”, zapis automatyczny) nie pokaże, że spółki chwalone przez AI wypadają lepiej niż ganione — ≥ 20 prognoz w grupie, starszych
niż 6–12 miesięcy. Codziennie: analiza miękka na karcie (krok 5) tylko dla krótkiej listy i portfela, raz na kwartał. Zadanie zbiorcze wstrzymane.

### ✅ Grudzień 2026: Przegląd zamiast zadania zbiorczego

Użytkownik: „max 30 min – 1 h raz w miesiącu lub na kwartał … AI ma pomóc, zasugerować, decyzje są moje”. Zrobione (Analiza, sekcja „Przegląd: co sprawdzić
najpierw”): kolejka z twardych danych (portfel z sygnałem, zmiany od ostatniej decyzji, nowe raporty, kandydaci z krótkiej listy, reszta „bez zmian”), krótki
prompt „co się zmieniło po raporcie” paczkami po 3, pełna analiza miękka paczkami po 2 raz w roku, „argumenty przeciw” na żądanie, sugestia metody i AI obok
siebie, Twoja decyzja z notatką i stanem danych, podsumowanie decyzji. Dziennik porównuje też sugestie AI z Twoimi decyzjami. Zamrożenie nadal obowiązuje
dla nowych pól analizy miękkiej.

### Etap 4. Ocena łączna „czy jeszcze wchodzić”

Proste, jawne reguły zamiast czarnej skrzynki:

- brak katalizatora potwierdzonego źródłem pierwotnym → **odpada**;
- faza późna według twardych danych → **nie wchodzić** (najwyżej obserwować);
- zdarzenie binarne za mniej niż 30 dni → **czekać na wynik**;
- emisja akcji albo sprzedaż insiderów w ostatnich 3 miesiącach → **ostrzeżenie**;
- fundamenty dołączają → **plus**, dłuższy horyzont dozwolony.

Wynik: **kandydat / obserwuj / nie** oraz krótkie „dlaczego”. Kilka modeli: głosowanie jak w analizie miękkiej. Nigdy nie zmienia werdyktu metody z książki.

### Etap 5. Osobna strona „Satelita”

(Ocena z etapu 4 nie zawiera wielkości pozycji ani wyjścia.)

Wydzielona z zakładki Analiza.

- Top 10 USA i GPW.
- Twarde dane i faza.
- Prompt dla całej listy.
- Wkładanie odpowiedzi kilku modeli.
- Ranking i ocena łączna.
- Karta „dlaczego rośnie” (istniejące `AI.kursKarty`).
- Kalendarz zdarzeń ze wszystkich 10 spółek na jednej osi czasu.

### Etap 6. Dziennik i pomiar (forward test)

- Każda ocena AI i każda decyzja zapisana: data, cena, faza, ocena, pewność.
- Po 3, 6 i 12 miesiącach strona sama liczy wynik wobec SPY / WIG:
  - dla ocen „kandydat” i „nie” osobno;
  - osobno dla tego, co faktycznie kupiłeś.
- Eksport i import JSON, bo localStorage łatwo stracić.
- Po 12 miesiącach decyzja: zostaje, zmieniamy progi albo rezygnujemy.

### Etap 7. Cotygodniowy przegląd tezy

Użytkownik: „sam będę sprawdzał po newsach za pomocą AI … co tydzień lekki update w aplikacji, czy teza nam się nie rozmywa”.

- Spółka oznaczona jako satelita (w portfelu albo na liście obserwowanych) ma zapisaną tezę: katalizator i czego oczekujemy.
- Krótki prompt tygodniowy: newsy z ostatnich 7 dni (tylko ze źródłami), czy katalizator i fundamenty nadal działają, nowe zdarzenia w kalendarzu, liczby z etapu 2 (SMA10, liczba akcji).
- Odpowiedź: teza **trzyma się / słabnie / złamana** z uzasadnieniem; zapis w historii, na stronie oś czasu statusów tydzień po tygodniu.
- Przypomnienie, gdy minęło 7 dni od ostatniego przeglądu. Decyzję o wyjściu podejmuje użytkownik.
- Jeśli spółka zacznie spełniać metodę z książki, informacja „spełnia metodę — kandydat do rdzenia”.

## Etap 8. UI (po satelicie)

Najpierw makieta do akceptacji, potem kod.

1. **Nazwa.** „Fundamenta” Ci się nie podoba. Propozycje:
   - **Rdzeń i Satelita** (opisuje strategię);
   - **Sito** (skaner przesiewa spółki);
   - **Kotwica** (spółki na lata);
   - **Kompas Inwestora**;
   - **Stabilny Wzrost**.
   - Wybierasz Ty albo podajesz własną.
2. **Wykresy:**
   - większe i bez drobnych napisów;
   - wartość pod kursorem na całej szerokości (linia pionowa);
   - przełącznik zakresu 1 / 3 / 5 lat i skali log;
   - legenda zawsze widoczna;
   - zdarzenia (wyniki, katalizatory, 8-K) jako znaczniki na wykresie kursu;
   - mniej linii siatki;
   - podpisy osi w jednostkach (mln / mld).
3. **Karta spółki:**
   - na górze jedno zdanie „co z tym zrobić” (werdykt, wycena, sygnały, analiza miękka);
   - mapa kroków przyklejona przy przewijaniu;
   - kroki zwijane.
4. **Skaner:**
   - mniej kolumn domyślnie;
   - wybór kolumn;
   - legenda znaczków (⚠ ⏳ 🏰 💰 …) w jednym miejscu;
   - zapamiętane filtry.
5. **Spójność:**
   - jedna paleta i jeden zestaw odznak;
   - jednolite przyciski;
   - jasne puste stany („jeszcze nie pytano AI — zrób to tak: …”).
6. **Telefon:** sprawdzenie każdej strony przy 390 px.
