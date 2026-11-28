// Karta spółki: jeden werdykt „warta zakupu / obserwuj / pomiń” z metod Warrena Buffetta i Petera Lyncha + wycena PEG i DCF (edytowalna).
"use strict";
(function () {
    const $ = (id) => document.getElementById(id);
    const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const slug = (s) => (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l").replace(/\s+/g, "-");
    const t = (new URLSearchParams(location.search).get("t") || "NVDA").toUpperCase();
    // karta spółki GPW (?r=gpw): dane z data/gpw/spolki/, kwoty w zł (bez reguł Buffetta — brak danych)
    const GPW = new URLSearchParams(location.search).get("r") === "gpw";
    if (GPW) W.WALUTA = "zł";
    const WAL = GPW ? "zł" : "USD";
    let K = null, M = null;
    const usdOs = (v) => W.fmtUsd(v, 0);
    const duz6 = () => { const s = K.strategie && K.strategie[W.DUZY]; return !!(s && s.length && s.every((x) => x[2])); };

    // --- nagłówek karty -------------------------------------------------------------------------------------------------
    function top() {
        const m = M, fakty = [];
        if (W.ok(m.rev_1y)) fakty.push(`przychody ${W.fmtPct(m.rev_1y, 0, true)} r/r`);
        if (W.ok(m.nm)) fakty.push(`marża netto ${W.fmtPct(m.nm, 0)}`);
        if (W.ok(m.fcf_margin)) fakty.push(`wolna gotówka ${W.fmtPct(m.fcf_margin, 0)} przychodów`);
        if (W.ok(m.net_cash) && K.sector !== "Financial") fakty.push(m.net_cash >= 0 ? `więcej gotówki niż długu (${W.fmtUsd(m.net_cash)} ${WAL})` : `dług netto ${W.fmtUsd(-m.net_cash)} ${WAL}`);
        $("top").innerHTML = `
          <div class="naglowek"><h1>${esc(K.n)} <span class="tick">${esc(K.t)}</span></h1>
            <div class="mut">${esc(K.sector || "")} · ${esc(K.industry || "")} · ${esc(K.country || "")}${K.www ? ` · <a href="${esc(K.www)}" target="_blank" rel="noopener">strona firmy</a>` : ""}${K.cik ? ` · <a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(K.cik)}&type=10-K" target="_blank" rel="noopener">raporty w SEC</a>` : ""}</div>
            <p style="font-size:15px;margin:8px 0 0">${esc(fakty.join(", ") || "Brak danych z raportów.")}.</p>
            <div class="mut male">Miejsce #${K.rank} wg kapitalizacji · dane z ${esc(K.generated_at)}</div>
            <div id="do-portfela" style="margin-top:10px"></div></div>`;
        przyciskPortfela();
    }
    // --- portfel (localStorage `fundamenta_portfel`, strona portfel.html): spółkę do portfela dodaje użytkownik ---
    const PF_KLUCZ = "fundamenta_portfel";
    const czytajPf = () => { try { return JSON.parse(localStorage.getItem(PF_KLUCZ)) || {}; } catch (e) { return {}; } };
    function przyciskPortfela() {
        const el = $("do-portfela"); if (!el) return;
        if (GPW) { el.innerHTML = '<span class="mut male">Portfel obejmuje na razie spółki z USA.</span>'; return; }
        const pf = czytajPf(), jest = (pf.pozycje || []).some((p) => p.t === K.t);
        el.innerHTML = jest ? `<span class="pill p-niedowartosciowana">✓ W portfelu</span> <a href="portfel.html" style="color:inherit">przejdź do portfela →</a> <button id="pf-usun" class="male" style="margin-left:6px">Usuń z portfela</button>`
            : '<button id="pf-dodaj" class="akt">＋ Dodaj do portfela</button>';
        const zapisz = (v) => { try { localStorage.setItem(PF_KLUCZ, JSON.stringify(v)); } catch (e) { /* tryb prywatny */ } przyciskPortfela(); };
        if (jest) $("pf-usun").addEventListener("click", () => { if (window.confirm(`Usunąć ${K.t} z portfela (razem z liczbą akcji i średnim kosztem)?`)) zapisz({ ...pf, pozycje: pf.pozycje.filter((p) => p.t !== K.t) }); });
        else $("pf-dodaj").addEventListener("click", () => zapisz({ ...pf, pozycje: (pf.pozycje || []).concat([{ t: K.t, akcje: 0, koszt: null,
            typ0: (K.typy && K.typy[0] && K.typy[0][0]) || null, dod: new Date().toISOString().slice(0, 10) }]) }));
    }


    // --- jeden wspólny wiersz dla werdyktu (te same reguły co na liście: W.werdykt) -----------------------------------------
    const bfLista = () => (K.strategie && K.strategie["Buffett (8 reguł)"]) || [];
    const KLUCZ_RE = [/^Marża netto/, /^Dług długoterminowy/, /^SG&A/];
    function wiersz() {
        const bf = bfLista(), zal = bf.filter((x) => x[2] === true).length;
        const bf3 = bf.length > 0 && KLUCZ_RE.every((re) => { const x = bf.find((y) => re.test(y[0])); return !!x && x[2] === true; });
        return { bf: bf3 ? 1 : 0, st: bf.length ? { "Buffett (8 reguł)": [zal, bf.length] } : {}, typ: K.typy && K.typy[0] ? K.typy[0][0] : null,
            peg: W.ok(M.peg) && M.peg > 0 ? M.peg : null, dcf_pot: W.ok(M.dcf_pot) ? M.dcf_pot : null };
    }
    const ikona3 = (s) => (s === true ? '<b class="kr-tak">✓</b>' : s === false ? '<b class="kr-nie">✗</b>' : '<span class="mut">–</span>');
    const pytania = (l) => `<div class="kr-pytania">${l.filter(Boolean).map(([q, st, odp]) => `<div class="kr-p"><span class="kr-p-i">${ikona3(st)}</span>
        <span class="kr-p-q">${esc(q)}</span><span class="kr-p-a">${odp}</span></div>`).join("")}</div>`;
    const ppct = (x, z = 0) => (W.ok(x) ? W.fmtPct(x, z, true) : "–");
    const bfPyt = (q, re, fmt) => { const x = bfLista().find(([co]) => re.test(co)); return x ? [q, x[2], fmt(x[1])] : null; };
    const REGULY_KLUCZ = () => [
        bfPyt("Marża netto > 20 % (2 lata)", /^Marża netto/, (v) => ppct(v, 0)),
        bfPyt("Dług długoterminowy ≤ 4 × zysk netto", /^Dług długoterminowy/, (v) => (v === 0 ? "brak długu" : W.ok(v) && v < 99 ? W.fmtNum(v, 1) + " × zysk" : "strata")),
        bfPyt("Koszty SG&A < 30 % zysku brutto", /^SG&A/, (v) => (W.ok(v) && v < 99 ? W.fmtPct(v, 0) : "–"))];
    const REGULY_RESZTA = () => [
        bfPyt("Marża brutto > 40 % (2 lata)", /^Marża brutto/, (v) => ppct(v, 0)),
        bfPyt("EPS rośnie w 9 z 10 lat", /^EPS rósł/, (v) => (W.ok(v) ? `${v} z ${M.bf_eps_n || 10}${M.bf_eps_zysk === false ? ", była strata" : ""}` : "–")),
        bfPyt("Zobowiązania ÷ kapitał < 0,8", /^Zobowiązania/, (v) => (W.ok(v) && v < 99 ? W.fmtNum(v, 2) : v >= 99 ? "ujemny kapitał" : "–")),
        bfPyt("Odsetki < 15 % zysku operacyjnego", /^Odsetki/, (v) => (W.ok(v) && v < 99 ? W.fmtPct(v, 0) : v >= 99 ? "strata" : "–")),
        bfPyt("Capex < 25 % zysku netto (3 lata)", /^Capex/, (v) => (W.ok(v) && v < 99 ? W.fmtPct(v, 0) : v >= 99 ? "strata" : "–"))];
    const ile = (l) => l.filter((x) => x && x[1] === true).length;

    // --- 1. werdykt -----------------------------------------------------------------------------------------------------
    function werdykt() {
        const w = W.werdykt(wiersz()), wd = W.WERDYKT[w.poziom], typ = w.typ;
        const maBf = bfLista().length > 0;
        const wyc = M.peg && W.ok(M.peg) && M.peg > 0 ? `PEG ${W.fmtNum(M.peg)} (${w.wycena || "–"})` : "PEG brak";
        const dcf = W.ok(M.dcf_pot) ? `DCF ${W.fmtPct(M.dcf_pot, 0, true)}` : "DCF brak";
        $("werdykt").innerHTML = `<div class="wd wd-${w.poziom}"><div class="wd-glowny">${wd[0]}</div><div class="wd-opis">${esc(wd[1])}</div></div>
          ${maBf ? "" : '<p class="mut male">Dla tej spółki brak danych do reguł Buffetta (np. spółka z GPW) — werdykt jest niepełny.</p>'}
          <ul class="wd-powody">${w.powody.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>
          <div class="wd-pasek">
            <div><span class="mut male">Buffett</span><b>${maBf ? `${ile(REGULY_KLUCZ())}/3 kluczowe · ${ile(REGULY_RESZTA())}/5 pozostałe` : "–"}</b></div>
            <div><span class="mut male">Lynch</span><b>${esc(typ || "–")}</b></div>
            <div><span class="mut male">Wycena</span><b>${esc(wyc)} · ${esc(dcf)}</b></div></div>`;
    }

    // --- 2. cena z 5 lat i średnia SMA 40 tygodni (≈ SMA 200 dni) -------------------------------------------------------
    function cena() {
        $("cena").innerHTML = `<div class="bl-cena-gl"><b>Cena akcji — 5 lat</b><span class="mut male">${W.ok(K.zw && K.zw["5l"]) ? `5 lat ${W.fmtPct(K.zw["5l"], 0, true)}` : ""}${W.ok(K.zw && K.zw["1r"]) ? ` · rok ${W.fmtPct(K.zw["1r"], 0, true)}` : ""}</span></div>
          <div id="cena-sma" class="mut male"></div><div id="cena-svg"></div>`;
        if (K.ceny && K.ceny.c && K.ceny.c.length) {
            const s40 = W.sma(K.ceny.c, 40), os = s40[s40.length - 1], cn = K.ceny.c[K.ceny.c.length - 1];
            WY.linia($("cena-svg"), K.ceny.d, K.ceny.c, (v) => (GPW ? W.fmtNum(v, 0) + " zł" : "$" + W.fmtNum(v, 0)), 220, [{ nazwa: "SMA 40 tyg.", kolor: "#f59e0b", w: s40 }]);
            $("cena-sma").innerHTML = W.ok(os) ? `<span class="bl-leg"><i style="background:#f59e0b"></i>SMA 40 tygodni (≈ SMA 200 dni) · cena ${cn >= os ? "powyżej" : "poniżej"} średniej o <b>${W.fmtPct(Math.abs(cn / os - 1), 0)}</b></span>` : "";
        } else $("cena-svg").innerHTML = '<p class="mut">Brak notowań.</p>';
    }

    // --- 3. Warren Buffett: 8 reguł ---------------------------------------------------------------------------------------
    function buffett() {
        const kl = REGULY_KLUCZ(), rs = REGULY_RESZTA(), el = $("buffett");
        if (!bfLista().length) { el.innerHTML = '<h2>Warren Buffett</h2><p class="mut">Brak danych do reguł Buffetta dla tej spółki.</p>'; return; }
        el.innerHTML = `<h2>Warren Buffett: 8 reguł z książki „Interpretacja sprawozdań finansowych”</h2>
          <div class="pod">Trzy kluczowe reguły to filtr: spółka, która ich nie spełnia, odpada. Pozostałe pięć to punktacja jakości (im więcej, tym lepiej).</div>
          <h3 style="margin:10px 0 2px">Filtr: kluczowe reguły <span class="mut male">${ile(kl)} z 3</span></h3>${pytania(kl)}
          <h3 style="margin:14px 0 2px">Punktacja: pozostałe reguły <span class="mut male">${ile(rs)} z 5</span></h3>${pytania(rs)}`;
    }

    // --- 4. Peter Lynch: typ, kiedy sprzedać, lista kontrolna ------------------------------------------------------------
    const LYNCH = {
        "Szybko rosnąca": ["Małe lub średnie, agresywne firmy rosnące 20–25 % rocznie. Na nich da się najwięcej zarobić — i stracić. Przechodzą fazy: start (ryzykowny), szybka ekspansja (najbezpieczniej i najwięcej zysku), dojrzewanie (rynek się nasyca, wzrost hamuje).",
            "Trzymaj, dopóki firma rośnie i ma gdzie się rozwijać (nowe rynki, produkty). Sprzedaj, gdy kończy się szybka ekspansja: sprzedaż hamuje kolejne kwartały, P/E jest absurdalnie wysokie względem wzrostu, odchodzą kluczowi ludzie, a spółkę polecają już wszyscy."],
        "Stabilnie rosnąca": ["Duże, znane firmy rosnące ok. 10–12 % rocznie. Nie dadzą dziesięciokrotności, ale chronią w recesji.",
            "Kupuj przy rozsądnym P/E, licz na 30–50 % zysku, potem sprzedaj i zamień na inną stabilną spółkę, która jeszcze nie wzrosła. Sprzedaj wcześniej, gdy P/E odbiega wysoko od jej normalnego poziomu albo wzrost wyraźnie zwalnia."],
        "Wolno rosnąca": ["Duże, stare firmy rosnące 2–4 % rocznie, w tempie gospodarki; kupuje się je głównie dla dywidendy.",
            "Sprzedaj po 30–50 % zysku albo gdy fundamenty się psują: firma traci rynek 2 lata z rzędu, nie ma nowych produktów, przepłaca za przejęcia („diworsyfikacja”), dywidenda przestaje być pokryta zyskiem lub zostaje obcięta."],
        "Cykliczna": ["Zyski rosną i spadają razem z gospodarką (auta, linie lotnicze, stal, chemia, budownictwo). Najważniejsze jest rozpoznanie, w którym miejscu cyklu jest firma.",
            "Kupuj pod koniec recesji, gdy zyski są niskie. Sprzedaj pod koniec cyklu: zapasy rosną, ceny spadają, firma buduje nowe moce, popyt słabnie. Niskie P/E przy rekordowych zyskach to pułapka, nie okazja."],
        "Wychodząca z kłopotów": ["Firmy pobite i w kłopotach, czasem na granicy upadłości. Odbicie bywa szybkie i duże, a nie zależy od rynku.",
            "Najważniejsze: czy firma przetrwa (gotówka, dług) i czy plan naprawy działa. Sprzedaj, gdy naprawa się dokonała i wszyscy to wiedzą — wtedy to już spółka innego typu. Ostrzeżenia: dług rośnie kwartał po kwartale, zapasy rosną szybciej niż sprzedaż."],
        "Ukryte aktywa": ["Firma ma coś wartościowego, czego rynek nie zauważa: gotówkę, nieruchomości, patenty, udziały w innych firmach.",
            "Czekaj, aż rynek doceni aktywa. Sprzedaj, gdy cena już je odzwierciedla albo zarząd zaczyna je przepalać: emituje akcje, przepłaca za przejęcia."],
    };
    const fitTypu = (n) => { const c = (K.typy || []).find((x) => x[0] === n); return c ? c[1] : 0; };
    const cyklicznaFit = () => fitTypu("Cykliczna");
    // Lynch: PEG i niskie P/E nie opisują spółek cyklicznych (niskie P/E przy rekordowych zyskach = często szczyt cyklu); M.cykl_peg = ocena.cykliczna
    // (dopasowanie ≥ 60 i ≥ 2 lata spadku przychodów i zysku w 10 latach)
    function cyklSpadki() {     // jak ocena.cykl_spadki: lata (z 10) ze spadkiem przychodów ≥ 5 % i zysku ≥ 30 % (lub stratą)
        const y = ((K.hist && K.hist.y) || []).filter((r) => r[1]).slice(-11);
        let n = 0;
        for (let i = 1; i < y.length; i++) {
            const a = y[i - 1], b = y[i];
            if (a[1] > 0 && b[1] / a[1] - 1 <= -0.05 && (!W.ok(a[2]) || !W.ok(b[2]) || a[2] <= 0 || b[2] <= 0 || b[2] / a[2] - 1 <= -0.3)) n++;
        }
        return n;
    }
    const cykliczna = () => (M.cykl_peg !== undefined ? !!M.cykl_peg : K.sector !== "Healthcare" && cyklicznaFit() >= 60 && cyklSpadki() >= 2);

    function lynchSekcja() {
        const el = $("lynch"), L = K.lynch, typ = K.typy && K.typy[0] ? K.typy[0] : null, tn = typ ? typ[0] : null;
        if (!typ) { el.innerHTML = '<h2>Peter Lynch</h2><p class="mut">Brak dopasowanego typu.</p>'; return; }
        const sled = W.TYPY_LYNCH.includes(tn);
        const pegTak = tn === "Stabilnie rosnąca" || tn === "Szybko rosnąca";
        const porada = pegTak ? "Tak — patrz na PEG. Szukamy ceny dobrej, nie najniższej: za jakość rynek zawsze dopłaca. PEG 1–2 to cena uczciwa; poniżej 1 sprawdź, czy tanio nie znaczy „haczyk”."
            : tn === "Wychodząca z kłopotów" ? "Nie — PEG nie opisuje spółki w naprawie. Patrz na to, czy przetrwa (gotówka, dług) i czy plan naprawy działa; pomaga DCF."
            : "Ten typ nie jest wśród śledzonych (stabilnie rosnąca, szybko rosnąca, wychodząca z kłopotów).";
        const ik = (s) => (s === true ? '<b class="kr-tak">✓</b>' : s === false ? '<b class="kr-nie">⚠</b>' : '<span class="mut">–</span>');
        const wierszL = ([co, w, s]) => `<div class="ly-w"><span>${ik(s)}</span><span>${esc(co)}</span><span class="mut ly-wart">${esc(w)}</span></div>`;
        const lista = (L && L.lista) || [], zakup = (L && L.zakup) || [];
        const ost = [...lista, ...zakup].filter((x) => x[2] === false).length;
        const ostr = (K.ostrzezenia || []).map((o) => `<li>${esc(o)}</li>`).join("") + (M.spadek_2l ? `<li>⬇ Fundamenty słabną 2 lata z rzędu: ${esc(M.spadek_2l.join(" i "))}.</li>` : "");
        el.innerHTML = `<h2>Peter Lynch: typ spółki i jak na nią patrzeć</h2>
          <div class="pod">Metoda z książki „One Up on Wall Street”. Interesują nas trzy typy: stabilnie rosnąca, szybko rosnąca i wychodząca z kłopotów.</div>
          <div style="display:flex;justify-content:space-between;margin:6px 0"><b style="font-size:19px">${esc(tn)}${sled ? "" : " (poza śledzonymi)"}</b><span class="mut male">dopasowanie ${typ[1]} %</span></div>
          <div class="dopas"><i style="width:${typ[1]}%"></i></div>
          ${LYNCH[tn] ? `<p class="male" style="margin:8px 0 0">${esc(LYNCH[tn][0])}</p>` : ""}
          <p style="margin:10px 0 0"><b>Czy patrzeć na PEG?</b> ${esc(porada)}</p>
          ${LYNCH[tn] ? `<p class="male" style="margin:8px 0 0"><b>Kiedy sprzedać (Lynch):</b> ${esc(LYNCH[tn][1])}</p>` : ""}
          ${ostr ? `<div class="wd-ostrz"><b>Ostrzeżenia z danych</b><ul>${ostr}</ul></div>` : ""}
          ${lista.length || zakup.length ? `<h3 style="margin:14px 0 2px">Lista kontrolna Lyncha z danych${ost ? ` <span class="kr-nie">⚠ ${ost}</span>` : ""}</h3>
            <div class="jz">${[...lista, ...zakup].map(wierszL).join("")}</div><p class="mut male" style="margin-top:6px">✓ w porządku · ⚠ sygnał ostrzegawczy wg Lyncha · – brak danych lub do oceny samemu.</p>` : ""}`;
    }

    // --- 5. wycena: PEG i DCF (edytowalne założenia) -------------------------------------------------------------------------
    const S = { tab: "peg" };
    function domyslne() {
        const d = K.dcf && K.dcf.base;
        const p = K.dcf_param || { r: 0.10, tg: 0.03, lata: 5, wygaszanie: 5 };
        S.g = d ? d.g : W.ok(M.dcf_g) ? M.dcf_g : (W.ok(M.rev_cagr3) ? Math.max(0, Math.min(0.25, M.rev_cagr3)) : 0.08);
        S.marza = d ? d.marza : W.ok(M.dcf_marza) ? M.dcf_marza : (W.ok(M.fcf_margin) && M.fcf_margin > 0 ? M.fcf_margin : 0.1);
        S.r = p.r; S.tg = p.tg; S.lata = p.lata; S.wyg = p.wygaszanie;
        S.eps = M.peg_norm_uzyte && W.ok(M.eps_norm) ? M.eps_norm : M.eps; S.geps = W.ok(M.eps_next5) ? M.eps_next5 : GPW && W.ok(M.ni_cagr3) ? M.ni_cagr3 : (W.ok(M.rev_cagr5) ? M.rev_cagr5 : 0.1);
    }
    const parDcf = () => ({ rev: W.ok(M.dcf_rev) ? M.dcf_rev : M.rev_ttm, marza: S.marza, g: S.g, akcje: M.shares, gotowka: M.cash || 0, dlug: W.ok(M.dcf_dlug) ? M.dcf_dlug : (M.debt || 0), r: S.r, tg: S.tg, lata: S.lata, wyg: S.wyg });
    function margines5() {
        // marża FCFF: FCF po odjęciu wynagrodzeń w akcjach (SBC) + odsetki po podatku (dług odejmujemy od wartości, więc odsetek nie liczymy dwa razy)
        const sm = W.ok(M.sbc_przych) ? M.sbc_przych : 0, om_ = W.ok(M.odsetki_przych) ? M.odsetki_przych : 0;
        const y = (K.hist.y || []).slice(-5).filter((x) => x[1] > 0 && W.ok(x[3])).map((x) => (x[3] - (W.ok(x[4]) ? x[4] : sm * x[1])) / x[1] + om_).sort((a, b) => a - b);
        return y.length ? y[Math.floor(y.length / 2)] : null;
    }
    function wycena() {
        const el = $("wycena");
        el.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px"><div><h2>Wycena</h2><div class="pod">Najpierw PEG (cena do wzrostu zysku — moment zakupu dobrej spółki), przełącz na DCF (zdyskontowane wolne przepływy). Zmieniaj założenia.</div></div>
          <div class="zakladki"><button data-tab="peg" class="${S.tab === "peg" ? "akt" : ""}">PEG</button><button data-tab="dcf" class="${S.tab === "dcf" ? "akt" : ""}">DCF</button></div></div><div id="wyc-tresc"></div>`;
        el.querySelectorAll("button[data-tab]").forEach((b) => b.addEventListener("click", () => { S.tab = b.dataset.tab; wycena(); }));
        if (S.tab === "peg") peg(); else dcfWidok();
    }
    function peg() {
        const pe = W.ok(S.eps) && S.eps > 0 ? M.price / S.eps : null;
        const sc = W.pegScen(pe, S.geps), base = sc && sc.base.peg;
        const poz = W.ok(base) ? Math.min(100, 100 * base / 4) : null;
        $("wyc-tresc").innerHTML = `<div class="siatka2">
          <div class="wej wej-peg">
            <label>Cena<input type="number" value="${W.ok(M.price) ? M.price.toFixed(2) : ""}" disabled><span class="mut">rynek</span></label>
            <label class="szer">EPS (12 mies.)<input id="w-eps" type="number" step="0.01" value="${W.ok(S.eps) ? S.eps.toFixed(2) : ""}"><span class="mut">${GPW ? "z P/E" : "z P/E Finviz"}: ${W.fmtNum(M.eps)}</span>
              ${W.ok(M.eps_norm) ? `<div class="chipy"><button data-e="${M.eps}">z raportu (GAAP) ${W.fmtNum(M.eps)}</button><button data-e="${M.eps_norm}">znormalizowany ${W.fmtNum(M.eps_norm)}</button></div>` : ""}
              ${M.peg_norm_uzyte ? `<div class="male" style="color:var(--brazowy-t);margin-top:4px">Zysk z raportu różni się o ponad 15 % od zysku z podstawowej działalności — domyślnie liczymy PEG ze znormalizowanego (zob. „Jakość zysku”).</div>` : ""}</label>
            <label class="szer">Oczekiwany wzrost EPS rocznie (%)<input id="w-geps" type="number" step="0.5" value="${(100 * S.geps).toFixed(1)}">
              <div class="chipy">${GPW ? `<button data-g="${M.ni_cagr3}">zysk 3 lata ${W.fmtPct(M.ni_cagr3, 0)}</button><button data-g="${M.rev_cagr3}">przychody 3 lata ${W.fmtPct(M.rev_cagr3, 0)}</button><button data-g="${M.rev_1y}">przychody 1 rok ${W.fmtPct(M.rev_1y, 0)}</button>`
                : `<button data-g="${M.eps_next5}">prognoza 5 lat ${W.fmtPct(M.eps_next5, 0)}</button><button data-g="${M.rev_cagr5}">przychody 5 lat ${W.fmtPct(M.rev_cagr5, 0)}</button><button data-g="${M.eps_ny}">EPS przyszły rok ${W.fmtPct(M.eps_ny, 0)}</button>`}</div>
              ${GPW ? '<div class="male mut" style="margin-top:4px">GPW: brak prognoz analityków — domyślnie wzrost zysku z 3 lat (po jednorazowym skoku zysku zaniża PEG; wpisz realny wzrost).</div>' : ""}</label>
            <label>P/E (wyliczone)<input type="number" value="${W.ok(pe) ? pe.toFixed(2) : ""}" disabled><span class="mut">cena ÷ EPS</span></label>
          </div>
          <div class="karta ciemna" style="margin:0">
            <div style="display:flex;gap:14px;align-items:center"><div><div class="mut male">PEG</div><div class="peg-duzy">${W.ok(base) ? W.fmtNum(base) : "–"}</div></div>
              <span class="pill p-${slug(W.etykietaPeg(base) || "")}">${esc(W.etykietaPeg(base) || "–")}</span></div>
            ${(() => { const typ = duz6() ? W.DUZY : K.typy && K.typy[0] && K.typy[0][0], c = typ && W.CENA_TYPU[typ]; if (!c) return "";
                const ok = c[0] !== null && W.ok(base) && base > 0 ? (base <= c[0] ? ' <b style="color:#5eead4">— spełnia</b>' : ' <b style="color:#fca5a5">— nie spełnia</b>') : "";
                return `<div class="male" style="margin-top:6px">Typ: <b>${esc(typ)}</b> — ${esc(c[1])}${ok}</div>`; })()}
            ${W.ok(base) && base > 0 ? `<div class="male" style="margin-top:6px">Cena dziś ${W.fmtCena(M.price)} · przy PEG 1: <b>${W.fmtCena(M.price / base)}</b> · przy PEG 2: <b>${W.fmtCena(2 * M.price / base)}</b></div>` : ""}
            ${W.ok(base) && base > 0 && S.geps > W.LIMIT_LYNCH ? (() => { const p25 = W.peg25(pe, S.geps);
                return `<div class="male" style="margin-top:6px">PEG Lyncha (wzrost liczony najwyżej 25 % rocznie): <b>${W.fmtNum(p25)}</b> — ${esc(W.etykietaPeg(p25) || "")}. Lynch nie ufał, że wzrost szybszy niż 20–25 % rocznie utrzyma się kilka lat (informacyjnie).</div>`; })() : ""}
            ${sc ? `<div class="scen">${["bear", "base", "bull"].map((k) => `<div class="${k}"><div class="t">${{ bear: "Pesymistycznie", base: "Bazowo", bull: "Optymistycznie" }[k]}</div><b style="font-size:20px">${W.fmtPct(sc[k].g, 1)}</b><div class="mut male">wzrost EPS</div><div>PEG ${W.fmtNum(sc[k].peg)}</div></div>`).join("")}</div>` : ""}
            ${poz !== null ? `<div class="peg-skala"><span class="znak" style="left:${poz}%"></span></div><div class="skala mut"><span>0</span><span>1 · nisko</span><span>2 · uczciwie</span><span>3 · drogo</span><span>4+</span></div>` : ""}
            <p class="mut male">PEG = P/E ÷ (oczekiwany wzrost EPS w %). Poniżej 1 — tanio względem wzrostu, 1–2 — uczciwie, powyżej 3 — drogo.</p>
          </div></div>`;
        $("w-eps").addEventListener("change", (e) => { S.eps = +e.target.value; peg(); });
        $("w-geps").addEventListener("change", (e) => { S.geps = e.target.value / 100; peg(); });
        document.querySelectorAll("[data-e]").forEach((b) => b.addEventListener("click", () => { if (W.ok(+b.dataset.e)) { S.eps = +b.dataset.e; peg(); } }));
        document.querySelectorAll("[data-g]").forEach((b) => b.addEventListener("click", () => { if (W.ok(+b.dataset.g)) { S.geps = +b.dataset.g; peg(); } }));
    }
    function dcfWidok() {
        const p = parDcf(), v = K.sector === "Financial" ? null : W.dcf(p), sc = W.scenariusze(p), pot = W.ok(v) && M.price ? v / M.price - 1 : null;
        const et = W.etykieta(pot), poz = W.pozycjaWyceny(pot);
        const ig = W.implikowane(p, M.price, "g", -0.3, 0.8), im = W.implikowane(p, M.price, "marza", 0.001, 1);
        const m5 = margines5();
        const chip = (pole, x, n) => W.ok(x) ? `<button data-${pole}="${x}">${n} ${W.fmtPct(x, 1)}</button>` : "";
        $("wyc-tresc").innerHTML = `<div class="siatka3">
          <div class="karta ciemna" style="margin:0"><div class="mut male">Wartość DCF na akcję</div>
            ${W.ok(v) && v > 0 ? `<span class="pill p-${slug(et)}" style="margin:8px 0">${esc(et)}</span>
            <div style="display:flex;justify-content:space-between;align-items:baseline"><div><div class="mut male">Cena</div><b style="font-size:20px">${W.fmtCena(M.price)}</b></div>
              <div style="text-align:right"><div class="mut male">Wartość DCF</div><b style="font-size:20px;color:#5eead4">${W.fmtCena(v)}</b></div></div>
            <div class="pasek-wyceny"><span class="znak" style="left:${(100 * poz).toFixed(1)}%"></span></div>
            <div class="mut male">Cena jest ${pot >= 0 ? "o " + W.fmtPct(pot / (1 + pot), 1) + " poniżej" : "o " + W.fmtPct(-pot, 1) + " powyżej"} wartości DCF.</div>
            <div class="scen" style="margin-top:12px">${["bear", "base", "bull"].map((k) => `<div class="${k}"><div class="t">${{ bear: "Pesym.", base: "Bazowo", bull: "Optym." }[k]}</div><b>${W.fmtCena(sc[k])}</b></div>`).join("")}</div>
            <div class="pole" style="margin-top:12px"><div class="mut male">Co zakłada dzisiejsza cena</div>
              <div class="male" style="display:flex;justify-content:space-between"><span>wzrost przychodów rocznie</span><b>${W.fmtPct(ig, 1)}</b></div>
              <div class="male" style="display:flex;justify-content:space-between"><span>albo marża FCF</span><b>${W.fmtPct(im, 1)}</b></div></div>`
            : `<p class="mut">${M.dcf_brak ? esc(M.dcf_brak.charAt(0).toUpperCase() + M.dcf_brak.slice(1)) + ". Możesz zmienić założenia obok." : W.ok(v) && v <= 0 ? "Wartość DCF wychodzi ujemna (dług większy niż wartość przepływów) — DCF nie ma tu sensu." : "Za mało danych (przychody, marża FCF > 0, liczba akcji)."}</p>`}
          </div>
          <div><div class="mut male" style="margin-bottom:4px">Przychody i wolne przepływy: historia (lata obrotowe) i prognoza (kreskowane)</div><div id="dcf-wykres"></div>
            ${M.dcf_uwagi ? `<div class="mut male" style="margin-top:6px">Korekta danych: ${esc(M.dcf_uwagi.join("; "))} — dane z SEC odbiegały od Finviz.</div>` : ""}</div>
          <div class="wej" style="grid-template-columns:1fr">
            <label>Wzrost przychodów rocznie (%)<input id="d-g" type="number" step="0.5" value="${(100 * S.g).toFixed(1)}">
              <div class="chipy">${chip("g", K.dcf && K.dcf.base ? K.dcf.base.g : null, "domyślnie")}${chip("g", M.rev_1y, "1 rok")}${chip("g", M.rev_cagr3, "3 lata")}${chip("g", M.rev_cagr5, "5 lat")}${chip("g", M.eps_next5, "prognoza EPS")}</div></label>
            <label>Lata takiego wzrostu<div class="chipy">${[5, 7, 10].map((n) => `<button data-lata="${n}" class="${S.lata === n ? "akt" : ""}">${n} lat</button>`).join("")}</div></label>
            <label>Marża FCF (% przychodów)<input id="d-m" type="number" step="0.5" value="${(100 * S.marza).toFixed(1)}">
              <div class="chipy">${chip("m", W.ok(M.fcf_margin) ? M.fcf_margin - (W.ok(M.sbc_przych) ? M.sbc_przych : 0) + (W.ok(M.odsetki_przych) ? M.odsetki_przych : 0) : null, "12 mies.")}${chip("m", m5, "mediana 5 lat")}</div>
                <span class="mut male">Wolne przepływy dla firmy (FCFF): FCF po odjęciu wynagrodzeń w akcjach (SBC${W.ok(M.sbc_przych) ? " " + W.fmtPct(M.sbc_przych, 1) + " przychodów" : ""}) plus odsetki po podatku${W.ok(M.odsetki_przych) && M.odsetki_przych > 0 ? " (" + W.fmtPct(M.odsetki_przych, 1) + " przychodów)" : ""}, bo dług odejmujemy od wartości; dług z leasingiem${W.ok(M.leasing) ? " (" + W.fmtUsd(M.leasing) + " USD)" : ""}.</span></label>
            <label>Stopa dyskonta (%)<input id="d-r" type="number" step="0.25" value="${(100 * S.r).toFixed(2)}"></label>
            <label>Wzrost po okresie prognozy (%)<input id="d-tg" type="number" step="0.25" value="${(100 * S.tg).toFixed(2)}"></label>
            <button id="d-reset">Przywróć domyślne</button>
          </div></div>`;
        const hist = (K.hist.y || []).slice(-6), prog = W.ok(v) ? W.prognoza(p) : [];
        const ety = hist.map((x) => x[0].slice(0, 4)).concat(prog.map((x) => `+${x.rok}`));
        const kres = hist.map(() => false).concat(prog.map(() => true));
        WY.slupki($("dcf-wykres"), ety, [
            { nazwa: "Przychody", kolor: "#64748b", w: hist.map((x) => x[1]).concat(prog.map((x) => x.rev)), kreski: kres },
            { nazwa: "Wolne przepływy (FCF)", kolor: "#10b981", w: hist.map((x) => x[3]).concat(prog.map((x) => x.fcf)), kreski: kres },
        ], usdOs, 300);
        const ust = (k, val) => { S[k] = val; dcfWidok(); };
        $("d-g").addEventListener("change", (e) => ust("g", e.target.value / 100));
        $("d-m").addEventListener("change", (e) => ust("marza", e.target.value / 100));
        $("d-r").addEventListener("change", (e) => ust("r", e.target.value / 100));
        $("d-tg").addEventListener("change", (e) => ust("tg", e.target.value / 100));
        document.querySelectorAll("[data-e]").forEach((b) => b.addEventListener("click", () => { if (W.ok(+b.dataset.e)) { S.eps = +b.dataset.e; peg(); } }));
        document.querySelectorAll("[data-g]").forEach((b) => b.addEventListener("click", () => ust("g", Math.max(-0.2, Math.min(0.6, +b.dataset.g)))));
        document.querySelectorAll("[data-m]").forEach((b) => b.addEventListener("click", () => ust("marza", +b.dataset.m)));
        document.querySelectorAll("[data-lata]").forEach((b) => b.addEventListener("click", () => ust("lata", +b.dataset.lata)));
        $("d-reset").addEventListener("click", () => { domyslne(); dcfWidok(); });
    }


    function szukaj() {
        fetch(GPW ? "data/gpw.json" : "data/lista.json").then((r) => r.json()).then((d) => {
            $("tickery").innerHTML = d.rows.map((r) => `<option value="${esc(r.t)}">${esc(r.n)}</option>`).join("");
        }).catch(() => {});
        $("q").addEventListener("change", (e) => { const v = e.target.value.trim().toUpperCase(); if (v) location.href = "spolka.html?t=" + encodeURIComponent(v) + (GPW ? "&r=gpw" : ""); });
    }
    function rysujWszystko() { top(); werdykt(); cena(); buffett(); lynchSekcja(); wycena(); }
    let rozmiar = null;
    window.addEventListener("resize", () => { window.clearTimeout(rozmiar); rozmiar = window.setTimeout(() => { if (K) { cena(); wycena(); } }, 200); });
    document.addEventListener("click", (e) => {
        const a = e.target.closest && e.target.closest('a[href="#wycena"]');
        if (a) { e.preventDefault(); $("wycena").scrollIntoView({ behavior: "smooth" }); }
    });

    szukaj();
    fetch(`data/${GPW ? "gpw/" : ""}spolki/${encodeURIComponent(t)}.json`, { cache: "no-cache" }).then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then((k) => {
        K = k; M = k.m;
        // spółka cykliczna (≥ 2 lata spadku przychodów i zysku w 10 latach) ma typ „Cykliczna” na pierwszym miejscu, nawet gdy teraz szybko rośnie
        if (cykliczna() && K.typy && K.typy[0] && K.typy[0][0] !== "Cykliczna") K.typy = [...K.typy.filter((x) => x[0] === "Cykliczna"), ...K.typy.filter((x) => x[0] !== "Cykliczna")];
        document.title = `${k.n} (${k.t}) · Fundamenta`;
        domyslne(); rysujWszystko();
    }).catch((e) => { const el = $("err"); el.hidden = false; el.textContent = `Nie ma danych spółki ${t} (${e.message}). ${GPW ? "Lista GPW obejmuje WIG20, mWIG40 i sWIG80 (bez wykluczonych sektorów)." : "Lista obejmuje 500 największych spółek USA."}`; });
})();
