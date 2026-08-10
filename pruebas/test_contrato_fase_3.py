import json
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
CASOS = json.loads(
    (RAIZ / "contratos" / "trabajos" / "v1" / "casos_puerta_fase_3.json").read_text(
        encoding="utf-8"
    )
)


def test_contrato_fue_congelado_y_cubre_la_puerta_completa():
    assert CASOS["congelado_antes_de_implementar"] is True
    assert CASOS["version"] == "1.0"
    assert len(CASOS["casos"]) == 10
    assert {caso["id"] for caso in CASOS["casos"]} == {
        f"F3-{numero:02d}" for numero in range(1, 11)
    }


def test_parametros_coinciden_con_el_plan_aprobado():
    parametros = CASOS["parametros"]
    assert parametros["ciclo_fondo_segundos"] == 60
    assert parametros["reserva_segundos"] == 300
    assert parametros["consulta_nodo_segundos"] == 15
    assert parametros["reintentos_minutos"] == [1, 2, 4, 8, 16]
    assert parametros["intentos_maximos"] == 5
    assert parametros["aprobacion_horas"] == 72
