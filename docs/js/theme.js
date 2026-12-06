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
})();
