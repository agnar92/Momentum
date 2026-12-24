// Import portfela z raportu konta XTB (xlsx „Account statement”: arkusze Open Positions / Closed Positions / Cash Operations).
// Plik czytany wyłącznie w przeglądarce — nic nie jest nigdzie wysyłane. Bez bibliotek: xlsx to zip z plikami XML,
// rozpakowany przez DecompressionStream („deflate-raw”) i odczytany prostym parserem (raport XTB ma stały, prosty układ).
"use strict";
(() => {
    const dekoduj = (s) => s.replace(/&(lt|gt|amp|quot|apos|#\d+|#x[0-9a-f]+);/gi, (_, e) => {
        const m = { lt: "<", gt: ">", amp: "&", quot: "\"", apos: "'" }[e.toLowerCase()];
        if (m) return m;
        return String.fromCodePoint(e[1].toLowerCase() === "x" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
    });

    // zip: centralny katalog → {nazwa: tekst}; metoda 0 (bez kompresji) albo 8 (deflate)
    async function rozpakuj(buf) {
        const b = new Uint8Array(buf), v = new DataView(b.buffer, b.byteOffset, b.byteLength);
        let e = -1;
        for (let i = b.length - 22; i >= Math.max(0, b.length - 65557); i--) if (v.getUint32(i, true) === 0x06054b50) { e = i; break; }
        if (e < 0) throw new Error("To nie jest plik xlsx (brak katalogu zip).");
        const ile = v.getUint16(e + 10, true);
        let p = v.getUint32(e + 16, true);
        const td = new TextDecoder("utf-8"), pliki = {};
        for (let n = 0; n < ile; n++) {
            if (v.getUint32(p, true) !== 0x02014b50) break;
            const metoda = v.getUint16(p + 10, true), rozm = v.getUint32(p + 20, true);
            const ln = v.getUint16(p + 28, true), lx = v.getUint16(p + 30, true), lk = v.getUint16(p + 32, true);
            const lok = v.getUint32(p + 42, true), nazwa = td.decode(b.subarray(p + 46, p + 46 + ln));
            p += 46 + ln + lx + lk;
            if (!/\.(xml|rels)$/i.test(nazwa)) continue;
            const start = lok + 30 + v.getUint16(lok + 26, true) + v.getUint16(lok + 28, true);
            const dane = b.subarray(start, start + rozm);
            if (metoda === 0) pliki[nazwa] = td.decode(dane);
            else if (metoda === 8) {
                const s = new Blob([dane]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
                pliki[nazwa] = td.decode(await new Response(s).arrayBuffer());
            }
        }
        return pliki;
    }

    const kolumna = (ref) => { let k = 0; for (const c of ref.replace(/\d+$/, "")) k = k * 26 + c.charCodeAt(0) - 64; return k - 1; };
    const tekstyT = (x) => [...x.matchAll(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g)].map((m) => dekoduj(m[1])).join("");

    // {nazwa arkusza: [[komórki]]}
    function arkusze(pliki) {
        const wspolne = [...(pliki["xl/sharedStrings.xml"] || "").matchAll(/<si>([\s\S]*?)<\/si>/g)].map((m) => tekstyT(m[1]));
        const rels = {};
        for (const m of (pliki["xl/_rels/workbook.xml.rels"] || "").matchAll(/<Relationship\b[^>]*>/g)) {
            const id = /Id="([^"]+)"/.exec(m[0]), cel = /Target="([^"]+)"/.exec(m[0]);
            if (id && cel) rels[id[1]] = cel[1].replace(/^\/?(xl\/)?/, "xl/");
        }
        const wynik = {};
        for (const m of (pliki["xl/workbook.xml"] || "").matchAll(/<sheet\b[^>]*>/g)) {
            const nazwa = /name="([^"]*)"/.exec(m[0]), rid = /r:id="([^"]+)"/.exec(m[0]);
            const xml = nazwa && rid && pliki[rels[rid[1]]];
            if (!xml) continue;
            const wiersze = [];
            for (const r of xml.matchAll(/<row\b[^>]*>([\s\S]*?)<\/row>|<row\b[^>]*\/>/g)) {
                const w = [];
                for (const c of (r[1] || "").matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
                    const ref = /r="([A-Z]+\d+)"/.exec(c[1]), typ = (/t="([^"]+)"/.exec(c[1]) || [])[1], wn = c[2] || "";
                    const v = /<v>([\s\S]*?)<\/v>/.exec(wn);
                    let x = null;
                    if (typ === "s") x = v ? wspolne[+v[1]] ?? null : null;
                    else if (typ === "inlineStr") x = tekstyT(wn);
                    else if (typ === "str" || typ === "e") x = v ? dekoduj(v[1]) : null;
                    else if (typ === "b") x = v ? v[1] === "1" : null;
                    else x = v ? +v[1] : null;
                    w[ref ? kolumna(ref[1]) : w.length] = x;
                }
                wiersze.push(Array.from(w, (x) => x ?? null));
            }
            wynik[dekoduj(nazwa[1])] = wiersze;
        }
        return wynik;
    }

    // nagłówki raportu w wersji angielskiej i polskiej
    const POLA = {
        ticker: ["ticker", "symbol"], typ: ["type", "typ"], kat: ["category", "kategoria"], wol: ["volume", "wolumen"],
        cena: ["open price", "cena otwarcia"], nazwa: ["instrument/position", "instrument/pozycja", "instrument"],
    };
    const norm = (s) => String(s ?? "").trim().toLowerCase();
    const liczba = (x) => typeof x === "number" ? x : (x == null || x === "" ? NaN : +String(x).replace(/\s/g, "").replace(",", "."));

    // „NVDA.US” → {t: "NVDA", market: "USA"}, „PKO.PL” → GPW, „BRK.B.US” → „BRK-B”; inne giełdy (CSPX.UK, …) → market null
    function mapuj(symbol) {
        const s = String(symbol || "").trim().toUpperCase(), m = /^(.+)\.([A-Z]{2,3})$/.exec(s);
        if (!m) return { t: s, market: null, gielda: "" };
        const market = m[2] === "US" ? "USA" : m[2] === "PL" ? "GPW" : null;
        return { t: market ? m[1].replace(/\./g, "-") : s, market, gielda: m[2] };
    }

    // otwarte pozycje: suma wolumenu i średnia cena otwarcia ważona wolumenem (z pojedynczych pozycji BUY;
    // gdy raport ma tylko wiersze zbiorcze — z nich)
    function pozycje(ark) {
        const nazwa = Object.keys(ark).find((n) => /open positions|otwarte pozycje/i.test(n));
        const w = nazwa ? ark[nazwa] : [];
        const ih = w.findIndex((r) => r.some((c) => POLA.ticker.includes(norm(c))) && r.some((c) => POLA.wol.includes(norm(c))));
        if (ih < 0) throw new Error("Nie znalazłem arkusza „Open Positions” z kolumnami Ticker / Volume / Open price — czy to raport konta z XTB (xlsx)?");
        const h = w[ih].map(norm), kol = {};
        for (const [k, nazwy] of Object.entries(POLA)) kol[k] = h.findIndex((x) => nazwy.includes(x));
        if (kol.cena < 0) throw new Error("W raporcie brakuje kolumny „Open price”.");
        const poj = {}, zb = {};
        for (const r of w.slice(ih + 1)) {
            const sym = r[kol.ticker], wol = liczba(r[kol.wol]), cena = liczba(r[kol.cena]);
            if (!sym || !(wol > 0) || !(cena > 0)) continue;
            const typ = norm(kol.typ >= 0 ? r[kol.typ] : "");
            if (typ === "sell") continue;   // krótka pozycja — to nie akcje w portfelu
            const cel = typ === "buy" ? poj : zb, k = String(sym).trim().toUpperCase();
            const x = cel[k] || (cel[k] = { symbol: k, nazwa: "", kat: "", wol: 0, wart: 0 });
            x.wol += wol; x.wart += wol * cena;
            if (typ !== "buy") { x.nazwa = String(r[kol.nazwa] ?? ""); x.kat = String(kol.kat >= 0 ? r[kol.kat] ?? "" : ""); }
        }
        const zrodlo = Object.keys(poj).length ? poj : zb;
        return Object.values(zrodlo).map((x) => {
            const z = zb[x.symbol] || {};
            return Object.assign(mapuj(x.symbol), { symbol: x.symbol, nazwa: x.nazwa || z.nazwa || "", kat: x.kat || z.kat || "",
                shares: Math.round(x.wol * 1e6) / 1e6, cost: Math.round(x.wart / x.wol * 1e4) / 1e4 });
        }).sort((a, b) => a.symbol.localeCompare(b.symbol));
    }

    async function wczytaj(buf) { return pozycje(arkusze(await rozpakuj(buf))); }

    // plan zmian w portfelu: nowe, zmienione (liczba akcji / średnia cena), bez zmian, spoza GPW / USA, w portfelu, a nie w raporcie
    function plan(portfel, imp) {
        const wynik = { nowe: [], zmiany: [], bez: [], pominiete: [], brak: [] };
        const klucz = (p) => p.market + ":" + p.t, w = new Map(portfel.map((p) => [klucz(p), p]));
        const widziane = new Set();
        for (const x of imp) {
            if (!x.market) { wynik.pominiete.push(x); continue; }
            const p = w.get(klucz(x));
            widziane.add(klucz(x));
            if (!p) wynik.nowe.push(x);
            else if (Math.abs(p.shares - x.shares) > 1e-6 || Math.abs(p.cost - x.cost) > 1e-4) wynik.zmiany.push(Object.assign({ przed: p }, x));
            else wynik.bez.push(x);
        }
        wynik.brak = portfel.filter((p) => !widziane.has(klucz(p)));
        return wynik;
    }

    // zastosuj plan: teza i data dodania zostają; usun = usuń pozycje, których nie ma w raporcie
    function zastosuj(portfel, pl, usun, dzis) {
        const brak = new Set(usun ? pl.brak.map((p) => p.market + ":" + p.t) : []);
        const zm = new Map(pl.zmiany.map((x) => [x.market + ":" + x.t, x]));
        const wynik = portfel.filter((p) => !brak.has(p.market + ":" + p.t)).map((p) => {
            const x = zm.get(p.market + ":" + p.t);
            return x ? Object.assign({}, p, { shares: x.shares, cost: x.cost }) : p;
        });
        for (const x of pl.nowe) wynik.push({ t: x.t, market: x.market, shares: x.shares, cost: x.cost, thesis: "", added: dzis });
        return wynik;
    }

    const API = { rozpakuj, arkusze, mapuj, pozycje, wczytaj, plan, zastosuj };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else window.XTB = API;
})();
