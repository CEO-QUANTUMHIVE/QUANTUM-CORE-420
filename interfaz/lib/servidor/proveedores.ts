import "server-only";

import { rpc } from "./supabase";

export type ProveedorRegistrado = {
  proveedor_id: string;
  codigo: string;
  nombre: string;
  tipo: "ia" | "nube" | "repositorio" | "base_datos" | "mensajeria" | "otro";
  capacidades: string[];
  estado: string;
  departamento_id: string | null;
  departamento_nombre: string | null;
  notas: string;
  creado_en: string;
};

/**
 * Inventario real de cuentas y suscripciones: qué existe, no las claves.
 *
 * Espeja a `departamentosConectados()`: PostgREST sólo expone `public`, así
 * que la vista de `api_quantumcore` se lee por su puente `public.proveedores_registrados()`.
 */
export async function proveedoresRegistrados(): Promise<ProveedorRegistrado[]> {
  return await rpc<ProveedorRegistrado[]>("proveedores_registrados", {});
}

export async function registrarProveedor(datos: {
  codigo: string;
  nombre: string;
  tipo: string;
  capacidades: string[];
  departamento_id?: string | null;
  notas?: string;
}): Promise<string> {
  return await rpc<string>("registrar_proveedor", {
    p_codigo: datos.codigo,
    p_nombre: datos.nombre,
    p_tipo: datos.tipo,
    p_capacidades: datos.capacidades,
    p_departamento_id: datos.departamento_id ?? null,
    p_notas: datos.notas ?? "",
  });
}
