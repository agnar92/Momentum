// Lista „Na lata”: ten sam wynik w JS i w Pythonie na prawdziwych danych, warunki i części portfela.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const N = require("../../docs/js/nalata.js");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "../../docs/data/na_lata.json")));

test("na_lata.json: JS liczy to samo co Python dla każdej spółki", () => {
    let ile = 0;
    D.rows.forEach((w) => {
        const o = N.ocen(D.h["USA:" + w.t].c);
        if (!o) { assert.strictEqual(w.rok, undefined, w.t); return; }
        ile++;
        Object.keys(o).forEach((k) => assert.ok(o[k] == null ? w[k] == null : Math.abs(o[k] - w[k]) < 1e-5 * Math.max(1, Math.abs(o[k])), `${w.t} ${k}: ${o[k]} vs ${w[k]}`));
    });
    assert.ok(ile > 80);
});

test("ranking i części portfela", () => {
    const r = N.ranking(D.rows), c = N.czesci(r);
    assert.ok(r.length >= N.POKAZ && r.every((w) => Math.abs(w.z) <= N.KANAL && w.lat >= 3));
    assert.strictEqual(Object.keys(c).length, 10);
    assert.ok(Math.abs(Object.values(c).reduce((a, b) => a + b, 0) - 1) < 1e-9 && Math.max(...Object.values(c)) <= 0.25);
});

test("jednorazowy strzał odpada, równy wzrost zostaje, za krótka historia = null", () => {
    const rowny = Array.from({ length: 80 }, (_, i) => 10 * 1.02 ** i), strzal = Array.from({ length: 80 }, (_, i) => i < 60 ? 10 : i < 70 ? 10 * 1.3 ** (i - 59) : 10 * 1.3 ** 10);
    const a = N.ocen(rowny), b = N.ocen(strzal);
    assert.ok(Math.abs(a.rok - (1.02 ** 12 - 1)) < 1e-9 && Math.abs(a.bez - a.rok) < 1e-9 && a.r2 > 0.999 && Math.abs(a.tempo - 1) < 1e-9 && a.pkt > 26);
    assert.ok(b.rok > 0.2 && b.pkt == null);
    assert.strictEqual(N.ocen(rowny.slice(0, 36)), null);
    assert.deepStrictEqual(N.miesiace({ od: "2025-11", c: [1, 2, 3] }), ["2025-11", "2025-12", "2026-01"]);
});
