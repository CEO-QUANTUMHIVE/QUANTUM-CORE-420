import assert from "node:assert/strict";
import test from "node:test";

import { claveDeIdempotencia, extraerPropuesta, instruccionesDeDelegacion }
  from "../lib/servidor/delegacion.ts";

const DEPARTAMENTOS = [
  {
    departamento_id: "9fda30a3-beda-4177-b7bb-7d6ea3d24aee",
    codigo: "motor-de-voz", nombre: "Motor de Voz", estado: "activo",
    ceo_agente_id: null, conexion_codigo: null, conexion_transporte: null, conexion_estado: null,
  },
  {
    departamento_id: "f91e959c-801d-4f90-bc8d-a607b26657eb",
    codigo: "fabrica-de-agentes", nombre: "Fábrica de Agentes", estado: "activo",
    ceo_agente_id: null, conexion_codigo: null, conexion_transporte: null, conexion_estado: null,
  },
];

function bloque(datos) {
  return "Le paso esto a la Fábrica.\n\n```delegacion\n" + JSON.stringify(datos) + "\n```";
}

test("separa la propuesta del texto que ve Sergio", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Escribir el README",
    descripcion: "Contar qué hace el departamento.",
    resultado_esperado: "README con propósito y cómo correrlo.",
  }), DEPARTAMENTOS);

  assert.equal(salida.aviso, null);
  assert.equal(salida.texto, "Le paso esto a la Fábrica.");
  assert.doesNotMatch(salida.texto, /delegacion/);
  assert.equal(salida.propuesta.departamento_codigo, "fabrica-de-agentes");
  assert.equal(salida.propuesta.departamento_nombre, "Fábrica de Agentes");
  assert.equal(salida.propuesta.titulo, "Escribir el README");
});

test("una respuesta sin bloque no propone nada", async () => {
  const salida = await extraerPropuesta("Buenas. ¿Qué necesitás?", DEPARTAMENTOS);
  assert.equal(salida.propuesta, null);
  assert.equal(salida.aviso, null);
  assert.equal(salida.texto, "Buenas. ¿Qué necesitás?");
});

test("rechaza un departamento que no está conectado", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "catalogo-de-videos",
    titulo: "Subir el catálogo",
    resultado_esperado: "Catálogo publicado.",
  }), DEPARTAMENTOS);

  assert.equal(salida.propuesta, null);
  assert.equal(salida.aviso, "departamento_desconocido");
});

test("un bloque roto no rompe la conversación", async () => {
  const salida = await extraerPropuesta(
    "Vale.\n\n```delegacion\n{esto no es json}\n```", DEPARTAMENTOS);
  assert.equal(salida.propuesta, null);
  assert.equal(salida.aviso, "propuesta_ilegible");
  assert.equal(salida.texto, "Vale.");
});

test("exige título y resultado esperado", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "motor-de-voz", descripcion: "algo",
  }), DEPARTAMENTOS);
  assert.equal(salida.propuesta, null);
  assert.equal(salida.aviso, "propuesta_incompleta");
});

test("la clave de idempotencia es estable y no depende de mayúsculas", async () => {
  const una = await claveDeIdempotencia("motor-de-voz", "Documentar el pipeline");
  const otra = await claveDeIdempotencia("motor-de-voz", "DOCUMENTAR EL PIPELINE");
  const ajena = await claveDeIdempotencia("fabrica-de-agentes", "Documentar el pipeline");

  assert.equal(una, otra);
  assert.notEqual(una, ajena);
  assert.ok(una.length >= 8 && una.length <= 200, "la base exige entre 8 y 200 caracteres");
});

test("sin departamentos conectados, a Dominus se le dice que no puede delegar", () => {
  assert.match(instruccionesDeDelegacion([]), /no hay ningún departamento conectado/);
  const conLista = instruccionesDeDelegacion(DEPARTAMENTOS);
  assert.match(conLista, /`fabrica-de-agentes` — Fábrica de Agentes/);
  assert.match(conLista, /```delegacion/);
});
