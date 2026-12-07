"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const R = require("../../docs/js/raport.js");

const DANE = path.join(__dirname, "../../docs/data");
const mln = (x) => x == null ? null : x / 1e6;

// karta z naszych danych → odpowiedź AI w formacie promptu (tak, jakby model przepisał te same raporty)
function jakOdAI(k, model) {
    const fin = Object.fromEntries((k.hist.fin || []).map((r) => [r[0], r]));
    const lata = k.hist.y.filter((r) => r && r[1] != null).map((r) => {
        const f = fin[r[0]] || [];
        return { koniec: r[0], przychody: mln(r[1]), ebit: mln(r[5]), zysk_netto: mln(r[2]), akcje_mln: mln(r[8]), dywidendy: mln(r[7]), skup_akcji: mln(r[6]),
            cfo: mln(f[1]), capex: mln(f[2]), aktywa: mln(f[3]), kapital_wlasny: mln(f[4]), aktywa_obrotowe: mln(f[5]), zobowiazania_krotkoterminowe: mln(f[6]),
            naleznosci: mln(f[7]), gotowka: mln(f[8]), zobowiazania_ogolem: mln(f[9]), dlug_finansowy: null, zrodlo: "10-K" };
    });
    const kwartaly = k.hist.q.map((r) => ({ koniec: r[0], przychody: mln(r[1]), ebit: mln(r[6]), zysk_netto: mln(r[2]), dlug_finansowy: mln(r[5]), zrodlo: "10-Q" }));
    const l = k.hist.ltm || [];
    return JSON.stringify({ model, decyzja: "trzymaj", dane_finansowe: { waluta: "USD", sektor: k.sector, branza: k.industry, lata, kwartaly,
        ostatnie_12m: { koniec: l[0], dywidendy: mln(l[4]), skup_akcji: mln(l[3]), akcje_mln: mln(l[5]) },
        notowania: { data: "2026-12-04", cena: k.m.price, kapitalizacja: mln(k.m.mcap), akcje_mln: null, cena_9_tyg_temu: k.m.price * 0.95, cena_1_rok_temu: k.m.price * 0.8,
            cena_3_lata_temu: k.m.price * 0.6, cena_5_lat_temu: k.m.price * 0.4, maks_52_tyg: k.m.price * 1.05, adr_proc_teraz: 2.1, adr_proc_typowy_5l: 2, zrodlo: "stooq" },
        prognoza: { zysk_netto_nastepny_rok: k.m.fpe ? mln(k.m.mcap / k.m.fpe) : null, wzrost_eps_5l_proc: k.m.eps_next5 != null ? k.m.eps_next5 * 100 : null, zrodlo: "konsensus" } } });
}
const znajdz = (t) => { try { return JSON.parse(t); } catch { return null; } };

test("raport z AI liczy metodę tak samo jak nasze dane (te same liczby → te same statusy)", () => {
    let n = 0;
    for (const t of ["AAPL", "MSFT", "COST", "KO", "NVDA", "INTC", "PEP"]) {
        const f = path.join(DANE, "spolki", t + ".json");
        if (!fs.existsSync(f)) continue;
        const k = JSON.parse(fs.readFileSync(f, "utf8")), py = k.metoda;
        const r = R.zOdpowiedzi([{ model: "Test", data: "2026-12-05", ai: jakOdAI(k, "Test") }], { t, rynek: "USA", n: k.n }, znajdz);
        const o = r.metoda;
        assert.equal(r.zrodlo, "AI");
        assert.deepEqual(o.skaner.map((c) => c.s), py.skaner.map((c) => c.s), t + " skaner");
        o.skaner.slice(0, 3).forEach((c, i) => { if (c.v != null) assert.ok(Math.abs(c.v - py.skaner[i].v) < 1e-4, `${t} ${c.k} ${c.v} vs ${py.skaner[i].v}`); });
        assert.deepEqual(o.historia.slice(0, 3).map((c) => c.s), py.historia.slice(0, 3).map((c) => c.s), t + " historia");
        assert.deepEqual(o.sprawozdania.kontrole.map((c) => c.s), py.sprawozdania.kontrole.map((c) => c.s), t + " sprawozdania");
        assert.equal(o.sprzedaz[0].s, py.sprzedaz[0].s, t + " nie_dowozi");
        assert.equal(o.wycena.etykieta, py.wycena.etykieta, t + " wycena");
        n++;
    }
    assert.ok(n >= 3);
});

test("kilka modeli: mediana i rozbieżności > 5 %", () => {
    const baza = (rev, model) => ({ model, decyzja: "trzymaj", dane_finansowe: { lata: [2020, 2021, 2022, 2023, 2024, 2025].map((y, i) => ({ koniec: y + "-12-31", przychody: (y === 2025 ? rev : 100 + i * 10), ebit: 10 + i, zysk_netto: 8 + i, akcje_mln: 10, zrodlo: "AR" })),
        kwartaly: [], notowania: { cena: 50, kapitalizacja: 500 }, prognoza: {} } });
    const d = R.agreguj([baza(150, "A"), baza(150, "B"), baza(200, "C")].map(R.normalizuj));
    assert.equal(d.lata.length, 6);
    assert.equal(d.lata[5].przychody, 150);
    assert.equal(d.rozbieznosci.length, 1);   // 150 vs 200: rozrzut 33 % mediany
    assert.equal(d.rozbieznosci[0].pole, "przychody");
    assert.deepEqual(d.modele, ["A", "B", "C"]);
});

test("liczby w różnych zapisach i kontrole spójności", () => {
    assert.equal(R.liczba("1 234,5"), 1234.5);
    assert.equal(R.liczba("1,234.5"), 1234.5);
    assert.equal(R.liczba("12%"), 12);
    assert.equal(R.liczba("brak"), null);
    const d = R.normalizuj({ model: "X", dane_finansowe: { lata: [{ koniec: "2025-12-31", przychody: 100, ebit: 120, aktywa: 100, kapital_wlasny: 50, zobowiazania_ogolem: 20 }],
        kwartaly: ["03-31", "06-30", "09-30", "12-31"].map((q) => ({ koniec: "2025-" + q, przychody: 30 })), notowania: { cena: 10, akcje_mln: 10, kapitalizacja: 200 } } });
    const t = R.kontrole(Object.assign(d, { rozbieznosci: [] })).map((x) => x.t).join("\n");
    assert.match(t, /EBIT większy niż przychody/);
    assert.match(t, /aktywa ≠ zobowiązania/);
    assert.match(t, /suma 4 kwartałów/);
    assert.match(t, /Kapitalizacja różni się/);
});

test("kurs z punktów od AI: trend, spadek, zmienność z ADR", () => {
    const k = R.kursZAI({ cena: 80, cena_1_rok_temu: 100, cena_3_lata_temu: 60, cena_5_lat_temu: 50, cena_9_tyg_temu: 95, maks_52_tyg: 110, adr_proc_teraz: 4, adr_proc_typowy_5l: 2 });
    assert.ok(Math.abs(k.r1 + 0.2) < 1e-9);
    assert.equal(k.spada, true);
    assert.ok(Math.abs(k.zm / k.zm_med - 2) < 1e-9);
    assert.ok(k.zm_med > 0.15 && k.zm_med < 0.25);   // 2 % dziennego zakresu ≈ 20 % rocznie
});

test("dwa modele różniące się o 8 % → rozbieżność (rozrzut, nie odległość od mediany)", () => {
    const baza = (rev, model) => ({ model, dane_finansowe: { lata: [{ koniec: "2025-12-31", przychody: rev, zrodlo: "AR" }], notowania: {}, prognoza: {} } });
    const d = R.agreguj([baza(100, "A"), baza(108, "B")].map(R.normalizuj));
    assert.equal(d.lata[0].przychody, 104);
    assert.equal(d.rozbieznosci.length, 1);
    assert.equal(R.agreguj([baza(100, "A"), baza(104, "B")].map(R.normalizuj)).rozbieznosci.length, 0);
});
