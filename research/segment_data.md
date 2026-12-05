# Dane segmentowe z XBRL

## Cel

Dodać do karty spółki niezależną analizę tego, które raportowane segmenty generują przychody i zysk operacyjny. Dane segmentowe nie wpływają na ranking ani na wycenę.

SEC `companyfacts` agreguje fakty standardowych taksonomii odnoszące się do całej jednostki raportującej i nie zachowuje wymiarów segmentowych. Dlatego nie można odtworzyć podziału segmentów z obecnego wyciągu `companyfacts`. Źródło: [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).

## Przepływ danych

1. `spolki.py` pobiera CIK i przekazuje listę spółek do `segmenty.pobierz_wiele`.
2. Dla każdej spółki pobierane są submissions SEC i ostatnie trzy roczne raporty 10-K, 20-F lub 40-F. Raporty są deduplikowane po dacie okresu sprawozdawczego, aby poprawki 10-K/A nie zajmowały miejsca osobnego roku.
3. Dla accession pobierany jest `index.json`. Wybierana jest jednoznaczna instancja XBRL XML (preferowane `<primary>_htm.xml` lub `<primary>.xml`), a nie schema, linkbase ani `FilingSummary.xml`.
4. Parser zachowuje fakty, okres, jednostkę, wymiar, tag, kontekst i URL raportu.
5. Fakty z poszczególnych raportów są łączone według osi i członka segmentu. Nie są sumowane.
6. `podsumowanie` tworzy roczne serie i przekazuje je do JSON karty spółki. Frontend pokazuje wykresy przychodów, marży operacyjnej lub raportowanego wyniku segmentu oraz udziału w przychodach, gdy dane pozwalają na bezpieczne porównanie.

## Cache i ograniczanie obciążenia SEC

- Zbiorczy wynik spółki jest odświeżany co 7 dni.
- Instancje poszczególnych accession są cache'owane osobno, ponieważ złożony raport historyczny jest niezmienny. Nowy raport lub amendment ma nowy accession i zostanie pobrany.
- Wspólny ogranicznik żądań utrzymuje odstęp między zapytaniami SEC, a równoległość jest ograniczona do maksymalnie czterech workerów.
- Błędy pobrania pojedynczego raportu nie przerywają generowania pozostałych spółek; status i przyczyna są zapisywane jawnie.

## Reguły bezpieczeństwa interpretacji

- Uwzględniamy wyłącznie konteksty z dokładnie jednym wymiarem segmentowym. Fakty z wieloma wymiarami są na tym etapie pomijane, aby nie mieszać np. geografii i produktu.
- Oś jest rozpoznawana heurystycznie po nazwie. Parser może nie rozpoznać nietypowej własnej taksonomii emitenta.
- Do serii rocznej trafiają fakty okresowe o długości 330–400 dni i jednostce będącej kodem waluty (np. USD, EUR). Nie mieszamy danych kwartalnych, danych na akcję ani jednostek `pure` z przychodami.
- Dla tej samej metryki, daty końca i jednostki wybierany jest fakt z najnowszego raportu. Jeżeli w tym samym raporcie pozostają sprzeczne wartości, okres jest pomijany i oznaczany jako niejednoznaczny.
- Marża jest liczona tylko wtedy, gdy przychody i wynik segmentu mają ten sam okres i jednostkę. Standardowy operating income i custom segment result są rozróżniane, a nie mieszane.
- Udział segmentu w przychodach jest pokazywany tylko wtedy, gdy waluta to USD i data końca okresu dokładnie odpowiada dacie w historii skonsolidowanej.
- Brak udziału, marży lub wzrostu nie jest interpretowany jako zero.

## Ograniczenia

- Parser obsługuje wyekstrahowane instancje XBRL XML. Nie parsuje bezpośrednio Inline XBRL osadzonego w HTML; jeśli SEC nie udostępni jednoznacznej instancji XML, raport otrzyma status `instance_not_identified`.
- Mapowanie tagów przychodów, wyniku operacyjnego i raportowanego wyniku segmentu jest heurystyczne. Custom tags mogą wymagać rozszerzenia słownika lub ręcznej walidacji.
- Nie wykonujemy jeszcze automatycznego uzgodnienia sumy segmentów z przychodami skonsolidowanymi. Segmenty geograficzne i produktowe mogą być alternatywnymi przekrojami, więc ich sumowanie może prowadzić do podwójnego liczenia.
- CAGR przychodów segmentu jest liczony tylko przy co najmniej dwóch kolejnych latach, dodatnich wartościach i tej samej walucie raportowania; szeregi ze zmianą waluty są ograniczane do najnowszej waluty. Zmiana udziału jest pokazywana w punktach procentowych między pierwszą i ostatnią dostępną obserwacją.
- HHI i udział największego segmentu są liczone tylko wtedy, gdy wszystkie segmenty tej samej osi mają udział w tym samym roku, a ich suma mieści się w przedziale 95–105% przychodów skonsolidowanych. HHI jest normalizowany do sumy udziałów. Nie wyliczamy koncentracji klientów.
- Nie mapujemy automatycznie zmian nazw segmentów między latami. Zmiana struktury raportowania może przerwać serię.
- Dane segmentowe nie rozdzielają wzrostu organicznego od przejęć, zbyć, zmian kursów walut, ceny i wolumenu.

## Interpretacja inwestycyjna

Dane segmentowe pomagają odpowiedzieć, gdzie powstaje sprzedaż i zysk oraz czy wzrost koncentruje się w określonej części działalności. Nie dowodzą same w sobie jakości produktu ani wzrostu organicznego. Wnioski o wzroście organicznym wymagają dodatkowych ujawnień w MD&A i notach: przychodów przejętych działalności, zbyć, wpływu FX, a w miarę możliwości także ceny i wolumenu. Wydatków gotówkowych na przejęcia nie wolno odejmować od wzrostu przychodów i nazywać wyniku wzrostem organicznym.


## Diagnostyka błędów SEC

Odpowiedzi HTTP 403 i 404 z SEC Archives są zachowywane jako jawne statusy (np. index_http_403, instance_http_404), zamiast być zamieniane na ogólne index_unavailable. Błędy pobrania submissions są zapisywane jako submissions_http_<status>. Dzięki temu można odróżnić blokadę/odmowę dostępu od brakującego zasobu i błędu sieci. Cache parsera jest wersjonowany, więc po tej zmianie należy ponownie wygenerować dane spółek.
