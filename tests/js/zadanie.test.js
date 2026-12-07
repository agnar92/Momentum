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
    assert.match(z.co_oddac[3], /fundamenta-wyniki-Z1-podsumowanie\.json/);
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

test("plik zadania v2: wymagania, porównanie, bez echa pól wejściowych", () => {
    const z = Z.zbuduj([{ t: "MRNA", rynek: "USA", nazwa: "Moderna", zakres: "kurs", rz }], "2026-12-07", "Z2");
    assert.equal(z.wersja, 2);
    assert.ok(z.wymagania.some((x) => /cel_rynku/.test(x)));
    assert.ok(z.wymagania.some((x) => /_wejsciowe/.test(x)));
    assert.match(z.pola.porownanie, /"wplywy"/);
    assert.match(z.format_odpowiedzi, /"porownanie"/);
    assert.match(z.format_odpowiedzi, /"dlaczego"/);
    assert.match(Z.wiadomosc(z), /MINIMUM DANYCH/);
});

test("wyniki: ranking z uzasadnieniem, porównanie, pola przepisane z zadania usunięte", () => {
    const st = magazyn();
    const d = { zadanie: "Z2", model: "GPT", ranking: [{ ticker: "NVDA", miejsce: 2, dlaczego: "b" }, { ticker: "AVGO", miejsce: 1, dlaczego: "a" }],
        metodologia_rankingu: "katalizator", uwagi_metodologiczne: ["u1"],
        porownanie: { podsumowanie: "p", najlepsze: [{ ticker: "AVGO", dlaczego: "x", przewaga_nad: [{ ticker: "NVDA", w_czym: "taniej" }] }],
            wplywy: [{ z: "NVDA", na: ["AVGO"], kierunek: "razem", sila: "duża", mechanizm: "m" }] },
        spolki: [{ ticker: "AVGO", rynek: "USA", nazwa: "Broadcom", opis_wejsciowy: "…", moje_twarde_dane_wejsciowe: "…", kurs_vs_fundamenty: { co_widzi_rynek: "x" } },
            { ticker: "NVDA", rynek: "USA", kurs: "100% w 6 m", kurs_vs_fundamenty: { co_widzi_rynek: "y" } }] };
    const r = Z.rozdziel(JSON.stringify(d), {}, ["USA:AVGO", "USA:NVDA"]);
    assert.deepEqual(r.ranking, [{ t: "AVGO", dlaczego: "a" }, { t: "NVDA", dlaczego: "b" }]);
    const a = JSON.parse(r.wpisy.find((w) => w.id === "USA:AVGO").tekst);
    assert.deepEqual(Object.keys(a).sort(), ["kurs_vs_fundamenty", "model"]);
    assert.equal(a.kurs_vs_fundamenty.miejsce, 1);
    assert.equal(JSON.parse(r.wpisy.find((w) => w.id === "USA:NVDA").tekst).kurs, undefined);
    assert.equal(r.porownanie.najlepsze[0].przewaga[0].t, "NVDA");
    assert.equal(r.porownanie.wplywy[0].kier, "razem");
    assert.equal(r.metodologia, "katalizator");
    const rec = Z.zapiszTlo(st, r, "GPT", "2026-12-07");
    assert.equal(rec.tlo, null);
    assert.equal(Z.tla(st).length, 1);
    const ts = Z.tloSpolki(st, "AVGO");
    assert.equal(ts.rank.miejsce, 1);
    assert.equal(ts.por.wplywy.length, 1);
    assert.match(Z.porHTML(r.porownanie, (x) => String(x)), /Co na co wpływa/);
});

test("braki, prompt „dopytaj” i łączenie uzupełnienia z poprzednią odpowiedzią", () => {
    const stara = { kurs_vs_fundamenty: { co_widzi_rynek: "x", cel_rynku: { srednia: null, zrodlo: "brak źródła" }, liczby: { sma10: 100 }, potencjal: 3 }, sentyment: { newsy: [] }, model: "GPT" };
    const b = Z.braki(stara);
    assert.ok(b.some((x) => x.pole === "kurs_vs_fundamenty.cel_rynku"));
    assert.ok(b.some((x) => /akcje_teraz_mln/.test(x.co) && !/sma10,/.test(x.co)));
    assert.ok(b.some((x) => x.pole === "sentyment.newsy"));
    const p = Z.dopytaj({ zadanie: "Z2", model: "GPT", tlo: null, porownanie: null, ranking: [], spolki: ["USA:AVGO"] }, { "USA:AVGO": b }, "2026-12-07");
    assert.match(p, /"uzupelnienie": true/);
    assert.match(p, /fundamenta-wyniki-Z2-uzup\.json/);
    assert.match(p, /"porownanie" według zasad/);
    const wpis = AI.dodajOdpowiedz(null, JSON.stringify(stara), "GPT", "2026-09-30", "2026-12-07");
    const r = Z.rozdziel(JSON.stringify({ zadanie: "Z2", model: "GPT", uzupelnienie: true, spolki: [{ ticker: "AVGO", rynek: "USA", kurs_vs_fundamenty: { cel_rynku: { srednia: 450, liczba_analitykow: 30 }, liczby: { sma10: null, akcje_teraz_mln: 4700 } } }] }), {}, ["USA:AVGO"]);
    assert.ok(r.uzupelnienie);
    const t = Z.scalZWpisem(wpis, "GPT", r.wpisy[0].tekst), m = JSON.parse(t);
    assert.equal(m.kurs_vs_fundamenty.cel_rynku.srednia, 450);
    assert.equal(m.kurs_vs_fundamenty.cel_rynku.zrodlo, "brak źródła");
    assert.equal(m.kurs_vs_fundamenty.liczby.sma10, 100);       // null z uzupełnienia nie kasuje starej wartości
    assert.equal(m.kurs_vs_fundamenty.liczby.akcje_teraz_mln, 4700);
    assert.equal(m.kurs_vs_fundamenty.co_widzi_rynek, "x");
    const w2 = AI.dodajOdpowiedz(wpis, t, "GPT", "2026-09-30", "2026-12-07");
    assert.equal(w2.ai_kurs.length, 1);
    assert.equal(AI.kursy(w2)[0].cel.srednia, 450);
});

test("korelacja tygodniowych zmian kursu", () => {
    const d = [...Array(60)].map((_, i) => `2026-${String(1 + Math.floor(i / 5)).padStart(2, "0")}-${String(1 + (i % 5) * 5).padStart(2, "0")}`);
    const a = d.map((_, i) => 100 * Math.exp(0.02 * Math.sin(i * 1.3) * i / 10));
    const b = a.map((v) => v * 2), c = a.map((v, i) => 1e4 / v + i * 0);
    const k = Z.korelacje([{ t: "A", d, c: a }, { t: "B", d, c: b }, { t: "C", d, c }, { t: "D", d: d.slice(0, 10), c: a.slice(0, 10) }], 52);
    assert.ok(Math.abs(k.m[0][1] - 1) < 1e-9);
    assert.ok(Math.abs(k.m[0][2] + 1) < 1e-9);
    assert.equal(k.m[0][3], null);          // < 20 wspólnych tygodni
    assert.equal(k.n[0][1], 52);
    const pr = Z.pary(k);
    assert.equal(pr.length, 3);
    assert.equal(pr[0].a + pr[0].b, "AB");
});

test("wyniki tolerancyjnie: podsumowanie bez spółek, mapa spółek, tablica, przecinek na końcu, ucięty JSON", () => {
    const znane = ["USA:AVGO", "USA:NVDA"];
    const pod = Z.rozdziel(JSON.stringify({ zadanie: "Z3", model: "GPT", ranking: [{ ticker: "NVDA", dlaczego: "a" }], porownanie: { podsumowanie: "p" } }), {}, znane);
    assert.equal(pod.wpisy.length, 0);
    assert.equal(pod.ranking[0].t, "NVDA");
    assert.ok(pod.porownanie);
    const mapa = Z.rozdziel('Plan…\n```json\n{"model": "GPT", "spolki": {"AVGO": {"kurs_vs_fundamenty": {"co_widzi_rynek": "x"},},},}\n```', {}, znane);
    assert.deepEqual(mapa.wpisy.map((w) => w.id), ["USA:AVGO"]);
    const tab = Z.rozdziel(JSON.stringify([{ ticker: "NVDA", rynek: "USA", kurs_vs_fundamenty: { co_widzi_rynek: "y" } }]), {}, znane);
    assert.deepEqual(tab.wpisy.map((w) => w.id), ["USA:NVDA"]);
    const dwie = Z.rozdziel(JSON.stringify({ model: "GPT", spolki: [{ ticker: "AVGO", rynek: "USA", oceny: {} , kurs_vs_fundamenty: { co_widzi_rynek: "x" } }] }) + "\n" + JSON.stringify({ model: "GPT", spolki: [{ ticker: "NVDA", rynek: "USA", kurs_vs_fundamenty: { co_widzi_rynek: "y" } }] }), {}, znane);
    assert.equal(dwie.wpisy.length, 2);
    assert.equal(Z.rozdziel('{"model": "GPT", "spolki": [{"ticker": "AVGO", "kurs_vs_fundamenty": {"co_widzi_rynek": "x"', {}, znane), null);
    assert.match(Z.diagnoza('{"model": "GPT", "spolki": [{"ticker": "AVGO"'), /ucięty/);
    assert.match(Z.diagnoza("Oto analiza: NVDA wygląda dobrze."), /zwykłym tekstem/);
    assert.match(Z.diagnoza('{"a": 1}'), /pola: a/);
    const z = Z.zbuduj([{ t: "MRNA", rynek: "USA", zakres: "kurs", rz }], "2026-12-07", "Z3");
    assert.match(Z.wiadomosc(z), /-podsumowanie\.json BEZ spółek/);
});
