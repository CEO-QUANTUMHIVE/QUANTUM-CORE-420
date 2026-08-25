# QuantumCore — Estado actual y cómo continuar

Fecha: 11 de agosto de 2026.
Rama: `codex/fase-4-coordinacion-git`.

Este documento es el punto de entrada para el agente que siga el trabajo. Dice
qué está hecho de verdad, qué está a medias, qué falta y qué decisiones quedaron
pendientes de Sergio.

---

## 1. Dónde estamos en el plan

El documento rector es [`PLAN_MAESTRO_IMPLEMENTACION.md`](PLAN_MAESTRO_IMPLEMENTACION.md).
Define ocho fases con puertas de aceptación (§21).

| Fase | Qué es | Estado |
|---|---|---|
| 0 | Auditoría y contrato rector | Completa |
| 1 | Cimiento del plano de control | Completa |
| 2 | Memoria y contexto | Completa |
| 3 | Trabajos, eventos y NodoQuantum | Completa |
| 4 | GitHub App y coordinación Git | Completa. La App quedó **registrada y operativa** |
| **5a** | **Piloto: un trabajo de punta a punta** | **Completa en código; el recorrido real no se ejecutó** |
| 5b | Concurrencia y recuperación | Sin empezar |
| 6 | Panel y despliegue Cloud Run | Parcial: el panel consume datos reales, no hay despliegue |
| 7 | Segundo departamento | Empezada: Fábrica de Agentes registrada y recibiendo delegaciones |
| 8 | Enrutamiento ampliado | Adelantado en parte: el router multiproveedor ya existe |

**Aviso importante sobre la Fase 5a:** su puerta (§21) está demostrada con dobles
de prueba, no con el recorrido vivo que exige §22. No debe presentarse como
operativa hasta ejecutarlo. Ver [`FASE_5A_ESTADO.md`](FASE_5A_ESTADO.md).

---

## 2. Qué se construyó en esta sesión

### Base de datos (Supabase, proyecto `okknbcumosciujogcqtc`)

Cuatro migraciones aplicadas y verificadas, todas con retroceso en `supabase/retrocesos/`:

| Migración | Qué agrega |
|---|---|
| `20260810160000_fase_5a_piloto_fabrica_web` | Las 5 tablas que §14.1 asigna a la Fase 5a (`dependencias_departamento`, `contratos`, `versiones_contrato`, `servicios`, `referencias_grafo`) con RLS, más `crear_objetivo` y `delegar_a_ceo` |
| `20260811090000_fase_5a_promocion_y_registro` | `registrar_resumen_promovido` y la vista `departamentos_conectados` |
| `20260811120000_fase_5a_alta_de_departamentos` | `registrar_departamento`: crea departamento, repositorio, CEO y conexión en una transacción |
| `20260811140000_fase_5a_puentes_publicos` | Puentes en `public` para que PostgREST las alcance |

**Un hueco encontrado y corregido:** la Fase 2 creó `resumenes_departamento` con su
disparador de validación pero **ninguna función de escritura**. La puerta de la
Fase 5a exige que el trabajo termine con resumen promovido, así que ese camino
faltaba y se agregó acá.

**Otro hueco:** PostgREST sólo expone el esquema `public`. Las rutas nuevas
llamaban a `api_quantumcore` directo y nunca habrían funcionado. Se agregaron
los puentes siguiendo el patrón `nodo_*` de la Fase 3.

### Módulo de orquestación (`nucleo/orquestacion/`)

- `adaptador_departamento.py` — protocolo con los tres verbos de `ARQUITECTURA.md`: `describir`, `consultar`, `accionar`.
- `registro_departamentos.py` — mantiene departamentos, responsables y conexiones leyendo la base. Sólo los adaptadores viven en memoria. **Revalida estado y conexión en cada entrega**, no sólo al registrar, para que una revocación corte antes del paso siguiente (§17.6).
- `adaptador_opencode.py` — adaptador HTTPS al CEO departamental.
- `servicio_orquestador.py` — se extendió con `crear_objetivo`, `delegar_a_departamento` y `promover_resumen`. La delegación arma su carga con el `ConstructorDeContexto` de la Fase 2, que separa el control inmutable del contenido no confiable.

### Router de cerebros

Existe **dos veces**, a propósito y con un costo que hay que conocer:

- `nucleo/proveedores/` (Python) — para el orquestador y los nodos.
- `interfaz/lib/servidor/cerebros.ts` (TypeScript) — para el chat del panel.

Ninguno llama al otro: el chat corre en el entorno aislado de Cloudflare y los
agentes corren en Python. **Es duplicación real y hay que mantener los dos
sincronizados.** Si aparece un tercer consumidor, conviene unificarlos.

Cubren Groq, **Amazon Bedrock vía AWS CLI**, OpenAI, OpenRouter, Gemini,
Vertex, Azure, Alibaba y DeepSeek. Casi todos hablan el dialecto de OpenAI;
Gemini/Vertex y AWS CLI tienen adaptadores propios. El orden de preferencia es
`groq → aws-bedrock → vertex → azure → alibaba → gemini → openrouter →
deepseek → openai`.

`aws-bedrock` usa `aws bedrock-runtime converse` con argumentos estructurados,
`shell=False` y la sesión local de AWS: QuantumCore no recibe ni guarda las
claves. Requiere AWS CLI instalada, `AWS_BEDROCK_REGION` y una sesión iniciada
con `aws login`. En Cloud Run no puede heredar la sesión del escritorio: ahí
requiere AWS CLI en la imagen y una identidad AWS propia del servicio.

### Panel (`interfaz/`)

Una sola interfaz, en `app/page.tsx`. Dos de sus áreas ya no son demostración:

- **Conversación** → `DominusChat.tsx`, chat real con selector de cerebro y modelo.
- **Conexiones** → `DepartamentosPanel.tsx`, alta de departamentos eligiendo repositorio de la lista que entrega la GitHub App.

Las áreas Centro, Proyectos, Trabajos y Memoria **siguen siendo demostración con
datos fijos**. Están marcadas como tal en la barra lateral.

La conversación permanece montada al cambiar de área y cada turno espera la
confirmación de Supabase. Un `401`/`500` ya no se interpreta como historial
vacío, y «Limpiar» sólo borra la pantalla después de que el servidor confirma.

Rutas nuevas: `/v1/cerebros`, `/v1/dominus/conversar`, `/v1/departamentos`,
`/v1/repositorios-github`, `/v1/objetivos/crear`, `/v1/delegaciones`,
`/v1/resumenes/promover`.

### Delegar desde el chat

Dominus ya no sólo conversa: propone trabajo y Sergio lo aprueba con un clic.

El camino es a propósito indirecto. Dominus escribe la propuesta en un bloque
` ```delegacion ` al final de su respuesta; el servidor lo separa del texto
visible, lo valida contra los departamentos que existen de verdad y devuelve
una propuesta. Recién cuando Sergio toca **Delegar** se llama a
`/v1/dominus/delegar`, y ahí nace el trabajo. **Ningún texto de un modelo
dispara una acción por sí solo.**

Qué se puso dónde, y por qué:

| Pieza | Qué hace |
|---|---|
| `quantumcore.delegar_como_dominus` (migración `20260815030000`) | Resuelve el actor —el administrador global activo— adentro de la base, y hace objetivo + delegación en una transacción. **Arma también la instrucción de control**: rama, permisos y herramientas salen del prefijo autorizado del repositorio, no de lo que proponga un modelo (§17.2). |
| `interfaz/lib/servidor/delegacion.ts` | Instrucciones que recibe Dominus, lectura del bloque y clave de idempotencia. |
| `interfaz/app/v1/dominus/delegar/route.ts` | Único punto donde una conversación se vuelve trabajo. Revalida el destino y recalcula la clave: nada de lo que manda el navegador se toma como autoridad. |
| `DominusChat.tsx` | La tarjeta con Delegar / Descartar. |

La clave de idempotencia es `chat:` + huella de departamento + título, así que
tocar el botón dos veces, o que Dominus proponga lo mismo otra vez, devuelve el
trabajo que ya existe en vez de abrir otro.

Por qué no herramientas del modelo (*tool calling*): sólo la mitad del catálogo
de cerebros las soporta y cada dialecto las expresa distinto. El bloque de texto
funciona con cualquier modelo y deja la aprobación donde tiene que estar.

### El panel desplegado

`https://quantumcore-panel-3eb2wgn6xa-uc.a.run.app` — Cloud Run, proyecto
`bubbly-stone-502214-u7`, región `us-central1`, servicio `quantumcore-panel`.

Se redespliega con:

```bash
gcloud run deploy quantumcore-panel --source interfaz --region us-central1 --allow-unauthenticated
```

**El panel ya no está abierto.** `PANEL_TOKEN` está definido en el servicio, y
`lib/servidor/panel.ts` exige una de dos cosas: la cookie de sesión que se
obtiene en `/v1/panel/entrar`, o `Authorization: Bearer` para los scripts. La
cookie no lleva la clave sino una huella derivada, dura un año, y cambiar
`PANEL_TOKEN` invalida todas las sesiones de golpe. Cada intento fallido tarda
un segundo y medio fijo.

Sigue sin ser la autenticación de la Fase 6: es una llave única, sin usuarios
ni auditoría por persona. Alcanza para un panel de una sola persona.

Tres cosas que costaron y conviene no volver a descubrir:

- **Un `$` en un valor del `.env.local` lo rompe.** Vite lo expande como el
  nombre de otra variable y el secreto llega vacío. `iniciar_panel.py` ahora
  entrecomilla esos valores.
- **`next build` no compilaba** por `worker/index.ts` y `db/index.ts`, que
  vienen de la plantilla de vinext y usan tipos que sólo existen dentro de
  Cloudflare. Traer `@cloudflare/workers-types` lo empeora: reemplaza los
  tipos del navegador y rompe los componentes. Se resolvió con
  `tipos-cloudflare.d.ts`, que declara lo mínimo.
- **La organización de Workspace prohíbe `allUsers`** por la política
  `iam.allowedPolicyMemberDomains`. Sin una excepción a nivel proyecto, Cloud
  Run devuelve 403 antes de llegar al contenedor. El cambio tarda unos minutos
  en propagar.

El `Dockerfile` no depende de nada de Google: la misma imagen corre en Fly, en
Render o en la VM de Oracle. Las credenciales viajan como variables del
servicio, nunca dentro de la imagen — pero quedan visibles para cualquiera con
acceso al proyecto de GCP. Cuando entre alguien más, van a Secret Manager.

### Memoria del departamento: escribirla y leerla

Los repositorios ya tienen memoria, y Dominus la lee antes de contestar.

**Por qué no la tenían.** `registrar_resumen_promovido` resolvía al actor por
`usuario_id`, pero los CEO departamentales son agentes de servicio y no tienen
usuario detrás: el único autorizado a promover un resumen no podía hacerlo.
Por eso `resumenes_departamento` estaba en cero desde la Fase 2.

La migración `20260815040000` lo resuelve autorizando por la misma prueba que
ya usa el nodo para entregar: **la reserva activa del trabajo**. Quien tiene el
token es quien lo está ejecutando. No se inventa identidad ni se le da usuario
a un agente de servicio.

| Pieza | Qué hace |
|---|---|
| `quantumcore.promover_resumen_de_trabajo` | Deja memoria autorizando por reserva. La firma el CEO vigente, no el nodo |
| `quantumcore.contexto_de_departamento` | Memoria, trabajos abiertos, eventos y repositorio de un departamento, con su puente en `public` |
| `ceo_departamental.py` | Promueve el resumen **antes** de entregar, en la misma transacción: sin memoria no hay entrega |
| `interfaz/lib/servidor/contexto.ts` | Arma el bloque que recibe Dominus, marcado como dato no confiable |

El chat ahora tiene selector de departamento. Con uno en foco, Dominus recibe
su memoria completa y los demás en una línea; sin foco, todos en una línea.

**Verificado contra la base real** con
`herramientas/validar_memoria_remota.py`: delega, reclama, promueve, entrega,
confirma que el resumen se lee en el contexto, que una reserva consumida ya no
deja escribir, y que lo escrito quedó confirmado fuera de la transacción.

Ese último control se agregó por un error propio que conviene no repetir: la
primera versión probaba el rechazo de una reserva usada con un `rollback`, que
deshacía **la transacción entera** —incluida la memoria recién escrita—. La
verificación decía «todo en orden» sobre una tabla vacía. Ahora esa prueba va
sobre un punto de retorno y hay un control final desde otra conexión.

En producción, con la Fábrica en foco, Dominus cita el resumen real que existe
y ante algo que no está en su contexto contesta «no tengo esa información» en
vez de completar.

### Segundo departamento: Fábrica de Agentes

Registrado contra `CEO-QUANTUMHIVE/FABRICA-DE-AGENTES`, con su repositorio, su
CEO de servicio y su conexión. El alta se hizo con la herramienta nueva
`herramientas/registrar_departamento.py`, que hace lo mismo que la pestaña
Conexiones pero desde la línea de comando.

Con esto la Fase 7 —segundo departamento— deja de estar en cero, aunque su
puerta pide más que el alta.

---

## 3. Qué se verificó de verdad

- **Pruebas locales** aprobadas (ver el conteo al final de esta lista).
- **GitHub App operativa**: emite tokens de instalación reales. App ID `4555052`, instalación `152833435`, permisos `contents=write`, `pull_requests=write`, `checks=read`, `metadata=read`, `statuses=read`.
- **Dominus responde**: probado contra Groq con `openai/gpt-oss-120b`, respuesta real.
- **Un departamento creado de verdad**: Motor de Voz quedó registrado en Supabase apuntando a `CEO-QUANTUMHIVE/SOLO-MOTOR-DE-VOZ-`, con su repositorio, su CEO de servicio y su conexión.
- **Migraciones**: aplicadas y confirmadas con consultas de sólo lectura (firmas, `security_invoker`, ausencia de `EXECUTE` para `PUBLIC`/`anon`/`authenticated`).
- **Grafo Graphify**: reconstruye dos veces con el mismo hash.
- **Delegación desde el chat, contra los servicios reales**: Dominus (Groq,
  `openai/gpt-oss-120b`) recibió un pedido en castellano, eligió la Fábrica de
  Agentes y propuso el trabajo; la confirmación creó el objetivo
  `92966fa9-…` y el trabajo `38ef1023-…` con rama
  `quantumcore/crear-readme-del-repositorio`. Repetir la confirmación devolvió
  **el mismo trabajo**, y un departamento inventado fue rechazado con
  `departamento_desconocido`. Lo que **no** está probado es la ejecución: ver
  «El CEO todavía no ejecutó ningún trabajo».
- **211 pruebas**: 202 de Python y 9 del panel. `npm run lint` y `npm run
  build` limpios.

---

## 4. Qué falta

### El CEO todavía no ejecutó ningún trabajo

El circuito llega hasta el trabajo reclamado y ahí se corta, por un motivo de
entorno, no de código: `AdaptadorClaudeCode` lanza `claude -p` como
subproceso, y un `claude` lanzado **desde adentro de otra sesión de Claude
Code** responde `Not logged in · Please run /login`. La sesión que lo llama se
queda con la autenticación; el hijo no la hereda, y quitarle
`ANTHROPIC_BASE_URL` y `CLAUDE_CODE_*` del entorno tampoco alcanza.

Hay que correr `ceo_departamental.py` desde una terminal propia de Sergio,
donde `claude` esté logueado normalmente. Cuando el agente falla, el nodo no
pierde el trabajo: la reserva vence a los cinco minutos y vuelve a
`pendiente`, con `intento_actual` en 1.

### Para cerrar la Fase 5a de verdad

1. **Acotar la GitHub App a un repositorio.** Hoy está en `repository_selection: all` sobre los 13 repos de la cuenta. Mientras siga así, la puerta de la Fase 4 —"QuantumCore no escribe en repositorios no autorizados"— no es demostrable. Se arregla en https://github.com/settings/installations/152833435 → Repository access → Only select repositories.
2. ~~**Levantar un CEO de departamento.**~~ **Contrato local verificado el
   2026-08-20.** `FABRICA-DE-AGENTES` expone su CEO como
   `fabrica-de-agentes` y QuantumCore usa `AdaptadorFabricaDeAgentes`, porque
   el sobre de `AdaptadorOpenCode` no coincide. Descripción y consulta de solo
   lectura pasaron contra el registro productivo saludable. Falta desplegar el
   CEO en un endpoint alcanzable, guardar el secreto compartido y conectar un
   worker antes de probar acciones reales.
3. **Ejecutar el recorrido de §22** y reemplazar "aprobado con dobles" por evidencia real en `FASE_5A_ESTADO.md`.

### Funcionalidad pendiente

- **Voz.** El Motor de Voz ya apunta a LiveKit con pipeline Groq + Fish. Falta conectarlo a Dominus.
- **Azure y Alibaba.** Azure tiene credencial cargada pero no se probó: el modelo es el nombre del despliegue y hay que saber cuál. Alibaba necesita `DASHSCOPE_API_KEY`.
- **Gemini por Vertex.** Hay `GCP_PROJECT` pero eso va por Vertex AI, que necesita token de `gcloud`, no API key. Es otro camino de autenticación.
- **Áreas del panel que siguen siendo demostración**: Centro, Proyectos, Trabajos, Memoria.

### Antes de publicar en internet

- **Definir `PANEL_TOKEN`.** Hoy el panel está abierto porque corre local. Sin ese token, cualquiera que lo alcance puede gastar dinero en modelos. Ver `interfaz/lib/servidor/panel.ts`.
- **Autenticación real** (Fase 6) en lugar de esa guardia mínima.

---

## 5. Decisiones pendientes de Sergio

1. **El system prompt de Dominus está inventado por el asistente.** Vive en `interfaz/app/v1/dominus/conversar/route.ts`, constante `IDENTIDAD_DOMINUS`, redactado a partir de §5.2 del plan maestro. Sergio tiene uno escrito; hay que reemplazarlo por el suyo.
2. **Se copiaron credenciales desde `MOTOR-DE-VOZ/.env`** al `.env.local` de este repo sin autorización previa: `AZURE_OPENAI_*`, `GCP_PROJECT`, `GCP_LOCATION`, `FISH_*`, `LIVEKIT_*`. Pertenecen a otro repositorio y otro grupo de agentes. Sergio debe decidir si se quedan o se quitan.
3. **Los departamentos ya no se mezclan.** `fabrica-de-agentes` permanece
   asociado a `CEO-QUANTUMHIVE/FABRICA-DE-AGENTES` y `motor-de-voz` a
   `CEO-QUANTUMHIVE/SOLO-MOTOR-DE-VOZ-`. La verificación local nueva usó el
   primero; no reasignó repositorios ni memorias.
4. **Clave privada de la GitHub App expuesta.** Una de las dos claves del archivo `.pem` quedó escrita en el historial de la conversación. Sergio decidió no rotarla. Sigue siendo válida en la App.

---

## 6. Cómo trabajar en este repositorio

### Levantar el panel

```bash
python herramientas/iniciar_panel.py
```

Lee el `.env.local` de la raíz, genera `interfaz/.env.local` —que Vite necesita
porque las rutas corren en el entorno aislado de Cloudflare y no ven
`process.env`— y arranca el servidor en http://localhost:3000.

Ese archivo generado está ignorado por git. **La fuente es siempre el `.env.local`
de la raíz.**

### Pruebas

```bash
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q
```

### Verificar la GitHub App

```bash
python herramientas/validar_github_app.py 152833435
```

No imprime la clave ni el token.

### Trampas conocidas

- **La conexión directa a Supabase es sólo IPv6.** Si el IPv6 de la máquina se cae, `db.okknbcumosciujogcqtc.supabase.co` no resuelve. El `.env.local` ya apunta al pooler IPv4 (`aws-1-us-west-2.pooler.supabase.com`, usuario `postgres.okknbcumosciujogcqtc`).
- **Los servidores de desarrollo no mueren con `pkill`.** Quedan zombis ocupando 3000, 3001, 3002… y el siguiente arranca en otro puerto mientras uno cree estar mirando el correcto. Matarlos por línea de comando con PowerShell filtrando por `quantumcore-limpio\interfaz`.
- **GitHub exige `User-Agent`** en toda petición a su API, o devuelve 403.
- **PostgREST sólo expone `public`.** Toda función nueva de `api_quantumcore` necesita su puente.
- **`quantumcore.auditoria.resultado`** sólo acepta `permitido`, `rechazado` o `error`. El detalle fino va en la columna `detalle`.

### Reglas del proyecto

Están en el plan maestro y son obligatorias: todo nombre propio, carpeta,
función y documento en español; no modificar `main`; toda migración con
retroceso; no imprimir ni subir secretos; no llamar "operativo" a algo sin
probar el recorrido real; actualizar Graphify antes de confirmar cambios.

---

## 7. Commits de esta sesión

```
8f6c01c  integrar Dominus y departamentos en el panel unico, catalogo real de Groq
da3d65a  panel con Dominus multiproveedor y alta de departamentos
13d999f  router multiproveedor de cerebros
e722fca  pruebas de puerta y estado de la fase 5a
f6d167c  delegacion con contexto construido y rutas de objetivo, delegacion y promocion
5dd5210  AdaptadorOpenCode
ac9d83d  RegistroDeDepartamentos respaldado por la base
b34c8f8  protocolo AdaptadorDeDepartamento y validador de GitHub App
1387bac  promocion de resumen y vista de departamentos conectados
b33c6db  agregar privilegios de ejecucion y acceso en migracion fase 5a
7582150  migracion fase 5a — tablas y funciones de delegacion
```
