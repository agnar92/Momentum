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

test("punkty: tak 1, częściowo ½, reszta 0, max 10 (wszystkie pytania kroku 5)", () => {
    assert.deepStrictEqual(AI.punkty(AI.normalizuj(JSON_AI)), { suma: 1.5, max: 10, ocenione: 4, ai: 1.5, czeka: 0 });
});

test("prompt: sam JSON, wszystkie pytania kroku 5 i ryzyka", () => {
    const p = AI.prompt("Test SA (TST, GPW).");
    assert.match(p, /WYŁĄCZNIE jednym poprawnym obiektem JSON/);
    for (const [k] of AI.PYT_AI.concat(AI.RYZ_AI)) assert.ok(p.includes(`"${k}"`), k);
    assert.ok(p.includes("prognoza_zysku") && p.includes("prognozy_zarzadu"));
});

test("zastosuj: samo przyjmuje się tylko pewne „nie”, każde „tak” czeka, decyzji użytkownika nie rusza", () => {
    const n = AI.normalizuj({
        oceny: {
            rynek: { ocena: "tak", pewnosc: "wysoka" }, fosa: { ocena: "nie", pewnosc: "Wysoka" }, pole: { ocena: "częściowo", pewnosc: "wysoka" },
            zarzad: { ocena: "tak", pewnosc: "średnia" }, model: { ocena: "tak", pewnosc: "wysoka" }, monopol: { ocena: "nie", pewnosc: "wysoka" },
        },
        ryzyka: { waluty: { ocena: "nie dotyczy", pewnosc: "wysoka" }, konkurent: { ocena: "trwałe", pewnosc: "niska" } },
    });
    const my = { t: { monopol: true, pole: true }, d: { monopol: "ja", pole: "auto" }, r: {}, rd: {} };
    const z = AI.zastosuj(n, my);
    assert.deepStrictEqual(z.d, { fosa: "auto", monopol: "ja" });   // rynek: pewne „tak” czeka na ✓; pole: częściowo → wraca do decyzji; model zawsze ręcznie
    assert.strictEqual(z.t.rynek, undefined);
    assert.strictEqual(z.t.fosa, false);
    assert.strictEqual(z.t.monopol, true);                                          // AI mówi „nie”, ale zdecydował użytkownik
    assert.strictEqual(z.t.pole, false);
    assert.deepStrictEqual(z.r, { waluty: "nie" });
    assert.deepStrictEqual(z.rd, { waluty: "auto" });
});

test("stan: brak, aktualna i wygasła po nowym kwartale", () => {
    assert.strictEqual(AI.stan(undefined, "2026-09-30").s, "brak");
    assert.strictEqual(AI.stan({ ai: " " }, "2026-09-30").s, "brak");
    const wpis = { ai: tekst, ai_data: "2026-12-07", ai_kw: "2026-09-30" };
    assert.strictEqual(AI.stan(wpis, "2026-09-30").s, "ok");
    assert.strictEqual(AI.stan(wpis, "2026-09-30").pk.suma, 0);          // nic nie potwierdzone — liczą się tylko Twoje ✓
    assert.strictEqual(AI.stan(wpis, "2026-09-30").pk.ai, 1.5);
    assert.strictEqual(AI.stan(wpis, "2026-09-30").czeka, 10);
    assert.strictEqual(AI.stan(wpis, "2026-12-31").s, "stara");
    // starszy zapis bez ai_kw — granicą jest data zapisu
    assert.strictEqual(AI.stan({ ai: "x", ai_data: "2026-12-07" }, "2026-09-30").s, "ok");
    assert.strictEqual(AI.stan({ ai: "x", ai_data: "2026-12-07" }, "2026-12-31").s, "stara");
});

test("punkty: liczą się tylko Twoje ✓; czekające i dawne automatyczne „tak” = 0; propozycja AI obok", () => {
    const n = AI.normalizuj({ oceny: { rynek: { ocena: "tak" }, fosa: { ocena: "częściowo" }, pole: { ocena: "tak" } } });
    assert.strictEqual(AI.punkty(n).suma, 2.5);
    const my = { t: { rynek: false, zarzad: true, pole: true, fosa: false }, d: { rynek: "ja", zarzad: "ja", pole: "auto", fosa: "auto" } };
    assert.deepStrictEqual(AI.punkty(n, my), { suma: 1, max: 10, ocenione: 3, ai: 2.5, czeka: 7 });
    assert.strictEqual(AI.rozstrzygniecie(my, "pole"), "");          // dawne automatyczne „tak” wraca do decyzji
    assert.strictEqual(AI.rozstrzygniecie(my, "fosa"), "nie");       // automatyczne „nie” zostaje
});

test("normalizuj: przepisany szablon to „nie wiem”, nie „tak”; prompt każe oceniać surowo", () => {
    const n = AI.normalizuj({ oceny: { rynek: { ocena: "tak | częściowo | nie | nie wiem", pewnosc: "wysoka | średnia | niska" } } });
    assert.strictEqual(n.oceny.rynek.ocena, "nie_wiem");
    assert.strictEqual(n.oceny.rynek.pewnosc, "");
    const p = AI.prompt("X");
    assert.match(p, /5–7 odpowiedzi "tak" na 10/);
    assert.match(p, /Przeciw:/);
    assert.match(p, /półprzewodniki/);
});

test("ryzykaWpisu: Twoja ocena ma pierwszeństwo, brak oceny = odpowiedź AI; znacznik bez rankingu", () => {
    const ai = JSON.stringify({ oceny: {}, ryzyka: { regulacje: { ocena: "trwałe" }, waluty: { ocena: "przejściowe" }, konkurent: { ocena: "trwałe" } } });
    const rz = AI.ryzykaWpisu({ ai, r: { konkurent: "nie" } });
    assert.deepStrictEqual(rz.trwale, ["Odgórne zmiany regulacyjne"]);
    assert.deepStrictEqual(rz.przejsciowe, ["Mocne wahania kursów walut"]);
    const esc = (x) => String(x);
    assert.match(AI.znacznikRyzyk(rz, esc), /⚠ ryzyko trwałe/);
    assert.strictEqual(AI.znacznikRyzyk(AI.ryzykaWpisu(null), esc), "");
});

test("znajdzJSON: analiza miękka wklejona jako markdown z ChatGPT", () => {
    const d = AI.znajdzJSON("{\\\n&#x20; \"oceny\": {\\\n&#x20;   \"rynek\": {\"ocena\": \"tak\", \"zrodla\": [\"https\\://www\\.x.com\"]}\\\n&#x20; }\\\n}");
    assert.ok(d);
    assert.strictEqual(d.dane.oceny.rynek.zrodla[0], "https://www.x.com");
});

test("punkty: Twoje ◐ Częściowo liczy się za ½ (wcześniej ✓ na „częściowo” dawało pełny punkt)", () => {
    const n = AI.normalizuj({ oceny: { powtarzalne: { ocena: "częściowo" }, rynek: { ocena: "tak" } } });
    const my = { t: { powtarzalne: 0.5, rynek: true }, d: { powtarzalne: "ja", rynek: "ja" } };
    assert.strictEqual(AI.rozstrzygniecie(my, "powtarzalne"), "czesciowo");
    assert.strictEqual(AI.punkty(n, my).suma, 1.5);
});
