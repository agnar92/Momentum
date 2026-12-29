/* „Co kupić”: lista na rok i po jednej spółce z USA i z GPW na miesiąc — same reguły, bez widoku (widok: kupic.js).
   Użytkownik, grudzień 2026: „nie interesuje mnie oczekiwany zwrot, to są spekulacje; interesuje mnie, co reprezentuje raport finansowy, i analiza miękka”
   — dlatego żadnych prognoz zwrotu ani cen docelowych, także w promptach. Cena dopiero na końcu, po AI: odpada tylko skrajnie droga (patrz cena).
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
    const PE_KOSMOS = 60, PS_KROTNOSC = 1.5;
    /** Czy nie kupujemy skrajnie drogo (użytkownik: „jakieś kosmiczne P/E lub bardzo poza medianą P/S z 3 lat”). r.cs = [P/E, P/S, mediana P/S z 3 lat] z momentum/cena.py.
        Brak danych nie blokuje. Na dzień wdrożenia odpadało ok. 9 % dużych spółek z rankingu USA. */
    function cena(r) {
        const [pe, ps, med] = (r || {}).cs || [], l = (x) => x.toLocaleString("pl-PL", { maximumFractionDigits: x < 1 ? 2 : x < 10 ? 1 : 0 });
        const powody = [ok(pe) && pe > PE_KOSMOS ? "bardzo wysokie P/E" : "", ok(ps) && ps > 0 && ok(med) && med > 0 && ps / med >= PS_KROTNOSC ? "P/S dużo powyżej mediany" : ""].filter(Boolean);
        const liczby = `P/E ${ok(pe) ? l(pe) : "brak"}, P/S ${ok(ps) ? l(ps) : "brak"} (mediana z 3 lat: ${ok(med) ? l(med) : "brak"})`;
        return { drogo: powody.length > 0, brak: !ok(pe) && !(ok(ps) && ok(med)), tekst: powody.length ? `${powody.join(" i ")}: ${liczby}` : liczby };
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
        // najmniej w portfelu → wyżej w analizie AI → lepszy raport
        const klucz = (x) => [x.wartosc, x.ai, -(((x.r || {}).ro || {}).jp || 0)];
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
    // Prompt ma dawać podobny wynik w każdym modelu (użytkownik, grudzień 2026): AI tylko punktuje według tabeli z mierzalnymi progami,
    // a część, kolejność i limity ustala poniższy kod.
    const KRYTERIA = ["przewaga", "przyszlosc", "odpornosc", "powtarzalnosc", "zarzad", "niezaleznosc"];
    const OCENIANYCH = 30, STABILNA_MIN = 9, MAX_CZESC = { "": 14, ryzyko: 6 }, MAX_BRANZA = 4;
    /** Część z punktów: "" stabilna, "ryzyko", null = poza propozycją. */
    function czescZPunktow(p) {
        if (KRYTERIA.reduce((a, q) => a + p[q], 0) >= STABILNA_MIN && p.przewaga === 2 && KRYTERIA.every((q) => p[q] > 0)) return "";
        return p.przyszlosc === 2 && p.przewaga > 0 && p.odpornosc > 0 && p.zarzad > 0 ? "ryzyko" : null;
    }
    function promptRoczny(rows, rynek, dzis) {
        const gpw = rynek === "GPW", f = (x) => ok(x) ? pr(x) : "brak";
        const l = rows.map((r, i) => `${i + 1}. ${r.t} — ${r.n} (${[r.s, r.i].filter(Boolean).join(", ") || "branża nieznana"}): ${ok((r.ro || {}).jp) ? `jakość ${Math.round(r.ro.jp)}/100, ` : ""}raport roczny za okres do ${(r.ro || {}).r || "?"}, wzrost przychodów na akcję ${f(((r.ro || {}).w || [])[0])} i zysku operacyjnego ${f(((r.ro || {}).w || [])[1])} rocznie z 5 lat`).join("\n");
        return `Jesteś doświadczonym analitykiem. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Poniżej jest ranking spółek z najmocniejszymi fundamentami, policzony wyłącznie z raportów rocznych${gpw ? " według warunków z mojej książki" : " złożonych w SEC (100 = najlepsza)"}. Liczby mam już ocenione. Szukam firm z trwałą przewagą i przyszłością, do trzymania latami.

TWOJE ZADANIE: przyznaj spółkom punkty według tabeli niżej. Nie wybieraj ulubionych i nie układaj ich w kolejności: wybór zrobi moja strona z Twoich punktów, dla każdego modelu AI tak samo. Liczą się tylko fakty z tabeli. Popularność i wielkość firmy, kurs akcji oraz Twoja ogólna opinia nie dają punktów.

Potrzebujesz dostępu do internetu. Jeśli go nie masz, odpowiedz tylko: {"decyzja": "brak internetu"}

SPÓŁKI:
${l}

TABELA PUNKTÓW (każde kryterium: 0, 1 albo 2, bez połówek)
1. "przewaga". Musi istnieć co najmniej jeden mechanizm z tej listy: kosztowna zmiana dostawcy, efekt sieci, patent, licencja lub koncesja, najniższy koszt w branży, marka pozwalająca podnosić ceny.
   Dowody: (a) udział w rynku albo liczba klientów nie spadły przez 3 lata; (b) marża operacyjna (w banku i ubezpieczycielu: zwrot z kapitału) nie spadła przez 3 lata o więcej niż 2 punkty procentowe.
   2 = mechanizm i oba dowody; 1 = mechanizm i jeden dowód; 0 = brak mechanizmu albo dowodów.
2. "przyszlosc". Dowody: (a) sprzedaż największego segmentu rosła w każdym z 2 ostatnich lat obrotowych; (b) firma podaje w raporcie konkretne źródło dalszego wzrostu z liczbą (zamówienia, nowe rynki, moce, klienci).
   2 = oba; 1 = jeden; 0 = żaden.
3. "odpornosc" na konkurencję i nową technologię, w tym AI.
   2 = nikt nie oferuje tańszego lub lepszego zamiennika głównego produktu albo nowa technologia zwiększa sprzedaż firmy; 1 = taki zamiennik już jest w sprzedaży, ale klienci ani sprzedaż firmy nie spadają; 0 = z jego powodu już spadają klienci, sprzedaż lub ceny.
4. "powtarzalnosc". Policz w ostatnich 10 latach obrotowych (albo we wszystkich dostępnych) lata ze spadkiem przychodów o ponad 10 % lub ze stratą operacyjną.
   2 = zero takich lat; 1 = jeden; 0 = dwa lub więcej albo cena głównego produktu zależy od notowań surowca, frachtu lub pamięci komputerowych.
5. "zarzad". Policz zdarzenia z ostatnich 3 lat: zastrzeżenie audytora lub istotna słabość kontroli; poprawianie starych sprawozdań; postępowanie o oszustwo lub księgowość; niedotrzymanie własnej prognozy rocznej w co najmniej 2 latach; nagłe odejście prezesa lub dyrektora finansowego w sporze.
   2 = zero zdarzeń; 1 = jedno; 0 = dwa lub więcej albo potwierdzone oszustwo.
6. "niezaleznosc". Policz zależności: jeden klient daje co najmniej 20 % sprzedaży; jeden wygasający lek, patent, kontrakt lub licencja daje co najmniej 40 % sprzedaży; zapowiedziana zmiana prawa, ceł lub zakaz eksportu dotyczy co najmniej 25 % sprzedaży.
   2 = żadna; 1 = jedna; 0 = dwie lub więcej.

KROKI (wykonaj po kolei)
${rows.length > OCENIANYCH ? `1. Przejdź całą listę, od numeru 1 do ${rows.length}, i każdej spółce przyznaj wstępnie punkty z tabeli na podstawie tego, co wiesz. Nie pomijaj mniej znanych firm.
2. Weź dokładnie ${OCENIANYCH} spółek z najwyższą sumą. Przy równej sumie weź tę z niższym numerem na liście.
3. Te ${OCENIANYCH} spółek sprawdź` : `1. Weź wszystkie spółki z listy (${rows.length}).
2. Każdą sprawdź`} w internecie: ostatni raport roczny (${gpw ? "strona spółki, ESPI" : "10-K, a dla spółek zagranicznych 20-F lub 40-F"}) i wiadomości z ostatnich 3 miesięcy. Popraw punkty według tego, co znajdziesz.
${rows.length > OCENIANYCH ? 4 : 3}. Podaj w odpowiedzi wszystkie ${Math.min(OCENIANYCH, rows.length)} sprawdzonych spółek, także te z niską sumą.

ZASADY
- Wahasz się między dwiema ocenami: daj niższą. Dowodu nie znalazłeś: nie zaliczaj go i napisz "brak danych". Nie zmyślaj liczb ani źródeł.
- "dowod" to jedno krótkie zdanie z liczbą lub faktem i rokiem, które uzasadnia punkty.
- "ticker" dokładnie jak na liście, każda spółka tylko raz.
- Nie podawaj cen docelowych, oczekiwanego zwrotu ani oceny, czy akcje są tanie.
- Pisz prosto, po polsku. Jeśli odpowiedź jest za długa, skracaj opisy, nie liczbę spółek.

ODPOWIEDŹ: tylko jeden poprawny JSON w tym układzie, bez tekstu przed nim i po nim:
\`\`\`json
{"decyzja": "lista", "model": "nazwa i wersja modelu AI, który odpowiada", "kandydaci": [
  {"ticker": "…",
   "przewaga": {"pkt": 0, "dowod": "…"}, "przyszlosc": {"pkt": 0, "dowod": "…"}, "odpornosc": {"pkt": 0, "dowod": "…"},
   "powtarzalnosc": {"pkt": 0, "dowod": "…"}, "zarzad": {"pkt": 0, "dowod": "…"}, "niezaleznosc": {"pkt": 0, "dowod": "…"},
   "powod": "jedno zdanie: co to za firma i dlaczego warto ją mieć", "analitycy": "co analitycy mówią o biznesie, bez cen docelowych, z datą", "ryzyko": "co najbardziej może zaszkodzić biznesowi", "zlamie_teze": "co musiałoby się stać, żeby przestać kupować albo wysiąść", "zrodla": ["dokument lub adres, data"]}
]}
\`\`\``;
    }
    function odczytaj(tekst) {
        const d = json(tekst);
        if (!d) throw new Error("Nie widzę w odpowiedzi poprawnego JSON-a. Skopiuj całą odpowiedź AI.");
        return d;
    }
    /** Odpowiedź AI → { lista: propozycje po kolei, reszta: [{t, suma}] ocenione niżej, ocenionych }. Bez punktów (odpowiedź na starszy prompt) zostają część i kolejność podane przez AI. */
    function czytajOdpowiedz(tekst, rows) {
        const d = odczytaj(tekst), byly = new Set(), zn = new Map(rows.map((r, i) => [r.t.toUpperCase(), { t: r.t, i, br: r.i || "" }]));
        if (/^brak internetu/i.test(String(d.decyzja || "").trim())) throw new Error("Ten model nie ma dostępu do internetu. Włącz w nim wyszukiwanie albo użyj innego.");
        const s = (x) => typeof x === "string" ? x.trim() : x && typeof x === "object" ? s(x.dowod) : "";
        const pkt = (x) => { const v = x && typeof x === "object" && x.pkt != null && x.pkt !== "" ? Number(x.pkt) : NaN; return [0, 1, 2].includes(v) ? v : null; };
        const l = (Array.isArray(d.kandydaci) ? d.kandydaci : []).filter((k) => k && typeof k === "object").map((k) => {
            const z = zn.get(s(k.ticker).toUpperCase()) || {}, p = KRYTERIA.map((q) => pkt(k[q])), w = { t: z.t, i: z.i, br: z.br, k: s(k.czesc).toLowerCase().startsWith("ryz") ? "ryzyko" : "",
                powod: s(k.powod), analitycy: s(k.analitycy), ryzyko: s(k.ryzyko), zlamie: s(k.zlamie_teze), zrodla: (Array.isArray(k.zrodla) ? k.zrodla : []).map(s).filter(Boolean) };
            KRYTERIA.forEach((q) => { w[q] = s(k[q]); });
            if (p.some((x) => x != null)) { w.pkt = Object.fromEntries(KRYTERIA.map((q, i) => [q, p[i] || 0])); w.suma = p.reduce((a, x) => a + (x || 0), 0); }   // brak punktów w kryterium = 0
            return w;
        }).filter((k) => k.t && !byly.has(k.t) && byly.add(k.t));
        if (!l.length) throw new Error("AI nie oceniło żadnej spółki z wysłanej listy.");
        const czysty = (k) => { const w = Object.assign({}, k); delete w.i; delete w.br; return w; };
        if (!l.some((k) => k.pkt)) return { lista: l.slice(0, KANDYDATOW).map(czysty), reszta: [], ocenionych: null };
        const pokolei = l.filter((k) => k.pkt).sort((a, b) => b.suma - a.suma || b.pkt.przewaga - a.pkt.przewaga || b.pkt.przyszlosc - a.pkt.przyszlosc || a.i - b.i);
        const ile = { "": 0, ryzyko: 0 }, branze = {}, wyb = [], reszta = [];
        ["", "ryzyko"].forEach((cz) => pokolei.filter((k) => czescZPunktow(k.pkt) === cz).forEach((k) => {
            if (ile[cz] >= MAX_CZESC[cz] || (k.br && (branze[k.br] || 0) >= MAX_BRANZA)) return;
            ile[cz]++; branze[k.br] = (branze[k.br] || 0) + 1; k.k = cz; wyb.push(k);
        }));
        pokolei.forEach((k) => { if (!wyb.includes(k)) reszta.push({ t: k.t, suma: k.suma }); });
        return { lista: wyb.map(czysty), reszta, ocenionych: pokolei.length };
    }
    /** Zapisuje odpowiedź AI dla rynku w miejsce poprzedniej (odświeżenie albo inny model); wybrane spółki zostają i dostają nowe uzasadnienie. */
    function zapiszOdpowiedz(stan, rynek, tekst, rows, dzis) {
        const o = czytajOdpowiedz(tekst, rows), s = pelny(stan), zm = teraz(dzis);
        s.kand[rynek] = Object.assign({ data: dzis, zm, model: String(odczytaj(tekst).model || "").trim(), zadanych: Math.min(OCENIANYCH, rows.length) }, o);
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

    const API = { KEY, RYNKI, UDZIAL_RYZYKA, cykl, aktywne, ryzykowne, ryzyko, filtr, doAI, cena, zmienListe, usun, miesiac, wstrzymaj, pomin, cofnijWeto, cofnijPominiecie, kup, przeglad, zatwierdzPrzeglad, wynik,
        promptRoczny, czytajOdpowiedz, zapiszOdpowiedz, usunOdpowiedz, promptWeto, czytajWeto, polacz, pelny, wiersz };
    if (typeof module !== "undefined" && module.exports) module.exports = API; else root.LISTA = API;
})(typeof window !== "undefined" ? window : globalThis);
