"""Registro de proveedores de modelos disponibles.

Un proveedor queda disponible con sólo poner su clave en el entorno: el
catálogo ya conoce la URL base y los modelos habituales de cada uno. No hace
falta configurar nada más.

AWS Bedrock usa la sesión local de AWS CLI. QuantumCore nunca recibe sus
claves: ejecuta ``aws bedrock-runtime converse`` sin pasar por un shell.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from .adaptador_aws_cli import AdaptadorAWSCLI, region_aws, ruta_aws_cli
from .adaptador_compatible_openai import AdaptadorCompatibleOpenAI
from .adaptador_gemini import AdaptadorGemini
from .adaptador_proveedor import AdaptadorDeProveedor


class ProveedorNoRegistrado(KeyError):
    """El proveedor no existe o no tiene credencial configurada."""


@dataclass(frozen=True)
class ProveedorDeclarado:
    codigo: str
    nombre: str
    dialecto: str          # 'compatible_openai', 'gemini', 'vertex' o 'aws_cli'
    url_base: str
    variable_clave: str
    modelos: tuple[str, ...]
    notas: str = ""


CATALOGO: tuple[ProveedorDeclarado, ...] = (
    ProveedorDeclarado(
        codigo="aws-bedrock",
        nombre="Amazon Bedrock vía AWS CLI",
        dialecto="aws_cli",
        url_base="",
        variable_clave="AWS_BEDROCK_REGION",
        # Verificados con una llamada real el 26/08/2026. Bedrock pide el
        # perfil de inferencia («us.») para casi todo: el id pelado del modelo
        # da «on-demand throughput isn't supported». El primero es el que se
        # usa si nadie elige, así que va el barato.
        modelos=(
            "us.amazon.nova-2-lite-v1:0",
            "us.anthropic.claude-haiku-4-5-20251001-v1:0",
            "us.anthropic.claude-sonnet-4-6",
            "amazon.nova-pro-v1:0",
        ),
        notas="Usa la sesión de AWS CLI local; no guarda claves en QuantumCore. "
              "La familia Claude 5 (fable-5, opus-5, sonnet-5) aparece en "
              "list-foundation-models pero da AccessDenied: hay que pedir "
              "acceso por modelo en la consola de Bedrock antes de usarla.",
    ),
    ProveedorDeclarado(
        codigo="groq",
        nombre="Groq",
        dialecto="compatible_openai",
        url_base="https://api.groq.com/openai/v1",
        variable_clave="GROQ_API_KEY",
        modelos=(
            "openai/gpt-oss-120b",
            "llama-3.3-70b-versatile",
            "qwen/qwen3.6-27b",
            "openai/gpt-oss-20b",
            "llama-3.1-8b-instant",
        ),
        notas="El más rápido. Mismo proveedor que el Motor de Voz.",
    ),
    ProveedorDeclarado(
        codigo="omniroute",
        nombre="OmniRoute (pasarela local a proveedores gratis)",
        dialecto="compatible_openai",
        url_base="",  # sale de OMNIROUTE_URL
        variable_clave="OMNIROUTE_URL",
        modelos=(),   # su catálogo vivo rota; el modelo sale de OMNIROUTE_MODELO
        notas="Pasarela propia: un endpoint compatible con OpenAI delante de "
              "cientos de proveedores, muchos gratis. Se instala aparte y "
              "corre local. Qué modelos hay gratis cambia semana a semana, "
              "así que el modelo se declara afuera y no se fija acá.",
    ),
    ProveedorDeclarado(
        codigo="nvidia-nim",
        nombre="NVIDIA NIM",
        dialecto="compatible_openai",
        url_base="https://integrate.api.nvidia.com/v1",
        variable_clave="NVIDIA_API_KEY",
        modelos=(
            "meta/llama-3.3-70b-instruct",
            "deepseek-ai/deepseek-r1",
            "qwen/qwen2.5-coder-32b-instruct",
        ),
        notas="Créditos gratis para empezar. Los ids de modelo van con el "
              "fabricante adelante; confirmarlos en build.nvidia.com.",
    ),
    ProveedorDeclarado(
        codigo="openai",
        nombre="OpenAI",
        dialecto="compatible_openai",
        url_base="https://api.openai.com/v1",
        variable_clave="OPENAI_API_KEY",
        modelos=("gpt-5", "gpt-5-mini", "gpt-4.1", "o4-mini"),
    ),
    ProveedorDeclarado(
        codigo="openrouter",
        nombre="OpenRouter",
        dialecto="compatible_openai",
        url_base="https://openrouter.ai/api/v1",
        variable_clave="OPENROUTER_API_KEY",
        modelos=(
            "anthropic/claude-sonnet-4.5",
            "google/gemini-2.5-pro",
            "openai/gpt-5",
            "meta-llama/llama-3.3-70b-instruct",
        ),
        notas="Puerta única a cientos de modelos, incluidos los de AWS y Oracle.",
    ),
    ProveedorDeclarado(
        codigo="gemini",
        nombre="Google Gemini",
        dialecto="gemini",
        url_base="https://generativelanguage.googleapis.com/v1beta",
        variable_clave="GOOGLE_API_KEY",
        modelos=("gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash"),
    ),
    ProveedorDeclarado(
        codigo="vertex",
        nombre="Google Vertex AI",
        dialecto="vertex",
        url_base="",  # se arma con GCP_PROJECT y GCP_LOCATION
        variable_clave="GCP_ACCESS_TOKEN",
        modelos=("gemini-2.5-flash", "gemini-2.5-pro"),
        notas="Usa los créditos de GCP. El token sale de gcloud y dura una hora.",
    ),
    ProveedorDeclarado(
        codigo="alibaba",
        nombre="Alibaba DashScope",
        dialecto="compatible_openai",
        url_base="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        variable_clave="DASHSCOPE_API_KEY",
        modelos=("qwen-max", "qwen-plus", "qwen-turbo"),
    ),
    ProveedorDeclarado(
        codigo="deepseek",
        nombre="DeepSeek",
        dialecto="compatible_openai",
        url_base="https://api.deepseek.com/v1",
        variable_clave="DEEPSEEK_API_KEY",
        modelos=("deepseek-chat", "deepseek-reasoner"),
    ),
    ProveedorDeclarado(
        codigo="azure",
        nombre="Azure OpenAI",
        dialecto="compatible_openai",
        url_base="",  # sale de AZURE_OPENAI_ENDPOINT
        variable_clave="AZURE_OPENAI_API_KEY",
        modelos=(),   # el modelo es el nombre del despliegue
        notas="Requiere AZURE_OPENAI_ENDPOINT. El modelo es el nombre del despliegue.",
    ),
)

POR_CODIGO = {p.codigo: p for p in CATALOGO}


class RegistroDeProveedores:
    """Descubre qué proveedores tienen credencial y arma su adaptador."""

    def __init__(self, entorno: dict[str, str] | None = None) -> None:
        self._entorno = dict(os.environ) if entorno is None else dict(entorno)
        self._personalizados: dict[str, ProveedorDeclarado] = {}

    # ── Declaración ───────────────────────────────────────────────────────

    def declarar_personalizado(self, proveedor: ProveedorDeclarado) -> None:
        """Agrega un proveedor que no está en el catálogo."""
        if proveedor.dialecto not in {"compatible_openai", "gemini", "vertex", "aws_cli"}:
            raise ValueError(f"dialecto desconocido: {proveedor.dialecto}")
        self._personalizados[proveedor.codigo] = proveedor

    # ── Consulta ──────────────────────────────────────────────────────────

    def _todos(self) -> dict[str, ProveedorDeclarado]:
        return {**POR_CODIGO, **self._personalizados}

    def esta_disponible(self, codigo: str) -> bool:
        declarado = self._todos().get(codigo)
        if declarado is None:
            return False
        if declarado.dialecto == "aws_cli":
            return bool(ruta_aws_cli() and region_aws(self._entorno))
        if not (self._entorno.get(declarado.variable_clave) or "").strip():
            return False
        if codigo == "azure":
            return bool((self._entorno.get("AZURE_OPENAI_ENDPOINT") or "").strip())
        if codigo == "vertex":
            return bool((self._entorno.get("GCP_PROJECT") or "").strip())
        return True

    def listar_disponibles(self) -> list[ProveedorDeclarado]:
        return [p for p in self._todos().values() if self.esta_disponible(p.codigo)]

    def listar_todos(self) -> list[ProveedorDeclarado]:
        """Todos los del catálogo, disponibles o no, para mostrar qué falta."""
        return list(self._todos().values())

    def modelo_por_defecto(self, codigo: str) -> str:
        """Qué modelo usar cuando nadie eligió uno.

        Vive acá y no en el enrutador porque algunos proveedores lo resuelven
        contra el entorno: OmniRoute no puede declarar una lista fija —qué hay
        gratis rota— y Azure llama «modelo» al nombre del despliegue.
        """
        declarado = self._todos().get(codigo)
        if declarado is None:
            raise ProveedorNoRegistrado(codigo)

        if codigo == "omniroute":
            elegido = (self._entorno.get("OMNIROUTE_MODELO") or "").strip()
            if not elegido:
                raise ValueError(
                    "omniroute no declara modelos porque su catálogo de gratis "
                    "rota: poné OMNIROUTE_MODELO en el entorno o pasá uno "
                    "explícito con --modelo"
                )
            return elegido

        if codigo == "azure":
            # En Azure el «modelo» es el nombre del despliegue, que es propio
            # de cada cuenta. Si ya está declarado en el entorno, alcanza.
            despliegue = (self._entorno.get("AZURE_OPENAI_DEPLOYMENT") or "").strip()
            if despliegue:
                return despliegue
            raise ValueError(
                "azure llama «modelo» al nombre del despliegue: poné "
                "AZURE_OPENAI_DEPLOYMENT en el entorno o pasá uno con --modelo"
            )

        if not declarado.modelos:
            raise ValueError(
                f"{codigo} no declara modelos: hay que indicar uno explícito"
            )
        return declarado.modelos[0]

    # ── Construcción del adaptador ────────────────────────────────────────

    def obtener(self, codigo: str) -> AdaptadorDeProveedor:
        declarado = self._todos().get(codigo)
        if declarado is None:
            raise ProveedorNoRegistrado(f"proveedor desconocido: {codigo}")
        if not self.esta_disponible(codigo):
            raise ProveedorNoRegistrado(
                f"{codigo} no tiene credencial: falta {declarado.variable_clave}"
                + (" o AZURE_OPENAI_ENDPOINT" if codigo == "azure" else "")
                + (" o GCP_PROJECT" if codigo == "vertex" else "")
            )

        if declarado.dialecto == "aws_cli":
            return AdaptadorAWSCLI(
                nombre=declarado.codigo,
                region=region_aws(self._entorno),
                perfil=(self._entorno.get("AWS_PROFILE") or "").strip(),
                ejecutable=ruta_aws_cli() or "aws",
            )

        if codigo == "omniroute":
            # La pasarela corre local: la variable declarada es su URL, no una
            # credencial. La clave es opcional y sólo existe si se la protegió.
            return AdaptadorCompatibleOpenAI(
                nombre=declarado.codigo,
                url_base=self._entorno["OMNIROUTE_URL"].strip().rstrip("/"),
                clave=(self._entorno.get("OMNIROUTE_API_KEY") or "local").strip(),
            )

        clave = self._entorno[declarado.variable_clave].strip()

        if declarado.dialecto == "vertex":
            return AdaptadorGemini(
                nombre=declarado.codigo,
                clave=clave,
                proyecto=self._entorno["GCP_PROJECT"].strip(),
                region=(self._entorno.get("GCP_LOCATION") or "us-east4").strip(),
            )

        if declarado.dialecto == "gemini":
            return AdaptadorGemini(
                nombre=declarado.codigo, clave=clave, url_base=declarado.url_base
            )

        url_base = declarado.url_base
        if codigo == "azure":
            punto = self._entorno["AZURE_OPENAI_ENDPOINT"].strip().rstrip("/")
            version = self._entorno.get("AZURE_OPENAI_API_VERSION", "2024-10-21")
            # En Azure el modelo es el nombre del despliegue y va en la
            # ruta, no en el cuerpo. Pegar «/chat/completions» al final de la
            # raíz dejaba la URL sin despliegue y no respondía nunca.
            return AdaptadorCompatibleOpenAI(
                nombre=declarado.codigo,
                url_base=f"{punto}/openai/deployments",
                clave=clave,
                cabeceras_extra={"api-key": clave},
                plantilla_url=(
                    f"{punto}/openai/deployments/{{modelo}}/chat/completions"
                    f"?api-version={version}"
                ),
            )

        return AdaptadorCompatibleOpenAI(
            nombre=declarado.codigo, url_base=url_base, clave=clave
        )
