"use client";

import { useEffect, useState } from "react";

import { PantallaDeIngreso } from "./PantallaDeIngreso";

/**
 * Puerta del panel.
 *
 * Le pregunta al servidor si esta visita ya entró y, si no, tapa el panel con
 * la pantalla de ingreso.
 *
 * Está del lado del navegador y no en el `layout` por una razón concreta: en
 * el contenedor de Cloud Run, un componente de servidor no ve `PANEL_TOKEN`
 * —queda resuelto al construir la imagen, cuando todavía no hay
 * credenciales— y daba el panel por abierto. Las rutas `/v1` sí lo leen bien.
 * Preguntarles a ellas es lo único que funciona igual en local y desplegado.
 *
 * Esto no es la seguridad: es la cortesía de mostrar la puerta. Quien protege
 * es `verificarPanel`, que rechaza toda ruta `/v1` sin cookie. Saltear esta
 * pantalla deja a la vista un panel vacío que no puede leer ni escribir nada.
 */
export function PuertaDelPanel({ children }: { children: React.ReactNode }) {
  // Arranca mostrando el panel a propósito: así el HTML que se sirve es el de
  // siempre y nada depende de que el navegador ejecute algo. Si el servidor
  // dice que falta la clave, se reemplaza.
  const [pideClave, setPideClave] = useState(false);

  useEffect(() => {
    fetch("/v1/panel/entrar")
      .then((r) => r.json())
      .then((d) => setPideClave(Boolean(d.pide_clave) && !d.adentro))
      .catch(() => setPideClave(false));
  }, []);

  return pideClave ? <PantallaDeIngreso /> : <>{children}</>;
}
