const REPOSITORIO = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/;

/** Obtiene owner/repo del cuerpo firmado que envía GitHub. */
export function identificarRepositorioGitHub(
  carga: Record<string, unknown>,
): string | null {
  const repositorio = carga.repository;
  if (!repositorio || typeof repositorio !== "object" || Array.isArray(repositorio)) {
    return null;
  }
  const nombre = (repositorio as { full_name?: unknown }).full_name;
  if (typeof nombre !== "string" || nombre.length > 200 || !REPOSITORIO.test(nombre)) {
    return null;
  }
  return nombre;
}
