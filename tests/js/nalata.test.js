// Lista „Na lata”: ten sam wynik w JS i w Pythonie na prawdziwych danych, warunki listy.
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
        Object.keys(o).filter((k) => k !== "od").forEach((k) => assert.ok(o[k] == null ? w[k] == null : Math.abs(o[k] - w[k]) < 1e-5 * Math.max(1, Math.abs(o[k])), `${w.t} ${k}: ${o[k]} vs ${w[k]}`));
    });
    assert.ok(ile > 80);
});

test("ranking: ponad 80 % czasu w kanale i dziś w kanale, malejąco po wzrost × czas", () => {
    const r = N.ranking(D.rows);
    assert.ok(r.length >= N.POKAZ && r.every((w) => w.czas > 0.8 && Math.abs(Math.log(1 + w.odl)) <= w.kanal + 1e-6 && w.lat >= 3));
    assert.ok(r.every((w, i) => !i || r[i - 1].pkt >= w.pkt && Math.abs(w.pkt - 100 * w.rok * w.czas) < 1e-3));
});

test("kanał z samej prostej: skoki kursu go nie poszerzają, 10 lat zamiast całej historii", () => {
    const rowny = Array.from({ length: 80 }, (_, i) => 10 * 1.02 ** i), a = N.ocen(rowny);
    assert.ok(Math.abs(a.rok - (1.02 ** 12 - 1)) < 1e-9 && Math.abs(a.bez - a.rok) < 1e-9 && a.czas === 1 && a.pkt > 26);
    assert.ok(Math.abs(a.kanal - 2 * Math.log(1.02) * Math.sqrt((36 * 36 - 1) / 12)) < 1e-9);
    const skacze = N.ocen(rowny.map((x, i) => x * (i % 2 ? 1.6 : 1 / 1.6)));
    assert.ok(Math.abs(skacze.kanal / a.kanal - 1) < 0.05 && skacze.czas < 0.1 && skacze.pkt == null);
    assert.strictEqual(N.ocen(rowny.slice(0, 36)), null);
    const stara = Array(200).fill(100).concat(Array.from({ length: 121 }, (_, i) => 100 * 1.02 ** i));
    assert.ok(Math.abs(N.ocen(stara).rok - a.rok) < 1e-9 && N.ocen(stara, 0).rok < 0.2 && N.ocen(stara).od === 200);
    assert.deepStrictEqual(N.miesiace({ od: "2025-11", c: [1, 2, 3] }), ["2025-11", "2025-12", "2026-01"]);
});

test("krótsze zakresy i cała historia: ten sam kanał, odchylenie prostej z 30 % zakresu", () => {
    const c = Array.from({ length: 200 }, (_, i) => 10 * 1.01 ** i), l = N.linia(c, 104), h = N.ocen(c, 0);
    assert.strictEqual(l.km, 31);
    assert.ok(Math.abs(l.kanal - 2 * Math.log(1.01) * Math.sqrt((31 * 31 - 1) / 12)) < 1e-9 && l.czas === 1 && Math.abs(l.odl) < 1e-9);
    assert.strictEqual(h.km, 60);
    assert.strictEqual(N.ocen(c).km, 36);
});
