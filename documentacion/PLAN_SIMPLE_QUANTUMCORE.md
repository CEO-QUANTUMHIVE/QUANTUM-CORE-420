# QuantumCore - Plan sencillo

> Resumen conceptual alineado con el plan maestro.
>
> El documento rector es [`PLAN_MAESTRO_IMPLEMENTACION.md`](PLAN_MAESTRO_IMPLEMENTACION.md). Ante cualquier diferencia, prevalece el plan maestro pendiente de auditoría de Opus y aprobación de Sergio.

## Definición

QuantumCore es el centro operativo interno de QuantumHive. Dominus es su CEO general y orquestador global.

El núcleo cumple cuatro funciones:

1. orquestar objetivos, trabajos, aprobaciones y resultados globales;
2. mantener la memoria operativa global;
3. conectar departamentos, agentes, repositorios, bases, proveedores y nubes;
4. mostrar el estado, las dependencias, los costos, los riesgos y las métricas de QuantumHive.

Si una función no mejora directamente una de esas responsabilidades, no pertenece al núcleo.

## Unidad federada

Cada departamento conserva:

- CEO orquestador;
- subagentes;
- repositorio Git;
- base con su verdad de dominio;
- memoria colectiva interna;
- grafo Graphify aislado;
- ramas, pruebas, despliegue, dependencias y secretos propios.

QuantumCore no copia todo eso. Registra el departamento, consulta capacidades autorizadas y recibe eventos y resúmenes relevantes.

## Jerarquía

```text
Sergio
  -> Dominus, CEO general
      -> CEO de Fábrica Web
          -> Codex, OpenCode y subagentes
      -> CEO de Motor de Voz
          -> Claude Code y subagentes
      -> CEO de Catálogo de Videos
          -> agentes especializados
```

Sergio conserva la autoridad final. Dominus coordina a los CEO. Cada CEO administra el trabajo, la memoria y las ramas de su módulo. Los subagentes reciben trabajos acotados y permisos mínimos.

## Cómo se conecta el ecosistema

| Pieza | Función |
|---|---|
| Bus de eventos | comunica hechos durables y cambios de estado |
| API, MCP y adaptadores | permiten consultar o ejecutar capacidades tipadas |
| Memoria departamental | comparte conocimiento dentro del módulo |
| Memoria global | conserva decisiones, resúmenes y estado de toda QuantumHive |
| Grafo aislado | explica el código y la documentación de un repositorio |
| Metagrafo | registra relaciones globales y referencias a los grafos |
| Base departamental | conserva la verdad particular del módulo |
| Supabase de QuantumCore | conserva el plano de control central |

Los eventos dicen qué pasó. Los adaptadores permiten preguntar o actuar. La memoria conserva conocimiento útil. Los grafos explican relaciones. Las bases conservan la verdad durable.

## Memoria

La memoria tiene tres niveles:

1. diario de sesión del agente;
2. memoria colectiva interna del departamento;
3. memoria global con resúmenes promovidos.

Cada memoria incluye procedencia, autor, departamento, trabajo, fecha y versión. No se guarda razonamiento privado. Se guardan decisiones explícitas, evidencia y resultados verificables.

La primera versión usa Postgres y `pgvector`. Memanto puede evaluarse después como índice reemplazable, no como fuente de verdad.

## Trabajo durable

```text
objetivo
  -> departamento
  -> contexto
  -> trabajo
  -> aprobación si corresponde
  -> CEO o agente autorizado
  -> resultado
  -> memoria
  -> evento
  -> métricas
```

Los trabajos usan reclamo atómico, reserva temporal, señal de actividad, reintentos, idempotencia y auditoría. Ningún proceso esencial vive solamente en memoria RAM.

## Ramas y agentes

El CEO departamental asigna ramas o espacios de trabajo separados, evita alcances solapados, exige pruebas, revisa las entregas e integra el resultado. QuantumCore registra el progreso global; no administra directamente cada archivo de cada subagente.

## NodoQuantum

`NodoQuantum` conecta una máquina o entorno de ejecución mediante una conexión saliente autenticada. Declara capacidades y límites, reclama trabajos durables y devuelve evidencia.

No acepta comandos libres ni expone una terminal abierta. Sólo ejecuta acciones permitidas sobre repositorios, rutas y herramientas autorizadas.

## GitHub

Una GitHub App privada conecta repositorios seleccionados con permisos mínimos. Registra ramas, commits, solicitudes de cambio y verificaciones. Reemplaza tokens personales almacenados en el navegador.

## Proveedores y nubes

QuantumCore mantiene registros y políticas centrales. Los departamentos solicitan capacidades; no reciben credenciales globales.

```text
EnrutadorDeProveedores
  -> selecciona proveedor y modelo

EnrutadorDeEjecucion
  -> selecciona agente, nodo, herramienta o nube
```

Las marcas se incorporan mediante adaptadores. El orquestador no contiene condiciones particulares de cada proveedor.

## Arquitectura inicial

- un monolito modular liviano;
- interfaz y API en Cloud Run;
- Supabase/Postgres con `pgvector`;
- GitHub App privada;
- un `NodoQuantum` inicial;
- un proveedor de IA principal y uno alternativo;
- un destino de despliegue;
- un primer piloto con Fábrica Web.

No se incorporan inicialmente Kafka, Kubernetes, Redis obligatorio, PM2, Memanto obligatorio, un proceso Python paralelo ni Graphify en tiempo de ejecución.

## Interfaz

La interfaz interna muestra:

- conversación con Dominus;
- departamentos y dependencias;
- objetivos, trabajos y aprobaciones;
- memoria global y resúmenes;
- agentes, sesiones y nodos;
- proveedores, modelos, nubes y conexiones;
- métricas, costos, salud y auditoría.

La demostración actual no está conectada a servicios reales y debe seguir identificada como tal.

## Orden resumido

1. auditar y aprobar el plan;
2. crear identidad, permisos, esquema y auditoría;
3. implementar memoria y contexto;
4. implementar trabajos, eventos y `NodoQuantum`;
5. conectar la GitHub App;
6. ejecutar el piloto Fábrica Web con OpenCode/Codex;
7. conectar la interfaz y desplegar en Cloud Run;
8. validar un segundo departamento con Motor de Voz y Claude Code;
9. ampliar proveedores y nubes.

## Aceptación

La primera versión está operativa sólo cuando Sergio inicia un objetivo con Dominus, el CEO de Fábrica Web coordina subagentes en ramas separadas, los eventos y memorias actualizan QuantumCore, y el sistema sobrevive desconexiones y reinicios sin perder ni duplicar el trabajo confirmado.

## Reglas

1. Cada departamento conserva su verdad.
2. QuantumCore conserva el plano de control global.
3. El modelo propone; los servicios validan.
4. Ninguna acción ocurre sin identidad, permiso y trazabilidad.
5. Una integración real se demuestra de punta a punta.
6. No se fusiona la aplicación histórica completa.
7. No se agrega infraestructura pesada sin métricas que la justifiquen.
8. Los nombres propios del sistema, estados, trabajos y documentación se expresan en español.
