// „Co kupić” (strona główna): lista na rok, po jednej spółce z USA i z GPW na miesiąc, przegląd w maju. Reguły: lista.js, tu tylko widok i zapis.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc, pct, kwota } = M, L = LISTA, KEY_PF = "fundamenta_portfel";
    const MIES = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień", "wrzesień", "październik", "listopad", "grudzień"];
    const SWIATLO = { ok: ["dobry", "Zostaje", "nowy raport roczny nadal jest dobry"], nie_dokupuj: ["uwaga", "Nie dokupuj", "raport słabszy: trzymaj, ale nie dokładaj"],
        sprawdz: ["zly", "Sprawdź, czy sprzedać", "raport wyraźnie słabszy albo nowa czerwona flaga"], czeka: ["brak", "Czekamy na raport", "nowego raportu rocznego jeszcze nie ma w danych"] };
    const KOD = { drogo: ["uwaga", "poczekaj"], status: ["uwaga", "nie dokupuj"], weto: ["zly", "wstrzymana"], brak: ["zly", "brak danych"], stare: ["brak", "stare dane"], dziala: ["dobry", "dobry raport"], zly_raport: ["zly", "słaby raport"] };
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
        return `<p class="mut">${duza(nazwaMies(dzis()))}, ${x.market}: spółka do dokupienia</p>
          <h1>${link(x)} <small class="mut">${esc(x.t)} · ${x.market}</small></h1>
          ${x.powod ? `<p>${esc(x.powod)}</p>` : ""}
          <ul class="kp-powody">
            <li>${pill("dobry", "Dobra firma")} raport roczny za okres do ${esc(x.r || "?")}${jp}</li>
            ${x.ai < 999 ? `<li>${pill("dobry", "Analiza miękka")} ${x.ai}. miejsce na liście AI</li>` : ""}
            <li>${cenaHTML(x.r_wiersz)}</li>
            <li>${pill("neutr", "Twoja pozycja")} ${x.wartosc ? `w portfelu ${kwota(x.wartosc, "PLN")}` : "nie masz jej jeszcze w portfelu"}</li>
          </ul>
          <h3>1. Zapytaj AI, czy nie stało się nic złego</h3>
          ${promptHTML("kp-p-weto-" + x.market, L.promptWeto(x, dzis()))}
          <textarea id="kp-weto-${x.market}" data-id="${esc(x.id)}" rows="3" placeholder="Wklej odpowiedź AI" aria-label="Odpowiedź AI o spółce"></textarea>
          <p><button type="button" data-a="weto" data-m="${x.market}">Sprawdź odpowiedź</button></p><div id="kp-weto-wynik-${x.market}" aria-live="polite"></div>
          <h3>2. Kup i zapisz</h3>
          <form class="kp-form" data-kup="${esc(x.id)}"><label>Liczba akcji <input name="ile" type="number" min="0" step="any" required inputmode="decimal"></label>
            <label>Cena za akcję (${w === "PLN" ? "zł" : "USD"}) <input name="cena" type="number" min="0" step="any" required inputmode="decimal" value="${x.r_kurs ?? ""}"></label>
            <button class="glowny">Kupiłem</button> <button type="button" data-a="pomin" data-m="${x.market}">Pomijam ten miesiąc</button></form>`;
    }
    function glowna() {
        const d = dzis(), p = L.przeglad(stan, wiersze, d);
        if (p.potrzebny) return przegladHTML(p);
        if (!L.aktywne(stan).length) return `<h1>Ułóż listę spółek na rok</h1><p>AI wskaże najlepsze firmy z dobrymi raportami, a Ty wybierzesz te, które chcesz mieć. Potem co miesiąc zobaczysz tutaj po jednej spółce z USA i z GPW do dokupienia.</p><p><button class="glowny" data-a="uloz">Zaczynamy</button></p>`;
        return L.RYNKI.map((m) => `<div class="kp-mies" id="kp-mies-${m}">${rynekMiesiaca(m)}</div>`).join("<hr>");
    }
    const mies = (m) => L.miesiac({ stan, wiersze, portfel: portfel(), usdpln, dzis: dzis(), rynek: m });
    function rynekMiesiaca(m) {
        const x = mies(m), nast = duza(MIES[+dzis().slice(5, 7) % 12]);
        if (x.wybor) return wyborHTML(Object.assign(x.wybor, { r_kurs: x.wybor.r.cena, r_wiersz: x.wybor.r, r: stan.kto[x.wybor.id].r }));
        if (x.powod === "lista") return `<h1>${m}: brak spółek na liście</h1><p class="mut">Dodaj spółki z tego rynku przyciskiem „Zmień listę”, jeśli chcesz dostawać stąd propozycje.</p>`;
        if (x.powod === "stare") return `<h1>${m}: dane są nieaktualne</h1><p>Ostatnie dane mają ponad 30 dni albo się nie wczytały, więc nie wskazuję spółki. Odśwież stronę, a jeśli to nie pomoże, uruchom na GitHubie Actions → „Dane spółek”.</p>`;
        if (x.powod === "zamkniety") {
            const k = x.zamkniety, s = k.id && stan.kto[k.id];
            return `<h1>${m}: na ten miesiąc gotowe</h1><p>${k.s === "kupione" ? `Kupione: <b>${esc(s ? s.n : k.id)}</b> (${esc(k.data)}).` : "Ten miesiąc jest pominięty."} Następny zakup: <b>${nast}</b>.</p>${k.s === "pominiety" ? `<p><button type="button" data-a="cofnij" data-m="${m}">Cofnij pominięcie</button></p>` : ""}`;
        }
        return `<h1>${m}: w tym miesiącu ETF</h1><p>Żadna spółka z tego rynku nie nadaje się teraz do dokupienia (np. wszystkie są droższe niż zwykle). Powody są poniżej. Następne sprawdzenie: <b>${nast}</b>.</p><p><button type="button" data-a="pomin" data-m="${m}">Gotowe, zamknij miesiąc</button></p>`;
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
    const CENA = { dobry: ["dobry", "dobry moment"], drogo: ["uwaga", "drożej niż zwykle"], mieszany: ["neutr", "cena mieszana"], brak: ["brak", "ceny nie da się porównać"] };
    function cenaHTML(r) { const c = r && L.cena(r); return c ? `${pill(...CENA[c.stan])} <small class="mut">${esc(c.tekst)}</small>` : ""; }
    const OPIS = [["Przewaga", "przewaga"], ["Udział w rynku nie spada", "udzial"], ["Brak poważnego zagrożenia", "bez_zagrozenia"], ["Czyste sprawozdania", "czyste_sprawozdania"], ["Przyszłość", "przyszlosc"], ["Zarząd i raport", "zarzad"], ["Analitycy o biznesie", "analitycy"], ["Ryzyko", "ryzyko"]];
    /** Sprawdziany z raportów rocznych (progi z literatury), tylko USA. */
    const raportHTML = (r) => { const s = r && r.ro && r.ro.t ? L.sprawdziany(r) : null; return s ? pill(s.nie ? "neutr" : "dobry", `raport ${s.tak} z ${s.z}`) : ""; };
    const raportOpis = (r) => { const s = r && r.ro && r.ro.t ? L.sprawdziany(r) : null; return s ? s.lista.map((q) => `${{ t: "✓", n: "✗", b: "–" }[q.s]} ${esc(q.opis)}${q.s === "b" ? " (brak danych lub nie dotyczy)" : ""}`).join("<br>") : ""; };
    function rynekHTML(m) {
        const rows = (wiersze[m] || {}).rows || [], ai = L.doPromptu(rows, m), wsz = L.filtr(rows, m), kandZap = ((stan || {}).kand || {})[m],
            kand = kandZap && L.cykl(kandZap.data) === L.cykl(dzis()) ? kandZap.lista.filter((k) => ai.some((r) => r.t === k.t)) : [];   // tylko ten rok i spółki, które nadal idą do AI
        const post = L.postep(stan, m, ai, dzis());
        const moje = L.aktywne(stan).concat(L.ryzykowne(stan)).filter((x) => x.market === m), wyb = new Map(moje.map((x) => [x.t, x.k || ""]));
        const nazwa = (t) => (rows.find((q) => q.t === t) || { n: t }).n;
        const lista = kand.concat(moje.filter((x) => !kand.some((k) => k.t === x.t)).map((x) => ({ t: x.t, k: x.k, powod: x.powod, zlamie: x.zlamie })));
        const czesc = (k) => wyb.has(k.t) ? wyb.get(k.t) : k.k || "";                            // Twój wybór części ważniejszy niż AI
        const poz = (k) => {
            const r = rows.find((q) => q.t === k.t), akapit = ([n, q]) => `<p><b>${n}:</b> ${k.odp && q in k.odp ? `${{ tak: "tak", nie: "<b>nie</b>", brak: "brak danych" }[k.odp[q]]}${k[q] ? ". " : ""}` : ""}${esc(k[q])}</p>`;
            const op = OPIS.filter(([, q]) => k[q] || (k.odp && q in k.odp)), widac = ([, q]) => !k.odp || q === "ryzyko" || k.odp[q] === "nie";   // lista bywa długa: od razu widać tylko ryzyko i odpowiedzi „nie”
            const wiecej = op.filter((q) => !widac(q)).map(akapit).concat([["Liczby z raportów", raportOpis(r)], ["Kiedy przestać kupować", esc(k.zlamie || "")], ["Źródła", esc((k.zrodla || []).join("; "))]].filter((q) => q[1]).map(([n, h]) => `<p><b>${n}:</b> ${n === "Liczby z raportów" ? "<br>" : ""}${h}</p>`));
            return `<li><label><input type="checkbox" data-wyb="${m}:${esc(k.t)}" data-k="${czesc(k)}"${wyb.has(k.t) ? " checked" : ""}> <b>${esc(nazwa(k.t))}</b> <small class="mut">${esc(k.t)}</small></label> ${raportHTML(r)} ${cenaHTML(r)}
              ${k.powod ? `<p>${esc(k.powod)}</p>` : ""}${op.filter(widac).map(akapit).join("")}${wiecej.length ? `<details class="male"><summary>Szczegóły</summary>${wiecej.join("")}</details>` : ""}</li>`; };
        const grupa = (k, tytul) => { const l = lista.filter((x) => czesc(x) === k); return l.length ? `<h4>${tytul}</h4><ul class="kp-kand">${l.map(poz).join("")}</ul>` : ""; };
        const w = (r, i) => (r.ro.w || [])[i] == null ? "–" : pct(r.ro.w[i]);
        const rzad = (r, i) => { const id = `${m}:${esc(r.t)}`;
            return `<tr data-szukaj="${esc((r.t + " " + r.n).toLowerCase())}"><td class="firma c-firma"><b>${i + 1}. ${link({ t: r.t, n: r.n, market: m })}</b><small>${esc(r.t)}</small></td>${m === "USA" ? `<td class="n" data-l="Jakość">${Math.round(r.ro.jp)}</td>` : ""}<td class="n" data-l="Przychody">${w(r, 0)}</td><td class="n" data-l="Zysk operacyjny">${w(r, 1)}</td>
              <td class="kp-akcje">${wyb.has(r.t) ? pill("neutr", wyb.get(r.t) ? "ryzykowna" : "stabilna") : `<button type="button" class="link" data-dodaj="${id}" data-k="">+ stabilna</button> <button type="button" class="link" data-dodaj="${id}" data-k="ryzyko">+ ryzykowna</button>`}</td></tr>`; };
        return `<h2>${m} <small class="mut">wybrane: ${moje.length}</small></h2>
          <p class="mut">${m === "USA" ? `Najmocniejsze raporty roczne ma ${wsz.length} spółek (jakość co najmniej 80 na 100). Do AI idzie tylko ${ai.length} najlepszych: firmy warte od 10 mld USD, które mają wszystkie 6 sprawdzianów z literatury na „tak”. Spółkę do części ryzykownej możesz dodać z całego rankingu na dole.` : `Warunki z książki spełnia ${wsz.length} spółek. Do AI idą wszystkie.`}</p>
          ${!ai.length ? '<p class="blad">Brak danych tego rynku.</p>' : `<h3>1. Zapytaj AI (model z dostępem do internetu)</h3>
          ${post.ocenionych ? `<p>Ocenione: <b>${post.ocenionych} z ${post.zadanych}</b>. ${post.nastepne.length ? `Skopiuj prompt jeszcze raz: są w nim kolejne ${post.nastepne.length}. Odpowiedź dopisze się do poprzednich.` : "To już wszystkie. Możesz zapytać jeszcze inny model: nowa odpowiedź zastąpi poprzednią."}</p>` : post.zadanych > post.nastepne.length ? `<p class="mut">Spółki idą do AI po ${post.nastepne.length}. Po wklejeniu odpowiedzi prompt pokaże kolejne.</p>` : ""}
          ${promptHTML("kp-p-" + m, L.promptRoczny(post.nastepne.length ? post.nastepne : ai, m, dzis()))}
          <textarea id="kp-odp-${m}" rows="3" placeholder="Wklej odpowiedź AI" aria-label="Odpowiedź AI, ${m}"></textarea><p><button type="button" data-kand="${m}">${!post.ocenionych ? "Pokaż kandydatów" : post.nastepne.length ? "Dopisz odpowiedź" : "Zastąp odpowiedź"}</button></p>
          ${kand.length || post.ocenionych ? `<p class="mut">Odpowiada: <b>${esc(kandZap.model || "model nieznany")}</b>, ${esc(kandZap.data)}. <button type="button" class="link" data-kusun="${m}">usuń odpowiedzi i zacznij od nowa</button></p>` : ""}`}
          <h3>2. Zaznacz spółki, które chcesz mieć</h3>
          ${lista.length ? `${grupa("", "Część stabilna")}${grupa("ryzyko", "Część ryzykowna (1–2 spółki wystarczą)")}` : '<p class="mut">${kandZap && (kandZap.reszta || []).length ? "Żadna oceniona spółka nie spełnia zasad części stabilnej ani ryzykownej." : "Tu pojawią się kandydaci AI."} Możesz też wybrać z rankingu poniżej.</p>'}
          ${kand.length || (kandZap && L.cykl(kandZap.data) === L.cykl(dzis())) ? ((r) => r.length ? `<details class="male"><summary>Ocenione, ale poza propozycją (${r.length})</summary><p>${r.map((x) => `${esc(nazwa(x.t))} (${esc(x.t)}): ${esc(x.czemu || "")}`).join(", ")}</p></details>` : "")((kandZap.reszta || []).filter((x) => ai.some((r) => r.t === x.t))) : ""}
          <details class="kp-ranking" id="kp-rank-${m}"><summary><b>Cały ranking</b></summary>
            <input type="search" id="kp-szuk-${m}" data-szuk="${m}" placeholder="Szukaj spółki, np. ${m === "USA" ? "Nvidia" : "LPP"}" aria-label="Szukaj w rankingu, ${m}"><div class="kp-poza mut" aria-live="polite"></div>
            <div class="tabela-wrap"><table class="mob-karty tab-mala"><thead><tr><th>Spółka</th>${m === "USA" ? '<th class="n">Jakość</th>' : ""}<th class="n">Przychody, rocznie z 5 lat</th><th class="n">Zysk operacyjny, rocznie z 5 lat</th><th></th></tr></thead><tbody>${wsz.map(rzad).join("")}</tbody></table></div></details>`;
    }
    /** Szukanie w rankingu; spółka spoza rankingu dostaje jednozdaniowy powód. */
    function szukaj(m) {
        const box = $("kp-rank-" + m), q = $("kp-szuk-" + m).value.trim().toLowerCase();
        box.querySelectorAll("tr[data-szukaj]").forEach((tr) => { tr.hidden = !!q && !tr.dataset.szukaj.includes(q); });
        const w = L.filtr(wiersze[m].rows, m), poza = q.length < 2 ? [] : wiersze[m].rows.filter((r) => (r.t + " " + r.n).toLowerCase().includes(q) && !w.some((x) => x.n === r.n)).sort((a, b) => (b.t.toLowerCase() === q) - (a.t.toLowerCase() === q) || (b.mc || 0) - (a.mc || 0)).slice(0, 5);
        const czemu = (r) => !r.ro || r.ro.s === "brak" ? "za mało danych z raportów rocznych" : m === "USA" ? `jakość ${Math.floor(r.ro.jp)}/100, a do rankingu potrzeba 80` : "nie spełnia wszystkich warunków z książki";
        box.querySelector(".kp-poza").innerHTML = poza.map((r) => `<p>Poza rankingiem: ${link({ t: r.t, n: r.n, market: m })} (${esc(r.t)}): ${czemu(r)}.</p>`).join("");
    }
    function ulozHTML() { return `${L.RYNKI.map(rynekHTML).join("<hr>")}<p><button class="glowny" data-a="gotowe">Gotowe, zamykam układanie</button></p>`; }

    // ---------- lista i wynik ----------
    function listaHTML() {
        const w = L.wynik(stan, wiersze, indeks, usdpln);
        const tabela = (m) => {
            const x = mies(m), l = (x.wybor ? [x.wybor] : []).concat(x.reszta);
            return !l.length ? "" : `<h3>${m}</h3><div class="tabela-wrap"><table class="mob-karty tab-mala"><thead><tr><th>Spółka</th><th>Kolejność</th><th>Dlaczego</th><th class="n">W portfelu</th></tr></thead><tbody>${l.map((s) => {
                const [k, t] = s === x.wybor ? ["dobry", "teraz"] : s.nr ? ["neutr", `${s.nr}. w kolejce`] : KOD[s.kod];
                return `<tr><td class="firma c-firma"><b>${link(s)}</b><small>${esc(s.t)}</small></td><td data-l="Kolejność">${pill(k, t)}</td><td data-l="Dlaczego" class="male">${esc(s.tekst)}${s.kod === "weto" ? ` <button type="button" class="link" data-cofnij="${esc(s.id)}">cofnij</button>` : ""}</td><td class="n" data-l="W portfelu">${s.wartosc ? kwota(s.wartosc, "PLN") : "–"}</td></tr>`; }).join("")}</tbody></table></div>`;
        };
        return `<h2>Twoja lista</h2><p class="mut">Co miesiąc jedna spółka z USA i jedna z GPW: najpierw tańsza niż zwykle, potem ta, której masz najmniej, a przy remisie wyżej oceniona przez AI. Droższe niż zwykle czekają.</p>${L.RYNKI.map(tabela).join("")}
          ${w ? `<div class="liczby"><div class="liczba"><small>Zakupy z listy (${w.n})</small><b class="${w.moje >= 0 ? "plus" : "minus"}">${pct(w.moje)}</b></div><div class="liczba"><small>S&amp;P 500 od tych samych dni</small><b>${pct(w.sp)}</b></div></div><p class="mut male">Bez dywidend, prowizji i zmian kursu dolara. Krótki okres niewiele mówi: porównuj po kilku latach.</p>` : ""}
          <p><button type="button" data-a="uloz">Zmień listę</button></p>`;
    }

    // ---------- część ryzykowna ----------
    function ryzykoHTML() {
        const x = L.ryzyko({ stan, wiersze, portfel: portfel(), usdpln, dzis: dzis() }), w = L.wynik(stan, wiersze, indeks, usdpln, "ryzyko"), max = L.UDZIAL_RYZYKA;
        const rzad = (s) => { const [k, t] = KOD[s.kod], id = esc(s.id);
            return `<tr><td class="firma c-firma"><b>${link(s)}</b><small>${esc(s.t)} · ${s.market}</small></td><td data-l="Dziś">${pill(k, t)}</td><td data-l="Dlaczego" class="male">${esc(s.tekst)}${s.zlamie ? `<br><b>Kiedy wysiąść:</b> ${esc(s.zlamie)}` : ""}</td><td class="n" data-l="W portfelu">${s.wartosc ? kwota(s.wartosc, "PLN") : "–"}</td>
              <td class="kp-akcje"><details><summary>Kupiłem</summary><form class="kp-form" data-rkup="${id}"><label>Liczba akcji <input name="ile" type="number" min="0" step="any" required inputmode="decimal"></label><label>Cena za akcję (${wal(s.market) === "PLN" ? "zł" : "USD"}) <input name="cena" type="number" min="0" step="any" required inputmode="decimal" value="${s.r ? s.r.cena ?? "" : ""}"></label><button class="glowny">Zapisz zakup</button></form></details> <button type="button" class="link" data-rusun="${id}">usuń z listy</button></td></tr>`; };
        return `<h2>Część ryzykowna <small class="mut">wybrane: ${x.pozycje.length}</small></h2>
          <p>Dobre biznesy z silnym motorem wzrostu, ale mniej pewne: kurs może spaść nawet o połowę. Wystarczą 1–2 spółki. Kupujesz je, kiedy chcesz, poza spółką miesiąca.</p>
          ${x.udzial > max ? `<p class="blad">Część ryzykowna to już ${Math.round(x.udzial * 100)} % akcji z Portfela. Nie dokładaj, dopóki nie spadnie poniżej ${Math.round(max * 100)} %.</p>` : x.udzial ? `<p class="mut">Udział w akcjach z Portfela: ${Math.round(x.udzial * 100)} % (rozsądna granica to ${Math.round(max * 100)} %).</p>` : ""}
          ${x.pozycje.length ? `<div class="tabela-wrap"><table class="mob-karty tab-mala"><thead><tr><th>Spółka</th><th>Dziś</th><th>Dlaczego</th><th class="n">W portfelu</th><th></th></tr></thead><tbody>${x.pozycje.map(rzad).join("")}</tbody></table></div>` : ""}
          ${w ? `<div class="liczby"><div class="liczba"><small>Zakupy ryzykowne (${w.n})</small><b class="${w.moje >= 0 ? "plus" : "minus"}">${pct(w.moje)}</b></div><div class="liczba"><small>S&amp;P 500 od tych samych dni</small><b>${pct(w.sp)}</b></div></div>` : ""}
          <p><button type="button" data-a="uloz">Zmień listę</button></p>`;
    }

    function render() {
        // przebudowa widoku nie może zgubić wklejonej, a jeszcze niesprawdzonej odpowiedzi
        const otwarte = [...document.querySelectorAll(".kp-ranking[open]")].map((x) => [x.id, x.querySelector("input").value]);
        const teksty = [...document.querySelectorAll("main textarea")].map((t) => [t.id, t.value, t.dataset.id]);
        const jest = L.aktywne(stan).length > 0 && !ukladanie && !L.przeglad(stan, wiersze, dzis()).potrzebny;
        $("kp-glowna").innerHTML = ukladanie ? "<h1>Ułóż listę spółek na rok</h1><p>Ranking porównuje tylko raporty roczne. AI ocenia, które z tych firm warto mieć, a wybierasz Ty. Około 10 spółek łącznie w zupełności wystarczy. Zmiany zapisują się od razu.</p>" : glowna();
        $("kp-uloz").hidden = !ukladanie; $("kp-uloz").innerHTML = ukladanie ? ulozHTML() : "";
        $("kp-lista").hidden = !jest; $("kp-lista").innerHTML = jest ? listaHTML() : "";
        const ryz = !ukladanie && L.ryzykowne(stan).length > 0;
        $("kp-ryzyko").hidden = !ryz; $("kp-ryzyko").innerHTML = ryz ? ryzykoHTML() : "";
        teksty.forEach(([id, v, sp]) => { if (v && $(id) && $(id).dataset.id === sp) $(id).value = v; });   // odpowiedź o spółce miesiąca wraca tylko do tej samej spółki
        otwarte.forEach(([id, v]) => { if ($(id)) { $(id).open = true; const p = $(id).querySelector("input"); p.value = v; if (v) szukaj(p.dataset.szuk); } });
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
            const m = b.dataset.kand, pole = $("kp-odp-" + m);
            zapisz(L.zapiszOdpowiedz(stan, m, pole.value, L.doPromptu(wiersze[m].rows, m), d));
            pole.value = "";
        });
        else if (b.dataset.kusun) { if (window.confirm(`Usunąć wszystkie odpowiedzi AI (${b.dataset.kusun})? Wybrane spółki zostaną na liście.`)) akcja(() => zapisz(L.usunOdpowiedz(stan, b.dataset.kusun, d))); }
        else if (b.dataset.a === "weto-usun") { $("kp-weto-" + b.dataset.m).value = ""; $("kp-weto-wynik-" + b.dataset.m).innerHTML = ""; }
        else if (b.dataset.dodaj) akcja(() => zapisz(L.zmienListe(stan, b.dataset.dodaj, { k: b.dataset.k }, wiersze, d)));
        else if (b.dataset.rusun) akcja(() => zapisz(L.usun(stan, b.dataset.rusun, d)));
        else if (b.dataset.cofnij) akcja(() => zapisz(L.cofnijWeto(stan, d, b.dataset.cofnij)));
        else if (b.dataset.a === "uloz") akcja(() => { ukladanie = true; });
        else if (b.dataset.a === "gotowe") { akcja(() => { ukladanie = false; }); window.scrollTo(0, 0); }
        else if (b.dataset.a === "pomin") akcja(() => zapisz(L.pomin(stan, d, b.dataset.m)));
        else if (b.dataset.a === "cofnij") akcja(() => zapisz(L.cofnijPominiecie(stan, d, b.dataset.m)));
        else if (b.dataset.a === "przeglad") akcja(() => { const caly = L.przeglad(stan, wiersze, d).caly; zapisz(L.zatwierdzPrzeglad(stan, wiersze, d)); ukladanie = caly; }), window.scrollTo(0, 0);
        else if (b.dataset.a === "weto") {
            try {
                blad(null);
                const m = b.dataset.m, w = L.czytajWeto($("kp-weto-" + m).value);
                $("kp-weto-wynik-" + m).innerHTML = `<p>${pill(w.wstrzymaj ? "zly" : "dobry", w.wstrzymaj ? "AI: wstrzymaj" : "AI: bez zmian")} ${esc(w.powod)}</p>${w.zrodla.length ? `<p class="mut male">Źródła: ${esc(w.zrodla.join("; "))}</p>` : ""}${w.wstrzymaj ? `<p><button type="button" data-a="wstrzymaj" data-m="${m}">Wstrzymaj w tym miesiącu i pokaż następną</button></p>` : ""}<p><button type="button" class="link" data-a="weto-usun" data-m="${m}">usuń odpowiedź</button></p>`;
            } catch (err) { blad(err); }
        } else if (b.dataset.a === "wstrzymaj") akcja(() => {
            const pole = $("kp-weto-" + b.dataset.m);
            zapisz(L.wstrzymaj(stan, pole.dataset.id, L.czytajWeto(pole.value).powod, d));
        });
    });
    document.querySelector("main").addEventListener("change", (e) => {
        const w = e.target.dataset.wyb;
        if (!w) return;
        const k = ((((stan || {}).kand || {})[w.split(":")[0]] || {}).lista || []).find((q) => w.endsWith(":" + q.t));
        if (!e.target.checked) akcja(() => zapisz(L.usun(stan, w, dzis())));
        else { akcja(() => zapisz(L.zmienListe(stan, w, Object.assign({}, k, { k: e.target.dataset.k }), wiersze, dzis()))); if (e.target.isConnected) e.target.checked = false; }
    });
    document.querySelector("main").addEventListener("input", (e) => { if (e.target.dataset.szuk) szukaj(e.target.dataset.szuk); });
    document.querySelector("main").addEventListener("submit", (e) => {
        const id = e.target.dataset.rkup || e.target.dataset.kup;
        if (!id) return;
        e.preventDefault();
        akcja(() => { const r = L.kup(stan, portfel(), id, +e.target.elements.ile.value, +e.target.elements.cena.value, dzis()); zapisz(r.stan, r.portfel); });
        if (e.target.dataset.kup) $("kp-mies-" + id.split(":")[0]).scrollIntoView({ block: "start" });
    });

    const pobierz = (u) => fetch(u, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).catch(() => null);
    Promise.all([pobierz("data/lista.json"), pobierz("data/gpw.json"), pobierz("data/indeksy.json")]).then(([u, g, ix]) => {
        wiersze = { USA: { data: u && u.generated_at, rows: (u && u.rows) || [] }, GPW: { data: g && g.generated_at, rows: (g && g.rows) || [] } };
        usdpln = u && u.usdpln; indeks = ix && ix["S&P 500"];
        render();
    });
})();
