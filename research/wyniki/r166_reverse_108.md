# Reverse engineering 108,3 % (Lower Risk, HelloStocks)

Skład rekonstruowany z moich kryteriów (top 500 spółek 10-K, sprawozdania PIT; PEG: historia albo max(historia, zrealizowany wzrost zysku 2 l)), porównany z prawdziwą listą 61 spółek autora (zrzuty 29.11.2026).

| wariant PEG     |   członków X 2026 (≥ 6/7) |   w tym 7/7 | trafione z listy autora (61)      | zwrot od XII 2024: obecni członkowie   | zwrot: UNIA wszystkich członków od I 2025   | zwrot: lista autora (61) z moich cen   |
|:----------------|--------------------------:|------------:|:----------------------------------|:---------------------------------------|:--------------------------------------------|:---------------------------------------|
| hist            |                        67 |          16 | 36 (precyzja 54 %, pokrycie 59 %) | 47.5 % (67)                            | 29.4 % (120)                                | 65.3 %                                 |
| max(hist,fwd2y) |                        67 |          16 | 36 (precyzja 54 %, pokrycie 59 %) | 47.5 % (67)                            | 28.9 % (121)                                | 65.3 %                                 |

## Warianty liczenia dla prawdziwej listy autora (61 spółek), start 2025-01-02 (zamknięcie), koniec 2026-11-27 — SPY +27,0 % (zgodne ze stroną)

| sposób liczenia | 7 spółek (7/7) | 54 spółki (6/7) | wszystkie 61 |
|---|---|---|---|
| kup i trzymaj, równe wagi | +82,3 % | +61,4 % | +63,8 % |
| równe wagi, rebalans dzienny | +31,2 % | +74,1 % | +69,1 % |
| równe wagi, rebalans tygodniowy | +29,8 % | +72,0 % | +67,1 % |
| równe wagi, rebalans miesięczny | +35,2 % | +73,0 % | +68,8 % |
| ważone kapitalizacją (I 2025) | +31,8 % | — | +29,1 % |
| indeks ważony ceną | — | — | +40,2 % |
| średnia 30 najlepszych z 61 | — | — | +122,4 % |

Żaden wariant nie daje +108,3 %. Rekonstrukcja składu z moich kryteriów (top 500 spółek 10-K, PEG z historii) trafia 36 z 61 spółek autora (precyzja 54 %, pokrycie 59 %); unia wszystkich 120 członków od I 2025 dała tylko +29,4 %.
