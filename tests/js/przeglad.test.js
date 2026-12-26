"use strict";
const test = require("node:test");
const assert = require("node:assert");
const P = require("../../docs/js/przeglad.js");

const odp = (decyzja, pewnosc, extra) => P.normalizuj(Object.assign({ decyzja, pewnosc, sygnaly_sprzedazy: {}, za: [], przeciw: [] }, extra || {}));

test("znajdzJSON: JSON z polem decyzja w bloku markdown lub w tekście", () => {
    assert.strictEqual(P.znajdzJSON('Oto: ```json\n{"decyzja": "trzymaj"}\n```').decyzja, "trzymaj");
    assert.strictEqual(P.znajdzJSON('tekst {"a": 1} i {"decyzja": "dokup", "x": "}"} koniec').decyzja, "dokup");
    assert.strictEqual(P.znajdzJSON('{"oceny": {}}'), null);
});

test("normalizuj: decyzja, teza, sygnały, liczby", () => {
    assert.strictEqual(P.decyzja("Sprzedaj część"), "czesc");
    assert.strictEqual(P.decyzja("sell"), "sprzedaj");
    assert.strictEqual(P.decyzja("HOLD"), "trzymaj");
    assert.strictEqual(P.decyzja("dokup"), "dokup");
    const n = P.normalizuj({ decyzja: "trzymaj", pewnosc: "Średnia", teza: { ocena: "osłabiona" }, wycena: { ocena: "godziwie", cz_prognozowane: "22.5" },
        sygnaly_sprzedazy: { nie_dowozi: { wystepuje: "false" }, teza_zlamana: { wystepuje: true } }, cena_docelowa: { srednia: 120 } });
    assert.strictEqual(n.pewnosc, "srednia");
    assert.strictEqual(n.teza.ocena, "oslabiona");
    assert.strictEqual(n.wycena.cz, 22.5);
    assert.strictEqual(n.sygnaly.nie_dowozi.jest, false);
    assert.strictEqual(n.sygnaly.teza_zlamana.jest, true);
    assert.strictEqual(n.cel.srednia, 120);
});

test("agreguj: konsensus ważony pewnością, spór, sygnały i mediana celu", () => {
    const a = P.agreguj([
        odp("trzymaj", "wysoka", { cena_docelowa: { srednia: 100 }, za: ["Rosnące przychody z chmury"], sygnaly_sprzedazy: { nie_dowozi: { wystepuje: false } } }),
        odp("dokup", "niska", { cena_docelowa: { srednia: 140 }, za: ["rosnące przychody z chmury!"], sygnaly_sprzedazy: { nie_dowozi: { wystepuje: true } } }),
        odp("trzymaj", "srednia", { cena_docelowa: { srednia: 110 } }),
    ]);
    assert.strictEqual(a.decyzja, "trzymaj");
    assert.ok(Math.abs(a.zgoda - 5 / 6) < 1e-9);
    assert.strictEqual(a.spor, false);
    assert.deepStrictEqual(a.sygnaly.nie_dowozi, { tak: 1, z: 2 });
    assert.strictEqual(a.cel.srednia, 110);
    assert.deepStrictEqual(a.za.map((e) => e.n), [2]);
    const b = P.agreguj([odp("sprzedaj", "wysoka"), odp("dokup", "wysoka")]);
    assert.strictEqual(b.spor, true);
    assert.strictEqual(P.agreguj([]), null);
});

test("stan: brak / stara po nowym kwartale / spoza listy po 92 dniach", () => {
    assert.strictEqual(P.stan(null, "2026-09-30"), "brak");
    const w = { odp: [{ model: "A", data: "2026-08-01", kw: "2026-06-30", ai: "" }] };
    assert.strictEqual(P.stan(w, "2026-06-30"), "ok");
    assert.strictEqual(P.stan(w, "2026-09-30"), "stara");
    assert.strictEqual(P.stan(w, "", "2026-09-01"), "ok");
    assert.strictEqual(P.stan(w, "", "2026-12-01"), "stara");
});

test("prompt: pozycja, zasady sprzedaży z książki, SEC dla USA, sam JSON", () => {
    const p = { t: "XYZ", market: "USA", shares: 10, cost: 50, thesis: "lider niszy", added: "2025-01-02" };
    const t = P.prompt(p, null, { nazwa: "Xyz Corp", kurs: 60, wynik: 0.2, waga: 0.08 });
    assert.match(t, /Xyz Corp/);
    assert.match(t, /lider niszy/);
    assert.match(t, /10-Q/);
    assert.match(t, /sec\.gov/);
    assert.match(t, /WYŁĄCZNIE jednym obiektem JSON w jednym bloku kodu ```json/); assert.match(t, /ISO\/IEC 21778:2017/);
    assert.match(t, /nie_dowozi/);
    assert.match(t, /nie ma w moich danych/);
    const g = P.prompt(Object.assign({}, p, { market: "GPW" }), { n: "Abc", generated_at: "2026-12-05", metoda: { werdykt: "spelnia", skaner: [{ n: "Przychody", s: "ok", v: 0.12 }], historia: [], sprzedaz: [], wycena: { cz: 15, wzrost: 0.12, etykieta: "odpowiednio" }, kwartaly: [] } });
    assert.match(g, /ESPI/);
    assert.match(g, /spełnia metodę/);
    assert.match(g, /Przychody: spełnione \(\+12,0%\)/);
});

test("znajdzJSON: JSON skopiowany z ChatGPT jako markdown (\\ na końcu linii, &#x20;, https\\://) też się wczytuje", () => {
    const wklejone = [
        "{\\",
        "&#x20; \"model\": \"GPT (OpenAI)\",\\",
        "&#x20; \"decyzja\": \"sprzedaj część\",\\",
        "&#x20; \"sygnaly_sprzedazy\": {\\",
        "&#x20;   \"nie_dowozi\": {\\",
        "&#x20;     \"wystepuje\": \"true\",\\",
        "&#x20;     \"uzasadnienie\": \"GAAP EBIT niższy r/r\"\\",
        "&#x20;   }\\",
        "&#x20; },\\",
        "&#x20; \"cena_docelowa\": {\"srednia\": null},\\",
        "&#x20; \"zrodla\": [\\",
        "&#x20;   \"SEC 10-Q — https\\://www\\.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1327567\"\\",
        "&#x20; ]\\",
        "}",
    ].join("\n");
    const d = P.znajdzJSON(wklejone);
    assert.ok(d);
    const n = P.normalizuj(d);
    assert.strictEqual(n.decyzja, "czesc");
    assert.strictEqual(n.sygnaly.nie_dowozi.jest, true);
    assert.strictEqual(n.zrodla[0], "SEC 10-Q — https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1327567");
    assert.strictEqual(P.oczysc('{"a": "x\\"y \\\\ z"}'), '{"a": "x\\"y \\\\ z"}');   // poprawne ucieczki JSON zostają
});

test("prompt z częścią miękką: jedno pytanie do AI zapisuje się w obu miejscach; nowe_ryzyka zamiast ryzyka", () => {
    const AI = require("../../docs/js/ai.js");
    const t = P.prompt({ t: "XYZ", market: "USA", shares: 1, cost: 1 }, null, null, AI.czescMiekka());
    assert.match(t, /"oceny"/);
    assert.match(t, /"nowe_ryzyka"/);
    assert.match(t, /"konkurent"/);
    assert.match(t, /"decyzja"/);
    assert.doesNotMatch(P.prompt({ t: "XYZ", market: "USA" }, null, null), /"oceny"/);
    // odpowiedź wspólna: obie części się wczytują
    const odp = JSON.stringify({ model: "M", decyzja: "trzymaj", nowe_ryzyka: ["A"], oceny: { fosa: { ocena: "tak" } }, ryzyka: { waluty: { ocena: "trwałe" } } });
    assert.deepStrictEqual(P.normalizuj(P.znajdzJSON(odp)).ryzyka, ["A"]);
    assert.strictEqual(AI.normalizuj(AI.znajdzJSON(odp).dane).ryzyka.waluty.ocena, "trwale");
    assert.deepStrictEqual(P.normalizuj({ decyzja: "trzymaj", ryzyka: ["stare"] }).ryzyka, ["stare"]);   // stare odpowiedzi
});

test("duzaUSA: ≥ 10 mld USD i beta < 2; brak bety odpada", () => {
    assert.ok(P.duzaUSA({ mc: 1e10, bt: 1.99 }));
    assert.ok(P.duzaUSA({ mc: 5e11, bt: -0.2 }));
    assert.ok(!P.duzaUSA({ mc: 9.9e9, bt: 1 }));
    assert.ok(!P.duzaUSA({ mc: 5e11, bt: 2 }));
    assert.ok(!P.duzaUSA({ mc: 5e11 }));
});
