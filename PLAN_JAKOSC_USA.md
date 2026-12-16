# Plan: USA = ocena jakości spółki (twarda) + teza (miękka, AI)

**Stan: wdrożone (grudzień 2026)** — wariant łagodniejszy: wzrost przychodów na akcję ≥ 10 %/rok.

Cel użytkownika: spółki jakościowe z mocnym motywem do dalszego wzrostu; zwrot najwcześniej po roku, podwojenie w 3–5 lat.
Kurs i momentum to tylko dodatek. GPW zostaje przy metodzie z książki — **bez zmian**.

## 1. Co literatura uznaje za jakość (podstawa reguł)

| Filar | Co mierzy | Źródła (powtarzalne w wielu rynkach / okresach) |
|---|---|---|
| Rentowność | zysk brutto ÷ aktywa, zysk operacyjny w gotówce ÷ aktywa, ROIC / ROCE, marże | Novy-Marx 2013; Ball, Gerakos, Linnainmaa, Nikolaev 2016 (gotówkowa rentowność operacyjna, do 10 lat naprzód); Fama-French 2015/2017 (RMW, także poza USA); Asness-Frazzini-Pedersen „Quality Minus Junk” (24 kraje) |
| Trwałość przewagi | ROIC ponad koszt kapitału przez wiele lat, stabilna marża brutto | Mauboussin „Measuring the Moat” (czas przewagi); Morningstar: przewaga = zyski ekonomiczne ≥ 10 / 20 lat; Fundsmith (wysoki zwrot w gotówce przez cały cykl) |
| Wzrost | 5-letni wzrost zysków / rentowności, reinwestycja przy wysokim ROIC | QMJ (wzrost), Mohanram 2005 G-score (spółki wzrostowe), Fundsmith (wzrost z reinwestycji) |
| Jakość zysków | gotówka vs zysk (accruals), sygnały manipulacji | Sloan 1996; Piotroski 2000; Beneish 1999 (M-score); Ball i in. 2016 |
| Bezpieczeństwo | niski dług, stabilny zysk, ryzyko bankructwa | QMJ (safety: dźwignia, zmienność ROE, Ohlson / Altman); Piotroski |
| Alokacja kapitału | emisja / skup akcji, przejęcia, wypłaty z FCF | Pontiff-Woodgate 2008, McLean i in. 2009 (41 krajów); QMJ (net payout) |

Czego literatura NIE uznaje za jakość: trend kursu, sama dywidenda, sektor „gorący” — to wychodzi z werdyktu USA.
Wycena nie jest jakością (QMJ: jakość jest wyceniana przez rynek, ale nie w pełni; Buffett = jakość po rozsądnej cenie) — pokazujemy osobno.

## 2. Model oceny jakości USA (twarde liczby)

Każdy wskaźnik → percentyl w uniwersum USA (jak QMJ: rangi, nie stałe progi) → średnia w filarze → średnia filarów = **Jakość 0–100**.
Progi percentyli przelicza `metoda.przelicz` co tydzień i zapisuje w `lista.json` (`progi_jakosci`), JS (`SILNIK`) używa tych samych —
karty z AI też dostają ocenę. Czerwone flagi niezależnie od wyniku (patrz F).

**A. Rentowność (dziś)**
1. Zysk brutto ÷ aktywa (Novy-Marx) — mamy
2. Gotówkowa rentowność operacyjna ÷ aktywa (Ball i in.: zysk operacyjny bez memoriałowych zmian kapitału obrotowego; u nas przybliżenie (CFO + odsetki) ÷ aktywa) — mamy
3. ROIC = NOPAT ÷ (kapitał + dług − gotówka) — mamy dane, liczony na karcie, przenieść do silnika
4. Marża operacyjna i marża FCF (5 lat) — mamy

**B. Trwałość przewagi (moat w liczbach)**
5. Lata z ROIC > 8 % (koszt kapitału) z ostatnich 10 — Mauboussin / Morningstar — mamy 10–12 lat
6. Stabilność marży brutto (odchylenie z 10 lat; siła cenowa) — mamy
7. Stabilność marży operacyjnej / ROA (QMJ) — mamy
8. Przyrostowy ROIC = ΔNOPAT ÷ Δ kapitału zainwestowanego (5 lat) — mamy

**C. Wzrost**
9. Przychody na akcję CAGR 5 i 10 lat — mamy
10. EBIT / FCF na akcję CAGR 5 lat — mamy
11. Regularność (ile lat wzrostu z 10) — mamy
12. Wzrost organiczny: udział przejęć w przyroście przychodów — mamy (przejęcia)
13. Reinwestycja: wskaźnik reinwestycji × ROIC = tempo wzrostu możliwe bez kapitału z zewnątrz — mamy
14. Intensywność R&D (Mohanram) — **nowe dane** (ResearchAndDevelopmentExpense)
15. Przychody przyszłe: wzrost przychodów odroczonych i RPO (kontrakty, subskrypcje) — **nowe dane**

**D. Jakość zysków**
16. Accruals: (zysk − CFO) ÷ aktywa (Sloan) — mamy
17. CFO ÷ zysk netto 5 lat — mamy
18. Beneish M-score > −1,78 = czerwona flaga — **nowe dane** (PP&E, SG&A — SG&A pobieramy, nie zapisujemy)
19. SBC ÷ przychody (koszt ukryty w FCF) — mamy
20. Należności vs przychody, zapasy vs przychody — mamy

**E. Bezpieczeństwo**
21. Dług netto ÷ EBITDA, pokrycie odsetek, dług ÷ aktywa — mamy
22. Ohlson (mamy) + Altman Z — **nowe dane** (zyski zatrzymane)
23. Zmienność ROA / ROE 5–10 lat (QMJ) — mamy
24. Udział goodwill i wartości niematerialnych w aktywach — **nowe dane**

**F. Alokacja kapitału**
25. Zmiana liczby akcji 5 lat (Pontiff-Woodgate) — mamy
26. Skup i dywidendy z FCF, nie z długu — mamy
27. Capex ÷ amortyzacja (inwestuje na wzrost czy utrzymanie) — mamy

**Czerwone flagi (blokują „jakościowa” bez względu na wynik):** ujemny FCF 3 z 5 lat, Beneish > −1,78, Ohlson ≥ 50 %, akcji +5 %/rok,
strata operacyjna w ostatnim roku, dług netto ÷ EBITDA > 4.

**Spółki finansowe:** osobny, krótszy model — ROE, ROA, kapitał ÷ aktywa, stabilność zysku, emisja, wzrost zysku na akcję
(marże brutto, ROIC, dług nie mają sensu).

## 3. Analiza miękka (AI) — teza

Jeden prompt USA, pytania pod jakość (zamiast obecnych 14):
1. **Teza w 3 zdaniach**: dlaczego ta spółka będzie zarabiać więcej za 5 lat.
2. **Źródła przewagi** (Morningstar): marka / patenty / licencje, koszty zmiany dostawcy, efekt sieci, przewaga kosztowa, efektywna skala — każde z dowodem i oceną siły.
3. **Pozycja vs konkurenci**: udział w rynku, kto wygrywa i dlaczego (np. AMD vs Intel), trend udziału.
4. **Produkt**: czy wygrywa (wskaźniki klientów, retencja, ceny), co nowego w ofercie.
5. **Rynek i pole do wzrostu**: wielkość, tempo, nasz udział, sufit.
6. **Zarząd i alokacja kapitału**: dowożenie zapowiedzi, przejęcia, skup, właściciele w zarządzie.
7. **Przychody powtarzalne / kontraktowe**.
8. **Czy wzrost kursu to FOMO / moda sektorowa**: co z ceny tłumaczą wyniki, a co narracja.
9. **Co złamie tezę** (konkretne, mierzalne zdarzenia) i kiedy to sprawdzić.
10. Ryzyka trwałe / przejściowe (jak teraz).

Zasady jak dziś: AI odpowiada JSON-em, nic nie liczy się bez Twojego ✓, kilka modeli = głosowanie, analiza starzeje się co kwartał.

## 4. Werdykt, lista i ranking USA

- **Jakościowa** = Jakość ≥ 70 (≈ górne 30 %) + brak czerwonych flag + wzrost przychodów na akcję ≥ 10 %/rok.
- **Obserwuj** = Jakość ≥ 50 bez czerwonych flag. Reszta — **Odrzuć**.
- **Krótka lista** = jakościowa + wyniki dowożone (ostatnie kwartały) + wycena nie „kosmiczna”.
- **Potwierdzona** = krótka lista + Twoja teza (✓ w analizie miękkiej).
- **Ranking** = Jakość (0–100) + ocena miękka; wycena tylko przy remisie. Kurs nigdzie.

## 5. Karta spółki USA — nowy układ (GPW bez zmian)

Panel: werdykt jakości, Jakość 0–100, 6 pasków filarów, czerwone flagi, status tezy.
1. Rentowność — wykres ROIC / ROCE vs koszt kapitału (10 lat), marże.
2. Trwałość przewagi — lata ROIC > koszt kapitału, stabilność marży brutto.
3. Wzrost — przychody / EBIT / FCF na akcję, organiczny vs przejęcia, R&D, przychody odroczone.
4. Jakość zysków — accruals, CFO vs zysk, Beneish, SBC.
5. Bezpieczeństwo — dług, Ohlson, Altman.
6. Alokacja kapitału — akcje, skup / dywidendy z FCF, capex vs amortyzacja.
7. Teza (AI + Twoje ✓).
8. Wycena (informacyjnie: C/Z do wzrostu, P/S do mediany, FCF yield) i sygnały sprzedaży.
9. Kurs (dodatek, zwinięty).
Kroki z książki (skaner 4 warunki, historia, kurs) znikają z karty USA.

## 6. Skaner USA

Kolumny: Jakość, 6 mini-pasków filarów, ROIC, wzrost przychodów na akcję, flagi, teza, wycena. Kafelki: Wszystkie → Jakość ≥ 70 → bez flag →
jakościowa (+ wzrost) → krótka lista → potwierdzona. Filtry: sektor, filar (np. tylko z wysoką trwałością), Smith.

## 7. Etapy wdrożenia

1. **Dane** (`fundamenty.TAGI`, `ocena.metryki`, `hist.y` / `hist.fin`): R&D, SG&A (zapisać), PP&E netto, goodwill, wartości niematerialne,
   zyski zatrzymane, przychody odroczone, RPO, reklama, D&A w `hist.y`. Podbić wersję cache SEC. Wymaga uruchomienia „Dane spółek”.
2. **Silnik**: `metoda.jakosc` v2 (27 wskaźników, percentyle, flagi, model dla finansów) = `SILNIK.jakosc`; `progi_jakosci` w `lista.json`; testy.
3. **Werdykt / krótka lista / ranking USA** (py + js), przeliczenie danych.
4. **Karta USA** — nowy układ sekcji 1–9 (osobna gałąź renderu dla USA).
5. **Prompt AI USA** — pytania z sekcji 3, nowe pola JSON, kafelki decyzji.
6. **Skaner USA** — kolumny, kafelki, filtry.
7. Czyszczenie (stare kroki USA, teksty), CLAUDE.md, PR.

Etapy 2–6 da się zrobić od razu na danych, które mamy (wskaźniki „nowe dane” dostaną status „brak” do czasu pierwszego pobrania).

## 8. Decyzje do podjęcia

1. Percentyle w uniwersum (jak QMJ, zalecane) czy stałe progi?
2. Równe wagi filarów (QMJ, zalecane) czy większa waga rentowności i trwałości?
3. Kroki z książki na karcie USA: usunąć (zalecane) czy zostawić zwinięte „informacyjnie”?
4. Spółki finansowe: osobny model (zalecane) czy wyłączyć z USA?
5. Czy próg wzrostu w werdykcie ma wynikać z celu (≥ 15 %/rok = podwojenie w 5 lat) czy być łagodniejszy (≥ 10 %)?
