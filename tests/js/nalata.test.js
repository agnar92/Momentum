// Rankingi Momentum: ten sam wynik w JS i w Pythonie na prawdziwych danych, te same warunki w każdym zakresie.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const N = require("../../docs/js/nalata.js");

const DIR = path.join(__dirname, "../../docs/data"), D = JSON.parse(fs.readFileSync(path.join(DIR, "na_lata.json")));
const TYG = ["260", "104", "52", "30"];

test("na_lata.json: JS liczy to samo co Python dla każdej spółki i zakresu", () => {
    for (const [rk, kat] of [["USA", "spolki"], ["GPW", "gpw/spolki"]]) {
        let ile = 0;
        D[rk].rows.forEach((w) => {
            const h = D.h[rk + ":" + w.t], ce = JSON.parse(fs.readFileSync(path.join(DIR, kat, w.t + ".json"))).ceny || { d: [], c: [] }, c = ce.c;
            for (const z of ["max", "10l", ...TYG]) {
                if (!w.z[z] || (TYG.includes(z) && ce.d[ce.d.length - 1] !== D[rk].tydz)) continue;   // karta nowsza niż ranking (Yahoo zawiodło)
                const o = TYG.includes(z) ? N.tydzien(c, +z) : N.ocen(h.c, z === "10l" ? 120 : 0);
                ile++;
                Object.keys(o).filter((k) => k !== "od").forEach((k) => assert.ok(Math.abs(o[k] - w.z[z][k]) < 1e-5 * Math.max(1, Math.abs(o[k])), `${w.t} ${z} ${k}: ${o[k]} vs ${w.z[z][k]}`));
            }
        });
        assert.ok(ile > 5 * D[rk].rows.length, rk);
    }
});

test("ranking: w każdym zakresie te same warunki i kolejność po wzrost × czas", () => {
    for (const rk of ["USA", "GPW"]) for (const z of ["max", "10l", ...TYG]) {
        const { dobre, reszta } = N.ranking(D[rk].rows, z);
        assert.ok(dobre.length, rk + z);
        assert.ok(dobre.every((w) => w.z[z].czas > 0.8 && Math.abs(Math.log(1 + w.z[z].odl)) <= w.z[z].kanal + 1e-5 && N.powod(w.z[z]) === ""), rk + z);
        if (z === "10l") assert.ok(dobre.concat(reszta).every((w) => w.z[z].lat >= 10), rk);
        assert.ok(reszta.every((w) => w.z[z].rok > 0 && N.powod(w.z[z])), rk + z);
        for (const l of [dobre, reszta]) assert.ok(l.every((w, i) => !i || N.punkty(l[i - 1].z[z]) >= N.punkty(w.z[z])));
    }
});

test("kanał z samej prostej: skoki kursu go nie poszerzają, 10 lat zamiast całej historii", () => {
    const rowny = Array.from({ length: 121 }, (_, i) => 10 * 1.02 ** i), a = N.ocen(rowny);
    assert.ok(Math.abs(a.rok - (1.02 ** 12 - 1)) < 1e-9 && a.czas === 1 && a.ok === 1 && N.punkty(a) > 26);
    assert.ok(Math.abs(a.kanal - 2 * Math.log(1.02) * Math.sqrt((36 * 36 - 1) / 12)) < 1e-9);
    const skacze = N.ocen(rowny.map((x, i) => x * (i % 2 ? 1.6 : 1 / 1.6)));
    assert.ok(Math.abs(skacze.kanal / a.kanal - 1) < 0.05 && skacze.czas < 0.1 && !skacze.ok);
    assert.strictEqual(N.ocen(rowny.slice(1)), null);      // 119 miesięcy to jeszcze nie 10 lat
    assert.ok(N.ocen(rowny.slice(1), 0) && N.ocen(rowny.slice(0, 36), 0) === null);
    const stara = Array(200).fill(100).concat(Array.from({ length: 121 }, (_, i) => 100 * 1.02 ** i));
    assert.ok(Math.abs(N.ocen(stara).rok - a.rok) < 1e-9 && N.ocen(stara, 0).rok < 0.2 && N.ocen(stara).od === 200);
    assert.deepStrictEqual(N.miesiace({ od: "2025-11", c: [1, 2, 3] }), ["2025-11", "2025-12", "2026-01"]);
});

test("tygodnie i cała historia: ten sam kanał, odchylenie prostej z 30 % zakresu", () => {
    const c = Array.from({ length: 200 }, (_, i) => 10 * 1.01 ** i), l = N.tydzien(c, 104), h = N.ocen(c, 0);
    assert.ok(l.km === 31 && l.n === 104 && h.km === 60 && N.ocen(c).km === 36);
    assert.ok(Math.abs(l.kanal - 2 * Math.log(1.01) * Math.sqrt((31 * 31 - 1) / 12)) < 1e-9 && l.czas === 1 && l.ok === 1 && Math.abs(l.rok - (1.01 ** (365.25 / 7) - 1)) < 1e-9);
    assert.strictEqual(N.tydzien(c, 260), null);
    assert.strictEqual(N.powod(N.tydzien(c.slice().reverse(), 30)), "prosta opada");
});

test("wyszukiwarka: ticker przed nazwą, końcówka wskazuje rynek, polskie litery", () => {
    const L = { USA: [{ t: "ALGN", n: "Align" }, { t: "ALE", n: "Allete Inc" }, { t: "BRK-B", n: "Berkshire" }, { t: "NVDA", n: "NVIDIA Corp" }], GPW: [{ t: "ALE", n: "Allegro.eu" }, { t: "ZAB", n: "Żabka Group" }] }, t = (q) => N.szukaj(L, q).map((w) => w.r + ":" + w.t);
    assert.deepStrictEqual(t("ale"), ["GPW:ALE", "USA:ALE"]);
    assert.deepStrictEqual(t("ALE.WA"), ["GPW:ALE"]);
    assert.deepStrictEqual(t("al.us"), ["USA:ALGN", "USA:ALE"]);
    assert.deepStrictEqual(t(" nvidia "), ["USA:NVDA"]);
    assert.deepStrictEqual([t("BRK.B"), t("zabka"), t("żab"), t("xyz"), t("  ")], [["USA:BRK-B"], ["GPW:ZAB"], ["GPW:ZAB"], [], []]);
    assert.strictEqual(N.szukaj(D.USA.rows.length ? { USA: D.USA.rows } : L, "a", 5).length, 5);
});
