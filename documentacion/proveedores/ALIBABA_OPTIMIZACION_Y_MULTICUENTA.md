# Alibaba: optimización, certificación y alta de cuentas adicionales

> Estado verificado el 29/08/2026. Este documento no contiene claves, IDs de
> workspace ni endpoints privados completos.

## Resultado real

- Región probada: `ap-southeast-1` (Singapur/internacional).
- El endpoint vivo del workspace listó **164 modelos**.
- La primera pasada certificó 102 modelos por el endpoint de chat.
- La segunda pasada adaptó el mínimo de salida y el formato multimodal:
  **109** respondieron al endpoint de chat.
- Después de excluir imagen, audio, ASR, TTS, embeddings, tiempo real y otros
  modelos especializados, quedaron **95 cerebros elegibles para agentes**.
- El modelo predeterminado para código quedó en `qwen3-coder-flash`.
- El inventario completo, sin secretos, vive en
  `documentacion/proveedores/alibaba.json`.
- La sonda reproducible vive en
  `herramientas/certificar_modelos_alibaba.py`.

Primeros candidatos para trabajo de código según la sonda mínima:

| Orden | Modelo | Latencia observada |
|---:|---|---:|
| 1 | `glm-5.2-fast-preview` | 932 ms |
| 2 | `qwen-coder-plus` | 999 ms |
| 3 | `deepseek-v3.2` | 1072 ms |
| 4 | `qwen3-coder-flash` | 1091 ms |
| 5 | `qwen3-coder-next` | 1191 ms |
| 6 | `qwen3-coder-plus` | 1321 ms |
| 7 | `deepseek-v4-flash` | 1698 ms |
| 8 | `kimi-k2.7-code` | 2020 ms |

La latencia de una respuesta de un token no mide calidad. Sólo confirma acceso,
transporte y una referencia de velocidad. El router debe combinar salud,
capacidad, costo, calidad histórica y tipo de trabajo.

## Errores encontrados y cómo no repetirlos

### 1. Elegir el producto equivocado

Una cuenta internacional de Alibaba Cloud con créditos y una clave estándar de
Model Studio usa **Alibaba Qwen**. `Coding Plan` y `Token Plan` son productos
separados con claves y endpoints propios; las variantes `(China)` corresponden
a China continental.

### 2. Confundir catálogo con acceso

OpenCode puede mostrar modelos desde un catálogo estático aunque la clave, el
endpoint o la cuenta no puedan invocarlos. Un modelo se considera utilizable
sólo después de una respuesta real.

### 3. Pisar el proveedor oficial con una configuración vieja

La configuración global declaraba un proveedor personalizado `alibaba` con:

```text
${DASHSCOPE_URL}
${DASHSCOPE_API_KEY}
```

OpenCode no usa esa sintaxis; su sustitución es `{env:NOMBRE}`. Además Desktop
no carga automáticamente el `.env.local` del repositorio. Esa superposición se
retiró y se dejó activo el proveedor oficial conectado mediante `/connect`.

### 4. Clave y endpoint de regiones o workspaces distintos

Las claves identificadas por Alibaba como claves de workspace pertenecen a un
workspace concreto. La URL tiene que ser la que
muestra ese mismo workspace y la misma región. No se persiste la URL completa
en Git; vive en la bóveda/entorno privado como `DASHSCOPE_URL`.

### 5. Probar desde la raíz federada

Una sonda local desde la raíz de Dominus cargó instrucciones, skills, memoria y
proyecto: casi **39.000 tokens de entrada** para obtener cinco de salida.

Toda prueba de modelo debe correr desde un directorio vacío, sin instrucciones
de proyecto, memoria, Graphify, plugins, MCP, herramientas, LSP ni historial.
El contexto completo se entrega sólo al worker elegido para un trabajo real.

### 6. Compartir la base de Desktop con sondas CLI

Desktop quedó en `Pensando` y el registro mostró `ERR_SQLITE_ERROR` con
`prompt_async failed` mientras un CLI local usaba el mismo almacenamiento.
Desktop y las sondas no deben compartir perfil de datos. Las sondas y workers
corren con `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME` y
`XDG_CACHE_HOME` aislados; la ejecución normal vive en Oracle.

### 7. OpenCode Oracle se detenía antes de llamar al modelo

Incluso con perfil mínimo, OpenCode ARM64 agotó 90 segundos durante su
inicialización. La API directa de Alibaba respondió correctamente. Por eso la
certificación masiva usa el transporte directo y sólo después se valida una
muestra mediante OpenCode. El arranque headless de OpenCode queda como problema
separado: no se marca arreglado por el éxito de la API.

### 8. Una sonda demasiado mínima también puede mentir

Varios modelos exigen al menos 10 tokens de salida; otros requieren que
`messages[].content` sea una lista multimodal. La primera pasada con
`max_tokens=1` produjo falsos negativos. La herramienta reintenta sólo esos
casos con 10 tokens o contenido de texto estructurado y conserva los éxitos
previos para no duplicar gasto.

### 9. No todo modelo es un cerebro de agentes

Imagen, edición, voz, ASR, TTS, embeddings y tiempo real pueden estar activos,
pero no deben entrar al router de código. Se inventarían rutas incorrectas y se
confundiría `no_chat` con una caída. Quedan en el inventario con su capacidad y
tendrán sondas específicas cuando el departamento correspondiente las necesite.

## Procedimiento de certificación

1. Crear o rotar la clave en Model Studio sin pegarla en chats, logs o Git.
2. Guardar la clave en la bóveda bajo una cuenta identificable.
3. Guardar el endpoint del mismo workspace y región.
4. Entregar al worker únicamente esa credencial, con permisos `600`.
5. Consultar `/models` en vivo.
6. Probar modelos concurrentemente con contexto mínimo, tiempo máximo y salida
   limitada.
7. Reintentar sólo falsos negativos de formato conocidos.
8. Persistir estado, HTTP, latencia, fecha y detalle sanitizado.
9. Filtrar por capacidad antes de habilitar el modelo para agentes.
10. Hacer que el registro y el router consuman el inventario certificado.
11. Repetir periódicamente; un éxito histórico no equivale a salud actual.

## Alta de una segunda cuenta Alibaba

Una cuenta adicional no debe sobrescribir `alibaba`. Debe registrarse como una
cuenta independiente dentro de la misma familia de proveedor.

Identidad mínima por cuenta:

- `proveedor_familia`: `alibaba`;
- `cuenta_codigo`: por ejemplo `alibaba-creditos-2`;
- alias humano y región;
- referencia al secreto en la bóveda, nunca su valor;
- referencia al endpoint privado;
- estado, última sonda y vencimiento si aplica;
- saldo/cuota cuando Alibaba exponga una API autorizada;
- inventario certificado propio;
- departamentos permitidos y prioridad de costo.

La persistencia objetivo es:

```text
certificaciones/
└── alibaba/
    ├── cuenta-creditos-1.json
    └── cuenta-creditos-2.json
```

El router elige primero la **cuenta** y después el **modelo**. Si una cuenta
falla o agota cuota, pasa a otra cuenta saludable sin mezclar claves ni
métricas. OpenCode también necesita IDs de proveedor distintos o perfiles
aislados; una segunda clave guardada bajo el mismo ID reemplazaría la primera.

## Registro vivo en el panel

El panel de proveedores debe unificar inventario, salud y uso real. Por cada
cuenta, proveedor y modelo mostrará:

- estado actual y fecha de última verificación;
- latencia reciente y tasa de éxito/error;
- modelos listados, probados, habilitados y especializados;
- llamadas, tokens de entrada/salida y costo/créditos;
- trabajos completados, fallidos y reintentados;
- departamentos y agentes que lo usaron;
- capacidades/habilidades observadas;
- mejor uso recomendado: código rápido, razonamiento, visión, voz, pruebas;
- límites, cuota, enfriamiento y siguiente alternativa de fallback;
- historial por hora, día, semana y mes.

La presencia de una credencial nunca debe pintar verde. `Saludable` requiere
una respuesta real reciente. El panel no lee secretos ni los envía al browser:
consume métricas y referencias sanitizadas desde QuantumCore.
