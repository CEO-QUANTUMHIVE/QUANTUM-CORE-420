/**
 * POST /v1/github/webhook
 *
 * Recibe eventos de GitHub, valida la firma HMAC-SHA256 y los registra
 * en la base de forma idempotente.
 *
 * La firma se verifica ANTES de cualquier llamada a la DB.
 * Un webhook inválido devuelve 401 sin tocar el estado.
 * Un webhook duplicado devuelve 200 {duplicado: true} sin efecto adicional.
 *
 * Encabezados esperados:
 *   X-Hub-Signature-256: sha256=<hex>
 *   X-GitHub-Event: push | pull_request | check_run | …
 *   X-GitHub-Delivery: <uuid>
 *
 * El repositorio se resuelve desde `repository.full_name` del cuerpo firmado.
 * GitHub no envía sesión Supabase ni encabezados privados de QuantumCore: la
 * firma HMAC es la identidad de la App para esta única ruta.
 */

import "server-only";
import { identificarRepositorioGitHub } from "@/lib/servidor/evento-github";
import { respuestaError, rpc } from "@/lib/servidor/supabase";

const GITHUB_APP_WEBHOOK_SECRET = process.env.GITHUB_APP_WEBHOOK_SECRET ?? "";

async function verificarFirmaHmac(
  cuerpoBytes: ArrayBuffer,
  encabezadoFirma: string | null,
): Promise<void> {
  if (!GITHUB_APP_WEBHOOK_SECRET) {
    throw new Error("GITHUB_APP_WEBHOOK_SECRET_no_configurado");
  }
  if (!encabezadoFirma?.startsWith("sha256=")) {
    throw new ErrorFirmaInvalida("encabezado_firma_ausente_o_invalido");
  }

  const firmaRecibida = encabezadoFirma.slice(7);
  const clave = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(GITHUB_APP_WEBHOOK_SECRET),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const firma = await crypto.subtle.sign("HMAC", clave, cuerpoBytes);
  const firmaHex = Array.from(new Uint8Array(firma))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");

  if (!timingSafeEqual(firmaHex, firmaRecibida)) {
    throw new ErrorFirmaInvalida("firma_no_coincide");
  }
}

/** Comparación en tiempo constante para strings hexadecimales. */
function timingSafeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

class ErrorFirmaInvalida extends Error {}

export async function POST(peticion: Request) {
  try {
    // 1. Leer cuerpo crudo UNA SOLA VEZ para la validación HMAC
    const cuerpoBytes = await peticion.arrayBuffer();

    // 2. Validar firma antes de cualquier otra operación
    const encabezadoFirma = peticion.headers.get("x-hub-signature-256");
    await verificarFirmaHmac(cuerpoBytes, encabezadoFirma);

    // 3. Leer encabezados del evento
    const deliveryId = peticion.headers.get("x-github-delivery") ?? "";
    const tipoEvento = peticion.headers.get("x-github-event") ?? "";

    if (!deliveryId || !tipoEvento) {
      return Response.json({ error: "encabezados_github_faltantes" }, { status: 400 });
    }

    // 4. Parsear el cuerpo como JSON
    const texto = new TextDecoder().decode(cuerpoBytes);
    let carga: Record<string, unknown>;
    try {
      const parsed: unknown = JSON.parse(texto);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        return Response.json({ error: "cuerpo_invalido" }, { status: 400 });
      }
      carga = parsed as Record<string, unknown>;
    } catch {
      return Response.json({ error: "cuerpo_invalido" }, { status: 400 });
    }

    // 5. Resolver el repositorio desde el mismo cuerpo que cubre la firma.
    const repositorio = identificarRepositorioGitHub(carga);
    if (!repositorio) {
      return Response.json({ error: "repositorio_github_invalido" }, { status: 400 });
    }

    const accion = typeof carga.action === "string" ? carga.action : null;

    // 6. Registrar evento y reflejar pushes/PR en Memoria.
    const resultado = await rpc<Record<string, unknown>>("github_webhook_de_app", {
      p_repositorio_identificador: repositorio,
      p_delivery_id: deliveryId,
      p_tipo_evento: tipoEvento,
      p_accion: accion,
      p_carga: carga,
    });

    return Response.json(resultado);
  } catch (error) {
    if (error instanceof ErrorFirmaInvalida) {
      return Response.json({ error: "firma_invalida" }, { status: 401 });
    }
    return respuestaError(error);
  }
}
