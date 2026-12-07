/* Analiza miękka przez AI (krok „Biznes” i „Ryzyka”): prompt prosi wyłącznie o JSON z odpowiedziami na pytania, których nie ma
   w sprawozdaniach finansowych; aplikacja zamienia go w kafelki do akceptacji.
   Użytkownik, grudzień 2026: „poproś go o samego jsona … te, które są na 100% do potwierdzenia, automatycznie po prostu akceptuj od razu”
   → pewność „wysoka” i jednoznaczna odpowiedź = przyjęte automatycznie; reszta czeka na decyzję. Werdyktu metody to nie zmienia. */
"use strict";
(function (root) {
    // wszystkie pytania z kroku 5 (s. 249–251); „model” i „czynniki” to zrozumienie użytkownika — AI je opisuje, ale nigdy nie przyjmuje samo
    const PYT_AI = [
        ["rynek", "Rosnący, perspektywiczny rynek", "Czy rynek, na którym działa spółka, rośnie i ma długoterminowe prognozy wzrostu (a nie zwija się jak wydobycie węgla)? Podaj prognozę tempa wzrostu rynku i jej źródło."],
        ["monopol", "Rdzeń biznesu: monopol lub oligopol", "Czy rdzeń biznesu to monopol lub oligopol — bardzo silna pozycja albo biznes ekstremalnie trudny do skopiowania? Kto jest głównym konkurentem i jaki ma udział?"],
        ["ekspansja", "Udana ekspansja zagraniczna lub daleki sufit", "Czy ekspansja zagraniczna się udaje albo czy sufit rozwoju na rodzimym rynku jest jeszcze daleko?"],
        ["powtarzalne", "Przychody powtarzalne", "Jaka część przychodów się powtarza (serwis, materiały zużywalne, abonamenty — model „żyletki i ostrza”)? tak = istotna część."],
        ["fosa", "Przewaga konkurencyjna (fosa)", "Czy spółka ma konkretną, trwałą przewagę konkurencyjną (wyłączność, efekt sieciowy, marka, koszty zmiany dostawcy)?"],
        ["pole", "Duże pole do rozwoju", "Czy przed spółką są na lata nowi klienci, produkty i rynki?"],
        ["model", "Rozumiem, na czym spółka zarabia", "Na czym spółka zarabia, kto jest klientem, które segmenty dają większość przychodów i zysku? tak = model da się prosto opisać w 2–3 zdaniach."],
        ["czynniki", "Wiem, od czego zależą przyszłe wyniki", "Od jakich mierzalnych wskaźników zależą przyszłe wyniki (np. liczba urządzeń, zabiegów, sklepów, klientów)? tak = da się je wskazać."],
        ["zarzad", "Zarząd spełnia obietnice", "Jakie cele i prognozy zarząd ogłaszał w ostatnich latach (konferencje, wywiady, strategia) i czy je dowiózł?"],
        ["niecykliczna", "Wyniki nie zależą głównie od cyklu", "Czy wzrost jest organiczny, a wyniki NIE zależą głównie od cyklu koniunkturalnego lub chwilowo dobrych warunków (np. banki przy wysokich stopach)? tak = niecykliczna."],
    ];
    const RECZNE = new Set(["model", "czynniki"]);          // zawsze do przeczytania i akceptacji przez użytkownika
    const RYZ_AI = [
        ["konkurent", "Wejście na rynek silnego, zagranicznego konkurenta"],
        ["regulacje", "Odgórne zmiany regulacyjne"],
        ["waluty", "Mocne wahania kursów walut"],
        ["wizerunek", "Wtopa wizerunkowa"],
    ];
    const PUNKT = { tak: 1, czesciowo: 0.5, nie: 0 };

    // kurs rośnie mimo słabych fundamentów (użytkownik, grudzień 2026, Moderna: „cena rośnie jak szalona, a fundamenty są bardzo słabe …
    // co rynek widzi, czego fundamenty nie widzą — analiza miękka powinna powiedzieć, o co chodzi”). Nasz próg: +50 % w 12 miesięcy przy werdykcie „odrzuć”.
    const ROZJAZD = { r1: 0.5 };
    const CHARAKTER = {
        zmiana_biznesu: "realna zmiana biznesu (nowy produkt, kontrakt, zwrot w wynikach)",
        oczekiwania: "oczekiwania na przyszłe wyniki (jeszcze nie w liczbach)",
        przejecie: "przejęcie, fuzja, wydzielenie lub skup akcji",
        sentyment: "sentyment i spekulacja (moda, krótka sprzedaż, inwestorzy detaliczni)",
        odbicie: "odbicie po wcześniejszym dużym spadku",
    };
    /** Czy pytać AI, dlaczego kurs rośnie: `o` = wynik metody (k.metoda). `wymus` = pytaj zawsze (lista „top 10 wzrostów 6 m” w zakładce Analiza —
        użytkownik, grudzień 2026: „może mamy okazję, w którą warto zainwestować, a fundamenty jeszcze nie nadążyły”).
        Zwraca {r6, r1, r3, werdykt, slabe: [nazwy niespełnionych warunków]} albo null. */
    function rozjazd(o, wymus) {
        const k = o && o.kurs;
        if (!k) return null;
        if (!wymus && (k.r1 == null || k.r1 < ROZJAZD.r1 || o.werdykt !== "odrzuc")) return null;
        if (wymus && k.r6 == null && k.r1 == null) return null;
        const slabe = (o.skaner || []).concat((o.historia || []).slice(0, 3)).filter((c) => c.s === "nie" || c.s === "brak").map((c) => c.n);
        const n = (x) => x == null ? null : x;
        return { r6: n(k.r6), r1: n(k.r1), r3: n(k.r3), werdykt: o.werdykt || "", slabe };
    }
    const WERDYKT_TXT = { spelnia: "spełnia warunki metody", obserwuj: "spełnia część warunków metody", odrzuc: "nie spełnia warunków metody" };
    const charakter = (v) => {
        const s = bezOgonkow(v);
        return /zmian|biznes|produkt|kontrakt|zwrot/.test(s) ? "zmiana_biznesu" : /oczek|przysz|prognoz/.test(s) ? "oczekiwania"
            : /przej|fuzj|wydziel|skup|m&a/.test(s) ? "przejecie" : /senty|spekul|short|squeeze|moda|hype|detal/.test(s) ? "sentyment"
                : /odbic|odbij|rebound/.test(s) ? "odbicie" : "";
    };

    const bezOgonkow = (s) => String(s == null ? "" : s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l").trim();
    function ocena(v) {
        if (v === true) return "tak";
        if (v === false) return "nie";
        const s = bezOgonkow(v);
        if (s.includes("|")) return "nie_wiem";              // model przepisał szablon („tak | częściowo | nie | nie wiem”) — to nie jest odpowiedź
        if (/^(tak|yes|ok|spelnia)/.test(s)) return "tak";
        if (/^(czesc|partial|srednio|umiarkowan)/.test(s)) return "czesciowo";
        if (/^nie ?wiem|brak danych|unknown/.test(s)) return "nie_wiem";
        if (/^(nie|no)\b/.test(s)) return "nie";
        return "nie_wiem";
    }
    function ryzyko(v) {
        const s = bezOgonkow(v);
        if (/trwal|permanent/.test(s)) return "trwale";
        if (/przejsc|tempor|umiarkowan/.test(s)) return "przejsciowe";
        if (/nie ?dotyczy|^nie\b|brak|none/.test(s)) return "nie";
        return "";
    }
    const pewnosc = (v) => { const s = bezOgonkow(v); if (s.includes("|")) return ""; return /^wys|^high|^100/.test(s) ? "wysoka" : /^sre|^med/.test(s) ? "srednia" : /^nis|^low/.test(s) ? "niska" : ""; };

    /** Czyści JSON skopiowany jako sformatowany tekst (np. z ChatGPT): encje HTML (&#x20; &nbsp;), „\\” na końcu linii (twardy podział
        w markdown) i ucieczki markdown typu https\\://www\\.sec.gov albo do\\_sledzenia — w JSON to błędne sekwencje, więc JSON.parse odrzucał całość. */
    function oczysc(t) {
        return String(t || "")
            .replace(/&#x([0-9a-f]+);/gi, (m, h) => String.fromCodePoint(parseInt(h, 16)))
            .replace(/&#(\d+);/g, (m, d) => String.fromCodePoint(+d))
            .replace(/&nbsp;/g, " ").replace(/&quot;/g, "\"").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&")
            .replace(/\u00a0/g, " ")
            .replace(/\\([\s\S])/g, (m, c) => "\"\\/bfnrtu".includes(c) ? m : c);
    }

    // pierwszy pełny obiekt { … } zaczynający się od pozycji i (z uwzględnieniem napisów)
    function obiektOd(t, i) {
        let gl = 0, nap = false, esc = false;
        for (let j = i; j < t.length; j++) {
            const c = t[j];
            if (nap) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === "\"") nap = false; continue; }
            if (c === "\"") nap = true;
            else if (c === "{") gl++;
            else if (c === "}" && --gl === 0) return t.slice(i, j + 1);
        }
        return null;
    }

    /** Znajduje JSON z polem "oceny" (blok ```json albo surowy obiekt, ostatni pasujący). Zwraca {dane, start, koniec} albo null.
        `pole` (opcjonalnie) = inne wymagane pole, np. "kurs_vs_fundamenty" (odpowiedź tylko na pytanie „co widzi rynek”). */
    function znajdzJSON(tekst, czysty, pole) {
        pole = pole || "oceny";
        const t = String(tekst || "");
        const kandydaci = [];
        const re = /```(?:json)?\s*([\s\S]*?)```/g;
        let m;
        while ((m = re.exec(t))) kandydaci.push({ s: m[1], start: m.index, koniec: m.index + m[0].length });
        for (let i = t.indexOf("{"); i >= 0; i = t.indexOf("{", i + 1)) {
            const o = obiektOd(t, i);
            if (o && o.includes(`"${pole}"`)) { kandydaci.push({ s: o, start: i, koniec: i + o.length }); i += o.length - 1; }
        }
        for (const k of kandydaci.reverse()) {
            try {
                const d = JSON.parse(k.s.trim());
                if (d && typeof d === "object" && d[pole]) return { dane: d, start: k.start, koniec: k.koniec };
            } catch { /* to nie był poprawny JSON */ }
        }
        return czysty ? null : znajdzJSON(oczysc(t), true, pole);
    }

    const liczba = (x) => x === null || x === undefined || x === "" || !Number.isFinite(Number(x)) ? null : Number(x);

    const wplyw = (v) => { const s = bezOgonkow(v); return /^du|^wys|^high|^big/.test(s) ? "duzy" : /^sre|^med/.test(s) ? "sredni" : /^mal|^nis|^low|^small/.test(s) ? "maly" : ""; };
    function celRynku(c) {
        if (!c || typeof c !== "object") return null;
        const l = (x) => { const v = typeof x === "string" ? Number(x.replace(/\s/g, "").replace(",", ".")) : x; return Number.isFinite(v) && v > 0 ? v : null; };
        const r = { srednia: l(c.srednia), niska: l(c.niska), wysoka: l(c.wysoka), waluta: String(c.waluta || "").toUpperCase().slice(0, 3), n: l(c.liczba_analitykow),
            data: String(c.data || ""), zrodlo: String(c.zrodlo || ""), zaklada: String(c.co_zaklada_cena || "") };
        return r.srednia || r.zaklada ? r : null;
    }
    function spekulacja(x) {
        if (!x || typeof x !== "object") return null;
        const t = (v) => v == null ? "" : String(v);
        const w = Number(typeof x.wielkosc_proc_portfela === "string" ? x.wielkosc_proc_portfela.replace(",", ".").replace(/[^\d.]/g, "") : x.wielkosc_proc_portfela);
        const r = { warto: ocena(x.warto), uzasadnienie: t(x.uzasadnienie), proc: Number.isFinite(w) && w > 0 ? w : null, wejscie: t(x.wejscie),
            zysk: t(x.realizacja_zysku), strata: t(x.wyjscie_ze_strata), horyzont: t(x.horyzont) };
        return r.warto || r.uzasadnienie ? r : null;
    }
    const NASTAWIENIE = { bardzo_pozytywne: "bardzo pozytywne", pozytywne: "pozytywne", neutralne: "neutralne", negatywne: "negatywne", bardzo_negatywne: "bardzo negatywne" };
    function sentyment(x) {
        if (!x || typeof x !== "object") return null;
        const t = (v) => v == null ? "" : String(v), b = bezOgonkow(x.nastawienie).replace(/\s+/g, "_");
        const nast = b.startsWith("bardzo_poz") ? "bardzo_pozytywne" : b.startsWith("bardzo_neg") ? "bardzo_negatywne" : /^poz/.test(b) ? "pozytywne" : /^neg/.test(b) ? "negatywne" : /^neu/.test(b) ? "neutralne" : "";
        const zn = (v) => { const s = bezOgonkow(v); return /^prze/.test(s) ? "przelomowe" : /^ist/.test(s) ? "istotne" : /^mar/.test(s) ? "marginalne" : ""; };
        const newsy = (Array.isArray(x.newsy) ? x.newsy : []).map((n) => n && typeof n === "object" ? { data: t(n.data), news: t(n.news), znaczenie: zn(n.znaczenie), wplyw: t(n.wplyw_na_przychody),
            potw: ocena(n.potwierdzone), zrodlo: t(n.zrodlo) } : { data: "", news: t(n), znaczenie: "", wplyw: "", potw: "", zrodlo: "" }).filter((n) => n.news);
        const r = { nast, newsy, w_cenie: ocena(x.czy_w_cenie), jak_dlugo: t(x.jak_dlugo), podsumowanie: t(x.podsumowanie), pewnosc: pewnosc(x.pewnosc) };
        return nast || newsy.length || r.podsumowanie ? r : null;
    }
    /** Ujednolica dane z JSON: oceny 10 pytań, ryzyka, opis modelu, czynniki, segmenty, SWOT, KPI, obietnice zarządu, wzrost 3–5 lat, prognoza zysku. */
    function normalizuj(d) {
        const tab = (x) => Array.isArray(x) ? x : [];
        const txt = (x) => x == null ? "" : String(x);
        const oceny = {};
        PYT_AI.forEach(([k]) => {
            const o = (d.oceny || {})[k];
            if (o == null) return;
            const obj = typeof o === "object" ? o : { ocena: o };
            oceny[k] = { ocena: ocena(obj.ocena), uzasadnienie: txt(obj.uzasadnienie), pewnosc: pewnosc(obj.pewnosc), zrodla: tab(obj.zrodla).map(txt).filter(Boolean) };
        });
        const ryzyka = {};
        RYZ_AI.forEach(([k]) => {
            const o = (d.ryzyka || {})[k];
            if (o == null) return;
            const obj = typeof o === "object" ? o : { ocena: o };
            ryzyka[k] = { ocena: ryzyko(obj.ocena), uzasadnienie: txt(obj.uzasadnienie), pewnosc: pewnosc(obj.pewnosc) };
        });
        const segmenty = tab(d.segmenty).map((s) => ({ nazwa: txt(s.nazwa), udzial: Number(s.udzial_proc) })).filter((s) => s.nazwa && Number.isFinite(s.udzial) && s.udzial > 0);
        const sw = d.swot || {};
        const swot = { mocne: tab(sw.mocne).map(txt), slabe: tab(sw.slabe).map(txt), szanse: tab(sw.szanse).map(txt), zagrozenia: tab(sw.zagrozenia).map(txt) };
        const obietnice = tab(d.prognozy_zarzadu).map((p) => ({ data: txt(p.data), obietnica: txt(p.obietnica), wynik: bezOgonkow(p.czy_dowiezione) }))
            .map((p) => Object.assign(p, { wynik: /^tak/.test(p.wynik) ? "tak" : /^nie/.test(p.wynik) ? "nie" : "w_toku" })).filter((p) => p.obietnica);
        const w = d.wzrost_3_5_lat || {};
        const wzrost = { ocena: ocena(w.ocena), przychody: liczba(w.przychody_proc_rocznie), uzasadnienie: txt(w.uzasadnienie) };
        const p = d.prognoza_zysku || {};
        const prognoza = { zysk: liczba(p.zysk_netto_nastepny_rok_mln), wzrost: liczba(p.wzrost_zysku_proc_rocznie), zrodlo: txt(p.zrodlo) };
        const kv = d.kurs_vs_fundamenty && typeof d.kurs_vs_fundamenty === "object" ? d.kurs_vs_fundamenty : null;
        const kurs = kv && txt(kv.co_widzi_rynek).trim() ? [{ co: txt(kv.co_widzi_rynek), charakter: charakter(kv.charakter), co_musi: txt(kv.co_musi_sie_stac),
            uzasadnione: ocena(kv.czy_uzasadnione),
            okazja: kv.okazja == null ? null : { ocena: ocena(typeof kv.okazja === "object" ? kv.okazja.ocena : kv.okazja), uzasadnienie: typeof kv.okazja === "object" ? txt(kv.okazja.uzasadnienie) : "" },
            pewnosc: pewnosc(kv.pewnosc), zrodla: tab(kv.zrodla).map(txt).filter(Boolean),
            katalizatory: tab(kv.katalizatory).map((x) => x && typeof x === "object" ? { data: txt(x.data), zdarzenie: txt(x.zdarzenie) } : { data: "", zdarzenie: txt(x) }).filter((x) => x.zdarzenie),
            sygnaly: tab(kv.sygnaly_ostrzegawcze).map(txt).filter(Boolean),
            powody: tab(kv.powody_wzrostu).map((x) => x && typeof x === "object" ? { powod: txt(x.powod), data: txt(x.data), wplyw: wplyw(x.wplyw), widac: ocena(x.widac_w_wynikach) } : { powod: txt(x), data: "", wplyw: "", widac: "" }).filter((x) => x.powod),
            cel: celRynku(kv.cel_rynku), spek: spekulacja(kv.pozycja_spekulacyjna),
            terminy: tab(kv.kiedy_sprawdzic).map((x) => x && typeof x === "object" ? { data: txt(x.data), zdarzenie: txt(x.zdarzenie), patrz: txt(x.na_co_patrzec), szacunek: /^sza|^est|^~/.test(bezOgonkow(x.data_pewna)) } : { data: "", zdarzenie: txt(x), patrz: "", szacunek: false })
                .filter((x) => x.zdarzenie).sort((a, b) => (a.data || "9").localeCompare(b.data || "9")) }] : [];
        return { sentyment: sentyment(d.sentyment), oceny, ryzyka, model: txt(d.model_biznesowy), czynniki: tab(d.czynniki).map(txt).filter(Boolean), segmenty, swot,
            kpi: tab(d.kpi).map(txt).filter(Boolean), obietnice, wzrost, prognoza, kurs };
    }

    /** Pewna odpowiedź = przyjmowana automatycznie: pewność wysoka i jednoznaczne „nie” (ryzyko: dowolna ocena); bez pytań o zrozumienie.
        Użytkownik, grudzień 2026 (NVDA i Alphabet z 10/10): modele są zbyt łaskawe dla znanych spółek → „tak” nigdy nie przyjmuje się samo,
        zawsze czeka na Twoje ✓; samo przyjmuje się tylko pewne „nie” (to obniża ocenę, więc optymizm modelu nie wchodzi do punktów bez czytania). */
    const pewna = (k, o) => !!o && !RECZNE.has(k) && o.pewnosc === "wysoka" && o.ocena === "nie";

    /** Rozstrzygnięcie pytania k w zapisie użytkownika: "tak" / "czesciowo" / "nie" / "" (czeka). Twoje ◐ Częściowo zapisuje t[k] = 0.5.
        Dawne automatyczne „tak” (przed zmianą reguły) = czeka. */
    function rozstrzygniecie(my, k) {
        const t = (my && my.t) || {}, d = (my && my.d) || {};
        if (d[k] === "ja") return t[k] === 0.5 ? "czesciowo" : t[k] ? "tak" : "nie";
        if (d[k] === "auto") return t[k] ? "" : "nie";
        return "";
    }
    const pewneRyzyko = (r) => !!r && r.pewnosc === "wysoka" && !!r.ocena;

    /** Nakłada odpowiedź AI na zapis użytkownika {t, d, r, rd}: pewne → przyjęte automatycznie (d / rd = "auto"),
        decyzji użytkownika ("ja") nie rusza, dawne „auto”, które teraz nie są pewne, wracają do decyzji. Zwraca nowy zapis. */
    function zastosuj(n, my) {
        const t = Object.assign({}, my.t), d = Object.assign({}, my.d), r = Object.assign({}, my.r), rd = Object.assign({}, my.rd);
        PYT_AI.forEach(([k]) => {
            if (d[k] === "ja") return;
            const o = n.oceny[k];
            if (pewna(k, o)) { t[k] = o.ocena === "tak"; d[k] = "auto"; } else if (d[k] === "auto") { delete d[k]; t[k] = false; }
        });
        RYZ_AI.forEach(([k]) => {
            if (rd[k] === "ja") return;
            const o = n.ryzyka[k];
            if (pewneRyzyko(o)) { r[k] = o.ocena; rd[k] = "auto"; } else if (rd[k] === "auto") { delete rd[k]; delete r[k]; }
        });
        return { t, d, r, rd };
    }

    /** Ocena miękka z 10 pytań. Bez zapisu użytkownika: sama propozycja AI (tak = 1, częściowo = ½). Z zapisem `my` ({t, d}): liczą się
        TYLKO rozstrzygnięcia — Twoje ✓ = 1, ◐ = ½, ✕ i pewne „nie” AI = 0; pytania czekające na decyzję = 0 (użytkownik, grudzień 2026: optymizm modelu
        nie wchodzi do punktów bez Twojego przeczytania). `ai` = propozycja AI do porównania, `czeka` = pytania bez rozstrzygnięcia. */
    function punkty(n, my) {
        const lista = Object.values(n.oceny), ai = lista.reduce((a, o) => a + (PUNKT[o.ocena] || 0), 0);
        if (!my) return { suma: ai, max: PYT_AI.length, ocenione: lista.length, ai, czeka: 0 };
        let suma = 0, czeka = 0;
        PYT_AI.forEach(([k]) => { const r = rozstrzygniecie(my, k); if (r) suma += PUNKT[r] || 0; else czeka++; });
        return { suma, max: PYT_AI.length, ocenione: PYT_AI.length - czeka, ai, czeka };
    }

    /** Prompt: sam JSON, bez opisu (opis buduje aplikacja). `opis` = spółka i fakty z danych. */
    /** Część miękka promptu (wspólna dla karty spółki i zakładki Analiza): {zasady, pola} — zasady oceny i pola JSON (bez nawiasów). */
    function czescMiekka(rz, tylkoKurs) {
        const kursZasady = rz ? `Kurs a fundamenty (pole "kurs_vs_fundamenty"): kurs wzrósł o ${[[rz.r6, "6 miesięcy"], [rz.r1, "12 miesięcy"], [rz.r3, "3 lata"]].filter(([v]) => v != null).map(([v, t]) => `${Math.round(v * 100)}% w ${t}`).join(", ")}, a w danych finansowych spółka ${WERDYKT_TXT[rz.werdykt] || WERDYKT_TXT.odrzuc}${rz.slabe.length ? ` (niespełnione: ${rz.slabe.slice(0, 6).join("; ")})` : ""}. Wyjaśnij, co widzi rynek, czego nie widać jeszcze w sprawozdaniach:
- powody wzrostu (pole "powody_wzrostu"): od najważniejszego, każdy jednym krótkim zdaniem z datą — konkretne zdarzenia (wyniki badań, kontrakty, zatwierdzenia, prognozy zarządu, przejęcia, zmiany w akcjonariacie, krótka sprzedaż), które zbiegły się ze wzrostem kursu, i czy już widać je w wynikach;
- gdzie rynek daje cel (pole "cel_rynku"): średnia, najniższa i najwyższa cena docelowa analityków z ostatnich 6 miesięcy, ilu analityków, data i źródło; oraz co zakłada obecna cena (jaki wzrost zysku albo jaki C/Z za 2–3 lata wycenia rynek);
- kiedy sprawdzić (pole "kiedy_sprawdzic"): daty najbliższych raportów finansowych i innych zdarzeń, które potwierdzą albo obalą tezę rynku (wyniki kwartalne, decyzje regulatorów, walne, dni inwestora) — z datą (jeśli spółka jej nie podała, oszacuj z poprzednich lat i zaznacz "szacunek") i tym, na jaką liczbę patrzeć;
- czy to realna zmiana biznesu, oczekiwania na przyszłe wyniki, przejęcie / fuzja, sentyment i spekulacja, czy odbicie po wcześniejszym spadku;
- co musiałoby się stać w wynikach (przychody, zysk operacyjny — liczby i terminy), żeby obecna cena była uzasadniona, i czy jest to realne;
- czy wycena nie wyprzedza wyników o lata i jakie sygnały pokażą, że teza rynku się nie sprawdza;
- czy to wczesny etap realnej poprawy, której wyniki jeszcze nie pokazują (okazja, zanim fundamenty nadążą), czy ruch bez pokrycia (pole "okazja").
- mniejsza pozycja na sentymencie (pole "pozycja_spekulacyjna"): czy ma sens zarobić na tym ruchu MAŁĄ pozycją — wyraźnie mniejszą niż moja zwykła pozycja (7–8 % portfela), poza moją metodą, z góry ustalonym wyjściem. Zaproponuj wielkość w % portfela, kiedy wejść, kiedy zrealizować zysk i co unieważnia tezę (zdarzenie albo poziom ceny, przy którym sprzedaję ze stratą), na jak długo. Jeśli to czysta spekulacja bez potwierdzonych faktów, albo ruch już się wyczerpał — napisz "nie".
Bądź sceptyczny: sam wzrost kursu nie jest dowodem, że biznes się poprawił.` : "";
        const kursPola = `"kurs_vs_fundamenty": {"co_widzi_rynek": "2–4 zdania", "charakter": "zmiana biznesu | oczekiwania | przejęcie | sentyment | odbicie", "powody_wzrostu": [{"powod": "jedno krótkie zdanie", "data": "RRRR-MM-DD", "wplyw": "duży | średni | mały", "widac_w_wynikach": "tak | częściowo | nie"}], "katalizatory": [{"data": "RRRR-MM-DD", "zdarzenie": "…"}], "cel_rynku": {"srednia": 0, "niska": 0, "wysoka": 0, "waluta": "USD | PLN", "liczba_analitykow": 0, "data": "RRRR-MM", "zrodlo": "…", "co_zaklada_cena": "jaki wzrost zysku / C/Z wycenia obecny kurs"}, "kiedy_sprawdzic": [{"data": "RRRR-MM-DD", "zdarzenie": "np. wyniki za Q4", "na_co_patrzec": "konkretna liczba", "data_pewna": "tak | szacunek"}], "co_musi_sie_stac": "jakie wyniki i kiedy uzasadniłyby cenę", "czy_uzasadnione": "tak | częściowo | nie | nie wiem", "okazja": {"ocena": "tak | częściowo | nie | nie wiem", "uzasadnienie": "…"}, "sygnaly_ostrzegawcze": ["…"], "pozycja_spekulacyjna": {"warto": "tak | nie | nie wiem", "uzasadnienie": "…", "wielkosc_proc_portfela": 0, "wejscie": "kiedy / po jakiej cenie", "realizacja_zysku": "kiedy sprzedać z zyskiem", "wyjscie_ze_strata": "zdarzenie albo cena, przy której teza upada", "horyzont": "tygodnie | miesiące"}, "pewnosc": "wysoka | średnia | niska", "zrodla": ["…"]}`;
        // sentyment i newsy (użytkownik, grudzień 2026: „mały nacisk dajemy na ocenę sentymentu … Moderna, szczepionka na czerniaka — to bardzo dużo
        // znaczy … czasem analiza miękka ciągnie cenę i fundamenty przez takiego newsa”) — pytamy zawsze, także w krótkim prompcie „co widzi rynek”
        const sentZasady = `Sentyment rynku i newsy (pole "sentyment") — potraktuj to poważnie, nie jako dodatek: fundamenty z przeszłości nie pokazują przełomu, który może zmienić przychody za 2–5 lat.
- PRZESZUKAJ najnowsze wiadomości z ostatnich 6 miesięcy: komunikaty i raporty bieżące spółki, wyniki badań klinicznych, zatwierdzenia regulatorów, duże kontrakty i partnerstwa, nowe produkty, przejęcia, zmiany zarządu, rekomendacje i zmiany cen docelowych, artykuły w mediach finansowych; zauważ też nastroje inwestorów indywidualnych (fora, media społecznościowe), ale nie traktuj ich jako dowodu;
- wypisz najważniejsze newsy (najważniejszy pierwszy) z datą i oceń każdy: "przełomowe" (może zmienić skalę biznesu, np. nowy lek na dużą chorobę, technologia otwierająca nowy rynek), "istotne" albo "marginalne", i jak może wpłynąć na przychody (o ile, od kiedy);
- oceń nastawienie rynku, czy newsy są już w cenie i jak długo sentyment może się utrzymać; oddziel fakty potwierdzone w dokumentach od plotek i oczekiwań.`;
        const sentPola = `"sentyment": {"nastawienie": "bardzo pozytywne | pozytywne | neutralne | negatywne | bardzo negatywne", "newsy": [{"data": "RRRR-MM-DD", "news": "jedno zdanie", "znaczenie": "przełomowe | istotne | marginalne", "wplyw_na_przychody": "o ile i od kiedy", "potwierdzone": "tak | nie", "zrodlo": "…"}], "czy_w_cenie": "tak | częściowo | nie", "jak_dlugo": "tygodnie | miesiące | lata", "podsumowanie": "1–2 zdania", "pewnosc": "wysoka | średnia | niska"}`;
        // analiza miękka już aktualna → tylko pytanie „co widzi rynek” (użytkownik, grudzień 2026: „bez sensu analizować akcję, która już była przeanalizowana”)
        if (tylkoKurs) return rz ? { zasady: kursZasady + "\n\n" + sentZasady, pola: "  " + kursPola + ",\n  " + sentPola, tylkoKurs: true } : null;
        const o = `{"ocena": "tak | częściowo | nie | nie wiem", "uzasadnienie": "1–2 zdania z konkretnymi liczbami i datami", "pewnosc": "wysoka | średnia | niska", "zrodla": ["…"]}`;
        const zasady = `W polu "ocena" wpisz JEDNO słowo: tak, częściowo, nie albo nie wiem (nie przepisuj szablonu z kreskami).

Oceniaj surowo — to ma odsiać przeciętne spółki, nie potwierdzić, że znana spółka jest dobra:
- "tak" tylko z konkretnym dowodem (liczba, data, źródło); znana marka, duża kapitalizacja czy popularność wśród inwestorów to nie dowód;
- przy każdym pytaniu rozważ najmocniejszy argument przeciw i wpisz go w uzasadnieniu („Przeciw: …”);
- typowa dobra spółka ma 5–7 odpowiedzi "tak" na 10; 10 na 10 to rzadki wyjątek — jeśli tak Ci wychodzi, sprawdź każdą odpowiedź jeszcze raz;
- niecykliczna: sprawdź, czy przychody lub zysk operacyjny spadły w którymkolwiek roku ostatnich 10–15 lat (np. 2009, 2020, 2022–2023) i czy branża jest cykliczna (półprzewodniki, surowce, chemia, motoryzacja, reklama, budownictwo, banki) — wtedy "nie" albo "częściowo";
- pole do rozwoju i ekspansja: przy spółce, która już dominuje na swoim rynku, dalszy szybki wzrost jest trudniejszy — uwzględnij to;
- lepiej "nie wiem" niż zgadywanie.
"pewnosc": "wysoka" wpisz tylko wtedy, gdy odpowiedź jest jednoznaczna i potwierdzona w źródłach (pewne „nie” przyjmę bez czytania, każde „tak” sprawdzę sam). Jeśli czegoś nie wiesz, wpisz "nie wiem" i pewność niską — nie zgaduj i nie zmyślaj liczb.

Pytania (klucze w "oceny"):
${PYT_AI.map(([k, , q]) => `- ${k}: ${q}`).join("\n")}

Ryzyka (klucze w "ryzyka"; ocena: "nie dotyczy" | "przejściowe" | "trwałe" — czy realnie dotyczy spółki i czy mogłoby TRWALE obniżyć przychody, zyski lub tempo rozwoju):
${RYZ_AI.map(([k, n]) => `- ${k}: ${n}`).join("\n")}

${sentZasady}${rz ? "\n\n" + kursZasady : ""}`;
        const pola = `  "oceny": {
${PYT_AI.map(([k]) => `    "${k}": ${o}`).join(",\n")}
  },
  "ryzyka": {
${RYZ_AI.map(([k]) => `    "${k}": {"ocena": "nie dotyczy | przejściowe | trwałe", "uzasadnienie": "…", "pewnosc": "wysoka | średnia | niska"}`).join(",\n")}
  },
  "model_biznesowy": "2–3 zdania: na czym zarabia, kto jest klientem",
  "czynniki": ["mierzalne wskaźniki, od których zależą wyniki"],
  "segmenty": [{"nazwa": "…", "udzial_proc": 70}],
  "swot": {"mocne": ["…"], "slabe": ["…"], "szanse": ["…"], "zagrozenia": ["…"]},
  "kpi": ["co śledzić w raportach kwartalnych"],
  "prognozy_zarzadu": [{"data": "RRRR-MM", "obietnica": "konkretna liczba lub cel", "czy_dowiezione": "tak | nie | w toku"}],
  "wzrost_3_5_lat": {"ocena": "tak | częściowo | nie", "przychody_proc_rocznie": 12, "uzasadnienie": "czy wzrost przychodów i zysku operacyjnego da się utrzymać 3–5 lat"},
  "prognoza_zysku": {"zysk_netto_nastepny_rok_mln": 0, "wzrost_zysku_proc_rocznie": 0, "zrodlo": "konsensus / rekomendacja / prognoza zarządu — z datą; null, jeśli brak"},
  ${sentPola}${rz ? ",\n  " + kursPola : ""}`;
        return { zasady, pola };
    }

    /** Prompt: sam JSON, bez opisu (opis buduje aplikacja). `opis` = spółka i fakty z danych. */
    function prompt(opis, rz) {
        const c = czescMiekka(rz);
        return `Jesteś doświadczonym analitykiem giełdowym. Oceń spółkę ${opis}

Interesuje mnie wyłącznie to, czego NIE ma w sprawozdaniach finansowych: rynek, pozycja konkurencyjna, przewaga, zarząd i jego obietnice, ryzyka, prognozy. Korzystaj z prezentacji wynikowych, konferencji i wywiadów zarządu, raportów branżowych i rekomendacji — z możliwie najnowszych.

Odpowiedz WYŁĄCZNIE jednym poprawnym obiektem JSON — bez żadnego tekstu przed ani po, bez markdown. Opis zbuduje aplikacja.
${c.zasady}

Format:
{
  "model": "nazwa i wersja modelu AI, który odpowiada",
${c.pola}
}`;
    }

    /** Krótki prompt tylko „co widzi rynek” — gdy analiza miękka spółki jest już aktualna (zakładka Analiza, top wzrostów kursu). */
    function promptKurs(opis, rz) {
        const c = czescMiekka(rz, true);
        if (!c) return "";
        return `Jesteś doświadczonym analitykiem giełdowym. Spółka ${opis}

Analizę biznesu (przewaga, rynek, zarząd, ryzyka) mam już zrobioną. Teraz chcę zrozumieć tylko jedno: dlaczego kurs tak rośnie. Korzystaj z możliwie najnowszych źródeł: raportów bieżących, komunikatów, prezentacji wynikowych, konferencji zarządu, rekomendacji, wiadomości.

Odpowiedz WYŁĄCZNIE jednym poprawnym obiektem JSON — bez żadnego tekstu przed ani po, bez markdown.
${c.zasady}

Format:
{
  "model": "nazwa i wersja modelu AI, który odpowiada",
${c.pola}
}`;
    }

    /** Wspólny zapis (karta spółki i zakładka Analiza — użytkownik, grudzień 2026: „analiza AI musi być wspólna”): dodaje odpowiedź modelu
        do wpisu analizy miękkiej. Pierwsza odpowiedź, odpowiedź z nowszego kwartału albo ten sam model co pierwszy → pierwsza (ai);
        inny model → ai_inne (ten sam model zastępuje swoją starą odpowiedź). Nakłada zastosuj. Zwraca nowy wpis. */
    function dodajOdpowiedz(wpis, tekst, model, kw, data) {
        const w = Object.assign({ t: {}, d: {}, r: {}, rd: {} }, wpis || {});
        const z = znajdzJSON(tekst);
        if (!z) {
            // odpowiedź tylko na „co widzi rynek” (bez „oceny”) → osobna lista ai_kurs; nie rusza analizy miękkiej ani Twoich decyzji
            const k = znajdzJSON(tekst, false, "kurs_vs_fundamenty");
            if (!k) return w;
            const mk = String(model || k.dane.model || "").trim() || "Model";
            w.ai_kurs = (w.ai_kurs || []).filter((e) => e.model !== mk).concat([{ model: mk, data, kw: kw || "", ai: tekst }]);
            return w;
        }
        const m = String(model || z.dane.model || "").trim();
        const glowny = w.ai ? znajdzJSON(w.ai) : null, mGl = String(w.ai_model || (glowny && glowny.dane.model) || "").trim();
        const nowyKw = kw && w.ai_kw && kw > w.ai_kw;
        if (!w.ai || !glowny || nowyKw || (m && m === mGl)) Object.assign(w, { ai: tekst, ai_model: m, ai_data: data, ai_kw: kw || w.ai_kw || "" });
        else w.ai_inne = (w.ai_inne || []).filter((e) => e.model !== m).concat([{ model: m || "Model " + ((w.ai_inne || []).length + 2), data, kw: w.ai_kw || kw || "", ai: tekst }]);
        const n = dane(w);
        return n ? Object.assign(w, zastosuj(n, w)) : w;
    }
    /** Usuwa odpowiedź modelu z wpisu analizy miękkiej (gdy to pierwsza — jej miejsce zajmuje kolejna z tego kwartału). */
    function usunModel(wpis, model) {
        if (!wpis) return wpis;
        const w = Object.assign({}, wpis), inne = w.ai_inne || [];
        if ((w.ai_kurs || []).some((e) => e.model === model)) w.ai_kurs = w.ai_kurs.filter((e) => e.model !== model);
        if (inne.some((e) => e.model === model)) w.ai_inne = inne.filter((e) => e.model !== model);
        else {
            const gl = w.ai ? znajdzJSON(w.ai) : null;
            if (String(w.ai_model || (gl && gl.dane.model) || "").trim() !== model) return w;
            const nast = inne.find((e) => !w.ai_kw || !e.kw || e.kw === w.ai_kw);
            if (nast) Object.assign(w, { ai: nast.ai, ai_model: nast.model, ai_data: nast.data, ai_inne: inne.filter((e) => e !== nast) });
            else Object.assign(w, { ai: "", ai_model: "", ai_data: "" });
        }
        const n = dane(w);
        return n ? Object.assign(w, zastosuj(n, w)) : w;
    }

    /** Reset analizy miękkiej (użytkownik, grudzień 2026: „daj możliwość zresetowania analizy miękkiej … chciałem dodać nową odpowiedź
        z nowym promptem i nie mogę”): usuwa odpowiedzi wszystkich modeli i automatycznie przyjęte oceny; `decyzje` = true usuwa też Twoje ✓ / ✕
        i oceny ryzyk. Notatki i założenia wyceny zostają. */
    function resetuj(wpis, decyzje) {
        const w = Object.assign({}, wpis || {});
        ["ai", "ai_model", "ai_data", "ai_kw", "ai_inne", "ai_kurs"].forEach((k) => delete w[k]);
        const t = Object.assign({}, w.t), d = Object.assign({}, w.d), r = Object.assign({}, w.r), rd = Object.assign({}, w.rd);
        Object.keys(d).forEach((k) => { if (decyzje || d[k] !== "ja") { delete d[k]; delete t[k]; } });
        Object.keys(t).forEach((k) => { if (!d[k]) delete t[k]; });
        Object.keys(rd).forEach((k) => { if (decyzje || rd[k] !== "ja") { delete rd[k]; delete r[k]; } });
        Object.keys(r).forEach((k) => { if (!rd[k]) delete r[k]; });
        return Object.assign(w, { t, d, r, rd });
    }

    /** Stan analizy miękkiej spółki (wpis z localStorage, kw = koniec ostatniego kwartału w danych).
        Użytkownik, grudzień 2026: bez analizy miękkiej ocena jest niepotwierdzona; „ocena miękka resetuje się co kwartał,
        kiedy są konferencje zarządu” → po raporcie za kwartał nowszy niż ten, który był w danych przy zapisie, analiza jest nieaktualna.
        Zwraca {s: "brak" | "stara" | "ok", pk: {suma, max} | null, data, czeka: liczba pytań do decyzji}. */
    function stan(wpis, kw) {
        if (!wpis || !wpis.ai || !String(wpis.ai).trim()) return { s: "brak", pk: null, data: null, czeka: 0 };
        const n = dane(wpis), pk = n ? punkty(n, wpis) : null;
        const czeka = n ? PYT_AI.filter(([k]) => !rozstrzygniecie(wpis, k)).length : 0;
        const granica = wpis.ai_kw || wpis.ai_data || "";
        return { s: kw && granica && kw > granica ? "stara" : "ok", pk, data: wpis.ai_data || null, czeka, modele: n ? n.modele.length : 0 };
    }
    const STAN = {
        brak: { i: "❔", t: "Niepotwierdzona", o: "brak analizy miękkiej — uruchom prompt AI w kroku 5 karty i sprawdź, czy spółka ma przewagę nie tylko w liczbach" },
        stara: { i: "⟳", t: "Do odświeżenia", o: "od analizy miękkiej był nowy raport kwartalny (konferencja zarządu) — uruchom prompt AI ponownie" },
        ok: { i: "✓", t: "Analiza miękka", o: "analiza miękka aktualna (z tego kwartału)" },
    };

    /** Krótki znacznik HTML (lista, nagłówek karty); esc — funkcja ucieczki HTML. */
    function znacznik(st, esc) {
        const d = STAN[st.s];
        const pk = st.pk ? ` ${String(st.pk.suma).replace(".", ",")}/${st.pk.max}` : "";
        const tytul = d.o + (st.data ? ` (zapisana ${st.data})` : "") + (st.pk ? `; ocena miękka (Twoje ✓) ${pk.trim()}, propozycja AI ${String(st.pk.ai).replace(".", ",")}/${st.pk.max}` : "") + (st.czeka ? `; ${st.czeka} pytań czeka na Twoją decyzję — liczą się dopiero po potwierdzeniu` : "");
        return `<span class="miekka ${st.s}" title="${esc(tytul)}">${d.i} ${st.s === "ok" ? "Miękka" + pk : d.t}${st.s === "ok" && st.modele > 1 ? ` · ${st.modele} mod.` : ""}${st.s === "ok" && st.czeka ? ` · ${st.czeka}?` : ""}</span>`;
    }

    /** Ryzyka z kroku 6 do znacznika (użytkownik, grudzień 2026: „same znaczniki bez ingerencji w ranking … może trzeba poczekać z zakupem
        do wyjaśnienia sprawy”): Twoja ocena (lub przyjęta automatycznie), a gdy jej nie ma — ocena z odpowiedzi AI. Zwraca {trwale: [nazwy], przejsciowe: [nazwy]}. */
    function ryzykaWpisu(wpis) {
        const out = { trwale: [], przejsciowe: [] };
        if (!wpis) return out;
        const n = dane(wpis);
        RYZ_AI.forEach(([k, nazwa]) => {
            const v = (wpis.r || {})[k] || (n && n.ryzyka[k] ? n.ryzyka[k].ocena : "");
            if (v === "trwale" || v === "przejsciowe") out[v].push(nazwa);
        });
        return out;
    }
    /** Znaczniki ryzyk (HTML): ⚠ trwałe, ⏳ przejściowe; pusto, gdy brak. Ranking nie zmienia się. */
    function znacznikRyzyk(rz, esc) {
        return (rz.trwale.length ? ` <span class="ryz-zn trwale" title="${esc("Ryzyko trwałe (krok 6): " + rz.trwale.join("; ") + " — może trzeba poczekać z zakupem do wyjaśnienia sprawy")}">⚠ ryzyko trwałe${rz.trwale.length > 1 ? " ×" + rz.trwale.length : ""}</span>` : "")
            + (rz.przejsciowe.length ? ` <span class="ryz-zn przejsciowe" title="${esc("Ryzyko przejściowe (krok 6): " + rz.przejsciowe.join("; "))}">⏳ ryzyko przejściowe${rz.przejsciowe.length > 1 ? " ×" + rz.przejsciowe.length : ""}</span>` : "");
    }

    // ---- kilka modeli (użytkownik, grudzień 2026: „zrób też agregację kilku modeli dla analizy miękkiej”) ----
    const WAGA = { wysoka: 3, srednia: 2, niska: 1 };
    const PEW_RANGA = { niska: 0, srednia: 1, wysoka: 2 };
    const RYZ_RANGA = { nie: 0, przejsciowe: 1, trwale: 2 };
    const klucz = (x) => bezOgonkow(x).replace(/[^a-z0-9 ]/g, "").replace(/\s+/g, " ").slice(0, 48);
    const unikalne = (l) => { const w = new Set(); return l.filter((x) => { const k = klucz(x); if (!k || w.has(k)) return false; w.add(k); return true; }); };
    const mediana = (l) => {
        const v = l.filter((x) => x != null && Number.isFinite(x)).sort((a, b) => a - b);
        return v.length ? (v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2) : null;
    };
    // głos ważony pewnością; remis → ostrożniej (mniej punktów / gorsze ryzyko)
    function glos(lista, ostrozniej) {
        const w = {};
        lista.forEach((g) => { if (g.ocena) w[g.ocena] = (w[g.ocena] || 0) + (WAGA[g.pewnosc] || 1); });
        const suma = Object.values(w).reduce((a, b) => a + b, 0);
        const naj = Object.keys(w).sort((a, b) => w[b] - w[a] || ostrozniej(a, b))[0] || "";
        return { ocena: naj, zgoda: suma ? w[naj] / suma : 0 };
    }
    // pewność zbiorcza: wysoka tylko przy jednomyślności i wysokiej pewności każdego modelu; przy niezgodzie niska
    function pewnoscZbiorcza(lista, ocena) {
        if (lista.some((g) => g.ocena !== ocena)) return "niska";
        const min = Math.min(...lista.map((g) => PEW_RANGA[g.pewnosc] ?? 0));
        return ["niska", "srednia", "wysoka"][min];
    }

    /** Odpowiedzi z bieżącego kwartału: pierwsza (wpis.ai) + kolejne modele (wpis.ai_inne z tym samym kwartałem, ai_kw). Zwraca [{model, n, data}]. */
    function odpowiedzi(wpis) {
        if (!wpis) return [];
        const lista = [];
        const dodaj = (tekst, model, data) => { const z = tekst ? znajdzJSON(tekst) : null; if (z) lista.push({ model: model || String(z.dane.model || "").trim(), n: normalizuj(z.dane), data }); };
        dodaj(wpis.ai, wpis.ai_model, wpis.ai_data);
        (wpis.ai_inne || []).filter((e) => !wpis.ai_kw || !e.kw || e.kw === wpis.ai_kw).forEach((e) => dodaj(e.ai, e.model, e.data));
        lista.forEach((o, i) => { if (!o.model) o.model = "Model " + (i + 1); });
        return lista;
    }

    /** Łączy znormalizowane odpowiedzi kilku modeli w jedną (ten sam kształt co normalizuj + glosy, zgoda, modele). */
    function agreguj(lista) {
        if (!lista.length) return null;
        if (lista.length === 1) {
            const n = lista[0].n, m = lista[0].model;
            Object.values(n.oceny).forEach((o) => { o.glosy = [{ model: m, ocena: o.ocena, pewnosc: o.pewnosc, uzasadnienie: o.uzasadnienie }]; o.zgoda = 1; });
            n.kurs.forEach((x) => { x.model = m; });
            return Object.assign(n, { modele: [m], sentyment: n.sentyment ? [Object.assign({ model: m, data: lista[0].data || "" }, n.sentyment)] : [] });
        }
        const oceny = {}, ryzyka = {};
        PYT_AI.forEach(([k]) => {
            const g = lista.filter((o) => o.n.oceny[k]).map((o) => Object.assign({ model: o.model }, o.n.oceny[k]));
            if (!g.length) return;
            const v = glos(g, (a, b) => (PUNKT[a] || 0) - (PUNKT[b] || 0));
            const wg = g.filter((x) => x.ocena === v.ocena).sort((a, b) => (WAGA[b.pewnosc] || 1) - (WAGA[a.pewnosc] || 1))[0];
            oceny[k] = { ocena: v.ocena, pewnosc: pewnoscZbiorcza(g, v.ocena), uzasadnienie: wg.uzasadnienie, zrodla: unikalne(g.flatMap((x) => x.zrodla)),
                glosy: g.map((x) => ({ model: x.model, ocena: x.ocena, pewnosc: x.pewnosc, uzasadnienie: x.uzasadnienie })), zgoda: v.zgoda };
        });
        RYZ_AI.forEach(([k]) => {
            const g = lista.filter((o) => o.n.ryzyka[k] && o.n.ryzyka[k].ocena).map((o) => Object.assign({ model: o.model }, o.n.ryzyka[k]));
            if (!g.length) return;
            const v = glos(g, (a, b) => RYZ_RANGA[b] - RYZ_RANGA[a]);
            const wg = g.find((x) => x.ocena === v.ocena);
            ryzyka[k] = { ocena: v.ocena, pewnosc: pewnoscZbiorcza(g, v.ocena), uzasadnienie: g.map((x) => `${x.model}: ${x.uzasadnienie || x.ocena}`).join(" | ") || wg.uzasadnienie,
                glosy: g.map((x) => ({ model: x.model, ocena: x.ocena, pewnosc: x.pewnosc })), zgoda: v.zgoda };
        });
        const ns = lista.map((o) => o.n), pierwszy = (f) => (ns.find((n) => f(n)) || ns[0]);
        const sw = (k) => unikalne(ns.flatMap((n) => n.swot[k])).slice(0, 6);
        const wz = glos(ns.map((n) => ({ ocena: n.wzrost.ocena })), (a, b) => (PUNKT[a] || 0) - (PUNKT[b] || 0));
        return {
            oceny, ryzyka, modele: lista.map((o) => o.model),
            kurs: lista.flatMap((o) => o.n.kurs.map((x) => Object.assign({ model: o.model }, x))),
            sentyment: lista.filter((o) => o.n.sentyment).map((o) => Object.assign({ model: o.model, data: o.data || "" }, o.n.sentyment)),     // każdy model osobno — to wyjaśnienie, nie głosowanie
            model: pierwszy((n) => n.model).model, czynniki: unikalne(ns.flatMap((n) => n.czynniki)), segmenty: pierwszy((n) => n.segmenty.length).segmenty,
            swot: { mocne: sw("mocne"), slabe: sw("slabe"), szanse: sw("szanse"), zagrozenia: sw("zagrozenia") },
            kpi: unikalne(ns.flatMap((n) => n.kpi)), obietnice: ns.flatMap((n) => n.obietnice).filter((p, i, a) => a.findIndex((x) => klucz(x.obietnica) === klucz(p.obietnica)) === i),
            wzrost: { ocena: wz.ocena, przychody: mediana(ns.map((n) => n.wzrost.przychody)), uzasadnienie: lista.map((o) => o.n.wzrost.uzasadnienie ? `${o.model}: ${o.n.wzrost.uzasadnienie}` : "").filter(Boolean).join(" | ") },
            prognoza: { zysk: mediana(ns.map((n) => n.prognoza.zysk)), wzrost: mediana(ns.map((n) => n.prognoza.wzrost)),
                zrodlo: lista.map((o) => o.n.prognoza.zrodlo ? `${o.model}: ${o.n.prognoza.zrodlo}` : "").filter(Boolean).join(" | ") + (lista.length > 1 ? " (mediana modeli)" : "") },
        };
    }
    /** Wyjaśnienia „co widzi rynek”: z odpowiedzi z analizą miękką i z osobnych krótkich odpowiedzi (ai_kurs); ten sam model — nowsza
        odpowiedź wygrywa. Każdy model osobno (to wyjaśnienie, nie głosowanie), od najnowszej. */
    function kursy(wpis) {
        if (!wpis) return [];
        const l = odpowiedzi(wpis).flatMap((o) => o.n.kurs.map((x) => Object.assign({ model: o.model, data: o.data || "" }, x)));
        (wpis.ai_kurs || []).forEach((e) => {
            const z = znajdzJSON(e.ai, false, "kurs_vs_fundamenty");
            if (z) normalizuj(z.dane).kurs.forEach((x) => l.push(Object.assign({ model: e.model, data: e.data || "", osobno: true }, x)));
        });
        const naj = {};
        l.forEach((x) => { if (!naj[x.model] || (x.data || "") >= (naj[x.model].data || "")) naj[x.model] = x; });
        return Object.values(naj).sort((a, b) => (b.data || "").localeCompare(a.data || ""));
    }
    /** Sentyment i newsy: z odpowiedzi z analizą miękką i z krótkich odpowiedzi „co widzi rynek” (ai_kurs); ten sam model — nowsza wygrywa. */
    function sentymenty(wpis) {
        if (!wpis) return [];
        const l = odpowiedzi(wpis).filter((o) => o.n.sentyment).map((o) => Object.assign({ model: o.model, data: o.data || "" }, o.n.sentyment));
        (wpis.ai_kurs || []).forEach((e) => {
            const z = znajdzJSON(e.ai, false, "kurs_vs_fundamenty"), s = z && sentyment(z.dane.sentyment);
            if (s) l.push(Object.assign({ model: e.model, data: e.data || "" }, s));
        });
        const naj = {};
        l.forEach((x) => { if (!naj[x.model] || (x.data || "") >= (naj[x.model].data || "")) naj[x.model] = x; });
        return Object.values(naj).sort((a, b) => (b.data || "").localeCompare(a.data || ""));
    }
    /** Analiza miękka spółki z wpisu (jeden model albo konsensus kilku) albo null. */
    const dane = (wpis) => { const a = agreguj(odpowiedzi(wpis)); if (a) { a.kurs = kursy(wpis); a.sentyment = sentymenty(wpis); } return a; };

    /** Sentyment rynku i newsy (karta spółki, zakładka Analiza): każdy model osobno. */
    const ZNACZENIE = { przelomowe: ["przełomowe", "dobry"], istotne: ["istotne", "uwaga"], marginalne: ["marginalne", ""] };
    function sentymentHTML(l, esc) {
        if (!l || !l.length) return "";
        return `<div class="ai-sent"><h3>Sentyment rynku i newsy</h3>
          <p class="mut male">Fundamenty pokazują przeszłość; przełomowy news (np. nowy lek, duży kontrakt) potrafi pociągnąć kurs, zanim pojawi się w wynikach. To nie zmienia werdyktu metody.</p>
          ${l.map((x) => `<div class="ai-karta${/poz/.test(x.nast) ? " dobry" : /neg/.test(x.nast) ? " zly" : " uwaga"}"><div class="ai-tresc">
            <b>${esc(x.model || "AI")}</b> <small class="mut">${x.data ? esc(x.data) + " · " : ""}nastawienie: <b>${esc(NASTAWIENIE[x.nast] || "?")}</b>${x.w_cenie ? ` · w cenie: ${esc(UZ[x.w_cenie] || "?")}` : ""}${x.jak_dlugo ? ` · może trwać: ${esc(x.jak_dlugo)}` : ""}${x.pewnosc ? " · pewność " + esc({ wysoka: "wysoka", srednia: "średnia", niska: "niska" }[x.pewnosc]) : ""}</small>
            ${x.podsumowanie ? `<p>${esc(x.podsumowanie)}</p>` : ""}
            ${x.newsy.length ? `<ul class="sent-newsy">${x.newsy.map((n) => `<li>${n.znaczenie ? `<span class="pill ${ZNACZENIE[n.znaczenie][1]}">${ZNACZENIE[n.znaczenie][0]}</span> ` : ""}<b>${esc(n.news)}</b>${n.potw === "nie" ? ' <small class="minus">(niepotwierdzone)</small>' : ""}<br><small class="mut">${[n.data, n.wplyw ? "wpływ: " + n.wplyw : "", n.zrodlo].filter(Boolean).map(esc).join(" · ")}</small></li>`).join("")}</ul>` : ""}
          </div></div>`).join("")}</div>`;
    }

    /** Karty z wyjaśnieniami „co widzi rynek” (karta spółki i zakładka Analiza). esc — ucieczka HTML, zrodla(x) — HTML źródeł. */
    const UZ = { tak: "tak", czesciowo: "częściowo", nie: "nie", nie_wiem: "nie wiadomo" };
    // kurs = bieżąca cena (do odległości od celu), dzis = RRRR-MM-DD (minione terminy wyszarzone, najbliższy wyróżniony)
    const WPLYW = { duzy: "duży wpływ", sredni: "średni wpływ", maly: "mały wpływ" };
    const WIDAC = { tak: "widać w wynikach", czesciowo: "częściowo w wynikach", nie: "jeszcze nie w wynikach", nie_wiem: "" };
    function kursKarty(l, esc, zrodla, kurs, dzis) {
        dzis = dzis || new Date().toISOString().slice(0, 10);
        const f = (v) => v == null ? "–" : (Math.round(v * 100) / 100).toLocaleString("pl-PL");
        const pr = (v) => kurs && v ? `${v >= kurs ? "+" : ""}${Math.round((v / kurs - 1) * 100)}%` : "";
        return l.map((x) => {
            const powody = x.powody && x.powody.length ? x.powody : (x.katalizatory || []).map((k) => ({ powod: k.zdarzenie, data: k.data, wplyw: "", widac: "" }));
            const c = x.cel, nast = (x.terminy || []).find((t) => t.data && t.data >= dzis);
            return `<div class="ai-karta kurs-ai${x.uzasadnione === "nie" ? " zly" : x.uzasadnione === "tak" ? " dobry" : " uwaga"}"><div class="ai-tresc">
            <b>${esc(x.model || "AI")}</b> <small class="mut">${x.data ? esc(x.data) + " · " : ""}${x.charakter ? esc(CHARAKTER[x.charakter]) : ""}${x.pewnosc ? " · pewność " + esc({ wysoka: "wysoka", srednia: "średnia", niska: "niska" }[x.pewnosc]) : ""}</small>
            <div class="kurs-siatka">
              <div class="kurs-box"><h4>Dlaczego rośnie</h4>${powody.length ? `<ol>${powody.map((p) => `<li><b>${esc(p.powod)}</b>${p.data || p.wplyw || WIDAC[p.widac] ? `<br><small class="mut">${[p.data, WPLYW[p.wplyw], WIDAC[p.widac]].filter(Boolean).map(esc).join(" · ")}</small>` : ""}</li>`).join("")}</ol>` : ""}
                ${x.co ? `<p class="male">${esc(x.co)}</p>` : ""}</div>
              <div class="kurs-box"><h4>Gdzie rynek daje cel</h4>${c && c.srednia ? `<p class="kurs-cel"><b>${f(c.srednia)} ${esc(c.waluta)}</b>${pr(c.srednia) ? ` <span class="${c.srednia >= kurs ? "plus" : "minus"}">${pr(c.srednia)} od ceny</span>` : ""}</p>
                <small class="mut">${c.niska ? `zakres ${f(c.niska)} – ${f(c.wysoka)} ${esc(c.waluta)}` : ""}${c.n ? ` · ${c.n} analityków` : ""}${c.data ? ` · ${esc(c.data)}` : ""}${c.zrodlo ? ` · ${esc(c.zrodlo)}` : ""}</small>`
                : '<p class="mut male">AI nie podało ceny docelowej (stara odpowiedź albo brak rekomendacji) — uruchom prompt ponownie.</p>'}
                ${c && c.zaklada ? `<p class="male"><b>Co zakłada obecna cena:</b> ${esc(c.zaklada)}</p>` : ""}
                ${x.co_musi ? `<p class="male"><b>Co musi się stać w wynikach:</b> ${esc(x.co_musi)}</p>` : ""}</div>
              ${x.spek ? `<div class="kurs-box spek"><h4>Mniejsza pozycja na sentymencie?</h4>
                <p class="kurs-cel"><b>${esc(UZ[x.spek.warto] || "nie wiadomo")}</b>${x.spek.proc ? ` · ${esc(String(x.spek.proc).replace(".", ","))}% portfela` : ""}</p>
                ${x.spek.uzasadnienie ? `<p class="male">${esc(x.spek.uzasadnienie)}</p>` : ""}
                <ul class="male">${[["Wejście", x.spek.wejscie], ["Zysk realizuj", x.spek.zysk], ["Wyjdź ze stratą", x.spek.strata], ["Horyzont", x.spek.horyzont]].filter(([, v]) => v).map(([k, v]) => `<li><b>${k}:</b> ${esc(v)}</li>`).join("")}</ul>
                <small class="mut">Poza metodą z książki — spekulacja na sentymencie. Wyjście ustal przed wejściem.</small></div>` : ""}
              <div class="kurs-box"><h4>Kiedy sprawdzić</h4>${x.terminy && x.terminy.length ? `<ul class="kurs-terminy">${x.terminy.map((t) => `<li class="${t === nast ? "nastepny" : t.data && t.data < dzis ? "minelo" : ""}"><b>${esc(t.data || "data nieznana")}</b>${t.szacunek ? ' <small class="mut">(szacunek)</small>' : ""}${t === nast ? ' <span class="pill uwaga">najbliższy</span>' : ""}<br>${esc(t.zdarzenie)}${t.patrz ? `<br><small>patrz na: ${esc(t.patrz)}</small>` : ""}</li>`).join("")}</ul>`
                : '<p class="mut male">Brak terminów w odpowiedzi — uruchom prompt ponownie (pyta o daty raportów).</p>'}</div>
            </div>
            <p class="male"><b>Czy cena jest uzasadniona:</b> ${UZ[x.uzasadnione] || "nie wiadomo"}${x.okazja ? ` · <b>Okazja, zanim fundamenty nadążą:</b> ${UZ[x.okazja.ocena] || "nie wiadomo"}${x.okazja.uzasadnienie ? " — " + esc(x.okazja.uzasadnienie) : ""}` : ""}</p>
            ${x.sygnaly.length ? `<p class="male"><b>Sygnały, że teza rynku się nie sprawdza:</b></p><ul class="male">${x.sygnaly.map((z) => `<li>${esc(z)}</li>`).join("")}</ul>` : ""}
            ${zrodla ? zrodla(x) : ""}</div></div>`;
        }).join("");
    }
    /** Najbliższy termin do sprawdzenia i cel rynku z listy wyjaśnień (tabela top wzrostów). */
    function kursSkrot(l, dzis) {
        dzis = dzis || new Date().toISOString().slice(0, 10);
        const t = l.flatMap((x) => x.terminy || []).filter((x) => x.data && x.data >= dzis).sort((a, b) => a.data.localeCompare(b.data))[0] || null;
        const c = (l.find((x) => x.cel && x.cel.srednia) || {}).cel || null;
        return { termin: t, cel: c };
    }

    const API = { NASTAWIENIE, sentymenty, sentymentHTML, promptKurs, kursy, kursKarty, kursSkrot, rozjazd, ROZJAZD, CHARAKTER, resetuj, czescMiekka, dodajOdpowiedz, usunModel, odpowiedzi, agreguj, dane, rozstrzygniecie, oczysc, ryzykaWpisu, znacznikRyzyk, PYT_AI, RYZ_AI, RECZNE, PUNKT, znajdzJSON, normalizuj, punkty, prompt, zastosuj, pewna, pewneRyzyko, ocena, ryzyko, stan, STAN, znacznik };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.AI = API;
})(typeof window !== "undefined" ? window : this);
