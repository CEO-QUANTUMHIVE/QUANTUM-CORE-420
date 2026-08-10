import { autenticar, cuerpoJson, ErrorDeEntrada, huella, respuestaError, rpc, texto, uuid } from "@/lib/servidor/supabase";

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const cuerpo = await cuerpoJson(peticion);
    if (!Array.isArray(cuerpo.evidencias) || cuerpo.evidencias.length === 0) throw new ErrorDeEntrada("evidencias_requeridas");
    if (!cuerpo.resultado || typeof cuerpo.resultado !== "object" || Array.isArray(cuerpo.resultado)) throw new ErrorDeEntrada("resultado_invalido");
    const entrega = await rpc<string | null>("nodo_completar_trabajo", {
      p_actor_usuario_id: actor,
      p_departamento_id: uuid(cuerpo.departamento_id, "departamento"),
      p_nodo_id: uuid(cuerpo.nodo_id, "nodo"),
      p_trabajo_id: uuid(cuerpo.trabajo_id, "trabajo"),
      p_huella_token: await huella(texto(cuerpo.token_reserva, "token", 200)),
      p_resumen: texto(cuerpo.resumen, "resumen", 20_000),
      p_evidencias: cuerpo.evidencias,
      p_resultado: cuerpo.resultado,
    });
    return Response.json({ entrega_id: entrega }, { status: entrega ? 200 : 403 });
  } catch (error) {
    return respuestaError(error);
  }
}
