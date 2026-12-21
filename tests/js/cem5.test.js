// Strategia CEM5 — reguły wersji bazowej (docs/js/cem5.js).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const C = require("../../docs/js/cem5.js");

const N = 14, I = N - 1;                                     // 14 miesięcy, decyzja w ostatnim
const stala = (v) => Array(N).fill(v);
/** Seria: stała `baza`, w ostatnich 6 miesiącach rośnie do `koniec` (R6 = koniec ÷ baza − 1). */
const wzrost = (baza, koniec) => stala(baza).map((v, i) => (i < N - 6 ? v : baza + (koniec - baza) * (i - (N - 7)) / 6));
const spyRosnie = stala(100).map((v, i) => v + i);         // zamknięcie > SMA12
const spySpada = stala(100).map((v, i) => v - i);          // zamknięcie < SMA12

test("(a) sprzedaż całości, gdy zamknięcie < SMA10", () => {
    const spada = stala(100); spada[I] = 80;               // SMA10 = 98 > 80
    const dane = { ceny: { A: spada, B: stala(100) }, spy: spyRosnie, uniwersum: ["A", "B"] };
    const stan = { gotowka: 0, pozycje: [{ t: "A", wejscie: 0, cena: 100, akcje: 10 }, { t: "B", wejscie: 0, cena: 100, akcje: 10 }] };
    const w = C.krok(stan, dane, I);
    assert.deepStrictEqual(w.sprzedaz.map((x) => x.t), ["A"]);
    assert.ok(Math.abs(w.sprzedaz[0].sma10 - 98) < 1e-9);
    assert.ok(Math.abs(w.stan.gotowka - 800 * (1 - 0.001)) < 1e-9);                  // całość, koszt 0,1 %
    assert.deepStrictEqual(w.stan.pozycje.map((p) => p.t), ["B"]);                    // B = SMA10 (nie poniżej) → trzymaj
});

test("(b) SPY < SMA12: brak zakupów i brak sprzedaży z tego powodu", () => {
    const dane = { ceny: { A: stala(100), K: wzrost(100, 160) }, spy: spySpada, uniwersum: ["A", "K"] };
    const stan = { gotowka: 1000, pozycje: [{ t: "A", wejscie: 0, cena: 100, akcje: 10 }] };
    const w = C.krok(stan, dane, I);
    assert.strictEqual(w.filtr.ok, false);
    assert.deepStrictEqual(w.kupno, []);
    assert.deepStrictEqual(w.sprzedaz, []);
    assert.deepStrictEqual(w.stan.pozycje.map((p) => p.t), ["A"]);
    assert.deepStrictEqual(w.kandydaci.map((k) => k.t), ["K"]);                       // kandydat widoczny, ale niekupiony
});

test("(c) wybór malejąco po R6 i limit 5 pozycji", () => {
    const ceny = {}, r = { A: 1.2, B: 1.5, C: 1.35, D: 1.9, E: 1.6, F: 1.4, G: 1.31, H: 1.25 };
    Object.entries(r).forEach(([t, k]) => { ceny[t] = wzrost(100, 100 * k); });
    const w = C.krok({ gotowka: 1000, pozycje: [] }, { ceny, spy: spyRosnie, uniwersum: Object.keys(r) }, I);
    assert.deepStrictEqual(w.kandydaci.map((k) => k.t), ["D", "E", "B", "F", "C", "G"]);   // A (+20 %) i H (+25 %) ≤ 30 %
    assert.deepStrictEqual(w.kupno.map((k) => k.t), ["D", "E", "B", "F", "C"]);
    assert.strictEqual(w.stan.pozycje.length, 5);
    const z1 = C.krok({ gotowka: 1000, pozycje: [1, 2, 3, 4].map((n) => ({ t: "X" + n, wejscie: 0, cena: 100, akcje: 1 })) },
        { ceny: Object.assign({ X1: stala(100), X2: stala(100), X3: stala(100), X4: stala(100) }, ceny), spy: spyRosnie, uniwersum: Object.keys(r) }, I);
    assert.deepStrictEqual(z1.kupno.map((k) => k.t), ["D"]);                          // tylko jedno wolne miejsce
});

test("(d) zakup = 1/5 wartości portfela (akcje + gotówka), nie więcej niż gotówka", () => {
    const dane = { ceny: { A: stala(100), K: wzrost(100, 150), L: wzrost(100, 140) }, spy: spyRosnie, uniwersum: ["A", "K", "L"] };
    const w = C.krok({ gotowka: 500, pozycje: [{ t: "A", wejscie: 0, cena: 100, akcje: 5 }] }, dane, I);   // wartość 1000
    assert.ok(Math.abs(w.kupno[0].kwota - 200) < 1e-9);                               // 1/5 z 1000
    assert.ok(Math.abs(w.kupno[0].akcje - 200 / 150) < 1e-9);
    assert.ok(Math.abs(w.kupno[1].kwota - (1000 - 0.2) / 5) < 1e-9);                  // wartość po koszcie pierwszego zakupu
    const malo = C.krok({ gotowka: 50, pozycje: [{ t: "A", wejscie: 0, cena: 100, akcje: 9.5 }] }, dane, I);
    assert.ok(Math.abs(malo.kupno[0].kwota - 50 / 1.001) < 1e-9);                     // ograniczenie do gotówki
    assert.ok(Math.abs(malo.stan.gotowka) < 1e-9);
});

test("(e) najpierw wyjścia, potem zakupy (zwolnione miejsce i gotówka od razu do wykorzystania)", () => {
    const spada = stala(100); spada[I] = 80;
    const pelny = ["A", "P2", "P3", "P4", "P5"];
    const ceny = { A: spada, P2: stala(100), P3: stala(100), P4: stala(100), P5: stala(100), K: wzrost(100, 150) };
    const w = C.krok({ gotowka: 0, pozycje: pelny.map((t) => ({ t, wejscie: 0, cena: 100, akcje: 1 })) }, { ceny, spy: spyRosnie, uniwersum: Object.keys(ceny) }, I);
    assert.deepStrictEqual(w.sprzedaz.map((x) => x.t), ["A"]);
    assert.deepStrictEqual(w.kupno.map((x) => x.t), ["K"]);                           // miejsce po A, za gotówkę ze sprzedaży
    assert.ok(Math.abs(w.kupno[0].kwota - 80 * 0.999 / 1.001) < 1e-9);               // 1/5 z ~480 > gotówka → cała gotówka
});

test("(f) brak danych (za krótka historia) = brak kandydata", () => {
    const krotka = Array(N).fill(null); for (let i = N - 7; i < N; i++) krotka[i] = 100 + (i - (N - 7)) * 10;   // 7 miesięcy notowań, +60 %
    const dziura = wzrost(100, 200); dziura[I - 3] = null;
    const w = C.krok({ gotowka: 1000, pozycje: [] }, { ceny: { N1: krotka, N2: dziura, K: wzrost(100, 150) }, spy: spyRosnie, uniwersum: ["N1", "N2", "N3", "K"] }, I);
    assert.deepStrictEqual(w.kandydaci.map((k) => k.t), ["K"]);                       // N1 bez SMA10, N2 z luką, N3 bez cen
    assert.strictEqual(C.wskazniki(krotka, I).sma10, null);
    assert.ok(Math.abs(C.wskazniki(krotka, I).r6 - 0.6) < 1e-9);
});

test("wskaźniki: SMA10 z bieżącym zamknięciem, R6, filtr SMA12; symulacja daje spójny stan", () => {
    const s = Array.from({ length: 12 }, (_, i) => i + 1);
    assert.strictEqual(C.sma(s, 11, 10), (3 + 12) / 2);
    assert.strictEqual(C.r6(s, 11), 12 / 6 - 1);
    assert.deepStrictEqual(C.filtr(s, 11), { spy: 12, sma12: 6.5, ok: true });
    assert.strictEqual(C.filtr(s, 10).ok, false);                                       // za krótko na SMA12
    const ceny = { K: Array.from({ length: 30 }, (_, i) => 100 * 1.06 ** i) };
    const sym = C.symuluj({ ceny, spy: Array.from({ length: 30 }, (_, i) => 100 + i), uniwersum: ["K"] });
    assert.deepStrictEqual(sym.stan.pozycje.map((p) => p.t), ["K"]);
    assert.strictEqual(sym.stan.pozycje[0].wejscie, 11);
});
