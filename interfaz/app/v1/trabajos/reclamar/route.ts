import { autenticar, cuerpoJson, huella, respuestaError, rpc, tokenAleatorio, uuid } from "@/lib/servidor/supabase";

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const cuerpo = await cuerpoJson(peticion);
    const departamento = uuid(cuerpo.departamento_id, "departamento");
    const nodo = uuid(cuerpo.nodo_id, "nodo");
    const repositorio = uuid(cuerpo.repositorio_id, "repositorio");
    const token = tokenAleatorio();
    const trabajo = await rpc<Record<string, unknown> | null>("nodo_reclamar_trabajo", {
      p_actor_usuario_id: actor,
      p_departamento_id: departamento,
      p_repositorio_id: repositorio,
      p_nodo_id: nodo,
      p_huella_token: await huella(token),
    });
    if (trabajo?.error === "no_autorizado") {
      return Response.json({ error: "no_autorizado" }, { status: 403 });
    }
    return Response.json({ trabajo, token_reserva: trabajo ? token : null });
  } catch (error) {
    return respuestaError(error);
  }
}
