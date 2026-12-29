// Kopia danych z przeglądarki i przenoszenie między urządzeniami (użytkownik, grudzień 2026: „jak otwieram na telefonie to nie mam tego …
// bez kluczy dla osobnych urządzeń, jakaś prosta metoda”). Jeden plik JSON: eksport → Drive / mail / Messenger → import na drugim urządzeniu.
// Import domyślnie ŁĄCZY dane (odpowiedzi AI: ten sam model — nowsza wygrywa; spółki i pozycje z obu urządzeń; przy konflikcie decyzji wygrywa plik),
// opcjonalnie zastępuje wszystko. Nic nie wychodzi poza przeglądarkę. Logika (window.KOPIA) testowana w tests/js/kopia.test.js.
"use strict";
(function (root) {
    const PREFIX = "fundamenta_";
    // ustawienia tego urządzenia — przy łączeniu zostają lokalne, przy „zastąp wszystko” przychodzą z pliku
    const USTAWIENIA = new Set(["fundamenta_motyw", "fundamenta_rynek", "fundamenta_filtr_wd", "fundamenta_filtr_wd_v2", "fundamenta_filtr_dod", "fundamenta_sort_v4", "fundamenta_progi_v4", "fundamenta_przeglad_mom_v1", "fundamenta_filtry_panel", "fundamenta_nawigacja_v1", "fundamenta_migawka_v1", "fundamenta_objasnienia"]);
    // token i ID gista do synchronizacji — tylko na tym urządzeniu, nigdy w pliku kopii ani w gist
    const KEY_GIST = "fundamenta_gist", PLIK_GIST = "fundamenta-dane.json";
    const LR = root.LISTA || (typeof require === "function" ? require("./lista.js") : null);   // reguła scalania listy rocznej
    const obiekt = (x) => x && typeof x === "object" && !Array.isArray(x);
    const czas = (e) => `${(e && e.kw) || ""}|${(e && e.data) || ""}`;   // kwartał danych, potem data odpowiedzi

    /** Zbiera wszystkie klucze aplikacji z magazynu (localStorage albo obiekt testowy z getItem / key / length). */
    function zbierz(st) {
        const klucze = {}, surowe = [];
        for (let i = 0; i < st.length; i++) {
            const k = st.key(i);
            if (!k || !k.startsWith(PREFIX) || k === KEY_GIST) continue;
            const v = st.getItem(k);
            try { klucze[k] = JSON.parse(v); } catch { klucze[k] = v; surowe.push(k); }   // np. motyw zapisany jako zwykły tekst
        }
        return { aplikacja: "fundamenta", wersja: 1, utworzono: new Date().toISOString(), klucze, surowe };
    }

    /** Lista odpowiedzi [{model, data, kw, ai}]: oba urządzenia, ten sam model → nowsza (kwartał, data). */
    function polaczOdp(a, b) {
        const m = new Map();
        (a || []).concat(b || []).forEach((e) => {
            if (!e) return;
            const k = String(e.model || "").trim() || "Model";
            if (!m.has(k) || czas(e) >= czas(m.get(k))) m.set(k, e);
        });
        return [...m.values()];
    }
    // teksty pisane ręcznie (notatki, teza): jeden zawiera drugi → dłuższy; różne → oba
    const polaczTekst = (a, b) => !a ? b : !b ? a : a === b || b.includes(a) ? b : a.includes(b) ? a : `${b}\n---\n${a}`;
    const TEKSTY = new Set(["notatki", "thesis"]);

    /** Wpis analizy miękkiej (fundamenta_analiza_v1[ID]): odpowiedzi łączone, decyzje i reszta — plik wygrywa przy konflikcie. */
    function polaczWpis(lok, imp) {
        if (!obiekt(lok)) return imp;
        if (!obiekt(imp)) return lok;
        const w = Object.assign({}, lok);
        Object.keys(imp).forEach((k) => {
            if (["ai", "ai_model", "ai_data", "ai_kw", "ai_inne", "ai_kurs", "ai_prog"].includes(k)) return;
            if (TEKSTY.has(k)) w[k] = polaczTekst(lok[k], imp[k]);
            else if (obiekt(imp[k]) && obiekt(lok[k])) w[k] = Object.assign({}, lok[k], imp[k]);
            else w[k] = imp[k];
        });
        w.ai_kurs = polaczOdp(lok.ai_kurs, imp.ai_kurs);
        w.ai_prog = polaczOdp(lok.ai_prog, imp.ai_prog);
        // główna odpowiedź: nowsza zostaje główną; starsza innego modelu z tego samego kwartału → do ai_inne
        const glowna = (x) => x.ai ? { model: String(x.ai_model || "").trim(), data: x.ai_data || "", kw: x.ai_kw || "", ai: x.ai } : null;
        const gl = glowna(lok), gi = glowna(imp);
        const [nowa, stara] = !gl ? [gi, null] : !gi ? [gl, null] : czas(gi) >= czas(gl) ? [gi, gl] : [gl, gi];
        let inne = polaczOdp(lok.ai_inne, imp.ai_inne);
        if (nowa) {
            Object.assign(w, { ai: nowa.ai, ai_model: nowa.model, ai_data: nowa.data, ai_kw: nowa.kw });
            if (stara && stara.model !== nowa.model && stara.ai !== nowa.ai) inne = polaczOdp(inne, [stara]);
            inne = inne.filter((e) => String(e.model || "").trim() !== nowa.model);
        }
        w.ai_inne = inne;
        ["ai_kurs", "ai_prog", "ai_inne"].forEach((k) => { if (!w[k].length && !(k in lok) && !(k in imp)) delete w[k]; });
        return w;
    }
    /** Obiekt {ID: {odp: [...]}} (Analiza, uzupełnienia z AI). */
    function polaczOdpowiedzi(lok, imp) {
        const w = Object.assign({}, lok);
        Object.entries(imp || {}).forEach(([id, v]) => {
            const l = w[id];
            w[id] = obiekt(l) && obiekt(v) ? Object.assign({}, l, v, { odp: polaczOdp(l.odp, v.odp) }) : v;
        });
        return w;
    }
    /** Lista obiektów z kluczem (pozycje, spółki do analizy): z obu urządzeń, ten sam klucz — plik wygrywa (teza łączona). */
    function polaczListe(lok, imp, klucz) {
        const m = new Map();
        (lok || []).forEach((x) => m.set(klucz(x), x));
        (imp || []).forEach((x) => {
            const l = m.get(klucz(x));
            m.set(klucz(x), l ? Object.assign({}, l, x, l.thesis || x.thesis ? { thesis: polaczTekst(l.thesis, x.thesis) } : {}) : x);
        });
        return [...m.values()];
    }

    /** Wynik łączenia dwóch zestawów kluczy: {klucz: wartość} do zapisania. */
    function polacz(lokalne, zPliku) {
        const out = {};
        Object.entries(zPliku || {}).forEach(([k, v]) => {
            const l = lokalne[k];
            if (!k.startsWith(PREFIX)) return;
            if (l === undefined || l === null) { out[k] = v; return; }
            if (USTAWIENIA.has(k)) return;
            if (k === "fundamenta_analiza_v1") {
                const w = Object.assign({}, l);
                Object.entries(v || {}).forEach(([id, e]) => { w[id] = polaczWpis(l[id], e); });
                out[k] = w;
            } else if (k === "fundamenta_przeglad_v1" || k === "fundamenta_uzupelnienia_v1") out[k] = polaczOdpowiedzi(l, v);
            else if (k === "fundamenta_portfel") out[k] = Object.assign({}, l, v, { pozycje: polaczListe(l.pozycje, v && v.pozycje, (p) => (p.market || "USA") + ":" + p.t) });
            else if (k === "fundamenta_lista_roczna_v1") out[k] = LR.polacz(l, v);
            else if (k === "fundamenta_przeglad_obs_v1") out[k] = polaczListe(l, v, (p) => (p.market || "USA") + ":" + p.t);
            else if (Array.isArray(l) && Array.isArray(v)) out[k] = [...new Set(l.map((x) => JSON.stringify(x)).concat(v.map((x) => JSON.stringify(x))))].map((x) => JSON.parse(x));
            else if (obiekt(l) && obiekt(v)) out[k] = Object.assign({}, l, v);
            else out[k] = v;
        });
        return out;
    }

    /** Sprawdza plik: zwraca {klucze} albo rzuca błąd z opisem po polsku. */
    function wczytaj(tekst) {
        let d;
        try { d = JSON.parse(tekst); } catch { throw new Error("To nie jest plik JSON z kopią danych."); }
        if (!d || d.aplikacja !== "fundamenta" || !obiekt(d.klucze)) throw new Error("To nie jest kopia danych tej aplikacji (brak pola „aplikacja”: „fundamenta”).");
        return d;
    }
    /** Krótki opis zawartości (do potwierdzenia przed importem). */
    function opis(klucze) {
        const n = (k) => obiekt(klucze[k]) ? Object.keys(klucze[k]).length : 0;
        const poz = (klucze.fundamenta_portfel && klucze.fundamenta_portfel.pozycje || []).length;
        return [`analiza miękka / AI: ${n("fundamenta_analiza_v1")} spółek`, `Analiza (raporty AI): ${n("fundamenta_przeglad_v1")}`, `portfel: ${poz} pozycji`,
            `obserwowane: ${(klucze.fundamenta_obserwowane_v3 || []).length}`, `spoza portfela do analizy: ${(klucze.fundamenta_przeglad_obs_v1 || []).length}`].join(" · ");
    }
    /** Zapisuje dane do magazynu: tryb "polacz" (domyślnie) albo "zastap". */
    function importuj(st, d, tryb) {
        const z = zbierz(st), lok = z.klucze, sur = new Set(z.surowe.concat(d.surowe || []));
        const zapisz = (k, v) => st.setItem(k, sur.has(k) ? String(v) : JSON.stringify(v));
        if (tryb === "zastap") {
            Object.keys(lok).forEach((k) => st.removeItem(k));
            Object.entries(d.klucze).forEach(([k, v]) => { if (k.startsWith(PREFIX)) zapisz(k, v); });
            return Object.keys(d.klucze).length;
        }
        const out = polacz(lok, d.klucze);
        Object.entries(out).forEach(([k, v]) => zapisz(k, v));
        return Object.keys(out).length;
    }

    // pola wpisu analizy miękkiej (fundamenta_analiza_v1) wypełnione przez AI
    const POLA_AI = ["ai", "ai_model", "ai_data", "ai_kw", "ai_inne", "ai_kurs", "ai_prog"];
    // klucze, które są w całości odpowiedziami AI albo ich pochodnymi (raporty Analiza, uzupełnienia danych, rekomendacja, migawka zmian)
    const KLUCZE_AI = ["fundamenta_przeglad_v1", "fundamenta_uzupelnienia_v1", "fundamenta_porownanie_v1", "fundamenta_migawka_v1"];

    /** Reset (użytkownik, grudzień 2026: „muszę mieć możliwość resetu aplikacji”). zakres "ai" = kasuje odpowiedzi AI (analiza miękka, raporty, uzupełnienia,
        rekomendacja) i decyzje przyjęte automatycznie; ZOSTAJĄ Twoje decyzje ✓ / ✕, notatki, wycena, portfel, obserwowane i ustawienia.
        zakres "wszystko" = usuwa wszystkie klucze aplikacji z magazynu (także portfel i ustawienia). Zwraca liczbę usuniętych kluczy / wyczyszczonych wpisów. */
    function zeruj(st, zakres) {
        const klucze = [];
        for (let i = 0; i < st.length; i++) { const k = st.key(i); if (k && k.startsWith(PREFIX)) klucze.push(k); }
        if (zakres === "wszystko") { klucze.forEach((k) => st.removeItem(k)); return klucze.length; }
        let n = 0;
        KLUCZE_AI.forEach((k) => { if (st.getItem(k) !== null) { st.removeItem(k); n++; } });
        const surowy = st.getItem("fundamenta_analiza_v1");
        if (surowy) {
            let a = null;
            try { a = JSON.parse(surowy); } catch { a = null; }
            if (obiekt(a)) {
                Object.values(a).forEach((w) => {
                    if (!obiekt(w)) return;
                    POLA_AI.forEach((f) => { delete w[f]; });
                    ["d", "rd"].forEach((dk) => {
                        if (!obiekt(w[dk])) return;
                        Object.keys(w[dk]).forEach((q) => {
                            if (w[dk][q] !== "auto" && w[dk][q] !== "zb") return;   // przyjęte z AI (automatycznie lub zbiorczo) znikają razem z AI
                            delete w[dk][q];
                            const tk = dk === "d" ? "t" : "r";
                            if (obiekt(w[tk])) delete w[tk][q];
                        });
                    });
                    n++;
                });
                st.setItem("fundamenta_analiza_v1", JSON.stringify(a));
            }
        }
        return n;
    }

    /** Co wysłać do gista: dane z gista połączone z tym urządzeniem — przy konflikcie wygrywa to urządzenie, nic z gista nie ginie. */
    function doWyslania(lokalne, zdalne) {
        const z = obiekt(zdalne) ? zdalne : {};
        return Object.assign({}, z, polacz(z, lokalne));
    }
    const API = { doWyslania, KEY_GIST, zeruj, zbierz, polacz, polaczWpis, polaczOdp, wczytaj, opis, importuj, USTAWIENIA };
    if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }
    root.KOPIA = API;

    // ---------- widok: przycisk ⇅ w nagłówku każdej strony i okno z eksportem / importem ----------
    const host = document.querySelector(".gora .w");
    if (!host || document.getElementById("kopia-btn")) return;
    const b = document.createElement("button");
    Object.assign(b, { id: "kopia-btn", className: "motyw", type: "button", textContent: "⇅", title: "Kopia danych i przenoszenie na inne urządzenie" });
    host.appendChild(b);
    const dlg = document.createElement("dialog");
    dlg.className = "kopia";
    const mozeUdostepnic = !!(navigator.canShare && navigator.canShare({ files: [new File(["{}"], "x.json", { type: "application/json" })] }));
    dlg.innerHTML = `<form method="dialog" class="kopia-x"><button aria-label="Zamknij">✕</button></form>
      <h2>Twoje dane na innym urządzeniu</h2>
      <p class="male">Odpowiedzi AI, Twoje decyzje, portfel i obserwowane są zapisane tylko w tej przeglądarce. Żeby mieć je na telefonie (albo na komputerze), zapisz plik tutaj i wczytaj go na drugim urządzeniu. Plik przenieś jak wolisz: Google Drive, mail do siebie, komunikator. Plik nie jest nigdzie wysyłany (chyba że użyjesz gista poniżej).</p>
      <h3>1. Na tym urządzeniu</h3>
      <p><button class="glowny" id="kopia-eksport" type="button">Zapisz plik z danymi</button>${mozeUdostepnic ? ' <button id="kopia-udostepnij" type="button">Udostępnij…</button>' : ""}</p>
      <h3>2. Na drugim urządzeniu</h3>
      <p><label class="male"><input type="radio" name="kopia-tryb" value="polacz" checked> połącz z danymi na tym urządzeniu (zalecane)</label><br>
         <label class="male"><input type="radio" name="kopia-tryb" value="zastap"> zastąp wszystko danymi z pliku</label></p>
      <p><button class="glowny" id="kopia-import" type="button">Wczytaj plik…</button><input type="file" id="kopia-plik" accept="application/json,.json" hidden></p>
      <p class="male mut">Łączenie: spółki, pozycje i odpowiedzi AI z obu urządzeń zostają; ta sama spółka i ten sam model — nowsza odpowiedź wygrywa; przy różnych decyzjach ✓ / ✕ wygrywa plik, notatki i tezy się łączą. Ustawienia (motyw, filtry, progi) zostają z tego urządzenia.</p>
      <h3>Albo przez tajny GitHub Gist</h3>
      <p class="male">Wyślij tutaj, pobierz na telefonie. Gist nie jest wyszukiwalny, ale otworzy go każdy, kto zna link. Token (uprawnienie tylko „Gists”) zostaje w tej przeglądarce, nie trafia do pliku ani gista.</p>
      <p><label class="male">Token GitHub <input id="gist-token" type="password" autocomplete="off" placeholder="github_pat_… albo ghp_…" style="width:240px"></label>
         <a class="male" href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">utwórz token</a>
         <button id="gist-link" type="button">Kopiuj link na telefon</button></p>
      <p><button class="glowny" id="gist-wyslij" type="button">Wyślij do gista</button> <button class="glowny" id="gist-pobierz" type="button">Pobierz z gista</button> <span class="male mut" id="gist-stan"></span></p>
      <h3>3. Reset</h3>
      <p class="male">Po większych zmianach w aplikacji stare odpowiedzi AI mogą nie pasować do nowych pytań. Wyczyść je i zapytaj AI od nowa.</p>
      <p><button id="kopia-reset-ai" type="button">Wyczyść odpowiedzi AI</button> <span class="male mut">zostają: Twoje decyzje ✓ / ✕, notatki, wycena, portfel, obserwowane</span></p>
      <p><button id="kopia-reset-all" type="button" class="niebezp">Zresetuj całą aplikację</button> <label class="male"><input type="checkbox" id="kopia-reset-kopia" checked> najpierw zapisz plik z kopią</label></p>
      <p class="male" id="kopia-info" role="status"></p>`;
    document.body.appendChild(dlg);
    const info = (t, blad) => { const e = dlg.querySelector("#kopia-info"); e.textContent = t; e.className = "male " + (blad ? "minus" : "plus"); };
    const plik = () => {
        const d = zbierz(localStorage), dzis = new Date().toISOString().slice(0, 10);
        return { d, nazwa: `fundamenta-dane-${dzis}.json`, tekst: JSON.stringify(d) };
    };
    b.addEventListener("click", () => { info(""); dlg.showModal(); });
    const pobierz = () => {
        const p = plik(), url = URL.createObjectURL(new Blob([p.tekst], { type: "application/json" }));
        const a = Object.assign(document.createElement("a"), { href: url, download: p.nazwa });
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
        return p;
    };
    dlg.querySelector("#kopia-eksport").addEventListener("click", () => {
        const p = pobierz();
        info(`Zapisano ${p.nazwa} (${opis(p.d.klucze)}).`);
    });
    dlg.querySelector("#kopia-reset-ai").addEventListener("click", () => {
        if (!window.confirm("Wyczyścić wszystkie odpowiedzi AI (analiza miękka, raporty Analiza, uzupełnienia danych, rekomendacje)?\n\nZostają: Twoje decyzje ✓ / ✕, notatki, wycena, portfel i obserwowane.")) return;
        zeruj(localStorage, "ai");
        info("Odpowiedzi AI wyczyszczone — odświeżam stronę…");
        setTimeout(() => location.reload(), 800);
    });
    dlg.querySelector("#kopia-reset-all").addEventListener("click", () => {
        if (!window.confirm("ZRESETOWAĆ CAŁĄ APLIKACJĘ?\n\nZniknie wszystko zapisane w tej przeglądarce: odpowiedzi AI, Twoje decyzje, notatki, portfel, obserwowane i ustawienia. Tego nie da się cofnąć (poza wczytaniem pliku z kopią).")) return;
        if (!window.confirm("Na pewno? To ostatnie potwierdzenie.")) return;
        if (dlg.querySelector("#kopia-reset-kopia").checked) pobierz();
        zeruj(localStorage, "wszystko");
        info("Aplikacja zresetowana — odświeżam stronę…");
        setTimeout(() => location.reload(), 1200);
    });
    // ---------- synchronizacja przez tajny gist (użytkownik, grudzień 2026: „wypchnąć jsona … żebym mógł pobrać te dane na telefon”) ----------
    const gistUst = () => { try { return JSON.parse(localStorage.getItem(KEY_GIST)) || {}; } catch { return {}; } };
    const gistZapisz = (u) => { try { localStorage.setItem(KEY_GIST, JSON.stringify(Object.assign(gistUst(), u))); } catch { /* tryb prywatny */ } };
    const tok = dlg.querySelector("#gist-token"), gStan = dlg.querySelector("#gist-stan");
    const pokazStan = () => { const u = gistUst(); tok.value = u.token || ""; gStan.textContent = u.wyslano ? `ostatnio: ${u.wyslano}` : ""; };
    b.addEventListener("click", pokazStan);
    tok.addEventListener("change", () => gistZapisz({ token: tok.value.trim(), id: "" }));
    // token na telefon bez przepisywania: link z tokenem po # (nie trafia na serwer); otwarcie linku zapisuje token i czyści adres
    dlg.querySelector("#gist-link").addEventListener("click", () => {
        const t = gistUst().token;
        if (!t) { info("Najpierw wpisz token.", true); return; }
        const link = location.origin + location.pathname + "#gist=" + encodeURIComponent(t);
        navigator.clipboard.writeText(link).then(() => info("Skopiowano link — wyślij go sobie i otwórz na telefonie. Link zawiera token, usuń potem wiadomość."), () => info("Nie udało się skopiować: " + link, true));
    });
    const zLinku = /^#gist=(.+)$/.exec(location.hash);
    if (zLinku) {
        gistZapisz({ token: decodeURIComponent(zLinku[1]), id: "" });
        history.replaceState(null, "", location.pathname + location.search);
        pokazStan(); info("Token zapisany na tym urządzeniu — kliknij „Pobierz z gista”."); dlg.showModal();
    }
    const gh = (sciezka, opcje = {}) => fetch("https://api.github.com" + sciezka, Object.assign({}, opcje, {
        headers: { Accept: "application/vnd.github+json", Authorization: "Bearer " + gistUst().token, "Content-Type": "application/json" } }))
        .then((r) => {
            if (r.status === 401) throw new Error("Token nieprawidłowy albo wygasł.");
            if (r.status === 403 || r.status === 404) throw new Error("Brak dostępu — token potrzebuje uprawnienia „Gists” (odczyt i zapis).");
            if (!r.ok) throw new Error("GitHub odpowiedział " + r.status + ".");
            return r.json();
        });
    // gist z naszym plikiem: zapamiętane ID albo szukanie na liście gistów użytkownika
    const znajdzGist = () => {
        const id = gistUst().id;
        if (id) return gh("/gists/" + id).catch(() => null).then((g) => g || szukaj());
        return szukaj();
    };
    const szukaj = () => gh("/gists?per_page=100").then((l) => {
        const g = (l || []).find((x) => x.files && x.files[PLIK_GIST]);
        return g ? gh("/gists/" + g.id) : null;
    });
    const trescGista = (g) => {
        const f = g && g.files && g.files[PLIK_GIST];
        if (!f) return Promise.resolve(null);
        return (f.truncated ? fetch(f.raw_url).then((r) => r.text()) : Promise.resolve(f.content)).then(wczytaj);
    };
    const zajety = (t) => { dlg.querySelectorAll("#gist-wyslij, #gist-pobierz").forEach((x) => { x.disabled = !!t; }); if (t) info(t); };
    dlg.querySelector("#gist-wyslij").addEventListener("click", () => {
        if (!gistUst().token) { info("Wpisz token GitHub.", true); return; }
        zajety("Wysyłam…");
        znajdzGist().then((g) => trescGista(g).then((zd) => {
            const d = zbierz(localStorage);
            d.klucze = doWyslania(d.klucze, zd && zd.klucze);
            const pola = { description: "Fundamenta — dane z przeglądarki", files: { [PLIK_GIST]: { content: JSON.stringify(d) } } };
            return (g ? gh("/gists/" + g.id, { method: "PATCH", body: JSON.stringify(pola) }) : gh("/gists", { method: "POST", body: JSON.stringify(Object.assign({ public: false }, pola)) }))
                .then((w) => { const kiedy = new Date().toLocaleString("pl-PL"); gistZapisz({ id: w.id, wyslano: kiedy }); info(`Wysłano (${opis(d.klucze)}).`); pokazStan(); });
        })).catch((e) => info(e.message, true)).finally(() => zajety(""));
    });
    dlg.querySelector("#gist-pobierz").addEventListener("click", () => {
        if (!gistUst().token) { info("Wpisz token GitHub.", true); return; }
        zajety("Pobieram…");
        znajdzGist().then((g) => trescGista(g).then((d) => {
            if (!d) { info("Nie znalazłem gista z danymi — najpierw wyślij je z drugiego urządzenia.", true); return; }
            gistZapisz({ id: g.id });
            const tryb = dlg.querySelector('input[name="kopia-tryb"]:checked').value;
            if (!window.confirm(`Gist z ${String(d.utworzono || "").slice(0, 16).replace("T", " ")}: ${opis(d.klucze)}.\n\n${tryb === "zastap" ? "ZASTĄPIĆ wszystkie dane na tym urządzeniu?" : "Połączyć z danymi na tym urządzeniu?"}`)) return;
            importuj(localStorage, d, tryb);
            info("Pobrano dane — odświeżam stronę…");
            setTimeout(() => location.reload(), 800);
        })).catch((e) => info(e.message, true)).finally(() => zajety(""));
    });

    const ud = dlg.querySelector("#kopia-udostepnij");
    if (ud) ud.addEventListener("click", () => {
        const p = plik();
        navigator.share({ files: [new File([p.tekst], p.nazwa, { type: "application/json" })], title: "Fundamenta — dane" })
            .then(() => info("Udostępniono plik.")).catch((e) => { if (e && e.name !== "AbortError") info("Nie udało się udostępnić: " + e.message, true); });
    });
    const wej = dlg.querySelector("#kopia-plik");
    dlg.querySelector("#kopia-import").addEventListener("click", () => wej.click());
    wej.addEventListener("change", () => {
        const f = wej.files && wej.files[0];
        if (!f) return;
        f.text().then((t) => {
            const d = wczytaj(t), tryb = dlg.querySelector('input[name="kopia-tryb"]:checked').value;
            if (!window.confirm(`Plik z ${String(d.utworzono || "").slice(0, 16).replace("T", " ")}: ${opis(d.klucze)}.\n\n${tryb === "zastap" ? "ZASTĄPIĆ wszystkie dane na tym urządzeniu?" : "Połączyć z danymi na tym urządzeniu?"}`)) return;
            importuj(localStorage, d, tryb);
            info("Wczytano dane — odświeżam stronę…");
            setTimeout(() => location.reload(), 800);
        }).catch((e) => info(e.message, true)).finally(() => { wej.value = ""; });
    });
})(typeof window !== "undefined" ? window : this);
