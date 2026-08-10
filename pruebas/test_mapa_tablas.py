import json
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
RUTA_MAPA = RAIZ / "contratos" / "datos" / "mapa_tablas_por_fase.json"

TABLAS_FASE_1 = {
    "configuracion_instancia",
    "departamentos",
    "repositorios",
    "ceos",
    "agentes",
    "nodos",
    "capacidades",
    "conexiones",
    "referencias_credenciales",
    "auditoria",
}

EVENTOS_INICIALES = {
    "objetivo.creado",
    "trabajo.creado",
    "trabajo.reservado",
    "avance.publicado",
    "trabajo.completado",
    "trabajo.fallido",
    "memoria.promovida",
    "aprobacion.resuelta",
}


class MapaTablasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mapa = json.loads(RUTA_MAPA.read_text(encoding="utf-8"))

    def test_fase_1_tiene_las_diez_tablas_aprobadas(self) -> None:
        self.assertEqual(TABLAS_FASE_1, set(self.mapa["fases"]["1"]["tablas"]))

    def test_no_hay_tablas_asignadas_a_dos_fases(self) -> None:
        tablas = [
            tabla
            for fase in self.mapa["fases"].values()
            for tabla in fase["tablas"]
        ]
        self.assertEqual(len(tablas), len(set(tablas)))

    def test_catalogo_inicial_tiene_exactamente_ocho_eventos(self) -> None:
        self.assertEqual(EVENTOS_INICIALES, set(self.mapa["eventos_iniciales"]))

    def test_cada_evento_tiene_entidad_evento_y_transporte(self) -> None:
        tablas = {
            tabla
            for fase in self.mapa["fases"].values()
            for tabla in fase["tablas"]
        }
        for definicion in self.mapa["eventos_iniciales"].values():
            self.assertIn(definicion["tabla_entidad"], tablas)
            self.assertIn(definicion["tabla_evento"], tablas)
            self.assertIn(definicion["tabla_transporte"], tablas)


if __name__ == "__main__":
    unittest.main()
