/* Rdzeń metody „historia + przyszłość” — te same wzory co momentum/metoda.py (testy w obu językach).
   Ładowany w przeglądarce jako window.M, w Node przez require(). */
"use strict";
(function (root) {
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const KANAL = 0.30, OPTYMIZM = 1.25, LATA_WYPRZEDZENIA = 3;

    const PROGI = {
        GPW: { przychody: 0.07, ebit: 0.07, kapitalizacja: 300e6, lata_wyplat: 4, waluta: "PLN" },
        USA: { przychody: 0.10, ebit: 0.10, kapitalizacja: 2e9, lata_wyplat: 4, waluta: "USD" },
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
        { k: "spelnia", n: "Spełnia metodę", z: "skaner 4/4, regularny wzrost przychodów i EBIT, kurs w długim trendzie (s. 221–228)" },
        { k: "dzwignia", n: "Dźwignia operacyjna — marża operacyjna rośnie", z: "s. 222 i 242" },
        { k: "dlug", n: "Zobowiązania poniżej 2× kapitału własnego", z: "„dług dwa–trzy razy większy niż kapitał własny — spółka mocno finansuje swój rozwój długiem” (s. 265); spółki finansowe: kapitał własny ÷ aktywa co najmniej 5 % (nasz próg)" },
        { k: "plynnosc", n: "Płynność bieżąca powyżej 1", z: "aktywa obrotowe ÷ zobowiązania krótkoterminowe > 1 — „firma ma czym spłacić bieżące zobowiązania” (s. 266); spółki finansowe: zysk netto bez straty i bez dwóch spadków o ponad 25 % r/r w 5 latach (nasz próg)" },
        { k: "dowozi", n: "Wyniki dowożone (nie 3–4 słabsze kwartały)", z: "„od trzech czy czterech kwartałów nasza spółka zdecydowanie nie dowozi” (s. 236, 249–250)" },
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
    function krotka(r, wd) {
        const fz = r.fz || [], sz = Array.isArray(r.sz) ? r.sz : null;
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
        const l = [...(sk || r.sk || []), ...(r.h || []), ...(r.fz || []).slice(0, 17)];
        const nd = l.filter((s) => s === "nd").length;
        const suma = l.reduce((a, s) => a + pkt(s), 0) + (rokPoRoku(r) ? 1 : 0)
            + (r.sz ? r.sz.reduce((a, s) => a + pkt(s), 0) : Math.max(0, 2 - (r.sp || 0)));   // sygnały sprzedaży: brak sygnału (ok) = 1, sygnał lub brak danych = 0
        const max = PUNKTY_MAX - nd;
        return max > 0 ? Math.round(suma / max * PUNKTY_MAX * 10) / 10 : 0;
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

    /** Ichimoku (użytkownik, grudzień 2026) — SAMA WIZUALIZACJA, bez progów, punktów i werdyktu. Najpierw miesięczny (60 miesięcy z 5 lat to za mało:
     *  Kijun startuje po 26, chmura po 78 okresach), więc domyślnie TYGODNIOWY z tych samych 5 lat notowań (okres "t"); "m" = miesięczny jak wcześniej.
     *  Karta ma tylko zamknięcia: maksimum / minimum okresu = najwyższe / najniższe zamknięcie tygodniowe w okresie (przybliżenie).
     *  Standard 9 / 26 / 52: Tenkan, Kijun, Chikou (zamknięcie narysowane 26 okresów wstecz), Senkou A / B przesunięte 26 okresów w przód (x ma 26 przyszłych okresów).
     *  odczyt: kurs vs Kijun, Tenkan vs Kijun (+ ostatnie przecięcie), Chikou vs kurs sprzed 26 okresów, kurs vs chmura. Zwraca null przy < 60 okresach. */
    function ichimoku(d, c, okres = "t") {
        const mp = new Map();
        (d || []).forEach((x, i) => {
            if (!ok((c || [])[i]) || c[i] <= 0) return;
            const k = okres === "m" ? x.slice(0, 7) : x, w = mp.get(k);
            if (!w) mp.set(k, { x, h: c[i], l: c[i], c: c[i] });
            else { w.x = x; w.h = Math.max(w.h, c[i]); w.l = Math.min(w.l, c[i]); w.c = c[i]; }
        });
        const m = [...mp.values()], n = m.length, P = 26;
        if (n < 60) return null;
        const sr = (i, k) => { if (i < k - 1) return null; let h = -Infinity, l = Infinity; for (let j = i - k + 1; j <= i; j++) { h = Math.max(h, m[j].h); l = Math.min(l, m[j].l); } return (h + l) / 2; };
        const N = n + P, nul = () => Array(N).fill(null);
        const close = nul(), tenkan = nul(), kijun = nul(), chikou = nul(), a = nul(), b = nul(), x = m.map((r) => r.x);
        const t0 = Date.parse(x[n - 1] + "T00:00:00Z");
        for (let j = 1; j <= P; j++) {
            if (okres === "m") { const dt = new Date(t0); dt.setUTCDate(15); dt.setUTCMonth(dt.getUTCMonth() + j); x.push(dt.toISOString().slice(0, 10)); }
            else x.push(new Date(t0 + j * 7 * 864e5).toISOString().slice(0, 10));
        }
        for (let i = 0; i < n; i++) {
            close[i] = m[i].c; tenkan[i] = sr(i, 9); kijun[i] = sr(i, 26);
            if (i + P < n) chikou[i] = m[i + P].c;
            if (ok(tenkan[i]) && ok(kijun[i])) a[i + P] = (tenkan[i] + kijun[i]) / 2;
            const sb = sr(i, 52); if (ok(sb)) b[i + P] = sb;
        }
        const L = n - 1, cl = close[L], gora = Math.max(a[L] ?? -Infinity, b[L] ?? -Infinity), dol = Math.min(a[L] ?? Infinity, b[L] ?? Infinity);
        let przeciecie = null;
        // ostatnie przecięcie Tenkan / Kijun (równość = brak zmiany znaku, liczy się ostatni niezerowy znak)
        let teraz = 0, od = L;
        for (let i = L; i >= 0 && ok(tenkan[i]) && ok(kijun[i]); i--) {
            const z = Math.sign(tenkan[i] - kijun[i]);
            if (!z) continue;
            if (!teraz) { teraz = z; od = i; continue; }
            if (z !== teraz) { przeciecie = { i: od, x: x[od], wGore: teraz > 0, okresow: L - od }; break; }
            od = i;
        }
        const odczyt = {
            kijun: ok(kijun[L]) ? cl / kijun[L] - 1 : null,
            tenkanNad: ok(tenkan[L]) && ok(kijun[L]) ? tenkan[L] >= kijun[L] : null, przeciecie,
            chikou: L - P >= 0 ? cl / close[L - P] - 1 : null,
            chmura: ok(a[L]) && ok(b[L]) ? (cl > gora ? "nad" : cl < dol ? "pod" : "w") : null,
        };
        return { x, n, okres, close, tenkan, kijun, chikou, a, b, odczyt };
    }

    const M = { PROGI, KANAL, OPTYMIZM, LATA_WYPRZEDZENIA, ok, num, pct, kwota, cena, esc, etykieta, rokZwrotu, tabelaZwrotu, kanal, lataWyprzedzenia, wycena, KROTKA, krotka, rokPoRoku, podwojenie, naKrotkiej, lataWzrostu, PUNKTY_MAX, punkty, WYCENA, WERDYKT, werdyktPill, STATUS, SPRZEDAZ, pill, FAZA, FUNDAMENTY, ruchSkrot, ruchHTML, psSeria, skalaAkcji, psOcena, PS_PROG, ichimoku };
    if (typeof module !== "undefined" && module.exports) module.exports = M;
    else root.M = M;
})(typeof window !== "undefined" ? window : this);
