// Strategia CEM5 (użytkownik, grudzień 2026) — wersja bazowa, reguły jak w teście historycznym. Nie zmieniać progów ani nie dodawać warunków.
// Decyzja raz w miesiącu na zamknięciu ostatniej sesji: (1) wyjścia: zamknięcie < SMA10 → sprzedaj całość; (2) filtr rynku: SPY > SMA12
// pozwala kupować (gdy nie — nic nowego, ale bez sprzedaży z tego powodu); (3) kandydaci spoza portfela: R6 > 30 % i zamknięcie > SMA10,
// malejąco po R6, kupujemy do 5 pozycji, każdy zakup = 1/5 wartości portfela (akcje + gotówka), nie więcej niż gotówka; koszt 0,1 % transakcji.
// Tylko informacyjnie, nie porada inwestycyjna.
"use strict";
(function (root) {
    const KONFIG = Object.freeze({ maks: 5, smaN: 10, r6N: 6, smaSpyN: 12, progR6: 0.30, koszt: 0.001 });

    const jest = (v) => typeof v === "number" && Number.isFinite(v) && v > 0;
    /** Średnia z `n` ostatnich zamknięć do indeksu `i` włącznie; null przy braku danych. */
    function sma(ceny, i, n) {
        if (!ceny || i - n + 1 < 0) return null;
        let s = 0;
        for (let j = i - n + 1; j <= i; j++) { if (!jest(ceny[j])) return null; s += ceny[j]; }
        return s / n;
    }
    /** Zwrot z 6 miesięcy: cena dziś ÷ cena sprzed 6 miesięcy − 1; null przy braku danych. */
    function r6(ceny, i, n = KONFIG.r6N) {
        return ceny && i - n >= 0 && jest(ceny[i]) && jest(ceny[i - n]) ? ceny[i] / ceny[i - n] - 1 : null;
    }
    /** Wskaźniki spółki na miesiąc `i`: {c, sma10, r6} (null, gdy brak). */
    function wskazniki(ceny, i) {
        return { c: ceny && jest(ceny[i]) ? ceny[i] : null, sma10: sma(ceny, i, KONFIG.smaN), r6: r6(ceny, i) };
    }
    /** Filtr rynku: {spy, sma12, ok} — ok = zamknięcie SPY > SMA12 (brak danych = zakupy wstrzymane). */
    function filtr(spy, i) {
        const c = spy && jest(spy[i]) ? spy[i] : null, s = sma(spy, i, KONFIG.smaSpyN);
        return { spy: c, sma12: s, ok: c !== null && s !== null && c > s };
    }
    const wartosc = (stan, dane, i) => stan.gotowka + stan.pozycje.reduce((a, p) => a + p.akcje * ((dane.ceny[p.t] || [])[i] || p.ostatnia || 0), 0);

    /** Jeden miesiąc strategii. `stan` = {gotowka, pozycje: [{t, wejscie (indeks miesiąca), cena, akcje}]}, `dane` = {ceny: {T: [...]}, spy: [...], uniwersum: [T]}.
        Zwraca {stan (nowy), sprzedaz: [{t, c, sma10, akcje, kwota}], filtr, kandydaci: [{t, c, sma10, r6, kupiono}], kupno: [{t, c, kwota, akcje}]}. */
    function krok(stan, dane, i) {
        const s = { gotowka: stan.gotowka, pozycje: stan.pozycje.map((p) => Object.assign({}, p)) };
        // (1) wyjścia — przed wszystkim innym
        const sprzedaz = [];
        s.pozycje = s.pozycje.filter((p) => {
            const w = wskazniki(dane.ceny[p.t], i);
            if (w.c !== null) p.ostatnia = w.c;
            if (w.c === null || w.sma10 === null || !(w.c < w.sma10)) return true;
            const brutto = p.akcje * w.c, koszt = brutto * KONFIG.koszt;
            s.gotowka += brutto - koszt;
            sprzedaz.push({ t: p.t, c: w.c, sma10: w.sma10, akcje: p.akcje, kwota: brutto, koszt, wejscie: p.wejscie, cenaWejscia: p.cena });
            return false;
        });
        // (2) filtr rynku
        const f = filtr(dane.spy, i);
        // (3) kandydaci: spoza portfela, R6 > 30 % i zamknięcie > SMA10; brak danych = brak kandydata
        const mam = new Set(s.pozycje.map((p) => p.t));
        const kandydaci = (dane.uniwersum || Object.keys(dane.ceny)).filter((t) => !mam.has(t)).map((t) => Object.assign({ t }, wskazniki(dane.ceny[t], i)))
            .filter((k) => k.c !== null && k.sma10 !== null && k.r6 !== null && k.r6 > KONFIG.progR6 && k.c > k.sma10)
            .sort((a, b) => b.r6 - a.r6 || (a.t < b.t ? -1 : 1));
        const kupno = [];
        if (f.ok) {
            for (const k of kandydaci) {
                if (s.pozycje.length >= KONFIG.maks) break;
                const kwota = Math.min(wartosc(s, dane, i) / KONFIG.maks, s.gotowka / (1 + KONFIG.koszt));   // 1/5 wartości, nie więcej niż gotówka (z kosztem)
                if (!(kwota > 0)) break;
                const akcje = kwota / k.c, koszt = kwota * KONFIG.koszt;
                s.gotowka -= kwota + koszt;
                s.pozycje.push({ t: k.t, wejscie: i, cena: k.c, akcje, ostatnia: k.c });
                kupno.push({ t: k.t, c: k.c, kwota, akcje, koszt });
                k.kupiono = true;
            }
        }
        return { stan: s, sprzedaz, filtr: f, kandydaci, kupno };
    }

    /** Pierwszy miesiąc, w którym da się podjąć decyzję (SMA12 SPY). */
    const start = (dane) => KONFIG.smaSpyN - 1;
    /** Symulacja od miesiąca `od` do ostatniego: {stan, ostatni (wynik ostatniego kroku), historia: [{i, wartosc, sprzedaz, kupno}]}. */
    function symuluj(dane, od = start(dane), kapital = 1) {
        let stan = { gotowka: kapital, pozycje: [] }, ostatni = null;
        const historia = [];
        for (let i = od; i < dane.spy.length; i++) {
            ostatni = krok(stan, dane, i);
            stan = ostatni.stan;
            historia.push({ i, wartosc: wartosc(stan, dane, i), sprzedaz: ostatni.sprzedaz.map((x) => x.t), kupno: ostatni.kupno.map((x) => x.t) });
        }
        return { stan, ostatni, historia };
    }

    const API = { KONFIG, sma, r6, wskazniki, filtr, krok, symuluj, start };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.CEM5 = API;
})(typeof window !== "undefined" ? window : this);
