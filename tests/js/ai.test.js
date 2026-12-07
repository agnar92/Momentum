"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const AI = require("../../docs/js/ai.js");

const JSON_AI = {
    oceny: { rynek: { ocena: "tak", uzasadnienie: "e-commerce rośnie", pewnosc: "wysoka" }, monopol: { ocena: "częściowo" }, fosa: "nie", zarzad: { ocena: "nie wiem" } },
    ryzyka: { konkurent: { ocena: "trwałe", uzasadnienie: "Temu" }, waluty: { ocena: "nie dotyczy" } },
    segmenty: [{ nazwa: "Polska", udzial_proc: 80 }, { nazwa: "zła", udzial_proc: "x" }],
    swot: { mocne: ["marka"], slabe: [], szanse: ["CEE"], zagrozenia: ["Temu"] },
    kpi: ["GMV", ""],
    prognozy_zarzadu: [{ data: "2025-03", obietnica: "GMV +10%", czy_dowiezione: "tak" }, { data: "2026-03", obietnica: "EBITDA", czy_dowiezione: "w toku" }],
    wzrost_3_5_lat: { ocena: "tak", przychody_proc_rocznie: 12, uzasadnienie: "…" },
};
const tekst = "Analiza…\n```json\n" + JSON.stringify(JSON_AI, null, 2) + "\n```\nKoniec";

test("znajdzJSON: blok ```json na końcu odpowiedzi i surowy obiekt", () => {
    assert.deepStrictEqual(AI.znajdzJSON(tekst).dane.kpi, ["GMV", ""]);
    assert.ok(AI.znajdzJSON("tekst " + JSON.stringify(JSON_AI) + " dalej"));
    assert.strictEqual(AI.znajdzJSON("bez bloku {a: 1}"), null);
});

test("normalizuj: oceny, ryzyka, segmenty, obietnice", () => {
    const n = AI.normalizuj(JSON_AI);
    assert.strictEqual(n.oceny.rynek.ocena, "tak");
    assert.strictEqual(n.oceny.monopol.ocena, "czesciowo");
    assert.strictEqual(n.oceny.fosa.ocena, "nie");
    assert.strictEqual(n.oceny.zarzad.ocena, "nie_wiem");
    assert.strictEqual(n.ryzyka.konkurent.ocena, "trwale");
    assert.strictEqual(n.ryzyka.waluty.ocena, "nie");
    assert.deepStrictEqual(n.segmenty, [{ nazwa: "Polska", udzial: 80 }]);
    assert.deepStrictEqual(n.obietnice.map((p) => p.wynik), ["tak", "w_toku"]);
    assert.deepStrictEqual(n.kpi, ["GMV"]);
    assert.strictEqual(n.wzrost.przychody, 12);
});

test("punkty: tak 1, częściowo ½, reszta 0, max 8", () => {
    assert.deepStrictEqual(AI.punkty(AI.normalizuj(JSON_AI)), { suma: 1.5, max: 8, ocenione: 4 });
});

test("stan: brak, aktualna i wygasła po nowym kwartale", () => {
    assert.strictEqual(AI.stan(undefined, "2026-09-30").s, "brak");
    assert.strictEqual(AI.stan({ ai: " " }, "2026-09-30").s, "brak");
    const wpis = { ai: tekst, ai_data: "2026-12-07", ai_kw: "2026-09-30" };
    assert.strictEqual(AI.stan(wpis, "2026-09-30").s, "ok");
    assert.strictEqual(AI.stan(wpis, "2026-09-30").pk.suma, 1.5);
    assert.strictEqual(AI.stan(wpis, "2026-12-31").s, "stara");
    // starszy zapis bez ai_kw — granicą jest data zapisu
    assert.strictEqual(AI.stan({ ai: "x", ai_data: "2026-12-07" }, "2026-09-30").s, "ok");
    assert.strictEqual(AI.stan({ ai: "x", ai_data: "2026-12-07" }, "2026-12-31").s, "stara");
});
