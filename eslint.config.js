// Config lintera wyłącznie dla CI (npm run lint) — strona w docs/ pozostaje plain HTML/JS bez build stepu.
"use strict";

const browserGlobals = {
    window: "readonly", document: "readonly", localStorage: "readonly", fetch: "readonly", console: "readonly", location: "readonly",
    URLSearchParams: "readonly", module: "readonly", history: "readonly",
    M: "readonly", WY: "readonly", AI: "readonly", PRZ: "readonly", SILNIK: "readonly", RAPORT: "readonly", XTB: "readonly", LISTA: "readonly", KAT: "readonly", NALATA: "readonly", AWA: "readonly", require: "readonly",   // docs/js/metoda.js, wykres.js, ai.js, przeglad.js, silnik.js, raport.js, xtb.js (ładowane przed skaner.js / analiza.js / portfel.js); require — wspólne moduły w Node
    TextDecoder: "readonly", Blob: "readonly", DecompressionStream: "readonly", Response: "readonly", File: "readonly", URL: "readonly",   // xtb.js: rozpakowanie xlsx w przeglądarce
    navigator: "readonly", CustomEvent: "readonly", setTimeout: "readonly", innerWidth: "readonly", innerHeight: "readonly",
};
const nodeGlobals = { require: "readonly", module: "readonly", process: "readonly", console: "readonly", __dirname: "readonly" };

module.exports = [
    {
        files: ["docs/**/*.js"],
        languageOptions: { ecmaVersion: 2021, sourceType: "script", globals: browserGlobals },
        rules: { "no-unused-vars": ["warn", { args: "none", caughtErrors: "none" }], "no-undef": "error", eqeqeq: ["error", "smart"] },
    },
    {
        files: ["tests/js/**/*.js", "skrypty/**/*.js"],
        languageOptions: { ecmaVersion: 2021, sourceType: "commonjs", globals: nodeGlobals },
        rules: { "no-unused-vars": "warn", "no-undef": "error" },
    },
];
