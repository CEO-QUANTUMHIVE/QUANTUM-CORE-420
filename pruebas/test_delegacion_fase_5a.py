"""Pruebas de la delegación de la Fase 5a.

Criterio central de la puerta: Dominus delega sin copiar y pegar contexto
manual. La carga que recibe el departamento la arma el ConstructorDeContexto
de la Fase 2, que separa el control inmutable del contenido no confiable.
"""

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from nucleo.memoria.constructor_de_contexto import AutoridadContexto, ElementoMemoria
from nucleo.orquestacion.registro_departamentos import (
    DepartamentoNoRegistrado,
    RegistroDeDepartamentos,
)
from nucleo.orquestacion.servicio_orquestador import (
    ServicioOrquestador,
    SolicitudDeDelegacion,
    SolicitudDeObjetivo,
)
from pruebas.test_adaptador_departamento import AdaptadorFalso
from pruebas.test_registro_departamentos import RepositorioFalso, WEB, fila

REPOSITORIO = "33333333-3333-4333-8333-333333333333"


class RepoDelegacion:
    def __init__(self):
        self.objetivos: list[dict] = []
        self.delegaciones: list[dict] = []
        self.resumenes: list[dict] = []

    def crear_trabajo(self, **datos):
        return {"id": str(uuid4()), **datos}

    def reclamar_trabajo(self, **datos):
        return None

    def renovar_reserva(self, **datos):
        return True

    def publicar_avance(self, **datos):
        return True

    def completar_trabajo(self, **datos):
        return uuid4()

    def crear_objetivo(self, **datos) -> str:
        identificador = str(uuid4())
        self.objetivos.append({"id": identificador, **datos})
        return identificador

    def delegar_a_ceo(self, **datos) -> str:
        identificador = str(uuid4())
        self.delegaciones.append({"id": identificador, **datos})
        return identificador

    def registrar_resumen_promovido(self, **datos) -> str:
        identificador = str(uuid4())
        self.resumenes.append({"id": identificador, **datos})
        return identificador


def autoridad():
    return AutoridadContexto(
        departamento_id=WEB,
        repositorio_id=REPOSITORIO,
        permisos=("leer_repositorio", "escribir_rama"),
        herramientas=("git", "pruebas"),
    )


def elemento(texto="La página usa el sistema de diseño interno.", **cambios):
    datos = {
        "id": str(uuid4()),
        "tipo": "resumen_departamento",
        "departamento_id": WEB,
        "repositorio_id": REPOSITORIO,
        "titulo": "Convenciones vigentes",
        "contenido": texto,
        "estado": "promovido",
        "clasificacion_confianza": "validada_departamento",
        "clasificacion_sensibilidad": "interna",
        "ambito_lectura": "interno_departamento",
        "origen_tipo": "entrega",
        "origen_id": "entrega-1",
    }
    datos.update(cambios)
    return ElementoMemoria(**datos)


def armar(elementos=()):
    repo = RepoDelegacion()
    registro = RegistroDeDepartamentos(RepositorioFalso([fila()]))
    adaptador = AdaptadorFalso(WEB)
    registro.registrar_adaptador(WEB, adaptador)
    servicio = ServicioOrquestador(repo, registro)
    solicitud = SolicitudDeDelegacion(
        objetivo_id=str(uuid4()),
        departamento_destino=WEB,
        actor_usuario_id=str(uuid4()),
        accion="construir_pagina_principal",
        autoridad=autoridad(),
        elementos=tuple(elementos),
    )
    return servicio, repo, adaptador, solicitud


# ── Objetivos ─────────────────────────────────────────────────────────────

def objetivo_valido(**cambios):
    datos = {
        "departamento_id": WEB,
        "actor_usuario_id": str(uuid4()),
        "titulo": "Construir la página principal de Fábrica Web",
        "descripcion": "Página de aterrizaje con la sección de servicios",
        "resultado_esperado": "Página desplegada con pruebas de humo aprobadas",
        "clave_idempotencia": "objetivo-fabrica-web-001",
    }
    datos.update(cambios)
    return SolicitudDeObjetivo(**datos)


def test_crear_objetivo_persiste_en_el_repositorio():
    servicio, repo, _, _ = armar()
    identificador = servicio.crear_objetivo(objetivo_valido())
    assert identificador is not None
    assert repo.objetivos[0]["titulo"].startswith("Construir")


def test_objetivo_sin_titulo_se_rechaza():
    servicio, _, _, _ = armar()
    with pytest.raises(ValueError, match="título"):
        servicio.crear_objetivo(objetivo_valido(titulo="   "))


def test_objetivo_con_clave_de_idempotencia_corta_se_rechaza():
    servicio, _, _, _ = armar()
    with pytest.raises(ValueError, match="idempotencia"):
        servicio.crear_objetivo(objetivo_valido(clave_idempotencia="corta"))


# ── Delegación ────────────────────────────────────────────────────────────

def test_delegar_crea_el_trabajo_y_avisa_al_departamento():
    servicio, repo, adaptador, solicitud = armar([elemento()])
    trabajo_id = servicio.delegar_a_departamento(solicitud)
    assert trabajo_id == repo.delegaciones[0]["id"]
    assert [nombre for nombre, _ in adaptador.llamadas] == ["accionar"]


def test_el_trabajo_durable_se_crea_antes_de_avisar_al_departamento():
    """Si el adaptador falla, el trabajo ya existe y lo recupera el ciclo de fondo."""
    servicio, repo, adaptador, solicitud = armar([elemento()])

    def falla(accion, control):
        raise RuntimeError("departamento caido")

    adaptador.accionar = falla
    with pytest.raises(RuntimeError):
        servicio.delegar_a_departamento(solicitud)
    assert len(repo.delegaciones) == 1


def test_la_carga_separa_control_de_contenido_no_confiable():
    servicio, _, adaptador, solicitud = armar([elemento()])
    servicio.delegar_a_departamento(solicitud)
    _, datos = adaptador.llamadas[-1]
    control = datos["control"]
    assert "control" in control
    assert "contenido_no_confiable" in control
    assert "advertencia" in control
    assert "fuentes" in control


def test_el_control_es_una_estructura_y_no_texto_pegado_a_mano():
    servicio, _, adaptador, solicitud = armar([elemento()])
    servicio.delegar_a_departamento(solicitud)
    control = adaptador.llamadas[-1][1]["control"]["control"]
    assert not isinstance(control, str)
    assert control["departamento_id"] == WEB
    assert control["permisos"] == ("leer_repositorio", "escribir_rama")
    assert control["herramientas"] == ("git", "pruebas")


def test_cada_elemento_recuperado_viaja_marcado_como_no_confiable():
    servicio, _, adaptador, solicitud = armar([elemento(), elemento("Otro recuerdo.")])
    servicio.delegar_a_departamento(solicitud)
    contenido = adaptador.llamadas[-1][1]["control"]["contenido_no_confiable"]
    assert len(contenido) == 2
    assert all(pieza["contenido_no_confiable"] for pieza in contenido)


def test_la_carga_conserva_la_procedencia_de_cada_fuente():
    servicio, _, adaptador, solicitud = armar([elemento()])
    servicio.delegar_a_departamento(solicitud)
    fuentes = adaptador.llamadas[-1][1]["control"]["fuentes"]
    assert fuentes[0]["origen_tipo"] == "entrega"
    assert fuentes[0]["departamento_id"] == WEB


def test_un_recuerdo_de_otro_departamento_no_entra_en_la_carga():
    ajeno = elemento("Secreto de Motor de Voz.", departamento_id=str(uuid4()))
    servicio, _, adaptador, solicitud = armar([ajeno])
    servicio.delegar_a_departamento(solicitud)
    assert adaptador.llamadas[-1][1]["control"]["contenido_no_confiable"] == ()


def test_delegar_sin_adaptador_registrado_propaga_el_error():
    repo = RepoDelegacion()
    registro = RegistroDeDepartamentos(RepositorioFalso([fila()]))
    servicio = ServicioOrquestador(repo, registro)
    solicitud = SolicitudDeDelegacion(
        objetivo_id=str(uuid4()),
        departamento_destino=WEB,
        actor_usuario_id=str(uuid4()),
        accion="construir_pagina_principal",
        autoridad=autoridad(),
        elementos=(),
    )
    with pytest.raises(DepartamentoNoRegistrado):
        servicio.delegar_a_departamento(solicitud)


def test_delegar_sin_registro_configurado_lanza():
    servicio = ServicioOrquestador(RepoDelegacion())
    solicitud = SolicitudDeDelegacion(
        objetivo_id=str(uuid4()),
        departamento_destino=WEB,
        actor_usuario_id=str(uuid4()),
        accion="construir_pagina_principal",
        autoridad=autoridad(),
        elementos=(),
    )
    with pytest.raises(RuntimeError, match="registro"):
        servicio.delegar_a_departamento(solicitud)


# ── Promoción de resumen ──────────────────────────────────────────────────

def promover(servicio, **cambios):
    datos = {
        "actor_usuario_id": str(uuid4()),
        "departamento_id": WEB,
        "repositorio_id": REPOSITORIO,
        "titulo": "Página principal entregada",
        "contenido": "Se implementó la sección de servicios y pasaron las pruebas.",
        "origen_tipo": "entrega",
        "origen_id": "entrega-1",
        "evidencia": [{"tipo": "rama", "nombre": "codex/pagina-principal"}],
        "clasificacion_confianza": "validada_departamento",
        "clasificacion_sensibilidad": "interna",
        "ambito_lectura": "interno_departamento",
    }
    datos.update(cambios)
    return servicio.promover_resumen(**datos)


def test_promover_resumen_persiste():
    servicio, repo, _, _ = armar()
    assert promover(servicio) is not None
    assert repo.resumenes[0]["origen_tipo"] == "entrega"


def test_promover_sin_evidencia_se_rechaza():
    servicio, _, _, _ = armar()
    with pytest.raises(ValueError, match="evidencia"):
        promover(servicio, evidencia=[])


def test_promover_sin_contenido_se_rechaza():
    servicio, _, _, _ = armar()
    with pytest.raises(ValueError, match="contenido"):
        promover(servicio, contenido="  ")


def test_promover_con_origen_desconocido_se_rechaza():
    servicio, _, _, _ = armar()
    with pytest.raises(ValueError, match="origen"):
        promover(servicio, origen_tipo="inventado")
