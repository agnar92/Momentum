/* „Co kupić”: lista na rok i jedna spółka na miesiąc — same reguły, bez widoku (widok: kupic.js).
   Użytkownik, grudzień 2026: „raz w miesiącu potrzebuję z tej listy spółkę, którą opłaca się dokupić (nie przepłacać za bardzo) i tyle”.
   Wskazują liczby, AI może tylko zawetować. Projekt: PLAN_CO_KUPIC.md. W przeglądarce window.LISTA, w Node require(). */
"use strict";
(function (root) {
    const KEY = "fundamenta_lista_roczna_v1";
    const KANDYDATOW = 20, UDZIAL_RYZYKA = 0.20, DUZA = 10e9, ZWROT = 0.10, DNI_DANYCH = 30, MIES_PRZEGLADU = 5;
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
        s.kto[id] = { t: r.t, market: rynek, n: r.n, r: ro.r || null, jp: ok(ro.jp) ? ro.jp : null, jp0: ok(ro.jp) ? ro.jp : null, kurs: r.cena, wycena: cena(r, rynek).tekst,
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
    /** Część ryzykowna: stan raportu każdej spółki i udział w akcjach z portfela. */
    function ryzyko({ stan, wiersze, portfel, usdpln, dzis }) {
        const poz = (portfel || {}).pozycje || [], suma = poz.reduce((a, p) => a + wartosc(p, wiersze, usdpln), 0);
        const pozycje = ryzykowne(stan).map((x) => {
            const r = wiersz(wiersze, x.id), moja = poz.find((p) => p.t === x.t && (p.market || "USA") === x.market);
            const w = (kod, tekst) => Object.assign({}, x, { r, wartosc: moja ? Math.round(wartosc(moja, wiersze, usdpln)) : 0, kod, tekst });
            if (!swieze(wiersze, x.market, dzis)) return w("stare", `dane ${x.market} są starsze niż ${DNI_DANYCH} dni albo się nie wczytały`);
            if (!r) return w("brak", "brak danych: sprawdź, czy spółka nie została przejęta");
            if ((r.ro || {}).s === "sprawdz") return w("zly_raport", "raport roczny wyraźnie się pogorszył: sprawdź, czy sprzedać");
            return w("dziala", ok((r.ro || {}).jp) ? `raport roczny dobry, jakość ${Math.round(r.ro.jp)}/100` : "raport roczny bez pogorszenia");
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
    function promptRoczny(rows, rynek, dzis) {
        const gpw = rynek === "GPW", f = (x) => ok(x) ? pr(x) : "brak";
        const l = rows.map((r, i) => `${i + 1}. ${r.t} — ${r.n} (${[r.s, r.i].filter(Boolean).join(", ") || "branża nieznana"}): ${ok((r.ro || {}).jp) ? `jakość ${Math.round(r.ro.jp)}/100, ` : ""}raport roczny za okres do ${(r.ro || {}).r || "?"}, wzrost przychodów na akcję ${f(((r.ro || {}).w || [])[0])} i zysku operacyjnego ${f(((r.ro || {}).w || [])[1])} rocznie z 5 lat`).join("\n");
        return `Jesteś doświadczonym analitykiem. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Poniżej jest ranking spółek z najmocniejszymi fundamentami, policzony wyłącznie z raportów rocznych${gpw ? " według warunków z mojej książki" : " złożonych w SEC (100 = najlepsza)"}. Nie ma w nim oceny kursu ani perspektyw: to Twoje zadanie. Wskaż, które z tych firm warto teraz mieć, bo mają trwałą przewagę i szansę na dobry zwrot w ciągu roku i dłużej. Podaj do ${KANDYDATOW} spółek w dwóch częściach:
- "stabilna" (do 14): świetne biznesy z przyszłością, do trzymania latami;
- "ryzykowna" (do 6): dobre biznesy, które są teraz na fali i mogą dać największy zysk, ale też duże wahania.
W każdej części ułóż od najlepszej. Jeśli mniej zasługuje na wybór, podaj mniej.

SPÓŁKI:
${l}

Miejsce w rankingu nie przesądza o wyborze: przejrzyj całą listę. Potem każdego kandydata sprawdź w internecie (${gpw ? "ostatni raport roczny, raporty ESPI, rekomendacje biur maklerskich" : "ostatni 10-K, komentarze zarządu, oceny analityków"}, wiadomości z ostatnich 3 miesięcy) i oceń:
1. przewagę konkurencyjną: co konkretnie nie pozwala konkurentom odebrać klientów i marży;
2. przyszłość: z czego firma będzie rosła i czy nowa technologia (np. AI) jej pomaga, czy ją zastępuje;
3. analityków: jaka jest przeważająca ocena, średnia cena docelowa wobec kursu, ilu analityków ją wydało i czy prognozy zysku są podnoszone, czy obniżane;
4. możliwy zwrot w rok i w 3 lata: skąd ma się wziąć i ile z tego jest już w cenie;
5. czy dobre wyniki to stała cecha biznesu, czy szczyt cyklu lub zdarzenie jednorazowe; firmę cykliczną można dać najwyżej do części ryzykownej, z wyjaśnieniem;
6. największe ryzyko: co może pójść źle i ile można wtedy stracić.

ZASADY:
- Wybieraj tylko spółki z listy, "ticker" dokładnie jak na liście. Każda spółka tylko raz, najwyżej 4 z tej samej branży.
- Cena docelowa analityków to opinia, a nie obietnica: nie wybieraj tylko dlatego, że jest wysoka.
- Oddziel fakty od opinii, podaj źródła z datami, nie zmyślaj. Przy braku danych napisz "brak danych".
- Pisz prosto, po polsku.

Odpowiedz wyłącznie JSON-em:
\`\`\`json
{"decyzja": "lista", "kandydaci": [
  {"ticker": "…", "czesc": "stabilna", "powod": "jedno zdanie: dlaczego warto ją mieć", "przewaga": "co chroni firmę przed konkurencją", "przyszlosc": "z czego będzie rosła", "analitycy": "przeważająca ocena, średnia cena docelowa wobec kursu, liczba analityków, kierunek prognoz, data", "potencjal": "możliwy zwrot w rok i w 3 lata z uzasadnieniem", "ryzyko": "co może pójść źle i ile można stracić", "zlamie_teze": "co musiałoby się stać, żeby przestać kupować albo wysiąść", "zrodla": ["dokument lub adres, data"]}
]}
\`\`\``;
    }
    function odczytaj(tekst) {
        const d = json(tekst);
        if (!d) throw new Error("Nie widzę w odpowiedzi poprawnego JSON-a. Skopiuj całą odpowiedź AI.");
        return d;
    }
    function czytajKandydatow(tekst, rows) {
        const d = odczytaj(tekst), byly = new Set(), zn = new Map(rows.map((r) => [r.t.toUpperCase(), r.t])), s = (x) => typeof x === "string" ? x.trim() : "";
        const l = (Array.isArray(d.kandydaci) ? d.kandydaci : []).filter((k) => k && typeof k === "object")
            .map((k) => ({ t: zn.get(s(k.ticker).toUpperCase()), k: s(k.czesc).toLowerCase().startsWith("ryz") ? "ryzyko" : "", powod: s(k.powod), przewaga: s(k.przewaga), przyszlosc: s(k.przyszlosc), analitycy: s(k.analitycy), potencjal: s(k.potencjal), ryzyko: s(k.ryzyko), zlamie: s(k.zlamie_teze), zrodla: (Array.isArray(k.zrodla) ? k.zrodla : []).map(s).filter(Boolean) }))
            .filter((k) => k.t && !byly.has(k.t) && byly.add(k.t)).slice(0, KANDYDATOW);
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

    const API = { KEY, RYNKI, UDZIAL_RYZYKA, cykl, aktywne, ryzykowne, ryzyko, filtr, doAI, cena, zmienListe, usun, miesiac, wstrzymaj, pomin, cofnij, kup, przeglad, zatwierdzPrzeglad, wynik,
        promptRoczny, czytajKandydatow, promptWeto, czytajWeto, polacz, pelny, wiersz };
    if (typeof module !== "undefined" && module.exports) module.exports = API; else root.LISTA = API;
})(typeof window !== "undefined" ? window : globalThis);
