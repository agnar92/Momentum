/* Momentum: „Potwierdzony ruch wg Ichimoku” (użytkownik, grudzień 2026: spółki na początku ruchu z 5/5 sygnałami i polem do zasięgu, potem:
   „wolę bezpieczne potwierdzone ruchy, albo po przebiciu punktu B, albo jeszcze bezpieczniej po NT”). Dane: docs/data/ichimoku_skan.json
   z skrypty/ichimoku_skan.js (silnik ichimoku.js, tygodniowo). Każdy wiersz otwiera od razu pełną analizę Ichimoku.
   Plan RR (użytkownik: „tygodniowy i dzienny … 10RR do zasięgu tygodniowego”): wejście i stop z dziennego, cel tygodniowy (ICHI.plan), sortowanie po RR.
   Ustawienia: fundamenta_ichimoku_skan {rynek, hor i (inwestorsko: miesiąc → tydzień) | k (krótko: tydzień → dzień), tryb nt | b | h (idealne wg Hosody, ICHI.hosoda), wszystkie, stop kijun | dolek, rr}. Informacyjnie, nigdy werdykt. */
(function () {
    "use strict";
    const { esc, pct, cena, pill, WERDYKT } = M;
    const $ = (id) => document.getElementById(id);
    const KEY = "fundamenta_ichimoku_skan";
    const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } };
    const save = (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch (e) { /* bez localStorage */ } };
    const FALA = { N: "N (trójfalowa)", V: "V", I: "I", P: "P (zbieżna)", Y: "Y (rozbieżna)" };
    let D = null, st = { rynek: "usa", tryb: "nt", wszystkie: false, stop: "kijun", rr: 0, hor: "i", ...load() };
    const inw = () => st.hor !== "k";   // inwestorsko: miesięczna analiza, plan i wejście z tygodniowego; krótko: tygodniowa analiza, plan z dziennego
    const JO = () => inw() ? "mies." : "tyg.";
    const STOP = { kijun: "Kijun", dolek: "dołek" };
    const STOPN = () => inw() ? { kijun: "tygodniowa Kijun", dolek: "tygodniowy dołek" } : { kijun: "dzienna Kijun", dolek: "dzienny dołek" };
    const rrZ = (x) => x.plan && x.plan[st.stop] ? x.plan[st.stop].rr : null;
    const TRYB = { nt: { jest: (x) => x.poNT, nazwa: "po przebiciu NT i B" }, b: { jest: (x) => x.poB, nazwa: "po przebiciu B" },
        h: { jest: (x) => !!(x.hosoda && x.hosoda.idealny), nazwa: "idealnych wg Hosody" } };
    const hN = (x) => x.hosoda ? x.hosoda.n : -1;
    function hosodaKom(x) {
        const h = x.hosoda;
        if (!h) return "–";
        const K = (window.ICHI && window.ICHI.HOSODA_KROTKO) || {};
        return `<b class="${h.idealny ? "plus" : ""}">${h.n}/${h.max}</b>${h.braki.length ? `<br><small class="mut">brak: ${h.braki.map((k) => esc(K[k] || k)).join(", ")}</small>` : ' <small class="mut">wszystkie</small>'}`;
    }
    const tryb = () => TRYB[st.tryb] || TRYB.nt;
    const tyg = (p) => p.tyg === 0 ? (inw() ? "w tym miesiącu" : "w tym tygodniu") : `${p.tyg} ${JO()} temu`;

    function planKom(x, wal) {
        const p = x.plan;
        if (!p) return `<span class="mut">brak świec ${inw() ? "tygodniowych" : "dziennych"} albo celu</span>`;
        const z = p[st.stop];
        if (p.zam) return '<span class="mut">kurs zamrożony (zakres &lt; 0,5 %) — zwykle ogłoszone przejęcie; RR bez sensu</span>';
        const d = `<br><small class="mut">${inw() ? "tygodniowo" : "dziennie"} ${p.d.plus}/5 · ${p.d.chmura === "nad" ? "nad chmurą" : p.d.chmura === "pod" ? "pod chmurą" : "w chmurze"}</small>`;
        if (!z) return `<span class="mut">${STOPN()[st.stop]} nad kursem — brak stopu</span>${d}`;
        return `RR <b class="${z.rr >= 10 ? "plus" : ""}">${M.num(z.rr, 1)}</b> <small class="mut">wejście ${cena(p.wej, wal)} · stop ${cena(z.v, wal)} (${pct(-z.ryz, 1)}) · cel ${esc(p.cel.k)} ${cena(p.cel.v, wal)}</small>${d}`;
    }
    function wejKom(x) {
        const w = x.wej;
        if (!w) return '<span class="mut">–</span>';
        const dobry = w.teraz || w.strefa;
        return `<span class="pill ${dobry ? "ok" : "czesc"}">${w.teraz ? "dziś wejście" : w.strefa ? "dobra strefa" : "poczekaj"}</span><br><small class="mut">${esc(w.powod)}</small>`;
    }
    function wiersz(x, rk) {
        const wal = rk === "gpw" ? "PLN" : "USD", url = `ichimoku.html?t=${encodeURIComponent(x.t)}&r=${rk}`;
        const cel = x.cel ? `<b class="plus">${pct(x.cel.do, 0)}</b> do ${esc(x.cel.k)} <small class="mut">${cena(x.cel.v, wal)}</small>` : '<span class="mut">wszystkie zasięgi osiągnięte</span>';
        const dalej = (x.cele || []).slice(1).map(([k, v]) => `${esc(k)} ${cena(v, wal)}`).join(" · ");
        const okno = x.okno ? `za ${x.okno.za} ${JO()} <small class="mut">${esc(x.okno.x)}${x.okno.sila > 1 ? ` · ${x.okno.sila} źródła` : ""}</small>` : "–";
        const silne = x.silne && x.okno && x.silne.za !== x.okno.za ? `<br><small class="mut">najsilniejsze: za ${x.silne.za} ${JO()} (${x.silne.sila})</small>` : "";
        const mies = inw() ? "" : !x.mies ? '<span class="mut">za krótka historia</span>' : x.mies.trend === "wzrostowy" ? '<b class="plus">wzrostowy</b>' : `<span class="mut">nie <small>(${x.mies.plus}/5)</small></span>`;
        const ruch = x.wGore ? `od dołka C ${x.odC} ${JO()} <small class="mut">${esc(x.cDataC || "")}</small>` : '<span class="mut">ostatni punkt to szczyt — korekta</span>';
        const poz = (nazwa, v, p) => v == null ? "" : `<div>${p ? '<b class="plus">✓</b>' : '<span class="mut">✕</span>'} ${nazwa} <small class="mut">${cena(v, wal)}${p ? ` · ${tyg(p)}` : ""}</small></div>`;
        const przeb = x.wGore ? poz("B", x.B, x.pB) + poz("NT", x.NT, x.pNT) + (x.ntPodB ? '<small class="mut">NT poniżej B — liczy się B</small>' : "") : '<span class="mut">–</span>';
        return `<tr${tryb().jest(x) ? ' class="ichi-sk-tak"' : ""}>
          <td class="firma c-firma" data-l="Spółka"><a href="${url}"><b>${esc(x.n || x.t)}</b></a><small>${esc(x.t)} · ${esc(x.s || "")} · <a href="spolka.html?t=${encodeURIComponent(x.t)}&r=${rk}">karta</a></small></td>
          <td data-l="Fala">${esc(FALA[x.fala] || x.fala)}${x.sanyaku === "kouten" ? ' <span class="pill ok">Sanyaku</span>' : ""}</td>
          <td data-l="Ruch">${ruch}</td>
          <td data-l="Przebicie (zamknięcie)">${przeb}</td>
          <td class="c-szer" data-l="Do następnego zasięgu">${cel}${dalej ? `<br><small class="mut">dalej: ${dalej}</small>` : ""}${x.osiag && x.osiag.length ? `<br><small class="mut">osiągnięte: ${x.osiag.join(", ")}</small>` : ""}</td>
          <td class="c-szer" data-l="Plan (dzienny)">${planKom(x, wal)}</td>
          <td data-l="Okno czasu">${okno}${silne}</td>
          <td class="n" data-l="Od Kijun">${pct(x.kijun, 0)}</td>
          ${inw() ? `<td data-l="Wejście (tygodniowo)">${wejKom(x)}</td>` : `<td data-l="Trend miesięczny">${mies}</td>`}
          <td class="c-szer" data-l="Hosoda">${hosodaKom(x)}</td>
          <td class="c-wd" data-l="Metoda">${pill(WERDYKT, x.wd)}</td>
          <td class="c-gw"><a class="ichi-sk-btn" href="${url}">Ichimoku →</a></td></tr>`;
    }
    function rysuj() {
        const el = $("ichi-sk");
        if (!el) return;
        if (!D) { el.innerHTML = '<p class="mut">Brak danych skanu — pojawią się po najbliższym pobraniu danych.</p>'; return; }
        const T = tryb(), wsz = (inw() ? (D.inw || {})[st.rynek] : D[st.rynek]) || [];
        const l = wsz.filter((x) => (st.wszystkie || T.jest(x)) && (!st.rr || (rrZ(x) || 0) >= st.rr));
        if (st.tryb === "h") l.sort((a, b) => hN(b) - hN(a) || (rrZ(b) ?? -1) - (rrZ(a) ?? -1));
        else if (inw()) l.sort((a, b) => (b.wej && b.wej.teraz ? 1 : 0) - (a.wej && a.wej.teraz ? 1 : 0) || hN(b) - hN(a) || (rrZ(b) ?? -1) - (rrZ(a) ?? -1));
        else if (!st.wszystkie) l.sort((a, b) => (rrZ(b) ?? -1) - (rrZ(a) ?? -1));
        if ($("ichi-sk-stop")) { $("ichi-sk-stop").innerHTML = Object.entries(STOPN()).map(([k, t]) => `<option value="${k}">${t}</option>`).join(""); $("ichi-sk-stop").value = st.stop; }
        document.querySelectorAll("[data-ichi-hor]").forEach((b) => b.classList.toggle("akt", b.dataset.ichiHor === (inw() ? "i" : "k")));
        if ($("ichi-sk-rr")) $("ichi-sk-rr").value = String(st.rr || 0);
        document.querySelectorAll("[data-ichi-rynek]").forEach((b) => b.classList.toggle("akt", b.dataset.ichiRynek === st.rynek));
        document.querySelectorAll("[data-ichi-tryb]").forEach((b) => b.classList.toggle("akt", b.dataset.ichiTryb === (TRYB[st.tryb] ? st.tryb : "nt")));
        $("ichi-sk-wsz").checked = !!st.wszystkie;
        $("ichi-sk-info").textContent = `${l.length} spółek · dane z ${D.utworzono}${st.wszystkie ? ` · wszystkie z 5/5 sygnałów (${wsz.filter(T.jest).length} ${T.nazwa}, podświetlone)` : ""}`;
        el.innerHTML = l.length ? `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th>Fala</th><th>Ruch</th><th>Przebicie (zamknięcie)</th><th>Do następnego zasięgu</th><th>${inw() ? "Plan (tygodniowy)" : "Plan (dzienny)"}</th><th>Okno czasu</th><th class="n">Od Kijun</th><th>${inw() ? "Wejście (tygodniowo)" : "Trend miesięczny"}</th><th>Hosoda</th><th>Metoda</th><th></th></tr></thead>
            <tbody>${l.map((x) => wiersz(x, st.rynek)).join("")}</tbody></table></div>` : `<p class="mut">Dziś żadna spółka nie spełnia warunków.${st.tryb === "h" ? " Zaznacz „pokaż wszystkie z 5/5”, żeby zobaczyć najbliższe — posortowane od największej liczby spełnionych zasad." : ""}</p>`;
    }
    document.addEventListener("click", (e) => {
        const b = e.target.closest("[data-ichi-rynek]"), t = e.target.closest("[data-ichi-tryb]"), hz = e.target.closest("[data-ichi-hor]");
        if (hz) st.hor = hz.dataset.ichiHor === "k" ? "k" : "i";
        else if (b) st.rynek = b.dataset.ichiRynek;
        else if (t) st.tryb = t.dataset.ichiTryb;
        else return;
        save(st); rysuj();
    });
    document.addEventListener("change", (e) => {
        if (e.target.id === "ichi-sk-wsz") st.wszystkie = e.target.checked;
        else if (e.target.id === "ichi-sk-stop") st.stop = STOP[e.target.value] ? e.target.value : "kijun";
        else if (e.target.id === "ichi-sk-rr") st.rr = +e.target.value || 0;
        else return;
        save(st); rysuj();
    });
    if ($("ichi-sk")) fetch("data/ichimoku_skan.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null).then((d) => { D = d; rysuj(); });
    window.ICHI_SKAN = { rysuj };
})();
