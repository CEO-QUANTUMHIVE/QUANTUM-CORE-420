-- Retroceso del alta de departamentos desde el panel.

begin;

drop function if exists api_quantumcore.registrar_departamento(text,text,text,text,text,text,bigint,text);
drop function if exists quantumcore.registrar_departamento(text,text,text,text,text,text,bigint,text);

commit;
