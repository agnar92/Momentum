/* Analiza GARP + Momentum — trzy etapy: fundamenty, trend, werdykt. */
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
        return `<div class="gm-score-card"><span class="mut male">${esc(label)} · ${weight}</span><b>${score(value)}</b><span class="mut male">${esc(description)}</span></div>`;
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

    function render(k, customData = false) {
        const el = document.getElementById("krok");
        if (!el || !k) return;

        let active = 0;
        const m = k.m || {};
        const p = k.pct || {};
        const o = k.oceny || {};
        const mom = k.momentum || {};
        const mp = mom.percentyle || {};
        const gScore = [o.wzrost, o.sila, o.wycena].every(ok)
            ? 0.40 * o.wzrost + 0.35 * o.sila + 0.25 * o.wycena
            : k.garp_score;
        const mScore = mom.score;
        const total = ok(gScore) && ok(mScore) ? 0.70 * gScore + 0.30 * mScore : null;
        const dcf = k.dcf_param || {};

        const wzrost = [
            ["Przychody — ostatnie 12 mies. r/r", pct(m.rev_1y), p.rev_1y, "tempo bieżące"],
            ["Przychody — CAGR 3 lata", pct(m.rev_cagr3), p.rev_cagr3, "średnie tempo roczne"],
            ["Przychody — CAGR 5 lat", pct(m.rev_cagr5), p.rev_cagr5, "średnie tempo roczne"],
            ["Zysk netto — ostatnie 12 mies. r/r", pct(m.ni_1y), p.ni_1y, "zmiana r/r"],
            ["Zysk netto — zmiana przez 5 lat", pct(m.ni_5y), p.ni_5y, "zmiana łączna, nie roczna"],
            ["Prognoza wzrostu EPS — 5 lat", pct(m.eps_next5), p.eps_next5, "prognoza analityków"],
            ["Lata ze wzrostem przychodów > 10 %", count5(m.rev_lata_10), p.rev_lata_10, "liczba lat z ostatnich pięciu"],
            ["Lata ze wzrostem zysku netto", count5(m.zysk_lata), p.zysk_lata, "liczba lat z ostatnich pięciu"],
            ["Przyspieszenie wzrostu przychodów", ok(m.przysp) ? num(m.przysp * 100, 1) + " pp/rok" : "–", p.przysp, "nachylenie pięciu rocznych dynamik"]
        ].map((x) => metricRow(...x));

        const marze = pillar("Marże", p.marze, [
            metricRow("Marża brutto", pct(m.gm), p.gm),
            metricRow("Marża operacyjna", pct(m.om), p.om),
            metricRow("Marża netto", pct(m.nm), p.nm)
        ]);
        const zwrot = pillar("Zwrot na kapitale", p.zwrot, [
            metricRow("ROE", pct(m.roe), p.roe),
            metricRow("ROA", pct(m.roa), p.roa),
            metricRow("ROCE", pct(m.roce), p.roce),
            metricRow("ROIC", pct(m.roic), p.roic)
        ]);
        const bilans = pillar("Bilans", p.bilans, [
            metricRow("Dług / kapitał", multiple(m.de), p.de, "mniej = lepiej; ujemne D/E pomijane"),
            metricRow("Quick ratio", num(m.qr, 2), p.qr, "więcej = zwykle lepiej"),
            metricRow("Gotówka netto / kapitalizacja", pct(m.net_cash_mc), p.net_cash_mc)
        ]);
        const cash = pillar("Przepływy i liczba akcji", p.przeplywy, [
            metricRow("Marża FCF", pct(m.fcf_margin), p.fcf_margin),
            metricRow("Zmiana liczby akcji przez 3 lata", pct(m.akcje_3l), p.akcje_3l, "spadek liczby akcji podnosi ocenę")
        ]);
        const diagnostics = [
            ["Capex / przychody", pct(m.capex_przych), p.capex_przych],
            ["Wzrost kapitału własnego — CAGR 3 lata", pct(m.kapital_3l), p.kapital_3l]
        ].map((x) => metricRow(...x));

        const wycena = [
            ["P/E", multiple(m.pe), p.pe, "niżej = taniej"],
            ["PEG", multiple(m.peg), p.peg, "niżej = taniej; dla cyklicznych pomijany"],
            ["P/S", multiple(m.ps), p.ps, "niżej = taniej"],
            ["P/FCF", multiple(m.pfcf), p.pfcf, "niżej = taniej"],
            ["Stopa FCF", pct(m.fcf_yield), p.fcf_yield, "wyżej = atrakcyjniej"],
            ["Potencjał DCF", pct(m.dcf_pot, 1, true), p.dcf_pot, "wynik zależy od założeń modelu"]
        ].map((x) => metricRow(...x));

        const garpView = `
          <div class="gm-intro">
            <div><span class="mut male">ETAP 1 / 3</span><h3>GARP — czy biznes rośnie, jest dobry i ma rozsądną cenę?</h3>
              <p class="mut">GARP łączy wzrost, jakość finansową i wycenę. Każdy wskaźnik pokazuje wartość spółki oraz jej percentyl względem całego analizowanego uniwersum.</p></div>
            <div class="gm-score-big"><span>GARP SCORE</span><b>${score(gScore)}</b><small>70 % wyniku końcowego</small></div>
          </div>
          <div class="gm-score-grid">
            ${scoreCard("Wzrost", o.wzrost, "40 %", "9 wskaźników, minimum 4 dostępne")}
            ${scoreCard("Siła finansowa", o.sila, "35 %", "4 filary, minimum 3 dostępne")}
            ${scoreCard("Wycena", o.wycena, "25 %", "6 wskaźników, minimum 3 dostępne")}
          </div>
          ${sectionTitle("1. Wzrost · 40 % GARP", "Każdy z dziewięciu wskaźników ma taką samą wagę w ocenie wzrostu.")}
          <div class="gm-metrics">${wzrost.join("")}</div>
          ${sectionTitle("2. Siła finansowa · 35 % GARP", "Cztery filary są ważone po równo. W każdym filarze wynik jest medianą percentyli dostępnych wskaźników.")}
          <div class="gm-pillars">${marze}${zwrot}${bilans}${cash}</div>
          <div class="gm-note"><b>Ważne:</b> Capex / przychody i wzrost kapitału własnego są pokazywane w analizie, ale obecnie <b>nie wchodzą do wyniku siły finansowej</b>.</div>
          ${sectionTitle("3. Wycena · 25 % GARP", "Niższe mnożniki są lepsze; wyższa stopa FCF i wyższy potencjał DCF są lepsze.")}
          <div class="gm-metrics">${wycena.join("")}</div>
          <div class="gm-note"><b>Ograniczenia obecnej formuły GARP:</b> część wskaźników jest silnie powiązana. Przychody 1Y, CAGR 3Y/5Y i lata z szybkim wzrostem częściowo mierzą to samo. P/E jest powiązane z PEG, a P/FCF jest odwrotnością stopy FCF. Prognoza EPS wpływa na wzrost, PEG i założenia DCF. Dlatego obecny GARP traktujemy jako wersję roboczą do uporządkowania i walidacji, nie jako ostateczny model.</div>
          <details class="gm-details"><summary>Dodatkowe dane, które nie wpływają na GARP</summary><div class="gm-metrics">${diagnostics.join("")}</div></details>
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
            <div class="gm-score-big"><span>MOMENTUM SCORE</span><b>${score(mScore)}</b><small>30 % wyniku końcowego</small></div>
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
            ["Wzrost", o.wzrost], ["Siła finansowa", o.sila], ["Wycena", o.wycena], ["Momentum", mScore]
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
        let explanation = "Brakuje wymaganych danych GARP lub Momentum. Nie traktujemy braków jako neutralnej oceny.";
        if (ok(gScore) && ok(mScore) && ok(total)) {
            if (gScore < 5) {
                headline = "Słaba baza fundamentalna";
                explanation = "Nawet mocny trend cenowy nie powinien maskować słabego wzrostu, jakości lub wyceny. To nie jest kandydat do wysokiego priorytetu w podejściu GARP.";
            } else if (gScore >= 7 && mScore < 5) {
                headline = "Dobre fundamenty, brak potwierdzenia rynku";
                explanation = "Biznes wypada dobrze w GARP, ale kurs nie pokazuje obecnie równie mocnej przewagi. Warto sprawdzić, czy rynek dyskontuje ryzyko, którego nie widać w danych fundamentalnych.";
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
            <div><span class="mut male">ETAP 3 / 3</span><h3>Werdykt — co wynika z połączenia GARP i Momentum?</h3><p class="mut">Werdykt porządkuje sygnały i ryzyka. Nie jest automatycznym poleceniem kupna ani sprzedaży.</p></div>
            <div class="gm-score-big"><span>WYNIK KOŃCOWY · GARP 70 % + MOMENTUM 30 %</span><b>${score(total)}</b><small>${customData ? "Wynik przeliczony z Twoimi danymi; miejsce w rankingu listy nie jest aktualizowane" : k.combined_rank ? "Miejsce #" + k.combined_rank + " w całym uniwersum" : "Brak miejsca w rankingu"}</small></div>
          </div>
          <div class="gm-verdict"><b>${esc(headline)}</b><p>${esc(explanation)}</p></div>
          <div class="gm-score-grid">
            ${scoreCard("GARP", gScore, "70 %", "wzrost · siła finansowa · wycena")}
            ${scoreCard("Momentum", mScore, "30 %", "zwrot i siła relatywna")}
          </div>
          <div class="gm-two">
            <div><span class="mut male">Najmocniejszy element</span><b>${best ? esc(best[0]) + " · " + score(best[1]) : "brak danych"}</b></div>
            <div><span class="mut male">Najsłabszy element</span><b>${worst ? esc(worst[0]) + " · " + score(worst[1]) : "brak danych"}</b></div>
          </div>
          ${warnings.length ? `<div class="gm-alert"><b>Co wymaga sprawdzenia</b><ul>${warnings.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : '<div class="gm-note">Nie wykryto dodatkowych ostrzeżeń w zapisanych danych. To nie oznacza braku ryzyka.</div>'}
          <div class="gm-note"><b>Ograniczenie modelu:</b> wynik jest względnym rankingiem, zależy od jakości danych i obecnej konstrukcji GARP. Wagi 40/35/25 oraz 70/30 są założeniami roboczymi. Przed traktowaniem rankingu jako przewagi inwestycyjnej trzeba przetestować je historycznie.</div>
        `;

        const views = [garpView, momView, verdictView];
        const labels = ["GARP", "Momentum", "Werdykt"];
        function draw() {
            el.innerHTML = `
              <div class="gm-top">
                <div><h2>GARP + Momentum · analiza krok po kroku</h2><p class="pod">Najpierw oceniamy biznes i cenę, potem sprawdzamy, czy rynek potwierdza tę tezę.</p></div>
                <div class="gm-total"><span>WYNIK GARP + MOMENTUM</span><b>${score(total)}</b></div>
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
