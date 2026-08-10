# Arquitectura federada de QuantumCore

> Resumen arquitectónico. El detalle vinculante se encuentra en [`PLAN_MAESTRO_IMPLEMENTACION.md`](PLAN_MAESTRO_IMPLEMENTACION.md).

## Decisión

QuantumCore usa una arquitectura federada. Ninguna tecnología cumple todos los roles y ningún departamento entrega su base, memoria detallada o grafo completo al núcleo.

```mermaid
flowchart TB
    Dominus["Dominus - CEO general"] --> Core["QuantumCore"]
    Core --> Plano["Memoria global + trabajos + eventos + métricas"]
    Core --> Recursos["Proveedores + nubes + nodos"]
    Core --> Meta["Registro + proyección de metagrafo"]

    Core <--> CEOWeb["CEO Fábrica Web"]
    Core <--> CEOVoz["CEO Motor de Voz"]
    Core <--> CEOVideo["CEO Catálogo de Videos"]

    CEOWeb --> Web["Repositorio + base + memoria + grafo + agentes"]
    CEOVoz --> Voz["Repositorio + base + memoria + grafo + agentes"]
    CEOVideo --> Video["Repositorio + base + memoria + grafo + agentes"]
```

## Responsabilidad de cada pieza

### QuantumCore

Mantiene el plano de control global: departamentos, objetivos, trabajos entre módulos, eventos, resúmenes promovidos, decisiones globales, dependencias, conexiones, políticas, costos, métricas, aprobaciones y auditoría.

### Dominus

Es el CEO general. Interpreta objetivos de Sergio, construye contexto, delega en los CEO departamentales y coordina dependencias globales. No dirige por defecto a cada subagente ni salta los permisos del módulo.

### CEO departamental

Gobierna un solo departamento. Mantiene su memoria colectiva, descompone objetivos, asigna agentes y ramas, valida entregas e informa al centro los hechos de importancia global.

### Bus de eventos

Transporta hechos durables. La primera versión usa Postgres/Supabase con bandeja de salida y entrada, `PublicadorDeEventos`, consumo idempotente, reintentos y eventos fallidos. No transporta conocimiento técnico profundo.

Toda conexión es saliente hacia el núcleo: el departamento publica y drena su bandeja de entrada, y el núcleo nunca necesita alcanzar a un módulo que puede estar detrás de una red doméstica o apagado. El orden se garantiza sólo por entidad, y por una secuencia del productor, no por fechas de relojes ajenos.

### AdaptadorDeDepartamento

Es el contrato operativo para describir, consultar o accionar un departamento. Toda escritura pasa por identidad, permisos, esquema, auditoría y aprobación cuando corresponde.

### Memoria departamental

Conserva arquitectura, decisiones, sesiones, tareas y resultados internos del módulo. Se comparte entre el CEO y sus agentes, con aislamiento por departamento.

### Memoria global

Conserva objetivos, decisiones globales, estados, dependencias y resúmenes promovidos. No copia conversaciones, bases ni registros técnicos completos de cada módulo.

### Grafo aislado

Cada repositorio genera su propio `graphify-out`. El grafo representa el código y la documentación de ese repositorio, se versiona y puede reconstruirse. No es fuente de verdad operativa.

### Metagrafo

Es una proyección relacional del registro central con relaciones de alto nivel entre departamentos, repositorios, bases, servicios, nubes, proveedores, nodos, capacidades y contratos. Apunta a la versión de cada grafo local sin fusionarlos y no crea otra base de verdad.

### Base departamental

Cada módulo conserva sus datos de dominio y elige su tecnología. QuantumCore recibe identificadores, resúmenes y eventos; accede al detalle solamente mediante contratos autorizados.

### Supabase de QuantumCore

Guarda el plano de control durable con identidad, RLS, auditoría y `pgvector`. No se usa como base común para todos los datos de dominio.

### NodoQuantum

Conecta una máquina o entorno consultando de forma saliente y autenticada. Declara capacidades, reclama trabajos durables y actúa únicamente dentro de listas permitidas.

La lista permitida gobierna las acciones del nodo. Lo que ocurre dentro de un agente de código se contiene en una VM dedicada o espacio efímero por trabajo, sin secretos del host, sólo el repositorio asignado y red saliente restringida. Docker no es un requisito del núcleo.

## Flujo básico

1. Sergio crea un objetivo con Dominus.
2. QuantumCore recupera memoria global, departamentos y dependencias.
3. Dominus identifica al CEO responsable.
4. El CEO consulta memoria, base y grafo locales.
5. El CEO crea trabajos internos y asigna ramas separadas.
6. Los agentes ejecutan y publican avances con evidencia.
7. El CEO revisa, integra y publica un evento y un resumen promovido.
8. QuantumCore actualiza estado, memoria, métricas y auditoría.
9. Dominus presenta el resultado global a Sergio.

## Reglas de aislamiento

1. No existe un grafo gigante.
2. No existe una base gigante de dominio.
3. No existe una memoria detallada compartida sin límites entre todos los agentes.
4. Los departamentos publican resúmenes y capacidades, no sus secretos.
5. Los eventos se consideran entregados al menos una vez y sus consumidores son idempotentes.
6. Los trabajos y reservas sobreviven reinicios.
7. Las acciones reales requieren identidad, permiso y trazabilidad.
8. Los contratos incompatibles crean una nueva versión.
9. Los resúmenes promovidos llevan clasificación, y sólo los del ámbito más amplio cruzan a otro departamento.
10. El contenido de repositorios, webhooks y salidas de modelo es dato, nunca instrucción.

## Despliegue inicial

QuantumCore comienza como un monolito modular con interfaz y API desplegable en Cloud Run, un `ProcesadorDeFondo` sostenido por Supabase Cron, Supabase como plano durable, una GitHub App privada, proveedores mediante adaptadores y un `NodoQuantum` inicial. Cada departamento despliega de forma independiente.

El ciclo de fondo no es opcional: Cloud Run escala a cero, y los vencimientos de reserva, el drenaje de bandejas, los reintentos y la reconciliación con Git no pueden depender de que llegue una petición web.

No se agregan microservicios, Kafka, Kubernetes, Memanto obligatorio ni Graphify en tiempo de ejecución hasta que exista una necesidad medida.

## Regla de oro

Los eventos dicen qué pasó; los adaptadores permiten preguntar o actuar; la memoria conserva conocimiento útil; los grafos explican relaciones; las bases guardan la verdad durable; los CEO delimitan la autoridad.
