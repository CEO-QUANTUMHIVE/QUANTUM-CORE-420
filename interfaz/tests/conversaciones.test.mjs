import assert from "node:assert/strict";
import test from "node:test";

import {
  borrarConversacion,
  cargarConversacion,
  ErrorDePersistencia,
  guardarTurno,
} from "../lib/cliente/conversaciones.ts";

test("un error de sesión no se convierte en conversación vacía", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => Response.json({ error: "no_autorizado" }, { status: 401 });
  try {
    await assert.rejects(
      cargarConversacion(null),
      (error) => error instanceof ErrorDePersistencia
        && error.estado === 401
        && /no se borró/.test(error.message),
    );
  } finally {
    globalThis.fetch = original;
  }
});

test("guardar un turno devuelve el historial confirmado por el servidor", async () => {
  const original = globalThis.fetch;
  const confirmado = [{ rol: "usuario", contenido: "hola" }];
  globalThis.fetch = async (_ruta, opciones) => {
    assert.equal(opciones.method, "POST");
    assert.deepEqual(JSON.parse(opciones.body), {
      departamento_id: "departamento-1", rol: "usuario", contenido: "hola",
    });
    return Response.json({ turnos: confirmado });
  };
  try {
    assert.deepEqual(
      await guardarTurno("departamento-1", confirmado[0]),
      confirmado,
    );
  } finally {
    globalThis.fetch = original;
  }
});

test("limpiar sólo tiene éxito cuando el servidor lo confirma", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => Response.json({ error: "fallo" }, { status: 500 });
  try {
    await assert.rejects(borrarConversacion(null), ErrorDePersistencia);
  } finally {
    globalThis.fetch = original;
  }
});
