/* „Co kupić”: lista na rok i po jednej spółce z USA i z GPW na miesiąc — same reguły, bez widoku (widok: kupic.js).
   Użytkownik, grudzień 2026: „nie interesuje mnie oczekiwany zwrot, to są spekulacje; interesuje mnie, co reprezentuje raport finansowy, i analiza miękka”
   — dlatego żadnych prognoz zwrotu ani cen docelowych, także w promptach. Cena dopiero na końcu, po AI: porównanie z własną historią spółki (patrz cena).
   Wskazują liczby, AI może tylko zawetować. Projekt: PLAN_CO_KUPIC.md. W przeglądarce window.LISTA, w Node require(). */
"use strict";
(function (root) {
    const KEY = "fundamenta_lista_roczna_v1";
    const KANDYDATOW = 20, UDZIAL_RYZYKA = 0.20, DUZA = 10e9, DNI_DANYCH = 30, MIES_PRZEGLADU = 5;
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
    /** Ranking: USA — najmocniejsze raporty roczne (jakość ≥ 80), od najlepszej; GPW — spełniają warunki z książki, od największej. Z kilku klas akcji zostaje największa.
        Bez kursu, wyceny i flag (użytkownik, grudzień 2026: „czysta lista fundamentów”) — co warto kupić, ocenia AI. */
    function filtr(rows, rynek) {
        const nazwy = new Set();
        const l = (rows || []).filter((r) => r.ro && r.ro.s === "ok").sort((a, b) => (b.mc || 0) - (a.mc || 0))
            .filter((r) => !nazwy.has(r.n) && nazwy.add(r.n));
        return rynek === "USA" ? l.sort((a, b) => (b.ro.jp || 0) - (a.ro.jp || 0)) : l;
    }
    const doAI = (rows, rynek) => rynek === "USA" ? filtr(rows, rynek).filter((r) => r.mc >= DUZA) : filtr(rows, rynek);

    /** Dodaje spółkę do listy z migawką z dnia wyboru (do porównania po roku). opis.k = "ryzyko" → część ryzykowna. */
    function zmienListe(stan, id, opis, wiersze, dzis) {
        const s = pelny(stan), r = wiersz(wiersze, id), rynek = rynekId(id);
        if (!r) throw new Error("Tej spółki nie ma w danych.");
        const ryz = (opis || {}).k === "ryzyko", byla = s.kto[id];
        if (byla && !byla.usun && (byla.k === "ryzyko") !== ryz) throw new Error(`Ta spółka jest już w części ${ryz ? "stabilnej" : "ryzykownej"}. Najpierw ją stamtąd usuń.`);
        if ((r.ro || {}).s !== "ok") throw new Error("Ta spółka nie ma teraz dobrego raportu rocznego, więc nie można jej dodać.");
        const ro = r.ro || {};
        s.kto[id] = { t: r.t, market: rynek, n: r.n, r: ro.r || null, jp: ok(ro.jp) ? ro.jp : null, jp0: ok(ro.jp) ? ro.jp : null, kurs: r.cena,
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
    /** Wartość pozycji w zł; bez kursu w danych — po cenie zakupu. */
    function wartosc(p, wiersze, usdpln) {
        const rynek = p.market || "USA", r = wiersz(wiersze, rynek + ":" + p.t), k = r && ok(r.cena) ? r.cena : +(p.cost || 0);
        return (+p.shares || 0) * k * (rynek === "GPW" ? 1 : usdpln || 4);   // 4 zł: awaryjnie, służy tylko do kolejności
    }
    /** Cena wobec własnej historii spółki, bez sztywnych progów (użytkownik: „jeżeli jest poniżej mediany z 3 lat, to dobry moment; wszystko jest relatywne do historii własnej spółki”).
        r.cs = [P/E, P/S, mediana P/S, mediana P/E] z momentum/cena.py. stan: „dobry” = wszystko, co da się porównać, najwyżej na medianie; „drogo” = wszystko powyżej; „mieszany”; „brak” danych (nie blokuje). */
    function cena(r) {
        const [pe, ps, mps, mpe] = (r || {}).cs || [], l = (x) => x.toLocaleString("pl-PL", { maximumFractionDigits: x < 1 ? 2 : x < 10 ? 1 : 0 });
        const p = [["P/E", pe, mpe], ["P/S", ps, mps]].map(([n, v, m]) => ({ n, v, m, s: ok(v) && ok(m) && m > 0 ? (v <= m ? "nizej" : "wyzej") : null })), z = p.filter((x) => x.s);
        const opis = (x) => !ok(x.v) ? `${x.n} brak` : !x.s ? `${x.n} ${l(x.v)} (brak mediany)` : `${x.n} ${l(x.v)}, zwykle ${l(x.m)} (${((d) => d ? `${d > 0 ? "+" : "−"}${Math.abs(d)}%` : "tyle samo")(Math.round((x.v / x.m - 1) * 100))})`;
        const stan = !z.length ? "brak" : z.every((x) => x.s === "nizej") ? "dobry" : z.every((x) => x.s === "wyzej") ? "drogo" : "mieszany";
        return { stan, drogo: stan === "drogo", tekst: p.map(opis).join("; ") };
    }
    const BEZ_AI = 999;
    const jakosc = (r) => ok(((r || {}).ro || {}).jp) ? `jakość raportu ${Math.round(r.ro.jp)}/100` : "raport spełnia warunki z książki";
    const STATUS = { nie_dokupuj: "po przeglądzie rocznym: trzymaj, nie dokupuj", sprawdz: "po przeglądzie rocznym: sprawdź, czy sprzedać" };

    const swieze = (wiersze, m, dzis) => { const d = (wiersze || {})[m]; return !!(d && d.data && (d.rows || []).length && dni(d.data, dzis) <= DNI_DANYCH); };
    /** Część ryzykowna: stan raportu każdej spółki i udział w akcjach z portfela. */
    function ryzyko({ stan, wiersze, portfel, usdpln, dzis }) {
        const poz = (portfel || {}).pozycje || [], suma = poz.reduce((a, p) => a + wartosc(p, wiersze, usdpln), 0);
        const pozycje = ryzykowne(stan).map((x) => {
            const r = wiersz(wiersze, x.id), moja = poz.find((p) => p.t === x.t && (p.market || "USA") === x.market);
            const w = (kod, tekst) => Object.assign({}, x, { r, wartosc: moja ? Math.round(wartosc(moja, wiersze, usdpln)) : 0, kod, tekst });
            if (!swieze(wiersze, x.market, dzis)) return w("stare", `dane ${x.market} są starsze niż ${DNI_DANYCH} dni albo się nie wczytały`);
            if (!r) return w("brak", "brak danych: sprawdź, czy spółka nie została przejęta");
            if ((r.ro || {}).s === "sprawdz") return w("zly_raport", "raport roczny wyraźnie się pogorszył: sprawdź, czy sprzedać");
            const c = cena(r);
            return c.drogo ? w("drogo", c.tekst) : w("dziala", `${jakosc(r)}; ${c.tekst}`);
        });
        return { pozycje, udzial: suma > 0 ? pozycje.reduce((a, p) => a + p.wartosc, 0) / suma : null };
    }

    const kluczMies = (dzis, rynek) => dzis.slice(0, 7) + ":" + rynek;
    /** Czym zamknięto miesiąc na rynku; wpisy sprzed podziału (klucz bez rynku): zakup liczy się na rynku kupionej spółki, pominięcie na obu. */
    function zamkniecie(stan, dzis, rynek) {
        const x = (stan || {}).miesiace || {}, stary = x[dzis.slice(0, 7)];
        return x[kluczMies(dzis, rynek)] || (stary && (!stary.id || rynekId(stary.id) === rynek) ? stary : null);
    }
    /** Spółka miesiąca z danego rynku (użytkownik: „proponuj osobno GPW i USA”). powod: null (jest wybór) | "etf" | "zamkniety" | "lista" (pusta) | "stare" (dane nieaktualne). */
    function miesiac({ stan, wiersze, portfel, usdpln, dzis, rynek }) {
        const l = aktywne(stan).filter((x) => x.market === rynek), mies = dzis.slice(0, 7), weta = ((stan || {}).weta || {})[mies] || {};
        if (!l.length) return { wybor: null, reszta: [], powod: "lista" };
        const miejsceAI = (x) => { const i = ((((stan.kand || {})[x.market]) || {}).lista || []).filter((k) => !k.k).findIndex((k) => k.t === x.t); return i < 0 ? BEZ_AI : i + 1; };
        const poz = ((portfel || {}).pozycje || []);
        const w = l.map((x) => {
            const r = wiersz(wiersze, x.id), moja = poz.find((p) => p.t === x.t && (p.market || "USA") === x.market);
            const b = Object.assign({}, x, { r, ai: miejsceAI(x), raport: jakosc(r), cena: cena(r), wartosc: moja ? Math.round(wartosc(moja, wiersze, usdpln)) : 0, ok: false });
            if (!swieze(wiersze, x.market, dzis)) return Object.assign(b, { kod: "stare", tekst: `dane ${x.market} są starsze niż ${DNI_DANYCH} dni albo się nie wczytały` });
            if (!r) return Object.assign(b, { kod: "brak", tekst: "brak danych: sprawdź, czy spółka nie została przejęta" });
            if (STATUS[x.st]) return Object.assign(b, { kod: "status", tekst: STATUS[x.st] });
            if (weta[x.id] != null) return Object.assign(b, { kod: "weto", tekst: `wstrzymana w tym miesiącu: ${weta[x.id] || "bez podanego powodu"}` });
            if (b.cena.drogo) return Object.assign(b, { kod: "drogo", tekst: b.cena.tekst });
            return Object.assign(b, { ok: true, kod: "kolejna", tekst: [b.raport, b.ai < BEZ_AI ? `${b.ai}. miejsce w analizie AI` : "", b.cena.tekst].filter(Boolean).join("; ") });
        });
        // dobry moment (cena poniżej własnej mediany) → najmniej w portfelu → wyżej w analizie AI → lepszy raport
        const klucz = (x) => [x.cena.stan === "dobry" ? 0 : 1, x.wartosc, x.ai, -(((x.r || {}).ro || {}).jp || 0)];
        const dobre = w.filter((x) => x.ok).sort((a, b) => { const p = klucz(a), q = klucz(b), i = p.findIndex((v, j) => v !== q[j]); return i < 0 ? 0 : p[i] - q[i]; });
        dobre.forEach((x, i) => { x.nr = i + 1; });
        const inne = w.filter((x) => !x.ok), zamkniety = zamkniecie(stan, dzis, rynek);
        if (zamkniety) return { wybor: null, reszta: dobre.concat(inne), powod: "zamkniety", zamkniety };
        if (!dobre.length) return { wybor: null, reszta: inne, powod: inne.every((x) => x.kod === "stare") ? "stare" : "etf" };
        return { wybor: dobre[0], reszta: dobre.slice(1).concat(inne), powod: null };
    }
    function wstrzymaj(stan, id, powod, dzis) {
        const s = pelny(stan), m = dzis.slice(0, 7);
        s.weta[m] = Object.assign({}, s.weta[m], { [id]: String(powod || "") });
        return s;
    }
    function pomin(stan, dzis, rynek) {
        const s = pelny(stan);
        s.miesiace[kluczMies(dzis, rynek)] = { s: "pominiety", data: dzis };
        return s;
    }
    function cofnijWeto(stan, dzis, id) {
        const s = pelny(stan), m = dzis.slice(0, 7);
        if (s.weta[m]) delete s.weta[m][id];
        return s;
    }
    function cofnijPominiecie(stan, dzis, rynek) {
        const s = pelny(stan);
        [kluczMies(dzis, rynek), dzis.slice(0, 7)].forEach((m) => { if ((s.miesiace[m] || {}).s === "pominiety") delete s.miesiace[m]; });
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
        if (x.k !== "ryzyko") s.miesiace[kluczMies(dzis, market)] = { s: "kupione", id, data: dzis };
        return { stan: s, portfel: pf };
    }

    // ---------- po roku ----------
    function swiatlo(x, r) {
        const ro = r && r.ro;
        if (!ro || !ro.r || ro.s === "brak" || (x.r && ro.r <= x.r)) return "czeka";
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
            Object.assign(k, { st: x.swiatlo, r: x.ro.r, jp: ok(x.ro.jp) ? x.ro.jp : null, czeka: false });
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
    // Prompt ma dawać podobny wynik w każdym modelu, a progi mają pochodzić z publikacji, nie z rozsądku (użytkownik, grudzień 2026; źródła: PLAN_CO_KUPIC.md).
    // Liczby z raportów liczy momentum/progi_literatura.py; AI odpowiada tak / nie na 4 pytania, a część i kolejność ustala poniższy kod.
    const KRYTERIA = ["przewaga", "udzial", "bez_zagrozenia", "czyste_sprawozdania"];
    const RYZYKOWNYCH = 20, PARTIA = 25;          // limity praktyczne (długość odpowiedzi AI), nie z badań
    /** ro.t: „t” / „n” / „b” (brak danych) w tej kolejności, jak SPRAWDZIANY w Pythonie. */
    const SPRAWDZIANY = [["roe", "ROE średnio ponad 20% w 10 lat i żaden rok poniżej 15%"], ["roic", "zwrot z kapitału (ROIC) średnio co najmniej 15% w 10 lat"], ["zysk", "zysk w każdym z 10 lat"],
        ["eps", "zysk na akcję wyższy o co najmniej 1/3 niż 10 lat temu"], ["gotowka", "gotówka z działalności wyższa od zysku"], ["beneish", "wskaźnik Beneisha nie wskazuje na upiększanie zysków"]];
    function sprawdziany(r) {
        const t = String((r.ro || {}).t || ""), l = SPRAWDZIANY.map(([k, opis], i) => ({ k, opis, s: t[i] || "b" })), ile = (x) => l.filter((q) => q.s === x).length, m = (k) => l.find((q) => q.k === k).s;
        return { lista: l, tak: ile("t"), nie: ile("n"), z: ile("t") + ile("n"), stabilna: m("zysk") === "t" && m("eps") !== "n" && (m("roe") === "t" || m("roic") === "t") };
    }
    /** Spółki do promptu. USA: wszystkie z rankingu, które spełniają liczby części stabilnej (najmniej niespełnionych sprawdzianów, potem lepszy raport), i 20 najszybciej rosnących z pozostałych. GPW: warunki z książki, bez zmian. */
    function doPromptu(rows, rynek) {
        const l = doAI(rows, rynek);
        if (rynek !== "USA") return l;
        const s = new Map(l.map((r) => [r, sprawdziany(r)])), wzrost = (r) => ok((r.ro.w || [])[0]) ? r.ro.w[0] : -Infinity;
        return l.filter((r) => s.get(r).stabilna).sort((a, b) => s.get(a).nie - s.get(b).nie || (b.ro.jp || 0) - (a.ro.jp || 0))
            .concat(l.filter((r) => !s.get(r).stabilna).sort((a, b) => wzrost(b) - wzrost(a)).slice(0, RYZYKOWNYCH));
    }
    /** "" stabilna, "ryzyko", null = poza propozycją. Brak danych nie blokuje, ale przewaga musi być potwierdzona. */
    function czescZOdpowiedzi(o, stabilna) {
        if (o.przewaga !== "tak" || o.czyste_sprawozdania === "nie") return null;
        return stabilna && o.udzial !== "nie" && o.bez_zagrozenia !== "nie" ? "" : "ryzyko";
    }
    function promptRoczny(rows, rynek, dzis) {
        const gpw = rynek === "GPW", f = (x) => ok(x) ? pr(x) : "brak";
        const l = rows.map((r, i) => `${i + 1}. ${r.t} — ${r.n} (${[r.s, r.i].filter(Boolean).join(", ") || "branża nieznana"}): raport roczny za okres do ${(r.ro || {}).r || "?"}, wzrost przychodów na akcję ${f(((r.ro || {}).w || [])[0])} i zysku operacyjnego ${f(((r.ro || {}).w || [])[1])} rocznie z 5 lat`).join("\n");
        return `Jesteś doświadczonym analitykiem. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Poniżej są spółki z najmocniejszymi raportami rocznymi${gpw ? " według warunków z mojej książki" : ""}. Liczby z raportów mam już policzone. Potrzebuję tego, czego w liczbach nie widać.

TWOJE ZADANIE: dla każdej spółki odpowiedz na 4 pytania niżej: "tak", "nie" albo "brak danych". Nie wybieraj ulubionych i nie układaj kolejności: zrobi to moja strona, dla każdego modelu AI tak samo. Popularność i wielkość firmy, kurs akcji oraz Twoja ogólna opinia nie mają znaczenia.

Potrzebujesz dostępu do internetu. Jeśli go nie masz, odpowiedz tylko: {"decyzja": "brak internetu"}

SPÓŁKI (${rows.length}):
${l}

PYTANIA
1. "przewaga": czy firma ma co najmniej jedno z 5 źródeł trwałej przewagi według Morningstar?
   a) wartości niematerialne: marka, za którą klienci płacą więcej, patent, licencja lub koncesja; b) koszty zmiany dostawcy: odejście jest dla klienta drogie, długie lub ryzykowne; c) efekt sieci: każdy nowy użytkownik zwiększa wartość usługi dla pozostałych; d) przewaga kosztowa: firma wytwarza trwale taniej niż konkurenci; e) efektywna skala: rynek jest za mały, żeby opłacało się wejść kolejnej firmie.
   "tak" tylko wtedy, gdy podasz, które to źródło, i fakt, który je potwierdza. Sama jakość produktu, dobry zarząd, duży udział w rynku albo szybki wzrost to nie przewaga: wtedy "nie".
2. "udzial": czy udział firmy w jej głównym rynku nie spadł w ostatnich 5 latach o więcej niż 2 punkty procentowe? "tak" = nie spadł albo spadł najwyżej o 2; "nie" = spadł bardziej.
3. "bez_zagrozenia": czy firma jest wolna od poważnego zagrożenia, które już niszczy jej wartość? "nie" tylko wtedy, gdy ostatni raport roczny albo późniejsze wyniki pokazują, że przez konkurenta, nową technologię (np. AI) lub zmianę prawa już spadają klienci, sprzedaż lub ceny głównego produktu. Samo ryzyko opisane w raporcie albo obawy inwestorów to "tak".
4. "czyste_sprawozdania": czy w ostatnim raporcie rocznym i po nim NIE ma: poprawiania opublikowanych wcześniej sprawozdań z powodu błędu, istotnej słabości kontroli wewnętrznej (material weakness), zastrzeżeń audytora? "tak" = nie ma żadnego z nich; "nie" = jest co najmniej jedno.

KROKI
1. Idź po kolei od numeru 1 do ${rows.length}. Nie pomijaj żadnej spółki, także mało znanej.
2. Każdą sprawdź w internecie: ostatni raport roczny (${gpw ? "strona spółki, ESPI" : "10-K, a dla spółek zagranicznych 20-F lub 40-F"}) i wiadomości z ostatnich 3 miesięcy.
3. Podaj wszystkie ${rows.length} w jednym JSON-ie.

ZASADY
- Bez dowodu z raportu lub wiarygodnego źródła wpisz "brak danych". Nie zgaduj, nie zmyślaj liczb ani źródeł.
- "dowod" to jedno krótkie zdanie z faktem i rokiem.
- "ticker" dokładnie jak na liście, każda spółka tylko raz.
- Nie podawaj cen docelowych, oczekiwanego zwrotu ani oceny, czy akcje są tanie.
- Pisz prosto, po polsku.

ODPOWIEDŹ: tylko poprawny JSON w tym układzie, bez tekstu przed nim i po nim:
\`\`\`json
{"decyzja": "lista", "model": "nazwa i wersja modelu AI, który odpowiada", "kandydaci": [
  {"ticker": "…",
   "przewaga": {"odp": "tak | nie | brak danych", "dowod": "…"}, "udzial": {"odp": "…", "dowod": "…"},
   "bez_zagrozenia": {"odp": "…", "dowod": "…"}, "czyste_sprawozdania": {"odp": "…", "dowod": "…"},
   "powod": "jedno zdanie: co to za firma i co jest jej siłą", "przyszlosc": "z czego może rosnąć", "analitycy": "co analitycy mówią o biznesie, bez cen docelowych, z datą", "ryzyko": "co najbardziej może zaszkodzić biznesowi", "zlamie_teze": "co musiałoby się stać, żeby przestać kupować albo wysiąść", "zrodla": ["dokument lub adres, data"]}
]}
\`\`\``;
    }
    /** Jedna odpowiedź albo kilka partii wklejonych jedna po drugiej. */
    function odczytaj(tekst) {
        const t = String(tekst || ""), od = [...t.matchAll(/\{\s*"decyzja"/g)].map((m) => m.index);
        const czesci = (od.length > 1 ? od.map((p, i) => json(t.slice(p, od[i + 1]))) : [json(t)]), d = czesci.filter(Boolean);
        if (!d.length) throw new Error("Nie widzę w odpowiedzi poprawnego JSON-a. Skopiuj całą odpowiedź AI.");
        if (d.length < czesci.length) throw new Error(`Nie da się odczytać ${czesci.length - d.length} z ${czesci.length} partii. Skopiuj je jeszcze raz w całości.`);
        return d.length === 1 ? d[0] : Object.assign({}, d[0], { kandydaci: d.flatMap((x) => Array.isArray(x.kandydaci) ? x.kandydaci : []) });
    }
    const POLA = ["powod", "przewaga", "udzial", "bez_zagrozenia", "czyste_sprawozdania", "przyszlosc", "zarzad", "analitycy", "ryzyko"];
    /** Odpowiedź AI → { lista: propozycje po kolei, reszta: [{t, czemu}], ocenionych }. Odpowiedź na starszy prompt (bez „odp”) zachowuje część i kolejność podane przez AI. */
    function czytajOdpowiedz(tekst, rows, rynek) {
        const d = odczytaj(tekst), byly = new Set(), zn = new Map(rows.map((r, i) => [r.t.toUpperCase(), { r, i }]));
        if (/^brak internetu/i.test(String(d.decyzja || "").trim())) throw new Error("Ten model nie ma dostępu do internetu. Włącz w nim wyszukiwanie albo użyj innego.");
        const s = (x) => typeof x === "string" ? x.trim() : x && typeof x === "object" ? s(x.dowod) : "";
        const odp = (x) => { const v = x && typeof x === "object" ? s(x.odp).toLowerCase() : ""; return /^(tak|yes)$/.test(v) ? "tak" : /^(nie|no)$/.test(v) ? "nie" : "brak"; };
        const l = (Array.isArray(d.kandydaci) ? d.kandydaci : []).filter((k) => k && typeof k === "object").map((k) => {
            const z = zn.get(s(k.ticker).toUpperCase()), w = { t: z && z.r.t, k: s(k.czesc).toLowerCase().startsWith("ryz") ? "ryzyko" : "", zlamie: s(k.zlamie_teze), zrodla: (Array.isArray(k.zrodla) ? k.zrodla : []).map(s).filter(Boolean) };
            POLA.forEach((q) => { w[q] = s(k[q]); });
            if (KRYTERIA.some((q) => k[q] && typeof k[q] === "object")) w.odp = Object.fromEntries(KRYTERIA.map((q) => [q, odp(k[q])]));
            return w;
        }).filter((k) => k.t && !byly.has(k.t) && byly.add(k.t));
        if (!l.length) throw new Error("AI nie oceniło żadnej spółki z wysłanej listy.");
        if (!l.some((k) => k.odp)) return { lista: l.slice(0, KANDYDATOW), reszta: [], ocenionych: null };
        const lista = [], reszta = [];
        l.filter((k) => k.odp).sort((a, b) => zn.get(a.t.toUpperCase()).i - zn.get(b.t.toUpperCase()).i).forEach((k) => {
            const cz = czescZOdpowiedzi(k.odp, rynek === "GPW" || sprawdziany(zn.get(k.t.toUpperCase()).r).stabilna);
            if (cz === null) reszta.push({ t: k.t, czemu: k.odp.czyste_sprawozdania === "nie" ? "problem ze sprawozdaniami" : "brak potwierdzonej przewagi" });
            else lista.push(Object.assign(k, { k: cz }));
        });
        return { lista, reszta, ocenionych: lista.length + reszta.length };
    }
    const nr = (rows) => new Map(rows.map((r, i) => [r.t, i]));
    /** Zapisana odpowiedź AI z tego roku (tylko spółki, które nadal są w `rows`); bez niej null. Odpowiedź na starszy prompt nie ma ocen, więc się nie dolicza. */
    function oceny(stan, rynek, rows, dzis) {
        const k = ((stan || {}).kand || {})[rynek], n = nr(rows);
        if (!k || k.ocenionych == null || cykl(k.data) !== cykl(dzis)) return null;
        return { model: k.model, lista: (k.lista || []).filter((x) => n.has(x.t)), reszta: (k.reszta || []).filter((x) => n.has(x.t)) };
    }
    /** Kolejne spółki do promptu: najwyżej PARTIA jeszcze nieocenionych (użytkownik: modele oddają tylko pierwszą partię). */
    function postep(stan, rynek, rows, dzis) {
        const o = oceny(stan, rynek, rows, dzis), byly = new Set(o ? o.lista.concat(o.reszta).map((x) => x.t) : []);
        return { ocenionych: byly.size, zadanych: rows.length, nastepne: rows.filter((r) => !byly.has(r.t)).slice(0, PARTIA) };
    }
    /** Dopisuje odpowiedź AI do poprzednich partii; spółka oceniona ponownie dostaje nową ocenę. Od nowa: usunOdpowiedz. Wybrane spółki zostają i dostają nowe uzasadnienie. `rows` = spółki z promptu. */
    function zapiszOdpowiedz(stan, rynek, tekst, rows, dzis) {
        const o = czytajOdpowiedz(tekst, rows, rynek), s = pelny(stan), zm = teraz(dzis), byly = o.ocenionych == null ? null : oceny(s, rynek, rows, dzis);
        const model = String(odczytaj(tekst).model || "").trim(), z = { data: dzis, zm, model, zadanych: rows.length, lista: o.lista, reszta: o.reszta, ocenionych: o.ocenionych };
        if (byly) {
            const nowe = new Set(o.lista.concat(o.reszta).map((x) => x.t)), n = nr(rows), scal = (a, b) => a.filter((x) => !nowe.has(x.t)).concat(b).sort((x, y) => n.get(x.t) - n.get(y.t));
            Object.assign(z, { lista: scal(byly.lista, o.lista), reszta: scal(byly.reszta, o.reszta) });
            z.ocenionych = z.lista.length + z.reszta.length;
            if (z.ocenionych > nowe.size) z.model = [...new Set(String(byly.model || "").split(" + ").concat(model))].filter(Boolean).join(" + ");
        }
        s.kand[rynek] = z;
        o.lista.forEach((k) => { const x = s.kto[rynek + ":" + k.t]; if (x && !x.usun) Object.assign(x, { powod: k.powod || x.powod, zlamie: k.zlamie || x.zlamie, zm }); });
        return s;
    }
    /** Usuwa odpowiedź AI; pusty wpis zostaje, żeby synchronizacja nie przywróciła jej z drugiego urządzenia. Wybrane spółki zostają. */
    function usunOdpowiedz(stan, rynek, dzis) {
        const s = pelny(stan);
        s.kand[rynek] = { data: dzis, zm: teraz(dzis), model: "", lista: [] };
        return s;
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
            Object.entries(z.kand).forEach(([m, v]) => { const kiedy = (q) => String(q.zm || q.data); if (!s.kand[m] || kiedy(v) >= kiedy(s.kand[m])) s.kand[m] = v; });
            z.zakupy.forEach((v) => { if (!s.zakupy.some((q) => q.uid === v.uid)) s.zakupy.push(v); });
        });
        return s;
    }

    const API = { KEY, RYNKI, UDZIAL_RYZYKA, cykl, aktywne, ryzykowne, ryzyko, filtr, doAI, doPromptu, sprawdziany, cena, zmienListe, usun, miesiac, wstrzymaj, pomin, cofnijWeto, cofnijPominiecie, kup, przeglad, zatwierdzPrzeglad, wynik,
        promptRoczny, czytajOdpowiedz, zapiszOdpowiedz, postep, usunOdpowiedz, promptWeto, czytajWeto, polacz, pelny, wiersz };
    if (typeof module !== "undefined" && module.exports) module.exports = API; else root.LISTA = API;
})(typeof window !== "undefined" ? window : globalThis);
