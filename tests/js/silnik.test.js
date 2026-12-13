// Zgodność silnika metody w JS (docs/js/silnik.js) z Pythonem (momentum/metoda.py): każda karta z docs/data przeliczona w JS
// musi dać ten sam werdykt, te same statusy i te same liczby co zapisane przez Pythona k.metoda.
"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const S = require("../../docs/js/silnik.js");

const DANE = path.join(__dirname, "../../docs/data");
const IX = fs.existsSync(path.join(DANE, "indeksy.json")) ? JSON.parse(fs.readFileSync(path.join(DANE, "indeksy.json"), "utf8")) : {};

// Python zapisuje liczby zaokrąglone do 6 miejsc (metoda._czysc), NaN / ∞ jako null
function rozne(a, b, sc) {
    if (typeof a === "number" && Number.isFinite(a)) a = Math.round(a * 1e6) / 1e6;
    else if (typeof a === "number") a = null;
    if (a === undefined) a = null;
    if (b === undefined) b = null;
    if (typeof a === "number" && typeof b === "number") return Math.abs(a - b) <= 2e-6 + 1e-9 * Math.abs(b) ? null : `${sc}: ${a} ≠ ${b}`;
    if (Array.isArray(b) || (b && typeof b === "object")) {
        if (!a || typeof a !== "object") return `${sc}: ${JSON.stringify(a)} ≠ ${JSON.stringify(b)}`;
        const klucze = new Set([...Object.keys(a), ...Object.keys(b)]);
        for (const k of klucze) { const r = rozne(a[k], b[k], sc + "." + k); if (r) return r; }
        return null;
    }
    return a === b ? null : `${sc}: ${JSON.stringify(a)} ≠ ${JSON.stringify(b)}`;
}

for (const [rynek, kat] of [["USA", "spolki"], ["GPW", "gpw/spolki"]]) {
    const dir = path.join(DANE, kat);
    if (!fs.existsSync(dir)) continue;
    test(`silnik JS = metoda.py na kartach ${rynek}`, () => {
        const bledy = [];
        let n = 0;
        for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".json"))) {
            const k = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
            if (!k.metoda) continue;
            const py = k.metoda, js = S.ocena(k, rynek, py.rynek_r1, IX);
            const r = rozne(JSON.parse(JSON.stringify(js)), py, f);
            if (r) bledy.push(r);
            n++;
        }
        assert.ok(n > 50, "za mało kart: " + n);
        assert.deepStrictEqual(bledy.slice(0, 15), [], `${bledy.length} z ${n} kart różni się`);
    });
}

test("szybkiWzrost: każdy z 8 kwartałów wyższy od poprzedniego o ≥ 20 %", () => {
    const hq = (rr) => { const w = [100]; rr.forEach((v) => w.push(w[w.length - 1] * (1 + v))); return { q: w.map((x, i) => { const ym = 2024 * 12 + 11 + 3 * i; return [`${Math.floor(ym / 12)}-${String(ym % 12 + 1).padStart(2, "0")}-28`, x]; }) }; };
    assert.equal(S.szybkiWzrost(hq(Array(8).fill(0.25))).s, true);
    assert.equal(S.szybkiWzrost(hq([...Array(7).fill(0.25), 0.19])).s, false);
    assert.equal(S.szybkiWzrost(hq(Array(7).fill(0.3))).s, null);
    assert.ok(Math.abs(S.szybkiWzrost(hq([0.5, 0.4, 0.3, 0.25, 0.3, 0.3, 0.3, 0.3])).min - 0.25) < 1e-12);
    assert.ok(S.szybkiWzrost(hq([-0.1, ...Array(7).fill(0.3)])).min < 0);
});
