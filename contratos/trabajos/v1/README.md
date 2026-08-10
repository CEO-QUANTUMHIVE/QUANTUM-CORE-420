# Contrato de trabajos de Fase 3

Este contrato congela antes de la implementación los casos que debe superar el
orquestador durable. La base es la fuente de verdad; ningún trabajo, reclamo,
evento, aprobación, costo o efecto esencial vive solamente en memoria RAM.

## Fronteras

- Cada operación exige `departamento_id` y, cuando corresponde, repositorio.
- El contenido recuperado o enviado por un agente se trata como dato no confiable.
- El control estructurado selecciona un perfil fijo y versionado.
- Una reserva usa una huella del token; el token real no se persiste.
- Un efecto externo se autoriza por acción, recurso, huella, costo y vencimiento.
- Un resultado ambiguo entra en reconciliación y no habilita un reintento ciego.
- Los topes son controles duros, no alertas informativas.

Los diez casos ejecutables viven en `casos_puerta_fase_3.json` y se reflejan en
las pruebas locales y remotas de esta fase.
