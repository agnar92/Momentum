// Strona Momentum: strategia CEM5 (wersja bazowa). Portfel modelowy = symulacja reguł z docs/js/cem5.js na miesięcznych zamknięciach
// z data/cem5.json; bieżąca cena z data/lista.json. Tylko informacyjnie, nie porada inwestycyjna.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, num } = M;
    const K = CEM5.KONFIG;
    const MIES = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"];
    const MIES_M = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];
    const miesiac = (m) => { const [r, n] = m.split("-"); return `${MIES_M[+n - 1]} ${r}`; };
    const usd = (x) => x == null ? "–" : num(x, 2);
    const link = (t) => `spolka.html?t=${encodeURIComponent(t)}&r=usa`;
    // ostatni dzień roboczy miesiąca (bez kalendarza świąt giełdowych)
    const ostatniaSesja = (d) => { const x = new Date(d.getFullYear(), d.getMonth() + 1, 0); while (x.getDay() === 0 || x.getDay() === 6) x.setDate(x.getDate() - 1); return x; };

    async function start() {
        const el = $("cem5");
        if (!el) return;
        let dane, lista;
        try {
            [dane, lista] = await Promise.all([fetch("data/cem5.json", { cache: "no-cache" }).then((r) => r.json()),
                fetch("data/lista.json", { cache: "no-cache" }).then((r) => r.json()).catch(() => null)]);
        } catch { el.innerHTML = `<p class="mut">Brak danych CEM5.</p>`; return; }
        const teraz = {};
        for (const w of (lista && lista.rows) || []) teraz[w.t] = w.cena;
        const u = dane.uniwersum || {}, nazwa = (t) => (u.nazwy || {})[t] || "";
        const sim = CEM5.symuluj({ ceny: dane.ceny, spy: dane.spy, uniwersum: u.t });
        const i = dane.spy.length - 1, m = dane.miesiace[i], r = sim.ostatni, f = r.filtr;
        const firma = (t) => `<a href="${link(t)}"><b>${esc(t)}</b></a><small>${esc(nazwa(t))}</small>`;

        // aktualny portfel modelowy
        const wiersze = sim.stan.pozycje.map((p) => {
            const w = CEM5.wskazniki(dane.ceny[p.t], i), c = teraz[p.t] ?? w.c;
            return `<tr><td class="firma c-firma">${firma(p.t)}</td><td data-l="Wejście">${miesiac(dane.miesiace[p.wejscie])}</td><td data-l="Cena wejścia">${usd(p.cena)}</td>
                <td data-l="Cena teraz">${usd(c)}</td><td data-l="SMA10">${usd(w.sma10)}</td><td data-l="Od SMA10">${w.sma10 ? pct(c / w.sma10 - 1) : "–"}</td>
                <td data-l="Zwrot">${pct(c / p.cena - 1)}</td></tr>`;
        }).join("");
        const wolne = K.maks - sim.stan.pozycje.length;
        const portfel = sim.stan.pozycje.length ? `<table class="mob-karty tab-mala"><thead><tr><th>Spółka</th><th>Wejście</th><th>Cena wejścia</th><th>Cena teraz</th>
            <th>SMA10 (${miesiac(m)})</th><th>Od SMA10</th><th>Zwrot od wejścia</th></tr></thead><tbody>${wiersze}</tbody></table>` : `<p class="mut">Portfel pusty — cała gotówka.</p>`;

        // sygnały ostatniego pełnego miesiąca
        const filtrTxt = f.ok ? `<span class="pill dobry">Filtr spełniony</span> SPY ${usd(f.spy)} &gt; SMA12 ${usd(f.sma12)} (${pct(f.spy / f.sma12 - 1)}) — zakupy dozwolone.`
            : `<span class="pill zly">Filtr niespełniony</span> SPY ${usd(f.spy)} ≤ SMA12 ${usd(f.sma12)} (${f.sma12 ? pct(f.spy / f.sma12 - 1) : "–"}) — bez nowych zakupów; posiadanych pozycji nie sprzedajemy z tego powodu.`;
        const sprz = r.sprzedaz.length ? r.sprzedaz.map((s) => `<li><span class="pill zly">SPRZEDAJ</span> <b>${esc(s.t)}</b> — zamknięcie ${usd(s.c)} &lt; SMA10 ${usd(s.sma10)} (${pct(s.c / s.sma10 - 1)}); wejście ${miesiac(dane.miesiace[s.wejscie])} po ${usd(s.cenaWejscia)}, wynik ${pct(s.c / s.cenaWejscia - 1)}.</li>`).join("")
            : `<li class="mut">Brak sprzedaży — wszystkie pozycje zamknęły miesiąc nad SMA10.</li>`;
        const kup = r.kupno.length ? r.kupno.map((k, n) => {
            const kk = r.kandydaci.find((x) => x.t === k.t);
            return `<li><span class="pill dobry">KUP</span> <b>${esc(k.t)}</b> — R6 ${pct(kk.r6)} &gt; 30 %, zamknięcie ${usd(k.c)} &gt; SMA10 ${usd(kk.sma10)}; miejsce ${n + 1} na liście, ${pct(k.kwota / (sim.historia.at(-1).wartosc), 1, false)} portfela.</li>`;
        }).join("") : `<li class="mut">${!f.ok ? "Brak zakupów — filtr rynku niespełniony." : r.kandydaci.length ? "Brak zakupów — portfel ma 5 pozycji." : "Brak zakupów — żadna spółka nie spełnia warunków."}</li>`;

        // tabela kandydatów (także tych, którzy się nie zmieścili)
        const kand = r.kandydaci.map((k, n) => `<tr><td data-l="#">${n + 1}</td><td class="firma c-firma">${firma(k.t)}</td><td data-l="R6">${pct(k.r6)}</td>
            <td data-l="Zamknięcie">${usd(k.c)}</td><td data-l="SMA10">${usd(k.sma10)}</td><td data-l="Status">${k.kupiono ? `<span class="pill dobry">kupiono</span>` : f.ok ? `<span class="mut">bez miejsca</span>` : `<span class="mut">filtr</span>`}</td></tr>`).join("");
        const kandTab = r.kandydaci.length ? `<table class="mob-karty tab-mala"><thead><tr><th>#</th><th>Spółka</th><th>R6</th><th>Zamknięcie</th><th>SMA10</th><th>Status</th></tr></thead><tbody>${kand}</tbody></table>`
            : `<p class="mut">Brak spółek z R6 &gt; 30 % i zamknięciem nad SMA10.</p>`;

        const nast = ostatniaSesja(new Date());
        el.innerHTML = `
          <p class="male mut" style="max-width:100%">Sygnał z zamknięcia ${miesiac(m)}. Realna transakcja następuje następnego dnia, więc cena może się różnić. Następny sygnał: zamknięcie ok. ${nast.getDate()} ${MIES[nast.getMonth()]} ${nast.getFullYear()}.</p>
          <h3>Filtr rynku</h3><p>${filtrTxt}</p>
          <h3>Sygnały</h3><ul class="cem5-syg">${sprz}${kup}</ul>
          <h3>Portfel modelowy <span class="mut male">(${sim.stan.pozycje.length}/${K.maks}${wolne ? `, ${wolne} wolne w gotówce` : ""})</span></h3>${portfel}
          <p class="male mut" style="max-width:100%">Portfel to symulacja reguł od ${miesiac(dane.miesiace[CEM5.start()])} na obecnym uniwersum, nie Twoje pozycje. Cena teraz z ostatniego odświeżenia danych; ceny historyczne skorygowane o dywidendy i splity.</p>
          <h3>Kandydaci (R6 &gt; 30 %, zamknięcie &gt; SMA10)</h3>${kandTab}
          <p class="male mut" style="max-width:100%">Uniwersum ${u.rok || ""}: ${(u.t || []).length} największych spółek USA (składające 10-K, bez sektorów Financial, Basic Materials, Energy, Utilities, Real Estate), ustalane co styczeń.</p>`;
    }
    start();
})();
