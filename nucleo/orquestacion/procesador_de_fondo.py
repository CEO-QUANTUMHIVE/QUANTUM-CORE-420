"""Despertador del ciclo durable.

No es un demonio residente. Supabase Cron llama la misma función SQL cada
minuto; este adaptador existe para el endpoint autenticado y las pruebas.
"""

from __future__ import annotations

from typing import Any, Protocol


class RepositorioDeFondo(Protocol):
    def procesar_ciclo_fondo(self) -> dict[str, Any]: ...


class ProcesadorDeFondo:
    def __init__(self, repositorio: RepositorioDeFondo) -> None:
        self._repositorio = repositorio

    def ejecutar_un_ciclo(self) -> dict[str, Any]:
        resultado = self._repositorio.procesar_ciclo_fondo()
        claves = {
            "reservas_vencidas",
            "trabajos_recuperados_o_fallidos",
            "aprobaciones_vencidas",
            "trabajos_de_nodos_revocados",
            "eventos_en_cuarentena",
            "procesado_en",
        }
        faltantes = claves.difference(resultado)
        if faltantes:
            raise RuntimeError(f"ciclo incompleto: faltan {sorted(faltantes)}")
        return resultado
