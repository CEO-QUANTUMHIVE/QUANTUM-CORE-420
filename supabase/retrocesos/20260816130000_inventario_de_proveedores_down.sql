begin;

drop function if exists public.proveedores_registrados();
drop function if exists public.registrar_proveedor(text,text,text,text[],uuid,text);
drop view if exists api_quantumcore.proveedores_registrados;
drop function if exists api_quantumcore.registrar_proveedor(text,text,text,text[],uuid,text);
drop function if exists quantumcore.registrar_proveedor(text,text,text,text[],uuid,text);

commit;
