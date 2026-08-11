import { autenticar, cuerpoJson, respuestaError, rpc, texto, uuid } from "@/lib/servidor/supabase";

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const cuerpo = await cuerpoJson(peticion);
    const objetivo = await rpc<string | null>("crear_objetivo", {
      p_actor_usuario_id: actor,
      p_departamento_id: uuid(cuerpo.departamento_id, "departamento"),
      p_titulo: texto(cuerpo.titulo, "titulo", 300),
      p_descripcion: texto(cuerpo.descripcion, "descripcion", 20_000),
      p_resultado_esperado: texto(cuerpo.resultado_esperado, "resultado_esperado", 10_000),
      p_clave_idempotencia: texto(cuerpo.clave_idempotencia, "clave_idempotencia", 200),
    });
    return Response.json({ objetivo_id: objetivo }, { status: objetivo ? 200 : 409 });
  } catch (error) {
    return respuestaError(error);
  }
}
