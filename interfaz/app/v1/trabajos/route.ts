import { PanelNoAutorizado, verificarPanel } from "@/lib/servidor/panel";
import { respuestaError, rpc } from "@/lib/servidor/supabase";

export type TrabajoDelPanel = {
  id: string;
  titulo: string;
  estado:
    | "pendiente"
    | "reservado"
    | "en_ejecucion"
    | "en_revision"
    | "esperando_aprobacion"
    | "completado"
    | "fallido"
    | "cancelado"
    | "vencido";
  prioridad: number;
  creado_en: string;
  actualizado_en: string;
  departamento_codigo: string;
  departamento_nombre: string;
};

export async function GET(peticion: Request) {
  try {
    await verificarPanel(peticion);
    const trabajos = await rpc<TrabajoDelPanel[]>("trabajos_del_panel", {});
    return Response.json({ trabajos });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return respuestaError(error);
  }
}