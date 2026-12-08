"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const A = require("../../docs/js/awaryjny.js");
const K = require("../../docs/js/kopia.js");

const j = (o) => "```json\n" + JSON.stringify(o) + "\n```";
const lata = (f) => [2020, 2021, 2022, 2023, 2024, 2025].map((r, i) => Object.assign({ koniec: r + "-12-31" }, f(i)));
const szablon = (p) => { const od = p.indexOf("```json\n{") + 8; return JSON.parse(p.slice(od, p.indexOf("\n```", od))); };

function przejdz() {
    const s = { odp: [] };
    A.dodaj(s, j({ model: "m", etap: "start", spolki: [{ ticker: "AAA", nazwa: "A Inc", kapitalizacja_mln: 30000 }, { ticker: "bbb.us", kapitalizacja_mln: 3000 }] }), null, "2026-12-01");
    A.dodaj(s, j({ model: "m", etap: "przychody", spolki: [{ ticker: "AAA", lata: lata((i) => ({ przychody: 1000 * 1.2 ** i, akcje_mln: 100 })) }, { ticker: "BBB", lata: lata(() => ({ przychody: 1000, akcje_mln: 100 })) }] }), null, "2026-12-02");
    return s;
}

test("awaryjny: kandydaci z etapu start i ręczne, tickery znormalizowane", () => {
    const s = przejdz(); s.reczne = ["ccc"];
    assert.deepStrictEqual(A.kandydaci(s).map((k) => k.t), ["AAA", "BBB", "CCC"]);
});

test("awaryjny: lejek liczy statusy naszym silnikiem etap po etapie", () => {
    const s = przejdz();
    let lj = A.lejek(s, "USA", {});
    assert.deepStrictEqual(lj.wyniki.map((w) => [w.t, w.p.etap, w.p.s]), [["AAA", 1, "czeka"], ["BBB", 0, "odpada"]]);
    assert.strictEqual(lj.liczby[0], 1);
    assert.strictEqual(lj.czeka[1], 1);
    // paczka następnego etapu: tylko AAA, z datami końca lat z poprzedniego etapu
    const p = A.paczka(lj, 1);
    assert.deepStrictEqual(p.lista.map((x) => x.t), ["AAA"]);
    assert.strictEqual(p.lista[0].lata.length, 6);
    A.dodaj(s, j({ model: "m", etap: "ebit", spolki: [{ ticker: "AAA", lata: lata((i) => ({ ebit: 200 * 1.25 ** i, zysk_netto: 150 * 1.25 ** i })) }] }), null, "2026-12-03");
    A.dodaj(s, j({ model: "m", etap: "kapitalizacja", spolki: [{ ticker: "AAA", notowania: { data: "2026-12-05", cena: 300, kapitalizacja: 30000, akcje_mln: 100 } }] }), null, "2026-12-04");
    A.dodaj(s, j({ model: "m", etap: "wyplaty", spolki: [{ ticker: "AAA", lata: lata(() => ({ dywidendy: 50, skup_akcji: 0 })) }] }), null, "2026-12-05");
    lj = A.lejek(s, "USA", {});
    const w = lj.wyniki[0];
    assert.deepStrictEqual(w.p.k.metoda.skaner.map((c) => c.s), ["ok", "ok", "ok", "ok"]);
    assert.strictEqual(A.ETAPY[w.p.etap].id, "spelnia");   // regularny wzrost policzony sam, czeka na notowania
    A.dodaj(s, j({ model: "m", etap: "spelnia", spolki: [{ ticker: "AAA", notowania: { cena: 300, cena_9_tyg_temu: 280, cena_1_rok_temu: 220, cena_3_lata_temu: 150, cena_5_lat_temu: 100, maks_52_tyg: 310, adr_proc_teraz: 2, adr_proc_typowy_5l: 2 } }] }), null, "2026-12-06");
    lj = A.lejek(s, "USA", {});
    assert.strictEqual(lj.wyniki[0].p.k.metoda.werdykt, "spelnia");
    assert.strictEqual(A.ETAPY[lj.wyniki[0].p.etap].id, "wycena");
    // kapitalizacja z etapu kapitalizacja nie zniknęła po etapie kursu (null / brak pola nie kasuje liczby)
    assert.ok(lj.wyniki[0].p.k.metoda.skaner.find((c) => c.k === "kapitalizacja").v > 2e9);
});

test("awaryjny: ta sama odpowiedź modelu dla tego samego etapu zastępuje poprzednią", () => {
    const s = przejdz();
    const n = s.odp.length;
    A.dodaj(s, j({ model: "m", etap: "przychody", spolki: [{ ticker: "BBB", lata: lata(() => ({ przychody: 1000, akcje_mln: 100 })) }, { ticker: "AAA", lata: lata(() => ({ przychody: 1, akcje_mln: 1 })) }] }), null, "2026-12-07");
    assert.strictEqual(s.odp.length, n);
    assert.strictEqual(A.dodaj(s, "bez json", "ebit").ok, false);
    assert.strictEqual(A.dodaj(s, j({ spolki: [{ ticker: "AAA" }] }), null).ok, false);   // nie wiadomo, który etap
    assert.strictEqual(A.dodaj(s, j({ spolki: [{ ticker: "AAA" }] }), "ebit").etap, "ebit");
});

test("awaryjny: każdy prompt ma poprawny szablon JSON i listę kontrolną na końcu", () => {
    const lista = [{ t: "AAA", n: "A Inc", lata: ["2025-12-31"] }];
    const prompty = A.ETAPY.flatMap((e) => ["USA", "GPW"].map((r) => A.promptLista(e.id, r, "2026-12-08", ["XYZ"])))
        .concat(A.ETAPY.filter((e) => e.pola).flatMap((e) => ["USA", "GPW"].map((r) => A.promptEtapu(e.id, lista, r, "2026-12-08"))));
    prompty.forEach((p) => {
        const t = szablon(p);
        assert.ok(Array.isArray(t.spolki) && t.etap);
        assert.ok(p.trim().split("\n").pop().startsWith("Przed wysłaniem sprawdź"));
    });
    assert.match(A.promptEtapu("wycena", lista, "GPW", "2026-12-08"), /mln PLN/);
    assert.match(A.promptEtapu("przychody", lista, "USA", "2026-12-08"), /AAA — A Inc \(lata obrotowe kończą się: 2025-12-31\)/);
});

test("kopia: skaner awaryjny łączy odpowiedzi i tickery z obu urządzeń", () => {
    const a = { odp: [{ etap: "start", model: "m", tekst: "x" }], reczne: ["AAA"] };
    const b = { odp: [{ etap: "start", model: "m", tekst: "x" }, { etap: "ebit", model: "m", tekst: "y" }], reczne: ["BBB"] };
    const w = K.polacz({ fundamenta_awaryjny_v1: { USA: a } }, { fundamenta_awaryjny_v1: { USA: b, GPW: a } }).fundamenta_awaryjny_v1;
    assert.strictEqual(w.USA.odp.length, 2);
    assert.deepStrictEqual(w.USA.reczne, ["AAA", "BBB"]);
    assert.ok(w.GPW);
});

test("awaryjny: kandydaci z ostatnich danych (zakres) i pusta odpowiedź startowa = błąd z uwagami modelu", () => {
    const rows = [{ t: "AAA", n: "A", s: "Tech", mc: 5e9, wd: "spelnia", sk: ["ok"], kl: 1 }, { t: "BBB", n: "B", mc: 3e9, wd: "odrzuc", sk: ["nie"], kl: 0 }];
    assert.deepStrictEqual(A.zDanych(rows, "krotka").map((x) => x.t), ["AAA"]);
    assert.strictEqual(A.zDanych(rows, "wszystkie").length, 2);
    assert.strictEqual(A.zDanych(rows, "wszystkie")[0].mc, 5000);
    const s = { odp: [], baza: A.zDanych(rows, "wszystkie"), reczne: ["AAA", "CCC"] };
    assert.deepStrictEqual(A.kandydaci(s).map((k) => k.t), ["AAA", "BBB", "CCC"]);
    const w = A.dodaj(s, j({ model: "GPT", etap: "start", spolki: [], uwagi: "Potrzebny eksport CSV" }), "start");
    assert.strictEqual(w.ok, false);
    assert.match(w.blad, /eksport CSV/);
});

test("awaryjny: lista od AI do kafelka — warunki narastająco, kandydaci i zaliczone etapy", () => {
    const p = A.promptLista("spelnia", "USA", "2026-12-08", ["AAA"]);
    assert.match(p, /co najmniej 10 %/);
    assert.match(p, /2 mld USD/);
    assert.match(p, /już nie sprawdzaj \(mam je albo już odpadły\): AAA/);
    assert.match(A.promptLista("przychody", "GPW", "2026-12-08"), /co najmniej 7 %/);
    assert.strictEqual(A.warunki("spelnia", "USA").length, 6);
    assert.deepStrictEqual(Object.keys(A.polaDo("spelnia")).sort(), ["lata", "notowania", "ostatnie_12m"]);
    assert.ok(A.polaDo("spelnia").notowania.includes("cena_5_lat_temu") && A.polaDo("spelnia").lata.includes("ebit"));
    const s = { odp: [] };
    const w = A.dodaj(s, j({ model: "GPT", etap: "lista:spelnia", spolki: [{ ticker: "DDD.US", nazwa: "D Corp", notowania: { kapitalizacja: 9000 }, lata: lata(() => ({ przychody: 100, akcje_mln: 10 })) }] }), "start");
    assert.ok(w.ok && w.etap === "lista:spelnia");
    assert.deepStrictEqual(A.kandydaci(s).map((k) => [k.t, k.mc]), [["DDD", 9000]]);
    const z = A.zbierz(s, "DDD");
    assert.deepStrictEqual([...z.etapy].sort(), ["kapitalizacja", "przychody"]);   // zaliczone tylko etapy, których liczby są przy spółce
    // kandydat bez liczb czeka na paczkę pierwszego kafelka
    A.dodaj(s, j({ model: "GPT", etap: "lista:spelnia", spolki: [{ ticker: "EEE", nazwa: "E", kapitalizacja_mln: 5000, lata: [], notowania: null }] }), "start");
    const lj = A.lejek(s, "USA", {});
    const e = lj.wyniki.find((w) => w.t === "EEE");
    assert.strictEqual(e.mc, 5000);
    assert.deepStrictEqual([e.p.etap, e.p.s], [0, "czeka"]);
    assert.ok(A.paczka(lj, 0).czeka.some((x) => x.t === "EEE"));
});

test("raport: ADR ponad 10 % to roczna zmienność, nie dzienny zakres", () => {
    const R = require("../../docs/js/raport.js");
    const n = { cena: 100, adr_proc_teraz: 18, adr_proc_typowy_5l: 28.5 };
    const k = R.kursZAI(n);
    assert.ok(Math.abs(k.zm - 0.18) < 1e-9 && Math.abs(k.zm_med - 0.285) < 1e-9);
    assert.ok(R.kursZAI({ cena: 100, adr_proc_teraz: 2, adr_proc_typowy_5l: 2 }).zm > 0.15);   // prawdziwy ADR 2 % → ok. 20 % rocznie
});

test("raport: mikro-prompt jednego warunku — tylko jego pola, poprawny szablon JSON", () => {
    const R = require("../../docs/js/raport.js");
    const k = { t: "XYZ", n: "X Corp", m: {}, hist: { y: [2021, 2022, 2023, 2024, 2025, 2026].map((r, i) => [r + "-12-31", 1e9 * (i + 1), 1e8, null, null, i === 2 ? null : 2e8, 0, null, 1e8]) } };
    const b = R.brakiMikro(k, "ebit");
    assert.deepStrictEqual(b.puste.map((x) => x.rok.slice(0, 4) + x.k), ["2023ebit"]);
    assert.deepStrictEqual(R.brakiMikro(k, "przychody").puste, []);
    const p = R.promptMikro(k, "USA", "ebit", "Dynamika EBIT");
    assert.match(p, /2023-12-31: EBIT BRAK/);
    assert.match(p, /uzupełnij BRAKI/);
    assert.doesNotMatch(p, /- dywidendy:/);
    const t = JSON.parse(p.match(/```json\n([\s\S]*?)\n```/)[1]);
    assert.deepStrictEqual(Object.keys(t.dane_finansowe.lata[0]), ["koniec", "ebit", "akcje_mln", "zrodlo", "uwagi"]);
    assert.ok(p.trim().split("\n").pop().startsWith("Przed wysłaniem sprawdź"));
});

test("awaryjny: dwa kafelki — jeden prompt na paczkę zbiera liczby całej grupy", () => {
    const s = { odp: [] };
    A.dodaj(s, j({ model: "m", etap: "lista:spelnia", spolki: [{ ticker: "AAA", nazwa: "A Inc", kapitalizacja_mln: 30000, lata: [] }, { ticker: "BBB", kapitalizacja_mln: 3000, lata: [] }] }), null, "2026-12-01");
    let lj = A.lejek(s, "USA", {});
    assert.deepStrictEqual(lj.grupy.map((g) => [g.id, g.przeszlo, g.czeka, g.odpadlo]), [["metoda", 0, 2, 0], ["krotka", 0, 0, 0]]);
    const p = A.paczka(lj, "metoda");
    assert.deepStrictEqual(p.lista.map((x) => x.t), ["AAA", "BBB"]);
    const pr = A.promptEtapu("metoda", p.lista, "USA", "2026-12-08"), sz = szablon(pr);
    assert.strictEqual(sz.etap, "metoda");
    assert.deepStrictEqual(Object.keys(sz.spolki[0]).filter((k) => ["lata", "notowania", "ostatnie_12m"].includes(k)).sort(), ["lata", "notowania", "ostatnie_12m"]);
    ["przychody", "ebit", "dywidendy", "skup_akcji", "akcje_mln"].forEach((k) => assert.ok(k in sz.spolki[0].lata[0], k));
    assert.ok("adr_proc_teraz" in sz.spolki[0].notowania && "kapitalizacja" in sz.spolki[0].notowania);
    const lt = lata((i) => ({ przychody: 1000 * 1.2 ** i, akcje_mln: 100, ebit: 200 * 1.25 ** i, zysk_netto: 150 * 1.25 ** i, dywidendy: 50, skup_akcji: 0 }));
    const nt = { data: "2026-12-05", cena: 300, kapitalizacja: 30000, akcje_mln: 100, cena_9_tyg_temu: 280, cena_1_rok_temu: 220, cena_3_lata_temu: 150, cena_5_lat_temu: 100, maks_52_tyg: 310, adr_proc_teraz: 2, adr_proc_typowy_5l: 2 };
    A.dodaj(s, j({ model: "m", etap: "metoda", spolki: [{ ticker: "AAA", lata: lt, notowania: nt }, { ticker: "BBB", lata: lata(() => ({ przychody: 1000, akcje_mln: 100 })) }] }), null, "2026-12-02");
    lj = A.lejek(s, "USA", {});
    assert.deepStrictEqual(lj.grupy.map((g) => [g.id, g.przeszlo, g.czeka, g.odpadlo]), [["metoda", 1, 0, 1], ["krotka", 0, 1, 0]]);
    assert.deepStrictEqual(A.paczka(lj, "krotka").lista.map((x) => x.t), ["AAA"]);
    assert.ok("prognoza" in szablon(A.promptEtapu("krotka", [{ t: "AAA", n: "A" }], "GPW", "2026-12-08")).spolki[0]);
});

test("awaryjny: prompt listy przegląda kawałek rynku bez skanera, odrzucone wracają w „sprawdzone”", () => {
    const p = A.promptLista("spelnia", "USA", "2026-12-08", ["XYZ"], { sektor: "Technology", przedzial: "2-10" });
    assert.match(p, /sektor Technology .*2–10 mld USD/);
    assert.doesNotMatch(p, /finviz/i);
    const sz = szablon(p);
    assert.ok(Array.isArray(sz.sprawdzone) && sz.przejrzane);
    assert.match(A.promptLista("spelnia", "GPW", "2026-12-08", []), /WIG20/);
    const s = { odp: [] };
    // odpowiedź bez żadnej spółki, ale z odrzuconymi — zapisuje się, a odrzucone trafiają do „pomiń”
    const w = A.dodaj(s, j({ model: "m", etap: "lista:spelnia", spolki: [], sprawdzone: [{ ticker: "AAA", powod: "x" }, "bbb"] }), null, "2026-12-08");
    assert.deepStrictEqual([w.ok, w.odrz], [true, 2]);
    assert.deepStrictEqual(A.sprawdzone(s).sort(), ["AAA", "BBB"]);
    assert.deepStrictEqual(A.dodaj(s, j({ model: "m", etap: "lista:spelnia", spolki: [] }), null).ok, false);
});

test("awaryjny: prompt do zrzutów ekranu skanera — tylko przepisanie, etap start", () => {
    const p = A.promptZrzuty("USA", "2026-12-08", ["AAA"]);
    assert.match(p, /PRZEPISZ/);
    assert.match(p, /nie przepisuj \(już je mam\): AAA/);
    assert.strictEqual(szablon(p).etap, "start");
    assert.ok(A.filtryZrzutu("USA").some((f) => /Revenue Growth \(5Y\) powyżej 10 %/.test(f)));
    assert.ok(A.filtryZrzutu("GPW").some((f) => /300 mln zł/.test(f)));
    const s = { odp: [] };
    A.dodaj(s, j({ model: "m", etap: "start", spolki: [{ ticker: "ZZZ", kapitalizacja_mln: 5000 }] }), null);
    assert.deepStrictEqual(A.kandydaci(s).map((k) => k.t), ["ZZZ"]);
});

test("awaryjny: CSV ze skanera Nasdaq → kandydaci od progu kapitalizacji, bez obligacji", () => {
    const csv = "\uFEFFSymbol,Name,Last Sale,Net Change,% Change,Market Cap,Country,IPO Year,Volume,Sector,Industry\r\n"
        + 'AAPL,"Apple Inc. Common Stock",$250.00,1,0.4%,3750000000000.00,United States,1980,1,Technology,"Computer Manufacturing"\r\n'
        + "MALA,Mala Corp Common Stock,$5,0,0%,150000000.00,United States,,1,Industrials,x\r\n"
        + "XYZN,XYZ 5.25% Senior Notes due 2030,$25,0,0%,5000000000,United States,,1,Finance,x\r\n"
        + "ITUB,Itau Unibanco American Depositary Shares (Preferred),$7,0,0%,60000000000,Brazil,,1,Finance,x\r\n"
        + "BRK/B,Berkshire Hathaway Inc. Class B Common Stock,$500,0,0%,1.1T,United States,,1,Finance,x\r\n"
        + "ZERO,Zero Co,$1,0,0%,,United States,,1,x,x\r\n";
    const w = A.zCsv(csv, "USA");
    assert.deepStrictEqual(w.spolki.map((s) => s.t), ["AAPL", "ITUB", "BRK-B"]);
    assert.strictEqual(w.spolki[0].n, "Apple Inc.");
    assert.strictEqual(w.spolki[0].mc, 3750000);
    assert.strictEqual(w.spolki[2].mc, 1100000);
    assert.deepStrictEqual([w.wszystkie, w.male, w.nie_akcje, w.bez_kap], [6, 1, 1, 1]);
    assert.ok(A.zCsv("Nazwa;Cena\nX;1", "USA").blad);
    const g = A.zCsv("Ticker;Nazwa;Kapitalizacja\nPKN;Orlen;80 000 000 000\nMAL;Mała;100 000 000", "GPW");
    assert.deepStrictEqual(g.spolki.map((s) => s.t), ["PKN"]);
    const s = { odp: [], baza: w.spolki };
    assert.deepStrictEqual(A.kandydaci(s).map((k) => k.t), ["AAPL", "BRK-B", "ITUB"]);
    assert.strictEqual(A.kwota("$1,234.5B"), 1234.5e9);
});
