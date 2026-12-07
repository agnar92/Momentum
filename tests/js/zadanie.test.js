"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const AI = require("../../docs/js/ai.js");
const Z = require("../../docs/js/zadanie.js");

function magazyn() { const m = new Map(); return { getItem: (k) => m.has(k) ? m.get(k) : null, setItem: (k, v) => m.set(k, String(v)) }; }
const rz = { r6: 1.2, r1: 2, r3: null, werdykt: "odrzuc", slabe: ["skaner"], ruch: { r1m: 0.1, r3m: 0.3, r6: 1.2, r1: 2, faza: "pozna", fundamenty: "ok" } };

test("plik zadania: zasady raz, zakres i twarde dane przy spółce", () => {
    const z = Z.zbuduj([
        { t: "MRNA", rynek: "USA", nazwa: "Moderna", zakres: "kurs", rz },
        { t: "XTB", rynek: "GPW", nazwa: "XTB", zakres: "pelna", rz, w_portfelu: true, opis: "XTB (XTB, GPW)." },
        { t: "AAPL", rynek: "USA", nazwa: "Apple", zakres: "miekka", rz: null },
    ], "2026-12-07", "Z1");
    assert.equal(z.typ, "zadanie_ai");
    assert.equal(z.zadanie, "Z1");
    assert.deepEqual(z.spolki[0].zakres, ["kurs_vs_fundamenty", "sentyment"]);
    assert.match(z.spolki[0].kurs, /120% w 6 m/);
    assert.match(z.spolki[0].moje_twarde_dane, /faza/);
    assert.deepEqual(z.spolki[2].zakres, ["analiza_miekka", "sentyment"]);
    assert.equal(z.spolki[2].kurs, undefined);
    assert.equal(z.spolki[1].w_portfelu, true);
    assert.match(z.zasady.analiza_miekka, /Pytania/);
    assert.doesNotMatch(z.zasady.kurs_vs_fundamenty, /0% w 6/);
    assert.match(z.pola.analiza_miekka, /"oceny"/);
    assert.deepEqual(z.podsumowanie, { spolek: 3, tylko_kurs: 1, z_analiza_miekka: 2 });
    assert.match(Z.wiadomosc(z), /W załączniku plik zadania Z1/);
    assert.match(Z.wiadomosc(z), /PLIK DO POBRANIA fundamenta-wyniki-Z1-p1\.json/);
    assert.match(Z.wiadomosc(z), /```json/);
    assert.match(z.co_oddac[3], /fundamenta-wyniki-Z1\.json/);
    assert.match(Z.wiadomosc(z, true), /"zadanie": "Z1"/);
});

test("wyniki: kilka paczek, ranking, rynek z sufiksu, obce i braki", () => {
    const st = magazyn();
    Z.zapamietaj(st, { zadanie: "Z1", utworzono: "2026-12-07", spolki: [{ ticker: "MRNA", rynek: "USA" }, { ticker: "XTB", rynek: "GPW" }, { ticker: "AAPL", rynek: "USA" }] });
    const p1 = { zadanie: "Z1", model: "GPT-5", paczka: "1/2", spolki: [{ ticker: "MRNA.US", kurs_vs_fundamenty: { co_widzi_rynek: "x" }, sentyment: { nastawienie: "pozytywne" } }, { ticker: "ZZZ", kurs_vs_fundamenty: {} }] };
    const p2 = { zadanie: "Z1", model: "GPT-5", ranking: ["MRNA"], spolki: [{ ticker: "XTB", rynek: "GPW", oceny: { rynek_rosnie: { ocena: "tak" } }, kurs_vs_fundamenty: { co_widzi_rynek: "y" } }] };
    const r = Z.rozdziel("Plan…\n```json\n" + JSON.stringify(p1) + "\n```\ndalej\n" + JSON.stringify(p2), Z.zadania(st));
    assert.equal(r.model, "GPT-5");
    assert.ok(r.znaneZadanie);
    assert.deepEqual(r.wpisy.map((w) => w.id).sort(), ["GPW:XTB", "USA:MRNA"]);
    assert.deepEqual(r.brak, ["USA:AAPL"]);
    assert.deepEqual(r.obce, ["ZZZ"]);
    const m = JSON.parse(r.wpisy.find((w) => w.id === "USA:MRNA").tekst);
    assert.equal(m.kurs_vs_fundamenty.miejsce, 1);
    assert.equal(m.model, "GPT-5");
    // odpowiedź z „oceny” → analiza miękka, sama część kursu → ai_kurs
    const x = AI.dodajOdpowiedz(null, r.wpisy.find((w) => w.id === "GPW:XTB").tekst, "GPT-5", "2026-09-30", "2026-12-07");
    assert.ok(x.ai);
    const y = AI.dodajOdpowiedz(null, m && JSON.stringify(m), "GPT-5", "2026-09-30", "2026-12-07");
    assert.equal(y.ai_kurs.length, 1);
    assert.equal(Z.rozdziel("brak json", {}), null);
});

test("wybór spółek i lista ostatnich zadań", () => {
    const st = magazyn();
    assert.equal(Z.przelacz(st, "USA:A"), true);
    Z.przelacz(st, "GPW:B");
    assert.equal(Z.przelacz(st, "USA:A"), false);
    assert.deepEqual(Z.wybrane(st), ["GPW:B"]);
    for (let i = 0; i < 12; i++) Z.zapamietaj(st, { zadanie: "Z" + i, utworzono: "2026-12-" + String(i + 10), spolki: [] });
    assert.equal(Object.keys(Z.zadania(st)).length, 10);
    assert.ok(!Z.zadania(st).Z0);
});

test("tło: zasady w zadaniu, łączenie paczek, zapis i widok spółki", () => {
    const z = Z.zbuduj([{ t: "NVDA", rynek: "USA", nazwa: "NVIDIA", zakres: "kurs", rz }], "2026-12-07", "Z9");
    assert.match(z.zasady.tlo, /dostawc/);
    assert.match(z.pola.tlo, /"relacje"/);
    assert.match(z.format_odpowiedzi, /"tlo"/);
    const p1 = { zadanie: "Z9", model: "M", tlo: { nastroje: { rynek: "pozytywne" }, tematy: [{ temat: "Centra danych AI", spolki: ["NVDA", "AVGO.US"], faza: "szczyt (euforia)", wplyw: "pozytywny" }],
        relacje: [{ a: "ASML", b: "TSM", typ: "dostawca", sila: "duża", zrodlo: "https://x" }] }, spolki: [{ ticker: "NVDA", rynek: "USA", kurs_vs_fundamenty: { co_widzi_rynek: "x" } }] };
    const p2 = { zadanie: "Z9", model: "M", tlo: { podsumowanie: "AI", tematy: [{ temat: "centra danych ai", spolki: ["NVDA"], faza: "słabnie" }],
        relacje: [{ a: "NVDA", b: "AVGO", typ: "Konkurent" }], koncentracja: [{ spolki: ["NVDA", "AVGO"], czynnik: "capex hyperscalerów" }] }, spolki: [] };
    const st = magazyn();
    Z.zapamietaj(st, z);
    const r = Z.rozdziel(JSON.stringify(p1) + "\n" + JSON.stringify(p2), Z.zadania(st));
    assert.equal(r.tlo.tematy.length, 1);
    assert.equal(r.tlo.tematy[0].faza, "slabnie");      // późniejsza paczka wygrywa
    assert.equal(r.tlo.relacje.length, 2);
    assert.equal(r.tlo.relacje[1].typ, "konkurent");
    assert.equal(r.tlo.nastroje.rynek, "poz");
    Z.zapiszTlo(st, r, "M", "2026-12-07");
    assert.equal(Z.tla(st).length, 1);
    const n = Z.tloSpolki(st, "AVGO");
    assert.deepEqual(n.tlo.relacje.map((e) => e.a + "-" + e.b), ["NVDA-AVGO"]);
    assert.equal(n.tlo.koncentracja.length, 1);
    assert.equal(Z.tloSpolki(st, "AAPL"), null);
    const h = Z.tloHTML(n, (x) => String(x), { t: "AVGO" });
    assert.match(h, /konkuruje z<\/span> <b>AVGO<\/b>/);
    assert.equal(Z.normTlo({}), null);
});
