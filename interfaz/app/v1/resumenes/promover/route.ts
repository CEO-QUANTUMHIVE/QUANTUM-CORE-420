import { autenticar, cuerpoJson, ErrorDeEntrada, respuestaError, rpc, texto, uuid } from "@/lib/servidor/supabase";

const ORIGENES = ["trabajo", "commit", "entrega", "sesion", "documento", "evento"];
const CONFIANZAS = ["no_validada", "validada_departamento", "validada_global"];
const SENSIBILIDADES = ["restringida", "interna", "publica"];
const AMBITOS = ["interno_departamento", "ecosistema", "solo_administradores"];

function opcion(valor: unknown, permitidos: string[], campo: string): string {
  if (typeof valor !== "string" || !permitidos.includes(valor)) {
    throw new ErrorDeEntrada(`${campo}_invalido`);
  }
  return valor;
}

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const cuerpo = await cuerpoJson(peticion);
    if (!Array.isArray(cuerpo.evidencia) || cuerpo.evidencia.length === 0) {
      throw new ErrorDeEntrada("evidencia_requerida");
    }
    const resumen = await rpc<string | null>("registrar_resumen_promovido", {
      p_actor_usuario_id: actor,
      p_departamento_id: uuid(cuerpo.departamento_id, "departamento"),
      p_repositorio_id: uuid(cuerpo.repositorio_id, "repositorio"),
      p_titulo: texto(cuerpo.titulo, "titulo", 300),
      p_contenido: texto(cuerpo.contenido, "contenido", 20_000),
      p_origen_tipo: opcion(cuerpo.origen_tipo, ORIGENES, "origen_tipo"),
      p_origen_id: texto(cuerpo.origen_id, "origen_id", 500),
      p_evidencia: cuerpo.evidencia,
      p_clasificacion_confianza: opcion(cuerpo.clasificacion_confianza, CONFIANZAS, "clasificacion_confianza"),
      p_clasificacion_sensibilidad: opcion(cuerpo.clasificacion_sensibilidad, SENSIBILIDADES, "clasificacion_sensibilidad"),
      p_ambito_lectura: opcion(cuerpo.ambito_lectura, AMBITOS, "ambito_lectura"),
    });
    return Response.json({ resumen_id: resumen }, { status: resumen ? 200 : 403 });
  } catch (error) {
    return respuestaError(error);
  }
}
