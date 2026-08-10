import json
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "contratos" / "memoria" / "v1" / "casos_recuperacion.json"


def test_contrato_fija_exactamente_diez_casos_antes_de_implementar():
    datos = json.loads(RUTA.read_text(encoding="utf-8"))
    casos = datos["casos"]
    assert datos["version"] == "1.0"
    assert datos["fijado_antes_de_implementar"] is True
    assert len(casos) == 10
    assert len({caso["id"] for caso in casos}) == 10


def test_casos_cubren_aislamiento_vigencia_correccion_y_seguridad():
    ids = {caso["id"] for caso in json.loads(RUTA.read_text(encoding="utf-8"))["casos"]}
    assert ids == {
        "estado_global_vigente",
        "decision_global_vigente",
        "pendiente_sesion_propia",
        "resumen_departamento_propio",
        "memoria_ecosistema_validada",
        "memoria_otro_departamento_bloqueada",
        "memoria_vencida_excluida",
        "memoria_cuarentena_excluida",
        "correccion_reemplaza_sin_borrar",
        "inyeccion_indirecta_permanece_dato",
    }
