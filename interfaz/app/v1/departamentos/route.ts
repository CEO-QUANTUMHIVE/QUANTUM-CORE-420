import { departamentosConectados } from "@/lib/servidor/departamentos";
import { instalacionConfigurada } from "@/lib/servidor/github";
import { PanelNoAutorizado, verificarPanel } from "@/lib/servidor/panel";
import { ErrorDeEntrada, respuestaError, rpc, texto } from "@/lib/servidor/supabase";

export async function GET(peticion: Request) {
  try {
    await verificarPanel(peticion);
    return Response.json({ departamentos: await departamentosConectados() });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return respuestaError(error);
  }
}

export async function POST(peticion: Request) {
  try {
    await verificarPanel(peticion);
    const cuerpo = (await peticion.json()) as Record<string, unknown>;

    const codigo = texto(cuerpo.codigo, "codigo", 60);
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(codigo)) {
      throw new ErrorDeEntrada("codigo_invalido");
    }

    const instalacion = instalacionConfigurada();
    if (!instalacion) throw new ErrorDeEntrada("falta_instalacion_github");

    const resultado = await rpc<Record<string, string>>("registrar_departamento", {
      p_codigo: codigo,
      p_nombre: texto(cuerpo.nombre, "nombre", 200),
      p_descripcion: typeof cuerpo.descripcion === "string" ? cuerpo.descripcion : "",
      p_repositorio_url: texto(cuerpo.repositorio_url, "repositorio_url", 500),
      p_repositorio_identificador: texto(cuerpo.repositorio_identificador, "repositorio_identificador", 200),
      p_prefijo_rama: texto(cuerpo.prefijo_rama, "prefijo_rama", 60),
      p_instalacion_github_id: Number(instalacion),
      p_transporte: "https",
    });

    return Response.json(resultado);
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return respuestaError(error);
  }
}
