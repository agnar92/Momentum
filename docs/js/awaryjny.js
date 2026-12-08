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
    const norm = (t) => String(t || "").trim().toUpperCase().replace(/\.(US|WA|PL)$/, "").replace(/\./g, "-");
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
        (stan.odp || []).filter((o) => o.etap === "start").forEach((o) => {
            const c = czytaj(o.tekst);
            (c ? c.spolki : []).forEach((s) => { const t = norm(s.ticker); if (!m.has(t)) m.set(t, { t, n: String(s.nazwa || t), s: String(s.sektor || ""), mc: RAPORT.liczba(s.kapitalizacja_mln) }); });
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
    function zbierz(stan, t) {
        const s = { lata: [], kwartaly: [], notowania: {}, ostatnie_12m: {}, prognoza: {}, przeliczenie: null, nazwa: "", sektor: "" }, etapy = new Set(), modele = new Set();
        [...(stan.odp || [])].sort((a, b) => String(a.data).localeCompare(String(b.data))).forEach((o) => {
            if (o.etap === "start") return;
            const c = czytaj(o.tekst);
            const x = c && c.spolki.find((y) => norm(y.ticker) === t);
            if (!x) return;
            etapy.add(o.etap); if (o.model) modele.add(o.model);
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
        return { kandydaci: kand, wyniki, liczby, czeka };
    }

    const MLN_WAL = (rynek) => rynek === "GPW" ? "PLN" : "USD";
    const ZRODLA = (rynek) => rynek === "GPW"
        ? "raporty roczne, półroczne i kwartalne spółek (ESPI / EBI, strona relacji inwestorskich); jako zestawienie raportów biznesradar.pl lub stooq.pl"
        : "raporty 10-K / 10-Q / 20-F / 40-F z SEC EDGAR (sec.gov) i strony relacji inwestorskich; jako zestawienie stockanalysis.com lub macrotrends.net";

    /** Prompt etapu „start”: AI samo szuka kandydatów skanerem w internecie. */
    const CZESCI_USA = { sp500: "S&P 500", sp400: "S&P MidCap 400" };
    function promptStart(rynek, dzis, czesc) {
        const gpw = rynek === "GPW", ind = CZESCI_USA[czesc] || CZESCI_USA.sp500;
        const zadanie = gpw
            ? `Wypisz WSZYSTKIE spółki z aktualnego składu indeksów WIG20, mWIG40 i sWIG80 (ok. 140 spółek) — skład z gpw.pl, gpwbenchmark.pl, stooq.pl albo biznesradar.pl; podaj, skąd i z jaką datą.`
            : `Wypisz WSZYSTKIE spółki z aktualnego składu indeksu ${ind} — skład z Wikipedii („List of ${ind} companies”), spglobal.com albo slickcharts.com; podaj, skąd i z jaką datą. Nie filtruj ich i nie szukaj skanerem — wzrosty i progi policzę sam z raportów w kolejnych etapach. Jedna klasa akcji na spółkę (np. GOOGL, bez GOOG). Kapitalizację podaj tylko, jeśli jest w źródle składu; inaczej null.
Lista jest długa — wypisz wszystkie pozycje bez skracania („…”); jeśli nie zmieścisz wszystkich, podaj pierwszą część alfabetycznie i napisz w "uwagi", na którym tickerze skończyłeś.`;
        return `Jesteś analitykiem, który zbiera dane do skanera akcji. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Zadanie: ${zadanie}

Nie oceniaj spółek i nie dodawaj opinii — potrzebuję tylko listy. Pusta lista jest bezużyteczna: skład indeksu jest publiczny, więc go wypisz. Ticker dokładnie jak na giełdzie${gpw ? " (np. PKO, CDR)" : " (np. AAPL, BRK-B)"}.

### Format odpowiedzi
${AI.ZASADY_JSON}

\`\`\`json
{
  "model": "nazwa i wersja modelu AI",
  "etap": "start",
  "zrodlo": "skaner / źródło składu indeksów, filtry, data",
  "spolki": [{"ticker": "TICKER", "nazwa": "pełna nazwa", "sektor": "…", "kapitalizacja_mln": null}],
  "uwagi": null
}
\`\`\`

${AI.koniecJSON()}`;
    }

    /** Prompt etapu `id` dla paczki spółek `lista` = [{t, n, lata: [końce lat znane z poprzednich etapów]}]. */
    function promptEtapu(id, lista, rynek, dzis) {
        const e = ETAPY.find((x) => x.id === id), wal = MLN_WAL(rynek);
        const spolki = lista.map((x, i) => `${i + 1}. ${x.t} — ${x.n}${x.lata && x.lata.length ? ` (lata obrotowe kończą się: ${x.lata.join(", ")})` : ""}`).join("\n");
        const rok = e.pola.lata ? `"lata": [{"koniec": "RRRR-MM-DD", ${e.pola.lata.map((p) => `"${p}": 0`).join(", ")}, "zrodlo": "dokument, okres"}]` : "";
        const blok = (k) => e.pola[k] ? `"${k}": {${k === "notowania" ? '"data": "RRRR-MM-DD", ' : k === "ostatnie_12m" ? '"koniec": "RRRR-MM-DD", ' : ""}${e.pola[k].map((p) => `"${p}": 0`).join(", ")}${k === "ostatnie_12m" ? "" : ', "zrodlo": "…"'}}` : "";
        const kw = e.pola.kwartaly ? `"kwartaly": [{"koniec": "RRRR-MM-DD", ${e.pola.kwartaly.map((p) => `"${p}": 0`).join(", ")}, "zrodlo": "…"}]` : "";
        const pola = [rok, blok("ostatnie_12m"), blok("notowania"), kw, blok("prognoza")].filter(Boolean).join(", ");
        const co = {
            przychody: `dla każdej spółki ostatnie 6 zamkniętych lat obrotowych (od najstarszego): przychody i liczba akcji w obrocie na koniec roku`,
            ebit: `dla każdej spółki te same lata obrotowe co podane przy spółce (albo ostatnie 6): EBIT (zysk operacyjny) i zysk netto`,
            kapitalizacja: `dla każdej spółki kurs i kapitalizację z ostatniej sesji oraz liczbę akcji w obrocie (mln)`,
            wyplaty: `dla każdej spółki te same lata obrotowe co podane przy spółce (albo ostatnie 6): dywidendy wypłacone i skup akcji własnych (z rachunku przepływów pieniężnych); w "ostatnie_12m" to samo z ostatnich 4 kwartałów i liczba akcji na koniec ostatniego kwartału`,
            spelnia: `dla każdej spółki notowania: kurs z ostatniej sesji i zamknięcia z ok. 9 tygodni, 1 roku, 3 i 5 lat temu (skorygowane o splity i dywidendy), maksimum zamknięć z 52 tygodni oraz zmienność ADR % = średni dzienny zakres (najwyższy − najniższy kurs sesji) ÷ kurs, w %, z ostatnich 20 sesji ("adr_proc_teraz") i typowy dla ostatnich 5 lat ("adr_proc_typowy_5l"); gdy nie masz ADR, podaj ATR(14) ÷ kurs w % i napisz to w "zrodlo"`,
            wycena: `dla każdej spółki: (1) "prognoza" — zysk netto na następny rok obrotowy (mln ${wal}) z najnowszych rekomendacji / konsensusu, skorygowany o prognozę zarządu, i średnioroczny wzrost zysku na akcję w 5 lat (%), ze źródłem i datą; bez cen docelowych; brak prognozy = null; (2) "kwartaly" — ostatnie 8 kwartałów (od najstarszego): przychody, EBIT i zysk netto za 3 miesiące (nie narastająco; Q4 = rok − 9 miesięcy)`,
        }[id];
        return `Jesteś analitykiem, który przepisuje liczby z raportów finansowych do mojego skanera akcji. Dziś jest ${dzis}. Etap: „${e.n.replace(/^\+ /, "")}” (${e.o}).

Zadanie: ${co}.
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

    /** Spółki czekające na dane etapu `i` (kolejność kandydatów) i paczka do promptu. */
    function paczka(lj, i) {
        const e = ETAPY[i], czeka = lj.wyniki.filter((w) => w.p.etap === i && w.p.s === "czeka");
        return { czeka, lista: czeka.slice(0, e.paczka || 20).map((w) => ({ t: w.t, n: w.n, lata: w.p.k ? w.p.k.hist.y.map((r) => r[0]) : [] })) };
    }

    /** Zapis odpowiedzi do stanu: rozpoznaje etap z pola "etap" (albo podany), zwraca {ok, etap, n, blad}. Ten sam model i etap z tymi samymi spółkami → zastępuje. */
    function dodaj(stan, tekst, etapDomyslny, data) {
        const c = czytaj(tekst);
        if (!c) return { ok: false, blad: "Nie znalazłem JSON-a z polem „spolki”." };
        if (!c.spolki.length) return { ok: false, blad: "Odpowiedź nie zawiera żadnej spółki" + (/"uwagi"\s*:\s*"([^"]+)"/.test(tekst) ? ` — model pisze: ${tekst.match(/"uwagi"\s*:\s*"([^"]+)"/)[1].slice(0, 300)}` : "") + "." };
        const etap = ["start", ...ETAPY.map((e) => e.id)].includes(c.etap) ? c.etap : etapDomyslny;
        if (!etap) return { ok: false, blad: "Nie wiem, którego etapu dotyczy odpowiedź (brak pola „etap”)." };
        const t = c.spolki.map((s) => norm(s.ticker)).sort().join(",");
        stan.odp = (stan.odp || []).filter((o) => !(o.etap === etap && o.model === c.model && (czytaj(o.tekst) || { spolki: [] }).spolki.map((s) => norm(s.ticker)).sort().join(",") === t));
        stan.odp.push({ etap, model: c.model || "model", data: data || new Date().toISOString().slice(0, 10), tekst });
        return { ok: true, etap, n: c.spolki.length };
    }

    const API = { ETAPY, ZAKRES, zDanych, CZESCI_USA, norm, czytaj, kandydaci, zbierz, karta, przebieg, lejek, promptStart, promptEtapu, paczka, dodaj };
    if (wezel) module.exports = API;
    else root.AWA = API;
})(typeof window !== "undefined" ? window : this);
