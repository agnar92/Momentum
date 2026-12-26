"use strict";
/* Etap 152 — Ichimoku (Hosoda): fale, zasięgi, cel i stop. Silnik: ichimoku_silnik.js (docs/js/ichimoku.js z origin/main), bez zmian.
   Użycie: node d57_hosoda.js usa dzienne.jsonl wyjscie.json   |   node d57_hosoda.js gpw katalog_json wyjscie.json
   Bez zaglądania w przyszłość: próg zygzaka, zygzak i „osiągnięty” liczone na prefiksie świec <= k. */
const fs = require("fs");
const path = require("path");
const ICHI = require("./ichimoku_silnik.js");
const ok = (v) => typeof v === "number" && Number.isFinite(v);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const MAXTYG = 52, POCZ = 26, START = "2015-01-01";

function med(arr) { const r = arr.filter((v) => ok(v) && v > 0).sort((a, b) => a - b); return r.length ? r[Math.floor(r.length / 2)] : 0.05; }
function tygodnie(d) { // dzienne → tygodniowe (pn–pt), etykieta = ostatnia sesja tygodnia; niepełny ostatni tydzień pominięty
    const out = []; let cur = null, key = null, ostPe = null;
    const klucz = (x) => { const t = Date.parse(x + "T00:00:00Z"); const dow = (new Date(t).getUTCDay() + 6) % 7; return Math.floor((t - dow * 86400000) / 86400000); };
    for (let i = 0; i < d.length; i++) {
        const k = klucz(d[i].x);
        if (k !== key) { if (cur) out.push(cur); cur = { x: d[i].x, o: d[i].o, h: d[i].h, l: d[i].l, c: d[i].c, i0: i, i1: i }; key = k; }
        else { cur.x = d[i].x; cur.h = Math.max(cur.h, d[i].h); cur.l = Math.min(cur.l, d[i].l); cur.c = d[i].c; cur.i1 = i; }
    }
    if (cur) out.push(cur);
    const dow = (new Date(Date.parse(d[d.length - 1].x + "T00:00:00Z")).getUTCDay() + 6) % 7;
    if (dow < 4) out.pop(); // ostatni tydzień niepełny (dane kończą się przed piątkiem)
    return out;
}
/** 5 sygnałów jak w ICHI.odczyt, liczone na pełnych liniach (przyczynowo: wartość w k zależy od świec <= k). */
function sygnaly(sw, L, k) {
    const c = sw[k].c, a = L.a[k], b = L.b[k];
    if (!ok(a) || !ok(b) || !ok(L.tenkan[k]) || !ok(L.kijun[k]) || k < ICHI.PRZESUN) return 0;
    const fa = L.a[k + ICHI.PRZESUN], fb = L.b[k + ICHI.PRZESUN];
    if (!ok(fa) || !ok(fb)) return 0;
    return (c > Math.max(a, b) ? 1 : 0) + (L.tenkan[k] >= L.kijun[k] ? 1 : 0) + (c / sw[k - ICHI.PRZESUN].c - 1 >= 0 ? 1 : 0) + (fa >= fb ? 1 : 0) + (c / L.kijun[k] - 1 >= 0 ? 1 : 0);
}
function stan(sw, k) { // fala na prefiksie świec <= k: {A,B,C,zas} albo null
    const pre = sw.slice(0, k + 1), p = clamp(3 * med(pre.map((b) => (b.h - b.l) / b.c)), 0.08, 0.30);
    const lista = ICHI.piwoty(pre, p).lista;
    if (lista.length < 3) return null;
    const [A, B, C] = lista.slice(-3);
    if (C.typ !== "L" || B.typ !== "H" || A.typ !== "L") return null;
    return { A, B, C, zas: ICHI.zasiegi(A, B, C, pre).lista };
}

/** Sygnały tygodniowe fal: {war: 0|B|NT} → wejścia. */
function sygnalyTyg(sw) {
    const L = ICHI.linie(sw, "t"), wej = { "0": new Set(), B: new Set(), NT: new Set() }, out = [];
    for (let k = 60; k < sw.length; k++) {
        if (sw[k].x < START && false) continue;
        if (sygnaly(sw, L, k) !== 5) continue;
        const s = stan(sw, k);
        if (!s || k <= s.C.i || k - s.C.i > POCZ) continue;
        const c = sw[k].c, B = s.B.cena, nt = s.zas.find((z) => z.k === "NT");
        const ntv = nt && ok(nt.v) ? nt.v : null;
        const war = [];
        if (c <= B) war.push("0");
        if (c > B) war.push("B");
        if (ntv != null && c > Math.max(ntv, B)) war.push("NT");
        for (const w of war) {
            if (wej[w].has(s.C.i)) continue;
            wej[w].add(s.C.i);
            const poziom = w === "NT" ? Math.max(ntv, B) : B;
            const cele = s.zas.filter((z) => ok(z.v) && !z.osiag && z.v > c).sort((p, q) => p.v - q.v);
            out.push({ w, k, C: s.C.cena, Ci: s.C.i, B, A: s.A.cena, NT: ntv, ntB: ntv != null ? ntv > B : null, poziom,
                zas: s.zas.filter((z) => ok(z.v)).map((z) => [z.k, z.v, z.osiag ? z.osiag.i : null]), cel: cele.length ? cele[0].v : null, celK: cele.length ? cele[0].k : null });
        }
    }
    return out;
}
function test1(sw, sig) { // wyjścia tygodniowe
    const res = [];
    for (const s of sig) {
        if (s.cel == null) continue;
        const e = sw[s.k].c, R = e - s.C;
        if (!(R > 0)) continue;
        let kind = null, ex = null, j = s.k + 1;
        for (; j < sw.length; j++) {
            if (sw[j].h >= s.cel) { kind = "cel"; ex = s.cel; break; }
            if (sw[j].c < s.C) { kind = "stop"; ex = sw[j].c; break; }
            if (j - s.k >= MAXTYG) { kind = "czas"; ex = sw[j].c; break; }
        }
        if (!kind) { res.push({ w: s.w, ntB: s.ntB, d: sw[s.k].x, open: 1 }); continue; }
        res.push({ w: s.w, ntB: s.ntB, d: sw[s.k].x, dx: sw[j].x, e, C: s.C, cel: s.cel, kind, ex, tyg: j - s.k, pct: ex / e - 1, r: (ex - e) / R });
    }
    return res;
}

// ---------- dzienne (test 2) ----------
function atr14(d) { const tr = d.map((b, i) => i ? Math.max(b.h - b.l, Math.abs(b.h - d[i - 1].c), Math.abs(b.l - d[i - 1].c)) : b.h - b.l); return tr.map((_, i) => i < 14 ? null : tr.slice(i - 13, i + 1).reduce((s, v) => s + v, 0) / 14); }
function stopB(d, id, cl) {
    const pre = d.slice(Math.max(0, id - 399), id + 1), p = clamp(3 * med(pre.map((b) => (b.h - b.l) / b.c)), 0.05, 0.20);
    const lista = ICHI.piwoty(pre, p).lista;
    for (let q = lista.length - 1; q >= 0; q--) if (lista[q].typ === "L" && lista[q].cena < cl) return lista[q].cena;
    return null;
}
function test2(d, sw, sig, daily) {
    const { L, atr } = daily, res = [], idxDzien = new Map(d.map((b, i) => [b.x, i]));
    const THR = [3, 5, 10];
    for (const s of sig) {
        if (s.w === "0") continue;
        const k = s.k, wk = sw[k];
        let konOkna = sw.length - 1, limit = Math.min(sw.length - 1, k + MAXTYG);
        let wEnd = null;
        for (let j = k + 1; j <= limit; j++) if (sw[j].c < s.C) { wEnd = j; break; }
        const oknoKon = wEnd != null ? sw[wEnd].x : sw[limit].x;      // ostatni dzień, w którym wolno wejść (data etykiety tygodnia)
        const wKon = k + MAXTYG;                                      // limit czasu
        if (wKon > sw.length - 1) { /* okno wykracza poza dane: transakcje niezamknięte oznaczymy open */ }
        const limitDzien = wKon <= sw.length - 1 ? idxDzien.get(sw[wKon].x) : null;
        const i0 = sw[k].i1 + 1;
        let hh = -Infinity; const pocz = sw[s.Ci].i1 + 1;
        for (let q = pocz; q < i0; q++) hh = Math.max(hh, d[q].h);
        const wejscia = {}; // klucz stop|thr|f5 → indeks dnia
        for (let id = i0; id < d.length && d[id].x <= oknoKon; id++) {
            hh = Math.max(hh, d[id].h);
            const cl = d[id].c;
            if (cl <= s.poziom) continue;
            const cele = s.zas.filter((z) => z[1] > cl && z[1] > hh).sort((p, q) => p[1] - q[1]);
            if (!cele.length) continue;
            const cel = cele[0][1], A = atr[id];
            if (!ok(A) || A < 0.005 * cl) continue;
            const stops = {};
            const kj = L.kijun[id]; if (ok(kj)) { const v = kj - 0.5 * A; if (v < cl) stops.A = v; }
            const need = THR.some((t) => !wejscia["B|" + t + "|0"] || !wejscia["A|" + t + "|0"] || !wejscia["B|" + t + "|1"] || !wejscia["A|" + t + "|1"]);
            if (need) { const sb = stopB(d, id, cl); if (sb != null && sb - 0.5 * A < cl) stops.B = sb - 0.5 * A; }
            const f5 = sygnaly(d, L, id) === 5 ? 1 : 0;
            for (const st of Object.keys(stops)) {
                const rr = (cel - cl) / (cl - stops[st]);
                for (const t of THR) if (rr >= t) {
                    for (const f of f5 ? [0, 1] : [0]) { const key = st + "|" + t + "|" + f; if (!wejscia[key]) wejscia[key] = { id, cel, stop: stops[st], rr, f5 }; }
                }
            }
        }
        for (const key of Object.keys(wejscia)) {
            const [st, t, f] = key.split("|"), en = wejscia[key], e = d[en.id].c, R = e - en.stop;
            let kind = null, ex = null, j = en.id + 1;
            for (; j < d.length; j++) {
                const b = d[j];
                if (b.l <= en.stop) { kind = "stop"; ex = Math.min(b.o, en.stop); break; }
                if (b.h >= en.cel) { kind = "cel"; ex = en.cel; break; }
                if (limitDzien != null && j >= limitDzien) { kind = "czas"; ex = b.c; break; }
            }
            if (!kind) { res.push({ w: s.w, stop: st, thr: +t, f5: +f, d: d[en.id].x, open: 1 }); continue; }
            res.push({ w: s.w, stop: st, thr: +t, f5: +f, d: d[en.id].x, dx: d[j].x, e, cel: en.cel, kind, ex, ses: j - en.id, pct: ex / e - 1, r: (ex - e) / R, rr: en.rr, st: en.stop });
        }
    }
    return res;
}

function daneUsa(plik) {
    return fs.readFileSync(plik, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
}
function main() {
    const [tryb, wej, wyj] = process.argv.slice(2);
    const out = { t1: [], t2: [], uzyte: [], odrzucone: 0 };
    const przetworz = (t, d, dzienne) => {
        const sw = dzienne ? tygodnie(d) : d;
        if (sw.length < 100) { out.odrzucone++; return; }
        const sig = sygnalyTyg(sw);
        for (const r of test1(sw, sig)) { r.t = t; out.t1.push(r); }
        if (dzienne) {
            const Ld = ICHI.linie(d, "d"), daily = { L: Ld, atr: atr14(d) };
            for (const r of test2(d, sw, sig, daily)) { r.t = t; out.t2.push(r); }
        }
        out.uzyte.push({ t, od: sw[0].x, do: sw[sw.length - 1].x, sygnaly: sig.length });
    };
    if (tryb === "usa") {
        const lista = daneUsa(wej);
        const sh = process.argv[5] ? process.argv[5].split("/").map(Number) : [0, 1];
        lista.forEach((s, ix) => {
            if (ix % sh[1] !== sh[0]) return;
            const d = s.x.map((x, i) => ({ x, o: s.o[i], h: s.h[i], l: s.l[i], c: s.c[i] }));
            przetworz(s.t, d, true);
        });
    } else {
        for (const f of fs.readdirSync(wej).filter((n) => n.endsWith(".json"))) {
            const j = JSON.parse(fs.readFileSync(path.join(wej, f), "utf8"));
            const sw = ICHI.dekoduj(j.w);
            if (!sw.length || ICHI.skoki(sw).length) { out.odrzucone++; continue; }
            // tygodniowe z pliku: i0/i1 nieużywane w teście 1
            przetworz(f.replace(".json", ""), sw, false);
        }
    }
    fs.writeFileSync(wyj, JSON.stringify(out));
    console.log("spółek:", out.uzyte.length, "odrzucone:", out.odrzucone, "t1:", out.t1.length, "t2:", out.t2.length);
}
if (require.main === module) main();
module.exports = { tygodnie, sygnaly, stan, sygnalyTyg, test1, atr14, stopB, med, clamp };
