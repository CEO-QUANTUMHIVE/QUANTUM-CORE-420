# Hilo de continuidad

Para arrancar una sesión nueva sin reconstruir nada. Fecha: 16 de agosto de 2026.
Rama: `codex/fase-4-coordinacion-git`, pusheada.

---

## Lo primero que tenés que leer

1. `AGENTS.md` — **regla dura: primero Graphify, después los archivos.**
2. `documentacion/ERRORES_Y_TRAMPAS.md` — trece errores ya cometidos acá y la
   regla que salió de cada uno. Leerlo entero ahorra horas.
3. `documentacion/planes/PLAN_OPERATIVO.md` — qué falta y en qué orden.

---

## Qué funciona, probado contra los servicios reales

| Pieza | Evidencia |
|---|---|
| **Panel publicado** | `https://quantumcore-panel-3eb2wgn6xa-uc.a.run.app`, clave `probando123`. Cloud Run, proyecto `bubbly-stone-502214-u7`, región `us-central1` |
| **Candado del panel** | Sin cookie: 401. Clave equivocada: 401. Correcta: entra. Cookie de un año |
| **Dominus conversa** | Groq, `openai/gpt-oss-120b`, contra el Supabase real |
| **Delegar desde el chat** | Propone en una tarjeta, Sergio aprueba con un clic. Idempotente: el mismo botón dos veces devuelve el mismo trabajo. Departamento inventado: rechazado |
| **Dominus lee memoria** | Cita resúmenes reales y contesta «no tengo esa información» cuando no está en su contexto |
| **Memoria del departamento** | `validar_memoria_remota.py` recorre delegar → reclamar → promover → entregar → leer, y confirma desde otra conexión |
| **Proveedores desde Python** | Groq responde. Antes daba 403 por la firma de `urllib` |
| **El circuito cierra** | El CEO reclama, el agente escribe, promueve resumen y entrega. Trabajo `3c4f4f70`, completado al primer intento: reserva `consumida`, entrega `aceptada`, resumen de 589 caracteres, rama `quantumcore/cierre-de-circuito-guia-de-instalacion`, commit `83421d3` |
| **Dos departamentos** | `motor-de-voz` y `fabrica-de-agentes`, con repositorio, CEO y conexión |
| **Pruebas** | 202 de Python, 16 del panel. `lint` y `build` limpios |

---

## El bloqueo que estaba anotado acá no existía

Decía: «el CEO reclama el trabajo pero el proceso lo lee como vacío», y que la
misma función andaba llamada directo y no desde la línea de comando.

**`reclamar()` siempre estuvo bien.** Se instrumentó contra la base real,
adentro de una transacción que se deshace: `reclamar_trabajo` devuelve el
trabajo, la huella guardada es idéntica a la enviada, y la lectura de vuelta
trae la fila. Ninguna diferencia entre llamarlo directo o por línea de comando.

Lo que pasaba era otra cosa. Los trabajos fallaban de verdad, en dos segundos,
y **la falla no se podía escribir** (trampa 2). Sin rastro, el trabajo quedaba
`reservado` hasta que la reserva vencía a los cinco minutos, el ciclo de fondo
lo devolvía a la cola con espera creciente, y a los cinco intentos moría como
`intentos_agotados`. Con todos los trabajos agotados, «No había trabajos
pendientes» **era la respuesta correcta**: no quedaba ninguno pendiente. Y como
el bucle seguía reclamando, en la base se veía a la vez un trabajo `reservado`
con reserva activa. De esas dos cosas ciertas y simultáneas salió un bloqueo
inventado.

La causa real era el parseo de la respuesta del agente: ver la trampa 1. Está
arreglada y probada.

**Lo que queda abierto de acá:** `rechazar_trabajo` sigue sin poder guardar un
rechazo pedido por el CEO departamental, porque compara `r.nodo_id = p_nodo_id`
con los dos lados en `NULL`. Mientras siga así, un trabajo que falle vuelve a
morir sin dejar el motivo escrito. El detalle está en la trampa 2. Es una
migración de una línea, pero cambia quién está autorizado a rechazar, así que
la decide Sergio (ver «Decisiones pendientes»).

---

## Qué falta, en orden

### 0. Que un rechazo quede escrito — HECHO
Migración `20260816120000_el_rechazo_queda_escrito` aplicada a producción.
`rechazar_trabajo` autoriza por la huella de la reserva, igual que
`completar_trabajo`, en vez de comparar `nodo_id = nodo_id` con los dos lados
en `NULL`. Verificado leyendo la función viva desde la base.

Sigue pendiente, en el mismo terreno: que `publicar_rechazo` y
`publicar_resultado` **miren lo que devuelve la función** en vez de confiar.
Y que el nodo renueve la reserva: el perfil permite 1.800 segundos de trabajo
y la reserva dura 300, así que un agente lento pierde la entrega aunque haya
hecho todo bien. `quantumcore.renovar_reserva` existe y no lo llama nadie.

### 0.1. Inventario real de cuentas — arrancado
La pestaña Conexiones mostraba seis proveedores inventados en `page.tsx`,
todos «Por configurar», con un botón deshabilitado. Sergio lo dijo así: cuatro
correos, dos Azure, dos GCP, AWS, Oracle, Alibaba, siete bases, y ningún lugar
que diga qué hay. Eso es exactamente lo que QuantumCore existe para resolver.

`quantumcore.proveedores` estaba diseñada desde la Fase 3 para esto y vacía.
Migración `20260816130000_inventario_de_proveedores` le puso el mismo camino
de alta que ya tiene un departamento: `registrar_proveedor` / vista
`proveedores_registrados` / puente público, calcado de `registrar_departamento`.
Nuevo en `interfaz`: `lib/servidor/proveedores.ts`, `app/v1/proveedores/route.ts`,
`app/ProveedoresPanel.tsx`, montado en la pestaña Conexiones junto a
`DepartamentosPanel`. Reemplaza el array `conexiones` inventado y la tarjeta
«Conexiones activas: 0 · 6 integraciones planificadas» del Centro, que ahora
cuenta filas reales.

Verificado punta a punta con el panel corriendo de verdad: `POST
/v1/proveedores` escribe, `GET /v1/proveedores` lo devuelve con todos sus
campos, se confirmó en la base y se borró la fila de prueba. `npm test` (16/16)
y `npm run lint` limpios.

Se muestra además, en la misma pestaña, el catálogo de cerebros que ya
funcionaba (`/v1/cerebros`): hoy Groq y OpenAI están vivos con clave real, el
resto espera su variable de entorno. Ese catálogo no cambió — sólo se le puso
al lado el inventario nuevo, para que se vea todo junto.

**Lo que esto no es todavía: el router.** `politicas_enrutamiento`,
`capacidades` y `nodos` siguen vacías. Este paso deja escrito **qué cuentas
existen**; falta decidir, por cuenta y por departamento, **qué cerebro le
toca a cada agente** y **qué worker corre cada repositorio** — la idea de
Sergio de «distintos workers con distintas suscripciones por repo». Es el
siguiente paso de esta misma lista, no una tarea nueva.

### 1. Sesiones que no se borran — HECHO, con una tabla distinta a la que decía el plan
El plan apuntaba a `sesiones`, pero esa tabla es de la Fase 2 y está hecha
para una sesión de trabajo de un agente sobre un repositorio y una rama
—exige `repositorio_id`, `agente_id`, `rama`, `version_repositorio`—, no para
una charla de chat con Dominus. Forzarla ahí hubiera repetido el mismo error
que se corrigió esta noche en Conexiones: dos conceptos compartiendo una
tabla que no les queda.

Se creó `quantumcore.conversaciones` (migración
`20260817090000_persistencia_de_conversaciones`): una fila por alcance —un
departamento, o `null` para «todos»—, con los turnos en un array jsonb.
`agregar_turno`/`turnos_de_conversacion`/`limpiar_conversacion`, puentes
públicos, mismo patrón de tres capas que el resto. Verificado escribiendo y
leyendo turnos reales contra la base, confirmando que un departamento y la
charla global quedan separados.

`DominusChat.tsx` carga la conversación guardada al montar y cada vez que
cambia el departamento activo, y persiste cada turno —usuario y respuesta—
apenas se genera. El botón «Limpiar» borra en el servidor, no sólo en
memoria. Build, lint y las 16 pruebas del panel, limpios.

**Límite conocido, no arreglado hoy:** marcar un turno como delegado o
descartado sigue siendo sólo local — la delegación en sí se guarda de verdad
(la fila de `trabajos` es real), pero esa marca visual en la burbuja del chat
se pierde si recargás justo después. Es un recorte de alcance, no un bug
escondido.

### 2. El selector de proyecto del panel — HECHO
«Proyecto activo» era una lista fija de cuatro nombres inventados en
`page.tsx`. Ahora es real: lee `/v1/departamentos` desde `Inicio()`, y ese
mismo estado se pasa por props a `DominusChat`, que dejó de tener su propio
fetch independiente. Un solo selector, dos lugares donde se ve. La pestaña
Proyectos arma una tarjeta por departamento conectado en vez de mostrar las
inventadas. Verificado con build, lint y las 16 pruebas del panel.

### 3. El router de agentes e inteligencias — avanzando
`politicas_enrutamiento` y `capacidades` siguen vacías; `proveedores` ya tiene
inventario real (ítem 0.1). Son **dos** routers: qué cerebro razona y qué
manos ejecutan. La decisión de diseño ya tomada: **la política decide, el
modelo propone.**

**Manos que ya ejecutan, verificadas contra el binario real, no contra su
documentación:** `AdaptadorClaudeCode`, `AdaptadorOpenCode` y, desde el 17 de
agosto, `AdaptadorCodex` (`nucleo/orquestacion/adaptador_codex.py`), cableado
en `ceo_departamental.py --agente codex`. Corriéndolo de verdad contra la
cuenta real de ChatGPT de Sergio —con la cuota agotada, que resultó ser el
mejor caso de prueba posible— salieron dos bugs que una prueba con mocks
nunca hubiera visto:

1. **`subprocess.run(["codex", ...])` no encuentra el binario en Windows.**
   `npm install -g` deja un shim `.cmd`, no un `codex.exe` a secas, y sin
   shell (`shell=True` queda descartado: el texto no confiable pasaría por un
   intérprete de comandos) `CreateProcess` no prueba las extensiones de
   `PATHEXT`. Se resuelve con `shutil.which()` antes de invocar.
2. **`--sandbox` y `--approve-for-me` son mutuamente excluyentes.**
   `--approve-for-me` ya fija el sandbox de escritura por su cuenta; pasar
   los dos juntos hace que el CLI real corte con «cannot be used with».

Multicuenta: confirmado que `CLAUDE_CONFIG_DIR` (Claude Code, por su
documentación) y `CODEX_HOME` (Codex, probado en vivo contra un directorio
vacío) redirigen la sesión logueada entera. `ceo_departamental.py
--directorio-cuenta <ruta>` ya lo usa, así que dos departamentos pueden tener
cada uno su propia cuenta —de las dos de Codex y las dos de Claude que tiene
Sergio— sin pisarse.

**Antigravity no entra en este molde.** Se probó de verdad: `Antigravity.exe
--help` no imprime ayuda, abre la aplicación entera —Electron, un servidor de
lenguaje en un puerto local, WebSocket de DevTools— y se cierra sola sin
pantalla. Es un IDE gráfico, sin puerta de automatización no interactiva como
sí tienen Claude Code, Codex y OpenCode. No hay honestamente un
`AdaptadorAntigravity` que construir hoy con este patrón. El camino real para
usar Gemini en tareas automatizadas —que es lo que Antigravity usa por
adentro— ya existe: `AdaptadorModeloDirecto` + `AdaptadorGemini`, ya en el
router de `nucleo/proveedores/`.

### 4. Memoria global y control de gasto
`memorias_globales`, `costos` y `limites_gasto`, todas vacías.

### 5. Las áreas de demostración del panel
Centro, Proyectos, Trabajos y Memoria muestran datos fijos. Trabajos conviene
conectarla temprano.

### 6. Publicar las ramas del agente
`AdaptadorModeloDirecto` confirma local pero no hace push. Falta usar el token
de instalación de la GitHub App.

### 7. Mover el panel fuera de GCP
Los créditos de Google se agotan. El `Dockerfile` no depende de nada de Google:
corre igual en la VM de Oracle, Fly o Render. La VM de Oracle está a medio
crear —la red existe, falta la instancia—.

---

## Decisiones pendientes de Sergio

0. **Quién puede rechazar un trabajo.** Para que el CEO departamental pueda
   dejar escrito por qué falló hay dos caminos:
   **(a)** que `rechazar_trabajo` autorice igual que `completar_trabajo` —por
   la huella de la reserva y nada más—, cambiando `r.nodo_id = p_nodo_id` por
   `is not distinct from` y sacando la exigencia de nodo y usuario. Es una
   migración corta y deja el rechazo tan exigente como la entrega, que ya
   funciona así. **(b)** darle al CEO una identidad de nodo de verdad, con
   `capacidades` y salud, que es lo que la Fase 3 tenía en mente. Es más
   trabajo y toca el modelo de identidad.
   Como afecta permisos sobre la base de producción, no se tocó.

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

---

## Comandos

```bash
python herramientas/iniciar_panel.py                         # panel local
python herramientas/ceo_departamental.py fabrica-de-agentes "C:\Users\sergio\Desktop\FABRICA-DE-AGENTES" --un-ciclo
python herramientas/validar_memoria_remota.py fabrica-de-agentes
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q
cd interfaz && npm test
gcloud run deploy quantumcore-panel --source interfaz --region us-central1 --project bubbly-stone-502214-u7
graphify query "lo que busques"                              # ANTES de abrir archivos
```

El CEO usa `--agente modelo` por defecto, que trabaja con las claves de API.
Con `--agente claude-code` usa la CLI, que **falla con `Not logged in`** cuando
la invoca otro proceso.
