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

// ── Tipo de trabajo: qué worker agarra la delegación ─────────────────────

test("el tipo propuesto viaja en la propuesta", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Refactorizar el cliente HTTP",
    descripcion: "Sacar la duplicación y dejar las pruebas verdes.",
    resultado_esperado: "Pruebas en verde.",
    tipo_trabajo: "pesado",
  }), DEPARTAMENTOS);
  assert.equal(salida.propuesta.tipo_trabajo, "pesado");
});

test("sin tipo declarado queda liviano", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Escribir el README",
    descripcion: "Contar qué hace.",
    resultado_esperado: "README escrito.",
  }), DEPARTAMENTOS);
  assert.equal(salida.propuesta.tipo_trabajo, "liviano");
});

test("un tipo inventado por el modelo cae a liviano", async () => {
  // La política decide, el modelo propone: pedir un tipo que no existe no
  // puede darle acceso a un worker más caro.
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Hacer magia",
    descripcion: "Lo que sea.",
    resultado_esperado: "Hecho.",
    tipo_trabajo: "superpoderoso",
  }), DEPARTAMENTOS);
  assert.equal(salida.propuesta.tipo_trabajo, "liviano");
});

test("el tipo se normaliza a minúsculas y sin espacios", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Correr la batería",
    descripcion: "Toda.",
    resultado_esperado: "Verde.",
    tipo_trabajo: "  PRUEBAS  ",
  }), DEPARTAMENTOS);
  assert.equal(salida.propuesta.tipo_trabajo, "pruebas");
});

test("las instrucciones le explican a Dominus los tres tipos", () => {
  const texto = instruccionesDeDelegacion(DEPARTAMENTOS);
  for (const tipo of ["liviano", "pesado", "pruebas"]) {
    assert.ok(texto.includes(tipo), `las instrucciones no nombran «${tipo}»`);
  }
});

// ── Planes: varias tareas, cada una con su worker ────────────────────────

test("un plan con tareas devuelve la lista completa", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Poner el repositorio en condiciones",
    descripcion: "Tres pasos.",
    resultado_esperado: "Repo documentado y con pruebas verdes.",
    tareas: [
      { titulo: "Escribir el README", descripcion: "d", resultado_esperado: "r", tipo_trabajo: "liviano" },
      { titulo: "Refactorizar el cliente", descripcion: "d", resultado_esperado: "r", tipo_trabajo: "pesado" },
    ],
  }), DEPARTAMENTOS);

  assert.equal(salida.propuesta.tareas.length, 2);
  assert.equal(salida.propuesta.tareas[0].tipo_trabajo, "liviano");
  assert.equal(salida.propuesta.tareas[1].tipo_trabajo, "pesado");
});

test("cada tarea del plan valida su tipo por separado", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Plan",
    resultado_esperado: "Hecho.",
    tareas: [{ titulo: "Magia", resultado_esperado: "r", tipo_trabajo: "superpoderoso" }],
  }), DEPARTAMENTOS);

  assert.equal(salida.propuesta.tareas[0].tipo_trabajo, "liviano");
});

test("una delegación de una sola tarea no trae lista", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Escribir el README",
    descripcion: "Contar qué hace.",
    resultado_esperado: "README escrito.",
  }), DEPARTAMENTOS);

  assert.equal(salida.propuesta.tareas, null);
});

test("una tarea sin título se descarta en vez de romper el plan", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Plan",
    resultado_esperado: "Hecho.",
    tareas: [
      { titulo: "Válida", resultado_esperado: "r" },
      { descripcion: "sin titulo" },
    ],
  }), DEPARTAMENTOS);

  assert.equal(salida.propuesta.tareas.length, 1);
  assert.equal(salida.propuesta.tareas[0].titulo, "Válida");
});

test("un plan con tareas ilegibles cae a delegación simple", async () => {
  const salida = await extraerPropuesta(bloque({
    departamento: "fabrica-de-agentes",
    titulo: "Plan",
    resultado_esperado: "Hecho.",
    tareas: "esto no es una lista",
  }), DEPARTAMENTOS);

  assert.equal(salida.propuesta.tareas, null);
  assert.equal(salida.propuesta.titulo, "Plan");
});

test("las instrucciones le explican a Dominus cómo proponer un plan", () => {
  const texto = instruccionesDeDelegacion(DEPARTAMENTOS);
  assert.ok(texto.includes("tareas"), "no explica el campo tareas");
});
