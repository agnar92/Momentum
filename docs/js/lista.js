// Lista spółek: werdykt wg Buffetta i Lyncha, filtry, sortowanie, obserwowane (localStorage), przejście do karty spółki.
"use strict";
(function () {
    const $ = (id) => document.getElementById(id);
    const KLUCZ = "fundamenta_lista_v2", OBS = "momentum_obserwowane";
    const czytaj = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } };
    const zapisz = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* tryb prywatny */ } };
    let D = null, st = czytaj(KLUCZ, { sort: "wd", kier: 1 }), obs = czytaj(OBS, []);
    const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const RANGA = { kup: 0, obserwuj: 1, pomin: 2 };
    const klucz = {
        nazwa: (r) => r.n, typ: (r) => r.typ || "", wd: (r) => RANGA[r._w.poziom] * 10 - (r._w.rest === null ? 0 : r._w.rest), bf: (r) => (r.bf ? 1 : 0) * 10 + (W.buffettReszta(r) || 0),
        peg: (r) => (W.ok(r.peg) && r.peg > 0 ? r.peg : 1e9), dcf: (r) => (W.ok(r.dcf_pot) ? r.dcf_pot : -1e9), zw: (r) => (r.zw && W.ok(r.zw["1r"]) ? r.zw["1r"] : -1e9), mc: (r) => r.mc || 0 };
    const rosnaco = new Set(["nazwa", "typ", "wd", "peg"]);

    function rysuj() {
        const q = $("q").value.trim().toLowerCase(), f = { sektor: $("sektor").value, typ: $("typ").value, werdykt: $("wd").value };
        let rows = D.rows.filter((r) => (!q || r.t.toLowerCase().includes(q) || r.n.toLowerCase().includes(q)) && (!f.sektor || r.s === f.sektor) && (!f.typ || r.typ === f.typ) && (f.werdykt === "wszystkie" || (f.werdykt === "kup" ? r._w.poziom === "kup" : r._w.poziom !== "pomin"))
            && (!$("obs").checked || obs.includes(r.t)));
        const fk = klucz[st.sort] || klucz.wd, k = st.kier;
        rows = rows.map((r, i) => [r, i]).sort((a, b) => { const x = fk(a[0]), y = fk(b[0]); return (x < y ? -1 : x > y ? 1 : 0) * k || a[1] - b[1]; }).map((x) => x[0]);
        const ile = D.rows.filter((r) => r._w.poziom === "kup").length, ob = D.rows.filter((r) => r._w.poziom === "obserwuj").length;
        $("ile").textContent = `${rows.length} spółek na liście · warte zakupu: ${ile} · do obserwacji: ${ob} · razem ${D.rows.length}`;
        $("lista").innerHTML = rows.map((r) => {
            const w = r._w, wd = W.WERDYKT[w.poziom];
            return `<tr data-t="${esc(r.t)}"><td><span class="gw ${obs.includes(r.t) ? "" : "off"}" data-gw="${esc(r.t)}" title="Obserwuj">★</span></td>
            <td class="firma"><b>${esc(r.n)}</b>${r.sp ? ' <span class="spadek" title="Fundamenty słabną 2 lata z rzędu">⬇</span>' : ""}<br><span class="mut male">${esc(r.t)} · ${esc(r.s || "")}</span></td>
            <td><span class="wd-pill wd-${w.poziom}" title="${esc(w.powody.join(" "))}">${wd[0]}</span></td>
            <td class="typ">${esc(r.typ || "–")}</td>
            <td class="n">${r.st && r.st["Buffett (8 reguł)"] ? `${r.bf ? "🏰 3/3" : "–"}${r.bf ? ` · +${W.buffettReszta(r)}/5` : ` <span class="mut male">(${r.st["Buffett (8 reguł)"][0]}/8)</span>`}` : "–"}</td>
            <td class="n">${W.ok(r.peg) && r.peg > 0 ? W.fmtNum(r.peg, 2) : "–"}</td>
            <td class="n ${r.dcf_pot > 0 ? "plus" : r.dcf_pot < 0 ? "minus" : ""}">${W.fmtPct(r.dcf_pot, 0, true)}</td>
            <td class="n ${r.zw && r.zw["1r"] > 0 ? "plus" : "minus"}">${W.fmtPct(r.zw && r.zw["1r"], 0, true)}</td>
            <td class="n">${W.fmtUsd(r.mc, 0)}</td></tr>`;
        }).join("");
        document.querySelectorAll("th[data-k]").forEach((th) => { th.textContent = th.textContent.replace(/ [▲▼]$/, "") + (th.dataset.k === st.sort ? (st.kier > 0 ? " ▲" : " ▼") : ""); });
    }
    function opcje(id, wartosci) { $(id).insertAdjacentHTML("beforeend", wartosci.map((v) => `<option>${esc(v)}</option>`).join("")); }
    function podlacz() {
        ["sektor", "typ", "wd", "obs"].forEach((id) => $(id).addEventListener("input", rysuj));
        try { const w = localStorage.getItem("fundamenta_wd"); if (w) $("wd").value = w; } catch (e) { /* brak pamięci */ }
        $("wd").addEventListener("input", () => { try { localStorage.setItem("fundamenta_wd", $("wd").value); } catch (e) { /* brak pamięci */ } });
        document.querySelectorAll("th[data-k]").forEach((th) => th.addEventListener("click", () => {
            const kk = th.dataset.k; st = { sort: kk, kier: st.sort === kk ? -st.kier : (rosnaco.has(kk) ? 1 : -1) }; zapisz(KLUCZ, st); rysuj();
        }));
        $("lista").addEventListener("click", (e) => {
            const g = e.target.closest("[data-gw]");
            if (g) { const tk = g.dataset.gw; obs = obs.includes(tk) ? obs.filter((x) => x !== tk) : [...obs, tk]; zapisz(OBS, obs); rysuj(); return; }
            const tr = e.target.closest("tr[data-t]"); if (tr) location.href = "spolka.html?t=" + encodeURIComponent(tr.dataset.t);
        });
        $("q").addEventListener("input", rysuj);
    }
    fetch("data/lista.json", { cache: "no-cache" }).then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then((d) => {
        D = d; d.rows.forEach((r) => { r._w = W.werdykt(r); });
        const pl = (x) => { const [y, m, dd] = x.split("-"); return `${dd}.${m}.${y}`; };
        $("asof").textContent = pl(d.generated_at) + (d.fv_data && d.fv_data < d.generated_at ? ` (ceny i sprawozdania; prognozy EPS z Finviz z ${pl(d.fv_data)})` : "");
        opcje("sektor", d.sektory);
        opcje("typ", W.TYPY_LYNCH);
        podlacz(); rysuj();
    }).catch((e) => { const el = $("err"); el.hidden = false; el.textContent = `Nie udało się wczytać data/lista.json (${e.message}). Uruchom workflow „Dane spółek” w GitHub Actions.`; });
})();
