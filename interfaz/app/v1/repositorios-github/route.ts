import { ErrorDeGitHub, listarRepositorios } from "@/lib/servidor/github";
import { PanelNoAutorizado, verificarPanel } from "@/lib/servidor/panel";

export async function GET(peticion: Request) {
  try {
    await verificarPanel(peticion);
    return Response.json({ repositorios: await listarRepositorios() });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    if (error instanceof ErrorDeGitHub) {
      return Response.json({ error: error.message }, { status: 400 });
    }
    return Response.json({ error: "error_interno" }, { status: 500 });
  }
}
