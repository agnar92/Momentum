// Karta spółki: jedna strategia, pięć etapów, wycena poza kwalifikacją jakości.
"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const esc=v=>String(v??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const pct=v=>v==null?"–":(v>=0?"+":"")+(v*100).toFixed(1).replace(".",",")+"%";
  const num=(v,d=2)=>v==null?"–":Number(v).toFixed(d).replace(".",",");
  const cash=(v,currency)=>v==null?"–":(currency==="PLN"?"":"$")+Math.abs(v).toLocaleString("pl-PL",{maximumFractionDigits:2})+(currency==="PLN"?" zł":"");
  const statusNames={pass:["Spełnione","pass"],fail:["Nie spełnia","fail"],unknown:["Brak danych","unknown"],info:["Informacyjnie","info"]};
  const decisionNames={qualified:["Kwalifikuje się","good"],watch:["Obserwuj · cena / cykl","watch"],incomplete:["Brak danych do oceny","unknown"],reject:["Nie przeszła sita","bad"]};
  const params=new URLSearchParams(location.search), ticker=params.get("t"), market=params.get("r")==="gpw"?"GPW":"USA";
  if(!ticker){$("company-error").hidden=false;$("company-error").textContent="Brak symbolu spółki w adresie.";return;}
  const path=market==="GPW"?`data/gpw/spolki/${encodeURIComponent(ticker)}.json`:`data/spolki/${encodeURIComponent(ticker)}.json`;
  function checkRows(checks){
    return (checks||[]).map(x=>{
      const s=statusNames[x.status]||statusNames.unknown;
      const val=x.display==null?"":`<b>${esc(x.display)}</b>`;
      return `<div class="strategy-check"><span class="check-icon ${s[1]}">${x.status==="pass"?"✓":x.status==="fail"?"×":x.status==="unknown"?"?":"i"}</span><span>${esc(x.label)}</span>${val}</div>`;
    }).join("");
  }
  function stageCard(stage,index){
    const s=statusNames[stage.status]||statusNames.unknown;
    const checks=stage.checks||[];
    return `<section class="karta strategy-stage"><div class="stage-head"><div><small>ETAP ${index+1}</small><h2>${esc(stage.name)}</h2></div><span class="strategy-status ${s[1]}">${s[0]}</span></div>
      <div class="strategy-checks">${checkRows(checks)}</div></section>`;
  }
  function peChart(data,shares){
    const dates=data?.d||[],prices=data?.c||[],quarters=(K.hist?.q||[]).filter(r=>r[0]&&r[2]!=null).sort((a,b)=>a[0].localeCompare(b[0]));
    if(!dates.length||!prices.length||!shares||quarters.length<4)return '<p class="mut">Brak wystarczającej historii do wykresu P/E.</p>';
    const pts=[];
    for(let i=0;i<dates.length;i++){
      const qs=quarters.filter(q=>q[0]<=dates[i]).slice(-4);
      if(qs.length<4)continue;
      const earnings=qs.reduce((s,q)=>s+(q[2]||0),0);
      if(earnings<=0)continue;
      const pe=prices[i]*shares/earnings;
      if(Number.isFinite(pe)&&pe>0&&pe<250)pts.push({d:dates[i],v:pe});
    }
    const cut=pts.slice(-260);if(cut.length<10)return '<p class="mut">Brak wystarczającej historii P/E.</p>';
    const vals=cut.map(x=>x.v),max=Math.max(...vals),min=Math.min(...vals),span=Math.max(1,max-min);
    const points=vals.map((v,i)=>`${(i/(vals.length-1))*760},${(120-(v-min)/span*100)}`).join(" ");
    const median=K.m.pe_med5;
    return `<div class="pe-chart-meta"><span>Min. ${num(min,1)}×</span><span>Mediana ${num(median,1)}×</span><span>Max. ${num(max,1)}×</span></div>
      <svg viewBox="0 0 760 140" role="img" aria-label="Historyczny wykres P/E z ostatnich pięciu lat"><line x1="0" y1="120" x2="760" y2="120" stroke="currentColor" opacity=".18"/><polyline fill="none" stroke="var(--akcent)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" points="${points}"/></svg>
      <div class="pe-chart-meta"><span>${cut[0].d}</span><span>${cut[cut.length-1].d}</span></div>`;
  }
  function dcfValue(g,margin,r,tg,years){
    const rev=K.m.dcf_rev||K.m.rev_ttm,shares=K.m.shares,cashv=K.m.cash||0,debt=K.m.dcf_dlug??K.m.debt??0,fade=K.dcf_param?.wygaszanie||5;
    if(!(rev>0&&shares>0&&margin>0&&r>tg))return null;
    let pv=0,run=rev,n=years+fade;
    for(let t=1;t<=n;t++){const rate=t<=years?g:g+(tg-g)*(t-years)/fade;run*=1+rate;pv+=run*margin/Math.pow(1+r,t);}
    pv+=run*margin*(1+tg)/(r-tg)/Math.pow(1+r,n);
    return (pv+cashv-debt)/shares;
  }
  function valuation(){
    const m=K.m||{},currency=market==="GPW"?"PLN":"USD",price=m.price;
    const epsInput=m.eps_norm>0?m.eps_norm:(m.eps??(price&&m.pe>0?price/m.pe:null));
    const growthInput=market==="GPW"?(m.eps_cagr5||m.ni_cagr3):(m.eps_growth_cagr3_median||m.eps_cagr5);
    const defaultMargin=m.dcf_marza??(m.fcf_margin!=null?m.fcf_margin-(m.sbc_przych||0)+(m.odsetki_przych||0):.1);
    const pegPe=price&&epsInput>0?price/epsInput:null;
    const peg=pegPe&&growthInput>0?pegPe/(100*growthInput):null;
    const dcfParams=K.dcf_param||{r:.10,tg:.03,lata:5,wygaszanie:5};
    const base=dcfValue(m.dcf_g??.08,defaultMargin,dcfParams.r,dcfParams.tg,dcfParams.lata);
    const bear=dcfValue((m.dcf_g??.08)*.6,defaultMargin*.85,dcfParams.r,dcfParams.tg,dcfParams.lata);
    const bull=dcfValue((m.dcf_g??.08)*1.2,defaultMargin*1.1,dcfParams.r,dcfParams.tg,dcfParams.lata);
    $("valuation-panel").innerHTML=`<div class="section-title"><div><small>ETAP 4</small><h2>Wycena i moment wejścia</h2></div><span class="mut">Poza oceną jakości</span></div>
      <div class="valuation-grid">
        <article class="valuation-card"><h3>PEG-H · historyczny EPS</h3><p class="mut">Domyślnie używamy historycznego wzrostu EPS, bez prognoz analityków.</p>
          <label>EPS <input id="peg-eps" type="number" step="0.01" value="${epsInput??""}"></label>
          <label>Historyczny wzrost EPS (%) <input id="peg-growth" type="number" step="0.5" value="${growthInput!=null?(growthInput*100).toFixed(1):""}"></label>
          <div class="valuation-result"><small>PEG-H</small><b id="peg-result">${num(peg,2)}</b><span id="peg-label">${peg==null?"Brak danych":peg<1?"Atrakcyjnie względem wzrostu":peg<=2?"Umiarkowana wycena":"Wysokie oczekiwania"}</span></div>
        </article>
        <article class="valuation-card"><h3>DCF · wartość na akcję</h3><p class="mut">Model FCFF. Możesz zmienić wzrost, marżę, stopę dyskonta i okres prognozy.</p>
          <div class="dcf-inputs">
            <label>Wzrost przychodów (%)<input id="dcf-g" type="number" step=".5" value="${((m.dcf_g??.08)*100).toFixed(1)}"></label>
            <label>Marża FCF (%)<input id="dcf-margin" type="number" step=".5" value="${(defaultMargin*100).toFixed(1)}"></label>
            <label>Stopa dyskonta (%)<input id="dcf-r" type="number" step=".25" value="${(dcfParams.r*100).toFixed(2)}"></label>
            <label>Wzrost terminalny (%)<input id="dcf-tg" type="number" step=".25" value="${(dcfParams.tg*100).toFixed(2)}"></label>
            <label>Lata prognozy<select id="dcf-years"><option value="5">5 lat</option><option value="7">7 lat</option><option value="10">10 lat</option></select></label>
          </div>
          <div class="dcf-scenarios"><div><small>Pesymistyczny</small><b id="dcf-bear">${cash(bear,currency)}</b></div><div><small>Bazowy</small><b id="dcf-base">${cash(base,currency)}</b></div><div><small>Optymistyczny</small><b id="dcf-bull">${cash(bull,currency)}</b></div></div>
          <p class="mut" id="dcf-upside">Cena: ${cash(price,currency)} · potencjał DCF: ${base!=null&&price?pct(base/price-1):"–"}</p>
        </article>
        <article class="valuation-card valuation-history"><h3>Historyczne P/E · 5 lat</h3>
          <div class="pe-current"><div><small>Aktualne P/E</small><b>${num(m.pe,1)}×</b></div><div><small>Mediana własnej historii</small><b>${num(m.pe_med5,1)}×</b></div><div><small>Różnica</small><b>${m.pe&&m.pe_med5?pct(m.pe/m.pe_med5-1):"–"}</b></div></div>
          ${peChart(K.ceny,m.shares)}
        </article>
      </div>
      <p class="mut male">PEG-H, DCF i historyczne P/E nie zmieniają kwalifikacji etapów 1–3. DCF jest wrażliwy na założenia — traktuj go jako scenariusz, nie precyzyjną wartość.</p>`;
    $("dcf-years").value=String(dcfParams.lata||5);
    const pegUpdate=()=>{const eps=+$("peg-eps").value,g=+$("peg-growth").value/100,pe=price&&eps>0?price/eps:null,p=pe&&g>0?pe/(100*g):null;$("peg-result").textContent=num(p,2);$("peg-label").textContent=p==null?"Brak danych":p<1?"Atrakcyjnie względem wzrostu":p<=2?"Umiarkowana wycena":"Wysokie oczekiwania";};
    const dcfUpdate=()=>{const g=+$("dcf-g").value/100,mar=+$("dcf-margin").value/100,r=+$("dcf-r").value/100,tg=+$("dcf-tg").value/100,y=+$("dcf-years").value,b=dcfValue(g*.6,mar*.85,r,tg,y),v=dcfValue(g,mar,r,tg,y),u=dcfValue(g*1.2,mar*1.1,r,tg,y);$("dcf-bear").textContent=cash(b,currency);$("dcf-base").textContent=cash(v,currency);$("dcf-bull").textContent=cash(u,currency);$("dcf-upside").textContent="Cena: "+cash(price,currency)+" · potencjał DCF: "+(v!=null&&price?pct(v/price-1):"–");};
    ["peg-eps","peg-growth"].forEach(id=>$(id).addEventListener("input",pegUpdate));
    ["dcf-g","dcf-margin","dcf-r","dcf-tg","dcf-years"].forEach(id=>$(id).addEventListener("input",dcfUpdate));
  }
  let K=null;
  fetch(path,{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json();}).then(data=>{
    K=data;const m=K.m||{},name=K.n||ticker,currency=market==="GPW"?"PLN":"USD",strategy=K.strategia||m.strategia;
    const dec=decisionNames[strategy?.decision]||decisionNames.incomplete,summary=strategy?.summary||{};
    document.title=name+" · Fundamenta";
    $("company-hero").innerHTML=`<div class="hero-main"><div><small>${market} · ${esc(m.sector||"")}${m.industry?" · "+esc(m.industry):""}</small><h1>${esc(name)}</h1><p class="ticker-line">${esc(ticker)} · ${esc(K.country||"")}</p></div><span class="strategy-status ${dec[1]}">${dec[0]}</span></div>
      <div class="hero-metrics"><div><small>Cena</small><b>${cash(m.price,currency)}</b></div><div><small>Kapitalizacja</small><b>${cash(m.mcap,currency)}</b></div><div><small>Przychody CAGR 5Y</small><b>${pct(m.rev_cagr5)}</b></div><div><small>EBITDA/akcję CAGR 5Y</small><b>${pct(m.ebitda_ps_cagr5)}</b></div></div>`;
    $("strategy-summary").innerHTML=`<div class="section-title"><div><small>WYNIK STRATEGII</small><h2>${dec[0]}</h2></div><b>${summary.passed??0}/3 etapów zaliczonych</b></div>
      <p class="pod">${strategy?.decision==="qualified"?"Spółka przeszła sito, ocenę jakości i kontrolę bilansu. Teraz oceń cenę i wielkość pozycji.":strategy?.decision==="watch"?"Wymaga dodatkowej oceny wyceny, trendu marż lub ryzyka cyklu.":"Wynik jest niekompletny albo co najmniej jedno wymagane kryterium nie zostało spełnione."}</p>
      <div class="strategy-summary-flags">${summary.cycle_warning?'<span class="strategy-status watch">Ryzyko cykliczności</span>':""}${summary.margin_warning?'<span class="strategy-status watch">Pogorszenie trendu marż</span>':""}${summary.liquidity_warning?'<span class="strategy-status watch">Niska płynność</span>':""}${summary.valuation_expensive?'<span class="strategy-status watch">PEG-H powyżej 2</span>':""}</div>`;
    $("strategy-stages").innerHTML=(strategy?.stages||[]).map((s,i)=>stageCard(s,i)).join("");
    valuation();
    $("portfolio-rules").innerHTML=`<div class="section-title"><div><small>ETAP 5</small><h2>Zarządzanie pozycją</h2></div></div>
      <div class="portfolio-guides"><div><small>Wielkość pozycji</small><b>5–10% portfela</b></div><div><small>Wejście</small><b>1–2 transze</b></div><div><small>Przegląd</small><b>Po każdym raporcie</b></div></div>
      <h3>Kiedy redukować lub sprzedawać?</h3><ul><li>Trwały spadek marż i pogorszenie ekonomiki biznesu.</li><li>FCF przestaje pokrywać zysk lub dywidendę.</li><li>Skokowy wzrost długu albo pogorszenie obsługi odsetek.</li><li>Zmiana tezy inwestycyjnej lub niekorzystne zmiany ładu korporacyjnego.</li><li>Skrajne przewartościowanie, którego nie uzasadnia wzrost zysków.</li></ul>
      <p class="mut male">Sama korekta kursu nie jest sygnałem sprzedaży. Najpierw sprawdź, czy pogorszył się biznes.</p>`;
  }).catch(e=>{$("company-error").hidden=false;$("company-error").textContent="Nie udało się wczytać danych spółki "+ticker+": "+e.message+". Odśwież dane w workflow.";});
})();
