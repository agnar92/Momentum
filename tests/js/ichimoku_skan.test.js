const test = require("node:test");
const assert = require("node:assert");
const ICHI = require("../../docs/js/ichimoku.js");
const { skan, POCZATEK_MAKS } = require("../../skrypty/ichimoku_skan.js");

// plik w formacie momentum/ohlc.py ({w: {d0, d, o, h, l, c}}) z listy zamknięć
const plik = (ceny) => {
    const sw = ceny.map((c, i) => { const o = i ? ceny[i - 1] : c; return { o, h: Math.max(o, c) * 1.01, l: Math.min(o, c) * 0.99, c }; });
    return { w: { d0: "2020-01-06", d: sw.map((_, i) => i * 7), o: sw.map((s) => s.o), h: sw.map((s) => s.h), l: sw.map((s) => s.l), c: sw.map((s) => s.c) } };
};
const droga = (pkt) => {
    const out = [];
    for (let j = 1; j < pkt.length; j++) {
        const [i0, c0] = pkt[j - 1], [i1, c1] = pkt[j];
        for (let i = i0; i < i1; i++) out.push(c0 + (c1 - c0) * (i - i0) / (i1 - i0));
    }
    out.push(pkt[pkt.length - 1][1]);
    return out;
};

test("skan Ichimoku: świeży ruch w górę po korekcie = 5/5, początek ruchu, zasięg przed kursem", () => {
    const s = skan(plik(droga([[0, 100], [90, 200], [100, 180], [110, 210]]))).k;
    assert.ok(s, "5/5 sygnałów");
    assert.strictEqual(s.wGore, true);
    assert.ok(s.odC <= POCZATEK_MAKS);
    assert.strictEqual(s.poczatek, true);
    assert.strictEqual(s.pole, true);
    assert.ok(s.cel && s.cel.v > s.c && s.cel.do > 0);
    assert.deepStrictEqual(s.osiag, []);
    assert.ok(s.okno && s.okno.za > 0);
});

test("skan Ichimoku: trend spadkowy nie przechodzi, za krótka historia też", () => {
    assert.strictEqual(skan(plik(droga([[0, 200], [120, 100]]))).k, null);
    assert.strictEqual(skan(plik(droga([[0, 100], [40, 150]]))).k, null);
    assert.strictEqual(ICHI.analiza([], "t"), null);
});

test("skan Ichimoku: potwierdzenie zamknięciem nad B, a potem nad NT (i B)", () => {
    // płytka korekta: NT = C + (C − A) leży nad B — po przebiciu B, przed NT
    const b = skan(plik(droga([[0, 100], [90, 200], [100, 180], [110, 210]]))).k;
    assert.ok(b && b.pB && b.B < b.c, "B przebite na zamknięciu");
    assert.strictEqual(b.ntPodB, false);
    assert.strictEqual(b.pNT, null);
    assert.strictEqual(b.poB, true);
    assert.strictEqual(b.poNT, false);
    // dalszy wzrost ponad NT, przed N: oba potwierdzenia, następny zasięg nad kursem
    const nt = skan(plik(droga([[0, 100], [90, 200], [100, 180], [115, 265]]))).k;
    assert.ok(nt, "5/5 sygnałów");
    assert.ok(nt.pNT && nt.NT < nt.c && nt.pNT.tyg <= nt.pB.tyg);
    assert.strictEqual(nt.poNT, true);
    assert.ok(nt.cel && nt.cel.v > nt.c && nt.cel.k !== "NT");
});

test("skaner: tryb inwestorski (miesiąc → tydzień) zwraca wiersz z hosoda i wejściem, bez dziennego", () => {
    const r = skan(plik(droga([[0, 100], [90, 200], [100, 180], [110, 210]])));
    assert.ok("i" in r && "k" in r);
    if (r.i) { assert.ok(r.i.hosoda && r.i.hosoda.max === 15); assert.ok(!r.i.mies); }
});
