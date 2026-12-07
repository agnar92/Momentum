// Przegląd kwartalny (użytkownik, grudzień 2026: „max 30 min – 1 h raz w miesiącu lub na kwartał … co analizować najpierw … AI ma pomóc, coś
// zasugerować, ale finalne decyzje są moje”). Logika bez widoku (window.KW, testy tests/js/kwartal.test.js):
// - kolejka: portfel + krótka lista + ★ obserwowane, z powodem i kolejnością (najpierw portfel z sygnałem sprzedaży, potem zmiany, nowe raporty,
//   kandydaci bez analizy miękkiej; reszta „bez zmian — pomiń”) — liczona z twardych danych, bez AI;
// - sugestia metody (reguły z twardych danych, z powodem) i sugestia AI (głosy modeli z krótkiego promptu „co się zmieniło”, z rozbieżnością);
// - krótkie prompty paczkami: „co się zmieniło po raporcie” (3 spółki), pełna analiza miękka (2 spółki), „argumenty przeciw” (1 spółka) —
//   każdy mówi dokładnie, co oddać: JEDEN blok ```json;
// - Twoje decyzje z datą i stanem danych w chwili decyzji (fundamenta_decyzje_v1), odpowiedzi AI (fundamenta_kwartal_v1).
// Nic stąd nie zmienia werdyktu metody.
"use strict";
(function (root) {
    const AIx = root.AI || (typeof require === "function" ? require("./ai.js") : null);
    const ZADx = root.ZAD || (typeof require === "function" ? require("./zadanie.js") : null);
    const KEY_ODP = "fundamenta_kwartal_v1";    // {ID: [{model, data, kw, typ: "delta" | "przeciw", ai: "JSON"}]}
    const KEY_DEC = "fundamenta_decyzje_v1";    // {ID: [{data, decyzja, notatka, wd, et, cena, kw, sug_metoda, sug_ai}]}
    const PACZKA = { delta: 3, miekka: 2, przeciw: 1 };
    const MIEKKA_DNI = 365;
    // na jedną sesję (30–60 min): tyle paczek analizy miękkiej i kandydatów widać od razu, reszta zwinięta (najtańsza wycena pierwsza)
    const NA_RAZ = { miekka: 2, kandydaci: 8 };                     // pełna analiza miękka raz na rok (albo przy pierwszym przeglądzie kandydata)
    const WYCENA_KOL = ["bardzo_tanio", "atrakcyjnie", "odpowiednio", "raczej_drogo", "drogo"];
    const WYCENA_OK = new Set(["bardzo_tanio", "atrakcyjnie", "odpowiednio"]);
    const DECYZJE = {
        trzymaj: { t: "Trzymaj", k: "neutr" }, dokup: { t: "Dokup / kup", k: "dobry" }, sprzedaj: { t: "Sprzedaj", k: "zly" }, obserwuj: { t: "Obserwuj", k: "uwaga" },
    };
    const GRUPA = {
        1: "Portfel: sygnał sprzedaży", 2: "Portfel: zmiana werdyktu lub wyceny", 3: "Nowy raport kwartalny", 4: "Zmiana werdyktu lub wyceny",
        5: "Kandydaci z krótkiej listy", 6: "Obserwowane — pierwsza decyzja", 9: "Bez zmian — pomiń",
    };
    const SYG = ["nie_dowozi", "przewartosciowanie"];
    const SYG_T = { nie_dowozi: "3 z 4 ostatnich kwartałów: przychody lub EBIT r/r niżej (s. 259)", przewartosciowanie: "wycena wyprzedza wyniki o ≥ 3 lata nawet przy wzroście × 1,25" };
    const WD_T = { spelnia: "spełnia metodę", obserwuj: "do obserwacji", odrzuc: "odrzuć" };
    const WYC_T = { bardzo_tanio: "bardzo tanio", atrakcyjnie: "atrakcyjnie", odpowiednio: "odpowiednio", raczej_drogo: "raczej drogo", drogo: "drogo" };

    const czytaj = (st, k) => { try { return JSON.parse(st.getItem(k)) || {}; } catch { return {}; } };
    const pisz = (st, k, v) => { try { st.setItem(k, JSON.stringify(v)); } catch { /* tryb prywatny */ } };
    const dni = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
    const txt = (v) => v == null ? "" : typeof v === "string" ? v.trim() : typeof v === "number" ? String(v) : Array.isArray(v) ? v.map(txt).filter(Boolean).join("; ") : typeof v === "object" ? Object.values(v).map(txt).filter(Boolean).join(" — ") : "";
    const tab = (v) => Array.isArray(v) ? v : v == null || v === "" ? [] : [v];
    const bezPl = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l").trim();

    // ---- sugestia metody: reguły z twardych danych (z powodem) ----
    /** `w` = wiersz listy (lista.json / gpw.json) albo null, `pf` = czy w portfelu, `kl` = krótka lista, `miekka` = AI.stan(...).s. */
    function sugMetody(w, pf, miekka) {
        if (!w) return { k: "brak", t: "Brak danych", dl: "spółki nie ma w naszych danych — sprawdź ją w Analizie (raport z AI) albo na karcie" };
        const syg = SYG.filter((s, i) => (w.sz || [])[i] === "nie");
        const wyc = w.et ? WYC_T[w.et] || w.et : "brak wyceny";
        if (pf) {
            if (syg.length) return { k: "sprzedaj", t: "Rozważ sprzedaż", dl: "sygnał sprzedaży z książki: " + syg.map((s) => SYG_T[s]).join("; ") };
            if (w.wd === "odrzuc") return { k: "sprawdz", t: "Sprawdź tezę", dl: "metoda już nie przepuszcza spółki (odrzuć) — czy powód zakupu nadal jest aktualny?" };
            if (w.wd === "spelnia" && WYCENA_OK.has(w.et)) return { k: "dokup", t: "Można dokupić", dl: `spełnia metodę, wycena: ${wyc}, brak sygnałów sprzedaży` };
            return { k: "trzymaj", t: "Trzymaj", dl: `${WD_T[w.wd] || w.wd}, wycena: ${wyc}, brak sygnałów sprzedaży` };
        }
        if (w.kl) return miekka === "ok"
            ? { k: "kandydat", t: "Kandydat — zdecyduj", dl: `krótka lista (wszystkie warunki + rok po roku), wycena: ${wyc}; analiza miękka aktualna` }
            : { k: "kandydat", t: "Kandydat — zrób analizę miękką", dl: `krótka lista (wszystkie warunki + rok po roku), wycena: ${wyc}; brak aktualnej analizy miękkiej` };
        if (w.wd === "spelnia" && WYCENA_OK.has(w.et) && !syg.length) return { k: "kandydat", t: "Kandydat", dl: `spełnia metodę, wycena: ${wyc}` };
        return { k: "obserwuj", t: "Obserwuj", dl: `${WD_T[w.wd] || w.wd}, wycena: ${wyc}${syg.length ? ", sygnał sprzedaży" : ""}` };
    }

    // ---- odpowiedzi AI (krótki przegląd i „przeciw”) ----
    const KIER = { trzymaj: "trzymaj", dokup: "dokup", kup: "dokup", dokupic: "dokup", kupic: "dokup", sprzedaj: "sprzedaj", sprzedac: "sprzedaj", "sprzedaj czesc": "sprzedaj", obserwuj: "obserwuj", obserwowac: "obserwuj" };
    const TEZA = { dziala: "dziala", "dziala czesciowo": "slabnie", slabnie: "slabnie", zlamana: "zlamana", "brak tezy": "brak" };
    const kier = (v) => { const s = bezPl(v).replace(/[^a-z ]/g, "").trim(); return KIER[s] || KIER[s.split(" ")[0]] || ""; };
    /** Odpowiedź „co się zmieniło” jednej spółki → ujednolicony obiekt. */
    function normDelta(d) {
        if (!d || typeof d !== "object") return null;
        const p = d.prognozy && typeof d.prognozy === "object" ? d.prognozy : { kierunek: d.prognozy };
        const s = d.sugestia && typeof d.sugestia === "object" ? d.sugestia : { kierunek: d.sugestia };
        const t = d.teza && typeof d.teza === "object" ? d.teza : { stan: d.teza };
        return {
            okres: txt(d.okres),
            prog: { k: bezPl(p.kierunek).replace(/[^a-z ]/g, "").trim(), co: txt(p.co), zr: txt(p.zrodlo) },
            obiet: tab(d.obietnice).filter((o) => o && typeof o === "object").map((o) => ({ o: txt(o.obietnica), s: bezPl(o.dotrzymana), zr: txt(o.zrodlo) })).filter((o) => o.o),
            dobre: tab(d.nowe_dobre).map(txt).filter(Boolean), zle: tab(d.nowe_zle).map(txt).filter(Boolean),
            teza: { s: TEZA[bezPl(t.stan)] || "", dl: txt(t.dlaczego) },
            patrz: tab(d.na_co_patrzec).map((x) => x && typeof x === "object" ? { co: txt(x.co), kiedy: txt(x.kiedy) } : { co: txt(x), kiedy: "" }).filter((x) => x.co),
            sug: { k: kier(s.kierunek), dl: txt(s.dlaczego) },
            pew: bezPl(d.pewnosc), zr: tab(d.zrodla).map(txt).filter(Boolean),
        };
    }
    /** Odpowiedź „argumenty przeciw” jednej spółki. */
    function normPrzeciw(d) {
        if (!d || typeof d !== "object") return null;
        return {
            arg: tab(d.przeciw).filter((x) => x && typeof x === "object").map((x) => ({ a: txt(x.argument), dow: txt(x.dowod), zr: txt(x.zrodlo), waga: bezPl(x.waga) })).filter((x) => x.a),
            obali: txt(d.co_by_to_zmienilo), slabe: txt(d.najslabszy_punkt_tezy), zr: tab(d.zrodla).map(txt).filter(Boolean),
        };
    }
    const parsuj = (o) => { try { return JSON.parse(o.ai); } catch { return null; } };
    /** Odpowiedzi spółki danego typu, najnowsza na model: [{model, data, kw, n}]. */
    function odpowiedzi(st, idx, typ) {
        const l = (czytaj(st, KEY_ODP)[idx] || []).filter((o) => o.typ === typ);
        const m = new Map();
        l.forEach((o) => { const p = m.get(o.model); if (!p || String(o.data) >= String(p.data)) m.set(o.model, o); });
        return [...m.values()].map((o) => Object.assign({}, o, { n: typ === "przeciw" ? normPrzeciw(parsuj(o)) : normDelta(parsuj(o)) })).filter((o) => o.n);
    }
    /** Sugestia AI z głosów modeli: {k, n, glosy {kierunek: liczba}, zgoda, spor, dl: [[model, dlaczego]]} albo null. */
    function sugAI(lista) {
        const g = (lista || []).filter((x) => x.k);
        if (!g.length) return null;
        const glosy = {};
        g.forEach((x) => { glosy[x.k] = (glosy[x.k] || 0) + 1; });
        const naj = Object.entries(glosy).sort((a, b) => b[1] - a[1]);
        const remis = naj.length > 1 && naj[0][1] === naj[1][1];
        // remis → ostrożniej: sprzedaj > obserwuj > trzymaj > dokup
        const ostr = ["sprzedaj", "obserwuj", "trzymaj", "dokup"];
        const k = remis ? ostr.find((x) => naj.filter(([, v]) => v === naj[0][1]).some(([y]) => y === x)) : naj[0][0];
        return { k, n: g.length, glosy, zgoda: glosy[k] / g.length, spor: naj.length > 1, dl: g.map((x) => [x.model, x.dl]) };
    }
    /** Zapisuje odpowiedź (ten sam model, typ i kwartał zastępuje poprzednią). */
    function zapiszOdp(st, idx, typ, model, kw, data, obiekt) {
        const all = czytaj(st, KEY_ODP), m = String(model || "").trim() || "Model";
        all[idx] = (all[idx] || []).filter((o) => !(o.model === m && o.typ === typ && (o.kw || "") === (kw || ""))).concat([{ model: m, data, kw: kw || "", typ, ai: JSON.stringify(obiekt) }]);
        pisz(st, KEY_ODP, all);
    }
    function usunOdp(st, idx, typ, model) {
        const all = czytaj(st, KEY_ODP);
        if (!all[idx]) return;
        all[idx] = all[idx].filter((o) => !(o.typ === typ && o.model === model));
        if (!all[idx].length) delete all[idx];
        pisz(st, KEY_ODP, all);
    }

    // ---- Twoje decyzje ----
    const decyzje = (st, idx) => (czytaj(st, KEY_DEC)[idx] || []).slice().sort((a, b) => String(a.data).localeCompare(String(b.data)));
    /** Zapisuje decyzję ze stanem danych w tej chwili (ten sam dzień → zastępuje). */
    function zapiszDecyzje(st, idx, d) {
        const all = czytaj(st, KEY_DEC);
        all[idx] = (all[idx] || []).filter((x) => x.data !== d.data).concat([d]);
        pisz(st, KEY_DEC, all);
    }
    function usunDecyzje(st, idx, data) {
        const all = czytaj(st, KEY_DEC);
        if (!all[idx]) return;
        all[idx] = all[idx].filter((x) => x.data !== data);
        if (!all[idx].length) delete all[idx];
        pisz(st, KEY_DEC, all);
    }
    /** Stan danych do zapisania przy decyzji (porównanie „co się zmieniło od ostatniego przeglądu”). */
    const migawka = (w) => w ? { wd: w.wd || "", et: w.et || "", cena: w.cena ?? null, kw: w.kw || "", sz: (w.sz || []).slice(), r6: w.r6 ?? null } : {};
    /** Zmiany od ostatniej decyzji: [{co, bylo, jest, zle}] (zle = na gorsze). */
    function zmiany(dec, w) {
        if (!dec || !w) return [];
        const l = [];
        if (dec.wd && w.wd && dec.wd !== w.wd) {
            const r = { spelnia: 0, obserwuj: 1, odrzuc: 2 };
            l.push({ co: "Werdykt", bylo: WD_T[dec.wd] || dec.wd, jest: WD_T[w.wd] || w.wd, zle: r[w.wd] > r[dec.wd] });
        }
        if ((dec.et || "") !== (w.et || "") && (dec.et || w.et)) l.push({ co: "Wycena", bylo: WYC_T[dec.et] || "–", jest: WYC_T[w.et] || "–", zle: WYCENA_KOL.indexOf(w.et) > WYCENA_KOL.indexOf(dec.et) });
        SYG.forEach((s, i) => { const a = (dec.sz || [])[i], b = (w.sz || [])[i]; if (a !== undefined && b && a !== b && (a === "nie" || b === "nie")) l.push({ co: "Sygnał: " + (s === "nie_dowozi" ? "nie dowozi" : "przewartościowanie"), bylo: a === "nie" ? "tak" : "nie", jest: b === "nie" ? "tak" : "nie", zle: b === "nie" }); });
        if (dec.kw && w.kw && w.kw > dec.kw) l.push({ co: "Raport kwartalny", bylo: dec.kw, jest: w.kw, zle: false, nowy: true });
        if (dec.cena > 0 && w.cena > 0) l.push({ co: "Kurs", bylo: dec.cena, jest: w.cena, zm: w.cena / dec.cena - 1, zle: null });
        return l;
    }

    // ---- kolejka (bez AI) ----
    /** `wiersze` = {USA: [], GPW: []}, `pf` = pozycje portfela [{t, market}], `gw` = ★ ["USA:T"], `mk` = fundamenta_analiza_v1, `st` = localStorage,
        `dzis`. → [{id, t, rynek, w, pf, gw, kl, prio, grupa, powody[], sug, miekka {s, data}, dec (ostatnia), dec0 (ostatnia sprzed dziś), zrobione, delta[], potrzeba {delta, miekka}}] posortowane. */
    function kolejka(wiersze, pf, gw, mk, st, dzis) {
        const ids = new Map();
        const dodaj = (idx, cech) => ids.set(idx, Object.assign(ids.get(idx) || {}, cech));
        (pf || []).forEach((p) => dodaj((p.market || "USA") + ":" + p.t, { pf: true }));
        ["USA", "GPW"].forEach((rk) => (wiersze[rk] || []).filter((w) => w.kl).forEach((w) => dodaj(rk + ":" + w.t, { kl: true })));
        (gw || []).forEach((idx) => { if (/^(USA|GPW):/.test(idx)) dodaj(idx, { gw: true }); });
        const l = [...ids.entries()].map(([idx, c]) => {
            const [rk, t] = idx.split(":"), w = (wiersze[rk] || []).find((x) => x.t === t) || null;
            // pełna analiza miękka raz na rok (nie co kwartał — co kwartał wystarczy krótki przegląd „co się zmieniło”)
            const wpis = mk && mk[idx], s = AIx.stan(wpis, null);
            const miekka = { s: s.s === "ok" && s.data && dzis && dni(s.data, dzis) > MIEKKA_DNI ? "stara" : s.s, data: s.data, pk: s.pk };
            // powód w kolejce liczony od decyzji sprzed dzisiaj: spółka, o której zdecydowałeś dziś, zostaje na swoim miejscu (z ✓), a nie skacze do „bez zmian”
            const dl = decyzje(st, idx), dec = dl[dl.length - 1] || null, delta = odpowiedzi(st, idx, "delta");
            const przed = dl.filter((d) => !dzis || d.data < dzis), dec0 = przed[przed.length - 1] || null;
            const ostKw = (dec0 && dec0.kw) || "";
            const syg = w ? SYG.filter((x, i) => (w.sz || [])[i] === "nie") : [];
            const zm = zmiany(dec0, w).filter((z) => z.co === "Werdykt" || z.co === "Wycena" || z.co.startsWith("Sygnał"));
            const powody = [];
            let prio = 9;
            const ustaw = (p, txt) => { powody.push(txt); if (p < prio) prio = p; };
            if (c.pf && syg.length) ustaw(1, "sygnał sprzedaży: " + syg.map((x) => x === "nie_dowozi" ? "nie dowozi wyników" : "przewartościowanie").join(", "));
            if (zm.length) ustaw(c.pf ? 2 : 4, "od ostatniej decyzji: " + zm.map((z) => `${z.co.toLowerCase()} ${z.bylo} → ${z.jest}`).join(", "));
            if (w && w.kw && ostKw && w.kw > ostKw && (c.pf || c.gw || c.kl)) ustaw(3, `nowy raport kwartalny (${w.kw})`);
            if (c.pf && !dec0) ustaw(3, "pierwszy przegląd tej pozycji");
            if (c.pf && !w) ustaw(3, "spoza naszych danych");
            if (!c.pf && c.kl && !dec0) ustaw(5, miekka.s === "ok" ? "kandydat z krótkiej listy — brak Twojej decyzji" : "kandydat z krótkiej listy bez aktualnej analizy miękkiej");
            if (!c.pf && !c.kl && c.gw && !dec0) ustaw(6, "obserwowana — brak Twojej decyzji");
            if (prio === 9) powody.push(dec0 ? `bez zmian od ${dec0.data}` : "bez zmian");
            const potrzeba = {
                delta: prio <= 4 && (c.pf || !!dec0) && !!w,
                miekka: (c.pf || c.kl) && miekka.s !== "ok" && prio < 9,
            };
            return { id: idx, t, rynek: rk, w, pf: !!c.pf, gw: !!c.gw, kl: !!c.kl, prio, grupa: GRUPA[prio], powody, sug: sugMetody(w, c.pf, miekka.s),
                miekka, dec, dec0, zrobione: !!(dec && dzis && dec.data === dzis), delta, potrzeba };
        });
        const wyc = (x) => { const i = WYCENA_KOL.indexOf(x.w && x.w.et); return i < 0 ? 9 : i; };
        const st2 = (x) => x.w && x.w.cz > 0 && x.w.wz != null ? -(x.w.wz * 100 / x.w.cz) : 0;
        return l.sort((a, b) => a.prio - b.prio || wyc(a) - wyc(b) || st2(a) - st2(b) || a.id.localeCompare(b.id));
    }
    /** Paczki promptów: {delta: [[pozycje]], miekka: [[pozycje]]}. */
    function paczki(kol) {
        const kroj = (l, n) => { const o = []; for (let i = 0; i < l.length; i += n) o.push(l.slice(i, i + n)); return o; };
        return { delta: kroj(kol.filter((x) => x.potrzeba.delta), PACZKA.delta), miekka: kroj(kol.filter((x) => x.potrzeba.miekka), PACZKA.miekka) };
    }

    // ---- prompty: zawsze mówią dokładnie, co oddać ----
    const ZWROT = (nazwa) => `CO MASZ MI ODDAĆ: wyłącznie JEDEN blok kodu \`\`\`json z obiektem w formacie poniżej — bez tekstu przed ani po, bez podsumowań w zwykłym tekście. Jeśli odpowiedź byłaby za długa, skróć uzasadnienia, ale zachowaj wszystkie spółki i poprawny JSON (zamknięte nawiasy). Moja aplikacja wczyta ten blok sama (${nazwa}).`;
    const ZASADY_FAKTY = `Zasady:
- tylko fakty ze źródeł: raport kwartalny / roczny, komunikat wynikowy, prezentacja, transkrypcja konferencji zarządu (USA: SEC EDGAR 10-Q / 10-K / 8-K; GPW: raporty okresowe i ESPI); każdy fakt z datą i liczbą, każde źródło jako link;
- nie wiesz albo nie ma źródła → napisz "brak źródła", nie zgaduj;
- nie powtarzaj danych, które podaję niżej — oceniaj, co się zmieniło;
- nie podawaj wielkości pozycji, liczby akcji do kupna ani poziomów wyjścia — to moje decyzje.`;
    const DELTA_FORMAT = `{
  "typ": "przeglad_kwartalny",
  "model": "nazwa i wersja modelu",
  "data": "RRRR-MM-DD",
  "spolki": [
    {
      "ticker": "…", "rynek": "USA | GPW",
      "okres": "który raport ocenisz, np. Q3 2026, opublikowany RRRR-MM-DD",
      "prognozy": {"kierunek": "podniesione | obniżone | bez zmian | brak prognoz", "co": "jedno zdanie z liczbami: było → jest", "zrodlo": "link"},
      "obietnice": [{"obietnica": "co zarząd obiecał wcześniej", "dotrzymana": "tak | częściowo | nie | za wcześnie", "zrodlo": "link"}],
      "nowe_dobre": ["fakt z datą i liczbą"],
      "nowe_zle": ["fakt z datą i liczbą"],
      "teza": {"stan": "działa | słabnie | złamana | brak tezy", "dlaczego": "1–2 zdania"},
      "na_co_patrzec": [{"co": "konkretny wskaźnik albo zdarzenie", "kiedy": "RRRR-MM-DD"}],
      "sugestia": {"kierunek": "trzymaj | dokup | sprzedaj | obserwuj", "dlaczego": "1–2 zdania, najmocniejszy argument za i przeciw"},
      "pewnosc": "wysoka | średnia | niska",
      "zrodla": ["link"]
    }
  ]
}`;
    const fmt = (v, p) => v == null || !isFinite(v) ? "–" : (v * 100).toFixed(p ?? 0) + "%";
    /** Opis spółki do promptu z naszych twardych danych. `x` = pozycja kolejki, `k` = karta (opcjonalnie), `pf` = pozycja portfela (teza). */
    function opis(x, k, poz) {
        const w = x.w || {}, kw = k && k.metoda && (k.metoda.kwartaly || []).slice(-1)[0];
        const l = [`${x.t} (${x.rynek === "GPW" ? "GPW" : "USA"}) — ${w.n || (k && k.n) || x.t}${x.pf ? ", MAM w portfelu" : x.kl ? ", kandydat do kupna" : ", obserwuję"}`];
        if (w.wd) l.push(`  moja metoda: ${WD_T[w.wd]}, wycena ${WYC_T[w.et] || "brak"} (C/Z ${w.cz ? w.cz.toFixed(1) : "–"}, wzrost zysku ${fmt(w.wz)}), sygnały sprzedaży: ${SYG.filter((s, i) => (w.sz || [])[i] === "nie").map((s) => s === "nie_dowozi" ? "nie dowozi" : "przewartościowanie").join(", ") || "brak"}`);
        if (kw) l.push(`  ostatni kwartał w moich danych (${kw.kw}): przychody r/r ${fmt(kw.przychody_rr, 1)}, EBIT r/r ${fmt(kw.ebit_rr, 1)}`);
        if (w.r6 != null) l.push(`  kurs: ${w.cena ?? "–"}, 6 m ${fmt(w.r6)}, 12 m ${fmt(w.r1)}`);
        const d0 = x.dec0 !== undefined ? x.dec0 : x.dec;
        if (d0) l.push(`  mój ostatni przegląd: ${d0.data}, decyzja: ${(DECYZJE[d0.decyzja] || {}).t || d0.decyzja}${d0.notatka ? ` („${d0.notatka}”)` : ""}, ostatni kwartał wtedy: ${d0.kw || "–"}`);
        if (poz && poz.thesis) l.push(`  moja teza zakupu: „${String(poz.thesis).replace(/\s+/g, " ").slice(0, 400)}”`);
        return l.join("\n");
    }
    /** Prompt „co się zmieniło po raporcie” dla paczki (≤ 3 spółki). `spolki` = [{x, k, poz}]. */
    function promptDelta(spolki, dzis) {
        return `Jesteś analitykiem, który pomaga mi zrobić kwartalny przegląd spółek. Dziś jest ${dzis}. Nie podejmujesz decyzji — zbierasz fakty i sugerujesz kierunek; decyzja jest moja.

Dla KAŻDEJ spółki przeszukaj sieć i przeczytaj NAJNOWSZY raport kwartalny (i konferencję wynikową), który ukazał się po moim ostatnim przeglądzie. Odpowiedz krótko:
1. czy zarząd podniósł, obniżył czy utrzymał prognozy (było → jest);
2. czy dotrzymał wcześniejszych obietnic;
3. co nowego dobrego i złego (fakty, nie opinie);
4. czy coś podważa moją tezę (albo, gdy jej nie mam, powód, dla którego metoda wybrała spółkę);
5. na co patrzeć do następnego raportu (z datami);
6. Twoja sugestia: trzymaj / dokup / sprzedaj / obserwuj — z jednym argumentem za i jednym przeciw.

${ZASADY_FAKTY}

Spółki (moje twarde dane z raportów — nie przepisuj ich):
${spolki.map((s, i) => `${i + 1}. ${opis(s.x, s.k, s.poz)}`).join("\n")}

${ZWROT("pole „spolki” — jedna pozycja na spółkę, w tej samej kolejności")}

Format:
\`\`\`json
${DELTA_FORMAT}
\`\`\``;
    }
    /** Prompt pełnej analizy miękkiej dla paczki (≤ 2 spółki) — te same pytania co krok 5 karty; wynik trafia do analizy miękkiej. */
    function promptMiekka(spolki, dzis) {
        const c = AIx.czescMiekka();
        const pola = c.pola.replace(/^ {2}/, "").replace(/\n {2}/g, "\n      ");
        return `Jesteś doświadczonym analitykiem giełdowym. Dziś jest ${dzis}. Oceń ${spolki.length === 1 ? "spółkę" : `${spolki.length} spółki osobno`}. Interesuje mnie wyłącznie to, czego NIE ma w sprawozdaniach finansowych: rynek, pozycja konkurencyjna, przewaga, zarząd i jego obietnice, ryzyka, prognozy. Korzystaj z prezentacji wynikowych, konferencji i wywiadów zarządu, raportów branżowych i rzetelnych mediów — przeszukaj sieć dla każdej spółki osobno. Nie podejmujesz decyzji — oceniasz; decyzja jest moja.

${c.zasady}

${ZASADY_FAKTY}

Spółki (moje twarde dane — nie przepisuj ich):
${spolki.map((s, i) => `${i + 1}. ${opis(s.x, s.k, s.poz)}`).join("\n")}

${ZWROT("pole „spolki” — jedna pozycja na spółkę, z polem „oceny”")}

Format:
\`\`\`json
{
  "typ": "analiza_miekka",
  "model": "nazwa i wersja modelu",
  "data": "RRRR-MM-DD",
  "spolki": [
    {
      "ticker": "…", "rynek": "USA | GPW",
      ${pola}
    }
  ]
}
\`\`\``;
    }
    /** Prompt „argumenty przeciw” (adwokat diabła) dla jednej spółki. */
    function promptPrzeciw(s, dzis) {
        return `Dziś jest ${dzis}. Zagraj adwokata diabła: podaj NAJMOCNIEJSZE argumenty przeciw ${s.x.pf ? "dalszemu trzymaniu" : "kupnu"} tej spółki — takie, które poważny sceptyk postawiłby na komitecie inwestycyjnym. Nie łagodź ich i nie równoważ argumentami za (te już znam). Każdy argument oprzyj na fakcie z datą i źródłem (raport, komunikat, dane branżowe); bez źródła napisz "brak źródła". Na koniec: co musiałoby się stać, żeby te argumenty przestały obowiązywać, i który punkt mojej tezy jest najsłabszy. Nie podawaj wielkości pozycji ani poziomów wyjścia.

Spółka (moje twarde dane):
${opis(s.x, s.k, s.poz)}

${ZWROT("pole „spolki” z jedną pozycją")}

Format:
\`\`\`json
{
  "typ": "przeciw",
  "model": "nazwa i wersja modelu",
  "data": "RRRR-MM-DD",
  "spolki": [
    {
      "ticker": "${s.x.t}", "rynek": "${s.x.rynek}",
      "przeciw": [{"argument": "jedno zdanie", "dowod": "liczba / fakt z datą", "zrodlo": "link", "waga": "duża | średnia | mała"}],
      "najslabszy_punkt_tezy": "1–2 zdania",
      "co_by_to_zmienilo": "1–2 zdania",
      "zrodla": ["link"]
    }
  ]
}
\`\`\``;
    }

    // ---- wczytanie odpowiedzi ----
    const rozbierz = (t) => { const s = String(t || "").toUpperCase().trim(), m = s.match(/^(.+)\.(US|WA|PL)$/); return m ? [m[1], m[2] === "US" ? "USA" : "GPW"] : [s, ""]; };
    /** Tekst odpowiedzi (jeden lub kilka bloków / plików) → {model, data, wpisy: [{id, typ: "delta" | "przeciw" | "miekka", obiekt}], obce, blad}.
        `pula` = ID spółek, do których można przypisać odpowiedź. */
    function wczytaj(tekst, pula) {
        const ob = ZADx.obiekty(tekst);
        if (!ob.length) return { wpisy: [], obce: [], blad: ZADx.diagnoza(tekst) };
        const model = String(ob.map((d) => d.model).find(Boolean) || "").trim(), data = String(ob.map((d) => d.data).find((x) => /^\d{4}-\d{2}-\d{2}/.test(x || "")) || "").slice(0, 10);
        const wpisy = [], obce = [];
        ob.forEach((d) => (d.spolki || []).forEach((s) => {
            const [t, rSuf] = rozbierz(s.ticker || s.symbol), rr = String(s.rynek || "").toUpperCase().trim(), rynek = rr === "GPW" || rr === "USA" ? rr : rSuf;
            const kand = (pula || []).filter((x) => x.split(":")[1] === t && (!rynek || x.split(":")[0] === rynek));
            if (kand.length !== 1) { obce.push(t || "?"); return; }
            const typ = s.oceny || s.kurs_vs_fundamenty ? "miekka" : s.przeciw ? "przeciw" : s.sugestia || s.teza || s.prognozy ? "delta" : "";
            if (!typ) { obce.push(t + " (bez znanych pól)"); return; }
            wpisy.push({ id: kand[0], typ, obiekt: Object.assign({ model: s.model || d.model || model }, s) });
        }));
        return { model, data, wpisy, obce, blad: wpisy.length ? "" : obce.length ? `Odpowiedź nie pasuje do spółek z przeglądu: ${obce.join(", ")}.` : "W odpowiedzi nie ma spółek (pole „spolki”)." };
    }

    // ---- dziennik: Twoje decyzje i sugestie z przeglądu (DZ) ----
    /** Wpisy do fundamenta_dziennik_v1 z decyzji i sugestii AI przeglądu. */
    function dziennik(st) {
        const l = [], dec = czytaj(st, KEY_DEC), odp = czytaj(st, KEY_ODP);
        Object.entries(dec).forEach(([idx, d]) => (d || []).forEach((x) => { if (x.data && x.decyzja) l.push({ id: idx, model: "ja", data: x.data, zr: "ja", ai10: null, obs: "", pot: null, miejsce: null, decyzja: x.decyzja }); }));
        Object.keys(odp).forEach((idx) => odpowiedzi(st, idx, "delta").forEach((o) => { if (o.data && o.n.sug.k) l.push({ id: idx, model: o.model, data: o.data, zr: "kwartal", ai10: null, obs: "", pot: null, miejsce: null, decyzja: o.n.sug.k }); }));
        return l;
    }

    const API = { KEY_ODP, KEY_DEC, PACZKA, MIEKKA_DNI, NA_RAZ, DECYZJE, GRUPA, SYG_T, WD_T, WYC_T, sugMetody, normDelta, normPrzeciw, odpowiedzi, sugAI, zapiszOdp, usunOdp,
        decyzje, zapiszDecyzje, usunDecyzje, migawka, zmiany, kolejka, paczki, opis, promptDelta, promptMiekka, promptPrzeciw, wczytaj, dziennik };
    if (typeof module !== "undefined" && module.exports) module.exports = API;
    else root.KW = API;
})(typeof window !== "undefined" ? window : this);
