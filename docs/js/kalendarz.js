// Kalendarz raportów: kiedy Twoje spółki (portfel, obserwowane, analizy AI, krótka lista) publikują wyniki,
// kiedy nowe liczby trafią do Fundamenta (sobota po raporcie) i które analizy AI trzeba odświeżyć.
"use strict";
(() => {
    const $ = (id) => document.getElementById(id);
    const { esc } = M;
    const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
    const STATUS = { potw: ["dobry", "potwierdzona"], szac: ["uwaga", "szacunek"], termin: ["neutr", "najpóźniej"] };
    const DNI = ["nd", "pn", "wt", "śr", "cz", "pt", "sb"];
    const MIES = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"];
    const iso = (d) => d.toISOString().slice(0, 10);
    const data = (s) => new Date(s + "T12:00:00Z");
    const dzis = iso(new Date());
    const krotko = (s) => { const d = data(s); return `${DNI[d.getUTCDay()]} ${d.getUTCDate()} ${MIES[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
    /** Pierwsza sobota po dniu raportu — wtedy workflow danych pobiera nowe liczby. */
    const sobota = (s) => { const d = data(s); d.setUTCDate(d.getUTCDate() + ((6 - d.getUTCDay() + 7) % 7 || 7)); return iso(d); };
    /** Poniedziałek tygodnia (nagłówek grupy). */
    const tydzien = (s) => { const d = data(s); d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7)); return iso(d); };
    const link = (w) => `spolka.html?t=${encodeURIComponent(w.t)}&r=${w.rynek.toLowerCase()}`;

    let wszystkie = [];

    function sledzone(wiersze) {
        const pf = new Set((load("fundamenta_portfel", {}).pozycje || []).map((p) => (p.market || "USA") + ":" + p.t));
        const obs = new Set([...load("fundamenta_obserwowane_v3", []), ...load("fundamenta_przeglad_obs_v1", []).map((o) => (o.market || "USA") + ":" + o.t)]);
        const analizy = load("fundamenta_analiza_v1", {});
        const out = [];
        Object.entries(wiersze).forEach(([rynek, rows]) => rows.forEach((r) => {
            const id = rynek + ":" + r.t, w = analizy[id];
            const powody = [pf.has(id) && "portfel", r.kl && "krótka lista", obs.has(id) && "obserwowana", w && w.ai && "analiza AI"].filter(Boolean);
            if (!powody.length) return;
            const pilnuj = !AI.naLiscieRocznej(id) && (pf.has(id) || !!r.kl || (rynek === "GPW" && r.wd === "spelnia"));
            out.push({ id, t: r.t, n: r.n || r.t, rynek, rd: r.rd, rs: r.rs, kw: r.kw, powody, pf: pf.has(id), st: AI.stan(w, r.kw, pilnuj) });
        }));
        return out;
    }

    const wierszHTML = (w, zDniem = true) => {
        const [kl, opis] = STATUS[w.rs] || ["brak", "brak daty"];
        return `<tr><td class="firma"><a href="${link(w)}"><b>${esc(w.n)}</b></a><small>${esc(w.t)} · ${w.rynek}</small></td>
          <td>${w.rd ? (zDniem ? krotko(w.rd) : w.rd) : "–"} <span class="pill ${kl}" title="${w.rs === "termin" ? "ustawowy termin publikacji — spółka zwykle raportuje wcześniej" : w.rs === "szac" ? "data szacowana przez Yahoo" : "data ogłoszona przez spółkę"}">${opis}</span></td>
          <td class="mut male"${w.rynek === "USA" ? ' title="Liczby z formularza 10-Q / 10-K w SEC — spółka składa go w dniu wyników albo do ok. 2 tygodni później"' : ""}>${w.rd ? (w.rynek === "USA" ? "najwcześniej " : "dane od ") + krotko(sobota(w.rd)) : ""}</td>
          <td class="male">${esc(w.powody.join(", "))}${w.st.s !== "brak" ? "<br>" + AI.znacznik(w.st, esc) : ""}</td></tr>`;
    };
    const tabela = (l, zDniem) => `<table class="mob-karty tab-mala"><thead><tr><th>Spółka</th><th>Raport</th><th>Dane w Fundamenta</th><th>Dlaczego śledzona</th></tr></thead><tbody>${l.map((w) => wierszHTML(w, zDniem)).join("")}</tbody></table>`;

    function render() {
        const tylkoMoje = $("tylko-moje").checked;
        const lista = wszystkie.filter((w) => !tylkoMoje || w.pf || w.powody.some((p) => p !== "krótka lista"));
        const odsw = lista.filter((w) => w.st.s === "stara");
        $("odswiez").innerHTML = odsw.length ? tabela(odsw) : '<p class="mut">Wszystkie analizy AI są aktualne.</p>';
        const tyg = parseInt($("zakres").value, 10), granica = iso(new Date(Date.now() + tyg * 7 * 864e5));
        const najbl = lista.filter((w) => w.rd && w.rd >= dzis && w.rd <= granica).sort((a, b) => a.rd.localeCompare(b.rd) || a.t.localeCompare(b.t));
        const grupy = {};
        najbl.forEach((w) => { (grupy[tydzien(w.rd)] = grupy[tydzien(w.rd)] || []).push(w); });
        $("najblizsze").innerHTML = najbl.length ? Object.entries(grupy).map(([pn, l]) => `<h3>Tydzień od ${krotko(pn)}</h3>${tabela(l)}`).join("")
            : '<p class="mut">Brak raportów w tym okresie.</p>';
        const bez = lista.filter((w) => !w.rd);
        $("bez-daty").textContent = bez.length ? `Bez daty: ${bez.map((w) => w.t).join(", ")}.` : "";
        $("ile").textContent = `${lista.length} spółek, ${najbl.length} raportów w ${tyg} tyg.`;
        $("ics").disabled = !najbl.length;
        $("ics").onclick = () => pobierzICS(najbl);
    }

    function pobierzICS(l) {
        const d = (s) => s.replace(/-/g, ""), plus1 = (s) => { const x = data(s); x.setUTCDate(x.getUTCDate() + 1); return iso(x); };
        const tekst = (s) => s.replace(/[\\,;]/g, (c) => "\\" + c);
        const ev = l.map((w) => ["BEGIN:VEVENT", `UID:${d(w.rd)}-${w.rynek}-${w.t}@fundamenta`, `DTSTAMP:${d(dzis)}T000000Z`,
            `DTSTART;VALUE=DATE:${d(w.rd)}`, `DTEND;VALUE=DATE:${d(plus1(w.rd))}`,
            `SUMMARY:${tekst(`Raport ${w.t} (${STATUS[w.rs] ? STATUS[w.rs][1] : "?"})`)}`,
            `DESCRIPTION:${tekst(`${w.n} · ${w.powody.join(", ")}. Dane w Fundamenta ${w.rynek === "USA" ? "najwcześniej" : "od"} ${sobota(w.rd)} — potem odśwież analizę AI.`)}`, "END:VEVENT"].join("\r\n"));
        const ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Fundamenta//Kalendarz raportow//PL", ...ev, "END:VCALENDAR"].join("\r\n") + "\r\n";
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([ics], { type: "text/calendar" }));
        a.download = `raporty-${dzis}.ics`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }

    const pobierz = (u) => fetch(u, { cache: "no-cache" }).then((r) => r.ok ? r.json() : { rows: [] }).catch(() => ({ rows: [] }));
    Promise.all([pobierz("data/lista.json"), pobierz("data/gpw.json")]).then(([usa, gpw]) => {
        wszystkie = sledzone({ USA: usa.rows || [], GPW: gpw.rows || [] });
        $("aktualne").textContent = usa.generated_at ? `Dane z ${usa.generated_at}.` : "";
        if (!wszystkie.length) {
            $("najblizsze").innerHTML = '<p class="mut">Nie śledzisz jeszcze żadnej spółki — dodaj ją do portfela albo obserwowanych (★ w skanerze).</p>';
            $("odswiez").innerHTML = "";
            return;
        }
        render();
    });
    ["tylko-moje", "zakres"].forEach((id) => $(id).addEventListener("change", () => wszystkie.length && render()));
})();
