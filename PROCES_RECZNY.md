# Ręczny proces wyboru spółek (bez strony i bez aplikacji)

Wszystko robisz sam w przeglądarce, na darmowych serwisach. Informacja, nie porada inwestycyjna.
Podstawa: testy z `research/` (etapy 111, 117, 130, 132): przyszłe zwroty przewiduje **jakość**, wycena nie.

## Krok 1. Screener (Finviz, konto niepotrzebne) — 5 minut raz w miesiącu

Adres (wklej do przeglądarki):

https://finviz.com/screener.ashx?v=161&f=cap_largeover,fa_netmargin_o20,fa_grossmargin_o40,fa_ltdebteq_u0.5,fa_quickratio_o1&o=-netmargin

Co to robi: duże spółki (kapitalizacja > 10 mld $), marża netto > 20 %, marża brutto > 40 %, dług długoterminowy / kapitał < 0,5, quick ratio > 1; sortowanie po marży netto. Widok 161 pokazuje kolumny finansowe (Profit M, Debt/Eq).
Gdyby adres przestał działać: Screener → zakładka Fundamental → ustaw te cztery filtry ręcznie (Net Profit Margin > 20 %, Gross Margin > 40 %, LT Debt/Equity < 0.5, Quick Ratio > 1) + Descriptive → Market Cap: +Large.

Odrzuć ręcznie sektory: Financial, Basic Materials, Energy, Utilities, Real Estate (trudne do przewidzenia; wyłączone w testach).

Z listy zapisz tickery do arkusza (kolumny: ticker, data, decyzja, powód).

## Krok 2. Sprawdzenie 5 parametrów (2 minuty na spółkę)

Źródła: strona spółki na Finviz (finviz.com/quote.ashx?t=TICKER) oraz stockanalysis.com/stocks/TICKER/financials (rachunek zysków i strat, rok do roku).

| # | Parametr | Gdzie | Dobrze |
|---|---|---|---|
| 1 | SG&A ÷ zysk brutto | stockanalysis: wiersz „Selling, General & Admin” podzielony przez „Gross Profit”, ostatni rok | < 30 % (najsilniejszy wskaźnik w testach) |
| 2 | Marża FCF | stockanalysis → Cash Flow: „Free Cash Flow” ÷ „Revenue” | ≥ 10 % i dodatnia w ostatnich 4 latach |
| 3 | Gotówka netto | stockanalysis → Balance Sheet: gotówka − dług | dodatnia, albo dług długoterminowy ≤ 4× zysk netto |
| 4 | Liczba akcji (3 lata) | stockanalysis: „Shares Outstanding” dziś vs 3 lata temu | nie rośnie więcej niż ~2 % (skup mile widziany) |
| 5 | Przychody | stockanalysis: „Revenue Growth” za 5 lat | rosną w większości lat (≥ 3 z 5 lat powyżej 10 %) |

Spółka przechodzi, gdy spełnia 1–3 oraz co najmniej jedno z 4–5.
Dodatkowo odrzuć, gdy: przychody lub zysk spadają drugi rok z rzędu; strata netto; ujemny kapitał własny bez wyraźnego powodu.

## Krok 3. Typ spółki (Lynch) — opcjonalnie, Twoja metoda

Stabilnie rosnąca (zysk 8–15 % rocznie), szybko rosnąca (> 20 %), wychodząca z kłopotów. Cykliczne pomiń.
Cena: PEG (P/E ÷ wzrost zysku %) 1–2 jako orientacja; PEG nie jest warunkiem wejścia (nie przewiduje zwrotów w testach).

## Krok 4. Kupno

- Pierwszy zakup, gdy spółka przechodzi krok 2 (nie czekaj na „tanią” cenę — czekanie nie poprawiało wyników).
- Max 10 % konta na spółkę; docelowo 6–10 spółek.
- Dokupowanie: Twoja reguła (raz w miesiącu, ruch ceny ±7 %, po 10 % z celu).

## Krok 5. Sprzedaż / przegląd (co kwartał, po publikacji wyników)

Sprawdź ponownie parametry 1–3. Sprzedaż rozważ, gdy:
- spółka przestaje przechodzić filtr (marża FCF ujemna, SG&A > 30 %, rośnie dług, rozwodnienie akcji),
- przychody lub zysk spadają dwa lata z rzędu.

Nie sprzedawaj z powodu samej ceny lub wyceny — takie sygnały nie miały potwierdzenia w testach.

## Czego proces NIE jest

Nie był testowany jako całość; poszczególne elementy mają testy (jakość działa, wycena i timing nie). Finviz nie ma filtra na SG&A, marżę FCF ani liczbę akcji — dlatego krok 2 jest ręczny.

## Narzędzie offline: `docs/raport.html`

Jeden statyczny plik HTML (bez serwera, bez bibliotek). Zapisz go na dysk i otwórz w przeglądarce. Wczytujesz plik „companyfacts” z SEC (adres pokazuje strona po wpisaniu numeru CIK), a strona sama liczy pięć parametrów z kroku 2, daje werdykt „przechodzi / nie przechodzi” i prostą wycenę DCF (+ P/E, FCF yield, PEG). Działa dla spółek raportujących w us-gaap (większość amerykańskich); zagraniczne (20-F / IFRS) sprawdź ręcznie.
