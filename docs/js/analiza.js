// Karta spółki: metoda „historia + przyszłość” krok po kroku, z wykresem lub listą kontrolną przy każdym kroku.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, num, kwota, cena, pill, STATUS, WERDYKT, WYCENA, SPRZEDAZ, ok } = M;
    const params = new URLSearchParams(location.search), T = params.get("t"), RYNEK = (params.get("r") || "").toLowerCase() === "gpw" ? "GPW" : "USA";
    const KEY = "fundamenta_analiza_v1", KEY_PF = "fundamenta_portfel", KEY_OBS = "fundamenta_obserwowane_v3";
    const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
    const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* tryb prywatny */ } };
    const ID = RYNEK + ":" + T;
    const moje = () => {
        const my = Object.assign({ t: {}, r: {}, d: {}, rd: {}, notatki: "", wycena: {} }, load(KEY, {})[ID]);
        Object.keys(my.t).forEach((k) => { if (my.t[k] && !my.d[k]) my.d[k] = "ja"; });       // dawne zaznaczenia = decyzje użytkownika
        // grudzień 2026: „tak” nie przyjmuje się już samo — dawne automatyczne „tak” wracają do kafelków „Do Twojej decyzji”
        AI.PYT_AI.forEach(([k]) => { if (my.d[k] === "auto" && my.t[k]) { delete my.d[k]; my.t[k] = false; } });
        return my;
    };
    const zapiszMoje = (zm) => { const all = load(KEY, {}); all[ID] = Object.assign(moje(), zm); save(KEY, all); };
    $("wroc").href = $("nav-skaner").href = "index.html?r=" + RYNEK.toLowerCase();
    if (!T) { $("blad").hidden = false; $("blad").textContent = "Brak symbolu spółki w adresie."; return; }

    let K, O, WAL, IX = {};
    const rokEt = (d) => d ? d.slice(0, 4) : "";
    const mies = (d) => d ? d.slice(5, 7) + "." + d.slice(0, 4) : "";
    const ikona = (s) => (STATUS[s] || STATUS.brak);
    const kwartal = () => { const q = ((K.hist || {}).q || []).map((r) => r[0]).filter(Boolean).sort(); return q.length ? q[q.length - 1] : null; };
    // „do odświeżenia” po nowym kwartale tylko dla spółek z krótkiej listy i z portfela (audyt, grudzień 2026)
    const wPortfelu = () => (load(KEY_PF, { pozycje: [] }).pozycje || []).some((p) => p.t === T && (p.market || "USA") === RYNEK);
    const jkPola = () => O.jakosc ? { jk: SILNIK.JAKOSC_FILARY.map((f) => O.jakosc.filary[f]), jp: O.jakosc.wynik, jf: O.jakosc.flagi, oz: O.zwrot ? O.zwrot.er : null } : {};   // USA: ocena jakości do krótkiej listy i punktów
    const naKrotkiej = () => { const w = stanWyceny().wynik; return M.naKrotkiej({ ...jkPola(), wd: O.werdykt, wr: O.lata.map((x) => x.przychody), h: O.historia.map((c) => c.s), et: w ? w.etykieta : null, sp: O.sygnaly }); };
    const stanMiekki = () => AI.stan(moje(), kwartal(), wPortfelu() || naKrotkiej());
    // wspólna analiza AI: odpowiedź z pytaniami o pozycję („decyzja” — prompt z zakładki Analiza) trafia też do zakładki Analiza
    const KEY_PRZ = "fundamenta_przeglad_v1";
    function doPrzegladu(tekst, model) {
        const z = AI.znajdzJSON(tekst);
        if (!z || !("decyzja" in z.dane)) return;
        const all = load(KEY_PRZ, {}), m = String(model || z.dane.model || "model").trim(), w = all[ID] || (all[ID] = { odp: [] });
        w.odp = (w.odp || []).filter((o) => o.model !== m).concat([{ model: m, data: new Date().toISOString().slice(0, 10), kw: kwartal() || "", ai: tekst }]);
        save(KEY_PRZ, all);
    }
    function zPrzegladuUsun(model) {
        const all = load(KEY_PRZ, {});
        if (all[ID] && all[ID].odp) { all[ID].odp = all[ID].odp.filter((o) => o.model !== model); save(KEY_PRZ, all); }
    }
    const ryzykaNag = () => { const e = $("ryzyka-nag"); if (e) e.innerHTML = AI.znacznikRyzyk(AI.ryzykaWpisu(moje()), esc); zpOdswiez(); };
    const zpOdswiez = () => bokOdswiez();

    function check(c, wartoscHTML, opis, slownik, dodatek) {
        const s = (slownik || STATUS)[c.s] || STATUS.brak;
        // objaśnienie pod warunkiem: przy problemie (nie / częściowo / brak) widoczne od razu, przy spełnionym zwinięte — klik w wiersz albo ⓘ
        // (użytkownik, grudzień 2026: „straszne długie bloki tekstu … nie pozbywając się informacji”)
        const zw = opis && (c.s === "ok" || c.s === "nd");
        return `<div class="check${opis ? " ma-opis" : ""}${zw ? " zw" : ""}"${zw ? ' title="Kliknij, żeby zobaczyć objaśnienie"' : ""}><span class="ik ${s.k}" aria-label="${esc(s.t)}">${s.i}</span>
          <div class="opis">${esc(c.n)}${zw ? ' <span class="ozn-i" aria-hidden="true">ⓘ</span>' : ""}${opis ? `<small>${opis}</small>` : ""}${dodatek || ""}</div><div class="wart">${wartoscHTML ?? ""}</div></div>`;
    }
    // przypis zwinięty: progi, źródła liczb, uwagi — tekst zostaje, tylko pod kliknięciem
    const przyp = (tytul, html) => `<details class="przyp"><summary>ⓘ ${tytul}</summary><div>${html}</div></details>`;
    // zasada z książki: pierwsze zdanie w jednej linii, pełny tekst po rozwinięciu
    // „<b>Zasada (literatura):</b>” — zasada spoza książki (USA: model jakości i wycena) — bez etykiety „z książki”
    function zasadaHTML(z) {
        const lit = /^\s*<b>Zasada \(literatura\):<\/b>/.test(z);
        z = z.replace(/^\s*<b>Zasada \(literatura\):<\/b>/, "<b>Zasada:</b>");
        const txt = z.replace(/<[^>]+>/g, "").replace(/^\s*Zasada:\s*/, ""), m = txt.match(/^.+?\.(?=\s|$)/);
        let lead = m ? m[0] : txt;
        if (lead.length > 170) lead = lead.slice(0, 160).replace(/\s+\S*$/, "");
        return `<details class="zasada"><summary><b>${lit ? "📐 Zasada (literatura):" : "📖 Zasada z książki:"}</b> <span class="lead">${lead}${lead.length < txt.length ? " …" : ""}</span></summary><div>${z.replace(/^\s*<b>Zasada:<\/b>\s*/, "")}</div></details>`;
    }
    // krok = zwijany blok (użytkownik, grudzień 2026: „uprościć kartę bez pozbywania się danych … tylko istotne rzeczy do decyzji”):
    // nagłówek zawsze widoczny z jedną linią wyniku (op.wynik), treść otwarta tylko, gdy krok wymaga uwagi (nie / częściowo / brak) albo op.otwarty;
    // reszta pod kliknięciem — nic nie znika. „Pokaż wszystko” w panelu rozwija wszystkie kroki.
    const krok = (nr, id, tytul, status, zasada, tresc, slownik, op = {}) => {
        const otw = op.otwarty !== undefined ? op.otwarty : ["nie", "czesc", "brak"].includes(status);
        return `<section class="karta krok" id="${id}"><details class="krok-d"${otw ? " open" : ""} data-dom="${otw ? 1 : 0}">
        <summary class="krok-nag"><span class="nr">${nr}</span><span class="krok-t"><h2>${esc(tytul)}</h2>${op.wynik ? `<span class="krok-wynik"${op.idWyniku ? ` id="${op.idWyniku}"` : ""}>${op.wynik}</span>` : ""}</span>${status ? pill(slownik || STATUS, status) : ""}<span class="krok-strz" aria-hidden="true"></span></summary>
        <div class="krok-tresc">${zasada ? zasadaHTML(zasada) : ""}${tresc}</div></details></section>`;
    };
    const krokZ = (op) => (nr, id, tytul, status, zasada, tresc, slownik) => krok(nr, id, tytul, status, zasada, tresc, slownik, op);
    const zbiorczy = (lista) => lista.includes("nie") ? "nie" : lista.includes("czesc") ? "czesc" : lista.every((s) => s === "brak") ? "brak" : lista.includes("brak") ? "czesc" : "ok";

    // ---------- USA: ocena jakości (metoda.jakosc) — przegląd + 6 filarów zamiast kroków 1–3 z książki ----------
    const USA_JK = () => RYNEK === "USA" && !!O.jakosc;
    // czerwone flagi nie odcinają — rozstrzyga je AI (wyjaśnienie flag w prompcie); „potwierdzona” = AI oceniło „groźne”
    const FLAGA_ST = { potwierdzona: ["nie", "potwierdzona przez AI"], wyjasniona: ["ok", "wyjaśniona przez AI"], sprawdz: ["czesc", "AI: do sprawdzenia"], czeka: ["czesc", "czeka na wyjaśnienie AI"] };
    const flagiSt = () => USA_JK() ? AI.flagiJakosci(aiDane(), O.jakosc.flagi) : {};
    const flagiPotw = () => Object.entries(flagiSt()).filter(([, s]) => s === "potwierdzona").map(([f]) => f);
    const FIL_NR = { rentownosc: "A", trwalosc: "B", wzrost: "C", zyski: "D", bezpieczenstwo: "E", alokacja: "F" };
    const klasaP = (p) => !ok(p) ? "brak" : p >= 70 ? "ok" : p >= 40 ? "czesc" : "nie";
    const pasekP = (p) => `<div class="miernik" role="img" aria-label="percentyl ${ok(p) ? Math.round(p) : "brak"}"><i style="width:${ok(p) ? Math.max(2, p) : 0}%;background:${{ ok: "var(--dobry)", czesc: "#e0a526", nie: "var(--strata)" }[klasaP(p)] || "var(--os)"}"></i><span class="prog" style="left:70%"></span></div>`;
    function krokJakosc() {
        const J = O.jakosc;
        if (!J) return "";
        const fin = J.grupa === "fin";
        const filary = Object.entries(M.JAKOSC_FILARY).filter(([f]) => !(fin && f === "zyski")).map(([f, d]) => {
            const p = J.filary[f];
            return `<a class="filar-w" href="#kj_${f}"><span class="nr ${ikona(klasaP(p)).k}">${FIL_NR[f]}</span><span class="filar-n">${esc(d.n)}</span><span class="filar-p">${pasekP(p)}</span><b>${ok(p) ? num(p, 0) : "–"}</b></a>`;
        }).join("");
        const fs = flagiSt();
        const WAR = { roic: fin ? "ROE ≥ 10 % (3 lata)" : "ROIC ≥ 8 % — ponad koszt kapitału (3 lata)", stale: `${fin ? "ROE > 10 %" : "ROIC > 8 %"} w ≥ ${num(SILNIK.JAKOSC_STALE * 100, 0)} % lat (do 10) — trwała zdolność zarabiania`,
            wzrost: `${fin ? "Zysk" : "Zysk operacyjny"} i przychody na akcję rosną (5 lat)` };
        const ZN = { ok: ["plus", "✓"], nie: ["minus", "✗"], brak: ["mut", "–"] };
        const warunki = `<ul class="male">${Object.entries(WAR).map(([k, t]) => { const z = ZN[(J.war || {})[k]] || ZN.brak; return `<li><b class="${z[0]}">${z[1]}</b> ${esc(t)}</li>`; }).join("")}</ul>`;
        const flagi = J.flagi.length ? `<div class="uwagi"><b>⚑ Czerwone flagi</b> — nie odcinają spółki; wyjaśnia je AI (prompt na górze karty). Potwierdzona = spółka odpada z krótkiej listy.<ul>${J.flagi.map((f) => `<li>${esc(M.JAKOSC_FLAGI[f] || f)} — <b class="${{ nie: "minus", ok: "plus" }[FLAGA_ST[fs[f]][0]] || ""}">${FLAGA_ST[fs[f]][1]}</b></li>`).join("")}</ul></div>`
            : '<p class="male plus">✓ Brak czerwonych flag.</p>';
        return krokZ({ wynik: `${ok(J.wynik) ? num(J.wynik, 0) : "–"} / 100${J.flagi.length ? " · ⚑ " + J.flagi.length : ""}`, otwarty: true })("J", "kjak", "Jakość spółki", M.jakoscKlasa(J.wynik) === "ok" && O.werdykt !== "spelnia" ? "czesc" : M.jakoscKlasa(J.wynik), "",
            `<p class="mut male">Percentyl w USA (100 = najlepsza)${fin ? " · model dla spółek finansowych" : ""}. Jakościowa: ≥ ${SILNIK.JAKOSC_SPELNIA} i trzy warunki poniżej.${O.werdykt === "spelnia" ? ` Typ: ${SILNIK.typUsa((O.skaner || []).map((c) => c.s))}.` : ""}</p>
             <div class="filary-lista">${filary}</div>${warunki}${flagi}${uzupHTML()}
             ${przyp("Źródła", Object.values(M.JAKOSC_FILARY).map((d) => `<b>${esc(d.n)}</b>: ${esc(d.z)}`).join("<br>")
                + "<br><b>Jakościowe ETF-y</b>: S&P 500 Quality (SPHQ: ROE, memoriał, dźwignia) i MSCI Quality (QUAL: ROE, dług ÷ kapitał, zmienność zysku) — wszystkie ich miary są w modelu.")}`);
    }
    function wykresFilaru(f, L, et, fin) {
        const xt = L.map((_, i) => i), fp = (x) => pct(x, 0, false), fk = (x) => kwota(x, WAL, 0);
        const lin = (serie, tytul, poziomy) => WY.linia({ x: et, xTicks: xt, serie, fmt: fp, tytul, wys: 220, poziomy });
        const s = (k, kolor, nazwa, przer) => ({ v: L.map((r) => ok(r[k]) ? r[k] : null), kolor, nazwa, przer });
        if (f === "rentownosc") return fin ? lin([s("roe", "var(--s1)", "ROE"), s("roa", "var(--s2)", "ROA", true)], "ROE i ROA", [{ v: 0.10, nazwa: "10 %" }])
            : lin([s("roic", "var(--s1)", "ROIC")], "ROIC vs koszt kapitału", [{ v: 0.08, nazwa: "8 %" }]);
        if (f === "trwalosc") return fin ? "" : lin([{ v: L.map((r) => ok(r.gm) ? r.gm : null), kolor: "var(--s1)", nazwa: "marża brutto" },
            { v: L.map((r) => ok(r.ebit) && r.rev > 0 ? r.ebit / r.rev : null), kolor: "var(--s2)", nazwa: "marża operacyjna", przer: true }], "Marże w czasie (stabilność = siła cenowa)");
        if (f === "wzrost") return WY.slupki({ etykiety: et, wartosci: L.map((r) => r.akcje ? r.rev / r.akcje : null), kolor: "var(--s1)", fmt: (x) => cena(x, WAL), podpis: [0, L.length - 1], tytul: "Przychody na akcję" });
        if (f === "zyski") return WY.linia({ x: et, xTicks: xt, serie: [s("ocf", "var(--s1)", "CFO"), s("ni", "var(--s2)", "zysk netto", true)], fmt: fk, tytul: "Gotówka z działalności (CFO) vs zysk netto", wys: 220 });
        if (f === "bezpieczenstwo") return fin ? lin([{ v: L.map((r) => ok(r.eq) && r.assets ? r.eq / r.assets : null), kolor: "var(--s1)", nazwa: "kapitał ÷ aktywa" }], "Bufor kapitałowy", [{ v: 0.08, nazwa: "8 %" }])
            : WY.slupki({ etykiety: et, wartosci: L.map((r) => ok(r.dlug) ? r.dlug - (r.cash || 0) : null), kolor: "var(--s2)", fmt: fk, podpis: [0, L.length - 1], tytul: "Dług netto (ujemny = gotówka netto)" });
        if (f === "alokacja") return WY.slupki({ etykiety: et, wartosci: L.map((r) => r.akcje), kolor: "var(--s1)", fmt: (x) => num(x / 1e6, 0) + " mln", podpis: [0, L.length - 1], tytul: "Liczba akcji" });
        return "";
    }
    function krokFilar(f) {
        const J = O.jakosc, d = M.JAKOSC_FILARY[f], fin = J.grupa === "fin";
        const wsk = J.wsk.filter((w) => w.f === f);
        if (!wsk.length) return "";
        const L = SILNIK.lataJakosci(K).slice(-10), et = L.map((r) => rokEt(r.rok));
        const info = new Set(SILNIK.JAKOSC_WSK[J.grupa].filter(([, , kier]) => kier === 0).map(([k]) => k));
        const rows = wsk.map((w) => {
            const s = info.has(w.k) ? "nd" : !ok(w.v) ? "brak" : klasaP(w.p);
            const opis = info.has(w.k) ? "informacja, bez punktów" : !ok(w.v) ? "brak danych" : ok(w.p) ? `percentyl ${num(w.p, 0)} w USA` : "za mało spółek do porównania";
            return check({ s, n: (M.JAKOSC_WSK[w.k] || {}).n || w.k }, M.jakoscWart(w.k, w.v), opis, null, ok(w.p) ? pasekP(w.p) : "");
        }).join("");
        const p = J.filary[f];
        return krokZ({ wynik: `${ok(p) ? num(p, 0) : "–"} / 100 · ${wsk.filter((w) => ok(w.v)).length} z ${wsk.length} wskaźników` })(FIL_NR[f], "kj_" + f, d.n, klasaP(p), "",
            (L.length >= 3 ? wykresFilaru(f, L, et, fin) : "") + rows + przyp("Źródła", esc(d.z)));
    }
    const krokiJakosci = () => Object.keys(M.JAKOSC_FILARY).map(krokFilar).join("");

    // ---------- 1. Skaner ----------
    function krok1() {
        const p = O.progi;
        const progi = { przychody: p.przychody, ebit: p.ebit, kapitalizacja: p.kapitalizacja, wyplaty: p.lata_wyplat };
        const rows = O.skaner.map((c) => {
            const prog = progi[c.k], v = c.v;
            const fmt = c.k === "kapitalizacja" ? (x) => kwota(x, WAL) : c.k === "wyplaty" ? (x) => x == null ? "–" : x + " lat" : (x) => pct(x);
            const max = Math.max(prog * 2, ok(v) ? v : 0) || 1;
            const szer = ok(v) ? Math.max(0, Math.min(100, v / max * 100)) : 0;
            const kol = c.s === "ok" ? "var(--dobry)" : c.s === "nie" ? "var(--strata)" : "var(--os)";
            const miernik = `<div class="miernik" role="img" aria-label="wartość ${esc(fmt(v))}, próg ${esc(fmt(prog))}"><i style="width:${szer}%;background:${kol}"></i><span class="prog" style="left:${prog / max * 100}%"></span></div>`;
            return check(c, fmt(v), `próg ≥ ${esc(fmt(prog))}${c.o ? " · " + esc(c.o) : ""}`, null, miernik) + mikroHTML(c);
        }).join("");
        const st = O.skaner_ok === 4 ? "ok" : O.skaner_ok === 3 ? "czesc" : "nie";
        const sk0 = (O.skaner[0] || {}).v, sk1 = (O.skaner[1] || {}).v;
        return krokZ({ wynik: `${O.skaner_ok} z 4 · przychody na akcję ${pct(sk0)} · EBIT na akcję ${pct(sk1)} rocznie (5 lat)` })(1, "k1", "Skaner — cztery warunki wstępne", st,
            `<b>Zasada:</b> przychody i EBIT na akcję rosną ≥ ${pct(p.przychody, 0, false)} rocznie przez 5 lat, spółka ma kapitalizację${RYNEK === "USA" ? ". W USA wypłaty są tylko informacją — werdykt opiera się na jakości (sekcja J), a nie na dywidendzie." : " i wypłaca dywidendę."}`,
            rows + uzupHTML() + `<p class="mut male" style="margin-top:10px">Spełnione: <b>${O.skaner_ok} z 4</b>.</p>` + przyp("Skaner to tylko punkt zaczepienia", "Lista zmienia się w czasie i może zawierać spółki z chwilowo dobrymi warunkami (np. banki przy wysokich stopach)."));
    }

    // ---------- 2. Historia wyników ----------
    function krok2() {
        const L = O.lata, et = L.map((r) => rokEt(r.rok));
        const nieGrudzien = L.length && L[L.length - 1].rok.slice(5) !== "12-31";
        const fmt = (x, os) => kwota(x, WAL, os ? 0 : 1);
        const podpis = [0, L.length - 1];
        const wykR = WY.slupki({ etykiety: et, wartosci: L.map((r) => r.przychody), kolor: "var(--s1)", fmt, podpis, tytul: "Przychody ze sprzedaży" });
        const wykE = WY.slupki({ etykiety: et, wartosci: L.map((r) => r.ebit), kolor: "var(--s2)", fmt, podpis, tytul: "Zysk operacyjny (EBIT)" });
        const marze = L.map((r) => ok(r.marza) ? r.marza : null);
        const wykM = WY.linia({ x: et, serie: [{ v: marze, kolor: "var(--s2)", nazwa: "marża operacyjna" }], fmt: (x) => pct(x, 1, false), tytul: "Marża operacyjna", wys: 200, szer: 1100, xTicks: L.map((_, i) => i) });
        const [rr, re, dz] = O.historia;
        const wz = (c) => Array.isArray(c.v) && c.v[1] ? `${c.v[0]} z ${c.v[1]} lat` : "–";
        const tab = `<details class="tabela"><summary>Tabela danych rocznych</summary><div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Rok obrotowy</th><th class="n">Przychody</th><th class="n">r/r</th><th class="n">EBIT</th><th class="n">r/r</th><th class="n">Marża EBIT</th><th class="n">Zysk netto</th></tr></thead><tbody>${L.map((r, i) => {
            const p = L[i - 1], d = (a, b) => p && ok(a) && ok(b) && b > 0 ? a / b - 1 : null, k = (x) => x == null ? "" : x >= 0 ? "plus" : "minus";
            const dr = d(r.przychody, p && p.przychody), de = d(r.ebit, p && p.ebit);
            return `<tr><td>${esc(r.rok)}</td><td class="n">${kwota(r.przychody, WAL)}</td><td class="n ${k(dr)}">${pct(dr)}</td><td class="n">${kwota(r.ebit, WAL)}</td><td class="n ${k(de)}">${pct(de)}</td><td class="n">${pct(r.marza, 1, false)}</td><td class="n">${kwota(r.zysk, WAL)}</td></tr>`;
        }).join("")}</tbody></table></div></details>`;
        const m0 = dz.v && dz.v[0], m1 = dz.v && dz.v[1];
        return krokZ({ wynik: `przychody w górę ${wz(rr)} · EBIT ${wz(re)}${ok(m0) && ok(m1) ? ` · marża operacyjna ${pct(m0, 1, false)} → ${pct(m1, 1, false)}` : ""}` })(2, "k2", "Historia wyników — przychody i zysk operacyjny", zbiorczy([rr.s, re.s, dz.s]),
            `<b>Zasada:</b> przychody i EBIT rosną rok po roku, najlepiej EBIT szybciej (dźwignia operacyjna). Liczy się trend, nie cena.`,
            `<div class="dwa"><div class="wyk-box"><h3>Przychody ze sprzedaży</h3><p class="mut">lata obrotowe${nieGrudzien ? " (rok obrotowy kończy się " + esc(L[L.length - 1].rok.slice(8, 10) + "." + L[L.length - 1].rok.slice(5, 7)) + ")" : ""}</p>${wykR}</div>
             <div class="wyk-box"><h3>Zysk operacyjny (EBIT)</h3><p class="mut">strata operacyjna na czerwono</p>${wykE}</div></div>
             ${check(rr, wz(rr), `rok do roku w ostatnich 5 latach · 5 z 5 = idealnie, 4 z 5 = regularnie`)}${mikroHTML(rr)}
             ${check(re, wz(re), (re.o ? esc(re.o) + " · " : "") + "regularny wzrost i brak strat operacyjnych")}${mikroHTML(re)}
             ${check(dz, ok(m0) && ok(m1) ? `${pct(m0, 1, false)} → ${pct(m1, 1, false)}` : "–", "marża operacyjna (EBIT ÷ przychody) teraz vs 5 lat temu")}${mikroHTML(dz)}
             <div class="wyk-box" style="margin-top:12px"><h3>Marża operacyjna</h3><p class="mut">rosnąca linia = przychody rosną szybciej niż koszty</p>${wykM}</div>
             ${tab}`);
    }

    // ---------- 3. Sprawozdania finansowe (rozdział „Jak czytać raporty finansowe”) ----------
    // kolejne kontrole kroku 3 (użytkownik, grudzień 2026: „wszystko jakie są istotne do oceny firmy … która będzie zarabiać jeszcze przez lata i rosnąć … jako punkty”):
    // grupy po sensie ekonomicznym; progi nasze (książka ich nie podaje), każda kontrola to punkt w „Warunki”
    function dalszeKontrole(C) {
        const lata = (c) => Array.isArray(c.v) && c.v[1] ? `${c.v[0]} z ${c.v[1]} lat` : "–";
        const p1 = (c) => ok(c.v) ? pct(c.v, 1, false) : "–";
        const g = (tytul, wiersze) => {
            const h = wiersze.filter(([c]) => c).map(([c, w, op]) => check(c, w(c), (c.o ? esc(c.o) + " · " : "") + op)).join("");
            return h ? `<h3 style="margin-top:16px">${tytul}</h3>${h}` : "";
        };
        return g("Stabilność zysków i rentowność — czy firma zarabia regularnie?", [
            [C.zysk_lata, lata, "w ilu z 5 ostatnich lat zysk netto był dodatni; strata w którymkolwiek roku to sygnał do wyjaśnienia (np. jednorazowe zdarzenie czy cykl)"],
            [C.fcf_lata, lata, "w ilu z 5 lat firma zostawiała po inwestycjach wolną gotówkę"],
            [C.marza_netto, p1, "ile z każdej złotówki przychodów zostaje akcjonariuszom; wysoka i stabilna marża zwykle oznacza przewagę nad konkurencją (nasz próg 10%)"],
            [C.marza_fcf, p1, "ile z przychodów zamienia się w wolną gotówkę; to ona finansuje wzrost, dywidendy i skup (nasz próg 10%)"],
        ]) + g("Jakość zysku i kapitał obrotowy", [
            [C.naleznosci, (c) => ok(c.v) ? `${c.v >= 0 ? "+" : ""}${num(c.v * 100, 1)} pkt proc.` : "–", "gdy należności rosną szybciej niż przychody, część sprzedaży może być „na kredyt” i nie zamieniać się w gotówkę (próg: do +5 pkt proc. rocznie)"],
            [C.sbc, p1, "wynagrodzenie akcjami to prawdziwy koszt (rozwadnia akcjonariuszy), którego nie widać w FCF (próg 5% przychodów)"],
            [C.przejecia, p1, "wzrost z przejęć bywa droższy i mniej trwały niż organiczny; sprawdź w raporcie, czy przejęcia sfinansowano długiem (s. 260)"],
        ]) + g("Zadłużenie — czy firma udźwignie dług?", [
            [C.pokrycie_odsetek, (c) => ok(c.v) ? (c.v >= 50 ? "brak odsetek" : num(c.v, 1) + "×") : "–", "ile razy zysk operacyjny pokrywa odsetki; poniżej 3× spółka jest wrażliwa na gorszy rok lub wyższe stopy"],
            [C.dlug_netto_ebit, (c) => ok(c.v) ? (c.v === 0 ? "gotówka netto" : num(c.v, 1) + " lat") : "–", "po ilu latach zysku operacyjnego spłaciłaby dług po odjęciu gotówki (próg 3 lata, powyżej 5 ryzykowne)"],
            [C.dlug_krotki, p1, "jaka część długu wymaga spłaty lub refinansowania w ciągu roku; wysoki udział to ryzyko przy droższym kredycie"],
            [C.ohlson, (c) => ok(c.v) ? (c.v < 0.001 ? "< 0,1 %" : pct(c.v, 1, false)) : "–", "prawdopodobieństwo bankructwa wg Ohlsona; blisko zera = bezpiecznie, ~50 % = alarm. Bez punktu"],
        ]);
    }
    // marże z lat (użytkownik, grudzień 2026: „wykres marż, czy rosną, czy nie spadają … rosnące przychody i marże + mały dług = dobra spółka”):
    // sama wizualizacja — bez progów i punktów; zmiana liczona od pierwszego do ostatniego roku z danymi
    function marzeHTML(L, et) {
        const m = (k) => L.map((r) => ok(r[k]) && r.przychody > 0 ? r[k] / r.przychody : null);
        const S = [["EBIT (zysk operacyjny)", "ebit", "var(--s1)", false], ["zysk netto", "zysk", "var(--s2)", true], ["wolna gotówka (FCF)", "fcf", "var(--dobry)", false]]
            .map(([n, k, kol, przer]) => ({ n, v: m(k), kolor: kol, przer })).filter((x) => x.v.filter(ok).length >= 3);
        if (!S.length) return "";
        const zmiana = (v) => { const a = v.findIndex(ok), b = v.length - 1 - [...v].reverse().findIndex(ok); return b > a ? [v[a], v[b], v[b] - v[a]] : null; };
        // opis: zmiana od pierwszego do ostatniego roku ORAZ od szczytu — sama zmiana „od–do” myli, gdy marża rosła, a potem kilka lat spada (GOOGL: FCF 16,7 → 18,2 %, szczyt 26 % w 2021)
        const opis = S.map((x) => {
            const z = zmiana(x.v);
            if (!z) return "";
            const pp = z[2] * 100, znak = Math.abs(pp) < 1 ? "stabilna" : pp > 0 ? "rośnie" : "spada";
            const ost = x.v.length - 1 - [...x.v].reverse().findIndex(ok);
            let szczyt = -1;
            x.v.forEach((v, i) => { if (ok(v) && (szczyt < 0 || v > x.v[szczyt])) szczyt = i; });
            const odSzczytu = (x.v[ost] - x.v[szczyt]) * 100;
            const spadaOdSzczytu = szczyt < ost - 1 && odSzczytu < -3;
            const dop = spadaOdSzczytu ? ` · <span class="minus">ale od szczytu ${pct(x.v[szczyt], 1, false)} (${esc(et[szczyt])}) spadła o ${num(-odSzczytu, 1)} pkt proc. — od ${ost - szczyt} lat w dół</span>` : "";
            const klasa = spadaOdSzczytu ? "mut" : pp < -1 ? "minus" : pp > 1 ? "plus" : "mut";
            return `<li><b>${esc(x.n)}</b>: ${pct(z[0], 1, false)} → ${pct(z[1], 1, false)} (${pp >= 0 ? "+" : ""}${num(pp, 1)} pkt proc.) — <span class="${klasa}">${znak} w całym okresie</span>${dop}</li>`;
        }).join("");
        return `<h3 style="margin-top:16px">Marże — czy rosną, czy spadają?</h3>
          <p class="mut male">Rosnące przychody przy stabilnej lub rosnącej marży to najlepszy sygnał. Spadająca marża = wzrost „kupowany”. Tylko wizualizacja.</p>
          <div class="legenda">${S.map((x) => `<span${x.przer ? ' class="przer"' : ""} style="--k:${x.kolor}">${esc(x.n)}</span>`).join("")}</div>
          ${WY.linia({ x: et, xTicks: L.map((_, i) => i), serie: S.map((x) => ({ v: x.v, kolor: x.kolor, nazwa: x.n, przer: x.przer })), fmt: (v) => pct(v, 0, false), wys: 220, tytul: "Marże: EBIT, netto i FCF (% przychodów)" })}
          <ul class="male">${opis}</ul>`;
    }
    function krokFin() {
        const S = O.sprawozdania;
        if (!S) return "";
        const L = S.lata, et = L.map((r) => rokEt(r.rok)), C = Object.fromEntries(S.kontrole.map((c) => [c.k, c]));
        const fmt = (x, os) => kwota(x, WAL, os ? 0 : 1);
        const x = (v, d = 2) => ok(v) ? num(v, d) + "×" : "–";
        // rachunek zysków i strat: kaskada przychody → EBIT → zysk netto
        let rzis = '<p class="mut">Brak danych rachunku zysków i strat.</p>';
        const R = S.rzis;
        if (R && R.przychody > 0) {
            const max = Math.max(R.przychody, R.ebit, R.zysk), poz = (v) => Math.max(0, Math.min(100, v / max * 100));
            const wiersz = (nazwa, od, doo, kol, wart, opis, gruby) => {
                const a = poz(Math.min(od, doo)), b = poz(Math.max(od, doo));
                return `<div class="kaskada-w${gruby ? " gruby" : ""}"><div class="k-naz">${nazwa}<small>${opis}</small></div>
                  <div class="k-tor"><i style="left:${a}%;width:${Math.max(b - a, 0.4)}%;background:${kol}" data-tip="${esc(nazwa + ": " + kwota(wart, WAL))}"></i></div>
                  <div class="k-wart">${kwota(wart, WAL)}<small>${pct(wart / R.przychody, 0, false)} przychodów</small></div></div>`;
            };
            rzis = `<div class="kaskada">
              ${wiersz("Przychody ze sprzedaży", 0, R.przychody, "var(--s1)", R.przychody, "suma wystawionych faktur", true)}
              ${wiersz("− koszty działalności", R.ebit, R.przychody, "var(--os)", -R.koszty, "wytworzenie, sprzedaż, zarząd, pozostałe operacyjne")}
              ${wiersz("= EBIT (zysk operacyjny)", 0, R.ebit, R.ebit >= 0 ? "var(--s2)" : "var(--strata)", R.ebit, "wynik podstawowej działalności", true)}
              ${wiersz("− odsetki, inne finansowe i podatek", R.zysk, R.ebit, "var(--os)", -R.finanse_podatek, R.finanse_podatek < 0 ? "tu na plus — zysk netto wyższy niż EBIT: sprawdź jednorazowe pozycje" : "koszty niezwiązane bezpośrednio z działalnością")}
              ${wiersz("= Zysk netto", 0, R.zysk, R.zysk >= 0 ? "var(--dobry)" : "var(--strata)", R.zysk, "przypada akcjonariuszom (dywidenda lub zatrzymanie w spółce)", true)}
            </div>${przyp(`Rok obrotowy ${esc(R.rok)} · dlaczego EBIT, a nie zysk netto`, "Do śledzenia rozwoju biznesu lepiej nadaje się EBIT niż zysk netto — np. po przejęciu na kredyt odsetki obniżają zysk netto, a EBIT rośnie.")}`;
        }
        const ma = (k) => L.some((r) => ok(r[k]));
        const wykCF = ma("cfo") ? `<div class="legenda"><span style="--k:var(--s1)">przepływy operacyjne (CFO)</span><span class="przer" style="--k:var(--s2)">zysk netto</span></div>`
            + WY.linia({ x: et, xTicks: L.map((_, i) => i), serie: [{ v: L.map((r) => r.cfo), kolor: "var(--s1)", nazwa: "CFO" }, { v: L.map((r) => r.zysk), kolor: "var(--s2)", nazwa: "zysk netto", przer: true }], fmt: (v) => fmt(v, true), wys: 220, tytul: "CFO i zysk netto" })
            : '<p class="mut">Brak rocznych przepływów operacyjnych w danych.</p>';
        const wykFCF = ma("fcf") ? WY.slupki({ etykiety: et, wartosci: L.map((r) => r.fcf), kolor: "var(--s1)", fmt, podpis: [0, L.length - 1], tytul: "Wolne przepływy pieniężne (FCF)" }) : '<p class="mut">Brak danych FCF.</p>';
        // bilans: ostatni rok z danymi bilansowymi
        const B = [...L].reverse().find((r) => ok(r.aktywa) && ok(r.kapital));
        let bilans = '<p class="mut">Brak bilansu w danych rocznych — poniżej wskaźniki z ostatnich danych.</p>';
        if (B && B.aktywa > 0) {
            const proc = (v) => ok(v) && v > 0 ? v / B.aktywa * 100 : 0;
            const got = Math.min(B.gotowka || 0, B.aobr || B.gotowka || 0), nal = Math.min(B.naleznosci || 0, Math.max(0, (B.aobr || 0) - got));
            const reszta = ok(B.aobr) ? Math.max(0, B.aobr - got - nal) : 0, trwaly = Math.max(0, B.aktywa - (ok(B.aobr) ? B.aobr : got));
            const zobKr = Math.min(B.zob_kr || 0, B.zobowiazania || 0), zobDl = Math.max(0, (B.zobowiazania || 0) - zobKr);
            const seg = (v, kol, n) => v > 0 ? `<i style="width:${proc(v)}%;background:${kol}"${kol.startsWith("var(") ? ' class="pelny"' : ""} data-tip="${esc(n + ": " + kwota(v, WAL) + " (" + pct(v / B.aktywa, 0, false) + ")")}"><span${proc(v) < 35 ? ' class="waski"' : ""}>${proc(v) >= 12 ? esc(n) : ""}</span></i>` : "";
            const A = [[trwaly, "var(--s1)", "majątek trwały"], [reszta, "color-mix(in srgb, var(--s1) 60%, var(--karta))", "zapasy i inne obrotowe"],
                [nal, "color-mix(in srgb, var(--s1) 40%, var(--karta))", "należności"], [got, "color-mix(in srgb, var(--s1) 22%, var(--karta))", "gotówka"]];
            const P = [[B.kapital, "var(--dobry)", "kapitał własny"], [zobDl, "color-mix(in srgb, var(--s2) 70%, var(--karta))", "zobowiązania długoterminowe"],
                [zobKr, "color-mix(in srgb, var(--s2) 40%, var(--karta))", "zobowiązania krótkoterminowe"]];
            const leg = (lista) => `<div class="leg-b">${lista.filter(([v]) => v > 0).map(([v, k, n]) => `<span style="--k:${k}">${esc(n)} ${kwota(v, WAL)} · ${pct(v / B.aktywa, 0, false)}</span>`).join("")}</div>`;
            bilans = `<div class="bilans">
              <div><b>Aktywa</b> <small class="mut">co firma posiada · ${kwota(B.aktywa, WAL)}</small>
                <div class="pasek-b">${A.map(([v, k, n]) => seg(v, k, n)).join("")}</div>${leg(A)}</div>
              <div><b>Pasywa</b> <small class="mut">za czyje pieniądze to kupiono</small>
                <div class="pasek-b">${P.map(([v, k, n]) => seg(v, k, n)).join("")}</div>${leg(P)}</div>
            </div><p class="mut male">Bilans na koniec roku ${esc(B.rok)}. Suma aktywów zawsze równa się sumie pasywów.</p>`;
        }
        const [c1, c2, c3, c4, c5, c6, c7] = ["zysk_gotowka", "cfo_rosnie", "fcf", "dlug_kapital", "plynnosc", "wyplaty_fcf", "roce"].map((k) => C[k]);
        // skup + dywidendy z 5 lat vs FCF z 5 lat i zmiana długu: [wypłaty, FCF, zmiana długu]
        const wypl = (c) => {
            const [w, f, d] = Array.isArray(c.v) ? c.v : [];
            return `wypłaty ${kwota(w, WAL)} · FCF ${kwota(f, WAL)}` + (ok(d) ? ` · dług ${d >= 0 ? "+" : ""}${kwota(d, WAL)}` : "");
        };
        const wz = (c) => Array.isArray(c.v) && c.v[1] ? `${c.v[0]} z ${c.v[1]} lat` : "–";
        const tab = `<details class="tabela"><summary>Tabela danych rocznych</summary><div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Rok</th><th class="n">Zysk netto</th><th class="n">CFO</th><th class="n">CapEx</th><th class="n">FCF</th><th class="n">Kapitał własny</th><th class="n">Zobowiązania</th><th class="n">Zob. ÷ kapitał</th><th class="n">Płynność</th></tr></thead><tbody>${L.map((r) =>
            `<tr><td>${esc(r.rok)}</td><td class="n">${kwota(r.zysk, WAL)}</td><td class="n">${kwota(r.cfo, WAL)}</td><td class="n">${kwota(r.capex, WAL)}</td><td class="n ${ok(r.fcf) && r.fcf < 0 ? "minus" : ""}">${kwota(r.fcf, WAL)}</td><td class="n">${kwota(r.kapital, WAL)}</td><td class="n">${kwota(r.zobowiazania, WAL)}</td><td class="n">${x(r.dlug_kapital)}</td><td class="n">${x(r.plynnosc)}</td></tr>`).join("")}</tbody></table></div></details>`;
        const kk = S.kontrole.filter((c) => c.k !== "ohlson"), zle = kk.filter((c) => c.s === "nie");
        return krokZ({ wynik: `${kk.filter((c) => c.s === "ok" || c.s === "nd").length} z ${kk.length} kontroli w normie${zle.length ? ` · na „nie”: ${zle.slice(0, 3).map((c) => esc(c.n.toLowerCase())).join(", ")}${zle.length > 3 ? " …" : ""}` : ""}` })(3, "kfin", "Sprawozdania finansowe — czy liczby potwierdzają historię?", zbiorczy(S.kontrole.map((c) => c.s)),
            `<b>Zasada:</b> raporty potwierdzają lub obalają scenariusz. Zysk netto powinien z czasem mieć pokrycie w gotówce (CFO).`,
            `<h3>Rachunek zysków i strat — z czego zostaje zysk</h3>${rzis}
             <div class="dwa" style="margin-top:14px"><div class="wyk-box"><h3>Gotówka vs zysk</h3><p class="mut">CFO rosnące razem z zyskiem = twarde potwierdzenie rozwoju</p>${wykCF}</div>
               <div class="wyk-box"><h3>FCF = CFO − nakłady inwestycyjne (CapEx)</h3><p class="mut">ile gotówki zostaje po inwestycjach; ujemne na czerwono</p>${wykFCF}</div></div>
             ${check(c1, x(c1.v), (c1.o ? esc(c1.o) + " · " : "") + "CFO ÷ zysk netto; poniżej 1 sprawdź, czy rosną należności od klientów (sprzedaż z odroczoną płatnością)")}
             ${check(c2, wz(c2), (c2.o ? esc(c2.o) + " · " : "") + "rok do roku w ostatnich 5 latach")}
             ${check(c3, kwota(c3.v, WAL), esc(c3.o || "ostatni rok obrotowy"))}
             <details class="zasada" style="margin-top:12px"><summary><b>📖 Przy FCF zadaj sobie dwa pytania</b></summary><div><b>„Czy firma generuje coraz więcej gotówki dzięki swojej działalności?”</b> oraz <b>„Czy poziom inwestycji wystarcza, aby utrzymać konkurencyjność i rozwijać się w przyszłości?”</b> Liczy się nie samo tempo wzrostu FCF, ale skąd się bierze.</div></details>
             ${c6 ? check(c6, wypl(c6), (c6.o ? esc(c6.o) + " · " : "") + "suma skupu akcji i dywidend z 5 lat porównana z sumą FCF z tych lat; gdy wypłaty przewyższają FCF, a dług w tym czasie urósł, skup jest częściowo na kredyt — działa tylko przy tanim długu") : ""}
             <h3 style="margin-top:16px">Bilans — czy firma jest stabilna finansowo?</h3>${bilans}
             ${/^Bufor/.test(c4.n) ? check(c4, ok(c4.v) ? pct(c4.v, 1, false) : "–", esc(c4.o || "") + " · im więcej własnego kapitału na każdą złotówkę aktywów, tym większe straty firma przetrwa")
                : check(c4, x(c4.v), esc(c4.o || "") + " · poniżej 1× bezpiecznie; 2–3× = rozwój mocno finansowany długiem, wrażliwy na stopy procentowe")}
             ${/^Stabilny/.test(c5.n) ? check(c5, ok(c5.v) ? `najgorszy rok ${pct(c5.v, 0)}` : "–", esc(c5.o || ""))
                : check(c5, x(c5.v), "powyżej 1 = firma ma czym spłacić zobowiązania na najbliższe 12 miesięcy (najpewniejsza gotówka, potem należności, na końcu zapasy)")}
             ${c7 ? `<h3 style="margin-top:16px">Zwrot z kapitału</h3>${check(c7, ok(c7.v) ? pct(c7.v, 1, false) : "–", esc(c7.o || "") + " · nasz próg 25% (nie z książki) — punkt w kolumnie „Warunki”, nie filtr krótkiej listy; ROIC i ROE ocenisz sam w kroku 5")}` : ""}
             ${marzeHTML(L, et)}
             ${dalszeKontrole(C)}
             ${przyp("Skąd progi i czy to zmienia werdykt", "Te wskaźniki nie zmieniają werdyktu metody — <b>żaden wskaźnik finansowy nie myśli za inwestora</b>. Progi 2× dla długu i 1 dla płynności są z książki, pozostałe nasze. Każda kontrola daje punkt (✓ 1, ◐ ½); „nie dotyczy” nie liczy się do maksimum (wynik skalowany do 28).")}
             ${tab}`);
    }

    // ---------- 4. Trend kursu ----------
    // ostatni kurs w każdym miesiącu: {klucz "RRRR-MM": [data, kurs]}
    const miesieczne = (d, c) => { const m = new Map(); d.forEach((x, i) => { if (ok(c[i])) m.set(x.slice(0, 7), [x, c[i]]); }); return m; };
    // roczna zmienność krocząca jak w Pythonie: odchylenie standardowe tygodniowych zmian z 26 tygodni × √52
    function zmiennoscSeria(c, okno = 26) {
        const zw = c.map((x, i) => i ? x / c[i - 1] - 1 : null), out = c.map(() => null);
        for (let i = okno; i < c.length; i++) {
            const w = zw.slice(i - okno + 1, i + 1), sr = w.reduce((a, b) => a + b, 0) / okno;
            out[i] = Math.sqrt(w.reduce((a, b) => a + (b - sr) ** 2, 0) / okno) * Math.sqrt(52);
        }
        return out;
    }
    // kurs rośnie mimo słabych fundamentów → pytanie do AI „co widzi rynek” (AI.rozjazd); odpowiedź w kroku 5, nigdy nie zmienia werdyktu
    function kursRozjazdHTML() {
        const rz = AI.rozjazd(O);
        if (!rz) return "";
        const jest = AI.kursy(moje()).length;
        return `<div class="prz-uwaga" style="margin-top:12px"><b>Kurs ${pct(rz.r1, 0)} w 12 miesięcy, a fundamenty słabe</b> — rynek może widzieć coś, czego jeszcze nie ma w sprawozdaniach (nowy produkt, kontrakt, przejęcie), albo to sam sentyment.
          ${jest ? `<a href="#ai-kurs">Co mówi AI →</a>` : "AI jeszcze nie pytano — link do zbiorczego promptu poniżej."}</div>`;
    }
    function kursAIHTML(a, zrodla) {
        const l = (a && a.kurs) || [];
        if (!l.length) return "";
        return `<div class="ai-kurs" id="ai-kurs"><h3>Dlaczego kurs tak rośnie? Co widzi rynek?</h3>
          <p class="mut male">Wyjaśnienie AI — to nie zmienia werdyktu metody. Sam wzrost kursu nie dowodzi, że biznes się poprawił: sprawdź, czy zdarzenia są potwierdzone i czy wyniki je dogonią.</p>
          ${AI.kursKarty(l, esc, zrodla, K.m && K.m.price, null, O.ruch)}</div>`;
    }

    // Twoja strategia momentum (PLAN.md) — OSOBNO od metody z książki (użytkownik, grudzień 2026: „Momentum to moja strategia, nie mieszaj jej
    // do tego”): twarde dane ruchu, sentyment i „co widzi rynek” z AI. Nie zmienia werdyktu, wyceny ani oceny miękkiej.
    function krokMomentum() {
        const my = moje(), rz = AI.rozjazd(O, true), kl = AI.kursy(my), sl = AI.sentymenty(my);
        const linkuj = (x) => String(x).split(/(https?:\/\/[^\s,;)]+)/).map((c, i) => i % 2
            ? `<a href="${esc(c)}" target="_blank" rel="noopener" title="${esc(c)}">${esc(c.replace(/^https?:\/\/(www\.)?/, "").split("/")[0])}</a>` : esc(c)).join("");
        const zrodla = (o) => o && o.zrodla && o.zrodla.length ? `<small class="mut ai-zr">Źródła: ${o.zrodla.map(linkuj).join(" · ")}</small>` : "";
        const ruch = M.ruchHTML(O.ruch), odp = AI.sentymentHTML(sl, esc) + (kl.length ? kursAIHTML({ kurs: kl }, zrodla) : "");
        // USA: kurs jest poza oceną jakości — wykres kursu z indeksem trafia tutaj, obok oceny AI „co widzi rynek”
        const usa = USA_JK(), kd = usa ? kursDane() : null;
        if (!ruch && !rz && !odp && !usa) return '<div id="kmom"></div>';
        const k = (O.kurs || {});
        return `<section class="karta krok krok-poza" id="kmom"><details class="krok-d" data-dom="0">
          <summary class="krok-nag"><span class="nr">M</span><span class="krok-t"><h2>Ruch kursu${usa ? " i co widzi rynek" : ", katalizator i nastroje"}</h2><span class="krok-wynik">${usa ? `kurs ${pct(k.r1, 0)} w rok · ${pct(k.r5, 0)} w 5 lat — poza oceną jakości` : "poza metodą z książki — szczegóły do pytań z kroku 5"}</span></span><span class="krok-strz" aria-hidden="true"></span></summary><div class="krok-tresc">
          <div class="zasada">${usa ? "Kurs, sentyment i „co widzi rynek”. Nie zmienia oceny jakości; pomaga przy pytaniu „FOMO” w tezie." : "Ruch kursu, sentyment i „co widzi rynek”. Szczegóły do pytań „katalizator”, „nastroje” i „skok” z kroku 5 (Twoje ✓ przy nich liczy się do oceny miękkiej). Nie zmienia werdyktu metody ani wyceny."}</div>
          ${kd ? kd.html : ""}${ruch}${kursRozjazdHTML()}${odp}
          ${rz ? `<p class="male">„Co widzi rynek” pytamy jednym zbiorczym promptem dla top 10 spółek wg zwrotu z 6 miesięcy: <a href="momentum.html#prz-mom-${RYNEK === "GPW" ? "gpw" : "usa"}">zakładka Momentum →</a></p>` : ""}
        </div></details></section>`;
    }
    function opisSpolki() {
        const n = K.n || T, W = O.skaner || [], wart = (i) => W[i] && W[i].v != null ? W[i].v : null, wyc = O.wycena || {};
        const fakty = [
            ok(wart(0)) ? `przychody na akcję rosły średnio ${pct(wart(0))} rocznie przez 5 lat` : null,
            ok(wart(1)) ? `EBIT na akcję ${pct(wart(1))} rocznie` : null,
            ok(wyc.cz) ? `C/Z do prognozowanego zysku ${num(wyc.cz, 1)}` : null,
        ].filter(Boolean).join(", ");
        return `${n} (${T}, ${RYNEK === "GPW" ? "GPW" : "giełda USA"}${K.sector ? ", sektor " + K.sector : ""}${K.industry ? " / " + K.industry : ""}${K.www ? ", " + K.www : ""}).${fakty ? " Z danych finansowych: " + fakty + "." : ""}`;
    }

    // wykres kursu z indeksem, zmienność i stopy zwrotu — krok 4 (GPW) albo sekcja „Ruch kursu” (USA, kurs poza oceną jakości)
    function kursDane() {
        const c = (K.ceny && K.ceny.c) || [], d = (K.ceny && K.ceny.d) || [];
        const k = O.kurs || {}, rn = k.rynek || null, ix = k.indeks && IX[k.indeks];
        // 1) miesięczny kurs spółki i indeks przeskalowany do ceny spółki z pierwszego wspólnego miesiąca
        let wykK = k.z_ai ? '<p class="mut">Raport z AI — bez notowań tygodniowych: kurs z kilku punktów podanych przez AI (dziś, 9 tygodni, 1, 3 i 5 lat temu, maksimum 52 tygodni), zmienność z ADR / ATR.</p>' : '<p class="mut">Brak notowań.</p>';
        if (c.length > 10) {
            const ms = miesieczne(d, c), mi = ix ? miesieczne(ix.d, ix.c) : new Map(), klucze = [...ms.keys()];
            const k0 = klucze.find((x) => mi.has(x)), skala = k0 ? ms.get(k0)[1] / mi.get(k0)[1] : null;
            const serie = [{ v: klucze.map((x) => ms.get(x)[1]), kolor: "var(--s1)", nazwa: "kurs" }];
            if (skala) serie.push({ v: klucze.map((x) => mi.has(x) ? mi.get(x)[1] * skala : null), kolor: "var(--s2)", nazwa: k.indeks, przer: true, szer: 1.5 });
            const wsz = serie.flatMap((x) => x.v).filter((x) => ok(x) && x > 0), logS = wsz.length && Math.max(...wsz) / Math.min(...wsz) > 8;
            wykK = (logS ? '<p class="mut male">Skala logarytmiczna — kurs urósł wielokrotnie; równe odstępy w pionie = równe zmiany procentowe.</p>' : "")
                + WY.linia({ log: logS, szer: 1100, wys: 300, x: klucze.map((x) => ms.get(x)[0]), xfmt: mies, serie, fmt: (x) => cena(x, WAL), tytul: "Kurs akcji i indeks — miesięcznie, 5 lat" });
        }
        // 2) zmienność teraz vs mediana z ostatnich lat
        const zs = zmiennoscSeria(c), poziomy = [];
        if (ok(k.zm_med)) poziomy.push({ v: k.zm_med, nazwa: "mediana" }, { v: k.zm_med * 1.5, nazwa: "1,5× med." });
        const wykZ = zs.some(ok) ? WY.linia({ szer: 1100, wys: 220, x: d, xfmt: mies, serie: [{ v: zs, kolor: "var(--s1)", nazwa: "zmienność", koniec: false }], poziomy, fmt: (x) => pct(x, 0, false), tytul: "Zmienność kursu w skali roku" }) : "";
        const liczba = (n, v, plusMinus = true) => `<div class="liczba"><small>${n}</small><b class="${plusMinus && ok(v) ? (v >= 0 ? "plus" : "minus") : ""}">${pct(v, 0, plusMinus)}</b></div>`;
        const fakty = liczba("1 rok", k.r1) + liczba("3 lata", k.r3) + liczba("5 lat", k.r5) + liczba("od szczytu 52 tyg.", k.od_szczytu)
            + liczba("zmienność teraz", k.zm, false) + liczba("mediana zmienności", k.zm_med, false)
            + (rn ? liczba(`${k.indeks} od szczytu 52 tyg.`, rn.od_szczytu) : "");
        const html = `<div class="legenda"><span style="--k:var(--s1)">kurs spółki (koniec miesiąca)</span>${ix ? `<span class="przer" style="--k:var(--s2)">${esc(ix.opis || k.indeks)} — przeskalowany do ceny spółki z pierwszego miesiąca</span>` : ""}</div>${wykK}
             ${przyp("Jak czytać linię indeksu", "Linia indeksu startuje z tej samej ceny co spółka: gdy kurs jest nad nią, spółka radzi sobie lepiej niż rynek (siła relatywna), gdy pod — gorzej.")}
             <div class="liczby">${fakty}</div>
             ${wykZ ? `<h3 style="margin-top:14px">Zmienność kursu</h3><p class="mut">odchylenie tygodniowych zmian z 26 tygodni, w skali roku; spółka zmienna ma też większe „normalne” spadki</p>${wykZ}` : ""}`;
        return { html, k, rn };
    }
    function krok3() {
        const tr = O.historia[3], { html, k, rn } = kursDane();
        const STAN = { spokoj: "rynek spokojny (indeks mniej niż 10% pod szczytem)", korekta: "korekta (indeks 10–20% pod szczytem)", bessa: "bessa (indeks ponad 20% pod szczytem, dłużej niż 2 miesiące)" };
        const czesc = (s, n) => ({ s: s || "brak", n });
        const prog = ok(k.prog_spadku) ? pct(k.prog_spadku, 0) : "–";
        const opisSpadku = !rn ? "brak notowań indeksu — nie wiadomo, czy spada cały rynek"
            : rn.stan === "spokoj" ? `${STAN.spokoj} — reguła: spadek od szczytu większy niż normalne wahania spółki (próg ${prog}) i trwający ponad 2 miesiące oznacza ostrożność, bo spółka zwykle nie spada bez powodu`
                : `${STAN[rn.stan]}: liczy się, czy spółka spada mniej niż rynek (w jednostkach własnej zmienności); czy zareaguje na odbicie, będzie wiadomo, gdy rynek odbije`;
        const checki = check(czesc(k.dlugi, "Kurs wyżej niż 3 i 5 lat temu"), `${pct(k.r3, 0)} / ${pct(k.r5, 0)}`, "spółka rośnie przez ostatnie trzy czy pięć lat (s. 222)")
            + check(czesc(k.spadek, "Brak nienormalnego spadku na tle rynku"), `${pct(k.od_szczytu, 0)} <small class="mut">próg ${prog}</small>`, opisSpadku)
            + check(czesc(k.zmiennosc, "Zmienność w normie spółki"), ok(k.zm) && ok(k.zm_med) ? `${num(k.zm / k.zm_med, 2)}× mediany` : "–", k.z_ai ? "ADR / ATR z ostatnich 20 sesji wyższy niż 1,5× typowy z 5 lat = coś jest nie tak (chyba że tak samo zmienny jest cały rynek)" : "zmienność z 26 tygodni wyższa niż 1,5× mediana z ostatnich lat, gdy wcześniej było stabilnie = coś jest nie tak (chyba że tak samo zmienny jest cały rynek)");
        return krokZ({ wynik: `kurs ${pct(k.r3, 0)} w 3 lata · ${pct(k.r5, 0)} w 5 lat · ${pct(k.od_szczytu, 0)} od szczytu 52 tyg.` })(4, "k3", "Długoterminowy trend kursu", tr.s,
            `<b>Zasada:</b> lepszy stabilny wzrost kursu przez 3–5 lat niż spółka po głębokich spadkach. Spadek z całym rynkiem to raczej okazja, spadek przy rosnącym rynku — ostrożność (s. 222–223).`,
            `${html}
             ${checki}
             ${przyp("Skąd progi (ustalone z Tobą, autor ich nie podaje)", "Spadek mierzony medianą zmienności spółki (1×), „od wielu miesięcy” = ponad 2 miesiące, korekta rynku 10–20%, bessa ponad 20% i dłużej niż 2 miesiące, zmienność odstaje przy 1,5× mediany.")}`);
    }
    // ---------- 4. Biznes i przyszłość (ocena własna) ----------
    AI.ustawRynek(RYNEK);          // USA: pytania o tezę i jakość biznesu, GPW: pytania z książki
    const OPIS_USA = {
        teza: "Konkretny, mierzalny powód, dla którego za 5 lat zarabia wyraźnie więcej.",
        fosa: "Przewaga na 10+ lat: marka, patenty, koszty zmiany, efekt sieci, koszty, skala.",
        konkurencja: "Zyskuje udziały kosztem 2–3 głównych rywali — z konkretnego powodu.",
        produkt: "Klienci wybierają produkt: retencja, odnowienia, podwyżki cen bez odpływu.",
        fomo: "Wzrost kursu ma pokrycie w wynikach, a nie w modzie sektorowej.",
        zlamanie: "2–4 mierniki z progami, które pokażą, że teza przestała działać.",
        zarzad: "Dowozi zapowiedzi i dobrze alokuje gotówkę (inwestycje, skup, przejęcia).",
        pole: "Może rosnąć ≥ 10 % rocznie jeszcze 5+ lat.",
    };
    const PYTANIA = [
        ["Przyszłość", [
            ["rynek", "Rosnący, perspektywiczny rynek", "Działalność na rynku z długoterminowymi prognozami wzrostu (nie zwijającym się, jak wydobycie węgla)."],
            ["monopol", "Rdzeń biznesu: monopol lub oligopol", "Bardzo silna pozycja albo biznes ekstremalnie trudny do skopiowania; nowa firma nie jest w stanie zagrozić."],
            ["ekspansja", "Udana ekspansja zagraniczna lub daleki sufit", "Biznes łatwy do przeniesienia za granicę albo sufit rozwoju na rodzimym rynku jest jeszcze daleko."],
        ]],
        ["Właściwości biznesu", [
            ["powtarzalne", "Przychody powtarzalne", "Np. model „żyletki i ostrza”: materiały zużywalne, serwis, abonamenty — więcej klientów = więcej stałych przychodów."],
            ["fosa", "Przewaga konkurencyjna (fosa)", "Wyłączność, efekt sieciowy, marka, koszty zmiany dostawcy — coś, czego konkurencja nie skopiuje."],
            ["pole", "Duże pole do rozwoju", "Nowi klienci, produkty i rynki przed spółką na lata."],
        ]],
        ["Pozycja, katalizator i nastroje (poza książką — Twoje ✓ liczy się do oceny)", [
            ["konkurencja", "Pozycja wobec konkurencji", "Wyprzedza głównych rywali (technologia, produkt, udział, kluczowi partnerzy) albo ma wyraźnie lepszą pozycję."],
            ["katalizator", "Katalizator, który niesie spółkę", "Konkretne, potwierdzone zdarzenie (lek, produkt, kontrakt, zatwierdzenie), które może zmienić skalę biznesu."],
            ["nastroje", "Nastroje i odbiór firmy", "Rynek, analitycy, media i klienci oceniają spółkę pozytywnie, i opiera się to na faktach."],
            ["skok", "Wyjaśnienie ruchu kursu", "Znaczący ruch kursu ma pokrycie w potwierdzonych faktach, a fundamenty to potwierdzają lub potwierdzą."],
        ]],
        ["Zrozumienie i zarząd", [
            ["model", "Rozumiem, na czym spółka zarabia", "Potrafię w 2–3 zdaniach opisać model biznesowy i rdzeń wyników."],
            ["czynniki", "Wiem, od czego zależą przyszłe wyniki", "Kluczowe wskaźniki do śledzenia (np. liczba urządzeń, zabiegów, sklepów)."],
            ["zarzad", "Zarząd spełnia obietnice", "Zapowiedzi z konferencji i wywiadów potwierdzają się w kolejnych raportach."],
            ["niecykliczna", "Wyniki nie zależą głównie od cyklu", "Wzrost organiczny, a nie chwilowo dobre warunki (np. banki przy wysokich stopach)."],
        ]],
    ];
    // ---------- analiza miękka: JSON od AI → kafelki do akceptacji ----------
    const AI_ST = { tak: "ok", czesciowo: "czesc", nie: "nie", nie_wiem: "brak" };
    const AI_TXT = { tak: "tak", czesciowo: "częściowo", nie: "nie", nie_wiem: "nie wiem" };
    const PEW_TXT = { wysoka: "pewność wysoka", srednia: "pewność średnia", niska: "pewność niska", "": "" };
    const RYZ_TXT = { nie: "nie dotyczy", przejsciowe: "wpływ przejściowy", trwale: "wpływ trwały", "": "nie oceniono" };
    const RYZ_ST = { nie: "ok", przejsciowe: "czesc", trwale: "nie", "": "brak" };
    const OPIS_PYT = Object.assign(Object.fromEntries(PYTANIA.flatMap((g) => g[1]).map(([k, , o]) => [k, o]).concat(AI.PYT_WLASNE.map(([k, , o]) => [k, o]))),
        RYNEK === "USA" ? OPIS_USA : {});
    const aiDane = () => AI.dane(moje());
    const licznikTxt = () => {
        const my = moje(), d = my.d || {}, n = AI.PYT_DECYZJE.length;
        const pk = AI.punkty({ oceny: {} }, my), czeka = AI.PYT_DECYZJE.filter(([k]) => !d[k]).length;
        return `${num(pk.suma, pk.suma % 1 ? 1 : 0)} z ${n}` + (czeka ? ` · do decyzji: ${czeka}` : " · wszystko rozstrzygnięte");
    };
    // ROIC i ROE z lat obrotowych (do Twojej akceptacji w kroku 5): ROE = zysk netto ÷ kapitał własny na koniec roku;
    // ROIC = EBIT × (1 − podatek 21% USA / 19% GPW) ÷ (kapitał własny + dług finansowy − gotówka), dług z kwartału najbliższego końcowi roku (±100 dni)
    function zwroty() {
        const h = K.hist || {}, fin = {}, q = (h.q || []).filter((x) => x && ok(x[5]));
        (h.fin || []).forEach((x) => { if (x) fin[x[0]] = x; });
        const dlug = (d) => { const t = Date.parse(d); let b = null; q.forEach((x) => { const o = Math.abs(Date.parse(x[0]) - t) / 864e5; if (o <= 100 && (!b || o < b[0])) b = [o, x[5]]; }); return b ? b[1] : null; };
        const pod = RYNEK === "GPW" ? 0.19 : 0.21;
        const lata = (h.y || []).filter((y) => y && fin[y[0]]).slice(-6), mDlug = (K.m || {}).debt;
        const l = lata.map((y, i) => {
            // GPW nie ma długu w kwartałach — dla ostatniego roku dług z karty (m.debt)
            const f = fin[y[0]], eq = f[4], gotowka = ok(f[8]) ? f[8] : 0, d0 = dlug(y[0]), d = ok(d0) ? d0 : i === lata.length - 1 && ok(mDlug) ? mDlug : null, ic = ok(eq) && ok(d) ? eq + d - gotowka : null;
            return { rok: rokEt(y[0]), jedn: ok(y[2]) && ok(y[5]) && y[5] > 0 && y[2] > y[5], roe: ok(y[2]) && ok(eq) && eq > 0 ? y[2] / eq : null, roic: ok(y[5]) && ic > 0 ? y[5] * (1 - pod) / ic : null };
        });
        return l;
    }
    function zwrotHTML(k) {
        const l = zwroty(), v = l.map((x) => x[k]), ost_ = [...v].reverse().find(ok);
        if (k === "roic" && finansowaSp()) return '<p class="mut">Spółka finansowa — ROIC (kapitał + dług − gotówka) nie ma sensu dla banku i ubezpieczyciela, bo dług i depozyty to ich surowiec. Oceń po ROE albo zaznacz ½ / ✕.</p>';
        if (!v.some(ok)) return `<p class="mut">Brak danych do policzenia ${k === "roic" ? "ROIC (kapitał, dług, gotówka)" : "ROE (zysk netto, kapitał własny)"} — ${finansowaSp() && k === "roic" ? "dla spółek finansowych ROIC zwykle nie ma sensu; " : ""}oceń z raportu albo pomiń (✕ / ½).</p>`;
        return `<div class="zwrot"><b class="zwrot-w">${pct(ost_, 1, false)}</b> ${WY.mini(v, "var(--s1)")}
          <span class="zwrot-l">${l.map((x) => `<span class="${!ok(x[k]) ? "mut" : x[k] < 0 ? "minus" : ""}">${esc(x.rok)}: ${ok(x[k]) ? pct(x[k], 1, false) : "–"}</span>`).join(" · ")}</span></div>${k === "roe" && l.some((x) => x.jedn && ok(x.roe)) ? `<p class="male minus">Zysk netto wyższy niż EBIT w ${l.filter((x) => x.jedn).map((x) => x.rok).join(", ")} — możliwa pozycja jednorazowa, ROE z tego roku zawyżone.</p>` : ""}${k === "roic" && v.filter(ok).length < 3 ? '<p class="male mut">Mało lat — brak długu z kwartałów w danych (dla GPW dług tylko z ostatniego roku).</p>' : ""}`;
    }
    // długi tekst od AI (źródła, uwagi zarządu): pierwsze ~110 znaków, reszta po kliknięciu; adresy skrócone do domeny jako linki
    // (użytkownik, grudzień 2026: „pozostawiałem takie bloki tekstu rozwinięte. Po co?”)
    function skrotHTML(txt, n = 110) {
        const t = String(txt || "").trim(), lk = (x) => x.split(/(https?:\/\/[^\s,;)]+)/).map((c, i) => i % 2
            ? `<a href="${esc(c)}" target="_blank" rel="noopener" title="${esc(c)}">${esc(c.replace(/^https?:\/\/(www\.)?/, "").split("/")[0])}</a>` : esc(c)).join("");
        if (t.length <= n) return lk(t);
        const bez = t.replace(/https?:\/\/\S+/g, "").replace(/\s+/g, " ").trim();
        return `<details class="skrot"><summary>${esc(bez.slice(0, n).replace(/\s+\S*$/, ""))} … <span class="wiecej">więcej</span></summary><div>${lk(t)}</div></details>`;
    }
    const finansowaSp = () => /financial/i.test(K.sector || "");
    const WLASNE = new Set(AI.PYT_WLASNE.map(([k]) => k));
    function aiWidok() {
        const my = moje(), d = my.d || {}, rd = my.rd || {};
        const a = AI.dane(my);
        const ik = (st) => { const s = STATUS[st] || STATUS.brak; return `<span class="ik ${s.k}" aria-hidden="true">${s.i}</span>`; };
        const blad = my.ai && !a ? '<p class="uwagi">Nie znalazłem w wklejonym tekście JSON-a z polem „oceny”. Skopiuj aktualny prompt — prosi AI wyłącznie o JSON — albo dopisz w rozmowie z AI: „zwróć tylko JSON w formacie z promptu”.</p>' : "";
        // linki w źródłach skrócone do domeny (pełne adresy rozpychały kafelki)
        const linkuj = (x) => String(x).split(/(https?:\/\/[^\s,;)]+)/).map((c, i) => i % 2
            ? `<a href="${esc(c)}" target="_blank" rel="noopener" title="${esc(c)}">${esc(c.replace(/^https?:\/\/(www\.)?/, "").split("/")[0])}</a>` : esc(c)).join("");
        const zrodla = (o) => o && o.zrodla && o.zrodla.length ? `<small class="mut ai-zr">Źródła: ${o.zrodla.map(linkuj).join(" · ")}</small>` : "";
        const dodatki = (k) => a && k === "model" && a.model ? `<p><b>Model:</b> ${esc(a.model)}</p>`
            : a && k === "czynniki" && a.czynniki.length ? `<p><b>Czynniki:</b> ${a.czynniki.map(esc).join(" · ")}</p>` : "";
        // kilka modeli: kto jak odpowiedział (zgoda ważona pewnością); uzasadnienia pozostałych modeli w rozwijanym bloku
        const glosyHTML = (o) => !o || !o.glosy || o.glosy.length < 2 ? "" : `<p class="male"><b>Modele</b> (${Math.round(o.zgoda * 100)}% zgody${o.zgoda < 1 ? " — różnią się, przeczytaj" : ""}): ${o.glosy.map((g) => `${esc(g.model)} <span class="${g.ocena === o.ocena ? "" : "minus"}">${AI_TXT[g.ocena] || "–"}</span>${g.pewnosc ? ` <span class="mut">(${PEW_TXT[g.pewnosc]})</span>` : ""}`).join(" · ")}</p>
            <details class="tabela male"><summary>Uzasadnienia wszystkich modeli</summary>${o.glosy.map((g) => `<p><b>${esc(g.model)}:</b> ${esc(g.uzasadnienie || "–")}</p>`).join("")}</details>`;
        // kafelki do decyzji: wszystko, czego AI nie rozstrzygnęło na pewno (i pytania o Twoje zrozumienie)
        const czeka = AI.PYT_DECYZJE.filter(([k]) => !d[k]).map(([k, n]) => {
            if (WLASNE.has(k)) return `<div class="ai-karta zwrot-k">${ik("brak")}<div class="ai-tresc"><b>${esc(n)}</b> <small class="mut">Twoja ocena liczb</small>
                <p>${esc(OPIS_PYT[k] || "")}</p>${zwrotHTML(k)}
                <div class="ai-dec">${[["tak", "✓ Akceptuję"], ["czesc", "½ Częściowo"], ["nie", "✕ Nie"]].map(([v, t]) => `<button data-dec="${k}:${v}"${v === "czesc" ? ' title="Liczy się za ½ punktu"' : ""}>${t}</button>`).join("")}</div></div></div>`;
            const o = a && a.oceny[k];
            return `<div class="ai-karta ${o ? STATUS[AI_ST[o.ocena]].k : ""}">${o ? ik(AI_ST[o.ocena]) : ik("brak")}<div class="ai-tresc">
                <b>${esc(n)}</b> ${o ? `<small class="mut">AI: ${AI_TXT[o.ocena]}${o.pewnosc ? " · " + PEW_TXT[o.pewnosc] : ""}</small>` : ""}
                <p>${o ? esc(o.uzasadnienie || "AI nie podało uzasadnienia") : esc(OPIS_PYT[k] || "")}</p>${glosyHTML(o)}${dodatki(k)}${zrodla(o)}
                <div class="ai-dec">${[["tak", "✓ Potwierdzam", "tak"], ["czesc", "½ Częściowo", "czesciowo"], ["nie", "✕ Nie", "nie"]].map(([v, t, aiv]) => `<button data-dec="${k}:${v}"${o && o.ocena === aiv ? ' class="sugestia" title="Tak odpowiedziało AI"' : v === "czesc" ? ' title="Liczy się za ½ punktu"' : ""}>${t}</button>`).join("")}</div></div></div>`;
        }).join("");
        const przyjete = AI.PYT_DECYZJE.filter(([k]) => d[k]).map(([k, n]) => {
            const o = a && a.oceny[k];
            if (WLASNE.has(k)) { const v = [...zwroty().map((x) => x[k])].reverse().find(ok); return `<div class="check">${ik(my.t[k] === 0.5 ? "czesc" : my.t[k] ? "ok" : "nie")}<div class="opis">${esc(n)}<small>${my.t[k] === 0.5 ? "Twoja decyzja: częściowo (½)" : my.t[k] ? "zaakceptowane przez Ciebie" : "nie akceptujesz"}${ok(v) ? " · ostatni rok " + pct(v, 1, false) : ""}</small></div>
                <div class="wart"><button class="link" data-cofnij="${k}">zmień</button></div></div>`; }
            return `<div class="check">${ik(my.t[k] === 0.5 ? "czesc" : my.t[k] ? "ok" : "nie")}<div class="opis">${esc(n)}<small>${d[k] === "auto" ? "przyjęte automatycznie — AI, pewność wysoka" : d[k] === "zb" ? `przyjęta sugestia AI${my.t[k] === 0.5 ? " (½)" : ""} — sprawdź` : my.t[k] === 0.5 ? "Twoja decyzja: częściowo (½)" : "Twoja decyzja"}${o && o.uzasadnienie ? " · " + esc(o.uzasadnienie) : ""}</small></div>
                <div class="wart"><button class="link" data-cofnij="${k}">zmień</button></div></div>`;
        }).join("");
        // bez analizy miękkiej, ale z odpowiedziami „co widzi rynek” (np. z promptu dla listy momentum) — pokaż je
        let reszta = a ? "" : {};
        if (a) {
            const pk = AI.punkty(a, my), w = a.wzrost;
            const KOL = ["var(--s1)", "var(--s2)", "color-mix(in srgb, var(--s1) 55%, var(--karta))", "color-mix(in srgb, var(--s2) 55%, var(--karta))", "color-mix(in srgb, var(--s1) 30%, var(--karta))", "var(--siatka)"];
            const sum = a.segmenty.reduce((x, s) => x + s.udzial, 0) || 1;
            const segmenty = a.segmenty.length ? `<h3 style="margin-top:14px">Skąd przychody</h3>
                <div class="pasek-b">${a.segmenty.map((s, i) => `<i style="width:${s.udzial / Math.max(sum, 100) * 100}%;background:${KOL[Math.min(i, KOL.length - 1)]}" data-tip="${esc(s.nazwa + ": " + num(s.udzial, 1) + "%")}"></i>`).join("")}</div>
                <div class="leg-b">${a.segmenty.map((s, i) => `<span style="--k:${KOL[Math.min(i, KOL.length - 1)]}">${esc(s.nazwa)} · ${num(s.udzial, 1)}%</span>`).join("")}</div>` : "";
            const ryz = AI.RYZ_AI.filter(([k]) => a.ryzyka[k]).map(([k, nazwa]) => {
                const r = a.ryzyka[k], moja = (my.r || {})[k] || "";
                const akcja = rd[k] === "auto" ? '<small class="mut">przyjęte automatycznie</small>' : r.ocena && r.ocena !== moja ? `<button class="link" data-ai-ryz="${k}:${r.ocena}">Przyjmij</button>` : r.ocena ? '<small class="mut">zgodne z Twoją oceną</small>' : "";
                return `<div class="check">${ik(RYZ_ST[r.ocena])}<div class="opis">${esc(nazwa)} — AI: ${RYZ_TXT[r.ocena]}${r.pewnosc ? ` <span class="mut">(${PEW_TXT[r.pewnosc]})</span>` : ""}<small>${esc(r.uzasadnienie)}</small></div><div class="wart"><small class="mut">Krok 6: ${RYZ_TXT[moja]}</small><br>${akcja}</div></div>`;
            }).join("");
            const swotKol = [["mocne", "Mocne strony", "dobry"], ["slabe", "Słabe strony", "zly"], ["szanse", "Szanse", "dobry"], ["zagrozenia", "Zagrożenia", "zly"]];
            const swot = swotKol.some(([k]) => a.swot[k].length) ? `<h3 style="margin-top:14px">SWOT</h3><div class="swot">${swotKol.map(([k, n, kl]) =>
                `<div class="swot-pole ${kl}"><b>${n}</b><ul>${a.swot[k].map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`).join("")}</div>` : "";
            const ZW = { tak: ["ok", "dowiezione"], nie: ["nie", "niedowiezione"], w_toku: ["brak", "w toku"] };
            const obietnice = a.obietnice.length ? `<h3 style="margin-top:14px">Obietnice zarządu</h3><div class="tabela-wrap"><table class="tab-mala"><tbody>${a.obietnice.map((p) =>
                `<tr><td>${ik(ZW[p.wynik][0])}</td><td>${esc(p.data)}</td><td>${esc(p.obietnica)}${p.fakt ? `<br><small class="mut">wynik: ${esc(p.fakt)}</small>` : ""}</td><td class="mut">${ZW[p.wynik][1]}</td></tr>`).join("")}</tbody></table></div>
                <button class="link" id="ai-dziennik">Dopisz obietnice do dziennika poniżej</button>` : "";
            const kpi = a.kpi.length ? `<h3 style="margin-top:14px">Co śledzić w raportach kwartalnych</h3><ul class="ai-kpi">${a.kpi.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
            const pr = a.prognoza, wl = moje().wycena || {}, sw_ = stanWyceny(), mln = WAL === "USD" ? "USD" : "zł";
            const zyskPr = ok(pr.zysk) ? pr.zysk : ok(pr.eps) && akcjeTeraz() ? pr.eps * akcjeTeraz() / 1e6 : null;
            const wWycenie = (ok(zyskPr) && wl.zysk === zyskPr * 1e6) || (!ok(zyskPr) && ok(pr.wzrost) && wl.wzrost === pr.wzrost / 100);
            const zmiana = (v) => `${v > 0 ? "+" : ""}${num(v, 1)}%`, rew = (n, v) => ok(v) ? `${n} <b class="${v <= -3 ? "minus" : ""}">${zmiana(v)}</b>` : "";
            const konsensus = [ok(pr.wzrost2) ? `zysk na akcję ${zmiana(pr.wzrost2)} rocznie` : "", ok(pr.przychody2) ? `przychody ${zmiana(pr.przychody2)} rocznie` : ""].filter(Boolean).join(" · ");
            const rewizje = [rew("zysk na akcję", pr.rewEps), rew("przychody", pr.rewPrzychody)].filter(Boolean).join(" · ");
            const prognoza = ok(zyskPr) || ok(pr.wzrost) || ok(pr.przychody) || konsensus || rewizje ? `<h3 style="margin-top:14px">Prognoza z rekomendacji (s. 244–246)</h3>
                <div class="check">${ik("brak")}<div class="opis">${[ok(pr.przychody) ? `przychody ${pr.rok ? esc(pr.rok) + " " : "na następny rok "}${num(pr.przychody, 0)} mln ${mln}` : "", ok(zyskPr) ? `zysk netto ${num(zyskPr, 0)} mln ${mln}${!ok(pr.zysk) || pr.zEps ? ` (EPS ${num(pr.eps, 2)} × liczba akcji)` : ""}` : "", ok(pr.wzrost) ? `długoterminowy wzrost zysku ${num(pr.wzrost, 1)}% rocznie` : ""].filter(Boolean).join(" · ")}<small>${skrotHTML((pr.zrodlo || "bez źródła") + " — sprawdź datę i źródło")}${pr.korekta ? `<b>Zarząd:</b> ${skrotHTML(pr.korekta)}` : ""}</small></div>
                <div class="wart">${sw_.aiZ || sw_.aiG ? '<small class="mut">w wycenie (krok 7)</small>' : wWycenie ? '<small class="mut">użyte w wycenie</small>' : ok(zyskPr) || ok(pr.wzrost) ? '<button class="link" id="ai-prognoza">Użyj w wycenie (krok 7)</button>' : '<small class="mut">AI nie podało zysku netto ani wzrostu zysku — sama prognoza przychodów nie wystarcza do C/Z. Wpisz zysk w kroku 7 albo skopiuj prompt jeszcze raz (prosi teraz o EPS, gdy nie ma prognozy zysku).</small>'}</div></div>
                ${konsensus ? `<p class="male"><b>Konsensus na 2 lata:</b> ${konsensus}</p>` : ""}${rewizje ? `<p class="male"><b>Rewizje prognoz w 60 dni:</b> ${rewizje} <span class="mut">(tylko informacja)</span></p>` : ""}
                ${pr.szanse.length || pr.zagrozenia.length ? `<div class="swot">${pr.szanse.length ? `<div class="swot-pole dobry"><b>Szanse wg rekomendacji</b><ul>${pr.szanse.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}${pr.zagrozenia.length ? `<div class="swot-pole zly"><b>Zagrożenia wg rekomendacji</b><ul>${pr.zagrozenia.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}</div>` : ""}` : "";
            const FL = { zdrowe: ["ok", "zdrowe"], sprawdz: ["czesc", "do sprawdzenia"], grozne: ["nie", "groźne"], "": ["brak", "–"] };
            const flagi = a.flagi.length ? `<h3 style="margin-top:14px">Dlaczego? — wyjaśnienie flag z liczb</h3><p class="mut male">Wskaźnik nie myśli za inwestora (s. 255–266): AI wyjaśnia nasze flagi z kroków 3–4; oceń sam, czy to zdrowy wzrost, czy problem.</p>${a.flagi.map((f) =>
                `<div class="check">${ik(FL[f.ocena][0])}<div class="opis">${esc(f.flaga)}<small>${a.modele && a.modele.length > 1 ? `<b>${esc(f.model)}:</b> ` : ""}${esc(f.wyjasnienie)}</small>${zrodla(f)}</div><div class="wart"><small class="mut">${FL[f.ocena][1]}</small></div></div>`).join("")}` : "";
            const alt = a.alt.length ? `<h3 style="margin-top:14px">Dane alternatywne (s. 237)</h3><div class="tabela-wrap"><table class="tab-mala"><tbody>${a.alt.map((x) =>
                `<tr><td>${esc(x.data)}</td><td><b>${esc(x.co)}</b></td><td>${esc(x.obs)}${x.zrodlo ? ` <small class="mut ai-zr">${linkuj(x.zrodlo)}</small>` : ""}</td></tr>`).join("")}</tbody></table></div>` : "";
            reszta = `<div class="ai-nag"><div class="liczba"><small title="Liczą się tylko pytania, które potwierdziłeś (✓ = 1); odrzucone, pewne „nie” AI i czekające na decyzję = 0">Ocena miękka (Twoje ✓)</small><b>${num(pk.suma, 1)} / ${pk.max}</b><small class="mut">propozycja AI${a.modele && a.modele.length > 1 ? ` (konsensus ${a.modele.length} modeli)` : ""}: ${num(pk.ai, 1)} / ${pk.max}${pk.czeka ? ` · do decyzji: ${pk.czeka}` : ""}</small><div class="pasek"><i style="width:${pk.suma / pk.max * 100}%"></i></div></div>
                  <div class="liczba"><small>Wzrost przychodów i EBIT przez 3–5 lat</small><b>${ik(AI_ST[w.ocena])} ${AI_TXT[w.ocena]}${ok(w.przychody) ? ` <small class="mut">~${num(w.przychody, 0)}% rocznie</small>` : ""}</b></div></div>
                ${w.uzasadnienie ? `<p class="mut male">${esc(w.uzasadnienie)}</p>` : ""}
                <p class="mut male">Tak = 1 pkt, częściowo = ½, nie / nie wiem = 0. To ocena AI — nie zmienia werdyktu metody.</p>`;
            // fakty spoza raportów — twarde dowody do pytań i ryzyk; każdy model osobno, bez głosowania i bez wpływu na ocenę
            const fakty = (a.fakty || []).length ? `<h3 style="margin-top:14px">Fakty spoza raportów</h3><p class="mut male">Dowody do Twoich decyzji ✓ / ✕ powyżej — sprawdź źródło i datę. Nie zmieniają oceny ani werdyktu.</p>${a.fakty.map((x) =>
                `<details class="tabela"${a.fakty.length === 1 ? " open" : ""}><summary>${esc(x.model)}</summary>${AI.faktyHTML(x.f, esc)}</details>`).join("")}` : "";
            // USA: teza, źródła przewagi (Morningstar), produkt, co złamie tezę — każdy model osobno, bez punktów
            const kto = (x) => a.modele && a.modele.length > 1 ? `<b>${esc(x.model)}:</b> ` : "";
            const teza = (a.teza || []).length || (a.przewaga || []).length || (a.zlamanie || []).length || (a.produkt || []).length ? `<h3 style="margin-top:14px">Teza</h3>
                ${(a.teza || []).map((t) => `<div class="check">${ik("brak")}<div class="opis">${kto(t)}${esc(t.tekst)}${t.silnik ? `<small>Silnik wzrostu: ${esc(t.silnik)}</small>` : ""}${t.musi.length ? `<small>Musi się udać: ${t.musi.map(esc).join(" · ")}</small>` : ""}</div></div>`).join("")}
                ${(a.przewaga || []).length ? `<h3 style="margin-top:14px">Źródła przewagi</h3>${a.przewaga.map((x) => `<div class="check">${ik(x.sila === "szeroka" ? "ok" : "czesc")}<div class="opis">${kto(x)}${esc(x.zrodlo)} — ${x.sila}${x.trend ? ` <span class="mut">(${esc(x.trend)})</span>` : ""}<small>${skrotHTML(x.dowod)}</small></div></div>`).join("")}` : ""}
                ${(a.produkt || []).map((x) => `<div class="check">${ik(AI_ST[x.ocena] || "brak")}<div class="opis">${kto(x)}Produkt wygrywa: ${AI_TXT[x.ocena] || "nie wiem"}${x.dowody.length ? `<small>${x.dowody.map(esc).join(" · ")}</small>` : ""}${x.nowosci.length ? `<small>Nowości: ${x.nowosci.map(esc).join(" · ")}</small>` : ""}</div></div>`).join("")}
                ${(a.zlamanie || []).length ? '<p class="male"><a href="#k7">Co złamie tezę → krok 3</a></p>' : ""}` : "";
            reszta = { gora: reszta, dol: teza + segmenty + fakty + (ryz ? `<h3 style="margin-top:14px">Ryzyka (krok 6)</h3>${ryz}` : "") + prognoza + flagi + swot + obietnice + kpi + alt };
        }
        return `${blad}<div class="ai-wynik">${reszta.gora || ""}
            ${czeka ? `<h3 style="margin-top:12px">Do Twojej decyzji</h3><p class="mut male">${a ? "AI nie było pewne albo to pytanie o Twoje zrozumienie biznesu — przeczytaj i zdecyduj." : "Bez odpowiedzi AI — zdecyduj sam albo uruchom prompt na górze karty."}</p>${a && AI.PYT_AI.some(([k]) => !d[k] && a.oceny[k] && a.oceny[k].ocena in AI.PUNKT) ? '<p><button id="ai-przyjmij">Przyjmij sugestie AI</button> <span class="mut male">— zmienisz potem dowolne pytanie przyciskiem „zmień”.</span></p>' : ""}<div class="ai-siatka">${czeka}</div>` : ""}
            ${przyjete ? `<h3 style="margin-top:14px">Rozstrzygnięte</h3>${przyjete}` : ""}${reszta.dol || ""}</div>`;
    }

    // lista modeli w analizie miękkiej (pierwszy = pole powyżej, kolejne = ai_inne)
    function modeleHTML() {
        const my = moje(), lista = AI.odpowiedzi(my), inne = my.ai_inne || [];
        if (!my.ai && !inne.length) return "";
        const pom = inne.filter((e) => my.ai_kw && e.kw && e.kw !== my.ai_kw);
        return `<p class="male"><b>Modele w analizie (${lista.length}):</b> ${lista.map((o, i) => `${esc(o.model)} <span class="mut">${esc(o.data || "")}</span>${i ? ` <button class="link" data-usun-model="${esc(o.model)}" aria-label="Usuń ${esc(o.model)}">usuń</button>` : ""}`).join(" · ")}
            ${pom.length ? `<br><span class="mut">Pominięte (z wcześniejszego kwartału): ${pom.map((e) => `${esc(e.model)} <button class="link" data-usun-model="${esc(e.model)}">usuń</button>`).join(" · ")}</span>` : ""}</p>`;
    }
    // reset analizy miękkiej — widoczny także wtedy, gdy blok promptu jest zwinięty (odpowiedź z tego kwartału już jest)
    const resetHTML = () => { const my = moje(); return my.ai || (my.ai_inne || []).length ? ' <button class="link" id="ai-reset" title="Usuwa odpowiedzi wszystkich modeli — potem wklejasz nowy JSON od zera">↺ Resetuj analizę miękką</button>'
        + (my.archiwum ? ` <span class="mut">· w archiwum od ${esc(my.archiwum)}</span> <button class="link" id="ai-arch" data-z="0">↩ Przywróć do rankingu</button>`
            : ' <button class="link" id="ai-arch" data-z="1" title="Spółka znika z rankingu potwierdzonych w skanerze; analiza zostaje i możesz ją przywrócić">🗄 Do archiwum</button>') : ""; };
    // nasze twarde flagi → pytanie „dlaczego” do AI (s. 255–266: „żaden wskaźnik finansowy nie myśli za inwestora”; s. 223: spadek, gdy rynek rośnie)
    function flagiTwarde() {
        if (USA_JK()) return M.flagiJakosciTekst(O.jakosc);     // USA: tylko czerwone flagi oceny jakości, z liczbami
        const ST = { nie: "niespełnione", czesc: "częściowo" };
        const l = ((O.sprawozdania || {}).kontrole || []).filter((c) => ST[c.s] && c.k !== "roce").map((c) => `${c.n} — ${ST[c.s]}${c.o ? ` (${c.o})` : ""}`);
        const k = O.kurs || {};
        if (ST[k.spadek]) l.push(`Kurs ${pct(k.od_szczytu, 0)} od szczytu 52 tygodni — spadek większy niż normalne wahania spółki${k.rynek && k.rynek.stan === "spokoj" ? ", choć rynek jest spokojny" : ""}: dlaczego?`);
        if (ST[k.dlugi]) l.push(`Kurs niżej niż 3 lub 5 lat temu (${pct(k.r3, 0)} / ${pct(k.r5, 0)}): dlaczego?`);
        return l;
    }
    function krok4() {
        const my = moje(), stanAI = stanMiekki();
        const dzw = O.historia[2];
        const n = K.n || T;
        const q = encodeURIComponent;
        const linki = RYNEK === "GPW"
            ? [["Biznesradar — raporty", `https://www.biznesradar.pl/raporty-finansowe-rachunek-zyskow-i-strat/${q(T)}`], ["Biznesradar — rekomendacje", `https://www.biznesradar.pl/rekomendacje-spolki/${q(T)}`], ["Bankier — profil", `https://www.bankier.pl/inwestowanie/profile/quote.html?symbol=${q(T)}`], ["Prezentacja wynikowa", `https://www.google.com/search?q=${q(n + " prezentacja wynikowa")}`], ["YouTube — wywiady i konferencje", `https://www.youtube.com/results?search_query=${q(n + " prezes wywiad wyniki")}`]]
            : [["SEC — raporty", `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company=&CIK=${q(T)}&type=10-K`], ["Investor relations", `https://www.google.com/search?q=${q(n + " investor relations presentation")}`], ["Konferencja wynikowa", `https://www.youtube.com/results?search_query=${q(n + " earnings call")}`], ["Rekomendacje analityków", `https://finviz.com/quote.ashx?t=${q(T)}`]];
        const auto = USA_JK() ? (K.m && K.m.cyclical ? `<div class="pytania" style="margin-top:12px"><div class="tick auto"><span aria-hidden="true">⚠</span><span><b>Dane sugerują cykliczność</b><small>Zysk spadał w co najmniej 2 latach z ostatnich — sprawdź, czy wyniki nie zależą od cyklu.</small></span></div></div>` : "")
            : `<div class="pytania" style="margin-top:12px"><div class="tick auto"><span class="ik" aria-hidden="true">${ikona(dzw.s).i}</span><span><b>Efekt dźwigni operacyjnej</b><small>Z danych${USA_JK() ? "" : " (krok 2)"}: ${esc(ikona(dzw.s).t.toLowerCase())}.</small></span></div>
            ${K.m && K.m.cyclical ? `<div class="tick auto"><span aria-hidden="true">⚠</span><span><b>Dane sugerują cykliczność</b><small>Zysk spadał w co najmniej 2 latach z ostatnich — sprawdź, czy wyniki nie zależą od cyklu.</small></span></div>` : ""}</div>`;
        return krokZ({ wynik: stanAI.s === "ok" ? (stanAI.czeka ? `${stanAI.czeka} pytań czeka na Twoją decyzję` : "pytania rozstrzygnięte") : stanAI.s === "stara" ? "analiza do odświeżenia (nowy kwartał)" : "brak analizy — zbierz dane z AI na górze karty", otwarty: stanAI.s !== "ok" || !!stanAI.czeka })(USA_JK() ? 1 : 5, "k4", USA_JK() ? "Teza i biznes — analiza miękka" : "Biznes i przyszłość — analiza miękka", null,
            USA_JK() ? null : `<b>Zasada:</b> kupujemy przyszłość: powtarzalne przychody, przewaga, pole do rozwoju. Tego nie ma w sprawozdaniach.`,
            `<p>Potwierdzone: <span class="licznik" id="licznik">${licznikTxt()}</span><span id="ai-reset-box">${resetHTML()}</span></p>
             ${stanAI.s === "stara" ? `<p class="uwagi">⟳ Od zapisanej odpowiedzi (${esc(my.ai_data || "")}) był nowy raport kwartalny — ocena miękka wygasa co kwartał, po konferencji zarządu. Uruchom prompt ponownie i wklej nowy JSON w miejsce starego.</p>` : stanAI.s === "brak" ? '<p class="uwagi">❔ Bez analizy miękkiej werdykt jest <b>niepotwierdzony</b> — liczby mówią, że spółka była dobra; prompt sprawdzi, czy ma też przewagę w samym biznesie.</p>' : ""}
             <p class="male">Prompt i wklejanie odpowiedzi AI: <a href="#zbierz">na górze karty, w „Najpierw zbierz dane z AI” ↑</a></p>
             <div id="ai-wynik">${aiWidok()}</div>${auto}
             <h3 style="margin-top:18px">Gdzie szukać informacji</h3><div class="linki">${linki.map(([t, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)} ↗</a>`).join("")}</div>
             <h3 style="margin-top:18px">Dziennik: prognozy i obietnice zarządu</h3>
             <p class="mut male">Notuj konkretne liczby i deklaracje z konferencji i wywiadów (z datą) — po kilku kwartałach sprawdzisz, czy zarząd je dowiózł. Zapis tylko w tej przeglądarce.</p>
             <textarea class="notatki" id="notatki" placeholder="np. 03.2026 — zarząd: wzrost przychodów powtarzalnych ok. 25% rocznie; 35+ sprzedanych robotów w roku obrotowym">${esc(my.notatki || "")}</textarea>`);
    }

    // ---------- 5. Ryzyka ----------
    const RYZYKA = [
        ["konkurent", "Wejście na rynek silnego, zagranicznego konkurenta"],
        ["regulacje", "Odgórne zmiany regulacyjne", "np. NFZ ogranicza refundację nadwykonań — konkretny, niezaprzeczalny wpływ na wyniki"],
        ["waluty", "Mocne wahania kursów walut", "przychody w euro, koszty w złotych: silny złoty może zjeść marżę (o ile spółka się nie zabezpiecza)"],
        ["wizerunek", "Wtopa wizerunkowa", "zwykle burza w internecie na tydzień czy dwa — rzadko widać ją nawet w wynikach kwartalnych"],
    ];
    function krok5() {
        if (USA_JK()) return '<div id="k5"></div>';
        const my = moje();
        const stany = Object.values(my.r || {});
        const st = stany.includes("trwale") ? "nie" : stany.includes("przejsciowe") ? "czesc" : stany.length ? "ok" : null;
        const nT = stany.filter((x) => x === "trwale").length, nP = stany.filter((x) => x === "przejsciowe").length, nO = RYZYKA.length - stany.filter(Boolean).length;
        return krokZ({ wynik: [nT ? `⚠ trwałe: ${nT}` : "", nP ? `⏳ przejściowe: ${nP}` : "", nO ? `nie ocenione: ${nO}` : "", !nT && !nP && !nO ? "żadne ryzyko nie dotyczy" : ""].filter(Boolean).join(" · ") })(6, "k5", "Ryzyka — przejściowe czy trwałe?", st,
            `<b>Zasada:</b> niepokoi tylko to, co realnie i trwale obniża przychody, zyski lub tempo rozwoju.`,
            RYZYKA.map(([k, t, o]) => `<div class="check"><span class="ik ${my.r[k] === "trwale" ? "zly" : my.r[k] === "przejsciowe" ? "uwaga" : my.r[k] ? "dobry" : "brak"}" aria-hidden="true">${my.r[k] === "trwale" ? "!" : my.r[k] === "przejsciowe" ? "◐" : my.r[k] ? "✓" : "?"}</span>
              <div class="opis">${esc(t)}${o ? `<small>${esc(o)}</small>` : ""}${(my.rd || {})[k] === "auto" ? '<small class="mut">przyjęte automatycznie z analizy AI (pewność wysoka)</small>' : ""}</div>
              <div><select data-ryzyko="${k}" aria-label="${esc(t)}"><option value="">nie oceniono</option><option value="nie"${my.r[k] === "nie" ? " selected" : ""}>nie dotyczy</option><option value="przejsciowe"${my.r[k] === "przejsciowe" ? " selected" : ""}>wpływ przejściowy</option><option value="trwale"${my.r[k] === "trwale" ? " selected" : ""}>wpływ trwały</option></select></div></div>`).join(""));
    }

    // ---------- 6. Wycena ----------
    // s. 244–246: C/Z liczymy od PROGNOZY zysku z rekomendacji domów maklerskich, skorygowanej o wypowiedzi zarządu. Prognoza zebrana przez AI
    // w kroku 5 wchodzi do wyceny sama na OBU rynkach (użytkownik, grudzień 2026: „dla USA tak samo … nie ufaj trochę analitykom, lepiej to skorygować”).
    // Kolejność: Twoje wartości > prognoza z AI > dane domyślne (oba rynki: zysk z 4 kwartałów i wzrost z historii — bez C/Z z Yahoo od grudnia 2026;
    // karta z raportu AI: jego prognoza).
    const zRaportu = (zr) => /raportu AI/.test(zr || "");
    const akcjeTeraz = () => K.m.mcap && K.m.price ? K.m.mcap / K.m.price : null;
    function stanWyceny() {
        const w = O.wycena || {}, my = moje().wycena || {}, ai = AI.prognozaWyceny(moje(), akcjeTeraz()) || {};
        const aiZ = ok(ai.zysk), aiG = ok(ai.wzrost);
        const zysk = ok(my.zysk) ? my.zysk : aiZ ? ai.zysk : w.zysk, wzrost = ok(my.wzrost) ? my.wzrost : aiG ? ai.wzrost : w.wzrost;
        const zr = ok(my.zysk) ? "Twoja wartość" : aiZ ? ai.zrodlo : w.zysk_zrodlo, gzr = ok(my.wzrost) ? "Twoja wartość" : aiG ? ai.wzrost_zrodlo : w.wzrost_zrodlo;
        const mc = K.m.mcap, p = K.m.price;
        return { zysk, wzrost, mc, p, zr, gzr, aiZ, aiG, bezPrognozy: !ok(my.zysk) && !aiZ && !zRaportu(w.zysk_zrodlo),
            wynik: M.wycena(mc, zysk, wzrost, p), wlasne: ok(my.zysk) || ok(my.wzrost) };
    }
    // P/S (kapitalizacja ÷ przychody 12 m) w czasie z medianą z 3 lat (użytkownik, grudzień 2026) — sam fakt do oceny, bez progów i punktów
    function psHTML() {
        const p = M.psSeria(K);
        if (!p) return "";
        const wykPS = WY.linia({ szer: 1100, wys: 240, x: p.d, xfmt: mies, serie: [{ v: p.ps, kolor: "var(--s1)", nazwa: "P/S", koniec: false }],
            poziomy: [{ v: p.mediana3, nazwa: "med. 3 l" }], fmt: (x) => num(x, 1), tytul: "Wskaźnik P/S (kapitalizacja ÷ przychody z 12 miesięcy)" });
        const kl = p.odMediany > 0 ? "minus" : "plus", oc = M.psOcena(p.odMediany);
        return `<div class="wyk-box" id="ps-wyk"><h3>P/S na tle mediany z 3 lat</h3>
          <p class="mut">dziś <b>${num(p.teraz, 1)}</b> · mediana z 3 lat <b>${num(p.mediana3, 1)}</b> · <b class="${kl}">${p.odMediany >= 0 ? "+" : ""}${num(p.odMediany * 100, 0)}%</b> ${p.odMediany >= 0 ? "powyżej" : "poniżej"} mediany</p>
          ${oc ? `<p class="${oc.kl}"><b>${oc.k === "tanio" ? "✓" : oc.k === "drogo" ? "⚠" : "≈"} ${esc(oc.t)}</b></p>` : ""}
          ${wykPS}
          <p class="male mut">P/S = cena × akcje ÷ przychody z 4 kwartałów, mediana z 3 lat. Poniżej mediany o ≥ 10 % = raczej dobry moment, powyżej = raczej drogo. Bez punktów.</p></div>`;
    }
    // USA: oczekiwany zwrot (metoda.oczekiwany_zwrot) — rozbicie na składniki
    function zwrotHTML() {
        const Z = O.zwrot, prog = M.PROGI.USA.zwrot;
        if (!Z) return '<p class="mut">Brak danych: średni FCF (spółki finansowe: zysk) z 3 lat ujemny albo za krótka historia.</p>';
        const zysk = Z.baza === "ni", B = zysk ? "zysk" : "FCF", PB = zysk ? "C/Z" : "P/FCF";
        const zn = (x) => `<b class="${x >= 0 ? "plus" : "minus"}">${x >= 0 ? "+" : ""}${pct(x, 1, false)}</b>`;
        return `<table class="tab-mala"><tbody>
            <tr><td>Stopa ${zysk ? "zysku" : "FCF"} <small class="mut">średni ${B} na akcję z 3 lat ÷ kurs (${PB} ${num(Z.pf, 0)})${zysk ? " — spółka finansowa: FCF miesza kredyty i depozyty" : ""}${Z.stale_akcje ? " — brak liczby akcji w raportach, przyjęta dzisiejsza" : ""}</small></td><td class="n">${zn(Z.fy)}</td></tr>
            <tr><td>Wzrost <small class="mut">przychody ${pct(Z.g5, 1, false)} rocznie (niższy z 5 i 3 lat), wygasają do ~4 % (PKB) w 10 lat</small></td><td class="n">${zn(Z.g)}</td></tr>
            <tr><td>Zmiana mnożnika <small class="mut">${ok(Z.med) ? `${PB} ${num(Z.pf, 0)} → mediana spółki ${num(Z.med, 0)} (${Z.tyg} tyg.) w 10 lat, maks. ±5 %` : "za krótka historia — bez zmiany"}</small></td><td class="n">${zn(Z.zm)}</td></tr>
            <tr><td><b>Oczekiwany zwrot rocznie</b></td><td class="n"><b class="${Z.er >= prog ? "plus" : "minus"}">${pct(Z.er, 1, false)}</b></td></tr></tbody></table>
          <p class="male mut">Krótka lista: ≥ ${num(prog * 100, 0)} % (długoterminowy zwrot akcji USA). Sygnał sprzedaży: &lt; 4 % (mniej niż obligacje USA).</p>`;
    }
    function krok6() {
        const w = O.wycena || {};
        return krokZ({ wynik: wynikWyceny(), idWyniku: "k6-wynik", otwarty: O.sprzedaz.some((c) => c.k === "przewartosciowanie" && c.s === "nie") })(USA_JK() ? 2 : 7, "k6", USA_JK() ? "Wycena — oczekiwany zwrot" : "Wycena — C/Z do prognozowanego zysku", null,
            USA_JK() ? "<b>Zasada (literatura):</b> jakość, ale bez przepłacania. Oczekiwany roczny zwrot = stopa FCF + wzrost + zmiana mnożnika (Bogle, T. Smith)."
                : `<b>Zasada:</b> C/Z = kapitalizacja ÷ prognozowany zysk. Wzrost zysku wyższy niż C/Z = wycena atrakcyjna (C/Z 20: wzrost 10% drogo, 20% odpowiednio, 30% bardzo tanio).`,
            `${USA_JK() ? zwrotHTML() + '<details class="tabela"><summary>Reguła z książki: C/Z do prognozowanego zysku (informacja)</summary>' : ""}<div class="wyc-wej">
               <label>Prognozowany zysk netto (rok do przodu), mln ${WAL === "USD" ? "USD" : "zł"}<input id="w-zysk" type="number" step="0.1"><span class="zr mut" id="w-zysk-zr">${esc(w.zysk_zrodlo || "brak danych — wpisz prognozę")}</span></label>
               <label>Długoterminowy wzrost zysku netto, % rocznie<input id="w-wzrost" type="number" step="0.5"><span class="zr mut" id="w-wzrost-zr">${esc(w.wzrost_zrodlo || "brak danych — wpisz własny szacunek")}</span></label>
               <label>Kapitalizacja i cena (z rynku)<input type="text" readonly value="${esc(kwota(K.m.mcap, WAL) + " · " + cena(K.m.price, WAL))}"><span class="zr mut">wartości wpisane przez Ciebie zapisują się w tej przeglądarce · <a href="#" id="w-reset">przywróć domyślne</a></span></label>
             </div>
             <div id="w-bez"></div>
             <div id="w-wynik"></div>
             <div class="dwa" style="margin-top:16px">
               <div class="wyk-box"><h3>Ile lat spółka „zwraca się” z zysków</h3><p class="mut">skumulowany zysk na akcję przy założonym wzroście vs dzisiejsza cena</p><div id="w-zwrot"></div></div>
               <div class="wyk-box"><h3>Kanał ±30% wokół rosnącej wartości</h3><p class="mut">uczciwa wartość = zysk na akcję × wzrost (C/Z równe wzrostowi); cena wahająca się w kanale jest naturalna</p><div id="w-kanal"></div></div>
             </div>
             <details class="tabela"><summary>Tabela zwrotu z zysków (10 lat)</summary><div id="w-tabela"></div></details>${USA_JK() ? "</details>" : ""}
             ${psHTML()}`);
    }
    // kurs (koniec miesiąca, 5 lat) i uczciwa wartość = zysk netto 12 m (bez jednorazowych zysków ponad EBIT) na akcję × wzrost × 100; akcje z roku obrotowego (hist.y[8]) albo dzisiejsze
    // wygładzenie szeregu uczciwej wartości z przeszłości (patrz rysujWycene): Gauss w logarytmach + płynne dojście do wartości „dziś”
    function kanalWygladz(v, dzis, sigma = 3, blend = 12) {
        const n = v.length;
        if (!n) return [];
        const lg = v.map(Math.log), out = lg.map((_, i) => {
            let sw = 0, sv = 0;
            for (let j = Math.max(0, i - 3 * sigma); j <= Math.min(n - 1, i + 3 * sigma); j++) { const wj = Math.exp(-((j - i) ** 2) / (2 * sigma * sigma)); sw += wj; sv += wj * lg[j]; }
            return sv / sw;
        });
        if (dzis > 0) {
            const luka = Math.log(dzis) - out[n - 1], b = Math.min(blend, n);
            for (let i = n - b; i < n; i++) { const t = (i - (n - b) + 1) / (b + 1), sm = t * t * (3 - 2 * t); out[i] += luka * sm; }
        }
        return out.map(Math.exp);
    }
    function kanalHistoria(g) {
        const c = K.ceny || {}, h = K.hist || {}, q = (h.q || []).filter((x) => x && ok(x[2])), y = (h.y || []).filter((x) => x && ok(x[8]));
        const akcjeDzis = ok(K.m.mcap) && ok(K.m.price) && K.m.price > 0 ? K.m.mcap / K.m.price : null, skA = M.skalaAkcji(K);   // ADR / klasy akcji
        const mies = new Map();
        (c.d || []).forEach((d, i) => { if (ok(c.c[i])) mies.set(d.slice(0, 7), [d, c.c[i]]); });
        const out = [];
        [...mies.values()].slice(0, -1).slice(-60).forEach(([d, cn]) => {
            const kw = q.filter((x) => x[0] <= d).slice(-4);
            if (kw.length < 4 || (Date.parse(d) - Date.parse(kw[3][0])) / 864e5 > 200) return;
            // jak domyślna prognoza: zysk netto wyższy niż EBIT (jednorazowe zyski) → EBIT po podatku
            const ni0 = kw.reduce((a, x) => a + x[2], 0), eb = kw.every((x) => ok(x[6])) ? kw.reduce((a, x) => a + x[6], 0) : null;
            const ni = ok(eb) && ni0 > eb ? eb * (1 - (RYNEK === "GPW" ? 0.19 : 0.21)) : ni0, fy = y.filter((x) => x[0] <= d).pop(), akcje = fy ? fy[8] * skA : akcjeDzis;
            if (!akcje || ni <= 0) return;
            out.push({ m: d.slice(5, 7) + "." + d.slice(0, 4), c: cn, w: ni / akcje * g * 100 });
        });
        // tylko ciągły odcinek kończący się w ostatnim miesiącu (luki w danych przerwałyby pasmo)
        return out;
    }
    const wynikWyceny = () => USA_JK() ? (O.zwrot ? `oczekiwany zwrot ${pct(O.zwrot.er, 1)} rocznie · ${O.zwrot.er >= M.PROGI.USA.zwrot ? "nie przepłacasz" : "drogo"}` : "brak danych (FCF)") : (() => { const w = stanWyceny().wynik; return w ? `C/Z ${num(w.cz, 1)} · wzrost ${pct(w.wzrost, 0, false)} rocznie · ${esc(WYCENA[w.etykieta].t.toLowerCase())}` : "brak wyceny — wpisz prognozę zysku"; })();
    function rysujWycene() {
        zpOdswiez();
        if ($("k6-wynik")) $("k6-wynik").innerHTML = wynikWyceny();
        const s = stanWyceny(), w = s.wynik;
        const zInp = $("w-zysk"), gInp = $("w-wzrost");
        if (document.activeElement !== zInp) zInp.value = ok(s.zysk) ? +(s.zysk / 1e6).toFixed(1) : "";
        if (document.activeElement !== gInp) gInp.value = ok(s.wzrost) ? +(s.wzrost * 100).toFixed(1) : "";
        $("w-zysk-zr").innerHTML = skrotHTML(s.zr || "brak danych — wpisz prognozę");
        $("w-wzrost-zr").innerHTML = skrotHTML(s.gzr || "brak danych — wpisz własny szacunek");
        const jestAI = !!aiDane();
        $("w-bez").innerHTML = s.bezPrognozy && jestAI ? `<p class="uwagi">Analiza AI nie podała prognozy zysku — wycena liczona z zysku z 4 kwartałów i wzrostu z historii. Wpisz prognozę albo skopiuj prompt jeszcze raz.</p>`
            : s.bezPrognozy ? `<p class="uwagi">Brak prognozy z rekomendacji — wycena liczona tymczasowo od zysku z ostatnich 4 kwartałów i wzrostu z historii. Autor dzieli kapitalizację przez <b>prognozę</b> zysku na rok do przodu z rekomendacji domów maklerskich, skorygowaną o wypowiedzi zarządu (s. 244–246): uruchom analizę AI w <a href="#k4">kroku 5</a> (zbiera prognozę), użyj wspólnego promptu prognoz w skanerze albo wpisz ją powyżej.</p>` : "";
        if (!w) {
            $("w-wynik").innerHTML = `<div class="uwagi">Nie da się policzyć wyceny: ${ok(s.zysk) && s.zysk <= 0 ? "spółka ma stratę — metoda dotyczy spółek zarabiających." : "brak prognozy zysku lub wzrostu. Wpisz je powyżej."}</div>`;
            ["w-zwrot", "w-kanal", "w-tabela"].forEach((id) => { $(id).innerHTML = ""; });
            krok7Wycena(null);
            return;
        }
        const et = WYCENA[w.etykieta], poz = Math.max(0, Math.min(100, w.stosunek / 2.5 * 100));
        $("w-wynik").innerHTML = `<div class="wynik"><div><small class="mut">C/Z do prognozy</small><div class="duze">${num(w.cz, 1)}</div></div>
              <div style="font-size:24px" class="mut">vs</div><div><small class="mut">wzrost zysku</small><div class="duze">${num(w.wzrost * 100, 1)}%</div></div>
              <div style="margin-left:8px">${pill(WYCENA, w.etykieta, et.t)}<div class="mut male" style="margin-top:4px">${esc(et.o)} Wzrost ÷ C/Z = ${num(w.stosunek, 2)}.</div></div></div>
            <div class="skala" role="img" aria-label="Pozycja na skali wyceny: ${esc(et.t)}">
              <div class="wsk"><b style="left:${poz}%">${num(w.stosunek, 2)}</b></div>
              <div class="tor"><i></i><i></i><i></i><i></i><i></i></div>
              <div class="opisy">${[["drogo", "drogo"], ["raczej_drogo", "raczej drogo"], ["odpowiednio", "odpowiednio"], ["atrakcyjnie", "atrakcyjnie"], ["bardzo_tanio", "bardzo tanio"]].map(([k, n]) => `<span${k === w.etykieta ? ' class="akt"' : ""}>${n}</span>`).join("")}</div>
            </div>`;
        const eps = s.p / w.cz, tab = M.tabelaZwrotu(s.p, eps, w.wzrost, 10), rokZ = tab.findIndex((r) => r.zwrot);
        $("w-zwrot").innerHTML = WY.slupki({ etykiety: tab.map((r) => "rok " + r.rok), wartosci: tab.map((r) => r.suma), kolor: "var(--s1)", fmt: (x) => cena(x, WAL), podpis: rokZ >= 0 ? [rokZ] : [9], poziom: { v: s.p, nazwa: "dzisiejsza cena " + cena(s.p, WAL) }, tytul: "Skumulowany zysk na akcję" })
            + `<p class="male">${rokZ >= 0 ? `Spółka „zwraca się” z zysku netto w trakcie <b>${rokZ + 1}. roku</b> — po 10 latach skumulowany zysk to ${num(tab[9].suma / s.p, 1)}× dzisiejszej ceny.` : `W 10 lat skumulowany zysk pokrywa tylko ${pct(tab[9].suma / s.p, 0, false)} ceny — wycena zakłada bardzo długi wzrost.`} Dla porównania: mieszkanie na wynajem z 10% rentownością zwraca się w 10 lat.</p>`;
        $("w-tabela").innerHTML = `<div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Rok</th><th class="n">Zysk na akcję</th><th class="n">Skumulowany zysk</th><th class="n">% ceny</th></tr></thead><tbody>${tab.map((r) => `<tr><td>${r.rok}</td><td class="n">${cena(r.eps, WAL)}</td><td class="n">${cena(r.suma, WAL)}</td><td class="n ${r.zwrot ? "plus" : ""}">${pct(r.suma / s.p, 0, false)}</td></tr>`).join("")}</tbody></table></div>`;
        const k = w.kanal;
        if (k) {
            // przeszłość (użytkownik, grudzień 2026: „wykres nie ma ceny akcji. A w książce miał”): kurs z ostatnich 5 lat (koniec miesiąca) w kanale
            // liczonym z ówczesnego zysku netto z 12 miesięcy na akcję × dzisiejsze założenie wzrostu; od „dziś” — z prognozy, 5 lat do przodu
            const hist = kanalHistoria(w.wzrost), np = hist.length;
            const mies_ = Array.from({ length: np + 61 }, (_, i) => i - np);
            // uczciwa wartość z historii skacze (zysk z 12 mies. zmienia się co kwartał, liczba akcji co rok) — wygładzamy ją jako interpolację:
            // średnia ważona (Gauss, σ = 3 mies.) w skali logarytmicznej, a ostatnie 12 miesięcy łagodnie (smoothstep) schodzi do dzisiejszej wartości kanału
            const wyg = kanalWygladz(hist.map((r) => r.w), k.wartosc);
            const wart = mies_.map((i) => i < 0 ? wyg[np + i] : k.wartosc * Math.pow(1 + w.wzrost, i / 12));
            const kurs = mies_.map((i) => i < 0 ? hist[np + i].c : i === 0 ? s.p : null);
            const etx = (i) => i === 0 ? "dziś" : i < 0 ? hist[np + i].m : "+" + (i / 12).toLocaleString("pl-PL", { maximumFractionDigits: 1 }) + " r.";
            const ticks = [...new Set([0, np > 24 ? Math.round(np / 2) : null, np, np + 24, np + 60].filter((x) => x !== null && x <= np + 60))];
            $("w-kanal").innerHTML = `<div class="legenda"><span style="--k:var(--s1)">kurs akcji</span><span style="--k:var(--s2)">uczciwa wartość</span><span class="pas">kanał ±30%</span><span class="przer" style="--k:var(--tekst2)">cena dziś (zakupu)</span></div>`
                + WY.linia({ x: mies_, xfmt: etx, xTicks: ticks,
                    // jak wykres z s. 234: kanał przerywany z wartościami na końcu, kropkowana cena zakupu (dziś), punkt, w którym dół kanału ją przebija
                    serie: [{ v: wart.map((x) => x * 1.3), kolor: "var(--s1)", nazwa: "góra kanału", przer: true, szer: 1 },
                        { v: wart.map((x) => x * 0.7), kolor: "var(--s1)", nazwa: "dół kanału", przer: true, szer: 1 },
                        { v: wart, kolor: "var(--s2)", nazwa: "uczciwa wartość" }, { v: kurs, kolor: "var(--s1)", nazwa: "kurs" }],
                    pasmo: { dol: wart.map((x) => x * 0.7), gora: wart.map((x) => x * 1.3) },
                    poziomy: [{ v: s.p, nazwa: "" }],
                    punkty: k.lata_dol > 0 && k.lata_dol <= 5 ? [{ i: np + Math.round(k.lata_dol * 12), v: s.p, tekst: `po ${num(k.lata_dol, 1)} r.` }] : [],
                    fmt: (x) => cena(x, WAL), tytul: "Kurs akcji w kanale wartości", log: Math.max(...wart) / Math.min(...wart.concat(kurs.filter(ok))) > 8 })
                + (np ? przyp("Jak liczony jest kanał przed „dziś”", `Do „dziś”: kanał z zysku netto 12 m na akcję × dzisiejszy wzrost (${num(w.wzrost * 100, 1)}%); od „dziś”: z prognozy. Linia jest wygładzona.`) : "")
                + `<p class="male">Uczciwa wartość dziś: <b>${cena(k.wartosc, WAL)}</b> (kanał ${cena(k.dol, WAL)} – ${cena(k.gora, WAL)}); za 5 lat ${cena(wart[wart.length - 1], WAL)}, dół kanału ${cena(wart[wart.length - 1] * 0.7, WAL)} = ${pct(wart[wart.length - 1] * 0.7 / s.p - 1, 0)} od dzisiejszej ceny. ${k.lata_dol === 0 ? "Dzisiejsza cena jest <b>poniżej dołu kanału</b> — nawet przy najgorszym sentymencie wartość jest wyższa." : `Dół kanału przebija dzisiejszą cenę po <b>${num(k.lata_dol, 1)} roku</b> — wtedy nawet przy najgorszym sentymencie bylibyśmy na plusie.`}</p>`;
        } else $("w-kanal").innerHTML = '<p class="mut">Kanał wymaga dodatniego wzrostu.</p>';
        krok7Wycena(w);
    }

    // ---------- 7. Kiedy sprzedawać ----------
    // USA: sygnały sprzedaży z modelu jakości — teza złamana (mierniki z AI), jakość spada (flagi, słaby wynik, wzrost < 10 %),
    // wyniki kwartalne poniżej roku wcześniej, wycena wyprzedza wartość o lata
    const JK_OBSERWUJ = 50;           // = metoda.JAKOSC_OBSERWUJ
    function sygnalyUSA() {
        const J = O.jakosc, nd = O.sprzedaz[0];
        const l = [];
        if (flagiPotw().length) l.push("czerwona flaga potwierdzona przez AI");
        if (ok(J.wynik) && J.wynik < JK_OBSERWUJ) l.push("jakość poniżej 50");
        Object.entries(J.war || {}).filter(([, s]) => s === "nie").forEach(([k]) => l.push({ roic: "zwrot poniżej kosztu kapitału", stale: "zwrot nietrwały", wzrost: "zysk lub przychody spadają" }[k]));
        if ((O.sprzedaz[1] || {}).s === "nie") l.push("oczekiwany zwrot < 4 %");
        if (nd && nd.s === "nie") l.push("słabsze kwartały");
        const dz = (aiDane() || {}).dowozi;
        if (dz && dz.ocena === "nie") l.push("zarząd nie dowozi");
        return l;
    }
    function zlamanieHTML() {
        const a = aiDane(), z = (a && a.zlamanie) || [], kto = (x) => a.modele && a.modele.length > 1 ? `<small class="mut">${esc(x.model)}</small> ` : "";
        return z.length ? `<div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Co złamie tezę</th><th>Miernik</th><th>Próg</th><th>Kiedy</th></tr></thead><tbody>${z.map((x) =>
            `<tr><td>${kto(x)}${esc(x.zdarzenie)}</td><td>${esc(x.miernik)}</td><td><b>${esc(x.prog)}</b></td><td class="mut">${esc(x.kiedy)}</td></tr>`).join("")}</tbody></table></div>`
            : '<p class="mut male">Mierniki złamania tezy poda analiza AI (<a href="#zbierz">prompt na górze karty</a>).</p>';
    }
    function krok7USA(wykQ, wykE, tab, maE, nd, nde) {
        const J = O.jakosc, syg = sygnalyUSA();
        const st = (b) => b == null ? "brak" : b ? "ok" : "nie";
        const nazwy = J.flagi.map((f) => (M.JAKOSC_FLAGI[f] || f)).join(", ");
        return krokZ({ wynik: syg.length ? `⚠ ${syg.join(" · ")}` : "teza i jakość bez sygnałów sprzedaży", otwarty: !!syg.length })(3, "k7", "Kiedy sprzedawać — teza i jakość", null, null,
            `<h3>Teza</h3>${zlamanieHTML()}
             <div id="k7-zapowiedzi">${zapowiedziHTML()}</div>
             <h3 style="margin-top:14px">Jakość</h3>
             ${check({ n: "Bez czerwonej flagi potwierdzonej przez AI", s: flagiPotw().length ? "nie" : J.flagi.length && Object.values(flagiSt()).some((x) => x !== "wyjasniona") ? "czesc" : "ok" }, J.flagi.length ? "⚑ " + J.flagi.length : "brak", J.flagi.length ? esc(nazwy) + ' — <a href="#kjak">sekcja J</a>; potwierdzona przez AI = sygnał sprzedaży' : "flaga = sygnał, że jakość się psuje — rozstrzyga AI", SPRZEDAZ)}
             ${check({ n: "Jakość co najmniej 50 / 100", s: st(ok(J.wynik) ? J.wynik >= JK_OBSERWUJ : null) }, ok(J.wynik) ? num(J.wynik, 0) + " / 100" : "–", "spadek do dolnej połowy spółek USA = biznes traci przewagę", SPRZEDAZ)}
             ${check({ n: "Warunki jakości nadal spełnione", s: Object.values(J.war || {}).includes("nie") ? "nie" : "ok" }, "", "ROIC ponad koszt kapitału, trwale; zysk i przychody na akcję rosną (sekcja J)", SPRZEDAZ)}
             ${check(O.sprzedaz[1], ok(O.sprzedaz[1].v) ? pct(O.sprzedaz[1].v, 1) : "–", "akcje obiecują mniej niż obligacje skarbowe — „kosmicznie wysoka cena” (krok 2)", SPRZEDAZ)}
             <h3 style="margin-top:14px">Wyniki kwartalne</h3>
             <div class="dwa"><div class="wyk-box"><h3>Przychody r/r</h3>${wykQ}</div><div class="wyk-box"><h3>${maE ? "EBIT" : "Zysk netto"} r/r</h3>${wykE}</div></div>
             <details class="tabela"><summary>Tabela kwartałów</summary>${tab}</details>
             ${check(nd, nde, `kwartały z ostatnich 4 słabsze niż rok wcześniej (3+ = sygnał, chyba że teza dalej działa)`, SPRZEDAZ)}
             <div id="k7-wycena"></div>
             <ul class="male mut"><li>Sprzedaj, gdy miernik tezy przekroczy próg albo pojawi się czerwona flaga.</li><li>Słabszy kwartał przy działającej tezie to jeszcze nie powód.</li><li>Wycena daleko przed wartością — zmniejszaj pozycję stopniowo.</li></ul>`);
    }
    function krok7() {
        const kw = O.kwartaly || [], [nd] = O.sprzedaz;
        const k = (x) => !ok(x) ? "mut" : x >= 0 ? "plus" : "minus";
        const maE = kw.some((r) => ok(r.ebit_rr));
        const tab = kw.length ? `<div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Kwartał (koniec)</th><th class="n">Przychody</th><th class="n">r/r</th><th class="n">EBIT</th><th class="n">r/r</th><th class="n">Zysk netto</th><th class="n">r/r</th></tr></thead><tbody>${kw.map((r) =>
            `<tr><td>${mies(r.kw)}</td><td class="n">${kwota(r.przychody, WAL)}</td><td class="n ${k(r.przychody_rr)}">${pct(r.przychody_rr)}</td><td class="n">${kwota(r.ebit, WAL)}</td><td class="n ${k(r.ebit_rr)}">${pct(r.ebit_rr)}</td><td class="n mut">${kwota(r.zysk, WAL)}</td><td class="n mut">${pct(r.zysk_rr)}</td></tr>`).join("")}</tbody></table></div>` : '<p class="mut">Brak danych kwartalnych.</p>';
        const wykQ = kw.length ? WY.slupki({ etykiety: kw.map((r) => mies(r.kw)), wartosci: kw.map((r) => ok(r.przychody_rr) ? r.przychody_rr : null), kolor: "var(--s1)", fmt: (x) => pct(x, 0), podpis: [kw.length - 1], tytul: "Dynamika przychodów r/r", wys: 160, limit: [-1, 1.5] }) : "";
        const wykE = kw.length ? WY.slupki({ etykiety: kw.map((r) => mies(r.kw)), wartosci: kw.map((r) => maE ? (ok(r.ebit_rr) ? r.ebit_rr : null) : (ok(r.zysk_rr) ? r.zysk_rr : null)), kolor: "var(--s2)", fmt: (x) => pct(x, 0), podpis: [kw.length - 1], tytul: maE ? "Dynamika EBIT r/r" : "Dynamika zysku netto r/r", wys: 160, limit: [-1, 1.5] }) : "";
        const nde = Array.isArray(nd.v) ? `${nd.v[0]} z ${nd.v[1]}` : "–";
        if (USA_JK()) return krok7USA(wykQ, wykE, tab, maE, nd, nde);
        return krokZ({ wynik: O.sygnaly ? `⚠ sygnały sprzedaży: ${O.sygnaly}` : "brak sygnałów sprzedaży", otwarty: !!O.sygnaly })(8, "k7", "Kiedy sprzedawać", null,
            `<b>Zasada:</b> sprzedaż tylko gdy 3–4 kwartały spółka nie dowozi albo wzrost przestał być prawdziwy; wycena nieuzasadniona nawet optymistycznie = zmniejszamy pozycję.`,
            `<div class="dwa"><div class="wyk-box"><h3>Przychody — kwartał do kwartału sprzed roku</h3><p class="mut">czy spółka utrzymała trend wzrostu wyników? spadek na czerwono</p>${wykQ}</div>
               <div class="wyk-box"><h3>${maE ? "Zysk operacyjny (EBIT)" : "Zysk netto"} — kwartał do kwartału sprzed roku</h3><p class="mut">${maE ? "EBIT, nie zysk netto: odsetki, podatki i jednorazowe pozycje nie mówią o rozwoju biznesu" : "brak kwartalnego EBIT w danych"}</p>${wykE}</div></div>
             <details class="tabela"><summary>Tabela kwartałów (przychody, EBIT, zysk netto r/r)</summary>${tab}</details>
             ${check(nd, nde, `kwartały z ostatnich 4, w których ${maE ? "przychody lub zysk operacyjny (EBIT)" : "przychody lub zysk netto"} były niższe niż rok wcześniej (3+ = sygnał). Dane mogą być po prostu cyklicznie gorsze — o sprzedaży decyduje porównanie z zapowiedziami zarządu`, SPRZEDAZ)}
             <div id="k7-zapowiedzi">${zapowiedziHTML()}</div>
             <div id="k7-wycena"></div>
             <details class="uwagi"><summary><b>📖 Pamiętaj (z książki)</b> <span class="mut male">— 4 zasady przy sprzedaży</span></summary><ul>
               <li>Jeśli rdzeń biznesu pozostaje zdrowy (np. rośnie liczba otwieranych sklepów), można przymknąć oko na 3–4 kwartały gorszych wyników.</li>
               <li>O sprzedaży najczęściej decyduje to, że wyniki wyraźnie różnią się od zeszłorocznych zapowiedzi zarządu — porównaj z dziennikiem w kroku 5.</li>
               <li>Sam wzrost udziału spółki w portfelu to za mało — ale jeśli towarzyszy mu mocne przewartościowanie, zmniejszaj pozycję stopniowo.</li>
               <li>W portfelu 12–15 spółek jedna często odpowiada za większość zysku i rekompensuje nieudane inwestycje.</li></ul></details>`);
    }
    // s. 249–250: najczęstszy powód sprzedaży — wyniki z 3–4 kwartałów wyraźnie odbiegają od zeszłorocznych zapowiedzi zarządu (ocena z AI, krok 5)
    function zapowiedziHTML() {
        const a = aiDane(), dz = a && a.dowozi;
        const S = { tak: "ok", czesciowo: "czesc", nie: "nie" };
        const SL = Object.assign({}, SPRZEDAZ, { czesc: { t: "Częściowo", k: "uwaga", i: "◐" } });
        const c = { n: "Wyniki zgodne z zapowiedziami zarządu z ostatnich 3–4 kwartałów", s: dz ? S[dz.ocena] || "brak" : "brak" };
        const wart = dz ? ({ tak: "dowozi", czesciowo: "częściowo", nie: "nie dowozi", nie_wiem: "nie wiem" })[dz.ocena] + (ok(dz.kwartaly) ? ` <small class="mut">${num(dz.kwartaly, 0)} z 4 kw. poniżej</small>` : "") : "–";
        return check(c, wart, dz ? esc(dz.uzasadnienie) + ' <span class="mut">— ocena AI z kroku 5, sprawdź z dziennikiem obietnic</span>'
            : "porównanie wyników z zapowiedziami zarządu zbiera analiza AI w <a href=\"#k4\">kroku 5</a>; jeśli rdzeń biznesu rośnie zgodnie z planem, słabsze kwartały to jeszcze nie powód do sprzedaży", SL);
    }
    function krok7Wycena(w) {
        const el = $("k7-wycena"); if (!el) return;
        const lata = w ? w.wyprzedza_lat : null;
        const c = { n: "Wycena wyprzedza wartość o kilka lat nawet w optymistycznym scenariuszu", s: lata == null ? "brak" : lata >= M.LATA_WYPRZEDZENIA ? "nie" : "ok" };
        el.innerHTML = check(c, lata == null ? "–" : lata === 0 ? "nie wyprzedza" : num(lata, 1) + " lat", `ile lat wzrostu (optymistycznie: wzrost × ${num(M.OPTYMIZM, 2)}) potrzeba, by uczciwa wartość dogoniła dzisiejszą cenę; ${M.LATA_WYPRZEDZENIA}+ lata = sygnał`, SPRZEDAZ);
    }

    // ---------- nagłówek i podsumowanie ----------
    // krótka lista (s. 221–251) — te same warunki co w skanerze; wycena z Twoimi założeniami z kroku 7
    function krotkaHTML(w) {
        const sz = (O.sprzedaz || []).map((c) => c.s);
        if (w && sz.length > 1 && !USA_JK()) sz[1] = w.wyprzedza_lat == null ? "brak" : w.wyprzedza_lat >= M.LATA_WYPRZEDZENIA ? "nie" : "ok";   // Twoja wycena z kroku 7
        const r = { ...jkPola(), wd: O.werdykt, wr: O.lata.map((x) => x.przychody), h: O.historia.map((c) => c.s), et: w ? w.etykieta : null, sp: O.sygnaly,
            fz: ((O.sprawozdania && O.sprawozdania.kontrole) || []).map((c) => c.s), sz };
        const k = M.krotka(r), brak = M.KROTKA.filter((x) => x.k in k && !k[x.k]);
        if (flagiPotw().length) brak.push({ k: "flaga", n: "Bez czerwonej flagi potwierdzonej przez AI" });
        return `<div class="krotka ${brak.length ? "" : "tak"}"><b>${brak.length ? "Poza krótką listą" : "✓ Na krótkiej liście"}</b>
          <span class="mut male"> — ${brak.length ? "brakuje: " + brak.map((x) => esc(x.k === "spelnia" && O.jakosc ? "jakościowa" : x.k === "flaga" ? "czerwona flaga potwierdzona przez AI" : x.n.toLowerCase())).join("; ") : (O.jakosc ? "jakościowa, dowozi wyniki, wycena w normie — teraz teza (krok 1) i co ją złamie (krok 3)." : "wszystkie mierzalne wytyczne z książki spełnione — przeanalizuj biznes i ryzyka (kroki 5–6).")} <span class="krotka-uw" title="${O.jakosc ? `USA: jakościowa (Jakość ≥ ${SILNIK.JAKOSC_SPELNIA}, wzrost ≥ 10 %), wyniki dowożone, wycena nie wyprzedza wartości o lata, bez czerwonej flagi potwierdzonej przez AI.` : "Spełnia metodę, dźwignia operacyjna, zobowiązania < 2× kapitał, płynność > 1, wyniki dowożone, wycena nie wyprzedza wartości o lata (s. 221–266)."}">ⓘ warunki</span></span></div>`;
    }
    // Układ karty (użytkownik, grudzień 2026: „podstawowe operacje i podstawowe dane o spółce … po lewej stronie, a po prawej wszystkie szczegółowe
    // analizy”): lewy panel przyklejony przy przewijaniu (na telefonie i węższym ekranie — na górze), w nim werdykt, przyciski, liczby i mapa kroków.
    // „Za / przeciw” w lewym panelu — z naszych liczb, Twoich decyzji w kroku 5 i ryzyk z kroku 6, bez nowego zapytania AI (użytkownik, grudzień 2026:
    // wybrał podsumowanie z reguł zamiast osobnego promptu). Najwyżej 3 punkty z każdej strony, w kolejności ważności.
    const ZP_MAX = 3;
    function zaPrzeciw() {
        const za = [], przeciw = [], w = stanWyceny().wynik, my = moje(), ryz = AI.ryzykaWpisu(my), stM = stanMiekki();
        const c = (l, k) => (l || []).find((x) => x.k === k) || {};
        const sk = O.skaner || [], hi = O.historia || [], spr = (O.sprawozdania || {}).kontrole || [];
        const decyzje = (v) => AI.PYT_DECYZJE.filter(([k]) => AI.rozstrzygniecie(my, k) === v).map(([, n]) => n.toLowerCase());
        if (USA_JK()) {
            // USA: filary jakości, flagi, wzrost, teza (Twoje decyzje), wycena i sygnały sprzedaży z modelu jakości
            const J = O.jakosc, F = M.JAKOSC_FILARY, fil = Object.keys(F).filter((f) => ok(J.filary[f]));
            const fs = flagiSt(), syg = sygnalyUSA().filter((x) => x !== "czerwona flaga potwierdzona przez AI");
            const fP = J.flagi.filter((f) => fs[f] === "potwierdzona"), fC = J.flagi.filter((f) => fs[f] === "czeka" || fs[f] === "sprawdz");
            if (fP.length) przeciw.push("Czerwona flaga potwierdzona przez AI: " + fP.map((f) => (M.JAKOSC_FLAGI[f] || f).toLowerCase()).join(", "));
            if (fC.length) przeciw.push("Czerwona flaga do wyjaśnienia: " + fC.map((f) => (M.JAKOSC_FLAGI[f] || f).toLowerCase()).join(", "));
            if (syg.length) przeciw.push("Sygnał sprzedaży: " + syg.join(", "));
            const nieU = decyzje("nie");
            if (nieU.length) przeciw.push("Twoje „nie” w tezie: " + nieU.join(", "));
            const slabe = fil.filter((f) => J.filary[f] < 40);
            if (slabe.length) przeciw.push("Słabe filary: " + slabe.map((f) => `${F[f].n.toLowerCase()} ${num(J.filary[f], 0)}`).join(", "));
            const Z = O.zwrot, pZ = M.PROGI.USA.zwrot;
            if (Z && Z.er < pZ) przeciw.push(`Wycena: oczekiwany zwrot ${pct(Z.er, 1)} rocznie — poniżej ${num(pZ * 100, 0)} %`);
            if (stM.s !== "ok") przeciw.push(stM.s === "stara" ? "Teza do odświeżenia po nowym kwartale (krok 1)" : "Teza jeszcze niesprawdzona — brak analizy AI (krok 1)");
            const takU = decyzje("tak");
            if (takU.length) za.push("Potwierdziłeś w tezie: " + takU.slice(0, 3).join(", ") + (takU.length > 3 ? ` i ${takU.length - 3} więcej` : ""));
            const mocne = fil.filter((f) => J.filary[f] >= 70).sort((x, y) => J.filary[y] - J.filary[x]);
            if (ok(J.wynik) && J.wynik >= SILNIK.JAKOSC_SPELNIA) za.push(`Jakość ${num(J.wynik, 0)} / 100 — w górnych ${num(100 - J.wynik, 0)} % spółek USA`);
            if (mocne.length) za.push("Mocne filary: " + mocne.map((f) => `${F[f].n.toLowerCase()} ${num(J.filary[f], 0)}`).join(", "));
            const sk0 = (O.skaner || [])[0] || {};
            if (sk0.s === "ok" && ok(sk0.v)) za.push(`Przychody na akcję ${pct(sk0.v, 1)} rocznie przez 5 lat`);
            const WARP = { roic: J.grupa === "fin" ? "ROE poniżej 10 %" : "ROIC poniżej kosztu kapitału (8 %)", stale: "Zwrot ponad koszt kapitału nie jest trwały (< 80 % lat)", wzrost: "Zysk lub przychody na akcję spadają (5 lat)" };
            Object.entries(J.war || {}).filter(([, st]) => st === "nie").forEach(([k]) => przeciw.unshift(WARP[k]));
            if (Z && Z.er >= pZ) za.push(`Wycena: oczekiwany zwrot ${pct(Z.er, 1)} rocznie (stopa ${Z.baza === "ni" ? "zysku" : "FCF"} ${pct(Z.fy, 1)} + wzrost + mnożnik)`);
            return { za: za.slice(0, ZP_MAX), przeciw: przeciw.slice(0, ZP_MAX), wiecejZa: Math.max(0, za.length - ZP_MAX), wiecejPrzeciw: Math.max(0, przeciw.length - ZP_MAX) };
        }
        // przeciw: sygnały sprzedaży, ryzyka trwałe, droga wycena, niespełnione warunki, Twoje „nie”
        // przewartościowanie liczone od Twojej wyceny (jak w kroku 8), nie od domyślnej z danych
        const syg = (O.sprzedaz || []).filter((x) => x.s === "nie" && x.k !== "przewartosciowanie").map((x) => x.n);
        if (w && w.wyprzedza_lat != null && w.wyprzedza_lat >= M.LATA_WYPRZEDZENIA) syg.push("wycena wyprzedza wartość o kilka lat");
        if (syg.length) przeciw.push("Sygnał sprzedaży: " + syg.join("; ").toLowerCase());
        if (ryz.trwale.length) przeciw.push("Ryzyko trwałe: " + ryz.trwale.join(", ").toLowerCase());
        if (w && (w.etykieta === "drogo" || w.etykieta === "raczej_drogo")) przeciw.push(`Wycena: ${WYCENA[w.etykieta].t.toLowerCase().replace(/^wycena /, "")} (C/Z ${num(w.cz, 1)} przy wzroście ${num(w.wzrost * 100, 0)}%)`);
        sk.filter((x) => x.s === "nie").forEach((x) => przeciw.push("Skaner: " + x.n.toLowerCase()));
        hi.filter((x) => x.s === "nie").forEach((x) => przeciw.push(x.n));
        spr.filter((x) => x.s === "nie").forEach((x) => przeciw.push(x.n));
        const nie = decyzje("nie");
        if (nie.length) przeciw.push("Twoje „nie” w kroku 5: " + nie.join(", "));
        if (ryz.przejsciowe.length) przeciw.push("Ryzyko przejściowe: " + ryz.przejsciowe.join(", ").toLowerCase() + " — może warto poczekać");
        if (stM.s !== "ok") przeciw.push(stM.s === "stara" ? "Analiza biznesu do odświeżenia po nowym kwartale (krok 5)" : "Biznes jeszcze nieoceniony — brak analizy miękkiej (krok 5)");
        // za: skaner, regularny wzrost, dźwignia, wycena, gotówka, Twoje „tak”
        const tak = decyzje("tak");
        if (tak.length) za.push("Potwierdziłeś w kroku 5: " + tak.slice(0, 3).join(", ") + (tak.length > 3 ? ` i ${tak.length - 3} więcej` : ""));
        if (w && (w.etykieta === "bardzo_tanio" || w.etykieta === "atrakcyjnie")) za.push(`Wycena: ${WYCENA[w.etykieta].t.toLowerCase().replace(/^wycena /, "")} (C/Z ${num(w.cz, 1)} przy wzroście ${num(w.wzrost * 100, 0)}%)`);
        if (O.skaner_ok === 4) za.push(`Skaner 4 z 4 — przychody na akcję ${pct(c(sk, "przychody").v, 1)}, EBIT ${pct(c(sk, "ebit").v, 1)} rocznie przez 5 lat`);
        const rp = c(hi, "reg_przychody"), re = c(hi, "reg_ebit");
        if (rp.s === "ok" && Array.isArray(rp.v)) za.push(`Przychody rosły ${rp.v[0]} z ${rp.v[1]} lat${re.s === "ok" && Array.isArray(re.v) ? `, EBIT ${re.v[0]} z ${re.v[1]}` : ""}`);
        const dz = c(hi, "dzwignia");
        if (dz.s === "ok" && Array.isArray(dz.v)) za.push(`Rośnie marża operacyjna: ${num(dz.v[0] * 100, 1)}% → ${num(dz.v[1] * 100, 1)}%`);
        if (c(spr, "zysk_gotowka").s === "ok" && ["ok", "nd"].includes(c(spr, "dlug_kapital").s)) za.push("Zysk potwierdzony gotówką (CFO), zadłużenie w normie");
        if (w && w.etykieta === "odpowiednio") za.push(`Wycena odpowiednia (C/Z ${num(w.cz, 1)} przy wzroście ${num(w.wzrost * 100, 0)}%)`);
        return { za: za.slice(0, ZP_MAX), przeciw: przeciw.slice(0, ZP_MAX), wiecejZa: Math.max(0, za.length - ZP_MAX), wiecejPrzeciw: Math.max(0, przeciw.length - ZP_MAX) };
    }
    function zaPrzeciwHTML() {
        const z = zaPrzeciw(), li = (l) => l.map((x) => `<li>${esc(x)}</li>`).join("");
        return `<div class="zp-kol"><b class="plus">Za</b>${z.za.length ? `<ul>${li(z.za)}</ul>` : '<p class="mut">—</p>'}${z.wiecejZa ? `<small class="mut">+${z.wiecejZa} więcej w krokach</small>` : ""}</div>
          <div class="zp-kol"><b class="minus">Przeciw</b>${z.przeciw.length ? `<ul>${li(z.przeciw)}</ul>` : '<p class="mut">—</p>'}${z.wiecejPrzeciw ? `<small class="mut">+${z.wiecejPrzeciw} więcej w krokach</small>` : ""}</div>
          <small class="mut zp-uw">Z naszych liczb i Twoich decyzji — bez nowego zapytania AI. Nie zmienia werdyktu.</small>`;
    }
    // ← → między spółkami listy, którą ostatnio oglądałeś w skanerze (fundamenta_nawigacja_v1 zapisuje skaner)
    function nawigacja() {
        const n = load("fundamenta_nawigacja_v1", null);
        if (!n || n.rynek !== RYNEK || !Array.isArray(n.t)) return null;
        const i = n.t.indexOf(T);
        return i < 0 ? null : { i, ile: n.t.length, nazwa: n.nazwa || "lista ze skanera", prev: n.t[i - 1] || null, next: n.t[i + 1] || null };
    }
    /** Następny raport okresowy (m.raport z danych): data + skąd (spółka, szacunek Yahoo, termin ustawowy) → link do kalendarza. */
    const raportHTML = () => {
        const r = (K.m || {}).raport, opis = { potw: "potwierdzony", szac: "szacunek", termin: "najpóźniej" };
        return r && r[0] ? ` · <a href="kalendarz.html" title="Nowe liczby w Fundamenta w pierwszą sobotę po raporcie">następny raport ${esc(r[0])} (${opis[r[1]] || "?"})</a>` : "";
    };
    const linkSpolki = (t) => "spolka.html?t=" + encodeURIComponent(t) + "&r=" + RYNEK.toLowerCase();
    function nawigacjaHTML() {
        const n = nawigacja();
        if (!n) return "";
        return `<nav class="bok-naw" aria-label="Poprzednia i następna spółka z listy skanera">
          ${n.prev ? `<a href="${esc(linkSpolki(n.prev))}" id="naw-p" title="Poprzednia spółka (klawisz ←)">← ${esc(n.prev)}</a>` : "<span></span>"}
          <small class="mut" title="Lista ze skanera: ${esc(n.nazwa)}">${n.i + 1} z ${n.ile}<br>${esc(n.nazwa)}</small>
          ${n.next ? `<a href="${esc(linkSpolki(n.next))}" id="naw-n" title="Następna spółka (klawisz →)">${esc(n.next)} →</a>` : "<span></span>"}
        </nav>`;
    }
    function podlaczNawigacje() {
        document.addEventListener("keydown", (e) => {
            if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
            if (e.target.closest && e.target.closest("input, textarea, select, [contenteditable]")) return;
            const a = $(e.key === "ArrowLeft" ? "naw-p" : "naw-n");
            if (a) location.href = a.href;
        });
    }
    const MAPA_ST = { dobry: "spełnione", uwaga: "częściowo", zly: "nie spełnia", brak: "brak danych", neutr: "do oceny" };
    // części panelu zależne od wyceny i analizy miękkiej — odświeżane po każdej zmianie (bokOdswiez), nie tylko przy otwarciu karty
    // (grudzień 2026: po wklejeniu prognozy z AI panel pokazywał starą wycenę „drogo”, a krok 7 już „bardzo tanio”)
    function zdanieBoku(w) {
        if (USA_JK() && flagiPotw().length) return "AI potwierdziło czerwoną flagę — spółka odpada z krótkiej listy (sekcja J).";
        if (USA_JK() && O.jakosc.flagi.length && O.werdykt !== "odrzuc") return "Czerwona flaga do wyjaśnienia — prompt AI pyta, czy ma uzasadnienie (sekcja J).";
        if (USA_JK()) return O.werdykt === "spelnia" ? "Spółka jakościowa w liczbach. Teraz teza: dlaczego za 5 lat będzie zarabiać więcej i co może ją złamać (krok 1)."
            : ok(O.jakosc.wynik) && O.jakosc.wynik >= SILNIK.JAKOSC_SPELNIA ? (Object.values(O.jakosc.war || {}).includes("nie")
                ? "Wysoka jakość, ale nie spełnia warunku jakościowej (sekcja J)." : "Wysoka jakość.")
            : `Jakość poniżej progu ${SILNIK.JAKOSC_SPELNIA} — sprawdź słabe filary.`;
        return O.werdykt === "spelnia" && w ? `Historia przemawia za spółką. Wycena: ${WYCENA[w.etykieta].t.toLowerCase().replace(/^wycena /, "")} (C/Z ${num(w.cz, 1)} przy wzroście ${num(w.wzrost * 100, 0)}%). Teraz zrozum biznes (krok 5) i ryzyka (krok 6).` : WERDYKT[O.werdykt].o;
    }
    function liczbyBoku(w) {
        const m = K.m, zAI = stanWyceny().aiZ && !ok((moje().wycena || {}).zysk);
        if (USA_JK()) {
            const J = O.jakosc, v = (k) => (J.wsk.find((x) => x.k === k) || {}).v;
            return `<div class="liczba"><small>Jakość <a href="#kjak">J</a></small><b class="${{ ok: "plus", nie: "minus" }[M.jakoscKlasa(J.wynik)] || ""}">${ok(J.wynik) ? num(J.wynik, 0) : "–"} / 100</b></div>
            <div class="liczba"><small>Czerwone flagi</small><b class="${flagiPotw().length ? "minus" : J.flagi.length ? "" : "plus"}">${J.flagi.length ? "⚑ " + J.flagi.length + (flagiPotw().length ? " potwierdzone" : " do wyjaśnienia") : "brak"}</b></div>
            <div class="liczba"><small>${J.grupa === "fin" ? "ROE" : "ROIC"} (3 lata) <a href="#kj_rentownosc">A</a></small><b>${M.jakoscWart(J.grupa === "fin" ? "roe" : "roic", v(J.grupa === "fin" ? "roe" : "roic"))}</b></div>
            <div class="liczba"><small>Przychody / akcję 5 l <a href="#kj_wzrost">C</a></small><b>${M.jakoscWart("wzrost5", v("wzrost5"))}</b></div>
            <div class="liczba"><small>Cena</small><b>${cena(m.price, WAL)}</b></div>
            <div class="liczba"><small>Kapitalizacja</small><b>${kwota(m.mcap, WAL)}</b></div>
            <div class="liczba"><small>C/Z do prognozy${zAI ? ' <span class="ai-zn" title="Od prognozy zysku zebranej przez AI">AI</span>' : ""}</small><b>${w ? num(w.cz, 1) : "–"}</b></div>
            <div class="liczba"><small>Kurs 12 m</small><b class="${ok(O.kurs && O.kurs.r1) ? (O.kurs.r1 >= 0 ? "plus" : "minus") : ""}">${ok(O.kurs && O.kurs.r1) ? pct(O.kurs.r1, 0) : "–"}</b></div>`;
        }
        return `<div class="liczba"><small>Cena</small><b>${cena(m.price, WAL)}</b></div>
            <div class="liczba"><small>Kapitalizacja</small><b>${kwota(m.mcap, WAL)}</b></div>
            <div class="liczba"><small>C/Z do prognozy${zAI ? ' <span class="ai-zn" title="Od prognozy zysku zebranej przez AI (krok 7)">AI</span>' : ""}</small><b>${w ? num(w.cz, 1) : "–"}</b></div>
            <div class="liczba"><small>Wzrost zysku</small><b>${w ? num(w.wzrost * 100, 1) + "%" : "–"}</b></div>
            <div class="liczba"><small>Zwrot z zysków</small><b>${w && w.zwrot_lat ? w.zwrot_lat + ". rok" : "–"}</b></div>
            ${(() => { const c = (((O.sprawozdania || {}).kontrole) || []).find((x) => x.k === "roce"), z = zwroty(), ost2 = (k) => [...z.map((x) => x[k])].reverse().find(ok);
                const kl = c && c.s === "ok" ? "plus" : c && c.s === "nie" ? "minus" : "";
                return `<div class="liczba"><small title="Zysk operacyjny ÷ (aktywa − zobowiązania krótkoterminowe); nasz próg 25% = punkt w „Warunki” (krok 3)">ROCE <a href="#kfin">krok 3</a></small><b class="${kl}">${c && c.s === "nd" ? "nie dotyczy" : c && ok(c.v) ? pct(c.v, 1, false) : "–"}</b></div>
            <div class="liczba"><small title="Ostatni rok obrotowy; akceptujesz je w kroku 5">ROIC / ROE <a href="#k4">krok 5</a></small><b>${finansowaSp() ? "–" : ok(ost2("roic")) ? pct(ost2("roic"), 0, false) : "–"} / ${ok(ost2("roe")) ? pct(ost2("roe"), 0, false) : "–"}</b></div>`; })()}
            <div class="liczba"><small>Kurs 12 m</small><b class="${ok(O.kurs && O.kurs.r1) ? (O.kurs.r1 >= 0 ? "plus" : "minus") : ""}">${ok(O.kurs && O.kurs.r1) ? pct(O.kurs.r1, 0) : "–"}</b></div>`;
    }
    function mapaBoku(w, stM) {
        const kroki = [["Skaner", O.skaner_ok === 4 ? "dobry" : O.skaner_ok === 3 ? "uwaga" : "zly"],
            ["Historia", ikona(zbiorczy(O.historia.slice(0, 3).map((c) => c.s))).k],
            ["Sprawozdania", O.sprawozdania ? ikona(zbiorczy(O.sprawozdania.kontrole.map((c) => c.s))).k : "brak"], ["Kurs", ikona(O.historia[3].s).k],
            ["Biznes", stM.s === "ok" ? (stM.czeka ? "uwaga" : "dobry") : stM.s === "stara" ? "uwaga" : "neutr"], ["Ryzyka", "neutr"], ["Wycena", w ? WYCENA[w.etykieta].k : "brak"], ["Sprzedaż", O.sygnaly ? "zly" : "dobry"]];
        const opisKroku = (i, k) => i === 4 ? (stM.s === "ok" ? (stM.czeka ? `${stM.czeka} pytań do decyzji` : "rozstrzygnięte") : stM.s === "stara" ? "do odświeżenia" : "brak analizy")
            : i === 6 && w ? WYCENA[w.etykieta].t.toLowerCase().replace(/^wycena /, "") : i === 7 ? (O.sygnaly ? `sygnały: ${O.sygnaly}` : "brak sygnałów") : MAPA_ST[k] || "";
        const akt = (document.querySelector(".bok .mapa a.akt") || {}).hash || "";
        const ai = `<a href="#zbierz" class="mapa-ai${akt === "#zbierz" ? " akt" : ""}"><span class="nr neutr">AI</span><span><b>Zbierz dane z AI</b><small>prompty i odpowiedzi</small></span></a>`;
        const link = (h, nr, kl, n, opis) => `<a href="${h}"${h === akt ? ' class="akt"' : ""}><span class="nr ${kl}">${nr}</span><span><b>${esc(n)}</b><small>${esc(opis)}</small></span></a>`;
        if (USA_JK()) {
            const J = O.jakosc;
            return ai + link("#kjak", "J", ikona(M.jakoscKlasa(J.wynik)).k, "Jakość", (ok(J.wynik) ? num(J.wynik, 0) + " / 100" : "brak danych") + (J.flagi.length ? " · ⚑ " + J.flagi.length : ""))
                + Object.entries(M.JAKOSC_FILARY).filter(([f]) => J.wsk.some((x) => x.f === f)).map(([f, d]) => link("#kj_" + f, FIL_NR[f], ikona(klasaP(J.filary[f])).k, d.n, ok(J.filary[f]) ? num(J.filary[f], 0) + " / 100" : "brak danych")).join("")
                + link("#k4", 1, kroki[4][1], "Teza i biznes", opisKroku(4, kroki[4][1])) + link("#k6", 2, kroki[6][1], "Wycena", opisKroku(6, kroki[6][1]))
                + link("#k7", 3, sygnalyUSA().length ? "zly" : "dobry", "Sprzedaż", sygnalyUSA().length ? "sygnały: " + sygnalyUSA().length : "brak sygnałów")
                + link("#kmom", "M", "neutr", "Ruch kursu", "poza oceną");
        }
        return ai + kroki.map(([n, k], i) => link("#" + ["k1", "k2", "kfin", "k3", "k4", "k5", "k6", "k7"][i], i + 1, k, n, opisKroku(i, k))).join("");
    }
    function bokOdswiez() {
        if (!$("bok-zp")) return;
        const w = stanWyceny().wynik, stM = stanMiekki();
        $("bok-zdanie").textContent = zdanieBoku(w);
        $("bok-zp").innerHTML = zaPrzeciwHTML();
        $("bok-liczby").innerHTML = liczbyBoku(w);
        $("bok-krotka").innerHTML = krotkaHTML(w);
        $("bok-mapa").innerHTML = mapaBoku(w, stM);
        $("miekka-nag").innerHTML = AI.znacznik(stM, esc);
        $("sug-nag").innerHTML = AI.znacznikSugestii(AI.sugestia(AI.dane(moje())), esc);
    }
    function naglowek() {
        const w = stanWyceny().wynik, stM = stanMiekki();
        const pf = load(KEY_PF, { pozycje: [] }), wPf = (pf.pozycje || []).some((p) => p.t === T && (p.market || "USA") === RYNEK);
        const obs = load(KEY_OBS, []), wObs = obs.includes(ID);
        return `<aside class="bok"><section class="karta bok-karta">
          ${nawigacjaHTML()}
          <small class="mut">${RYNEK} · ${esc(K.sector || "")}${K.industry ? " · " + esc(K.industry) : ""}</small>
          <h1>${esc(K.n || T)}${K.zrodlo === "AI" ? ' <span class="ai-zn duzy" title="Liczby przepisane przez AI z raportów — sprawdź źródła">dane z AI</span>' : ""}</h1>
          <div class="mut male">${esc(T)}${K.www ? ` · <a href="${esc(K.www)}" target="_blank" rel="noopener">${esc(K.www.replace(/^https?:\/\//, ""))}</a>` : ""} · ${K.zrodlo === "AI" ? "raport z AI z" : "dane z"} ${esc(K.generated_at || "–")}${raportHTML()}</div>
          <div class="bok-wd">${M.werdyktPill(O.werdykt, K.zrodlo === "AI" || !!K.uzupelnienia_ai, M.werdyktTekst(O.werdykt, USA_JK() ? "USA" : "GPW")).replace('class="pill', 'class="pill duza')}</div>
          <div class="bok-zn"><a href="#k4" id="miekka-nag">${AI.znacznik(stM, esc)}</a>${USA_JK() ? "" : `<a href="#k5" id="ryzyka-nag">${AI.znacznikRyzyk(AI.ryzykaWpisu(moje()), esc)}</a>`}<a href="#pods" id="sug-nag">${AI.znacznikSugestii(AI.sugestia(AI.dane(moje())), esc)}</a>${K.ri ? `<span class="znacznik-kl" title="${esc(M.opisRI(K.ri))}">💎 rentowna, mało inwestuje</span>` : ""}</div>
          ${K.ri ? `<p class="mut male">💎 ${esc(M.opisRI(K.ri))}</p>` : ""}
          <div class="bok-przyc"><button id="obs">${wObs ? "★ Obserwujesz" : "☆ Obserwuj"}</button><button id="pf" class="glowny">${wPf ? "✓ W portfelu" : "＋ Do portfela"}</button></div>
          <p class="bok-zdanie" id="bok-zdanie">${esc(zdanieBoku(w))}</p>
          <div class="bok-zp" id="bok-zp">${zaPrzeciwHTML()}</div>
          <div class="liczby" id="bok-liczby">${liczbyBoku(w)}</div>
          <div id="bok-krotka">${krotkaHTML(w)}</div>
          <nav class="mapa" id="bok-mapa" aria-label="Kroki analizy">${mapaBoku(w, stM)}</nav>
          <button class="link male" id="objasn" aria-pressed="false">ⓘ Pokaż wszystko (kroki i objaśnienia)</button>
        </section></aside>`;
    }
    // podświetlenie kroku, który właśnie czytasz (lewy panel)
    // link do kroku (mapa w panelu, „krok 3” w tekście, #hash w adresie) otwiera zwinięty krok
    function otworzKrok(h) {
        if (document.body.classList.contains("stronice")) {
            const j = stronaZ(h);
            if (j >= 0) { pokazStrone(j, { bezHash: true }); const t = document.getElementById(String(h).replace(/^#/, "")); if (t && t !== STR.strony[j]) window.setTimeout(() => t.scrollIntoView({ block: "start" }), 0); }
        }
        const el = h && document.getElementById(h.replace(/^#/, ""));
        const d = el && (el.matches("details.krok-d") ? el : el.querySelector("details.krok-d") || el.closest("details.krok-d"));
        if (d) d.open = true;
    }
    // telefon: karta jako strony przesuwane w lewo / w prawo zamiast jednego długiego przewijania (użytkownik, grudzień 2026:
    // „zamiast skrolować w dół wolałbym x kroków z kafelkiem do każdej sekcji … przesuwać w prawo lub w lewo. Taka paginacja na karcie”).
    // Strona 0 = panel spółki (werdykt, liczby, za / przeciw), dalej każda sekcja treści; na komputerze bez zmian.
    const STR_MQ = window.matchMedia("(max-width: 760px)");
    const STR_NAZWY = { zbierz: ["AI", "Zbierz dane"], pods: ["AI", "Podsumowanie"], raport_ai: ["AI", "Raport z AI"], kjak: ["J", "Jakość"], kj_rentownosc: ["A", "Rentowność"], kj_trwalosc: ["B", "Trwałość"], kj_wzrost: ["C", "Wzrost"], kj_zyski: ["D", "Jakość zysków"],
        kj_bezpieczenstwo: ["E", "Bezpieczeństwo"], kj_alokacja: ["F", "Alokacja"], k1: ["1", "Skaner"], k2: ["2", "Historia"], kfin: ["3", "Sprawozdania"],
        k3: ["4", "Kurs"], k4: ["5", "Biznes"], k5: ["6", "Ryzyka"], k6: ["7", "Wycena"], k7: ["8", "Sprzedaż"], kmom: ["M", "Ruch kursu"] };
    if (RYNEK === "USA") Object.assign(STR_NAZWY, { k4: ["1", "Teza"], k6: ["2", "Wycena"], k7: ["3", "Sprzedaż"] });
    let STR = { akt: 0, strony: [] };
    function stronyKarty() {
        const bok = document.querySelector(".uklad > .bok"), tr = document.querySelector(".uklad > .tresc");
        if (!bok || !tr) return [];
        return [bok].concat([...tr.children].filter((el) => !el.classList.contains("stopka") && el.id !== ""));
    }
    function etykietaStrony(el, i) {
        if (!i) return ["★", "Spółka", "neutr"];
        const n = STR_NAZWY[el.id] || ["•", (el.querySelector("h2") || {}).textContent || el.id];
        const m = document.querySelector(`.bok .mapa a[href="#${el.id}"] .nr`);
        return [n[0], n[1], m ? [...m.classList].find((c) => c !== "nr") || "neutr" : "neutr"];
    }
    function pagerHTML() {
        return STR.strony.map((el, i) => { const [nr, n, k] = etykietaStrony(el, i);
            return `<button type="button" class="str-kaf${i === STR.akt ? " akt" : ""}" data-str="${i}"${i === STR.akt ? ' aria-current="page"' : ""}><span class="nr ${k}">${esc(nr)}</span><span>${esc(n)}</span></button>`; }).join("");
    }
    function pokazStrone(i, opcje = {}) {
        if (!document.body.classList.contains("stronice") || !STR.strony.length) return;
        i = Math.max(0, Math.min(STR.strony.length - 1, i));
        const kier = i > STR.akt ? "z-prawej" : i < STR.akt ? "z-lewej" : "";
        STR.akt = i;
        STR.strony.forEach((el, j) => { el.classList.toggle("str-akt", j === i); el.classList.remove("z-prawej", "z-lewej"); });
        const el = STR.strony[i];
        if (kier && !opcje.bezAnimacji) { void el.offsetWidth; el.classList.add(kier); }
        const d = el.querySelector(":scope > details.krok-d"); if (d) d.open = true;
        window.dispatchEvent(new window.Event("resize"));
        const pas = $("str-pas"); if (pas) {
            pas.innerHTML = pagerHTML();
            const b = pas.querySelector(".akt"); if (b) pas.scrollTo({ left: b.offsetLeft - (pas.clientWidth - b.offsetWidth) / 2, behavior: opcje.bezAnimacji ? "auto" : "smooth" });
        }
        const dol = $("str-dol"); if (dol) {
            const [, np] = i ? etykietaStrony(STR.strony[i - 1], i - 1) : [], [, nn] = i < STR.strony.length - 1 ? etykietaStrony(STR.strony[i + 1], i + 1) : [];
            dol.innerHTML = `<button type="button" data-str="${i - 1}"${i ? "" : " disabled"}>‹ ${esc(np || "")}</button><span class="mut">${i + 1} z ${STR.strony.length}</span><button type="button" data-str="${i + 1}"${nn ? "" : " disabled"}>${esc(nn || "")} ›</button>`;
        }
        if (!opcje.bezPrzewijania) window.scrollTo({ top: 0, behavior: "auto" });
        if (el.id && !opcje.bezHash) history.replaceState(null, "", "#" + el.id);
    }
    function stronaZ(h) {
        const el = h && document.getElementById(String(h).replace(/^#/, ""));
        return el ? STR.strony.findIndex((s) => s === el || s.contains(el)) : -1;
    }
    function stronicowanie() {
        const wl = STR_MQ.matches, uk = document.querySelector(".uklad");
        document.body.classList.toggle("stronice", wl);
        const g = document.querySelector(".gora"); document.documentElement.style.setProperty("--str-top", (wl && g && window.getComputedStyle(g).position === "sticky" ? g.offsetHeight : 0) + "px");
        if (!uk) return;
        if (!$("str-pas")) {
            uk.insertAdjacentHTML("beforebegin", '<nav class="str-pas" id="str-pas" aria-label="Sekcje karty"></nav>');
            uk.insertAdjacentHTML("afterend", '<nav class="str-dol" id="str-dol" aria-label="Poprzednia i następna sekcja"></nav>');
        }
        STR.strony = stronyKarty();
        if (!wl) { STR.strony.forEach((el) => el.classList.remove("str-akt", "z-prawej", "z-lewej")); return; }
        const j = stronaZ(location.hash);
        pokazStrone(j >= 0 ? j : STR.akt, { bezAnimacji: true, bezPrzewijania: j > 0 && STR.strony[j].id !== location.hash.slice(1), bezHash: true });
        if (j >= 0 && STR.strony[j].id !== location.hash.slice(1)) { const t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView(); }
    }
    function podlaczStronicowanie() {
        stronicowanie();
        STR_MQ.addEventListener("change", stronicowanie);
        document.addEventListener("click", (e) => { const b = e.target.closest("[data-str]"); if (b && !b.disabled) pokazStrone(+b.dataset.str); });
        // przesunięcie palcem w poziomie; nie wtedy, gdy zaczyna się na czymś, co samo przewija się w bok (tabele, wykresy) albo w polu tekstowym
        let st = null;
        const wBok = (el) => { for (; el && el !== document.body; el = el.parentElement) { if (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) return true; const o = window.getComputedStyle(el).overflowX; if ((o === "auto" || o === "scroll") && el.scrollWidth > el.clientWidth + 2) return true; } return false; };
        document.addEventListener("touchstart", (e) => {
            st = document.body.classList.contains("stronice") && e.touches.length === 1 && !e.target.closest(".str-pas") && !wBok(e.target)
                ? { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now() } : null;
        }, { passive: true });
        document.addEventListener("touchend", (e) => {
            if (!st) return;
            const t = e.changedTouches[0], dx = t.clientX - st.x, dy = t.clientY - st.y; st = null;
            if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy)) pokazStrone(STR.akt + (dx < 0 ? 1 : -1));
        }, { passive: true });
    }
    document.addEventListener("click", (e) => { const a = e.target.closest('a[href^="#"]'); if (a) otworzKrok(a.getAttribute("href")); });
    window.addEventListener("hashchange", () => otworzKrok(location.hash));
    function sledzKroki() {
        const linki = [...document.querySelectorAll(".bok .mapa a")];
        if (!("IntersectionObserver" in window) || !linki.length) return;
        const io = new window.IntersectionObserver((wpisy) => {
            // linki szukane za każdym razem — mapa przerysowuje się po zmianie wyceny (bokOdswiez)
            wpisy.filter((e) => e.isIntersecting).forEach((e) => document.querySelectorAll(".bok .mapa a").forEach((a) => a.classList.toggle("akt", a.getAttribute("href") === "#" + e.target.id)));
        }, { rootMargin: "-30% 0px -60% 0px" });
        linki.forEach((a) => { const el = document.getElementById(a.getAttribute("href").slice(1)); if (el) io.observe(el); });
    }

    // objaśnienia: zasady z książki, przypisy i opisy przy spełnionych warunkach są zwinięte; jeden przełącznik rozwija wszystko
    // (ustawienie urządzenia fundamenta_objasnienia, KOPIA.USTAWIENIA)
    const KEY_OBJ = "fundamenta_objasnienia";
    function objasnienia(wl) {
        document.body.classList.toggle("objasnienia", wl);
        document.querySelectorAll(".tresc details.zasada, .tresc details.przyp, .tresc details.uwagi").forEach((d) => { d.open = wl; });
        // kroki: przy „pokaż wszystko” otwarte, po wyłączeniu wracają do stanu domyślnego (otwarte tylko wymagające uwagi)
        document.querySelectorAll(".tresc details.krok-d").forEach((d) => { d.open = wl || d.dataset.dom === "1"; });
        const b = $("objasn"); if (b) { b.textContent = wl ? "ⓘ Zwiń — tylko to, co wymaga uwagi" : "ⓘ Pokaż wszystko (kroki i objaśnienia)"; b.setAttribute("aria-pressed", String(wl)); }
    }
    function podlaczObjasnienia() {
        let wl = false; try { wl = localStorage.getItem(KEY_OBJ) === "1"; } catch (e) { /* bez localStorage */ }
        if (wl) objasnienia(true);
        $("objasn").addEventListener("click", () => { wl = !wl; try { localStorage.setItem(KEY_OBJ, wl ? "1" : "0"); } catch (e) { /* bez localStorage */ } objasnienia(wl); });
        // klik w wiersz warunku z ⓘ rozwija / zwija jego objaśnienie (nie przy klikaniu w przyciski, linki, pola, rozwijane bloki)
        document.addEventListener("click", (e) => {
            const c = e.target.closest(".check.zw");
            if (!c || e.target.closest("a, button, input, textarea, select, summary, details")) return;
            c.classList.toggle("otw");
        });
    }
    function podlacz() {
        podlacz4(); podlaczNawigacje(); podlaczObjasnienia();
        const wyc = () => {
            const z = parseFloat($("w-zysk").value), g = parseFloat($("w-wzrost").value), my = moje().wycena || {};
            const d = O.wycena || {};
            my.zysk = Number.isFinite(z) && Math.abs(z * 1e6 - (d.zysk || 0)) > 5e4 ? z * 1e6 : undefined;
            my.wzrost = Number.isFinite(g) && Math.abs(g / 100 - (d.wzrost || 0)) > 1e-4 ? g / 100 : undefined;
            zapiszMoje({ wycena: my }); rysujWycene();
        };
        $("w-zysk").addEventListener("input", wyc); $("w-wzrost").addEventListener("input", wyc);
        $("w-reset").addEventListener("click", (e) => { e.preventDefault(); zapiszMoje({ wycena: {} }); rysujWycene(); });
        $("obs").addEventListener("click", () => { let o = load(KEY_OBS, []); o = o.includes(ID) ? o.filter((x) => x !== ID) : [...o, ID]; save(KEY_OBS, o); $("obs").textContent = o.includes(ID) ? "★ Obserwujesz" : "☆ Obserwuj"; });
        $("pf").addEventListener("click", () => {
            const pf = load(KEY_PF, { pozycje: [] }); pf.pozycje = pf.pozycje || [];
            if (!pf.pozycje.some((p) => p.t === T && (p.market || "USA") === RYNEK)) pf.pozycje.push({ t: T, market: RYNEK, shares: 0, cost: K.m.price || 0, thesis: "", added: new Date().toISOString().slice(0, 10) });
            save(KEY_PF, pf); $("pf").textContent = "✓ W portfelu";
        });
        podlacz5();
    }
    function odswiez4() {
        $("ai-wynik").innerHTML = aiWidok(); $("licznik").textContent = licznikTxt(); $("ai-modele").innerHTML = modeleHTML(); $("ai-reset-box").innerHTML = resetHTML(); if (document.activeElement !== $("ai")) $("ai").value = moje().ai || "";
        $("miekka-nag").innerHTML = AI.znacznik(stanMiekki(), esc); $("zb-st-ai").innerHTML = AI.znacznik(stanMiekki(), esc);
        $("k5").outerHTML = krok5(); podlacz5(); ryzykaNag();
        if (USA_JK()) { $("k7").outerHTML = krok7(); $("kjak").outerHTML = krokJakosc(); } else $("k7-zapowiedzi").innerHTML = zapowiedziHTML();
        rysujWycene();
        const mom = $("kmom"); if (mom) mom.outerHTML = krokMomentum();
        $("pods").outerHTML = podsumowanieHTML();
    }
    function podlacz4() {
        $("notatki").addEventListener("input", (e) => zapiszMoje({ notatki: e.target.value }));
        $("ai").addEventListener("input", (e) => {
            const d = new Date().toISOString().slice(0, 10), my = moje();
            const nowy = Object.assign({}, my, { ai: e.target.value, ai_data: d, ai_kw: kwartal(), ai_model: "" }), n = AI.dane(nowy);
            const zm = n ? AI.zastosuj(n, my) : {};
            zapiszMoje(Object.assign({ ai: e.target.value, ai_data: d, ai_kw: kwartal(), ai_model: "" }, zm));
            doPrzegladu(e.target.value);
            $("ai-data").textContent = e.target.value ? "zapisano " + d : "";
            odswiez4();
        });
        $("ai-dodaj").addEventListener("click", () => {
            const tekst = $("ai-inny").value, z = AI.znajdzJSON(tekst), my = moje(), d = new Date().toISOString().slice(0, 10);
            if (!z) { $("ai-inny-blad").textContent = "Nie znalazłem JSON-a z polem „oceny”."; return; }
            $("ai-inny-blad").textContent = "";
            if (!my.ai) { $("ai").value = tekst; $("ai").dispatchEvent(new window.Event("input")); $("ai-inny").value = ""; return; }   // pierwszy model
            const model = $("ai-inny-model").value.trim() || String(z.dane.model || "").trim() || "Model " + (AI.odpowiedzi(my).length + 1);
            const all = load(KEY, {}); all[ID] = AI.dodajOdpowiedz(my, tekst, model, my.ai_kw || kwartal() || "", d); save(KEY, all);
            doPrzegladu(tekst, model);
            $("ai-inny").value = ""; $("ai-inny-model").value = "";
            odswiez4();
        });
        $("ai-reset-box").addEventListener("click", (e) => {
            if (e.target.id === "ai-arch") {
                const w = moje();
                if (e.target.dataset.z === "1") w.archiwum = new Date().toISOString().slice(0, 10); else delete w.archiwum;
                const all = load(KEY, {}); all[ID] = w; save(KEY, all);
                $("ai-reset-box").innerHTML = resetHTML();
                return;
            }
            if (e.target.id === "ai-reset") {
                if (!window.confirm("Zresetować analizę miękką " + T + "? Usunę odpowiedzi wszystkich modeli i automatycznie przyjęte oceny — potem wklejasz nowy JSON od zera. Notatki i założenia wyceny zostają.")) return;
                const decyzje = window.confirm("Usunąć też Twoje decyzje (✓ / ½ / ✕ i oceny ryzyk)?\nOK = usuń wszystko, Anuluj = zostaw Twoje decyzje.");
                const all = load(KEY, {}); all[ID] = AI.resetuj(moje(), decyzje); save(KEY, all);
                $("ai").value = ""; $("ai-data").textContent = "";
                odswiez4();
            }
        });
        $("ai-modele").addEventListener("click", (e) => {
            const b = e.target.closest("[data-usun-model]");
            if (!b || !window.confirm("Usunąć odpowiedź modelu " + b.dataset.usunModel + "? Zniknie też z analizy AI w Portfelu / skanerze.")) return;
            const all = load(KEY, {}); all[ID] = AI.usunModel(moje(), b.dataset.usunModel); save(KEY, all);
            zPrzegladuUsun(b.dataset.usunModel);
            odswiez4();
        });
        $("ai-wynik").addEventListener("click", (e) => {
            const dec = e.target.closest("[data-dec]"), cof = e.target.closest("[data-cofnij]"), r = e.target.closest("[data-ai-ryz]");
            const my = moje(); my.d = my.d || {}; my.rd = my.rd || {};
            if (e.target.id === "ai-przyjmij") { const all = load(KEY, {}); all[ID] = AI.przyjmijSugestie(my).wpis; save(KEY, all); odswiez4(); return; }
            if (dec) { const [k, v] = dec.dataset.dec.split(":"); my.t[k] = v === "tak" ? true : v === "czesc" ? 0.5 : false; my.d[k] = "ja"; zapiszMoje({ t: my.t, d: my.d }); }
            else if (cof) { delete my.d[cof.dataset.cofnij]; my.t[cof.dataset.cofnij] = false; zapiszMoje({ t: my.t, d: my.d }); }
            else if (r) { const [k, v] = r.dataset.aiRyz.split(":"); my.r[k] = v; my.rd[k] = "ja"; zapiszMoje({ r: my.r, rd: my.rd }); }
            else if (e.target.id === "ai-prognoza") {
                const a = aiDane(); if (!a) return;
                const w = Object.assign({}, my.wycena);
                const z = ok(a.prognoza.zysk) ? a.prognoza.zysk : ok(a.prognoza.eps) && akcjeTeraz() ? a.prognoza.eps * akcjeTeraz() / 1e6 : null;
                if (ok(z)) w.zysk = z * 1e6;
                if (ok(a.prognoza.wzrost)) w.wzrost = a.prognoza.wzrost / 100;
                zapiszMoje({ wycena: w }); rysujWycene();
            } else if (e.target.id === "ai-dziennik") {
                const a = aiDane(); if (!a) return;
                const linie = a.obietnice.map((p) => `${p.data} — ${p.obietnica} (${{ tak: "dowiezione", nie: "niedowiezione", w_toku: "w toku" }[p.wynik]}, wg AI)`);
                const n = $("notatki"), nowe = linie.filter((l) => !n.value.includes(l));
                if (nowe.length) { n.value = (n.value ? n.value.replace(/\s*$/, "\n") : "") + nowe.join("\n"); zapiszMoje({ notatki: n.value }); }
                e.target.textContent = nowe.length ? `Dopisano ${nowe.length} ✓` : "Już są w dzienniku ✓";
                return;
            } else return;
            odswiez4();
        });
        $("kopiuj").addEventListener("click", () => {
            if (!$("prompt").dataset.edytowany) $("prompt").textContent = promptKarty();     // aktualna wycena z kroku 7 (poprawionego ręcznie promptu nie nadpisuj)
            const b = $("kopiuj"), t = $("prompt").textContent;
            const zaznacz = () => { $("prompt").closest("details").open = true; const r = document.createRange(); r.selectNodeContents($("prompt")); const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); b.textContent = "Zaznaczono — skopiuj"; };
            (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { b.textContent = "Skopiowano ✓"; setTimeout(() => { b.textContent = "Kopiuj prompt"; }, 1500); }).catch(zaznacz);
        });
    }
    function podlacz5() {
        document.querySelectorAll("[data-ryzyko]").forEach((el) => {
            if (el.dataset.ok) return; el.dataset.ok = 1;
            el.addEventListener("change", () => {
                const my = moje(); my.rd = my.rd || {}; const k = el.dataset.ryzyko;
                if (el.value) { my.r[k] = el.value; my.rd[k] = "ja"; } else { delete my.r[k]; delete my.rd[k]; }
                zapiszMoje({ r: my.r, rd: my.rd }); $("k5").outerHTML = krok5(); podlacz5(); ryzykaNag();
            });
        });
    }

    // ---------- braki danych → „Uzupełnij z AI” (użytkownik, grudzień 2026: „jeżeli nie ma danych, to zaznaczyć … zapytać AI, czy da radę to skądś
    // wziąć”). AI dopisuje TYLKO puste komórki lat obrotowych; nasze liczby są nadrzędne. Odpowiedzi: fundamenta_uzupelnienia_v1 {ID: {odp: [{model, data, ai}]}} ----------
    const KEY_UZ = "fundamenta_uzupelnienia_v1";
    let K0 = null;          // karta z naszych danych przed uzupełnieniem
    function uzupHTML() {
        if (!K0) return "";
        const b = RAPORT.braki(K0), u = K.uzupelnienia_ai, odp = (load(KEY_UZ, {})[ID] || {}).odp || [];
        const brakSk = O.skaner.filter((c) => c.v == null && c.k !== "kapitalizacja");
        if (!b.puste.length && !b.wczesniej && !odp.length && !brakSk.length) return "";
        const lataBr = [...new Set(b.puste.map((x) => x.rok.slice(0, 4)))];
        const opisBr = [b.puste.length ? `puste pola w latach ${lataBr.join(", ")} (${[...new Set(b.puste.map((x) => x.n))].join(", ")})` : "",
            b.wczesniej ? `${b.wczesniej} ${b.wczesniej === 1 ? "rok" : "lat"} historii przed ${rokEt(b.pierwszy)} (do 5-letniego CAGR potrzeba 6 lat)` : ""].filter(Boolean).join("; ");
        const wp = u ? u.wpisane.map(([r, n]) => `${rokEt(r)} ${n}`).join(", ") : "";
        const nz = u ? u.niezgodne.map(([r, n, a, c]) => `<li>${esc(rokEt(r))} ${esc(n)}: nasze ${kwota(a, WAL)}, AI ${kwota(c, WAL)}</li>`).join("") : "";
        return `<div class="uzup" id="uzup"><h3>${u && u.wpisane.length ? "✓ Uzupełnione z AI" : "Brakuje danych — uzupełnij z AI"}</h3>
          ${opisBr ? `<p class="male">W naszych danych: ${esc(opisBr)}. Przez brak liczby warunek ma status „brak” i spółka może wypaść ze skanera.</p>` : ""}
          ${u ? `<p class="male">${u.wpisane.length ? `AI (${esc(u.modele.join(", "))}) uzupełniło: <b>${esc(wp)}</b>. Metoda policzona od nowa z tymi liczbami (tylko w tej przeglądarce).` : "Odpowiedź AI nie wypełniła żadnej pustej komórki."}</p>
            ${(u.uwagi || []).length ? `<p class="male"><b>Uwagi modeli</b> (czym ich definicje różnią się od naszych):</p><ul class="male uz-uwagi">${u.uwagi.map(([r, m, t]) => `<li><b>${esc(r ? rokEt(r) : "?")}</b> · ${esc(m)}: ${esc(t)}</li>`).join("")}</ul>` : ""}
            ${nz ? `<p class="male minus">Liczby AI różne od naszych o ponad 5 % — sprawdź, czy definicje się zgadzają (zostają nasze):</p><ul class="male">${nz}</ul>` : ""}
            <details class="tabela"><summary>Źródła</summary><ul class="male">${u.zrodla.map(([d, z]) => `<li>${esc(d)}: ${z ? esc(z) : '<span class="minus">brak źródła</span>'}</li>`).join("")}</ul></details>` : ""}
          <p class="male">Prompt i wklejanie odpowiedzi AI: <a href="#zbierz">na górze karty ↑</a></p></div>`;
    }
    // mikro-prompt przy warunku bez wartości albo z pustymi latami (użytkownik, grudzień 2026: „przy każdym wskaźniku brakującym daj mikro prompt
    // do sprawdzenia … np. Okta nie ma EBIT”). Odpowiedź trafia do tych samych uzupełnień (KEY_UZ) pod nazwą „model · warunek”.
    const mikroPokazane = new Map();
    function mikroHTML(c) {
        if (!K0 || !RAPORT.MIKRO[c.k]) return "";
        const KK = K.hist ? K : K0;           // karta po uzupełnieniach — po wklejeniu odpowiedzi znika to, co już wpisano
        const b = RAPORT.brakiMikro(KK, c.k), luki = b.puste.length > 0;
        if (c.s !== "brak" && !luki && !(b.wczesniej && c.v == null)) return "";
        // ten sam brak (np. EBIT) przy kilku warunkach — pełny prompt tylko raz, dalej odnośnik
        const sygn = b.puste.map((x) => x.rok + x.k).join(",");
        if (luki && mikroPokazane.has(sygn)) return `<p class="mikro male"><a href="#${mikroPokazane.get(sygn)}">🔎 ten sam brak danych — prompt wyżej ↑</a></p>`;
        const kotwica = "mikro-" + c.k;
        if (luki) mikroPokazane.set(sygn, kotwica);
        const odp = ((load(KEY_UZ, {})[ID] || {}).odp || []).filter((o) => String(o.model).endsWith(" · " + c.k));
        const czemu = luki ? `brakuje: ${[...new Set(b.puste.map((x) => rokEt(x.rok) + " " + x.n))].join(", ")}`
            : b.wczesniej ? `za krótka historia — brakuje ${b.wczesniej} ${b.wczesniej === 1 ? "roku" : "lat"} przed ${rokEt(b.pierwszy)}`
                : "nasze liczby są kompletne — status wynika z samych liczb (np. strata operacyjna), więc AI najpewniej tylko je potwierdzi";
        return `<details class="mikro" id="${kotwica}"><summary>🔎 Sprawdź z AI <small class="mut">— ${esc(czemu)}</small>${odp.length ? ` <span class="pill dobry">✓ ${odp.length}</span>` : ""}</summary>
          <div class="prompt-box"><details class="pokaz-prompt"><summary>Pokaż / edytuj treść promptu</summary><pre data-mikro-p>${esc(RAPORT.promptMikro(KK, RYNEK, c.k, c.n))}</pre></details><button data-mikro-kopiuj>Kopiuj prompt</button></div>
          <textarea rows="4" data-mikro-odp placeholder="Wklej odpowiedź AI (JSON z dane_finansowe)" style="width:100%;margin-top:6px"></textarea>
          <p><button class="glowny" data-mikro-dodaj="${esc(c.k)}">Dodaj odpowiedź</button> <span class="blad male" data-mikro-blad hidden></span>
          ${odp.map((o) => ` <span class="male">${esc(o.model)} (${esc(o.data)}) <button class="male" data-uz-usun="${esc(o.model)}" aria-label="Usuń odpowiedź ${esc(o.model)}">✕</button></span>`).join("")}</p></details>`;
    }
    function podlaczMikro() {
        const zapisz = (f) => { const all = load(KEY_UZ, {}); const w = all[ID] || { odp: [] }; w.odp = f(w.odp || []); if (w.odp.length) all[ID] = w; else delete all[ID]; save(KEY_UZ, all); location.reload(); };
        document.addEventListener("click", (e) => {
            const box = e.target.closest("details.mikro");
            if (!box) return;
            if (e.target.matches("[data-mikro-kopiuj]")) {
                const pre = box.querySelector("[data-mikro-p]"), b = e.target;
                (navigator.clipboard ? navigator.clipboard.writeText(pre.textContent) : Promise.reject()).then(() => { b.textContent = "Skopiowano ✓"; }).catch(() => { pre.closest("details").open = true; const r = document.createRange(); r.selectNodeContents(pre); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent = "Zaznaczono — skopiuj"; });
            } else if (e.target.dataset.mikroDodaj) {
                const t = box.querySelector("[data-mikro-odp]").value, d = RAPORT.znajdzDane(t), bl = box.querySelector("[data-mikro-blad]");
                if (!d) { bl.hidden = false; bl.textContent = "Nie znalazłem JSON-a z polem „dane_finansowe”."; return; }
                const m = (String(d.model || "model").trim() || "model") + " · " + e.target.dataset.mikroDodaj;
                zapisz((l) => l.filter((o) => o.model !== m).concat([{ model: m, data: new Date().toISOString().slice(0, 10), ai: t }]));
            } else if (e.target.dataset.uzUsun) {
                const m = e.target.dataset.uzUsun;
                if (window.confirm("Usunąć odpowiedź " + m + "?")) zapisz((l) => l.filter((o) => o.model !== m));
            }
        });
    }
    // ---------- „Najpierw zbierz dane z AI” — wszystkie prompty karty w jednym miejscu na górze (użytkownik, grudzień 2026: „prompty AI dla
    // poszczególnych sekcji … lepiej dać na górze, żebym dodał i dopiero analizował, jak mam pełne dane”). Wyniki zostają w swoich krokach. ----------
    // pełna analiza (użytkownik, grudzień 2026): AI dostaje nasz cały twardy raport (z Twoją wyceną z kroku 7) i na końcu łączy go z analizą miękką
    function raportDlaAI() {
        const sw = stanWyceny(), w = sw.wynik || {};
        const r = { ...jkPola(), wd: O.werdykt, wr: O.lata.map((x) => x.przychody), h: O.historia.map((c) => c.s), et: w.etykieta, sp: O.sygnaly,
            sk: O.skaner.map((c) => c.s), fz: ((O.sprawozdania && O.sprawozdania.kontrole) || []).map((c) => c.s), sz: (O.sprzedaz || []).map((c) => c.s) };
        const kl = M.krotka(r), brak = M.KROTKA.filter((x) => x.k in kl && !kl[x.k]);
        return AI.raportTwardy(O, { waluta: WAL === "USD" ? "USD" : "zł", punkty: M.punkty(r), punktyMax: M.PUNKTY_MAX, dzis: K.generated_at ? String(K.generated_at).slice(0, 10) : "",
            krotka: brak.length ? `poza moją krótką listą (brakuje: ${brak.map((x) => x.n.toLowerCase()).join("; ")})` : "na mojej krótkiej liście",
            wycena: { cz: w.cz, stosunek: w.stosunek, etykieta: w.etykieta ? WYCENA[w.etykieta].t.toLowerCase() : "", wzrost: sw.wzrost, zr: sw.zr, gzr: sw.gzr } });
    }
    const promptKarty = () => AI.prompt(opisSpolki(), AI.rozjazd(O, true), flagiTwarde(), raportDlaAI(), new Date().toISOString().slice(0, 10));
    function podsumowanieHTML() {
        const a = AI.dane(moje()), h = a ? AI.podsumowanieHTML(a, esc) : "";
        return `<section class="karta pods-karta" id="pods"><h2>Podsumowanie AI — pełna analiza spółki</h2>
          ${h || `<p class="mut">Brak podsumowania — prompt „Analiza miękka” prosi o nie na końcu. ${moje().ai ? "Twoja zapisana odpowiedź jest ze starszego promptu — skopiuj prompt jeszcze raz, żeby dostać podsumowanie." : ""}</p>`}
          <p class="mut male">To sugestia AI, nie porada inwestycyjna — werdykt metody z książki, punkty i kolejność list liczy tylko aplikacja.</p></section>`;
    }
    function zbierzHTML() {
        const my = moje(), stanAI = stanMiekki(), czesci = [];
        // 1. brakujące liczby (krok 1) — tylko gdy czegoś brakuje albo są już odpowiedzi
        if (K0) {
            const b = RAPORT.braki(K0), odp = (load(KEY_UZ, {})[ID] || {}).odp || [];
            const brakSk = O.skaner.filter((c) => c.v == null && c.k !== "kapitalizacja");
            if (b.puste.length || b.wczesniej || odp.length || brakSk.length) czesci.push(`<details class="zb-el"${odp.length ? "" : " open"}><summary><b>Brakujące liczby</b> <small class="mut">(krok 1)</small> <span class="pill ${odp.length ? "dobry" : "brak"}">${odp.length ? "✓ odpowiedzi: " + odp.length : "brak odpowiedzi"}</span></summary>
            ${przyp("O co pyta ten prompt", "W naszych danych brakuje liczb potrzebnych w kroku 1 (szczegóły tam). Skopiuj prompt do modelu z dostępem do internetu (np. ChatGPT, Claude, Gemini), wklej JSON poniżej. Kilka modeli = mediana, różnice ponad 5 % zaznaczone.")}
            <div class="prompt-box"><details class="pokaz-prompt"><summary>Pokaż / edytuj treść promptu</summary><pre id="uz-prompt">${esc(RAPORT.promptUzupelnienia(K0, RYNEK))}</pre></details><button id="uz-kopiuj">Kopiuj prompt</button></div>
            <textarea id="uz-odp" rows="3" placeholder="Wklej odpowiedź AI (JSON z dane_finansowe)" style="width:100%;margin-top:8px"></textarea>
            <p><button id="uz-dodaj" class="glowny">Dodaj odpowiedź</button> <span id="uz-blad" class="blad" hidden></span></p>
            ${odp.length ? `<p class="male">Odpowiedzi: ${odp.map((o) => `${esc(o.model)} (${esc(o.data)}) <button class="male" data-uz-usun="${esc(o.model)}" aria-label="Usuń odpowiedź ${esc(o.model)}">✕</button>`).join(" · ")} <button id="uz-reset">Usuń uzupełnienia</button></p>` : ""}</details>`);
        }
        // 2. analiza miękka z książki (kroki 5–7)
        const prompt = promptKarty();
        czesci.push(`<details class="zb-el prompt-zw" ${stanAI.s === "ok" ? "" : "open"}><summary><b>Analiza miękka, ryzyka, prognoza zysku i podsumowanie</b> <small class="mut">(kroki 5–7)</small> <span id="zb-st-ai">${AI.znacznik(stanAI, esc)}</span></summary>
               ${przyp("Co zawiera prompt i co się stanie z odpowiedzią", `Cały nasz raport + pytania z kroków 5–6, obietnice zarządu, segmenty, SWOT, prognoza i podsumowanie. AI zwraca sam JSON; pewne „nie” przyjmuje się samo, każde „tak” czeka na Twoje ✓.`)}
               <div class="prompt-box"><details class="pokaz-prompt"><summary>Pokaż / edytuj treść promptu</summary><pre id="prompt">${esc(prompt)}</pre></details><button class="glowny" id="kopiuj">Kopiuj prompt</button></div>
               <h3 style="margin-top:10px">Wklej JSON od AI <small class="mut" id="ai-data">${my.ai_data ? "zapisano " + esc(my.ai_data) : ""}</small></h3>
               <textarea class="notatki ai" rows="3" id="ai" placeholder="Wklej tutaj odpowiedź AI (JSON) — zapisze się w tej przeglądarce.">${esc(my.ai || "")}</textarea>
               <div id="ai-modele">${modeleHTML()}</div>
               <details class="kolejny"><summary><b>+ Odpowiedź kolejnego modelu</b> <small class="mut">(opcjonalnie — głosowanie kilku modeli)</small></summary>
               <p class="mut male">Wklej ten prompt do innego modelu i dodaj jego JSON — odpowiedzi się łączą (głos ważony pewnością, remis → ostrożniej).</p>
               <textarea class="notatki ai" rows="3" id="ai-inny" placeholder="JSON od kolejnego modelu"></textarea>
               <p><label class="male">Model <input id="ai-inny-model" type="text" placeholder="np. Gemini" style="width:200px"></label> <button id="ai-dodaj">Dodaj odpowiedź</button> <span class="male minus" id="ai-inny-blad"></span></p></details></details>`);
        return `<section class="karta zbierz" id="zbierz"><h2>Najpierw zbierz dane z AI</h2>
          <ol class="kroki-ai"><li><b>Kopiuj prompt</b><small>do ChatGPT, Claude albo Gemini z internetem</small></li><li><b>Wklej JSON</b><small>odpowiedź modelu w pole poniżej</small></li><li><b>Przejdź kroki 1–8</b><small>wyniki pojawią się na swoich miejscach</small></li></ol>
          ${przyp("Gdzie trafią odpowiedzi", "Wszystkie prompty tej spółki w jednym miejscu. Wyniki pojawią się w swoich krokach (liczby w kroku 1, pytania do Twojej decyzji w kroku 5, ryzyka w kroku 6, prognoza w wycenie). AI tylko zbiera dane — nie zmienia werdyktu metody.")}
          ${czesci.join("")}</section>`;
    }
    function podlaczUzup() {
        const box = $("zbierz");
        if (!box) return;
        const zapisz = (f) => { const all = load(KEY_UZ, {}); const w = all[ID] || { odp: [] }; w.odp = f(w.odp || []); if (w.odp.length) all[ID] = w; else delete all[ID]; save(KEY_UZ, all); location.reload(); };
        box.addEventListener("click", (e) => {
            const id = e.target.id;
            if (id === "uz-kopiuj") {
                const b = e.target;
                (navigator.clipboard ? navigator.clipboard.writeText($("uz-prompt").textContent) : Promise.reject()).then(() => { b.textContent = "Skopiowano ✓"; }).catch(() => { $("uz-prompt").closest("details").open = true; const r = document.createRange(); r.selectNodeContents($("uz-prompt")); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent = "Zaznaczono — skopiuj"; });
            } else if (id === "uz-dodaj") {
                const t = $("uz-odp").value, d = RAPORT.znajdzDane(t);
                if (!d) { $("uz-blad").hidden = false; $("uz-blad").textContent = "Nie znalazłem JSON-a z polem „dane_finansowe”."; return; }
                const m = String(d.model || "model").trim() || "model";
                zapisz((l) => l.filter((o) => o.model !== m).concat([{ model: m, data: new Date().toISOString().slice(0, 10), ai: t }]));
            } else if (id === "uz-reset") {
                if (window.confirm("Usunąć wszystkie uzupełnienia z AI dla tej spółki?")) zapisz(() => []);
            } else if (e.target.dataset.uzUsun) {
                const m = e.target.dataset.uzUsun;
                if (window.confirm("Usunąć odpowiedź " + m + "?")) zapisz((l) => l.filter((o) => o.model !== m));
            }
        });
    }

    // spółka spoza naszej listy: karta z liczb przepisanych przez AI w zakładce Analiza (RAPORT + SILNIK = ten sam kod metody)
    function kartaAI(ix) {
        const p = load(KEY_PRZ, {})[ID], o = (load("fundamenta_przeglad_obs_v1", []).find((x) => (x.market || "USA") + ":" + x.t === ID)) || {};
        return p ? RAPORT.zOdpowiedzi(p.odp, { t: T, rynek: RYNEK, n: o.n || T, indeksy: ix }, PRZ.znajdzJSON) : null;
    }
    function raportAIHTML() {
        const a = K.ai, uw = a.kontrole.filter((x) => x.s === "uwaga"), n = a.notowania || {};
        const rozb = a.rozbieznosci.slice(0, 30).map((r) => `<li>${esc(r.gdzie)} · ${esc(r.pole)}: ${r.wartosci.map(([m, v]) => `${esc(m)} ${num(v, 1)}`).join(", ")} → mediana ${num(r.mediana, 1)}</li>`).join("");
        const zr = (l) => l.map(([d, z]) => `<li>${esc(d)}: ${z ? esc(z) : '<span class="minus">brak źródła</span>'}</li>`).join("");
        return `<section class="karta ai-raport" id="raport_ai"><h2>Raport z AI — sprawdź źródła</h2>
          <p>Tej spółki nie ma w naszych danych. Liczby przepisał${a.modele.length > 1 ? "y modele" : " model"} <b>${esc(a.modele.join(", ") || "AI")}</b> (${esc(a.data || "")}) z raportów spółki; wszystkie kroki metody liczy aplikacja tym samym kodem co dla spółek z listy.${a.modele.length > 1 ? " Każda liczba to mediana modeli." : " Dodaj drugi model w skanerze (Spółki spoza naszej listy) — różnice ponad 5 % zostaną zaznaczone."}</p>
          <p class="mut male">Kurs i zmienność z punktów podanych przez AI (ADR / ATR → zmienność roczna, nasze przybliżenie).${a.przeliczenie && a.przeliczenie.z ? ` Kwoty przeliczone z ${esc(a.przeliczenie.z)} po kursie ${num(a.przeliczenie.kurs, 4)}.` : ""}${n.zrodlo ? " Notowania: " + esc(n.zrodlo) + "." : ""}</p>
          <ul class="male">${a.kontrole.map((x) => `<li class="${x.s === "uwaga" ? "minus" : ""}">${x.s === "uwaga" ? "⚠" : "✓"} ${esc(x.t)}</li>`).join("")}</ul>
          ${uw.length ? "" : '<p class="male plus">Liczby przeszły kontrole spójności.</p>'}
          ${rozb ? `<details class="tabela"><summary>Różnice między modelami (${a.rozbieznosci.length})</summary><ul class="male">${rozb}</ul></details>` : ""}
          <details class="tabela"><summary>Źródła liczb</summary><h4>Lata obrotowe</h4><ul class="male">${zr(a.zrodla_lat)}</ul><h4>Kwartały</h4><ul class="male">${zr(a.zrodla_kw)}</ul>
            ${a.prognoza && (ok(a.prognoza.wzrost5) || ok(a.prognoza.wzrost3) || ok(a.prognoza.zysk3) || ok(a.prognoza.zysk5)) ? `<p class="male"><b>Długoterminowo (3–5 lat):</b> ${[ok(a.prognoza.wzrost5) ? `zysk +${num(a.prognoza.wzrost5, 1)}% rocznie (5 l)` : "", ok(a.prognoza.wzrost3) ? `+${num(a.prognoza.wzrost3, 1)}% rocznie (3 l)` : "", ok(a.prognoza.zysk3) ? `zysk za 3 lata ${num(a.prognoza.zysk3, 0)} mln` : "", ok(a.prognoza.zysk5) ? `za 5 lat ${num(a.prognoza.zysk5, 0)} mln` : "", ok(a.prognoza.przychody5) ? `przychody +${num(a.prognoza.przychody5, 1)}% rocznie (5 l)` : ""].filter(Boolean).join(" · ")}${a.prognoza.zrodloDl ? ` — ${esc(a.prognoza.zrodloDl)}` : ""}</p>` : ""}
            ${a.prognoza && a.prognoza.zrodlo ? `<p class="male"><b>Prognoza:</b> ${esc(a.prognoza.zrodlo)}</p>` : ""}</details>
          <p class="male"><a href="index.html#${encodeURIComponent(ID)}">Odpowiedzi modeli w skanerze →</a></p></section>`;
    }

    const sciezka = RYNEK === "GPW" ? `data/gpw/spolki/${encodeURIComponent(T)}.json` : `data/spolki/${encodeURIComponent(T)}.json`;
    // progi percentyli oceny jakości USA — przed pierwszym przeliczeniem karty z AI (SILNIK.ocena)
    const indeksy = Promise.all([fetch("data/indeksy.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).catch(() => ({})), SILNIK.wczytajProgiJakosci()]).then(([ix]) => ix);
    fetch(sciezka, { cache: "no-cache" }).then((r) => r.ok ? r.json() : r.status === 404 ? null : Promise.reject(Error("HTTP " + r.status)))
        .then((k) => indeksy.then((ix) => {
            IX = ix || {};
            if (k) {
                K0 = k;
                const odp = (load(KEY_UZ, {})[ID] || {}).odp;
                return odp && odp.length && k.metoda ? RAPORT.uzupelnij(k, RYNEK, odp, IX, k.metoda.rynek_r1) : k;
            }
            const a = kartaAI(IX);          // nasze dane są nadrzędne — raport z AI tylko dla spółek spoza listy
            if (!a) throw Error("tej spółki nie ma w naszych danych. Dodaj ją w skanerze (sekcja „Spółki spoza naszej listy”) i wklej odpowiedź AI z liczbami — powstanie karta z danych z AI");
            return a;
        })).then((k) => {
        K = k; O = k.metoda; WAL = RYNEK === "GPW" ? "PLN" : "USD";
        if (!O) throw Error("brak oceny metody w danych — uruchom python -m momentum.metoda");
        document.title = (K.n || T) + " · Fundamenta";
        $("analiza").innerHTML = '<div class="uklad">' + naglowek() + '<div class="tresc">' + (K.zrodlo === "AI" ? raportAIHTML() : "") + zbierzHTML() + podsumowanieHTML() + (USA_JK() ? krokJakosc() + krokiJakosci() + krok4() + krok5() + krok6() + krok7()
                : krok1() + krok2() + krokFin() + krok3() + krok4() + krok5() + krok6() + krok7()) + krokMomentum()
            + '<div class="stopka">Liczby z raportów finansowych; ocena biznesu, ryzyk i prognoz należy do Ciebie. Narzędzie analityczne, nie rekomendacja.</div></div></div>';
        podlacz(); podlaczUzup(); podlaczMikro(); rysujWycene(); sledzKroki(); otworzKrok(location.hash); podlaczStronicowanie();
    }).catch((e) => { $("blad").hidden = false; $("blad").textContent = "Nie udało się wczytać spółki " + T + ": " + e.message; });
})();
