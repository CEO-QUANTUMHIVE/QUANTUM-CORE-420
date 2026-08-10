"""Prueba HTTP completa: Auth -> API local -> RPC -> trabajo durable."""

from pathlib import Path
from hashlib import sha256
import json
import os
import re
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import uuid

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion


def leer_claves():
    texto = (REPO / ".env.local").read_text(encoding="utf-8", errors="replace")
    publicable = re.search(r"sb_publishable_[A-Za-z0-9_-]+", texto)
    secreta = re.search(r"sb_secret_[A-Za-z0-9_-]+", texto)
    if not publicable or not secreta:
        raise RuntimeError("faltan claves Supabase en .env.local")
    return (
        "https://okknbcumosciujogcqtc.supabase.co",
        publicable.group(0),
        secreta.group(0),
    )


def pedir(url, datos=None, encabezados=None, metodo=None):
    cuerpo = None if datos is None else json.dumps(datos).encode("utf-8")
    headers = {"Accept": "application/json", **(encabezados or {})}
    if cuerpo is not None:
        headers["Content-Type"] = "application/json"
    solicitud = Request(url, data=cuerpo, headers=headers, method=metodo)
    try:
        with urlopen(solicitud, timeout=20) as respuesta:
            contenido = respuesta.read()
            return None if not contenido else json.loads(contenido.decode("utf-8"))
    except HTTPError as error:
        detalle = error.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {error.code} en {url}: {detalle}") from error


def pedir_estado(url, datos, encabezados):
    solicitud = Request(
        url,
        data=json.dumps(datos).encode("utf-8"),
        headers={"Content-Type": "application/json", **encabezados},
        method="POST",
    )
    try:
        with urlopen(solicitud, timeout=20) as respuesta:
            return respuesta.status, json.loads(respuesta.read().decode("utf-8"))
    except HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def uno(cursor, consulta, parametros=()):
    cursor.execute(consulta, parametros)
    fila = cursor.fetchone()
    return None if fila is None else fila[0]


def probar():
    url_supabase, clave_publicable, clave_secreta = leer_claves()
    marcador = uuid.uuid4().hex[:10]
    correo = f"nodo-f3-{marcador}@example.invalid"
    password = f"Temporal-{uuid.uuid4().hex}!"
    encabezado_admin = {"apikey": clave_secreta, "Authorization": f"Bearer {clave_secreta}"}
    usuario = pedir(
        f"{url_supabase}/auth/v1/admin/users",
        {"email": correo, "password": password, "email_confirm": True},
        encabezado_admin,
        "POST",
    )
    usuario_id = usuario["id"]
    ids = {}
    servidor = None
    try:
        acceso = pedir(
            f"{url_supabase}/auth/v1/token?grant_type=password",
            {"email": correo, "password": password},
            {"apikey": clave_publicable},
            "POST",
        )["access_token"]

        with psycopg.connect(**cargar_configuracion(), sslmode="require", connect_timeout=20) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("notify pgrst, 'reload schema'")
                ids["departamento"] = uno(cursor, """
                    insert into quantumcore.departamentos (codigo,nombre,estado)
                    values (%s,'HTTP Nodo F3','activo') returning id
                    """, (f"http-nodo-{marcador}",))
                ids["repositorio"] = uno(cursor, """
                    insert into quantumcore.repositorios
                      (departamento_id,identificador_externo,url,estado)
                    values (%s,%s,'https://example.invalid/http','conectado') returning id
                    """, (ids["departamento"], f"http-{marcador}"))
                ids["servicio"] = uno(cursor, """
                    insert into quantumcore.agentes
                      (departamento_id,usuario_id,codigo,nombre,tipo,rol)
                    values (%s,%s,%s,'Servicio HTTP','servicio','agente') returning id
                    """, (ids["departamento"], usuario_id, f"servicio-http-{marcador}"))
                ids["creador"] = uno(cursor, """
                    insert into quantumcore.agentes
                      (departamento_id,codigo,nombre,tipo,rol)
                    values (%s,%s,'CEO HTTP','agente_ia','ceo_departamental') returning id
                    """, (ids["departamento"], f"ceo-http-{marcador}"))
                ids["nodo"] = uno(cursor, """
                    insert into quantumcore.nodos (departamento_id,codigo,nombre,estado)
                    values (%s,%s,'Nodo HTTP','saludable') returning id
                    """, (ids["departamento"], f"nodo-http-{marcador}"))
                cursor.execute("""
                    insert into quantumcore.capacidades
                      (departamento_id,nodo_id,codigo,acciones,alcance)
                    values (%s,%s,%s,array[
                      'reclamar_trabajo','renovar_reserva','publicar_avance',
                      'completar_trabajo','rechazar_trabajo','ingresar_evento'
                    ],%s::jsonb)
                    """, (ids["departamento"], ids["nodo"], f"cap-http-{marcador}", '{}'))
                ids["objetivo"] = uno(cursor, """
                    insert into quantumcore.objetivos
                      (departamento_id,repositorio_id,creador_agente_id,titulo,
                       resultado_esperado,estado,clave_idempotencia)
                    values (%s,%s,%s,'HTTP','Punta a punta','aprobado',%s) returning id
                    """, (ids["departamento"], ids["repositorio"], ids["creador"], f"obj-http-{marcador}"))
                ids["trabajo"] = uno(cursor, """
                    select (quantumcore.crear_trabajo(
                      %s,%s,%s,'Trabajo HTTP',%s::jsonb,%s::jsonb,'codigo-controlado@v1',
                      %s::jsonb,%s,95
                    )).id
                    """, (ids["objetivo"], ids["departamento"], ids["repositorio"],
                          '{"tipo":"prueba"}', '["http completo"]',
                          '{"acciones":["probar"],"rutas":["pruebas"]}', f"trabajo-http-{marcador}"))
            conexion.commit()

        entorno = os.environ.copy()
        entorno.update({
            "SUPABASE_URL": url_supabase,
            "SUPABASE_PUBLISHABLE_KEY": clave_publicable,
            "SUPABASE_SECRET_KEY": clave_secreta,
            "PORT": "3103",
        })
        servidor = subprocess.Popen(
            [
                "node",
                str(REPO / "interfaz" / "node_modules" / "vinext" / "dist" / "cli.js"),
                "start", "-p", "3103", "-H", "127.0.0.1",
            ],
            cwd=REPO / "interfaz",
            env=entorno,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        for _ in range(30):
            if servidor.poll() is not None:
                salida = servidor.stdout.read()[-1000:] if servidor.stdout else ""
                raise RuntimeError(f"el servidor terminó antes de tiempo: {salida}")
            try:
                with urlopen("http://127.0.0.1:3103/", timeout=2):
                    break
            except (URLError, TimeoutError):
                time.sleep(1)
        else:
            raise RuntimeError("el servidor local no respondió")

        headers = {"Authorization": f"Bearer {acceso}"}
        reclamo = pedir(
            "http://127.0.0.1:3103/v1/trabajos/reclamar",
            {"departamento_id": str(ids["departamento"]), "repositorio_id": str(ids["repositorio"]),
             "nodo_id": str(ids["nodo"])},
            headers, "POST",
        )
        if reclamo["trabajo"]["id"] != str(ids["trabajo"]):
            raise AssertionError("la API reclamó otro trabajo")
        token = reclamo["token_reserva"]

        with psycopg.connect(**cargar_configuracion(), sslmode="require", connect_timeout=20) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    "update quantumcore.capacidades set acciones=array_remove(acciones,'publicar_avance') where nodo_id=%s",
                    (ids["nodo"],),
                )
            conexion.commit()
        try:
            estado_rpc, detalle_rpc = pedir_estado(
                f"{url_supabase}/rest/v1/rpc/nodo_publicar_avance",
                {"p_actor_usuario_id": usuario_id, "p_departamento_id": str(ids["departamento"]),
                 "p_nodo_id": str(ids["nodo"]), "p_trabajo_id": str(ids["trabajo"]),
                 "p_huella_token": sha256(token.encode("utf-8")).hexdigest(),
                 "p_avance": {"porcentaje": 25}},
                {"apikey": clave_secreta, "Authorization": f"Bearer {clave_secreta}"},
            )
            if (estado_rpc, detalle_rpc) != (200, False):
                raise AssertionError(
                    f"la RPC no devolvió el bloqueo seguro esperado: HTTP {estado_rpc}, {detalle_rpc}"
                )
            print("Bloqueo RPC observado: respuesta segura false")
            pedir(
                "http://127.0.0.1:3103/v1/trabajos/avance",
                {"departamento_id": str(ids["departamento"]), "nodo_id": str(ids["nodo"]),
                 "trabajo_id": str(ids["trabajo"]), "token_reserva": token,
                 "avance": {"porcentaje": 25}},
                headers, "POST",
            )
            raise AssertionError("el nodo avanzó sin capacidad publicar_avance")
        except RuntimeError as error:
            if "HTTP 403" not in str(error):
                raise
        with psycopg.connect(**cargar_configuracion(), sslmode="require", connect_timeout=20) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    "update quantumcore.capacidades set acciones=array_append(acciones,'publicar_avance') where nodo_id=%s",
                    (ids["nodo"],),
                )
            conexion.commit()

        avance = pedir(
            "http://127.0.0.1:3103/v1/trabajos/avance",
            {"departamento_id": str(ids["departamento"]), "nodo_id": str(ids["nodo"]),
             "trabajo_id": str(ids["trabajo"]), "token_reserva": token,
             "avance": {"porcentaje": 50}},
            headers, "POST",
        )
        if avance["publicado"] is not True:
            raise AssertionError("la API no publicó avance")
        entrega = pedir(
            "http://127.0.0.1:3103/v1/trabajos/completar",
            {"departamento_id": str(ids["departamento"]), "nodo_id": str(ids["nodo"]),
             "trabajo_id": str(ids["trabajo"]), "token_reserva": token,
             "resumen": "Prueba HTTP completada",
             "evidencias": [{"tipo": "prueba", "resultado": "ok"}],
             "resultado": {"estado": "ok"}},
            headers, "POST",
        )
        if not entrega["entrega_id"]:
            raise AssertionError("la API no creó entrega")

        with psycopg.connect(**cargar_configuracion(), sslmode="require", connect_timeout=20) as conexion:
            with conexion.cursor() as cursor:
                estado = uno(cursor, "select estado from quantumcore.trabajos where id=%s", (ids["trabajo"],))
                cantidad = uno(cursor, "select count(*) from quantumcore.entregas where trabajo_id=%s", (ids["trabajo"],))
        if (estado, cantidad) != ("completado", 1):
            raise AssertionError(f"estado final inesperado: {estado}, entregas={cantidad}")
        print("HTTP punta a punta OK: Auth, alcance bloqueado, reclamo, avance, entrega y persistencia")
    finally:
        if servidor is not None and servidor.poll() is None:
            servidor.terminate()
            try:
                servidor.wait(timeout=10)
            except subprocess.TimeoutExpired:
                servidor.kill()
        if ids.get("departamento"):
            with psycopg.connect(**cargar_configuracion(), sslmode="require", connect_timeout=20) as conexion:
                with conexion.cursor() as cursor:
                    dep = ids["departamento"]
                    for tabla in (
                        "eventos_fallidos", "eventos_entrada", "eventos_salida", "eventos",
                        "costos", "efectos_externos", "aprobaciones", "limites_gasto",
                        "entregas", "reservas", "dependencias_trabajo", "trabajos", "objetivos",
                    ):
                        cursor.execute(f"delete from quantumcore.{tabla} where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.capacidades where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.agentes where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.nodos where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.repositorios where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.departamentos where id=%s", (dep,))
                conexion.commit()
        try:
            pedir(f"{url_supabase}/auth/v1/admin/users/{usuario_id}", None, encabezado_admin, "DELETE")
        except Exception:
            pass


if __name__ == "__main__":
    probar()
