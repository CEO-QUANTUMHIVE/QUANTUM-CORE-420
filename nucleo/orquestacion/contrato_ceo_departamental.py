"""Contrato reusable para que cada repositorio opere como departamento autónomo.

El CEO departamental no es un worker ni un proveedor. Es el plano de control
local: descompone, ordena, delega, valida y eleva hechos. Los proveedores y
agentes son recursos reemplazables elegidos por capacidad, salud y costo.

Este módulo conserva sólo reglas y estructuras portables. El estado interno
pertenece a la base del departamento; QuantumCore recibe eventos, métricas y
resúmenes promovidos, no una copia de todo el detalle.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


VERSION_CONTRATO_CEO = 1
TIPOS_DE_TRABAJO = frozenset({"liviano", "pesado", "pruebas", "operacion"})
TIPOS_DE_HECHO = frozenset(
    {
        "cliente",
        "ingesta",
        "proceso",
        "trabajo",
        "despliegue",
        "incidente",
        "costo",
        "seguridad",
        "decision",
    }
)
DESTINOS_DE_ESCALADO = frozenset({"local", "dominus", "sergio"})


class ErrorDeContratoDepartamental(ValueError):
    """El plan o informe no respeta los límites del CEO departamental."""


def _texto(valor: str, nombre: str) -> str:
    limpio = str(valor).strip()
    if not limpio:
        raise ErrorDeContratoDepartamental(f"{nombre} no puede quedar vacío")
    return limpio


def _alcances_se_superponen(izquierdo: str, derecho: str) -> bool:
    """Compara rutas lógicas sin depender del sistema operativo del worker."""
    a = izquierdo.strip().replace("\\", "/").strip("/") or "."
    b = derecho.strip().replace("\\", "/").strip("/") or "."
    if a in {".", "*"} or b in {".", "*"}:
        return True
    return a == b or a.startswith(f"{b}/") or b.startswith(f"{a}/")


@dataclass(frozen=True)
class TrabajoInternoPlanificado:
    codigo: str
    titulo: str
    objetivo: str
    resultado_esperado: str
    alcances: tuple[str, ...]
    criterios_aceptacion: tuple[str, ...]
    tipo: str = "liviano"
    depende_de: tuple[str, ...] = ()
    prioridad: int = 50
    presupuesto_usd: float | None = None

    def validar(self) -> None:
        _texto(self.codigo, "el código del trabajo")
        _texto(self.titulo, "el título del trabajo")
        _texto(self.objetivo, "el objetivo del trabajo")
        _texto(self.resultado_esperado, "el resultado esperado")
        if self.tipo not in TIPOS_DE_TRABAJO:
            raise ErrorDeContratoDepartamental(
                f"tipo de trabajo desconocido «{self.tipo}»"
            )
        if not self.alcances or any(not str(ruta).strip() for ruta in self.alcances):
            raise ErrorDeContratoDepartamental(
                f"el trabajo «{self.codigo}» necesita un alcance explícito"
            )
        if not self.criterios_aceptacion or any(
            not str(criterio).strip() for criterio in self.criterios_aceptacion
        ):
            raise ErrorDeContratoDepartamental(
                f"el trabajo «{self.codigo}» necesita criterios de aceptación"
            )
        if not 0 <= self.prioridad <= 100:
            raise ErrorDeContratoDepartamental("la prioridad debe estar entre 0 y 100")
        if self.presupuesto_usd is not None and self.presupuesto_usd < 0:
            raise ErrorDeContratoDepartamental("el presupuesto no puede ser negativo")


@dataclass(frozen=True)
class PlanDepartamental:
    departamento: str
    objetivo: str
    resultado_esperado: str
    trabajos: tuple[TrabajoInternoPlanificado, ...]
    version_contrato: int = VERSION_CONTRATO_CEO

    def validar(self) -> None:
        _texto(self.departamento, "el departamento")
        _texto(self.objetivo, "el objetivo departamental")
        _texto(self.resultado_esperado, "el resultado departamental esperado")
        if self.version_contrato != VERSION_CONTRATO_CEO:
            raise ErrorDeContratoDepartamental(
                f"versión de contrato no soportada: {self.version_contrato}"
            )
        if not self.trabajos:
            raise ErrorDeContratoDepartamental("el plan necesita al menos un trabajo")

        por_codigo: dict[str, TrabajoInternoPlanificado] = {}
        for trabajo in self.trabajos:
            trabajo.validar()
            if trabajo.codigo in por_codigo:
                raise ErrorDeContratoDepartamental(
                    f"el código «{trabajo.codigo}» está repetido"
                )
            por_codigo[trabajo.codigo] = trabajo

        for trabajo in self.trabajos:
            for requisito in trabajo.depende_de:
                if requisito == trabajo.codigo:
                    raise ErrorDeContratoDepartamental(
                        f"«{trabajo.codigo}» no puede depender de sí mismo"
                    )
                if requisito not in por_codigo:
                    raise ErrorDeContratoDepartamental(
                        f"«{trabajo.codigo}» depende de «{requisito}», que no existe"
                    )

        # Calcular los frentes detecta ciclos y, después, permite impedir que
        # dos workers paralelos reciban el mismo árbol de archivos.
        for frente in self.frentes_paralelos(_ya_validado=True):
            for posicion, izquierdo in enumerate(frente):
                for derecho in frente[posicion + 1 :]:
                    if any(
                        _alcances_se_superponen(a, b)
                        for a in izquierdo.alcances
                        for b in derecho.alcances
                    ):
                        raise ErrorDeContratoDepartamental(
                            "trabajos paralelos con alcance superpuesto: "
                            f"«{izquierdo.codigo}» y «{derecho.codigo}»"
                        )

    def frentes_paralelos(
        self, *, _ya_validado: bool = False
    ) -> tuple[tuple[TrabajoInternoPlanificado, ...], ...]:
        """Devuelve tandas ejecutables; no fija una cantidad de workers."""
        if not _ya_validado:
            # Valida campos básicos sin volver a entrar por esta misma función.
            for trabajo in self.trabajos:
                trabajo.validar()

        pendientes = {trabajo.codigo: trabajo for trabajo in self.trabajos}
        completados: set[str] = set()
        frentes: list[tuple[TrabajoInternoPlanificado, ...]] = []

        while pendientes:
            frente = tuple(
                trabajo
                for trabajo in self.trabajos
                if trabajo.codigo in pendientes
                and set(trabajo.depende_de).issubset(completados)
            )
            if not frente:
                ciclo = ", ".join(sorted(pendientes))
                raise ErrorDeContratoDepartamental(
                    f"el plan contiene un ciclo de dependencias: {ciclo}"
                )
            frentes.append(frente)
            completados.update(trabajo.codigo for trabajo in frente)
            for trabajo in frente:
                pendientes.pop(trabajo.codigo)

        return tuple(frentes)


@dataclass(frozen=True)
class InformeDepartamental:
    departamento: str
    tipo: str
    resumen: str
    estado: str
    evidencia: tuple[Mapping[str, Any], ...]
    destino_escalado: str = "local"
    metricas: Mapping[str, int | float] = field(default_factory=dict)
    correlacion_id: str | None = None
    version_contrato: int = VERSION_CONTRATO_CEO

    def validar(self) -> None:
        _texto(self.departamento, "el departamento")
        _texto(self.resumen, "el resumen del informe")
        _texto(self.estado, "el estado del informe")
        if self.tipo not in TIPOS_DE_HECHO:
            raise ErrorDeContratoDepartamental(f"tipo de hecho desconocido «{self.tipo}»")
        if self.destino_escalado not in DESTINOS_DE_ESCALADO:
            raise ErrorDeContratoDepartamental(
                f"destino de escalado desconocido «{self.destino_escalado}»"
            )
        if self.destino_escalado != "local" and not self.evidencia:
            raise ErrorDeContratoDepartamental(
                "un informe elevado a Dominus o Sergio necesita evidencia"
            )
        if any(valor < 0 for valor in self.metricas.values()):
            raise ErrorDeContratoDepartamental("las métricas no pueden ser negativas")


def crear_manifiesto_departamental(
    *, codigo: str, nombre: str, repositorio: str | None, prefijo_rama: str | None
) -> dict[str, Any]:
    """Crea la configuración portable del CEO, sin credenciales ni proveedor fijo."""
    return {
        "version_contrato": VERSION_CONTRATO_CEO,
        "departamento": {
            "codigo": _texto(codigo, "el código del departamento"),
            "nombre": _texto(nombre, "el nombre del departamento"),
            "repositorio": repositorio,
            "prefijo_rama": prefijo_rama,
        },
        "ceo": {
            "rol": "orquestador_departamental",
            "autoridad": "solo_departamento",
            "escala_a": "dominus",
            "implementa_directamente": False,
        },
        "plano_local": {
            "memoria_proyectada": "MEMORIA.md",
            "grafo": "graphify-out",
            "base": "base_departamental",
            "tablas_requeridas": [
                "sesiones",
                "planes",
                "trabajos_internos",
                "dependencias_trabajo",
                "entregas",
                "memorias",
                "decisiones",
                "hechos_operativos",
                "ejecuciones_proceso",
                "ingestas",
                "informes",
                "eventos_salida",
                "eventos_entrada",
            ],
        },
        "enrutamiento": {
            "estrategia": "capacidad_costo_salud",
            "pool_elastico": True,
            "minimo_workers": 0,
            "maximo_workers": None,
            "proveedores_son_workers_reemplazables": True,
            "tipos_trabajo": sorted(TIPOS_DE_TRABAJO),
        },
        "informes": {
            "hechos_controlados": sorted(TIPOS_DE_HECHO),
            "detalle_permanece_local": True,
            "elevar": [
                "bloqueos",
                "riesgos",
                "decisiones_interdepartamentales",
                "hitos_verificados",
                "incidentes_relevantes",
                "metricas_agregadas",
            ],
        },
    }
