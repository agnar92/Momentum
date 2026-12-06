"use strict";
(() => {
 const $=id=>document.getElementById(id), esc=v=>String(v??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
 const pct=v=>v==null?"–":(v>=0?"+":"")+(v*100).toFixed(1).replace(".",",")+"%";
 const n=(v,d=2)=>v==null?"–":Number(v).toFixed(d).replace(".",",");
 const status={qualified:"Kwalifikuje się",watch:"Obserwuj",incomplete:"Brak danych",reject:"Nie przeszła sita"};
 const fields=[
  ["Kapitalizacja",m=>m.mcap==null?"–":(m.mcap/(m.market==="GPW"?1e6:1e9)).toFixed(1)+(m.market==="GPW"?" mln zł":" mld USD")],
  ["Przychody CAGR 5Y",m=>pct(m.rev_cagr5)],
  ["EBITDA / akcję CAGR 5Y",m=>pct(m.ebitda_ps_cagr5)],
  ["Lata z dywidendą",m=>m.dividend_years==null?"–":m.dividend_years+" lat"],
  ["Trend marży brutto 5Y",m=>pct(m.gross_margin_trend5)],
  ["Trend marży EBIT 5Y",m=>pct(m.oper_margin_trend5)],
  ["EPS CAGR 5Y",m=>pct(m.eps_cagr5)],
  ["Ryzyko cykliczności",m=>m.cyclical==null?"Brak danych":m.cyclical?"Tak — sprawdź cykl":"Nie wykryto"],
  ["Dług netto / EBITDA",m=>m.net_debt_ebitda==null?"–":n(m.net_debt_ebitda)+"×"],
  ["Pokrycie odsetek",m=>m.interest_coverage==null?"–":n(m.interest_coverage)+"×"],
  ["Dodatni FCF (z 5 lat)",m=>m.fcf_positive_years5==null?"–":m.fcf_positive_years5+"/5"],
  ["OCF / zysk netto",m=>m.ocf_net_income==null?"–":n(m.ocf_net_income)+"×"],
  ["FCF / zysk netto",m=>m.fcf_net_income==null?"–":n(m.fcf_net_income)+"×"],
  ["Wypłata dywidendy / FCF",m=>pct(m.fcf_dividend_payout)],
  ["PEG-H",m=>n(m.peg_h??m.peg)],
  ["Potencjał DCF",m=>pct(m.dcf_pot)],
  ["P/E vs mediana 5Y",m=>m.pe&&m.pe_med5?pct(m.pe/m.pe_med5-1):"–"],
  ["EV / EBITDA",m=>m.ev_ebitda==null?"–":n(m.ev_ebitda)+"×"],
  ["FCF Yield",m=>pct(m.fcf_yield)]
 ];
 async function render(){
  const market=$("market").value,tickers=[...new Set($("tickers").value.toUpperCase().split(/[,\s]+/).map(x=>x.trim()).filter(Boolean))].slice(0,4);
  if(!tickers.length){$("err").hidden=false;$("err").textContent="Wpisz przynajmniej jeden ticker.";return;}
  $("err").hidden=true;$("comparison").innerHTML="<tbody><tr><td>Wczytywanie danych…</td></tr></tbody>";
  const results=await Promise.all(tickers.map(async t=>{
   const url=market==="GPW"?`data/gpw/spolki/${encodeURIComponent(t)}.json`:`data/spolki/${encodeURIComponent(t)}.json`;
   const r=await fetch(url,{cache:"no-cache"});if(!r.ok)throw Error("Brak danych: "+t);
   const k=await r.json();k.m.market=market;return k;
  }));
  const header=`<thead><tr><th>Kryterium</th>${results.map(k=>`<th><a href="spolka.html?t=${encodeURIComponent(k.t)}${market==="GPW"?"&r=gpw":""}">${esc(k.n)} · ${esc(k.t)}</a><div class="mut male">${esc(status[k.strategia?.decision]||"Brak statusu")}</div></th>`).join("")}</tr></thead>`;
  const stageRows=["Sito wstępne","Jakość biznesu i przewaga","Gotówka i bilans"].map((name,i)=>{
   const vals=results.map(k=>{const s=k.strategia?.stages?.[i];return s?s.status:"unknown";});
   return `<tr class="sekcja"><th colspan="${results.length+1}">Etap ${i+1} · ${name}</th></tr><tr><th>Status</th>${vals.map(v=>`<td><span class="strategy-status ${v==="pass"?"good":v==="fail"?"bad":"unknown"}">${v==="pass"?"Zaliczony":v==="fail"?"Nie zaliczony":"Brak danych"}</span></td>`).join("")}</tr>`;
  }).join("");
  const rows=fields.map(([label,fn])=>`<tr><th>${esc(label)}</th>${results.map(k=>`<td>${esc(fn(k.m||{}))}</td>`).join("")}</tr>`).join("");
  $("comparison").innerHTML=header+"<tbody>"+stageRows+"<tr class=\"sekcja\"><th colspan=\""+(results.length+1)+"\">Etap 4 · Wycena (nie wpływa na kwalifikację)</th></tr>"+rows+"</tbody>";
 }
 $("compare").addEventListener("click",()=>render().catch(e=>{$("err").hidden=false;$("err").textContent=e.message;$("comparison").innerHTML="";}));
 const p=new URLSearchParams(location.search);if(p.get("t"))$("tickers").value=p.get("t");if(p.get("r")==="gpw")$("market").value="GPW";
 if(p.get("t"))render().catch(e=>{$("err").hidden=false;$("err").textContent=e.message;});
})();
