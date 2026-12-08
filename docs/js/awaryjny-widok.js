// Widok skanera awaryjnego (awaryjny.html): kafelki jak w skanerze, każdy z własnym promptem dla spółek, które doszły do tego etapu.
(function () {
    const $ = (id) => document.getElementById(id), esc = M.esc;
    const KLUCZ = "fundamenta_awaryjny_v1";
    const dzis = () => new Date().toISOString().slice(0, 10);
    const czytajStan = () => { try { return JSON.parse(localStorage.getItem(KLUCZ)) || {}; } catch { return {}; } };
    let wszystko = czytajStan(), rynek = new URLSearchParams(location.search).get("r") === "gpw" ? "GPW" : (localStorage.getItem("fundamenta_rynek") === "gpw" ? "GPW" : "USA");
    let wybrany = "start", indeksy = {}, lj = null, komunikat = ["", ""];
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
            $("awa-panel").innerHTML = `<h3>Etap 0: kandydaci</h3>
              <p class="mut male" style="max-width:100%">AI szuka spółek skanerem w internecie (${rynek === "GPW" ? "skład WIG20 + mWIG40 + sWIG80" : "USA, kapitalizacja ≥ 2 mld USD, przychody 5 lat ≥ ok. 7 % rocznie — celowo szersza sieć niż próg metody"}). Możesz też dopisać tickery ręcznie. Kolejne odpowiedzi tego etapu dopisują spółki, nie kasują poprzednich.</p>
              ${promptBlok(AWA.promptStart(rynek, dzis()))}
              <form id="awa-reczne" class="prz-obs-form"><label>Dopisz tickery <input id="awa-t" type="text" placeholder="np. AAPL, MSFT" style="width:220px" autocomplete="off"></label> <button type="submit">Dopisz</button></form>`;
            return;
        }
        const i = E.findIndex((e) => e.id === wybrany), e = E[i];
        const pop = i === 0 ? "kandydatów" : `spółek, które przeszły „${E[i - 1].n.replace(/^\+ /, "")}”`;
        if (!e.pola) {
            $("awa-panel").innerHTML = `<h3>${esc(e.n.replace(/^\+ /, ""))}</h3><p class="mut male" style="max-width:100%">Ten kafelek nie potrzebuje nowych danych — aplikacja liczy go z liczb zebranych na wcześniejszych etapach (${esc(e.o)}). Przeszło: <b>${lj.liczby[i]}</b> ${pop.replace("spółek, które", "z")}.</p>`;
            return;
        }
        const p = AWA.paczka(lj, i);
        $("awa-panel").innerHTML = `<h3>${esc(e.n.replace(/^\+ /, ""))}</h3>
          <p class="mut male" style="max-width:100%">Prompt dla ${pop}, które nie mają jeszcze danych tego etapu: <b>${p.czeka.length}</b> czeka${p.czeka.length > p.lista.length ? `, w tej paczce ${p.lista.length} (po wklejeniu odpowiedzi pojawi się następna)` : ""}. AI przepisuje tylko liczby ze źródłami — wzrosty, progi i statusy liczy aplikacja (${esc(e.o)}).</p>
          ${p.lista.length ? promptBlok(AWA.promptEtapu(e.id, p.lista, rynek, dzis())) : `<p class="mut">Nikt nie czeka na dane tego etapu${i > 0 && !lj.liczby[i - 1] ? " — najpierw przejdź poprzednie kafelki" : ""}. Możesz wkleić odpowiedź innego modelu albo poprawioną.</p>` + wklejBlok()}`;
    }
    const promptBlok = (tekst) => `<details class="prz-prompt" open><summary>1. Skopiuj prompt i wklej do modelu AI z dostępem do internetu</summary>
        <textarea readonly rows="8" class="awa-prompt">${esc(tekst)}</textarea>
        <p><button type="button" data-kopiuj>Kopiuj prompt</button> <span class="mut male" data-kop></span></p></details>` + wklejBlok();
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
        $("awa-rynek").value = rynek;
        lj = AWA.lejek(stan(), rynek, indeksy);
        lejki(); panel(); tabela(); odpowiedzi();
    }

    document.addEventListener("click", (ev) => {
        const k = ev.target.closest("[data-etap]");
        if (k) { wybrany = k.dataset.etap; komunikat = ["", ""]; lejki(); panel(); $("awa-panel").scrollIntoView({ behavior: "smooth", block: "nearest" }); return; }
        if (ev.target.closest("[data-kopiuj]")) {
            const t = document.querySelector(".awa-prompt");
            navigator.clipboard.writeText(t.value).then(() => { document.querySelector("[data-kop]").textContent = "Skopiowano."; }, () => { t.select(); document.querySelector("[data-kop]").textContent = "Zaznaczono — skopiuj ręcznie."; });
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
    document.addEventListener("submit", (ev) => {
        if (ev.target.id !== "awa-reczne") return;
        ev.preventDefault();
        const s = stan();
        s.reczne = [...new Set((s.reczne || []).concat($("awa-t").value.split(/[\s,;]+/).map(AWA.norm).filter(Boolean)))];
        zapisz(); rysuj();
    });
    $("awa-rynek").addEventListener("change", (ev) => { rynek = ev.target.value; wybrany = "start"; rysuj(); });
    window.addEventListener("storage", (ev) => { if (ev.key === KLUCZ) { wszystko = czytajStan(); rysuj(); } });

    rysuj();
    fetch("data/indeksy.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : {}).catch(() => ({})).then((x) => { indeksy = x || {}; rysuj(); });
})();
