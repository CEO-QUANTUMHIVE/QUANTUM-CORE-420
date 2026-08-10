# Interfaz de QuantumCore

Centro operativo visual de QuantumCore. Esta primera versión permite recorrer y validar la experiencia antes de conectar la API, Supabase, los proveedores o las nubes.

## Qué incluye

- centro con resumen operativo;
- selector de proyecto activo;
- conversación contextual;
- trabajos trazables;
- memoria unificada;
- registro de proveedores y nubes;
- adaptación a escritorio, tableta y móvil.

## Estado real

La pantalla funciona y se puede empaquetar, pero sus datos visibles siguen siendo demostrativos. El servidor ya expone rutas reales y autenticadas para reclamar, renovar, avanzar, completar o rechazar trabajos y para recibir eventos de `NodoQuantum`. Esas rutas escriben en Supabase mediante RPC privadas y fueron verificadas de punta a punta; la pantalla todavía no las consume.

Las claves `SUPABASE_SECRET_KEY` y `SUPABASE_PUBLISHABLE_KEY` se leen únicamente en el servidor. Nunca se usan variables `NEXT_PUBLIC_*` para la clave secreta.

## Abrir en Windows

Requiere Node.js 22.13 o posterior.

```powershell
npm.cmd install
npm.cmd run dev
```

La dirección local es `http://localhost:3000`.

## Verificar el paquete

```powershell
npm.cmd run lint
npm.cmd run build
npm.cmd test
```

## Próxima conexión visual

La pantalla deberá consumir los contratos del servidor, no acceder directamente a proveedores ni guardar secretos en el navegador. El orden previsto es:

1. identidad y permisos;
2. API de proyectos;
3. trabajos y eventos en la pantalla;
4. memoria;
5. registro de proveedores y nubes.
