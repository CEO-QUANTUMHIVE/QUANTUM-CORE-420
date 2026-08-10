from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
MIGRACION = next((RAIZ / "supabase" / "migrations").glob("*_fase_3_trabajos_eventos.sql"))
RETROCESO = next((RAIZ / "supabase" / "retrocesos").glob("*_fase_3_trabajos_eventos_down.sql"))
SQL = MIGRACION.read_text(encoding="utf-8").lower()
DOWN = RETROCESO.read_text(encoding="utf-8").lower()

TABLAS = (
    "objetivos", "trabajos", "reservas", "entregas", "dependencias_trabajo",
    "eventos", "eventos_salida", "eventos_entrada", "eventos_fallidos",
    "aprobaciones", "efectos_externos", "limites_gasto", "costos",
    "proveedores", "politicas_enrutamiento",
)


def test_crea_las_quince_tablas_de_fase_3():
    for tabla in TABLAS:
        assert f"create table quantumcore.{tabla}" in SQL
        assert f"api_quantumcore.{tabla}" in SQL
        assert f"drop table if exists quantumcore.{tabla}" in DOWN


def test_todas_las_tablas_tienen_rls_forzado_y_solo_lectura_autenticada():
    assert "enable row level security" in SQL
    assert "force row level security" in SQL
    assert "grant all on quantumcore.trabajos to authenticated" not in SQL
    assert SQL.count("with (security_invoker = true)") == 15
    assert SQL.count("for select to authenticated") == 15


def test_reclamo_es_atomico_durable_y_no_bloqueante():
    assert "for update of t skip locked" in SQL
    assert "reservas_trabajo_activa_idx" in SQL
    assert "where estado in ('activa', 'suspendida')" in SQL
    assert "interval '5 minutes'" in SQL
    assert "1 minute" in SQL and "16 minutes" in SQL


def test_bus_transaccional_tiene_deduplicacion_y_bandeja_fallida():
    assert "registrar_evento_interno" in SQL
    assert "ingresar_evento" in SQL
    assert "unique (departamento_id, evento_id)" in SQL
    assert "unique (departamento_id, clave_idempotencia)" in SQL
    assert "reclamar_eventos_salida" in SQL
    assert "confirmar_evento_salida" in SQL
    assert "eventos_fallidos" in SQL


def test_ciclo_de_fondo_no_depende_de_trafico_web():
    assert "create extension if not exists pg_cron" in SQL
    assert "quantumcore-procesar-fondo" in SQL
    assert "* * * * *" in SQL
    assert "procesar_ciclo_fondo" in SQL
    assert "cron.unschedule" in DOWN
    assert "drop extension" not in DOWN


def test_aprobaciones_costos_y_efectos_son_controles_duros():
    assert "denegada_por_vencimiento" in SQL
    assert "silencio_no_aprueba" in SQL
    assert "huella_contenido" in SQL
    assert "tope_excedido" in SQL
    assert "reconciliando" in SQL
    assert "resolver_reconciliacion_efecto" in SQL
    assert "autorizado" in SQL


def test_no_persiste_secretos_ni_expone_huellas_en_vistas():
    assert "referencia_credencial_id" in SQL
    assert "password" not in SQL
    assert "api_key" not in SQL
    vista_reservas = SQL.split("create view api_quantumcore.reservas", 1)[1].split(";", 1)[0]
    assert "huella_token" not in vista_reservas
    vista_eventos = SQL.split("create view api_quantumcore.eventos", 1)[1].split(";", 1)[0]
    assert "carga_de_datos" not in vista_eventos


def test_funciones_sensibles_solo_las_ejecuta_el_servidor():
    assert "grant execute on function quantumcore.reclamar_trabajo" in SQL
    assert "to service_role" in SQL
    assert "revoke all on function quantumcore.reclamar_trabajo" in SQL
    assert "from public, anon, authenticated" in SQL
