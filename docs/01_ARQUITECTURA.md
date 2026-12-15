# Arquitectura

Monolito modular en **Django 5.2** con plantillas de servidor, **Django REST Framework** solo donde aporta (buscador global),
**PostgreSQL** (Neon) en producción y **SQLite** en desarrollo local.

```
Navegador ─► Render (Gunicorn + WhiteNoise + Django) ─► Neon PostgreSQL
                         └────────► Cloudinary (opcional, fotos persistentes)
```

## Tres superficies
1. **Pública** (`virtual_tour`): portada con intro 3D, recorrido virtual, login, registro. No expone registros institucionales.
2. **Panel autenticado**: dashboard y módulos, acceso por rol.
3. **Administración**: usuarios, auditoría, configuración institucional, respaldo (solo superadministrador) y `/administracion-django/`.

## Apps
| App | Contenido |
|---|---|
| `accounts` | Usuario con rol y estado; registro público (queda *pendiente*); login con límite de intentos; aprobación/rechazo |
| `core` | Mixin de roles, CRUD genérico, middleware de solo lectura, alcance de datos por rol, dashboard, buscador (DRF), medios protegidos |
| `audit` | Bitácora automática (crear/modificar/eliminar con *antes→después*, login/logout/fallos, exportaciones, respaldos) |
| `configuration` | Datos institucionales configurables, respaldo JSON |
| `academics` | Años escolares, periodos, grados 1–6, secciones, áreas, competencias, capacidades, desempeños |
| `students`, `guardians`, `teachers` | Personas, vínculos estudiante↔apoderado (N:M), asignaciones docentes |
| `enrollment` | Matrículas (tipo, estado, capacidad por sección, una por estudiante y año) |
| `evaluations` | Niveles AD/A/B/C por competencia y periodo + conclusión descriptiva por área |
| `attendance` | Asistencia diaria rápida y reporte mensual |
| `schedules` | Bloques horarios y calendario escolar |
| `library` | Libros, ejemplares disponibles, préstamos y devoluciones |
| `reports` | PDF y Excel con identidad institucional, fichas, importación con vista previa |
| `notifications` | Avisos internos (p. ej. solicitud de acceso nueva) |
| `virtual_tour` | Página pública, recorrido, textos editables de los puntos |

Cada app separa modelos, vistas, formularios, servicios y pruebas (`apps/core/tests/`). Las dependencias JS están **incluidas**
en `static/vendor` (sin CDN): Bootstrap 5.3, Bootstrap Icons, Chart.js 4, Three.js r128.

## Decisiones clave
- Rol y estado nunca viajan en el formulario público; el rol `SUPERADMIN` solo existe para superusuarios creados por consola.
- Asistencia y evaluación cuelgan de la **matrícula** (hechos de un año y sección concretos).
- Evaluación **cualitativa**: no existe ningún campo numérico de promedio.
- Baja lógica (`is_active`, `deleted_at`) para estudiantes, docentes y apoderados.
- Archivos subidos se sirven solo con sesión iniciada (`/archivos/…`); en producción pueden ir a Cloudinary.
