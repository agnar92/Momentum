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

    // --- krótka lista (s. 221–251): spośród „spełnia” zostają spółki najbliższe ideałowi z książki ---
    const KROTKA = [
        { k: "spelnia", n: "Spełnia metodę", z: "skaner 4/4, regularny wzrost przychodów i EBIT, kurs w długim trendzie (s. 221–228)" },
        { k: "rok_po_roku", n: "Przychody rosły rok po roku (5 z 5 lat)", z: "„Najlepiej, żeby przychody rosły rok po roku” (s. 221)" },
        { k: "dzwignia", n: "Dźwignia operacyjna — marża operacyjna rośnie", z: "s. 222 i 242" },
        { k: "wycena", n: "Wycena co najmniej odpowiednia", z: "wzrost zysku ≥ ok. C/Z (s. 246); „nie kupić ich kosmicznie drogo” (s. 237, 248)" },
        { k: "bez_sygnalu", n: "Brak sygnału sprzedaży", z: "wyniki dowożone, wycena nie wyprzedza wartości o lata (s. 249–251)" },
    ];
    const WYCENA_OK = ["bardzo_tanio", "atrakcyjnie", "odpowiednio"];
    function lataWzrostu(wart) {
        let w = 0, n = 0;
        for (let i = 1; i < (wart || []).length; i++) if (ok(wart[i - 1]) && ok(wart[i])) { n++; if (wart[i] > wart[i - 1]) w++; }
        return [w, n];
    }
    // r: wiersz listy (wd, wr, h, et, sp) — zwraca { warunek: true/false }
    function krotka(r, wd) {
        const [w, n] = lataWzrostu((r.wr || []).slice(-6));
        return { spelnia: (wd || r.wd) === "spelnia", rok_po_roku: n >= 5 && w === n, dzwignia: (r.h || [])[2] === "ok",
            wycena: WYCENA_OK.includes(r.et), bez_sygnalu: !r.sp };
    }
    const naKrotkiej = (r, wd) => Object.values(krotka(r, wd)).every(Boolean);
    // Ile warunków metody spółka spełnia — do kolejności „od najlepszej do najgorszej”: liczymy warunki z książki
    // jak inwestor, który je odhacza — spełniony (✓) = 1, częściowo (◐) = ½, niespełniony / brak danych = 0. Skaner (4) + historia: przychody, EBIT, dźwignia, kurs (4) + przychody rok po roku (1)
    // + sprawozdania (6) + brak sygnałów sprzedaży (2: brak sygnału = 1, sygnał lub brak danych = 0). Wyceny tu nie ma — przy równej liczbie punktów decyduje ona.
    const PUNKTY_MAX = 17;
    const pkt = (s) => s === "ok" ? 1 : s === "czesc" ? 0.5 : 0;
    function punkty(r, sk, kl) {
        const suma = (l) => (l || []).reduce((a, s) => a + pkt(s), 0);
        return suma(sk || r.sk) + suma(r.h) + ((kl || krotka(r)).rok_po_roku ? 1 : 0) + suma((r.fz || []).slice(0, 6))
            + (r.sz ? suma(r.sz) : Math.max(0, 2 - (r.sp || 0)));   // sygnały sprzedaży: „nie dotyczy” (ok) = 1, sygnał lub brak danych = 0
    }
    // za co spółka straciła punkty (użytkownik, grudzień 2026: „nie ufam kolejności” → przy każdej spółce: czego brakuje i czym różni się od spółki wyżej)
    const PUNKTY_N = {
        sk: ["przychody 5 l. (CAGR)", "EBIT 5 l. (CAGR)", "kapitalizacja", "lata z wypłatami"],
        h: ["regularne przychody", "regularny EBIT", "dźwignia operacyjna", "trend kursu"],
        fz: ["zysk potwierdzony gotówką (CFO)", "CFO rośnie", "FCF dodatni", "dług ÷ kapitał", "płynność bieżąca", "wypłaty z FCF, nie z długu"],
        sz: ["sygnał: nie dowozi wyników", "sygnał: przewartościowanie"],
    };
    /** Straty punktów: [{k, n, s, ile}] (ile = 1 albo ½), w kolejności kroków metody. */
    function punktyStraty(r, sk, kl) {
        const l = [];
        const dodaj = (gr, st) => PUNKTY_N[gr].forEach((n, i) => { const v = (st || [])[i], ile = 1 - pkt(v); if (ile > 0) l.push({ k: gr + i, n, s: v || "brak", ile }); });
        dodaj("sk", sk || r.sk); dodaj("h", r.h);
        if (!(kl || krotka(r)).rok_po_roku) l.push({ k: "rpr", n: "przychody rok po roku (5 z 5)", s: "nie", ile: 1 });
        dodaj("fz", (r.fz || []).slice(0, 6));
        if (r.sz) dodaj("sz", r.sz);
        else if (r.sp) l.push({ k: "sp", n: "sygnały sprzedaży", s: "nie", ile: Math.min(2, r.sp) });
        return l;
    }
    const ORD_WYC = { bardzo_tanio: 0, atrakcyjnie: 1, odpowiednio: 2, raczej_drogo: 3, drogo: 4 };
    /** Dlaczego `a` stoi przed `b` przy sortowaniu „od najlepszej” (punkty → wycena → wzrost ÷ C/Z): jedno zdanie. */
    function dlaczegoWyzej(a, b) {
        if (!a || !b) return "";
        const fmt = (x) => String(x).replace(".", ",");
        if (a.pk !== b.pk) {
            const sa = new Set((a.straty || []).map((x) => x.k + x.ile)), roz = (b.straty || []).filter((x) => !sa.has(x.k + x.ile)).map((x) => x.n);
            return `${a.t} ma ${fmt(a.pk)} pkt, ${b.t} ${fmt(b.pk)}${roz.length ? ` — ${b.t} traci za: ${roz.join(", ")}` : ""}`;
        }
        const ea = ORD_WYC[a.et] ?? 9, eb = ORD_WYC[b.et] ?? 9;
        if (ea !== eb) return `tyle samo punktów (${fmt(a.pk)}) — ${a.t} ma lepszą wycenę (${(WYCENA[a.et] || {}).t || "–"} vs ${(WYCENA[b.et] || {}).t || "brak"})`;
        return `tyle samo punktów i ta sama wycena — ${a.t} ma wyższy wzrost zysku ÷ C/Z (${a.st != null ? fmt(a.st.toFixed(2)) : "–"} vs ${b.st != null ? fmt(b.st.toFixed(2)) : "–"})`;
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
    };
    const SPRZEDAZ = { ok: { t: "Brak sygnału", k: "dobry", i: "✓" }, nie: { t: "Sygnał ostrzegawczy", k: "zly", i: "!" }, brak: { t: "Brak danych", k: "brak", i: "?" } };

    const pill = (slownik, klucz, tekst) => {
        const s = slownik[klucz] || STATUS.brak;
        return `<span class="pill ${s.k}">${s.i ? `<i aria-hidden="true">${s.i}</i>` : ""}${esc(tekst || s.t)}</span>`;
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

    const M = { PROGI, KANAL, OPTYMIZM, LATA_WYPRZEDZENIA, ok, num, pct, kwota, cena, esc, etykieta, rokZwrotu, tabelaZwrotu, kanal, lataWyprzedzenia, wycena, KROTKA, krotka, naKrotkiej, lataWzrostu, PUNKTY_MAX, punkty, PUNKTY_N, punktyStraty, dlaczegoWyzej, WYCENA, WERDYKT, STATUS, SPRZEDAZ, pill, FAZA, FUNDAMENTY, ruchSkrot, ruchHTML };
    if (typeof module !== "undefined" && module.exports) module.exports = M;
    else root.M = M;
})(typeof window !== "undefined" ? window : this);
