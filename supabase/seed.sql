insert into quantumcore.configuracion_instancia (
  id,
  clave,
  nombre,
  version_plan
) values (
  '00000000-0000-4000-8000-000000000001',
  'principal',
  'QuantumHive',
  '2'
) on conflict (clave) do nothing;

insert into quantumcore.departamentos (id, codigo, nombre, descripcion)
values
  (
    '10000000-0000-4000-8000-000000000001',
    'fabrica-web',
    'Fábrica Web Inteligente',
    'Departamento independiente para creación y operación de productos web.'
  ),
  (
    '10000000-0000-4000-8000-000000000002',
    'motor-voz',
    'Motor de Voz y Agentes',
    'Departamento independiente para voz, conversación y agentes especializados.'
  ),
  (
    '10000000-0000-4000-8000-000000000003',
    'catalogo-videos',
    'Catálogo de Videos',
    'Departamento independiente consultable por QuantumCore.'
  )
on conflict (codigo) do nothing;
