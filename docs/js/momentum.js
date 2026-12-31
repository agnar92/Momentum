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
    const Z = [["max", "Cała historia"], ["10l", "10 lat"], [260, "5 lat"], [104, "2 lata"], [52, "1 rok"], [30, "30 tygodni"]], NAZWA = Object.fromEntries(Z);
    const F = { kurs: "var(--tekst)", linia: "var(--s2)", l30: "#8b6fd6", indeks: "var(--s1)" };
    let d = null, NL = {}, lista = "LATA", otwarte = [], widok = "", zakres = "10l", tlo = true, l30 = false;

    // ---------- lista „na lata” ----------
    function wierszLata(w, i) {
        const ma = d.wPf(w.t, "USA"), h = NL.h["USA:" + w.t].c.slice(-121).filter(ok), krok = h.length > 60 ? 2 : 1, mini = h.filter((_, k) => (h.length - 1 - k) % krok === 0);
        const co = i < N.KUP ? `<span class="pill ${ma ? "dobry" : "neutr"}">${ma ? "masz — trzymaj" : "do kupienia"}</span>` : '<span class="mut">rezerwa</span>';
        return `<tr data-mom="USA:${esc(w.t)}"><td class="kat-nr"><b>${i + 1}</b></td><td class="firma c-firma"><button type="button" class="mom-nazwa">${esc(w.n || w.t)}</button><small>${esc(w.t)}${w.s ? " · " + esc(w.s) : ""}</small></td>
            <td class="mom-mini">${WY.miniLinia(mini, [w.v0, w.v1])}</td><td class="n" data-l="Prosta na rok">${proc(w.rok)}</td><td class="n" data-l="W kanale">${num(w.czas * 100, 0)} % czasu</td><td class="n" data-l="Punkty"><b>${num(w.pkt)}</b></td><td class="n" data-l="Od prostej"><span class="${kol(w.odl)}">${proc(w.odl)}</span></td><td class="c-szer" data-l="Co zrobić">${co}</td></tr>`;
    }
    function lataHTML() {
        const r = N.ranking(NL.rows), top = new Set(r.slice(0, N.KUP).map((w) => w.t)), poza = d.portfel("USA").filter((t) => NL.rows.some((w) => w.t === t) && !top.has(t));
        if (!r.length) return '<p class="mut">Nie udało się wczytać listy.</p>';
        const tab = (l, od) => `<div class="tabela-wrap"><table class="mob-karty kat-tab mom-lata"><thead><tr><th>#</th><th>Spółka</th><th>10 lat</th><th class="n" title="O ile rocznie rośnie prosta regresji z 10 lat">Prosta rośnie na rok</th><th class="n" title="Ile miesięcy z ostatnich 10 lat kurs był w kanale">W kanale</th><th class="n" title="Wzrost prostej na rok × czas w kanale">Punkty</th><th class="n" title="Kurs wobec prostej regresji z 10 lat">Dziś od prostej</th><th>Co zrobić</th></tr></thead><tbody>${l.map((w, i) => wierszLata(w, od + i)).join("")}</tbody></table></div>`;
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
        Z.slice(2).forEach(([z]) => { const l = N.linia(c, c.length >= 0.96 * z ? Math.min(z, c.length) : z); if (l) o[z] = l; });
        const h = NL.h[k.klucz];
        if (h) [["max", 0], ["10l", 120]].forEach(([z, okno]) => { const x = N.ocen(h.c, okno); if (x) o[z] = Object.assign(x, { h }); });
        return o;
    }
    // te same kafelki i ten sam kanał w każdym zakresie: prosta ± 2 × odchylenie standardowe samej prostej z 30 % zakresu (10 lat: 36 miesięcy)
    const opisK = (l, co) => `kanał: prosta ± 2 × odchylenie prostej z ${l.km} ${co}`;
    const kafle = (l, tytul, ile, op, prog = "") => blok(tytul, ile, op, kol(l.rok != null ? l.rok : l.kat)) + blok("Czas w kanale", `${num(l.czas * 100, 0)} %`, prog, l.czas > N.CZAS ? "plus" : "minus")
        + blok("Dziś od prostej", proc(l.odl), Math.abs(Math.log(1 + l.odl)) <= l.kanal ? "w kanale" : l.odl > 0 ? "nad kanałem" : "pod kanałem") + blok("Szerokość kanału", `${proc(Math.exp(-l.kanal) - 1)} / ${proc(Math.exp(l.kanal) - 1)}`, l.kanal < 0.02 ? "prosta prawie płaska, brak trendu" : "dół / góra");
    function wykresy(k) {
        const L = k.zak, jest = Z.filter(([z]) => L[z]);
        if (!jest.length) return '<section class="karta"><p class="mut">Za mało notowań na wykres.</p></section>';
        const z = L[zakres] ? zakres : jest[0][0], l = L[z], max = z === "max" || z === "10l", ix = d.IX[rynekN(k.rk)], przyc = jest.map(([a, n]) => `<button type="button" data-zakres="${a}" aria-pressed="${a === z}">${n}</button>`).join("");
        const rys = (o) => WY.linia(Object.assign({ szer: 1180, prawy: 118, kolorPodpisow: true, log: true }, o));
        let w1, kaf, op;
        if (max) {
            const x = N.miesiace(l.h).slice(l.od), v = l.h.c.slice(l.od), kr = Math.log(l.v1 / l.v0) / (v.length - 1), pas = (m) => v.map((_, i) => l.v0 * Math.exp(kr * i + m * l.kanal));
            const co = v.length > 360 ? 10 : v.length > 150 ? 5 : 2, xt = x.map((q, i) => i).filter((i) => x[i].slice(5) === "01" && +x[i].slice(0, 4) % co === 0 && i > v.length * 0.05 && i < v.length * 0.94);
            w1 = rys({ tytul: `Kurs, prosta regresji i kanał: ${NAZWA[z]}`, wys: 460, x, xfmt: (q) => q.slice(0, 4), xTicks: [0, ...xt, v.length - 1], fmt: cena, pasmo: { dol: pas(-1), gora: pas(1) },
                serie: [{ v: pas(0), kolor: F.linia, nazwa: "Prosta", szer: 3.5, etykieta: `prosta ${cena(l.v1)}` }, { v, kolor: F.kurs, nazwa: "Kurs", szer: 1.6, etykieta: `${k.t} ${cena(v[v.length - 1])}` }] })
                + leg([[F.kurs, "kurs"], [F.linia, `prosta regresji: ${NAZWA[z].toLowerCase()}`], ["color-mix(in srgb, var(--s2) 35%, transparent)", opisK(l, "miesięcy")]]);
            kaf = kafle(l, "Prosta rośnie na rok", proc(l.rok), `${proc(Math.pow(1 + l.rok, 1 / 12) - 1, 2)} na miesiąc`, z === "10l" ? "na listę: ponad 80 %" : "") + blok("Kurs bez najlepszego roku", proc(l.bez), "rocznie", kol(l.bez));
            op = `Kurs na koniec miesiąca, ${mies(x[0])} – ${mies(x[x.length - 1])}, z dywidendami i splitami, skala logarytmiczna.${l.rok > 0 ? "" : " Prosta opada, więc to nie jest spółka na lata."}`;
        } else {
            const c = k.ceny.c, D = k.ceny.d, od = c.length - l.n, baza = c[od], x = D.slice(od), pr = (v) => Math.abs(v - 1) < 0.005 ? "0 %" : proc(v - 1), kurs = c.slice(od).map((v) => v / baza), war = (v) => cena(v * baza), l3 = L[30];
            const m = ix ? Object.fromEntries(ix.d.map((q, i) => [q, ix.c[i]])) : {}, iv = x.map((q) => m[q]), ib = iv.find(ok), ind = ib ? iv.map((v) => ok(v) ? v / ib : null) : null, ost = ind && ind.filter(ok).slice(-1)[0], pas = (q) => l.v.map((v) => v / baza * Math.exp(q * l.kanal));
            const s3 = l30 && z !== 30 && l3 ? new Array(l.n - 30).fill(null).concat(l3.v.map((v) => v / baza)) : null;
            w1 = rys({ tytul: `Kurs i linia regresji (${NAZWA[z]})`, wys: 440, x, xfmt: mies, xTicks: [0, 1, 2, 3, 4, 5].map((i) => Math.round(i * (x.length - 1) / 5)), fmt: pr, pasmo: { dol: pas(-1), gora: pas(1) },
                serie: [...(tlo && ind ? [{ v: ind, kolor: F.indeks, nazwa: rynekN(k.rk), szer: 1.5, etykieta: `${rynekN(k.rk)} ${pr(ost)}` }] : []), { v: pas(0), kolor: F.linia, nazwa: "Linia", szer: 3.5, koniec: false, fmt: war },
                    ...(s3 ? [{ v: s3, kolor: F.l30, nazwa: "Linia, 30 tygodni", szer: 3, koniec: false, fmt: war }] : []), { v: kurs, kolor: F.kurs, nazwa: "Kurs", szer: 1.7, fmt: (v) => `${war(v)} (${pr(v)})`, etykieta: `${k.t} ${pr(kurs[kurs.length - 1])}` }] })
                + leg([[F.kurs, "kurs"], [F.linia, `prosta regresji: ${NAZWA[z]}`], ...(s3 ? [[F.l30, "linia: 30 tygodni"]] : []), ["color-mix(in srgb, var(--s2) 35%, transparent)", opisK(l, "tygodni")], ...(tlo && ind ? [[F.indeks, rynekN(k.rk)]] : [])]);
            const sila = ind ? kurs.map((v, i) => ok(ind[i]) ? v / ind[i] : null) : null, nad = sila && sila.filter(ok).slice(-1)[0] - 1;
            if (sila) w1 += `<h3>Siła wobec rynku (${esc(rynekN(k.rk))})</h3><p class="mut male">Linia w górę = spółka rośnie szybciej niż rynek.</p>` + rys({ tytul: "Siła wobec rynku", wys: 190, x, xfmt: mies, xTicks: [0, Math.round((x.length - 1) / 2), x.length - 1], fmt: pr, poziomy: [{ v: 1, nazwa: "" }], serie: [{ v: sila, kolor: F.indeks, nazwa: `Wobec ${rynekN(k.rk)}`, szer: 2.2, etykieta: pr(nad + 1) }] });
            kaf = z > 100 ? kafle(l, "Prosta rośnie na miesiąc", proc(Math.pow(1 + l.kat, 52.18 / 12) - 1, 1), `${proc(l.razem)} przez cały zakres`) : kafle(l, "Prosta rośnie na tydzień", proc(l.kat, 1), `${proc(l.razem)} przez cały zakres`);
            if (ok(nad)) kaf += blok(`Wobec ${esc(rynekN(k.rk))}`, proc(nad), nad < 0 ? "słabsza od rynku" : "silniejsza od rynku", kol(nad));
            op = `Zmiana w procentach od ${x[0]}, z dywidendami, skala logarytmiczna.`;
        }
        const kat = (a) => a.kat != null ? a.kat : Math.pow(1 + a.rok, 1 / 52.18) - 1;
        return `<section class="karta" id="mom-wykresy"><div class="mom-nag"><h2>Kurs i linia regresji</h2><span class="mom-prz">${przyc}</span>${max ? "" : `<span class="mom-pola"><label><input type="checkbox" id="mom-tlo"${tlo ? " checked" : ""}> ${esc(rynekN(k.rk))}</label>${z === 30 ? "" : `<label><input type="checkbox" id="mom-l30"${l30 ? " checked" : ""}> linia 30 tygodni</label>`}</span>`}</div>
            <div class="liczby">${kaf}</div><p class="mut male">${op}</p>${w1}
            <h3>Czy rośnie w każdym zakresie?</h3><div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Zakres</th><th>Kierunek</th><th class="n">Na miesiąc</th><th class="n">Czas w kanale</th><th class="n">Dziś od prostej</th></tr></thead><tbody>${jest.map(([a, n]) => { const q = L[a], t = kat(q); return `<tr><td>${n}</td><td class="${kol(t)}">${t > 0 ? "▲ rośnie" : "▼ opada"}</td><td class="n"><b>${proc(Math.pow(1 + t, 52.18 / 12) - 1, 1)}</b></td><td class="n">${num(q.czas * 100, 0)} %</td><td class="n">${proc(q.odl)}</td></tr>`; }).join("")}</tbody></table></div></section>`;
    }
    function miejsca(k) {
        const o = [];
        if (k.rk === "USA") {
            const i = N.ranking(NL.rows).findIndex((w) => w.t === k.t), w = NL.rows.find((x) => x.t === k.t), pct = (x) => `${num(x * 100, 0)} %`;
            o.push(`<b>Na lata:</b> ${i >= 0 && i < N.POKAZ ? `miejsce ${i + 1}${i < N.KUP ? "" : " (rezerwa)"}` : i >= 0 ? "poza pierwszą 30" : !w ? "spoza 100 największych z USA" : !ok(w.rok) ? "krócej niż 3 lata na giełdzie" : w.rok <= 0 ? "prosta opada" : w.czas <= N.CZAS ? `w kanale tylko ${pct(w.czas)} czasu` : "kurs dziś poza kanałem"}`);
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
        if (!otwarte.includes(klucz)) { otwarte.push(klucz); zakres = lista === "LATA" ? "10l" : 30; }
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
        else if (x.zakres) { zakres = ok(+x.zakres) ? +x.zakres : x.zakres; $("mom-wykresy").outerHTML = wykresy(d.karty[widok]); }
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
