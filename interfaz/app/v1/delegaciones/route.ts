import { autenticar, cuerpoJson, ErrorDeEntrada, respuestaError, rpc, uuid } from "@/lib/servidor/supabase";

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const cuerpo = await cuerpoJson(peticion);
    const instruccion = cuerpo.instruccion;
    if (!instruccion || typeof instruccion !== "object" || Array.isArray(instruccion)) {
      throw new ErrorDeEntrada("instruccion_invalida");
    }
    const trabajo = await rpc<string | null>("delegar_a_ceo", {
      p_actor_usuario_id: actor,
      p_objetivo_id: uuid(cuerpo.objetivo_id, "objetivo"),
      p_departamento_destino: uuid(cuerpo.departamento_destino, "departamento_destino"),
      p_instruccion: instruccion,
    });
    return Response.json({ trabajo_id: trabajo }, { status: trabajo ? 200 : 403 });
  } catch (error) {
    return respuestaError(error);
  }
}
