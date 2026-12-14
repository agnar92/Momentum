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

test("krótka lista: mierzalne wytyczne z książki, te same warunki co w Pythonie", () => {
    const w = { wd: "spelnia", wr: [125.4, 128.6, 166.9, 446.9, 624.1, 681.6], h: ["ok", "ok", "ok", "ok"], et: "raczej_drogo", sp: 0,
        fz: ["nie", "nie", "ok", "czesc", "ok", "ok"], sz: ["ok", "ok"] };
    assert.ok(M.naKrotkiej(w));
    assert.strictEqual(M.rokPoRoku({ ...w, wr: [134.8, 125.4, 128.6, 166.9, 446.9, 624.1] }), false);
    assert.strictEqual(M.krotka({ ...w, fz: ["ok", "ok", "ok", "nie", "ok", "ok"] }).dlug, false);
    assert.strictEqual(M.krotka({ ...w, fz: ["ok", "ok", "ok", "ok", "nie", "ok"] }).plynnosc, false);
    assert.strictEqual(M.krotka({ ...w, fz: ["ok", "ok", "ok", "nd", "nd", "ok"] }).dlug, true);
    assert.strictEqual(M.krotka({ ...w, sz: ["nie", "ok"] }).dowozi, false);
    assert.strictEqual(M.krotka({ ...w, sz: ["ok", "nie"] }).bez_przewart, false);
    assert.strictEqual(M.krotka(w, "obserwuj").spelnia, false);
    assert.deepStrictEqual(M.KROTKA.map((x) => x.k), ["spelnia", "dzwignia", "dlug", "plynnosc", "dowozi", "bez_przewart"]);
});

test("punkty: ✓ = 1, ◐ = ½, ✕ = 0, sygnał sprzedaży odejmuje punkt", () => {
    const r = { wd: "spelnia", sk: ["ok", "ok", "ok", "ok"], h: ["ok", "ok", "ok", "czesc"], wr: [1, 2, 3, 4, 5, 6],
        fz: ["ok", "nie", "czesc", "ok", "ok", "ok", "nie"], sp: 1, et: "atrakcyjnie" };
    assert.strictEqual(M.punkty(r), 4 + 3.5 + 1 + 4.5 + 1);
    assert.strictEqual(M.punkty({ ...r, sk: ["ok", "ok", "ok", "ok"], h: ["ok", "ok", "ok", "ok"], fz: Array(17).fill("ok"), sp: 0 }), M.PUNKTY_MAX);
    assert.strictEqual(M.punkty({ ...r, fz: [...r.fz.slice(0, 6), "ok"] }), 4 + 3.5 + 1 + 5.5 + 1);   // ROCE ≥ 25% = punkt
    assert.strictEqual(M.PUNKTY_MAX, 28);
    // dalsze kontrole sprawozdań (indeksy 7–16) też są po punkcie; „brak” = 0, „nd” poza maksimum (wynik przeskalowany do 28)
    assert.strictEqual(M.punkty({ ...r, fz: [...r.fz, "ok", "czesc", "nie", "brak", "nd"] }), Math.round((4 + 3.5 + 1 + 4.5 + 1 + 1 + 0.5) / 27 * 28 * 10) / 10);
    // bank: zadłużenie i płynność „nd” nie dają darmowych punktów — wszystkie sprawdzalne warunki spełnione = 28, połowa = 14
    const bank = { sk: Array(4).fill("ok"), h: Array(4).fill("ok"), wr: [1, 2, 3, 4, 5, 6], fz: Array(17).fill("ok").map((s, i) => [3, 4, 6, 8].includes(i) ? "nd" : s), sp: 0 };
    assert.strictEqual(M.punkty(bank), 28);
    assert.strictEqual(M.punkty({ ...bank, fz: bank.fz.map((s) => s === "ok" ? "czesc" : s), sk: Array(4).fill("czesc"), h: Array(4).fill("czesc"), wr: [1, 1, 1, 1, 1, 1], sp: 2 }), Math.round((2 + 2 + 6.5) / 24 * 28 * 10) / 10);
});

test("ruch kursu: znaczniki fazy i fundamentów, blok z sygnałami późnej fazy", () => {
    const Mx = require("../../docs/js/metoda.js");
    assert.ok(Mx.ruchSkrot({ faza: "pozna", fundamenty: "ok" }).includes("Faza późna"));
    assert.ok(Mx.ruchSkrot({ faza: null, fundamenty: "brak" }).includes("kurs nie rośnie"));
    const h = Mx.ruchHTML({ faza: "pozna", fundamenty: "czesc", pozne: [["emisja", 0.03], ["od_dolka", 2.5]], przyspiesza: false, ebit_zysk: true, ebit_lepszy: true });
    assert.ok(h.includes("emisja") && h.includes("+250%") && h.includes("wyszedł ze straty"));
    assert.equal(Mx.ruchHTML(null), "");
});

test("kandydat na podwojenie: książka + pełny Smith", () => {
    assert.equal(M.podwojenie({ wd: "spelnia", rc: 1, sm: 1 }), 1);
    assert.equal(M.podwojenie({ wd: "spelnia", rc: 1, sm: null }), 0);
    assert.equal(M.podwojenie({ wd: "spelnia", rc: 1, sm: 0 }), 0);
    assert.equal(M.podwojenie({ wd: "obserwuj", rc: 1, sm: 1 }), 0);
});

test("P/S w czasie: cena × akcje ÷ przychody 12 m, mediana z 3 lat", () => {
    // przychody 100 / kwartał (400 / rok), 10 akcji, cena 40 → 80: P/S 1 → 2
    const q = [], d = [], c = [];
    for (let i = 0; i < 24; i++) { const m = new Date(Date.UTC(2021, 2 + 3 * i, 1)); m.setUTCDate(0); q.push([m.toISOString().slice(0, 10), 100, 10, 10, 0, 0, 0]); }
    for (let i = 0; i < 260; i++) { d.push(new Date(Date.UTC(2021, 11, 1) + i * 7 * 864e5).toISOString().slice(0, 10)); c.push(i < 220 ? 40 : 80); }
    const k = { ceny: { d, c }, hist: { q, y: [["2022-12-31", 400, 0, 0, 0, 0, 0, 0, 10]], ltm: ["2026-12-31", 400, 0, 0, 0, 10] } };
    const p = M.psSeria(k);
    assert.ok(p);
    assert.ok(Math.abs(p.ps[0] - 1) < 1e-9);
    assert.ok(Math.abs(p.teraz - 2) < 1e-9);
    assert.ok(Math.abs(p.mediana3 - 1) < 1e-9 && Math.abs(p.odMediany - 1) < 1e-9);
    assert.equal(M.psSeria({ ceny: { d, c }, hist: { q: q.slice(0, 2), y: [] } }), null);
});

test("ocena P/S względem mediany: ±10 %", () => {
    assert.equal(M.psOcena(-0.2).k, "tanio");
    assert.equal(M.psOcena(0.05).k, "srodek");
    assert.equal(M.psOcena(0.3).k, "drogo");
    assert.equal(M.psOcena(null), null);
});

test("ichimoku: tygodniowy 9 / 26 / 52, przesunięcia 26, odczyt", () => {
    const d = [], c = [];
    for (let i = 0; i < 260; i++) { d.push(new Date(Date.UTC(2021, 11, 3) + i * 7 * 864e5).toISOString().slice(0, 10)); c.push(100 + i * 0.5); }
    const ik = M.ichimoku(d, c);
    assert.equal(ik.n, 260); assert.equal(ik.x.length, 286);
    assert.ok(ik.tenkan[8] != null && ik.tenkan[7] == null && ik.kijun[25] != null && ik.kijun[24] == null);
    assert.equal(ik.chikou[0], ik.close[26]); assert.equal(ik.chikou[259 - 25], null);
    assert.equal(ik.a[25 + 26], (ik.tenkan[25] + ik.kijun[25]) / 2);
    assert.ok(ik.b[51 + 26] != null && ik.b[76] == null);
    assert.equal(ik.odczyt.chmura, "nad"); assert.equal(ik.odczyt.tenkanNad, true); assert.ok(ik.odczyt.kijun > 0 && ik.odczyt.chikou > 0);
    assert.equal(ik.x[260], new Date(Date.parse(ik.x[259] + "T00:00:00Z") + 7 * 864e5).toISOString().slice(0, 10));
    // spadek po wzroście: kurs pod Kijun, przecięcie Tenkan / Kijun w dół
    const c2 = c.map((x, i) => i < 200 ? x : c[199] - (i - 199) * 2);
    const o2 = M.ichimoku(d, c2).odczyt;
    assert.ok(o2.kijun < 0); assert.equal(o2.tenkanNad, false); assert.equal(o2.przeciecie.wGore, false);
    assert.equal(M.ichimoku(d.slice(0, 50), c.slice(0, 50)), null);
    assert.equal(M.ichimoku(d, c, "m").okres, "m");
});

test("skalaAkcji: ADR i klasy akcji — mnożnik do akcji notowanych, zwykła różnica dat = 1", () => {
    const k = (mcap, price, ltm) => ({ m: { mcap, price }, hist: { ltm: ["2026-09-30", 1, 1, 0, 0, ltm], y: [] } });
    assert.equal(M.skalaAkcji(k(1e9, 10, 1e8)), 1);
    assert.equal(M.skalaAkcji(k(1e9, 10, 1.1e8)), 1);
    assert.equal(M.skalaAkcji(k(1e9, 200, 1e8)), 0.05);      // ADR = 20 akcji zwykłych
    assert.equal(M.skalaAkcji({ m: {}, hist: {} }), 1);
});
