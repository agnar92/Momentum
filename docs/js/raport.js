/* Raport z AI dla spółek spoza naszej listy (użytkownik, grudzień 2026: „jeżeli nie mam tej spółki na liście … zrób dla niej raport
   jak z SEC, ale bazując na AI … metoda analizy, nie wyssane z palca wnioski AI, ale twarde dowody z raportów”).
   AI przepisuje z raportów liczby (lata obrotowe, kwartały, bilans, przepływy, notowania z ATR / ADR) — każda ze źródłem; aplikacja
   składa z nich kartę w formacie danych z SEC / biznesradar i liczy WSZYSTKIE kroki metody tym samym kodem (SILNIK = metoda.py).
   Kilka modeli → mediana każdej liczby, różnice > 5 % zaznaczone. Spółki z naszej listy: nasze dane są nadrzędne, AI tylko analiza miękka.
   window.RAPORT, w Node przez require(). */
"use strict";
(function (root) {
    const wezel = typeof module !== "undefined" && module.exports;
    const SILNIK = wezel ? require("./silnik.js") : root.SILNIK;
    const MLN = 1e6, ROZNICA = 0.05;
    // Parkinson: średni dzienny zakres (max − min) ≈ √(8/π) × odchylenie dziennych zmian ≈ 1,596 σ; rocznie × √252 (nasze przybliżenie)
    const ZAKRES_SIGMA = Math.sqrt(8 / Math.PI), DNI_SESJI = 252;

    const POLA_ROK = [
        ["przychody", "przychody ze sprzedaży"], ["ebit", "zysk operacyjny (EBIT)"], ["zysk_netto", "zysk netto przypadający akcjonariuszom spółki"],
        ["akcje_mln", "liczba akcji w obrocie na koniec roku obrotowego, mln szt., przeliczona na dzisiejsze akcje po splitach"], ["dywidendy", "dywidendy wypłacone akcjonariuszom (przepływy, dodatnio)"],
        ["skup_akcji", "skup akcji własnych (przepływy, dodatnio)"], ["cfo", "przepływy z działalności operacyjnej"], ["capex", "nakłady inwestycyjne na rzeczowe i niematerialne (dodatnio)"],
        ["aktywa", "aktywa razem"], ["kapital_wlasny", "kapitał własny akcjonariuszy spółki"], ["aktywa_obrotowe", "aktywa obrotowe"],
        ["zobowiazania_krotkoterminowe", "zobowiązania krótkoterminowe"], ["naleznosci", "należności od klientów"], ["gotowka", "gotówka i ekwiwalenty + krótkoterminowe inwestycje"],
        ["zobowiazania_ogolem", "zobowiązania razem"], ["dlug_finansowy", "kredyty, pożyczki i obligacje (krótko- i długoterminowe, bez leasingu)"],
    ];
    const POLA_KW = ["przychody", "ebit", "zysk_netto", "dlug_finansowy"];
    const ADR_MAKS = 10;   // dzienny zakres sesji spółek ≥ 2 mld USD / 300 mln zł prawie nigdy nie przekracza 10 %
    const POLA_NOT = ["cena", "kapitalizacja", "akcje_mln", "cena_9_tyg_temu", "cena_1_rok_temu", "cena_3_lata_temu", "cena_5_lat_temu", "maks_52_tyg", "adr_proc_teraz", "adr_proc_typowy_5l"];

    /** Jak liczę i co dokładnie znaczy każda liczba — wspólne dla promptu „Uzupełnij z AI” i pełnego raportu z AI (użytkownik, grudzień 2026:
        „model AI musi wiedzieć, co przygotować i jak liczymy, bo tak to będą inne dane niż my mamy”). Definicje = to, co aplikacja bierze
        z SEC (us-gaap / ifrs-full, ocena.py) i z biznesradar.pl (gpw.py). `zr` = m.ebit_zr / m.przych_zr karty. */
    function definicje(rynek, zr) {
        const usa = rynek !== "GPW";
        zr = zr || {};
        const ebit = zr.ebit === "przed_pod" ? "u mnie EBIT tej spółki = ZYSK PRZED OPODATKOWANIEM (spółka nie podaje linii „zysk operacyjny”) — podaj to samo"
            : zr.ebit === "przed_pod_odsetki" ? "u mnie EBIT tej spółki = zysk przed opodatkowaniem + koszty odsetek (spółka nie podaje linii „zysk operacyjny”) — podaj to samo"
                : `zysk operacyjny z rachunku wyników dokładnie jak w raporcie${usa ? " (us-gaap OperatingIncomeLoss / „Operating income”)" : " („Zysk (strata) z działalności operacyjnej”; w biznesradar.pl „Zysk operacyjny (EBIT)”)"} — GAAP / MSSF, bez korekt („adjusted”, „non-GAAP”), nie EBITDA; odpisy i koszty restrukturyzacji zostają w środku; bank / ubezpieczyciel: zysk przed opodatkowaniem`;
        const przych = zr.przych === "bank" ? "u mnie przychody tego banku = WYNIK Z TYTUŁU ODSETEK + WYNIK Z TYTUŁU PROWIZJI I OPŁAT (netto) — podaj to samo"
            : zr.przych === "bank_usa" ? "u mnie przychody tego banku / pośrednika = „Total net revenue” po kosztach odsetek (us-gaap RevenuesNetOfInterestExpense), a bez tej linii WYNIK ODSETKOWY NETTO + PRZYCHODY NIEODSETKOWE — nie same prowizje i nie przychody odsetkowe brutto; podaj to samo"
            : `przychody ogółem z pierwszej linii rachunku wyników${usa ? " (us-gaap Revenues / RevenueFromContractWithCustomer…, „Total revenues” / „Net sales”)" : " („Przychody ze sprzedaży”, jak w biznesradar.pl)"} — całe, nie segment ani „przychody netto po kosztach”; bank: wynik odsetkowy + prowizyjny`;
        return `Jak liczy moja aplikacja (dlatego definicje muszą być DOKŁADNIE takie same we wszystkich latach):
- z lat obrotowych liczy średnioroczną dynamikę przychodów i EBIT NA AKCJĘ za 5 lat (wartość ÷ liczba akcji), to, w ilu latach przychody i EBIT rosły rok do roku, marżę operacyjną teraz i 5 lat temu oraz lata z wypłatą dywidendy lub skupem akcji (skup liczy się tylko, gdy liczba akcji naprawdę nie rośnie);
- jedna zmiana definicji między latami (inna linia, „adjusted” w jednym roku, przychody segmentu, tysiące zamiast milionów, liczba akcji sprzed splitu) daje fałszywy wzrost albo spadek — to gorsze niż null.
Definicje:
- "koniec" = dokładna data końca roku obrotowego z raportu (np. 2025-09-27), nie 31 grudnia, jeśli rok kończy się inaczej;
- przychody: ${przych};
- ebit: ${ebit};
- zysk_netto: zysk netto przypadający akcjonariuszom jednostki dominującej${usa ? " (us-gaap NetIncomeLoss)" : " (biznesradar.pl: „Zysk netto akcjonariuszy jednostki dominującej”)"}, nie z udziałami niekontrolującymi;
- skup_akcji: gotówka wydana w roku na zakup akcji własnych z rachunku przepływów pieniężnych${usa ? " (us-gaap PaymentsForRepurchaseOfCommonStock)" : " („Nabycie akcji własnych”; biznesradar.pl: „Skup akcji”)"}, kwota brutto, dodatnio, bez odejmowania emisji i bez podatków od wynagrodzeń w akcjach; brak skupu = 0;
- dywidendy: dywidendy wypłacone akcjonariuszom zwykłym w roku z rachunku przepływów pieniężnych${usa ? " (us-gaap PaymentsOfDividends[CommonStock])" : " („Dywidendy wypłacone”; biznesradar.pl: „Dywidenda”)"}, dodatnio, bez dywidend dla udziałowców niekontrolujących i akcji uprzywilejowanych; brak = 0;
- akcje_mln: liczba akcji w obrocie na koniec roku obrotowego${usa ? " (z okładki 10-K: „shares outstanding”, albo z bilansu)" : ""}, w milionach, PRZELICZONA NA DZISIEJSZE AKCJE PO WSZYSTKICH SPLITACH i scaleniach (np. przed splitem 4:1 pomnóż przez 4) — NIE średnia ważona i nie rozwodniona;
- liczby z raportu rocznego za dany rok (pierwsza publikacja), a gdy go nie ma — z najbliższego późniejszego raportu, który podaje ten rok; w "zrodlo" napisz, z którego.`;
    }

    /** Część promptu z twardymi danymi: {zasady, pola} — dokładana do promptu z zakładki Analiza dla spółek spoza listy. */
    function czescDane(rynek) {
        const usa = rynek !== "GPW", wal = usa ? "USD" : "PLN";
        const rok = POLA_ROK.map(([k]) => `"${k}": 0`).join(", ");
        return {
            zasady: `Tej spółki nie ma w moich danych, więc potrzebuję TWARDYCH LICZB z raportów — z nich moja aplikacja sama policzy całą metodę (skaner, historia, sprawozdania, kurs, wycena, sygnały sprzedaży). Pole "dane_finansowe":
- przepisuj liczby z raportów ${usa ? "(10-K / 10-Q / 20-F / 40-F z SEC EDGAR)" : "(raporty roczne, półroczne i kwartalne, ESPI; ewentualnie biznesradar.pl / stooq.pl jako zestawienie raportów)"} — NIE szacuj, nie wyliczaj z marż, nie zaokrąglaj „na oko”; czego nie ma w dokumencie, wpisz null;
- kwoty w MILIONACH ${wal}; jeśli spółka raportuje w innej walucie, przelicz WSZYSTKIE kwoty jednym bieżącym kursem i podaj go w "przeliczenie" (wzrosty liczę z proporcji, więc jeden kurs ich nie zmienia);
- "lata": ostatnie 6 zamkniętych lat obrotowych (7, jeśli łatwo), od najstarszego; ${POLA_ROK.map(([k, o]) => `${k} = ${o}`).join("; ")};
- "kwartaly": jak najwięcej kolejnych kwartałów, najlepiej 24 (6 lat), co najmniej 8, od najstarszego; wartości za 3 miesiące (nie narastająco — Q4 = rok − 9 miesięcy); dlug_finansowy na koniec kwartału;
- "ostatnie_12m": dywidendy i skup akcji z ostatnich 4 kwartałów oraz liczba akcji w obrocie na koniec ostatniego kwartału;
${definicje(rynek)}
- "notowania": kurs i kapitalizacja z ostatniej sesji, kurs z sesji ok. 9 tygodni, 1 roku, 3 i 5 lat temu (zamknięcia skorygowane o splity i dywidendy), maksimum zamknięć z 52 tygodni oraz zmienność jako ADR % = średni DZIENNY zakres (najwyższy − najniższy kurs sesji) ÷ kurs, w %, z ostatnich 20 sesji (zwykle 1–5 %; NIE roczna zmienność ani odchylenie standardowe) ("adr_proc_teraz") i typowy dla ostatnich 5 lat ("adr_proc_typowy_5l"); gdy nie masz ADR, podaj ATR(14) ÷ kurs w % i napisz to w "zrodlo";
- "prognoza": konsensus analityków — zysk netto na następny rok obrotowy (mln) i średnioroczny wzrost EPS w 5 lat (%), ze źródłem i datą; brak konsensusu = null;
- każdy rok, kwartał i blok podaje "zrodlo" (dokument, okres, strona lub link).`,
            pola: `  "dane_finansowe": {
    "waluta": "${wal}",
    "przeliczenie": {"z_waluty": null, "kurs": null, "data": null},
    "nazwa": "pełna nazwa spółki", "sektor": "", "branza": ""${usa ? "" : `, "indeks": "WIG20 | mWIG40 | sWIG80 | brak"`},
    "lata": [{"koniec": "RRRR-MM-DD", ${rok}, "zrodlo": ""}],
    "kwartaly": [{"koniec": "RRRR-MM-DD", ${POLA_KW.map((k) => `"${k}": 0`).join(", ")}, "zrodlo": ""}],
    "ostatnie_12m": {"koniec": "RRRR-MM-DD", "dywidendy": 0, "skup_akcji": 0, "akcje_mln": 0},
    "notowania": {"data": "RRRR-MM-DD", ${POLA_NOT.map((k) => `"${k}": 0`).join(", ")}, "zrodlo": ""},
    "prognoza": {"zysk_netto_nastepny_rok": 0, "wzrost_eps_5l_proc": 0, "zrodlo": ""}
  }`,
        };
    }

    // liczba z odpowiedzi modelu: 1234.5, "1 234,5", "1,234.5", "12%" → liczba; reszta → null
    function liczba(v) {
        if (typeof v === "number") return Number.isFinite(v) ? v : null;
        if (typeof v !== "string") return null;
        let s = v.replace(/[\s %$]|zł|PLN|USD/g, "");
        if (!s || /^(null|brak|n\/?a|-|–)$/i.test(s)) return null;
        if (/,\d{1,2}$/.test(s) && !/\.\d/.test(s)) s = s.replace(/\./g, "").replace(",", ".");
        else s = s.replace(/,/g, "");
        const x = Number(s);
        return Number.isFinite(x) ? x : null;
    }
    const data = (v) => typeof v === "string" && /^\d{4}-\d{2}-\d{2}/.test(v.trim()) ? v.trim().slice(0, 10) : null;
    const txt = (v) => v == null ? "" : String(v);

    /** Ujednolicone dane jednego modelu (albo null, gdy odpowiedź nie ma "dane_finansowe" z latami). */
    function normalizuj(d) {
        const f = d && (d.dane_finansowe || d.dane);
        if (!f || typeof f !== "object") return null;
        const wiersze = (l, pola) => (Array.isArray(l) ? l : []).map((r) => {
            const o = { koniec: data(r && r.koniec), zrodlo: txt(r && r.zrodlo) };
            pola.forEach((k) => { o[k] = liczba(r && r[k]); });
            return o;
        }).filter((r) => r.koniec).sort((a, b) => a.koniec < b.koniec ? -1 : a.koniec > b.koniec ? 1 : 0);
        const lata = wiersze(f.lata, POLA_ROK.map(([k]) => k)), kwartaly = wiersze(f.kwartaly, POLA_KW);
        if (!lata.length) return null;
        const n = f.notowania || {}, p = f.prognoza || {}, l12 = f.ostatnie_12m || {}, pr = f.przeliczenie || {};
        const notowania = { data: data(n.data), zrodlo: txt(n.zrodlo) };
        POLA_NOT.forEach((k) => { notowania[k] = liczba(n[k]); });
        return {
            model: txt(d.model).trim(), waluta: txt(f.waluta) || null, przeliczenie: pr.z_waluty ? { z: txt(pr.z_waluty), kurs: liczba(pr.kurs), data: data(pr.data) } : null,
            nazwa: txt(f.nazwa).trim(), sektor: txt(f.sektor), branza: txt(f.branza), indeks: ["WIG20", "mWIG40", "sWIG80"].includes(txt(f.indeks).trim()) ? txt(f.indeks).trim() : null,
            lata, kwartaly, notowania,
            ostatnie_12m: { koniec: data(l12.koniec), dywidendy: liczba(l12.dywidendy), skup_akcji: liczba(l12.skup_akcji), akcje_mln: liczba(l12.akcje_mln) },
            prognoza: { zysk_netto_nastepny_rok: liczba(p.zysk_netto_nastepny_rok), wzrost_eps_5l_proc: liczba(p.wzrost_eps_5l_proc), zrodlo: txt(p.zrodlo) },
        };
    }

    const mediana = (l) => { const s = l.filter((x) => x != null).sort((a, b) => a - b), n = s.length; return !n ? null : n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
    const dni = (a, b) => Math.abs(SILNIK._dni(a, b));

    /** Łączy dane kilku modeli: każda liczba = mediana; okresy dopasowane po dacie końca (± 20 dni). Różnice > 5 % od mediany → `rozbieznosci`. */
    function agreguj(lista) {
        lista = lista.filter(Boolean);
        if (!lista.length) return null;
        if (lista.length === 1) return Object.assign({}, lista[0], { modele: [lista[0].model].filter(Boolean), rozbieznosci: [] });
        const rozb = [];
        const sprawdz = (gdzie, pole, wart, med) => {
            const z = wart.map((v, i) => [lista[i].model || "model " + (i + 1), v]).filter(([, v]) => v != null);
            // rozrzut między modelami (max − min) > 5 % mediany — przy dwóch modelach mediana leży pośrodku, więc liczy się różnica między nimi
            const v = z.map(([, x]) => x);
            if (med != null && v.length > 1 && Math.max(...v) - Math.min(...v) > ROZNICA * Math.max(Math.abs(med), 1e-9)) rozb.push({ gdzie, pole, wartosci: z, mediana: med });
        };
        const okresy = (klucz, pola) => {
            const daty = [];
            lista.forEach((d) => d[klucz].forEach((r) => { if (!daty.some((x) => dni(x, r.koniec) <= 20)) daty.push(r.koniec); }));
            return daty.sort().map((dt) => {
                const w = lista.map((d) => d[klucz].find((r) => dni(r.koniec, dt) <= 20) || null);
                const o = { koniec: dt, zrodlo: w.map((r, i) => r && r.zrodlo && `${lista[i].model ? lista[i].model + ": " : ""}${r.zrodlo}`).filter(Boolean).join(" · ") };
                pola.forEach((k) => { const v = w.map((r) => r ? r[k] : null); o[k] = mediana(v); sprawdz(dt, k, v, o[k]); });
                return o;
            });
        };
        const blok = (klucz, pola, sprawdzaj) => {
            const o = {};
            pola.forEach((k) => { const v = lista.map((d) => d[klucz][k]); o[k] = mediana(v); if (sprawdzaj) sprawdz(klucz, k, v, o[k]); });
            return o;
        };
        const pierwszy = (f) => lista.map(f).find((x) => x) || null;
        const zrodla = (f) => [...new Set(lista.map(f).filter(Boolean))].join(" · ");
        return {
            model: lista.map((d) => d.model).filter(Boolean).join(" + "), modele: lista.map((d) => d.model || "model"),
            waluta: pierwszy((d) => d.waluta), przeliczenie: pierwszy((d) => d.przeliczenie), nazwa: pierwszy((d) => d.nazwa), sektor: pierwszy((d) => d.sektor), branza: pierwszy((d) => d.branza), indeks: pierwszy((d) => d.indeks),
            lata: okresy("lata", POLA_ROK.map(([k]) => k)), kwartaly: okresy("kwartaly", POLA_KW),
            notowania: Object.assign(blok("notowania", POLA_NOT, true), { data: pierwszy((d) => d.notowania.data), zrodlo: zrodla((d) => d.notowania.zrodlo) }),
            ostatnie_12m: Object.assign(blok("ostatnie_12m", ["dywidendy", "skup_akcji", "akcje_mln"], false), { koniec: pierwszy((d) => d.ostatnie_12m.koniec) }),
            prognoza: Object.assign(blok("prognoza", ["zysk_netto_nastepny_rok", "wzrost_eps_5l_proc"], true), { zrodlo: zrodla((d) => d.prognoza.zrodlo) }),
            rozbieznosci: rozb,
        };
    }

    /** Kontrole spójności liczb od AI: [{s: "ok" | "uwaga", t}] — błąd przepisania zwykle psuje któreś z tych równań. */
    function kontrole(d) {
        const out = [], uw = (t) => out.push({ s: "uwaga", t }), L = d.lata, Q = d.kwartaly;
        const ile = (x, y) => x != null && y != null && Math.abs(x - y) > 0.03 * Math.max(Math.abs(x), Math.abs(y));
        if (L.length < 6) uw(`Tylko ${L.length} lat obrotowych — skaner i historia potrzebują 6 (5 przejść rok do roku).`);
        if (Q.length < 8) uw(`Tylko ${Q.length} kwartałów — sygnał „3–4 kwartały gorzej r/r” potrzebuje co najmniej 8.`);
        else if (Q.length < 24) out.push({ s: "ok", t: `${Q.length} kwartałów — wzrost 5-letni z lat obrotowych (z kwartałów potrzeba 24).` });
        for (let i = 1; i < L.length; i++) { const d0 = SILNIK._dni(L[i].koniec, L[i - 1].koniec); if (d0 < 330 || d0 > 400) uw(`Lata ${L[i - 1].koniec} → ${L[i].koniec} nie są kolejnymi latami obrotowymi.`); }
        let zgodne = 0, sprawdzone = 0;
        L.forEach((r) => {
            const kw = Q.filter((q) => SILNIK._dni(r.koniec, q.koniec) >= 0 && SILNIK._dni(r.koniec, q.koniec) < 330);
            if (kw.length === 4 && kw.every((q) => q.przychody != null) && r.przychody != null) {
                sprawdzone++;
                const s = kw.reduce((a, q) => a + q.przychody, 0);
                if (ile(s, r.przychody)) uw(`${r.koniec}: suma 4 kwartałów przychodów ${s.toFixed(0)} ≠ rok ${r.przychody.toFixed(0)} (> 3 %) — sprawdź, czy kwartały nie są narastające.`); else zgodne++;
            }
            if (r.ebit != null && r.przychody != null && r.ebit > r.przychody) uw(`${r.koniec}: EBIT większy niż przychody.`);
            if (r.aktywa != null && r.kapital_wlasny != null && r.zobowiazania_ogolem != null
                && Math.abs(r.aktywa - r.kapital_wlasny - r.zobowiazania_ogolem) > 0.05 * r.aktywa)
                uw(`${r.koniec}: aktywa ≠ zobowiązania + kapitał własny (różnica > 5 % — udziały mniejszości albo błąd przepisania).`);
            if (r.aktywa_obrotowe != null && r.aktywa != null && r.aktywa_obrotowe > r.aktywa) uw(`${r.koniec}: aktywa obrotowe większe niż aktywa razem.`);
            if (r.przychody != null && r.przychody < 0) uw(`${r.koniec}: ujemne przychody.`);
        });
        if (sprawdzone) out.push({ s: zgodne === sprawdzone ? "ok" : "uwaga", t: `Kwartały sumują się do roku: ${zgodne} z ${sprawdzone} lat.` });
        const n = d.notowania;
        if (n.cena != null && n.akcje_mln != null && n.kapitalizacja != null && Math.abs(n.cena * n.akcje_mln / n.kapitalizacja - 1) > 0.1)
            uw("Kapitalizacja różni się o ponad 10 % od kursu × liczby akcji (kilka klas akcji albo błąd).");
        if (n.maks_52_tyg != null && n.cena != null && n.cena > n.maks_52_tyg * 1.02) uw("Kurs wyższy niż maksimum z 52 tygodni.");
        if (n.adr_proc_teraz == null || n.adr_proc_typowy_5l == null) uw("Brak ADR / ATR — nie ocenię zmienności kursu.");
        else if (n.adr_proc_teraz > ADR_MAKS || n.adr_proc_typowy_5l > ADR_MAKS) uw(`ADR ponad ${ADR_MAKS} % — to wygląda na roczną zmienność, nie dzienny zakres; tak go policzyłem.`);
        const bez = L.filter((r) => !r.zrodlo).length;
        if (bez) uw(`${bez} lat bez podanego źródła — traktuj te liczby ostrożnie.`);
        (d.rozbieznosci || []).length && uw(`Modele różnią się o ponad 5 % w ${d.rozbieznosci.length} liczbach — wzięto medianę; sprawdź je w raporcie.`);
        return out;
    }

    /** Kurs z kilku punktów od AI zamiast tygodniowych notowań (ten sam kształt co SILNIK.kurs). Zmienność = ADR % → roczne
        odchylenie (Parkinson, nasze przybliżenie); „mediana” = typowy ADR z 5 lat. Stan rynku z naszych notowań indeksu. */
    function kursZAI(n, indeks, nazwa) {
        if (!n || n.cena == null) return null;
        // ADR > ADR_MAKS % to nie dzienny zakres, tylko roczna zmienność (GPT-6 podał MSFT 18 / 28,5 „annualizowane odchylenie”) → bierzemy wprost
        const roczneZ = n.adr_proc_teraz > ADR_MAKS || n.adr_proc_typowy_5l > ADR_MAKS;
        const zm = (x) => x != null && x > 0 ? n.cena / x - 1 : null, roczna = (a) => a != null && a > 0 ? (roczneZ ? a / 100 : a / 100 / ZAKRES_SIGMA * Math.sqrt(DNI_SESJI)) : null;
        const i = indeks ? SILNIK.stanRynku(((indeks.c) || []).filter((x) => x)) : null;
        return { r1: zm(n.cena_1_rok_temu), r3: zm(n.cena_3_lata_temu), r5: zm(n.cena_5_lat_temu),
            od_szczytu: n.maks_52_tyg ? Math.min(0, n.cena / n.maks_52_tyg - 1) : 0, spada: n.cena_9_tyg_temu != null && n.cena < n.cena_9_tyg_temu,
            zm: roczna(n.adr_proc_teraz), zm_med: roczna(n.adr_proc_typowy_5l), indeks: i ? nazwa : null, rynek: i, z_ai: true };
    }

    const kolejne4 = (Q, k) => {
        const w = Q.slice(-4);
        if (w.length < 4 || w.some((q) => q[k] == null)) return null;
        const d0 = SILNIK._dni(w[3].koniec, w[0].koniec);
        return d0 >= 240 && d0 <= 300 ? w.reduce((a, q) => a + q[k], 0) : null;
    };
    const x6 = (v) => v == null ? null : v * MLN;

    /** Karta spółki w formacie danych (hist.y / q / fin / ltm, m) z ujednoliconych (zagregowanych) danych AI + ocena metody.
        `meta` = {t, rynek, n, data, indeksy}. */
    function karta(d, meta) {
        const rynek = meta.rynek === "GPW" ? "GPW" : "USA", L = d.lata, Q = d.kwartaly, n = d.notowania, ost = L[L.length - 1];
        const y = L.map((r) => [r.koniec, x6(r.przychody), x6(r.zysk_netto), r.cfo != null && r.capex != null ? x6(r.cfo - Math.abs(r.capex)) : null, null,
            x6(r.ebit), x6(r.skup_akcji), x6(r.dywidendy), x6(r.akcje_mln)]);
        const q = Q.map((r) => [r.koniec, x6(r.przychody), x6(r.zysk_netto), null, null, x6(r.dlug_finansowy), x6(r.ebit)]);
        const fin = L.map((r) => [r.koniec, x6(r.cfo), r.capex == null ? null : x6(Math.abs(r.capex)), x6(r.aktywa), x6(r.kapital_wlasny), x6(r.aktywa_obrotowe),
            x6(r.zobowiazania_krotkoterminowe), x6(r.naleznosci), x6(r.gotowka),
            r.zobowiazania_ogolem != null ? x6(r.zobowiazania_ogolem) : r.aktywa != null && r.kapital_wlasny != null ? x6(r.aktywa - r.kapital_wlasny) : null]);
        const l12 = d.ostatnie_12m || {};
        const ltm = l12.koniec ? [l12.koniec, x6(kolejne4(Q, "przychody")), x6(kolejne4(Q, "ebit")), x6(l12.skup_akcji), x6(l12.dywidendy), x6(l12.akcje_mln)] : null;
        const akcje = n.akcje_mln != null ? n.akcje_mln * MLN : ost && ost.akcje_mln != null ? ost.akcje_mln * MLN : null;
        const mcap = n.kapitalizacja != null ? n.kapitalizacja * MLN : n.cena != null && akcje ? n.cena * akcje : null;
        const ni = kolejne4(Q, "zysk_netto"), op = kolejne4(Q, "ebit"), p = d.prognoza || {};
        const m = { mcap, price: n.cena, ni_ttm: ni != null ? ni * MLN : null, op_ttm: op != null ? op * MLN : null };
        if (p.zysk_netto_nastepny_rok > 0) m.zysk_prog = p.zysk_netto_nastepny_rok * MLN;
        if (rynek === "USA" && p.wzrost_eps_5l_proc != null) m.eps_next5 = p.wzrost_eps_5l_proc / 100;
        const k = { t: meta.t, n: (meta.n && meta.n !== meta.t ? meta.n : d.nazwa) || meta.t, sector: d.sektor || null, industry: d.branza || null, zrodlo: "AI", generated_at: meta.data || n.data || null,
            ai: { modele: d.modele || [d.model].filter(Boolean), data: meta.data || null, notowania: n, prognoza: p, przeliczenie: d.przeliczenie, waluta: d.waluta,
                rozbieznosci: d.rozbieznosci || [], kontrole: kontrole(d), zrodla_lat: L.map((r) => [r.koniec, r.zrodlo]), zrodla_kw: Q.map((r) => [r.koniec, r.zrodlo]) },
            m, hist: { y, q, fin, ltm } };
        if (rynek === "GPW") k.ind = d.indeks || null;
        const ni_ = SILNIK.indeksSpolki(k, rynek), ix = (meta.indeksy || {})[ni_];
        k.metoda = SILNIK.ocena(k, rynek, null, meta.indeksy || {}, kursZAI(n, ix, ni_));
        return k;
    }

    /** Karta z zapisanych odpowiedzi (fundamenta_przeglad_v1[ID].odp): odpowiedzi z "dane_finansowe" → agreguj → karta. Null bez danych. */
    function zOdpowiedzi(odp, meta, znajdz) {
        const dane = (odp || []).map((o) => { const d = znajdz(o.ai); const n = d ? normalizuj(d) : null; if (n && !n.model) n.model = o.model; return n; }).filter(Boolean);
        if (!dane.length) return null;
        const daty = (odp || []).map((o) => o.data).filter(Boolean).sort();
        return karta(agreguj(dane), Object.assign({ data: daty[daty.length - 1] || null }, meta));
    }

    // ---------- uzupełnianie braków w kartach z naszej listy (użytkownik, grudzień 2026: „jeżeli nie ma danych, to zaznaczyć … zapytać AI,
    // czy da radę to skądś wziąć”) — AI dopisuje TYLKO puste komórki; nasze dane są nadrzędne ----------
    // kolumny hist.y, które AI może uzupełnić: [indeks, pole w odpowiedzi, opis]
    const UZUP = [[1, "przychody", "przychody"], [5, "ebit", "EBIT"], [2, "zysk_netto", "zysk netto"], [6, "skup_akcji", "skup akcji"], [7, "dywidendy", "dywidendy"], [8, "akcje_mln", "liczba akcji"]];

    /** Znajduje JSON z polem "dane_finansowe" w odpowiedzi modelu (blok ```json albo surowy obiekt; ostatni pasujący). */
    function znajdzDane(tekst, czysty) {
        const t = String(tekst || ""), kand = [], re = /```(?:json)?\s*([\s\S]*?)```/g;
        let m;
        while ((m = re.exec(t))) kand.push(m[1]);
        for (let i = t.indexOf("{"); i >= 0; i = t.indexOf("{", i + 1)) {
            let gl = 0, nap = false, e = false, o = null;
            for (let j = i; j < t.length; j++) {
                const c = t[j];
                if (nap) { if (e) e = false; else if (c === "\\") e = true; else if (c === "\"") nap = false; continue; }
                if (c === "\"") nap = true; else if (c === "{") gl++; else if (c === "}" && --gl === 0) { o = t.slice(i, j + 1); break; }
            }
            if (o && o.includes("\"dane_finansowe\"")) { kand.push(o); i += o.length - 1; }
        }
        for (const x of kand.reverse()) { try { const d = JSON.parse(x.trim()); if (d && typeof d === "object" && d.dane_finansowe) return d; } catch { /* dalej */ } }
        const AI_ = wezel ? null : root.AI;
        return czysty || !AI_ || !AI_.oczysc ? null : znajdzDane(AI_.oczysc(t), true);
    }

    /** Czego brakuje w karcie: puste komórki w 6 ostatnich latach obrotowych i ile lat dopisać przed pierwszym (historia < 6 lat). */
    function braki(karta) {
        const y = (((karta || {}).hist || {}).y || []).filter((r) => r && r[1] != null), ost6 = y.slice(-6);
        const puste = [];
        ost6.forEach((r) => UZUP.forEach(([i, k, n]) => { if (r[i] == null) puste.push({ rok: r[0], k, n }); }));
        return { puste, wczesniej: Math.max(0, 6 - ost6.length), pierwszy: y.length ? y[0][0] : null, lata: ost6 };
    }

    /** Prompt o brakujące liczby (spółka z naszej listy). Podaje nasze wartości, żeby AI trzymało się tej samej definicji. */
    function promptUzupelnienia(karta, rynek) {
        const usa = rynek !== "GPW", wal = usa ? "USD" : "PLN", b = braki(karta), f = (v) => v == null ? "BRAK" : String(Math.round(v / 1e5) / 10);
        const nasze = b.lata.map((r) => `  ${r[0]}: ${UZUP.map(([i, , n]) => `${n} ${f(r[i])}`).join(", ")}`).join("\n");
        const zr = { ebit: (karta.m || {}).ebit_zr, przych: (karta.m || {}).przych_zr };
        return `Jesteś analitykiem finansowym. W moich danych spółki ${karta.n || karta.t} (ticker ${karta.t}, ${usa ? "giełda USA" : "GPW"}) brakuje kilku liczb. Uzupełnij TYLKO braki, przepisując je z raportów rocznych ${usa ? "(10-K / 20-F / 40-F z SEC EDGAR; dla lat przed debiutem — prospekt S-1 / F-1)" : "(raporty roczne, prospekt emisyjny; ewentualnie biznesradar.pl jako zestawienie)"}.

Moje dane (lata obrotowe, mln ${wal}; BRAK = brakuje):
${nasze || "  (brak lat obrotowych)"}
${b.wczesniej ? `\nPotrzebuję też ${b.wczesniej} ${b.wczesniej === 1 ? "roku" : "lat"} obrotowych PRZED ${b.pierwszy ? b.pierwszy.slice(0, 10) : "pierwszym rokiem powyżej"} (najstarszy pierwszy) — wszystkie pola.\n` : ""}
${definicje(rynek, zr)}

Zasady:
- przepisuj liczby z raportów, NIE szacuj, nie wyliczaj z marż ani z innych lat; czego nie ma w dokumencie, wpisz null;
- kwoty w MILIONACH ${wal}${usa ? "" : " (raporty GPW są zwykle w tysiącach zł — podziel przez 1000)"}; jeśli spółka raportuje w innej walucie — przelicz WSZYSTKIE lata jednym bieżącym kursem i podaj go w "przeliczenie" (u mnie tak samo);
- SPRAWDŹ SIĘ na moich liczbach: dla lat, które już mam, podaj też swoje wartości wszystkich pól. Jeśli Twoja liczba różni się od mojej o więcej niż 5 %, masz inną definicję albo jednostkę — znajdź w raporcie linię, która daje moją liczbę, i tej samej użyj dla brakujących lat (różnicę opisz w "uwagi");
- przy każdym roku "zrodlo" (dokument, strona lub link).

Odpowiedz WYŁĄCZNIE jednym obiektem JSON w jednym bloku kodu \`\`\`json … \`\`\` — bez żadnego tekstu przed blokiem ani po nim. JSON musi być poprawny według normy ISO/IEC 21778:2017 (= ECMA-404, RFC 8259) — sprawdź go przed wysłaniem tak, jakby czytał go JSON.parse: klucze i napisy w prostych cudzysłowach "…" (nie „…” ani '…'), BEZ przecinka po ostatnim elemencie obiektu lub tablicy, bez komentarzy, bez NaN / Infinity / undefined (brak wartości = null), liczby bez spacji, jednostek i znaku % (np. 12.5), cudzysłów wewnątrz tekstu jako \\", bez przełamania linii wewnątrz napisu; daty w formacie ISO 8601 (RRRR-MM-DD albo RRRR-MM).:
{
  "model": "nazwa i wersja modelu",
  "dane_finansowe": {
    "waluta": "${wal}",
    "przeliczenie": {"z_waluty": null, "kurs": null, "data": null},
    "lata": [{"koniec": "RRRR-MM-DD", ${UZUP.map(([, k]) => `"${k}": 0`).join(", ")}, "zrodlo": "", "uwagi": ""}]
  }
}

Przed wysłaniem sprawdź: (1) cała odpowiedź to JEDEN blok \`\`\`json, bez tekstu przed nim i po nim; (2) są wszystkie klucze z szablonu; (3) JSON przechodzi JSON.parse (bez przecinka przed } i ]); (4) komentarze, zastrzeżenia i dodatkowe uwagi są w polu "uwagi", nie poza JSON-em.`;
    }

    // mikro-prompt przy jednym wskaźniku (użytkownik, grudzień 2026: „przy każdym wskaźniku brakującym daj mikro prompt do sprawdzenia … np. Okta
    // nie ma EBIT”): pola hist.y, z których liczy się dany warunek metody; odpowiedź w tym samym formacie co uzupełnienia (dane_finansowe.lata)
    const MIKRO = { przychody: ["przychody", "akcje_mln"], ebit: ["ebit", "akcje_mln"], wyplaty: ["dywidendy", "skup_akcji", "akcje_mln"],
        reg_przychody: ["przychody"], reg_ebit: ["ebit"], dzwignia: ["przychody", "ebit"] };
    /** Czego brakuje dla warunku `klucz`: {pola, puste: [{rok, k, n}], wczesniej} (puste komórki w 6 ostatnich latach tylko tych pól). */
    function brakiMikro(karta, klucz) {
        const pola = MIKRO[klucz] || [], b = braki(karta);
        return { pola, puste: b.puste.filter((x) => pola.includes(x.k)), wczesniej: b.wczesniej, pierwszy: b.pierwszy, lata: b.lata };
    }
    /** Krótki prompt o liczby jednego warunku (ostatnie 6 lat + brakujące wcześniejsze). */
    function promptMikro(karta, rynek, klucz, nazwa) {
        const usa = rynek !== "GPW", wal = usa ? "USD" : "PLN", b = brakiMikro(karta, klucz), f = (v) => v == null ? "BRAK" : String(Math.round(v / 1e5) / 10);
        const kol = b.pola.map((k) => UZUP.find((u) => u[1] === k));
        const nasze = b.lata.map((r) => `  ${r[0]}: ${kol.map(([i, , n]) => `${n} ${f(r[i])}`).join(", ")}`).join("\n");
        const def = definicje(rynek, { ebit: (karta.m || {}).ebit_zr, przych: (karta.m || {}).przych_zr }).split("\n")
            .filter((l) => l.startsWith('- "koniec"') || b.pola.some((k) => l.startsWith(`- ${k}:`))).join("\n");
        return `Sprawdź jedną rzecz w raportach spółki ${karta.n || karta.t} (ticker ${karta.t}, ${usa ? "giełda USA" : "GPW"}): „${nazwa}”. Potrzebuję tylko: ${kol.map((x) => x[2]).join(", ")} za lata obrotowe — ${b.puste.length ? "uzupełnij BRAKI" : "sprawdź, czy moje liczby się zgadzają"}${b.wczesniej ? ` i dopisz ${b.wczesniej} ${b.wczesniej === 1 ? "rok" : "lata"} PRZED ${String(b.pierwszy || "").slice(0, 10)}` : ""}.

Moje liczby (mln ${wal}; BRAK = brakuje):
${nasze || "  (brak lat)"}

Definicje (takie same we wszystkich latach):
${def}
- źródło: ${usa ? "10-K / 20-F / 40-F z SEC EDGAR (lata przed debiutem: prospekt S-1 / F-1)" : "raporty roczne (ESPI / strona relacji inwestorskich), ewentualnie biznesradar.pl"}; przepisuj, NIE szacuj; czego nie ma, wpisz null;
- kwoty w MILIONACH ${wal}; podaj też lata, które już mam — jeśli Twoja liczba różni się o ponad 5 %, użyj linii raportu, która daje moją, i opisz to w "uwagi".

Odpowiedz WYŁĄCZNIE jednym obiektem JSON w jednym bloku kodu \`\`\`json — poprawnym według ISO/IEC 21778:2017 (= ECMA-404, RFC 8259): proste cudzysłowy, bez przecinka przed } i ], brak wartości = null, liczby bez spacji i jednostek, daty RRRR-MM-DD.

\`\`\`json
{"model": "nazwa i wersja modelu", "dane_finansowe": {"waluta": "${wal}", "przeliczenie": {"z_waluty": null, "kurs": null, "data": null}, "lata": [{"koniec": "RRRR-MM-DD", ${b.pola.map((k) => `"${k}": 0`).join(", ")}, "zrodlo": "dokument, strona lub link", "uwagi": null}]}, "uwagi": null}
\`\`\`

Przed wysłaniem sprawdź: (1) cała odpowiedź to JEDEN blok \`\`\`json, bez tekstu przed nim i po nim; (2) są wszystkie klucze z szablonu; (3) JSON przechodzi JSON.parse (bez przecinka przed } i ]); (4) komentarze są w polu "uwagi", nie poza JSON-em.`;
    }

    /** Karta z uzupełnionymi brakami: AI wypełnia TYLKO puste komórki hist.y (rok dopasowany ± 20 dni) i dopisuje lata sprzed pierwszego roku.
        Nasze wartości zostają; gdzie AI podało też naszą liczbę, sprawdzamy zgodność (> 5 % różnicy = uwaga). Metodę liczy SILNIK od nowa.
        `odp` = [{model, data, ai}], `ix` = notowania indeksów. Zwraca nową kartę (albo tę samą, gdy nic nie uzupełniono). */
    function uzupelnij(karta, rynek, odp, ix, rynekR1) {
        const dane = (odp || []).map((o) => { const d = znajdzDane(o.ai); const n = d ? normalizuj(Object.assign({}, d, { dane_finansowe: Object.assign({ notowania: {}, prognoza: {} }, d.dane_finansowe) })) : null; if (n && !n.model) n.model = o.model; return n; }).filter(Boolean);
        if (!dane.length) return karta;
        // uwagi modeli do lat (np. „moja liczba różni się, bo spółka zmieniła prezentację przychodów”) — pokazywane w ramce na karcie
        const uwagi = (odp || []).flatMap((o) => {
            const z = znajdzDane(o.ai), f = z && z.dane_finansowe, m = String(o.model || (z && z.model) || "").trim() || "model";
            return f && Array.isArray(f.lata) ? f.lata.filter((r) => r && r.uwagi && String(r.uwagi).trim()).map((r) => [String(r.koniec || ""), m, String(r.uwagi).trim()]) : [];
        });
        const d = agreguj(dane), k = JSON.parse(JSON.stringify(karta)), y = k.hist.y, wpisane = [], niezgodne = [];
        const pierwszy = y.length ? y[0][0] : null;
        d.lata.forEach((r) => {
            let w = y.find((x) => dni(x[0], r.koniec) <= 20);
            if (!w) {
                if (pierwszy && r.koniec >= pierwszy) return;           // dziury w środku historii nie dopisujemy jako nowych lat
                w = [r.koniec, null, null, null, null, null, null, null, null];
                y.push(w); y.sort((a, b) => a[0] < b[0] ? -1 : 1);
            }
            UZUP.forEach(([i, kl, n]) => {
                const v = r[kl] == null ? null : (kl === "akcje_mln" ? r[kl] * MLN : r[kl] * MLN);
                if (v == null) return;
                if (w[i] == null) { w[i] = v; wpisane.push([w[0], n]); }
                else if (Math.abs(v - w[i]) > ROZNICA * Math.max(Math.abs(w[i]), 1)) niezgodne.push([w[0], n, w[i], v]);
            });
        });
        if (!wpisane.length && !niezgodne.length && !uwagi.length) return karta;
        k.uzupelnienia_ai = { modele: d.modele || [d.model], wpisane, niezgodne, uwagi, zrodla: d.lata.map((r) => [r.koniec, r.zrodlo]), rozbieznosci: d.rozbieznosci || [] };
        if (wpisane.length) k.metoda = SILNIK.ocena(k, rynek, rynekR1, ix || {});
        return k;
    }

    const API = { MIKRO, brakiMikro, promptMikro, definicje, znajdzDane, braki, promptUzupelnienia, uzupelnij, UZUP, czescDane, normalizuj, agreguj, kontrole, kursZAI, karta, zOdpowiedzi, liczba, POLA_ROK, POLA_KW, POLA_NOT, ROZNICA };
    if (wezel) module.exports = API;
    else root.RAPORT = API;
})(typeof window !== "undefined" ? window : this);
