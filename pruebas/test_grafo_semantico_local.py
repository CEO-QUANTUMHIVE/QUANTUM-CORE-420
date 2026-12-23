import json
import tempfile
import unittest
from pathlib import Path
import sys


RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROYECTO / "herramientas"))

from generar_grafo_semantico_local import ejecutar  # noqa: E402


class GrafoSemanticoLocalTest(unittest.TestCase):
    def crear_repositorio(self, carpeta: Path) -> None:
        (carpeta / "README.md").write_text(
            """# QuantumCore

QuantumCore coordina la memoria global y el bus de eventos de QuantumHive.

```mermaid
flowchart LR
    Core[\"QuantumCore\"] --> Bus[\"Bus de eventos\"]
```
""",
            encoding="utf-8",
        )
        (carpeta / "ARQUITECTURA.md").write_text(
            "# Identidad\n\n**RLS** protege cada departamento.\n",
            encoding="utf-8",
        )

    def test_genera_grafo_reproducible_sin_consumo_externo(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            self.crear_repositorio(raiz)

            primero = ejecutar(raiz, mezclar=True)
            bytes_primero = (raiz / "graphify-out" / "grafo-semantico-local.json").read_bytes()
            segundo = ejecutar(raiz, mezclar=True)
            bytes_segundo = (raiz / "graphify-out" / "grafo-semantico-local.json").read_bytes()

            self.assertEqual(bytes_primero, bytes_segundo)
            self.assertEqual(primero, segundo)
            self.assertEqual(primero["input_tokens"], 0)
            self.assertEqual(primero["output_tokens"], 0)
            self.assertEqual(primero["motor"], "python_local_sin_api")

    def test_extrae_documentos_conceptos_y_relacion_mermaid(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            self.crear_repositorio(raiz)
            resultado = ejecutar(raiz, mezclar=False)

            etiquetas = {nodo["label"] for nodo in resultado["nodes"]}
            relaciones = {arista["relation"] for arista in resultado["edges"]}

            self.assertIn("README.md", etiquetas)
            self.assertIn("QuantumCore", etiquetas)
            self.assertIn("bus de eventos", {e.casefold() for e in etiquetas})
            self.assertIn("contiene", relaciones)
            self.assertIn("menciona", relaciones)
            self.assertIn("se_relaciona_con", relaciones)

    def test_salida_combinada_marca_origen_semantico(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            self.crear_repositorio(raiz)
            ejecutar(raiz, mezclar=True)

            combinado = json.loads(
                (raiz / "graphify-out" / "graph.json").read_text(encoding="utf-8")
            )
            self.assertEqual(combinado["input_tokens"], 0)
            self.assertEqual(combinado["output_tokens"], 0)
            self.assertTrue(
                any(nodo.get("_origin") == "semantico_local" for nodo in combinado["nodes"])
            )

    def test_salida_combinada_descarta_duplicados_estructurales_exactos(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            self.crear_repositorio(raiz)
            salida = raiz / "graphify-out"
            salida.mkdir()
            nodo = {"id": "nodo_ast", "label": "Nodo", "_origin": "ast"}
            enlace = {
                "source": "nodo_ast", "target": "nodo_ast",
                "relation": "contains", "confidence": "EXTRACTED",
            }
            (salida / "graph.json").write_text(
                json.dumps({"nodes": [nodo, nodo], "links": [enlace, enlace]}),
                encoding="utf-8",
            )

            ejecutar(raiz, mezclar=True)
            combinado = json.loads((salida / "graph.json").read_text(encoding="utf-8"))

            self.assertEqual(sum(n["id"] == "nodo_ast" for n in combinado["nodes"]), 1)
            self.assertEqual(sum(e == enlace for e in combinado["links"]), 1)


if __name__ == "__main__":
    unittest.main()


class ExclusionDeDatosPrivadosTest(unittest.TestCase):
    def test_no_lee_markdown_de_datos_de_ejecucion(self) -> None:
        from generar_grafo_semantico_local import archivos_markdown

        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            (raiz / "README.md").write_text("# Público\n", encoding="utf-8")
            for privada in (".data", ".cloudflare"):
                carpeta = raiz / privada / "catalogo"
                carpeta.mkdir(parents=True)
                (carpeta / "biblioteca-de-un-usuario.md").write_text(
                    "# Privado\n", encoding="utf-8"
                )

            nombres = [ruta.relative_to(raiz).as_posix() for ruta in archivos_markdown(raiz)]

            self.assertEqual(nombres, ["README.md"])
