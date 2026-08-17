import { agregarTurno, limpiarConversacion, turnosDeConversacion, type Turno } from "@/lib/servidor/conversaciones";
import { PanelNoAutorizado, verificarPanel } from "@/lib/servidor/panel";
import { ErrorDeEntrada, respuestaError, texto, uuid } from "@/lib/servidor/supabase";

/** `""` o ausente es la conversación global («todos»); si no, tiene que ser un uuid real. */
function departamentoIdOpcional(valor: unknown): string | null {
  if (valor === null || valor === undefined || valor === "") return null;
  return uuid(valor, "departamento_id");
}

export async function GET(peticion: Request) {
  try {
    await verificarPanel(peticion);
    const url = new URL(peticion.url);
    const departamentoId = departamentoIdOpcional(url.searchParams.get("departamento_id"));
    return Response.json({ turnos: await turnosDeConversacion(departamentoId) });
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

    const departamentoId = departamentoIdOpcional(cuerpo.departamento_id);
    const rol = texto(cuerpo.rol, "rol", 20);
    if (rol !== "usuario" && rol !== "asistente") throw new ErrorDeEntrada("rol_invalido");

    const turno: Turno = {
      rol,
      contenido: texto(cuerpo.contenido, "contenido", 20_000),
      ...(typeof cuerpo.cerebro === "string" ? { cerebro: cuerpo.cerebro } : {}),
      ...(typeof cuerpo.modelo === "string" ? { modelo: cuerpo.modelo } : {}),
      ...(cuerpo.propuesta ? { propuesta: cuerpo.propuesta } : {}),
      ...(cuerpo.delegado ? { delegado: cuerpo.delegado } : {}),
    };

    return Response.json({ turnos: await agregarTurno(departamentoId, turno) });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return respuestaError(error);
  }
}

export async function DELETE(peticion: Request) {
  try {
    await verificarPanel(peticion);
    const url = new URL(peticion.url);
    const departamentoId = departamentoIdOpcional(url.searchParams.get("departamento_id"));
    await limpiarConversacion(departamentoId);
    return Response.json({ ok: true });
  } catch (error) {
    if (error instanceof PanelNoAutorizado) {
      return Response.json({ error: "no_autorizado" }, { status: 401 });
    }
    return respuestaError(error);
  }
}
