"""Cliente HTTP para la API de GitHub autenticado con token de instalación.

Cada instancia recibe un token de instalación ya obtenido (breve, acotado).
No almacena el token entre llamadas; el llamador decide cuándo renovar.

Escritura permitida solo en ramas con el prefijo autorizado.
Ramas protegidas (main / master) no pueden recibir push directo ni forzado.
"""

from __future__ import annotations

import json
import urllib.request
import urllib.error
from dataclasses import dataclass


RAMAS_PROTEGIDAS_PROHIBIDAS = frozenset({"main", "master"})


class ErrorGitHub(RuntimeError):
    pass


class RamaProtegida(ValueError):
    pass


class PrefijNoAutorizado(ValueError):
    pass


@dataclass(frozen=True)
class ClienteGitHub:
    """Realiza llamadas a la API de GitHub usando el token dado.

    Args:
        token: token de instalación ya obtenido; no se renueva aquí.
        propietario: nombre del propietario del repositorio en GitHub.
        repositorio: nombre del repositorio en GitHub.
        prefijo_rama_autorizado: solo se escribirá en ramas con este prefijo.
    """

    token: str
    propietario: str
    repositorio: str
    prefijo_rama_autorizado: str

    # ── Validación local ─────────────────────────────────────────────────

    def _validar_rama_escritura(self, nombre_rama: str) -> None:
        if nombre_rama in RAMAS_PROTEGIDAS_PROHIBIDAS:
            raise RamaProtegida(f"escritura_directa_prohibida_en_{nombre_rama}")
        if not nombre_rama.startswith(self.prefijo_rama_autorizado):
            raise PrefijNoAutorizado(
                f"rama '{nombre_rama}' no empieza con '{self.prefijo_rama_autorizado}'"
            )

    # ── HTTP ──────────────────────────────────────────────────────────────

    def _pedir(
        self, metodo: str, ruta: str, cuerpo: dict | None = None
    ) -> dict:
        url = f"https://api.github.com/repos/{self.propietario}/{self.repositorio}{ruta}"
        datos = json.dumps(cuerpo).encode() if cuerpo is not None else None

        req = urllib.request.Request(
            url,
            data=datos,
            method=metodo,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                **({"Content-Type": "application/json"} if datos else {}),
            },
        )

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            detalle = exc.read().decode(errors="replace")
            if exc.code in (401, 403):
                raise ErrorGitHub(f"token_no_autorizado_o_vencido: {detalle}") from exc
            raise ErrorGitHub(f"github_api_{exc.code}: {detalle}") from exc
        except Exception as exc:
            raise ErrorGitHub(f"error_red: {exc}") from exc

    # ── Lectura ───────────────────────────────────────────────────────────

    def obtener_rama(self, nombre_rama: str) -> dict:
        """Devuelve el estado actual de la rama desde GitHub."""
        return self._pedir("GET", f"/branches/{nombre_rama}")

    def listar_ramas(self) -> list[dict]:
        """Devuelve todas las ramas del repositorio."""
        resultado = self._pedir("GET", "/branches?per_page=100")
        return resultado if isinstance(resultado, list) else []

    def obtener_commit(self, sha: str) -> dict:
        """Devuelve los metadatos del commit indicado."""
        return self._pedir("GET", f"/commits/{sha}")

    def listar_check_runs(self, sha: str) -> list[dict]:
        """Devuelve los check runs del commit indicado."""
        respuesta = self._pedir("GET", f"/commits/{sha}/check-runs")
        return respuesta.get("check_runs", [])

    # ── Escritura (solo en ramas autorizadas, nunca en main) ─────────────

    def crear_rama(self, nombre_rama: str, sha_base: str) -> dict:
        """Crea una rama nueva desde el SHA indicado.

        Lanza RamaProtegida o PrefijNoAutorizado antes de llamar a GitHub.
        """
        self._validar_rama_escritura(nombre_rama)
        return self._pedir("POST", "/git/refs", {
            "ref": f"refs/heads/{nombre_rama}",
            "sha": sha_base,
        })

    def eliminar_rama(self, nombre_rama: str) -> None:
        """Elimina una rama.

        Prohibido sobre ramas protegidas. No se puede forzar; falla ruidosamente.
        """
        self._validar_rama_escritura(nombre_rama)
        self._pedir("DELETE", f"/git/refs/heads/{nombre_rama}")
