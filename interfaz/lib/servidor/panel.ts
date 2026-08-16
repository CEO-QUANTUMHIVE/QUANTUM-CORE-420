import "server-only";

import { huella } from "./supabase";

/**
 * Guardia del panel.
 *
 * Sin `PANEL_TOKEN` en el entorno el panel queda abierto: es el modo de
 * trabajo local, en la máquina de Sergio, sin fricción. **Cualquier
 * despliegue accesible desde internet tiene que definirlo**, o cualquiera que
 * dé con la URL gasta dinero en modelos y delega trabajo en los repositorios.
 *
 * Con `PANEL_TOKEN` definido se entra de dos maneras:
 *
 * - Desde el navegador: la clave se cambia una vez por una cookie de sesión
 *   en `/v1/panel/entrar`. La cookie no lleva la clave sino algo derivado de
 *   ella, así que leerla no sirve para volver a escribirla en otro lado.
 * - Desde un script: `Authorization: Bearer <PANEL_TOKEN>`, que es como
 *   entraban las herramientas antes de que existiera la pantalla de ingreso.
 *
 * Esto **no** es la autenticación real de la Fase 6, que tiene usuarios,
 * sesiones revocables y auditoría por persona. Es una puerta con llave única:
 * suficiente para un panel de una sola persona, insuficiente para más de una.
 */

export class PanelNoAutorizado extends Error {}

export const NOMBRE_COOKIE = "panel_sesion";
// Un año. La idea es escribir la clave una sola vez en el celular y no
// volver a verla: la fricción repetida no agrega seguridad, sólo empuja a
// elegir claves cortas. Si hace falta cortar el acceso, cambiar `PANEL_TOKEN`
// invalida todas las sesiones de una vez.
export const DURACION_SESION = 60 * 60 * 24 * 365;

function claveEsperada(): string {
  // Se lee por corchetes, no por punto, a propósito.
  //
  // El empaquetador reemplaza `process.env.PANEL_TOKEN` por su valor al
  // construir. En el contenedor no hay credenciales durante la construcción
  // —entran recién al desplegar—, así que el layout quedaba con la clave
  // vacía, daba el panel por abierto y no mostraba nunca la pantalla de
  // ingreso, mientras las rutas sí la exigían. Con corchetes no puede
  // reemplazarlo y la lee cuando llega la petición, que es cuando existe.
  return (process.env["PANEL_TOKEN"] ?? "").trim();
}

export function panelEstaAbierto(): boolean {
  return claveEsperada().length === 0;
}

/**
 * Valor que viaja en la cookie: una huella de la clave, no la clave.
 *
 * Si la clave cambia, todas las sesiones abiertas dejan de valer solas.
 */
export async function valorDeSesion(): Promise<string> {
  return await huella(`quantumcore-panel:${claveEsperada()}`);
}

/** Comparación de tiempo constante: no delata la clave por lo que tarda. */
export function iguales(recibido: string, esperado: string): boolean {
  if (recibido.length !== esperado.length) return false;
  let diferencia = 0;
  for (let i = 0; i < esperado.length; i += 1) {
    diferencia |= esperado.charCodeAt(i) ^ recibido.charCodeAt(i);
  }
  return diferencia === 0;
}

export function leerCookie(peticion: Request, nombre: string): string {
  const crudo = peticion.headers.get("cookie");
  if (!crudo) return "";
  for (const parte of crudo.split(";")) {
    const separador = parte.indexOf("=");
    if (separador < 0) continue;
    if (parte.slice(0, separador).trim() === nombre) {
      return decodeURIComponent(parte.slice(separador + 1).trim());
    }
  }
  return "";
}

export async function claveEsCorrecta(clave: unknown): Promise<boolean> {
  const esperada = claveEsperada();
  if (!esperada) return true;
  return typeof clave === "string" && iguales(clave, esperada);
}

export async function verificarPanel(peticion: Request): Promise<void> {
  const esperada = claveEsperada();
  if (!esperada) return;

  const autorizacion = peticion.headers.get("authorization") ?? "";
  if (autorizacion.startsWith("Bearer ") && iguales(autorizacion.slice(7), esperada)) return;

  const sesion = leerCookie(peticion, NOMBRE_COOKIE);
  if (sesion && iguales(sesion, await valorDeSesion())) return;

  throw new PanelNoAutorizado("no_autorizado");
}
