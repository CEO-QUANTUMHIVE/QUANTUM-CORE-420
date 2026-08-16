import "server-only";

import { rpc } from "./supabase";

export type DepartamentoConectado = {
  departamento_id: string;
  codigo: string;
  nombre: string;
  estado: string;
  ceo_agente_id: string | null;
  conexion_codigo: string | null;
  conexion_transporte: string | null;
  conexion_estado: string | null;
};

/**
 * Departamentos que hoy pueden recibir trabajo.
 *
 * PostgREST sólo expone `public`, así que la vista de `api_quantumcore` se
 * lee por su puente `public.departamentos_conectados()`.
 */
export async function departamentosConectados(): Promise<DepartamentoConectado[]> {
  return await rpc<DepartamentoConectado[]>("departamentos_conectados", {});
}

/**
 * Resuelve un código de departamento contra la lista real.
 *
 * El código llega de una propuesta que escribió un modelo, así que nunca se
 * usa tal cual: o coincide con un departamento conectado, o no hay destino.
 */
export function buscarPorCodigo(
  lista: DepartamentoConectado[],
  codigo: unknown,
): DepartamentoConectado | null {
  if (typeof codigo !== "string") return null;
  const buscado = codigo.trim().toLowerCase();
  return lista.find((d) => d.codigo === buscado && d.estado === "activo") ?? null;
}
