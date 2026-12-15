"use strict";
/* Etap 152c — cel z zasięgu miesięcznego. Użycie: node d59_miesieczne_cele.js dzienne.jsonl miesieczne.jsonl wyjscie.json [shard/n] */
const fs = require("fs");
const ICHI = require("./ichimoku_silnik.js");
const H = require("./d57_hosoda.js");
const ok = (v) => typeof v === "number" && Number.isFinite(v);
const wczytaj = (p) => fs.readFileSync(p, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
const [, , fd, fm, wyj, shard] = process.argv;
const mies = new Map(wczytaj(fm).map((o) => [o.t, o.m]));
const sh = shard ? shard.split("/").map(Number) : [0, 1];
const out = { t: [], uzyte: 0 }, MAXTYG_OKNO = 52, LIMIT = 104;
function stanM(sm, q) {
    const pre = sm.slice(0, q + 1), p = H.clamp(3 * H.med(pre.map((b) => (b.h - b.l) / b.c)), 0.08, 0.50);
    const L = ICHI.piwoty(pre, p).lista; if (L.length < 3) return null;
    const [A, B, C] = L.slice(-3); if (C.typ !== "L" || q - C.i > 36) return null;
    return { C, zas: ICHI.zasiegi(A, B, C, pre).lista.filter((z) => ok(z.v)).map((z) => [z.k, z.v]) };
}
wczytaj(fd).forEach((s, ix) => {
    if (ix % sh[1] !== sh[0] || !mies.has(s.t)) return;
    const d = s.x.map((x, i) => ({ x, o: s.o[i], h: s.h[i], l: s.l[i], c: s.c[i] }));
    const sw = H.tygodnie(d); if (sw.length < 100) return;
    const sm = ICHI.dekoduj(mies.get(s.t)); if (sm.length < 90) return;
    const Lm = ICHI.linie(sm, "m"), Ld = ICHI.linie(d, "d"), atr = H.atr14(d);
    const sig = H.sygnalyTyg(sw).filter((z) => z.w === "B" || z.w === "NT"); out.uzyte++;
    const mq = new Int32Array(d.length); let q = -1;
    for (let i = 0; i < d.length; i++) { while (q + 1 < sm.length && sm[q + 1].x.slice(0, 7) < d[i].x.slice(0, 7)) q++; mq[i] = q; }
    // pierwszy indeks dzienny po zakończeniu miesiąca o indeksie j
    const poMies = (j) => { const lab = sm[j].x.slice(0, 7); let a = 0; while (a < d.length && d[a].x.slice(0, 7) <= lab) a++; return a; };
    const cacheM = new Map(); const stM = (qq) => { if (!cacheM.has(qq)) cacheM.set(qq, stanM(sm, qq)); return cacheM.get(qq); };
    const dzienDoTyg = new Int32Array(d.length); sw.forEach((w, j) => { for (let i = w.i0; i <= w.i1; i++) dzienDoTyg[i] = j; });
    for (const g of sig) {
        const k = g.k, limit = Math.min(sw.length - 1, k + MAXTYG_OKNO); let wEnd = null;
        for (let j = k + 1; j <= limit; j++) if (sw[j].c < g.C) { wEnd = j; break; }
        const oknoKon = wEnd != null ? sw[wEnd].x : sw[limit].x, i0 = sw[k].i1 + 1;
        let hhKey = null, hh = -Infinity; const wej = {};
        for (let id = i0; id < d.length && d[id].x <= oknoKon; id++) {
            const qm = mq[id]; if (qm < 60) continue;
            const S = stM(qm); if (!S) continue;
            const key = S.C.i; if (key !== hhKey) { hhKey = key; hh = -Infinity; for (let p = poMies(S.C.i); p < id; p++) hh = Math.max(hh, d[p].h); }
            hh = Math.max(hh, d[id].h); const cl = d[id].c;
            if (cl <= g.poziom || cl <= g.C) continue;
            const cele = S.zas.filter((z) => z[1] > cl && z[1] > hh).sort((a, b) => a[1] - b[1]); if (!cele.length) continue;
            const cel = cele[0][1], A = atr[id]; if (!ok(A) || A < 0.005 * cl) continue;
            const m2 = ok(Lm.a[qm]) && ok(Lm.b[qm]) && sm[qm].c > Math.max(Lm.a[qm], Lm.b[qm]) && Lm.tenkan[qm] >= Lm.kijun[qm];
            const d5 = H.sygnaly(d, Ld, id) === 5;
            const stops = { W: g.C };
            const need = [3, 5, 10].some((t) => [0, 1].some((f) => !wej["D|" + t + "|" + f + "|0"] || !wej["D|" + t + "|" + f + "|2"]));
            if (need) { const sb = H.stopB(d, id, cl); if (sb != null && sb - 0.5 * A < cl) stops.D = sb - 0.5 * A; }
            for (const st of Object.keys(stops)) {
                const rr = (cel - cl) / (cl - stops[st]);
                for (const mc of m2 ? [0, 2] : [0]) for (const f of d5 ? [0, 1] : [0]) for (const t of [3, 5, 10]) if (rr >= t) {
                    const kk = st + "|" + t + "|" + f + "|" + mc; if (!wej[kk]) wej[kk] = { id, cel, rr, stop: stops[st] };
                }
            }
        }
        for (const kk of Object.keys(wej)) {
            const [st, thr, f5, mc] = kk.split("|"), en = wej[kk], e = d[en.id].c, R = e - en.stop;
            let kind = null, ex = null, j, lim = k + LIMIT;
            if (st === "W") {
                for (j = dzienDoTyg[en.id]; j < sw.length; j++) {
                    if (sw[j].h >= en.cel) { kind = "cel"; ex = en.cel; break; }
                    if (sw[j].c < en.stop) { kind = "stop"; ex = sw[j].c; break; }
                    if (j >= lim) { kind = "czas"; ex = sw[j].c; break; }
                }
                if (!kind) { out.t.push({ t: s.t, w: g.w, st, thr: +thr, f5: +f5, mc: +mc, d: d[en.id].x, open: 1 }); continue; }
                out.t.push({ t: s.t, w: g.w, st, thr: +thr, f5: +f5, mc: +mc, d: d[en.id].x, dx: sw[j].x, kind, pct: ex / e - 1, r: (ex - e) / R, tyg: j - dzienDoTyg[en.id], rr: en.rr });
            } else {
                const dl = lim <= sw.length - 1 ? d.findIndex((b) => b.x === sw[lim].x) : -1;
                for (j = en.id + 1; j < d.length; j++) {
                    const b = d[j];
                    if (b.l <= en.stop) { kind = "stop"; ex = Math.min(b.o, en.stop); break; }
                    if (b.h >= en.cel) { kind = "cel"; ex = en.cel; break; }
                    if (dl >= 0 && j >= dl) { kind = "czas"; ex = b.c; break; }
                }
                if (!kind) { out.t.push({ t: s.t, w: g.w, st, thr: +thr, f5: +f5, mc: +mc, d: d[en.id].x, open: 1 }); continue; }
                out.t.push({ t: s.t, w: g.w, st, thr: +thr, f5: +f5, mc: +mc, d: d[en.id].x, dx: d[j].x, kind, pct: ex / e - 1, r: (ex - e) / R, tyg: (j - en.id) / 5, rr: en.rr });
            }
        }
    }
});
fs.writeFileSync(wyj, JSON.stringify(out)); console.log("spółek:", out.uzyte, "wierszy:", out.t.length);
