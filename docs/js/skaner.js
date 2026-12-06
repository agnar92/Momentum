// Skaner (krok 1): cztery warunki jak w książce, lejek, tabela spółek. Progi można zmienić (zapis w przeglądarce).
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, kwota, num, pill, WERDYKT, WYCENA, PROGI } = M;
    const KEY_PROGI = "fundamenta_progi_v3", KEY_OBS = "fundamenta_obserwowane_v3", KEY_SORT = "fundamenta_sort_v3";
    const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
    const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* prywatny tryb */ } };
    const params = new URLSearchParams(location.search);
    let rynek = (params.get("r") || load("fundamenta_rynek", "GPW")).toUpperCase() === "USA" ? "USA" : "GPW";
    let rows = [], obs = load(KEY_OBS, []), sort = load(KEY_SORT, { k: "wd", d: 1 });

    const progi = () => Object.assign({}, PROGI[rynek], (load(KEY_PROGI, {})[rynek]) || {});
    const WARUNKI = [
        { k: "przychody", n: "Przychody na akcję 5Y CAGR", proc: true },
        { k: "ebit", n: "EBIT na akcję 5Y CAGR", proc: true },
        { k: "kapitalizacja", n: "Kapitalizacja", mln: true },
        { k: "lata_wyplat", n: "Lata z dywidendą", lata: true },
    ];
    const wartosc = (r, k) => ({ przychody: r.rev, ebit: r.ebit, kapitalizacja: r.mc, lata_wyplat: r.wyp })[k];

    // status skanera wg progów użytkownika; werdykt tą samą regułą co momentum/metoda.py
    function przelicz(r) {
        const p = progi();
        r.skU = WARUNKI.map((w) => { const v = wartosc(r, w.k); return v == null ? "brak" : v >= p[w.k] ? "ok" : "nie"; });
        const skOk = r.skU.filter((s) => s === "ok").length, reg = [r.h[0], r.h[1]];
        r.wdU = skOk === 4 && reg[0] === "ok" && reg[1] === "ok" && r.h[3] !== "nie" ? "spelnia"
            : skOk >= 3 && !reg.includes("nie") && !reg.includes("brak") ? "obserwuj" : "odrzuc";
    }

    function warunkiHTML() {
        const p = progi(), wal = PROGI[rynek].waluta;
        $("warunki").innerHTML = WARUNKI.map((w) => {
            const v = p[w.k], pokaz = w.proc ? +(v * 100).toFixed(2) : w.mln ? +(v / 1e6).toFixed(0) : v;
            const jedn = w.proc ? "%" : w.mln ? "mln " + (wal === "USD" ? "USD" : "zł") : "lat";
            const nazwa = w.k === "lata_wyplat" && rynek === "USA" ? "Lata z dywidendą lub skupem" : w.n;
            return `<div class="warunek"><small>${esc(nazwa)}</small><div class="wej">≥ <input type="number" step="${w.proc ? 0.5 : 1}" min="0" data-w="${w.k}" value="${pokaz}" aria-label="${esc(nazwa)}"> ${jedn}</div></div>`;
        }).join("");
        const zm = JSON.stringify(load(KEY_PROGI, {})[rynek] || {}) !== "{}";
        $("progi-opis").innerHTML = (rynek === "GPW"
            ? "Progi GPW dokładnie jak w książce (skaner MyFund, s. 226–228)."
            : "Progi USA dopasowane do większego i szybciej rosnącego rynku: wzrost ≥ 10% zamiast 7%, kapitalizacja ≥ 8 mld USD (tyle obejmują dane: wszystkie spółki z giełd USA powyżej tego progu, notowane co najmniej 5 lat, bez finansów, surowców, energii, użyteczności publicznej i nieruchomości), a zamiast samej dywidendy — dywidenda lub skup akcji (w USA główna forma wypłaty).")
            + (zm ? ' <button id="reset" class="male" style="padding:3px 10px">Przywróć domyślne progi</button>' : "");
        if ($("reset")) $("reset").onclick = () => { const all = load(KEY_PROGI, {}); delete all[rynek]; save(KEY_PROGI, all); start(); };
        $("warunki").querySelectorAll("input").forEach((inp) => inp.addEventListener("change", () => {
            const w = WARUNKI.find((x) => x.k === inp.dataset.w), all = load(KEY_PROGI, {}), x = +inp.value;
            all[rynek] = Object.assign({}, all[rynek], { [w.k]: w.proc ? x / 100 : w.mln ? x * 1e6 : x });
            save(KEY_PROGI, all); rows.forEach(przelicz); warunkiHTML(); render();
        }));
    }

    function lejek() {
        const etapy = [
            ["Wszystkie spółki", () => true],
            ["Przychody", (r) => r.skU[0] === "ok"],
            ["+ EBIT", (r) => r.skU[1] === "ok"],
            ["+ kapitalizacja", (r) => r.skU[2] === "ok"],
            ["+ " + (rynek === "USA" ? "wypłaty" : "dywidenda"), (r) => r.skU[3] === "ok"],
            ["+ regularny wzrost", (r) => r.h[0] === "ok" && r.h[1] === "ok"],
            ["Spełnia metodę", (r) => r.wdU === "spelnia"],
        ];
        let pula = rows;
        $("lejek").innerHTML = etapy.map(([n, f], i) => {
            pula = i === etapy.length - 1 ? rows.filter(f) : pula.filter(f);
            return `<div class="etap"><b>${pula.length}</b><span>${esc(n)}</span><div class="pasek"><i style="width:${rows.length ? pula.length / rows.length * 100 : 0}%"></i></div></div>`;
        }).join("");
    }

    const ORD = { spelnia: 0, obserwuj: 1, odrzuc: 2 }, ORD_ET = { bardzo_tanio: 0, atrakcyjnie: 1, odpowiednio: 2, raczej_drogo: 3, drogo: 4 };
    function klucz(r, k) {
        if (k === "wd") return [ORD[r.wdU], -(r.rev ?? -9)];
        if (k === "et") return [ORD_ET[r.et] ?? 9];
        if (k === "h") return [-r.h.filter((s) => s === "ok").length];
        if (k === "n") return [r.n || r.t];
        const v = r[k];
        return [v == null ? Infinity : -v];
    }

    function render() {
        const q = $("q").value.trim().toLowerCase(), wd = $("wd").value, sek = $("sektor").value, ind = $("ind").value, tylkoObs = $("obs").checked;
        let v = rows.filter((r) => (!q || (r.n + " " + r.t).toLowerCase().includes(q))
            && (!wd || (wd === "dobre" ? r.wdU !== "odrzuc" : r.wdU === wd))
            && (!sek || r.s === sek) && (!ind || r.ind === ind) && (!tylkoObs || obs.includes(rynek + ":" + r.t)));
        v.sort((a, b) => {
            const ka = klucz(a, sort.k), kb = klucz(b, sort.k);
            for (let i = 0; i < ka.length; i++) { if (ka[i] < kb[i]) return -sort.d; if (ka[i] > kb[i]) return sort.d; }
            return (b.mc || 0) - (a.mc || 0);
        });
        $("ile").textContent = v.length + " z " + rows.length + " spółek";
        const wal = PROGI[rynek].waluta;
        const kom = (s, wartoscTxt) => `<span class="${s === "ok" ? "plus" : s === "nie" ? "minus" : "mut"}">${wartoscTxt}</span>`;
        $("lista").innerHTML = v.map((r) => {
            const w = WERDYKT[r.wdU], et = r.et ? WYCENA[r.et] : null, id = rynek + ":" + r.t;
            return `<tr data-t="${esc(r.t)}">
              <td class="c-gw"><button class="gw ${obs.includes(id) ? "" : "off"}" data-obs="${esc(id)}" aria-label="Obserwuj ${esc(r.t)}">★</button></td>
              <td class="firma c-firma"><b>${esc(r.n)}</b><small>${esc(r.t)} · ${esc(r.s || "")}${r.ind ? " · " + esc(r.ind) : ""}</small></td>
              <td class="c-wd">${pill(WERDYKT, r.wdU, w.t)}</td>
              <td class="n" data-l="Przychody 5Y">${WY.mini(r.wr, "var(--s1)")}<br>${kom(r.skU[0], pct(r.rev))}</td>
              <td class="n" data-l="EBIT 5Y">${WY.mini(r.we, "var(--s2)")}<br>${kom(r.skU[1], pct(r.ebit))}</td>
              <td class="n" data-l="${rynek === "USA" ? "Lata wypłat" : "Lata dywidendy"}">${kom(r.skU[3], r.wyp == null ? "–" : r.wyp)}</td>
              <td class="n" data-l="Kapitalizacja">${kom(r.skU[2], kwota(r.mc, wal))}</td>
              <td data-l="Historia"><span class="kropki" title="przychody · EBIT · dźwignia · kurs">${r.h.map((s) => `<i class="${s}"></i>`).join("")}</span></td>
              <td class="n" data-l="C/Z">${r.cz ? num(r.cz, 1) : "–"}</td>
              <td data-l="Wycena">${et ? pill(WYCENA, r.et, et.k2 || et.t) : '<span class="mut">–</span>'}</td>
              <td class="n" data-l="Sprzedaż">${r.sp ? `<span class="ostrz" title="Sygnały sprzedaży">⚠ ${r.sp}</span>` : '<span class="mut">–</span>'}</td>
            </tr>`;
        }).join("") || '<tr><td colspan="11" class="mut">Brak spółek dla wybranych filtrów.</td></tr>';
        document.querySelectorAll("th[data-sort]").forEach((th) => { th.textContent = th.textContent.replace(/ [▲▼]$/, "") + (th.dataset.sort === sort.k ? (sort.d === 1 ? " ▼" : " ▲") : ""); });
        lejek();
    }

    function start() {
        save("fundamenta_rynek", rynek);
        document.querySelectorAll(".przelacznik button").forEach((b) => b.classList.toggle("akt", b.dataset.r === rynek));
        $("ind").hidden = rynek !== "GPW";
        $("th-wyp").textContent = rynek === "USA" ? "Lata wypłat" : "Lata z dywidendą";
        $("q").placeholder = rynek === "USA" ? "Szukaj spółki, np. MSFT…" : "Szukaj spółki, np. Synektik…";
        $("err").hidden = true;
        warunkiHTML();
        fetch(rynek === "GPW" ? "data/gpw.json" : "data/lista.json", { cache: "no-cache" }).then((r) => { if (!r.ok) throw Error("HTTP " + r.status); return r.json(); }).then((d) => {
            rows = (d.rows || []).filter((r) => r.wd); rows.forEach(przelicz);
            $("asof").textContent = d.generated_at || "–";
            $("sektor").innerHTML = '<option value="">Wszystkie sektory</option>' + [...new Set(rows.map((r) => r.s).filter(Boolean))].sort().map((x) => `<option>${esc(x)}</option>`).join("");
            render();
        }).catch((e) => { rows = []; render(); $("err").hidden = false; $("err").textContent = "Nie udało się wczytać danych: " + e.message + ". Uruchom workflow „Dane spółek”."; });
    }

    document.querySelectorAll(".przelacznik button").forEach((b) => b.addEventListener("click", () => {
        rynek = b.dataset.r; history.replaceState(null, "", "?r=" + rynek.toLowerCase()); start();
    }));
    document.querySelectorAll("th[data-sort]").forEach((th) => th.addEventListener("click", () => {
        sort = sort.k === th.dataset.sort ? { k: sort.k, d: -sort.d } : { k: th.dataset.sort, d: 1 }; save(KEY_SORT, sort); render();
    }));
    $("lista").addEventListener("click", (e) => {
        const b = e.target.closest("[data-obs]");
        if (b) { const id = b.dataset.obs; obs = obs.includes(id) ? obs.filter((x) => x !== id) : [...obs, id]; save(KEY_OBS, obs); render(); return; }
        const tr = e.target.closest("tr[data-t]");
        if (tr) location.href = "spolka.html?t=" + encodeURIComponent(tr.dataset.t) + "&r=" + rynek.toLowerCase();
    });
    ["q", "wd", "sektor", "ind", "obs"].forEach((id) => $(id).addEventListener("input", render));
    start();
})();
