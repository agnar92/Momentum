/* Odpowiedź AI z kroku „Biznes”: wyciąga blok JSON z ocenami, o który prompt prosi na końcu odpowiedzi.
   Oceny AI są tylko podpowiedzią — o biznesie i ryzykach decyduje użytkownik (s. 249–251: „kluczowe będzie zrozumienie biznesu”). */
"use strict";
(function (root) {
    // pytania z kroku 5, które AI może ocenić (bez „rozumiem model” i „znam czynniki” — to ocena samego użytkownika)
    const PYT_AI = [
        ["rynek", "Rosnący, perspektywiczny rynek"],
        ["monopol", "Monopol lub oligopol"],
        ["ekspansja", "Ekspansja zagraniczna / daleki sufit"],
        ["powtarzalne", "Przychody powtarzalne"],
        ["fosa", "Przewaga konkurencyjna (fosa)"],
        ["pole", "Duże pole do rozwoju"],
        ["zarzad", "Zarząd spełnia obietnice"],
        ["niecykliczna", "Wyniki niezależne od cyklu"],
    ];
    const RYZ_AI = ["konkurent", "regulacje", "waluty", "wizerunek"];
    const PUNKT = { tak: 1, czesciowo: 0.5, nie: 0 };

    const bezOgonkow = (s) => String(s == null ? "" : s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l").trim();
    function ocena(v) {
        const s = bezOgonkow(v);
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

    /** Znajduje JSON z polem "oceny" (ostatni blok ```json albo surowy obiekt). Zwraca {dane, start, koniec} albo null. */
    function znajdzJSON(tekst) {
        const t = String(tekst || "");
        const kandydaci = [];
        const re = /```(?:json)?\s*([\s\S]*?)```/g;
        let m;
        while ((m = re.exec(t))) kandydaci.push({ s: m[1], start: m.index, koniec: m.index + m[0].length });
        for (let i = t.indexOf("{"); i >= 0; i = t.indexOf("{", i + 1)) {
            const o = obiektOd(t, i);
            if (o && o.includes("\"oceny\"")) { kandydaci.push({ s: o, start: i, koniec: i + o.length }); i += o.length - 1; }
        }
        for (const k of kandydaci.reverse()) {
            try {
                const d = JSON.parse(k.s.trim());
                if (d && typeof d === "object" && d.oceny) return { dane: d, start: k.start, koniec: k.koniec };
            } catch { /* to nie był poprawny JSON */ }
        }
        return null;
    }

    /** Ujednolica dane z JSON: oceny 8 pytań, ryzyka, segmenty, SWOT, KPI, obietnice zarządu, wzrost 3–5 lat. */
    function normalizuj(d) {
        const tab = (x) => Array.isArray(x) ? x : [];
        const txt = (x) => x == null ? "" : String(x);
        const oceny = {};
        PYT_AI.forEach(([k]) => {
            const o = (d.oceny || {})[k];
            if (o == null) return;
            const obj = typeof o === "object" ? o : { ocena: o };
            oceny[k] = { ocena: ocena(obj.ocena), uzasadnienie: txt(obj.uzasadnienie), pewnosc: bezOgonkow(obj.pewnosc) };
        });
        const ryzyka = {};
        RYZ_AI.forEach((k) => {
            const o = (d.ryzyka || {})[k];
            if (o == null) return;
            const obj = typeof o === "object" ? o : { ocena: o };
            ryzyka[k] = { ocena: ryzyko(obj.ocena), uzasadnienie: txt(obj.uzasadnienie) };
        });
        const segmenty = tab(d.segmenty).map((s) => ({ nazwa: txt(s.nazwa), udzial: Number(s.udzial_proc) })).filter((s) => s.nazwa && Number.isFinite(s.udzial) && s.udzial > 0);
        const sw = d.swot || {};
        const swot = { mocne: tab(sw.mocne).map(txt), slabe: tab(sw.slabe).map(txt), szanse: tab(sw.szanse).map(txt), zagrozenia: tab(sw.zagrozenia).map(txt) };
        const obietnice = tab(d.prognozy_zarzadu).map((p) => ({ data: txt(p.data), obietnica: txt(p.obietnica), wynik: bezOgonkow(p.czy_dowiezione) }))
            .map((p) => Object.assign(p, { wynik: /^tak/.test(p.wynik) ? "tak" : /^nie/.test(p.wynik) ? "nie" : "w_toku" })).filter((p) => p.obietnica);
        const w = d.wzrost_3_5_lat || {};
        const wzrost = { ocena: ocena(w.ocena), przychody: Number.isFinite(Number(w.przychody_proc_rocznie)) && w.przychody_proc_rocznie !== null ? Number(w.przychody_proc_rocznie) : null, uzasadnienie: txt(w.uzasadnienie) };
        return { oceny, ryzyka, segmenty, swot, kpi: tab(d.kpi).map(txt).filter(Boolean), obietnice, wzrost };
    }

    /** Ocena miękka AI: tak = 1, częściowo = ½, nie / nie wiem = 0, z pytań, na które AI odpowiedziało. */
    function punkty(n) {
        const lista = Object.values(n.oceny);
        return { suma: lista.reduce((a, o) => a + (PUNKT[o.ocena] || 0), 0), max: PYT_AI.length, ocenione: lista.length };
    }

    const SCHEMAT = `{
  "oceny": {
    "rynek": {"ocena": "tak | częściowo | nie | nie wiem", "uzasadnienie": "1–2 zdania z liczbami", "pewnosc": "wysoka | średnia | niska"},
    "monopol": {…}, "ekspansja": {…}, "powtarzalne": {…}, "fosa": {…}, "pole": {…}, "zarzad": {…}, "niecykliczna": {…}
  },
  "ryzyka": {
    "konkurent": {"ocena": "nie dotyczy | przejściowe | trwałe", "uzasadnienie": "…"},
    "regulacje": {…}, "waluty": {…}, "wizerunek": {…}
  },
  "segmenty": [{"nazwa": "…", "udzial_proc": 70}],
  "swot": {"mocne": ["…"], "slabe": ["…"], "szanse": ["…"], "zagrozenia": ["…"]},
  "kpi": ["…"],
  "prognozy_zarzadu": [{"data": "RRRR-MM", "obietnica": "…", "czy_dowiezione": "tak | nie | w toku"}],
  "wzrost_3_5_lat": {"ocena": "tak | częściowo | nie", "przychody_proc_rocznie": 12, "uzasadnienie": "…"}
}`;
    const OPIS_KLUCZY = "rynek = rynek rośnie i ma długoterminowe prognozy wzrostu; monopol = rdzeń biznesu to monopol lub oligopol; ekspansja = udana ekspansja zagraniczna lub daleki sufit na rodzimym rynku; powtarzalne = istotna część przychodów się powtarza; fosa = trwała przewaga konkurencyjna; pole = duże pole do rozwoju na lata; zarzad = zarząd dowozi ogłaszane cele; niecykliczna = wyniki NIE zależą głównie od cyklu koniunkturalnego (tak = niecykliczna)";
    const instrukcjaJSON = () => `Na samym końcu odpowiedzi dodaj blok \`\`\`json z podsumowaniem dokładnie w tym formacie (klucze bez zmian, ocena jednym ze słów podanych po „|”; segmenty = udział w przychodach w %):
${SCHEMAT}
Znaczenie kluczy w "oceny": ${OPIS_KLUCZY}. Jeśli czegoś nie wiesz, wpisz "nie wiem" — nie zgaduj.`;

    /** Stan analizy miękkiej spółki (wpis z localStorage, kw = koniec ostatniego kwartału w danych).
        Użytkownik, grudzień 2026: bez analizy miękkiej ocena jest niepotwierdzona; „ocena miękka resetuje się co kwartał,
        kiedy są konferencje zarządu” → po raporcie za kwartał nowszy niż ten, który był w danych przy zapisie, analiza jest nieaktualna.
        Zwraca {s: "brak" | "stara" | "ok", pk: {suma, max} | null, data}. */
    function stan(wpis, kw) {
        if (!wpis || !wpis.ai || !String(wpis.ai).trim()) return { s: "brak", pk: null, data: null };
        const z = znajdzJSON(wpis.ai), pk = z ? punkty(normalizuj(z.dane)) : null;
        const granica = wpis.ai_kw || wpis.ai_data || "";
        return { s: kw && granica && kw > granica ? "stara" : "ok", pk, data: wpis.ai_data || null };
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
        const tytul = d.o + (st.data ? ` (zapisana ${st.data})` : "") + (st.pk ? `; ocena miękka AI ${pk.trim()}` : "");
        return `<span class="miekka ${st.s}" title="${esc(tytul)}">${d.i} ${st.s === "ok" ? "AI" + pk : d.t}</span>`;
    }

    const API = { PYT_AI, RYZ_AI, PUNKT, znajdzJSON, normalizuj, punkty, instrukcjaJSON, ocena, ryzyko, stan, STAN, znacznik };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.AI = API;
})(typeof window !== "undefined" ? window : this);
