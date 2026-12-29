// Lista Momentum USA: kąt linii z 30 tygodni, zasady i Ichimoku (docs/js/kat.js).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const K = require("../../docs/js/kat.js");

const D = path.join(__dirname, "../../docs/data");
const dni = (n) => Array.from({ length: n }, (_, i) => new Date(Date.UTC(2024, 0, 1) + i * 7 * 864e5).toISOString().slice(0, 10));

test("linia: stały wzrost 2 % na tydzień, kurs na linii, skok ostatniego tygodnia nad linią", () => {
    const c = Array.from({ length: 40 }, (_, i) => 10 * Math.pow(1.02, i)), l = K.linia(c);
    assert.ok(Math.abs(l.kat - 0.02) < 1e-9);
    assert.ok(Math.abs(l.z) < 1e-9);
    assert.strictEqual(l.od, 10);
    assert.strictEqual(l.v.length, 30);
    assert.ok(K.linia(c.slice(0, -1).concat(c[39] * 1.3)).z > 0.1);
    assert.strictEqual(K.linia(c.slice(0, 29)), null);
});

test("ranking i miejsce: warunki, kolejność, próg 30", () => {
    const w = (t, kt, x) => Object.assign({ t, kt, mc: 2e10, bt: 1.2 }, x);
    const l = Array.from({ length: 31 }, (_, i) => w("A" + i, 0.05 - i / 1000)), odp = [w("B", 0.9, { bt: 2 }), w("C", 0.9, { mc: 9e9 }), w("D", 0.9, { bt: undefined })];
    const r = K.ranking(odp.concat(l.slice().reverse()));
    assert.deepStrictEqual(r.map((x) => x.t), l.map((x) => x.t));
    assert.deepStrictEqual(K.miejsce(r, l[29]), { m: 30, s: "trzymaj", d: "miejsce 30" });
    assert.strictEqual(K.miejsce(r, l[30]).s, "sprzedaj");
    odp.forEach((x) => assert.strictEqual(K.miejsce(r, x).s, "sprzedaj"));
    assert.match(K.miejsce(r, odp[0]).d, /beta/);
    assert.match(K.miejsce(r, odp[1]).d, /10 mld/);
});

test("GPW: bez progu wielkości, beta < 2", () => {
    const a = { t: "A", kt: 0.02, mc: 2e8, bt: 1 }, b = { t: "B", kt: 0.03, mc: 5e10, bt: 2.1 }, r = K.ranking([a, b], "GPW");
    assert.deepStrictEqual(r.map((x) => x.t), ["A"]);
    assert.strictEqual(K.miejsce(r, a, "GPW").s, "trzymaj");
    assert.match(K.miejsce(r, b, "GPW").d, /beta/);
});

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

test("udział w akcjach i rynek", () => {
    const d = dni(60), stale = { d, c: d.map((_, i) => 100 * Math.pow(1.01, i)) }, dzikie = { d, c: d.map((x) => +x.slice(5, 7) % 2 ? 100 : 150) };
    assert.strictEqual(K.udzial([stale]).u, 1);
    const u = K.udzial([dzikie]);
    assert.ok(u.u < 0.25 && Math.abs(u.u - 0.25 / u.zm) < 1e-12);
    assert.strictEqual(K.trend(stale).nad, true);
    assert.strictEqual(K.trend({ d, c: stale.c.slice().reverse() }).nad, false);
});

test("dane strony: `kt` z Pythona = kąt z JS; pierwsza 30 ma wykres i Ichimoku", () => {
    for (const [rk, plik, kat] of [["USA", "lista.json", "spolki"], ["GPW", "gpw.json", "gpw/spolki"]]) {
    const top = K.ranking(JSON.parse(fs.readFileSync(path.join(D, plik))).rows, rk).slice(0, 30);
    assert.strictEqual(top.length, 30);
    top.forEach((w) => {
        const ce = JSON.parse(fs.readFileSync(path.join(D, kat, w.t + ".json"))).ceny;
        assert.ok(Math.abs(K.linia(ce.c).kat - w.kt) < 1e-6, w.t);
        const h = K.wykresyHTML(ce);
        assert.ok(!/NaN|undefined/.test(h), w.t);
        assert.match(h, /tydzień/);
        assert.match(h, /chmur/, w.t);
    });
    }
});
