const test = require("node:test");
const assert = require("node:assert");
const W = require("../../docs/js/wspolne.js");

test("DCF: te same liczby co Python (tests/test_ocena.py)", () => {
    let pv = 0, rev = 100;
    for (let t = 1; t <= 10; t++) { const g = t <= 5 ? 0.1 : 0.1 + (0.03 - 0.1) * (t - 5) / 5; rev *= 1 + g; pv += rev * 0.2 / Math.pow(1.1, t); }
    pv += rev * 0.2 * 1.03 / 0.07 / Math.pow(1.1, 10);
    const v = W.dcf({ rev: 100, marza: 0.2, g: 0.1, akcje: 10, gotowka: 50, dlug: 20 });
    assert.ok(Math.abs(v - (pv + 30) / 10) < 1e-9);
    assert.strictEqual(W.dcf({ rev: 100, marza: 0, g: 0.1, akcje: 10 }), null);
});

test("implikowany wzrost odtwarza cenę", () => {
    const p = { rev: 100, marza: 0.2, g: 0.1, akcje: 10 };
    const cena = W.dcf(p), g = W.implikowane(p, cena, "g", -0.3, 0.8);
    assert.ok(Math.abs(g - 0.1) < 1e-6);
    assert.strictEqual(W.implikowane(p, 1e9, "g", -0.3, 0.8), null);
});

test("PEG i etykiety wyceny", () => {
    const s = W.pegScen(30, 0.25);
    assert.ok(Math.abs(s.base.peg - 1.2) < 1e-9 && s.bear.peg > s.bull.peg);
    assert.strictEqual(W.etykieta(0.5), "Bardzo tania");
    assert.strictEqual(W.etykieta(-0.5), "Bardzo droga");
    assert.strictEqual(W.etykieta(null, 0.8), "Niedowartościowana");
    assert.strictEqual(W.etykieta(0.5, 3.3), "Bardzo droga");          // PEG ma pierwszeństwo przed DCF
    assert.strictEqual(W.etykieta(-0.5, 1.5), "Wyceniona uczciwie");
    assert.strictEqual(W.pozycjaWyceny(0), 0.5);
});

test("formatowanie po polsku", () => {
    assert.strictEqual(W.fmtPct(0.1234, 1, true), "+12,3 %");
    assert.strictEqual(W.fmtUsd(3.5e12), "3,5 bln");
    assert.strictEqual(W.fmtUsd(-2e9), "−2,0 mld");
});


test("znacznik Jakość 7/7 i filtr", () => {
    const a = { t: "A", n: "A", st: { "Jakość (7 kryteriów)": [7, 7] } }, b = { t: "B", n: "B", st: { "Jakość (7 kryteriów)": [6, 7] } };
    assert.strictEqual(W.jakosc77(a), true);
    assert.strictEqual(W.jakosc77(b), false);
});

test("dokup: cel 10 % konta, pierwszy zakup 20 % celu, kolejne 10 % raz w miesiącu przy PEG 0–2 i ruchu ±7 %", () => {
    const w = { A: { t: "A", c: 100, peg: 1, o: { ogolna: 6 }, rank: 251 }, B: { t: "B", c: 50, peg: 0.2, o: { ogolna: 10 }, rank: 1 }, C: { t: "C", c: 10, peg: 1, sp: ["przychody"] },
        D: { t: "D", c: 10, peg: 2.5 }, E: { t: "E", c: 107, peg: 1.5 }, F: { t: "F", c: 104, peg: 1 }, G: { t: "G", c: 90, peg: 1 } };
    const p = [{ t: "A", akcje: 0 }, { t: "B", akcje: 0 }, { t: "C", akcje: 1 }, { t: "D", akcje: 0 }, { t: "E", akcje: 1, koszt: 100 },
        { t: "F", akcje: 1, koszt: 100 }, { t: "G", akcje: 1, ost: { c: 100, d: "2026-11-03" } }];
    let d = W.dokup(p, w, { konto: 10000, dzis: "2026-12-05" });
    const k = (d_) => Object.fromEntries(d_.pozycje.map((x) => [x.t, x.kwota]));
    assert.deepStrictEqual(k(d), { A: 200, B: 200, C: 0, D: 0, E: 100, F: 0, G: 100 });   // cel 1000: pierwszy 200, kolejny 100; F ruch +4 % — czeka
    assert.ok(d.pozycje.find((x) => x.t === "F").powod.includes("±7"));
    d = W.dokup(p, w, { konto: 10000, dzis: "2026-11-20" });                               // G już kupione w tym miesiącu
    assert.strictEqual(k(d).G, 0);
    d = W.dokup(p, w, { konto: 10000, dzis: "2026-12-05", budzet: 300 });                   // budżet: najpierw najwięcej punktów (B, potem A …)
    assert.strictEqual(k(d).B, 200); assert.strictEqual(k(d).A + k(d).E + k(d).G, 100);
    assert.ok(Math.abs(W.punkty(w.B).punkty - 29 / 3) < 1e-9); assert.strictEqual(W.punkty(w.D), null);
    d = W.dokup(p, w, { konto: 40000, kurs: 4, dzis: "2026-12-05" });                   // konto w PLN: cel 4000 zł, pierwszy zakup 800 zł = 2 akcje A po 100 USD
    assert.strictEqual(k(d).A, 800); assert.strictEqual(d.pozycje[0].akcjeKup, 2);
    assert.strictEqual(W.sredniKoszt(10, 8, 10, 12), 10);
});


test("PEG Lyncha: wzrost najwyżej 25 %", () => {
    assert.strictEqual(W.peg25(20, 0.66), 20 / 25);
    assert.strictEqual(W.peg25(20, 0.20), 1);
    assert.strictEqual(W.peg25(20, -0.1), null);
});

test("przewaga Buffetta: trzy reguły razem", () => {
    assert.strictEqual(W.buffettM({ bf_nm: 0.25, bf_dlug_lat: 1, bf_sga_gp: 0.2 }), true);
    assert.strictEqual(W.buffettM({ bf_nm: 0.25, bf_dlug_lat: 5, bf_sga_gp: 0.2 }), false);
    assert.strictEqual(W.buffettM({ bf_nm: 0.25, bf_dlug_lat: 1 }), false);
});

test("dokup: pierwszy zakup bez PEG 0–2, gdy fundamenty bardzo dobre (Jakość 7/7 albo Siła ≥ 7); dokup dalej tylko przy PEG 0–2", () => {
    const w = { H: { t: "H", c: 100, peg: 3, o: { sila: 7.5, ogolna: 7 }, rank: 10 }, I: { t: "I", c: 100, peg: 3, st: { "Jakość (7 kryteriów)": [7, 7] } },
        J: { t: "J", c: 100, peg: 3, o: { sila: 6 } }, K: { t: "K", c: 120, peg: 3, o: { sila: 9 } }, L: { t: "L", c: 100, peg: 3, o: { sila: 9 }, sp: ["zysk"] } };
    const p = [{ t: "H", akcje: 0 }, { t: "I", akcje: 0 }, { t: "J", akcje: 0 }, { t: "K", akcje: 1, koszt: 100 }, { t: "L", akcje: 0 }];
    const d = W.dokup(p, w, { konto: 10000, dzis: "2026-12-05" });
    const k = Object.fromEntries(d.pozycje.map((x) => [x.t, x.kwota]));
    assert.deepStrictEqual(k, { H: 200, I: 200, J: 0, K: 0, L: 0 });     // J — zwykłe fundamenty, PEG 3; K — posiadana, PEG 3 → czeka; L — ⬇
    assert.ok(d.pozycje.find((x) => x.t === "K").powod.includes("dokup przy 0–2"));
});

test("filtr Buffetta + Lynch: 3 reguły, typ, reszta reguł i wycena", () => {
    const r = { t: "X", bf: 1, typ: "Stabilnie rosnąca", peg: 1.3, st: { "Buffett (8 reguł)": [6, 8] } };
    assert.strictEqual(W.buffettFiltr(r), true);
    assert.strictEqual(W.buffettFiltr({ ...r, bf: null }), false);
    assert.strictEqual(W.buffettFiltr({ ...r, typ: "Cykliczna" }), false);
    assert.strictEqual(W.buffettFiltr({ ...r, typ: "Wychodząca z kłopotów" }), true);
    assert.strictEqual(W.buffettReszta(r), 3);
    assert.strictEqual(W.buffettReszta({}), null);
    assert.deepStrictEqual([0.3, 0.8, 1.3, 2.5].map((peg) => W.dobraWycena({ ...r, peg })), ["bardzo tania", "tania", "dobra", "droga"]);
    assert.strictEqual(W.dobraWycena({ ...r, typ: "Wychodząca z kłopotów" }), null);
});

test("sma: średnia krocząca, null przy braku danych", () => {
    assert.deepStrictEqual(W.sma([1, 2, 3, 4, 5], 3), [null, null, 2, 3, 4]);
    assert.deepStrictEqual(W.sma([1, null, 3, 4], 2), [null, null, null, 3.5]);
});

test("werdykt: filtr Buffetta, typ Lyncha, wycena PEG / DCF i pozostałe reguły", () => {
    const baza = { bf: 1, typ: "Stabilnie rosnąca", peg: 1.3, dcf_pot: 0.1, st: { "Buffett (8 reguł)": [6, 8] } };
    assert.strictEqual(W.werdykt(baza).poziom, "kup");
    assert.strictEqual(W.werdykt({ ...baza, bf: null }).poziom, "pomin");
    assert.strictEqual(W.werdykt({ ...baza, typ: "Cykliczna" }).poziom, "pomin");
    assert.strictEqual(W.werdykt({ ...baza, peg: 2.6 }).poziom, "obserwuj");
    assert.strictEqual(W.werdykt({ ...baza, peg: 0.3 }).poziom, "obserwuj");
    assert.strictEqual(W.werdykt({ ...baza, st: { "Buffett (8 reguł)": [5, 8] } }).poziom, "obserwuj");
    assert.strictEqual(W.werdykt({ ...baza, typ: "Wychodząca z kłopotów", peg: null }).poziom, "kup");
    assert.strictEqual(W.werdykt({ ...baza, typ: "Wychodząca z kłopotów", peg: null, dcf_pot: -0.2 }).poziom, "obserwuj");
    assert.ok(W.werdykt(baza).powody.length >= 3);
});
