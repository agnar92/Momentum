/* Skaner Ichimoku dla wszystkich spółek (użytkownik, grudzień 2026: „szukaj spółek, które są na początku ruchu i mają 5/5 sygnałów,
   ale jeszcze nie osiągnęły zasięgu w czasie — mają pole do wzrostu według Ichimoku”, potem: „wolę bezpieczne potwierdzone ruchy, albo po przebiciu
   punktu B, albo jeszcze bezpieczniej po NT”). Potwierdzenie = zamknięcie tygodnia nad poziomem po dołku C i kurs nadal nad nim; „po NT” wymaga też
   przebicia B (przy korekcie głębszej niż połowa ruchu A → B zasięg NT leży poniżej B i sam nie potwierdza ruchu).
   Liczy silnikiem strony (docs/js/ichimoku.js) tygodniowe i miesięczne analizy z plików docs/data/ichimoku/<T>.json i docs/data/gpw/ichimoku/<T>.json
   i zapisuje docs/data/ichimoku_skan.json — tylko spółki z 5/5 sygnałami na tygodniowym (reszta i tak nie przechodzi).
   Uruchomienie: node skrypty/ichimoku_skan.js docs/data  (krok w dane.yml po świecach). Analiza techniczna — informacyjnie, nigdy werdykt metody. */
"use strict";
const fs = require("fs");
const path = require("path");
const ICHI = require("../docs/js/ichimoku.js");

// nasze progi (autor Ichimoku ich nie podaje): „początek ruchu” = ostatni dołek C nie dalej niż jeden okres Kijun (26 tygodni) temu
const POCZATEK_MAKS = 26;
const ok = (v) => typeof v === "number" && Number.isFinite(v);

function wczytaj(p) { try { return JSON.parse(fs.readFileSync(p, "utf8")); } catch { return null; } }

/** Wiersz skanu z analizy głównej `t` (świece `sw`): tryb krótki = tygodniowa analiza + plan z dziennego `d`, tryb inwestorski (`inw`) = miesięczna analiza
    + plan i wejście z tygodniowego `d` (użytkownik, grudzień 2026: „tryb inwestorski … zostaw tygodniowy jako sygnał wejścia”). null bez 5/5 albo ze skokiem splitu. */
function zbuduj(t, sw, d, m, inw, wej) {
    if (!t || t.odczyt.plus !== 5 || t.skoki.length) return null;
    const o = t.odczyt, f = t.fala, n = sw.length, c = sw[n - 1].c;
    const wGore = !!(f.C && f.C.typ === "L"), odC = f.C ? n - 1 - f.C.i : null;
    const cele = t.zasiegi && t.zasiegi.gora ? t.zasiegi.lista.filter((z) => ok(z.v)) : [];
    const osiagniete = cele.filter((z) => z.osiag).map((z) => z.k);
    const przed = cele.filter((z) => !z.osiag && z.v > c);
    const cel = przed[0] || null;
    // najbliższe okno czasu przed nami i najsilniejsze w horyzoncie 26 tygodni
    const okna = t.czas.okna.filter((w) => w.za > 0);
    const silne = okna.slice().sort((a, b) => b.sila - a.sila || a.za - b.za)[0] || null;
    const poczatek = wGore && ok(odC) && odC <= POCZATEK_MAKS;
    const pole = !!cel && !osiagniete.length;
    // przebicie poziomu na zamknięciu tygodnia po dołku C (pierwsze takie zamknięcie) — liczy się tylko, gdy kurs dalej jest nad poziomem
    const przebicie = (lvl) => {
        if (!wGore || !ok(lvl) || c <= lvl) return null;
        for (let i = f.C.i + 1; i < n; i++) if (sw[i].c > lvl) return { x: sw[i].x, tyg: n - 1 - i };
        return null;
    };
    const B = wGore && f.B ? f.B.cena : null;
    const ntZ = cele.find((z) => z.k === "NT"), NT = ntZ ? ntZ.v : null;
    const pB = przebicie(B), pNT = ok(NT) && ok(B) ? przebicie(Math.max(NT, B)) : null;
    const poB = poczatek && !!pB && !!cel, poNT = poB && !!pNT;
    // plan: wejście = ostatnie zamknięcie niższego interwału, stop = jego Kijun / dołek, cel = zasięg wyższego interwału (ICHI.plan)
    const dOk = d && !d.skoki.length ? d : null;
    const pl = dOk ? ICHI.plan(t, dOk) : null;
    const st = (z) => z ? { v: z.v, x: z.x, ryz: z.ryzyko, rr: z.rr } : null;
    const h = ICHI.hosoda(t, dOk, m, inw);
    const plan = pl ? { wej: pl.wejscie, x: pl.x, cel: pl.cel, kijun: st(pl.kijun), dolek: st(pl.dolek), d: pl.dzienny, zam: pl.zamrozony || undefined } : null;
    return {
        c, fala: f.typ, wGore, odC, cDataC: f.C ? f.C.x : null, cenaC: f.C ? f.C.cena : null,
        cel: cel ? { k: cel.k, v: cel.v, do: cel.v / c - 1 } : null,
        cele: przed.map((z) => [z.k, z.v]), osiag: osiagniete,
        okno: okna[0] ? { za: okna[0].za, x: okna[0].x, sila: okna[0].sila } : null,
        silne: silne ? { za: silne.za, x: silne.x, sila: silne.sila } : null,
        kijun: o.kijun ? o.kijun.odl : null, sanyaku: o.sanyaku, tk: o.tk && o.tk.przeciecie ? { x: o.tk.przeciecie.x, okresow: o.tk.przeciecie.okresow, sila: o.tk.przeciecie.sila } : null,
        mies: m && !inw ? { plus: m.odczyt.plus, minus: m.odczyt.minus, trend: m.odczyt.trend } : null,
        wej: wej ? { teraz: wej.teraz, strefa: wej.strefa, powod: wej.powod, x: wej.ostatni ? wej.ostatni.x : null, typ: wej.ostatni ? wej.ostatni.typ : null } : undefined,
        hosoda: h ? { n: h.n, max: h.max, idealny: h.idealny, braki: h.braki } : null,
        poczatek, pole, B, NT, ntPodB: ok(NT) && ok(B) ? NT < B : null, pB, pNT, poB, poNT, plan, ostatnia: sw[n - 1].x,
    };
}

/** Wynik skanu jednej spółki: {k: tryb krótki (tydzień → dzień), i: tryb inwestorski (miesiąc → tydzień)}, każdy albo null. */
function skan(plik) {
    const sw = plik && plik.w ? ICHI.dekoduj(plik.w) : [];
    let sm = plik && plik.m ? ICHI.dekoduj(plik.m) : [];
    if (!sm.length && sw.length) sm = ICHI.miesieczne(sw);
    const sd = plik && plik.dz ? ICHI.dekoduj(plik.dz) : [];
    const t = sw.length ? ICHI.analiza(sw, "t") : null, m = sm.length ? ICHI.analiza(sm, "m") : null;
    const d = sd.length ? ICHI.analiza(sd, "d") : null;
    return {
        k: t ? zbuduj(t, sw, d, m, false, null) : null,
        i: m ? zbuduj(m, sm, t, null, true, t && !t.skoki.length ? ICHI.wejscia(t) : null) : null,
    };
}

function rynek(katDane, lista, podkatalog) {
    const rows = (wczytaj(path.join(katDane, lista)) || {}).rows || [];
    const out = [], inw = [];
    rows.forEach((r) => {
        const p = wczytaj(path.join(katDane, podkatalog, "ichimoku", `${r.t}.json`));
        const s = p && skan(p);
        if (s && s.k) out.push({ t: r.t, n: r.n, s: r.s, mc: r.mc, wd: r.wd, kl: r.kl, ...s.k });
        if (s && s.i) inw.push({ t: r.t, n: r.n, s: r.s, mc: r.mc, wd: r.wd, kl: r.kl, ...s.i });
    });
    const sortuj = (l) => l.sort((a, b) => b.poNT - a.poNT || b.poB - a.poB || (b.cel ? b.cel.do : -1) - (a.cel ? a.cel.do : -1));
    // lista inwestorska = OKAZJE NA TERAZ (użytkownik, grudzień 2026: „po co mi stare wejście … w tym tygodniu potencjalni kandydaci kupna”):
    // potwierdzony ruch (po B) albo ≥ 13 zasad Hosody, z zasięgiem przed sobą ORAZ tygodniowym punktem wejścia dziś / dobrą strefą przy Kijun
    const okazja = (x) => (x.poB || (x.hosoda && x.hosoda.n >= x.hosoda.max - 2)) && !!x.cel && !!x.wej && (x.wej.teraz || x.wej.strefa);
    const sortujI = (l) => l.sort((a, b) => (b.wej.teraz ? 1 : 0) - (a.wej.teraz ? 1 : 0) || (b.hosoda ? b.hosoda.n : 0) - (a.hosoda ? a.hosoda.n : 0) || b.poNT - a.poNT || b.cel.do - a.cel.do);
    return { k: sortuj(out), i: sortujI(inw.filter(okazja)) };
}

function main(kat) {
    const U = rynek(kat, "lista.json", ""), G = rynek(kat, "gpw.json", "gpw"), usa = U.k, gpw = G.k;
    if (!usa.length && !gpw.length) { console.log("Brak plików świec — nic nie zapisano."); return; }
    const dane = { utworzono: new Date().toISOString().slice(0, 10), poczatek_maks: POCZATEK_MAKS, usa, gpw, inw: { usa: U.i, gpw: G.i } };
    fs.writeFileSync(path.join(kat, "ichimoku_skan.json"), JSON.stringify(dane));
    const ile = (l) => `${l.length} z 5/5, po przebiciu B: ${l.filter((x) => x.poB).length}, po przebiciu NT: ${l.filter((x) => x.poNT).length}`;
    console.log(`Ichimoku skan — USA: ${ile(usa)}; GPW: ${ile(gpw)}`);
    const ileI = (l) => `${l.length} (po B ${l.filter((x) => x.poB).length}, idealne ${l.filter((x) => x.hosoda && x.hosoda.idealny).length})`;
    console.log(`Tryb inwestorski (miesiąc → tydzień) — USA: ${ileI(U.i)}; GPW: ${ileI(G.i)}`);
}

if (require.main === module) main(process.argv[2] || "docs/data");
module.exports = { skan, zbuduj, POCZATEK_MAKS };
