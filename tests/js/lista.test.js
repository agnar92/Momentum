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
    assert.deepEqual([x.wybor.id, x.wybor.ai, x.wybor.tekst], ["USA:A", 1, "jakość raportu 85/100; 1. miejsce w analizie AI; P/E brak; P/S brak"]);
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
    for (const x of [/NVDA/, /przewag/, /analityk/i, /Nie podawaj cen docelowych/, /"odp"/]) assert.match(p, x);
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

test("odpowiedź AI: ponowna ocena zastępuje starą, usunięta nie wraca z drugiego urządzenia, wybór zostaje", async () => {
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

test("cena po AI: tylko wobec własnej mediany, dobry moment ma pierwszeństwo, brak danych nie blokuje", () => {
    const d = (...cs) => L.cena({ cs }).stan;                               // [P/E, P/S, mediana P/S, mediana P/E]
    assert.deepEqual([d(20, 5, 5, 25), d(137, 69, 74, 264), d(26, 6, 5, 25), d(20, 6, 5, 25), d(null, 4, 5, 25), d(null, 6, 5, null), d(20, 5, null, null), L.cena({}).stan],
        ["dobry", "dobry", "drogo", "mieszany", "dobry", "drogo", "brak", "brak"]);
    assert.equal(L.cena({ cs: [24.3, 10, 12.4, 34.5] }).tekst, "P/E 24, zwykle 35 (−30%); P/S 10, zwykle 12 (−19%)");
    assert.equal(L.cena({ cs: [null, 5, 5, null] }).tekst, "P/E brak; P/S 5, zwykle 5 (tyle samo)");
    const w = dane([usa("A", { cs: [30, 6, 5, 25] }), usa("B", { cs: [20, 6, 5, 25] }), usa("C", { cs: [20, 4, 5, 25] })]), s = lista(w, ["USA:A", "USA:B", "USA:C"]);
    s.kand.USA = { data: DZIS, lista: [{ t: "A" }, { t: "B" }, { t: "C" }] };
    const x = m(s, w, [{ t: "C", market: "USA", shares: 5 }]);
    assert.deepEqual([x.wybor.t, x.reszta.map((r) => [r.t, r.nr, r.kod])], ["C", [["B", 2, "kolejna"], ["A", undefined, "drogo"]]]);
    assert.equal(m(lista(w, ["USA:A"]), w).powod, "etf");
    assert.equal(L.doAI(w.USA.rows, "USA").length, 3);                     // ranking i prompt nie patrzą na cenę
    const r = L.zmienListe(null, "USA:A", { k: "ryzyko" }, w, DZIS);
    assert.equal(L.ryzyko({ stan: r, wiersze: w, portfel: null, usdpln: 4, dzis: DZIS }).pozycje[0].kod, "drogo");
});

test("prompt dla każdego modelu: AI odpowiada tak / nie, część i kolejność liczy strona", () => {
    const wiersz = (t, spr, jp, w) => usa(t, { ro: { r: "2025-12-31", s: "ok", jp, w: [w == null ? 0.1 : w, 0.1], t: spr } });
    const s = (t) => L.sprawdziany({ ro: { t } });
    assert.deepEqual([s("tttttt").stabilna, s("nttttt").stabilna, s("tntbnn").stabilna, s("nntttt").stabilna, s("ttnttt").stabilna, s("ttbttt").stabilna, s("tttntt").stabilna, s().stabilna], [true, true, true, false, false, false, false, false]);
    assert.deepEqual([s("tnbttn").tak, s("tnbttn").nie, s("tnbttn").z], [3, 2, 5]);
    const rows = [wiersz("A", "nttttt", 99), wiersz("B", "tttttt", 85), wiersz("C", "tbttbb", 90), wiersz("D", "nnntnt", 95, 0.1), wiersz("E", "nnntnt", 81, 0.5)];
    assert.deepEqual(L.doPromptu(rows, "USA").map((r) => r.t), ["B"]);                                              // tylko 6 z 6: „nie” (A) i brak danych (C) odpadają
    const wyslane = ["C", "B", "A", "E", "D"].map((t) => rows.find((r) => r.t === t));
    assert.deepEqual(L.doPromptu(rows.concat(Array.from({ length: 40 }, (_, i) => wiersz("Z" + i, "tttttt", 91 + i / 10))), "USA").map((r) => r.t), Array.from({ length: 10 }, (_, i) => "Z" + (39 - i)));
    assert.equal(L.doPromptu(Array.from({ length: 19 }, (_, i) => gpw("G" + i)), "GPW").length, 19);                // GPW: wszystkie, które spełniają warunki z książki
    const p = L.promptRoczny(Array.from({ length: 30 }, (_, i) => usa("S" + i)), "USA", DZIS), g = L.promptRoczny([gpw("X")], "GPW", DZIS);
    for (const x of [/od numeru 1 do 30/, /brak internetu/, /wszystkie 30 w jednym JSON-ie/, /2 punkty procentowe/, /material weakness/]) assert.match(p, x);
    assert.match(g, /w jednym JSON-ie/);
    const K = ["przewaga", "udzial", "bez_zagrozenia", "czyste_sprawozdania"];
    const k = (ticker, o) => Object.assign({ ticker, powod: "p" }, Object.fromEntries(K.map((q, i) => [q, { odp: { t: "Tak", n: "nie", b: "brak danych" }[o[i]], dowod: "d " + q }])));
    const odp = (l) => JSON.stringify({ decyzja: "lista", model: "M", kandydaci: l });
    const o = L.czytajOdpowiedz(odp([k("E", "tttt"), k("A", "tbbb"), k("B", "tttt"), k("C", "tntt"), k("D", "tttn")]), wyslane, "USA");
    assert.deepEqual(o.lista.map((x) => [x.t, x.k]), [["C", "ryzyko"], ["B", ""], ["A", ""], ["E", "ryzyko"]]);
    assert.deepEqual([o.reszta, o.ocenionych, o.lista[0].przewaga], [[{ t: "D", czemu: "problem ze sprawozdaniami" }], 5, "d przewaga"]);
    assert.equal(L.czytajOdpowiedz(odp([k("A", "bttt")]), wyslane, "USA").reszta[0].czemu, "brak potwierdzonej przewagi");
    assert.equal(L.czytajOdpowiedz(odp([k("X", "tttt")]), [gpw("X")], "GPW").lista[0].k, "");                       // GPW: liczby z książki już sprawdzone
    const partie = "```json\n" + odp([k("A", "tttt")]) + "\n```\ndalej\n```json\n" + odp([k("B", "tttt")]) + "\n```";
    assert.deepEqual(L.czytajOdpowiedz(partie, wyslane, "USA").lista.map((x) => x.t), ["B", "A"]);
    assert.throws(() => L.czytajOdpowiedz(odp([k("A", "tttt")]) + '{"decyzja": "lista", "kandydaci": [{"ticker": ', wyslane, "USA"), /1 z 2 partii/);
    assert.throws(() => L.czytajOdpowiedz('{"decyzja": "brak internetu"}', wyslane, "USA"), /internetu/);
    const z = L.zapiszOdpowiedz(null, "USA", odp([k("A", "nttt")]), wyslane, DZIS).kand.USA;
    assert.deepEqual([z.lista, z.ocenionych, z.zadanych], [[], 1, 5]);
    // partie: prompt pokazuje tylko nieocenione, odpowiedzi się dopisują, ponowna ocena wygrywa
    const duzo = Array.from({ length: 60 }, (_, i) => wiersz("S" + i, "tttttt", 90)), zap = (st, model, l) => L.zapiszOdpowiedz(st, "USA", JSON.stringify({ decyzja: "lista", model, kandydaci: l }), duzo, DZIS);
    const po = (st, d) => { const p = L.postep(st, "USA", duzo, d || DZIS); return [p.ocenionych, p.nastepne.length, (p.nastepne[0] || {}).t]; };
    assert.deepEqual(po(null), [0, 25, "S0"]);
    let st = zap(null, "Grok", duzo.slice(0, 25).map((r) => k(r.t, "tttt")));
    assert.deepEqual(po(st), [25, 25, "S25"]);
    st = zap(st, "Claude", duzo.slice(25, 50).map((r) => k(r.t, "bttt")));
    assert.deepEqual([po(st), st.kand.USA.model, st.kand.USA.lista.length, st.kand.USA.reszta.length], [[50, 10, "S50"], "Grok + Claude", 25, 25]);
    st = zap(st, "Claude", [k("S0", "nttt"), k("S30", "tttt")]);
    assert.deepEqual([po(st)[0], st.kand.USA.lista[0].t, st.kand.USA.lista[24].t, st.kand.USA.reszta[0].t, st.kand.USA.model], [50, "S1", "S30", "S0", "Grok + Claude"]);
    st = zap(st, "Claude", duzo.slice(50).map((r) => k(r.t, "tttt")));
    assert.deepEqual(po(st), [60, 0, undefined]);
    assert.deepEqual(po(st, "2027-06-01"), [0, 25, "S0"]);                                 // nowy rok: od początku
    assert.deepEqual(po(L.usunOdpowiedz(st, "USA", DZIS)), [0, 25, "S0"]);
});
