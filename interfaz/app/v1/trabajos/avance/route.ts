import { autenticar, cuerpoJson, ErrorDeEntrada, huella, respuestaError, rpc, texto, uuid } from "@/lib/servidor/supabase";

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const cuerpo = await cuerpoJson(peticion);
    if (!cuerpo.avance || typeof cuerpo.avance !== "object" || Array.isArray(cuerpo.avance)) {
      throw new ErrorDeEntrada("avance_invalido");
    }
    const publicado = await rpc<boolean>("nodo_publicar_avance", {
      p_actor_usuario_id: actor,
      p_departamento_id: uuid(cuerpo.departamento_id, "departamento"),
      p_nodo_id: uuid(cuerpo.nodo_id, "nodo"),
      p_trabajo_id: uuid(cuerpo.trabajo_id, "trabajo"),
      p_huella_token: await huella(texto(cuerpo.token_reserva, "token", 200)),
      p_avance: cuerpo.avance,
    });
    return Response.json({ publicado }, { status: publicado ? 200 : 403 });
  } catch (error) {
    return respuestaError(error);
  }
}
