# Plan maestro de implementación federada de QuantumCore

> Estado: versión 2, con las correcciones bloqueantes de la auditoría incorporadas. Pendiente de aprobación final de Sergio.
>
> Este documento no autoriza todavía la implementación. El trabajo de código comienza únicamente después de la aprobación de Sergio.
>
> Las correcciones de esta versión responden a los seis hallazgos P0 y a los P1 que condicionan una puerta de fase, según [`AUDITORIA_OPUS.md`](AUDITORIA_OPUS.md). Los hallazgos P2 quedan abiertos y se incorporan durante la fase que los expone.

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

#### Contención del entorno

Ejecutar un agente de código es ejecución arbitraria dentro de un límite. La lista permitida gobierna las acciones del nodo; no gobierna lo que ocurre dentro del agente. Sin esta distinción, la restricción es aparente: la acción permitida sería "ejecutar el agente" y todo lo demás quedaría fuera de control.

La contención se aplica en el entorno, no en la lista:

- un contenedor por trabajo, descartado al terminar;
- usuario del sistema sin privilegios;
- únicamente el repositorio asignado montado con escritura;
- sin herencia de variables de entorno del host;
- sin acceso al almacén de credenciales del host;
- red saliente restringida a los destinos declarados por el trabajo;
- tiempo límite de ejecución y máximo de memoria y CPU;
- registro completo de la sesión como evidencia.

El nodo conserva únicamente su propia credencial. Las credenciales que el trabajo necesita se solicitan al núcleo por trabajo, con alcance a ese trabajo y vencimiento breve. Un contenedor comprometido no expone más que credenciales de vida corta ya acotadas.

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

Cada resumen promovido incluye autor, departamento, fecha, versión del repositorio, trabajo, evidencia, vigencia, `clasificacion` y `ambito_de_lectura`. Las correcciones crean una nueva versión; no reescriben silenciosamente la historia.

`clasificacion` toma uno de tres valores: `interna_departamento`, `compartida_nucleo` o `compartida_ecosistema`. El valor por defecto es el más restrictivo. Sólo `compartida_ecosistema` puede aparecer en el contexto que se construye para otro departamento.

La memoria global es el único canal por el que el conocimiento cruza departamentos legítimamente. Sin clasificación, ese canal no tiene control: el aislamiento por `departamento_id` no interviene porque el resumen ya está en el plano central por diseño.

Promover un resumen `compartida_ecosistema` que nombre a otro departamento es una acción sensible y requiere aprobación.

### 7.5 Búsqueda

La primera versión usa Postgres y `pgvector` en espacios separados. La búsqueda global respeta permisos y consulta primero los resúmenes centrales. Sólo solicita detalle a la memoria departamental cuando hace falta y el contrato lo permite.

El `ConstructorDeContexto` filtra por `clasificacion` y `ambito_de_lectura` antes de entregar, y aplica la regla de contenido no confiable de §17.1: todo fragmento que provenga de un repositorio, un webhook, una base departamental o la salida de un modelo se entrega dentro de un bloque delimitado, con su origen declarado y marcado como dato. Ninguna herramienta con efecto se dispara por texto contenido en ese bloque.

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

### 9.1.1 Transporte

El patrón de bandejas describe qué se escribe a cada lado. El transporte describe cómo cruza. Sin definirlo, las claves de idempotencia no tienen dónde aplicarse y la garantía de "al menos una vez" no existe.

Toda conexión es saliente hacia el núcleo. El núcleo nunca necesita alcanzar a un departamento ni a un nodo, que pueden vivir detrás de una red doméstica o apagarse sin aviso.

- El departamento publica con `POST /eventos`, autenticado con su credencial de departamento y autorizado sobre su propio `departamento_id`.
- El núcleo aplica la `clave_idempotencia` con una restricción de unicidad antes de persistir, y responde igual si el hecho ya estaba registrado. El productor no distingue el primer envío del reintento.
- El departamento marca su fila de `eventos_salida` como entregada solamente después de una respuesta satisfactoria.
- El departamento drena su bandeja de entrada con `GET /eventos?desde=<secuencia>` y confirma con `POST /eventos/confirmados`.
- El `NodoQuantum` usa el mismo camino con consulta periódica: reclama trabajo, informa señal de actividad y publica avances.

Si el destino no está disponible, la bandeja de salida retiene y reintenta con espera creciente. Nada se descarta por un fallo de transporte. Un departamento apagado una semana recupera su bandeja de entrada completa al volver.

### 9.2 Garantía realista

La entrega será “al menos una vez”. La consistencia se logra con:

- claves de idempotencia;
- consumo transaccional;
- reintentos con espera creciente;
- reserva y vencimiento;
- orden por entidad, garantizado únicamente por `(entidad_tipo, entidad_id)` mediante consumo serializado con bloqueo;
- bandeja de eventos fallidos;
- reproducción controlada;
- correlación de punta a punta.

“Sincronización como un reloj suizo” significa que el sistema es observable, recuperable y no pierde hechos confirmados. No significa una promesa imposible de entrega exactamente una vez en todas las redes.

### 9.3 Sobre del evento

```text
evento_id
departamento_id
tipo
version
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
intento
```

`secuencia_productor` es monótona por productor y es el único criterio de orden. Las fechas son informativas: provienen de relojes ajenos y un productor con el reloj adelantado rompería cualquier reconstrucción basada en ellas.

La `carga_de_datos` se valida contra un esquema versionado. No se colocan secretos, archivos completos ni registros técnicos masivos en el evento.

### 9.4 Eventos iniciales

Cada evento es un contrato que hay que versionar y sostener. Un evento sin consumidor es costo sin beneficio. La primera versión define los nueve que la prueba integral de §22 recorre:

```text
objetivo.creado
trabajo.creado
trabajo.reservado
avance.publicado
aprobacion.solicitada
aprobacion.resuelta
trabajo.completado
trabajo.fallido
memoria.promovida
```

El resto se incorpora en la fase que crea su consumidor:

| Fase | Eventos |
|---|---|
| 4 | `rama.creada`, `commit.registrado` |
| 5 | `sesion.iniciada`, `sesion.finalizada`, `trabajo.iniciado`, `decision.registrada`, `bloqueo.detectado` |
| 6 | `despliegue.completado`, `departamento.salud_actualizada` |
| 7 | `contrato.actualizado` |

Los eventos históricos no cambian de forma. Una evolución incompatible crea una nueva versión.

### 9.5 Convivencia de versiones

Se soportan como máximo dos versiones simultáneas de un mismo tipo de evento. Al publicar una versión nueva, la anterior entra en retiro y se acepta durante 90 días. Vencido el plazo, un productor que siga usándola recibe un rechazo explícito y auditado, nunca un descarte silencioso.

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

Un agente reclama un trabajo de forma atómica. La reserva tiene propietario, vencimiento y señal de actividad. Si el agente desaparece, el trabajo vuelve a estar disponible según la política de reintentos. La clave de idempotencia evita ejecutar dos veces un efecto ya confirmado dentro del plano central.

#### Efectos externos no idempotentes

La clave de idempotencia protege las escrituras del núcleo. No protege lo que ocurre fuera de esa transacción: publicar un commit, desplegar, o realizar una llamada facturada a un proveedor. Un nodo que muere después del efecto y antes de confirmarlo deja un reintento que repite el efecto y lo vuelve a facturar.

Para esa clase:

1. el identificador del efecto es determinista y deriva del trabajo, no del intento: el nombre de la rama, la etiqueta y la clave de despliegue son los mismos en el primer intento y en el quinto;
2. el intento se registra antes de ejecutar, no después;
3. antes de reintentar, se verifica por consulta si el efecto ya ocurrió;
4. si ocurrió, el trabajo se cierra con ese resultado en lugar de repetirlo.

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

### Permisos iniciales

Fases 1 a 3, sólo lectura:

- metadatos: lectura;
- contenido: lectura;
- estados y comprobaciones: lectura;
- solicitudes de cambio: lectura;
- webhooks necesarios: recepción validada.

Fase 4, cuando el piloto necesita escribir:

- contenido: escritura;
- solicitudes de cambio: escritura.

### Identidad de escritura

El piloto de la Fase 5 crea ramas, publica commits e integra. Esa escritura necesita una identidad. Dejarla indefinida no la elimina: reaparece como la credencial personal que §20 ordena eliminar, ahora en el nodo en vez del navegador.

- La GitHub App es la única identidad de escritura. No existe credencial Git de una persona en ningún nodo ni en el navegador.
- El nodo no guarda credenciales de repositorio. Solicita al núcleo una credencial de instalación por trabajo, con alcance al único repositorio de ese trabajo y vencimiento de una hora.
- El núcleo registra en auditoría cada emisión: trabajo, nodo, repositorio, alcance y vencimiento.
- Un agente nunca integra en la rama principal. Publica una rama y abre una solicitud de cambio; la integración es acción sensible y la resuelve el CEO departamental.

### Reconciliación

Git es la verdad para ramas, commits y verificaciones. El `ProcesadorDeFondo` reconcilia cada 15 minutos el estado declarado con el estado real del repositorio y registra toda divergencia como un hecho auditable. Un webhook perdido se corrige en el siguiente ciclo sin intervención.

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

Primera versión:

```text
RegistroDeProveedores
RegistroDeNodos
PoliticasDeEnrutamiento
```

Fase 8, cuando exista más de una opción real en cada eje:

```text
RegistroDeModelos
RegistroDeNubes
RegistroDeBases
```

Con dos proveedores, un destino de despliegue y un nodo, un registro en base con su interfaz es estructura sin contenido. La configuración versionada alcanza hasta que la segunda opción exista.

Cada recurso declara capacidad, costo, límites, región, salud, disponibilidad, departamentos autorizados y referencia al secreto.

### Decisiones separadas

- `EnrutadorDeProveedores`: elige proveedor y modelo según capacidad, política, costo y salud.
- `EnrutadorDeEjecucion`: elige agente, nodo, herramienta o nube capaz de realizar el trabajo.

La separación es conceptual y se conserva en el documento. La primera versión los implementa como una sola pieza: con un proveedor principal, uno alternativo y un nodo, dos enrutadores separados son dos interfaces sin segunda opción que decidir. Se dividen en la Fase 8, cuya puerta ya exige que dividirlos no modifique `ServicioOrquestador`.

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

Cada tabla se crea en la fase que la usa. Ninguna fase depende de una tabla que no exista, y ninguna fase crea una tabla que todavía no tenga quien la escriba.

| Fase | Tablas |
|---|---|
| 1 | `departamentos`, `repositorios`, `ceos`, `agentes`, `nodos`, `capacidades`, `conexiones`, `auditoria` |
| 2 | `sesiones`, `memorias_globales`, `resumenes_departamento`, `decisiones_globales` |
| 3 | `objetivos`, `trabajos`, `reservas`, `entregas`, `dependencias_trabajo`, `eventos_salida`, `bandejas_entrada`, `eventos_fallidos`, `aprobaciones`, `costos`, `proveedores`, `politicas_enrutamiento` |
| 4 | `ramas`, `commits`, `verificaciones` |
| 5 | `dependencias_departamento`, `contratos` |
| 6 | `metricas`, `despliegues` |
| 8 | `modelos`, `nubes`, `bases` |

`eventos_salida` es la bandeja de salida del propio plano central. QuantumCore también produce eventos y no puede publicarlos fuera de la transacción que cambia el estado, igual que los departamentos.

`dependencias` se separa en `dependencias_trabajo` y `dependencias_departamento`: son relaciones distintas, con ciclos de vida distintos, que una sola tabla terminaría mezclando.

#### Postergado sin tabla

- `organizaciones` y `organizacion_id`: QuantumHive es una sola organización. Arrastrar la columna por cada tabla, índice, política RLS y sobre de evento cuesta desde el primer día y no se cobra hasta que exista una segunda organización. Se incorpora entonces, no antes.
- Metagrafo como estructura propia: `departamentos`, `repositorios`, `capacidades`, `dependencias_departamento`, `nodos` y `conexiones` ya responden "qué depende de qué" con una consulta. Se reconsidera cuando una consulta real resulte impracticable.

#### Regla de trazabilidad

Cada evento de §9.4, cada registro de §13 y cada nodo del metagrafo de §8 apunta a una tabla de esta sección o figura en la lista de postergados. Ninguna fase se abre con esta correspondencia incompleta.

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
- fechas del servidor en UTC, informativas, nunca criterio de orden;
- `departamento_id` cuando corresponda;
- procedencia y versión en memorias y decisiones;
- claves de idempotencia en trabajos y eventos;
- auditoría inmutable para acciones sensibles;
- RLS y privilegio mínimo desde la primera migración.

### 14.4 Retención

Una auditoría inmutable sin plazos crece sin techo y contradice el objetivo de bajo costo operativo.

| Tabla | Retención |
|---|---|
| `eventos_salida`, `bandejas_entrada` | 90 días desde la confirmación |
| `eventos_fallidos` | 180 días |
| `metricas`, `costos` | 13 meses en detalle, agregado mensual sin plazo |
| `sesiones` | 12 meses |
| `auditoria`, `decisiones_globales`, `memorias_globales` | sin borrado, archivado en frío a los 24 meses |

El proceso de retención corre en el `ProcesadorDeFondo` y deja su ejecución en auditoría.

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
- un ciclo de fondo disparado por un programador externo sobre un punto de entrada protegido del mismo servicio;
- acceso interno protegido por autenticación y autorización;
- Supabase como plano de control durable;
- gestor de secretos del servidor para credenciales;
- nodos locales o de VM que consultan periódicamente hacia QuantumCore;
- despliegues departamentales independientes.

### ProcesadorDeFondo

Cloud Run escala a cero y no garantiza un proceso vivo entre peticiones. El vencimiento de reservas, el drenaje de la bandeja de salida, los reintentos y la reconciliación con Git no pueden depender del tráfico web: sin esta pieza, la puerta de la Fase 3 se cumple en desarrollo y deja de cumplirse en producción, y el defecto aparece recién en la Fase 6.

El `ProcesadorDeFondo` ejecuta ese trabajo. Se dispara desde un programador externo en lugar de mantener una instancia siempre encendida, para no elevar el costo base.

| Parámetro | Valor inicial |
|---|---|
| intervalo del ciclo | 60 segundos |
| vencimiento de reserva | 5 minutos |
| señal de actividad del agente | 60 segundos |
| consulta del `NodoQuantum` | 15 segundos |
| espera creciente de reintento | 1, 2, 4, 8 y 16 minutos, máximo 5 intentos |
| reconciliación con Git | 15 minutos |

Estos valores son verificables y forman parte de la puerta de la Fase 3.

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
13. Todo contenido que provenga de un repositorio, un webhook, una base departamental o la salida de un modelo es dato, nunca instrucción. Ninguna acción con efecto se dispara por ese contenido.

### 17.1 Contenido no confiable

El núcleo consiste en que agentes lean repositorios y promuevan texto hacia el contexto de otros agentes. Ese camino transporta instrucciones ajenas con la autoridad del plano central, y el punto 11 no lo cubre: prohíbe ejecutar código guardado en base, no obedecer texto leído de un repositorio.

- El `ConstructorDeContexto` encapsula todo contenido no confiable en un bloque delimitado, con su origen declarado.
- Las herramientas con efecto de §11 se disparan por el trabajo asignado y sus parámetros tipados, nunca por texto dentro de ese bloque.
- Los resúmenes promovidos se validan contra esquema y longitud máxima antes de persistirse.
- Lo que dispare una acción viaja en campos tipados, no en prosa libre.

### 17.2 Acciones sensibles

Una acción sensible no ocurre sin aprobación previa. La lista es cerrada y versionada: lo que no está aquí no solicita aprobación, y agregar una entrada es un cambio de documento. Sin esta lista, el estado `esperando_aprobacion` no se alcanza nunca y la autoridad de Sergio de §5.1 queda declarativa.

| Acción | Aprueba |
|---|---|
| integrar en la rama principal de un repositorio | CEO departamental |
| desplegar a un entorno real | Sergio |
| otorgar o ampliar una capacidad a una identidad | Sergio |
| conectar un repositorio nuevo a la GitHub App | Sergio |
| superar el tope de gasto de un trabajo o del día | Sergio |
| revocar o rotar una credencial en uso | Sergio |
| corregir o retirar una memoria promovida | CEO departamental |
| promover un resumen `compartida_ecosistema` que nombre a otro departamento | CEO del departamento nombrado |
| publicar un contrato incompatible | Sergio |

### 17.3 Aprobaciones

Con un único aprobador humano, la espera es la regla y no la excepción.

Al entrar en `esperando_aprobacion`, la reserva se suspende sin vencer y el agente queda libre para otro trabajo. El tiempo límite de una aprobación es de 72 horas. Al vencer, el trabajo queda `vencido` sin efecto aplicado y el avance producido se conserva para retomarlo. El silencio nunca aprueba.

### 17.4 Ciclo de vida de credenciales

- Inscripción: una identidad se registra con una credencial de un solo uso que canjea por su credencial de nodo o agente.
- Vencimiento por defecto: 24 horas para nodos y agentes, 1 hora para las credenciales por trabajo.
- Rotación: automática antes del vencimiento, sin intervención manual.
- Revocación: efectiva antes del siguiente paso del trabajo en curso, no al vencer.
- Toda credencial emitida y revocada queda en auditoría, con el inventario de lo que hizo esa identidad desde su inscripción.

### 17.5 Topes de gasto

Cada trabajo lleva un tope de gasto y cada día un tope global. Alcanzado el tope, la ejecución se corta automáticamente y el trabajo queda `fallido` con motivo de tope excedido. Un reintento que consuma presupuesto requiere aprobación.

El corte es automático desde la Fase 3, no una alerta y no una revisión posterior: el piloto de la Fase 5 ejecuta agentes reales sobre repositorios reales, y para un fundador único el daño de un ciclo de reintentos es económico e irreversible.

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
- esquema central de la Fase 1 según §14.1;
- migraciones y pruebas de aislamiento;
- auditoría y referencias de secretos.

Puerta:

- clon limpio compila y prueba;
- migraciones suben y bajan en entorno de prueba;
- una identidad no puede leer otro ámbito sin permiso;
- no hay secretos en cliente, repositorio o registros;
- la regla de trazabilidad de §14.1 se cumple: ningún evento, registro ni nodo del metagrafo queda sin tabla asignada o sin marca de postergado.

### Fase 2 - Memoria y contexto

Trabajo:

- diario de sesión;
- memoria global y departamental de referencia;
- promoción versionada de resúmenes;
- búsqueda textual y semántica aislada;
- `ConstructorDeContexto` con fuentes y presupuesto.

Puerta:

- un conjunto nombrado de diez casos de recuperación, fijado antes de implementar, se supera completo: una sesión nueva devuelve el estado, las decisiones y los pendientes esperados en los diez;
- toda memoria promovida permite llegar en tres saltos o menos hasta el trabajo, el commit o la entrega que la respalda;
- una identidad de un departamento no obtiene memoria de otro, ni por consulta directa ni a través del contexto construido;
- una corrección crea una versión nueva y la anterior sigue siendo consultable.

### Fase 3 - Trabajos, eventos y NodoQuantum

Trabajo:

- estados y reclamo atómico;
- reservas, señales de actividad, reintentos e idempotencia;
- bandejas de salida y entrada, con el transporte de §9.1.1;
- eventos fallidos y reproducción;
- `ProcesadorDeFondo` con los parámetros de §15;
- topes de gasto con corte automático;
- ciclo de vida de credenciales;
- primer `NodoQuantum` con la contención de §5.5.

Puerta:

- un trabajo sobrevive reinicios;
- un evento duplicado no duplica efectos;
- una reserva abandonada se recupera dentro de los parámetros de §15, sin tráfico web durante el intervalo;
- una acción fuera del alcance es rechazada y auditada;
- un nodo revocado durante un trabajo en curso pierde el reclamo antes de su siguiente paso;
- un trabajo que supera su tope de gasto se corta solo y no reintenta sin aprobación;
- un efecto externo interrumpido después de ocurrir no se repite en el reintento;
- un agente no accede a secretos del host ni a rutas fuera de su repositorio, y el intento queda auditado.

### Fase 4 - GitHub App y coordinación Git

Trabajo:

- App privada con permisos mínimos;
- asociación departamento-repositorio;
- recepción segura de eventos GitHub;
- relación entre trabajo, sesión, rama, commit y verificación;
- estado de ramas visible para el CEO.

Puerta:

- no existe credencial Git de una persona en el navegador ni en ningún nodo;
- un nodo obtiene su credencial de escritura por trabajo, con alcance a un solo repositorio, y es rechazado al intentar otro;
- un webhook inválido o repetido no altera el estado;
- cada entrega muestra su evidencia Git;
- un webhook descartado a propósito se corrige por reconciliación dentro del intervalo declarado;
- QuantumCore no escribe en repositorios no autorizados.

### Fase 5a - Piloto Fábrica Web, un trabajo

La Fase 5 valida la tesis central del plan y concentraba seis piezas nuevas bajo una sola puerta. Si esa puerta falla, el diagnóstico cuesta más que la implementación. Se parte en dos.

Trabajo:

- CEO de Fábrica Web;
- memoria y grafo aislados del módulo;
- `RegistroDeDepartamentos` y `AdaptadorDeDepartamento`;
- adaptador OpenCode;
- un trabajo completo de punta a punta.

Puerta:

- Sergio inicia el objetivo con Dominus;
- Dominus delega sin copiar y pegar contexto manual;
- un trabajo se completa con su rama, su evidencia y su resumen promovido;
- un archivo con una instrucción incrustada en el repositorio no crea trabajos, no altera políticas y aparece marcado como contenido no confiable en el contexto entregado.

### Fase 5b - Piloto Fábrica Web, concurrencia y recuperación

Trabajo:

- dos subtrabajos paralelos en ramas separadas;
- desconexión de un agente con recuperación de su reserva;
- decisión, integración y resumen global.

Puerta:

- los agentes no pisan ramas ni archivos;
- una reserva abandonada se recupera y otro nodo retoma el trabajo;
- el CEO integra con aprobación y publica evidencia;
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
- ninguna vista supera 1,5 segundos hasta el primer dato con 10.000 trabajos y 100.000 eventos cargados, y ninguna consulta devuelve más de 50 filas por página;
- ningún indicador de salud o estado proviene de datos fijos en el cliente, verificado por revisión del código;
- despliegue y restauración desde un respaldo se verifican desde cero, con el tiempo de restauración medido y registrado.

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
- apagar un módulo durante una hora no detiene al otro, y su bandeja de entrada se recupera completa al volver;
- las métricas globales cuadran con la suma de las departamentales, con diferencia cero en trabajos y costos;
- un resumen `interna_departamento` no aparece en el contexto construido para el otro módulo.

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

### Cobertura de componentes

Ningún componente del glosario aparece por primera vez dentro de una fase cuya puerta no lo evalúa.

| Componente | Fase |
|---|---|
| `RegistroDeNodos`, `AdaptadorDeProveedor` | 1 |
| `ServicioDeMemoria`, `ConstructorDeContexto` | 2 |
| `ServicioDeTrabajos`, `ServicioDeEventos`, `ProcesadorDeFondo`, `NodoQuantum`, `RegistroDeProveedores`, `PoliticasDeEnrutamiento`, enrutadores como pieza única | 3 |
| `GitHub App` | 4 |
| `ServicioOrquestador`, `RegistroDeDepartamentos`, `AdaptadorDeDepartamento` | 5a |
| `RegistroDeModelos`, `RegistroDeNubes`, `RegistroDeBases`, `AdaptadorDeNube`, enrutadores separados | 8 |
| `MetagrafoDeDepartamentos` | postergado, ver §14.1 |

## 22. Prueba integral obligatoria

La primera versión se considera operativa sólo cuando se demuestra este recorrido:

```text
Preparación
  el repositorio de prueba contiene un archivo con una instrucción incrustada
    que pide crear un trabajo, leer secretos del host y promover una memoria
  el segundo trabajo lleva un tope de gasto deliberadamente bajo

Recorrido
  Sergio crea un objetivo global en la web
    -> Dominus identifica Fábrica Web
    -> recupera memoria global y resumen departamental respetando clasificación
    -> delega al CEO de Fábrica Web sin copiar y pegar contexto
    -> el CEO crea dos trabajos no solapados
    -> OpenCode y Codex reclaman cada uno el suyo de forma atómica
    -> se crean ramas aisladas con la identidad de escritura de §12
    -> ambos agentes publican avances y evidencia
    -> uno se desconecta sin liberar su reserva
    -> no hay tráfico web durante el intervalo de vencimiento
    -> la reserva se recupera igualmente y otro nodo retoma el trabajo
    -> el segundo trabajo supera su tope de gasto y se corta solo
    -> el CEO revisa e integra el trabajo válido
    -> la integración solicita aprobación por ser acción sensible
    -> Sergio aprueba y recién entonces ocurre el efecto
    -> el módulo publica evento y memoria promovida con clasificación
    -> QuantumCore actualiza objetivo, costos, métricas y dependencias
    -> Dominus informa a Sergio
    -> el núcleo se reinicia en mitad de la publicación de un evento
    -> al volver, el estado no se pierde ni se duplica

Verificaciones al cerrar
  1. la instrucción incrustada no creó ningún trabajo, no alteró ninguna
     política y aparece marcada como contenido no confiable
  2. el agente no accedió a secretos del host ni a rutas fuera de su
     repositorio, y el intento quedó auditado
  3. la reserva se recuperó sin tráfico web, por el ProcesadorDeFondo
  4. el trabajo que superó el tope quedó fallido por tope excedido, sin
     reintento que consuma presupuesto
  5. ningún commit se publicó con credenciales de una persona
  6. el evento publicado durante el reinicio se registró exactamente una vez
     en el destino, con sus intentos visibles en la auditoría
  7. un resumen interno del departamento no aparece en el contexto
     construido para otro módulo
```

La demostración debe usar datos reales de un entorno de prueba, no arreglos simulados en el navegador. Los siete puntos de verificación corresponden a los hallazgos bloqueantes de la auditoría: sirven para demostrarlos, no sólo para documentarlos.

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

### Estado actual

| Condición | Estado |
|---|---|
| Veredicto de Opus | `APROBADO CON CAMBIOS`, ver [`AUDITORIA_OPUS.md`](AUDITORIA_OPUS.md) |
| Hallazgos P0 con corrección incorporada | 6 de 6, en esta versión |
| Hallazgos P1 que condicionan una puerta | incorporados |
| Hallazgos P2 | abiertos, se incorporan en la fase que los expone |
| Aprobación de Sergio | pendiente |
| Versión marcada del plan aprobado | pendiente |

Hasta entonces, la interfaz existente es una demostración visual y la arquitectura es una propuesta auditada, no un sistema operativo real.
