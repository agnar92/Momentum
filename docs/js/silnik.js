/* Silnik metody w przeglądarce — wierne przeniesienie momentum/metoda.py (`ocena` i funkcje pomocnicze).
   Po co: raporty z AI dla spółek spoza naszej listy (zakładka Analiza) liczą wszystkie kroki metody tym samym kodem co karty z danych.
   Zgodność z Pythonem sprawdza tests/js/silnik.test.js na wszystkich kartach (statusy i liczby).
   Ładowany jako window.SILNIK (wymaga window.M z metoda.js), w Node przez require(). */
"use strict";
(function (root) {
    const M = (typeof module !== "undefined" && module.exports) ? require("./metoda.js") : root.M;
    const PROGI = {
        GPW: { przychody: 0.07, ebit: 0.07, kapitalizacja: 300e6, lata_wyplat: 4, wyplata: "dywidenda", waluta: "PLN" },
        USA: { przychody: 0.10, ebit: 0.10, kapitalizacja: 2e9, lata_wyplat: 4, wyplata: "dywidenda lub skup", waluta: "USD" },
    };
    const LATA = 5, REGULARNY = 4, LATA_PO_STRACIE = 4, ZM_OKNO = 26, SPADEK_SIGMA = 1.0, SPADEK_TYG = 9, ZM_ODSTAJE = 1.5, KOREKTA = -0.10, BESSA = -0.20;
    const WZROST_MAX = 0.30, SKUP_TOLERANCJA = 0.01, LATA_WYPRZEDZENIA = 3, PODATEK = { GPW: 0.19, USA: 0.21 };
    const BUFOR_KAPITALU = [0.08, 0.05], SPADEK_ZYSKU = 0.25;   // spółki finansowe zamiast zadłużenia i płynności (metoda.py)
    const DLUG_KAPITAL = [1.0, 2.0], PLYNNOSC_MIN = 1.0, GOTOWKA_ZYSK = [1.0, 0.8], ROCE_MIN = 0.25;
    // kolejne kontrole sprawozdań — progi nasze (jak w metoda.py)
    const ZYSKOWNE_LATA = [5, 4], MARZA_NETTO_FCF = [0.10, 0.05], NALEZNOSCI_PP = [0.05, 0.10], SBC_PRZYCH = [0.05, 0.10], POKRYCIE_ODSETEK = [8.0, 3.0],
        DLUG_NETTO_EBIT = [3.0, 5.0], DLUG_KROTKI = [0.25, 0.50], PRZEJECIA_PRZYCH = [0.10, 0.25], OHLSON = [0.10, 0.50], OHLSON_DEFLATOR = 6.0;
    // jakość spółki USA (= metoda.JAKOSC_WSK): [klucz, filar, kierunek: 1 więcej lepiej, -1 mniej lepiej, "s" status, 0 informacja]
    const JAKOSC_FILARY = ["rentownosc", "trwalosc", "wzrost", "zyski", "bezpieczenstwo", "alokacja"];
    const JAKOSC_WSK = {
        // punktowane tylko wskaźniki z wieloletnich badań; 0 = informacja (= metoda.JAKOSC_WSK)
        zw: [["gpa", "rentownosc", 1], ["cfoa", "rentownosc", 1], ["roic", "rentownosc", 1], ["marza_op", "rentownosc", 1], ["marza_fcf", "rentownosc", 1],
            ["marza_brutto", "rentownosc", 1], ["lata_roic", "trwalosc", 1], ["stab_gm", "trwalosc", -1], ["stab_mop", "trwalosc", -1], ["regularnosc", "trwalosc", 1],
            ["ebit_ps", "wzrost", 1], ["fcf_ps", "wzrost", 1], ["roic_przyr", "wzrost", 1], ["wzrost5", "wzrost", 1],
            ["wzrost10", "wzrost", 0], ["reinwestycja", "wzrost", 0], ["rd", "wzrost", 0], ["odroczone", "wzrost", 0],
            ["accruals", "zyski", -1], ["cfo_ni", "zyski", 1], ["beneish", "zyski", -1], ["naleznosci", "zyski", -1], ["zapasy", "zyski", -1], ["sbc", "zyski", 0],
            ["dlug_ebitda", "bezpieczenstwo", -1], ["pokrycie", "bezpieczenstwo", 1], ["dlug_aktywa", "bezpieczenstwo", -1], ["ohlson", "bezpieczenstwo", -1],
            ["altman", "bezpieczenstwo", 1], ["zm_roa", "bezpieczenstwo", -1], ["beta", "bezpieczenstwo", -1], ["wnip", "bezpieczenstwo", 0],
            ["akcje", "alokacja", -1], ["przejecia", "alokacja", -1], ["wyplaty", "alokacja", "s"], ["capex_da", "alokacja", 0]],
        fin: [["roe", "rentownosc", 1], ["roa", "rentownosc", 1], ["lata_roe", "trwalosc", 1], ["stab_roe", "trwalosc", -1], ["regularnosc", "trwalosc", 1],
            ["eps_ps", "wzrost", 1], ["wzrost5", "wzrost", 1], ["wzrost10", "wzrost", 0],
            ["bufor", "bezpieczenstwo", 1], ["zm_roa", "bezpieczenstwo", -1], ["beta", "bezpieczenstwo", -1], ["spadki", "bezpieczenstwo", -1], ["akcje", "alokacja", -1]],
    };
    const JAKOSC_MIN_FILAROW = { zw: 4, fin: 3 }, JAKOSC_KOSZT_KAPITALU = 0.08, JAKOSC_ROE_FIN = 0.10, JAKOSC_SPELNIA = 80, JAKOSC_OBSERWUJ = 50;
    // warunki „jakościowej” poza wynikiem (= metoda.py): zwrot ponad koszt kapitału, trwale (≥ 80 % lat), zysk i przychody na akcję rosną
    const JAKOSC_STALE = 0.8;
    const FLAGA_EMISJA = 0.05, FLAGA_OHLSON = 0.50, FLAGA_BENEISH = -1.78, FLAGA_BENEISH_CFO = 0.8, FLAGA_BENEISH_AKR = 0.05, FLAGA_DLUG = 4.0, STATUS_PKT = { ok: 100, czesc: 50, nie: 0 };
    const FIN_POLA = ["ocf", "capex", "assets", "eq", "aobr", "lc", "nal", "cash", "zob", "ppe", "goodwill", "wnip", "re", "odr", "rpo", "zapasy"];

    const jest = (x) => x !== null && x !== undefined;
    const dni = (a, b) => Math.round((Date.parse(a.slice(0, 10) + "T00:00:00Z") - Date.parse(b.slice(0, 10) + "T00:00:00Z")) / 864e5);   // a − b w dniach
    const ost = (l) => l[l.length - 1];
    const kol = (r, i) => r && r.length > i ? r[i] : null;
    const nz = (x) => jest(x) ? x : null;
    const suma = (l) => l.reduce((a, b) => a + b, 0);
    const mediana = (l) => { const s = [...l].sort((a, b) => a - b), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
    const pstdev = (l) => { const sr = suma(l) / l.length; return Math.sqrt(suma(l.map((x) => (x - sr) ** 2)) / l.length); };
    const fmtZnak = (x, d) => { const s = x.toFixed(d); return x >= 0 && !s.startsWith("-") ? "+" + s : s; };
    const chk = (k, n, s, v, o) => ({ k, n, s, v: v === undefined ? null : v, o: o === undefined ? null : o });

    function cagr(a, b, lata) {
        if (!jest(a) || !jest(b) || a <= 0 || b <= 0 || lata <= 0) return null;
        return Math.pow(b / a, 1 / lata) - 1;
    }
    function lataWzrostu(wart) {
        let w = 0, n = 0;
        for (let i = 1; i < wart.length; i++) if (jest(wart[i - 1]) && jest(wart[i])) { n++; if (wart[i] > wart[i - 1]) w++; }
        return [w, n];
    }
    function historia(hist) {
        const y = (((hist || {}).y) || []).filter((r) => r && jest(r[1])).slice(-8);
        return y.map((r) => ({ rok: r[0], przychody: r[1], zysk: kol(r, 2), ebit: kol(r, 5), skup: kol(r, 6), dywidenda: kol(r, 7), akcje: kol(r, 8),
            marza: jest(kol(r, 5)) && r[1] ? kol(r, 5) / r[1] : null }));
    }

    // ---------- sprawozdania (informacyjnie) ----------
    function dlugNa(hist, data, finLata) {
        const kw = ((hist.q) || []).filter((q) => q && q.length > 5 && jest(q[5])).map((q) => [Math.abs(dni(q[0], data)), q[5]]).filter((x) => x[0] <= 100);
        if (kw.length) { kw.sort((a, b) => a[0] - b[0] || a[1] - b[1]); return [kw[0][1], "dług finansowy"]; }
        const r = finLata.find((x) => x.rok === data);
        return r && jest(r.zobowiazania) ? [r.zobowiazania, "zobowiązania ogółem"] : [null, null];
    }
    function wyplatyZFcf(lata, hist) {
        const y = {}; (hist.y || []).forEach((r) => { if (r) y[r[0]] = r; });
        const okno = lata.slice(-LATA);
        const wyp = okno.map((r) => [kol(y[r.rok] || [], 6), kol(y[r.rok] || [], 7)]);
        if (okno.length < 3 || wyp.every(([s, d]) => !jest(s) && !jest(d))) return ["brak", null, null];
        const W = suma(wyp.map(([s, d]) => (s || 0) + (d || 0)));
        const fcf = okno.map((r) => r.fcf).filter(jest);
        if (W <= 0) return ["brak", [0, fcf.length ? suma(fcf) : null, null], "spółka nie wypłacała gotówki akcjonariuszom"];
        if (fcf.length < 3) return ["brak", [W, null, null], null];
        const F = suma(fcf);
        const start = lata.length > LATA ? lata[lata.length - LATA - 1].rok : okno[0].rok;
        const [d0, rodzaj] = dlugNa(hist, start, lata), [d1] = dlugNa(hist, ost(okno).rok, lata);
        const dD = jest(d0) && jest(d1) ? d1 - d0 : null, jaki = rodzaj || "dług";
        if (W <= F) return ["ok", [W, F, dD], F > 0 ? `wypłaty z 5 lat to ${(W / F * 100).toFixed(0)}% wolnej gotówki` : null];
        const luka = W - F;
        if (jest(dD) && dD >= 0.5 * luka) return ["nie", [W, F, dD], `wypłaty większe niż FCF, a ${jaki} wzrósł — część skupu i dywidend sfinansowana kredytem`];
        return ["czesc", [W, F, dD], "wypłaty większe niż FCF — różnica z gotówki w kasie" + (jest(dD) ? "" : " lub z długu (brak danych o długu)")];
    }
    const SEKTORY_FINANSOWE = ["Financial", "Financial Services"];
    const finansowa = (karta) => SEKTORY_FINANSOWE.includes(karta.sector);
    function buforKapitalu(lata) {
        const x = [...lata].reverse().find((r) => jest(r.kapital) && r.aktywa);
        if (!x) return ["brak", null, null];
        const v = x.kapital / x.aktywa;
        return [v >= BUFOR_KAPITALU[0] ? "ok" : v >= BUFOR_KAPITALU[1] ? "czesc" : "nie", v,
            `spółka finansowa — kapitał własny ÷ aktywa ${x.rok.slice(0, 4)}; ≥ 8 % ok, 5–8 % częściowo (nasze progi); `
            + "niski wskaźnik bywa strukturalny (środki klientów, aktywa rachunków wydzielonych w bilansie) — sprawdź w raporcie"];
    }
    function stabilnyZysk(os) {
        const z = os.map((r) => r.zysk).filter(jest);
        if (z.length < 3) return ["brak", null, null];
        const zm = [];
        for (let i = 1; i < z.length; i++) if (z[i - 1] > 0) zm.push(z[i] / z[i - 1] - 1);
        const najg = zm.length ? Math.min(...zm) : null, spadki = zm.filter((v) => v < -SPADEK_ZYSKU).length, strata = Math.min(...z) <= 0;
        const st = strata || spadki >= 2 ? "nie" : spadki === 1 ? "czesc" : "ok";
        return [st, najg, (strata ? "strata netto w oknie 5 lat" : `spadki zysku netto o ponad 25 % r/r: ${spadki} z ${zm.length}`)
            + " · spółka finansowa — zamiast płynności bieżącej (bilans bez podziału na obrotowy i trwały); nasz próg"];
    }
    // prawdopodobieństwo bankructwa wg O-score Ohlsona (lustro metoda.py: ohlson)
    function ohlson(x, poprz) {
        const ta = x.aktywa, tl = x.zobowiazania, ca = x.aobr, cl = x.zob_kr, ni = x.zysk, cfo = x.cfo, ni0 = poprz ? poprz.zysk : null;
        if ([ta, tl, ca, cl, ni, ni0, cfo].some((v) => !jest(v)) || ta <= 0 || tl <= 0 || ca <= 0) return null;
        const chin = Math.abs(ni) + Math.abs(ni0) ? (ni - ni0) / (Math.abs(ni) + Math.abs(ni0)) : 0.0;
        const o = -1.32 - 0.407 * Math.log(ta / 1000 / OHLSON_DEFLATOR) + 6.03 * tl / ta - 1.43 * (ca - cl) / ta + 0.0757 * cl / ca
            - 2.37 * ni / ta - 1.83 * cfo / tl + 0.285 * (ni < 0 && ni0 < 0 ? 1 : 0) - 1.72 * (tl > ta ? 1 : 0) - 0.521 * chin;
        return o > -700 ? 1 / (1 + Math.exp(-o)) : 0.0;
    }
    function sprawozdania(karta, rynek) {
        const m = karta.m || {}, hist = karta.hist || {}, fin = {};
        (hist.fin || []).forEach((r) => { if (r) fin[r[0]] = Object.fromEntries(FIN_POLA.map((k, i) => [k, nz(r[i + 1])])); });
        const lata = (hist.y || []).filter((r) => r && jest(r[1])).slice(-8).map((r) => {
            const f = fin[r[0]] || {}, ocf = nz(f.ocf), capex = nz(f.capex), zob = nz(f.zob), eq = nz(f.eq);
            return { rok: r[0], przychody: r[1], ebit: kol(r, 5), zysk: kol(r, 2), cfo: ocf, capex, fcf: jest(ocf) && jest(capex) ? ocf - capex : kol(r, 3),
                aktywa: nz(f.assets), kapital: eq, zobowiazania: zob, aobr: nz(f.aobr), zob_kr: nz(f.lc), naleznosci: nz(f.nal), gotowka: nz(f.cash),
                roce: jest(kol(r, 5)) && jest(f.assets) && jest(f.lc) && f.assets - f.lc > 0 ? kol(r, 5) / (f.assets - f.lc) : null,
                dlug_kapital: jest(zob) && eq && eq > 0 ? zob / eq : null, plynnosc: jest(f.aobr) && f.lc ? f.aobr / f.lc : null };
        });
        const os = lata.slice(-LATA);
        let rzis = null;
        if (lata.length && jest(ost(lata).ebit) && jest(ost(lata).zysk) && ost(lata).przychody) {
            const x = ost(lata);
            rzis = { rok: x.rok, przychody: x.przychody, koszty: x.przychody - x.ebit, ebit: x.ebit, finanse_podatek: x.ebit - x.zysk, zysk: x.zysk };
        }
        const pary = os.filter((r) => jest(r.cfo) && jest(r.zysk)).map((r) => [r.cfo, r.zysk]);
        const sCfo = suma(pary.map((p) => p[0])), sNi = suma(pary.map((p) => p[1]));
        let konw = pary.length >= 3 && sNi > 0 ? sCfo / sNi : null, zrodlo = "suma 5 lat";
        if (!jest(konw) && jest(m.ocf_net_income)) { konw = m.ocf_net_income; zrodlo = "mediana 5 lat"; }
        let st1 = !jest(konw) ? "brak" : konw >= GOTOWKA_ZYSK[0] ? "ok" : konw >= GOTOWKA_ZYSK[1] ? "czesc" : "nie";
        if (sNi <= 0 && pary.length >= 3) st1 = sCfo > 0 ? "ok" : "nie";

        const cfo = lata.slice(-(LATA + 1)).map((r) => r.cfo);
        const [cw, cn] = lataWzrostu(cfo);
        const ujemne = cfo.slice(-LATA).filter((v) => jest(v) && v <= 0).length;
        const st2 = cn < 3 ? "brak" : (ujemne || cw < cn - 2) ? "nie" : cw >= Math.min(REGULARNY, cn - 1) ? "ok" : "czesc";

        const fcf = os.map((r) => r.fcf).filter(jest);
        const [fw, fn] = lataWzrostu(fcf);
        let st3, op3;
        if (fcf.length < 3) [st3, op3] = ["brak", null];
        else if (ost(fcf) <= 0) [st3, op3] = ["czesc", "ujemny — nie musi oznaczać problemów, jeśli spółka inwestuje w rozwój; sprawdź, czy inwestycje mają realną szansę się zwrócić"];
        else if (ost(fcf) > fcf[0] && fw >= fn - 1) [st3, op3] = ["ok", "rośnie — działalność przynosi coraz więcej gotówki po inwestycjach"];
        else [st3, op3] = ["czesc", "dodatni, ale nie rośnie regularnie — sprawdź, skąd zmiany"];

        let dk = nz(([...lata].reverse().find((r) => jest(r.dlug_kapital)) || {}).dlug_kapital);
        const ujemnyKap = lata.length > 0 && jest(ost(lata).kapital) && ost(lata).kapital <= 0;
        let op4 = "zobowiązania ogółem (kredyty, obligacje, faktury) ÷ kapitał własny";
        if (!jest(dk) && !ujemnyKap && jest(m.de)) { dk = m.de; op4 = "dług finansowy ÷ kapitał własny (brak bilansu w danych rocznych)"; }
        let st4 = ujemnyKap ? "nie" : !jest(dk) ? "brak" : dk < DLUG_KAPITAL[0] ? "ok" : dk < DLUG_KAPITAL[1] ? "czesc" : "nie";

        let pl = nz(([...lata].reverse().find((r) => jest(r.plynnosc)) || {}).plynnosc);
        if (!jest(pl) && jest(m.cr)) pl = m.cr;
        let st5 = !jest(pl) ? "brak" : pl > PLYNNOSC_MIN ? "ok" : "nie";
        // spółki finansowe: bufor kapitałowy i stabilny zysk zamiast zadłużenia i płynności (metoda.py: _bufor_kapitalu, _stabilny_zysk)
        let n4 = "Zadłużenie: zobowiązania ÷ kapitał własny", n5 = "Płynność bieżąca: aktywa obrotowe ÷ zobowiązania krótkoterminowe", op5 = null;
        if (finansowa(karta)) {
            n4 = "Bufor kapitałowy: kapitał własny ÷ aktywa (zamiast zadłużenia)"; n5 = "Stabilny zysk netto w 5 latach (zamiast płynności)";
            [st4, dk, op4] = buforKapitalu(lata);
            [st5, pl, op5] = stabilnyZysk(os);
        }
        const [st6, w6, op6] = wyplatyZFcf(lata, hist);
        // 7. ROCE (metoda.py): m.roce z 12 miesięcy albo ostatni rok obrotowy; nasz próg 25%
        let roce = nz(m.roce), op7 = "zysk operacyjny z 12 miesięcy ÷ (aktywa − zobowiązania krótkoterminowe)";
        if (!jest(roce)) {
            const x = [...lata].reverse().find((r) => jest(r.ebit) && jest(r.aktywa) && jest(r.zob_kr));
            if (x && x.aktywa - x.zob_kr > 0) { roce = x.ebit / (x.aktywa - x.zob_kr); op7 = `EBIT roku ${x.rok.slice(0, 4)} ÷ (aktywa − zobowiązania krótkoterminowe)`; }
        }
        let st7 = !jest(roce) ? "brak" : roce >= ROCE_MIN ? "ok" : "nie";
        if (finansowa(karta)) { st7 = "nd"; op7 = "nie dotyczy spółek finansowych — kapitał zaangażowany banku i ubezpieczyciela to depozyty i rezerwy"; }
        // kolejne kontrole (nasze progi; brak danych = „brak”, spółki finansowe „nd” tam, gdzie wskaźnik nic nie mówi) — lustro metoda.py
        const wyzej = (v, p) => !jest(v) ? "brak" : v >= p[0] ? "ok" : v >= p[1] ? "czesc" : "nie";
        const nizej = (v, p) => !jest(v) ? "brak" : v <= p[0] ? "ok" : v <= p[1] ? "czesc" : "nie";
        const finNd = finansowa(karta), ndTxt = "nie dotyczy spółek finansowych";
        const zl = os.map((r) => r.zysk).filter(jest), fl = os.map((r) => r.fcf).filter(jest);
        const lataDodatnie = (w) => { if (w.length < 3) return ["brak", null]; const n = w.filter((v) => v > 0).length; return [n >= ZYSKOWNE_LATA[0] ? "ok" : n >= ZYSKOWNE_LATA[1] ? "czesc" : "nie", [n, w.length]]; };
        const [st8, v8] = lataDodatnie(zl);
        let [st9, v9] = lataDodatnie(fl);
        if (finNd) { st9 = "nd"; v9 = null; }
        const marza = (k) => { const w = os.filter((r) => jest(r[k]) && r.przychody).map((r) => [r[k], r.przychody]); return w.length >= 3 ? suma(w.map((x) => x[0])) / suma(w.map((x) => x[1])) : null; };
        const mn = marza("zysk"), mf = marza("fcf");
        const st10 = wyzej(mn, MARZA_NETTO_FCF);
        let st11 = wyzej(mf, MARZA_NETTO_FCF);
        if (finNd) st11 = "nd";
        let nalPp = null, op12 = null;
        const zNal = lata.map((r, i) => [i, r]).filter(([, r]) => r.naleznosci && r.naleznosci > 0 && r.przychody && r.przychody > 0);
        if (zNal.length >= 2) {
            const [i0, a] = zNal[zNal.length < 4 ? 0 : zNal.length - 4], [i1, b] = ost(zNal), n = i1 - i0;
            if (n >= 3) {
                nalPp = (b.naleznosci / a.naleznosci) ** (1 / n) - (b.przychody / a.przychody) ** (1 / n);
                op12 = `należności ${a.rok.slice(0, 4)}→${b.rok.slice(0, 4)} vs przychody, różnica tempa w pkt proc. rocznie`;
            }
        }
        let st12 = nizej(nalPp, NALEZNOSCI_PP);
        if (finNd) st12 = "nd";
        const ySbc = (hist.y || []).filter((r) => r && r[1]).map((r) => [kol(r, 4), r[1]]);
        const sbcO = (() => { for (let i = ySbc.length - 1; i >= 0; i--) if (jest(ySbc[i][0]) && ySbc[i][1]) return ySbc[i][0] / ySbc[i][1]; return null; })();
        const st13 = !jest(sbcO) ? "nd" : nizej(sbcO, SBC_PRZYCH);
        const pok = nz(m.interest_coverage);
        let st14 = wyzej(pok, POKRYCIE_ODSETEK);
        if (finNd) st14 = "nd";
        const qs = [...(hist.q || [])].filter((r) => r && r[0]).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
        let dn = null, ebitT = null, st15, v15 = null, op15 = null;
        if (qs.length && qs[qs.length - 1].length > 5 && jest(qs[qs.length - 1][4]) && jest(qs[qs.length - 1][5])) {
            const lq = qs[qs.length - 1];
            dn = lq[5] - lq[4];
            ebitT = lq.length > 6 ? ttm(qs, qs.length - 1, 6) : null;
            if (!jest(ebitT) && lata.length && jest(ost(lata).ebit)) ebitT = ost(lata).ebit;
        }
        if (!jest(dn)) st15 = "brak";
        else if (dn <= 0) { st15 = "ok"; v15 = 0.0; op15 = "gotówka netto — gotówka większa niż dług"; }
        else if (!jest(ebitT)) st15 = "brak";
        else if (ebitT <= 0) { st15 = "nie"; op15 = "dług netto przy braku zysku operacyjnego"; }
        else { v15 = dn / ebitT; st15 = nizej(v15, DLUG_NETTO_EBIT); }
        if (finNd) { st15 = "nd"; v15 = null; }
        const dkKr = nz(m.dlug_krotki);
        let st16 = !jest(dkKr) ? "nd" : nizej(dkKr, DLUG_KROTKI);
        if (finNd) st16 = "nd";
        const pj = nz(m.przejecia_3l);
        const st17 = !jest(pj) ? "nd" : nizej(pj, PRZEJECIA_PRZYCH);
        const po = lata.length >= 2 && !finNd && rynek === "USA" ? ohlson(lata[lata.length - 1], lata[lata.length - 2]) : null;
        const st18 = finNd || rynek !== "USA" ? "nd" : nizej(po, OHLSON);
        const lu = lata.length ? lata[lata.length - 1] : null;
        const op18 = lu && jest(lu.zobowiazania) && lu.aktywa && lu.zobowiazania > lu.aktywa
            ? "zobowiązania większe od aktywów (często po skupach akcji) — model ostro to karze, sprawdź, czy spółka generuje gotówkę"
            : "informacja, bez punktu; CFO zamiast „funduszy z działalności”";
        const kontrole = [
            chk("zysk_gotowka", "Zysk netto ma potwierdzenie w gotówce z działalności (CFO)", st1, konw, zrodlo),
            chk("cfo_rosnie", "Przepływy operacyjne (CFO) regularnie rosną", st2, [cw, cn], ujemne ? `ujemne CFO w ${ujemne} z ${os.length} lat` : null),
            chk("fcf", "Wolne przepływy pieniężne (FCF = CFO − CapEx)", st3, fcf.length ? ost(fcf) : null, op3),
            chk("dlug_kapital", n4, st4, dk, ujemnyKap ? "ujemny kapitał własny" : op4),
            chk("plynnosc", n5, st5, pl, op5),
            chk("wyplaty_fcf", "Skup akcji i dywidendy finansowane z wolnej gotówki (FCF), nie z długu", st6, w6, op6),
            chk("roce", "ROCE co najmniej 25% (zwrot z zaangażowanego kapitału)", st7, roce, op7),
            chk("zysk_lata", "Zysk netto dodatni w każdym z ostatnich 5 lat", st8, v8, null),
            chk("fcf_lata", "Wolne przepływy (FCF) dodatnie w każdym z ostatnich 5 lat", st9, v9, st9 === "nd" ? ndTxt : null),
            chk("marza_netto", "Marża netto (zysk ÷ przychody, 5 lat) co najmniej 10%", st10, mn, null),
            chk("marza_fcf", "Marża FCF (wolna gotówka ÷ przychody, 5 lat) co najmniej 10%", st11, mf, st11 === "nd" ? ndTxt : null),
            chk("naleznosci", "Należności nie rosną szybciej niż przychody", st12, nalPp, st12 === "nd" ? ndTxt : op12),
            chk("sbc", "Koszt programów akcyjnych (SBC) do 5% przychodów", st13, sbcO, st13 === "nd" ? "spółka nie raportuje kosztu programów akcyjnych" : null),
            chk("pokrycie_odsetek", "Zysk operacyjny pokrywa odsetki co najmniej 8×", st14, pok, st14 === "nd" ? ndTxt : (jest(pok) && pok >= 50 ? "brak odsetek do zapłaty" : null)),
            chk("dlug_netto_ebit", "Dług netto ÷ EBIT do 3 lat zysku operacyjnego", st15, v15, st15 === "nd" ? ndTxt : op15),
            chk("dlug_krotki", "Dług wymagalny w ciągu roku do 25% całego długu", st16, dkKr, finNd ? ndTxt : st16 === "nd" ? "brak długu" : null),
            chk("przejecia", "Przejęcia z 3 lat do 10% przychodów (wzrost organiczny)", st17, pj, st17 === "nd" ? "brak przejęć w danych" : null),
            chk("ohlson", "Prawdopodobieństwo bankructwa (Ohlson) poniżej 10%", st18, po,
                st18 === "nd" ? "tylko spółki USA spoza sektora finansowego (wskaźnik skalibrowany na ich danych)" : op18),
        ];
        return { lata, rzis, kontrole, uwagi: kontrole.filter((c) => c.s === "nie").length };
    }

    // ---------- ocena jakości USA v2 (= metoda.jakosc, ocen_jakosc, werdykt_usa): percentyle w uniwersum USA, 6 filarów, czerwone flagi ----------
    let PROGI_J = null;   // progi percentyli z data/jakosc_progi.json (liczy metoda.przelicz)
    const ustawProgiJakosci = (p) => { PROGI_J = p || null; };
    const wczytajProgiJakosci = () => typeof fetch === "undefined" ? Promise.resolve(PROGI_J)
        : fetch("data/jakosc_progi.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).then((p) => { if (p) PROGI_J = p; return PROGI_J; }).catch(() => PROGI_J);
    const odch = (w) => { const s = srednia(w); return Math.sqrt(suma(w.map((v) => (v - s) ** 2)) / w.length); };
    const srednia = (w) => suma(w) / w.length;
    const obetnij = (v, lo, hi) => v < lo ? lo : v > hi ? hi : v;

    function lataJakosci(karta) {
        const hist = karta.hist || {}, fin = {};
        (hist.fin || []).forEach((r) => { if (r) fin[r[0]] = Object.fromEntries(FIN_POLA.map((k, i) => [k, nz(r[i + 1])])); });
        const q = (hist.q || []).filter((r) => r && r[0] && r.length > 5 && jest(r[5])).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
        return (hist.y || []).filter((r) => r && jest(r[1])).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0).map((r) => {
            const f = fin[r[0]] || {};
            const d = { rok: r[0], rev: r[1], ni: kol(r, 2), sbc: kol(r, 4), ebit: kol(r, 5), akcje: kol(r, 8), przej: kol(r, 10), gm: kol(r, 11), rd: kol(r, 14), sga: kol(r, 15), da: kol(r, 16) };
            FIN_POLA.forEach((k) => { d[k] = nz(f[k]); });
            ["ni", "sbc", "ebit", "akcje", "przej", "gm", "rd", "sga", "da"].forEach((k) => { d[k] = nz(d[k]); });
            d.fcf = jest(d.ocf) && jest(d.capex) ? d.ocf - d.capex : nz(kol(r, 3));
            let best = null;
            q.forEach((x) => { const o = Math.abs(dni(x[0], r[0])); if (o <= 100 && (best === null || o < best[0])) best = [o, x]; });
            d.dlug = best ? best[1][5] : null;
            d.roic = null; d.ic = null;
            if (jest(d.ebit) && jest(d.assets) && jest(d.lc)) {
                const ic = d.assets - (d.cash || 0) - d.lc;
                d.ic = ic;
                d.roic = ic > 0 ? obetnij(d.ebit * (1 - PODATEK.USA) / ic, -1, 1) : d.ebit > 0 ? 1 : -1;
            }
            d.roe = jest(d.ni) && jest(d.eq) && d.eq > 0 ? d.ni / d.eq : null;
            d.roa = jest(d.ni) && d.assets ? d.ni / d.assets : null;
            return d;
        });
    }
    function cagrNaAkcje(a, b, klucz, lata) {
        if (!jest(a[klucz]) || !jest(b[klucz])) return null;
        if (a.akcje && b.akcje && a.akcje > 0 && b.akcje > 0) return cagr(a[klucz] / a.akcje, b[klucz] / b.akcje, lata);
        return cagr(a[klucz], b[klucz], lata);
    }
    function beneish(p, x) {
        if (["rev", "nal", "assets", "aobr", "ppe", "zob"].some((k) => !jest(p[k]) || !jest(x[k])) || !jest(x.ni) || !jest(x.ocf)) return null;
        if (p.rev <= 0 || x.rev <= 0 || p.nal <= 0 || p.assets <= 0 || x.assets <= 0) return null;
        const dsri = (x.nal / x.rev) / (p.nal / p.rev);
        const gmi = p.gm && x.gm && p.gm > 0 && x.gm > 0 ? p.gm / x.gm : 1;
        const q0 = 1 - (p.aobr + p.ppe) / p.assets, q1 = 1 - (x.aobr + x.ppe) / x.assets;
        const aqi = q0 > 0 ? q1 / q0 : 1, sgi = x.rev / p.rev;
        let depi = 1;
        if (p.da && x.da && p.da > 0 && x.da > 0 && p.ppe + p.da > 0 && x.ppe + x.da > 0) depi = (p.da / (p.da + p.ppe)) / (x.da / (x.da + x.ppe));
        const sgai = p.sga && x.sga && p.sga > 0 && x.sga > 0 ? (x.sga / x.rev) / (p.sga / p.rev) : 1;
        const lvgi = p.zob > 0 ? (x.zob / x.assets) / (p.zob / p.assets) : 1;
        const tata = (x.ni - x.ocf) / x.assets;
        return obetnij(-4.84 + 0.920 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi, -10, 10);
    }
    function percentyl(v, b) {
        const lo = b.filter((z) => z < v).length, hi = b.filter((z) => z <= v).length;
        if (hi > lo) return 5 * (lo + hi - 1) / 2;
        if (lo === 0) return 0;
        if (lo === b.length) return 100;
        return 5 * (lo - 1) + 5 * (v - b[lo - 1]) / (b[lo] - b[lo - 1]);
    }
    function jakosc(karta, spr, revC, ebitC, rynek, progi, beta_ = null) {
        if (rynek !== "USA") return null;
        const m = karta.m || {}, grupa = finansowa(karta) ? "fin" : "zw", L = lataJakosci(karta);
        const c = Object.fromEntries(((spr || {}).kontrole || []).map((x) => [x.k, x]));
        const v = {}, n = L.length, x = n ? L[n - 1] : null, a = n >= 6 ? L[n - 6] : null, L5 = L.slice(-5), L10 = L.slice(-10);
        const sr = (w, k) => w.length >= k ? srednia(w) : null, od = (w) => w.length >= 5 ? odch(w) : null;
        v.wzrost5 = nz(revC);
        v.beta = jest(beta_) ? beta_ : null;
        if (n >= 8) { const i0 = n >= 11 ? n - 11 : 0; v.wzrost10 = cagrNaAkcje(L[i0], x, "rev", n - 1 - i0); } else v.wzrost10 = null;
        const rv = L.slice(-11).map((r) => r.rev), pary = rv.slice(1).map((b, i) => [rv[i], b]);
        v.regularnosc = pary.length >= 5 ? pary.filter(([p, q]) => q > p).length / pary.length : null;
        const akc = a && a.akcje && x.akcje && a.akcje > 0 ? Math.pow(x.akcje / a.akcje, 1 / LATA) - 1 : null;
        v.akcje = akc;
        v.zm_roa = od(L10.filter((r) => jest(r.roa)).map((r) => r.roa));
        const flagi = [];
        if (jest(akc) && akc > FLAGA_EMISJA) flagi.push("emisja");
        if (grupa === "fin") {
            v.roe = sr(L.slice(-3).filter((r) => jest(r.roe)).map((r) => r.roe), 2);
            v.roa = sr(L.slice(-3).filter((r) => jest(r.roa)).map((r) => r.roa), 2);
            const roe10 = L10.filter((r) => jest(r.roe)).map((r) => r.roe);
            v.lata_roe = roe10.length >= 5 ? roe10.filter((z) => z > JAKOSC_ROE_FIN).length / roe10.length : null;
            v.stab_roe = od(roe10);
            v.eps_ps = a ? cagrNaAkcje(a, x, "ni", LATA) : null;
            v.bufor = x && jest(x.eq) && x.assets ? x.eq / x.assets : null;
            const z = L10.filter((r) => jest(r.ni)).map((r) => r.ni), pz = z.slice(1).map((b, i) => [z[i], b]);
            v.spadki = pz.length >= 4 ? pz.filter(([p, q]) => q <= 0 || (p > 0 && q < p * (1 - SPADEK_ZYSKU))).length / pz.length : null;
            if (x && jest(x.ni) && x.ni <= 0) flagi.push("strata");
            if (jest(v.bufor) && v.bufor < BUFOR_KAPITALU[1]) flagi.push("bufor");
        } else {
            v.gpa = x && jest(x.gm) && x.assets && x.assets > 0 ? x.rev * x.gm / x.assets : null;
            v.cfoa = sr(L.slice(-3).filter((r) => jest(r.ocf) && r.assets && r.assets > 0).map((r) => r.ocf / r.assets), 2);
            v.roic = sr(L.slice(-3).filter((r) => jest(r.roic)).map((r) => r.roic), 2);
            let w = L5.filter((r) => jest(r.ebit) && r.rev > 0);
            v.marza_op = w.length >= 3 ? suma(w.map((r) => r.ebit)) / suma(w.map((r) => r.rev)) : null;
            w = L5.filter((r) => jest(r.fcf) && r.rev > 0);
            v.marza_fcf = w.length >= 3 ? suma(w.map((r) => r.fcf)) / suma(w.map((r) => r.rev)) : null;
            // marża brutto (5 lat, ważona przychodami) — siła cenowa (= metoda.py)
            w = L5.filter((r) => jest(r.gm) && r.rev > 0);
            v.marza_brutto = w.length >= 3 ? suma(w.map((r) => r.gm * r.rev)) / suma(w.map((r) => r.rev)) : null;
            const r10 = L10.filter((r) => jest(r.roic)).map((r) => r.roic);
            v.lata_roic = r10.length >= 5 ? r10.filter((z) => z > JAKOSC_KOSZT_KAPITALU).length / r10.length : null;
            v.stab_gm = od(L10.filter((r) => jest(r.gm)).map((r) => r.gm));
            v.stab_mop = od(L10.filter((r) => jest(r.ebit) && r.rev > 0).map((r) => r.ebit / r.rev));
            v.roic_przyr = null;
            if (a && jest(a.ic) && jest(x.ic)) {
                const dn = (x.ebit - a.ebit) * (1 - PODATEK.USA), di = x.ic - a.ic;
                v.roic_przyr = di > 0 ? obetnij(dn / di, -1, 1) : dn > 0 ? 1 : -1;
            }
            v.ebit_ps = nz(ebitC);
            v.fcf_ps = a ? cagrNaAkcje(a, x, "fcf", LATA) : null;
            w = L5.filter((r) => jest(r.przej) && r.rev > 0);
            v.przejecia = w.length >= 3 ? suma(w.map((r) => r.przej)) / suma(w.map((r) => r.rev)) : null;
            w = L5.filter((r) => jest(r.ebit) && jest(r.capex) && jest(r.da));
            v.reinwestycja = null;
            if (w.length >= 3 && jest(v.roic)) {
                const nop = suma(w.map((r) => r.ebit)) * (1 - PODATEK.USA);
                if (nop > 0) v.reinwestycja = obetnij((suma(w.map((r) => r.capex)) - suma(w.map((r) => r.da)) + suma(w.map((r) => r.przej || 0))) / nop, 0, 1) * v.roic;
            }
            v.rd = x && jest(x.rd) && x.rev > 0 ? x.rd / x.rev : null;
            const a3 = n >= 4 ? L[n - 4] : null;
            v.odroczone = a3 ? cagr(a3.odr, x.odr, 3) : null;
            v.accruals = sr(L.slice(-3).filter((r) => jest(r.ni) && jest(r.ocf) && r.assets && r.assets > 0).map((r) => (r.ni - r.ocf) / r.assets), 2);
            w = L5.filter((r) => jest(r.ocf) && jest(r.ni));
            const sn = suma(w.map((r) => r.ni));
            v.cfo_ni = w.length >= 3 && sn > 0 ? obetnij(suma(w.map((r) => r.ocf)) / sn, -1, 3) : null;
            v.beneish = n >= 2 ? beneish(L[n - 2], x) : null;
            v.sbc = x && jest(x.sbc) && x.rev > 0 ? x.sbc / x.rev : null;
            v.naleznosci = nz((c.naleznosci || {}).v);
            v.zapasy = null;
            if (a3 && a3.zapasy && x.zapasy && a3.zapasy > 0 && x.zapasy > 0 && a3.rev > 0 && x.rev > 0) v.zapasy = Math.pow(x.zapasy / a3.zapasy, 1 / 3) - Math.pow(x.rev / a3.rev, 1 / 3);
            v.dlug_ebitda = null;
            const q = ((karta.hist || {}).q || []).filter((r) => r && r[0]).sort((p1, p2) => p1[0] < p2[0] ? -1 : p1[0] > p2[0] ? 1 : 0), ql = q.length ? q[q.length - 1] : null;
            if (ql && ql.length > 5 && jest(ql[4]) && jest(ql[5])) {
                const dn = ql[5] - ql[4];
                let et = ql.length > 6 ? ttm(q, q.length - 1, 6) : null;
                if (!jest(et) && x && jest(x.ebit)) et = x.ebit;
                if (jest(et)) {
                    const ebitda = et + ((x && x.da) || 0);
                    v.dlug_ebitda = dn <= 0 ? (ebitda > 0 ? Math.max(dn / ebitda, -5) : 0) : (ebitda > 0 ? Math.min(dn / ebitda, 10) : 10);
                }
            }
            v.pokrycie = nz(m.interest_coverage);
            v.dlug_aktywa = nz(m.debt_assets);
            v.ohlson = nz((c.ohlson || {}).v);
            v.altman = null;
            if (x && x.assets && x.assets > 0 && x.zob && x.zob > 0 && jest(x.aobr) && jest(x.lc) && jest(x.re) && jest(x.ebit) && m.mcap) {
                const ta = x.assets;
                v.altman = obetnij(1.2 * (x.aobr - x.lc) / ta + 1.4 * x.re / ta + 3.3 * x.ebit / ta + 0.6 * m.mcap / x.zob + x.rev / ta, -10, 20);
            }
            v.wnip = x && (jest(x.goodwill) || jest(x.wnip)) && x.assets ? ((x.goodwill || 0) + (x.wnip || 0)) / x.assets : null;
            const wf = (c.wyplaty_fcf || {}).s;
            v.wyplaty = wf in STATUS_PKT ? wf : null;
            w = L5.filter((r) => jest(r.capex) && jest(r.da));
            const sd = suma(w.map((r) => r.da));
            v.capex_da = w.length >= 3 && sd > 0 ? suma(w.map((r) => r.capex)) / sd : null;
            const f5 = L5.filter((r) => jest(r.fcf)).map((r) => r.fcf);
            if (f5.length >= 3 && f5.filter((z) => z < 0).length >= 3) flagi.push("fcf_ujemny");
            if (x && jest(x.ebit) && x.ebit <= 0) flagi.push("strata_op");
            if (jest(v.ohlson) && v.ohlson >= FLAGA_OHLSON && (!jest(v.marza_fcf) || v.marza_fcf < MARZA_NETTO_FCF[1])) flagi.push("ohlson");
            // M-score nagradza wzrost sprzedaży — flaga tylko, gdy zysk nie ma pokrycia w gotówce (jak metoda.py)
            const papierowy = (jest(v.cfo_ni) && v.cfo_ni < FLAGA_BENEISH_CFO) || (jest(v.accruals) && v.accruals >= FLAGA_BENEISH_AKR);
            if (jest(v.beneish) && v.beneish > FLAGA_BENEISH && papierowy) flagi.push("beneish");
            if (jest(v.dlug_ebitda) && v.dlug_ebitda > FLAGA_DLUG) flagi.push("dlug");
        }
        const wsk = JAKOSC_WSK[grupa].map(([k, f]) => ({ k, f, v: jest(v[k]) ? v[k] : null, p: null }));
        return ocenJakosc({ grupa, wsk, flagi }, progi === undefined ? PROGI_J : progi);
    }
    function ocenJakosc(jk, progi) {
        const g = jk.grupa, pr = (progi || {})[g] || {}, kier = Object.fromEntries(JAKOSC_WSK[g].map(([k, , d]) => [k, d]));
        const wsk = jk.wsk.map((w) => {
            const d = kier[w.k];
            let p = null;
            if (jest(w.v)) {
                if (d === "s") p = jest(STATUS_PKT[w.v]) ? STATUS_PKT[w.v] : null;
                else if ((d === 1 || d === -1) && pr[w.k]) { p = percentyl(w.v, pr[w.k]); if (d === -1) p = 100 - p; }
            }
            return { k: w.k, f: w.f, v: w.v, p };
        });
        const filary = {};
        JAKOSC_FILARY.forEach((f) => {
            const n = JAKOSC_WSK[g].filter(([, f2, d]) => f2 === f && d !== 0).length, pk = wsk.filter((w) => w.f === f && jest(w.p)).map((w) => w.p);
            filary[f] = n && pk.length >= Math.min(2, n) ? srednia(pk) : null;
        });
        const fs = Object.values(filary).filter(jest), komp = fs.length >= JAKOSC_MIN_FILAROW[g] ? srednia(fs) : null;
        const wynik = jest(komp) && pr._kompozyt ? percentyl(komp, pr._kompozyt) : null;
        return { grupa: g, wsk, filary, kompozyt: komp, wynik, flagi: jk.flagi, war: warunkiJakosci(g, wsk) };
    }
    /** = metoda.warunki_jakosci: roic (ROIC 3 l ≥ 8 %, finanse ROE ≥ 10 %), stale (tak w ≥ 80 % lat), wzrost (przychody i zysk na akcję 5 l > 0); brak danych nie blokuje. */
    function warunkiJakosci(g, wsk) {
        const v = Object.fromEntries(wsk.map((w) => [w.k, w.v])), fin = g === "fin";
        const zw = v[fin ? "roe" : "roic"], lata = v[fin ? "lata_roe" : "lata_roic"], tempo = [v.wzrost5, v[fin ? "eps_ps" : "ebit_ps"]].filter(jest);
        return { roic: !jest(zw) ? "brak" : zw >= (fin ? JAKOSC_ROE_FIN : JAKOSC_KOSZT_KAPITALU) ? "ok" : "nie",
            stale: !jest(lata) ? "brak" : lata >= JAKOSC_STALE ? "ok" : "nie",
            wzrost: !tempo.length ? "brak" : Math.min(...tempo) > 0 ? "ok" : "nie" };
    }
    // wycena USA: oczekiwany zwrot (= metoda.oczekiwany_zwrot) — Bogle, Grinold i Kroner: stopa FCF + wzrost + zmiana mnożnika
    const ZWROT_MIN = 0.10, ZWROT_WZROST_MAX = 0.30, ZWROT_WZROST_DLUGI = 0.04, ZWROT_MNOZNIK_MAX = 0.05, ZWROT_HORYZONT = 10, ZWROT_OPOZNIENIE = 60, ZWROT_MIN_TYG = 52, ZWROT_SPRZEDAZ = 0.04;
    // beta tygodniowa do S&P 500 (= metoda.beta) — Frazzini i Pedersen 2014, QMJ, „Buffett's Alpha”
    const BETA_MIN_TYG = 104;
    function beta(ceny, indeks) {
        if (!ceny || !indeks) return null;
        const ix = new Map((indeks.d || []).map((d, i) => [d, (indeks.c || [])[i]]));
        const para = (ceny.d || []).map((d, i) => [(ceny.c || [])[i], ix.get(d)]).filter(([c, m]) => c && c > 0 && m && m > 0);
        const rs = para.slice(1).map((b, i) => b[0] / para[i][0] - 1), rm = para.slice(1).map((b, i) => b[1] / para[i][1] - 1);
        if (rs.length < BETA_MIN_TYG) return null;
        const ms = srednia(rs), mm = srednia(rm), v = suma(rm.map((y) => (y - mm) ** 2));
        return v > 0 ? suma(rs.map((x, i) => (x - ms) * (rm[i] - mm))) / v : null;
    }
    function oczekiwanyZwrot(karta, revC) {
        const m = karta.m || {}, mc = m.mcap, cena = m.price;
        const baza = finansowa(karta) ? "ni" : "fcf";   // = metoda.py: spółki finansowe wyceniamy z zysku netto (FCF mieszają kredyty, depozyty i rezerwy)
        if (!mc || mc <= 0 || !cena || cena <= 0) return null;   // = metoda.py: wzrost 5 l (revC) nie jest wymagany
        let L = lataJakosci(karta).filter((r) => jest(r[baza]) && r.akcje && r.akcje > 0);
        const staleAkcje = L.length < 2;   // = metoda.py: brak liczby akcji w raportach → dzisiejsza (kapitalizacja ÷ kurs) dla wszystkich lat
        if (staleAkcje) L = lataJakosci(karta).filter((r) => jest(r[baza])).map((r) => Object.assign({}, r, { akcje: mc / cena }));
        if (L.length < 2 || L[L.length - 1].rok !== ost(lataJakosci(karta)).rok) return null;   // = metoda.py: brak FCF za ostatni rok
        let sk = staleAkcje ? 1 : mc / cena / L[L.length - 1].akcje;
        if (sk > 0.8 && sk < 1.25) sk = 1;
        const fps = L.map((r) => [r.rok, r[baza] / (r.akcje * sk)]);
        const sr3 = (i) => srednia(fps.slice(Math.max(0, i - 2), i + 1).map((x) => x[1]));
        const teraz = sr3(fps.length - 1);
        if (teraz <= 0) return null;
        const pf = cena / teraz, ce = karta.ceny || {}, d = ce.d || [], c = ce.c || [], hist = [];
        d.forEach((dz, n) => {
            let i = null;
            fps.forEach(([rok], j) => { if (dni(dz, rok) >= ZWROT_OPOZNIENIE) i = j; });
            if (i !== null && c[n] && c[n] > 0 && sr3(i) > 0) hist.push(c[n] / sr3(i));
        });
        const med = hist.length >= ZWROT_MIN_TYG ? mediana(hist) : null;
        const rv = lataJakosci(karta).map((r) => r.rev).slice(-(LATA + 1));
        if (rv.length < 4 || rv[0] <= 0 || rv[rv.length - 1] <= 0) return null;
        // = metoda.py: niższy z CAGR 5 l i 3 l (dołek pandemii w bazie 5 l zawyżał wzrost)
        const g5 = obetnij(Math.min(Math.pow(rv[rv.length - 1] / rv[0], 1 / (rv.length - 1)), Math.pow(rv[rv.length - 1] / rv[rv.length - 4], 1 / 3)) - 1, 0, ZWROT_WZROST_MAX), g = (g5 + ZWROT_WZROST_DLUGI) / 2;
        const zm = med ? obetnij(Math.pow(med / pf, 1 / ZWROT_HORYZONT) - 1, -ZWROT_MNOZNIK_MAX, ZWROT_MNOZNIK_MAX) : 0;
        return { fy: 1 / pf, pf, g5, g, med, tyg: hist.length, zm, er: 1 / pf + g + zm, baza, stale_akcje: staleAkcje };
    }
    /** = metoda.typ_usa: etykieta „wzrostowa” (przychody na akcję ≥ progu) albo „stabilna”. */
    function typUsa(sk) { return sk[0] === "ok" ? "wzrostowa" : "stabilna"; }
    /** Werdykt USA (= metoda.werdykt_usa): Jakość ≥ progu (80) + warunki jk.war (roic, stale, wzrost) + kapitalizacja; bez kursu i wypłat.
     *  Czerwone flagi nie odcinają: potwierdzona przez AI wyklucza z krótkiej listy. `war` = jk.war (obiekt) albo lista statusów z wiersza (jw). */
    function werdyktUsa(sk, jp, war, prog = JAKOSC_SPELNIA) {
        if (!jest(jp) || sk[2] !== "ok") return "odrzuc";
        const ws = Array.isArray(war) ? war : Object.values(war || {});
        if (jp >= prog && !ws.includes("nie")) return "spelnia";
        return jp >= JAKOSC_OBSERWUJ ? "obserwuj" : "odrzuc";
    }

    // ---------- skaner ----------
    function naAkcje(lata, klucz) {
        if (lata.length < LATA + 1) return [null, null];
        const a = lata[lata.length - 1 - LATA], b = ost(lata);
        if (!jest(a[klucz]) || !jest(b[klucz])) return [null, null];
        if (a.akcje && b.akcje) return [cagr(a[klucz] / a.akcje, b[klucz] / b.akcje, LATA), true];
        return [cagr(a[klucz], b[klucz], LATA), false];
    }
    function ttm(q, i, k) {
        if (i < 3) return null;
        const w = q.slice(i - 3, i + 1).map((r) => r.length > k ? r[k] : null);
        if (w.some((v) => !jest(v))) return null;
        const d = dni(q[i][0], q[i - 3][0]);
        return d >= 240 && d <= 300 ? suma(w) : null;
    }
    function naAkcjeTtm(hist, lata, k) {
        const q = ((hist || {}).q || []).filter((r) => r && r[0]).slice().sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
        if (q.length < 24) return null;
        let i = q.length - 1;
        while (i >= 23 && !jest(ttm(q, i, k)) && i > q.length - 3) i--;
        const teraz = ttm(q, i, k);
        if (!jest(teraz)) return null;
        const d1 = q[i][0], celMs = Date.parse(d1.slice(0, 10) + "T00:00:00Z") - Math.round(LATA * 365.25) * 864e5;
        const cel = new Date(celMs).toISOString().slice(0, 10);
        let j = 0;
        for (let x = 1; x < i; x++) if (Math.abs(dni(q[x][0], cel)) < Math.abs(dni(q[j][0], cel))) j = x;
        if (Math.abs(dni(q[j][0], cel)) > 45) return null;
        const przed = ttm(q, j, k);
        if (!jest(przed)) return null;
        const ltm = (hist || {}).ltm || [];
        const a1 = ltm.length > 5 && ltm[5] && ltm[0] && Math.abs(dni(ltm[0], d1)) <= 100 ? ltm[5] : (lata.length ? nz(ost(lata).akcje) : null);
        let a0 = null;
        if (lata.length) {
            const kand = lata.filter((r) => r.akcje).map((r) => [Math.abs(dni(r.rok, q[j][0])), r.akcje]).filter((x) => x[0] <= 200);
            if (kand.length) { kand.sort((a, b) => a[0] - b[0] || a[1] - b[1]); a0 = kand[0][1]; }
        }
        if (a0 && a1) return [cagr(przed / a0, teraz / a1, LATA), true, q[i][0]];
        return [cagr(przed, teraz, LATA), false, q[i][0]];
    }
    // = metoda._od_zysku: strata w oknie 5 lat, teraz zysk → CAGR od pierwszego roku z zyskiem po ostatniej stracie (≥ 2 lata)
    function odZysku(lata, klucz) {
        const okno = lata.slice(-(LATA + 1));
        if (okno.length < 3 || okno.some((r) => !jest(r[klucz]))) return null;
        if (ost(okno)[klucz] <= 0 || okno.every((r) => r[klucz] > 0)) return null;
        let i = 0; okno.forEach((r, j) => { if (r[klucz] <= 0) i = j + 1; });
        const n = okno.length - 1 - i;
        if (n < 2) return null;
        const a = okno[i], b = ost(okno);
        if (a.akcje && b.akcje) return [cagr(a[klucz] / a.akcje, b[klucz] / b.akcje, n), true, n];
        return [cagr(a[klucz], b[klucz], n), false, n];
    }
    function powodBraku(lata, klucz) {
        if (lata.length < LATA + 1) return `brak danych: ${lata.length} lat obrotowych w danych, potrzeba 6 (krótka historia) — możesz uzupełnić z AI`;
        const okno = lata.slice(-(LATA + 1)), braki = okno.filter((r) => !jest(r[klucz])).map((r) => r.rok.slice(0, 4));
        if (braki.length) return `brak danych: brak ${klucz === "przychody" ? "przychodów" : "EBIT"} za ${braki.join(", ")} — możesz uzupełnić z AI`;
        if (ost(okno)[klucz] <= 0) return "strata teraz — wzrostu nie da się policzyć";
        return "strata w ostatnich 2 latach — za krótko, żeby liczyć wzrost od pierwszego zysku";
    }
    function skanerCagr(hist, lata, klucz) {
        const t = naAkcjeTtm(hist, lata, klucz === "przychody" ? 1 : 6);
        if (t && jest(t[0])) return [t[0], t[1], "ttm"];
        const [c, ps] = naAkcje(lata, klucz);
        if (jest(c)) return [c, ps, "lata"];
        const z = odZysku(lata, klucz);
        if (z && jest(z[0])) return [z[0], z[1], "od_zysku:" + z[2]];
        if (t) return [t[0], t[1], "ttm"];
        return [c, ps, "lata"];
    }
    function zBiezacymRokiem(lata, hist) {
        const ltm = (hist || {}).ltm;
        if (!lata.length || !ltm || ltm.length < 5 || !ltm[0] || !ost(lata).rok) return lata;
        const d = dni(ltm[0], ost(lata).rok);
        if (!Number.isFinite(d)) return lata;
        if (d < 270 || !((ltm[4] || 0) > 0 || (ltm[3] || 0) > 0)) return lata;
        const akcje = ltm.length > 5 ? ltm[5] : null;
        return lata.concat([{ rok: ltm[0], skup: ltm[3] || 0, dywidenda: ltm[4] || 0, akcje: akcje || nz(ost(lata).akcje) }]);
    }
    function lataWyplat(lata, rynek) {
        let n = 0, odrz = 0;
        const teraz = lata.length ? nz(ost(lata).akcje) : null;
        for (let i = lata.length - 1; i >= 0; i--) {
            const r = lata[i], d = nz(r.dywidenda), s = nz(r.skup);
            if (!jest(d) && (rynek !== "USA" || !jest(s))) break;
            let skup = false;
            if (rynek === "USA" && (s || 0) > 0) {
                const przed = i > 0 ? nz(lata[i - 1].akcje) : null;
                skup = !(teraz && przed) || teraz <= przed * (1 + SKUP_TOLERANCJA);
                odrz += (!skup && !((d || 0) > 0)) ? 1 : 0;
            }
            if (!((d || 0) > 0 || skup)) break;
            n++;
        }
        return [n, odrz];
    }

    // ---------- kurs (s. 222–223) ----------
    function zmiennosc(c, okno = ZM_OKNO) {
        const zw = []; for (let i = 1; i < c.length; i++) zw.push(c[i - 1] ? c[i] / c[i - 1] - 1 : 0);
        const out = c.map(() => null);
        for (let i = okno; i < c.length; i++) out[i] = pstdev(zw.slice(i - okno, i)) * Math.sqrt(52);
        return out;
    }
    const seria = (ceny) => (((ceny || {}).c) || []).filter((x) => x);
    function stanRynku(c) {
        if (c.length < 60) return null;
        const dd = c.map((x, i) => x / Math.max(...c.slice(Math.max(0, i - 51), i + 1)) - 1);
        let tyg = 0;
        while (tyg < dd.length && dd[dd.length - 1 - tyg] <= KOREKTA) tyg++;
        const teraz = ost(dd);
        const stan = teraz <= BESSA && tyg > SPADEK_TYG ? "bessa" : teraz <= KOREKTA ? "korekta" : "spokoj";
        const zm = zmiennosc(c).filter(jest);
        return { od_szczytu: teraz, tyg_pod: tyg, stan, zm: zm.length ? ost(zm) : null, zm_med: zm.length ? mediana(zm) : null };
    }
    function kurs(ceny, indeks, nazwa) {
        const c = seria(ceny);
        if (c.length < 60) return null;
        const zm = (k) => c.length > k && c[c.length - 1 - k] > 0 ? ost(c) / c[c.length - 1 - k] - 1 : null;
        const zs = zmiennosc(c).filter(jest);
        const i = indeks ? stanRynku(seria(indeks)) : null;
        return { r6: zm(26), r1: zm(52), r3: zm(156), r5: c.length >= 250 ? ost(c) / c[0] - 1 : null, od_szczytu: ost(c) / Math.max(...c.slice(-52)) - 1,
            spada: c.length > SPADEK_TYG && ost(c) < c[c.length - 1 - SPADEK_TYG], zm: zs.length ? ost(zs) : null, zm_med: zs.length ? mediana(zs) : null,
            indeks: i ? nazwa : null, rynek: i };
    }
    const GORSZY = { ok: 0, czesc: 1, nie: 2, brak: 1 };
    const indeksSpolki = (karta, rynek) => rynek === "USA" ? "S&P 500" : ["WIG20", "mWIG40", "sWIG80"].includes(karta.ind) ? karta.ind : null;
    function opisTrendu(k) {
        if (!k) return null;
        const rn = k.rynek;
        if (!rn) return "brak notowań indeksu";
        const st = { spokoj: "rynek spokojny", korekta: "rynek w korekcie", bessa: "bessa" }[rn.stan];
        return `${k.indeks}: ${fmtZnak(rn.od_szczytu * 100, 1)}% od szczytu 52 tyg. (${st})`;
    }
    function trendKursu(k) {
        if (!k || !jest(k.r3)) return ["brak", {}];
        const dl = k.r3 < 0 || (jest(k.r5) && k.r5 < 0) ? "nie" : "ok";
        const rn = k.rynek || {};
        let sp = "ok";
        const prog = k.zm_med ? -SPADEK_SIGMA * k.zm_med : null;
        if (jest(prog) && k.spada && k.od_szczytu < prog) {
            if (!k.rynek) sp = "czesc";
            else if (rn.stan === "spokoj") sp = "nie";
            else {
                const wzgS = k.od_szczytu / k.zm_med, wzgI = rn.zm_med ? rn.od_szczytu / rn.zm_med : null;
                sp = jest(wzgI) && wzgS >= wzgI ? "ok" : "czesc";
            }
        }
        let zmn = "ok";
        if (k.zm && k.zm_med && k.zm > ZM_ODSTAJE * k.zm_med) zmn = rn.zm && rn.zm_med && rn.zm > ZM_ODSTAJE * rn.zm_med ? "ok" : "czesc";
        const czesci = { dlugi: dl, spadek: sp, zmiennosc: zmn, prog_spadku: prog };
        return [[dl, sp, zmn].reduce((a, x) => GORSZY[x] > GORSZY[a] ? x : a), czesci];
    }

    // ---------- kwartały, prognoza ----------
    function kwartaly(hist, n = 8) {
        const q = ((hist || {}).q || []).filter((r) => r && r[0]);
        const idx = new Map(); q.forEach((r) => idx.set(r[0], r));
        return q.slice(-n).map((r) => {
            const [y, m] = r[0].split("-").map(Number);
            let prev = null;
            idx.forEach((v, k) => { const [ky, km] = k.split("-").map(Number); if (ky === y - 1 && Math.abs(km - m) <= 1) prev = v; });
            const dyn = (i) => {
                const a = prev && prev.length > i ? prev[i] : null, b = r.length > i ? r[i] : null;
                if (!jest(a) || !jest(b)) return null;
                return a > 0 ? b / a - 1 : (b > a ? 1.0 : -1.0);
            };
            return { kw: r[0], przychody: r[1], zysk: r[2], ebit: r.length > 6 ? r[6] : null, przychody_rr: dyn(1), zysk_rr: dyn(2), ebit_rr: dyn(6) };
        });
    }
    const PROGNOZA_RAPORTU = "prognoza zysku z raportu AI (konsensus skorygowany o zapowiedzi zarządu)";
    function domyslnaPrognoza(m, lata, rynek) {
        let zysk = null, zrodlo = null;
        // bez C/Z z Yahoo (metoda.py: domyslna_prognoza): zysk z 4 kwartałów; zysk_prog = prognoza z raportu AI (karta spoza listy)
        if (m.zysk_prog > 0) [zysk, zrodlo] = [m.zysk_prog, PROGNOZA_RAPORTU];
        else if (m.ni_ttm) [zysk, zrodlo] = [m.ni_ttm, "zysk netto z ostatnich 4 kwartałów (brak prognoz — wpisz prognozę z rekomendacji)"];
        else if (lata.length && ost(lata).zysk) [zysk, zrodlo] = [ost(lata).zysk, "zysk netto z ostatniego roku obrotowego"];
        const ebit = jest(m.op_ttm) ? m.op_ttm : (lata.length ? ost(lata).ebit : null);
        if (jest(zysk) && ebit && ebit > 0 && zysk > ebit && zrodlo !== PROGNOZA_RAPORTU)
            [zysk, zrodlo] = [ebit * (1 - PODATEK[rynek]), "zysk operacyjny po podatku (zysk netto zawiera jednorazowe pozycje)"];
        let wz = null, wzZr = null;
        // wzrost z historii także dla USA (bez prognozy 5-letniej z Finviz; metoda.py: domyslna_prognoza)
        const kand = [naAkcje(lata, "przychody")[0], naAkcje(lata, "ebit")[0]].filter(jest);
        if (kand.length) [wz, wzZr] = [Math.min(...kand), "niższy z historycznych wzrostów przychodów i EBIT (5 lat) — wpisz prognozę lub użyj promptu AI"];
        if (jest(wz)) wz = Math.max(0, Math.min(WZROST_MAX, wz));
        return [zysk, zrodlo, wz, wzZr];
    }
    function wycena(kap, zysk, wzrost, cena) {   // = metoda.wycena (M.wycena sprawdza `cena` tak samo — prawdziwość)
        if (!kap || !jest(zysk) || zysk <= 0 || !jest(wzrost)) return null;
        return M.wycena(kap, zysk, wzrost, cena);
    }
    const EBIT_ZR = { przed_pod: "zysk przed opodatkowaniem (bank / ubezpieczyciel)",
        przed_pod_odsetki: "zysk przed opodatkowaniem + koszty odsetek (brak linii „zysk operacyjny” w raportach)" };
    const PRZYCH_ZR = { bank: "przychody banku = wynik z tytułu odsetek + wynik z tytułu prowizji",
        bank_usa: "przychody banku w USA = przychody netto po kosztach odsetek (RevenuesNetOfInterestExpense) albo wynik odsetkowy netto + przychody nieodsetkowe — bez samych prowizji" };
    const opisCagr = (naAk, zr) => {
        const z = zr.startsWith("od_zysku:") ? `krótszy okres: ${zr.split(":")[1]} lat od pierwszego roku z zyskiem — wcześniej strata` : zr === "ttm" ? "ostatnie 4 kwartały vs 4 kwartały sprzed 5 lat" : "lata obrotowe (brak kwartałów sprzed 5 lat)";
        return naAk === null || naAk === true ? z : z + "; brak historii liczby akcji — wzrost łączny";
    };

    // ---------- ruch kursu dla list momentum (= metoda.ruch; etap 2 planu satelity, PLAN.md) ----------
    const RUCH_WCZESNA = 0.60, RUCH_PARABOLA = 2.00, RUCH_NAD_SMA40 = 0.60, RUCH_EMISJA = 0.02;
    function akcjeRr(hist) {
        const ltm = (hist || {}).ltm;
        if (!ltm || ltm.length < 6 || !ltm[5] || !ltm[0]) return null;
        let best = null;
        for (const r of (hist || {}).y || []) {
            if (!r || !r[0] || r.length < 9 || !r[8] || r[8] <= 0) continue;
            const d = dni(ltm[0], r[0]);
            if (d >= 180 && d <= 550 && (best === null || Math.abs(d - 365) < Math.abs(best[0] - 365))) best = [d, r];
        }
        return best && ltm[5] > 0 ? (ltm[5] / best[1][8]) ** (365 / best[0]) - 1 : null;
    }
    function ruch(karta, k, kw) {
        const c = seria(karta.ceny);
        if (!k || c.length < 60) return null;
        const zm = (n) => c.length > n && c[c.length - 1 - n] > 0 ? ost(c) / c[c.length - 1 - n] - 1 : null;
        const sma = (n, przes = 0) => suma(c.slice(c.length - n - przes, c.length - przes)) / n;
        const s10 = sma(10), s10p = sma(10, 4), s40 = sma(40);
        const r3m = zm(13), r6 = nz(k.r6), r1 = nz(k.r1);
        const przysp = !jest(r3m) || !jest(r6) ? null : (1 + r3m) ** 2 > 1 + r6;
        const odDolka = ost(c) / Math.min(...c.slice(-52)) - 1;
        const nad10 = ost(c) / s10 - 1, nach10 = s10 / s10p - 1, nad40 = ost(c) / s40 - 1;
        const zmX = k.zm && k.zm_med ? k.zm / k.zm_med : null;
        const ak = akcjeRr(karta.hist);
        const kap = jest(r1) && jest(ak) ? (1 + r1) * (1 + ak) - 1 : null;
        const q = ((karta.hist || {}).q || []).filter((r) => r && r[0]).slice().sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
        const i = q.length - 1;
        const revT = ttm(q, i, 1), revP = ttm(q, i - 4, 1), eT = ttm(q, i, 6), eP = ttm(q, i - 4, 6);
        const rr = kw.slice(-4).map((x) => x.przychody_rr);
        const revPrzysp = rr.length < 2 || rr.some((v) => !jest(v)) ? null : ost(rr) > 0 && ost(rr) > suma(rr.slice(0, -1)) / (rr.length - 1);
        const ebitLep = !jest(eT) || !jest(eP) ? null : eT > eP;
        const marzaT = jest(eT) && revT && revT > 0 ? eT / revT : null, marzaP = jest(eP) && revP && revP > 0 ? eP / revP : null;
        const marzaLep = !jest(marzaT) || !jest(marzaP) ? null : marzaT > marzaP;
        const zn = [revPrzysp, ebitLep, marzaLep].filter((x) => x !== null), ile = zn.filter(Boolean).length;
        const fund = zn.length < 2 ? "brak" : ile >= 2 ? "ok" : ile === 1 ? "czesc" : "nie";
        const pozne = [];
        if (odDolka >= RUCH_PARABOLA) pozne.push(["od_dolka", odDolka]);
        if (nad40 >= RUCH_NAD_SMA40) pozne.push(["nad_sma40", nad40]);
        if (jest(zmX) && zmX >= ZM_ODSTAJE) pozne.push(["zmiennosc", zmX]);
        if (jest(ak) && ak > RUCH_EMISJA) pozne.push(["emisja", ak]);
        if (nad10 < 0 || nach10 < 0) pozne.push(["slabnie", nad10]);
        const wczesne = odDolka < RUCH_WCZESNA && !!przysp && nad10 >= 0 && nach10 >= 0;
        const faza = !jest(r6) || r6 <= 0 ? null : pozne.length >= 2 ? "pozna" : !pozne.length && wczesne ? "wczesna" : "srodkowa";
        return { r1m: zm(4), r3m, r6, r1, przyspiesza: przysp, sma10: s10, nad_sma10: nad10, sma10_nach: nach10, nad_sma40: nad40,
            od_dolka: odDolka, od_szczytu: nz(k.od_szczytu), zm_x: zmX, akcje_rr: ak, kap_rr: kap,
            przych_rr: rr.length ? ost(rr) : null, przych_przysp: revPrzysp, ebit_ttm: eT, ebit_ttm_rok: eP,
            ebit_zysk: !jest(eT) || !jest(eP) ? null : eT > 0 && eP <= 0, ebit_lepszy: ebitLep,
            marza: marzaT, marza_rok: marzaP, marza_lepsza: marzaLep, fundamenty: fund, pozne, faza };
    }

    /** Pełna ocena spółki = metoda.ocena. `kursGotowy` (opcjonalnie) zastępuje kurs z tygodniowych notowań —
        raporty z AI nie mają notowań, tylko kilka punktów kursu i ATR / ADR (SILNIK.kursZAI). */
    function ocena(karta, rynek, rynekR1, indeksy, kursGotowy) {
        rynek = String(rynek).toUpperCase() === "GPW" ? "GPW" : "USA";
        const p = PROGI[rynek], m = karta.m || {}, lata = historia(karta.hist);
        const [revC, revPs, revZr] = skanerCagr(karta.hist, lata, "przychody");
        const [ebitC, ebitPs, ebitZr] = skanerCagr(karta.hist, lata, "ebit");
        const lataW = zBiezacymRokiem(lata, karta.hist);
        const [wyp, wypOdrz] = lataW.length ? lataWyplat(lataW, rynek) : [null, 0];
        let akcjeZm = null;
        if (wypOdrz && ost(lata).akcje) {
            const przed = lata[lata.length - 1 - Math.min(lata.length - 1, wyp + 1)].akcje;
            akcjeZm = przed ? ost(lata).akcje / przed - 1 : null;
        }
        const mc = nz(m.mcap);
        const prog = (v, min) => !jest(v) ? null : v >= min;
        const skaner = [
            chk("przychody", "Dynamika przychodów na akcję 5Y CAGR", prog(revC, p.przychody), revC, (jest(revC) ? opisCagr(revPs, revZr) : powodBraku(lata, "przychody"))
                + (PRZYCH_ZR[m.przych_zr] ? "; " + PRZYCH_ZR[m.przych_zr] : "")),
            chk("ebit", "Dynamika EBIT na akcję 5Y CAGR", prog(ebitC, p.ebit), ebitC, (jest(ebitC) ? opisCagr(ebitPs, ebitZr) : powodBraku(lata, "ebit"))
                + (EBIT_ZR[m.ebit_zr] ? "; EBIT wyliczony: " + EBIT_ZR[m.ebit_zr] : "")),
            chk("kapitalizacja", "Kapitalizacja", prog(mc, p.kapitalizacja), mc),
            chk("wyplaty", "Liczba lat z dywidendą" + (rynek === "USA" ? " lub skupem akcji" : ""), prog(wyp, p.lata_wyplat), wyp,
                !wypOdrz ? null : "skup akcji nie liczy się, gdy liczba akcji mimo to rośnie (emisje dla pracowników, przejęcia za akcje)"
                    + (jest(akcjeZm) ? ` — akcji przybyło ${fmtZnak(akcjeZm * 100, 0)}%` : "")),
        ];
        skaner.forEach((c) => { c.s = c.s === null ? "brak" : c.s ? "ok" : "nie"; });

        const os = lata.slice(-(LATA + 1));
        const [rw, rn] = lataWzrostu(os.map((r) => r.przychody));
        let [ew, en] = lataWzrostu(os.map((r) => r.ebit));
        let straty = os.filter((r) => jest(r.ebit) && r.ebit <= 0).length;
        let regEbitOpis = straty ? `strata operacyjna w ${straty} z ${os.length} lat` : null;
        if (straty) {
            // strata dawniej, a potem zyski: regularność od pierwszego roku z zyskiem po ostatniej stracie (= metoda.py)
            let i = -1;
            os.forEach((r, j) => { if (jest(r.ebit) && r.ebit <= 0) i = j; });
            const po = os.slice(i + 1).map((r) => r.ebit);
            if (po.length >= LATA_PO_STRACIE && po.every(jest)) {
                [ew, en] = lataWzrostu(po);
                straty = 0;
                regEbitOpis = `strata operacyjna w ${os[i].rok.slice(0, 4)} — liczone od pierwszego zysku po niej (${os[i + 1].rok.slice(0, 4)}–${ost(os).rok.slice(0, 4)})`;
            } else regEbitOpis += `; po ostatniej stracie ${po.length} lat z zyskiem (od ${LATA_PO_STRACIE} lat liczymy od pierwszego zysku)`;
        }
        const regularnosc = (w, n, cg, min, st = 0) => {
            if (n < 3) return "brak";
            if (st || w < n - 2 || (jest(cg) && cg < 0)) return "nie";
            return w >= Math.min(REGULARNY, n - 1) && (!jest(cg) || cg >= min) ? "ok" : "czesc";
        };
        const m0 = nz((os.find((r) => jest(r.marza)) || {}).marza), m1 = os.length && jest(ost(os).marza) ? ost(os).marza : null;
        const dzw = !jest(m0) || !jest(m1) || os.length < 3 ? null : m1 > m0 + 0.005 ? "ok" : m1 >= m0 - 0.005 ? "czesc" : "nie";
        const ni = indeksSpolki(karta, rynek);
        const k = kursGotowy !== undefined ? kursGotowy : kurs(karta.ceny, (indeksy || {})[ni], ni);
        const [trend, czesci] = trendKursu(k);
        if (k) Object.assign(k, czesci);
        const historiaChk = [
            chk("reg_przychody", "Regularny wzrost przychodów przez 5 lat", regularnosc(rw, rn, revC, p.przychody), [rw, rn]),
            chk("reg_ebit", "Regularny wzrost zysku operacyjnego (EBIT)", regularnosc(ew, en, ebitC, p.ebit, straty), [ew, en],
                regEbitOpis),
            chk("dzwignia", "Efekt dźwigni operacyjnej (rosnąca marża operacyjna)", dzw || "brak", [m0, m1]),
            chk("trend", "Długoterminowy trend wzrostowy kursu", trend, k, opisTrendu(k)),
        ];

        const [zysk, zrodlo, wz, wzZr] = domyslnaPrognoza(m, lata, rynek);
        let w = wycena(mc, zysk, wz, m.price);
        if (w) Object.assign(w, { zysk, zysk_zrodlo: zrodlo, wzrost_zrodlo: wzZr });
        else w = { zysk, zysk_zrodlo: zrodlo, wzrost: wz, wzrost_zrodlo: wzZr, brak: !zysk || zysk <= 0 ? "strata lub brak prognozy zysku" : "brak wzrostu do porównania" };

        const kw = kwartaly(karta.hist), k4 = kw.slice(-4);
        const zk = k4.filter((x) => jest(x.ebit_rr)).length >= 3 ? "ebit_rr" : "zysk_rr";
        const gorsze = k4.filter((x) => (jest(x.przychody_rr) && x.przychody_rr < 0) || (jest(x[zk]) && x[zk] < 0));
        const ocenione = k4.filter((x) => jest(x.przychody_rr) || jest(x[zk]));
        const wyprz = nz(w.wyprzedza_lat);
        const sprzedaz = [
            chk("nie_dowozi", "Od 3–4 kwartałów wyniki gorsze niż rok wcześniej", ocenione.length < 3 ? "brak" : gorsze.length >= 3 ? "nie" : "ok", [gorsze.length, ocenione.length],
                zk === "ebit_rr" ? "przychody lub zysk operacyjny (EBIT)" : "przychody lub zysk netto (brak kwartalnego EBIT)"),
            chk("przewartosciowanie", "Wycena wyprzedza wartość o kilka lat nawet w optymistycznym scenariuszu", !jest(wyprz) ? "brak" : wyprz >= LATA_WYPRZEDZENIA ? "nie" : "ok", wyprz),
        ];
        const spr = sprawozdania(karta, rynek);
        const skOk = skaner.filter((c) => c.s === "ok").length, reg = [historiaChk[0].s, historiaChk[1].s];
        const jk = jakosc(karta, spr, revC, ebitC, rynek, undefined, rynek === "USA" ? beta(karta.ceny, (indeksy || {})["S&P 500"]) : null);
        const zwrot = jk ? oczekiwanyZwrot(karta, revC) : null;
        if (jk) {   // USA: przewartościowanie z oczekiwanego zwrotu (= metoda.py)
            const er = zwrot ? zwrot.er : null;
            sprzedaz[1] = chk("przewartosciowanie", "Oczekiwany zwrot niższy niż obligacje skarbowe USA (4 % rocznie)", !jest(er) ? "brak" : er < ZWROT_SPRZEDAZ ? "nie" : "ok", er);
        }
        const werdykt = jk ? werdyktUsa(skaner.map((c) => c.s), jk.wynik, jk.war)
            : skOk === 4 && reg[0] === "ok" && reg[1] === "ok" && trend !== "nie" ? "spelnia"
            : skOk >= 3 && !reg.includes("nie") && !reg.includes("brak") ? "obserwuj" : "odrzuc";
        return { rynek, progi: p, werdykt, skaner, skaner_ok: skOk, historia: historiaChk, wycena: w, sprzedaz, sygnaly: sprzedaz.filter((c) => c.s === "nie").length,
            sprawozdania: spr, jakosc: jk, zwrot, smith: smith(spr.lata, rynek), szeroki: szeroki(karta, spr, rynek), lata, kwartaly: kw, kurs: k, rynek_r1: jest(rynekR1) ? rynekR1 : null,
            ruch: ruch(karta, k, kw) };
    }

    const SZEROKI = { kapitalizacja: 5e9, dlug_aktywa: 0.50, ocf_dlug: 0.40, pokrycie: 2.0, plynnosc: 1.0, ohlson: 0.10, przychody: 0.08, eps: 0.08 };
    /** Skaner „rynek szeroki” USA (= metoda.szeroki): 7 twardych warunków skanera wzrostowego autora; prognozy (EPS 2 l, przychody 2 l, EPS 5 l) z AI sprawdza przeglądarka. */
    function szeroki(karta, spr, rynek) {
        if (rynek !== "USA") return { s: null, kontrole: [] };
        const m = karta.m || {}, finNd = finansowa(karta), lata = (spr || {}).lata || [];
        let pl = null;
        for (let i = lata.length - 1; i >= 0; i--) if (jest(lata[i].plynnosc)) { pl = lata[i].plynnosc; break; }
        const oh = ((spr || {}).kontrole || []).find((c) => c.k === "ohlson");
        const rl = (m.rev_lata || []).filter(jest), epsOk = (m.eps_growth_observations || 0) >= 4;
        const st = (v, ok, nd) => nd ? "nd" : !jest(v) ? "brak" : ok(v) ? "ok" : "nie";
        const mr = rl.length >= 4 ? mediana(rl) : null, me = epsOk && jest(m.eps_growth_median5) ? m.eps_growth_median5 : null;
        const nv = (x) => x === undefined ? null : x;
        const k = [
            chk("kapitalizacja", "Kapitalizacja ≥ 5 mld USD", st(m.mcap, (v) => v >= SZEROKI.kapitalizacja, false), nv(m.mcap)),
            chk("dlug_aktywa", "Dług ÷ aktywa ≤ 50 %", st(m.debt_assets, (v) => v <= SZEROKI.dlug_aktywa, finNd), nv(m.debt_assets)),
            chk("ocf_dlug", "Przepływy operacyjne (CFO) ÷ dług ≥ 0,1 na kwartał (≥ 0,4 z 12 miesięcy)", st(m.ocf_dlug, (v) => v >= SZEROKI.ocf_dlug, finNd), nv(m.ocf_dlug), "autor liczy kwartalny CFO ÷ dług ≥ 0,1; my: OCF z 12 miesięcy ÷ dług ≥ 0,4 (średnio 0,1 na kwartał)"),
            chk("pokrycie", "Pokrycie odsetek (zysk operacyjny ÷ odsetki) > 2", st(m.interest_coverage, (v) => v > SZEROKI.pokrycie, finNd), nv(m.interest_coverage)),
            chk("plynnosc", "Płynność bieżąca > 1", st(pl, (v) => v > SZEROKI.plynnosc, finNd), pl),
            chk("ohlson", "Prawdopodobieństwo bankructwa (Ohlson) < 10 %", oh && oh.s === "nd" ? "nd" : st(oh ? oh.v : null, (v) => v < SZEROKI.ohlson, false), oh ? oh.v : null),
            chk("przychody", "Przychody: mediana rocznego wzrostu z 5 lat ≥ 8 %", st(mr, (v) => v >= SZEROKI.przychody, false), mr),
            chk("eps", "EPS: mediana rocznego wzrostu z 5 lat ≥ 8 %", st(me, (v) => v >= SZEROKI.eps, false), me),
        ];
        const sts = k.map((c) => c.s);
        return { s: sts.includes("nie") ? false : sts.every((x) => x === "ok" || x === "nd") ? true : null, kontrole: k };
    }
    /** Pełna metoda Smitha „S123” (= metoda.smith): ROCE ≥ 25 % w 5 z 5 lat, przychody rosną r/r w 5 z 5 porównań, suma OCF z 5 lat ≥ suma EBIT po podatku (35 % do FY2017, 21 % potem; GPW 19 %). Brak lat = null. */
    const stawkaSmith = (rok, rynek) => rynek === "GPW" ? PODATEK.GPW : (parseInt(String(rok).slice(0, 4), 10) <= 2017 ? 0.35 : 0.21);
    function smith(lata, rynek) {
        if (rynek === "GPW") return { s: null, roce: null, przychody: null, ocf: null, ocf_suma: null, ebit_po_podatku: null };
        const o5 = (lata || []).slice(-5), o6 = (lata || []).slice(-6);
        const r = o5.map((x) => x.roce);
        const c1 = r.length < 5 || r.some((v) => !jest(v)) ? null : r.every((v) => v >= ROCE_MIN);
        const rv = o6.map((x) => x.przychody);
        const c2 = rv.length < 6 || rv.some((v) => !jest(v)) ? null : rv.every((v, i) => i === 0 || v > rv[i - 1]);
        let c3 = null, sOcf = null, sEbit = null;
        if (o5.length === 5 && o5.every((x) => jest(x.cfo) && jest(x.ebit))) {
            sOcf = o5.reduce((a, x) => a + x.cfo, 0);
            sEbit = o5.reduce((a, x) => a + x.ebit * (1 - stawkaSmith(x.rok, rynek)), 0);
            c3 = sOcf >= sEbit;
        }
        const c = [c1, c2, c3];
        return { s: c.some((v) => v === false) ? false : c.every((v) => v === true) ? true : null, roce: c1, przychody: c2, ocf: c3, ocf_suma: sOcf, ebit_po_podatku: sEbit };
    }
    /** Wiersz listy skanera (= metoda.wiersz_listy, bez `kw`) — do punktów (M.punkty) i krótkiej listy (M.krotka). */
    function wierszListy(karta, o) {
        const m = karta.m || {}, sk = Object.fromEntries(o.skaner.map((c) => [c.k, c.v])), w = o.wycena, lata = o.lata.slice(-6);
        return { t: karta.t, n: karta.n, s: karta.sector, i: karta.industry, mc: nz(m.mcap), cena: nz(m.price), wd: o.werdykt,
            sk: o.skaner.map((c) => c.s), h: o.historia.map((c) => c.s), rev: sk.przychody, ebit: sk.ebit, wyp: sk.wyplaty,
            cz: nz(w.cz), wz: nz(w.wzrost), et: nz(w.etykieta), sp: o.sygnaly, sz: o.sprzedaz.map((c) => c.s), r1: nz((o.kurs || {}).r1), r6: nz((o.kurs || {}).r6), m3: nz((o.ruch || {}).r3m), fr: nz((o.ruch || {}).faza), fd: nz((o.ruch || {}).fundamenty),
            fz: ((o.sprawozdania || {}).kontrole || []).map((c) => c.s), wr: lata.map((r) => r.przychody), we: lata.map((r) => r.ebit),
            sm: o.smith.s === null ? null : +o.smith.s, rc: o.smith.roce === null ? null : +o.smith.roce,
            sw: ((o.szeroki || {}).kontrole || []).length ? o.szeroki.kontrole.map((c) => c.s) : null, sws: !o.szeroki || o.szeroki.s === null ? null : +o.szeroki.s,
            ...(o.jakosc ? { jk: JAKOSC_FILARY.map((f) => o.jakosc.filary[f]), jp: o.jakosc.wynik, jf: o.jakosc.flagi } : {}) };
    }

    const API = { PROGI, LATA, JAKOSC_FILARY, JAKOSC_WSK, JAKOSC_SPELNIA, JAKOSC_OBSERWUJ, JAKOSC_STALE, ZWROT_MIN, ZWROT_SPRZEDAZ, oczekiwanyZwrot, beta, jakosc, typUsa, ocenJakosc, lataJakosci, percentyl, werdyktUsa, ustawProgiJakosci, wczytajProgiJakosci, ZM_ODSTAJE, SPADEK_SIGMA, SPADEK_TYG, cagr, historia, sprawozdania, skanerCagr, lataWyplat, zmiennosc, stanRynku, kurs, trendKursu, ruch, akcjeRr, RUCH_WCZESNA, RUCH_PARABOLA, RUCH_NAD_SMA40, RUCH_EMISJA,
        kwartaly, domyslnaPrognoza, powodBraku, EBIT_ZR, PRZYCH_ZR, ocena, wierszListy, indeksSpolki, _dni: dni };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.SILNIK = API;
})(typeof window !== "undefined" ? window : this);
