// Jedyna lista USA: wyniki pięcioetapowej strategii Fundamenta.
"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const WATCH = "fundamenta_obserwowane_v2";
  const read = () => { try { return JSON.parse(localStorage.getItem(WATCH)) || []; } catch { return []; } };
  const write = value => { try { localStorage.setItem(WATCH, JSON.stringify(value)); } catch {} };
  const esc = value => String(value ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const money = value => value == null ? "–" : value >= 1e12 ? "$" + (value/1e12).toFixed(1) + " bln" : "$" + (value/1e9).toFixed(1) + " mld";
  const pct = value => value == null ? "–" : (value >= 0 ? "+" : "") + (value*100).toFixed(1).replace(".", ",") + "%";
  const names = {qualified:["Kwalifikuje się","good"],watch:["Obserwuj · cena","watch"],incomplete:["Brak danych","unknown"],reject:["Nie przeszła sita","bad"]};
  let rows=[], watched=read();
  function render(){
    const q=$("q").value.trim().toLowerCase(), status=$("status").value, sector=$("sektor").value;
    let visible=rows.filter(r=>(!q || (r.n+" "+r.t).toLowerCase().includes(q)) && (!status || (r.strategia||{}).decision===status) && (!sector || r.s===sector) && (!$("obs").checked || watched.includes(r.t)));
    const order={qualified:0,watch:1,incomplete:2,reject:3};
    visible.sort((a,b)=>(order[(a.strategia||{}).decision]??4)-(order[(b.strategia||{}).decision]??4) || (b.rev_cagr5??-99)-(a.rev_cagr5??-99));
    $("ile").textContent=visible.length+" z "+rows.length+" spółek";
    $("lista").innerHTML=visible.map(r=>{
      const s=r.strategia||{}, d=names[s.decision]||names.incomplete, p=s.summary||{};
      return `<tr data-t="${esc(r.t)}">
        <td><button class="gw ${watched.includes(r.t)?"":"off"}" data-watch="${esc(r.t)}" aria-label="Obserwuj spółkę">★</button></td>
        <td class="firma"><b>${esc(r.n)}</b><small>${esc(r.t)} · ${esc(r.s||"")} · ${esc(r.i||"")}</small></td>
        <td><span class="strategy-status ${d[1]}">${d[0]}</span><small>${p.passed??0}/3 etapów zaliczonych · ${p.unknown??0} braków danych</small></td>
        <td class="n">${pct(r.rev_cagr5)}</td><td class="n">${pct(r.ebitda_ps_cagr5)}</td>
        <td class="n">${r.dividend_years==null?"–":r.dividend_years+" lat"}</td><td class="n">${money(r.mc)}</td>
      </tr>`;
    }).join("") || '<tr><td colspan="7" class="mut">Brak spółek dla wybranych filtrów.</td></tr>';
  }
  $("lista").addEventListener("click",e=>{
    const button=e.target.closest("[data-watch]");
    if(button){const t=button.dataset.watch;watched=watched.includes(t)?watched.filter(x=>x!==t):[...watched,t];write(watched);render();return;}
    const tr=e.target.closest("tr[data-t]");if(tr)location.href="spolka.html?t="+encodeURIComponent(tr.dataset.t);
  });
  ["q","status","sektor","obs"].forEach(id=>$(id).addEventListener("input",render));
  fetch("data/lista.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json();}).then(data=>{
    rows=data.rows||[];$("asof").textContent=data.generated_at||"–";
    $("sektor").insertAdjacentHTML("beforeend",[...new Set(rows.map(r=>r.s).filter(Boolean))].sort().map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join(""));
    render();
  }).catch(e=>{$("err").hidden=false;$("err").textContent="Nie udało się wczytać listy spółek: "+e.message+". Uruchom workflow „Dane spółek”.";});
})();
