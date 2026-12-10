// Historia (użytkownik, grudzień 2026): jakie spółki spełniały metodę na koniec każdego z ostatnich 5 lat. Dane: data/historia_kl.json
// (momentum/historia.py), listy do wyboru: spełnia metodę / krótka lista / komplet punktów (pk = PUNKTY_MAX) + dwa skany tylko USA (marza, konie). Informacyjnie.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, kwota, num, WERDYKT, WYCENA } = M;
    const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
    const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* prywatny tryb */ } };
    const KEY = "fundamenta_historia_v1";                      // {rynek, lista, rok?} — ustawienie urządzenia
    const st = Object.assign({ rynek: load("fundamenta_rynek", "USA") === "GPW" ? "GPW" : "USA", lista: "spelnia", smith: false }, load(KEY, {}));
    let rok = null;
    const OPISY = {
        spelnia: "Spółki ze statusem „spełnia metodę” (skaner 4/4, regularny wzrost przychodów i EBIT, kurs w długim trendzie).",
        krotka: "Krótka lista: spełnia metodę + dźwignia operacyjna + dług i płynność nie „nie” + dowozi wyniki + bez przewartościowania.",
        komplet: `Komplet punktów: wszystkie ${M.PUNKTY_MAX} z ${M.PUNKTY_MAX} warunków metody (skaner, historia, przychody rok po roku, sprawozdania, brak sygnałów sprzedaży; ✓ = 1, ◐ = ½).`,
        marza: "Skan USA z badania 127 (nie z książki): kapitalizacja ≥ progu + marża netto w normie + wycena „atrakcyjnie” lub tańsza. Najlepsza kombinacja z historii 2021–2025 (próba mała, te same dane).",
        konie: "Skan USA z badania 129 (nie z książki): kapitalizacja ≥ progu + C/Z ≤ 17,4 + marża netto w normie + stabilny EBIT (odchylenie rocznych wzrostów ≤ 24 pp w 5 latach) + wzrost przychodów ≤ 4,7 % rocznie. Tanie, dojrzałe spółki o przewidywalnym zysku; w latach 2021–2023 76–83 % takich spółek (22–29 rocznie) kończyło jako „konie” (stały zysk, CAGR ≥ 8 %, obsunięcie ≤ 35 %) wobec 26–28 % bazy; start 2021 słabszy (26 % vs 13 %).",
    };
    const NAZWY = { spelnia: "spełnia metodę", krotka: "na krótkiej liście", komplet: `ma komplet ${M.PUNKTY_MAX}/${M.PUNKTY_MAX}`, marza: "ma marżę netto + tanią wycenę", konie: "ma stabilny zysk w rozsądnej cenie" };
    const wTejLiscie = (x, l) => l === "marza" ? x.mt === 1 : l === "konie" ? x.ks === 1 : l === "krotka" ? x.kl === 1 : l === "komplet" ? (x.pk || 0) >= M.PUNKTY_MAX : x.wd === "spelnia";
    const dane = fetch("data/historia_kl.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null);
    const dzis = () => fetch(st.rynek === "GPW" ? "data/gpw.json" : "data/lista.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : { rows: [] }).catch(() => ({ rows: [] }))
        .then((d) => d.rows || []);

    function rysuj() {
        if (st.rynek === "GPW" && (st.lista === "marza" || st.lista === "konie")) st.lista = "spelnia";
        document.querySelectorAll("[data-lista=marza], [data-lista=konie]").forEach((b) => { b.style.display = st.rynek === "USA" ? "" : "none"; });
        save(KEY, { rynek: st.rynek, lista: st.lista, smith: st.smith });
        document.querySelectorAll("[data-rynek]").forEach((b) => { b.className = b.dataset.rynek === st.rynek ? "glowny" : ""; b.setAttribute("aria-pressed", b.dataset.rynek === st.rynek); });
        document.querySelectorAll("[data-lista]").forEach((b) => { b.className = b.dataset.lista === st.lista ? "glowny" : ""; b.setAttribute("aria-pressed", b.dataset.lista === st.lista); });
        $("hist-opis").textContent = OPISY[st.lista];
        const usa = st.rynek === "USA";
        $("hist-smith").hidden = !usa;
        Promise.all([dane, dzis()]).then(([d, wiersze]) => {
            const R = d && d.rynki && d.rynki[st.rynek], daty = (d && d.daty) || [];
            if (!R || !daty.length) { $("hist-info").textContent = "Brak danych historii (uruchom „Dane spółek”)."; $("hist-lista").innerHTML = ""; $("hist-lata").innerHTML = ""; return; }
            if (!rok || !daty.includes(rok)) rok = daty[0];
            const smithTeraz = usa && st.smith;
            const wybierz = (data) => ((R[data] || { lista: [] }).lista).filter((x) => wTejLiscie(x, st.lista) && (!smithTeraz || x.sm === 1));
            $("hist-lata").innerHTML = daty.map((x) => `<button type="button" class="${x === rok ? "glowny" : ""}" data-rok="${x}" aria-pressed="${x === rok}">${x.slice(0, 4)} <small>(${wybierz(x).length})</small></button>`).join("");
            const smK = ((R[rok] || { lista: [] }).lista).filter((x) => wTejLiscie(x, st.lista) && x.sm === 1).length;
            $("hist-smith-t").textContent = `🚀 tylko Smith (${smK})`;
            $("hist-smith-c").checked = smithTeraz;
            const lista = wybierz(rok), i = daty.indexOf(rok), poprz = i + 1 < daty.length ? wybierz(daty[i + 1]) : null;
            const mam = new Map(wiersze.map((r) => [r.t, r])), wal = usa ? "USD" : "PLN";
            const teraz = (r) => !!r && (st.lista === "marza" ? M.skanyUSA(r)[0] === 1 : st.lista === "konie" ? M.skanyUSA(r)[1] === 1 : st.lista === "krotka" ? r.kl === 1 : st.lista === "komplet" ? M.punkty(r, r.sk) >= M.PUNKTY_MAX : r.wd === "spelnia");
            const pop = poprz ? new Set(poprz.map((x) => x.t)) : null, tera = new Set(lista.map((x) => x.t));
            const nowe = pop ? lista.filter((x) => !pop.has(x.t)).length : null, wypadly = pop ? poprz.filter((x) => !tera.has(x.t)).length : null;
            const zw = lista.map((x) => x.zw).filter((v) => v != null).sort((a, b) => a - b), med = zw.length ? zw[Math.floor(zw.length / 2)] : null;
            const jeszcze = lista.filter((x) => teraz(mam.get(x.t))).length, nazwa = NAZWY[st.lista];
            $("hist-info").innerHTML = `Stan na <b>${esc(rok)}</b>: <b>${lista.length}</b> spółek ${nazwa} (z ${(R[rok] || {}).ocenione || 0} ocenionych).`
                + (pop ? ` Względem poprzedniego roku: ${nowe} nowych, ${wypadly} wypadło.` : "")
                + (med != null ? ` Mediana zwrotu od tej daty do dziś: <b>${pct(med, 0)}</b> (zawyżona — tylko spółki obecne dziś).` : "")
                + ` Dziś nadal ${nazwa}: ${jeszcze} z ${lista.length}.`;
            $("hist-lista").innerHTML = lista.length ? lista.map((x) => {
                const r = mam.get(x.t), d2 = !r ? "–" : teraz(r) ? '<span class="pill dobry">nadal</span>' : esc((WERDYKT[r.wd] || {}).t || "");
                return `<tr><td class="c-firma" data-l="Spółka"><a href="spolka.html?t=${encodeURIComponent(x.t)}&r=${st.rynek.toLowerCase()}"><b>${esc(x.t)}</b></a>${x.sm === 1 ? ' <span class="pill dobry" title="Wtedy spełniał 3 cechy Smitha: ROCE ≥ 25 % ×5, przychody rosły 5 z 5 lat, OCF ≥ EBIT po podatku">🚀 Smith</span>' : ""} <span class="mut male">${esc(x.n || "")}</span></td><td data-l="Sektor">${esc(x.s || "")}</td>
                  <td class="n" data-l="Kapitalizacja wtedy">${kwota(x.mc, wal)}</td><td class="n" data-l="Przychody CAGR 5 l">${pct(x.rev, 1)}</td><td class="n" data-l="EBIT CAGR 5 l">${pct(x.ebit, 1)}</td>
                  <td data-l="Wycena wtedy">${x.et && WYCENA[x.et] ? esc(WYCENA[x.et].t) : "–"}${x.cz ? ` <span class="mut male">C/Z ${num(x.cz, 1)}</span>` : ""}</td>
                  <td class="n" data-l="Warunki wtedy">${x.pk != null ? `<b>${num(x.pk, x.pk % 1 ? 1 : 0)}</b><small class="mut"> / ${M.PUNKTY_MAX}</small>` : "–"}</td>
                  <td class="n ${x.zw != null && x.zw < 0 ? "minus" : ""}" data-l="Zwrot od tej daty">${pct(x.zw, 0)}</td><td data-l="Dziś">${d2}</td></tr>`;
            }).join("") : '<tr><td colspan="9" class="mut">Brak spółek na tej liście w tej dacie.</td></tr>';
        });
    }
    document.addEventListener("click", (e) => {
        const r = e.target.closest("[data-rynek]"), l = e.target.closest("[data-lista]"), y = e.target.closest("[data-rok]");
        if (r) { st.rynek = r.dataset.rynek; rok = null; rysuj(); } else if (l) { st.lista = l.dataset.lista; rysuj(); } else if (y) { rok = y.dataset.rok; rysuj(); }
    });
    $("hist-smith-c").addEventListener("change", (e) => { st.smith = e.target.checked; rysuj(); });
    rysuj();
})();
