/* Strona ichimoku.html?t=X&r=usa|gpw — pełna analiza Ichimoku jednej spółki (analiza tygodniowa, wejście dzienne z celami z tygodniowego, miesięczny = etykieta trendu): wykres świecowy z chmurą, zygzak fal
   z punktami A–B–C–D i długościami ruchów, zasięgi cenowe (NT / N / V / E), okna czasu (Kihon, Taito) i stan równowagi. Silnik: js/ichimoku.js.
   Analiza techniczna — informacja, nie porada; nie zmienia werdyktu, punktów ani kolejności metody z książki. */
(function () {
    "use strict";
    const M = window.M, ICHI = window.ICHI, ok = M.ok, esc = M.esc;
    const $ = (id) => document.getElementById(id);
    const KEY = "fundamenta_ichimoku";   // {chmura, okres, zakres} — ustawienie urządzenia (KOPIA.USTAWIENIA)
    const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } };
    const save = (o) => { try { localStorage.setItem(KEY, JSON.stringify({ ...load(), ...o })); } catch (e) { /* tryb prywatny */ } };
    const KOL = { tenkan: "#8b6fd6", kijun: "var(--s2)", chikou: "#8a8f99", zygzak: "var(--s1)", czas: "var(--akcent)" };
    const ZAKRESY = { d: [["3 mies.", 63], ["6 mies.", 126], ["1 rok", 252], ["wszystko", 0]], t: [["1 rok", 52], ["2 lata", 104], ["3 lata", 156], ["5 lat", 260], ["wszystko", 0]], m: [["5 lat", 60], ["10 lat", 120], ["15 lat", 180], ["wszystko", 0]] };
    const JEDN = { d: ["dzień", "dni", "dni", "dni"], t: ["tydzień", "tygodnie", "tygodni", "tyg."], m: ["miesiąc", "miesiące", "miesięcy", "mies."] };

    const q = new URLSearchParams(location.search), T = (q.get("t") || "").toUpperCase(), GPW = (q.get("r") || "").toLowerCase() === "gpw";
    const WAL = GPW ? "PLN" : "USD";
    const cena = (x) => M.cena(x, WAL);
    const data = (x, okres) => !x ? "–" : okres === "m" ? x.slice(5, 7) + "." + x.slice(0, 4) : x.slice(8, 10) + "." + x.slice(5, 7) + "." + x.slice(0, 4);
    const ile = (n, okres) => {
        const j = JEDN[okres], a = Math.abs(n), r = a % 10, s = a % 100;
        return n + " " + (a === 1 ? j[0] : r >= 2 && r <= 4 && (s < 12 || s > 14) ? j[1] : j[2]);
    };
    const ZAKRES0 = window.innerWidth <= 760 ? { d: 126, t: 52, m: 60 } : { d: 252, t: 104, m: 120 };   // telefon: rok / 5 lat, żeby świece były czytelne
    let ST = { okres: "t", chmura: true, zakres: ZAKRES0, ...load() };
    if (typeof ST.zakres !== "object" || !ST.zakres) ST.zakres = ZAKRES0;
    if (!ST.zakres.d) ST.zakres = { ...ST.zakres, d: ZAKRES0.d };
    // dwa tryby (użytkownik, grudzień 2026): inwestorski = analiza i cele miesięczne, wejście z tygodniowego (bez dziennego); krótki = analiza tygodniowa, wejście z dziennego
    const TABY = { i: [["m", "Miesięcznie — analiza"], ["t", "Tygodniowo — wejście"]], k: [["t", "Tygodniowo — analiza"], ["d", "Dziennie — wejście"]] };
    if (ST.tryb !== "k") ST.tryb = "i";
    if (!TABY[ST.tryb].some(([o]) => o === ST.okres)) ST.okres = TABY[ST.tryb][0][0];
    /** Interwał, z którego pochodzą cele rysowane na wykresie niższego interwału (inwestorsko: miesięczne na tygodniowym; krótko: tygodniowe na dziennym). */
    const wyzszy = (okres) => ST.tryb === "i" && okres === "t" ? { an: A.m, l: "mies." } : okres === "d" ? { an: A.t, l: "tyg." } : null;
    let K = null, A = { d: null, t: null, m: null }, ZRODLO = "";
    const NAZWA = { d: "dzienny", t: "tygodniowy", m: "miesięczny" };
    const DZIS = new Date().toISOString().slice(0, 10);

    // ---------- wykres ----------
    function wykres(an) {
        const sw = an.sw, L = an.L, n = sw.length, okres = an.okres;
        const pok = ST.zakres[okres] || 0, od = pok ? Math.max(0, n - pok) : 0, kon = n - 1 + ICHI.HORYZONT;
        const W = Math.max(320, ($("ichi-wyk")?.clientWidth || 900)), tel = W < 560;
        const H = tel ? 360 : 500, ml = tel ? 44 : 58, mr = tel ? 64 : 92, mt = 22, mb = 46;
        const pw = W - ml - mr, ph = H - mt - mb, krok = pw / (kon - od + 1);
        const X = (i) => ml + (i - od + 0.5) * krok;
        // zakres w pionie: świece, linie, chmura i nieosiągnięte zasięgi w granicach 0,5–2 × kurs
        const c = sw[n - 1].c, wart = [];
        for (let i = od; i < n; i++) wart.push(sw[i].h, sw[i].l);
        for (let i = od; i <= kon; i++) [L.tenkan[i], L.kijun[i], ST.chmura ? L.a[i] : null, ST.chmura ? L.b[i] : null].forEach((v) => ok(v) && wart.push(v));
        const ref = wyzszy(okres), cele = ((ref && ref.an ? ref.an.zasiegi : an.zasiegi)?.lista || []).filter((z) => ok(z.v) && z.v > c * 0.5 && z.v < c * 2);
        cele.forEach((z) => wart.push(z.v));
        let lo = Math.min(...wart), hi = Math.max(...wart);
        const log = hi / lo > 3;
        const f = log ? Math.log : (v) => v;
        const pad = (f(hi) - f(lo)) * 0.04 || 1;
        const y0 = f(lo) - pad, y1 = f(hi) + pad;
        const Y = (v) => mt + ph - (f(v) - y0) / (y1 - y0) * ph;
        const out = [];
        // siatka i oś Y
        const ticks = [];
        if (log) { for (let k = 0; k <= 5; k++) ticks.push(Math.exp(y0 + (y1 - y0) * k / 5)); } else { for (let k = 0; k <= 5; k++) ticks.push(y0 + (y1 - y0) * k / 5); }
        ticks.forEach((v) => out.push(`<line x1="${ml}" x2="${ml + pw}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--siatka)"/><text x="${ml - 6}" y="${Y(v) + 4}" text-anchor="end" class="ichi-os">${M.num(v, v >= 100 ? 0 : v >= 10 ? 1 : 2)}</text>`));
        // oś X: lata (lub co 2 / 5 lat)
        let ost = null;
        const lata = new Set();
        for (let i = od; i <= kon; i++) { const r = L.x[i].slice(0, 4); if (r !== ost) { lata.add(i); ost = r; } }
        const co = Math.max(1, Math.ceil(lata.size / (tel ? 5 : 10)));
        [...lata].forEach((i, k) => { if (i > od && k % co === 0) out.push(`<line x1="${X(i) - krok / 2}" x2="${X(i) - krok / 2}" y1="${mt}" y2="${mt + ph}" stroke="var(--siatka)"/><text x="${X(i) - krok / 2 + 3}" y="${mt + ph + 14}" class="ichi-os">${L.x[i].slice(0, 4)}</text>`); });
        // chmura: czworokąty między Senkou A i B, zielone gdy A ≥ B
        if (ST.chmura) {
            for (let i = od; i < kon; i++) {
                const a1 = L.a[i], b1 = L.b[i], a2 = L.a[i + 1], b2 = L.b[i + 1];
                if (![a1, b1, a2, b2].every(ok)) continue;
                const kol = a1 + a2 >= b1 + b2 ? "var(--dobry)" : "var(--zly)";
                out.push(`<polygon points="${X(i)},${Y(a1)} ${X(i + 1)},${Y(a2)} ${X(i + 1)},${Y(b2)} ${X(i)},${Y(b1)}" fill="${kol}" fill-opacity=".13" stroke="none"/>`);
            }
            const lin = (v, kol) => { const p = []; for (let i = od; i <= kon; i++) if (ok(v[i])) p.push(`${X(i)},${Y(v[i])}`); return `<polyline points="${p.join(" ")}" fill="none" stroke="${kol}" stroke-width="1" stroke-opacity=".6"/>`; };
            out.push(lin(L.a, "var(--dobry)"), lin(L.b, "var(--zly)"));
        }
        // dziś
        out.push(`<line x1="${X(n - 1) + krok / 2}" x2="${X(n - 1) + krok / 2}" y1="${mt}" y2="${mt + ph}" stroke="var(--os)" stroke-dasharray="2 3"/><text x="${X(n - 1) + krok / 2 + 3}" y="${mt - 8}" class="ichi-os">dziś</text>`);
        // okna czasu: pionowe linie, im więcej źródeł, tym mocniejsze
        let ostEt = -Infinity;
        (an.czas.okna || []).forEach((w) => {
            const s = Math.min(3, w.sila), x = X(w.i);
            out.push(`<line x1="${x}" x2="${x}" y1="${mt}" y2="${mt + ph}" stroke="${KOL.czas}" stroke-width="${s >= 3 ? 2 : 1.2}" stroke-opacity="${[0, 0.3, 0.55, 0.9][s]}" stroke-dasharray="${s >= 2 ? "" : "3 3"}"><title>${esc(data(w.x, okres))} · ${w.sila} ${w.sila === 1 ? "źródło" : "źródła"}</title></line>`);
            if (s >= 2 && x - ostEt >= 12) { out.push(`<text x="${x}" y="${mt + ph + 28}" text-anchor="middle" class="ichi-czas">${w.sila}</text>`); ostEt = x; }
        });
        // świece
        const bw = Math.max(1, Math.min(9, krok * 0.62));
        for (let i = od; i < n; i++) {
            const s = sw[i], x = X(i), up = s.c >= s.o;
            const yt = Y(Math.max(s.o, s.c)), yb = Y(Math.min(s.o, s.c));
            out.push(`<line x1="${x}" x2="${x}" y1="${Y(s.h)}" y2="${Y(s.l)}" stroke="var(--tekst2)" stroke-width="1"/>`);
            if (krok >= 2.5) out.push(`<rect x="${x - bw / 2}" y="${yt}" width="${bw}" height="${Math.max(1, yb - yt)}" fill="${up ? "var(--karta)" : "var(--tekst2)"}" stroke="var(--tekst2)" stroke-width="1"/>`);
        }
        // linie
        const sciezka = (v, a, b) => { const p = []; for (let i = a; i <= b; i++) if (ok(v[i])) p.push(`${p.length ? "L" : "M"}${X(i).toFixed(1)},${Y(v[i]).toFixed(1)}`); return p.join(""); };
        out.push(`<path d="${sciezka(L.chikou, od, n - 1)}" fill="none" stroke="${KOL.chikou}" stroke-width="1.3" stroke-dasharray="4 3"/>`);
        out.push(`<path d="${sciezka(L.tenkan, od, n - 1)}" fill="none" stroke="${KOL.tenkan}" stroke-width="1.4"/>`);
        out.push(`<path d="${sciezka(L.kijun, od, n - 1)}" fill="none" stroke="${KOL.kijun}" stroke-width="2"/>`);
        // zygzak fal z długościami ruchów (liczby Kihon pogrubione)
        const P = an.pv.lista.concat(an.pv.biezacy && (!an.pv.lista.length || an.pv.biezacy.i > an.pv.lista[an.pv.lista.length - 1].i) ? [an.pv.biezacy] : []);
        const Pw = P.filter((p, k) => p.i >= od || (P[k + 1] && P[k + 1].i >= od));
        if (Pw.length > 1) {
            out.push(`<polyline points="${Pw.map((p) => `${X(Math.max(p.i, od))},${Y(p.cena)}`).join(" ")}" fill="none" stroke="${KOL.zygzak}" stroke-width="1.6" stroke-opacity=".9"/>`);
            for (let k = 1; k < Pw.length; k++) {
                const a = Pw[k - 1], b = Pw[k];
                if (a.i < od || X(b.i) - X(a.i) < 14) continue;   // krótkie ruchy bez etykiety, żeby cyfry się nie nakładały
                const dl = b.i - a.i, kh = ICHI.KIHON.includes(dl) || ICHI.najblizszaKihon(dl) != null;
                out.push(`<text x="${(X(a.i) + X(b.i)) / 2}" y="${mt + ph + 28}" text-anchor="middle" class="ichi-dl${kh ? " kihon" : ""}">${dl}</text>`);
            }
        }
        const fa = an.fala, etyk = { A: fa.A, B: fa.B, C: fa.C, D: fa.D && fa.C && fa.D.i > fa.C.i ? fa.D : null };
        Object.entries(etyk).forEach(([k, p]) => {
            if (!p || p.i < od) return;
            const gora = p.typ === "H", y = Y(p.cena) + (gora ? -9 : 17);
            out.push(`<circle cx="${X(p.i)}" cy="${Y(p.cena)}" r="3.5" fill="${KOL.zygzak}" stroke="var(--karta)" stroke-width="2"/><text x="${X(p.i)}" y="${y}" text-anchor="middle" class="ichi-pkt">${k}</text>`);
        });
        // zasięgi: przerywane linie od C do końca, etykiety po prawej (osiągnięte przygaszone); etykiety rozsunięte w kolejności cen, bez nakładania
        const etyk2 = [{ y: Y(c), t: `◂ ${M.num(c, c >= 100 ? 1 : 2)}`, kl: "ichi-kurs", op: 1 }];
        // dziennie: cele = zasięgi TYGODNIOWE, linia przez cały widoczny zakres
        const celeTyg = !!ref;
        if (celeTyg || (fa.C && fa.C.i >= od - 26)) cele.forEach((z) => {
            const y = Y(z.v), op = z.osiag ? 0.4 : 1;
            out.push(`<line x1="${X(celeTyg ? od : Math.max(fa.C.i, od))}" x2="${ml + pw}" y1="${y}" y2="${y}" stroke="var(--tekst)" stroke-opacity="${op * 0.7}" stroke-dasharray="1 3"/>`);
            etyk2.push({ y, t: `<tspan font-weight="700">${z.k}</tspan>${celeTyg ? " " + ref.l : ""} ${M.num(z.v, z.v >= 100 ? 1 : 2)}`, kl: "ichi-cel", op });
        });
        etyk2.sort((p, q) => p.y - q.y);
        for (let k = 1; k < etyk2.length; k++) etyk2[k].yl = Math.max(etyk2[k].y, (etyk2[k - 1].yl ?? etyk2[k - 1].y) + 13);
        etyk2[0].yl = etyk2[0].y;
        const nadmiar = etyk2[etyk2.length - 1].yl - (mt + ph);
        if (nadmiar > 0) etyk2.forEach((e) => { e.yl -= nadmiar; });
        etyk2.forEach((e) => out.push(`<text x="${ml + pw + 4}" y="${e.yl + 4}" class="${e.kl}" opacity="${e.op}">${e.t}</text>`));
        // tryb inwestorski, wykres tygodniowy: punkty wejścia (▲ pod świecą), ostatni z nich i „dziś” wyróżnione
        if (ST.tryb === "i" && okres === "t") {
            const W = ICHI.wejscia(an);
            (W ? W.lista : []).filter((q) => q.i >= od).forEach((q) => {
                const x = X(q.i), y = Y(sw[q.i].l) + 6, ost = W.ostatni && q.i === W.ostatni.i;
                out.push(`<path d="M${x - 5},${y + 9} L${x},${y} L${x + 5},${y + 9} Z" fill="${ost ? "var(--dobry)" : "var(--dobry)"}" fill-opacity="${ost ? 1 : 0.45}" stroke="${ost ? "var(--tekst)" : "none"}" stroke-width="1"><title>${esc(data(q.x, "t"))} · ${q.typ === "tk" ? "Tenkan przecina Kijun od dołu nad chmurą" : "odbicie od Kijun w trendzie"}</title></path>`);
                if (ost) out.push(`<text x="${x}" y="${y + 22}" text-anchor="middle" class="ichi-pkt">${W.teraz ? "wejście dziś" : "ostatnie wejście"}</text>`);
            });
        }
        // warstwa najechania
        out.push(`<line id="ichi-kr" x1="0" x2="0" y1="${mt}" y2="${mt + ph}" stroke="var(--tekst2)" stroke-width="1" visibility="hidden"/><rect id="ichi-hit" x="${ml}" y="${mt}" width="${pw}" height="${ph}" fill="transparent"/>`);
        const svg = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Wykres Ichimoku ${NAZWA[okres]} ${esc(T)}">${out.join("")}</svg>`;
        return { svg, od, kon, X, krok, ml, pw, log };
    }

    function dymek(an, g) {
        const hit = document.getElementById("ichi-hit"), kr = document.getElementById("ichi-kr"), dm = $("ichi-dymek");
        if (!hit) return;
        const sw = an.sw, L = an.L, n = sw.length;
        const pokaz = (ev) => {
            const r = hit.getBoundingClientRect(), svg = hit.ownerSVGElement.getBoundingClientRect();
            const sx = svg.width / hit.ownerSVGElement.viewBox.baseVal.width;
            const xv = (ev.clientX - svg.left) / sx;
            const i = Math.max(g.od, Math.min(g.kon, Math.round((xv - g.ml) / g.krok - 0.5 + g.od)));
            kr.setAttribute("x1", g.X(i)); kr.setAttribute("x2", g.X(i)); kr.setAttribute("visibility", "visible");
            const w = (nazwa, v, kol) => ok(v) ? `<div><span class="kw" style="background:${kol}"></span>${nazwa}<b>${cena(v)}</b></div>` : "";
            const s = i < n ? sw[i] : null;
            dm.innerHTML = `<div class="d">${data(L.x[i], an.okres)}${i >= n ? " · przyszłość" : ""}</div>` +
                (s ? `<div>otwarcie<b>${cena(s.o)}</b></div><div>maksimum<b>${cena(s.h)}</b></div><div>minimum<b>${cena(s.l)}</b></div><div>zamknięcie<b>${cena(s.c)}</b></div>` : "") +
                w("Tenkan", L.tenkan[i], KOL.tenkan) + w("Kijun", L.kijun[i], KOL.kijun) + w("Senkou A", L.a[i], "var(--dobry)") + w("Senkou B", L.b[i], "var(--zly)") + w("Chikou", L.chikou[i], KOL.chikou);
            dm.hidden = false;
            const bx = $("ichi-wyk").getBoundingClientRect(), px = ev.clientX - bx.left, wd = dm.offsetWidth;
            dm.style.left = (px + 14 + wd > bx.width ? px - 14 - wd : px + 14) + "px";
            dm.style.top = Math.max(0, ev.clientY - bx.top - 40) + "px";
            void r;
        };
        hit.addEventListener("pointermove", pokaz);
        hit.addEventListener("pointerdown", pokaz);
        hit.addEventListener("pointerleave", () => { dm.hidden = true; kr.setAttribute("visibility", "hidden"); });
    }

    // ---------- teksty ----------
    const pill = (t, kl) => `<span class="pill ${kl}">${esc(t)}</span>`;
    const trendPill = (o) => o.trend === "wzrostowy" ? pill("trend wzrostowy", "dobry") : o.trend === "spadkowy" ? pill("trend spadkowy", "zly") : pill("bez wyraźnego trendu", "uwaga");
    function najblizszyCel(an) {
        const z = (an.zasiegi?.lista || []).find((x) => ok(x.v) && !x.osiag);
        return z ? `${z.k} ${cena(z.v)} (${M.pct(z.v / an.odczyt.c - 1, 0)})` : "–";
    }
    function najblizszeOkno(an) {
        const w = (an.czas.okna || []).slice().sort((p, q) => q.sila - p.sila || p.i - q.i)[0];
        return w ? `${data(w.x, an.okres)} (za ${ile(w.za, an.okres)}, ${w.sila} ${w.sila === 1 ? "źródło" : "źródła"})` : "brak w 26 okresach";
    }
    function podsumowanie() {
        const kol = (an, tyt) => {
            if (!an) return `<div class="ichi-pods-k"><h3>${tyt}</h3><p class="mut">Za mało danych (potrzeba co najmniej 78 świec).</p></div>`;
            const o = an.odczyt;
            return `<div class="ichi-pods-k"><h3>${tyt}</h3><p>${trendPill(o)} ${o.sanyaku ? pill(o.sanyaku === "kouten" ? "Sanyaku kouten" : "Sanyaku gyakuten", o.sanyaku === "kouten" ? "dobry" : "zly") : ""}</p>
                <dl class="ichi-dl"><dt>Sygnały</dt><dd>${o.plus} za wzrostem · ${o.minus} za spadkiem (z 5)</dd>
                <dt>Kurs vs chmura</dt><dd>${o.chmura === "nad" ? "nad chmurą" : o.chmura === "pod" ? "pod chmurą" : o.chmura === "w" ? "w chmurze" : "–"}</dd>
                <dt>Fala</dt><dd>${ICHI.FALE[an.fala.typ].t}${an.fala.typ === "N" || an.fala.typ === "V" ? (an.fala.gora ? " w górę" : " w dół") : ""}</dd>
                <dt>Najbliższy zasięg</dt><dd>${najblizszyCel(an)}</dd>
                <dt>Najsilniejsze okno czasu</dt><dd>${najblizszeOkno(an)}</dd></dl></div>`;
        };
        if (ST.tryb === "i") return `<div class="ichi-pods">${kol(A.m, "Miesięcznie — analiza (fala, zasięgi = cele)")}${kolD(A.t, "Tygodniowo — wejście", "tygodniowych")}</div>${wejscieHTML()}${planHTML()}${hosodaHTML()}`;
        return `${miesiecznyHTML()}<div class="ichi-pods">${kol(A.t, "Tygodniowo — analiza (fala, zasięgi = cele)")}${kolD(A.d, "Dziennie — wejście (cele z tygodniowego)", "dziennych")}</div>${planHTML()}${hosodaHTML()}`;
    }
    /** Checklista idealnego setupu wg teorii Hosody (ICHI.hosoda): wszystkie zasady naraz, tygodniowo + miesięczny kierunek + dzienne potwierdzenie. */
    function hosodaHTML() {
        const inw = ST.tryb === "i", ad = inw ? A.t : A.d;
        const h = ICHI.hosoda(inw ? A.m : A.t, ad && !ad.skoki.length ? ad : null, inw ? null : A.m, inw);
        if (!h) return "";
        const gr = h.grupy.map((g) => `<h4>${esc(g.g)}</h4><ul class="ichi-hos">${g.lista.map((q) => `<li class="${q.ok ? "tak" : "nie"}"><b>${q.ok ? "✓" : "✕"}</b> ${esc(q.t)} <small class="mut">${esc(q.o)}</small></li>`).join("")}</ul>`).join("");
        return `<details class="ichi-plan"${h.idealny ? " open" : ""}><summary><b>Idealny setup wg Hosody: ${h.n} z ${h.max} zasad</b> ${h.idealny ? pill("wszystkie spełnione", "dobry") : `<span class="mut">brakuje ${h.max - h.n}</span>`}</summary>${gr}
            <p class="mut male">Wszystkie teorie Hosody naraz: równowaga pięciu linii (spany, Sanyaku), Kijun jako kotwica, fale, zasięgi i czas; ${ST.tryb === "i" ? "analiza miesięczna, tygodniowy potwierdza wejście" : "miesięczny tylko kierunek, dzienny potwierdza wejście"}. Progi „blisko Kijun”, „4 okresy” i „3 źródła” są nasze. Reguły nie były testowane historycznie — informacyjnie, nie porada.</p></details>`;
    }
    /** Miesięczny = tylko etykieta: trend wzrostowy (≥ 4 z 5 sygnałów na świecach miesięcznych) albo nie (użytkownik, grudzień 2026). */
    function miesiecznyHTML() {
        if (!A.m) return `<p class="ichi-zg uwaga">Trend miesięczny: za krótka historia.</p>`;
        const o = A.m.odczyt, tak = o.trend === "wzrostowy";
        return `<p class="ichi-zg ${tak ? "dobry" : "uwaga"}">Trend miesięczny: ${pill(tak ? "wzrostowy" : "nie wzrostowy", tak ? "dobry" : "zly")} <span class="mut">${o.plus} z 5 sygnałów za wzrostem${tak ? "" : ` · ${esc(o.trend)}`} — tylko kierunek; analiza fal i zasięgów jest na tygodniowym, wejście na dziennym.</span></p>`;
    }
    /** Panel niższego interwału (wejście): `tyt`, `mian` = dopełniacz liczby mnogiej świec („dziennych” / „tygodniowych”). */
    function kolD(an, tyt, mian) {
        if (!an) return `<div class="ichi-pods-k"><h3>${tyt}</h3><p class="mut">Brak świec ${mian} dla tej spółki.</p></div>`;
        const o = an.odczyt, kj = an.L.kijun[an.sw.length - 1];
        return `<div class="ichi-pods-k"><h3>${tyt}</h3><p>${trendPill(o)}</p>
            <dl class="ichi-dl"><dt>Sygnały</dt><dd>${o.plus} za wzrostem · ${o.minus} za spadkiem (z 5)</dd>
            <dt>Kurs vs chmura</dt><dd>${o.chmura === "nad" ? "nad chmurą" : o.chmura === "pod" ? "pod chmurą" : o.chmura === "w" ? "w chmurze" : "–"}</dd>
            <dt>Kurs vs Kijun</dt><dd>${ok(kj) ? `${cena(kj)} (${M.pct(o.c / kj - 1, 1)})` : "–"}</dd>
            <dt>Najsilniejsze okno czasu</dt><dd>${najblizszeOkno(an)}</dd></dl></div>`;
    }
    /** Tryb inwestorski: czy teraz jest dobry moment wejścia na wykresie tygodniowym (ICHI.wejscia) — znaczniki ▲ są na wykresie „Tygodniowo — wejście”. */
    function wejscieHTML() {
        const W = ICHI.wejscia(A.t);
        if (!W) return "";
        const dobry = W.teraz || W.strefa;
        return `<div class="ichi-plan"><h3>Moment wejścia (tygodniowo)</h3><p>${pill(W.teraz ? "dziś punkt wejścia" : W.strefa ? "dobra strefa wejścia" : "poczekaj", dobry ? "dobry" : "uwaga")} <span class="mut">${esc(W.powod)}</span></p>
            <p class="mut male">Punkt wejścia (▲ na wykresie tygodniowym) = Tenkan przecina Kijun od dołu, gdy kurs jest nad chmurą, albo odbicie od Kijun w trendzie wzrostowym (minimum dotknęło Kijun ±1 %, zamknięcie nad nią). Kijun jest poziomem równowagi, do którego kurs wraca — wejście przy cofnięciu do niej jest tańsze niż pościg za kursem. „Dobra strefa” = nad chmurą, Tenkan nad Kijun i kurs nad Kijun nie dalej niż pół progu zygzaka. ${W.ostatni ? `Ostatni punkt wejścia: ${esc(data(W.ostatni.x, "t"))} (${W.ostatni.typ === "tk" ? "przecięcie TK" : "odbicie od Kijun"}).` : "W oknie danych nie było punktu wejścia."} Progi są nasze; nie testowane historycznie, informacyjnie.</p></div>`;
    }
    /** Plan RR: cel z wyższego interwału, wejście i stop z niższego (ICHI.plan) — krótko: cel tygodniowy / wejście dzienne (użytkownik: „10RR do zasięgu tygodniowego”); inwestorsko: cel miesięczny / wejście tygodniowe. */
    function planHTML() {
        const inw = ST.tryb === "i", wy = inw ? A.m : A.t, ni = inw ? A.t : A.d;
        const NZ = inw ? "Plan: cel miesięczny, wejście i stop z tygodniowego" : "Plan: cel tygodniowy, wejście i stop z dziennego", nm = inw ? "tygodniow" : "dzienn", cw = inw ? "miesięczny" : "tygodniowy";
        if (!wy) return "";
        if (!ni) return `<div class="ichi-plan"><h3>${NZ}</h3><p class="mut male">Brak świec ${nm}ych dla tej spółki — pojawią się po najbliższym pobraniu danych.</p></div>`;
        const p = ICHI.plan(wy, ni);
        if (!p) return `<div class="ichi-plan"><h3>${NZ}</h3><p class="mut male">Fala ${cw === "miesięczny" ? "miesięczna" : "tygodniowa"} nie idzie w górę albo nad kursem nie ma już zasięgu ${cw === "miesięczny" ? "miesięcznego" : "tygodniowego"} — brak celu do policzenia RR.</p></div>`;
        if (p.zamrozony) return `<div class="ichi-plan"><h3>${NZ}</h3><p class="mut male">Kurs zamrożony — średni zakres (ATR 14) poniżej ${M.pct(ICHI.ATR_MIN, 1)} ceny. Zwykle to ogłoszone przejęcie po stałej cenie; RR nie ma sensu.</p></div>`;
        const rr = (z) => z.rr >= 10 ? `<b class="plus">${M.num(z.rr, 1)}</b>` : `<b>${M.num(z.rr, 1)}</b>`;
        const st = (nazwa, z) => z ? `<tr><td>${nazwa} <small class="mut">${cena(z.poziom)}${z.x ? ` · ${data(z.x, "d")}` : ""}</small></td><td class="n">${cena(z.v)}</td><td class="n">${M.pct(-z.ryzyko, 1)}</td><td class="n">${rr(z)}</td></tr>`
            : `<tr><td>${nazwa}</td><td class="n mut" colspan="3">brak poziomu pod kursem</td></tr>`;
        const d = p.dzienny;
        const dn = inw ? "tygodniowa" : "dzienna", dd = inw ? "tygodniowy" : "dzienny";
        return `<div class="ichi-plan"><h3>${NZ}</h3>
            <p>Wejście (zamknięcie ${data(p.x, inw ? "t" : "d")}) <b>${cena(p.wejscie)}</b> · cel: zasięg ${cw === "miesięczny" ? "miesięczny" : "tygodniowy"} <b>${esc(p.cel.k)} ${cena(p.cel.v)}</b> <span class="plus">${M.pct(p.cel.do, 1)}</span> · ${inw ? "tygodniowo" : "dziennie"} ${d.plus}/5 sygnałów, kurs ${d.chmura === "nad" ? "nad chmurą" : d.chmura === "pod" ? "pod chmurą" : "w chmurze"}</p>
            <div class="tabela-wrap"><table class="ichi-t"><thead><tr><th>Stop</th><th class="n">Poziom</th><th class="n">Ryzyko</th><th class="n">RR</th></tr></thead>
            <tbody>${st(dn + " Kijun", p.kijun)}${st("ostatni " + dd + " dołek", p.dolek)}</tbody></table></div>
            <p class="mut male">RR = (cel − wejście) ÷ (wejście − stop). Stop = poziom minus bufor ${M.num(ICHI.BUFOR_ATR, 1)} × ATR(14) ${inw ? "tygodniowe" : "dzienne"} (${cena(p.atr)}) — nasz próg, żeby zwykły ruch ${inw ? "tygodniowy" : "dzienny"} go nie wybijał. Ciasny stop daje wysokie RR, ale częściej go wybija zwykły ruch ${inw ? "tygodniowy" : "dzienny"} — przy 10RR trafia mniejszość transakcji, zarabiają nieliczne trafione. Analiza techniczna, informacyjnie; nie porada.</p></div>`;
    }
    function rownowaga(an) {
        const o = an.odczyt, J = JEDN[an.okres][3];
        const wiersz = (st, t, op) => `<div class="ichi-w"><span class="ik ${st}" aria-hidden="true">${st === "dobry" ? "↑" : st === "zly" ? "↓" : st === "uwaga" ? "~" : "–"}</span><span><b>${t}</b><small class="mut">${op}</small></span></div>`;
        const r = [];
        r.push(o.chmura ? wiersz(o.chmura === "nad" ? "dobry" : o.chmura === "pod" ? "zly" : "uwaga", `Kurs ${o.chmura === "nad" ? "nad chmurą" : o.chmura === "pod" ? "pod chmurą" : "w chmurze"}`,
            `chmura dziś ${cena(o.chmuraDol)} – ${cena(o.chmuraGora)}; w chmurze = równowaga, brak trendu`) : wiersz("brak", "Chmura: brak", ""));
        if (o.tk) {
            const p = o.tk.przeciecie;
            r.push(wiersz(o.tk.nad ? "dobry" : "zly", `Tenkan ${o.tk.nad ? "nad" : "pod"} Kijun`, p ? `ostatnie przecięcie ${p.wGore ? "w górę" : "w dół"} ${data(p.x, an.okres)} (${ile(p.okresow, an.okres)} temu)${p.sila ? `, ${p.wzgl === "nad" ? "nad chmurą" : p.wzgl === "pod" ? "pod chmurą" : "w chmurze"} — sygnał ${p.sila}` : ""}` : "brak przecięcia w danych"));
        }
        if (o.kijun) r.push(wiersz(o.kijun.odl >= 0 ? "dobry" : "zly", `Kurs ${M.pct(o.kijun.odl, 1)} od Kijun (${cena(o.kijun.v)})`,
            o.kijun.plaska >= 5 ? `Kijun płaska od ${ile(o.kijun.plaska, an.okres)} — poziom równowagi, do którego kurs często wraca` : `Kijun = środek zakresu z 26 ${J}; daleko od niej = ruch rozciągnięty`));
        if (o.chikou) r.push(wiersz(o.chikou.zmiana >= 0 ? "dobry" : "zly", `Chikou ${o.chikou.wolne === "nad" ? "nad kursem" : o.chikou.wolne === "pod" ? "pod kursem" : "w kursie"} sprzed 26 ${J}`,
            `kurs ${M.pct(o.chikou.zmiana, 0)} wobec 26 ${J} temu${o.chikou.wzgl ? `, ${o.chikou.wzgl === "nad" ? "nad" : o.chikou.wzgl === "pod" ? "pod" : "w"} ówczesnej chmurze` : ""}; „w kursie” = Chikou wśród świec, brak wolnej drogi`));
        if (o.przyszla) r.push(wiersz(o.przyszla === "wzrostowa" ? "dobry" : "zly", `Chmura za 26 ${J} ${o.przyszla}`,
            o.skrety.length ? `skręt chmury (kumo twist): ${o.skrety.map((s) => `${data(s.x, an.okres)} ${s.naWzrost ? "na wzrostową" : "na spadkową"}`).join(", ")} — często okno zmiany` : "bez skrętu chmury w 26 okresach"));
        if (o.sanyaku) r.push(wiersz(o.sanyaku === "kouten" ? "dobry" : "zly", o.sanyaku === "kouten" ? "Sanyaku kouten" : "Sanyaku gyakuten",
            o.sanyaku === "kouten" ? "trzy potwierdzenia naraz: kurs nad chmurą, Tenkan nad Kijun, Chikou nad kursem i chmurą" : "trzy potwierdzenia spadku naraz: kurs pod chmurą, Tenkan pod Kijun, Chikou pod kursem i chmurą"));
        return `<div class="ichi-row">${r.join("")}</div><p>${trendPill(o)} <span class="mut">${o.plus} z 5 sygnałów za wzrostem, ${o.minus} za spadkiem (kurs vs chmura, Tenkan vs Kijun, Chikou, przyszła chmura, kurs vs Kijun; trend = co najmniej 4 zgodne — nasza reguła)</span></p>`;
    }
    /** Tabela, która na telefonie (≤ 760 px) zamienia się w karty: każda komórka ma etykietę kolumny (data-l).
        kol = [{t, kl}] (kl: num / gl = nagłówek karty / szer = cała szerokość / ukryj-tel), wiersze = [{kl, k: [html…]}]. */
    function tabela(kol, wiersze, pusty) {
        if (!wiersze.length) return `<p class="mut">${pusty || "brak"}</p>`;
        const th = kol.map((c) => `<th class="${c.kl || ""}">${c.t}</th>`).join("");
        const tr = wiersze.map((w) => `<tr class="${w.kl || ""}">${w.k.map((h, j) => `<td class="${kol[j].kl || ""}" data-l="${esc(kol[j].t)}">${h}</td>`).join("")}</tr>`).join("");
        return `<div class="tabela-wrap"><table class="ichi-t"><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table></div>`;
    }
    const rodzaj = (p) => p.typ === "H" ? "szczyt" : "dołek";
    function falaHTML(an) {
        const f = an.fala, opis = ICHI.FALE[f.typ], c = an.odczyt.c;
        const D = f.D && f.C && f.D.i > f.C.i ? f.D : null;
        const w = [["A", f.A], ["B", f.B], ["C", f.C], ["D", D]].filter(([, p]) => p).map(([k, p]) => ({
            kl: k === "D" ? "biez" : "",
            k: [`<b>${k}</b> ${rodzaj(p)}${k === "D" ? ' <small class="mut">(bieżący, niepotwierdzony)</small>' : ""}`, data(p.x, an.okres), cena(p.cena), M.pct(c / p.cena - 1, 0)] }));
        return `<p><b>${opis.t}${f.typ === "N" || f.typ === "V" ? (f.gora ? " w górę" : " w dół") : ""}</b> — ${opis.o}.</p>
            ${tabela([{ t: "Punkt", kl: "gl" }, { t: "Data" }, { t: "Cena", kl: "num" }, { t: "Kurs dziś vs punkt", kl: "num" }], w)}
            <p class="mut male">Punkty zwrotne = zygzak na maksimach i minimach: punkt potwierdza ruch powrotny o co najmniej ${M.num(an.prog * 100, 0)}% (3 × typowy zakres świecy, w granicach 8–30% tygodniowo / 5–20% dziennie — nasz próg). Ostatni skrajny punkt bez takiego ruchu powrotnego to D (może się jeszcze przesunąć).</p>`;
    }
    function zasiegiHTML(an) {
        const z = an.zasiegi;
        if (!z) return `<p class="mut">Za mało punktów zwrotnych (potrzeba A, B i C).</p>`;
        const c = an.odczyt.c;
        const w = z.lista.map((x) => ({
            kl: x.osiag || x.nd ? "osiag" : "",
            k: [`<b>${x.k}</b> <small class="mut tel-tylko">${ICHI.ZASIEGI[x.k].split(":")[0]}</small>`, `<span class="mut">${ICHI.ZASIEGI[x.k]}</span>`, ok(x.v) ? cena(x.v) : "–", ok(x.v) ? M.pct(x.v / c - 1, 0) : "–",
                x.nd ? "nie dotyczy — po złej stronie C (korekta głębsza niż ruch)" : !ok(x.v) ? "poniżej zera" : x.osiag ? `osiągnięty ${data(x.osiag.x, an.okres)}` : "jeszcze nie"] }));
        return `<p>Ruch ${z.gora ? "w górę" : "w dół"} z punktu C (${data(an.fala.C.x, an.okres)}, ${cena(an.fala.C.cena)}). Kurs dziś ${cena(c)}.</p>
            ${tabela([{ t: "Zasięg", kl: "gl" }, { t: "Wzór", kl: "ukryj-tel" }, { t: "Cena", kl: "num" }, { t: "Od kursu", kl: "num" }, { t: "Stan" }], w)}
            <p class="mut male">Zasięgi Hosody to poziomy, przy których ruch często się zatrzymuje — nie prognoza. Osiągnięty zasięg przestaje być celem; wtedy kolejny staje się następnym poziomem. Typowo: NT &lt; N ≈ V &lt; E.</p>`;
    }
    function czasHTML(an) {
        const cz = an.czas, okr = an.okres, J = JEDN[okr];
        const kh = (k) => k ? `<b class="kihon">${k}</b>` : "–";
        const od = cz.odcinki.slice(-8).reverse().map((o) => ({ k: [`${rodzaj(o.od)} ${data(o.od.x, okr)} → ${rodzaj(o.do)} ${data(o.do.x, okr)}`, String(o.dl), kh(o.kihon), M.pct(o.do.cena / o.od.cena - 1, 0)] }));
        const dz = cz.odDzis.slice().reverse().map((o) => ({ kl: o.kihon ? "silne" : "", k: [`${rodzaj(o.p)} ${data(o.p.x, okr)}`, String(o.okresow), o.kihon ? `${kh(o.kihon)} — teraz okno zmiany` : "–"] }));
        const ok_ = cz.okna.map((w) => ({ kl: w.sila >= 3 ? "silne" : "",
            k: [data(w.x, okr), ile(w.za, okr), `<span class="sila">${"●".repeat(Math.min(3, w.sila))}</span> ${w.sila}`,
                `<span class="mut">${w.zrodla.map((z) => (z.rodzaj === "kihon" ? "Kihon " : "Taito: ") + esc(z.zr)).join("; ")}</span>`] }));
        return `<h3>Długości ruchów między punktami zwrotnymi <small class="mut">(od najnowszego)</small></h3>
            ${tabela([{ t: "Ruch", kl: "gl" }, { t: `Długość (${J[3]})`, kl: "num" }, { t: "Liczba Kihon" }, { t: "Zmiana", kl: "num" }], od)}
            <h3>Od ostatnich punktów do dziś</h3>
            ${tabela([{ t: "Punkt", kl: "gl" }, { t: `${J[3]} temu`, kl: "num" }, { t: "Liczba Kihon" }], dz)}
            <h3>Okna czasu w ciągu 26 ${J[2]}</h3>
            ${tabela([{ t: "Data", kl: "gl" }, { t: "Za", kl: "num" }, { t: "Siła" }, { t: "Źródła", kl: "szer" }], ok_, "Brak okien w horyzoncie.")}
            <p class="mut male">Liczby Kihon (9, 17, 26, 33, 42, 51, 65, 76 …) — Hosoda zauważył, że zmiany kierunku często wypadają po tylu okresach od punktu zwrotnego (±1). Taito = równe czasy: kolejny ruch trwa tyle co poprzedni. Okna z kilku źródeł w odstępie do 2 okresów łączymy — więcej źródeł = silniejsze okno. Okno to czas, w którym warto patrzeć na wykres, nie kierunek zmiany.</p>`;
    }

    // ---------- strona ----------
    function rysuj() {
        const an = A[ST.okres];
        const sekcje = $("ichi-tresc");
        $("ichi-pods").innerHTML = podsumowanie();
        $("ichi-tryb").innerHTML = [["i", "Inwestorsko (miesiąc → tydzień)"], ["k", "Krótko (tydzień → dzień)"]].map(([k, t]) => `<button type="button" data-tryb="${k}" class="${ST.tryb === k ? "akt" : ""}">${t}</button>`).join("");
        $("ichi-okresy").innerHTML = TABY[ST.tryb].map(([o, t]) => `<button type="button" data-okres="${o}" class="${o === ST.okres ? "akt" : ""}">${t}</button>`).join("");
        if (!an) { sekcje.innerHTML = `<section class="karta"><p class="mut">Za mało danych dla tego interwału.</p></section>`; $("ichi-wyk").innerHTML = ""; $("ichi-zakres").innerHTML = ""; return; }
        $("ichi-zakres").innerHTML = ZAKRESY[ST.okres].map(([t, v]) => `<button type="button" data-zakres="${v}" class="${(ST.zakres[ST.okres] || 0) === v ? "akt" : ""}">${t}</button>`).join("");
        const g = wykres(an);
        $("ichi-wyk").innerHTML = g.svg + '<div id="ichi-dymek" class="ichi-dymek" hidden></div>';
        $("ichi-log").hidden = !g.log;
        dymek(an, g);
        const J = NAZWA[ST.okres];
        const ost = an.sw[an.sw.length - 1].x, niepelna = ST.okres === "m" ? ost.slice(0, 7) === DZIS.slice(0, 7) : ST.okres === "d" ? ost === DZIS : (Date.parse(DZIS) - Date.parse(ost)) / 864e5 < 7;
        $("ichi-uwagi").innerHTML = (an.skoki.length ? `<p class="blad">Uwaga: kurs zmienił się ${an.skoki.map((k) => `${k.r > 1 ? "×" + M.num(k.r, 0) : "÷" + M.num(1 / k.r, 0)} (${data(k.x, an.okres)})`).join(", ")} z jednej świecy na drugą — zwykle to split, którego Yahoo nie uwzględnił. Linie, fale i zasięgi z tego okresu są błędne.</p>` : "")
            + (niepelna ? `<p class="mut male">Ostatnia świeca (${data(ost, an.okres)}) jest niepełna — ${ST.okres === "m" ? "miesiąc" : ST.okres === "d" ? "sesja" : "tydzień"} jeszcze trwa; bieżący punkt D i dzisiejsze linie mogą się zmienić.</p>` : "");
        sekcje.innerHTML = `<section class="karta"><h2>Stan równowagi — ${J}</h2>${rownowaga(an)}</section>
            <div class="ichi-2"><section class="karta"><h2>Fala</h2>${falaHTML(an)}</section>
            ${wyzszy(ST.okres)
        ? `<section class="karta"><h2>Cele — zasięgi ${ST.okres === "t" ? "miesięczne" : "tygodniowe"}</h2>${wyzszy(ST.okres).an ? zasiegiHTML(wyzszy(ST.okres).an) : '<p class="mut">Brak analizy wyższego interwału.</p>'}<p class="mut male">Na wykresie ${ST.okres === "t" ? "tygodniowym" : "dziennym"} cele to zasięgi z fali ${ST.okres === "t" ? "MIESIĘCZNEJ" : "TYGODNIOWEJ"} (oznaczone „${wyzszy(ST.okres).l}”); fala tego interwału służy do wejścia i stopu.</p></section>`
        : `<section class="karta"><h2>Zasięgi cenowe</h2>${zasiegiHTML(an)}</section>`}</div>
            <section class="karta"><h2>Analiza czasu</h2>${czasHTML(an)}</section>`;
    }

    function start() {
        if (!T) { $("ichi-blad").hidden = false; $("ichi-blad").textContent = "Brak symbolu spółki w adresie (?t=…)."; return; }
        const karta = GPW ? `data/gpw/spolki/${T}.json` : `data/spolki/${T}.json`, plik = GPW ? `data/gpw/ichimoku/${T}.json` : `data/ichimoku/${T}.json`;
        const json = (u) => fetch(u, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null);
        $("ichi-karta").href = `spolka.html?t=${encodeURIComponent(T)}&r=${GPW ? "gpw" : "usa"}`;
        Promise.all([json(karta), json(plik)]).then(([k, f]) => {
            K = k || {};
            document.title = `Ichimoku ${T} · Fundamenta`;
            $("ichi-nazwa").textContent = (K.n ? K.n + " · " : "") + T;
            let sw = f && f.w ? ICHI.dekoduj(f.w) : [], sm = f && f.m ? ICHI.dekoduj(f.m) : [];
            const sd = f && f.dz ? ICHI.dekoduj(f.dz) : [];
            if (sw.length) ZRODLO = `Świece z Yahoo Finance (otwarcie, maksimum, minimum, zamknięcie; ceny skorygowane o splity, bez korekty o dywidendy), pobrane ${esc(f.pobrano || "")}.`;
            else if (K.ceny && K.ceny.c) {
                sw = ICHI.zZamkniec(K.ceny.d, K.ceny.c);
                ZRODLO = "Brak pliku świec dla tej spółki — przybliżenie z tygodniowych zamknięć karty (maksimum / minimum = większe / mniejsze z dwóch kolejnych zamknięć).";
            }
            if (!sm.length && sw.length) sm = ICHI.miesieczne(sw);
            if (!sw.length) { $("ichi-blad").hidden = false; $("ichi-blad").textContent = `Brak notowań dla ${T}.`; return; }
            $("ichi-zrodlo").innerHTML = ZRODLO;
            A = { d: sd.length ? ICHI.analiza(sd, "d") : null, t: ICHI.analiza(sw, "t"), m: ICHI.analiza(sm, "m") };
            if (!A[ST.okres]) ST.okres = A.t ? "t" : "m";
            if (ST.tryb === "i" && !A.m && A.t) { ST.tryb = "k"; ST.okres = "t"; }
            $("ichi-chm").checked = !!ST.chmura;
            rysuj();
        });
        document.addEventListener("click", (e) => {
            const o = e.target.closest("[data-okres]"), z = e.target.closest("[data-zakres]");
            const tr = e.target.closest("[data-tryb]");
            if (tr) { ST.tryb = tr.dataset.tryb; if (!TABY[ST.tryb].some(([x]) => x === ST.okres)) ST.okres = TABY[ST.tryb][0][0]; save({ tryb: ST.tryb, okres: ST.okres }); rysuj(); }
            if (o) { ST.okres = o.dataset.okres; save({ okres: ST.okres }); rysuj(); }
            if (z) { ST.zakres = { ...ST.zakres, [ST.okres]: +z.dataset.zakres }; save({ zakres: ST.zakres }); rysuj(); }
        });
        $("ichi-chm").addEventListener("change", (e) => { ST.chmura = e.target.checked; save({ chmura: ST.chmura }); rysuj(); });
        let t0 = null;
        window.addEventListener("resize", () => { window.clearTimeout(t0); t0 = window.setTimeout(() => A[ST.okres] && rysuj(), 200); });
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
