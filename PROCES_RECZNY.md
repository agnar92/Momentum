# Ręczny proces wyboru spółek (bez strony i bez aplikacji)

Wszystko robisz sam w przeglądarce, na darmowych serwisach. Informacja, nie porada inwestycyjna.
Podstawa: testy z `research/` (etapy 111, 117, 130, 132): przyszłe zwroty przewiduje **jakość**, wycena nie.

## Krok 1. Screener (Finviz, konto niepotrzebne) — 5 minut raz w miesiącu

**Rygorystyczny filtr (ok. 15–20 spółek)** — wklej adres do przeglądarki:

https://finviz.com/screener.ashx?v=161&f=cap_largeover,fa_netmargin_o25,fa_grossmargin_o60,fa_opermargin_o30,fa_debteq_u0.5&o=-netmargin

Co robi: kapitalizacja > 10 mld $, marża netto > 25 %, marża brutto > 60 %, marża operacyjna > 30 %, dług / kapitał < 0,5; sortowanie po marży netto. Widok 161 pokazuje marże i Debt/Eq.
Na danych z 28.11.2026 (nasza lista 500) filtr zostawia 18 spółek (MSFT, NVDA, GOOG, GOOGL, TSM, META, MU, PLTR, ANET, ADI, ISRG, VRTX, REGN, FTNT, NTES, RMD, UTHR, EXEL); 11 z nich spełnia wszystkie 3 klucze Buffetta (marża netto, dług, SG&A), reszta wymaga sprawdzenia SG&A w kroku 2.

Luźniejszy wariant (ok. 40 spółek): zmień `fa_netmargin_o25,fa_grossmargin_o60,fa_opermargin_o30` na `fa_netmargin_o20,fa_grossmargin_o50`.
Ściślejszy (ok. 12 spółek): `fa_netmargin_o25,fa_grossmargin_o65,fa_opermargin_o30`.
Gdyby adres przestał działać: Screener → zakładka Fundamental → ustaw te filtry ręcznie (Net Profit Margin, Gross Margin, Operating Margin, Debt/Equity) + Descriptive → Market Cap: +Large.

Odrzuć ręcznie sektory: Financial, Basic Materials, Energy, Utilities, Real Estate (filtr marży brutto usuwa większość, ale nie wszystkie). Uwaga na spółki cykliczne (pamięci i półprzewodniki: MU, WDC, LRCX) — chwilowo wysokie marże w szczycie cyklu; sprawdź, czy marże były wysokie także 3–5 lat temu.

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

## Część dywidendowa (stabilna) — screener Finviz i ręczna kontrola

Wynik testu (etap 137b, 2012–26): 10 wzrostowych (🏰, najwyższy wynik jakości) + 10 stabilnych (dywidenda rośnie 5 lat z rzędu, najwyższa stopa), po 5 %: 16,6 % rocznie, obsunięcie −18,9 %, najgorszy rok −6,2 %, stopa dywidendy ok. 3 % (SPY 14,2 %, −23,9 %, −18,2 %).

**Krok 1. Finviz** (wklej adres):

https://finviz.com/screener.ashx?v=161&f=cap_largeover,fa_div_o3,fa_payoutratio_u75&o=-dividendyield

Duże spółki (> 10 mld $), stopa dywidendy > 3 %, wypłata < 75 % zysku; sortowanie od najwyższej stopy; widok 161 pokazuje kolumnę Dividend i Payout Ratio. Luźniej: zmień `fa_div_o3` na `fa_div_o2` (> 2 %). Gdyby adres nie działał: Screener → Fundamental → Dividend Yield, Payout Ratio; Descriptive → Market Cap: +Large.
Na naszych danych z 28.11.2026 (top 500 bez banków, naftowych, energetyki, REIT-ów): stopa ≥ 3 % ma 67 spółek, ≥ 2 % 127 spółek; z dodatkowym warunkiem „dywidenda rośnie 5 lat z rzędu” zostaje 21 (≥ 3 %) lub 55 (≥ 2 %).

**Krok 2. Ręcznie: czy dywidenda rosła w każdym z 5 ostatnich lat.** Finviz nie ma darmowego filtra na serię podwyżek. Dla każdej spółki z listy otwórz `stockanalysis.com/stocks/TICKER/dividend/` i sprawdź, czy roczna dywidenda na akcję w każdym z ostatnich 5 pełnych lat była wyższa niż rok wcześniej (min. o 0,5 %); nie może być obniżki ani roku bez podwyżki.

**Krok 3. Wybór 10.** Z tych, które przeszły krok 2, bierz 10 o najwyższej stopie dywidendy (zbyt wysoka stopa > 8 % bywa sygnałem kłopotów — odrzuć lub sprawdź powód). Po 5 % konta każda. Przegląd raz w roku (styczeń): sprzedaj spółkę, której dywidenda spadła lub przestała rosnąć, i uzupełnij z listy.

**Sektory:** test nie obejmował banków, naftowych, energetyki, REIT-ów i materiałów — Finviz pokaże je z wysoką stopą, usuń ich ręcznie albo świadomie włącz (nie sprawdzałem tego).
