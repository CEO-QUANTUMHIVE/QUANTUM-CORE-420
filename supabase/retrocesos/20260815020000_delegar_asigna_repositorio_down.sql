-- Retroceso: vuelve delegar_a_ceo a no asignar repositorio. Los trabajos ya
-- creados conservan el suyo; no se revierte el update de datos.
begin;
-- Reaplicar la versión de 20260810160000_fase_5a_piloto_fabrica_web.sql.
commit;
