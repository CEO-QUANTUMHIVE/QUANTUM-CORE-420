"""Registro de departamentos, responsables y conexiones.

La fuente de verdad es la base: `api_quantumcore.departamentos_conectados`
proyecta cada departamento con su CEO vigente y su conexión declarada. El
registro no guarda esa información en memoria ni la duplica.

Lo único que sí vive en memoria son los adaptadores, porque son objetos de
tiempo de ejecución que no se pueden persistir. Un adaptador siempre se asocia
a un departamento que ya existe en la base.

El estado del departamento y de su conexión se revalida en cada entrega del
adaptador, no sólo al registrarlo: una revocación debe hacer efecto antes del
paso siguiente del trabajo en curso (§17.6 del plan maestro).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .adaptador_departamento import AdaptadorDeDepartamento

ESTADO_DEPARTAMENTO_OPERATIVO = "activo"
ESTADOS_CONEXION_UTILIZABLES = frozenset({"saludable", "degradado"})


class DepartamentoDesconocido(KeyError):
    """El departamento no existe en el plano de control."""


class DepartamentoNoRegistrado(KeyError):
    """El departamento existe pero no tiene un adaptador registrado."""


class DepartamentoDuplicado(ValueError):
    """Ya hay un adaptador registrado para ese departamento."""


class DepartamentoNoDisponible(RuntimeError):
    """El departamento o su conexión no admiten trabajo en este momento."""


class RepositorioDeDepartamentos(Protocol):
    def listar_departamentos_conectados(self) -> list[dict[str, Any]]: ...


@dataclass(frozen=True, slots=True)
class DepartamentoRegistrado:
    departamento_id: str
    codigo: str
    nombre: str
    estado: str
    ceo_agente_id: str | None
    conexion_codigo: str | None
    conexion_transporte: str | None
    conexion_estado: str | None

    @property
    def esta_operativo(self) -> bool:
        return (
            self.estado == ESTADO_DEPARTAMENTO_OPERATIVO
            and self.conexion_estado in ESTADOS_CONEXION_UTILIZABLES
        )


class RegistroDeDepartamentos:
    def __init__(self, repositorio: RepositorioDeDepartamentos) -> None:
        self._repositorio = repositorio
        self._adaptadores: dict[str, AdaptadorDeDepartamento] = {}

    # ── Lectura del plano de control ──────────────────────────────────────

    def listar(self) -> list[DepartamentoRegistrado]:
        return [self._construir(f) for f in self._repositorio.listar_departamentos_conectados()]

    def obtener(self, departamento_id: str) -> DepartamentoRegistrado:
        for departamento in self.listar():
            if departamento.departamento_id == departamento_id:
                return departamento
        raise DepartamentoDesconocido(departamento_id)

    # ── Adaptadores ───────────────────────────────────────────────────────

    def registrar_adaptador(
        self, departamento_id: str, adaptador: AdaptadorDeDepartamento
    ) -> None:
        if not isinstance(adaptador, AdaptadorDeDepartamento):
            raise TypeError("el adaptador no cumple AdaptadorDeDepartamento")
        if departamento_id in self._adaptadores:
            raise DepartamentoDuplicado(departamento_id)
        self.obtener(departamento_id)
        self._adaptadores[departamento_id] = adaptador

    def obtener_adaptador(self, departamento_id: str) -> AdaptadorDeDepartamento:
        try:
            adaptador = self._adaptadores[departamento_id]
        except KeyError as error:
            raise DepartamentoNoRegistrado(departamento_id) from error

        departamento = self.obtener(departamento_id)
        if not departamento.esta_operativo:
            raise DepartamentoNoDisponible(
                f"{departamento.codigo}: departamento {departamento.estado}, "
                f"conexión {departamento.conexion_estado}"
            )
        return adaptador

    def desregistrar_adaptador(self, departamento_id: str) -> None:
        self._adaptadores.pop(departamento_id, None)

    # ── Interno ───────────────────────────────────────────────────────────

    @staticmethod
    def _construir(datos: dict[str, Any]) -> DepartamentoRegistrado:
        return DepartamentoRegistrado(
            departamento_id=str(datos["departamento_id"]),
            codigo=datos["codigo"],
            nombre=datos["nombre"],
            estado=datos["estado"],
            ceo_agente_id=_texto_o_nulo(datos.get("ceo_agente_id")),
            conexion_codigo=_texto_o_nulo(datos.get("conexion_codigo")),
            conexion_transporte=_texto_o_nulo(datos.get("conexion_transporte")),
            conexion_estado=_texto_o_nulo(datos.get("conexion_estado")),
        )


def _texto_o_nulo(valor: Any) -> str | None:
    return None if valor is None else str(valor)
