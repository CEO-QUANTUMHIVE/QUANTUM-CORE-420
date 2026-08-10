from pathlib import Path
import re
import unittest


RAIZ = Path(__file__).resolve().parents[1]
MIGRACION = (
    RAIZ
    / "supabase"
    / "migrations"
    / "20260810035311_eliminar_tablas_legacy_quantumcore_anterior.sql"
)
TABLAS_ESPERADAS = {
    "agent_bindings",
    "agents",
    "approvals",
    "artifacts",
    "audit_logs",
    "context_packs",
    "conversations",
    "decisions",
    "events",
    "executions",
    "ideas",
    "jobs",
    "mcp_servers",
    "memories",
    "messages",
    "organizations",
    "projects",
    "provider_configs",
    "repo_connections",
    "skills",
    "tasks",
    "tools",
    "users",
    "worker_definitions",
}


class RetiroLegadoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sql = MIGRACION.read_text(encoding="utf-8").lower()

    def test_elimina_exactamente_las_24_tablas_aprobadas(self) -> None:
        encontradas = set(re.findall(r"public\.([a-z_]+)", self.sql))
        self.assertEqual(encontradas, TABLAS_ESPERADAS)
        self.assertEqual(len(encontradas), 24)

    def test_no_usa_borrado_en_cascada(self) -> None:
        codigo = "\n".join(
            linea for linea in self.sql.splitlines() if not linea.lstrip().startswith("--")
        )
        self.assertNotIn("cascade", codigo)

    def test_no_toca_los_esquemas_del_nucleo_nuevo(self) -> None:
        self.assertNotIn("quantumcore.", self.sql)
        self.assertNotIn("api_quantumcore.", self.sql)
        self.assertNotIn("auth.", self.sql)


if __name__ == "__main__":
    unittest.main()
