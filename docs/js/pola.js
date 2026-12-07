// Pola na odpowiedzi AI: przyciski „✕ Wyczyść” i „📋 Wklej ze schowka” pod każdym edytowalnym polem tekstowym (użytkownik, grudzień 2026:
// „na telefonie trudno jest zaznaczać tak długi tekst i go usunąć”). Działa także dla pól dodanych później (MutationObserver).
// Wyczyść tylko opróżnia pole — zapisana odpowiedź zostaje, dopóki nie wkleisz nowej (wklejenie wywołuje zwykłe zdarzenie „input”).
"use strict";
(function (root) {
    // notatki i tezy to Twój własny tekst — bez przycisków, żeby nie skasować go przypadkiem
    const POMIN = (t) => t.readOnly || t.disabled || t.id === "notatki" || t.classList.contains("teza") || t.dataset.bezCzysc != null;

    function przyciski(t, schowek) {
        const d = t.ownerDocument.createElement("div");
        d.className = "pole-akcje";
        d.innerHTML = (schowek ? '<button type="button" class="link" data-pole="wklej">📋 Wklej ze schowka</button>' : "")
            + '<button type="button" class="link" data-pole="czysc">✕ Wyczyść</button>';
        return d;
    }
    function podlacz(doc) {
        const schowek = !!(root.navigator && root.navigator.clipboard && root.navigator.clipboard.readText);
        const dodaj = () => doc.querySelectorAll("textarea").forEach((t) => {
            if (t.dataset.pola || POMIN(t)) return;
            t.dataset.pola = "1";
            t.insertAdjacentElement("afterend", przyciski(t, schowek));
        });
        doc.addEventListener("click", (e) => {
            const b = e.target.closest && e.target.closest("[data-pole]");
            if (!b) return;
            const t = b.parentElement.previousElementSibling;
            if (!t || t.tagName !== "TEXTAREA") return;
            if (b.dataset.pole === "czysc") { t.value = ""; t.focus(); return; }
            root.navigator.clipboard.readText().then((x) => {
                t.value = x; t.dispatchEvent(new root.Event("input", { bubbles: true })); t.focus();
            }).catch(() => { b.textContent = "Brak dostępu do schowka — wklej ręcznie"; });
        });
        dodaj();
        if (root.MutationObserver) new root.MutationObserver(dodaj).observe(doc.body, { childList: true, subtree: true });
    }

    const API = { podlacz, POMIN };
    if (typeof module === "object" && module.exports) module.exports = API;
    else {
        root.POLA = API;
        if (root.document.readyState === "loading") root.document.addEventListener("DOMContentLoaded", () => podlacz(root.document));
        else podlacz(root.document);
    }
})(typeof window !== "undefined" ? window : globalThis);
