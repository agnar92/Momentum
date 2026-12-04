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

test("PEG, etykiety, percentyle", () => {
    const s = W.pegScen(30, 0.25);
    assert.ok(Math.abs(s.base.peg - 1.2) < 1e-9 && s.bear.peg > s.bull.peg);
    assert.strictEqual(W.etykieta(0.5), "Bardzo tania");
    assert.strictEqual(W.etykieta(-0.5), "Bardzo droga");
    assert.strictEqual(W.etykieta(null, 0.8), "Niedowartościowana");
    assert.strictEqual(W.etykieta(0.5, 3.3), "Bardzo droga");          // PEG ma pierwszeństwo przed DCF
    assert.strictEqual(W.etykieta(-0.5, 1.5), "Wyceniona uczciwie");
    assert.strictEqual(W.pozycjaPeg(2), 0.5);
    assert.strictEqual(W.opisPercentyla(0.93).k, "b-dobrze");
    assert.strictEqual(W.pozycjaWyceny(0), 0.5);
});

test("formatowanie po polsku", () => {
    assert.strictEqual(W.fmtPct(0.1234, 1, true), "+12,3 %");
    assert.strictEqual(W.fmtUsd(3.5e12), "3,5 bln");
    assert.strictEqual(W.fmtUsd(-2e9), "−2,0 mld");
});

const R = [
    { t: "A", n: "Alfa", s: "T", typ: "Szybko rosnąca", et: "Bardzo tania", o: { ogolna: 8 }, st: { "Jakość (7 kryteriów)": [7, 7] }, peg: 0.5, dcf_pot: 0.5 },
    { t: "B", n: "Beta", s: "F", typ: "Wolno rosnąca", et: "Droga", o: { ogolna: 5 }, st: { "Jakość (7 kryteriów)": [3, 7] }, peg: -1, dcf_pot: -0.2 },
    { t: "C", n: "Gamma", s: "T", typ: "Szybko rosnąca", et: null, o: { ogolna: null }, st: { "Jakość (7 kryteriów)": [6, 7] }, peg: 1.5, dcf_pot: null },
];

test("filtr i sortowanie listy", () => {
    assert.deepStrictEqual(W.filtruj(R, { sektor: "T" }).map((r) => r.t), ["A", "C"]);
    assert.deepStrictEqual(W.filtruj(R, { strategia: "Jakość (7 kryteriów)", min: 6 }).map((r) => r.t), ["A", "C"]);
    assert.deepStrictEqual(W.filtruj(R, { q: "bet" }).map((r) => r.t), ["B"]);
    assert.deepStrictEqual(W.sortuj(R, "ogolna", -1).map((r) => r.t), ["A", "B", "C"]);
    assert.deepStrictEqual(W.sortuj(R, "peg", 1).map((r) => r.t), ["A", "C", "B"]);
});

test("TTM z kwartałów", () => {
    const q = [["q1", 1], ["q2", 2], ["q3", 3], ["q4", 4], ["q5", null]];
    assert.deepStrictEqual(W.ttmSeria(q, 1), [["q4", 10], ["q5", null]]);
});

test("skład oceny bez neutralnego punktowania braków", () => {
    const s = W.skladOceny({ rev_1y: 0.9, rev_cagr3: 0.7, ni_1y: null }, "wzrost");
    assert.strictEqual(s.ocena, null);
    assert.strictEqual(s.liczone, 2);
    assert.strictEqual(s.el.find((x) => x.pole === "rev_1y").pkt, 90);
    const rows = [{ t: "A", o: 5 }, { t: "B", o: 9 }, { t: "C", o: null }];
    assert.deepStrictEqual(W.miejsce(rows, "A", (r) => r.o), { miejsce: 2, z: 2 });
});

test("percentyl i ocenyZ jak w ocena.py", () => {
    const lst = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
    assert.strictEqual(W.percentyl(lst, 5, "rev_1y"), 0.45);
    assert.strictEqual(W.percentyl(lst, 5, "pe"), 0.55);
    assert.strictEqual(W.percentyl(lst, -1, "pe"), null);
    assert.strictEqual(W.percentyl(lst, -0.5, "de"), null); // ujemny D/E nie jest nagradzany
    assert.strictEqual(W.percentyl(lst, 5, "debt_assets"), 0.55); // niższy udział długu = lepiej
    assert.strictEqual(W.percentyl(lst, null, "debt_assets"), null); // brak danych nie dostaje punktacji
    assert.strictEqual(W.percentyl([1, 2], 1, "gm"), null);
    const niepelne = {
        rev_ps_cagr3: 0.8, eps_growth_consistency: 0.6,
        gross_profit_assets: 0.7, fcf_roic_5y: 0.6, gross_margin_5y: 0.7, gross_margin_trend5: 0.6, eps_positive: 1,
        fcf_margin_5y: 0.7, fcf_positive_rate5: 0.8, fcf_conversion_5y: 0.8,
        de: 0.7, debt_assets: 0.6, qr: 0.6, net_cash_mc: 0.6, ocf_dlug: 0.5, interest_coverage: 0.8,
        oper_margin_5y: 0.7, akcje_3l: 0.6,
        pe_norm_score: 0.5, peg_h: 0.6, fcf_yield: 0.7, dcf_pot: 0.8
    };
    const brakGrowth = W.ocenyZ(niepelne);
    assert.strictEqual(brakGrowth.wzrost, null); // oba główne CAGR są wymagane
    assert.strictEqual(brakGrowth.ogolna, null);

    const komplet = { ...niepelne, eps_norm_cagr3: 0.75, sales_ps_accel: 0.55 };
    const pelna = W.ocenyZ(komplet);
    const bezDanychGotowki = { ...komplet };
    ["fcf_margin_5y", "fcf_positive_rate5", "fcf_conversion_5y"].forEach((field) => delete bezDanychGotowki[field]);
    assert.notStrictEqual(W.ocenyZ(bezDanychGotowki).quality, pelna.quality);
    assert.ok(Math.abs(pelna.fundamental - (0.40 * pelna.sila + 0.30 * pelna.wzrost + 0.20 * pelna.wycena) / 0.90) < 0.00001);
    assert.strictEqual(pelna.ogolna, Math.round(pelna.fundamental * 10) / 10);
    const bezWyceny = W.ocenyZ({ ...komplet, pe_norm_score:null,peg_h:null,fcf_yield:null,dcf_pot:null });
    assert.strictEqual(bezWyceny.ogolna, null);
});

test("znacznik Jakość 7/7 i filtr", () => {
    const a = { t: "A", n: "A", st: { "Jakość (7 kryteriów)": [7, 7] } }, b = { t: "B", n: "B", st: { "Jakość (7 kryteriów)": [6, 7] } };
    assert.strictEqual(W.jakosc77(a), true);
    assert.strictEqual(W.jakosc77(b), false);
    assert.deepStrictEqual(W.filtruj([a, b], { jakosc: true }).map((r) => r.t), ["A"]);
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
    assert.ok(Math.abs(W.punkty(w.B, 7).punkty - 29 / 3) < 1e-9); assert.strictEqual(W.punkty(w.D), null);
    assert.strictEqual(W.punkty(w.A, 1000).wielkosc, 0.75); // rank przeliczany względem wielkości aktualnej listy
    assert.strictEqual(d.pozycje.find((x) => x.t === "A").czynniki.wielkosc, 0); // w dokup używamy 7 spółek z listy testowej
    d = W.dokup(p, w, { konto: 40000, kurs: 4, dzis: "2026-12-05" });                   // konto w PLN: cel 4000 zł, pierwszy zakup 800 zł = 2 akcje A po 100 USD
    assert.strictEqual(k(d).A, 800); assert.strictEqual(d.pozycje[0].akcjeKup, 2);
    assert.strictEqual(W.sredniKoszt(10, 8, 10, 12), 10);
});


test("fazy rozwoju spółki: okno 3 lat, tylko do przodu, schyłek przy trwałym spadku", () => {
    const f = W.fazyLat({ rev: [10, 20, 40, 70, 90, 100, 110, 120], zysk: [-5, -3, 2, 15, 25, 30, 33, 36], wyplaty: [0, 0, 0, 1, 10, 12, 14, 15] });
    assert.deepStrictEqual(f, [1, 2, 2, 3, 3, 3, 4, 4]);
    // spółka cykliczna (jak MU): rok ze stratą i dołek przychodów nie cofają fazy ani nie dają schyłku
    const c = W.fazyLat({ rev: [30, 23, 21, 28, 31, 15, 25, 37, 133], zysk: [15, 7, 3, 6, 10, -6, 1, 10, 99], wyplaty: [0.1, 2.7, 0.3, 1.3, 2.9, 0.9, 0.8, 0.5, 1.3] });
    assert.deepStrictEqual(c, [4, 4, 4, 4, 4, 4, 5, 5, 5]);   // cykliczna dojrzała: bez schyłku, z czasem stabilizacja
    // trwały spadek przychodów → schyłek
    const s = W.fazyLat({ rev: [100, 100, 100, 95, 90, 85, 80, 75], zysk: [10, 10, 10, 9, 8, 7, 6, 5], wyplaty: [5, 5, 5, 5, 5, 5, 5, 5] });
    assert.deepStrictEqual(s.slice(-2), [6, 6]);
    // schyłek trwa, dopóki przychody i zysk nie przebiją szczytów; potem faza od nowa z bieżących danych
    const o = W.fazyLat({ rev: [100, 110, 120, 100, 90, 85, 80, 115, 130, 150], zysk: [10, 12, 14, 5, 3, 2, 1, 13, 20, 25], wyplaty: [5, 5, 5, 0, 0, 0, 0, 0, 0, 0] });
    assert.deepStrictEqual(o, [4, 4, 4, 4, 4, 6, 6, 6, 4, 4]);

    // odmłodzenie (Damodaran): dojrzała spółka znów rośnie ≥ 20 % rocznie dwa lata z rzędu → z powrotem szybki wzrost
    const n = W.fazyLat({ rev: [100, 108, 116, 125, 135, 180, 250, 350], zysk: [20, 22, 24, 26, 28, 50, 90, 150], wyplaty: [] });
    assert.deepStrictEqual(n, [4, 4, 4, 4, 4, 4, 4, 3]);
    // wydzielenie spółki (przychody −50 % w rok, marża bez zmian) to nie schyłek
    const w = W.fazyLat({ rev: [80, 82, 84, 86, 88, 40, 42, 44], zysk: [16, 16.4, 16.8, 17.2, 17.6, 8, 8.4, 8.8], wyplaty: [8, 8, 8, 8, 8, 4, 4, 4] });
    assert.ok(!w.includes(6), JSON.stringify(w));
});

test("PEG Lyncha: wzrost najwyżej 25 %", () => {
    assert.strictEqual(W.peg25(20, 0.66), 20 / 25);
    assert.strictEqual(W.peg25(20, 0.20), 1);
    assert.strictEqual(W.peg25(20, -0.1), null);
});


test("prognoza wg typu: ostrożnie — najniższy wzrost × 0,8, przycięty do typu, P/E nie rośnie", () => {
    const p = W.prognozaTypu({ typ: "Stabilnie rosnąca", eps_baza: 5, pe: 30, cena: 150, pe_med5: 25, rev_cagr3: 0.2, rev_cagr5: 0.15, eps_next5: 0.1 });
    assert.ok(Math.abs(p.g - 0.08) < 1e-9);                   // 0,8 × 10 % (najniższy), w zakresie 3–12 %
    assert.strictEqual(p.peEnd, 25);                          // mediana 5 lat < dzisiejsze 30
    const b = p.war.bazowy.ceny;
    assert.ok(Math.abs(b[5] - 5 * Math.pow(1.08, 5) * 25) < 1e-9);
    assert.ok(p.war.ostrozny.cagr < p.war.bazowy.cagr && p.war.bazowy.cagr <= p.war.lepszy.cagr);
    assert.ok(p.war.lepszy.g <= 0.12);
    assert.ok(W.prognozaTypu({ typ: "Szybko rosnąca", eps_baza: -1, pe: 20, cena: 10, rev_cagr3: 0.3 }).brak);
    const sz = W.prognozaTypu({ typ: "Szybko rosnąca", eps_baza: 1, pe: 50, cena: 50, pe_med5: 60, rev_cagr3: 0.6, eps_next5: 0.5 });
    assert.strictEqual(sz.g, 0.2);                            // bazowy najwyżej 80 % z 25 % (Lynch: ponad 25 % rzadko trwa)
    assert.strictEqual(sz.war.lepszy.g, 0.25);
});

test("prognoza dla cyklicznej na szczycie: trzy drogi cyklu (średni / połowa / dzisiejszy zysk)", () => {
    const p = W.prognozaTypu({ typ: "Cykliczna", eps_baza: 17, eps_teraz: 74, pe: 7.5, cena: 555, pe_med5: 20, rev_cagr3: 0.5, rev_cagr5: 0.2 });
    assert.ok(p.cykl);
    assert.strictEqual(p.war.ostrozny.eps, 17); assert.strictEqual(p.war.bazowy.eps, 45.5); assert.strictEqual(p.war.lepszy.eps, 74);
    assert.ok(p.war.ostrozny.cagr < 0 && p.war.lepszy.cagr > 0);     // powrót do średniej = spadek, utrzymany zysk = wzrost
    assert.ok(Math.abs(p.war.lepszy.pe - 555 / 74) < 1e-9);         // P/E nie rośnie
});

test("prognozaTypu: cykliczna i szybko rosnąca — wariant lepszy od dzisiejszego zysku z wzrostem szybko rosnącej (≤ 20 %)", () => {
    const d = { typ: "Cykliczna", eps_baza: 4, eps_teraz: 10, pe: 10, cena: 100, pe_med5: 15, rev_cagr3: 0.4, rev_cagr5: 0.3, eps_next5: 0.35 };
    const a = W.prognozaTypu(d), b = W.prognozaTypu({ ...d, szybka: true });
    assert.ok(!a.szybka && b.szybka);
    assert.strictEqual(b.war.lepszy.g, 0.2);
    assert.strictEqual(b.war.lepszy.eps, 10);
    assert.ok(b.war.lepszy.cagr > a.war.lepszy.cagr);
    assert.strictEqual(b.war.ostrozny.cagr, a.war.ostrozny.cagr);
    assert.ok(b.war.lepszy.pe <= 10);
});

test("zwrotAkcjonariusza: wzrost × zmiana P/E × skup + dywidenda; cena z prognozy zgadza się z rozkładem", () => {
    const pr = W.prognozaTypu({ typ: "Stabilnie rosnąca", eps_baza: 5, pe: 25, cena: 125, pe_med5: 20, rev_cagr3: 0.1, rev_cagr5: 0.1, eps_next5: 0.1 });
    const z = W.zwrotAkcjonariusza(pr, { cena: 125, akcje_3l: -0.06, div: 0.02 });
    const b = z.war.bazowy, w = pr.war.bazowy;
    assert.ok(Math.abs((1 + b.zysk) * (1 + b.pe) - 1 - w.cagr) < 1e-9);
    assert.ok(b.skup > 0.019 && b.skup < 0.021);
    assert.ok(Math.abs(b.razem - ((1 + w.cagr) * (1 + b.skup) - 1 + 0.02)) < 1e-9);
    assert.strictEqual(W.zwrotAkcjonariusza(pr, { cena: 125, akcje_3l: 0.5, div: 0 }).skup, -0.05);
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

