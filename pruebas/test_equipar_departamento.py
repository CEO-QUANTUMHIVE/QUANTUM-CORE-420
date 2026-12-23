import json
from pathlib import Path

from herramientas.equipar_departamento import (
    FIN_BLOQUE_CEO,
    INICIO_BLOQUE_CEO,
    equipar_archivos,
)


def datos():
    return {
        "departamento": {"codigo": "asistente-trader", "nombre": "Quantum Trader"},
        "repositorio": {
            "identificador": "CEO-QUANTUMHIVE/quantum-asistente-trader",
            "prefijo_rama_autorizado": "codex/",
        },
        "federacion": {
            "dominus": "quantumcore",
            "departamentos": [
                {"codigo": "asistente-trader", "nombre": "Quantum Trader", "estado": "activo"},
                {"codigo": "biblioteca-inteligente", "nombre": "Biblioteca", "estado": "activo"},
            ],
            "proveedores": [
                {
                    "codigo": "alibaba", "nombre": "Alibaba", "tipo": "ia",
                    "capacidades": ["conversar", "programar"], "estado": "saludable",
                    "ultima_verificacion_en": "2026-09-09T00:00:00+00:00",
                    "credencial_alias": "alibaba-dashscope", "gestor": "boveda",
                    "estado_credencial": "activa",
                }
            ],
            "referencias_locales": [
                {
                    "proveedor": "azure-vps", "alias": "azure-vps-api",
                    "estado": "configuracion_presente", "requiere_prueba_real": True,
                }
            ],
        },
    }


def test_equipa_un_ceo_fractal_sin_borrar_reglas_propias(tmp_path: Path):
    agentes = tmp_path / "AGENTS.md"
    agentes.write_text("# Reglas propias\n\nNo tocar producción.\n", encoding="utf-8")

    equipar_archivos(tmp_path, "asistente-trader", datos())
    equipar_archivos(tmp_path, "asistente-trader", datos())

    contenido = agentes.read_text(encoding="utf-8")
    assert "No tocar producción." in contenido
    assert contenido.count(INICIO_BLOQUE_CEO) == 1
    assert contenido.count(FIN_BLOQUE_CEO) == 1

    manifiesto = json.loads(
        (tmp_path / ".quantumhive" / "departamento.json").read_text(encoding="utf-8")
    )
    assert manifiesto["departamento"]["codigo"] == "asistente-trader"
    assert manifiesto["ceo"]["rol"] == "orquestador_departamental"
    assert manifiesto["enrutamiento"]["pool_elastico"] is True

    assert (tmp_path / ".quantumhive" / "CONTRATO_CEO.md").is_file()
    assert (tmp_path / ".quantumhive" / "federacion.json").is_file()
    contexto = (tmp_path / "CONTEXTO_QUANTUMHIVE.md").read_text(encoding="utf-8")
    assert "biblioteca-inteligente" in contexto
    assert "alibaba-dashscope" in contexto
    assert "azure-vps-api" in contexto
    assert "DASHSCOPE_API_KEY" not in contexto
    assert "salud vigente: `no_verificada`" in contexto
    assert (tmp_path / ".claude" / "skills" / "ceo-departamental" / "SKILL.md").is_file()
    assert (tmp_path / "herramientas" / "delegar_trabajo.py").is_file()


def test_equipa_la_base_local_y_su_retroceso(tmp_path: Path):
    equipar_archivos(tmp_path, "asistente-trader", datos())

    carpeta = tmp_path / ".quantumhive" / "plantillas"
    migracion = (carpeta / "plano_control_departamental.sql").read_text(encoding="utf-8")
    retroceso = (carpeta / "plano_control_departamental_down.sql").read_text(encoding="utf-8")

    for tabla in (
        "planes",
        "trabajos_internos",
        "memorias",
        "hechos_operativos",
        "ejecuciones_proceso",
        "ingestas",
        "informes",
        "eventos_salida",
    ):
        assert f"quantumdepartamento.{tabla}" in migracion
    for funcion in (
        "registrar_hecho",
        "reclamar_trabajo",
        "renovar_reserva",
        "recuperar_reservas_vencidas",
        "completar_trabajo",
        "publicar_informe",
    ):
        assert f"function quantumdepartamento.{funcion}" in migracion
    assert "for update of trabajo skip locked" in migracion
    assert "clave_idempotencia" in migracion
    assert "drop schema if exists quantumdepartamento cascade" in retroceso


def test_conserva_configuracion_propia_y_agrega_nuevos_minimos(tmp_path: Path):
    carpeta = tmp_path / ".quantumhive"
    carpeta.mkdir()
    (carpeta / "departamento.json").write_text(
        json.dumps(
            {
                "departamento": {"codigo": "asistente-trader"},
                "enrutamiento": {
                    "preferencia_local": "alibaba",
                    "pool_elastico": False,
                    "maximo_workers": 3,
                },
            }
        ),
        encoding="utf-8",
    )

    equipar_archivos(tmp_path, "asistente-trader", datos())

    manifiesto = json.loads((carpeta / "departamento.json").read_text(encoding="utf-8"))
    assert manifiesto["enrutamiento"]["preferencia_local"] == "alibaba"
    assert manifiesto["enrutamiento"]["estrategia"] == "capacidad_costo_salud"
    assert manifiesto["enrutamiento"]["pool_elastico"] is True
    assert manifiesto["enrutamiento"]["maximo_workers"] is None


def test_elige_el_repositorio_del_componente_por_su_identificador():
    import pytest

    from herramientas.equipar_departamento import elegir_repositorio

    datos_con_dos = {
        "repositorio": {"identificador": "CEO-QUANTUMHIVE/BIBLIOTECA-INTELIGENTE"},
        "repositorios": [
            {"identificador": "CEO-QUANTUMHIVE/BIBLIOTECA-INTELIGENTE", "componente": "repositorio"},
            {"identificador": "CEO-QUANTUMHIVE/app-biblioteca-inteligente-", "componente": "app-pwa"},
        ],
    }

    elegido = elegir_repositorio(
        "biblioteca-inteligente", datos_con_dos, "ceo-quantumhive/APP-biblioteca-inteligente-"
    )
    assert elegido["componente"] == "app-pwa"

    sin_identificador = elegir_repositorio("biblioteca-inteligente", datos_con_dos, None)
    assert sin_identificador["identificador"] == "CEO-QUANTUMHIVE/BIBLIOTECA-INTELIGENTE"

    with pytest.raises(SystemExit, match="no está vinculado"):
        elegir_repositorio("biblioteca-inteligente", datos_con_dos, "CEO-QUANTUMHIVE/OTRO")


def test_una_base_sin_componentes_no_equipa_otro_repositorio_con_la_identidad_del_principal():
    import pytest

    from herramientas.equipar_departamento import elegir_repositorio

    datos_viejos = {"repositorio": {"identificador": "CEO-QUANTUMHIVE/BIBLIOTECA-INTELIGENTE"}}

    assert elegir_repositorio(
        "biblioteca-inteligente", datos_viejos, "CEO-QUANTUMHIVE/BIBLIOTECA-INTELIGENTE"
    )["identificador"] == "CEO-QUANTUMHIVE/BIBLIOTECA-INTELIGENTE"
    with pytest.raises(SystemExit):
        elegir_repositorio(
            "biblioteca-inteligente", datos_viejos, "CEO-QUANTUMHIVE/app-biblioteca-inteligente-"
        )
