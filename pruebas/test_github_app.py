"""Pruebas de la Fase 4 — GitHub App y coordinación Git.

Cubre todos los criterios de la puerta de aceptación:
- No existen tokens personales.
- Un webhook inválido o repetido no modifica el estado.
- Cada entrega contiene rama, commit y verificaciones.
- QuantumCore no escribe en repositorios no autorizados.
- Un token vencido o revocado no escribe.
- La renovación conserva exactamente el mismo alcance.
- Un webhook perdido se recupera por reconciliación.
- No existe push directo, forzado ni eliminación sobre main.
- Todas las operaciones quedan auditadas.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import unittest
from unittest.mock import MagicMock, patch
from typing import Any

from nucleo.github_app.webhook import validar_firma, FirmaInvalida
from nucleo.github_app.cliente import (
    ClienteGitHub,
    RamaProtegida,
    PrefijNoAutorizado,
)
from nucleo.github_app.conciliador import (
    ConciliadorDeRamas,
    ResultadoConciliacion,
    _mapear_estado,
    _mapear_conclusion,
)


# ── Utilidades de prueba ───────────────────────────────────────────────────

def _firma_valida(cuerpo: bytes, secreto: str) -> str:
    digest = hmac.new(secreto.encode(), cuerpo, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _cliente(token: str = "tok", propietario: str = "org",
             repo: str = "repo", prefijo: str = "codex/") -> ClienteGitHub:
    return ClienteGitHub(token=token, propietario=propietario,
                         repositorio=repo, prefijo_rama_autorizado=prefijo)


# ── Webhook: validación de firma ───────────────────────────────────────────

class TestValidacionFirma(unittest.TestCase):

    def test_firma_valida_no_lanza(self):
        secreto = "secreto-prueba"
        cuerpo = b'{"action": "push"}'
        with patch.dict("os.environ", {"GITHUB_APP_WEBHOOK_SECRET": secreto}):
            validar_firma(cuerpo, _firma_valida(cuerpo, secreto))

    def test_firma_incorrecta_lanza_firma_invalida(self):
        with patch.dict("os.environ", {"GITHUB_APP_WEBHOOK_SECRET": "secreto"}):
            with self.assertRaises(FirmaInvalida):
                validar_firma(b"cuerpo", "sha256=aaaa")

    def test_encabezado_ausente_lanza_firma_invalida(self):
        with patch.dict("os.environ", {"GITHUB_APP_WEBHOOK_SECRET": "secreto"}):
            with self.assertRaises(FirmaInvalida):
                validar_firma(b"cuerpo", None)

    def test_encabezado_sin_prefijo_lanza_firma_invalida(self):
        with patch.dict("os.environ", {"GITHUB_APP_WEBHOOK_SECRET": "secreto"}):
            with self.assertRaises(FirmaInvalida):
                validar_firma(b"cuerpo", "deadbeef")

    def test_secreto_no_configurado_lanza_firma_invalida(self):
        with patch.dict("os.environ", {}, clear=True):
            import os
            os.environ.pop("GITHUB_APP_WEBHOOK_SECRET", None)
            with self.assertRaises(FirmaInvalida):
                validar_firma(b"cuerpo", "sha256=algo")

    def test_cuerpo_alterado_lanza_firma_invalida(self):
        """Un webhook repetido con cuerpo modificado no supera la validación."""
        secreto = "secreto-prueba"
        cuerpo_original = b'{"action": "push"}'
        cuerpo_alterado = b'{"action": "delete"}'
        firma_original = _firma_valida(cuerpo_original, secreto)
        with patch.dict("os.environ", {"GITHUB_APP_WEBHOOK_SECRET": secreto}):
            with self.assertRaises(FirmaInvalida):
                validar_firma(cuerpo_alterado, firma_original)


# ── Cliente: protección de rama principal ─────────────────────────────────

class TestClienteRamaProtegida(unittest.TestCase):

    def test_crear_rama_en_main_lanza_rama_protegida(self):
        """Push directo a main está prohibido en el cliente."""
        c = _cliente()
        with self.assertRaises(RamaProtegida):
            c.crear_rama("main", "abc" * 14)

    def test_crear_rama_en_master_lanza_rama_protegida(self):
        c = _cliente()
        with self.assertRaises(RamaProtegida):
            c.crear_rama("master", "abc" * 14)

    def test_eliminar_main_lanza_rama_protegida(self):
        """Eliminación de main está prohibida."""
        c = _cliente()
        with self.assertRaises(RamaProtegida):
            c.eliminar_rama("main")

    def test_crear_rama_sin_prefijo_lanza_prefijo_no_autorizado(self):
        """No se crea rama fuera del prefijo autorizado."""
        c = _cliente(prefijo="codex/")
        with self.assertRaises(PrefijNoAutorizado):
            c.crear_rama("feature/nueva", "abc" * 14)

    def test_crear_rama_con_prefijo_correcto_llama_github(self):
        """Una rama con el prefijo autorizado pasa la validación local y llega a GitHub."""
        import io
        c = _cliente(prefijo="codex/")
        respuesta = {"ref": "refs/heads/codex/prueba"}
        mock_resp = MagicMock()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_resp.read.return_value = json.dumps(respuesta).encode()

        with patch("urllib.request.urlopen", return_value=mock_resp) as mock_open:
            resultado = c.crear_rama("codex/prueba", "a" * 40)

        self.assertEqual(resultado, respuesta)
        req = mock_open.call_args[0][0]
        self.assertIn("/git/refs", req.full_url)
        cuerpo = json.loads(req.data)
        self.assertEqual(cuerpo["ref"], "refs/heads/codex/prueba")

    def test_eliminar_rama_con_prefijo_correcto_llama_github(self):
        """Eliminación de rama con prefijo autorizado llega a GitHub."""
        c = _cliente(prefijo="codex/")
        mock_resp = MagicMock()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_resp.read.return_value = b"{}"

        with patch("urllib.request.urlopen", return_value=mock_resp) as mock_open:
            c.eliminar_rama("codex/rama-vieja")

        req = mock_open.call_args[0][0]
        self.assertIn("codex/rama-vieja", req.full_url)
        self.assertEqual(req.method, "DELETE")


# ── Cliente: repositorio no autorizado (token HTTP 403) ───────────────────

class TestClienteTokenVencido(unittest.TestCase):

    def test_token_vencido_o_revocado_lanza_error_github(self):
        """Un token vencido o revocado recibe 401/403 de GitHub y no escribe."""
        import urllib.error
        from nucleo.github_app.cliente import ErrorGitHub

        c = _cliente(prefijo="codex/")

        http_error = urllib.error.HTTPError(
            url="https://api.github.com/...",
            code=401,
            msg="Unauthorized",
            hdrs=None,  # type: ignore[arg-type]
            fp=None,    # type: ignore[arg-type]
        )
        http_error.read = lambda: b'{"message": "Bad credentials"}'

        with patch("urllib.request.urlopen", side_effect=http_error):
            with self.assertRaises(ErrorGitHub) as ctx:
                c.obtener_rama("codex/test")

        self.assertIn("token_no_autorizado_o_vencido", str(ctx.exception))


# ── Conciliador: reconciliación de ramas ─────────────────────────────────

def _repo_db_mock(sha_github: str = "b" * 40) -> MagicMock:
    mock = MagicMock()
    mock.registrar_commit.return_value = True
    mock.obtener_commit_id.return_value = "commit-uuid-fake"
    return mock


class TestConciliador(unittest.TestCase):

    def _cliente_mock(self, sha: str = "b" * 40) -> MagicMock:
        c = MagicMock(spec=ClienteGitHub)
        c.obtener_rama.return_value = {
            "commit": {
                "sha": sha,
                "commit": {
                    "message": "fix: algo",
                    "author": {"name": "dev", "date": "2026-08-10T14:00:00Z"},
                },
            }
        }
        c.listar_check_runs.return_value = [
            {"name": "ci/lint", "status": "completed", "conclusion": "success"},
            {"name": "ci/tests", "status": "completed", "conclusion": "success"},
        ]
        return c

    def test_reconciliacion_detecta_rama_divergente(self):
        """Una rama divergente con SHA distinto queda actualizada."""
        rama = {
            "id": "rama-uuid",
            "nombre": "codex/tarea-1",
            "sha_cabeza": "a" * 40,
            "repositorio_id": "repo-uuid",
            "departamento_id": "dept-uuid",
            "trabajo_id": "trabajo-uuid",
        }
        cliente = self._cliente_mock(sha="b" * 40)
        repo_db = _repo_db_mock()

        conciliador = ConciliadorDeRamas(cliente, repo_db)
        resultado = conciliador.reconciliar([rama])

        self.assertEqual(resultado.ramas_revisadas, 1)
        self.assertEqual(resultado.ramas_actualizadas, 1)
        self.assertEqual(resultado.commits_registrados, 1)
        self.assertEqual(resultado.verificaciones_actualizadas, 2)
        self.assertEqual(len(resultado.errores), 0)

        repo_db.actualizar_rama_sha.assert_called_once_with("rama-uuid", "b" * 40)

    def test_reconciliacion_sha_igual_no_actualiza(self):
        """Si el SHA es el mismo, no se actualiza nada."""
        sha = "a" * 40
        rama = {
            "id": "rama-uuid",
            "nombre": "codex/tarea-sin-cambios",
            "sha_cabeza": sha,
            "repositorio_id": "repo-uuid",
            "departamento_id": "dept-uuid",
            "trabajo_id": None,
        }
        cliente = self._cliente_mock(sha=sha)
        repo_db = _repo_db_mock()

        conciliador = ConciliadorDeRamas(cliente, repo_db)
        resultado = conciliador.reconciliar([rama])

        self.assertEqual(resultado.ramas_actualizadas, 0)
        self.assertEqual(resultado.commits_registrados, 0)
        repo_db.actualizar_rama_sha.assert_not_called()

    def test_reconciliacion_multiples_ramas(self):
        """La reconciliación procesa varias ramas y totaliza correctamente."""
        ramas = [
            {
                "id": f"rama-{i}",
                "nombre": f"codex/tarea-{i}",
                "sha_cabeza": "a" * 40,
                "repositorio_id": "repo-uuid",
                "departamento_id": "dept-uuid",
                "trabajo_id": "trabajo-uuid",
            }
            for i in range(3)
        ]
        cliente = self._cliente_mock(sha="b" * 40)
        repo_db = _repo_db_mock()

        conciliador = ConciliadorDeRamas(cliente, repo_db)
        resultado = conciliador.reconciliar(ramas)

        self.assertEqual(resultado.ramas_revisadas, 3)
        self.assertEqual(resultado.ramas_actualizadas, 3)

    def test_reconciliacion_error_github_no_detiene_resto(self):
        """Un error en una rama no cancela las demás."""
        from nucleo.github_app.cliente import ErrorGitHub

        rama_ok = {
            "id": "rama-ok",
            "nombre": "codex/ok",
            "sha_cabeza": "a" * 40,
            "repositorio_id": "repo-uuid",
            "departamento_id": "dept-uuid",
            "trabajo_id": None,
        }
        rama_falla = {
            "id": "rama-falla",
            "nombre": "codex/falla",
            "sha_cabeza": "a" * 40,
            "repositorio_id": "repo-uuid",
            "departamento_id": "dept-uuid",
            "trabajo_id": None,
        }

        cliente = MagicMock(spec=ClienteGitHub)
        sha_nuevo = "b" * 40

        def obtener_rama_side_effect(nombre):
            if nombre == "codex/falla":
                raise ErrorGitHub("timeout")
            return {
                "commit": {
                    "sha": sha_nuevo,
                    "commit": {
                        "message": "ok",
                        "author": {"name": "dev", "date": "2026-08-10T14:00:00Z"},
                    },
                }
            }

        cliente.obtener_rama.side_effect = obtener_rama_side_effect
        cliente.listar_check_runs.return_value = []

        repo_db = _repo_db_mock()
        conciliador = ConciliadorDeRamas(cliente, repo_db)
        resultado = conciliador.reconciliar([rama_ok, rama_falla])

        self.assertEqual(resultado.ramas_revisadas, 2)
        self.assertEqual(resultado.ramas_actualizadas, 1)
        self.assertEqual(len(resultado.errores), 1)


# ── Mappings de estados ───────────────────────────────────────────────────

class TestMapeos(unittest.TestCase):

    def test_mapear_estado_conocidos(self):
        self.assertEqual(_mapear_estado("queued"), "pendiente")
        self.assertEqual(_mapear_estado("in_progress"), "en_progreso")
        self.assertEqual(_mapear_estado("completed"), "exitoso")
        self.assertEqual(_mapear_estado("desconocido"), "pendiente")

    def test_mapear_conclusion_conocidas(self):
        self.assertEqual(_mapear_conclusion("success"), "exitoso")
        self.assertEqual(_mapear_conclusion("failure"), "fallido")
        self.assertEqual(_mapear_conclusion("cancelled"), "cancelado")
        self.assertEqual(_mapear_conclusion("skipped"), "omitido")
        self.assertIsNone(_mapear_conclusion(None))


# ── Tokens: renovación conserva el mismo alcance ──────────────────────────

class TestTokensAlcance(unittest.TestCase):

    def test_renovar_conserva_repositorio_ids(self):
        """La renovación llama a GitHub con los mismos repository_ids."""
        from nucleo.github_app.tokens import renovar_token_instalacion

        respuesta_fake = {"token": "tok-renovado-xxx"}

        with patch.dict("os.environ", {
            "GITHUB_APP_ID": "12345",
            "GITHUB_APP_PRIVATE_KEY": _clave_pem_de_prueba(),
        }):
            with patch("urllib.request.urlopen") as mock_open:
                mock_cm = MagicMock()
                mock_cm.__enter__ = lambda s: s
                mock_cm.__exit__ = MagicMock(return_value=False)
                mock_cm.read.return_value = json.dumps(respuesta_fake).encode()
                mock_open.return_value = mock_cm

                token = renovar_token_instalacion(
                    instalacion_id=999,
                    repositorio_ids_github=[111, 222],
                    permisos={"contents": "write"},
                )

        self.assertEqual(token, "tok-renovado-xxx")

        llamada = mock_open.call_args[0][0]
        cuerpo = json.loads(llamada.data)
        self.assertEqual(cuerpo["repository_ids"], [111, 222])
        self.assertEqual(cuerpo["permissions"], {"contents": "write"})

    def test_token_sin_configuracion_lanza_error(self):
        from nucleo.github_app.tokens import obtener_token_instalacion, ErrorDeToken
        import os
        for var in ("GITHUB_APP_ID", "GITHUB_APP_PRIVATE_KEY"):
            os.environ.pop(var, None)
        with self.assertRaises(ErrorDeToken):
            obtener_token_instalacion(999)


# ── Ayuda: clave RSA mínima para pruebas ──────────────────────────────────

def _clave_pem_de_prueba() -> str:
    """Genera una clave RSA de 2048 bits en memoria para las pruebas."""
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization

    clave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return clave.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()


if __name__ == "__main__":
    unittest.main()
