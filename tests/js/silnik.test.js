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
// progi percentyli oceny jakości USA (metoda.przelicz) — te same, które przeglądarka wczytuje z data/jakosc_progi.json
if (fs.existsSync(path.join(DANE, "jakosc_progi.json"))) S.ustawProgiJakosci(JSON.parse(fs.readFileSync(path.join(DANE, "jakosc_progi.json"), "utf8")));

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

test("USA: próg Jakości z pola w skanerze (domyślnie 80)", () => {
    const S = require("../../docs/js/silnik.js"), ok = ["ok", "ok", "ok", "ok"];
    assert.equal(S.JAKOSC_SPELNIA, 80);
    const war = ["ok", "ok", "brak"];
    assert.equal(S.werdyktUsa(ok, 75, war), "obserwuj");
    assert.equal(S.werdyktUsa(ok, 75, war, false, 70), "spelnia");
    assert.equal(S.werdyktUsa(ok, 85, war, false, 90), "obserwuj");
    assert.equal(S.werdyktUsa(ok, 90, ["nie", "ok", "ok"]), "obserwuj");            // szczyt cyklu
    assert.equal(S.werdyktUsa(["nie", "ok", "ok", "ok"], 90, war), "obserwuj");
    assert.equal(S.werdyktUsa(["nie", "ok", "ok", "ok"], 90, { cykl: "ok" }, true), "spelnia");   // stabilna
    assert.equal(S.typUsa(["nie"], true), "stabilna");
});
