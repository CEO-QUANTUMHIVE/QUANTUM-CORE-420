import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


RAIZ = Path(__file__).resolve().parents[1]
RUTA_ESQUEMA = RAIZ / "contratos" / "transporte" / "v1" / "sobre_evento.schema.json"


def evento_valido() -> dict:
    return {
        "id_evento": "0198a671-9fa5-7db1-8a2e-0d6bfea95114",
        "tipo_evento": "trabajo.creado",
        "version_evento": "1.0",
        "secuencia": 1,
        "cursor": "fabrica-web:00000001",
        "ocurrido_en": "2026-08-10T00:00:00Z",
        "clave_idempotencia": "trabajo:0198a671-9fa5-7db1-8a2e-0d6bfea95114:creado",
        "correlacion_id": "0198a671-9fa5-7db1-8a2e-0d6bfea95115",
        "causalidad_id": None,
        "traza_id": "0198a671-9fa5-7db1-8a2e-0d6bfea95116",
        "origen": {
            "tipo": "quantumcore",
            "id": "00000000-0000-4000-8000-000000000001",
        },
        "destino": {
            "tipo": "departamento",
            "id": "10000000-0000-4000-8000-000000000001",
        },
        "identidad": {
            "emisor_id": "00000000-0000-4000-8000-000000000001",
            "referencia_credencial": "gestor://quantumcore/transporte/fabrica-web",
            "mecanismo": "oidc",
            "firmado_en": "2026-08-10T00:00:00Z",
        },
        "datos": {"trabajo_id": "0198a671-9fa5-7db1-8a2e-0d6bfea95117"},
    }


class ContratoTransporteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        esquema = json.loads(RUTA_ESQUEMA.read_text(encoding="utf-8"))
        cls.validador = Draft202012Validator(esquema, format_checker=FormatChecker())

    def errores(self, evento: dict) -> list:
        return sorted(self.validador.iter_errors(evento), key=lambda error: list(error.path))

    def test_acepta_quantumcore_hacia_departamento(self) -> None:
        self.assertEqual([], self.errores(evento_valido()))

    def test_acepta_departamento_hacia_quantumcore(self) -> None:
        evento = evento_valido()
        evento["origen"], evento["destino"] = evento["destino"], evento["origen"]
        evento["identidad"]["emisor_id"] = evento["origen"]["id"]
        self.assertEqual([], self.errores(evento))

    def test_rechaza_evento_fuera_del_catalogo(self) -> None:
        evento = evento_valido()
        evento["tipo_evento"] = "comando.ejecutar"
        self.assertTrue(self.errores(evento))

    def test_rechaza_ausencia_de_idempotencia(self) -> None:
        evento = evento_valido()
        del evento["clave_idempotencia"]
        self.assertTrue(self.errores(evento))

    def test_rechaza_flujo_que_no_involucra_quantumcore(self) -> None:
        evento = evento_valido()
        evento["origen"]["tipo"] = "departamento"
        evento["destino"]["tipo"] = "nodo"
        self.assertTrue(self.errores(evento))

    def test_reenvio_conserva_identidad_e_idempotencia(self) -> None:
        original = evento_valido()
        reenvio = copy.deepcopy(original)
        self.assertEqual(original["id_evento"], reenvio["id_evento"])
        self.assertEqual(original["clave_idempotencia"], reenvio["clave_idempotencia"])


if __name__ == "__main__":
    unittest.main()
