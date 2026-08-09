# QuantumCore

QuantumCore es el centro operativo interno de QuantumHive: el orquestador general, la memoria global, el puente entre departamentos y el enrutador de proveedores, modelos, nubes y nodos de ejecución.

Su CEO general es **Dominus**. Cada departamento conserva un CEO propio, subagentes, repositorio, base de datos, memoria colectiva y grafo Graphify aislados. QuantumCore coordina el conjunto sin absorber la verdad interna de cada módulo.

## Mapa conceptual

```mermaid
flowchart TB
    Sergio["Sergio - autoridad final"] --> Dominus["Dominus - CEO general"]
    Dominus --> Core["QuantumCore - panel y plano de control"]

    Core --> Memoria["Memoria global"]
    Core --> Orquestacion["Objetivos, trabajos y aprobaciones"]
    Core --> Bus["Bus de eventos durable"]
    Core --> Recursos["Proveedores, modelos, nubes y nodos"]
    Core --> Metagrafo["Registro, metagrafo y métricas"]

    Bus <--> CEOWeb["CEO Fábrica Web"]
    Bus <--> CEOVoz["CEO Motor de Voz"]
    Bus <--> CEOVideo["CEO Catálogo de Videos"]

    CEOWeb --> Web["Repositorio + base + memoria + grafo"]
    CEOWeb --> AgentesWeb["OpenCode / Codex / subagentes"]
    CEOVoz --> Voz["Repositorio + base + memoria + grafo"]
    CEOVoz --> AgentesVoz["Claude Code / subagentes"]
    CEOVideo --> Video["Repositorio + base + memoria + grafo"]
    CEOVideo --> AgentesVideo["Agentes especializados"]

    Core -. "consulta y acción tipada" .-> CEOWeb
    Core -. "consulta y acción tipada" .-> CEOVoz
    Core -. "consulta y acción tipada" .-> CEOVideo
```

## Responsabilidades del núcleo

1. Mantener la memoria operativa global con procedencia y contexto por departamento.
2. Convertir objetivos en trabajos durables, trazables, aprobables y recuperables.
3. Coordinar a Dominus con los CEO departamentales sin dirigir cada subagente desde el centro.
4. Registrar departamentos, repositorios, agentes, capacidades, dependencias y métricas.
5. Elegir proveedores, modelos, nubes y nodos según políticas explícitas.
6. Consultar y accionar módulos externos mediante eventos y contratos tipados.

## Arquitectura federada

- Los **eventos** comunican qué pasó.
- Los **adaptadores, API y MCP** permiten consultar o actuar.
- La **memoria** conserva decisiones, estado y conocimiento útil.
- Cada **grafo Graphify** explica las relaciones internas de un solo repositorio.
- El **metagrafo** registra relaciones globales y referencias, no copia todos los grafos.
- **Supabase/Postgres** mantiene el plano de control durable de QuantumCore.
- Cada departamento conserva su base y su verdad de dominio.

No existe una base gigante ni un grafo gigante. Catálogo de Videos, Fábrica Web, Motor de Voz y los futuros departamentos viven en repositorios independientes.

## Estado real

El plan maestro está **pendiente de auditoría de Opus y aprobación de Sergio**. No comenzó la implementación operativa del nuevo núcleo.

Este repositorio público contiene la documentación de preauditoría. La implementación y la demostración visual permanecen en la rama local limpia hasta que Opus y Sergio aprueben el plan.

La aplicación histórica se conserva por separado como fuente de piezas auditables. No se fusionará completa con la rama limpia.

## Documentación

- [`documentacion/PLAN_MAESTRO_IMPLEMENTACION.md`](documentacion/PLAN_MAESTRO_IMPLEMENTACION.md): documento rector completo, fases, seguridad y criterios de aceptación.
- [`documentacion/INSTRUCCION_AUDITORIA_OPUS.md`](documentacion/INSTRUCCION_AUDITORIA_OPUS.md): instrucción lista para la verificación final de Opus.
- [`documentacion/PLAN_SIMPLE_QUANTUMCORE.md`](documentacion/PLAN_SIMPLE_QUANTUMCORE.md): resumen conceptual previo.
- [`documentacion/ARQUITECTURA.md`](documentacion/ARQUITECTURA.md): fronteras entre QuantumCore y los departamentos federados.
- [`documentacion/GLOSARIO.md`](documentacion/GLOSARIO.md): terminología obligatoria en español.

## Regla de implementación

No se empieza una fase si la anterior no pasa su puerta de aceptación. Ninguna pantalla, conexión o agente puede mostrarse como operativo sin datos reales y una prueba verificable de punta a punta.
