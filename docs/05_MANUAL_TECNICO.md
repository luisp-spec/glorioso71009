# Manual técnico

## Requisitos
Python 3.12 (probado con 3.12.3). Local: nada más (SQLite). Producción: PostgreSQL 14+ en UTF-8 (probado con 16).

## Comandos
| Comando | Función |
|---|---|
| `python manage.py migrate` | Crea/actualiza tablas (también carga grados 1–6 y los 9 puntos del recorrido) |
| `python manage.py seed_curriculum` | Áreas y competencias base (idempotente) |
| `python manage.py createsuperuser` | Superadministrador interactivo |
| `python manage.py ensure_superadmin` | Crea el superadministrador desde `DJANGO_SUPERUSER_*` (no hace nada si ya existe) |
| `python manage.py seed_demo --password X` | Datos ficticios (120 estudiantes, 12 docentes, 12 secciones, asistencia, evaluaciones) + 6 cuentas demo |
| `python manage.py test apps --settings=config.settings.test` | 58 pruebas |
| `python manage.py dumpdata` / `loaddata` | Copia y restauración lógica (también desde *Respaldo*) |

## Configuración (variables de entorno)
Ver `.env.example`. `config.settings.prod` **se niega a arrancar** sin `SECRET_KEY` (≥40 caracteres) y `DATABASE_URL`.
Producción activa: HTTPS forzado, HSTS, cookies seguras, `X-Frame-Options: DENY`, `nosniff`, referrer same-origin.

## Cómo agregar un módulo CRUD
`apps/core/crud.py::crud_urls(...)` genera listado, alta, edición y baja con permisos por rol, búsqueda, filtros y paginación en servidor
(ver `apps/teachers/views.py` como ejemplo).

## Auditoría
`apps/audit/signals.py` registra automáticamente los modelos listados en `TRACKED`. Para agregar otro modelo, añádalo a esa lista.

## Escena 3D
`static/js/school3d.js`: modelado **procedural** (sin archivos de modelo): alas, techos, fachada con textura generada en canvas, cerco,
olivos, patio con cancha. `SPOTS` define la posición de cada punto; los textos viven en la tabla `TourPoint` (editable en el admin de
datos). Detecta WebGL y capacidad del equipo (sin sombras ni antialias en equipos modestos), pausa el render fuera de pantalla y
ofrece alternativa con fotografía si no hay WebGL.

## Notas operativas
- El límite de intentos de login usa caché en memoria: con varios *workers* de Gunicorn se cuenta por proceso. Para un conteo global use Redis/DB.
- Fotos de estudiantes: con disco local de Render Free **se pierden** en cada reinicio. Configure `CLOUDINARY_URL` o no use fotos.
