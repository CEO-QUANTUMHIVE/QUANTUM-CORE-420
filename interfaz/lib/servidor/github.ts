import "server-only";
import { createPrivateKey, createSign } from "node:crypto";

/**
 * Lectura de la GitHub App desde el panel.
 *
 * Sirve para una sola cosa: listar los repositorios donde la App está
 * instalada, así conectar un departamento es elegir de una lista y no copiar
 * un nombre a mano.
 *
 * El token de instalación se pide, se usa y se descarta. Nunca se guarda ni
 * se devuelve al navegador.
 */

// GitHub rechaza con 403 cualquier peticion sin User-Agent.
const AGENTE = "QuantumCore";

export class ErrorDeGitHub extends Error {}

function base64url(datos: Buffer): string {
  return datos.toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function jwtDeLaApp(): string {
  const appId = (process.env.GITHUB_APP_ID ?? "").trim();
  const pem = (process.env.GITHUB_APP_PRIVATE_KEY ?? "").trim().replace(/\\n/g, "\n");
  if (!appId || !pem) {
    throw new ErrorDeGitHub("falta GITHUB_APP_ID o GITHUB_APP_PRIVATE_KEY");
  }

  const ahora = Math.floor(Date.now() / 1000);
  const cabecera = base64url(Buffer.from(JSON.stringify({ alg: "RS256", typ: "JWT" })));
  const carga = base64url(
    Buffer.from(JSON.stringify({ iat: ahora - 60, exp: ahora + 540, iss: appId })),
  );

  const firmador = createSign("RSA-SHA256");
  firmador.update(`${cabecera}.${carga}`);
  firmador.end();
  // createPrivateKey acepta el PKCS#1 que entrega GitHub sin conversión.
  const firma = base64url(firmador.sign(createPrivateKey(pem)));

  return `${cabecera}.${carga}.${firma}`;
}

async function tokenDeInstalacion(instalacionId: string): Promise<string> {
  const respuesta = await fetch(
    `https://api.github.com/app/installations/${encodeURIComponent(instalacionId)}/access_tokens`,
    {
      method: "POST",
      headers: {
        accept: "application/vnd.github+json",
        authorization: `Bearer ${jwtDeLaApp()}`,
        "user-agent": AGENTE,
        "x-github-api-version": "2022-11-28",
      },
      cache: "no-store",
    },
  );
  if (!respuesta.ok) {
    throw new ErrorDeGitHub(`github_${respuesta.status}: ${(await respuesta.text()).slice(0, 300)}`);
  }
  const datos = (await respuesta.json()) as { token?: string };
  if (!datos.token) throw new ErrorDeGitHub("github no devolvió token");
  return datos.token;
}

export type RepositorioGitHub = {
  id: number;
  nombre_completo: string;
  url: string;
  rama_principal: string;
  privado: boolean;
};

export async function listarRepositorios(): Promise<RepositorioGitHub[]> {
  const instalacion = (process.env.GITHUB_APP_INSTALLATION_ID ?? "").trim();
  if (!instalacion) throw new ErrorDeGitHub("falta GITHUB_APP_INSTALLATION_ID");

  const token = await tokenDeInstalacion(instalacion);
  const respuesta = await fetch("https://api.github.com/installation/repositories?per_page=100", {
    headers: {
      accept: "application/vnd.github+json",
      authorization: `Bearer ${token}`,
      "user-agent": AGENTE,
      "x-github-api-version": "2022-11-28",
    },
    cache: "no-store",
  });
  if (!respuesta.ok) {
    throw new ErrorDeGitHub(`github_${respuesta.status}: ${(await respuesta.text()).slice(0, 300)}`);
  }

  const datos = (await respuesta.json()) as {
    repositories?: { id: number; full_name: string; html_url: string; default_branch: string; private: boolean }[];
  };
  return (datos.repositories ?? []).map((r) => ({
    id: r.id,
    nombre_completo: r.full_name,
    url: r.html_url,
    rama_principal: r.default_branch,
    privado: r.private,
  }));
}

export function instalacionConfigurada(): string {
  return (process.env.GITHUB_APP_INSTALLATION_ID ?? "").trim();
}
