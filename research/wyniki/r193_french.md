# Etap 193: biblioteka Kennetha Frencha - co działało najlepiej

Dane: wszystkie 297 plików CSV z https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
(miesięczne do X 2026). Skrypt: `r193_french.py`. Porównanie na portfelach miesięcznych z dywidendami;
pliki dzienne, tygodniowe, bez dywidend i progi pobrane, ale nieliczone. Bez kosztów i podatków.
"Duże" = górna połowa (6 portfeli) albo 2 górne piąte (25 portfeli) wg kapitalizacji; komórki z medianą < 30 spółek odrzucone.

Rynek USA VII 1963-X 2026: 10,8 %/rok, Sharpe 0,46, maks. spadek -50 %.

## 1. Wybór "najlepszego" z historii nie działa

404 portfele dużych spółek. Z 20 najlepszych wg Sharpe'a 1963-2002 po 2003 r. rynek biło 8, średnio -0,46 pp/rok.
Korelacja rang Sharpe'a między okresami: 0,06.

## 2. Pomysły (nadwyżka nad rynkiem, pp/rok)

| Portfel | 1963-2002 (CAGR - rynek) | 2003-2026 | cały okres | maks. spadek |
|---|---|---|---|---|
| Momentum, górny decyl (12-2) | +8,7 | +1,9 | +6,1 | -51 % |
| Duże: momentum, górne 30 % | +4,0 | 0,0 | +2,5 | -48 % |
| Duże: wysoka rentowność | +1,1 | +1,2 | +1,2 | -48 % |
| Duże: mało inwestują | +2,6 | +1,0 | +2,0 | -49 % |
| Duże: rentowność + mało inwestują | +2,8 | +1,5 | +2,3 | -50 % |
| Skup akcji | +3,7 | 0,0 | +2,3 | -48 % |
| Duże: tanie B/M | +3,6 | 0,0 | +2,2 | -62 % |
| Momentum branżowe 5 z 49, 6 mies.* | +5,6 | +2,8 | +4,5 | -50 % |
| Duża emisja akcji | -6,1 | -5,7 | -6,0 | -74 % |
| Wysoka zmienność | -6,9 | -0,9 | -4,7 | -88 % |

\* własna konstrukcja z portfeli branżowych, t = 1,1 po 2003, w latach 2010. -2,4 pp/rok; 12 mies. mocniejsze przed 2003.

## 3. Inne rynki (duże spółki, 1991-2026)

Momentum bije lokalny rynek we wszystkich 7 regionach (+0,8 do +4,3 pp/rok; po 2003 poza Japonią).
Rentowność: dodatnia poza Japonią. Drogie B/M: ujemne poza Ameryką Płn.

## Wnioski

- Trwałe: unikać dużych emisji akcji i wysokiej zmienności; rentowność, umiarkowane inwestycje i momentum dawały 1-2 pp.
- Po 2003 r. przewagi są małe i większości nie da się statystycznie odróżnić od zera.
- French nie ma portfeli spółek z momentum 6-miesięcznym, więc listy "top 10 z 6 mies." te dane nie sprawdzają.

## 4. Beta i pozostałe cechy (USA, VII 1963-X 2026, kwintyle ważone kapitalizacją, nadwyżka nad rynkiem pp/rok)

| Beta (kwintyl) | 1963-2002 | 2003-2026 | cały okres | Sharpe | maks. spadek |
|---|---|---|---|---|---|
| 1 (najniższa) | +1,1 | -2,5 | -0,3 | 0,53 | -43 % |
| 2 | +1,0 | +0,2 | +0,7 | 0,52 | -48 % |
| 3 | +0,7 | +0,7 | +0,7 | 0,47 | -52 % |
| 4 | +0,2 | +2,8 | +1,2 | 0,45 | -61 % |
| 5 (najwyższa) | -0,9 | +2,7 | +0,4 | 0,38 | -72 % |

Najwyższa minus najniższa piąta (cały okres): zmienność Hi -4,7 (Lo +0,4); accruals Lo +1,9 / Hi -1,8; emisja akcji netto (NI)
Hi -4,7; rentowność operacyjna Hi +1,3 / Lo -2,5; inwestycje Lo +2,4 / Hi -1,2; E/P Hi +3,2 / Lo -1,1; CF/P Hi +2,7;
B/M Hi +3,8; dywidenda Hi +1,1; wielkość prawie bez różnicy.
