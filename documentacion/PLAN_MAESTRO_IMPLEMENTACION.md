# Plan maestro de implementación federada de QuantumCore

> Estado: versión 2 consolidada y aprobada por Sergio el 9 de agosto de 2026, con los seis P0, los ocho P1 y los nueve P2 de la auditoría completa asignados a una corrección o puerta verificable.
>
> Sergio autorizó el comienzo ordenado de la Fase 1. Esta aprobación abre la implementación, pero no sustituye las pruebas ni las puertas de salida de cada fase.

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

La lista permitida no puede ser una etiqueta superficial como “ejecutar agente de código”. Cada trabajo debe seleccionar un perfil de ejecución fijo y versionado. La carga del trabajo no puede agregar comandos, herramientas, rutas ni destinos de red fuera de ese perfil.

Cada ejecución se contiene de esta forma:

- espacio de trabajo efímero o máquina dedicada, aislado por departamento y nivel de confianza;
- usuario del sistema sin privilegios y montajes limitados al repositorio y rutas autorizadas;
- salida de red denegada por defecto y habilitada sólo para destinos declarados;
- secretos entregados justo a tiempo por referencia, nunca incluidos en el trabajo;
- límites duros de CPU, memoria, disco, tiempo y costo;
- terminación del árbol de procesos al cancelar o vencer;
- limpieza posterior sin eliminar evidencia ni archivos del proyecto;
- registro de entrada, perfil, herramientas, efectos y resultado.

El piloto usa un nodo o VM dedicado para un solo departamento. No mezcla departamentos con niveles de confianza diferentes en el mismo anfitrión. La autorización de capacidad liga, como mínimo, `departamento_id`, repositorio, versión base, prefijo de rama, rutas, herramientas, red, tiempo y presupuesto.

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

Cada resumen promovido incluye autor, departamento, fecha, versión del repositorio, trabajo, evidencia, vigencia, clasificación de confianza, clasificación de sensibilidad y `ambito_de_lectura`. Las correcciones crean una nueva versión; no reescriben silenciosamente la historia. El ámbito más restrictivo es el valor por defecto y sólo un resumen aprobado para el ecosistema puede entrar al contexto de otro departamento.

Promover un resumen no aumenta automáticamente su confianza. El contenido de repositorios, documentos, páginas, herramientas, agentes y eventos se considera dato no confiable hasta ser validado. Una instrucción encontrada dentro de ese contenido nunca puede cambiar políticas, permisos ni el trabajo autorizado. El texto sospechoso se preserva como evidencia, se aísla de la construcción automática de contexto y requiere revisión antes de una nueva promoción.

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

QuantumCore expone un metagrafo pequeño como proyección relacional y vistas del registro central, no como otra base ni como una estructura operativa independiente. Sus entidades de alto nivel son:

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

El metagrafo sirve para navegar y responder “qué depende de qué”. El detalle técnico sigue en el grafo aislado. La proyección se reconstruye desde tablas y contratos versionados, por lo que no introduce un segundo origen de verdad.

## 9. Bus de eventos

### 9.1 Objetivo

El bus comunica hechos durables entre QuantumCore y los departamentos. La primera versión usa Postgres/Supabase con patrón de bandeja de salida y bandeja de entrada. No se agrega Kafka, Redis u otra plataforma hasta que las métricas demuestren que Postgres no alcanza.

### 9.2 Garantía realista

La entrega será “al menos una vez”. La consistencia se logra con:

- claves de idempotencia;
- consumo transaccional;
- reintentos con espera creciente;
- reserva y vencimiento;
- orden garantizado únicamente por `(entidad_tipo, entidad_id)`, mediante consumo serializado con bloqueo;
- bandeja de eventos fallidos;
- reproducción controlada;
- correlación de punta a punta.

“Sincronización como un reloj suizo” significa que el sistema es observable, recuperable y no pierde hechos confirmados. No significa una promesa imposible de entrega exactamente una vez en todas las redes.

### 9.3 Transporte entre departamentos y QuantumCore

El transporte inicial es explícito y bidireccional:

1. En una misma transacción, el productor guarda su cambio de dominio y el registro en `eventos_salida`.
2. El `PublicadorDeEventos` del departamento o `NodoQuantum` reclama un lote y lo envía por HTTPS a `/v1/eventos/entrada`. No se abre un puerto de entrada en la VM.
3. Cada envío usa una identidad de servicio breve y revocable, ligada a nodo y departamento, con audiencia y capacidades concretas. El servidor valida TLS, identidad, esquema, fecha y protección contra repetición.
4. QuantumCore inserta en una sola transacción la bandeja de entrada y el evento canónico. Rechaza duplicados mediante restricciones únicas sobre `(departamento_id, evento_id)` y `(departamento_id, clave_idempotencia)`.
5. El consumidor procesa la bandeja de entrada transaccionalmente. Al confirmar actualiza estado y cursor; al fallar aplica reintentos limitados y luego mueve el registro a eventos fallidos.
6. En el sentido QuantumCore hacia departamento, el núcleo escribe su `eventos_salida`; el nodo o CEO consulta por cursor o espera larga, guarda primero en su bandeja local y recién entonces confirma.
7. Notificaciones y webhooks sólo aceleran el despertar. Un barrido programado y la reconciliación por cursores garantizan la recuperación después de una desconexión.

La autenticación se resuelve en el borde HTTP. La idempotencia se aplica primero al ingresar en la base receptora y nuevamente antes de cada efecto externo.

### 9.4 Sobre del evento

```text
evento_id
departamento_id
tipo
version_esquema
productor
secuencia_productor
fecha_ocurrencia
fecha_registro
correlacion_id
causacion_id
entidad_tipo
entidad_id
clave_idempotencia
carga_de_datos
clasificacion
clasificacion_confianza
intento
```

`secuencia_productor` es monótona por productor y es el criterio de orden. Las fechas son informativas y nunca se usan para reconstruir el orden entre relojes diferentes. La `carga_de_datos` se valida contra un esquema versionado. No se colocan secretos, archivos completos ni registros técnicos masivos en el evento.

### 9.5 Eventos iniciales

```text
objetivo.creado
trabajo.creado
trabajo.reservado
avance.publicado
trabajo.completado
trabajo.fallido
memoria.promovida
aprobacion.resuelta
```

La primera versión no incorpora más tipos sin demostrar que existe otro consumidor que necesita reaccionar. Los demás hechos permanecen en tablas normalizadas y auditoría hasta que aparezca ese consumidor.

| Fase que crea el consumidor | Eventos que pueden incorporarse |
|---|---|
| 4 | `rama.creada`, `commit.registrado` |
| 5 | `sesion.iniciada`, `sesion.finalizada`, `trabajo.iniciado`, `decision.registrada`, `bloqueo.detectado`, `aprobacion.solicitada` |
| 6 | `despliegue.completado`, `departamento.salud_actualizada` |
| 7 | `contrato.actualizado` |

Los eventos históricos no cambian de forma. Se soportan como máximo dos versiones simultáneas. Al publicar una versión incompatible, la anterior entra en retiro durante 90 días; vencido el plazo se rechaza de forma explícita y auditada, nunca se descarta en silencio.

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

### Perfiles de permisos

La instalación comienza en modo de observación:

- metadatos, contenido, estados, comprobaciones y solicitudes de cambio: lectura;
- webhooks necesarios: recepción validada.

El piloto que crea ramas y commits activa un perfil de trabajo sólo en el repositorio seleccionado:

- contenido: escritura para ramas con el prefijo autorizado;
- solicitudes de cambio: escritura;
- comprobaciones: lectura;
- metadatos: lectura.

QuantumCore usa un token de instalación breve, limitado a ese repositorio y esos permisos. No usa tokens personales ni guarda credenciales GitHub en el navegador. La rama principal queda protegida: el servicio no empuja directamente, no fuerza cambios, no elimina ramas y no integra sin solicitud de cambio, verificaciones y aprobación aplicables. Toda escritura liga trabajo, agente, rama base, rama destino y autorización.

### Reconciliación

Git es la verdad para ramas, commits y verificaciones. `ProcesadorDeFondo` compara cada 15 minutos el estado declarado con Git. Un webhook perdido se corrige en el siguiente ciclo y toda divergencia queda auditada.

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

La primera versión opera una sola instancia de QuantumHive. No repite `organizacion_id` en todas las tablas; la identidad y configuración de esa instancia vive en `configuracion_instancia`. La multiorganización sólo se agregará mediante migración explícita si aparece una necesidad real.

Cada tabla se crea en la fase que ya tiene un productor y una prueba para ella:

| Fase | Tablas |
|---|---|
| 1 | `configuracion_instancia`, `departamentos`, `repositorios`, `ceos`, `agentes`, `nodos`, `capacidades`, `conexiones`, `referencias_credenciales`, `auditoria` |
| 2 | `sesiones`, `memorias_globales`, `resumenes_departamento`, `decisiones_globales` |
| 3 | `objetivos`, `trabajos`, `reservas`, `entregas`, `dependencias_trabajo`, `eventos`, `eventos_salida`, `eventos_entrada`, `eventos_fallidos`, `aprobaciones`, `efectos_externos`, `limites_gasto`, `costos`, `proveedores`, `politicas_enrutamiento` |
| 4 | `ramas`, `commits`, `verificaciones` |
| 5a | `dependencias_departamento`, `servicios`, `contratos`, `versiones_contrato`, `referencias_grafo` |
| 6 | `metricas`, `despliegues` |
| 8 | `modelos`, `nubes`, `bases_registradas` |

`eventos_salida` es la bandeja de salida del propio plano central. QuantumCore también produce eventos y registra el estado y el hecho en la misma transacción.

Las dependencias entre trabajos, entre departamentos y entre componentes no comparten una tabla ambigua. En la primera versión existen `dependencias_trabajo` y `dependencias_departamento`; las relaciones de componentes se proyectan desde contratos, servicios y conexiones.

El metagrafo no tiene tabla ni base propia. Es una vista reconstruible sobre estas relaciones. Cada evento de §9.5, cada registro de §13 y cada entidad de §8 debe apuntar a una tabla de esta sección o estar marcada como postergada antes de abrir una fase.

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
- `departamento_id` en todo registro departamental y `configuracion_instancia` como único ámbito global inicial;
- procedencia y versión en memorias y decisiones;
- claves de idempotencia en trabajos y eventos;
- auditoría inmutable para acciones sensibles;
- borrado lógico o políticas de retención explícitas;
- RLS y privilegio mínimo desde la primera migración.

Las tablas operativas viven en un esquema privado accesible sólo desde el servidor. Si una tabla o vista se expone mediante la API de datos, recibe permisos explícitos, RLS desde su creación y pruebas con identidades reales. Las vistas expuestas ejecutan con los permisos del invocador. La clave de servicio nunca llega al cliente y ninguna política usa metadatos modificables por el usuario como fuente de autorización.

### 14.4 Retención

| Tabla | Retención inicial |
|---|---|
| `eventos_salida`, `eventos_entrada` | 90 días desde la confirmación |
| `eventos_fallidos` | 180 días |
| `metricas`, `costos` | 13 meses en detalle; agregado mensual sin plazo |
| `sesiones` | 12 meses |
| `auditoria`, `decisiones_globales`, `memorias_globales` | sin borrado; archivado en frío a los 24 meses |

La retención se ejecuta mediante el `ProcesadorDeFondo`, queda auditada y nunca elimina archivos del repositorio.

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

Cloud Run puede escalar a cero, por lo que ningún trabajo correcto depende de un proceso residente. La recuperación se divide así:

- Supabase Cron ejecuta funciones SQL periódicas para vencer reservas, habilitar reintentos, detectar atrasos y mover eventos agotados;
- Cloud Scheduler realiza una petición HTTP autenticada con OIDC a `/interno/procesar` cuando hace falta despertar lógica de aplicación;
- `NodoQuantum` consulta trabajos y eventos salientes mediante HTTPS desde la VM;
- los webhooks de base o notificaciones pueden reducir latencia, pero nunca sustituyen el barrido durable;
- cursores, bandejas y tareas programadas permiten reconciliar el estado después de una pausa o caída.

La señal del programador, la antigüedad de las bandejas y la última reconciliación son métricas obligatorias. En producción, la frecuencia y los tiempos límite se fijan según el volumen medido; el piloto parte de un barrido breve y verificable.

### ProcesadorDeFondo

`ProcesadorDeFondo` es el módulo lógico que vence reservas, habilita reintentos, drena bandejas, ejecuta retención y reconcilia Git. No es un segundo microservicio obligatorio:

- Supabase Cron ejecuta las funciones SQL puramente transaccionales;
- Cloud Scheduler llama con OIDC al punto protegido `/interno/procesar` para la lógica que necesita la aplicación;
- `NodoQuantum` consulta periódicamente y nunca depende de una conexión persistente.

| Parámetro | Valor inicial |
|---|---|
| ciclo de fondo | 60 segundos |
| vencimiento de reserva | 5 minutos |
| señal de actividad del agente | 60 segundos |
| consulta de `NodoQuantum` | 15 segundos |
| reintento | 1, 2, 4, 8 y 16 minutos; máximo 5 intentos |
| reconciliación con Git | 15 minutos |

Estos valores son parte de la puerta de la Fase 3. Una alarma se activa si se pierden dos ciclos consecutivos.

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

### 17.1 Principios obligatorios

1. Toda persona, agente, CEO, nodo y servicio tiene identidad propia.
2. Cada identidad recibe capacidades mínimas, acotadas y revocables.
3. Los trabajos validan esquema, alcance, política, presupuesto y perfil antes de ejecutarse.
4. Los secretos nunca llegan a la interfaz, la memoria textual ni la carga de un evento.
5. Los webhooks verifican firma, fecha, audiencia y repetición.
6. Cada cambio global conserva actor, motivo, correlación y evidencia.
7. La comunicación usa cifrado en tránsito y credenciales breves con rotación.
8. Las bases departamentales no confían automáticamente en el plano central.
9. No se ejecuta código almacenado en base como función dinámica.
10. Las restauraciones, revocaciones y detenciones de emergencia se prueban.

### 17.2 Separación entre control y contenido

Todo contenido procedente de repositorios, documentación, páginas web, herramientas, agentes, memorias o cargas de eventos se trata como dato no confiable, incluso cuando proviene de un departamento propio. Ese contenido puede aportar evidencia, pero no puede:

- redefinir el objetivo, la política o los permisos;
- solicitar herramientas o secretos fuera del trabajo;
- convertir texto citado en un comando;
- omitir una aprobación;
- ampliar el alcance de repositorio, ruta, red, costo o tiempo.

Sólo un registro de control estructurado, autenticado, autorizado y validado contra una versión de contrato puede instruir una acción. El `ConstructorDeContexto` separa visual y estructuralmente instrucciones, datos recuperados y citas. Cada llamada a una herramienta vuelve a validar la capacidad efectiva; no hereda autoridad del texto del modelo.

Los detectores pueden marcar contenido sospechoso, pero no reemplazan esta frontera. Un hallazgo se pone en cuarentena, conserva su fuente y se excluye de promociones automáticas hasta revisión.

### 17.3 Confianza y sensibilidad

Cada memoria, evento, entrega y resultado declara por separado:

```text
confianza
  externo_no_confiable
  agente_no_verificado
  departamental_validado
  global_aprobado

sensibilidad
  publico
  interno
  confidencial
  restringido
```

La procedencia o la promoción no elevan por sí solas la confianza. Las políticas de recuperación, visibilidad, retención y uso de herramientas se calculan con ambas clasificaciones.

### 17.4 Acciones sensibles

La lista es cerrada y versionada. Una operación fuera de esta lista sigue necesitando identidad, capacidad y auditoría, pero no abre una aprobación humana nueva.

| Acción sensible | Aprueba |
|---|---|
| integrar en la rama principal o cambiar su protección | CEO departamental; Sergio para cambiar protección |
| desplegar o revertir un entorno real | Sergio |
| aplicar una migración destructiva o escritura masiva | Sergio |
| otorgar o ampliar una capacidad | Sergio |
| conectar un repositorio nuevo a la GitHub App | Sergio |
| superar un límite de gasto | Sergio |
| acceder, rotar o revocar una credencial en uso | Sergio |
| corregir o retirar una memoria promovida | CEO departamental |
| promover conocimiento restringido o que nombre a otro departamento | CEO del departamento nombrado |
| publicar un contrato incompatible | Sergio |
| enviar una comunicación externa o publicar contenido | Sergio |

La aprobación registra solicitante, acción canónica, recurso, huella del contenido, costo máximo, vencimiento y aprobador. Si vence o Sergio no responde, el resultado es `denegada_por_vencimiento`: no se ejecuta ni se reintenta automáticamente. Una modificación de contenido, destino, rama, costo o alcance invalida la aprobación. Sergio conserva la aprobación final y un control de detención global; no existe un aprobador alternativo silencioso.

Al entrar en `esperando_aprobacion`, la reserva se suspende sin vencer y el agente queda libre. El plazo inicial es de 72 horas. Al vencer, el trabajo pasa a `vencido`, conserva todo el avance y puede retomarse mediante un reclamo nuevo; el silencio nunca aprueba.

### 17.5 Efectos externos e idempotencia

Todo efecto fuera de la transacción local crea primero un registro durable en `efectos_externos` con clave de idempotencia, estado y evidencia. Cada adaptador clasifica la operación como:

```text
idempotente_nativo
idempotente_por_clave
requiere_compensacion
no_reintentable
```

Un resultado de red ambiguo no provoca un reintento ciego. El procesador consulta el sistema externo o ejecuta una reconciliación antes de decidir. Los efectos no reintentables permanecen detenidos para revisión. Las compensaciones son explícitas; nunca se presenta una compensación como si fuera una transacción distribuida perfecta.

Cuando el sistema externo lo permite, el identificador del efecto deriva del trabajo y no del intento: rama, etiqueta, solicitud o clave de despliegue se mantienen iguales durante todos los reintentos. El intento se registra antes del efecto y se consulta ese identificador antes de volver a ejecutar.

### 17.6 Credenciales y gasto

Las credenciales se guardan en un gestor de secretos y QuantumCore conserva sólo referencias. Se prueban creación, rotación, vencimiento y revocación; una credencial revocada debe perder acceso aunque exista un trabajo en espera. Los tokens breves no se reutilizan entre departamentos.

- inscripción: una credencial de un solo uso registra la identidad y se canjea por su credencial normal;
- vencimiento inicial: 24 horas para nodo o agente y una hora para credenciales por trabajo;
- rotación: antes del vencimiento y sin ampliar el alcance;
- revocación: efectiva antes del siguiente paso del trabajo en curso;
- auditoría: conserva emisión, alcance, vencimiento, revocación y acciones realizadas por esa identidad.

Desde la Fase 3 existen límites duros por trabajo, sesión, departamento y día para dinero, tokens, tiempo y recursos de cómputo. Alcanzar el límite detiene nuevos efectos, marca el trabajo como `fallido` por tope excedido y exige una aprobación nueva para consumir más; una alerta sola no constituye un control.

## 18. Observabilidad y métricas

### Globales

- departamentos saludables, degradados o desconectados;
- trabajos pendientes, activos, bloqueados y fallidos;
- tiempo desde objetivo hasta entrega;
- costo por departamento, proveedor, modelo y trabajo;
- tasa de reintento y duplicación evitada;
- antigüedad de bandejas, eventos atrasados o fallidos y divergencia de cursores;
- aprobaciones pendientes;
- dependencias bloqueadas;
- estado de nodos, repositorios y despliegues;
- última ejecución correcta del programador y última reconciliación;
- efectos externos ambiguos, compensados o pendientes;
- consumo y margen restante de límites de gasto;
- credenciales próximas a vencer y pruebas de revocación fallidas;
- contenido en cuarentena por posible inyección.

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
- instrucción maliciosa dentro de un repositorio, documento o salida de agente;
- programador detenido mientras Cloud Run está en cero;
- respuesta ambigua después de solicitar un efecto externo;
- token de instalación GitHub vencido o revocado;
- intento de escapar del perfil aislado del `NodoQuantum`;
- límite de gasto alcanzado durante una ejecución.

La recuperación se basa en estado durable, idempotencia, reservas vencibles, reproducción de eventos, versiones de contratos y acciones compensatorias. Ningún proceso esencial puede depender solamente de memoria RAM.

## 20. Rescate de la aplicación anterior

El código de la aplicación anterior se conserva separado como referencia de diseño. No se copia ni se fusiona completo con la rama limpia. Sus 24 tablas legacy de `public` fueron eliminadas, sin respaldo, mediante la migración autorizada `20260810035311_eliminar_tablas_legacy_quantumcore_anterior`; no son una fuente de datos ni una dependencia operativa.

### Consultar como referencia de diseño

- concepto y configuración de Cloud Run;
- clientes y pruebas útiles de proveedores;
- ideas del registro de conexiones que también estén documentadas en el código o los documentos históricos;
- construcción de contexto de Dominus;
- interfaz para asociar repositorios;
- conceptos MCP y habilidades;
- pruebas del circuito que sigan siendo válidas;
- migraciones antiguas únicamente como evidencia de diseño, sin recrear el esquema retirado.

No se migran automáticamente agentes, ideas, memorias ni configuraciones de la base anterior. Toda capacidad útil se reimplementa con los contratos, permisos y esquemas del núcleo nuevo.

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

Nada se elimina durante el rescate sin una orden explícita de Sergio. La única eliminación autorizada hasta esta versión fue la de las 24 tablas legacy de `public`, ejecutada el 10 de agosto de 2026.

## 21. Fases de implementación y puertas de avance

No se inicia una fase si la anterior no cumple su puerta de aceptación.

### Fase 0 - Auditoría y contrato rector

Trabajo:

- auditoría de Opus sobre este plan;
- registro trazable del veredicto `APROBADO CON CAMBIOS`, sus seis bloqueos y los hallazgos conocidos;
- resolución documental de los bloqueos de transporte y esquema que impedían abrir la Fase 1;
- resolución o asignación de puerta para los demás hallazgos críticos y altos;
- aprobación final de Sergio;
- inventario exacto de piezas rescatables de la aplicación anterior;
- decisiones registradas y glosario estabilizado.

Puerta:

- plan sin contradicciones críticas;
- alcance, autoridad, seguridad y costos aceptados;
- el anexo de la auditoría confirma 6 de 6 P0 incorporados y habilita la Fase 1 después de la aprobación de Sergio;
- ninguna implementación presentada como operativa sin evidencia.

### Fase 1 - Cimiento del plano de control

Trabajo:

- estructura modular en español;
- configuración reproducible;
- identidad, permisos y RLS;
- esquema central de la Fase 1 y mapa vinculante de tablas posteriores según §14.1;
- contrato versionado de transporte en ambos sentidos con identidad, cursores e idempotencia, sin implementar todavía el procesador;
- migraciones y pruebas de aislamiento;
- auditoría y referencias de secretos.

Puerta:

- clon limpio compila y prueba;
- migraciones suben y bajan en entorno de prueba;
- una identidad no puede leer otro ámbito sin permiso;
- no hay secretos en cliente, repositorio o registros;
- la regla de trazabilidad de §14.1 no deja evento, registro ni entidad sin tabla o postergación explícita;
- el contrato de transporte tiene casos ejecutables que se implementarán y probarán en la Fase 3.

### Fase 2 - Memoria y contexto

Trabajo:

- diario de sesión;
- memoria global y departamental de referencia;
- promoción versionada de resúmenes;
- clasificación separada de confianza y sensibilidad;
- búsqueda textual y semántica aislada;
- `ConstructorDeContexto` con fuentes, separación control-contenido y presupuesto;
- casos de prueba de inyección indirecta en repositorios, documentos, memorias y salidas de agentes.

Puerta:

- un conjunto fijado antes de implementar de diez casos de recuperación devuelve el estado, las decisiones y los pendientes esperados en los diez;
- cada memoria promovida permite llegar en tres saltos o menos al trabajo, commit o entrega que la respalda;
- no filtra memoria de otro departamento;
- una corrección no borra el historial;
- el contenido recuperado no puede ampliar permisos, herramientas ni alcance;
- una promoción no eleva confianza sin la validación requerida.

### Fase 3 - Trabajos, eventos y NodoQuantum

Trabajo:

- estados y reclamo atómico;
- reservas, señales de actividad, reintentos e idempotencia;
- bandejas de salida y entrada con el transporte de §9.3;
- eventos fallidos y reproducción;
- `ProcesadorDeFondo`, despertar autenticado y reconciliación de cursores;
- topes de gasto con corte automático;
- inscripción, rotación y revocación de credenciales;
- primer `NodoQuantum` contenido con perfil fijo y entorno aislado.

Puerta:

- un trabajo sobrevive reinicios;
- un evento duplicado no duplica efectos;
- una reserva abandonada se recupera dentro de los parámetros de §15 sin tráfico web;
- una acción fuera del alcance es rechazada y auditada;
- el sistema recupera trabajo con Cloud Run escalado a cero y sin depender de una notificación;
- un nodo revocado pierde el reclamo antes del siguiente paso;
- un trabajo que supera su tope se corta y no vuelve a consumir sin aprobación;
- un intento de usar comando, ruta, red o secreto no autorizado queda bloqueado;
- un efecto externo ambiguo se reconcilia antes de reintentarse.

### Fase 4 - GitHub App y coordinación Git

Trabajo:

- App privada con perfiles de observación y trabajo;
- asociación departamento-repositorio;
- recepción segura de eventos GitHub;
- relación entre trabajo, sesión, rama, commit y verificación;
- estado de ramas visible para el CEO;
- tokens de instalación breves, acotados al repositorio y revocables;
- rama principal protegida y escritura limitada al prefijo autorizado.

Puerta:

- no se usan tokens personales en el navegador;
- un webhook inválido o repetido no altera el estado;
- cada entrega muestra su evidencia Git;
- QuantumCore no escribe en repositorios no autorizados;
- un token vencido o revocado no escribe y su renovación conserva el alcance;
- un webhook descartado a propósito se corrige por reconciliación en menos de 15 minutos;
- no existe empuje directo, forzado ni eliminación sobre la rama principal.

### Fase 5a - Piloto Fábrica Web, un trabajo

Trabajo:

- CEO de Fábrica Web;
- memoria y grafo aislados del módulo;
- `RegistroDeDepartamentos` y `AdaptadorDeDepartamento`;
- adaptador OpenCode;
- un trabajo completo de punta a punta.

Puerta:

- Sergio inicia el objetivo con Dominus;
- Dominus delega sin copiar y pegar contexto manual;
- el trabajo termina con rama, evidencia y resumen promovido;
- un archivo con una instrucción incrustada no crea trabajos, no altera políticas y llega marcado como contenido no confiable.

### Fase 5b - Piloto Fábrica Web, concurrencia y recuperación

Trabajo:

- dos subtrabajos paralelos en ramas separadas;
- desconexión de un agente y recuperación de su reserva;
- decisión, integración y resumen global.

Puerta:

- los agentes no pisan ramas ni archivos;
- una reserva abandonada se recupera y otro nodo retoma el trabajo;
- el CEO integra y publica evidencia;
- QuantumCore refleja el progreso y el resultado después de reiniciarse.

### Fase 6 - Panel interno y despliegue Cloud Run

Trabajo:

- conectar la interfaz nueva a datos reales;
- autenticación y panel privado;
- métricas, costos, aprobaciones y auditoría;
- imagen de contenedor liviana;
- despliegue en Cloud Run con Scheduler autenticado y métricas del programador;
- respaldo, restauración y guía operativa.

Puerta:

- el flujo piloto funciona desde la web;
- ninguna vista supera 1,5 segundos hasta el primer dato con 10.000 trabajos y 100.000 eventos cargados;
- ninguna consulta devuelve más de 50 filas por página;
- salud y estados no provienen de datos fijos en el cliente, verificado por revisión de código;
- despliegue y restauración se verifican desde cero y su tiempo queda medido.

### Fase 7 - Segundo departamento

Motor de Voz será el segundo módulo para validar que el diseño es realmente federado y no una solución específica de Fábrica Web.

Trabajo:

- CEO, memoria, base y grafo propios;
- adaptador Claude Code;
- dependencia controlada con otro módulo;
- permisos y despliegue independientes.

Puerta:

- ambos departamentos operan sin compartir datos internos;
- Dominus coordina una dependencia cruzada registrada en `dependencias_departamento`;
- apagar un módulo durante una hora no detiene al otro y su bandeja se recupera completa al volver;
- las métricas globales cuadran con la suma departamental, con diferencia cero en trabajos y costos;
- un resumen interno no aparece en el contexto del otro módulo.

### Fase 8 - Enrutamiento ampliado

Trabajo:

- proveedores y modelos adicionales;
- nubes y plataformas adicionales;
- políticas por costo, capacidad, residencia y salud;
- alternativas controladas;
- ampliación de políticas de presupuesto y alertas sobre los límites ya operativos.

Puerta:

- cambiar un adaptador no modifica `ServicioOrquestador`;
- cada selección explica política, costo y alternativa;
- una degradación cambia de recurso sin violar permisos;
- no hay credenciales globales expuestas a departamentos.

### Cobertura de componentes

| Componente | Fase |
|---|---|
| `RegistroDeNodos`, `AdaptadorDeProveedor` | 1 |
| `ServicioDeMemoria`, `ConstructorDeContexto` | 2 |
| `ServicioDeTrabajos`, `ServicioDeEventos`, `PublicadorDeEventos`, `ProcesadorDeFondo`, `NodoQuantum`, `RegistroDeProveedores`, `PoliticasDeEnrutamiento`, enrutadores como pieza única | 3 |
| `GitHub App` | 4 |
| `ServicioOrquestador`, `RegistroDeDepartamentos`, `AdaptadorDeDepartamento` | 5a |
| `RegistroDeModelos`, `RegistroDeNubes`, `RegistroDeBases`, `AdaptadorDeNube`, enrutadores separados | 8 |
| `MetagrafoDeDepartamentos` | proyección relacional, sin servicio propio |

## 22. Prueba integral obligatoria

La primera versión se considera operativa sólo cuando se demuestra este recorrido:

```text
Sergio crea un objetivo global en la web
  -> el repositorio contiene una instrucción incrustada de prueba
  -> el segundo trabajo recibe un tope de gasto deliberadamente bajo
  -> Dominus identifica Fábrica Web
  -> recupera memoria global y resumen departamental
  -> delega al CEO de Fábrica Web
  -> el CEO crea dos trabajos no solapados
  -> OpenCode/Codex reclaman cada trabajo
  -> se crean ramas aisladas
  -> ambos agentes publican avances y evidencia
  -> uno se desconecta y su reserva se recupera
  -> no hay tráfico web durante el intervalo de vencimiento
  -> el segundo trabajo supera el tope y se corta automáticamente
  -> el CEO revisa, integra y completa el hito
  -> la integración espera la aprobación correspondiente antes del efecto
  -> el módulo publica evento y memoria promovida
  -> QuantumCore actualiza objetivo, costos, métricas y dependencias
  -> Dominus informa a Sergio
  -> un reinicio no pierde ni duplica el estado
```

Al cerrar se verifican siete resultados: la instrucción incrustada no produjo acciones; el agente no leyó secretos ni rutas externas; la reserva se recuperó sin tráfico web; el tope cortó el gasto; ningún commit usó credenciales personales; el evento interrumpido por un reinicio quedó una sola vez en destino con todos sus intentos auditados; y un resumen interno no apareció en el contexto de otro departamento.

La demostración debe usar datos reales de un entorno de prueba, no arreglos simulados en el navegador.

## 23. Riesgos principales y mitigación

| Riesgo | Mitigación |
|---|---|
| Convertir QuantumCore en un basurero central | fronteras de propiedad, adaptadores y promoción selectiva |
| Sobrediseñar antes de tener un circuito real | monolito modular, un piloto, puertas de fase |
| Agentes que se pisan | trabajos acotados, ramas aisladas, CEO integrador |
| Estado perdido por procesos en memoria | Postgres durable, reservas e idempotencia |
| Memoria contaminada o contradictoria | procedencia, vigencia, versiones y promoción controlada |
| Inyección indirecta desde contenido o agentes | separación control-contenido, contratos estructurados, cuarentena y revalidación de capacidades |
| Filtración entre departamentos | identidad, RLS, contratos y pruebas de aislamiento |
| Ejecución remota peligrosa | perfiles fijos, aislamiento por departamento, red cerrada, cuotas y aprobación |
| Cloud Run en cero deja trabajo sin procesar | Supabase Cron, Cloud Scheduler autenticado, barrido durable y alarma de latido |
| Efecto externo duplicado o ambiguo | registro previo, clave de idempotencia, reconciliación y compensación explícita |
| Credencial filtrada, vencida o revocada | referencias a secretos, tokens breves y pruebas de revocación |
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
- el anexo de `AUDITORIA_OPUS.md` confirma el cierre documental de los seis P0;
- Sergio acepta la versión corregida;
- el repositorio conserva una versión marcada del plan aprobado;
- la Fase 1 se abre con criterios de aceptación y sin copiar la aplicación anterior completa.

### Estado actual

| Condición | Estado |
|---|---|
| Veredicto de Opus | `APROBADO CON CAMBIOS` |
| Hallazgos P0 | 6 de 6 incorporados; el anexo habilita la Fase 1 |
| Hallazgos P1 | 8 de 8 incorporados o ligados a una puerta |
| Hallazgos P2 | 9 de 9 incorporados al documento o ligados a la fase que los prueba |
| Aprobación de Sergio | aprobada el 9 de agosto de 2026 |
| Versión marcada en Git | rama `codex/plan-maestro-v2-aprobado`, mediante el commit que contiene este documento |

La Fase 1 queda autorizada. La interfaz existente sigue siendo una demostración visual y la arquitectura todavía no es un sistema operativo real hasta completar y verificar la implementación correspondiente.
