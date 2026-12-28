// „Co kupić” (strona główna): lista na rok, jedna spółka na miesiąc, przegląd w maju. Reguły: lista.js, tu tylko widok i zapis.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, kwota, cena } = M, L = LISTA, KEY_PF = "fundamenta_portfel";
    const MIES = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień", "wrzesień", "październik", "listopad", "grudzień"];
    const SWIATLO = { ok: ["dobry", "Zostaje", "nowy raport roczny nadal jest dobry"], nie_dokupuj: ["uwaga", "Nie dokupuj", "raport słabszy: trzymaj, ale nie dokładaj"],
        sprawdz: ["zly", "Sprawdź, czy sprzedać", "raport wyraźnie słabszy albo nowa czerwona flaga"], czeka: ["brak", "Czekamy na raport", "nowego raportu rocznego jeszcze nie ma w danych"] };
    const KOD = { kolejna: ["dobry", "dobra cena"], drogo: ["uwaga", "za droga, poczekaj"], bez_wyceny: ["brak", "bez wyceny"], status: ["uwaga", "nie dokupuj"], weto: ["zly", "wstrzymana"], brak: ["zly", "brak danych"], stare: ["brak", "stare dane"],
        dziala: ["dobry", "na fali"], slabnie: ["uwaga", "traci siłę"], zly_raport: ["zly", "słaby raport"] };
    const dzis = () => new Date().toLocaleDateString("sv-SE");          // data lokalna RRRR-MM-DD
    const wczytaj = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
    const nazwaMies = (d) => MIES[+d.slice(5, 7) - 1], duza = (s) => s[0].toUpperCase() + s.slice(1);
    const wal = (m) => m === "GPW" ? "PLN" : "USD";
    const link = (x) => `<a href="spolka.html?t=${encodeURIComponent(x.t)}&r=${x.market.toLowerCase()}">${esc(x.n || x.t)}</a>`;
    const pill = (k, t, op) => `<span class="pill ${k}"${op ? ` title="${esc(op)}"` : ""}>${esc(t)}</span>`;

    let stan = wczytaj(L.KEY), wiersze = {}, usdpln = null, indeks = null, ukladanie = false;
    const portfel = () => wczytaj(KEY_PF) || { pozycje: [] };
    function blad(e) { $("kp-ostrz").innerHTML = e ? `<p class="blad">${esc(e.message || String(e))}</p>` : ""; if (e) $("kp-ostrz").scrollIntoView({ block: "center" }); }
    function zapisz(s, pf) {
        localStorage.setItem(L.KEY, JSON.stringify(s));
        if (pf) localStorage.setItem(KEY_PF, JSON.stringify(pf));
        stan = s;
    }
    /** Akcja użytkownika: wynik albo czytelny błąd nad kartą. */
    function akcja(f) { try { blad(null); stan = wczytaj(L.KEY); f(); render(); } catch (e) { blad(e); } }

    const promptHTML = (id, tekst) => `<div class="prompt-box"><details><summary>Pokaż prompt</summary><pre id="${id}">${esc(tekst)}</pre></details><button type="button" data-kopiuj="${id}">Kopiuj prompt</button></div>`;

    // ---------- karta główna ----------
    function wyborHTML(x) {
        const w = wal(x.market), jp = x.jp != null ? `, jakość ${Math.round(x.jp)}/100` : "";
        return `<p class="mut">${duza(nazwaMies(dzis()))}: spółka do dokupienia</p>
          <h1>${link(x)} <small class="mut">${esc(x.t)} · ${x.market}</small></h1>
          ${x.powod ? `<p>${esc(x.powod)}</p>` : ""}
          <ul class="kp-powody">
            <li>${pill("dobry", "Dobra firma")} raport roczny za okres do ${esc(x.r || "?")}${jp}</li>
            <li>${pill("dobry", "Rozsądna cena")} ${esc(x.cena.tekst)}; kurs ${cena(x.r_kurs, w)}</li>
            <li>${pill("dobry", "Masz jej najmniej")} ${x.wartosc ? `w portfelu ${kwota(x.wartosc, "PLN")}` : "nie masz jej jeszcze w portfelu"}</li>
          </ul>
          <h3>1. Zapytaj AI, czy nie stało się nic złego</h3>
          ${promptHTML("kp-p-weto", L.promptWeto(x, dzis()))}
          <textarea id="kp-weto" rows="3" placeholder="Wklej odpowiedź AI" aria-label="Odpowiedź AI o spółce"></textarea>
          <p><button type="button" data-a="weto">Sprawdź odpowiedź</button></p><div id="kp-weto-wynik" aria-live="polite"></div>
          <h3>2. Kup i zapisz</h3>
          <form id="kp-kup" class="kp-form"><label>Liczba akcji <input name="ile" type="number" min="0" step="any" required inputmode="decimal"></label>
            <label>Cena za akcję (${w === "PLN" ? "zł" : "USD"}) <input name="cena" type="number" min="0" step="any" required inputmode="decimal" value="${x.r_kurs ?? ""}"></label>
            <button class="glowny">Kupiłem</button> <button type="button" data-a="pomin">Pomijam ten miesiąc</button></form>`;
    }
    function glowna() {
        const d = dzis(), p = L.przeglad(stan, wiersze, d);
        if (p.potrzebny) return przegladHTML(p);
        const x = L.miesiac({ stan, wiersze, portfel: portfel(), usdpln, dzis: d });
        if (x.wybor) return wyborHTML(Object.assign(x.wybor, { r_kurs: x.wybor.r.cena, r: stan.kto[x.wybor.id].r }));
        if (x.powod === "lista") return `<h1>Ułóż listę spółek na rok</h1><p>AI wskaże najlepsze firmy z dobrymi raportami, a Ty wybierzesz te, które chcesz mieć. Potem co miesiąc zobaczysz tutaj jedną, którą warto dokupić.</p><p><button class="glowny" data-a="uloz">Zaczynamy</button></p>`;
        if (x.powod === "stare") return `<h1>Dane są nieaktualne</h1><p>Ostatnie dane mają ponad 30 dni albo się nie wczytały, więc nie wskazuję spółki. Odśwież stronę, a jeśli to nie pomoże, uruchom na GitHubie Actions → „Dane spółek”.</p>`;
        const nast = duza(MIES[+d.slice(5, 7) % 12]);
        if (x.powod === "zamkniety") {
            const k = x.zamkniety, s = k.id && stan.kto[k.id];
            return `<h1>Na ten miesiąc gotowe</h1><p>${k.s === "kupione" ? `Kupione: <b>${esc(s ? s.n : k.id)}</b> (${esc(k.data)}).` : "Ten miesiąc jest pominięty."} Następny zakup: <b>${nast}</b>. Do tego czasu nic nie musisz robić.</p>${k.s === "pominiety" ? '<p><button type="button" data-a="cofnij">Cofnij pominięcie</button></p>' : ""}`;
        }
        return `<h1>W tym miesiącu ETF</h1><p>Żadna spółka z Twojej listy nie nadaje się teraz do dokupienia. Powody są poniżej. Następne sprawdzenie: <b>${nast}</b>.</p><p><button type="button" data-a="pomin">Gotowe, zamknij miesiąc</button></p>`;
    }
    function przegladHTML(p) {
        const wiersz = (x) => { const [k, t, o] = SWIATLO[x.swiatlo];
            return `<tr><td class="firma c-firma"><b>${link(x)}</b><small>${esc(x.t)} · ${x.market}</small></td><td data-l="Raport">${esc(x.r || "–")} → ${esc((x.ro || {}).r || "–")}</td>
              <td data-l="Jakość: wybór → dziś">${x.jp0 != null ? `${Math.round(x.jp0)} → ${x.ro && x.ro.jp != null ? Math.round(x.ro.jp) : "–"}` : "–"}</td><td data-l="Decyzja">${pill(k, t)}<br><small class="mut">${esc(o)}</small></td></tr>`; };
        return `<h1>${p.caly ? "Przegląd roczny" : "Przyszedł spóźniony raport"}</h1><p>Porównanie nowych raportów rocznych z poprzednimi. Przy czerwonym świetle otwórz analizę AI pozycji w <a href="portfel.html">Portfelu</a>.</p>
          <div class="tabela-wrap"><table class="mob-karty tab-mala"><thead><tr><th>Spółka</th><th>Raport</th><th>Jakość: wybór → dziś</th><th>Decyzja</th></tr></thead><tbody>${p.pozycje.map(wiersz).join("")}</tbody></table></div>
          <p><button class="glowny" data-a="przeglad">Zatwierdź przegląd</button></p>`;
    }

    // ---------- układanie listy ----------
    function rynekHTML(m) {
        const rows = (wiersze[m] || {}).rows || [], ai = L.doAI(rows, m), wsz = L.filtr(rows, m), kandZap = ((stan || {}).kand || {})[m],
            kand = kandZap && L.cykl(kandZap.data) === L.cykl(dzis()) ? kandZap : null;   // propozycje z poprzedniego roku już się nie liczą
        const moje = L.aktywne(stan).filter((x) => x.market === m), wyb = new Set(moje.map((x) => x.t));
        const nazwa = (t) => { const r = rows.find((q) => q.t === t); return { t, market: m, n: r ? r.n : t }; };
        const poz = (k) => { const r = rows.find((q) => q.t === k.t), c = r && L.cena(r, m);
            return `<li><label><input type="checkbox" data-wyb="${m}:${esc(k.t)}"${wyb.has(k.t) ? " checked" : ""}> <b>${esc(nazwa(k.t).n)}</b> <small class="mut">${esc(k.t)}</small></label> ${c ? pill(c.ok ? "dobry" : "uwaga", c.ok ? "dziś w dobrej cenie" : c.kod === "drogo" ? "dziś za droga" : "bez wyceny", c.tekst) : ""}
              ${k.powod ? `<p>${esc(k.powod)}</p>` : ""}${k.ryzyko || k.branza || k.przyszlosc ? `<details class="male"><summary>Przyszłość, branża, raport, ryzyko, źródła</summary><p>${[["Przyszłość", k.przyszlosc], ["Branża", k.branza], ["Raport", k.raport], ["Ryzyko", k.ryzyko], ["Kiedy przestać dokupować", k.zlamie], ["Źródła", (k.zrodla || []).join("; ")]].filter((q) => q[1]).map((q) => `<b>${q[0]}:</b> ${esc(q[1])}`).join("<br>")}</p></details>` : ""}</li>`; };
        const spoza = moje.filter((x) => !kand || !kand.lista.some((k) => k.t === x.t)).map((x) => ({ t: x.t, powod: x.powod }));
        return `<h2>${m === "USA" ? "USA" : "GPW"} <small class="mut">wybrane: ${moje.length}</small></h2>
          <p class="mut">Dobry raport roczny ma ${wsz.length} spółek${m === "USA" && ai.length ? `. Do AI idą wszystkie warte od 10 mld USD: ${ai.length}` : ""}.</p>
          ${!ai.length ? '<p class="blad">Brak danych tego rynku.</p>' : `<h3>1. Zapytaj AI (model z dostępem do internetu)</h3>${promptHTML("kp-p-" + m, L.promptRoczny(ai, m, dzis()))}
          <textarea id="kp-odp-${m}" rows="3" placeholder="Wklej odpowiedź AI" aria-label="Odpowiedź AI, ${m}"></textarea><p><button type="button" data-kand="${m}">Pokaż kandydatów</button></p>`}
          <h3>2. Zaznacz spółki, które chcesz mieć</h3>
          ${kand || spoza.length ? `<ul class="kp-kand">${(kand ? kand.lista : []).concat(spoza).map(poz).join("")}</ul>${kand ? `<p class="mut male">Kandydaci AI z ${esc(kand.data)}.</p>` : ""}` : '<p class="mut">Tu pojawią się kandydaci AI. Możesz też wybrać sam poniżej.</p>'}
          <label>Dodaj bez AI <select data-dodaj="${m}"><option value="">wybierz spółkę…</option>${wsz.filter((r) => !wyb.has(r.t)).map((r) => `<option value="${esc(r.t)}">${esc(r.n)} (${esc(r.t)})</option>`).join("")}</select></label>`;
    }
    function ulozHTML() { return `${L.RYNKI.map(rynekHTML).join("<hr>")}<p><button class="glowny" data-a="gotowe">Gotowe, zamykam układanie</button></p>`; }

    // ---------- lista i wynik ----------
    function listaHTML() {
        const x = L.miesiac({ stan, wiersze, portfel: portfel(), usdpln, dzis: dzis() }), w = L.wynik(stan, wiersze, indeks, usdpln);
        const l = (x.wybor ? [x.wybor] : []).concat(x.reszta);
        return `<h2>Twoja lista</h2><div class="tabela-wrap"><table class="mob-karty tab-mala"><thead><tr><th>Spółka</th><th>Dziś</th><th>Dlaczego</th><th class="n">W portfelu</th></tr></thead><tbody>${l.map((s) => {
            const [k, t] = s === x.wybor ? ["neutr", "wybrana"] : KOD[s.kod];
            return `<tr><td class="firma c-firma"><b>${link(s)}</b><small>${esc(s.t)} · ${s.market}</small></td><td data-l="Dziś">${pill(k, t)}</td><td data-l="Dlaczego" class="male">${esc(s.tekst)}${s.kod === "weto" ? ` <button type="button" class="link" data-cofnij="${esc(s.id)}">cofnij</button>` : ""}</td><td class="n" data-l="W portfelu">${s.wartosc ? kwota(s.wartosc, "PLN") : "–"}</td></tr>`; }).join("")}</tbody></table></div>
          ${w ? `<div class="liczby"><div class="liczba"><small>Zakupy z listy (${w.n})</small><b class="${w.moje >= 0 ? "plus" : "minus"}">${pct(w.moje)}</b></div><div class="liczba"><small>S&amp;P 500 od tych samych dni</small><b>${pct(w.sp)}</b></div></div><p class="mut male">Bez dywidend, prowizji i zmian kursu dolara. Krótki okres niewiele mówi: porównuj po kilku latach.</p>` : ""}
          <p><button type="button" data-a="uloz">Zmień listę</button></p>`;
    }

    // ---------- część ryzykowna ----------
    /** Koszyk bez spółek z części stabilnej — ta sama lista idzie do promptu, do odczytu odpowiedzi i do wyboru. */
    function koszyk(m) { const st = new Set(L.aktywne(stan).filter((x) => x.market === m).map((x) => x.t)); return L.koszyk((wiersze[m] || {}).rows).filter((r) => !st.has(r.t)); }
    function koszykHTML(m) {
        const rows = koszyk(m), wyb = new Set(L.ryzykowne(stan).filter((x) => x.market === m).map((x) => x.t));
        const zap = ((stan || {}).kand || {})["ryzyko:" + m], kand = zap && L.dni(zap.data, dzis()) <= 30 ? zap : null;   // moda szybko mija, więc propozycje ważne 30 dni
        const lista = kand ? kand.lista.map((k) => [k, rows.find((r) => r.t === k.t)]).filter(([, r]) => r) : [];
        const opis = (k) => [["Co napędza wzrost", k.katalizator], ["Możliwy zysk", k.potencjal], ["Możliwa strata", k.strata]].filter((q) => q[1]).map((q) => `<p><b>${q[0]}:</b> ${esc(q[1])}</p>`).join("");
        const wiecej = (k) => [["Branża", k.branza], ["Ryzyko", k.ryzyko], ["Kiedy wysiąść", k.zlamie], ["Źródła", (k.zrodla || []).join("; ")]].filter((q) => q[1]).map((q) => `<b>${q[0]}:</b> ${esc(q[1])}`).join("<br>");
        return `<h3>${m}</h3>
          ${!rows.length ? '<p class="mut">Żadna spółka nie spełnia teraz warunków koszyka albo dane się nie wczytały.</p>' : `<p class="mut">W koszyku: ${rows.length}.</p>${promptHTML("kp-r-" + m, L.promptRyzyko(rows, m, dzis()))}
          <textarea id="kp-rodp-${m}" rows="3" placeholder="Wklej odpowiedź AI" aria-label="Odpowiedź AI, część ryzykowna, ${m}"></textarea><p><button type="button" data-rkand="${m}">Pokaż kandydatów</button></p>
          ${lista.length ? `<ul class="kp-kand">${lista.map(([k, r]) => `<li><label><input type="checkbox" data-ryz="${m}:${esc(k.t)}"${wyb.has(k.t) ? " checked" : ""}> <b>${esc(r.n)}</b> <small class="mut">${esc(k.t)}, ${pct(r.r6)} w 6 miesięcy</small></label>${k.powod ? `<p>${esc(k.powod)}</p>` : ""}${opis(k)}${wiecej(k) ? `<details class="male"><summary>Branża, ryzyko, kiedy wysiąść, źródła</summary><p>${wiecej(k)}</p></details>` : ""}</li>`).join("")}</ul><p class="mut male">Kandydaci AI z ${esc(kand.data)}.</p>` : ""}
          <label>Dodaj bez AI <select data-rdodaj="${m}"><option value="">wybierz spółkę…</option>${rows.filter((r) => !wyb.has(r.t)).map((r) => `<option value="${esc(r.t)}">${esc(r.n)} (${esc(r.t)}), ${pct(r.r6)}</option>`).join("")}</select></label>`}`;
    }
    function ryzykoHTML() {
        const x = L.ryzyko({ stan, wiersze, portfel: portfel(), usdpln, dzis: dzis() }), w = L.wynik(stan, wiersze, indeks, usdpln, "ryzyko"), max = L.RYZYKO.udzial;
        const rzad = (s) => { const [k, t] = KOD[s.kod], id = esc(s.id);
            return `<tr><td class="firma c-firma"><b>${link(s)}</b><small>${esc(s.t)} · ${s.market}</small></td><td data-l="Dziś">${pill(k, t)}</td><td data-l="Dlaczego" class="male">${esc(s.tekst)}${s.zlamie ? `<br><b>Kiedy wysiąść:</b> ${esc(s.zlamie)}` : ""}</td><td class="n" data-l="W portfelu">${s.wartosc ? kwota(s.wartosc, "PLN") : "–"}</td>
              <td class="kp-akcje"><details><summary>Kupiłem</summary><form class="kp-form" data-rkup="${id}"><label>Liczba akcji <input name="ile" type="number" min="0" step="any" required inputmode="decimal"></label><label>Cena za akcję (${wal(s.market) === "PLN" ? "zł" : "USD"}) <input name="cena" type="number" min="0" step="any" required inputmode="decimal" value="${s.r ? s.r.cena ?? "" : ""}"></label><button class="glowny">Zapisz zakup</button></form></details> <button type="button" class="link" data-rusun="${id}">usuń z listy</button></td></tr>`; };
        return `<h2>Część ryzykowna <small class="mut">wybrane: ${x.pozycje.length}</small></h2>
          <p>Dobre biznesy, które szybko rosną i są teraz na fali. Mogą dać największy zysk, ale też spaść o połowę. Wystarczą 1–2 spółki.</p>
          ${x.udzial > max ? `<p class="blad">Część ryzykowna to już ${Math.round(x.udzial * 100)} % akcji z Portfela. Nie dokładaj, dopóki nie spadnie poniżej ${Math.round(max * 100)} %.</p>` : x.udzial ? `<p class="mut">Udział w akcjach z Portfela: ${Math.round(x.udzial * 100)} % (rozsądna granica to ${Math.round(max * 100)} %).</p>` : ""}
          ${x.pozycje.length ? `<div class="tabela-wrap"><table class="mob-karty tab-mala"><thead><tr><th>Spółka</th><th>Dziś</th><th>Dlaczego</th><th class="n">W portfelu</th><th></th></tr></thead><tbody>${x.pozycje.map(rzad).join("")}</tbody></table></div>` : ""}
          ${w ? `<div class="liczby"><div class="liczba"><small>Zakupy ryzykowne (${w.n})</small><b class="${w.moje >= 0 ? "plus" : "minus"}">${pct(w.moje)}</b></div><div class="liczba"><small>S&amp;P 500 od tych samych dni</small><b>${pct(w.sp)}</b></div></div>` : ""}
          <details id="kp-koszyk"><summary><b>Wybierz spółki z koszyka</b></summary>${L.RYNKI.map(koszykHTML).join("<hr>")}</details>`;
    }

    function render() {
        // przebudowa widoku nie może zgubić wklejonej, a jeszcze niesprawdzonej odpowiedzi
        const teksty = [...document.querySelectorAll("main textarea")].map((t) => [t.id, t.value]);
        const jest = L.aktywne(stan).length > 0 && !ukladanie && !L.przeglad(stan, wiersze, dzis()).potrzebny;
        $("kp-glowna").innerHTML = ukladanie ? "<h1>Ułóż listę spółek na rok</h1><p>Zaznacz tyle firm, ile chcesz. Przy jednym zakupie w miesiącu łącznie około 10 w zupełności wystarczy. Zmiany zapisują się od razu.</p>" : glowna();
        $("kp-uloz").hidden = !ukladanie; $("kp-uloz").innerHTML = ukladanie ? ulozHTML() : "";
        $("kp-lista").hidden = !jest; $("kp-lista").innerHTML = jest ? listaHTML() : "";
        const otw = $("kp-koszyk") && $("kp-koszyk").open;
        $("kp-ryzyko").hidden = ukladanie; $("kp-ryzyko").innerHTML = ukladanie ? "" : ryzykoHTML();
        if (otw && $("kp-koszyk")) $("kp-koszyk").open = true;
        teksty.forEach(([id, v]) => { if (v && $(id) && id !== "kp-weto") $(id).value = v; });
    }

    document.querySelector("main").addEventListener("click", (e) => {
        const b = e.target.closest("button");
        if (!b) return;
        const d = dzis();
        if (b.dataset.kopiuj) {
            const pre = $(b.dataset.kopiuj);
            const zaznacz = () => { pre.closest("details").open = true; const r = document.createRange(); r.selectNodeContents(pre); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent = "Zaznaczono, skopiuj"; };
            (navigator.clipboard ? navigator.clipboard.writeText(pre.textContent) : Promise.reject()).then(() => { b.textContent = "Skopiowano ✓"; setTimeout(() => { b.textContent = "Kopiuj prompt"; }, 1500); }).catch(zaznacz);
        } else if (b.dataset.kand) akcja(() => {
            const m = b.dataset.kand, k = L.czytajKandydatow($("kp-odp-" + m).value, L.doAI(wiersze[m].rows, m)), s = L.pelny(stan);
            s.kand[m] = { data: d, lista: k };
            zapisz(s);
        });
        else if (b.dataset.rkand) akcja(() => {
            const m = b.dataset.rkand, k = L.czytajKandydatow($("kp-rodp-" + m).value, koszyk(m), L.KAND_RYZYKO), s = L.pelny(stan);
            s.kand["ryzyko:" + m] = { data: d, lista: k };
            zapisz(s);
        });
        else if (b.dataset.rusun) akcja(() => zapisz(L.usun(stan, b.dataset.rusun, d)));
        else if (b.dataset.cofnij) akcja(() => zapisz(L.cofnij(stan, d, b.dataset.cofnij)));
        else if (b.dataset.a === "uloz") akcja(() => { ukladanie = true; });
        else if (b.dataset.a === "gotowe") { akcja(() => { ukladanie = false; }); window.scrollTo(0, 0); }
        else if (b.dataset.a === "pomin") akcja(() => zapisz(L.pomin(stan, d)));
        else if (b.dataset.a === "cofnij") akcja(() => zapisz(L.cofnij(stan, d)));
        else if (b.dataset.a === "przeglad") akcja(() => { const caly = L.przeglad(stan, wiersze, d).caly; zapisz(L.zatwierdzPrzeglad(stan, wiersze, d)); ukladanie = caly; }), window.scrollTo(0, 0);
        else if (b.dataset.a === "weto") {
            try {
                blad(null);
                const w = L.czytajWeto($("kp-weto").value);
                $("kp-weto-wynik").innerHTML = `<p>${pill(w.wstrzymaj ? "zly" : "dobry", w.wstrzymaj ? "AI: wstrzymaj" : "AI: bez zmian")} ${esc(w.powod)}</p>${w.zrodla.length ? `<p class="mut male">Źródła: ${esc(w.zrodla.join("; "))}</p>` : ""}${w.wstrzymaj ? '<p><button type="button" data-a="wstrzymaj">Wstrzymaj w tym miesiącu i pokaż następną</button></p>' : ""}`;
            } catch (err) { blad(err); }
        } else if (b.dataset.a === "wstrzymaj") akcja(() => {
            const x = L.miesiac({ stan, wiersze, portfel: portfel(), usdpln, dzis: d }).wybor;
            zapisz(L.wstrzymaj(stan, x.id, L.czytajWeto($("kp-weto").value).powod, d));
        });
    });
    document.querySelector("main").addEventListener("change", (e) => {
        const w = e.target.dataset.wyb, m = e.target.dataset.dodaj, rz = e.target.dataset.ryz, rm = e.target.dataset.rdodaj;
        const ryzykowna = (id, k) => akcja(() => zapisz(L.zmienListe(stan, id, Object.assign({}, k, { k: "ryzyko" }), wiersze, dzis())));
        if (rz) {
            const i = rz.indexOf(":"), k = ((((stan || {}).kand || {})["ryzyko:" + rz.slice(0, i)] || {}).lista || []).find((q) => q.t === rz.slice(i + 1));
            if (e.target.checked) ryzykowna(rz, k); else akcja(() => zapisz(L.usun(stan, rz, dzis())));
        } else if (rm && e.target.value) ryzykowna(rm + ":" + e.target.value);
        if (w) {
            const k = ((((stan || {}).kand || {})[w.split(":")[0]] || {}).lista || []).find((q) => w.endsWith(":" + q.t));
            if (!e.target.checked) akcja(() => zapisz(L.usun(stan, w, dzis())));
            else { akcja(() => zapisz(L.zmienListe(stan, w, k, wiersze, dzis()))); if (!L.aktywne(stan).some((x) => x.id === w)) e.target.checked = false; }
        } else if (m && e.target.value) akcja(() => zapisz(L.zmienListe(stan, m + ":" + e.target.value, {}, wiersze, dzis())));
    });
    document.querySelector("main").addEventListener("submit", (e) => {
        const id = e.target.dataset.rkup;
        if (id) {
            e.preventDefault();
            akcja(() => { const r = L.kup(stan, portfel(), id, +e.target.elements.ile.value, +e.target.elements.cena.value, dzis()); zapisz(r.stan, r.portfel); });
            return;
        }
        if (e.target.id !== "kp-kup") return;
        e.preventDefault();
        akcja(() => {
            const x = L.miesiac({ stan, wiersze, portfel: portfel(), usdpln, dzis: dzis() }).wybor;
            const r = L.kup(stan, portfel(), x.id, +e.target.elements.ile.value, +e.target.elements.cena.value, dzis());
            zapisz(r.stan, r.portfel);
        });
        window.scrollTo(0, 0);
    });

    const pobierz = (u) => fetch(u, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null);
    Promise.all([pobierz("data/lista.json"), pobierz("data/gpw.json"), pobierz("data/indeksy.json")]).then(([u, g, ix]) => {
        wiersze = { USA: { data: u && u.generated_at, rows: (u && u.rows) || [] }, GPW: { data: g && g.generated_at, rows: (g && g.rows) || [] } };
        usdpln = u && u.usdpln; indeks = ix && ix["S&P 500"];
        render();
    });
})();
