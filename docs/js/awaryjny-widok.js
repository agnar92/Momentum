// Widok skanera awaryjnego (skaner, przełącznik „Awaryjny (AI)”, sekcja #awaryjny): kafelki jak w skanerze, każdy z własnym promptem dla spółek, które doszły do tego etapu.
(function () {
    const $ = (id) => document.getElementById(id), esc = M.esc;
    const KLUCZ = "fundamenta_awaryjny_v1";
    const dzis = () => new Date().toISOString().slice(0, 10);
    const czytajStan = () => { try { return JSON.parse(localStorage.getItem(KLUCZ)) || {}; } catch { return {}; } };
    if (!$("awaryjny")) return;
    let wszystko = czytajStan(), rynek = "USA", widoczny = false;
    let wybrany = "start", indeksy = {}, lj = null, komunikat = ["", ""], zakres = "krotka", sektor = "", przedzial = "";
    const stan = () => (wszystko[rynek] = wszystko[rynek] || { odp: [], reczne: [] });
    const zapisz = () => localStorage.setItem(KLUCZ, JSON.stringify(wszystko));
    const st = (l, k) => (l || []).find((c) => c.k === k) || {};

    function kafel(id, nazwa, n, czeka, max, odpadlo) {
        const proc = max ? Math.round(100 * n / max) : 0;
        return `<button type="button" class="etap${wybrany === id ? " wyb" : ""}" data-etap="${id}"><b>${n}</b><span>${esc(nazwa)}</span>${czeka ? `<span class="awa-czeka">⏳ ${czeka} czeka na dane</span>` : ""}${odpadlo ? `<span class="mut">✕ ${odpadlo} odpadło</span>` : ""}<div class="pasek"><i style="width:${proc}%"></i></div></button>`;
    }
    // dwa kafelki (użytkownik: „bez kafelków, daj po prostu metodę i krótką listę”): etapy liczą się w środku, jeden prompt na paczkę zbiera liczby całej grupy
    function lejki() {
        const n0 = lj.kandydaci.length;
        $("awa-lejek").innerHTML = kafel("start", "Kandydaci", n0, 0, n0)
            + AWA.GRUPY.map((g, j) => { const x = lj.grupy[j]; return kafel(g.id, g.n, x.przeszlo, x.czeka, n0, x.odpadlo); }).join("");
        $("awa-lejek2").innerHTML = "";
    }

    function panel() {
        if (wybrany === "start") {
            const baza = (stan().baza || []).length;
            $("awa-panel").innerHTML = `<h3>Etap 0: kandydaci</h3>
              <p class="male"><b>Sposób 1 — z ostatnich pobranych danych (bez AI).</b> Lista spółek z ostatniego tygodniowego pobrania zostaje w aplikacji, nawet gdy pobieranie przestanie działać. Zakres:
                <select id="awa-zakres">${Object.entries(AWA.ZAKRES).map(([k, [n]]) => `<option value="${k}"${k === zakres ? " selected" : ""}>${esc(n)}</option>`).join("")}</select>
                <button type="button" class="glowny" id="awa-baza">Weź spółki</button>${baza ? ` <span class="mut">teraz ${baza} ${esc(stan().bazaZ || "z danych")} · <button type="button" class="link" id="awa-baza-usun">usuń</button></span>` : ""}</p>
              <p class="mut male" style="max-width:100%">Na początek „krótka lista” albo „spełniały metodę” — mało spółek, szybko zobaczysz cały lejek. „Wszystkie” to ${rynek === "USA" ? "ok. 2000 spółek, czyli ok. 100 paczek promptów na samym etapie przychodów" : "ok. 140 spółek"}.</p>
              <p class="male" style="margin-top:16px"><b>Sposób 1b — plik CSV ze skanera (bez AI).</b> ${rynek === "USA" ? 'Otwórz <a href="https://www.nasdaq.com/market-activity/stocks/screener" target="_blank" rel="noopener">nasdaq.com/market-activity/stocks/screener</a>, kliknij „Download CSV” i wczytaj plik tutaj' : "Wczytaj CSV z dowolnego skanera z kolumną Symbol / Ticker (najlepiej też Market Cap w złotych i Sector)"}. Biorę tylko akcje zwykłe od ${rynek === "USA" ? "2 mld USD" : "300 mln zł"} kapitalizacji; potem kafelek „Spełnia metodę” daje prompty z gotowymi tickerami — AI nie musi niczego szukać, tylko podaje liczby z raportów.
                <label><input type="file" id="awa-csv" accept=".csv,text/csv,text/plain"></label></p>
              <p class="mut male" style="max-width:100%">Plik czyta tylko Twoja przeglądarka. Zastępuje listę ze sposobu 1. Pełny CSV z Nasdaq to ok. 2000 spółek od 2 mld — czyli ok. 200 paczek po 10; paczki idą od największej kapitalizacji.</p>
              <p class="male" style="margin-top:16px"><b>Sposób 2 — AI przegląda rynek kawałkami i sprawdza każdą spółkę w raportach</b> (gdy nie ma już naszych danych). Bez skanerów giełdowych: model bierze listę spółek wybranego kawałka i po kolei otwiera ich roczne wyniki. Spółki, które przechodzą, wracają z liczbami; odrzucone zapamiętuję, więc kolejny prompt ich nie powtarza${(() => { const n = AWA.sprawdzone(stan()).length; return n ? ` (już odrzucone: ${n})` : ""; })()}.
                Kawałek: <select id="awa-sektor">${AWA.SEKTORY.map(([k, n]) => `<option value="${k}"${k === sektor ? " selected" : ""}>${esc(k ? k + " — " + n : n)}</option>`).join("")}</select>
                <select id="awa-przedzial">${(AWA.PRZEDZIALY[rynek] || []).map(([k, n]) => `<option value="${k}"${k === przedzial ? " selected" : ""}>${esc(n)}</option>`).join("")}</select></p>
              <p class="mut male" style="max-width:100%">Im mniejszy kawałek (np. jeden sektor i 2–10 mld USD), tym dokładniej model go przejrzy. Prompt możesz poprawić przed skopiowaniem (✎ Edytuj prompt).</p>
              ${promptBlok(AWA.promptLista("spelnia", rynek, dzis(), lj.kandydaci.map((k) => k.t).concat(AWA.sprawdzone(stan())), { sektor, przedzial }))}
              <p class="male" style="margin-top:16px"><b>Sposób 2b — zrzuty ekranu skanera → AI przepisuje listę.</b> Skaner otwierasz sam w przeglądarce (strony blokują boty, nie ludzi): ${rynek === "GPW" ? "skaner na stockwatch.pl / biznesradar.pl albo tradingview.com/screener (giełda GPW)" : '<a href="https://stockanalysis.com/stocks/screener/" target="_blank" rel="noopener">stockanalysis.com/stocks/screener</a>'}. Ustaw filtry:</p>
              <ul class="male">${AWA.filtryZrzutu(rynek).map((f) => `<li>${esc(f)}</li>`).join("")}</ul>
              <p class="mut male" style="max-width:100%">Dodaj kolumny Market Cap i Sector, przewiń wszystkie strony wyników i zrób zrzut każdej. Wklej zrzuty do ChatGPT razem z promptem poniżej, a jego odpowiedź — w pole niżej. Filtry skanera to tylko przybliżenie (przychody ogółem, nie na akcję; bez skupu akcji) — dokładnie sprawdzą to paczki z kafelka „Spełnia metodę”.</p>
              <details class="prz-prompt"><summary>Prompt do zrzutów ekranu</summary>${promptTresc(AWA.promptZrzuty(rynek, dzis(), lj.kandydaci.map((k) => k.t)))}</details>
              <form id="awa-reczne" class="prz-obs-form" style="margin-top:16px"><label><b>Sposób 3 — dopisz tickery</b> (np. z eksportu skanera) <input id="awa-t" type="text" placeholder="np. AAPL, MSFT" style="width:260px" autocomplete="off"></label> <button type="submit">Dopisz</button></form>`;
            return;
        }
        const g = AWA.GRUPY.find((x) => x.id === wybrany), x = lj.grupy[AWA.GRUPY.indexOf(g)];
        const war = g.id === "metoda" ? "przychody i EBIT na akcję 5 lat, kapitalizacja, lata wypłat, regularny wzrost, kurs" : "przychody rok po roku, dźwignia operacyjna, wycena, brak sygnału sprzedaży";
        const p = AWA.paczka(lj, g.id);
        $("awa-panel").innerHTML = `<h3>${esc(g.n)}</h3>
          <p class="mut male" style="max-width:100%">Aplikacja sprawdza tu sama: ${war}. Jeden prompt zbiera wszystkie potrzebne liczby dla paczki spółek${g.id === "krotka" ? " spełniających metodę" : ""}: <b>${p.czeka.length}</b> czeka${p.czeka.length > p.lista.length ? `, w tej paczce ${p.lista.length} (po wklejeniu odpowiedzi pojawi się następna)` : ""}. Przeszło: <b>${x.przeszlo}</b>, odpadło: <b>${x.odpadlo}</b> (powód w tabeli niżej). AI przepisuje tylko liczby ze źródłami — wzrosty, progi i statusy liczy aplikacja.</p>
          ${p.lista.length ? promptBlok(AWA.promptEtapu(g.id, p.lista, rynek, dzis())) : `<p class="mut">Nikt nie czeka na dane${g.id === "krotka" && !lj.grupy[0].przeszlo ? " — najpierw „Spełnia metodę”" : ""}. Możesz wkleić odpowiedź innego modelu albo poprawioną.</p>` + wklejBlok()}`;
    }
    const promptTresc = (tekst) => `<textarea readonly rows="8" class="awa-prompt">${esc(tekst)}</textarea>
        <p><button type="button" data-kopiuj>Kopiuj prompt</button> <span class="mut male" data-kop></span></p>`;
    const promptBlok = (tekst) => `<details class="prz-prompt" open><summary>1. Skopiuj prompt i wklej do modelu AI z dostępem do internetu</summary>
        ${promptTresc(tekst)}</details>` + wklejBlok();
    const wklejBlok = () => `<p class="male"><b>2. Wklej odpowiedź (sam JSON)</b></p>
        <textarea id="awa-odp" rows="5" placeholder='{"model": …, "etap": …, "spolki": […]}'></textarea>
        <p><button type="button" class="glowny" id="awa-dodaj">Dodaj odpowiedź</button> <span class="male ${komunikat[1]}" id="awa-msg">${esc(komunikat[0])}</span></p>`;

    function tabela() {
        const E = AWA.ETAPY, w = lj.wyniki.slice().sort((a, b) => b.p.etap - a.p.etap || (b.mc || 0) - (a.mc || 0));
        if (!w.length) { $("awa-tabela").innerHTML = '<p class="mut">Brak kandydatów — zacznij od kafelka „Wszystkie spółki”.</p>'; return; }
        const status = (r) => r.p.s === "przeszla" ? '<span class="pill dobry">Krótka lista</span>'
            : r.p.s === "czeka" ? `<span class="pill neutr">⏳ dane: ${r.p.etap <= AWA.GRUPY[0].do ? "Spełnia metodę" : "Krótka lista"}</span>`
                : `<span class="pill zly">✕ ${esc((E[r.p.etap] || {}).n || "").replace(/^\+ /, "")}</span>`;
        const wiersz = (r) => {
            const o = r.p.k && r.p.k.metoda, sk = o ? o.skaner : [];
            const war = (k, f) => { const c = st(sk, k); return c.s && r.p.etapy.has(k) ? `<span class="awa-s-${c.s}">${f(c.v)}</span>` : "–"; };
            const wyc = o && r.p.etapy.has("wycena") && o.wycena && o.wycena.etykieta ? M.pill(M.WYCENA, o.wycena.etykieta) : "–";
            return `<tr><td class="c-firma" data-l="Spółka"><b>${esc(r.t)}</b> <span class="mut male">${esc(r.n !== r.t ? r.n : "")}</span></td>
              <td data-l="Etap">${status(r)}</td>
              <td data-l="Werdykt">${o && (r.p.s !== "czeka" || r.p.etapy.has("spelnia")) ? M.werdyktPill(o.werdykt, true) : "–"}</td>
              <td data-l="Przychody / akcję 5 l">${war("przychody", (v) => M.pct(v))}</td>
              <td data-l="EBIT / akcję 5 l">${war("ebit", (v) => M.pct(v))}</td>
              <td data-l="Kapitalizacja">${war("kapitalizacja", (v) => v ? M.num(v / 1e9, 1) + " mld" : "–")}</td>
              <td data-l="Lata wypłat">${war("wyplaty", (v) => v == null ? "–" : String(v))}</td>
              <td data-l="Wycena">${wyc}</td></tr>`;
        };
        $("awa-tabela").innerHTML = `<div class="tabela-wrap"><table class="mob-karty"><thead><tr><th>Spółka</th><th>Gdzie stoi</th><th>Werdykt*</th><th>Przychody / akcję 5 l</th><th>EBIT / akcję 5 l</th><th>Kapitalizacja</th><th>Lata wypłat</th><th>Wycena</th></tr></thead>
          <tbody>${w.map(wiersz).join("")}</tbody></table></div>`;
    }

    function odpowiedzi() {
        const l = (stan().odp || []).map((o, i) => [o, i]).reverse();
        $("awa-odpowiedzi").innerHTML = l.length ? `<ul class="male">${l.map(([o, i]) => {
            const c = AWA.czytaj(o.tekst), n = c ? c.spolki.length : 0;
            return `<li>${esc(o.data)} · <b>${esc(o.etap)}</b> · ${esc(o.model)} · ${n} spółek <button type="button" class="male" data-usun="${i}">usuń</button></li>`;
        }).join("")}</ul>` : '<p class="mut male">Jeszcze nic nie wklejono.</p>';
    }

    function rysuj() {
        if (!widoczny) return;
        lj = AWA.lejek(stan(), rynek, indeksy);
        lejki(); panel(); tabela(); odpowiedzi();
    }

    const sekcja = $("awaryjny");
    sekcja.addEventListener("change", (ev) => {
        if (ev.target.id === "awa-zakres") zakres = ev.target.value;
        if (ev.target.id === "awa-sektor" || ev.target.id === "awa-przedzial") { if (ev.target.id === "awa-sektor") sektor = ev.target.value; else przedzial = ev.target.value; panel(); }
    });
    sekcja.addEventListener("change", (ev) => {
        if (ev.target.id !== "awa-csv" || !ev.target.files || !ev.target.files[0]) return;
        const f = ev.target.files[0];
        f.text().then((t) => {
            const w = AWA.zCsv(t, rynek);
            if (w.blad) { window.alert(w.blad); return; }
            stan().baza = w.spolki; stan().bazaZ = `z pliku ${f.name}`;
            komunikat = [`Wczytano ${w.spolki.length} spółek z ${w.wszystkie} w pliku (pominięte: mniejsza kapitalizacja ${w.male}, nie akcje zwykłe ${w.nie_akcje}${w.bez_kap ? `, bez kapitalizacji ${w.bez_kap}` : ""})${w.kolumny.kapitalizacja ? "" : " — w pliku nie ma kapitalizacji, więc nie filtrowałem po niej"}.`, "awa-s-ok"];
            zapisz(); rysuj(); komunikat = ["", ""];
        }, (e) => window.alert("Nie udało się przeczytać pliku: " + e.message));
    });
    sekcja.addEventListener("click", (ev) => {
        if (ev.target.id === "awa-baza") {
            ev.target.disabled = true;
            fetch(rynek === "GPW" ? "data/gpw.json" : "data/lista.json", { cache: "no-cache" }).then((x) => { if (!x.ok) throw Error("HTTP " + x.status); return x.json(); })
                .then((d) => { stan().baza = AWA.zDanych(d.rows, zakres); delete stan().bazaZ; komunikat = [`Wzięto ${stan().baza.length} spółek z danych.`, "awa-s-ok"]; zapisz(); rysuj(); komunikat = ["", ""]; })
                .catch((e) => { ev.target.disabled = false; window.alert("Nie udało się wczytać ostatnich danych: " + e.message + ". Użyj sposobu 2 albo 3."); });
            return;
        }
        if (ev.target.id === "awa-baza-usun") { delete stan().baza; delete stan().bazaZ; zapisz(); rysuj(); return; }
        const k = ev.target.closest("[data-etap]");
        if (k) { wybrany = k.dataset.etap; komunikat = ["", ""]; lejki(); panel(); $("awa-panel").scrollIntoView({ behavior: "smooth", block: "nearest" }); return; }
        if (ev.target.closest("[data-kopiuj]")) {
            const box = ev.target.closest("p"), t = box.parentElement.querySelector(".awa-prompt"), kop = box.querySelector("[data-kop]");
            navigator.clipboard.writeText(t.value).then(() => { kop.textContent = "Skopiowano."; }, () => { t.select(); kop.textContent = "Zaznaczono — skopiuj ręcznie."; });
            return;
        }
        if (ev.target.id === "awa-dodaj") {
            const tekst = $("awa-odp").value.trim(), w = AWA.dodaj(stan(), tekst, wybrany, dzis());
            if (!w.ok) { $("awa-msg").textContent = w.blad; $("awa-msg").className = "male awa-s-nie"; return; }
            komunikat = [`Zapisano: etap „${w.etap}”, ${w.n} spółek${w.odrz ? `, odrzuconych przez AI: ${w.odrz}` : ""}.`, "awa-s-ok"];
            if (w.etap.startsWith(AWA.LISTA) || w.etap === "start") wybrany = "metoda";   // lista od AI → od razu prompt z liczbami dla pierwszej paczki
            zapisz(); rysuj(); komunikat = ["", ""];
            return;
        }
        const u = ev.target.closest("[data-usun]");
        if (u && window.confirm("Usunąć tę odpowiedź? Liczby z niej znikną z lejka.")) { stan().odp.splice(+u.dataset.usun, 1); zapisz(); rysuj(); }
        if (ev.target.id === "awa-reset" && window.confirm(`Usunąć wszystkie odpowiedzi i kandydatów skanera awaryjnego (${rynek})?`)) { wszystko[rynek] = { odp: [], reczne: [] }; zapisz(); wybrany = "start"; rysuj(); }
    });
    sekcja.addEventListener("submit", (ev) => {
        if (ev.target.id !== "awa-reczne") return;
        ev.preventDefault();
        const s = stan();
        s.reczne = [...new Set((s.reczne || []).concat($("awa-t").value.split(/[\s,;]+/).map(AWA.norm).filter(Boolean)))];
        zapisz(); rysuj();
    });
    // skaner mówi, który rynek jest wybrany i czy tryb awaryjny jest włączony
    document.addEventListener("fundamenta:skaner", (ev) => {
        const d = ev.detail || {};
        if (d.rynek && d.rynek !== rynek) { rynek = d.rynek; wybrany = "start"; przedzial = ""; }
        widoczny = !!d.ai;
        rysuj();
    });
    window.addEventListener("storage", (ev) => { if (ev.key === KLUCZ) { wszystko = czytajStan(); rysuj(); } });

    fetch("data/indeksy.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).catch(() => ({})).then((x) => { indeksy = x || {}; rysuj(); });
})();
