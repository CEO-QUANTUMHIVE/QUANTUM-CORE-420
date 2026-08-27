-- Retroceso: quita los permisos de `service_role` sobre esas cinco tablas.
--
-- Vuelve el chat de Dominus a fallar con 403 y deja las tablas de Git
-- inalcanzables por PostgREST. Es el estado anterior, no uno sano.

begin;

revoke select, insert, update, delete on quantumcore.conversaciones from service_role;
revoke select, insert, update on quantumcore.eventos_github  from service_role;
revoke select, insert, update on quantumcore.commits         from service_role;
revoke select, insert, update on quantumcore.ramas           from service_role;
revoke select, insert, update on quantumcore.verificaciones  from service_role;

commit;
