/* Strona Momentum: Ichimoku tygodniowe na karcie spółki (tylko podgląd, 9 / 26 / 52) i indeks wobec średniej z 10 miesięcy (tylko ostrzeżenie). Rankingi liczy js/nalata.js. */
"use strict";
(function (root) {
    const WY = typeof require === "function" ? require("./wykres.js") : root.WY;
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const SMA_MIES = 10;
    const POK = 78;   // tyle tygodni na wykresach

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

    /** Indeks (S&P 500 albo WIG20) wobec średniej z 10 miesięcy — tylko ostrzeżenie. */
    function trend(ix) {
        const m = miesiace(ix), k = Object.keys(m).sort().slice(-SMA_MIES);
        if (k.length < SMA_MIES) return null;
        const sr = k.reduce((a, x) => a + m[x], 0) / k.length;
        return { nad: m[k[k.length - 1]] >= sr, o: m[k[k.length - 1]] / sr - 1 };
    }

    // ---------- wykresy ----------
    const F = { kurs: "var(--s1)", kijun: "var(--s2)", tenkan: "#8b6fd6", chikou: "#8a8f99" };
    const liczba = (x, k) => x.toFixed(k).replace(".", ",");
    const proc = (x, k = 0) => `${x >= 0 ? "+" : "−"}${liczba(Math.abs(x) * 100, k)} %`;
    const cena = (x) => ok(x) ? liczba(x, x >= 100 ? 0 : x >= 10 ? 1 : 2) : "–";
    const mies = (d) => `${String(d).slice(5, 7)}.${String(d).slice(0, 4)}`;
    const kreski = (n) => [0, 1, 2, 3].map((i) => Math.round(i * (n - 1) / 3));

    /** Ichimoku tygodniowe na karcie spółki — tylko podgląd (kurs z prostą rysuje js/momentum.js). */
    function ichimokuHTML(ce) {
        const k = ichimoku(ce);
        let w2 = '<p class="mut male">Brak tygodniowych maksimów i minimów tej spółki.</p>';
        if (k) {
            const o2 = Math.max(0, k.n - POK), t = (a) => a.slice(o2), q = k.odczyt;
            w2 = WY.linia({ tytul: "Ichimoku tygodniowe", szer: 760, wys: 300, log: true, x: t(k.x), xfmt: mies, xTicks: kreski(k.x.length - o2), fmt: cena, chmura: { a: t(k.a), b: t(k.b) }, dzis: k.n - 1 - o2,
                serie: [{ v: t(k.kurs), kolor: F.kurs, nazwa: "Kurs" }, { v: t(k.kijun), kolor: F.kijun, nazwa: "Kijun 26", szer: 1.8, koniec: false },
                    { v: t(k.tenkan), kolor: F.tenkan, nazwa: "Tenkan 9", szer: 1.4, koniec: false }, { v: t(k.chikou), kolor: F.chikou, nazwa: "Chikou", szer: 1.2, przer: true, koniec: false }] })
                + `<div class="legenda"><span style="--k:${F.kurs}">kurs</span><span style="--k:${F.kijun}">Kijun 26</span><span style="--k:${F.tenkan}">Tenkan 9</span><span class="przer" style="--k:${F.chikou}">Chikou</span><span class="chm">chmura</span></div>
              <p class="male">Kurs <b>${{ nad: "nad chmurą", pod: "pod chmurą", w: "w chmurze" }[q.chmura] || "– brak chmury"}</b>, ${proc(q.kijun)} od Kijun, Tenkan ${q.tenkanNad ? "nad" : "pod"} Kijun. <span class="mut">Tylko podgląd: Ichimoku nie zmienia miejsca ani zasad listy.</span></p>`;
        }
        return w2;
    }

    const API = { ichimoku, trend, ichimokuHTML };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.KAT = API;
})(typeof window !== "undefined" ? window : this);
