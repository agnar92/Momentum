// Skaner (krok 1): cztery warunki jak w książce, lejek, tabela spółek. Progi można zmienić (zapis w przeglądarce).
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, kwota, num, pill, WYCENA, PROGI } = M;
    const KEY_PROGI = "fundamenta_progi_v4", KEY_OBS = "fundamenta_obserwowane_v3", KEY_SORT = "fundamenta_sort_v4", KEY_WD = "fundamenta_filtr_wd_v2";   // v2: USA domyślnie krótka lista jakości (grudzień 2026)
    const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
    const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* prywatny tryb */ } };
    const params = new URLSearchParams(location.search);
    let rynek = (params.get("r") || load("fundamenta_rynek", "GPW")).toUpperCase() === "USA" ? "USA" : "GPW";
    let rows = [], rowsAI = [], obs = load(KEY_OBS, []), sort = load(KEY_SORT, { k: "pk", d: 1 });
    // progi percentyli oceny jakości USA — przed pierwszym przeliczeniem karty z AI (SILNIK.ocena)
    const indeksy = Promise.all([fetch("data/indeksy.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).catch(() => ({})), SILNIK.wczytajProgiJakosci()]).then(([ix]) => ix);
    // spółki spoza naszej listy z raportem z AI (zakładka Analiza): wiersze z karty zbudowanej z liczb przepisanych przez AI
    function wierszeAI(ix) {
        const prz = load("fundamenta_przeglad_v1", {}), nazwy = {};
        load("fundamenta_przeglad_obs_v1", []).forEach((o) => { nazwy[(o.market || "USA") + ":" + o.t] = o.n; });
        const mamy = new Set(rows.map((r) => r.t));
        return Object.keys(prz).filter((id) => id.startsWith(rynek + ":") && !mamy.has(id.slice(rynek.length + 1))).map((id) => {
            const t = id.slice(rynek.length + 1), k = RAPORT.zOdpowiedzi(prz[id].odp, { t, rynek, n: nazwy[id] || t, indeksy: ix }, PRZ.znajdzJSON);
            if (!k) return null;
            const r = SILNIK.wierszListy(k, k.metoda), q = (k.hist.q || []).map((x) => x[0]).sort();
            r.kw = q[q.length - 1] || null; r.ai = true;
            przelicz(r); r.kl = false;
            return r;
        }).filter(Boolean);
    }

    // karty z brakami uzupełnionymi z AI na karcie spółki (fundamenta_uzupelnienia_v1): wiersz liczony od nowa tym samym kodem metody
    function uzupelnijWiersze(ix) {
        const uz = load("fundamenta_uzupelnienia_v1", {}), r0 = rynek;
        const ids = Object.keys(uz).filter((id) => id.startsWith(rynek + ":") && (uz[id].odp || []).length);
        return Promise.all(ids.map((id) => {
            const t = id.slice(rynek.length + 1), r = rows.find((x) => x.t === t);
            if (!r) return null;
            return fetch((rynek === "GPW" ? "data/gpw/spolki/" : "data/spolki/") + encodeURIComponent(t) + ".json", { cache: "no-cache" }).then((x) => x.ok ? x.json() : null).then((k) => {
                if (!k || !k.metoda || r0 !== rynek) return;
                const k2 = RAPORT.uzupelnij(k, rynek, uz[id].odp, ix, k.metoda.rynek_r1);
                if (k2 === k || !(k2.uzupelnienia_ai || {}).wpisane.length) return;
                Object.assign(r, SILNIK.wierszListy(k2, k2.metoda), { uz: true, w0: null });
                przelicz(r);
            }).catch(() => {});
        })).then(() => { if (r0 === rynek && ids.length) { oznacz(); render(); } });
    }

    const progi = () => Object.assign({}, PROGI[rynek], (load(KEY_PROGI, {})[rynek]) || {});
    const WARUNKI = [
        { k: "przychody", n: "Przychody na akcję 5Y CAGR", proc: true },
        { k: "ebit", n: "EBIT na akcję 5Y CAGR", proc: true },
        { k: "kapitalizacja", n: "Kapitalizacja", mln: true },
        { k: "lata_wyplat", n: "Lata z dywidendą", lata: true },
    ];
    const wartosc = (r, k) => ({ przychody: r.rev, ebit: r.ebit, kapitalizacja: r.mc, lata_wyplat: r.wyp })[k];

    // wycena od prognozy zysku z rekomendacji, skorygowanej o zarząd, zebranej przez AI na karcie (krok 5) — tak liczy autor (s. 244–246); oba rynki
    // (użytkownik: „dla USA tak samo … nie ufaj trochę analitykom”). Bez niej zostają dane: zysk z 4 kwartałów i wzrost z historii (oba rynki; C/Z z Yahoo usunięte w grudniu 2026).
    let analizy = load("fundamenta_analiza_v1", {});
    function wycenaZAI(r) {
        if (!r.w0) r.w0 = { cz: r.cz, wz: r.wz, et: r.et, sz: r.sz, sp: r.sp };
        Object.assign(r, r.w0, { wAI: false });
        if (r.ai) return;
        const p = AI.prognozaWyceny(analizy[rynek + ":" + r.t], r.mc && r.cena ? r.mc / r.cena : null);
        if (!p || !r.mc) return;
        const zysk = p.zysk != null ? p.zysk : r.w0.cz > 0 ? r.mc / r.w0.cz : null, wz = p.wzrost != null ? p.wzrost : r.w0.wz;
        const w = M.wycena(r.mc, zysk, wz, r.cena);
        if (!w) return;
        Object.assign(r, { cz: w.cz, wz: w.wzrost, et: w.etykieta, wAI: true });
        if (Array.isArray(r.w0.sz) && !Array.isArray(r.jk)) {   // USA: przewartościowanie z oczekiwanego zwrotu, nie z C/Z
            r.sz = r.w0.sz.slice(); r.sz[1] = w.wyprzedza_lat == null ? "brak" : w.wyprzedza_lat >= M.LATA_WYPRZEDZENIA ? "nie" : "ok";
            r.sp = r.sz.filter((x) => x === "nie").length;
        }
    }

    // status skanera wg progów użytkownika; werdykt tą samą regułą co momentum/metoda.py
    function przelicz(r) {
        wycenaZAI(r);
        const p = progi();
        r.skU = WARUNKI.map((w) => { const v = wartosc(r, w.k); return v == null ? "brak" : v >= p[w.k] ? "ok" : "nie"; });
        const skOk = r.skU.filter((s) => s === "ok").length, reg = [r.h[0], r.h[1]];
        r.wdU = Array.isArray(r.jk) ? SILNIK.werdyktUsa(r.skU, r.jp, r.jw, p.jakosc ?? SILNIK.JAKOSC_SPELNIA)   // USA: jakość ≥ progu + warunki + typ; flagi tylko informacja
            : skOk === 4 && reg[0] === "ok" && reg[1] === "ok" && r.h[3] !== "nie" ? "spelnia"
            : skOk >= 3 && !reg.includes("nie") && !reg.includes("brak") ? "obserwuj" : "odrzuc";
        r.klW = M.krotka(r, r.wdU, p.zwrot);
        r.pk = M.punkty(r, r.skU, r.klW);
        r.st = r.cz > 0 && r.wz != null ? r.wz * 100 / r.cz : null;   // wzrost zysku ÷ C/Z — im wyżej, tym lepsza okazja (s. 246)
    }
    // krótka lista: wszystkie warunki; z kilku klas akcji tej samej spółki (GOOGL / GOOG) zostaje największa
    function oznacz() {
        const byly = new Set();
        [...rows].sort((a, b) => (b.mc || 0) - (a.mc || 0)).forEach((r) => {
            // USA: czerwona flaga potwierdzona przez AI („groźne” w wyjaśnieniu flag) wyklucza z krótkiej listy; sama flaga — nie
            r.fp = Array.isArray(r.jk) && (r.jf || []).length > 0 && AI.flagaPotwierdzona(AI.dane(analizy[rynek + ":" + r.t]), r.jf);
            r.kl = !r.fp && Object.values(r.klW).every(Boolean) && !byly.has(r.n);
            if (r.kl) byly.add(r.n);
        });
    }

    function warunkiHTML() {
        const p = progi(), wal = PROGI[rynek].waluta;
        $("warunki").innerHTML = WARUNKI.map((w) => {
            const v = p[w.k], pokaz = w.proc ? +(v * 100).toFixed(2) : w.mln ? +(v / 1e6).toFixed(0) : v;
            const jedn = w.proc ? "%" : w.mln ? "mln " + (wal === "USD" ? "USD" : "zł") : "lat";
            const nazwa = w.k === "lata_wyplat" && rynek === "USA" ? "Lata z dywidendą lub skupem" : w.n;
            return `<div class="warunek"><small>${esc(nazwa)}</small><div class="wej">≥ <input type="number" step="${w.proc ? 0.5 : 1}" min="0" data-w="${w.k}" value="${pokaz}" aria-label="${esc(nazwa)}"> <span class="jedn">${jedn}</span></div></div>`;
        }).join("") + (rynek === "USA" ? `<div class="warunek"><small>Jakość (percentyl USA)</small><div class="wej">≥ <input type="number" step="1" min="0" max="100" data-w="jakosc" value="${p.jakosc}" aria-label="Próg jakości"> <span class="jedn">/ 100</span></div></div>
            <div class="warunek"><small>Oczekiwany zwrot (krótka lista)</small><div class="wej">≥ <input type="number" step="0.5" min="0" data-w="zwrot" value="${+((p.zwrot ?? 0.10) * 100).toFixed(2)}" aria-label="Próg oczekiwanego zwrotu"> <span class="jedn">%</span></div></div>` : "");
        const zm = JSON.stringify(load(KEY_PROGI, {})[rynek] || {}) !== "{}";
        $("progi-opis").innerHTML = (rynek === "GPW"
            ? "Progi GPW dokładnie jak w książce (skaner MyFund, s. 226–228)."
            : `USA: jakościowa = Jakość ≥ ${p.jakosc} i warunki jakości; krótka lista wymaga oczekiwanego zwrotu ≥ ${num((p.zwrot ?? 0.10) * 100, 1)} % rocznie. Czerwone flagi (⚑) wyjaśnia AI — potwierdzona wyklucza z krótkiej listy.`)
            + (zm ? ' <button id="reset" class="male" style="padding:3px 10px">Przywróć domyślne progi</button>' : "");
        if ($("reset")) $("reset").onclick = () => { const all = load(KEY_PROGI, {}); delete all[rynek]; save(KEY_PROGI, all); start(); };
        $("warunki").querySelectorAll("input").forEach((inp) => inp.addEventListener("change", () => {
            const w = WARUNKI.find((x) => x.k === inp.dataset.w) || { k: inp.dataset.w, proc: inp.dataset.w === "zwrot" }, all = load(KEY_PROGI, {}), x = +inp.value;
            all[rynek] = Object.assign({}, all[rynek], { [w.k]: w.proc ? x / 100 : w.mln ? x * 1e6 : x });
            save(KEY_PROGI, all); rows.forEach(przelicz); oznacz(); warunkiHTML(); render();
        }));
    }

    // kafelki lejków: kliknięcie filtruje tabelę do spółek z danego etapu (KAFLE[id] = {n, f})
    let KAFLE = {}, kafel = null;
    // użytkownik, grudzień 2026: „za dużo kafelków … zostaw tylko istotne z punktu fundamentalnego” — jeden rząd: kolejne etapy metody z książki
    // (skaner → regularny wzrost → spełnia metodę → krótka lista) + spełnia metodę ∧ Smith (jakość: ROCE ≥ 25 % ×5, przychody 5/5, OCF ≥ EBIT po podatku; tylko USA)
    // i skaner wzrostowy autora (domyślna lista USA). Szczegółowe kroki krótkiej listy są w ramce „Krótka lista” na karcie spółki.
    const STALE = { "k-0": "", "k-3": "spelnia", "k-4": "krotka", "k-sz": "szeroki" };
    function lejek() {
        const wyb = kafel || Object.keys(STALE).find((k) => STALE[k] === $("wd").value);
        const etap = (id, n, opis, f, z) => {
            KAFLE[id] = { n, f };
            const ile = rows.filter(f).length;
            return `<button type="button" class="etap${id === wyb ? " wyb" : ""}" data-kafel="${id}" aria-pressed="${id === wyb}" title="${esc(opis)} — kliknij, aby pokazać w tabeli"><b>${ile}</b><span>${esc(n)}</span><div class="pasek"><i style="width:${z ? ile / z * 100 : 0}%"></i></div></button>`;
        };
        KAFLE = {};
        const n = rows.length, skaner = (r) => r.skU.every((x) => x === "ok");
        if (rynek === "USA") {
            const pj = progi().jakosc ?? SILNIK.JAKOSC_SPELNIA, jak = (r) => r.jp >= pj;
            $("lejek").innerHTML = etap("k-0", "Wszystkie spółki", "cała lista", () => true, n)
                + etap("k-j", `Jakość ≥ ${pj}`, `górne ~${100 - pj} % USA: rentowność, trwałość, wzrost, jakość zysków, bezpieczeństwo, alokacja`, jak, n)
                + etap("k-3", "Jakościowa", "+ ROIC ≥ 8 % trwale (≥ 80 % lat) i zysk oraz przychody na akcję rosną", (r) => r.wdU === "spelnia", n)
                + etap("k-4", "Krótka lista", "jakościowa, dowozi wyniki, oczekiwany zwrot ≥ progu, bez czerwonej flagi potwierdzonej przez AI", (r) => r.kl, n)
                + etap("k-p", "Potwierdzona", "krótka lista + Twoja teza (analiza miękka)", (r) => r.kl && r.potw, n);
            return;
        }
        let h = etap("k-0", "Wszystkie spółki", "cała lista", () => true, n)
            + etap("k-1", "Skaner 4 z 4", "przychody i EBIT na akcję rosną, kapitalizacja, " + (rynek === "USA" ? "wypłaty (dywidenda lub skup)" : "dywidenda") + " przez lata (krok 1)", skaner, n)
            + etap("k-2", "+ regularny wzrost", "przychody i EBIT rosną w ≥ 4 z 5 lat (krok 2)", (r) => skaner(r) && r.h[0] === "ok" && r.h[1] === "ok", n)
            + etap("k-3", "Spełnia metodę", "skaner 4/4 + regularny wzrost + kurs bez długiego spadku", (r) => r.wdU === "spelnia", n)
            + etap("k-4", "Krótka lista", "spełnia metodę + rosnąca marża, zobowiązania < 2× kapitał, płynność > 1, dowozi wyniki, wycena nie wyprzedza wartości o lata", (r) => r.kl, n);
        $("lejek").innerHTML = h;
    }

    function wybierzKafel(id) {
        if (id in STALE) { kafel = null; $("wd").value = STALE[id]; save(KEY_WD, STALE[id]); }
        else {
            kafel = id;
            let o = $("wd").querySelector("option[data-kafel]");
            if (!o) { o = document.createElement("option"); o.dataset.kafel = "1"; $("wd").appendChild(o); }
            o.value = "kafel"; o.textContent = "Kafelek: " + KAFLE[id].n;
            $("wd").value = "kafel";
        }
        if (id === "k-4") { sort = { k: "pk", d: 1 }; save(KEY_SORT, sort); }
        render();
    }

    const SILA_TEZY = 0.75;   // mocna teza: ≥ 75 % punktów analizy miękkiej (Twoje ✓, a bez decyzji — propozycja AI)
    const ORD = { spelnia: 0, obserwuj: 1, odrzuc: 2 }, ORD_ET = { bardzo_tanio: 0, atrakcyjnie: 1, odpowiednio: 2, raczej_drogo: 3, drogo: 4 };
    function klucz(r, k) {
        if (k === "wd") return [ORD[r.wdU], -(r.rev ?? -9)];
        if (k === "et") return Array.isArray(r.jk) ? [-(r.oz ?? -9)] : [ORD_ET[r.et] ?? 9, -(r.st ?? -9)];
        // od najlepszej: najwięcej spełnionych warunków, przy remisie tańsza wycena, potem wzrost ÷ C/Z
        if (k === "pk") return [-r.pk, ORD_ET[r.et] ?? 9, -(r.st ?? -9)];
        if (k === "st") return [r.st == null ? Infinity : -r.st];
        if (k === "h") return [-r.h.slice(0, Array.isArray(r.jk) ? 2 : 4).filter((s) => s === "ok").length];
        if (k === "wyp" && Array.isArray(r.jk)) return [(r.jf || []).length, -(r.jp ?? -1)];   // USA: najpierw bez flag, potem jakość
        if (k === "n") return [r.n || r.t];
        const v = r[k];
        return [v == null ? Infinity : -v];
    }

    // dodatkowe filtry (zawężają listę z kafelka / listy rozwijanej, razem = AND)
    const KEY_DOD = "fundamenta_filtr_dod", DODATKI = { smith: (r) => r.sm === 1, roce: (r) => r.rc === 1, prog: (r) => progiAI(r) };
    // prognozy AI do skanera wzrostowego USA: EPS 2 l ≥ 7 %, przychody 2 l ≥ 5 %, EPS 5 l ≥ 7 % (średniorocznie; brak prognozy = nie przechodzi)
    function progiAI(r) {
        const p = AI.prognozaWpisu(analizy[rynek + ":" + r.t]);
        return !!p && p.wzrost2 >= 7 && p.przychody2 >= 5 && (p.wzrost5 ?? p.wzrost) >= 7;
    }
    let dod = load(KEY_DOD, []);
    if (!Array.isArray(dod)) dod = [];
    const dodOk = (r) => dod.every((k) => !DODATKI[k] || DODATKI[k](r));
    const LIMIT_WIERSZY = 150;
    let limitWierszy = LIMIT_WIERSZY, ostatniKlucz = "";
    function render() {
        document.querySelectorAll(".th-pk").forEach((th) => { th.textContent = rynek === "USA" ? "Jakość" : "Warunki"; });
        document.querySelectorAll(".th-wyp").forEach((th) => { th.textContent = rynek === "USA" ? "Filary · flagi" : "Lata z dywidendą"; });
        document.querySelectorAll(".th-h").forEach((th) => { th.textContent = rynek === "USA" ? "Regularność" : "Historia"; });
        // wyszukiwanie szuka we WSZYSTKICH spółkach — kafelek, werdykt, sektor, indeks i „obserwowane” nie zawężają wyników (użytkownik, grudzień 2026:
        // „jak wpisuję MU, a mam krótką listę, to mi nie wyszukuje”)
        const q = $("q").value.trim().toLowerCase(), szukam = !!q;
        const wd = szukam ? "" : $("wd").value, sek = szukam ? "" : $("sektor").value, ind = szukam ? "" : $("ind").value, tylkoObs = !szukam && $("obs").checked;
        const kluczFiltra = [q, wd, kafel, sek, ind, tylkoObs, dod.join(), sort.k, sort.d, rynek].join("|");
        if (kluczFiltra !== ostatniKlucz) { ostatniKlucz = kluczFiltra; limitWierszy = LIMIT_WIERSZY; }
        let v = rows.filter((r) => (!q || (r.n + " " + r.t).toLowerCase().includes(q))
            && (!wd || (wd === "kafel" ? (KAFLE[kafel] ? KAFLE[kafel].f(r) : true) : wd === "krotka" ? r.kl : wd === "szeroki" ? r.sws === 1 : wd === "dobre" ? r.wdU !== "odrzuc" : r.wdU === wd))
            && (szukam || dodOk(r))
            && (!sek || r.s === sek) && (!ind || r.ind === ind) && (!tylkoObs || obs.includes(rynek + ":" + r.t)));
        // przy wyszukiwaniu najpierw dokładny ticker, potem ticker od wpisanych liter, potem nazwa od nich, potem reszta
        const trafienie = (r) => { const t = r.t.toLowerCase(); return t === q ? 0 : t.startsWith(q) ? 1 : r.n.toLowerCase().startsWith(q) ? 2 : 3; };
        v.sort((a, b) => {
            if (szukam) { const d = trafienie(a) - trafienie(b); if (d) return d; }
            const ka = klucz(a, sort.k), kb = klucz(b, sort.k);
            for (let i = 0; i < ka.length; i++) { if (ka[i] < kb[i]) return -sort.d; if (ka[i] > kb[i]) return sort.d; }
            return (b.mc || 0) - (a.mc || 0);
        });
        const wal = PROGI[rynek].waluta;
        const kom = (s, wartoscTxt) => `<span class="${s === "ok" ? "plus" : s === "nie" ? "minus" : "mut"}">${wartoscTxt}</span>`;
        const analizy = load("fundamenta_analiza_v1", {});
        // użytkownik, grudzień 2026: „zrób dwie osobne listy: potwierdzone po AI i niepotwierdzone … wybrać najlepsze z sumarycznych punktów
        // fundamentalnych + AI” → potwierdzone = aktualna analiza miękka (z tego kwartału); ranking = warunki metody + ocena miękka (AI + Twoje decyzje)
        const wiersz = (r, potw) => {
            const w = { t: M.werdyktTekst(r.wdU, rynek) }, et = r.et ? WYCENA[r.et] : null, id = rynek + ":" + r.t;
            return `<tr data-t="${esc(r.t)}">
              <td class="c-gw"><button class="gw ${obs.includes(id) ? "" : "off"}" data-obs="${esc(id)}" aria-label="Obserwuj ${esc(r.t)}">★</button>${potw && r.potw ? `<button class="gw arch" data-arch="${esc(id)}" title="Do archiwum — znika z rankingu, analiza zostaje (możesz ją przywrócić)" aria-label="Archiwizuj ${esc(r.t)}">🗄</button>` : ""}</td>
              <td class="firma c-firma"><b>${esc(r.n)}</b>${r.ai ? ' <span class="ai-zn">dane z AI</span>' : ""}${r.uz ? ' <span class="ai-zn" title="Brakujące liczby uzupełnione z AI na karcie spółki — metoda policzona od nowa">uzup. z AI</span>' : ""}${M.podwojenie(r, r.wdU) ? ` <span class="znacznik-kl" title="Smith: ROCE ≥ 25 % przez 5 lat, przychody rosną 5 lat, OCF ≥ zysk operacyjny po podatku. Nie zmienia werdyktu.">🚀 Smith</span>` : ""}${r.kl ? ' <span class="znacznik-kl" title="Krótka lista: spełnia metodę, przychody rosły 5 z 5 lat, rośnie marża, wycena co najmniej odpowiednia, bez sygnału sprzedaży">krótka lista</span>' : ""}<small>${esc(r.t)} · ${esc(r.s || "")}${r.ind ? " · " + esc(r.ind) : ""}</small></td>
              <td class="c-wd">${M.werdyktPill(r.wdU, r.ai || r.uz, w.t)}${r.wdU === "spelnia" && Array.isArray(r.jk) && r.skU[0] !== "ok" ? ' <span class="ai-zn" title="Przychody na akcję rosną wolniej niż 10 % rocznie">stabilna</span>' : ""}${r.wdU !== "odrzuc" ? "<br>" + AI.znacznik(AI.stan(analizy[id], r.kw, pilnuj(r)), esc) : ""}${AI.znacznikRyzyk(AI.ryzykaWpisu(analizy[id]), esc)}${analizy[id] && analizy[id].ai ? AI.znacznikSugestii(AI.sugestia(AI.dane(analizy[id])), esc) : ""}</td>
              ${potw ? `<td class="n" data-l="Razem" title="Warunki metody + ocena miękka" style="white-space:nowrap"><b>${num(r.razem, r.razem % 1 ? 1 : 0)}</b><small class="mut"> / ${M.PUNKTY_MAX + AI.PYT_DECYZJE.length}</small></td>
              <td class="n" data-l="Ocena miękka" title="Ocena miękka: ${rynek === "USA" ? "pytania o tezę" : "pytania kroku 5"} — Twoje decyzje i odpowiedzi AI">${num(r.ms.suma, r.ms.suma % 1 ? 1 : 0)}<small class="mut"> / ${r.ms.max}</small>${r.czeka ? `<br><small class="mut">${r.czeka} do decyzji</small>` : ""}</td>` : ""}
              ${Array.isArray(r.jk) ? `<td class="n" data-l="Jakość" title="Jakość: percentyl w USA (6 filarów z literatury)"><b>${M.ok(r.jp) ? num(r.jp, 0) : "–"}</b><small class="mut"> / 100</small></td>`
                : `<td class="n" data-l="Warunki" title="Spełnione warunki metody: skaner, historia, przychody rok po roku, sprawozdania, brak sygnałów sprzedaży — wynik przeskalowany do 28"><b>${num(r.pk, r.pk % 1 ? 1 : 0)}</b><small class="mut"> / ${M.PUNKTY_MAX}</small></td>`}
              <td class="n" data-l="Przychody 5Y">${WY.mini(r.wr, "var(--s1)")}<br>${kom(r.skU[0], pct(r.rev))}</td>
              <td class="n" data-l="EBIT 5Y">${WY.mini(r.we, "var(--s2)")}<br>${kom(r.skU[1], pct(r.ebit))}</td>
              ${Array.isArray(r.jk) ? `<td data-l="Filary">${M.filaryHTML(r.jk, r.jf)}</td>` : `<td class="n" data-l="Lata dywidendy">${kom(r.skU[3], r.wyp == null ? "–" : r.wyp)}</td>`}
              <td class="n" data-l="Kapitalizacja">${kom(r.skU[2], kwota(r.mc, wal))}</td>
              <td data-l="Historia"><span class="kropki" title="przychody · EBIT · dźwignia · kurs">${r.h.slice(0, Array.isArray(r.jk) ? 2 : 4).map((s) => `<i class="${s}"></i>`).join("")}</span></td>
              <td class="n" data-l="C/Z">${r.cz ? num(r.cz, 1) : "–"}</td>
              <td data-l="Wycena">${Array.isArray(r.jk) ? (M.ok(r.oz) ? `<b class="${r.oz >= (progi().zwrot ?? 0.10) ? "plus" : "minus"}" title="Oczekiwany roczny zwrot: stopa FCF + wzrost + zmiana mnożnika">${pct(r.oz, 1)}</b><br><small class="mut">oczekiwany zwrot</small>` : '<span class="mut">–</span>') : `${et ? pill(WYCENA, r.et, et.k2 || et.t) + `<br><small class="mut" title="Wzrost zysku (%) ÷ C/Z — 1 = wycena odpowiednia, im wyżej, tym taniej (s. 246)">wzrost ÷ C/Z ${num(r.st, 2)}</small>${r.wAI ? '<br><span class="ai-zn" title="C/Z od prognozy zysku z rekomendacji zebranej przez AI na karcie spółki (krok 5) — tak liczy autor (s. 244–246)">prognoza z AI</span>' : ""}` : '<span class="mut">–</span>'}`}</td>
              <td class="n" data-l="Sprzedaż">${r.sp ? `<span class="ostrz" title="Sygnały sprzedaży">⚠ ${r.sp}</span>` : '<span class="mut">–</span>'}</td>
              <td class="n ${M.ok(r.r6) ? (r.r6 >= 0 ? "plus" : "minus") : ""}" data-l="Kurs 6 m">${M.ok(r.r6) ? M.pct(r.r6, 0) : '<span class="mut">–</span>'}</td>
            </tr>`;
        };
        // użytkownik, grudzień 2026: potwierdzone w trzech sekcjach — kandydaci (mocna teza + rozsądna wycena), świetne, ale drogie (czekamy na przecenę), reszta
        const sekcja = (r, w) => {
            const rz = AI.ryzykaWpisu(w), n = AI.dane(w), sug = AI.sugestia(n), sila = AI.silaTezy(w);
            const mocna = r.wdU === "spelnia" && !rz.trwale.length && !(Array.isArray(r.jk) && AI.flagaPotwierdzona(n, r.jf))
                && sila != null && sila >= SILA_TEZY && !(sug && sug.s === "slaba");
            if (!mocna) return "reszta";
            const tanio = Array.isArray(r.jk) ? M.ok(r.oz) && r.oz >= (progi().zwrot ?? 0.10) : ["bardzo_tanio", "atrakcyjnie", "odpowiednio"].includes(r.et);
            return tanio && !r.sp ? "kup" : "drogie";
        };
        // „do odświeżenia” po nowym kwartale tylko na krótkiej liście i w portfelu (audyt, grudzień 2026) — reszta zostaje potwierdzona
        const pf = new Set((load("fundamenta_portfel", { pozycje: [] }).pozycje || []).map((p) => (p.market || "USA") + ":" + p.t));
        const pilnuj = (r) => !!r.kl || (rynek === "GPW" && r.wdU === "spelnia") || pf.has(rynek + ":" + r.t);
        // stan analizy miękkiej liczony dla wszystkich spółek (lista potwierdzonych pomija filtr werdyktu — to spółki, które już przeanalizowałeś)
        rows.forEach((r) => {
            const st = AI.stan(analizy[rynek + ":" + r.t], r.kw, pilnuj(r));
            r.arch = !!(analizy[rynek + ":" + r.t] || {}).archiwum;
            r.potw = st.s === "ok" && !!st.pk && !r.arch;
            r.ms = st.pk || { suma: 0, max: AI.PYT_DECYZJE.length };
            r.czeka = st.czeka;
            r.razem = r.pk + r.ms.suma;
        });
        const potw = rows.filter((r) => r.potw && (!q || (r.n + " " + r.t).toLowerCase().includes(q)) && (!sek || r.s === sek) && (!ind || r.ind === ind)
            && (!tylkoObs || obs.includes(rynek + ":" + r.t)))
            .sort((a, b) => b.razem - a.razem || (ORD_ET[a.et] ?? 9) - (ORD_ET[b.et] ?? 9) || (b.st ?? -9) - (a.st ?? -9));
        rowsAI.forEach((r) => { const st = AI.stan(analizy[rynek + ":" + r.t], r.kw); r.ms = st.pk || { suma: 0, max: AI.PYT_DECYZJE.length }; r.czeka = st.czeka; r.razem = r.pk + r.ms.suma; });
        const spoza = rowsAI.filter((r) => (!q || (r.n + " " + r.t).toLowerCase().includes(q)) && (!tylkoObs || obs.includes(rynek + ":" + r.t)))
            .sort((a, b) => b.razem - a.razem || (ORD_ET[a.et] ?? 9) - (ORD_ET[b.et] ?? 9));
        $("spoza").hidden = !spoza.length;
        $("lista-spoza").innerHTML = spoza.map((r) => wiersz(r, true)).join("");
        $("potw").hidden = !potw.length;
        const grupy = { kup: [], drogie: [], reszta: [] };
        potw.forEach((r) => grupy[sekcja(r, analizy[rynek + ":" + r.t])].push(r));
        Object.entries(grupy).forEach(([g, l]) => { $("sek-" + g).hidden = !l.length; $("lista-" + g).innerHTML = l.map((r) => wiersz(r, true)).join(""); });
        porownanie(potw, analizy);
        prognozyListy();
        zbiorczyListy();
        v = v.filter((r) => !r.potw && (szukam || !r.arch));
        // archiwum analiz (użytkownik, grudzień 2026: „jak usunąć przeanalizowaną spółkę … Allegro … archiwizowania lepiej, żebym mógł wrócić”)
        const arch = rows.filter((r) => r.arch && (!q || (r.n + " " + r.t).toLowerCase().includes(q))).sort((a, b) => String(analizy[rynek + ":" + b.t].archiwum).localeCompare(String(analizy[rynek + ":" + a.t].archiwum)));
        $("archiwum").hidden = !arch.length;
        $("niepotw-h").hidden = !potw.length && !arch.length;
        $("arch-ile").textContent = arch.length ? `— ${arch.length} ${arch.length === 1 ? "spółka" : "spółek"}` : "";
        $("lista-arch").innerHTML = arch.map((r) => { const id = rynek + ":" + r.t, w = { t: M.werdyktTekst(r.wdU, rynek) }; return `<tr data-t="${esc(r.t)}">
              <td class="firma c-firma"><b>${esc(r.n)}</b><small>${esc(r.t)} · ${esc(r.s || "")}</small></td>
              <td class="c-wd">${M.werdyktPill(r.wdU, r.ai || r.uz, w.t)}</td>
              <td class="n" data-l="Warunki"><b>${num(r.pk, r.pk % 1 ? 1 : 0)}</b><small class="mut"> / ${M.PUNKTY_MAX}</small></td>
              <td class="n" data-l="Ocena miękka">${num(r.ms.suma, r.ms.suma % 1 ? 1 : 0)}<small class="mut"> / ${r.ms.max}</small></td>
              <td data-l="W archiwum od">${esc(analizy[id].archiwum)}</td>
              <td class="c-szer"><button data-przywroc="${esc(id)}">↩ Przywróć</button> <button class="link" data-usun-an="${esc(id)}">Usuń analizę</button></td></tr>`; }).join("");
        $("ile").textContent = (szukam ? `Szukam „${$("q").value.trim()}” we wszystkich spółkach (filtry pominięte): ` : "") + (potw.length ? potw.length + " potwierdzonych · " : "") + v.length + " niepotwierdzonych z " + rows.length + " spółek";
        const wOpt = $("wd").selectedOptions[0];
        $("filtr-akt").textContent = "— teraz: " + (wOpt ? wOpt.textContent : "wszystkie") + (dod.length && !szukam ? " + " + dod.map((k) => ({ smith: "Smith", roce: "ROCE ≥ 25 % ×5" })[k]).join(" + ") : "") + (szukam ? " (wyszukiwanie pomija filtry)" : "");
        // długa lista (np. „Wszystkie spółki” = ~2000 wierszy) mrozi telefon — pokazujemy porcję, resztę na żądanie
        const widoczne = v.slice(0, limitWierszy), wiecej = $("wiecej");
        if (wiecej) { wiecej.hidden = v.length <= widoczne.length; wiecej.textContent = `Pokaż kolejne ${Math.min(LIMIT_WIERSZY, v.length - widoczne.length)} (jeszcze ${v.length - widoczne.length})`; }
        $("lista").innerHTML = widoczne.map((r) => wiersz(r, false)).join("") || '<tr><td colspan="13" class="mut">Brak spółek dla wybranych filtrów.</td></tr>';
        document.querySelectorAll("th[data-sort]").forEach((th) => { th.textContent = th.textContent.replace(/ [▲▼]$/, "") + (th.dataset.sort === sort.k ? (sort.d === 1 ? " ▼" : " ▲") : ""); });
        lejek();
        // kolejność spółek widocznych w tabelach (od góry) → strzałki ← → na karcie spółki
        const wid = [...document.querySelectorAll("#lista-spoza tr[data-t], #lista-kup tr[data-t], #lista-drogie tr[data-t], #lista-reszta tr[data-t], #lista tr[data-t]")].map((tr) => tr.dataset.t);
        save(KEY_NAW, { rynek, nazwa: szukam ? `wyniki wyszukiwania „${$("q").value.trim()}”` : (wOpt ? wOpt.textContent : "wszystkie spółki"), t: wid });
        zmiany(pf);
    }

    // „Co się zmieniło od ostatniej wizyty” — migawka w przeglądarce (fundamenta_migawka_v1 {rynek: {zapisano, dane, kl, sp, syg}}): krótka lista,
    // „spełnia metodę” i sygnały sprzedaży spółek, które Cię dotyczą (spełniające, obserwowane, w portfelu). Migawkę odświeża przycisk „Przejrzałem”.
    const KEY_NAW = "fundamenta_nawigacja_v1", KEY_MIG = "fundamenta_migawka_v1";
    function migawka(pf) {
        const moje = (r) => r.wdU === "spelnia" || r.kl || obs.includes(rynek + ":" + r.t) || pf.has(rynek + ":" + r.t);
        return { zapisano: new Date().toISOString().slice(0, 10), dane: $("asof").textContent, kl: rows.filter((r) => r.kl).map((r) => r.t).sort(),
            sp: rows.filter((r) => r.wdU === "spelnia").map((r) => r.t).sort(), syg: rows.filter((r) => r.sp && moje(r)).map((r) => r.t).sort() };
    }
    function zmiany(pf) {
        const box = $("zmiany");
        if (!rows.length || $("asof").textContent === "–") { box.hidden = true; return; }
        const all = load(KEY_MIG, {}), teraz = migawka(pf), byla = all[rynek];
        if (!byla) { all[rynek] = teraz; save(KEY_MIG, all); box.hidden = true; return; }
        const nowe = (a, b) => a.filter((t) => !b.includes(t)), mamy = new Set(rows.map((r) => r.t));
        const grupy = [["Weszły na krótką listę", nowe(teraz.kl, byla.kl), "plus"], ["Wypadły z krótkiej listy", nowe(byla.kl, teraz.kl), "minus"],
            ["Nowy sygnał sprzedaży", nowe(teraz.syg, byla.syg), "minus"], ["Zaczęły spełniać metodę", nowe(teraz.sp, byla.sp), "plus"],
            ["Przestały spełniać metodę", nowe(byla.sp, teraz.sp), "minus"]].filter((g) => g[1].length);
        if (!grupy.length) { box.hidden = true; return; }
        const link = (t) => mamy.has(t) ? `<a href="spolka.html?t=${encodeURIComponent(t)}&r=${rynek.toLowerCase()}">${esc(t)}</a>` : `<span class="mut">${esc(t)}</span>`;
        box.hidden = false;
        box.innerHTML = `<div class="zmiany-nag"><b>Co się zmieniło od ostatniej wizyty</b> <small class="mut">— względem stanu z ${esc(byla.zapisano)} (dane z ${esc(byla.dane || "–")}); liczone z Twoimi progami i prognozami AI</small>
          <button id="zm-ok" class="male">Przejrzałem — schowaj</button></div>`
            + grupy.map(([n, l, k]) => `<div class="zmiany-gr"><span class="${k}">${k === "plus" ? "▲" : "▼"} ${esc(n)} (${l.length}):</span> ${l.slice(0, 40).map(link).join(", ")}${l.length > 40 ? " …" : ""}</div>`).join("");
        $("zm-ok").onclick = () => { const a = load(KEY_MIG, {}); a[rynek] = migawka(pf); save(KEY_MIG, a); box.hidden = true; };
    }

    const adres = () => history.replaceState(null, "", "?r=" + rynek.toLowerCase() + location.hash);

    // skaner awaryjny z AI usunięty (użytkownik, grudzień 2026: „usuń tę alternatywę AI do skanowania … nie działała”) — sprzątamy jego dane
    ["fundamenta_awaryjny_v1", "fundamenta_tryb_skanera"].forEach((k) => { try { localStorage.removeItem(k); } catch { /* prywatny tryb */ } });

    function start() {
        AI.ustawRynek(rynek);
        save("fundamenta_rynek", rynek);
        document.querySelectorAll(".przelacznik [data-r]").forEach((b) => b.classList.toggle("akt", b.dataset.r === rynek));
        $("ind").hidden = rynek !== "GPW";
        $("q").placeholder = rynek === "USA" ? "Szukaj spółki, np. MSFT…" : "Szukaj spółki, np. Synektik…";
        $("err").hidden = true;
        warunkiHTML(); ustawWd();
        fetch(rynek === "GPW" ? "data/gpw.json" : "data/lista.json", { cache: "no-cache" }).then((r) => { if (!r.ok) throw Error("HTTP " + r.status); return r.json(); }).then((d) => {
            analizy = load("fundamenta_analiza_v1", {});
            rows = (d.rows || []).filter((r) => r.wd); rows.forEach(przelicz); oznacz();
            return indeksy.then((ix) => { try { rowsAI = wierszeAI(ix); } catch { rowsAI = []; } return d; });
        }).then((d) => {
            $("asof").textContent = d.generated_at || "–";
            $("sektor").innerHTML = '<option value="">Wszystkie sektory</option>' + [...new Set(rows.map((r) => r.s).filter(Boolean))].sort().map((x) => `<option>${esc(x)}</option>`).join("");
            render();
            indeksy.then(uzupelnijWiersze);
        }).catch((e) => { rows = []; render(); $("err").hidden = false; $("err").textContent = "Nie udało się wczytać danych: " + e.message + ". Uruchom workflow „Dane spółek”."; });
    }

    // wspólny prompt prognoz zysku dla kandydatów krótkiej listy (użytkownik, grudzień 2026: „Finviz zaczyna blokować dużo rzeczy” → prognozy z AI,
    // skorygowane o zarząd). Kandydaci = warunki krótkiej listy niezależne od wyceny; paczki po PACZKA spółek; odpowiedź → ai_prog każdej spółki.
    const PACZKA = 15, DNI_PROG = 92;
    let progKand = [];
    // kolejność paczek niezależna od prognoz z AI (krótka lista i punkty policzone z wyceny bez AI, w0) — zapisanie paczki nie tasuje pozostałych
    const bezAI = (r) => r.w0 ? Object.assign({}, r, { et: r.w0.et, sp: r.w0.sp, sz: r.w0.sz }) : r;
    const klBezAI = (r) => M.naKrotkiej(bezAI(r), r.wdU) ? 1 : 0;
    const pkBezAI = (r) => M.punkty(bezAI(r), r.skU, r.klW);
    function kandydaciPrognoz() {
        const dzis = Date.now(), pomin = $("prog-pomin").checked;
        const kand = rows.filter((r) => r.klW.spelnia && r.klW.dzwignia && r.klW.dlug && r.klW.plynnosc && r.klW.dowozi);
        // jedna klasa akcji na spółkę (GOOG / GOOGL — ta sama prognoza zysku): zostaje większa kapitalizacja, jak na krótkiej liście
        return kand.filter((r) => !kand.some((x) => x !== r && x.n === r.n && ((x.mc || 0) > (r.mc || 0) || ((x.mc || 0) === (r.mc || 0) && x.t < r.t))))
            .filter((r) => {
                if (!pomin) return true;
                const w = analizy[rynek + ":" + r.t], p = AI.prognozaWpisu(w);
                if (p && p.data && (dzis - Date.parse(p.data)) / 864e5 <= DNI_PROG) return false;
                // aktualna analiza miękka (z tego kwartału) z prognozą zysku — prognoza już jest, nie pytamy drugi raz
                const a = w && AI.stan(w, r.kw).s === "ok" ? AI.dane(w) : null;
                return !(a && a.prognoza && (a.prognoza.zysk != null || a.prognoza.wzrost != null));
            })
            .map((r) => [r, klBezAI(r), pkBezAI(r)])
            .sort((a, b) => b[1] - a[1] || b[2] - a[2] || (a[0].t < b[0].t ? -1 : a[0].t > b[0].t ? 1 : 0))
            .map((x) => x[0]);
    }
    function prognozyListy() {
        progKand = kandydaciPrognoz();
        const n = Math.ceil(progKand.length / PACZKA), sel = $("prog-paczka"), byla = +sel.value || 0;
        sel.innerHTML = Array.from({ length: n }, (_, i) => `<option value="${i}">${i + 1} z ${n}</option>`).join("");
        sel.value = String(Math.min(byla, Math.max(0, n - 1)));
        const i = +sel.value || 0, paczka = progKand.slice(i * PACZKA, (i + 1) * PACZKA);
        $("prog-ile").textContent = `${progKand.length} spółek${n > 1 ? `, w tej paczce ${paczka.length}` : ""}`;
        const zr = ["zysk z ostatnich 4 kwartałów — brak prognozy", "z historii przychodów i EBIT"];
        $("prog-prompt").textContent = paczka.length ? AI.promptPrognozy(paczka.map((r) => ({ t: r.t, n: r.n, s: r.s, ind: r.ind, mc: r.mc,
            zysk: r.w0 && r.w0.cz > 0 ? r.mc / r.w0.cz : null, zysk_zr: zr[0], wz: r.w0 ? r.w0.wz : null, wz_zr: zr[1] })), rynek, new Date().toISOString().slice(0, 10))
            : "Wszyscy kandydaci mają świeżą prognozę (z ostatnich 3 miesięcy lub z aktualnej analizy miękkiej) — odznacz „pomiń”, aby odświeżyć.";
        const zAI = rows.filter((r) => r.wAI).length;
        $("prog-stan").innerHTML = zAI ? `<span class="ai-zn">prognoza z AI: ${zAI}</span>` : "";
    }
    $("prog-pomin").addEventListener("change", prognozyListy);
    $("prog-paczka").addEventListener("change", prognozyListy);
    $("prog-kopiuj").addEventListener("click", () => {
        const b = $("prog-kopiuj"), t = $("prog-prompt").textContent;
        const zaznacz = () => { const r = document.createRange(); r.selectNodeContents($("prog-prompt")); const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); b.textContent = "Zaznaczono — skopiuj"; };
        (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { b.textContent = "Skopiowano ✓"; setTimeout(() => { b.textContent = "Kopiuj prompt"; }, 1500); }).catch(zaznacz);
    });
    $("prog-zapisz").addEventListener("click", () => {
        const tekst = $("prog-odp").value, wszyscy = rows.map((r) => r.t);
        const w = AI.rozdzielPrognozy(tekst, wszyscy);
        if (!w || !w.spolki.length) { $("prog-wynik").innerHTML = '<span class="minus">Nie znalazłem JSON-a z polem „spolki” i prognozami spółek z listy. Dopisz w rozmowie z AI: „zwróć tylko JSON w formacie z promptu”.</span>'; return; }
        const model = $("prog-model").value.trim() || w.model || "Model", dzis = new Date().toISOString().slice(0, 10);
        const all = load("fundamenta_analiza_v1", {});
        w.spolki.forEach((x) => { const r = rows.find((y) => y.t.toUpperCase() === x.t), id = rynek + ":" + r.t; all[id] = AI.dodajPrognoze(all[id], x.tekst, model, r.kw || "", dzis); });
        save("fundamenta_analiza_v1", all); analizy = all;
        const paczka = new Set(progKand.slice((+$("prog-paczka").value || 0) * PACZKA, ((+$("prog-paczka").value || 0) + 1) * PACZKA).map((r) => r.t.toUpperCase()));
        const brak = [...paczka].filter((t) => !w.spolki.some((x) => x.t === t));
        rows.forEach(przelicz); oznacz(); render();
        $("prog-odp").value = "";
        $("prog-wynik").innerHTML = `Zapisano prognozy ${w.spolki.length} spółek (${esc(model)}).${brak.length ? ` Bez odpowiedzi: ${esc(brak.join(", "))}.` : ""}${w.obce.length ? ` Pominięte spoza listy: ${esc(w.obce.join(", "))}.` : ""}`;
    });

    // prompt zbiorczy dla krótkiej listy: analiza miękka + brakujące liczby (użytkownik, grudzień 2026). Paczki po PACZKA_ZB spółek; odpowiedź →
    // analiza miękka w karcie (AI.dodajOdpowiedz, decyzje zostają Twoje) + uzupełnienia liczb (fundamenta_uzupelnienia_v1).
    const PACZKA_ZB = 5, KEY_UZ = "fundamenta_uzupelnienia_v1";
    const kartyZb = {};       // "USA:T" → Promise<karta | null>
    let zbKand = [], zbNr = 0;
    // USA: krótka lista; GPW: spółki spełniające metodę (użytkownik, grudzień 2026: „dla GPW analiza miękka dla spełnia metodę … USA bez zmian”)
    const wZb = (r) => rynek === "GPW" ? r.wdU === "spelnia" : !!r.kl, nazwaZb = () => rynek === "GPW" ? "spełniających metodę" : "z krótkiej listy";
    const kartaZb = (t) => {
        const k = rynek + ":" + t;
        if (!kartyZb[k]) kartyZb[k] = fetch((rynek === "GPW" ? "data/gpw/spolki/" : "data/spolki/") + encodeURIComponent(t) + ".json").then((x) => x.ok ? x.json() : null).catch(() => null);
        return kartyZb[k];
    };
    function opisZb(r) {
        const f = (v) => v == null ? null : Math.round(v * 1000) / 10 + "%";
        return [`werdykt: ${M.werdyktTekst(r.wdU, rynek)}`, Array.isArray(r.jk) ? (M.ok(r.jp) ? `jakość ${Math.round(r.jp)}/100` : null) : r.pk != null ? `warunki ${r.pk}/${M.PUNKTY_MAX}` : null, f(r.rev) ? `przychody na akcję CAGR 5 l ${f(r.rev)}` : null, f(r.ebit) ? `EBIT na akcję CAGR 5 l ${f(r.ebit)}` : null,
            f(r.r1) ? `kurs 12 m ${f(r.r1)}` : null, r.et && WYCENA[r.et] ? `wycena ${WYCENA[r.et].t}` : null].filter(Boolean).join("; ");
    }
    function zbKandydaci() {
        const pomin = $("zb-pomin").checked;
        const kl = rows.filter(wZb).slice().sort((a, b) => b.pk - a.pk || (a.t < b.t ? -1 : 1));
        // bez filtra „pomiń” wszystkie; z filtrem — tylko spółki bez aktualnej analizy miękkiej (braki danych sprawdzimy dopiero po pobraniu karty)
        // … oraz spółki USA, których czerwone flagi czekają na wyjaśnienie AI (analiza sprzed tej zmiany mogła o nie nie pytać)
        const czeka = (r) => (r.jf || []).length > 0 && Object.values(AI.flagiJakosci(AI.dane(analizy[rynek + ":" + r.t]), r.jf)).includes("czeka");
        return pomin ? kl.filter((r) => AI.stan(analizy[rynek + ":" + r.t], r.kw, true).s !== "ok" || czeka(r)) : kl;
    }
    function zbiorczyListy() {
        $("zb-tyt").textContent = rynek === "GPW" ? "Analiza miękka i brakujące dane dla spółek spełniających metodę" : "Analiza miękka i brakujące dane dla krótkiej listy";
        zbKand = zbKandydaci();
        const n = Math.ceil(zbKand.length / PACZKA_ZB), sel = $("zb-paczka"), byla = +sel.value || 0;
        sel.innerHTML = Array.from({ length: n }, (_, i) => `<option value="${i}">${i + 1} z ${n}</option>`).join("");
        sel.value = String(Math.min(byla, Math.max(0, n - 1)));
        zbNr = +sel.value || 0;
        const paczka = zbKand.slice(zbNr * PACZKA_ZB, (zbNr + 1) * PACZKA_ZB), dzis = new Date().toISOString().slice(0, 10), nr = ++zbLicznik;
        $("zb-ile").textContent = `${zbKand.length} spółek ${nazwaZb()}${n > 1 ? `, w tej paczce ${paczka.length}` : ""}`;
        const ok = rows.filter((r) => wZb(r) && AI.stan(analizy[rynek + ":" + r.t], r.kw, true).s === "ok").length, kl = rows.filter(wZb).length;
        $("zb-stan").innerHTML = kl ? `<span class="ai-zn">analiza miękka: ${ok} z ${kl}</span>` : "";
        if (!paczka.length) { $("zb-prompt").textContent = kl ? `Wszystkie spółki ${nazwaZb()} mają aktualną analizę miękką — odznacz „pomiń”, aby zapytać ponownie.` : (rynek === "GPW" ? "Brak spółek spełniających metodę." : "Krótka lista jest pusta."); return; }
        $("zb-prompt").textContent = "Pobieram dane spółek…";
        Promise.all(paczka.map((r) => kartaZb(r.t))).then((karty) => {
            if (nr !== zbLicznik) return;                       // w międzyczasie przebudowano listę
            const uz = load(KEY_UZ, {});
            const sp = paczka.map((r, i) => {
                const k = karty[i], odp = ((uz[rynek + ":" + r.t] || {}).odp || []);
                let braki = "";
                if (k && k.hist) {
                    const f = (v) => v == null ? "BRAK" : String(Math.round(v / 1e5) / 10);
                    // po wklejeniu uzupełnień luki znikają z karty uzupełnionej, więc pytamy tylko o to, co dalej puste
                    const k2 = odp.length ? RAPORT.uzupelnij(k, rynek, odp, {}, (k.metoda || {}).rynek_r1) : k, b2 = RAPORT.braki(k2);
                    if (b2.puste.length || b2.wczesniej) {
                        braki = b2.lata.map((x) => `     ${x[0]}: ${RAPORT.UZUP.map(([i2, , n]) => `${n} ${f(x[i2])}`).join(", ")}`).join("\n")
                            + (b2.wczesniej ? `\n     + ${b2.wczesniej} ${b2.wczesniej === 1 ? "rok" : "lat"} obrotowych PRZED ${b2.pierwszy ? b2.pierwszy.slice(0, 10) : "pierwszym rokiem"} (najstarszy pierwszy) — wszystkie pola` : "");
                    }
                }
                // USA: czerwone flagi z liczbami — AI rozstrzyga, czy mają uzasadnienie („groźne” = flaga potwierdzona)
                const flagi = rynek === "USA" && k ? M.flagiJakosciTekst((k.metoda || {}).jakosc) : [];
                return { t: r.t, n: r.n, s: r.s, ind: r.ind, mc: r.mc, opis: opisZb(r), braki, flagi };
            });
            const flagaCzeka = (x, i) => x.flagi.length && Object.values(AI.flagiJakosci(AI.dane(analizy[rynek + ":" + x.t]), paczka[i].jf)).some((s) => s === "czeka");
            const pozostale = $("zb-pomin").checked ? sp.filter((x, i) => AI.stan(analizy[rynek + ":" + x.t], paczka[i].kw, true).s !== "ok" || x.braki || flagaCzeka(x, i)) : sp;
            $("zb-prompt").textContent = AI.promptKrotka(pozostale.length ? pozostale : sp, rynek, dzis, RAPORT.definicje(rynek, {}));
        });
    }
    let zbLicznik = 0;
    $("zb-pomin").addEventListener("change", zbiorczyListy);
    $("zb-paczka").addEventListener("change", zbiorczyListy);
    $("zb-kopiuj").addEventListener("click", () => {
        const b = $("zb-kopiuj"), t = $("zb-prompt").textContent;
        const zaznacz = () => { const r = document.createRange(); r.selectNodeContents($("zb-prompt")); const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); b.textContent = "Zaznaczono — skopiuj"; };
        (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { b.textContent = "Skopiowano ✓"; setTimeout(() => { b.textContent = "Kopiuj prompt"; }, 1500); }).catch(zaznacz);
    });
    $("zb-zapisz").addEventListener("click", () => {
        const tekst = $("zb-odp").value, wszyscy = rows.map((r) => r.t);
        const w = AI.rozdzielKrotka(tekst, wszyscy);
        if (!w || !w.spolki.length) { $("zb-wynik").innerHTML = '<span class="minus">Nie znalazłem JSON-a z polem „spolki”, w którym są analizy spółek z listy. Dopisz w rozmowie z AI: „zwróć tylko JSON w formacie z promptu”.</span>'; return; }
        const model = $("zb-model").value.trim() || w.model || "Model", dzis = new Date().toISOString().slice(0, 10);
        const all = load("fundamenta_analiza_v1", {}), uz = load(KEY_UZ, {});
        let ile = 0, ileD = 0;
        w.spolki.forEach((x) => {
            const r = rows.find((y) => y.t.toUpperCase() === x.t), id = rynek + ":" + r.t;
            if (x.miekka) { all[id] = AI.dodajOdpowiedz(all[id], x.miekka, model, r.kw || "", dzis); ile++; }
            if (x.dane) { const e = uz[id] || { odp: [] }; e.odp = (e.odp || []).filter((o) => o.model !== model).concat([{ model, data: dzis, ai: x.dane }]); uz[id] = e; ileD++; }
        });
        save("fundamenta_analiza_v1", all); analizy = all; if (ileD) save(KEY_UZ, uz);
        rows.forEach(przelicz); oznacz(); render();
        if (ileD) indeksy.then(uzupelnijWiersze);
        $("zb-odp").value = "";
        $("zb-wynik").innerHTML = `Zapisano: analiza miękka ${ile}, uzupełnione liczby ${ileD} (${esc(model)}).${w.brak.length ? ` Bez odpowiedzi: ${esc(w.brak.join(", "))}.` : ""}${w.obce.length ? ` Pominięte spoza listy: ${esc(w.obce.join(", "))}.` : ""} Decyzje w kroku 5 zatwierdzasz na karcie.`;
    });

    // rekomendacja dla potwierdzonych (użytkownik, grudzień 2026: „proste na podstawie korelacji i danych jakie mamy … tylko rekomendacja, a nie
    // przymus”) — nasze liczby + korelacja tygodniowych zmian kursu (2 lata, z cen w kartach) → jeden prompt; odpowiedź na rynek w
    // fundamenta_porownanie_v1 {USA: {tekst, tickery, zapisano}}. Nie zmienia werdyktu, punktów ani kolejności listy.
    const KEY_POROW = "fundamenta_porownanie_v1";
    const cenyKart = {};          // "USA:T" → Promise<{d, c} | null>
    let potwTeraz = [];
    function cenyPotw(potw) {
        return Promise.all(potw.map((r) => {
            const k = rynek + ":" + r.t;
            if (!cenyKart[k]) cenyKart[k] = fetch((rynek === "GPW" ? "data/gpw/spolki/" : "data/spolki/") + encodeURIComponent(r.t) + ".json")
                .then((x) => x.ok ? x.json() : null).then((j) => j && j.ceny ? j.ceny : null).catch(() => null);
            return cenyKart[k].then((c) => [r.t, c]);
        })).then((l) => Object.fromEntries(l.filter(([, c]) => c)));
    }
    function porownanie(potw, analizy) {
        potwTeraz = potw;
        const spolki = potw.map((r) => ({ t: r.t, n: r.n, s: r.s, ind: r.ind, wd: M.werdyktTekst(r.wdU, rynek), pk: r.pk, pkMax: M.PUNKTY_MAX, ms: r.ms.suma, msMax: r.ms.max,
            et: r.et && WYCENA[r.et] ? WYCENA[r.et].t : "", cz: r.cz, st: r.st, rev: r.rev, ebit: r.ebit, r6: r.r6, r1: r.r1, sp: r.sp, ryz: AI.ryzykaWpisu(analizy[rynek + ":" + r.t]) }));
        const dzis = new Date().toISOString().slice(0, 10);
        $("porow-prompt").textContent = AI.promptPotwierdzone(spolki, rynek, dzis);
        // rekomendacja z reguł (bez AI) — najpierw bez korelacji, po wczytaniu cen z korelacją
        const doReguly = potw.map((r) => ({ t: r.t, etK: r.et, sp: r.sp, ryz: AI.ryzykaWpisu(analizy[rynek + ":" + r.t]) }));
        const nasze = {};
        potw.forEach((r, i) => { nasze[r.t.toUpperCase()] = `#${i + 1}`; });
        const reguly = (kor) => { $("porow-reguly").innerHTML = potw.length ? AI.porownanieHTML(AI.rekomendacjaProsta(doReguly, kor), esc, nasze) : '<p class="mut">Brak potwierdzonych spółek.</p>'; };
        reguly(null);
        $("porow-kor").textContent = potw.length > 1 ? "Liczę korelację kursów…" : "";
        if (potw.length > 1) cenyPotw(potw).then((ceny) => {
            if (potwTeraz !== potw) return;          // lista zmieniła się w międzyczasie
            const kor = AI.korelacje(ceny);
            $("porow-prompt").textContent = AI.promptPotwierdzone(spolki, rynek, dzis, kor);
            reguly(kor);
            const mocne = kor.pary.filter((x) => x[2] >= 0.7);
            $("porow-kor").innerHTML = kor.pary.length ? `Korelacja kursów (2 lata): ${mocne.length ? `mocno skorelowane pary — ${mocne.slice(0, 8).map(([a, b, r]) => `<b>${esc(a)}–${esc(b)}</b> ${num(r, 2)}`).join(", ")}` : "żadna para nie ma korelacji ≥ 0,7"}.` : "";
        });
        const zap = load(KEY_POROW, {})[rynek];
        const p = zap ? AI.porownanie(zap.tekst) : null;
        const teraz = potw.map((r) => r.t).sort().join(","), zmiana = zap && zap.tickery !== teraz;
        $("porow-stan").innerHTML = p ? `<span class="ai-zn">${esc(p.model || "AI")}${p.data ? " · " + esc(p.data) : ""}</span>${zmiana ? ' <small class="ostrz">lista się zmieniła — odśwież</small>' : ""}` : "";
        $("porow-wynik").innerHTML = p ? (zmiana ? '<p class="uwagi">Lista potwierdzonych zmieniła się od zapisu tej odpowiedzi — skopiuj prompt ponownie, gdy chcesz porównać aktualny skład.</p>' : "") + AI.porownanieHTML(p, esc, nasze) : "";
        $("porow-usun").hidden = !zap;
    }
    $("porow-kopiuj").addEventListener("click", () => {
        const b = $("porow-kopiuj"), t = $("porow-prompt").textContent;
        const zaznacz = () => { const r = document.createRange(); r.selectNodeContents($("porow-prompt")); const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); b.textContent = "Zaznaczono — skopiuj"; };
        (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { b.textContent = "Skopiowano ✓"; setTimeout(() => { b.textContent = "Kopiuj prompt"; }, 1500); }).catch(zaznacz);
    });
    $("porow-zapisz").addEventListener("click", () => {
        const t = $("porow-odp").value;
        const ok = AI.porownanie(t);
        $("porow-blad").hidden = !!ok;
        if (!ok) { $("porow-blad").textContent = "Nie znalazłem JSON-a z polem „rekomendacja”. Dopisz w rozmowie z AI: „zwróć tylko JSON w formacie z promptu”."; return; }
        const w = load(KEY_POROW, {});
        w[rynek] = { tekst: t, tickery: potwTeraz.map((r) => r.t).sort().join(","), zapisano: new Date().toISOString().slice(0, 10) };
        save(KEY_POROW, w); $("porow-odp").value = ""; render();
    });
    $("porow-usun").addEventListener("click", () => {
        if (!window.confirm("Usunąć zapisaną odpowiedź porównania?")) return;
        const w = load(KEY_POROW, {}); delete w[rynek]; save(KEY_POROW, w); render();
    });
    document.querySelectorAll(".przelacznik [data-r]").forEach((b) => b.addEventListener("click", () => {
        rynek = b.dataset.r; adres(); start();
    }));
    document.querySelectorAll("th[data-sort]").forEach((th) => th.addEventListener("click", () => {
        sort = sort.k === th.dataset.sort ? { k: sort.k, d: -sort.d } : { k: th.dataset.sort, d: 1 }; save(KEY_SORT, sort); render();
    }));
    const archiwizuj = (id, f) => { const all = load("fundamenta_analiza_v1", {}); all[id] = f(Object.assign({}, all[id])); save("fundamenta_analiza_v1", all); analizy = all; render(); };
    ["lista", "lista-kup", "lista-drogie", "lista-reszta", "lista-spoza", "lista-arch"].forEach((el) => $(el).addEventListener("click", (e) => {
        const a = e.target.closest("[data-arch]");
        if (a) { archiwizuj(a.dataset.arch, (w) => Object.assign(w, { archiwum: new Date().toISOString().slice(0, 10) })); return; }
        const p = e.target.closest("[data-przywroc]");
        if (p) { archiwizuj(p.dataset.przywroc, (w) => { delete w.archiwum; return w; }); return; }
        const u = e.target.closest("[data-usun-an]");
        if (u) {
            if (window.confirm(`Usunąć analizę miękką ${u.dataset.usunAn.split(":")[1]}? Znikną odpowiedzi AI i Twoje decyzje ✓ / ✕ (notatki i wycena zostają). Tego nie da się cofnąć.`))
                archiwizuj(u.dataset.usunAn, (w) => { const x = AI.resetuj(w, true); delete x.archiwum; return x; });
            return;
        }
        const b = e.target.closest("[data-obs]");
        if (b) { const id = b.dataset.obs; obs = obs.includes(id) ? obs.filter((x) => x !== id) : [...obs, id]; save(KEY_OBS, obs); render(); return; }
        const tr = e.target.closest("tr[data-t]");
        if (tr) location.href = "spolka.html?t=" + encodeURIComponent(tr.dataset.t) + "&r=" + rynek.toLowerCase();
    }));
    ["q", "sektor", "ind", "obs"].forEach((id) => $(id).addEventListener("input", render));
    // krótka lista domyślnie od najlepszej okazji: wycena (wzrost ÷ C/Z) od najwyższej
    // panel filtrów zwijany; stan zapamiętany na tym urządzeniu (na telefonie domyślnie zwinięty)
    const KEY_PANEL = "fundamenta_filtry_panel", panel = load(KEY_PANEL, null);
    $("filtry").open = panel == null ? !window.matchMedia("(max-width: 760px)").matches : !!panel;
    $("filtry").addEventListener("toggle", () => save(KEY_PANEL, $("filtry").open));
    ["lejek"].forEach((id) => $(id).addEventListener("click", (e) => { const b = e.target.closest("[data-kafel]"); if (b) wybierzKafel(b.dataset.kafel); }));
    $("wd").addEventListener("input", () => { if ($("wd").value !== "kafel") { kafel = null; const o = $("wd").querySelector("option[data-kafel]"); if (o) o.remove(); } save(KEY_WD, $("wd").value); if ($("wd").value === "krotka" || $("wd").value === "szeroki") { sort = { k: "pk", d: 1 }; save(KEY_SORT, sort); } render(); });
    $("wiecej").addEventListener("click", () => { limitWierszy += LIMIT_WIERSZY; render(); });
    // skaner wzrostowy jest tylko dla USA (domyślny tam); GPW zostaje przy skanerze z książki
    function ustawWd() {
        const usa = rynek === "USA", o = $("opt-szeroki");
        o.hidden = !usa; o.disabled = !usa;
        const op = (v) => $("wd").querySelector(`option[value="${v}"]`);
        op("dobre").textContent = usa ? "Jakościowe + do obserwacji" : "Spełnia metodę + do obserwacji";
        op("spelnia").textContent = usa ? "Tylko jakościowe" : "Tylko spełniające metodę";
        const w = load(KEY_WD, "krotka");
        $("wd").value = !usa && w === "szeroki" ? "krotka" : w;
        if ($("wd").value !== w && w !== "kafel") $("wd").value = "krotka";
    }
    ustawWd();
    if (load(KEY_WD, "") === "podw") { $("wd").value = "krotka"; dod = ["smith"]; save(KEY_DOD, dod); }
    document.querySelectorAll("[data-dod]").forEach((c) => { c.checked = dod.includes(c.dataset.dod); c.addEventListener("input", () => { dod = [...document.querySelectorAll("[data-dod]")].filter((x) => x.checked).map((x) => x.dataset.dod); save(KEY_DOD, dod); render(); }); });
    start();
})();
