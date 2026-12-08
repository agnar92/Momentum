"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const P = require("../../docs/js/pola.js");

test("pola: przyciski tylko przy polach na odpowiedzi — bez promptów (readonly), notatek i tez", () => {
    const t = (o) => Object.assign({ readOnly: false, disabled: false, id: "", classList: { contains: (k) => (o.klasy || []).includes(k) }, dataset: {} }, o);
    assert.equal(P.POMIN(t({ id: "ai" })), false);
    assert.equal(P.POMIN(t({ readOnly: true })), true);
    assert.equal(P.POMIN(t({ id: "notatki" })), true);
    assert.equal(P.POMIN(t({ klasy: ["teza"] })), true);
});

test("pola: przycisk edycji trafia do promptów (pre w .prompt-box i textarea tylko do odczytu)", () => {
    assert.match(P.PROMPT, /\.prompt-box pre/);
    assert.match(P.PROMPT, /textarea\[readonly\]/);
});
