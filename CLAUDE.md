# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

**Fundamenta — the user's own investment method** (user, Dec 2026, scanned pp. 221–252 of the book chapter „Inwestowanie aktywne w praktyce”, pp. 224–225 missing:
„to czym się kieruje ja sam … analiza spółek ma być dokładnie jak w pdf … Przepisz całkowicie aplikację … z pełną wizualizacją każdego kroku”; „nasz święty
gral” — do NOT replace it with backtest-driven rules or other authors' methods). A static site (`docs/`, GitHub Pages) for GPW (WIG20 + mWIG40 + sWIG80) and ALL US stocks
with market cap ≥ 2 bn USD, ALL sectors, no listing-age filter (user, Dec 2026: „nie wykluczaj sektorów, autor ich nie wyklucza”, „wszystkie stare zasady nie z pdf usuń” → removed the old app's sector exclusion and ≥ 5 years listing filter from `spolki.wybierz` / `buduj` and `gpw.py`; younger stocks simply lack the 5Y scanner data; user, Dec 2026: „dlaczego z USA bierzemy tylko 500 a nie po kapitalizacji jak w filtrze”
→ first ≥ 8 bn, ~650 stocks; then „w usa od mid cap czyli 2 mld USD” → `MIN_MCAP_M` 2 000, `PROGI` USA kapitalizacja 2e9, scanner thresholds key `fundamenta_progi_v4`), refreshed weekly. Universe: `spolki.nasdaq_lista` (api.nasdaq.com screener, all NYSE / Nasdaq / AMEX listings; `nie_akcja` drops notes / debentures / bonds, preferred, warrants, rights, units by name — user, Dec 2026: „wyrzuć obligacje” after BIPJ reached the krótka lista; ADRs and LP common units stay; flagged tickers are also removed from the card fallback rows, 32 cards deleted) +
`dolacz_nasdaq` adds stocks ≥ `MIN_MCAP_M` missing from Finviz / the card fallback (one ticker per SEC CIK, only tickers with a CIK); their sector, industry and
forward P/E come from yfinance (`profil_yf`, cache `<T>.pr.json`, `YF_SEKTORY` maps „Financial Services” → „Financial”) because Nasdaq sectors are unreliable
(Visa = Consumer Discretionary, NUE = Industrials). New stocks have no Finviz EPS-5Y forecast → growth from history (like GPW). The earlier apps (Buffett/Lynch verdict, 5-stage `strategia.py`) are in git history and
`archive/strategia-5-etapow-2026-12/`. The repo and the Python package `momentum/` keep the old name. `research/` stays (old backtests, not used by the method).
Informational only, not investment advice. Code comments, UI and CLI messages are in Polish; keep that convention.

## Method (`momentum/metoda.py` = JS `docs/js/metoda.js`, keep both in sync; tests `tests/test_metoda.py`, `tests/js/metoda.test.js`)

8 steps (7 from pp. 221–252 + „Sprawozdania” from the next chapter pp. 255–266, user: „sprawdź jak analizować sprawozdania finansowe”; the author's split, user Dec 2026: PDFs 3–4 = how to pick and sell stocks (verdict), PDF 5 = how to read statements (step 3, informational)):
1. **Skaner** (MyFund, pp. 226–228): revenue per share 5Y CAGR, EBIT per share 5Y CAGR, market cap, years with dividends. CAGR „Okres: ostatni kwartał” like MyFund: sum of the last 4 quarters vs 4 quarters 5 years earlier (`metoda.skaner_cagr` / `_na_akcje_ttm`, hist.q[1] revenue, hist.q[6] EBIT; per share with hist.ltm[5] / hist.y[8]); fiscal years only when quarters 5 years back are missing (user, Dec 2026: „autor … jego musimy się trzymać co do słowa”; TTM matched the book's p. 229 table better: MNC 17.4 = 17.4, ATR 32.6 = 32.6). Loss 5 years ago and profit now → CAGR from the first profitable year after the last loss (≥ 2 years,
   `_od_zysku`, source „od_zysku:N”; user, Dec 2026: „liczyć od pierwszego zysku”); missing value → `powod_braku` text (too short history / no EBIT for years /
   loss) „możesz uzupełnić z AI”. EBIT gaps: `ocena.ebit_zastepczy` — no operating-income line in the last 6 periods → whole series = pretax (Financial sector;
   user: banks „zysk przed opodatkowaniem”) or pretax + |interest| (others), `m.ebit_zr`, noted in the check (takes effect after the „Dane spółek” run). „Uzupełnij
   z AI” (card step 1 box `#uzup`, `RAPORT.braki` / `promptUzupelnienia` / `znajdzDane` / `uzupelnij`; localStorage `fundamenta_uzupelnienia_v1` {ID: {odp:
   [{model, data, ai}]}}): AI fills ONLY empty hist.y cells (rev, EBIT, NI, buybacks, dividends, shares; rows ± 20 days) and prepends missing earlier years,
   multi-model median, our values win (> 5 % differences listed), `k.uzupelnienia_ai`, method recomputed with SILNIK; the scanner recomputes those rows
   (`uzupelnijWiersze`, badge „uzup. z AI”); all only in the user's browser. Micro-prompts (user, Dec 2026: „przy każdym wskaźniku brakującym daj mikro
   prompt do sprawdzenia … np. Okta nie ma EBIT”): `details.mikro` under every step-1 / step-2 check with status „brak” or empty cells in its fields
   (`RAPORT.MIKRO` check → hist.y fields, `brakiMikro`, `promptMikro` = only those fields for the last 6 FY + missing earlier years, our values to check
   against, the matching `definicje` lines); answers go to the same `fundamenta_uzupelnienia_v1` list as model „<model> · <check>”; the same gap at
   several checks → full prompt once, then a link (`mikroPokazane`); gaps are read from the filled card K. When the numbers are complete (OKTA: GAAP
   operating loss until FY2025, not missing data) the box says AI will most likely only confirm them. The prompt explains HOW we compute and the exact definitions (user, Dec 2026: „model AI musi wiedzieć, co przygotować i jak liczymy, bo
   tak to będą inne dane niż my mamy”): `RAPORT.definicje(rynek, {ebit, przych})` (also in `czescDane`) = what the numbers feed (5Y per-share CAGR, years up,
   margin, payout years), one definition for all years, exact FY end date, revenue / EBIT as reported (us-gaap tags, biznesradar names; bank / pretax variants
   from `m.przych_zr` / `m.ebit_zr`), NI to parent, gross buybacks and common dividends from cash flow, shares = OUTSTANDING at FY end in today's shares after
   splits (= hist.y[8], NOT weighted diluted), figures from that year's annual report; the model must restate the years we have and adjust its definition when
   > 5 % off (`uwagi`). `PROGI`: GPW = book (7 % / 7 % /
   300 mln zł / 4 years dividend); USA = ours (10 % / 10 % / 2 bn USD / 4 years dividend OR buyback; a buyback year counts only if shares now ≤ shares before that year × 1.01
   (`SKUP_TOLERANCJA`; user, Dec 2026: „jeżeli spółka nie wypłaca dywidend może sprawdzić historię skupu akcji” — buybacks that only offset issuance, e.g.
   GMED / AMD acquisitions for stock, do not count; note in the skaner check `o`). Thresholds editable in the scanner (localStorage
   `fundamenta_progi_v4`). GPW has no historical share counts → totals, flagged. Payout years also count the current, not yet closed year from
   `hist.ltm` when it ends ≥ 270 days after the last FY and had a payout (`_z_biezacym_rokiem`; MyFund in the book counts it — DIG / VRC 4 years on p. 229).
2. **Historia**: regular growth = revenue (and separately EBIT) up in ≥ 4 of the last 5 years (`REGULARNY`); operating leverage = EBIT margin now > 5 years ago. An operating loss in the
   window = „nie”, unless ≥ `LATA_PO_STRACIE` (4) profitable years follow the last loss → EBIT regularity counted from the first profitable year after it (user,
   Dec 2026: „ta strata blokuje dobre spółki … liczenie od ostatniego dodatniego i rosnące jest spoko”; USA +20 spełnia, e.g. HLT, DAL, EXPE after COVID).
2b. **Sprawozdania** (card step 3, `metoda.sprawozdania`, INFORMATIONAL — never changes the verdict; book: „żaden wskaźnik finansowy nie myśli za
   inwestora”): income-statement cascade of the last FY (revenue → EBIT → net income), CFO vs net income (5-year sum ÷ ≥ 1 ok, ≥ 0.8 część — our thresholds),
   CFO up ≥ 4 of 5 years, FCF = CFO − CapEx (negative = „do sprawdzenia”, not bad), liabilities ÷ equity (< 1 ok, ≥ 2 nie — book „dwa–trzy razy”),
   current ratio > 1, payouts vs FCF (`wyplaty_fcf`, user: „wiedzieć czy skup jest za fcf czy za kredyt”: 5-year buybacks + dividends
   (hist.y cols 6 / 7) ≤ 5-year FCF ok; larger and debt (hist.q[5] at FY ends ±100 days, else total liabilities) up ≥ half the gap nie; else czesc;
   value [W, F, Δdebt]). Data `hist.fin` rows [end, ocf, capex, assets, eq, aobr, lc, nal, cash, zob] built by `metoda.wiersze_fin` in `ocena.metryki`
   (SEC tags AssetsCurrent / AccountsReceivableNetCurrent, IFRS CurrentAssets / CurrentTradeReceivables, SEC cache v11) and `gpw.karty`
   (biznesradar BalanceCurrentAssets / BalanceCurrentReceivables, br cache v4); GPW banks (user, Dec 2026: „wynik odsetkowy plus prowizyjny”): no IncomeRevenues → `gpw.bank_br`: revenue = IncomeNetIntrestIncome + IncomeNetFeeExpense, EBIT = IncomeBeforTaxProfit (annual and quarterly), br cache v7, `m.przych_zr` „bank” (`metoda.PRZYCH_ZR` = JS, text in the skaner check) + `m.ebit_zr` „przed_pod”; fallbacks m.ocf_net_income, m.de, m.cr; list row `fz` = statuses.
3. **Kurs** (s. 222–223; numbers agreed with the user, Dec 2026 — the author gives none): `metoda.kurs` + `trend_kursu` = worst of: long trend (price above 3 AND 5 years ago), fall (price below 9 weeks ago and drawdown from 52-week high > `SPADEK_SIGMA` 1 × median 26-week annualised volatility; vs the stock's index from `momentum/indeksy.py` → `docs/data/indeksy.json`: GPW WIG20/mWIG40/sWIG80 via Beta TR ETFs (yfinance has no Polish index history, stooq blocks bots), USA SPY; index < −10 % = spokój → „nie”, korekta −10…−20 % / bessa < −20 % and ≥ 10 % down for > 9 weeks → „ok” if the stock's fall ÷ its volatility ≤ the index's, else „czesc”), volatility now > `ZM_ODSTAJE` 1.5 × its median → „czesc” unless the index is equally volatile. Card: monthly price + index rescaled to the stock's first price (log scale when > 8×), volatility chart with median and 1.5×. `rynek_r1` (market median 12 m) kept only as info.
4. **Biznes** (user ticks, `fundamenta_analiza_v1`): growing market, monopoly / oligopoly, foreign expansion / far ceiling, recurring revenue, moat, room to grow,
   operating leverage (auto), understanding, management delivers, not cyclical; ONE LLM prompt `AI.prompt` (`docs/js/ai.js`, tests `tests/js/ai.test.js`; user, Dec 2026: „wszystkie pytania z etapu 5 … prompt AI do wygenerowania JSON-a … poproś o samego JSON-a … te, które są na 100 % do potwierdzenia, automatycznie akceptuj”) asks for JSON ONLY: all 10 step-5 questions (`PYT_AI`, each {ocena tak / częściowo / nie / nie wiem, uzasadnienie, pewnosc wysoka / średnia / niska, zrodla}), the 4 risks of step 6 (with pewnosc), model_biznesowy, czynniki, segments, SWOT, KPIs, management promises, 3–5-year growth, prognoza_zysku (forecast net profit / growth with source) — only what is NOT in financial statements. The checkbox list is gone: pasted JSON (`ai`, `ai_data`, `ai_kw`) → `AI.zastosuj` auto-accepts ONLY a clear „nie” with pewnosc wysoka (`my.d[k] = "auto"`; user, Dec 2026, NVDA / Alphabet 10/10 → models are too generous for famous stocks, so every „tak” waits for the user's ✓; old auto „tak” migrate back to the tiles in `moje()` and count as undecided via `AI.rozstrzygniecie`), risks auto with any rating (`my.rd`), never „model” / „czynniki” (`RECZNE`, the user's own understanding) and never overrides the user's decisions (`"ja"`; old ticks migrate to „ja”); everything else = „Do Twojej decyzji” tiles (✓ Potwierdzam / ½ Częściowo (t[k] = 0.5) / ✕ Nie, the AI's answer highlighted `.sugestia`; before, ✓ on a „częściowo” answer counted as a full point), decided ones in „Rozstrzygnięte” (zmień); soft score „Ocena miękka (Twoje ✓)” = `AI.punkty(n, my)`: ONLY decisions count (✓ 1, ½ ½, ✕ / auto „nie” / undecided 0), with the AI's proposal (tak 1, częściowo ½) shown next to it (`pk.ai`); the prompt asks for strict grading (evidence for every „tak”, „Przeciw: …” in every answer, a typical good company has 5–7 „tak” of 10, cyclical industries listed); a copied template („tak | częściowo | …”) = „nie wiem” / no certainty; several models (user, Dec 2026: „zrób też agregację kilku modeli dla analizy miękkiej”): first answer = `ai` (textarea), more = `ai_inne` [{model, data, kw, ai}] (only those with kw = `ai_kw` count; older are listed as pominięte), `AI.odpowiedzi` → `AI.agreguj` → `AI.dane(wpis)` used everywhere instead of parsing `ai` (stan, ryzykaWpisu, card): per question a vote weighted by pewnosc (3 / 2 / 1), ties → fewer points, pewnosc wysoka only when unanimous and every model wysoka (so auto „nie” needs all models), `glosy` + `zgoda` shown on the tiles, risks tie → worse, lists merged, numbers = median; prompt asks for `"model"`; badge „· n mod.”; segment bar, risks (Przyjmij), forecast („Użyj w wycenie” → `my.wycena`), SWOT, promises (copy to the journal), KPIs — never the verdict. User, Dec 2026: „jeżeli nie mamy analizy miękkiej … ocena jest niepotwierdzona” and „ocena miękka resetuje się co kwartał, kiedy są konferencje zarządu” → `AI.stan(wpis, kw)`: brak (❔ Niepotwierdzona) / stara (⟳ Do odświeżenia: the data now has a quarter end newer than `ai_kw` = last hist.q end when the answer was saved; fallback `ai_data`) / ok (✓ AI x/10, „· n?” = questions waiting); shown under the verdict in the scanner (non-odrzuć rows, list field `kw` = `metoda.ostatni_kwartal`), in the card header and the step map; the prompt + JSON box is collapsed (`<details>`) while the answer is current.
   Price vs weak fundamentals (user, Dec 2026, Moderna: „cena rośnie jak szalona, a fundamenty są bardzo słabe … co rynek widzi, czego fundamenty nie
   widzą”): `AI.rozjazd(k.metoda)` = 12-month price change ≥ `ROZJAZD.r1` (+50 %, ours) and werdykt „odrzuć” → `AI.czescMiekka(rz)` / `AI.prompt(opis, rz)`
   add the question + field `kurs_vs_fundamenty` {co_widzi_rynek, charakter (zmiana biznesu / oczekiwania / przejęcie / sentyment / odbicie,
   `AI.CHARAKTER`), katalizatory [{data, zdarzenie}], co_musi_sie_stac, czy_uzasadnione, sygnaly_ostrzegawcze, pewnosc, zrodla}; `normalizuj` → `n.kurs`
   (list, each model separately, no vote); card: note in the Kurs step (`kursRozjazdHTML`) and block `#ai-kurs` in step 5 (`kursAIHTML`); the Analiza
   prompt asks too. Never changes the verdict. ~229 USA / 16 GPW stocks trigger it. Top 10 by 6-month return (user, Dec 2026: „sortuję po zwrocie z 6 msc …
   dla top 10 osobna lista do sprawdzenia przez AI … może mamy okazję, a fundamenty jeszcze nie nadążyły”): `kurs.r6` (26 weeks, metoda.py = silnik.js, list
   field `r6`, scanner column „Kurs 6 m” sortable), Analiza sections `#prz-mom-usa` and `#prz-mom-gpw` (separate lists — user: „dla GPW też zrób taką listę, ale osobno”; shared option „tylko odrzucone”, localStorage
   `fundamenta_przeglad_mom_v1`; rows treated as not owned, not added to the obs list), `AI.rozjazd(o, wymus = true)` for them (question asked whatever the
   verdict, also asks `okazja` {ocena, uzasadnienie} = early real improvement before results show it); the table shows the AI's charakter + okazja (`AI.kursy`). No repeated soft analysis (user, Dec 2026: „bez sensu analizować akcję, która już była przeanalizowana jak Allegro”): when `AI.stan` is ok,
   the Analiza detail asks only about the price — `AI.czescMiekka(rz, true)` (kurs part only, `tylkoKurs`) in the full prompt and the short `AI.promptKurs(opis, rz)`
   (box `.prz-miekka` „Analiza miękka i co widzi rynek”, `#prz-kurs-*`, default for mom rows; the full „czy kupić” prompt collapsed); a kurs-only answer (no
   „oceny”, `AI.znajdzJSON(t, false, "kurs_vs_fundamenty")`) goes to `wpis.ai_kurs` [{model, data, kw, ai}] via `AI.dodajOdpowiedz` without touching ai / decisions;
   `AI.kursy(wpis)` = main answers + ai_kurs, newest per model (also `AI.dane().kurs`); shared renderer `AI.kursKarty(l, esc, zrodla, kurs, dzis)` (card + Analiza); usunModel / resetuj clear ai_kurs.
   Clearer answer (user, Dec 2026: „jaśniej pokazać powody wzrostu … kiedy sprawdzić raporty … gdzie rynek daje cel”): the kurs part also asks
   `powody_wzrostu` [{powod, data, wplyw, widac_w_wynikach}], `cel_rynku` {srednia, niska, wysoka, waluta, liczba_analitykow, data, zrodlo, co_zaklada_cena}
   and `kiedy_sprawdzic` [{data, zdarzenie, na_co_patrzec, data_pewna}] → `n.kurs[i].powody / cel / terminy`; the card shows three boxes „Dlaczego rośnie” /
   „Gdzie rynek daje cel” (% vs price) / „Kiedy sprawdzić” (past dates greyed, nearest marked); `AI.kursSkrot` → the top-10 table shows the first reason,
   target and the next date.
   Sentiment (user, Dec 2026: „mały nacisk dajemy na ocenę sentymentu … Moderna, szczepionka na czerniaka … czemu tego nie wykorzystać i zarobić
   trochę na mniejszej pozycji?”): every soft prompt (full and kurs-only) asks `sentyment` {nastawienie, newsy [{data, news, znaczenie przełomowe /
   istotne / marginalne, wplyw_na_przychody, potwierdzone, zrodlo}], czy_w_cenie, jak_dlugo, podsumowanie, pewnosc} with an explicit news search of the
   last 6 months → `n.sentyment`, `AI.sentymenty(wpis)` (per model, ai_kurs included, newest per model; also `AI.dane().sentyment`), `AI.sentymentHTML`
   (card step 5 above „Co widzi rynek”, Analiza `.prz-miekka`, mom table nastawienie). The kurs part also asks `obserwuj` {decyzja obserwuj / nie,
   uzasadnienie} → `x.obs`, fourth box „Obserwować?” in `kursKarty` (user, Dec 2026: position count, size and exits are HIS decisions — the app and the
   prompt never propose them; old answers with `pozycja_spekulacyjna.warto` are read as obserwuj / nie). OUTSIDE the book method, informational, never the verdict (stages 119 / 120 did not confirm a
   momentum edge). AI fill-in `uwagi` per year → `k.uzupelnienia_ai.uwagi` [[koniec, model, text]], listed in the step-1 box (`.uz-uwagi`).
   Two scanner lists (user, Dec 2026: „dwie osobne listy potwierdzone po AI i niepotwierdzone … najlepsze z sumarycznych punktów fundamentalnych + AI”):
   `#potw` / `#lista-ai` = stocks with a current soft analysis (`AI.stan` ok), ignoring the verdict filter, ranked by `razem` = `M.punkty` (max 17) + soft
   score `AI.punkty(n, my)` (max 10; only the user's decisions count, see step 4), ties by valuation; the
   main table shows the rest (no analysis or stale). Step-6 risks are MARKERS ONLY, never points / ranking (user: „same znaczniki bez ingerencji w ranking …
   może trzeba poczekać z zakupem do wyjaśnienia sprawy”): `AI.ryzykaWpisu` (the user's / auto risk rating, else the AI answer) → `AI.znacznikRyzyk`
   ⚠ ryzyko trwałe / ⏳ ryzyko przejściowe in both scanner lists and the card header (`#ryzyka-nag`).
   Archive (user, Dec 2026: „jak usunąć przeanalizowaną spółkę … Allegro … archiwizowania lepiej, żebym mógł wrócić”): wpis field `archiwum` (date);
   🗄 button in `#lista-ai` rows and „🗄 Do archiwum / ↩ Przywróć do rankingu” next to `#ai-reset` on the card; archived stocks leave the ranking and the
   main table (search still finds them) and are listed in `<details id="archiwum">` (`#lista-arch`: ↩ Przywróć, „Usuń analizę” = `AI.resetuj(w, true)`);
   the analysis itself is kept; the „Niepotwierdzone” heading is `#niepotw-h` outside `#potw`.
5. **Ryzyka**: foreign competitor, regulation, FX, image scandal — nie dotyczy / przejściowe / trwałe.
   Prompt (user, Dec 2026: „ryzyko zawsze jest, prompt źle działa” — in the user's data 41 of 41 answers had „konkurent: przejściowe”): default „nie dotyczy”, a general / theoretical risk is not a risk, „przejściowe” / „trwałe” need a concrete dated fact with scale (% of revenue / margin) and source, typical company 0–1 risks. Old answers are not recomputed — re-ask to get the stricter ratings.
6. **Wycena**: C/Z = market cap ÷ forecast net profit; growth % ÷ C/Z → labels ≥ 1.5 bardzo tanio, ≥ 1.1 atrakcyjnie, ≥ 0.8 odpowiednio, > 0.5 raczej drogo,
   else drogo (our bands). Profit: NI TTM on both markets until an AI forecast / the user's value (Yahoo forward P/E dropped Dec 2026); NI > EBIT → EBIT × (1 − 19 / 21 %). Growth: USA EPS next 5Y, GPW min(revenue, EBIT CAGR),
   clipped 0–30 % (p. 246 top example; user, Dec 2026: „jeżeli ten limit przeszkadza to zdejmij” — no cap gave TGTX 413 %, INTC 92 % „bardzo tanio”). Payback table (p. 248), ±30 % channel around fair value = EPS × growth %. All editable on the card.
7. **Sprzedaż** (row `sz` = statuses): 3+ of the last 4 quarters with revenue or EBIT y/y < 0 (`nie_dowozi`; EBIT not net income — p. 259–260 „zysk netto spadł, to sprzedaję” mógłby być błędem; NI only when no quarterly EBIT; hist.q[6] = quarterly EBIT: SEC `op`, biznesradar `qIncomeEBIT` br cache v6, 40 quarters); valuation ahead ≥ 3 years even at growth × 1.25 (`przewartosciowanie`).
Krótka lista (user, Dec 2026: „189 spółek … max chcę mieć ok 20”, then after re-reading the scans pp. 221–266: „to co da się policzyć z raportów … daj do filtrów jak robiłeś w kafelkach. Krok po kroku odsiewaj … to co są pytaniami … przekażemy AI”): `metoda.krotka` = JS `M.krotka` = every MEASURABLE book guideline in order (`KROTKA`): `spelnia` → `dzwignia` (h[2] ok, p. 222) → `dlug` (fz[3] ≠ nie: liabilities ÷ equity < 2, p. 265) → `plynnosc` (fz[4] ≠ nie: current ratio > 1, p. 266) → `dowozi` (sz[0] ≠ nie, pp. 236, 249–250) → `bez_przewart` (sz[1] ≠ nie, pp. 248, 250); „brak” / „nd” never filter. User's choices: CFO checks (zysk_gotowka, cfo_rosnie) and FCF stay FLAGS for the AI prompt (`flagiTwarde`; book „warto sprawdzić”, Synektik — bought by the author — has CFO < NI); valuation label does NOT filter (book „za jakość trzeba płacić”), only overvaluation; revenue 5 of 5 = point (`metoda.rok_po_roku` / `M.rokPoRoku`), not a filter. ~42 USA / 4 GPW (DVL, SNT, VOX, VRC); too many → user raises the scanner thresholds. one share class per company name (`oznacz_krotka`,
list field `kl`); scanner default filter „Krótka lista do analizy” (`fundamenta_filtr_wd`), second funnel `#lejek2`; every funnel tile is a button that filters the table to that stage (`wybierzKafel`, `KAFLE`; user: „daj mi wybierać te kafelki”); the thresholds and both funnels sit in a collapsible panel `<details id="filtry">` (user, Dec 2026: „filtry kafelkowe … w panelu filtry do minimalizacji”; state `fundamenta_filtry_panel`, a device setting in `KOPIA.USTAWIENIA`, collapsed by default on phones; summary `#filtr-akt` shows the active filter); the main table renders 150 rows at a time (`LIMIT_WIERSZY`, button `#wiecej` „Pokaż kolejne”, reset on any filter / sort change; user, Dec 2026: „Jak wybieram wszystkie spółki to strona się zawiesza” — ~2000 rows froze the phone); the search box `#q` searches ALL stocks — tile / verdict / sector / index / watchlist filters are skipped while it has text, exact ticker first (user: „jak wpisuję MU, a mam krótką listę, to mi nie wyszukuje”); card box
`.krotka` (uses the user's own valuation inputs). Texts in index.html, metoda.html and the card box („ⓘ wytyczne z książki”).
Scanner order „od najlepszej do najgorszej” (user, Dec 2026: „firmy spełniające jak najwięcej warunków powinny być na górze … pierwszeństwo z taniej lub
godziwej wyceny”): column „Warunki” = JS `M.punkty` (count of the book's conditions; user tried 0 / 1, then: „jednak twoje jest lepsze” → ✓ 1, ◐ ½, ✕ / brak 0: skaner 4 + historia 4 + revenue 5 of 5 + sprawozdania 6 +
2 − sell signals + ROCE ≥ 25 % (`ROCE_MIN`, 7th sprawozdania check `roce`, fz[6]; user, Dec 2026: „dodaj ROCE >= 25 do naszych kryteriów” → chosen as a POINT, not a short-list filter; m.roce, else last FY EBIT ÷ (assets − current liabilities); financial sector „nd”; not in `flagiTwarde`), `PUNKTY_MAX` 18, valuation NOT included). ROIC and ROE = `AI.PYT_WLASNE` (user: „ROIC do sprawdzenia przeze mnie jako wartość czy akceptuję i ROE też”): not asked to the AI, card step 5 tiles with the last 6 FY values (`zwroty()`: ROE = NI ÷ equity, ROIC = EBIT × (1 − 21 % / 19 % GPW) ÷ (equity + debt hist.q[5] ±100 days − cash)), no threshold, ✓ Akceptuję / ½ / ✕ → `AI.PYT_DECYZJE` (12) in `AI.punkty`, soft score max 12, scanner „Razem” max 30 → default sort `pk` (`fundamenta_sort_v4`): points desc, then valuation label, then growth ÷ C/Z (`st`).
Werdykt: `spelnia` = scanner 4/4 + both regularity ok + price trend not `nie`; `obserwuj` = scanner ≥ 3 and no `nie` / `brak` in regularity; else `odrzuc`.
`metoda.przelicz` (called at the end of `spolki.py` and `gpw.py`, or `python -m momentum.metoda docs/data`) writes `k["metoda"]` into every card and rewrites
`lista.json` / `gpw.json` rows (`t, n, s, i, ind, mc, cena, wd, sk[], h[], rev, ebit, wyp, cz, wz, et, sp, r1, wr[], we[]`).

## Data (`spolki.py`, `momentum/fundamenty.py`, `momentum/ocena.py`)

`python spolki.py [--top 500] [--cache DIR] [--out docs/data]`:
1. Finviz screener `cap_largeover`, views 111 / 121 / 161, all pages (SSR JSON, `ssr_rows`) → 500 largest by `marketCap` (Finviz units: marketCap in
   millions, percentages in %); 403 / 429 / 503 → wait 60 / 180 / 420 s and retry. Finviz then BLOCKED GitHub runners for good (Nov 2026, 403 on every retry) → fallback `finviz_z_kart`: Finviz-shaped rows rebuilt from the last cards `docs/data/spolki/*.json` (same 500 stocks; forward EPS growth, margins, ROE, ratios from the last real Finviz read, date `fv_data` kept in cards and lista.json, shown on the list), `aktualizuj_ceny` rescales price, market cap, P/E, forward P/E, P/S, P/B, P/C, P/FCF and dividend yield with the latest yfinance close; SEC statements and prices refresh normally. < 400 rows = nothing written.
2. SEC: CIK from `company_tickers.json`, companyfacts per ticker (4 threads, `SEC_UA` env / secret) → `fundamenty.wyciag`: for every key ALL tags of its
   list are kept ({tag: rows}) and `polacz` picks, per date, the first tag that has a value (companies switch tags, e.g. Revenues →
   RevenueFromContract…; NVDA's marketable securities tag stopped). Quarters (`kwartalne`): 3-month values plus differences of cumulative values of the
   same fiscal year (Q4 = FY − 9M; quarterly cash flow from YTD; missing Q1 = 6M − Q2, e.g. ALNY 2026); first filing wins (no restatements). Debt (`dlug`): non-current + current + short-term
   borrowings + commercial paper, fallback LongTermDebt. Foreign filers: other reporting currencies (ASML EUR in us-gaap) and IFRS (`ifrs-full`, `TAGI_IFRS`, annual only) are read in the reporting currency (`waluta`) and converted with one current yfinance FX rate (`kursy`, `przelicz`: growth stays as in local currency); SEC data whose latest revenue is > 550 days old is ignored (TM / HMC stopped XBRL); the rest (no SEC filings, e.g. SKHY) → Finviz fallbacks
   (sales / EPS 5Y growth, FCF = mcap / P/FCF, cash = mcap / P/C, debt = D/E × mcap / P/B, revenue = mcap / P/S). Cash = max(SEC cash + short-term
   investments, Finviz mcap / P/C when > 1.2× SEC). < 70 % of tickers with SEC revenue = nothing written.
3. yfinance weekly closes, 5 years (adjusted) → price chart and 1W / 1M / 1Y / 5Y returns.
4. `ocena.metryki` (growth 1Y / 3Y / 5Y TTM, quarter y/y, years with revenue > 10 % of last 5, margins / ROE / ROA / ROIC from Finviz, ROCE = operating
   income TTM / (assets − current liabilities), ROE now (SEC) vs 3 years ago (`roe_wcz`; younger: earliest available ≥ 1 year, `roe_wcz_lat`; user: „ROE wyższe niż 3 lata temu lub tyle ile jest”), FCF TTM and margin, net cash, PEG = P/E ÷ (100 × Finviz EPS next 5Y));
   `oceny` = percentile of each metric among **all 500 stocks** (stage 77, user: „zamień odniesienie do wszystkich 500 spółek”; IC 5Y 0.066 vs 0.039 in-sector; `percentyle(grupa=None)`), group score = mean × 10 with a missing metric counted as 0.5 (`BRAK`, neutral; user: missing data inflated scores, e.g. RDDT growth 9.7 from 4 of 7 metrics); `mediany` = medians of all 500 stocks shown under every metric on the card (`med500`; user, later: „odwołanie do innych akcji, nie do sektorów”): Wzrost (growth), Siła (strength), Wycena (value; high =
   cheap), Ogólna since stage 118 = QUALITY: `ocena.OGOLNA` = Siła components + `bf_sga_gp` (−) + `bf_capex_ni` (−), mean percentile × 10, missing 0.5 (user: „musimy
   zmienić scoring … źle pokazuje ogólny score” → test: IC 60 m 0.20 vs 0.11 for the old 0.4 / 0.35 / 0.25 in the 2018–23 holdout, top-20 portfolio 18.8 % vs 16.1 %);
   growth and value still computed and shown, not in Ogólna; JS `W.OGOLNA`, `W.ocenyZ(pct, gpw)`; GPW: same Ogólna (`gpw.OGOLNA`, user: „dlaczego dla GPW nie ma tego samego?”) — biznesradar IncomeDistributionExpenses + IncomeAdministrativExpenses ÷ (revenue − IncomeCostOfSales), capex ÷ net income 3 FY; SG&A 0 = comparative-variant report → missing (16 of 94), br cache v2 (`_v`); the list = top 500 by market cap among stocks LISTED ≥ 5 YEARS (`notowana_5_lat`: first weekly price ≤ today − 4.9 y; no prices → SEC revenue 5 years back) — `buduj` walks the market-cap ranking (main fetches top + 200 candidates) until 500 qualify (user, Nov 2026: „top 500 po kapitalizacji, które są minimum 5 lat na rynku”; replaced the earlier young-company growth from available years); `rozklady` → `docs/data/sektory.json` (sorted sector values per metric) so the card can recompute scores from values the user types in for missing metrics (`W.percentyl`, `W.ocenyZ`, localStorage `fundamenta_wlasne`, ✎ on the list); stage 76 added `zysk_lata` (years with net income TTM up, of 5; Wzrost) and `akcje_3l` (share count change 3 years, split-adjusted with yfinance splits from `ceny`, less = better; Siła); stage 79 (unbiased search, ~60 features) added `capex_przych` (capex TTM / revenue) and `kapital_3l` (equity CAGR 3 years), both less = better, in Siła; ROIC (own: operating income TTM × 0.79 ÷ (equity + debt − cash), Finviz ROI kept as `roic_fv`) added to Siła (user: „ROIC stabilizuje zysk”; stage 87: steadier profits, not higher returns) with display-only `zysk_dodatni_lata` and `zmiennosc_zysku` — the first two passed the pre-registered rule; stage 76 also found the overall score weak (IC 0.02), Siła strongest, sector-relative growth ~0; `typy` = Lynch categories by own rules with fit 0–100; `strategie` = checklists
   from research: **7/7 (niskie ryzyko)** (the Hello-Stocks-style screen, stage 67–68: rev 5Y > +50 %, rev and earnings 1Y > 5 %, ROE > 15 %, D/E 0–1,
   FCF > 0, PEG 0–2 (user: „daj te 7/7 kryteriów PEG do 2”; research stages 67–68 used 0–1); excluded sectors Financial, Basic Materials, Energy, Utilities, Real Estate), **Jakość (7 kryteriów)** (stages 74–75: rev 5Y CAGR > 8 %,
   D/E 0–1, FCF > 0, ROE > 15 %, ROA > 10 %, ROE above 3 years ago, ROCE > 15 %), **Konsekwentny wzrost** (rev > 10 % in ≥ 3 of 5 years, D/E < 1, FCF > 0). Video-derived (user pasted 4 HelloStocks transcripts, Nov 2026): **Zyskowność (4 kryteria)** (ROE > 15 %, ROA > 10 %, ROE above 3 years ago, ROCE ≥ 30 %) and **Przepływy pieniężne (4 kryteria)** (OCF ≥ 30 % of debt, capex < 35 % of OCF, net buybacks 12 m > 2 % of mcap — SEC tags PaymentsForRepurchaseOfCommonStock / ProceedsFromIssuanceOfCommonStock, cache v4 — FCF > 12 % of assets); `ostrzezenia` (growth-forecast realism: EPS forecast ≥ 15 % with 5Y revenue < 5 %, cyclical with forecast > 25 %, top-30 with > 30 %, one-off profit jump, base rate `baza_wzrostu` < 15 %) → ❗ block on the card, `ow` count in lista; `CENA_TYPU` (good PEG by Lynch type, texts updated with stage 86 results) in the PEG panel; `rampa_capex` warning (capex ≥ 2× in 2 years, ≥ 5 % of revenue, OCF 2 years ago < 3× capex → median ~0 % in 5 years, stage 86). Stage 86 tested every testable claim from the 4 videos (research/wyniki/r111_etap86.md); stage 87 the next 4 (acceleration `przysp` — slope of 5 yearly revenue growths — in the Wzrost score as „Tempo przychodów” (user: „przyspieszenie wzrostu przychodów też jest istotne”), warning „kurs −40 % od szczytu, a P/E w górnej 1/3” via `od_maks_12m` / `pe_gorna_tercyla` from weekly prices in `buduj`). **Duży zwycięzca (10+ lat)** (user's category: mcap ≥ 100 bn, revenue up in ≥ 8 of 10 fiscal years (`przych_lata_wzrostu_10`) and ≥ 2× in 10 years (`przych_10l`), ROE > 15 %, FCF > 0, D/E < 1; PEG 1–2 = fair price via `CENA_TYPU`, takes precedence in the PEG panel; badge 🏛 + list filter) and 💰 `dywidenda_stabilna` (dividends paid in each of last 5 FY, no cut > 20 %; SEC PaymentsOfDividends[CommonStock] / IFRS DividendsPaid…, cache v5; `dw` in lista, filter). **Buffett (8 reguł)** (user, Nov 2026: „dodaj do aplikacji to co działa z książki Buffetta”, then „Buffett … jego zdanie jest ważniejsze niż jakieś backtesty” → ALL 8 book rules incl. interest < 15 % of operating income `bf_ods` and EPS up ≥ 9 of 10 years `bf_eps_lata` / `bf_eps_n` (shorter history: at most one down year); `ocena.buffett` from fiscal years → `bf_gm` / `bf_nm` (lower of 2 FY), `bf_eps_zysk` (net income ÷ split-adjusted shares hist.y[8], up to 11 FY), `bf_de` = Liabilities ÷ (equity + |treasury|) at FY end, `bf_dlug_lat` = long-term debt ÷ FY net income (no debt tags and Finviz D/E 0 → 0), `bf_capex_ni` (3 FY sums), `bf_sga_gp` (SG&A or selling + G&A ÷ gross profit; gross profit = revenue − cost of revenue when no GrossProfit tag); loss / negative equity = `BRAK_BF` 99 → „strata” / „ujemny kapitał”; SEC tags sga / sm / ga / koszt / zob / pasywa / skarb / dlug_dl (incl. SeniorNotes), cache v8; GOOGL pre-2022 per-class shares → no EPS rule) and badge 🏰 „Przewaga Buffetta” (`ocena.buffett3` = net margin > 20 % + debt ≤ 4× NI + SG&A < 30 %, `bf` in lista, `W.buffettM`, list filter `#buf`, card header). Badge „✔ Jakość 7/7” (`W.jakosc77`) on the list, card header and a list filter checkbox (user: „daj znacznik jakości … te co spełniają 7/7”; stage 83: best buy screen).
5. Valuation: PEG scenarios growth × 0.67 / 1 / 1.26; DCF (`ocena.dcf` = JS `W.dcf`, same numbers, tested in both): revenue TTM grows g for `lata` (5)
   years, then fades linearly to tg over 5 years, FCF = revenue × margin, terminal FCF × (1 + tg) / (r − tg), (PV + cash − debt) / shares. Defaults
   (`dcf_domyslne`): g = min(revenue 3Y CAGR, EPS next 5Y) clipped 0–25 %; margin = median of TTM and last 5 annual FCF margins, 0–60 %; r 10 %, tg 3 %.
   Scenarios bear g × 0.6 / margin × 0.85, bull × 1.2 / × 1.1. Input checks (`dcf_wejscie`, Nov 2026 audit — the math matched an independent implementation, 37 / 482 inputs were off): revenue from Finviz (mcap / P/S) when SEC TTM differs > 25 %, FCF margin from Finviz (mcap / P/FCF) when SEC FCF differs > 2×, shares = mcap / price, value ≤ 0 → no DCF (e.g. GM captive finance); `dcf_rev`, `dcf_g`, `dcf_marza`, `dcf_uwagi` (Finviz corrections), `dcf_brak` (why DCF is skipped) on the card (JS uses them). Conservative since Nov 2026 (user: „popraw DCF, żeby nie zawyżał wyceny”): FCF margins minus SBC (`sbc_ttm`, `sbc_przych`, hist.y[4] = annual SBC; tags ShareBasedCompensation / IFRS AdjustmentsForSharebasedPayments) and debt + operating lease liability (`leasing`, `dcf_dlug`); cache format v3. FCFF since Nov 2026 (user agreed to fix the textbook inconsistency): OCF is after interest paid while debt is subtracted at the end, so margins add after-tax interest `odsetki_przych` = interest TTM × (1 − tax 10–30 %, default 21 %) ÷ revenue (`ocena.odsetki_przych`; JS `margines5` and the 12 m chip use it too; also added to the Finviz P/FCF fallback margin). Fixed 10 % discount rate kept on purpose (no per-company WACC — beta too unstable). Remaining simplification: cash without long-term investments (left on purpose — user: „wolę mieć lekko zaniżoną niż zawyżoną” wycenę; keep DCF changes conservative). „PEG Lyncha” (user: „dodaj limit 25 %”): `W.peg25(pe, g)` = P/E ÷ (100 × min(g, 25 %)) shown on the card (PEG panel and step 5) when growth > 25 % — INFO ONLY, stage 108 found the cap does not improve selection, so labels / 7/7 / dokup keep the plain PEG. Label (`etykieta`) PEG FIRST (user: „na pierwszym planie PEG, dopiero przełączenie na DCF”): PEG < 0.5 Bardzo tania, < 1 Niedowartościowana, < 2 Wyceniona uczciwie,
   < 3 Droga, ≥ 3 Bardzo droga; fallback DCF potential ≥ +40 % / +15 / −15 / −40 %. Card: ONE valuation panel (`#wycena`, now at the end of step 6 of `#krok`; user: „PEG i DCF panel powinien być jeden”) with PEG (default, price at PEG 1 / 2) / DCF tabs; top card only shows the label + link.
   Soft analysis (user, Nov 2026, HelloStocks AMZN example: „samo EPS nic nie mówi … czy spółka nie zarabia z czegoś co jest istotne”), facts only, no
   AI text: **normalized earnings** `ni_norm` = (operating income TTM − interest expense) × (1 − effective tax ≤ 30 %; < 10 % (one-off tax benefit, e.g. ALNY Q3 2026 −1.9 bn) or missing → 21 %) (SEC tags `nonop`,
   `odsetki`, `przed_pod`, `podatek`, cache v6), `eps_norm` = EPS × ni_norm / ni_ttm, `pe_norm`, `peg_norm`; when EPS differs > 15 % `m.peg` = peg_norm
   (`peg_gaap` kept, `peg_norm_uzyte`) so label / 7/7 / score don't show false cheapness; normalized ≤ 0 with GAAP > 0 → no PEG; > 25 % → ❗.
   **8-K events** (`momentum/zdarzenia.py`, `spolki.sec_zdarzenia`: data.sec.gov/submissions, cache `<T>.zd.json` 2 days): last 12 months, Polish item
   descriptions, level 2 (1.03, 1.05, 2.04, 4.01, 4.02, NT 10-K/Q → ❗ warning, `zd` count in lista) / 1 (3.01 — often a voluntary exchange move, 5.02, 2.06, 2.05, 1.02, 5.01, 3.03, 10-K/A)
   / 0; routine 2.02 / 7.01 / 9.01 / 5.07 skipped; card section `#zysk-zd` „Jakość zysku i zdarzenia”, PEG panel EPS chips GAAP / normalized.
   **Peter Lynch** (user: „sprawdź jego metodę … fazy, reguły sprzedaży, jak rozpoznać typy”): `ocena.faza` (fast growers: Szybka ekspansja / Dojrzewanie),
   `ocena.lynch(m, typ, zd)` → card `lynch` {faza, lista [(check, value, True/False/None)], wskaznik = (EPS growth % + yield %) ÷ P/E} with per-type sell
   checks from „One Up on Wall Street” ch. 17 (quarterly revenue y/y slowing 3 quarters `rev_q_yoy3`, PEG < 2, inventories vs sales `zapasy_1y` /
   `zapasy_przych` — SEC InventoryNet / IFRS Inventories, cache v7 —, P/E vs own 5-year median `pe_mediana` → `pe_med5` (computed in `buduj` from weekly
   prices × current shares ÷ TTM NI), dividend cut / payout, capex ramp, debt rising 5 quarters `dlug_rosnie_kw`, share dilution); static Lynch texts in
   spolka.js `LYNCH`, card section `#lynch`. Thresholds Lynch did not give (1.3× P/E, 10 pp, 60 %) are ours. Added first WITHOUT a backtest (user
   rightly objected: „czemu dodałeś to bez backtestu?” — always test before putting a rule on the site); stage 92 (r117) then tested 12 signals: only ⬇ for
   slow growers confirmed (−10.9 pp / 36 m), (`TEST_LYNCH` status still in the data) — but since Nov 2026 the card shows EVERY Lynch sell signal as ⚠ without test labels (user: „Lynch zarobił miliony … jeżeli on mówi, że działa, to działa”; same for Buffett: book authors' rules count as they wrote them, backtests stay in research only).
   **Full Lynch review** (user, Nov 2026: „zrób wszystko co brakuje … tam gdzie jest ½ też” after a chapter-by-chapter review of One Up on Wall Street /
   Beating the Street / Learn to Earn): `ocena.lynch` also returns `zakup` (ch. 15 final checklist: common items + per type), `liczby` (ch. 13 famous numbers),
   `cechy` (ch. 8 13 attributes), `unikaj` (ch. 9); qualitative items have value „oceń sam” and are user tick boxes on the card (localStorage `fundamenta_lynch`).
   New data: insider open-market purchases by officers / directors, 12 m (`spolki.insiderzy`: SEC Form 3/4/5 quarterly bulk data sets, last 4 quarters, code P / S,
   cached zips; `ins_kupno_12m`, `ins_kupujacy`, `ins_sprzedaz_12m`; 👤 badge `ik` + list filter `#ins`), institutional ownership and analyst count (`yf_info`:
   yfinance info, `inst_proc`, `analitycy`, cache `<T>.yi.json`), spin-off (`zdarzenia.wydzielenie`: first 10-12B in submissions → `wydzielona`), 2020 crash vs SPY
   (`recesja_2020` → `rec_kurs_2020`, `rec_spy_2020`), `ocena.lynch_dane`: pension deficit `emerytury_mc` (DefinedBenefitPlanFundedStatusOfPlan or pension liability),
   acquisitions 3 FY / revenue `przejecia_3l` + goodwill 3 y `goodwill_3l` → `dyworsyfikacja`, short-term debt share `dlug_krotki` (`F.dlug_krotki`), net cash per
   share `gotowka_na_akcje`, worst recession year profit change `rec_zysk` (FY 2009 / 2020), `zysk_dolek_3l` / `zysk_poprawa` (better Wychodząca z kłopotów type);
   pretax margin `marza_przed` vs industry median `marza_przed_med` (in `buduj`); hot stock `goraca` (1 y ≥ +100 % with P/E ≥ 50 or loss); fast-grower sell signal
   institutions ≥ 80 % with P/E ≥ 50. Cache v9, card `cik` → SEC filings link. Portfel: per-position „dwuminutowa historia” note, review reminder after 182 days
   („Przejrzałem dziś”), warning when the Lynch type changed since purchase (`typ0`), Lynch rules box (mirror test, 12 silliest things, Beating the Street rules).
   `spadek_2l` = revenue or net income TTM y/y < 0 now and a year ago (user's sell rule; stage 77: −4 pp over 5 years) → ⬇ on list and warning on card.
Output: `docs/data/lista.json` (table rows: t, n, s, i, rank, c, mc, o{wzrost, sila, wycena, ogolna}, typ, peg, pe, dcf_pot, et, st{strategy: [passed,
total]}, zw, …) and `docs/data/spolki/<T>.json` (card: m, pct, oceny, typy, strategie, peg, dcf, hist{q: [end, rev, ni, fcf, cash, debt] last 40
quarters, y: [end, rev, ni, fcf] fiscal years}, ceny{d, c}, dcf_param).

## GPW (`gpw.py`, `docs/gpw.html`, `js/gpw.js`)

User, Nov 2026: „to samo dla GPW … trzeba zmniejszyć procenty wzrostowe, bo to wolniejszy rynek”; chosen universe WIG20 + mWIG40 + sWIG80 (composition from
biznesradar.pl index pages, fallback `docs/data/gpw_sklad.json`), all sectors (exclusion removed Dec 2026), data from yfinance `.WA` (info, ~4–5
annual statements, quarterly TTM, weekly prices; cache dir 6 days) → `docs/data/gpw.json` (rows: t, n, s, i, ind, m, st, et, oceny, pct, ceny). Lowered growth
thresholds `GPW_PROGI` (Jakość: revenue 3y CAGR > 5 %; 7/7: revenue 3y > +16 %, revenue / earnings 1y > 3 %; consistent growth > 6 % in ≥ 2 of 3 years), others
as USA; PEG from past 3-year earnings CAGR (no analyst forecasts) → labels; scores = percentiles among GPW stocks, same weights. NOT backtested (no history) —
stated on the page. Page: list with filters (sector, index, Jakość 7/7, Siła ≥ 7, without ⬇); click → full company card `spolka.html?t=X&r=gpw`
(user: „dlaczego dla GPW nie zrobiłeś takiego panelu jak dla akcji USA”; ▸ = quick inline preview); `gpw.karty` writes `docs/data/gpw/spolki/<T>.json` in the USA
card format (m with USA field names, pct, oceny, `grupy` = GPW score components for `W.skladOceny`, typy via `ocena.typy(duza=5e9 zł, g_off=0.03)` with GPW texts,
PEG scenarios from 3-year earnings growth, DCF via `ocena.dcf_scenariusze`, Lynch checklist, annual / quarterly hist, weekly prices). spolka.js `GPW` mode:
prices in zł (`W.WALUTA`), texts „spółek GPW”, USA-only rows without data hidden, no 8-K / normalized-earnings section, no portfolio button, search stays on GPW.
Data sources since Nov 2026 (user: „brakuje dużo danych odnośnie dywidendy … ranking jest przekłamany”): annual statements from biznesradar.pl
(`pobierz_br` → `br_tabela`: income statement, cash flow, balance sheet pages, values in thousand zł × 1000, columns 2007… plus „O4K” = last 4 quarters as
`ttm:<end>`; company URL slug captured by `sklad` from the index pages into `gpw_sklad.json` `slug`; cache `<T>.br.json` 6 days, 1 s between requests) merged by
`scal_br` (quarterly income statement `…,Q` page → last 12 quarters `q_rev` / `q_ni`, br cache v5 — yfinance had only ~5 quarters, so the
`nie_dowozi` sell check was „brak” for every GPW stock; replaces yfinance's 4–5 years: rev, net income to shareholders, EBIT, OCF, capex, FCF, equity, assets, current liabilities, cash, debt = borrowings +
bonds, leasing separate; adds dividends paid `dyw_r`, buybacks `skup_r`, share issues `emisja_r`, 12 m values). yfinance (cache v2) keeps price, market cap,
dividends per share (`dps`, yield fallback), share count (`akcje` → `akcje_3l`) and quarters. New GPW metrics as in USA: `rev_cagr5`, `dywidenda_lata`,
`dywidenda_stabilna` (💰 badge + list filter `#dyw`), `dyw_rosnie_5`, `skup_netto_mc` (no buyback row in biznesradar cash flow = 0), P/E fallback mcap ÷ net
income 12 m; `hist.y` 12 years in the USA column layout (op, buybacks, dividends, shares) + `hist.ltm`, so the phase step works for GPW. Scoring: loss → P/E and PEG
percentile 0, falling 3-year profit → PEG 0, FCF ≤ 0 → P/FCF 0 (real missing data stays neutral 0.5). CI `dane.yml` runs `python gpw.py` (continue-on-error). USA list also got a „Siła finansowa ≥ 7” filter (stage 95: the only factor with a confirmed edge).

## Frontend (`docs/`, plain HTML/CSS/JS, no build)

- `js/metoda.js` (window.M): thresholds, formatting, valuation math, label dictionaries, `pill`. `js/wykres.js` (window.WY): `slupki`, `linia` (option `szer`
  for full-width charts so text does not scale up), `mini`, global tooltip `#dymek`. `js/theme.js`: ☀/🌙 toggle (`fundamenta_motyw`).
- `index.html` + `js/skaner.js`: GPW / USA switch (`?r=`, `fundamenta_rynek`), editable thresholds, 7-stage funnel, sortable table, watchlist
  (`fundamenta_obserwowane_v3`); `gpw.html` redirects here.
- `spolka.html` + `js/analiza.js` (`?t=X&r=gpw|usa`): header with verdict + key numbers + step map, then the 7 steps above with charts.
- `portfel.html` + `js/portfel.js`: positions (`fundamenta_portfel`: t, market, shares, cost, thesis), weights in PLN (`usdpln`), current verdict / valuation /
  sell signals from the card, target 12–15 companies, warning on a large weight with an expensive valuation.
- Portfel import from XTB (user, Dec 2026: „dodaj możliwość dodania akcji z mojego konta na XTB … raport jaki generuje XTB”): `js/xtb.js` (window.XTB, tests
  `tests/js/xtb.test.js`) reads the xStation account xlsx IN THE BROWSER (own zip reader with DecompressionStream deflate-raw + regex XML parser, no library;
  never uploaded), sheet „Open Positions”: BUY rows summed per ticker, volume-weighted open price (summary rows when no BUY rows; English / Polish headers);
  `mapuj`: .US → USA, .PL → GPW, „BRK.B.US” → „BRK-B”, other exchanges (e.g. CSPX.UK ETF) skipped; `plan` (nowe / zmiany / bez / pominiete / brak) preview →
  `zastosuj` keeps thesis and date, optional removal of positions missing from the report. Never commit the user's report.
- `przeglad.html` („Analiza”) + `js/przeglad.js` (window.PRZ, logic, tests `tests/js/przeglad.test.js`) + `js/przeglad-widok.js`: OUR improvement, NOT the PDF
  method (user, Dec 2026: „dla spółek, które mam w portfelu … osobną analizę … AI plus raportów SEC … trzymać, sprzedać czy dokupić”, „parę spółek nie jest na liście”,
  „możemy nawet agregować kilka [modeli]”; separate PR). Per portfolio position `PRZ.prompt` (position, thesis, weight, the card's method results via `fakty`, or
  „nie ma w moich danych”; sources: SEC EDGAR 10-K / 10-Q / 8-K + earnings call for USA, periodic reports + ESPI for GPW; the book's sell rules) asks for JSON ONLY
  (decyzja trzymaj / dokup / sprzedaj część / sprzedaj, pewnosc, teza, wyniki, prognozy, wycena, bilans, sygnaly_sprzedazy nie_dowozi / przewartosciowanie /
  teza_zlamana, za / przeciw / ryzyka / katalizatory / do_sledzenia, cena_docelowa, zrodla). Several models' answers per position (localStorage
  `fundamenta_przeglad_v1` {"USA:T": {odp: [{model, data, kw, ai}]}}, same model replaces its answer) → `PRZ.agreguj`: decision vote weighted by pewnosc
  (3 / 2 / 1), spór when < 60 % agreement, sell signals counted per model next to the method's step-7 statuses, median target price, merged lists (×n).
  Stale (`PRZ.stan`) after a newer quarter in the card or 92 days for stocks off the list. Pasted JSON is cleaned when it does not parse (`oczysc` in przeglad.js and ai.js: HTML entities, markdown „\” line ends and escapes like
  `https\://` from ChatGPT copy). Never changes the verdict. Portfel accepts tickers without a card
  (confirm) and links each row to the analysis. SHARED AI analysis (user, Dec 2026: „jak robię w analizie to nie pojawia się w raporcie … analiza AI musi być wspólna”): the Analiza prompt
  includes the soft-analysis part (`AI.czescMiekka()` = {zasady, pola}, also used by `AI.prompt`; the position's own list is `nowe_ryzyka`, old answers with a
  `ryzyka` array still read); a pasted answer with „oceny” is also written to `fundamenta_analiza_v1` via `AI.dodajOdpowiedz(wpis, tekst, model, kw, data)`
  (first / newer quarter / same model as the first → `ai`, other models → `ai_inne`, then `zastosuj`), removal via `AI.usunModel` in both places; on the card,
  an answer with „decyzja” goes to `fundamenta_przeglad_v1` (`doPrzegladu`). The Analiza list and detail show the soft score + risk markers (decisions are
  still made on the card, step 5).
  FULL AI REPORT for stocks NOT in our data (user, Dec 2026: „jeżeli nie ma tej spółki na liście … zrób dla niej raport jak z SEC, ale bazując na AI …
  twarde dowody z raportów”; „AI może ci podać ATR lub ADR do zmienności”; „takie raporty trafiają jako pełen raport, ale zaznaczone, że pochodzą od AI”):
  `docs/js/silnik.js` (window.SILNIK) = exact JS port of `metoda.ocena` and helpers (skaner TTM / FY CAGR, payout years, historia, sprawozdania,
  kurs / stan_rynku / trend_kursu, kwartaly, domyslna_prognoza, sprzedaż, werdykt; `wierszListy`) — KEEP IN SYNC with metoda.py; `tests/js/silnik.test.js`
  recomputes every card in docs/data and must match `k.metoda` (statuses, numbers ±2e-6, texts). `docs/js/raport.js` (window.RAPORT): `czescDane(rynek)`
  = prompt part asking for `dane_finansowe` (amounts in millions of the trading currency, one current FX rate; 6–7 FY rows with 16 fields, quarters (24 ideal,
  ≥ 8; 3-month values), ostatnie_12m, notowania (price now / 9 weeks / 1 / 3 / 5 years ago, 52-week high, ADR % 20 sessions + typical 5 years, or ATR(14) ÷ price),
  prognoza (consensus NI next year, EPS 5Y growth), `zrodlo` per row); `normalizuj` (numbers like „1 234,5”), `agreguj` (median per number, periods matched
  ± 20 days, `rozbieznosci` when max − min > 5 % of the median), `kontrole` (4 quarters ≈ FY ±3 %, EBIT ≤ revenue, assets ≈ liabilities + equity ±5 %,
  mcap ≈ price × shares ±10 %, consecutive years, sources), `kursZAI` (kurs in SILNIK.kurs shape: r1 / r3 / r5, od_szczytu, spada, zm / zm_med = ADR ÷ 100 ÷
  √(8/π) × √252 — Parkinson, our approximation; index state from indeksy.json; `z_ai`), `karta` (card in the SEC format: hist.y / q / fin / ltm, m with
  fpe / eps_next5 for USA, `zrodlo: "AI"`, `ai` {modele, kontrole, rozbieznosci, zrodla_lat / _kw}, `metoda` via SILNIK.ocena), `zOdpowiedzi(odp, meta, PRZ.znajdzJSON)`.
  Stored nowhere new: built on the fly from `fundamenta_przeglad_v1[ID].odp` answers that contain `dane_finansowe`. `PRZ.prompt(p, karta, x, miekka, dane)`
  adds the data part when the stock has no card; `p.obs` = not owned (buy decision intro). Analiza tab: section „Inne spółki do analizy (spoza portfela)”
  (`fundamenta_przeglad_obs_v1` [{t, market, n, added}]). Card (`spolka.html`): 404 → AI card with header badge „dane z AI” and section „Raport z AI —
  sprawdź źródła” (checks, model differences, sources); our data always wins when the file exists. Portfel: verdict from the AI card with the badge.
  Scanner: separate table `#spoza` / `#lista-spoza` („Spoza listy — raporty z AI”, ranked by razem), never in the funnels or krótka lista.
  RESET of the soft analysis (user, Dec 2026: „chciałem dodać nową odpowiedź z nowym promptem i nie mogę”): `AI.resetuj(wpis, decyzje)` removes ai /
  ai_model / ai_data / ai_kw / ai_inne and auto decisions (with `decyzje` also the user's ✓ / ✕ and risk ratings; notes and valuation stay); card button
  `#ai-reset` next to the counter (visible even with the prompt collapsed, two confirms), Analiza button `#prz-reset` (also deletes that stock's
  `fundamenta_przeglad_v1` answers).
- Tab „Analiza” SPLIT (user, Dec 2026: „usuń Analizę … daj zakładkę Momentum i tam USA i GPW”; chosen: positions → Portfel, outside-list stocks →
  scanner, two momentum tables): `js/przeglad-widok.js` is loaded on three pages and renders only the parts whose containers exist (`strona` {pf, obs, mom},
  `na()` guarded listeners; momentum rows are fetched only on the Momentum page): `portfel.html` section „Analiza AI pozycji” (`#prz-podsum`,
  `#prz-lista`, model tips), `index.html` section `#spoza-analiza` „Spółki spoza naszej listy — analiza AI” (`#prz-obs-form`, `#prz-obs`), new
  `momentum.html` (nav „Momentum”, `#prz-mom-usa` / `#prz-mom-gpw` + options + list prompts); each page has its own `#prz-szczegoly` panel opened by
  the hash `#USA:T`. `przeglad.html` only redirects (`#prz-mom-*` → momentum.html, otherwise → portfel.html with the hash). The text below still says
  „Analiza tab” for that logic.
- Data between devices / backup (user, Dec 2026: „na telefonie nie mam tego … bez kluczy … prosta metoda”): `js/kopia.js` (window.KOPIA, tests
  `tests/js/kopia.test.js`, loaded on every page) adds a ⇅ button to the header → dialog: „Zapisz plik z danymi” (all `fundamenta_*` localStorage keys
  → `fundamenta-dane-<date>.json` {aplikacja: "fundamenta", wersja, utworzono, klucze, surowe = keys stored as plain text, e.g. motyw}), „Udostępnij…”
  (Web Share with a file, phones) and „Wczytaj plik…”: `polacz` (default) merges — soft-analysis entries via `polaczWpis` (answers per model, newer kw /
  data wins, an older main answer of another model goes to ai_inne; ai_kurs merged; decisions and other fields: the file wins; notatki / thesis joined),
  {ID: {odp}} lists per model, portfolio positions and obs lists by market:ticker, watchlist union; device settings (`KOPIA.USTAWIENIA`: motyw, rynek,
  filters, sort, progi, mom) stay local; `zastap` replaces everything. Nothing is sent anywhere; no automatic sync on purpose (would need an account / key).
  RESET (user, Dec 2026: „muszę mieć możliwość resetu aplikacji”): section 3 of the ⇅ dialog, `KOPIA.zeruj(st, zakres)`: „Wyczyść odpowiedzi AI” (`"ai"`) removes the AI fields
of every `fundamenta_analiza_v1` entry (`POLA_AI`: ai, ai_model, ai_data, ai_kw, ai_inne, ai_kurs, ai_prog), auto decisions (`d` / `rd` = „auto”) and the keys
`KLUCZE_AI` (przeglad_v1, uzupelnienia_v1, porownanie_v1, migawka_v1); the user's ✓ / ✕ („ja”), notatki, wycena, portfel, obserwowane and settings stay;
„Zresetuj całą aplikację” (`"wszystko"`) removes every `fundamenta_*` key, two confirms, optional file backup first (checkbox, default on). Add new AI-only keys to `KLUCZE_AI`.
A NEW localStorage key must start with `fundamenta_` to be included; give it a merge rule in `polacz` if plain „file wins” is wrong.
- Answer fields on phones (user, Dec 2026: „na telefonie trudno jest zaznaczać tak długi tekst i go usunąć”): `js/pola.js` (window.POLA, every page,
  test `tests/js/pola.test.js`) adds „📋 Wklej ze schowka” (clipboard.readText → value + input event) and „✕ Wyczyść” (empties the field only; the stored
  answer stays until a new one is pasted) under every editable textarea, also ones rendered later (MutationObserver); skips readonly prompts, `#notatki`,
  `.teza` and `data-bez-czysc`.
- `metoda.html`: description of the 7 steps, GPW vs USA thresholds and our interpretations — keep in sync with `momentum/metoda.py`.
- Full width (user, Dec 2026: „na PC możesz dać szerzej …”, then „wypełniaj całą przestrzeń … procentowo, a nie fix”): `.main` and `.gora .w` have no max-width on ANY page, side padding 2.5 %, card panel `minmax(280px, 22%)`, descriptive paragraphs `max-width:100%` (no fixed px widths); `body.szeroki` only tightens table padding; 761–1700 px tighter cell padding so the scanner tables fit without horizontal scrolling from ~1536 px.
- iPhone UI (user, Dec 2026: „refactor UI na telefon … najnowsze trendy UI dla iPhone”): ≤ 760 px = iOS-style shell — bottom tab bar `.tabbar` (built by `js/theme.js` from the header nav: Skaner / Portfel / Momentum / Metoda with SVG icons, translucent blur, safe-area padding; hidden while `body.prz-panel`), compact sticky top bar (logo + actions, search below, nav hidden), `viewport-fit=cover` + `theme-color` / apple-touch meta in every page, inputs 16 px (no iOS focus zoom), 44 px touch targets, large 30 px titles, rounded 20 px cards, the scanner intro clamped to 2 lines; end of `styl.css`. Step 7 channel chart: the past fair-value line is smoothed (`kanalWygladz`: Gaussian in log space + smoothstep over the last 12 months to today's value) — user: „linia musi być wygładzona jako interpolacja a nie skakać”.
- Card pages on phones (user, Dec 2026: „zamiast skrolować w dół wolałbym x kroków z kafelkiem do każdej sekcji … przesuwać w prawo lub w lewo. Taka paginacja na karcie”): ≤ 760 px `body.stronice` (analiza.js `podlaczStronicowanie`, matchMedia) shows ONE section at a time — page 0 = the panel `aside.bok`, then every `.tresc` child with an id (raport_ai, zbierz, pods, k1…k7, kfin, kmom; names `STR_NAZWY`); sticky tile strip `#str-pas` (status colour from the panel map), ‹ / › buttons `#str-dol`, horizontal swipe (not when it starts in something that scrolls sideways or in a field), the page's step opens itself, hash links / `otworzKrok` switch the page; desktop unchanged.
- Phone (≤ 760 px): tables with class `mob-karty` (scanner, portfel) become cards — cells need `data-l` labels and `c-firma` / `c-gw` / `c-wd` / `c-szer` classes; other tables sit in `.tabela-wrap`; grids use `minmax(0, 1fr)` so charts never push the page sideways (user: „na telefonie wyjeżdża na prawo”). Analiza detail `#prz-szczegoly` on phones = full-screen panel (`body.prz-panel`, sticky „← Wróć do listy” `#prz-zamknij` = history.back, list scroll kept; user, Dec 2026: „panel na samym dole … muszę scrollować ciągle do góry”); desktop unchanged.
- Dataviz colors: series 1 `--s1` blue, series 2 `--s2` orange, losses `--strata`; dark theme via CSS variables in `css/styl.css`.

## CI (`.github/workflows/`)

- `dane.yml` („Dane spółek”): Saturday 05:23 UTC + manual ONLY (user, Dec 2026: „bez sensu za każdą zmianą … pobierać” — no push trigger; method / UI
  changes recompute locally with `python -m momentum.metoda docs/data` and commit the data, a new data source → run the workflow manually); `python spolki.py`, commits `docs/data` (`[skip ci]`, reset onto origin/main, retry loop),
  then DISPATCHES `deploy-pages.yml` on main (`gh workflow run`, GITHUB_TOKEN may trigger workflow_dispatch). It must not deploy itself: its build version = the commit it started from, usually already deployed after a PR merge → Pages 500 / „no artifacts” (Nov 2026). Concurrency group `dane`.
- `deploy-pages.yml`: Pages deploy on push to `main`. Appends `?v=<commit>` to every `js/*.js` and `css/*.css` in `docs/*.html` before upload (Dec 2026: a cached old
  ai.js with a new analiza.js → „AI.ryzykaWpisu is not a function”); keep script / style tags as plain `src="js/x.js"` so the sed matches. Waits 20 s after upload before deploying (the artifact registers with a delay → „No artifacts” otherwise), then retries `deploy-pages` once after 60 s (Nov 2026: GitHub Pages often failed with „No artifacts named github-pages were found” / „Deployment failed, try again later”; a re-run always worked).
- `tests.yml`: ruff + pytest (`tests/test_ocena.py`), ESLint + `node --test` (`tests/js/wspolne.test.js`).

## Momentum: twarde dane ruchu (PLAN.md etap 2)

`metoda.ruch(karta, kurs, kwartaly)` = JS `SILNIK.ruch` (in `k.metoda.ruch`, covered by the silnik test): returns 1 / 3 / 6 / 12 m, `przyspiesza`
((1 + r3m)² > 1 + r6), SMA10 (10 weeks) + its 4-week slope, distance from SMA40, from the 52-week low / high, volatility ÷ median, `akcje_rr` (`metoda.akcje_rr`:
hist.ltm[5] vs hist.y[8] of the FY end nearest one year earlier, 180–550 days back, annualized — fiscal years often end in another month) and `kap_rr`, fundamentals joining (last quarter revenue y/y > 0 and above the
previous 3 quarters' mean, EBIT TTM up vs a year earlier, EBIT margin TTM up; ≥ 2 of 3 = ok, 1 = czesc, 0 = nie, < 2 known = brak), late-phase signals
`pozne` [[kod, value]] (≥ +200 % from the low `RUCH_PARABOLA`, ≥ 60 % above SMA40 `RUCH_NAD_SMA40`, volatility ≥ 1.5× median, shares > +2 % y/y
`RUCH_EMISJA` (user: share count rising with market cap = trend fading), price under SMA10 or SMA10 falling) and `faza` (only when r6 > 0): pozna ≥ 2
signals, wczesna = none + < +60 % from the low + accelerating + above a rising SMA10, else srodkowa. Our thresholds, informational, never the verdict.
List fields `fr` (faza), `fd` (fundamenty). UI: `M.ruchHTML` / `M.ruchSkrot` (`M.FAZA`, `M.FUNDAMENTY`), card step Kurs, Analiza top-10 column „Ruch” and
USA filter (user, Dec 2026: „Momentum dla USA … sam elementy z indeksu nasdaq100 lub sp500, daj mi przełączyć i zwrot z 3 msc dodatni, z 12 ms > 20 %, sortowanie po 6 ms”; replaced the „kapitalizacja od” option): only members of the chosen index (`mom.indeks` oba / sp500 / nasdaq100, select `#prz-mom-ind`; `docs/data/indeksy_usa.json` from `momentum/skladniki.py` — S&P 500 from Wikipedia, Nasdaq-100 from api.nasdaq.com — refreshed by `spolki.py`), 3-month return > 0 (list field `m3` = `ruch.r3m`, metoda.py = silnik.js; user, Dec 2026: a Finviz screen with „Month Up” was his mistake, 3 months is what he wants) and 12-month `r1` > +20 % (`MOM_R12`), still sorted by 6 m; GPW unfiltered and option „bez późnej fazy” (`mom.bezPoznej`; the USA top 10 by 6 m are usually all late, ≥ +150 %). Insider / 8-K data are no longer in the cards.

PLAN.md stage 3 — AI on the momentum list: the kurs part of every soft prompt (`czescMiekka`, `promptKurs`) now requires CONFIRMED facts only (primary
source link + date, otherwise „brak źródła”) and asks `katalizator` {co, data, typ jednorazowy / binarny / trwała zmiana biznesu, zrodlo, potwierdzony},
`fundamenty_dolaczaja`, `kiedy_sprawdzic[].binarne`, `ryzyka_konca` (emisja, insiderzy, sprzedaj fakty, konkurencja, euforia), `insiderzy` (3 m),
`liczby` (SMA10, shares now / a year ago, mcap — compared with ours), `faza`, `scenariusze` (12 m bull / base / bear, %, price), `potencjal` 1–5; our hard
data go into the prompt (`AI.rozjazd` returns `ruch`, `AI.opisRuchu`). `AI.promptLista(spolki, rynek, dzis)` = ONE prompt for the whole top 10 (today's date,
hard data per stock, `ranking` + `spolki` [{ticker, kurs_vs_fundamenty, sentyment}]); `AI.rozdzielListe(tekst, tickery)` splits the answer into per-stock
kurs-only answers (rank → `kurs_vs_fundamenty.miejsce`) saved with `AI.dodajOdpowiedz` → `ai_kurs` (box under each top-10 table, `data-lista-*`); user, Dec 2026: „Momentum nie pozwala usunąć analizy zbiorczej … chcę zamienić” → under the prompt `.mod-lista` lists the models stored in `ai_kurs` of the top 10, `data-lista-usun` removes that model's answer from every stock of the list (soft analysis on the card untouched); the same model name pasted again replaces it.
Normalized kurs item: `kat` (potwierdzony = model says so AND an http link), `fund`, `ryzKonca`, `insiderzy`, `liczby` (+ akcje_rr), `faza`, `scen`,
`potencjal`, `miejsce`, `terminy[].binarne`; `kursKarty(l, esc, zrodla, kurs, dzis, ruch)` shows the catalyst banner, „Faza i scenariusze” (AI vs our
phase), „Ryzyka końca ruchu” (AI numbers vs ours, ⚠ when > 5 % / 2 pp apart); `kursSkrot` adds potencjal (median), kat, obserwuj count. The card shows
kurs answers even without a soft analysis.
Clearer „Co widzi rynek” (user, Dec 2026: „nie widzę jasnej analizy … nie wyjaśnia fazy … kluczowe odniesienia są pomijane”): the kurs part also asks `glowny_powod`
{powod, data, zrodlo, ile_tlumaczy} and `kluczowe_zrodla` [{tytul, data, link, co_wazne}] and DEFINES the phases (wczesna / środkowa / późna) and demands 2–3 facts in `faza.uzasadnienie`
→ `x.glowny`, `x.kluczowe`; the top-10 cell is `rynekKomorka` in przeglad-widok.js (labelled lines: Co pcha cenę, Katalizator, Charakter, Faza (AI) + twarde dane, Wyniki już to pokazują?, Sentyment, Cel, Termin, Ocena; details „Inne powody” / „Kluczowe odniesienia”). Old answers without the new fields still render (first `powody` item). Re-ask the list prompt to get them.

Collective prompt for the krótka lista (USA; GPW = stocks with verdict „spełnia”, `wZb`, user Dec 2026: „dla GPW analiza miękka dla spełnia metodę … USA bez zmian”; user, Dec 2026: „dodaj prompt zbiorczy dla akcji z krótkiej listy do pobrania analizy miękkiej i brakujących danych”): scanner `<details id="zbiorczy">` (`zbiorczyListy`, `PACZKA_ZB` 5 stocks per package — the answer per stock is long; option „pomiń” = skip stocks with a current soft analysis): `AI.promptKrotka(spolki, rynek, dzis, definicje)` = the whole soft part of the card prompt (`czescMiekka`: 14 questions, risks, forecast, management, facts, flags) as ONE per-stock template under `spolki[]`, plus `dane_finansowe` {lata} for stocks with empty hist.y cells (`RAPORT.braki` on the fetched card after the user's earlier fill-ins, our values shown, `RAPORT.definicje` once) or null; `AI.rozdzielKrotka(tekst, tickery)` → per stock `miekka` (→ `AI.dodajOdpowiedz`, decisions stay the user's) and `dane` (→ `fundamenta_uzupelnienia_v1` answer, then `uzupelnijWiersze`). Never the verdict.

History page and the two USA scans REMOVED (user, Dec 2026: „za dużo kombinowania … zostaw wersję z książki, tylko spełnia metodę i krótka lista … usuń też stronę historia”): `historia.html`, `js/historia.js`, `momentum/historia.py`, `historia_kl.json`, `metoda.punkty` (Python) and the scans „Marża netto + tania wycena” / „Stabilny zysk w rozsądnej cenie” (+ scanner tiles `#lejek4`) are gone; the user picks candidates himself with AI. Do not bring them back unasked. Research kept as notes only (check only, nothing on the site): 127 `wyniki/r152_etap127.md`, 128 `r153`, 129 `r154_etap129.md` — in the USA a „konik” (profit every year, price CAGR ≥ 8 %, drawdown ≤ 35 %) was most often a cheap (C/Z ≤ 17), mature stock with a stable margin and EBIT and slow revenue growth (≤ 4.7 %/yr); fast revenue growth was worse in every start date (richer valuations, deeper drawdowns, more loss years), book points did not predict returns in the USA (Spearman ≈ 0) and did on GPW (+0.18…+0.35).

## Reverted AI extras (user, Dec 2026)

User: „cofnij te wszystkie fanaberie … to co mieliśmy wcześniej bez tych zbiorczych analiz, a pojedyncze analizowanie punktu 5 i 6 w raportach i ta analiza
momentum i karta analizy”. The code went back to the state of PR #508: REMOVED the batch AI task file (zadanie.js: packages, tło, porównanie, correlation
matrix, dopytaj), the inline row detail in Analiza, the „Dziennik: czy AI trafia?” journal (dziennik.js), the „Przegląd” queue / short prompts / decisions
(kwartal.js) and the scanner explanations of lost points. KEPT: soft analysis per stock on the card (steps 5 and 6), the Analiza tab (trzymać / dokupić /
sprzedać per stock), momentum top 10 USA / GPW with the „co widzi rynek” prompt and hard movement data, the ⇅ data copy. Do not bring these back unasked.

Rekomendacja dla potwierdzonych (scanner `#porow`, `<details>` under the `#potw` table). First version collected facts outside statements; user, Dec 2026:
„miało sugerować co inwestować, a nie zwiększać opis … proste na podstawie korelacji i danych jakie mamy … tylko rekomendacja, a nie przymus” → now
`AI.promptPotwierdzone(spolki, rynek, dzis, kor)` = ONE short prompt with our numbers (verdict, Warunki, the user's soft score, valuation, CAGR, 6 / 12 m,
sell signals, risk markers, average correlation) + `AI.korelacje(ceny)` (weekly returns, last 104 weeks from the cards' `ceny`, pairs with ≥ 26 common
weeks; skaner `cenyPotw` fetches the cards, `#porow-kor` lists pairs r ≥ 0.7) asking NO new research, only `rekomendacja` [{ticker, miejsce, decyzja
inwestuj / obserwuj / pomin, dlaczego}] + `dywersyfikacja`; `AI.porownanie` (also reads old `sugestia_kolejnosci` answers), `AI.porownanieHTML` = simple
table (`AI.REKOMENDACJA` pills). One answer per market in `fundamenta_porownanie_v1` {USA: {tekst, tickery, zapisano}}; „lista się zmieniła” when the
confirmed set changed. Facts outside statements are asked per stock in the card's book prompt (`fakty_spoza_raportow`). RECOMMENDATION ONLY — never
changes the verdict, points or list order; no position count / size / exits.

Book-only individual assessment (user, Dec 2026: „Masz być zgodny z książką koniec kropka … Momentum to moja strategia nie mieszaj jej do tego … AI
używam do odpowiedzi na pytania … my zbieramy dane na wszystkie pytania. Napraw błąd GPW”): the card prompt `AI.prompt(opis, null, flagi)` asks ONLY the
book's questions — no sentyment / kurs_vs_fundamenty (those only with `rz`, i.e. the Analiza tab, in a part marked „OSOBNO — moja własna strategia
momentum”). New book fields: `prognoza_zysku` {rok, przychody / zysk next FY from brokerage recommendations adjusted by management, long-term growth,
korekta_zarzadu, szanse, zagrozenia; NO target prices / kup-trzymaj-sprzedaj} → `n.prognoza`; `dowozi_zapowiedzi` {ocena, kwartaly_ponizej} → `n.dowozi`
(card step Sprzedaż `zapowiedziHTML`, informational, p. 249–250); `prognozy_zarzadu[].wynik_faktyczny`; `dane_alternatywne` (p. 237) → `n.alt`;
`wyjasnienia_flag` → `n.flagi` = answers to our hard flags (`flagiTwarde()`: sprawozdania checks nie / częściowo, kurs spadek / long trend) + always
`AI.FLAGA_PRZEJECIA` (EBIT organic vs acquisitions, p. 260). GPW valuation per the book: `AI.prognozaWyceny(AI.dane(wpis))` (zysk mln → units,
growth clipped 0–30 %) enters the valuation automatically (`stanWyceny`: user's value > AI forecast > default; card
note „brak prognozy z rekomendacji” otherwise) and in the scanner (`wycenaZAI`: cz / wz / et / przewartościowanie recomputed, badge „prognoza z AI”). USA the same (user, Dec 2026:
„dla USA … nie ufaj trochę analitykom, lepiej to skorygować jak w GPW”): the AI forecast beats the Finviz consensus, which stays only as the fallback
and is passed into the prompt (`opisSpolki`) to be checked against guidance and corrected; without an AI forecast the card warns (`bezKorekty`: consensus not corrected, Finviz may be stale — it blocks scraping). Server data unchanged (GPW default still NI TTM / historical growth until an AI forecast exists). Momentum on the card =
separate section `#kmom` „Poza metodą z książki — Twoja strategia momentum” (ruch, rozjazd note, sentyment, kurs answers, `AI.promptKurs` + paste box);
removed from steps Kurs and 5. Shared forecast prompt for the short-list candidates (user, Dec 2026: „Finviz już zaczyna blokować dużo rzeczy” → „zrób wspólny prompt dla krótkiej
listy”): scanner `<details id="prog">` — candidates = short-list conditions independent of valuation (spelnia + revenue 5/5 + leverage + no `nie_dowozi`,
`kandydaciPrognoz`), packages of 15 (`PACZKA`), option to skip stocks with a forecast ≤ 92 days old; `AI.promptPrognozy(spolki, rynek, dzis)` asks ONLY
`prognoza_zysku` per ticker (consensus corrected by guidance, no target prices), our current assumption is shown for checking; `AI.rozdzielPrognozy` →
`AI.dodajPrognoze` → `wpis.ai_prog` [{model, data, kw, ai}] (does not create a soft analysis); `AI.prognozaWpisu(wpis)` = newer of the soft-analysis
forecast and ai_prog (median of the newest answer per model); `AI.prognozaWyceny(wpis)` (now takes the WPIS) uses it; kopia merges ai_prog per model.
Card prompts on top (user, Dec 2026: „prompty AI … lepiej dać na górze, żebym dodał i dopiero analizował, jak mam pełne dane”): section `#zbierz`
„Najpierw zbierz dane z AI” right after the header (`zbierzHTML`) holds ALL card prompts + paste fields — missing numbers (`uz-*`, only when something is
missing), soft analysis (`#prompt` / `#ai` / `#ai-inny`, status `#zb-st-ai`), momentum „co widzi rynek” (`mom-*`, `#zb-st-mom`); results stay in their steps
(steps 1 / 5 / M only link up). Facts outside statements (user: „więcej danych zebrać przez AI … to co nie dają raporty … co rzeczywiście wpłynie
pozytywnie”): the book prompt asks `fakty_spoza_raportow` {rynek, klienci, zamowienia, sila_cenowa, zarzad, kapital, prawne, terminy} (each with date +
link, null when not found) as evidence for the step-5 questions → `AI.faktySpoza` (template / empty values dropped) → `n.fakty`, `dane().fakty` [{model, f}]
(each model separately, no vote), card step 5 „Fakty spoza raportów” (`AI.FAKTY`, `AI.faktyHTML`: a tile per section — amounts in mln / mld with currency, % chips, competitors in one line, data + source domain in the footer, terms sorted by date; unknown fields fall back to `faktyEtykiety` + `wartoscHTML`); informational, never points or verdict.
JSON format (user, Dec 2026, a GPT answer with a comma before } did not load: „ma zwracać poprawny standard JSON … iso … w polu kod”): every prompt
ends with `AI.ZASADY_JSON` (copies in przeglad.js / raport.js) = one ```json code block, valid per ISO/IEC 21778:2017 (= ECMA-404, RFC 8259), the common
mistakes listed (no trailing comma, straight quotes, null, plain numbers, ISO 8601 dates); reading is tolerant anyway: `oczysc` / `znajdzJSON` drop a
trailing comma before } / ] outside strings (`bezPrzecinkow`).

## Pełna analiza spółki: 4 pytania uzupełniające (user, Dec 2026)

User: „pełen obraz … analizy twarde i miękkie z nastrojów i odbioru firmy oraz pozycji względem konkurencji … AMD kontra Intel … Moderna, nowa Okta —
coś musi być, że cena nagle rośnie”. Choices: ONE analysis (not a separate momentum section), points only after the user's ✓. `AI.PYT_RYNEK` =
konkurencja, katalizator, nastroje, skok (`PYT_AI` = `PYT_KSIAZKA` (10) + `PYT_RYNEK` (4)); all four in `RECZNE` (AI never auto-accepts, not even a sure „nie”);
`AI.punkty` max 16 (14 + ROIC / ROE). The card prompt gets `rz = AI.rozjazd(O, true)` so the details (`sentyment`, `kurs_vs_fundamenty`) are always asked as
evidence for those questions (section „Szczegóły do pytań …”); card section `#kmom` renamed „Ruch kursu, katalizator i nastroje”. Still never the verdict or the order of the book method.

## Dalsze kontrole sprawozdań (user, Dec 2026)

User: „wszystko jakie są istotne do oceny firmy … która będzie zarabiać jeszcze przez lata i rosnąć … nie pytaj mnie konkretnie … jako punkty”. `sprawozdania()` (Python =
`SILNIK.sprawozdania`) has 10 more checks after the 7 (so `fz` indexes 0–6 stay): zysk_lata, fcf_lata (5 of 5 ok, 4 czesc), marza_netto, marza_fcf (≥ 10 % / 5 %),
naleznosci (receivables minus revenue growth, ≤ 5 / 10 pp), sbc (≤ 5 / 10 % of revenue, hist.y[4]), pokrycie_odsetek (m.interest_coverage, 50 = no interest, ≥ 8 / 3),
dlug_netto_ebit (hist.q cash / debt ÷ EBIT TTM, ≤ 3 / 5 years, net cash = ok), dlug_krotki (m.dlug_krotki ≤ 25 / 50 %), przejecia (m.przejecia_3l ≤ 10 / 25 %).
All thresholds OURS (constants at the top of metoda.py); financial sector „nd” for margin FCF / receivables / interest / net debt / short debt; missing data „brak” (0),
„nd” = no point and out of the maximum (user, Dec 2026: „nd” = 1 point favoured financials, 16 of 40 on the krótka lista; `M.punkty` = earned ÷ (28 − nd count) × 28, rounded to 0.1); `M.punkty` counts `fz.slice(0, 17)`, `PUNKTY_MAX` 28 (list rows have 17 `fz`). UI `dalszeKontrole(C)` in step 3; new non-ok checks go to the AI flags
(`flagiTwarde`). Not yet available (needs new SEC / biznesradar fields and a „Dane spółek” run): gross margin, SG&A and R&D ÷ revenue, inventory vs sales check
(only `m.zapasy_*` exist), goodwill share of assets. Never the verdict.
Margin chart (user, Dec 2026: „wykres marż, czy rosną, czy nie spadają … dodaj tylko wizualizację”; Apple / Microsoft profile = revenue up almost every year +
stable or rising EBIT margin + high FCF margin + no dilution + small debt): `marzeHTML(L, et)` in step 3 = EBIT / net / FCF margin lines over the years with
first → last change in pp (rośnie / stabilna / spada); VISUALISATION ONLY — no thresholds, no points. The rest of the „compounder” profile is left to the soft analysis (user's decision); no „kompounder” marker.

## Kandydat na podwojenie — Terry Smith „S123” (user, Dec 2026, own research stages 141c / 145 — NOT the book)

User's data (starts 2017–2021, 5-year horizon, base 41 % of stocks doubled): the full Smith method alone 74 % (≈ 12 stocks a year, loss after 5 years 5 %, median time to double 3.6 y),
book method 48 %, book + ROCE + revenue 5/5 + OCF 81 %; equal-weight portfolios do NOT beat SPY (13.1–13.8 % vs 14.2 %) — the edge is per-stock. User: „nie interesuje mnie ile spółek rocznie … trzymam latami”,
„plus to co mamy z pdf daje duże prawdopodobieństwo podwojenia”. ADDITIONAL VIEW, never the verdict: `metoda.smith(lata, rynek)` = JS `SILNIK.smith` (in `k.metoda.smith` {s, roce, przychody, ocf, ocf_suma, ebit_po_podatku}),
all three at once on `sprawozdania.lata`: (1) ROCE ≥ 25 % in each of the last 5 FY (`lata[].roce` = EBIT ÷ (assets − current liabilities)), (2) revenue up y/y in all 5 comparisons (6 FY),
(3) Σ OCF of 5 FY ≥ Σ EBIT × (1 − tax) (USA 35 % for FY ≤ 2017, 21 % from FY2018; GPW: NOT computed — user, Dec 2026: these are USA guidelines, GPW = pure book theory). A missing year = condition undefined (None), not false; s = False when any is False.
EBIT is `hist.y` col 5 (includes our `ebit_zastepczy` fallbacks). No financial-sector exclusion.
User, Dec 2026: „książka + ROCE powyżej 25 % … najważniejsze”, then after the film (HelloStocks, Terry Smith: ROCE ≥ 25 % 5 lat + revenue up every year + OCF ≥ operating profit after tax): „chcę mieć spełnia metodę + to co na tym filmie”
→ `metoda.podwojenie` / `M.podwojenie(r, wd)` = 1 only when werdykt „spełnia” (book) AND `sm` = 1 (all three Smith traits; research 81 % doubled, loss 0 %), otherwise 0. ROCE alone (`rc`, kept in list rows) and Smith without the book are not marked.
Scanner: additive filter chips `#dodatki` (`DODATKI` in skaner.js: 🚀 Smith = ONLY the 3 Smith traits `sm` === 1 (the book part comes from the chosen tile / list; user: „Smith to 3 parametry … kafelek plus te parametry”), ROCE ≥ 25 % ×5 = `rc`; localStorage `fundamenta_filtr_dod`, device setting) NARROW (AND) the list chosen with a tile / `#wd` (user, Dec 2026: „wybieram kafelek … a jak wybiorę smitha lub inny z tej listy to mi zawęzi”); skipped while `#q` has text; old `fundamenta_filtr_wd` = `podw` migrates to krótka + Smith; + 🚀 „Smith” badge with the research numbers in the tooltip.
Recompute 2026-12: USA 9 (GOOGL, GOOG, MSFT, V, ORLY, AZO, MSCI, MANH, CRVL), GPW none (no marker); small sample, no portfolio edge vs SPY. ADP (Smith, verdict „obserwuj”), MA / PM (revenue not up 5/5) are not marked.

## Next work (`PLAN.md`)

User, Dec 2026: core = the book method for long-term stable stocks; plus a SATELLITE of 1–3 momentum stocks with a confirmed catalyst (Moderna-like),
found and judged with AI sentiment, without entering at the end of the move. `PLAN.md` holds the step-by-step plan (rules to decide, hard momentum data,
top-10 catalyst prompt, combined rule-based assessment, separate page, forward-test journal, position management) and the UI plan (name, charts, card,
scanner). Follow it; open decisions are marked „?”.

## Workflow

- After every pushed change ALWAYS open a new PR to `main` without asking (user, Nov 2026: „zawsze otwieraj nowy PR”); if the branch's PR is still open,
  it is updated by the push instead.

## Commands

```bash
pip install -r requirements.txt -r requirements-dev.txt
python spolki.py --cache /tmp/sec_cache      # cache = companyfacts extracts, reused for 6 days
python -m pytest -q && ruff check .
npm ci && npm test && npm run lint
cd docs && python3 -m http.server
```

## Research (`research/`)

Pre-registered backtests (protocol in `research/protokol.md` BEFORE each run, results in `research/rejestr.csv` and `research/wyniki/`), data in the
session's `/home/user/ndx` (not in the repo). Key results behind the site: stages 58 (consistent revenue growth predicts 5-year returns), 67–68 (7/7
screen: 15–30-slot portfolio 18–21 %/yr vs SPY 14 % in 2015–2026), 70–72 (low PEG helps stable growers), 74–75 (ROE / ROA / rising ROE / ROCE), 89 (position building: DCA + × 2 after a ≥ 15 % drop; PEG tilt
and waiting for cheap prices not better; lump sum beat 12 tranches 5/7), 90 (std-dev channel from a video: 89 % of trades profitable but only
+0.7 pp vs SPY over 12 months — buys in market-wide crashes; portfolio 5.4 %/yr vs SPY 14.5 %, mostly in cash), 91 (same on monthly closes, 12 variants: none beats SPY in both halves with idle
cash; best 120 months log −2σ 12.2 %/yr, DD −18 % vs SPY −34 %), 95 („Prosty wybór” 6-point counter: 5–6 pts 63 % beat the median in 3 years but
only in 2018–23, CI includes 0 → not on the site; Siła ≥ 7 alone +16 pp [+2.5; +26.8] → list filter), 96 (dividend paid 5 years: +5.8 pp / 36 m [+0.9; +13.1]; within
Jakość 7/7 or Siła ≥ 7 halves the loss rate (13 vs 27 %, 7 vs 20 %) and the worst decile — stability, matches the 💰 badge; PEGY ≈ PEG, both from past
growth do not pick winners), 97 (P/FCF among D/E < 1: thresholds 10–30 no effect, middle quintiles fewest losses, FCF ≤ 0 worst;
among D/E < 1 and Siła ≥ 7 cheap P/FCF is WORSE: ≤ 15 −34 pp [−48; −16], both halves — not yet used on the site), 98 (negative equity / no ROE, e.g. DELL: +10.7 pp / 36 m vs positive equity, losses 15 vs 23 %;
buybacks inside the group = noise → not a ROE substitute), 92 (Lynch sell signals: 1 of 12 confirmed — ⬇ for slow growers), 93 (other Lynch
rules: confirmed high net margin for stalwarts (+28 pp / 36 m, `nm_gorna_tercyla_stab` in `buduj`) and dividend raised 5 years for slow growers (+11 pp,
`dyw_rosnie_5`) — both on the card; buybacks contradicted (diluters +12 pp); the rest noise), 94 (stalwart after 2× — not worse, rule not
confirmed), 99 (suggested 6 / 2 / 1 portfolio by Lynch type from confirmed features: 12 m +6 pp but worse in 2012–17 (few stocks) → pre-registered rule failed, NOT on the site; 36 m +32 pp, fewer losers; stage 100 with 6 / 2 / 2: same picture, +5.5 pp / 12 m, not on the site), 101 (lifecycle phase 1–5: no phase differs, 3–4 vs rest −1.5 pp [−6.5; +3.0]; decline not worse; start more losers → description only), 102 (Weinstein price stages: stage 4 −4.3 pp / 12 m [−12.7; +2.3], −8.2 / 36 m [−15.1; −0.6]; rule failed; user did not want technical analysis → not on the site), 103 (Lynch life cycle: Dojrzewanie −11.0 pp / 36 m [−19.1; −0.8], both halves → ⚠ on the card; fast expansion not better), 104 (user's strategy „buy when entering a phase, sell at Schyłek” with the site's long-term phases: no phase gives an edge; holding stocks in 3 Dźwignia operacyjna −3.2 pp/yr [−4.3; −1.4] vs median, both halves; exits via decline rare → phases stay description only), 105 (same but entering only at a good price — user: „w momencie, kiedy PEG lub DCF mówi, że to dobry moment”: historical PEG 0–1 / 0–2 or DCF ≥ +15 %; no phase + price combination beats the market; Dźwignia + PEG 0–2 −4.1 pp/yr [−9.0; −1.3]; Start / Hiperwzrost almost never cheap; historical PEG uses past 5-year earnings growth, not forecasts), 106 (top 10 / 25 / 50 by market cap: top 25 cap-weighted 18.0 % vs SPY 15.0 % in 2012–26 but only thanks to 2019–26, ≈ SPY in 2010–18, deeper drawdowns), 107 (user: „kupuj top po fundamentach, wszystko spełnione, max 10, rewizja raz do roku”: Jakość 7/7 + 7/7 + no ⬇, top 10 by Siła — B 13.1 % vs SPY 14.7 %; 2012–18 lost (0–4 stocks: 5-year data from ~2015), 2019–26 20.9 % vs 17.2 %; rule failed), 108 (PEG with growth capped at 25 % per Lynch: „cheap only thanks to > 25 % growth” not worse, −0.3 pp / 36 m [−18.4; +32.6] → cap shown as info only), 109 (user: „faworyzuj spółki rosnące stabilnie przeszłe 5 lat revenue i EPS”: revenue up 5/5 and EPS ≥ 4/5 vs rest +3.9 pp / 36 m [−4.4; +11.2], both halves positive but CI includes 0; as priority in the top-10 portfolio no change (12.9–13.2 % vs 13.1 %) → rule failed; user only wanted the check, nothing added to the site), 110 (user: „revenue 5 lat z rzędu najważniejsze, EPS pójdzie za nią … liczy się 5–10 lat”: revenue up 5/5 vs rest +11.0 pp / 5 years [−6.5; +26.8], both halves positive, 3 years +3.5 — edge grows with horizon but CI includes 0; 10 years too few stocks; net income higher 5 years later in 79 % vs 69 % → rule failed; check only, nothing on the site), 111 (8 Buffett rules from Mary Buffett's book, user pasted a video; check only: 9 of 12 confirmed over 5 years — SG&A < 30 % of gross profit +59 pp (124 vs 61 %), capex < 25 % of net income +32, net margin > 20 % +29, gross margin > 40 % +27, debt ≤ 4× net income +17, EPS up 4 of 5 years +18, adjusted D/E < 0.8 +9; rules 3 + 6 + 8 together +66 pp; interest < 15 % and EPS 9 of 10 not confirmed; extra SEC tags in `r136a_sec_buffett.py` → /home/user/ndx/szer/sec111.json), 112 (check only: D/E quintiles no edge in the top 500 (Q1 15.0 vs Q5 12.5 %/yr, 5 years −1.3 pp n.s.); P/E < 50 and PEG < 3 vs expensive no edge; 5-year return = revenue 53 %, buybacks 14 %, margin 12 %, P/E + dividends 22 % — 1 year in the top quartile mostly P/E), 113 (user: „sprawdź inwestowanie w spółki z top 10 najwyższym potencjałem DCF”; check only: top 10 by historical DCF potential 12.4 %/yr, with FCF > 0 and D/E < 1 12.5 %, within Jakość 7/7 12.0 % vs SPY 14.7 % — worse in 2012–18, better in 2019–26; top decile of DCF potential vs rest no edge; highest DCF upside = value traps (LUMN, WBD, CNC, LUV)), 114 (user: „który model miał największą przewidywalność … przetestuj”; check only: residual-income V/P, EBIT/EV and Greenblatt EBIT/EV + ROCE — none predicts returns in the top 500 2012–26; V/P top decile −11 pp / 60 m, EBIT/EV −19; top 10 Greenblatt 14.7 %/yr = SPY, better 2012–18, worse 2019–26), 115 (user: „jak się ma kupowanie po DCF, PEG i historycznym P/E … fundamenty muszą być dobre”; check only: within quality pools no „cheap” signal helps — P/E in own lower 5-year tercile −13.6 pp / 36 m (both halves negative), DCF ≥ +15 % −2.5, PEG 0–2 −3.4; portfolios quality pool 13.6 %, + DCF 12.3, + PEG 12.7, + low P/E 11.8 vs SPY 14.7 %), 116 (user: „przetestuj: kupuj początkowo część, dokupuj, kiedy PEG < 2, jeżeli nadal jakość i siła”; check only, monthly contributions 2013–26, ≤ 10 stocks: the user's rule A 3.2 %/yr with idle cash at 0 % (81 % cash on average) / 14.1 % with waiting cash in SPY, old rule B 5.4 / 14.0, top-ups without PEG C 8.2 / 15.0, putting every contribution into the held quality stocks D 15.3 / 16.1, SPY 14.8 — the conditions keep most money waiting; PEG at top-ups −1 pp; no historical PEG 2013–15; rule unchanged, the user decides), 117 (user: „przeprowadź badania … wszystkie kombinacje … inwestor na 10–20 lat”; check only, discovery 2012–17 / holdout 2018–23, 37 features + composites + ridge model + 50 combos: QUALITY predicts, valuation does not — IC 60 m both periods Siła 0.15 / 0.18, SG&A ÷ gross profit 0.24 / 0.15, FCF margin 0.15 / 0.13; every valuation measure ≈ 0 or negative; holdout passed: Siła ≥ 7 +44.7 pp / 36 m, Buffett 3+6+8 (= 🏰 badge) +44.5, top 20 % quality composite +15.1, ridge model +7.1; „quality + cheap + momentum” combos +67 in discovery shrank to +6…+12 (CI incl. 0); portfolios top 20: model 22.6 % (2019–26 24.9 vs SPY 17.2), Siła ≥ 7 17.7, quality 16.8, quality + value 12.4, value 11.0, SPY 14.7 %), 118 (overall-score weights, discovery 2012–17 / holdout 2018–23: Siła + Buffett SG&A and capex rules won — IC 60 m 0.163 / 0.198 vs current 0.090 / 0.112; growth score alone ≈ 0, value ≈ 0; top-20 portfolios 18.8 % (Siła + Buffett), 18.5 % (Siła), 16.1 % (old), SPY 14.7 % → adopted on the site), 119 (user: „momentum z 12 miesięcy … żeby nie wpaść w pułapkę samych fundamentów”; check: price up ≥ +5 % / ≥ 0 / ≥ +20 % in the previous 12 m inside Siła ≥ 7 / Jakość 7/7 / 🏰 pools — none of 27 combinations confirmed; Siła ≥ 7 + rising +16.5 pp / 36 m [−27; +35], second half −20; fewer losses 13 vs 19 % in Siła and 16 vs 23 % in 🏰, none in Jakość 7/7; shown on the card as a fact only)), 120 (user: „przetestuj to co ten yt mówi” — skaner + model scoringowy + top 8 z top 15 + sektor-lider; check only, odpowiedniki z historii bez prognoz / rewizji analityków: CFO ÷ dług ≥ 40 % +15,5 pp / 60 m, pula S-przychody +30,1 pp / 60 m, momentum ≥ +20 % i sektor-lider bez przewagi; portfele top 8 (pula S, 0–45 spółek) 19,7–22,3 % vs SPY 14,7 % prawie wyłącznie z 2019–26, obsunięcie −40 %; nic na stronie), 121 (user: „dobre fundamenty: rosnące zarobki i sprzedaż, mały dług, duża wolna gotówka i rosnąca cena”; check only: R = przychody i zysk 1 rok ≥ +5 %, D/E ≤ 0,5, marża FCF ≥ 10 % (+ gotówka netto), cena 12 m ≥ +5 / +20 %; FCF ≥ 10 % + gotówka netto +24,6 pp / 60 m [+13,3; +39,9], R+D+G+C20 +19,6 pp / 36 m i +35,2 / 60 m, obie połowy dodatnie; sama cena w puli R+D+G niepotwierdzona (CI incl. 0); po 12 m brak przewagi; portfele równych wag 12–17 % vs SPY 14,7 %, tylko R+D+GN bez ceny bije SPY w obu połowach; pule 0–21 spółek; nic na stronie), 122 (user: „jak z pośród tych dobrych wybrać te, które dadzą akcjonariuszowi najwięcej zarobić”; check only, pule Siła ≥ 7 i FCF ≥ 10 % + gotówka netto: wypłaty (dywidendy + skup netto ÷ kapitalizacja), skup, dywidenda, mniej akcji, stopa FCF, wypłaty ÷ FCF, złożone C1 / C2 — żadna miara nie potwierdzona, wysoka stopa FCF i niskie rozwodnienie wewnątrz puli wręcz gorzej (−13 / −11,6 pp / 36 m); przewagę daje sama pula jakości, nie ranking wypłat; nic na stronie), 123 (test of the card's simple view: „zarabia + bezpieczna” +18,0 pp / 60 m [+8,5; +29,4], + przychody 3 l ≥ 5 %/rok +27,6 pp / 60 m [+5,3; +46,5], obie połowy dodatnie; światło „akcjonariusz zarabia” (wypłaty, akcje, cena 5 l) samo −8,7 pp / 60 m i nic nie dokłada → verdict on the card uses zarabia + bezpieczna + rośnie, payouts only informational), 124 (user: „sprawdź firmy z największą sprzedażą i największym FCF, te kupuje”; check only: kwotowa sprzedaż i kwotowy FCF bez przewagi (CI incl. 0, np. FCF górna 1/5 +2,7 pp / 36 m), marża FCF wyraźnie (+14,5 pp / 36 m, +44,9 / 60 m); portfele top 10 / 20 niespójne (SF 15,8 / 13,4 %, FCF 14,0 / 15,1 %, kapitalizacja 20,1 / 16,9 % dzięki 2019–26); nic na stronie), 125 (user: „sprawdź to FCF do wszystkich zobowiązań”; check only: FCF ≤ 0 −27,7 pp / 60 m [−43,9; −3,4]; FCF ÷ zobowiązania ogółem ≥ 20 % +14,2 pp / 60 m, > 40 % +25,8 pp / 60 m [+6,6; +47,6], obie połowy dodatnie, po 12 / 36 m bez przewagi, portfele nie biją SPY w obu połowach; słabsze niż marża FCF; nic na stronie), 127 (user: „co powtarzało się u spółek na plusie od każdej z 5 dat” — historia wstecz 2021–2025, check only, `wyniki/r152_etap127.md`: USA punkty `pk` nie przewidują zwrotu (Spearman +0,07…−0,07; bez kontroli kapitalizacji ujemne — artefakt przeżycia), stałe w każdym roku: dywidenda 5 lat, SBC, zysk z gotówką, marże netto / FCF, FCF i zysk z lat, przychody 5/5 gorzej; GPW punkty przewidują (Spearman +0,18…+0,35), pokrycie odsetek / dług netto ÷ EBIT +29 pp, ROCE +18; nic na stronie), 126 (user: „z tych spełniających 3 karty … które najlepsze, a które najgorsze”; ranking wewnątrz puli zarabia + bezpieczna: marża FCF +43,2 pp / 60 m, marża netto +40,6, FCF ÷ zobowiązania +36,8, Siła +38,4, złożone Q +49,3, Q2 +39,6, obie połowy dodatnie; wzrost przychodów, ROCE, niskie D/E bez przewagi, wzrost zysku 1 r gorzej; portfel top 10 wg Q 18,6 % vs pula 15,1 %, SPY 14,7 % → the ranking was shown on the site until the Nov 2026 refactor, then removed in favour of the Buffett + Lynch verdict). Portfel shows a „Skład wg typów Petera Lyncha” table (`typyPf`): NUMBER of stocks by type vs the USER'S target count (`S.celLiczba`, editable, default
6 stabilnie / 2 szybko / 2 wolno rosnące of 10 slots (user: „6/2/2”) = 1 ÷ `W.DOKUP.limit` — user: „więcej stabilnych …”, then „mówiłem o ilości spółek w portfelu i
procentowym udziale jednej spółki”), each stock's share of the account, Lynch's 20/40/40 and stage
86 medians for reference; informational, dokup rules unchanged.

## Audyt (grudzień 2026)

User agreed to points 1–4 of the audit („AI odpowiada na pytania, nie dostarcza liczb do werdyktu”), keeps the krótka lista as is:
- NO FINVIZ: `spolki.py` no longer calls Finviz (removed `finviz`, `ssr_rows`, `finviz_z_kart`): universe = Nasdaq list + `lista_z_kart` (name / sector
  / price / mcap from the last cards, also the fallback when Nasdaq fails, ≥ 400 stocks or nothing written), `dolacz_profil` = yfinance profile for ALL
  stocks (forward P/E → `fpe`; sector / name only for new stocks or missing sector). No `eps_next5` / `fv_data` any more: default growth = historical
  min(revenue, EBIT per-share CAGR) on both markets (`domyslna_prognoza` = SILNIK), profit = NI TTM (forward P/E dropped, see below); the user's value or the
  AI forecast (`prognoza_zysku`) wins. Other Finviz ratios in `ocena.metryki` are simply None now.
- Financial sector (`metoda.finansowa`: „Financial” USA / „Financial Services” GPW): sprawozdania checks `dlug_kapital` and `plynnosc` keep their keys
  (fz[3] / fz[4], so the krótka lista filters `dlug` / `plynnosc` apply) but are SUBSTITUTES (user, Dec 2026, variant a — „nd” let 76 % of financial
  „spełnia” stocks onto the krótka lista vs 24 % of the rest): `_bufor_kapitalu` = equity ÷ assets of the last FY (`BUFOR_KAPITALU` ≥ 8 % ok, ≥ 5 %
  czesc, else nie) and `_stabilny_zysk` = net income over the 5-year window (loss or ≥ 2 drops > `SPADEK_ZYSKU` 25 % y/y = nie, 1 drop czesc) — our
  thresholds, = SILNIK `buforKapitalu` / `stabilnyZysk`; card shows % / worst year (analiza.js matches the names „Bufor…” / „Stabilny…”). Recompute
  2026-12: krótka lista 40 → 38 (AMP, IBKR out on equity ÷ assets 3.4 / 2.6 % — structural: separate-account / customer assets), 14 financials left.
  Other financial „nd” checks (ROCE, FCF, receivables, interest, net debt, short debt) stay „nd” = no point and out of the maximum in `M.punkty`.
- Momentum „co widzi rynek”: ONE prompt = the top-10 list prompt (`AI.promptLista`) in Analiza; the card and the Analiza detail no longer have their
  own kurs prompt (card links to `przeglad.html#prz-mom-usa|gpw`, which scrolls there); stored kurs answers are still shown.
- Rekomendacja dla potwierdzonych: rules without AI first (`AI.rekomendacjaProsta`: sell signal / ⚠ trwałe / drogo → pomiń; valuation ≥ „raczej drogo”
  (user, Dec 2026: „progi za ostre, nie mam w co zainwestować”; ⏳ no longer blocks, only noted) → inwestuj unless correlation ≥ 0.7 with a higher „inwestuj” → obserwuj; rest obserwuj; `#porow-reguly`); the AI prompt stays as
  „Alternatywa: zapytaj AI” (user: „daj mi alternatywę w postaci AI … fajnie to porównać”).
- „Do odświeżenia” only for the krótka lista and the portfolio: `AI.stan(wpis, kw, pilnuj)`; pilnuj = false → stale answer stays „ok” with `dawna`.
- Verdict from AI numbers (AI report card or AI fill-ins) = `M.werdyktPill` „Spełnia metodę*” + „* liczby od AI”.
- Forecast prompt packages (`kandydaciPrognoz`): one share class per company name (GOOG / GOOGL → larger mcap) BEFORE the „pomiń” filter; order by
  krótka lista and points computed WITHOUT the AI forecasts (`bezAI` = w0 et / sp / sz), then ticker — saving a package never reshuffles the rest; with
  „pomiń” (default) the saved stocks drop out and package 1 shows the next ones.
- Compact card (user, Dec 2026: „straszne długie bloki tekstu … nie pozbywając się informacji … przystępniejsza forma”): nothing removed, only
  folded — `zasadaHTML` (each step's book rule = `<details class="zasada">`, first sentence in the summary), `check()` hides the explanation of
  ok / nd checks (`.check.zw`, click the row or ⓘ → `.otw`; problems stay open; step-1 gauge passed as the 5th arg `dodatek`, always visible),
  `przyp(tytul, html)` = ⓘ footnotes (thresholds, how to read), quarterly table and „Pamiętaj” in step 8 collapsed, #zbierz: 3-step strip
  `.kroki-ai`, prompt text in `details.pokaz-prompt` (copy works hidden; select fallback opens it), next model in `details.kolejny`. Panel button
  `#objasn` „Rozwiń wszystkie objaśnienia” (`body.objasnienia`, device setting `fundamenta_objasnienia` in `KOPIA.USTAWIENIA`). Long AI texts (forecast sources, management notes) = `skrotHTML` (~110 chars + „więcej”, URLs → domain links). Step 7 channel chart (user: „wykres nie ma ceny akcji. A w książce miał”): `kanalHistoria(g)` = monthly price of the last 5 years + past channel from NI TTM per share (EBIT after tax when NI > EBIT, shares hist.y[8] or mcap ÷ price) × today's growth, then the forward projection; styled like the book's p. 234 chart (dashed channel edges with end values, dotted „cena dziś (zakupu)” line, marker where the channel bottom crosses it, `WY.linia` options `punkty` and series `etykieta`); panel numbers also show ROCE and ROIC / ROE.
- Card layout (user, Dec 2026: „podstawowe operacje i podstawowe dane o spółce … po lewej, a po prawej wszystkie szczegółowe analizy”): `.uklad` =
  sticky left `aside.bok` (`naglowek()`: name, verdict, soft / risk markers, Obserwuj / Do portfela, summary sentence, 6 key numbers, short krótka box,
  vertical step map with a status line per step + „Zbierz dane z AI”, current step highlighted by `sledzKroki` / IntersectionObserver) and `.tresc`
  with #zbierz and steps; ≤ 1100 px the panel sits on top (map 3 / 2 columns); spolka.html has `body.szeroki`.
- Usprawnienia (user, Dec 2026: „zrób 1, 2, 5 i 6”): (1) the scanner saves the visible table order (spoza + potwierdzone + main, top to bottom) and
  the filter name to `fundamenta_nawigacja_v1` {rynek, nazwa, t}; the card panel shows `.bok-naw` ← prev / „i z n” / next → and keys ← → (not in
  inputs). (2) `#zmiany` „Co się zmieniło od ostatniej wizyty”: snapshot `fundamenta_migawka_v1` {rynek: {zapisano, dane, kl, sp, syg}} (krótka lista,
  spełnia metodę, sell signals of spelnia / krótka / watched / portfolio stocks), first visit saves silently, „Przejrzałem — schowaj” saves the
  current state; both keys are device settings in `KOPIA.USTAWIENIA`. (5) `#bok-zp` „Za / Przeciw” in the card panel (`zaPrzeciw`, max 3 each): sell
  signals (overvaluation from the user's valuation), ⚠ trwałe, expensive valuation, failed checks, the user's „nie” in step 5, ⏳ przejściowe, no / stale
  soft analysis vs the user's „tak”, cheap valuation, skaner 4/4, years up, margin, CFO + debt — rules only, no new AI prompt, never the verdict;
  refreshed by `ryzykaNag` / `rysujWycene`. (6) forecast packages with „pomiń” also skip stocks whose current soft analysis (`AI.stan` ok) has a
  `prognoza_zysku`.
- Card panel is live (user, Dec 2026: panel „drogo C/Z 38,7” vs step 7 „bardzo tanio 15,6” after pasting an AI forecast): `bokOdswiez` (called from
  `rysujWycene` / `ryzykaNag`) redraws `#bok-zdanie`, `#bok-zp`, `#bok-liczby` (badge „AI” when C/Z comes from the AI forecast), `#bok-krotka`,
  `#bok-mapa` (keeps the highlighted step) and `#miekka-nag`. Yahoo profile (`profil_yf`): an empty answer (rate limit → dict of None) is no longer
  cached for 6 days; up to 2 retry rounds (`pauza` 60 s, 2 threads, 1 s between requests); `fpe_data` (date) in the row and `m`; `lista_z_kart` keeps
  the card's `fpe` ≤ `FPE_DNI` (30) days old when Yahoo fails (rescaled by `aktualizuj_ceny`). Run 2026-12-08 had C/Z for only 1183 of 1961 stocks.
- The book method itself was never backtested (126 research stages tested other rules); a point-in-time test needs /home/user/ndx data.
- Pełna analiza spółki (user, Dec 2026: „połączyć analizę twardą + miękką i dać summary i werdykt … jak to się ma do sentymentu … jako sugestia. Nie porada
  inwestycyjna … AI będzie coraz lepsze”): the card prompt (`promptKarty` = `AI.prompt(opis, null, flagi, raportDlaAI())`) includes our WHOLE hard report
  (`AI.raportTwardy(o, {waluta, punkty, krotka, wycena})`: verdict, Warunki, krótka lista, steps 1–3 checks with values, last 6 FY, kurs, the user's
  valuation from step 7 (prompt re-built on „Kopiuj”), sell signals, quarters) and asks the field `podsumowanie` {sugestia dobra inwestycja / obserwuj /
  raczej nie, pewnosc, teza, za, przeciw, zgodnosc_z_metoda, fundamenty_vs_sentyment (separate point), co_zmieni_ocene, rozbieznosci} → `n.podsumowanie`,
  `dane().podsumowanie` [{model, …}], `AI.sugestia(a)` = vote weighted by pewnosc, tie → more cautious; card section `#pods` „Podsumowanie AI” after
  #zbierz, panel marker `#sug-nag`, scanner marker `AI.znacznikSugestii` next to the risk markers. SUGGESTION ONLY — never the verdict, points or order;
  no position size / target prices / exits.
- Prompt quality (user, Dec 2026: „prompt jest źle skonstruowany … dzieli to na dwie części, jeden blok kod, a drugi jako odpowiedź tekstowa”): the card
  prompt = intro (date, goal, „Jak pracować” 1–4) → `### Mój raport z liczbami` (thresholds, statuses explained, sell signals as „brak sygnału / SYGNAŁ”,
  no UI hints) → `### 1.`–`### 6.` (oceny, ryzyka, prognoza, zarząd, fakty + dane alternatywne, flagi) → `### 7. Podsumowanie` (a field of THE SAME
  object) → `### Format odpowiedzi` LAST: `ZASADY_JSON`, the template in a ```json block (must be valid JSON — tested; the old template had unescaped
  quotes in `prognoza_zysku.zrodlo`), top-level `"uwagi"` for any extra text (`n.uwagi`, shown in #pods) and `AI.koniecJSON(ostatni)` = final
  checklist line. Every other prompt (promptLista / Prognozy / Potwierdzone / Kurs, RAPORT.promptUzupelnienia, PRZ.prompt — template now in ```json
  with "uwagi") ends with the same checklist.
- Skaner awaryjny (AI) REMOVED (user, Dec 2026: „usuń tę alternatywę AI do skanowania, bez sensu. Nie działał”): awaryjny.js / awaryjny-widok.js /
  awaryjny.html, the „Dane pobrane / Awaryjny (AI)” switch, `polaczAwaryjny` and its tests are gone; skaner.js removes the old localStorage keys
  `fundamenta_awaryjny_v1` / `fundamenta_tryb_skanera`. Lessons: GPT lists of candidates guessed famous names (19 of 103 met the method), screeners block
  bots, the browser cannot read SEC / Nasdaq / Yahoo (no CORS). If a data source breaks, fix the source in `spolki.py` / `gpw.py` (user: GPW stays on
  biznesradar, ESEF not wanted). Kept from that work: „✎ Edytuj prompt” in pola.js (every prompt is editable, `POLA.PROMPT`, card `#kopiuj` keeps an
  edited prompt via `data-edytowany`) and `RAPORT.kursZAI` ADR > `ADR_MAKS` handling.
- USA valuation WITHOUT Yahoo forward P/E (user, Dec 2026: „pozbędziemy się tego słabego sposobu wycena i użyjemy AI promptu”, option a): 
  `domyslna_prognoza` (= SILNIK `domyslnaPrognoza`) on both markets = NI TTM (EBIT after tax when NI > EBIT) + historical growth until the user's value or
  the AI forecast (card soft analysis or the scanner's shared forecast prompt `#prog`) replaces it; `m.zysk_prog` = forecast from an AI report card
  (`RAPORT.karta`, source `PROGNOZA_RAPORTU`). `fpe` is still downloaded with the Yahoo profile (sectors) but not used for valuation. Recompute
  2026-12-08: USA krótka lista 26 → 19 (ABM, CSW, DXPE, EXLS, OSW, POWL, USLM dropped), GPW unchanged.
- Forecast from EPS (user, Dec 2026, AVGO: the model gave only revenue and EPS, „Użyj w wycenie” did nothing, step 7 said to run the AI analysis
  although it existed): `prognoza_zysku` also has `eps_nastepny_rok` + `akcje_mln`; the prompts ask for zysk = EPS × shares when the consensus gives
  only EPS and for non-GAAP figures instead of null (noted in zrodlo); `prognozaZ` computes it (`zEps`), `AI.prognozaWyceny(wpis, akcje)` falls back to
  EPS × current shares (card: mcap ÷ price, scanner: mc ÷ cena); the card button shows only when there is a profit or growth to use, otherwise
  an explanation; `#w-bez` says the AI analysis gave no profit forecast when one exists. `AI.podsumowanieHTML` layout: teza box, Za / Przeciw and
  Metoda / Sentyment as `.pods-box` pairs, „Co zmieni ocenę” table sorted by date, model `uwagi` collapsed at the bottom.

## Strategia długoterminowa i Ohlson (user, Dec 2026)

User: „strategia długoterminowa … pierwszy rok zysków nie zakładam, inwestycja zwraca się w 3 roku, największy zysk po 5 latach — Buffett i Lynch. Cierpliwość i czas na rynku bije momentum i sentyment. Sentyment tylko rozszerza analizę, nie jest wyznacznikiem … ekspozycja na największe spółki USA wzrostowe (Fast Growers Lyncha) + GPW (główna część)”. Skutki:
- Prompty prognoz (karta, sekcja 3, i `promptPrognozy`) szukają PRZEDE WSZYSTKIM estymacji 3–5-letnich (`wzrost_zysku_5_lat_proc_rocznie`, `wzrost_zysku_3_lata_proc_rocznie`, `zysk_netto_za_3_lata_mln`, `zysk_netto_za_5_lat_mln`, `wzrost_przychodow_5_lat_proc_rocznie`, `pewnosc_dlugoterminowa`, `zrodlo_dlugoterminowe`); roczna prognoza jest pomocnicza. `AI.prognozaZ`: `wzrost` = 5 l ?? 3 l ?? ogólny (stare odpowiedzi działają), karta pokazuje linię „Długoterminowo (3–5 lat)”. Momentum i sentyment zostają dodatkiem, nigdy werdyktem.
- 18. kontrola sprawozdań `ohlson` (INFORMACYJNA, bez punktu — `M.punkty` liczy `fz.slice(0, 17)`): prawdopodobieństwo bankructwa wg Ohlsona (O-score z CFO zamiast „funduszy”, `OHLSON` 10 % / 50 %, `OHLSON_DEFLATOR` 6); tylko USA i nie-finansowe, GPW / finanse = „nd”. Fałszywe alarmy: ujemny kapitał po skupach (FICO, DPZ, VRSN, WING) — opisane w notce kontroli. `metoda.py` = `silnik.js`.

## Skaner wzrostowy USA — baza dla rynku szerokiego (user, Dec 2026)

User (screenshot of the author's growth screener): „skaner z książki był bardziej pod GPW … lepiej zastosować to co autor aktualnie szuka na rynku szerokim” → for USA the default list (`#wd` option `szeroki`, `fundamenta_filtr_wd`) is the author's screener; GPW keeps the book scanner / krótka lista (the option and the funnel `#blok-szeroki` / `#lejek3` are hidden there). `metoda.szeroki(karta, spr, rynek)` = JS `SILNIK.szeroki` (in `k.metoda.szeroki` {s, kontrole}; list fields `sw` = 8 statuses, `sws` 1 / 0 / null; USA only): market cap ≥ 5 bn USD (`SZEROKI.kapitalizacja`, the screenshot of the full screener, user, Dec 2026), debt ÷ assets ≤ 50 % (`m.debt_assets`), OCF TTM ÷ debt ≥ 0.4 (`m.ocf_dlug`; the author's screener has „CFO to debt (quarterly) ≥ 0.1” = ≈ 0.4 over 12 months — user, Dec 2026, checking the screenshot), interest coverage > 2, current ratio > 1 (last FY), Ohlson < 10 % (check `ohlson`), median of 5 annual revenue growths ≥ 8 % (`m.rev_lata`, ≥ 4 values), median EPS growth 5 y ≥ 8 % (`m.eps_growth_median5`, ≥ 4 observations); financial sector „nd” for debt / CFO / interest / liquidity; missing data does NOT pass (`s` = null). Overlap tiles in `#lejek3` (user: „jak się ma do spełnia metodę? pokrywa się czy rozszerza?”): `l3-o1` screener ∧ spełnia, `l3-o2` only screener (widens), `l3-o3` spełnia outside the screener (narrows). Recompute 2026-12 with cap ≥ 5 bn: screener 114, spełnia 131, both 35, only screener 79, only book 96 (fails: CFO ÷ debt 41, liquidity 29, cap 27, revenue 22). Forecast conditions (EPS next 2 y ≥ 7 %, revenue 2 y ≥ 5 %, EPS 5 y ≥ 7 %) cannot be computed (no analyst data): the prompts ask `wzrost_eps_2_lata_proc_rocznie`, `wzrost_przychodow_2_lata_proc_rocznie`, `wzrost_zysku_5_lat_proc_rocznie` (`prognozaZ` → `wzrost2`, `przychody2`, `wzrost5`) and the additive chip `📈 Prognozy AI` (`DODATKI.prog`, `progiAI`; no saved forecast = fails) plus the last tile `l3-p`. The book verdict, krótka lista and points stay untouched; informational, not advice.
User, Dec 2026: the author's scoring model is NOT built here („scoring robimy już my na karcie, sam oceniam … sprawdzam fundamenty i P/S do jego mediany z 3 lat”) — only the screener; a scoring column was added and removed again, do not bring it back unasked.
Ichimoku REMOVED completely (user, Dec 2026: „usuń ichimoku całkowicie gdzie tylko jest, nie wracam do tego”): card section `#kichi`, `M.ichimoku`, `ichimoku.html`, the Momentum scanner, `momentum/ohlc.py`, candle data, `skrypty/`, CI steps and tests are gone. Do not bring it back unasked.
Collapsible card steps (user, Dec 2026: „uprościć kartę spółki bez pozbywania się danych … tylko istotne rzeczy do decyzji”): `krok()` = `<details class="krok-d">` with a one-line result under the title (`krokZ({wynik, otwarty})`); open by default only when the status is nie / częściowo / brak or an action is needed (no current soft analysis, unrated risks stay closed, overvaluation, sell signals); `#kmom` closed; `#objasn` „Pokaż wszystko” opens every step, map links / hash open the target step (`otworzKrok`). Nothing removed. MSFT desktop 11.8k → 8.1k px.
P/S chart (user, Dec 2026: „wykres P/S ratio i mediana z 3y”): card step 6 (`psHTML()` after the payback table, `#ps-wyk`) — `M.psSeria(karta)` (metoda.js, test in metoda.test.js): weekly P/S = price × shares ÷ revenue of the last 4 quarters (available 45 days after the quarter end; shares interpolated between FY ends hist.y[8] and hist.ltm[5], today's split-adjusted shares; adjusted prices), median of the last 3 years as a dashed line, today vs median in %; works for GPW too; plus a label `M.psOcena` (user: „pod swoją medianą to raczej dobry moment na zakup”): ≤ −10 % „raczej dobry moment”, ≥ +10 % „raczej drogo”, between „blisko mediany” (`PS_PROG`, ours); one valuation measure — no points, no verdict. Caveat: research stage 115 found no edge for „cheap vs own history” (P/E in the lower 5-year tercile −13.6 pp / 36 m), the label is the user's own rule.

## Mniej kafelków i poprawka danych V / MA (user, Dec 2026)

User: „nie widzę MA / Visa w naszych rankingach” and „za dużo kafelków … zostaw tylko istotne z punktu fundamentalnego”.
- Scanner: ONE row of tiles in `#lejek` (`lejek()` in skaner.js, ids `k-0` Wszystkie, `k-1` Skaner 4 z 4, `k-2` + regularny wzrost, `k-3` Spełnia metodę, `k-4` Krótka lista, USA only: `k-5` Spełnia metodę + Smith (= `M.podwojenie`), `k-sz` Skaner wzrostowy (autor)); `#lejek2` / `#lejek3` / `#blok-szeroki` and the per-guideline tiles are gone — the reasons per stock stay in the card's „Krótka lista” box; texts folded in `details.przyp` „Co oznaczają kafelki”. The 🚀 / 📈 / ROCE chips and the `#wd` options are unchanged.
- `fundamenty.polacz(…, najwieksza=True)` (revenue): a tag that is systematically > 1.15× (median on common dates) the tag with the newest data is dropped — MA tagged gross revenue before rebates in RevenueFromContract… for 2018–2021 next to net revenue in Revenues, so the series mixed definitions (revenue CAGR 5 % instead of ~15 %, MA „obserwuj” instead of „spełnia”).
- Shares for multi-class filers (V, MA: one stale dei value from 2010): `akcje_na` falls back to weighted diluted shares (`shd_zapas`) also when dei exists; `hist.ltm[5]` = `akcje_ltm()` (fresh dei, else the latest diluted share count, else None — never a years-old number). V has no share counts at all in companyfacts (only per class) → totals, as before.
- MA and V cards were re-read from SEC locally (hist + m from `metryki`), the rest gets the fix at the next „Dane spółek” run. After the recompute MA = „spełnia” (out of the krótka lista only on liabilities ÷ equity ≥ 2, buybacks shrink equity), V = „spełnia” (falling operating margin, current ratio 0.97, overvaluation).

## Audyt danych (user, Dec 2026: „sprawdź … czy nie mamy więcej takich błędów … nie możemy mieć takich błędów”)

Systematic check of all cards (FY vs 4 quarters, jumps, shares, mcap ÷ price vs SEC shares, EBIT > revenue, P/S) → fixes, all in the SEC pipeline (cache `v` 15):
- Banks USA (`fundamenty.przychody_banku`): bank = InterestIncomeExpenseNet + NoninterestIncome / interest income tag, or RevenuesNetOfInterestExpense →
  revenue = RevenuesNetOfInterestExpense, else NII + noninterest income (`_wynik_odsetkowy_i_nieodsetkowy`), never RevenueFromContract… alone (fees only:
  WFC, MS, GS, TFC, FITB, RF, SYF had no / fee-only revenue); IFRS banks (ING, HSBC) `przychody_banku_ifrs` = InterestRevenueExpense + FeeAndCommission…
  like GPW; `ex.rev_bank` → `m.przych_zr` „bank_usa” / „bank” (texts `PRZYCH_ZR` in metoda.py = silnik.js, `RAPORT.definicje`); polacz WITHOUT `najwieksza`.
- Bank detection guard `fundamenty.wyglada_na_bank`: bank revenue of the last FY must be ≥ 30 % of the largest ordinary revenue tag (YUMC, CLH, KNTK,
  SSD report interest income too — they got 0.09 bn instead of 11.8 bn in the first pass); compared with sales tags, „Revenues” only when there are none
  and no NoninterestIncome (savings banks: Revenues = gross interest income, TFSL); the bank series must reach within 100 days of the newest ordinary
  revenue year (stale NII of ECPG 2015, RITM 2019, NHI 2023, TROW, AGNC wiped their revenue); bank revenue never includes gross „Revenues”; bank tags
  read in the reporting currency (NMR JPY).
- `polacz(najwieksza)` compares tags only on the LAST 3 common dates (IHG's old „Revenue” tag 2015–2017 = fees only dropped the full tag).
- Shares: dei vs diluted median > 1.5× apart → all years from diluted (`m.akcje_zr` „rozwodnione”); `akcje_ltm` from diluted > 1.5× off the last FY
  → the median of the last 3 FY (≤ 1200 days) values (RRR: quarterly diluted swings between class A only 59 M and A + B 103 M).
- Utilities: tag RegulatedAndUnregulatedOperatingRevenue (XEL, DTE had no revenue); REITs: OperatingLeaseLeaseIncome (CPT); `polacz(najwieksza)` main tag = newest date, tie → larger value (else CPT's tiny RevenueFromContract… dropped the rent as „another definition”).
- New holding CIK (XOM 2025 → old CIK 34088): `spolki.z_poprzednikiem` / `fundamenty.poprzednik` + `scal_fakty` merge the predecessor's facts when the
  own history has < 3 annual revenue years and the revenue overlaps; filing agents (Workiva 1628280 etc., `AGENCI_SEC`) are never a predecessor.
- Cache: empty extracts store `v` too (refetched after a version bump); the Yahoo profile cache counts as full only with `marketCap`.
- dei share counts in thousands / × 1000 (PKG): `akcje_bez_bledow` rescales readings > 20× off the diluted count (else drops them); only a PLAUSIBLE
  count (`AKCJE_ZAKRES` 1 mln – 1 bln) is a reference — MCD, CAMT, NVMI, CYTK, NTNX, LOAR tag weighted diluted shares in thousands / millions, NMR × 10⁶
  (the first v13 run „fixed” their correct dei counts to 714 / 45 828 / 2.9·10¹⁵); then the median of plausible dei, else of plausible diluted (WMG dei
  ~1055); `rozwodnione_bez_bledow` rescales implausible diluted rows to the nearest plausible dei (≤ 400 days, k = 1 first — Seaboard really has ~1 M
  shares), without a reference they stay as they are.
- `kwartalne`: a „3-month” value equal to the full year (AZZ) is skipped, the quarter = FY − 9M.
- Nasdaq market cap wrong (WMB 174 instead of 86 bn): `spolki.popraw_kapitalizacje` — Nasdaq vs Yahoo (`mc_yf` from the profile) > 1.5× and SEC shares ×
  price agree with Yahoo ± 25 % → Yahoo.
- ADRs and multi-class shares (SEC count ≠ mcap ÷ price, ~100 stocks): JS `M.skalaAkcji(karta)` rescales historical share counts in the P/S chart and the
  step-7 channel (per-share CAGR uses ratios, unaffected).
- Consensus audit (user, Dec 2026: „zapytaj też inny model … konsensus”): our own pass + an independent data audit + a code review by a second model;
  fixes: capex missing for a FY where the company reports capex → sum of 4 quarters, else FCF None (never FCF = OCF; URI, RL), last capex fallback tag
  SegmentExpenditureAdditionToLongLivedAssets (URI 2025); missing middle quarter = 9M − Q1 − Q3 (URI, EIX, DOW); `polacz(najwieksza)` main tag = the
  largest among tags with data ≤ 120 days from the newest date, only older tags can be dropped as „another definition”; share reference = median of the
  diluted rows ≤ 200 days (FITB / MAAS had a bogus 6 M / 1 M row); `wyglada_na_bank` always checks the ratio (also vs „Revenues”, dates ±10 days);
  `akcje_ltm` prefers the shortest period; GPW `gpw._bez_przyszlosci`: a biznesradar column dated in the future (PKO 2026 quarters read as 2028) takes
  the year from „2026/Q1”, otherwise dropped. Cache `v` 15. Left as known limits: Up-C / multi-class share counts (KNTK class A only → per-share
  CAGR overstated, still passes), CSW debt tag 2025-03, IFRS bank revenue = NII + fees (US = NII + all non-interest income).
Known limits (not auto-fixable): restated years (first-filing policy → FY ≠ Σ 4Q after discontinued ops, e.g. RTX 2020), reverse mergers (AHR), foreign
filers that stopped XBRL (TSM, TM, HMC: > 550 days → no SEC data), old unadjusted splits beyond yfinance's 5 years (WRB 2018), multi-class stocks where
Nasdaq / Yahoo / SEC count classes differently (FOX, HEI, CWEN). Audit script idea: compare every card's annual revenue with Σ 4 quarters and mcap ÷ price
with the SEC share count after each „Dane spółek” run.
