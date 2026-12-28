"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const L = require("../../docs/js/lista.js");

const usa = (t, o) => Object.assign({ t, n: t + " Inc", s: "Tech", mc: 5e10, cena: 100, oz: 0.12, jp: 90, ro: { r: "2025-12-31", s: "ok", jp: 90, f: [] } }, o);
const gpw = (t, o) => Object.assign({ t, n: t + " SA", s: "Tech", mc: 1e9, cena: 50, et: "odpowiednio", wz: 0.15, cz: 15, ro: { r: "2025-12-31", s: "ok" } }, o);
const dane = (u, g, o) => Object.assign({ USA: { data: "2026-12-26", rows: u || [] }, GPW: { data: "2026-12-26", rows: g || [] } }, o);
const DZIS = "2027-01-05";
const lista = (w, kto, dzis = "2026-12-28") => kto.reduce((s, id) => L.zmienListe(s, id, { powod: "bo " + id }, w, dzis), null);
const m = (stan, wiersze, pozycje = [], dzis = DZIS) => L.miesiac({ stan, wiersze, portfel: { pozycje }, usdpln: 4, dzis });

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

test("miesiąc: najmniejsza pozycja w zł wygrywa, drogie odpadają z powodem", () => {
    const w = dane([usa("A"), usa("B"), usa("C", { oz: 0.0999 })], [gpw("X")]), s = lista(w, ["USA:A", "USA:B", "USA:C", "GPW:X"]);
    const poz = [{ t: "A", market: "USA", shares: 1 }, { t: "B", market: "USA", shares: 2 }, { t: "X", market: "GPW", shares: 9 }];   // 400, 800, 450 zł
    const x = m(s, w, poz);
    assert.equal(x.wybor.id, "USA:A");
    assert.equal(x.wybor.wartosc, 400);
    assert.deepEqual(x.reszta.map((r) => [r.id, r.kod]), [["GPW:X", "kolejna"], ["USA:B", "kolejna"], ["USA:C", "drogo"]]);
});

test("remis: w rynku lepsza wycena, między rynkami mniejszy udział rynku, potem USA", () => {
    const w = dane([usa("A", { oz: 0.11 }), usa("B", { oz: 0.2 }), usa("Z")], [gpw("X", { cz: 15 }), gpw("Y", { cz: 9 })]);
    const s = lista(w, ["USA:A", "USA:B", "GPW:X", "GPW:Y"]);
    assert.equal(m(s, w).wybor.id, "USA:B");
    assert.equal(m(s, w, [{ t: "Z", market: "USA", shares: 1 }]).wybor.id, "GPW:Y");
});

test("granica ceny: 10 % przechodzi, brak wyceny nie; GPW od „odpowiednio”", () => {
    assert.deepEqual([usa("A", { oz: 0.1 }), usa("A", { oz: null }), usa("A", { oz: 0.09999 })].map((r) => L.cena(r, "USA").ok), [true, false, false]);
    assert.deepEqual(["bardzo_tanio", "atrakcyjnie", "odpowiednio", "raczej_drogo", "drogo", null].map((et) => L.cena(gpw("X", { et }), "GPW").ok), [true, true, true, false, false, false]);
});

test("nikt nie przechodzi → ETF; brak danych spółki i stare dane mają swój powód", () => {
    const w = dane([usa("A", { oz: 0.05 }), usa("B")], [gpw("X")]), s = lista(w, ["USA:A", "USA:B", "GPW:X"]);
    const bez = m(s, dane([usa("A", { oz: 0.05 })], [gpw("X", { et: "drogo" })]));
    assert.deepEqual([bez.wybor, bez.powod], [null, "etf"]);
    assert.equal(bez.reszta.find((r) => r.id === "USA:B").kod, "brak");
    const stareG = m(s, dane([usa("A", { oz: 0.05 }), usa("B")], [gpw("X")], { GPW: { data: "2026-11-01", rows: [gpw("X")] } }));
    assert.equal(stareG.wybor.id, "USA:B");
    assert.equal(stareG.reszta.find((r) => r.id === "GPW:X").kod, "stare");
    assert.equal(m(s, w, [], "2027-03-15").powod, "stare");
    assert.equal(m(null, w).powod, "lista");
    assert.equal(m(s, dane()).powod, "stare");            // dane się nie wczytały — to nie jest „kup ETF”
});

test("weto działa tylko w swoim miesiącu i przepuszcza następną", () => {
    const w = dane([usa("A", { oz: 0.2 }), usa("B")]);
    const s = L.wstrzymaj(lista(w, ["USA:A", "USA:B"]), "USA:A", "śledztwo SEC", DZIS);
    assert.equal(m(s, w).wybor.id, "USA:B");
    assert.match(m(s, w).reszta[0].tekst, /śledztwo SEC/);
    const luty = dane([usa("A", { oz: 0.2 }), usa("B")], [], { USA: { data: "2027-01-30", rows: w.USA.rows } });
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
    assert.equal(m(L.pomin(s0, DZIS), w).powod, "zamkniety");
    assert.equal(m(L.cofnij(L.pomin(s0, DZIS), DZIS), w).wybor.id, "USA:A");
    assert.equal(m(L.cofnij(L.wstrzymaj(s0, "USA:A", "x", DZIS), DZIS, "USA:A"), w).wybor.id, "USA:A");
    assert.equal(m(L.cofnij(k1.stan, DZIS), w).powod, "zamkniety");   // zakupu nie cofamy
    assert.equal(s0.zakupy.length, 0);                      // stan wejściowy bez zmian
});

test("przegląd: od maja, światła, nowa flaga = czerwone, brak raportu = czekamy", () => {
    const w0 = dane(["A", "B", "C", "D", "E"].map((t) => usa(t))), s = lista(w0, ["USA:A", "USA:B", "USA:C", "USA:D", "USA:E"]);
    const r = (st, o) => ({ ro: Object.assign({ r: "2026-12-31", s: st, jp: 90, f: [] }, o) });
    const w = dane([usa("A", r("ok")), usa("B", r("nie_dokupuj")), usa("C", r("sprawdz", { jp: 40 })), usa("D", r("nie_dokupuj", { f: ["dlug"] })), usa("E")]);
    assert.equal(L.przeglad(s, w, "2027-04-30").potrzebny, false);
    const p = L.przeglad(s, w, "2027-05-02");
    assert.equal(p.potrzebny, true);
    assert.deepEqual(p.pozycje.map((x) => x.swiatlo), ["ok", "nie_dokupuj", "sprawdz", "sprawdz", "czeka"]);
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

test("prompty i odpowiedzi AI: spoza listy i ponad 15 odrzucone, weto czytane ostrożnie", () => {
    const rows = Array.from({ length: 20 }, (_, i) => usa("S" + i));
    const p = L.promptRoczny(rows, "USA", DZIS);
    assert.match(p, /S11/); assert.match(p, /do 15/); assert.match(p, /"kandydaci"/);
    const odp = "Oto wynik:\n```json\n" + JSON.stringify({ decyzja: "lista", kandydaci: [{ ticker: "OBCA", powod: "x" }, { ticker: "s1", powod: "fosa" }, { ticker: "S1", powod: "drugi raz" }].concat(rows.map((r) => ({ ticker: r.t, powod: "p" }))) }) + "\n```";
    const k = L.czytajKandydatow(odp, rows);
    assert.equal(k.length, 15);
    assert.deepEqual([k[0].t, k[0].powod], ["S1", "fosa"]);
    assert.throws(() => L.czytajKandydatow("nic", rows), /JSON/);
    assert.throws(() => L.czytajKandydatow('{"decyzja":"lista","kandydaci":[{"ticker":"OBCA"}]}', rows), /żadnej spółki/);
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
    assert.ok(p.miesiace["2027-01"]);
    assert.deepEqual(L.polacz(a, null).kto, a.kto);
});

const hot = (t, o) => usa(t, Object.assign({ r6: 0.4, ro: { r: "2025-12-31", s: "nie_dokupuj", jp: 70, f: ["emisja"], w: [0.3, 0.2] } }, o));
const ro = (o) => ({ ro: Object.assign({ r: "2025-12-31", s: "ok", jp: 70, f: [], w: [0.3, 0.2] }, o) });

test("ryzykowna: dobry biznes, szybki wzrost, rosnący kurs; 30 najmocniejszych", () => {
    const rows = [hot("A", { r6: 0.1 }), hot("B", { r6: 0.9 }), hot("SLABY", ro({ s: "sprawdz" })), hot("BRAK", ro({ s: "brak" })), hot("WOLNY", ro({ w: [0.1499, 0.2] })), hot("EBIT", ro({ w: [0.3, 0] })), hot("NULL", ro({ w: [0.3, null] })),
        hot("SPADA", { r6: 0 }), hot("BEZKURSU", { r6: null }), hot("GRANICA", Object.assign({ r6: 0.05 }, ro({ w: [0.15, 0.01] }))), usa("X", { ro: undefined })];
    assert.deepEqual(L.koszyk(rows).map((r) => r.t), ["B", "A", "GRANICA"]);
    assert.equal(L.koszyk(Array.from({ length: 50 }, (_, i) => hot("S" + i))).length, 30);
});

test("części są rozdzielne: ryzykowna nie wchodzi do spółki miesiąca ani przeglądu", () => {
    const w = dane([usa("A"), hot("H")]);
    let s = L.zmienListe(null, "USA:H", { k: "ryzyko", powod: "hit" }, w, DZIS);
    assert.equal(s.cykl, null);                                   // cykl roczny zaczyna dopiero część stabilna
    assert.equal(m(s, w).powod, "lista");
    s = L.zmienListe(s, "USA:A", {}, w, DZIS);
    assert.deepEqual([L.aktywne(s).map((x) => x.id), L.ryzykowne(s).map((x) => x.id)], [["USA:A"], ["USA:H"]]);
    assert.equal(m(s, w).wybor.id, "USA:A");
    assert.equal(m(s, w).reszta.length, 0);
    assert.deepEqual(L.przeglad(s, w, "2027-05-02").pozycje.map((x) => x.id), ["USA:A"]);
    assert.throws(() => L.zmienListe(s, "USA:A", { k: "ryzyko" }, dane([hot("A", ro({}))]), DZIS), /części stabilnej/);
    assert.throws(() => L.zmienListe(null, "USA:A", { k: "ryzyko" }, w, DZIS), /koszyku/);
    assert.throws(() => L.zmienListe(L.zmienListe(null, "USA:Q", { k: "ryzyko" }, dane([hot("Q", ro({}))]), DZIS), "USA:Q", {}, dane([hot("Q", ro({}))]), DZIS), /części ryzykownej/);
});

test("ryzykowna: światła, udział w portfelu, zakup nie zamyka miesiąca", () => {
    const w0 = dane([usa("A"), hot("B"), hot("C"), hot("D"), hot("E")]);
    let s = L.zmienListe(null, "USA:A", {}, w0, DZIS);
    ["B", "C", "D", "E"].forEach((t) => { s = L.zmienListe(s, "USA:" + t, { k: "ryzyko" }, w0, DZIS); });
    const w = dane([usa("A"), hot("B"), hot("C", { r6: -0.01 }), hot("D", ro({ s: "sprawdz" }))]);
    const r = (poz) => L.ryzyko({ stan: s, wiersze: w, portfel: { pozycje: poz }, usdpln: 4, dzis: DZIS });
    const x = r([{ t: "A", market: "USA", shares: 3 }, { t: "B", market: "USA", shares: 1 }]);
    assert.deepEqual(x.pozycje.map((p) => p.kod), ["dziala", "slabnie", "zly_raport", "brak"]);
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

test("prompt ryzykowny: katalizator, potencjał i strata; do 8 spółek", () => {
    const rows = Array.from({ length: 12 }, (_, i) => hot("S" + i)), p = L.promptRyzyko(rows, "USA", DZIS);
    for (const x of [/S11/, /do 8/, /katalizator/, /potencjal/, /możliwa_strata|mozliwa_strata/, /emisja/, /6 miesięcy/]) assert.match(p, x);
    const k = L.czytajKandydatow(JSON.stringify({ decyzja: "lista", kandydaci: rows.map((r) => ({ ticker: r.t, powod: "p", katalizator: "k", potencjal: "x2", mozliwa_strata: "−50 %" })) }), rows, 8);
    assert.equal(k.length, 8);
    assert.deepEqual([k[0].katalizator, k[0].potencjal, k[0].strata], ["k", "x2", "−50 %"]);
});
