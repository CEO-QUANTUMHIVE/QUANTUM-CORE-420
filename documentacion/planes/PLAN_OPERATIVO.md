# De coordinar a operar

Plan para que QuantumCore deje de ser un coordinador que no sabe nada y pase a
ser el centro de conexiones y memoria.

Fecha: 15 de agosto de 2026.

---

## 1. El diagnóstico, con números

Sergio probó el panel y encontró tres cosas:

1. Preguntó por «el repo» estando en la pestaña de Fábrica Web, y Dominus le
   pidió que aclarara cuál.
2. Preguntó por las novedades de Fábrica de Agentes, y Dominus contestó que no
   estaba conectado, inventando a partir de lo que tenía en la conversación.
3. Recargó y se perdió el historial.

Las tres son ciertas y las tres tienen la misma raíz: **Dominus conversa a
ciegas.** No lee memoria, no lee eventos, no sabe en qué proyecto estás
parado, y no recuerda nada entre recargas.

Pero el problema no es que falte construir. Esto es lo que ya hay en la base:

| Tabla | Filas | Estado real |
|---|---|---|
| `eventos`, `eventos_salida` | 7 | El bus de eventos funciona: los trabajos ya emiten |
| `resumenes_departamento` | 0 | La memoria por repositorio existe, con su función de escritura. Nadie la usa |
| `memorias_globales` | 0 | La memoria global existe. Vacía |
| `politicas_enrutamiento` | 0 | El router de agentes ya está modelado: departamento, proveedor, capacidad, tipo de trabajo, modelo, prioridad, costo máximo |
| `proveedores`, `capacidades` | 0 | Idem |
| `sesiones` | 0 | Existe. Por eso se pierde el historial |
| `costos`, `limites_gasto` | 0 | Existen. Nadie mide lo que se gasta |

Treinta y siete tablas con permisos, auditoría y retrocesos. En código:
`ConstructorDeContexto` (Fase 2), el enrutador de proveedores, y tres
adaptadores de agente —Claude Code local, OpenCode por HTTPS, agente remoto
por SSH—.

**Nada de esto está enchufado al chat.** El panel corre en TypeScript sobre
Cloudflare; el orquestador corre en Python. El chat nunca aprendió a usar lo
que el orquestador ya sabe hacer.

---

## 2. El orden, y por qué

### Paso 0 — Que un trabajo se ejecute de verdad

Nada de lo demás importa si el trabajo delegado nunca corre. Hoy hay dos
trabajos esperando y ninguno se ejecutó.

El bloqueo no es de código: `AdaptadorClaudeCode` lanza `claude -p` como
subproceso, y falla con `Not logged in` cuando se lo llama desde adentro de
otra sesión de Claude Code. Hay que correr `ceo_departamental.py` desde una
terminal propia y ver qué dice.

**Es el paso que convierte esto de maqueta probada en sistema que trabaja.**
También cierra la puerta de la Fase 5a, que hoy está aprobada con dobles de
prueba y no con el recorrido vivo.

### Paso 1 — Memoria por repositorio

Es la respuesta directa a «los repos no tienen memoria».

La tabla `resumenes_departamento` y la función `registrar_resumen_promovido`
ya existen desde la Fase 5a. Lo que falta: **que el CEO promueva un resumen
cuando termina un trabajo.** Qué se hizo, en qué rama, con qué commit, qué se
aprendió.

Sin esto, cada trabajo empieza de cero y el departamento no acumula nada.

### Paso 2 — Que Dominus lea antes de hablar

Hoy la ruta del chat manda al modelo la conversación y nada más. Tiene que
mandar además, del departamento en foco:

- Los últimos resúmenes promovidos
- Los eventos recientes
- Los trabajos abiertos y su estado

`ConstructorDeContexto` ya hace exactamente esto para la delegación, con la
separación control / contenido de §17.2. Falta el equivalente del lado del
panel.

**Esto arregla el síntoma 2:** Dominus deja de inventar porque pasa a tener
qué leer.

### Paso 3 — El selector de proyecto, de verdad

Hoy «PROYECTO ACTIVO» es decoración: una lista fija en `page.tsx` con cuatro
nombres inventados. No llega a Dominus.

Tiene que salir de los departamentos reales y viajar en cada mensaje como
alcance. **Esto arregla el síntoma 1:** estar parado en Fábrica Web pasa a
significar algo.

### Paso 4 — Sesiones que no se borran

La tabla `sesiones` existe y está vacía. El chat guarda los turnos sólo en
memoria del navegador.

Persistir la conversación por sesión y por departamento. **Arregla el síntoma
3**, y además deja rastro auditable de qué se le pidió a Dominus y qué
contestó.

### Paso 5 — El router de agentes e inteligencias

El grande. Va después de los anteriores porque sin memoria ni contexto, elegir
bien el agente no sirve de nada: elegiría bien para una tarea mal entendida.

Ver la sección 3.

### Paso 6 — Memoria global y costos

`memorias_globales` para lo que cruza departamentos —decisiones, estándares,
lo que aprendió uno y le sirve a otro—. `costos` y `limites_gasto` para que
varios agentes en paralelo no quemen la suscripción en silencio.

---

## 3. El router de agentes e inteligencias

Sergio lo planteó así: OpenCode para tareas repetitivas, Antigravity para
visión y clonación de webs, Claude Code para lo complejo, agentes atendiendo
el frontend de cada proyecto. Planificar con Opus y GPT-5.6, delegar la
escritura a subagentes según complejidad, usando los créditos de las nubes.

Es correcto, y son **dos routers distintos** que conviene no mezclar.

### Router de inteligencias: qué cerebro razona

Ya existe, dos veces —`nucleo/proveedores/enrutador.py` en Python y
`interfaz/lib/servidor/cerebros.ts` en TypeScript—. Cubre Groq, OpenAI,
OpenRouter, Gemini, Vertex, Azure, Alibaba y DeepSeek.

Lo que le falta: hoy decide por una **lista de preferencia fija en el código**.
Tiene que decidir por `politicas_enrutamiento`, que ya tiene las columnas
justas: `tipo_trabajo`, `capacidad`, `modelo`, `prioridad`, `costo_maximo`.

Eso permite reglas como «planificar → Opus; escribir código simple → Groq;
visión → Gemini» sin tocar código, y con techo de gasto por regla.

### Router de agentes: qué manos ejecutan

Los adaptadores existen: `AdaptadorClaudeCode`, `AdaptadorOpenCode`,
`adaptador_agente_ssh`. Falta uno para Antigravity, que Sergio ya tiene
funcionando.

Lo que falta de verdad es **la elección**. Hoy `EjecutorDeAgente` mapea
departamento → un adaptador. Tiene que mapear departamento + tipo de trabajo →
adaptador.

### Quién decide

Ésta es la decisión de diseño importante, y conviene resolverla igual que la
delegación desde el chat:

> **La política decide, el modelo propone.**

Dominus puede sugerir «esto es visión, iría Antigravity». Pero quien autoriza
es la tabla: si no hay una política que permita Antigravity para ese
departamento y ese tipo de trabajo, no va. Si el costo estimado supera el
techo, no va.

Un modelo eligiendo su propio ejecutor sin límite es exactamente el agujero
que §17.2 evita. Ya está resuelto para delegar; se aplica igual acá.

---

## 4. ¿Un CEO por departamento, o varios agentes?

**Un CEO por departamento. Varios agentes debajo.**

El CEO es la identidad y la autoridad: quien reclama trabajo, quien responde
por lo entregado, quien promueve resúmenes a la memoria del departamento. Que
haya uno solo es lo que hace que la auditoría signifique algo.

Los agentes son manos. Un mismo CEO puede tener a Claude Code para lo pesado,
OpenCode para lo repetitivo y Antigravity para lo visual, y elegir según el
trabajo. La estructura ya lo permite: `EjecutorDeAgente` registra adaptadores
por departamento, y sólo hay que extender la clave.

Sobre juntar Claude y Codex en Claude Code: se puede, y hoy es lo más simple.
Claude Code ya acepta cambiar de backend por entorno —suscripción, Bedrock o
Vertex— con la opción `--paga` que ya está en `ceo_departamental.py`. Un solo
adaptador, tres formas de pagarlo.

---

## 5. Lo que conviene no hacer todavía

- **Las áreas de demostración del panel** —Centro, Proyectos, Memoria— no
  tienen que volverse reales hasta que haya datos reales que mostrar. Trabajos
  es la excepción: conviene conectarla temprano para ver el estado sin entrar
  a la base.
- **Unificar los dos routers de cerebros.** Duplicar Python y TypeScript
  duele, pero unificarlos ahora obliga a decidir dónde vive el orquestador
  antes de tiempo. Cuando el panel y los agentes vivan en la misma máquina
  —la VM de Oracle— la respuesta va a ser obvia.
- **Agentes atendiendo frontends de clientes.** Es otro producto, con otro
  perfil de riesgo. Va después de que el circuito interno funcione.

---

## 6. Resumen en una línea

Lo construido está bien y alcanza. Lo que falta es que un trabajo se ejecute,
que deje memoria, y que Dominus lea esa memoria antes de hablar. Con eso deja
de inventar. El router viene después, y ya tiene su tabla esperando.
