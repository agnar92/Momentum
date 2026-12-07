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

    let pozycje = [], usdpln = null, zapis = {};
    const karty = {};
    try {
        pozycje = ((JSON.parse(localStorage.getItem(KEY_PF)) || {}).pozycje || []).map((p) => ({ t: p.t, market: p.market || "USA", shares: +(p.shares ?? p.akcje ?? 0) || 0,
            cost: +(p.cost ?? p.koszt ?? 0) || 0, thesis: p.thesis ?? p.historia ?? "", added: p.added || null }));
    } catch { /* pusto */ }
    try { zapis = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { zapis = {}; }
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

    async function dane() {
        const k = await Promise.all(pozycje.map(karta));
        const w = pozycje.map((p, i) => {
            const m = (k[i] && k[i].m) || {}, odp = odpowiedzi(p), ag = PRZ.agreguj(odp);
            const kurs = ok(m.price) ? m.price : ag && ag.kurs;
            const wart = kurs && p.shares ? kurs * p.shares * (p.market === "GPW" ? 1 : usdpln || 0) : null;
            return { p, k: k[i], kurs, wart, wynik: kurs && p.cost ? kurs / p.cost - 1 : null, odp, ag, st: PRZ.stan(zapis[id(p)], ostKw(k[i]), dzis()) };
        });
        const suma = w.reduce((a, r) => a + (r.wart || 0), 0);
        w.forEach((r) => { r.waga = suma && r.wart ? r.wart / suma : null; });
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

    async function render() {
        const w = await dane();
        const n = w.length, akt = w.filter((r) => r.st === "ok").length, dosp = w.filter((r) => r.ag && ["sprzedaj", "czesc"].includes(r.ag.decyzja)).length;
        $("prz-podsum").innerHTML = `
          <div class="liczba"><small>Spółki w portfelu</small><b>${n}</b></div>
          <div class="liczba"><small>Aktualna analiza AI</small><b>${akt} / ${n}</b></div>
          <div class="liczba"><small>AI: sprzedaj lub sprzedaj część</small><b class="${dosp ? "minus" : ""}">${dosp}</b></div>
          <div class="liczba"><small>Spoza listy skanera</small><b>${w.filter((r) => !r.k).length}</b></div>`;
        if (!n) { $("prz-lista").innerHTML = '<p class="mut">Portfel jest pusty. Dodaj spółki w zakładce <a href="portfel.html">Portfel</a>.</p>'; return; }
        $("prz-lista").innerHTML = `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th class="n">Wynik</th><th>Waga</th><th>Metoda</th><th>AI: konsensus</th><th>Analiza</th><th>Analiza miękka</th><th></th></tr></thead><tbody>${w.map((r) => {
            const o = r.k && r.k.metoda, syg = o ? o.sprzedaz.filter((c) => c.s === "nie").length : 0;
            return `<tr>
              <td class="firma c-firma">${r.k ? `<a href="spolka.html?t=${encodeURIComponent(r.p.t)}&r=${r.p.market.toLowerCase()}"><b>${esc(r.k.n || r.p.t)}</b></a>` : `<b>${esc(r.p.t)}</b>`}<small>${esc(r.p.t)} · ${r.p.market}${r.k ? "" : " · spoza listy"}</small></td>
              <td class="n ${ok(r.wynik) ? (r.wynik >= 0 ? "plus" : "minus") : ""}" data-l="Wynik">${pct(r.wynik)}</td>
              <td data-l="Waga">${r.waga ? pct(r.waga, 1, false) : "–"}</td>
              <td class="c-wd" data-l="Metoda">${o ? pill(WERDYKT, o.werdykt) + (syg ? ` <small class="minus">⚠ ${syg} sygn. sprzedaży</small>` : "") : '<span class="mut">brak danych</span>'}</td>
              <td data-l="AI">${konsensus(r.ag)}</td>
              <td data-l="Analiza">${lp(STAN, r.st)}</td>
              <td data-l="Analiza miękka">${miekkaHTML(r)}</td>
              <td class="c-gw"><button class="glowny" data-otworz="${esc(id(r.p))}">Analizuj</button></td></tr>`;
        }).join("")}</tbody></table></div>`;
        const wybr = decodeURIComponent(location.hash.slice(1));
        const r = w.find((x) => id(x.p) === wybr);
        if (r) szczegoly(r); else $("prz-szczegoly").hidden = true;
    }

    function lista(tytul, l, klasa) {
        if (!l.length) return "";
        return `<div class="prz-blok"><h4>${tytul}</h4><ul class="male">${l.slice(0, 10).map((e) => `<li class="${klasa || ""}">${esc(e.t)}${e.n > 1 ? ` <span class="prz-n" title="tyle modeli to wskazało">×${e.n}</span>` : ""}</li>`).join("")}</ul></div>`;
    }

    function szczegoly(r) {
        const s = $("prz-szczegoly"), p = r.p, o = r.k && r.k.metoda, ag = r.ag, wal = p.market === "GPW" ? "PLN" : "USD";
        const nazwa = (r.k && r.k.n) || p.t;
        const tekst = PRZ.prompt(p, r.k, { nazwa, kurs: r.kurs, wynik: r.wynik, waga: r.waga }, AI.czescMiekka());
        const uwagi = [];
        if (ag && o) {
            const sm = o.sprzedaz.filter((c) => c.s === "nie");
            if (sm.length && ag.decyzja === "dokup") uwagi.push("Metoda pokazuje sygnał sprzedaży, a AI radzi dokupić — przeczytaj uzasadnienie i raport.");
            if (!sm.length && o.werdykt === "spelnia" && ["sprzedaj", "czesc"].includes(ag.decyzja)) uwagi.push("Metoda nie widzi sygnału sprzedaży w liczbach — AI opiera się na czymś spoza sprawozdań; sprawdź, na czym.");
        }
        if (ag && ag.decyzja === "dokup" && r.waga && r.waga > 2 / CEL) uwagi.push(`Pozycja ma już ${pct(r.waga, 1, false)} portfela — ponad dwa razy więcej niż równa waga przy ${CEL} spółkach.`);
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
          <div class="prz-nag"><h2>${esc(nazwa)} <small class="mut">${esc(p.t)} · ${p.market}</small></h2>${lp(STAN, r.st)}
            ${r.k ? `<a href="spolka.html?t=${encodeURIComponent(p.t)}&r=${p.market.toLowerCase()}">karta spółki →</a>` : ""}
            ${p.market !== "GPW" ? `<a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(p.t)}&type=10-&owner=include&count=40" target="_blank" rel="noopener">raporty SEC →</a>` : ""}</div>
          ${ag ? `<div class="prz-wynik">
              <div class="liczba"><small>Konsensus AI</small><b>${lp(DECYZJA, ag.decyzja)}</b><small>${ag.n > 1 ? `${Math.round(ag.zgoda * 100)}% zgody (ważone pewnością) · ${Object.entries(ag.glosy).map(([k, v]) => `${DECYZJA[k].t} ${v}`).join(", ")}` : "jedna odpowiedź — dodaj drugi model, żeby sprawdzić zgodność"}</small></div>
              <div class="liczba"><small>Metoda (liczby z raportów)</small><b>${o ? pill(WERDYKT, o.werdykt) : '<span class="mut">spoza listy</span>'}</b></div>
              <div class="liczba"><small>Analiza miękka (krok 5)</small><b>${miekkaHTML(r)}</b><small>${r.k ? `<a href="spolka.html?t=${encodeURIComponent(p.t)}&r=${p.market.toLowerCase()}#k4">potwierdź odpowiedzi na karcie →</a>` : "spółka spoza listy — ocena zapisana, bez karty"}</small></div>
              <div class="liczba"><small>Teza · wycena · bilans</small><b>${lp(TEZA, ag.teza.wartosc)} ${lp(WYC, ag.wycena.wartosc)} ${lp(BIL, ag.bilans.wartosc)}</b></div>
              <div class="liczba"><small>Cena docelowa (mediana) vs kurs</small><b>${ag.cel.srednia != null ? cena(ag.cel.srednia, wal) : "–"}</b><small>${ag.cel.niska != null ? `${cena(ag.cel.niska, wal)} – ${cena(ag.cel.wysoka, wal)}` : ""}${ag.cel.srednia != null && r.kurs ? ` · ${pct(ag.cel.srednia / r.kurs - 1)} od ${cena(r.kurs, wal)}` : ""}</small></div>
            </div>` : ""}
          ${uwagi.map((u) => `<p class="prz-uwaga">⚠ ${esc(u)}</p>`).join("")}
          ${ag ? `<h3>Sygnały sprzedaży</h3><div class="tabela-wrap"><table><thead><tr><th>Sygnał</th><th>Metoda (dane)</th><th>Modele AI</th></tr></thead><tbody>${syg}</tbody></table></div>
            <h3>Odpowiedzi modeli</h3><div class="tabela-wrap"><table><thead><tr><th>Model</th><th>Decyzja</th><th>Teza</th><th>Ostatnie wyniki r/r</th><th>Wycena</th><th>Bilans</th><th class="n">Cel</th><th></th></tr></thead><tbody>${modele}</tbody></table></div>
            <div class="prz-siatka">${lista("Za trzymaniem / dokupieniem", ag.za, "plus")}${lista("Za sprzedażą", ag.przeciw, "minus")}${lista("Ryzyka", ag.ryzyka)}${lista("Katalizatory", ag.katalizatory)}${lista("Do sprawdzenia w następnym raporcie", ag.sledzic)}</div>
            ${r.odp.filter((x) => x.podsumowanie).map((x) => `<p class="male"><b>${esc(x._model || x.model || "Model")}:</b> ${esc(x.podsumowanie)}</p>`).join("")}
            <details class="tabela"><summary>Uzasadnienia i źródła</summary>${r.odp.map((x) => `<div class="prz-blok male"><h4>${esc(x._model || x.model || "Model")}</h4>
              <p><b>Teza:</b> ${esc(x.teza.uzasadnienie)}<br><b>Wyniki:</b> ${esc(x.wyniki.komentarz)}<br><b>Prognozy zarządu:</b> ${esc(x.prognozy.guidance)} ${x.prognozy.zmiana ? `(${esc(x.prognozy.zmiana)})` : ""}<br><b>Wycena:</b> ${esc(x.wycena.uzasadnienie)}<br><b>Bilans:</b> ${esc(x.bilans.uzasadnienie)}</p>
              ${SYGNALY.map(([k, n]) => x.sygnaly[k] ? `<p><b>${esc(n)}:</b> ${x.sygnaly[k].jest ? "tak" : x.sygnaly[k].jest === false ? "nie" : "?"} — ${esc(x.sygnaly[k].uzasadnienie)}</p>` : "").join("")}
              ${x.zrodla.length ? `<ul>${x.zrodla.map((z) => `<li>${/^https?:\/\//.test(z) ? `<a href="${esc(z)}" target="_blank" rel="noopener">${esc(z)}</a>` : esc(z)}</li>`).join("")}</ul>` : '<p class="minus">Model nie podał źródeł — traktuj odpowiedź ostrożnie.</p>'}</div>`).join("")}</details>` : ""}
          <details class="prz-prompt" ${ag && r.st === "ok" ? "" : "open"}><summary>${ag ? "Dodaj kolejny model lub odśwież analizę" : "1. Skopiuj prompt i wklej do modelu AI z dostępem do internetu"}</summary>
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

    $("prz-lista").addEventListener("click", (e) => {
        const b = e.target.closest("[data-otworz]");
        if (!b) return;
        location.hash = encodeURIComponent(b.dataset.otworz);
        setTimeout(() => $("prz-szczegoly").scrollIntoView({ behavior: "smooth" }), 50);
    });
    $("prz-szczegoly").addEventListener("click", (e) => {
        const s = $("prz-szczegoly"), k = s.dataset.id;
        if (e.target.id === "prz-kopiuj") {
            const t = $("prz-prompt");
            (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject()).catch(() => { t.select(); document.execCommand("copy"); })
                .finally(() => { $("prz-kop").textContent = "skopiowano"; });
        } else if (e.target.id === "prz-dodaj") {
            const ai = $("prz-odp").value, d = PRZ.znajdzJSON(ai), bl = $("prz-blad");
            if (!d) { bl.hidden = false; bl.textContent = "Nie znalazłem JSON-a z polem „decyzja”. Wklej całą odpowiedź modelu."; return; }
            const model = $("prz-model").value.trim() || String(d.model || "").trim() || "model";
            const w = zapis[k] || (zapis[k] = { odp: [] });
            w.odp = w.odp.filter((o) => o.model !== model);      // ten sam model = nowsza odpowiedź zastępuje starą
            const data = new Date().toISOString().slice(0, 10);
            w.odp.push({ model, data, kw: s.dataset.kw || "", ai });
            zapisz();
            // ta sama odpowiedź z częścią miękką („oceny”) → analiza miękka na karcie i w skanerze
            if (AI.znajdzJSON(ai)) zapiszMiekka(k, AI.dodajOdpowiedz(miekkie()[k], ai, model, s.dataset.kw || "", data));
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
    fetch("data/lista.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).then((d) => { usdpln = d.usdpln || null; }).catch(() => {}).finally(render);
})();
