/* Rdzeń metody „historia + przyszłość” — te same wzory co momentum/metoda.py (testy w obu językach).
   Ładowany w przeglądarce jako window.M, w Node przez require(). */
"use strict";
(function (root) {
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const KANAL = 0.30, OPTYMIZM = 1.25, LATA_WYPRZEDZENIA = 3;

    const PROGI = {
        GPW: { przychody: 0.07, ebit: 0.07, kapitalizacja: 300e6, lata_wyplat: 4, waluta: "PLN" },
        USA: { przychody: 0.10, ebit: 0.10, kapitalizacja: 2e9, lata_wyplat: 4, jakosc: 80, zwrot: 0.10, waluta: "USD" },   // jakosc = próg „Jakościowa” (= JAKOSC_SPELNIA); zwrot = oczekiwany zwrot krótkiej listy (= metoda.ZWROT_MIN)
    };

    // --- formatowanie (polskie przecinki) ---
    const num = (x, d = 1) => ok(x) ? x.toLocaleString("pl-PL", { minimumFractionDigits: d, maximumFractionDigits: d }) : "–";
    const pct = (x, d = 1, znak = true) => ok(x) ? (znak && x > 0 ? "+" : "") + num(x * 100, d) + "%" : "–";
    function kwota(x, waluta, d) {
        if (!ok(x)) return "–";
        const a = Math.abs(x), s = x < 0 ? "−" : "";
        const [v, jedn] = a >= 1e12 ? [a / 1e12, " bln"] : a >= 1e9 ? [a / 1e9, " mld"] : a >= 1e6 ? [a / 1e6, " mln"] : a >= 1e3 ? [a / 1e3, " tys."] : [a, ""];
        const dd = d != null ? d : (jedn ? (v >= 100 ? 0 : 1) : 2);
        return waluta === "USD" ? s + "$" + num(v, dd) + jedn : s + num(v, dd) + jedn + " zł";
    }
    const cena = (x, waluta) => ok(x) ? (waluta === "USD" ? "$" + num(x, 2) : num(x, 2) + " zł") : "–";
    const esc = (x) => String(x == null ? "" : x).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

    // --- wycena (s. 246–248) ---
    function etykieta(stosunek) {
        if (!ok(stosunek)) return null;
        if (stosunek >= 1.5) return "bardzo_tanio";
        if (stosunek >= 1.1) return "atrakcyjnie";
        if (stosunek >= 0.8) return "odpowiednio";
        if (stosunek > 0.5) return "raczej_drogo";
        return "drogo";
    }
    function rokZwrotu(cz, wzrost, maxLat = 30) {
        let suma = 0;
        for (let n = 1; n <= maxLat; n++) { suma += Math.pow(1 + wzrost, n - 1); if (suma >= cz) return n; }
        return null;
    }
    function tabelaZwrotu(cenaAkcji, eps, wzrost, lata = 10) {
        const rows = []; let suma = 0;
        for (let n = 1; n <= lata; n++) { const e = eps * Math.pow(1 + wzrost, n - 1); suma += e; rows.push({ rok: n, eps: e, suma, zwrot: suma >= cenaAkcji }); }
        return rows;
    }
    function kanal(cenaAkcji, eps, wzrost) {
        if (!ok(eps) || eps <= 0 || !ok(wzrost) || wzrost <= 0) return null;
        const wartosc = eps * wzrost * 100, dol = wartosc * (1 - KANAL);
        return { wartosc, dol, gora: wartosc * (1 + KANAL), lata_dol: dol >= cenaAkcji ? 0 : Math.log(cenaAkcji / dol) / Math.log(1 + wzrost) };
    }
    function lataWyprzedzenia(cenaAkcji, eps, wzrost) {
        if (!ok(eps) || eps <= 0 || !ok(wzrost) || wzrost <= 0) return null;
        const w = eps * wzrost * 100;
        return w >= cenaAkcji ? 0 : Math.log(cenaAkcji / w) / Math.log(1 + wzrost);
    }
    function wycena(kapitalizacja, zysk, wzrost, cenaAkcji) {
        if (!kapitalizacja || !ok(zysk) || zysk <= 0 || !ok(wzrost)) return null;
        const cz = kapitalizacja / zysk, stosunek = cz > 0 ? wzrost * 100 / cz : null;
        const out = { cz, wzrost, stosunek, etykieta: etykieta(stosunek), zwrot_lat: rokZwrotu(cz, wzrost) };
        if (cenaAkcji) { out.kanal = kanal(cenaAkcji, cenaAkcji / cz, wzrost); out.wyprzedza_lat = lataWyprzedzenia(cenaAkcji, cenaAkcji / cz, wzrost * OPTYMIZM); }
        return out;
    }

    // --- krótka lista = wszystkie mierzalne wytyczne z książki (s. 221–266), krok po kroku; reszta (biznes, ryzyka) → analiza miękka z AI.
    // Użytkownik, grudzień 2026: odsiewają dług i płynność (autor podaje liczby), CFO zostaje flagą do sprawdzenia przez AI („nie musi od razu
    // oznaczać problemów, ale warto sprawdzić”, s. 262); wycena odsiewa tylko „kosmicznie” drogie („za jakość trzeba płacić”, s. 223, 233, 248);
    // przychody rok po roku 5 z 5 („najlepiej”, s. 221) = punkt w rankingu, nie filtr.
    const KROTKA = [
        { k: "spelnia", n: "Spełnia metodę", z: "GPW: skaner 4/4, regularny wzrost, kurs w długim trendzie (s. 221–228); USA: jakościowa — Jakość ≥ 80 (próg do zmiany w skanerze), ROIC ≥ 8 % w ≥ 80 % lat, zysk i przychody na akcję rosną" },
        { k: "dzwignia", n: "Dźwignia operacyjna — marża operacyjna rośnie", z: "s. 222 i 242" },
        { k: "dlug", n: "Zobowiązania poniżej 2× kapitału własnego", z: "„dług dwa–trzy razy większy niż kapitał własny — spółka mocno finansuje swój rozwój długiem” (s. 265); spółki finansowe: kapitał własny ÷ aktywa co najmniej 5 % (nasz próg)" },
        { k: "plynnosc", n: "Płynność bieżąca powyżej 1", z: "aktywa obrotowe ÷ zobowiązania krótkoterminowe > 1 — „firma ma czym spłacić bieżące zobowiązania” (s. 266); spółki finansowe: zysk netto bez straty i bez dwóch spadków o ponad 25 % r/r w 5 latach (nasz próg)" },
        { k: "dowozi", n: "Wyniki dowożone (nie 3–4 słabsze kwartały)", z: "„od trzech czy czterech kwartałów nasza spółka zdecydowanie nie dowozi” (s. 236, 249–250)" },
        { k: "zwrot", n: "Oczekiwany zwrot ≥ 10 % rocznie (USA)", z: "stopa FCF + wzrost wygasający do PKB + zmiana mnożnika do mediany spółki — Bogle; Grinold i Kroner 2002; T. Smith; 10 % = długoterminowy zwrot akcji USA (Siegel)" },
        { k: "bez_przewart", n: "Wycena nie wyprzedza wartości o lata", z: "„kosmicznie wysoka cena” — wycena o kilka lat przed wartością nawet w optymistycznym scenariuszu (s. 248, 250)" },
    ];
    function lataWzrostu(wart) {
        let w = 0, n = 0;
        for (let i = 1; i < (wart || []).length; i++) if (ok(wart[i - 1]) && ok(wart[i])) { n++; if (wart[i] > wart[i - 1]) w++; }
        return [w, n];
    }
    // przychody rosły rok po roku w każdym z 5 lat — ideał z s. 221, punkt w rankingu
    function rokPoRoku(r) { const [w, n] = lataWzrostu((r.wr || []).slice(-6)); return n >= 5 && w === n; }
    // r: wiersz listy (wd, h, fz, sz, sp) — zwraca { warunek: true/false }; „brak danych” i „nie dotyczy” nie odsiewają
    // USA: dług i bezpieczeństwo są w ocenie jakości (r.jk), krótka lista = spełnia (jakość + wzrost) + dowozi + bez przewartościowania
    // USA: wycena = oczekiwany zwrot (r.oz) ≥ progu (`prog` z pola w skanerze, domyślnie PROGI.USA.zwrot); bez wyceny (ujemny FCF, < 4 lat raportów) nie wchodzi (= metoda.krotka)
    function krotka(r, wd, prog) {
        const fz = r.fz || [], sz = Array.isArray(r.sz) ? r.sz : null;
        if (Array.isArray(r.jk)) return { spelnia: (wd || r.wd) === "spelnia", dowozi: sz ? sz[0] !== "nie" : !r.sp, zwrot: ok(r.oz) && r.oz >= (prog ?? PROGI.USA.zwrot) };   // = metoda.krotka: bez wyceny nie wchodzi
        return { spelnia: (wd || r.wd) === "spelnia", dzwignia: (r.h || [])[2] === "ok", dlug: fz[3] !== "nie", plynnosc: fz[4] !== "nie",
            dowozi: sz ? sz[0] !== "nie" : !r.sp, bez_przewart: sz ? sz[1] !== "nie" : !r.sp };
    }
    /** Kandydat na podwojenie (własne badanie, etap 145; = metoda.podwojenie): „spełnia” metodę z książki + pełny Smith z filmu (`sm` = 1). 1 / 0, nie zmienia werdyktu. */
    function podwojenie(r, wd) {
        return (wd || r.wd) === "spelnia" && r.sm === 1 ? 1 : 0;
    }
    const naKrotkiej = (r, wd) => Object.values(krotka(r, wd)).every(Boolean);
    // Ile warunków metody spółka spełnia — do kolejności „od najlepszej do najgorszej”: liczymy warunki z książki
    // jak inwestor, który je odhacza — spełniony (✓) = 1, częściowo (◐) = ½, niespełniony / brak danych = 0. Skaner (4) + historia: przychody, EBIT, dźwignia, kurs (4) + przychody rok po roku (1)
    // + sprawozdania (6) + ROCE ≥ 25% (1, nasze) + brak sygnałów sprzedaży (2: brak sygnału = 1, sygnał lub brak danych = 0). Wyceny tu nie ma — przy równej liczbie punktów decyduje ona.
    const PUNKTY_MAX = 28;
    // „Nie dotyczy” (np. zadłużenie i płynność banku) nie daje punktu i nie liczy się do maksimum: wynik = zdobyte ÷ możliwe do sprawdzenia × 28
    // (użytkownik, grudzień 2026: „nd” = 1 punkt faworyzował finanse — średnio 9 z 17 kontroli sprawozdań za darmo).
    const pkt = (s) => s === "ok" ? 1 : s === "czesc" ? 0.5 : 0;
    function punkty(r, sk, kl) {
        if (Array.isArray(r.jk)) return ok(r.jp) ? Math.round(r.jp * PUNKTY_MAX) / 100 : 0;   // USA: ocena jakości 0–100 przeskalowana do 28
        const l = [...(sk || r.sk || []), ...(r.h || []), ...(r.fz || []).slice(0, 17)];
        const nd = l.filter((s) => s === "nd").length;
        const suma = l.reduce((a, s) => a + pkt(s), 0) + (rokPoRoku(r) ? 1 : 0)
            + (r.sz ? r.sz.reduce((a, s) => a + pkt(s), 0) : Math.max(0, 2 - (r.sp || 0)));   // sygnały sprzedaży: brak sygnału (ok) = 1, sygnał lub brak danych = 0
        const max = PUNKTY_MAX - nd;
        return max > 0 ? Math.round(suma / max * PUNKTY_MAX * 10) / 10 : 0;
    }

    // --- ocena jakości USA (metoda.jakosc): 6 filarów, wskaźniki (percentyl w USA) i źródła z literatury ---
    const JAKOSC_FILARY = {
        rentownosc: { n: "Rentowność", z: "Novy-Marx 2013; Ball i in. 2016; Fama-French 2015; Quality Minus Junk (Asness i in. 2019); S&P 500 Quality i MSCI Quality (ROE); Buffett — dobry zwrot z kapitału przy małym długu; T. Smith „Investing for Growth” i AKO „Quality Investing” (ROCE, marża brutto)" },
        trwalosc: { n: "Trwałość przewagi", z: "Fama-French 2000 (wysoka rentowność wraca do średniej — liczy się trwałość); Berkshire: „consistent earning power”; Fundsmith (T. Smith): stale wysoki zwrot z kapitału; Dorsey „The Little Book That Builds Wealth” (Morningstar: ROIC ponad koszt kapitału przez lata); MSCI Quality (zmienność zysku)" },
        wzrost: { n: "Wzrost", z: "Quality Minus Junk (wzrost zysku i rentowności); Chan, Karceski, Lakonishok 2003 — przeszłe tempo wzrostu przychodów się nie powtarza" },
        zyski: { n: "Jakość zysków", z: "Sloan 1996; Beneish 1999; Thomas i Zhang 2002 (zapasy); Piotroski 2000; S&P 500 Quality (memoriał); T. Smith (zysk zamieniany na gotówkę)" },
        bezpieczenstwo: { n: "Bezpieczeństwo", z: "Quality Minus Junk; Ohlson 1980; Altman 1968; Campbell, Hilscher, Szilagyi 2008; Frazzini i Pedersen 2014 „Betting Against Beta” (niska beta); S&P 500 Quality i MSCI Quality (dźwignia, dług ÷ kapitał)" },
        alokacja: { n: "Alokacja kapitału", z: "Pontiff-Woodgate 2008; McLean i in. 2009 (emisja akcji, 41 krajów); Cooper, Gulen, Schill 2008 (wzrost aktywów, przejęcia)" },
    };
    // f: format — p procent, g procent ze znakiem (zmiana), x mnożnik, n liczba, s status
    const JAKOSC_WSK = {
        gpa: { n: "Zysk brutto ÷ aktywa", f: "p" }, cfoa: { n: "Przepływy operacyjne ÷ aktywa (3 lata)", f: "p" },
        roic: { n: "ROIC (3 lata)", f: "p" }, marza_op: { n: "Marża operacyjna (5 lat)", f: "p" }, marza_fcf: { n: "Marża FCF (5 lat)", f: "p" }, marza_brutto: { n: "Marża brutto (5 lat) — siła cenowa", f: "p" },
        lata_roic: { n: "Lata z ROIC > 8 % (koszt kapitału)", f: "p" }, stab_gm: { n: "Zmienność marży brutto (10 lat)", f: "p" },
        stab_mop: { n: "Zmienność marży operacyjnej (10 lat)", f: "p" }, roic_przyr: { n: "Przyrostowy ROIC (5 lat)", f: "g" },
        wzrost5: { n: "Przychody na akcję (5 lat, rocznie)", f: "g" }, wzrost10: { n: "Przychody na akcję (10 lat, rocznie; informacja)", f: "g" },
        ebit_ps: { n: "EBIT na akcję (5 lat, rocznie)", f: "g" }, fcf_ps: { n: "FCF na akcję (5 lat, rocznie)", f: "g" },
        regularnosc: { n: "Lata wzrostu przychodów (10 lat)", f: "p" }, przejecia: { n: "Przejęcia ÷ przychody (5 lat)", f: "p" },
        reinwestycja: { n: "Wzrost z reinwestycji (reinwestycja × ROIC; informacja)", f: "p" }, rd: { n: "R&D ÷ przychody (informacja)", f: "p" },
        odroczone: { n: "Przychody odroczone (3 lata, rocznie; informacja)", f: "g" },
        accruals: { n: "Memoriał: (zysk − CFO) ÷ aktywa", f: "p" }, cfo_ni: { n: "CFO ÷ zysk netto (5 lat)", f: "x" },
        beneish: { n: "Beneish M-score", f: "n" }, sbc: { n: "Programy akcyjne (SBC) ÷ przychody (informacja)", f: "p" },
        naleznosci: { n: "Należności vs przychody (pkt proc./rok)", f: "g" }, zapasy: { n: "Zapasy vs przychody (pkt proc./rok)", f: "g" },
        dlug_ebitda: { n: "Dług netto ÷ EBITDA", f: "x" }, pokrycie: { n: "Pokrycie odsetek", f: "x" }, dlug_aktywa: { n: "Dług ÷ aktywa", f: "p" },
        ohlson: { n: "Ryzyko bankructwa (Ohlson)", f: "p" }, altman: { n: "Altman Z", f: "n" }, zm_roa: { n: "Zmienność ROA (10 lat)", f: "p" }, beta: { n: "Beta do S&P 500 (5 lat, tygodniowo)", f: "n" },
        wnip: { n: "Wartość firmy i niematerialne ÷ aktywa (informacja)", f: "p" },
        akcje: { n: "Zmiana liczby akcji (5 lat, rocznie)", f: "g" }, wyplaty: { n: "Skup i dywidendy z FCF", f: "s" }, capex_da: { n: "Capex ÷ amortyzacja (5 lat, informacja)", f: "x" },
        roe: { n: "ROE (3 lata)", f: "p" }, roa: { n: "ROA (3 lata)", f: "p" }, lata_roe: { n: "Lata z ROE > 10 %", f: "p" }, stab_roe: { n: "Zmienność ROE (10 lat)", f: "p" },
        eps_ps: { n: "Zysk na akcję (5 lat, rocznie)", f: "g" }, bufor: { n: "Kapitał własny ÷ aktywa", f: "p" }, spadki: { n: "Lata ze spadkiem zysku > 25 %", f: "p" },
    };
    const JAKOSC_FLAGI = {
        fcf_ujemny: "Ujemny FCF w 3 z 5 lat", strata_op: "Strata operacyjna w ostatnim roku", emisja: "Akcji przybywa > 5 % rocznie",
        ohlson: "Ryzyko bankructwa (Ohlson) ≥ 50 %", beneish: "Beneish > −1,78 i zysk bez pokrycia w gotówce (możliwa manipulacja)", dlug: "Dług netto > 4 × EBITDA",
        strata: "Strata netto w ostatnim roku", bufor: "Kapitał własny < 5 % aktywów",
    };
    // czerwone flagi jakości do promptu AI (karta i zbiorczy prompt skanera): „[klucz] nazwa: liczby — pytanie”; [klucz] dopasowuje odpowiedź (AI.flagiJakosci)
    const FLAGA_WSK = { fcf_ujemny: ["marza_fcf"], emisja: ["akcje"], ohlson: ["ohlson"], beneish: ["beneish", "accruals", "cfo_ni"], dlug: ["dlug_ebitda"], bufor: ["bufor"] };
    function flagiJakosciTekst(J) {
        if (!J || !(J.flagi || []).length) return [];
        const v = Object.fromEntries((J.wsk || []).map((x) => [x.k, x.v]));
        return J.flagi.map((f) => `[${f}] ${JAKOSC_FLAGI[f] || f}${(FLAGA_WSK[f] || []).filter((k) => ok(v[k])).map((k, i) => `${i ? "," : ":"} ${(JAKOSC_WSK[k] || {}).n || k} ${jakoscWart(k, v[k])}`).join("")} — czy ma uzasadnienie, czy to realne ryzyko dla tezy?`);
    }
    const jakoscKlasa = (jp) => !ok(jp) ? "brak" : jp >= 70 ? "ok" : jp >= 50 ? "czesc" : "nie";
    // wartość wskaźnika do wyświetlenia
    function jakoscWart(k, v) {
        const d = JAKOSC_WSK[k] || {};
        if (!ok(v)) return "–";
        if (d.f === "s") return { ok: "tak", czesc: "częściowo", nie: "nie (z długu)" }[v] || v;
        if (d.f === "x") return num(v, 1) + "×";
        if (d.f === "n") return num(v, 2);
        return pct(v, 1, d.f === "g");
    }

    // --- słowniki etykiet ---
    const WYCENA = {
        bardzo_tanio: { t: "Bardzo tanio", k: "dobry", o: "Wzrost zysku co najmniej 1,5× wyższy niż C/Z." },
        atrakcyjnie: { t: "Atrakcyjna wycena", k2: "Atrakcyjnie", k: "dobry", o: "Wzrost zysku wyższy niż C/Z." },
        odpowiednio: { t: "Wycena odpowiednia", k2: "Odpowiednio", k: "neutr", o: "Wzrost zysku mniej więcej równy C/Z." },
        raczej_drogo: { t: "Raczej drogo", k: "uwaga", o: "Wzrost zysku niższy niż C/Z." },
        drogo: { t: "Drogo", k: "zly", o: "Wzrost zysku co najwyżej o połowę niższy niż C/Z." },
    };
    const WERDYKT = {
        spelnia: { t: "Spełnia metodę", k: "dobry", i: "✓", o: "Skaner 4/4, regularny wzrost przychodów i EBIT, kurs w długim trendzie." },
        obserwuj: { t: "Do obserwacji", k: "uwaga", i: "◐", o: "Większość warunków spełniona — sprawdź, czego brakuje." },
        odrzuc: { t: "Odrzucona", k: "zly", i: "✕", o: "Nie spełnia podstawowych warunków historii." },
    };
    const STATUS = {
        ok: { t: "Spełnione", k: "dobry", i: "✓" },
        czesc: { t: "Częściowo", k: "uwaga", i: "◐" },
        nie: { t: "Nie spełnia", k: "zly", i: "✕" },
        brak: { t: "Brak danych", k: "brak", i: "?" },
        nd: { t: "Nie dotyczy", k: "neutr", i: "–" },
    };
    const SPRZEDAZ = { ok: { t: "Brak sygnału", k: "dobry", i: "✓" }, nie: { t: "Sygnał ostrzegawczy", k: "zly", i: "!" }, brak: { t: "Brak danych", k: "brak", i: "?" } };

    const pill = (slownik, klucz, tekst) => {
        const s = slownik[klucz] || STATUS.brak;
        return `<span class="pill ${s.k}">${s.i ? `<i aria-hidden="true">${s.i}</i>` : ""}${esc(tekst || s.t)}</span>`;
    };

    // USA (ocena jakości): „spełnia” = spółka jakościowa
    const werdyktTekst = (wd, rynek) => rynek === "USA" && wd === "spelnia" ? "Jakościowa" : (WERDYKT[wd] || WERDYKT.odrzuc).t;
    // filary jakości (USA) jako 6 pionowych pasków 0–100 + czerwone flagi
    const filaryHTML = (jk, jf) => `<span class="filary" title="${Object.values(JAKOSC_FILARY).map((f, i) => f.n + ": " + (ok((jk || [])[i]) ? Math.round(jk[i]) : "–")).join(" · ")}">`
        + Object.keys(JAKOSC_FILARY).map((_, i) => { const v = (jk || [])[i]; return `<i class="${!ok(v) ? "brak" : v >= 70 ? "ok" : v >= 40 ? "czesc" : "nie"}" style="height:${ok(v) ? Math.max(8, v) : 8}%"></i>`; }).join("")
        + "</span>" + ((jf || []).length ? ` <span class="ostrz" title="${esc(jf.map((f) => JAKOSC_FLAGI[f] || f).join("; "))}">⚑ ${jf.length}</span>` : "");
    // werdykt policzony z liczb od AI (raport spoza listy albo braki uzupełnione z AI) → „Spełnia metodę*” z dopiskiem: niepotwierdzony,
    // dopóki nie sprawdzisz źródeł (audyt, grudzień 2026: AI ma odpowiadać na pytania, nie dostarczać liczb do werdyktu bez oznaczenia)
    const werdyktPill = (wd, zAI, tekst) => {
        const gw = zAI && wd !== "odrzuc", s = WERDYKT[wd] || WERDYKT.odrzuc;
        return pill(WERDYKT, wd, (tekst || s.t) + (gw ? "*" : ""))
            + (gw ? ' <small class="ai-gw" title="Werdykt policzony z liczb podanych przez AI — niepotwierdzony, dopóki nie sprawdzisz źródeł (sekcja „Raport z AI” lub krok 1 na karcie)">* liczby od AI</small>' : "");
    };

    // --- ruch kursu dla list momentum (metoda.ruch / SILNIK.ruch; etap 2 planu satelity) — fakty, nie werdykt ---
    const FAZA = {
        wczesna: { t: "Faza wczesna", k: "dobry", i: "↗", o: "Ruch mniej niż +60% od dołka z roku, przyspiesza, kurs nad rosnącą SMA10, brak sygnałów późnej fazy." },
        srodkowa: { t: "Faza środkowa", k: "uwaga", i: "→", o: "Ani wczesna, ani późna: najwyżej jeden sygnał późnej fazy." },
        pozna: { t: "Faza późna", k: "zly", i: "⚠", o: "Co najmniej 2 sygnały późnej fazy — ryzyko wejścia na końcu ruchu." },
    };
    const FUNDAMENTY = {
        ok: { t: "Fundamenty dołączają", k: "dobry", i: "✓" }, czesc: { t: "Fundamenty częściowo", k: "uwaga", i: "◐" },
        nie: { t: "Fundamenty nie dołączają", k: "zly", i: "✕" }, brak: { t: "Fundamenty: brak danych", k: "brak", i: "?" },
    };
    const POZNE = {
        od_dolka: (v) => `kurs ${pct(v, 0)} od dołka z 52 tygodni (≥ +200%)`,
        nad_sma40: (v) => `kurs ${pct(v, 0)} nad średnią 40-tygodniową (≥ +60%)`,
        zmiennosc: (v) => `zmienność ${num(v, 1)}× mediany (≥ 1,5×)`,
        emisja: (v) => `akcji przybyło ${pct(v, 1)} r/r — kapitalizacja rośnie też nowymi akcjami (emisja)`,
        slabnie: () => "trend słabnie: kurs pod SMA10 albo SMA10 spada",
    };
    const tn = (b) => b === true ? '<b class="plus">tak</b>' : b === false ? '<b class="minus">nie</b>' : '<span class="mut">brak danych</span>';
    /** Krótki opis do tabel: znacznik fazy + fundamenty. */
    const ruchSkrot = (r) => r ? `${r.faza ? pill(FAZA, r.faza) : '<span class="mut male">kurs nie rośnie</span>'} ${pill(FUNDAMENTY, r.fundamenty || "brak")}` : '<span class="mut">–</span>';
    /** Pełny blok na kartę / Analizę. */
    function ruchHTML(r) {
        if (!r) return "";
        const w = [
            ["Zwrot 1 / 3 / 6 / 12 miesięcy", `${pct(r.r1m, 0)} / ${pct(r.r3m, 0)} / ${pct(r.r6, 0)} / ${pct(r.r1, 0)}`],
            ["Ruch przyspiesza (ostatnie 3 m szybciej niż poprzednie 3 m)", tn(r.przyspiesza)],
            ["Kurs względem SMA10 (10 tygodni)", `${pct(r.nad_sma10, 1)} · SMA10 w 4 tyg. ${pct(r.sma10_nach, 1)}`],
            ["Kurs względem średniej 40 tygodni", pct(r.nad_sma40, 0)],
            ["Od dołka / od szczytu z 52 tygodni", `${pct(r.od_dolka, 0)} / ${pct(r.od_szczytu, 0)}`],
            ["Zmienność teraz ÷ mediana", ok(r.zm_x) ? num(r.zm_x, 1) + "×" : "–"],
            ["Liczba akcji r/r (emisja = +, skup = −)", ok(r.akcje_rr) ? pct(r.akcje_rr, 1) + (ok(r.kap_rr) ? ` · kapitalizacja r/r ${pct(r.kap_rr, 0)}` : "") : "–"],
            ["Przychody ostatni kwartał r/r · przyspieszają", `${pct(r.przych_rr, 0)} · ${tn(r.przych_przysp)}`],
            ["EBIT 12 m lepszy niż rok wcześniej", tn(r.ebit_lepszy) + (r.ebit_zysk ? " · <b>wyszedł ze straty</b>" : "")],
            ["Marża EBIT 12 m vs rok wcześniej", `${pct(r.marza, 1, false)} vs ${pct(r.marza_rok, 1, false)} · ${tn(r.marza_lepsza)}`],
        ];
        return `<div class="ruch"><h3>Twarde dane ruchu kursu</h3>
          <p>${ruchSkrot(r)}</p>
          ${r.faza ? `<p class="male mut">${esc(FAZA[r.faza].o)}</p>` : ""}
          ${(r.pozne || []).length ? `<ul class="male">${r.pozne.map(([k, v]) => `<li>${esc(POZNE[k] ? POZNE[k](v) : k)}</li>`).join("")}</ul>` : ""}
          <table class="ruch-tab"><tbody>${w.map(([a, b]) => `<tr><td>${a}</td><td class="n">${b}</td></tr>`).join("")}</tbody></table>
          <p class="male mut">Z notowań tygodniowych i sprawozdań kwartalnych. Progi nasze, do sprawdzenia w praktyce. Nie zmienia werdyktu metody.</p></div>`;
    }

    /** P/S w czasie (użytkownik, grudzień 2026: „wykres P/S ratio i mediana z 3 lat”): cena × akcje ÷ przychody z 12 miesięcy, dla każdego tygodnia z notowań.
     *  Przychody z 4 kolejnych kwartałów dostępne po 45 dniach od końca kwartału (bez znajomości przyszłości), liczba akcji interpolowana między końcami lat
     *  obrotowych (w dzisiejszych akcjach po splitach) i ostatnim kwartałem. Ceny skorygowane (dywidendy obniżają dawne P/S o ułamek procenta).
     *  Zwraca {d, ps, mediana3, teraz, odMediany} albo null, gdy brakuje danych. */
    /** Mnożnik liczby akcji z raportów do akcji, w których jest notowana cena (audyt, grudzień 2026: ADR = kilka akcji zwykłych — AMX 20×, BSAC 400×;
     *  kilka klas akcji — CME, CMCSA). Kapitalizacja ÷ cena vs ostatnia liczba akcji z raportu; w granicach 0,8–1,25 = 1 (zwykła różnica dat). */
    function skalaAkcji(karta) {
        const m = (karta && karta.m) || {}, h = (karta && karta.hist) || {};
        const zRap = h.ltm && ok(h.ltm[5]) && h.ltm[5] > 0 ? h.ltm[5] : ((h.y || []).filter((r) => r && ok(r[8]) && r[8] > 0).pop() || [])[8];
        if (!ok(m.mcap) || !ok(m.price) || m.price <= 0 || !ok(zRap)) return 1;
        const k = m.mcap / m.price / zRap;
        return k > 0.8 && k < 1.25 ? 1 : k;
    }

    function psSeria(karta) {
        const ce = (karta && karta.ceny) || {}, h = (karta && karta.hist) || {}, d = ce.d || [], c = ce.c || [];
        const t = (x) => Date.parse(x), dni = (a, b) => (t(b) - t(a)) / 864e5;
        const q = (h.q || []).filter((r) => r && r[0] && ok(r[1])).sort((a, b) => t(a[0]) - t(b[0]));
        const sk = skalaAkcji(karta);
        const ak = (h.y || []).filter((r) => r && r[0] && ok(r[8]) && r[8] > 0).map((r) => [t(r[0]), r[8] * sk]);
        if (h.ltm && h.ltm[0] && ok(h.ltm[5]) && h.ltm[5] > 0) ak.push([t(h.ltm[0]), h.ltm[5] * sk]);
        ak.sort((a, b) => a[0] - b[0]);
        if (d.length < 30 || q.length < 4 || !ak.length) return null;
        const ttm = [];
        for (let i = 3; i < q.length; i++) {
            let dobre = true;
            for (let j = i - 3; j < i; j++) { const g = dni(q[j][0], q[j + 1][0]); if (g < 60 || g > 115) dobre = false; }
            if (dobre) ttm.push({ kon: t(q[i][0]), rev: q[i][1] + q[i - 1][1] + q[i - 2][1] + q[i - 3][1] });
        }
        const akcje = (x) => {
            if (x <= ak[0][0]) return ak[0][1];
            for (let i = 1; i < ak.length; i++) if (x <= ak[i][0]) return ak[i - 1][1] + (ak[i][1] - ak[i - 1][1]) * (x - ak[i - 1][0]) / (ak[i][0] - ak[i - 1][0] || 1);
            return ak[ak.length - 1][1];
        };
        const dat = [], ps = [];
        d.forEach((x, i) => {
            if (!ok(c[i]) || c[i] <= 0) return;
            const lim = t(x) - 45 * 864e5;
            let r = null;
            for (let j = ttm.length - 1; j >= 0; j--) if (ttm[j].kon <= lim) { r = ttm[j]; break; }
            if (!r || r.rev <= 0) return;
            dat.push(x); ps.push(c[i] * akcje(t(x)) / r.rev);
        });
        if (ps.length < 30) return null;
        const od = t(dat[dat.length - 1]) - 3 * 365 * 864e5, o3 = ps.filter((_, i) => t(dat[i]) >= od).sort((a, b) => a - b);
        if (o3.length < 26) return null;
        const n = o3.length, mediana3 = n % 2 ? o3[(n - 1) / 2] : (o3[n / 2 - 1] + o3[n / 2]) / 2, teraz = ps[ps.length - 1];
        return { d: dat, ps, mediana3, teraz, odMediany: teraz / mediana3 - 1 };
    }

    /** Ocena P/S względem własnej mediany z 3 lat (użytkownik, grudzień 2026: „pod swoją medianą to raczej dobry moment na zakup”): próg ±10 % (nasz). */
    const PS_PROG = 0.10;
    function psOcena(odMediany) {
        if (!ok(odMediany)) return null;
        return odMediany <= -PS_PROG ? { k: "tanio", t: "Poniżej mediany — raczej dobry moment na zakup", kl: "plus" }
            : odMediany >= PS_PROG ? { k: "drogo", t: "Powyżej mediany — raczej drogo względem własnej historii", kl: "minus" }
            : { k: "srodek", t: "Blisko mediany — cena typowa dla ostatnich 3 lat", kl: "mut" };
    }

    // znacznik „rentowna, mało inwestuje” (karta.ri = [EBIT ÷ kapitał, wzrost aktywów]; metoda.oznacz_rentowne) — tylko informacja
    const opisRI = (ri) => `Lepsza inwestycja wg danych K. Frencha: wysoka rentowność (EBIT ÷ kapitał własny ${Math.round(ri[0] * 100)} %, górne 25 % USA) i małe inwestycje (aktywa ${ri[1] < 0 ? "" : "+"}${Math.round(ri[1] * 100)} % r/r, dolne 25 %). Nie zmienia werdyktu ani kolejności.`;
    const M = { opisRI, flagiJakosciTekst, JAKOSC_FILARY, JAKOSC_WSK, JAKOSC_FLAGI, jakoscKlasa, jakoscWart, werdyktTekst, filaryHTML, PROGI, KANAL, OPTYMIZM, LATA_WYPRZEDZENIA, ok, num, pct, kwota, cena, esc, etykieta, rokZwrotu, tabelaZwrotu, kanal, lataWyprzedzenia, wycena, KROTKA, krotka, rokPoRoku, podwojenie, naKrotkiej, lataWzrostu, PUNKTY_MAX, punkty, WYCENA, WERDYKT, werdyktPill, STATUS, SPRZEDAZ, pill, FAZA, FUNDAMENTY, ruchSkrot, ruchHTML, psSeria, skalaAkcji, psOcena, PS_PROG  };
    if (typeof module !== "undefined" && module.exports) module.exports = M;
    else root.M = M;
})(typeof window !== "undefined" ? window : this);
