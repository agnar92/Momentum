# Oscylatory, pasma zmienności, wolumen i wzorce wykresowe — dowody empiryczne

Zakres: wskaźniki NIE oparte wyłącznie na średnich kroczących. Uwaga metodologiczna: w tej sesji przeszukano ok. 12 zapytań; większość wyników to streszczenia/abstrakty, nie pełne teksty. Liczby podaję tylko tam, gdzie je zobaczyłem w źródle. Wzory i parametry „podręcznikowe" (RSI 14, MACD 12/26/9 itd.) pochodzą z mojej wiedzy ogólnej, NIE z cytowanych źródeł — oznaczone jako „wiedza ogólna, niezweryfikowana w tej sesji".

## 1. Przeglądy i dowody ogólne (Park & Irwin 2007, Neely et al. 2014, data snooping)

### Takeaway
Literatura recenzowana jest niejednoznaczna: przegląd Park–Irwin liczy większość badań pozytywnych, ale wskazuje na data snooping i koszty; testy poprawiające na snooping (Sullivan et al. 1999, Bajgrowicz–Scaillet 2012) dużo osłabiają wniosek o trwałej zyskowności prostych reguł na akcjach. Neely et al. 2014 pokazują przewidywalność premii za ryzyko indeksu (nie selekcji spółek) przez wskaźniki techniczne.

### Cited Findings
- Park & Irwin (2007, J. Economic Surveys 21(4), 786–826): 95 badań „nowoczesnych": 56 pozytywnych, 20 negatywnych, 19 mieszanych; zyski z reguł technicznych na różnych rynkach co najmniej do wczesnych lat 90.; wcześniejsze badania: zyski w FX i kontraktach terminowych, nie na akcjach; słabości: data snooping, ex post dobór reguł, trudność w szacowaniu ryzyka i kosztów — [IDEAS/RePEc](https://ideas.repec.org/a/bla/jecsur/v21y2007i4p786-826.html), [EconPapers](https://econpapers.repec.org/RePEc:bla:jecsur:v:21:y:2007:i:4:p:786-826). Wersja robocza AgMAS 2004 miała inny podział (92 badania: 58/24/10) — [AgEcon](https://ageconsearch.umn.edu/record/37487?ln=en).
- Sullivan, Timmermann & White (1999, J. Finance 54(5), 1647–1691): rozszerzenie 26 reguł Brock–Lakonishok–LeBaron (1992) do dużego uniwersum reguł i 100 lat dziennych danych DJIA z White's Reality Check; powtórzenie na kolejnych 10 latach (1987–96) — [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:5:p:1647-1691), [FMG DP303](https://www.fmg.ac.uk/sites/default/files/2020-11/dp303.pdf). (Szczegółowego wyniku „czy najlepsza reguła przeżyła korektę" nie widziałem w wynikach wyszukiwania.)
- Bajgrowicz & Scaillet (2012, JFE 106(3), 473–491): dzienne DJIA, kontrola False Discovery Rate; nawet FDR nie pozwala ex ante wybrać reguł, które będą najlepsze out-of-sample; już niskie koszty transakcyjne zerują wyniki nawet in-sample; wartość ekonomiczna wcześniej raportowanych reguł „poważnie zakwestionowana" — [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:473-491), [IDEAS](https://ideas.repec.org:443/a/eee/jfinec/v106y2012i3p473-491.html).
- Neely, Rapach, Tu & Zhou (2014, Management Science 60(7), 1772–1791): wskaźniki techniczne (średnie kroczące, momentum, wolumen — OBV-podobne) mają istotną in-sample i out-of-sample moc prognostyczną premii za ryzyko akcji, porównywalną lub większą niż zmienne makro; są komplementarne w cyklu (techniczne lepiej wykrywają spadek premii przy szczytach, makro wzrost przy dołkach); najlepsze są prognozy łączące oba zbiory — [EconPapers](https://econpapers.repec.org/RePEc:inm:ormnsc:v:60:y:2014:i:7:p:1772-1791), [WUSTL](https://profiles.wustl.edu/en/publications/forecasting-the-equity-risk-premium-the-role-of-technical-indicat/).
- Zhu & Zhou (2009, JFE 92(3), 519–544): reguła średniej kroczącej analizowana z perspektywy alokacji aktywów; przy niepełnej informacji (niepewność co do przewidywalności) racjonalny inwestor może z niej korzystać i poprawia oczekiwaną użyteczność — [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:92:y:2009:i:3:p:519-544), [PDF autora](https://guofuzhou.github.io/ZZ_JFE_09.pdf).
- Han, Yang & Zhou (2013, JFQA 48(5), 1433–1461, „A New Anomaly: The Cross-Sectional Profitability of Technical Analysis"): sortowanie akcji NYSE/Amex na decyle zmienności + 10-dniowa SMA (trzymaj portfel gdy cena nad średnią, inaczej gotówka); wysoka nadzwyczajna stopa zwrotu względem CAPM i FF3 dla portfeli wysokiej zmienności, 1963–2009 (wg streszczenia Alpha Architect — źródło wtórne); strategia MA i momentum słabo skorelowane — [JFQA/Cambridge](https://resolve.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/new-anomaly-the-crosssectional-profitability-of-technical-analysis/B9E41049F2E55B4F274D46E72ECA8E29), [Alpha Architect](https://alphaarchitect.com/technical-analysis-may-actually-work/). Replikacje studenckie (prace dyplomowe, niskiej wagi dowodowej): Erasmus — średnio +5,77 pp, krótsze lag lepsze dla wysokiej zmienności — [thesis.eur.nl](https://thesis.eur.nl/pub/38834/Grunt-J.-de-448537-.pdf).
- Detzel, Liu, Strauss, Zhou & Zhu (2021, Financial Management 50(1), 107–137): stosunek ceny do MA prognozuje dzienne zwroty Bitcoina in/out-of-sample; podobnie dla małych, młodych spółek i spółek z małym pokryciem analityków oraz NASDAQ w erze dot-com (wartość trudna do oszacowania → technika działa) — [IDEAS](https://ideas.repec.org/a/bla/finmgt/v50y2021i1p107-137.html). (Nie dotyczy Bollingera/MACD/RSI — wynik wyszukiwania ich nie wymienia.)

### Inferences
- Dla reguł implementowanych na danych miesięcznych najsilniej udokumentowane są sygnały „cena vs MA/momentum" i „blisko 52-tygodniowego maksimum", a nie wymyślne oscylatory; większość literatury oscylatorowej to testy na indeksach/FX z dużym ryzykiem snoopingu.
- Wniosek Neely et al. dotyczy timingu indeksu (premia za ryzyko), nie rankingów spółek — nie przenosić wprost na selekcję akcji.
- Han–Yang–Zhou sugeruje, że zysk z technicznych reguł pojawia się tam, gdzie wartość jest trudna do oszacowania/zmienność wysoka — spójne z Detzel et al.

### Gaps
- Nie znaleziono w tej sesji pracy Lim et al. (oznaczonej w zadaniu) ani pełnych tabel Park–Irwin dla akcji vs FX; Brock–Lakonishok–LeBaron (1992) nie sprawdzano osobno (wiedza ogólna: reguły MA i wybicia na DJIA 1897–1986 dawały nadzwyczajne zwroty — niezweryfikowane tutaj).
- Brak wyników Sullivan et al. po korekcie snoopingu (tylko opis metody).

## 2. Oscylatory i pasma: RSI, MACD, Stochastic, Bollinger, Keltner, CCI, Williams %R, ADX, Aroon, SAR, Supertrend

### Takeaway
Dla klasycznych oscylatorów brak solidnego, recenzowanego dowodu out-of-sample na akcjach; wyniki są zależne od rynku/okresu (pozytywne w rynkach wschodzących/mniej efektywnych, słabe w dojrzałych), a „blogowe" backtesty krótkoterminowe (RSI 2/IBS) to mean-reversion w indeksach, nie dowód dla danych miesięcznych.

### Cited Findings
- Chong & Ng (2008): reguły MACD i RSI generowały nadzwyczajne zwroty na London Stock Exchange; Chong, Ng & Liew (2014) przetestowali je ponownie na innych rynkach — według późniejszej cytującej pracy wyniki nie są odporne między próbami — [MPRA 54149](https://mpra.ub.uni-muenchen.de/54149/1/MPRA_paper_54149.pdf) (źródło wtórne; szczegółów nie weryfikowałem).
- Wong, Manzur & Chew (2003): korzyści z RSI na giełdzie w Singapurze (wg cytującej pracy) — [MPRA 54149](https://mpra.ub.uni-muenchen.de/54149/1/MPRA_paper_54149.pdf).
- Tharavanij et al. (2015, SpringerPlus): OBV, RSI, Stochastic, MACD, DMI w pięciu rynkach Azji Płd.-Wsch. vs kup-i-trzymaj: reguły działały silnie w rozwijającym się rynku tajskim, nie w dojrzałym singapurskim — [Springer](https://link.springer.com/content/pdf/10.1186/s40064-015-1334-7.pdf).
- Ichimoku: Deng et al. (2021, Int. J. Finance & Economics 26(4), 5321–5336): reguły Ichimoku zyskowne na części z 4 indeksów akcji (1995–2018), nie na 4 parach walutowych; w jednym podokresie reguły nie tworzyły wartości konsekwentnie — [IDEAS](https://ideas.repec.org/a/wly/ijfiec/v26y2021i4p5321-5336.html). Che-Ngoc et al. (2022, Computational Economics): zyskowność silnie zależy od reżimu rynkowego (Wietnam, COVID) — [Springer](https://link.springer.com/article/10.1007/s10614-022-10319-6). Gurrib et al. (2021): pozytywnie na 10 amerykańskich spółkach energetycznych (podział próby niezweryfikowany) — [ZBW](https://www.zbw.eu/econis-archiv/bitstream/11159/8094/1/1762887606_0.pdf).
- Heikin-Ashi: nie znaleziono recenzowanego testu; jest preprint (10 spółek, 1 rok), working paper „HA Stochastic" (MPRA 89594; wersja w Int. J. Finance & Economics 27(2), 2022: „HASTOC") i backtesty dostawców — [IDEAS HASTOC](https://ideas.repec.org/a/wly/ijfiec/v27y2022i2p1836-1847.html), [MPRA 90439](https://mpra.ub.uni-muenchen.de/90439/5/MPRA_paper_90439.pdf).
- Blogi (NIE recenzowane): QuantifiedStrategies — „RSI Drop" 244 transakcje, śr. +0,7 %/transakcję, 81 % wygranych; „RSI Pullback" (SPY) 184 transakcje, 78 % wygranych, CAGR 3,9 % (niski CAGR = mała ekspozycja czasowa) — [RSI drop](https://quantifiedstrategies.substack.com/p/rsi-drop-trading-strategy), [RSI pullback](https://quantifiedstrategies.substack.com/p/rsi-pullback-strategy); CCI SPY 643 transakcje (metryki ukryte) — [CCI](https://quantifiedstrategies.substack.com/p/cci-trading-strategy-backtest-5aa). Autorzy sprzedają produkty; wyniki dziennie/krótkoterminowe, nie miesięczne.
- Bollinger/CCI na SET50 (Tajlandia, praca z 2020) — pozytywnie vs kup-i-trzymaj (wg wyniku wyszukiwania, szczegóły niezweryfikowane) — [BU Academic Review](https://so01.tci-thaijo.org/index.php/buacademicreview/article/download/240412/165926).

### Inferences
- Pozytywne wyniki koncentrują się w mniej efektywnych rynkach i krótkich próbach; w dojrzałych rynkach znikają po kosztach (spójne z Bajgrowicz–Scaillet).
- Na danych miesięcznych oscylatory krótkoterminowe (RSI 2, Stochastic 14 dni) tracą sens; pozostają warianty trendowe (kanały Donchiana/Keltnera, Supertrend, SAR), które w praktyce są odmianami reguł wybicia/śledzenia trendu.

### Gaps
- Brak recenzowanych testów Keltner, Supertrend, Parabolic SAR, ADX, Aroon, Williams %R na akcjach — nie znaleziono w tej sesji.
- Formuły i domyślne parametry (wiedza ogólna, niezweryfikowane tutaj): RSI = 100 − 100/(1+RS), RS = śr. wzrostów/śr. spadków z N=14 (Wilder 1978); MACD = EMA12 − EMA26, sygnał EMA9; Stochastic %K = (C − L_n)/(H_n − L_n), n=14, %D = SMA3; Bollinger = SMA20 ± 2σ; Keltner = EMA20 ± 2×ATR10; Williams %R = −100×(H_n − C)/(H_n − L_n), n=14; CCI = (TP − SMA_TP)/(0,015×MD), n=20; Supertrend = (H+L)/2 ± 3×ATR10; SAR AF 0,02 krok 0,02 maks. 0,2; Aroon = 100×(n − okresy od maks./min)/n, n=25; ADX n=14 (DI± z ATR). Przed użyciem w pracy należy zweryfikować w oryginałach.

## 3. Wolumen: OBV, MFI, momentum × wolumen

### Takeaway
Wolumen bywa informacyjny dla persystencji/odwrócenia momentum (Lee–Swaminathan 2000), natomiast czyste reguły OBV/MFI mają mało rygorystycznych dowodów.

### Cited Findings
- Lee & Swaminathan (2000, J. Finance 55(5), 2017–2069): wolumen obrotu przewiduje siłę i trwałość momentum; efekty momentum odwracają się w ok. 5 lat, zwycięzcy o wysokim wolumenie i przegrani o niskim odwracają się szybciej — [IDEAS](https://ideas.repec.org/a/bla/jfinan/v55y2000i5p2017-2069.html), [PDF](https://www.johnhcochrane.com/s/lee_swaminathan_returns_volume_JF.pdf). Replikacja na akcjach europejskich (praca magisterska Lopes 2018): wolumen nie przewidywał trwałości momentum — [UNL](https://run.unl.pt/bitstream/10362/49540/1/Lopes_2018.pdf).
- Tsang & Chong (2009, Economics Bulletin): test rentowności reguły OBV; autorzy podkreślają brak badań wolumenowych wskaźników (wyniki nie widoczne w wyszukiwaniu) — [IDEAS](https://ideas.repec.org/a/ebl/ecbull/eb-09-00423.html).
- MFI: praca Tolonen (Univ. Vaasa) testuje hybrydę MFI+RSI w Helsinkach, Oslo, Sztokholmie; artykuł APLIMAT 2020 bada optymalizację parametrów MFI — wyniki niezweryfikowane — [OSUVA](https://osuva.uwasa.fi/bitstream/10024/5961/1/osuva_4567.pdf), [ResearchGate](https://researchgate.net/profile/Patrice-Marek/publication/339029303_Optimization_and_Testing_of_Money_Flow_Index/links/5e399040458515072d800449/Optimization-and-Testing-of-Money-Flow-Index.pdf).
- Neely et al. 2014 zawierają wskaźniki wolumenowe wśród predyktorów premii — [WUSTL](https://profiles.wustl.edu/en/publications/forecasting-the-equity-risk-premium-the-role-of-technical-indicat/).

### Inferences
- Wolumen na danych miesięcznych jest dostępny i zmiana wolumenu 3–12 m może być sensownym warunkiem filtrującym momentum, ale dowód zagraniczny jest sprzeczny.

### Gaps
- Brak ilościowych wyników OBV/MFI i brak dowodów na wolumen jako samodzielną regułę dla akcji.

## 4. Momentum cenowe i wzorce: 52-week-high, świece, formacje (Lo–Mamaysky–Wang)

### Takeaway
52-tygodniowe maksimum to najlepiej udokumentowany „wskaźnik techniczny" w akcjach (J. Finance); wzorce świecowe są zdecydowanie odrzucone; formacje geometryczne (LMW) mają niewielką, statystycznie wykrywalną wartość informacyjną.

### Cited Findings
- George & Hwang (2004, J. Finance 59(5), 2145–2176): stosunek ceny do 52-tygodniowego maksimum przewiduje zwroty lepiej niż przeszłe zwroty (indywidualne i branżowe); brak długoterminowego odwrócenia; strategia ok. 0,45 %/mies. w USA; potwierdzenia międzynarodowe (18 z 20 rynków wg jednego badania) — [UH PDF](https://www.bauer.uh.edu/tgeorge/papers/gh5-paper.pdf), [typeset.io](https://typeset.io/pdf/the-52-week-high-and-momentum-investing-4u9j16d52p.pdf), [NAU: indeksy międzynarodowe](https://experts.nau.edu/en/publications/the-52-week-high-and-momentum-investing-in-international-stock-in/).
- Marshall, Young & Rose (2006, J. Banking & Finance 30(8), 2303–2323): 28 sygnałów świecowych, DJIA 1992–2002, bootstrap OHLC; brak wartości (wejście po zamknięciu dnia sygnału, 10 dni); 2007 follow-up (J. Financial Transformation 20) podobnie; ograniczenia: tylko duże spółki USA, jedna dekada — [IDEAS](https://ideas.repec.org/a/ris/jofitr/0834.html), [CXO Advisory](https://www.cxoadvisory.com/technical-trading/candlesticks-fiddlesticks/). Wyjątek: Fock et al. i inne wykazywały pewną wartość na wybranych rynkach/okresach — nie sprawdzono w tej sesji; praca w Applied Economics 2016 testuje 1-dniowe formacje na DJIA — [IDEAS](https://ideas.repec.org/a/taf/applec/v48y2016i35p3345-3354.html) (wynik niezweryfikowany).
- Lo, Mamaysky & Wang (2000, J. Finance 55(4), 1705–1765): regresja jądrowa do automatycznego rozpoznawania formacji (głowa-ramiona, podwójne dno itd.), akcje USA 1962–1996; wniosek: kilka wskaźników ma informację przyrostową i może mieć wartość praktyczną — [MIT](https://web.mit.edu/Alo/www/Papers/techanal.html), [NBER w7613](https://www.nber.org/papers/w7613), [CFA Digest](https://rpc.cfainstitute.org/-/media/documents/article/cfa-digest/2001/dig-v31-n1-811-pdf.pdf).

### Inferences
- Reguła „blisko 52w-high" ma natychmiastowy odpowiednik miesięczny (cena/maks. z 12 m); jest najbardziej obiecującym kandydatem do dodania.
- Wzorce LMW wymagają danych dziennych i wygładzania — słabo przenośne do danych miesięcznych.

### Gaps
- Nie sprawdzono wielkości efektów LMW (np. wzrost kurtozy/efekt per wzorzec) ani porównania z Savin–Weller–Zvingelis (2007) i innych replik.
- Brak testów out-of-sample 52w-high po 2010 w tej sesji (znane: zanik części efektów po publikacji — wiedza ogólna).

## 5. Rodziny pominięte w liście: Donchian, TRIX, Coppock, KST, Weinstein, Mansfield, Darvas, Chandelier, Hull, KAMA, Vortex itd.

### Takeaway
Dla wymienionych rodzin nie znaleziono recenzowanych testów akcji, poza ogólnym dowodem na trend-following; Donchian/wybicia i Weinstein (30-tygodniowa MA + relatywna siła) mają teoretyczne pokrycie w literaturze o time-series momentum.

### Cited Findings
- Hurst, Ooi & Pedersen (2017, „A Century of Evidence on Trend-Following Investing", JPM): time-series momentum na 67 rynkach od 1880, silne zwroty i niska korelacja z klasami tradycyjnymi; dobrze w 8 z 10 największych kryzysów — [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing). Dotyczy sygnału znaku zwrotu, nie Donchiana wprost.
- Weinstein / Mansfield RS / Darvas: wyszukiwanie nie wykazało żadnych testów akademickich; tylko opisy (Weinstein: 4 fazy, 30-tyg. MA i relatywna siła; Mansfield RS = stosunek akcji do indeksu znormalizowany 52-tyg. średnią; Darvas — anegdota z książki 1960) — [LuxAlgo Weinstein](https://www.luxalgo.com/library/concept/weinstein-stage-analysis/), [TradingView Mansfield](https://id.tradingview.com/scripts/mansfieldrs/), [Stockopedia](https://stockopedia.com/blog/breakout-momentum-the-stock-market-strategy-for-the-ruthless-969232).
- Donchian: tylko blog z jednego instrumentu (złoto, godzinowe) — nie wiarygodny — [MQL5 blog](https://www.mql5.com/en/blogs/post/785228).

### Inferences
- Wewnętrzne testy w repo (etapy 102, 155–166) przekazują już, że Weinstein i Keltner/Supertrend nie mają stabilnej przewagi; literatura zewnętrzna tego nie podważa.
- Pozostałe wskaźniki (TRIX, Coppock, KST, Chande/CMO, Elder, Chandelier, Fisher, Hull, KAMA, Vortex, STC, RVI) to w istocie wygładzone ROC/momentum/EMA — oczekiwany efekt zbliżony do momentum 6–12 m; należy testować jak jedną rodzinę z korektą na wielokrotne testy (Sullivan et al. 1999 jako standard).

### Gaps
- Brak źródeł recenzowanych dla TRIX, Coppock, KST, Chande, Elder, Chandelier, Fisher, Hull, KAMA, Vortex, Schaff, RVI, Darvas, Weinstein, Mansfield; wzory (np. Coppock = WMA10(ROC14+ROC11), KST = suma ważonych SMA z ROC) pochodzą z wiedzy ogólnej i wymagają weryfikacji.
- Nie znaleziono pracy Lim et al.; nie sprawdzono Brown & Jennings (1989), Blume–Easley–O'Hara (1994), Marshall–Cahan–Cahan (2008) ani Kwon–Kish (2002).
