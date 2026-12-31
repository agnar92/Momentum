// Strona Momentum: Ichimoku i indeks wobec średniej (docs/js/kat.js).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const K = require("../../docs/js/kat.js");

const D = path.join(__dirname, "../../docs/data");
const dni = (n) => Array.from({ length: n }, (_, i) => new Date(Date.UTC(2024, 0, 1) + i * 7 * 864e5).toISOString().slice(0, 10));

test("ichimoku: linie, przesunięcie chmury o 26 tygodni i odczyt", () => {
    const n = 130, c = Array.from({ length: n }, (_, i) => 100 + i), k = K.ichimoku({ d: dni(n), c, h: c.map((x) => x + 1), l: c.map((x) => x - 1) });
    assert.strictEqual(k.x.length, n + 26);
    assert.strictEqual(k.tenkan[129], (230 + 220) / 2);        // maks. 229 + 1, min. 221 − 1
    assert.strictEqual(k.kijun[129], (230 + 203) / 2);
    assert.strictEqual(k.a[155], (k.tenkan[129] + k.kijun[129]) / 2);
    assert.strictEqual(k.b[155], (230 + 177) / 2);
    assert.strictEqual(k.chikou[103], c[129]);
    assert.strictEqual(k.odczyt.chmura, "nad");
    assert.strictEqual(k.odczyt.tenkanNad, true);
    assert.strictEqual(K.ichimoku({ d: dni(n), c }), null);
});

test("rynek wobec średniej z 10 miesięcy", () => {
    const d = dni(60), c = d.map((_, i) => 100 * Math.pow(1.01, i));
    assert.strictEqual(K.trend({ d, c }).nad, true);
    assert.strictEqual(K.trend({ d, c: c.slice().reverse() }).nad, false);
});

test("dane strony: spółki z rankingów mają Ichimoku na karcie", () => {
    const N = require("../../docs/js/nalata.js"), L = JSON.parse(fs.readFileSync(path.join(D, "na_lata.json")));
    for (const [rk, kat, z] of [["USA", "spolki", "10l"], ["GPW", "gpw/spolki", "30"]]) N.ranking(L[rk].rows, z).dobre.slice(0, 10).forEach((w) => {
        const h = K.ichimokuHTML(JSON.parse(fs.readFileSync(path.join(D, kat, w.t + ".json"))).ceny);
        assert.ok(!/NaN|undefined/.test(h), w.t);
        assert.match(h, /chmur/, w.t);
    });
});
