import "server-only";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

type Usuario = { id?: unknown };

export class ErrorDeEntrada extends Error {}
export class ErrorDePermiso extends Error {}

function configuracion() {
  const url = process.env.SUPABASE_URL;
  const clavePublicable = process.env.SUPABASE_PUBLISHABLE_KEY;
  const claveSecreta = process.env.SUPABASE_SECRET_KEY;
  if (!url || !clavePublicable || !claveSecreta) {
    throw new Error("configuracion_supabase_incompleta");
  }
  return { url: url.replace(/\/$/, ""), clavePublicable, claveSecreta };
}

export function uuid(valor: unknown, campo: string): string {
  if (typeof valor !== "string" || !UUID.test(valor)) {
    throw new ErrorDeEntrada(`${campo}_invalido`);
  }
  return valor;
}

export function texto(valor: unknown, campo: string, maximo = 10_000): string {
  if (typeof valor !== "string" || valor.length < 1 || valor.length > maximo) {
    throw new ErrorDeEntrada(`${campo}_invalido`);
  }
  return valor;
}

export async function cuerpoJson(peticion: Request): Promise<Record<string, unknown>> {
  const longitud = Number(peticion.headers.get("content-length") ?? "0");
  if (longitud > 1_000_000) throw new ErrorDeEntrada("cuerpo_demasiado_grande");
  const valor: unknown = await peticion.json();
  if (!valor || typeof valor !== "object" || Array.isArray(valor)) {
    throw new ErrorDeEntrada("cuerpo_invalido");
  }
  return valor as Record<string, unknown>;
}

export async function autenticar(peticion: Request): Promise<string> {
  const autorizacion = peticion.headers.get("authorization");
  if (!autorizacion?.startsWith("Bearer ")) throw new ErrorDeEntrada("no_autenticado");
  const token = autorizacion.slice(7);
  if (token.length < 20) throw new ErrorDeEntrada("no_autenticado");
  const { url, clavePublicable } = configuracion();
  const respuesta = await fetch(`${url}/auth/v1/user`, {
    headers: { apikey: clavePublicable, authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!respuesta.ok) throw new ErrorDeEntrada("no_autenticado");
  const usuario = (await respuesta.json()) as Usuario;
  return uuid(usuario.id, "usuario");
}

export async function rpc<T>(nombre: string, parametros: Record<string, unknown>): Promise<T> {
  const { url, claveSecreta } = configuracion();
  const respuesta = await fetch(`${url}/rest/v1/rpc/${nombre}`, {
    method: "POST",
    headers: {
      apikey: claveSecreta,
      authorization: `Bearer ${claveSecreta}`,
      "content-type": "application/json",
      accept: "application/json",
    },
    body: JSON.stringify(parametros),
    cache: "no-store",
  });
  if (!respuesta.ok) {
    const detalle = (await respuesta.json().catch(() => null)) as { code?: unknown; message?: unknown } | null;
    const mensaje = typeof detalle?.message === "string" ? detalle.message : "";
    if (
      respuesta.status === 401 || respuesta.status === 403 || detalle?.code === "42501" ||
      mensaje.startsWith("capacidad ") || mensaje.includes("permission denied")
    ) {
      throw new ErrorDePermiso("no_autorizado");
    }
    throw new Error(`rpc_${nombre}_fallo_${respuesta.status}`);
  }
  return (await respuesta.json()) as T;
}

export async function huella(valor: string): Promise<string> {
  const datos = new TextEncoder().encode(valor);
  const resumen = await crypto.subtle.digest("SHA-256", datos);
  return Array.from(new Uint8Array(resumen), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export function tokenAleatorio(): string {
  const bytes = new Uint8Array(32);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export function respuestaError(error: unknown): Response {
  const mensaje = error && typeof error === "object" && "message" in error
    ? String((error as { message: unknown }).message)
    : "";
  if (error instanceof ErrorDePermiso || mensaje === "no_autorizado") {
    return Response.json({ error: "no_autorizado" }, { status: 403 });
  }
  if (error instanceof ErrorDeEntrada) {
    const estado = error.message === "no_autenticado" ? 401 : 400;
    return Response.json({ error: error.message }, { status: estado });
  }
  return Response.json({ error: "error_interno" }, { status: 500 });
}
