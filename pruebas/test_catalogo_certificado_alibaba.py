import json

from nucleo.proveedores.registro import RegistroDeProveedores


def test_alibaba_carga_solo_modelos_certificados_para_agentes(tmp_path) -> None:
    inventario = {
        "proveedor": "alibaba",
        "resultados": [
            {
                "modelo": "qwen-plus",
                "estado": "listo_chat",
                "http": 200,
            },
            {
                "modelo": "qwen3-coder-flash",
                "estado": "listo_chat",
                "http": 200,
            },
            {
                "modelo": "qwen-image-2.0",
                "estado": "listo_chat",
                "http": 200,
            },
            {
                "modelo": "modelo-caido",
                "estado": "timeout",
                "http": None,
            },
        ],
    }
    (tmp_path / "alibaba.json").write_text(
        json.dumps(inventario),
        encoding="utf-8",
    )
    registro = RegistroDeProveedores(
        {
            "DASHSCOPE_API_KEY": "privada",
            "QUANTUMCORE_CERTIFICACIONES_DIR": str(tmp_path),
        }
    )

    alibaba = next(p for p in registro.listar_disponibles() if p.codigo == "alibaba")
    assert alibaba.modelos == ("qwen3-coder-flash", "qwen-plus")
    assert registro.modelo_por_defecto("alibaba") == "qwen3-coder-flash"


def test_inventario_invalido_conserva_catalogo_embebido(tmp_path) -> None:
    (tmp_path / "alibaba.json").write_text("no-json", encoding="utf-8")
    registro = RegistroDeProveedores(
        {
            "DASHSCOPE_API_KEY": "privada",
            "QUANTUMCORE_CERTIFICACIONES_DIR": str(tmp_path),
        }
    )

    assert registro.modelo_por_defecto("alibaba") == "qwen-plus"
