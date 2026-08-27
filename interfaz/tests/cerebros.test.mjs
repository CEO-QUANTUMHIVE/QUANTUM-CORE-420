import assert from "node:assert/strict";
import test from "node:test";

import { CATALOGO, estaDisponible, PREFERENCIA } from "../lib/servidor/cerebros.ts";

test("AWS Bedrock está sincronizado en el catálogo del panel", () => {
  const aws = CATALOGO.find((cerebro) => cerebro.codigo === "aws-bedrock");
  assert.ok(aws);
  assert.equal(aws.dialecto, "aws_cli");
  assert.ok(aws.modelos.includes("amazon.nova-2-lite-v1:0"));
  assert.ok(PREFERENCIA.includes("aws-bedrock"));
});

test("AWS Bedrock exige una región explícita", () => {
  const aws = CATALOGO.find((cerebro) => cerebro.codigo === "aws-bedrock");
  const anterior = process.env.AWS_BEDROCK_REGION;
  const regionAnterior = process.env.AWS_REGION;
  const predeterminadaAnterior = process.env.AWS_DEFAULT_REGION;
  delete process.env.AWS_BEDROCK_REGION;
  delete process.env.AWS_REGION;
  delete process.env.AWS_DEFAULT_REGION;
  const cliAnterior = process.env.PANEL_AWS_CLI;
  delete process.env.PANEL_AWS_CLI;
  try {
    assert.equal(estaDisponible(aws), false);

    // Con región pero sin permiso de lanzar procesos sigue sin estar: el
    // entorno de Cloudflare no implementa child_process y la llamada muere
    // con «execFile is not implemented». Ofrecerlo sería mentirle al selector.
    process.env.AWS_BEDROCK_REGION = "us-east-1";
    assert.equal(estaDisponible(aws), false);

    process.env.PANEL_AWS_CLI = "1";
    assert.equal(estaDisponible(aws), true);
  } finally {
    if (cliAnterior === undefined) delete process.env.PANEL_AWS_CLI;
    else process.env.PANEL_AWS_CLI = cliAnterior;
    if (anterior === undefined) delete process.env.AWS_BEDROCK_REGION;
    else process.env.AWS_BEDROCK_REGION = anterior;
    if (regionAnterior === undefined) delete process.env.AWS_REGION;
    else process.env.AWS_REGION = regionAnterior;
    if (predeterminadaAnterior === undefined) delete process.env.AWS_DEFAULT_REGION;
    else process.env.AWS_DEFAULT_REGION = predeterminadaAnterior;
  }
});
