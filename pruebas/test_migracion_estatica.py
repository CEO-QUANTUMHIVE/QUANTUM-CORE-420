import re
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
RUTA_MIGRACION = (
    RAIZ
    / "supabase"
    / "migrations"
    / "20260810004202_fase_1_cimiento_plano_control.sql"
)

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


class MigracionEstaticaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sql = RUTA_MIGRACION.read_text(encoding="utf-8")
        cls.sql_normalizado = re.sub(r"\s+", " ", cls.sql.casefold())

    def test_crea_solo_las_diez_tablas_de_la_fase_1(self) -> None:
        encontradas = set(
            re.findall(r"create table quantumcore\.([a-z_]+)\s*\(", self.sql.casefold())
        )
        self.assertEqual(encontradas, TABLAS_FASE_1)

    def test_habilita_y_fuerza_rls_en_todas_las_tablas(self) -> None:
        for tabla in TABLAS_FASE_1:
            with self.subTest(tabla=tabla):
                self.assertIn(
                    f"alter table quantumcore.{tabla} enable row level security",
                    self.sql_normalizado,
                )
                self.assertIn(
                    f"alter table quantumcore.{tabla} force row level security",
                    self.sql_normalizado,
                )

    def test_funciones_de_autorizacion_fijan_search_path(self) -> None:
        for funcion in (
            "es_administrador_global",
            "tiene_acceso_departamento",
            "tiene_rol_departamento",
        ):
            patron = re.compile(
                rf"create or replace function quantumcore\.{funcion}\([^$]+?"
                rf"security definer\s+set search_path = ''",
                re.IGNORECASE | re.DOTALL,
            )
            with self.subTest(funcion=funcion):
                self.assertRegex(self.sql, patron)

    def test_no_expone_escrituras_a_authenticated(self) -> None:
        prohibidos = (
            "grant insert",
            "grant update",
            "grant delete",
            "grant all on all tables in schema quantumcore to authenticated",
        )
        for fragmento in prohibidos:
            with self.subTest(fragmento=fragmento):
                self.assertNotIn(fragmento, self.sql_normalizado)


if __name__ == "__main__":
    unittest.main()
