"use strict";
/* Etap 152b — zgodność interwałów: miesięczny (warunek) → tygodniowy (sygnał, cel, stop, zarządzanie) → dzienny (tylko wejście).
   Użycie: node d58_zgodnosc.js dzienne.jsonl miesieczne.jsonl wyjscie.json [shard/n] */
const fs = require("fs");
const ICHI = require("./ichimoku_silnik.js");
const H = require("./d57_hosoda.js");
const ok = (v) => typeof v === "number" && Number.isFinite(v);
const MAXTYG = 52;
function wczytaj(p) { return fs.readFileSync(p, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)); }
const [, , fd, fm, wyj, shard] = process.argv;
const mies = new Map(wczytaj(fm).map((o) => [o.t, o.m]));
const sh = shard ? shard.split("/").map(Number) : [0, 1];
const out = { t: [], uzyte: 0 };
wczytaj(fd).forEach((s, ix) => {
    if (ix % sh[1] !== sh[0] || !mies.has(s.t)) return;
    const d = s.x.map((x, i) => ({ x, o: s.o[i], h: s.h[i], l: s.l[i], c: s.c[i] }));
    const sw = H.tygodnie(d); if (sw.length < 100) return;
    const sm = ICHI.dekoduj(mies.get(s.t)); if (sm.length < 90) return;
    const Lm = ICHI.linie(sm, "m"), Ld = ICHI.linie(d, "d");
    const sig = H.sygnalyTyg(sw).filter((z) => z.w === "B" || z.w === "NT");
    out.uzyte++;
    // miesiąc zakończony przed dniem d: ostatni q z etykietą < miesiąc d
    const mq = new Int32Array(d.length); let q = -1;
    for (let i = 0; i < d.length; i++) { while (q + 1 < sm.length && sm[q + 1].x.slice(0, 7) < d[i].x.slice(0, 7)) q++; mq[i] = q; }
    const dzienDoTyg = new Int32Array(d.length); sw.forEach((w, j) => { for (let i = w.i0; i <= w.i1; i++) dzienDoTyg[i] = j; });
    const idxDzien = new Map(d.map((b, i) => [b.x, i]));
    for (const g of sig) {
        const k = g.k; let wEnd = null; const limit = Math.min(sw.length - 1, k + MAXTYG);
        for (let j = k + 1; j <= limit; j++) if (sw[j].c < g.C) { wEnd = j; break; }
        const oknoKon = wEnd != null ? sw[wEnd].x : sw[limit].x;
        let hh = -Infinity; const i0 = sw[k].i1 + 1;
        for (let p = sw[g.Ci].i1 + 1; p < i0; p++) hh = Math.max(hh, d[p].h);
        const wej = {};
        for (let id = i0; id < d.length && d[id].x <= oknoKon; id++) {
            hh = Math.max(hh, d[id].h); const cl = d[id].c;
            if (cl <= g.poziom || cl <= g.C) continue;
            const cele = g.zas.filter((z) => z[1] > cl && z[1] > hh).sort((a, b) => a[1] - b[1]);
            if (!cele.length) continue;
            const cel = cele[0][1], rr = (cel - cl) / (cl - g.C), qm = mq[id];
            const m2 = qm >= 0 && ok(Lm.a[qm]) && ok(Lm.b[qm]) && sm[qm].c > Math.max(Lm.a[qm], Lm.b[qm]) && Lm.tenkan[qm] >= Lm.kijun[qm];
            const m5 = qm >= 0 && H.sygnaly(sm, Lm, qm) === 5;
            const d5 = H.sygnaly(d, Ld, id) === 5;
            for (const mc of [0, 2, 5]) {
                if (mc === 2 && !m2) continue; if (mc === 5 && !m5) continue;
                for (const f of [0, 1]) {
                    if (f && !d5) continue;
                    for (const thr of [0, 3, 5, 10]) if (rr >= thr) { const key = mc + "|" + f + "|" + thr; if (!wej[key]) wej[key] = { id, cel, rr }; }
                }
            }
        }
        for (const key of Object.keys(wej)) {
            const [mc, f, thr] = key.split("|").map(Number), en = wej[key], e = d[en.id].c, R = e - g.C;
            let kind = null, ex = null, j = dzienDoTyg[en.id];
            for (; j < sw.length; j++) {
                if (sw[j].h >= en.cel) { kind = "cel"; ex = en.cel; break; }
                if (sw[j].c < g.C) { kind = "stop"; ex = sw[j].c; break; }
                if (j - k >= MAXTYG) { kind = "czas"; ex = sw[j].c; break; }
            }
            if (!kind) { out.t.push({ t: s.t, w: g.w, mc, f5: f, thr, d: d[en.id].x, open: 1 }); continue; }
            out.t.push({ t: s.t, w: g.w, mc, f5: f, thr, d: d[en.id].x, dx: sw[j].x, e, cel: en.cel, kind, ex, tyg: j - dzienDoTyg[en.id], pct: ex / e - 1, r: (ex - e) / R, rr: en.rr });
        }
    }
});
fs.writeFileSync(wyj, JSON.stringify(out));
console.log("spółek:", out.uzyte, "wierszy:", out.t.length);
