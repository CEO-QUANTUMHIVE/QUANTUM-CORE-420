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

La interfaz funciona y se puede empaquetar, pero los datos visibles son demostrativos. No usa credenciales, no ejecuta trabajos reales y no escribe todavía en Supabase. Esta frontera se muestra dentro de la propia pantalla.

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

## Próxima conexión

La interfaz deberá consumir contratos del servidor, no acceder directamente a proveedores ni guardar secretos en el navegador. El orden previsto es:

1. identidad y permisos;
2. API de proyectos;
3. trabajos y eventos;
4. memoria;
5. registro de proveedores y nubes.
