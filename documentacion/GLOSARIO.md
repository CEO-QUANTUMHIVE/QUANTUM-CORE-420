# Glosario obligatorio de QuantumCore

Este glosario fija una terminología única para documentos, código propio, base, API, eventos y pantallas. Los nombres exigidos por herramientas o bibliotecas externas se conservan cuando no pueden traducirse.

## Organización

| Nombre obligatorio | Significado |
|---|---|
| QuantumHive | ecosistema completo de departamentos y productos |
| QuantumCore | centro operativo, memoria global y plano de control |
| Sergio | autoridad humana final |
| Dominus | CEO general y orquestador global |
| departamento | módulo autónomo de QuantumHive con límites propios |
| CEO departamental | orquestador responsable de un departamento |
| subagente | agente que ejecuta un trabajo acotado dentro de un departamento |

## Componentes

| Nombre obligatorio | Significado |
|---|---|
| `ServicioOrquestador` | valida el objetivo, aplica políticas y coordina su ejecución |
| `ServicioDeMemoria` | guarda y recupera memoria operativa con procedencia |
| `ConstructorDeContexto` | reúne contexto verificable dentro de un presupuesto |
| `RegistroDeDepartamentos` | mantiene departamentos, responsables y conexiones |
| `AdaptadorDeDepartamento` | consulta o acciona un departamento mediante un contrato tipado |
| `ServicioDeTrabajos` | crea, reserva, reintenta, cancela y finaliza trabajos durables |
| `ServicioDeEventos` | registra y distribuye hechos durables |
| `RegistroDeProveedores` | mantiene proveedores, salud, límites y referencias a credenciales |
| `AdaptadorDeProveedor` | traduce el contrato común al de un proveedor |
| `RegistroDeNubes` | mantiene cuentas, regiones, servicios y capacidades de nube |
| `AdaptadorDeNube` | traduce el contrato común al de una nube |
| `RegistroDeModelos` | mantiene modelos, capacidades, costos y disponibilidad |
| `RegistroDeNodos` | mantiene máquinas, capacidades y señales de actividad |
| `PoliticasDeEnrutamiento` | define qué recurso puede usar cada departamento |
| `EnrutadorDeProveedores` | selecciona proveedor y modelo |
| `EnrutadorDeEjecucion` | selecciona agente, nodo, herramienta o nube |
| `NodoQuantum` | conecta y ejecuta acciones permitidas en una máquina o entorno |
| `MetagrafoDeDepartamentos` | relaciona departamentos, repositorios, bases, nubes y capacidades |
| `GitHub App` | integración privada y limitada con repositorios seleccionados |

## Memoria y conocimiento

| Nombre obligatorio | Significado |
|---|---|
| diario de sesión | registro verificable de una sesión de agente |
| memoria departamental | conocimiento colectivo interno y aislado de un módulo |
| memoria global | conocimiento promovido necesario para operar QuantumHive |
| resumen promovido | conocimiento departamental publicado al plano central |
| grafo aislado | grafo Graphify de un único repositorio |
| metagrafo | relaciones globales y referencias a grafos aislados |
| procedencia | origen, autor, fecha, versión y evidencia de un dato |
| vigencia | condición que indica si un conocimiento sigue siendo aplicable |

## Conceptos operativos

| Usar | Evitar en nombres propios del sistema |
|---|---|
| trabajo | job |
| nodo | runner, executor |
| ejecutor | executor |
| adaptador | adapter |
| enrutador | router |
| flujo de trabajo | workflow |
| procesador | worker |
| bandeja de salida | outbox |
| bandeja de entrada | inbox |
| señal de actividad | heartbeat |
| reserva temporal | lease |
| reclamo atómico | atomic claim |
| reintento | retry |
| alternativa | fallback |
| tiempo límite | timeout |
| carga de datos | payload |
| entorno de ejecución | runtime |
| despliegue | deploy |
| repositorio | repo |
| conversación | chat |
| panel de control | dashboard |
| producto mínimo viable | MVP |
| solicitud de cambio | pull request |
| espacio de trabajo | worktree |

Las palabras evitadas pueden aparecer al citar nombres reales de APIs, comandos o formatos externos.

## Estados de un trabajo

```text
pendiente
reservado
en_ejecucion
en_revision
esperando_aprobacion
completado
fallido
cancelado
vencido
```

## Estados de una conexión

```text
no_configurada
configurada
disponible
degradada
desconectada
revocada
```

## Eventos iniciales

```text
sesion.iniciada
sesion.finalizada
objetivo.creado
trabajo.creado
trabajo.reservado
trabajo.iniciado
avance.publicado
rama.creada
commit.registrado
decision.registrada
bloqueo.detectado
aprobacion.solicitada
aprobacion.resuelta
trabajo.completado
trabajo.fallido
despliegue.completado
departamento.salud_actualizada
memoria.promovida
contrato.actualizado
```

## Nombres propios que no se traducen

QuantumCore, QuantumHive, Dominus, Graphify, Supabase, Postgres, pgvector, Git, GitHub, GitHub App, Cloud Run, MCP, API, Codex, Claude Code, OpenCode, OpenAI, Anthropic, Gemini, AWS, Google Cloud, Microsoft Azure, Cloudflare, Vercel y Render.

Los nombres heredados se mantienen al citar archivos o símbolos existentes. El código nuevo y la documentación propia siguen este glosario.
