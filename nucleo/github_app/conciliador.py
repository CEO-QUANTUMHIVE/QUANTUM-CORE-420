"""Reconciliación periódica entre el estado declarado en la base y GitHub.

El ProcesadorDeFondo llama a reconciliar() cada 15 minutos para:
1. Detectar ramas marcadas como 'divergente' por el cron de Supabase.
2. Comparar el estado real en GitHub con el SHA registrado.
3. Actualizar la base con el estado y SHA actuales.
4. Registrar commits y verificaciones faltantes.

Un webhook perdido queda corregido en el siguiente ciclo (< 15 min).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .cliente import ClienteGitHub, ErrorGitHub


@dataclass
class ResultadoConciliacion:
    ramas_revisadas: int = 0
    ramas_actualizadas: int = 0
    commits_registrados: int = 0
    verificaciones_actualizadas: int = 0
    errores: list[str] = None

    def __post_init__(self) -> None:
        if self.errores is None:
            self.errores = []


class ConciliadorDeRamas:
    """Reconcilia el estado de ramas divergentes contra GitHub."""

    def __init__(
        self,
        cliente: ClienteGitHub,
        repositorio_db: Any,
    ) -> None:
        """
        Args:
            cliente: cliente GitHub ya autenticado con token de instalación.
            repositorio_db: objeto con acceso a la DB para leer y actualizar
                ramas, commits y verificaciones.
        """
        self._cliente = cliente
        self._repo_db = repositorio_db

    def reconciliar(self, ramas_divergentes: list[dict]) -> ResultadoConciliacion:
        """Procesa la lista de ramas marcadas como divergentes.

        Para cada rama:
        1. Consulta GitHub por el SHA actual.
        2. Si el SHA cambió, actualiza la rama y registra el commit.
        3. Obtiene los check-runs del nuevo SHA.
        4. Actualiza las verificaciones en la base.

        Args:
            ramas_divergentes: lista de dicts con al menos {'id', 'nombre',
                'sha_cabeza', 'repositorio_id', 'departamento_id'}.

        Returns:
            ResultadoConciliacion con contadores y errores.
        """
        resultado = ResultadoConciliacion()

        for rama in ramas_divergentes:
            resultado.ramas_revisadas += 1
            nombre = rama["nombre"]
            sha_conocido = rama.get("sha_cabeza")

            try:
                datos_rama = self._cliente.obtener_rama(nombre)
            except ErrorGitHub as exc:
                resultado.errores.append(f"rama '{nombre}': {exc}")
                continue

            sha_real = datos_rama.get("commit", {}).get("sha", "")
            if not sha_real or sha_real == sha_conocido:
                continue

            resultado.ramas_actualizadas += 1

            # Registrar commit si es nuevo
            datos_commit = datos_rama.get("commit", {})
            commit_registrado = self._repo_db.registrar_commit(
                repositorio_id=rama["repositorio_id"],
                departamento_id=rama["departamento_id"],
                sha=sha_real,
                mensaje=datos_commit.get("commit", {}).get("message", "")[:10000],
                autor=datos_commit.get("commit", {}).get("author", {}).get("name", "desconocido")[:300],
                fecha_commit=datos_commit.get("commit", {}).get("author", {}).get("date"),
                rama_id=rama["id"],
                trabajo_id=rama.get("trabajo_id"),
            )
            if commit_registrado:
                resultado.commits_registrados += 1

            # Actualizar SHA en la rama
            self._repo_db.actualizar_rama_sha(rama["id"], sha_real)

            # Sincronizar check-runs
            try:
                check_runs = self._cliente.listar_check_runs(sha_real)
            except ErrorGitHub as exc:
                resultado.errores.append(f"check-runs '{nombre}': {exc}")
                continue

            commit_id = self._repo_db.obtener_commit_id(
                rama["repositorio_id"], sha_real
            )
            if commit_id:
                for cr in check_runs:
                    self._repo_db.actualizar_verificacion(
                        commit_id=commit_id,
                        repositorio_id=rama["repositorio_id"],
                        departamento_id=rama["departamento_id"],
                        nombre=cr.get("name", "sin_nombre")[:300],
                        estado=_mapear_estado(cr.get("status", "queued")),
                        conclusion=_mapear_conclusion(cr.get("conclusion")),
                    )
                    resultado.verificaciones_actualizadas += 1

        return resultado


def _mapear_estado(estado_github: str) -> str:
    return {
        "queued": "pendiente",
        "in_progress": "en_progreso",
        "completed": "exitoso",
    }.get(estado_github, "pendiente")


def _mapear_conclusion(conclusion_github: str | None) -> str | None:
    if conclusion_github is None:
        return None
    return {
        "success": "exitoso",
        "failure": "fallido",
        "cancelled": "cancelado",
        "skipped": "omitido",
        "neutral": "neutral",
        "action_required": "accion_requerida",
        "timed_out": "fallido",
    }.get(conclusion_github, "fallido")
