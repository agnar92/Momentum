"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const K = require("../../docs/js/kopia.js");

// magazyn jak localStorage
function magazyn(o) {
    const m = new Map(Object.entries(o || {}));
    return { get length() { return m.size; }, key: (i) => [...m.keys()][i], getItem: (k) => m.has(k) ? m.get(k) : null,
        setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k), m };
}

test("eksport: tylko klucze aplikacji, motyw jako zwykły tekst", () => {
    const st = magazyn({ fundamenta_motyw: "ciemny", fundamenta_portfel: JSON.stringify({ pozycje: [{ t: "A" }] }), inny: "x" });
    const d = K.zbierz(st);
    assert.equal(d.aplikacja, "fundamenta");
    assert.deepEqual(Object.keys(d.klucze).sort(), ["fundamenta_motyw", "fundamenta_portfel"]);
    assert.deepEqual(d.surowe, ["fundamenta_motyw"]);
    assert.throws(() => K.wczytaj('{"x": 1}'), /nie jest kopia/);
    assert.throws(() => K.wczytaj("nie json"), /JSON/);
});

test("łączenie: odpowiedzi AI z obu urządzeń, nowsza wygrywa, decyzje z pliku, notatki razem", () => {
    const lok = { "USA:A": { ai: "stara-claude", ai_model: "Claude", ai_data: "2026-11-01", ai_kw: "2026-09-30", t: { rynek: 1, moat: 0 }, d: { rynek: "ja" }, notatki: "PC",
        ai_kurs: [{ model: "GPT", data: "2026-11-02", ai: "k-stara" }] }, "USA:B": { ai: "b", ai_model: "X" } };
    const imp = { "USA:A": { ai: "nowa-gpt", ai_model: "GPT", ai_data: "2026-12-01", ai_kw: "2026-09-30", t: { moat: 1 }, d: { moat: "ja" }, notatki: "telefon",
        ai_kurs: [{ model: "GPT", data: "2026-12-05", ai: "k-nowa" }, { model: "Gemini", data: "2026-12-01", ai: "g" }] }, "GPW:C": { ai: "c" } };
    const out = K.polacz({ fundamenta_analiza_v1: lok, fundamenta_motyw: "jasny" }, { fundamenta_analiza_v1: imp, fundamenta_motyw: "ciemny" }).fundamenta_analiza_v1;
    const a = out["USA:A"];
    assert.equal(a.ai, "nowa-gpt");
    assert.deepEqual(a.ai_inne.map((e) => [e.model, e.ai]), [["Claude", "stara-claude"]]);       // starsza innego modelu nie ginie
    assert.deepEqual(a.ai_kurs.map((e) => e.ai).sort(), ["g", "k-nowa"]);
    assert.deepEqual(a.t, { rynek: 1, moat: 1 });
    assert.equal(a.notatki, "telefon\n---\nPC");
    assert.ok(out["USA:B"] && out["GPW:C"]);
});

test("import: łączenie portfela i list, ustawienia zostają; zastąp wszystko", () => {
    const st = magazyn({ fundamenta_motyw: "jasny", fundamenta_portfel: JSON.stringify({ pozycje: [{ t: "A", market: "USA", shares: 1, thesis: "x" }] }),
        fundamenta_obserwowane_v3: JSON.stringify(["USA:A"]), fundamenta_przeglad_obs_v1: JSON.stringify([{ t: "Z", market: "USA" }]) });
    const plik = { aplikacja: "fundamenta", surowe: ["fundamenta_motyw"], klucze: { fundamenta_motyw: "ciemny",
        fundamenta_portfel: { pozycje: [{ t: "A", market: "USA", shares: 5 }, { t: "PKN", market: "GPW", shares: 2 }] },
        fundamenta_obserwowane_v3: ["USA:A", "GPW:PKN"], fundamenta_przeglad_obs_v1: [{ t: "Y", market: "USA" }],
        fundamenta_przeglad_v1: { "USA:A": { odp: [{ model: "M", data: "2026-12-01", ai: "1" }] } } } };
    K.importuj(st, plik, "polacz");
    const pf = JSON.parse(st.getItem("fundamenta_portfel"));
    assert.deepEqual(pf.pozycje.map((p) => [p.t, p.shares, p.thesis]), [["A", 5, "x"], ["PKN", 2, undefined]]);
    assert.deepEqual(JSON.parse(st.getItem("fundamenta_obserwowane_v3")), ["USA:A", "GPW:PKN"]);
    assert.deepEqual(JSON.parse(st.getItem("fundamenta_przeglad_obs_v1")).map((x) => x.t), ["Z", "Y"]);
    assert.equal(st.getItem("fundamenta_motyw"), "jasny");
    assert.ok(JSON.parse(st.getItem("fundamenta_przeglad_v1"))["USA:A"]);
    K.importuj(st, plik, "zastap");
    assert.equal(st.getItem("fundamenta_motyw"), "ciemny");
    assert.equal(JSON.parse(st.getItem("fundamenta_portfel")).pozycje.length, 2);
    assert.match(K.opis(plik.klucze), /portfel: 2 pozycji/);
});

test("reset: „ai” kasuje odpowiedzi AI i automatyczne decyzje, zostawia decyzje użytkownika, notatki i portfel; „wszystko” czyści wszystko", () => {
    const st = () => magazyn({
        fundamenta_analiza_v1: JSON.stringify({ "USA:A": { ai: "x", ai_model: "GPT", ai_data: "2026-12-01", ai_kw: "2026-09-30", ai_inne: [{}], ai_kurs: [{}], ai_prog: [{}],
            t: { rynek: false, moat: true }, d: { rynek: "auto", moat: "ja" }, r: { kurs: "trwale" }, rd: { kurs: "auto" }, notatki: "moje", wycena: { zysk: 5 } } }),
        fundamenta_przeglad_v1: JSON.stringify({ "USA:A": { odp: [{}] } }), fundamenta_uzupelnienia_v1: "{}", fundamenta_porownanie_v1: "{}", fundamenta_migawka_v1: "{}",
        fundamenta_portfel: JSON.stringify({ pozycje: [{ t: "A" }] }), fundamenta_motyw: "ciemny", inny: "x" });
    const a = st();
    K.zeruj(a, "ai");
    const w = JSON.parse(a.getItem("fundamenta_analiza_v1"))["USA:A"];
    assert.deepEqual(Object.keys(w).sort(), ["d", "notatki", "r", "rd", "t", "wycena"]);
    assert.deepEqual(w.d, { moat: "ja" });
    assert.deepEqual(w.t, { moat: true });
    assert.deepEqual(w.rd, {});
    assert.equal(w.notatki, "moje");
    ["fundamenta_przeglad_v1", "fundamenta_uzupelnienia_v1", "fundamenta_porownanie_v1", "fundamenta_migawka_v1"].forEach((k) => assert.equal(a.getItem(k), null, k));
    assert.ok(a.getItem("fundamenta_portfel") && a.getItem("fundamenta_motyw"));
    const b = st();
    K.zeruj(b, "wszystko");
    assert.deepEqual([...b.m.keys()], ["inny"]);
});

test("gist: token nie trafia do kopii, wysyłka łączy z gistem (wygrywa to urządzenie)", () => {
    const m = { fundamenta_gist: JSON.stringify({ token: "x" }), fundamenta_portfel: JSON.stringify({ pozycje: [{ t: "A" }] }) };
    const st = { get length() { return Object.keys(m).length; }, key: (i) => Object.keys(m)[i], getItem: (k) => m[k] ?? null };
    const z = K.zbierz(st);
    assert.strictEqual("fundamenta_gist" in z.klucze, false);
    const lok = { fundamenta_analiza_v1: { "USA:A": { t: { teza: true }, d: { teza: "ja" } } } };
    const zd = { fundamenta_analiza_v1: { "USA:A": { t: { teza: false }, d: { teza: "ja" } }, "USA:B": { t: {}, d: {} } }, fundamenta_obserwowane_v3: ["X"] };
    const w = K.doWyslania(lok, zd);
    assert.strictEqual(w.fundamenta_analiza_v1["USA:A"].t.teza, true);
    assert.ok(w.fundamenta_analiza_v1["USA:B"]);
    assert.deepStrictEqual(w.fundamenta_obserwowane_v3, ["X"]);
});

test("łączenie: lista roczna — nowsza zmiana wygrywa, usunięta spółka nie wraca", () => {
    const k = "fundamenta_lista_roczna_v1", x = (zm, o) => ({ kto: { "USA:A": Object.assign({ t: "A", market: "USA", zm }, o) } });
    const out = K.polacz({ [k]: x("2027-01-02", { usun: true }) }, { [k]: x("2027-01-01") });
    assert.equal(out[k].kto["USA:A"].usun, true);
    assert.equal(K.polacz({ [k]: x("2027-01-01") }, { [k]: x("2027-01-02", { st: "sprawdz" }) })[k].kto["USA:A"].st, "sprawdz");
});
