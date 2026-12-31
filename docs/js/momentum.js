/* Strona Momentum (użytkownik, grudzień 2026): dwa rankingi, USA i GPW, z wyborem zakresu czasu. Punkty, kanał i kafelki liczą się i wyglądają tak samo w każdym zakresie (nalata.js).
   Klik w spółkę otwiera jej kartę w zakładce. Prompt AI dla pierwszej dziesiątki rysuje przeglad-widok.js (MOM_DANE). */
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
    const Z = [["max", "Cała historia"], ["10l", "10 lat"], ["260", "5 lat"], ["104", "2 lata"], ["52", "1 rok"], ["30", "30 tygodni"]], NAZWA = Object.fromEntries(Z);
    const F = { kurs: "var(--tekst)", linia: "var(--s2)", indeks: "var(--s1)" }, dlugi = (z) => z === "max" || z === "10l";
    const zakresListy = { USA: "10l", GPW: "30" };   // zakresy, które w teście działały najlepiej (research, etap 260)
    let d = null, NL = {}, rk = "USA", otwarte = [], widok = "", zakres = "10l";

    // ---------- rankingi ----------
    const pkt = (o) => num(N.punkty(o), N.punkty(o) >= 100 ? 0 : 1), przyciskiZ = (l, akt, nazwa) => l.map(([z, n]) => `<button type="button" ${nazwa}="${z}" aria-pressed="${z === akt}">${n}</button>`).join("");
    const kapit = (w) => ok(w.mc) ? kwota(w.mc) : "";
    function wiersz(w, m, z) {
        const o = w.z[z], ma = d.wPf(w.t, rk), h = NL.h[rk + ":" + w.t];
        let mini = o.m;
        if (!mini && h) { const v = h.c.slice(z === "10l" ? -121 : 0).filter(ok), krok = Math.max(1, Math.floor(v.length / 60)); mini = v.filter((_, i) => (v.length - 1 - i) % krok === 0); }
        const co = !o.ok ? `<span class="mut">${N.powod(o)}</span>` : m <= N.KUP ? `<span class="pill ${ma ? "dobry" : "neutr"}">${ma ? "masz — trzymaj" : "do kupienia"}</span>` : '<span class="mut">rezerwa</span>';
        return `<tr data-mom="${rk}:${esc(w.t)}"${o.ok ? "" : ' class="mom-nie"'}><td class="kat-nr"><b>${m || "–"}</b></td><td class="firma c-firma"><button type="button" class="mom-nazwa">${esc(w.n || w.t)}</button><small>${esc(w.t)}${w.s ? " · " + esc(w.s) : ""}${kapit(w) ? " · " + kapit(w) : ""}</small></td>
            <td class="mom-mini">${mini ? WY.miniLinia(mini, [o.v0, o.v1]) : ""}</td><td class="n" data-l="Prosta na rok">${proc(o.rok)}</td><td class="n" data-l="W kanale">${num(o.czas * 100, 0)} % czasu</td><td class="n" data-l="Punkty"><b>${pkt(o)}</b></td><td class="n" data-l="Od prostej"><span class="${kol(o.odl)}">${proc(o.odl)}</span></td><td class="c-szer" data-l="Co zrobić">${co}</td></tr>`;
    }
    function rankingHTML() {
        const z = zakresListy[rk], q = NL[rk], przyc = `<p class="mom-prz" role="group" aria-label="Zakres czasu">${przyciskiZ(Z, z, "data-zlisty")}</p>`;
        if (!q) return '<p class="mut">Nie udało się wczytać rankingu.</p>';
        const { dobre, reszta } = N.ranking(q.rows, z), top = new Set(dobre.slice(0, N.KUP).map((w) => w.t)), poza = d.portfel(rk).filter((t) => q.rows.some((w) => w.t === t) && !top.has(t)), rez = dobre.slice(N.KUP, N.POKAZ);
        const tab = (l) => `<div class="tabela-wrap"><table class="mob-karty kat-tab mom-lata"><thead><tr><th>#</th><th>Spółka</th><th>${NAZWA[z]}</th><th class="n" title="O ile rocznie rośnie prosta regresji z wybranego zakresu">Prosta rośnie na rok</th><th class="n" title="Przez jaką część zakresu kurs był w kanale">W kanale</th><th class="n" title="Wzrost prostej na rok × czas w kanale">Punkty</th><th class="n" title="Kurs wobec prostej regresji">Dziś od prostej</th><th>Co zrobić</th></tr></thead><tbody>${l.join("")}</tbody></table></div>`;
        const ry = root.KAT.trend(d.IX[rynekN(rk)]);
        return `${przyc}<p class="mut male">Dane do ${dlugi(z) ? `końca ${mies(q.mies)}` : `tygodnia od ${esc(q.tydz)}`}. Warunki spełnia <b>${dobre.length} z ${q.rows.length}</b> spółek.${dobre.length < N.KUP ? ` To mniej niż ${N.KUP}: resztę pieniędzy trzymaj w gotówce.` : ""}${ry ? ` ${rynekN(rk)} jest ${ry.nad ? "powyżej" : "poniżej"} średniej z 10 miesięcy (${proc(ry.o, 1)}).` : ""}</p>
            ${dobre.length ? tab(dobre.slice(0, N.KUP).map((w, i) => wiersz(w, i + 1, z))) : '<p><b>Dziś żadna spółka nie spełnia warunków w tym zakresie.</b></p>'}
            ${rez.length ? `<details class="kat-rez" data-roz="rez"${rozw.rez ? " open" : ""}><summary>Miejsca 11–${N.KUP + rez.length}: rezerwa</summary>${tab(rez.map((w, i) => wiersz(w, N.KUP + i + 1, z)))}</details>` : ""}
            ${reszta.length ? `<details class="kat-rez" data-roz="nie"${rozw.nie ? " open" : ""}><summary>Rosną, ale nie spełniają warunków (${Math.min(reszta.length, N.POKAZ)} z największą liczbą punktów)</summary>${tab(reszta.slice(0, N.POKAZ).map((w) => wiersz(w, 0, z)))}</details>` : ""}
            ${poza.length ? `<p class="male"><b>Z Twojego portfela poza pierwszą 10:</b> ${poza.map(esc).join(", ")}. <span class="mut">To sygnał sprzedaży tylko dla spółek kupionych z tego rankingu i z tego zakresu.</span></p>` : ""}`;
    }
    const rozw = {};   // rozwinięte części listy zostają otwarte po zmianie zakresu

    // ---------- karta ----------
    const leg = (l) => `<div class="legenda">${l.map(([k, t]) => `<span style="--k:${k}">${t}</span>`).join("")}</div>`;
    const rynekN = (r) => r === "GPW" ? "WIG20" : "S&P 500";
    const blok = (n, v, o = "", k = "") => v === "–" ? "" : `<div class="liczba"><small>${n}</small><b class="${k}">${v}</b>${o ? `<small>${o}</small>` : ""}</div>`;
    function zakresy(k) {
        const o = {}, h = NL.h[k.klucz], c = k.ceny ? k.ceny.c : [];
        Z.forEach(([z]) => { const x = dlugi(z) ? h && N.ocen(h.c, z === "10l" ? 120 : 0) : N.tydzien(c, +z); if (x) o[z] = x; });
        return o;
    }
    const wal = (k) => k.rk === "GPW" ? "zł" : "$";
    const miejsce = (k, z) => { const i = NL[k.rk] ? N.ranking(NL[k.rk].rows, z).dobre.findIndex((w) => w.t === k.t) : -1; return i + 1; };
    // jeden widok dla każdego zakresu: te same kafelki, ten sam kanał i ten sam wykres (użytkownik: „wszystko takie samo w każdym interwale”)
    function wykresy(k) {
        const L = k.zak, jest = Z.filter(([z]) => L[z]);
        if (!jest.length) return '<section class="karta"><p class="mut">Za mało notowań na wykres.</p></section>';
        const z = L[zakres] ? zakres : jest[0][0], l = L[z], h = NL.h[k.klucz], v = dlugi(z) ? h.c.slice(l.od) : k.ceny.c.slice(-l.n), x = dlugi(z) ? N.miesiace(h).slice(l.od) : k.ceny.d.slice(-l.n), n = v.length;
        const kr = Math.log(l.v1 / l.v0) / (n - 1), pas = (q) => v.map((_, i) => l.v0 * Math.exp(kr * i + q * l.kanal)), m = miejsce(k, z), w = wal(k), gl = WY.glbZakres(dlugi(z), k.ceny, h, dlugi(z) ? l.od : k.ceny.c.length - l.n);
        const wyk = WY.linia({ szer: 1180, prawy: 118, wys: 460, kolorPodpisow: true, log: true, tytul: `Kurs, prosta regresji i kanał: ${NAZWA[z]}`, x, xfmt: mies, xTicks: [0, 1, 2, 3, 4, 5].map((i) => Math.round(i * (n - 1) / 5)), fmt: cena, pasmo: { dol: pas(-1), gora: pas(1) }, odcinki: gl,
            serie: [{ v: pas(0), kolor: F.linia, nazwa: "Prosta", szer: 3.5, etykieta: `prosta ${cena(l.v1)}` }, { v, kolor: F.kurs, nazwa: "Kurs", szer: 1.7, etykieta: `${k.t} ${cena(v[n - 1])}` }] });
        return `<section class="karta" id="mom-wykresy"><div class="mom-nag"><h2>Kurs i linia regresji</h2><span class="mom-prz" role="group" aria-label="Zakres czasu">${przyciskiZ(jest, z, "data-zakres")}</span></div>
            <div class="liczby">${blok("Prosta rośnie na rok", proc(l.rok), `${proc(Math.pow(1 + l.rok, 1 / 12) - 1, 1)} na miesiąc`, kol(l.rok))}${blok("Czas w kanale", `${num(l.czas * 100, 0)} %`, "warunek: ponad 80 %", l.czas > N.CZAS ? "plus" : "minus")}${blok("Punkty", l.rok > 0 ? pkt(l) : "0", l.ok ? m ? `miejsce ${m} w rankingu` : "spełnia warunki, poza rankingiem" : N.powod(l), l.ok ? "plus" : "minus")}
            ${blok("Dziś od prostej", proc(l.odl), Math.abs(Math.log(1 + l.odl)) <= l.kanal ? "w kanale" : l.odl > 0 ? "nad kanałem" : "pod kanałem")}${blok("Szerokość kanału", `${proc(Math.exp(-l.kanal) - 1)} / ${proc(Math.exp(l.kanal) - 1)}`, "dół / góra")}${blok("Równość wzrostu (R²)", num(l.r2, 2), `1 = idealnie równo, z ${dlugi(z) ? `${num((n - 1) / 12, 0)} lat` : `${n} tygodni`}`)}${blok("Linie GLB", String(gl.length), gl.length ? [gl.some((q) => !q.akt) ? `przebite: ${gl.filter((q) => !q.akt).length}` : "", ...gl.filter((q) => q.akt).map((q) => `czeka na przebicie: ${cena(q.v)}`)].filter(Boolean).join(", ") : "brak w tym zakresie")}</div>${wyk}
            ${leg([[F.kurs, `kurs (${w}, z dywidendami)`], [F.linia, "prosta regresji"], ["var(--dobry)", "GLB: szczyt wszech czasów niepobity min. 3 miesiące, do przebicia"], ["color-mix(in srgb, var(--s2) 35%, transparent)", `kanał: prosta ± 2 × odchylenie prostej z ${l.km} ${dlugi(z) ? "miesięcy" : "tygodni"}`]])}
            <h3>Wszystkie zakresy</h3><div class="tabela-wrap"><table class="tab-mala"><thead><tr><th>Zakres</th><th class="n">Prosta na rok</th><th class="n">Czas w kanale</th><th class="n">Dziś od prostej</th><th class="n">Punkty</th><th>Ranking ${k.rk}</th></tr></thead><tbody>${jest.map(([a, t]) => { const q = L[a], y = miejsce(k, a); return `<tr><td>${t}</td><td class="n ${kol(q.rok)}"><b>${proc(q.rok)}</b></td><td class="n">${num(q.czas * 100, 0)} %</td><td class="n">${proc(q.odl)}</td><td class="n">${q.rok > 0 ? pkt(q) : "0"}</td><td>${y ? `<b>miejsce ${y}</b>` : `<span class="mut">${N.powod(q) || (k.rk === "USA" ? "spełnia warunki, ale nie jest w 100 największych" : "spełnia warunki, poza rankingiem")}</span>`}</td></tr>`; }).join("")}</tbody></table></div></section>`;
    }
    // siła wobec rynku: zawsze z 5 lat, niezależnie od wybranego zakresu
    function silaHTML(k) {
        const ix = d.IX[rynekN(k.rk)];
        if (!ix || !k.ceny) return "";
        const m = Object.fromEntries(ix.d.map((q, i) => [q, ix.c[i]])), s = k.ceny.c.map((v, i) => ok(m[k.ceny.d[i]]) ? v / m[k.ceny.d[i]] : null), b = s.find(ok);
        if (!b) return "";
        const r = s.map((v) => ok(v) ? v / b : null), x = k.ceny.d, pr = (v) => Math.abs(v - 1) < 0.005 ? "0 %" : proc(v - 1);
        return `<section class="karta"><details><summary><b>Siła wobec rynku (${esc(rynekN(k.rk))}), 5 lat</b></summary><p class="mut male">Linia w górę = spółka rośnie szybciej niż rynek.</p>${WY.linia({ szer: 1180, prawy: 118, wys: 220, kolorPodpisow: true, log: true, tytul: "Siła wobec rynku", x, xfmt: mies, xTicks: [0, Math.round((x.length - 1) / 2), x.length - 1], fmt: pr, poziomy: [{ v: 1, nazwa: "" }], serie: [{ v: r, kolor: F.indeks, nazwa: `Wobec ${rynekN(k.rk)}`, szer: 2.2, etykieta: pr(r.filter(ok).slice(-1)[0]) }] })}</details></section>`;
    }
    function karta(klucz) {
        const k = d.karty[klucz];
        if (!k) return '<section class="karta"><p class="mut">Wczytywanie…</p></section>';
        if (k.brak) return `<section class="karta"><h2>${esc(klucz.split(":")[1])}</h2><p class="blad">Nie mam danych tej spółki.</p></section>`;
        const m = k.m || {}, w = d.wiersze[k.rk].find((x) => x.t === k.t) || {}, wl = wal(k);
        return `<section class="karta"><div class="mom-nag"><h2 class="mom-tyt">${esc(k.n || k.t)}</h2><span class="mut">${esc(k.t)}${k.sector ? " · " + esc(k.sector) : ""}${k.country ? " · " + esc(k.country) : ""}</span><b>${cena(m.price)} ${wl}</b>${d.wPf(k.t, k.rk) ? '<span class="pill dobry">masz w portfelu</span>' : ""}</div>
              <p class="male"><a href="spolka.html?t=${encodeURIComponent(k.t)}&r=${k.rk.toLowerCase()}">Karta spółki (metoda z książki) →</a>${/^https?:\/\//.test(k.www || "") ? ` · <a href="${esc(k.www)}" target="_blank" rel="noopener noreferrer">strona spółki</a>` : ""}</p></section>
            ${wykresy(k)}${silaHTML(k)}
            <section class="karta"><h2>Liczby spółki</h2><div class="liczby">${blok("Kapitalizacja", kwota(m.mcap), wl)}${blok("Beta (5 lat)", num(w.bt))}${blok("6 miesięcy", proc(w.r6), "", kol(w.r6))}${blok("Prognozowane C/Z", num(m.fpe))}
              ${blok("Przychody, 12 miesięcy", proc(m.rev_1y), "", kol(m.rev_1y))}${blok("Przychody, 5 lat łącznie", proc(m.rev_5y), "", kol(m.rev_5y))}${blok("Zysk, 12 miesięcy", proc(m.ni_1y), "", kol(m.ni_1y))}${blok("ROE", proc(m.roe_sec), "", kol(m.roe_sec))}${blok("ROIC", proc(m.roic), "", kol(m.roic))}
              ${blok("Wolna gotówka, 12 miesięcy", kwota(m.fcf_ttm), wl, kol(m.fcf_ttm))}${blok("Dług", kwota(m.debt), wl)}${blok("Gotówka", kwota(m.cash), wl)}${m.raport ? blok("Następny raport", esc(m.raport[0]), { potw: "potwierdzony", szac: "szacowany", termin: "najpóźniej" }[m.raport[1]] || "") : ""}</div></section>
            <section class="karta"><h2>Analiza AI</h2>${d.dodatek(klucz)}<p><button type="button" data-otworz="${esc(klucz)}">Analizuj z AI</button></p></section>
            <section class="karta"><details><summary><b>Ichimoku (tygodnie)</b></summary>${root.KAT.ichimokuHTML(k.ceny)}</details></section>`;
    }

    // ---------- widok ----------
    function rysuj() {
        $("mom-karty").innerHTML = [["", "Rankingi"], ...otwarte.map((t) => [t, t.split(":")[1]])].map(([t, n]) => `<span class="${t === widok ? "akt" : ""}"><button type="button" data-widok="${esc(t)}"${t === widok ? ' aria-current="page"' : ""}>${esc(n)}</button>${t ? `<button type="button" class="x" data-zamknij="${esc(t)}" aria-label="Zamknij ${esc(n)}">✕</button>` : ""}</span>`).join("");
        $("mom-karty").hidden = !otwarte.length;
        $("mom-listy").hidden = !!widok;
        $("mom-karta").hidden = !widok;
        document.querySelectorAll("[data-lista]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lista === rk));
        document.querySelectorAll("[data-panel]").forEach((p) => { p.hidden = p.dataset.panel !== rk; });
        if (d) $("mom-ranking").innerHTML = rankingHTML();
        if (widok) $("mom-karta").innerHTML = karta(widok);
    }
    // wyszukiwarka: wszystkie spółki z USA (od 2 mld USD) i GPW, nie tylko te z rankingów
    function podpowiedzi() {
        const q = $("mom-q").value, l = d ? N.szukaj(d.wiersze, q) : [];
        $("mom-pod").hidden = !q.trim();
        $("mom-pod").innerHTML = l.length ? l.map((w) => `<button type="button" data-szukana="${w.r}:${esc(w.t)}"><b>${esc(w.t)}</b> ${esc(w.n)} <span class="mut male">${w.r}</span></button>`).join("") : `<p class="mut male">${d ? "Nie ma takiej spółki. Są tu spółki z USA od 2 mld USD oraz WIG20, mWIG40 i sWIG80." : "Wczytywanie…"}</p>`;
        return l;
    }
    const zamknijSzukanie = () => { $("mom-q").value = ""; $("mom-pod").hidden = true; };
    async function otworz(klucz) {
        if (!d) return;
        if (!otwarte.includes(klucz)) { otwarte.push(klucz); zakres = zakresListy[klucz.split(":")[0]]; }
        widok = klucz; rysuj(); window.scrollTo(0, 0);
        if (d.karty[klucz]) return;
        const [r, t] = klucz.split(":"), k = await d.karta({ t, market: r });
        if (k && r === "USA" && !NL.h[klucz]) { const h = await fetch(`data/mies/${encodeURIComponent(t)}.json`, { cache: "no-cache" }).then((x) => x.ok ? x.json() : null).catch(() => null); if (h) NL.h[klucz] = h; }   // spoza rankingu: długa historia w osobnym pliku
        d.karty[klucz] = k ? Object.assign({}, k, { klucz, rk: r }) : { brak: true };
        if (k) d.karty[klucz].zak = zakresy(d.karty[klucz]);
        if (widok === klucz) rysuj();
    }
    const zamknijAI = () => { if (location.hash) location.hash = ""; };   // panel analizy AI należy do jednej karty

    document.addEventListener("click", (e) => {
        const b = e.target.closest("button"), tr = e.target.closest("tr[data-mom]"), x = b ? b.dataset : {};
        if (tr) { zamknijAI(); otworz(tr.dataset.mom); return; }
        if (!b) return;
        if (x.szukana) { zamknijSzukanie(); zamknijAI(); otworz(x.szukana); } else if (x.lista) { rk = x.lista; rysuj(); } else if (x.zlisty) { zakresListy[rk] = x.zlisty; $("mom-ranking").innerHTML = rankingHTML(); top10(rk); } else if (x.widok != null) { zamknijAI(); widok = x.widok; rysuj(); window.scrollTo(0, 0); }
        else if (x.zamknij) { zamknijAI(); otwarte = otwarte.filter((t) => t !== x.zamknij); if (widok === x.zamknij) widok = ""; rysuj(); }
        else if (x.zakres) { zakres = x.zakres; $("mom-wykresy").outerHTML = wykresy(d.karty[widok]); }
        else if (x.otworz && widok) d.analizuj(x.otworz);
    });
    $("mom-q").addEventListener("input", podpowiedzi);
    $("mom-q").addEventListener("focus", () => { if ($("mom-q").value.trim()) podpowiedzi(); });
    $("mom-szukaj").addEventListener("submit", (e) => { e.preventDefault(); const l = podpowiedzi(); if (l.length) { zamknijSzukanie(); zamknijAI(); $("mom-q").blur(); otworz(`${l[0].r}:${l[0].t}`); } });
    document.addEventListener("click", (e) => { if (!e.target.closest("#mom-szukaj")) $("mom-pod").hidden = true; });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("mom-pod").hidden = true; });
    document.addEventListener("toggle", (e) => { if (e.target.dataset && e.target.dataset.roz) rozw[e.target.dataset.roz] = e.target.open; }, true);
    // pierwsza dziesiątka wybranego zakresu idzie do promptu AI pod rankingiem
    const top10 = (r) => { if (NL[r]) d.ustawTop(r, N.ranking(NL[r].rows, zakresListy[r]).dobre.slice(0, N.KUP).map((w) => w.t)); };
    if (/gpw/i.test(location.hash)) rk = "GPW";   // linki z karty spółki
    rysuj();
    Promise.all([root.MOM_DANE, fetch("data/na_lata.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null)]).then(([x, nl]) => {
        d = Object.assign({ karty: {} }, x); NL = Object.assign({ h: {} }, nl);
        rysuj(); top10("USA"); top10("GPW");
    });
})(window);
