import pytest

from nucleo.orquestacion.contrato_ceo_departamental import (
    ErrorDeContratoDepartamental,
    InformeDepartamental,
    PlanDepartamental,
    TrabajoInternoPlanificado,
    crear_manifiesto_departamental,
)


def trabajo(codigo: str, alcance: str, *, depende_de: tuple[str, ...] = ()):
    return TrabajoInternoPlanificado(
        codigo=codigo,
        titulo=f"Trabajo {codigo}",
        objetivo=f"Resolver {codigo}",
        resultado_esperado=f"{codigo} verificado",
        alcances=(alcance,),
        criterios_aceptacion=("prueba enfocada aprobada",),
        depende_de=depende_de,
    )


def test_el_plan_crea_frentes_elasticos_segun_dependencias():
    plan = PlanDepartamental(
        departamento="asistente-trader",
        objetivo="Completar el módulo",
        resultado_esperado="Recorrido real aprobado",
        trabajos=(
            trabajo("api", "apps/api"),
            trabajo("escritorio", "apps/desktop"),
            trabajo("integracion", "pruebas/integracion", depende_de=("api", "escritorio")),
        ),
    )

    plan.validar()
    assert [[t.codigo for t in frente] for frente in plan.frentes_paralelos()] == [
        ["api", "escritorio"],
        ["integracion"],
    ]


def test_el_plan_rechaza_un_ciclo_de_dependencias():
    plan = PlanDepartamental(
        departamento="avatares",
        objetivo="Publicar",
        resultado_esperado="Publicación verificada",
        trabajos=(
            trabajo("uno", "src/uno", depende_de=("dos",)),
            trabajo("dos", "src/dos", depende_de=("uno",)),
        ),
    )

    with pytest.raises(ErrorDeContratoDepartamental, match="ciclo"):
        plan.validar()


def test_el_plan_impide_workers_paralelos_sobre_el_mismo_alcance():
    plan = PlanDepartamental(
        departamento="avatares",
        objetivo="Cambiar el catálogo",
        resultado_esperado="Catálogo aprobado",
        trabajos=(
            trabajo("modelo", "src/catalogo"),
            trabajo("vista", "src/catalogo/vista"),
        ),
    )

    with pytest.raises(ErrorDeContratoDepartamental, match="alcance superpuesto"):
        plan.validar()


def test_un_trabajo_dependiente_puede_reutilizar_el_alcance_al_integrar():
    plan = PlanDepartamental(
        departamento="avatares",
        objetivo="Cambiar el catálogo",
        resultado_esperado="Catálogo aprobado",
        trabajos=(
            trabajo("modelo", "src/catalogo"),
            trabajo("integrar", "src/catalogo", depende_de=("modelo",)),
        ),
    )

    plan.validar()


def test_un_informe_elevado_exige_evidencia():
    informe = InformeDepartamental(
        departamento="avatares",
        tipo="incidente",
        resumen="La ingesta se detuvo",
        estado="bloqueado",
        evidencia=(),
        destino_escalado="dominus",
    )

    with pytest.raises(ErrorDeContratoDepartamental, match="evidencia"):
        informe.validar()


def test_el_manifiesto_declara_pool_elastico_y_estado_local():
    manifiesto = crear_manifiesto_departamental(
        codigo="asistente-trader",
        nombre="Quantum Trader",
        repositorio="CEO-QUANTUMHIVE/quantum-asistente-trader",
        prefijo_rama="codex/",
    )

    assert manifiesto["ceo"]["implementa_directamente"] is False
    assert manifiesto["enrutamiento"]["pool_elastico"] is True
    assert manifiesto["enrutamiento"]["maximo_workers"] is None
    assert "ingestas" in manifiesto["plano_local"]["tablas_requeridas"]
    assert "informes" in manifiesto["plano_local"]["tablas_requeridas"]
