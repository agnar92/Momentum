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
    // jeden plik na trzech stronach (grudzień 2026, zakładka „Analiza” rozdzielona): Portfel = analiza pozycji (#prz-lista), skaner = spółki spoza
    // listy (#prz-obs), Momentum = top 10 USA / GPW (#prz-mom-*); każda strona ma własny panel szczegółów #prz-szczegoly
    const strona = { pf: !!$("prz-lista"), obs: !!$("prz-obs"), mom: !!$("prz-mom-usa") };
    const na = (el, ev, f) => { const e = $(el); if (e) e.addEventListener(ev, f); };
    const MOM_N = 10, KEY_MOM = "fundamenta_przeglad_mom_v1";
    let wiersze = { USA: [], GPW: [] }, mom = { slabe: false };
    try { mom = Object.assign(mom, JSON.parse(localStorage.getItem(KEY_MOM)) || {}); } catch { /* domyślnie */ }
    const zapiszMom = () => { try { localStorage.setItem(KEY_MOM, JSON.stringify(mom)); } catch { /* tryb prywatny */ } };
    // USA (użytkownik, grudzień 2026, po testach w research, etapy 204–210): KAT — kąt linii z 30 tygodni, ≥ 10 mld USD, beta < 2; GPW: cała lista po 6 miesiącach
    const topMom = (rynek) => rynek === "USA" ? KAT.ranking(wiersze.USA).slice(0, KAT.KUP) : wiersze[rynek].filter((w) => ok(w.r6) && (!mom.slabe || w.wd === "odrzuc") && (!mom.bezPoznej || w.fr !== "pozna")).sort((a, b) => b.r6 - a.r6).slice(0, MOM_N);
    const momPoz = () => ["USA", "GPW"].flatMap((rk) => topMom(rk).map((w) => ({ t: w.t, market: rk, n: w.n, shares: 0, cost: 0, thesis: "", added: null, obs: true, mom: true })));
    // „do odświeżenia” tylko dla portfela i krótkiej listy (audyt, grudzień 2026); spółki tylko obserwowane — starsza analiza wystarcza
    const pilnuj = (p) => !AI.naLiscieRocznej(id(p)) && (!p.obs || wiersze[p.market === "GPW" ? "GPW" : "USA"].some((w) => w.t === p.t && w.kl));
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
        if (strona.mom) momPoz().forEach((m) => { if (!wsz.some((p) => id(p) === id(m))) wsz.push(m); });
        const k = await Promise.all(wsz.map(karta));
        const w = wsz.map((p, i) => {
            const ai = kartaAI(p, k[i]), kk = k[i] || ai;
            const m = (kk && kk.m) || {}, odp = odpowiedzi(p), ag = PRZ.agreguj(odp);
            const kurs = ok(m.price) ? m.price : ag && ag.kurs;
            const wart = kurs && p.shares ? kurs * p.shares * (p.market === "GPW" ? 1 : usdpln || 0) : null;
            return { p, k: k[i], ai, kk, kurs, wart, wynik: kurs && p.cost ? kurs / p.cost - 1 : null, odp, ag, st: ((s) => s === "stara" && AI.naLiscieRocznej(id(p)) ? "ok" : s)(PRZ.stan(zapis[id(p)], ostKw(k[i]), dzis())) };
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
        AI.ustawRynek(r.p.market);
        return AI.znacznik(AI.stan(w, ostKw(r.k), pilnuj(r.p)), esc) + AI.znacznikRyzyk(AI.ryzykaWpisu(w), esc);
    };

    const link = (r) => `spolka.html?t=${encodeURIComponent(r.p.t)}&r=${r.p.market.toLowerCase()}`;
    const zAI = '<span class="ai-zn" title="Liczby przepisane przez AI z raportów — sprawdź źródła na karcie">dane z AI</span>';
    function wierszHTML(r) {
        const o = r.kk && r.kk.metoda, syg = o ? o.sprzedaz.filter((c) => c.s === "nie").length : 0;
        return `<tr>
              <td class="firma c-firma">${r.kk ? `<a href="${link(r)}"><b>${esc(r.kk.n || r.p.t)}</b></a>` : `<b>${esc(r.p.n || r.p.t)}</b>`}<small>${esc(r.p.t)} · ${r.p.market}${r.k ? "" : " · spoza listy"}</small></td>
              ${r.p.obs ? "" : `<td class="n ${ok(r.wynik) ? (r.wynik >= 0 ? "plus" : "minus") : ""}" data-l="Wynik">${pct(r.wynik)}</td>
              <td data-l="Waga">${r.waga ? pct(r.waga, 1, false) : "–"}</td>`}
              <td class="c-wd" data-l="Metoda">${o ? M.werdyktPill(o.werdykt, r.ai) + (r.ai ? " " + zAI : "") + (syg ? ` <small class="minus">⚠ ${syg} sygn. sprzedaży</small>` : "") : `<span class="mut">${r.k ? "brak danych" : "brak — wklej odpowiedź AI z liczbami"}</span>`}</td>
              <td class="c-szer" data-l="AI">${konsensus(r.ag)}</td>
              <td data-l="Analiza">${lp(STAN, r.st)}</td>
              <td class="c-szer" data-l="Analiza miękka">${miekkaHTML(r)}</td>
              <td class="c-gw"><button class="glowny" data-otworz="${esc(id(r.p))}">Analizuj</button>${r.p.obs ? ` <button class="link" data-usun-obs="${esc(id(r.p))}" aria-label="Usuń z listy">usuń</button>` : ""}</td></tr>`;
    }
    async function render() {
        const wsz = await dane(), w = wsz.filter((r) => !r.p.obs), wo = wsz.filter((r) => r.p.obs && !r.p.mom);
        if (strona.mom) momHTML(wsz);
        if (strona.obs) $("prz-obs").innerHTML = wo.length ? `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th>Metoda</th><th>AI: konsensus</th><th>Analiza</th><th>Analiza miękka</th><th></th></tr></thead><tbody>${wo.map(wierszHTML).join("")}</tbody></table></div>` : "";
        const n = w.length, akt = w.filter((r) => r.st === "ok").length, dosp = w.filter((r) => r.ag && ["sprzedaj", "czesc"].includes(r.ag.decyzja)).length;
        if (strona.pf) $("prz-podsum").innerHTML = `
          <div class="liczba"><small>Spółki w portfelu</small><b>${n}</b></div>
          <div class="liczba"><small>Aktualna analiza AI</small><b>${akt} / ${n}</b></div>
          <div class="liczba"><small>AI: sprzedaj lub sprzedaj część</small><b class="${dosp ? "minus" : ""}">${dosp}</b></div>
          <div class="liczba"><small>Spoza listy skanera</small><b>${w.filter((r) => !r.k).length}</b></div>`;
        const wybr = decodeURIComponent(location.hash.slice(1)), r = wsz.find((x) => id(x.p) === wybr);
        if (r) szczegoly(r); else $("prz-szczegoly").hidden = true;
        // telefon: szczegóły jako pełny ekran nad listą (bez przewijania strony w górę i w dół), zamykane „← Wróć do listy” lub wstecz
        document.body.classList.toggle("prz-panel", !!r);
        if (!strona.pf) return;
        if (!n) { $("prz-lista").innerHTML = '<p class="mut">Portfel jest pusty — dodaj spółki powyżej.</p>'; return; }
        $("prz-lista").innerHTML = `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th class="n">Wynik</th><th>Waga</th><th>Metoda</th><th>AI: konsensus</th><th>Analiza</th><th>Analiza miękka</th><th></th></tr></thead><tbody>${w.map(wierszHTML).join("")}</tbody></table></div>`;
    }

    function lista(tytul, l, klasa) {
        if (!l.length) return "";
        return `<div class="prz-blok"><h4>${tytul}</h4><ul class="male">${l.slice(0, 10).map((e) => `<li class="${klasa || ""}">${esc(e.t)}${e.n > 1 ? ` <span class="prz-n" title="tyle modeli to wskazało">×${e.n}</span>` : ""}</li>`).join("")}</ul></div>`;
    }

    // czytelna komórka „Co widzi rynek”: każda linia ma etykietę (użytkownik, grudzień 2026: „nie widzę jasnej analizy … nie wyjaśnia fazy … kluczowe odniesienia pomijane”)
    const TYP_KAT = { binarny: "binarny — kurs zależy od jednego zdarzenia", jednorazowy: "jednorazowy", trwaly: "trwała zmiana biznesu" };
    const FAZA_OPIS = { wczesna: "wczesna", srodkowa: "środkowa", pozna: "późna" };
    function rynekKomorka(w, x, kl2, sk, sn) {
        if (!x) return '<span class="mut">jeszcze nie pytano</span>';
        const UZ = { tak: "tak", czesciowo: "częściowo", nie: "nie", nie_wiem: "nie wiadomo" };
        const lnk = (u) => /^https?:\/\//.test(u || "") ? ` <a href="${esc(u)}" target="_blank" rel="noopener" title="${esc(u)}">źródło</a>` : "";
        const w1 = (et, tr) => tr ? `<li><span class="mut">${et}:</span> ${tr}</li>` : "";
        const g = x.glowny || (x.powody && x.powody[0] ? { powod: x.powody[0].powod, data: x.powody[0].data, zrodlo: "", ile: "" } : null);
        const kat = x.kat;
        const fazaAI = x.faza ? `<b>${FAZA_OPIS[x.faza.faza] || "?"}</b>${x.faza.uzasadnienie ? ` — ${esc(x.faza.uzasadnienie)}` : ""}` : "";
        const fazaTw = w.fr ? `twarde dane: <b>${FAZA_OPIS[w.fr] || "?"}</b> (od dołka, SMA10, emisja akcji)` : "";
        const fund = x.fund && x.fund.ocena ? `<b>${UZ[x.fund.ocena] || "?"}</b>${x.fund.kiedy ? ` (${esc(x.fund.kiedy)})` : ""}${x.fund.uzasadnienie ? ` — ${esc(x.fund.uzasadnienie)}` : ""}` : "";
        const kluczowe = (x.kluczowe || []).slice(0, 4).map((z) => `<li>${esc(z.tytul || z.link)}${z.data ? ` <span class="mut">(${esc(z.data)})</span>` : ""}${lnk(z.link)}${z.wazne ? ` — ${esc(z.wazne)}` : ""}</li>`).join("");
        const reszta = (x.powody || []).slice(g && !x.glowny ? 1 : 0, 4).map((p) => `<li>${esc(p.powod)}${p.data ? ` <span class="mut">(${esc(p.data)})</span>` : ""}${p.wplyw ? ` · wpływ ${esc(p.wplyw === "duzy" ? "duży" : p.wplyw === "sredni" ? "średni" : "mały")}` : ""}${p.widac ? ` · w wynikach: ${UZ[p.widac] || p.widac}` : ""}</li>`).join("");
        const cel = sk.cel && sk.cel.srednia ? `${String(sk.cel.srednia).replace(".", ",")} ${esc(sk.cel.waluta)}${ok(w.cena) ? ` (${sk.cel.srednia >= w.cena ? "+" : ""}${Math.round((sk.cel.srednia / w.cena - 1) * 100)}% względem kursu)` : ""}` : "";
        return `<ul class="male rynek-lista">
          ${w1("Co pcha cenę", g ? `<b>${esc(g.powod)}</b>${g.data ? ` <span class="mut">(${esc(g.data)})</span>` : ""}${g.ile ? ` · tłumaczy: ${esc(g.ile)}` : ""}${lnk(g.zrodlo)}` : '<span class="minus">AI nie wskazało konkretnej przyczyny — odpowiedź do powtórzenia</span>')}
          ${w1("Katalizator", kat ? `${esc(kat.co)}${kat.data ? ` <span class="mut">(${esc(kat.data)})</span>` : ""} · ${esc(TYP_KAT[kat.typ] || "typ nieznany")} · ${kat.potwierdzony ? '<b class="plus">potwierdzony źródłem</b>' : '<b class="minus">niepotwierdzony (brak linku)</b>'}${lnk(kat.zrodlo)}` : "")}
          ${w1("Charakter ruchu", `${esc(AI.CHARAKTER[x.charakter] || "–")}${x.okazja && x.okazja.ocena ? ` · okazja przed wynikami: <b>${UZ[x.okazja.ocena] || "?"}</b>` : ""}`)}
          ${w1("Faza (AI)", fazaAI)}${w1("Faza", fazaTw)}
          ${w1("Wyniki już to pokazują?", fund)}
          ${w1("Sentyment", sn && sn.nast ? `<b>${esc(AI.NASTAWIENIE[sn.nast])}</b>${sn.newsy[0] && sn.newsy[0].znaczenie === "przelomowe" ? " · news przełomowy" : ""}` : "")}
          ${w1("Cel analityków", cel)}
          ${w1("Następny termin", sk.termin ? `<b>${esc(sk.termin.data)}</b> — ${esc(sk.termin.zdarzenie)}` : "")}
          ${w1("Ocena AI", `${sk.potencjal != null ? `potencjał <b>${String(sk.potencjal).replace(".", ",")}/5</b>` : ""}${sk.modeli ? ` · obserwować: <b>${sk.obserwuj}/${sk.modeli}</b>` : ""}${kl2.length > 1 ? ` · ${kl2.length} modele` : ""}`)}
        </ul>${reszta ? `<details class="male"><summary>Inne powody wzrostu</summary><ul>${reszta}</ul></details>` : ""}${kluczowe ? `<details class="male" open><summary>Kluczowe odniesienia do sprawdzenia</summary><ul>${kluczowe}</ul></details>` : ""}`;
    }
    // osobne listy USA i GPW (użytkownik, grudzień 2026: „dla GPW też zrób taką listę, ale osobno”)
    let momWsz = [];
    const listaInfo = {};
    function momHTML(wsz) {
        momWsz = wsz;
        $("prz-mom-slabe").checked = !!mom.slabe;
        $("prz-mom-pozna").checked = !!mom.bezPoznej;
        katHTML(wsz);
        $("prz-mom-gpw").innerHTML = momTabela(wsz, "GPW");
    }
    // twarde dane ruchu (metoda.ruch): faza, fundamenty, SMA10 i liczba akcji — z karty, jeśli wczytana, inaczej z wiersza listy
    function ruchKomorka(w, r) {
        const ru = r && r.kk && r.kk.metoda && r.kk.metoda.ruch;
        if (!ru) return w.fr || w.fd ? M.ruchSkrot({ faza: w.fr, fundamenty: w.fd }) : '<span class="mut">–</span>';
        const zn = [ok(ru.nad_sma10) ? `SMA10 ${pct(ru.nad_sma10, 0)}` : "", ok(ru.od_dolka) ? `od dołka ${pct(ru.od_dolka, 0)}` : "",
            ok(ru.akcje_rr) ? `akcje r/r ${pct(ru.akcje_rr, 1)}` : ""].filter(Boolean);
        return `${M.ruchSkrot(ru)}<br><small class="mut">${zn.join(" · ")}</small>`;
    }
    // jeden prompt „co widzi rynek” dla całej listy (USA i GPW)
    function promptListyHTML(wsz, rynek, top) {
        const rk = rynek.toLowerCase();
        const spolki = top.map((w) => {
            const r = wsz.find((x) => id(x.p) === rynek + ":" + w.t), o = r && r.kk && r.kk.metoda;
            return { t: w.t, opis: `${w.n || w.t}${w.s ? ` (${w.s}${w.i ? " / " + w.i : ""})` : ""}`,
                rz: (o && AI.rozjazd(o, true)) || { r6: w.r6, r1: w.r1, r3: null, werdykt: w.wd || "", slabe: [], ruch: null } };
        });
        // odpowiedzi modeli zapisane z tej listy (ai_kurs) — każdą można usunąć dla całej listy; ponowne wklejenie pod tą samą nazwą modelu też ją zastępuje
        const modeleListy = [...new Set(top.flatMap((w) => ((miekkie()[rynek + ":" + w.t] || {}).ai_kurs || []).map((e) => e.model)))];
        const usuwanie = modeleListy.length ? `<p class="male"><b>Zapisane odpowiedzi tej listy:</b> ${modeleListy.map((m) => `<span class="mod-lista">${esc(m)} <button data-lista-usun="${esc(rynek)}" data-model="${esc(m)}" title="Usuń odpowiedź tego modelu ze wszystkich spółek listy">✕ Usuń</button></span>`).join(" ")}</p>
          <p class="male mut">Aby zamienić: usuń odpowiedź albo wklej nową pod tą samą nazwą modelu — zastąpi poprzednią.</p>` : "";
        return `<details class="prz-prompt prz-lista-prompt"${listaInfo[rk] ? " open" : ""}><summary><b>Jeden prompt dla całej listy (${top.length} spółek)</b> — katalizatory, faza ruchu, ryzyka końca, ranking potencjału</summary>
          <p class="male mut">Najlepiej model z wyszukiwaniem w sieci. Odpowiedź rozdzieli się na spółki.</p>
          <textarea class="ai" id="prz-lista-prompt-${rk}" readonly>${esc(AI.promptLista(spolki, rynek, dzis()))}</textarea>
          <p><button data-lista-kopiuj="${rk}">Kopiuj prompt</button> <span class="mut male" id="prz-lista-kop-${rk}"></span></p>
          <textarea class="ai" id="prz-lista-odp-${rk}" placeholder='{"model": "…", "ranking": […], "spolki": [{"ticker": "…", "kurs_vs_fundamenty": {…}, "sentyment": {…}}]}'></textarea>
          ${usuwanie}<p><label class="male">Model <input id="prz-lista-model-${rk}" type="text" placeholder="np. ChatGPT Deep Research" style="width:240px"></label>
            <button class="glowny" data-lista-dodaj="${rynek}">Dodaj odpowiedź dla listy</button></p>
          <p class="blad" id="prz-lista-blad-${rk}" hidden></p><p class="male plus" id="prz-lista-info-${rk}">${esc(listaInfo[rk] || "")}</p></details>`;
    }

    // ---------- USA: ranking po kącie linii z 30 tygodni (js/kat.js) ----------
    const otwarteKat = new Set();   // rozwinięte wykresy — zostają po ponownym rysowaniu (np. po wklejeniu odpowiedzi AI)
    const wPf = (t) => pozycje.some((p) => p.market === "USA" && p.t === t);
    function katTabela(l, od) {
        return `<div class="tabela-wrap"><table class="mob-karty kat-tab"><thead><tr><th>#</th><th>Spółka</th><th class="n">Linia na tydzień</th><th class="n">6 m</th><th class="n">Beta</th><th>Co zrobić</th></tr></thead><tbody>${l.map((w, i) => {
            const m = od + i + 1, ma = wPf(w.t);
            const co = ma ? '<span class="pill dobry">masz — trzymaj</span>' : m <= KAT.KUP ? '<span class="pill neutr">do kupienia</span>' : '<span class="mut">nie kupuj, masz — trzymaj</span>';
            return `<tr data-kat="${esc(w.t)}"><td class="kat-nr"><b>${m}</b></td><td class="firma c-firma"><button type="button" class="kat-nazwa" aria-expanded="false">${esc(w.n || w.t)}</button><small>${esc(w.t)} · ${esc(w.s || "")}</small></td>
              <td class="n" data-l="Linia / tydz."><b>${KAT.proc(w.kt, 1)}</b></td><td class="n" data-l="6 m">${ok(w.r6) ? pct(w.r6, 0) : "–"}</td><td class="n" data-l="Beta">${M.num(w.bt, 1)}</td><td class="c-szer" data-l="Co zrobić">${co}</td></tr>`;
        }).join("")}</tbody></table></div>`;
    }
    function katHTML(wsz) {
        const rank = KAT.ranking(wiersze.USA), top = rank.slice(0, KAT.KUP), el = $("prz-mom-usa");
        if (!top.length) { el.innerHTML = '<p class="mut">Brak danych listy.</p>'; return; }
        const rezOtw = !!el.querySelector("details.kat-rez[open]"), ry = KAT.rynek(IX["S&P 500"]);
        const u = KAT.udzial(top.map((w) => { const r = wsz.find((x) => id(x.p) === "USA:" + w.t); return r && r.k && r.k.ceny; }));
        const moje = pozycje.filter((p) => p.market === "USA").map((p) => Object.assign({ t: p.t }, KAT.miejsce(rank, wiersze.USA.find((w) => w.t === p.t)))), poza = moje.filter((p) => p.s === "sprzedaj");
        el.innerHTML = `<div class="liczby">
            ${u ? `<div class="liczba"><small>Dziś w akcjach</small><b>${Math.round(u.u * 100)} %</b><small>po ${M.num(u.u * 100 / KAT.KUP, 1)} % na spółkę${u.u < 1 ? ", reszta w gotówce" : ""} · wahania dziesiątki ${Math.round(u.zm * 100)} % rocznie</small></div>` : ""}
            ${ry ? `<div class="liczba"><small>S&amp;P 500 i średnia z 10 miesięcy</small><b class="${ry.nad ? "plus" : "minus"}">${ry.nad ? "powyżej" : "poniżej"} (${KAT.proc(ry.o, 1)})</b><small>${ry.nad ? "rynek mocny" : "rynek słaby — rozważ wstrzymanie nowych zakupów"}</small></div>` : ""}
          </div>
          ${katTabela(top, 0)}
          <details class="kat-rez"${rezOtw ? " open" : ""}><summary>Miejsca 11–30: nie kupuj, ale jeśli masz — trzymaj</summary>${katTabela(rank.slice(KAT.KUP, KAT.TRZYMAJ), KAT.KUP)}</details>
          ${poza.length ? `<p class="male"><b>Z Twojego portfela poza pierwszą 30:</b> ${poza.map((p) => `${esc(p.t)} (${esc(p.d)})`).join(", ")}. <span class="mut">Sygnał sprzedaży dotyczy tylko spółek kupionych z tej listy, nie pozycji kupionych metodą z książki.</span></p>` : ""}
          ${promptListyHTML(wsz, "USA", top)}`;
        [...otwarteKat].forEach((t) => { const tr = [...el.querySelectorAll("tr[data-kat]")].find((x) => x.dataset.kat === t); if (tr) katOtworz(tr); });
    }
    async function katOtworz(tr) {
        const t = tr.dataset.kat, nast = tr.nextElementSibling;
        if (nast && nast.classList.contains("kat-roz")) return;
        otwarteKat.add(t);
        tr.querySelector(".kat-nazwa").setAttribute("aria-expanded", "true");
        const roz = document.createElement("tr"); roz.className = "kat-roz";
        roz.innerHTML = '<td class="kat-szer" colspan="6"><p class="mut">Wczytywanie…</p></td>';
        tr.after(roz);
        const w = wiersze.USA.find((x) => x.t === t), k = await karta({ t, market: "USA" }), wm = miekkie()["USA:" + t], kl2 = AI.kursy(wm);
        const jest = momPoz().some((p) => id(p) === "USA:" + t);
        roz.firstElementChild.innerHTML = `${KAT.wykresyHTML(k && k.ceny)}
          <p><a href="spolka.html?t=${encodeURIComponent(t)}&r=usa">Karta spółki →</a> · metoda z książki: ${pill(WERDYKT, w.wd)}${jest ? ` <button data-otworz="${esc("USA:" + t)}">Analizuj z AI</button>` : ""}</p>
          ${kl2.length ? `<details><summary>Co widzi rynek (AI)</summary><div class="rynek-ai">${rynekKomorka(w, kl2[0], kl2, AI.kursSkrot(kl2), AI.sentymenty(wm)[0])}</div></details>` : ""}`;
    }
    const katKlik = (e) => {
        const tr = e.target.closest("tr[data-kat]");
        if (!tr) return;
        const nast = tr.nextElementSibling;
        if (nast && nast.classList.contains("kat-roz")) { nast.remove(); otwarteKat.delete(tr.dataset.kat); tr.querySelector(".kat-nazwa").setAttribute("aria-expanded", "false"); } else katOtworz(tr);
    };

    // ---------- GPW: 10 największych wzrostów w 6 miesięcy ----------
    function momTabela(wsz, rynek) {
        const top = topMom(rynek);
        if (!top.length) return '<p class="mut">Brak notowań z 6 miesięcy.</p>';
        const kl = (x) => ok(x) ? (x >= 0 ? "plus" : "minus") : "";
        return `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>#</th><th>Spółka</th><th class="n">6 m</th><th class="n">12 m</th><th>Ruch (twarde dane)</th><th>Metoda</th><th>Co widzi rynek (AI)</th><th>Analiza miękka</th><th></th></tr></thead><tbody>${top.map((w, i) => {
            const r = wsz.find((x) => id(x.p) === rynek + ":" + w.t), kl2 = AI.kursy(miekkie()[rynek + ":" + w.t]), x = kl2[0], sk = AI.kursSkrot(kl2), sn = AI.sentymenty(miekkie()[rynek + ":" + w.t])[0];
            return `<tr><td data-l="#">${i + 1}</td>
              <td class="firma c-firma"><a href="spolka.html?t=${encodeURIComponent(w.t)}&r=${rynek.toLowerCase()}"><b>${esc(w.n || w.t)}</b></a><small>${esc(w.t)} · ${esc(w.s || "")} ${pozycje.some((p) => p.market === rynek && p.t === w.t) ? " · w portfelu" : ""}</small>${AI.prognozyZnacznik(miekkie()[rynek + ":" + w.t])}</td>
              <td class="n ${kl(w.r6)}" data-l="6 m"><b>${pct(w.r6, 0)}</b></td><td class="n ${kl(w.r1)}" data-l="12 m">${pct(w.r1, 0)}</td>
              <td class="c-szer" data-l="Ruch">${ruchKomorka(w, r)}</td>
              <td class="c-wd" data-l="Metoda">${pill(WERDYKT, w.wd)}</td>
              <td class="c-szer rynek-ai" data-l="Co widzi rynek">${rynekKomorka(w, x, kl2, sk, sn)}</td>
              <td class="c-szer" data-l="Analiza miękka">${r ? miekkaHTML(r) : ""}</td>
              <td class="c-gw"><button class="glowny" data-otworz="${esc(rynek + ":" + w.t)}">Analizuj</button></td></tr>`;
        }).join("")}</tbody></table></div>${promptListyHTML(wsz, rynek, top)}`;
    }

    function szczegoly(r) {
        const s = $("prz-szczegoly"), p = r.p, o = r.kk && r.kk.metoda, ag = r.ag, wal = p.market === "GPW" ? "PLN" : "USD";
        const nazwa = (r.kk && r.kk.n !== p.t && r.kk.n) || p.n || p.t;
        // spoza naszej listy → prompt prosi też o twarde liczby z raportów (pełny raport z AI)
        // analiza miękka już aktualna (np. zrobiona na karcie) → nie pytamy o nią drugi raz, tylko „co widzi rynek”
        // (użytkownik, grudzień 2026: „bez sensu analizować akcję, która już była przeanalizowana jak Allegro”)
        AI.ustawRynek(p.market);
        const wm = miekkie()[id(p)], stM = AI.stan(wm, ostKw(r.k), pilnuj(p)), akt = stM.s === "ok", rz = AI.rozjazd(o, wTop(p)), kl = AI.kursy(wm);
        const tekst = PRZ.prompt(p, r.k, { nazwa, kurs: r.kurs, wynik: r.wynik, waga: r.waga }, AI.czescMiekka(rz, akt), r.k ? null : RAPORT.czescDane(p.market));
        const zr = (x) => x.zrodla && x.zrodla.length ? `<small class="mut ai-zr">Źródła: ${x.zrodla.map((z) => /^https?:\/\//.test(z) ? `<a href="${esc(z)}" target="_blank" rel="noopener">${esc(z)}</a>` : esc(z)).join(" · ")}</small>` : "";
        const sl = AI.sentymenty(wm);
        const blokMiekki = (wm && wm.ai) || kl.length || sl.length || rz ? `<div class="prz-miekka"><h3>Analiza miękka i co widzi rynek</h3>
            <p>${miekkaHTML(r)} ${r.kk ? `<a href="${link(r)}#k4">odpowiedzi i Twoje decyzje na karcie →</a>` : ""}${akt ? ' <small class="mut">— aktualna, nie trzeba jej powtarzać</small>' : ""}</p>
            ${AI.sentymentHTML(sl, esc)}
            ${kl.length ? `<div class="ai-kurs">${AI.kursKarty(kl, esc, zr, r.kurs, null, r.kk && r.kk.metoda && r.kk.metoda.ruch)}</div>
              ${kl.filter((x) => x.osobno).map((x) => `<button class="link" data-usun-kurs="${esc(x.model)}">usuń wyjaśnienie ${esc(x.model)}</button>`).join(" ")}`
            : rz ? `<p class="mut male">Kurs ${pct(rz.r6 ?? rz.r1, 0)} w ${rz.r6 != null ? "6" : "12"} miesięcy — jeszcze nie pytano AI, co widzi rynek.</p>` : ""}
            ${rz && !kl.length ? `<p class="male">„Co widzi rynek” pytamy jednym zbiorczym promptem pod listą na stronie Momentum (${p.market === "GPW" ? "GPW" : "USA"}).</p>` : ""}</div>` : "";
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
        s.hidden = false;
        s.innerHTML = `
          <div class="prz-zamknij"><button type="button" class="link" id="prz-zamknij">← Wróć do listy</button> <b>${esc(p.t)}</b></div>
          <div class="prz-nag"><h2>${esc(nazwa)} <small class="mut">${esc(p.t)} · ${p.market}</small></h2>${lp(STAN, r.st)}
            ${r.kk ? `<a href="${link(r)}">karta spółki${r.ai ? " (dane z AI)" : ""} →</a>` : ""}
            ${r.odp.length || (miekkie()[id(p)] || {}).ai ? '<button class="link" id="prz-reset" title="Usuwa odpowiedzi wszystkich modeli tej spółki — tu i w analizie miękkiej na karcie">↺ Resetuj analizę AI</button>' : ""}
            ${p.market !== "GPW" ? `<a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(p.t)}&type=10-&owner=include&count=40" target="_blank" rel="noopener">raporty SEC →</a>` : ""}</div>
          ${ag ? `<div class="prz-wynik">
              <div class="liczba"><small>Konsensus AI</small><b>${lp(DECYZJA, ag.decyzja)}</b><small>${ag.n > 1 ? `${Math.round(ag.zgoda * 100)}% zgody (ważone pewnością) · ${Object.entries(ag.glosy).map(([k, v]) => `${DECYZJA[k].t} ${v}`).join(", ")}` : "jedna odpowiedź — dodaj drugi model, żeby sprawdzić zgodność"}</small></div>
              <div class="liczba"><small>Metoda (liczby z raportów${r.ai ? " przepisane przez AI" : ""})</small><b>${o ? M.werdyktPill(o.werdykt, r.ai) + (r.ai ? " " + zAI : "") : '<span class="mut">spoza listy — brak liczb w odpowiedzi</span>'}</b>${r.ai ? `<small>${r.ai.ai.kontrole.filter((x) => x.s === "uwaga").length} uwag do spójności liczb · <a href="${link(r)}">sprawdź na karcie →</a></small>` : ""}</div>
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
          <details class="prz-prompt" ${(ag && r.st === "ok") || p.mom ? "" : "open"}><summary>${ag ? "Dodaj kolejny model lub odśwież analizę" : p.mom ? "Pełna analiza: czy kupić (decyzja, wyniki, wycena)" : "1. Skopiuj prompt i wklej do modelu AI z dostępem do internetu"}${akt ? " — bez ponownej analizy miękkiej" : ""}</summary>
            <textarea class="ai" id="prz-prompt" readonly>${esc(tekst)}</textarea>
            <p><button id="prz-kopiuj">Kopiuj prompt</button> <span class="mut male" id="prz-kop"></span></p>
            <p class="male">2. Wklej odpowiedź (sam JSON albo całą odpowiedź — aplikacja znajdzie JSON):</p>
            <textarea class="ai" id="prz-odp" placeholder='{"model": "…", "decyzja": "trzymaj", …}'></textarea>
            <p><label class="male">Model <input id="prz-model" type="text" placeholder="np. Claude, ChatGPT, Gemini" style="width:220px"></label>
              <button class="glowny" id="prz-dodaj">Dodaj odpowiedź</button></p>
            <p class="blad" id="prz-blad" hidden></p>
          </details>`;
        s.dataset.id = id(p);
        s.dataset.kw = ostKw(r.k);
    }

    const telefon = () => window.matchMedia("(max-width: 760px)").matches;
    let zKlikniecia = false;          // panel otwarty kliknięciem → „Wróć” = wstecz w historii (ten sam stan co przycisk telefonu)
    const otworz = (e) => {
        const u = e.target.closest("[data-usun-obs]");
        if (u) {
            if (!window.confirm("Usunąć spółkę z listy do analizy? Zapisane odpowiedzi AI zostaną (wrócą po ponownym dodaniu).")) return;
            obs = obs.filter((o) => (o.market || "USA") + ":" + o.t !== u.dataset.usunObs); zapiszObs(); render(); return;
        }
        const b = e.target.closest("[data-otworz]");
        if (!b) return;
        zKlikniecia = true;
        location.hash = encodeURIComponent(b.dataset.otworz);
        setTimeout(() => { if (telefon()) $("prz-szczegoly").scrollTop = 0; else $("prz-szczegoly").scrollIntoView({ behavior: "smooth" }); }, 50);
    };
    na("prz-lista", "click", otworz);
    na("prz-obs", "click", otworz);
    // prompt dla całej listy top 10 (etap 3 planu satelity): odpowiedź rozdzielona na spółki → ai_kurs każdej z nich
    const listaKlik = (e) => {
        const kop = e.target.closest("[data-lista-kopiuj]"), dod = e.target.closest("[data-lista-dodaj]"), usu = e.target.closest("[data-lista-usun]");
        if (usu) {
            const rynek = usu.dataset.listaUsun, model = usu.dataset.model;
            if (!window.confirm(`Usunąć odpowiedź modelu „${model}” dla wszystkich spółek z tej listy (${rynek})? Analiza miękka z karty (krok 5) zostaje.`)) return;
            topMom(rynek).forEach((w) => {
                const klucz = rynek + ":" + w.t, wm = miekkie()[klucz];
                if (wm && (wm.ai_kurs || []).some((x) => x.model === model)) zapiszMiekka(klucz, Object.assign({}, wm, { ai_kurs: wm.ai_kurs.filter((x) => x.model !== model) }));
            });
            listaInfo[rynek.toLowerCase()] = `Usunięto odpowiedź modelu ${model}. Możesz wkleić nową.`;
            render();
            return;
        }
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
    na("prz-mom-usa", "click", otworz);
    na("prz-mom-usa", "click", katKlik);
    na("prz-mom-gpw", "click", otworz);
    na("prz-mom-usa", "click", listaKlik);
    na("prz-mom-gpw", "click", listaKlik);
    na("prz-mom-slabe", "change", (e) => { mom.slabe = e.target.checked; zapiszMom(); render(); });
    na("prz-mom-pozna", "change", (e) => { mom.bezPoznej = e.target.checked; zapiszMom(); render(); });
    na("prz-obs-form", "submit", (e) => {
        e.preventDefault();
        const t = $("prz-obs-t").value.trim().toUpperCase().replace(/\.WA$/, ""), market = $("prz-obs-r").value;
        if (!t) return;
        if (!obs.some((o) => o.t === t && (o.market || "USA") === market)) obs.push({ t, market, n: $("prz-obs-n").value.trim(), added: dzis() });
        zapiszObs();
        $("prz-obs-t").value = ""; $("prz-obs-n").value = "";
        location.hash = encodeURIComponent(market + ":" + t);
        render();
    });
    $("prz-szczegoly").addEventListener("click", (e) => {
        const s = $("prz-szczegoly"), k = s.dataset.id;
        if (e.target.id === "prz-zamknij") {
            if (zKlikniecia) { zKlikniecia = false; history.back(); } else location.hash = "";
        } else if (e.target.id === "prz-kopiuj") {
            const t = $("prz-prompt");
            (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject()).catch(() => { t.select(); document.execCommand("copy"); })
                .finally(() => { $("prz-kop").textContent = "skopiowano"; });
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
        SILNIK.wczytajProgiJakosci(),
    ]).finally(() => {
        render();
        // link z karty („co widzi rynek” → lista top 10): przewiń do sekcji po jej narysowaniu
        const el = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
        if (el) setTimeout(() => el.scrollIntoView(), 50);
    });
})();
