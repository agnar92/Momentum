// Widok skanera awaryjnego (skaner, przełącznik „Awaryjny (AI)”, sekcja #awaryjny): kafelki jak w skanerze, każdy z własnym promptem dla spółek, które doszły do tego etapu.
(function () {
    const $ = (id) => document.getElementById(id), esc = M.esc;
    const KLUCZ = "fundamenta_awaryjny_v1";
    const dzis = () => new Date().toISOString().slice(0, 10);
    const czytajStan = () => { try { return JSON.parse(localStorage.getItem(KLUCZ)) || {}; } catch { return {}; } };
    if (!$("awaryjny")) return;
    let wszystko = czytajStan(), rynek = "USA", widoczny = false;
    let wybrany = "start", indeksy = {}, lj = null, komunikat = ["", ""], zakres = "krotka";
    const stan = () => (wszystko[rynek] = wszystko[rynek] || { odp: [], reczne: [] });
    const zapisz = () => localStorage.setItem(KLUCZ, JSON.stringify(wszystko));
    const st = (l, k) => (l || []).find((c) => c.k === k) || {};

    function kafel(id, nazwa, n, czeka, max) {
        const proc = max ? Math.round(100 * n / max) : 0;
        return `<button type="button" class="etap${wybrany === id ? " wyb" : ""}" data-etap="${id}"><b>${n}</b><span>${esc(nazwa)}</span>${czeka ? `<span class="awa-czeka">⏳ ${czeka} czeka na dane</span>` : ""}<div class="pasek"><i style="width:${proc}%"></i></div></button>`;
    }
    function lejki() {
        const E = AWA.ETAPY, n0 = lj.kandydaci.length;
        const i1 = E.findIndex((e) => e.id === "spelnia");
        $("awa-lejek").innerHTML = kafel("start", "Wszystkie spółki (kandydaci)", n0, 0, n0) + E.slice(0, i1 + 1).map((e, i) => kafel(e.id, e.n, lj.liczby[i], lj.czeka[i], n0)).join("");
        $("awa-lejek2").innerHTML = E.slice(i1 + 1).map((e, j) => { const i = i1 + 1 + j; return kafel(e.id, i === E.length - 1 ? "Krótka lista (" + e.n.replace(/^\+ /, "") + ")" : e.n, lj.liczby[i], lj.czeka[i], lj.liczby[i1] || n0); }).join("");
    }

    function panel() {
        const E = AWA.ETAPY;
        if (wybrany === "start") {
            const baza = (stan().baza || []).length;
            $("awa-panel").innerHTML = `<h3>Etap 0: kandydaci</h3>
              <p class="male"><b>Sposób 1 — z ostatnich pobranych danych (bez AI).</b> Lista spółek z ostatniego tygodniowego pobrania zostaje w aplikacji, nawet gdy pobieranie przestanie działać. Zakres:
                <select id="awa-zakres">${Object.entries(AWA.ZAKRES).map(([k, [n]]) => `<option value="${k}"${k === zakres ? " selected" : ""}>${esc(n)}</option>`).join("")}</select>
                <button type="button" class="glowny" id="awa-baza">Weź spółki</button>${baza ? ` <span class="mut">teraz ${baza} z danych · <button type="button" class="link" id="awa-baza-usun">usuń</button></span>` : ""}</p>
              <p class="mut male" style="max-width:100%">Na początek „krótka lista” albo „spełniały metodę” — mało spółek, szybko zobaczysz cały lejek. „Wszystkie” to ${rynek === "USA" ? "ok. 2000 spółek, czyli ok. 100 paczek promptów na samym etapie przychodów" : "ok. 140 spółek"}.</p>
              <p class="male" style="margin-top:16px"><b>Sposób 2 — AI szuka spółek spełniających metodę</b> (gdy nie ma już naszych danych). Model (np. ChatGPT z wyszukiwaniem) zwraca listę spółek z liczbami z raportów, a aplikacja sama sprawdza każdy warunek — spółka, która go nie spełnia, odpadnie w lejku. Kolejne odpowiedzi dopisują spółki (prompt prosi, żeby nie powtarzać tych, które już masz).</p>
              ${promptBlok(AWA.promptLista("spelnia", rynek, dzis(), lj.kandydaci.map((k) => k.t)))}
              <form id="awa-reczne" class="prz-obs-form" style="margin-top:16px"><label><b>Sposób 3 — dopisz tickery</b> (np. z eksportu skanera) <input id="awa-t" type="text" placeholder="np. AAPL, MSFT" style="width:260px" autocomplete="off"></label> <button type="submit">Dopisz</button></form>`;
            return;
        }
        const i = E.findIndex((e) => e.id === wybrany), e = E[i];
        const pop = i === 0 ? "kandydatów" : `spółek, które przeszły „${E[i - 1].n.replace(/^\+ /, "")}”`;
        if (!e.pola) {
            $("awa-panel").innerHTML = `<h3>${esc(e.n.replace(/^\+ /, ""))}</h3><p class="mut male" style="max-width:100%">Ten kafelek nie potrzebuje nowych danych — aplikacja liczy go z liczb zebranych na wcześniejszych etapach (${esc(e.o)}). Przeszło: <b>${lj.liczby[i]}</b> ${pop.replace("spółek, które", "z")}.</p>${listaBlok(e)}${wklejBlok()}`;
            return;
        }
        const p = AWA.paczka(lj, i);
        $("awa-panel").innerHTML = `<h3>${esc(e.n.replace(/^\+ /, ""))}</h3>
          <p class="mut male" style="max-width:100%">Prompt dla ${pop}, które nie mają jeszcze danych tego etapu: <b>${p.czeka.length}</b> czeka${p.czeka.length > p.lista.length ? `, w tej paczce ${p.lista.length} (po wklejeniu odpowiedzi pojawi się następna)` : ""}. AI przepisuje tylko liczby ze źródłami — wzrosty, progi i statusy liczy aplikacja (${esc(e.o)}).</p>
          ${p.lista.length ? promptBlok(AWA.promptEtapu(e.id, p.lista, rynek, dzis())) : `<p class="mut">Nikt nie czeka na dane tego etapu${i > 0 && !lj.liczby[i - 1] ? " — najpierw przejdź poprzednie kafelki" : ""}. Możesz wkleić odpowiedź innego modelu albo poprawioną.</p>` + wklejBlok()}
          ${listaBlok(e)}`;
    }
    const promptTresc = (tekst) => `<textarea readonly rows="8" class="awa-prompt">${esc(tekst)}</textarea>
        <p><button type="button" data-kopiuj>Kopiuj prompt</button> <span class="mut male" data-kop></span></p>`;
    const promptBlok = (tekst) => `<details class="prz-prompt" open><summary>1. Skopiuj prompt i wklej do modelu AI z dostępem do internetu</summary>
        ${promptTresc(tekst)}</details>` + wklejBlok();
    // Lista od AI: spółki spełniające wszystkie warunki do tego kafelka (odpowiedź wklejasz w to samo pole — etap jest w JSON-ie).
    const listaBlok = (e) => `<details class="prz-prompt" style="margin-top:12px"><summary>Albo: niech AI samo znajdzie spółki spełniające warunki do „${esc(e.n.replace(/^\+ /, ""))}” (lista z liczbami)</summary>
        <p class="mut male" style="max-width:100%">Dla nowych spółek spoza kandydatów. AI zwraca listę z surowymi liczbami wszystkich etapów do tego kafelka; aplikacja sama sprawdza warunki. Odpowiedź wklej w pole poniżej.</p>
        ${promptTresc(AWA.promptLista(e.id, rynek, dzis(), lj.kandydaci.map((k) => k.t)))}</details>`;
    const wklejBlok = () => `<p class="male"><b>2. Wklej odpowiedź (sam JSON)</b></p>
        <textarea id="awa-odp" rows="5" placeholder='{"model": …, "etap": …, "spolki": […]}'></textarea>
        <p><button type="button" class="glowny" id="awa-dodaj">Dodaj odpowiedź</button> <span class="male ${komunikat[1]}" id="awa-msg">${esc(komunikat[0])}</span></p>`;

    function tabela() {
        const E = AWA.ETAPY, w = lj.wyniki.slice().sort((a, b) => b.p.etap - a.p.etap || (b.mc || 0) - (a.mc || 0));
        if (!w.length) { $("awa-tabela").innerHTML = '<p class="mut">Brak kandydatów — zacznij od kafelka „Wszystkie spółki”.</p>'; return; }
        const status = (r) => r.p.s === "przeszla" ? '<span class="pill dobry">Krótka lista</span>'
            : r.p.s === "czeka" ? `<span class="pill neutr">⏳ ${esc((E[r.p.etap] || {}).n || "").replace(/^\+ /, "")}</span>`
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
    });
    sekcja.addEventListener("click", (ev) => {
        if (ev.target.id === "awa-baza") {
            ev.target.disabled = true;
            fetch(rynek === "GPW" ? "data/gpw.json" : "data/lista.json", { cache: "no-cache" }).then((x) => { if (!x.ok) throw Error("HTTP " + x.status); return x.json(); })
                .then((d) => { stan().baza = AWA.zDanych(d.rows, zakres); komunikat = [`Wzięto ${stan().baza.length} spółek z danych.`, "awa-s-ok"]; zapisz(); rysuj(); komunikat = ["", ""]; })
                .catch((e) => { ev.target.disabled = false; window.alert("Nie udało się wczytać ostatnich danych: " + e.message + ". Użyj sposobu 2 albo 3."); });
            return;
        }
        if (ev.target.id === "awa-baza-usun") { delete stan().baza; zapisz(); rysuj(); return; }
        const k = ev.target.closest("[data-etap]");
        if (k) { wybrany = k.dataset.etap; komunikat = ["", ""]; lejki(); panel(); $("awa-panel").scrollIntoView({ behavior: "smooth", block: "nearest" }); return; }
        if (ev.target.closest("[data-kopiuj]")) {
            const box = ev.target.closest("p"), t = box.previousElementSibling, kop = box.querySelector("[data-kop]");
            navigator.clipboard.writeText(t.value).then(() => { kop.textContent = "Skopiowano."; }, () => { t.select(); kop.textContent = "Zaznaczono — skopiuj ręcznie."; });
            return;
        }
        if (ev.target.id === "awa-dodaj") {
            const tekst = $("awa-odp").value.trim(), w = AWA.dodaj(stan(), tekst, wybrany, dzis());
            if (!w.ok) { $("awa-msg").textContent = w.blad; $("awa-msg").className = "male awa-s-nie"; return; }
            komunikat = [`Zapisano: etap „${w.etap}”, ${w.n} spółek.`, "awa-s-ok"];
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
        if (d.rynek && d.rynek !== rynek) { rynek = d.rynek; wybrany = "start"; }
        widoczny = !!d.ai;
        rysuj();
    });
    window.addEventListener("storage", (ev) => { if (ev.key === KLUCZ) { wszystko = czytajStan(); rysuj(); } });

    fetch("data/indeksy.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).catch(() => ({})).then((x) => { indeksy = x || {}; rysuj(); });
})();
