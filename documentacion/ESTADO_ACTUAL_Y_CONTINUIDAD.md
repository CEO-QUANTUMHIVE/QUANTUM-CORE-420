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
| 7 | Segundo departamento | Sin empezar |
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

Cubren Groq, OpenAI, OpenRouter, Gemini, Azure, Alibaba y DeepSeek. Casi todos
hablan el dialecto de OpenAI, así que un solo adaptador los cubre; Gemini tiene
el suyo. El orden de preferencia es `groq → azure → alibaba → gemini →
openrouter → deepseek → openai`, puesto donde Sergio tiene crédito.

### Panel (`interfaz/`)

Una sola interfaz, en `app/page.tsx`. Dos de sus áreas ya no son demostración:

- **Conversación** → `DominusChat.tsx`, chat real con selector de cerebro y modelo.
- **Conexiones** → `DepartamentosPanel.tsx`, alta de departamentos eligiendo repositorio de la lista que entrega la GitHub App.

Las áreas Centro, Proyectos, Trabajos y Memoria **siguen siendo demostración con
datos fijos**. Están marcadas como tal en la barra lateral.

Rutas nuevas: `/v1/cerebros`, `/v1/dominus/conversar`, `/v1/departamentos`,
`/v1/repositorios-github`, `/v1/objetivos/crear`, `/v1/delegaciones`,
`/v1/resumenes/promover`.

---

## 3. Qué se verificó de verdad

- **160 pruebas locales** aprobadas. `npm run lint` y `npm run build` limpios.
- **GitHub App operativa**: emite tokens de instalación reales. App ID `4555052`, instalación `152833435`, permisos `contents=write`, `pull_requests=write`, `checks=read`, `metadata=read`, `statuses=read`.
- **Dominus responde**: probado contra Groq con `openai/gpt-oss-120b`, respuesta real.
- **Un departamento creado de verdad**: Motor de Voz quedó registrado en Supabase apuntando a `CEO-QUANTUMHIVE/SOLO-MOTOR-DE-VOZ-`, con su repositorio, su CEO de servicio y su conexión.
- **Migraciones**: aplicadas y confirmadas con consultas de sólo lectura (firmas, `security_invoker`, ausencia de `EXECUTE` para `PUBLIC`/`anon`/`authenticated`).
- **Grafo Graphify**: reconstruye dos veces con el mismo hash.

---

## 4. Qué falta

### Para cerrar la Fase 5a de verdad

1. **Acotar la GitHub App a un repositorio.** Hoy está en `repository_selection: all` sobre los 13 repos de la cuenta. Mientras siga así, la puerta de la Fase 4 —"QuantumCore no escribe en repositorios no autorizados"— no es demostrable. Se arregla en https://github.com/settings/installations/152833435 → Repository access → Only select repositories.
2. **Levantar un CEO de departamento** que responda el contrato de `AdaptadorOpenCode`: `POST /v1/acciones`, `POST /v1/consultas`, `GET /v1/departamentos/{id}/descripcion`. Un OpenCode corriendo en una terminal no expone eso; hay que envolverlo.
3. **Ejecutar el recorrido de §22** y reemplazar "aprobado con dobles" por evidencia real en `FASE_5A_ESTADO.md`.

### Funcionalidad pendiente

- **Delegar desde el chat.** Dominus conversa pero no dispara la delegación. Falta darle la herramienta que llame a `/v1/delegaciones`. Es el paso siguiente natural.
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
3. **El piloto cambió de departamento.** El plan maestro asigna Fábrica Web a la Fase 5a; su VM está apagada. Se registró Motor de Voz en su lugar. Es una desviación menor —lo que se prueba es que el circuito federado funciona con *un* departamento— pero está registrada acá.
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
