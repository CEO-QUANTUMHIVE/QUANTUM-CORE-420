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
  try {
    assert.equal(estaDisponible(aws), false);
    process.env.AWS_BEDROCK_REGION = "us-east-1";
    assert.equal(estaDisponible(aws), true);
  } finally {
    if (anterior === undefined) delete process.env.AWS_BEDROCK_REGION;
    else process.env.AWS_BEDROCK_REGION = anterior;
    if (regionAnterior === undefined) delete process.env.AWS_REGION;
    else process.env.AWS_REGION = regionAnterior;
    if (predeterminadaAnterior === undefined) delete process.env.AWS_DEFAULT_REGION;
    else process.env.AWS_DEFAULT_REGION = predeterminadaAnterior;
  }
});
