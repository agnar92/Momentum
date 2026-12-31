/* Dwa rankingi Momentum, USA i GPW, w każdym zakresie czasu tak samo (zasada użytkownika, grudzień 2026, research etapy 255–260): ten sam rachunek co momentum/na_lata.py.
   Prosta regresji z wybranego zakresu, kanał = prosta ± 2 × odchylenie standardowe samej prostej z 30 % zakresu (10 lat: 36 miesięcy); w kanale ponad 80 % czasu i dziś; punkty = ile prosta rośnie na rok × udział czasu w kanale; 10 po równo. */
"use strict";
(function (root) {
    const KUP = 10, POKAZ = 30, OKNO = 120, MIN_MIES = 36, KANAL = 2, KANAL_MIES = 36, CZAS = 0.8;
    const polowa = (b, km) => KANAL * Math.abs(b) * Math.sqrt((km * km - 1) / 12);   // połowa szerokości kanału (logarytm) prostej o nachyleniu b
    const spelnia = (b, czas, e, kanal) => +(b > 0 && czas > CZAS && Math.abs(e) <= kanal);

    // równość wzrostu: zwykłe R² prostej (tylko informacja)
    const r2 = (b, vx, reszta) => { const q = b * b * vx; return q ? q / (q + reszta) : 0; };

    /** `c0` = miesięczne zamknięcia od debiutu (null = brak), `okno` = ile miesięcy bierze prosta (0 = cała historia) → {lat, rok, odl, kanal, km (z ilu miesięcy odchylenie prostej), czas, ok, v0, v1, od: ile miesięcy pominięto} albo null. */
    function ocen(c0, okno = OKNO) {
        const start = (a, od) => { let i = od; while (i < a.length && !(a[i] > 0)) i++; return i; };
        const c = c0 || [], d0 = start(c, 0), od = start(c, okno ? Math.max(d0, c.length - okno - 1) : d0), y = c.slice(od).map((x) => x > 0 ? Math.log(x) : null), n = y.length;
        const ix = y.map((_, i) => i).filter((i) => y[i] != null), m = ix.length;
        if (okno && c.length - 1 - d0 < okno) return null;   // 10 lat = pełne 10 lat historii (użytkownik, research etap 268)
        if (n < MIN_MIES + 1 || y[n - 1] == null || m < MIN_MIES) return null;
        const sr = (f) => ix.reduce((a, i) => a + f(i), 0) / m, mx = sr((i) => i), my = sr((i) => y[i]);
        const vx = sr((i) => (i - mx) ** 2), b = sr((i) => (i - mx) * (y[i] - my)) / vx, e = (i) => y[i] - my - b * (i - mx);
        const km = okno ? KANAL_MIES : Math.max(KANAL_MIES, Math.round(0.3 * (n - 1))), kanal = polowa(b, km), czas = ix.filter((i) => Math.abs(e(i)) <= kanal).length / m;
        return { lat: (c.length - 1 - d0) / 12, rok: Math.exp(12 * b) - 1, odl: Math.exp(e(n - 1)) - 1, kanal, km, czas, r2: r2(b, vx, sr((i) => e(i) ** 2)), ok: spelnia(b, czas, e(n - 1), kanal), v0: Math.exp(my - b * mx), v1: Math.exp(my + b * (n - 1 - mx)), od };
    }

    /** To samo z `z` ostatnich tygodni (5 lat to czasem 259 zamkniętych tygodni): {n, rok, odl, kanal, km, czas, ok, v0, v1} albo null. */
    function tydzien(c0, z) {
        const c = c0 || [], n = c.length >= 0.96 * z ? Math.min(z, c.length) : z, k = c.slice(-n);
        if (k.length < n || !k.every((x) => x > 0)) return null;
        const y = k.map(Math.log), sx = (n - 1) / 2, my = y.reduce((a, b) => a + b, 0) / n, b = y.reduce((a, v, i) => a + (i - sx) * (v - my), 0) / y.reduce((a, _, i) => a + (i - sx) ** 2, 0);
        const e = y.map((v, i) => v - my - b * (i - sx)), km = Math.round(0.3 * n), kanal = polowa(b, km), czas = e.filter((v) => Math.abs(v) <= kanal).length / n;
        return { n, rok: Math.exp(365.25 / 7 * b) - 1, odl: Math.exp(e[n - 1]) - 1, kanal, km, czas, r2: r2(b, (n * n - 1) / 12, e.reduce((a, v) => a + v * v, 0) / n), ok: spelnia(b, czas, e[n - 1], kanal), v0: Math.exp(my - b * sx), v1: Math.exp(my + b * sx) };
    }

    const punkty = (o) => 100 * o.rok * o.czas;
    /** Ranking zakresu `z` („max”, „10l”, „260”, „104”, „52”, „30”): {dobre: spełniają warunki, reszta: prosta rośnie, ale warunków nie spełniają}, oba od największej liczby punktów. */
    function ranking(rows, z) {
        const r = (rows || []).filter((w) => w.z[z] && w.z[z].rok > 0).sort((a, b) => punkty(b.z[z]) - punkty(a.z[z]));
        return { dobre: r.filter((w) => w.z[z].ok), reszta: r.filter((w) => !w.z[z].ok) };
    }
    /** Dlaczego spółka nie spełnia warunków ("" = spełnia). */
    const powod = (o) => !o ? "za krótko na giełdzie" : o.ok ? "" : o.rok <= 0 ? "prosta opada" : o.czas <= CZAS ? `w kanale tylko ${Math.floor(o.czas * 100 + 1e-9)} % czasu` : `kurs dziś ${o.odl > 0 ? "nad kanałem" : "pod kanałem"}`;
    /** Wyszukiwarka: `listy` = {USA: [{t, n}], GPW: […]} → najwyżej `ile` trafień [{r, t, n}]: najpierw dokładny ticker, potem początek tickera, potem nazwa. „ALE.WA” i „NVDA.US” wskazują rynek. */
    function szukaj(listy, tekst, ile = 8) {
        const pl = (s) => String(s || "").toLowerCase().replace(/ł/g, "l").normalize("NFD").replace(/[\u0300-\u036f]/g, ""), q0 = pl(tekst).trim(), k = /\.(wa|pl|us)$/.exec(q0), q = q0.replace(/\.(wa|pl|us)$/, "").replace(/\./g, "-");
        if (!q) return [];
        const o = [];
        for (const r of ["USA", "GPW"]) {
            if (k && (k[1] === "us") !== (r === "USA")) continue;
            (listy[r] || []).forEach((w, i) => {
                const t = pl(w.t), n = pl(w.n), p = t === q ? 0 : t.startsWith(q) ? 1 : n.startsWith(q) ? 2 : (" " + n.replace(/[^a-z0-9]+/g, " ")).includes(" " + q) ? 3 : 9;
                if (p < 9) o.push({ r, t: w.t, n: w.n || w.t, p, i });
            });
        }
        return o.sort((a, b) => a.p - b.p || a.i - b.i).slice(0, ile).map(({ r, t, n }) => ({ r, t, n }));
    }
    /** Etykiety miesięcy „RRRR-MM” dla serii {od, c}. */
    const miesiace = (h) => { const r = +h.od.slice(0, 4), m = +h.od.slice(5) - 1; return h.c.map((_, i) => `${r + Math.floor((m + i) / 12)}-${String((m + i) % 12 + 1).padStart(2, "0")}`); };

    const API = { KUP, POKAZ, CZAS, ocen, tydzien, punkty, ranking, powod, miesiace, szukaj };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.NALATA = API;
})(typeof window !== "undefined" ? window : this);
