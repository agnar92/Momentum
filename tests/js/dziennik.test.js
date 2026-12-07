"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const AI = require("../../docs/js/ai.js");
const DZ = require("../../docs/js/dziennik.js");

function magazyn() { const m = new Map(); return { getItem: (k) => m.has(k) ? m.get(k) : null, setItem: (k, v) => m.set(k, String(v)) }; }

test("dziennik: wpisy z odpowiedzi, dopisywanie bez nadpisywania, wyniki względem indeksu i grupy", () => {
    let w = AI.dodajOdpowiedz(null, JSON.stringify({ model: "GPT", kurs_vs_fundamenty: { co_widzi_rynek: "x", potencjal: 5, obserwuj: { decyzja: "obserwuj" }, miejsce: 1 } }), "GPT", "2026-06-30", "2026-07-01");
    const l = DZ.zWpisu("USA:A", w, [{ model: "Claude", data: "2026-07-01", decyzja: "sprzedaj" }]);
    assert.equal(l.length, 2);
    assert.deepEqual([l[0].zr, l[0].pot, l[0].obs, l[0].miejsce], ["kurs", 5, "obserwuj", 1]);
    assert.equal(l[1].decyzja, "sprzedaj");
    const st = magazyn();
    assert.equal(DZ.dopisz(st, l), 2);
    // nowsza odpowiedź tego samego modelu zastępuje starą w analizie — w dzienniku stara prognoza zostaje
    w = AI.dodajOdpowiedz(w, JSON.stringify({ model: "GPT", kurs_vs_fundamenty: { co_widzi_rynek: "y", potencjal: 1 } }), "GPT", "2026-09-30", "2026-10-01");
    assert.equal(DZ.dopisz(st, DZ.zWpisu("USA:A", w, [])), 1);
    assert.equal(DZ.wpisy(st).length, 3);
    assert.equal(DZ.dopisz(st, l), 0);

    const d = ["2026-06-29", "2026-07-06", "2026-10-05", "2026-12-07"];
    const karty = { "USA:A": { ceny: { d, c: [100, 100, 110, 120] } } };
    const ix = { "S&P 500": { d, c: [1000, 1000, 1000, 1050] } };
    const wyn = DZ.wyniki(DZ.wpisy(st), karty, ix, () => "S&P 500");
    const a = wyn.find((x) => x.data === "2026-07-01" && x.zr === "kurs");
    assert.ok(Math.abs(a.r - 0.2) < 1e-9);
    assert.ok(Math.abs(a.nad - (1.2 / 1.05 - 1)) < 1e-9);
    assert.equal(a.dni, 161);
    const g = DZ.grupy(wyn);
    assert.equal(g[1].tak.n, 1);       // potencjał 4–5
    assert.equal(g[1].przeciw.n, 1);   // potencjał 1–2
    assert.equal(g[4].przeciw.n, 1);   // raport: sprzedaj
    assert.equal(DZ.grupy(wyn, 182)[1].tak.n, 0);
    assert.equal(DZ.cenaW(karty["USA:A"].ceny, "2026-01-01"), null);
    assert.equal(DZ.mediana([3, 1, 2, 10]), 2.5);
});
