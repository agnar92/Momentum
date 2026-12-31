/* Lista Momentum „Na lata” (zasada użytkownika, grudzień 2026, research etapy 255–258): ten sam rachunek co momentum/na_lata.py.
   Prosta regresji z 10 lat, kanał = prosta ± 2 × odchylenie standardowe samej prostej z 36 miesięcy; w kanale ponad 80 % czasu i dziś; punkty = ile prosta rośnie na rok × udział czasu w kanale; 10 po równo. */
"use strict";
(function (root) {
    const KUP = 10, POKAZ = 30, OKNO = 120, MIN_MIES = 36, KANAL = 2, KANAL_MIES = 36, CZAS = 0.8;
    const ok = (x) => typeof x === "number" && Number.isFinite(x);

    /** `c0` = miesięczne zamknięcia od debiutu (null = brak), `okno` = ile miesięcy bierze prosta (0 = cała historia) → {lat, rok, bez, r2, odl, kanal, km (z ilu miesięcy odchylenie prostej), czas, pkt, v0, v1, od: ile miesięcy pominięto} albo null. */
    function ocen(c0, okno = OKNO) {
        const start = (a, od) => { let i = od; while (i < a.length && !(a[i] > 0)) i++; return i; };
        const c = c0 || [], d0 = start(c, 0), od = start(c, okno ? Math.max(d0, c.length - okno - 1) : d0), y = c.slice(od).map((x) => x > 0 ? Math.log(x) : null), n = y.length;
        const ix = y.map((_, i) => i).filter((i) => y[i] != null), m = ix.length;
        if (n < MIN_MIES + 1 || y[n - 1] == null || m < MIN_MIES) return null;
        const sr = (f) => ix.reduce((a, i) => a + f(i), 0) / m, mx = sr((i) => i), my = sr((i) => y[i]);
        const vx = sr((i) => (i - mx) ** 2), vy = sr((i) => (y[i] - my) ** 2), b = sr((i) => (i - mx) * (y[i] - my)) / vx, e = (i) => y[i] - my - b * (i - mx);
        const km = okno ? KANAL_MIES : Math.max(KANAL_MIES, Math.round(0.3 * (n - 1))), kanal = KANAL * Math.abs(b) * Math.sqrt((km ** 2 - 1) / 12), czas = ix.filter((i) => Math.abs(e(i)) <= kanal).length / m;
        let naj = null;
        for (let i = 12; i < n; i++) if (y[i] != null && y[i - 12] != null) naj = Math.max(naj == null ? -Infinity : naj, y[i] - y[i - 12]);
        const bn = (y[n - 1] - y[0] - (naj || 0)) / (n - 13), bez = Math.exp(12 * bn) - 1, dobra = b > 0 && czas > CZAS && Math.abs(e(n - 1)) <= kanal;
        return { lat: (c.length - 1 - d0) / 12, rok: Math.exp(12 * b) - 1, bez, r2: vy > 0 ? b * b * vx / vy : 0, odl: Math.exp(e(n - 1)) - 1, kanal, km, czas, pkt: dobra ? 100 * (Math.exp(12 * b) - 1) * czas : null, v0: Math.exp(my - b * mx), v1: Math.exp(my + b * (n - 1 - mx)), od };
    }

    const ranking = (rows) => (rows || []).filter((w) => ok(w.pkt)).sort((a, b) => b.pkt - a.pkt);
    /** Etykiety miesięcy „RRRR-MM” dla serii {od, c}. */
    const miesiace = (h) => { const r = +h.od.slice(0, 4), m = +h.od.slice(5) - 1; return h.c.map((_, i) => `${r + Math.floor((m + i) / 12)}-${String((m + i) % 12 + 1).padStart(2, "0")}`); };

    /** Prosta z ostatnich n tygodni: {n, kat, razem, odl, kanal, km, czas, v: wartości}. Kanał jak dla 10 lat: ± 2 × odchylenie samej prostej z 30 % zakresu (jak desktop/regresja.py `linia`). */
    function linia(c, n) {
        const k = (c || []).slice(-n);
        if (k.length < n || !k.every((x) => x > 0)) return null;
        const y = k.map(Math.log), sx = (n - 1) / 2, sy = y.reduce((a, b) => a + b, 0) / n, b = y.reduce((a, v, i) => a + (i - sx) * (v - sy), 0) / y.reduce((a, _, i) => a + (i - sx) ** 2, 0);
        const v = y.map((_, i) => Math.exp(sy + b * (i - sx)));
        const km = Math.round(0.3 * n), kanal = KANAL * Math.abs(b) * Math.sqrt((km * km - 1) / 12);
        return { n, kat: Math.exp(b) - 1, razem: v[n - 1] / v[0] - 1, odl: k[n - 1] / v[n - 1] - 1, kanal, km, czas: y.filter((q, i) => Math.abs(q - Math.log(v[i])) <= kanal).length / n, v };
    }

    const API = { KUP, POKAZ, CZAS, ocen, ranking, miesiace, linia };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.NALATA = API;
})(typeof window !== "undefined" ? window : this);
