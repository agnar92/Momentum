// Lista spółek: ranking wyłącznie po wyniku fundamentalnym Quality + Growth.
"use strict";
(function () {
    const $ = (id) => document.getElementById(id);
    const KLUCZ = "fundamenta_lista_fundamental_v2", OBS = "momentum_obserwowane";
    const czytaj = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } };
    const zapisz = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* tryb prywatny */ } };
    let D = null, st = czytaj(KLUCZ, { sort: "fundamental", kier: -1 }), obs = czytaj(OBS, []);
    const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const oc = (x) => `<span class="ocena ${W.klasaOceny(x)}">${W.ok(x) ? W.fmtNum(x, 1) : "–"}</span>`;
    const stl = (v) => v ? `${v[0]}/${v[1]}` : "–";
    let MIEJSCA = {};
    function rysuj() {
        const [strat, min] = ($("strategia").value || "|").split("|");
        const f = { q: $("q").value, sektor: $("sektor").value, typ: $("typ").value, strategia: strat, min: +min,
            obserwowane: $("obs").checked, lista: obs, jakosc: $("jak").checked, duzy: $("duz").checked,
            dyw: $("dyw").checked, insiderzy: $("ins").checked };
        const filtered = W.filtruj(D.rows, f);
        const wynikMin = $("wynik").checked ? filtered.filter((r) => W.ok(r.fundamental) && r.fundamental >= 7) : filtered;
        const rows = W.sortuj(wynikMin, st.sort, st.kier);
        $("ile").textContent = `${rows.length} z ${D.rows.length} spółek`;
        $("lista").innerHTML = rows.map((r) => `<tr data-t="${esc(r.t)}">
            <td><span class="gw ${obs.includes(r.t) ? "" : "off"}" data-gw="${esc(r.t)}" title="Obserwuj">★</span></td>
            <td class="n mut">${MIEJSCA[r.t] || "–"}</td>
            <td class="firma"><b>${esc(r.n)}</b>${r.sp ? ` <span class="spadek" title="Fundamenty słabną 2 lata z rzędu">⬇</span>` : ""}${r.moje ? ' <span class="moje" title="Ocena z Twoimi danymi">✎</span>' : ""}${r.kp && r.kp[2] ? ' <span class="uwaga" title="Niepełne dane fundamentalne">⚠</span>' : ""}${W.jakosc77(r) ? ' <span class="jakosc" title="Spełnia 7 kryteriów jakości">✔ Jakość 7/7</span>' : ""}${W.duzy(r) ? ' <span class="jakosc duzy-z">🏛 Duży zwycięzca</span>' : ""}${r.dw ? ' <span class="dyw" title="Stabilna dywidenda">💰</span>' : ""}${r.ik ? ' <span class="dyw" title="Zakupy insiderów">👤</span>' : ""}
              <small>${esc(r.t)} · ${esc(r.s || "")} · ${esc(r.i || "")}</small></td>
            <td class="typ">${esc(r.typ || "–")}</td>
            <td class="n ${r.zw && r.zw["1r"] > 0 ? "plus" : "minus"}">${W.fmtPct(r.zw && r.zw["1r"], 0, true)}</td>
            <td class="n">${stl(r.st["7/7 (niskie ryzyko)"])}</td><td class="n">${stl(r.st["Jakość (7 kryteriów)"])}</td>
            <td class="n">${oc(r.fundamental)}</td><td class="n">${W.fmtUsd(r.mc, 0)}</td></tr>`).join("");
        document.querySelectorAll("th[data-k]").forEach((th) => {
            th.textContent = th.textContent.replace(/ [▲▼]$/, "") + (th.dataset.k === st.sort ? (st.kier > 0 ? " ▲" : " ▼") : "");
        });
    }
    function opcje(id, values) { $(id).insertAdjacentHTML("beforeend", values.map((v) => `<option>${esc(v)}</option>`).join("")); }
    function podlacz() {
        ["q", "sektor", "typ", "strategia", "obs", "jak", "duz", "dyw", "ins", "wynik"].forEach((id) => $(id).addEventListener("input", rysuj));
        document.querySelectorAll("th[data-k]").forEach((th) => th.addEventListener("click", () => {
            const k = th.dataset.k; st = { sort: k, kier: st.sort === k ? -st.kier : (k === "nazwa" ? 1 : -1) }; zapisz(KLUCZ, st); rysuj();
        }));
        $("lista").addEventListener("click", (e) => {
            const g = e.target.closest("[data-gw]");
            if (g) { const t = g.dataset.gw; obs = obs.includes(t) ? obs.filter((x) => x !== t) : [...obs, t]; zapisz(OBS, obs); rysuj(); return; }
            const tr = e.target.closest("tr[data-t]"); if (tr) location.href = "spolka.html?t=" + encodeURIComponent(tr.dataset.t);
        });
    }
    fetch("data/lista.json", { cache: "no-cache" }).then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then((d) => {
        D = d;
        const wl = czytaj("fundamenta_wlasne", {});
        d.rows.forEach((r) => {
            if (wl[r.t] && wl[r.t].o) {
                r.o = wl[r.t].o; r.moje = Object.keys(wl[r.t].w || {}).length;
                r.fundamental = r.o.fundamental ?? r.o.ogolna;
            }
        });
        const ranked = W.sortuj(d.rows, "fundamental", -1).filter((r) => W.ok(r.fundamental));
        ranked.forEach((r, i) => { MIEJSCA[r.t] = i + 1; });
        const pl = (x) => { const [y, m, dd] = x.split("-"); return `${dd}.${m}.${y}`; };
        $("asof").textContent = pl(d.generated_at) + (d.fv_data && d.fv_data < d.generated_at ? ` (wskaźniki Finviz z ${pl(d.fv_data)})` : "");
        opcje("sektor", d.sektory);
        opcje("typ", [...new Set(d.rows.map((r) => r.typ).filter(Boolean))].sort());
        podlacz(); rysuj();
    }).catch((e) => { const el = $("err"); el.hidden = false; el.textContent = `Nie udało się wczytać data/lista.json (${e.message}). Uruchom workflow „Dane spółek” w GitHub Actions.`; });
})();
