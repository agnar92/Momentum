/* Skaner Ichimoku dla wszystkich spółek (użytkownik, grudzień 2026: „szukaj spółek, które są na początku ruchu i mają 5/5 sygnałów,
   ale jeszcze nie osiągnęły zasięgu w czasie — mają pole do wzrostu według Ichimoku”).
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

/** Wynik skanu jednej spółki albo null (brak danych / mniej niż 5/5 na tygodniowym). */
function skan(plik) {
    const sw = plik && plik.w ? ICHI.dekoduj(plik.w) : [];
    let sm = plik && plik.m ? ICHI.dekoduj(plik.m) : [];
    if (!sm.length && sw.length) sm = ICHI.miesieczne(sw);
    const t = ICHI.analiza(sw, "t");
    if (!t || t.odczyt.plus !== 5 || t.skoki.length) return null;
    const m = ICHI.analiza(sm, "m"), o = t.odczyt, f = t.fala, n = sw.length, c = sw[n - 1].c;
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
    return {
        c, fala: f.typ, wGore, odC, cDataC: f.C ? f.C.x : null, cenaC: f.C ? f.C.cena : null,
        cel: cel ? { k: cel.k, v: cel.v, do: cel.v / c - 1 } : null,
        cele: przed.map((z) => [z.k, z.v]), osiag: osiagniete,
        okno: okna[0] ? { za: okna[0].za, x: okna[0].x, sila: okna[0].sila } : null,
        silne: silne ? { za: silne.za, x: silne.x, sila: silne.sila } : null,
        kijun: o.kijun ? o.kijun.odl : null, sanyaku: o.sanyaku, tk: o.tk && o.tk.przeciecie ? { x: o.tk.przeciecie.x, okresow: o.tk.przeciecie.okresow, sila: o.tk.przeciecie.sila } : null,
        mies: m ? { plus: m.odczyt.plus, minus: m.odczyt.minus, trend: m.odczyt.trend } : null,
        poczatek, pole, ostatnia: sw[n - 1].x,
    };
}

function rynek(katDane, lista, podkatalog) {
    const rows = (wczytaj(path.join(katDane, lista)) || {}).rows || [];
    const out = [];
    rows.forEach((r) => {
        const p = wczytaj(path.join(katDane, podkatalog, "ichimoku", `${r.t}.json`));
        const s = p && skan(p);
        if (s) out.push({ t: r.t, n: r.n, s: r.s, mc: r.mc, wd: r.wd, kl: r.kl, ...s });
    });
    return out.sort((a, b) => (b.poczatek && b.pole) - (a.poczatek && a.pole) || (b.cel ? b.cel.do : -1) - (a.cel ? a.cel.do : -1));
}

function main(kat) {
    const usa = rynek(kat, "lista.json", ""), gpw = rynek(kat, "gpw.json", "gpw");
    if (!usa.length && !gpw.length) { console.log("Brak plików świec — nic nie zapisano."); return; }
    const dane = { utworzono: new Date().toISOString().slice(0, 10), poczatek_maks: POCZATEK_MAKS, usa, gpw };
    fs.writeFileSync(path.join(kat, "ichimoku_skan.json"), JSON.stringify(dane));
    const ile = (l) => `${l.length} z 5/5, początek + pole: ${l.filter((x) => x.poczatek && x.pole).length}`;
    console.log(`Ichimoku skan — USA: ${ile(usa)}; GPW: ${ile(gpw)}`);
}

if (require.main === module) main(process.argv[2] || "docs/data");
module.exports = { skan, POCZATEK_MAKS };
