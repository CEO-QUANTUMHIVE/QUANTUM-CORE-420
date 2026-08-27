"""Orquestación durable de QuantumCore."""

from .adaptador_agente_ssh import AdaptadorAgenteSSH
from .adaptador_claude_code import AdaptadorClaudeCode
from .adaptador_departamento import AdaptadorDeDepartamento
from .adaptador_fabrica_de_agentes import AdaptadorFabricaDeAgentes
from .adaptador_harness import AdaptadorHarness
from .adaptador_opencode import AdaptadorOpenCode
from .procesador_de_fondo import ProcesadorDeFondo
from .registro_departamentos import RegistroDeDepartamentos
from .servidor_ceo import crear_servidor
from .servicio_orquestador import (
    ServicioOrquestador,
    SolicitudDeDelegacion,
    SolicitudDeObjetivo,
    SolicitudDeTrabajo,
)

__all__ = [
    "AdaptadorAgenteSSH",
    "AdaptadorClaudeCode",
    "AdaptadorDeDepartamento",
    "AdaptadorFabricaDeAgentes",
    "AdaptadorHarness",
    "AdaptadorOpenCode",
    "ProcesadorDeFondo",
    "RegistroDeDepartamentos",
    "crear_servidor",
    "ServicioOrquestador",
    "SolicitudDeDelegacion",
    "SolicitudDeObjetivo",
    "SolicitudDeTrabajo",
]
