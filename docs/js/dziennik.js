// Dziennik testu w przód: czy oceny AI cokolwiek przewidują? (użytkownik, grudzień 2026: „zamroź warstwę AI … mierzyć zamiast dobudowywać”,
// PLAN.md etap 6). Bez żadnej pracy użytkownika: przy każdym otwarciu Analizy zapisane odpowiedzi AI (analiza miękka, „co widzi rynek”, raport
// trzymać / dokupić / sprzedać) trafiają do fundamenta_dziennik_v1 — tylko to, co AI powiedziało i kiedy; nic się z niego nie usuwa, więc nowsza
// odpowiedź tego samego modelu nie kasuje starej prognozy. Cenę w dniu odpowiedzi i dziś bierzemy z tygodniowych notowań karty, indeks z indeksy.json.
// Logika (window.DZ) testowana w tests/js/dziennik.test.js.
"use strict";
(function (root) {
    const AIx = root.AI || (typeof require === "function" ? require("./ai.js") : null);
    const KEY = "fundamenta_dziennik_v1";   // {"USA:T|model|RRRR-MM-DD|zrodlo": {id, model, data, zr miekka | kurs | raport | kwartal | ja, ai10, obs, pot, miejsce, decyzja}}
    const czytaj = (st) => { try { return JSON.parse(st.getItem(KEY)) || {}; } catch { return {}; } };

    /** Wpisy dziennika z zapisu analizy miękkiej jednej spółki (fundamenta_analiza_v1[id]) i odpowiedzi „trzymać / sprzedać” (`odpPrz` = [{model, data, decyzja}]). */
    function zWpisu(id, wpis, odpPrz) {
        const l = [];
        if (wpis) {
            AIx.odpowiedzi(wpis).forEach((o) => {
                if (!o.data) return;
                const k = o.n.kurs[0] || {};
                l.push({ id, model: o.model, data: o.data, zr: "miekka", ai10: Object.keys(o.n.oceny).length ? AIx.punkty(o.n).ai : null,
                    obs: (k.obs && k.obs.decyzja) || "", pot: k.potencjal ?? null, miejsce: k.miejsce ?? null, decyzja: "" });
            });
            AIx.kursy(wpis).filter((x) => x.osobno && x.data).forEach((k) => l.push({ id, model: k.model, data: k.data, zr: "kurs", ai10: null,
                obs: (k.obs && k.obs.decyzja) || "", pot: k.potencjal ?? null, miejsce: k.miejsce ?? null, decyzja: "" }));
        }
        (odpPrz || []).filter((o) => o.data && o.decyzja).forEach((o) => l.push({ id, model: o.model, data: o.data, zr: "raport", ai10: null, obs: "", pot: null, miejsce: null, decyzja: o.decyzja }));
        return l;
    }
    const klucz = (r) => [r.id, r.model, r.data, r.zr].join("|");
    /** Dopisuje wpisy (istniejące klucze zostają bez zmian — liczy się to, co AI powiedziało wtedy). Zwraca liczbę nowych. */
    function dopisz(st, wpisy) {
        const all = czytaj(st);
        let n = 0;
        wpisy.forEach((r) => { const k = klucz(r); if (!all[k]) { all[k] = r; n++; } });
        if (n) try { st.setItem(KEY, JSON.stringify(all)); } catch { /* tryb prywatny */ }
        return n;
    }
    const wpisy = (st) => Object.values(czytaj(st));

    // ostatnie zamknięcie z datą ≤ d (tygodniowe notowania {d, c})
    function cenaW(ceny, d) {
        if (!ceny || !ceny.d || !ceny.d.length) return null;
        let i = -1;
        for (let j = 0; j < ceny.d.length; j++) { if (ceny.d[j] <= d) i = j; else break; }
        return i >= 0 && ceny.c[i] > 0 ? { d: ceny.d[i], c: ceny.c[i] } : null;
    }
    const ost = (ceny) => ceny && ceny.d && ceny.d.length ? { d: ceny.d[ceny.d.length - 1], c: ceny.c[ceny.c.length - 1] } : null;
    const mediana = (a) => { if (!a.length) return null; const s = a.slice().sort((x, y) => x - y), m = Math.floor(s.length / 2); return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
    const dni = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);

    /** Wyniki: dla każdego wpisu zmiana kursu od dnia odpowiedzi i to samo dla indeksu. `karty` = {id: karta z ceny}, `indeksy` = indeksy.json,
        `indeksSpolki(id, karta)` → nazwa indeksu. → [{…wpis, r, ri, nad, dni}] (bez ceny w dniu odpowiedzi — pominięty). */
    function wyniki(lista, karty, indeksy, indeksSpolki) {
        return lista.map((w) => {
            const k = karty[w.id], c0 = cenaW(k && k.ceny, w.data), c1 = ost(k && k.ceny);
            if (!c0 || !c1 || c1.d <= c0.d) return null;
            const ix = indeksy && indeksy[indeksSpolki(w.id, k)], i0 = cenaW(ix, c0.d), i1 = cenaW(ix, c1.d);
            const r = c1.c / c0.c - 1, ri = i0 && i1 ? i1.c / i0.c - 1 : null;
            return Object.assign({}, w, { r, ri, nad: ri == null ? null : (1 + r) / (1 + ri) - 1, dni: dni(c0.d, c1.d) });
        }).filter(Boolean);
    }
    // grupy do porównania: [nazwa, test „tak”, test „przeciw”] — pytanie, czy wpisy, które AI chwaliło, wypadają lepiej niż te, które ganiło
    const GRUPY = [
        ["AI: obserwuj / nie obserwuj", (x) => x.obs === "obserwuj", (x) => x.obs === "nie"],
        ["Potencjał 4–5 / 1–2", (x) => x.pot >= 4, (x) => x.pot != null && x.pot <= 2],
        ["Ranking: miejsca 1–3 / dalsze", (x) => x.miejsce != null && x.miejsce <= 3, (x) => x.miejsce > 3],
        ["Analiza miękka AI ≥ 7/10 / ≤ 4/10", (x) => x.ai10 >= 7, (x) => x.ai10 != null && x.ai10 <= 4],
        ["Raport: dokup / sprzedaj", (x) => x.zr === "raport" && x.decyzja === "dokup", (x) => x.zr === "raport" && (x.decyzja === "sprzedaj" || x.decyzja === "czesc")],
        ["Przegląd AI: dokup / sprzedaj", (x) => x.zr === "kwartal" && x.decyzja === "dokup", (x) => x.zr === "kwartal" && x.decyzja === "sprzedaj"],
        // dla porównania: Twoje decyzje z Przeglądu (czy AI pomaga bardziej niż Ty sam?)
        ["Twoje decyzje: dokup / sprzedaj", (x) => x.zr === "ja" && x.decyzja === "dokup", (x) => x.zr === "ja" && x.decyzja === "sprzedaj"],
    ];
    const statystyka = (l) => { const n = l.filter((x) => x.nad != null); return { n: l.length, nad: mediana(n.map((x) => x.nad)), r: mediana(l.map((x) => x.r)), bije: n.length ? n.filter((x) => x.nad > 0).length / n.length : null, dni: mediana(l.map((x) => x.dni)) }; };
    /** Porównanie grup: [{nazwa, tak: stat, przeciw: stat}] — tylko z wpisów starszych niż `minDni`. */
    function grupy(wyn, minDni) {
        const l = wyn.filter((x) => x.dni >= (minDni || 0));
        return GRUPY.map(([nazwa, a, b]) => ({ nazwa, tak: statystyka(l.filter(a)), przeciw: statystyka(l.filter(b)) }));
    }

    const API = { KEY, zWpisu, dopisz, wpisy, cenaW, wyniki, grupy, mediana, GRUPY };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.DZ = API;
})(typeof window !== "undefined" ? window : this);
