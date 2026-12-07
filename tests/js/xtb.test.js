"use strict";
const test = require("node:test");
const assert = require("node:assert");
const zlib = require("node:zlib");
const { Buffer } = require("node:buffer");
const X = require("../../docs/js/xtb.js");

// minimalny zip (deflate) z plikami XML — jak xlsx z XTB
function zip(pliki) {
    const lok = [], kat = [];
    let off = 0;
    for (const [nazwa, tekst] of Object.entries(pliki)) {
        const n = Buffer.from(nazwa), dane = zlib.deflateRawSync(Buffer.from(tekst)), h = Buffer.alloc(30);
        h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(8, 8); h.writeUInt32LE(dane.length, 18); h.writeUInt32LE(Buffer.byteLength(tekst), 22); h.writeUInt16LE(n.length, 26);
        const c = Buffer.alloc(46);
        c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(8, 10); c.writeUInt32LE(dane.length, 20); c.writeUInt32LE(Buffer.byteLength(tekst), 24); c.writeUInt16LE(n.length, 28); c.writeUInt32LE(off, 42);
        lok.push(h, n, dane); kat.push(c, n); off += 30 + n.length + dane.length;
    }
    const k = Buffer.concat(kat), e = Buffer.alloc(22);
    e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(kat.length / 2, 8); e.writeUInt16LE(kat.length / 2, 10); e.writeUInt32LE(k.length, 12); e.writeUInt32LE(off, 16);
    return Buffer.concat([...lok, k, e]);
}
const kom = (ref, x) => typeof x === "number" ? `<c r="${ref}"><v>${x}</v></c>` : `<c r="${ref}" t="inlineStr"><is><t>${x}</t></is></c>`;
const wiersz = (i, w) => `<row r="${i}">${w.map((x, j) => x == null ? "" : kom(String.fromCharCode(65 + j) + i, x)).join("")}</row>`;
function xlsx(wiersze) {
    const ss = '<sst><si><t>Ticker</t></si><si><r><t>Vol</t></r><r><t>ume</t></r></si></sst>';
    const arkusz = `<worksheet><sheetData>${wiersze.map((w, i) => wiersz(i + 1, w)).join("").replace('t="inlineStr"><is><t>Ticker</t></is>', 't="s"><v>0</v>').replace('t="inlineStr"><is><t>Volume</t></is>', 't="s"><v>1</v>')}</sheetData></worksheet>`;
    return zip({
        "xl/workbook.xml": '<workbook><sheets><sheet name="Cash Operations" sheetId="1" r:id="rId1"/><sheet name="Open Positions" sheetId="2" r:id="rId2"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Target="worksheets/sheet2.xml"/></Relationships>',
        "xl/sharedStrings.xml": ss,
        "xl/worksheets/sheet1.xml": "<worksheet><sheetData>" + wiersz(1, ["Type", "Ticker"]) + "</sheetData></worksheet>",
        "xl/worksheets/sheet2.xml": arkusz,
    });
}
const NAGL = ["Product", "Instrument/Position", "Ticker", "Category", "Type", "Volume", "Value", "Current price", "Open price"];

test("mapuj: sufiksy XTB → rynek i ticker", () => {
    assert.deepStrictEqual(X.mapuj("NVDA.US"), { t: "NVDA", market: "USA", gielda: "US" });
    assert.deepStrictEqual(X.mapuj("pko.pl"), { t: "PKO", market: "GPW", gielda: "PL" });
    assert.strictEqual(X.mapuj("BRK.B.US").t, "BRK-B");
    assert.strictEqual(X.mapuj("CSPX.UK").market, null);
});

test("wczytaj: arkusz Open Positions, pozycje BUY sumowane, średnia ważona", async () => {
    const buf = xlsx([
        ["Account number", "1"], ["Open Positions"], [],
        NAGL,
        ["IKE", "Nvidia", "NVDA.US", "STOCK", "", 3, 600, null, 120],
        ["IKE", "111", "NVDA.US", null, "BUY", 1, 200, 200, 100],
        ["IKE", "112", "NVDA.US", null, "BUY", 2, 400, 200, 130],
        ["IKE", "Allegro &amp; co", "ALE.PL", "STOCK", "", 10, 500, null, 50],
        ["IKE", "113", "ALE.PL", null, "BUY", 10, 500, 50, 50],
        ["IKE", "Core S&amp;P 500", "CSPX.UK", "ETF", "", 1.5, 1200, null, 800],
        ["IKE", "114", "CSPX.UK", null, "BUY", 1.5, 1200, 800, 800],
        ["IKE", "115", "XYZ.US", null, "SELL", 1, 10, 10, 10],
    ]);
    const p = await X.wczytaj(buf);
    assert.deepStrictEqual(p.map((x) => x.symbol), ["ALE.PL", "CSPX.UK", "NVDA.US"]);
    const n = p.find((x) => x.t === "NVDA");
    assert.strictEqual(n.shares, 3);
    assert.strictEqual(n.cost, 120);
    assert.strictEqual(n.nazwa, "Nvidia");
    assert.strictEqual(p[0].nazwa, "Allegro & co");
    assert.strictEqual(p[1].kat, "ETF");
});

test("wczytaj: same wiersze zbiorcze też działają, zły plik = czytelny błąd", async () => {
    const p = await X.wczytaj(xlsx([NAGL, ["IKE", "PKO", "PKO.PL", "STOCK", "", 4, 240, null, "55,5"]]));
    assert.deepStrictEqual([p[0].t, p[0].market, p[0].shares, p[0].cost], ["PKO", "GPW", 4, 55.5]);
    await assert.rejects(X.wczytaj(Buffer.from("nie zip")), /xlsx/);
    await assert.rejects(X.wczytaj(xlsx([["a", "b"]])), /Open Positions/);
});

test("plan i zastosuj: nowe, zmiany, bez zmian, pominięte, brak w raporcie", () => {
    const pf = [
        { t: "NVDA", market: "USA", shares: 1, cost: 100, thesis: "AI", added: "2026-01-01" },
        { t: "ALE", market: "GPW", shares: 10, cost: 50, thesis: "", added: "2026-02-01" },
        { t: "KO", market: "USA", shares: 5, cost: 60, thesis: "napoje", added: "2025-01-01" },
    ];
    const imp = [
        { t: "NVDA", market: "USA", symbol: "NVDA.US", shares: 3, cost: 120 },
        { t: "ALE", market: "GPW", symbol: "ALE.PL", shares: 10, cost: 50 },
        { t: "PKO", market: "GPW", symbol: "PKO.PL", shares: 4, cost: 55 },
        { t: "CSPX.UK", market: null, symbol: "CSPX.UK", shares: 1, cost: 800 },
    ];
    const pl = X.plan(pf, imp);
    assert.deepStrictEqual([pl.nowe.length, pl.zmiany.length, pl.bez.length, pl.pominiete.length, pl.brak.map((p) => p.t)], [1, 1, 1, 1, ["KO"]]);
    const bez = X.zastosuj(pf, pl, false, "2026-12-07");
    assert.strictEqual(bez.length, 4);
    assert.deepStrictEqual(bez[0], { t: "NVDA", market: "USA", shares: 3, cost: 120, thesis: "AI", added: "2026-01-01" });
    assert.deepStrictEqual(bez[3], { t: "PKO", market: "GPW", shares: 4, cost: 55, thesis: "", added: "2026-12-07" });
    assert.deepStrictEqual(X.zastosuj(pf, pl, true, "2026-12-07").map((p) => p.t), ["NVDA", "ALE", "PKO"]);
    assert.strictEqual(pf[0].shares, 1);   // wejście nie zmienione
});
