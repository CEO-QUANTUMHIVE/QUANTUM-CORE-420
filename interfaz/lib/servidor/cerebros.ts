import "server-only";

import { execFile } from "node:child_process";
import { promisify } from "node:util";

/**
 * Router de cerebros de Dominus.
 *
 * Un cerebro queda disponible con su configuración en el entorno: el catálogo
 * ya sabe la URL y los modelos de cada proveedor. Casi todos hablan el dialecto
 * de OpenAI; Gemini/Vertex y AWS CLI tienen caminos propios.
 *
 * Espeja `nucleo/proveedores/` de Python. Están los dos porque el chat corre
 * en Node y los agentes corren en Python; ninguno llama al otro.
 */

export type Rol = "sistema" | "usuario" | "asistente";
export type Mensaje = { rol: Rol; contenido: string };

export type Cerebro = {
  codigo: string;
  nombre: string;
  dialecto: "compatible_openai" | "gemini" | "vertex" | "aws_cli";
  urlBase: string;
  variableClave: string;
  modelos: string[];
  notas?: string;
};

export const CATALOGO: Cerebro[] = [
  {
    codigo: "aws-bedrock",
    nombre: "Amazon Bedrock vía AWS CLI",
    dialecto: "aws_cli",
    urlBase: "",
    variableClave: "AWS_BEDROCK_REGION",
    modelos: [
      "amazon.nova-2-lite-v1:0",
      "global.anthropic.claude-sonnet-4-6",
      "global.anthropic.claude-haiku-4-5",
      "amazon.nova-pro-v1:0",
    ],
    notas: "Usa la sesión de AWS CLI del servidor; no guarda claves en QuantumCore.",
  },
  {
    codigo: "groq",
    nombre: "Groq",
    dialecto: "compatible_openai",
    urlBase: "https://api.groq.com/openai/v1",
    variableClave: "GROQ_API_KEY",
    modelos: [
      "openai/gpt-oss-120b",
      "llama-3.3-70b-versatile",
      "qwen/qwen3.6-27b",
      "openai/gpt-oss-20b",
      "llama-3.1-8b-instant",
    ],
    notas: "El más rápido. Mismo proveedor que el Motor de Voz.",
  },
  {
    codigo: "openai",
    nombre: "OpenAI",
    dialecto: "compatible_openai",
    urlBase: "https://api.openai.com/v1",
    variableClave: "OPENAI_API_KEY",
    modelos: ["gpt-5", "gpt-5-mini", "gpt-4.1", "o4-mini"],
  },
  {
    codigo: "openrouter",
    nombre: "OpenRouter",
    dialecto: "compatible_openai",
    urlBase: "https://openrouter.ai/api/v1",
    variableClave: "OPENROUTER_API_KEY",
    modelos: [
      "anthropic/claude-sonnet-4.5",
      "google/gemini-2.5-pro",
      "openai/gpt-5",
      "meta-llama/llama-3.3-70b-instruct",
    ],
    notas: "Puerta única a cientos de modelos, incluidos los de AWS y Oracle.",
  },
  {
    codigo: "gemini",
    nombre: "Google Gemini",
    dialecto: "gemini",
    urlBase: "https://generativelanguage.googleapis.com/v1beta",
    variableClave: "GOOGLE_API_KEY",
    modelos: ["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash"],
  },
  {
    codigo: "vertex",
    nombre: "Google Vertex AI",
    dialecto: "vertex",
    urlBase: "",
    variableClave: "GCP_ACCESS_TOKEN",
    modelos: ["gemini-2.5-flash", "gemini-2.5-pro"],
    notas: "Usa los créditos de GCP. El token sale de gcloud y dura una hora.",
  },
  {
    codigo: "azure",
    nombre: "Azure OpenAI",
    dialecto: "compatible_openai",
    urlBase: "",
    variableClave: "AZURE_OPENAI_API_KEY",
    modelos: [],
    notas: "El modelo es el nombre del despliegue de tu recurso Azure.",
  },
  {
    codigo: "alibaba",
    nombre: "Alibaba DashScope",
    dialecto: "compatible_openai",
    urlBase: "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    variableClave: "DASHSCOPE_API_KEY",
    modelos: ["qwen-max", "qwen-plus", "qwen-turbo"],
  },
  {
    codigo: "deepseek",
    nombre: "DeepSeek",
    dialecto: "compatible_openai",
    urlBase: "https://api.deepseek.com/v1",
    variableClave: "DEEPSEEK_API_KEY",
    modelos: ["deepseek-chat", "deepseek-reasoner"],
  },
];

export const PREFERENCIA = ["groq", "aws-bedrock", "vertex", "azure", "alibaba", "gemini", "openrouter", "deepseek", "openai"];

export class ErrorDeCerebro extends Error {}

function clave(cerebro: Cerebro): string {
  return (process.env[cerebro.variableClave] ?? "").trim();
}

function regionAws(): string {
  return (
    process.env.AWS_BEDROCK_REGION
    ?? process.env.AWS_REGION
    ?? process.env.AWS_DEFAULT_REGION
    ?? ""
  ).trim();
}

/**
 * El panel corre sobre el entorno aislado de Cloudflare, que no implementa
 * `child_process`: al invocar la AWS CLI devuelve «The child_process.execFile
 * method is not implemented» y el chat cae a la alternativa. Ofrecer Bedrock
 * en el selector sería mentir, así que se pide decir explícitamente que el
 * servidor sí puede lanzar procesos —corriendo bajo Node pelado, por ejemplo—.
 *
 * El camino que funcionaría en cualquier runtime es hablarle a Bedrock por
 * HTTP firmando con SigV4, sin CLI. Todavía no está hecho.
 */
function puedeLanzarProcesos(): boolean {
  return (process.env.PANEL_AWS_CLI ?? "").trim() === "1";
}

export function estaDisponible(cerebro: Cerebro): boolean {
  if (cerebro.dialecto === "aws_cli") {
    return puedeLanzarProcesos() && regionAws().length > 0;
  }
  if (clave(cerebro).length === 0) return false;
  // Azure y Vertex necesitan además saber contra qué recurso hablan.
  if (cerebro.codigo === "azure") return (process.env.AZURE_OPENAI_ENDPOINT ?? "").trim().length > 0;
  if (cerebro.codigo === "vertex") return (process.env.GCP_PROJECT ?? "").trim().length > 0;
  return true;
}

export function cerebrosDisponibles(): Cerebro[] {
  return CATALOGO.filter(estaDisponible);
}

export function catalogoConEstado() {
  return CATALOGO.map((c) => ({
    codigo: c.codigo,
    nombre: c.nombre,
    modelos: c.modelos,
    notas: c.notas ?? "",
    disponible: estaDisponible(c),
    variable_clave: c.variableClave,
  }));
}

export function elegir(codigo?: string | null, modelo?: string | null) {
  let cerebro: Cerebro | undefined;
  if (codigo) {
    cerebro = CATALOGO.find((c) => c.codigo === codigo);
    if (!cerebro) throw new ErrorDeCerebro(`cerebro desconocido: ${codigo}`);
    if (!estaDisponible(cerebro)) {
      const falta = cerebro.dialecto === "aws_cli"
        ? "falta AWS_BEDROCK_REGION y una sesión iniciada con `aws login`"
        : `falta ${cerebro.variableClave}`;
      throw new ErrorDeCerebro(`${codigo} no está disponible: ${falta}`);
    }
  } else {
    for (const preferido of PREFERENCIA) {
      const candidato = CATALOGO.find((c) => c.codigo === preferido);
      if (candidato && estaDisponible(candidato)) {
        cerebro = candidato;
        break;
      }
    }
  }
  if (!cerebro) {
    throw new ErrorDeCerebro("ningún cerebro tiene credencial configurada");
  }
  return { cerebro, modelo: modelo || modeloPorDefecto(cerebro) };
}

/**
 * Qué modelo usar cuando nadie eligió uno.
 *
 * Azure no puede declarar una lista fija: su «modelo» es el nombre del
 * despliegue y es propio de cada cuenta. Sin esto salía `undefined` en la
 * ruta y Azure devolvía `DeploymentNotFound`.
 */
export function modeloPorDefecto(cerebro: Cerebro): string {
  if (cerebro.codigo === "azure") {
    return (process.env.AZURE_OPENAI_DEPLOYMENT ?? "").trim();
  }
  return cerebro.modelos[0] ?? "";
}

const ROLES_API: Record<Rol, string> = {
  sistema: "system",
  usuario: "user",
  asistente: "assistant",
};

const ejecutarArchivo = promisify(execFile);

async function conversarAwsCli(
  cerebro: Cerebro,
  mensajes: Mensaje[],
  modelo: string,
  temperatura: number,
) {
  const sistema = mensajes
    .filter((mensaje) => mensaje.rol === "sistema")
    .map((mensaje) => ({ text: mensaje.contenido }));
  const turnos = mensajes
    .filter((mensaje) => mensaje.rol !== "sistema")
    .map((mensaje) => ({
      role: mensaje.rol === "asistente" ? "assistant" : "user",
      content: [{ text: mensaje.contenido }],
    }));
  if (turnos.length === 0) throw new ErrorDeCerebro("aws-bedrock: conversación vacía");

  const cuerpo: Record<string, unknown> = {
    modelId: modelo,
    messages: turnos,
    inferenceConfig: { temperature: Math.max(0, Math.min(temperatura, 1)), maxTokens: 2048 },
  };
  if (sistema.length > 0) cuerpo.system = sistema;

  const argumentos = [
    "bedrock-runtime", "converse",
    "--cli-input-json", JSON.stringify(cuerpo),
    "--region", regionAws(),
    "--output", "json",
    "--no-cli-pager",
  ];
  const perfil = (process.env.AWS_PROFILE ?? "").trim();
  if (perfil) argumentos.push("--profile", perfil);

  let salida: string;
  try {
    const resultado = await ejecutarArchivo("aws", argumentos, {
      encoding: "utf8",
      timeout: 120_000,
      maxBuffer: 4 * 1024 * 1024,
      windowsHide: true,
    });
    salida = resultado.stdout;
  } catch (fallo) {
    const error = fallo as Error & { stderr?: string };
    const detalle = (error.stderr || error.message || "error sin detalle").trim().slice(0, 800);
    throw new ErrorDeCerebro(
      `aws-bedrock: ${detalle}. Verificá AWS_BEDROCK_REGION y ejecutá \`aws login\`.`,
    );
  }

  let datos: {
    output?: { message?: { content?: { text?: string }[] } };
    usage?: { inputTokens?: number; outputTokens?: number };
  };
  try {
    datos = JSON.parse(salida) as typeof datos;
  } catch {
    throw new ErrorDeCerebro("aws-bedrock: la AWS CLI devolvió JSON inválido");
  }
  const texto = datos.output?.message?.content?.map((parte) => parte.text ?? "").join("") ?? "";
  if (!texto) throw new ErrorDeCerebro("aws-bedrock: respuesta sin texto");
  return {
    texto,
    modelo,
    tokens_entrada: datos.usage?.inputTokens ?? 0,
    tokens_salida: datos.usage?.outputTokens ?? 0,
  };
}

/**
 * A dónde se le habla al proveedor.
 *
 * En Azure el «modelo» es el nombre del despliegue y va **adentro** de la
 * ruta, no en el cuerpo. Además su raíz sale del entorno, así que pegarle
 * `/chat/completions` a un `urlBase` vacío daba `/chat/completions` pelado:
 * una URL inválida. El chat caía a la alternativa y Azure figuraba conectado
 * sin haber contestado nunca.
 */
function destinoDe(cerebro: Cerebro, modelo: string): string {
  if (cerebro.codigo === "azure") {
    const punto = (process.env.AZURE_OPENAI_ENDPOINT ?? "").trim().replace(/\/$/, "");
    const version = (process.env.AZURE_OPENAI_API_VERSION ?? "2024-10-21").trim();
    return `${punto}/openai/deployments/${modelo}/chat/completions?api-version=${version}`;
  }
  return `${cerebro.urlBase.replace(/\/$/, "")}/chat/completions`;
}

/** Azure no usa `Authorization: Bearer`, usa su propia cabecera `api-key`. */
function cabecerasDe(cerebro: Cerebro): Record<string, string> {
  const comunes = { "content-type": "application/json" };
  if (cerebro.codigo === "azure") {
    return { ...comunes, "api-key": clave(cerebro) };
  }
  return { ...comunes, authorization: `Bearer ${clave(cerebro)}` };
}

async function conversarCompatible(
  cerebro: Cerebro,
  mensajes: Mensaje[],
  modelo: string,
  temperatura: number,
) {
  const respuesta = await fetch(destinoDe(cerebro, modelo), {
    method: "POST",
    headers: cabecerasDe(cerebro),
    body: JSON.stringify({
      model: modelo,
      messages: mensajes.map((m) => ({ role: ROLES_API[m.rol], content: m.contenido })),
      temperature: temperatura,
    }),
    cache: "no-store",
  });

  if (!respuesta.ok) {
    const detalle = (await respuesta.text()).slice(0, 400);
    throw new ErrorDeCerebro(`${cerebro.codigo}_${respuesta.status}: ${detalle}`);
  }

  const datos = (await respuesta.json()) as {
    model?: string;
    choices?: { message?: { content?: string } }[];
    usage?: { prompt_tokens?: number; completion_tokens?: number };
  };
  const texto = datos.choices?.[0]?.message?.content;
  if (typeof texto !== "string") {
    throw new ErrorDeCerebro(`${cerebro.codigo}: respuesta sin texto`);
  }
  return {
    texto,
    modelo: datos.model ?? modelo,
    tokens_entrada: datos.usage?.prompt_tokens ?? 0,
    tokens_salida: datos.usage?.completion_tokens ?? 0,
  };
}

async function conversarGemini(
  cerebro: Cerebro,
  mensajes: Mensaje[],
  modelo: string,
  temperatura: number,
) {
  const sistema = mensajes.filter((m) => m.rol === "sistema").map((m) => m.contenido);
  const turnos = mensajes
    .filter((m) => m.rol !== "sistema")
    .map((m) => ({
      role: m.rol === "asistente" ? "model" : "user",
      parts: [{ text: m.contenido }],
    }));

  const cuerpo: Record<string, unknown> = {
    contents: turnos,
    generationConfig: { temperature: temperatura },
  };
  if (sistema.length > 0) {
    cuerpo.systemInstruction = { parts: [{ text: sistema.join("\n\n") }] };
  }

  // Vertex habla el mismo dialecto que Gemini; cambian la URL y la
  // autenticación. Gemini usa su clave; Vertex, un token de gcloud.
  const esVertex = cerebro.dialecto === "vertex";
  const proyecto = (process.env.GCP_PROJECT ?? "").trim();
  const region = (process.env.GCP_LOCATION ?? "us-east4").trim();

  const url = esVertex
    ? `https://${region}-aiplatform.googleapis.com/v1/projects/${proyecto}/locations/${region}/publishers/google/models/${encodeURIComponent(modelo)}:generateContent`
    : `${cerebro.urlBase.replace(/\/$/, "")}/models/${encodeURIComponent(modelo)}:generateContent`;

  const respuesta = await fetch(url, {
    method: "POST",
    headers: esVertex
      ? { authorization: `Bearer ${clave(cerebro)}`, "content-type": "application/json" }
      : { "x-goog-api-key": clave(cerebro), "content-type": "application/json" },
    body: JSON.stringify(cuerpo),
    cache: "no-store",
  });

  if (!respuesta.ok) {
    const detalle = (await respuesta.text()).slice(0, 400);
    const pista = esVertex && respuesta.status === 401
      ? " — el token de gcloud vence en una hora; reiniciá el panel"
      : "";
    throw new ErrorDeCerebro(`${cerebro.codigo}_${respuesta.status}: ${detalle}${pista}`);
  }

  const datos = (await respuesta.json()) as {
    candidates?: { content?: { parts?: { text?: string }[] } }[];
    promptFeedback?: { blockReason?: string };
    usageMetadata?: { promptTokenCount?: number; candidatesTokenCount?: number };
  };
  const partes = datos.candidates?.[0]?.content?.parts ?? [];
  const texto = partes.map((p) => p.text ?? "").join("");
  if (!texto) {
    const motivo = datos.promptFeedback?.blockReason;
    throw new ErrorDeCerebro(`${cerebro.codigo}: sin texto${motivo ? ` (bloqueado: ${motivo})` : ""}`);
  }
  return {
    texto,
    modelo,
    tokens_entrada: datos.usageMetadata?.promptTokenCount ?? 0,
    tokens_salida: datos.usageMetadata?.candidatesTokenCount ?? 0,
  };
}

/**
 * Conversa con el cerebro elegido. Si falla y hay alternativa, la usa y
 * devuelve el aviso: una degradación silenciosa esconde el problema.
 */
export async function conversar(
  mensajes: Mensaje[],
  codigo?: string | null,
  modelo?: string | null,
  temperatura = 0.7,
) {
  const inicial = elegir(codigo, modelo);
  const candidatos = [inicial];

  for (const preferido of PREFERENCIA) {
    if (preferido === inicial.cerebro.codigo) continue;
    const alternativo = CATALOGO.find((c) => c.codigo === preferido);
    if (alternativo && estaDisponible(alternativo)) {
      candidatos.push({ cerebro: alternativo, modelo: modeloPorDefecto(alternativo) });
    }
  }

  const motivos: string[] = [];
  for (const candidato of candidatos) {
    try {
      const salida =
        candidato.cerebro.dialecto === "aws_cli"
          ? await conversarAwsCli(candidato.cerebro, mensajes, candidato.modelo, temperatura)
          : candidato.cerebro.dialecto === "gemini" || candidato.cerebro.dialecto === "vertex"
          ? await conversarGemini(candidato.cerebro, mensajes, candidato.modelo, temperatura)
          : await conversarCompatible(candidato.cerebro, mensajes, candidato.modelo, temperatura);
      return {
        ...salida,
        proveedor: candidato.cerebro.codigo,
        alternativas_usadas: motivos.length > 0 ? motivos : undefined,
      };
    } catch (error) {
      motivos.push(error instanceof Error ? error.message : String(error));
    }
  }

  throw new ErrorDeCerebro(motivos.join(" | ") || "ningún cerebro respondió");
}
