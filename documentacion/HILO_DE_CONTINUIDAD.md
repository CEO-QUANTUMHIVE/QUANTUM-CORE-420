# Hilo de continuidad

Para arrancar una sesión nueva sin reconstruir nada.
Rama: `codex/fase-4-coordinacion-git`, pusheada a origin, árbol limpio.
Último commit: `2049d20` — `feat: cadena de respaldo de agentes`.

La sesión que sigue puede ser en **cualquiera de los tres CLI** —Claude Code,
Codex u OpenCode— abierta en el raíz federado. Ahí viven `CLAUDE.md` y
`AGENTS.md` (idénticos): quien abra los lee y ya sabe que es Dominus y cómo
orquestar. Lo de abajo no asume ninguna herramienta: asume el repositorio, la
base y el plan, que son los mismos para todas.

---

## HANDOFF · 28 de agosto de 2026 (madrugada)

> Escrito por Dominus/Claude para que Codex retome sin perder nada. Se agotaba
> el límite semanal de Claude (3–4 días sin esa CLI). Codex conserva cuota
> semanal —sólo se gastó la de 5 h—, así que la sesión que sigue es **Codex en
> el raíz federado**.

### Lo que se hizo esta sesión (todo pusheado)

Seis commits sobre `codex/fase-4-coordinacion-git`, de `1e24edb` a `2049d20`.
**441 pruebas pasan** (`pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py`;
las 3 de `test_nodo_quantum` que fallan son el `tmp_path` roto de Windows, no
código).

1. **Guion de la VM de Oracle** (`herramientas/preparar_vm_oracle.sh`),
   delegado a un CEO y verificado contra el repo, no contra lo que informó.
   Primera prueba real de que el aislamiento por rama se activa.
2. **Finales de línea en LF** (`.gitattributes` + prueba): el guion salía en
   CRLF y moría en la VM. Trampa 27.
3. **El ruido de Graphify no cuenta como trabajo**: `confirmar_lo_que_haya`
   ignora `graphify-out/`. Trampa 28.
4. **El nodo honra el estado del adaptador**: un `fallida` ya no se marca
   `completado`. Trampa 29.
5. **Cadena de respaldo de agentes**: el ejecutor prueba una lista ordenada;
   cuota agotada pasa al siguiente. Es la pieza nueva, ver abajo.
6. **Cuatro trampas nuevas** (27–30) en `ERRORES_Y_TRAMPAS.md`, que ya va en 30.

### La arquitectura que se decidió (respetala)

El respaldo por cuota son **dos capas distintas**:

- **Capa de modelos** (qué modelo de API responde): la hace **OmniRoute** —ya
  está como proveedor en `nucleo/proveedores/registro.py`, lee `OMNIROUTE_URL`,
  su catálogo rota solo—. Para la clase `modelo`, apoyarse en OmniRoute en vez
  del catálogo a mano (que envejece: trampa 26).
- **Capa de agentes** (qué CLI de código escribe): OmniRoute **no puede** —no
  enruta CLIs—. Esa cascada vive en el ejecutor (`EjecutorDeAgente`), y es lo
  que se construyó esta sesión.

**OpenCode es el CLI universal de código.** Ya tiene logueados OpenAI, Azure,
azurefoundry, Nvidia, OpenCode Go, OpenCode Zen (`opencode auth list`). Escribe
código con cualquier modelo con clave vía `-m proveedor/modelo`: gratis, Azure,
AWS, nubes. **No hace falta un CLI por nube.** Codex y Claude Code quedan sólo
como primeros escalones «gratis al margen» mientras tengan cuota.

**QuantumCore no compite con los workers; los gobierna.** Duda que salió esta
sesión: «¿para qué QuantumCore si dsh —DeepSeek Harness— es mejor?». dsh es un
*worker* (un agente, una tarea, shell + edición). QuantumCore es el
*orquestador*: federación de 8 departamentos en repos distintos, cola durable
en Postgres, identidad/permisos/auditoría, router de cuota, memoria por
departamento. Son capas distintas. Regla: **QuantumCore se queda fino y delega
TODO el código al mejor worker.** Ahí dsh no compite con QuantumCore sino con
OpenCode —y como OpenCode ya es cheap+capable+universal, `AdaptadorHarness`
(dsh) queda **redundante y sin enchufar a ningún departamento**: candidato a
sacar para mantener todo liviano.

Cadena de costo, de gratis-al-margen a metered:

```
Codex (ChatGPT Plus)  →  Claude Code (sub)  →  OpenCode gratis
   →  OpenCode Azure/AWS (créditos)  →  modelo por API (último recurso)
```

Se declara al levantar un CEO, repitiendo `--agente`:

```
python herramientas/ceo_departamental.py <depto> "<ruta>" \
  --agente codex:liviano --agente opencode:liviano --un-ciclo
```

Antes eso se rechazaba; ahora es la cadena. Sólo se rechaza el duplicado exacto
(misma clase dos veces). El primero que deja commit corta la cadena; si ninguno
puede, el trabajo falla con el rastro de todos los intentos.

### Causa raíz operativa de por qué las delegaciones no escribían

**Codex está sin cuota semanal de golpe no —tenía—, pero durante esta sesión
devolvía `usage limit`.** Correr la invocación real del adaptador lo mostró:

```
error | "You've hit your usage limit..."
turn.failed
```

El agente arranca, el turno falla por cuota, no toca nada. Antes de la trampa
29 eso quedaba como trabajo `completado` con `avance = {}`. Ahora se marca
`fallido` y, con la cadena, cae al siguiente agente.

**El «gratis lento» era un diagnóstico equivocado, ya corregido.** El cuelgue
no eran los modelos: era `opencode.db` inflada a **2.7 GB** —la base local de
sesiones de OpenCode— que ahogaba cada `opencode run` (un probe corrió 20 min
sin escribir nada). Se rotó y se borró; OpenCode arranca con base fresca.

Con la base limpia y el **id correcto**, un free anda perfecto:
`opencode/mimo-v2.5-free` escribió el archivo de prueba en **36 s, costo 0**.
La cola de la cadena de OpenCode es **mimo** (Sergio: «mimo siempre anda bien»).
Ojo con los ids: los free reales son `opencode/mimo-v2.5-free`,
`opencode/big-pickle`, `opencode/hy3-free`, `opencode/nemotron-3-ultra-free`,
`opencode/nemotron-3.5-lightning-free`. Los `opencode-go/*` son tier de
créditos (pago), NO free —usar uno de esos fue el error del primer probe—.

### Nubes conectadas a OpenCode (`~/.config/opencode/opencode.jsonc`)

Se agregaron tres proveedores al bloque `provider`, con claves por `${VAR}`
(nunca incrustadas):

- **`azure-vps`** (`@ai-sdk/azure`): recurso `quantumhivevps-7324-resource`,
  clave `AZURE_VPS_API_KEY`, despliegue `gpt-41-mini`. **Es la cuenta con
  crédito** (la otra, `azure`/`AZURE_OPENAI_*`, no tiene). Verificado vivo,
  1.1 s. Si la clave no está en el entorno: `opencode auth login` → azure-vps.
- **`alibaba`** ANDA (verificado, `qwen-plus` 1.8 s). El 403 «Workspace
  endpoint access denied» era un **typo de una letra** en el host de
  `DASHSCOPE_URL`: la clave de workspace es de `...gehuf1e9` y la URL apuntaba
  a `...gehaf1e9`. Corregido en `.env.local`. Alibaba internacional obliga
  claves de workspace (`sk-ws-`), así que el endpoint correcto es el del
  workspace, no el público.
- **`amazon-bedrock`** (BLOQUEADO): `ValidationException` hasta pedir **acceso
  a los modelos en la consola de Bedrock** (Model access → request). Usa la
  AWS CLI ya logueada; región de `AWS_BEDROCK_REGION`.

Azure: Sergio pidió los modelos grandes (aprobación de cuota pendiente).

### Lo que sigue, en orden, para Codex-como-Dominus

1. **Conectar modelos inteligentes de AWS (Bedrock) y Azure a OpenCode.** Auth
   ya tiene Azure/azurefoundry; falta habilitar y elegir modelos buenos
   (Sergio: pedir cuota de modelos grandes en Azure y acceso a modelos en
   Bedrock desde la consola). Objetivo: cuando Claude y Codex se agotan, abrir
   OpenCode con créditos de nube y seguir orquestando.
2. **Definir la cadena real por peso en cada CEO** y probarla de punta a punta
   con un trabajo que deje diff real (no ruido de grafo).
3. **Terminar el arreglo del npm** (delegado y pendiente): en
   `preparar_vm_oracle.sh`, `apt-get install -y nodejs npm` choca en Ubuntu
   24.04 (`nodejs : Conflicts: npm`). Arreglo: instalar sólo `nodejs`
   (NodeSource ya trae npm) o reusar el node presente si es >=18. La VM ya tiene
   node v20. Delegarlo por la cadena.
4. **Panel de proveedores**: rama `quantumcore/panel-de-control-de-proveedores`
   (`b1d9443`) con la migración `20260827010000_panel_de_control_de_proveedores.sql`
   **sin aplicar** —espera el OK de Sergio—. Integrar y empalmar la medición
   viva (`herramientas/estado_de_proveedores.py`) en la vista del panel.
5. **`.mcp.json` en el raíz federado**: no existe. Sin él, los tres CLI abiertos
   en el raíz no cargan las herramientas externas. Es la única pieza que le
   falta a la fórmula del raíz (CLAUDE.md y AGENTS.md ya están).

### Capacidad futura pedida por Sergio

**Tres worktrees, un CLI por worktree, orquestando departamentos distintos en
paralelo.** El aislamiento por rama ya está (esta sesión lo confirmó); el
siguiente paso es un worktree por CLI para correr varios CEO a la vez sin
pisarse. No empezado.

### Bloqueos que necesitan la consola de Sergio

- Azure: cuota 0 para modelos grandes (`gpt-5.2`/`gpt-4.1` bloqueados; sólo
  `gpt-4.1-mini` desplegado).
- AWS Bedrock: `ValidationException: Operation not allowed` — falta pedir
  acceso a los modelos.
- Alibaba: `Workspace endpoint access denied`.
- Gemini (cuenta ceo@): proyecto denegado por Google.

### Entorno de la VM de Oracle

Ubuntu 24.04, Node v20, 190 GB libres, federación clonada, rama de trabajo al
día. Entrada: `ssh -i ~/Downloads/ssh-key-2026-08-26.key ubuntu@150.136.89.118`.
`.env.local` **no viaja** (gitignored): la VM necesita sus propias credenciales
antes de correr CEOs. El guion de preparación se corre pasándolo por LF limpio
(`git show <rama>:herramientas/preparar_vm_oracle.sh | ssh ... 'cat > ~/... && bash ...'`).

---

## Lo primero que tenés que leer, en este orden

1. `AGENTS.md` — **regla dura: primero Graphify, después los archivos.**
   Antes de abrir un archivo para buscar algo: `graphify query "..."`. Sólo se
   salta si ya sabés la ruta exacta, o si el grafo no cubre lo que buscás —y
   en ese caso, `graphify update`, no buscar a mano—.
2. `documentacion/ERRORES_Y_TRAMPAS.md` — **treinta** errores ya cometidos acá
   y la regla que salió de cada uno. Leerlo entero ahorra horas. Las últimas
   —21 a 30— son de esta fase de coordinación y delegación: verificar el
   mecanismo y no sólo el resultado, el ruido del grafo que disfraza el trabajo
   vacío, el nodo que ignoraba el estado del adaptador, los finales de línea que
   matan un guion en la VM, y el agente sin cuota que entrega nada.
3. `documentacion/planes/PLAN_OPERATIVO.md` — el plan maestro. Seis pasos,
   en orden, con el porqué de cada uno. Este hilo dice cuáles ya están.

---

## Contra el plan maestro: qué está hecho

| Paso del plan | Estado |
|---|---|
| **0 — Que un trabajo se ejecute de verdad** | ✅ Hecho y verificado punta a punta. |
| **1 — Memoria por repositorio** | ✅ Ya andaba de antes. |
| **2 — Que Dominus lea antes de hablar** | ✅ Ya andaba de antes. |
| **3 — El selector de proyecto, de verdad** | ✅ Hecho esta noche. |
| **4 — Sesiones que no se borran** | ✅ Hecho esta noche, con una tabla distinta a la que decía el plan (ver abajo). |
| **5 — El router de agentes e inteligencias** | ✅ Los dos routers hechos (items 1 y 2 de abajo). El 3 quedó diferido por una decisión de identidad (ver «Ítem 3 diferido»). |
| **6 — Memoria global y control de gasto** | 🟡 Avanzando. Memoria evolutiva completa y aplicada; control de gasto enchufado (`registrar_costo`, `registrar_limite_gasto` aplicada). Falta: que los adaptadores Claude Code/Codex reporten tokens y una tabla de precios. |

**El próximo paso lógico es terminar el 6.** Ver la sección siguiente.

---

## Paso 5 — El router de agentes e inteligencias: qué hay y qué falta

Son **dos routers distintos**, no uno: qué cerebro razona (`proveedores` /
`politicas_enrutamiento`), y qué manos ejecutan (`AdaptadorDeDepartamento` y
sus implementaciones). Decisión de diseño ya tomada: **la política decide,
el modelo propone.**

### Ya hecho

- **Inventario real de cuentas.** `quantumcore.proveedores` tiene alta real
  desde el panel — pestaña Conexiones, sección «Cuentas, suscripciones y
  cerebros» (`interfaz/app/ProveedoresPanel.tsx`). Antes eran seis proveedores
  inventados, todos «Por configurar». `registrar_proveedor` /
  `proveedores_registrados`, migración `20260816130000`.
- **Tres adaptadores de manos, verificados contra el binario real, no contra
  su documentación:**
  - `AdaptadorClaudeCode` (`nucleo/orquestacion/adaptador_claude_code.py`)
  - `AdaptadorOpenCode` (`nucleo/orquestacion/adaptador_opencode.py`)
  - `AdaptadorCodex` (`nucleo/orquestacion/adaptador_codex.py`), nuevo de esta
    noche. `ceo_departamental.py --agente codex` ya lo usa. Corrió de verdad
    contra la cuenta de ChatGPT real de Sergio —con la cuota agotada, que fue
    el mejor caso de prueba posible— y encontró dos bugs reales que un mock
    nunca hubiera visto (Windows no encuentra el shim `.cmd` de npm sin
    shell; `--sandbox` y `--approve-for-me` son mutuamente excluyentes).
    Los dos están arreglados y reprobados. Detalle completo: trampa 15.
- **Multicuenta, confirmado en vivo.** `CLAUDE_CONFIG_DIR` (Claude Code) y
  `CODEX_HOME` (Codex) redirigen la sesión logueada entera.
  `ceo_departamental.py --directorio-cuenta <ruta>` ya lo usa: dos
  departamentos pueden tener cada uno su propia cuenta sin pisarse.
- **Antigravity, descartado con evidencia, no con suposición.** Se corrió el
  `.exe` real: no tiene modo no interactivo, abre la aplicación gráfica
  entera y se cierra sola sin pantalla. No hay `AdaptadorAntigravity` posible
  con este patrón. El camino real para usar Gemini en tareas automáticas ya
  existe: `AdaptadorModeloDirecto` + `AdaptadorGemini`.
- **Interruptor de facturación por repositorio.**
  `herramientas/interruptor_aws.ps1` prende o apaga, en el repo desde donde
  se lo corre, `CLAUDE_CODE_USE_BEDROCK` + `AWS_REGION` en
  `.claude/settings.local.json` (gitignorado). No cambia la sesión abierta —
  hace falta una nueva pestaña de ese repo—. Documentado que Claude Code
  usa la cadena estándar de credenciales de AWS: **no hace falta poner la
  Access Key ni la Secret Key ahí**, sólo `CLAUDE_CODE_USE_BEDROCK=1` y
  `AWS_REGION`, si ya corriste `aws configure` o `aws login` en la máquina.

  **Trampa nueva, todavía sin anotar formalmente:** el login por `aws login`
  da una sesión de **corta duración**, no permanente. Cuando expira, tanto la
  AWS CLI como Claude Code en modo Bedrock fallan con el mismo mensaje
  exacto: `"Your session has expired. Please reauthenticate."` No es un
  problema de Bedrock ni de permisos — se soluciona corriendo `aws login` de
  nuevo. Va a pasar seguido mientras la cuenta de AWS use ese tipo de login.
  Si molesta, la solución de fondo es un usuario IAM con clave fija en vez de
  usar la cuenta root con login de sesión corta (ver «Decisiones
  pendientes», ítem 6).

### Hecho en `b97f7f2`

1. **`politicas_enrutamiento` decide el cerebro.** `EnrutadorDeProveedores`
   (Python) ahora acepta `conexion_db` y, cuando hay base y `departamento_id`,
   consulta `quantumcore.seleccionar_proveedor()` antes de caer a la lista de
   preferencia. Si la política elige un proveedor sin credencial local, cae a
   la lista. `AdaptadorModeloDirecto` le pasa su `departamento_id`.
   `ceo_departamental.py` le pasa `conexion_db=configuracion`.
   Falta poblar la tabla con reglas reales — hoy sigue vacía —, pero el
   mecanismo ya está conectado y cubierto por pruebas.
2. **`EjecutorDeAgente` elige por departamento + tipo de trabajo.** La clave
   del mapa pasó de `departamento_id` a `(departamento_id, tipo_trabajo)`.
   `registrar()` acepta `tipo_trabajo` (por defecto `"*"`), y `ejecutar()`
   busca el tipo específico primero y cae al comodín. Un mismo CEO puede
   tener Claude Code para lo pesado, Codex para programar, OpenCode para lo
   repetitivo.

### Ítem 3 diferido: `capacidades` y `nodos`

`agente_servicio_autorizado` exige `a.usuario_id = p_usuario_id`, pero el CEO
de servicio se crea en `registrar_departamento` con `usuario_id = NULL` y el
proceso corre sin usuario de Supabase Auth. Ese `NULL = NULL` nunca matchea:
aunque se llenen `nodos` y `capacidades`, el camino «por nodo real» no
autoriza. Es el mismo patrón de la trampa 2, acá en la columna `usuario_id`.

**Decisión de Sergio (18/08): diferir.** El rodeo por huella de reserva ya
funciona y está documentado como correcto para un CEO sin usuario de Auth.
`nodos`/`capacidades` son infraestructura de la VM de Oracle y el multi-nodo;
se retoman cuando haya una identidad real detrás del nodo (usuario IAM/agente
con `usuario_id`). Ver trampa 16 en `ERRORES_Y_TRAMPAS.md`.

---

## Errores de diagnóstico de sesiones anteriores, ya corregidos

Por si algún documento viejo o algún resumen anterior todavía dice esto —
**no es cierto, no lo repitas:**

- **No hay ningún bloqueo en `reclamar_trabajo`.** Una sesión anterior
  anotó que «el CEO reclama el trabajo pero el proceso lo lee como vacío».
  Se instrumentó contra la base real y la función siempre estuvo bien. La
  causa real de que ningún trabajo se completara era el parseo del JSON del
  agente (trampa 1) más que los rechazos no quedaban escritos (trampa 2):
  con todo fallando en silencio y sin dejar rastro, «no había trabajos
  pendientes» era la respuesta correcta después de agotar los reintentos, y
  eso se leyó como una contradicción con el trabajo que se veía `reservado`.
- **La trampa que decía que un modelo de Groq truncaba su salida —
  corregida.** Medido de nuevo: `finish_reason=stop`, respuesta completa. El
  bug real era el parseo del cerco de código (trampa 1).

---

## Decisiones pendientes de Sergio

1. **El system prompt de Dominus lo inventó el asistente.** Vive en
   `interfaz/app/v1/dominus/conversar/route.ts`. Sergio tiene uno escrito.
2. **La clave del panel es `probando123`**, elegida en el apuro. Es una
   variable de entorno del servicio: cambiarla lleva treinta segundos e
   invalida todas las sesiones.
3. **Las credenciales están como variables de entorno en Cloud Run**, visibles
   para cualquiera con acceso al proyecto. Cuando entre alguien más, van a
   Secret Manager.
4. **La GitHub App sigue en `repository_selection: all`** sobre los 13 repos.
   Mientras siga así, la puerta de la Fase 4 no es demostrable.
5. **Se relajó la política `iam.allowedPolicyMemberDomains`** a nivel proyecto
   para poder publicar el panel. Es reversible.
6. **La cuenta de AWS de Sergio está logueada como root**, con sesión de
   corta duración (`aws login`). Root no debería usarse para llamadas de
   API, y la sesión corta obliga a relogear seguido. Conviene un usuario IAM
   aparte con sólo permiso de Bedrock y clave fija. No se tocó porque es una
   decisión sobre su cuenta real de AWS.

---

## Qué falta después del Paso 5, en el orden del plan

### 6. Memoria global y control de gasto

La base ya tiene casi todo modelado; lo que falta es enchufarlo:

- **`costos`**: ✅ enchufado esta sesión. `ceo_departamental.py`
  ahora llama a `registrar_costo` al entregar, con clave de idempotencia por
  trabajo (`trabajo:<id>:entrega`) y los tokens/modelo/proveedor que el
  adaptador reporta. `AdaptadorModeloDirecto` ahora expone `proveedor`,
  `modelo`, `tokens_entrada` y `tokens_salida` (antes los descartaba), y
  `EjecutorDeAgente` los pasa en `resultado`. Sigue faltando que
  `AdaptadorClaudeCode`/`AdaptadorCodex` reporten tokens —hoy sólo
  `costo_usd`—, y una tabla de precios para que `costo_usd` deje de ser 0 en
  los proveedores de API.
- **`limites_gasto`**: ✅ migración `20260818120000_limite_de_gasto.sql` agrega
  `registrar_limite_gasto` (ámbitos departamento/trabajo/proveedor; `sesion`
  se rechaza porque `excede_limite` todavía no lo mira). La enforcement ya
  estaba en `excede_limite`, que `registrar_costo` dispara.
  **Aplicada a la base real con `herramientas/aplicar_migraciones.py`.**
- **`memorias_globales` / `decisiones_globales`**: ✅ memoria evolutiva
  completa esta sesión. Especificación en
  `documentacion/planes/2026-08-19-memoria-evolutiva.md`, plan en
  `...-memoria-evolutiva-plan.md`. Ver sección «Memoria evolutiva» abajo.

### Fuera del plan operativo, pendiente de antes
- **Área Trabajos del panel**: ✅ conectada (20/08). Ver sección «Área Trabajos
  del panel, conectada» más abajo. El área Memoria sigue con datos fijos a
  propósito (el plan dice no tocarla todavía; la memoria evolutiva de la base
  ya está lista para enchufarla cuando toque).
- **Publicar las ramas del agente.** La GitHub App está verificada (16 repos
  listados); `AdaptadorModeloDirecto` confirma local pero no hace push. Falta
  usar el token de instalación como credential de `git`, o la sesión de las
  CLIs.
- **Mover el panel fuera de GCP** antes de que se acaben los créditos. El
  `Dockerfile` no depende de nada de Google. La VM de Oracle está a medio
  crear. El guion `herramientas/preparar_vm_oracle.sh` ya deja Ubuntu, el
  entorno Python y las CLIs opcionales listos sin copiar secretos, pero todavía
  no se ejecutó contra una VM real. **Decisión de Sergio (19/08): por ahora
  queda en GCP.**

---

## Memoria evolutiva (19/08)

Lo que se construyó y aplicó esta sesión. Todo aplicado a la base real vía
`herramientas/aplicar_migraciones.py` (commit explícito + verificación desde
una segunda conexión) y verificado con `herramientas/validar_memoria_evolutiva.py`
(salida `MEMORIA_EVOLUTIVA_OK ...`).

Migraciones aplicadas en producción:

1. `20260818120000_limite_de_gasto.sql` — `registrar_limite_gasto`.
2. `20260819010000_memoria_mutable.sql` — quita los triggers
   `*_historial_inmutable` (la memoria deja de ser append-only).
3. `20260819020000_actualizar_y_armar.sql` — `actualizar_resumen_departamento`
   (versiona en historial en vez de reescribir) y `armar_memoria_global`
   (consolida un resumen promovido en la memoria global, resuelve Dominus,
   registra evento con `correlacion_id` autogenerado). Se relajó
   `validar_memoria_global` para que deje pasar resúmenes nuevos de
   departamentos nuevos.
4. `20260819030000_revertir_y_borrar.sql` — `revertir_memoria`,
   `borrar_memoria_global` y `borrar_resumen_departamento`, con chequeo de
   dependencias antes de borrar (no se borra una memoria referenciada por un
   evento).
5. `20260819040000_origen_tipo_global.sql` — alinea el CHECK
   `memorias_globales_origen_tipo_check` a los 6 valores de
   `resumenes_departamento` (antes `memorias_globales` sólo aceptaba 3 y
   rechazaba resúmenes de varios departamentos).
6. `20260819050000_reflejo_automatico.sql` — trigger
   `resumenes_reflejar_en_global` que auto-consolida a la memoria global todo
   resumen promovido (flag `vigente`, decisión `aprobada`), resolviendo al
   administrador global; si no hay admin global, no hace nada (lo verifica
   quien corresponda). Además `actualizar_resumen_departamento` rechaza
   resúmenes no vigentes y `armar_memoria_global` bloquea el resumen con
   `FOR UPDATE` y exige `vigente`.

Reglas de diseño (de la sesión de diseño previa, forma 1):

- La memoria es **mutable**: cada cambio versiona en el historial, nada se
  borra solo (no hay Alzheimer automático).
- El borrado (global o de resumen) es **sólo de `usuario_autoridad_id`**
  (Sergio), con motivo obligatorio.
- El reflejo a la memoria global es automático vía trigger; Dominus = CEO
  general de QuantumCore (lee memoria global + bus).
- Hermes de Nous (decidido con Sergio): no entra a este repo todavía. Dominus
  orquesta; Hermes sería músculo de workers de departamentos, más adelante.

Bugs reales encontrados por el verificador y corregidos en el camino:
`armar_memoria_global` pasaba `null` como `correlacion_id` a
`registrar_evento_interno` (`eventos.correlacion_id` es NOT NULL) — se
autogenera con `gen_random_uuid()`; y el CHECK de `origen_tipo` incompatía
entre tablas (ítem 5).

---

## Robustez del bucle del CEO (19/08, `d844769`)

- `publicar_rechazo` ahora mira lo que devuelve `rechazar_trabajo` y avisa si
  el rechazo no quedó escrito (era la trampa 2: fallar en silencio).
- `publicar_resultado` levanta si `completar_trabajo` devuelve `null` (reserva
  vencida): no queda memoria promovida de un trabajo que no se entregó.
- `renovar_reserva` existe en `ClienteDeControlPostgres` y ahora se usa:
  `NodoQuantum.ejecutar_un_ciclo` la llama tras validar el perfil, extendiendo
  la reserva a `segundos_maximos` del perfil (TTL de reserva = 5 min; un
  trabajo de hasta 1.800 s permitidos la perdía a mitad de camino).
- Cubierto por `pruebas/test_renovacion_y_publicacion.py` (8 pruebas).

---

## Área Trabajos del panel, conectada (20/08)

El panel mostró trabajos fijos desde el arranque; el área Trabajos ahora lee de
la base de verdad:

- **Migración `20260820010000_trabajos_del_panel.sql`**: puente público
  `public.trabajos_del_panel()` que devuelve `jsonb` con los trabajos
  ordenados por `actualizado_en`, uniendo `api_quantumcore.trabajos` con
  `api_quantumcore.departamentos` (codigo y nombre). Sigue el patrón de
  `departamentos_conectados` (vista + puente, `security invoker`, grant sólo a
  `service_role`).
- **Ruta `GET /v1/trabajos`** (`interfaz/app/v1/trabajos/route.ts`),
  protegida con `verificarPanel` como el resto de las rutas del panel.
  Coexiste con los sub-recursos `/v1/trabajos/{rechazar,completar,avance,...}`
  que ya existían.
- **`page.tsx`**: el estado `trabajos` arranca vacío y se llena desde
  `/v1/trabajos` en uno de los `useEffect` de arranque (junto a departamentos
  y proveedores). Los estados de la base se traducen a los del panel:
  pendiente→En espera, reservado/en_ejecucion/en_revision→En curso,
  esperando_aprobacion→En espera, completado→Completado, fallido/vencido→Fallido,
  cancelado→Cancelado (se agregaron las clases CSS de los dos nuevos). La
  métrica «Trabajos abiertos» de la portada y la lista «Actividad reciente»
  usan los mismos datos. La orden rápida del centro ahora delega a un
  departamento real por `/v1/dominus/delegar` y recarga la lista (antes
  creaba un trabajo falso en el estado local).
- Verificado contra la base real: la función devuelve los 11 trabajos
  existentes con su departamento. Interfaz: 16 pruebas + lint OK. Python:
  257 pruebas OK.

---

## Cierre de sesión (20/08)

- **Panel redesplegado** en Cloud Run. La URL cambió con la revisión:
  `https://quantumcore-panel-854335368640.us-central1.run.app` (la anterior,
  `quantumcore-panel-3eb2wgn6xa-uc.a.run.app`, queda obsoleta).
- **GitHub App verificada en funcionamiento**: `GET /v1/repositorios-github`
  con el panel desplegado lista los **16 repos** reales de
  `CEO-QUANTUMHIVE`. El token de instalación se genera al vuelo (App ID +
  private key + installation ID ya están en env vars de Cloud Run), dura 1
  hora y se descarta — **no hay token fijo que guardar ni copiar**. Para que
  el CEO local pushee ramas falta usar ese token como credential de `git` en
  `AdaptadorModeloDirecto` (o la sesión GitHub de las CLIs). Sigue siendo el
  único pendiente del ítem 3.
- **Documento para seguir con ChatGPT**: el resumen y el esquema de lo hecho
  quedaron en `documentacion/RESUMEN_PARA_CHATGPT.md`.

---

## Comandos

```bash
python herramientas/iniciar_panel.py                          # panel local
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente modelo --un-ciclo
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente claude-code --un-ciclo
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente codex --un-ciclo
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente claude-code --paga aws --un-ciclo
python herramientas/validar_memoria_remota.py <codigo>
python herramientas/aplicar_migraciones.py                        # aplica migraciones pendientes a la base real
python herramientas/validar_memoria_evolutiva.py                  # verificador de memoria evolutiva (aplica y revierte)
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q   # 257 pruebas
cd interfaz && npm test                                        # build + 16 pruebas
cd interfaz && npm run lint
powershell -File herramientas/interruptor_aws.ps1               # prende/apaga AWS Bedrock para el repo actual
aws login                                                        # cuando Bedrock falle con "session has expired"
gcloud run deploy quantumcore-panel --source interfaz --region us-central1 --project bubbly-stone-502214-u7
# panel en línea: https://quantumcore-panel-3eb2wgn6xa-uc.a.run.app
graphify query "lo que busques"                                  # ANTES de abrir archivos, siempre
```

`--agente claude-code` desde la CLI de Claude Code falla con `Not logged in`
cuando lo invoca otro proceso de Claude Code (correrlo desde una terminal
suelta, no desde adentro de otra sesión). `--agente codex` no tiene ese
problema — usa `codex exec`, que no depende de estar corriendo dentro de
otra sesión de Codex.

---

## Para arrancar la sesión nueva

Pegá esto:

```
Retomo QuantumCore en C:\Users\sergio\Desktop\quantumcore-limpio,
rama codex/fase-4-coordinacion-git.

Antes de tocar nada leé, en este orden:
  1. AGENTS.md — la regla dura de usar Graphify antes que abrir archivos
  2. documentacion/ERRORES_Y_TRAMPAS.md
  3. documentacion/HILO_DE_CONTINUIDAD.md — estado completo y qué falta

No leas el repositorio archivo por archivo. Usá `graphify query`.

Arrancá por el Paso 5 del plan operativo (documentacion/planes/PLAN_OPERATIVO.md):
terminar el router de agentes e inteligencias. Ya están las manos que
ejecutan (Claude Code, OpenCode, Codex) y el inventario de cuentas
(quantumcore.proveedores). Falta que quantumcore.politicas_enrutamiento
decida el cerebro en vez de la lista fija en el código, y que
EjecutorDeAgente elija por departamento + tipo de trabajo, no sólo por
departamento.
```
