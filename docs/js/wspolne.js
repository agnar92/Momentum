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
    // pozycja na pasku wyceny (0 = bardzo tania, 1 = bardzo droga) z potencjału
    function pozycjaWyceny(pot) {
        if (!ok(pot)) return null;
        const x = Math.max(-0.8, Math.min(0.8, pot));
        return 0.5 - x / 1.6;
    }
    function klasaOceny(o) { return !ok(o) ? "brak" : o >= 8 ? "o-swietna" : o >= 6 ? "o-dobra" : o >= 4 ? "o-srednia" : "o-slaba"; }

    // znacznik jakości: spełnia wszystkie 7 kryteriów listy „Jakość” (etapy 74–75, 83)
    const JAKOSC = "Jakość (7 kryteriów)";
    const DUZY = "Duży zwycięzca (10+ lat)";
    function duzy(r) {
        const s = r && r.st && r.st[DUZY];
        return !!(s && s[0] === s[1] && s[1] > 0);
    }
    // 🏰 Przewaga Buffetta (etap 111): marża netto > 20 % w 2 latach, dług długoterminowy ≤ 4 × zysk netto, SG&A < 30 % zysku brutto
    function buffettM(m) {
        return !!(m && ok(m.bf_nm) && m.bf_nm > 0.2 && ok(m.bf_dlug_lat) && m.bf_dlug_lat <= 4 && ok(m.bf_sga_gp) && m.bf_sga_gp < 0.3);
    }
    function miejsce(rows, t, f) {
        const z = rows.filter((r) => ok(f(r))).sort((a, b) => f(b) - f(a));
        const i = z.findIndex((r) => r.t === t);
        return i < 0 ? null : { miejsce: i + 1, z: z.length };
    }
    // średnia krocząca z n ostatnich notowań (null, dopóki za mało danych); dla tygodniowych cen SMA 40 ≈ SMA 200 dni sesji
    function sma(wart, n) {
        return wart.map((_, i) => {
            if (i < n - 1) return null;
            const okno = wart.slice(i - n + 1, i + 1);
            return okno.every(ok) ? okno.reduce((a, b) => a + b, 0) / n : null;
        });
    }
    // Filtr „Buffett + Lynch” (user, Nov 2026): 3 kluczowe reguły Buffetta (🏰: marża netto > 20 %, dług ≤ 4× zysk, SG&A < 30 %; etapy 111 i 117) + jeden z typów Lyncha,
    // które śledzimy (stabilnie rosnąca, szybko rosnąca, wychodząca z kłopotów); scoring = ile z pozostałych 5 z 8 reguł Buffetta spełnia (0–5); wycena „dobra” = PEG 1–2.
    const TYPY_LYNCH = ["Stabilnie rosnąca", "Szybko rosnąca", "Wychodząca z kłopotów"];
    const buffettFiltr = (r) => !!r && !!r.bf && TYPY_LYNCH.includes(r.typ);
    function buffettReszta(r) { const s = r && r.st && r.st["Buffett (8 reguł)"]; return s ? Math.max(0, s[0] - 3) : null; }
    function dobraWycena(r) {
        if (!r || r.typ === "Wychodząca z kłopotów" || !ok(r.peg) || r.peg <= 0) return null;
        return r.peg < 0.5 ? "bardzo tania" : r.peg < 1 ? "tania" : r.peg <= 2 ? "dobra" : "droga";
    }
    // WERDYKT (user, Nov 2026: „ma być jasne, którą spółkę wybrać; interesują mnie tylko metody Buffetta i Lyncha”): 1) 3 kluczowe reguły Buffetta (🏰) = filtr,
    // 2) typ Lyncha — stabilnie rosnąca, szybko rosnąca albo wychodząca z kłopotów, 3) wycena: PEG 1–2 = cena dobra, nie najniższa (dla wychodzącej z kłopotów: DCF ≥ 0),
    // 4) co najmniej 3 z 5 pozostałych reguł Buffetta. Wszystko spełnione → „Warta zakupu”; filtr i typ są, ale cena lub punktacja nie → „Obserwuj”; inaczej „Pomiń”.
    // To zestawienie reguł z książek (progi PEG i „≥ 3 z 5” są naszymi), a nie prognoza ceny.
    const REST_MIN = 3;
    const WERDYKT = { kup: ["✅ Warta zakupu", "Spełnia filtr Buffetta, ma typ Lyncha i uczciwą cenę."], obserwuj: ["👀 Obserwuj", "Dobra spółka wg Buffetta i Lyncha, ale cena lub punktacja jeszcze nie."], pomin: ["⛔ Pomiń", "Nie przechodzi filtra Buffetta albo nie jest typem, który śledzimy."] };
    function werdykt(r) {
        const typ = r && r.typ, sled = TYPY_LYNCH.includes(typ), bf3 = !!(r && r.bf), rest = buffettReszta(r), wyc = dobraWycena(r), dcf = r && ok(r.dcf_pot) ? r.dcf_pot : null;
        const powody = [];
        if (!bf3) return { poziom: "pomin", typ, rest, wycena: wyc, powody: ["Nie spełnia 3 kluczowych reguł Buffetta (marża netto > 20 %, dług ≤ 4× zysk netto, SG&A < 30 % zysku brutto)."] };
        if (!sled) return { poziom: "pomin", typ, rest, wycena: wyc, powody: [`Typ „${typ || "brak"}” jest poza typami Lyncha, które śledzimy (stabilnie rosnąca, szybko rosnąca, wychodząca z kłopotów).`] };
        const turn = typ === "Wychodząca z kłopotów", cenaOk = turn ? dcf !== null && dcf >= 0 : wyc === "dobra";
        powody.push("Przechodzi 3 kluczowe reguły Buffetta.", `Typ Lyncha: ${typ}.`);
        powody.push(rest === null ? "Brak danych do punktacji pozostałych reguł Buffetta." : rest >= REST_MIN ? `Pozostałe reguły Buffetta: ${rest} z 5 (min. ${REST_MIN}).` : `Pozostałe reguły Buffetta: tylko ${rest} z 5 (potrzeba ${REST_MIN}).`);
        if (turn) powody.push(dcf === null ? "Wycena: brak DCF." : dcf >= 0 ? "Wycena: cena nie przekracza wartości DCF." : "Wycena: cena powyżej wartości DCF.");
        else if (wyc === "dobra") powody.push("Wycena: PEG 1–2 — cena uczciwa za dobrą spółkę.");
        else if (wyc === "droga") powody.push("Wycena: PEG powyżej 2 — wzrost jest już w cenie, poczekaj.");
        else if (wyc === "tania") powody.push("Wycena: PEG 0,5–1 — taniej niż uczciwie; sprawdź, czy prognoza wzrostu jest realna.");
        else if (wyc === "bardzo tania") powody.push("Wycena: PEG poniżej 0,5 — bardzo tanie spółki często mają haczyk; sprawdź powód.");
        else powody.push("Wycena: brak PEG.");
        if (!turn) powody.push(dcf === null ? "DCF: brak wyceny." : dcf >= 0 ? `DCF: cena o ${Math.round(100 * dcf / (1 + dcf))} % poniżej wartości DCF.` : `DCF: cena o ${Math.round(-100 * dcf)} % powyżej wartości DCF — model jest ostrożny, traktuj jako ostrzeżenie.`);
        return { poziom: rest !== null && rest >= REST_MIN && cenaOk ? "kup" : "obserwuj", typ, rest, wycena: wyc, powody };
    }
    function jakosc77(r) {
        const s = r && r.st && r.st[JAKOSC];
        return !!(s && s[0] === s[1] && s[1] > 0);
    }
    // --- portfel: budowanie pozycji wg reguły użytkownika ---------------------------------------------------------------
    // na spółkę najwyżej 10 % konta (cel); pierwszy zakup = 20 % celu — od razu, gdy fundamenty są bardzo dobre (✔ Jakość 7/7 albo Siła finansowa ≥ 7;
    // użytkownik: „nie wymagaj PEG 0–2 do pierwszego zakupu, jeżeli fundamenty są bardzo dobre, PEG to dodatek, nie wymóg”), inaczej przy PEG 0–2;
    // każdy kolejny = 10 % celu — najwyżej raz w miesiącu, tylko gdy PEG 0–2 i kurs zmienił się o co najmniej ±7 % od ostatniego zakupu. Bez zakupu przy ⬇.
    // Punkty 0–10 (tanio, ocena, wielkość) ustalają kolejność, gdy budżet miesiąca nie wystarcza na wszystko.
    const DOKUP = { limit: 0.10, pierwszy: 0.20, kolejny: 0.10, ruch: 0.07, pegMax: 2, n: 500 };
    function punkty(r) {
        if (!r || !ok(r.peg) || r.peg <= 0 || r.peg >= DOKUP.pegMax) return null;
        const tanio = (DOKUP.pegMax - r.peg) / DOKUP.pegMax;
        const ocena = r.o && ok(r.o.ogolna) ? Math.min(1, Math.max(0, r.o.ogolna / 10)) : 0.5;
        const wielkosc = ok(r.rank) ? Math.max(0, 1 - (r.rank - 1) / DOKUP.n) : 0.5;
        return { tanio, ocena, wielkosc, punkty: 10 * (tanio + ocena + wielkosc) / 3 };
    }
    // bardzo dobre fundamenty (pierwszy zakup bez warunku PEG): ✔ Jakość 7/7 albo Siła finansowa ≥ 7 (etap 95: jedyna potwierdzona przewaga)
    const bardzoDobre = (r) => !!r && (jakosc77(r) || (!!r.o && ok(r.o.sila) && r.o.sila >= 7));
    function dokup(pozycje, wiersze, opcje) {
        const o = { konto: null, budzet: null, kurs: 1, dzis: new Date().toISOString().slice(0, 10), ...(opcje || {}) };
        const kurs = ok(o.kurs) && o.kurs > 0 ? o.kurs : 1;            // waluta konta za 1 USD (IKE: PLN); konto, cel i kwoty w walucie konta, ceny akcji w USD
        const wsz = pozycje.map((p) => ({ ...p, r: wiersze[p.t] || null }));
        wsz.forEach((x) => { x.cena = x.r && ok(x.r.c) ? x.r.c : null; x.wartosc = x.cena !== null ? x.cena * kurs * (x.akcje || 0) : 0; });
        const suma = wsz.reduce((a, x) => a + x.wartosc, 0), konto = ok(o.konto) && o.konto > 0 ? o.konto : suma, cel = DOKUP.limit * konto;
        wsz.forEach((x) => {
            x.waga = konto > 0 ? x.wartosc / konto : 0; x.kwota = 0; x.plan = 0; x.powod = ""; x.uwagi = []; x.czynniki = punkty(x.r); x.mn = x.czynniki ? x.czynniki.punkty : 0;
            x.zysk = x.koszt && x.cena ? x.cena / x.koszt - 1 : null; x.cel = cel;
            const r = x.r, ref = x.ost && ok(x.ost.c) ? x.ost.c : x.koszt;
            x.ruch = ref && x.cena ? x.cena / ref - 1 : null;
            if (r && r.ow) x.uwagi.push(`❗ ostrzeżenia: ${r.ow} — sprawdź kartę`);
            if (!r || x.cena === null) { x.powod = "brak danych (spółka spoza listy 500)"; return; }
            if (r.sp) { x.powod = "⬇ fundamenty słabną 2 lata z rzędu — nie dokupuj"; return; }
            const pierwszy = !(x.akcje > 0), bezPeg = pierwszy && bardzoDobre(r);
            if (!x.czynniki && !bezPeg) {
                x.powod = `drogo (PEG ${ok(r.peg) ? fmtNum(r.peg) : "brak"}, ${pierwszy ? "pierwszy zakup przy 0–2 albo przy bardzo dobrych fundamentach (Jakość 7/7 lub Siła ≥ 7)" : "dokup przy 0–2"}) — czekam`; return;
            }
            if (!x.czynniki) {   // pierwszy zakup bez warunku PEG — kolejność przy budżecie: ocena i wielkość, „tanio” = 0
                const ocena = r.o && ok(r.o.ogolna) ? Math.min(1, Math.max(0, r.o.ogolna / 10)) : 0.5, wielkosc = ok(r.rank) ? Math.max(0, 1 - (r.rank - 1) / DOKUP.n) : 0.5;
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




    // składniki ocen (jak GRUPY w momentum/ocena.py): [pole, nazwa]
    const GRUPY = {
        wzrost: [["rev_1y", "Przychody 1 rok"], ["rev_cagr3", "Przychody 3 lata (rocznie)"], ["rev_cagr5", "Przychody 5 lat (rocznie)"], ["ni_1y", "Zysk netto 1 rok"],
            ["ni_5y", "Zysk netto 5 lat"], ["eps_next5", "Prognoza EPS 5 lat"], ["rev_lata_10", "Lata z przychodami > 10 %"], ["zysk_lata", "Lata ze wzrostem zysku"], ["przysp", "Tempo przychodów (przyspiesza)"]],
        sila: [["gm", "Marża brutto"], ["om", "Marża operacyjna"], ["nm", "Marża netto"], ["roe", "ROE"], ["roa", "ROA"], ["roce", "ROCE"], ["fcf_margin", "Marża FCF"],
            ["de", "Dług / kapitał (mniej = lepiej)"], ["qr", "Quick ratio"], ["net_cash_mc", "Gotówka netto / kapitalizacja"],
            ["akcje_3l", "Zmiana liczby akcji 3 lata (mniej = lepiej)"], ["capex_przych", "Capex / przychody (mniej = lepiej)"],
            ["kapital_3l", "Wzrost kapitału własnego 3 lata (mniej = lepiej)"], ["roic", "ROIC"]],
        wycena: [["pe", "P/E (mniej = lepiej)"], ["peg", "PEG (mniej = lepiej)"], ["ps", "P/S (mniej = lepiej)"], ["pfcf", "P/FCF (mniej = lepiej)"],
            ["fcf_yield", "Stopa FCF"], ["dcf_pot", "Potencjał DCF"]],
    };

    // dobra cena wg typu spółki (jak ocena.CENA_TYPU): [próg PEG lub null, opis]
    const CENA_TYPU = { "Duży zwycięzca (10+ lat)": [2.0, "PEG 1–2 to cena godziwa, poniżej 1 okazja, powyżej 2 drogo (zasada użytkownika; nie testowana — brak historii prognoz)"],
        "Stabilnie rosnąca": [1.5, "PEG ≤ 1,5 to rozsądna cena (autor); u nas najlepszy typ (mediana 5 lat 83 %); progu PEG z prognozą analityków nie mogliśmy sprawdzić"],
        "Szybko rosnąca": [1.6, "PEG ≤ 1,6, okazja poniżej 1 (autor); progu PEG z prognozą analityków nie mogliśmy sprawdzić — kluczowe, czy wzrost się utrzyma"],
        "Wolno rosnąca": [null, "autor: P/E w okolicach kilkunastu; u nas wolno rosnące z P/E ≤ 18 wypadały gorzej (43 % vs 65 % w 5 lat)"],
        "Cykliczna": [null, "autor: niskie P/E to pułapka; u nas nie było gorzej (79 % = 79 %), ale prognozy wzrostu są mało wiarygodne"],
        "Wychodząca z kłopotów": [null, "ważne: czy przetrwa (gotówka, dług) i czy plan naprawy działa"],
        "Ukryte aktywa": [null, "wartość w aktywach, nie w zyskach — wymaga cierpliwości"] };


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
    const W = { WALUTA: "USD", bardzoDobre, buffettM, dokup, DOKUP, punkty, sredniKoszt, duzy, DUZY, CENA_TYPU, jakosc77, JAKOSC, sma, TYPY_LYNCH, buffettFiltr, buffettReszta, dobraWycena, werdykt, WERDYKT, etykietaPeg, GRUPY, miejsce, fmtPct, fmtNum, fmtUsd, fmtCena, dcf, prognoza, implikowane, scenariusze, pegScen, etykieta, pozycjaWyceny, klasaOceny, peg25, LIMIT_LYNCH, ok };
    if (typeof module !== "undefined" && module.exports) module.exports = W;
    else root.W = W;
})(typeof window !== "undefined" ? window : this);
