import "server-only";

import { rpc } from "./supabase";

export type Turno = {
  rol: "usuario" | "asistente";
  contenido: string;
  cerebro?: string;
  modelo?: string;
  propuesta?: unknown;
  delegado?: unknown;
  descartada?: boolean;
};

/**
 * La charla con Dominus, persistida por alcance (un departamento, o
 * `null` para «todos»). Antes vivía sólo en memoria del navegador: recargar
 * la borraba.
 */
export async function turnosDeConversacion(departamentoId: string | null): Promise<Turno[]> {
  return await rpc<Turno[]>("turnos_de_conversacion", { p_departamento_id: departamentoId });
}

export async function agregarTurno(departamentoId: string | null, turno: Turno): Promise<Turno[]> {
  return await rpc<Turno[]>("agregar_turno", { p_departamento_id: departamentoId, p_turno: turno });
}

export async function limpiarConversacion(departamentoId: string | null): Promise<void> {
  await rpc<boolean>("limpiar_conversacion", { p_departamento_id: departamentoId });
}
