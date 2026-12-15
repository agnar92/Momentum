const test = require("node:test");
const assert = require("node:assert");
const ICHI = require("../../docs/js/ichimoku.js");
const M = require("../../docs/js/metoda.js");

// świece z listy zamknięć: maksimum / minimum ±1 %, otwarcie = poprzednie zamknięcie
const swieczki = (ceny, od = "2020-01-06") => ceny.map((c, i) => {
    const o = i ? ceny[i - 1] : c;
    return { x: ICHI.dataPo(od, i, "t"), o, h: Math.max(o, c) * 1.01, l: Math.min(o, c) * 0.99, c };
});
// liniowa droga między punktami [[okres, cena], …]
const droga = (pkt) => {
    const out = [];
    for (let j = 1; j < pkt.length; j++) {
        const [i0, c0] = pkt[j - 1], [i1, c1] = pkt[j];
        for (let i = i0; i < i1; i++) out.push(c0 + (c1 - c0) * (i - i0) / (i1 - i0));
    }
    out.push(pkt[pkt.length - 1][1]);
    return out;
};

test("zasięgi Hosody: V, N, E, NT w górę i w dół (te same wzory)", () => {
    const A = { i: 0, cena: 100, typ: "L" }, B = { i: 10, cena: 150, typ: "H" }, C = { i: 20, cena: 120, typ: "L" };
    const z = ICHI.zasiegi(A, B, C, []);
    const v = Object.fromEntries(z.lista.map((q) => [q.k, q.v]));
    assert.deepStrictEqual(v, { V: 180, N: 170, E: 200, NT: 140 });
    assert.strictEqual(z.gora, true);
    assert.deepStrictEqual(z.lista.map((q) => q.k), ["NT", "N", "V", "E"]);     // od najbliższego
    const d = ICHI.zasiegi({ cena: 100, typ: "H", i: 0 }, { cena: 60, typ: "L", i: 5 }, { cena: 80, typ: "H", i: 9 }, []);
    const w = Object.fromEntries(d.lista.map((q) => [q.k, q.v]));
    assert.deepStrictEqual(w, { V: 40, N: 40, E: 20, NT: 60 });
    assert.strictEqual(d.gora, false);
    // zasięg ≤ 0 nie istnieje
    const e = ICHI.zasiegi({ cena: 100, typ: "H", i: 0 }, { cena: 30, typ: "L", i: 5 }, { cena: 50, typ: "H", i: 9 }, []);
    assert.strictEqual(e.lista.find((q) => q.k === "E").v, null);
});

test("zasięg osiągnięty: pierwsza świeca po C, której maksimum go dotknęło", () => {
    const sw = swieczki(droga([[0, 100], [10, 150], [20, 120], [40, 175]]));
    const z = ICHI.zasiegi({ i: 0, cena: 100, typ: "L" }, { i: 10, cena: 150, typ: "H" }, { i: 20, cena: 120, typ: "L" }, sw);
    const N = z.lista.find((q) => q.k === "N"), E = z.lista.find((q) => q.k === "E");
    assert.ok(N.osiag && N.osiag.i > 20 && sw[N.osiag.i].h >= 170 && sw[N.osiag.i - 1].h < 170);
    assert.strictEqual(E.osiag, null);
});

test("zygzak: punkty zwrotne na maksimach i minimach, ostatni ruch niepotwierdzony", () => {
    const sw = swieczki(droga([[0, 100], [20, 200], [35, 150], [60, 260], [70, 230]]));
    const pv = ICHI.piwoty(sw, 0.1);
    assert.deepStrictEqual(pv.lista.map((q) => [q.typ, q.i]), [["L", 0], ["H", 20], ["L", 35], ["H", 60]]);
    assert.ok(Math.abs(pv.lista[1].cena - 202) < 1e-9);         // maksimum świecy, nie zamknięcie
    assert.strictEqual(pv.biezacy.typ, "L");
    assert.strictEqual(pv.biezacy.i, 70);
    // ruch mniejszy niż próg nie tworzy punktu
    assert.strictEqual(ICHI.piwoty(swieczki(droga([[0, 100], [10, 104], [20, 100]])), 0.1).lista.length, 0);
});

test("typ fali: N (płytsza korekta), V (pełny powrót), P (zbieżna), Y (rozbieżna)", () => {
    const pk = (l) => ({ lista: l.map(([typ, cena], i) => ({ typ, cena, i: i * 10, x: "2020-01-01" })), biezacy: null });
    assert.strictEqual(ICHI.fala(pk([["L", 100], ["H", 150], ["L", 120]])).typ, "N");
    assert.strictEqual(ICHI.fala(pk([["L", 100], ["H", 150], ["L", 95]])).typ, "V");
    assert.strictEqual(ICHI.fala(pk([["H", 160], ["L", 100], ["H", 150], ["L", 110]])).typ, "P");
    assert.strictEqual(ICHI.fala(pk([["H", 140], ["L", 100], ["H", 150], ["L", 90]])).typ, "Y");
    assert.strictEqual(ICHI.fala(pk([["L", 100], ["H", 150]])).typ, "I");
});

test("czas: długości ruchów z liczbami Kihon i okna w przyszłości łączone w klastry", () => {
    const pv = { lista: [{ i: 0, typ: "L", x: "2020-01-06", cena: 1 }, { i: 26, typ: "H", x: "2020-07-06", cena: 2 }, { i: 35, typ: "L", x: "2020-09-07", cena: 1.5 }], biezacy: { i: 52, typ: "H", x: "2021-01-04", cena: 2.2 } };
    const sw = Array.from({ length: 55 }, (_, i) => ({ x: ICHI.dataPo("2020-01-06", i, "t") }));
    const cz = ICHI.czas(pv, sw.length, sw.map((s) => s.x), "t");
    assert.deepStrictEqual(cz.odcinki.map((o) => [o.dl, o.kihon]), [[26, 26], [9, 9], [17, 17]]);
    assert.ok(cz.okna.length > 0 && cz.okna.every((w) => w.i > 54 && w.i <= 54 + ICHI.HORYZONT));
    // 35 + 26 (Kihon), 52 + 9 (Kihon) i 52 + 9 (powtórzenie ruchu B→C) = 61 → jedno okno z kilkoma źródłami
    const w61 = cz.okna.find((w) => w.od <= 61 && w.do >= 61);
    assert.ok(w61 && w61.sila >= 3, JSON.stringify(w61));
    assert.strictEqual(w61.x, ICHI.dataPo("2020-01-06", w61.i, "t"));
    assert.ok(cz.odDzis.find((o) => o.p.i === 26).kihon === null);             // 54 − 26 = 28 — nie liczba Kihon
});

test("linie: Tenkan / Kijun / Senkou przesunięte o 26, Chikou 26 wstecz; zgodne z M.ichimoku na samych zamknięciach", () => {
    const c = Array.from({ length: 120 }, (_, i) => 100 + 20 * Math.sin(i / 9) + i * 0.4);
    const d = c.map((_, i) => ICHI.dataPo("2020-01-06", i, "t"));
    const sw = c.map((z, i) => ({ x: d[i], o: z, h: z, l: z, c: z }));
    const L = ICHI.linie(sw, "t"), m = M.ichimoku(d, c, "t");
    assert.strictEqual(L.x.length, 120 + 26);
    for (let i = 0; i < L.x.length; i++) {
        ["tenkan", "kijun", "a", "b", "chikou"].forEach((k) => {
            const p = L[k][i], q = m[k][i];
            assert.ok(p === q || Math.abs(p - q) < 1e-9, `${k}[${i}] ${p} vs ${q}`);
        });
    }
});

test("analiza: trend wzrostowy na rosnącym kursie, za mało świec = null, przybliżenie z zamknięć oznaczone", () => {
    const sw = swieczki(Array.from({ length: 150 }, (_, i) => 50 * Math.pow(1.01, i) * (1 + 0.04 * Math.sin(i / 4))));
    const a = ICHI.analiza(sw, "t");
    assert.strictEqual(a.odczyt.chmura, "nad");
    assert.strictEqual(a.odczyt.trend, "wzrostowy");
    assert.ok(a.odczyt.plus >= 4);
    assert.strictEqual(ICHI.analiza(sw.slice(0, 70), "t"), null);
    const z = ICHI.zZamkniec(sw.map((s) => s.x), sw.map((s) => s.c));
    assert.ok(ICHI.analiza(z, "t").przybl);
    const mies = ICHI.miesieczne(z);
    assert.ok(mies.length >= 34 && mies.length <= 36 && mies[0].x.endsWith("-01"));
});

test("dekoduj: plik OHLC (dni od d0) → świece z datami", () => {
    const s = ICHI.dekoduj({ d0: "2018-01-01", d: [0, 7, 14], o: [1, 2, 3], h: [2, 3, 4], l: [0.5, 1.5, 2.5], c: [1.5, 2.5, 3.5] });
    assert.deepStrictEqual(s.map((b) => b.x), ["2018-01-01", "2018-01-08", "2018-01-15"]);
    assert.strictEqual(s[2].h, 4);
    assert.strictEqual(ICHI.dataPo("2026-11-01", 2, "m"), "2027-01-01");
});

test("zasięgi: przy fali V poziom po złej stronie C nie dotyczy", () => {
    const A = { i: 0, typ: "H", cena: 100 }, B = { i: 5, typ: "L", cena: 80 }, C = { i: 10, typ: "H", cena: 120 };
    const z = ICHI.zasiegi(A, B, C, []), m = Object.fromEntries(z.lista.map((x) => [x.k, x]));
    assert.strictEqual(z.gora, false);
    assert.ok(m.NT.nd && m.NT.v === null);          // C + (C − A) = 140 > C — w górę, a ruch idzie w dół
    assert.strictEqual(m.N.v, 100);                  // C + (B − A) = 100 < C
    assert.strictEqual(m.V.v, 40);                   // B + (B − C)
});

test("skoki (niezaktualizowany split) i próg zygzaka w granicach", () => {
    const sw = [1, 1.1, 1.05, 23.5, 24].map((c, i) => ({ x: ICHI.dataPo("2026-01-05", i, "t"), o: c, h: c, l: c, c }));
    assert.deepStrictEqual(ICHI.skoki(sw).map((k) => k.i), [3]);
    const spokojne = Array.from({ length: 30 }, () => ({ x: "", o: 100, h: 101, l: 99, c: 100 }));
    assert.strictEqual(ICHI.prog(spokojne, "t"), 0.08);                 // 3 × 2% = 6% → dolna granica 8%
    const zmienne = spokojne.map((b) => ({ ...b, h: 130, l: 80 }));
    assert.strictEqual(ICHI.prog(zmienne, "t"), 0.30);
    assert.strictEqual(ICHI.prog(zmienne, "m"), 0.50);
});

test("plan: cel tygodniowy, wejście i stop z dziennego, RR", () => {
    const at = { zasiegi: { gora: true, lista: [{ k: "NT", v: 105, osiag: { i: 1 } }, { k: "V", v: 150, osiag: null }, { k: "E", v: 200, osiag: null }] } };
    const ad = {
        sw: [{ x: "2026-12-14", h: 111, l: 109, c: 110 }, { x: "2026-12-15", h: 120, l: 118, c: 120 }],
        pv: { lista: [{ typ: "L", cena: 100, x: "2026-11-20" }, { typ: "H", cena: 125, x: "2026-12-01" }, { typ: "L", cena: 117, x: "2026-12-08" }] },
        L: { kijun: [112, 115] }, odczyt: { plus: 5, minus: 0, chmura: "nad", trend: "wzrostowy" },
    };
    const p = ICHI.plan(at, ad);
    assert.strictEqual(p.wejscie, 120);
    assert.strictEqual(p.cel.k, "V");                       // NT osiągnięty, V = najbliższy nad kursem
    // ATR(14) z jednej świecy: max(120, 110) − min(118, 110) = 10 → bufor 0,5 × 10 = 5
    assert.strictEqual(p.atr, 10);
    assert.ok(Math.abs(p.kijun.v - 110) < 1e-9 && p.kijun.poziom === 115);
    assert.ok(Math.abs(p.kijun.rr - 30 / 10) < 1e-9);       // (150 − 120) ÷ (120 − 110)
    assert.ok(Math.abs(p.dolek.rr - 30 / 8) < 1e-9);        // ostatni dzienny dołek 117 − 5
    assert.strictEqual(p.dolek.x, "2026-12-08");
    assert.strictEqual(ICHI.plan({ zasiegi: { gora: false, lista: [] } }, ad), null);
    // kurs zamrożony (przejęcie): ATR < 0,5 % ceny → bez stopów
    const zam = ICHI.plan(at, { ...ad, sw: [{ x: "2026-12-14", h: 120.1, l: 119.9, c: 120 }, { x: "2026-12-15", h: 120.1, l: 119.9, c: 120 }] });
    assert.strictEqual(zam.zamrozony, true);
    assert.strictEqual(zam.kijun, null);
    assert.strictEqual(ICHI.dataPo("2026-12-11", 1, "d"), "2026-12-14");   // piątek + 1 sesja = poniedziałek
});

test("hosoda: checklista wszystkich zasad, idealny tylko gdy wszystkie spełnione", () => {
    const sw = [];
    // A dołek 100 → B szczyt 200 → C dołek 160 (płytka korekta, fala N) → wybicie nad B
    const pkt = [[0, 100], [40, 200], [60, 160], [90, 230]];
    for (let k = 0; k < pkt.length - 1; k++) {
        const [i0, v0] = pkt[k], [i1, v1] = pkt[k + 1];
        for (let i = i0; i < i1; i++) { const c = v0 + (v1 - v0) * (i - i0) / (i1 - i0); sw.push({ x: ICHI.dataPo("2020-01-03", i, "t"), o: c, h: c * 1.01, l: c * 0.99, c }); }
    }
    const at = ICHI.analiza(sw, "t"), h = ICHI.hosoda(at, null, null);
    assert.equal(h.max, h.grupy.reduce((s, g) => s + g.lista.length, 0));
    assert.equal(h.n + h.braki.length, h.max);
    assert.ok(h.braki.includes("mies") && h.braki.includes("dzien"));   // brak miesięcznego i dziennego = nie idealny
    assert.equal(h.idealny, false);
    assert.equal(ICHI.hosoda(null), null);
    assert.ok(h.braki.every((k) => ICHI.HOSODA_KROTKO[k]));
});

test("hosoda tryb inwestorski: 15 zasad (bez etykiety miesięcznej) i punkty wejścia tygodniowe", () => {
    const sw = [];
    const pkt = [[0, 100], [40, 200], [60, 160], [90, 230]];
    for (let k = 0; k < pkt.length - 1; k++) {
        const [i0, v0] = pkt[k], [i1, v1] = pkt[k + 1];
        for (let i = i0; i < i1; i++) { const c = v0 + (v1 - v0) * (i - i0) / (i1 - i0); sw.push({ x: ICHI.dataPo("2020-01-03", i, "t"), o: c, h: c * 1.01, l: c * 0.99, c }); }
    }
    const a = ICHI.analiza(sw, "t");
    const h = ICHI.hosoda(a, a, null, true), h0 = ICHI.hosoda(a, a, a, false);
    assert.equal(h.max, h0.max - 1);
    assert.ok(!h.grupy.flatMap((g) => g.lista).some((q) => q.k === "mies"));
    const w = ICHI.wejscia(a);
    assert.ok(Array.isArray(w.lista) && typeof w.powod === "string");
    w.lista.forEach((q) => assert.ok(q.typ === "tk" || q.typ === "kijun"));
    assert.equal(ICHI.wejscia(null), null);
});
