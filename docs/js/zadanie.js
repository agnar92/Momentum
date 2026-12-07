// Zbiorcza analiza AI przez plik (użytkownik, grudzień 2026: „może generujmy jakiś plik json … do dodania z tych promptów i poprośmy AI o zrobienie
// z tego planu (listy do przeanalizowania)”; „chcę zbiorczo robić te momentum dla szybszego”). Zaznaczasz spółki (skaner, Analiza) → plik zadania
// fundamenta-zadanie-<id>.json: zasady i wzór odpowiedzi RAZ na cały plik, przy każdej spółce zakres (części JSON-a do przygotowania) i nasze twarde
// dane → model najpierw układa plan (paczki po kilka spółek), odpowiada paczkami, na końcu oddaje plik wyników → aplikacja rozdziela wyniki na spółki
// (AI.dodajOdpowiedz: z „oceny” = analiza miękka, sam „kurs_vs_fundamenty” = ai_kurs). Logika (window.ZAD) testowana w tests/js/zadanie.test.js.
"use strict";
(function (root) {
    const AIx = root.AI || (typeof require === "function" ? require("./ai.js") : null);
    const KEY_WYBOR = "fundamenta_zadanie_wybor_v1";   // ["USA:T", "GPW:XTB", …]
    const KEY_ZADANIA = "fundamenta_zadania_v1";       // {id: {utworzono, spolki: ["USA:T", …]}} — ostatnie zadania, do sprawdzenia wyników
    const PACZKA = { kurs: 5, pelna: 3 };              // ile spółek na jedną turę modelu (dłużej = płycej albo urwana odpowiedź)
    const KEY_TLO = "fundamenta_tlo_v1";               // {"<zadanie>|<model>": {zadanie, model, data, tlo, spolki}} — ostatnie 10 analiz tła
    // tło rynkowe i powiązania między spółkami (użytkownik, grudzień 2026: „jak zbiorczo przeanalizuję miękko, to może uda się wychwycić niuanse
    // zależności jak między ASML i półprzewodnikami oraz Nvidią i AVGO … doda jeszcze tło w postaci relacji … pokazałoby to nastroje rynkowe”)
    const TLO_ZASADY = `Tło i powiązania (pole "tlo" — na poziomie całej odpowiedzi, nie przy spółce). To dodatek do analizy każdej spółki: pokaż, jak spółki z zadania (i ważne spółki spoza niego, np. kluczowi dostawcy lub klienci) są ze sobą powiązane i w jakim nastroju jest rynek.
- relacje (pole "relacje"): kto jest czyim dostawcą, klientem, konkurentem lub partnerem — np. ASML dostarcza maszyny TSMC, Nvidia kupuje u TSMC, Broadcom konkuruje z Nvidią w układach do AI; przy każdej relacji: jak wyniki lub decyzje jednej spółki przenoszą się na drugą (np. „capex TSMC = zamówienia ASML za 1–2 lata”), siła zależności (np. udział klienta w przychodach) i źródło;
- tematy rynkowe (pole "tematy"): wspólne motywy, które ciągną lub ciążą kilku spółkom naraz (np. wydatki na centra danych AI, cykl pamięci, cła i kontrole eksportu do Chin, stopy procentowe, GLP-1), ich faza — "rośnie" (temat dopiero się rozkręca), "szczyt" (euforia, wszyscy o nim mówią, wyceny zakładają najlepszy scenariusz) albo "słabnie" — i co by go zakończyło;
- nastroje (pole "nastroje"): nastawienie rynku ogółem i w sektorach spółek z zadania, z datą i uzasadnieniem (przepływy, rewizje prognoz, wyceny na tle historii) — oddziel fakty od opinii;
- koncentracja (pole "koncentracja"): grupy spółek z zadania, które zależą od tego samego czynnika — gdybym miał kilka z nich naraz, de facto stawiam na jedną tezę;
- tylko potwierdzone relacje (raporty roczne — sekcje o klientach i dostawcach, komunikaty, media finansowe) z linkiem; domysły oznacz "brak źródła".`;
    const TLO_POLA = `"tlo": {"data": "RRRR-MM-DD", "podsumowanie": "2–4 zdania: co łączy te spółki i w jakim miejscu jest rynek", "nastroje": {"rynek": "bardzo pozytywne | pozytywne | neutralne | negatywne | bardzo negatywne", "opis": "…", "sektory": [{"sektor": "…", "nastawienie": "pozytywne | neutralne | negatywne", "dlaczego": "…", "zrodlo": "…"}]}, "tematy": [{"temat": "…", "spolki": ["TICKER"], "faza": "rośnie | szczyt | słabnie", "wplyw": "pozytywny | negatywny | mieszany", "opis": "…", "co_by_zakonczylo": "…", "zrodlo": "…"}], "relacje": [{"a": "TICKER", "b": "TICKER lub nazwa spoza zadania", "typ": "dostawca | klient | konkurent | partner", "opis": "A jest dla B … — jak to wpływa na wyniki", "sila": "duża | średnia | mała", "zrodlo": "link"}], "koncentracja": [{"spolki": ["TICKER"], "czynnik": "…", "opis": "…"}]}`;
    const ZAKRES = { kurs: ["kurs_vs_fundamenty", "sentyment"], miekka: ["analiza_miekka", "sentyment"], pelna: ["analiza_miekka", "kurs_vs_fundamenty", "sentyment"] };

    const czytaj = (st, k, d) => { try { const v = JSON.parse(st.getItem(k)); return v == null ? d : v; } catch { return d; } };
    const pisz = (st, k, v) => { try { st.setItem(k, JSON.stringify(v)); } catch { /* tryb prywatny */ } };
    const wybrane = (st) => { const v = czytaj(st, KEY_WYBOR, []); return Array.isArray(v) ? v : []; };
    const ustaw = (st, l) => pisz(st, KEY_WYBOR, [...new Set(l)]);
    const przelacz = (st, id) => { const l = wybrane(st); ustaw(st, l.includes(id) ? l.filter((x) => x !== id) : l.concat([id])); return !l.includes(id); };
    const norm = (t) => String(t || "").trim().toUpperCase();
    // ticker z odpowiedzi → [ticker, rynek z sufiksu]
    const rozbierz = (t) => { const s = norm(t), m = s.match(/^(.+)\.(US|WA|PL)$/); return m ? [m[1], m[2] === "US" ? "USA" : "GPW"] : [s, ""]; };

    /** Plik zadania. spolki = [{id: "USA:T", t, rynek, nazwa, opis, zakres: "kurs" | "miekka" | "pelna", rz (AI.rozjazd z ruchem) }], dzis = RRRR-MM-DD. */
    function zbuduj(spolki, dzis, id) {
        id = id || `Z${String(dzis).replace(/-/g, "")}-${Math.random().toString(36).slice(2, 6)}`;
        const c = AIx.czescMiekka({ r6: 0, r1: null, r3: null, werdykt: "odrzuc", slabe: [] }).czesci;
        // zasady kursu bez pierwszego zdania z liczbami jednej spółki (liczby każdej spółki są przy niej)
        const kursZ = c.kurs.zasady.replace(/^Kurs a fundamenty[^\n]*\n/, "Kurs a fundamenty (pole \"kurs_vs_fundamenty\"): wyjaśnij, co widzi rynek, czego nie widać jeszcze w sprawozdaniach (wzrost kursu i wynik mojej metody są przy spółce):\n");
        const pk = spolki.filter((s) => s.zakres === "kurs").length, pp = spolki.length - pk;
        const lista = spolki.map((s) => {
            const rz = s.rz, wpis = { ticker: s.t, rynek: s.rynek, nazwa: s.nazwa || s.t, zakres: ZAKRES[s.zakres] || ZAKRES.kurs, opis: s.opis || "" };
            if (rz && ZAKRES[s.zakres].includes("kurs_vs_fundamenty")) {
                wpis.kurs = [[rz.r6, "6 m"], [rz.r1, "12 m"], [rz.r3, "3 lata"]].filter(([v]) => v != null).map(([v, t]) => `${Math.round(v * 100)}% w ${t}`).join(", ");
                wpis.moja_metoda = { spelnia: "spełnia warunki metody", obserwuj: "spełnia część warunków metody", odrzuc: "nie spełnia warunków metody" }[rz.werdykt] || "brak danych";
                if (rz.slabe && rz.slabe.length) wpis.niespelnione = rz.slabe.slice(0, 6);
                if (rz.ruch) wpis.moje_twarde_dane = AIx.opisRuchu(rz.ruch);
            }
            if (s.w_portfelu) wpis.w_portfelu = true;
            return wpis;
        });
        return {
            aplikacja: "fundamenta", typ: "zadanie_ai", wersja: 1, zadanie: id, utworzono: dzis,
            dla_modelu: `To jest zadanie analizy ${spolki.length} spółek giełdowych. Pracuj według pola "jak_pracowac". Dziś jest ${dzis}.`,
            co_oddac: [
                "1. Teraz: krótki PLAN zwykłym tekstem (podział na paczki, przy każdej spółce jedno zdanie: co i gdzie sprawdzisz).",
                `2. Zaraz po planie: paczka 1 jako plik do pobrania fundamenta-wyniki-${id}-p1.json (jeden obiekt JSON według "format_odpowiedzi"; bez pliku — jeden blok \`\`\`json).`,
                `3. Po każdym moim „dalej”: kolejna paczka tak samo (-p2, -p3 …).`,
                `4. Na końcu: plik fundamenta-wyniki-${id}.json — wszystkie spółki, "ranking" i pełne "tlo".`,
                "Poza planem żadnych streszczeń ani analiz zwykłym tekstem — wszystko w pliku JSON.",
            ],
            jak_pracowac: [
                `Najpierw przeczytaj cały plik i odpowiedz krótkim PLANEM (zwykły tekst): podział spółek na paczki — najwyżej ${PACZKA.kurs} spółek, jeśli wszystkie w paczce mają zakres tylko "kurs_vs_fundamenty" + "sentyment", a najwyżej ${PACZKA.pelna}, jeśli którakolwiek ma "analiza_miekka"; przy każdej spółce jednym zdaniem, co sprawdzisz i gdzie (źródła). Spółki z tej samej branży lub z podobnym katalizatorem daj do jednej paczki, żeby je porównać.`,
                "Zaraz po planie zrób paczkę 1. Dla KAŻDEJ spółki osobno przeszukaj sieć (raporty i komunikaty spółki, rejestry, decyzje regulatorów, media finansowe) i przygotuj dokładnie te części, które są w jej polu \"zakres\", według \"zasady\" i \"pola\".",
                "Wynik każdej paczki oddaj jako PLIK DO POBRANIA fundamenta-wyniki-" + id + "-pN.json (N = numer paczki), utworzony narzędziem do plików / kodu (np. Python: json.dump(dane, plik, ensure_ascii=False, indent=1)). Plik = JEDEN poprawny obiekt JSON według \"format_odpowiedzi\" (tylko spółki z tej paczki). Gdy nie możesz utworzyć pliku: ten sam JSON w jednym bloku ```json, bez komentarzy, bez skrótów „…” i bez tekstu w środku. Nie opisuj wyników zwykłym tekstem — wszystko, także uzasadnienia, jest w polach JSON-a. Potem czekaj na moje „dalej” i rób następną paczkę.",
                "W każdej paczce dodaj pole \"tlo\" (zasady \"tlo\") dla jej spółek — relacje szukaj też z wcześniejszymi paczkami i ze spółkami spoza zadania.",
                "Po ostatniej paczce porównaj wszystkie spółki z częścią \"kurs_vs_fundamenty\" i ułóż \"ranking\" od największego do najmniejszego potencjału dalszego wzrostu. Zbuduj pełne \"tlo\" dla WSZYSTKICH spółek zadania naraz (połącz relacje i tematy z paczek, uzupełnij powiązania między paczkami). Potem utwórz plik do pobrania fundamenta-wyniki-" + id + ".json ze WSZYSTKIMI spółkami (połącz paczki, dołącz ranking i pełne \"tlo\"). Jeśli nie możesz utworzyć pliku, wypisz pełny JSON w jednym bloku ```json.",
                "Tylko potwierdzone fakty ze źródłami (link i data). Czego nie da się potwierdzić — \"brak źródła\" albo \"nie wiem\". Nie zmyślaj liczb ani dat. Pole \"ticker\" i \"rynek\" przepisz dokładnie z zadania, pole \"zadanie\" = " + id + ".",
                "Nie proponuj liczby pozycji, ich wielkości ani poziomów wyjścia — o tym decyduję sam.",
            ],
            podsumowanie: { spolek: spolki.length, tylko_kurs: pk, z_analiza_miekka: pp },
            zasady: { analiza_miekka: c.miekka.zasady, kurs_vs_fundamenty: kursZ, sentyment: c.sentyment.zasady, tlo: TLO_ZASADY },
            pola: { analiza_miekka: c.miekka.pola.trim(), kurs_vs_fundamenty: c.kurs.pola, sentyment: c.sentyment.pola, tlo: TLO_POLA },
            format_odpowiedzi: `{"zadanie": "${id}", "model": "nazwa i wersja modelu AI", "data": "RRRR-MM-DD", "paczka": "1/3", "ranking": ["TICKER", "…"], "tlo": {…pola z "pola.tlo"…}, "spolki": [{"ticker": "TICKER", "rynek": "USA | GPW", …pola z "pola" dla części z "zakres" tej spółki (analiza_miekka = pola "oceny", "ryzyka", "model_biznesowy" itd. bezpośrednio w obiekcie spółki)…}]}`,
            spolki: lista,
        };
    }

    /** Krótka wiadomość do wklejenia w czacie razem z plikiem (albo z całym zadaniem jako tekstem — `zTekstem`). */
    // użytkownik, grudzień 2026: „model GPT musi to oddać w pliku … bo robi to jako tekst, zawsze musisz napisać, co chcesz dostać w zamian”
    function wiadomosc(z, zTekstem) {
        const id = z.zadanie;
        const w = `Jesteś doświadczonym analitykiem giełdowym z dostępem do internetu. ${zTekstem ? "Poniżej" : "W załączniku"} plik zadania ${id} (JSON, ${z.spolki.length} spółek). Przeczytaj go w całości i pracuj według pól "jak_pracowac", "zasady" i "pola".

CO MASZ MI ODDAĆ (ważne — nie opisuj wyników zwykłym tekstem):
1. Teraz: krótki PLAN zwykłym tekstem — podział spółek na paczki i przy każdej spółce jedno zdanie, co i gdzie sprawdzisz.
2. Zaraz po planie: wynik paczki 1 jako PLIK DO POBRANIA fundamenta-wyniki-${id}-p1.json. Utwórz go narzędziem do plików / kodu (np. Python: json.dump(dane, plik, ensure_ascii=False, indent=1)). Plik to JEDEN obiekt JSON dokładnie w formacie z pola "format_odpowiedzi" zadania, z polem "zadanie": "${id}". Jeśli nie możesz utworzyć pliku, wypisz ten sam JSON w jednym bloku \`\`\`json — bez komentarzy, bez skrótów „…”, bez tekstu w środku.
3. Po każdym moim „dalej”: następna paczka tak samo (plik -p2, -p3 …).
4. Na końcu: plik fundamenta-wyniki-${id}.json ze WSZYSTKIMI spółkami, polem "ranking" i pełnym polem "tlo" (powiązania, tematy, nastroje, koncentracja).
Poza planem nie pisz streszczeń ani analiz tekstem — uzasadnienia i źródła mają być w polach JSON-a. Odpowiadaj po polsku.`;
        return zTekstem ? w + "\n\n" + JSON.stringify(z, null, 1) : w;
    }

    // wszystkie obiekty JSON z polem „spolki” w tekście (kilka paczek wklejonych naraz)
    function obiekty(tekst) {
        const wynik = [];
        let t = String(tekst || "");
        for (let i = 0; i < 50; i++) {
            const z = AIx.znajdzJSON(t, false, "spolki");
            if (!z || !Array.isArray(z.dane.spolki)) break;
            wynik.unshift(z.dane);
            if (z.start == null || z.start <= 0 || z.start >= t.length) break;
            t = t.slice(0, z.start);   // znajdzJSON zwraca ostatni pasujący — szukamy dalej przed nim
        }
        return wynik;
    }

    /** Rozdziela plik wyników (albo wklejone paczki) na spółki. `zadania` = {id: {spolki: [ids]}}, `znane` = ids, gdy wynik nie ma swojego zadania.
        → {model, zadanie, wpisy: [{id, tekst}], brak (ids zadania bez wpisu), obce (tickery spoza zadania)} albo null. */
    function rozdziel(tekst, zadania, znane) {
        const ob = obiekty(tekst);
        if (!ob.length) return null;
        const zid = ob.map((d) => d.zadanie).find(Boolean) || "";
        const zad = zid && zadania && zadania[zid];
        const pula = (zad ? zad.spolki : znane) || [];
        const model = String(ob.map((d) => d.model).find(Boolean) || "").trim();
        const rank = [];
        ob.forEach((d) => (Array.isArray(d.ranking) ? d.ranking : []).forEach((t) => { const r = rozbierz(t)[0]; if (!rank.includes(r)) rank.push(r); }));
        const wpisy = new Map(), obce = [];
        ob.forEach((d) => d.spolki.forEach((s) => {
            if (!s || typeof s !== "object") return;
            const [t, rSuf] = rozbierz(s.ticker), rynek = norm(s.rynek) === "GPW" ? "GPW" : norm(s.rynek) === "USA" ? "USA" : rSuf;
            const kand = pula.filter((x) => x.split(":")[1] === t && (!rynek || x.split(":")[0] === rynek));
            const id = kand.length === 1 ? kand[0] : !pula.length && rynek ? rynek + ":" + t : null;
            if (!id) { obce.push(t); return; }
            const o = Object.assign({}, s);
            delete o.ticker; delete o.rynek;
            if (!o.oceny && !o.kurs_vs_fundamenty) { obce.push(t + " (bez ocen i kursu)"); return; }
            if (o.kurs_vs_fundamenty && rank.includes(t)) o.kurs_vs_fundamenty = Object.assign({}, o.kurs_vs_fundamenty, { miejsce: rank.indexOf(t) + 1 });
            o.model = o.model || d.model || model;
            wpisy.set(id, { id, tekst: JSON.stringify(o) });   // ta sama spółka w kilku paczkach → ostatnia wygrywa
        }));
        const w = [...wpisy.values()];
        const tlo = ob.reduce((a, d) => scalTlo(a, normTlo(d.tlo)), null);
        return { model, zadanie: zid, znaneZadanie: !!zad, wpisy: w, tlo, brak: (zad ? zad.spolki : []).filter((x) => !wpisy.has(x)), obce };
    }

    /** Zapamiętuje zadanie (ostatnie 10), żeby wyniki dało się sprawdzić z jego listą spółek. */
    function zapamietaj(st, z) {
        const all = czytaj(st, KEY_ZADANIA, {});
        all[z.zadanie] = { utworzono: z.utworzono, spolki: z.spolki.map((s) => s.rynek + ":" + s.ticker) };
        const klucze = Object.keys(all).sort((a, b) => String(all[b].utworzono).localeCompare(String(all[a].utworzono)) || b.localeCompare(a));
        klucze.slice(10).forEach((k) => delete all[k]);
        pisz(st, KEY_ZADANIA, all);
        return all;
    }
    const zadania = (st) => czytaj(st, KEY_ZADANIA, {});

    // ---- tło: normalizacja, łączenie paczek, zapis, widok ----
    const txt = (x) => x == null ? "" : String(x).trim();
    const tab = (x) => Array.isArray(x) ? x : [];
    const bez = (s) => txt(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ł/g, "l");
    const tick = (t) => rozbierz(t)[0];
    const nast = (v) => { const b = bez(v); return /bardzo poz/.test(b) ? "bardzo_poz" : /bardzo neg/.test(b) ? "bardzo_neg" : /^poz|^pos/.test(b) ? "poz" : /^neg/.test(b) ? "neg" : /^neu/.test(b) ? "neu" : ""; };
    const faza = (v) => { const b = bez(v); return /^ros|^rozk|^pocz|^wcz/.test(b) ? "rosnie" : /^szcz|^eufor|^pik/.test(b) ? "szczyt" : /^slab|^wyg|^spad/.test(b) ? "slabnie" : ""; };
    const typRel = (v) => { const b = bez(v); return /^dost/.test(b) ? "dostawca" : /^klie|^odbior/.test(b) ? "klient" : /^konk/.test(b) ? "konkurent" : /^part|^wspol/.test(b) ? "partner" : "inne"; };
    const sila = (v) => { const b = bez(v); return /^du|^wys|^high/.test(b) ? "duza" : /^sr|^med/.test(b) ? "srednia" : /^ma|^nis|^low/.test(b) ? "mala" : ""; };
    /** Pole "tlo" z odpowiedzi → stały kształt (albo null). */
    function normTlo(t) {
        if (!t || typeof t !== "object") return null;
        const n = t.nastroje && typeof t.nastroje === "object" ? t.nastroje : {};
        const o = {
            data: txt(t.data), podsumowanie: txt(t.podsumowanie),
            nastroje: { rynek: nast(n.rynek), opis: txt(n.opis), sektory: tab(n.sektory).filter((x) => x && txt(x.sektor)).map((x) => ({ sektor: txt(x.sektor), nast: nast(x.nastawienie), dlaczego: txt(x.dlaczego), zrodlo: txt(x.zrodlo) })) },
            tematy: tab(t.tematy).filter((x) => x && txt(x.temat)).map((x) => ({ temat: txt(x.temat), spolki: tab(x.spolki).map(tick).filter(Boolean), faza: faza(x.faza),
                wplyw: /^neg/.test(bez(x.wplyw)) ? "neg" : /^miesz/.test(bez(x.wplyw)) ? "mix" : /^poz/.test(bez(x.wplyw)) ? "poz" : "", opis: txt(x.opis), koniec: txt(x.co_by_zakonczylo), zrodlo: txt(x.zrodlo) })),
            relacje: tab(t.relacje).filter((x) => x && txt(x.a) && txt(x.b)).map((x) => ({ a: tick(x.a), b: tick(x.b), typ: typRel(x.typ), opis: txt(x.opis), sila: sila(x.sila), zrodlo: txt(x.zrodlo) })),
            koncentracja: tab(t.koncentracja).filter((x) => x && tab(x.spolki).length).map((x) => ({ spolki: tab(x.spolki).map(tick), czynnik: txt(x.czynnik), opis: txt(x.opis) })),
        };
        return o.podsumowanie || o.nastroje.rynek || o.tematy.length || o.relacje.length || o.koncentracja.length ? o : null;
    }
    /** Łączy tło kilku paczek: późniejsza wygrywa przy tym samym temacie / relacji / sektorze, podsumowanie i nastroje z ostatniej. */
    function scalTlo(a, b) {
        if (!a) return b; if (!b) return a;
        const pol = (x, y, k) => { const m = new Map(); x.concat(y).forEach((e) => m.set(k(e), e)); return [...m.values()]; };
        return { data: b.data || a.data, podsumowanie: b.podsumowanie || a.podsumowanie,
            nastroje: { rynek: b.nastroje.rynek || a.nastroje.rynek, opis: b.nastroje.opis || a.nastroje.opis, sektory: pol(a.nastroje.sektory, b.nastroje.sektory, (e) => bez(e.sektor)) },
            tematy: pol(a.tematy, b.tematy, (e) => bez(e.temat)), relacje: pol(a.relacje, b.relacje, (e) => [e.a, e.b].sort().join("|") + "|" + e.typ),
            koncentracja: pol(a.koncentracja, b.koncentracja, (e) => e.spolki.slice().sort().join("|")) };
    }
    /** Zapisuje tło (ten sam model i zadanie = nowsze łączy się ze starszym); trzyma 10 ostatnich. */
    function zapiszTlo(st, roz, model, data) {
        if (!roz || !roz.tlo) return null;
        const all = czytaj(st, KEY_TLO, {}), k = (roz.zadanie || "bez-zadania-" + data) + "|" + (model || "model");
        all[k] = { zadanie: roz.zadanie || "", model: model || "", data, tlo: scalTlo(all[k] && all[k].tlo, roz.tlo), spolki: [...new Set(((all[k] || {}).spolki || []).concat(roz.wpisy.map((w) => w.id)))] };
        Object.keys(all).sort((x, y) => String(all[y].data).localeCompare(String(all[x].data))).slice(10).forEach((x) => delete all[x]);
        pisz(st, KEY_TLO, all);
        return all[k];
    }
    /** Zapisane analizy tła, najnowsze pierwsze. */
    const tla = (st) => Object.values(czytaj(st, KEY_TLO, {})).filter((x) => x && x.tlo).sort((a, b) => String(b.data).localeCompare(String(a.data)));
    /** Tło jednej spółki ze wszystkich zapisanych analiz: relacje, tematy i grupy koncentracji z jej tickerem (najnowsze wygrywają). */
    function tloSpolki(st, t) {
        const T = tick(t), l = tla(st).filter((x) => x.tlo.relacje.some((r) => r.a === T || r.b === T) || x.tlo.tematy.some((e) => e.spolki.includes(T)) || x.tlo.koncentracja.some((e) => e.spolki.includes(T)));
        if (!l.length) return null;
        const t2 = l.slice().reverse().reduce((a, x) => scalTlo(a, x.tlo), null);
        return { data: l[0].data, model: [...new Set(l.map((x) => x.model))].join(", "), tlo: { data: t2.data, podsumowanie: "", nastroje: { rynek: "", opis: "", sektory: [] },
            relacje: t2.relacje.filter((r) => r.a === T || r.b === T), tematy: t2.tematy.filter((e) => e.spolki.includes(T)), koncentracja: t2.koncentracja.filter((e) => e.spolki.includes(T)) } };
    }

    const NAST = { bardzo_poz: ["bardzo pozytywne", "dobry"], poz: ["pozytywne", "dobry"], neu: ["neutralne", "neutr"], neg: ["negatywne", "zly"], bardzo_neg: ["bardzo negatywne", "zly"] };
    const FAZA_T = { rosnie: ["temat rośnie", "dobry"], szczyt: ["szczyt / euforia", "uwaga"], slabnie: ["temat słabnie", "zly"] };
    const REL = { dostawca: "dostarcza dla", klient: "kupuje od", konkurent: "konkuruje z", partner: "współpracuje z", inne: "powiązana z" };
    const SILA = { duza: "duża zależność", srednia: "średnia", mala: "mała" };
    /** Widok tła (Analiza i karta spółki). `t` = ticker: zaznacza go w relacjach; `linkuj(t)` → URL karty albo "". */
    function tloHTML(x, esc, opcje) {
        const o = opcje || {}, tl = x && x.tlo;
        if (!tl) return "";
        const pil = (s, d) => s ? `<span class="pill ${d[s][1]}">${esc(d[s][0])}</span>` : "";
        const tk = (t) => { const u = o.linkuj && o.linkuj(t); const b = t === o.t ? `<b>${esc(t)}</b>` : esc(t); return u ? `<a href="${esc(u)}">${b}</a>` : b; };
        const zr = (z) => z ? (/^https?:\/\//.test(z) ? ` <a class="mut male" href="${esc(z)}" target="_blank" rel="noopener">źródło</a>` : ` <small class="mut">(${esc(z)})</small>`) : ' <small class="minus">brak źródła</small>';
        const n = tl.nastroje;
        return `<div class="tlo">
          ${tl.podsumowanie ? `<p>${esc(tl.podsumowanie)}</p>` : ""}
          ${n.rynek || n.sektory.length ? `<div class="tlo-nast"><b>Nastroje</b>${n.rynek ? ` rynek: ${pil(n.rynek, NAST)}` : ""}${n.opis ? ` <span class="male">${esc(n.opis)}</span>` : ""}
            ${n.sektory.length ? `<ul class="male">${n.sektory.map((e) => `<li>${esc(e.sektor)}: ${pil(e.nast, NAST)} ${esc(e.dlaczego)}${e.zrodlo ? zr(e.zrodlo) : ""}</li>`).join("")}</ul>` : ""}</div>` : ""}
          ${tl.tematy.length ? `<h4>Tematy rynkowe</h4><div class="tlo-tematy">${tl.tematy.map((e) => `<div class="tlo-temat ${e.wplyw}"><b>${esc(e.temat)}</b> ${pil(e.faza, FAZA_T)}
              <div class="male">${e.spolki.map(tk).join(", ")}</div><p class="male">${esc(e.opis)}${e.koniec ? `<br><span class="mut">Co by go zakończyło: ${esc(e.koniec)}</span>` : ""}${zr(e.zrodlo)}</p></div>`).join("")}</div>` : ""}
          ${tl.relacje.length ? `<h4>Powiązania między spółkami</h4><ul class="tlo-rel male">${tl.relacje.map((e) => `<li>${tk(e.a)} <span class="mut">${REL[e.typ]}</span> ${tk(e.b)}${e.sila ? ` <small class="mut">· ${SILA[e.sila]}</small>` : ""}${e.opis ? ` — ${esc(e.opis)}` : ""}${zr(e.zrodlo)}</li>`).join("")}</ul>` : ""}
          ${tl.koncentracja.length ? `<h4>Koncentracja — jedna teza w kilku spółkach</h4>${tl.koncentracja.map((e) => `<p class="prz-uwaga male">⚠ ${e.spolki.map(tk).join(", ")}${e.czynnik ? ` — ${esc(e.czynnik)}` : ""}${e.opis ? `: ${esc(e.opis)}` : ""}</p>`).join("")}` : ""}
          <small class="mut">${esc(x.model || "")}${x.data ? " · " + esc(x.data) : ""}${x.zadanie ? " · zadanie " + esc(x.zadanie) : ""}</small></div>`;
    }

    const API = { KEY_WYBOR, KEY_ZADANIA, KEY_TLO, PACZKA, ZAKRES, normTlo, scalTlo, zapiszTlo, tla, tloSpolki, tloHTML, wybrane, ustaw, przelacz, zbuduj, wiadomosc, rozdziel, zapamietaj, zadania, obiekty };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.ZAD = API;
})(typeof window !== "undefined" ? window : this);
