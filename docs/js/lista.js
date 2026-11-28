// Lista 500 spółek: filtry, sortowanie, obserwowane (localStorage), przejście do karty spółki.
"use strict";
(function () {
    const $ = (id) => document.getElementById(id);
    const KLUCZ = "momentum_lista_v1", OBS = "momentum_obserwowane";
    const czytaj = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } };
    const zapisz = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* tryb prywatny */ } };
    let D = null, st = czytaj(KLUCZ, { sort: "ogolna", kier: -1 }), obs = czytaj(OBS, []);
    const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const slug = (s) => (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l").replace(/\s+/g, "-");
    const oc = (x) => `<span class="ocena ${W.klasaOceny(x)}">${W.ok(x) ? W.fmtNum(x, 1) : "–"}</span>`;
    const stl = (v) => v ? `${v[0]}/${v[1]}` : "–";

    let MIEJSCA = {};
    function rysuj() {
        const [strat, min] = ($("strategia").value || "|").split("|");
        const f = { q: $("q").value, sektor: $("sektor").value, typ: $("typ").value, wycena: $("wycena").value, strategia: strat, min: +min, obserwowane: $("obs").checked, lista: obs, jakosc: $("jak").checked, duzy: $("duz").checked, dyw: $("dyw").checked, buffett: $("buf").checked, insiderzy: $("ins").checked, sila: $("sila").checked, przewaga: $("prz").checked };
        let rows = W.sortuj(W.filtruj(D.rows, f), st.sort, st.kier);
        if (f.przewaga) rows = rows.map((r, i) => [r, i]).sort((a, b) => (W.buffettReszta(b[0]) - W.buffettReszta(a[0])) || ((W.dobraWycena(a[0]) === "dobra" ? 0 : 1) - (W.dobraWycena(b[0]) === "dobra" ? 0 : 1)) || a[1] - b[1]).map((x) => x[0]);
        $("prz-btn").setAttribute("aria-pressed", f.przewaga ? "true" : "false");
        $("ile").textContent = `${rows.length} z ${D.rows.length} spółek`;
        $("lista").innerHTML = rows.map((r) => `<tr data-t="${esc(r.t)}">
            <td><span class="gw ${obs.includes(r.t) ? "" : "off"}" data-gw="${esc(r.t)}" title="Obserwuj">★</span></td>
            <td class="n mut">${MIEJSCA[r.t] || "–"}</td>
            <td class="firma"><b>${esc(r.n)}</b>${W.buffettFiltr(r) ? ` <span class="przew" title="Przechodzi 3 kluczowe reguły Buffetta; reszta 8 reguł: ${W.buffettReszta(r)} z 5">🏰 reszta ${W.buffettReszta(r)}/5</span>${W.dobraWycena(r) === "dobra" ? ' <span class="jakosc" title="PEG 1–2: wycena uczciwa za dobrą spółkę">✓ dobra wycena</span>' : W.dobraWycena(r) === "bardzo tania" ? ' <span class="przew" title="PEG poniżej 0,5: bardzo tanie spółki często mają haczyk — sprawdź">bardzo tania — haczyk?</span>' : W.dobraWycena(r) === "tania" ? ' <span class="przew" title="PEG 0,5–1: taniej niż uczciwie">tania</span>' : ""}` : ""}${W.jakosc77(r) ? ' <span class="jakosc" title="Spełnia wszystkie 7 kryteriów jakości">✔ Jakość 7/7</span>' : ""}${W.duzy(r) ? ' <span class="jakosc duzy-z" title="Duża spółka rosnąca od 10+ lat z dobrymi fundamentami — PEG 1–2 to cena godziwa">🏛 Duży zwycięzca</span>' : ""}${r.dw ? ' <span class="dyw" title="Dywidenda wypłacana co roku przez 5 lat, bez cięcia">💰</span>' : ""}${r.bf ? ' <span class="dyw" title="Przewaga Buffetta: marża netto > 20 %, dług długoterminowy ≤ 4 × zysk, SG&A < 30 % zysku brutto">🏰</span>' : ""}${r.ik ? ` <span class="dyw" title="Zarząd lub rada kupili akcje na rynku w ostatnich 12 mies. (${r.ik} os.) — wg Lyncha dobry znak">👤</span>` : ""}<small>${esc(r.t)} · ${esc(r.s || "")} · ${esc(r.i || "")}</small></td>
            <td class="n ogolna">${r.sp ? `<span class="spadek" title="Fundamenty słabną 2 lata z rzędu: ${esc(r.sp.join(" i "))}">⬇</span> ` : ""}${r.moje ? `<span class="moje" title="Ocena z Twoimi danymi (${r.moje})">✎</span> ` : ""}${r.kp && r.kp[2] && !r.moje ? `<span class="uwaga" title="Niepełne dane: ${r.kp[0]} z ${r.kp[1]} wskaźników — ocena może być zaburzona">⚠</span> ` : ""}${oc(r.o.ogolna)}</td>
            <td class="n dod" data-l="Wzrost">${oc(r.o.wzrost)}</td><td class="n" data-l="Siła">${oc(r.o.sila)}</td><td class="n dod" data-l="Wycena">${oc(r.o.wycena)}</td>
            <td class="typ">${esc(r.typ || "–")}</td>
            <td class="n">${W.ok(r.peg) && r.peg > 0 ? W.fmtNum(r.peg, 2) : "–"}</td>
            <td class="n ${r.dcf_pot > 0 ? "plus" : r.dcf_pot < 0 ? "minus" : ""}">${W.fmtPct(r.dcf_pot, 0, true)}</td>
            <td>${r.et ? `<span class="pill p-${slug(r.et)}">${esc(r.et)}</span>` : "–"}</td>
            <td class="n">${stl(r.st["7/7 (niskie ryzyko)"])}</td><td class="n">${stl(r.st["Jakość (7 kryteriów)"])}</td>
            <td class="n ${r.zw && r.zw["1r"] > 0 ? "plus" : "minus"}">${W.fmtPct(r.zw && r.zw["1r"], 0, true)}</td>
            <td class="n">${W.fmtUsd(r.mc, 0)}</td></tr>`).join("");
        document.querySelectorAll("th[data-k]").forEach((th) => { th.textContent = th.textContent.replace(/ [▲▼]$/, "") + (th.dataset.k === st.sort ? (st.kier > 0 ? " ▲" : " ▼") : ""); });
    }
    function opcje(id, wartosci) { $(id).insertAdjacentHTML("beforeend", wartosci.map((v) => `<option>${esc(v)}</option>`).join("")); }
    function podlacz() {
        ["q", "sektor", "typ", "wycena", "strategia", "obs", "jak", "duz", "dyw", "buf", "ins", "sila"].forEach((id) => $(id).addEventListener("input", rysuj));
        document.querySelectorAll("th[data-k]").forEach((th) => th.addEventListener("click", () => {
            const k = th.dataset.k; st = { sort: k, kier: st.sort === k ? -st.kier : (k === "peg" || k === "nazwa" ? 1 : -1) }; zapisz(KLUCZ, st); rysuj();
        }));
        const dod = () => { $("tab").classList.toggle("z-dod", $("dod").checked); try { localStorage.setItem("fundamenta_dod_kol", $("dod").checked ? "1" : ""); } catch (e) { /* brak pamięci */ } };
        try { $("dod").checked = localStorage.getItem("fundamenta_dod_kol") === "1"; } catch (e) { /* brak pamięci */ }
        $("dod").addEventListener("input", dod); $("tab").classList.toggle("z-dod", $("dod").checked);
        $("prz-btn").addEventListener("click", () => { $("prz").checked = !$("prz").checked; try { localStorage.setItem("fundamenta_prz", $("prz").checked ? "1" : ""); } catch (e) { /* brak pamięci */ } rysuj(); });
        try { $("prz").checked = localStorage.getItem("fundamenta_prz") === "1"; } catch (e) { /* brak pamięci */ }
        $("lista").addEventListener("click", (e) => {
            const g = e.target.closest("[data-gw]");
            if (g) { const t = g.dataset.gw; obs = obs.includes(t) ? obs.filter((x) => x !== t) : [...obs, t]; zapisz(OBS, obs); rysuj(); return; }
            const tr = e.target.closest("tr[data-t]"); if (tr) location.href = "spolka.html?t=" + encodeURIComponent(tr.dataset.t);
        });
    }
    fetch("data/lista.json", { cache: "no-cache" }).then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then((d) => {
        D = d;
        const wl = czytaj("fundamenta_wlasne", {});     // własne dane z karty spółki: ocena przeliczona w przeglądarce
        d.rows.forEach((r) => { if (wl[r.t] && wl[r.t].o) { r.o = wl[r.t].o; r.moje = Object.keys(wl[r.t].w || {}).length; } });
        W.sortuj(d.rows, "ogolna", -1).filter((r) => r.o && W.ok(r.o.ogolna)).forEach((r, i) => { MIEJSCA[r.t] = i + 1; });
        const pl = (x) => { const [y, m, dd] = x.split("-"); return `${dd}.${m}.${y}`; };
        $("asof").textContent = pl(d.generated_at) + (d.fv_data && d.fv_data < d.generated_at ? ` (ceny i sprawozdania; prognozy EPS i marże z Finviz z ${pl(d.fv_data)})` : "");
        opcje("sektor", d.sektory);
        opcje("typ", W.TYPY_LYNCH);
        opcje("wycena", ["Bardzo tania", "Niedowartościowana", "Wyceniona uczciwie", "Droga", "Bardzo droga"]);
        podlacz(); rysuj();
    }).catch((e) => { const el = $("err"); el.hidden = false; el.textContent = `Nie udało się wczytać data/lista.json (${e.message}). Uruchom workflow „Dane spółek” w GitHub Actions.`; });
})();
