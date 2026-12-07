"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const KW = require("../../docs/js/kwartal.js");
const KOPIA = require("../../docs/js/kopia.js");

function magazyn() { const m = new Map(); return { getItem: (k) => m.has(k) ? m.get(k) : null, setItem: (k, v) => m.set(k, String(v)) }; }
const w = (t, o) => Object.assign({ t, n: t + " Inc", wd: "spelnia", et: "odpowiednio", sz: ["ok", "ok"], kw: "2026-09-30", cena: 100, cz: 20, wz: 0.2, r6: 0.1, r1: 0.2 }, o);

test("kolejka: portfel z sygnałem sprzedaży pierwszy, zmiany od decyzji, nowe raporty, kandydaci, bez zmian na końcu", () => {
    const st = magazyn();
    const wiersze = {
        USA: [w("SELL", { sz: ["nie", "ok"] }), w("ZMIANA", { et: "drogo" }), w("KW", { kw: "2026-12-31" }), w("CICHA"), w("KAND1", { kl: 1, et: "atrakcyjnie" }), w("KAND2", { kl: 1, et: "bardzo_tanio" }), w("GW")],
        GPW: [],
    };
    const snap = (x, kw) => Object.assign({ decyzja: "trzymaj", notatka: "", data: "2026-10-15" }, KW.migawka(x), kw ? { kw } : {});
    KW.zapiszDecyzje(st, "USA:ZMIANA", snap(w("ZMIANA")));
    KW.zapiszDecyzje(st, "USA:KW", snap(w("KW")));
    KW.zapiszDecyzje(st, "USA:CICHA", snap(w("CICHA")));
    KW.zapiszDecyzje(st, "USA:SELL", snap(w("SELL")));
    const pf = ["SELL", "ZMIANA", "KW", "CICHA"].map((t) => ({ t, market: "USA" }));
    const kol = KW.kolejka(wiersze, pf, ["USA:GW"], {}, st, "2026-12-07");
    assert.deepEqual(kol.map((x) => x.t), ["SELL", "ZMIANA", "KW", "KAND2", "KAND1", "GW", "CICHA"]);
    assert.deepEqual(kol.map((x) => x.prio), [1, 2, 3, 5, 5, 6, 9]);
    assert.match(kol[1].powody[0], /wycena odpowiednio → drogo/);
    assert.match(kol[2].powody[0], /nowy raport kwartalny \(2026-12-31\)/);
    assert.equal(kol[0].sug.k, "sprzedaj");
    assert.equal(kol[3].sug.k, "kandydat");
    assert.equal(kol[6].sug.k, "dokup");   // spełnia + wycena odpowiednio, bez sygnałów
    // paczki: krótki przegląd dla portfela z powodem, analiza miękka dla kandydatów (brak analizy miękkiej) i portfela bez niej
    const pk = KW.paczki(kol);
    assert.deepEqual(pk.delta.map((g) => g.map((x) => x.t)), [["SELL", "ZMIANA", "KW"]]);
    assert.deepEqual(pk.miekka.flat().map((x) => x.t), ["SELL", "ZMIANA", "KW", "KAND2", "KAND1"]);
    assert.equal(pk.miekka[0].length, 2);
    // decyzja dziś → spółka zostaje na miejscu z ✓; następnego dnia wypada do „bez zmian”
    KW.zapiszDecyzje(st, "USA:KW", Object.assign(snap(w("KW", { kw: "2026-12-31" })), { data: "2026-12-07" }));
    const k2 = KW.kolejka(wiersze, pf, ["USA:GW"], {}, st, "2026-12-07").find((x) => x.t === "KW");
    assert.deepEqual([k2.prio, k2.zrobione], [3, true]);
    assert.equal(KW.kolejka(wiersze, pf, ["USA:GW"], {}, st, "2026-12-08").find((x) => x.t === "KW").prio, 9);
});

test("sugestia metody: odrzuć w portfelu, brak danych, obserwowana", () => {
    assert.equal(KW.sugMetody(w("A", { wd: "odrzuc" }), true).k, "sprawdz");
    assert.equal(KW.sugMetody(w("A", { et: "drogo" }), true).k, "trzymaj");
    assert.equal(KW.sugMetody(null, true).k, "brak");
    assert.equal(KW.sugMetody(w("A", { wd: "obserwuj" }), false).k, "obserwuj");
    assert.match(KW.sugMetody(w("A", { sz: ["ok", "nie"] }), true).dl, /wycena wyprzedza/);
});

test("sugestia AI: głosy, spór, remis → ostrożniej", () => {
    assert.equal(KW.sugAI([]), null);
    const s = KW.sugAI([{ model: "a", k: "trzymaj" }, { model: "b", k: "trzymaj" }, { model: "c", k: "dokup" }]);
    assert.deepEqual([s.k, s.n, s.spor], ["trzymaj", 3, true]);
    assert.equal(KW.sugAI([{ model: "a", k: "dokup" }, { model: "b", k: "sprzedaj" }]).k, "sprzedaj");
});

test("prompty mówią, co oddać, i zawierają nasze twarde dane", () => {
    const x = { id: "USA:A", t: "A", rynek: "USA", w: w("A"), pf: true, kl: false, dec: { data: "2026-10-15", decyzja: "trzymaj", notatka: "chmura rośnie", kw: "2026-06-30" } };
    const k = { metoda: { kwartaly: [{ kw: "2026-09-30", przychody_rr: 0.12, ebit_rr: -0.03 }] } };
    const d = KW.promptDelta([{ x, k, poz: { thesis: "lider chmury" } }], "2026-12-07");
    assert.match(d, /CO MASZ MI ODDAĆ: wyłącznie JEDEN blok kodu ```json/);
    assert.match(d, /"typ": "przeglad_kwartalny"/);
    assert.match(d, /przychody r\/r 12\.0%, EBIT r\/r -3\.0%/);
    assert.match(d, /moja teza zakupu: „lider chmury”/);
    assert.match(d, /mój ostatni przegląd: 2026-10-15, decyzja: Trzymaj \(„chmura rośnie”\)/);
    assert.match(d, /nie podawaj wielkości pozycji/);
    const m = KW.promptMiekka([{ x, k }, { x: Object.assign({}, x, { t: "B", id: "USA:B" }) }], "2026-12-07");
    assert.match(m, /"oceny"/);
    assert.match(m, /"typ": "analiza_miekka"/);
    const p = KW.promptPrzeciw({ x, k }, "2026-12-07");
    assert.match(p, /dalszemu trzymaniu/);
    assert.match(p, /"ticker": "A", "rynek": "USA"/);
});

test("wczytanie: kilka bloków, typy rozpoznane po polach, obce pominięte, błąd z diagnozą", () => {
    const t = `Oto wynik:
\`\`\`json
{"typ": "przeglad_kwartalny", "model": "GPT-6", "data": "2026-12-06", "spolki": [
 {"ticker": "A", "rynek": "USA", "prognozy": {"kierunek": "podniesione", "co": "EPS 5 → 5,5"}, "teza": {"stan": "działa", "dlaczego": "x"},
  "sugestia": {"kierunek": "Trzymaj", "dlaczego": "y"}, "nowe_dobre": ["a"], "zrodla": ["https://sec.gov/x"]},
 {"ticker": "ZZZ", "sugestia": {"kierunek": "dokup"}},]}
\`\`\`
\`\`\`json
{"typ": "przeciw", "model": "Claude", "spolki": [{"ticker": "B.WA", "przeciw": [{"argument": "dług", "waga": "duża"}]}]}
\`\`\``;
    const r = KW.wczytaj(t, ["USA:A", "GPW:B"]);
    assert.deepEqual(r.wpisy.map((e) => [e.id, e.typ, e.obiekt.model]), [["USA:A", "delta", "GPT-6"], ["GPW:B", "przeciw", "Claude"]]);
    assert.deepEqual(r.obce, ["ZZZ"]);
    assert.equal(r.data, "2026-12-06");
    const n = KW.normDelta(r.wpisy[0].obiekt);
    assert.deepEqual([n.sug.k, n.teza.s, n.prog.k, n.dobre.length], ["trzymaj", "dziala", "podniesione", 1]);
    assert.match(KW.wczytaj("zwykły tekst", ["USA:A"]).blad, /nie ma JSON-a/);
    const mk = KW.wczytaj(JSON.stringify({ model: "M", spolki: [{ ticker: "A", oceny: { rynek_rosnie: { ocena: "tak" } } }] }), ["USA:A"]);
    assert.equal(mk.wpisy[0].typ, "miekka");
});

test("odpowiedzi i decyzje: zastępowanie, dziennik, scalanie kopii", () => {
    const st = magazyn();
    KW.zapiszOdp(st, "USA:A", "delta", "GPT", "2026-09-30", "2026-10-20", { sugestia: { kierunek: "dokup" } });
    KW.zapiszOdp(st, "USA:A", "delta", "GPT", "2026-09-30", "2026-10-21", { sugestia: { kierunek: "trzymaj" } });
    KW.zapiszOdp(st, "USA:A", "delta", "GPT", "2026-12-31", "2027-02-01", { sugestia: { kierunek: "sprzedaj" } });
    const o = KW.odpowiedzi(st, "USA:A", "delta");
    assert.deepEqual(o.map((x) => x.n.sug.k), ["sprzedaj"]);   // najnowsza na model
    assert.equal(JSON.parse(st.getItem(KW.KEY_ODP))["USA:A"].length, 2);
    KW.zapiszDecyzje(st, "USA:A", { data: "2026-10-21", decyzja: "trzymaj" });
    KW.zapiszDecyzje(st, "USA:A", { data: "2026-10-21", decyzja: "dokup" });
    assert.deepEqual(KW.decyzje(st, "USA:A").map((d) => d.decyzja), ["dokup"]);
    const dz = KW.dziennik(st);
    assert.deepEqual(dz.map((x) => [x.zr, x.decyzja]).sort(), [["ja", "dokup"], ["kwartal", "sprzedaj"]]);
    // kopia: decyzje i odpowiedzi z obu urządzeń
    const l = { [KW.KEY_DEC]: { "USA:A": [{ data: "2026-10-21", decyzja: "dokup" }] } };
    const f = { [KW.KEY_DEC]: { "USA:A": [{ data: "2026-11-01", decyzja: "trzymaj" }], "USA:B": [{ data: "2026-11-01", decyzja: "obserwuj" }] } };
    const out = KOPIA.polacz(l, f)[KW.KEY_DEC];
    assert.equal(out["USA:A"].length, 2);
    assert.equal(out["USA:B"].length, 1);
});

test("zmiany od ostatniej decyzji", () => {
    const dec = Object.assign({ data: "2026-10-01" }, KW.migawka(w("A")));
    const z = KW.zmiany(dec, w("A", { wd: "odrzuc", cena: 80, kw: "2026-12-31", sz: ["nie", "ok"] }));
    assert.deepEqual(z.map((x) => x.co), ["Werdykt", "Sygnał: nie dowozi", "Raport kwartalny", "Kurs"]);
    assert.equal(z[0].zle, true);
    assert.ok(Math.abs(z[3].zm + 0.2) < 1e-9);
});
