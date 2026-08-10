import { autenticar, cuerpoJson, ErrorDeEntrada, respuestaError, rpc, uuid } from "@/lib/servidor/supabase";

export async function POST(peticion: Request) {
  try {
    const actor = await autenticar(peticion);
    const sobre = await cuerpoJson(peticion);
    const origen = sobre.origen as Record<string, unknown> | undefined;
    if (!origen || origen.tipo !== "nodo") throw new ErrorDeEntrada("origen_invalido");
    const departamento = uuid(peticion.headers.get("x-quantum-departamento"), "departamento");
    const nodo = uuid(origen.id, "nodo");
    const resultado = await rpc<Record<string, unknown>>("nodo_ingresar_evento", {
      p_actor_usuario_id: actor,
      p_departamento_id: departamento,
      p_nodo_id: nodo,
      p_sobre: sobre,
    });
    if (resultado.error === "no_autorizado") {
      return Response.json({ error: "no_autorizado" }, { status: 403 });
    }
    return Response.json(resultado);
  } catch (error) {
    return respuestaError(error);
  }
}
