/* Pełna analiza Ichimoku (window.ICHI) — strona ichimoku.html. Linie (Tenkan 9 / Kijun 26 / Senkou A, B 52 / Chikou), stan równowagi,
   fale (I / V / N / P / Y) z punktami A–B–C, zasięgi cenowe Hosody (V, N, E, NT) oraz analiza czasu: liczby Kihon (9, 17, 26 …) i Taito
   (powtórzenie długości poprzednich ruchów), z oknami możliwej zmiany w przyszłości. Tygodniowo i miesięcznie.
   Użytkownik, grudzień 2026: „pełną analizę ichimoku z analizą czasów, fal i zasięgów cenowych. Tygodniowo i miesięcznie … osobna podstrona”.
   Analiza techniczna — informacja, nie porada; nie zmienia werdyktu, punktów ani kolejności metody z książki.
   Progi zygzaka (punkty zwrotne) i okna czasu są nasze; wzory zasięgów i liczby Kihon — klasyczne (Goichi Hosoda). */
(function (root) {
    "use strict";
    const ok = (x) => typeof x === "number" && isFinite(x);
    const TENKAN = 9, KIJUN = 26, SENKOU_B = 52, PRZESUN = 26;
    // liczby Kihon (podstawowe liczby czasu Hosody) — w tylu okresach od punktu zwrotnego często wypada kolejna zmiana
    const KIHON = [9, 17, 26, 33, 42, 51, 65, 76, 83, 97, 101, 129, 172, 200, 226, 257];
    const HORYZONT = 26;       // okna czasu i chmura: 26 okresów w przód
    const DZIEN = 864e5;
    const iso = (t) => new Date(t).toISOString().slice(0, 10);

    // ---------- dane ----------
    /** Plik z momentum/ohlc.py ({d0, d: dni od d0, o, h, l, c}) → świece [{x, o, h, l, c}]. */
    function dekoduj(s) {
        if (!s || !Array.isArray(s.d)) return [];
        const t0 = Date.parse(s.d0 + "T00:00:00Z");
        return s.d.map((k, i) => ({ x: iso(t0 + k * DZIEN), o: s.o[i], h: s.h[i], l: s.l[i], c: s.c[i] })).filter((b) => ok(b.c) && b.c > 0);
    }
    /** Przybliżenie, gdy nie ma pliku OHLC: tygodniowe zamknięcia karty; otwarcie = poprzednie zamknięcie, maksimum / minimum = większe / mniejsze z nich. */
    function zZamkniec(d, c) {
        const out = [];
        (d || []).forEach((x, i) => {
            const z = (c || [])[i];
            if (!ok(z) || z <= 0) return;
            const o = out.length ? out[out.length - 1].c : z;
            out.push({ x, o, h: Math.max(o, z), l: Math.min(o, z), c: z, przybl: true });
        });
        return out;
    }
    /** Świece tygodniowe → miesięczne (gdy brak miesięcznych z pliku). */
    function miesieczne(sw) {
        const m = new Map();
        sw.forEach((b) => {
            const k = b.x.slice(0, 7), w = m.get(k);
            if (!w) m.set(k, { x: k + "-01", o: b.o, h: b.h, l: b.l, c: b.c, przybl: b.przybl });
            else { w.h = Math.max(w.h, b.h); w.l = Math.min(w.l, b.l); w.c = b.c; }
        });
        return [...m.values()];
    }
    /** Data okresu `k` po ostatniej świecy (dzień = +k sesji pn–pt, tydzień = +7 dni, miesiąc = +1 miesiąc). */
    function dataPo(x, k, okres) {
        const t = Date.parse(x + "T00:00:00Z");
        if (okres === "d") {
            let d = t;
            for (let j = 0; j < k;) { d += DZIEN; const w = new Date(d).getUTCDay(); if (w !== 0 && w !== 6) j++; }
            return iso(d);
        }
        if (okres === "m") { const d = new Date(t); d.setUTCDate(1); d.setUTCMonth(d.getUTCMonth() + k); return iso(d.getTime()); }
        return iso(t + k * 7 * DZIEN);
    }

    // ---------- linie ----------
    function linie(sw, okres) {
        const n = sw.length, N = n + PRZESUN, nul = () => Array(N).fill(null);
        const srodek = (i, k) => {
            if (i < k - 1) return null;
            let h = -Infinity, l = Infinity;
            for (let j = i - k + 1; j <= i; j++) { if (sw[j].h > h) h = sw[j].h; if (sw[j].l < l) l = sw[j].l; }
            return (h + l) / 2;
        };
        const tenkan = nul(), kijun = nul(), a = nul(), b = nul(), chikou = nul(), x = sw.map((s) => s.x);
        for (let j = 1; j <= PRZESUN; j++) x.push(dataPo(sw[n - 1].x, j, okres));
        for (let i = 0; i < n; i++) {
            tenkan[i] = srodek(i, TENKAN); kijun[i] = srodek(i, KIJUN);
            if (ok(tenkan[i]) && ok(kijun[i])) a[i + PRZESUN] = (tenkan[i] + kijun[i]) / 2;
            const sb = srodek(i, SENKOU_B);
            if (ok(sb)) b[i + PRZESUN] = sb;
            if (i + PRZESUN < n) chikou[i] = sw[i + PRZESUN].c;    // Chikou = zamknięcie narysowane 26 okresów wstecz
        }
        return { x, n, tenkan, kijun, a, b, chikou };
    }

    // ---------- punkty zwrotne (zygzak) ----------
    /** Próg zygzaka: 3 × mediana zakresu świecy (maksimum − minimum) ÷ zamknięcie, w granicach 5–20 % (dzień) / 8–30 % (tydzień) / 8–50 % (miesiąc) — nasze.
        Audyt, grudzień 2026: przy 2 × i limicie 30 % ~40 % ruchów trwało ≤ 3 świece (szum zamiast fal); przy 3 × mediana ruchu = 8 tygodni / 9 miesięcy. */
    function prog(sw, okres) {
        const r = sw.map((b) => (b.h - b.l) / b.c).filter((v) => ok(v) && v > 0).sort((p, q) => p - q);
        const med = r.length ? r[Math.floor(r.length / 2)] : 0.05;
        if (okres === "d") return Math.min(0.20, Math.max(0.05, 3 * med));   // dziennie 5–20 % (nasze)
        return Math.min(okres === "m" ? 0.50 : 0.30, Math.max(0.08, 3 * med));
    }
    /** Zygzak na maksimach / minimach: punkt zwrotny potwierdza ruch powrotny o co najmniej `p`. → {lista: potwierdzone, biezacy: ostatnie skrajne (niepotwierdzone)}. */
    function piwoty(sw, p) {
        const lista = [], pkt = (i, typ) => ({ i, x: sw[i].x, typ, cena: typ === "H" ? sw[i].h : sw[i].l });
        if (sw.length < 2) return { lista, biezacy: null };
        let kier = 0, ext = 0, hi = 0, lo = 0;
        for (let i = 1; i < sw.length; i++) {
            const s = sw[i];
            if (kier === 0) {
                if (s.h > sw[hi].h) hi = i;
                if (s.l < sw[lo].l) lo = i;
                if (sw[hi].h / sw[lo].l - 1 >= p) {
                    if (hi > lo) { lista.push(pkt(lo, "L")); kier = 1; ext = hi; } else { lista.push(pkt(hi, "H")); kier = -1; ext = lo; }
                }
                continue;
            }
            if (kier === 1) {
                if (s.h > sw[ext].h) { ext = i; continue; }
                if (s.l <= sw[ext].h * (1 - p)) {
                    lista.push(pkt(ext, "H"));
                    let m = ext + 1;
                    for (let j = ext + 1; j <= i; j++) if (sw[j].l < sw[m].l) m = j;
                    kier = -1; ext = m;
                }
            } else {
                if (s.l < sw[ext].l) { ext = i; continue; }
                if (s.h >= sw[ext].l * (1 + p)) {
                    lista.push(pkt(ext, "L"));
                    let m = ext + 1;
                    for (let j = ext + 1; j <= i; j++) if (sw[j].h > sw[m].h) m = j;
                    kier = 1; ext = m;
                }
            }
        }
        return { lista, biezacy: kier ? pkt(ext, kier === 1 ? "H" : "L") : null };
    }

    // ---------- fale i zasięgi ----------
    /** Zasięgi Hosody z punktów A → B → C (te same wzory w górę i w dół): V = B + (B − C), N = C + (B − A), E = B + (B − A), NT = C + (C − A). */
    function zasiegi(A, B, C, sw) {
        const a = A.cena, b = B.cena, c = C.cena, w = { V: b + (b - c), N: c + (b - a), E: b + (b - a), NT: c + (c - a) };
        const gora = C.typ === "L";
        const out = ["NT", "N", "V", "E"].map((k) => {
            const v = w[k];
            if (!ok(v) || v <= 0) return { k, v: null };
            // przy fali V (C za A) wzór NT / N może wskazać poziom po złej stronie C — taki zasięg nie dotyczy
            if (gora ? v <= c : v >= c) return { k, v: null, nd: true };
            let osiag = null;
            for (let i = C.i + 1; i < (sw || []).length; i++) if (gora ? sw[i].h >= v : sw[i].l <= v) { osiag = { i, x: sw[i].x }; break; }
            return { k, v, osiag };
        });
        return { gora, lista: out.sort((p, q) => gora ? (p.v ?? Infinity) - (q.v ?? Infinity) : (q.v ?? -Infinity) - (p.v ?? -Infinity)) };
    }
    /** Typ fali z ostatnich punktów: I (jeden ruch), V (korekta wróciła do początku ruchu), N (korekta płytsza — ruch trójfalowy),
        P (zbieżna: niższe szczyty i wyższe dołki), Y (rozbieżna: wyższe szczyty i niższe dołki). */
    function fala(pv) {
        const L = pv.lista;
        if (L.length < 3) return { typ: "I", A: L[0] || null, B: L[1] || null, C: null, D: pv.biezacy };
        const [A, B, C] = L.slice(-3), D = pv.biezacy;
        if (L.length >= 4) {
            const ost = L.slice(-4), H = ost.filter((q) => q.typ === "H"), Lo = ost.filter((q) => q.typ === "L");
            if (H.length === 2 && Lo.length === 2) {
                const hSp = H[1].cena < H[0].cena, lRo = Lo[1].cena > Lo[0].cena;
                if (hSp && lRo) return { typ: "P", A, B, C, D };
                if (!hSp && !lRo) return { typ: "Y", A, B, C, D };
            }
        }
        const gora = C.typ === "L", glebiej = gora ? C.cena <= A.cena : C.cena >= A.cena;
        return { typ: glebiej ? "V" : "N", A, B, C, D, gora };
    }

    // ---------- czas ----------
    const najblizszaKihon = (k) => { const z = KIHON.find((q) => Math.abs(q - k) <= 1); return z ?? null; };
    /** Długości ruchów między punktami zwrotnymi (z liczbą Kihon, gdy trafia ±1), okresy od punktów do dziś i okna w przyszłości:
        punkt + liczba Kihon, punkt + długość poprzednich ruchów (Taito, równe czasy), C + czas A→C. Okna w odstępie ±1 okresu łączymy — więcej źródeł = silniejsze okno. */
    function czas(pv, n, x, okres) {
        const P = pv.lista.concat(pv.biezacy && (!pv.lista.length || pv.biezacy.i > pv.lista[pv.lista.length - 1].i) ? [pv.biezacy] : []);
        const odcinki = [];
        for (let j = 1; j < P.length; j++) { const dl = P[j].i - P[j - 1].i; odcinki.push({ od: P[j - 1], do: P[j], dl, kihon: najblizszaKihon(dl) }); }
        const teraz = n - 1, ost = P.slice(-4);
        const odDzis = ost.map((q) => ({ p: q, okresow: teraz - q.i, kihon: najblizszaKihon(teraz - q.i) }));
        const proj = [], dodaj = (i, zr, rodzaj) => { if (i > teraz && i <= teraz + HORYZONT) proj.push({ i, zr, rodzaj }); };
        const nazwa = (q) => `${q.typ === "H" ? "szczytu" : "dołka"} ${q.x.slice(0, okres === "m" ? 7 : 10)}`;
        ost.forEach((q) => KIHON.forEach((k) => dodaj(q.i + k, `${k} od ${nazwa(q)}`, "kihon")));
        const last = P[P.length - 1];
        if (last) odcinki.slice(-3).forEach((o) => dodaj(last.i + o.dl, `powtórzenie ruchu ${o.dl} (${nazwa(o.od)} → ${o.do.x.slice(0, okres === "m" ? 7 : 10)})`, "taito"));
        if (P.length >= 3) { const [A, , C] = P.slice(-3); dodaj(C.i + (C.i - A.i), `czas A→C (${C.i - A.i}) od ${nazwa(C)}`, "taito"); }
        proj.sort((p, q) => p.i - q.i);
        const okna = [];
        proj.forEach((q) => {
            const w = okna[okna.length - 1];
            if (w && q.i - w.od <= 2) { w.zrodla.push(q); w.do = q.i; } else okna.push({ od: q.i, do: q.i, zrodla: [q] });
        });
        okna.forEach((w) => {
            w.i = Math.round(w.zrodla.reduce((s, q) => s + q.i, 0) / w.zrodla.length);
            w.sila = new Set(w.zrodla.map((q) => q.zr)).size;
            w.x = w.i < x.length ? x[w.i] : dataPo(x[n - 1], w.i - (n - 1), okres);
            w.za = w.i - teraz;
        });
        return { odcinki, odDzis, okna };
    }

    // ---------- stan równowagi ----------
    function odczyt(sw, L) {
        const n = sw.length, i = n - 1, c = sw[i].c, a = L.a[i], b = L.b[i];
        const gora = Math.max(a ?? -Infinity, b ?? -Infinity), dol = Math.min(a ?? Infinity, b ?? Infinity);
        const wzgl = (v, j) => !ok(L.a[j]) || !ok(L.b[j]) ? null : v > Math.max(L.a[j], L.b[j]) ? "nad" : v < Math.min(L.a[j], L.b[j]) ? "pod" : "w";
        const chmura = ok(a) && ok(b) ? (c > gora ? "nad" : c < dol ? "pod" : "w") : null;
        let tk = null;
        if (ok(L.tenkan[i]) && ok(L.kijun[i])) {
            let teraz = 0, od = i, prz = null;
            for (let j = i; j >= 0 && ok(L.tenkan[j]) && ok(L.kijun[j]); j--) {
                const z = Math.sign(L.tenkan[j] - L.kijun[j]);
                if (!z) continue;
                if (!teraz) { teraz = z; od = j; continue; }
                if (z !== teraz) { prz = { i: od, x: sw[od].x, wGore: teraz > 0, okresow: i - od, wzgl: wzgl(L.kijun[od], od) }; break; }
                od = j;
            }
            tk = { nad: L.tenkan[i] >= L.kijun[i], przeciecie: prz };
            // siła przecięcia wg klasyki: kupna nad chmurą = silne, w chmurze = neutralne, pod chmurą = słabe (sprzedaży — odwrotnie)
            if (prz) prz.sila = prz.wzgl == null ? null : prz.wzgl === "w" ? "neutralne" : (prz.wGore === (prz.wzgl === "nad")) ? "silne" : "słabe";
        }
        const chik = i - PRZESUN >= 0 ? { zmiana: c / sw[i - PRZESUN].c - 1, wzgl: wzgl(c, i - PRZESUN), wolne: c > Math.max(...sw.slice(Math.max(0, i - PRZESUN - 2), i - PRZESUN + 3).map((s) => s.h)) ? "nad" : c < Math.min(...sw.slice(Math.max(0, i - PRZESUN - 2), i - PRZESUN + 3).map((s) => s.l)) ? "pod" : "w" } : null;
        const fi = n - 1 + PRZESUN, przysz = ok(L.a[fi]) && ok(L.b[fi]) ? (L.a[fi] >= L.b[fi] ? "wzrostowa" : "spadkowa") : null;
        const skrety = [];
        for (let j = n; j <= fi; j++) if (ok(L.a[j]) && ok(L.b[j]) && ok(L.a[j - 1]) && ok(L.b[j - 1]) && Math.sign(L.a[j] - L.b[j]) !== Math.sign(L.a[j - 1] - L.b[j - 1])) skrety.push({ i: j, x: L.x[j], naWzrost: L.a[j] > L.b[j] });
        // płaska Kijun = poziom równowagi, do którego kurs często wraca
        let plaska = 0;
        for (let j = i; j > 0 && ok(L.kijun[j]) && L.kijun[j] === L.kijun[j - 1]; j--) plaska++;
        const kijun = ok(L.kijun[i]) ? { v: L.kijun[i], odl: c / L.kijun[i] - 1, plaska: plaska + 1 } : null;
        const syg = [chmura === "nad" ? 1 : chmura === "pod" ? -1 : 0, tk ? (tk.nad ? 1 : -1) : 0, chik ? (chik.zmiana >= 0 ? 1 : -1) : 0,
            przysz === "wzrostowa" ? 1 : przysz === "spadkowa" ? -1 : 0, kijun ? (kijun.odl >= 0 ? 1 : -1) : 0];
        const plus = syg.filter((s) => s > 0).length, minus = syg.filter((s) => s < 0).length;
        // Sanyaku: kurs vs chmura, Tenkan vs Kijun i Chikou wobec kursu sprzed 26 okresów (wolna droga) ORAZ wobec ówczesnej chmury
        const sanyaku = chmura === "nad" && tk?.nad && chik?.wolne === "nad" && chik.wzgl === "nad" ? "kouten" : chmura === "pod" && tk && !tk.nad && chik?.wolne === "pod" && chik.wzgl === "pod" ? "gyakuten" : null;
        const trend = plus >= 4 ? "wzrostowy" : minus >= 4 ? "spadkowy" : "bez wyraźnego trendu";
        return { c, chmura, chmuraGora: ok(a) && ok(b) ? gora : null, chmuraDol: ok(a) && ok(b) ? dol : null, tk, chikou: chik, przyszla: przysz, skrety, kijun, tenkan: L.tenkan[i], plus, minus, sanyaku, trend };
    }

    /** Skoki zamknięcia ≥ 5× lub ≤ 1/5 między kolejnymi świecami — zwykle split, którego Yahoo nie uwzględnił (np. RYDE, grudzień 2026); linie z takich danych są błędne. */
    function skoki(sw, prog = 5) {
        const out = [];
        for (let i = 1; i < sw.length; i++) { const r = sw[i].c / sw[i - 1].c; if (r >= prog || r <= 1 / prog) out.push({ i, x: sw[i].x, r }); }
        return out;
    }
    /** Pełna analiza jednego interwału; null, gdy za mało świec (Senkou B potrzebuje 52 + 26). */
    function analiza(sw, okres) {
        if (!sw || sw.length < SENKOU_B + PRZESUN) return null;
        const L = linie(sw, okres), p = prog(sw, okres), pv = piwoty(sw, p), f = fala(pv);
        const zs = f.A && f.B && f.C ? zasiegi(f.A, f.B, f.C, sw) : null;
        const sk = skoki(sw).filter((k) => k.i >= sw.length - (SENKOU_B + PRZESUN));     // skok w oknie, z którego liczone są dzisiejsze linie
        return { okres, sw, L, prog: p, pv, fala: f, zasiegi: zs, czas: czas(pv, sw.length, L.x, okres), odczyt: odczyt(sw, L), przybl: !!sw[0].przybl, skoki: sk };
    }

    const FALE = {
        I: { t: "Fala I", o: "jeden ruch bez korekty — za mało punktów zwrotnych na wzorzec" },
        V: { t: "Fala V", o: "korekta cofnęła cały poprzedni ruch — zmiana kierunku, zasięgi mniej pewne" },
        N: { t: "Fala N", o: "ruch, płytsza korekta i kontynuacja — podstawowy wzorzec trendu Hosody; zasięgi liczone z A → B → C" },
        P: { t: "Fala P", o: "zbieżna: niższe szczyty i wyższe dołki — konsolidacja przed wybiciem" },
        Y: { t: "Fala Y", o: "rozbieżna: wyższe szczyty i niższe dołki — rosnąca zmienność, brak równowagi" },
    };
    const ZASIEGI = {
        NT: "C + (C − A): najbliższy zasięg, gdy ruch jest słaby",
        N: "C + (B − A): ruch z C równy ruchowi A → B — podstawowy cel fali N",
        V: "B + (B − C): odbicie od C o tyle, ile wynosiła korekta",
        E: "B + (B − A): przedłużenie — ruch od B równy ruchowi A → B (silny trend)",
    };

    /** Plan wejścia z dwóch interwałów (użytkownik, grudzień 2026: „tygodniowy i dzienny … 10RR do zasięgu tygodniowego”): cel = najbliższy
        nieosiągnięty zasięg TYGODNIOWY nad dzisiejszym zamknięciem dziennym (fala tygodniowa w górę), wejście = ostatnie zamknięcie dzienne,
        stop = dzienna Kijun albo ostatni potwierdzony dzienny dołek pod kursem, minus bufor `BUFOR_ATR` × ATR(14) dzienne (nasze — bez bufora
        kurs tuż nad Kijun dawał RR w setkach, a taki stop wybija zwykły szum). RR = (cel − wejście) ÷ (wejście − stop).
        → null, gdy fala tygodniowa nie idzie w górę albo nad kursem nie ma zasięgu. */
    const ATR = 14, BUFOR_ATR = 0.5, ATR_MIN = 0.005;   // ATR < 0,5 % ceny = kurs zamrożony (zwykle ogłoszone przejęcie) — RR bez sensu
    function plan(at, ad) {
        if (!at || !ad || !at.zasiegi || !at.zasiegi.gora) return null;
        const sd = ad.sw, n = sd.length, c = sd[n - 1].c;
        const cel = at.zasiegi.lista.find((z) => ok(z.v) && !z.osiag && z.v > c);
        if (!cel) return null;
        const dol = ad.pv.lista.filter((q) => q.typ === "L" && q.cena < c).pop();
        const tr = [];
        for (let i = Math.max(1, n - ATR); i < n; i++) tr.push(Math.max(sd[i].h, sd[i - 1].c) - Math.min(sd[i].l, sd[i - 1].c));
        const atr = tr.length ? tr.reduce((p, q) => p + q, 0) / tr.length : 0;
        const zamrozony = atr / c < ATR_MIN;
        const stop = (poz, x) => {
            if (!ok(poz) || poz >= c || zamrozony) return null;
            const v = poz - BUFOR_ATR * atr;
            return v > 0 ? { v, poziom: poz, x: x || null, ryzyko: 1 - v / c, rr: (cel.v - c) / (c - v) } : null;
        };
        return {
            wejscie: c, x: sd[n - 1].x, atr, zamrozony, cel: { k: cel.k, v: cel.v, do: cel.v / c - 1 },
            kijun: stop(ad.L.kijun[n - 1]), dolek: dol ? stop(dol.cena, dol.x) : null,
            dzienny: { plus: ad.odczyt.plus, minus: ad.odczyt.minus, chmura: ad.odczyt.chmura, trend: ad.odczyt.trend },
        };
    }

    /** Pierwsze zamknięcie po dołku C nad poziomem `lvl` (fala w górę), gdy kurs nadal jest nad nim → {x, tyg} albo null. */
    function przebicie(an, lvl) {
        const f = an && an.fala, sw = an && an.sw;
        if (!f || !f.C || f.C.typ !== "L" || !ok(lvl)) return null;
        const n = sw.length;
        if (sw[n - 1].c <= lvl) return null;
        for (let i = f.C.i + 1; i < n; i++) if (sw[i].c > lvl) return { x: sw[i].x, tyg: n - 1 - i };
        return null;
    }

    /** Checklista „idealny setup Hosody” (użytkownik, grudzień 2026: „wszystkie teorie, nawet kotwica … łącznie ze wszystkimi spanami”):
        tygodniowo = analiza (równowaga pięciu linii, Kijun jako kotwica, teoria fal, zasięgów i czasu), miesięcznie = tylko kierunek,
        dziennie = potwierdzenie wejścia. Progi „blisko Kijun” (próg zygzaka), „4 okresy”, „okno ≥ 3 źródła” są NASZE — Hosoda nie podał liczb.
        → {grupy: [{g, lista: [{k, t, ok, o}]}], n, max, idealny, braki: [t]} albo null bez analizy tygodniowej. */
    const POCZATEK_MAKS = 26, OKNO_BLISKO = 4, OKNO_SILNE = 3;
    function hosoda(at, ad, am, inw) {
        if (!at) return null;
        const o = at.odczyt, L = at.L, n = at.sw.length, i = n - 1, fi = i + PRZESUN, f = at.fala, c = o.c;
        const wGore = !!(f.C && f.C.typ === "L");
        const kj = (j) => L.kijun[j], sb = (j) => L.b[j];
        const kijunRosnie = ok(kj(i)) && ok(kj(i - 4)) && kj(i) >= kj(i - 4);
        const sbRosnie = ok(sb(fi)) && ok(sb(fi - 4)) && sb(fi) >= sb(fi - 4);
        const tk = o.tk, tkOk = !!(tk && tk.nad && (!tk.przeciecie || tk.przeciecie.sila !== "słabe"));
        const skretSp = (o.skrety || []).some((q) => !q.naWzrost);
        const odl = o.kijun ? o.kijun.odl : null;
        const B = wGore && f.B ? f.B.cena : null;
        const cele = at.zasiegi && at.zasiegi.gora ? at.zasiegi.lista.filter((z) => ok(z.v)) : [];
        const N = cele.find((z) => z.k === "N");
        const cel = cele.find((z) => !z.osiag && z.v > c);
        const odC = wGore ? i - f.C.i : null;
        // czas: dołek C wypadł w liczbie Kihon od A lub B (±1) albo korekta B → C trwała tyle co ruch A → B (Taito, ±1)
        let czasC = null;
        if (wGore && f.A && f.B) {
            const ab = f.B.i - f.A.i, bc = f.C.i - f.B.i, ac = f.C.i - f.A.i;
            czasC = najblizszaKihon(bc) ? `B → C = ${bc} (Kihon)` : najblizszaKihon(ac) ? `A → C = ${ac} (Kihon)` : Math.abs(ab - bc) <= 1 ? `B → C = A → B = ${bc} (Taito)` : null;
        }
        const okno = at.czas.okna.find((w) => w.za > 0 && w.za <= OKNO_BLISKO && w.sila >= OKNO_SILNE);
        const pB = przebicie(at, B);
        const dz = ad && ad.odczyt, mi = am && am.odczyt;
        const pc = (v) => (v * 100).toFixed(1).replace(".", ",") + " %";
        const grupy = [
            { g: "Równowaga — pięć linii (tygodniowo)", lista: [
                { k: "5z5", t: "5 z 5 sygnałów", ok: o.plus === 5, o: `${o.plus} z 5` },
                { k: "sanyaku", t: "Sanyaku kouten (kurs nad chmurą, Tenkan nad Kijun, Chikou wolny nad kursem i chmurą sprzed 26)", ok: o.sanyaku === "kouten", o: o.sanyaku || "brak" },
                { k: "tk", t: "Przecięcie Tenkan / Kijun nie słabe (nie pod chmurą)", ok: tkOk, o: tk && tk.przeciecie ? `${tk.przeciecie.sila || "–"}, ${tk.przeciecie.okresow} okr. temu` : tk && tk.nad ? "Tenkan nad Kijun" : "Tenkan pod Kijun" },
                { k: "spanA", t: "Przyszła chmura wzrostowa (Senkou A nad B) bez skrętu w dół w 26 okresach", ok: o.przyszla === "wzrostowa" && !skretSp, o: (o.przyszla || "–") + (skretSp ? ", skręt w dół" : "") },
                { k: "spanB", t: "Senkou B rośnie lub płaska", ok: sbRosnie, o: ok(sb(fi)) && ok(sb(fi - 4)) ? pc(sb(fi) / sb(fi - 4) - 1) + " w 4 okr." : "–" },
            ] },
            { g: "Kotwica — Kijun", lista: [
                { k: "kijunR", t: "Kijun rośnie lub płaska", ok: kijunRosnie, o: ok(kj(i)) && ok(kj(i - 4)) ? pc(kj(i) / kj(i - 4) - 1) + " w 4 okr." : "–" },
                { k: "kijunB", t: "Kurs blisko Kijun (nie dalej niż typowy ruch = próg zygzaka) — Kijun przyciąga kurs", ok: ok(odl) && odl >= 0 && odl <= at.prog, o: ok(odl) ? `${pc(odl)} (próg ${pc(at.prog)})` : "–" },
            ] },
            { g: "Teoria fal", lista: [
                { k: "falaN", t: "Fala N w górę (korekta płytsza niż ruch A → B)", ok: f.typ === "N" && wGore, o: f.typ + (f.typ === "N" || f.typ === "V" ? (f.gora ? " w górę" : " w dół") : "") },
                { k: "poczatek", t: `Początek ruchu — dołek C nie dawniej niż ${POCZATEK_MAKS} okresów`, ok: ok(odC) && odC <= POCZATEK_MAKS, o: ok(odC) ? `${odC} okr. temu` : "–" },
                { k: "pB", t: "Ruch potwierdzony zamknięciem nad szczytem B", ok: !!pB, o: pB ? pB.x : "nie" },
            ] },
            { g: "Teoria zasięgów", lista: [
                { k: "N", t: "Zasięg N (podstawowy cel fali N) jeszcze nieosiągnięty i nad kursem", ok: !!N && !N.osiag && N.v > c, o: N ? `${N.v.toFixed(2).replace(".", ",")}${N.osiag ? " osiągnięty" : ""}` : "–" },
                { k: "cel", t: "Nad kursem jest nieosiągnięty zasięg", ok: !!cel, o: cel ? `${cel.k} ${pc(cel.v / c - 1)}` : "brak" },
            ] },
            { g: "Teoria czasu", lista: [
                { k: "czasC", t: "Dołek C w liczbie Kihon albo Taito (równe czasy)", ok: !!czasC, o: czasC || "nie" },
                { k: "okno", t: `Brak silnego okna zmiany (≥ ${OKNO_SILNE} źródła) w najbliższych ${OKNO_BLISKO} okresach`, ok: !okno, o: okno ? `${okno.x}, ${okno.sila} źródła` : "wolne" },
            ] },
            { g: "Interwały", lista: (inw ? [] : [{ k: "mies", t: "Trend miesięczny wzrostowy (≥ 4 z 5)", ok: !!mi && mi.trend === "wzrostowy", o: mi ? `${mi.plus} z 5` : "brak danych" }]).concat([
                { k: "dzien", t: inw ? "Tygodniowo potwierdza: kurs nad chmurą i Tenkan nad Kijun" : "Dziennie potwierdza: kurs nad chmurą i Tenkan nad Kijun", ok: !!dz && dz.chmura === "nad" && !!(dz.tk && dz.tk.nad), o: dz ? `${dz.plus} z 5` : (inw ? "brak świec tygodniowych" : "brak świec dziennych") },
            ]) },
        ];
        const wsz = grupy.flatMap((g) => g.lista), nOk = wsz.filter((q) => q.ok).length;
        return { grupy, n: nOk, max: wsz.length, idealny: nOk === wsz.length, braki: wsz.filter((q) => !q.ok).map((q) => q.k) };
    }
    /** Punkty wejścia na wykresie TYGODNIOWYM (tryb inwestorski): „tk” = przecięcie Tenkan nad Kijun, gdy kurs jest nad chmurą (silne kupna),
        „kijun” = odbicie od Kijun w trendzie (minimum dotknęło Kijun ±1 %, zamknięcie nad nią, Tenkan nad Kijun, kurs nad chmurą). Kijun wg Hosody
        jest poziomem równowagi, do którego kurs wraca — wejście przy cofnięciu do niej jest tańsze niż pościg. Tolerancja 1 % jest nasza.
        → {lista: [{i, x, typ, cena}], teraz: ostatnia świeca jest punktem wejścia, ostatni, odKijun, powod}. */
    function wejscia(an) {
        if (!an) return null;
        const L = an.L, sw = an.sw, n = sw.length, lista = [];
        for (let i = 1; i < n; i++) {
            if (![L.tenkan[i], L.kijun[i], L.tenkan[i - 1], L.kijun[i - 1], L.a[i], L.b[i]].every(ok)) continue;
            const nad = sw[i].c > Math.max(L.a[i], L.b[i]);
            if (!nad || L.tenkan[i] <= L.kijun[i]) continue;
            if (L.tenkan[i - 1] <= L.kijun[i - 1]) lista.push({ i, x: sw[i].x, typ: "tk", cena: sw[i].c });
            else if (sw[i].l <= L.kijun[i] * 1.01 && sw[i].c > L.kijun[i] && sw[i - 1].c > L.kijun[i - 1]) lista.push({ i, x: sw[i].x, typ: "kijun", cena: sw[i].c });
        }
        const o = an.odczyt, ostatni = lista[lista.length - 1] || null, teraz = !!ostatni && ostatni.i === n - 1;
        const kj = o.kijun ? o.kijun.odl : null;
        const powod = o.chmura !== "nad" ? "kurs nie jest nad chmurą tygodniową" : !(o.tk && o.tk.nad) ? "Tenkan pod Kijun" : kj != null && kj < 0 ? "kurs pod Kijun"
            : teraz ? "dziś jest punkt wejścia" : kj != null && kj > an.prog * 0.5 ? `kurs ${(kj * 100).toFixed(0)} % nad Kijun — poczekaj na cofnięcie do niej` : "blisko Kijun — dobra strefa wejścia";
        return { lista, teraz, ostatni, odKijun: kj, powod, strefa: o.chmura === "nad" && !!(o.tk && o.tk.nad) && kj != null && kj >= 0 && kj <= an.prog * 0.5 };
    }
    const HOSODA_KROTKO = { "5z5": "5/5", sanyaku: "Sanyaku", tk: "TK słabe", spanA: "przyszła chmura", spanB: "Senkou B", kijunR: "Kijun spada", kijunB: "daleko od Kijun",
        falaN: "nie fala N", poczatek: "C za dawno", pB: "bez przebicia B", N: "N osiągnięty", cel: "brak celu", czasC: "C poza Kihon / Taito", okno: "okno zmiany blisko", mies: "miesięczny", dzien: "dzienny" };

    const ICHI = { KIHON, HORYZONT, TENKAN, KIJUN, SENKOU_B, PRZESUN, FALE, ZASIEGI, dekoduj, zZamkniec, miesieczne, dataPo, linie, prog, piwoty, zasiegi, fala, czas, odczyt, analiza, najblizszaKihon, skoki, plan, BUFOR_ATR, ATR_MIN, przebicie, hosoda, wejscia, HOSODA_KROTKO };
    if (typeof module !== "undefined" && module.exports) module.exports = ICHI;
    else root.ICHI = ICHI;
})(typeof window !== "undefined" ? window : globalThis);
