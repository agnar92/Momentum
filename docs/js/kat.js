/* Lista Momentum (użytkownik, grudzień 2026, research etapy 204–210, GPW: 215): USA = spółki ≥ 10 mld USD, GPW = WIG20 + mWIG40 + sWIG80 bez progu wielkości; beta < 2 (do S&P 500 / WIG20), ranking po kącie linii regresji z 30 tygodni
   (logarytm kursu; `kt` w wierszu listy = metoda.kat_linii). Kupujemy pierwsze 10, sprzedajemy po wypadnięciu z pierwszej 30, przegląd raz w miesiącu.
   Ichimoku tygodniowe (9 / 26 / 52) to tylko podgląd — nie zmienia kolejności ani zasad. */
"use strict";
(function (root) {
    const P = typeof require === "function" ? require("./przeglad.js") : root.PRZ;
    const WY = typeof require === "function" ? require("./wykres.js") : root.WY;
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const TYG = 30, KUP = 10, TRZYMAJ = 30, ZMIENNOSC = 0.25, SMA_MIES = 10;
    const POK = 78;   // tyle tygodni na wykresach

    /** Spółki spełniające warunki, od najbardziej stromej linii. */
    const ranking = (rows, rynek) => (rows || []).filter((w) => (rynek === "GPW" ? ok(w.bt) && w.bt < P.DUZE_USA.beta : P.duzaUSA(w)) && ok(w.kt)).sort((a, b) => b.kt - a.kt);

    /** Miejsce spółki z portfela i co z nią zrobić wg zasad listy: {m, s: "trzymaj" | "sprzedaj", d: powód}. `w` = wiersz listy (albo brak). */
    function miejsce(rank, w, rynek) {
        if (!w) return { m: null, s: "sprzedaj", d: `brak na liście ${rynek === "GPW" ? "GPW" : "USA"}` };
        const m = rank.findIndex((x) => x.t === w.t) + 1;
        if (m) return m <= TRZYMAJ ? { m, s: "trzymaj", d: `miejsce ${m}` } : { m, s: "sprzedaj", d: `miejsce ${m}` };
        return { m: null, s: "sprzedaj", d: rynek !== "GPW" && (!ok(w.mc) || w.mc < P.DUZE_USA.mc) ? "poniżej 10 mld USD" : !ok(w.bt) ? "brak bety (za krótko na giełdzie)" : w.bt >= P.DUZE_USA.beta ? "beta od 2 w górę" : "za krótka historia kursu" };
    }

    /** Linia regresji z ostatnich 30 tygodni: {od: indeks startu, v: wartości linii, kat: wzrost na tydzień, z: kurs względem linii}. */
    function linia(c) {
        const n = (c || []).length;
        if (n < TYG || !c.slice(-TYG).every((x) => ok(x) && x > 0)) return null;
        const y = c.slice(-TYG).map(Math.log), sx = (TYG - 1) / 2, sy = y.reduce((a, b) => a + b, 0) / TYG;
        let g = 0, d = 0;
        y.forEach((v, i) => { g += (i - sx) * (v - sy); d += (i - sx) * (i - sx); });
        const b = g / d, v = y.map((_, i) => Math.exp(sy + b * (i - sx)));
        return { od: n - TYG, v, kat: Math.exp(b) - 1, z: c[n - 1] / v[TYG - 1] - 1 };
    }

    /** Ichimoku z tygodni {d, c, h, l} — h i l to ostatnie tygodnie serii (krótsze niż c). Linie mają długość n + 26 (chmura do przodu). */
    function ichimoku(ce) {
        const H = (ce && ce.h) || [], L = (ce && ce.l) || [], n = Math.min(H.length, L.length);
        if (n < 52 + 26) return null;
        const h = H.slice(-n), l = L.slice(-n), c = ce.c.slice(-n), d = ce.d.slice(-n), N = n + 26, puste = () => new Array(N).fill(null);
        const srodek = (i, k) => i < k - 1 ? null : (Math.max(...h.slice(i - k + 1, i + 1)) + Math.min(...l.slice(i - k + 1, i + 1))) / 2;
        const tenkan = puste(), kijun = puste(), a = puste(), b = puste(), chikou = puste(), kurs = puste();
        for (let i = 0; i < n; i++) {
            kurs[i] = c[i]; tenkan[i] = srodek(i, 9); kijun[i] = srodek(i, 26);
            if (ok(tenkan[i]) && ok(kijun[i])) a[i + 26] = (tenkan[i] + kijun[i]) / 2;
            b[i + 26] = srodek(i, 52);
            if (i >= 26) chikou[i - 26] = c[i];
        }
        const x = d.concat(Array.from({ length: 26 }, (_, i) => new Date(Date.parse(d[n - 1]) + (i + 1) * 7 * 864e5).toISOString().slice(0, 10)));
        const e = n - 1, gora = Math.max(a[e], b[e]), dol = Math.min(a[e], b[e]);
        return { n, x, kurs, tenkan, kijun, a, b, chikou, odczyt: { chmura: ok(a[e]) && ok(b[e]) ? (c[e] > gora ? "nad" : c[e] < dol ? "pod" : "w") : null,
            tenkanNad: tenkan[e] >= kijun[e], kijun: c[e] / kijun[e] - 1, chikou: c[e] / c[e - 26] - 1 } };
    }

    // ostatnie zamknięcie każdego miesiąca (data tygodnia to poniedziałek → piątek = data + 4 dni), jak metoda.beta_mies
    function miesiace(ce) {
        const m = {};
        ((ce && ce.d) || []).forEach((d, i) => { if (ok(ce.c[i]) && ce.c[i] > 0) m[new Date(Date.parse(d) + 4 * 864e5).toISOString().slice(0, 7)] = ce.c[i]; });
        return m;
    }

    /** Część w akcjach: 25 % ÷ roczna zmienność koszyka (równe wagi, miesięczne zmiany z 6 miesięcy), najwyżej 100 %. */
    function udzial(listaCen) {
        const s = (listaCen || []).filter(Boolean).map(miesiace);
        if (!s.length) return null;
        const mies = [...new Set(s.flatMap((x) => Object.keys(x)))].sort().slice(-7), r = [];
        for (let i = 1; i < mies.length; i++) {
            const z = s.map((x) => x[mies[i]] / x[mies[i - 1]] - 1).filter(ok);
            if (z.length) r.push(z.reduce((a, b) => a + b, 0) / z.length);
        }
        if (r.length < 6) return null;
        const sr = r.reduce((a, b) => a + b, 0) / r.length, zm = Math.sqrt(r.reduce((a, b) => a + (b - sr) * (b - sr), 0) / r.length * 12);
        return { zm, u: zm > 0 ? Math.min(1, ZMIENNOSC / zm) : 1 };
    }

    /** Indeks (S&P 500 albo WIG20) wobec średniej z 10 miesięcy — tylko ostrzeżenie. */
    function trend(ix) {
        const m = miesiace(ix), k = Object.keys(m).sort().slice(-SMA_MIES);
        if (k.length < SMA_MIES) return null;
        const sr = k.reduce((a, x) => a + m[x], 0) / k.length;
        return { nad: m[k[k.length - 1]] >= sr, o: m[k[k.length - 1]] / sr - 1 };
    }

    // ---------- wykresy ----------
    const F = { kurs: "var(--s1)", linia: "var(--s2)", kijun: "var(--s2)", tenkan: "#8b6fd6", chikou: "#8a8f99" };
    const liczba = (x, k) => x.toFixed(k).replace(".", ",");
    const proc = (x, k = 0) => `${x >= 0 ? "+" : "−"}${liczba(Math.abs(x) * 100, k)} %`;
    const cena = (x) => ok(x) ? liczba(x, x >= 100 ? 0 : x >= 10 ? 1 : 2) : "–";
    const mies = (d) => `${String(d).slice(5, 7)}.${String(d).slice(0, 4)}`;
    const kreski = (n) => [0, 1, 2, 3].map((i) => Math.round(i * (n - 1) / 3));

    /** Dwa wykresy tygodniowe: kurs z linią 30 tygodni i Ichimoku. */
    function wykresyHTML(ce) {
        const c = (ce && ce.c) || [], l = linia(c);
        if (!l) return '<p class="mut">Za mało notowań na wykres.</p>';
        const od = Math.max(0, c.length - POK), x = ce.d.slice(od), v = c.slice(od), lv = new Array(x.length - TYG).fill(null).concat(l.v);
        const w1 = WY.linia({ tytul: "Kurs tygodniowy i linia regresji z 30 tygodni", szer: 760, wys: 300, log: true, x, xfmt: mies, xTicks: kreski(x.length), fmt: cena,
            serie: [{ v, kolor: F.kurs, nazwa: "Kurs" }, { v: lv, kolor: F.linia, nazwa: "Linia z 30 tygodni", szer: 3, koniec: false }] });
        const op1 = `<p class="male">Linia ${l.kat >= 0 ? "rośnie" : "opada"} o <b>${liczba(Math.abs(l.kat) * 100, 1)} % na tydzień</b>. Kurs jest ${Math.abs(l.z) < 0.005 ? "na linii" : `<b>${liczba(Math.abs(l.z) * 100, 0)} % ${l.z > 0 ? "nad" : "pod"} linią</b>`}. </p>`;
        const k = ichimoku(ce);
        let w2 = '<p class="mut male">Ichimoku: brak tygodniowych maksimów i minimów tej spółki.</p>';
        if (k) {
            const o2 = Math.max(0, k.n - POK), t = (a) => a.slice(o2), q = k.odczyt;
            w2 = WY.linia({ tytul: "Ichimoku tygodniowe", szer: 760, wys: 300, log: true, x: t(k.x), xfmt: mies, xTicks: kreski(k.x.length - o2), fmt: cena, chmura: { a: t(k.a), b: t(k.b) }, dzis: k.n - 1 - o2,
                serie: [{ v: t(k.kurs), kolor: F.kurs, nazwa: "Kurs" }, { v: t(k.kijun), kolor: F.kijun, nazwa: "Kijun 26", szer: 1.8, koniec: false },
                    { v: t(k.tenkan), kolor: F.tenkan, nazwa: "Tenkan 9", szer: 1.4, koniec: false }, { v: t(k.chikou), kolor: F.chikou, nazwa: "Chikou", szer: 1.2, przer: true, koniec: false }] })
                + `<div class="legenda"><span style="--k:${F.kurs}">kurs</span><span style="--k:${F.kijun}">Kijun 26</span><span style="--k:${F.tenkan}">Tenkan 9</span><span class="przer" style="--k:${F.chikou}">Chikou</span><span class="chm">chmura</span></div>
              <p class="male">Kurs <b>${{ nad: "nad chmurą", pod: "pod chmurą", w: "w chmurze" }[q.chmura] || "– brak chmury"}</b>, ${proc(q.kijun)} od Kijun, Tenkan ${q.tenkanNad ? "nad" : "pod"} Kijun. <span class="mut">Tylko podgląd: Ichimoku nie zmienia miejsca ani zasad listy.</span></p>`;
        }
        return `<div class="kat-wyk"><div><h4>Kurs i linia z 30 tygodni</h4>${w1}<div class="legenda"><span style="--k:${F.kurs}">kurs</span><span style="--k:${F.linia}">linia regresji</span></div>${op1}</div><div><h4>Ichimoku (tygodnie)</h4>${w2}</div></div>`;
    }

    const API = { TYG, KUP, TRZYMAJ, ranking, miejsce, linia, ichimoku, miesiace, udzial, trend, wykresyHTML, proc };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.KAT = API;
})(typeof window !== "undefined" ? window : this);
