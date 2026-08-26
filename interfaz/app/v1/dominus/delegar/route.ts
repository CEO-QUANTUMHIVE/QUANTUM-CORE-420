import { claveDeIdempotencia, leerTareas, LIMITES, normalizarTipo } from "@/lib/servidor/delegacion";
import { buscarPorCodigo, departamentosConectados } from "@/lib/servidor/departamentos";
import { PanelNoAutorizado, verificarPanel } from "@/lib/servidor/panel";
import { cuerpoJson, ErrorDeEntrada, respuestaError, rpc, texto } from "@/lib/servidor/supabase";

/**
 * Confirma una delegación propuesta en el chat.
 *
 * Es el único punto donde una conversación se convierte en trabajo real, y
 * sólo se llega acá cuando Sergio toca el botón. Nada de lo que llega se
 * toma como autoridad: el destino se resuelve contra los departamentos
 * conectados de verdad, la clave de idempotencia se recalcula, y la
 * instrucción de control —rama, permisos, herramientas— la arma la base.
 *
 * Contrasta con `/v1/delegaciones`, que sirve a un agente con sesión de
 * Supabase. Esta ruta la usa el panel, que entra por `PANEL_TOKEN`.
 */
export async function POST(peticion: Request) {
  try {
    await verificarPanel(peticion);
    const cuerpo = await cuerpoJson(peticion);

    const departamento = buscarPorCodigo(await departamentosConectados(), cuerpo.departamento_codigo);
    if (!departamento) throw new ErrorDeEntrada("departamento_desconocido");

    const titulo = texto(cuerpo.titulo, "titulo", LIMITES.titulo);
    const resultado = texto(cuerpo.resultado_esperado, "resultado_esperado", LIMITES.resultado);
    const descripcion = typeof cuerpo.descripcion === "string"
      ? cuerpo.descripcion.slice(0, LIMITES.descripcion)
      : "";

    // El tipo se vuelve a normalizar acá, y la base lo valida una tercera vez:
    // lo que manda el navegador no elige qué worker corre el trabajo. Lo mismo
    // con las tareas de un plan: se releen del cuerpo, no se toman como vienen.
    const clave = await claveDeIdempotencia(departamento.codigo, titulo);
    const tareas = leerTareas(cuerpo.tareas);

    const salida = tareas
      ? await rpc<{ objetivo_id: string; tareas: unknown[] }>(
        "delegar_plan_como_dominus",
        {
          p_departamento_destino: departamento.departamento_id,
          p_titulo: titulo,
          p_descripcion: descripcion,
          p_resultado_esperado: resultado,
          p_clave_idempotencia: clave,
          p_tareas: tareas,
        },
      )
      : await rpc<{
        objetivo_id: string; trabajo_id: string; rama: string; tipo_trabajo: string;
      }>(
        "delegar_como_dominus",
        {
          p_departamento_destino: departamento.departamento_id,
          p_titulo: titulo,
          p_descripcion: descripcion,
          p_resultado_esperado: resultado,
          p_clave_idempotencia: clave,
          p_tipo_trabajo: normalizarTipo(cuerpo.tipo_trabajo),
        },
      );

    return Response.json({
      ...salida,
      departamento_codigo: departamento.codigo,
      departamento_nombre: departamento.nombre,
    });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return respuestaError(error);
  }
}
