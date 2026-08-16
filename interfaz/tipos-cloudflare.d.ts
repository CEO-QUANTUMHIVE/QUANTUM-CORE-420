/**
 * Tipos mínimos del entorno de Cloudflare.
 *
 * `worker/index.ts` y `db/index.ts` vienen de la plantilla de vinext y sólo
 * corren dentro de un Worker. El panel no los importa —el chequeo de tipos
 * los alcanza igual porque están en la carpeta— y `next build`, que es lo que
 * arma el servidor de Cloud Run, no tiene de dónde sacar esos tipos.
 *
 * En vez de traer `@cloudflare/workers-types` entero, que reemplaza los tipos
 * del navegador y rompe los componentes del panel, se declara acá lo justo.
 * El empaquetado real de Cloudflare no usa esto: trae los suyos.
 *
 * Este archivo no lleva `import` ni `export` a propósito: con cualquiera de
 * los dos pasa a ser un módulo y lo de abajo deja de ser global.
 */

declare module "cloudflare:workers" {
  export const env: Record<string, unknown> & { DB?: unknown };
}

type Fetcher = { fetch(peticion: Request): Promise<Response> };
type D1Database = unknown;
