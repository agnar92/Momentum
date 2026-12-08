// Skaner awaryjny (AI) — gdy pobieranie danych przestanie działać (SEC, yfinance, biznesradar), te same kafelki co w skanerze przechodzi się
// promptami: AI tylko ZBIERA surowe liczby ze źródłami, a statusy liczy nasz silnik (RAPORT.karta → SILNIK.ocena, ten sam kod co metoda).
// Użytkownik, grudzień 2026: „alternatywa, która działa … bez bazowania na bibliotekach, które kiedyś wygasną … etapowo, jak idą kafelki,
// każdy kafelek osobny prompt bazujący na wcześniejszych danych”; start: AI samo szuka kandydatów; decyzja: AI podaje liczby, aplikacja liczy.
(function (root) {
    const wezel = typeof module !== "undefined" && module.exports;
    const RAPORT = wezel ? require("./raport.js") : root.RAPORT;
    const AI = wezel ? require("./ai.js") : root.AI;
    const M = wezel ? require("./metoda.js") : root.M;
    const SILNIK = wezel ? require("./silnik.js") : root.SILNIK;

    const st = (l, k) => ((l || []).find((c) => c.k === k) || {}).s;
    const wiersz = (o) => ({ wd: o.werdykt, wr: (o.lata || []).map((x) => x.przychody), h: (o.historia || []).map((c) => c.s), et: (o.wycena || {}).etykieta, sp: o.sygnaly });
    // Etapy = kafelki skanera (lejek + krótka lista). `pola` = o co pytamy AI; bez `pola` etap liczy się z danych zebranych wcześniej.
    const ETAPY = [
        { id: "przychody", n: "Przychody", o: "wzrost przychodów na akcję 5 lat", paczka: 20, pola: { lata: ["przychody", "akcje_mln"] }, test: (o) => st(o.skaner, "przychody") === "ok" },
        { id: "ebit", n: "+ EBIT", o: "wzrost EBIT na akcję 5 lat", paczka: 20, pola: { lata: ["ebit", "zysk_netto"] }, test: (o) => st(o.skaner, "ebit") === "ok" },
        { id: "kapitalizacja", n: "+ kapitalizacja", o: "kapitalizacja", paczka: 40, pola: { notowania: ["cena", "kapitalizacja", "akcje_mln"] }, test: (o) => st(o.skaner, "kapitalizacja") === "ok" },
        { id: "wyplaty", n: "+ wypłaty", o: "lata z dywidendą lub skupem akcji", paczka: 20, pola: { lata: ["dywidendy", "skup_akcji"], ostatnie_12m: ["dywidendy", "skup_akcji", "akcje_mln"] }, test: (o) => st(o.skaner, "wyplaty") === "ok" },
        { id: "regularny", n: "+ regularny wzrost", o: "przychody i EBIT rosły co najmniej 4 z 5 lat", test: (o) => st(o.historia, "reg_przychody") === "ok" && st(o.historia, "reg_ebit") === "ok" },
        { id: "spelnia", n: "Spełnia metodę", o: "kurs w długim trendzie, bez niepokojącego spadku", paczka: 25,
            pola: { notowania: ["cena", "cena_9_tyg_temu", "cena_1_rok_temu", "cena_3_lata_temu", "cena_5_lat_temu", "maks_52_tyg", "adr_proc_teraz", "adr_proc_typowy_5l"] }, test: (o) => o.werdykt === "spelnia" },
        { id: "rok_po_roku", n: "+ przychody rosły rok po roku (5 z 5 lat)", o: "krótka lista", test: (o) => M.krotka(wiersz(o)).rok_po_roku, krotka: true },
        { id: "dzwignia", n: "+ dźwignia operacyjna", o: "marża operacyjna rośnie", test: (o) => st(o.historia, "dzwignia") === "ok", krotka: true },
        { id: "wycena", n: "+ wycena co najmniej odpowiednia", o: "prognoza zysku i ostatnie kwartały", paczka: 10, krotka: true,
            pola: { prognoza: ["zysk_netto_nastepny_rok", "wzrost_eps_5l_proc"], kwartaly: ["przychody", "ebit", "zysk_netto"] }, test: (o) => M.krotka(wiersz(o)).wycena },
        { id: "sygnal", n: "+ brak sygnału sprzedaży", o: "krótka lista", test: (o) => !o.sygnaly, krotka: true },
    ];
    // Dwa kafelki skanera awaryjnego (użytkownik, grudzień 2026: „bez kafelków, daj po prostu metodę i krótką listę, te dwa”): jeden prompt
    // na paczkę spółek zbiera liczby WSZYSTKICH etapów grupy naraz; etapy zostają tylko do liczenia (i pokazania, na czym spółka odpadła).
    const iSp = ETAPY.findIndex((e) => e.id === "spelnia");
    const GRUPY = [
        { id: "metoda", n: "Spełnia metodę", etapy: ETAPY.slice(0, iSp + 1).filter((e) => e.pola).map((e) => e.id), od: 0, do: iSp, paczka: 10 },
        { id: "krotka", n: "Krótka lista", etapy: ETAPY.slice(iSp + 1).filter((e) => e.pola).map((e) => e.id), od: iSp + 1, do: ETAPY.length - 1, paczka: 10 },
    ];
    const grupa = (id) => GRUPY.find((g) => g.id === id);
    const norm = (t) => String(t || "").trim().toUpperCase().replace(/\.(US|WA|PL)$/, "").replace(/[./]/g, "-");
    const dni = (a, b) => Math.abs(SILNIK._dni(a, b));

    /** Odpowiedź AI: {model, etap, spolki: [{ticker, …}], zrodlo, data} albo null. */
    function czytaj(tekst) {
        const z = AI.znajdzJSON(tekst, false, "spolki");
        if (!z || !Array.isArray(z.dane.spolki)) return null;
        return { model: String(z.dane.model || "").trim(), etap: String(z.dane.etap || "").trim(), spolki: z.dane.spolki.filter((s) => s && typeof s === "object" && norm(s.ticker)), zrodlo: z.dane.zrodlo || "" };
    }

    /** Kandydaci z odpowiedzi etapu „start” + dopisane ręcznie: [{t, n, s, mc}] (bez powtórzeń, kolejność: kapitalizacja malejąco). */
    function kandydaci(stan) {
        const m = new Map();
        (stan.odp || []).filter((o) => o.etap === "start" || String(o.etap).startsWith(LISTA)).forEach((o) => {
            const c = czytaj(o.tekst);
            (c ? c.spolki : []).forEach((s) => { const t = norm(s.ticker); if (!m.has(t)) m.set(t, { t, n: String(s.nazwa || t), s: String(s.sektor || ""), mc: RAPORT.liczba(s.kapitalizacja_mln != null ? s.kapitalizacja_mln : (s.notowania || {}).kapitalizacja) }); });
        });
        (stan.baza || []).forEach((k) => { const t = norm(k.t); if (t && !m.has(t)) m.set(t, { t, n: String(k.n || t), s: String(k.s || ""), mc: k.mc == null ? null : +k.mc }); });
        (stan.reczne || []).forEach((t) => { t = norm(t); if (t && !m.has(t)) m.set(t, { t, n: t, s: "", mc: null }); });
        return [...m.values()].sort((a, b) => (b.mc || 0) - (a.mc || 0));
    }

    // kandydaci z ostatnich pobranych danych (lista.json / gpw.json zostają w repozytorium, nawet gdy pobieranie przestanie działać)
    const ZAKRES = { wszystkie: ["wszystkie spółki", () => true], skaner: ["przeszły ostatnio warunek przychodów", (r) => (r.sk || [])[0] === "ok"],
        metoda: ["spełniały ostatnio metodę", (r) => r.wd === "spelnia"], krotka: ["były ostatnio na krótkiej liście", (r) => !!r.kl] };
    /** Wiersze listy → [{t, n, s, mc (mln)}] według zakresu. */
    function zDanych(rows, zakres) {
        const f = (ZAKRES[zakres] || ZAKRES.wszystkie)[1];
        return (rows || []).filter((r) => r && r.t && f(r)).map((r) => ({ t: norm(r.t), n: r.n || r.t, s: r.s || "", mc: r.mc ? Math.round(r.mc / 1e6) : null }));
    }

    // Plik CSV ze skanera (użytkownik, grudzień 2026: „żebym mógł dodać CSV, a na tej podstawie zrobi prompt z listą tickerów, żeby AI miało łatwiejsze
    // zadanie”): eksport „Download CSV” z nasdaq.com/market-activity/stocks/screener (Symbol, Name, Market Cap, Sector…) albo inny CSV z kolumną tickera.
    // Plik czyta przeglądarka, nic nie jest wysyłane. Jak spolki.nasdaq_lista: tylko akcje zwykłe od progu kapitalizacji.
    const NIE_AKCJE = /\b(notes?|debentures?|bonds?|preferred|preference|warrants?|rights|tangible equity units?|corporate units?)\b/i;
    const ADR = /american depositary|\bADR\b/i;
    function wierszeCsv(tekst) {
        const w = [];
        let r = [], pole = "", cyt = false;
        const t = String(tekst || "").replace(/^\uFEFF/, ""), sep = (t.split("\n")[0].match(/;/g) || []).length > (t.split("\n")[0].match(/,/g) || []).length ? ";" : ",";
        for (let i = 0; i < t.length; i++) {
            const z = t[i];
            if (cyt) { if (z === '"' && t[i + 1] === '"') { pole += '"'; i++; } else if (z === '"') cyt = false; else pole += z; }
            else if (z === '"') cyt = true;
            else if (z === sep) { r.push(pole); pole = ""; }
            else if (z === "\n" || z === "\r") { if (z === "\r" && t[i + 1] === "\n") i++; r.push(pole); if (r.some((x) => x.trim())) w.push(r); r = []; pole = ""; }
            else pole += z;
        }
        r.push(pole); if (r.some((x) => x.trim())) w.push(r);
        return w;
    }
    // „$1,234.5B”, „3.2T”, „850M”, „12 345 678” → liczba w jednostkach waluty
    function kwota(v) {
        const m = String(v || "").replace(/[$\s\u00a0]/g, "").replace(/,(?=\d{3}(\D|$))/g, "").replace(",", ".").match(/^(-?\d+(?:\.\d+)?)([KMBT])?$/i);
        return m ? +m[1] * ({ K: 1e3, M: 1e6, B: 1e9, T: 1e12 }[(m[2] || "").toUpperCase()] || 1) : null;
    }
    /** CSV → {spolki: [{t, n, s, mc (mln)}], wszystkie, male, nie_akcje, bez_kap, kolumny} albo {blad}. */
    function zCsv(tekst, rynek) {
        const w = wierszeCsv(tekst);
        if (w.length < 2) return { blad: "Plik jest pusty albo to nie jest CSV." };
        const nag = w[0].map((x) => x.trim().toLowerCase()), kol = (...re) => nag.findIndex((x) => re.some((r) => r.test(x)));
        const iT = kol(/^symbol$/, /^ticker$/, /^symbol/, /ticker/), iN = kol(/^name$/, /^nazwa/, /company/, /name/), iM = kol(/market ?cap/, /kapitalizacja/), iS = kol(/^sector$/, /^sektor/);
        if (iT < 0) return { blad: "W pliku nie ma kolumny Symbol / Ticker." };
        const prog = SILNIK.PROGI[rynek].kapitalizacja, out = { spolki: [], wszystkie: 0, male: 0, nie_akcje: 0, bez_kap: 0, kolumny: { kapitalizacja: iM >= 0, sektor: iS >= 0 } };
        const byly = new Set();
        w.slice(1).forEach((r) => {
            const t = norm(r[iT]), n = iN >= 0 ? String(r[iN] || "").trim() : "";
            if (!t || /[\^ ]/.test(t) || byly.has(t)) return;
            byly.add(t); out.wszystkie++;
            if (NIE_AKCJE.test(n) && !ADR.test(n)) { out.nie_akcje++; return; }
            const mc = iM >= 0 ? kwota(r[iM]) : null;
            if (iM >= 0 && !(mc > 0)) { out.bez_kap++; return; }
            if (mc != null && mc < prog) { out.male++; return; }
            out.spolki.push({ t, n: n.replace(/\s+(Common Stock|Ordinary Shares|Class [A-C] Common Stock|Common Shares)\b.*$/i, "") || t, s: iS >= 0 ? String(r[iS] || "").trim() : "", mc: mc == null ? null : Math.round(mc / 1e6) });
        });
        if (!out.spolki.length) return Object.assign(out, { blad: `Z ${out.wszystkie} wierszy żaden nie przeszedł (za mała kapitalizacja: ${out.male}, nie akcje: ${out.nie_akcje}, bez kapitalizacji: ${out.bez_kap}).` });
        return out;
    }

    // scala wiersze okresów po dacie końca (± 20 dni): późniejsza odpowiedź nadpisuje tylko pola, które podała (null = „nie wiem”, nie kasuje liczby)
    function scalOkresy(cel, l) {
        (Array.isArray(l) ? l : []).forEach((r) => {
            if (!r || typeof r !== "object" || !/^\d{4}-\d{2}-\d{2}/.test(String(r.koniec || ""))) return;
            const k = String(r.koniec).slice(0, 10), w = cel.find((x) => dni(x.koniec, k) <= 20);
            const o = w || { koniec: k };
            Object.entries(r).forEach(([p, v]) => { if (p !== "koniec" && v != null && v !== "") o[p] = v; });
            if (!w) cel.push(o);
        });
    }
    const scalBlok = (cel, b) => { if (b && typeof b === "object") Object.entries(b).forEach(([p, v]) => { if (v != null && v !== "") cel[p] = v; }); };

    /** Dane spółki ze wszystkich odpowiedzi (od najstarszej): {surowe (format dane_finansowe), etapy: Set} . */
    /** Czy wpis spółki ma liczby etapu `e` (każda grupa pól z co najmniej jedną wartością). */
    function maDane(x, e) {
        const jest = (o, l) => o && l.some((p) => o[p] != null && o[p] !== "");
        return Object.entries(e.pola).every(([k, l]) => Array.isArray(x[k]) ? x[k].some((w) => jest(w, l)) : jest(x[k], l));
    }
    function zbierz(stan, t) {
        const s = { lata: [], kwartaly: [], notowania: {}, ostatnie_12m: {}, prognoza: {}, przeliczenie: null, nazwa: "", sektor: "" }, etapy = new Set(), modele = new Set();
        [...(stan.odp || [])].sort((a, b) => String(a.data).localeCompare(String(b.data))).forEach((o) => {
            if (o.etap === "start") return;
            const c = czytaj(o.tekst);
            const x = c && c.spolki.find((y) => norm(y.ticker) === t);
            if (!x) return;
            if (String(o.etap).startsWith(LISTA)) {
                // lista od AI: etap zaliczony tylko, gdy przy tej spółce są jego liczby (bez nich spółka czeka na paczkę kafelka)
                const i = ETAPY.findIndex((e) => e.id === o.etap.slice(LISTA.length));
                ETAPY.slice(0, i + 1).filter((e) => e.pola && maDane(x, e)).forEach((e) => etapy.add(e.id));
            } else if (grupa(o.etap)) grupa(o.etap).etapy.forEach((id) => etapy.add(id));
            else etapy.add(o.etap);
            if (o.model) modele.add(o.model);
            scalOkresy(s.lata, x.lata); scalOkresy(s.kwartaly, x.kwartaly);
            scalBlok(s.notowania, x.notowania); scalBlok(s.ostatnie_12m, x.ostatnie_12m); scalBlok(s.prognoza, x.prognoza);
            if (x.przeliczenie && x.przeliczenie.z_waluty) s.przeliczenie = x.przeliczenie;
            if (x.nazwa) s.nazwa = x.nazwa;
        });
        s.lata.sort((a, b) => a.koniec.localeCompare(b.koniec)); s.kwartaly.sort((a, b) => a.koniec.localeCompare(b.koniec));
        return { surowe: s, etapy, modele: [...modele] };
    }

    /** Karta spółki z zebranych liczb (format danych aplikacji + k.metoda z SILNIK) albo null, gdy nie ma jeszcze lat obrotowych. */
    function karta(stan, k, rynek, indeksy) {
        const z = zbierz(stan, k.t), n = RAPORT.normalizuj({ model: z.modele.join(" + "), dane_finansowe: z.surowe });
        if (!n) return { z, k: null };
        n.modele = z.modele;
        return { z, k: RAPORT.karta(n, { t: k.t, rynek, n: k.n, indeksy: indeksy || {} }) };
    }

    /** Przebieg spółki przez etapy: {etap: indeks etapu, na którym stoi, s: "czeka" | "odpada" | "przeszla", k (karta)}. */
    function przebieg(stan, k, rynek, indeksy) {
        const { z, k: kt } = karta(stan, k, rynek, indeksy);
        for (let i = 0; i < ETAPY.length; i++) {
            const e = ETAPY[i];
            if (e.pola && !z.etapy.has(e.id)) return { etap: i, s: "czeka", k: kt, etapy: z.etapy };
            if (!kt || !e.test(kt.metoda)) return { etap: i, s: "odpada", k: kt, etapy: z.etapy };
        }
        return { etap: ETAPY.length, s: "przeszla", k: kt, etapy: z.etapy };
    }

    /** Cały lejek: {kandydaci, wyniki: [{...kandydat, p: przebieg}], liczby: [ile doszło do etapu i], czeka: [ile czeka na dane etapu i]}. */
    function lejek(stan, rynek, indeksy) {
        const kand = kandydaci(stan), wyniki = kand.map((k) => Object.assign({}, k, { p: przebieg(stan, k, rynek, indeksy) }));
        const liczby = ETAPY.map((_, i) => wyniki.filter((w) => w.p.etap > i || (w.p.etap === i && w.p.s !== "czeka" && w.p.s !== "odpada")).length);
        const czeka = ETAPY.map((_, i) => wyniki.filter((w) => w.p.etap === i && w.p.s === "czeka").length);
        // kafelki grup: ile przeszło całą grupę, ile czeka na jej dane, ile odpadło po drodze
        const grupy = GRUPY.map((g) => ({ id: g.id, przeszlo: wyniki.filter((w) => w.p.etap > g.do).length,
            czeka: wyniki.filter((w) => w.p.s === "czeka" && w.p.etap >= g.od && w.p.etap <= g.do).length,
            odpadlo: wyniki.filter((w) => w.p.s === "odpada" && w.p.etap >= g.od && w.p.etap <= g.do).length }));
        return { kandydaci: kand, wyniki, liczby, czeka, grupy };
    }

    const MLN_WAL = (rynek) => rynek === "GPW" ? "PLN" : "USD";
    const ZRODLA = (rynek) => rynek === "GPW"
        ? "raporty roczne, półroczne i kwartalne spółek (ESPI / EBI, strona relacji inwestorskich); jako zestawienie raportów biznesradar.pl lub stooq.pl"
        : "raporty 10-K / 10-Q / 20-F / 40-F z SEC EDGAR (sec.gov) i strony relacji inwestorskich; jako zestawienie stockanalysis.com lub macrotrends.net";

    // Prompt „znajdź listę” dla kafelka (użytkownik, grudzień 2026: „daj prompt do kafelka spełnia metodę … żeby AI jak ChatGPT zwrócił mi listę”;
    // wcześniej skład S&P 500 — „bez sensu, to nie to samo”). AI szuka spółek spełniających WSZYSTKIE warunki do tego kafelka i podaje przy każdej
    // surowe liczby; aplikacja liczy statusy sama, więc spółka, która warunków nie spełnia, i tak odpadnie w lejku.
    const LISTA = "lista:";
    function warunki(id, rynek) {
        const p = SILNIK.PROGI[rynek], gpw = rynek === "GPW", proc = (x) => Math.round(x * 100) + " %";
        const W = {
            przychody: `przychody NA AKCJĘ rosły średnio co najmniej ${proc(p.przychody)} rocznie przez 5 lat (suma ostatnich 4 kwartałów vs 4 kwartały sprzed 5 lat, podzielone przez liczbę akcji)`,
            ebit: `EBIT (zysk operacyjny) NA AKCJĘ rósł średnio co najmniej ${proc(p.ebit)} rocznie przez 5 lat`,
            kapitalizacja: `kapitalizacja co najmniej ${gpw ? Math.round(p.kapitalizacja / 1e6) + " mln zł" : p.kapitalizacja / 1e9 + " mld USD"}`,
            wyplaty: gpw ? `dywidenda wypłacona w co najmniej ${p.lata_wyplat} z ostatnich 5 lat`
                : `dywidenda albo skup akcji własnych w co najmniej ${p.lata_wyplat} z ostatnich 5 lat (rok ze skupem liczy się tylko, gdy liczba akcji po nim nie wzrosła)`,
            regularny: "przychody i osobno EBIT rosły rok do roku w co najmniej 4 z ostatnich 5 lat obrotowych (bez straty operacyjnej w tym okresie)",
            spelnia: "kurs wyżej niż 3 lata i 5 lat temu, bez niepokojącego spadku w ostatnich tygodniach (spadek od szczytu 52 tygodni nie większy niż typowa roczna zmienność spółki)",
            rok_po_roku: "przychody rosły w KAŻDYM z ostatnich 5 lat",
            dzwignia: "marża operacyjna (EBIT ÷ przychody) teraz wyższa niż 5 lat temu",
            wycena: "prognozowany wzrost zysku co najmniej 0,8 × C/Z (C/Z = kapitalizacja ÷ prognozowany zysk netto na następny rok)",
            sygnal: "w co najmniej 2 z ostatnich 4 kwartałów przychody i EBIT rosły rok do roku (nie ma 3+ kwartałów spadku)",
        };
        const i = ETAPY.findIndex((e) => e.id === id);
        return ETAPY.slice(0, i + 1).map((e) => W[e.id]);
    }
    /** Pola danych potrzebne do kafelka `id` (suma pól etapów do niego włącznie). */
    function polaDo(id) {
        const i = ETAPY.findIndex((e) => e.id === id), w = {};
        ETAPY.slice(0, i + 1).forEach((e) => Object.entries(e.pola || {}).forEach(([k, l]) => { w[k] = [...new Set((w[k] || []).concat(l))]; }));
        return w;
    }
    function szablonPol(pola) {
        const rok = pola.lata ? `"lata": [{"koniec": "RRRR-MM-DD", ${pola.lata.map((p) => `"${p}": 0`).join(", ")}, "zrodlo": "dokument, okres"}]` : "";
        const blok = (k) => pola[k] ? `"${k}": {${k === "notowania" ? '"data": "RRRR-MM-DD", ' : k === "ostatnie_12m" ? '"koniec": "RRRR-MM-DD", ' : ""}${pola[k].map((p) => `"${p}": 0`).join(", ")}${k === "ostatnie_12m" ? "" : ', "zrodlo": "…"'}}` : "";
        const kw = pola.kwartaly ? `"kwartaly": [{"koniec": "RRRR-MM-DD", ${pola.kwartaly.map((p) => `"${p}": 0`).join(", ")}, "zrodlo": "…"}]` : "";
        return [rok, blok("ostatnie_12m"), blok("notowania"), kw, blok("prognoza")].filter(Boolean).join(", ");
    }
    // Bez skanera (użytkownik, grudzień 2026: „finviz nie działa … jak wskażesz jakiś skaner, to nie zadziała … jak ty byś wyszukał takie dane?”):
    // AI przegląda rynek KAWAŁKAMI (sektor × przedział kapitalizacji, ok. 50–150 spółek) i każdą spółkę sprawdza w jej rocznym rachunku wyników —
    // najpierw najtańszy filtr (przychody 5 lat), dopiero potem reszta. Odrzucone wraca jako "sprawdzone", więc następny prompt ich nie powtarza.
    const SEKTORY = [["", "wszystkie sektory"], ["Technology", "technologia"], ["Industrials", "przemysł"], ["Financial", "finanse (banki, ubezpieczenia, giełdy)"],
        ["Healthcare", "ochrona zdrowia"], ["Consumer Cyclical", "dobra cykliczne (handel, motoryzacja, hotele)"], ["Consumer Defensive", "dobra podstawowe"],
        ["Communication Services", "komunikacja i media"], ["Energy", "energia (ropa, gaz)"], ["Basic Materials", "surowce i chemia"], ["Real Estate", "nieruchomości"], ["Utilities", "użyteczność publiczna"]];
    const PRZEDZIALY = { USA: [["", "od 2 mld USD"], ["2-10", "2–10 mld USD"], ["10-50", "10–50 mld USD"], ["50-", "ponad 50 mld USD"]], GPW: [["", "cały WIG20 + mWIG40 + sWIG80"]] };
    function kawalek(rynek, sektor, przedzial) {
        const s = SEKTORY.find((x) => x[0] === (sektor || "")) || SEKTORY[0], k = (PRZEDZIALY[rynek] || []).find((x) => x[0] === (przedzial || "")) || PRZEDZIALY[rynek][0];
        return `${s[0] ? `sektor ${s[0]} (${s[1]})` : s[1]}, kapitalizacja ${k[1]}`;
    }
    /** Tickery, które AI już sprawdziło i odrzuciło (pole "sprawdzone" w odpowiedziach listy). */
    function sprawdzone(stan) {
        const m = new Set();
        (stan.odp || []).filter((o) => String(o.etap).startsWith(LISTA)).forEach((o) => {
            const z = AI.znajdzJSON(o.tekst, false, "spolki"), l = z && Array.isArray(z.dane.sprawdzone) ? z.dane.sprawdzone : [];
            l.forEach((x) => { const t = norm(typeof x === "string" ? x : x && x.ticker); if (t) m.add(t); });
        });
        return [...m];
    }
    /** Prompt: AI przegląda kawałek rynku i zwraca spółki spełniające warunki do kafelka `id`, z liczbami, którymi to sprawdziło.
     *  `pomin` = tickery, które już mamy albo AI już odrzuciło; `opcje` = {sektor, przedzial, ile}. */
    function promptLista(id, rynek, dzis, pomin, opcje) {
        const o = typeof opcje === "object" && opcje ? opcje : { ile: opcje };
        const gpw = rynek === "GPW", e = ETAPY.find((x) => x.id === id), wal = MLN_WAL(rynek), pola = polaDo(id), n = o.ile || 15, p = SILNIK.PROGI[rynek];
        const ws = warunki(id, rynek), proc = (x) => Math.round(x * 100);
        return `Jesteś analitykiem, który szuka spółek do mojego skanera akcji. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa) — spółki z WIG20, mWIG40 i sWIG80" : "USA — spółki z NYSE, Nasdaq i NYSE American"}.
Przeglądany kawałek rynku: ${kawalek(rynek, o.sektor, o.przedzial)}.

Zadanie: przejrzyj spółki z tego kawałka rynku i znajdź te, które spełniają WSZYSTKIE warunki poniżej (kafelek „${e.n.replace(/^\+ /, "")}” mojej metody). Każdą znalezioną spółkę podaj z liczbami z raportów, którymi to sprawdziłeś.

Warunki:
${ws.map((w, i) => `${i + 1}. ${w}`).join("\n")}

Jak pracować — bez skanerów giełdowych (często blokują boty), tylko strony z danymi spółek:
1. Ustal listę spółek tego kawałka rynku: ${gpw ? "skład indeksów WIG20, mWIG40 i sWIG80 (gpw.pl, stooq.pl, biznesradar.pl)" : "lista spółek sektora z kapitalizacją (np. stockanalysis.com/stocks/sector/…, companiesmarketcap.com, Wikipedia)"}. Przeglądaj je po kolei od największej w kawałku — nie wybieraj „znanych” spółek z artykułów i rankingów.
2. Dla każdej spółki otwórz jej ROCZNY rachunek wyników (stockanalysis.com/stocks/TICKER/financials/, macrotrends.net${gpw ? ", biznesradar.pl/raporty-finansowe-rachunek-zyskow-i-strat/…" : " albo 10-K w SEC EDGAR"}) i najpierw sprawdź najprostszy warunek: przychody rosły rok do roku w co najmniej 4 z ostatnich 5 lat i są dziś o co najmniej ${proc((1 + p.przychody) ** 5 - 1)} % wyższe niż 5 lat temu (≈ ${proc(p.przychody)} % rocznie). Nie spełnia → wpisz ją do "sprawdzone" z krótkim powodem i idź dalej.
3. Dopiero gdy przychody przechodzą, sprawdź EBIT (zysk operacyjny ≈ ${proc(p.ebit)} % rocznie, bez straty), liczbę akcji, dywidendy${gpw ? "" : " / skup"} i kurs. Spółkę, która przechodzi albo jest blisko progów, wpisz do "spolki" RAZEM z liczbami lat z szablonu — bez liczb nie wpisuj jej do "spolki".
4. Przejrzyj możliwie dużo spółek kawałka; w "spolki" do ${n} pozycji. Na końcu w "przejrzane" napisz, ile spółek kawałka przejrzałeś z ilu i na której skończyłeś — następnym razem zacznę od tego miejsca.
${pomin && pomin.length ? `5. Tych spółek już nie sprawdzaj (mam je albo już odpadły): ${pomin.join(", ")}.\n` : ""}
Zasady liczb:
- źródła: ${ZRODLA(rynek)}; przy każdym roku / bloku podaj "zrodlo";
- ostatnie 6 zamkniętych lat obrotowych, od najstarszego; kwoty w MILIONACH ${wal} (inna waluta raportu → jeden bieżący kurs w "przeliczenie");
- czego nie znajdziesz w dokumentach, wpisz null — nie szacuj; nie licz wskaźników za mnie, aplikacja sprawdzi progi sama.

${RAPORT.definicje(rynek)}

### Format odpowiedzi
${AI.ZASADY_JSON}

\`\`\`json
{
  "model": "nazwa i wersja modelu AI",
  "etap": "${LISTA}${id}",
  "kawalek": "${kawalek(rynek, o.sektor, o.przedzial)}",
  "przejrzane": {"ile": 0, "z_ilu": 0, "ostatnia": "TICKER", "zrodlo_listy": "skąd lista spółek kawałka"},
  "spolki": [{"ticker": "TICKER", "nazwa": "pełna nazwa", "sektor": "…", "kapitalizacja_mln": 0, ${szablonPol(pola)}, "przeliczenie": {"z_waluty": null, "kurs": null}, "uwagi": null}],
  "sprawdzone": [{"ticker": "TICKER", "powod": "dlaczego odpada, np. przychody spadły w 2023"}],
  "uwagi": null
}
\`\`\`

${AI.koniecJSON()}`;
    }

    // Zrzuty ekranu skanera (użytkownik, grudzień 2026: „może użyjemy stockanalysis.com … wkleję screenshoty do chata i on mi da listę”):
    // skaner otwiera użytkownik we własnej przeglądarce (strony blokują boty, nie ludzi), AI tylko PRZEPISUJE tabelę z obrazków — nic nie ocenia.
    function filtryZrzutu(rynek) {
        const p = SILNIK.PROGI[rynek], proc = (x) => Math.round(x * 100);
        return rynek === "GPW"
            ? [`kapitalizacja powyżej ${Math.round(p.kapitalizacja / 1e6)} mln zł`, `wzrost przychodów 5 lat (średniorocznie) powyżej ${proc(p.przychody)} %`, `wzrost zysku operacyjnego 5 lat powyżej ${proc(p.ebit)} % (albo zysku na akcję)`, "stopa dywidendy powyżej 0"]
            : [`Market Cap powyżej ${p.kapitalizacja / 1e9} B`, `Revenue Growth (5Y) powyżej ${proc(p.przychody)} %`, `Operating Income Growth (5Y) powyżej ${proc(p.ebit)} % — jeśli nie ma, EPS Growth (5Y)`,
                "Operating Margin powyżej 0", "dywidendy NIE filtruj (spółki ze skupem akcji też się liczą); jeśli jest Buyback Yield / Shareholder Yield, możesz dodać kolumnę"];
    }
    /** Prompt do zrzutów ekranu tabeli skanera: AI przepisuje spółki do formatu kandydatów (etap "start"). */
    function promptZrzuty(rynek, dzis, pomin) {
        return `Wklejam zrzuty ekranu tabeli ze skanera akcji (${rynek === "GPW" ? "GPW" : "USA"}). Dziś jest ${dzis}.

Zadanie: PRZEPISZ z obrazków wszystkie spółki z tabeli — nic więcej. Nie oceniaj ich, nie dodawaj spółek spoza zrzutów, nie usuwaj żadnej i nie wyszukuj nic w internecie.

Zasady:
- każdy wiersz tabeli = jeden wpis; ticker dokładnie jak na zrzucie (np. BRK.B, GOOGL);
- "kapitalizacja_mln" = kapitalizacja z tabeli w MILIONACH ${MLN_WAL(rynek)} (np. 12.5B → 12500, 850M → 850); nie ma jej na zrzucie → null;
- "nazwa" i "sektor" tak jak w tabeli (brak → null);
- jeśli wiersz jest ucięty albo nieczytelny, wpisz to, co widać, a resztę opisz w "uwagi" przy spółce;
- w "uwagi" na końcu napisz, ile zrzutów i ile wierszy przepisałeś oraz jakie filtry widać na zrzutach.
${pomin && pomin.length ? `- tych tickerów nie przepisuj (już je mam): ${pomin.join(", ")}.\n` : ""}
### Format odpowiedzi
${AI.ZASADY_JSON}

\`\`\`json
{
  "model": "nazwa i wersja modelu AI",
  "etap": "start",
  "zrodlo": "zrzuty ekranu skanera: nazwa strony, filtry widoczne na zrzutach",
  "spolki": [{"ticker": "TICKER", "nazwa": "pełna nazwa", "sektor": "…", "kapitalizacja_mln": 0, "uwagi": null}],
  "uwagi": null
}
\`\`\`

${AI.koniecJSON()}`;
    }

    /** Prompt etapu `id` dla paczki spółek `lista` = [{t, n, lata: [końce lat znane z poprzednich etapów]}]. */
    function promptEtapu(id, lista, rynek, dzis) {
        const g = grupa(id), wal = MLN_WAL(rynek);
        const e = g ? { n: g.n, o: g.id === "metoda" ? "wszystkie liczby potrzebne do sprawdzenia metody" : "liczby potrzebne do krótkiej listy", pola: polaGrupy(g) } : ETAPY.find((x) => x.id === id);
        const spolki = lista.map((x, i) => `${i + 1}. ${x.t} — ${x.n}${x.lata && x.lata.length ? ` (lata obrotowe kończą się: ${x.lata.join(", ")})` : ""}`).join("\n");
        const rok = e.pola.lata ? `"lata": [{"koniec": "RRRR-MM-DD", ${e.pola.lata.map((p) => `"${p}": 0`).join(", ")}, "zrodlo": "dokument, okres"}]` : "";
        const blok = (k) => e.pola[k] ? `"${k}": {${k === "notowania" ? '"data": "RRRR-MM-DD", ' : k === "ostatnie_12m" ? '"koniec": "RRRR-MM-DD", ' : ""}${e.pola[k].map((p) => `"${p}": 0`).join(", ")}${k === "ostatnie_12m" ? "" : ', "zrodlo": "…"'}}` : "";
        const kw = e.pola.kwartaly ? `"kwartaly": [{"koniec": "RRRR-MM-DD", ${e.pola.kwartaly.map((p) => `"${p}": 0`).join(", ")}, "zrodlo": "…"}]` : "";
        const pola = [rok, blok("ostatnie_12m"), blok("notowania"), kw, blok("prognoza")].filter(Boolean).join(", ");
        const co = g ? g.etapy.map((x, j) => `(${String.fromCharCode(97 + j)}) ${bezPocz(CO(wal)[x]).replace("te same lata obrotowe co podane przy spółce (albo ostatnie 6)", "dla tych samych lat co w (a)")}`).join(";\n") : bezPocz(CO(wal)[id]);
        return promptTekst(id, e, co, lista, rynek, dzis, wal, spolki, pola);
    }
    const CO = (WAL) => ({
            przychody: `dla każdej spółki ostatnie 6 zamkniętych lat obrotowych (od najstarszego): przychody i liczba akcji w obrocie na koniec roku`,
            ebit: `dla każdej spółki te same lata obrotowe co podane przy spółce (albo ostatnie 6): EBIT (zysk operacyjny) i zysk netto`,
            kapitalizacja: `dla każdej spółki kurs i kapitalizację z ostatniej sesji oraz liczbę akcji w obrocie (mln)`,
            wyplaty: `dla każdej spółki te same lata obrotowe co podane przy spółce (albo ostatnie 6): dywidendy wypłacone i skup akcji własnych (z rachunku przepływów pieniężnych); w "ostatnie_12m" to samo z ostatnich 4 kwartałów i liczba akcji na koniec ostatniego kwartału`,
            spelnia: `dla każdej spółki notowania: kurs z ostatniej sesji i zamknięcia z ok. 9 tygodni, 1 roku, 3 i 5 lat temu (skorygowane o splity i dywidendy), maksimum zamknięć z 52 tygodni oraz zmienność ADR % = średni dzienny zakres (najwyższy − najniższy kurs sesji) ÷ kurs, w %, z ostatnich 20 sesji ("adr_proc_teraz") i typowy dla ostatnich 5 lat ("adr_proc_typowy_5l"); gdy nie masz ADR, podaj ATR(14) ÷ kurs w % i napisz to w "zrodlo"`,
            wycena: `dla każdej spółki: (1) "prognoza" — zysk netto na następny rok obrotowy (mln ${WAL}) z najnowszych rekomendacji / konsensusu, skorygowany o prognozę zarządu, i średnioroczny wzrost zysku na akcję w 5 lat (%), ze źródłem i datą; bez cen docelowych; brak prognozy = null; (2) "kwartaly" — ostatnie 8 kwartałów (od najstarszego): przychody, EBIT i zysk netto za 3 miesiące (nie narastająco; Q4 = rok − 9 miesięcy)`,
    });
    const bezPocz = (t) => t.replace(/^dla każdej spółki:? /, "");
    function promptTekst(id, e, co, lista, rynek, dzis, wal, spolki, pola) {
        return `Jesteś analitykiem, który przepisuje liczby z raportów finansowych do mojego skanera akcji. Dziś jest ${dzis}. Etap: „${e.n.replace(/^\+ /, "")}” (${e.o}).

Zadanie — dla każdej spółki:
${co}.
Nie oceniaj spółek i nie licz wskaźników — moja aplikacja sama policzy wzrosty, progi i statusy z Twoich liczb. Potrzebuję tylko liczb z dokumentów.

Spółki (${lista.length}):
${spolki}

Zasady:
- źródła: ${ZRODLA(rynek)}; przy każdym roku / bloku podaj "zrodlo" (dokument i okres);
- kwoty w MILIONACH ${wal}; jeśli spółka raportuje w innej walucie, przelicz wszystkie kwoty jednym bieżącym kursem i podaj go w "przeliczenie" przy spółce;
- NIE szacuj i nie zaokrąglaj „na oko”; czego nie ma w dokumentach, wpisz null; spółki, której nie znajdziesz, nie pomijaj — wpisz ją z wartościami null i wyjaśnij w "uwagi" przy spółce;
- każda spółka z listy ma swój wpis, "ticker" dokładnie jak na liście.
${e.pola.lata ? "\n" + RAPORT.definicje(rynek) + "\n" : ""}
### Format odpowiedzi
${AI.ZASADY_JSON}

\`\`\`json
{
  "model": "nazwa i wersja modelu AI",
  "etap": "${id}",
  "spolki": [{"ticker": "TICKER", ${pola}, "przeliczenie": {"z_waluty": null, "kurs": null}, "uwagi": null}],
  "uwagi": null
}
\`\`\`

${AI.koniecJSON()}`;
    }

    function polaGrupy(g) {
        const w = {};
        g.etapy.forEach((id) => Object.entries(ETAPY.find((e) => e.id === id).pola).forEach(([k, l]) => { w[k] = [...new Set((w[k] || []).concat(l))]; }));
        return w;
    }

    /** Spółki czekające na dane etapu `i` albo grupy (id "metoda" / "krotka"; kolejność kandydatów) i paczka do promptu. */
    function paczka(lj, i) {
        const g = grupa(i), e = g || ETAPY[i];
        const czeka = lj.wyniki.filter((w) => w.p.s === "czeka" && (g ? w.p.etap >= g.od && w.p.etap <= g.do : w.p.etap === i));
        return { czeka, lista: czeka.slice(0, e.paczka || 20).map((w) => ({ t: w.t, n: w.n, lata: w.p.k ? w.p.k.hist.y.map((r) => r[0]) : [] })) };
    }

    /** Zapis odpowiedzi do stanu: rozpoznaje etap z pola "etap" (albo podany), zwraca {ok, etap, n, blad}. Ten sam model i etap z tymi samymi spółkami → zastępuje. */
    function dodaj(stan, tekst, etapDomyslny, data) {
        const c = czytaj(tekst);
        if (!c) return { ok: false, blad: "Nie znalazłem JSON-a z polem „spolki”." };
        const odrz = sprawdzone({ odp: [{ etap: LISTA, tekst }] });
        if (!c.spolki.length && !odrz.length) return { ok: false, blad: "Odpowiedź nie zawiera żadnej spółki" + (/"uwagi"\s*:\s*"([^"]+)"/.test(tekst) ? ` — model pisze: ${tekst.match(/"uwagi"\s*:\s*"([^"]+)"/)[1].slice(0, 300)}` : "") + "." };
        const znane = ["start", ...GRUPY.map((g) => g.id), ...ETAPY.map((e) => e.id), ...ETAPY.map((e) => LISTA + e.id)];
        const etap = znane.includes(c.etap) ? c.etap : etapDomyslny;
        if (!etap) return { ok: false, blad: "Nie wiem, którego etapu dotyczy odpowiedź (brak pola „etap”)." };
        const klucz = (x) => ((czytaj(x) || { spolki: [] }).spolki.map((s) => norm(s.ticker)).sort().join(",")) + "|" + sprawdzone({ odp: [{ etap: LISTA, tekst: x }] }).sort().join(",");
        const t = klucz(tekst);
        stan.odp = (stan.odp || []).filter((o) => !(o.etap === etap && o.model === c.model && klucz(o.tekst) === t));
        stan.odp.push({ etap, model: c.model || "model", data: data || new Date().toISOString().slice(0, 10), tekst });
        return { ok: true, etap, n: c.spolki.length, odrz: odrz.length };
    }

    const API = { ETAPY, GRUPY, LISTA, SEKTORY, PRZEDZIALY, sprawdzone, filtryZrzutu, promptZrzuty, warunki, polaDo, promptLista, ZAKRES, zDanych, zCsv, kwota, norm, czytaj, kandydaci, zbierz, karta, przebieg, lejek, promptEtapu, paczka, dodaj };
    if (wezel) module.exports = API;
    else root.AWA = API;
})(typeof window !== "undefined" ? window : this);
