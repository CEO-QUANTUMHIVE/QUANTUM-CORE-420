begin;

create trigger resumenes_historial_inmutable
before update or delete on quantumcore.resumenes_departamento
for each row execute function quantumcore.impedir_mutacion_memoria();

create trigger memorias_historial_inmutable
before update or delete on quantumcore.memorias_globales
for each row execute function quantumcore.impedir_mutacion_memoria();

create trigger decisiones_historial_inmutable
before update or delete on quantumcore.decisiones_globales
for each row execute function quantumcore.impedir_mutacion_memoria();

commit;
