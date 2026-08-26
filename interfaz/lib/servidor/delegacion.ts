import "server-only";

import { buscarPorCodigo, type DepartamentoConectado } from "./departamentos";
import { huella } from "./supabase";

/**
 * Delegación propuesta desde el chat.
 *
 * Dominus no delega solo. Escribe una propuesta al final de su respuesta, en
 * un bloque marcado; acá se la lee, se la valida contra los departamentos que
 * existen de verdad y se la devuelve al panel para que Sergio la apruebe con
 * un clic. Nada sale del chat sin ese clic: el texto de un modelo es una
 * sugerencia, no una orden (§17.2 del plan maestro).
 */

export const LIMITES = { titulo: 300, descripcion: 20_000, resultado: 10_000 } as const;

/**
 * Los tres pesos que decide qué worker agarra el trabajo.
 *
 * `liviano` lo hace un modelo por API —barato, sin CLI, pero no ejecuta
 * comandos—; `pesado` y `pruebas` necesitan un agente que corra cosas.
 *
 * La lista está cerrada acá y otra vez en la base: pedir un tipo que no
 * existe no puede darle a un modelo acceso a un worker más caro (§17.2).
 */
export const TIPOS_DE_TRABAJO = ["liviano", "pesado", "pruebas"] as const;
export const TIPO_POR_DEFECTO = "liviano";

export type TipoDeTrabajo = (typeof TIPOS_DE_TRABAJO)[number];

/** Un paso de un plan. Cada uno elige su worker por su propio peso. */
export type Tarea = {
  titulo: string;
  descripcion: string;
  resultado_esperado: string;
  tipo_trabajo: TipoDeTrabajo;
};

export type Propuesta = {
  departamento_codigo: string;
  departamento_nombre: string;
  titulo: string;
  descripcion: string;
  resultado_esperado: string;
  tipo_trabajo: TipoDeTrabajo;
  /** Null cuando es una delegación simple; una lista cuando es un plan. */
  tareas: Tarea[] | null;
  clave_idempotencia: string;
};

const LIMITE_TAREAS = 20;

/**
 * Lee la lista de pasos de un plan.
 *
 * Devuelve `null` si no hay plan o si lo que vino no es una lista: un campo
 * mal escrito degrada a delegación simple en vez de perder la propuesta
 * entera. Las tareas sin título se descartan una por una por el mismo motivo.
 */
export function leerTareas(valor: unknown): Tarea[] | null {
  if (!Array.isArray(valor)) return null;

  const tareas: Tarea[] = [];
  for (const cruda of valor.slice(0, LIMITE_TAREAS)) {
    if (!cruda || typeof cruda !== "object" || Array.isArray(cruda)) continue;
    const campos = cruda as Record<string, unknown>;
    const titulo = recortar(campos.titulo, LIMITES.titulo);
    if (!titulo) continue;
    tareas.push({
      titulo,
      descripcion: recortar(campos.descripcion, LIMITES.descripcion),
      resultado_esperado: recortar(campos.resultado_esperado, LIMITES.resultado),
      tipo_trabajo: normalizarTipo(campos.tipo_trabajo),
    });
  }
  return tareas.length > 0 ? tareas : null;
}

/** Ante la duda, el trabajo lo hace el worker más barato y falla barato. */
export function normalizarTipo(valor: unknown): TipoDeTrabajo {
  const limpio = typeof valor === "string" ? valor.trim().toLowerCase() : "";
  return (TIPOS_DE_TRABAJO as readonly string[]).includes(limpio)
    ? (limpio as TipoDeTrabajo)
    : TIPO_POR_DEFECTO;
}

/** Lo que se le explica a Dominus para que sepa proponer. */
export function instruccionesDeDelegacion(departamentos: DepartamentoConectado[]): string {
  if (departamentos.length === 0) {
    return [
      "## Delegar",
      "",
      "Ahora mismo no hay ningún departamento conectado, así que no podés delegar.",
      "Si Sergio pide trabajo concreto, decíselo y ofrecé conectar el departamento",
      "desde la pestaña Conexiones.",
    ].join("\n");
  }

  const lista = departamentos.map((d) => `- \`${d.codigo}\` — ${d.nombre}`).join("\n");

  return [
    "## Delegar",
    "",
    "Departamentos conectados, que son los únicos a los que podés delegar:",
    "",
    lista,
    "",
    "Cuando Sergio pida trabajo concreto sobre el repositorio de alguno de ellos,",
    "contestá en una o dos líneas qué vas a delegar y a quién, y terminá el mensaje",
    "con un bloque exactamente así, sin nada después:",
    "",
    "```delegacion",
    '{"departamento": "codigo-del-departamento", "titulo": "…", "descripcion": "…", "resultado_esperado": "…", "tipo_trabajo": "liviano"}',
    "```",
    "",
    "El título es corto. La descripción dice qué hacer con suficiente detalle para",
    "que el CEO del departamento trabaje sin volver a preguntar. El resultado",
    "esperado dice cómo se sabe que quedó hecho.",
    "",
    "`tipo_trabajo` decide qué agente lo ejecuta, y sólo acepta tres valores:",
    "",
    "- `liviano` — escribir o corregir archivos y nada más: documentación,",
    "  textos, configuración, cambios de código acotados. Lo hace un modelo por",
    "  API, que **no puede ejecutar comandos ni correr pruebas**. Es el más",
    "  barato y es el que corresponde a la mayoría de los pedidos.",
    "- `pesado` — hace falta ejecutar comandos, instalar, depurar, o el cambio",
    "  es grande y hay que verificar que compile.",
    "- `pruebas` — el trabajo es correr la batería de pruebas o arreglarla.",
    "",
    "Ante la duda poné `liviano`. Si el trabajo necesita que alguien ejecute algo",
    "para saber si quedó bien, entonces no es liviano.",
    "",
    "Si el pedido no se resuelve de una sola vez, proponé un plan: agregá",
    "`tareas` con un paso por elemento, y dejá que cada paso tenga su propio",
    "`tipo_trabajo`. Cada paso se ejecuta en su propia rama y lo agarra el",
    "agente que le corresponde por peso, así que conviene que sean",
    "independientes entre sí:",
    "",
    "```delegacion",
    '{"departamento": "codigo", "titulo": "Plan …", "resultado_esperado": "…",',
    ' "tareas": [',
    '   {"titulo": "…", "descripcion": "…", "resultado_esperado": "…", "tipo_trabajo": "liviano"},',
    '   {"titulo": "…", "descripcion": "…", "resultado_esperado": "…", "tipo_trabajo": "pesado"}',
    " ]}",
    "```",
    "",
    "Un plan admite hasta 20 pasos. Para un pedido que se resuelve de una sola",
    "vez no uses `tareas`: una delegación simple alcanza.",
    "",
    "El bloque es una propuesta: Sergio la aprueba antes de que se ejecute. No lo",
    "pongas si te están preguntando algo, si falta información, o si el pedido no",
    "es trabajo sobre un repositorio.",
  ].join("\n");
}

const BLOQUE = /```delegacion\s*([\s\S]*?)```/i;

function recortar(valor: unknown, maximo: number): string {
  return typeof valor === "string" ? valor.trim().slice(0, maximo) : "";
}

/**
 * Separa la respuesta visible de la propuesta.
 *
 * Si el bloque falta, viene roto o apunta a un departamento que no existe, la
 * conversación sigue igual y sólo se pierde la propuesta: un bloque mal
 * escrito no puede romper el chat.
 */
export async function extraerPropuesta(
  texto: string,
  departamentos: DepartamentoConectado[],
): Promise<{ texto: string; propuesta: Propuesta | null; aviso: string | null }> {
  const encontrado = BLOQUE.exec(texto);
  if (!encontrado) return { texto, propuesta: null, aviso: null };

  const visible = texto.replace(BLOQUE, "").trim();

  let crudo: unknown;
  try {
    crudo = JSON.parse(encontrado[1]);
  } catch {
    return { texto: visible, propuesta: null, aviso: "propuesta_ilegible" };
  }
  if (!crudo || typeof crudo !== "object" || Array.isArray(crudo)) {
    return { texto: visible, propuesta: null, aviso: "propuesta_ilegible" };
  }
  const campos = crudo as Record<string, unknown>;

  const departamento = buscarPorCodigo(departamentos, campos.departamento);
  if (!departamento) {
    return { texto: visible, propuesta: null, aviso: "departamento_desconocido" };
  }

  const titulo = recortar(campos.titulo, LIMITES.titulo);
  const descripcion = recortar(campos.descripcion, LIMITES.descripcion);
  const resultado = recortar(campos.resultado_esperado, LIMITES.resultado);
  if (!titulo || !resultado) {
    return { texto: visible, propuesta: null, aviso: "propuesta_incompleta" };
  }

  return {
    texto: visible,
    propuesta: {
      departamento_codigo: departamento.codigo,
      departamento_nombre: departamento.nombre,
      titulo,
      descripcion,
      resultado_esperado: resultado,
      tipo_trabajo: normalizarTipo(campos.tipo_trabajo),
      tareas: leerTareas(campos.tareas),
      clave_idempotencia: await claveDeIdempotencia(departamento.codigo, titulo),
    },
    aviso: null,
  };
}

/**
 * Clave estable para el par departamento + título.
 *
 * Si Dominus vuelve a proponer lo mismo, o si el botón se toca dos veces, la
 * base reconoce el objetivo que ya existe en vez de abrir otro.
 */
export async function claveDeIdempotencia(codigo: string, titulo: string): Promise<string> {
  return `chat:${(await huella(`${codigo}\n${titulo.toLowerCase()}`)).slice(0, 40)}`;
}
