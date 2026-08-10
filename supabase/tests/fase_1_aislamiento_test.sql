BEGIN;
CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;

SELECT plan(19);

SELECT has_schema('quantumcore', 'existe el esquema privado quantumcore');
SELECT has_schema('api_quantumcore', 'existe el esquema de vistas api_quantumcore');
SELECT has_table('quantumcore', 'configuracion_instancia', 'existe configuracion_instancia');
SELECT has_table('quantumcore', 'departamentos', 'existe departamentos');
SELECT has_table('quantumcore', 'repositorios', 'existe repositorios');
SELECT has_table('quantumcore', 'ceos', 'existe ceos');
SELECT has_table('quantumcore', 'agentes', 'existe agentes');
SELECT has_table('quantumcore', 'nodos', 'existe nodos');
SELECT has_table('quantumcore', 'capacidades', 'existe capacidades');
SELECT has_table('quantumcore', 'conexiones', 'existe conexiones');
SELECT has_table('quantumcore', 'referencias_credenciales', 'existe referencias_credenciales');
SELECT has_table('quantumcore', 'auditoria', 'existe auditoria');

SELECT is(
  (
    SELECT count(*)
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'quantumcore'
      AND c.relname IN (
        'configuracion_instancia', 'departamentos', 'repositorios', 'ceos',
        'agentes', 'nodos', 'capacidades', 'conexiones',
        'referencias_credenciales', 'auditoria'
      )
      AND c.relrowsecurity
      AND c.relforcerowsecurity
  ),
  10::bigint,
  'las diez tablas tienen RLS habilitado y forzado'
);

INSERT INTO auth.users (
  id, aud, role, email, encrypted_password, email_confirmed_at,
  raw_app_meta_data, raw_user_meta_data, created_at, updated_at
) VALUES
  (
    '11111111-1111-4111-8111-111111111111', 'authenticated', 'authenticated',
    'agente-a@quantumcore.local', '', now(),
    '{"proveedor":"email"}'::jsonb, '{}'::jsonb, now(), now()
  ),
  (
    '22222222-2222-4222-8222-222222222222', 'authenticated', 'authenticated',
    'agente-b@quantumcore.local', '', now(),
    '{"proveedor":"email"}'::jsonb, '{}'::jsonb, now(), now()
  ),
  (
    '33333333-3333-4333-8333-333333333333', 'authenticated', 'authenticated',
    'administrador@quantumcore.local', '', now(),
    '{"proveedor":"email"}'::jsonb, '{}'::jsonb, now(), now()
  );

INSERT INTO quantumcore.departamentos (id, codigo, nombre)
VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'departamento-a', 'Departamento A'),
  ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'departamento-b', 'Departamento B');

INSERT INTO quantumcore.agentes (
  id, departamento_id, usuario_id, codigo, nombre, tipo, rol
) VALUES
  (
    'a1111111-1111-4111-8111-111111111111',
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    '11111111-1111-4111-8111-111111111111',
    'agente-a', 'Agente A', 'humano', 'agente'
  ),
  (
    'b2222222-2222-4222-8222-222222222222',
    'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
    '22222222-2222-4222-8222-222222222222',
    'agente-b', 'Agente B', 'humano', 'agente'
  ),
  (
    'c3333333-3333-4333-8333-333333333333',
    null,
    '33333333-3333-4333-8333-333333333333',
    'administrador-global', 'Administrador global', 'humano', 'administrador_global'
  );

INSERT INTO quantumcore.repositorios (
  departamento_id, identificador_externo, url, estado
) VALUES
  (
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    'empresa/repositorio-a', 'https://github.com/empresa/repositorio-a', 'conectado'
  ),
  (
    'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
    'empresa/repositorio-b', 'https://github.com/empresa/repositorio-b', 'conectado'
  );

INSERT INTO quantumcore.referencias_credenciales (
  departamento_id, codigo, gestor, referencia, proposito, estado
) VALUES (
  'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  'referencia-a', 'local_desarrollo', 'gestor://referencia-a', 'prueba de aislamiento', 'activa'
);

SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"11111111-1111-4111-8111-111111111111","role":"authenticated"}',
  true
);

SELECT results_eq(
  $$ SELECT codigo FROM api_quantumcore.departamentos ORDER BY codigo $$,
  $$ VALUES ('departamento-a'::text) $$,
  'una identidad ve únicamente su departamento'
);

SELECT results_eq(
  $$ SELECT identificador_externo FROM api_quantumcore.repositorios ORDER BY identificador_externo $$,
  $$ VALUES ('empresa/repositorio-a'::text) $$,
  'una identidad ve únicamente los repositorios de su departamento'
);

SELECT is_empty(
  $$ SELECT 1 FROM quantumcore.departamentos WHERE codigo = 'departamento-b' $$,
  'una identidad no puede leer otro ámbito'
);

SELECT is_empty(
  $$ SELECT 1 FROM quantumcore.referencias_credenciales $$,
  'un agente común no puede leer referencias de credenciales'
);

SELECT set_config(
  'request.jwt.claims',
  '{"sub":"33333333-3333-4333-8333-333333333333","role":"authenticated"}',
  true
);

SELECT is(
  (SELECT count(*) FROM api_quantumcore.departamentos),
  2::bigint,
  'el administrador global puede leer todos los departamentos'
);

RESET ROLE;

INSERT INTO quantumcore.auditoria (
  actor_codigo, accion, recurso_tipo, recurso_id, resultado
) VALUES (
  'prueba', 'crear', 'prueba', 'registro-1', 'permitido'
);

SELECT throws_ok(
  $$ UPDATE quantumcore.auditoria SET resultado = 'error' WHERE recurso_id = 'registro-1' $$,
  '55000',
  'auditoria es inmutable',
  'la auditoría no puede modificarse'
);

SELECT * FROM finish();
ROLLBACK;
