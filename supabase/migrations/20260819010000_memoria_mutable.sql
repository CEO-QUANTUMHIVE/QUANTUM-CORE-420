-- Memoria mutable: quitar los triggers que hacían inmutable el historial.
--
-- La Fase 2 selló `resumenes_departamento`, `memorias_globales` y
-- `decisiones_globales` con triggers `*_historial_inmutable` que prohíben todo
-- UPDATE y DELETE. Eso iba en contra de la visión de QuantumHive: la memoria
-- tiene que evolucionar, lo viejo pasa a historia y puede revertirse o
-- borrarse de forma selectiva. El versionado por linaje/versión ya conserva la
-- historia en cada INSERT; no hace falta un trigger que congele las filas.
--
-- Se quita sólo el trigger; la función `impedir_mutacion_memoria` queda (no
-- molesta) para que el retroceso sea un simple `create trigger`.

begin;

drop trigger if exists resumenes_historial_inmutable on quantumcore.resumenes_departamento;
drop trigger if exists memorias_historial_inmutable on quantumcore.memorias_globales;
drop trigger if exists decisiones_historial_inmutable on quantumcore.decisiones_globales;

commit;
