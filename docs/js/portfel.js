"use strict";
(() => {
 const $=id=>document.getElementById(id), KEY="fundamenta_portfel";
 const esc=v=>String(v??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
 const pct=v=>v==null?"–":(v>=0?"+":"")+(v*100).toFixed(1).replace(".",",")+"%";
 const money=(v,c)=>v==null?"–":(c==="PLN"?"":"$")+Number(v).toLocaleString("pl-PL",{maximumFractionDigits:2})+(c==="PLN"?" zł":"");
 const today=()=>new Date().toISOString().slice(0,10);
 let state={pozycje:[],konto:null},usdpln=1,cache={};
 try{
  const old=JSON.parse(localStorage.getItem(KEY))||{};
  state.konto=old.konto??old.account??null;
  state.pozycje=(old.pozycje||[]).map(p=>({t:p.t,market:p.market||"USA",shares:p.shares??p.akcje??0,cost:p.cost??p.koszt??0,thesis:p.thesis??p.historia??"",lastReview:p.lastReview??p.przeglad??null}));
 }catch{}
 const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(state));}catch{}};
 const cardPath=p=>p.market==="GPW"?`data/gpw/spolki/${encodeURIComponent(p.t)}.json`:`data/spolki/${encodeURIComponent(p.t)}.json`;
 async function getCard(p){const key=p.market+":"+p.t;if(cache[key])return cache[key];const r=await fetch(cardPath(p),{cache:"no-cache"});if(!r.ok)throw Error("Brak danych dla "+p.t);const k=await r.json();cache[key]=k;return k;}
 function render(){
  $("account-value").value=state.konto??"";
  $("position-count").textContent=state.pozycje.length+" pozycji";
  if(!state.pozycje.length){$("positions").innerHTML='<p class="mut">Nie masz jeszcze dodanych pozycji.</p>';return;}
  $("positions").innerHTML=state.pozycje.map((p,i)=>{
   const k=cache[p.market+":"+p.t],m=k?.m||{},cur=p.market==="GPW"?"PLN":"USD",price=m.price,plnValue=price!=null?price*p.shares*(cur==="USD"?usdpln:1):null;
   const weight=plnValue!=null&&state.konto>0?plnValue/state.konto:null,profit=price!=null&&p.cost>0?price/p.cost-1:null;
   const st=k?.strategia||m.strategia||{},labels={qualified:"Kwalifikuje się",watch:"Obserwuj",incomplete:"Brak danych",reject:"Nie przeszła sita"};
   return `<article class="position-card"><div class="position-head"><div><h3>${esc(k?.n||p.t)} <small>${esc(p.t)} · ${p.market}</small></h3><span class="strategy-status ${st.decision==="qualified"?"good":st.decision==="watch"?"watch":st.decision==="reject"?"bad":"unknown"}">${labels[st.decision]||"Brak danych"}</span></div><button data-remove="${i}" class="remove-position">Usuń</button></div>
    <div class="position-metrics"><label>Akcje<input data-index="${i}" data-field="shares" type="number" min="0" step="any" value="${p.shares}"></label>
    <label>Śr. cena zakupu (${cur})<input data-index="${i}" data-field="cost" type="number" min="0" step="any" value="${p.cost}"></label>
    <div><small>Cena bieżąca</small><b>${money(price,cur)}</b></div><div><small>Wartość pozycji</small><b>${money(plnValue,"PLN")}</b></div>
    <div><small>Udział w portfelu</small><b>${pct(weight)}</b>${weight!=null&&weight>.10?'<small class="minus">Powyżej 10%</small>':""}</div><div><small>Zmiana od kosztu</small><b>${pct(profit)}</b></div></div>
    <label class="position-thesis">Teza inwestycyjna i warunki wyjścia<textarea data-index="${i}" data-field="thesis" rows="3" placeholder="Dlaczego posiadam tę spółkę? Co obali tezę?">${esc(p.thesis)}</textarea></label>
    <div class="position-foot"><span class="mut male">Ostatni przegląd: ${esc(p.lastReview||"jeszcze nie")}</span><button data-review="${i}">Przegląd po raporcie — dziś</button><a href="spolka.html?t=${encodeURIComponent(p.t)}${p.market==="GPW"?"&r=gpw":""}">Otwórz analizę</a></div>
   </article>`;
  }).join("");
  document.querySelectorAll("[data-index]").forEach(el=>el.addEventListener("change",()=>{const p=state.pozycje[+el.dataset.index],v=el.dataset.field==="thesis"?el.value:Number(el.value);p[el.dataset.field]=v;save();render();}));
  document.querySelectorAll("[data-remove]").forEach(b=>b.addEventListener("click",()=>{state.pozycje.splice(+b.dataset.remove,1);save();render();}));
  document.querySelectorAll("[data-review]").forEach(b=>b.addEventListener("click",()=>{state.pozycje[+b.dataset.review].lastReview=today();save();render();}));
 }
 $("account-value").addEventListener("change",()=>{state.konto=$("account-value").value===""?null:Number($("account-value").value);save();render();});
 $("add-position").addEventListener("click",async()=>{
  const t=$("ticker").value.trim().toUpperCase(),market=$("market").value,shares=Number($("shares").value||0),cost=Number($("cost").value||0);
  $("portfolio-error").hidden=true;
  if(!t){$("portfolio-error").hidden=false;$("portfolio-error").textContent="Podaj ticker.";return;}
  try{const p={t,market,shares,cost,thesis:"",lastReview:null};await getCard(p);const existing=state.pozycje.find(x=>x.t===t&&x.market===market);if(existing){$("portfolio-error").hidden=false;$("portfolio-error").textContent="Ta pozycja jest już w portfelu.";return;}state.pozycje.push(p);save();$("ticker").value="";$("shares").value="";$("cost").value="";render();}
  catch(e){$("portfolio-error").hidden=false;$("portfolio-error").textContent=e.message;}
 });
 Promise.all([
  fetch("data/lista.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null),
  fetch("data/gpw.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null)
 ]).then(([us])=>{if(us?.usdpln)usdpln=us.usdpln;return Promise.all(state.pozycje.map(p=>getCard(p).catch(()=>null)));}).then(render);
})();
