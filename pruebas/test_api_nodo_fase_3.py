from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
MIGRACION = next((RAIZ / "supabase" / "migrations").glob("*_fase_3_api_nodo.sql"))
SQL = MIGRACION.read_text(encoding="utf-8").lower()


def test_rpc_del_nodo_solo_se_otorgan_al_servidor():
    funciones = (
        "nodo_reclamar_trabajo", "nodo_renovar_reserva", "nodo_publicar_avance",
        "nodo_completar_trabajo", "nodo_rechazar_trabajo", "nodo_ingresar_evento",
    )
    for funcion in funciones:
        assert f"api_quantumcore.{funcion}" in SQL
    assert "from public, anon, authenticated" in SQL
    assert "to service_role" in SQL


def test_identidad_nodo_y_departamento_se_validan_en_cada_operacion():
    assert "agente_servicio_autorizado" in SQL
    assert "a.usuario_id = p_usuario_id" in SQL
    assert "a.departamento_id = p_departamento_id" in SQL
    assert "a.tipo = 'servicio'" in SQL
    assert "n.estado = 'saludable'" in SQL
    assert "c.estado = 'activo'" in SQL


def test_rutas_http_exactas_existen_y_clave_secreta_es_solo_servidor():
    rutas = (
        "v1/trabajos/reclamar", "v1/trabajos/renovar", "v1/trabajos/avance",
        "v1/trabajos/completar", "v1/trabajos/rechazar", "v1/eventos/entrada",
    )
    for ruta in rutas:
        assert (RAIZ / "interfaz" / "app" / Path(ruta) / "route.ts").exists()
    servidor = (RAIZ / "interfaz" / "lib" / "servidor" / "supabase.ts").read_text(encoding="utf-8")
    assert 'import "server-only"' in servidor
    assert "SUPABASE_SECRET_KEY" in servidor
    assert "NEXT_PUBLIC_SUPABASE_SECRET" not in servidor
    assert "cache: \"no-store\"" in servidor


def test_token_de_reserva_se_genera_una_vez_y_solo_se_persiste_su_huella():
    reclamar = (RAIZ / "interfaz" / "app" / "v1" / "trabajos" / "reclamar" / "route.ts").read_text(encoding="utf-8")
    assert "tokenAleatorio" in reclamar
    assert "p_huella_token: await huella(token)" in reclamar
    assert "token_reserva" in reclamar


def test_puente_publico_exige_repositorio_y_capacidad_especifica():
    endurecimiento = next(
        (RAIZ / "supabase" / "migrations").glob("*_fase_3_endurecer_alcance_nodo.sql")
    ).read_text(encoding="utf-8").lower()
    assert "repositorio obligatorio" in endurecimiento
    assert "nodo_tiene_accion" in endurecimiento
    for accion in (
        "reclamar_trabajo", "renovar_reserva", "publicar_avance",
        "completar_trabajo", "rechazar_trabajo", "ingresar_evento",
    ):
        assert f"'{accion}'" in endurecimiento
