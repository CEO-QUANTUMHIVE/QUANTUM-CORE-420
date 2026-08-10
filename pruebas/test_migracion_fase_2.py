from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
MIGRACION = next((RAIZ / "supabase" / "migrations").glob("*_fase_2_memoria_contexto.sql"))
RETROCESO = next((RAIZ / "supabase" / "retrocesos").glob("*_fase_2_memoria_contexto_down.sql"))
SQL = MIGRACION.read_text(encoding="utf-8").lower()
DOWN = RETROCESO.read_text(encoding="utf-8").lower()


def test_crea_exactamente_las_cuatro_tablas_de_memoria():
    tablas = [
        "sesiones",
        "resumenes_departamento",
        "memorias_globales",
        "decisiones_globales",
    ]
    for tabla in tablas:
        assert f"create table quantumcore.{tabla}" in SQL
        assert f"alter table quantumcore.{tabla} enable row level security" in SQL
        assert f"alter table quantumcore.{tabla} force row level security" in SQL
        assert f"grant select on quantumcore.{tabla} to authenticated" in SQL
        assert f"grant all on quantumcore.{tabla} to authenticated" not in SQL


def test_busqueda_hibrida_tiene_texto_vector_e_indices():
    assert "create extension if not exists vector" in SQL
    assert SQL.count("tsvector") >= 4
    assert SQL.count("using gin") >= 4
    assert SQL.count("using hnsw") >= 4
    assert "buscar_memoria_textual" in SQL
    assert "buscar_memoria_semantica" in SQL


def test_vistas_publicas_respetan_rls_del_invocador():
    assert SQL.count("with (security_invoker = true)") == 5
    assert "create view api_quantumcore.trazabilidad_memoria" in SQL


def test_aislamiento_no_confia_en_metadatos_editables_del_usuario():
    assert "user_metadata" not in SQL
    assert "raw_user_meta_data" not in SQL
    assert "auth.uid()" in SQL
    assert "puede_leer_contenido" in SQL


def test_memoria_es_versionada_inmutable_y_confianza_separada():
    assert "impedir_mutacion_memoria" in SQL
    assert "clasificacion_confianza" in SQL
    assert "clasificacion_sensibilidad" in SQL
    assert "corrige_a_id" in SQL
    assert "version integer" in SQL
    assert "origen_tipo in ('trabajo', 'commit', 'entrega')" in SQL


def test_hay_retroceso_explicito_sin_quitar_pgvector_compartido():
    for tabla in (
        "sesiones",
        "resumenes_departamento",
        "memorias_globales",
        "decisiones_globales",
    ):
        assert f"drop table if exists quantumcore.{tabla}" in DOWN
    assert "drop extension" not in DOWN
