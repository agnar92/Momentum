# Dane segmentowe z XBRL — projekt parsera

## Dlaczego osobny parser

SEC `companyfacts` agreguje fakty ze standardowych taksonomii, które odnoszą się do całej jednostki raportującej. Nie zachowuje wymiarów segmentowych i nie obejmuje własnych taksonomii emitenta. Nie można więc wiarygodnie odtworzyć podziału segmentów z obecnego wyciągu `companyfacts`.

Źródło: [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). SEC opisuje, że Company Facts zawiera fakty standardowych taksonomii odnoszące się do całej jednostki, a emitenci mogą definiować własne rozszerzenia.

## Pierwszy krok: parser instancji

`momentum/segmenty.py` przyjmuje surową instancję XBRL XML konkretnego raportu i zachowuje:
- koncept / tag XBRL,
- wartość i jednostkę,
- okres,
- oś i członka wymiaru,
- identyfikator kontekstu,
- accession, formularz, datę złożenia i URL źródła.

Na tym etapie parser rozpoznaje fakty przychodowe i wynik operacyjny oraz osie, których nazwa wskazuje na segment, produkt/usługę, geografię lub linię biznesową.

### Zasada ostrożności

Parser przyjmuje tylko konteksty z dokładnie jednym rozpoznanym wymiarem segmentowym i bez dodatkowych wymiarów. Nie sumuje faktów, nie wybiera arbitralnie między standardowymi i własnymi tagami emitenta i nie tworzy metryk, jeśli nie ma jednoznacznego faktu. Dzięki temu wynik jest niepełny, ale nie udaje większej pewności niż pozwalają dane.

## Czego jeszcze nie robi

- Nie pobiera automatycznie raportów 10-K/20-F ani instancji z SEC Archives.
- Nie mapuje wszystkich własnych tagów emitentów na przychody i zysk operacyjny.
- Nie rozstrzyga konfliktów między tagami i kontekstami ani nie uzgadnia sumy segmentów z konsolidowanym sprawozdaniem.
- Nie wylicza jeszcze CAGR, marż segmentowych, udziału segmentu ani koncentracji.
- Nie rozdziela wzrostu organicznego od przejęć, zmian kursów walut, cen i wolumenów.

## Następny etap integracji

1. Z submissions pobrać ostatnie 3–5 raportów rocznych 10-K/20-F.
2. Dla każdego accession odczytać `index.json` w SEC Archives i wybrać właściwą instancję `EX-101.INS` / XBRL XML, a nie HTML raportu ani `FilingSummary.xml`.
3. Zapisać cache per CIK + accession oraz pełną proweniencję.
4. Uruchomić parser i walidować segmenty: zgodność sumy przychodów segmentów z przychodami skonsolidowanymi, okres, waluta, kompletność i zmiany nazw segmentów.
5. Dopiero po walidacji pokazywać wykresy udziału segmentu, CAGR i marży operacyjnej. Niezgodności i brakujące lata muszą być jawne.
6. Ręczne / automatyczne mapowanie custom tags wymaga osobnego poziomu pewności i linku do odpowiedniej tabeli w raporcie.

## Interpretacja inwestycyjna

Dane segmentowe są dowodem na to, gdzie powstaje sprzedaż i zysk, ale nie dowodzą same w sobie wzrostu organicznego ani jakości produktu. Wnioski o wzroście organicznym wymagają dodatkowych ujawnień o przejętych działalnościach, zbyciach i wpływie FX, a w miarę możliwości także ceny i wolumenu. Nie wolno odejmować wydatków gotówkowych na przejęcia od wzrostu przychodów i nazywać wyniku wzrostem organicznym.