/* Panel GARP + Momentum — wyjaśnia sygnały, nie zastępuje manualnej weryfikacji. */
"use strict";
(function (root) {
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const pct = (x) => ok(x) ? (x * 100).toFixed(1).replace(".", ",") + " %" : "–";
    const score = (x) => ok(x) ? x.toFixed(1).replace(".", ",") + " / 10" : "brak danych";
    const bar = (x) => ok(x) ? `<span class="pas"><i style="width:${Math.max(0, Math.min(100, x * 10))}%"></i></span>` : "";
    function render(k) {
        const el = document.getElementById("momentum");
        if (!el || !k) return;
        const m = k.momentum || {};
        const p = m.percentyle || {};
        const rows = [
            { title: "1. Momentum ceny 12–1", value: pct(m.ret_12_1), rank: p.ret_12_1, why: "Stopa zwrotu z około 12 miesięcy, z pominięciem ostatnich 4 tygodni. Ogranicza wpływ krótkiego, świeżego szumu cenowego." },
            { title: "2. Siła relatywna 12–1 vs S&P 500", value: pct(m.rs_12_1), rank: p.rs_12_1, why: "Różnica między stopą zwrotu spółki i SPY w tym samym okresie. Wynik dodatni oznacza, że spółka wyprzedziła indeks." },
            { title: "3. Siła relatywna 6M vs S&P 500", value: pct(m.rs_6m), rank: p.rs_6m, why: "Sprawdza, czy przewaga nad indeksem utrzymuje się także w krótszym, półrocznym horyzoncie." }
        ];
        const items = rows.map((r) => `<div class="kol" style="padding:12px">
            <b>${r.title}</b><div style="font-size:21px;font-weight:700;margin:7px 0">${r.value}</div>
            <div class="mut male">Percentyl wśród analizowanych spółek: ${ok(r.rank) ? Math.round(r.rank * 100) + " / 100" : "brak danych"}</div>
            ${bar(ok(r.rank) ? r.rank * 10 : 0)}
            <p class="mut male" style="margin:8px 0 0">${r.why}</p>
          </div>`).join("");
        const missing = !ok(m.score);
        const garp = k.garp_score;
        const combined = k.combined_score;
        const g = k.oceny || {};
        el.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap">
            <div><h2>GARP + Momentum</h2><div class="pod">Najpierw jakość i cena biznesu, potem potwierdzenie ze strony rynku. Każdy wynik pozostaje osobny.</div></div>
            <div class="mut male">Notowania: ${m.data_od || "–"} – ${m.data_do || "–"} · benchmark: S&P 500 (SPY)</div>
          </div>
          <div class="siatka2" style="margin-bottom:12px">
            <div class="wynik-glowny"><div><div style="font-size:12px;opacity:.75">GARP SCORE</div><div class="male">Wzrost 40% · jakość 35% · wycena 25%</div></div><b style="font-size:24px">${score(garp)}</b></div>
            <div class="wynik-glowny"><div><div style="font-size:12px;opacity:.75">MOMENTUM SCORE</div><div class="male">12–1: 40% · RS 12–1: 40% · RS 6M: 20%</div></div><b style="font-size:24px">${score(m.score)}</b></div>
          </div>
          <div class="kol3" style="margin:10px 0 14px"><div class="wiersz-oceny"><span>Wzrost · 40%</span><b>${score(g.wzrost)}</b></div><div class="wiersz-oceny"><span>Siła finansowa · 35%</span><b>${score(g.sila)}</b></div><div class="wiersz-oceny"><span>Wycena · 25%</span><b>${score(g.wycena)}</b></div></div>
          <div class="wynik-glowny"><div><div style="font-size:12px;opacity:.75">RANKING ŁĄCZONY</div><div class="male">GARP 70% + Momentum 30% · kolejność w całym uniwersum</div></div><b style="font-size:26px">${score(combined)} ${k.combined_rank ? " · #" + k.combined_rank : ""}</b></div>
          ${missing ? '<div class="ostrzezenie">Brak wystarczającej historii notowań lub benchmarku — Momentum Score i ranking łączony nie są wyliczane. Brak danych nie jest traktowany jako wynik neutralny.</div>' : ""}
          <h3 style="margin:16px 0 8px">Jak czytać momentum — krok po kroku</h3>
          <div class="kol3">${items}</div>
          <div style="margin-top:14px"><h3>Manualna weryfikacja przed decyzją</h3>
            <div class="pod">Scoring wskazuje kandydatów. Przed zakupem sprawdź samodzielnie:</div>
            <div class="kryt"><span>1. Czy wzrost kursu ma potwierdzenie w przychodach, EPS i prognozach?</span><b>Sprawdź raporty</b></div>
            <div class="kryt"><span>2. Czy kurs nie rośnie głównie po jednorazowym wydarzeniu?</span><b>Sprawdź przyczynę</b></div>
            <div class="kryt"><span>3. Czy wycena nadal daje margines bezpieczeństwa?</span><b>Sprawdź PEG / DCF</b></div>
            <div class="kryt"><span>4. Czy trend nie jest nadmiernie rozciągnięty i ryzyko spadku jest akceptowalne?</span><b>Sprawdź wykres</b></div>
            <div class="kryt"><span>5. Czy przewaga nad S&P 500 jest trwała, a nie tylko krótkotrwała?</span><b>Sprawdź historię</b></div>
          </div>
          <div class="mut male" style="margin-top:12px">Percentyle Momentum liczone są względem całego analizowanego uniwersum, nie tylko sektora. Wyniki 70/30 i wagi wskaźników są roboczymi założeniami do późniejszej walidacji historycznej, a nie gwarancją przewagi.</div>`;
    }
    root.MomentumPanel = { render };
})(window);
