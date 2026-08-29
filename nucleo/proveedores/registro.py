"""Registro de proveedores de modelos disponibles.

Un proveedor queda disponible con sólo poner su clave en el entorno: el
catálogo ya conoce la URL base y los modelos habituales de cada uno. No hace
falta configurar nada más.

AWS Bedrock usa la sesión local de AWS CLI. QuantumCore nunca recibe sus
claves: ejecuta ``aws bedrock-runtime converse`` sin pasar por un shell.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from pathlib import Path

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
    # Config propia de una cuenta puntual. No es secreto -mismo criterio que
    # ya usa `url_base`-, así que se declara acá directo y no en una variable
    # de entorno. Vacío cae al valor compartido de siempre: las cuentas del
    # catálogo de hoy no declaran nada de esto y no cambian de comportamiento.
    perfil: str = ""             # aws_cli: perfil de la AWS CLI
    region: str = ""             # aws_cli: si no, sale de AWS_BEDROCK_REGION/…
    proyecto_gcp: str = ""       # vertex: si no, sale de GCP_PROJECT
    ubicacion_gcp: str = ""      # vertex: si no, sale de GCP_LOCATION
    es_azure: bool = False       # compatible_openai con forma de despliegue Azure
    endpoint_azure: str = ""     # si no, sale de AZURE_OPENAI_ENDPOINT
    despliegue_azure: str = ""   # si no, sale de AZURE_OPENAI_DEPLOYMENT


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
        # Verificados con `list-foundation-models` contra la cuenta real
        # 868733234966 el 27/08. Los ids con perfil «us.» dan AccessDenied en
        # esta cuenta: los que tiene concedidos son los pelados. Qué modelos
        # ve cada cuenta de AWS es distinto, así que esto se confirma por
        # cuenta y no se copia de otra.
        modelos=(
            "amazon.nova-lite-v1:0",
            "amazon.nova-micro-v1:0",
            "amazon.nova-pro-v1:0",
            "anthropic.claude-3-haiku-20240307-v1:0",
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
        codigo="bynara",
        nombre="Bynara (NaraRouter)",
        dialecto="compatible_openai",
        url_base="https://router.bynara.id/v1",
        variable_clave="BYNARA_API_KEY",
        modelos=(),   # su catálogo rota; el modelo sale de BYNARA_MODELO
        notas="Router con nivel gratuito amplio y límite de peticiones por "
              "minuto estricto. Igual que OmniRoute, el modelo se declara "
              "afuera porque qué hay gratis cambia seguido.",
    ),
    ProveedorDeclarado(
        codigo="azure-vps",
        nombre="Azure OpenAI (cuenta quantumhive.vps, con crédito de prueba)",
        dialecto="compatible_openai",
        url_base="",
        variable_clave="AZURE_VPS_API_KEY",
        modelos=(),
        # Segunda cuenta de Azure, aparte de la del catálogo. Es exactamente
        # para lo que existe el multi-cuenta: dos suscripciones reales, cada
        # una con su endpoint y su clave, sin pisarse.
        es_azure=True,
        endpoint_azure="https://quantumhivevps-7324-resource.openai.azure.com",
        despliegue_azure="gpt-41-mini",
        notas="westus3. gpt-5.x y gpt-4.1 tienen cuota 0 en esta suscripción: "
              "hay que pedir cuota en el portal antes de poder desplegarlos.",
    ),
    ProveedorDeclarado(
        codigo="cerebras",
        nombre="Cerebras Cloud",
        dialecto="compatible_openai",
        url_base="https://api.cerebras.ai/v1",
        variable_clave="CEREBRAS_API_KEY",
        # Verificados contra la cuenta real el 27/08: la API sólo lista
        # estos dos. Los nombres del sitio público no coinciden.
        modelos=("gemma-4-31b", "gpt-oss-120b"),
        notas="Hardware propio: el más rápido de todos por lejos. Nivel "
              "gratuito amplio con límite de peticiones por minuto.",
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
        # Verificados contra la cuenta real el 27/08. El primero es el que se
        # usa si nadie elige, así que va uno gratis: los de pago devuelven 402
        # sin crédito cargado, y los `:free` que uno supone por el nombre
        # («llama-3.3-70b-instruct:free») directamente no existen -dan 404-.
        # La lista viva sale de GET /models filtrando precio 0.
        modelos=(
            "nvidia/nemotron-3-ultra-550b-a55b:free",
            "minimax/minimax-m3:free",
            "z-ai/glm-5.2:free",
            "anthropic/claude-sonnet-4.5",
            "openai/gpt-5",
        ),
        notas="Puerta única a cientos de modelos. Tiene ~21 gratis de verdad, "
              "pero sus nombres rotan: confirmarlos con GET /v1/models antes "
              "de fijar uno. Los de pago exigen crédito cargado.",
    ),
    ProveedorDeclarado(
        codigo="gemini",
        nombre="Google Gemini",
        dialecto="gemini",
        url_base="https://generativelanguage.googleapis.com/v1beta",
        variable_clave="GOOGLE_API_KEY",
        # Los 2.5 ya no se entregan a claves nuevas: Google devuelve 404
        # diciendo textualmente que hay que pasar a los 3.x. Verificado
        # el 27/08 contra la API real.
        modelos=("gemini-3.6-flash", "gemini-3.1-pro-preview",
                 "gemini-3.1-flash-lite", "gemini-pro-latest"),
    ),
    ProveedorDeclarado(
        codigo="gemini-vps",
        nombre="Google AI Studio (cuenta quantumhive.vps)",
        dialecto="gemini",
        url_base="https://generativelanguage.googleapis.com/v1beta",
        variable_clave="GOOGLE_VPS_API_KEY",
        modelos=("gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-pro-latest"),
        notas="Segunda cuenta de AI Studio. La primera (ceo@) quedó con el "
              "proyecto bloqueado -«project has been denied access»- y cuota "
              "en cero, así que ésta es la que conviene probar primero.",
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
        # Cada workspace de Model Studio tiene su PROPIO endpoint, no el
        # global: con la URL genérica la misma clave da 401. Sale de
        # DASHSCOPE_URL, que es lo que muestra el panel del workspace.
        url_base="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        variable_clave="DASHSCOPE_API_KEY",
        modelos=("qwen-plus", "qwen-max", "qwen-turbo", "qwen3-coder-plus"),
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
        es_azure=True,
    ),
)

POR_CODIGO = {p.codigo: p for p in CATALOGO}

PREFERENCIA_ALIBABA_CODIGO = (
    "qwen3-coder-flash",
    "qwen-coder-plus",
    "qwen3-coder-next",
    "qwen3-coder-plus",
    "qwen3-coder-480b-a35b-instruct",
    "qwen3.8-flash",
    "deepseek-v3.2",
    "glm-5.2-fast-preview",
    "kimi-k2.7-code",
    "qwen-plus",
)

MARCAS_DE_MODELO_ESPECIALIZADO = (
    "image",
    "audio",
    "asr",
    "tts",
    "embedding",
    "realtime",
    "livetranslate",
    "tingwu",
    "wan2",
    "z-image",
)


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
        todos = {**POR_CODIGO, **self._personalizados}
        alibaba = todos.get("alibaba")
        certificados = self._modelos_certificados_para_agentes("alibaba")
        if alibaba is not None and certificados is not None:
            todos["alibaba"] = replace(alibaba, modelos=certificados)
        return todos

    def _modelos_certificados_para_agentes(
        self,
        codigo: str,
    ) -> tuple[str, ...] | None:
        """Carga un inventario vivo; ``None`` conserva el catálogo embebido."""

        raiz = (
            self._entorno.get("QUANTUMCORE_CERTIFICACIONES_DIR")
            or str(Path.home() / ".local/share/quantumcore/certificaciones")
        )
        ruta = Path(raiz) / f"{codigo}.json"
        if not ruta.is_file():
            return None
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if datos.get("proveedor") != codigo:
            return None
        modelos = {
            str(item["modelo"])
            for item in datos.get("resultados", [])
            if isinstance(item, dict)
            and item.get("modelo")
            and item.get("estado") == "listo_chat"
            and item.get("http") == 200
            and not any(
                marca in str(item["modelo"]).lower()
                for marca in MARCAS_DE_MODELO_ESPECIALIZADO
            )
        }
        preferidos = [modelo for modelo in PREFERENCIA_ALIBABA_CODIGO if modelo in modelos]
        restantes = sorted(modelos.difference(preferidos))
        return tuple([*preferidos, *restantes])

    def esta_disponible(self, codigo: str) -> bool:
        declarado = self._todos().get(codigo)
        if declarado is None:
            return False
        if declarado.dialecto == "aws_cli":
            region = declarado.region or region_aws(self._entorno)
            return bool(ruta_aws_cli() and region)
        if not (self._entorno.get(declarado.variable_clave) or "").strip():
            return False
        if declarado.es_azure:
            return bool(
                declarado.endpoint_azure
                or (self._entorno.get("AZURE_OPENAI_ENDPOINT") or "").strip()
            )
        if declarado.dialecto == "vertex":
            return bool(
                declarado.proyecto_gcp or (self._entorno.get("GCP_PROJECT") or "").strip()
            )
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

        if codigo in ("omniroute", "bynara"):
            variable = f"{codigo.upper()}_MODELO"
            elegido = (self._entorno.get(variable) or "").strip()
            if not elegido:
                raise ValueError(
                    f"{codigo} no declara modelos porque su catálogo de gratis "
                    f"rota: poné {variable} en el entorno o pasá uno "
                    "explícito con --modelo"
                )
            return elegido

        if declarado.es_azure:
            # En Azure el «modelo» es el nombre del despliegue, que es propio
            # de cada cuenta. Si ya está declarado -acá o en el entorno-, alcanza.
            despliegue = (
                declarado.despliegue_azure or self._entorno.get("AZURE_OPENAI_DEPLOYMENT") or ""
            ).strip()
            if despliegue:
                return despliegue
            raise ValueError(
                f"{codigo} llama «modelo» al nombre del despliegue: declará "
                "despliegue_azure, poné AZURE_OPENAI_DEPLOYMENT en el entorno, "
                "o pasá uno con --modelo"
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
                + (" o AZURE_OPENAI_ENDPOINT" if declarado.es_azure and not declarado.endpoint_azure else "")
                + (" o GCP_PROJECT" if declarado.dialecto == "vertex" and not declarado.proyecto_gcp else "")
            )

        if declarado.dialecto == "aws_cli":
            return AdaptadorAWSCLI(
                nombre=declarado.codigo,
                region=declarado.region or region_aws(self._entorno),
                perfil=declarado.perfil or (self._entorno.get("AWS_PROFILE") or "").strip(),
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

        if codigo == "alibaba":
            propia = (self._entorno.get("DASHSCOPE_URL") or "").strip().rstrip("/")
            return AdaptadorCompatibleOpenAI(
                nombre=declarado.codigo,
                url_base=propia or declarado.url_base,
                clave=clave,
            )

        if declarado.dialecto == "vertex":
            return AdaptadorGemini(
                nombre=declarado.codigo,
                clave=clave,
                proyecto=(declarado.proyecto_gcp or self._entorno["GCP_PROJECT"]).strip(),
                region=(declarado.ubicacion_gcp or self._entorno.get("GCP_LOCATION") or "us-east4").strip(),
            )

        if declarado.dialecto == "gemini":
            return AdaptadorGemini(
                nombre=declarado.codigo, clave=clave, url_base=declarado.url_base
            )

        url_base = declarado.url_base
        if declarado.es_azure:
            punto = (
                declarado.endpoint_azure or self._entorno["AZURE_OPENAI_ENDPOINT"]
            ).strip().rstrip("/")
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
