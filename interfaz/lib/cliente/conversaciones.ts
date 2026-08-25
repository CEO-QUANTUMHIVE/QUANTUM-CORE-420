export type TurnoPersistido = {
  rol: "usuario" | "asistente";
  contenido: string;
  cerebro?: string;
  modelo?: string;
  propuesta?: unknown;
  delegado?: unknown;
  descartada?: boolean;
};

export class ErrorDePersistencia extends Error {
  readonly estado: number;

  constructor(mensaje: string, estado: number) {
    super(mensaje);
    this.name = "ErrorDePersistencia";
    this.estado = estado;
  }
}

function ruta(departamentoId: string | null): string {
  if (!departamentoId) return "/v1/conversaciones";
  const parametros = new URLSearchParams({ departamento_id: departamentoId });
  return `/v1/conversaciones?${parametros.toString()}`;
}

async function leerJson(respuesta: Response): Promise<Record<string, unknown>> {
  let datos: Record<string, unknown> = {};
  try {
    datos = (await respuesta.json()) as Record<string, unknown>;
  } catch {
    // Un error sin JSON sigue siendo un error; no se convierte en historial vacío.
  }

  if (!respuesta.ok) {
    const codigo = typeof datos.error === "string" ? datos.error : "error_del_servidor";
    const mensaje = respuesta.status === 401 || codigo === "no_autorizado"
      ? "Tu sesión del panel venció. Volvé a iniciar sesión; la conversación guardada no se borró."
      : `No se pudo acceder a la conversación guardada (${codigo}).`;
    throw new ErrorDePersistencia(mensaje, respuesta.status);
  }
  return datos;
}

function turnosDe(datos: Record<string, unknown>): TurnoPersistido[] {
  if (!Array.isArray(datos.turnos)) {
    throw new ErrorDePersistencia("El servidor devolvió una conversación inválida.", 502);
  }
  return datos.turnos as TurnoPersistido[];
}

export async function cargarConversacion(
  departamentoId: string | null,
  signal?: AbortSignal,
): Promise<TurnoPersistido[]> {
  const respuesta = await fetch(ruta(departamentoId), { cache: "no-store", signal });
  return turnosDe(await leerJson(respuesta));
}

export async function guardarTurno(
  departamentoId: string | null,
  turno: TurnoPersistido,
): Promise<TurnoPersistido[]> {
  const respuesta = await fetch("/v1/conversaciones", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ departamento_id: departamentoId, ...turno }),
  });
  return turnosDe(await leerJson(respuesta));
}

export async function borrarConversacion(departamentoId: string | null): Promise<void> {
  const respuesta = await fetch(ruta(departamentoId), { method: "DELETE" });
  await leerJson(respuesta);
}
