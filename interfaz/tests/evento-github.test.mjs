import assert from "node:assert/strict";
import test from "node:test";

import { identificarRepositorioGitHub } from "../lib/servidor/evento-github.ts";

test("identifica owner/repo desde el cuerpo firmado de GitHub", () => {
  assert.equal(
    identificarRepositorioGitHub({
      repository: { full_name: "CEO-QUANTUMHIVE/FABRICA-DE-AGENTES" },
    }),
    "CEO-QUANTUMHIVE/FABRICA-DE-AGENTES",
  );
});

test("rechaza cuerpos sin un repositorio GitHub válido", () => {
  assert.equal(identificarRepositorioGitHub({}), null);
  assert.equal(identificarRepositorioGitHub({ repository: [] }), null);
  assert.equal(
    identificarRepositorioGitHub({ repository: { full_name: "sin-propietario" } }),
    null,
  );
});
