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
5. **AI zmyśla daty i newsy.**
   - Katalizator liczy się tylko z linkiem do źródła pierwotnego: komunikat spółki, 8-K / ESPI, clinicaltrials.gov, FDA / EMA.
   - Używać modeli z wyszukiwaniem w sieci i podawać w prompcie dzisiejszą datę.
6. **Twarde dane przed AI.** To, czy ruch jest przegrzany, liczymy sami z notowań. AI odpowiada tylko na pytanie „dlaczego” i „co dalej”.

## Etapy satelity

### Etap 1. Zasady satelity (do Twojej decyzji, przed kodem)

| Parametr | Propozycja | Decyzja |
|---|---|---|
| Liczba pozycji | maks. 3 | ? |
| Wielkość jednej pozycji | 2–4 % portfela | ? |
| Cały satelita | maks. 10 % portfela | ? |
| Stop strata | −20 % od wejścia albo zdarzenie, które unieważnia katalizator | ? |
| Realizacja zysku | połowa przy +50 %, reszta na stopie kroczącym −20 % od szczytu | ? |
| Stop czasowy | 12 miesięcy; dłużej tylko, gdy fundamenty dołączają (etap 2) | ? |
| Wejście przed zdarzeniem binarnym | nie później niż 30 dni przed datą odczytu (albo wcale) | ? |

### Etap 2. Twarde dane ruchu (Python + JS, bez AI)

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
- **Faza ruchu** (nasze progi, do kalibracji w dzienniku):
  - wczesna: ruch < +60 % od dołka, przyspiesza;
  - środkowa;
  - późna: > +200 % od dołka, daleko nad średnią, zmienność ponad 1,5× mediany, emisja albo sprzedaż insiderów.
- Wynik trafia do `k.metoda.kurs` / nowego pola i do tabeli top 10.

### Etap 3. Prompt „katalizator” dla całej listy top 10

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

Istniejące pola (`powody_wzrostu`, `cel_rynku`, `kiedy_sprawdzic`, `sentyment`, `pozycja_spekulacyjna`) wchodzą do tego promptu. Nie dublujemy ich.

### Etap 4. Ocena łączna „czy jeszcze wchodzić”

Proste, jawne reguły zamiast czarnej skrzynki:

- brak katalizatora potwierdzonego źródłem pierwotnym → **odpada**;
- faza późna według twardych danych → **nie wchodzić** (najwyżej obserwować);
- zdarzenie binarne za mniej niż 30 dni → **czekać na wynik**;
- emisja akcji albo sprzedaż insiderów w ostatnich 3 miesiącach → **ostrzeżenie**;
- fundamenty dołączają → **plus**, dłuższy horyzont dozwolony.

Wynik: **kandydat / obserwuj / nie** oraz krótkie „dlaczego”. Kilka modeli: głosowanie jak w analizie miękkiej. Nigdy nie zmienia werdyktu metody z książki.

### Etap 5. Osobna strona „Satelita”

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

### Etap 7. Prowadzenie pozycji satelity

W portfelu pozycja oznaczona jako satelita. Strona pokazuje:

- stop stratę;
- stop kroczący;
- stop czasowy;
- najbliższe zdarzenie z kalendarza;
- przypomnienie o ponownym zapytaniu AI po każdych wynikach kwartalnych.

Jeśli spółka zacznie spełniać metodę z książki, pojawia się propozycja przeniesienia jej do rdzenia.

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
