/* Lista Momentum „Na lata” (użytkownik, grudzień 2026, research etap 248): ten sam rachunek co momentum/na_lata.py.
   Równy wzrost = wzrost roczny z całej historii bez najlepszych 12 miesięcy × R² linii; kurs w kanale ± 2 odchylenia; wielkość pozycji wg tempa (24 miesiące ÷ cała historia, 0,5–1,5). */
"use strict";
(function (root) {
    const KUP = 10, POKAZ = 30, KANAL = 2, MIN_MIES = 36, TEMPO_MIES = 24;
    const ok = (x) => typeof x === "number" && Number.isFinite(x);

    /** `c0` = miesięczne zamknięcia od debiutu (null = brak) → {lat, rok, bez, r2, z, odch, tempo, czesc, pkt, v0, v1} albo null. */
    function ocen(c0) {
        const od = (c0 || []).findIndex((x) => x > 0), y = od < 0 ? [] : c0.slice(od).map((x) => x > 0 ? Math.log(x) : null), n = y.length;
        const ix = y.map((_, i) => i).filter((i) => y[i] != null), m = ix.length;
        if (n < MIN_MIES + 1 || y[n - 1] == null || m < MIN_MIES) return null;
        const suma = (f) => ix.reduce((a, i) => a + f(i), 0) / m, mx = suma((i) => i), my = suma((i) => y[i]);
        const vx = suma((i) => (i - mx) ** 2), vy = suma((i) => (y[i] - my) ** 2), b = suma((i) => (i - mx) * (y[i] - my)) / vx;
        const r2 = vy > 0 ? b * b * vx / vy : 0, odch = Math.sqrt(Math.max(vy * (1 - r2), 1e-9)), z = (y[n - 1] - my - b * (n - 1 - mx)) / odch;
        let naj = null;
        for (let i = 12; i < n; i++) if (y[i] != null && y[i - 12] != null) naj = Math.max(naj == null ? -Infinity : naj, y[i] - y[i - 12]);
        const bn = (y[n - 1] - y[0] - (naj || 0)) / (n - 13), o = y.slice(-TEMPO_MIES), sx = (TEMPO_MIES - 1) / 2;
        const tempo = b > 0 && !o.includes(null) ? o.reduce((a, v, i) => a + (i - sx) * v, 0) / o.reduce((a, _, i) => a + (i - sx) ** 2, 0) / b : null;
        const bez = Math.exp(12 * bn) - 1, dobra = b > 0 && bn > 0 && tempo != null && Math.abs(z) <= KANAL;
        return { lat: (n - 1) / 12, rok: Math.exp(12 * b) - 1, bez, r2, z, odch, tempo, czesc: tempo == null ? null : Math.min(Math.max(tempo, 0.5), 1.5), pkt: dobra ? 100 * bez * r2 : null,
            v0: Math.exp(my - b * mx), v1: Math.exp(my + b * (n - 1 - mx)) };
    }

    const ranking = (rows) => (rows || []).filter((w) => ok(w.pkt)).sort((a, b) => b.pkt - a.pkt);
    /** Ile procent pieniędzy na tę listę przypada na każdą z 10 pierwszych: {ticker: 0,15}. */
    function czesci(rank) {
        const t = rank.slice(0, KUP), s = t.reduce((a, w) => a + w.czesc, 0);
        return Object.fromEntries(t.map((w) => [w.t, w.czesc / s]));
    }
    const slowo = (t) => !ok(t) ? "–" : t < 0 ? "opada" : t < 0.8 ? "wolniej" : t <= 1.2 ? "jak zwykle" : "szybciej";
    /** Etykiety miesięcy „RRRR-MM” dla serii {od, c}. */
    const miesiace = (h) => { const r = +h.od.slice(0, 4), m = +h.od.slice(5) - 1; return h.c.map((_, i) => `${r + Math.floor((m + i) / 12)}-${String((m + i) % 12 + 1).padStart(2, "0")}`); };

    /** Linia regresji z ostatnich n tygodni: {n, kat, razem, z, s, v: wartości} (jak desktop/regresja.py `linia`). */
    function linia(c, n) {
        const k = (c || []).slice(-n);
        if (k.length < n || !k.every((x) => x > 0)) return null;
        const y = k.map(Math.log), sx = (n - 1) / 2, sy = y.reduce((a, b) => a + b, 0) / n, b = y.reduce((a, v, i) => a + (i - sx) * (v - sy), 0) / y.reduce((a, _, i) => a + (i - sx) ** 2, 0);
        const v = y.map((_, i) => Math.exp(sy + b * (i - sx)));
        return { n, kat: Math.exp(b) - 1, razem: v[n - 1] / v[0] - 1, z: k[n - 1] / v[n - 1] - 1, s: Math.sqrt(y.reduce((a, q, i) => a + (q - Math.log(v[i])) ** 2, 0) / n), v };
    }

    const API = { KUP, POKAZ, KANAL, ocen, ranking, czesci, slowo, miesiace, linia };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.NALATA = API;
})(typeof window !== "undefined" ? window : this);
