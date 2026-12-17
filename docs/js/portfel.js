// Portfel: pozycje, wagi, aktualny werdykt metody i sygnały sprzedaży dla każdej spółki.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, kwota, cena, pill, WYCENA, ok } = M;
    const KEY = "fundamenta_portfel", CEL = [12, 15];
    let stan = { pozycje: [] }, usdpln = null;
    const karty = {};
    try {
        const s = JSON.parse(localStorage.getItem(KEY)) || {};
        stan.pozycje = (s.pozycje || []).map((p) => ({ t: p.t, market: p.market || "USA", shares: +(p.shares ?? p.akcje ?? 0) || 0, cost: +(p.cost ?? p.koszt ?? 0) || 0, thesis: p.thesis ?? p.historia ?? "", added: p.added || null }));
    } catch { /* pusto */ }
    const zapisz = () => { try { localStorage.setItem(KEY, JSON.stringify(stan)); } catch { /* tryb prywatny */ } };
    const sciezka = (p) => p.market === "GPW" ? `data/gpw/spolki/${encodeURIComponent(p.t)}.json` : `data/spolki/${encodeURIComponent(p.t)}.json`;
    // progi percentyli oceny jakości USA — przed pierwszym przeliczeniem karty z AI (SILNIK.ocena)
    const indeksy = Promise.all([fetch("data/indeksy.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).catch(() => ({})), SILNIK.wczytajProgiJakosci()]).then(([ix]) => ix);
    // spółka spoza naszej listy: karta z liczb przepisanych przez AI w zakładce Analiza (oznaczona „dane z AI”)
    const kartaAI = (p) => indeksy.then((ix) => {
        let odp = null;
        try { odp = ((JSON.parse(localStorage.getItem("fundamenta_przeglad_v1")) || {})[p.market + ":" + p.t] || {}).odp; } catch { /* brak */ }
        return odp && window.RAPORT ? RAPORT.zOdpowiedzi(odp, { t: p.t, rynek: p.market, n: p.t, indeksy: ix }, PRZ.znajdzJSON) : null;
    });
    const karta = (p) => {
        const k = p.market + ":" + p.t;
        if (!karty[k]) karty[k] = fetch(sciezka(p), { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null);
        return karty[k];
    };
    const kartaLubAI = (p) => karta(p).then((k) => k || kartaAI(p));

    async function render() {
        const dane = await Promise.all(stan.pozycje.map(kartaLubAI));
        const wiersze = stan.pozycje.map((p, i) => {
            const k = dane[i], m = (k && k.m) || {}, wal = p.market === "GPW" ? "PLN" : "USD";
            const kurs = wal === "USD" ? usdpln : 1, wart = ok(m.price) && p.shares ? m.price * p.shares : null;
            return { p, k, m, wal, wart, wartPLN: wart != null && kurs ? wart * kurs : null, wynik: ok(m.price) && p.cost ? m.price / p.cost - 1 : null };
        });
        const suma = wiersze.reduce((a, r) => a + (r.wartPLN || 0), 0), n = stan.pozycje.length;
        const sygn = wiersze.filter((r) => r.k && r.k.metoda && r.k.metoda.sygnaly).length;
        $("podsumowanie").innerHTML = `
          <div class="liczba"><small>Liczba spółek</small><b>${n}</b> <span class="mut male">cel ${CEL[0]}–${CEL[1]}</span></div>
          <div class="liczba"><small>Wartość akcji</small><b>${suma ? kwota(suma, "PLN") : "–"}</b></div>
          <div class="liczba"><small>Równa waga przy ${Math.max(n, CEL[0])} spółkach</small><b>${pct(1 / Math.max(n, CEL[0]), 1, false)}</b></div>
          <div class="liczba"><small>Spółki z sygnałem sprzedaży</small><b class="${sygn ? "minus" : ""}">${sygn}</b></div>`;
        if (!n) { $("pozycje").innerHTML = '<p class="mut">Nie masz jeszcze pozycji. Otwórz spółkę ze skanera i kliknij „＋ Do portfela”.</p>'; return; }
        const rowna = 1 / Math.max(n, CEL[0]);
        $("pozycje").innerHTML = `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th>Werdykt</th><th>Wycena</th><th class="n">Akcje</th><th class="n">Śr. cena</th><th class="n">Kurs</th><th class="n">Wynik</th><th>Waga</th><th>Na co uważać</th><th></th></tr></thead><tbody>${wiersze.map((r, i) => {
            const o = r.k && r.k.metoda, w = o && o.wycena, waga = suma && r.wartPLN ? r.wartPLN / suma : null;
            const uwagi = [];
            if (!r.k) uwagi.push("spoza listy skanera — wklej odpowiedź AI z liczbami w analizie AI poniżej");
            else if (r.k.zrodlo === "AI") uwagi.push("spoza listy — werdykt z liczb przepisanych przez AI, sprawdź źródła na karcie");
            if (o) o.sprzedaz.filter((c) => c.s === "nie").forEach((c) => uwagi.push("⚠ " + c.n));
            if (waga && waga > 2 * rowna && w && ["drogo", "raczej_drogo"].includes(w.etykieta)) uwagi.push("duża waga przy wysokiej wycenie — rozważ stopniowe zmniejszanie");
            const wd = o ? o.werdykt : null;
            return `<tr>
              <td class="firma c-firma">${r.k ? `<a href="spolka.html?t=${encodeURIComponent(r.p.t)}&r=${r.p.market.toLowerCase()}"><b>${esc(r.k.n || r.p.t)}</b></a>` : `<b>${esc(r.p.t)}</b>`}<small>${esc(r.p.t)} · ${r.p.market}</small></td>
              <td class="c-wd">${wd ? M.werdyktPill(wd, r.k.zrodlo === "AI") : "–"}</td>
              <td data-l="Wycena">${w && w.etykieta ? pill(WYCENA, w.etykieta, WYCENA[w.etykieta].t) : "–"}</td>
              <td class="n" data-l="Akcje"><input type="number" min="0" step="any" value="${r.p.shares || ""}" data-i="${i}" data-pole="shares" style="width:90px" aria-label="Liczba akcji"></td>
              <td class="n" data-l="Śr. cena"><input type="number" min="0" step="any" value="${r.p.cost || ""}" data-i="${i}" data-pole="cost" style="width:90px" aria-label="Średnia cena"></td>
              <td class="n" data-l="Kurs">${cena(r.m.price, r.wal)}</td>
              <td data-l="Wynik" class="n ${ok(r.wynik) ? (r.wynik >= 0 ? "plus" : "minus") : ""}">${pct(r.wynik)}</td>
              <td data-l="Waga">${waga ? `<div class="waga ${waga > 2 * rowna ? "duza" : ""}" title="${pct(waga, 1, false)}"><i style="width:${Math.min(100, waga / (3 * rowna) * 100)}%"></i></div><small class="mut">${pct(waga, 1, false)}</small>` : '<span class="mut">–</span>'}</td>
              <td class="male c-szer" data-l="Na co uważać">${uwagi.length ? uwagi.map(esc).join("<br>") : '<span class="mut">teza aktualna?</span>'}
                <textarea class="teza" data-i="${i}" placeholder="Teza inwestycyjna: dlaczego ta spółka, co ma dowieźć…">${esc(r.p.thesis)}</textarea></td>
              <td class="c-gw"><a class="male" href="#${encodeURIComponent(r.p.market + ":" + r.p.t)}" title="Trzymać, dokupić czy sprzedać — analiza AI">Analiza AI</a> <button data-usun="${i}" aria-label="Usuń ${esc(r.p.t)}">✕</button></td></tr>`;
        }).join("")}</tbody></table></div>`;
    }

    $("pozycje").addEventListener("change", (e) => {
        const i = e.target.dataset.i;
        if (i != null && e.target.dataset.pole) { stan.pozycje[i][e.target.dataset.pole] = +e.target.value || 0; zapisz(); render(); }
    });
    $("pozycje").addEventListener("input", (e) => { if (e.target.classList.contains("teza")) { stan.pozycje[e.target.dataset.i].thesis = e.target.value; zapisz(); } });
    $("pozycje").addEventListener("click", (e) => {
        const b = e.target.closest("[data-usun]");
        if (b && window.confirm("Usunąć pozycję " + stan.pozycje[b.dataset.usun].t + "?")) { stan.pozycje.splice(+b.dataset.usun, 1); zapisz(); render(); }
    });
    $("add").addEventListener("click", async () => {
        const p = { t: $("ticker").value.trim().toUpperCase(), market: $("market").value, shares: +$("shares").value || 0, cost: +$("cost").value || 0, thesis: "", added: new Date().toISOString().slice(0, 10) };
        $("pf-blad").hidden = true;
        if (!p.t) return;
        if (stan.pozycje.some((x) => x.t === p.t && x.market === p.market)) { $("pf-blad").hidden = false; $("pf-blad").textContent = "Ta spółka już jest w portfelu."; return; }
        // spółka spoza listy skanera też może być w portfelu (użytkownik: „mam parę spółek, które nie są na liście”) — analiza w zakładce Analiza
        if (!(await karta(p)) && !window.confirm(`Spółki ${p.t} nie ma w danych rynku ${p.market}. Dodać ją mimo to? W analizie AI poniżej AI przepisze liczby z raportów, a aplikacja policzy z nich metodę (karta oznaczona „dane z AI”).`)) return;
        stan.pozycje.push(p); zapisz(); ["ticker", "shares", "cost"].forEach((id) => { $(id).value = ""; }); render();
    });
    // import z raportu XTB: podgląd zmian, potem „Zastosuj”
    let xtbPlan = null;
    const lista = (tyt, el, f) => el.length ? `<p class="male" style="margin:10px 0 4px"><b>${tyt}</b> (${el.length})</p><ul class="male xtb-lista">${el.map((x) => `<li>${f(x)}</li>`).join("")}</ul>` : "";
    const ile = (x) => (+x).toLocaleString("pl-PL", { maximumFractionDigits: 6 });
    const pokazPlan = () => {
        const pl = xtbPlan, w = (x) => x.market === "GPW" ? "zł" : "USD";
        const zmian = pl.nowe.length + pl.zmiany.length;
        $("xtb-podglad").innerHTML = lista("Nowe pozycje", pl.nowe, (x) => `<b>${esc(x.t)}</b> · ${x.market} ${x.nazwa ? `· ${esc(x.nazwa)}` : ""} — ${ile(x.shares)} szt. po ${ile(x.cost)} ${w(x)}`)
            + lista("Zmiana liczby akcji lub średniej ceny", pl.zmiany, (x) => `<b>${esc(x.t)}</b> · ${x.market} — ${ile(x.przed.shares)} → ${ile(x.shares)} szt., ${ile(x.przed.cost)} → ${ile(x.cost)} ${w(x)}`)
            + lista("Bez zmian", pl.bez, (x) => `${esc(x.t)} · ${x.market}`)
            + lista("Pominięte — poza GPW i USA (np. ETF na giełdzie w Londynie)", pl.pominiete, (x) => `${esc(x.symbol)} ${x.nazwa ? `· ${esc(x.nazwa)}` : ""} ${x.kat ? `(${esc(x.kat)})` : ""} — ${ile(x.shares)} szt.`)
            + lista("W portfelu, a nie ma ich w raporcie", pl.brak, (x) => `${esc(x.t)} · ${x.market}`)
            + (pl.brak.length ? `<label class="male" style="display:block;margin-top:8px"><input type="checkbox" id="xtb-usun"> usuń z portfela pozycje, których nie ma w raporcie (np. sprzedane albo na innym koncie)</label>` : "")
            + `<p style="margin-top:12px">${zmian || pl.brak.length ? `<button id="xtb-zastosuj" class="glowny">Zastosuj</button> ` : `<span class="mut male">Portfel zgadza się z raportem. </span>`}<button id="xtb-anuluj">Anuluj</button></p>`;
    };
    $("xtb-plik").addEventListener("change", async (e) => {
        const f = e.target.files && e.target.files[0];
        if (!f) return;
        try {
            xtbPlan = XTB.plan(stan.pozycje, await XTB.wczytaj(await f.arrayBuffer()));
            pokazPlan();
        } catch (err) {
            xtbPlan = null;
            $("xtb-podglad").innerHTML = `<p class="blad" style="margin-top:10px">${esc(err.message || String(err))}</p>`;
        }
    });
    $("xtb-podglad").addEventListener("click", (e) => {
        if (e.target.id === "xtb-anuluj") { xtbPlan = null; $("xtb-podglad").innerHTML = ""; $("xtb-plik").value = ""; }
        if (e.target.id === "xtb-zastosuj" && xtbPlan) {
            const usun = !!($("xtb-usun") && $("xtb-usun").checked);
            stan.pozycje = XTB.zastosuj(stan.pozycje, xtbPlan, usun, new Date().toISOString().slice(0, 10));
            const n = xtbPlan.nowe.length, z = xtbPlan.zmiany.length, u = usun ? xtbPlan.brak.length : 0;
            zapisz(); xtbPlan = null; $("xtb-plik").value = "";
            $("xtb-podglad").innerHTML = `<p class="male" style="margin-top:10px">✓ Wczytano: ${n} nowych, ${z} zmienionych${u ? `, ${u} usuniętych` : ""}.</p>`;
            render();
        }
    });

    fetch("data/lista.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).then((d) => { usdpln = d.usdpln || null; }).catch(() => {}).finally(render);
})();
