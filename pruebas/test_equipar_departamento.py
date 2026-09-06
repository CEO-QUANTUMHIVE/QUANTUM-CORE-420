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
