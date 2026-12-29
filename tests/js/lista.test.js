"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const { setTimeout: czekaj } = require("node:timers/promises");
const L = require("../../docs/js/lista.js");

const usa = (t, o) => Object.assign({ t, n: t + " Inc", s: "Tech", mc: 5e10, cena: 100, oz: 0.12, jp: 90, ro: { r: "2025-12-31", s: "ok", jp: 90 } }, o);
const gpw = (t, o) => Object.assign({ t, n: t + " SA", s: "Tech", mc: 1e9, cena: 50, et: "odpowiednio", wz: 0.15, cz: 15, ro: { r: "2025-12-31", s: "ok" } }, o);
const dane = (u, g, o) => Object.assign({ USA: { data: "2026-12-26", rows: u || [] }, GPW: { data: "2026-12-26", rows: g || [] } }, o);
const DZIS = "2027-01-05";
const lista = (w, kto, dzis = "2026-12-28") => kto.reduce((s, id) => L.zmienListe(s, id, { powod: "bo " + id }, w, dzis), null);
const m = (stan, wiersze, pozycje = [], dzis = DZIS, rynek = "USA") => L.miesiac({ stan, wiersze, portfel: { pozycje }, usdpln: 4, dzis, rynek });
const g = (stan, wiersze, pozycje = [], dzis = DZIS) => m(stan, wiersze, pozycje, dzis, "GPW");

test("cykl zmienia się 1 maja", () => {
    assert.deepEqual(["2026-12-28", "2027-04-30", "2027-05-01"].map(L.cykl), [2026, 2026, 2027]);
});

test("filtr roczny: tylko „ok”, bez drugiej klasy akcji; do AI wszystkie od 10 mld", () => {
    const rows = [usa("A", { ro: { s: "ok", jp: 85 } }), usa("B", { ro: { s: "ok", jp: 95 } }), usa("C", { ro: { s: "nie_dokupuj", jp: 99 } }), usa("D", { mc: 5e9 }), usa("B2", { n: "B Inc", mc: 4e10 }), usa("E", { ro: undefined })];
    assert.deepEqual(L.filtr(rows, "USA").map((r) => r.t), ["B", "D", "A"]);
    assert.deepEqual(L.doAI(rows, "USA").map((r) => r.t), ["B", "A"]);
    assert.equal(L.doAI(Array.from({ length: 60 }, (_, i) => usa("S" + i)), "USA").length, 60);
    assert.equal(L.doAI([gpw("X")], "GPW").length, 1);
});

test("lista: bez limitu spółek, migawka z dnia wyboru, usunięcie zostawia ślad", () => {
    const w = dane(["A", "B", "C", "D", "E", "F"].map((t) => usa(t)), [gpw("X")]);
    let s = lista(w, ["USA:A", "USA:B", "USA:C", "USA:D", "USA:E", "GPW:X"]);
    assert.equal(L.aktywne(s).length, 6);
    assert.equal(L.aktywne(L.zmienListe(s, "USA:F", {}, w, DZIS)).length, 7);
    assert.deepEqual([s.kto["USA:A"].r, s.kto["USA:A"].jp, s.kto["USA:A"].kurs, s.kto["USA:A"].powod, s.kto["USA:A"].st, s.cykl], ["2025-12-31", 90, 100, "bo USA:A", "ok", 2026]);
    s = L.usun(s, "USA:A", DZIS);
    assert.equal(L.aktywne(s).length, 5);
    assert.ok(s.kto["USA:A"].usun);
    s = L.zmienListe(s, "USA:F", {}, w, DZIS);
    assert.throws(() => L.zmienListe(null, "USA:Q", {}, dane([usa("Q", { ro: { s: "sprawdz" } })]), DZIS), /dobrego raportu/);   // ponowne dodanie nie kasuje czerwonego światła
    assert.ok(L.aktywne(s).some((x) => x.id === "USA:F"));
});

test("miesiąc: najmniejsza pozycja w zł wygrywa, wycena nie ma znaczenia", () => {
    const w = dane([usa("A"), usa("B"), usa("C", { oz: -0.5 })], [gpw("X")]), s = lista(w, ["USA:A", "USA:B", "USA:C", "GPW:X"]);
    const poz = [{ t: "A", market: "USA", shares: 1 }, { t: "B", market: "USA", shares: 2 }, { t: "X", market: "GPW", shares: 9 }];   // 400, 800, 450 zł
    const x = m(s, w, poz);
    assert.equal(x.wybor.id, "USA:C");
    assert.equal(x.reszta[0].wartosc, 400);
    assert.deepEqual(x.reszta.map((r) => [r.id, r.kod]), [["USA:A", "kolejna"], ["USA:B", "kolejna"]]);
    assert.deepEqual([g(s, w, poz).wybor.id, g(s, w, poz).wybor.wartosc], ["GPW:X", 450]);
});

test("remis: wyżej w analizie AI, potem lepszy raport; rynki niezależne", () => {
    const jp = (x) => ({ ro: { r: "2025-12-31", s: "ok", jp: x } });
    const w = dane([usa("A", jp(85)), usa("B", jp(95)), usa("Z")], [gpw("X"), gpw("Y")]);
    const s = lista(w, ["USA:A", "USA:B", "GPW:X", "GPW:Y"]);
    assert.equal(m(s, w).wybor.id, "USA:B");
    s.kand.USA = { data: "2026-12-28", lista: [{ t: "Z", k: "ryzyko" }, { t: "A", k: "" }, { t: "B", k: "" }] };
    s.kand.GPW = { data: "2026-12-28", lista: [{ t: "Y" }, { t: "X" }] };
    const x = m(s, w);
    assert.deepEqual([x.wybor.id, x.wybor.ai, x.wybor.tekst], ["USA:A", 1, "jakość raportu 85/100; 1. miejsce w analizie AI; P/E brak, P/S brak (mediana z 3 lat: brak)"]);
    assert.equal(g(s, w).wybor.id, "GPW:Y");
});

test("nikt się nie nadaje → ETF; brak danych spółki i stare dane mają swój powód", () => {
    const w = dane([usa("A"), usa("B")], [gpw("X")]), s = lista(w, ["USA:A", "USA:B", "GPW:X"]);
    s.kto["USA:A"].st = "nie_dokupuj";
    const po = L.wstrzymaj(s, "GPW:X", "pozew", DZIS), w2 = dane([usa("A")], [gpw("X")]);
    assert.deepEqual([m(po, w2).powod, m(po, w2).reszta.map((r) => r.kod), g(po, w2).powod, g(po, w2).reszta[0].kod], ["etf", ["status", "brak"], "etf", "weto"]);
    const stareG = dane([usa("A"), usa("B")], [], { GPW: { data: "2026-11-01", rows: [gpw("X")] } });
    assert.deepEqual([m(s, stareG).wybor.id, g(s, stareG).powod], ["USA:B", "stare"]);
    assert.equal(m(s, w, [], "2027-03-15").powod, "stare");
    assert.equal(m(null, w).powod, "lista");
    assert.equal(m(s, dane()).powod, "stare");            // dane się nie wczytały — to nie jest „kup ETF”
});

test("weto działa tylko w swoim miesiącu i przepuszcza następną", () => {
    const w = dane([usa("A", { ro: { r: "2025-12-31", s: "ok", jp: 95 } }), usa("B")]);
    const s = L.wstrzymaj(lista(w, ["USA:A", "USA:B"]), "USA:A", "śledztwo SEC", DZIS);
    assert.equal(m(s, w).wybor.id, "USA:B");
    assert.match(m(s, w).reszta[0].tekst, /śledztwo SEC/);
    const luty = dane([], [], { USA: { data: "2027-01-30", rows: w.USA.rows } });
    assert.equal(m(s, luty, [], "2027-02-02").wybor.id, "USA:A");
});

test("zakup: dopisuje do portfela ze średnią ceną i zamyka miesiąc; pominięcie też", () => {
    const w = dane([usa("A")]), s0 = lista(w, ["USA:A"]);
    const k1 = L.kup(s0, { pozycje: [{ t: "A", market: "USA", shares: 1, cost: 100, thesis: "moja" }] }, "USA:A", 3, 120, DZIS);
    assert.deepEqual(k1.portfel.pozycje[0], { t: "A", market: "USA", shares: 4, cost: 115, thesis: "moja" });
    assert.equal(m(k1.stan, w).powod, "zamkniety");
    assert.equal(k1.stan.zakupy.length, 1);
    const k2 = L.kup(s0, { pozycje: [] }, "USA:A", 3, 120, DZIS);
    assert.equal(k2.portfel.pozycje[0].thesis, "bo USA:A");
    assert.throws(() => L.kup(s0, { pozycje: [] }, "USA:A", 0, 120, DZIS), /liczbę akcji/);
    assert.equal(m(L.pomin(s0, DZIS, "USA"), w).powod, "zamkniety");
    assert.equal(m(L.cofnijPominiecie(L.pomin(s0, DZIS, "USA"), DZIS, "USA"), w).wybor.id, "USA:A");
    assert.equal(m(L.cofnijWeto(L.wstrzymaj(s0, "USA:A", "x", DZIS), DZIS, "USA:A"), w).wybor.id, "USA:A");
    assert.equal(m(L.cofnijPominiecie(k1.stan, DZIS, "USA"), w).powod, "zamkniety");   // zakupu nie cofamy
    assert.equal(s0.zakupy.length, 0);                      // stan wejściowy bez zmian
});

test("przegląd: od maja, światła, brak raportu = czekamy", () => {
    const w0 = dane(["A", "B", "C", "D", "E"].map((t) => usa(t))), s = lista(w0, ["USA:A", "USA:B", "USA:C", "USA:D", "USA:E"]);
    const r = (st, o) => ({ ro: Object.assign({ r: "2026-12-31", s: st, jp: 90 }, o) });
    const w = dane([usa("A", r("ok")), usa("B", r("nie_dokupuj")), usa("C", r("sprawdz", { jp: 40 })), usa("D", r("nie_dokupuj", { f: ["dlug"] })), usa("E")]);
    assert.equal(L.przeglad(s, w, "2027-04-30").potrzebny, false);
    const p = L.przeglad(s, w, "2027-05-02");
    assert.equal(p.potrzebny, true);
    assert.deepEqual(p.pozycje.map((x) => x.swiatlo), ["ok", "nie_dokupuj", "sprawdz", "nie_dokupuj", "czeka"]);
    const s2 = L.zatwierdzPrzeglad(s, w, "2027-05-02");
    assert.deepEqual([s2.cykl, s2.kto["USA:A"].r, s2.kto["USA:C"].st, s2.kto["USA:E"].r, s2.kto["USA:E"].st], [2027, "2026-12-31", "sprawdz", "2025-12-31", "ok"]);
    assert.equal(s2.kto["USA:C"].jp0, 90);                  // jakość z dnia wyboru zostaje do porównania
    assert.equal(L.przeglad(s2, w, "2027-05-03").potrzebny, false);
    const w2 = dane([usa("E", r("ok"))]);                    // spóźniony raport przyszedł w sierpniu
    const p2 = L.przeglad(s2, w2, "2027-08-10");
    assert.deepEqual([p2.potrzebny, p2.pozycje.map((x) => x.id)], [true, ["USA:E"]]);
    const maj = dane([usa("A"), usa("B"), usa("C"), usa("D"), usa("E")], [], { USA: { data: "2027-05-01", rows: ["A", "B", "C", "D", "E"].map((t) => usa(t)) } });
    const x = m(s2, maj, [], "2027-05-05");
    assert.deepEqual(x.reszta.filter((q) => q.kod === "status").map((q) => q.id), ["USA:B", "USA:C", "USA:D"]);
});

test("wynik zakupów obok S&P 500 od tych samych dni, ważony kwotą", () => {
    const w = dane([usa("A", { cena: 120 })], [gpw("X", { cena: 50 })]);
    const stan = { zakupy: [{ uid: "1", id: "USA:A", data: "2026-01-08", shares: 1, cena: 100 }, { uid: "2", id: "GPW:X", data: "2026-01-08", shares: 8, cena: 50 }] };
    const r = L.wynik(stan, w, { d: ["2026-01-05", "2026-01-12", "2026-12-21"], c: [100, 105, 110] }, 4);
    assert.ok(Math.abs(r.moje - 0.1) < 1e-9 && Math.abs(r.sp - 0.1) < 1e-9);
    assert.equal(r.n, 2);
    assert.equal(L.wynik({ zakupy: [] }, w, {}, 4), null);
});

test("prompty i odpowiedzi AI: spoza listy i ponad 20 odrzucone, weto czytane ostrożnie", () => {
    const rows = Array.from({ length: 25 }, (_, i) => usa("S" + i));
    const p = L.promptRoczny(rows, "USA", DZIS);
    assert.match(p, /S11/); assert.match(p, /"kandydaci"/);
    const odp = "Oto wynik:\n```json\n" + JSON.stringify({ decyzja: "lista", kandydaci: [{ ticker: "OBCA", powod: "x" }, { ticker: "s1", powod: "fosa" }, { ticker: "S1", powod: "drugi raz" }].concat(rows.map((r) => ({ ticker: r.t, powod: "p" }))) }) + "\n```";
    const k = L.czytajOdpowiedz(odp, rows).lista;
    assert.equal(k.length, 20);
    assert.deepEqual([k[0].t, k[0].powod], ["S1", "fosa"]);
    assert.throws(() => L.czytajOdpowiedz("nic", rows).lista, /JSON/);
    assert.throws(() => L.czytajOdpowiedz('{"decyzja":"lista","kandydaci":[{"ticker":"OBCA"}]}', rows).lista, /żadnej spółki/);
    assert.match(L.promptWeto({ t: "A", n: "A Inc", powod: "fosa", market: "USA" }, DZIS), /bez zmian/);
    assert.equal(L.czytajWeto('{"decyzja":"bez zmian","powod":"ok"}').wstrzymaj, false);
    assert.equal(L.czytajWeto('{"decyzja":"Wstrzymaj","powod":"pozew"}').wstrzymaj, true);
    assert.throws(() => L.czytajWeto('{"decyzja":"bez zmian | wstrzymaj"}'), /decyzj/);
});

test("synchronizacja: nowsza zmiana wygrywa, usunięta nie wraca, zakupy z obu bez powtórek", () => {
    const w = dane([usa("A"), usa("B")]);
    const a = lista(w, ["USA:A"]), b = L.usun(a, "USA:A", "2027-01-02");
    const razem = L.polacz(b, a);
    assert.equal(L.aktywne(razem).length, 0);
    const k = L.kup(a, { pozycje: [] }, "USA:A", 1, 100, DZIS).stan;
    const p = L.polacz(k, L.polacz(a, k));
    assert.equal(p.zakupy.length, 1);
    assert.ok(p.miesiace["2027-01:USA"]);
    assert.deepEqual(L.polacz(a, null).kto, a.kto);
});

test("ranking i prompt: bez kursu, wyceny i flag; AI dzieli na części", () => {
    const zla = usa("NVDA", { r6: -0.3, oz: -0.05, ro: { r: "2025-12-31", s: "ok", jp: 94, f: ["beneish"], w: [0.68, 0.97] } });
    assert.deepEqual(L.doAI([zla], "USA").map((r) => r.t), ["NVDA"]);
    const p = L.promptRoczny([zla], "USA", DZIS);
    for (const x of [/jakość 94/, /SEC/, /przewag/, /analityk/i, /Nie podawaj cen docelowych/, /"pkt"/]) assert.match(p, x);
    assert.doesNotMatch(p, /beneish|flag/);
    assert.match(L.promptRoczny([gpw("X")], "GPW", DZIS), /z mojej książki/);
    const k = L.czytajOdpowiedz(JSON.stringify({ decyzja: "lista", kandydaci: [{ ticker: "NVDA", czesc: "Ryzykowna", analitycy: "kupuj", zarzad: "dobry", przewaga: "CUDA" }] }), [zla]).lista[0];
    assert.deepEqual([k.k, k.analitycy, k.zarzad, k.przewaga], ["ryzyko", "kupuj", "dobry", "CUDA"]);
    assert.equal(L.czytajOdpowiedz('{"decyzja":"lista","kandydaci":[{"ticker":"NVDA"}]}', [zla]).lista[0].k, "");
});

test("części są rozdzielne: ryzykowna nie wchodzi do spółki miesiąca ani przeglądu", () => {
    const w = dane([usa("A"), usa("H"), usa("S", { ro: { s: "nie_dokupuj", jp: 70 } })]);
    let s = L.zmienListe(null, "USA:H", { k: "ryzyko", powod: "hit" }, w, DZIS);
    assert.equal(s.cykl, null);                                   // cykl roczny zaczyna dopiero część stabilna
    assert.equal(m(s, w).powod, "lista");
    s = L.zmienListe(s, "USA:A", {}, w, DZIS);
    assert.deepEqual([L.aktywne(s).map((x) => x.id), L.ryzykowne(s).map((x) => x.id)], [["USA:A"], ["USA:H"]]);
    assert.equal(m(s, w).wybor.id, "USA:A");
    assert.equal(m(s, w).reszta.length, 0);
    assert.deepEqual(L.przeglad(s, w, "2027-05-02").pozycje.map((x) => x.id), ["USA:A"]);
    assert.throws(() => L.zmienListe(s, "USA:A", { k: "ryzyko" }, w, DZIS), /części stabilnej/);
    assert.throws(() => L.zmienListe(s, "USA:H", {}, w, DZIS), /części ryzykownej/);
    assert.throws(() => L.zmienListe(s, "USA:S", { k: "ryzyko" }, w, DZIS), /dobrego raportu/);
});

test("ryzykowna: stan z raportu, a nie z kursu; udział w portfelu; zakup nie zamyka miesiąca", () => {
    const w0 = dane(["A", "B", "C", "D", "E"].map((t) => usa(t)));
    let s = L.zmienListe(null, "USA:A", {}, w0, DZIS);
    ["B", "C", "D", "E"].forEach((t) => { s = L.zmienListe(s, "USA:" + t, { k: "ryzyko" }, w0, DZIS); });
    const w = dane([usa("A"), usa("B"), usa("C", { r6: -0.5 }), usa("D", { ro: { s: "sprawdz", jp: 40 } })]);
    const r = (poz) => L.ryzyko({ stan: s, wiersze: w, portfel: { pozycje: poz }, usdpln: 4, dzis: DZIS });
    const x = r([{ t: "A", market: "USA", shares: 3 }, { t: "B", market: "USA", shares: 1 }]);
    assert.deepEqual(x.pozycje.map((p) => p.kod), ["dziala", "dziala", "zly_raport", "brak"]);
    assert.equal(x.udzial, 0.25);
    assert.equal(r([]).udzial, null);
    assert.equal(L.ryzyko({ stan: s, wiersze: w, portfel: null, usdpln: 4, dzis: "2027-03-20" }).pozycje[0].kod, "stare");
    const k = L.kup(s, { pozycje: [] }, "USA:B", 2, 100, DZIS);
    assert.equal(m(k.stan, w).wybor.id, "USA:A");
    assert.equal(k.stan.zakupy[0].k, "ryzyko");
    const sp = { d: ["2027-01-04"], c: [100] };
    assert.equal(L.wynik(k.stan, w, sp, 4), null);                 // wynik części stabilnej osobno
    assert.equal(L.wynik(k.stan, w, sp, 4, "ryzyko").n, 1);
});

test("odpowiedź AI: nowy model zastępuje starą, usunięta nie wraca z drugiego urządzenia, wybór zostaje", async () => {
    const rows = [usa("A"), usa("B")], w = dane(rows), odp = (model, ...t) => JSON.stringify({ decyzja: "lista", model, kandydaci: t.map((x) => ({ ticker: x, powod: model + " " + x })) });
    let s = L.zapiszOdpowiedz(null, "USA", odp("Model 1", "A", "B"), rows, DZIS);
    s = L.zmienListe(s, "USA:A", s.kand.USA.lista[0], w, DZIS);
    await czekaj(5);
    const s2 = L.zapiszOdpowiedz(s, "USA", odp("Model 2", "A"), rows, DZIS);
    assert.deepEqual([s2.kand.USA.model, s2.kand.USA.lista.length, s2.kto["USA:A"].powod], ["Model 2", 1, "Model 2 A"]);
    assert.throws(() => L.zapiszOdpowiedz(s2, "USA", "nic", rows, DZIS), /JSON/);
    await czekaj(5);
    const u = L.usunOdpowiedz(s2, "USA", DZIS);
    assert.deepEqual([u.kand.USA.lista, L.aktywne(u).map((x) => x.id)], [[], ["USA:A"]]);
    for (const x of [L.polacz(u, s2), L.polacz(s2, u)]) assert.equal(x.kand.USA.lista.length, 0);
    const stara = { kand: { USA: { data: DZIS, lista: [{ t: "B" }] } } };          // zapis sprzed znacznika czasu
    assert.equal(L.polacz(u, stara).kand.USA.lista.length, 0);
    assert.match(L.promptRoczny(rows, "USA", DZIS), /"model"/);
});

test("USA i GPW osobno: zakup i pominięcie zamykają tylko swój rynek; stare wpisy czytane", () => {
    const w = dane([usa("A"), usa("B"), usa("C")], [gpw("X"), gpw("Y")]), s = lista(w, ["USA:A", "USA:B", "USA:C", "GPW:X", "GPW:Y"]);
    s.kand.USA = { data: DZIS, lista: [{ t: "C" }, { t: "A" }, { t: "B" }] };
    s.kto["USA:B"].st = "nie_dokupuj";
    const x = m(s, w);
    assert.deepEqual([x.wybor].concat(x.reszta).map((q) => [q.t, q.nr]), [["C", 1], ["A", 2], ["B", undefined]]);
    const k = L.kup(s, { pozycje: [] }, "USA:C", 1, 100, DZIS);
    assert.deepEqual([m(k.stan, w, k.portfel.pozycje).powod, m(k.stan, w, k.portfel.pozycje).reszta[0].t, g(k.stan, w).wybor.t], ["zamkniety", "A", "X"]);
    assert.deepEqual([g(L.pomin(s, DZIS, "GPW"), w).powod, m(L.pomin(s, DZIS, "GPW"), w).wybor.t], ["zamkniety", "C"]);
    const stary = (v) => Object.assign({}, s, { miesiace: { "2027-01": v } });
    assert.deepEqual([m(stary({ s: "kupione", id: "USA:C" }), w).powod, g(stary({ s: "kupione", id: "USA:C" }), w).wybor.t], ["zamkniety", "X"]);
    assert.deepEqual([m(stary({ s: "pominiety" }), w).powod, g(stary({ s: "pominiety" }), w).powod], ["zamkniety", "zamkniety"]);
    assert.equal(m(L.cofnijPominiecie(stary({ s: "pominiety" }), DZIS, "USA"), w).wybor.t, "C");
    assert.equal(g(lista(w, ["USA:A"]), w).powod, "lista");
});

test("cena po AI: odpada tylko skrajnie droga; brak danych nie blokuje", () => {
    const d = (...cs) => L.cena({ cs }).drogo;
    assert.deepEqual([d(60, 5, 5), d(60.1, 5, 5), d(20, 7.4, 5), d(20, 7.5, 5), d(null, 7.5, 5), d(null, 7.5, null), d(null, null, null)], [false, true, false, true, true, false, false]);
    assert.deepEqual([L.cena({}).drogo, L.cena({}).brak, L.cena({ cs: [20, null, null] }).brak], [false, true, false]);
    assert.match(L.cena({ cs: [190.87, 9, 5] }).tekst, /bardzo wysokie P\/E i P\/S dużo powyżej mediany: P\/E 191, P\/S 9 \(mediana z 3 lat: 5\)/);
    const w = dane([usa("A", { cs: [80, 5, 5] }), usa("B", { cs: [20, 5, 5] })]), s = lista(w, ["USA:A", "USA:B"]);
    s.kand.USA = { data: DZIS, lista: [{ t: "A" }, { t: "B" }] };
    const x = m(s, w);
    assert.deepEqual([x.wybor.t, x.reszta[0].kod], ["B", "drogo"]);
    assert.equal(m(lista(w, ["USA:A"]), w).powod, "etf");
    assert.deepEqual(L.doAI(w.USA.rows, "USA").length, 2);                 // ranking i prompt nie patrzą na cenę
    const r = L.zmienListe(null, "USA:A", { k: "ryzyko" }, w, DZIS);
    assert.equal(L.ryzyko({ stan: r, wiersze: w, portfel: null, usdpln: 4, dzis: DZIS }).pozycje[0].kod, "drogo");
});

test("prompt dla każdego modelu: AI punktuje według tabeli, wybór i kolejność liczy strona", () => {
    const rows = Array.from({ length: 40 }, (_, i) => usa("S" + i, { i: "B" + i }));
    const p = L.promptRoczny(rows, "USA", DZIS), g19 = L.promptRoczny(rows.slice(0, 19), "GPW", DZIS);
    for (const x of [/dokładnie 30 spółek/, /od numeru 1 do 40/, /brak internetu/, /wszystkie 30 /, /4\. Podaj/]) assert.match(p, x);
    assert.match(g19, /wszystkie spółki z listy \(19\)/); assert.match(g19, /3\. Podaj w odpowiedzi wszystkie 19 /);
    const K = ["przewaga", "przyszlosc", "odpornosc", "powtarzalnosc", "zarzad", "niezaleznosc"];
    const k = (ticker, pkt, x) => Object.assign({ ticker, powod: "p" }, Object.fromEntries(K.map((q, i) => [q, { pkt: pkt[i] === "-" ? undefined : +pkt[i], dowod: "d " + q }])), x);
    const czytaj = (l, r = rows) => L.czytajOdpowiedz(JSON.stringify({ decyzja: "lista", kandydaci: l }), r);
    const o = czytaj([k("S9", "222111"), k("S3", "222220"), k("S8", "122222"), k("S5", "221112"), k("S1", "222222"), k("S7", "212222"), k("S6", "222202"), k("S4", "2222-2"), k("S2", "022222"), k("S0", "221211", { czesc: "ryzykowna" })]);
    assert.deepEqual(o.lista.map((x) => [x.t, x.k, x.suma]), [["S1", "", 12], ["S7", "", 11], ["S0", "", 9], ["S5", "", 9], ["S9", "", 9], ["S8", "ryzyko", 11], ["S3", "ryzyko", 10]]);
    assert.deepEqual([o.reszta.map((x) => x.t), o.ocenionych, o.lista[0].przewaga], [["S4", "S6", "S2"], 10, "d przewaga"]);
    const odwrotnie = czytaj(["S1", "S5", "S0"].map((t) => k(t, "222222")).reverse());
    assert.deepEqual(odwrotnie.lista.map((x) => x.t), ["S0", "S1", "S5"]);                 // kolejność podana przez AI nic nie zmienia
    assert.equal(czytaj(rows.map((r) => k(r.t, "222222"))).lista.length, 14);
    assert.equal(czytaj(rows.map((r) => k(r.t, "222222")), rows.map((r) => Object.assign({}, r, { i: "Software" }))).lista.length, 4);
    assert.throws(() => L.czytajOdpowiedz('{"decyzja": "brak internetu"}', rows), /internetu/);
    const z = L.zapiszOdpowiedz(null, "USA", JSON.stringify({ decyzja: "lista", kandydaci: [k("S1", "000000")] }), rows, DZIS).kand.USA;
    assert.deepEqual([z.lista, z.reszta, z.ocenionych, z.zadanych], [[], [{ t: "S1", suma: 0 }], 1, 30]);
});
