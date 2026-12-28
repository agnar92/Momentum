/* „Co kupić”: lista na rok i jedna spółka na miesiąc — same reguły, bez widoku (widok: kupic.js).
   Użytkownik, grudzień 2026: „raz w miesiącu potrzebuję z tej listy spółkę, którą opłaca się dokupić (nie przepłacać za bardzo) i tyle”.
   Wskazują liczby, AI może tylko zawetować. Projekt: PLAN_CO_KUPIC.md. W przeglądarce window.LISTA, w Node require(). */
"use strict";
(function (root) {
    const KEY = "fundamenta_lista_roczna_v1";
    const KANDYDATOW = 15, KAND_RYZYKO = 8, DUZA = 10e9, ZWROT = 0.10, DNI_DANYCH = 30, MIES_PRZEGLADU = 5;
    // część ryzykowna (użytkownik, grudzień 2026: „maksymalny zysk … dobre biznesy, które są hot … ale też mają duże ryzyko”)
    const RYZYKO = { wzrost: 0.15, ile: 30, udzial: 0.20 };
    const TANIO = ["bardzo_tanio", "atrakcyjnie", "odpowiednio"];
    const RYNKI = ["USA", "GPW"];
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const json = (t) => (typeof PRZ !== "undefined" ? PRZ : require("./przeglad.js")).znajdzJSON(t);
    const kopia = (x) => JSON.parse(JSON.stringify(x));
    const pusty = () => ({ wersja: 1, cykl: null, kto: {}, miesiace: {}, weta: {}, zakupy: [], kand: {} });
    const pelny = (s) => Object.assign(pusty(), s ? kopia(s) : {});
    const teraz = (dzis) => `${dzis}T${new Date().toISOString().slice(11)}`;   // do rozstrzygania między urządzeniami
    const rynekId = (id) => id.split(":")[0];
    const wiersz = (wiersze, id) => (((wiersze || {})[rynekId(id)] || {}).rows || []).find((r) => r.t === id.slice(id.indexOf(":") + 1)) || null;
    const dni = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
    const pr = (x) => (x * 100).toLocaleString("pl-PL", { maximumFractionDigits: 1 }) + "%";

    /** Rok listy: nowy zaczyna się 1 maja (po raportach rocznych). */
    const cykl = (dzis) => +dzis.slice(0, 4) - (+dzis.slice(5, 7) < MIES_PRZEGLADU ? 1 : 0);
    const wszystkie = (s) => Object.entries((s || {}).kto || {}).filter(([, x]) => !x.usun).map(([id, x]) => Object.assign({ id }, x));
    const aktywne = (s) => wszystkie(s).filter((x) => x.k !== "ryzyko");        // część stabilna
    const ryzykowne = (s) => wszystkie(s).filter((x) => x.k === "ryzyko");

    // ---------- raz w roku ----------
    /** Spółki z dobrym raportem rocznym, od najwyższej jakości (USA) / największej (GPW); z kilku klas akcji zostaje największa. */
    function filtr(rows, rynek) {
        const nazwy = new Set();
        const l = (rows || []).filter((r) => r.ro && r.ro.s === "ok").sort((a, b) => (b.mc || 0) - (a.mc || 0))
            .filter((r) => !nazwy.has(r.n) && nazwy.add(r.n));
        return rynek === "USA" ? l.sort((a, b) => (b.ro.jp || 0) - (a.ro.jp || 0)) : l;
    }
    const doAI = (rows, rynek) => rynek === "USA" ? filtr(rows, rynek).filter((r) => r.mc >= DUZA) : filtr(rows, rynek);

    /** Koszyk ryzykowny: biznes nie słaby (raport roczny inny niż „sprawdź”), przychody na akcję ≥ 15 % rocznie, EBIT rośnie, kurs z 6 miesięcy na plusie;
        najmocniejsze pierwsze. Flagi nie odcinają — trafiają do promptu. Test 2022–2025: średnio +23 % po roku wobec +14 % w części stabilnej. */
    function koszyk(rows) {
        const nazwy = new Set();
        return (rows || []).filter((r) => { const w = (r.ro || {}).w || []; return r.ro && ["ok", "nie_dokupuj"].includes(r.ro.s) && ok(w[0]) && w[0] >= RYZYKO.wzrost && ok(w[1]) && w[1] > 0 && ok(r.r6) && r.r6 > 0; })
            .sort((a, b) => b.r6 - a.r6 || (b.mc || 0) - (a.mc || 0)).filter((r) => !nazwy.has(r.n) && nazwy.add(r.n)).slice(0, RYZYKO.ile);
    }

    /** Dodaje spółkę do listy z migawką z dnia wyboru (do porównania po roku). opis.k = "ryzyko" → część ryzykowna. */
    function zmienListe(stan, id, opis, wiersze, dzis) {
        const s = pelny(stan), r = wiersz(wiersze, id), rynek = rynekId(id);
        if (!r) throw new Error("Tej spółki nie ma w danych.");
        const ryz = (opis || {}).k === "ryzyko", byla = s.kto[id];
        if (byla && !byla.usun && (byla.k === "ryzyko") !== ryz) throw new Error(`Ta spółka jest już w części ${ryz ? "stabilnej" : "ryzykownej"}. Najpierw ją stamtąd usuń.`);
        if (ryz && !koszyk(wiersze[rynek].rows).some((x) => x.t === r.t)) throw new Error("Tej spółki nie ma teraz w koszyku ryzykownym.");
        if (!ryz && (r.ro || {}).s !== "ok") throw new Error("Ta spółka nie ma teraz dobrego raportu rocznego, więc nie można jej dodać.");
        const ro = r.ro || {};
        s.kto[id] = { t: r.t, market: rynek, n: r.n, r: ro.r || null, jp: ok(ro.jp) ? ro.jp : null, jp0: ok(ro.jp) ? ro.jp : null, f: ro.f || [], kurs: r.cena, wycena: cena(r, rynek).tekst,
            powod: String((opis || {}).powod || ""), zlamie: String((opis || {}).zlamie || ""), data: dzis, st: "ok", zm: teraz(dzis) };
        if (ryz) s.kto[id].k = "ryzyko";
        else if (s.cykl == null) s.cykl = cykl(dzis);
        return s;
    }
    function usun(stan, id, dzis) {
        const s = pelny(stan);
        if (s.kto[id]) Object.assign(s.kto[id], { usun: true, zm: teraz(dzis) });
        return s;
    }

    // ---------- raz w miesiącu ----------
    /** Czy cena jest rozsądna. `w` — im więcej, tym lepsza wycena (tylko w obrębie rynku). */
    function cena(r, rynek) {
        if (rynek === "USA") {
            if (!ok(r.oz)) return { ok: false, w: -9, kod: "bez_wyceny", tekst: "nie da się wycenić z raportów" };
            return { ok: r.oz >= ZWROT, w: r.oz, kod: r.oz >= ZWROT ? "ok" : "drogo", tekst: `oczekiwany zwrot ${pr(r.oz)} rocznie (potrzeba ${pr(ZWROT)})` };
        }
        if (!r.et) return { ok: false, w: -9, kod: "bez_wyceny", tekst: "nie da się wycenić z raportów" };
        const dobra = TANIO.includes(r.et);
        return { ok: dobra, w: ok(r.wz) && r.cz > 0 ? r.wz * 100 / r.cz : 0, kod: dobra ? "ok" : "drogo",
            tekst: `C/Z ${ok(r.cz) ? r.cz.toLocaleString("pl-PL", { maximumFractionDigits: 1 }) : "–"} przy wzroście zysku ${ok(r.wz) ? pr(r.wz) : "–"}: ${r.et.replace("_", " ")}` };
    }
    /** Wartość pozycji w zł; bez kursu w danych — po cenie zakupu. */
    function wartosc(p, wiersze, usdpln) {
        const rynek = p.market || "USA", r = wiersz(wiersze, rynek + ":" + p.t), k = r && ok(r.cena) ? r.cena : +(p.cost || 0);
        return (+p.shares || 0) * k * (rynek === "GPW" ? 1 : usdpln || 4);   // 4 zł: awaryjnie, służy tylko do kolejności
    }
    const STATUS = { nie_dokupuj: "po przeglądzie rocznym: trzymaj, nie dokupuj", sprawdz: "po przeglądzie rocznym: sprawdź, czy sprzedać" };

    const swieze = (wiersze, m, dzis) => { const d = (wiersze || {})[m]; return !!(d && d.data && (d.rows || []).length && dni(d.data, dzis) <= DNI_DANYCH); };
    /** Część ryzykowna: stan każdej spółki i udział w akcjach z portfela. Słabnący kurs to ostrzeżenie, nie nakaz sprzedaży:
        w teście automatyczne wyjście obniżało średni zysk z 23 do 15 %, choć zmniejszało liczbę dużych strat. */
    function ryzyko({ stan, wiersze, portfel, usdpln, dzis }) {
        const poz = (portfel || {}).pozycje || [], suma = poz.reduce((a, p) => a + wartosc(p, wiersze, usdpln), 0);
        const pozycje = ryzykowne(stan).map((x) => {
            const r = wiersz(wiersze, x.id), moja = poz.find((p) => p.t === x.t && (p.market || "USA") === x.market);
            const w = (kod, tekst) => Object.assign({}, x, { r, wartosc: moja ? Math.round(wartosc(moja, wiersze, usdpln)) : 0, kod, tekst });
            if (!swieze(wiersze, x.market, dzis)) return w("stare", `dane ${x.market} są starsze niż ${DNI_DANYCH} dni albo się nie wczytały`);
            if (!r) return w("brak", "brak danych: sprawdź, czy spółka nie została przejęta");
            if ((r.ro || {}).s === "sprawdz") return w("zly_raport", "raport roczny wyraźnie się pogorszył: sprawdź, czy sprzedać");
            if (!ok(r.r6)) return w("brak", "brak kursu z 6 miesięcy");
            return r.r6 > 0 ? w("dziala", `kurs +${pr(r.r6)} w 6 miesięcy`) : w("slabnie", `kurs ${pr(r.r6)} w 6 miesięcy: nie dokupuj i sprawdź, czy powód zakupu nadal działa`);
        });
        return { pozycje, udzial: suma > 0 ? pozycje.reduce((a, p) => a + p.wartosc, 0) / suma : null };
    }

    /** Spółka miesiąca. powod: null (jest wybór) | "etf" | "zamkniety" | "lista" (pusta) | "stare" (dane nieaktualne). */
    function miesiac({ stan, wiersze, portfel, usdpln, dzis }) {
        const l = aktywne(stan), mies = dzis.slice(0, 7), weta = ((stan || {}).weta || {})[mies] || {};
        if (!l.length) return { wybor: null, reszta: [], powod: "lista" };
        const poz = ((portfel || {}).pozycje || []), naRynku = { USA: 0, GPW: 0 };
        poz.forEach((p) => { naRynku[p.market || "USA"] += wartosc(p, wiersze, usdpln); });
        const w = l.map((x) => {
            const r = wiersz(wiersze, x.id), moja = poz.find((p) => p.t === x.t && (p.market || "USA") === x.market);
            const c = r ? cena(r, x.market) : null, b = Object.assign({}, x, { r, cena: c, wartosc: moja ? Math.round(wartosc(moja, wiersze, usdpln)) : 0, ok: false });
            if (!swieze(wiersze, x.market, dzis)) return Object.assign(b, { kod: "stare", tekst: `dane ${x.market} są starsze niż ${DNI_DANYCH} dni albo się nie wczytały` });
            if (!r) return Object.assign(b, { kod: "brak", tekst: "brak danych: sprawdź, czy spółka nie została przejęta" });
            if (STATUS[x.st]) return Object.assign(b, { kod: "status", tekst: STATUS[x.st] });
            if (weta[x.id] != null) return Object.assign(b, { kod: "weto", tekst: `wstrzymana w tym miesiącu: ${weta[x.id] || "bez podanego powodu"}` });
            if (!c.ok) return Object.assign(b, { kod: c.kod, tekst: c.tekst });
            return Object.assign(b, { ok: true, kod: "kolejna", tekst: c.tekst });
        });
        // najmniej w portfelu → rynek z mniejszą kwotą → USA → lepsza wycena
        const klucz = (x) => [x.wartosc, Math.round(naRynku[x.market]), RYNKI.indexOf(x.market), -x.cena.w];
        const dobre = w.filter((x) => x.ok).sort((a, b) => { const p = klucz(a), q = klucz(b), i = p.findIndex((v, j) => v !== q[j]); return i < 0 ? 0 : p[i] - q[i]; });
        const inne = w.filter((x) => !x.ok), zamkniety = ((stan || {}).miesiace || {})[mies];
        if (zamkniety) return { wybor: null, reszta: dobre.concat(inne), powod: "zamkniety", zamkniety };
        if (!dobre.length) return { wybor: null, reszta: inne, powod: inne.every((x) => x.kod === "stare") ? "stare" : "etf" };
        return { wybor: dobre[0], reszta: dobre.slice(1).concat(inne), powod: null };
    }
    function wstrzymaj(stan, id, powod, dzis) {
        const s = pelny(stan), m = dzis.slice(0, 7);
        s.weta[m] = Object.assign({}, s.weta[m], { [id]: String(powod || "") });
        return s;
    }
    function pomin(stan, dzis) {
        const s = pelny(stan);
        s.miesiace[dzis.slice(0, 7)] = { s: "pominiety", data: dzis };
        return s;
    }
    /** Cofa pominięcie miesiąca (bez id) albo wstrzymanie spółki (z id). */
    function cofnij(stan, dzis, id) {
        const s = pelny(stan), m = dzis.slice(0, 7);
        if (id) { if (s.weta[m]) delete s.weta[m][id]; } else if ((s.miesiace[m] || {}).s === "pominiety") delete s.miesiace[m];
        return s;
    }
    /** Zakup: {stan, portfel} po dopisaniu akcji (średnia cena ważona liczbą akcji). */
    function kup(stan, portfel, id, shares, cenaZak, dzis) {
        if (!(shares > 0) || !(cenaZak > 0)) throw new Error("Podaj liczbę akcji i cenę większe od zera.");
        const s = pelny(stan), pf = Object.assign({ pozycje: [] }, portfel ? kopia(portfel) : {}), x = s.kto[id] || {}, market = rynekId(id), t = id.slice(id.indexOf(":") + 1);
        const p = pf.pozycje.find((q) => q.t === t && (q.market || "USA") === market);
        if (p) {
            const n = +p.shares || 0;
            p.cost = n > 0 && +p.cost > 0 ? (n * p.cost + shares * cenaZak) / (n + shares) : cenaZak;
            p.shares = n + shares;
        } else pf.pozycje.push({ t, market, shares, cost: cenaZak, thesis: x.powod || "", added: dzis });
        s.zakupy.push({ uid: teraz(dzis) + ":" + id, id, data: dzis, shares, cena: cenaZak, ...(x.k === "ryzyko" ? { k: "ryzyko" } : {}) });
        if (x.k !== "ryzyko") s.miesiace[dzis.slice(0, 7)] = { s: "kupione", id, data: dzis };
        return { stan: s, portfel: pf };
    }

    // ---------- po roku ----------
    function swiatlo(x, r) {
        const ro = r && r.ro;
        if (!ro || !ro.r || ro.s === "brak" || (x.r && ro.r <= x.r)) return "czeka";
        if ((ro.f || []).some((f) => !(x.f || []).includes(f))) return "sprawdz";
        return ro.s;
    }
    /** Przegląd: w maju wszystkie spółki, później tylko te, których raport był spóźniony i właśnie przyszedł. */
    function przeglad(stan, wiersze, dzis) {
        const l = aktywne(stan), caly = !!l.length && stan.cykl != null && cykl(dzis) > stan.cykl;
        const pozycje = l.map((x) => { const r = wiersz(wiersze, x.id); return Object.assign({}, x, { wiersz: r, ro: r && r.ro, swiatlo: swiatlo(x, r) }); })
            .filter((x) => caly || (x.czeka && x.swiatlo !== "czeka"));
        return { potrzebny: pozycje.length > 0, caly, pozycje };
    }
    function zatwierdzPrzeglad(stan, wiersze, dzis) {
        const s = pelny(stan), p = przeglad(s, wiersze, dzis);
        p.pozycje.forEach((x) => {
            const k = s.kto[x.id];
            k.zm = teraz(dzis);
            if (x.swiatlo === "czeka") { k.czeka = true; return; }
            Object.assign(k, { st: x.swiatlo, r: x.ro.r, jp: ok(x.ro.jp) ? x.ro.jp : null, f: x.ro.f || [], czeka: false });
        });
        if (p.caly) s.cykl = cykl(dzis);
        return s;
    }
    /** Zakupy z listy wobec S&P 500 od tych samych dni (bez dywidend i zmian kursu dolara), ważone kwotą w zł; czesc = "ryzyko" albo domyślnie stabilna. */
    function wynik(stan, wiersze, sp, usdpln, czesc) {
        const d = (sp || {}).d || [], c = (sp || {}).c || [];
        let kw = 0, moje = 0, ind = 0, n = 0;
        ((stan || {}).zakupy || []).filter((z) => (z.k || "") === (czesc || "")).forEach((z) => {
            const r = wiersz(wiersze, z.id);
            let i = -1;
            d.forEach((x, j) => { if (x <= z.data) i = j; });
            if (!r || !ok(r.cena) || i < 0) return;
            const k = z.shares * z.cena * (rynekId(z.id) === "GPW" ? 1 : usdpln || 4);
            kw += k; moje += k * (r.cena / z.cena - 1); ind += k * (c[c.length - 1] / c[i] - 1); n++;
        });
        return n ? { moje: moje / kw, sp: ind / kw, n } : null;
    }

    // ---------- AI ----------
    function promptRoczny(rows, rynek, dzis) {
        const gpw = rynek === "GPW", f = (x) => ok(x) ? pr(x) : "brak";
        const l = rows.map((r, i) => `${i + 1}. ${r.t} — ${r.n} (${[r.s, r.i].filter(Boolean).join(", ") || "branża nieznana"}): ${ok((r.ro || {}).jp) ? `jakość ${Math.round(r.ro.jp)}/100, ` : ""}raport roczny za okres do ${(r.ro || {}).r || "?"}, wzrost przychodów na akcję ${f(((r.ro || {}).w || [])[0])} i zysku operacyjnego ${f(((r.ro || {}).w || [])[1])} rocznie z 5 lat`).join("\n");
        return `Jesteś doświadczonym analitykiem. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Szukam świetnych firm z przyszłością, żeby mieć jak najlepsze spółki przez jak najwięcej czasu i dokupować je po trochu. Nie szukam ani „wzrostowych” za każdą cenę, ani „tanich”: liczy się jakość biznesu. Poniższe spółki przeszły już filtr liczbowy z raportów rocznych. Wybierz z nich do ${KANDYDATOW} najlepszych biznesów na najbliższe 10 lat i ułóż od najlepszego. Jeśli mniej zasługuje na wybór, podaj mniej.

SPÓŁKI:
${l}

Najpierw przejrzyj całą listę i wybierz najmocniejsze firmy, a potem każdą z nich sprawdź w internecie (${gpw ? "ostatni raport roczny, raporty ESPI, komentarze zarządu" : "ostatni 10-K, komentarze zarządu"}, wiadomości z ostatnich miesięcy) i oceń:
1. przyszłość: wyobraź sobie firmę za 10 lat; z czego będzie rosła, czy jej rynek się powiększa i czy nowa technologia (np. AI) jej pomaga, czy ją zastępuje;
2. przewagę konkurencyjną: co konkretnie nie pozwala konkurentom odebrać jej klientów i marży;
3. czy dobre wyniki to stała cecha biznesu, czy szczyt cyklu lub jednorazowa koniunktura; firm na szczycie cyklu nie wybieraj;
4. branżę i sentyment: czy sektor rośnie; popularność sektora sama w sobie nie jest zaletą, bo często oznacza wysoką cenę;
5. wiarygodność raportu rocznego: zdarzenia jednorazowe, zmiany zasad księgowania, zastrzeżenia audytora, zysk bez gotówki;
6. największe ryzyko i zdarzenie, po którym należałoby przestać dokupować.

ZASADY:
- Wybieraj tylko spółki z listy, "ticker" dokładnie jak na liście. Najwyżej 3 z tej samej branży.
- Nie podawaj cen docelowych ani momentu zakupu: cenę sprawdzam osobno.
- Oddziel fakty od opinii, podaj źródła z datami, nie zmyślaj. Przy braku danych napisz "brak danych".
- Pisz prosto, po polsku, od najlepszej spółki.

Odpowiedz wyłącznie JSON-em:
\`\`\`json
{"decyzja": "lista", "kandydaci": [
  {"ticker": "…", "powod": "jedno zdanie: dlaczego warto mieć tę firmę latami", "przyszlosc": "z czego firma będzie rosła przez 10 lat i co chroni ją przed konkurencją", "branza": "stan branży i sentyment w jednym zdaniu", "raport": "czy raport roczny jest wiarygodny i dlaczego", "ryzyko": "największe ryzyko", "zlamie_teze": "co musiałoby się stać, żeby przestać dokupować", "zrodla": ["dokument lub adres, data"]}
]}
\`\`\``;
    }
    function promptRyzyko(rows, rynek, dzis) {
        const gpw = rynek === "GPW", f = (x) => ok(x) ? pr(x) : "brak";
        const l = rows.map((r, i) => `${i + 1}. ${r.t} — ${r.n} (${[r.s, r.i].filter(Boolean).join(", ") || "branża nieznana"}): kurs +${f(r.r6)} w 6 miesięcy, przychody na akcję ${f(r.ro.w[0])} i zysk operacyjny ${f(r.ro.w[1])} rocznie z 5 lat${ok(r.ro.jp) ? `, jakość ${Math.round(r.ro.jp)}/100` : ""}${ok(r.cz) ? `, C/Z ${Math.round(r.cz)}` : ""}${(r.ro.f || []).length ? `, czerwone flagi: ${r.ro.f.join(", ")}` : ""}`).join("\n");
        return `Jesteś doświadczonym analitykiem. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Rdzeń portfela mam stabilny. Szukam 1–2 spółek do małej, ryzykownej części: prawdziwe, dobre biznesy, które są teraz na fali i mogą dać największy zysk w ciągu 1–3 lat. Godzę się na duże wahania, ale nie na spekulację bez biznesu. Wybierz z listy do ${KAND_RYZYKO} najlepszych kandydatów i ułóż od najlepszego. Jeśli mniej zasługuje na wybór, podaj mniej.

SPÓŁKI (szybko rosną, a ich kurs jest mocny):
${l}

Najpierw przejrzyj całą listę, a potem najmocniejsze spółki sprawdź w internecie (${gpw ? "ostatnie raporty, ESPI, komentarze zarządu" : "ostatnie raporty 10-Q i 10-K, komentarze zarządu"}, wiadomości z ostatnich 3 miesięcy) i oceń:
1. katalizator: co konkretnie napędza wzrost i czy potrwa jeszcze co najmniej rok, czy to już końcówka mody;
2. potencjał: skąd może się wziąć dalszy duży wzrost (rynek, nowe produkty, marże) i ile z tego jest już w cenie;
3. możliwą stratę: co może pójść źle i o ile kurs mógłby wtedy spaść;
4. czerwone flagi: emisja = szybko przybywa akcji, dlug = wysoki dług, beneish = możliwe upiększanie zysku, fcf_ujemny = brak gotówki, strata_op = strata operacyjna, ohlson = ryzyko niewypłacalności, bufor = mały kapitał. Czy mają dobre wyjaśnienie?

ZASADY:
- Wybieraj tylko spółki z listy, "ticker" dokładnie jak na liście. Najwyżej 2 z tej samej branży.
- Pomiń spółki, których kurs wzrósł przez jednorazowe zdarzenie, np. ogłoszone przejęcie: taki kurs już nie urośnie.
- Potencjał i stratę podawaj jako ostrożny szacunek z uzasadnieniem, a nie obietnicę ani cenę docelową.
- Oddziel fakty od opinii, podaj źródła z datami, nie zmyślaj. Pisz prosto, po polsku.

Odpowiedz wyłącznie JSON-em:
\`\`\`json
{"decyzja": "lista", "kandydaci": [
  {"ticker": "…", "powod": "jedno zdanie: dlaczego może dać duży zysk", "katalizator": "co napędza wzrost i jak długo", "potencjal": "ostrożny szacunek z uzasadnieniem", "mozliwa_strata": "co pójdzie źle i o ile może spaść", "branza": "sektor i sentyment", "ryzyko": "największe ryzyko i ocena flag", "zlamie_teze": "po czym poznać, że trzeba wysiąść", "zrodla": ["dokument lub adres, data"]}
]}
\`\`\``;
    }
    function odczytaj(tekst) {
        const d = json(tekst);
        if (!d) throw new Error("Nie widzę w odpowiedzi poprawnego JSON-a. Skopiuj całą odpowiedź AI.");
        return d;
    }
    function czytajKandydatow(tekst, rows, ile = KANDYDATOW) {
        const d = odczytaj(tekst), byly = new Set(), zn = new Map(rows.map((r) => [r.t.toUpperCase(), r.t])), s = (x) => typeof x === "string" ? x.trim() : "";
        const l = (Array.isArray(d.kandydaci) ? d.kandydaci : []).filter((k) => k && typeof k === "object")
            .map((k) => ({ t: zn.get(s(k.ticker).toUpperCase()), powod: s(k.powod), katalizator: s(k.katalizator), potencjal: s(k.potencjal), strata: s(k.mozliwa_strata), przyszlosc: s(k.przyszlosc), branza: s(k.branza), raport: s(k.raport), ryzyko: s(k.ryzyko), zlamie: s(k.zlamie_teze), zrodla: (Array.isArray(k.zrodla) ? k.zrodla : []).map(s).filter(Boolean) }))
            .filter((k) => k.t && !byly.has(k.t) && byly.add(k.t)).slice(0, ile);
        if (!l.length) throw new Error("AI nie wskazało żadnej spółki z wysłanej listy.");
        return l;
    }
    function promptWeto(x, dzis) {
        return `Dziś jest ${dzis}. Chcę w tym miesiącu dokupić akcje ${x.n} (ticker ${x.t}, ${x.market === "GPW" ? "GPW" : "giełda USA"}) i trzymać je latami.
Dlaczego mam tę firmę: ${x.powod || "dobre raporty roczne"}.${x.zlamie ? `\nTezę złamałoby: ${x.zlamie}.` : ""}

Sprawdź w internecie wiadomości i raporty bieżące z ostatnich 30 dni. Czy stało się coś, co łamie tę tezę? Chodzi o: podejrzenie oszustwa lub zastrzeżenia audytora, utratę kluczowego klienta lub produktu, wyraźne obniżenie prognoz przez zarząd, przejęcie, poważny proces lub decyzję regulatora, nagłe odejście prezesa.
Sam spadek kursu, jeden słabszy kwartał, opinie analityków i ogólny nastrój na rynku NIE są powodem do wstrzymania. Nie zmyślaj; brak ważnych wiadomości oznacza „bez zmian”.

Odpowiedz wyłącznie JSON-em, w polu "decyzja" wpisz jedną z dwóch wartości: "bez zmian" albo "wstrzymaj".
\`\`\`json
{"decyzja": "", "powod": "jedno–dwa proste zdania po polsku", "zrodla": ["adres lub dokument, data"]}
\`\`\``;
    }
    function czytajWeto(tekst) {
        const d = odczytaj(tekst), s = String(d.decyzja || "").trim().toLowerCase();
        if (s !== "bez zmian" && s !== "wstrzymaj") throw new Error("Brak jasnej decyzji w odpowiedzi: ma być „bez zmian” albo „wstrzymaj”.");
        return { wstrzymaj: s === "wstrzymaj", powod: String(d.powod || ""), zrodla: (Array.isArray(d.zrodla) ? d.zrodla : []).map(String) };
    }

    // ---------- synchronizacja ----------
    /** Dwa urządzenia: przy każdej spółce wygrywa nowsza zmiana (także usunięcie), zakupy i miesiące z obu. */
    function polacz(a, b) {
        const x = pelny(a), y = pelny(b), s = pusty();
        s.cykl = x.cykl == null ? y.cykl : y.cykl == null ? x.cykl : Math.max(x.cykl, y.cykl);
        [x, y].forEach((z) => {
            Object.entries(z.kto).forEach(([id, v]) => { if (!s.kto[id] || String(v.zm) >= String(s.kto[id].zm)) s.kto[id] = v; });
            Object.entries(z.weta).forEach(([m, v]) => { s.weta[m] = Object.assign({}, s.weta[m], v); });
            Object.entries(z.miesiace).forEach(([m, v]) => { if (!s.miesiace[m] || s.miesiace[m].s !== "kupione") s.miesiace[m] = v; });
            Object.entries(z.kand).forEach(([m, v]) => { if (!s.kand[m] || v.data >= s.kand[m].data) s.kand[m] = v; });
            z.zakupy.forEach((v) => { if (!s.zakupy.some((q) => q.uid === v.uid)) s.zakupy.push(v); });
        });
        return s;
    }

    const API = { KEY, RYNKI, RYZYKO, KAND_RYZYKO, dni, cykl, aktywne, ryzykowne, ryzyko, koszyk, promptRyzyko, filtr, doAI, cena, zmienListe, usun, miesiac, wstrzymaj, pomin, cofnij, kup, przeglad, zatwierdzPrzeglad, wynik,
        promptRoczny, czytajKandydatow, promptWeto, czytajWeto, polacz, pelny, wiersz };
    if (typeof module !== "undefined" && module.exports) module.exports = API; else root.LISTA = API;
})(typeof window !== "undefined" ? window : globalThis);
