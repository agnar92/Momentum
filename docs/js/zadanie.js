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
            jak_pracowac: [
                `Najpierw przeczytaj cały plik i odpowiedz krótkim PLANEM (zwykły tekst): podział spółek na paczki — najwyżej ${PACZKA.kurs} spółek, jeśli wszystkie w paczce mają zakres tylko "kurs_vs_fundamenty" + "sentyment", a najwyżej ${PACZKA.pelna}, jeśli którakolwiek ma "analiza_miekka"; przy każdej spółce jednym zdaniem, co sprawdzisz i gdzie (źródła). Spółki z tej samej branży lub z podobnym katalizatorem daj do jednej paczki, żeby je porównać.`,
                "Zaraz po planie zrób paczkę 1. Dla KAŻDEJ spółki osobno przeszukaj sieć (raporty i komunikaty spółki, rejestry, decyzje regulatorów, media finansowe) i przygotuj dokładnie te części, które są w jej polu \"zakres\", według \"zasady\" i \"pola\".",
                "Wynik każdej paczki podaj jako JEDEN poprawny obiekt JSON według \"format_odpowiedzi\" (tylko spółki z tej paczki), bez tekstu przed ani po. Potem czekaj na moje „dalej” i rób następną paczkę.",
                "Po ostatniej paczce porównaj wszystkie spółki z częścią \"kurs_vs_fundamenty\" i ułóż \"ranking\" od największego do najmniejszego potencjału dalszego wzrostu. Potem utwórz plik do pobrania fundamenta-wyniki-" + id + ".json ze WSZYSTKIMI spółkami (połącz paczki, dołącz ranking). Jeśli nie możesz utworzyć pliku, wypisz pełny JSON.",
                "Tylko potwierdzone fakty ze źródłami (link i data). Czego nie da się potwierdzić — \"brak źródła\" albo \"nie wiem\". Nie zmyślaj liczb ani dat. Pole \"ticker\" i \"rynek\" przepisz dokładnie z zadania, pole \"zadanie\" = " + id + ".",
                "Nie proponuj liczby pozycji, ich wielkości ani poziomów wyjścia — o tym decyduję sam.",
            ],
            podsumowanie: { spolek: spolki.length, tylko_kurs: pk, z_analiza_miekka: pp },
            zasady: { analiza_miekka: c.miekka.zasady, kurs_vs_fundamenty: kursZ, sentyment: c.sentyment.zasady },
            pola: { analiza_miekka: c.miekka.pola.trim(), kurs_vs_fundamenty: c.kurs.pola, sentyment: c.sentyment.pola },
            format_odpowiedzi: `{"zadanie": "${id}", "model": "nazwa i wersja modelu AI", "data": "RRRR-MM-DD", "paczka": "1/3", "ranking": ["TICKER", "…"], "spolki": [{"ticker": "TICKER", "rynek": "USA | GPW", …pola z "pola" dla części z "zakres" tej spółki (analiza_miekka = pola "oceny", "ryzyka", "model_biznesowy" itd. bezpośrednio w obiekcie spółki)…}]}`,
            spolki: lista,
        };
    }

    /** Krótka wiadomość do wklejenia w czacie razem z plikiem (albo z całym zadaniem jako tekstem — `zTekstem`). */
    function wiadomosc(z, zTekstem) {
        const w = `Jesteś doświadczonym analitykiem giełdowym z dostępem do internetu. ${zTekstem ? "Poniżej" : "W załączniku"} plik zadania ${z.zadanie} (${z.spolki.length} spółek). Przeczytaj go w całości i pracuj dokładnie według pola "jak_pracowac": najpierw krótki plan z podziałem na paczki, potem paczka 1 jako sam JSON. Odpowiadaj po polsku.`;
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
        return { model, zadanie: zid, znaneZadanie: !!zad, wpisy: w, brak: (zad ? zad.spolki : []).filter((x) => !wpisy.has(x)), obce };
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

    const API = { KEY_WYBOR, KEY_ZADANIA, PACZKA, ZAKRES, wybrane, ustaw, przelacz, zbuduj, wiadomosc, rozdziel, zapamietaj, zadania, obiekty };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.ZAD = API;
})(typeof window !== "undefined" ? window : this);
