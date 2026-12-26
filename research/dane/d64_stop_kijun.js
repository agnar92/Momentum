"use strict";
/* Etap 152h (stop Kijun) — wejście przy tygodniowej Kijun, cel = zasięg N z fali miesięcznej. Użycie: node d62_kijun_N.js dzienne.jsonl miesieczne.jsonl wyjscie.json [shard/n] */
const fs = require("fs");
const ICHI = require("./ichimoku_silnik.js");
const H = require("./d57_hosoda.js");
const ok = (v) => typeof v === "number" && Number.isFinite(v);
const wczytaj = (p) => fs.readFileSync(p, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
const [, , fd, fm, wyj, shard] = process.argv;
const mies = new Map(wczytaj(fm).map((o) => [o.t, o.m]));
const sh = shard ? shard.split("/").map(Number) : [0, 1];
const out = { t: [], uzyte: 0 };
function stanM(sm, q) {
    const pre = sm.slice(0, q + 1), p = H.clamp(3 * H.med(pre.map((b) => (b.h - b.l) / b.c)), 0.08, 0.50);
    const L = ICHI.piwoty(pre, p).lista; if (L.length < 3) return null;
    const [A, B, C] = L.slice(-3); if (C.typ !== "L" || q - C.i > 36) return null;
    const N = ICHI.zasiegi(A, B, C, pre).lista.find((z) => z.k === "N");
    if (!N || !ok(N.v)) return null;
    return { C, N: N.v };
}
wczytaj(fd).forEach((s, ix) => {
    if (ix % sh[1] !== sh[0] || !mies.has(s.t)) return;
    const d = s.x.map((x, i) => ({ x, o: s.o[i], h: s.h[i], l: s.l[i], c: s.c[i] }));
    const sw = H.tygodnie(d); if (sw.length < 100) return;
    const sm = ICHI.dekoduj(mies.get(s.t)); if (sm.length < 90) return;
    const Lm = ICHI.linie(sm, "m"), Lw = ICHI.linie(sw, "t"); out.uzyte++;
    const cache = new Map(), stM = (q) => { if (!cache.has(q)) cache.set(q, stanM(sm, q)); return cache.get(q); };
    const mkey = (x) => x.slice(0, 7);
    let q = -1; const seen = { kijun: new Set(), baza: new Set() };
    for (let k = 30; k < sw.length; k++) {
        while (q + 1 < sm.length && mkey(sm[q + 1].x) < mkey(sw[k].x)) q++;
        if (q < 60) continue;
        const S = stM(q); if (!S) continue;
        const kj = Lw.kijun[k], kjp = Lw.kijun[k - 1]; if (!ok(kj) || !ok(kjp)) continue;
        const cl = sw[k].c; if (cl <= kj || S.N <= cl) continue;   // baza: zamknięcie nad Kijun; N nad ceną
        // N nieosiągnięty od tygodnia po zakończeniu miesiąca C
        const labC = mkey(sm[S.C.i].x); let hh = -Infinity;
        for (let j = 0; j <= k; j++) if (mkey(sw[j].x) > labC) hh = Math.max(hh, sw[j].h);
        if (hh >= S.N) continue;
        const dot = sw[k - 1].c > kjp && sw[k].l <= kj;
        const m2 = ok(Lm.a[q]) && ok(Lm.b[q]) && sm[q].c > Math.max(Lm.a[q], Lm.b[q]) && Lm.tenkan[q] >= Lm.kijun[q];
        for (const typ of ["baza", "kijun"]) {
            if (typ === "kijun" && !dot) continue;
            if (seen[typ].has(S.C.i)) continue; seen[typ].add(S.C.i);
            let reach = null, inval = null, ex = null, hw = null;
            const lim = Math.min(sw.length - 1, k + 156);
            for (let j = k + 1; j <= lim; j++) {
                if (sw[j].h >= S.N) { reach = j - k; ex = S.N; hw = j - k; break; }
                if (ok(Lw.kijun[j]) && sw[j].c < Lw.kijun[j]) { inval = j - k; ex = sw[j].c; hw = j - k; break; }
            }
            if (ex === null) { ex = sw[lim].c; hw = lim - k; }
            out.t.push({ t: s.t, typ, m2: m2 ? 1 : 0, d: sw[k].x, dist: S.N / cl - 1, odC: q - S.C.i, reach, inval, pokr: sw.length - 1 - k, r: ex / cl - 1, hw, cens: (reach === null && inval === null && k + 156 > sw.length - 1) ? 1 : 0 });
        }
    }
});
fs.writeFileSync(wyj, JSON.stringify(out)); console.log("spółek:", out.uzyte, "wierszy:", out.t.length);
