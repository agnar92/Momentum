// Zakładka „Analiza”, sekcja „Przegląd” (logika: kwartal.js / window.KW). Kolejka spółek z powodem, paczki krótkich promptów, jedno pole
// na odpowiedzi, sugestia metody i AI obok siebie, Twoja decyzja z notatką i raport „co się zmieniło od ostatniego przeglądu”.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const el = $("prz-kw");
    if (!el) return;
    const { esc, pct, pill, WERDYKT, WYCENA } = M;
    const st = localStorage;
    const czyt = (k, d) => { try { return JSON.parse(st.getItem(k)) ?? d; } catch { return d; } };
    const dzis = () => new Date().toISOString().slice(0, 10);
    let wiersze = { USA: [], GPW: [] }, otwarty = "", komunikat = "";
    const karty = {};
    const karta = (x) => {
        const u = x.rynek === "GPW" ? `data/gpw/spolki/${encodeURIComponent(x.t)}.json` : `data/spolki/${encodeURIComponent(x.t)}.json`;
        if (!karty[x.id]) karty[x.id] = fetch(u, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null);
        return karty[x.id];
    };
    const pozycje = () => (czyt("fundamenta_portfel", {}).pozycje || []).map((p) => ({ t: p.t, market: p.market || "USA", thesis: p.thesis ?? p.historia ?? "" }));
    const kolejka = () => KW.kolejka(wiersze, pozycje(), czyt("fundamenta_obserwowane_v3", []), czyt("fundamenta_analiza_v1", {}), st, dzis());
    const link = (x) => `spolka.html?t=${encodeURIComponent(x.t)}&r=${x.rynek.toLowerCase()}`;
    const zrodlo = (s) => /^https?:\/\//.test(s) ? `<a href="${esc(s)}" target="_blank" rel="noopener">${esc(s.replace(/^https?:\/\/(www\.)?/, "").slice(0, 48))}</a>` : esc(s);
    const SUG_K = { sprzedaj: "zly", sprawdz: "uwaga", dokup: "dobry", trzymaj: "neutr", kandydat: "dobry", obserwuj: "uwaga", brak: "brak" };
    const KIER_K = { sprzedaj: "zly", dokup: "dobry", trzymaj: "neutr", obserwuj: "uwaga" };
    const KIER_T = { sprzedaj: "Sprzedaj", dokup: "Dokup / kup", trzymaj: "Trzymaj", obserwuj: "Obserwuj" };
    const TEZA_T = { dziala: ["Teza działa", "dobry"], slabnie: ["Teza słabnie", "uwaga"], zlamana: ["Teza złamana", "zly"], brak: ["Brak tezy", "brak"] };
    const p = (k, t) => `<span class="pill ${k}">${esc(t)}</span>`;

    // sugestia AI: krótkie przeglądy z bieżącego kwartału (starsze tylko, gdy nie ma nowszych) + decyzje z raportu „trzymać / sprzedać”
    function sugAIx(x) {
        const kw = x.w && x.w.kw, d = x.delta, akt = d.filter((o) => !kw || o.kw >= kw);
        const l = (akt.length ? akt : d).map((o) => ({ model: o.model, k: o.n.sug.k, dl: o.n.sug.dl, data: o.data, stare: !akt.length }));
        return { s: KW.sugAI(l), stare: !akt.length && l.length > 0 };
    }
    function sugAIHTML(x) {
        const { s, stare } = sugAIx(x);
        if (!s) return '<span class="mut">–</span>';
        const glosy = Object.entries(s.glosy).map(([k, n]) => `${n}× ${KIER_T[k] || k}`).join(", ");
        return `${p(KIER_K[s.k] || "brak", KIER_T[s.k] || s.k)}<small class="mut"> ${s.n > 1 ? glosy : "1 model"}${stare ? " · z poprzedniego kwartału" : ""}</small>${s.spor ? '<br><small class="minus">modele się nie zgadzają — przeczytaj obie strony</small>' : ""}`;
    }
    function decyzjaHTML(x) {
        const d = x.dec, dz = d && d.data === dzis() ? d : null;
        const btn = Object.entries(KW.DECYZJE).map(([k, o]) => `<button type="button" class="kw-dec${dz && dz.decyzja === k ? " wl" : ""}" data-dec="${k}" data-id="${esc(x.id)}" aria-pressed="${!!(dz && dz.decyzja === k)}">${esc(x.pf || k !== "dokup" ? o.t.replace(" / kup", "") : "Kup")}</button>`).join("");
        return `<div class="kw-decyzje">${btn}</div><input class="kw-notatka" data-notatka="${esc(x.id)}" type="text" placeholder="jedno zdanie: dlaczego" value="${esc(dz ? dz.notatka : "")}" aria-label="Notatka do decyzji">
          ${d ? `<small class="mut">ostatnio: ${esc(KW.DECYZJE[d.decyzja] ? KW.DECYZJE[d.decyzja].t : d.decyzja)} · ${esc(d.data)}</small>` : ""}`;
    }
    const firma = (x) => `<a href="${link(x)}"><b>${esc((x.w && x.w.n) || x.t)}</b></a><small>${esc(x.t)} · ${x.rynek}${x.pf ? " · portfel" : ""}${x.kl ? " · krótka lista" : ""}${x.gw ? " · ★" : ""}</small>`;
    function wierszHTML(x) {
        const ot = otwarty === x.id, w = x.w;
        return `<tr class="${ot ? "prz-otw" : ""}${x.zrobione ? " kw-zrobione" : ""}"><td class="firma c-firma">${x.zrobione ? '<span class="plus" title="Zdecydowano dziś">✓</span> ' : ""}${firma(x)}</td>
          <td class="c-szer" data-l="Dlaczego tu">${x.powody.map(esc).join("<br>")}</td>
          <td class="c-szer" data-l="Metoda">${w ? pill(WERDYKT, w.wd) + (w.et && WYCENA[w.et] ? " " + pill(WYCENA, w.et, WYCENA[w.et].k2 || WYCENA[w.et].t) : "") : ""}<br>${p(SUG_K[x.sug.k] || "brak", x.sug.t)}<br><small class="mut">${esc(x.sug.dl)}</small></td>
          <td class="c-szer" data-l="Sugestia AI">${sugAIHTML(x)}</td>
          <td data-l="Twoja decyzja" class="kw-dec-kom c-szer">${decyzjaHTML(x)}</td>
          <td class="c-gw"><button type="button" class="${ot ? "" : "glowny"}" data-kw-otworz="${esc(x.id)}" aria-expanded="${ot}">${ot ? "Zwiń ▲" : "Raport ▼"}</button></td></tr>
          ${ot ? `<tr class="prz-rozw"><td colspan="6" class="c-szer"><div id="kw-raport">Wczytywanie…</div></td></tr>` : ""}`;
    }
    const tabela = (l) => `<div class="tabela-wrap"><table class="mob-karty kw-tab"><thead><tr><th>Spółka</th><th>Dlaczego w kolejce</th><th>Sugestia metody (twarde dane)</th><th>Sugestia AI</th><th>Twoja decyzja</th><th></th></tr></thead><tbody>${l.map(wierszHTML).join("")}</tbody></table></div>`;

    // raport „co się zmieniło” — po rozwinięciu wiersza
    async function raportHTML(x) {
        const k = await karta(x), kw = k && k.metoda && (k.metoda.kwartaly || []).slice(-1)[0];
        const zm = KW.zmiany(x.dec0, x.w);
        const r = [];
        r.push(`<h4>Co się zmieniło od ostatniego przeglądu${x.dec0 ? ` (${esc(x.dec0.data)})` : ""}</h4>`);
        if (!x.dec0) r.push('<p class="mut male">To pierwszy przegląd — po Twojej decyzji aplikacja zapamięta werdykt, wycenę, kurs i kwartał, a następnym razem pokaże tu różnice.</p>');
        else if (!zm.length) r.push('<p class="mut male">Bez zmian w twardych danych.</p>');
        else r.push(`<ul class="male kw-zm">${zm.map((z) => z.co === "Kurs" ? `<li>Kurs: ${esc(z.bylo)} → ${esc(z.jest)} <b class="${z.zm >= 0 ? "plus" : "minus"}">${pct(z.zm)}</b></li>` : `<li class="${z.zle ? "minus" : ""}">${esc(z.co)}: ${esc(z.bylo)} → <b>${esc(z.jest)}</b>${z.nowy ? " (nowy raport)" : ""}</li>`).join("")}</ul>`);
        if (kw) r.push(`<p class="male">Ostatni kwartał w danych (${esc(kw.kw)}): przychody r/r <b class="${kw.przychody_rr >= 0 ? "plus" : "minus"}">${pct(kw.przychody_rr)}</b>, EBIT r/r <b class="${kw.ebit_rr >= 0 ? "plus" : "minus"}">${pct(kw.ebit_rr)}</b>.</p>`);
        r.push(`<p class="male">Analiza miękka: ${x.miekka.s === "ok" ? `aktualna (${esc(x.miekka.data)})${x.miekka.pk ? ` · Twoje ✓ ${x.miekka.pk.suma}/${x.miekka.pk.max}` : ""}` : x.miekka.s === "stara" ? `starsza niż rok (${esc(x.miekka.data)}) — zrób pełną raz w roku` : "brak"} · <a href="${link(x)}#k4">karta spółki, krok 5</a></p>`);
        // odpowiedzi „co się zmieniło”
        if (x.delta.length) {
            r.push("<h4>AI: co się zmieniło po raporcie <small class=\"mut\">(fakty do sprawdzenia w źródłach)</small></h4>");
            x.delta.forEach((o) => {
                const n = o.n, tz = TEZA_T[n.teza.s];
                r.push(`<div class="kw-odp"><div class="kw-odp-h"><b>${esc(o.model)}</b> <small class="mut">${esc(o.data)}${n.okres ? " · " + esc(n.okres) : ""}${n.pew ? " · pewność " + esc(n.pew) : ""}</small> <button type="button" class="link" data-kw-usun="${esc(x.id)}" data-typ="delta" data-model="${esc(o.model)}">usuń</button></div>
                  ${n.sug.k ? `<p>${p(KIER_K[n.sug.k], KIER_T[n.sug.k])} ${esc(n.sug.dl)}</p>` : ""}
                  ${tz ? `<p>${p(tz[1], tz[0])} ${esc(n.teza.dl)}</p>` : ""}
                  ${n.prog.k || n.prog.co ? `<p class="male"><b>Prognozy:</b> ${esc(n.prog.k)}${n.prog.co ? " — " + esc(n.prog.co) : ""} ${n.prog.zr ? zrodlo(n.prog.zr) : ""}</p>` : ""}
                  <div class="kw-dwie">${n.dobre.length ? `<div><b class="plus">Nowe dobre</b><ul class="male">${n.dobre.map((t) => `<li>${esc(t)}</li>`).join("")}</ul></div>` : ""}${n.zle.length ? `<div><b class="minus">Nowe złe</b><ul class="male">${n.zle.map((t) => `<li>${esc(t)}</li>`).join("")}</ul></div>` : ""}</div>
                  ${n.obiet.length ? `<p class="male"><b>Obietnice zarządu:</b></p><ul class="male">${n.obiet.map((b) => `<li>${esc(b.o)} — <b>${esc(b.s || "?")}</b> ${b.zr ? zrodlo(b.zr) : ""}</li>`).join("")}</ul>` : ""}
                  ${n.patrz.length ? `<p class="male"><b>Na co patrzeć:</b> ${n.patrz.map((b) => esc(b.co) + (b.kiedy ? ` (${esc(b.kiedy)})` : "")).join("; ")}</p>` : ""}
                  ${n.zr.length ? `<p class="male mut">Źródła: ${n.zr.map(zrodlo).join(" · ")}</p>` : '<p class="male minus">Bez źródeł — traktuj jak niepewne.</p>'}</div>`);
            });
        }
        // argumenty przeciw
        const prz = KW.odpowiedzi(st, x.id, "przeciw");
        r.push(`<h4>Argumenty przeciw <button type="button" data-kw-przeciw="${esc(x.id)}">Kopiuj prompt: argumenty przeciw</button></h4>`);
        if (!prz.length) r.push('<p class="mut male">Przed decyzją „dokup / kup” albo gdy coś Cię niepokoi: skopiuj prompt, wklej w czat z modelem, a jego blok JSON wklej w pole „Wklej odpowiedzi AI” wyżej.</p>');
        prz.forEach((o) => r.push(`<div class="kw-odp"><div class="kw-odp-h"><b>${esc(o.model)}</b> <small class="mut">${esc(o.data)}</small> <button type="button" class="link" data-kw-usun="${esc(x.id)}" data-typ="przeciw" data-model="${esc(o.model)}">usuń</button></div>
            <ul class="male">${o.n.arg.map((a) => `<li><b>${esc(a.a)}</b>${a.waga ? ` <small class="mut">(${esc(a.waga)})</small>` : ""}${a.dow ? " — " + esc(a.dow) : ""} ${a.zr ? zrodlo(a.zr) : ""}</li>`).join("")}</ul>
            ${o.n.slabe ? `<p class="male"><b>Najsłabszy punkt tezy:</b> ${esc(o.n.slabe)}</p>` : ""}${o.n.obali ? `<p class="male"><b>Co by to zmieniło:</b> ${esc(o.n.obali)}</p>` : ""}</div>`));
        // historia decyzji
        const hist = KW.decyzje(st, x.id);
        if (hist.length) r.push(`<h4>Twoje decyzje</h4><ul class="male">${hist.slice().reverse().map((d) => `<li>${esc(d.data)}: <b>${esc((KW.DECYZJE[d.decyzja] || {}).t || d.decyzja)}</b>${d.notatka ? ` — „${esc(d.notatka)}”` : ""} <small class="mut">(metoda: ${esc(KW.WD_T[d.wd] || d.wd || "–")}, wycena ${esc(KW.WYC_T[d.et] || "–")}, kurs ${esc(d.cena ?? "–")}${d.sug_ai ? `, AI: ${esc(KIER_T[d.sug_ai] || d.sug_ai)}` : ""})</small> <button type="button" class="link" data-kw-usun-dec="${esc(x.id)}" data-data="${esc(d.data)}">usuń</button></li>`).join("")}</ul>`);
        return r.join("");
    }

    // paczki promptów
    const STATUS = (ok, n) => ok === n ? `<span class="pill dobry">✓ ${ok}/${n}</span>` : ok ? `<span class="pill uwaga">${ok}/${n}</span>` : `<span class="pill brak">⏳ 0/${n}</span>`;
    function paczkiHTML(pk) {
        const kw = (x) => x.w && x.w.kw;
        const dDelta = (x) => x.delta.some((o) => !kw(x) || o.kw >= kw(x));
        const l = [];
        pk.delta.forEach((g, i) => l.push(`<li><b>Co się zmieniło ${i + 1}</b> <small class="mut">(${g.map((x) => esc(x.t)).join(", ")})</small> ${STATUS(g.filter(dDelta).length, g.length)} <button type="button" data-kw-kopiuj="delta" data-i="${i}">Kopiuj prompt</button></li>`));
        const mi = (g, i) => (`<li><b>Analiza miękka ${i + 1}</b> <small class="mut">(${g.map((x) => esc(x.t)).join(", ")} — raz w roku)</small> ${STATUS(g.filter((x) => x.miekka.s === "ok").length, g.length)} <button type="button" data-kw-kopiuj="miekka" data-i="${i}">Kopiuj prompt</button></li>`);
        pk.miekka.slice(0, KW.NA_RAZ.miekka).forEach((g, i) => l.push(mi(g, i)));
        const reszta = pk.miekka.slice(KW.NA_RAZ.miekka);
        if (reszta.length) l.push(`<li class="kw-wiecej"><details><summary>Kolejne paczki analizy miękkiej (${reszta.length}) — na następne sesje</summary><ol start="${l.length + 1}">${reszta.map((g, j) => mi(g, j + KW.NA_RAZ.miekka)).join("")}</ol></details></li>`);
        return l.length ? `<ol class="kw-paczki">${l.join("")}</ol>` : '<p class="mut male">Nic do zapytania AI — wszystkie spółki w kolejce mają aktualne odpowiedzi albo nic się nie zmieniło.</p>';
    }
    function podsumowanieHTML(kol) {
        const od = new Date(Date.now() - 45 * 864e5).toISOString().slice(0, 10);
        const l = kol.filter((x) => x.dec && x.dec.data >= od).sort((a, b) => String(b.dec.data).localeCompare(String(a.dec.data)));
        if (!l.length) return '<p class="mut male">Jeszcze bez decyzji w ostatnich 45 dniach.</p>';
        return `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th>Twoja decyzja</th><th>Notatka</th><th>Data</th><th>Metoda wtedy</th><th>AI wtedy</th></tr></thead><tbody>${l.map((x) => { const d = x.dec, o = KW.DECYZJE[d.decyzja] || { t: d.decyzja, k: "brak" }; return `<tr><td class="firma c-firma">${firma(x)}</td><td data-l="Decyzja">${p(o.k, o.t)}</td><td data-l="Notatka">${esc(d.notatka || "–")}</td><td data-l="Data">${esc(d.data)}</td><td data-l="Metoda wtedy">${esc(d.sug_metoda || "–")}</td><td data-l="AI wtedy">${esc(KIER_T[d.sug_ai] || d.sug_ai || "–")}</td></tr>`; }).join("")}</tbody></table></div>`;
    }

    // długie grupy (kandydaci z krótkiej listy): pierwsze NA_RAZ.kandydaci od razu, reszta zwinięta
    function grupaHTML(g, l) {
        const n = KW.NA_RAZ.kandydaci, wiecej = l.slice(n);
        return `<h4 class="kw-grupa">${esc(g)} <small class="mut">(${l.length})</small></h4>${tabela(l.slice(0, n))}${wiecej.length ? `<details class="kw-bez"${wiecej.some((x) => x.id === otwarty) ? " open" : ""}><summary>Pokaż pozostałe (${wiecej.length}): ${wiecej.slice(0, 12).map((x) => esc(x.t)).join(", ")}${wiecej.length > 12 ? "…" : ""}</summary>${tabela(wiecej)}</details>` : ""}`;
    }
    let ostKol = [], ostPk = { delta: [], miekka: [] };
    async function render() {
        const kol = kolejka(), pk = KW.paczki(kol);
        ostKol = kol; ostPk = pk;
        const doZrobienia = kol.filter((x) => x.prio < 9), bez = kol.filter((x) => x.prio === 9);
        const grupy = [...new Set(doZrobienia.map((x) => x.grupa))];
        const pf = kol.filter((x) => x.pf).length, decDzis = kol.filter((x) => x.dec && x.dec.data === dzis()).length;
        el.innerHTML = `
          <div class="liczby">
            <div class="liczba"><small>Do przejrzenia (zostało)</small><b>${doZrobienia.filter((x) => !x.zrobione).length} / ${doZrobienia.length}</b></div>
            <div class="liczba"><small>Bez zmian — pomiń</small><b>${bez.length}</b></div>
            <div class="liczba"><small>W kolejce: portfel / krótka lista / ★</small><b>${pf} / ${kol.filter((x) => x.kl && !x.pf).length} / ${kol.filter((x) => x.gw && !x.pf && !x.kl).length}</b></div>
            <div class="liczba"><small>Twoje decyzje dziś</small><b>${decDzis}</b></div>
          </div>
          <div class="kw-kroki">
            <div><h3>1. Zapytaj AI paczkami</h3><p class="mut male">Każdy prompt to kilka spółek naraz i jeden blok JSON w odpowiedzi. Wklej go w czat z modelem z wyszukiwaniem (nowy czat na paczkę).</p>${paczkiHTML(pk)}</div>
            <div><h3>2. Wklej odpowiedzi AI</h3><p class="mut male">Cała odpowiedź modelu albo sam blok JSON — kilka naraz też. Aplikacja sama przypisze spółki.</p>
              <textarea id="kw-wklej" rows="5" placeholder='{"typ": "przeglad_kwartalny", "model": "…", "spolki": […]}'></textarea>
              <div class="kw-wklej-dol"><button type="button" class="glowny" id="kw-wczytaj">Wczytaj odpowiedź</button> <label class="male">albo pliki <input type="file" id="kw-pliki" accept=".json,.txt,application/json,text/plain" multiple></label></div>
              ${komunikat ? `<p class="male kw-kom">${komunikat}</p>` : ""}</div>
          </div>
          <h3>3. Zdecyduj — od najważniejszych</h3>
          ${doZrobienia.length ? grupy.map((g) => grupaHTML(g, doZrobienia.filter((x) => x.grupa === g))).join("") : '<p class="mut">Nic pilnego — wszystkie spółki bez zmian od Twojej ostatniej decyzji.</p>'}
          ${bez.length ? `<details class="kw-bez"${bez.some((x) => x.id === otwarty) ? " open" : ""}><summary>Bez zmian — pomiń (${bez.length}): ${bez.slice(0, 12).map((x) => esc(x.t)).join(", ")}${bez.length > 12 ? "…" : ""}</summary>${tabela(bez)}</details>` : ""}
          <h3>4. Podsumowanie decyzji <small class="mut">(ostatnie 45 dni)</small></h3>
          ${podsumowanieHTML(kol)}`;
        const r = $("kw-raport"), x = kol.find((y) => y.id === otwarty);
        if (r && x) r.innerHTML = await raportHTML(x);
    }

    const kopiuj = (tekst, btn) => (navigator.clipboard ? navigator.clipboard.writeText(tekst) : Promise.reject()).then(() => {
        if (btn) { const t = btn.textContent; btn.textContent = "Skopiowano ✓"; setTimeout(() => { btn.textContent = t; }, 1500); }
    }).catch(() => { window.prompt("Skopiuj prompt:", tekst); });
    const pozPf = (x) => pozycje().find((q) => q.market + ":" + q.t === x.id) || null;
    async function wejscie(g) { const k = await Promise.all(g.map(karta)); return g.map((x, i) => ({ x, k: k[i], poz: pozPf(x) })); }

    function wczytaj(tekst) {
        const pula = ostKol.map((x) => x.id), w = KW.wczytaj(tekst, pula), d = dzis();
        if (!w.wpisy.length) { komunikat = `<span class="minus">${esc(w.blad)}</span>`; render(); return; }
        const mk = czyt("fundamenta_analiza_v1", {});
        const zap = { delta: [], przeciw: [], miekka: [] };
        w.wpisy.forEach((e) => {
            const x = ostKol.find((y) => y.id === e.id), kw = (x && x.w && x.w.kw) || "", data = w.data || d;
            if (e.typ === "miekka") { mk[e.id] = AI.dodajOdpowiedz(mk[e.id], JSON.stringify(e.obiekt), e.obiekt.model, kw, data); }
            else KW.zapiszOdp(st, e.id, e.typ, e.obiekt.model, kw, data, e.obiekt);
            zap[e.typ].push(e.id.split(":")[1]);
        });
        if (zap.miekka.length) try { st.setItem("fundamenta_analiza_v1", JSON.stringify(mk)); } catch { /* tryb prywatny */ }
        komunikat = `<span class="plus">Wczytano${w.model ? ` (${esc(w.model)})` : ""}:</span> ${[["delta", "co się zmieniło"], ["miekka", "analiza miękka"], ["przeciw", "argumenty przeciw"]].filter(([k]) => zap[k].length).map(([k, t]) => `${t}: ${zap[k].map(esc).join(", ")}`).join(" · ")}${w.obce.length ? ` · <span class="minus">pominięte: ${w.obce.map(esc).join(", ")}</span>` : ""}`;
        if (window.DZ) DZ.dopisz(st, KW.dziennik(st));
        render();
    }

    el.addEventListener("click", async (e) => {
        const b = e.target.closest("button");
        if (!b) return;
        if (b.dataset.kwKopiuj) {
            const g = ostPk[b.dataset.kwKopiuj][+b.dataset.i];
            if (!g) return;
            const s = await wejscie(g);
            kopiuj(b.dataset.kwKopiuj === "delta" ? KW.promptDelta(s, dzis()) : KW.promptMiekka(s, dzis()), b);
        } else if (b.dataset.kwPrzeciw) {
            const x = ostKol.find((y) => y.id === b.dataset.kwPrzeciw);
            if (x) kopiuj(KW.promptPrzeciw((await wejscie([x]))[0], dzis()), b);
        } else if (b.dataset.kwOtworz) {
            otwarty = otwarty === b.dataset.kwOtworz ? "" : b.dataset.kwOtworz; render();
        } else if (b.dataset.dec) {
            const x = ostKol.find((y) => y.id === b.dataset.id);
            if (!x) return;
            const inp = el.querySelector(`input[data-notatka="${CSSesc(x.id)}"]`), d = dzis();
            const dz = x.dec && x.dec.data === d && x.dec.decyzja === b.dataset.dec;
            if (dz) KW.usunDecyzje(st, x.id, d);   // drugie kliknięcie tej samej decyzji — cofnij
            else KW.zapiszDecyzje(st, x.id, Object.assign({ data: d, decyzja: b.dataset.dec, notatka: inp ? inp.value.trim() : "" }, KW.migawka(x.w), { sug_metoda: x.sug.t, sug_ai: (sugAIx(x).s || {}).k || "" }));
            if (window.DZ) DZ.dopisz(st, KW.dziennik(st));
            render();
        } else if (b.dataset.kwUsun) {
            if (!window.confirm(`Usunąć odpowiedź modelu ${b.dataset.model}?`)) return;
            KW.usunOdp(st, b.dataset.kwUsun, b.dataset.typ, b.dataset.model); render();
        } else if (b.dataset.kwUsunDec) {
            KW.usunDecyzje(st, b.dataset.kwUsunDec, b.dataset.data); render();
        } else if (b.id === "kw-wczytaj") wczytaj($("kw-wklej").value);
    });
    // notatka zmieniona po kliknięciu decyzji — zapisz do dzisiejszej decyzji
    el.addEventListener("change", async (e) => {
        const t = e.target;
        if (t.id === "kw-pliki") { const tx = await Promise.all([...t.files].map((f) => f.text())); wczytaj(tx.join("\n\n")); return; }
        if (!t.dataset.notatka) return;
        const x = ostKol.find((y) => y.id === t.dataset.notatka);
        if (x && x.dec && x.dec.data === dzis()) KW.zapiszDecyzje(st, x.id, Object.assign({}, x.dec, { notatka: t.value.trim() }));
    });
    const CSSesc = (s) => String(s).replace(/["\\]/g, "\\$&");

    Promise.all([["USA", "data/lista.json"], ["GPW", "data/gpw.json"]].map(([rk, u]) => fetch(u, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null).then((d) => { wiersze[rk] = (d && d.rows) || []; })))
        .then(render);
})();
