import "server-only";

/**
 * Guardia del panel interno.
 *
 * Sin `PANEL_TOKEN` en el entorno, el panel queda abierto: es el modo de
 * trabajo local, en la máquina de Sergio, sin fricción.
 *
 * Con `PANEL_TOKEN` definido, cada petición debe traerlo como
 * `Authorization: Bearer <token>`.
 *
 * ANTES DE PUBLICAR ESTO EN INTERNET hay que definir `PANEL_TOKEN`, o
 * reemplazar esta guardia por la autenticación real de la Fase 6. Un panel
 * abierto que gasta dinero en modelos no puede quedar expuesto.
 */

export class PanelNoAutorizado extends Error {}

export function verificarPanel(peticion: Request): void {
  const esperado = (process.env.PANEL_TOKEN ?? "").trim();
  if (!esperado) return;

  const autorizacion = peticion.headers.get("authorization") ?? "";
  const recibido = autorizacion.startsWith("Bearer ") ? autorizacion.slice(7) : "";

  if (recibido.length !== esperado.length) {
    throw new PanelNoAutorizado("no_autorizado");
  }
  let diferencia = 0;
  for (let i = 0; i < esperado.length; i += 1) {
    diferencia |= esperado.charCodeAt(i) ^ recibido.charCodeAt(i);
  }
  if (diferencia !== 0) throw new PanelNoAutorizado("no_autorizado");
}

export function panelEstaAbierto(): boolean {
  return (process.env.PANEL_TOKEN ?? "").trim().length === 0;
}
