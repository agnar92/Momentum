// Zakładka „Analiza”: dla każdej pozycji z portfela prompt AI, wklejone odpowiedzi kilku modeli i ich konsensus obok werdyktu metody.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, cena, pill, WERDYKT, ok } = M;
    const { DECYZJA, TEZA, SYGNALY } = PRZ;
    const KEY = "fundamenta_przeglad_v1", KEY_PF = "fundamenta_portfel", CEL = 12;
    const STAN = { brak: { t: "Brak analizy", k: "brak", i: "❔" }, stara: { t: "Do odświeżenia", k: "uwaga", i: "⟳" }, ok: { t: "Aktualna", k: "dobry", i: "✓" } };
    const WYC = { tanio: { t: "Tanio", k: "dobry" }, godziwie: { t: "Godziwie", k: "neutr" }, drogo: { t: "Drogo", k: "zly" } };
    const BIL = { bezpieczny: { t: "Bezpieczny", k: "dobry" }, obserwacja: { t: "Do obserwacji", k: "uwaga" }, ryzykowny: { t: "Ryzykowny", k: "zly" } };
    const PEW = { wysoka: "wysoka", srednia: "średnia", niska: "niska" };

    const KEY_OBS = "fundamenta_przeglad_obs_v1";   // spółki spoza portfela: [{t, market, n, added}]
    let pozycje = [], usdpln = null, zapis = {}, obs = [], IX = {};
    // top 10 wzrostów kursu w 6 miesięcy (użytkownik, grudzień 2026: „sortuję po zwrocie z 6 msc … dla top 10 osobna lista do sprawdzenia, o co chodzi,
    // przez AI — może mamy okazję, w którą warto zainwestować, a fundamenty jeszcze nie nadążyły”); prompt zawsze pyta, co widzi rynek
    const MOM_N = 10, KEY_MOM = "fundamenta_przeglad_mom_v1";
    let wiersze = { USA: [], GPW: [] }, mom = { slabe: false };
    try { mom = Object.assign(mom, JSON.parse(localStorage.getItem(KEY_MOM)) || {}); } catch { /* domyślnie */ }
    const zapiszMom = () => { try { localStorage.setItem(KEY_MOM, JSON.stringify(mom)); } catch { /* tryb prywatny */ } };
    const topMom = (rynek) => wiersze[rynek].filter((w) => ok(w.r6) && (!mom.slabe || w.wd === "odrzuc") && (!mom.bezPoznej || w.fr !== "pozna")).sort((a, b) => b.r6 - a.r6).slice(0, MOM_N);
    const momPoz = () => ["USA", "GPW"].flatMap((rk) => topMom(rk).map((w) => ({ t: w.t, market: rk, n: w.n, shares: 0, cost: 0, thesis: "", added: null, obs: true, mom: true })));
    const wTop = (p) => ["USA", "GPW"].some((rk) => p.market === rk && topMom(rk).some((w) => w.t === p.t));
    const karty = {};
    try {
        pozycje = ((JSON.parse(localStorage.getItem(KEY_PF)) || {}).pozycje || []).map((p) => ({ t: p.t, market: p.market || "USA", shares: +(p.shares ?? p.akcje ?? 0) || 0,
            cost: +(p.cost ?? p.koszt ?? 0) || 0, thesis: p.thesis ?? p.historia ?? "", added: p.added || null }));
    } catch { /* pusto */ }
    try { zapis = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { zapis = {}; }
    try { obs = JSON.parse(localStorage.getItem(KEY_OBS)) || []; } catch { obs = []; }
    const zapiszObs = () => { try { localStorage.setItem(KEY_OBS, JSON.stringify(obs)); } catch { /* tryb prywatny */ } };
    const obsPoz = () => obs.map((o) => ({ t: o.t, market: o.market || "USA", n: o.n || "", shares: 0, cost: 0, thesis: o.thesis || "", added: o.added || null, obs: true }));
    const zapisz = () => { try { localStorage.setItem(KEY, JSON.stringify(zapis)); } catch { /* tryb prywatny */ } };
    // wspólna analiza AI (użytkownik, grudzień 2026: „analiza AI musi być wspólna”): część miękka odpowiedzi trafia do tego samego zapisu
    // co krok 5 karty spółki i skaner (fundamenta_analiza_v1) — przez AI.dodajOdpowiedz / AI.usunModel
    const KEY_MIEKKA = "fundamenta_analiza_v1";
    const miekkie = () => { try { return JSON.parse(localStorage.getItem(KEY_MIEKKA)) || {}; } catch { return {}; } };
    const zapiszMiekka = (k, wpis) => { const all = miekkie(); all[k] = wpis; try { localStorage.setItem(KEY_MIEKKA, JSON.stringify(all)); } catch { /* tryb prywatny */ } };
    const id = (p) => p.market + ":" + p.t;
    const karta = (p) => {
        const k = id(p), u = p.market === "GPW" ? `data/gpw/spolki/${encodeURIComponent(p.t)}.json` : `data/spolki/${encodeURIComponent(p.t)}.json`;
        if (!karty[k]) karty[k] = fetch(u, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null);
        return karty[k];
    };
    const ostKw = (k) => k && k.hist && (k.hist.q || []).length ? k.hist.q.reduce((a, q) => q[0] > a ? q[0] : a, "") : "";
    const dzis = () => new Date().toISOString().slice(0, 10);
    const odpowiedzi = (p) => ((zapis[id(p)] || {}).odp || []).map((o, i) => { const d = PRZ.znajdzJSON(o.ai); return d ? Object.assign(PRZ.normalizuj(d), { _model: o.model, _data: o.data, _i: i }) : null; }).filter(Boolean);
    const p100 = (x) => x == null ? "–" : pct(x / 100);
    const lp = (s, k, t) => s[k] ? `<span class="pill ${s[k].k}">${s[k].i ? `<i aria-hidden="true">${s[k].i}</i>` : ""}${esc(t || s[k].t)}</span>` : '<span class="mut">–</span>';

    // spółka spoza naszej listy: karta z liczb, które AI przepisało z raportów (RAPORT = ten sam silnik metody co dla danych)
    const kartaAI = (p, k) => k ? null : RAPORT.zOdpowiedzi((zapis[id(p)] || {}).odp, { t: p.t, rynek: p.market, n: p.n || p.t, indeksy: IX }, PRZ.znajdzJSON);
    async function dane() {
        const wsz = pozycje.concat(obsPoz().filter((o) => !pozycje.some((p) => id(p) === id(o))));
        momPoz().forEach((m) => { if (!wsz.some((p) => id(p) === id(m))) wsz.push(m); });
        const k = await Promise.all(wsz.map(karta));
        const w = wsz.map((p, i) => {
            const ai = kartaAI(p, k[i]), kk = k[i] || ai;
            const m = (kk && kk.m) || {}, odp = odpowiedzi(p), ag = PRZ.agreguj(odp);
            const kurs = ok(m.price) ? m.price : ag && ag.kurs;
            const wart = kurs && p.shares ? kurs * p.shares * (p.market === "GPW" ? 1 : usdpln || 0) : null;
            return { p, k: k[i], ai, kk, kurs, wart, wynik: kurs && p.cost ? kurs / p.cost - 1 : null, odp, ag, st: PRZ.stan(zapis[id(p)], ostKw(k[i]), dzis()) };
        });
        const suma = w.filter((r) => !r.p.obs).reduce((a, r) => a + (r.wart || 0), 0);
        w.forEach((r) => { r.waga = !r.p.obs && suma && r.wart ? r.wart / suma : null; });
        return w;
    }

    function konsensus(ag) {
        if (!ag || !ag.decyzja) return '<span class="mut">–</span>';
        return `${lp(DECYZJA, ag.decyzja)} <small class="mut">${ag.n > 1 ? `${Math.round(ag.zgoda * 100)}% zgody · ${ag.n} modele` : "1 model"}</small>${ag.spor ? ' <small class="minus">modele się nie zgadzają</small>' : ""}`;
    }

    // ocena miękka (krok 5) z tego samego zapisu co karta spółki i skaner
    const miekkaHTML = (r) => {
        const w = miekkie()[id(r.p)];
        return AI.znacznik(AI.stan(w, ostKw(r.k)), esc) + AI.znacznikRyzyk(AI.ryzykaWpisu(w), esc);
    };

    const link = (r) => `spolka.html?t=${encodeURIComponent(r.p.t)}&r=${r.p.market.toLowerCase()}`;
    const zAI = '<span class="ai-zn" title="Liczby przepisane przez AI z raportów — sprawdź źródła na karcie">dane z AI</span>';
    // zaznaczenie do zadania zbiorczego (plik dla AI) i rozwinięcie analizy pod wierszem
    // (użytkownik, grudzień 2026: „zamiast pokazywać na dole panel to może rozwiń w liście tę analizę”)
    let otwarte = { id: "", sekcja: "" }, rozwSekcja = "";
    const zazn = (idx) => `<td class="c-zad" data-l="Do zadania AI"><input type="checkbox" data-zad="${esc(idx)}"${ZAD.wybrane(localStorage).includes(idx) ? " checked" : ""} aria-label="Dodaj do zadania AI" title="Dodaj do zadania zbiorczego dla AI"></td>`;
    const btnAnalizuj = (idx, sekcja) => { const ot = otwarte.id === idx && rozwSekcja === sekcja; return `<button class="${ot ? "" : "glowny"}" data-otworz="${esc(idx)}" data-sekcja="${sekcja}" aria-expanded="${ot}">${ot ? "Zwiń ▲" : "Analizuj ▼"}</button>`; };
    const rozwiniecie = (r, sekcja, kol) => r && otwarte.id === id(r.p) && rozwSekcja === sekcja ? `<tr class="prz-rozw"><td colspan="${kol}" class="c-szer">${szczegoly(r)}</td></tr>` : "";
    function wierszHTML(r, sekcja) {
        const o = r.kk && r.kk.metoda, syg = o ? o.sprzedaz.filter((c) => c.s === "nie").length : 0;
        return `<tr class="${otwarte.id === id(r.p) && rozwSekcja === sekcja ? "prz-otw" : ""}">${zazn(id(r.p))}
              <td class="firma c-firma">${r.kk ? `<a href="${link(r)}"><b>${esc(r.kk.n || r.p.t)}</b></a>` : `<b>${esc(r.p.n || r.p.t)}</b>`}<small>${esc(r.p.t)} · ${r.p.market}${r.k ? "" : " · spoza listy"}</small></td>
              ${r.p.obs ? "" : `<td class="n ${ok(r.wynik) ? (r.wynik >= 0 ? "plus" : "minus") : ""}" data-l="Wynik">${pct(r.wynik)}</td>
              <td data-l="Waga">${r.waga ? pct(r.waga, 1, false) : "–"}</td>`}
              <td class="c-wd" data-l="Metoda">${o ? pill(WERDYKT, o.werdykt) + (r.ai ? " " + zAI : "") + (syg ? ` <small class="minus">⚠ ${syg} sygn. sprzedaży</small>` : "") : `<span class="mut">${r.k ? "brak danych" : "brak — wklej odpowiedź AI z liczbami"}</span>`}</td>
              <td data-l="AI">${konsensus(r.ag)}</td>
              <td data-l="Analiza">${lp(STAN, r.st)}</td>
              <td data-l="Analiza miękka">${miekkaHTML(r)}</td>
              <td class="c-gw">${btnAnalizuj(id(r.p), sekcja)}${r.p.obs ? ` <button class="link" data-usun-obs="${esc(id(r.p))}" aria-label="Usuń z listy">usuń</button>` : ""}</td></tr>${rozwiniecie(r, sekcja, r.p.obs ? 7 : 9)}`;
    }
    async function render() {
        const wsz = await dane(), w = wsz.filter((r) => !r.p.obs), wo = wsz.filter((r) => r.p.obs && !r.p.mom);
        otwarte.id = decodeURIComponent(location.hash.slice(1));
        // w której tabeli rozwinąć: tam, gdzie kliknięto, inaczej w pierwszej, która ma tę spółkę
        const sekcje = [["pf", w], ["obs", wo], ["mom-usa", topMom("USA").map((x) => ({ p: { t: x.t, market: "USA" } }))], ["mom-gpw", topMom("GPW").map((x) => ({ p: { t: x.t, market: "GPW" } }))]];
        const maja = sekcje.filter(([, l]) => l.some((x) => id(x.p) === otwarte.id)).map(([k]) => k);
        rozwSekcja = maja.includes(otwarte.sekcja) ? otwarte.sekcja : maja[0] || "";
        momHTML(wsz);
        await zadHTML(wsz);
        await dziennikHTML();
        $("prz-obs").innerHTML = wo.length ? `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th class="c-zad" title="Do zadania zbiorczego dla AI">AI</th><th>Spółka</th><th>Metoda</th><th>AI: konsensus</th><th>Analiza</th><th>Analiza miękka</th><th></th></tr></thead><tbody>${wo.map((x) => wierszHTML(x, "obs")).join("")}</tbody></table></div>` : "";
        const n = w.length, akt = w.filter((r) => r.st === "ok").length, dosp = w.filter((r) => r.ag && ["sprzedaj", "czesc"].includes(r.ag.decyzja)).length;
        $("prz-podsum").innerHTML = `
          <div class="liczba"><small>Spółki w portfelu</small><b>${n}</b></div>
          <div class="liczba"><small>Aktualna analiza AI</small><b>${akt} / ${n}</b></div>
          <div class="liczba"><small>AI: sprzedaj lub sprzedaj część</small><b class="${dosp ? "minus" : ""}">${dosp}</b></div>
          <div class="liczba"><small>Spoza listy skanera</small><b>${w.filter((r) => !r.k).length}</b></div>`;
        if (!n) $("prz-lista").innerHTML = '<p class="mut">Portfel jest pusty. Dodaj spółki w zakładce <a href="portfel.html">Portfel</a>.</p>';
        else $("prz-lista").innerHTML = `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th class="c-zad" title="Do zadania zbiorczego dla AI">AI</th><th>Spółka</th><th class="n">Wynik</th><th>Waga</th><th>Metoda</th><th>AI: konsensus</th><th>Analiza</th><th>Analiza miękka</th><th></th></tr></thead><tbody>${w.map((x) => wierszHTML(x, "pf")).join("")}</tbody></table></div>`;
        if (przewin) { przewin = false; const el = document.querySelector(".prz-otw"); if (el) setTimeout(() => el.scrollIntoView({ behavior: "smooth", block: "start" }), 30); }
    }
    let przewin = false;

    // ---- dziennik testu w przód (PLAN.md etap 6; użytkownik, grudzień 2026: „mierzyć zamiast dobudowywać”) — zapis i wyniki bez pracy użytkownika ----
    const pr1 = (v) => v == null ? "–" : `<span class="${v >= 0 ? "plus" : "minus"}">${pct(v)}</span>`;
    async function dziennikHTML() {
        const mk = miekkie(), ids = [...new Set(Object.keys(mk).concat(Object.keys(zapis)))];
        DZ.dopisz(localStorage, ids.flatMap((idx) => DZ.zWpisu(idx, mk[idx], ((zapis[idx] || {}).odp || []).map((o) => { const d = PRZ.znajdzJSON(o.ai); return { model: o.model, data: o.data, decyzja: d ? PRZ.normalizuj(d).decyzja : "" }; }))));
        if (window.KW) DZ.dopisz(localStorage, KW.dziennik(localStorage));   // Twoje decyzje i sugestie z Przeglądu
        const l = DZ.wpisy(localStorage), el = $("prz-dz-tresc");
        if (!el) return;
        if (!l.length) { el.innerHTML = '<p class="mut">Jeszcze nic — dziennik zapełni się sam, gdy wkleisz pierwsze odpowiedzi AI (karta spółki, krok 5, albo Analiza).</p>'; return; }
        const idsL = [...new Set(l.map((x) => x.id))], kk = await Promise.all(idsL.map((idx) => { const [market, t] = idx.split(":"); return karta({ t, market }); }));
        const karty = Object.fromEntries(idsL.map((x, i) => [x, kk[i]]));
        const indeks = (idx, k) => idx.startsWith("USA:") ? "S&P 500" : (k && k.metoda && k.metoda.kurs && k.metoda.kurs.indeks) || "WIG20";
        const wyn = DZ.wyniki(l, karty, IX, indeks), dojrz = wyn.filter((x) => x.dni >= 182).length, gr = DZ.grupy(wyn).filter((g) => g.tak.n || g.przeciw.n);
        const st = (s) => s.n ? `${s.n} · ${pr1(s.nad)}${s.bije != null ? ` <small class="mut">(${Math.round(s.bije * 100)}% bije indeks)</small>` : ""}` : '<span class="mut">–</span>';
        const co = (x) => [x.obs ? (x.obs === "obserwuj" ? "obserwuj" : "nie obserwuj") : "", x.pot != null ? `potencjał ${x.pot}/5` : "", x.miejsce != null ? `miejsce ${x.miejsce}` : "", x.ai10 != null ? `miękka ${x.ai10}/10` : "", x.decyzja ? `raport: ${x.decyzja}` : ""].filter(Boolean).join(", ") || "–";
        el.innerHTML = `<p class="male">${l.length} prognoz AI dla ${idsL.length} spółek, z ceną: ${wyn.length}; starszych niż pół roku: <b>${dojrz}</b>. ${dojrz < 40 ? '<span class="mut">Za mało, żeby coś wnioskować — wyniki poniżej to na razie szum. Wiarygodnie: ≥ 20 prognoz w każdej grupie, starszych niż 6–12 miesięcy.</span>' : ""}</p>
          ${gr.length ? `<div class="tabela-wrap"><table><thead><tr><th>Co AI powiedziało</th><th>Chwaliło: liczba · mediana względem indeksu</th><th>Ganiło: liczba · mediana względem indeksu</th></tr></thead><tbody>
            ${gr.map((g) => `<tr><td>${esc(g.nazwa)}</td><td>${st(g.tak)}</td><td>${st(g.przeciw)}</td></tr>`).join("")}</tbody></table></div>
            <p class="mut male">AI ma sens, jeśli „chwaliło” wypada wyraźnie lepiej niż „ganiło” — i tak przez kolejne kwartały. Mediana zmiany kursu od tygodnia odpowiedzi do ostatniego notowania, minus zmiana indeksu (S&amp;P 500, dla GPW indeks spółki).</p>` : ""}
          <details><summary>Wszystkie prognozy (${wyn.length})</summary><div class="tabela-wrap"><table><thead><tr><th>Data</th><th>Spółka</th><th>Model</th><th>Co powiedziało AI</th><th class="n">Kurs od tamtej pory</th><th class="n">Względem indeksu</th></tr></thead><tbody>
            ${wyn.slice().sort((a, b) => b.data.localeCompare(a.data)).map((x) => `<tr><td>${esc(x.data)}</td><td>${esc(x.id.split(":")[1])}</td><td>${esc(x.model)}</td><td class="male">${esc(co(x))}</td><td class="n">${pr1(x.r)}</td><td class="n">${pr1(x.nad)}</td></tr>`).join("")}</tbody></table></div></details>`;
    }

    // ---- zadanie zbiorcze dla AI (plik): wybrane spółki → plik zadania → plik wyników rozdzielony na spółki ----
    const ZAKRES_TXT = { kurs: "co widzi rynek + sentyment", miekka: "analiza miękka + sentyment", pelna: "analiza miękka + co widzi rynek + sentyment" };
    let zadInfo = "", zadOst = null;
    const wiersz = (idx) => { const [rk, t] = idx.split(":"); return (wiersze[rk] || []).find((w) => w.t === t) || null; };
    async function zadSpolki(wsz) {
        const ids = ZAD.wybrane(localStorage);
        const k = await Promise.all(ids.map((idx) => { const [market, t] = idx.split(":"); const r = wsz.find((x) => id(x.p) === idx); return r ? Promise.resolve(r.kk) : karta({ t, market }); }));
        return ids.map((idx, i) => {
            const [rynek, t] = idx.split(":"), kk = k[i], w = wiersz(idx), o = kk && kk.metoda;
            const wTopie = topMom(rynek).some((x) => x.t === t), st = AI.stan(miekkie()[idx], (w && w.kw) || ostKw(kk));
            const zakres = mom.zakres === "kurs" || mom.zakres === "pelna" ? mom.zakres : wTopie || st.s === "ok" ? "kurs" : AI.rozjazd(o) ? "pelna" : "miekka";
            const rz = (o && AI.rozjazd(o, true)) || (w ? { r6: w.r6 ?? null, r1: w.r1 ?? null, r3: null, werdykt: w.wd || "", slabe: [], ruch: null } : null);
            const nazwa = (kk && kk.n) || (w && w.n) || t, sek = (kk && kk.sector) || (w && w.s), ind = (kk && kk.industry) || (w && w.ind);
            const sk = (o && o.skaner) || [], v = (j) => sk[j] && ok(sk[j].v) ? sk[j].v : null;
            const fakty = [ok(v(0)) ? `przychody na akcję rosły średnio ${pct(v(0))} rocznie przez 5 lat` : "", ok(v(1)) ? `EBIT na akcję ${pct(v(1))} rocznie` : ""].filter(Boolean).join(", ");
            return { id: idx, t, rynek, nazwa, zakres, rz, w_portfelu: pozycje.some((p) => id(p) === idx), stan: st.s,
                opis: `${nazwa} (${t}, ${rynek === "GPW" ? "GPW" : "giełda USA"}${sek ? ", sektor " + sek : ""}${ind ? " / " + ind : ""}${kk && kk.www ? ", " + kk.www : ""}).${fakty ? " Z danych finansowych: " + fakty + "." : ""}` };
        });
    }
    async function zadHTML(wsz) {
        const l = await zadSpolki(wsz), ile = (z) => l.filter((x) => x.zakres === z).length;
        const paczki = Math.ceil(ile("kurs") / ZAD.PACZKA.kurs) + Math.ceil((l.length - ile("kurs")) / ZAD.PACZKA.pelna);
        $("prz-zad-tresc").innerHTML = `${l.length ? `<div class="zad-lista">${l.map((x) => `<span class="zad-chip"><b>${esc(x.t)}</b> ${esc(x.nazwa !== x.t ? x.nazwa : "")} <small class="mut">${x.rynek} · ${ZAKRES_TXT[x.zakres]}${x.w_portfelu ? " · w portfelu" : ""}</small> <button class="link" data-zad-usun="${esc(x.id)}" aria-label="Usuń ${esc(x.t)} z zadania">✕</button></span>`).join("")}</div>
            <p class="male"><label>Zakres <select id="zad-zakres">
              <option value="auto"${!mom.zakres || mom.zakres === "auto" ? " selected" : ""}>automatycznie: lista top 10 i spółki z aktualną analizą — tylko co widzi rynek; pozostałe — pełna analiza miękka</option>
              <option value="kurs"${mom.zakres === "kurs" ? " selected" : ""}>wszystkie: tylko co widzi rynek + sentyment (szybko, paczki po ${ZAD.PACZKA.kurs})</option>
              <option value="pelna"${mom.zakres === "pelna" ? " selected" : ""}>wszystkie: pełna analiza miękka + co widzi rynek (paczki po ${ZAD.PACZKA.pelna})</option></select></label>
              <span class="mut"> · ${l.length} spółek, ok. ${paczki} ${paczki === 1 ? "paczka" : paczki < 5 ? "paczki" : "paczek"} (każda po Twoim „dalej”)</span></p>
            <p><button class="glowny" id="zad-pobierz">Pobierz plik zadania</button> <button id="zad-kopiuj">Kopiuj wiadomość do czatu</button>
              <button id="zad-tekst" title="Gdy nie możesz dołączyć pliku (np. na telefonie): wiadomość i całe zadanie jako jeden tekst">Kopiuj zadanie jako tekst</button>
              <button class="link" id="zad-wyczysc">Wyczyść wybór</button> <span class="mut male" id="zad-kop"></span></p>
            <p class="mut male">1. Pobierz plik i dołącz go w czacie modelu z wyszukiwaniem w sieci, 2. wklej wiadomość, 3. po planie i każdej paczce pisz „dalej”, 4. model oddaje każdą paczkę jako plik <code>fundamenta-wyniki-…-p1.json</code>, a na końcu plik ze wszystkimi spółkami — wczytaj pliki poniżej (kilka naraz) albo wklej JSON z czatu.</p>`
            : '<p class="mut">Nic nie zaznaczono. Zaznacz spółki w kolumnie „AI” tabel poniżej („Zaznacz całą listę” przy top 10) albo przyciskiem „AI” w skanerze.</p>'}
          <details class="prz-prompt zad-wyniki"${zadInfo ? " open" : ""}><summary>Wczytaj wyniki od AI (plik albo wklejone paczki)</summary>
            <p class="male"><input type="file" id="zad-plik" accept=".json,application/json,text/plain" multiple> (możesz zaznaczyć kilka plików paczek naraz) albo wklej odpowiedź (może być kilka paczek naraz):</p>
            <textarea class="ai" id="zad-odp" placeholder='{"zadanie": "Z…", "model": "…", "spolki": [{"ticker": "…", "rynek": "USA", …}]}'></textarea>
            <p><label class="male">Model <input id="zad-model" type="text" placeholder="np. ChatGPT 5 Thinking" style="width:220px"></label>
              <button class="glowny" id="zad-wczytaj">Dodaj wyniki</button></p>
            <p class="blad" id="zad-blad" hidden></p><p class="male plus" id="zad-wynik">${esc(zadInfo)}</p>
          </details>${await zbiorczaSekcja()}`;
        return l;
    }
    // tło rynkowe i powiązania z ostatnich analiz zbiorczych (najnowsza rozwinięta)
    const linkuj = (t) => { const rk = ["USA", "GPW"].find((x) => (wiersze[x] || []).some((w) => w.t === t)); return rk ? `spolka.html?t=${encodeURIComponent(t)}&r=${rk.toLowerCase()}` : ""; };
    // podsumowanie analiz zbiorczych (użytkownik, grudzień 2026: „nie widzę żadnego panelu z informacjami o korelacji … podsumowania, co jest lepszą
    // inwestycją z przebadanych i czy coś na coś wpływa … wykorzystajmy AI maksymalnie”): ranking AI z uzasadnieniem, porównanie, nasza korelacja kursów,
    // tło, braki w odpowiedzi + prompt „dopytaj o braki”
    const brakiZapisu = (x) => {
        const b = {};
        (x.spolki || []).forEach((idx) => { const o = ZAD.odpModelu(miekkie()[idx], x.model); b[idx] = o ? ZAD.braki(ZAD.czytajJSON(o.tekst)) : [{ pole: "całość", co: "brak odpowiedzi dla tej spółki" }]; });
        return b;
    };
    const kolorR = (r) => r == null ? "var(--karta2)" : `color-mix(in srgb, var(${r >= 0 ? "--s1" : "--s2"}) ${Math.round(Math.min(1, Math.abs(r)) * 70)}%, var(--karta))`;
    const r2 = (r) => r == null ? "–" : r.toFixed(2).replace(".", ",").replace("-", "−");
    async function korelacjaHTML(ids) {
        if (ids.length < 2) return { html: "", k: null };
        const kk = await Promise.all(ids.map((idx) => { const [market, t] = idx.split(":"); return karta({ t, market }); }));
        const serie = ids.map((idx, i) => ({ t: idx.split(":")[1], d: ((kk[i] || {}).ceny || {}).d || [], c: ((kk[i] || {}).ceny || {}).c || [] }));
        const bez = serie.filter((x) => x.d.length < 21).map((x) => x.t), sr = serie.filter((x) => x.d.length >= 21);
        if (sr.length < 2) return { html: "", k: null };
        const k = ZAD.korelacje(sr, 52), pr = ZAD.pary(k);
        const sr0 = pr.length ? pr.reduce((a, x) => a + x.r, 0) / pr.length : null;
        const tab = `<div class="tabela-wrap"><table class="kor"><thead><tr><th></th>${k.t.map((t) => `<th>${esc(t)}</th>`).join("")}</tr></thead><tbody>${k.t.map((a, i) => `<tr><th>${esc(a)}</th>${k.t.map((b, j) => i === j
            ? '<td class="kor-d">—</td>'
            : `<td style="background:${kolorR(k.m[i][j])}" data-tip="${esc(`${a} i ${b}: r = ${r2(k.m[i][j])} (${k.n[i][j]} tygodni)`)}">${r2(k.m[i][j])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
        const p = (l) => l.map((x) => `${esc(x.a)}–${esc(x.b)} <b>${r2(x.r)}</b>`).join(", ");
        return { k, html: `<h4>Ruszają się razem? Korelacja tygodniowych zmian kursu <small class="mut">(nasze dane, 52 tygodnie)</small></h4>
          <p class="mut male" style="max-width:820px">r = 1: kursy rosną i spadają w tych samych tygodniach, 0: niezależnie, ujemne: przeciwnie. Wysokie r w kilku spółkach = de facto jedna pozycja. Korelacja nie mówi, co jest przyczyną — mechanizm opisuje AI w „Co na co wpływa”.</p>
          ${tab}<div class="kor-leg male" aria-hidden="true"><span>−1 przeciwnie</span><i></i><span>0</span><i class="poz"></i><span>+1 razem</span></div>
          <p class="male">${pr.length ? `Najsilniej razem: ${p(pr.slice(0, 3))}. Najmniej powiązane: ${p(pr.slice(-3).reverse())}. Średnia korelacja par: <b>${r2(sr0)}</b>.` : ""}${bez.length ? ` <span class="mut">Bez notowań w naszych danych: ${esc(bez.join(", "))}.</span>` : ""}</p>` };
    }
    async function rankingHTML(x, k) {
        const l = (x.ranking || []).length ? x.ranking : (x.spolki || []).map((idx) => ({ t: idx.split(":")[1], dlaczego: "" }));
        if (!l.length) return "";
        const top = (t) => { if (!k) return ""; const i = k.t.indexOf(t); if (i < 0) return ""; const j = k.m[i].reduce((a, v, jj) => jj !== i && v != null && (a < 0 || v > k.m[i][a]) ? jj : a, -1); return j < 0 ? "" : `${esc(k.t[j])} ${r2(k.m[i][j])}`; };
        const rows = l.map((e, i) => {
            const idx = (x.spolki || []).find((s) => s.split(":")[1] === e.t) || "USA:" + e.t, w = wiersz(idx), kur = AI.kursy(miekkie()[idx]).find((y) => y.model === x.model);
            // bez uzasadnienia w rankingu: co widzi rynek albo propozycja z analizy miękkiej tego modelu (szary tekst = nie z rankingu)
            const mk = AI.odpowiedzi(miekkie()[idx]).find((y) => y.model === x.model), skr = (v) => v.length > 180 ? v.slice(0, 180) + "…" : v;
            const zast = kur && kur.co ? skr(kur.co) : mk ? `Analiza miękka: AI ${AI.punkty(mk.n).ai}/10 „tak”${mk.n.wzrost.uzasadnienie ? ". " + skr(mk.n.wzrost.uzasadnienie) : ""}` : "";
            const dl = e.dlaczego ? esc(e.dlaczego) : zast ? `<span class="mut">${esc(zast)}</span>` : '<span class="mut">–</span>';
            const u = linkuj(e.t);
            return `<tr><td class="n" data-l="#">${(x.ranking || []).length ? i + 1 : "–"}</td><td class="c-firma" data-l="Spółka">${u ? `<a href="${esc(u)}"><b>${esc(e.t)}</b></a>` : `<b>${esc(e.t)}</b>`}${w && w.n ? `<br><small class="mut">${esc(w.n)}</small>` : ""}</td>
              <td class="c-szer" data-l="Dlaczego (AI)">${dl}</td><td class="n" data-l="Potencjał 1–5">${kur && kur.potencjal != null ? kur.potencjal : "–"}</td>
              <td class="c-wd" data-l="Metoda">${w ? pill(WERDYKT, w.wd) : '<span class="mut">–</span>'}</td><td class="n" data-l="Kurs 6 m">${w && ok(w.r6) ? pct(w.r6) : "–"}</td>
              <td data-l="Najbliżej (r)">${top(e.t) || '<span class="mut">–</span>'}</td></tr>`;
        }).join("");
        return `<h4>Ranking AI${(x.ranking || []).length ? "" : " — model nie podał rankingu"} <small class="mut">(opinia modelu, niesprawdzona — czy trafia, pokaże Dziennik)</small></h4>
          <div class="tabela-wrap"><table class="mob-karty"><thead><tr><th class="n">#</th><th>Spółka</th><th>Dlaczego (AI)</th><th class="n" title="Potencjał dalszego wzrostu wg AI, 1–5">Pot.</th><th>Nasza metoda</th><th class="n">6 m</th><th title="Spółka z zadania o najwyższej korelacji tygodniowych zmian kursu">Najbliżej (r)</th></tr></thead><tbody>${rows}</tbody></table></div>
          ${x.metodologia ? `<p class="mut male">Kryterium modelu: ${esc(x.metodologia)}</p>` : ""}`;
    }
    async function zbiorczaSekcja() {
        const l = ZAD.tla(localStorage);
        if (!l.length) return "";
        const wpisy = await Promise.all(l.map(async (x, i) => {
            const kor = i ? { html: "", k: null } : await korelacjaHTML(x.spolki || []);
            const b = brakiZapisu(x), nb = Object.values(b).reduce((a, v) => a + v.length, 0), sb = Object.values(b).filter((v) => v.length).length;
            const bezPor = !x.porownanie, bezTla = !x.tlo, bezRank = !(x.ranking || []).some((e) => e.dlaczego);
            const brakiTxt = [bezRank ? "uzasadnień rankingu" : "", bezPor ? "porównania spółek" : "", bezTla ? "tła i powiązań" : "", nb ? `${nb} pól przy ${sb} spółkach` : ""].filter(Boolean);
            return `<details class="tlo-wpis zb-wpis"${i ? "" : " open"}><summary>${esc(x.data)} · ${esc(x.model || "model")}${x.zadanie ? " · " + esc(x.zadanie) : ""} · ${(x.spolki || []).length} spółek</summary>
              ${brakiTxt.length ? `<div class="prz-uwaga male">W odpowiedzi brakuje: ${esc(brakiTxt.join(", "))}. <button data-dopytaj="${esc(x.zadanie + "|" + x.model)}">Kopiuj prompt: dopytaj o braki</button> <span class="mut" data-dopytaj-info="${esc(x.zadanie + "|" + x.model)}"></span>
                <details><summary>Lista braków</summary><ul>${Object.entries(b).filter(([, v]) => v.length).map(([k, v]) => `<li><b>${esc(k.split(":")[1])}</b>: ${esc(v.map((y) => y.pole.replace(/^kurs_vs_fundamenty\./, "")).join(", "))}</li>`).join("")}</ul></details>
                <small class="mut">Wklej prompt w TEN SAM czat (ten sam model), a plik <code>…-uzup.json</code> wczytaj wyżej — uzupełnienie połączy się z poprzednią odpowiedzią.</small></div>` : ""}
              ${await rankingHTML(x, kor.k)}
              ${x.porownanie ? `<h3 class="zb-h">Porównanie spółek</h3>${ZAD.porHTML(x.porownanie, esc, { linkuj, kor: (a, b) => { const k = kor.k, i = k ? k.t.indexOf(a) : -1, j = k ? k.t.indexOf(b) : -1; return i >= 0 && j >= 0 ? k.m[i][j] : null; } })}` : ""}
              ${kor.html}
              ${x.tlo ? `<h3 class="zb-h">Tło rynkowe i powiązania</h3>${ZAD.tloHTML(x, esc, { linkuj })}` : ""}
              ${(x.uwagi || []).length ? `<details class="male"><summary>Uwagi modelu do metody (${x.uwagi.length})</summary><ul>${x.uwagi.map((u) => `<li>${esc(u)}</li>`).join("")}</ul></details>` : ""}
            </details>`;
        }));
        return `<h3 style="margin-top:18px">Podsumowanie analizy zbiorczej</h3>
          <p class="mut male" style="max-width:820px">Która z przebadanych spółek wygląda teraz najlepiej według AI i dlaczego, co na co wpływa, nasza korelacja kursów (twarde dane), tło rynkowe i powiązania. Dodatek do analizy każdej spółki — nie zmienia werdyktu metody. Powiązania spółki widać też na jej karcie (krok 5).</p>
          ${wpisy.join("")}`;
    }
    async function zadanieTeraz() {
        const l = await zadSpolki(momWsz), klucz = JSON.stringify(l.map((x) => [x.id, x.zakres]));
        if (zadOst && zadOst.klucz === klucz) return zadOst.z;
        const z = ZAD.zbuduj(l, dzis());
        ZAD.zapamietaj(localStorage, z);
        zadOst = { klucz, z };
        return z;
    }
    const kopiuj = (tekst) => (navigator.clipboard ? navigator.clipboard.writeText(tekst) : Promise.reject()).catch(() => {
        const t = document.createElement("textarea"); t.value = tekst; document.body.appendChild(t); t.select(); document.execCommand("copy"); t.remove();
    });
    async function wczytajWyniki(tekst) {
        const bl = $("zad-blad");
        const znane = ZAD.wybrane(localStorage).concat(momWsz.map((r) => id(r.p)));
        const roz = ZAD.rozdziel(tekst, ZAD.zadania(localStorage), znane);
        const ogolne = roz && (roz.tlo || roz.porownanie || roz.ranking.length);
        if (!roz || (!roz.wpisy.length && !ogolne)) {
            bl.hidden = false;
            bl.textContent = roz ? `W wynikach nie ma spółek z zadania${roz.obce.length ? " (pominięte: " + roz.obce.join(", ") + ")" : ""}.` : ZAD.diagnoza(tekst);
            return;
        }
        const model = $("zad-model").value.trim() || roz.model || "model";
        const kw = await Promise.all(roz.wpisy.map((x) => { const w = wiersz(x.id); if (w && w.kw) return w.kw; const [market, t] = x.id.split(":"); return karta({ t, market }).then(ostKw); }));
        // uzupełnienie („dopytaj o braki”) łączy się z poprzednią odpowiedzią tego modelu — puste pola nie kasują starych
        roz.wpisy.forEach((x, i) => { const w = miekkie()[x.id]; zapiszMiekka(x.id, AI.dodajOdpowiedz(w, roz.uzupelnienie ? ZAD.scalZWpisem(w, model, x.tekst) : x.tekst, model, kw[i] || "", dzis())); });
        const tl = ZAD.zapiszTlo(localStorage, roz, model, dzis());
        zadInfo = (roz.wpisy.length ? `${roz.uzupelnienie ? "Uzupełniono" : "Dodano"} wyniki modelu ${model} dla ${roz.wpisy.length} spółek: ${roz.wpisy.map((x) => x.id.split(":")[1]).join(", ")}.` : `Dodano podsumowanie modelu ${model} (bez spółek).`)
            // paczki wczytywane osobno: brak = spółki zadania bez żadnej odpowiedzi tego modelu (także z wcześniej wczytanych paczek)
            + ((b) => b.length ? ` Jeszcze bez wyniku tego modelu: ${b.map((x) => x.split(":")[1]).join(", ")} — wczytaj kolejne paczki.` : "")(roz.brak.filter((x) => !ZAD.odpModelu(miekkie()[x], model)))
            + (roz.obce.length ? ` Pominięte (spoza zadania): ${roz.obce.join(", ")}.` : "")
            + (roz.ranking.length ? ` Ranking: ${roz.ranking.length} spółek${roz.ranking.some((x) => x.dlaczego) ? " z uzasadnieniem" : " bez uzasadnień"}.` : "")
            + (roz.porownanie ? ` Porównanie: ${roz.porownanie.najlepsze.length} najlepszych, ${roz.porownanie.wplywy.length} wpływów.` : "")
            + (tl && tl.tlo ? ` Tło: ${tl.tlo.relacje.length} powiązań, ${tl.tlo.tematy.length} tematów rynkowych.` : "")
            + (!roz.uzupelnienie && (!roz.tlo || !roz.porownanie) ? " Czego brakuje — zobacz „Podsumowanie analizy zbiorczej” niżej (przycisk „dopytaj o braki”)." : "")
            + (roz.zadanie && !roz.znaneZadanie ? ` Zadanie ${roz.zadanie} nie pochodzi z tej przeglądarki — dopasowano po zaznaczonych spółkach.` : "");
        render();
    }
    $("prz-zad-tresc").addEventListener("click", async (e) => {
        const t = e.target;
        if (t.dataset.zadUsun) { ZAD.przelacz(localStorage, t.dataset.zadUsun); render(); return; }
        if (t.dataset.dopytaj) {
            const x = ZAD.tla(localStorage).find((y) => y.zadanie + "|" + y.model === t.dataset.dopytaj);
            if (!x) return;
            await kopiuj(ZAD.dopytaj(x, brakiZapisu(x), dzis()));
            const inf = [...document.querySelectorAll("[data-dopytaj-info]")].find((e) => e.dataset.dopytajInfo === t.dataset.dopytaj);
            if (inf) inf.textContent = "Skopiowano — wklej w ten sam czat.";
            return;
        }
        if (t.id === "zad-wyczysc") { if (window.confirm("Wyczyścić wybór spółek do zadania AI?")) { ZAD.ustaw(localStorage, []); render(); } return; }
        if (t.id === "zad-pobierz") {
            const z = await zadanieTeraz(), a = document.createElement("a");
            a.href = URL.createObjectURL(new Blob([JSON.stringify(z, null, 1)], { type: "application/json" }));
            a.download = `fundamenta-zadanie-${z.zadanie}.json`; document.body.appendChild(a); a.click(); a.remove();
            setTimeout(() => URL.revokeObjectURL(a.href), 2000);
            $("zad-kop").textContent = `Pobrano zadanie ${z.zadanie} — teraz skopiuj wiadomość do czatu.`;
        } else if (t.id === "zad-kopiuj" || t.id === "zad-tekst") {
            const z = await zadanieTeraz();
            await kopiuj(ZAD.wiadomosc(z, t.id === "zad-tekst"));
            $("zad-kop").textContent = t.id === "zad-tekst" ? `Skopiowano wiadomość z całym zadaniem ${z.zadanie}.` : `Skopiowano wiadomość (zadanie ${z.zadanie}) — dołącz do niej pobrany plik.`;
        } else if (t.id === "zad-wczytaj") {
            $("zad-blad").hidden = true;
            const f = [...$("zad-plik").files];
            wczytajWyniki(f.length ? (await Promise.all(f.map((x) => x.text()))).join("\n") : $("zad-odp").value);
        }
    });
    $("prz-zad-tresc").addEventListener("change", (e) => {
        if (e.target.id === "zad-zakres") { mom.zakres = e.target.value; zapiszMom(); render(); }
        else if (e.target.id === "zad-plik" && e.target.files.length) { $("zad-blad").hidden = true; Promise.all([...e.target.files].map((f) => f.text())).then((l) => wczytajWyniki(l.join("\n"))); }
    });

    function lista(tytul, l, klasa) {
        if (!l.length) return "";
        return `<div class="prz-blok"><h4>${tytul}</h4><ul class="male">${l.slice(0, 10).map((e) => `<li class="${klasa || ""}">${esc(e.t)}${e.n > 1 ? ` <span class="prz-n" title="tyle modeli to wskazało">×${e.n}</span>` : ""}</li>`).join("")}</ul></div>`;
    }

    // osobne listy USA i GPW (użytkownik, grudzień 2026: „dla GPW też zrób taką listę, ale osobno”)
    let momWsz = [];
    const listaInfo = {};
    function momHTML(wsz) {
        momWsz = wsz;
        $("prz-mom-slabe").checked = !!mom.slabe;
        $("prz-mom-pozna").checked = !!mom.bezPoznej;
        ["USA", "GPW"].forEach((rk) => { $("prz-mom-" + rk.toLowerCase()).innerHTML = momTabela(wsz, rk); });
    }
    // twarde dane ruchu (metoda.ruch): faza, fundamenty, SMA10 i liczba akcji — z karty, jeśli wczytana, inaczej z wiersza listy
    function ruchKomorka(w, r) {
        const ru = r && r.kk && r.kk.metoda && r.kk.metoda.ruch;
        if (!ru) return w.fr || w.fd ? M.ruchSkrot({ faza: w.fr, fundamenty: w.fd }) : '<span class="mut">–</span>';
        const zn = [ok(ru.nad_sma10) ? `SMA10 ${pct(ru.nad_sma10, 0)}` : "", ok(ru.od_dolka) ? `od dołka ${pct(ru.od_dolka, 0)}` : "",
            ok(ru.akcje_rr) ? `akcje r/r ${pct(ru.akcje_rr, 1)}` : ""].filter(Boolean);
        return `${M.ruchSkrot(ru)}<br><small class="mut">${zn.join(" · ")}</small>`;
    }
    function momTabela(wsz, rynek) {
        const top = topMom(rynek);
        if (!top.length) return '<p class="mut">Brak notowań z 6 miesięcy.</p>';
        const rk = rynek.toLowerCase();
        const spolki = top.map((w) => {
            const r = wsz.find((x) => id(x.p) === rynek + ":" + w.t), o = r && r.kk && r.kk.metoda;
            return { t: w.t, opis: `${w.n || w.t}${w.s ? ` (${w.s}${w.i ? " / " + w.i : ""})` : ""}`,
                rz: (o && AI.rozjazd(o, true)) || { r6: w.r6, r1: w.r1, r3: null, werdykt: w.wd || "", slabe: [], ruch: null } };
        });
        const promptListy = `<details class="prz-prompt prz-lista-prompt"${listaInfo[rk] ? " open" : ""}><summary><b>Jeden prompt dla całej listy (${top.length} spółek)</b> — katalizatory, faza ruchu, ryzyka końca, ranking potencjału</summary>
          <p class="male mut">Najlepiej w modelu z wyszukiwaniem w sieci (np. ChatGPT Deep Research). Prompt zawiera dzisiejszą datę i nasze twarde dane każdej spółki. Odpowiedź rozdzieli się na spółki i pojawi w kolumnie „Co widzi rynek” oraz na karcie każdej z nich.</p>
          <textarea class="ai" id="prz-lista-prompt-${rk}" readonly>${esc(AI.promptLista(spolki, rynek, dzis()))}</textarea>
          <p><button data-lista-kopiuj="${rk}">Kopiuj prompt</button> <span class="mut male" id="prz-lista-kop-${rk}"></span></p>
          <textarea class="ai" id="prz-lista-odp-${rk}" placeholder='{"model": "…", "ranking": […], "spolki": [{"ticker": "…", "kurs_vs_fundamenty": {…}, "sentyment": {…}}]}'></textarea>
          <p><label class="male">Model <input id="prz-lista-model-${rk}" type="text" placeholder="np. ChatGPT Deep Research" style="width:240px"></label>
            <button class="glowny" data-lista-dodaj="${rynek}">Dodaj odpowiedź dla listy</button></p>
          <p class="blad" id="prz-lista-blad-${rk}" hidden></p><p class="male plus" id="prz-lista-info-${rk}">${esc(listaInfo[rk] || "")}</p></details>`;
        const kl = (x) => ok(x) ? (x >= 0 ? "plus" : "minus") : "";
        const wszystkie = top.every((w) => ZAD.wybrane(localStorage).includes(rynek + ":" + w.t));
        return `<p class="male"><button class="link" data-zad-lista="${rynek}" data-zaznacz="${wszystkie ? "0" : "1"}">${wszystkie ? "Odznacz listę w zadaniu AI" : `Zaznacz całą listę do zadania AI (${top.length})`}</button></p>
          <div class="tabela-wrap"><table class="mob-karty"><thead><tr><th class="c-zad" title="Do zadania zbiorczego dla AI">AI</th><th>#</th><th>Spółka</th><th class="n">6 m</th><th class="n">12 m</th><th>Ruch (twarde dane)</th><th>Metoda</th><th>Co widzi rynek (AI)</th><th>Analiza miękka</th><th></th></tr></thead><tbody>${top.map((w, i) => {
            const r = wsz.find((x) => id(x.p) === rynek + ":" + w.t), kl2 = AI.kursy(miekkie()[rynek + ":" + w.t]), x = kl2[0], sk = AI.kursSkrot(kl2), sn = AI.sentymenty(miekkie()[rynek + ":" + w.t])[0];
            const UZ = { tak: "tak", czesciowo: "częściowo", nie: "nie", nie_wiem: "nie wiadomo" };
            return `<tr class="${otwarte.id === rynek + ":" + w.t && rozwSekcja === "mom-" + rk ? "prz-otw" : ""}">${zazn(rynek + ":" + w.t)}<td data-l="#">${i + 1}</td>
              <td class="firma c-firma"><a href="spolka.html?t=${encodeURIComponent(w.t)}&r=${rynek.toLowerCase()}"><b>${esc(w.n || w.t)}</b></a><small>${esc(w.t)} · ${esc(w.s || "")}${pozycje.some((p) => p.market === rynek && p.t === w.t) ? " · w portfelu" : ""}</small></td>
              <td class="n ${kl(w.r6)}" data-l="6 m"><b>${pct(w.r6, 0)}</b></td><td class="n ${kl(w.r1)}" data-l="12 m">${pct(w.r1, 0)}</td>
              <td data-l="Ruch">${ruchKomorka(w, r)}</td>
              <td class="c-wd" data-l="Metoda">${pill(WERDYKT, w.wd)}</td>
              <td data-l="Co widzi rynek">${x ? `<small>${sk.potencjal != null || sk.kat ? `${sk.potencjal != null ? `potencjał <b>${String(sk.potencjal).replace(".", ",")}/5</b>` : ""}${sk.kat ? ` · katalizator ${sk.kat.potwierdzony ? '<b class="plus">✓</b>' : '<b class="minus" title="bez linku do źródła">?</b>'}${sk.kat.typ === "binarny" ? " binarny" : ""}` : ""}${sk.modeli ? ` · obserwuj ${sk.obserwuj}/${sk.modeli}` : ""}<br>` : ""}${x.powody && x.powody[0] ? `<b>${esc(x.powody[0].powod)}</b><br>` : ""}${esc(AI.CHARAKTER[x.charakter] || "–")}${x.okazja ? ` · okazja: <b>${UZ[x.okazja.ocena] || "?"}</b>` : ""}${kl2.length > 1 ? ` · ${kl2.length} mod.` : ""}${sn && sn.nast ? `<br>sentyment: <b>${esc(AI.NASTAWIENIE[sn.nast])}</b>${sn.newsy[0] && sn.newsy[0].znaczenie === "przelomowe" ? " · news przełomowy" : ""}` : ""}${x.obs && x.obs.decyzja ? `<br>AI: <b>${x.obs.decyzja === "obserwuj" ? "obserwuj" : "nie"}</b>` : ""}${sk.cel && sk.cel.srednia ? `<br>cel rynku ${String(sk.cel.srednia).replace(".", ",")} ${esc(sk.cel.waluta)}${ok(w.cena) ? ` (${sk.cel.srednia >= w.cena ? "+" : ""}${Math.round((sk.cel.srednia / w.cena - 1) * 100)}%)` : ""}` : ""}${sk.termin ? `<br>sprawdź: <b>${esc(sk.termin.data)}</b> — ${esc(sk.termin.zdarzenie)}` : ""}</small>` : '<span class="mut">jeszcze nie pytano</span>'}</td>
              <td data-l="Analiza miękka">${r ? miekkaHTML(r) : ""}</td>
              <td class="c-gw">${btnAnalizuj(rynek + ":" + w.t, "mom-" + rk)}</td></tr>${rozwiniecie(r, "mom-" + rk, 10)}`;
        }).join("")}</tbody></table></div>${promptListy}`;
    }

    function szczegoly(r) {
        const p = r.p, o = r.kk && r.kk.metoda, ag = r.ag, wal = p.market === "GPW" ? "PLN" : "USD";
        const nazwa = (r.kk && r.kk.n !== p.t && r.kk.n) || p.n || p.t;
        // spoza naszej listy → prompt prosi też o twarde liczby z raportów (pełny raport z AI)
        // analiza miękka już aktualna (np. zrobiona na karcie) → nie pytamy o nią drugi raz, tylko „co widzi rynek”
        // (użytkownik, grudzień 2026: „bez sensu analizować akcję, która już była przeanalizowana jak Allegro”)
        const wm = miekkie()[id(p)], stM = AI.stan(wm, ostKw(r.k)), akt = stM.s === "ok", rz = AI.rozjazd(o, wTop(p)), kl = AI.kursy(wm);
        const tekst = PRZ.prompt(p, r.k, { nazwa, kurs: r.kurs, wynik: r.wynik, waga: r.waga }, AI.czescMiekka(rz, akt), r.k ? null : RAPORT.czescDane(p.market));
        const tekstKurs = akt && rz ? AI.promptKurs(`${nazwa} (ticker ${p.t}, ${p.market === "GPW" ? "GPW" : "giełda USA"}).`, rz) : "";
        const zr = (x) => x.zrodla && x.zrodla.length ? `<small class="mut ai-zr">Źródła: ${x.zrodla.map((z) => /^https?:\/\//.test(z) ? `<a href="${esc(z)}" target="_blank" rel="noopener">${esc(z)}</a>` : esc(z)).join(" · ")}</small>` : "";
        const sl = AI.sentymenty(wm);
        const blokMiekki = (wm && wm.ai) || kl.length || sl.length || rz ? `<div class="prz-miekka"><h3>Analiza miękka i co widzi rynek</h3>
            <p>${miekkaHTML(r)} ${r.kk ? `<a href="${link(r)}#k4">odpowiedzi i Twoje decyzje na karcie →</a>` : ""}${akt ? ' <small class="mut">— aktualna, nie trzeba jej powtarzać</small>' : ""}</p>
            ${AI.sentymentHTML(sl, esc)}
            ${kl.length ? `<div class="ai-kurs">${AI.kursKarty(kl, esc, zr, r.kurs, null, r.kk && r.kk.metoda && r.kk.metoda.ruch)}</div>
              ${kl.filter((x) => x.osobno).map((x) => `<button class="link" data-usun-kurs="${esc(x.model)}">usuń wyjaśnienie ${esc(x.model)}</button>`).join(" ")}`
            : rz ? `<p class="mut male">Kurs ${pct(rz.r6 ?? rz.r1, 0)} w ${rz.r6 != null ? "6" : "12"} miesięcy — jeszcze nie pytano AI, co widzi rynek.</p>` : ""}
            ${tekstKurs ? `<details class="prz-prompt" ${kl.length ? "" : "open"}><summary>${kl.length ? "Odśwież lub dodaj model: co widzi rynek" : "Zapytaj AI tylko: co widzi rynek (krótki prompt)"}</summary>
              <textarea class="ai" id="prz-kurs-prompt" readonly>${esc(tekstKurs)}</textarea>
              <p><button id="prz-kurs-kopiuj">Kopiuj prompt</button> <span class="mut male" id="prz-kurs-kop"></span></p>
              <textarea class="ai" id="prz-kurs-odp" placeholder='{"model": "…", "kurs_vs_fundamenty": {…}}'></textarea>
              <p><label class="male">Model <input id="prz-kurs-model" type="text" placeholder="np. Claude, ChatGPT, Gemini" style="width:220px"></label>
                <button class="glowny" id="prz-kurs-dodaj">Dodaj wyjaśnienie</button></p>
              <p class="blad" id="prz-kurs-blad" hidden></p></details>` : ""}</div>` : "";
        const uwagi = [];
        if (ag && o) {
            const sm = o.sprzedaz.filter((c) => c.s === "nie");
            if (sm.length && ag.decyzja === "dokup") uwagi.push("Metoda pokazuje sygnał sprzedaży, a AI radzi dokupić — przeczytaj uzasadnienie i raport.");
            if (!sm.length && o.werdykt === "spelnia" && ["sprzedaj", "czesc"].includes(ag.decyzja)) uwagi.push("Metoda nie widzi sygnału sprzedaży w liczbach — AI opiera się na czymś spoza sprawozdań; sprawdź, na czym.");
        }
        if (ag && ag.decyzja === "dokup" && r.waga && r.waga > 2 / CEL) uwagi.push(`Pozycja ma już ${pct(r.waga, 1, false)} portfela — ponad dwa razy więcej niż równa waga przy ${CEL} spółkach.`);
        if (!r.k && ag && !r.ai) uwagi.push("Odpowiedź nie zawiera pola „dane_finansowe” — skopiuj aktualny prompt (prosi o liczby z raportów) i wklej odpowiedź ponownie, żeby powstała karta z metodą.");
        if (r.st === "stara") uwagi.push("Od ostatniej analizy był nowy raport kwartalny (lub minął kwartał) — uruchom prompt ponownie.");
        const syg = SYGNALY.map(([k, n]) => {
            const m = o && o.sprzedaz.find((c) => c.k === k), a = ag && ag.sygnaly[k];
            return `<tr><td>${esc(n)}</td><td>${m ? pill(M.SPRZEDAZ, m.s) : '<span class="mut">–</span>'}</td>
              <td>${a && a.z ? `<span class="pill ${a.tak ? (a.tak * 2 > a.z ? "zly" : "uwaga") : "dobry"}">${a.tak ? "!" : "✓"} ${a.tak} z ${a.z} modeli</span>` : '<span class="mut">–</span>'}</td></tr>`;
        }).join("");
        const modele = r.odp.map((x, i) => `<tr>
            <td><b>${esc(x._model || x.model || "model " + (i + 1))}</b><small class="mut"> ${esc(x._data || "")}</small></td>
            <td>${lp(DECYZJA, x.decyzja)}<br><small class="mut">pewność ${PEW[x.pewnosc] || "–"}</small></td>
            <td>${lp(TEZA, x.teza.ocena)}</td>
            <td class="male">${esc(x.wyniki.okres)}: przych. ${p100(x.wyniki.przychody)}, EBIT ${p100(x.wyniki.ebit)}, zysk ${p100(x.wyniki.zysk)}${x.wyniki.vs ? `<br><span class="mut">vs oczekiwania: ${esc({ powyzej: "powyżej", ponizej: "poniżej" }[x.wyniki.vs] || x.wyniki.vs)}</span>` : ""}</td>
            <td>${lp(WYC, x.wycena.ocena)}<br><small class="mut">C/Z ${x.wycena.cz ?? "–"} · wzrost ${p100(x.wycena.wzrost)}</small></td>
            <td>${lp(BIL, x.bilans.ocena)}</td>
            <td class="n">${x.cel.srednia != null ? cena(x.cel.srednia, wal) : "–"}</td>
            <td class="c-gw"><button data-usun-odp="${x._i}" aria-label="Usuń odpowiedź">✕</button></td></tr>`).join("");
        return `<div id="prz-szczegoly" class="prz-szczegoly" data-id="${esc(id(p))}" data-kw="${esc(ostKw(r.k))}">
          <div class="prz-nag"><h2>${esc(nazwa)} <small class="mut">${esc(p.t)} · ${p.market}</small></h2>${lp(STAN, r.st)}
            ${r.kk ? `<a href="${link(r)}">karta spółki${r.ai ? " (dane z AI)" : ""} →</a>` : ""}
            ${r.odp.length || (miekkie()[id(p)] || {}).ai ? '<button class="link" id="prz-reset" title="Usuwa odpowiedzi wszystkich modeli tej spółki — tu i w analizie miękkiej na karcie">↺ Resetuj analizę AI</button>' : ""}
            ${p.market !== "GPW" ? `<a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(p.t)}&type=10-&owner=include&count=40" target="_blank" rel="noopener">raporty SEC →</a>` : ""}</div>
          ${ag ? `<div class="prz-wynik">
              <div class="liczba"><small>Konsensus AI</small><b>${lp(DECYZJA, ag.decyzja)}</b><small>${ag.n > 1 ? `${Math.round(ag.zgoda * 100)}% zgody (ważone pewnością) · ${Object.entries(ag.glosy).map(([k, v]) => `${DECYZJA[k].t} ${v}`).join(", ")}` : "jedna odpowiedź — dodaj drugi model, żeby sprawdzić zgodność"}</small></div>
              <div class="liczba"><small>Metoda (liczby z raportów${r.ai ? " przepisane przez AI" : ""})</small><b>${o ? pill(WERDYKT, o.werdykt) + (r.ai ? " " + zAI : "") : '<span class="mut">spoza listy — brak liczb w odpowiedzi</span>'}</b>${r.ai ? `<small>${r.ai.ai.kontrole.filter((x) => x.s === "uwaga").length} uwag do spójności liczb · <a href="${link(r)}">sprawdź na karcie →</a></small>` : ""}</div>
              <div class="liczba"><small>Analiza miękka (krok 5)</small><b>${miekkaHTML(r)}</b><small>${r.kk ? `<a href="${link(r)}#k4">potwierdź odpowiedzi na karcie →</a>` : "spółka spoza listy — wklej odpowiedź z liczbami, powstanie karta"}</small></div>
              <div class="liczba"><small>Teza · wycena · bilans</small><b>${lp(TEZA, ag.teza.wartosc)} ${lp(WYC, ag.wycena.wartosc)} ${lp(BIL, ag.bilans.wartosc)}</b></div>
              <div class="liczba"><small>Cena docelowa (mediana) vs kurs</small><b>${ag.cel.srednia != null ? cena(ag.cel.srednia, wal) : "–"}</b><small>${ag.cel.niska != null ? `${cena(ag.cel.niska, wal)} – ${cena(ag.cel.wysoka, wal)}` : ""}${ag.cel.srednia != null && r.kurs ? ` · ${pct(ag.cel.srednia / r.kurs - 1)} od ${cena(r.kurs, wal)}` : ""}</small></div>
            </div>` : ""}
          ${uwagi.map((u) => `<p class="prz-uwaga">⚠ ${esc(u)}</p>`).join("")}
          ${blokMiekki}
          ${ag ? `<h3>Sygnały sprzedaży</h3><div class="tabela-wrap"><table><thead><tr><th>Sygnał</th><th>Metoda (dane)</th><th>Modele AI</th></tr></thead><tbody>${syg}</tbody></table></div>
            <h3>Odpowiedzi modeli</h3><div class="tabela-wrap"><table><thead><tr><th>Model</th><th>Decyzja</th><th>Teza</th><th>Ostatnie wyniki r/r</th><th>Wycena</th><th>Bilans</th><th class="n">Cel</th><th></th></tr></thead><tbody>${modele}</tbody></table></div>
            <div class="prz-siatka">${lista("Za trzymaniem / dokupieniem", ag.za, "plus")}${lista("Za sprzedażą", ag.przeciw, "minus")}${lista("Ryzyka", ag.ryzyka)}${lista("Katalizatory", ag.katalizatory)}${lista("Do sprawdzenia w następnym raporcie", ag.sledzic)}</div>
            ${r.odp.filter((x) => x.podsumowanie).map((x) => `<p class="male"><b>${esc(x._model || x.model || "Model")}:</b> ${esc(x.podsumowanie)}</p>`).join("")}
            <details class="tabela"><summary>Uzasadnienia i źródła</summary>${r.odp.map((x) => `<div class="prz-blok male"><h4>${esc(x._model || x.model || "Model")}</h4>
              <p><b>Teza:</b> ${esc(x.teza.uzasadnienie)}<br><b>Wyniki:</b> ${esc(x.wyniki.komentarz)}<br><b>Prognozy zarządu:</b> ${esc(x.prognozy.guidance)} ${x.prognozy.zmiana ? `(${esc(x.prognozy.zmiana)})` : ""}<br><b>Wycena:</b> ${esc(x.wycena.uzasadnienie)}<br><b>Bilans:</b> ${esc(x.bilans.uzasadnienie)}</p>
              ${SYGNALY.map(([k, n]) => x.sygnaly[k] ? `<p><b>${esc(n)}:</b> ${x.sygnaly[k].jest ? "tak" : x.sygnaly[k].jest === false ? "nie" : "?"} — ${esc(x.sygnaly[k].uzasadnienie)}</p>` : "").join("")}
              ${x.zrodla.length ? `<ul>${x.zrodla.map((z) => `<li>${/^https?:\/\//.test(z) ? `<a href="${esc(z)}" target="_blank" rel="noopener">${esc(z)}</a>` : esc(z)}</li>`).join("")}</ul>` : '<p class="minus">Model nie podał źródeł — traktuj odpowiedź ostrożnie.</p>'}</div>`).join("")}</details>` : ""}
          <details class="prz-prompt" ${(ag && r.st === "ok") || (p.mom && tekstKurs) ? "" : "open"}><summary>${ag ? "Dodaj kolejny model lub odśwież analizę" : p.mom && tekstKurs ? "Pełna analiza: czy kupić (decyzja, wyniki, wycena)" : "1. Skopiuj prompt i wklej do modelu AI z dostępem do internetu"}${akt ? " — bez ponownej analizy miękkiej" : ""}</summary>
            <textarea class="ai" id="prz-prompt" readonly>${esc(tekst)}</textarea>
            <p><button id="prz-kopiuj">Kopiuj prompt</button> <span class="mut male" id="prz-kop"></span></p>
            <p class="male">2. Wklej odpowiedź (sam JSON albo całą odpowiedź — aplikacja znajdzie JSON):</p>
            <textarea class="ai" id="prz-odp" placeholder='{"model": "…", "decyzja": "trzymaj", …}'></textarea>
            <p><label class="male">Model <input id="prz-model" type="text" placeholder="np. Claude, ChatGPT, Gemini" style="width:220px"></label>
              <button class="glowny" id="prz-dodaj">Dodaj odpowiedź</button></p>
            <p class="blad" id="prz-blad" hidden></p>
          </details>
          <p><button data-otworz="${esc(id(p))}" data-sekcja="${rozwSekcja}">Zwiń analizę ▲</button></p></div>`;
    }

    const otworz = (e) => {
        const u = e.target.closest("[data-usun-obs]");
        if (u) {
            if (!window.confirm("Usunąć spółkę z listy do analizy? Zapisane odpowiedzi AI zostaną (wrócą po ponownym dodaniu).")) return;
            obs = obs.filter((o) => (o.market || "USA") + ":" + o.t !== u.dataset.usunObs); zapiszObs(); render(); return;
        }
        const z = e.target.closest("[data-zad]");
        if (z) { ZAD.przelacz(localStorage, z.dataset.zad); render(); return; }
        const zl = e.target.closest("[data-zad-lista]");
        if (zl) {
            const ids = topMom(zl.dataset.zadLista).map((w) => zl.dataset.zadLista + ":" + w.t), l = ZAD.wybrane(localStorage);
            ZAD.ustaw(localStorage, zl.dataset.zaznacz === "1" ? l.concat(ids) : l.filter((x) => !ids.includes(x)));
            render(); return;
        }
        const b = e.target.closest("[data-otworz]");
        if (!b) return;
        const ot = otwarte.id === b.dataset.otworz && rozwSekcja === b.dataset.sekcja;
        otwarte.sekcja = b.dataset.sekcja || "";
        przewin = true;
        if (ot) history.replaceState(null, "", location.pathname + location.search);
        else history.replaceState(null, "", "#" + encodeURIComponent(b.dataset.otworz));
        render();
    };
    $("prz-lista").addEventListener("click", otworz);
    $("prz-obs").addEventListener("click", otworz);
    // prompt dla całej listy top 10 (etap 3 planu satelity): odpowiedź rozdzielona na spółki → ai_kurs każdej z nich
    const listaKlik = (e) => {
        const kop = e.target.closest("[data-lista-kopiuj]"), dod = e.target.closest("[data-lista-dodaj]");
        if (kop) {
            const rk = kop.dataset.listaKopiuj, t = $("prz-lista-prompt-" + rk);
            t.select(); (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject()).catch(() => document.execCommand("copy"));
            $("prz-lista-kop-" + rk).textContent = "Skopiowano.";
            return;
        }
        if (!dod) return;
        const rynek = dod.dataset.listaDodaj, rk = rynek.toLowerCase(), bl = $("prz-lista-blad-" + rk);
        const roz = AI.rozdzielListe($("prz-lista-odp-" + rk).value, topMom(rynek).map((w) => w.t));
        if (!roz || !roz.spolki.length) { bl.hidden = false; bl.textContent = "Nie znalazłem JSON-a z polem „spolki” i spółkami z tej listy. Wklej całą odpowiedź modelu."; return; }
        const model = $("prz-lista-model-" + rk).value.trim() || roz.model || "model";
        roz.spolki.forEach((sp) => {
            const klucz = rynek + ":" + sp.t, r = momWsz.find((x) => id(x.p) === klucz);
            zapiszMiekka(klucz, AI.dodajOdpowiedz(miekkie()[klucz], sp.tekst, model, ostKw(r && r.k), dzis()));
        });
        listaInfo[rk] = `Dodano odpowiedź modelu ${model} dla ${roz.spolki.length} spółek.${roz.brak.length ? " Bez wpisu: " + roz.brak.join(", ") + "." : ""}${roz.obce.length ? " Spoza listy (pominięte): " + roz.obce.join(", ") + "." : ""}`;
        render();
    };
    $("prz-mom-usa").addEventListener("click", otworz);
    $("prz-mom-gpw").addEventListener("click", otworz);
    $("prz-mom-usa").addEventListener("click", listaKlik);
    $("prz-mom-gpw").addEventListener("click", listaKlik);
    $("prz-mom-slabe").addEventListener("change", (e) => { mom.slabe = e.target.checked; zapiszMom(); render(); });
    $("prz-mom-pozna").addEventListener("change", (e) => { mom.bezPoznej = e.target.checked; zapiszMom(); render(); });
    $("prz-obs-form").addEventListener("submit", (e) => {
        e.preventDefault();
        const t = $("prz-obs-t").value.trim().toUpperCase().replace(/\.WA$/, ""), market = $("prz-obs-r").value;
        if (!t) return;
        if (!obs.some((o) => o.t === t && (o.market || "USA") === market)) obs.push({ t, market, n: $("prz-obs-n").value.trim(), added: dzis() });
        zapiszObs();
        $("prz-obs-t").value = ""; $("prz-obs-n").value = "";
        history.replaceState(null, "", "#" + encodeURIComponent(market + ":" + t));
        otwarte.sekcja = "obs"; przewin = true;
        render();
    });
    document.addEventListener("click", (e) => {
        const s = e.target.closest("#prz-szczegoly");
        if (!s || e.target.closest("[data-otworz]")) return;
        const k = s.dataset.id;
        if (e.target.id === "prz-kopiuj") {
            const t = $("prz-prompt");
            (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject()).catch(() => { t.select(); document.execCommand("copy"); })
                .finally(() => { $("prz-kop").textContent = "skopiowano"; });
        } else if (e.target.id === "prz-kurs-kopiuj") {
            const t = $("prz-kurs-prompt");
            (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject()).catch(() => { t.select(); document.execCommand("copy"); })
                .finally(() => { $("prz-kurs-kop").textContent = "skopiowano"; });
        } else if (e.target.id === "prz-kurs-dodaj") {
            const ai = $("prz-kurs-odp").value, z = AI.znajdzJSON(ai, false, "kurs_vs_fundamenty"), bl = $("prz-kurs-blad");
            if (!z) { bl.hidden = false; bl.textContent = "Nie znalazłem JSON-a z polem „kurs_vs_fundamenty”. Wklej całą odpowiedź modelu."; return; }
            const model = $("prz-kurs-model").value.trim() || String(z.dane.model || "").trim() || "model";
            zapiszMiekka(k, AI.dodajOdpowiedz(miekkie()[k], ai, model, s.dataset.kw || "", dzis()));
            render();
        } else if (e.target.dataset.usunKurs != null) {
            const wm = miekkie()[k], m = e.target.dataset.usunKurs;
            if (wm && window.confirm(`Usunąć wyjaśnienie „co widzi rynek” modelu ${m}?`)) { zapiszMiekka(k, Object.assign({}, wm, { ai_kurs: (wm.ai_kurs || []).filter((x) => x.model !== m) })); render(); }
        } else if (e.target.id === "prz-dodaj") {
            const ai = $("prz-odp").value, d = PRZ.znajdzJSON(ai), bl = $("prz-blad");
            if (!d) {
                // sama analiza miękka albo samo „co widzi rynek” (bez decyzji) → tylko do wspólnej analizy miękkiej
                if (AI.znajdzJSON(ai) || AI.znajdzJSON(ai, false, "kurs_vs_fundamenty")) { zapiszMiekka(k, AI.dodajOdpowiedz(miekkie()[k], ai, $("prz-model").value.trim(), s.dataset.kw || "", dzis())); render(); return; }
                bl.hidden = false; bl.textContent = "Nie znalazłem JSON-a z polem „decyzja”. Wklej całą odpowiedź modelu."; return;
            }
            const model = $("prz-model").value.trim() || String(d.model || "").trim() || "model";
            const w = zapis[k] || (zapis[k] = { odp: [] });
            w.odp = w.odp.filter((o) => o.model !== model);      // ten sam model = nowsza odpowiedź zastępuje starą
            const data = new Date().toISOString().slice(0, 10);
            w.odp.push({ model, data, kw: s.dataset.kw || "", ai });
            zapisz();
            // ta sama odpowiedź z częścią miękką („oceny”) → analiza miękka na karcie i w skanerze; samo „co widzi rynek” → ai_kurs
            if (AI.znajdzJSON(ai) || AI.znajdzJSON(ai, false, "kurs_vs_fundamenty")) zapiszMiekka(k, AI.dodajOdpowiedz(miekkie()[k], ai, model, s.dataset.kw || "", data));
            render();
        } else if (e.target.id === "prz-reset") {
            if (!window.confirm("Zresetować analizę AI tej spółki? Usunę odpowiedzi wszystkich modeli — tutaj i w analizie miękkiej na karcie (krok 5). Potem wklejasz nowe od zera.")) return;
            const decyzje = window.confirm("Usunąć też Twoje decyzje w analizie miękkiej (✓ / ½ / ✕ i oceny ryzyk)?\nOK = usuń wszystko, Anuluj = zostaw Twoje decyzje.");
            delete zapis[k]; zapisz();
            const wm = miekkie()[k]; if (wm) zapiszMiekka(k, AI.resetuj(wm, decyzje));
            render();
        } else if (e.target.dataset.usunOdp != null) {
            const w = zapis[k], x = w && w.odp[+e.target.dataset.usunOdp];
            if (x && window.confirm(`Usunąć odpowiedź modelu ${x.model}? Zniknie też z analizy miękkiej na karcie spółki.`)) {
                w.odp.splice(+e.target.dataset.usunOdp, 1); zapisz();
                const wm = miekkie()[k]; if (wm) zapiszMiekka(k, AI.usunModel(wm, x.model));
                render();
            }
        }
    });
    window.addEventListener("hashchange", render);
    Promise.all([
        fetch("data/lista.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).then((d) => { usdpln = d.usdpln || null; wiersze.USA = d.rows || []; }).catch(() => {}),
        fetch("data/gpw.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).then((d) => { wiersze.GPW = d.rows || []; }).catch(() => {}),
        fetch("data/indeksy.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).then((d) => { IX = d || {}; }).catch(() => {}),
    ]).finally(render);
})();
