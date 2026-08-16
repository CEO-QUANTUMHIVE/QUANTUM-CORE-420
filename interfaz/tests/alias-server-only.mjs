/**
 * Puente para probar los módulos de `lib/servidor/` con `node --test`.
 *
 * Dos cosas que resuelve el empaquetador de Next y Node no:
 *
 * - `server-only` es un centinela, no un paquete instalado. Acá se mapea a un
 *   módulo vacío; su función —fallar si el archivo termina en el navegador—
 *   la sigue cumpliendo la compilación real.
 * - Los imports relativos van sin extensión, como es costumbre en TypeScript.
 *   Node los quiere completos, así que se les prueba `.ts`.
 */
export function resolve(especificador, contexto, siguiente) {
  if (especificador === "server-only") {
    return { url: "data:text/javascript,", shortCircuit: true };
  }
  if (especificador.startsWith(".") && !/\.[cm]?[jt]s$/.test(especificador)) {
    return siguiente(`${especificador}.ts`, contexto);
  }
  return siguiente(especificador, contexto);
}
