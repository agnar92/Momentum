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

test("punkty: tak 1, częściowo ½, reszta 0, max 16 (10 pytań z książki + 4 uzupełniające + ROIC i ROE)", () => {
    assert.deepStrictEqual(AI.punkty(AI.normalizuj(JSON_AI)), { suma: 1.5, max: 16, ocenione: 4, ai: 1.5, czeka: 0 });
});

test("prompt: sam JSON, wszystkie pytania kroku 5 i ryzyka", () => {
    const p = AI.prompt("Test SA (TST, GPW).");
    assert.match(p, /WYŁĄCZNIE jednym obiektem JSON w jednym bloku kodu ```json/); assert.match(p, /ISO\/IEC 21778:2017/); assert.match(p, /BEZ przecinka po ostatnim elemencie/);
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
    assert.strictEqual(AI.stan(wpis, "2026-09-30").czeka, 16);
    assert.strictEqual(AI.stan(wpis, "2026-12-31").s, "stara");
    // starszy zapis bez ai_kw — granicą jest data zapisu
    assert.strictEqual(AI.stan({ ai: "x", ai_data: "2026-12-07" }, "2026-09-30").s, "ok");
    assert.strictEqual(AI.stan({ ai: "x", ai_data: "2026-12-07" }, "2026-12-31").s, "stara");
});

test("punkty: liczą się tylko Twoje ✓; czekające i dawne automatyczne „tak” = 0; propozycja AI obok", () => {
    const n = AI.normalizuj({ oceny: { rynek: { ocena: "tak" }, fosa: { ocena: "częściowo" }, pole: { ocena: "tak" } } });
    assert.strictEqual(AI.punkty(n).suma, 2.5);
    const my = { t: { rynek: false, zarzad: true, pole: true, fosa: false }, d: { rynek: "ja", zarzad: "ja", pole: "auto", fosa: "auto" } };
    assert.deepStrictEqual(AI.punkty(n, my), { suma: 1, max: 16, ocenione: 3, ai: 2.5, czeka: 13 });
    // ROIC i ROE: tylko Twoja decyzja (AI o nie nie pyta), ✓ = 1, ½ = ½
    const my2 = { t: { ...my.t, roic: true, roe: 0.5 }, d: { ...my.d, roic: "ja", roe: "ja" } };
    assert.deepStrictEqual(AI.punkty(n, my2), { suma: 2.5, max: 16, ocenione: 5, ai: 2.5, czeka: 11 });
    assert.ok(!AI.prompt("X").includes('"roic"'));
    assert.strictEqual(AI.rozstrzygniecie(my, "pole"), "");          // dawne automatyczne „tak” wraca do decyzji
    assert.strictEqual(AI.rozstrzygniecie(my, "fosa"), "nie");       // automatyczne „nie” zostaje
});

test("normalizuj: przepisany szablon to „nie wiem”, nie „tak”; prompt każe oceniać surowo", () => {
    const n = AI.normalizuj({ oceny: { rynek: { ocena: "tak | częściowo | nie | nie wiem", pewnosc: "wysoka | średnia | niska" } } });
    assert.strictEqual(n.oceny.rynek.ocena, "nie_wiem");
    assert.strictEqual(n.oceny.rynek.pewnosc, "");
    const p = AI.prompt("X");
    assert.match(p, /5–7 odpowiedzi "tak" na pierwsze 10/);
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

test("agreguj: kilka modeli — głos ważony pewnością, remis ostrożniej, „nie” pewne tylko przy jednomyślności", () => {
    const j = (model, oceny, ryzyka) => JSON.stringify({ model, oceny, ryzyka: ryzyka || {} });
    const wpis = {
        ai: j("Claude", { rynek: { ocena: "tak", pewnosc: "wysoka" }, fosa: { ocena: "nie", pewnosc: "wysoka" }, pole: { ocena: "tak", pewnosc: "niska" }, zarzad: { ocena: "nie", pewnosc: "wysoka" } },
            { regulacje: { ocena: "przejściowe", pewnosc: "wysoka" } }),
        ai_kw: "2026-09-30",
        ai_inne: [
            { model: "Gemini", kw: "2026-09-30", ai: j("Gemini", { rynek: { ocena: "częściowo", pewnosc: "średnia" }, fosa: { ocena: "nie", pewnosc: "wysoka" }, pole: { ocena: "nie", pewnosc: "niska" }, zarzad: { ocena: "nie", pewnosc: "średnia" } },
                { regulacje: { ocena: "trwałe", pewnosc: "wysoka" } }) },
            { model: "Stary", kw: "2026-06-30", ai: j("Stary", { rynek: { ocena: "nie", pewnosc: "wysoka" } }) },   // inny kwartał — pominięty
        ],
    };
    assert.deepStrictEqual(AI.odpowiedzi(wpis).map((o) => o.model), ["Claude", "Gemini"]);
    const n = AI.dane(wpis);
    assert.deepStrictEqual(n.modele, ["Claude", "Gemini"]);
    assert.strictEqual(n.oceny.rynek.ocena, "tak");                 // 3 (wysoka) vs 2 (średnia)
    assert.strictEqual(n.oceny.rynek.pewnosc, "niska");             // modele się różnią
    assert.strictEqual(n.oceny.pole.ocena, "nie");                  // remis 1:1 → ostrożniej
    assert.strictEqual(n.oceny.fosa.pewnosc, "wysoka");             // jednomyślnie i pewnie
    assert.strictEqual(n.oceny.zarzad.pewnosc, "srednia");          // jednomyślnie, ale Gemini średnio pewne
    assert.strictEqual(n.ryzyka.regulacje.ocena, "trwale");         // remis 3:3 → gorsze ryzyko
    assert.strictEqual(n.oceny.rynek.glosy.length, 2);
    const z = AI.zastosuj(n, { t: {}, d: {}, r: {}, rd: {} });
    assert.deepStrictEqual(z.d, { fosa: "auto" });                  // samo tylko jednomyślne, pewne „nie”
    assert.strictEqual(AI.stan(wpis, "2026-09-30").modele, 2);
    assert.match(AI.znacznik(AI.stan(wpis, "2026-09-30"), String), /2 mod\./);
});

test("dodajOdpowiedz / usunModel: wspólny zapis odpowiedzi z karty i zakładki Analiza", () => {
    const j = (model, ocena) => JSON.stringify({ model, decyzja: "trzymaj", oceny: { fosa: { ocena, pewnosc: "wysoka" } } });
    let w = AI.dodajOdpowiedz(undefined, j("Claude", "nie"), "", "2026-09-30", "2026-12-07");
    assert.strictEqual(w.ai_model, "Claude");
    assert.strictEqual(w.d.fosa, "auto");                                                         // pewne „nie” przyjęte
    w = AI.dodajOdpowiedz(w, j("Gemini", "tak"), "", "2026-09-30", "2026-12-07");
    assert.deepStrictEqual(AI.odpowiedzi(w).map((o) => o.model), ["Claude", "Gemini"]);
    assert.strictEqual(w.d.fosa, undefined);                                                      // modele się różnią → wraca do decyzji
    w = AI.dodajOdpowiedz(w, j("Gemini", "nie"), "", "2026-09-30", "2026-12-08");                 // ten sam model zastępuje swoją odpowiedź
    assert.strictEqual(w.ai_inne.length, 1);
    assert.strictEqual(w.d.fosa, "auto");
    w = AI.dodajOdpowiedz(w, j("GPT", "tak"), "", "2026-12-31", "2027-02-01");                    // nowy kwartał → nowa pierwsza odpowiedź
    assert.strictEqual(w.ai_model, "GPT");
    assert.deepStrictEqual(AI.odpowiedzi(w).map((o) => o.model), ["GPT"]);
    w = AI.usunModel(w, "GPT");
    assert.strictEqual(w.ai, "");
    assert.strictEqual(AI.stan(w, "2026-12-31").s, "brak");
});

test("resetuj: usuwa odpowiedzi i automatyczne oceny, decyzje użytkownika zostają (albo znikają na życzenie)", () => {
    const w = { ai: "{}", ai_model: "X", ai_data: "2026-12-01", ai_kw: "2026-09-30", ai_inne: [{ model: "Y" }], notatki: "n", wycena: { zysk: 1 },
        t: { rynek: true, moat: false, cykl: 0.5 }, d: { rynek: "ja", moat: "auto", cykl: "ja" }, r: { fx: "nie", skandal: "trwale" }, rd: { fx: "auto", skandal: "ja" } };
    const a = AI.resetuj(w, false);
    assert.equal(a.ai, undefined); assert.equal(a.ai_inne, undefined); assert.equal(a.notatki, "n"); assert.deepEqual(a.wycena, { zysk: 1 });
    assert.deepEqual(a.d, { rynek: "ja", cykl: "ja" }); assert.deepEqual(a.t, { rynek: true, cykl: 0.5 });
    assert.deepEqual(a.r, { skandal: "trwale" }); assert.deepEqual(a.rd, { skandal: "ja" });
    assert.equal(AI.stan(a, "2026-09-30").s, "brak");
    const b = AI.resetuj(w, true);
    assert.deepEqual(b.d, {}); assert.deepEqual(b.t, {}); assert.deepEqual(b.r, {});
    assert.equal(w.ai, "{}");   // bez zmiany oryginału
});

test("kurs rośnie mimo słabych fundamentów: pytanie w prompcie tylko wtedy, odpowiedź każdego modelu osobno", () => {
    const o = (r1, wd) => ({ werdykt: wd, kurs: { r1, r3: 2.1 }, skaner: [{ n: "Dynamika przychodów", s: "nie" }, { n: "Kapitalizacja", s: "ok" }], historia: [{ n: "Regularny wzrost EBIT", s: "nie" }] });
    assert.strictEqual(AI.rozjazd(o(0.3, "odrzuc")), null);
    assert.strictEqual(AI.rozjazd(o(2, "spelnia")), null);
    assert.strictEqual(AI.rozjazd({ werdykt: "odrzuc" }), null);
    const rz = AI.rozjazd(o(8.1, "odrzuc"));
    assert.deepStrictEqual(rz.slabe, ["Dynamika przychodów", "Regularny wzrost EBIT"]);
    assert.match(AI.prompt("X", rz), /"kurs_vs_fundamenty"/);
    assert.match(AI.prompt("X", rz), /810% w 12 miesięcy, 210% w 3 lata, a w danych finansowych spółka nie spełnia/);
    assert.doesNotMatch(AI.prompt("X"), /kurs_vs_fundamenty/);
    const odp = (model, ch) => JSON.stringify({ model, oceny: { rynek: { ocena: "tak" } }, kurs_vs_fundamenty: { co_widzi_rynek: "Wyniki badania fazy III.", charakter: ch,
        katalizatory: [{ data: "2026-10-01", zdarzenie: "dane fazy III" }, "kontrakt"], czy_uzasadnione: "częściowo", pewnosc: "średnia", sygnaly_ostrzegawcze: ["brak rejestracji"], zrodla: ["8-K"] } });
    const n = AI.normalizuj(JSON.parse(odp("a", "Oczekiwania na przyszłe wyniki")));
    assert.strictEqual(n.kurs[0].charakter, "oczekiwania");
    assert.strictEqual(n.kurs[0].uzasadnione, "czesciowo");
    assert.deepStrictEqual(n.kurs[0].katalizatory[1], { data: "", zdarzenie: "kontrakt" });
    const w = AI.dane({ ai: odp("a", "sentyment / short squeeze"), ai_model: "a", ai_inne: [{ model: "b", ai: odp("b", "przejęcie") }] });
    assert.deepStrictEqual(w.kurs.map((x) => [x.model, x.charakter]), [["a", "sentyment"], ["b", "przejecie"]]);
    assert.deepStrictEqual(AI.dane({ ai: odp("a", "x"), ai_model: "a" }).kurs.map((x) => x.model), ["a"]);
    assert.deepStrictEqual(AI.normalizuj({ oceny: {} }).kurs, []);
});

test("analiza miękka aktualna: krótki prompt tylko „co widzi rynek”, odpowiedź do ai_kurs bez ruszania ocen", () => {
    const rz = { r6: 1, r1: 1.2, r3: null, werdykt: "odrzuc", slabe: [] };
    assert.strictEqual(AI.czescMiekka(null, true), null);
    const c = AI.czescMiekka(rz, true);
    assert.ok(c.tylkoKurs);
    assert.doesNotMatch(c.pola, /"oceny"/);
    const p = AI.promptKurs("Allegro (ALE, GPW).", rz);
    assert.match(p, /100% w 6 miesięcy, 120% w 12 miesięcy/);
    assert.match(p, /"kurs_vs_fundamenty"/);
    assert.doesNotMatch(p, /"oceny"/);
    const pelna = JSON.stringify({ model: "a", oceny: { rynek: { ocena: "tak" } } });
    const w0 = AI.dodajOdpowiedz({}, pelna, "a", "2026-09-30", "2026-11-01");
    const tylko = (model, co) => JSON.stringify({ model, kurs_vs_fundamenty: { co_widzi_rynek: co, charakter: "odbicie" } });
    const w1 = AI.dodajOdpowiedz(w0, tylko("b", "Odbicie po przecenie."), "b", "2026-09-30", "2026-12-01");
    assert.strictEqual(w1.ai, pelna);
    assert.strictEqual(w1.ai_inne, undefined);
    assert.deepStrictEqual(AI.kursy(w1).map((x) => [x.model, x.co, x.osobno]), [["b", "Odbicie po przecenie.", true]]);
    assert.deepStrictEqual(AI.dane(w1).kurs.map((x) => x.model), ["b"]);
    const w2 = AI.dodajOdpowiedz(w1, tylko("b", "Nowsze."), "b", "2026-09-30", "2026-12-05");
    assert.deepStrictEqual(AI.kursy(w2).map((x) => x.co), ["Nowsze."]);
    assert.deepStrictEqual(AI.kursy(AI.usunModel(w2, "b")), []);
    assert.strictEqual(AI.resetuj(w2).ai_kurs, undefined);
});

test("co widzi rynek: powody wzrostu, cel rynku i terminy do sprawdzenia", () => {
    const rz = { r6: 1, r1: 1.2, werdykt: "odrzuc", slabe: [] };
    const p = AI.promptKurs("X.", rz);
    assert.match(p, /"glowny_powod"/); assert.match(p, /"kluczowe_zrodla"/); assert.match(p, /wczesna = rynek dopiero/);
    const ng = AI.normalizuj({ kurs_vs_fundamenty: { co_widzi_rynek: "x", glowny_powod: { powod: "FDA zatwierdziła lek", data: "2026-11-01", zrodlo: "https://fda.gov/x", ile_tlumaczy: "większość" }, kluczowe_zrodla: [{ tytul: "Komunikat", data: "2026-11-01", link: "https://a.b/c", co_wazne: "decyzja" }] } }).kurs[0];
    assert.equal(ng.glowny.powod, "FDA zatwierdziła lek"); assert.equal(ng.kluczowe[0].link, "https://a.b/c");
    assert.match(p, /"powody_wzrostu"/); assert.match(p, /"cel_rynku"/); assert.match(p, /"kiedy_sprawdzic"/);
    const n = AI.normalizuj({ kurs_vs_fundamenty: { co_widzi_rynek: "x", powody_wzrostu: [{ powod: "Kontrakt", data: "2026-10-01", wplyw: "duży", widac_w_wynikach: "nie" }, "Sentyment"],
        cel_rynku: { srednia: "120,5", niska: 90, wysoka: 150, waluta: "pln", liczba_analitykow: 8 },
        kiedy_sprawdzic: [{ data: "2027-03-05", zdarzenie: "wyniki Q4", data_pewna: "szacunek" }, { data: "2026-11-10", zdarzenie: "wyniki Q3" }] } }).kurs[0];
    assert.deepStrictEqual(n.powody[0], { powod: "Kontrakt", data: "2026-10-01", wplyw: "duzy", widac: "nie" });
    assert.strictEqual(n.powody[1].powod, "Sentyment");
    assert.deepStrictEqual([n.cel.srednia, n.cel.waluta, n.cel.n], [120.5, "PLN", 8]);
    assert.deepStrictEqual(n.terminy.map((t) => [t.data, t.szacunek]), [["2026-11-10", false], ["2027-03-05", true]]);
    const sk = AI.kursSkrot([n], "2026-12-07");
    assert.strictEqual(sk.termin.zdarzenie, "wyniki Q4"); assert.strictEqual(sk.cel.srednia, 120.5);
    const h = AI.kursKarty([n], (x) => String(x), null, 100, "2026-12-07");
    assert.match(h, /Dlaczego rośnie/); assert.match(h, /\+21% od ceny/); assert.match(h, /class="nastepny"/); assert.match(h, /class="minelo"/);
});

test("sentyment i obserwuj / nie: prompt, normalizacja, ai_kurs, widok", () => {
    const AI = require("../../docs/js/ai.js");
    const rz = { r1: 1, r6: 0.8, werdykt: "odrzuc", slabe: [] };
    // karta (metoda z książki): bez sentymentu i „co widzi rynek”; zakładka Analiza z momentum: osobna część
    assert.ok(!AI.prompt("X.").includes('"sentyment"') && !AI.prompt("X.").includes("kurs_vs_fundamenty"));
    assert.ok(AI.prompt("X.", rz).includes('"sentyment"') && AI.prompt("X.", rz).includes("Szczegóły do pytań katalizator"));
    const pk = AI.promptKurs("X", rz);
    assert.ok(pk.includes('"obserwuj"') && !pk.includes("wielkosc_proc") && pk.includes('"sentyment"') && pk.includes("PRZESZUKAJ"));
    const j = { oceny: {}, sentyment: { nastawienie: "Bardzo pozytywne", newsy: [{ data: "2026-11-01", news: "Szczepionka na czerniaka", znaczenie: "przełomowe", potwierdzone: "tak" }], czy_w_cenie: "częściowo" },
        kurs_vs_fundamenty: { co_widzi_rynek: "x", obserwuj: { decyzja: "Obserwuj", uzasadnienie: "faza 3 potwierdzona" } } };
    const d = AI.dane({ ai: JSON.stringify(j), ai_model: "Claude", ai_data: "2026-12-01" });
    assert.equal(d.sentyment[0].nast, "bardzo_pozytywne");
    assert.equal(d.sentyment[0].newsy[0].znaczenie, "przelomowe");
    assert.equal(d.sentyment[0].w_cenie, "czesciowo");
    assert.deepEqual(d.kurs[0].obs, { decyzja: "obserwuj", uzasadnienie: "faza 3 potwierdzona" });
    const stara = AI.dane({ ai: JSON.stringify({ oceny: {}, kurs_vs_fundamenty: { co_widzi_rynek: "x", pozycja_spekulacyjna: { warto: "nie", uzasadnienie: "koniec ruchu" } } }), ai_model: "X" });
    assert.equal(stara.kurs[0].obs.decyzja, "nie");
    const esc = (s) => String(s);
    assert.ok(AI.sentymentHTML(d.sentyment, esc).includes("przełomowe"));
    assert.ok(AI.kursKarty(d.kurs, esc, () => "", 100).includes("Obserwować?"));
    const w = { ai_kurs: [{ model: "GPT", data: "2026-12-02", ai: JSON.stringify({ kurs_vs_fundamenty: { co_widzi_rynek: "y" }, sentyment: { nastawienie: "negatywne" } }) },
        { model: "GPT", data: "2026-12-05", ai: JSON.stringify({ kurs_vs_fundamenty: { co_widzi_rynek: "z" }, sentyment: { nastawienie: "neutralne" } }) }] };
    const s = AI.sentymenty(w);
    assert.equal(s.length, 1);
    assert.equal(s[0].nast, "neutralne");
    assert.equal(AI.sentymentHTML([], esc), "");
});

test("prompt dla listy momentum: dane, ranking, rozdzielenie na spółki, tylko potwierdzone katalizatory", () => {
    const AI = require("../../docs/js/ai.js");
    const ruch = { r1m: 0.05, r3m: 0.3, r6: 1.2, r1: 1.5, przyspiesza: true, nad_sma10: 0.1, sma10_nach: 0.05, nad_sma40: 0.4, od_dolka: 1.3, od_szczytu: -0.02, zm_x: 1.2, akcje_rr: 0.03, fundamenty: "ok", faza: "srodkowa" };
    const p = AI.promptLista([{ t: "AAA", opis: "Alfa (Tech)", rz: { r6: 1.2, r1: 1.5, werdykt: "odrzuc", slabe: ["X"], ruch } }, { t: "BBB", opis: "Beta", rz: null }], "USA", "2026-12-07");
    assert.ok(p.includes("Dziś jest 2026-12-07") && p.includes("1. AAA") && p.includes("2. BBB") && p.includes('"ranking"') && p.includes('"spolki"'));
    assert.ok(p.includes("liczba akcji r/r +3,0%") && p.includes("faza (moje progi): środkowa") && p.includes("TYLKO POTWIERDZONE FAKTY"));
    assert.ok(p.includes('"katalizator"') && p.includes('"ryzyka_konca"') && p.includes('"scenariusze"') && p.includes('"potencjal"') && p.includes('"sentyment"'));
    assert.ok(!p.includes("wielkosc_proc"));
    const odp = { model: "M1", ranking: ["bbb", "AAA.US"], spolki: [
        { ticker: "AAA", kurs_vs_fundamenty: { co_widzi_rynek: "x", katalizator: { co: "faza 3", typ: "binarny", zrodlo: "https://firma.com/pr", potwierdzony: "tak" }, potencjal: "4", faza: { faza: "Późna" },
            scenariusze: [{ nazwa: "Bull", prawdopodobienstwo: 0.3, cena: "120,5" }], liczby: { akcje_teraz_mln: 110, akcje_rok_temu_mln: 100 }, kiedy_sprawdzic: [{ data: "2027-01-10", zdarzenie: "odczyt", binarne: "tak" }] }, sentyment: { nastawienie: "pozytywne" } },
        { ticker: "BBB", kurs_vs_fundamenty: { co_widzi_rynek: "y", katalizator: { co: "plotka", zrodlo: "forum", potwierdzony: "tak" } } },
        { ticker: "ZZZ", kurs_vs_fundamenty: { co_widzi_rynek: "z" } }] };
    const r = AI.rozdzielListe("```json\n" + JSON.stringify(odp) + "\n```", ["AAA", "BBB", "CCC"]);
    assert.deepEqual([r.model, r.spolki.map((x) => x.t), r.brak, r.obce], ["M1", ["AAA", "BBB"], ["CCC"], ["ZZZ"]]);
    let w = AI.dodajOdpowiedz(undefined, r.spolki[0].tekst, r.model, "2026-09-30", "2026-12-07");
    const x = AI.kursy(w)[0];
    assert.deepEqual([x.miejsce, x.potencjal, x.faza.faza, x.kat.typ, x.kat.potwierdzony], [2, 4, "pozna", "binarny", true]);
    assert.deepEqual([x.scen[0].nazwa, x.scen[0].pr, x.scen[0].cena], ["byczy", 30, 120.5]);
    assert.ok(Math.abs(x.liczby.akcje_rr - 0.1) < 1e-9 && x.terminy[0].binarne);
    assert.equal(AI.sentymenty(w)[0].nast, "pozytywne");
    w = AI.dodajOdpowiedz(undefined, r.spolki[1].tekst, r.model, "", "2026-12-07");
    assert.equal(AI.kursy(w)[0].kat.potwierdzony, false);           // „potwierdzone” bez linku = niepotwierdzone
    const esc = (t) => String(t);
    const h = AI.kursKarty(AI.kursy(w), esc, null, 100, "2026-12-07", { faza: "srodkowa", sma10: 90, akcje_rr: 0.01 });
    assert.ok(h.includes("niepotwierdzony"));
    assert.equal(AI.rozdzielListe("brak json", ["A"]), null);
});

test("prompt z książki: prognoza z rekomendacji bez cen docelowych, flagi „dlaczego”, zapowiedzi zarządu → wycena i sprzedaż", () => {
    const AI = require("../../docs/js/ai.js");
    const p = AI.prompt("X.", null, ["Wolne przepływy pieniężne (FCF = CFO − CapEx) — niespełnione"]);
    assert.ok(p.includes('"prognoza_zysku"') && p.includes("przychody_nastepny_rok_mln") && p.includes("Bez cen docelowych"));
    assert.ok(p.includes("- Wolne przepływy pieniężne (FCF = CFO − CapEx) — niespełnione") && p.includes(AI.FLAGA_PRZEJECIA));
    assert.ok(p.includes('"dowozi_zapowiedzi"') && p.includes('"dane_alternatywne"') && !p.includes("cel_rynku"));
    const j = (zysk, wzrost, dz) => JSON.stringify({ model: "M", oceny: {}, prognoza_zysku: { rok: "2027", przychody_nastepny_rok_mln: 900, zysk_netto_nastepny_rok_mln: zysk, wzrost_zysku_proc_rocznie: wzrost, zrodlo: "BM X, 2026-11", szanse: ["s"], zagrozenia: ["z"] },
        dowozi_zapowiedzi: { ocena: dz, kwartaly_ponizej: dz === "nie" ? 3 : 0, uzasadnienie: "u" },
        wyjasnienia_flag: [{ flaga: "FCF", wyjasnienie: "budowa fabryki", ocena: "do sprawdzenia", zrodla: ["https://a.pl"] }], dane_alternatywne: [{ co: "przetargi", obserwacja: "wygrane 3", data: "2026-10" }] });
    const a = AI.dane({ ai: j(100, 45, "tak"), ai_model: "A", ai_data: "2026-12-01" });
    assert.equal(a.prognoza.przychody, 900); assert.deepEqual(a.prognoza.szanse, ["s"]);
    assert.equal(a.dowozi.ocena, "tak"); assert.equal(a.flagi[0].ocena, "sprawdz"); assert.equal(a.alt[0].obs, "wygrane 3");
    const w = AI.prognozaWyceny({ ai: j(100, 45, "tak"), ai_model: "A", ai_data: "2026-12-01" });
    assert.equal(w.zysk, 100e6); assert.equal(w.wzrost, 0.3);   // 45 % obcięte do 30 % jak domyślny wzrost
    assert.ok(w.zrodlo.includes("2027") && w.wzrost_zrodlo.includes("obcięty"));
    assert.equal(AI.prognozaWyceny({ ai: JSON.stringify({ oceny: {}, prognoza_zysku: { zysk_netto_nastepny_rok_mln: null, zrodlo: "brak prognozy" } }) }), null);
    // dwa modele: mediana prognozy, dowożenie — przy remisie gorzej, flagi każdego modelu osobno
    const b = AI.dane({ ai: j(100, 10, "tak"), ai_model: "A", ai_data: "2026-12-01", ai_inne: [{ model: "B", ai: j(120, 20, "nie") }] });
    assert.equal(b.prognoza.zysk, 110); assert.equal(b.dowozi.ocena, "nie"); assert.equal(b.flagi.length, 2);
});

test("prognoza długoterminowa: wzrost z horyzontu 5 lat wygrywa z rocznym polem, prompty pytają o 3–5 lat", () => {
    const AI = require("../../docs/js/ai.js");
    const j = (pr) => JSON.stringify({ model: "M", oceny: {}, prognoza_zysku: Object.assign({ rok: "2027", zysk_netto_nastepny_rok_mln: 100, zrodlo: "x" }, pr) });
    const a = AI.dane({ ai: j({ wzrost_zysku_5_lat_proc_rocznie: 14, wzrost_zysku_3_lata_proc_rocznie: 18, wzrost_zysku_proc_rocznie: 25, zysk_netto_za_5_lat_mln: 190, wzrost_przychodow_5_lat_proc_rocznie: 11, pewnosc_dlugoterminowa: "średnia", zrodlo_dlugoterminowe: "konsensus 2026-12" }), ai_model: "A", ai_data: "2026-12-01" });
    assert.equal(a.prognoza.wzrost, 14); assert.equal(a.prognoza.wzrost3, 18); assert.equal(a.prognoza.zysk5, 190); assert.equal(a.prognoza.przychody5, 11);
    const b = AI.dane({ ai: j({ wzrost_eps_2_lata_proc_rocznie: 9, wzrost_przychodow_2_lata_proc_rocznie: 6, wzrost_zysku_5_lat_proc_rocznie: 8 }), ai_model: "A", ai_data: "2026-12-01" });
    assert.equal(b.prognoza.wzrost2, 9); assert.equal(b.prognoza.przychody2, 6);
    const r = { wzrost_eps_2_lata_proc_rocznie: 9, rewizja_eps_60_dni_proc: -4, rewizja_przychodow_60_dni_proc: 1.5 };
    assert.equal(AI.dane({ ai: j(r), ai_model: "A", ai_data: "2026-12-01" }).prognoza.rewEps, -4);
    assert.equal(AI.prognozaWpisu({ ai_prog: [{ model: "B", data: "2026-12-02", ai: j(r) }] }).rewPrzychody, 1.5);
    assert.ok(AI.promptPrognozy([{ t: "AAA", n: "A", mc: 10e9, zysk: 5e8 }], "USA", "2026-12-07").includes("rewizja_eps_60_dni_proc"));
    assert.equal(AI.prognozaWyceny({ ai: j({ wzrost_zysku_3_lata_proc_rocznie: 18, wzrost_zysku_proc_rocznie: 25 }), ai_model: "A", ai_data: "2026-12-01" }).wzrost, 0.18);   // brak 5 lat → 3 lata
    assert.equal(AI.prognozaWyceny({ ai: j({ wzrost_zysku_proc_rocznie: 12 }), ai_model: "A", ai_data: "2026-12-01" }).wzrost, 0.12);                                      // stare odpowiedzi nadal działają
    const p = AI.promptPrognozy([{ t: "AAA", n: "A", mc: 10e9, zysk: 5e8 }], "USA", "2026-12-07");
    assert.ok(p.includes("Pierwszego roku zysków NIE zakładam") && p.includes("wzrost_zysku_5_lat_proc_rocznie") && p.includes("NAJWAŻNIEJSZE: długoterminowe estymacje"));
});

test("wspólny prompt prognoz krótkiej listy: prompt, podział odpowiedzi, ai_prog → wycena (nowsza wygrywa)", () => {
    const AI = require("../../docs/js/ai.js");
    const p = AI.promptPrognozy([{ t: "AAA", n: "A", mc: 10e9, zysk: 5e8, zysk_zr: "konsensus", wz: 0.12 }], "USA", "2026-12-07");
    assert.ok(/1\. AAA — A: kapitalizacja 10\s?000 mln USD/.test(p) && p.includes("NIE podawaj cen docelowych") && p.includes('"typ": "prognozy_listy"'));
    const odp = JSON.stringify({ model: "M", data: "2026-12-07", spolki: [{ ticker: "aaa", prognoza_zysku: { rok: "2027", zysk_netto_nastepny_rok_mln: 400, wzrost_zysku_proc_rocznie: 10, zrodlo: "konsensus skorygowany" } }, { ticker: "ZZZ", prognoza_zysku: {} }] });
    const w = AI.rozdzielPrognozy("```json\n" + odp + "\n```", ["AAA", "BBB"]);
    assert.deepEqual(w.brak, ["BBB"]); assert.deepEqual(w.obce, ["ZZZ"]); assert.equal(w.spolki[0].t, "AAA");
    let wpis = AI.dodajPrognoze(null, w.spolki[0].tekst, "M", "2026-09-30", "2026-12-07");
    wpis = AI.dodajPrognoze(wpis, w.spolki[0].tekst.replace("400", "600"), "N", "2026-09-30", "2026-12-07");
    const pw = AI.prognozaWyceny(wpis);
    assert.equal(pw.zysk, 500e6); assert.equal(pw.wzrost, 0.1); assert.ok(pw.zrodlo.includes("wspólny prompt"));
    // analiza miękka z prognozą: nowsza od listy wygrywa, starsza nie
    const soft = (d) => Object.assign({}, wpis, { ai: JSON.stringify({ oceny: {}, prognoza_zysku: { zysk_netto_nastepny_rok_mln: 300, zrodlo: "x" } }), ai_model: "S", ai_data: d });
    assert.equal(AI.prognozaWyceny(soft("2026-12-20")).zysk, 300e6);
    assert.equal(AI.prognozaWyceny(soft("2026-11-01")).zysk, 500e6);
    assert.equal(AI.dane(wpis), null);   // prognoza z listy nie tworzy analizy miękkiej
});

test("JSON z przecinkiem przed } / ] (częsty błąd modeli) się wczytuje; przecinki w napisach zostają", () => {
    const AI = require("../../docs/js/ai.js"), PRZ = require("../../docs/js/przeglad.js");
    const t = `{
  "model": "GPT",
  "oceny": {"rynek": {"ocena": "tak", "uzasadnienie": "a, }", "pewnosc": "wysoka", "zrodla": ["x",]},},
  "wzrost_3_5_lat": {"ocena": "częściowo", "przychody_proc_rocznie": 14, "uzasadnienie": "wzrost amortyzacji.",
  },
  "prognoza_zysku": {"zysk_netto_nastepny_rok_mln": 182068, "zrodlo": "Finviz, ]"}
}`;
    const d = AI.dane({ ai: t, ai_model: "GPT", ai_data: "2026-12-07" });
    assert.equal(d.oceny.rynek.uzasadnienie, "a, }");
    assert.equal(d.wzrost.przychody, 14);
    assert.equal(d.prognoza.zrodlo, "Finviz, ]");
    assert.equal(PRZ.znajdzJSON(t.replace('"oceny"', '"decyzja": "trzymaj", "oceny"')).decyzja, "trzymaj");
});

test("fakty spoza raportów: w prompcie z książki, szablon i puste pola wypadają, każdy model osobno", () => {
    const p = AI.prompt("Test SA (TST, GPW).", null, []);
    assert.ok(p.includes('"fakty_spoza_raportow"') && p.includes("przychody_powtarzalne_proc"));
    const f = AI.faktySpoza({
        rynek: { wielkosc_mln: 5000, waluta: "USD", wzrost_proc_rocznie: 8, udzial_spolki_proc: 0, konkurenci: [{ nazwa: "…", udzial_proc: 0 }], data: "2026", zrodlo: "https://r.pl" },
        klienci: { najwiekszy_klient_proc: null, top10_proc: 0, retencja: "…", data: "RRRR", zrodlo: "link" },
        zarzad: { prezes: "Jan Nowak", insiderzy_12m: "kupują | sprzedają | brak transakcji — kto, ile" },
        terminy: [{ data: "2027-03-15", zdarzenie: "wyniki Q4" }],
    });
    assert.deepStrictEqual(f, { rynek: { wielkosc_mln: 5000, waluta: "USD", wzrost_proc_rocznie: 8, data: "2026", zrodlo: "https://r.pl" }, zarzad: { prezes: "Jan Nowak" }, terminy: [{ data: "2027-03-15", zdarzenie: "wyniki Q4" }] });
    assert.strictEqual(AI.faktySpoza({ rynek: { wielkosc_mln: 0, zrodlo: "link" } }), null);
    const z = (m, prezes) => "```json\n" + JSON.stringify(Object.assign({}, JSON_AI, { model: m, fakty_spoza_raportow: { zarzad: { prezes } } })) + "\n```";
    const jeden = AI.dane({ ai: z("A", "Jan"), ai_kw: "2026-09-30" });
    assert.deepStrictEqual(jeden.fakty, [{ model: "A", f: { zarzad: { prezes: "Jan" } } }]);
    const dwa = AI.dane({ ai: z("A", "Jan"), ai_kw: "2026-09-30", ai_inne: [{ model: "B", kw: "2026-09-30", ai: z("B", "Anna") }] });
    assert.deepStrictEqual(dwa.fakty.map((x) => [x.model, x.f.zarzad.prezes]), [["A", "Jan"], ["B", "Anna"]]);
});

test("stan: „do odświeżenia” tylko gdy pilnujemy (krótka lista, portfel); inaczej starsza analiza zostaje aktualna", () => {
    const wpis = { ai: JSON.stringify({ oceny: { rynek: { ocena: "tak", pewnosc: "wysoka" } } }), ai_kw: "2026-06-30", ai_data: "2026-08-01" };
    assert.equal(AI.stan(wpis, "2026-09-30").s, "stara");
    const s = AI.stan(wpis, "2026-09-30", false);
    assert.equal(s.s, "ok"); assert.equal(s.dawna, true);
    assert.match(AI.znacznik(s, (x) => x), /wcześniejszego kwartału/);
    assert.equal(AI.stan(wpis, "2026-06-30", false).dawna, false);
});

test("fakty spoza raportów: widok — kwoty w mld z walutą, konkurenci w jednym wierszu, źródło jako domena, terminy po dacie", () => {
    const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
    const h = AI.faktyHTML({
        rynek: { wielkosc_mln: 165900, waluta: "USD", wzrost_proc_rocznie: 7.5, udzial_spolki_proc: 92, konkurenci: [{ nazwa: "Nikon", udzial_proc: 5 }, { nazwa: "Canon" }],
            data: "2025", zrodlo: "https://www.semi.org/en/semi-press-release/global-semiconductor-equipment-sales" },
        terminy: [{ data: "2027-01-28", zdarzenie: "Wyniki Q4" }, { data: "2026-12-20", zdarzenie: "Dzień inwestora" }],
        nowe_pole: "coś"
    }, esc);
    assert.ok(/165,9\s?mld USD/.test(h), h);
    assert.ok(h.includes("+7,5%") && h.includes("92%"));
    assert.ok(h.includes("Nikon 5%, Canon"));
    assert.ok(h.includes(">semi.org</a>"));
    assert.ok(h.indexOf("Dzień inwestora") < h.indexOf("Wyniki Q4"));
    assert.ok(!h.includes("nowe_pole"));
});

test("pełna analiza: twardy raport w prompcie, pole podsumowanie, sugestia zbiorcza i znacznik", () => {
    const o = { werdykt: "obserwuj", progi: { waluta: "USD" },
        skaner: [{ k: "przychody", n: "Dynamika przychodów na akcję 5Y CAGR", s: "ok", v: 0.2036 }, { k: "kapitalizacja", n: "Kapitalizacja", s: "ok", v: 5.14e11 }],
        historia: [{ k: "reg_ebit", n: "Regularny wzrost EBIT", s: "czesc", v: [3, 5] }, { k: "dzwignia", n: "Dźwignia", s: "ok", v: [0.29, 0.346] }, { k: "trend", n: "Trend", s: "ok", v: { r1: 1 } }],
        lata: [{ rok: "2025-12-31", przychody: 3.2e10, ebit: 1.1e10, zysk: 9e9, marza: 0.34 }],
        sprawozdania: { kontrole: [{ k: "dlug_kapital", n: "Zadłużenie", s: "czesc", v: 1.578 }] },
        kurs: { r1: 0.24, r3: 0.81, r5: 0.78, od_szczytu: -0.31, zm: 0.38, zm_med: 0.38, dlugi: "ok", spadek: "ok" },
        wycena: { cz: 49.19, wzrost: 0.2036, stosunek: 0.41, etykieta: "drogo" }, sprzedaz: [{ k: "przewartosciowanie", n: "Wycena wyprzedza", s: "ok", v: 2.9 }], kwartaly: [] };
    const r = AI.raportTwardy(o, { punkty: 12.5, punktyMax: 17, krotka: "poza moją krótką listą" });
    assert.ok(r.includes("+20,4% rocznie") || r.includes("20,4% rocznie"), r);
    assert.ok(r.includes("514") && r.includes("mln USD") && r.includes("3 z 5") && r.includes("29% → 34,6%") && r.includes("12,5 z 17"));
    assert.ok(!r.includes("Trend:"));
    const p = AI.prompt("ASML", null, [], r);
    assert.ok(p.includes("Mój raport z liczbami") && p.includes('"podsumowanie"') && p.includes("NIE porada"));
    // format na końcu: szablon w bloku ```json jest poprawnym JSON-em, a po nim tylko lista kontrolna
    const od = p.indexOf("```json\n{") + 7, szablon = p.slice(od, p.indexOf("\n```", od));
    const t = JSON.parse(szablon);
    assert.ok(t.podsumowanie && t.oceny && t.prognoza_zysku && "uwagi" in t);
    assert.ok(p.indexOf("### Format odpowiedzi") > p.indexOf("### 7. Podsumowanie") && p.indexOf("### 7. Podsumowanie") > p.indexOf("Mój raport z liczbami"));
    const koniec = p.slice(p.lastIndexOf("\n") + 1);
    assert.ok(koniec.startsWith("Przed wysłaniem sprawdź") && koniec.includes('"podsumowanie" jest w środku tego samego obiektu'));
    assert.ok(r.includes("brak sygnału") || r.includes("przewartosciowanie") === false);
    assert.ok(!AI.prompt("ASML", null, []).includes('"podsumowanie"'));
    const odp = (m, s, pew) => "```json\n" + JSON.stringify(Object.assign({}, JSON_AI, { model: m, podsumowanie: { sugestia: s, pewnosc: pew, teza: "Teza " + m, za: ["a"], przeciw: ["b"],
        zgodnosc_z_metoda: { ocena: "częściowo", dlaczego: "x" }, fundamenty_vs_sentyment: { nastawienie: "negatywne", relacja: "fundamenty lepsze", w_cenie: "tak", opis: "o" },
        co_zmieni_ocene: [{ co: "marża < 20%", kiedy: "2027-04" }], rozbieznosci: [{ liczba: "…" }] } })) + "\n```";
    const jeden = AI.dane({ ai: odp("A", "dobra inwestycja", "wysoka"), ai_model: "A" });
    const s1 = AI.sugestia(jeden);
    assert.deepStrictEqual([s1.s, s1.n], ["dobra", 1]);
    assert.strictEqual(jeden.podsumowanie[0].sent.relacja, "fundamenty");
    assert.strictEqual(jeden.podsumowanie[0].rozb.length, 0);
    const dwa = AI.dane({ ai: odp("A", "dobra inwestycja", "niska"), ai_model: "A", ai_inne: [{ model: "B", ai: odp("B", "raczej nie", "niska") }] });
    assert.strictEqual(AI.sugestia(dwa).s, "slaba");     // remis → ostrożniej
    const esc = (x) => String(x);
    assert.ok(AI.znacznikSugestii(AI.sugestia(dwa), esc).includes("spór"));
    assert.ok(AI.podsumowanieHTML(jeden, esc).includes("Teza A"));
    assert.strictEqual(AI.sugestia(AI.dane({ ai: "```json\n" + JSON.stringify(JSON_AI) + "\n```" })), null);
    assert.strictEqual(AI.dane({ ai: odp("A", "dobra inwestycja | obserwuj | raczej nie", "wysoka") }).podsumowanie.length, 0);
});

test("prognoza tylko z EPS: zysk = EPS × liczba akcji (z odpowiedzi albo z kapitalizacji ÷ cena); same przychody → brak wyceny", () => {
    const AI = require("../../docs/js/ai.js");
    const w = (p) => ({ ai: JSON.stringify({ oceny: {}, prognoza_zysku: Object.assign({ zrodlo: "konsensus" }, p) }), ai_model: "A", ai_data: "2026-12-08" });
    assert.equal(AI.prognozaWyceny(w({ eps_nastepny_rok: 2, akcje_mln: 100 })).zysk, 200e6);
    const x = AI.prognozaWyceny(w({ eps_nastepny_rok: 19.27 }), 4.7e9);
    assert.ok(Math.abs(x.zysk - 19.27 * 4.7e9) < 1);
    assert.ok(x.zrodlo.includes("EPS × liczba akcji"));
    assert.equal(AI.prognozaWyceny(w({ eps_nastepny_rok: 19.27 })), null);   // bez liczby akcji nie da się przeliczyć
    assert.equal(AI.prognozaWyceny(w({ przychody_nastepny_rok_mln: 174450 })), null);
    assert.ok(AI.prompt("x").includes('"eps_nastepny_rok"'));
});

test("podsumowanie: teza wyróżniona, co zmieni ocenę posortowane po dacie, uwagi modelu zwinięte", () => {
    const AI = require("../../docs/js/ai.js");
    const a = AI.dane({ ai: JSON.stringify({ oceny: {}, podsumowanie: { sugestia: "obserwuj", pewnosc: "wysoka", teza: "T", za: ["a"], przeciw: ["b"], co_zmieni_ocene: [{ co: "później", kiedy: "2027-06" }, { co: "wcześniej", kiedy: "2026-12" }] }, uwagi: "U" }), ai_model: "GPT", ai_data: "2026-12-08" });
    const h = AI.podsumowanieHTML(a, (x) => String(x));
    assert.ok(h.includes('class="pods-teza"'));
    assert.ok(h.indexOf("wcześniej") < h.indexOf("później"));
    assert.ok(/<details class="pods-uwagi">[^]*U/.test(h));
});

test("cztery pytania uzupełniające (konkurencja, katalizator, nastroje, skok): w prompcie i w punktach, ale nigdy automatycznie", () => {
    assert.deepStrictEqual(AI.PYT_RYNEK.map(([k]) => k), ["konkurencja", "katalizator", "nastroje", "skok"]);
    assert.strictEqual(AI.PYT_KSIAZKA.length, 10);
    const n = AI.normalizuj({ oceny: { konkurencja: { ocena: "nie", pewnosc: "wysoka", uzasadnienie: "x" } } });
    assert.strictEqual(AI.pewna("konkurencja", n.oceny.konkurencja), false);
    const my = AI.zastosuj(n, { t: {}, d: {}, r: {}, rd: {} });
    assert.ok(!my.d.konkurencja);
});

test("prompt zbiorczy krótkiej listy: pytania miękkie dla każdej spółki, braki liczb tylko tam, gdzie są; podział odpowiedzi na analizę i dane", () => {
    const sp = [{ t: "AAA", n: "A", mc: 10e9, opis: "werdykt: spełnia", braki: "     2024-12-31: przychody 100, EBIT BRAK" }, { t: "BBB", n: "B", mc: 5e9, opis: "", braki: "" }];
    const p = AI.promptKrotka(sp, "USA", "2026-12-10", "DEFINICJE-X");
    assert.ok(p.includes("1. AAA — A") && p.includes("BRAKUJE LICZB") && p.includes("EBIT BRAK") && p.includes("DEFINICJE-X") && p.includes("CZĘŚĆ B"));
    assert.ok(p.includes("moje liczby są kompletne") || p.includes("Moje liczby są kompletne"));
    assert.ok(p.includes('"typ": "analiza_krotkiej_listy"') && p.includes('"oceny"') && p.includes('"dane_finansowe"') && p.includes('"prognoza_zysku"'));
    assert.ok(!AI.promptKrotka([{ t: "BBB", n: "B", mc: 1e9 }], "USA", "2026-12-10", "D").includes("CZĘŚĆ B"));
    const odp = JSON.stringify({ model: "M", data: "2026-12-10", spolki: [
        { ticker: "aaa", oceny: { rynek: { ocena: "tak", uzasadnienie: "x", pewnosc: "wysoka" } }, prognoza_zysku: { zysk_netto_nastepny_rok_mln: 400 }, dane_finansowe: { lata: [{ koniec: "2024-12-31", ebit: 50 }] } },
        { ticker: "ZZZ", oceny: {} }, { ticker: "BBB", dane_finansowe: null }] });
    const w = AI.rozdzielKrotka("```json\n" + odp + "\n```", ["AAA", "BBB", "CCC"]);
    assert.deepEqual(w.obce, ["ZZZ"]); assert.deepEqual(w.brak, ["BBB", "CCC"]); assert.equal(w.spolki.length, 1);
    assert.ok(w.spolki[0].miekka && w.spolki[0].dane);
    const wpis = AI.dodajOdpowiedz(null, w.spolki[0].miekka, "M", "2026-09-30", "2026-12-10");
    assert.equal(AI.dane(wpis).oceny.rynek.ocena, "tak");
    assert.ok(JSON.parse(w.spolki[0].dane).dane_finansowe.lata[0].ebit === 50);
});

test("USA: pytania o tezę i jakość biznesu, GPW bez zmian", () => {
    const gpw = AI.PYT_AI.map(([k]) => k);
    AI.ustawRynek("USA");
    try {
        const k = AI.PYT_AI.map(([x]) => x);
        for (const x of ["teza", "fosa", "konkurencja", "produkt", "fomo", "zlamanie"]) assert.ok(k.includes(x), x);
        assert.ok(!k.includes("monopol") && !k.includes("skok"));
        assert.deepEqual(AI.PYT_DECYZJE.map(([x]) => x), k);          // bez ROIC / ROE — liczy je ocena jakości
        const p = AI.prompt("MSFT (Microsoft)", null, [], null, "2026-12-16");
        for (const x of k.concat(["przewaga_zrodla", "zlamanie_tezy"])) assert.ok(p.includes(`"${x}"`), x);
        const n = AI.normalizuj({ oceny: { teza: { ocena: "tak" }, fomo: "nie" }, teza: { w_3_zdaniach: "Chmura rośnie.", co_musi_sie_udac: ["Azure"] },
            przewaga_zrodla: [{ zrodlo: "koszty zmiany", sila: "szeroka", dowod: "x" }, { zrodlo: "marka", sila: "brak" }],
            produkt: { wygrywa: "tak", dowody: ["retencja 120 %"] }, zlamanie_tezy: [{ zdarzenie: "spadek Azure", prog: "< 20 %" }] });
        assert.equal(n.oceny.teza.ocena, "tak"); assert.equal(n.oceny.fomo.ocena, "nie");
        assert.equal(n.teza.tekst, "Chmura rośnie."); assert.equal(n.przewaga.length, 1); assert.equal(n.przewaga[0].sila, "szeroka");
        const a = AI.agreguj([{ n, model: "A" }]);
        assert.equal(a.teza[0].model, "A"); assert.equal(a.zlamanie[0].prog, "< 20 %"); assert.equal(a.produkt[0].ocena, "tak");
    } finally { AI.ustawRynek("GPW"); }
    assert.deepEqual(AI.PYT_AI.map(([k]) => k), gpw);
    assert.ok(!AI.prompt("X", null, [], null).includes("przewaga_zrodla"));
});

test("USA: czerwone flagi jakości rozstrzyga AI — „groźne” potwierdza, „zdrowe” wyjaśnia", () => {
    const n = AI.normalizuj({ oceny: {}, wyjasnienia_flag: [
        { flaga: "[beneish] Beneish > −1,78", wyjasnienie: "należności rosną z hiperwzrostem", ocena: "zdrowe" },
        { flaga: "[emisja] Akcji przybywa", wyjasnienie: "SBC 20 % przychodów", ocena: "groźne" }] });
    const a = AI.agreguj([{ n, model: "A" }]);
    assert.deepEqual(AI.flagiJakosci(a, ["beneish", "emisja", "dlug"]), { beneish: "wyjasniona", emisja: "potwierdzona", dlug: "czeka" });
    assert.equal(AI.flagaPotwierdzona(a, ["beneish"]), false);
    assert.equal(AI.flagaPotwierdzona(a, ["emisja"]), true);
    assert.equal(AI.flagaPotwierdzona(null, ["emisja"]), false);
    AI.ustawRynek("USA");
    try {
        const p = AI.prompt("NVDA", null, ["[beneish] Beneish > −1,78"], null);
        assert.ok(p.includes("NIE odrzucam spółki automatycznie") && p.includes("[beneish]"));
    } finally { AI.ustawRynek("GPW"); }
});

test("USA: zbiorczy prompt skanera pyta o czerwone flagi spółek z listy", () => {
    const M = require("../../docs/js/metoda.js");
    const J = { flagi: ["beneish"], wsk: [{ k: "beneish", v: -1.16 }, { k: "accruals", v: 0.063 }, { k: "cfo_ni", v: 0.89 }] };
    const fl = M.flagiJakosciTekst(J);
    assert.equal(fl.length, 1);
    assert.ok(fl[0].startsWith("[beneish] ") && fl[0].includes("6,3"));
    const p = AI.promptKrotka([{ t: "NVDA", n: "NVIDIA", mc: 4e12, opis: "jakość 92/100", flagi: fl }, { t: "MSFT", n: "Microsoft", mc: 3e12, flagi: [] }], "USA", "2026-12-17");
    assert.ok(p.includes("CZERWONE FLAGI") && p.includes(fl[0]) && p.includes("NIE odrzucam spółki automatycznie"));
    assert.equal(p.split("CZERWONE FLAGI (wyjaśnij").length - 1, 1);
    const bez = AI.promptKrotka([{ t: "MSFT", n: "Microsoft", mc: 3e12, flagi: [] }], "USA", "2026-12-17");
    assert.ok(!bez.includes("CZERWONE FLAGI"));
    assert.deepEqual(M.flagiJakosciTekst({ flagi: [], wsk: [] }), []);
    // odpowiedź zbiorcza → wpis spółki → status flagi
    const odp = "```json\n" + JSON.stringify({ typ: "analiza_krotkiej_listy", model: "X", data: "2026-12-17", spolki: [{ ticker: "NVDA", oceny: { teza: "tak" },
        wyjasnienia_flag: [{ flaga: fl[0], wyjasnienie: "należności rosną z hiperwzrostem, DSO stabilne", ocena: "zdrowe" }] }] }) + "\n```";
    const r = AI.rozdzielKrotka(odp, ["NVDA"]);
    const a = AI.agreguj([{ n: AI.normalizuj(JSON.parse(r.spolki[0].miekka)), model: "X" }]);
    assert.deepEqual(AI.flagiJakosci(a, ["beneish"]), { beneish: "wyjasniona" });
});

test("silaTezy: Twoje decyzje, a bez nich propozycja AI (sekcje skanera)", () => {
    AI.ustawRynek("USA");
    const odp = (o) => JSON.stringify({ model: "Claude", oceny: Object.fromEntries(AI.PYT_AI.map(([k]) => [k, { ocena: o, pewnosc: "srednia" }])) });
    let w = AI.dodajOdpowiedz(undefined, odp("tak"), "", "2026-09-30", "2026-12-18");
    assert.strictEqual(AI.silaTezy(w), 1);
    w = AI.dodajOdpowiedz(undefined, odp("czesciowo"), "", "2026-09-30", "2026-12-18");
    assert.strictEqual(AI.silaTezy(w), 0.5);
    const k = AI.PYT_AI[0][0];
    w.d[k] = "ja"; w.t[k] = true;                                     // Twoja decyzja wygrywa z propozycją AI
    assert.ok(AI.silaTezy(w) > 0.5);
    assert.strictEqual(AI.silaTezy(undefined), null);
    AI.ustawRynek("GPW");
});

test("przyjmijSugestie: pytania bez decyzji dostają odpowiedź AI (d = zb), Twoich decyzji i „nie wiem” nie rusza", () => {
    const w = { ai: tekst, t: { monopol: false }, d: { monopol: "ja" }, r: {}, rd: {} };
    const { wpis, n } = AI.przyjmijSugestie(w);
    assert.strictEqual(n, 2);                                              // rynek (tak) i fosa (nie); monopol — Twoja decyzja, zarzad — „nie wiem”
    assert.strictEqual(AI.rozstrzygniecie(wpis, "rynek"), "tak");
    assert.strictEqual(AI.rozstrzygniecie(wpis, "fosa"), "nie");
    assert.strictEqual(AI.rozstrzygniecie(wpis, "monopol"), "nie");
    assert.strictEqual(AI.rozstrzygniecie(wpis, "zarzad"), "");
    assert.strictEqual(wpis.d.rynek, "zb");
    assert.strictEqual(AI.przyjmijSugestie(wpis).n, 0);                    // drugi raz nic
    // nowa odpowiedź AI zmienia przyjęte zbiorczo, ale nie Twoje
    const n2 = AI.normalizuj(Object.assign({}, JSON_AI, { oceny: Object.assign({}, JSON_AI.oceny, { rynek: { ocena: "częściowo" }, monopol: { ocena: "tak" } }) }));
    const z = AI.zastosuj(n2, wpis);
    assert.strictEqual(z.t.rynek, 0.5);
    assert.strictEqual(z.t.monopol, false);
    assert.strictEqual(AI.przyjmijSugestie({ t: {}, d: {} }).n, 0);       // bez analizy AI
    assert.strictEqual(Object.keys(AI.resetuj(wpis, false).d).includes("rynek"), false);
});

test("ocena prognoz: progi 5 / 10 / 10 %, kierunek rewizji, prompt i podział listy momentum", () => {
    const AI = require("../../docs/js/ai.js");
    const pr = (eps) => ({ wzrost_przychodow_2_lata_proc_rocznie: 7, wzrost_eps_2_lata_proc_rocznie: 14, wzrost_zysku_5_lat_proc_rocznie: 12, rewizja_eps_60_dni_proc: eps });
    const lista = AI.rozdzielListe(JSON.stringify({ model: "M", spolki: [{ ticker: "AAA", kurs_vs_fundamenty: { co_widzi_rynek: "x" }, prognoza_zysku: pr(3) }] }), ["AAA"]);
    const wpis = AI.dodajOdpowiedz(undefined, lista.spolki[0].tekst, "M", "", "2026-12-01");
    assert.equal(AI.ocenaPrognoz(wpis).etykieta, "▲▲ prognozy mocne i podnoszone");
    assert.equal(AI.prognozaWyceny(wpis), null);                        // prognozy z listy momentum nie wchodzą do wyceny
    wpis.ai_prog = [{ model: "N", data: "2026-12-05", ai: JSON.stringify({ prognoza_zysku: { rewizja_eps_60_dni_proc: -6 } }) }];
    assert.equal(AI.ocenaPrognoz(wpis).kierunek, "dol");                // nowsze pole wygrywa, reszta zostaje
    assert.equal(AI.ocenaPrognoz(wpis).wiersze[1].s, "ok");
    assert.equal(AI.ocenaPrognoz({}), null);
    const oc = (p) => AI.ocenaPrognoz({ ai_prog: [{ model: "S", data: "2026-12-01", ai: JSON.stringify({ prognoza_zysku: p }) }] });
    const bez = oc({ wzrost_eps_2_lata_proc_rocznie: "16,2%", wzrost_przychodow_2_lata_proc_rocznie: "ok. 12" });      // brak rewizji i 5 lat, liczby jako tekst
    assert.equal(bez.etykieta, "✓ prognozy dobre"); assert.equal(bez.liczby, "zysk +16,2% · przychody +12% · rewizje – brak danych");
    assert.equal(oc({ wzrost_eps_2_lata_proc_rocznie: 16, rewizja_eps_60_dni_proc: "−2.5 %" }).kierunek, "dol");
    assert.equal(oc({ rewizja_eps_60_dni_proc: 0.2 }).etykieta, "prognozy bez zmian");
    assert.deepEqual([oc({ wzrost_eps_2_lata_proc_rocznie: 4 }), oc({ rewizja_eps_60_dni_proc: -3 }), bez, oc({ wzrost_eps_2_lata_proc_rocznie: 4, rewizja_eps_60_dni_proc: 3 })].map((o) => o.kara), [1, 1, 0, 0]);
    assert.equal(AI.ocenaPrognoz({ ai_prog: [{ model: "S", data: "2026-11-01", ai: JSON.stringify({ prognoza_zysku: { wzrost_zysku_5_lat_proc_rocznie: 12 } }) }] }), null); assert.equal(AI.prognozyZnacznik(undefined), "");
    assert.ok(AI.promptLista([{ t: "AAA", opis: "A" }], "USA", "2026-12-07").includes("rewizja_przychodow_60_dni_proc"));
    assert.ok(!AI.promptLista([{ t: "PKN", opis: "O" }], "GPW", "2026-12-07").includes("prognoza_zysku"));
});
