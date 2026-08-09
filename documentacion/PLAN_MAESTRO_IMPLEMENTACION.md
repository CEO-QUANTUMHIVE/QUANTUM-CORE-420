# Plan maestro de implementación federada de QuantumCore

> Estado: propuesta completa para auditoría de Opus y aprobación final de Sergio.
>
> Este documento no autoriza todavía la implementación. El trabajo de código comienza únicamente después de cerrar los hallazgos críticos de la auditoría y recibir la aprobación de Sergio.

## 1. Propósito

QuantumCore será el centro operativo interno de QuantumHive. Su función es permitir que Sergio y Dominus conozcan, coordinen y midan el trabajo de toda la empresa sin mezclar el código, la memoria detallada ni los datos de dominio de los departamentos.

QuantumCore tiene cuatro responsabilidades centrales:

1. orquestar objetivos, trabajos, aprobaciones y resultados globales;
2. mantener la memoria operativa global de QuantumHive;
3. conectar departamentos, agentes, repositorios, bases, nubes y proveedores mediante contratos estables;
4. presentar un panel general con estado, progreso, costos, riesgos y métricas verificables.

El núcleo no será una fábrica web, un motor de voz, un catálogo de videos, un entorno de desarrollo ni un ejecutor irrestricto. Esas capacidades viven en departamentos independientes y QuantumCore las consulta o acciona de forma controlada.

## 2. Resultado esperado

Sergio podrá trabajar con Dominus sobre una necesidad global y obtener una respuesta basada en el estado real de toda QuantumHive. Cuando el trabajo pertenezca a un departamento, Dominus lo delegará al CEO correspondiente. Ese CEO organizará sus agentes, ramas y trabajos internos, y publicará al centro solamente el progreso, las decisiones, los bloqueos y los resultados que tengan importancia global.

Ejemplo:

```text
Sergio
  -> Dominus: "Continuemos la Fábrica Web y coordiná a OpenCode"
  -> QuantumCore recupera contexto global y estado del departamento
  -> Dominus crea o delega un trabajo al CEO de Fábrica Web
  -> el CEO abre trabajos internos y asigna ramas separadas
  -> los subagentes trabajan sin pisarse
  -> el CEO valida, integra y publica avances
  -> QuantumCore actualiza memoria, métricas, dependencias y estado global
  -> Dominus informa a Sergio con trazabilidad y evidencia
```

El mismo contrato debe funcionar para Codex, Claude Code, OpenCode y futuros agentes, aunque cada uno use un adaptador diferente.

## 3. Decisiones aprobadas conceptualmente

### 3.1 Federación por departamentos

Cada departamento de QuantumHive es un módulo autónomo y posee:

- un repositorio Git propio;
- una base de datos propia para su verdad de dominio;
- una memoria colectiva interna aislada;
- un grafo Graphify propio y reconstruible;
- un CEO orquestador departamental;
- subagentes con capacidades y permisos limitados;
- sus ramas, espacios de trabajo, pruebas y despliegues;
- sus secretos y dependencias, sin compartirlos por defecto con otros departamentos.

### 3.2 Jerarquía operativa

- Sergio es la autoridad final y aprueba las decisiones sensibles o irreversibles.
- Dominus es el CEO general y orquestador global.
- Cada CEO departamental gobierna únicamente su departamento.
- Los subagentes ejecutan trabajos concretos dentro de un alcance explícito.
- Los nodos de ejecución realizan acciones autorizadas en máquinas, herramientas o nubes específicas.

### 3.3 Separación de la verdad

QuantumCore conserva la verdad del plano de control global. Cada departamento conserva la verdad de su dominio. Ninguna sincronización debe copiar bases completas ni convertir a QuantumCore en dueño de datos que pertenecen a otro módulo.

### 3.4 Integración por contratos

La unión del ecosistema se realiza con:

- eventos para comunicar hechos;
- adaptadores, API o MCP para consultar y accionar;
- memoria promovida para compartir conocimiento relevante;
- un metagrafo para registrar relaciones globales;
- grafos aislados para comprender cada repositorio en profundidad.

Un evento no reemplaza una consulta. Un grafo no reemplaza una base. Una memoria no reemplaza el historial auditable. Cada pieza tiene una sola responsabilidad.

## 4. Mapa conceptual

```mermaid
flowchart TB
    Sergio["Sergio - autoridad final"] --> Dominus["Dominus - CEO general"]
    Dominus --> Core["QuantumCore - plano de control"]

    Core --> MemoriaGlobal["Memoria global"]
    Core --> Trabajos["Trabajos y aprobaciones"]
    Core --> Eventos["Bus de eventos durable"]
    Core --> Metagrafo["Registro y metagrafo"]
    Core --> Enrutamiento["Enrutamiento de modelos, proveedores y nubes"]
    Core --> Metricas["Métricas, costos y auditoría"]

    Eventos <--> CEOWeb["CEO Fábrica Web"]
    Eventos <--> CEOVoz["CEO Motor de Voz"]
    Eventos <--> CEOVideo["CEO Catálogo de Videos"]

    CEOWeb --> Web["Repositorio + base + memoria + grafo"]
    CEOWeb --> AgentesWeb["Codex / OpenCode / subagentes"]
    CEOVoz --> Voz["Repositorio + base + memoria + grafo"]
    CEOVoz --> AgentesVoz["Claude Code / subagentes"]
    CEOVideo --> Video["Repositorio + base + memoria + grafo"]
    CEOVideo --> AgentesVideo["Agentes especializados"]

    Core -. "consulta o acción tipada" .-> CEOWeb
    Core -. "consulta o acción tipada" .-> CEOVoz
    Core -. "consulta o acción tipada" .-> CEOVideo
```

## 5. Límites de autoridad

### 5.1 Sergio

- fija objetivos globales y prioridades;
- aprueba cambios sensibles, costos relevantes y acciones irreversibles;
- puede detener, reordenar o cancelar trabajo;
- recibe una vista global comprensible, sin necesitar leer registros técnicos crudos.

### 5.2 Dominus

- interpreta objetivos globales;
- construye contexto con evidencia;
- detecta el departamento responsable y sus dependencias;
- delega en el CEO departamental, sin administrar directamente cada subagente;
- coordina trabajos que cruzan varios departamentos;
- aplica políticas, solicita aprobaciones y consolida resultados;
- no salta los permisos del departamento ni ejecuta comandos libres.

### 5.3 CEO departamental

- mantiene el contexto operativo de su módulo;
- descompone objetivos en trabajos internos;
- asigna agentes, capacidades, ramas y espacios de trabajo;
- evita que dos agentes modifiquen el mismo alcance sin coordinación;
- valida pruebas, entregas e integración antes de publicar una finalización;
- promueve a QuantumCore avances, decisiones, riesgos y métricas relevantes;
- no puede actuar fuera de su departamento sin una delegación explícita.

### 5.4 Subagente

- recibe un trabajo acotado, contexto mínimo y criterios de aceptación;
- trabaja en una rama o espacio aislado;
- publica señales de actividad, avances, evidencias y resultado;
- no decide prioridades globales ni integra por su cuenta cambios ajenos;
- no recibe secretos o permisos que no necesita.

### 5.5 NodoQuantum

`NodoQuantum` será el agente técnico autenticado que conecta una máquina o entorno de ejecución con QuantumCore. Reemplaza la idea de un ejecutor genérico e irrestricto.

Debe:

- iniciar conexiones salientes autenticadas;
- declarar capacidades, repositorios y directorios permitidos;
- reclamar trabajos mediante reserva temporal;
- emitir señal de actividad;
- aplicar listas permitidas de acciones;
- respetar tiempos límite, cancelación y aprobaciones;
- devolver registros y evidencias;
- sobrevivir reinicios sin duplicar trabajos.

No debe aceptar texto libre como comando del sistema ni exponer una terminal remota abierta.

## 6. Propiedad de datos y conocimiento

| Elemento | Propietario | QuantumCore conserva |
|---|---|---|
| Código y ramas de un departamento | Departamento | referencia, versión, estado y métricas |
| Datos de negocio del módulo | Base departamental | identificadores, resúmenes y enlaces autorizados |
| Memoria técnica detallada | Departamento | resúmenes promovidos con procedencia |
| Grafo del repositorio | Departamento | ubicación, versión y capacidad de consulta |
| Objetivos globales | QuantumCore | contenido, prioridad, estado y responsable |
| Trabajos entre departamentos | QuantumCore | ciclo completo, dependencias y resultados |
| Trabajo interno del módulo | Departamento | estado agregado y eventos relevantes |
| Proveedores, nubes y nodos | QuantumCore | registro, salud, políticas y referencias a secretos |
| Secretos | gestor de secretos correspondiente | solamente referencias y permisos |
| Auditoría global | QuantumCore | actor, acción, motivo, fecha, correlación y evidencia |

Regla: QuantumCore no duplica el contenido completo de repositorios, bases o grafos. Conserva el mínimo necesario para coordinar y reconstruir qué ocurrió.

## 7. Memoria federada

La memoria se divide en tres niveles.

### 7.1 Diario de sesión

Cada sesión de un agente registra:

- identidad del agente y herramienta;
- departamento, repositorio, rama y versión;
- objetivo y trabajo asociado;
- contexto entregado;
- avances, decisiones, evidencias y bloqueos;
- entrega final y siguiente paso recomendado.

No se conserva razonamiento privado ni cadena de pensamiento. Se guardan decisiones explícitas, fundamentos útiles, fuentes y resultados verificables.

### 7.2 Memoria colectiva departamental

Es compartida por el CEO y los subagentes del módulo. Incluye:

- arquitectura y convenciones vigentes;
- decisiones técnicas;
- estado del producto;
- tareas, incidentes y deuda conocida;
- resultados de pruebas y despliegues;
- resúmenes de sesiones;
- referencias al código, documentación y grafo local.

Debe estar aislada por `departamento_id` y protegida por permisos. Otro departamento no la consulta de forma directa salvo capacidad publicada y autorización explícita.

### 7.3 Memoria global de QuantumCore

Contiene únicamente información necesaria para operar QuantumHive:

- propósito y estado de cada departamento;
- responsables, capacidades y dependencias;
- decisiones de alcance global;
- objetivos, trabajos, riesgos y bloqueos globales;
- resúmenes promovidos por los CEO;
- costos, salud, métricas e historial de cambios;
- referencias a memorias y grafos departamentales.

### 7.4 Promoción de memoria

El CEO departamental promueve un resumen cuando una novedad:

- modifica el estado o una capacidad pública del módulo;
- afecta a otro departamento;
- crea un riesgo, bloqueo o costo global;
- cambia una interfaz o contrato;
- completa un hito verificable;
- necesita una decisión o aprobación de Sergio o Dominus.

Cada resumen promovido incluye autor, departamento, fecha, versión del repositorio, trabajo, evidencia y vigencia. Las correcciones crean una nueva versión; no reescriben silenciosamente la historia.

### 7.5 Búsqueda

La primera versión usa Postgres y `pgvector` en espacios separados. La búsqueda global respeta permisos y consulta primero los resúmenes centrales. Sólo solicita detalle a la memoria departamental cuando hace falta y el contrato lo permite.

Memanto no es dependencia inicial. Podrá evaluarse como índice reemplazable si demuestra una mejora medible.

## 8. Grafos

Cada repositorio genera su propio `graphify-out`. El grafo:

- explica código, documentos y relaciones internas;
- se versiona con el estado del repositorio;
- es reconstruible y no actúa como fuente de verdad operativa;
- puede ser consultado por el CEO local y, mediante permiso, por Dominus;
- no se fusiona físicamente con todos los grafos del ecosistema.

QuantumCore mantiene un metagrafo pequeño con nodos de alto nivel:

```text
departamento
repositorio
base
servicio
nube
proveedor
nodo
capacidad
contrato
dependencia
referencia_al_grafo
```

El metagrafo sirve para navegar y responder “qué depende de qué”. El detalle técnico sigue en el grafo aislado.

## 9. Bus de eventos

### 9.1 Objetivo

El bus comunica hechos durables entre QuantumCore y los departamentos. La primera versión usa Postgres/Supabase con patrón de bandeja de salida y bandeja de entrada. No se agrega Kafka, Redis u otra plataforma hasta que las métricas demuestren que Postgres no alcanza.

### 9.2 Garantía realista

La entrega será “al menos una vez”. La consistencia se logra con:

- claves de idempotencia;
- consumo transaccional;
- reintentos con espera creciente;
- reserva y vencimiento;
- orden por entidad cuando sea necesario;
- bandeja de eventos fallidos;
- reproducción controlada;
- correlación de punta a punta.

“Sincronización como un reloj suizo” significa que el sistema es observable, recuperable y no pierde hechos confirmados. No significa una promesa imposible de entrega exactamente una vez en todas las redes.

### 9.3 Sobre del evento

```text
evento_id
organizacion_id
departamento_id
tipo
version
productor
fecha_ocurrencia
fecha_registro
correlacion_id
causacion_id
entidad_tipo
entidad_id
clave_idempotencia
carga_de_datos
clasificacion
intento
```

La `carga_de_datos` se valida contra un esquema versionado. No se colocan secretos, archivos completos ni registros técnicos masivos en el evento.

### 9.4 Eventos iniciales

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

Los eventos históricos no cambian de forma. Una evolución incompatible crea una nueva versión.

## 10. Coordinación de trabajos, agentes y ramas

### 10.1 Estados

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

### 10.2 Reclamo seguro

Un agente reclama un trabajo de forma atómica. La reserva tiene propietario, vencimiento y señal de actividad. Si el agente desaparece, el trabajo vuelve a estar disponible según la política de reintentos. La clave de idempotencia evita ejecutar dos veces un efecto ya confirmado.

### 10.3 Aislamiento Git

El CEO departamental:

1. asigna un trabajo a una rama con nombre trazable;
2. declara archivos o áreas previstas;
3. evita asignaciones solapadas o exige coordinación explícita;
4. exige pruebas y evidencia;
5. revisa antes de integrar;
6. publica el commit y resultado a la memoria del módulo;
7. promueve al centro solamente el resumen relevante.

La primera versión no necesita que QuantumCore manipule directamente cada rama. Puede registrar y verificar el proceso mediante la GitHub App y los eventos del CEO departamental.

## 11. Conexión de agentes y herramientas

QuantumCore expondrá un contrato MCP/API pequeño y común. Los nombres visibles y la documentación del repositorio serán en español.

Herramientas iniciales:

```text
iniciar_sesion
obtener_contexto
listar_trabajos
reclamar_trabajo
publicar_avance
registrar_decision
consultar_memoria
enviar_entrega
completar_trabajo
solicitar_aprobacion
```

Adaptadores previstos:

- adaptador Codex;
- adaptador Claude Code;
- adaptador OpenCode;
- adaptador de CEO departamental;
- adaptador `NodoQuantum`.

El adaptador traduce el protocolo particular de la herramienta. Las reglas de trabajo, identidad, memoria y permisos permanecen en QuantumCore o en el CEO departamental correspondiente.

## 12. GitHub App

La integración con repositorios se hará mediante una GitHub App privada instalada únicamente en repositorios seleccionados.

### Permisos mínimos iniciales

- metadatos: lectura;
- contenido: lectura;
- estados y comprobaciones: lectura;
- solicitudes de cambio: lectura;
- webhooks necesarios: recepción validada.

Los permisos de escritura se agregan después, por capacidad y con aprobación. No se usarán tokens personales guardados en el navegador.

### Funciones iniciales

- registrar repositorios y ramas principales;
- recibir cambios, commits y solicitudes de cambio;
- asociar commit, trabajo, sesión y agente;
- conocer el estado de verificaciones;
- alimentar el metagrafo y los resúmenes;
- detectar divergencia entre el estado declarado y Git.

Todo webhook valida firma, fecha y repetición. Los tokens de instalación son breves y se generan en el servidor.

## 13. Enrutamiento de proveedores, modelos y nubes

QuantumCore mantiene registros centrales, pero no acopla el orquestador a marcas.

### Registros

```text
RegistroDeProveedores
RegistroDeModelos
RegistroDeNubes
RegistroDeNodos
RegistroDeBases
PoliticasDeEnrutamiento
```

Cada recurso declara capacidad, costo, límites, región, salud, disponibilidad, departamentos autorizados y referencia al secreto.

### Decisiones separadas

- `EnrutadorDeProveedores`: elige proveedor y modelo según capacidad, política, costo y salud.
- `EnrutadorDeEjecucion`: elige agente, nodo, herramienta o nube capaz de realizar el trabajo.

Los departamentos piden una capacidad; no acceden por defecto a credenciales globales. Una alternativa se usa sólo si cumple la misma política y queda registrada.

### Alcance inicial

La primera entrega conecta:

- un proveedor principal de IA;
- un proveedor alternativo;
- una máquina mediante `NodoQuantum`;
- un destino de despliegue;
- Supabase central;
- la GitHub App.

El resto se agrega con adaptadores después de validar el circuito completo.

## 14. Modelo de datos inicial

### 14.1 Plano central de QuantumCore

```text
organizaciones
departamentos
repositorios
ceos
agentes
nodos
capacidades
dependencias
sesiones
objetivos
trabajos
reservas
entregas
eventos
bandejas_entrada
eventos_fallidos
memorias_globales
resumenes_departamento
decisiones_globales
aprobaciones
conexiones
politicas_enrutamiento
costos
metricas
auditoria
```

### 14.2 Base mínima de cada departamento

Además de sus tablas de dominio, cada módulo necesita el equivalente de:

```text
sesiones
trabajos_internos
memorias
decisiones
entregas
eventos_salida
eventos_entrada
```

No se obliga a todos los departamentos a compartir una misma base física. Sí deben cumplir contratos comunes, identificadores globales y formatos versionados.

### 14.3 Reglas transversales

- identificadores únicos y estables;
- fechas del servidor en UTC;
- `organizacion_id` y `departamento_id` cuando corresponda;
- procedencia y versión en memorias y decisiones;
- claves de idempotencia en trabajos y eventos;
- auditoría inmutable para acciones sensibles;
- borrado lógico o políticas de retención explícitas;
- RLS y privilegio mínimo desde la primera migración.

## 15. Arquitectura técnica inicial

La primera versión será un monolito modular liviano, no un conjunto prematuro de microservicios.

```text
Interfaz web
  -> API QuantumCore
      -> identidad y permisos
      -> Dominus y ConstructorDeContexto
      -> ServicioOrquestador
      -> ServicioDeMemoria
      -> ServicioDeTrabajos
      -> ServicioDeEventos
      -> Registro y metagrafo
      -> Enrutadores
      -> Adaptadores
          -> Supabase/Postgres + pgvector
          -> GitHub App
          -> proveedores de IA
          -> nubes
          -> CEO departamentales
          -> NodoQuantum
```

### Despliegue

- interfaz y API en un servicio de Cloud Run al inicio;
- acceso interno protegido por autenticación y autorización;
- Supabase como plano de control durable;
- gestor de secretos del servidor para credenciales;
- nodos locales o de VM conectados de salida hacia QuantumCore;
- despliegues departamentales independientes.

### Exclusiones iniciales

No se incorporan al núcleo inicial:

- Kubernetes;
- Kafka;
- Redis obligatorio;
- PM2;
- un servicio Python paralelo;
- Memanto obligatorio;
- Graphify como proceso de tiempo de ejecución;
- ejecución dinámica con `AsyncFunction`;
- terminal web irrestricta;
- una base común con todos los datos de dominio;
- un almacén global de interfaz que cargue todo el sistema al abrir.

## 16. Interfaz interna

La interfaz nueva será el panel operativo de Sergio y Dominus. No se reutiliza la aplicación anterior completa; se rescatan solamente conceptos o componentes auditados.

Superficies iniciales:

1. conversación con Dominus;
2. mapa y estado de departamentos;
3. objetivos, trabajos, dependencias y aprobaciones;
4. memoria global y resúmenes departamentales;
5. agentes, sesiones y nodos;
6. proveedores, modelos, nubes y conexiones;
7. métricas, costos, salud y auditoría.

Reglas de rendimiento:

- rutas cargadas bajo demanda;
- consultas paginadas y filtradas en el servidor;
- ningún `select *` global;
- ningún refresco que descargue toda la empresa;
- estados de carga, error, vacío y desconexión reales;
- datos de demostración marcados y separados de producción;
- tareas de IA largas fuera de la petición web normal;
- activos visuales comprimidos y presupuesto de tamaño verificado en cada entrega.

## 17. Seguridad y control

1. Toda persona, agente, CEO, nodo y servicio tiene identidad propia.
2. Cada identidad recibe capacidades mínimas y revocables.
3. Las acciones sensibles requieren aprobación antes del efecto.
4. Los secretos nunca llegan a la interfaz ni a la memoria textual.
5. Los webhooks verifican firma y repetición.
6. Los trabajos validan esquema, alcance y política.
7. Los nodos sólo actúan en repositorios, rutas y comandos permitidos.
8. Cada cambio global conserva actor, motivo, correlación y evidencia.
9. La comunicación usa cifrado en tránsito y rotación de credenciales.
10. Las bases departamentales no confían automáticamente en el plano central.
11. No se ejecuta código almacenado en base como función dinámica.
12. Las restauraciones y revocaciones se prueban, no sólo se documentan.

## 18. Observabilidad y métricas

### Globales

- departamentos saludables, degradados o desconectados;
- trabajos pendientes, activos, bloqueados y fallidos;
- tiempo desde objetivo hasta entrega;
- costo por departamento, proveedor, modelo y trabajo;
- tasa de reintento y duplicación evitada;
- eventos atrasados o fallidos;
- aprobaciones pendientes;
- dependencias bloqueadas;
- estado de nodos, repositorios y despliegues.

### Departamentales

- sesiones activas;
- ramas y trabajos en curso;
- frecuencia de integración;
- pruebas y verificaciones;
- bloqueos internos;
- capacidad y carga de agentes;
- memoria pendiente de consolidación.

Las métricas no reemplazan la evidencia. Cada indicador debe permitir navegar hasta trabajos, eventos, commits o entregas que lo explican.

## 19. Fallos y recuperación

El sistema debe definir y probar:

- caída de QuantumCore durante un trabajo;
- caída de Supabase;
- desconexión de un `NodoQuantum`;
- agente que abandona una reserva;
- evento recibido dos veces;
- evento fuera de orden;
- proveedor de IA degradado;
- webhook repetido o inválido;
- rama con conflicto;
- departamento que publica un contrato incompatible;
- resumen de memoria incorrecto;
- despliegue fallido después de un commit válido.

La recuperación se basa en estado durable, idempotencia, reservas vencibles, reproducción de eventos, versiones de contratos y acciones compensatorias. Ningún proceso esencial puede depender solamente de memoria RAM.

## 20. Rescate de la aplicación anterior

La aplicación anterior se conserva intacta como fuente histórica. No se copia ni se fusiona completa con la rama limpia.

### Conservar como referencia o migrar selectivamente

- concepto y configuración de Cloud Run;
- clientes y pruebas útiles de proveedores;
- ideas del registro de conexiones;
- construcción de contexto de Dominus;
- interfaz para asociar repositorios;
- conceptos MCP y habilidades;
- pruebas del circuito que sigan siendo válidas;
- migraciones de Supabase después de una auditoría tabla por tabla.

### Reescribir

- conexión GitHub por token personal -> GitHub App;
- trabajos en memoria -> trabajos durables;
- ejecutor abierto -> `NodoQuantum` autenticado y limitado;
- procesadores en memoria -> sesiones, trabajos y eventos persistentes;
- estado gigante de interfaz -> consultas pequeñas del servidor;
- rutas cargadas de golpe -> carga bajo demanda;
- memoria dual obligatoria -> Postgres/pgvector inicial;
- ejecución dinámica -> adaptadores tipados.

### Mantener fuera de QuantumCore

- catálogo e ingesta de videos;
- Fábrica Web;
- Motor de Voz;
- multimedia, avatares y ComfyUI;
- canales, correo y calendario;
- herramientas comerciales, inversores y presentación;
- IDE o terminal web;
- constructor visual de flujos;
- datos y activos particulares de cada producto.

Nada se elimina durante el rescate sin una orden explícita de Sergio.

## 21. Fases de implementación y puertas de avance

No se inicia una fase si la anterior no cumple su puerta de aceptación.

### Fase 0 - Auditoría y contrato rector

Trabajo:

- auditoría de Opus sobre este plan;
- resolución de hallazgos críticos y altos;
- aprobación final de Sergio;
- inventario exacto de piezas rescatables de la aplicación anterior;
- decisiones registradas y glosario estabilizado.

Puerta:

- plan sin contradicciones críticas;
- alcance, autoridad, seguridad y costos aceptados;
- ninguna implementación presentada como operativa sin evidencia.

### Fase 1 - Cimiento del plano de control

Trabajo:

- estructura modular en español;
- configuración reproducible;
- identidad, permisos y RLS;
- esquema central mínimo;
- migraciones y pruebas de aislamiento;
- auditoría y referencias de secretos.

Puerta:

- clon limpio compila y prueba;
- migraciones suben y bajan en entorno de prueba;
- una identidad no puede leer otro ámbito sin permiso;
- no hay secretos en cliente, repositorio o registros.

### Fase 2 - Memoria y contexto

Trabajo:

- diario de sesión;
- memoria global y departamental de referencia;
- promoción versionada de resúmenes;
- búsqueda textual y semántica aislada;
- `ConstructorDeContexto` con fuentes y presupuesto.

Puerta:

- una sesión nueva recupera estado, decisiones y pendientes correctos;
- la procedencia es navegable;
- no filtra memoria de otro departamento;
- una corrección no borra el historial.

### Fase 3 - Trabajos, eventos y NodoQuantum

Trabajo:

- estados y reclamo atómico;
- reservas, señales de actividad, reintentos e idempotencia;
- bandejas de salida y entrada;
- eventos fallidos y reproducción;
- primer `NodoQuantum` limitado.

Puerta:

- un trabajo sobrevive reinicios;
- un evento duplicado no duplica efectos;
- una reserva abandonada se recupera;
- una acción fuera del alcance es rechazada y auditada.

### Fase 4 - GitHub App y coordinación Git

Trabajo:

- App privada con permisos mínimos;
- asociación departamento-repositorio;
- recepción segura de eventos GitHub;
- relación entre trabajo, sesión, rama, commit y verificación;
- estado de ramas visible para el CEO.

Puerta:

- no se usan tokens personales en el navegador;
- un webhook inválido o repetido no altera el estado;
- cada entrega muestra su evidencia Git;
- QuantumCore no escribe en repositorios no autorizados.

### Fase 5 - Piloto Fábrica Web

Trabajo:

- CEO de Fábrica Web;
- memoria y grafo aislados del módulo;
- adaptador OpenCode;
- dos subtrabajos paralelos en ramas separadas;
- publicación de avances, decisión, integración y resumen global.

Puerta:

- Sergio inicia el objetivo con Dominus;
- Dominus delega sin copiar y pegar contexto manual;
- los agentes no pisan ramas ni archivos;
- el CEO integra y publica evidencia;
- QuantumCore refleja el progreso y el resultado después de reiniciarse.

### Fase 6 - Panel interno y despliegue Cloud Run

Trabajo:

- conectar la interfaz nueva a datos reales;
- autenticación y panel privado;
- métricas, costos, aprobaciones y auditoría;
- imagen de contenedor liviana;
- despliegue en Cloud Run;
- respaldo, restauración y guía operativa.

Puerta:

- el flujo piloto funciona desde la web;
- la interfaz no se bloquea con datos paginados;
- salud y estados no se simulan;
- despliegue y restauración se verifican desde cero.

### Fase 7 - Segundo departamento

Motor de Voz será el segundo módulo para validar que el diseño es realmente federado y no una solución específica de Fábrica Web.

Trabajo:

- CEO, memoria, base y grafo propios;
- adaptador Claude Code;
- dependencia controlada con otro módulo;
- permisos y despliegue independientes.

Puerta:

- ambos departamentos operan sin compartir datos internos;
- Dominus coordina una dependencia cruzada;
- la caída de un módulo no detiene al otro;
- las métricas globales siguen siendo coherentes.

### Fase 8 - Enrutamiento ampliado

Trabajo:

- proveedores y modelos adicionales;
- nubes y plataformas adicionales;
- políticas por costo, capacidad, residencia y salud;
- alternativas controladas;
- presupuestos y alertas.

Puerta:

- cambiar un adaptador no modifica `ServicioOrquestador`;
- cada selección explica política, costo y alternativa;
- una degradación cambia de recurso sin violar permisos;
- no hay credenciales globales expuestas a departamentos.

## 22. Prueba integral obligatoria

La primera versión se considera operativa sólo cuando se demuestra este recorrido:

```text
Sergio crea un objetivo global en la web
  -> Dominus identifica Fábrica Web
  -> recupera memoria global y resumen departamental
  -> delega al CEO de Fábrica Web
  -> el CEO crea dos trabajos no solapados
  -> OpenCode/Codex reclaman cada trabajo
  -> se crean ramas aisladas
  -> ambos agentes publican avances y evidencia
  -> uno se desconecta y su reserva se recupera
  -> el CEO revisa, integra y completa el hito
  -> el módulo publica evento y memoria promovida
  -> QuantumCore actualiza objetivo, costos, métricas y dependencias
  -> Dominus informa a Sergio
  -> un reinicio no pierde ni duplica el estado
```

La demostración debe usar datos reales de un entorno de prueba, no arreglos simulados en el navegador.

## 23. Riesgos principales y mitigación

| Riesgo | Mitigación |
|---|---|
| Convertir QuantumCore en un basurero central | fronteras de propiedad, adaptadores y promoción selectiva |
| Sobrediseñar antes de tener un circuito real | monolito modular, un piloto, puertas de fase |
| Agentes que se pisan | trabajos acotados, ramas aisladas, CEO integrador |
| Estado perdido por procesos en memoria | Postgres durable, reservas e idempotencia |
| Memoria contaminada o contradictoria | procedencia, vigencia, versiones y promoción controlada |
| Filtración entre departamentos | identidad, RLS, contratos y pruebas de aislamiento |
| Ejecución remota peligrosa | `NodoQuantum`, capacidades permitidas y aprobación |
| Dependencia de una marca | adaptadores y contratos comunes |
| App pesada y lenta | consultas paginadas, carga bajo demanda y presupuestos |
| Migrar errores de la app anterior | rescate selectivo con pruebas y revisión |
| Prometer sincronización perfecta | garantías explícitas, reintentos y reconciliación |
| Costos invisibles de agentes y nubes | registro por trabajo, límites y alertas |

## 24. Decisiones que no deben reabrirse sin evidencia

- cada departamento conserva repositorio, base, memoria y grafo propios;
- Dominus coordina a los CEO, no a todos los subagentes directamente;
- QuantumCore guarda el plano de control y la memoria global, no todos los datos;
- Postgres/Supabase implementa el bus inicial;
- Graphify es consultable y reconstruible, no la base operativa;
- GitHub App reemplaza tokens personales para integración central;
- no se fusiona la aplicación anterior completa;
- no se agregan infraestructuras pesadas sin métricas que las justifiquen;
- nombres, documentos, trabajos y estados propios del sistema se expresan en español.

## 25. Preguntas obligatorias para la auditoría de Opus

1. ¿Hay alguna contradicción entre autonomía departamental y control central?
2. ¿El modelo de memoria evita duplicación, contaminación y filtración?
3. ¿Las garantías de eventos, trabajos y recuperación son implementables?
4. ¿La autoridad de Sergio, Dominus, los CEO, agentes y nodos está bien delimitada?
5. ¿La GitHub App y `NodoQuantum` respetan privilegio mínimo?
6. ¿El esquema inicial es suficiente sin convertirse en un modelo excesivo?
7. ¿El plan rescata valor de la aplicación anterior sin heredar su peso y riesgos?
8. ¿Las puertas de fase permiten detectar fallos antes de ampliar?
9. ¿El piloto prueba realmente coordinación multiagente y federación?
10. ¿Existe un camino razonable de escalado sin Kafka, Kubernetes o microservicios iniciales?
11. ¿Qué hallazgo impediría comenzar la Fase 1?
12. ¿Qué elementos deben simplificarse antes de implementar?

## 26. Condición de aprobación

El plan queda aprobado para implementación cuando:

- Opus emite `APROBADO` o `APROBADO CON CAMBIOS`;
- todos los hallazgos críticos y altos tienen una corrección incorporada;
- Sergio acepta la versión corregida;
- el repositorio conserva una versión marcada del plan aprobado;
- la Fase 1 se abre con criterios de aceptación y sin copiar la aplicación anterior completa.

Hasta entonces, la interfaz existente es una demostración visual y la arquitectura es una propuesta auditada, no un sistema operativo real.
