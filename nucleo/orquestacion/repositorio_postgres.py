"""Adaptador PostgreSQL del orquestador.

Acepta una fábrica de conexiones para no fijar credenciales ni leer archivos de
entorno dentro del dominio. Cada método llama una transición SQL atómica.
"""

from __future__ import annotations

from contextlib import closing
import json
from typing import Any, Callable
from uuid import UUID


class RepositorioPostgres:
    def __init__(self, abrir_conexion: Callable[[], Any]) -> None:
        self._abrir_conexion = abrir_conexion

    def _uno(self, consulta: str, parametros: tuple[Any, ...]) -> Any:
        with closing(self._abrir_conexion()) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, parametros)
                fila = cursor.fetchone()
            conexion.commit()
        return None if fila is None else fila[0]

    def _todos(self, consulta: str, parametros: tuple[Any, ...]) -> list[Any]:
        with closing(self._abrir_conexion()) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, parametros)
                filas = cursor.fetchall()
            conexion.commit()
        return [fila[0] for fila in filas]

    def crear_trabajo(self, **datos: Any) -> dict[str, Any]:
        fila = self._uno(
            """
            select row_to_json(t) from quantumcore.crear_trabajo(
              %s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s::jsonb,%s,%s
            ) t
            """,
            (
                datos["objetivo_id"], datos["departamento_id"], datos["repositorio_id"],
                datos["titulo"], json.dumps(datos["instruccion_control"]),
                json.dumps(datos["criterios"]), datos["perfil_ejecucion"],
                json.dumps(datos["alcance"]), datos["clave_idempotencia"], datos["prioridad"],
            ),
        )
        if fila is None:
            raise RuntimeError("no se pudo crear el trabajo")
        return fila

    def reclamar_trabajo(self, **datos: Any) -> dict[str, Any] | None:
        return self._uno(
            """
            select row_to_json(t) from quantumcore.reclamar_trabajo(
              %s,%s,%s,%s,%s,interval '5 minutes'
            ) t
            """,
            (
                datos["departamento_id"], datos["repositorio_id"], datos["agente_id"],
                datos["nodo_id"], datos["huella_token"],
            ),
        )

    def renovar_reserva(self, **datos: Any) -> bool:
        return bool(self._uno(
            "select quantumcore.renovar_reserva(%s,%s,interval '5 minutes')",
            (datos["trabajo_id"], datos["huella_token"]),
        ))

    def publicar_avance(self, **datos: Any) -> bool:
        return bool(self._uno(
            "select quantumcore.publicar_avance(%s,%s,%s::jsonb)",
            (datos["trabajo_id"], datos["huella_token"], json.dumps(datos["avance"])),
        ))

    def completar_trabajo(self, **datos: Any) -> UUID | None:
        return self._uno(
            "select quantumcore.completar_trabajo(%s,%s,%s,%s::jsonb,%s::jsonb)",
            (
                datos["trabajo_id"], datos["huella_token"], datos["resumen"],
                json.dumps(datos["evidencias"]), json.dumps(datos["resultado"]),
            ),
        )

    def procesar_ciclo_fondo(self) -> dict[str, Any]:
        return self._uno("select quantumcore.procesar_ciclo_fondo()", ())

    def listar_departamentos_conectados(self) -> list[dict[str, Any]]:
        return self._todos(
            "select row_to_json(d) from api_quantumcore.departamentos_conectados d",
            (),
        )

    def crear_objetivo(self, **datos: Any) -> str:
        objetivo = self._uno(
            "select api_quantumcore.crear_objetivo(%s,%s,%s,%s,%s,%s)",
            (
                datos["actor_usuario_id"], datos["departamento_id"], datos["titulo"],
                datos["descripcion"], datos["resultado_esperado"], datos["clave_idempotencia"],
            ),
        )
        if objetivo is None:
            raise RuntimeError("no se pudo crear el objetivo")
        return str(objetivo)

    def delegar_a_ceo(self, **datos: Any) -> str:
        trabajo = self._uno(
            "select api_quantumcore.delegar_a_ceo(%s,%s,%s,%s::jsonb)",
            (
                datos["actor_usuario_id"], datos["objetivo_id"],
                datos["departamento_destino"], json.dumps(datos["instruccion"]),
            ),
        )
        if trabajo is None:
            raise RuntimeError("no se pudo delegar al CEO departamental")
        return str(trabajo)

    def registrar_resumen_promovido(self, **datos: Any) -> str:
        resumen = self._uno(
            """
            select api_quantumcore.registrar_resumen_promovido(
              %s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s
            )
            """,
            (
                datos["actor_usuario_id"], datos["departamento_id"], datos["repositorio_id"],
                datos["titulo"], datos["contenido"], datos["origen_tipo"], datos["origen_id"],
                json.dumps(datos["evidencia"]), datos["clasificacion_confianza"],
                datos["clasificacion_sensibilidad"], datos["ambito_lectura"],
            ),
        )
        if resumen is None:
            raise RuntimeError("no se pudo promover el resumen")
        return str(resumen)
