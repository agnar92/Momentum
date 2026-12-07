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

test("krótka lista: Synektik s. 238, te same warunki co w Pythonie", () => {
    const w = { wd: "spelnia", wr: [125.4, 128.6, 166.9, 446.9, 624.1, 681.6], h: ["ok", "ok", "ok", "ok"], et: "atrakcyjnie", sp: 0 };
    assert.ok(M.naKrotkiej(w));
    assert.strictEqual(M.krotka({ ...w, wr: [134.8, 125.4, 128.6, 166.9, 446.9, 624.1] }).rok_po_roku, false);
    assert.strictEqual(M.krotka({ ...w, et: "raczej_drogo" }).wycena, false);
    assert.strictEqual(M.krotka({ ...w, sp: 1 }).bez_sygnalu, false);
    assert.strictEqual(M.krotka({ ...w, wd: "obserwuj" }).spelnia, false);
    assert.strictEqual(M.krotka(w, "obserwuj").spelnia, false);
    assert.deepStrictEqual(M.KROTKA.map((x) => x.k), ["spelnia", "rok_po_roku", "dzwignia", "wycena", "bez_sygnalu"]);
});

test("punkty: ✓ = 1, ◐ = ½, ✕ = 0, sygnał sprzedaży odejmuje punkt", () => {
    const r = { wd: "spelnia", sk: ["ok", "ok", "ok", "ok"], h: ["ok", "ok", "ok", "czesc"], wr: [1, 2, 3, 4, 5, 6],
        fz: ["ok", "nie", "czesc", "ok", "ok", "ok"], sp: 1, et: "atrakcyjnie" };
    assert.strictEqual(M.punkty(r), 4 + 3.5 + 1 + 4.5 + 1);
    assert.strictEqual(M.punkty({ ...r, sk: ["ok", "ok", "ok", "ok"], h: ["ok", "ok", "ok", "ok"], fz: Array(6).fill("ok"), sp: 0 }), M.PUNKTY_MAX);
});

test("ruch kursu: znaczniki fazy i fundamentów, blok z sygnałami późnej fazy", () => {
    const Mx = require("../../docs/js/metoda.js");
    assert.ok(Mx.ruchSkrot({ faza: "pozna", fundamenty: "ok" }).includes("Faza późna"));
    assert.ok(Mx.ruchSkrot({ faza: null, fundamenty: "brak" }).includes("kurs nie rośnie"));
    const h = Mx.ruchHTML({ faza: "pozna", fundamenty: "czesc", pozne: [["emisja", 0.03], ["od_dolka", 2.5]], przyspiesza: false, ebit_zysk: true, ebit_lepszy: true });
    assert.ok(h.includes("emisja") && h.includes("+250%") && h.includes("wyszedł ze straty"));
    assert.equal(Mx.ruchHTML(null), "");
});

test("punkty: za co spółka straciła punkty i dlaczego stoi niżej", () => {
    const M = require("../../docs/js/metoda.js");
    const r = { t: "A", sk: ["ok", "ok", "ok", "ok"], h: ["ok", "ok", "ok", "ok"], fz: ["czesc", "ok", "ok", "ok", "ok", "brak"], sz: ["ok", "nie"], wr: [1, 2, 3, 4, 5, 6], wd: "spelnia" };
    const st = M.punktyStraty(r);
    assert.deepEqual(st.map((x) => [x.n, x.ile]), [["zysk potwierdzony gotówką (CFO)", 0.5], ["wypłaty z FCF, nie z długu", 1], ["sygnał: przewartościowanie", 1]]);
    assert.equal(M.punkty(r), M.PUNKTY_MAX - st.reduce((a, x) => a + x.ile, 0));
    const a = { t: "A", pk: 17, straty: [], et: "odpowiednio" }, b = { t: "B", pk: 16.5, straty: [{ k: "fz0", n: "zysk potwierdzony gotówką (CFO)", ile: 0.5 }], et: "bardzo_tanio" };
    assert.match(M.dlaczegoWyzej(a, b), /A ma 17 pkt, B 16,5 — B traci za: zysk potwierdzony gotówką \(CFO\)/);
    assert.match(M.dlaczegoWyzej({ t: "A", pk: 16, et: "bardzo_tanio" }, { t: "B", pk: 16, et: "odpowiednio" }), /tyle samo punktów \(16\) — A ma lepszą wycenę/);
});
