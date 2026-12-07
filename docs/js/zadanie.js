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
    // porównanie przebadanych spółek (użytkownik, grudzień 2026: „nie widzę … podsumowania, co jest lepszą inwestycją z przebadanych i czy coś na coś
    // wpływa … wykorzystajmy AI maksymalnie”) — pole na poziomie całej odpowiedzi, obok "tlo"
    const PORO_ZASADY = `Porównanie (pole "porownanie" — na poziomie całej odpowiedzi, obowiązkowe w pliku końcowym; w paczkach dla spółek z paczki). Porównaj WSZYSTKIE spółki zadania ze sobą, a nie każdą osobno:
- kryterium (pole "kryterium"): jednym zdaniem, według czego układasz ranking (np. potwierdzony katalizator + fundamenty dołączają + wycena względem wzrostu + faza ruchu + ryzyko końca ruchu);
- najlepsze (pole "najlepsze"): 3 najlepsze inwestycje TERAZ spośród spółek zadania — przy każdej: dlaczego właśnie ta (konkretne liczby i zdarzenia), nad którą spółką z zadania ma przewagę i jaką, główne ryzyko, co musi się wydarzyć i do kiedy (data), żeby teza się potwierdziła;
- najslabsze (pole "najslabsze"): 2–3 spółki z zadania, które wypadają najgorzej, i dlaczego (np. ruch bez pokrycia w wynikach, późna faza, ryzyko binarne);
- wplywy (pole "wplywy"): co na co wpływa — dla par i grup spółek z zadania (i ważnych spółek spoza niego) opisz mechanizm przenoszenia: kierunek ("razem" = dobre wieści jednej są dobre dla drugiej, "przeciwnie" = zysk jednej to strata drugiej), siła, przykład z ostatnich 12 miesięcy z datą (np. „po wynikach NVDA 2026-08-27 AVGO −4 % tego samego dnia”), które zdarzenie u jednej spółki jest sygnałem dla drugiej i z jakim wyprzedzeniem; minimum 5 wpływów, jeśli w zadaniu jest ≥ 5 spółek;
- rozne_zrodla (pole "rozne_zrodla"): które spółki z zadania zależą od RÓŻNYCH czynników (dają różne źródła wzrostu i ryzyka), a które w praktyce są jedną tezą;
- wspolne_ryzyka (pole "wspolne_ryzyka"): zdarzenia, które uderzyłyby w kilka spółek naraz (np. cięcie capexu hiperskalerów, kontrole eksportu, recesja w budownictwie), z listą spółek i szacunkiem wpływu.`;
    const PORO_POLA = `"porownanie": {"kryterium": "…", "podsumowanie": "3–5 zdań: która spółka z zadania wygląda teraz najlepiej i dlaczego, jak spółki wpływają na siebie", "najlepsze": [{"ticker": "TICKER", "dlaczego": "konkretne liczby i zdarzenia", "przewaga_nad": [{"ticker": "TICKER", "w_czym": "…"}], "glowne_ryzyko": "…", "co_musi_sie_stac": "…", "do_kiedy": "RRRR-MM-DD"}], "najslabsze": [{"ticker": "TICKER", "dlaczego": "…"}], "wplywy": [{"z": "TICKER lub czynnik", "na": ["TICKER"], "kierunek": "razem | przeciwnie", "sila": "duża | średnia | mała", "mechanizm": "jak wynik / decyzja jednej spółki przenosi się na drugą", "sygnal": "które zdarzenie u pierwszej zapowiada ruch drugiej i z jakim wyprzedzeniem", "przyklad": "data i co się stało", "zrodlo": "link"}], "rozne_zrodla": [{"spolki": ["TICKER"], "czynnik": "…"}], "wspolne_ryzyka": [{"ryzyko": "…", "spolki": ["TICKER"], "wplyw": "…"}]}`;
    // konkretne wymagania co do danych (użytkownik, grudzień 2026: „jakoś mało danych … prompty są za ogólne, musisz być bardziej szczegółowy”):
    // pierwsza odpowiedź GPT miała null w celach analityków, liczbie akcji, SMA10, cenach scenariuszy i datach powodów („brak jednolitego źródła”)
    const WYMAGANIA = [
        "Wartość z jednego wiarygodnego źródła z nazwą źródła i datą jest LEPSZA niż null. null / \"brak źródła\" wpisuj tylko wtedy, gdy naprawdę nic nie znalazłeś po sprawdzeniu źródeł wymienionych niżej — i wtedy w polu \"uwagi\" napisz, gdzie szukałeś.",
        "cel_rynku: średnia, najniższa i najwyższa cena docelowa + liczba analityków — z jednego agregatora konsensusu (USA: MarketBeat, TipRanks, stockanalysis.com, Yahoo Finance „Analysis”, Zacks, WSJ; GPW: rekomendacje w Strefie Inwestorów / Bankier / biznesradar, raporty domów maklerskich); podaj nazwę i datę odczytu. Jeśli agregatory się różnią, weź jeden i napisz który.",
        "liczby: akcje_teraz_mln = liczba akcji z okładki ostatniego 10-Q / 10-K („shares outstanding as of …”) albo raportu okresowego (GPW); akcje_rok_temu_mln = ta sama pozycja sprzed roku; kapitalizacja_mln = ostatnia cena zamknięcia × akcje_teraz; sma10 = średnia z 10 ostatnich tygodniowych zamknięć (historia notowań Yahoo Finance / stooq / Nasdaq) — policz ją narzędziem do kodu; porównaj z moimi danymi z \"moje_twarde_dane\" i różnice > 5 % opisz w \"uwagi\".",
        "scenariusze: przy każdym scenariuszu podaj zmianę w % ORAZ cenę = ostatnie zamknięcie × (1 + zmiana) — nie zostawiaj ceny pustej, gdy znasz zmianę; prawdopodobieństwa sumują się do 100.",
        "powody_wzrostu i katalizator: data zdarzenia z komunikatu / artykułu (RRRR-MM-DD) i link; minimum 2 powody.",
        "sentyment.newsy: minimum 5 newsów z ostatnich 6 miesięcy (jeśli tyle było), każdy z datą, linkiem i wpływem na przychody; przynajmniej jeden z ostatnich 30 dni, jeśli był.",
        "insiderzy: transakcje członków zarządu i rady z 3 miesięcy (USA: formularze 4 w SEC EDGAR albo openinsider.com / secform4.com; GPW: powiadomienia z art. 19 MAR w ESPI) — liczba transakcji, kupno / sprzedaż, kwota; brak transakcji to też wynik („brak transakcji”, nie „brak źródła”).",
        "kiedy_sprawdzic: data najbliższego raportu z kalendarza spółki (IR) albo nasdaq.com / earningswhispers / kalendarz GPW; jeśli niepotwierdzona — szacunek z poprzednich lat oznaczony \"szacunek\".",
        "analiza miękka: przy każdym pytaniu w \"oceny\" co najmniej jedno źródło w \"zrodla\"; prognoza_zysku z konsensusu (jak cel_rynku) z nazwą źródła; segmenty z ostatniego raportu rocznego (udział w %).",
        "Nie przepisuj pól z zadania (nazwa, zakres, opis, kurs, moja_metoda, niespelnione, moje_twarde_dane, w_portfelu) ani ich kopii z dopiskiem „_wejsciowe” — przy spółce oddaj TYLKO ticker, rynek i pola z \"pola\".",
    ];
    const ECHO = ["nazwa", "zakres", "opis", "moja_metoda", "niespelnione", "moje_twarde_dane", "w_portfelu"];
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
            aplikacja: "fundamenta", typ: "zadanie_ai", wersja: 2, zadanie: id, utworzono: dzis,
            dla_modelu: `To jest zadanie analizy ${spolki.length} spółek giełdowych. Pracuj według pola "jak_pracowac", a dane zbieraj według "wymagania". Dziś jest ${dzis}.`,
            co_oddac: [
                "1. Teraz: krótki PLAN zwykłym tekstem (podział na paczki, przy każdej spółce jedno zdanie: co i gdzie sprawdzisz).",
                `2. Zaraz po planie: paczka 1 jako plik do pobrania fundamenta-wyniki-${id}-p1.json (jeden obiekt JSON według "format_odpowiedzi"; bez pliku — jeden blok \`\`\`json).`,
                `3. Po każdym moim „dalej”: kolejna paczka tak samo (-p2, -p3 …).`,
                `4. Na końcu: MAŁY plik fundamenta-wyniki-${id}-podsumowanie.json — BEZ spółek: tylko "ranking" z uzasadnieniem przy każdej spółce, pełne "porownanie" i pełne "tlo". Nie łącz paczek w jeden duży plik — aplikacja łączy je sama.`,
                "Poza planem żadnych streszczeń ani analiz zwykłym tekstem — wszystko w pliku JSON.",
            ],
            jak_pracowac: [
                `Najpierw przeczytaj cały plik i odpowiedz krótkim PLANEM (zwykły tekst): podział spółek na paczki — najwyżej ${PACZKA.kurs} spółek, jeśli wszystkie w paczce mają zakres tylko "kurs_vs_fundamenty" + "sentyment", a najwyżej ${PACZKA.pelna}, jeśli którakolwiek ma "analiza_miekka"; przy każdej spółce jednym zdaniem, co sprawdzisz i gdzie (źródła). Spółki z tej samej branży lub z podobnym katalizatorem daj do jednej paczki, żeby je porównać.`,
                "Zaraz po planie zrób paczkę 1. Dla KAŻDEJ spółki osobno przeszukaj sieć (raporty i komunikaty spółki, rejestry, decyzje regulatorów, agregatory konsensusu, media finansowe) i przygotuj dokładnie te części, które są w jej polu \"zakres\", według \"zasady\", \"pola\" i \"wymagania\". Liczby (SMA10, kapitalizacja, ceny scenariuszy) policz narzędziem do kodu.",
                "Wynik każdej paczki oddaj jako PLIK DO POBRANIA fundamenta-wyniki-" + id + "-pN.json (N = numer paczki), utworzony narzędziem do plików / kodu (np. Python: json.dump(dane, plik, ensure_ascii=False, indent=1)). Plik = JEDEN poprawny obiekt JSON według \"format_odpowiedzi\" (tylko spółki z tej paczki). Gdy nie możesz utworzyć pliku: ten sam JSON w jednym bloku ```json, bez komentarzy, bez skrótów „…” i bez tekstu w środku. Nie opisuj wyników zwykłym tekstem — wszystko, także uzasadnienia, jest w polach JSON-a. Potem czekaj na moje „dalej” i rób następną paczkę.",
                "W każdej paczce dodaj pola \"tlo\" (zasady \"tlo\") i \"porownanie\" (zasady \"porownanie\") dla jej spółek — relacje i wpływy szukaj też z wcześniejszymi paczkami i ze spółkami spoza zadania.",
                "Po ostatniej paczce porównaj WSZYSTKIE spółki zadania (także te tylko z analizą miękką) i ułóż \"ranking\" od najlepszej do najgorszej inwestycji teraz — przy każdej spółce miejsce i 1–2 zdania uzasadnienia z liczbami. Zbuduj pełne \"porownanie\" i pełne \"tlo\" dla WSZYSTKICH spółek naraz (uzupełnij powiązania między paczkami). Oddaj je jako MAŁY plik do pobrania fundamenta-wyniki-" + id + "-podsumowanie.json: {\"zadanie\", \"model\", \"data\", \"ranking\", \"porownanie\", \"tlo\"} — BEZ pola \"spolki\" i bez powtarzania analiz spółek. NIE łącz paczek w jeden duży plik (aplikacja łączy je sama). Jeśli nie możesz utworzyć pliku, wypisz ten JSON w jednym bloku ```json.",
                "Fakty tylko ze źródłami (link i data). Nie zmyślaj liczb ani dat — ale nie zostawiaj pustych pól, które da się wypełnić ze źródeł z \"wymagania\". Pole \"ticker\" i \"rynek\" przepisz dokładnie z zadania, pole \"zadanie\" = " + id + ".",
                "Nie proponuj liczby pozycji, ich wielkości ani poziomów wyjścia — o tym decyduję sam.",
            ],
            wymagania: WYMAGANIA,
            podsumowanie: { spolek: spolki.length, tylko_kurs: pk, z_analiza_miekka: pp },
            zasady: { analiza_miekka: c.miekka.zasady, kurs_vs_fundamenty: kursZ, sentyment: c.sentyment.zasady, tlo: TLO_ZASADY, porownanie: PORO_ZASADY },
            pola: { analiza_miekka: c.miekka.pola.trim(), kurs_vs_fundamenty: c.kurs.pola, sentyment: c.sentyment.pola, tlo: TLO_POLA, porownanie: PORO_POLA },
            format_odpowiedzi: `{"zadanie": "${id}", "model": "nazwa i wersja modelu AI", "data": "RRRR-MM-DD", "paczka": "1/3", "ranking": [{"ticker": "TICKER", "miejsce": 1, "dlaczego": "1–2 zdania z liczbami"}], "porownanie": {…pola z "pola.porownanie"…}, "tlo": {…pola z "pola.tlo"…}, "spolki": [{"ticker": "TICKER", "rynek": "USA | GPW", …TYLKO pola z "pola" dla części z "zakres" tej spółki (analiza_miekka = pola "oceny", "ryzyka", "model_biznesowy" itd. bezpośrednio w obiekcie spółki), bez przepisywania pól z zadania…}]}`,
            spolki: lista,
        };
    }

    /** Krótka wiadomość do wklejenia w czacie razem z plikiem (albo z całym zadaniem jako tekstem — `zTekstem`). */
    // użytkownik, grudzień 2026: „model GPT musi to oddać w pliku … bo robi to jako tekst, zawsze musisz napisać, co chcesz dostać w zamian”
    function wiadomosc(z, zTekstem) {
        const id = z.zadanie;
        const w = `Jesteś doświadczonym analitykiem giełdowym z dostępem do internetu i narzędziem do kodu. ${zTekstem ? "Poniżej" : "W załączniku"} plik zadania ${id} (JSON, ${z.spolki.length} spółek). Przeczytaj go w całości i pracuj według pól "jak_pracowac", "wymagania", "zasady" i "pola". Pracuj dokładnie, nie szybko — lepiej mniej spółek w paczce niż puste pola.

CO MASZ MI ODDAĆ (ważne — nie opisuj wyników zwykłym tekstem; każdy plik ma być kompletnym, zamkniętym JSON-em — jeśli paczka jest za duża, zrób mniejszą):
1. Teraz: krótki PLAN zwykłym tekstem — podział spółek na paczki i przy każdej spółce jedno zdanie, co i gdzie sprawdzisz.
2. Zaraz po planie: wynik paczki 1 jako PLIK DO POBRANIA fundamenta-wyniki-${id}-p1.json. Utwórz go narzędziem do plików / kodu (np. Python: json.dump(dane, plik, ensure_ascii=False, indent=1)). Plik to JEDEN obiekt JSON dokładnie w formacie z pola "format_odpowiedzi" zadania, z polem "zadanie": "${id}". Jeśli nie możesz utworzyć pliku, wypisz ten sam JSON w jednym bloku \`\`\`json — bez komentarzy, bez skrótów „…”, bez tekstu w środku.
3. Po każdym moim „dalej”: następna paczka tak samo (plik -p2, -p3 …), każda z polami "porownanie" i "tlo" dla swoich spółek.
4. Na końcu: MAŁY plik fundamenta-wyniki-${id}-podsumowanie.json BEZ spółek (nie łącz paczek w jeden duży plik — aplikacja zrobi to sama), tylko:
   - "ranking": wszystkie spółki od najlepszej do najgorszej inwestycji teraz, przy każdej miejsce i uzasadnienie z liczbami;
   - "porownanie": 3 najlepsze (dlaczego, nad kim mają przewagę, główne ryzyko, co musi się stać i do kiedy), najsłabsze, co na co wpływa (min. 5 wpływów z mechanizmem i przykładem z datą), różne źródła ryzyka, wspólne ryzyka;
   - "tlo": powiązania (dostawca / klient / konkurent / partner), tematy rynkowe z fazą, nastroje w sektorach, koncentracja.
MINIMUM DANYCH przy każdej spółce (szczegóły w "wymagania"): cel analityków (średnia / min / max / liczba, źródło i data — jeden agregator wystarczy), liczba akcji teraz i rok temu z okładki 10-Q / raportu, kapitalizacja, SMA10 policzona z notowań, ceny w scenariuszach, ≥ 5 newsów z 6 miesięcy z datami i linkami, transakcje insiderów z 3 miesięcy (brak transakcji = „brak transakcji”), data najbliższego raportu. null tylko po sprawdzeniu źródeł z "wymagania" — wtedy w "uwagi" napisz, gdzie szukałeś.
Nie przepisuj pól wejściowych z zadania (nazwa, opis, kurs, moja_metoda, moje_twarde_dane …) — przy spółce tylko ticker, rynek i pola z "pola". Poza planem nie pisz streszczeń ani analiz tekstem — uzasadnienia i źródła mają być w polach JSON-a. Odpowiadaj po polsku.`;
        return zTekstem ? w + "\n\n" + JSON.stringify(z, null, 1) : w;
    }

    // ---- czytanie wyników: tolerancyjnie (użytkownik, grudzień 2026: „Nie znalazłem JSON-a z polem »spolki« … ciągle ChatGPT dzieli na paczki,
    // nie mogę wygenerować całego JSON-a”) — każda paczka osobno, podsumowanie bez „spolki”, tablica spółek, mapa {TICKER: {…}}, pojedyncza spółka ----
    // wszystkie wartości JSON najwyższego poziomu ({…} i […]) w tekście: [{v, start, koniec}] + {ucięte: pozycja niezamkniętego nawiasu}
    function skanuj(t) {
        const l = [];
        let ucinek = -1;
        for (let i = 0; i < t.length; i++) {
            const c = t[i];
            if (c !== "{" && c !== "[") continue;
            let gl = 0, nap = false, esc = false, j = i;
            for (; j < t.length; j++) {
                const d = t[j];
                if (nap) { if (esc) esc = false; else if (d === "\\") esc = true; else if (d === "\"") nap = false; continue; }
                if (d === "\"") nap = true;
                else if (d === "{" || d === "[") gl++;
                else if (d === "}" || d === "]") { gl--; if (!gl) break; }
            }
            if (j >= t.length) { if (c === "{" && ucinek < 0) ucinek = i; continue; }
            const s = t.slice(i, j + 1);
            let v = null;
            try { v = JSON.parse(s); } catch { try { v = JSON.parse(s.replace(/,\s*([}\]])/g, "$1")); } catch { v = null; } }   // przecinek przed } / ]
            if (v && typeof v === "object") { l.push({ v, start: i, koniec: j + 1 }); i = j; }
        }
        return { l, ucinek };
    }
    const NIE_ANALIZA = new Set(["ticker", "symbol", "rynek", "miejsce", "dlaczego", "uzasadnienie", "nazwa", "model"]);
    const toSpolka = (x) => !!x && typeof x === "object" && !Array.isArray(x) && !!(x.ticker || x.symbol) && Object.keys(x).some((k) => !NIE_ANALIZA.has(k));
    const OGOLNE = ["ranking", "porownanie", "tlo"];
    /** Wartość JSON → paczka {zadanie?, model?, spolki: [], ranking?, porownanie?, tlo?, …} albo null. */
    function paczka(v) {
        if (Array.isArray(v)) { const sp = v.filter(toSpolka).map((x) => Object.assign({ ticker: x.ticker || x.symbol }, x)); return sp.length ? { spolki: sp } : null; }
        if (!v || typeof v !== "object") return null;
        const d = Object.assign({}, v);
        // wyniki zagnieżdżone, np. {"wyniki": {"spolki": …}} albo {"paczka_1": {…}}
        if (!d.spolki && !OGOLNE.some((k) => d[k]) && !toSpolka(d)) {
            const w = Object.values(d).filter((x) => x && typeof x === "object" && !Array.isArray(x) && (x.spolki || OGOLNE.some((k) => x[k])));
            if (w.length === 1) return paczka(Object.assign({ zadanie: d.zadanie, model: d.model }, w[0]));
        }
        if (Array.isArray(d.spolki)) d.spolki = d.spolki.filter((x) => x && typeof x === "object").map((x) => Object.assign({ ticker: x.ticker || x.symbol }, x));
        else if (d.spolki && typeof d.spolki === "object") d.spolki = Object.entries(d.spolki).filter(([, x]) => x && typeof x === "object").map(([k, x]) => Object.assign({ ticker: x.ticker || k }, x));
        else if (toSpolka(d)) return { zadanie: d.zadanie, model: d.model, spolki: [d] };
        else d.spolki = [];
        return d.spolki.length || OGOLNE.some((k) => d[k] && (Array.isArray(d[k]) ? d[k].length : true)) ? d : null;
    }
    /** Wszystkie paczki wyników w tekście (kilka plików / bloków naraz; tablice paczek też). */
    function obiekty(tekst) {
        const t = String(tekst || ""), czyt = (x) => skanuj(x).l.flatMap((e) => Array.isArray(e.v) && e.v.some((y) => y && typeof y === "object" && (y.spolki || OGOLNE.some((k) => y[k]))) ? e.v : [e.v]).map(paczka).filter(Boolean);
        const w = czyt(t);
        return w.length ? w : czyt(AIx.oczysc(t));
    }
    /** Dlaczego nie da się wczytać tekstu — dla komunikatu w Analizie. */
    function diagnoza(tekst) {
        const t = String(tekst || "");
        if (!t.trim()) return "Pusto — wczytaj plik albo wklej odpowiedź modelu.";
        const sk = skanuj(t), sk2 = sk.l.length ? sk : skanuj(AIx.oczysc(t));
        if (!sk2.l.length) return sk2.ucinek >= 0 || /[{[]/.test(t)
            ? "JSON jest ucięty albo uszkodzony (nawias się nie zamyka) — model urwał odpowiedź. Napisz mu: „oddaj tę paczkę jeszcze raz jako plik .json, krócej: najwyżej 2 spółki”, albo wczytaj sam plik, który dał do pobrania."
            : "W tekście nie ma JSON-a — model odpowiedział zwykłym tekstem. Napisz mu: „oddaj to jako plik .json według format_odpowiedzi”.";
        const kl = [...new Set(sk2.l.flatMap((e) => Array.isArray(e.v) ? [] : Object.keys(e.v)))].slice(0, 12);
        return `Jest JSON, ale bez spółek ani rankingu / porównania / tła (pola: ${kl.join(", ") || "brak"}). Wczytaj pliki paczek …-p1.json, …-p2.json (kilka naraz) albo wklej blok z polem "spolki".`;
    }

    /** Ranking z odpowiedzi: ["T", …] albo [{ticker, miejsce, dlaczego}] (kilka paczek: późniejsza wygrywa) → [{t, dlaczego}] w kolejności miejsc. */
    function rankingZ(ob) {
        let l = [];
        ob.forEach((d) => {
            const r = (Array.isArray(d.ranking) ? d.ranking : []).map((x, i) => x && typeof x === "object"
                ? { t: rozbierz(x.ticker || x.spolka)[0], m: Number(x.miejsce) || i + 1, dlaczego: txt(x.dlaczego || x.uzasadnienie) }
                : { t: rozbierz(x)[0], m: i + 1, dlaczego: "" }).filter((x) => x.t).sort((x, y) => x.m - y.m);
            // pełny ranking zastępuje ranking paczki; krótszy tylko dopisuje uzasadnienia (kolejność zostaje) i nowe spółki na końcu
            if (r.length) l = r.length >= l.length ? r : l.map((x) => { const y = r.find((z) => z.t === x.t); return y && y.dlaczego ? Object.assign({}, x, { dlaczego: y.dlaczego }) : x; }).concat(r.filter((y) => !l.some((x) => x.t === y.t)));
        });
        const w = [];
        l.forEach((x) => { if (!w.some((y) => y.t === x.t)) w.push({ t: x.t, dlaczego: x.dlaczego }); });
        return w;
    }
    /** Obiekt spółki z odpowiedzi bez pól przepisanych z zadania (nazwa, opis, kurs jako tekst, …_wejsciowe). */
    function bezEcha(s) {
        const o = Object.assign({}, s);
        delete o.ticker; delete o.rynek;
        ECHO.forEach((k) => delete o[k]);
        if (typeof o.kurs === "string") delete o.kurs;
        Object.keys(o).filter((k) => /_wejsciow[aey]$/.test(k)).forEach((k) => delete o[k]);
        return o;
    }

    /** Rozdziela plik wyników (albo wklejone paczki) na spółki. `zadania` = {id: {spolki: [ids]}}, `znane` = ids, gdy wynik nie ma swojego zadania.
        → {model, zadanie, wpisy: [{id, tekst}], brak (ids zadania bez wpisu), obce (tickery spoza zadania), tlo, porownanie, ranking [{t, dlaczego}],
        metodologia, uwagi, uzupelnienie (odpowiedź na „dopytaj o braki” — łączyć z poprzednią odpowiedzią tego modelu)} albo null. */
    function rozdziel(tekst, zadania, znane) {
        const ob = obiekty(tekst);
        if (!ob.length) return null;
        const zid = ob.map((d) => d.zadanie).find(Boolean) || "";
        const zad = zid && zadania && zadania[zid];
        const pula = (zad ? zad.spolki : znane) || [];
        const model = String(ob.map((d) => d.model).find(Boolean) || "").trim();
        const ranking = rankingZ(ob), rank = ranking.map((x) => x.t);
        const uzup = ob.some((d) => d.uzupelnienie === true || /^tak$/i.test(txt(d.uzupelnienie)));
        const wpisy = new Map(), obce = [];
        ob.forEach((d) => d.spolki.forEach((s) => {
            if (!s || typeof s !== "object") return;
            const [t, rSuf] = rozbierz(s.ticker), rynek = norm(s.rynek) === "GPW" ? "GPW" : norm(s.rynek) === "USA" ? "USA" : rSuf;
            const kand = pula.filter((x) => x.split(":")[1] === t && (!rynek || x.split(":")[0] === rynek));
            const id = kand.length === 1 ? kand[0] : !pula.length && rynek ? rynek + ":" + t : null;
            if (!id) { obce.push(t); return; }
            const o = bezEcha(s);
            if (!uzup && !o.oceny && !o.kurs_vs_fundamenty) { obce.push(t + " (bez ocen i kursu)"); return; }
            if (!Object.keys(o).length) return;
            if (o.kurs_vs_fundamenty && rank.includes(t)) o.kurs_vs_fundamenty = Object.assign({}, o.kurs_vs_fundamenty, { miejsce: rank.indexOf(t) + 1 });
            o.model = o.model || d.model || model;
            wpisy.set(id, { id, tekst: JSON.stringify(o) });   // ta sama spółka w kilku paczkach → ostatnia wygrywa
        }));
        const w = [...wpisy.values()];
        const tlo = ob.reduce((a, d) => scalTlo(a, normTlo(d.tlo)), null);
        const porownanie = ob.reduce((a, d) => scalPor(a, normPor(d.porownanie)), null);
        const metodologia = txt(ob.map((d) => d.metodologia_rankingu || (d.porownanie && d.porownanie.kryterium)).filter(Boolean).pop());
        const uwagi = [...new Set(ob.flatMap((d) => tab(d.uwagi_metodologiczne).concat(tab(d.uwagi)).map(txt)).filter(Boolean))];
        return { model, zadanie: zid, znaneZadanie: !!zad, wpisy: w, tlo, porownanie, ranking, metodologia, uwagi, uzupelnienie: uzup,
            brak: (zad ? zad.spolki : []).filter((x) => !wpisy.has(x)), obce };
    }

    // ---- uzupełnienie: odpowiedź na „dopytaj o braki” łączy się z poprzednią odpowiedzią tego samego modelu ----
    const pusta = (v) => v == null || (typeof v === "string" && (!v.trim() || /^(brak źródła|brak zrodla|nie wiem|brak danych|null|n\/a)$/i.test(v.trim()))) || (Array.isArray(v) && !v.length);
    /** Łączy dwie odpowiedzi (obiekty): niepuste wartości z nowej wygrywają, puste ("brak źródła", null, []) nie kasują starych; obiekty rekurencyjnie. */
    function scalOdp(stara, nowa) {
        if (nowa == null) return stara;
        if (stara == null || typeof stara !== "object" || Array.isArray(stara) || typeof nowa !== "object" || Array.isArray(nowa)) return pusta(nowa) && !pusta(stara) ? stara : nowa;
        const o = Object.assign({}, stara);
        Object.keys(nowa).forEach((k) => { o[k] = scalOdp(stara[k], nowa[k]); });
        return o;
    }
    const czytajJSON = (t) => { try { return JSON.parse(t); } catch { const z = AIx.znajdzJSON(t, false, "kurs_vs_fundamenty") || AIx.znajdzJSON(t); return z ? z.dane : null; } };
    /** Surowa odpowiedź modelu `model` zapisana we wpisie analizy miękkiej: {gdzie: "ai" | "ai_inne" | "ai_kurs", tekst} albo null. */
    function odpModelu(wpis, model) {
        if (!wpis || !model) return null;
        const gl = wpis.ai ? (AIx.znajdzJSON(wpis.ai) || {}).dane : null;
        if (wpis.ai && String(wpis.ai_model || (gl && gl.model) || "").trim() === model) return { gdzie: "ai", tekst: wpis.ai };
        const i = (wpis.ai_inne || []).find((e) => e.model === model);
        if (i) return { gdzie: "ai_inne", tekst: i.ai };
        const k = (wpis.ai_kurs || []).find((e) => e.model === model);
        return k ? { gdzie: "ai_kurs", tekst: k.ai } : null;
    }
    /** Tekst uzupełnienia `tekst` nałożony na poprzednią odpowiedź tego modelu we wpisie (bez poprzedniej — samo uzupełnienie). */
    function scalZWpisem(wpis, model, tekst) {
        const st = odpModelu(wpis, model), a = st && czytajJSON(st.tekst), b = czytajJSON(tekst);
        return a && b ? JSON.stringify(scalOdp(a, b)) : tekst;
    }

    // ---- braki w odpowiedzi jednej spółki (do promptu „dopytaj o braki”) ----
    /** Odpowiedź jednej spółki (obiekt) → lista braków [{pole, co}] wg "wymagania". */
    function braki(d) {
        const b = [], dod = (pole, co) => b.push({ pole, co });
        if (!d || typeof d !== "object") return b;
        const kv = d.kurs_vs_fundamenty;
        if (kv && typeof kv === "object") {
            const c = kv.cel_rynku || {};
            if (pusta(c.srednia) || pusta(c.liczba_analitykow)) dod("kurs_vs_fundamenty.cel_rynku", "cel analityków: średnia, najniższa, najwyższa, liczba analityków, źródło i data");
            const l = kv.liczby || {}, bl = ["sma10", "akcje_teraz_mln", "akcje_rok_temu_mln", "kapitalizacja_mln"].filter((k) => pusta(l[k]));
            if (bl.length) dod("kurs_vs_fundamenty.liczby", "brak: " + bl.join(", ") + " (akcje z okładki 10-Q / raportu, SMA10 policzona z 10 tygodniowych zamknięć)");
            if (tab(kv.scenariusze).length < 3 || tab(kv.scenariusze).some((x) => !x || pusta(x.cena))) dod("kurs_vs_fundamenty.scenariusze", "3 scenariusze z % i ceną (ostatnie zamknięcie × (1 + zmiana)), prawdopodobieństwa = 100");
            if (tab(kv.powody_wzrostu).length < 2 || tab(kv.powody_wzrostu).some((x) => !x || pusta(x.data))) dod("kurs_vs_fundamenty.powody_wzrostu", "min. 2 powody, każdy z datą RRRR-MM-DD i linkiem");
            const ins = kv.insiderzy || {};
            if (pusta(ins.bilans_3m) || /brak (zrodla|źródła)/i.test(txt(ins.bilans_3m))) dod("kurs_vs_fundamenty.insiderzy", "transakcje insiderów z 3 miesięcy (formularze 4 / ESPI art. 19 MAR); brak transakcji = „brak transakcji”");
            if (!kv.katalizator || !/^https?:\/\//.test(txt(kv.katalizator.zrodlo))) dod("kurs_vs_fundamenty.katalizator", "katalizator z datą i linkiem do źródła pierwotnego");
            if (!tab(kv.kiedy_sprawdzic).some((x) => x && !pusta(x.data))) dod("kurs_vs_fundamenty.kiedy_sprawdzic", "data najbliższego raportu i na co patrzeć");
        }
        const s = d.sentyment;
        if (!s || tab(s.newsy).length < 5 || tab(s.newsy).some((x) => !x || !/^https?:\/\//.test(txt(x.zrodlo)))) dod("sentyment.newsy", "min. 5 newsów z 6 miesięcy, każdy z datą, linkiem i wpływem na przychody");
        if (d.oceny && typeof d.oceny === "object") {
            const bz = Object.keys(d.oceny).filter((k) => !tab((d.oceny[k] || {}).zrodla).length);
            if (bz.length) dod("oceny", "źródła przy pytaniach: " + bz.join(", "));
            if (pusta((d.prognoza_zysku || {}).zysk_netto_nastepny_rok_mln)) dod("prognoza_zysku", "konsensus zysku netto na następny rok (mln) i wzrost %/rok ze źródłem");
            if (!tab(d.segmenty).length) dod("segmenty", "segmenty z ostatniego raportu rocznego z udziałem %");
        }
        return b;
    }

    /** Prompt „dopytaj o braki” dla zapisanej analizy zbiorczej. `rec` = zapis z zapiszTlo, `brakiSp` = {"USA:T": [{pole, co}]}. */
    function dopytaj(rec, brakiSp, dzis) {
        const id = rec.zadanie || "uzupelnienie", sp = Object.keys(brakiSp).filter((k) => brakiSp[k].length);
        const bezTla = !rec.tlo || !rec.tlo.relacje.length, bezPor = !rec.porownanie || !rec.porownanie.najlepsze.length || !rec.porownanie.wplywy.length;
        const bezRank = !(rec.ranking || []).some((x) => x.dlaczego);
        const czesci = [];
        if (bezRank) czesci.push(`"ranking": wszystkie spółki zadania (${(rec.spolki || []).map((x) => x.split(":")[1]).join(", ")}) od najlepszej do najgorszej inwestycji teraz: [{"ticker", "miejsce", "dlaczego": "1–2 zdania z liczbami"}]`);
        if (bezPor) czesci.push(`"porownanie" według zasad:\n${PORO_ZASADY}\nPola: {${PORO_POLA}}`);
        if (bezTla) czesci.push(`"tlo" według zasad:\n${TLO_ZASADY}\nPola: {${TLO_POLA}}`);
        const lista = sp.map((k) => `- ${k.split(":")[1]} (${k.split(":")[0]}): ${brakiSp[k].map((x) => `${x.pole} — ${x.co}`).join("; ")}`).join("\n");
        return `Jesteś doświadczonym analitykiem giełdowym z dostępem do internetu i narzędziem do kodu. Dziś jest ${dzis}. To UZUPEŁNIENIE Twojej wcześniejszej analizy zbiorczej (zadanie ${id}, model ${rec.model || "?"}). W poprzedniej odpowiedzi zabrakło danych — teraz je znajdź. Wartość z jednego wiarygodnego źródła z nazwą i datą jest lepsza niż null; null tylko po sprawdzeniu źródeł z listy niżej, wtedy w "uwagi" napisz, gdzie szukałeś.

${czesci.length ? "CZĘŚCI DLA CAŁEGO ZADANIA:\n" + czesci.map((x, i) => `${i + 1}. ${x}`).join("\n\n") + "\n\n" : ""}${sp.length ? "BRAKI PRZY SPÓŁKACH (uzupełnij tylko te pola; ścieżka = pole w obiekcie spółki):\n" + lista + "\n\n" : ""}GDZIE SZUKAĆ:
${WYMAGANIA.map((x) => "- " + x).join("\n")}

CO MASZ MI ODDAĆ: PLIK DO POBRANIA fundamenta-wyniki-${id}-uzup.json utworzony narzędziem do plików / kodu (Python: json.dump(dane, plik, ensure_ascii=False, indent=1)); gdy nie możesz utworzyć pliku — jeden blok \`\`\`json. Format:
{"zadanie": "${id}", "model": "${rec.model || "nazwa modelu"}", "uzupelnienie": true, "data": "RRRR-MM-DD"${bezRank ? ', "ranking": […]' : ""}${bezPor ? ', "porownanie": {…}' : ""}${bezTla ? ', "tlo": {…}' : ""}, "spolki": [{"ticker": "TICKER", "rynek": "USA | GPW", …TYLKO uzupełniane pola w tej samej strukturze co w pierwszej odpowiedzi, np. {"kurs_vs_fundamenty": {"cel_rynku": {…}, "liczby": {…}}, "sentyment": {"newsy": […]}}…}]}
Model w polu "model" musi być ten sam co w pierwszej odpowiedzi (${rec.model || "?"}), żeby aplikacja połączyła odpowiedzi. Bez tekstu poza plikiem. Odpowiadaj po polsku.`;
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
    const kier = (v) => { const b = bez(v); return /^prze|^odwr|^neg/.test(b) ? "przeciwnie" : /^raz|^wsp|^poz|^zgod/.test(b) ? "razem" : ""; };
    /** Pole "porownanie" z odpowiedzi → stały kształt (albo null). */
    function normPor(p) {
        if (!p || typeof p !== "object") return null;
        const o = {
            kryterium: txt(p.kryterium), podsumowanie: txt(p.podsumowanie),
            najlepsze: tab(p.najlepsze).filter((x) => x && txt(x.ticker)).map((x) => ({ t: tick(x.ticker), dlaczego: txt(x.dlaczego),
                przewaga: tab(x.przewaga_nad).map((y) => y && typeof y === "object" ? { t: tick(y.ticker), w: txt(y.w_czym) } : { t: "", w: txt(y) }).filter((y) => y.t || y.w),
                ryzyko: txt(x.glowne_ryzyko), musi: txt(x.co_musi_sie_stac), doKiedy: txt(x.do_kiedy) })),
            najslabsze: tab(p.najslabsze).filter((x) => x && txt(x.ticker)).map((x) => ({ t: tick(x.ticker), dlaczego: txt(x.dlaczego) })),
            wplywy: tab(p.wplywy).filter((x) => x && txt(x.z) && tab(x.na).length).map((x) => ({ z: tick(x.z) || txt(x.z), na: tab(x.na).map(tick).filter(Boolean), kier: kier(x.kierunek),
                sila: sila(x.sila), mechanizm: txt(x.mechanizm), sygnal: txt(x.sygnal), przyklad: txt(x.przyklad), zrodlo: txt(x.zrodlo) })),
            rozne: tab(p.rozne_zrodla).filter((x) => x && tab(x.spolki).length).map((x) => ({ spolki: tab(x.spolki).map(tick), czynnik: txt(x.czynnik) })),
            ryzyka: tab(p.wspolne_ryzyka).filter((x) => x && txt(x.ryzyko)).map((x) => ({ ryzyko: txt(x.ryzyko), spolki: tab(x.spolki).map(tick), wplyw: txt(x.wplyw) })),
        };
        return o.podsumowanie || o.najlepsze.length || o.najslabsze.length || o.wplywy.length || o.ryzyka.length ? o : null;
    }
    /** Łączy porównania kilku paczek: późniejsza wygrywa przy tej samej spółce / parze; podsumowanie i kryterium z ostatniej. */
    function scalPor(a, b) {
        if (!a) return b; if (!b) return a;
        const pol = (x, y, k) => { const m = new Map(); x.concat(y).forEach((e) => m.set(k(e), e)); return [...m.values()]; };
        // pełne porównanie (≥ 3 najlepsze) z ostatniej paczki zastępuje listy paczek
        const naj = b.najlepsze.length >= 3 ? b.najlepsze : pol(a.najlepsze, b.najlepsze, (e) => e.t);
        return { kryterium: b.kryterium || a.kryterium, podsumowanie: b.podsumowanie || a.podsumowanie, najlepsze: naj,
            najslabsze: b.najslabsze.length >= 2 ? b.najslabsze : pol(a.najslabsze, b.najslabsze, (e) => e.t),
            wplywy: pol(a.wplywy, b.wplywy, (e) => e.z + ">" + e.na.slice().sort().join("|")), rozne: pol(a.rozne, b.rozne, (e) => e.spolki.slice().sort().join("|")),
            ryzyka: pol(a.ryzyka, b.ryzyka, (e) => bez(e.ryzyko)) };
    }
    /** Zapisuje wynik analizy zbiorczej: tło, porównanie, ranking z uzasadnieniem (ten sam model i zadanie = nowsze łączy się ze starszym); 10 ostatnich. */
    function zapiszTlo(st, roz, model, data) {
        if (!roz || !(roz.tlo || roz.porownanie || (roz.ranking || []).length || roz.wpisy.length)) return null;
        const all = czytaj(st, KEY_TLO, {}), k = (roz.zadanie || "bez-zadania-" + data) + "|" + (model || "model"), s = all[k] || {};
        // pełny nowy ranking zastępuje stary; krótszy (np. uzupełnienie) tylko dopisuje uzasadnienia do starej kolejności
        const nowy = roz.ranking || [], stary = s.ranking || [], uz = (l, t) => (l.find((y) => y.t === t) || {}).dlaczego || "";
        const rk = nowy.length >= stary.length ? nowy.map((x) => ({ t: x.t, dlaczego: x.dlaczego || uz(stary, x.t) })) : stary.map((x) => ({ t: x.t, dlaczego: uz(nowy, x.t) || x.dlaczego }));
        all[k] = { zadanie: roz.zadanie || "", model: model || "", data, tlo: scalTlo(s.tlo, roz.tlo), porownanie: scalPor(s.porownanie, roz.porownanie), ranking: rk,
            metodologia: roz.metodologia || s.metodologia || "", uwagi: (roz.uwagi || []).length ? roz.uwagi : s.uwagi || [],
            spolki: [...new Set((s.spolki || []).concat(roz.wpisy.map((w) => w.id)))] };
        Object.keys(all).sort((x, y) => String(all[y].data).localeCompare(String(all[x].data))).slice(10).forEach((x) => delete all[x]);
        pisz(st, KEY_TLO, all);
        return all[k];
    }
    /** Zapisane analizy zbiorcze, najnowsze pierwsze. */
    const tla = (st) => Object.values(czytaj(st, KEY_TLO, {})).filter((x) => x && (x.tlo || x.porownanie || (x.ranking || []).length)).sort((a, b) => String(b.data).localeCompare(String(a.data)));
    /** Tło jednej spółki ze wszystkich zapisanych analiz: relacje, tematy i grupy koncentracji z jej tickerem (najnowsze wygrywają) + miejsce w rankingu
        i wpływy z porównania ostatniej analizy, która ją ma. */
    function tloSpolki(st, t) {
        const T = tick(t), zT = tla(st).filter((x) => x.tlo), l = zT.filter((x) => x.tlo.relacje.some((r) => r.a === T || r.b === T) || x.tlo.tematy.some((e) => e.spolki.includes(T)) || x.tlo.koncentracja.some((e) => e.spolki.includes(T)));
        const zr = tla(st).find((x) => (x.ranking || []).some((r) => r.t === T));
        const rank = zr ? { miejsce: zr.ranking.findIndex((r) => r.t === T) + 1, z: zr.ranking.length, dlaczego: zr.ranking.find((r) => r.t === T).dlaczego, model: zr.model, data: zr.data } : null;
        const zp = tla(st).find((x) => x.porownanie && (x.porownanie.wplywy.some((w) => w.z === T || w.na.includes(T)) || x.porownanie.najlepsze.some((n) => n.t === T) || x.porownanie.najslabsze.some((n) => n.t === T)));
        const por = zp ? { wplywy: zp.porownanie.wplywy.filter((w) => w.z === T || w.na.includes(T)), najlepsze: zp.porownanie.najlepsze.filter((n) => n.t === T), najslabsze: zp.porownanie.najslabsze.filter((n) => n.t === T) } : null;
        if (!l.length && !rank && !por) return null;
        const t2 = l.slice().reverse().reduce((a, x) => scalTlo(a, x.tlo), null);
        return { data: (l[0] || zr || zp).data, model: [...new Set(l.concat(zr ? [zr] : [], zp ? [zp] : []).map((x) => x.model))].join(", "), rank, por,
            tlo: t2 ? { data: t2.data, podsumowanie: "", nastroje: { rynek: "", opis: "", sektory: [] },
                relacje: t2.relacje.filter((r) => r.a === T || r.b === T), tematy: t2.tematy.filter((e) => e.spolki.includes(T)), koncentracja: t2.koncentracja.filter((e) => e.spolki.includes(T)) } : null };
    }

    // ---- nasze twarde dane: korelacja tygodniowych zmian kursu (karty: ceny {d, c}) ----
    /** serie = [{t, d: [daty], c: [zamknięcia]}], `tyg` = ile ostatnich tygodni. → {t: [tickery], m: macierz r (null przy < 20 wspólnych tygodniach), n: [[wspólne tygodnie]]}.
        Zmiany logarytmiczne liczone tylko między kolejnymi wspólnymi datami. */
    function korelacje(serie, tyg) {
        tyg = tyg || 52;
        const mapy = serie.map((s) => { const m = new Map(); (s.d || []).forEach((d, i) => { const c = +(s.c || [])[i]; if (c > 0) m.set(d, c); }); return m; });
        const n = serie.length, m = [...Array(n)].map(() => Array(n).fill(null)), ile = [...Array(n)].map(() => Array(n).fill(0));
        for (let i = 0; i < n; i++) {
            m[i][i] = 1;
            for (let j = i + 1; j < n; j++) {
                const wsp = [...mapy[i].keys()].filter((d) => mapy[j].has(d)).sort().slice(-(tyg + 1));
                const x = [], y = [];
                for (let k = 1; k < wsp.length; k++) { x.push(Math.log(mapy[i].get(wsp[k]) / mapy[i].get(wsp[k - 1]))); y.push(Math.log(mapy[j].get(wsp[k]) / mapy[j].get(wsp[k - 1]))); }
                ile[i][j] = ile[j][i] = x.length;
                if (x.length < 20) continue;
                const sx = x.reduce((a, v) => a + v, 0) / x.length, sy = y.reduce((a, v) => a + v, 0) / y.length;
                let c = 0, vx = 0, vy = 0;
                x.forEach((v, k) => { c += (v - sx) * (y[k] - sy); vx += (v - sx) ** 2; vy += (y[k] - sy) ** 2; });
                m[i][j] = m[j][i] = vx > 0 && vy > 0 ? c / Math.sqrt(vx * vy) : null;
            }
        }
        return { t: serie.map((s) => s.t), m, n: ile };
    }
    /** Pary z macierzy korelacji, od najwyższej: [{a, b, r}]. */
    const pary = (k) => k.t.flatMap((a, i) => k.t.slice(i + 1).map((b, j) => ({ a, b, r: k.m[i][i + 1 + j] }))).filter((x) => x.r != null).sort((x, y) => y.r - x.r);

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

    const KIER = { razem: ["ruszają się razem", "neutr"], przeciwnie: ["przeciwnie", "uwaga"] };
    /** Widok porównania z analizy zbiorczej: najlepsze, najsłabsze, co na co wpływa, różne źródła, wspólne ryzyka. `o.t` / `o.linkuj` jak w tloHTML,
        `o.kor(a, b)` → nasza korelacja kursów pary (przy wpływach: czy dane potwierdzają, że ruszają się razem). */
    function porHTML(p, esc, opcje) {
        const o = opcje || {};
        if (!p) return "";
        const tk = (t) => { const u = o.linkuj && o.linkuj(t); const b = t === o.t ? `<b>${esc(t)}</b>` : esc(t); return u ? `<a href="${esc(u)}">${b}</a>` : b; };
        const zr = (z) => z ? (/^https?:\/\//.test(z) ? ` <a class="mut male" href="${esc(z)}" target="_blank" rel="noopener">źródło</a>` : ` <small class="mut">(${esc(z)})</small>`) : "";
        const pil = (s, d) => s && d[s] ? `<span class="pill ${d[s][1]}">${esc(d[s][0])}</span>` : "";
        return `<div class="tlo por">
          ${p.podsumowanie ? `<p>${esc(p.podsumowanie)}</p>` : ""}${p.kryterium ? `<p class="mut male">Kryterium rankingu: ${esc(p.kryterium)}</p>` : ""}
          ${p.najlepsze.length ? `<h4>Najlepsze teraz według AI</h4><div class="tlo-tematy">${p.najlepsze.map((e, i) => `<div class="tlo-temat poz"><b>${i + 1}. ${tk(e.t)}</b>
              <p class="male">${esc(e.dlaczego)}</p>
              ${e.przewaga.length ? `<p class="male"><span class="mut">Przewaga nad:</span> ${e.przewaga.map((y) => `${y.t ? tk(y.t) + " — " : ""}${esc(y.w)}`).join("; ")}</p>` : ""}
              ${e.ryzyko ? `<p class="male"><span class="mut">Główne ryzyko:</span> ${esc(e.ryzyko)}</p>` : ""}
              ${e.musi ? `<p class="male"><span class="mut">Co musi się stać${e.doKiedy ? ` (do ${esc(e.doKiedy)})` : ""}:</span> ${esc(e.musi)}</p>` : ""}</div>`).join("")}</div>` : ""}
          ${p.najslabsze.length ? `<h4>Najsłabsze</h4><ul class="tlo-rel male">${p.najslabsze.map((e) => `<li>${tk(e.t)} — ${esc(e.dlaczego)}</li>`).join("")}</ul>` : ""}
          ${p.wplywy.length ? `<h4>Co na co wpływa</h4><ul class="tlo-rel male">${p.wplywy.map((e) => `<li>${tk(e.z)} → ${e.na.map((b) => { const r = o.kor ? o.kor(e.z, b) : null; return tk(b) + (r != null ? ` <small class="mut" title="Nasza korelacja tygodniowych zmian kursu (52 tygodnie)">r ${r.toFixed(2).replace(".", ",").replace("-", "−")}</small>` : ""); }).join(", ")} ${pil(e.kier, KIER)}${e.sila ? ` <small class="mut">· ${SILA[e.sila]}</small>` : ""}${e.mechanizm ? ` — ${esc(e.mechanizm)}` : ""}${e.sygnal ? `<br><span class="mut">Sygnał:</span> ${esc(e.sygnal)}` : ""}${e.przyklad ? `<br><span class="mut">Przykład:</span> ${esc(e.przyklad)}` : ""}${zr(e.zrodlo)}</li>`).join("")}</ul>` : ""}
          ${p.rozne.length ? `<h4>Różne źródła wzrostu i ryzyka</h4><ul class="tlo-rel male">${p.rozne.map((e) => `<li>${e.spolki.map(tk).join(", ")}${e.czynnik ? ` — ${esc(e.czynnik)}` : ""}</li>`).join("")}</ul>` : ""}
          ${p.ryzyka.length ? `<h4>Wspólne ryzyka</h4>${p.ryzyka.map((e) => `<p class="prz-uwaga male">⚠ ${esc(e.ryzyko)}${e.spolki.length ? ` — ${e.spolki.map(tk).join(", ")}` : ""}${e.wplyw ? `: ${esc(e.wplyw)}` : ""}</p>`).join("")}` : ""}
        </div>`;
    }

    const API = { diagnoza, paczka, KEY_WYBOR, KEY_ZADANIA, KEY_TLO, PACZKA, ZAKRES, WYMAGANIA, normTlo, scalTlo, normPor, scalPor, scalOdp, scalZWpisem, odpModelu, braki, dopytaj, korelacje, pary, porHTML, rankingZ, czytajJSON, zapiszTlo, tla, tloSpolki, tloHTML, wybrane, ustaw, przelacz, zbuduj, wiadomosc, rozdziel, zapamietaj, zadania, obiekty };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.ZAD = API;
})(typeof window !== "undefined" ? window : this);
