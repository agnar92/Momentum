/* Momentum: „Potwierdzony ruch wg Ichimoku” (użytkownik, grudzień 2026: spółki na początku ruchu z 5/5 sygnałami i polem do zasięgu, potem:
   „wolę bezpieczne potwierdzone ruchy, albo po przebiciu punktu B, albo jeszcze bezpieczniej po NT”). Dane: docs/data/ichimoku_skan.json
   z skrypty/ichimoku_skan.js (silnik ichimoku.js, tygodniowo). Każdy wiersz otwiera od razu pełną analizę Ichimoku.
   Ustawienia: fundamenta_ichimoku_skan {rynek, tryb nt | b, wszystkie}. Informacyjnie, nigdy werdykt. */
(function () {
    "use strict";
    const { esc, pct, cena, pill, WERDYKT } = M;
    const $ = (id) => document.getElementById(id);
    const KEY = "fundamenta_ichimoku_skan";
    const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } };
    const save = (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch (e) { /* bez localStorage */ } };
    const FALA = { N: "N (trójfalowa)", V: "V", I: "I", P: "P (zbieżna)", Y: "Y (rozbieżna)" };
    let D = null, st = { rynek: "usa", tryb: "nt", wszystkie: false, ...load() };
    const TRYB = { nt: { pole: "poNT", nazwa: "po przebiciu NT i B" }, b: { pole: "poB", nazwa: "po przebiciu B" } };
    const tryb = () => TRYB[st.tryb] || TRYB.nt;
    const tyg = (p) => p.tyg === 0 ? "w tym tygodniu" : `${p.tyg} tyg. temu`;

    function wiersz(x, rk) {
        const wal = rk === "gpw" ? "PLN" : "USD", url = `ichimoku.html?t=${encodeURIComponent(x.t)}&r=${rk}`;
        const cel = x.cel ? `<b class="plus">${pct(x.cel.do, 0)}</b> do ${esc(x.cel.k)} <small class="mut">${cena(x.cel.v, wal)}</small>` : '<span class="mut">wszystkie zasięgi osiągnięte</span>';
        const dalej = (x.cele || []).slice(1).map(([k, v]) => `${esc(k)} ${cena(v, wal)}`).join(" · ");
        const okno = x.okno ? `za ${x.okno.za} tyg. <small class="mut">${esc(x.okno.x)}${x.okno.sila > 1 ? ` · ${x.okno.sila} źródła` : ""}</small>` : "–";
        const silne = x.silne && x.okno && x.silne.za !== x.okno.za ? `<br><small class="mut">najsilniejsze: za ${x.silne.za} tyg. (${x.silne.sila})</small>` : "";
        const mies = x.mies ? `${x.mies.plus}/5 <small class="mut">${esc(x.mies.trend)}</small>` : '<span class="mut">za krótka historia</span>';
        const ruch = x.wGore ? `od dołka C ${x.odC} tyg. <small class="mut">${esc(x.cDataC || "")}</small>` : '<span class="mut">ostatni punkt to szczyt — korekta</span>';
        const poz = (nazwa, v, p) => v == null ? "" : `<div>${p ? '<b class="plus">✓</b>' : '<span class="mut">✕</span>'} ${nazwa} <small class="mut">${cena(v, wal)}${p ? ` · ${tyg(p)}` : ""}</small></div>`;
        const przeb = x.wGore ? poz("B", x.B, x.pB) + poz("NT", x.NT, x.pNT) + (x.ntPodB ? '<small class="mut">NT poniżej B — liczy się B</small>' : "") : '<span class="mut">–</span>';
        return `<tr${x[tryb().pole] ? ' class="ichi-sk-tak"' : ""}>
          <td class="firma c-firma" data-l="Spółka"><a href="${url}"><b>${esc(x.n || x.t)}</b></a><small>${esc(x.t)} · ${esc(x.s || "")} · <a href="spolka.html?t=${encodeURIComponent(x.t)}&r=${rk}">karta</a></small></td>
          <td data-l="Fala">${esc(FALA[x.fala] || x.fala)}${x.sanyaku === "kouten" ? ' <span class="pill ok">Sanyaku</span>' : ""}</td>
          <td data-l="Ruch">${ruch}</td>
          <td data-l="Przebicie (zamknięcie)">${przeb}</td>
          <td class="c-szer" data-l="Do następnego zasięgu">${cel}${dalej ? `<br><small class="mut">dalej: ${dalej}</small>` : ""}${x.osiag && x.osiag.length ? `<br><small class="mut">osiągnięte: ${x.osiag.join(", ")}</small>` : ""}</td>
          <td data-l="Okno czasu">${okno}${silne}</td>
          <td class="n" data-l="Od Kijun">${pct(x.kijun, 0)}</td>
          <td data-l="Miesięczny">${mies}</td>
          <td class="c-wd" data-l="Metoda">${pill(WERDYKT, x.wd)}</td>
          <td class="c-gw"><a class="ichi-sk-btn" href="${url}">Ichimoku →</a></td></tr>`;
    }
    function rysuj() {
        const el = $("ichi-sk");
        if (!el) return;
        if (!D) { el.innerHTML = '<p class="mut">Brak danych skanu — pojawią się po najbliższym pobraniu danych.</p>'; return; }
        const T = tryb(), wsz = D[st.rynek] || [];
        const l = wsz.filter((x) => st.wszystkie || x[T.pole]);
        if (!st.wszystkie) l.sort((a, b) => (b.cel ? b.cel.do : -1) - (a.cel ? a.cel.do : -1));
        document.querySelectorAll("[data-ichi-rynek]").forEach((b) => b.classList.toggle("akt", b.dataset.ichiRynek === st.rynek));
        document.querySelectorAll("[data-ichi-tryb]").forEach((b) => b.classList.toggle("akt", b.dataset.ichiTryb === (TRYB[st.tryb] ? st.tryb : "nt")));
        $("ichi-sk-wsz").checked = !!st.wszystkie;
        $("ichi-sk-info").textContent = `${l.length} spółek · dane z ${D.utworzono}${st.wszystkie ? ` · wszystkie z 5/5 sygnałów (${wsz.filter((x) => x[T.pole]).length} ${T.nazwa}, podświetlone)` : ""}`;
        el.innerHTML = l.length ? `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th>Fala</th><th>Ruch</th><th>Przebicie (zamknięcie)</th><th>Do następnego zasięgu</th><th>Okno czasu</th><th class="n">Od Kijun</th><th>Miesięczny</th><th>Metoda</th><th></th></tr></thead>
            <tbody>${l.map((x) => wiersz(x, st.rynek)).join("")}</tbody></table></div>` : '<p class="mut">Dziś żadna spółka nie spełnia warunków.</p>';
    }
    document.addEventListener("click", (e) => {
        const b = e.target.closest("[data-ichi-rynek]"), t = e.target.closest("[data-ichi-tryb]");
        if (b) st.rynek = b.dataset.ichiRynek;
        else if (t) st.tryb = t.dataset.ichiTryb;
        else return;
        save(st); rysuj();
    });
    document.addEventListener("change", (e) => { if (e.target.id === "ichi-sk-wsz") { st.wszystkie = e.target.checked; save(st); rysuj(); } });
    if ($("ichi-sk")) fetch("data/ichimoku_skan.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null).then((d) => { D = d; rysuj(); });
    window.ICHI_SKAN = { rysuj };
})();
