/* Analiza AI spółek z portfela: trzymać, dokupić czy sprzedać.
   Użytkownik, grudzień 2026: „dla spółek, które mam w portfelu, chcę zrobić osobną analizę … za pomocą AI plus raportów SEC …
   czy spółkę, którą posiadam, mam trzymać, sprzedać czy dokupić … mam parę spółek, które nie są na liście”, „możemy nawet agregować kilka [modeli]”.
   To NASZE usprawnienie, nie metoda z książki: werdyktu metody nie zmienia, pokazuje go obok. Prompt prosi wyłącznie o JSON;
   można wkleić odpowiedzi kilku modeli — aplikacja liczy konsensus ważony pewnością i pokazuje, gdzie modele się różnią. */
"use strict";
(function (root) {
    const DECYZJA = {
        dokup: { t: "Dokup", k: "dobry", i: "＋", s: 1 },
        trzymaj: { t: "Trzymaj", k: "neutr", i: "＝", s: 0 },
        czesc: { t: "Sprzedaj część", k: "uwaga", i: "−", s: -1 },
        sprzedaj: { t: "Sprzedaj", k: "zly", i: "✕", s: -2 },
    };
    const TEZA = { aktualna: { t: "Teza aktualna", k: "dobry" }, oslabiona: { t: "Teza osłabiona", k: "uwaga" }, nieaktualna: { t: "Teza nieaktualna", k: "zly" } };
    // sygnały sprzedaży: dwa z książki (jak krok 7 metody) + teza złamana (s. 251: sprzedajemy, gdy teza się nie sprawdza)
    const SYGNALY = [
        ["nie_dowozi", "Od 3–4 kwartałów przychody lub zysk operacyjny niższe niż rok wcześniej"],
        ["przewartosciowanie", "Wycena wyprzedza wartość o kilka lat nawet w optymistycznym scenariuszu"],
        ["teza_zlamana", "Teza inwestycyjna przestała być aktualna"],
    ];
    const WAGA = { wysoka: 3, srednia: 2, niska: 1 };
    const DNI_WAZNOSCI = 92;          // spółka bez danych na stronie: analiza starsza niż kwartał = do odświeżenia

    const bez = (s) => String(s == null ? "" : s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l").trim();
    const txt = (x) => x == null ? "" : String(x);
    const tab = (x) => Array.isArray(x) ? x : [];
    const liczba = (x) => x === null || x === undefined || x === "" || !Number.isFinite(Number(x)) ? null : Number(x);
    const pewnosc = (v) => { const s = bez(v); return /^wys|^high|^100/.test(s) ? "wysoka" : /^sre|^med/.test(s) ? "srednia" : /^nis|^low/.test(s) ? "niska" : ""; };
    function decyzja(v) {
        const s = bez(v);
        if (/czesc|trim|reduce|partial|zmniejsz/.test(s)) return "czesc";
        if (/^sprzed|^sell/.test(s)) return "sprzedaj";
        if (/^dokup|^kup|^buy|^add|^accumulate/.test(s)) return "dokup";
        if (/^trzym|^hold|^keep/.test(s)) return "trzymaj";
        return "";
    }
    function teza(v) {
        const s = bez(v);
        if (/nieaktual|zlaman|broken|invalid/.test(s)) return "nieaktualna";
        if (/oslab|czesc|weak|partial/.test(s)) return "oslabiona";
        if (/aktual|intact|valid|tak/.test(s)) return "aktualna";
        return "";
    }
    const takNie = (v) => v === true || /^(tak|yes|true|wystepuje)/.test(bez(v)) ? true : v === false || /^(nie|no|false)/.test(bez(v)) ? false : null;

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

    // pierwszy pełny obiekt { … } od pozycji i (z uwzględnieniem napisów)
    function obiektOd(t, i) {
        let gl = 0, nap = false, e = false;
        for (let j = i; j < t.length; j++) {
            const c = t[j];
            if (nap) { if (e) e = false; else if (c === "\\") e = true; else if (c === "\"") nap = false; continue; }
            if (c === "\"") nap = true;
            else if (c === "{") gl++;
            else if (c === "}" && --gl === 0) return t.slice(i, j + 1);
        }
        return null;
    }
    /** JSON z polem "decyzja" (blok ```json albo surowy obiekt); null, gdy go nie ma. */
    function znajdzJSON(tekst, czysty) {
        const t = String(tekst || ""), kand = [];
        const re = /```(?:json)?\s*([\s\S]*?)```/g;
        let m;
        while ((m = re.exec(t))) kand.push(m[1]);
        for (let i = t.indexOf("{"); i >= 0; i = t.indexOf("{", i + 1)) {
            const o = obiektOd(t, i);
            if (o && o.includes("\"decyzja\"")) { kand.push(o); i += o.length - 1; }
        }
        for (const s of kand.reverse()) {
            try { const d = JSON.parse(s.trim()); if (d && typeof d === "object" && "decyzja" in d) return d; } catch { /* niepoprawny JSON */ }
        }
        return czysty ? null : znajdzJSON(oczysc(t), true);
    }

    /** Ujednolica odpowiedź jednego modelu. */
    function normalizuj(d) {
        const w = d.wyniki || {}, wy = d.wycena || {}, b = d.bilans || {}, c = d.cena_docelowa || {}, k = d.kurs || {}, p = d.prognozy || {};
        const sygnaly = {};
        SYGNALY.forEach(([key]) => {
            const o = (d.sygnaly_sprzedazy || {})[key];
            if (o == null) return;
            const obj = typeof o === "object" ? o : { wystepuje: o };
            sygnaly[key] = { jest: takNie(obj.wystepuje), uzasadnienie: txt(obj.uzasadnienie) };
        });
        const lista = (x) => tab(x).map(txt).map((s) => s.trim()).filter(Boolean);
        const ocenaWyceny = bez(wy.ocena), ocenaBilansu = bez(b.ocena);
        return {
            model: txt(d.model).trim(),
            decyzja: decyzja(d.decyzja), pewnosc: pewnosc(d.pewnosc),
            kurs: { cena: liczba(k.cena), waluta: txt(k.waluta), data: txt(k.data) },
            teza: { ocena: teza((d.teza || {}).ocena), uzasadnienie: txt((d.teza || {}).uzasadnienie) },
            wyniki: { okres: txt(w.okres), przychody: liczba(w.przychody_rr_proc), ebit: liczba(w.zysk_operacyjny_rr_proc), zysk: liczba(w.zysk_netto_rr_proc),
                vs: bez(w.vs_oczekiwania).replace(/^powyz.*/, "powyzej").replace(/^ponizej.*/, "ponizej").replace(/^zgodn.*/, "zgodnie"),
                gorsze: liczba(w.kwartaly_gorsze_rr), komentarz: txt(w.komentarz) },
            prognozy: { guidance: txt(p.guidance), zmiana: bez(p.zmiana) },
            wycena: { ocena: /^tan/.test(ocenaWyceny) ? "tanio" : /^drog/.test(ocenaWyceny) ? "drogo" : /^godz|^uczc|^fair/.test(ocenaWyceny) ? "godziwie" : "",
                cz: liczba(wy.cz_prognozowane), wzrost: liczba(wy.wzrost_zysku_proc_rocznie), uzasadnienie: txt(wy.uzasadnienie) },
            bilans: { ocena: /^bezp/.test(ocenaBilansu) ? "bezpieczny" : /^ryzyk/.test(ocenaBilansu) ? "ryzykowny" : /^do ob|^obs/.test(ocenaBilansu) ? "obserwacja" : "",
                uzasadnienie: txt(b.uzasadnienie) },
            sygnaly,
            za: lista(d.za), przeciw: lista(d.przeciw), ryzyka: lista(d.nowe_ryzyka || (Array.isArray(d.ryzyka) ? d.ryzyka : [])), katalizatory: lista(d.katalizatory), sledzic: lista(d.do_sledzenia),
            cel: { niska: liczba(c.niska), srednia: liczba(c.srednia), wysoka: liczba(c.wysoka), zrodlo: txt(c.zrodlo) },
            podsumowanie: txt(d.podsumowanie), zrodla: lista(d.zrodla),
        };
    }

    const mediana = (l) => {
        const v = l.filter((x) => x != null && Number.isFinite(x)).sort((a, b) => a - b);
        return v.length ? (v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2) : null;
    };
    const klucz = (s) => bez(s).replace(/[^a-z0-9 ]/g, "").replace(/\s+/g, " ").slice(0, 48);
    // scala listy kilku modeli: te same punkty (pierwsze 48 znaków bez interpunkcji) liczone razem, najczęstsze pierwsze
    function scal(listy) {
        const m = new Map();
        listy.forEach((l, i) => l.forEach((s) => {
            const k = klucz(s);
            if (!k) return;
            const e = m.get(k) || { t: s, modele: new Set() };
            e.modele.add(i);
            m.set(k, e);
        }));
        return [...m.values()].map((e) => ({ t: e.t, n: e.modele.size })).sort((a, b) => b.n - a.n);
    }
    function glosuj(wartosci) {               // [[wartość, waga]] → {wartosc, zgoda (0–1)}
        const s = {};
        let suma = 0;
        wartosci.forEach(([v, w]) => { if (!v) return; s[v] = (s[v] || 0) + w; suma += w; });
        const naj = Object.keys(s).sort((a, b) => s[b] - s[a])[0];
        return naj ? { wartosc: naj, zgoda: s[naj] / suma, glosy: s } : { wartosc: "", zgoda: 0, glosy: {} };
    }

    /** Konsensus kilku odpowiedzi (już znormalizowanych): decyzja ważona pewnością (wysoka 3, średnia 2, niska / brak 1),
        średni wynik (dokup +1 … sprzedaj −2), zgoda modeli, sygnały sprzedaży (ile modeli je widzi), mediana ceny docelowej, scalone listy. */
    function agreguj(odp) {
        const n = odp.length;
        if (!n) return null;
        const waga = (o) => WAGA[o.pewnosc] || 1;
        const dec = glosuj(odp.map((o) => [o.decyzja, waga(o)]));
        const zDecyzja = odp.filter((o) => o.decyzja);
        const wynik = zDecyzja.length ? zDecyzja.reduce((a, o) => a + DECYZJA[o.decyzja].s * waga(o), 0) / zDecyzja.reduce((a, o) => a + waga(o), 0) : null;
        const sygnaly = {};
        SYGNALY.forEach(([k]) => {
            const g = odp.map((o) => o.sygnaly[k]).filter((s) => s && s.jest != null);
            sygnaly[k] = { tak: g.filter((s) => s.jest).length, z: g.length };
        });
        return {
            n, decyzja: dec.wartosc, zgoda: dec.zgoda, glosy: dec.glosy, wynik,
            spor: n > 1 && dec.zgoda < 0.6,
            teza: glosuj(odp.map((o) => [o.teza.ocena, waga(o)])),
            wycena: glosuj(odp.map((o) => [o.wycena.ocena, waga(o)])),
            bilans: glosuj(odp.map((o) => [o.bilans.ocena, waga(o)])),
            sygnaly,
            cel: { niska: mediana(odp.map((o) => o.cel.niska)), srednia: mediana(odp.map((o) => o.cel.srednia)), wysoka: mediana(odp.map((o) => o.cel.wysoka)) },
            kurs: mediana(odp.map((o) => o.kurs.cena)),
            za: scal(odp.map((o) => o.za)), przeciw: scal(odp.map((o) => o.przeciw)), ryzyka: scal(odp.map((o) => o.ryzyka)),
            katalizatory: scal(odp.map((o) => o.katalizatory)), sledzic: scal(odp.map((o) => o.sledzic)),
        };
    }

    /** Stan analizy: brak / stara (nowy kwartał w danych od zapisu albo — spółka spoza listy — ponad 92 dni) / ok. */
    function stan(wpis, kw, dzis) {
        const odp = (wpis && wpis.odp) || [];
        if (!odp.length) return "brak";
        const naj = odp.reduce((a, o) => (o.data || "") > (a.data || "") ? o : a, odp[0]);
        if (kw) return naj.kw && kw > naj.kw ? "stara" : "ok";
        const d = Date.parse(naj.data), t = Date.parse(dzis || new Date().toISOString().slice(0, 10));
        return Number.isFinite(d) && (t - d) / 86400000 > DNI_WAZNOSCI ? "stara" : "ok";
    }

    const p100 = (x) => x == null || !Number.isFinite(x) ? "–" : (x > 0 ? "+" : "") + (x * 100).toFixed(1).replace(".", ",") + "%";
    /** Opis spółki do promptu z naszych danych (karta może nie istnieć — spółka spoza listy). */
    function fakty(karta) {
        const o = karta && karta.metoda;
        if (!o) return "Tej spółki nie ma w moich danych — wszystkie liczby zbierz sam z raportów.";
        const st = { ok: "spełnione", czesc: "częściowo", nie: "NIE", brak: "brak danych" };
        const l = (x) => tab(x).map((c) => `  - ${c.n}: ${st[c.s] || c.s}${typeof c.v === "number" ? ` (${Math.abs(c.v) < 5 ? p100(c.v) : c.v})` : ""}`).join("\n");
        const w = o.wycena || {}, kw = tab(o.kwartaly).slice(-4);
        return `Wyniki mojej metody (dane z raportów, ${String(karta.generated_at || "").slice(0, 10)}):
- werdykt: ${({ spelnia: "spełnia metodę", obserwuj: "do obserwacji", odrzuc: "odrzucona" })[o.werdykt] || o.werdykt}
- skaner (5 lat):
${l(o.skaner)}
- historia:
${l(o.historia)}
- wycena: C/Z prognozowane ${w.cz ? w.cz.toFixed(1).replace(".", ",") : "–"}, wzrost zysku ${p100(w.wzrost)} rocznie (${txt(w.wzrost_zrodlo)}), etykieta „${txt(w.etykieta)}”
- sygnały sprzedaży:
${l(o.sprzedaz)}
- ostatnie kwartały r/r (przychody / EBIT / zysk netto): ${kw.map((q) => `${q.kw} ${p100(q.przychody_rr)} / ${p100(q.ebit_rr)} / ${p100(q.zysk_rr)}`).join("; ") || "–"}`;
    }

    /** Prompt dla jednej pozycji. p = {t, market, shares, cost, thesis, added}; karta = JSON karty lub null; x = {nazwa, kurs, waluta, waga, wynik}. */
    /** `miekka` (opcjonalnie, z AI.czescMiekka()) = {zasady, pola}: ten sam prompt pyta też o analizę miękką — odpowiedź zapisuje się
        wtedy także na karcie spółki (krok 5) i w skanerze (użytkownik, grudzień 2026: „analiza AI musi być wspólna”). */
    /** `dane` (opcjonalnie, z RAPORT.czescDane()) = {zasady, pola}: spółka spoza naszej listy — AI przepisuje też twarde liczby z raportów,
        z których aplikacja liczy całą metodę (pełny raport z AI). `p.obs` = spółka spoza portfela (rozważam zakup). */
    function prompt(p, karta, x, miekka, dane) {
        const usa = p.market !== "GPW", nazwa = (x && x.nazwa) || (karta && karta.n) || p.t;
        const wal = usa ? "USD" : "PLN", f = (v) => v == null ? "–" : String(+(+v).toFixed(2)).replace(".", ",");
        const zrodla = usa
            ? `- najnowsze raporty z SEC EDGAR: 10-K (roczny), 10-Q (kwartalne) i 8-K z ostatnich 12 miesięcy (https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(p.t)}&type=10-&dateb=&owner=include&count=40),
- komunikat i prezentacja wynikowa oraz transkrypcja ostatniej konferencji wynikowej (earnings call), prognozy zarządu (guidance),
- konsensus analityków i jego zmiany w ostatnich 3 miesiącach.`
            : `- ostatni raport okresowy (kwartalny / półroczny / roczny) i raporty bieżące ESPI/EBI z ostatnich 12 miesięcy,
- prezentacja wynikowa i konferencja / czat zarządu po ostatnich wynikach, strategia i prognozy zarządu,
- rekomendacje biur maklerskich i konsensus z ostatnich 6 miesięcy.`;
        const wstep = p.obs
            ? `Jesteś doświadczonym analitykiem giełdowym. Nie mam jeszcze akcji ${nazwa} (ticker ${p.t}, ${usa ? "giełda USA" : "GPW"}) i rozważam zakup. W polu "decyzja" odpowiedz z perspektywy kogoś, kto mógłby je mieć: „dokup” = warto kupić teraz, „trzymaj” = dobra spółka, ale poczekaj (np. na cenę), „sprzedaj” / „sprzedaj część” = nie kupuj.
${txt(p.thesis).trim() ? `\nMoja teza: ${txt(p.thesis).trim()}\n` : ""}`
            : `Jesteś doświadczonym analitykiem giełdowym. Mam w portfelu akcje ${nazwa} (ticker ${p.t}, ${usa ? "giełda USA" : "GPW"}) i chcę zdecydować: trzymać, dokupić czy sprzedać.

Moja pozycja:
- ${f(p.shares)} akcji, średnia cena zakupu ${f(p.cost)} ${wal}${x && x.kurs ? `, kurs w moich danych ${f(x.kurs)} ${wal}` : ""}${x && x.wynik != null ? ` (wynik ${p100(x.wynik)})` : ""}
- udział w portfelu: ${x && x.waga != null ? p100(x.waga).replace("+", "") : "nieznany"}; portfel docelowo 12–15 spółek, więc jedna pozycja to zwykle 7–8 %
- kupione: ${p.added || "nieznana data"}
- moja teza: ${txt(p.thesis).trim() || "(nie zapisałem — oceń, czy biznes nadal rozwija się zdrowo)"}
`;
        return `${wstep}
${dane ? dane.zasady : fakty(karta)}

Przeczytaj i wykorzystaj (podaj, które dokumenty i z jaką datą przeczytałeś):
${zrodla}

Moje zasady (książka, na której opieram metodę):
- trzymam dobre spółki tak długo, jak biznes rozwija się zdrowo;
- sprzedaję, gdy: (1) od 3–4 kwartałów przychody lub zysk operacyjny są niższe niż rok wcześniej, (2) wycena wyprzedza wartość o kilka lat nawet w optymistycznym scenariuszu (porównaj wzrost zysku w % z C/Z), (3) teza inwestycyjna przestała być aktualna;
- jednorazowy słabszy kwartał, spadek kursu lub zysk netto obniżony zdarzeniem jednorazowym NIE są powodem do sprzedaży;
- dokupuję, gdy teza jest aktualna, wyniki rosną, a wycena jest co najmniej odpowiednia (wzrost zysku % ÷ C/Z ≥ 0,8) — i gdy pozycja nie jest już zbyt duża.

${miekka ? `${miekka.tylkoKurs ? "Analizę biznesu (przewaga, rynek, zarząd, ryzyka) mam już aktualną — nie oceniaj jej ponownie. Wyjaśnij za to, dlaczego kurs tak rośnie" : "Oceń też sam biznes — analiza miękka, to czego nie ma w sprawozdaniach"} (pola "${miekka.tylkoKurs ? "kurs_vs_fundamenty" : "oceny\", \"ryzyka\" i kolejne"}" w formacie poniżej):
${miekka.zasady}

` : ""}Odpowiedz WYŁĄCZNIE jednym obiektem JSON w jednym bloku kodu \`\`\`json … \`\`\` — bez żadnego tekstu przed blokiem ani po nim. JSON musi być poprawny według normy ISO/IEC 21778:2017 (= ECMA-404, RFC 8259) — sprawdź go przed wysłaniem tak, jakby czytał go JSON.parse: klucze i napisy w prostych cudzysłowach "…" (nie „…” ani '…'), BEZ przecinka po ostatnim elemencie obiektu lub tablicy, bez komentarzy, bez NaN / Infinity / undefined (brak wartości = null), liczby bez spacji, jednostek i znaku % (np. 12.5), cudzysłów wewnątrz tekstu jako \\", bez przełamania linii wewnątrz napisu; daty w formacie ISO 8601 (RRRR-MM-DD albo RRRR-MM). Liczby jako liczby (procenty jako np. 12.5), nie zgaduj: jeśli czegoś nie wiesz, wpisz null i obniż pewność. W polach z wartościami do wyboru (np. "trzymaj | dokup") wpisz JEDNĄ wartość. Wszystko, co chcesz dodać, wpisz w pole "uwagi" — nie pod blokiem kodu.

\`\`\`json
{
  "model": "nazwa i wersja modelu AI, który odpowiada",
  "decyzja": "trzymaj | dokup | sprzedaj część | sprzedaj",
  "pewnosc": "wysoka | średnia | niska",
  "kurs": {"cena": 0, "waluta": "${wal}", "data": "RRRR-MM-DD"},
  "teza": {"ocena": "aktualna | osłabiona | nieaktualna", "uzasadnienie": "1–2 zdania"},
  "wyniki": {"okres": "np. Q3 2026", "przychody_rr_proc": 0, "zysk_operacyjny_rr_proc": 0, "zysk_netto_rr_proc": 0, "vs_oczekiwania": "powyżej | zgodnie | poniżej", "kwartaly_gorsze_rr": 0, "komentarz": "co wpłynęło na wynik, zdarzenia jednorazowe"},
  "prognozy": {"guidance": "co zarząd prognozuje", "zmiana": "podniesione | bez zmian | obniżone | brak"},
  "wycena": {"ocena": "tanio | godziwie | drogo", "cz_prognozowane": 0, "wzrost_zysku_proc_rocznie": 0, "uzasadnienie": "…"},
  "bilans": {"ocena": "bezpieczny | do obserwacji | ryzykowny", "uzasadnienie": "dług, gotówka, wolne przepływy pieniężne"},
  "sygnaly_sprzedazy": {
${SYGNALY.map(([k, n]) => `    "${k}": {"wystepuje": "true | false", "uzasadnienie": "${n}?"}`).join(",\n")}
  },
  "za": ["argumenty za trzymaniem / dokupieniem"],
  "przeciw": ["argumenty za sprzedażą"],
  "nowe_ryzyka": ["nowe ryzyka z ostatnich raportów"],
  "katalizatory": ["zdarzenia w najbliższych 12 miesiącach"],
  "do_sledzenia": ["co sprawdzić w następnym raporcie kwartalnym"],
  "cena_docelowa": {"niska": 0, "srednia": 0, "wysoka": 0, "zrodlo": "konsensus / własna wycena — z datą"},
  "podsumowanie": "najwyżej 3 zdania",
  "zrodla": ["dokument, data, link"]${miekka ? ",\n" + miekka.pola : ""}${dane ? ",\n" + dane.pola : ""},
  "uwagi": "dodatkowe uwagi albo null"
}
\`\`\`

Przed wysłaniem sprawdź: (1) cała odpowiedź to JEDEN blok \`\`\`json, bez tekstu przed nim i po nim; (2) są wszystkie klucze z szablonu; (3) JSON przechodzi JSON.parse (bez przecinka przed } i ]); (4) komentarze, zastrzeżenia i dodatkowe uwagi są w polu "uwagi", nie poza JSON-em.`;
    }

    // lista Momentum USA: spółka ≥ 10 mld USD z betą z 5 lat < 2 (`bt` z momentum/metoda.beta_mies); brak bety = za krótka historia, odpada
    const DUZE_USA = Object.freeze({ mc: 1e10, beta: 2 });
    const duzaUSA = (w) => typeof w.mc === "number" && w.mc >= DUZE_USA.mc && typeof w.bt === "number" && w.bt < DUZE_USA.beta;

    const API = { DUZE_USA, duzaUSA, oczysc, DECYZJA, TEZA, SYGNALY, WAGA, DNI_WAZNOSCI, decyzja, teza, pewnosc, znajdzJSON, normalizuj, agreguj, scal, mediana, stan, fakty, prompt };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.PRZ = API;
})(typeof window !== "undefined" ? window : this);
