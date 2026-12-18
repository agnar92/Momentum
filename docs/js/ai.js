/* Analiza miękka przez AI (krok „Biznes” i „Ryzyka”): prompt prosi wyłącznie o JSON z odpowiedziami na pytania, których nie ma
   w sprawozdaniach finansowych; aplikacja zamienia go w kafelki do akceptacji.
   Użytkownik, grudzień 2026: „poproś go o samego jsona … te, które są na 100% do potwierdzenia, automatycznie po prostu akceptuj od razu”
   → pewność „wysoka” i jednoznaczna odpowiedź = przyjęte automatycznie; reszta czeka na decyzję. Werdyktu metody to nie zmienia. */
"use strict";
(function (root) {
    // wszystkie pytania z kroku 5 (s. 249–251); „model” i „czynniki” to zrozumienie użytkownika — AI je opisuje, ale nigdy nie przyjmuje samo
    const PYT_KSIAZKA = [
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
    // cztery pytania spoza książki, ale w tej samej analizie i z punktami po Twoim ✓ (użytkownik, grudzień 2026: „pełen obraz biznesu … analiza miękka
    // z nastrojów i odbioru firmy oraz pozycji względem konkurencji … AMD kontra Intel … Moderna, nowa Okta — coś musi być, że cena nagle rośnie”);
    // AI nigdy nie przyjmuje ich samo (RECZNE) — każdy punkt to Twoja decyzja
    const PYT_RYNEK = [
        ["konkurencja", "Pozycja wobec konkurencji", "Czy spółka wyprzedza głównych rywali (technologia, produkt, udział, kluczowi partnerzy i kontrakty), czy raczej goni? Porównaj z 2–3 największymi konkurentami: kto jest z przodu i dlaczego (np. AMD kontra Intel — przewaga dzięki produkcji u zewnętrznego dostawcy). tak = wyprzedza lub ma wyraźnie lepszą pozycję."],
        ["katalizator", "Katalizator, który niesie spółkę", "Czy jest konkretne, potwierdzone zdarzenie, które może zmienić skalę biznesu (nowy lek lub produkt, duży kontrakt, zatwierdzenie regulatora, przełom technologiczny, zmiana modelu)? Podaj co, kiedy i źródło. tak = potwierdzone w dokumentach i już widać pierwsze skutki w wynikach lub zamówieniach."],
        ["nastroje", "Nastroje i odbiór firmy", "Jak spółkę odbierają rynek, analitycy, media i klienci (newsy z ostatnich 6 miesięcy, zmiany rekomendacji, opinie klientów)? tak = nastroje pozytywne i oparte na faktach; nie = negatywne albo oparte wyłącznie na plotkach i emocjach."],
        ["skok", "Wyjaśnienie ruchu kursu", "Czy znaczący wzrost lub spadek kursu w ostatnich miesiącach da się wyjaśnić potwierdzonymi faktami i czy fundamenty to już potwierdzają lub potwierdzą? tak = ruch ma pokrycie w faktach; nie = brak wyjaśnienia albo czysta spekulacja; nie wiem = kurs spokojny."],
    ];
    const PYT_AI = PYT_KSIAZKA.concat(PYT_RYNEK);
    // liczby do Twojej akceptacji (użytkownik, grudzień 2026: „ROIC do sprawdzenia przeze mnie jako wartość czy akceptuję i ROE też”):
    // AI o nie nie pyta — karta pokazuje wartość i 5 lat, Ty decydujesz ✓ / ½ / ✕; liczą się do oceny miękkiej jak pytania kroku 5, bez progu
    const PYT_WLASNE = [
        ["roic", "ROIC — zwrot z zainwestowanego kapitału", "Zysk operacyjny po podatku ÷ (kapitał własny + dług − gotówka). Czy akceptujesz poziom i trend z ostatnich lat?"],
        ["roe", "ROE — zwrot z kapitału własnego", "Zysk netto ÷ kapitał własny. Czy akceptujesz poziom i trend z ostatnich lat (i czy nie jest zawyżony długiem albo skupem akcji)?"],
    ];
    const PYT_DECYZJE = PYT_AI.concat(PYT_WLASNE);           // wszystko, co rozstrzygasz w kroku 5 — liczy się do oceny miękkiej
    const RECZNE = new Set(["model", "czynniki"].concat(PYT_RYNEK.map(([k]) => k)));          // zawsze do przeczytania i akceptacji przez użytkownika
    // USA (grudzień 2026, ocena jakości): liczby z raportów sprawdza ocena jakości (6 filarów), AI odpowiada na to, czego w nich nie ma — czy jakość ma tezę
    // („firma wygląda na papierze dobrze, ale jak nie ma tezy, to nie ma po co jej trzymać … FOMO, HOT sektor”). Źródła przewagi: Morningstar (5 źródeł moat).
    const PYT_USA = [
        ["teza", "Teza: za 5 lat zarabia wyraźnie więcej", "Dlaczego za 5 lat ta spółka będzie zarabiać wyraźnie więcej niż dziś (3 zdania: silnik wzrostu, dlaczego ona, a nie konkurenci, co musi się udać)? tak = teza konkretna, mierzalna i poparta faktami; nie = wzrost opiera się na modzie, jednym kontrakcie lub nadziei."],
        ["fosa", "Trwała przewaga konkurencyjna", "Które źródła przewagi ma spółka (Morningstar): wartości niematerialne (marka, patenty, licencje), koszty zmiany dostawcy, efekt sieci, przewaga kosztowa, efektywna skala? Każde z dowodem. tak = co najmniej jedno silne i trwałe (10+ lat)."],
        ["konkurencja", "Wygrywa z konkurencją", "Czy spółka wygrywa z 2–3 głównymi rywalami (udział w rynku i jego trend, technologia, kluczowi klienci i partnerzy)? Kto jest z przodu i dlaczego (np. AMD kontra Intel). tak = zyskuje udziały z konkretnego powodu."],
        ["produkt", "Mocny produkt, który klienci wybierają", "Czy produkt wygrywa u klientów: retencja, wskaźniki klientów (NPS, odnowienia, przychód na klienta), podwyżki cen bez odpływu klientów, nowości w ofercie? tak = twarde wskaźniki z ostatnich 2 lat."],
        ["rynek", "Rosnący rynek", "Czy rynek spółki rośnie i ma długoterminowe prognozy wzrostu? Podaj tempo, wielkość i źródło."],
        ["pole", "Daleki sufit wzrostu", "Jaki jest udział spółki w jej rynku i ile pola zostało (nowi klienci, produkty, kraje)? tak = może rosnąć ≥ 10 % rocznie jeszcze 5+ lat bez dominacji rynku."],
        ["powtarzalne", "Przychody powtarzalne lub kontraktowe", "Jaka część przychodów się powtarza (abonamenty, umowy wieloletnie, serwis, materiały zużywalne, portfel zamówień / RPO)? tak = istotna i rosnąca część."],
        ["zarzad", "Zarząd: dowozi i dobrze alokuje kapitał", "Czy zarząd dowozi zapowiedzi, rozsądnie wydaje gotówkę (inwestycje z wysokim zwrotem, skup tanio, przejęcia, które się zwróciły) i ma udział w akcjach? tak = historia dowożenia i dobrej alokacji."],
        ["niecykliczna", "Wyniki nie zależą głównie od cyklu", "Czy wzrost jest organiczny i nie zależy głównie od cyklu koniunkturalnego lub chwilowo dobrych warunków? tak = niecykliczna."],
        ["fomo", "Kurs ma pokrycie w wynikach (nie FOMO)", "Co z ostatniego wzrostu kursu tłumaczą wyniki i prognozy, a co narracja, moda sektorowa lub FOMO (np. „wszystko z AI”)? tak = wycena wynika z wyników i realnych perspektyw; nie = kurs niesie moda."],
        ["zlamanie", "Wiem, co złamie tezę", "Jakie konkretne, mierzalne zdarzenia złamałyby tezę (np. spadek retencji poniżej X, utrata udziału, marża brutto poniżej Y) i kiedy je sprawdzić? tak = da się wskazać 2–4 mierniki z progami."],
        ["model", "Rozumiem, na czym spółka zarabia", "Na czym spółka zarabia, kto jest klientem, które segmenty dają większość przychodów i zysku? tak = model da się prosto opisać w 2–3 zdaniach."],
        ["czynniki", "Wiem, od czego zależą przyszłe wyniki", "Od jakich mierzalnych wskaźników zależą przyszłe wyniki (np. liczba klientów, przychód na klienta, wolumen)? tak = da się je wskazać."],
    ];
    const PYT_GPW = PYT_AI.slice(), DECYZJE_GPW = PYT_DECYZJE.slice(), RECZNE_GPW = [...RECZNE];
    const RECZNE_USA = ["teza", "konkurencja", "produkt", "fomo", "zlamanie", "model", "czynniki"];
    const PYT_WSZYSTKIE = PYT_GPW.concat(PYT_USA.filter(([k]) => !PYT_GPW.some(([g]) => g === k)));
    let RYNEK_PYT = "GPW";
    /** Zestaw pytań analizy miękkiej dla rynku: USA = teza i jakość biznesu, GPW = pytania z książki (bez zmian). Tablice zmieniane w miejscu,
        żeby AI.PYT_AI / AI.PYT_DECYZJE wszędzie wskazywały aktywny zestaw. */
    function ustawRynek(rynek) {
        const r = String(rynek || "").toUpperCase() === "USA" ? "USA" : "GPW";
        if (r === RYNEK_PYT) return r;
        RYNEK_PYT = r;
        PYT_AI.splice(0, PYT_AI.length, ...(r === "USA" ? PYT_USA : PYT_GPW));
        PYT_DECYZJE.splice(0, PYT_DECYZJE.length, ...(r === "USA" ? PYT_USA : DECYZJE_GPW));
        RECZNE.clear(); (r === "USA" ? RECZNE_USA : RECZNE_GPW).forEach((k) => RECZNE.add(k));
        return r;
    }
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
        return { r6: n(k.r6), r1: n(k.r1), r3: n(k.r3), werdykt: o.werdykt || "", slabe, ruch: o.ruch || null };
    }
    // twarde dane ruchu (metoda.ruch) jako tekst do promptu — AI porównuje je ze swoimi liczbami
    const FAZA_TXT = { wczesna: "wczesna", srodkowa: "środkowa", pozna: "późna" };
    const FUND_TXT = { ok: "dołączają", czesc: "częściowo", nie: "nie dołączają", brak: "brak danych" };
    function opisRuchu(r) {
        if (!r) return "";
        const p = (v, d = 0) => v == null ? "?" : `${v > 0 ? "+" : ""}${(v * 100).toFixed(d).replace(".", ",")}%`;
        return [`zwrot 1 / 3 / 6 / 12 m ${p(r.r1m)} / ${p(r.r3m)} / ${p(r.r6)} / ${p(r.r1)}`, r.przyspiesza != null ? (r.przyspiesza ? "ruch przyspiesza" : "ruch zwalnia") : "",
            `kurs ${p(r.nad_sma10, 1)} względem SMA10 (SMA10 w 4 tyg. ${p(r.sma10_nach, 1)})`, `${p(r.nad_sma40)} względem średniej 40 tyg.`,
            `od dołka 52 tyg. ${p(r.od_dolka)}`, `od szczytu ${p(r.od_szczytu)}`, r.zm_x != null ? `zmienność ${r.zm_x.toFixed(1).replace(".", ",")}× mediany` : "",
            r.akcje_rr != null ? `liczba akcji r/r ${p(r.akcje_rr, 1)}` : "liczba akcji r/r: brak danych", r.przych_rr != null ? `przychody ost. kwartał r/r ${p(r.przych_rr)}` : "",
            `fundamenty: ${FUND_TXT[r.fundamenty] || "?"}`, r.faza ? `faza (moje progi): ${FAZA_TXT[r.faza]}` : ""].filter(Boolean).join("; ");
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
        return bezPrzecinkow(String(t || "")
            .replace(/&#x([0-9a-f]+);/gi, (m, h) => String.fromCodePoint(parseInt(h, 16)))
            .replace(/&#(\d+);/g, (m, d) => String.fromCodePoint(+d))
            .replace(/&nbsp;/g, " ").replace(/&quot;/g, "\"").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&")
            .replace(/\u00a0/g, " ")
            .replace(/\\([\s\S])/g, (m, c) => "\"\\/bfnrtu".includes(c) ? m : c));
    }
    // przecinek przed } albo ] (np. "…",\n  }) — JSON go nie dopuszcza, a modele często tak piszą; usuwamy tylko poza napisami
    function bezPrzecinkow(t) {
        let w = "", nap = false, esc = false;
        for (let i = 0; i < t.length; i++) {
            const c = t[i];
            if (nap) { w += c; if (esc) esc = false; else if (c === "\\") esc = true; else if (c === "\"") nap = false; continue; }
            if (c === "\"") nap = true;
            else if (c === ",") { let j = i + 1; while (j < t.length && /\s/.test(t[j])) j++; if (t[j] === "}" || t[j] === "]") continue; }
            w += c;
        }
        return w;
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
                let d; try { d = JSON.parse(k.s.trim()); } catch { d = JSON.parse(bezPrzecinkow(k.s.trim())); }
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
    // pola z promptu dla listy momentum (etap 3 planu satelity)
    const liczbaT = (v) => { if (v == null || v === "") return null; const n = Number(typeof v === "string" ? v.replace(/\s/g, "").replace(",", ".").replace(/[^\d.-]/g, "") : v); return Number.isFinite(n) ? n : null; };
    const jestLink = (z) => /^https?:\/\/\S+\.\S+/.test(String(z || "").trim());
    function katalizator(x) {
        if (!x || typeof x !== "object") return null;
        const t = (v) => v == null ? "" : String(v), b = bezOgonkow(x.typ);
        const r = { co: t(x.co), data: t(x.data), typ: /^bin/.test(b) ? "binarny" : /^jedno/.test(b) ? "jednorazowy" : /^trwa|zmian/.test(b) ? "trwaly" : "", zrodlo: t(x.zrodlo) };
        // potwierdzony = model tak twierdzi I podał link (użytkownik: „aplikacja ma brać tylko potwierdzone dane”)
        r.potwierdzony = ocena(x.potwierdzony) === "tak" && jestLink(r.zrodlo);
        return r.co ? r : null;
    }
    function fazaAI(x) {
        if (!x) return null;
        const b = bezOgonkow(typeof x === "object" ? x.faza : x);
        const f = /^wcz/.test(b) ? "wczesna" : /^sro/.test(b) ? "srodkowa" : /^poz/.test(b) ? "pozna" : "";
        return f ? { faza: f, uzasadnienie: typeof x === "object" && x.uzasadnienie ? String(x.uzasadnienie) : "" } : null;
    }
    function scenariusz(x) {
        if (!x || typeof x !== "object") return null;
        const b = bezOgonkow(x.nazwa), nazwa = /^byk|^bycz|^bull/.test(b) ? "byczy" : /^baz|^base/.test(b) ? "bazowy" : /^niedz|^bear/.test(b) ? "niedzwiedzi" : "";
        let pr = liczbaT(x.prawdopodobienstwo);
        if (pr != null && pr <= 1 && pr > 0) pr *= 100;
        return nazwa ? { nazwa, pr, cena: liczbaT(x.cena), warunek: x.warunek == null ? "" : String(x.warunek) } : null;
    }
    function liczbyAI(x) {
        if (!x || typeof x !== "object") return null;
        const r = { sma10: liczbaT(x.sma10), akcje: liczbaT(x.akcje_teraz_mln), akcje_rok: liczbaT(x.akcje_rok_temu_mln), mc: liczbaT(x.kapitalizacja_mln),
            data: x.data == null ? "" : String(x.data), zrodlo: x.zrodlo == null ? "" : String(x.zrodlo), uwagi: x.uwagi == null ? "" : String(x.uwagi) };
        r.akcje_rr = r.akcje && r.akcje_rok ? r.akcje / r.akcje_rok - 1 : null;
        return r.sma10 != null || r.akcje != null || r.mc != null ? r : null;
    }
    // „obserwuj / nie” dla spółki z listy momentum (użytkownik, grudzień 2026: liczbę pozycji, wielkość i wyjście wybiera sam —
    // aplikacja tego nie proponuje); stare odpowiedzi z polem pozycja_spekulacyjna {warto} czytane jako to samo
    function obserwacja(x, stare) {
        if (!x || typeof x !== "object") return null;
        const t = (v) => v == null ? "" : String(v), b = bezOgonkow(stare ? x.warto : x.decyzja);
        const decyzja = /^(obs|tak)/.test(b) ? "obserwuj" : b.startsWith("nie") && !b.startsWith("nie wiem") ? "nie" : "";
        return decyzja || x.uzasadnienie ? { decyzja, uzasadnienie: t(x.uzasadnienie) } : null;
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
    function prognozaZ(x) {
        const p = x && typeof x === "object" ? x : {}, tab = (v) => Array.isArray(v) ? v : [], txt = (v) => v == null ? "" : String(v);
        const eps = liczba(p.eps_nastepny_rok), akcje = liczba(p.akcje_mln), z0 = liczba(p.zysk_netto_nastepny_rok_mln);
        // sam EPS: zysk = EPS × liczba akcji (przeliczenie, nie prognoza z historii); bez liczby akcji przelicza wycena (kapitalizacja ÷ cena)
        const zEps = z0 == null && eps != null && eps > 0 && akcje != null && akcje > 0;
        // horyzont 3–5 lat jest ważniejszy niż najbliższy rok (użytkownik, grudzień 2026: „pierwszy rok zysków nie zakładam … zwrot dopiero w 3. roku, największy po 5 latach”):
        // `wzrost` = średnioroczny wzrost zysku z najdłuższego podanego horyzontu (5 l, potem 3 l, potem ogólne pole)
        const w2 = liczba(p.wzrost_eps_2_lata_proc_rocznie), p2 = liczba(p.wzrost_przychodow_2_lata_proc_rocznie), w5 = liczba(p.wzrost_zysku_5_lat_proc_rocznie), w3 = liczba(p.wzrost_zysku_3_lata_proc_rocznie), wOgolny = liczba(p.wzrost_zysku_proc_rocznie);
        return { zysk: zEps ? eps * akcje : z0, zEps, eps, przychody: liczba(p.przychody_nastepny_rok_mln), wzrost: w5 ?? w3 ?? wOgolny, wzrost2: w2, przychody2: p2, wzrost5: w5, wzrost3: w3,
            zysk3: liczba(p.zysk_netto_za_3_lata_mln), zysk5: liczba(p.zysk_netto_za_5_lat_mln), przychody5: liczba(p.wzrost_przychodow_5_lat_proc_rocznie),
            pewnoscDl: txt(p.pewnosc_dlugoterminowa), zrodloDl: txt(p.zrodlo_dlugoterminowe),
            rok: txt(p.rok), zrodlo: txt(p.zrodlo), korekta: txt(p.korekta_zarzadu), szanse: tab(p.szanse).map(txt).filter(Boolean), zagrozenia: tab(p.zagrozenia).map(txt).filter(Boolean) };
    }
    /** Ujednolica dane z JSON: oceny 10 pytań, ryzyka, opis modelu, czynniki, segmenty, SWOT, KPI, obietnice zarządu, wzrost 3–5 lat, prognoza zysku. */
    function normalizuj(d) {
        const tab = (x) => Array.isArray(x) ? x : [];
        const txt = (x) => x == null ? "" : String(x);
        const oceny = {};
        PYT_WSZYSTKIE.forEach(([k]) => {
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
        const obietnice = tab(d.prognozy_zarzadu).map((p) => ({ data: txt(p.data), obietnica: txt(p.obietnica), fakt: txt(p.wynik_faktyczny), wynik: bezOgonkow(p.czy_dowiezione) }))
            .map((p) => Object.assign(p, { wynik: /^tak/.test(p.wynik) ? "tak" : /^nie/.test(p.wynik) ? "nie" : "w_toku" })).filter((p) => p.obietnica);
        const w = d.wzrost_3_5_lat || {};
        const wzrost = { ocena: ocena(w.ocena), przychody: liczba(w.przychody_proc_rocznie), uzasadnienie: txt(w.uzasadnienie) };
        const prognoza = prognozaZ(d.prognoza_zysku);
        // s. 249–250: czy wyniki z ostatnich 3–4 kwartałów wyraźnie odbiegają od zapowiedzi zarządu
        const dz = d.dowozi_zapowiedzi && typeof d.dowozi_zapowiedzi === "object" ? d.dowozi_zapowiedzi : null;
        const dowozi = dz && ocena(dz.ocena) ? { ocena: ocena(dz.ocena), kwartaly: liczba(dz.kwartaly_ponizej), uzasadnienie: txt(dz.uzasadnienie) } : null;
        // odpowiedzi na nasze twarde flagi („dlaczego”) i dane alternatywne (s. 237)
        const flagi = tab(d.wyjasnienia_flag).filter((x) => x && typeof x === "object" && txt(x.wyjasnienie).trim())
            .map((x) => ({ flaga: txt(x.flaga), wyjasnienie: txt(x.wyjasnienie), ocena: ({ zdrowe: "zdrowe", "do sprawdzenia": "sprawdz", grozne: "grozne" })[bezOgonkow(x.ocena)] || "", zrodla: tab(x.zrodla).map(txt).filter(Boolean) }));
        const alt = tab(d.dane_alternatywne).filter((x) => x && typeof x === "object" && txt(x.obserwacja).trim())
            .map((x) => ({ co: txt(x.co), obs: txt(x.obserwacja), data: txt(x.data), zrodlo: txt(x.zrodlo) }));
        const fakty = faktySpoza(d.fakty_spoza_raportow);
        const kv = d.kurs_vs_fundamenty && typeof d.kurs_vs_fundamenty === "object" ? d.kurs_vs_fundamenty : null;
        const kurs = kv && txt(kv.co_widzi_rynek).trim() ? [{ co: txt(kv.co_widzi_rynek), charakter: charakter(kv.charakter), co_musi: txt(kv.co_musi_sie_stac),
            uzasadnione: ocena(kv.czy_uzasadnione),
            okazja: kv.okazja == null ? null : { ocena: ocena(typeof kv.okazja === "object" ? kv.okazja.ocena : kv.okazja), uzasadnienie: typeof kv.okazja === "object" ? txt(kv.okazja.uzasadnienie) : "" },
            pewnosc: pewnosc(kv.pewnosc), zrodla: tab(kv.zrodla).map(txt).filter(Boolean),
            katalizatory: tab(kv.katalizatory).map((x) => x && typeof x === "object" ? { data: txt(x.data), zdarzenie: txt(x.zdarzenie) } : { data: "", zdarzenie: txt(x) }).filter((x) => x.zdarzenie),
            sygnaly: tab(kv.sygnaly_ostrzegawcze).map(txt).filter(Boolean),
            powody: tab(kv.powody_wzrostu).map((x) => x && typeof x === "object" ? { powod: txt(x.powod), data: txt(x.data), wplyw: wplyw(x.wplyw), widac: ocena(x.widac_w_wynikach) } : { powod: txt(x), data: "", wplyw: "", widac: "" }).filter((x) => x.powod),
            cel: celRynku(kv.cel_rynku), obs: obserwacja(kv.obserwuj) || obserwacja(kv.pozycja_spekulacyjna, true),
            kat: katalizator(kv.katalizator), fund: kv.fundamenty_dolaczaja && typeof kv.fundamenty_dolaczaja === "object" ? { ocena: ocena(kv.fundamenty_dolaczaja.ocena), uzasadnienie: txt(kv.fundamenty_dolaczaja.uzasadnienie), kiedy: txt(kv.fundamenty_dolaczaja.kiedy_w_wynikach) } : null,
            ryzKonca: tab(kv.ryzyka_konca).map((x) => x && typeof x === "object" ? { ryzyko: txt(x.ryzyko), opis: txt(x.opis), data: txt(x.data), zrodlo: txt(x.zrodlo) } : { ryzyko: "", opis: txt(x), data: "", zrodlo: "" }).filter((x) => x.opis || x.ryzyko),
            insiderzy: kv.insiderzy && typeof kv.insiderzy === "object" ? { bilans: bezOgonkow(kv.insiderzy.bilans_3m).startsWith("kup") ? "kupuja" : bezOgonkow(kv.insiderzy.bilans_3m).startsWith("sprzed") ? "sprzedaja" : bezOgonkow(kv.insiderzy.bilans_3m).startsWith("brak") ? "brak" : "", opis: txt(kv.insiderzy.opis), zrodlo: txt(kv.insiderzy.zrodlo) } : null,
            liczby: liczbyAI(kv.liczby), faza: fazaAI(kv.faza),
            glowny: kv.glowny_powod && typeof kv.glowny_powod === "object" && txt(kv.glowny_powod.powod).trim() ? { powod: txt(kv.glowny_powod.powod), data: txt(kv.glowny_powod.data), zrodlo: txt(kv.glowny_powod.zrodlo), ile: txt(kv.glowny_powod.ile_tlumaczy) } : null,
            kluczowe: tab(kv.kluczowe_zrodla).map((z) => z && typeof z === "object" ? { tytul: txt(z.tytul), data: txt(z.data), link: txt(z.link), wazne: txt(z.co_wazne) } : { tytul: txt(z), data: "", link: "", wazne: "" }).filter((z) => z.tytul || z.link), scen: tab(kv.scenariusze).map(scenariusz).filter(Boolean),
            potencjal: (() => { const v = liczbaT(kv.potencjal); return v != null && v >= 1 && v <= 5 ? v : null; })(), miejsce: liczbaT(kv.miejsce),
            terminy: tab(kv.kiedy_sprawdzic).map((x) => x && typeof x === "object" ? { data: txt(x.data), zdarzenie: txt(x.zdarzenie), patrz: txt(x.na_co_patrzec), szacunek: /^sza|^est|^~/.test(bezOgonkow(x.data_pewna)), binarne: ocena(x.binarne) === "tak" } : { data: "", zdarzenie: txt(x), patrz: "", szacunek: false, binarne: false })
                .filter((x) => x.zdarzenie).sort((a, b) => (a.data || "9").localeCompare(b.data || "9")) }] : [];
        // USA: teza, źródła przewagi, produkt, co złamie tezę
        const tz = d.teza && typeof d.teza === "object" ? d.teza : null;
        const teza = tz && txt(tz.w_3_zdaniach).trim() ? { tekst: txt(tz.w_3_zdaniach), silnik: txt(tz.silnik_wzrostu), musi: tab(tz.co_musi_sie_udac).map(txt).filter(Boolean) } : null;
        const przewaga = tab(d.przewaga_zrodla).filter((x) => x && typeof x === "object" && txt(x.zrodlo).trim() && !/^brak/.test(bezOgonkow(x.sila)))
            .map((x) => ({ zrodlo: txt(x.zrodlo), sila: bezOgonkow(x.sila).startsWith("szer") ? "szeroka" : "wąska", dowod: txt(x.dowod), trend: txt(x.trend) }));
        const pr_ = d.produkt && typeof d.produkt === "object" ? d.produkt : null;
        const produkt = pr_ && (ocena(pr_.wygrywa) || tab(pr_.dowody).length) ? { ocena: ocena(pr_.wygrywa), dowody: tab(pr_.dowody).map(txt).filter(Boolean), nowosci: tab(pr_.nowosci).map(txt).filter(Boolean) } : null;
        const zlamanie = tab(d.zlamanie_tezy).filter((x) => x && typeof x === "object" && txt(x.zdarzenie).trim())
            .map((x) => ({ zdarzenie: txt(x.zdarzenie), miernik: txt(x.miernik), prog: txt(x.prog), kiedy: txt(x.kiedy_sprawdzic) }));
        return { teza, przewaga, produkt, zlamanie, sentyment: sentyment(d.sentyment), oceny, ryzyka, model: txt(d.model_biznesowy), czynniki: tab(d.czynniki).map(txt).filter(Boolean), segmenty, swot,
            kpi: tab(d.kpi).map(txt).filter(Boolean), obietnice, dowozi, flagi, alt, fakty, wzrost, prognoza, kurs, podsumowanie: podsumowanieZ(d.podsumowanie), uwagi: typeof d.uwagi === "string" && !/^wszystko, co chcesz/.test(d.uwagi) ? d.uwagi.trim() : "" };
    }
    /** Fakty spoza raportów: zostawia tylko pola z treścią (null, 0 z szablonu, „…” i puste listy wypadają). Kolejność i nazwy: FAKTY. */
    const FAKTY = [["rynek", "Rynek i konkurenci"], ["klienci", "Klienci i przychody powtarzalne"], ["zamowienia", "Portfel zamówień"], ["sila_cenowa", "Siła cenowa"],
        ["zarzad", "Zarząd i insiderzy"], ["kapital", "Emisje, przejęcia, dług"], ["prawne", "Sprawy prawne i regulacyjne"], ["terminy", "Najbliższe terminy"]];
    const FAKTY_POLA = { wielkosc_mln: "wielkość rynku (mln)", wzrost_proc_rocznie: "wzrost rynku, % rocznie", udzial_spolki_proc: "udział spółki, %", udzial_proc: "udział, %",
        najwiekszy_klient_proc: "największy klient, % przychodów", top10_proc: "10 największych klientów, %", przychody_powtarzalne_proc: "przychody powtarzalne, %",
        wartosc_mln: "wartość (mln)", zmiana_rr_proc: "zmiana r/r, %", od_roku: "od roku", zalozyciel: "założyciel", udzial_zarzadu_proc: "udział zarządu w akcjach, %",
        insiderzy_12m: "insiderzy (12 m)", przejecia: "przejęcia", zapadalnosc_dlugu: "zapadalność długu", mozliwy_wplyw: "możliwy wpływ", zrodlo: "źródło" };
    /** Fakty z polskimi nazwami pól (do wartoscHTML). */
    function faktyEtykiety(v) {
        if (Array.isArray(v)) return v.map(faktyEtykiety);
        if (v && typeof v === "object") { const o = {}; Object.entries(v).forEach(([k, x]) => { o[FAKTY_POLA[k] || k] = faktyEtykiety(x); }); return o; }
        return v;
    }
    /** Widok faktów spoza raportów: kafelek na sekcję — liczby jako krótkie „chipy” (kwoty w mln / mld z walutą, % z opisem),
        konkurenci w jednym wierszu, opisy jako tekst, listy (sprawy, terminy) jako punkty, data i źródła (domena) w stopce. */
    function faktyHTML(f, esc) {
        if (!f) return "";
        const pl = (v, d) => Number(v).toLocaleString("pl-PL", { maximumFractionDigits: d });
        const kwota = (mln, wal) => { const v = liczbaT(mln); if (v == null) return ""; const w = wal && !/\|/.test(wal) ? " " + wal : "";
            return Math.abs(v) >= 1000 ? `${pl(v / 1000, 1)} mld${w}` : `${pl(v, v < 10 ? 1 : 0)} mln${w}`; };
        const proc = (v, znak) => { const x = liczbaT(v); return x == null ? "" : `${znak && x > 0 ? "+" : ""}${pl(x, 1)}%`; };
        const domena = (z) => String(z).trim().replace(/^https?:\/\/(www\.)?/, "").split(/[/?#]/)[0];
        const zrodla = (z) => (Array.isArray(z) ? z : [z]).filter(Boolean).map((x) => jestLink(x)
            ? `<a href="${esc(String(x).trim())}" target="_blank" rel="noopener noreferrer" title="${esc(String(x).trim())}">${esc(domena(x))}</a>` : esc(x)).join(", ");
        const chip = (wart, opis) => wart ? `<span class="fk-chip"><b>${esc(wart)}</b> <small>${esc(opis)}</small></span>` : "";
        const wiersz = (opis, v) => v == null || v === "" ? "" : `<div class="fk-w"><span class="mut">${esc(opis)}:</span> ${esc(typeof v === "object" ? JSON.stringify(v) : v)}</div>`;
        const stopka = (o) => { const c = [o.data ? esc(o.data) : "", o.zrodlo ? zrodla(o.zrodlo) : ""].filter(Boolean);
            return c.length ? `<div class="fk-st mut">${c.join(" · ")}</div>` : ""; };
        // pola, których nie znamy (model dopisał coś od siebie) — zwykłe wiersze z polską nazwą, jeśli ją mamy
        const reszta = (o, znane) => Object.entries(o).filter(([k]) => !znane.includes(k) && !["data", "zrodlo", "waluta"].includes(k))
            .map(([k, v]) => typeof v === "object" ? `<div class="fk-w"><span class="mut">${esc(FAKTY_POLA[k] || k.replace(/_/g, " "))}:</span> ${wartoscHTML(faktyEtykiety(v), esc)}</div>` : wiersz(FAKTY_POLA[k] || k.replace(/_/g, " "), v)).join("");
        const sekcja = {
            rynek: (o) => { const k = Array.isArray(o.konkurenci) ? o.konkurenci : o.konkurenci ? [o.konkurenci] : [];
                const kon = k.map((x) => x && typeof x === "object" ? `${x.nazwa || "?"}${liczbaT(x.udzial_proc) != null ? ` ${proc(x.udzial_proc)}` : ""}` : String(x)).filter(Boolean);
                return `<div class="fk-chipy">${chip(kwota(o.wielkosc_mln, o.waluta), "wielkość rynku")}${chip(proc(o.wzrost_proc_rocznie, true), "rocznie")}${chip(proc(o.udzial_spolki_proc), "udział spółki")}</div>
                    ${kon.length ? `<div class="fk-w"><span class="mut">Konkurenci:</span> ${esc(kon.join(", "))}</div>` : ""}${reszta(o, ["wielkosc_mln", "wzrost_proc_rocznie", "udzial_spolki_proc", "konkurenci"])}`; },
            klienci: (o) => `<div class="fk-chipy">${chip(proc(o.najwiekszy_klient_proc), "największy klient")}${chip(proc(o.top10_proc), "10 największych")}${chip(proc(o.przychody_powtarzalne_proc), "przychody powtarzalne")}</div>
                ${wiersz("Retencja", o.retencja)}${reszta(o, ["najwiekszy_klient_proc", "top10_proc", "przychody_powtarzalne_proc", "retencja"])}`,
            zamowienia: (o) => `<div class="fk-chipy">${chip(kwota(o.wartosc_mln, o.waluta), "portfel zamówień")}${chip(proc(o.zmiana_rr_proc, true), "r/r")}</div>${reszta(o, ["wartosc_mln", "zmiana_rr_proc"])}`,
            sila_cenowa: (o) => `${o.opis ? `<div class="fk-w">${esc(o.opis)}</div>` : ""}${reszta(o, ["opis"])}`,
            zarzad: (o) => { const z = String(o.zalozyciel || "").toLowerCase();
                const prez = o.prezes ? `<div class="fk-w"><span class="mut">Prezes:</span> <b>${esc(o.prezes)}</b>${o.od_roku ? ` <span class="mut">od ${esc(o.od_roku)}</span>` : ""}${z.startsWith("tak") ? " · założyciel" : ""}</div>` : "";
                return `${prez}<div class="fk-chipy">${chip(proc(o.udzial_zarzadu_proc), "akcji ma zarząd")}</div>${wiersz("Insiderzy (12 m)", o.insiderzy_12m)}${wiersz("Zmiany", o.zmiany)}
                    ${reszta(o, ["prezes", "od_roku", "zalozyciel", "udzial_zarzadu_proc", "insiderzy_12m", "zmiany"])}`; },
            kapital: (o) => `${wiersz("Emisje", o.emisje)}${wiersz("Przejęcia", o.przejecia)}${wiersz("Zapadalność długu", o.zapadalnosc_dlugu)}${reszta(o, ["emisje", "przejecia", "zapadalnosc_dlugu"])}`
        };
        const lista = (l, el) => `<ul class="fk-l">${(Array.isArray(l) ? l : [l]).map((x) => `<li>${el(x && typeof x === "object" ? x : { opis: String(x) })}</li>`).join("")}</ul>`;
        const listy = {
            prawne: (l) => lista(l, (x) => `<b>${esc(x.sprawa || x.opis || "")}</b>${x.status ? ` <span class="mut">— ${esc(x.status)}</span>` : ""}${x.mozliwy_wplyw ? `<div class="male">${esc(x.mozliwy_wplyw)}</div>` : ""}${x.zrodlo ? ` <small class="mut">${zrodla(x.zrodlo)}</small>` : ""}`),
            terminy: (l) => lista([...(Array.isArray(l) ? l : [l])].sort((a, b) => String(a && a.data || "9").localeCompare(String(b && b.data || "9"))),
                (x) => `${x.data ? `<b>${esc(x.data)}</b> ` : ""}${esc(x.zdarzenie || x.opis || "")}${x.zrodlo ? ` <small class="mut">${zrodla(x.zrodlo)}</small>` : ""}`)
        };
        return `<div class="fk-siatka">${FAKTY.filter(([k]) => f[k] != null).map(([k, nazwa]) => {
            const v = f[k];
            const tresc = listy[k] ? listy[k](v) : v && typeof v === "object" && !Array.isArray(v) && sekcja[k] ? sekcja[k](v) + stopka(v) : wartoscHTML(faktyEtykiety(v), esc);
            return `<div class="fk"><b class="fk-t">${esc(nazwa)}</b>${tresc}</div>`;
        }).join("")}</div>`;
    }
    function faktySpoza(f) {
        if (!f || typeof f !== "object") return null;
        const czysc = (v) => {
            if (v == null) return null;
            if (Array.isArray(v)) { const l = v.map(czysc).filter((x) => x != null); return l.length ? l : null; }
            if (typeof v === "object") {
                const o = {};
                Object.entries(v).forEach(([k, x]) => { const c = czysc(x); if (c != null) o[k] = c; });
                const k = Object.keys(o);
                return k.length && k.some((x) => !["data", "zrodlo", "waluta"].includes(x)) ? o : null;
            }
            if (typeof v === "number") return Number.isFinite(v) && v !== 0 ? v : null;
            const t = String(v).trim();
            return !t || /^(…|\.\.\.|null|brak|n\/a|-|–)$/i.test(t) || /^RRRR/.test(t) || t.includes(" | ") ? null : t;
        };
        const o = {};
        FAKTY.forEach(([k]) => { const c = czysc(f[k]); if (c != null) o[k] = c; });
        return Object.keys(o).length ? o : null;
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

    // USA: jak AI ma rozstrzygać czerwone flagi oceny jakości (karta i zbiorczy prompt skanera)
    const FLAGI_JAKOSCI_ZASADY = `Flagi w nawiasach kwadratowych to czerwone flagi mojej oceny jakości — NIE odrzucam spółki automatycznie, rozstrzygasz Ty: sprawdź w raportach, czy liczba ma uzasadnienie (np. szybki wzrost, skup akcji, przejęcie, jednorazowy odpis). "groźne" = potwierdzasz realne ryzyko dla tezy (wtedy spółka odpada), "zdrowe" = ma udokumentowane wyjaśnienie, "do sprawdzenia" = nie da się rozstrzygnąć. Podaj liczby i źródła.`;
    /** Czerwone flagi oceny jakości USA (klucze `jf`) rozstrzygnięte przez AI w "wyjasnienia_flag" (flaga w prompcie zaczyna się od „[klucz]”):
        potwierdzona = któryś model ocenił „groźne”, wyjasniona = „zdrowe”, sprawdz = „do sprawdzenia”, czeka = brak odpowiedzi. */
    function flagiJakosci(a, jf) {
        const out = {};
        (jf || []).forEach((f) => {
            const l = ((a && a.flagi) || []).filter((x) => String(x.flaga || "").includes("[" + f + "]")).map((x) => x.ocena);
            out[f] = l.includes("grozne") ? "potwierdzona" : l.includes("zdrowe") ? "wyjasniona" : l.length ? "sprawdz" : "czeka";
        });
        return out;
    }
    /** Siła tezy 0–1 (sekcje skanera): Twoje rozstrzygnięcia w kroku 5, a pytania jeszcze bez decyzji — propozycja AI. Liczone tylko z pytań, na które jest odpowiedź; null = brak. */
    function silaTezy(wpis) {
        const n = dane(wpis);
        if (!n) return null;
        let s = 0, ile = 0;
        PYT_DECYZJE.forEach(([k]) => { const r = rozstrzygniecie(wpis, k) || (n.oceny[k] || {}).ocena; if (r in PUNKT) { s += PUNKT[r]; ile++; } });
        return ile ? s / ile : null;
    }
    const flagaPotwierdzona = (a, jf) => Object.values(flagiJakosci(a, jf)).includes("potwierdzona");
    /** Ocena miękka: 10 pytań kroku 5 + ROIC i ROE (PYT_WLASNE, tylko Twoja decyzja). Bez zapisu użytkownika: sama propozycja AI (tak = 1, częściowo = ½). Z zapisem `my` ({t, d}): liczą się
        TYLKO rozstrzygnięcia — Twoje ✓ = 1, ◐ = ½, ✕ i pewne „nie” AI = 0; pytania czekające na decyzję = 0 (użytkownik, grudzień 2026: optymizm modelu
        nie wchodzi do punktów bez Twojego przeczytania). `ai` = propozycja AI do porównania, `czeka` = pytania bez rozstrzygnięcia. */
    function punkty(n, my) {
        const lista = Object.values(n.oceny), ai = lista.reduce((a, o) => a + (PUNKT[o.ocena] || 0), 0);
        if (!my) return { suma: ai, max: PYT_DECYZJE.length, ocenione: lista.length, ai, czeka: 0 };
        let suma = 0, czeka = 0;
        PYT_DECYZJE.forEach(([k]) => { const r = rozstrzygniecie(my, k); if (r) suma += PUNKT[r] || 0; else czeka++; });
        return { suma, max: PYT_DECYZJE.length, ocenione: PYT_DECYZJE.length - czeka, ai, czeka };
    }

    // wymagania formatu odpowiedzi — wspólne dla wszystkich promptów (użytkownik, grudzień 2026: modele zostawiały przecinek przed } i JSON się nie wczytywał;
    // „ma zwracać poprawny standard JSON … iso … w polu kod”); kopie w przeglad.js i raport.js
    const ZASADY_JSON = `Odpowiedz WYŁĄCZNIE jednym obiektem JSON w jednym bloku kodu \`\`\`json … \`\`\` — bez żadnego tekstu przed blokiem ani po nim. JSON musi być poprawny według normy ISO/IEC 21778:2017 (= ECMA-404, RFC 8259) — sprawdź go przed wysłaniem tak, jakby czytał go JSON.parse: klucze i napisy w prostych cudzysłowach "…" (nie „…” ani '…'), BEZ przecinka po ostatnim elemencie obiektu lub tablicy, bez komentarzy, bez NaN / Infinity / undefined (brak wartości = null), liczby bez spacji, jednostek i znaku % (np. 12.5), cudzysłów wewnątrz tekstu jako \\", bez przełamania linii wewnątrz napisu; daty w formacie ISO 8601 (RRRR-MM-DD albo RRRR-MM).`;
    /** Ostatnia linia każdego promptu: lista kontrolna przed wysłaniem (model najlepiej pamięta koniec promptu; użytkownik, grudzień 2026:
        „dzieli to na dwie części — jeden blok kod, a drugi jako odpowiedź tekstowa”). `ostatni` = klucz, który ma zamykać obiekt. */
    const koniecJSON = (ostatni) => `Przed wysłaniem sprawdź: (1) cała odpowiedź to JEDEN blok \`\`\`json, bez tekstu przed nim i po nim; (2) są wszystkie klucze z szablonu${ostatni ? `, a "${ostatni}" jest w środku tego samego obiektu` : ""}; (3) JSON przechodzi JSON.parse (bez przecinka przed } i ]); (4) komentarze, zastrzeżenia i dodatkowe uwagi są w polu "uwagi", nie poza JSON-em.`;
    // s. 260: wzrost zysku operacyjnego trzeba rozłożyć na organiczny i z przejęć (na kredyt) — pytamy zawsze
    const FLAGA_PRZEJECIA = "Wzrost zysku operacyjnego w ostatnich latach — organiczny czy z przejęć (i czy przejęcia finansowano długiem)?";
    /** Część miękka promptu (wspólna dla karty spółki i zakładki Analiza): {zasady, pola} — zasady oceny i pola JSON (bez nawiasów). */
    function czescMiekka(rz, tylkoKurs, flagi) {
        const kursZasady = rz ? `Kurs a fundamenty (pole "kurs_vs_fundamenty"): kurs wzrósł o ${[[rz.r6, "6 miesięcy"], [rz.r1, "12 miesięcy"], [rz.r3, "3 lata"]].filter(([v]) => v != null).map(([v, t]) => `${Math.round(v * 100)}% w ${t}`).join(", ")}, a w danych finansowych spółka ${WERDYKT_TXT[rz.werdykt] || WERDYKT_TXT.odrzuc}${rz.slabe.length ? ` (niespełnione: ${rz.slabe.slice(0, 6).join("; ")})` : ""}. Wyjaśnij, co widzi rynek, czego nie widać jeszcze w sprawozdaniach:
- powody wzrostu (pole "powody_wzrostu"): od najważniejszego, każdy jednym krótkim zdaniem z datą — konkretne zdarzenia (wyniki badań, kontrakty, zatwierdzenia, prognozy zarządu, przejęcia, zmiany w akcjonariacie, krótka sprzedaż), które zbiegły się ze wzrostem kursu, i czy już widać je w wynikach;
- gdzie rynek daje cel (pole "cel_rynku"): średnia, najniższa i najwyższa cena docelowa analityków z ostatnich 6 miesięcy, ilu analityków, data i źródło; oraz co zakłada obecna cena (jaki wzrost zysku albo jaki C/Z za 2–3 lata wycenia rynek);
- kiedy sprawdzić (pole "kiedy_sprawdzic"): daty najbliższych raportów finansowych i innych zdarzeń, które potwierdzą albo obalą tezę rynku (wyniki kwartalne, decyzje regulatorów, walne, dni inwestora) — z datą (jeśli spółka jej nie podała, oszacuj z poprzednich lat i zaznacz "szacunek") i tym, na jaką liczbę patrzeć;
- czy to realna zmiana biznesu, oczekiwania na przyszłe wyniki, przejęcie / fuzja, sentyment i spekulacja, czy odbicie po wcześniejszym spadku;
- co musiałoby się stać w wynikach (przychody, zysk operacyjny — liczby i terminy), żeby obecna cena była uzasadniona, i czy jest to realne;
- czy wycena nie wyprzedza wyników o lata i jakie sygnały pokażą, że teza rynku się nie sprawdza;
- czy to wczesny etap realnej poprawy, której wyniki jeszcze nie pokazują (okazja, zanim fundamenty nadążą), czy ruch bez pokrycia (pole "okazja").
- TYLKO POTWIERDZONE FAKTY: każdy fakt opieraj na źródle pierwotnym — komunikat lub raport spółki (8-K / 10-Q / ESPI / EBI), rejestr badań klinicznych, decyzja regulatora (FDA / EMA / UOKiK), artykuł w mediach finansowych — z linkiem i datą. Czego nie da się potwierdzić, oznacz "brak źródła" i nie opieraj na tym ocen. Nie zgaduj dat ani liczb;
- katalizator (pole "katalizator"): główne zdarzenie, które uruchomiło wzrost — co, kiedy, typ: "jednorazowy", "binarny" (dalszy kurs zależy od jednego zdarzenia, np. odczytu badania albo decyzji regulatora) albo "trwała zmiana biznesu"; link do źródła i czy jest potwierdzony;
- czy fundamenty dołączają (pole "fundamenty_dolaczaja"): czy ostatnie wyniki kwartalne już pokazują efekt (przychody, zysk operacyjny), a jeśli nie — w którym kwartale mogą;
- w "kiedy_sprawdzic" zaznacz "binarne": "tak" przy zdarzeniach, po których kurs może skoczyć albo spaść skokowo;
- ryzyka końca ruchu (pole "ryzyka_konca"): emisja akcji lub jej zapowiedź (prospekt S-3, program ATM, uchwała o emisji), sprzedaż akcji przez insiderów, schemat „kupuj plotki, sprzedawaj fakty” przed zdarzeniem binarnym, konkurencja, euforia w mediach — każde z datą i źródłem; transakcje insiderów z ostatnich 3 miesięcy (Form 4 / powiadomienia z art. 19 MAR) w polu "insiderzy";
- liczby (pole "liczby"): SMA10 (średnia z 10 ostatnich zamknięć tygodniowych), liczba akcji w obiegu teraz i rok temu (z raportów), kapitalizacja — z datą i źródłem; jeśli różnią się od moich twardych danych, opisz różnicę w "uwagi";
- faza ruchu według Ciebie (pole "faza"): wczesna = rynek dopiero zaczął wyceniać katalizator, kurs w górę o mniej niż ok. +60 % od dołka, wyniki jeszcze nie pokazują efektu, ale dołączą; środkowa = katalizator potwierdzony i część efektu już w cenie, wyniki zaczynają to pokazywać; późna = kurs wielokrotnie powyżej dołka, wszystko dobre jest w mediach i w cenie, cel analityków blisko lub poniżej kursu, emisja akcji / sprzedaż insiderów / euforia. W "uzasadnienie" podaj 2–3 konkretne fakty (liczby i daty), dlaczego ta faza, a nie sąsiednia — bez tego odpowiedź jest bezwartościowa;
- najważniejsza przyczyna wzrostu (pole "glowny_powod"): JEDNO zdanie — co dokładnie pcha cenę (konkretne zdarzenie z datą, np. decyzja FDA z dnia…, kontrakt na … mld USD, podniesienie prognozy rocznej do …), link do źródła pierwotnego i szacunek, jaką część wzrostu kursu to tłumaczy (np. "większość", "ok. połowa"). Nie wypełniaj ogólnikami typu „dobre wyniki” — jeśli nie wiesz, napisz "nie ustalono" i wskaż, czego brakuje;
- kluczowe odniesienia (pole "kluczowe_zrodla"): 3–6 najważniejszych dokumentów, które trzeba przeczytać, żeby zweryfikować tezę (komunikat spółki, raport, decyzja regulatora, rejestr badań, notatka analityków) — każdy z tytułem, datą, linkiem i jednym zdaniem „co tam jest ważne”;
- scenariusze na 12 miesięcy (pole "scenariusze"): byczy, bazowy, niedźwiedzi — prawdopodobieństwo w % (suma 100), cena i co musi się stać;
- potencjał dalszego wzrostu (pole "potencjal"): 1–5 (5 = potwierdzony katalizator, wczesna faza, fundamenty dołączają; 1 = ruch wyczerpany albo bez pokrycia);
- czy warto obserwować tę spółkę jako kandydata do małej pozycji na sentymencie, poza moją metodą (pole "obserwuj"): "obserwuj" tylko wtedy, gdy wzrost ma potwierdzony w źródłach katalizator i ruch się nie wyczerpał; "nie", gdy to czysta spekulacja bez potwierdzonych faktów albo ruch wygląda na końcówkę. Nie proponuj wielkości pozycji ani poziomów wyjścia — o tym decyduję sam.
Bądź sceptyczny: sam wzrost kursu nie jest dowodem, że biznes się poprawił.${rz.ruch ? `
Moje twarde dane (notowania tygodniowe i sprawozdania, stan na ostatnie notowanie): ${opisRuchu(rz.ruch)}.` : ""}` : "";
        const kursPola = `"kurs_vs_fundamenty": {"co_widzi_rynek": "2–4 zdania", "charakter": "zmiana biznesu | oczekiwania | przejęcie | sentyment | odbicie", "powody_wzrostu": [{"powod": "jedno krótkie zdanie", "data": "RRRR-MM-DD", "wplyw": "duży | średni | mały", "widac_w_wynikach": "tak | częściowo | nie"}], "katalizatory": [{"data": "RRRR-MM-DD", "zdarzenie": "…"}], "cel_rynku": {"srednia": 0, "niska": 0, "wysoka": 0, "waluta": "USD | PLN", "liczba_analitykow": 0, "data": "RRRR-MM", "zrodlo": "…", "co_zaklada_cena": "jaki wzrost zysku / C/Z wycenia obecny kurs"}, "katalizator": {"co": "…", "data": "RRRR-MM-DD", "typ": "jednorazowy | binarny | trwała zmiana biznesu", "zrodlo": "link", "potwierdzony": "tak | nie"}, "fundamenty_dolaczaja": {"ocena": "tak | częściowo | nie", "uzasadnienie": "…", "kiedy_w_wynikach": "np. Q2 2027"}, "kiedy_sprawdzic": [{"data": "RRRR-MM-DD", "zdarzenie": "np. wyniki za Q4", "na_co_patrzec": "konkretna liczba", "data_pewna": "tak | szacunek", "binarne": "tak | nie"}], "ryzyka_konca": [{"ryzyko": "emisja | insiderzy | sprzedaj fakty | konkurencja | euforia | inne", "opis": "…", "data": "RRRR-MM-DD", "zrodlo": "link"}], "insiderzy": {"bilans_3m": "kupują | sprzedają | brak transakcji", "opis": "kto, ile, kiedy", "zrodlo": "link"}, "liczby": {"sma10": 0, "akcje_teraz_mln": 0, "akcje_rok_temu_mln": 0, "kapitalizacja_mln": 0, "data": "RRRR-MM-DD", "zrodlo": "…", "uwagi": "różnice wobec moich danych"}, "faza": {"faza": "wczesna | środkowa | późna", "uzasadnienie": "2–3 fakty z liczbami i datami"}, "glowny_powod": {"powod": "jedno zdanie: co pcha cenę", "data": "RRRR-MM-DD", "zrodlo": "link", "ile_tlumaczy": "większość | ok. połowa | mniejszość"}, "kluczowe_zrodla": [{"tytul": "…", "data": "RRRR-MM-DD", "link": "…", "co_wazne": "jedno zdanie"}], "scenariusze": [{"nazwa": "byczy | bazowy | niedźwiedzi", "prawdopodobienstwo": 0, "cena": 0, "warunek": "co musi się stać"}], "potencjal": 0, "co_musi_sie_stac": "jakie wyniki i kiedy uzasadniłyby cenę", "czy_uzasadnione": "tak | częściowo | nie | nie wiem", "okazja": {"ocena": "tak | częściowo | nie | nie wiem", "uzasadnienie": "…"}, "sygnaly_ostrzegawcze": ["…"], "obserwuj": {"decyzja": "obserwuj | nie", "uzasadnienie": "…"}, "pewnosc": "wysoka | średnia | niska", "zrodla": ["…"]}`;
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
        const usa = RYNEK_PYT === "USA";
        // USA: liczby (rentowność, marże, wzrost, bilans, alokacja) ocenia aplikacja — AI odpowiada, czy ta jakość ma tezę i wygrywa z konkurencją
        const pytUsa = `### 1. Pytania do oceny (pole "oceny", klucze jak niżej)
Liczby ze sprawozdań (ROIC, marże, wzrost na akcję, bilans, emisje) ocenia moja aplikacja. Od Ciebie potrzebuję tego, czego w liczbach nie ma: czy spółka ma tezę na 3–5 lat i produkt, który wygrywa z konkurencją, czy kurs niesie tylko moda (FOMO, gorący sektor).
${PYT_USA.map(([k, , q]) => `- ${k}: ${q}`).join("\n")}

Jak oceniać — surowo, to ma odsiać przeciętne spółki, a nie potwierdzić, że znana spółka jest dobra:
- "ocena": JEDNO słowo — tak, częściowo, nie albo nie wiem;
- "tak" tylko z konkretnym dowodem (liczba, data, źródło); znana marka, duża kapitalizacja czy popularność wśród inwestorów to nie dowód;
- "uzasadnienie": 1–2 zdania — najpierw fakt z liczbą i datą, potem „Przeciw: …” z najmocniejszym kontrargumentem;
- typowa dobra spółka ma 6–8 odpowiedzi "tak" z 13; jeśli wychodzi Ci 12–13, sprawdź każdą jeszcze raz;
- fosa: wypisz źródła w polu "przewaga_zrodla" (każde z dowodem i trendem); „szeroka” tylko gdy przewaga przetrwa 10+ lat;
- teza i zlamanie: rozwiń w polach "teza" i "zlamanie_tezy" — mierniki z progami, które sprawdzę w kolejnych raportach;
- niecykliczna: sprawdź, czy przychody lub zysk operacyjny spadły w którymkolwiek roku ostatnich 10–15 lat (np. 2009, 2020, 2022–2023) i czy branża jest cykliczna;`;
        const pyt1 = usa ? pytUsa : `### 1. Pytania do oceny (pole "oceny", klucze jak niżej)
Pierwsze 10 pochodzi z książki:
${PYT_KSIAZKA.map(([k, , q]) => `- ${k}: ${q}`).join("\n")}

Cztery uzupełniające (poza książką, ale liczą się do mojej oceny miękkiej, gdy je potwierdzę) — oprzyj je na wyszukanych newsach, komunikatach spółki i raportach, nie na ogólnej opinii:
${PYT_RYNEK.map(([k, , q]) => `- ${k}: ${q}`).join("\n")}

Jak oceniać — surowo, to ma odsiać przeciętne spółki, a nie potwierdzić, że znana spółka jest dobra:
- "ocena": JEDNO słowo — tak, częściowo, nie albo nie wiem;
- "tak" tylko z konkretnym dowodem (liczba, data, źródło); znana marka, duża kapitalizacja czy popularność wśród inwestorów to nie dowód;
- "uzasadnienie": 1–2 zdania — najpierw fakt z liczbą i datą, potem „Przeciw: …” z najmocniejszym kontrargumentem;
- typowa dobra spółka ma 5–7 odpowiedzi "tak" na pierwsze 10 pytań; jeśli wychodzi Ci 9–10, sprawdź każdą odpowiedź jeszcze raz; w czterech uzupełniających "tak" tylko z potwierdzonym faktem i datą (plotka, opinia forum czy sam wzrost kursu to nie dowód);
- niecykliczna: sprawdź, czy przychody lub zysk operacyjny spadły w którymkolwiek roku ostatnich 10–15 lat (np. 2009, 2020, 2022–2023) i czy branża jest cykliczna (półprzewodniki, surowce, chemia, motoryzacja, reklama, budownictwo, banki) — wtedy "nie" albo "częściowo";
- pole do rozwoju i ekspansja: przy spółce, która już dominuje na swoim rynku, dalszy szybki wzrost jest trudniejszy — uwzględnij to;`;
        // USA: ryzyka sprawdzają czerwone flagi (liczby) i mierniki złamania tezy — bez listy ryzyk z książki
        const ryzUsa = `### 2. Ryzyka dla tezy (pole "zlamanie_tezy")
Tylko konkretne, udokumentowane zdarzenia lub procesy, które mogą trwale obniżyć zyski albo tempo wzrostu (konkurent, który już zabiera klientów, regulacja z datą, utrata kluczowego klienta, zmiana technologii). Każde wpisz jako pozycję "zlamanie_tezy" z miernikiem i progiem. Ogólne ryzyka, które ma każda firma, pomiń.`;
        const ryzGpw = `### 2. Ryzyka (pole "ryzyka", klucze jak niżej)
Ocena każdego ryzyka to "nie dotyczy", "przejściowe" albo "trwałe". Domyślnie "nie dotyczy": ogólne, teoretyczne zagrożenie, które istnieje u każdej firmy (każda spółka może kiedyś mieć konkurenta, nową regulację, wahania walut lub wpadkę), NIE jest ryzykiem. Typowa dobra spółka ma 0–1 ryzyka różne od "nie dotyczy"; jeśli wychodzi Ci więcej, zaostrz kryteria.
- "przejściowe": tylko gdy istnieje KONKRETNE, udokumentowane zdarzenie lub proces trwający teraz albo zapowiedziany w ciągu 12 miesięcy (np. toczące się postępowanie, wprowadzana regulacja z datą, nowy konkurent, który już zabiera klientów, ekspozycja walutowa przy znacznej części przychodów lub kosztów) i jego wpływ na zysk wygaśnie lub da się go wchłonąć.
- "trwałe": tylko gdy to zdarzenie lub struktura rynku obniża zyski na stałe i można podać skalę (np. udział przychodów objętych ryzykiem w %, szacowany wpływ na marżę), z datą i źródłem.
- W "uzasadnienie" dla "przejściowe" i "trwałe" podaj fakt: co, kiedy, jaka skala (% przychodów / marży) i źródło. Bez takiego faktu wpisz "nie dotyczy". W "uzasadnienie" dla "nie dotyczy" napisz jednym zdaniem, czemu nie (np. 90% przychodów w USD, brak regulatora z mocą zmiany modelu).
- Ryzyko "ogólne dla całej branży" lub "możliwe w przyszłości" bez konkretu = "nie dotyczy".
${RYZ_AI.map(([k, n]) => `- ${k}: ${n}`).join("\n")}`;
        const zasady = `${pyt1}
- "pewnosc": "wysoka" tylko wtedy, gdy odpowiedź jest jednoznaczna i potwierdzona w źródłach (pewne „nie” przyjmę bez czytania, każde „tak” sprawdzę sam); lepiej "nie wiem" z pewnością "niska" niż zgadywanie lub zmyślone liczby.

${usa ? ryzUsa : ryzGpw}

### 3. Prognoza zysku — przede wszystkim DŁUGOTERMINOWA 3–5 lat, potem najbliższy rok (pole "prognoza_zysku", s. 244–246 książki)
- Weź prognozę przychodów i zysku netto z najnowszych rekomendacji domów maklerskich lub konsensusu (dom maklerski i data; na GPW m.in. biznesradar.pl, stockwatch.pl, strefainwestorow.pl; w USA konsensus analityków i guidance z earnings call).
- Nie przepisuj konsensusu bezkrytycznie — porównaj go z prognozą zarządu, z tempem z ostatnich kwartałów i z trafnością dawnych prognoz dla tej spółki; jeśli zarząd lub wyniki mówią co innego, wpisz wartość skorygowaną i wyjaśnij w "korekta_zarzadu".
- Kwoty w milionach waluty notowań; jeśli źródła podają tylko zysk skorygowany (non-GAAP), podaj go i napisz to w "zrodlo" — nie zostawiaj null tylko z tego powodu.
- Jeśli konsensus podaje tylko prognozę EPS, wpisz ją w "eps_nastepny_rok" (na akcję, w walucie notowań) i obecną liczbę akcji w "akcje_mln"; "zysk_netto_nastepny_rok_mln" = EPS × liczba akcji (to przeliczenie, a nie liczenie prognozy z historii).
- Horyzont: inwestuję długoterminowo, jak Buffett i Peter Lynch — cierpliwość i czas na rynku biją momentum i sentyment. Pierwszego roku zysków NIE zakładam jako podstawy: inwestycja zaczyna się zwracać dopiero w 3. roku, a największy zysk przychodzi po 5 latach. Dlatego SZUKAJ PRZEDE WSZYSTKIM ESTYMACJI DŁUGOTERMINOWYCH, nie rocznych: średniorocznego wzrostu zysku netto / EPS na 3 i na 5 lat (konsensus „long-term growth”, „EPS growth next 5Y”, prognozy na lata +2, +3 i dalsze, cele zarządu na 3–5 lat, raporty branżowe o rozmiarze rynku), prognozowanego zysku netto za 3 i 5 lat oraz średniorocznego wzrostu przychodów na 5 lat. Prognoza na najbliższy rok jest tylko pomocnicza (baza do C/Z) — nie opieraj na niej oceny. Jeśli dostępne są tylko prognozy roczne, rozciągnij je na kolejne lata (+2, +3) i napisz, że to ekstrapolacja z konsensusu. Rozróżniaj, co jest estymacją analityków (z datą i źródłem), a co Twoją oceną — przy długim horyzoncie liczy się wiarygodność (pewność wysoka / średnia / niska).
- Do mojego skanera USA: "wzrost_eps_2_lata_proc_rocznie" (średnioroczny wzrost EPS w następnych 2 latach wg konsensusu analityków), "wzrost_przychodow_2_lata_proc_rocznie" (to samo dla przychodów) i "wzrost_zysku_5_lat_proc_rocznie" (długoterminowy wzrost EPS 5 lat) — liczby w %, z konsensusu z datą, bez zgadywania (brak danych = null).
- Pola długoterminowe: "wzrost_zysku_5_lat_proc_rocznie" i "wzrost_zysku_3_lata_proc_rocznie" (średniorocznie, w %), "zysk_netto_za_3_lata_mln" i "zysk_netto_za_5_lat_mln", "wzrost_przychodow_5_lat_proc_rocznie", "pewnosc_dlugoterminowa", "zrodlo_dlugoterminowe"; "wzrost_zysku_proc_rocznie" = ten sam wzrost z najdłuższego dostępnego horyzontu (5 lat, a gdy brak — 3 lata).
- Dodaj szanse i zagrożenia z rekomendacji.
- Bez cen docelowych i zaleceń „kupuj / trzymaj / sprzedaj” — ta metoda ich nie używa. Brak rekomendacji i prognozy zarządu → liczby null i "brak prognozy" w "zrodlo"; nie licz prognozy sam z historii.

### 4. Zarząd: zapowiedzi a wyniki (pola "prognozy_zarzadu" i "dowozi_zapowiedzi", s. 249–250)
Co zarząd zapowiadał rok temu i w ostatnich kwartałach (konkretne liczby z datą) i co faktycznie wyszło. Czy w ostatnich 3–4 kwartałach spółka wyraźnie NIE dowozi obietnic? Uwzględnij długoterminowe wskaźniki rdzenia biznesu (liczba sklepów, klientów, sprzedanych urządzeń) — jeśli rdzeń rośnie zgodnie z zapowiedziami, słabsze kwartały to jeszcze nie „nie dowozi”.

### 5. Fakty spoza raportów (pole "fakty_spoza_raportow") i dane alternatywne (pole "dane_alternatywne", s. 237)
Twarde dowody do pytań z punktu 1, których nie ma w sprawozdaniach. Każda liczba i zdarzenie z datą i linkiem; czego nie znajdziesz, wpisz null — nie szacuj i nie uzupełniaj z pamięci:
- rynek: wielkość rynku, tempo jego wzrostu (raport branżowy lub dane zarządu), udział spółki i główni konkurenci z udziałami;
- klienci: udział największego klienta i 10 największych w przychodach, udział przychodów powtarzalnych (abonamenty, umowy wieloletnie, serwis), retencja;
- zamowienia: portfel zamówień (backlog) i jego zmiana rok do roku, jeśli spółka go podaje;
- sila_cenowa: podwyżki cen w ostatnich 2 latach i czy klienci odeszli;
- zarzad: prezes i od kiedy, czy założyciel, udział zarządu w akcjach, transakcje insiderów z 12 miesięcy (kto, ile), zmiany w zarządzie;
- kapital: zapowiedziane emisje akcji, duże przejęcia, zapadalność długu w najbliższych 2 latach;
- prawne: sprawy prawne i regulacyjne, które mogą realnie zmienić wyniki;
- terminy: najbliższy raport kwartalny, walne, dzień inwestora.
Dane alternatywne: wygrane przetargi i kontrakty, trend wyszukiwań (Google Trends), liczba i ton opinii klientów, ruch w aplikacjach lub sklepach — co pokazują i czy potwierdzają rozwój.

### 6. Pytania „dlaczego” do moich liczb (pole "wyjasnienia_flag", s. 255–266 — wskaźnik nie myśli za inwestora)
${usa && (flagi || []).some((f) => /^\[/.test(f)) ? FLAGI_JAKOSCI_ZASADY + "\n" : ""}Jedna pozycja na każdą flagę; pole "flaga" przepisz dokładnie:
${(flagi && flagi.length ? flagi : []).concat([FLAGA_PRZEJECIA]).map((f) => `- ${f}`).join("\n")}${rz ? `

### Szczegóły do pytań katalizator, nastroje i skok (pola "sentyment" i "kurs_vs_fundamenty") — dowody dla odpowiedzi z punktu 1; nie zmieniają werdyktu metody

${sentZasady}

${kursZasady}` : ""}`;
        const pola = `  "oceny": {
${PYT_AI.map(([k]) => `    "${k}": ${o}`).join(",\n")}
  },
${usa ? "" : `  "ryzyka": {
${RYZ_AI.map(([k]) => `    "${k}": {"ocena": "nie dotyczy | przejściowe | trwałe", "uzasadnienie": "…", "pewnosc": "wysoka | średnia | niska"}`).join(",\n")}
  },
`}${usa ? `  "teza": {"w_3_zdaniach": "dlaczego za 5 lat zarabia wyraźnie więcej", "silnik_wzrostu": "co konkretnie napędza wzrost", "co_musi_sie_udac": ["…"]},
  "przewaga_zrodla": [{"zrodlo": "wartości niematerialne | koszty zmiany | efekt sieci | przewaga kosztowa | efektywna skala", "sila": "szeroka | wąska | brak", "dowod": "fakt z liczbą i datą", "trend": "rośnie | stabilna | słabnie"}],
  "produkt": {"wygrywa": "tak | częściowo | nie | nie wiem", "dowody": ["retencja, NPS, odnowienia, podwyżki cen — z liczbą i datą"], "nowosci": ["nowe produkty z ostatnich 2 lat i ich wynik"]},
  "zlamanie_tezy": [{"zdarzenie": "co złamie tezę", "miernik": "co mierzyć", "prog": "próg, np. retencja < 110 %", "kiedy_sprawdzic": "raport / RRRR-MM"}],
` : ""}  "model_biznesowy": "2–3 zdania: na czym zarabia, kto jest klientem",
  "czynniki": ["mierzalne wskaźniki, od których zależą wyniki"],
  "segmenty": [{"nazwa": "…", "udzial_proc": 70}],
  "swot": {"mocne": ["…"], "slabe": ["…"], "szanse": ["…"], "zagrozenia": ["…"]},
  "kpi": ["co śledzić w raportach kwartalnych"],
  "prognozy_zarzadu": [{"data": "RRRR-MM", "obietnica": "konkretna liczba lub cel", "wynik_faktyczny": "co wyszło (liczba, okres)", "czy_dowiezione": "tak | nie | w toku"}],
  "dowozi_zapowiedzi": {"ocena": "tak | częściowo | nie | nie wiem", "kwartaly_ponizej": 0, "uzasadnienie": "ile z ostatnich 4 kwartałów wyraźnie poniżej zapowiedzi i dlaczego"},
  "wzrost_3_5_lat": {"ocena": "tak | częściowo | nie", "przychody_proc_rocznie": 12, "uzasadnienie": "czy wzrost przychodów i zysku operacyjnego da się utrzymać 3–5 lat"},
  "prognoza_zysku": {"rok": "RRRR", "przychody_nastepny_rok_mln": 0, "zysk_netto_nastepny_rok_mln": 0, "eps_nastepny_rok": 0, "akcje_mln": 0, "wzrost_eps_2_lata_proc_rocznie": 0, "wzrost_przychodow_2_lata_proc_rocznie": 0, "wzrost_zysku_5_lat_proc_rocznie": 0, "wzrost_zysku_3_lata_proc_rocznie": 0, "zysk_netto_za_3_lata_mln": 0, "zysk_netto_za_5_lat_mln": 0, "wzrost_przychodow_5_lat_proc_rocznie": 0, "wzrost_zysku_proc_rocznie": 0, "pewnosc_dlugoterminowa": "wysoka | średnia | niska", "zrodlo_dlugoterminowe": "konsensus / zarząd / raport branżowy — z datą (albo: brak estymacji długoterminowych)", "zrodlo": "dom maklerski / konsensus / zarząd — z datą (albo: brak prognozy)", "korekta_zarzadu": "co mówi zarząd i jak to zmienia prognozę", "szanse": ["…"], "zagrozenia": ["…"]},
  "dane_alternatywne": [{"co": "przetargi | Google Trends | opinie klientów | inne", "obserwacja": "co pokazują", "data": "RRRR-MM", "zrodlo": "link"}],
  "fakty_spoza_raportow": {"rynek": {"wielkosc_mln": 0, "waluta": "USD | PLN", "wzrost_proc_rocznie": 0, "udzial_spolki_proc": 0, "konkurenci": [{"nazwa": "…", "udzial_proc": 0}], "data": "RRRR", "zrodlo": "link"}, "klienci": {"najwiekszy_klient_proc": 0, "top10_proc": 0, "przychody_powtarzalne_proc": 0, "retencja": "…", "data": "RRRR", "zrodlo": "link"}, "zamowienia": {"wartosc_mln": 0, "zmiana_rr_proc": 0, "data": "RRRR-MM", "zrodlo": "link"}, "sila_cenowa": {"opis": "podwyżki i reakcja klientów", "data": "RRRR-MM", "zrodlo": "link"}, "zarzad": {"prezes": "…", "od_roku": "RRRR", "zalozyciel": "tak | nie", "udzial_zarzadu_proc": 0, "insiderzy_12m": "kupują | sprzedają | brak transakcji — kto, ile", "zmiany": "…", "zrodlo": "link"}, "kapital": {"emisje": "…", "przejecia": "…", "zapadalnosc_dlugu": "…", "zrodlo": "link"}, "prawne": [{"sprawa": "…", "mozliwy_wplyw": "…", "status": "…", "zrodlo": "link"}], "terminy": [{"data": "RRRR-MM-DD", "zdarzenie": "…"}]},
  "wyjasnienia_flag": [{"flaga": "…", "wyjasnienie": "dlaczego tak jest", "ocena": "zdrowe | do sprawdzenia | groźne", "zrodla": ["…"]}]${rz ? ",\n  " + sentPola + ",\n  " + kursPola : ""}`;
        return { zasady, pola };
    }

    /** Prompt: sam JSON, bez opisu (opis buduje aplikacja). `opis` = spółka i fakty z danych. */
    /** Prompt analizy miękkiej (karta, kroki 5–6): pytania z książki; `flagi` = nasze twarde flagi z pytaniem „dlaczego”;
        `rz` tylko w zakładce Analiza (osobna część momentum — na karcie nie). Sam JSON, bez opisu (opis buduje aplikacja). */
    /** `raport` (opcjonalnie, AI.raportTwardy) = nasz pełny twardy raport → prompt prosi też o pole "podsumowanie" (pełna analiza spółki, sugestia AI). */
    function prompt(opis, rz, flagi, raport, dzis) {
        const c = czescMiekka(rz, false, flagi), ps = raport ? czescPodsumowania() : null;
        const pola = `  "model": "nazwa i wersja modelu AI, który odpowiada",
${c.pola}${ps ? ",\n  " + ps.pola : ""},
  "uwagi": "wszystko, co chcesz dodać poza polami powyżej (albo null)"`;
        return `Jesteś doświadczonym analitykiem giełdowym z dostępem do internetu.${dzis ? ` Dziś jest ${dzis}.` : ""} Przeanalizuj spółkę ${opis}

Cel: ${RYNEK_PYT === "USA" ? "czy spółka, która w liczbach wygląda na jakościową, ma tezę na 3–5 lat i produkt, który wygrywa z konkurencją — tylko to, czego nie ma w sprawozdaniach finansowych" + (raport ? "; na końcu podsumowanie z Twoją sugestią." : ".") : raport ? "pełna ocena spółki na lata według metody z książki „Inwestowanie aktywne w praktyce”: mój raport z liczbami (niżej) + to, czego nie ma w sprawozdaniach finansowych — a na końcu podsumowanie z Twoją sugestią." : "odpowiedzi na pytania metody z książki „Inwestowanie aktywne w praktyce” — tylko to, czego nie ma w sprawozdaniach finansowych."}

Jak pracować:
1. ${raport ? "Przeczytaj mój raport z liczbami — dane ze sprawozdań są już policzone, nie zbieraj ich drugi raz." : "Liczb ze sprawozdań nie zbieraj — mam je."}
2. Wyszukaj najnowsze źródła: raporty roczne i kwartalne, prezentacje wynikowe i transkrypcje konferencji, wywiady zarządu, raporty branżowe, rekomendacje domów maklerskich (tylko prognozy wyników, szanse i zagrożenia — bez cen docelowych). Przy faktach podawaj datę i link.
3. Odpowiedz na punkty 1–6${ps ? ", a na końcu złóż podsumowanie (punkt 7)" : ""}${rz ? " i część „Szczegóły do pytań katalizator, nastroje i skok”" : ""}.
4. Oddaj wszystko jako JEDEN obiekt JSON w jednym bloku kodu, według „Formatu odpowiedzi” na końcu.${ps ? " Podsumowanie to pole \"podsumowanie\" wewnątrz tego JSON-a, nie tekst pod nim." : ""} Nie pisz nic przed blokiem ani po nim — jeśli chcesz coś dodać, wpisz to w pole "uwagi".
${raport ? `\n${raport}\n` : ""}
${c.zasady}${ps ? `\n\n${ps.zasady}` : ""}

### Format odpowiedzi
${ZASADY_JSON}
W polach z wartościami do wyboru (np. "tak | częściowo | nie | nie wiem") wpisz JEDNĄ wartość, bez kresek. Liczby: zera w szablonie to tylko miejsce na liczbę — wpisz prawdziwą wartość albo null.

\`\`\`json
{
${pola}
}
\`\`\`

${koniecJSON(ps ? "podsumowanie" : null)}`;
    }

    /** Krótki prompt tylko „co widzi rynek” — gdy analiza miękka spółki jest już aktualna (zakładka Analiza, top wzrostów kursu). */
    /** Prompt dla całej listy top 10 po 6 miesiącach naraz (etap 3 planu satelity): model porównuje spółki między sobą.
        `spolki` = [{t, n, opis, rz}] (rz = AI.rozjazd(metoda, true) z twardymi danymi ruchu), `rynek` = "USA" | "GPW", `dzis` = RRRR-MM-DD. */
    /** Prompt dla rynku `rynek` — pytania analizy miękkiej tego rynku, potem przywraca poprzedni zestaw. */
    function promptLista(spolki, rynek, dzis) {
        const pop = RYNEK_PYT; ustawRynek(rynek);
        try { return promptLista_(spolki, rynek, dzis); } finally { ustawRynek(pop); }
    }
    function promptLista_(spolki, rynek, dzis) {
        const c = czescMiekka({ r6: 0, r1: null, r3: null, werdykt: "odrzuc", slabe: [] }, true);
        const pola = c.pola.replace(/^ {2}/, "").replace(/\n {2}/g, "\n      ");
        const lista = spolki.map((x, i) => `${i + 1}. ${x.t} — ${x.opis}${x.rz ? `
   Kurs: ${[[x.rz.r6, "6 m"], [x.rz.r1, "12 m"]].filter(([v]) => v != null).map(([v, t]) => `${Math.round(v * 100)}% w ${t}`).join(", ")}; metoda z książki: ${WERDYKT_TXT[x.rz.werdykt] || "?"}${x.rz.slabe.length ? ` (niespełnione: ${x.rz.slabe.slice(0, 4).join("; ")})` : ""}.${x.rz.ruch ? `
   Moje twarde dane: ${opisRuchu(x.rz.ruch)}.` : ""}` : ""}`).join("\n");
        const zasady = c.zasady.replace(/^Kurs a fundamenty[^\n]*\n/, "");
        return `Jesteś doświadczonym analitykiem giełdowym. Dziś jest ${dzis}. Poniżej ${spolki.length} spółek z ${rynek === "GPW" ? "GPW" : "giełd USA"}, których kurs wzrósł najbardziej w ostatnich 6 miesiącach. Szukam 1–3 spółek, które mogę obserwować jako małe pozycje na sentymencie (poza moją metodą inwestowania na lata). Chcę zrozumieć, dlaczego każda z nich rośnie, czy stoi za tym potwierdzony katalizator i czy ruch ma jeszcze potencjał — tak, żeby nie wejść na końcu wzrostu.

Przeszukaj sieć dla KAŻDEJ spółki osobno (raporty i komunikaty spółki, rejestry, decyzje regulatorów, media finansowe), potem porównaj spółki między sobą i ułóż ranking od największego do najmniejszego potencjału dalszego wzrostu (pole "ranking" — tickery).

Spółki:
${lista}

Dla każdej spółki odpowiedz na te pytania:
Kurs a fundamenty (pole "kurs_vs_fundamenty"): wyjaśnij, co widzi rynek, czego nie widać jeszcze w sprawozdaniach:
${zasady}

${ZASADY_JSON} Każda spółka z listy musi mieć swój wpis (pole "ticker" dokładnie jak na liście).

Format:
{
  "model": "nazwa i wersja modelu AI, który odpowiada",
  "data": "${dzis}",
  "ranking": ["TICKER", "…"],
  "spolki": [
    {
      "ticker": "TICKER",
      ${pola}
    }
  ]
}

${koniecJSON()}`;
    }
    /** Rozdziela odpowiedź na prompt listy: [{t, tekst}] — tekst = JSON z kurs_vs_fundamenty i sentymentem jednej spółki (miejsce z rankingu),
        gotowy do AI.dodajOdpowiedz; `brak` = tickery z listy bez wpisu, `obce` = wpisy spoza listy. */
    function rozdzielListe(tekst, tickery) {
        const z = znajdzJSON(tekst, false, "spolki");
        if (!z || !Array.isArray(z.dane.spolki)) return null;
        const d = z.dane, norm = (t) => String(t || "").trim().toUpperCase().replace(/\.(US|WA|PL)$/, "");
        const lista = (tickery || []).map(norm), rank = (Array.isArray(d.ranking) ? d.ranking : []).map(norm);
        const wynik = [], obce = [];
        d.spolki.forEach((s) => {
            if (!s || typeof s !== "object" || !s.kurs_vs_fundamenty) return;
            const t = norm(s.ticker);
            if (lista.length && !lista.includes(t)) { obce.push(t); return; }
            const kv = Object.assign({}, s.kurs_vs_fundamenty);
            if (rank.includes(t)) kv.miejsce = rank.indexOf(t) + 1;
            wynik.push({ t, tekst: JSON.stringify({ model: d.model || "", kurs_vs_fundamenty: kv, sentyment: s.sentyment || null }) });
        });
        return { model: String(d.model || "").trim(), spolki: wynik, brak: lista.filter((t) => !wynik.some((w) => w.t === t)), obce };
    }
    function promptKurs(opis, rz) {
        const c = czescMiekka(rz, true);
        if (!c) return "";
        return `Jesteś doświadczonym analitykiem giełdowym. Spółka ${opis}

Analizę biznesu (przewaga, rynek, zarząd, ryzyka) mam już zrobioną. Teraz chcę zrozumieć tylko jedno: dlaczego kurs tak rośnie. Korzystaj z możliwie najnowszych źródeł: raportów bieżących, komunikatów, prezentacji wynikowych, konferencji zarządu, rekomendacji, wiadomości.

${ZASADY_JSON}
${c.zasady}

Format:
{
  "model": "nazwa i wersja modelu AI, który odpowiada",
${c.pola}
}

${koniecJSON()}`;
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
    /** Stan analizy miękkiej. `pilnuj` = false (spółka spoza krótkiej listy i portfela; audyt, grudzień 2026: odświeżać co kwartał tylko tam,
        gdzie decyzja jest blisko) → starsza analiza dalej liczy się jako aktualna, z dopiskiem `dawna` w podpowiedzi. */
    function stan(wpis, kw, pilnuj = true) {
        if (!wpis || !wpis.ai || !String(wpis.ai).trim()) return { s: "brak", pk: null, data: null, czeka: 0 };
        const n = dane(wpis), pk = n ? punkty(n, wpis) : null;
        const czeka = n ? PYT_DECYZJE.filter(([k]) => !rozstrzygniecie(wpis, k)).length : 0;
        const granica = wpis.ai_kw || wpis.ai_data || "";
        const stara = !!(kw && granica && kw > granica);
        return { s: stara && pilnuj ? "stara" : "ok", dawna: stara && !pilnuj, pk, data: wpis.ai_data || null, czeka, modele: n ? n.modele.length : 0 };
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
        const tytul = (st.dawna ? "analiza miękka z wcześniejszego kwartału — odświeżanie co kwartał pilnujemy tylko na krótkiej liście i w portfelu" : d.o) + (st.data ? ` (zapisana ${st.data})` : "") + (st.pk ? `; ocena miękka (Twoje ✓) ${pk.trim()}, propozycja AI ${String(st.pk.ai).replace(".", ",")}/${st.pk.max}` : "") + (st.czeka ? `; ${st.czeka} pytań czeka na Twoją decyzję — liczą się dopiero po potwierdzeniu` : "");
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

    // ---- pełna analiza: twardy raport + odpowiedzi miękkie → podsumowanie i sugestia AI (użytkownik, grudzień 2026: „połączyć analizę twardą
    // + miękką i dać summary i werdykt … jak to się ma do sentymentu i czy to dobra inwestycja jako sugestia. Nie porada inwestycyjna”).
    // Sugestia NIGDY nie zmienia werdyktu metody, punktów ani kolejności list — to tylko znacznik do sprawdzenia.
    const SUGESTIA = { dobra: ["dobry", "✓", "Dobra inwestycja", "AI: dobra"], obserwuj: ["uwaga", "◐", "Obserwuj", "AI: obserwuj"], slaba: ["zly", "✕", "Raczej nie", "AI: raczej nie"] };
    const SUG_RANGA = { slaba: 0, obserwuj: 1, dobra: 2 };
    const RELACJA = { fundamenty: "fundamenty lepsze niż sentyment", zgodne: "fundamenty i sentyment zgodne", sentyment: "sentyment lepszy niż fundamenty" };
    const ST_TXT = { ok: "spełnione", czesc: "częściowo", nie: "NIE", brak: "brak danych", nd: "nie dotyczy" };
    const P1 = (v, znak) => v == null || !Number.isFinite(+v) ? "–" : `${znak && v > 0 ? "+" : ""}${(Math.round(v * 1000) / 10).toString().replace(".", ",")}%`;
    const MLN = (v, wal) => v == null || !Number.isFinite(+v) ? "–" : `${Math.round(v / 1e6).toLocaleString("pl-PL")} mln ${wal}`;
    const PROC_K = ["przychody", "ebit", "dzwignia"];
    /** Wartość punktu kontrolnego metody jako krótki tekst (kształt `v` zależy od punktu — patrz metoda.py). */
    function wartoscKontroli(c, wal) {
        const v = c.v;
        if (v == null) return "";
        if (c.k === "kapitalizacja") return MLN(v, wal);
        if (c.k === "wyplaty") return `${v} lat`;
        if (c.k === "dzwignia" && Array.isArray(v)) return `marża EBIT ${P1(v[0])} → ${P1(v[1])}`;
        if (c.k === "wyplaty_fcf" && Array.isArray(v)) return `wypłaty 5 lat ${MLN(v[0], wal)}, FCF 5 lat ${MLN(v[1], wal)}${v[2] != null ? `, zmiana długu ${MLN(v[2], wal)}` : ""}`;
        if (c.k === "fcf") return `FCF ${MLN(v, wal)}`;
        if (c.k === "przewartosciowanie") return `${String(Math.round(v * 10) / 10).replace(".", ",")} lat`;
        if (Array.isArray(v) && v.length === 2 && v.every((x) => Number.isInteger(x))) return `${v[0]} z ${v[1]}`;
        if (typeof v === "number") return PROC_K.includes(c.k) ? `${P1(v)} rocznie` : String(Math.round(v * 100) / 100).replace(".", ",");
        return "";
    }
    /** Twardy raport naszej metody jako tekst do promptu: o = karta.metoda, x = {waluta, punkty, krotka, wycena {cz, stosunek, etykieta, wzrost, zr, gzr}}. */
    function raportTwardy(o, x) {
        if (!o) return "";
        x = x || {};
        const wal = x.waluta || (o.progi && o.progi.waluta) || "", tab = (l) => Array.isArray(l) ? l : [];
        const linie = (l, st) => tab(l).map((c) => { const w = Array.isArray(c.v) && c.v.length === 2 && c.v[1] === 0 ? "" : wartoscKontroli(c, wal);
            return `  - ${c.n}: ${(st || ST_TXT)[c.s] || c.s}${w ? ` (${w})` : ""}${c.o && typeof c.o === "string" ? ` — ${c.o}` : ""}`; }).join("\n");
        // teksty źródeł wyceny z karty mają podpowiedzi dla użytkownika („wpisz prognozę…”) — modelowi wystarczy samo źródło
        const zrodlo = (t) => String(t || "").replace(/\s*\((brak prognoz[^)]*)\)/i, "").replace(/\s*—\s*wpisz[^]*$/i, "").trim();
        const pr = o.progi || {};
        const lata = tab(o.lata).slice(-6).map((r) => `  - ${String(r.rok).slice(0, 10)}: przychody ${MLN(r.przychody, wal)}, EBIT ${MLN(r.ebit, wal)}, zysk netto ${MLN(r.zysk, wal)}, marża EBIT ${P1(r.marza)}`).join("\n");
        const sp = (o.sprawozdania && o.sprawozdania.kontrole) || [];
        const w = Object.assign({}, o.wycena || {}, x.wycena || {}), k = o.kurs || {}, rn = k.rynek || {};
        const kw = tab(o.kwartaly).slice(-4).map((q) => `${q.kw} ${P1(q.przychody_rr, true)} / ${P1(q.ebit_rr, true)} / ${P1(q.zysk_rr, true)}`).join("; ");
        const STAN = { spokoj: "rynek spokojny", korekta: "korekta rynku", bessa: "bessa" };
        return `### Mój raport z liczbami (policzony ze sprawozdań finansowych${x.dzis ? `, dane z ${x.dzis}` : ""})
Nie zbieraj tych liczb drugi raz i nie licz ich od nowa. Jeśli Twoje źródła wyraźnie się różnią (ponad 5 %), wpisz to w "podsumowanie.rozbieznosci". Statusy: „spełnione” / „częściowo” / „NIE” = wobec progów mojej metody${pr.przychody != null ? ` (wzrost przychodów i EBIT na akcję co najmniej ${P1(pr.przychody)} rocznie, kapitalizacja co najmniej ${MLN(pr.kapitalizacja, wal)}, lata z wypłatą (${pr.wyplata || "dywidenda"}) co najmniej ${pr.lata_wyplat})` : ""}.
- werdykt metody: ${WERDYKT_TXT[o.werdykt] || o.werdykt} (spełnia = skaner 4 z 4, regularny wzrost przychodów i EBIT, kurs w długim trendzie)${x.punkty != null ? `; warunki metody ${String(x.punkty).replace(".", ",")} z ${x.punktyMax || 17}` : ""}${x.krotka ? `; ${x.krotka}` : ""}
- krok 1, skaner (5 lat, na akcję):
${linie(o.skaner)}
- krok 2, historia:
${linie(tab(o.historia).filter((c) => c.k !== "trend"))}
- roczne wyniki (ostatnie lata obrotowe):
${lata || "  - brak"}
- krok 3, sprawozdania (informacyjnie):
${linie(sp)}
- krok 4, kurs: 1 rok ${P1(k.r1, true)}, 3 lata ${P1(k.r3, true)}, 5 lat ${P1(k.r5, true)}, od szczytu 52 tyg. ${P1(k.od_szczytu)}, zmienność ${P1(k.zm)} (mediana ${P1(k.zm_med)})${k.indeks ? `; ${k.indeks} ${P1(rn.od_szczytu)} od szczytu (${STAN[rn.stan] || "?"})` : ""}; długi trend (kurs wyżej niż 3 i 5 lat temu): ${ST_TXT[k.dlugi] || "–"}; spadek: ${({ ok: "brak niepokojącego spadku", czesc: "spadek większy niż rynku (częściowo)", nie: "NIEPOKOJĄCY SPADEK" })[k.spadek] || "–"}
- krok 7, wycena: C/Z do prognozowanego zysku ${w.cz != null ? String(Math.round(w.cz * 10) / 10).replace(".", ",") : "–"}, wzrost zysku ${P1(w.wzrost)} rocznie, wzrost ÷ C/Z ${w.stosunek != null ? String(Math.round(w.stosunek * 100) / 100).replace(".", ",") : "–"} → „${w.etykieta || "–"}”${w.zr ? `; zysk: ${zrodlo(w.zr)}` : ""}${w.gzr ? `; wzrost: ${zrodlo(w.gzr)}` : ""}${/brak prognoz|historycz|ostatnich 4 kwarta/i.test(String(w.zr || "") + String(w.gzr || "")) ? " — to założenie zastąpi Twoja prognoza z punktu 3" : ""}
- krok 8, sygnały sprzedaży:
${linie(o.sprzedaz, { ok: "brak sygnału", nie: "SYGNAŁ", brak: "brak danych" })}${kw ? `
- ostatnie kwartały r/r (przychody / EBIT / zysk netto): ${kw}` : ""}`;
    }
    /** Część promptu: podsumowanie całej spółki (twarde + miękkie) i sugestia. {zasady, pola}. */
    function czescPodsumowania() {
        const zasady = `### 7. Podsumowanie całej spółki (pole "podsumowanie" w TYM SAMYM obiekcie JSON — nie osobny tekst pod blokiem kodu)
Napisz je na końcu, gdy masz już punkty 1–6:
- połącz mój raport z liczbami z tym, co ustaliłeś poza raportami (rynek, przewaga, zarząd, ryzyka, prognozy);
- "sugestia": "dobra inwestycja", "obserwuj" albo "raczej nie" — Twoja sugestia na lata, NIE porada inwestycyjna; bez wielkości pozycji, cen docelowych i momentów wyjścia;
- "teza": 2–3 zdania — dlaczego ta spółka mogłaby zarabiać dla akcjonariuszy przez lata (albo dlaczego nie);
- "za" i "przeciw": po 2–4 najważniejsze argumenty z liczbami; w "przeciw" najmocniejszy kontrargument, nawet przy sugestii "dobra inwestycja";
- "zgodnosc_z_metoda": czy zgadzasz się z werdyktem mojej metody i dlaczego (np. metoda odrzuca przez jednorazową stratę, a biznes jest zdrowy — albo odwrotnie);
- "fundamenty_vs_sentyment": jak nastawienie rynku i newsy z ostatnich 6 miesięcy mają się do fundamentów — czy dobre lub złe wiadomości są już w cenie, i czy sentyment jest lepszy, gorszy czy zgodny z fundamentami (OSOBNY punkt — nie zmienia oceny metody);
- "co_zmieni_ocene": konkretne liczby lub zdarzenia z datą, które zmieniłyby sugestię (np. „marża EBIT poniżej 20% w raporcie za Q2 2027”);
- "rozbieznosci": gdzie Twoje dane różnią się od mojego raportu (liczba, moja wartość, Twoja, źródło); pusta lista, gdy się zgadzają;
- oceniaj surowo: przeciętna spółka to "obserwuj", nie "dobra inwestycja".`;
        const pola = `"podsumowanie": {"sugestia": "dobra inwestycja | obserwuj | raczej nie", "pewnosc": "wysoka | średnia | niska", "teza": "2–3 zdania", "za": ["…"], "przeciw": ["…"], "zgodnosc_z_metoda": {"ocena": "tak | częściowo | nie", "dlaczego": "…"}, "fundamenty_vs_sentyment": {"nastawienie": "pozytywne | neutralne | negatywne", "relacja": "fundamenty lepsze | zgodne | sentyment lepszy", "w_cenie": "tak | częściowo | nie", "opis": "…", "zrodla": ["link"]}, "co_zmieni_ocene": [{"co": "…", "kiedy": "RRRR-MM"}], "rozbieznosci": [{"liczba": "…", "moja": "…", "twoja": "…", "zrodlo": "link"}]}`;
        return { zasady, pola };
    }
    function podsumowanieZ(x) {
        if (!x || typeof x !== "object") return null;
        const t = (v) => v == null ? "" : String(v).trim(), l = (v) => (Array.isArray(v) ? v : []).map((y) => y && typeof y === "object" ? y : t(y)).filter(Boolean);
        const b = bezOgonkow(x.sugestia);
        const sugestia = /\|/.test(b) ? "" : /^(dobr|tak|kup|warto)/.test(b) ? "dobra" : /^(obs|czek|neutr)/.test(b) ? "obserwuj" : /^(racz|nie|slab|unik|odrz)/.test(b) ? "slaba" : "";
        const fs = x.fundamenty_vs_sentyment && typeof x.fundamenty_vs_sentyment === "object" ? x.fundamenty_vs_sentyment : null;
        const rel = fs ? bezOgonkow(fs.relacja) : "";
        const zm = x.zgodnosc_z_metoda && typeof x.zgodnosc_z_metoda === "object" ? x.zgodnosc_z_metoda : { ocena: x.zgodnosc_z_metoda };
        const r = { sugestia, pewnosc: pewnosc(x.pewnosc), teza: t(x.teza), za: l(x.za).filter((y) => typeof y === "string"), przeciw: l(x.przeciw).filter((y) => typeof y === "string"),
            zgodnosc: { ocena: ocena(zm.ocena), dlaczego: t(zm.dlaczego) },
            sent: fs ? { nast: sentyment({ nastawienie: fs.nastawienie, podsumowanie: "x" }).nast, relacja: /^fund/.test(rel) ? "fundamenty" : /^zgod/.test(rel) ? "zgodne" : /^sent/.test(rel) ? "sentyment" : "",
                w_cenie: ocena(fs.w_cenie), opis: t(fs.opis), zrodla: l(fs.zrodla).filter((y) => typeof y === "string") } : null,
            zmieni: l(x.co_zmieni_ocene).map((y) => typeof y === "object" ? { co: t(y.co), kiedy: t(y.kiedy) } : { co: y, kiedy: "" }).filter((y) => y.co && !/^…$/.test(y.co)),
            rozb: l(x.rozbieznosci).filter((y) => typeof y === "object").map((y) => ({ liczba: t(y.liczba), moja: t(y.moja), twoja: t(y.twoja), zrodlo: t(y.zrodlo) })).filter((y) => y.liczba && y.liczba !== "…") };
        if (/\|/.test(t(x.sugestia)) || /^2–3 zdania$/.test(r.teza)) return null;     // przepisany szablon
        return r.sugestia || r.teza ? r : null;
    }
    /** Sugestia zbiorcza z kilku modeli: głos ważony pewnością, remis → ostrożniej. {s, zgoda, n, lista} albo null. */
    function sugestia(a) {
        const l = a && Array.isArray(a.podsumowanie) ? a.podsumowanie.filter((x) => x.sugestia) : [];
        if (!l.length) return null;
        const v = glos(l.map((x) => ({ ocena: x.sugestia, pewnosc: x.pewnosc })), (p, q) => SUG_RANGA[p] - SUG_RANGA[q]);
        return { s: v.ocena, zgoda: v.zgoda, n: l.length, lista: l };
    }
    function znacznikSugestii(s, esc) {
        if (!s) return "";
        const [k, i, , krotki] = SUGESTIA[s.s];
        const tyt = `Sugestia AI z pełnej analizy (${s.lista.map((x) => `${x.model}: ${SUGESTIA[x.sugestia][2].toLowerCase()}`).join("; ")}) — nie porada inwestycyjna; nie zmienia werdyktu metody ani kolejności.`;
        return ` <span class="pill ${k} sug-zn" title="${esc(tyt)}"><i aria-hidden="true">${i}</i>${esc(krotki)}${s.n > 1 ? ` <small>${s.zgoda < 1 ? "spór" : s.n + " mod."}</small>` : ""}</span>`;
    }
    /** Widok podsumowania na karcie: sugestia zbiorcza + każdy model osobno (teza, za / przeciw, zgodność z metodą, sentyment, co zmieni ocenę, rozbieżności). */
    function podsumowanieHTML(a, esc, linkuj) {
        const s = sugestia(a);
        const lista = a && Array.isArray(a.podsumowanie) ? a.podsumowanie : [];
        if (!lista.length) return "";
        const lk = linkuj || ((z) => jestLink(z) ? `<a href="${esc(String(z).trim())}" target="_blank" rel="noopener noreferrer" title="${esc(String(z).trim())}">${esc(String(z).trim().replace(/^https?:\/\/(www\.)?/, "").split(/[/?#]/)[0])}</a>` : esc(z));
        const ul = (l) => l.length ? `<ul class="male">${l.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
        const OC = { tak: "zgadza się z metodą", czesciowo: "częściowo zgadza się z metodą", nie: "NIE zgadza się z metodą", nie_wiem: "nie wie" };
        const PEW = { wysoka: "wysoka", srednia: "średnia", niska: "niska" };
        const OC_KL = { tak: "dobry", czesciowo: "uwaga", nie: "zly", nie_wiem: "neutr" };
        const NAST_KL = { pozytywne: "dobry", neutralne: "neutr", negatywne: "zly" };
        const chip = (kl, t) => `<span class="pill ${kl}">${esc(t)}</span>`;
        const model = (x) => {
            const zmieni = x.zmieni.slice().sort((p, q) => String(p.kiedy || "9999").localeCompare(String(q.kiedy || "9999")));
            const metoda = x.zgodnosc.ocena || x.zgodnosc.dlaczego ? `<div class="pods-box"><h4>Metoda z książki</h4>${x.zgodnosc.ocena ? chip(OC_KL[x.zgodnosc.ocena] || "neutr", OC[x.zgodnosc.ocena] || "") : ""}${x.zgodnosc.dlaczego ? `<p>${esc(x.zgodnosc.dlaczego)}</p>` : ""}</div>` : "";
            const sent = x.sent ? `<div class="pods-box"><h4>Fundamenty vs sentyment</h4><div class="pods-chipy">${x.sent.nast ? chip(NAST_KL[x.sent.nast] || "neutr", "nastawienie " + (NASTAWIENIE[x.sent.nast] || x.sent.nast)) : ""}${x.sent.relacja ? chip("neutr", RELACJA[x.sent.relacja] || x.sent.relacja) : ""}${x.sent.w_cenie ? chip("neutr", "w cenie: " + (({ tak: "tak", czesciowo: "częściowo", nie: "nie" })[x.sent.w_cenie] || x.sent.w_cenie)) : ""}</div>${x.sent.opis ? `<p>${esc(x.sent.opis)}</p>` : ""}${x.sent.zrodla.length ? `<small class="mut">Źródła: ${x.sent.zrodla.map(lk).join(", ")}</small>` : ""}</div>` : "";
            return `<div class="pods-m">
            <div class="pods-g"><b>${esc(x.model)}</b>${x.sugestia ? ` <span class="pill ${SUGESTIA[x.sugestia][0]}">${esc(SUGESTIA[x.sugestia][2])}</span>` : ""}${x.pewnosc ? ` <small class="mut">pewność ${esc(PEW[x.pewnosc] || x.pewnosc)}</small>` : ""}</div>
            ${x.teza ? `<p class="pods-teza">${esc(x.teza)}</p>` : ""}
            ${x.za.length || x.przeciw.length ? `<div class="pods-zp"><div class="pods-box plus"><h4>Za</h4>${ul(x.za)}</div><div class="pods-box minus"><h4>Przeciw</h4>${ul(x.przeciw)}</div></div>` : ""}
            ${metoda || sent ? `<div class="pods-zp">${metoda}${sent}</div>` : ""}
            ${zmieni.length ? `<div class="pods-box"><h4>Co zmieni ocenę — na co patrzeć</h4><table class="tab-mala pods-tab"><tbody>${zmieni.map((y) => `<tr><td class="pods-kiedy">${esc(y.kiedy || "–")}</td><td>${esc(y.co)}</td></tr>`).join("")}</tbody></table></div>` : ""}
            ${x.rozb.length ? `<div class="pods-box minus"><h4>⚠ Dane AI różnią się od naszych</h4><table class="tab-mala pods-tab"><tbody>${x.rozb.map((y) => `<tr><td>${esc(y.liczba)}</td><td>u nas ${esc(y.moja || "–")}</td><td>AI ${esc(y.twoja || "–")}</td><td>${y.zrodlo ? `<small class="mut">${lk(y.zrodlo)}</small>` : ""}</td></tr>`).join("")}</tbody></table></div>` : ""}
          </div>`;
        };
        return `<div class="pods">
            <div class="pods-nag">${s ? `<span class="pill ${SUGESTIA[s.s][0]} duza"><i aria-hidden="true">${SUGESTIA[s.s][1]}</i>${esc(SUGESTIA[s.s][2])}</span>${s.n > 1 ? ` <small class="mut">${s.zgoda < 1 ? `spór modeli (zgoda ${Math.round(s.zgoda * 100)}%)` : `zgodnie ${s.n} modele`}</small>` : ""}` : ""}
              <small class="mut">Sugestia AI z Twoich liczb i analizy miękkiej — nie porada inwestycyjna. Nie zmienia werdyktu metody, punktów ani kolejności list.</small></div>
            ${lista.length > 1 ? lista.map((x, i) => `<details class="tabela"${i === 0 ? " open" : ""}><summary>${esc(x.model)}${x.sugestia ? " — " + esc(SUGESTIA[x.sugestia][2].toLowerCase()) : ""}</summary>${model(x)}</details>`).join("") : model(lista[0])}
            ${a.uwagi ? `<details class="pods-uwagi"><summary>Uwagi i zastrzeżenia modelu</summary><p class="male">${esc(a.uwagi)}</p></details>` : ""}
          </div>`;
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
            n.flagi.forEach((x) => { x.model = m; });
            const zM = (x) => Object.assign({ model: m }, x);
            n.teza = n.teza ? [zM(n.teza)] : []; n.produkt = n.produkt ? [zM(n.produkt)] : [];
            n.przewaga = (n.przewaga || []).map(zM); n.zlamanie = (n.zlamanie || []).map(zM);
            return Object.assign(n, { modele: [m], podsumowanie: n.podsumowanie ? [Object.assign({ model: m, data: lista[0].data || "" }, n.podsumowanie)] : [], fakty: n.fakty ? [{ model: m, f: n.fakty }] : [], sentyment: n.sentyment ? [Object.assign({ model: m, data: lista[0].data || "" }, n.sentyment)] : [] });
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
            teza: lista.filter((o) => o.n.teza).map((o) => Object.assign({ model: o.model }, o.n.teza)),     // USA: każdy model osobno
            przewaga: lista.flatMap((o) => (o.n.przewaga || []).map((x) => Object.assign({ model: o.model }, x))),
            produkt: lista.filter((o) => o.n.produkt).map((o) => Object.assign({ model: o.model }, o.n.produkt)),
            zlamanie: lista.flatMap((o) => (o.n.zlamanie || []).map((x) => Object.assign({ model: o.model }, x))),
            oceny, ryzyka, modele: lista.map((o) => o.model),
            kurs: lista.flatMap((o) => o.n.kurs.map((x) => Object.assign({ model: o.model }, x))),
            sentyment: lista.filter((o) => o.n.sentyment).map((o) => Object.assign({ model: o.model, data: o.data || "" }, o.n.sentyment)),     // każdy model osobno — to wyjaśnienie, nie głosowanie
            model: pierwszy((n) => n.model).model, czynniki: unikalne(ns.flatMap((n) => n.czynniki)), segmenty: pierwszy((n) => n.segmenty.length).segmenty,
            swot: { mocne: sw("mocne"), slabe: sw("slabe"), szanse: sw("szanse"), zagrozenia: sw("zagrozenia") },
            kpi: unikalne(ns.flatMap((n) => n.kpi)), obietnice: ns.flatMap((n) => n.obietnice).filter((p, i, a) => a.findIndex((x) => klucz(x.obietnica) === klucz(p.obietnica)) === i),
            wzrost: { ocena: wz.ocena, przychody: mediana(ns.map((n) => n.wzrost.przychody)), uzasadnienie: lista.map((o) => o.n.wzrost.uzasadnienie ? `${o.model}: ${o.n.wzrost.uzasadnienie}` : "").filter(Boolean).join(" | ") },
            prognoza: { zysk: mediana(ns.map((n) => n.prognoza.zysk)), eps: mediana(ns.map((n) => n.prognoza.eps)), zEps: ns.some((n) => n.prognoza.zEps), przychody: mediana(ns.map((n) => n.prognoza.przychody)), wzrost: mediana(ns.map((n) => n.prognoza.wzrost)),
                rok: pierwszy((n) => n.prognoza.rok).prognoza.rok,
                zrodlo: lista.map((o) => o.n.prognoza.zrodlo ? `${o.model}: ${o.n.prognoza.zrodlo}` : "").filter(Boolean).join(" | ") + (lista.length > 1 ? " (mediana modeli)" : ""),
                korekta: lista.map((o) => o.n.prognoza.korekta ? `${o.model}: ${o.n.prognoza.korekta}` : "").filter(Boolean).join(" | "),
                szanse: unikalne(ns.flatMap((n) => n.prognoza.szanse)).slice(0, 6), zagrozenia: unikalne(ns.flatMap((n) => n.prognoza.zagrozenia)).slice(0, 6) },
            // dowożenie zapowiedzi: głos jak przy pytaniach, przy remisie gorzej (ostrożniej)
            dowozi: (() => {
                const g = lista.filter((o) => o.n.dowozi).map((o) => Object.assign({ model: o.model }, o.n.dowozi));
                if (!g.length) return null;
                const v = glos(g, (a, b) => (PUNKT[a] || 0) - (PUNKT[b] || 0));
                return { ocena: v.ocena, kwartaly: mediana(g.map((x) => x.kwartaly)), uzasadnienie: g.map((x) => `${x.model}: ${x.uzasadnienie || x.ocena}`).join(" | "), zgoda: v.zgoda };
            })(),
            flagi: lista.flatMap((o) => o.n.flagi.map((x) => Object.assign({ model: o.model }, x))),     // każdy model osobno — wyjaśnienie, nie głosowanie
            alt: ns.flatMap((n) => n.alt).filter((x, i, a) => a.findIndex((y) => klucz(y.obs) === klucz(x.obs)) === i),
            fakty: lista.filter((o) => o.n.fakty).map((o) => ({ model: o.model, f: o.n.fakty })),
            uwagi: lista.filter((o) => o.n.uwagi).map((o) => `${o.model}: ${o.n.uwagi}`).join(" | "),
            podsumowanie: lista.filter((o) => o.n.podsumowanie).map((o) => Object.assign({ model: o.model, data: o.data || "" }, o.n.podsumowanie)),     // każdy model osobno; sugestia zbiorcza: AI.sugestia     // każdy model osobno — fakty do sprawdzenia, nie głosowanie
        };
    }
    /** Prognoza z rekomendacji dla wpisu: z analizy miękkiej (ai / ai_inne) albo z wspólnego promptu prognoz listy (ai_prog [{model, data, kw, ai}]);
        nowsza wygrywa, w ai_prog najnowsza odpowiedź każdego modelu, liczby = mediana modeli. Kształt jak n.prognoza + {data, lista}. */
    function prognozaWpisu(wpis) {
        if (!wpis) return null;
        const a = dane(wpis), gl = a && a.prognoza && (a.prognoza.zysk != null || a.prognoza.wzrost != null || a.prognoza.eps != null) ? Object.assign({ data: wpis.ai_data || "", lista: false }, a.prognoza) : null;
        const naj = {};
        (wpis.ai_prog || []).forEach((e) => {
            const z = znajdzJSON(e.ai, false, "prognoza_zysku");
            if (!z) return;
            const p = prognozaZ(z.dane.prognoza_zysku);
            if ((p.zysk != null || p.wzrost != null || p.eps != null) && (!naj[e.model] || (e.data || "") >= naj[e.model].data)) naj[e.model] = Object.assign({ model: e.model, data: e.data || "" }, p);
        });
        const l = Object.values(naj);
        const lp = l.length ? { zysk: mediana(l.map((x) => x.zysk)), eps: mediana(l.map((x) => x.eps)), zEps: l.some((x) => x.zEps), przychody: mediana(l.map((x) => x.przychody)), wzrost: mediana(l.map((x) => x.wzrost)), wzrost2: mediana(l.map((x) => x.wzrost2)), przychody2: mediana(l.map((x) => x.przychody2)), wzrost5: mediana(l.map((x) => x.wzrost5)), wzrost3: mediana(l.map((x) => x.wzrost3)), zysk3: mediana(l.map((x) => x.zysk3)), zysk5: mediana(l.map((x) => x.zysk5)), przychody5: mediana(l.map((x) => x.przychody5)), zrodloDl: l.map((x) => x.zrodloDl ? `${x.model}: ${x.zrodloDl}` : "").filter(Boolean).join(" | "), rok: (l.find((x) => x.rok) || {}).rok || "",
            zrodlo: l.map((x) => `${x.model}: ${x.zrodlo || "bez źródła"}`).join(" | ") + (l.length > 1 ? " (mediana modeli)" : ""), korekta: l.map((x) => x.korekta ? `${x.model}: ${x.korekta}` : "").filter(Boolean).join(" | "),
            szanse: unikalne(l.flatMap((x) => x.szanse)).slice(0, 6), zagrozenia: unikalne(l.flatMap((x) => x.zagrozenia)).slice(0, 6), data: l.map((x) => x.data).sort().pop(), lista: true } : null;
        if (!gl) return lp;
        if (!lp) return gl;
        return lp.data > gl.data ? lp : gl;
    }
    /** Prognoza z rekomendacji (zebrana przez AI) jako założenia wyceny (s. 244–246): {zysk (jednostki waluty), wzrost (ułamek, obcięty
        do 0–30 % jak domyślny), zrodlo, wzrost_zrodlo}; null, gdy AI nie znalazło prognozy. `wpis` = zapis analizy spółki (fundamenta_analiza_v1). */
    const WZROST_MAX = 0.30;
    function prognozaWyceny(wpis, akcje) {
        const p = prognozaWpisu(wpis);
        if (!p) return null;
        // AI podało tylko EPS (bez liczby akcji) → zysk = EPS × obecna liczba akcji (kapitalizacja ÷ cena)
        if ((p.zysk == null || !(p.zysk > 0)) && p.eps > 0 && akcje > 0) Object.assign(p, { zysk: p.eps * akcje / 1e6, zEps: true });
        const zr = p.zrodlo && !/^\s*(null|brak)/i.test(p.zrodlo) ? p.zrodlo : "";
        const zysk = p.zysk != null && p.zysk > 0 ? p.zysk * 1e6 : null, wzrost = p.wzrost != null ? Math.max(0, Math.min(WZROST_MAX, p.wzrost / 100)) : null;
        if (zysk == null && wzrost == null) return null;
        const opis = `prognoza z rekomendacji zebrana przez AI${p.lista ? " (wspólny prompt krótkiej listy, " + p.data + ")" : ""}${p.rok ? " na " + p.rok : ""}${p.zEps ? ", zysk = prognoza EPS × liczba akcji" : ""}${zr ? " — " + zr : ""}`;
        return { zysk, wzrost, zrodlo: zysk != null ? opis : null, wzrost_zrodlo: wzrost != null ? "długoterminowy wzrost zysku z rekomendacji / zarządu (AI)" + (p.wzrost / 100 > WZROST_MAX ? ", obcięty do 30%" : "") : null };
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
    const KAT_TYP = { binarny: "binarny — zależy od jednego zdarzenia", jednorazowy: "jednorazowy", trwaly: "trwała zmiana biznesu" };
    const SCEN = { byczy: "Byczy", bazowy: "Bazowy", niedzwiedzi: "Niedźwiedzi" };
    const INS = { kupuja: "kupują", sprzedaja: "sprzedają", brak: "brak transakcji" };
    const link = (z, esc) => jestLink(z) ? `<small><a href="${esc(String(z).trim())}" target="_blank" rel="noopener">źródło</a></small>` : z ? `<small class="mut">${esc(z)}</small>` : "";
    // liczby AI obok naszych (użytkownik: „można poprosić AI o SMA10 … czy liczba akcji rośnie”) — różnica > 5 % zaznaczona
    function liczbyHTML(a, ruch, kurs) {
        const pp = (v) => v == null ? "–" : `${v > 0 ? "+" : ""}${(v * 100).toFixed(1).replace(".", ",")}%`;
        const nasze10 = ruch && ruch.sma10, roz = (x, y) => x != null && y ? Math.abs(x / y - 1) > 0.05 : false;
        const w = [["SMA10", a.sma10 != null ? (Math.round(a.sma10 * 100) / 100).toLocaleString("pl-PL") : "–", nasze10 ? (Math.round(nasze10 * 100) / 100).toLocaleString("pl-PL") : "–", roz(a.sma10, nasze10)],
            ["Liczba akcji r/r", pp(a.akcje_rr), ruch ? pp(ruch.akcje_rr) : "–", a.akcje_rr != null && ruch && ruch.akcje_rr != null && Math.abs(a.akcje_rr - ruch.akcje_rr) > 0.02]];
        return `<table class="male kurs-scen"><thead><tr><th></th><th class="n">AI</th><th class="n">nasze</th></tr></thead><tbody>${w.map(([n, x, y, r]) => `<tr${r ? ' class="rozne"' : ""}><td>${n}${r ? " ⚠" : ""}</td><td class="n">${x}</td><td class="n">${y}</td></tr>`).join("")}</tbody></table>
          ${a.uwagi ? `<small class="mut">${String(a.uwagi).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]))}</small>` : ""}${kurs ? "" : ""}`;
    }
    function kursKarty(l, esc, zrodla, kurs, dzis, ruch) {
        dzis = dzis || new Date().toISOString().slice(0, 10);
        const f = (v) => v == null ? "–" : (Math.round(v * 100) / 100).toLocaleString("pl-PL");
        const pr = (v) => kurs && v ? `${v >= kurs ? "+" : ""}${Math.round((v / kurs - 1) * 100)}%` : "";
        return l.map((x) => {
            const powody = x.powody && x.powody.length ? x.powody : (x.katalizatory || []).map((k) => ({ powod: k.zdarzenie, data: k.data, wplyw: "", widac: "" }));
            const c = x.cel, nast = (x.terminy || []).find((t) => t.data && t.data >= dzis);
            return `<div class="ai-karta kurs-ai${x.uzasadnione === "nie" ? " zly" : x.uzasadnione === "tak" ? " dobry" : " uwaga"}"><div class="ai-tresc">
            <b>${esc(x.model || "AI")}</b> <small class="mut">${x.data ? esc(x.data) + " · " : ""}${x.charakter ? esc(CHARAKTER[x.charakter]) : ""}${x.pewnosc ? " · pewność " + esc({ wysoka: "wysoka", srednia: "średnia", niska: "niska" }[x.pewnosc]) : ""}</small>
            ${x.potencjal || x.miejsce ? `<span class="kurs-pot">${x.potencjal ? `potencjał <b>${x.potencjal}/5</b>` : ""}${x.miejsce ? ` · <b>#${x.miejsce}</b> w rankingu modelu` : ""}</span>` : ""}
            ${x.kat ? `<div class="kurs-kat${x.kat.potwierdzony ? "" : " niepotw"}"><h4>Katalizator ${x.kat.potwierdzony ? '<span class="pill dobry">✓ potwierdzony źródłem</span>' : '<span class="pill zly">niepotwierdzony — bez linku do źródła albo model nie potwierdził</span>'}${x.kat.typ ? ` <span class="pill ${x.kat.typ === "binarny" ? "uwaga" : ""}">${esc(KAT_TYP[x.kat.typ])}</span>` : ""}</h4>
              <p><b>${esc(x.kat.co)}</b>${x.kat.data ? ` <small class="mut">${esc(x.kat.data)}</small>` : ""}</p>${link(x.kat.zrodlo, esc)}</div>` : ""}
            <div class="kurs-siatka">
              <div class="kurs-box"><h4>Dlaczego rośnie</h4>${powody.length ? `<ol>${powody.map((p) => `<li><b>${esc(p.powod)}</b>${p.data || p.wplyw || WIDAC[p.widac] ? `<br><small class="mut">${[p.data, WPLYW[p.wplyw], WIDAC[p.widac]].filter(Boolean).map(esc).join(" · ")}</small>` : ""}</li>`).join("")}</ol>` : ""}
                ${x.co ? `<p class="male">${esc(x.co)}</p>` : ""}</div>
              <div class="kurs-box"><h4>Gdzie rynek daje cel</h4>${c && c.srednia ? `<p class="kurs-cel"><b>${f(c.srednia)} ${esc(c.waluta)}</b>${pr(c.srednia) ? ` <span class="${c.srednia >= kurs ? "plus" : "minus"}">${pr(c.srednia)} od ceny</span>` : ""}</p>
                <small class="mut">${c.niska ? `zakres ${f(c.niska)} – ${f(c.wysoka)} ${esc(c.waluta)}` : ""}${c.n ? ` · ${c.n} analityków` : ""}${c.data ? ` · ${esc(c.data)}` : ""}${c.zrodlo ? ` · ${esc(c.zrodlo)}` : ""}</small>`
                : '<p class="mut male">AI nie podało ceny docelowej (stara odpowiedź albo brak rekomendacji) — uruchom prompt ponownie.</p>'}
                ${c && c.zaklada ? `<p class="male"><b>Co zakłada obecna cena:</b> ${esc(c.zaklada)}</p>` : ""}
                ${x.co_musi ? `<p class="male"><b>Co musi się stać w wynikach:</b> ${esc(x.co_musi)}</p>` : ""}</div>
              ${x.obs ? `<div class="kurs-box spek"><h4>Obserwować?</h4>
                <p class="kurs-cel"><b>${x.obs.decyzja === "obserwuj" ? "obserwuj" : x.obs.decyzja === "nie" ? "nie" : "nie wiadomo"}</b></p>
                ${x.obs.uzasadnienie ? `<p class="male">${esc(x.obs.uzasadnienie)}</p>` : ""}
                <small class="mut">Kandydat na pozycję na sentymencie, poza metodą z książki. Wielkość i wyjście wybierasz sam.</small></div>` : ""}
              ${x.faza || x.scen.length || x.fund ? `<div class="kurs-box"><h4>Faza i scenariusze</h4>
                ${x.faza || ruch ? `<p class="male">Faza wg AI: <b>${x.faza ? esc(FAZA_TXT[x.faza.faza]) : "–"}</b>${ruch && ruch.faza ? ` · wg twardych danych: <b>${esc(FAZA_TXT[ruch.faza])}</b>${x.faza && x.faza.faza !== ruch.faza ? ' <span class="pill uwaga">różnią się</span>' : ""}` : ""}</p>${x.faza && x.faza.uzasadnienie ? `<p class="male mut">${esc(x.faza.uzasadnienie)}</p>` : ""}` : ""}
                ${x.fund ? `<p class="male"><b>Fundamenty dołączają:</b> ${esc(UZ[x.fund.ocena] || "?")}${x.fund.kiedy ? ` · w wynikach: ${esc(x.fund.kiedy)}` : ""}${x.fund.uzasadnienie ? `<br><small class="mut">${esc(x.fund.uzasadnienie)}</small>` : ""}</p>` : ""}
                ${x.scen.length ? `<table class="male kurs-scen"><tbody>${x.scen.map((sc) => `<tr><td><b>${SCEN[sc.nazwa]}</b></td><td class="n">${sc.pr != null ? Math.round(sc.pr) + "%" : "–"}</td><td class="n">${sc.cena != null ? f(sc.cena) : "–"}${pr(sc.cena) ? ` <small class="${sc.cena >= kurs ? "plus" : "minus"}">${pr(sc.cena)}</small>` : ""}</td></tr>${sc.warunek ? `<tr><td colspan="3"><small class="mut">${esc(sc.warunek)}</small></td></tr>` : ""}`).join("")}</tbody></table>` : ""}</div>` : ""}
              ${x.ryzKonca.length || x.insiderzy || x.liczby ? `<div class="kurs-box"><h4>Ryzyka końca ruchu</h4>
                ${x.ryzKonca.length ? `<ul class="male">${x.ryzKonca.map((r) => `<li>${r.ryzyko ? `<b>${esc(r.ryzyko)}:</b> ` : ""}${esc(r.opis)}${r.data ? ` <small class="mut">${esc(r.data)}</small>` : ""}${jestLink(r.zrodlo) ? "" : ' <small class="minus">(bez źródła)</small>'}</li>`).join("")}</ul>` : ""}
                ${x.insiderzy ? `<p class="male"><b>Insiderzy (3 m):</b> ${esc(INS[x.insiderzy.bilans] || "?")}${x.insiderzy.opis ? " — " + esc(x.insiderzy.opis) : ""}${jestLink(x.insiderzy.zrodlo) ? "" : ' <small class="minus">(bez źródła)</small>'}</p>` : ""}
                ${x.liczby ? liczbyHTML(x.liczby, ruch, kurs) : ""}</div>` : ""}
              <div class="kurs-box"><h4>Kiedy sprawdzić</h4>${x.terminy && x.terminy.length ? `<ul class="kurs-terminy">${x.terminy.map((t) => `<li class="${t === nast ? "nastepny" : t.data && t.data < dzis ? "minelo" : ""}"><b>${esc(t.data || "data nieznana")}</b>${t.szacunek ? ' <small class="mut">(szacunek)</small>' : ""}${t === nast ? ' <span class="pill uwaga">najbliższy</span>' : ""}${t.binarne ? ' <span class="pill zly" title="kurs może skoczyć albo spaść skokowo">binarne</span>' : ""}<br>${esc(t.zdarzenie)}${t.patrz ? `<br><small>patrz na: ${esc(t.patrz)}</small>` : ""}</li>`).join("")}</ul>`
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
        const pot = l.map((x) => x.potencjal).filter((v) => v != null), kat = (l.find((x) => x.kat) || {}).kat || null;
        const obs = l.map((x) => x.obs && x.obs.decyzja).filter(Boolean);
        return { termin: t, cel: c, potencjal: pot.length ? pot.slice().sort((a, b) => a - b)[Math.floor((pot.length - 1) / 2)] : null, kat,
            obserwuj: obs.length ? obs.filter((d) => d === "obserwuj").length : null, modeli: obs.length, faza: (l.find((x) => x.faza) || {}).faza || null };
    }

    /* Porównanie potwierdzonych — PROSTA rekomendacja (użytkownik, grudzień 2026: „miało sugerować co inwestować, a nie zwiększać opis … proste na
       podstawie korelacji i danych jakie mamy … to tylko rekomendacja, a nie przymus”). Wcześniej prompt zbierał fakty spoza sprawozdań — to robi
       teraz analiza miękka na karcie. Tu: nasze liczby + korelacja kursów → w co inwestować, w jakiej kolejności. Nie zmienia werdyktu, punktów ani
       kolejności listy; nie proponuje liczby spółek, wielkości pozycji ani wyjść (to decyzje użytkownika). */
    const REKOMENDACJA = { inwestuj: ["dobry", "inwestuj"], obserwuj: ["uwaga", "obserwuj"], pomin: ["brak", "pomiń na razie"] };
    /** Korelacja tygodniowych stóp zwrotu (ostatnie `tygodni` tygodni, wspólne daty). `ceny` = {T: {d: [daty], c: [zamknięcia]}}.
        Zwraca {pary: [[A, B, r]] malejąco, srednia: {T: średnia r z pozostałymi}, tygodni}. Para liczy się przy ≥ 26 wspólnych tygodniach. */
    function korelacje(ceny, tygodni = 104) {
        const zwroty = {};
        Object.entries(ceny || {}).forEach(([t, k]) => {
            if (!k || !k.d || !k.c || k.c.length < 3) return;
            const n = k.c.length, od = Math.max(1, n - tygodni), m = new Map();
            for (let i = od; i < n; i++) if (k.c[i] > 0 && k.c[i - 1] > 0) m.set(k.d[i], k.c[i] / k.c[i - 1] - 1);
            zwroty[t] = m;
        });
        const T = Object.keys(zwroty), pary = [], suma = {}, ile = {};
        for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) {
            const a = zwroty[T[i]], b = zwroty[T[j]], x = [], y = [];
            a.forEach((v, d) => { if (b.has(d)) { x.push(v); y.push(b.get(d)); } });
            if (x.length < 26) continue;
            const mx = x.reduce((s, v) => s + v, 0) / x.length, my = y.reduce((s, v) => s + v, 0) / y.length;
            let sxy = 0, sxx = 0, syy = 0;
            x.forEach((v, k) => { sxy += (v - mx) * (y[k] - my); sxx += (v - mx) ** 2; syy += (y[k] - my) ** 2; });
            if (!sxx || !syy) continue;
            const r = sxy / Math.sqrt(sxx * syy);
            pary.push([T[i], T[j], r]);
            [T[i], T[j]].forEach((t) => { suma[t] = (suma[t] || 0) + r; ile[t] = (ile[t] || 0) + 1; });
        }
        pary.sort((p, q) => q[2] - p[2]);
        const srednia = {};
        Object.keys(suma).forEach((t) => { srednia[t] = suma[t] / ile[t]; });
        return { pary, srednia, tygodni };
    }
    function promptPotwierdzone(spolki, rynek, dzis, kor) {
        const gpw = rynek === "GPW", r2 = (v) => Math.round(v * 100) / 100;
        const wiersze = (spolki || []).map((s, i) => {
            const f = (v, d) => (v == null || Number.isNaN(v) ? "brak" : d);
            const ryz = s.ryz && (s.ryz.trwale.length || s.ryz.przejsciowe.length)
                ? `; ryzyka z mojej analizy: ${[...s.ryz.trwale.map((x) => x + " (trwałe)"), ...s.ryz.przejsciowe.map((x) => x + " (przejściowe)")].join(", ")}` : "";
            return `${i + 1}. ${s.t} — ${s.n} (${s.s || "sektor ?"}${s.ind ? ", " + s.ind : ""}): werdykt metody ${s.wd}; warunki metody ${s.pk}/${s.pkMax}; ` +
                `moja ocena miękka ${s.ms}/${s.msMax}; ${s.et || "wycena: brak"}${s.cz ? `, C/Z ${Math.round(s.cz * 10) / 10}` : ""}${s.st != null ? `, wzrost ÷ C/Z ${r2(s.st)}` : ""}; ` +
                `przychody/akcję 5 lat ${f(s.rev, Math.round(s.rev * 1000) / 10 + " %/rok")}, EBIT/akcję 5 lat ${f(s.ebit, Math.round(s.ebit * 1000) / 10 + " %/rok")}; ` +
                `kurs 6 m ${f(s.r6, Math.round(s.r6 * 100) + " %")}, 12 m ${f(s.r1, Math.round(s.r1 * 100) + " %")}${s.sp ? `; sygnały sprzedaży z metody: ${s.sp}` : ""}${ryz}` +
                (kor && kor.srednia[s.t] != null ? `; średnia korelacja z resztą listy ${r2(kor.srednia[s.t])}` : "");
        }).join("\n");
        const pary = kor && kor.pary.length ? kor.pary.filter((x) => x[2] >= 0.5).slice(0, 15) : [];
        const korTxt = !kor || !kor.pary.length ? "brak danych o korelacji" : (pary.length
            ? `pary najsilniej skorelowane (r ≥ 0,5): ${pary.map(([a, b, r]) => `${a}–${b} ${r2(r)}`).join(", ")}`
            : "żadna para nie ma korelacji ≥ 0,5") + `; najniższa: ${(([a, b, r]) => `${a}–${b} ${r2(r)}`)(kor.pary[kor.pary.length - 1])}`;
        return `Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Poniżej spółki, które przeszły moją metodę (5 lat sprawozdań, wycena, kurs) i moją analizę jakościową. Na podstawie TYLKO tych danych i korelacji kursów doradź krótko, w które z nich warto inwestować i w jakiej kolejności. Nie szukaj nowych informacji i nie opisuj spółek — liczby już mam.

Jak oceniać:
- lepsze: więcej spełnionych warunków metody, wyższa moja ocena miękka, tańsza wycena (wyższe „wzrost ÷ C/Z”), szybszy i równy wzrost przychodów i EBIT, brak sygnałów sprzedaży i ryzyk trwałych;
- korelacja: spółki mocno skorelowane (r ≥ 0,7) zachowują się podobnie — z takiej pary zwykle wystarczy lepsza; niska korelacja = lepsza dywersyfikacja; uwzględnij też ten sam sektor;
- dla każdej spółki: "inwestuj", "obserwuj" (dobra, ale coś czeka — np. droga wycena albo ryzyko) albo "pomin" — i jedno krótkie zdanie dlaczego.
To tylko rekomendacja — decyzję podejmuję sam. NIE proponuj liczby spółek, wielkości pozycji, cen wejścia ani wyjścia.

MOJE DANE:
${wiersze}

KORELACJA tygodniowych zmian kursu (${kor ? Math.round(kor.tygodni / 52) + " lata" : "–"}): ${korTxt}.

CO MASZ MI ODDAĆ: ${ZASADY_JSON} Dokładnie ten format (wszystkie spółki z listy, ta sama pisownia tickerów):
{
  "typ": "rekomendacja_potwierdzonych",
  "model": "nazwa i wersja modelu AI",
  "data": "${dzis}",
  "rekomendacja": [
    {"ticker": "…", "miejsce": 1, "decyzja": "inwestuj | obserwuj | pomin", "dlaczego": "jedno krótkie zdanie"}
  ],
  "dywersyfikacja": "1–2 zdania: które spółki dublują się (korelacja, sektor) i co z tego wynika"
}

${koniecJSON()}`;
    }

    /** Wspólny prompt prognoz dla kandydatów krótkiej listy (użytkownik, grudzień 2026: Finviz blokuje, analitykom nie ufać bez korekty).
        Pyta TYLKO o prognozę z rekomendacji skorygowaną o zarząd (s. 244–246) — bez cen docelowych i zaleceń. `spolki` = [{t, n, s, ind, mc, zysk, zysk_zr, wz, wz_zr}]
        (kwoty w jednostkach waluty), `rynek` = "USA" | "GPW". Odpowiedź → rozdzielPrognozy → ai_prog spółek. */
    function promptPrognozy(spolki, rynek, dzis) {
        const gpw = rynek === "GPW", wal = gpw ? "mln zł" : "mln USD", mln = (v) => v == null ? "brak" : Math.round(v / 1e6).toLocaleString("pl-PL") + " " + wal;
        const lista = (spolki || []).map((x, i) => `${i + 1}. ${x.t} — ${x.n}${x.s ? ` (${x.s}${x.ind ? ", " + x.ind : ""})` : ""}: kapitalizacja ${mln(x.mc)}; moje obecne założenie: zysk netto ${mln(x.zysk)}${x.zysk_zr ? ` (${x.zysk_zr})` : ""}, wzrost ${x.wz == null ? "brak" : Math.round(x.wz * 1000) / 10 + "% rocznie"}${x.wz_zr ? ` (${x.wz_zr})` : ""}`).join("\n");
        return `Jesteś doświadczonym analitykiem giełdowym. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Wyceniam spółki metodą z książki: C/Z = kapitalizacja ÷ PROGNOZOWANY zysk netto, porównany z długoterminowym tempem wzrostu zysku. Potrzebuję od Ciebie tylko prognoz — dla każdej spółki z listy:

Horyzont: inwestuję długoterminowo, jak Buffett i Peter Lynch — cierpliwość i czas na rynku biją momentum i sentyment. Pierwszego roku zysków NIE zakładam jako podstawy: inwestycja zaczyna się zwracać dopiero w 3. roku, a największy zysk przychodzi po 5 latach. Dlatego SZUKAJ PRZEDE WSZYSTKIM ESTYMACJI DŁUGOTERMINOWYCH, nie rocznych: średniorocznego wzrostu zysku netto / EPS na 3 i na 5 lat (konsensus „long-term growth”, „EPS growth next 5Y”, prognozy na lata +2, +3 i dalsze, cele zarządu na 3–5 lat, raporty branżowe o rozmiarze rynku), prognozowanego zysku netto za 3 i 5 lat oraz średniorocznego wzrostu przychodów na 5 lat. Prognoza na najbliższy rok jest tylko pomocnicza (baza do C/Z) — nie opieraj na niej oceny. Jeśli dostępne są tylko prognozy roczne, rozciągnij je na kolejne lata (+2, +3) i napisz, że to ekstrapolacja z konsensusu. Rozróżniaj, co jest estymacją analityków (z datą i źródłem), a co Twoją oceną — przy długim horyzoncie liczy się wiarygodność (pewność wysoka / średnia / niska).

Dla każdej spółki:
- pomocniczo: prognoza przychodów i zysku netto (przypisanego akcjonariuszom jednostki dominującej) na najbliższy rok obrotowy z najnowszych rekomendacji domów maklerskich lub konsensusu (${gpw ? "rekomendacje w biznesradar.pl, stockwatch.pl, strefainwestorow.pl, raporty domów maklerskich" : "konsensus i raporty analityków"}), podaj źródło i datę;
- skoryguj ją o wypowiedzi zarządu (${gpw ? "prezentacje wynikowe, czaty inwestorskie, wywiady, raporty bieżące ESPI" : "guidance z earnings call i raportów 8-K / 10-Q"}): nie przepisuj konsensusu bezkrytycznie — analitycy bywają zbyt optymistyczni; porównaj z guidance zarządu, z tempem z ostatnich kwartałów i z trafnością wcześniejszych prognoz; korektę wyjaśnij w "korekta_zarzadu";
- NAJWAŻNIEJSZE: długoterminowe estymacje — średnioroczny wzrost zysku netto / EPS na 5 i na 3 lata, prognozowany zysk netto za 3 i 5 lat, średnioroczny wzrost przychodów na 5 lat — z uzasadnieniem, źródłem, datą i pewnością;
${gpw ? "" : `- do skanera USA (pola "wzrost_eps_2_lata_proc_rocznie", "wzrost_przychodow_2_lata_proc_rocznie", "wzrost_zysku_5_lat_proc_rocznie"): konsensus analityków — średnioroczny wzrost EPS w następnych 2 latach, wzrost przychodów w następnych 2 latach i długoterminowy wzrost EPS na 5 lat, w %, z datą; brak danych = null;\n`}- szanse i zagrożenia opisane w rekomendacjach.

ZASADY:
- NIE podawaj cen docelowych ani zaleceń „kupuj / trzymaj / sprzedaj” — w tej metodzie się ich nie bierze pod uwagę.
- Kwoty w ${wal}. Moje obecne założenia poniżej mogą być nieaktualne (zysk z ostatnich 4 kwartałów, wzrost z historii) — sprawdź je, nie kopiuj.
- Jeśli źródła podają tylko zysk skorygowany (non-GAAP), podaj go i napisz to w "zrodlo". Jeśli konsensus podaje tylko EPS, wpisz go w "eps_nastepny_rok" i liczbę akcji w "akcje_mln", a zysk = EPS × liczba akcji.
- Jeśli dla spółki nie ma żadnej rekomendacji ani prognozy zarządu, wpisz null i "brak prognozy" w źródle — nie licz prognozy sam z historii. Nie zmyślaj liczb.
- Każda spółka z listy musi mieć wpis, "ticker" dokładnie jak na liście.

Spółki:
${lista}

${ZASADY_JSON} Format:
{
  "typ": "prognozy_listy",
  "model": "nazwa i wersja modelu AI, który odpowiada",
  "data": "${dzis}",
  "spolki": [
    {"ticker": "TICKER", "prognoza_zysku": {"rok": "RRRR", "przychody_nastepny_rok_mln": 0, "zysk_netto_nastepny_rok_mln": 0, "eps_nastepny_rok": 0, "akcje_mln": 0, "wzrost_eps_2_lata_proc_rocznie": 0, "wzrost_przychodow_2_lata_proc_rocznie": 0, "wzrost_zysku_5_lat_proc_rocznie": 0, "wzrost_zysku_3_lata_proc_rocznie": 0, "zysk_netto_za_3_lata_mln": 0, "zysk_netto_za_5_lat_mln": 0, "wzrost_przychodow_5_lat_proc_rocznie": 0, "wzrost_zysku_proc_rocznie": 0, "pewnosc_dlugoterminowa": "wysoka | średnia | niska", "zrodlo_dlugoterminowe": "konsensus / zarząd / raport branżowy — z datą (albo: brak estymacji długoterminowych)", "zrodlo": "dom maklerski / konsensus / zarząd — z datą (albo: brak prognozy)", "korekta_zarzadu": "co mówi zarząd i jak to zmienia prognozę", "szanse": ["…"], "zagrozenia": ["…"]}}
  ]
}

${koniecJSON()}`;
    }
    /** Zbiorczy prompt dla spółek z krótkiej listy (użytkownik, grudzień 2026: „prompt zbiorczy dla akcji z krótkiej listy do pobrania analizy miękkiej
        i brakujących danych”): dla każdej spółki pełna analiza miękka z książki (te same pytania, ryzyka i prognoza co na karcie) oraz — gdy w naszych
        danych są puste komórki — brakujące liczby z raportów rocznych. `spolki` = [{t, n, s, ind, mc, opis, braki}] (`opis` = nasze twarde dane w jednej
        linii, `braki` = tekst z naszymi liczbami do uzupełnienia albo ""), `definicje` = RAPORT.definicje (tekst), `rynek` = "USA" | "GPW". */
    /** Prompt dla rynku `rynek` — pytania analizy miękkiej tego rynku, potem przywraca poprzedni zestaw. */
    function promptKrotka(spolki, rynek, dzis, definicje) {
        const pop = RYNEK_PYT; ustawRynek(rynek);
        try { return promptKrotka_(spolki, rynek, dzis, definicje); } finally { ustawRynek(pop); }
    }
    function promptKrotka_(spolki, rynek, dzis, definicje) {
        const gpw = rynek === "GPW", wal = gpw ? "PLN" : "USD", cz = czescMiekka(null, false, []);
        const mln = (v) => v == null ? "brak" : Math.round(v / 1e6).toLocaleString("pl-PL") + " mln " + wal;
        const lista = (spolki || []).map((x, i) => `${i + 1}. ${x.t} — ${x.n}${x.s ? ` (${x.s}${x.ind ? ", " + x.ind : ""})` : ""}; kapitalizacja ${mln(x.mc)}${x.opis ? `\n   Moje twarde dane: ${x.opis}` : ""}${(x.flagi || []).length ? `\n   CZERWONE FLAGI (wyjaśnij w "wyjasnienia_flag"):${x.flagi.map((f) => `\n     - ${f}`).join("")}` : ""}${x.braki ? `\n   BRAKUJE LICZB (wypełnij "dane_finansowe"):\n${x.braki}` : "\n   Moje liczby są kompletne — \"dane_finansowe\" wpisz null."}`).join("\n");
        const maBraki = (spolki || []).some((x) => x.braki), maFlagi = (spolki || []).some((x) => (x.flagi || []).length);
        return `Jesteś doświadczonym analitykiem giełdowym. Dziś jest ${dzis}. Rynek: ${gpw ? "GPW (Warszawa)" : "USA"}.

Oceniam spółki metodą z książki „Inwestowanie aktywne w praktyce”: twarde liczby z raportów policzyłem sam, a od Ciebie potrzebuję tego, czego w raportach nie ma — analizy miękkiej (pytania o biznes, ryzyka, prognoza zysku, zarząd) oraz ${maBraki ? "brakujących liczb z raportów rocznych dla spółek oznaczonych niżej" : "(tym razem moje liczby są kompletne, więc bez uzupełniania danych)"}. Jestem inwestorem długoterminowym (Buffett, Lynch): liczy się 3–5 lat, nie najbliższy kwartał ani sentyment. To lista kandydatów po moim filtrze — oceniaj każdą spółkę osobno i niezależnie, bez porównywania ich ze sobą.

Spółki (${(spolki || []).length}):
${lista}

# CZĘŚĆ A — analiza miękka każdej spółki (osobno)
Zasady są takie same dla każdej spółki z listy; odpowiedź dla każdej ma mieć wszystkie pola z szablonu.

${cz.zasady}${maFlagi ? `

Czerwone flagi przy spółkach z listy (linie „CZERWONE FLAGI”): ${FLAGI_JAKOSCI_ZASADY} Dla takiej spółki w "wyjasnienia_flag" jedna pozycja na każdą jej flagę — pole "flaga" przepisz dokładnie, razem z nawiasem kwadratowym.` : ""}
${maBraki ? `
# CZĘŚĆ B — brakujące liczby (tylko spółki oznaczone „BRAKUJE LICZB”)
Uzupełnij TYLKO braki, przepisując je z raportów rocznych ${gpw ? "(raporty roczne, prospekt emisyjny; ewentualnie biznesradar.pl jako zestawienie)" : "(10-K / 20-F / 40-F z SEC EDGAR; dla lat przed debiutem — prospekt S-1 / F-1)"}.
${definicje || ""}

Zasady uzupełniania:
- przepisuj liczby z raportów, NIE szacuj i nie wyliczaj z marż ani z innych lat; czego nie ma w dokumencie, wpisz null;
- kwoty w MILIONACH ${wal}${gpw ? " (raporty GPW są zwykle w tysiącach zł — podziel przez 1000)" : ""};
- dla lat, które już mam, podaj też swoje wartości wszystkich pól; gdy Twoja liczba różni się od mojej o więcej niż 5 %, masz inną definicję lub jednostkę — znajdź w raporcie linię, która daje moją liczbę, i tej użyj dla brakujących lat (różnicę opisz w "uwagi");
- przy każdym roku "zrodlo" (dokument, strona lub link).
` : ""}
# Format odpowiedzi
${ZASADY_JSON} Jeden obiekt dla całej listy; każda spółka z listy ma wpis, "ticker" dokładnie jak na liście:
{
  "typ": "analiza_krotkiej_listy",
  "model": "nazwa i wersja modelu AI, który odpowiada",
  "data": "${dzis}",
  "spolki": [
    {
      "ticker": "TICKER",
${cz.pola.replace(/^/gm, "    ")},
      "dane_finansowe": null
    }
  ]
}
Pole "dane_finansowe": null, gdy moje liczby są kompletne; dla spółki z brakami obiekt {"waluta": "${wal}", "lata": [{"koniec": "RRRR-MM-DD", "przychody": 0, "ebit": 0, "zysk_netto": 0, "skup_akcji": 0, "dywidendy": 0, "akcje_mln": 0, "zrodlo": "", "uwagi": ""}]}.

${koniecJSON("dane_finansowe")}`;
    }
    /** Rozdziela odpowiedź na promptKrotka: {model, data, spolki [{t, miekka, dane}], brak, obce} albo null.
        `miekka` = JSON {model, data, …pola analizy} do AI.dodajOdpowiedz (tylko gdy jest "oceny"), `dane` = JSON {model, dane_finansowe}
        do fundamenta_uzupelnienia_v1 (tylko gdy są lata z liczbami). */
    function rozdzielKrotka(tekst, tickery) {
        const z = znajdzJSON(tekst, false, "spolki");
        if (!z || !Array.isArray(z.dane.spolki)) return null;
        const d = z.dane, norm = (t) => String(t || "").trim().toUpperCase().replace(/\.(US|WA|PL)$/, "");
        const lista = (tickery || []).map(norm), wynik = [], obce = [];
        d.spolki.forEach((x) => {
            if (!x || typeof x !== "object") return;
            const t = norm(x.ticker);
            if (!lista.includes(t)) { if (t) obce.push(t); return; }
            const { ticker, dane_finansowe: df, ...reszta } = x; void ticker;
            const miekka = reszta.oceny && typeof reszta.oceny === "object" ? JSON.stringify(Object.assign({ model: d.model || "", data: d.data || "" }, reszta)) : null;
            const dane = df && Array.isArray(df.lata) && df.lata.length ? JSON.stringify({ model: d.model || "", dane_finansowe: df }) : null;
            if (miekka || dane) wynik.push({ t, miekka, dane });
        });
        return { model: String(d.model || "").trim(), data: String(d.data || ""), spolki: wynik, brak: lista.filter((t) => !wynik.some((w) => w.t === t)), obce };
    }
    /** Rozdziela odpowiedź na promptPrognozy: {model, spolki [{t, tekst}] (tekst = JSON {model, data, prognoza_zysku} do ai_prog), brak, obce} albo null. */
    function rozdzielPrognozy(tekst, tickery) {
        const z = znajdzJSON(tekst, false, "spolki");
        if (!z || !Array.isArray(z.dane.spolki)) return null;
        const d = z.dane, norm = (t) => String(t || "").trim().toUpperCase().replace(/\.(US|WA|PL)$/, "");
        const lista = (tickery || []).map(norm), wynik = [], obce = [];
        d.spolki.forEach((x) => {
            if (!x || typeof x !== "object" || !x.prognoza_zysku) return;
            const t = norm(x.ticker);
            if (!lista.includes(t)) { if (t) obce.push(t); return; }
            wynik.push({ t, tekst: JSON.stringify({ model: d.model || "", data: d.data || "", prognoza_zysku: x.prognoza_zysku }) });
        });
        return { model: String(d.model || "").trim(), spolki: wynik, brak: lista.filter((t) => !wynik.some((w) => w.t === t)), obce };
    }
    /** Zapisuje prognozę z promptu listy w wpisie (ai_prog; ten sam model — nowa zastępuje starą). Nie rusza analizy miękkiej ani decyzji. */
    function dodajPrognoze(wpis, tekst, model, kw, data) {
        const w = Object.assign({ t: {}, d: {}, r: {}, rd: {} }, wpis || {});
        const mk = String(model || "").trim() || "Model";
        w.ai_prog = (w.ai_prog || []).filter((e) => e.model !== mk).concat([{ model: mk, data, kw: kw || "", ai: tekst }]);
        return w;
    }
    /** Odczyt odpowiedzi → {model, data, kolejnosc [{ticker, miejsce, decyzja, dlaczego}], dywersyfikacja} albo null.
        Czyta też stare odpowiedzi (pole "sugestia_kolejnosci"). */
    function porownanie(tekst) {
        const z = znajdzJSON(tekst, false, "rekomendacja") || znajdzJSON(tekst, false, "sugestia_kolejnosci");
        const d = z && z.dane, l = d && (Array.isArray(d.rekomendacja) ? d.rekomendacja : d.sugestia_kolejnosci);
        if (!Array.isArray(l)) return null;
        const T = (x) => String(x || "").trim().toUpperCase(), txt = (x) => x == null ? "" : String(x);
        const kolejnosc = l.filter((x) => x && x.ticker).map((x, i) => {
            const dec = bezOgonkow(x.decyzja).replace(/\s.*$/, "");
            return { ticker: T(x.ticker), miejsce: Number(x.miejsce) || i + 1, decyzja: REKOMENDACJA[dec] ? dec : "", dlaczego: txt(x.dlaczego) };
        }).sort((a, b) => a.miejsce - b.miejsce);
        return { model: txt(d.model).trim(), data: txt(d.data), kolejnosc, dywersyfikacja: txt(d.dywersyfikacja || d.uwagi) };
    }
    /** Dowolna wartość z JSON-a AI → HTML (obiekt = lista „klucz: wartość”, tablica = punkty, linki klikalne, puste pomijane). */
    function wartoscHTML(v, esc) {
        if (v == null || v === "") return "";
        if (Array.isArray(v)) {
            const el = v.map((x) => wartoscHTML(x, esc)).filter(Boolean);
            return el.length ? `<ul class="porow-l">${el.map((x) => `<li>${x}</li>`).join("")}</ul>` : "";
        }
        if (typeof v === "object") {
            const el = Object.entries(v).map(([k, x]) => [k, wartoscHTML(x, esc)]).filter(([, x]) => x);
            return el.length ? el.map(([k, x]) => `<span class="mut">${esc(k.replace(/_/g, " "))}:</span> ${x}`).join("<br>") : "";
        }
        const s = String(v).trim();
        if (jestLink(s)) return `<a href="${esc(s)}" target="_blank" rel="noopener noreferrer">${esc(s.replace(/^https?:\/\/(www\.)?/, "").slice(0, 60))}</a>`;
        return esc(s);
    }
    /** Widok: prosta tabela — miejsce, spółka (obok nasza pozycja), rekomendacja, dlaczego; pod spodem zdanie o dywersyfikacji. */
    function porownanieHTML(p, esc, nasze) {
        if (!p) return "";
        nasze = nasze || {};
        const wiersze = p.kolejnosc.map((x) => `<tr>
            <td class="n" data-l="#"><b>${esc(x.miejsce)}</b></td>
            <td class="c-firma" data-l="Spółka"><b>${esc(x.ticker)}</b>${nasze[x.ticker] ? ` <small class="mut">u nas ${esc(nasze[x.ticker])}</small>` : ' <small class="mut">nie ma na liście</small>'}</td>
            <td data-l="Rekomendacja">${x.decyzja ? `<span class="pill ${REKOMENDACJA[x.decyzja][0]}">${REKOMENDACJA[x.decyzja][1]}</span>` : "–"}</td>
            <td class="c-szer" data-l="Dlaczego">${esc(x.dlaczego || "")}</td></tr>`).join("");
        return `<p class="mut male">Rekomendacja ${esc(p.model || "AI")}${p.data ? " · " + esc(p.data) : ""} — tylko podpowiedź z naszych liczb i korelacji, nie przymus. Nie zmienia werdyktu, punktów ani kolejności listy.</p>
          <div class="tabela-wrap"><table class="mob-karty"><thead><tr><th class="n">#</th><th>Spółka</th><th>Rekomendacja</th><th>Dlaczego</th></tr></thead><tbody>${wiersze}</tbody></table></div>
          ${p.dywersyfikacja ? `<p class="male"><b>Dywersyfikacja:</b> ${esc(p.dywersyfikacja)}</p>` : ""}`;
    }

    /** Rekomendacja bez AI z naszych liczb (audyt, grudzień 2026; użytkownik: „daj mi alternatywę w postaci AI … fajnie to porównać”).
        `spolki` w kolejności listy potwierdzonych (punkty metody + Twoja ocena miękka): {t, etK (klucz wyceny), sp (sygnały sprzedaży), ryz {trwale, przejsciowe}}.
        Reguły (nasze, tylko podpowiedź): sygnał sprzedaży, ryzyko trwałe albo wycena „drogo” → pomiń na razie; wycena co najmniej „odpowiednio”
        i bez ryzyka przejściowego → inwestuj, chyba że kurs chodzi jak wyżej postawiona spółka „inwestuj” (korelacja ≥ 0,7) → obserwuj; reszta → obserwuj. */
    const WYCENA_DOBRA = ["bardzo_tanio", "atrakcyjnie", "odpowiednio", "raczej_drogo"];   // user, Dec 2026: progi za ostre, „nie mam w co zainwestować” → „raczej drogo” też przechodzi (książka: za jakość trzeba płacić)
    const KOR_PROG = 0.7;
    function rekomendacjaProsta(spolki, kor) {
        const r = {};
        ((kor && kor.pary) || []).forEach(([a, b, v]) => { r[a + "|" + b] = v; r[b + "|" + a] = v; });
        const wybrane = [], NAZWY = { bardzo_tanio: "bardzo tanio", atrakcyjnie: "atrakcyjna wycena", odpowiednio: "wycena odpowiednia", raczej_drogo: "raczej drogo", drogo: "drogo" };
        const kolejnosc = (spolki || []).map((x, i) => {
            const ryz = x.ryz || { trwale: [], przejsciowe: [] }, wyc = NAZWY[x.etK] || "brak wyceny";
            let decyzja, dlaczego;
            if (x.sp) [decyzja, dlaczego] = ["pomin", `sygnał sprzedaży (krok 8: ${x.sp})`];
            else if (ryz.trwale.length) [decyzja, dlaczego] = ["pomin", `ryzyko trwałe: ${ryz.trwale.join(", ")} — poczekaj na wyjaśnienie`];
            else if (x.etK === "drogo") [decyzja, dlaczego] = ["pomin", "drogo — wzrost zysku najwyżej połowa C/Z"];
            else if (!WYCENA_DOBRA.includes(x.etK)) [decyzja, dlaczego] = ["obserwuj", `${wyc} — poczekaj na lepszą cenę`];
            else {
                const podobna = wybrane.map((t) => [t, r[x.t + "|" + t]]).filter(([, v]) => v != null && v >= KOR_PROG).sort((a, b) => b[1] - a[1])[0];
                if (podobna) [decyzja, dlaczego] = ["obserwuj", `${wyc}, ale kurs chodzi jak ${podobna[0]} (korelacja ${podobna[1].toFixed(2).replace(".", ",")}) — mniejsza dywersyfikacja`];
                else { [decyzja, dlaczego] = ["inwestuj", `${wyc}, bez sygnałów sprzedaży i ryzyk trwałych${ryz.przejsciowe.length ? ` (ryzyko przejściowe do śledzenia: ${ryz.przejsciowe.join(", ")})` : ""}${i < 3 ? ", wysoko w rankingu" : ""}`]; wybrane.push(x.t); }
            }
            return { ticker: x.t, miejsce: i + 1, decyzja, dlaczego };
        });
        const sr = kor && kor.srednia ? wybrane.map((t) => kor.srednia[t]).filter((v) => v != null) : [];
        const dyw = wybrane.length ? `Do inwestowania: ${wybrane.join(", ")}.${sr.length ? ` Średnia korelacja z pozostałymi potwierdzonymi ${(sr.reduce((a, b) => a + b, 0) / sr.length).toFixed(2).replace(".", ",")}.` : ""}` : "Żadna spółka nie spełnia teraz reguł „inwestuj”.";
        return { model: "Reguły (bez AI)", data: null, kolejnosc, dywersyfikacja: dyw };
    }

    const API = { PYT_KSIAZKA, PYT_RYNEK, koniecJSON, raportTwardy, czescPodsumowania, sugestia, znacznikSugestii, podsumowanieHTML, SUGESTIA, rekomendacjaProsta, FAKTY, faktySpoza, faktyEtykiety, faktyHTML, ZASADY_JSON, prognozaWyceny, prognozaWpisu, promptPrognozy, rozdzielPrognozy, promptKrotka, rozdzielKrotka, dodajPrognoze, FLAGA_PRZEJECIA, REKOMENDACJA, korelacje, promptPotwierdzone, porownanie, porownanieHTML, wartoscHTML, promptLista, rozdzielListe, opisRuchu, NASTAWIENIE, sentymenty, sentymentHTML, promptKurs, kursy, kursKarty, kursSkrot, rozjazd, ROZJAZD, CHARAKTER, resetuj, czescMiekka, dodajOdpowiedz, usunModel, odpowiedzi, agreguj, dane, rozstrzygniecie, oczysc, ryzykaWpisu, znacznikRyzyk, PYT_AI, PYT_USA, PYT_GPW, ustawRynek, flagiJakosci, flagaPotwierdzona, silaTezy, PYT_WLASNE, PYT_DECYZJE, RYZ_AI, RECZNE, PUNKT, znajdzJSON, normalizuj, punkty, prompt, zastosuj, pewna, pewneRyzyko, ocena, ryzyko, stan, STAN, znacznik };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.AI = API;
})(typeof window !== "undefined" ? window : this);
