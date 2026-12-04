// Wspólne, czyste funkcje strony „Fundamenta — jakość vs wycena”: formatowanie, wycena DCF / PEG (te same wzory co momentum/ocena.py),
// filtrowanie i sortowanie listy. W przeglądarce: window.W; w testach (node): module.exports.
"use strict";
(function (root) {
    const ok = (x) => x !== null && x !== undefined && Number.isFinite(x);

    function fmtPct(x, d = 1, znak = false) {
        if (!ok(x)) return "–";
        const v = (100 * x).toFixed(d).replace(".", ",");
        return (znak && x > 0 ? "+" : "") + v + " %";
    }
    function fmtNum(x, d = 2) { return ok(x) ? x.toFixed(d).replace(".", ",") : "–"; }
    function fmtUsd(x, d = 1) {
        if (!ok(x)) return "–";
        const a = Math.abs(x), s = x < 0 ? "−" : "";
        if (a >= 1e12) return s + (a / 1e12).toFixed(d).replace(".", ",") + " bln";
        if (a >= 1e9) return s + (a / 1e9).toFixed(d).replace(".", ",") + " mld";
        if (a >= 1e6) return s + (a / 1e6).toFixed(d).replace(".", ",") + " mln";
        return s + a.toFixed(2).replace(".", ",");
    }
    // waluta kart: USD (domyślnie) albo zł (karta spółki GPW ustawia W.WALUTA = "zł")
    function fmtCena(x) { return !ok(x) ? "–" : (typeof W !== "undefined" && W.WALUTA === "zł") ? x.toFixed(2).replace(".", ",") + " zł" : "$" + x.toFixed(2).replace(".", ","); }

    // DCF: przychody rosną g przez `lata`, potem wzrost liniowo do tg przez `wyg` lat; FCF = przychody × marża
    function dcf(p) {
        const { rev, marza, g, akcje, gotowka = 0, dlug = 0, r = 0.10, tg = 0.03, lata = 5, wyg = 5 } = p;
        if (!ok(rev) || rev <= 0 || !ok(marza) || marza <= 0 || !ok(akcje) || akcje <= 0 || !ok(g) || r <= tg) return null;
        let pv = 0, v = rev;
        const n = lata + wyg;
        for (let t = 1; t <= n; t++) {
            const gt = t <= lata ? g : g + (tg - g) * (t - lata) / wyg;
            v *= 1 + gt;
            pv += v * marza / Math.pow(1 + r, t);
        }
        pv += v * marza * (1 + tg) / (r - tg) / Math.pow(1 + r, n);
        return (pv + (gotowka || 0) - (dlug || 0)) / akcje;
    }
    // przychody i FCF w kolejnych latach prognozy (do wykresu)
    function prognoza(p) {
        const out = []; let v = p.rev;
        for (let t = 1; t <= p.lata; t++) { v *= 1 + p.g; out.push({ rok: t, rev: v, fcf: v * p.marza }); }
        return out;
    }
    // bisekcja: jaki wzrost (lub marża) daje wartość DCF równą cenie
    function implikowane(p, cena, pole, lo, hi) {
        const f = (x) => dcf({ ...p, [pole]: x });
        if (!ok(cena) || f(lo) === null || f(hi) === null || f(lo) > cena || f(hi) < cena) return null;
        for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (f(m) > cena) hi = m; else lo = m; }
        return (lo + hi) / 2;
    }
    function scenariusze(p) {
        return { bear: dcf({ ...p, g: p.g * 0.6, marza: p.marza * 0.85 }), base: dcf(p), bull: dcf({ ...p, g: p.g * 1.2, marza: p.marza * 1.1 }) };
    }
    function pegScen(pe, g) {
        if (!ok(pe) || pe <= 0 || !ok(g) || g <= 0) return null;
        const s = (f) => ({ g: g * f, peg: pe / (100 * g * f) });
        return { bear: s(0.67), base: s(1), bull: s(1.26) };
    }
    // PEG Lyncha: wzrost do PEG najwyżej 25 % rocznie (Lynch nie ufał trwałości szybszego wzrostu) — tylko informacja (etap 108: limit nie poprawiał wyboru)
    const LIMIT_LYNCH = 0.25;
    function peg25(pe, g) {
        return ok(pe) && pe > 0 && ok(g) && g > 0 ? pe / (100 * Math.min(g, LIMIT_LYNCH)) : null;
    }
    function pegEtykieta(peg) {
        if (!ok(peg) || peg <= 0) return "–";
        return peg < 1 ? "Nisko" : peg < 2 ? "Uczciwie" : peg < 3 ? "Drogo" : "Bardzo drogo";
    }
    const ETYKIETY = [[0.40, "Bardzo tania"], [0.15, "Niedowartościowana"], [-0.15, "Wyceniona uczciwie"], [-0.40, "Droga"], [-9, "Bardzo droga"]];
    // etykieta jak ocena.etykieta: najpierw PEG (< 0,5 / < 1 / < 2 / < 3 / ≥ 3), zapas: potencjał DCF
    const PEG_PROGI = [[0.5, "Bardzo tania"], [1, "Niedowartościowana"], [2, "Wyceniona uczciwie"], [3, "Droga"]];
    function etykietaPeg(peg) {
        if (!ok(peg) || peg <= 0) return null;
        const z = PEG_PROGI.find(([p]) => peg < p);
        return z ? z[1] : "Bardzo droga";
    }
    function etykieta(pot, peg) {
        if (ok(peg) && peg > 0) return etykietaPeg(peg);
        if (ok(pot)) return ETYKIETY.find(([p]) => pot >= p)[1];
        return null;
    }
    // pozycja na pasku dla PEG (0 = bardzo tania, 1 = bardzo droga): skala 0–4
    function pozycjaPeg(peg) {
        if (!ok(peg) || peg <= 0) return null;
        return Math.min(1, peg / 4);
    }
    // pozycja na pasku wyceny (0 = bardzo tania, 1 = bardzo droga) z potencjału
    function pozycjaWyceny(pot) {
        if (!ok(pot)) return null;
        const x = Math.max(-0.8, Math.min(0.8, pot));
        return 0.5 - x / 1.6;
    }
    function opisPercentyla(p) {
        if (!ok(p)) return { t: "brak danych", k: "brak" };
        const top = Math.max(1, Math.round(100 * (1 - p)));
        if (p >= 0.8) return { t: `Bardzo wysoko (top ${top} %)`, k: "b-dobrze" };
        if (p >= 0.6) return { t: `Wysoko (top ${top} %)`, k: "dobrze" };
        if (p >= 0.4) return { t: `Średnio (top ${top} %)`, k: "srednio" };
        if (p >= 0.2) return { t: `Nisko (dolne ${Math.round(100 * p)} %)`, k: "slabo" };
        return { t: `Bardzo nisko (dolne ${Math.max(1, Math.round(100 * p))} %)`, k: "b-slabo" };
    }
    function klasaOceny(o) { return !ok(o) ? "brak" : o >= 8 ? "o-swietna" : o >= 6 ? "o-dobra" : o >= 4 ? "o-srednia" : "o-slaba"; }

    // lista: filtr i sortowanie
    function filtruj(rows, f) {
        const q = (f.q || "").trim().toLowerCase();
        return rows.filter((r) => (!q || r.t.toLowerCase().includes(q) || (r.n || "").toLowerCase().includes(q))
            && (!f.sektor || r.s === f.sektor) && (!f.typ || r.typ === f.typ) && (!f.wycena || r.et === f.wycena)
            && (!f.strategia || (r.st[f.strategia] && r.st[f.strategia][0] >= (f.min || r.st[f.strategia][1])))
            && (!f.obserwowane || (f.lista || []).includes(r.t)) && (!f.jakosc || jakosc77(r)) && (!f.duzy || duzy(r)) && (!f.dyw || !!r.dw) && (!f.insiderzy || !!r.ik) && (!f.sila || (r.o && ok(r.o.sila) && r.o.sila >= 7)));
    }
    // znacznik jakości: spełnia wszystkie 7 kryteriów listy „Jakość” (etapy 74–75, 83)
    const JAKOSC = "Jakość (7 kryteriów)";
    const DUZY = "Duży zwycięzca (10+ lat)";
    function duzy(r) {
        const s = r && r.st && r.st[DUZY];
        return !!(s && s[0] === s[1] && s[1] > 0);
    }
    function jakosc77(r) {
        const s = r && r.st && r.st[JAKOSC];
        return !!(s && s[0] === s[1] && s[1] > 0);
    }
    // --- portfel: budowanie pozycji wg reguły użytkownika ---------------------------------------------------------------
    // na spółkę najwyżej 10 % konta (cel); pierwszy zakup = 20 % celu — od razu, gdy fundamenty są bardzo dobre (✔ Jakość 7/7 albo Ocena ogólna ≥ 7;
    // użytkownik: „nie wymagaj PEG 0–2 do pierwszego zakupu, jeżeli fundamenty są bardzo dobre, PEG to dodatek, nie wymóg”), inaczej przy PEG 0–2;
    // każdy kolejny = 10 % celu — najwyżej raz w miesiącu, tylko gdy PEG 0–2 i kurs zmienił się o co najmniej ±7 % od ostatniego zakupu. Bez zakupu przy ⬇.
    // Punkty 0–10 (tanio, ocena, wielkość) ustalają kolejność, gdy budżet miesiąca nie wystarcza na wszystko.
    const DOKUP = { limit: 0.10, pierwszy: 0.20, kolejny: 0.10, ruch: 0.07, pegMax: 2 };
    function punkty(r, liczbaSpolek) {
        if (!r || !ok(r.peg) || r.peg <= 0 || r.peg >= DOKUP.pegMax) return null;
        const n = ok(liczbaSpolek) && liczbaSpolek > 0 ? liczbaSpolek : null;
        const tanio = (DOKUP.pegMax - r.peg) / DOKUP.pegMax;
        const ocena = r.o && ok(r.o.ogolna) ? Math.min(1, Math.max(0, r.o.ogolna / 10)) : 0.5;
        const wielkosc = ok(r.rank) && n ? Math.max(0, 1 - (r.rank - 1) / n) : 0.5;
        return { tanio, ocena, wielkosc, punkty: 10 * (tanio + ocena + wielkosc) / 3 };
    }
    // bardzo dobre fundamenty (pierwszy zakup bez warunku PEG): ✔ Jakość 7/7 albo Ocena ogólna ≥ 7.
    const bardzoDobre = (r) => !!r && (jakosc77(r) || (!!r.o && ok(r.o.ogolna) && r.o.ogolna >= 7));
    function dokup(pozycje, wiersze, opcje) {
        const o = { konto: null, budzet: null, kurs: 1, dzis: new Date().toISOString().slice(0, 10), ...(opcje || {}) };
        const kurs = ok(o.kurs) && o.kurs > 0 ? o.kurs : 1;            // waluta konta za 1 USD (IKE: PLN); konto, cel i kwoty w walucie konta, ceny akcji w USD
        const liczbaSpolek = Object.keys(wiersze || {}).length;
        const wsz = pozycje.map((p) => ({ ...p, r: wiersze[p.t] || null }));
        wsz.forEach((x) => { x.cena = x.r && ok(x.r.c) ? x.r.c : null; x.wartosc = x.cena !== null ? x.cena * kurs * (x.akcje || 0) : 0; });
        const suma = wsz.reduce((a, x) => a + x.wartosc, 0), konto = ok(o.konto) && o.konto > 0 ? o.konto : suma, cel = DOKUP.limit * konto;
        wsz.forEach((x) => {
            x.waga = konto > 0 ? x.wartosc / konto : 0; x.kwota = 0; x.plan = 0; x.powod = ""; x.uwagi = []; x.czynniki = punkty(x.r, liczbaSpolek); x.mn = x.czynniki ? x.czynniki.punkty : 0;
            x.zysk = x.koszt && x.cena ? x.cena / x.koszt - 1 : null; x.cel = cel;
            const r = x.r, ref = x.ost && ok(x.ost.c) ? x.ost.c : x.koszt;
            x.ruch = ref && x.cena ? x.cena / ref - 1 : null;
            if (r && r.ow) x.uwagi.push(`❗ ostrzeżenia: ${r.ow} — sprawdź kartę`);
            if (!r || x.cena === null) { x.powod = "brak danych (spółka spoza aktualnego uniwersum mid-cap+)"; return; }
            if (r.sp) { x.powod = "⬇ fundamenty słabną 2 lata z rzędu — nie dokupuj"; return; }
            const pierwszy = !(x.akcje > 0), bezPeg = pierwszy && bardzoDobre(r);
            if (!x.czynniki && !bezPeg) {
                x.powod = `drogo (PEG ${ok(r.peg) ? fmtNum(r.peg) : "brak"}, ${pierwszy ? "pierwszy zakup przy 0–2 albo przy bardzo dobrych fundamentach (Jakość 7/7 lub Ocena ogólna ≥ 7)" : "dokup przy 0–2"}) — czekam`; return;
            }
            if (!x.czynniki) {   // pierwszy zakup bez warunku PEG — kolejność przy budżecie: ocena i wielkość, „tanio” = 0
                const ocena = r.o && ok(r.o.ogolna) ? Math.min(1, Math.max(0, r.o.ogolna / 10)) : 0.5, wielkosc = ok(r.rank) ? Math.max(0, 1 - (r.rank - 1) / liczbaSpolek) : 0.5;
                x.czynniki = { tanio: 0, ocena, wielkosc, punkty: 10 * (ocena + wielkosc) / 3 }; x.mn = x.czynniki.punkty;
                x.uwagi.push(`bardzo dobre fundamenty — pierwszy zakup bez warunku PEG (PEG ${ok(r.peg) && r.peg > 0 ? fmtNum(r.peg) : "brak"})`);
            }
            if (cel <= 0) { x.powod = "podaj wartość konta"; return; }
            if (x.wartosc >= cel - 0.005) { x.powod = "pozycja pełna (10 % konta)"; return; }
            if (!pierwszy && x.ost && x.ost.d && x.ost.d.slice(0, 7) === o.dzis.slice(0, 7)) { x.powod = `już kupione w tym miesiącu (${x.ost.d})`; return; }
            if (!pierwszy && x.ruch !== null && Math.abs(x.ruch) < DOKUP.ruch) { x.powod = `kurs ${fmtPct(x.ruch, 1, true)} od ostatniego zakupu — czekam na ruch ±${Math.round(100 * DOKUP.ruch)} %`; return; }
            x.pierwszy = pierwszy;
            if (r.cy) x.uwagi.push(r.csz ? "⚠ cykliczna przy rekordowym zysku — wg Lyncha niski PEG / P/E może oznaczać szczyt cyklu" : "⚠ cykliczna — PEG jej nie opisuje (Lynch)");
            x.plan = Math.min((pierwszy ? DOKUP.pierwszy : DOKUP.kolejny) * cel, cel - x.wartosc);
        });
        // budżet miesiąca (opcjonalnie): najpierw spółki z największą liczbą punktów
        let zostalo = ok(o.budzet) && o.budzet >= 0 ? o.budzet : Infinity;
        wsz.filter((x) => x.plan > 0).sort((a, b) => b.mn - a.mn).forEach((x) => {
            x.kwota = Math.min(x.plan, zostalo); zostalo -= x.kwota;
            if (x.kwota < x.plan - 0.005) x.uwagi.push(x.kwota > 0 ? "część zakupu — skończył się budżet" : "brak budżetu w tym miesiącu");
        });
        wsz.forEach((x) => { x.akcjeKup = x.cena ? x.kwota / (x.cena * kurs) : 0; });
        const potrzeba = wsz.reduce((a, x) => a + x.plan, 0), razem = wsz.reduce((a, x) => a + x.kwota, 0);
        return { pozycje: wsz, suma, konto, cel, potrzeba, razem, zostaje: Number.isFinite(zostalo) ? zostalo : 0 };
    }
    // średni koszt po dokupieniu (average costing)
    const sredniKoszt = (akcje, koszt, kup, cena) => (akcje + kup > 0 ? ((akcje || 0) * (koszt || 0) + kup * cena) / ((akcje || 0) + kup) : null);
    const KLUCZE = {
        ogolna: (r) => r.o && r.o.ogolna, wzrost: (r) => r.o && r.o.wzrost, sila: (r) => r.o && r.o.sila, wycena: (r) => r.o && r.o.wycena,
        combined: (r) => r.combined, momentum: (r) => r.mom, garp: (r) => r.garp, peg: (r) => r.peg, dcf: (r) => r.dcf_pot, zw: (r) => r.zw && r.zw["1r"], mc: (r) => r.mc, nazwa: (r) => r.n,
        lr: (r) => r.st["7/7 (niskie ryzyko)"] ? r.st["7/7 (niskie ryzyko)"][0] : null, jak: (r) => r.st["Jakość (7 kryteriów)"] ? r.st["Jakość (7 kryteriów)"][0] : null,
    };
    function sortuj(rows, klucz, kier) {
        const f = KLUCZE[klucz] || KLUCZE.ogolna;
        return [...rows].sort((a, b) => {
            const x = f(a), y = f(b);
            if (x === y) return 0;
            if (x === null || x === undefined) return 1;
            if (y === null || y === undefined) return -1;
            if (klucz === "peg") { if (x <= 0) return 1; if (y <= 0) return -1; }
            return (typeof x === "string" ? x.localeCompare(y) : x - y) * kier;
        });
    }
    // seria kwartalna -> TTM (suma 4 ostatnich) i roczna z kwartałów
    function ttmSeria(q, idx) {
        const out = [];
        for (let i = 3; i < q.length; i++) {
            const z = q.slice(i - 3, i + 1).map((x) => x[idx]);
            out.push([q[i][0], z.every(ok) ? z.reduce((a, b) => a + b, 0) : null]);
        }
        return out;
    }

    // fazy rozwoju spółki — DŁUGOTERMINOWE, każda raz na cały cykl (użytkownik: „myślałem, że to fazy raz na cały cykl spółki”):
    // każdy rok obrotowy (i ostatnie 12 mies.) oceniamy z okna 3 lat, a fazy 1 → 2 → 3 → 4 tylko idą do przodu:
    //   suma zysku z 3 lat ≤ 0 — 1 Start (2 Hiperwzrost, gdy strata maleje); zysk z 3 lat > 0 — 4 Zwrot kapitału, gdy dywidendy + skup z 3 lat ≥ 20 %
    //   zysku z 3 lat; 2 Hiperwzrost, gdy przychody rosną ≥ 25 % rocznie (3 lata) przy marży < 10 %; inaczej 3 Dźwignia operacyjna;
    //   5 Schyłek — dwa lata z rzędu przychody niższe niż 5 lat wcześniej i średnia przychodów z 3 lat niższa niż z 3 poprzednich lat.
    // Wyjście ze schyłku (użytkownik: „przychody i profit powinny przebić szczyt”) dopiero, gdy przychody I typowy zysk z 3 lat (mediana) przebiją szczyty sprzed
    // schyłku; fazę liczymy wtedy od nowa z bieżących danych (Dickinson 2011: faza wynika z tego, co spółka robi teraz, nie z wieku;
    // Damodaran 2024: odrodzona spółka zachowuje się jak młodsza), a dalej znów tylko do przodu.
    // Zmiana struktury (przychody −30 % w rok bez załamania marży — wydzielenie, zmiana księgowa) nie jest schyłkiem: od tego roku historia od nowa.
    // d.ltm = ostatni punkt to 12 mies. (nakłada się na ostatni rok obrotowy, więc okno to: 12 mies. + 2 lata obrotowe przed ostatnim).
    // etapy cyklu życia firmy wg A. Damodarana („Narrative and Numbers”, 2017; pol. „Wycena firmy. Storytelling i liczby”, 2019, s. 300; „The Corporate Life Cycle”, 2024)
    const FAZY = ["Start-up", "Wczesny wzrost", "Szybki wzrost", "Dojrzały wzrost", "Dojrzała stabilizacja", "Faza schyłkowa"];
    const SCHYLEK = 6;
    function fazyLat(d) {
        const { rev, zysk } = d, n = rev.length, out = [];
        const suma = (a, idx) => { const v = idx.filter((j) => j >= 0 && ok(a[j])).map((j) => a[j]); return v.length ? v.reduce((x, y) => x + y, 0) : null; };
        const srednia = (a, idx) => { const v = idx.filter((j) => j >= 0 && ok(a[j])).map((j) => a[j]); return v.length >= 2 ? v.reduce((x, y) => x + y, 0) / v.length : null; };
        let maks = 0, spadekPoprz = false, schylek = false, szczytR = -Infinity, szczytZ = -Infinity, poczatek = 0, wolnoPoprz = false, szybkoPoprz = false;
        for (let i = 0; i < n; i++) {
            const r = rev[i], ostatni12 = d.ltm && i === n - 1;
            if (!ok(r) || r <= 0) { out.push(null); continue; }
            // zmiana struktury (wydzielenie spółki, zmiana księgowa): przychody −30 % w rok przy marży ≥ 80 % poprzedniej → historię liczymy od nowa
            const rp = i > 0 ? rev[i - 1] : null, zp = i > 0 ? zysk[i - 1] : null;
            if (!ostatni12 && ok(rp) && rp > 0 && r < 0.7 * rp && ok(zp) && zp > 0 && ok(zysk[i]) && zysk[i] / r >= 0.8 * (zp / rp)) {
                poczatek = i; szczytR = -Infinity; szczytZ = -Infinity; schylek = false; spadekPoprz = false; wolnoPoprz = false; szybkoPoprz = false;
            }
            const jest = (j) => j >= poczatek;
            const b = ostatni12 ? i - 1 : i, okno = [b - 2, b - 1, i].filter(jest), wczesniej = [b - 5, b - 4, b - 3].filter(jest);
            const r5 = jest(b - 5) && ok(rev[b - 5]) ? rev[b - 5] : null, r3 = jest(b - 3) && ok(rev[b - 3]) ? rev[b - 3] : null;
            const s3 = srednia(rev, okno), s3w = srednia(rev, wczesniej);
            const spadek = !!(s3 !== null && s3w !== null && s3 < s3w && (r5 !== null ? r < r5 : r3 !== null && r < r3));
            const z3 = suma(zysk, okno);
            const g3 = r3 !== null && r3 > 0 ? Math.pow(r / r3, 1 / 3) - 1 : (i > 0 && ok(rev[i - 1]) && rev[i - 1] > 0 ? r / rev[i - 1] - 1 : null);
            // wolny wzrost: przychody 5 lat (zapas 3 lata) < 6 % rocznie — dojrzała stabilizacja dopiero, gdy trwa 2 lata z rzędu (cykliczne dołki nie wystarczą)
            const g5 = r5 !== null && r5 > 0 ? Math.pow(r / r5, 1 / 5) - 1 : null;
            const wolno = !!(z3 !== null && z3 > 0 && ok(g5) && g5 < 0.06 && (!ok(g3) || g3 < 0.06));
            let f = null;  // etap z bieżących danych (okno 3 lat)
            if (z3 !== null) {
                if (z3 <= 0) f = (i > 0 && ok(zysk[i - 1]) && ok(zysk[i]) && zysk[i] > zysk[i - 1]) || (ok(g3) && g3 >= 0.25) ? 2 : 1;   // strata maleje / sprzedaż szybko rośnie → wczesny wzrost
                else if (wolno && wolnoPoprz) f = 5;
                else if (ok(g3) && g3 >= 0.20) f = 3;
                else f = 4;
            }
            // „typowy” zysk z 3 lat = mediana (jeden rok z jednorazowym zyskiem nie zawyża szczytu, np. MDLZ 2015); przy 1–2 latach — średnia
            const zw = okno.filter((j) => ok(zysk[j])).map((j) => zysk[j]).sort((x, y) => x - y);
            const zs3 = zw.length >= 3 ? zw[1] : zw.length ? zw.reduce((x, y) => x + y, 0) / zw.length : null;
            if (schylek) {
                // wyjście ze schyłku: przychody i typowy zysk z 3 lat (mediana) powyżej szczytów sprzed schyłku → faza od nowa z bieżących danych
                if (r > szczytR && zs3 !== null && zs3 > szczytZ && f) { schylek = false; maks = f; out.push(f); }
                else out.push(SCHYLEK);
            } else if (spadek && (ostatni12 ? out[i - 1] === SCHYLEK || spadekPoprz : spadekPoprz)) {
                schylek = true; out.push(SCHYLEK);
            } else {
                // odmłodzenie (Damodaran): dojrzała spółka, której przychody znów rosną ≥ 20 % rocznie (3 lata) drugi rok z rzędu, wraca do szybkiego wzrostu
                if (f === 3 && maks > 3 && szybkoPoprz) maks = 3;
                else if (f) maks = Math.max(maks, f);
                out.push(maks || null);
            }
            if (!schylek) { szczytR = Math.max(szczytR, r); if (zw.length >= 3) szczytZ = Math.max(szczytZ, zs3); }  // szczyt zysku tylko z pełnych okien 3 lat
            if (!ostatni12) { spadekPoprz = spadek; wolnoPoprz = wolno; szybkoPoprz = f === 3; }
        }
        return out;
    }

    // --- prognoza wg typu spółki (Lynch): ostrożnie, bez euforii ---------------------------------------------------------------
    // wzrost zysku = 0,8 × NAJNIŻSZY z (przychody 3 lata, przychody 5 lat, prognoza EPS analityków), przycięty do zakresu, jaki Lynch uważał
    // za realny dla typu; P/E na koniec = niższe z (dzisiejsze, mediana z 5 lat) — zakładamy, że P/E nie rośnie, a premia ponad normę znika;
    // cykliczne liczymy od średniego zysku z 5 lat (nie od szczytu cyklu). Warianty: ostrożny (wzrost × 0,5, P/E × 0,8),
    // bazowy, lepszy (wzrost × 1,25, ale nie ponad górę zakresu typu; P/E bez zmian). Dywidenda osobno (nie w cenie).
    const ZAKRES_TYPU = { "Wolno rosnąca": [0, 0.05], "Stabilnie rosnąca": [0.03, 0.12], "Szybko rosnąca": [0.08, 0.25], "Cykliczna": [0, 0.06],
        "Wychodząca z kłopotów": [0, 0.08], "Ukryte aktywa": [0, 0.04], "Duży zwycięzca (10+ lat)": [0.05, 0.15] };
    function prognozaTypu(d) {
        const zak = ZAKRES_TYPU[d.typ];
        if (!zak) return { brak: "nieznany typ spółki" };
        const eps0 = ok(d.eps_baza) && d.eps_baza > 0 ? d.eps_baza : null;
        if (!eps0) return { brak: "spółka nie ma dodatniego zysku — nie da się rozsądnie prognozować ceny z zysku" };
        if (!(ok(d.pe) && d.pe > 0) || !ok(d.cena)) return { brak: "brak P/E" };
        const kand = [d.rev_cagr3, d.rev_cagr5, d.eps_next5].filter(ok);
        if (!kand.length) return { brak: "brak historii wzrostu" };
        const clip = (x) => Math.max(zak[0], Math.min(zak[1], x));
        const g = Math.min(clip(0.8 * Math.min(...kand)), 0.8 * zak[1]);   // bazowy najwyżej 80 % górnej granicy typu — sufit zostaje dla wariantu „lepszy”
        const peEndZ = (e0) => Math.min(d.cena / e0, ok(d.pe_med5) && d.pe_med5 > 0 ? d.pe_med5 : d.cena / e0);   // P/E nie rośnie
        // spółka cykliczna z dzisiejszym zyskiem (eps_teraz) wyższym niż średni z cyklu: trzy warianty = trzy drogi cyklu —
        // ostrożny: zysk wraca do średniej z 5 lat, bazowy: połowa drogi, lepszy: zysk zostaje na dzisiejszym poziomie (wzrost w zakresie typu)
        const cykl = d.typ === "Cykliczna" && ok(d.eps_teraz) && d.eps_teraz > eps0;
        const e = cykl ? { ostrozny: eps0, bazowy: (eps0 + d.eps_teraz) / 2, lepszy: d.eps_teraz } : { ostrozny: eps0, bazowy: eps0, lepszy: eps0 };
        const war = { ostrozny: [clip(g * 0.5), 0.8], bazowy: [g, 1], lepszy: [Math.min(zak[1], g * 1.25), 1] };
        // cykliczna, która jest też wyraźnie szybko rosnąca (szybka = true): wariant „lepszy” jak u szybko rosnącej — od dzisiejszego zysku,
        // wzrost 0,8 × najniższy z historii / prognozy w zakresie szybko rosnącej, najwyżej 20 % rocznie; P/E dalej nie rośnie
        const zs = ZAKRES_TYPU["Szybko rosnąca"], gSzybka = cykl && d.szybka ? Math.min(0.2, Math.max(zs[0], Math.min(zs[1], 0.8 * Math.min(...kand)))) : null;
        if (gSzybka !== null) war.lepszy = [gSzybka, 1];
        const peTeraz = d.cena / eps0, peEnd = peEndZ(eps0);
        const lata = d.lata || 5, out = { g, peTeraz, peEnd, eps0, cykl, szybka: gSzybka !== null, zakres: zak, war: {} };
        Object.entries(war).forEach(([k, [gk, mn]]) => {
            const e0 = e[k], pt = d.cena / e0, pk = peEndZ(e0) * mn, ceny = [d.cena];
            for (let t = 1; t <= lata; t++) ceny.push(e0 * Math.pow(1 + gk, t) * (pt + (pk - pt) * t / lata));
            out.war[k] = { g: gk, pe: pk, eps: e0, ceny, cagr: Math.pow(ceny[lata] / d.cena, 1 / lata) - 1 };
        });
        return out;
    }

    // Ile zarobi akcjonariusz (rocznie, 5 lat) — rozkład prognozy wg typu na: wzrost zysku spółki, zmianę P/E (cena = zysk × P/E),
    // skup akcji (mniej akcji = większy zysk na akcję; tempo z 3 lat, najwyżej ±5 % rocznie) i dywidendę (dzisiejsza stopa, bez wzrostu).
    // razem = (1 + wzrost)(1 + zmiana P/E)(1 + skup) − 1 + dywidenda. Skup nie jest w prognozie wg typu (ta liczy zysk spółki), więc nie liczymy go podwójnie.
    function zwrotAkcjonariusza(pr, d) {
        if (!pr || !pr.war) return null;
        const lata = d.lata || 5;
        const skup = ok(d.akcje_3l) && d.akcje_3l > -1 ? Math.max(-0.05, Math.min(0.05, 1 - Math.pow(1 + d.akcje_3l, 1 / 3))) : 0;
        const dyw = ok(d.div) && d.div > 0 ? d.div : 0;
        const out = { skup, dyw, war: {} };
        Object.entries(pr.war).forEach(([k, w]) => {
            const pt = d.cena / w.eps, peZm = Math.pow(w.pe / pt, 1 / lata) - 1;
            const razem = (1 + w.g) * (1 + peZm) * (1 + skup) - 1 + dyw;
            out.war[k] = { zysk: w.g, pe: peZm, skup, dyw, razem, x10k: 10000 * Math.pow(1 + razem, lata) };
        });
        return out;
    }

    // składniki ocen: wzrost / wycena na surowych wskaźnikach; siła finansowa na czterech filarach
    const GRUPY = {
        wzrost: [["rev_1y", "Przychody 1 rok"], ["rev_cagr3", "Przychody 3 lata (rocznie)"], ["rev_cagr5", "Przychody 5 lat (rocznie)"], ["ni_1y", "Zysk netto 1 rok"],
            ["ni_5y", "Zysk netto 5 lat"], ["eps_next5", "Prognoza EPS 5 lat"], ["rev_lata_10", "Lata z przychodami > 10 %"], ["zysk_lata", "Lata ze wzrostem zysku"], ["przysp", "Tempo przychodów (przyspiesza)"]],
        sila: [["marze", "Marże"], ["zwrot", "Zwrot na kapitale"], ["bilans", "Bilans"], ["przeplywy", "Przepływy i akcje"]],
        wycena: [["pe", "P/E (mniej = lepiej)"], ["peg", "PEG (mniej = lepiej)"], ["ps", "P/S (mniej = lepiej)"], ["pfcf", "P/FCF (mniej = lepiej)"],
            ["fcf_yield", "Stopa FCF"], ["dcf_pot", "Potencjał DCF"]],
    };
    // Surowe wskaźniki w czterech filarach oceny ogólnej. Wagi: 25 % na każdy filar.
    // Składowe są medianami percentyli, żeby nie liczyć kilka razy niemal tego samego zjawiska.
    const mediana = (a) => { const x = a.slice().sort((u, v) => u - v), n = x.length; return n ? (n % 2 ? x[(n - 1) / 2] : (x[n / 2 - 1] + x[n / 2]) / 2) : null; };
    const MIN_GRUPY = { wzrost: 4, sila: 3, wycena: 3 };
    function skladOceny(pct, grupa, grupy) {
        const el = (grupy || GRUPY)[grupa].map(([p, n]) => ({ pole: p, nazwa: n, pkt: ok(pct[p]) ? Math.round(100 * pct[p]) : null }));
        const z = el.filter((x) => x.pkt !== null);
        const ocena = z.length >= (MIN_GRUPY[grupa] || 1) ? Math.round(10 * z.reduce((a, x) => a + pct[x.pole], 0) / z.length * 10) / 10 : null;
        return { el, ocena, liczone: z.length };
    }
    // miejsce w rankingu (1 = najlepsza) wg funkcji klucza wśród wierszy z wartością
    // kierunek wskaźnika (jak GRUPY w ocena.py): 1 = więcej lepiej, -1 = mniej lepiej
    const KIER = { de: -1, debt_assets: -1, pe: -1, peg: -1, peg_h: -1, pe_norm_score: -1, ps: -1, pfcf: -1, akcje_3l: -1, capex_przych: -1, kapital_3l: -1 };
    const DODATNIE = ["pe", "peg", "peg_h", "pe_norm_score", "pfcf", "ps"];
    // percentyl wartości v wśród wartości wszystkich spółek (etap 77) (jak ocena.percentyle): (mniejsze + ½ równych) / n, odwrócony dla „mniej lepiej”
    function percentyl(lst, v, pole) {
        if (!ok(v) || !lst || lst.length < 5 || (DODATNIE.includes(pole) && v <= 0) || (pole === "de" && v < 0)) return null;
        const mn = lst.filter((x) => x < v).length, rw = lst.filter((x) => x === v).length;
        const p = (mn + 0.5 * rw) / lst.length;
        return (KIER[pole] || 1) > 0 ? p : 1 - p;
    }
    // Ocena ogólna: wzrost 40 %, jakość 35 %, wycena 25 %. Każda część musi mieć pokrycie.
    // Scoring USA: fundamenty 90 % (Quality 40 / Growth 30 / Valuation 20), Momentum 10 %.
    // Ścieżka GPW pozostaje zgodna ze starszym scoringiem opartym na BiznesRadar.
    const OGOLNA = [["wzrost", 0.40], ["sila", 0.35], ["wycena", 0.25]];
    const GROWTH_WAGI = { rev_ps_cagr3: 0.35, eps_norm_cagr3: 0.35, eps_growth_consistency: 0.20, sales_ps_accel: 0.10 };
    const QUALITY_GROUPS = {
        rentownosc: { fields: ["gross_profit_assets", "fcf_roic_5y", "gross_margin_5y", "gross_margin_trend5", "eps_positive"], weight: 0.35, min: 2 },
        gotowka: { fields: ["fcf_margin_5y", "fcf_positive_rate5", "fcf_conversion_5y"], weight: 0.25, min: 1 },
        bezpieczenstwo: { fields: ["de", "debt_assets", "qr", "net_cash_mc", "ocf_dlug", "interest_coverage"], weight: 0.20, min: 2 },
        akcjonariusze: { fields: ["oper_margin_5y", "akcje_3l"], weight: 0.20, min: 1 }
    };
    const VALUATION_GROUPS = {
        mnozniki: { fields: ["pe_norm_score", "peg_h"], weight: 0.50, min: 1 },
        gotowka: { fields: ["fcf_yield", "dcf_pot"], weight: 0.50, min: 1 }
    };
    function weightedPercentileScore(pct, weights, minimum = 1, required = []) {
        const entries = Object.entries(weights).filter(([field]) => ok(pct[field]));
        if (entries.length < minimum || (required.length && !required.every((field) => entries.some(([name]) => name === field)))) return null;
        const total = entries.reduce((sum, [, weight]) => sum + weight, 0);
        return total ? 10 * entries.reduce((sum, [field, weight]) => sum + pct[field] * weight, 0) / total : null;
    }
    function ocenyZ(pct, grupy) {
        if (grupy) {
            const G = grupy, o = {};
            Object.keys(GRUPY).forEach((g) => { o[g] = skladOceny(pct, g, G).ocena; });
            const oldWeights = { wzrost: 0.40, sila: 0.35, wycena: 0.25 };
            o.ogolna = Object.values(oldWeights).every((_, i) => o[Object.keys(oldWeights)[i]] !== null)
                ? Math.round(Object.entries(oldWeights).reduce((sum, [g, weight]) => sum + o[g] * weight, 0) * 10) / 10 : null;
            return o;
        }
        const growth = weightedPercentileScore(pct, GROWTH_WAGI, 2, ["rev_ps_cagr3", "eps_norm_cagr3"]);
        const qualityParts = {}, qualityWeights = {};
        Object.entries(QUALITY_GROUPS).forEach(([name, cfg]) => {
            const values = cfg.fields.map((field) => pct[field]).filter(ok);
            qualityParts[name] = values.length >= cfg.min ? mediana(values) : null;
            qualityWeights[name] = cfg.weight;
        });
        const quality = weightedPercentileScore(qualityParts, qualityWeights, 3);
        const valuationParts = {}, valuationWeights = {};
        Object.entries(VALUATION_GROUPS).forEach(([name, cfg]) => {
            const values = cfg.fields.map((field) => pct[field]).filter(ok);
            valuationParts[name] = values.length >= cfg.min ? mediana(values) : null;
            valuationWeights[name] = cfg.weight;
        });
        const valuation = weightedPercentileScore(valuationParts, valuationWeights, 2);
        const fundamental = [quality, growth, valuation].every(ok) ? (0.40 * quality + 0.30 * growth + 0.20 * valuation) / 0.90 : null;
        return { wzrost: ok(growth) ? Math.round(growth * 10000) / 10000 : null,
            sila: ok(quality) ? Math.round(quality * 10000) / 10000 : null,
            quality: ok(quality) ? Math.round(quality * 10000) / 10000 : null,
            wycena: ok(valuation) ? Math.round(valuation * 10000) / 10000 : null,
            fundamental: ok(fundamental) ? Math.round(fundamental * 1000000) / 1000000 : null,
            ogolna: ok(fundamental) ? Math.round(fundamental * 10) / 10 : null };
    }
    const POLA_WLASNE = [
        ["rev_ps_cagr3","Sprzedaż na akcję — CAGR 3 lata","%"],["eps_norm_cagr3","Znormalizowany EPS — CAGR 3 lata","%"],
        ["eps_growth_consistency","Odsetek lat ze wzrostem EPS","%"],["sales_ps_accel","Przyspieszenie sprzedaży na akcję","%"],
        ["gross_profit_assets","Zysk brutto / aktywa","%"],["fcf_roic_5y","FCF ROIC — średnia 5 lat","%"],["gross_margin_5y","Marża brutto — średnia 5 lat","%"],
        ["gross_margin_trend5","Trend marży brutto","%"],["eps_positive","Dodatni znormalizowany EPS",""],
        ["fcf_margin_5y","Marża FCF — średnia 5 lat","%"],["fcf_positive_rate5","Udział lat z dodatnim FCF","%"],["fcf_conversion_5y","Konwersja zysku netto w FCF","%"],
        ["de","Dług / kapitał własny",""],["debt_assets","Dług / aktywa","%"],["qr","Quick ratio — płynność",""],["net_cash_mc","Gotówka netto / kapitalizacja","%"],["ocf_dlug","Przepływy operacyjne / dług",""],
        ["interest_coverage","Pokrycie odsetek",""],["oper_margin_5y","Marża operacyjna — średnia 5 lat","%"],
        ["akcje_3l","Zmiana liczby akcji — 3 lata","%"],["pe_norm_score","P/E na znormalizowanym zysku",""],
        ["peg_h","PEG-H z historii EPS",""],["fcf_yield","FCF Yield","%"],["dcf_pot","Potencjał DCF","%"]
    ];

    // dobra cena wg typu spółki (jak ocena.CENA_TYPU): [próg PEG lub null, opis]
    const CENA_TYPU = { "Duży zwycięzca (10+ lat)": [2.0, "PEG 1–2 to cena godziwa, poniżej 1 okazja, powyżej 2 drogo (zasada użytkownika; nie testowana — brak historii prognoz)"],
        "Stabilnie rosnąca": [1.5, "PEG ≤ 1,5 to rozsądna cena (autor); u nas najlepszy typ (mediana 5 lat 83 %); progu PEG z prognozą analityków nie mogliśmy sprawdzić"],
        "Szybko rosnąca": [1.6, "PEG ≤ 1,6, okazja poniżej 1 (autor); progu PEG z prognozą analityków nie mogliśmy sprawdzić — kluczowe, czy wzrost się utrzyma"],
        "Wolno rosnąca": [null, "autor: P/E w okolicach kilkunastu; u nas wolno rosnące z P/E ≤ 18 wypadały gorzej (43 % vs 65 % w 5 lat)"],
        "Cykliczna": [null, "autor: niskie P/E to pułapka; u nas nie było gorzej (79 % = 79 %), ale prognozy wzrostu są mało wiarygodne"],
        "Wychodząca z kłopotów": [null, "ważne: czy przetrwa (gotówka, dług) i czy plan naprawy działa"],
        "Ukryte aktywa": [null, "wartość w aktywach, nie w zyskach — wymaga cierpliwości"] };

    function miejsce(rows, t, f) {
        const z = rows.filter((r) => ok(f(r))).sort((a, b) => f(b) - f(a));
        const i = z.findIndex((r) => r.t === t);
        return i < 0 ? null : { miejsce: i + 1, z: z.length };
    }

    // motyw ciemny / jasny: przycisk w nagłówku, wybór w localStorage `fundamenta_motyw` (bez wyboru — wg systemu)
    if (typeof document !== "undefined") {
        const KM = "fundamenta_motyw", root = document.documentElement;
        const ciemny = () => root.dataset.motyw ? root.dataset.motyw === "ciemny" : !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
        const przycisk = () => {
            const w = document.querySelector(".gora .w"); if (!w || document.getElementById("motyw")) return;
            const b = document.createElement("button"); b.id = "motyw"; b.className = "motyw"; b.type = "button";
            const ustaw = () => { b.textContent = ciemny() ? "☀" : "🌙"; b.title = ciemny() ? "Motyw jasny" : "Motyw ciemny"; };
            b.addEventListener("click", () => { root.dataset.motyw = ciemny() ? "jasny" : "ciemny"; try { localStorage.setItem(KM, root.dataset.motyw); } catch (e) { /* tryb prywatny */ } ustaw(); });
            ustaw(); w.appendChild(b);
        };
        if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", przycisk); else przycisk();
    }
    const W = { WALUTA: "USD", OGOLNA, bardzoDobre, prognozaTypu, zwrotAkcjonariusza, ZAKRES_TYPU, dokup, DOKUP, punkty, sredniKoszt, duzy, DUZY, CENA_TYPU, jakosc77, JAKOSC, etykietaPeg, pozycjaPeg, GRUPY, skladOceny, percentyl, ocenyZ, POLA_WLASNE, miejsce, fmtPct, fmtNum, fmtUsd, fmtCena, dcf, prognoza, implikowane, scenariusze, pegScen, pegEtykieta, etykieta, pozycjaWyceny, opisPercentyla, klasaOceny, filtruj, sortuj, ttmSeria, fazyLat, FAZY, peg25, LIMIT_LYNCH, ok };
    if (typeof module !== "undefined" && module.exports) module.exports = W;
    else root.W = W;
})(typeof window !== "undefined" ? window : this);

