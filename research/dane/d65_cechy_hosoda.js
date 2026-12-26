"use strict";
/* Etap 153: cechy Hosody w każdym miesiącu (dane ≤ q). Użycie: node d65_cechy_hosoda.js miesieczne.jsonl wyjscie.jsonl [shard/n] */
const fs = require("fs");
const ICHI = require("./ichimoku_silnik.js");
const H = require("./d57_hosoda.js");
const ok = (v) => typeof v === "number" && Number.isFinite(v);
const [, , fm, wyj, shard] = process.argv;
const sh = shard ? shard.split("/").map(Number) : [0, 1];
const lines = fs.readFileSync(fm, "utf8").split("\n").filter(Boolean);
const out = [];
const KIH = [9, 17, 26, 33, 42, 51];
lines.forEach((l, ix) => {
    if (ix % sh[1] !== sh[0]) return;
    const o = JSON.parse(l); const sm = ICHI.dekoduj(o.m); if (sm.length < 70) return;
    const Lm = ICHI.linie(sm, "m"), n = sm.length, rows = [];
    const ranges = sm.map((b) => (b.h - b.l) / b.c);
    for (let q = 59; q < n - 0; q++) {
        const c = sm[q].c, ym = sm[q].x.slice(0, 7);
        const r = { ym, c, h: sm[q].h, l: sm[q].l };
        r.m6 = q >= 6 ? c / sm[q - 6].c - 1 : null;
        r.m12 = q >= 12 ? c / sm[q - 12].c - 1 : null;
        let s = 0; for (let j = q - 9; j <= q; j++) s += sm[j].c; r.sma10 = s / 10;
        const a = Lm.a[q], b = Lm.b[q];
        if (ok(a) && ok(b)) { r.top = Math.max(a, b); r.bot = Math.min(a, b); }
        r.tk = ok(Lm.tenkan[q]) && ok(Lm.kijun[q]) ? (Lm.tenkan[q] >= Lm.kijun[q] ? 1 : 0) : null;
        r.ch = q >= 26 ? (c >= sm[q - 26].c ? 1 : 0) : null;
        const pre = sm.slice(0, q + 1), p = H.clamp(3 * H.med(ranges.slice(0, q + 1)), 0.08, 0.50);
        const pv = ICHI.piwoty(pre, p), f = ICHI.fala(pv); r.wt = f.typ;
        const Ls = pv.lista;
        if (Ls.length >= 3) {
            const [A, B, C] = Ls.slice(-3);
            if (C.typ === "L" && q - C.i <= 36) {
                const z = ICHI.zasiegi(A, B, C, pre).lista, g = (k) => { const e = z.find((u) => u.k === k); return e && ok(e.v) ? e.v : null; };
                r.up = 1; r.C = C.cena; r.B = B.cena; r.A = A.cena; r.age = q - C.i; r.N = g("N"); r.E = g("E"); r.V = g("V"); r.NT = g("NT");
                r.wN = f.typ === "N" ? 1 : 0;
                r.tw = KIH.some((k) => Math.abs(q - C.i - k) <= 1) ? 1 : 0;
            }
        }
        rows.push(r);
    }
    out.push(JSON.stringify({ t: o.t, r: rows }));
});
fs.writeFileSync(wyj, out.join("\n") + "\n"); console.log("spółek", out.length);
