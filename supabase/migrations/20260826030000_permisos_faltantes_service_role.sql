-- Cinco tablas quedaron sin permisos para `service_role`.
--
-- Sus funciones son `security invoker`: corren con los privilegios de quien
-- llama, y quien llama desde el panel es `service_role`. Sin GRANT, PostgREST
-- devuelve 42501 «permission denied for table».
--
-- La consecuencia visible era el chat: `turnos_de_conversacion` fallaba con
-- 403 y la interfaz lo mostraba como conversación vacía. Eso es la trampa 17,
-- que se arregló del lado del cliente —dejar de tratar un error como lista
-- vacía— sin llegar a la causa. Esta es la causa: el historial de Dominus
-- nunca se pudo leer ni escribir por PostgREST.
--
-- Las otras cuatro son de la Fase 4. El webhook entra por
-- `github_webhook_de_app`, que es `security definer` y por eso funcionaba;
-- pero cualquier llamada directa a `github_registrar_commit`,
-- `github_registrar_rama`, `github_actualizar_verificacion` o
-- `github_conciliar_ramas` fallaba igual que el chat.
--
-- Sólo `service_role`: `anon` y `authenticated` no tocan estas tablas. RLS
-- sigue activo y `service_role` lo saltea, que es como ya funciona el resto
-- del plano de control.

begin;

-- El chat de Dominus: leer, agregar un turno y limpiar.
grant select, insert, update, delete on quantumcore.conversaciones to service_role;

-- Reconciliación con Git (Fase 4): se registran y se actualizan, no se borran.
grant select, insert, update on quantumcore.eventos_github  to service_role;
grant select, insert, update on quantumcore.commits         to service_role;
grant select, insert, update on quantumcore.ramas           to service_role;
grant select, insert, update on quantumcore.verificaciones  to service_role;

commit;
