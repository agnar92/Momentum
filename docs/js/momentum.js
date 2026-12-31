/* Strona Momentum w układzie programu Momentum na Windows (użytkownik, grudzień 2026): trzy listy pod przyciskami (Na lata, USA, GPW), a każda spółka otwiera się
   w osobnej zakładce: kurs z linią wybranego zakresu i kanałem, siła wobec rynku, zgodność zakresów, liczby, Ichimoku i analiza AI.
   Listy z 30 tygodni rysuje przeglad-widok.js (MOM_DANE), rachunek „Na lata” jest w nalata.js. */
"use strict";
(function (root) {
    const N = root.NALATA, $ = (id) => document.getElementById(id), ok = (x) => typeof x === "number" && Number.isFinite(x);
    const { esc } = M;
    const num = (x, k = 1) => ok(x) ? x.toFixed(k).replace(".", ",") : "–";
    const proc = (x, k = 0) => !ok(x) ? "–" : +(Math.abs(x) * 100).toFixed(k) === 0 ? "0 %" : `${x < 0 ? "−" : "+"}${num(Math.abs(x) * 100, k)} %`;
    const kol = (x) => ok(x) ? (x < 0 ? "minus" : "plus") : "";
    const cena = (x) => ok(x) ? num(x, x >= 100 ? 0 : x >= 10 ? 1 : 2) : "–";
    const kwota = (x) => !ok(x) ? "–" : Math.abs(x) >= 1e12 ? num(x / 1e12, 2) + " bln" : Math.abs(x) >= 1e9 ? num(x / 1e9, Math.abs(x) >= 1e11 ? 0 : 1) + " mld" : num(x / 1e6, 0) + " mln";
    const mies = (d) => `${d.slice(5, 7)}.${d.slice(0, 4)}`;
    const Z = [["max", "Cała historia"], [260, "5 lat"], [104, "2 lata"], [52, "1 rok"], [30, "30 tygodni"]], NAZWA = Object.fromEntries(Z);
    const F = { kurs: "var(--tekst)", linia: "var(--s2)", l30: "#8b6fd6", indeks: "var(--s1)" };
    let d = null, NL = {}, lista = "LATA", otwarte = [], widok = "", zakres = "max", tlo = true, l30 = false;

    // ---------- lista „na lata” ----------
    function wierszLata(w, i, cz) {
        const m = i + 1, ma = d.wPf(w.t, "USA"), h = NL.h["USA:" + w.t].c.filter(ok), krok = Math.max(1, Math.floor(h.length / 60)), mini = h.filter((_, k) => (h.length - 1 - k) % krok === 0);
        const co = cz[w.t] ? `<span class="pill ${ma ? "dobry" : "neutr"}">${ma ? "masz — trzymaj" : "do kupienia"}</span>` : '<span class="mut">rezerwa</span>';
        return `<tr data-mom="USA:${esc(w.t)}"><td class="kat-nr"><b>${m}</b></td><td class="firma c-firma"><button type="button" class="mom-nazwa">${esc(w.n || w.t)}</button><small>${esc(w.t)}${w.s ? " · " + esc(w.s) : ""}</small></td>
            <td class="mom-mini">${WY.miniLinia(mini, [w.v0, w.v1])}</td><td class="n" data-l="Bez najl. roku"><b>${proc(w.bez)}</b></td><td class="n" data-l="R²">${num(w.r2, 2)}</td><td data-l="Tempo"><span class="${{ szybciej: "plus", wolniej: "minus", opada: "minus" }[N.slowo(w.tempo)] || ""}">${N.slowo(w.tempo)}</span></td>
            <td class="n" data-l="Część"><b>${cz[w.t] ? `${num(cz[w.t] * 100, 0)} %` : "–"}</b></td><td class="c-szer" data-l="Co zrobić">${co}</td></tr>`;
    }
    function lataHTML() {
        const r = N.ranking(NL.rows), cz = N.czesci(r), poza = d.portfel("USA").filter((t) => NL.rows.some((w) => w.t === t) && !cz[t]);
        if (!r.length) return '<p class="mut">Nie udało się wczytać listy.</p>';
        const tab = (l, od) => `<div class="tabela-wrap"><table class="mob-karty kat-tab mom-lata"><thead><tr><th>#</th><th>Spółka</th><th>Cała historia</th><th class="n" title="Średni wzrost roczny po odjęciu najlepszych 12 miesięcy">Na rok, bez najlepszego roku</th><th class="n" title="1 = idealnie równy wzrost">Równość R²</th><th title="Ostatnie 2 lata wobec całej historii">Tempo</th><th class="n">Część pieniędzy</th><th>Co zrobić</th></tr></thead><tbody>${l.map((w, i) => wierszLata(w, od + i, cz)).join("")}</tbody></table></div>`;
        return `<p class="mut male">Dane do końca ${mies(NL.mies)}. Warunki spełnia ${r.length} z ${NL.pula} spółek.</p>${tab(r.slice(0, N.KUP), 0)}
            <details class="kat-rez"><summary>Miejsca 11–30: rezerwa</summary>${tab(r.slice(N.KUP, N.POKAZ), N.KUP)}</details>
            ${poza.length ? `<p class="male"><b>Z Twojego portfela poza pierwszą 10:</b> ${poza.map(esc).join(", ")}. <span class="mut">To sygnał sprzedaży tylko dla spółek kupionych z tej listy.</span></p>` : ""}`;
    }

    // ---------- karta ----------
    const leg = (l) => `<div class="legenda">${l.map(([k, t]) => `<span style="--k:${k}">${t}</span>`).join("")}</div>`;
    const rynekN = (rk) => rk === "GPW" ? "WIG20" : "S&P 500";
    const blok = (n, v, o = "", k = "") => v === "–" ? "" : `<div class="liczba"><small>${n}</small><b class="${k}">${v}</b>${o ? `<small>${o}</small>` : ""}</div>`;
    function zakresy(k) {
        const c = k.ceny ? k.ceny.c : [], o = {};
        Z.slice(1).forEach(([z]) => { const l = N.linia(c, c.length >= 0.96 * z ? Math.min(z, c.length) : z); if (l) o[z] = l; });
        const h = NL.h[k.klucz], x = h && N.ocen(h.c);
        if (x) o.max = Object.assign(x, { h });
        return o;
    }
    function wykresy(k) {
        const L = k.zak, jest = Z.filter(([z]) => L[z]);
        if (!jest.length) return '<section class="karta"><p class="mut">Za mało notowań na wykres.</p></section>';
        const z = L[zakres] ? zakres : jest[0][0], l = L[z], max = z === "max", ix = d.IX[rynekN(k.rk)], przyc = jest.map(([a, n]) => `<button type="button" data-zakres="${a}" aria-pressed="${a === z}">${n}</button>`).join("");
        const rys = (o) => WY.linia(Object.assign({ szer: 1180, prawy: 118, kolorPodpisow: true, log: true }, o));
        let w1, kaf, op;
        if (max) {
            const n = l.h.c.findIndex(ok), x = N.miesiace(l.h).slice(n), v = l.h.c.slice(n), kr = Math.log(l.v1 / l.v0) / (v.length - 1), pas = (m) => v.map((_, i) => l.v0 * Math.exp(kr * i + m * l.odch));
            const co = v.length > 360 ? 10 : v.length > 150 ? 5 : 2, xt = x.map((q, i) => i).filter((i) => x[i].slice(5) === "01" && +x[i].slice(0, 4) % co === 0 && i > v.length * 0.05 && i < v.length * 0.94);
            w1 = rys({ tytul: "Kurs i linia z całej historii", wys: 460, x, xfmt: (q) => q.slice(0, 4), xTicks: [0, ...xt, v.length - 1], fmt: cena, pasmo: { dol: pas(-2), gora: pas(2) },
                serie: [{ v: pas(0), kolor: F.linia, nazwa: "Linia", szer: 3.5, etykieta: `linia ${cena(l.v1)}` }, { v, kolor: F.kurs, nazwa: "Kurs", szer: 1.6, etykieta: `${k.t} ${cena(v[v.length - 1])}` }] })
                + leg([[F.kurs, "kurs"], [F.linia, "linia z całej historii"], ["color-mix(in srgb, var(--s2) 35%, transparent)", "kanał ± 2 odchylenia"]]);
            kaf = blok("Wzrost linii na miesiąc", proc(Math.pow(1 + l.rok, 1 / 12) - 1, 2), `${proc(l.rok)} rocznie`, kol(l.rok)) + blok("Bez najlepszego roku", proc(l.bez), "rocznie", kol(l.bez)) + blok("Równość wzrostu R²", num(l.r2, 2), "1 = idealnie równo")
                + blok("Tempo z 2 lat", N.slowo(l.tempo), "wobec całej historii", l.tempo > 1.2 ? "plus" : l.tempo < 0.8 ? "minus" : "") + blok("Kurs wobec linii", proc(v[v.length - 1] / l.v1 - 1), Math.abs(l.z) <= 2 ? "w kanale" : l.z > 0 ? "nad kanałem" : "pod kanałem");
            op = `Kurs na koniec miesiąca, ${mies(x[0])} – ${mies(x[x.length - 1])} (${num(l.lat, 0)} lat), z dywidendami i splitami, skala logarytmiczna.`;
        } else {
            const c = k.ceny.c, D = k.ceny.d, od = c.length - l.n, baza = c[od], x = D.slice(od), pr = (v) => Math.abs(v - 1) < 0.005 ? "0 %" : proc(v - 1), kurs = c.slice(od).map((v) => v / baza), war = (v) => cena(v * baza), l3 = L[30];
            const m = ix ? Object.fromEntries(ix.d.map((q, i) => [q, ix.c[i]])) : {}, iv = x.map((q) => m[q]), ib = iv.find(ok), ind = ib ? iv.map((v) => ok(v) ? v / ib : null) : null, ost = ind && ind.filter(ok).slice(-1)[0], pas = (q) => l.v.map((v) => v / baza * Math.exp(q * l.s));
            const s3 = l30 && z !== 30 && l3 ? new Array(l.n - 30).fill(null).concat(l3.v.map((v) => v / baza)) : null;
            w1 = rys({ tytul: `Kurs i linia regresji (${NAZWA[z]})`, wys: 440, x, xfmt: mies, xTicks: [0, 1, 2, 3, 4, 5].map((i) => Math.round(i * (x.length - 1) / 5)), fmt: pr, pasmo: { dol: pas(-2), gora: pas(2) },
                serie: [...(tlo && ind ? [{ v: ind, kolor: F.indeks, nazwa: rynekN(k.rk), szer: 1.5, etykieta: `${rynekN(k.rk)} ${pr(ost)}` }] : []), { v: pas(0), kolor: F.linia, nazwa: "Linia", szer: 3.5, koniec: false, fmt: war },
                    ...(s3 ? [{ v: s3, kolor: F.l30, nazwa: "Linia, 30 tygodni", szer: 3, koniec: false, fmt: war }] : []), { v: kurs, kolor: F.kurs, nazwa: "Kurs", szer: 1.7, fmt: (v) => `${war(v)} (${pr(v)})`, etykieta: `${k.t} ${pr(kurs[kurs.length - 1])}` }] })
                + leg([[F.kurs, "kurs"], [F.linia, `linia regresji: ${NAZWA[z]}`], ...(s3 ? [[F.l30, "linia: 30 tygodni"]] : []), ["color-mix(in srgb, var(--s2) 35%, transparent)", "kanał: tu mieści się ok. 95 % tygodni"], ...(tlo && ind ? [[F.indeks, rynekN(k.rk)]] : [])]);
            const sila = ind ? kurs.map((v, i) => ok(ind[i]) ? v / ind[i] : null) : null, nad = sila && sila.filter(ok).slice(-1)[0] - 1;
            if (sila) w1 += `<h3>Siła wobec rynku (${esc(rynekN(k.rk))})</h3><p class="mut male">Linia w górę = spółka rośnie szybciej niż rynek.</p>` + rys({ tytul: "Siła wobec rynku", wys: 190, x, xfmt: mies, xTicks: [0, Math.round((x.length - 1) / 2), x.length - 1], fmt: pr, poziomy: [{ v: 1, nazwa: "" }], serie: [{ v: sila, kolor: F.indeks, nazwa: `Wobec ${rynekN(k.rk)}`, szer: 2.2, etykieta: pr(nad + 1) }] });
            const od2 = Math.log(1 + l.z) / Math.max(l.s, 0.005);
            kaf = (z > 100 ? blok("Linia na miesiąc", proc(Math.pow(1 + l.kat, 52.18 / 12) - 1, 1), `${proc(l.razem)} przez cały zakres`, kol(l.kat)) : blok("Linia na tydzień", proc(l.kat, 1), `${proc(l.razem)} przez cały zakres`, kol(l.kat))) + blok("Kurs wobec linii", proc(l.z), od2 > 2 ? "nad kanałem" : od2 < -2 ? "pod kanałem" : "w kanale")
                + blok("Wahania wokół linii", `± ${num((Math.exp(l.s) - 1) * 100, 0)} %`, "typowe odchylenie kursu") + (ok(nad) ? blok(`Wobec ${esc(rynekN(k.rk))}`, proc(nad), nad < 0 ? "słabsza od rynku" : "silniejsza od rynku", kol(nad)) : "");
            op = `Zmiana w procentach od ${x[0]}, z dywidendami, skala logarytmiczna.`;
        }
        const kat = (a) => a.kat != null ? a.kat : Math.pow(1 + a.rok, 1 / 52.18) - 1;
        return `<section class="karta" id="mom-wykresy"><div class="mom-nag"><h2>Kurs i linia regresji</h2><span class="mom-prz">${przyc}</span>${max ? "" : `<span class="mom-pola"><label><input type="checkbox" id="mom-tlo"${tlo ? " checked" : ""}> ${esc(rynekN(k.rk))}</label>${z === 30 ? "" : `<label><input type="checkbox" id="mom-l30"${l30 ? " checked" : ""}> linia 30 tygodni</label>`}</span>`}</div>
            <div class="liczby">${kaf}</div><p class="mut male">${op}</p>${w1}
            <h3>Czy rośnie w każdym zakresie?</h3><div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Zakres</th><th>Kierunek</th><th class="n">Na miesiąc</th><th class="n">Kurs wobec linii</th></tr></thead><tbody>${jest.map(([a, n]) => { const q = L[a], t = kat(q); return `<tr><td>${n}</td><td class="${kol(t)}">${t > 0 ? "▲ rośnie" : "▼ opada"}</td><td class="n"><b>${proc(Math.pow(1 + t, 52.18 / 12) - 1, 1)}</b></td><td class="n">${proc(q.kat != null ? q.z : Math.exp(q.z * q.odch) - 1)}</td></tr>`; }).join("")}</tbody></table></div></section>`;
    }
    function miejsca(k) {
        const o = [];
        if (k.rk === "USA") {
            const r = N.ranking(NL.rows), i = r.findIndex((w) => w.t === k.t), cz = N.czesci(r), w = NL.rows.find((x) => x.t === k.t);
            o.push(i >= 0 && i < N.POKAZ ? `<b>Na lata:</b> miejsce ${i + 1}${cz[k.t] ? `, część pieniędzy ${num(cz[k.t] * 100, 0)} %` : " (rezerwa)"}` : `<b>Na lata:</b> ${i >= 0 ? "poza pierwszą 30" : !w ? "spoza 100 największych z USA" : !ok(w.rok) ? "krócej niż 3 lata na giełdzie" : Math.abs(w.z) > N.KANAL ? "kurs poza kanałem" : "za słaby wzrost"}`);
        }
        const m = root.KAT.miejsce(root.KAT.ranking(d.wiersze[k.rk], k.rk), d.wiersze[k.rk].find((w) => w.t === k.t), k.rk);
        o.push(`<b>30 tygodni:</b> ${m.m && m.m <= 30 ? `miejsce ${m.m}` : m.m ? "poza pierwszą 30" : esc(m.d)}`);
        return o.join(" · ");
    }
    function karta(klucz) {
        const k = d.karty[klucz];
        if (!k) return '<section class="karta"><p class="mut">Wczytywanie…</p></section>';
        if (k.brak) return `<section class="karta"><h2>${esc(klucz.split(":")[1])}</h2><p class="blad">Nie mam danych tej spółki.</p></section>`;
        const m = k.m || {}, w = d.wiersze[k.rk].find((x) => x.t === k.t) || {}, wal = k.rk === "GPW" ? "zł" : "$";
        return `<section class="karta"><div class="mom-nag"><h2 class="mom-tyt">${esc(k.n || k.t)}</h2><span class="mut">${esc(k.t)}${k.sector ? " · " + esc(k.sector) : ""}${k.country ? " · " + esc(k.country) : ""}</span><b>${cena(m.price)} ${wal}</b>${d.wPf(k.t, k.rk) ? '<span class="pill dobry">masz w portfelu</span>' : ""}</div>
              <p>${miejsca(k)}</p><p class="male"><a href="spolka.html?t=${encodeURIComponent(k.t)}&r=${k.rk.toLowerCase()}">Karta spółki (metoda z książki) →</a>${/^https?:\/\//.test(k.www || "") ? ` · <a href="${esc(k.www)}" target="_blank" rel="noopener noreferrer">strona spółki</a>` : ""}</p></section>
            ${wykresy(k)}
            <section class="karta"><h2>Liczby spółki</h2><div class="liczby">${blok("Kapitalizacja", kwota(m.mcap), wal)}${blok("Beta (5 lat)", num(w.bt))}${blok("6 miesięcy", proc(w.r6), "", kol(w.r6))}${blok("Prognozowane C/Z", num(m.fpe))}
              ${blok("Przychody, 12 miesięcy", proc(m.rev_1y), "", kol(m.rev_1y))}${blok("Przychody, 5 lat łącznie", proc(m.rev_5y), "", kol(m.rev_5y))}${blok("Zysk, 12 miesięcy", proc(m.ni_1y), "", kol(m.ni_1y))}${blok("ROE", proc(m.roe_sec), "", kol(m.roe_sec))}${blok("ROIC", proc(m.roic), "", kol(m.roic))}
              ${blok("Wolna gotówka, 12 miesięcy", kwota(m.fcf_ttm), wal, kol(m.fcf_ttm))}${blok("Dług", kwota(m.debt), wal)}${blok("Gotówka", kwota(m.cash), wal)}${m.raport ? blok("Następny raport", esc(m.raport[0]), { potw: "potwierdzony", szac: "szacowany", termin: "najpóźniej" }[m.raport[1]] || "") : ""}</div></section>
            <section class="karta"><h2>Analiza AI</h2>${d.dodatek(klucz)}<p><button type="button" data-otworz="${esc(klucz)}">Analizuj z AI</button></p></section>
            <section class="karta"><details><summary><b>Ichimoku (tygodnie)</b></summary>${root.KAT.ichimokuHTML(k.ceny)}</details></section>`;
    }

    // ---------- widok ----------
    function rysuj() {
        $("mom-karty").innerHTML = [["", "Listy"], ...otwarte.map((t) => [t, t.split(":")[1]])].map(([t, n]) => `<span class="${t === widok ? "akt" : ""}"><button type="button" data-widok="${esc(t)}"${t === widok ? ' aria-current="page"' : ""}>${esc(n)}</button>${t ? `<button type="button" class="x" data-zamknij="${esc(t)}" aria-label="Zamknij ${esc(n)}">✕</button>` : ""}</span>`).join("");
        $("mom-karty").hidden = !otwarte.length;
        $("mom-listy").hidden = !!widok;
        $("mom-karta").hidden = !widok;
        document.querySelectorAll("[data-lista]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lista === lista));
        document.querySelectorAll("[data-panel]").forEach((p) => { p.hidden = !p.dataset.panel.split(" ").includes(lista); });
        if (widok) $("mom-karta").innerHTML = karta(widok);
    }
    async function otworz(klucz) {
        if (!d) return;
        if (!otwarte.includes(klucz)) { otwarte.push(klucz); zakres = lista === "LATA" ? "max" : 30; }
        widok = klucz; rysuj(); window.scrollTo(0, 0);
        if (d.karty[klucz]) return;
        const [rk, t] = klucz.split(":"), k = await d.karta({ t, market: rk });
        d.karty[klucz] = k ? Object.assign({}, k, { klucz, rk }) : { brak: true };
        if (k) d.karty[klucz].zak = zakresy(d.karty[klucz]);
        if (widok === klucz) rysuj();
    }
    const zamknijAI = () => { if (location.hash) location.hash = ""; };   // panel analizy AI należy do jednej karty

    document.addEventListener("click", (e) => {
        const b = e.target.closest("button"), tr = e.target.closest("tr[data-mom], tr[data-kat]"), x = b ? b.dataset : {};
        if (tr) { zamknijAI(); otworz(tr.dataset.mom || tr.dataset.kat); return; }
        if (!b) return;
        if (x.lista) { lista = x.lista; rysuj(); } else if (x.widok != null) { zamknijAI(); widok = x.widok; rysuj(); window.scrollTo(0, 0); }
        else if (x.zamknij) { zamknijAI(); otwarte = otwarte.filter((t) => t !== x.zamknij); if (widok === x.zamknij) widok = ""; rysuj(); }
        else if (x.zakres) { zakres = x.zakres === "max" ? "max" : +x.zakres; $("mom-wykresy").outerHTML = wykresy(d.karty[widok]); }
        else if (x.otworz && widok) d.analizuj(x.otworz);
    });
    document.addEventListener("change", (e) => {
        if (e.target.id === "mom-tlo") tlo = e.target.checked; else if (e.target.id === "mom-l30") l30 = e.target.checked; else return;
        $("mom-wykresy").outerHTML = wykresy(d.karty[widok]);
    });
    if (/^#prz-mom-usa|^#prz-lista-prompt-usa/.test(location.hash)) lista = "USA"; else if (/gpw/.test(location.hash)) lista = "GPW";   // linki z karty spółki
    rysuj();
    Promise.all([root.MOM_DANE, fetch("data/na_lata.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null)]).then(([x, nl]) => {
        d = Object.assign({ karty: {} }, x); NL = nl || { rows: [], h: {}, pula: 0, mies: "" };
        $("mom-lata").innerHTML = lataHTML();
        rysuj();
    });
})(window);
