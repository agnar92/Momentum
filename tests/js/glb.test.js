// Linie GLB: szczyt wszech czasów niepobity co najmniej 3 miesiące, rysowany do przebicia (docs/js/wykres.js).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const W = require("../../docs/js/wykres.js");

test("glb: długa przerwa po szczycie daje linię do miejsca przecięcia, krótka nie", () => {
    const l = W.glb([1, 5, 4, 3, 4, 6, 5, 7, 6, 5, 6], 3);
    assert.deepStrictEqual(l, [{ i0: 1, i1: 4.5, v: 5, akt: false }, { i0: 7, i1: 10, v: 7, akt: true }]);
    assert.deepStrictEqual(W.glb([1, 2, 3, 4, 5], 3), []);
    assert.deepStrictEqual(W.glb([1, 5, 4, null, 4, 6], 3).map((x) => x.i1), [4.5]);
});

test("glb: krótki zakres zna szczyt sprzed początku tygodni, okno przycina linię z lewej", () => {
    const d = Array.from({ length: 40 }, (_, i) => new Date(Date.UTC(2024, 0, 1) + i * 7 * 864e5).toISOString().slice(0, 10));
    const c = d.map((_, i) => 50 + i), mies = { od: "2023-01", c: [60, 80, 70, 60, 55, 50, 50, 50, 50, 50, 50, 50, 55] };   // szczyt 80 z lutego 2023, przebity po 30 tygodniach
    assert.deepStrictEqual(W.glbZakres(false, { d, c }, mies, 10), [{ i0: 0, i1: 21, v: 80, akt: false }]);
    assert.deepStrictEqual(W.glbZakres(false, { d, c }, mies, 32), []);      // przebita przed oknem
    assert.deepStrictEqual(W.glbZakres(true, null, mies, 3), [{ i0: 0, i1: 9, v: 80, akt: true }]);
});
