const test = require("node:test");
const assert = require("node:assert");
const M = require("../../docs/js/metoda.js");

test("etykiety jak w książce (C/Z 20)", () => {
    assert.strictEqual(M.etykieta(10 / 20), "drogo");
    assert.strictEqual(M.etykieta(20 / 20), "odpowiednio");
    assert.strictEqual(M.etykieta(30 / 20), "bardzo_tanio");
    assert.strictEqual(M.etykieta(25 / 20), "atrakcyjnie");
});

test("Synektik: 2,5 mld / 180 mln = 13,88", () => {
    const w = M.wycena(2.5e9, 180e6, 0.2);
    assert.strictEqual(w.cz.toFixed(2), "13.89");
    assert.strictEqual(w.etykieta, "atrakcyjnie");
    assert.strictEqual(M.wycena(2.5e9, -5, 0.2), null);
});

test("tabela zwrotu s. 248: zwrot w trakcie 8. roku", () => {
    const t = M.tabelaZwrotu(100, 7.14, 0.2);
    assert.ok(Math.abs(t[7].suma - 117.82) < 0.02);
    assert.strictEqual(t.findIndex((r) => r.zwrot) + 1, 8);
    assert.strictEqual(M.rokZwrotu(14, 0.2), 8);
});

test("kanał s. 234: dół kanału przebija 130 zł po 3,4 roku", () => {
    const k = M.kanal(130, 5, 0.2);
    assert.ok(Math.abs(k.wartosc - 100) < 1e-9);
    assert.ok(Math.abs(k.lata_dol - 3.4) < 0.05);
});

test("formatowanie po polsku", () => {
    assert.strictEqual(M.kwota(2.5e9, "PLN"), "2,5 mld zł");
    assert.strictEqual(M.kwota(3.3e12, "USD"), "$3,3 bln");
    assert.strictEqual(M.pct(0.07), "+7,0%");
});
