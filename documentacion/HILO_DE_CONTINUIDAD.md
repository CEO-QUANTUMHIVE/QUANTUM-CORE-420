# Hilo de continuidad

Para arrancar una sesión nueva sin reconstruir nada. Fecha: 18 de agosto de 2026.
Rama: `codex/fase-4-coordinacion-git`, pusheada, árbol limpio.
Último commit: `b97f7f2` — `feat: router de agentes por tipo de trabajo y política de proveedores (Paso 5)`.

Esta vez la sesión que sigue puede ser en **OpenCode**, no en Claude Code. Lo
de abajo no asume ninguna herramienta en particular — asume el repositorio,
la base y el plan, que son los mismos para cualquiera.

---

## Lo primero que tenés que leer, en este orden

1. `AGENTS.md` — **regla dura: primero Graphify, después los archivos.**
   Antes de abrir un archivo para buscar algo: `graphify query "..."`. Sólo se
   salta si ya sabés la ruta exacta, o si el grafo no cubre lo que buscás —y
   en ese caso, `graphify update`, no buscar a mano—.
2. `documentacion/ERRORES_Y_TRAMPAS.md` — quince errores ya cometidos acá y la
   regla que salió de cada uno. Leerlo entero ahorra horas. Las últimas dos
   —14 y 15— son de esta noche: no confiar en que una CLI se comporta como su
   documentación dice, verificar contra el binario real.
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
| **6 — Memoria global y control de gasto** | 🟡 Avanzando. Las tablas y funciones de base existen; falta enchufarlas (ver sección de abajo). |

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
  **Falta aplicar la migración a la base real.**
- **`memorias_globales` / `decisiones_globales`**: ❌ sigue faltando la
  función que promueve un resumen departamental a memoria global, con su flujo
  pendiente → aprobada. Es lo siguiente del Paso 6.

### Fuera del plan operativo, pendiente de antes
- **Las áreas de demostración del panel** —Trabajos y Memoria siguen con
  datos fijos. El plan dice explícitamente no tocar Memoria todavía; Trabajos
  conviene conectarla temprano.
- **Publicar las ramas del agente.** `AdaptadorModeloDirecto` confirma local
  pero no hace push. Falta el token de instalación de la GitHub App.
- **Mover el panel fuera de GCP** antes de que se acaben los créditos. El
  `Dockerfile` no depende de nada de Google. La VM de Oracle está a medio
  crear.
- **`publicar_rechazo`/`publicar_resultado` no miran lo que devuelven las
  funciones de la base** — confían en que salió bien. Y `renovar_reserva`
  existe y nadie la llama: un agente que tarda más de 5 minutos en una tarea
  de hasta 1.800 segundos permitidos pierde la reserva antes de entregar.

---

## Comandos

```bash
python herramientas/iniciar_panel.py                          # panel local
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente modelo --un-ciclo
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente claude-code --un-ciclo
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente codex --un-ciclo
python herramientas/ceo_departamental.py <codigo> "<ruta>" --agente claude-code --paga aws --un-ciclo
python herramientas/validar_memoria_remota.py <codigo>
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q   # 231 pruebas
cd interfaz && npm test                                        # build + 16 pruebas
cd interfaz && npm run lint
powershell -File herramientas/interruptor_aws.ps1               # prende/apaga AWS Bedrock para el repo actual
aws login                                                        # cuando Bedrock falle con "session has expired"
gcloud run deploy quantumcore-panel --source interfaz --region us-central1 --project bubbly-stone-502214-u7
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
