import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

async function render() {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`);
  const { default: worker } = await import(workerUrl.href);

  return worker.fetch(
    new Request("http://localhost/", { headers: { accept: "text/html" } }),
    { ASSETS: { fetch: async () => new Response("No encontrado", { status: 404 }) } },
    { waitUntil() {}, passThroughOnException() {} },
  );
}

test("muestra el centro operativo de QuantumCore", async () => {
  const response = await render();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /<title>QuantumCore — Centro operativo<\/title>/i);
  assert.match(html, /Todos tus proyectos/);
  assert.match(html, /Una sola memoria/);
  assert.match(html, /Modo demostración/);
  assert.doesNotMatch(html, /Your site is taking shape|Building your site/);
});

test("mantiene en español las superficies principales", async () => {
  const pagina = await readFile(new URL("../app/page.tsx", import.meta.url), "utf8");
  const disposicion = await readFile(new URL("../app/layout.tsx", import.meta.url), "utf8");

  for (const superficie of ["Proyectos", "Conversación", "Trabajos", "Memoria", "Conexiones"]) {
    assert.match(pagina, new RegExp(superficie));
  }

  assert.match(disposicion, /<html lang="es">/);
  assert.doesNotMatch(pagina, /SkeletonPreview|codex-preview/);
});
