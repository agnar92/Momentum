# Strategia „do 5 spółek z betą > 3, reszta w S&P 500” — pełne zarządzanie

Pomarańczowa linia z etapu 194. Zapis testu historycznego, nie zalecenie. Kod `dane/d182`; miesiąc po miesiącu: `r244_miesiace.csv`; transakcje: `r244_transakcje.csv`; obraz: `r244_dziennik.png`.

## Zasady
Raz w miesiącu, na zamknięciu ostatniej sesji:
1. Weź spółki z USA od 10 mld USD i posortuj po wzroście z 6 miesięcy.
2. Z pierwszych 20 zostaw te z betą z 5 lat (miesięczną, do S&P 500) co najmniej 3. Najwyżej 5, od najmocniejszej.
3. Każda dostaje 20 % całego portfela. Reszta leży w funduszu na S&P 500: 0 spółek = 100 %, 1 = 80 %, 2 = 60 %, 3 = 40 %.
4. Sprzedaj spółkę, gdy wypadnie z pierwszej 20, jej beta spadnie poniżej 3 albo kapitalizacja poniżej 10 mld.
5. Spółkę, która zostaje, wyrównaj do 20 % (część zysku trafia do S&P 500, po spadku dokupujesz).
Bez stop lossa i bez wychodzenia z rynku. Koszt 0,1 % od transakcji na spółkach i brak kosztu przy S&P 500.

## Wynik II 2012 – XI 2026
100 tys. USD → 1 521 tys. (S&P 500: 720 tys.); 20,1 % rocznie wobec 14,2 %; największy spadek −23 %, trwa od V 2026.
45 transakcji, 25 na plusie, 24 lepsze od S&P 500, typowa +3 %, średnio 3 miesiące. Przez 90 ze 178 miesięcy portfel to samo S&P 500.
| gdyby pominąć (ich 20 % w S&P 500) | rocznie |
|---|---|
| nic | 20,1 % |
| BE | 18,8 |
| BE, CVNA | 17,3 |
| BE, CVNA, MSTR | 16,2 |
| BE, CVNA, MSTR, W, OVV | 14,6 (S&P 500: 14,2) |

## Wszystkie transakcje
Kupno i sprzedaż na zamknięciu podanego miesiąca.
| # | spółka | kupno | miejsce | beta | sprzedaż | dlaczego | mies. | wynik | S&P 500 w tym czasie |
|---|---|---|---|---|---|---|---|---|---|
| 1 | AIG | 06.2012 | 19 | 3.5 | 07.2012 | miejsce 24 | 1 | **−3 %** | +1 % |
| 2 | LVS | 01.2013 | 4 | 3.7 | 02.2013 | miejsce 35 | 1 | **−7 %** | +1 % |
| 3 | HIG | 01.2013 | 11 | 3.0 | 02.2013 | miejsce 28 | 1 | **−5 %** | +1 % |
| 4 | LVS | 12.2013 | 16 | 3.4 | 01.2014 | miejsce 25 | 1 | **−3 %** | −4 % |
| 5 | MGM | 12.2013 | 8 | 4.1 | 02.2014 | miejsce 24 | 2 | **+17 %** | +1 % |
| 6 | LNG | 05.2014 | 6 | 3.1 | 10.2014 | miejsce 27 | 5 | **+10 %** | +6 % |
| 7 | ALNY | 09.2017 | 1 | 3.0 | 10.2017 | beta 2,9 | 1 | **+4 %** | +2 % |
| 8 | CC | 10.2017 | 13 | 3.4 | 11.2017 | poza pierwszą 100 (lub < 10 mld) | 1 | **−9 %** | +3 % |
| 9 | XYZ | 11.2017 | 3 | 4.8 | 04.2018 | miejsce 46 | 5 | **+21 %** | +1 % |
| 10 | XYZ | 05.2018 | 10 | 4.3 | 11.2018 | miejsce 68 | 6 | **+20 %** | +3 % |
| 11 | AMD | 07.2018 | 17 | 3.1 | 02.2019 | poza pierwszą 100 (lub < 10 mld) | 7 | **+28 %** | +0 % |
| 12 | AMD | 04.2019 | 13 | 3.4 | 05.2019 | miejsce 34 | 1 | **−1 %** | −6 % |
| 13 | AMD | 06.2019 | 11 | 3.1 | 07.2019 | poza pierwszą 100 (lub < 10 mld) | 1 | **+0 %** | +2 % |
| 14 | AMD | 12.2019 | 8 | 3.1 | 02.2020 | beta 2,9 | 2 | **−1 %** | −8 % |
| 15 | WES | 04.2020 | 7 | 3.6 | 10.2020 | poza pierwszą 100 (lub < 10 mld) | 6 | **+1 %** | +13 % |
| 16 | W | 04.2020 | 14 | 3.2 | 11.2020 | miejsce 83 | 7 | **+105 %** | +26 % |
| 17 | CZR | 01.2021 | 12 | 3.2 | 03.2021 | poza pierwszą 100 (lub < 10 mld) | 2 | **+24 %** | +7 % |
| 18 | CZR | 04.2021 | 11 | 3.2 | 05.2021 | miejsce 46 | 1 | **+10 %** | +1 % |
| 19 | CHRD | 04.2021 | 8 | 3.9 | 11.2021 | miejsce 35 | 7 | **+63 %** | +10 % |
| 20 | DVN | 05.2021 | 4 | 3.4 | 08.2021 | miejsce 72 | 3 | **+13 %** | +8 % |
| 21 | MRO | 06.2021 | 3 | 3.3 | 07.2021 | poza pierwszą 100 (lub < 10 mld) | 1 | **−15 %** | +2 % |
| 22 | TRGP | 06.2021 | 13 | 3.1 | 07.2021 | poza pierwszą 100 (lub < 10 mld) | 1 | **−5 %** | +2 % |
| 23 | DVN | 09.2021 | 6 | 3.2 | 01.2022 | beta 2,9 | 4 | **+45 %** | +5 % |
| 24 | OVV | 01.2022 | 10 | 3.4 | 04.2022 | miejsce 21 | 3 | **+33 %** | −8 % |
| 25 | APA | 01.2022 | 2 | 4.1 | 07.2022 | miejsce 86 | 6 | **+13 %** | −8 % |
| 26 | AR | 04.2022 | 2 | 3.7 | 06.2022 | poza pierwszą 100 (lub < 10 mld) | 2 | **−13 %** | −8 % |
| 27 | OVV | 05.2022 | 18 | 3.2 | 08.2022 | miejsce 51 | 3 | **−5 %** | −4 % |
| 28 | AR | 07.2022 | 2 | 3.7 | 09.2022 | poza pierwszą 100 (lub < 10 mld) | 2 | **−23 %** | −13 % |
| 29 | COIN | 11.2023 | 3 | 3.0 | 01.2024 | miejsce 48 | 2 | **+3 %** | +6 % |
| 30 | AFRM | 11.2023 | 1 | 3.6 | 03.2024 | miejsce 23 | 4 | **+8 %** | +15 % |
| 31 | COIN | 02.2024 | 3 | 3.4 | 06.2024 | miejsce 88 | 4 | **+9 %** | +8 % |
| 32 | MSTR | 04.2024 | 3 | 3.0 | 08.2024 | miejsce 81 | 4 | **+24 %** | +13 % |
| 33 | CVNA | 05.2024 | 1 | 3.3 | 01.2025 | miejsce 22 | 8 | **+148 %** | +15 % |
| 34 | COIN | 07.2024 | 11 | 3.4 | 08.2024 | poza pierwszą 100 (lub < 10 mld) | 1 | **−18 %** | +2 % |
| 35 | MSTR | 10.2024 | 4 | 3.0 | 05.2025 | poza pierwszą 100 (lub < 10 mld) | 7 | **+51 %** | +4 % |
| 36 | AFRM | 11.2024 | 7 | 3.6 | 02.2025 | miejsce 46 | 3 | **−8 %** | −1 % |
| 37 | AR | 03.2025 | 17 | 3.1 | 04.2025 | miejsce 26 | 1 | **−14 %** | −1 % |
| 38 | CVNA | 06.2025 | 11 | 3.6 | 08.2025 | miejsce 23 | 2 | **+10 %** | +4 % |
| 39 | BE | 08.2025 | 5 | 3.3 | 03.2026 | miejsce 34 | 7 | **+156 %** | +2 % |
| 40 | W | 09.2025 | 7 | 3.0 | 01.2026 | miejsce 57 | 4 | **+16 %** | +4 % |
| 41 | IREN | 01.2026 | 7 | 4.3 | 02.2026 | miejsce 65 | 1 | **−24 %** | −1 % |
| 42 | BE | 04.2026 | 17 | 3.8 | 07.2026 | miejsce 86 | 3 | **−27 %** | +4 % |
| 43 | HUT | 05.2026 | 11 | 4.6 | 06.2026 | miejsce 23 | 1 | **−8 %** | −1 % |
| 44 | ALAB | 06.2026 | 11 | 3.7 | 10.2026 | miejsce 87 | 4 | **−46 %** | +1 % |
| 45 | HUT | 07.2026 | 16 | 4.6 | 08.2026 | poza pierwszą 100 (lub < 10 mld) | 1 | **−27 %** | +3 % |
