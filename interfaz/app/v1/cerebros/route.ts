import { catalogoConEstado } from "@/lib/servidor/cerebros";
import { PanelNoAutorizado, verificarPanel } from "@/lib/servidor/panel";

export async function GET(peticion: Request) {
  try {
    await verificarPanel(peticion);
    return Response.json({ cerebros: catalogoConEstado() });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return Response.json({ error: "error_interno" }, { status: 500 });
  }
}
