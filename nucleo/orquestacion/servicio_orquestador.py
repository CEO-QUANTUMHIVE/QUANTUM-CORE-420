"""Frontera de aplicación para trabajos durables.

El servicio no conserva colas en memoria. Delega cada transición atómica a la
base y exige siempre un alcance departamental explícito.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import TYPE_CHECKING, Any, Mapping, Protocol
from uuid import UUID

from nucleo.memoria.constructor_de_contexto import (
    AutoridadContexto,
    ConstructorDeContexto,
    ElementoMemoria,
)

if TYPE_CHECKING:
    from .registro_departamentos import RegistroDeDepartamentos

ORIGENES_DE_RESUMEN = frozenset(
    {"trabajo", "commit", "entrega", "sesion", "documento", "evento"}
)


class RepositorioDeTrabajos(Protocol):
    def crear_trabajo(self, **datos: Any) -> dict[str, Any]: ...

    def reclamar_trabajo(self, **datos: Any) -> dict[str, Any] | None: ...

    def renovar_reserva(self, **datos: Any) -> bool: ...

    def publicar_avance(self, **datos: Any) -> bool: ...

    def completar_trabajo(self, **datos: Any) -> UUID | None: ...

    def crear_objetivo(self, **datos: Any) -> str: ...

    def delegar_a_ceo(self, **datos: Any) -> str: ...

    def registrar_resumen_promovido(self, **datos: Any) -> str: ...


@dataclass(frozen=True)
class SolicitudDeTrabajo:
    objetivo_id: UUID
    departamento_id: UUID
    repositorio_id: UUID | None
    titulo: str
    instruccion_control: dict[str, Any]
    criterios_aceptacion: list[dict[str, Any] | str]
    perfil_ejecucion: str
    alcance: dict[str, Any]
    clave_idempotencia: str
    prioridad: int = 50


@dataclass(frozen=True)
class SolicitudDeObjetivo:
    departamento_id: UUID | str
    actor_usuario_id: UUID | str
    titulo: str
    descripcion: str
    resultado_esperado: str
    clave_idempotencia: str


@dataclass(frozen=True)
class SolicitudDeDelegacion:
    """Delegación de un objetivo al CEO de un departamento.

    No lleva una instrucción escrita a mano: lleva la autoridad del trabajo y
    los recuerdos recuperados. La carga la arma el `ConstructorDeContexto`.
    """

    objetivo_id: UUID | str
    departamento_destino: UUID | str
    actor_usuario_id: UUID | str
    accion: str
    autoridad: AutoridadContexto
    elementos: tuple[ElementoMemoria, ...] = field(default=())


def huella_token(token: str) -> str:
    if len(token) < 32:
        raise ValueError("el token de reserva debe tener al menos 32 caracteres")
    return sha256(token.encode("utf-8")).hexdigest()


def huella_contenido(contenido: Any) -> str:
    canonico = json.dumps(contenido, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonico.encode("utf-8")).hexdigest()


def _a_diccionario(carga: Mapping[str, object]) -> dict[str, Any]:
    """Convierte la carga inmutable del constructor en algo serializable.

    El constructor devuelve `MappingProxyType` anidados para que nadie altere
    el control después de armado. Para transportarlo hace falta un diccionario
    común, pero se copia: el original sigue siendo inmutable.
    """
    return {
        clave: dict(valor) if isinstance(valor, Mapping) else valor
        for clave, valor in carga.items()
    }


class ServicioOrquestador:
    def __init__(
        self,
        repositorio: RepositorioDeTrabajos,
        registro_departamentos: "RegistroDeDepartamentos | None" = None,
        constructor_de_contexto: ConstructorDeContexto | None = None,
    ) -> None:
        self._repositorio = repositorio
        self._registro = registro_departamentos
        self._constructor = constructor_de_contexto or ConstructorDeContexto()

    # ── Objetivos y delegación ────────────────────────────────────────────

    def crear_objetivo(self, solicitud: SolicitudDeObjetivo) -> str:
        if not solicitud.titulo.strip():
            raise ValueError("el objetivo requiere título")
        if not solicitud.resultado_esperado.strip():
            raise ValueError("el objetivo requiere un resultado esperado")
        if len(solicitud.clave_idempotencia) < 8:
            raise ValueError("la clave de idempotencia es demasiado corta")
        return self._repositorio.crear_objetivo(
            actor_usuario_id=solicitud.actor_usuario_id,
            departamento_id=solicitud.departamento_id,
            titulo=solicitud.titulo,
            descripcion=solicitud.descripcion,
            resultado_esperado=solicitud.resultado_esperado,
            clave_idempotencia=solicitud.clave_idempotencia,
        )

    def delegar_a_departamento(self, solicitud: SolicitudDeDelegacion) -> str:
        """Delega un objetivo al CEO de un departamento.

        El contexto se construye; no se pega a mano. El trabajo durable se crea
        antes de avisar al departamento: si el adaptador falla, el trabajo ya
        existe y lo recupera el ciclo de fondo.
        """
        if self._registro is None:
            raise RuntimeError("el registro de departamentos no está configurado")
        if not solicitud.accion.strip():
            raise ValueError("la delegación requiere una acción")

        departamento = str(solicitud.departamento_destino)
        adaptador = self._registro.obtener_adaptador(departamento)
        carga = self._constructor.construir(solicitud.autoridad, solicitud.elementos)

        trabajo_id = self._repositorio.delegar_a_ceo(
            actor_usuario_id=solicitud.actor_usuario_id,
            objetivo_id=solicitud.objetivo_id,
            departamento_destino=solicitud.departamento_destino,
            instruccion=_a_diccionario(carga),
        )
        adaptador.accionar(solicitud.accion, _a_diccionario(carga))
        return trabajo_id

    def promover_resumen(
        self,
        *,
        actor_usuario_id: UUID | str,
        departamento_id: UUID | str,
        repositorio_id: UUID | str,
        titulo: str,
        contenido: str,
        origen_tipo: str,
        origen_id: str,
        evidencia: list[dict[str, Any]],
        clasificacion_confianza: str,
        clasificacion_sensibilidad: str,
        ambito_lectura: str,
    ) -> str:
        if not titulo.strip():
            raise ValueError("el resumen requiere título")
        if not contenido.strip():
            raise ValueError("el resumen requiere contenido")
        if not evidencia:
            raise ValueError("un resumen promovido requiere evidencia")
        if origen_tipo not in ORIGENES_DE_RESUMEN:
            raise ValueError(f"origen desconocido: {origen_tipo}")
        return self._repositorio.registrar_resumen_promovido(
            actor_usuario_id=actor_usuario_id,
            departamento_id=departamento_id,
            repositorio_id=repositorio_id,
            titulo=titulo,
            contenido=contenido,
            origen_tipo=origen_tipo,
            origen_id=origen_id,
            evidencia=evidencia,
            clasificacion_confianza=clasificacion_confianza,
            clasificacion_sensibilidad=clasificacion_sensibilidad,
            ambito_lectura=ambito_lectura,
        )

    def crear_trabajo(self, solicitud: SolicitudDeTrabajo) -> dict[str, Any]:
        self._validar_solicitud(solicitud)
        return self._repositorio.crear_trabajo(
            objetivo_id=solicitud.objetivo_id,
            departamento_id=solicitud.departamento_id,
            repositorio_id=solicitud.repositorio_id,
            titulo=solicitud.titulo,
            instruccion_control=solicitud.instruccion_control,
            criterios=solicitud.criterios_aceptacion,
            perfil_ejecucion=solicitud.perfil_ejecucion,
            alcance=solicitud.alcance,
            clave_idempotencia=solicitud.clave_idempotencia,
            prioridad=solicitud.prioridad,
        )

    def reclamar_trabajo(
        self,
        *,
        departamento_id: UUID,
        repositorio_id: UUID,
        agente_id: UUID | None,
        nodo_id: UUID | None,
        token_reserva: str,
    ) -> dict[str, Any] | None:
        if agente_id is None and nodo_id is None:
            raise ValueError("el reclamo requiere agente o nodo")
        return self._repositorio.reclamar_trabajo(
            departamento_id=departamento_id,
            repositorio_id=repositorio_id,
            agente_id=agente_id,
            nodo_id=nodo_id,
            huella_token=huella_token(token_reserva),
        )

    def renovar_reserva(self, trabajo_id: UUID, token_reserva: str) -> bool:
        return self._repositorio.renovar_reserva(
            trabajo_id=trabajo_id, huella_token=huella_token(token_reserva)
        )

    def publicar_avance(
        self, trabajo_id: UUID, token_reserva: str, avance: dict[str, Any]
    ) -> bool:
        return self._repositorio.publicar_avance(
            trabajo_id=trabajo_id,
            huella_token=huella_token(token_reserva),
            avance=avance,
        )

    def completar_trabajo(
        self,
        trabajo_id: UUID,
        token_reserva: str,
        resumen: str,
        evidencias: list[dict[str, Any]],
        resultado: dict[str, Any],
    ) -> UUID | None:
        if not resumen.strip() or not evidencias:
            raise ValueError("la entrega requiere resumen y evidencia")
        return self._repositorio.completar_trabajo(
            trabajo_id=trabajo_id,
            huella_token=huella_token(token_reserva),
            resumen=resumen,
            evidencias=evidencias,
            resultado=resultado,
        )

    @staticmethod
    def _validar_solicitud(solicitud: SolicitudDeTrabajo) -> None:
        if not solicitud.titulo.strip():
            raise ValueError("el trabajo requiere título")
        if not 0 <= solicitud.prioridad <= 100:
            raise ValueError("la prioridad debe estar entre 0 y 100")
        if len(solicitud.clave_idempotencia) < 8:
            raise ValueError("la clave de idempotencia es demasiado corta")
        if "@v" not in solicitud.perfil_ejecucion:
            raise ValueError("el perfil debe ser fijo y versionado")
        if not solicitud.criterios_aceptacion:
            raise ValueError("el trabajo requiere criterios de aceptación")
        campos_prohibidos = {"token", "password", "contrasena", "contraseña", "secreto", "api_key"}
        serializado = json.dumps(solicitud.instruccion_control, ensure_ascii=False).lower()
        if any(f'"{campo}"' in serializado for campo in campos_prohibidos):
            raise ValueError("el control no puede contener secretos")
