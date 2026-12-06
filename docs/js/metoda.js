/* Rdzeń metody „historia + przyszłość” — te same wzory co momentum/metoda.py (testy w obu językach).
   Ładowany w przeglądarce jako window.M, w Node przez require(). */
"use strict";
(function (root) {
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const KANAL = 0.30, OPTYMIZM = 1.25, LATA_WYPRZEDZENIA = 3;

    const PROGI = {
        GPW: { przychody: 0.07, ebit: 0.07, kapitalizacja: 300e6, lata_wyplat: 4, waluta: "PLN" },
        USA: { przychody: 0.10, ebit: 0.10, kapitalizacja: 8e9, lata_wyplat: 4, waluta: "USD" },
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

    const M = { PROGI, KANAL, OPTYMIZM, LATA_WYPRZEDZENIA, ok, num, pct, kwota, cena, esc, etykieta, rokZwrotu, tabelaZwrotu, kanal, lataWyprzedzenia, wycena, KROTKA, krotka, naKrotkiej, lataWzrostu, PUNKTY_MAX, punkty, WYCENA, WERDYKT, STATUS, SPRZEDAZ, pill };
    if (typeof module !== "undefined" && module.exports) module.exports = M;
    else root.M = M;
})(typeof window !== "undefined" ? window : this);
