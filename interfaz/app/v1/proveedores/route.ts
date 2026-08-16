import { proveedoresRegistrados, registrarProveedor } from "@/lib/servidor/proveedores";
import { PanelNoAutorizado, verificarPanel } from "@/lib/servidor/panel";
import { ErrorDeEntrada, respuestaError, texto } from "@/lib/servidor/supabase";

const TIPOS = ["ia", "nube", "repositorio", "base_datos", "mensajeria", "otro"] as const;

export async function GET(peticion: Request) {
  try {
    await verificarPanel(peticion);
    return Response.json({ proveedores: await proveedoresRegistrados() });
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

    const tipo = texto(cuerpo.tipo, "tipo", 30);
    if (!TIPOS.includes(tipo as (typeof TIPOS)[number])) {
      throw new ErrorDeEntrada("tipo_invalido");
    }

    const capacidades = Array.isArray(cuerpo.capacidades)
      ? cuerpo.capacidades.filter((c): c is string => typeof c === "string")
      : [];

    const departamentoId =
      typeof cuerpo.departamento_id === "string" && cuerpo.departamento_id.length > 0
        ? cuerpo.departamento_id
        : null;

    const proveedorId = await registrarProveedor({
      codigo,
      nombre: texto(cuerpo.nombre, "nombre", 200),
      tipo,
      capacidades,
      departamento_id: departamentoId,
      notas: typeof cuerpo.notas === "string" ? cuerpo.notas.slice(0, 2000) : "",
    });

    return Response.json({ proveedor_id: proveedorId });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return respuestaError(error);
  }
}
