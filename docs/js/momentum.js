/* Analiza fundamentalna + potwierdzenie rynku — trzy etapy: fundamenty, trend, werdykt. */
"use strict";
(function (root) {
    const ok = (x) => typeof x === "number" && Number.isFinite(x);
    const num = (x, d = 1) => ok(x) ? x.toFixed(d).replace(".", ",") : "–";
    const pct = (x, d = 1, signed = false) => ok(x)
        ? (signed && x > 0 ? "+" : "") + num(x * 100, d) + " %"
        : "–";
    const multiple = (x) => ok(x) ? num(x, 2) + "×" : "–";
    const count5 = (x) => ok(x) ? num(x, 0) + " / 5 lat" : "–";
    const score = (x) => ok(x) ? num(x, 1) + " / 10" : "brak danych";
    const percentile = (x) => ok(x) ? "percentyl " + Math.round(x * 100) + " / 100" : "brak danych — nie punktowano";
    const esc = (x) => String(x == null ? "" : x).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const bar = (x) => ok(x) ? `<span class="pas"><i style="width:${Math.max(0, Math.min(100, x * 100))}%"></i></span>` : "";

    function metricRow(label, value, p, note = "") {
        return `<div class="gm-metric">
          <div class="gm-metric-main"><span>${esc(label)}</span><b>${esc(value)}</b></div>
          <div class="gm-metric-meta"><span>${esc(percentile(p))}</span>${note ? `<span>${esc(note)}</span>` : ""}</div>
          ${bar(p)}
        </div>`;
    }
    function scoreCard(label, value, weight, description) {
        const width = ok(value) ? Math.max(0, Math.min(100, value * 10)) : 0;
        return `<div class="gm-score-card"><span class="mut male">${esc(label)} · ${weight}</span><b>${score(value)}</b><span class="gm-score-track" role="img" aria-label="${esc(label)}: ${score(value)}"><i style="width:${width}%"></i></span><span class="mut male">${esc(description)}</span></div>`;
    }
    function pillar(title, p, rows) {
        return `<div class="gm-pillar">
          <div class="gm-pillar-head"><b>${esc(title)}</b><b>${percentile(p)}</b></div>
          ${rows.join("")}
        </div>`;
    }
    function sectionTitle(title, help) {
        return `<div class="gm-section-title"><div><h3>${esc(title)}</h3><p class="mut male">${esc(help)}</p></div></div>`;
    }
    function historiaWykres(title, rows, col, kind, note) {
        const pts = (rows || []).map((r) => ({ year: String(r[0] || "").slice(0, 4), value: r[col] })).filter((p) => ok(p.value));
        if (pts.length < 3) return `<div class="gm-chart-card"><b>${esc(title)}</b><p class="mut male">Za mało danych rocznych (minimum 3 obserwacje).</p></div>`;
        const W = 560, H = 190, L = 54, R = 12, T = 12, B = 28;
        let vals = pts.map((p) => p.value), min = Math.min(0, ...vals), max = Math.max(...vals); if (min === max) { min -= 1; max += 1; }
        const pad = (max - min) * .10; min -= pad; max += pad;
        const x = (i) => L + (i / (pts.length - 1)) * (W - L - R), y = (v) => T + ((max - v) / (max - min)) * (H - T - B);
        const line = pts.map((p, i) => `${x(i)},${y(p.value)}`).join(" ");
        const grid = [0,1,2,3].map((i) => { const v = max - (max-min)*i/3, yy=y(v); return `<line x1="${L}" y1="${yy}" x2="${W-R}" y2="${yy}" class="gm-gridline"/><text x="${L-7}" y="${yy+3}" text-anchor="end" class="gm-axis">${esc(kind === "money" ? (Math.abs(v) >= 1e9 ? (v/1e9).toFixed(1)+"B" : (v/1e6).toFixed(0)+"M") : v.toFixed(1))}</text>`; }).join("");
        const labels = pts.map((p,i) => `<text x="${x(i)}" y="${H-8}" text-anchor="middle" class="gm-axis">${esc(p.year)}</text>`).join(""), value = pts[pts.length-1].value;
        return `<div class="gm-chart-card"><div class="gm-chart-head"><b>${esc(title)}</b><span>${esc(note)}</span></div><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}">${grid}<polyline points="${line}" class="gm-line"/>${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.value)}" r="3.5" class="gm-dot"><title>${esc(p.year)}: ${esc(p.value.toFixed(2))}</title></circle>`).join("")}${labels}</svg><div class="gm-chart-foot">Ostatnia wartość: <b>${esc(kind === "money" ? value.toLocaleString("pl-PL",{maximumFractionDigits:0}) : value.toFixed(2))}</b></div></div>`;
    }

    function render(k, customData = false) {
        const el = document.getElementById("krok");
        if (!el || !k) return;

        let active = 0;
        const m = k.m || {};
        const p = k.pct || {};
        const o = k.oceny || {};
        const mom = k.momentum || {};
        const mp = mom.percentyle || {};
        const qualityScore = ok(o.quality) ? o.quality : o.sila;
        const gScore = [o.wzrost, qualityScore, o.wycena].every(ok)
            ? (0.30 * o.wzrost + 0.40 * qualityScore + 0.20 * o.wycena) / 0.90
            : (ok(o.fundamental) ? o.fundamental : (k.fundamental_score ?? k.garp_score));
        const mScore = mom.score;
        const total = ok(gScore) && ok(mScore) ? 0.90 * gScore + 0.10 * mScore : null;
        const dcf = k.dcf_param || {};

        const wzrost = [
            ["Sprzedaż na akcję — CAGR 3 lata", pct(m.rev_ps_cagr3), p.rev_ps_cagr3, "35 % w Growth"],
            ["Znormalizowany EPS — CAGR 3 lata", pct(m.eps_norm_cagr3), p.eps_norm_cagr3, "35 % w Growth · źródło: " + (m.eps_norm_source || "–")],
            ["Konsekwencja wzrostu EPS", pct(m.eps_growth_consistency), p.eps_growth_consistency, (m.eps_growth_observations || 0) + " obserwacji · waga 20 %"],
            ["Przyspieszenie sprzedaży na akcję", pct(m.sales_ps_accel, 2, true), p.sales_ps_accel, "nachylenie rocznych dynamik · waga 10 %"]
        ].map((x) => metricRow(...x));
        const qf = (k.kompletnosc && k.kompletnosc.filary) || {};
        const rentownosc = pillar("Rentowność", qf.rentownosc, [metricRow("Zysk brutto / aktywa", pct(m.gross_profit_assets), p.gross_profit_assets), metricRow("FCF ROIC — średnia 5 lat", pct(m.fcf_roic_5y), p.fcf_roic_5y), metricRow("Marża brutto — średnia 5 lat", pct(m.gross_margin_5y), p.gross_margin_5y), metricRow("Trend marży brutto", pct(m.gross_margin_trend5, 2, true), p.gross_margin_trend5, "zmiana roczna z 5 lat"), metricRow("Dodatni znormalizowany EPS", ok(m.eps_positive) ? (m.eps_positive > 0 ? "Tak" : "Nie") : "–", p.eps_positive)]);
        const gotowka = pillar("Gotówka", qf.gotowka, [metricRow("Marża FCF — średnia 5 lat", pct(m.fcf_margin_5y), p.fcf_margin_5y), metricRow("Lata z dodatnim FCF", ok(m.fcf_positive_years5) ? count5(m.fcf_positive_years5) : "–", p.fcf_positive_rate5), metricRow("Konwersja zysku netto w FCF", pct(m.fcf_conversion_5y), p.fcf_conversion_5y, "mediana z 5 lat; bez lat z zyskiem bliskim zeru")]);
        const bezpieczenstwo = pillar("Bezpieczeństwo", qf.bezpieczenstwo, [metricRow("Dług / kapitał własny", multiple(m.de), p.de, "mniej = lepiej"), metricRow("Dług / aktywa", pct(m.debt_assets), p.debt_assets, "mniej = lepiej"), metricRow("Quick ratio — płynność", multiple(m.qr), p.qr), metricRow("Gotówka netto / kapitalizacja", pct(m.net_cash_mc), p.net_cash_mc), metricRow("Przepływy operacyjne / dług", multiple(m.ocf_dlug), p.ocf_dlug), metricRow("Pokrycie odsetek", multiple(m.interest_coverage), p.interest_coverage)]);
        const akcjonariusze = pillar("Efektywność i akcjonariusze", qf.akcjonariusze, [metricRow("Marża operacyjna — średnia 5 lat", pct(m.oper_margin_5y), p.oper_margin_5y), metricRow("Zmiana liczby akcji — 3 lata", pct(m.akcje_3l, 1, true), p.akcje_3l, "spadek = skup; wzrost = rozwodnienie")]);
        const diagnostics = [["P/E raportowane", multiple(m.pe), p.pe], ["PEG analityków", multiple(m.peg), p.peg], ["P/S", multiple(m.ps), p.ps], ["P/FCF", multiple(m.pfcf), p.pfcf]].map((x) => metricRow(...x));
        const wycena = [["P/E na znormalizowanym zysku", multiple(m.pe_norm_score), p.pe_norm_score, "mniej = taniej"], ["PEG-H — mediana 3-letnich CAGR EPS", multiple(m.peg_h), p.peg_h, (m.peg_h_windows || 0) + " nakładających się okien · bez prognoz"], ["FCF Yield", pct(m.fcf_yield), p.fcf_yield, "FCF / kapitalizacja"], ["Potencjał DCF — scenariusz bazowy", pct(m.dcf_pot, 1, true), p.dcf_pot, "wartość względem ceny"]].map((x) => metricRow(...x));
        const dcfCases = ["bear", "base", "bull"].map((key) => ({ key, label: { bear: "Pesymistyczny", base: "Bazowy", bull: "Optymistyczny" }[key], value: k.dcf && k.dcf[key] && k.dcf[key].wartosc }));
        const dcfScale = Math.max(m.price || 0, ...dcfCases.map((x) => ok(x.value) ? x.value : 0), 1);
        const dcfChart = `<div class="gm-chart-card"><div class="gm-chart-head"><b>Wartość DCF na akcję</b><span>Cena rynkowa: ${esc(ok(m.price) ? W.fmtCena(m.price) : "brak danych")}</span></div>${dcfCases.map((x) => `<div class="gm-bar-row"><span>${x.label}</span><b>${esc(ok(x.value) ? W.fmtCena(x.value) : "brak danych")}</b><span class="pas"><i style="width:${ok(x.value) ? Math.max(0, Math.min(100, x.value / dcfScale * 100)) : 0}%"></i></span></div>`).join("")}<div class="gm-note">Wycena DCF pokazuje trzy założenia wzrostu i marży. Brak danych nie jest zastępowany wyceną neutralną.</div></div>`;

        const garpView = `
          <div class="gm-intro">
            <div><span class="mut male">ETAP 1 / 3</span><h3>Fundamenty i wycena — czy to dobry biznes po rozsądnej cenie?</h3>
              <p class="mut">Ocena fundamentalna łączy wzrost, jakość finansową i wycenę. Każdy wskaźnik pokazuje wartość spółki oraz jej percentyl względem całego analizowanego uniwersum.</p></div>
            <div class="gm-score-big"><span>WYNIK FUNDAMENTALNY</span><b>${score(gScore)}</b><small>90 % wyniku końcowego</small></div>
          </div>
          <div class="gm-score-grid">
            ${scoreCard("Quality", qualityScore, "40 %", "rentowność, gotówka, bezpieczeństwo i efektywność")}
            ${scoreCard("Growth", o.wzrost, "30 %", "sprzedaż i znormalizowany EPS na akcję")}
            ${scoreCard("Valuation", o.wycena, "20 %", "PEG-H, P/E, FCF Yield i DCF")}
          </div>
          ${sectionTitle("Growth · 30 %", "Sprzedaż na akcję, znormalizowany EPS i powtarzalność wzrostu — bez prognoz analityków.")}
          <div class="gm-metrics">${wzrost.join("")}</div>
          ${sectionTitle("Quality · 40 %", "Cztery podfilary: rentowność 35 %, gotówka 25 %, bezpieczeństwo 20 % i efektywność / akcjonariusze 20 %.")}
          <div class="gm-pillars">${rentownosc}${gotowka}${bezpieczenstwo}${akcjonariusze}</div>
          <div class="gm-chart-card gm-quality-bars"><div class="gm-chart-head"><b>Wynik podfilarów Quality</b><span>skala 0–10 · wagi w Quality</span></div>
            ${[["Rentowność",qf.rentownosc,"35 %"],["Gotówka",qf.gotowka,"25 %"],["Bezpieczeństwo",qf.bezpieczenstwo,"20 %"],["Efektywność / akcjonariusze",qf.akcjonariusze,"20 %"]].map(([label,value,weight])=>`<div class="gm-bar-row"><span>${esc(label)} <small>${weight}</small></span><b>${ok(value)?num(value*10,1):"brak danych"}</b><span class="pas"><i style="width:${ok(value)?Math.max(0,Math.min(100,value*100)):0}%"></i></span></div>`).join("")}
          </div>
          <div class="gm-note">Do wyniku Quality potrzebne są co najmniej 3 z 4 podfilary. Brak danych nie jest punktowany neutralnie.</div>
          ${sectionTitle("Historia biznesu", "Roczne dane z raportów: sprzedaż na akcję, znormalizowany EPS i wolne przepływy pieniężne.")}
          <div class="gm-chart-grid">${historiaWykres("Sprzedaż na akcję", k.hist && k.hist.y, 11, "value", "roczna wartość na akcję")}${historiaWykres("Znormalizowany EPS", k.hist && k.hist.y, 10, "value", "po korekcie operacyjnej")}${historiaWykres("Free Cash Flow", k.hist && k.hist.y, 3, "money", "CFO − CAPEX")}</div>
          ${sectionTitle("Valuation · 20 %", "P/E i PEG-H mierzą cenę względem zysku; FCF Yield i DCF — względem gotówki i wartości.")}
          <div class="gm-metrics">${wycena.join("")}</div>
          ${dcfChart}
          <div class="gm-note">PEG-H wykorzystuje medianę nakładających się trzyletnich CAGR rozwodnionego EPS. Okna z ujemnym lub bliskim zeru EPS są pomijane, a PEG nie jest punktowany dla spółek cyklicznych. Prognozowany PEG, P/S i P/FCF pozostają wskaźnikami diagnostycznymi. P/FCF nie jest dodatkowo punktowany, ponieważ jest odwrotnością FCF Yield.</div>
          <details class="gm-details"><summary>Dodatkowe wskaźniki wyceny (nie wchodzą bezpośrednio do wyniku)</summary><div class="gm-metrics">${diagnostics.join("")}</div></details>
        `;

        const momentumRows = [
            ["Zwrot ceny 12–1", pct(mom.ret_12_1, 1, true), mp.ret_12_1, "stopa zwrotu spółki; pomija ostatnie 4 tygodnie"],
            ["Siła relatywna 12–1 vs S&P 500", pct(mom.rs_12_1, 1, true), mp.rs_12_1, "różnica zwrotu spółki i SPY; pomija ostatnie 4 tygodnie"],
            ["Siła relatywna 6M vs S&P 500", pct(mom.rs_6m, 1, true), mp.rs_6m, "różnica zwrotu z ostatnich 6 miesięcy"]
        ].map((x) => metricRow(...x));
        const momView = `
          <div class="gm-intro">
            <div><span class="mut male">ETAP 2 / 3</span><h3>Momentum — czy rynek potwierdza jakość i wycenę?</h3>
              <p class="mut">Momentum jest oceniane na tle całego analizowanego uniwersum. Wynik nie może zastąpić słabych fundamentów.</p></div>
            <div class="gm-score-big"><span>MOMENTUM SCORE</span><b>${score(mScore)}</b><small>10 % wyniku końcowego</small></div>
          </div>
          <div class="gm-score-grid">
            ${scoreCard("Zwrot 12–1", mp.ret_12_1, "40 %", "52 tygodnie do czterech tygodni temu")}
            ${scoreCard("RS 12–1 vs SPY", mp.rs_12_1, "40 %", "przewaga nad indeksem, pomija ostatni miesiąc")}
            ${scoreCard("RS 6M vs SPY", mp.rs_6m, "20 %", "przewaga nad indeksem przez ostatnie 6 miesięcy")}
          </div>
          ${sectionTitle("Co dokładnie mierzymy?", "Dodatnia siła relatywna oznacza, że akcje zachowały się lepiej niż S&P 500 w tym samym okresie.")}
          <div class="gm-metrics">${momentumRows.join("")}</div>
          <div class="gm-periods">
            <span>Okres zwrotu 12–1: <b>${mom.data_od || "–"} – ${mom.data_do || "–"}</b></span>
            <span>Okres RS 6M: <b>${mom.data_6m_od || "–"} – ${mom.data_6m_do || "–"}</b></span>
            <span>Benchmark: <b>S&P 500 (SPY)</b></span>
          </div>
          ${!ok(mScore) ? '<div class="gm-alert">Brak wystarczającej historii notowań lub benchmarku. Momentum nie jest punktowane neutralnie, a wynik łączny nie powstaje.</div>' : ""}
          <div class="gm-note">Wynik Momentum jest rankingiem względnym. Percentyl 90 oznacza wynik lepszy niż około 90 % spółek z analizowanego zbioru, a nie oczekiwany zwrot 90 %.</div>
        `;

        const parts = [
            ["Quality", qualityScore], ["Growth", o.wzrost], ["Valuation", o.wycena], ["Momentum", mScore]
        ].filter((x) => ok(x[1]));
        const best = parts.slice().sort((a, b) => b[1] - a[1])[0];
        const worst = parts.slice().sort((a, b) => a[1] - b[1])[0];
        const cyc = ok(m.cykliczna) && m.cykliczna >= 60 && ok(m.cykl_spadki) && m.cykl_spadki >= 2;
        const warnings = [];
        if (k.kompletnosc && k.kompletnosc.niepelne) warnings.push(`Niepełne dane fundamentalne: ${k.kompletnosc.liczone} z ${k.kompletnosc.wszystkie} wskaźników. Wynik może być mniej wiarygodny.`);
        if (Array.isArray(m.spadek_2l) && m.spadek_2l.length) warnings.push("Przychody lub zysk spadają dwa lata z rzędu: " + m.spadek_2l.join(", ") + ".");
        if (cyc) warnings.push("Spółka ma cechy cykliczne. PEG nie jest używany w ocenie wyceny; analizuj zysk w całym cyklu, nie tylko ostatni rok.");
        (k.ostrzezenia || []).slice(0, 5).forEach((x) => warnings.push(x));
        let headline = "Brak pełnego wyniku";
        let explanation = "Brakuje wymaganych danych fundamentalnych lub Momentum. Nie traktujemy braków jako neutralnej oceny.";
        if (ok(gScore) && ok(mScore) && ok(total)) {
            if (gScore < 5) {
                headline = "Słaba baza fundamentalna";
                explanation = "Nawet mocny trend cenowy nie powinien maskować słabego wzrostu, jakości lub wyceny. To nie jest kandydat do wysokiego priorytetu w podejściu fundamentalnym.";
            } else if (gScore >= 7 && mScore < 5) {
                headline = "Dobre fundamenty, brak potwierdzenia rynku";
                explanation = "Biznes wypada dobrze fundamentalnie, ale kurs nie pokazuje obecnie równie mocnej przewagi. Warto sprawdzić, czy rynek dyskontuje ryzyko, którego nie widać w danych fundamentalnych.";
            } else if (mScore >= 7 && gScore < 6) {
                headline = "Mocny trend, słabsze fundamenty";
                explanation = "Kurs zachowuje się dobrze, ale jakość, wzrost lub wycena nie potwierdzają w pełni tezy. Momentum nie powinno samo wystarczyć do pozytywnej oceny.";
            } else if (gScore >= 7 && mScore >= 7) {
                headline = "Mocny kandydat do dalszej analizy";
                explanation = "Fundamenty i zachowanie kursu są mocne jednocześnie. Następny krok to sprawdzenie trwałości wzrostu, jakości zysku, przewagi konkurencyjnej i założeń wyceny.";
            } else if (total >= 6) {
                headline = "Kandydat do dokładniejszej weryfikacji";
                explanation = "Wynik łączony jest umiarkowanie dobry, ale przynajmniej jedna część analizy nie daje mocnego potwierdzenia. Sprawdź najsłabszy element przed podjęciem decyzji.";
            } else {
                headline = "Niski priorytet";
                explanation = "W obecnym rankingu spółka nie łączy wystarczająco mocnych fundamentów i trendu. Warto wrócić do niej dopiero po zmianie wyników lub nowych danych.";
            }
        }
        const verdictView = `
          <div class="gm-intro">
            <div><span class="mut male">ETAP 3 / 3</span><h3>Werdykt — czy fundamenty uzasadniają dalszą analizę?</h3><p class="mut">Werdykt porządkuje sygnały i ryzyka. Nie jest automatycznym poleceniem kupna ani sprzedaży.</p></div>
            <div class="gm-score-big"><span>WYNIK KOŃCOWY · FUNDAMENTY 90 % + MOMENTUM 10 %</span><b>${score(total)}</b><small>${customData ? "Wynik przeliczony z Twoimi danymi; miejsce w rankingu listy nie jest aktualizowane" : k.combined_rank ? "Miejsce #" + k.combined_rank + " w całym uniwersum" : "Brak miejsca w rankingu"}</small></div>
          </div>
          <div class="gm-verdict"><b>${esc(headline)}</b><p>${esc(explanation)}</p></div>
          <div class="gm-score-grid">
            ${scoreCard("Fundamenty", gScore, "90 %", "Quality 40 % · Growth 30 % · Valuation 20 %")}
            ${scoreCard("Momentum", mScore, "10 %", "pomocnicze potwierdzenie rynku")}
          </div>
          <div class="gm-two">
            <div><span class="mut male">Najmocniejszy element</span><b>${best ? esc(best[0]) + " · " + score(best[1]) : "brak danych"}</b></div>
            <div><span class="mut male">Najsłabszy element</span><b>${worst ? esc(worst[0]) + " · " + score(worst[1]) : "brak danych"}</b></div>
          </div>
          ${warnings.length ? `<div class="gm-alert"><b>Co wymaga sprawdzenia</b><ul>${warnings.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : '<div class="gm-note">Nie wykryto dodatkowych ostrzeżeń w zapisanych danych. To nie oznacza braku ryzyka.</div>'}
          <div class="gm-note"><b>Ograniczenie modelu:</b> wynik jest względnym rankingiem, zależy od jakości danych i obecnej konstrukcji rankingu fundamentalnego. Wagi Quality 40 / Growth 30 / Valuation 20 oraz 90 / 10 fundamenty–Momentum są założeniami roboczymi. Przed traktowaniem rankingu jako przewagi inwestycyjnej trzeba przetestować je historycznie.</div>
        `;

        const views = [garpView, momView, verdictView];
        const labels = ["Fundamenty", "Rynek", "Werdykt"];
        function draw() {
            el.innerHTML = `
              <div class="gm-top">
                <div><h2>Analiza fundamentalna · krok po kroku</h2><p class="pod">Najpierw biznes i wycena. Momentum jest tylko potwierdzeniem zachowania rynku.</p></div>
                <div class="gm-total"><span>WYNIK FUNDAMENTALNY + RYNEK</span><b>${score(total)}</b></div>
              </div>
              <div class="kr-kroki gm-nav">${labels.map((n, i) => `<button data-gm-step="${i}" class="${i === active ? "akt" : ""}"><span>${i + 1}</span>${n}</button>`).join("")}</div>
              <div class="gm-content">${views[active]}</div>
              <div class="kr-nawig">
                ${active > 0 ? `<button data-gm-prev>← ${labels[active - 1]}</button>` : "<span></span>"}
                ${active < 2 ? `<button data-gm-next class="dalej">${labels[active + 1]} →</button>` : ""}
              </div>`;
            el.querySelectorAll("[data-gm-step]").forEach((b) => b.addEventListener("click", () => { active = Number(b.dataset.gmStep); draw(); }));
            const prev = el.querySelector("[data-gm-prev]");
            const next = el.querySelector("[data-gm-next]");
            if (prev) prev.addEventListener("click", () => { active -= 1; draw(); });
            if (next) next.addEventListener("click", () => { active += 1; draw(); });
        }
        draw();
    }

    root.MomentumPanel = { render };
})(window);

