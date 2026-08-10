import { autenticar, cuerpoJson, huella, respuestaError, rpc, texto, uuid } from "@/lib/servidor/supabase";

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const cuerpo = await cuerpoJson(peticion);
    const rechazado = await rpc<boolean>("nodo_rechazar_trabajo", {
      p_actor_usuario_id: actor,
      p_departamento_id: uuid(cuerpo.departamento_id, "departamento"),
      p_nodo_id: uuid(cuerpo.nodo_id, "nodo"),
      p_trabajo_id: uuid(cuerpo.trabajo_id, "trabajo"),
      p_huella_token: await huella(texto(cuerpo.token_reserva, "token", 200)),
      p_motivo: texto(cuerpo.motivo, "motivo", 500),
    });
    return Response.json({ rechazado }, { status: rechazado ? 200 : 403 });
  } catch (error) {
    return respuestaError(error);
  }
}
