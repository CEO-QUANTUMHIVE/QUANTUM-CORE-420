"""Verifica localmente el enlace QuantumCore -> CEO Fábrica de Agentes.

La comprobación genera un token efímero, levanta únicamente la API local de
la fábrica, consulta el plano de control productivo en modo lectura y ejecuta
``describir`` más una consulta de arquitectura. No guarda el token, no llama
acciones y no modifica la base.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import psycopg

REPO_QUANTUMCORE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_QUANTUMCORE))

from herramientas.validar_fase_2_remota import cargar_configuracion
from nucleo.orquestacion.adaptador_fabrica_de_agentes import (
    AdaptadorFabricaDeAgentes,
    ErrorDeConexionFabrica,
)
from nucleo.orquestacion.registro_departamentos import RegistroDeDepartamentos
from nucleo.orquestacion.repositorio_postgres import RepositorioPostgres

CODIGO_DEPARTAMENTO = "fabrica-de-agentes"
REPO_POR_DEFECTO = Path(r"C:\Users\sergio\Desktop\FABRICA-DE-AGENTES")


def _puerto_libre() -> int:
    with socket.socket() as servidor:
        servidor.bind(("127.0.0.1", 0))
        return int(servidor.getsockname()[1])


def _argumentos() -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        description="Comprueba el CEO local sin ejecutar acciones."
    )
    analizador.add_argument(
        "--repo-fabrica", type=Path, default=REPO_POR_DEFECTO
    )
    return analizador.parse_args()


def main() -> None:
    argumentos = _argumentos()
    repo_fabrica = argumentos.repo_fabrica.resolve()
    python_fabrica = repo_fabrica / ".venv" / "Scripts" / "python.exe"
    if not python_fabrica.is_file():
        raise SystemExit(f"No existe el intérprete de la fábrica: {python_fabrica}")

    token = secrets.token_urlsafe(48)
    puerto = _puerto_libre()
    entorno = dict(os.environ)
    entorno["QUANTUMCORE_TOKEN"] = token
    entorno["PORT"] = str(puerto)
    proceso = subprocess.Popen(
        [str(python_fabrica), "-m", "motor_voz.api.servidor"],
        cwd=repo_fabrica,
        env=entorno,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    adaptador = AdaptadorFabricaDeAgentes(
        endpoint=f"http://127.0.0.1:{puerto}", token=token
    )
    try:
        limite = time.monotonic() + 20
        while True:
            if proceso.poll() is not None:
                salida = (proceso.stdout.read() if proceso.stdout else "").replace(
                    token, "[REDACTADO]"
                )
                raise RuntimeError(f"La API local no inició. {salida[-1000:]}")
            try:
                descripcion = adaptador.describir()
                break
            except ErrorDeConexionFabrica:
                if time.monotonic() >= limite:
                    raise RuntimeError("La API local no respondió dentro de 20 segundos.")
                time.sleep(0.2)

        configuracion_db = cargar_configuracion()
        repositorio = RepositorioPostgres(
            lambda: psycopg.connect(**configuracion_db)
        )
        registro = RegistroDeDepartamentos(repositorio)
        departamentos = [
            departamento
            for departamento in registro.listar()
            if departamento.codigo == CODIGO_DEPARTAMENTO
        ]
        if len(departamentos) != 1:
            raise RuntimeError(
                f"Se esperaba un único {CODIGO_DEPARTAMENTO}; encontrados: {len(departamentos)}"
            )
        departamento = departamentos[0]
        registro.registrar_adaptador(departamento.departamento_id, adaptador)
        conectado = registro.obtener_adaptador(departamento.departamento_id)

        correlacion_id = f"verificacion-local-{uuid4()}"
        consulta = conectado.consultar(
            "arquitectura", {"correlacion_id": correlacion_id}
        )
        if descripcion.get("codigo") != CODIGO_DEPARTAMENTO:
            raise RuntimeError("El CEO local publicó otra identidad departamental.")
        if consulta.get("solo_lectura") is not True:
            raise RuntimeError("La consulta no confirmó solo lectura.")
        if consulta.get("correlacion_id") != correlacion_id:
            raise RuntimeError("La respuesta perdió la correlación.")

        print(
            json.dumps(
                {
                    "estado": "verificado",
                    "departamento": descripcion["codigo"],
                    "nombre": descripcion["nombre"],
                    "departamento_id": departamento.departamento_id,
                    "conexion": departamento.conexion_estado,
                    "consulta": consulta["tipo"],
                    "solo_lectura": consulta["solo_lectura"],
                    "correlacion_id": consulta["correlacion_id"],
                    "costo_usd": 0.0,
                    "acciones_ejecutadas": 0,
                    "token_persistido": False,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    finally:
        proceso.terminate()
        try:
            proceso.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proceso.kill()
            proceso.wait(timeout=5)


if __name__ == "__main__":
    main()
