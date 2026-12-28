// Minimalny przełącznik motywu — bez ładowania dawnych funkcji scoringowych.
"use strict";
(() => {
 const root=document.documentElement,key="fundamenta_motyw";
 const dark=()=>root.dataset.motyw?root.dataset.motyw==="ciemny":!!(window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches);
 const host=document.querySelector(".gora .w");if(!host||document.getElementById("motyw"))return;
 const b=document.createElement("button");b.id="motyw";b.className="motyw";b.type="button";
 const paint=()=>{b.textContent=dark()?"☀":"🌙";b.title=dark()?"Motyw jasny":"Motyw ciemny";};
 b.addEventListener("click",()=>{root.dataset.motyw=dark()?"jasny":"ciemny";try{localStorage.setItem(key,root.dataset.motyw);}catch{}paint();});
 paint();host.appendChild(b);
 // dolny pasek zakładek na telefonie (menu z nagłówka → ikony, jak w aplikacjach iOS); CSS pokazuje go tylko ≤ 760 px
 const nav=document.querySelector(".gora nav");
 if(nav&&!document.querySelector(".tabbar")){
  const I={"index.html":'<path d="M4 5h2l2 10.5h10L20 8H7"/><circle cx="9.5" cy="19" r="1.3"/><circle cx="16.5" cy="19" r="1.3"/>',"skaner.html":'<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',"portfel.html":'<rect x="3" y="7.5" width="18" height="12" rx="2.5"/><path d="M8.5 7.5V6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v1.5M3 13h18"/>',"momentum.html":'<path d="M3.5 16.5l5.5-6 4 3.5 7-8"/><path d="M15 6h5.5v5.5"/>',"kalendarz.html":'<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>'};
  const bar=document.createElement("nav");bar.className="tabbar";bar.setAttribute("aria-label","Menu główne");
  nav.querySelectorAll("a").forEach(a=>{const h=(a.getAttribute("href")||"").split("?")[0].split("#")[0],c=a.cloneNode(false);c.href=a.getAttribute("href");c.className=(a.classList.contains("akt")||(!nav.querySelector(".akt")&&h==="skaner.html"))?"akt":"";if(c.className==="akt")c.setAttribute("aria-current","page");c.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+(I[h]||'<circle cx="12" cy="12" r="8"/>')+'</svg><span>'+a.textContent+'</span>';bar.appendChild(c);});
  document.body.appendChild(bar);
 }
})();
