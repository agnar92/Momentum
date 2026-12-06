// Lista GPW: ten sam silnik strategii co dla USA, z progami GPW.
"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const esc=v=>String(v??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const pct=v=>v==null?"–":(v>=0?"+":"")+(v*100).toFixed(1).replace(".",",")+"%";
  const money=v=>v==null?"–":v>=1e9?(v/1e9).toFixed(1).replace(".",",")+" mld zł":(v/1e6).toFixed(0)+" mln zł";
  const labels={qualified:["Kwalifikuje się","good"],watch:["Obserwuj · cena","watch"],incomplete:["Brak danych","unknown"],reject:["Nie przeszła sita","bad"]};
  let rows=[];
  function render(){
    const q=$("q").value.trim().toLowerCase(),status=$("status").value,sector=$("sektor").value,index=$("ind").value;
    const out=rows.filter(r=>(!q||(r.t+" "+r.n).toLowerCase().includes(q))&&(!status||(r.m.strategia||{}).decision===status)&&(!sector||r.s===sector)&&(!index||r.ind===index));
    const order={qualified:0,watch:1,incomplete:2,reject:3};
    out.sort((a,b)=>(order[(a.m.strategia||{}).decision]??4)-(order[(b.m.strategia||{}).decision]??4)||(b.m.rev_cagr5??-99)-(a.m.rev_cagr5??-99));
    $("ile").textContent=out.length+" z "+rows.length+" spółek";
    $("lista-gpw").innerHTML=out.map(r=>{
      const m=r.m||{},s=m.strategia||{},p=s.summary||{},label=labels[s.decision]||labels.incomplete;
      return `<tr data-t="${esc(r.t)}"><td class="firma"><b>${esc(r.n)}</b><small>${esc(r.t)} · ${esc(r.ind||"")} · ${esc(r.s||"")}</small></td>
        <td><span class="strategy-status ${label[1]}">${label[0]}</span><small>${p.passed??0}/3 etapów zaliczonych · ${p.unknown??0} braków danych</small></td>
        <td class="n">${pct(m.rev_cagr5)}</td><td class="n">${pct(m.ebitda_ps_cagr5)}</td><td class="n">${m.dividend_years==null?"–":m.dividend_years+" lat"}</td><td class="n">${money(m.mcap)}</td></tr>`;
    }).join("")||'<tr><td colspan="6" class="mut">Brak spółek dla wybranych filtrów.</td></tr>';
  }
  $("lista-gpw").addEventListener("click",e=>{const tr=e.target.closest("tr[data-t]");if(tr)location.href="spolka.html?t="+encodeURIComponent(tr.dataset.t)+"&r=gpw";});
  ["q","status","sektor","ind"].forEach(id=>$(id).addEventListener("input",render));
  fetch("data/gpw.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json();}).then(d=>{
    rows=d.rows||[];$("asof").textContent=d.generated_at||"–";
    $("sektor").insertAdjacentHTML("beforeend",[...new Set(rows.map(r=>r.s).filter(Boolean))].sort().map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join(""));
    render();
  }).catch(e=>{$("err").hidden=false;$("err").textContent="Nie udało się wczytać danych GPW: "+e.message;});
})();
